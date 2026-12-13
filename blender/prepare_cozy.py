"""Shrink the Tripo scene to a web mesh and render four side views."""

import os

import bpy
from mathutils import Vector

SRC = os.path.join(os.path.dirname(__file__), "props", "SM_CozyScene.glb")
OUT = os.path.join(os.path.dirname(__file__), "props", "SM_CozyScene_web.glb")
VIEWS = os.path.join(os.path.dirname(__file__), "props", "views")
TARGET_TRIS = 250000


def boot():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def main():
    boot()
    bpy.ops.import_scene.gltf(filepath=SRC)
    meshes = [ob for ob in bpy.data.objects if ob.type == "MESH"]
    before = sum(len(ob.data.polygons) for ob in meshes)
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = "SM_CozyScene"
    ratio = min(1.0, TARGET_TRIS / max(len(ob.data.polygons), 1))
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = ratio
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for img in bpy.data.images:
        if img.size[0] > 2048:
            img.scale(2048, 2048)
    os.makedirs(VIEWS, exist_ok=True)
    bpy.ops.export_scene.gltf(
        filepath=OUT,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=False,
        export_image_format="JPEG",
    )
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_WORKBENCH"
    except TypeError:
        pass
    scene.render.resolution_x = 420
    scene.render.resolution_y = 420
    scene.render.image_settings.file_format = "PNG"
    cam_data = bpy.data.cameras.new("CAM")
    cam_data.type = "ORTHO"
    cam_data.ortho_scale = 2.4
    cam = bpy.data.objects.new("CAM", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    for name, loc in (("px", (3, 0, 0)), ("nx", (-3, 0, 0)), ("py", (0, 3, 0)), ("ny", (0, -3, 0))):
        cam.location = loc
        cam.rotation_euler = (Vector((0, 0, 0.2)) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(VIEWS, name + ".png")
        bpy.ops.render.render(write_still=True)
    print("@@TRIS@@", before, len(ob.data.polygons), "ratio", round(ratio, 6), "out", os.path.getsize(OUT))


if __name__ == "__main__":
    main()
