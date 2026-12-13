"""Collapse the 9 interactive Tripo props to web-sized GLBs."""

import json
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.join(HERE, "props")

JOBS = [
    ("SM_Interact_Book.glb", "SM_Interact_Book_web.glb", 40000),
    ("SM_Interact_Record.glb", "SM_Interact_Record_web.glb", 60000),
    ("SM_Interact_Santa.glb", "SM_Interact_Santa_web.glb", 70000),
    ("SM_Interact_Wreath.glb", "SM_Interact_Wreath_web.glb", 40000),
    ("SM_Interact_Stocking.glb", "SM_Interact_Stocking_web.glb", 40000),
    ("SM_Interact_Cat.glb", "SM_Interact_Cat_web.glb", 50000),
    ("SM_Interact_Snowglobe.glb", "SM_Interact_Snowglobe_web.glb", 60000),
    ("SM_Interact_Cocoa.glb", "SM_Interact_Cocoa_web.glb", 40000),
    ("SM_Interact_Reindeer.glb", "SM_Interact_Reindeer_web.glb", 60000),
]


def tris(ob):
    return sum(max(len(p.vertices) - 2, 0) for p in ob.data.polygons)


def join_import(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [ob for ob in bpy.data.objects if ob not in before]
    meshes = [ob for ob in new if ob.type == "MESH"]
    for ob in new:
        if ob.type != "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    if not meshes:
        raise RuntimeError(f"no mesh in {path}")
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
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
    return ob


def decimate_to(ob, target):
    count = tris(ob)
    if count <= target:
        return count
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = max(target / count, 0.001)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier=mod.name)
    return tris(ob)


def bounds(ob):
    corners = [Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return {
        "x": [round(min(xs), 3), round(max(xs), 3)],
        "y": [round(min(ys), 3), round(max(ys), 3)],
        "z": [round(min(zs), 3), round(max(zs), 3)],
    }


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    report = []
    for src_name, out_name, target in JOBS:
        src = os.path.join(PROPS, src_name)
        out = os.path.join(PROPS, out_name)
        for ob in list(bpy.data.objects):
            bpy.data.objects.remove(ob, do_unlink=True)
        stem = out_name.replace("_web.glb", "")
        ob = join_import(src, stem)
        before = tris(ob)
        after = decimate_to(ob, target)
        bpy.ops.object.select_all(action="DESELECT")
        ob.select_set(True)
        bpy.context.view_layer.objects.active = ob
        bpy.ops.export_scene.gltf(
            filepath=out,
            export_format="GLB",
            use_selection=True,
            export_apply=True,
            export_yup=True,
            export_image_format="AUTO",
        )
        report.append(
            {
                "name": stem,
                "tris_before": before,
                "tris_after": after,
                "bytes": os.path.getsize(out),
                "bbox": bounds(ob),
            }
        )
        print("done", stem, before, "->", after)
    print("@@JSON@@" + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
