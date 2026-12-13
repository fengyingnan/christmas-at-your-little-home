"""Import the 9 interactive props into the hand-tuned room.blend and export glb."""

import json
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND = os.path.join(HERE, "room.blend")
GLB = os.path.join(ROOT, "public", "models", "room.glb")
PROPS = os.path.join(HERE, "props")
FLOOR = 0.08


def world_bounds(ob):
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def clear_old():
    for ob in list(bpy.data.objects):
        if ob.name.startswith("SM_Interact_") or (ob.name.startswith("INT_") and ob.name != "INT_tree"):
            bpy.data.objects.remove(ob, do_unlink=True)
        if ob.name.startswith("HOOK_Tree_"):
            bpy.data.objects.remove(ob, do_unlink=True)
        if ob.name.startswith("COL_Interact_"):
            bpy.data.objects.remove(ob, do_unlink=True)


def import_mesh(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [ob for ob in bpy.data.objects if ob not in before]
    meshes = [ob for ob in new if ob.type == "MESH"]
    for ob in new:
        if ob.type != "MESH":
            bpy.data.objects.remove(ob, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    # Keep in Architecture collection if present.
    arch = bpy.data.collections.get("Architecture")
    if arch and ob.name not in arch.objects:
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        arch.objects.link(ob)
    return ob


def prepare(ob, yaw, height=None, width=None):
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, yaw)
    ob.location = (0.0, 0.0, 0.0)
    ob.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    if height is not None:
        s = height / max(z1 - z0, 1e-4)
    else:
        s = width / max(max(x1 - x0, y1 - y0), 1e-4)
    ob.scale = (s, s, s)
    bpy.context.view_layer.update()


def put(ob, x=None, y=None, z=None, snap=None):
    """snap keys: minx maxx miny maxy minz maxz cx cy"""
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    cx, cy = (x0 + x1) * 0.5, (y0 + y1) * 0.5
    dx = dy = dz = 0.0
    if snap:
        if "minx" in snap:
            dx += snap["minx"] - x0
        if "maxx" in snap:
            dx += snap["maxx"] - x1
        if "miny" in snap:
            dy += snap["miny"] - y0
        if "maxy" in snap:
            dy += snap["maxy"] - y1
        if "minz" in snap:
            dz += snap["minz"] - z0
        if "maxz" in snap:
            dz += snap["maxz"] - z1
        if "cx" in snap:
            dx += snap["cx"] - cx
        if "cy" in snap:
            dy += snap["cy"] - cy
    if x is not None:
        dx += x - (cx + dx)
    if y is not None:
        dy += y - (cy + dy)
    if z is not None:
        # treat as bottom z
        dz += z - (z0 + dz)
    ob.location.x += dx
    ob.location.y += dy
    ob.location.z += dz
    bpy.context.view_layer.update()


def empty(name, loc, size=0.14):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = size
    ob.empty_display_type = "PLAIN_AXES"
    ob.location = loc
    interact = bpy.data.collections.get("Interact") or bpy.context.scene.collection
    interact.objects.link(ob)
    return ob


def add_hooks():
    tree_parts = [ob for ob in bpy.data.objects if ob.name.startswith("SM_Tree_")]
    if not tree_parts:
        return 0
    box_min = Vector((1e9, 1e9, 1e9))
    box_max = Vector((-1e9, -1e9, -1e9))
    for ob in tree_parts:
        x0, x1, y0, y1, z0, z1 = world_bounds(ob)
        box_min.x = min(box_min.x, x0)
        box_min.y = min(box_min.y, y0)
        box_min.z = min(box_min.z, z0)
        box_max.x = max(box_max.x, x1)
        box_max.y = max(box_max.y, y1)
        box_max.z = max(box_max.z, z1)
    cx = (box_min.x + box_max.x) * 0.5
    cy = (box_min.y + box_max.y) * 0.5
    # Nine hooks around the mid/upper canopy, facing the open room (−Y).
    specs = [
        (-0.22, -0.18, 0.42),
        (0.18, -0.22, 0.48),
        (-0.28, 0.05, 0.55),
        (0.26, 0.02, 0.58),
        (0.0, -0.28, 0.62),
        (-0.16, -0.12, 0.70),
        (0.14, -0.14, 0.72),
        (-0.08, 0.10, 0.78),
        (0.10, 0.08, 0.82),
    ]
    interact = bpy.data.collections.get("Interact") or bpy.context.scene.collection
    for i, (ox, oy, t) in enumerate(specs, start=1):
        z = box_min.z + (box_max.z - box_min.z) * t
        ob = bpy.data.objects.new(f"HOOK_Tree_{i:02d}", None)
        ob.empty_display_size = 0.08
        ob.location = (cx + ox, cy + oy, z)
        interact.objects.link(ob)
    return len(specs)


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    clear_old()

    sofa = bpy.data.objects["SM_Sofa"]
    chair = bpy.data.objects["SM_Chair"]
    sideboard = bpy.data.objects["SM_Sideboard"]
    cabinet = bpy.data.objects["SM_Cabinet"]
    lights = bpy.data.objects["SM_Lights"]
    sill = bpy.data.objects["SM_Window_Sill"]
    glass = bpy.data.objects["SM_Window_Glass"]
    ceiling = bpy.data.objects["SM_Ceiling"]

    sx0, sx1, sy0, sy1, _sz0, _sz1 = world_bounds(sofa)
    cx0, cx1, cy0, cy1, cz0, cz1 = world_bounds(chair)
    bx0, bx1, by0, by1, bz0, bz1 = world_bounds(sideboard)
    kx0, kx1, ky0, ky1, kz0, kz1 = world_bounds(cabinet)
    lx0, lx1, ly0, ly1, lz0, lz1 = world_bounds(lights)
    wx0, wx1, wy0, wy1, wz0, wz1 = world_bounds(sill)
    gx0, gx1, gy0, gy1, gz0, gz1 = world_bounds(glass)
    _tx0, _tx1, _ty0, _ty1, _tz0, tz1 = world_bounds(ceiling)

    placements = []

    # Record between table and sofa; speaker front faces room (−X), not the sofa.
    record = import_mesh(os.path.join(PROPS, "SM_Interact_Record_web.glb"), "SM_Interact_Record")
    prepare(record, math.pi, height=0.36)
    _tx0, tx1, _ty0, ty1, _tz0, _tz1 = world_bounds(bpy.data.objects["SM_Table"])
    put(record, snap={"cx": (tx1 + sx0) * 0.5, "cy": ty1 + 0.22, "minz": FLOOR})
    placements.append(("record", record))

    # Reindeer outside the window. Top reaches 2/3 up the glass; no SM_Snow_Bank.
    reindeer = import_mesh(os.path.join(PROPS, "SM_Interact_Reindeer_web.glb"), "SM_Interact_Reindeer")
    deer_h = (gz0 + (gz1 - gz0) * (2.0 / 3.0)) - 0.05
    prepare(reindeer, math.pi, height=deer_h)
    _wx0, _wx1, _wy0, wy1, _wz0, _wz1 = world_bounds(bpy.data.objects["SM_Wall_Back"])
    put(reindeer, snap={"cx": (gx0 + gx1) * 0.5, "miny": wy1 + 0.15, "minz": 0.05})
    placements.append(("reindeer", reindeer))
    bank = bpy.data.objects.get("SM_Snow_Bank")
    if bank:
        bpy.data.objects.remove(bank, do_unlink=True)

    # Cat beside the sideboard.
    cat = import_mesh(os.path.join(PROPS, "SM_Interact_Cat_web.glb"), "SM_Interact_Cat")
    prepare(cat, -math.pi / 2, height=0.42)
    put(cat, snap={"cx": bx1 + 0.28, "cy": (by0 + by1) * 0.5, "minz": FLOOR})
    placements.append(("cat", cat))

    # Book on the rocking chair seat.
    book = import_mesh(os.path.join(PROPS, "SM_Interact_Book_web.glb"), "SM_Interact_Book")
    prepare(book, 0.35, width=0.28)
    put(book, snap={"cx": (cx0 + cx1) * 0.5, "cy": (cy0 + cy1) * 0.5 - 0.05, "minz": FLOOR + 0.42})
    placements.append(("book", book))

    # Wreath on the black light panel; yaw π so the face points into the room (−X).
    wreath = import_mesh(os.path.join(PROPS, "SM_Interact_Wreath_web.glb"), "SM_Interact_Wreath")
    prepare(wreath, math.pi, height=0.40)
    put(wreath, snap={"minx": lx0 + 0.015, "cy": ly0 + (ly1 - ly0) * 0.28, "cz": lz0 + (lz1 - lz0) * 0.58})
    placements.append(("wreath", wreath))

    # Stocking on the same panel: slightly left (+Y) and lower, hanging on the board.
    stocking = import_mesh(os.path.join(PROPS, "SM_Interact_Stocking_web.glb"), "SM_Interact_Stocking")
    prepare(stocking, math.pi, height=0.50)
    put(stocking, snap={"minx": lx0 + 0.015, "cy": -3.22, "maxz": lz1 - 0.20})
    placements.append(("stocking", stocking))

    # Snowglobe on the TV cabinet.
    snow = import_mesh(os.path.join(PROPS, "SM_Interact_Snowglobe_web.glb"), "SM_Interact_Snowglobe")
    prepare(snow, 0.4, height=0.28)
    put(snow, snap={"cx": (kx0 + kx1) * 0.5, "cy": (ky0 + ky1) * 0.5, "minz": kz1 + 0.01})
    placements.append(("snowglobe", snow))

    # Cocoa on the window sill.
    cocoa = import_mesh(os.path.join(PROPS, "SM_Interact_Cocoa_web.glb"), "SM_Interact_Cocoa")
    prepare(cocoa, 0.2, height=0.16)
    put(cocoa, snap={"cx": wx0 + 0.35, "cy": (wy0 + wy1) * 0.5, "minz": wz1 + 0.002})
    placements.append(("cocoa", cocoa))

    # Santa: rough drop only. Final seat/facing is blender/fix_santa_and_spawn.py
    # (open roof edge, face yard, legs dangling).
    santa = import_mesh(os.path.join(PROPS, "SM_Interact_Santa_web.glb"), "SM_Interact_Santa")
    prepare(santa, -math.pi / 2, height=0.95)
    open_y = world_bounds(ceiling)[2]
    put(santa, snap={"cx": 0.0, "cy": open_y + 0.07, "minz": tz1 - 0.28})
    placements.append(("santa", santa))

    for item_id, ob in placements:
        x0, x1, y0, y1, z0, z1 = world_bounds(ob)
        empty(f"INT_{item_id}", ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5))

    hook_count = add_hooks()

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(not ob.name.startswith("ENV_"))
    bpy.context.view_layer.objects.active = bpy.data.objects.get("SM_Floor")
    bpy.ops.export_scene.gltf(
        filepath=GLB,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=True,
        export_extras=True,
        export_image_format="AUTO",
    )
    report = {
        "ok": True,
        "hooks": hook_count,
        "ints": sorted(o.name for o in bpy.data.objects if o.name.startswith("INT_")),
        "props": sorted(o.name for o in bpy.data.objects if o.name.startswith("SM_Interact_")),
        "glb_bytes": os.path.getsize(GLB),
    }
    print("@@JSON@@" + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
