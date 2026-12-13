"""Build decorative gold bell, red bauble, and Christmas mailbox; hang/place in room."""

from __future__ import annotations

import json
import math
import os

import bpy
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND = os.path.join(HERE, "room.blend")
GLB = os.path.join(ROOT, "public", "models", "room.glb")
PREVIEW = os.path.join(HERE, "preview_decor.png")


def world_bounds(ob):
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def clear_named(*names):
    for name in names:
        ob = bpy.data.objects.get(name)
        if ob:
            bpy.data.objects.remove(ob, do_unlink=True)
        mesh = bpy.data.meshes.get(name)
        if mesh:
            bpy.data.meshes.remove(mesh)


def mat(name, *, color, metal=0.0, rough=0.4, coat=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Metallic"].default_value = metal
    bsdf.inputs["Roughness"].default_value = rough
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return m


def assign(ob, material):
    if ob.data.materials:
        ob.data.materials[0] = material
    else:
        ob.data.materials.append(material)


def join_objects(name, objects):
    bpy.ops.object.select_all(action="DESELECT")
    for ob in objects:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = objects[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    ob.data.name = name
    return ob


def make_gold_bell(name="SM_Decor_Bell"):
    clear_named(name)
    gold = mat("M_Decor_Gold", color=(0.83, 0.62, 0.18), metal=1.0, rough=0.28)
    red = mat("M_Decor_Cherry", color=(0.75, 0.05, 0.05), metal=0.15, rough=0.25, coat=0.4)
    green = mat("M_Decor_Leaf", color=(0.08, 0.28, 0.08), metal=0.0, rough=0.45)
    jewel_r = mat("M_Decor_JewelR", color=(0.7, 0.05, 0.08), metal=0.2, rough=0.15, coat=0.6)
    jewel_g = mat("M_Decor_JewelG", color=(0.05, 0.25, 0.1), metal=0.2, rough=0.18, coat=0.5)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=0.12, location=(0, 0, 0.16))
    body = bpy.context.active_object
    body.scale = (1.05, 1.05, 1.15)
    bpy.ops.object.transform_apply(scale=True)
    # Flare the rim with a torus-ish lower bulge via second sphere boolean-ish: just a truncated cone ring
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.145, depth=0.04, location=(0, 0, 0.03))
    rim = bpy.context.active_object
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, radius=0.035, location=(0, 0, 0.30))
    top = bpy.context.active_object
    bpy.ops.mesh.primitive_torus_add(major_radius=0.028, minor_radius=0.007, major_segments=24, minor_segments=10, location=(0, 0, 0.345))
    loop = bpy.context.active_object
    loop.rotation_euler = (math.pi / 2, 0, 0)

    # cherries
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.028, location=(-0.09, 0.02, 0.18))
    c1 = bpy.context.active_object
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.026, location=(-0.07, -0.03, 0.15))
    c2 = bpy.context.active_object
    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.012, depth=0.04, location=(-0.085, 0.0, 0.22))
    leaf = bpy.context.active_object
    leaf.rotation_euler = (0.4, 0.2, 0.5)

    # clapper
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.016, location=(0, 0, -0.01))
    bead = bpy.context.active_object
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.04, location=(0, 0, -0.06))
    jewel = bpy.context.active_object
    jewel.scale = (0.7, 0.7, 1.1)
    bpy.ops.object.transform_apply(scale=True)

    parts = [body, rim, top, loop, c1, c2, leaf, bead, jewel]
    for ob in (body, rim, top, loop, bead):
        assign(ob, gold)
    assign(c1, red)
    assign(c2, red)
    assign(leaf, green)
    assign(jewel, jewel_r)

    # split jewel color: duplicate lower half material via vertex paint skip — whole jewel red/green mix approx
    assign(jewel, jewel_g)

    ob = join_objects(name, parts)
    # origin at hang loop top
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.origin_set(type="ORIGIN_GEOMETRY", center="BOUNDS")
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    # move origin to top loop
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
    # simpler: leave geometry origin; placement will use maxz
    arch = bpy.data.collections.get("Architecture") or bpy.context.scene.collection
    if ob.name not in arch.objects:
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        arch.objects.link(ob)
    return ob


