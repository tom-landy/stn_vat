#!/usr/bin/env python3
"""Photorealistic Cycles tabletop diorama renders for every Trench Crusade terrain kit.

Matches the aesthetic of previews/deep_cut.jpg (render_deep_cut.py):
- Raised, noise-displaced tabletop wargaming diorama plinth on a matte studio table
- Procedural dry-brushed miniature-painting shaders (Pointiness + 3D Noise grime)
- Warm golden-hour area key light + cool steel-blue sky bounce + AgX Medium High Contrast
- 32 mm scale-reference figures placed on decks, roadways, and firesteps

Run with Blender:
    blender -b --python render_kit_dioramas.py -- bridge foam trench ...
    PREVIEW=0.5 blender -b --python render_kit_dioramas.py -- bridge
"""
import glob
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(HERE, "stl")
OUT_DIR = os.environ.get("OUT", os.path.join(HERE, "previews"))

_MESH_CACHE = {}


def find_stl(piece, floorless=False):
    prefix = f"{int(piece):02d}_" if str(piece).isdigit() and int(piece) < 100 else f"{piece}_"
    if floorless:
        matches = sorted(glob.glob(os.path.join(STL_DIR, "floorless", f"{prefix}*_floorless.stl")))
        if matches:
            return matches[0]
    matches = sorted(glob.glob(os.path.join(STL_DIR, f"{prefix}*.stl")))
    if not matches:
        raise FileNotFoundError(f"No STL found for piece {piece} (floorless={floorless})")
    return matches[0]


