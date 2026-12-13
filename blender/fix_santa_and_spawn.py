"""Reseat Santa on the open roof edge facing the yard; move SPAWN onto the snow."""

import json
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND = os.path.join(HERE, "room.blend")
GLB = os.path.join(ROOT, "public", "models", "room.glb")
PREVIEW = os.path.join(HERE, "preview_santa.png")


def world_bounds(ob):
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def local_points(ob):
    return [v.co.copy() for v in ob.data.vertices]


def avg(pts, axis):
    if not pts:
        return 0.0
    return sum(getattr(p, axis) for p in pts) / len(pts)


def reseat_santa():
    santa = bpy.data.objects["SM_Interact_Santa"]
    ceiling = bpy.data.objects["SM_Ceiling"]
    _cx0, _cx1, cy0, _cy1, _cz0, cz1 = world_bounds(ceiling)

    # Sitting figure: local forward is +X; open yard is −Y.
    # Rotate −π/2 so face + legs point toward the open snow.
    santa.rotation_mode = "XYZ"
    santa.rotation_euler = (0.0, 0.0, -math.pi / 2)
    santa.scale = (1.0, 1.0, 1.0)
    bpy.context.view_layer.update()

    # Target seated height ~0.9 m from boot soles to hat.
    x0, x1, y0, y1, z0, z1 = world_bounds(santa)
    height = z1 - z0
    s = 0.92 / max(height, 1e-4)
    santa.scale = (s, s, s)
    bpy.context.view_layer.update()

    pts = local_points(santa)
    zmin = min(p.z for p in pts)
    zmax = max(p.z for p in pts)
    span = zmax - zmin
    feet = [p for p in pts if p.z <= zmin + span * 0.18]
    seat = [p for p in pts if zmin + span * 0.28 <= p.z <= zmin + span * 0.42]
    # Local seat center and farthest foot toward +Y (forward before rot).
    seat_local = Vector((avg(seat, "x"), avg(seat, "y"), avg(seat, "z")))
    foot_forward = max(feet, key=lambda p: p.x)

    # Place so rotated seat sits on the open lip; legs hang past cy0 into the yard.
    # After Z=−π/2, local +X maps to world −Y.
    edge_y = cy0
    roof_z = cz1 + 0.005
    # Halfway toward the left roof edge (−X when facing the yard).
    left_x = world_bounds(ceiling)[0] + 0.55
    santa.location = (0.5 * left_x, edge_y, roof_z)
    bpy.context.view_layer.update()

    seat_world = santa.matrix_world @ seat_local
    # Keep a bit of the seat pad on the roof, rest of thighs/legs out.
    santa.location.x += 0.0 - seat_world.x
    santa.location.y += (edge_y + 0.05) - seat_world.y
    santa.location.z += roof_z - (santa.matrix_world @ Vector((seat_local.x, seat_local.y, zmin + span * 0.32))).z
    bpy.context.view_layer.update()

    # Clear the lintel so boots hang in air past the open face.
    lintel = bpy.data.objects.get("SM_Lintel")
    foot_world = santa.matrix_world @ foot_forward
    if lintel:
        _lx0, _lx1, ly0, _ly1, _lz0, _lz1 = world_bounds(lintel)
        if foot_world.y > ly0 - 0.05:
            santa.location.y -= foot_world.y - (ly0 - 0.12)
            bpy.context.view_layer.update()
            foot_world = santa.matrix_world @ foot_forward
    elif foot_world.y > edge_y - 0.12:
        santa.location.y -= foot_world.y - (edge_y - 0.18)
        bpy.context.view_layer.update()

    x0, x1, y0, y1, z0, z1 = world_bounds(santa)
    empty = bpy.data.objects.get("INT_santa")
    if empty:
        empty.location = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5)
    return {
        "loc": [round(v, 4) for v in santa.location],
        "rot_z": round(santa.rotation_euler.z, 4),
        "scale": round(santa.scale.x, 4),
        "bounds": {"miny": round(y0, 4), "maxy": round(y1, 4), "minz": round(z0, 4), "maxz": round(z1, 4)},
        "edge_y": round(edge_y, 4),
        "foot_y": round((santa.matrix_world @ foot_forward).y, 4),
    }


def move_spawn():
    snow = bpy.data.objects["SM_Snow_Front"]
    sx0, sx1, sy0, sy1, _sz0, sz1 = world_bounds(snow)
    spawn = bpy.data.objects["SPAWN"]
    # Mid snow, a couple metres out from the open posts, facing into the cabin (+Y).
    spawn.location = (0.0, (sy0 + sy1) * 0.5 + 0.35, sz1)
    return [round(v, 4) for v in spawn.location]


def render_preview():
    santa = bpy.data.objects["SM_Interact_Santa"]
    cs = [santa.matrix_world @ Vector(c) for c in santa.bound_box]
    target = Vector((sum(c.x for c in cs) / 8, sum(c.y for c in cs) / 8, sum(c.z for c in cs) / 8))

    cam_data = bpy.data.cameras.get("PreviewSantaCam") or bpy.data.cameras.new("PreviewSantaCam")
    cam_data.lens = 40
    cam_ob = bpy.data.objects.get("PreviewSantaCam")
    if not cam_ob:
        cam_ob = bpy.data.objects.new("PreviewSantaCam", cam_data)
        bpy.context.scene.collection.objects.link(cam_ob)
    # Yard camera looking toward the open face / Santa's front.
    cam_ob.location = Vector((target.x + 0.35, target.y - 3.2, 2.15))
    direction = target - cam_ob.location
    cam_ob.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    light = bpy.data.objects.get("PreviewKey")
    if not light:
        light_data = bpy.data.lights.new("PreviewKey", "AREA")
        light_data.energy = 550
        light_data.size = 5
        light = bpy.data.objects.new("PreviewKey", light_data)
        bpy.context.scene.collection.objects.link(light)
    light.location = Vector((target.x, target.y - 2.5, 4.2))

    scene = bpy.context.scene
    scene.camera = cam_ob
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = PREVIEW
    scene.render.image_settings.file_format = "PNG"
    bpy.ops.render.render(write_still=True)
    return PREVIEW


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
    santa_info = reseat_santa()
    spawn_info = move_spawn()
    preview = render_preview()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND)
    export_glb()
    print(
        "@@JSON@@"
        + json.dumps(
            {
                "ok": True,
                "santa": santa_info,
                "spawn": spawn_info,
                "preview": preview,
                "glb_bytes": os.path.getsize(GLB),
            },
            ensure_ascii=False,
        )
    )


if __name__ == "__main__":
    main()
