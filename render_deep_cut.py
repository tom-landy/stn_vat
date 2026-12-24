#!/usr/bin/env python3
"""Pictures of the Deep Cut. Needs Blender's Python module: pip install bpy.

python3 render_deep_cut.py board|eye|foam|links ...     PREVIEW=.4 gives a quick draft
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

from deep_cut_layout import CELL, H, W, solve, stl

HERE = os.path.dirname(os.path.abspath(__file__))
# figure, x, y, height of the floor it stands on, turn
FIGURES = [("84", 180, 459, 26, 178), ("85", 213, 460, 26, 184), ("75", 300, 391, 6, 80), ("76", 456, 389, 6, 95), ("88", 270, 262, 6, 5),
           ("87", 622, 448, 6, 90), ("78", 732, 487, 8.3, 200), ("86", 420, 89, 6, 95), ("89", 268, 90, 6, 60), ("90", 330, 89, 6, 95), ("82", 612, 100, 6, 88)]
# older pieces out on the open ground, to show the sets mixing
SCATTER = [("09", 115, 165, 20), ("10", 420, 235, -8), ("12", 548, 285, 30), ("11", 590, 215, 15), ("36", 730, 345, -35), ("43", 120, 288, 8), ("08", 765, 235, 62)]


def paint(name, dark, light, rough=.85, dry=.55):
    """Base colour with a dry-brushed edge, the way a print is usually painted."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n, l = m.node_tree.nodes, m.node_tree.links
    body = n["Principled BSDF"]
    body.inputs["Roughness"].default_value = rough
    geo, ramp, grime, mix = n.new("ShaderNodeNewGeometry"), n.new("ShaderNodeValToRGB"), n.new("ShaderNodeTexNoise"), n.new("ShaderNodeMix")
    ramp.color_ramp.elements[0].position, ramp.color_ramp.elements[1].position = .44, dry
    ramp.color_ramp.elements[0].color, ramp.color_ramp.elements[1].color = (*[c*.45 for c in dark], 1), (*light, 1)
    mid = ramp.color_ramp.elements.new(.495)
    mid.color = (*dark, 1)
    l.new(geo.outputs["Pointiness"], ramp.inputs[0])
    grime.inputs["Scale"].default_value = .045
    grime.inputs["Detail"].default_value = 6
    l.new(geo.outputs["Position"], grime.inputs["Vector"])
    mix.data_type, mix.blend_type = "RGBA", "MULTIPLY"
    mix.inputs[0].default_value = .8
    tone = n.new("ShaderNodeValToRGB")
    tone.color_ramp.elements[0].position, tone.color_ramp.elements[1].position = .3, .7
    tone.color_ramp.elements[0].color, tone.color_ramp.elements[1].color = (.45, .38, .3, 1), (1, 1, 1, 1)
    l.new(grime.outputs["Fac"], tone.inputs[0])
    l.new(ramp.outputs[0], mix.inputs[6])
    l.new(tone.outputs[0], mix.inputs[7])
    l.new(mix.outputs[2], body.inputs["Base Color"])
    return m


def plain(name, colour, rough=.6):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*colour, 1)
    node.inputs["Roughness"].default_value = rough
    return m


_meshes = {}


def put(piece, matrix, look):
    if piece not in _meshes:
        bpy.ops.wm.stl_import(filepath=stl(piece))
        first = bpy.context.object
        _meshes[piece] = first.data
        bpy.data.objects.remove(first)
    mesh = _meshes[piece]
    if not mesh.materials:
        mesh.materials.append(look)
    obj = bpy.data.objects.new(f"piece {piece}", mesh)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = Matrix([list(map(float, row)) for row in matrix])
    obj.material_slots[0].link = "OBJECT"
    obj.material_slots[0].material = look
    return obj


def ground(foam, look, churned, south=0):
    """The foam blocks. Churned gives them the filler-and-grit skin of a finished board."""
    for i, j in foam:
        if not churned:
            bpy.ops.mesh.primitive_cube_add(size=1, location=((i+.5)*CELL, (j+.5)*CELL+south, 25))
            bpy.context.object.scale = (CELL, CELL, 50)
        else:
            bpy.ops.mesh.primitive_grid_add(x_subdivisions=70, y_subdivisions=70, size=CELL, location=((i+.5)*CELL, (j+.5)*CELL+south, 49.9))
            top = bpy.context.object
            top.data.materials.append(look)
            for scale, strength, name in ((30, 2.6, "roll"), (5, 1.5, "clod")):
                tex = bpy.data.textures.get(name) or bpy.data.textures.new(name, "CLOUDS")
                tex.noise_scale, tex.noise_depth = scale, 3
                mod = top.modifiers.new(name, "DISPLACE")
                mod.texture, mod.strength, mod.mid_level, mod.texture_coords = tex, strength, .35, "GLOBAL"
            bpy.ops.object.shade_smooth()
            bpy.ops.mesh.primitive_cube_add(size=1, location=((i+.5)*CELL, (j+.5)*CELL+south, 24.5))
            bpy.context.object.scale = (CELL, CELL, 49)
        bpy.context.object.data.materials.append(look)


def aim(obj, spot, target):
    obj.location = spot
    obj.rotation_euler = (Vector(target)-Vector(spot)).to_track_quat("-Z", "Y").to_euler()


def at(x, y, z=0, turn=0):
    a = math.radians(turn)
    return [[math.cos(a), -math.sin(a), 0, x], [math.sin(a), math.cos(a), 0, y], [0, 0, 1, z], [0, 0, 0, 1]]


