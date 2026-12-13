"""Turn the placed mailbox 180° so the cherry face points out the door. Location stays put."""
import json
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND = os.path.join(HERE, "room.blend")
GLB = os.path.join(ROOT, "public", "models", "room.glb")

bpy.ops.wm.open_mainfile(filepath=BLEND)
ob = bpy.data.objects["SM_Decor_Mailbox"]
before = [round(v, 4) for v in ob.location]
ob.rotation_mode = "XYZ"
ob.rotation_euler.z += math.pi
ob.location = Vector(before)
after = [round(v, 4) for v in ob.location]
yaw = round(ob.rotation_euler.z, 4)

mx, my, mz = ob.location
cam = bpy.data.objects.get("PreviewDecorCam")
if cam is None:
    cam = bpy.data.objects.new("PreviewDecorCam", bpy.data.cameras.new("PreviewDecorCam"))
    bpy.context.scene.collection.objects.link(cam)
cam.data.lens = 32
cam.location = Vector((mx - 0.2, my + 3.4, mz + 1.35))
cam.rotation_euler = (Vector((mx, my, mz + 0.7)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene = bpy.context.scene
scene.camera = cam
try:
    scene.render.engine = "BLENDER_EEVEE"
except TypeError:
    pass
scene.render.resolution_x = 960
scene.render.resolution_y = 540
scene.render.filepath = os.path.join(HERE, "preview_mailbox_out.png")
scene.render.image_settings.file_format = "PNG"
bpy.ops.render.render(write_still=True)

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
for obj in bpy.context.view_layer.objects:
    obj.select_set(not obj.name.startswith("ENV_") and not obj.name.startswith("Preview"))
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
print("@@JSON@@" + json.dumps({"ok": True, "before": before, "after": after, "yaw": yaw, "glb_bytes": os.path.getsize(GLB)}))
