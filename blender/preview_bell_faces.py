"""Four views of the gold reward bell so we can see which side has the cherries."""
import os

import bpy
from mathutils import Vector

GLB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "props", "SM_Decor_Bell_web.glb")
OUT = os.path.dirname(os.path.abspath(__file__))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)

scene = bpy.context.scene
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    pass
scene.render.resolution_x = 480
scene.render.resolution_y = 480
scene.render.image_settings.file_format = "PNG"

world = scene.world or bpy.data.worlds.new("World")
scene.world = world
world.use_nodes = True
bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
bg.inputs[0].default_value = (0.85, 0.85, 0.85, 1)

# After glTF import, Blender Z is up. Camera looks along the given axis toward origin.
views = {
    "bell_from_posY": (0.0, 1.6, 0.45),
    "bell_from_negY": (0.0, -1.6, 0.45),
    "bell_from_posX": (1.6, 0.0, 0.45),
    "bell_from_negX": (-1.6, 0.0, 0.45),
}
cam_data = bpy.data.cameras.new("BellCam")
cam_data.lens = 50
cam = bpy.data.objects.new("BellCam", cam_data)
scene.collection.objects.link(cam)
scene.camera = cam
target = Vector((0, 0, 0.35))
for name, loc in views.items():
    cam.location = Vector(loc)
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
print("@@BELL_VIEWS@@")
