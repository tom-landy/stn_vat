#!/usr/bin/env python3
"""Studio picture of the Order of the Iron Knell. Needs Blender's Python module: pip install bpy."""
import math
import os

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1620, 1050
STONE, BRONZE = ((.24, .225, .2), .85, 0), ((.34, .2, .075), .5, .45)
# file prefix, x, y, turn in degrees, finish
SCENE = [("79", -72, 66, 12, STONE), ("80", 48, 54, -6, STONE), ("77", -14, 0, 4, BRONZE), ("78", 84, 4, -14, BRONZE),
         ("75", 24, -24, -2, BRONZE), ("81", -58, -10, 12, BRONZE), ("83", -96, -30, 16, BRONZE), ("90", 122, -30, -24, BRONZE),
         ("88", 52, -46, -8, BRONZE), ("85", -62, -62, 14, BRONZE), ("86", -30, -54, 8, BRONZE), ("76", -2, -68, 4, BRONZE),
         ("84", 26, -74, -4, BRONZE), ("87", 84, -62, -14, BRONZE), ("89", 112, -74, -18, BRONZE), ("82", -100, -72, 24, BRONZE)]


def material(name, colour, rough, metal):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    node = m.node_tree.nodes["Principled BSDF"]
    node.inputs["Base Color"].default_value = (*colour, 1)
    node.inputs["Roughness"].default_value = rough
    node.inputs["Metallic"].default_value = metal
    return m


def aim(obj, spot, target):
    obj.location = spot
    obj.rotation_euler = (Vector(target)-Vector(spot)).to_track_quat("-Z", "Y").to_euler()


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    finish = {}
    for prefix, x, y, turn, look in SCENE:
        name = next(f for f in sorted(os.listdir(os.path.join(HERE, "stl"))) if f.startswith(prefix+"_"))
        bpy.ops.wm.stl_import(filepath=os.path.join(HERE, "stl", name))
        obj = bpy.context.object
        obj.location, obj.rotation_euler = (x, y, 0), (0, 0, math.radians(turn))
        if look not in finish:
            finish[look] = material(str(look), *look)
        obj.data.materials.append(finish[look])
    bpy.ops.mesh.primitive_plane_add(size=6000)
    bpy.context.object.data.materials.append(material("ground", (.05, .047, .043), .9, 0))
    world = bpy.data.worlds.new("world")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (.42, .5, .62, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = .2
    for spot, power, size, tint in [((-260, -300, 330), 3.6e6, 150, (1, .9, .76)), ((330, -120, 170), 1.1e6, 220, (.68, .8, 1)),
                                    ((60, 330, 260), 2.2e6, 120, (1, .82, .6))]:
        lamp = bpy.data.objects.new("lamp", bpy.data.lights.new("lamp", "AREA"))
        lamp.data.energy, lamp.data.size, lamp.data.color = power, size, tint
        scene.collection.objects.link(lamp)
        aim(lamp, spot, (10, 0, 30))
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.lens, cam.data.clip_end = 83, 9999
    aim(cam, (0, -640, 235), (8, 0, 54))
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = 40, True
    scene.render.resolution_x, scene.render.resolution_y = W, H
    scale = float(os.environ.get("PREVIEW", 1))
    scene.render.resolution_percentage = int(100*scale)
    if scale < 1:
        scene.cycles.samples = 12
    scene.view_settings.view_transform = "AgX"
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 90
    scene.render.filepath = os.path.join(HERE, "previews", "iron_knell_faction.jpg")
    bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
