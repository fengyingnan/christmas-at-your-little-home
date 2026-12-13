"""Step 1: the cabin shell.

The front wall (low Y) is open onto a warm snowy yard.
The other three walls stay. The player still walks inside.

Real scale, 1 unit = 1 m. Floor top is z = 0.
Empties SPAWN and INT_<id> are the game contract (see src/game/world.ts).
Interior props and the tree arrive as Tripo glTF files. Import them into this
.blend, parent each to its INT_ empty, sit the base on the floor, and scale in
meters. The game only loads the room exported after that. Do not model those
props here.

  blender -b --factory-startup -P build_room.py
"""

import json
import math
import os
import sys

import bmesh
import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
BLEND_PATH = os.path.join(HERE, "room.blend")
GLB_PATH = os.path.join(ROOT, "public", "models", "room.glb")
PREVIEW_PATH = os.path.join(HERE, "preview_room.png")

# Interior faces. The open volume the player walks in.
# Floor occupies z = 0..FLOOR, so the mesh rests on the ground and the walk surface is z = FLOOR.
X0, X1 = -2.70, 2.70
Y0, Y1 = 0.30, 4.90
FLOOR = 0.08
Z1 = 2.73
T = 0.16

# Window in the back wall (+Y).
WX0, WX1 = -1.00, 1.00
WZ0, WZ1 = 0.95, 2.20

# Fireplace in the left wall (-X), toward the back.
FY0, FY1 = 3.15, 4.35
FZ0, FZ1 = 0.32, 1.20


def boot():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = 1.0
    scene.unit_settings.length_unit = "METERS"
    scene["game"] = "christmas-at-your-little-home"
    scene["step"] = "01-shell-open"
    world = bpy.data.worlds.new("W_Dusk")
    scene.world = world
    world.use_nodes = True
    bg = next(n for n in world.node_tree.nodes if n.type == "BACKGROUND")
    bg.inputs["Color"].default_value = (0.62, 0.36, 0.20, 1.0)
    bg.inputs["Strength"].default_value = 0.55
    return scene


def collection(name):
    col = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col