def paint(name, dark, light, rough=0.85, dry=0.55, metallic=0.0):
    """Base colour with a dry-brushed edge & 3D grime modulation (matches render_deep_cut.py)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    body = n["Principled BSDF"]
    body.inputs["Roughness"].default_value = rough
    body.inputs["Metallic"].default_value = metallic

    geo = n.new("ShaderNodeNewGeometry")
    ramp = n.new("ShaderNodeValToRGB")
    grime = n.new("ShaderNodeTexNoise")
    mix = n.new("ShaderNodeMix")
    tone = n.new("ShaderNodeValToRGB")

    ramp.color_ramp.elements[0].position = 0.44
    ramp.color_ramp.elements[1].position = dry
    ramp.color_ramp.elements[0].color = (*[c * 0.45 for c in dark], 1.0)
    ramp.color_ramp.elements[1].color = (*light, 1.0)
    mid = ramp.color_ramp.elements.new(0.495)
    mid.color = (*dark, 1.0)
    l.new(geo.outputs["Pointiness"], ramp.inputs[0])

    grime.inputs["Scale"].default_value = 0.045
    grime.inputs["Detail"].default_value = 6.0
    l.new(geo.outputs["Position"], grime.inputs["Vector"])

    tone.color_ramp.elements[0].position = 0.30
    tone.color_ramp.elements[1].position = 0.70
    tone.color_ramp.elements[0].color = (0.45, 0.38, 0.30, 1.0)
    tone.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
    l.new(grime.outputs["Fac"], tone.inputs[0])

    mix.data_type = "RGBA"
    mix.blend_type = "MULTIPLY"
    mix.inputs[0].default_value = 0.80
    l.new(ramp.outputs[0], mix.inputs[6])
    l.new(tone.outputs[0], mix.inputs[7])
    l.new(mix.outputs[2], body.inputs["Base Color"])
    return m


def plain(name, colour, rough=0.6, metallic=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*colour, 1.0)
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metallic
    return m


def water_mat():
    m = bpy.data.materials.new("canal_water")
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    body = n["Principled BSDF"]
    body.inputs["Base Color"].default_value = (0.022, 0.032, 0.028, 1.0)
    body.inputs["Roughness"].default_value = 0.08
    if "Specular IOR Level" in body.inputs:
        body.inputs["Specular IOR Level"].default_value = 0.65
    noise = n.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 0.06
    noise.inputs["Detail"].default_value = 5.0
    bump = n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.5
    geo = n.new("ShaderNodeNewGeometry")
    l.new(geo.outputs["Position"], noise.inputs["Vector"])
    l.new(noise.outputs["Fac"], bump.inputs["Height"])
    l.new(bump.outputs["Normal"], body.inputs["Normal"])
    return m


def make_palette():
    return {
        "timber":    paint("timber",    (0.105, 0.070, 0.043), (0.42, 0.33, 0.22), 0.85, 0.55),
        "canvas":    paint("canvas",    (0.100, 0.074, 0.044), (0.45, 0.37, 0.24), 0.88, 0.55),
        "stone":     paint("stone",     (0.095, 0.082, 0.068), (0.38, 0.34, 0.28), 0.86, 0.55),
        "concrete":  paint("concrete",  (0.088, 0.084, 0.076), (0.35, 0.33, 0.29), 0.88, 0.56),
        "iron":      paint("iron",      (0.060, 0.048, 0.040), (0.26, 0.21, 0.17), 0.58, 0.54, metallic=0.32),
        "earth":     paint("earth",     (0.085, 0.060, 0.042), (0.25, 0.19, 0.135), 0.95, 0.60),
        "cobble":    paint("cobble",    (0.082, 0.074, 0.064), (0.25, 0.22, 0.18), 0.92, 0.58),
        "cinder":    paint("cinder",    (0.062, 0.055, 0.048), (0.21, 0.18, 0.15), 0.94, 0.60),
        "blight":    paint("blight",    (0.075, 0.082, 0.055), (0.31, 0.33, 0.22), 0.84, 0.55),
        "hellstone": paint("hellstone", (0.068, 0.048, 0.042), (0.31, 0.20, 0.15), 0.80, 0.55),
        "wood_dead": paint("wood_dead", (0.085, 0.066, 0.048), (0.36, 0.30, 0.22), 0.90, 0.55),
        "figure":    paint("figure",    (0.170, 0.115, 0.050), (0.60, 0.47, 0.25), 0.50, 0.55),
        "table":     plain("table",     (0.035, 0.035, 0.038), 0.90),
        "water":     water_mat(),
    }


def at(x, y, z=0.0, turn=0.0):
    a = math.radians(turn)
    return Matrix([
        [math.cos(a), -math.sin(a), 0.0, float(x)],
        [math.sin(a),  math.cos(a), 0.0, float(y)],
        [0.0,          0.0,         1.0, float(z)],
        [0.0,          0.0,         0.0, 1.0],
    ])


def put(piece, x=0.0, y=0.0, z=0.0, turn=0.0, look=None, floorless=False, matrix=None):
    key = (str(piece), bool(floorless))
    if key not in _MESH_CACHE:
        path = find_stl(piece, floorless=floorless)
        bpy.ops.wm.stl_import(filepath=path)
        first = bpy.context.object
        _MESH_CACHE[key] = first.data
        bpy.data.objects.remove(first)
    mesh = _MESH_CACHE[key]
    if not mesh.materials:
        mesh.materials.append(look)
    obj = bpy.data.objects.new(f"piece_{piece}", mesh)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = matrix if matrix is not None else at(x, y, z, turn)
    obj.material_slots[0].link = "OBJECT"
    obj.material_slots[0].material = look
    return obj


def make_board(x0, x1, y0, y1, z_top, thickness, look, roll=2.0, clod=1.2, subs_x=110, subs_y=90):
    """Create a solid tabletop wargaming plinth block with a churned/displaced top surface."""
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    sx = x1 - x0
    sy = y1 - y0
    # Solid plinth body
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, z_top - thickness * 0.5 - 0.4))
    body = bpy.context.object
    body.scale = (sx, sy, thickness)
    body.data.materials.append(look)

    # Displaced top crust
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=subs_x, y_subdivisions=subs_y, size=1.0, location=(cx, cy, z_top - 0.1))
    top = bpy.context.object
    top.scale = (sx, sy, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    top.data.materials.append(look)
    for scale, strength, tname in ((32.0, roll, "roll_b"), (5.5, clod, "clod_b")):
        if strength <= 0.0:
            continue
        tex = bpy.data.textures.get(tname) or bpy.data.textures.new(tname, "CLOUDS")
        tex.noise_scale, tex.noise_depth = scale, 3
        mod = top.modifiers.new(tname, "DISPLACE")
        mod.texture, mod.strength, mod.mid_level, mod.texture_coords = tex, strength, 0.35, "GLOBAL"
    bpy.ops.object.shade_smooth()
    return body, top


def make_foam_block(x0, x1, y0, y1, z_bot, z_top, look, roll=2.4, clod=1.3):
    return make_board(x0, x1, y0, y1, z_top, z_top - z_bot, look, roll=roll, clod=clod, subs_x=64, subs_y=64)


def aim(obj, spot, target):
    obj.location = Vector(spot)
    obj.rotation_euler = (Vector(target) - Vector(spot)).to_track_quat("-Z", "Y").to_euler()


def setup_scene(board_center, board_span, table_z, cam_pos, cam_target, lens=46.0, key_mult=1.0):
    scene = bpy.context.scene
    pal = make_palette()

    # Matte dark studio tabletop under the diorama plinth
    bpy.ops.mesh.primitive_plane_add(size=12000, location=(board_center[0], board_center[1], table_z))
    bpy.context.object.data.materials.append(pal["table"])

    # Cool overcast steel-blue studio world fill
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    back = world.node_tree.nodes["Background"]
    back.inputs[0].default_value = (0.50, 0.57, 0.68, 1.0)
    back.inputs[1].default_value = 0.72

    # Scale studio area lights proportionally to board size so exposure matches deep_cut.jpg
    s = max(board_span / 750.0, 0.42)
    cx, cy, cz = board_center
    lights = [
        ((cx - 880 * s, cy + 650 * s, cz + 880 * s), 6.2e7 * (s ** 2) * key_mult, 260 * s, (1.0, 0.86, 0.68)),
        ((cx + 920 * s, cy - 720 * s, cz + 680 * s), 6.5e6 * (s ** 2),            600 * s, (0.70, 0.82, 1.0)),
    ]
    for spot, power, size, tint in lights:
        ldata = bpy.data.lights.new("lamp", "AREA")
        ldata.energy = power
        ldata.size = size
        ldata.color = tint
        lamp = bpy.data.objects.new("lamp", ldata)
        scene.collection.objects.link(lamp)
        aim(lamp, spot, (cx, cy, cz))

    cam_data = bpy.data.cameras.new("camera")
    cam_data.lens = lens
    cam_data.clip_start = 1.0
    cam_data.clip_end = 15000.0
    cam = bpy.data.objects.new("camera", cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    aim(cam, cam_pos, cam_target)

    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scale = float(os.environ.get("PREVIEW", 1.0))
    samples = int(os.environ.get("SAMPLES", 48 if scale >= 0.99 else 16))
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = False
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 3
    scene.cycles.glossy_bounces = 2
    scene.cycles.sample_clamp_indirect = 3.0
    scene.render.resolution_x = int(os.environ.get("RES_X", 1440))
    scene.render.resolution_y = int(os.environ.get("RES_Y", 900))
    scene.render.resolution_percentage = int(100 * scale)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    return pal


def add_figures(specs, pal):
    for fig, x, y, z, turn in specs:
        put(fig, x, y, z, turn, pal["figure"])


def stack_building(ids, x, y, turn, pal, look_g, look_2, look_3, z0=0.0):
    put(ids[0], x, y, z0,          turn, look_g)
    put(ids[1], x, y, z0 + 76.0,   turn, look_2)
    put(ids[2], x, y, z0 + 148.0,  turn, look_3)


# ---------------------------------------------------------------------------
# 1. IRONBOUND CROSSING — FORTIFIED STONE & IRON BRIDGE (127–131)
# ---------------------------------------------------------------------------
def scene_bridge():
    pal = setup_scene(
        board_center=(-40, 5, 28),
        board_span=820,
        table_z=-26.2,
        cam_pos=(-155, -935, 715),
        cam_target=(-38, 5, 18),
        lens=44.0,
    )
    make_board(-435, 355, -195, 205, z_top=0.0, thickness=26.0, look=pal["earth"], roll=1.3, clod=0.8)
    make_foam_block(178, 355, -195, 205, 0.0, 50.0, pal["earth"], roll=1.8, clod=1.1)
    make_foam_block(150, 180, -56, 56, 0.0, 49.5, pal["stone"], roll=0.3, clod=0.3)
    make_foam_block(-435, -152, -195, -58, 0.0, 4.0, pal["earth"], roll=1.4, clod=0.9)
    make_foam_block(-435, -152,   58, 205, 0.0, 4.0, pal["earth"], roll=1.4, clod=0.9)

    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 5.0, 2.2))
    w = bpy.context.object
    w.scale = (308.0, 398.0, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    w.data.materials.append(pal["water"])

    put(128, -75.0,  0.0, 0.0,   0.0, pal["stone"])
    put(129,  75.0,  0.0, 0.0,   0.0, pal["stone"])
    put(127, -215.0, 0.0, 0.0,   0.0, pal["stone"])
    put(130, -335.0, 0.0, 0.0,   0.0, pal["stone"])
    put(131, 150.0, -118.0, 0.0, -90.0, pal["stone"])
    put(131, 150.0,  118.0, 0.0, -90.0, pal["stone"])

    put("09", -240.0, -125.0, 3.8,  18.0, pal["earth"])
    put("10", -295.0,  125.0, 3.8, -25.0, pal["timber"])
    put("11", -360.0, -125.0, 3.8,  32.0, pal["timber"])
    put("08",  245.0,  -95.0, 50.0, 145.0, pal["canvas"])
    put("09",  265.0,   95.0, 50.0, -20.0, pal["earth"])
    put("10",  235.0,  155.0, 50.0,  15.0, pal["timber"])

    add_figures([
        ("75", -105.0,  -8.0, 50.2,  -85.0),
        ("84",  -55.0,  14.0, 50.2,  -75.0),
        ("85",   25.0,  12.0, 50.2,  -95.0),
        ("86",  -185.0, -6.0, 32.0,  -88.0),
        ("82",  -335.0, -12.0, 78.2, -85.0),
        ("87",  -332.0,  22.0, 78.2, -70.0),
        ("88",  215.0,  -10.0, 50.2,  95.0),
        ("89",  235.0,   30.0, 50.2, 110.0),
    ], pal)
    return "fortified_bridge_diorama.jpg"


# ---------------------------------------------------------------------------
# 2. FC-50 50 MM XPS FOAM-CORE TRENCH WORKS (50–65)
# ---------------------------------------------------------------------------
def scene_foam():
    pal = setup_scene(
        board_center=(110, -15, 25),
        board_span=620,
        table_z=-12.2,
        cam_pos=(-45, -620, 560),
        cam_target=(110, -15, 18),
        lens=46.0,
    )
    make_foam_block(46, 286, 46, 166, 0.0, 50.0, pal["earth"], roll=2.2, clod=1.2)
    make_foam_block(-14, 346, -246, -136, 0.0, 50.0, pal["earth"], roll=2.2, clod=1.2)
    make_foam_block(-134, -14, -136, 212, 0.0, 50.0, pal["earth"], roll=2.2, clod=1.2)
    make_board(-134, 346, -246, 212, z_top=0.0, thickness=12.0, look=pal["earth"], roll=0.0, clod=0.0, subs_x=4, subs_y=4)

    put(56,   0.0,   0.0, 0.0,   0.0, pal["timber"])
    put(58, 106.0,   0.0, 0.0,   0.0, pal["concrete"])
    put(56, 332.0,   0.0, 0.0,  90.0, pal["timber"])
    put(56,   0.0, 212.0, 0.0, -90.0, pal["timber"])
    put(56, 332.0, 212.0, 0.0, 180.0, pal["timber"])
    put(59, 226.0, 212.0, 0.0, 180.0, pal["concrete"])
    put(64, 106.0,  46.0, 50.0,  0.0, pal["canvas"])

    put(62, 106.0, -90.0, 0.0, 0.0, pal["timber"])
    put(62, 226.0, -90.0, 0.0, 0.0, pal["timber"])
    put(63, -14.0,-105.0, 0.0, 0.0, pal["timber"])

    put(50, 166.0, -90.0, 0.0, 180.0, pal["iron"])
    put(60, 286.0, -90.0, 0.0, 180.0, pal["timber"])
    put(51,  46.0, -90.0, 0.0, 180.0, pal["timber"])
    put(65, 278.0, -144.0, 50.0, 90.0, pal["iron"])

    put("09", 145.0,  112.0, 50.0,  12.0, pal["earth"])
    put("10", 230.0,  115.0, 50.0, -18.0, pal["timber"])
    put("11", -75.0,   35.0, 50.0,  22.0, pal["timber"])
    put("12", -75.0,  140.0, 50.0, -15.0, pal["stone"])
    put("08",  85.0, -195.0, 50.0,   8.0, pal["canvas"])
    put("09", 240.0, -200.0, 50.0,  35.0, pal["earth"])

    add_figures([
        ("75", 160.0, -45.0,  7.8,  15.0),
        ("84", 130.0,  16.0, 16.0, 180.0),
        ("85", 195.0,  16.0, 16.0, 175.0),
        ("86",  85.0, -45.0,  7.8,  85.0),
        ("88", 245.0, -60.0, 55.5,   5.0),
        ("89",  25.0, -52.0,  8.3,  70.0),
        ("82", 160.0, 196.0, 16.0,   5.0),
    ], pal)
    return "foam_trench_diorama.jpg"


# ---------------------------------------------------------------------------
# 3. FREESTANDING MODULAR TRENCH NETWORK (01–07, 15–19)
# ---------------------------------------------------------------------------
def scene_trench():
    pal = setup_scene(
        board_center=(-150, -72, 20),
        board_span=680,
        table_z=-20.2,
        cam_pos=(-495, -625, 550),
        cam_target=(-150, -72, 16),
        lens=45.0,
    )
    make_board(-475, 175, -310, 165, z_top=0.0, thickness=20.0, look=pal["earth"], roll=2.0, clod=1.1)

    put("04",    0.0,    0.0, 0.0,   0.0, pal["iron"])
    put("05", -120.0,   28.0, 0.0,   0.0, pal["concrete"])
    put("01", -240.0,   28.0, 0.0,   0.0, pal["iron"])
    put("06", -360.0,   28.0, 0.0,   0.0, pal["timber"])
    put("16", -422.0,   28.0, 0.0,   0.0, pal["timber"])

    put("03",   28.0,    0.0, 0.0, -90.0, pal["stone"])
    put("02",   28.0, -120.0, 0.0, -90.0, pal["timber"])
    put("17",   28.0, -240.0, 0.0, -90.0, pal["timber"])

    # Opposing parados assault-steps & flanking bastion cleanly spaced
    put("18", -105.0, -135.0, 0.0, 180.0, pal["timber"])
    put("15", -310.0, -165.0, 0.0,  90.0, pal["iron"])

    put("07", -120.0,  -44.0, 0.0,   0.0, pal["timber"])
    put("07", -240.0,  -44.0, 0.0,   0.0, pal["timber"])
    put("19", -165.0,  -35.0, 16.0, 90.0, pal["timber"])

    put("09", -235.0,  125.0, 0.0,  20.0, pal["earth"])
    put("10",  -75.0,  128.0, 0.0,  10.0, pal["timber"])
    put("08", -135.0, -225.0, 0.0, 155.0, pal["canvas"])
    put("11",  -45.0, -155.0, 0.0, -20.0, pal["timber"])
    put("12",  125.0,  -95.0, 0.0, -35.0, pal["stone"])

    add_figures([
        ("75", -165.0,  40.0, 16.0, 175.0),
        ("84", -225.0,  40.0, 16.0, 185.0),
        ("85",  -55.0,  40.0, 16.0, 170.0),
        ("86",   42.0, -65.0, 16.0,  90.0),
        ("87",   42.0,-175.0, 16.0,  85.0),
        ("88",  -85.0, -25.0,  6.0, 145.0),
        ("89", -195.0, -25.0,  6.0,  60.0),
    ], pal)
    return "diorama_assembly.jpg"


# ---------------------------------------------------------------------------
# 4. THE CROOKED LINE — 45° BENDS & SALLY PORT (66–68)
# ---------------------------------------------------------------------------
def scene_crooked():
    pal = setup_scene(
        board_center=(240, 88, 22),
        board_span=820,
        table_z=-20.2,
        cam_pos=(170, -660, 580),
        cam_target=(240, 88, 18),
        lens=45.0,
    )
    make_board(-155, 635, -145, 325, z_top=0.0, thickness=20.0, look=pal["earth"], roll=2.0, clod=1.1)

    px, py, deg = -60.0, 125.0, 0.0
    Y_FACE = 34.0

    def place_cursor(piece, mat_look, length=120.0, turn_after=0.0):
        nonlocal px, py, deg
        a = math.radians(deg)
        ox = px - (-math.sin(a) * Y_FACE)
        oy = py - ( math.cos(a) * Y_FACE)
        put(piece, ox, oy, 0.0, deg, mat_look)
        if turn_after != 0.0:
            px += math.cos(a) * 60.0
            py += math.sin(a) * 60.0
            deg += turn_after
            a2 = math.radians(deg)
            px += math.cos(a2) * 60.0
            py += math.sin(a2) * 60.0
        else:
            px += math.cos(a) * length
            py += math.sin(a) * length

    put("16", px - 64.0, py - Y_FACE, 0.0, 0.0, pal["timber"])
    place_cursor("67", pal["timber"],   turn_after=-45.0)
    place_cursor("66", pal["stone"],    length=120.0)
    place_cursor("68", pal["timber"],   turn_after=45.0)
    place_cursor("05", pal["concrete"], length=120.0)
    place_cursor("68", pal["timber"],   turn_after=45.0)
    place_cursor("02", pal["timber"],   length=120.0)
    place_cursor("67", pal["timber"],   turn_after=-45.0)
    place_cursor("17", pal["timber"],   length=62.0)

    put("09",  85.0, 210.0, 0.0,  22.0, pal["earth"])
    put("10", 250.0, 175.0, 0.0,  -8.0, pal["timber"])
    put("12", 425.0, 240.0, 0.0, -30.0, pal["stone"])
    put("09", 390.0, -60.0, 0.0,  45.0, pal["earth"])
    put("11", 110.0, -85.0, 0.0,  15.0, pal["timber"])

    add_figures([
        ("75",  48.0,  48.0,  0.2,  45.0),
        ("84",  78.0,  78.0,  0.2,  40.0),
        ("85", 205.0,  15.0, 16.0,   5.0),
        ("86", 255.0,  15.0, 16.0,  -5.0),
        ("88", 385.0,  62.0, 16.0,  35.0),
        ("89", 440.0, 118.0, 16.0,  40.0),
    ], pal)
    return "crooked_line.jpg"


# ---------------------------------------------------------------------------
# 5. BLACKBELL JUNCTION — RUINED RAILWAY YARD (69–74)
# ---------------------------------------------------------------------------
def scene_rail(floorless=True):
    pal = setup_scene(
        board_center=(0, 18, 38),
        board_span=660,
        table_z=-20.2,
        cam_pos=(-195, -670, 540),
        cam_target=(0, 20, 32),
        lens=46.0,
    )
    make_board(-315, 315, -195, 235, z_top=0.0, thickness=20.0, look=pal["cinder"], roll=1.2, clod=0.9)
    make_board(-295, 295, -138, -72, z_top=3.2, thickness=3.2, look=pal["earth"], roll=0.6, clod=0.7, subs_x=60, subs_y=20)

    put(73,  -55.0, 120.0, 0.0,   0.0, pal["stone"],  floorless=floorless)
    put(71,  175.0, 128.0, 0.0,   0.0, pal["stone"],  floorless=floorless)
    put(69, -170.0,   5.0, 0.0,   0.0, pal["stone"],  floorless=floorless)
    put(70,   95.0,  -5.0, 0.0,  90.0, pal["stone"],  floorless=floorless)
    put(72, -115.0,-105.0, 3.0,   0.0, pal["timber"])
    put(74,  118.0,-105.0, 3.0,   0.0, pal["iron"])

    put("11", -255.0,  85.0, 0.0,  18.0, pal["timber"])
    put("09",  245.0, -25.0, 0.0, -25.0, pal["earth"])
    put("08",   -8.0, -25.0, 0.0, 175.0, pal["canvas"])

    add_figures([
        ("75",  -55.0,  40.0, 0.2, 175.0),
        ("84", -165.0, -45.0, 0.2, 165.0),
        ("85",   25.0, -52.0, 0.2, 185.0),
        ("86",  175.0, 128.0, 107.0, 175.0),
        ("88", -115.0,-105.0,  22.0, 170.0),
        ("89",  110.0,  45.0,   0.2, 195.0),
    ], pal)
    return "blackbell_junction_floorless.jpg" if floorless else "blackbell_junction.jpg"


# ---------------------------------------------------------------------------
# 6. LAST VIGIL ABBEY — COURTYARD RUIN SET (44–46)
# ---------------------------------------------------------------------------
def scene_abbey(floorless=True):
    pal = setup_scene(
        board_center=(0, 5, 34),
        board_span=480,
        table_z=-18.2,
        cam_pos=(-160, -490, 395),
        cam_target=(0, 6, 30),
        lens=46.0,
    )
    make_board(-225, 225, -165, 175, z_top=0.0, thickness=18.0, look=pal["cobble"], roll=1.3, clod=0.9)

    put(44,  -10.0, -82.0, 0.0,   0.0, pal["stone"], floorless=floorless)
    put(45, -110.0,  75.0, 0.0,  -8.0, pal["stone"], floorless=floorless)
    put(46,  105.0,  72.0, 0.0,  10.0, pal["stone"], floorless=floorless)

    put("12",   12.0,  82.0, 0.0,  15.0, pal["stone"])
    put("09", -155.0, -78.0, 0.0, -22.0, pal["earth"])
    put("08",  130.0, -72.0, 0.0, 155.0, pal["canvas"])

    add_figures([
        ("75",  -10.0, -78.0, 0.2,   5.0),
        ("84",  -28.0,   5.0, 0.2, -25.0),
        ("85",   55.0,  12.0, 0.2,  30.0),
        ("88", -105.0,  62.0, 0.2, 165.0),
        ("89",  102.0,  58.0, 0.2, 185.0),
    ], pal)
    return "last_vigil_abbey_floorless.jpg" if floorless else "last_vigil_abbey.jpg"


# ---------------------------------------------------------------------------
# 7. CINDERBROOK FARM — RURAL STRONGPOINT SET (47–49)
# ---------------------------------------------------------------------------
def scene_farm(floorless=True):
    pal = setup_scene(
        board_center=(0, 5, 32),
        board_span=480,
        table_z=-18.2,
        cam_pos=(-165, -490, 390),
        cam_target=(0, 6, 28),
        lens=46.0,
    )
    make_board(-225, 225, -165, 175, z_top=0.0, thickness=18.0, look=pal["earth"], roll=1.7, clod=1.1)

    put(47,  -15.0, -76.0, 0.0,   0.0, pal["timber"], floorless=floorless)
    put(48, -108.0,  72.0, 0.0,  -6.0, pal["timber"], floorless=floorless)
    put(49,  105.0,  68.0, 0.0,  12.0, pal["stone"],  floorless=floorless)

    put("11",   25.0,  10.0, 0.0,  20.0, pal["timber"])
    put("09", -155.0, -75.0, 0.0,  15.0, pal["earth"])
    put("08",  118.0, -68.0, 0.0, 148.0, pal["canvas"])

    add_figures([
        ("75",  -12.0,   4.0, 0.2, 175.0),
        ("84", -105.0,  45.0, 0.2, 165.0),
        ("85",   78.0, -25.0, 0.2, 195.0),
        ("86",  -48.0, -45.0, 0.2, 150.0),
        ("88",   65.0,  65.0, 0.2, 170.0),
    ], pal)
    return "cinderbrook_farm_floorless.jpg" if floorless else "cinderbrook_farm.jpg"


# ---------------------------------------------------------------------------
# 8. 3"+ BATTLEFIELD CENTERPIECES & ARTILLERY (20–25)
# ---------------------------------------------------------------------------
def scene_centerpiece(floorless=True):
    pal = setup_scene(
        board_center=(0, 5, 34),
        board_span=600,
        table_z=-20.2,
        cam_pos=(-175, -600, 485),
        cam_target=(0, 8, 28),
        lens=46.0,
    )
    make_board(-285, 285, -185, 195, z_top=0.0, thickness=20.0, look=pal["earth"], roll=2.0, clod=1.2)

    put(21, -168.0,  92.0, 0.0, -12.0, pal["stone"],    floorless=floorless)
    put(22,    0.0,  98.0, 0.0,   8.0, pal["iron"])
    put(20,  172.0,  86.0, 0.0,  15.0, pal["concrete"])
    put(23, -155.0, -72.0, 0.0,  18.0, pal["iron"])
    put(24,    8.0, -76.0, 0.0,  -6.0, pal["canvas"])
    put(25,  170.0, -72.0, 0.0, -16.0, pal["iron"])

    put("09",  -72.0,   5.0, 0.0,  20.0, pal["earth"])
    put("10",   85.0,   2.0, 0.0, -15.0, pal["timber"])

    add_figures([
        ("82",    0.0,  98.0, 79.0, 175.0),
        ("75",  172.0,  86.0, 77.0, 165.0),
        ("84", -168.0,  92.0,  0.2, 175.0),
        ("85",   15.0, -70.0,  4.0, 175.0),
        ("86",  145.0, -82.0,  0.2, 160.0),
        ("88",  -82.0, -72.0,  0.2, 190.0),
    ], pal)
    return "battlefield_centerpieces_floorless.jpg" if floorless else "battlefield_centerpieces.jpg"


# ---------------------------------------------------------------------------
# 9. ALL-FACTION SHRINES & MODULAR TRENCH WALLS (26–33)
# ---------------------------------------------------------------------------
def scene_faction():
    pal = setup_scene(
        board_center=(0, 8, 28),
        board_span=580,
        table_z=-20.2,
        cam_pos=(-165, -575, 470),
        cam_target=(0, 10, 24),
        lens=46.0,
    )
    make_board(-270, 270, -175, 195, z_top=0.0, thickness=20.0, look=pal["earth"], roll=2.0, clod=1.2)

    put(26, -245.0,  82.0, 0.0,   0.0, pal["stone"])
    put(32,   -2.0, 118.0, 0.0,   0.0, pal["stone"])
    put(29,  118.0,  82.0, 0.0,   0.0, pal["hellstone"])

    put(27, -182.0, -18.0, 0.0,  15.0, pal["stone"])
    put(28,  175.0, -18.0, 0.0, -12.0, pal["hellstone"])
    put(30, -142.0,-112.0, 0.0,  22.0, pal["blight"])
    put(31,  -12.0,-105.0, 0.0, -10.0, pal["blight"])
    put(33,  128.0,-108.0, 0.0,  12.0, pal["hellstone"])

    add_figures([
        ("75", -185.0,  96.0, 16.0, 180.0),
        ("84",  175.0,  96.0, 16.0, 180.0),
        ("88",   38.0,  82.0,  0.2, 165.0),
        ("85",  -82.0, -52.0,  0.2, 195.0),
        ("89",   62.0, -55.0,  0.2, 155.0),
    ], pal)
    return "faction_terrain_diorama.jpg"


# ---------------------------------------------------------------------------
# 10. BLASTED FOREST — SHELL-STRIPPED WOODLAND (41–43)
# ---------------------------------------------------------------------------
def scene_forest():
    pal = setup_scene(
        board_center=(0, 0, 26),
        board_span=400,
        table_z=-18.2,
        cam_pos=(-135, -405, 325),
        cam_target=(0, 4, 22),
        lens=46.0,
    )
    make_board(-190, 190, -135, 135, z_top=0.0, thickness=18.0, look=pal["earth"], roll=2.2, clod=1.3)

    put(41, -102.0,  42.0, 0.0,  14.0, pal["wood_dead"])
    put(42,   88.0,  34.0, 0.0, -18.0, pal["wood_dead"])
    put(43,   -8.0, -68.0, 0.0,   6.0, pal["wood_dead"])

    put("09", -118.0, -72.0, 0.0,  35.0, pal["earth"])
    put("10",  112.0, -78.0, 0.0, -22.0, pal["timber"])

    add_figures([
        ("82",   90.0,  32.0, 0.2, 170.0),
        ("75",  -25.0, -18.0, 0.2, 185.0),
        ("84",  -85.0,  -8.0, 0.2, 155.0),
        ("86",   32.0, -52.0, 0.2, 195.0),
    ], pal)
    return "blasted_forest_diorama.jpg"


# ---------------------------------------------------------------------------
# 11. NO-MAN'S-LAND SCATTER, OBSTACLES & OBJECTIVES (08–14, 34–40)
# ---------------------------------------------------------------------------
def scene_scatter():
    pal = setup_scene(
        board_center=(0, 5, 24),
        board_span=520,
        table_z=-18.2,
        cam_pos=(-160, -525, 425),
        cam_target=(0, 6, 20),
        lens=46.0,
    )
    make_board(-245, 245, -160, 170, z_top=0.0, thickness=18.0, look=pal["earth"], roll=2.0, clod=1.2)

    put(39, -165.0,  95.0, 0.0,   0.0, pal["concrete"])
    put(40,   -5.0, 108.0, 0.0,   0.0, pal["stone"])
    put(36,  145.0, 102.0, 0.0, -15.0, pal["iron"])
    put(14, -185.0,  -5.0, 0.0,  22.0, pal["stone"])

    put(38,  -55.0,  15.0, 0.0,   8.0, pal["timber"])
    put(37,   58.0,  22.0, 0.0, -12.0, pal["stone"])
    put(12,  168.0,   8.0, 0.0, -25.0, pal["stone"])
    put(11, -182.0, -98.0, 0.0,  18.0, pal["timber"])
    put(13,  -95.0,-105.0, 0.0, -12.0, pal["iron"])

    put(34,  -15.0, -72.0, 0.0,   5.0, pal["concrete"])
    put(35,  112.0, -68.0, 0.0, -10.0, pal["iron"])
    put("09", -125.0, -42.0, 0.0, 28.0, pal["earth"])
    put("08",   45.0,-125.0, 0.0, 175.0, pal["canvas"])
    put("10",  165.0,-122.0, 0.0,  14.0, pal["timber"])

    add_figures([
        ("75",  -32.0,  62.0, 0.2, 165.0),
        ("84",   75.0, -18.0, 0.2, 190.0),
        ("85", -120.0,  25.0, 0.2, 155.0),
        ("88",   18.0,-102.0, 0.2, 180.0),
    ], pal)
    return "scatter_objectives_diorama.jpg"


# ---------------------------------------------------------------------------
# 12. FRONTLINE STREET & SYNCRETIC BASILICA PANORAMA (91–93, 112–123)
# ---------------------------------------------------------------------------
def scene_street():
    pal = setup_scene(
        board_center=(10, 15, 85),
        board_span=860,
        table_z=-20.2,
        cam_pos=(-325, -910, 620),
        cam_target=(10, 20, 82),
        lens=44.0,
    )
    make_board(-395, 415, -210, 235, z_top=0.0, thickness=20.0, look=pal["cobble"], roll=1.0, clod=0.7)

    stack_building((121, 122, 123), -12.0, 108.0, -90.0, pal, pal["stone"], pal["stone"], pal["stone"])
    stack_building((112, 113, 114), -298.0,  92.0,  0.0, pal, pal["stone"], pal["timber"], pal["timber"])
    stack_building((115, 116, 117), -225.0, -98.0,  8.0, pal, pal["stone"], pal["timber"], pal["timber"])
    stack_building((91,  92,  93),   225.0,  98.0,  0.0, pal, pal["stone"], pal["timber"], pal["timber"])
    stack_building((118, 119, 120),  290.0, -95.0, -6.0, pal, pal["stone"], pal["stone"],  pal["timber"])

    put("09",  -35.0, -108.0, 0.0,  18.0, pal["earth"])
    put("08",   75.0,  -95.0, 0.0, 165.0, pal["canvas"])
    put("10",  -95.0,  -35.0, 0.0, -20.0, pal["timber"])
    put("11",  125.0,  -15.0, 0.0,  28.0, pal["timber"])

    add_figures([
        ("75",   15.0, -28.0,  0.2, 175.0),
        ("84",   52.0, -45.0,  0.2, 160.0),
        ("85",  -65.0, -85.0,  0.2, 190.0),
        ("88",  290.0, -95.0,  0.2, 175.0),
        ("82",  -15.0,  85.0, 78.6, 175.0),
        ("86",  215.0,  95.0, 78.6, 180.0),
    ], pal)
    return "frontline_street.jpg"


# ---------------------------------------------------------------------------
# 13–17. INDIVIDUAL FRONTLINE STREET & BASILICA BUILDING DIORAMA CARDS
# ---------------------------------------------------------------------------
def scene_basilica():
    pal = setup_scene(
        board_center=(10, -5, 134),
        board_span=520,
        table_z=-18.2,
        cam_pos=(-420, -640, 445),
        cam_target=(10, -5, 136),
        lens=44.0,
    )
    make_board(-175, 200, -155, 145, z_top=0.0, thickness=18.0, look=pal["cobble"], roll=0.9, clod=0.6)
    stack_building((121, 122, 123), 0.0, 0.0, 0.0, pal, pal["stone"], pal["stone"], pal["stone"])

    put("08", -135.0, -85.0, 0.0, 145.0, pal["canvas"])
    put("09",  130.0, -95.0, 0.0,  20.0, pal["earth"])
    put("11", -138.0,  78.0, 0.0,  18.0, pal["timber"])

    add_figures([
        ("75", -112.0,  -5.0,   0.2,  95.0),
        ("84",  -98.0, -42.0,   0.2, 130.0),
        ("88",   15.0,-105.0,   0.2, 175.0),
        ("82",  -48.0, -55.0,  78.6, 145.0),
        ("85",  -52.0, -48.0, 150.6, 150.0),
    ], pal)
    return "card_basilica.jpg"


def scene_townhouse():
    pal = setup_scene(
        board_center=(0, 0, 118),
        board_span=420,
        table_z=-16.2,
        cam_pos=(-365, -535, 385),
        cam_target=(0, 0, 120),
        lens=44.0,
    )
    make_board(-145, 145, -125, 125, z_top=0.0, thickness=16.0, look=pal["cobble"], roll=0.9, clod=0.6)
    stack_building((91, 92, 93), 0.0, 0.0, 0.0, pal, pal["stone"], pal["timber"], pal["timber"])

    put("08", -105.0, -85.0, 0.0, 155.0, pal["canvas"])
    put("09",   98.0, -82.0, 0.0,  15.0, pal["earth"])

    add_figures([
        ("75",  -32.0, -92.0,   0.2, 165.0),
        ("84",  -25.0, -28.0,  78.6, 155.0),
        ("82",   18.0, -25.0, 150.6, 165.0),
    ], pal)
    return "card_townhouse.jpg"


def scene_apothecary():
    pal = setup_scene(
        board_center=(0, 0, 115),
        board_span=420,
        table_z=-16.2,
        cam_pos=(-365, -535, 380),
        cam_target=(0, 0, 116),
        lens=44.0,
    )
    make_board(-140, 140, -135, 135, z_top=0.0, thickness=16.0, look=pal["cobble"], roll=0.9, clod=0.6)
    stack_building((112, 113, 114), 0.0, 0.0, 0.0, pal, pal["stone"], pal["timber"], pal["timber"])

    put("11", -96.0, -78.0, 0.0,  20.0, pal["timber"])
    put("09",  95.0, -88.0, 0.0, -18.0, pal["earth"])

    add_figures([
        ("89",  -12.0, -98.0,   0.2, 175.0),
        ("84",  -32.0, -35.0,  78.6, 145.0),
        ("82",    8.0, -28.0, 150.6, 170.0),
    ], pal)
    return "card_apothecary.jpg"


def scene_tavern():
    pal = setup_scene(
        board_center=(0, 0, 116),
        board_span=430,
        table_z=-16.2,
        cam_pos=(-370, -545, 385),
        cam_target=(0, 0, 118),
        lens=44.0,
    )
    make_board(-155, 155, -125, 125, z_top=0.0, thickness=16.0, look=pal["cobble"], roll=0.9, clod=0.6)
    stack_building((115, 116, 117), 0.0, 0.0, 0.0, pal, pal["stone"], pal["timber"], pal["timber"])

    put("08", -112.0, -85.0, 0.0, 160.0, pal["canvas"])
    put("11",  112.0, -82.0, 0.0, -22.0, pal["timber"])

    add_figures([
        ("75",  -18.0, -88.0,   0.2, 175.0),
        ("85",   42.0, -22.0,  78.6, 165.0),
        ("82",  -10.0, -24.0, 150.6, 175.0),
    ], pal)
    return "card_tavern.jpg"


def scene_belltower():
    pal = setup_scene(
        board_center=(0, 0, 142),
        board_span=470,
        table_z=-16.2,
        cam_pos=(-430, -640, 460),
        cam_target=(0, 0, 144),
        lens=44.0,
    )
    make_board(-140, 140, -130, 130, z_top=0.0, thickness=16.0, look=pal["cobble"], roll=0.9, clod=0.6)
    stack_building((118, 119, 120), 0.0, 0.0, 0.0, pal, pal["stone"], pal["stone"], pal["timber"])

    put("09", -95.0, -80.0, 0.0,  22.0, pal["earth"])
    put("08",  95.0, -82.0, 0.0, 155.0, pal["canvas"])

    add_figures([
        ("75",    0.0, -85.0,   0.2, 175.0),
        ("88",   18.0, -32.0,   0.2, 185.0),
        ("82",  -18.0, -28.0,  78.6, 155.0),
        ("85",   15.0, -25.0, 150.6, 165.0),
    ], pal)
    return "card_belltower.jpg"


def scene_doors():
    pal = setup_scene(
        board_center=(0, 0, 24),
        board_span=190,
        table_z=-12.2,
        cam_pos=(-60, -175, 118),
        cam_target=(0, 0, 24),
        lens=48.0,
    )
    make_board(-78, 78, -56, 56, z_top=0.0, thickness=12.0, look=pal["cobble"], roll=0.7, clod=0.5, subs_x=64, subs_y=48)
    # Street Door (132) showing plated/boarded outside; Basilica Door (133) turned 180° showing braced sandbagged inside!
    put(132, -32.0,  6.0, 0.0,  -15.0, pal["timber"])
    put(133,  34.0,  6.0, 0.0,  162.0, pal["timber"])
    add_figures([
        ("84", -4.0, -24.0, 0.2, 168.0),
    ], pal)
    return "card_doors.jpg"


SCENES = {
    "bridge":               scene_bridge,
    "foam":                 scene_foam,
    "trench":               scene_trench,
    "crooked":              scene_crooked,
    "rail":                 lambda: scene_rail(True),
    "rail_floor":           lambda: scene_rail(False),
    "abbey":                lambda: scene_abbey(True),
    "abbey_floor":          lambda: scene_abbey(False),
    "farm":                 lambda: scene_farm(True),
    "farm_floor":           lambda: scene_farm(False),
    "centerpiece":          lambda: scene_centerpiece(True),
    "centerpiece_floor":    lambda: scene_centerpiece(False),
    "faction":              scene_faction,
    "forest":               scene_forest,
    "scatter":              scene_scatter,
    "street":               scene_street,
    "basilica":             scene_basilica,
    "townhouse":            scene_townhouse,
    "apothecary":           scene_apothecary,
    "tavern":               scene_tavern,
    "belltower":            scene_belltower,
    "doors":                scene_doors,
}


def render_one(key):
    _MESH_CACHE.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    out_name = SCENES[key]()
    out_path = os.path.join(OUT_DIR, out_name)
    bpy.context.scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED [{key}] -> {out_path}", flush=True)


def main():
    argv = sys.argv
    args = argv[argv.index("--") + 1:] if "--" in argv else []
    targets = args or list(SCENES.keys())
    for key in targets:
        if key not in SCENES:
            raise SystemExit(f"Unknown scene: {key}. Valid: {', '.join(SCENES)}")
        render_one(key)


if __name__ == "__main__":
    main()