# An FC-50 trench along y = -94 to 0 with a lane let into its north side.
LINKS = [(51, 0, 0, 0, 0), (124, 120, 0, 0, 0), (53, 300, 0, 0, 0), (54, 420, 0, 0, 0),
         (50, 120, -94, 0, 180), (52, 240, -94, 0, 180), (59, 360, -94, 0, 180), (51, 480, -94, 0, 180),
         *[(62, x, -92, 0, 0) for x in (0, 120, 240, 360)], (94, 240, 46, 0, 90), (125, 240, 166, 0, 90)]
LINK_TOPS = [(111, 180, 46, 50, 90), (111, 240, 106, 50, -90), (110, 180, 226, 50, 90), (110, 240, 226, 50, 0)]
LINK_FIGURES = [("75", 209, -48, 7.8, 40), ("84", 60, 14, 15, 180), ("85", 345, 14, 15, 178), ("86", 212, 30, 6, 95), ("88", 206, 150, 54.4, 90),
                ("89", 213, 100, 6, 88), ("90", 330, -52, 7.8, 200)]


def shoot(kind):
    _meshes.clear()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    lanes, parapets, foam = solve()
    timber = paint("timber", (.105, .07, .043), (.42, .33, .22))
    canvas = paint("canvas", (.1, .074, .044), (.45, .37, .24))
    earth = paint("earth", (.085, .06, .042), (.25, .19, .135), .95, .6)
    figure = paint("figure", (.17, .115, .05), (.6, .47, .25), .5)
    resin, blue = plain("print", (.36, .33, .29)), plain("foam", (.09, .3, .5), .8)
    diagram = kind == "foam"
    links = kind == "links"
    if links:
        lanes, parapets, foam = [], [], set()
    for piece, m in lanes:
        if diagram and piece == 104:
            m = m.copy()
            m[2, 3] += 55
        put(piece, m, resin if diagram else canvas if piece == 104 else timber)
    for n, (piece, m) in enumerate(parapets):
        if diagram:
            m = m.copy()
            m[2, 3] += 32
        put(piece, m, resin if diagram else canvas)
    ground(foam, blue if diagram else earth, not diagram)
    if links:
        for p, *spot in LINKS+LINK_TOPS:
            put(p, at(*spot), canvas if spot[2] else timber)
        put(126, at(156, 151, 50, -90), timber)
        for p, *spot in LINK_FIGURES:
            put(p, at(*spot), figure)
        for p, *spot in (("09", 70, 150, 49.8, 25), ("10", 345, 130, 49.8, -12), ("43", 75, 262, 49.8, 8), ("08", 400, 225, 49.8, 40)):
            put(p, at(*spot), timber)
        for south, rows in ((46, [(i, j) for i in range(8) for j in range(4) if i != 3 or j > 2]), (-200, [(i, 0) for i in range(8)])):
            ground(rows, earth, True, south)
    elif not diagram:
        for f, x, y, z, turn in FIGURES:
            a = math.radians(turn)
            put(f, [[math.cos(a), -math.sin(a), 0, x], [math.sin(a), math.cos(a), 0, y], [0, 0, 1, z], [0, 0, 0, 1]], figure)
        for f, x, y, turn in SCATTER:
            a = math.radians(turn)
            put(f, [[math.cos(a), -math.sin(a), 0, x], [math.sin(a), math.cos(a), 0, y], [0, 0, 1, 49.8], [0, 0, 0, 1]], timber)
    bpy.ops.mesh.primitive_plane_add(size=9000, location=(400, 200, -.2))
    bpy.context.object.data.materials.append(plain("table", (.035, .035, .038), .9))
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    back = world.node_tree.nodes["Background"]
    back.inputs[0].default_value = (.5, .57, .68, 1)
    back.inputs[1].default_value = .75 if kind != "eye" else .8
    mid = Vector((W*CELL/2, H*CELL/2, 20))
    for spot, power, size, tint in [((-500, 900, 900), 6.5e7 if kind != "eye" else 2.6e7, 260, (1, .86, .68)), ((1300, -500, 700), 6e6, 600, (.7, .82, 1))]:
        lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA"))
        lamp.data.energy, lamp.data.size, lamp.data.color = power, size, tint
        scene.collection.objects.link(lamp)
        aim(lamp, spot, mid)
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_start, cam.data.clip_end = 1, 9999
    wide, high = 1800, 1125
    if links:
        aim(cam, (165, -260, 700), (222, 72, 0))
        cam.data.lens = 45
    elif kind == "eye":
        aim(cam, (103, 389, 43), (300, 394, 30))
        cam.data.lens = 23
    else:
        aim(cam, (250, -560, 800), (415, 262, 0))
        cam.data.lens = 47
    scene.render.engine = "CYCLES"
    scale = float(os.environ.get("PREVIEW", 1))
    scene.cycles.samples, scene.cycles.use_denoising = (32 if scale == 1 else 10), True
    scene.render.resolution_x, scene.render.resolution_y = wide, high
    scene.render.resolution_percentage = int(100*scale)
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    name = dict(board="deep_cut", eye="deep_cut_inside", foam="deep_cut_foam", links="deep_cut_links")[kind]
    scene.render.filepath = os.path.join(os.environ.get("OUT", os.path.join(HERE, "previews")), name+".jpg")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    for k in sys.argv[1:] or ("board", "eye", "foam", "links"):
        shoot(k)
