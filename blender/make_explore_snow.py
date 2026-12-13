"""Chunky white EXPLORE letters that read as piled snow, exported for the web."""

import math
import os
import random

import bmesh
import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
GLB = os.path.join(ROOT, "public", "models", "SM_Explore_web.glb")
PREVIEW = os.path.join(HERE, "preview_explore.png")
FONT = "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf"


def noise_images():
    size = 256
    rng = random.Random(7)
    grid = 32
    coarse = [rng.random() for _ in range(grid * grid)]

    def sample(u, v):
        x = (u % 1.0) * (grid - 1)
        y = (v % 1.0) * (grid - 1)
        x0, y0 = int(x), int(y)
        x1, y1 = min(x0 + 1, grid - 1), min(y0 + 1, grid - 1)
        tx, ty = x - x0, y - y0
        a = coarse[y0 * grid + x0]
        b = coarse[y0 * grid + x1]
        c = coarse[y1 * grid + x0]
        d = coarse[y1 * grid + x1]
        return a + (b - a) * tx + (c - a) * ty + (a - b - c + d) * tx * ty

    height = [0.0] * (size * size)
    for y in range(size):
        for x in range(size):
            u, v = x / size, y / size
            grain = rng.random()
            height[y * size + x] = sample(u * 3.0, v * 3.0) * 0.72 + grain * 0.28

    def pix(x, y):
        return height[(y % size) * size + (x % size)]

    rough = bpy.data.images.new("T_Explore_Rough", size, size, alpha=False)
    normal = bpy.data.images.new("T_Explore_Normal", size, size, alpha=False)
    albedo = bpy.data.images.new("T_Explore_Albedo", size, size, alpha=False)
    rb, nb, ab = [], [], []
    strength = 1.6
    for y in range(size):
        for x in range(size):
            h = pix(x, y)
            dx = pix(x + 1, y) - pix(x - 1, y)
            dy = pix(x, y + 1) - pix(x, y - 1)
            nx, ny, nz = -dx * strength, -dy * strength, 1.0
            length = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
            nx, ny, nz = nx / length, ny / length, nz / length
            # Fresh snow sits near sRGB 240, with a cool tint in the grains.
            shade = 0.84 + h * 0.08
            ab.extend((shade * 0.97, shade * 0.99, shade, 1.0))
            rb.extend((0.72 + h * 0.22, 0.72 + h * 0.22, 0.72 + h * 0.22, 1.0))
            nb.extend((nx * 0.5 + 0.5, ny * 0.5 + 0.5, nz * 0.5 + 0.5, 1.0))
    albedo.pixels.foreach_set(ab)
    rough.pixels.foreach_set(rb)
    normal.pixels.foreach_set(nb)
    for image, space in ((albedo, "sRGB"), (rough, "Non-Color"), (normal, "Non-Color")):
        image.colorspace_settings.name = space
        image.pack()
    return albedo, rough, normal