def pbr_maps_material(name, base_name, rough_name, normal_name, fallback_color, fallback_rough, strength=1.0):
    mat = bpy.data.materials.new(name)
    nt = mat.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*fallback_color, 1.0)
    bsdf.inputs["Roughness"].default_value = fallback_rough
    bsdf.inputs["Metallic"].default_value = 0.0
    tex_dir = os.path.join(HERE, "textures")

    def tex(filename, colorspace, loc):
        image = bpy.data.images.load(os.path.join(tex_dir, filename), check_existing=True)
        image.colorspace_settings.name = colorspace
        node = nt.nodes.new("ShaderNodeTexImage")
        node.image = image
        node.extension = "REPEAT"
        node.interpolation = "Smart"
        node.location = loc
        return node

    base = tex(base_name, "sRGB", (-640, 260))
    rough = tex(rough_name, "Non-Color", (-640, 0))
    nor = tex(normal_name, "Non-Color", (-640, -280))
    nmap = nt.nodes.new("ShaderNodeNormalMap")
    nmap.location = (-300, -280)
    nmap.inputs["Strength"].default_value = strength
    nt.links.new(base.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(rough.outputs["Color"], bsdf.inputs["Roughness"])
    nt.links.new(nor.outputs["Color"], nmap.inputs["Color"])
    nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def plaster_material():
    """Cream frosted plaster for the ceiling."""
    return pbr_maps_material(
        "M_Wall_Plaster",
        "T_Wall_BaseColor.png",
        "T_Wall_Roughness.png",
        "T_Wall_Normal.png",
        (0.904, 0.863, 0.783),
        0.88,
    )


def hardwood_material():
    """Light oak planks from the user's floor reference. Shared by floor and walls."""
    return pbr_maps_material(
        "M_Hardwood",
        "T_Wood_BaseColor.png",
        "T_Wood_Roughness.png",
        "T_Wood_Normal.png",
        (0.55, 0.40, 0.24),
        0.55,
        strength=0.85,
    )


def project_box_uvs(ob, u_meters, v_meters):
    """Axis projection. For walls, U runs along the wall and V is height so planks stay horizontal."""
    mesh = ob.data
    while mesh.uv_layers:
        mesh.uv_layers.remove(mesh.uv_layers[0])
    uv = mesh.uv_layers.new(name="UVMap")
    for poly in mesh.polygons:
        n = poly.normal
        dominant = max(range(3), key=lambda axis: abs(n[axis]))
        for loop_index in poly.loop_indices:
            co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            if dominant == 0:
                u, v = co.y, co.z
            elif dominant == 1:
                u, v = co.x, co.z
            else:
                u, v = co.x, co.y
            uv.data[loop_index].uv = (u / u_meters, v / v_meters)


def material(name, color, roughness, transmission=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = 0.0
    if transmission:
        bsdf.inputs["Alpha"].default_value = transmission
        mat.surface_render_method = "BLENDED"
    return mat


def finish_mesh(bm, name, mat, col, collider_only=False):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = False
    ob = bpy.data.objects.new(name, mesh)
    ob.data.materials.append(mat)
    col.objects.link(ob)
    if collider_only:
        ob.hide_render = True
        ob.display_type = "WIRE"
        ob["collider"] = 1
    return ob


def add_wall_y(name, x0, x1, y0, y1, z0, z1, hole, mat, col):
    """One closed wall. Thickness runs along Y. hole is (x0, x1, z0, z1) or None."""
    bm = bmesh.new()

    def V(x, y, z):
        return bm.verts.new((x, y, z))

    def quad(*verts):
        bm.faces.new(verts)

    if hole is None:
        a = [V(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
        # a: 0 (x0,y0,z0), 1 (x1,y0,z0), 2 (x0,y1,z0), 3 (x1,y1,z0),
        #    4 (x0,y0,z1), 5 (x1,y0,z1), 6 (x0,y1,z1), 7 (x1,y1,z1)
        quad(a[0], a[2], a[3], a[1])
        quad(a[4], a[5], a[7], a[6])
        quad(a[0], a[1], a[5], a[4])
        quad(a[1], a[3], a[7], a[5])
        quad(a[3], a[2], a[6], a[7])
        quad(a[2], a[0], a[4], a[6])
        return finish_mesh(bm, name, mat, col)

    hx0, hx1, hz0, hz1 = hole

    def layer(y):
        return dict(
            o00=V(x0, y, z0), o10=V(x1, y, z0), o11=V(x1, y, z1), o01=V(x0, y, z1),
            h00=V(hx0, y, hz0), h10=V(hx1, y, hz0), h11=V(hx1, y, hz1), h01=V(hx0, y, hz1),
        )

    A, B = layer(y0), layer(y1)
    # Faces at each end of the thickness, four quads around the hole.
    quad(A["o00"], A["o10"], A["h10"], A["h00"])
    quad(A["h01"], A["h11"], A["o11"], A["o01"])
    quad(A["o00"], A["h00"], A["h01"], A["o01"])
    quad(A["h10"], A["o10"], A["o11"], A["h11"])
    quad(B["o10"], B["o00"], B["h00"], B["h10"])
    quad(B["h11"], B["h01"], B["o01"], B["o11"])
    quad(B["h00"], B["o00"], B["o01"], B["h01"])
    quad(B["o10"], B["h10"], B["h11"], B["o11"])
    # Outer shell.
    quad(A["o00"], B["o00"], B["o10"], A["o10"])
    quad(A["o11"], A["o01"], B["o01"], B["o11"])
    quad(A["o01"], A["o00"], B["o00"], B["o01"])
    quad(A["o10"], B["o10"], B["o11"], A["o11"])
    # Hole tunnel.
    quad(A["h00"], B["h00"], B["h10"], A["h10"])
    quad(A["h11"], A["h01"], B["h01"], B["h11"])
    quad(A["h01"], A["h00"], B["h00"], B["h01"])
    quad(A["h10"], B["h10"], B["h11"], A["h11"])
    return finish_mesh(bm, name, mat, col)


def add_wall_x(name, x0, x1, y0, y1, z0, z1, hole, mat, col):
    """One closed wall. Thickness runs along X. hole is (y0, y1, z0, z1) or None."""
    bm = bmesh.new()

    def V(x, y, z):
        return bm.verts.new((x, y, z))

    def quad(*verts):
        bm.faces.new(verts)

    if hole is None:
        a = [V(x, y, z) for z in (z0, z1) for x in (x0, x1) for y in (y0, y1)]
        quad(a[0], a[1], a[3], a[2])
        quad(a[4], a[6], a[7], a[5])
        quad(a[0], a[2], a[6], a[4])
        quad(a[0], a[4], a[5], a[1])
        quad(a[1], a[5], a[7], a[3])
        quad(a[3], a[7], a[6], a[2])
        return finish_mesh(bm, name, mat, col)

    hy0, hy1, hz0, hz1 = hole

    def layer(x):
        return dict(
            o00=V(x, y0, z0), o10=V(x, y1, z0), o11=V(x, y1, z1), o01=V(x, y0, z1),
            h00=V(x, hy0, hz0), h10=V(x, hy1, hz0), h11=V(x, hy1, hz1), h01=V(x, hy0, hz1),
        )

    A, B = layer(x0), layer(x1)
    quad(A["o00"], A["h00"], A["h10"], A["o10"])
    quad(A["h01"], A["o01"], A["o11"], A["h11"])
    quad(A["o00"], A["o01"], A["h01"], A["h00"])
    quad(A["h10"], A["h11"], A["o11"], A["o10"])
    quad(B["o10"], B["h10"], B["h00"], B["o00"])
    quad(B["h11"], B["o11"], B["o01"], B["h01"])
    quad(B["h00"], B["h01"], B["o01"], B["o00"])
    quad(B["o10"], B["o11"], B["h11"], B["h10"])
    quad(A["o00"], B["o00"], B["o01"], A["o01"])
    quad(A["o11"], B["o11"], B["o10"], A["o10"])
    quad(A["o10"], B["o10"], B["o00"], A["o00"])
    quad(A["o01"], B["o01"], B["o11"], A["o11"])
    quad(A["h00"], A["h01"], B["h01"], B["h00"])
    quad(A["h11"], B["h11"], B["h10"], A["h10"])
    quad(A["h10"], B["h10"], B["h00"], A["h00"])
    quad(A["h01"], A["h11"], B["h11"], B["h01"])
    return finish_mesh(bm, name, mat, col)


def add_box(name, bounds, mat, col, collider_only=False):
    x0, x1, y0, y1, z0, z1 = bounds
    x0, x1 = sorted((x0, x1))
    y0, y1 = sorted((y0, y1))
    z0, z1 = sorted((z0, z1))
    dx, dy, dz = x1 - x0, y1 - y0, z1 - z0
    if dx <= 0 or dy <= 0 or dz <= 0:
        raise ValueError(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= dx
        v.co.y *= dy
        v.co.z *= dz
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for poly in mesh.polygons:
        poly.use_smooth = False
    ob = bpy.data.objects.new(name, mesh)
    ob.location = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
    ob.data.materials.append(mat)
    col.objects.link(ob)
    if collider_only:
        ob.hide_render = True
        ob.display_type = "WIRE"
        ob["collider"] = 1
    return ob


def _shift_new(bm, start, offset):
    for vert in list(bm.verts)[start:]:
        vert.co.x += offset[0]
        vert.co.y += offset[1]
        vert.co.z += offset[2]


def add_mound(name, x, y, radius, mat, col):
    """Snow mound. Bottom sits inside the yard slab (top at z = 0.05)."""
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=1, radius=radius)
    _shift_new(bm, 0, (x, y, 0.02 + radius))
    return finish_mesh(bm, name, mat, col)


def add_pine(name, x, y, height, leaf_mat, col):
    bm = bmesh.new()
    trunk_h = height * 0.22
    bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.06, radius2=0.04, depth=trunk_h)
    _shift_new(bm, 0, (0, 0, 0.035 + trunk_h * 0.5))
    for radius, thick, zfrac in ((0.52, 0.40, 0.40), (0.36, 0.34, 0.62), (0.20, 0.30, 0.84)):
        start = len(bm.verts)
        bmesh.ops.create_cone(
            bm, cap_ends=True, segments=8,
            radius1=radius * height / 3.0, radius2=0.015, depth=thick * height,
        )
        _shift_new(bm, start, (0, 0, zfrac * height))
    ob = finish_mesh(bm, name, leaf_mat, col)
    ob.location = (x, y, 0)
    return ob


def empty(name, loc, col, size=0.18):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_type = "PLAIN_AXES"
    ob.empty_display_size = size
    ob.location = loc
    col.objects.link(ob)
    return ob


def light(name, kind, loc, energy, color, col, rotation=None, size=1.0, size_y=None):
    data = bpy.data.lights.new(name, kind)
    data.energy = energy
    data.color = color
    if kind == "AREA":
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = size_y or size
    if kind == "POINT":
        data.shadow_soft_size = 0.15
    if kind == "SUN":
        data.angle = math.radians(1.5)
    ob = bpy.data.objects.new(name, data)
    ob.location = loc
    if rotation:
        ob.rotation_euler = rotation
    col.objects.link(ob)
    return ob


def build():
    scene = boot()
    arch = collection("Architecture")
    collide = collection("Collision")
    interact = collection("Interact")
    lights = collection("Lighting")
    cams = collection("Cameras")

    plaster = plaster_material()
    hardwood = hardwood_material()
    wood = material("M_Trim_Wood", (0.28, 0.15, 0.07), 0.48)
    stone = material("M_Hearth_Stone", (0.10, 0.095, 0.09), 0.55)
    soot = material("M_Firebox", (0.03, 0.025, 0.022), 0.8)
    glass = material("M_Window_Glass", (0.62, 0.74, 0.86), 0.08, transmission=0.35)
    snow = material("M_Snow", (0.93, 0.89, 0.84), 0.78)
    pine = material("M_Pine", (0.10, 0.20, 0.09), 0.7)
    invisible = material("M_Collision", (1, 0, 1), 1.0)

    # Walk surface is z = FLOOR. Trim bites into the walls so faces are not coplanar.
    # Texture is 2:1; about 2.4 m along the grain and 1.2 m across the planks per tile.
    add_box("SM_Floor", (X0 - T, X1 + T, Y0 - T, Y1 + T, 0.0, FLOOR), hardwood, arch)
    add_box("SM_Ceiling", (X0 - T, X1 + T, Y0 - T, Y1 + T, Z1, Z1 + 0.10), plaster, arch)
    add_wall_x("SM_Wall_Right", X1, X1 + T, Y0, Y1, FLOOR, Z1, None, hardwood, arch)
    add_wall_y("SM_Wall_Back", X0, X1, Y1, Y1 + T, FLOOR, Z1, (WX0, WX1, WZ0, WZ1), hardwood, arch)
    add_wall_x("SM_Wall_Left", X0 - T, X0, Y0, Y1, FLOOR, Z1, None, hardwood, arch)
    project_box_uvs(bpy.data.objects["SM_Floor"], 2.4, 1.2)
    for name in ("SM_Wall_Left", "SM_Wall_Right", "SM_Wall_Back"):
        project_box_uvs(bpy.data.objects[name], 2.4, 1.2)
    project_box_uvs(bpy.data.objects["SM_Ceiling"], 0.55, 0.55)
    add_box("SM_Window_Sill", (WX0 - 0.04, WX1 + 0.04, Y1 - 0.10, Y1 + 0.03, WZ0 - 0.045, WZ0 + 0.012), wood, arch)
    add_box("SM_Window_Glass", (WX0 + 0.0015, WX1 - 0.0015, Y1 + T * 0.42, Y1 + T * 0.58, WZ0 + 0.0015, WZ1 - 0.0015), glass, arch)

    lip = 0.012
    bury = 0.012
    board_z0 = FLOOR - 0.02
    board_z1 = FLOOR + 0.10
    add_box("SM_Baseboard_Back", (X0 + lip, X1 - lip, Y1 - lip, Y1 + bury, board_z0, board_z1), wood, arch)
    add_box("SM_Baseboard_Right", (X1 - lip, X1 + bury, Y0 + 0.12, Y1 - lip, board_z0, board_z1), wood, arch)
    add_box("SM_Baseboard_Left", (X0 - bury, X0 + lip, Y0 + 0.12, Y1 - lip, board_z0, board_z1), wood, arch)

    add_box("SM_Beam", (X0 + 0.08, X1 - 0.08, 2.35, 2.52, Z1 - 0.14, Z1 + 0.02), wood, arch)
    # Timber frame around the open front, biting into the ceiling and the side walls.
    add_box("SM_Lintel", (X0 - 0.04, X1 + 0.04, Y0 - 0.06, Y0 + 0.10, Z1 - 0.16, Z1 + 0.03), wood, arch)
    add_box("SM_Post_L", (X0 - 0.06, X0 + 0.10, Y0 - 0.05, Y0 + 0.08, FLOOR - 0.02, Z1 - 0.08), wood, arch)
    add_box("SM_Post_R", (X1 - 0.10, X1 + 0.06, Y0 - 0.05, Y0 + 0.08, FLOOR - 0.02, Z1 - 0.08), wood, arch)

    add_box("COL_Wall_Back", (X0, X1, Y1, Y1 + T, FLOOR, Z1), invisible, collide, True)
    add_box("COL_Wall_Left", (X0 - T, X0, Y0, Y1, FLOOR, Z1), invisible, collide, True)
    add_box("COL_Wall_Right", (X1, X1 + T, Y0, Y1, FLOOR, Z1), invisible, collide, True)

    empty("SPAWN", (0.0, 1.45, FLOOR), interact, 0.28)
    empty("INT_tree", (1.35, 3.85, FLOOR), interact)
    empty("INT_snowglobe", (-0.35, 2.35, FLOOR), interact, 0.12)
    empty("INT_musicbox", (-0.95, 2.15, FLOOR), interact, 0.12)
    empty("INT_teddy", (1.85, 2.15, FLOOR), interact, 0.12)
    empty("INT_photos", (2.55, 2.40, 1.35), interact, 0.12)
    empty("INT_stocking", (-2.52, 3.75, 0.85), interact, 0.12)
    empty("INT_mug", (0.15, 2.15, FLOOR), interact, 0.12)

    light("L_Window", "AREA", ((WX0 + WX1) / 2, Y1 - 0.35, (WZ0 + WZ1) / 2), 8, (1.0, 0.82, 0.62), lights, (math.radians(90), 0, 0), 0.4, 0.25)
    light("L_Sun", "SUN", (0.0, 0.0, 5.5), 3.2, (1.0, 0.72, 0.42), lights, (math.radians(-62), 0, math.radians(8)))
    light("L_Fire", "POINT", (X0 + 0.18, (FY0 + FY1) / 2, (FZ0 + FZ1) / 2), 40, (1.0, 0.45, 0.16), lights)
    light("L_Fill", "POINT", (0.4, 2.2, 1.85), 25, (1.0, 0.88, 0.74), lights)

    # Doorway clearing is the snow that used to sit in front of the open wall. Slide the house onto its middle.
    clear_y0, clear_y1 = Y0 - 7.2, Y0 - T - 0.0015
    dy = (clear_y0 + clear_y1) / 2 - ((Y0 - T) + (Y1 + T)) / 2
    for col in (arch, collide, interact):
        for ob in col.objects:
            ob.location.y += dy
    for name in ("L_Window", "L_Fire", "L_Fill"):
        bpy.data.objects[name].location.y += dy
    bpy.context.view_layer.update()

    yard = collection("Exterior")
    shell = [ob for ob in arch.objects if ob.type == "MESH"]
    pts = [ob.matrix_world @ Vector(corner) for ob in shell for corner in ob.bound_box]
    fx0, fx1 = min(p.x for p in pts), max(p.x for p in pts)
    fy0, fy1 = min(p.y for p in pts), max(p.y for p in pts)
    margin = 4.0
    gap = 0.0015
    px0, px1 = fx0 - margin, fx1 + margin
    py0, py1 = fy0 - margin, fy1 + margin
    add_box("SM_Snow_Front", (px0, px1, py0, fy0 - gap, 0.0, 0.05), snow, yard)
    add_box("SM_Snow_Back", (px0, px1, fy1 + gap, py1, 0.0, 0.05), snow, yard)
    add_box("SM_Snow_Left", (px0, fx0 - gap, fy0 + gap, fy1 - gap, 0.0, 0.05), snow, yard)
    add_box("SM_Snow_Right", (fx1 + gap, px1, fy0 + gap, fy1 - gap, 0.0, 0.05), snow, yard)
    add_box("SM_Snow_Bank", (WX0 - 1.4, WX1 + 1.4, fy1 + 0.35, fy1 + 0.5, 0.03, 1.55), snow, yard)
    add_mound("SM_Snow_Mound_L", fx0 - 1.8, (fy0 + fy1) / 2, 0.55, snow, yard)
    add_mound("SM_Snow_Mound_R", fx1 + 1.6, fy1 + 1.4, 0.4, snow, yard)
    add_pine("SM_Pine_L", fx0 + 0.4, fy0 - 1.8, 1.7, pine, yard)
    add_pine("SM_Pine_R", fx1 - 0.2, fy0 - 1.5, 2.3, pine, yard)
    add_pine("SM_Pine_Far", fx1 + 1.8, fy0 - 3.2, 2.8, pine, yard)

    place_tree(arch, collide, invisible)
    place_reference_furniture(arch, collide, invisible)
    place_wall_pieces(arch, collide, invisible)

    sun = bpy.data.objects["L_Sun"]
    sun.location = (1.2, fy0 - 5.5, 5.5)

    cam_data = bpy.data.cameras.new("CAM_Preview")
    cam_data.lens = 24
    cam_data.clip_start = 0.05
    cam_data.clip_end = 40
    cam = bpy.data.objects.new("CAM_Preview", cam_data)
    cam.location = (1.15, fy0 - 4.6, 1.7)
    target = Vector(((fx0 + fx1) / 2, (fy0 + fy1) / 2, 1.15))
    cam.rotation_euler = (target - cam.location).to_track_quat("-Z", "Y").to_euler()
    cams.objects.link(cam)
    scene.camera = cam

    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except TypeError:
        pass
    scene.view_settings.exposure = 0.85
    return scene


def place_cozy_scene(arch, collide, invisible):
    """The Tripo arrangement sits on the floor against the right wall. It is not interactive."""
    path = os.path.join(HERE, "props", "SM_CozyScene_web.glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported = [ob for ob in bpy.data.objects if ob not in before]
    meshes = [ob for ob in imported if ob.type == "MESH"]
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = world
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    scene_ob = bpy.context.view_layer.objects.active
    scene_ob.name = "SM_CozyScene"
    for extra in imported:
        if extra != scene_ob and extra.name in bpy.data.objects:
            bpy.data.objects.remove(extra, do_unlink=True)
    for col in list(scene_ob.users_collection):
        col.objects.unlink(scene_ob)
    arch.objects.link(scene_ob)
    # The back is placed on the right wall, then the group is turned so the seat faces the room.
    scene_ob.rotation_euler = (0.0, 0.0, math.pi)
    scene_ob.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()

    def bounds(ob):
        pts = [ob.matrix_world @ Vector(corner) for corner in ob.bound_box]
        return (
            min(p.x for p in pts), max(p.x for p in pts),
            min(p.y for p in pts), max(p.y for p in pts),
            min(p.z for p in pts), max(p.z for p in pts),
        )

    height = bounds(scene_ob)[5] - bounds(scene_ob)[4]
    target = (Z1 - FLOOR) * 0.5
    scene_ob.scale = (target / height, target / height, target / height)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, _z1 = bounds(scene_ob)
    wall = bpy.data.objects["SM_Wall_Right"]
    wx0, _wx1, wy0, wy1, _wz0, _wz1 = bounds(wall)
    scene_ob.location.x += (wx0 - 0.008) - x1
    scene_ob.location.y += ((wy0 + wy1) * 0.5) - ((y0 + y1) * 0.5)
    scene_ob.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = bounds(scene_ob)
    add_box("COL_CozyScene", (x0 + 0.05, x1 - 0.02, y0 + 0.08, y1 - 0.08, FLOOR, z0 + (z1 - z0) * 0.45), invisible, collide, True)
    center = Vector(((x0 + x1) * 0.5, (y0 + y1) * 0.5, (z0 + z1) * 0.5))
    spin = Matrix.Rotation(math.pi, 4, "Z")
    scene_ob.matrix_world = Matrix.Translation(center) @ spin @ Matrix.Translation(-center) @ scene_ob.matrix_world


def place_tree(arch, collide, invisible):
    """Christmas tree in the back-right corner. Its tip reaches the ceiling."""
    path = os.path.join(HERE, "props", "SM_Tree_web.glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported = [ob for ob in bpy.data.objects if ob not in before]
    meshes = [ob for ob in imported if ob.type == "MESH"]
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = world
        for col in list(ob.users_collection):
            col.objects.unlink(ob)
        arch.objects.link(ob)
        if not ob.name.startswith("SM_Tree"):
            ob.name = "SM_Tree_" + ob.name
    for extra in imported:
        if extra.type != "MESH" and extra.name in bpy.data.objects:
            bpy.data.objects.remove(extra, do_unlink=True)

    def world_bounds(obs):
        xs, ys, zs = [], [], []
        for ob in obs:
            for corner in ob.bound_box:
                point = ob.matrix_world @ Vector(corner)
                xs.append(point.x)
                ys.append(point.y)
                zs.append(point.z)
        return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(meshes)
    target = (Z1 - 0.01) - FLOOR
    factor = target / (z1 - z0)
    base = Vector(((x0 + x1) * 0.5, (y0 + y1) * 0.5, z0))
    scale = Matrix.Scale(factor, 4)
    for ob in meshes:
        ob.matrix_world = Matrix.Translation(base) @ scale @ Matrix.Translation(-base) @ ob.matrix_world
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds(meshes)
    right = bpy.data.objects["SM_Wall_Right"]
    back = bpy.data.objects["SM_Wall_Back"]
    wall_x = min((right.matrix_world @ Vector(c)).x for c in right.bound_box)
    wall_y = min((back.matrix_world @ Vector(c)).y for c in back.bound_box)
    shift = Vector((wall_x - 0.02 - x1, wall_y - 0.02 - y1, FLOOR - z0))
    for ob in meshes:
        ob.matrix_world = Matrix.Translation(shift) @ ob.matrix_world
    bpy.context.view_layer.update()
    x0, x1, y0, y1, _z0, _z1 = world_bounds(meshes)
    anchor = bpy.data.objects["INT_tree"]
    anchor.location = ((x0 + x1) * 0.5, (y0 + y1) * 0.5, FLOOR)
    add_box(
        "COL_Tree",
        (x0 + 0.12, x1 - 0.12, y0 + 0.12, y1 - 0.12, FLOOR, FLOOR + target * 0.4),
        invisible,
        collide,
        True,
    )


def place_gifts(arch, collide, invisible):
    """Seven gifts at the tree's feet. Five large ones sit on the floor; two small ones sit on the largest."""
    path = os.path.join(HERE, "props", "SM_Gift_web.glb")
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported = [ob for ob in bpy.data.objects if ob not in before]
    src = next(ob for ob in imported if ob.type == "MESH")
    world = src.matrix_world.copy()
    src.parent = None
    src.matrix_world = world
    for extra in imported:
        if extra != src and extra.name in bpy.data.objects:
            bpy.data.objects.remove(extra, do_unlink=True)
    for col in list(src.users_collection):
        col.objects.unlink(src)
    arch.objects.link(src)

    boxes = {
        "red": (0.78, 0.08, 0.10),
        "yellow": (0.93, 0.66, 0.08),
        "green": (0.10, 0.40, 0.16),
        "white": (0.94, 0.91, 0.86),
    }
    ribbons = {
        "white": (0.97, 0.95, 0.92),
        "red": (0.84, 0.05, 0.07),
        "yellow": (0.96, 0.74, 0.10),
        "green": (0.08, 0.46, 0.20),
    }
    # box, ribbon, height, dx, dy, yaw, support index or None
    specs = [
        ("red", "white", 0.34, -0.16, -0.10, 0.45, None),
        ("yellow", "red", 0.42, 0.14, -0.14, -0.40, None),
        ("green", "yellow", 0.27, 0.00, 0.08, 1.10, None),
        ("white", "green", 0.31, 0.22, 0.02, 0.20, None),
        ("red", "yellow", 0.23, -0.26, 0.04, -0.90, None),
        ("green", "white", 0.16, 0.03, -0.02, 0.65, 1),
        ("yellow", "red", 0.14, -0.02, 0.02, -0.35, 0),
    ]

    def base_color_node(mat):
        bsdf = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
        node = bsdf.inputs["Base Color"].links[0].from_node
        while node.type != "TEX_IMAGE":
            incoming = next(sock for sock in node.inputs if sock.is_linked)
            node = incoming.links[0].from_node
        return node

    source_image = base_color_node(src.data.materials[0]).image
    pixels = list(source_image.pixels)
    tinted = {}

    def tint(color, name):
        if name in tinted:
            return tinted[name]
        image = bpy.data.images.new(name, source_image.size[0], source_image.size[1], alpha=True)
        painted = []
        for i in range(0, len(pixels), 4):
            value = max(pixels[i], pixels[i + 1], pixels[i + 2])
            painted.extend((value * color[0], value * color[1], value * color[2], 1.0))
        image.pixels.foreach_set(painted)
        image.pack()
        tinted[name] = image
        return image

    materials = {}

    def colored(kind, color_name, color):
        key = (kind, color_name)
        if key in materials:
            return materials[key]
        mat = src.data.materials[0 if kind == "box" else 1].copy()
        mat.name = f"M_Gift_{kind}_{color_name}"
        base_color_node(mat).image = tint(color, f"T_Gift_{kind}_{color_name}")
        materials[key] = mat
        return mat

    def world_bounds(obs):
        xs, ys, zs = [], [], []
        for ob in obs:
            for corner in ob.bound_box:
                point = ob.matrix_world @ Vector(corner)
                xs.append(point.x)
                ys.append(point.y)
                zs.append(point.z)
        return min(xs), max(xs), min(ys), max(ys), min(zs), max(zs)

    trees = [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.name.startswith("SM_Tree")]
    tx0, tx1, ty0, _ty1, _tz0, _tz1 = world_bounds(trees)
    # Just off the skirt's room-facing left edge, on the open floor beside the sofa arrangement.
    origin_x = tx0 - 0.28
    origin_y = ty0 - 0.10
    local_h = max(Vector(c).z for c in src.bound_box) - min(Vector(c).z for c in src.bound_box)
    placed = []

    def sit(ob, height, x, y, yaw, z):
        ob.rotation_euler = (0.0, 0.0, yaw)
        ob.scale = (height / local_h,) * 3
        ob.location = (0.0, 0.0, 0.0)
        bpy.context.view_layer.update()
        pts = [ob.matrix_world @ Vector(corner) for corner in ob.bound_box]
        ob.location = (
            x - (min(p.x for p in pts) + max(p.x for p in pts)) * 0.5,
            y - (min(p.y for p in pts) + max(p.y for p in pts)) * 0.5,
            z - min(p.z for p in pts),
        )
        bpy.context.view_layer.update()

    for index, (box, ribbon, height, dx, dy, yaw, _support) in enumerate(specs):
        ob = src if index == 0 else src.copy()
        ob.data = src.data.copy()
        if ob.name not in arch.objects:
            arch.objects.link(ob)
        ob.name = f"SM_Gift_{index + 1:02d}"
        ob.data.materials[0] = colored("box", box, boxes[box])
        ob.data.materials[1] = colored("ribbon", ribbon, ribbons[ribbon])
        placed.append(ob)

    for index, (_box, _ribbon, height, dx, dy, yaw, support) in enumerate(specs):
        if support is not None:
            continue
        sit(placed[index], height, origin_x + dx, origin_y + dy, yaw, FLOOR + 0.001)
    for index, (_box, _ribbon, height, dx, dy, yaw, support) in enumerate(specs):
        if support is None:
            continue
        _x0, _x1, _y0, _y1, _z0, top = world_bounds([placed[support]])
        cx = (_x0 + _x1) * 0.5 + dx
        cy = (_y0 + _y1) * 0.5 + dy
        sit(placed[index], height, cx, cy, yaw, top + 0.002)

    for index, ob in enumerate(placed):
        if specs[index][6] is not None:
            continue
        stacked = [ob]
        for other_index, other in enumerate(placed):
            if specs[other_index][6] == index:
                stacked.append(other)
        x0, x1, y0, y1, z0, z1 = world_bounds(stacked)
        add_box(
            f"COL_Gift_{index + 1:02d}",
            (x0 + 0.02, x1 - 0.02, y0 + 0.02, y1 - 0.02, FLOOR, z1),
            invisible,
            collide,
            True,
        )


def import_prop(path, name, arch):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    imported = [ob for ob in bpy.data.objects if ob not in before]
    meshes = [ob for ob in imported if ob.type == "MESH"]
    for ob in meshes:
        world = ob.matrix_world.copy()
        ob.parent = None
        ob.matrix_world = world
    bpy.ops.object.select_all(action="DESELECT")
    for ob in meshes:
        ob.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    if len(meshes) > 1:
        bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = name
    for extra in imported:
        if extra != ob and extra.name in bpy.data.objects:
            bpy.data.objects.remove(extra, do_unlink=True)
    for col in list(ob.users_collection):
        col.objects.unlink(ob)
    arch.objects.link(ob)
    return ob


def world_bounds_of(ob):
    pts = [ob.matrix_world @ Vector(corner) for corner in ob.bound_box]
    return (
        min(p.x for p in pts), max(p.x for p in pts),
        min(p.y for p in pts), max(p.y for p in pts),
        min(p.z for p in pts), max(p.z for p in pts),
    )


def place_reference_furniture(arch, collide, invisible):
    """Sofa along the right wall, table in front of it, gifts at the tree's feet."""
    tree_parts = [ob for ob in bpy.data.objects if ob.type == "MESH" and ob.name.startswith("SM_Tree")]
    tree_pts = [ob.matrix_world @ Vector(corner) for ob in tree_parts for corner in ob.bound_box]
    tree_x0 = min(p.x for p in tree_pts)
    tree_y0 = min(p.y for p in tree_pts)
    right = bpy.data.objects["SM_Wall_Right"]
    wall_x = min((right.matrix_world @ Vector(corner)).x for corner in right.bound_box)

    sofa = import_prop(os.path.join(HERE, "props", "SM_Sofa_web.glb"), "SM_Sofa", arch)
    sofa.rotation_mode = "XYZ"
    sofa.rotation_euler = (0.0, 0.0, -math.pi / 2.0)
    sofa.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    _x0, _x1, _y0, _y1, z0, z1 = world_bounds_of(sofa)
    sofa.scale = (0.82 / (z1 - z0),) * 3
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, _z1 = world_bounds_of(sofa)
    sofa.location.x += (wall_x - 0.02) - x1
    sofa.location.y += (tree_y0 - 0.12) - y1
    sofa.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    sx0, sx1, sy0, sy1, sz0, sz1 = world_bounds_of(sofa)
    add_box("COL_Sofa", (sx0 + 0.08, sx1 - 0.02, sy0 + 0.08, sy1 - 0.08, FLOOR, sz0 + (sz1 - sz0) * 0.55), invisible, collide, True)
    if "INT_teddy" in bpy.data.objects:
        bpy.data.objects["INT_teddy"].location = (sx0 + 0.38, (sy0 + sy1) * 0.5, FLOOR + 0.40)

    table = import_prop(os.path.join(HERE, "props", "SM_Table_web.glb"), "SM_Table", arch)
    table.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    _x0, _x1, _y0, _y1, z0, z1 = world_bounds_of(table)
    table.scale = (0.46 / (z1 - z0),) * 3
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds_of(table)
    target = Vector((sx0 - 0.55 - (x1 - x0) * 0.5, (sy0 + sy1) * 0.5 - 0.50, FLOOR))
    table.location.x += target.x - (x0 + x1) * 0.5
    table.location.y += target.y - (y0 + y1) * 0.5
    table.location.z += target.z - z0
    bpy.context.view_layer.update()
    tx0, tx1, ty0, ty1, tz0, tz1 = world_bounds_of(table)
    add_box("COL_Table", (tx0 + 0.08, tx1 - 0.08, ty0 + 0.08, ty1 - 0.08, FLOOR, tz0 + (tz1 - tz0) * 0.7), invisible, collide, True)
    anchors = {
        "INT_snowglobe": (tx0 + (tx1 - tx0) * 0.42, ty0 + (ty1 - ty0) * 0.55, tz1),
        "INT_musicbox": (tx0 + (tx1 - tx0) * 0.58, ty0 + (ty1 - ty0) * 0.42, tz1),
        "INT_mug": (tx0 + (tx1 - tx0) * 0.30, ty0 + (ty1 - ty0) * 0.38, tz1),
    }
    for name, loc in anchors.items():
        if name in bpy.data.objects:
            bpy.data.objects[name].location = loc

    gifts = import_prop(os.path.join(HERE, "props", "SM_GiftsRef_web.glb"), "SM_GiftsRef", arch)
    gifts.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    _x0, _x1, _y0, _y1, z0, z1 = world_bounds_of(gifts)
    gifts.scale = (0.40 / (z1 - z0),) * 3
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, _z1 = world_bounds_of(gifts)
    gifts.location.x += (min(sx0, tree_x0 + 0.22) - 0.04) - x1
    gifts.location.y += (tree_y0 - 0.02) - y1
    gifts.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    gx0, gx1, gy0, gy1, gz0, gz1 = world_bounds_of(gifts)
    add_box("COL_GiftsRef", (gx0 + 0.05, gx1 - 0.05, gy0 + 0.05, gy1 - 0.05, FLOOR, gz0 + (gz1 - gz0) * 0.7), invisible, collide, True)


def prepare_prop(ob, yaw, height, mirror_x=False, mirror_y=False):
    ob.rotation_mode = "XYZ"
    ob.rotation_euler = (0.0, 0.0, yaw)
    ob.location = (0.0, 0.0, 0.0)
    sx = -1.0 if mirror_x else 1.0
    sy = -1.0 if mirror_y else 1.0
    ob.scale = (sx, sy, 1.0)
    bpy.context.view_layer.update()
    _x0, _x1, _y0, _y1, z0, z1 = world_bounds_of(ob)
    s = height / max(z1 - z0, 1e-4)
    ob.scale = (sx * s, sy * s, s)
    bpy.context.view_layer.update()


def place_wall_pieces(arch, collide, invisible):
    """Fireplace (shelf included), TV cabinet, curtains, and the stocking."""
    props = os.path.join(HERE, "props")
    left = bpy.data.objects["SM_Wall_Left"]
    right = bpy.data.objects["SM_Wall_Right"]
    back = bpy.data.objects["SM_Wall_Back"]
    glass = bpy.data.objects["SM_Window_Glass"]
    wall_left = max((left.matrix_world @ Vector(c)).x for c in left.bound_box)
    wall_right = min((right.matrix_world @ Vector(c)).x for c in right.bound_box)
    wall_back = min((back.matrix_world @ Vector(c)).y for c in back.bound_box)
    gx0, gx1, _gy0, _gy1, _gz0, gz1 = world_bounds_of(glass)

    fire = import_prop(os.path.join(props, "SM_Fireplace_web.glb"), "SM_Fireplace", arch)
    prepare_prop(fire, -math.pi / 2.0, 1.85, mirror_x=True)
    x0, _x1, _y0, y1, z0, _z1 = world_bounds_of(fire)
    fire.location.x += (wall_left + 0.02) - x0
    fire.location.y += (wall_back - 0.10) - y1
    fire.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    fx0, fx1, fy0, fy1, fz0, fz1 = world_bounds_of(fire)
    add_box("COL_Fireplace", (fx0 + 0.05, fx1 - 0.04, fy0 + 0.08, fy1 - 0.06, FLOOR, fz0 + (fz1 - fz0) * 0.42), invisible, collide, True)
    if "L_Fire" in bpy.data.objects:
        bpy.data.objects["L_Fire"].location = (fx0 + 0.42, fy0 + (fy1 - fy0) * 0.32, FLOOR + 0.48)

    cab = import_prop(os.path.join(props, "SM_Cabinet_web.glb"), "SM_Cabinet", arch)
    prepare_prop(cab, 0.0, 0.92)
    x0, _x1, _y0, y1, z0, _z1 = world_bounds_of(cab)
    cab.location.x += (fx1 + 0.02) - x0
    cab.location.y += (fy1 - 0.06) - y1
    cab.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    cx0, cx1, cy0, cy1, cz0, cz1 = world_bounds_of(cab)
    add_box("COL_Cabinet", (cx0 + 0.04, cx1 - 0.04, cy0 + 0.04, cy1 - 0.04, FLOOR, cz0 + (cz1 - cz0) * 0.55), invisible, collide, True)

    def hang_curtain(name, mirror_y, x_edge, toward_positive_x):
        curtain = import_prop(os.path.join(props, "SM_Curtain_web.glb"), name, arch)
        prepare_prop(curtain, -math.pi / 2.0, 1.55, mirror_y=mirror_y)
        x0, x1, _y0, y1, _z0, z1 = world_bounds_of(curtain)
        if toward_positive_x:
            curtain.location.x += x_edge - x0
        else:
            curtain.location.x += x_edge - x1
        curtain.location.y += (wall_back - 0.03) - y1
        curtain.location.z += (gz1 + 0.08) - z1
        bpy.context.view_layer.update()

    hang_curtain("SM_Curtain_L", True, gx0 + 0.06, False)
    hang_curtain("SM_Curtain_R", False, gx1 - 0.06, True)

    stocking = import_prop(os.path.join(props, "SM_Stocking_web.glb"), "SM_Stocking", arch)
    prepare_prop(stocking, math.pi, 0.58)
    _x0, x1, y0, y1, _z0, z1 = world_bounds_of(stocking)
    stocking.location.x += (wall_right - 0.03) - x1
    stocking.location.y += (fy1 - 0.35) - (y0 + y1) * 0.5
    stocking.location.z += 1.42 - z1
    bpy.context.view_layer.update()
    sx0, _sx1, sy0, sy1, sz0, sz1 = world_bounds_of(stocking)
    if "INT_stocking" in bpy.data.objects:
        bpy.data.objects["INT_stocking"].location = ((sx0 + wall_right) * 0.5, (sy0 + sy1) * 0.5, (sz0 + sz1) * 0.5)

    table = bpy.data.objects["SM_Table"]
    tx0, tx1, ty0, ty1, _tz0, _tz1 = world_bounds_of(table)
    rug = import_prop(os.path.join(props, "SM_Rug_web.glb"), "SM_Rug", arch)
    rug.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, _z1 = world_bounds_of(rug)
    span = max(x1 - x0, y1 - y0)
    rug.scale = (2.15 / span,) * 3
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, _z1 = world_bounds_of(rug)
    rug.location.x += (tx0 + tx1) * 0.5 - (x0 + x1) * 0.5
    rug.location.y += (ty0 + ty1) * 0.5 - (y0 + y1) * 0.5
    rug.location.z += (FLOOR + 0.004) - z0

    wood = import_prop(os.path.join(props, "SM_Firewood_web.glb"), "SM_Firewood", arch)
    prepare_prop(wood, 0.0, 0.38)
    x0, _x1, _y0, y1, z0, _z1 = world_bounds_of(wood)
    wood.location.x += (fx0 + 0.06) - x0
    wood.location.y += (fy0 + 0.02) - y1
    wood.location.z += FLOOR - z0

    # Mid-century sideboard on the left wall, open-room side of the fireplace shelf.
    # Front is local +X (into the room). Photos hang on the same wall above it.
    sideboard = import_prop(os.path.join(props, "SM_Sideboard_web.glb"), "SM_Sideboard", arch)
    prepare_prop(sideboard, 0.0, 0.90)
    x0, _x1, _y0, y1, z0, _z1 = world_bounds_of(sideboard)
    sideboard.location.x += (wall_left + 0.02) - x0
    sideboard.location.y += (fy0 - 0.04) - y1
    sideboard.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    bx0, bx1, by0, by1, bz0, bz1 = world_bounds_of(sideboard)
    add_box("COL_Sideboard", (bx0 + 0.04, bx1 - 0.02, by0 + 0.05, by1 - 0.05, FLOOR, bz0 + (bz1 - bz0) * 0.55), invisible, collide, True)

    photos = import_prop(os.path.join(props, "SM_PhotoWall_web.glb"), "SM_PhotoWall", arch)
    prepare_prop(photos, 0.0, 0.82)
    x0, _x1, y0, y1, z0, _z1 = world_bounds_of(photos)
    photos.location.x += (wall_left + 0.02) - x0
    photos.location.y += (by0 + by1) * 0.5 - (y0 + y1) * 0.5
    photos.location.z += (bz1 + 0.10) - z0
    bpy.context.view_layer.update()
    px0, _px1, py0, py1, pz0, pz1 = world_bounds_of(photos)
    if "INT_photos" in bpy.data.objects:
        bpy.data.objects["INT_photos"].location = ((px0 + wall_left) * 0.5 + 0.12, (py0 + py1) * 0.5, (pz0 + pz1) * 0.5)

    # Rocking chair on the window wall, middle-left. Seat faces the room (−Y).
    # Local back is +Y, so yaw 0 puts the back to the window wall.
    chair = import_prop(os.path.join(props, "SM_Chair_web.glb"), "SM_Chair", arch)
    prepare_prop(chair, 0.0, 1.05)
    x0, x1, _y0, y1, z0, _z1 = world_bounds_of(chair)
    chair.location.x += ((WX0 + wall_left) * 0.5) - (x0 + x1) * 0.5
    chair.location.y += (wall_back - 0.06) - y1
    chair.location.z += FLOOR - z0
    bpy.context.view_layer.update()
    hx0, hx1, hy0, hy1, hz0, hz1 = world_bounds_of(chair)
    add_box("COL_Chair", (hx0 + 0.06, hx1 - 0.06, hy0 + 0.06, hy1 - 0.04, FLOOR, hz0 + (hz1 - hz0) * 0.45), invisible, collide, True)

    lights = import_prop(os.path.join(props, "SM_Lights_web.glb"), "SM_Lights", arch)
    lights.rotation_mode = "XYZ"
    lights.rotation_euler = (0.0, math.pi / 2.0, 0.0)
    lights.location = (0.0, 0.0, 0.0)
    bpy.context.view_layer.update()
    _x0, _x1, y0, y1, _z0, _z1 = world_bounds_of(lights)
    s = 1.7 / max(y1 - y0, 1e-4)
    lights.scale = (s, s, s)
    bpy.context.view_layer.update()
    x0, x1, y0, y1, z0, z1 = world_bounds_of(lights)
    sofa = bpy.data.objects["SM_Sofa"]
    _sx0, _sx1, sofa_y0, sofa_y1, _sz0, _sz1 = world_bounds_of(sofa)
    lights.location.x += (wall_right - 0.04) - x1
    lights.location.y += (sofa_y0 + sofa_y1) * 0.5 - (y0 + y1) * 0.5
    lights.location.z += 1.72 - (z0 + z1) * 0.5


def add_falling_snow(scene):
    """Looping snowfall, 1 m/s, stopped by the yard and the floor. Not exported."""
    scene.render.fps = 24
    scene.frame_start = 1
    scene.frame_end = 96
    scene.frame_set(48)
    sys.path.insert(0, os.path.expanduser("~/.cursor/skills/blender-weather-fx/scripts"))
    import importlib
    import precipitation
    importlib.reload(precipitation)
    report = precipitation.run(
        type="snow",
        intensity="light",
        wind=(0.35, 0.12),
        ground=["SM_Snow_Front", "SM_Snow_Back", "SM_Snow_Left", "SM_Snow_Right", "SM_Snow_Bank", "SM_Snow_Mound_L", "SM_Snow_Mound_R", "SM_Floor"],
        distance=9,
        loop_frames=96,
        seed=4,
        splash=False,
    )
    ob = bpy.data.objects[report["object"]]
    mod = next(m for m in ob.modifiers if m.type == "NODES")
    ids = {item.name: item.identifier for item in mod.node_group.interface.items_tree if getattr(item, "in_out", "") == "INPUT"}
    # Skill default is 6 mm, which disappears in this wide shot. Keep the 1 m/s fall.
    getattr(mod.properties.inputs, ids["Particle Size"]).value = 0.012
    return report


def export_and_render(scene):
    os.makedirs(os.path.dirname(GLB_PATH), exist_ok=True)
    for ob in bpy.context.view_layer.objects:
        ob.select_set(not ob.name.startswith("ENV_"))
    bpy.context.view_layer.objects.active = bpy.data.objects["SM_Floor"]
    bpy.ops.export_scene.gltf(
        filepath=GLB_PATH,
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_cameras=False,
        export_lights=True,
        export_extras=True,
        export_image_format="AUTO",
    )
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 720
    scene.render.filepath = PREVIEW_PATH
    scene.render.image_settings.file_format = "PNG"
    scene.render.film_transparent = False
    try:
        scene.render.engine = "BLENDER_EEVEE"
    except TypeError:
        scene.render.engine = "CYCLES"
    if scene.render.engine == "BLENDER_EEVEE":
        eevee = scene.eevee
        if hasattr(eevee, "taa_render_samples"):
            eevee.taa_render_samples = 48
    else:
        scene.cycles.samples = 32
        scene.cycles.use_denoising = True
    bpy.ops.render.render(write_still=True)


def render_gifts(scene):
    """A close shot of the pile. The doorway camera stays the scene camera."""
    gifts = [ob for ob in bpy.data.objects if ob.name.startswith("SM_Gift")]
    points = [ob.matrix_world @ Vector(corner) for ob in gifts for corner in ob.bound_box]
    center = Vector((
        sum(p.x for p in points) / len(points),
        sum(p.y for p in points) / len(points),
        sum(p.z for p in points) / len(points),
    ))
    saved = scene.camera
    cam_data = bpy.data.cameras.new("CAM_Gifts")
    cam_data.lens = 32
    cam = bpy.data.objects.new("CAM_Gifts", cam_data)
    scene.collection.objects.link(cam)
    cam.location = center + Vector((-1.25, -1.45, 0.95))
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = os.path.join(HERE, "props", "views", "gifts.png")
    scene.render.resolution_x = 960
    scene.render.resolution_y = 720
    bpy.ops.render.render(write_still=True)
    scene.camera = saved
    bpy.data.objects.remove(cam, do_unlink=True)
    bpy.data.cameras.remove(cam_data)


def summary():
    tris = 0
    names = []
    for ob in bpy.data.objects:
        names.append(ob.name)
        if ob.type == "MESH":
            tris += sum(max(len(p.vertices) - 2, 0) for p in ob.data.polygons)
    floor = bpy.data.objects["SM_Floor"]
    return {
        "ok": True,
        "objects": len(names),
        "tris": tris,
        "floor_m": [round(v, 3) for v in floor.dimensions],
        "glb": GLB_PATH,
        "glb_bytes": os.path.getsize(GLB_PATH),
        "preview": PREVIEW_PATH,
        "anchors": sorted(n for n in names if n == "SPAWN" or n.startswith("INT_")),
    }


def qa():
    sys.path.insert(0, os.path.expanduser("~/.cursor/skills/blender-asset-qa/scripts"))
    import qa_check
    import importlib
    importlib.reload(qa_check)
    meshes = [ob.name for ob in bpy.data.objects if ob.type == "MESH" and ob.name.startswith("SM_")]
    return qa_check.run(objects=meshes, profile="game", uv=False)


def main():
    scene = build()
    snow = add_falling_snow(scene)
    export_and_render(scene)
    render_gifts(scene)
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_PATH)
    report = summary()
    checked = qa()
    report["qa_errors"] = checked.get("errors", [])
    report["qa_warnings"] = checked.get("warnings", [])
    report["snow"] = {key: snow.get(key) for key in ("object", "count", "speed_ms", "loop_frames", "box_m", "life_s")}
    print("@@JSON@@" + json.dumps(report))


if __name__ == "__main__":
    main()
