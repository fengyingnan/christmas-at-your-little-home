"""Render the two broad faces of the envelope so the seal side is obvious."""

import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "props", "SM_Decor_Envelope_web.glb")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
mesh = next(ob for ob in bpy.context.scene.objects if ob.type == "MESH")
bpy.context.view_layer.update()
center = sum((mesh.matrix_world @ Vector(c) for c in mesh.bound_box), Vector()) / 8.0
size = mesh.dimensions.length

scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
except TypeError:
    scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = 640
scene.render.resolution_y = 480
scene.render.image_settings.file_format = "PNG"
if hasattr(scene, "eevee"):
    scene.eevee.taa_render_samples = 8

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.55, 0.58, 0.62, 1)
bg.inputs[1].default_value = 1.0

cam_data = bpy.data.cameras.new("EnvCam")
cam_data.lens = 50
cam = bpy.data.objects.new("EnvCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam

sun_data = bpy.data.lights.new("EnvSun", "SUN")
sun_data.energy = 3
sun = bpy.data.objects.new("EnvSun", sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (0.8, 0.2, 0.4)

for name, loc in (("posX", (2.2, 0, 0.4)), ("negX", (-2.2, 0, 0.4))):
    cam.location = center + Vector(loc) * (size * 0.55)
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(HERE, f"preview_envelope_{name}.png")
    bpy.ops.render.render(write_still=True)
    print("wrote", scene.render.filepath)