def make_red_bauble(name="SM_Decor_RedBell"):
    clear_named(name)
    red = mat("M_Decor_BaubleRed", color=(0.72, 0.04, 0.06), metal=0.85, rough=0.18, coat=0.35)
    gold = mat("M_Decor_BaubleGold", color=(0.85, 0.65, 0.2), metal=1.0, rough=0.25)

    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=0.11, location=(0, 0, 0.0))
    ball = bpy.context.active_object
    assign(ball, red)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.035, depth=0.04, location=(0, 0, 0.115))
    cap = bpy.context.active_object
    assign(cap, gold)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.02, minor_radius=0.005, major_segments=20, minor_segments=8, location=(0, 0, 0.145))
    ring = bpy.context.active_object
    ring.rotation_euler = (math.pi / 2, 0, 0)
    assign(ring, gold)
    ob = join_objects(name, [ball, cap, ring])
    arch = bpy.data.collections.get("Architecture") or bpy.context.scene.collection
    if ob.name not in arch.objects:
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        arch.objects.link(ob)
    return ob


def make_mailbox(name="SM_Decor_Mailbox"):
    clear_named(name)
    red = mat("M_Mail_Red", color=(0.7, 0.08, 0.06), metal=0.05, rough=0.4)
    green = mat("M_Mail_Green", color=(0.08, 0.28, 0.1), metal=0.05, rough=0.42)
    wood = mat("M_Mail_Wood", color=(0.45, 0.28, 0.14), metal=0.0, rough=0.55)
    gold = mat("M_Mail_Gold", color=(0.8, 0.62, 0.18), metal=1.0, rough=0.3)

    # post + base
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.03))
    base = bpy.context.active_object
    base.scale = (0.28, 0.28, 0.03)
    bpy.ops.object.transform_apply(scale=True)
    assign(base, wood)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.42))
    post = bpy.context.active_object
    post.scale = (0.12, 0.12, 0.42)
    bpy.ops.object.transform_apply(scale=True)
    assign(post, wood)

    # box body
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, 0.95))
    body = bpy.context.active_object
    body.scale = (0.32, 0.22, 0.22)
    bpy.ops.object.transform_apply(scale=True)
    assign(body, red)

    # roof: two boards
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0.08, 1.18))
    r1 = bpy.context.active_object
    r1.scale = (0.36, 0.18, 0.035)
    r1.rotation_euler = (math.radians(32), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    assign(r1, green)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.08, 1.18))
    r2 = bpy.context.active_object
    r2.scale = (0.36, 0.18, 0.035)
    r2.rotation_euler = (math.radians(-32), 0, 0)
    bpy.ops.object.transform_apply(scale=True, rotation=True)
    assign(r2, green)

    # wood trim strips (front edges)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.22, 0.95))
    trim = bpy.context.active_object
    trim.scale = (0.34, 0.02, 0.24)
    bpy.ops.object.transform_apply(scale=True)
    assign(trim, wood)

    # mail slot
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -0.235, 1.05))
    slot = bpy.context.active_object
    slot.scale = (0.16, 0.01, 0.025)
    bpy.ops.object.transform_apply(scale=True)
    assign(slot, mat("M_Mail_Slot", color=(0.05, 0.05, 0.05), metal=0.3, rough=0.5))

    # bow
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, radius=0.045, location=(0, -0.24, 0.92))
    bow = bpy.context.active_object
    bow.scale = (1.3, 0.5, 0.8)
    bpy.ops.object.transform_apply(scale=True)
    assign(bow, red)

    # cherries + gold balls
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.025, location=(0.08, -0.25, 0.90))
    ch1 = bpy.context.active_object
    assign(ch1, mat("M_Mail_Cherry", color=(0.75, 0.05, 0.05), metal=0.1, rough=0.3))
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.022, location=(0.11, -0.23, 0.87))
    ch2 = bpy.context.active_object
    assign(ch2, mat("M_Mail_Cherry", color=(0.75, 0.05, 0.05), metal=0.1, rough=0.3))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.015, location=(0.09, -0.25, 0.84))
    g1 = bpy.context.active_object
    assign(g1, gold)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=6, radius=0.015, location=(0.12, -0.24, 0.83))
    g2 = bpy.context.active_object
    assign(g2, gold)

    parts = [base, post, body, r1, r2, trim, slot, bow, ch1, ch2, g1, g2]
    ob = join_objects(name, parts)
    arch = bpy.data.collections.get("Architecture") or bpy.context.scene.collection
    if ob.name not in arch.objects:
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        arch.objects.link(ob)
    return ob


