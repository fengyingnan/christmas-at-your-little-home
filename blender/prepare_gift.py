"""One gift, split into box and ribbon, light enough to place seven times."""

import os

import bmesh
import bpy

SRC = "/Users/fengyingnan/Downloads/gift box 3d model.glb"
OUT = os.path.join(os.path.dirname(__file__), "props", "SM_Gift_web.glb")
TARGET = 40000


def boot():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def brighten(img):
    pixels = list(img.pixels)
    lifted = []
    for i in range(0, len(pixels), 4):
        value = max(pixels[i], pixels[i + 1], pixels[i + 2])
        value = min(1.0, 0.42 + value * 5.0)
        lifted.extend((value, value, value, 1.0))
    img.pixels.foreach_set(lifted)
    img.pack()


def split_ribbon(ob):
    body = ob.data.materials[0]
    body.name = "M_Gift_Body"
    ribbon = body.copy()
    ribbon.name = "M_Gift_Ribbon"
    ob.data.materials.append(ribbon)
    bm = bmesh.new()
    bm.from_mesh(ob.data)
    for face in bm.faces:
        center = face.calc_center_median()
        on_bow = center.z > 0.64
        on_band = abs(center.x) < 0.07 or abs(center.y) < 0.075
        face.material_index = 1 if on_bow or on_band else 0
    bm.to_mesh(ob.data)
    bm.free()


def main():
    boot()
    bpy.ops.import_scene.gltf(filepath=SRC)
    ob = next(o for o in bpy.data.objects if o.type == "MESH")
    world = ob.matrix_world.copy()
    ob.parent = None
    ob.matrix_world = world
    ob.name = "SM_Gift"
    before = len(ob.data.polygons)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    # Collapse ratio is not linear on this mesh, so take a coarse pass and then hit the target.
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = 0.08
    mod.use_collapse_triangulate = True
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if len(ob.data.polygons) > TARGET:
        mod = ob.modifiers.new("Decimate2", "DECIMATE")
        mod.decimate_type = "COLLAPSE"
        mod.ratio = TARGET / len(ob.data.polygons)
        mod.use_collapse_triangulate = True
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for img in bpy.data.images:
        if img.name.startswith("gift_box") and img.size[0] > 1024:
            img.scale(1024, 1024)
        if "basecolor" in img.name:
            brighten(img)
    split_ribbon(ob)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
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
    print("@@GIFT@@", before, len(ob.data.polygons), os.path.getsize(OUT))


if __name__ == "__main__":
    main()
