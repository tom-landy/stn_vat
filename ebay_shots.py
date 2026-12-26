#!/usr/bin/env python3
"""Clean studio pictures of the Frontline Street buildings, for shop listings.

Square, plain backdrop, one grey as printed, no text and no props, so a picture shows
only what is in the box. Needs Blender's Python module: pip install bpy

    python3 ebay_shots.py                     every picture
    python3 ebay_shots.py basilica            one building
    python3 ebay_shots.py basilica 05 09      only these shots of it
    PREVIEW=.35 OUT=/tmp python3 ebay_shots.py basilica     quick draft

Pictures go to listing_photos/<building>/.
"""
import glob
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.join(HERE, "listing_photos"))
SCALE = float(os.environ.get("PREVIEW", 1))
SIZE = 1600
LENS = 85
STOREY = (0, 76, 148)               # heights of the three storeys once stacked
SETS = dict(basilica=((121, 122, 123), 133, 90), townhouse=((91, 92, 93), 132, 0), apothecary=((112, 113, 114), 132, 0),
            tavern=((115, 116, 117), 132, 0), belltower=((118, 119, 120), 132, 0))


def paint(name, colour, rough):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value, b.inputs["Roughness"].default_value = (*colour, 1), rough
    return m


class Studio:
    def __init__(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        self.scene = s = bpy.context.scene
        self.meshes, self.shown = {}, []
        self.plastic = paint("plastic", (.165, .17, .175), .46)
        self.card = paint("backdrop", (.86, .86, .86), .95)
        s.world = w = bpy.data.worlds.new("world")
        w.use_nodes = True
        w.node_tree.nodes["Background"].inputs[0].default_value = (1, 1, 1, 1)
        w.node_tree.nodes["Background"].inputs[1].default_value = .5
        s.camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
        s.camera.data.clip_end = 30000
        s.collection.objects.link(s.camera)
        s.render.engine = "CYCLES"
        c = s.cycles
        c.samples, c.use_denoising, c.max_bounces = int(os.environ.get("SAMPLES", 14)), True, 3
        c.use_adaptive_sampling, c.adaptive_threshold = True, .06
        s.render.use_persistent_data = True
        s.render.threads_mode, s.render.threads = "FIXED", int(os.environ.get("THREADS", os.cpu_count()))
        s.render.resolution_x = s.render.resolution_y = SIZE
        s.render.resolution_percentage = int(100*SCALE)
        s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - High Contrast"
        s.view_settings.exposure = .55
        s.render.image_settings.file_format, s.render.image_settings.quality = "JPEG", 93

    def put(self, piece, x=0, y=0, z=0, turn=0):
        if piece not in self.meshes:
            bpy.ops.wm.stl_import(filepath=glob.glob(os.path.join(HERE, "stl", f"{piece}_*.stl"))[0])
            o = bpy.context.object
            o.data.materials.append(self.plastic)
            # facets shallower than this are under 0.2 mm deep, too fine for a 0.4 mm nozzle to show
            o.data.shade_smooth()
            o.data.set_sharp_from_angle(angle=math.radians(38))
            v = np.empty(len(o.data.vertices)*3)
            o.data.vertices.foreach_get("co", v)
            self.meshes[piece] = o.data, v.reshape(-1, 3)
            bpy.data.objects.remove(o)
        mesh, v = self.meshes[piece]
        o = bpy.data.objects.new(str(piece), mesh)
        self.scene.collection.objects.link(o)
        o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
        a = math.radians(turn)
        self.shown.append((o, np.stack([v[:, 0]*math.cos(a)-v[:, 1]*math.sin(a)+x, v[:, 0]*math.sin(a)+v[:, 1]*math.cos(a)+y, v[:, 2]+z], 1)))

    def size(self, piece, turn):
        self.put(piece, 0, 0, 0, turn)
        o, p = self.shown.pop()
        bpy.data.objects.remove(o)
        return p

    def aim(self, o, at, to):
        o.matrix_world = Matrix.Translation(at) @ (Vector(to)-Vector(at)).to_track_quat("-Z", "Y").to_matrix().to_4x4()

    def shoot(self, path, compass, rise, crop=None, fill=.9, open_top=False):
        """compass: degrees round from the front, positive to the viewer's right. rise: degrees up.
        crop: (across, down, size) of the part wanted, as shares of the uncropped picture. open_top: light from higher up, to reach the floor of a room."""
        pts = np.concatenate([p for _, p in self.shown])
        a, e = math.radians(compass), math.radians(rise)
        back = np.array([math.sin(a)*math.cos(e), -math.cos(a)*math.cos(e), math.sin(e)])
        r = np.array([math.cos(a), math.sin(a), 0])
        u = np.cross(back, r)
        target, far = (pts.max(0)+pts.min(0))/2, 1200.
        for _ in range(60):
            q = pts-target
            deep = far-q@back
            h, v = q@r/deep*LENS/36, q@u/deep*LENS/36
            target = target+(r*(h.max()+h.min())+u*(v.max()+v.min()))/2*far*36/LENS*.8
            far *= 1+.7*(max(np.ptp(h), np.ptp(v))/fill-1)
        cam, size = self.scene.camera, 1.
        cam.data.shift_x = cam.data.shift_y = 0
        if crop:
            x, y, size = crop
            cam.data.shift_x, cam.data.shift_y = (x-.5)/size, (.5-y)/size
        cam.data.lens = LENS/size
        self.aim(cam, target+back*far, target)
        # a sheet of card, flat under the model and curving up behind it
        span = np.ptp(pts, 0).max()
        floor, extra = pts[:, 2].min()-.05, []
        line = [(-9*span, 0), (1.6*span, 0)]+[(1.6*span+1.5*span*math.sin(t), 1.5*span*(1-math.cos(t))) for t in np.linspace(0, math.pi/2, 24)]+[(3.1*span, 12*span)]
        sheet = bpy.data.meshes.new("card")
        flat = np.array([-math.sin(a), math.cos(a), 0])
        mid = np.array([*((pts.max(0)+pts.min(0))/2)[:2], floor])
        sheet.from_pydata([tuple(mid+flat*d+r*s*12*span+np.array([0, 0, z])) for d, z in line for s in (-1, 1)], [], [(2*i, 2*i+1, 2*i+3, 2*i+2) for i in range(len(line)-1)])
        for f in sheet.polygons:
            f.use_smooth = True
        sheet.materials.append(self.card)
        extra.append(bpy.data.objects.new("card", sheet))
        self.scene.collection.objects.link(extra[0])
        # one soft key raking across from the left, a weak fill from the right
        heart = (pts.max(0)+pts.min(0))/2
        # close-ups that look in through an opening get some light from beside the camera
        flash = (.12, 2.2*math.cos(e), 2.2*math.sin(e)+.1, 13, .3)
        for side, front, up, power, size_ in (((-1.0, .7, 2.5, 82, .8) if open_top else (-1.9, 1.0, 1.6, 72, .6)), (2.2, 1.5, .8, 9, 2.2), *([flash] if crop and not open_top else [])):
            lamp = bpy.data.lights.new("lamp", "AREA")
            lamp.energy, lamp.size = power*span*span, size_*span
            o = bpy.data.objects.new("lamp", lamp)
            self.scene.collection.objects.link(o)
            self.aim(o, heart+(r*side-flat*front+np.array([0, 0, up]))*span, heart)
            extra.append(o)
        self.scene.view_settings.exposure = .8 if open_top else .4 if crop else .55
        os.makedirs(os.path.dirname(path), exist_ok=True)
        self.scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        for o in extra:
            bpy.data.objects.remove(o)

    def clear(self):
        for o, _ in self.shown:
            bpy.data.objects.remove(o)
        self.shown = []


def lay(studio, who, what):
    """what: whole, apart, box (everything in the listing, side by side), door, or 0 to 2 for one storey."""
    ids, door, turn = SETS[who]
    if what in ("whole", "apart"):
        for i, (n, z) in enumerate(zip(ids, STOREY)):
            studio.put(n, 0, 0, z+(i*62 if what == "apart" else 0), turn)
    elif what == "box":
        # ground floor and door in front, the storeys that go on top behind
        ground, second, top = (studio.size(n, turn) for n in ids)
        row = ground[:, 1].max()+30
        studio.put(ids[0], -ground[:, 0].min(), 0, 0, turn)
        studio.put(ids[1], -second[:, 0].min(), row-second[:, 1].min(), 0, turn)
        studio.put(ids[2], np.ptp(second[:, 0])+24-top[:, 0].min(), row-top[:, 1].min(), 0, turn)
        studio.put(door, np.ptp(ground[:, 0])+48, ground[:, 1].min()+22, 0, 0)
    elif what == "scale":
        lay(studio, who, "whole")
        front = min(p[:, 1].min() for _, p in studio.shown)
        studio.put(75, 34, front-34, 0, 0)
    elif what == "door":
        studio.put(door, -30, 0, 0, 0)
        studio.put(door, 30, 0, 0, 180)
    else:
        studio.put(ids[what], 0, 0, 0, turn)


# name, what to lay out, compass, rise, crop. Up to 24 a building, which is what eBay takes.
def shots(roof, *details):
    out = [("front", "whole", -32, 16), ("front_other_side", "whole", 34, 16), ("back", "whole", 148, 18), ("back_other_side", "whole", -148, 18),
           ("storeys_lifted_apart", "apart", -32, 14), ("everything_included", "box", 14, 42),
           ("ground_floor", 0, -30, 48), ("ground_floor_from_behind", 0, 150, 48), ("second_floor", 1, -30, 48), ("second_floor_from_behind", 1, 150, 48),
           ("roof", 2, roof, 40), ("roof_from_behind", 2, roof-180 if roof > 0 else roof+180, 40)]
    if roof > 0:            # the open side makes the better first picture
        out[0], out[1] = (out[0][0], *out[1][1:]), (out[1][0], *out[0][1:])
    out += [("detail_"+d[0], *d[1:]) for d in details]
    out += [("door_front_and_back", "door", -20, 22), ("scale_with_miniature_NOT_INCLUDED", "scale", -24, 12)]
    return [(f"{i:02d}_{s[0]}", *s[1:]) for i, s in enumerate(out, 1)]


SHOTS = dict(
    basilica=shots(-30, ("west_portal", "whole", -32, 16, (.61, .78, .36)), ("altar_screen", 0, -30, 48, (.42, .33, .44)), ("stair_and_font", 0, 150, 48, (.6, .32, .46)),
                   ("pews", 0, -150, 48, (.42, .38, .38)), ("bookcases", 1, -30, 48, (.38, .33, .42)), ("ladder_and_windows", 1, -150, 48, (.56, .3, .44)),
                   ("dome_shell_hole", 2, 150, 48, (.47, .5, .5)), ("apse", "whole", 148, 18, (.62, .7, .42)), ("bell_gable_and_dish", 2, -30, 48, (.5, .74, .46))),
    townhouse=shots(30, ("door_and_saint", "whole", 34, 16, (.41, .79, .36)), ("stair", 0, 30, 48, (.56, .32, .44)), ("back_door", 0, 150, 48, (.52, .32, .46)),
                    ("bedroom", 1, -30, 48, (.6, .36, .42)), ("ladder_and_hearth", 1, 150, 48, (.62, .34, .44)), ("sandbagged_breach", "whole", 34, 16, (.54, .5, .4)),
                    ("attic", 2, 30, 48, (.62, .5, .5)), ("rafters_and_slates", 2, -150, 48, (.45, .55, .5))),
    apothecary=shots(-30, ("shopfront", "whole", 34, 16, (.4, .79, .36)), ("crow_stepped_gable", "whole", 34, 16, (.4, .27, .42)), ("counter", 0, 150, 48, (.52, .36, .44)),
                     ("stair_and_bed", 0, -30, 48, (.56, .33, .46)), ("ward", 1, 150, 48, (.44, .34, .46)), ("ladder", 1, 30, 48, (.58, .32, .46)),
                     ("broken_roof", 2, 150, 48, (.38, .5, .52)), ("attic", 2, -30, 48, (.42, .36, .48))),
    tavern=shots(30, ("chalice_sign", "whole", 34, 16, (.46, .77, .34)), ("bar_and_casks", 0, -150, 48, (.45, .36, .4)), ("stair", 0, 30, 48, (.52, .32, .44)),
                 ("hearth_and_tables", 0, -30, 48, (.66, .36, .44)), ("billets", 1, 150, 48, (.56, .34, .46)), ("beds_and_ladder", 1, -30, 48, (.58, .34, .46)),
                 ("sandbagged_corner", "whole", 34, 16, (.57, .5, .42)), ("dormer", 2, -30, 48, (.42, .7, .46)), ("loft", 2, 30, 48, (.66, .52, .5))),
    belltower=shots(30, ("street_arch", "whole", 34, 16, (.42, .82, .34)), ("clock", "whole", 34, 16, (.41, .57, .32)), ("portcullis_and_stair", 0, -30, 48, (.52, .3, .46)),
                    ("guard_stores", 0, 150, 48, (.6, .4, .46)), ("guardroom", 1, 150, 48, (.46, .4, .5)), ("ladder_and_breach", 1, 30, 48, (.5, .36, .5)),
                    ("bell", 2, -14, 2, (.5, .84, .4)), ("spire_shell_hole", 2, 30, 48, (.42, .55, .44))))


if __name__ == "__main__":
    names = [a for a in sys.argv[1:] if a in SETS] or list(SETS)
    only = [a for a in sys.argv[1:] if a not in SETS]
    for who in names:
        studio = Studio()
        for name, what, compass, rise, *crop in SHOTS[who]:
            if only and name[:2] not in only:
                continue
            lay(studio, who, what)
            studio.shoot(os.path.join(OUT, who, name+".jpg"), compass, rise, crop[0] if crop else None, open_top=what in (0, 1, "box"))
            studio.clear()
            print("rendered", who, name, flush=True)
