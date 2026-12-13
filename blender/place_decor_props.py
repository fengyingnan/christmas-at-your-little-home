"""Place Tripo-generated non-interactive decor: bells on black panel + mailbox on snow."""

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

DECORS = [
    ("SM_Decor_Bell", "SM_Decor_Bell_web.glb", "SM_Decor_Bell.glb"),
    ("SM_Decor_RedBell", "SM_Decor_RedBell_web.glb", "SM_Decor_RedBell.glb"),
    ("SM_Decor_Mailbox", "SM_Decor_Mailbox_web.glb", "SM_Decor_Mailbox.glb"),
]


def world_bounds(ob):
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def clear_named(name):
    for ob in list(bpy.data.objects):
        if ob.name == name or ob.name.startswith(name + "."):
            bpy.data.objects.remove(ob, do_unlink=True)
    for mesh in list(bpy.data.meshes):
        if mesh.users == 0 and (mesh.name == name or mesh.name.startswith(name + ".")):
            bpy.data.meshes.remove(mesh)


def import_mesh(path, name):
    clear_named(name)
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
    arch = bpy.data.collections.get("Architecture")
    if arch and ob.name not in arch.objects:
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        arch.objects.link(ob)
    return ob


def resolve_prop(*candidates):
    for name in candidates:
        path = os.path.join(PROPS, name)
        if os.path.isfile(path) and os.path.getsize(path) > 1000:
            return path
    return None


def hang_on_board(ob, board_x, cy, top_z, height):
    ob.rotation_mode = "XYZ"
    # Tripo front is Blender −Y. −90° yaw turns that face toward the room (−X).
    ob.rotation_euler = (0.0, 0.0, -math.pi / 2)
    ob.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    s = height / max(z1 - z0, 1e-4)
    ob.scale = (s, s, s)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    ob.location.x += (board_x + 0.02) - x0
    ob.location.y += cy - (y0 + y1) * 0.5
    ob.location.z += top_z - z1
    bpy.context.view_layer.update()


def place_mailbox(ob, x, y, ground_z=0.05, height=1.15):
    ob.rotation_mode = "XYZ"
    # The bow sits on the model's −X side. +90° would face the cabin;
    # another 180° turns the cherries toward the yard (−Y).
    ob.rotation_euler = (0.0, 0.0, math.pi / 2 + math.pi)
    ob.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    s = height / max(z1 - z0, 1e-4)
    ob.scale = (s, s, s)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    ob.location.x += x - (x0 + x1) * 0.5
    ob.location.y += y - (y0 + y1) * 0.5
    ob.location.z += ground_z - z0
    bpy.context.view_layer.update()


def main():
    missing = []
    paths = {}
    for name, web, raw in DECORS:
        path = resolve_prop(web, raw)
        if not path:
            missing.append(name)
        else:
            paths[name] = path
    if missing:
        print("@@JSON@@" + json.dumps({"ok": False, "missing": missing}))
        return

    bpy.ops.wm.open_mainfile(filepath=BLEND)
    lights = bpy.data.objects["SM_Lights"]
    lx0, _lx1, ly0, ly1, lz0, lz1 = world_bounds(lights)
    stock_cy = sum(world_bounds(bpy.data.objects["SM_Interact_Stocking"])[2:4]) / 2
    wreath_cy = sum(world_bounds(bpy.data.objects["SM_Interact_Wreath"])[2:4]) / 2
    # Stocking sits toward +Y, wreath toward −Y. Right of the wreath is further −Y.
    mid_cy = (stock_cy + wreath_cy) * 0.5
    right_cy = wreath_cy - abs(stock_cy - wreath_cy) * 0.55
    hang_z = lz0 + (lz1 - lz0) * 0.72

    bell = import_mesh(paths["SM_Decor_Bell"], "SM_Decor_Bell")
    hang_on_board(bell, lx0, mid_cy, hang_z, 0.30)

    red = import_mesh(paths["SM_Decor_RedBell"], "SM_Decor_RedBell")
    hang_on_board(red, lx0, right_cy, hang_z - 0.02, 0.26)
    # Keep it on the black panel, in the gap to the right of the wreath.
    wreath_y0 = world_bounds(bpy.data.objects["SM_Interact_Wreath"])[2]
    ry0, ry1 = world_bounds(red)[2], world_bounds(red)[3]
    y_min = ly0 + 0.05
    y_max = wreath_y0 - 0.04
    dy = 0.0
    if ry0 < y_min:
        dy = y_min - ry0
    if ry1 + dy > y_max:
        dy -= (ry1 + dy) - y_max
    red.location.y += dy
    bpy.context.view_layer.update()

    mail = import_mesh(paths["SM_Decor_Mailbox"], "SM_Decor_Mailbox")
    posts = [bpy.data.objects.get("SM_Post_L"), bpy.data.objects.get("SM_Post_R")]
    if all(posts):
        px0 = world_bounds(posts[0])[0]
        px1 = world_bounds(posts[1])[1]
        open_y = min(world_bounds(posts[0])[2], world_bounds(posts[1])[2])
        mail_x = (px0 + px1) * 0.5 + (px1 - px0) * 0.25
        mail_y = open_y - 0.55
    else:
        mail_x, mail_y = 1.38, -6.23
    place_mailbox(mail, mail_x, mail_y)

    def shot(filename, loc, target):
        cam = bpy.data.objects.get("PreviewDecorCam")
        if cam is None:
            cam = bpy.data.objects.new("PreviewDecorCam", bpy.data.cameras.new("PreviewDecorCam"))
            bpy.context.scene.collection.objects.link(cam)
        cam.data.lens = 32
        cam.location = Vector(loc)
        cam.rotation_euler = (Vector(target) - cam.location).to_track_quat("-Z", "Y").to_euler()
        scene = bpy.context.scene
        scene.camera = cam
        try:
            scene.render.engine = "BLENDER_EEVEE"
        except TypeError:
            pass
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 720
        scene.render.filepath = os.path.join(HERE, filename)
        scene.render.image_settings.file_format = "PNG"
        bpy.ops.render.render(write_still=True)

    shot("preview_decor_board.png", (lx0 - 1.6, (mid_cy + right_cy) * 0.5, hang_z - 0.05), (lx0, (mid_cy + right_cy) * 0.5, hang_z - 0.15))
    mx, my, mz = mail.location
    shot("preview_decor_mail.png", (mx - 0.2, my + 3.4, mz + 1.35), (mx, my, mz + 0.7))

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(not ob.name.startswith("ENV_") and not ob.name.startswith("Preview"))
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
    print(
        "@@JSON@@"
        + json.dumps(
            {
                "ok": True,
                "stock_cy": round(stock_cy, 3),
                "wreath_cy": round(wreath_cy, 3),
                "mid_cy": round(mid_cy, 3),
                "right_cy": round(right_cy, 3),
                "bell": [round(v, 3) for v in bell.location],
                "red": [round(v, 3) for v in red.location],
                "mailbox": [round(v, 3) for v in mail.location],
                "mail_xy": [round(mail_x, 3), round(mail_y, 3)],
                "glb_bytes": os.path.getsize(GLB),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