def snow_material(albedo, rough, normal):
    mat = bpy.data.materials.new("M_Explore_Snow")
    mat.use_nodes = True
    tree = mat.node_tree
    bsdf = next(node for node in tree.nodes if node.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Metallic"].default_value = 0.0
    bsdf.inputs["Specular IOR Level"].default_value = 0.28
    if "Sheen Weight" in bsdf.inputs:
        bsdf.inputs["Sheen Weight"].default_value = 0.18
        bsdf.inputs["Sheen Roughness"].default_value = 0.65

    def tex_node(image, x):
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = image
        node.location = (x, 280)
        return node

    albedo_node = tex_node(albedo, -520)
    rough_node = tex_node(rough, -520)
    rough_node.location[1] = 0
    normal_node = tex_node(normal, -520)
    normal_node.location[1] = -280
    normal_map = tree.nodes.new("ShaderNodeNormalMap")
    normal_map.location = (-220, -280)
    normal_map.inputs["Strength"].default_value = 0.35
    tree.links.new(albedo_node.outputs["Color"], bsdf.inputs["Base Color"])
    tree.links.new(rough_node.outputs["Color"], bsdf.inputs["Roughness"])
    tree.links.new(normal_node.outputs["Color"], normal_map.inputs["Color"])
    tree.links.new(normal_map.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    curve = bpy.data.curves.new("EXPLORE", "FONT")
    curve.body = "EXPLORE"
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = 0.34
    curve.extrude = 0.16
    curve.bevel_depth = 0.028
    curve.bevel_resolution = 2
    curve.space_character = 0.92
    curve.font = bpy.data.fonts.load(FONT)
    ob = bpy.data.objects.new("SM_Explore", curve)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        converted = bpy.ops.object.convert(target="MESH")
    if converted != {"FINISHED"}:
        raise RuntimeError(f"convert failed: {converted}")

    sub = ob.modifiers.new("Sub", "SUBSURF")
    sub.levels = 1
    clump = bpy.data.textures.new("SnowClump", "CLOUDS")
    clump.noise_scale = 0.22
    grain = bpy.data.textures.new("SnowGrain", "CLOUDS")
    grain.noise_scale = 0.05
    for name, texture, strength in (("Clump", clump, 0.018), ("Grain", grain, 0.007)):
        mod = ob.modifiers.new(name, "DISPLACE")
        mod.texture = texture
        mod.strength = strength
        mod.mid_level = 0.45
    with bpy.context.temp_override(object=ob, active_object=ob, selected_objects=[ob], selected_editable_objects=[ob]):
        for name in [mod.name for mod in ob.modifiers]:
            applied = bpy.ops.object.modifier_apply(modifier=name)
            if applied != {"FINISHED"}:
                raise RuntimeError(f"apply {name} failed: {applied}")
    mesh = ob.data
    for poly in mesh.polygons:
        poly.use_smooth = True
    bm = bmesh.new()
    bm.from_mesh(mesh)
    uv_layer = bm.loops.layers.uv.new("UVMap")
    xs = [vert.co.x for vert in bm.verts]
    zs = [vert.co.z for vert in bm.verts]
    span = max(max(xs) - min(xs), max(zs) - min(zs), 0.001)
    origin_x = (min(xs) + max(xs)) * 0.5
    origin_z = (min(zs) + max(zs)) * 0.5
    for face in bm.faces:
        for loop in face.loops:
            co = loop.vert.co
            loop[uv_layer].uv = ((co.x - origin_x) / span + 0.5, (co.z - origin_z) / span + 0.5)
    ys = [vert.co.y for vert in bm.verts]
    center = Vector(((min(xs) + max(xs)) * 0.5, (min(ys) + max(ys)) * 0.5, (min(zs) + max(zs)) * 0.5))
    for vert in bm.verts:
        vert.co -= center
        x, y, z = vert.co.x, vert.co.y, vert.co.z
        vert.co.x = x
        vert.co.y = -z
        vert.co.z = y
    bmesh.ops.reverse_faces(bm, faces=bm.faces)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()

    albedo, rough, normal = noise_images()
    ob.data.materials.append(snow_material(albedo, rough, normal))
    ob.location = (0, 0, 0)
    bpy.context.view_layer.update()

    tris = sum(max(len(poly.vertices) - 2, 0) for poly in ob.data.polygons)
    bpy.ops.export_scene.gltf(filepath=GLB, export_format="GLB", use_selection=True, export_apply=True)
    return tris


def preview():
    scene = bpy.context.scene
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 720
    scene.render.resolution_y = 280
    scene.render.film_transparent = False
    world = bpy.data.worlds.new("W_Preview")
    scene.world = world
    world.use_nodes = True
    bg = next(node for node in world.node_tree.nodes if node.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.08, 0.09, 0.11, 1)
    bg.inputs["Strength"].default_value = 1.0
    ob = bpy.data.objects["SM_Explore"]
    center = sum((ob.matrix_world @ Vector(corner) for corner in ob.bound_box), Vector()) / 8.0
    print("dims", [round(v, 3) for v in ob.dimensions], "center", [round(v, 3) for v in center])
    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 50
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    dist = max(ob.dimensions.x, ob.dimensions.z) * 1.6
    cam.location = center + Vector((0.0, -dist, ob.dimensions.z * 0.05))
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    key = bpy.data.lights.new("Key", "AREA")
    key.energy = 250
    key_ob = bpy.data.objects.new("Key", key)
    scene.collection.objects.link(key_ob)
    key_ob.location = center + Vector((0.8, -1.2, 1.4))
    scene.render.filepath = PREVIEW
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    count = build()
    preview()
    print(f"@@JSON@@ {{\"tris\": {count}, \"glb\": \"{GLB}\"}}")
