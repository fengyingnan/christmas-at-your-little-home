"""Keep the tree's small ornaments. Reduce only the heavy foliage and pot."""

import os

import bpy

SRC = "/Users/fengyingnan/Downloads/chritmas tree.glb"
OUT = os.path.join(os.path.dirname(__file__), "props", "SM_Tree_web.glb")
TARGETS = {
    "tripo_part_0": 250000,
    "tripo_part_1": 60000,
}


def boot():
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob, do_unlink=True)


def decimate_to(ob, target):
    faces = len(ob.data.polygons)
    if faces <= target:
        return faces
    mod = ob.modifiers.new("Decimate", "DECIMATE")
    mod.decimate_type = "COLLAPSE"
    mod.ratio = target / faces
    mod.use_collapse_triangulate = True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)
    return len(ob.data.polygons)


def main():
    boot()
    bpy.ops.import_scene.gltf(filepath=SRC)
    meshes = [ob for ob in bpy.data.objects if ob.type == "MESH"]
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = world
    before = sum(len(ob.data.polygons) for ob in meshes)
    kept = {}
    for ob in meshes:
        kept[ob.name] = decimate_to(ob, TARGETS.get(ob.name, 10**9))
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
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
    print("@@TREE@@", before, sum(kept.values()), kept, os.path.getsize(OUT))


if __name__ == "__main__":
    main()
