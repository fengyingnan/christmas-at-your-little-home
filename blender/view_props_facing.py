"""Orthographic face shots: +X means camera on +X looking -X."""

import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
PROPS = os.path.join(HERE, "props")
OUT = os.path.join(PROPS, "views")
NAMES = ["SM_Sideboard_web.glb", "SM_PhotoWall_web.glb", "SM_Chair_web.glb"]


def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_one(path, name):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    meshes = [ob for ob in bpy.data.objects if ob not in before and ob.type == "MESH"]
    for ob in list(bpy.data.objects):
        if ob not in meshes and ob.type != "CAMERA" and ob.type != "LIGHT":
            if ob.type != "MESH":
                continue
    # join
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    return ob


def world_bounds(ob):
    corners = [ob.matrix_world @ Vector(c) for c in ob.bound_box]
    xs = [c.x for c in corners]
    ys = [c.y for c in corners]
    zs = [c.z for c in corners]
    return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)


def shoot(ob, axis, sign, path):
    x0, x1, y0, y1, z0, z1 = world_bounds(ob)
    cx, cy, cz = (x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5
    span = max(x1 - x0, y1 - y0, z1 - z0)
    dist = span * 1.8
    cam_data = bpy.data.cameras.new("_face")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = span * 1.15
    cam = bpy.data.objects.new("_face", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    if axis == "x":
        cam.location = (cx + sign * dist, cy, cz)
        # +X camera looks −X with Z = −90°; −X camera looks +X with Z = +90°.
        cam.rotation_euler = (math.pi / 2, 0, -math.pi / 2 if sign > 0 else math.pi / 2)
    else:
        cam.location = (cx, cy + sign * dist, cz)
        cam.rotation_euler = (math.pi / 2, 0, math.pi if sign > 0 else 0)
    scene = bpy.context.scene
    scene.camera = cam
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "CYCLES"
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.filepath = path
    scene.render.film_transparent = True
    light = bpy.data.objects.new("_L", bpy.data.lights.new("_L", "AREA"))
    light.data.energy = 80
    light.data.size = 3
    light.location = (cx + 1.2, cy - 1.5, cz + 1.8)
    bpy.context.scene.collection.objects.link(light)
    bpy.ops.render.render(write_still=True)
    light_data = light.data
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)
    bpy.data.objects.remove(light, do_unlink=True)
    bpy.data.lights.remove(light_data)


def main():
    os.makedirs(OUT, exist_ok=True)
    for fname in NAMES:
        clear()
        stem = fname.replace("_web.glb", "")
        ob = import_one(os.path.join(PROPS, fname), stem)
        for axis, sign, tag in (("x", 1, "px"), ("x", -1, "nx"), ("y", 1, "py"), ("y", -1, "ny")):
            shoot(ob, axis, sign, os.path.join(OUT, f"{stem}_{tag}.png"))
            print("wrote", stem, tag)


if __name__ == "__main__":
    main()