def hang_on_board(ob, *, board_x, cy, cz, height):
    ob.rotation_mode = "XYZ"
    # face into room (−X)
    ob.rotation_euler = (0.0, 0.0, math.pi / 2)
    ob.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    s = height / max(z1 - z0, 1e-4)
    ob.scale = (s, s, s)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    # hang from top: maxz at cz, into-room face near board
    ob.location.x += (board_x + 0.02) - x0
    ob.location.y += cy - (y0 + y1) * 0.5
    ob.location.z += cz - z1
    bpy.context.view_layer.update()


def place_mailbox(ob, *, x, y, ground_z=0.05):
    # face into the cabin (+Y from snow outside)
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, 0.0)
    ob.scale = (1, 1, 1)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    target_h = 1.15
    s = target_h / max(z1 - z0, 1e-4)
    ob.scale = (s, s, s)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    ob.location.x += x - (x0 + x1) * 0.5
    ob.location.y += y - (y0 + y1) * 0.5
    ob.location.z += ground_z - z0
    bpy.context.view_layer.update()


def export_glb():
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


def main():
    bpy.ops.wm.open_mainfile(filepath=BLEND)
    lights = bpy.data.objects["SM_Lights"]
    lx0, _lx1, ly0, ly1, lz0, lz1 = world_bounds(lights)
    stocking = bpy.data.objects.get("SM_Interact_Stocking")
    wreath = bpy.data.objects.get("SM_Interact_Wreath")
    sy = world_bounds(stocking)[2:4]
    wy = world_bounds(wreath)[2:4]
    stock_cy = (sy[0] + sy[1]) * 0.5
    wreath_cy = (wy[0] + wy[1]) * 0.5

    bell = make_gold_bell()
    red = make_red_bauble()
    mailbox = make_mailbox()

    # Between stocking (+Y) and wreath (−Y)
    mid_cy = (stock_cy + wreath_cy) * 0.5
    right_cy = wreath_cy - abs(stock_cy - wreath_cy) * 0.55
    hang_z = lz0 + (lz1 - lz0) * 0.72
    hang_on_board(bell, board_x=lx0, cy=mid_cy, cz=hang_z, height=0.28)
    hang_on_board(red, board_x=lx0, cy=right_cy, cz=hang_z - 0.02, height=0.24)

    # Doorway: open face ~ posts at y≈-5.66; snow just outside; center-right quarter (+X when looking into room from yard)
    posts = [bpy.data.objects.get("SM_Post_L"), bpy.data.objects.get("SM_Post_R")]
    if all(posts):
        px0 = world_bounds(posts[0])[0]
        px1 = world_bounds(posts[1])[1]
        width = px1 - px0
        mail_x = (px0 + px1) * 0.5 + width * 0.25
        open_y = min(world_bounds(posts[0])[2], world_bounds(posts[1])[2])
        mail_y = open_y - 0.55
    else:
        mail_x, mail_y = 1.2, -6.2
    place_mailbox(mailbox, x=mail_x, y=mail_y)

    # preview
    cam = bpy.data.objects.get("PreviewDecorCam")
    if not cam:
        cd = bpy.data.cameras.new("PreviewDecorCam")
        cam = bpy.data.objects.new("PreviewDecorCam", cd)
        bpy.context.scene.collection.objects.link(cam)
    cam.data.lens = 32
    target = Vector((lx0, mid_cy, hang_z - 0.1))
    cam.location = Vector((0.7, mid_cy, hang_z))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene = bpy.context.scene
    scene.camera = cam
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = PREVIEW
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)

    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb()
    report = {
        "ok": True,
        "note": "Blender-authored decor (Tripo MCP unavailable)",
        "bell": [round(v, 3) for v in bell.location],
        "red": [round(v, 3) for v in red.location],
        "mailbox": [round(v, 3) for v in mailbox.location],
        "mail_xy": [round(mail_x, 3), round(mail_y, 3)],
        "glb_bytes": os.path.getsize(GLB),
    }
    print("@@JSON@@" + json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
