"""Collapse the gold bell, red bell, and mailbox to web-sized GLBs."""

import json
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.join(HERE, "props")

JOBS = [
    ("SM_Decor_Bell.glb", "SM_Decor_Bell_web.glb", 20000),
    ("SM_Decor_RedBell.glb", "SM_Decor_RedBell_web.glb", 20000),
    ("SM_Decor_Mailbox.glb", "SM_Decor_Mailbox_web.glb", 40000),
]


def tris(ob):
    return sum(max(len(p.vertices) - 2, 0) for p in ob.data.polygons)


def mesh_size(ob):
    pts = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [p.x for p in pts]
    ys = [p.y for p in pts]
    zs = [p.z for p in pts]
    return max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs), min(zs)


def is_backdrop(ob):
    dx, dy, dz, z0 = mesh_size(ob)
    dims = sorted((dx, dy, dz))
    # A generated floor or gray card is a thin slab much wider than it is thick.
    return dims[0] < max(dims[2] * 0.04, 1e-4) and dims[2] > 0.2


def join_import(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [ob for ob in bpy.data.objects if ob not in before]
    meshes = [ob for ob in new if ob.type == "MESH"]
    dropped = []
    kept = []
    for ob in meshes:
        if is_backdrop(ob):
            dropped.append(ob.name)
            bpy.data.objects.remove(ob, do_unlink=True)
        else:
            kept.append(ob)
    for ob in new:
        if ob.type != "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    if not kept:
        raise RuntimeError(f"no mesh left in {path} after dropping {dropped}")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in kept:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = kept[0]
    if len(kept) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    bpy.context.view_layer.update()
    mw = ob.matrix_world
    corners = [mw @ Vector(c) for c in ob.bound_box]
    z0 = min(c.z for c in corners)
    cx = sum(c.x for c in corners) / 8.0
    cy = sum(c.y for c in corners) / 8.0
    ob.location.x -= cx
    ob.location.y -= cy
    ob.location.z -= z0
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return ob, dropped


def decimate_to(ob, target):
    count = tris(ob)
    if count <= target:
        return count
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(target / count, 0.001)
    bpy.context.view_layer.objects.active = ob
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        result = bpy.ops.object.modifier_apply(modifier=mod.name)
    if result != {"FINISHED"}:
        raise RuntimeError(f"decimate failed {result}")
    return tris(ob)


def shrink_images(limit=1024):
    changed = []
    for img in bpy.data.images:
        w, h = int(img.size[0]), int(img.size[1])
        if w <= limit and h <= limit:
            continue
        scale = limit / max(w, h)
        nw, nh = max(1, int(w * scale)), max(1, int(h * scale))
        img.scale(nw, nh)
        changed.append({"name": img.name, "from": [w, h], "to": [nw, nh]})
    return changed


def export_glb(ob, path):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True)
    bpy.context.view_layer.objects.active = ob
    kwargs = dict(
        filepath=path,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_image_format="WEBP",
        export_image_quality=85,
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs, export_meshopt_compression_enable=True)
    except TypeError:
        bpy.ops.export_scene.gltf(**kwargs)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    report = []
    for src_name, out_name, target in JOBS:
        src = os.path.join(PROPS, src_name)
        out = os.path.join(PROPS, out_name)
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        for img in list(bpy.data.images):
            bpy.data.images.remove(img)
        stem = out_name.replace("_web.glb", "")
        ob, dropped = join_import(src, stem)
        before = tris(ob)
        after = decimate_to(ob, target)
        images = shrink_images()
        export_glb(ob, out)
        report.append(
            {
                "name": stem,
                "dropped": dropped,
                "tris_before": before,
                "tris_after": after,
                "images": images,
                "bytes": os.path.getsize(out),
            }
        )
        print("done", stem, before, "->", after, "bytes", os.path.getsize(out))
    print("@@JSON@@" + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
