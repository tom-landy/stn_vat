"""Blackbell Junction, a ruined railhead for 32 mm miniatures. All dimensions in mm."""
import math

import manifold3d as md
import numpy as np

from generate_trench_kit import export_stl, union_all
from last_vigil import MASONRY, facade, floor, lancet, relief, stone
from cinderbrook import timber, batten, barrel, thin_panel


def boss(x, y, z, radius=1.6, depth=.47, segments=12):
    """Tapered circular casting on a face looking towards -Y."""
    return (md.Manifold.cylinder(depth+.12, radius+.26, radius-depth*2.1, segments)
            .rotate([90,0,0]).translate([x,y+.12,z]))


def ring(x, y, z, radius, width, depth):
    outer = boss(x,y,z,radius,depth,64)
    # The inside rim tapers in the other direction to support the upper arc.
    core = md.Manifold.cylinder(depth+.4,radius-width-.42,radius-width+2.1*(depth+.2),64)
    return outer - core.rotate([90,0,0]).translate([x,y+.2,z])


def stroke(x, y, z, angle, start, end, width, depth=.78):
    """Clock hand or spoke, with a pitched return to its backing in any orientation."""
    points = np.array([[dx,dy,dz] for dx in [-width/2,width/2]
                       for dz in [start,end] for dy in [-depth,.1]])
    # Add the lower bevel after rotation so even a horizontal hand is supported.
    a = math.radians(angle)
    points[:,[0,2]] = points[:,[0,2]] @ [[math.cos(a),-math.sin(a)],[math.sin(a),math.cos(a)]]
    lower = points[1::2].copy()
    lower[:,2] -= 2*(depth+.1)
    return md.Manifold.hull_points(np.vstack([points,lower])).translate([x,y,z])


def clock(y,z):
    parts = [boss(0,y,z,22,1.25,72), ring(0,y-1.25,z,19.2,4.6,.8)]
    face = y-1.25
    for i in range(12):
        parts.append(stroke(0,face,z,30*i,10.8 if i%3==0 else 12,15,1.9 if i%3==0 else 1.3))
    parts.extend([stroke(0,face,z,-55,-1,8.8,2.35,1.25),
                  stroke(0,face,z,65,-2,12,1.6,1.2), boss(0,face,z,5.5,1.85,32)])
    return union_all(parts)


def winged_wheel(y,z):
    """The railway's cast badge, shared by the shed and water tank."""
    parts = [ring(0,y,z,10,4,.68), boss(0,y,z,4,1,24)]
    for a in range(0,360,60):
        parts.append(stroke(0,y,z,a,0,8,1.65,.65))
    for i in range(3):
        blade = batten(7,22-3*i,z+2-i*4,z+5-i*4,3.6,1.05,y)
        parts += [blade,blade.mirror([1,0,0])]
    return union_all(parts)


def girder(x,y,h):
    parts = [stone(x,y,2,7,14,h-2),stone(x,y,2,10,16,11),
             stone(x,y-7,2,4,2.5,h-2,.3)]
    for z in range(16,int(h)-1,10):
        parts.append(boss(x,y-8.25,z))
    return union_all(parts)


def station(*, floorless=False):
    parts = [] if floorless else floor(168,104)
    profile = [(-72,67),(-59,67),(-52,62),(-46,69),(-40,66),(-33,79),
               (-30,79),(-30,116),(-24,116),(-24,121),(-16,121),(-16,126),
               (-8,126),(-8,132),(8,132),(8,126),(16,126),(16,121),(24,121),
               (24,116),(30,116),(30,79),(38,73),(44,74),(48,61),(55,64),
               (60,57),(65,61),(72,52)]
    windows = [(x,10,40,18) for x in (-58,-41,41,58)]
    front = facade(500,profile,[(0,38,29,0),*windows])
    # Smooth central clock panel above the pointed booking hall entrance.
    panel = stone(0,-2.4,2,48,3.2,116) - lancet(0,38,29,0,-9,1)
    front += panel + clock(-4,98)
    for side in [-1,1]:
        front += girder(side*27,0,117)
        front += girder(side*69,0,67 if side<0 else 54)
        front += relief(side*49,37,-MASONRY/2,52,7,2.1)
        front += relief(side*49,37,-MASONRY/2,6,7,2.1)
    parts.append(front.translate([0,-35,0]))
    for side in [-1,1]:
        outline = [(-38,59),(-25,57),(-17,60),(-9,52),(1,54),(8,45),
                   (14,46),(20,26),(27,29),(31,16),(40,13)]
        if side==1:
            outline = [(u,h-7 if u<10 else h) for u,h in outline]
        end = facade(505+side,outline,[(-13,13,32,15)])
        parts.append(end.rotate([0,0,90]).translate([side*67,0,0]))
        # Attached luggage benches and backrests, no loose furniture.
        parts.extend([stone(side*59,9,2,14,34,10),stone(side*62,9,10,5,34,13)])
        for x in (53.8,57.7):
            parts.append(stone(side*x,9,11,3.3,33,2.5,.3))
        for y in [-6,24]:
            parts.append(stone(side*59,y,11,13,3,6))
        parts.append(stone(side*56,38,2,31,5.4,10))
    return union_all(parts)


def crate(x,y,z,w):
    """Banded freight case with nailed-on diagonal slats."""
    parts = [stone(0,0,0,w,w,w)]
    for angle in range(0,360,90):
        face = [batten(-w/2,w/2,1,w-5,4,1.15,-w/2)]
        for side in [-1,1]:
            face.append(stone(side*(w/2-2.5),-w/2,0,3.5,2.8,w,.4))
        parts.append(union_all(face).rotate([0,0,angle]))
    for dx in [-.28,0,.28]:
        parts.append(stone(dx*w,0,w-1,w*.25,w-1,2,.3))
    return union_all(parts).translate([x,y,z])


def freight_shed(*, floorless=False):
    parts = [] if floorless else floor(148,160)
    # Sliding doors are caught open on their guides. A shell has taken out
    # most of the roof, leaving the rear gable with its winged wheel.
    for side in [-1,1]:
        door = timber(510+side,[(26,62),(59,62)],[29,56],
                      [(29,56,5,47),(29,56,47,5)],[4,49,56])
        door += stone(32,-4,2,4,6,26)
        door += relief(32,3.4,-7,10,11,1.55)
        if side<0:
            door = door.mirror([1,0,0])
        parts.append(thin_panel(door).translate([0,-62,0]))
        parts.append(girder(side*57,-62,67))
        # Alternating broken sawtooth roof bays and a paired light.
        crown = [(-65,63),(-34,82),(-33,64),(-11,76),(-6,55),(0,57),
                 (6,34),(11,37),(15,16),(22,20),(25,12),(33,36),(38,34),
                 (43,60),(48,53),(53,62),(66,70)]
        if side == 1:
            crown = [(u,h if u<0 or u>41 else max(10,h-18)) for u,h in crown]
        wall = timber(514+side,crown,[-60,-34,-10,12,38,60],
                      [(-60,-34,6,45),(-34,-10,45,6),(38,60,7,49)],[4,46,55])
        for x in (-48,-22):
            wall += stone(x,0,2,16,9.5,44)
            for dx in [-3.5,3.5]:
                wall -= lancet(x+dx,5.2,35,18,-9,9)
        parts.append(thin_panel(wall).rotate([0,0,90]).translate([side*56,0,0]))
    gable = timber(517,[(-60,67),(-6,105),(6,105),(60,67)],
                   [-56,-27,27,56],[(-55,-5,59,94),(5,55,94,59)],[4,56])
    gable += stone(0,0,2,48,10,90)
    # The second pair of loading doors is barred from the track side.
    rear = timber(519,[(-24,55),(24,55)],[-22,0,22],
                  [(-22,0,7,41),(0,22,41,7)],[4,26,46])
    gable += rear.rotate([0,0,180]).translate([0,3.5,0])
    for x in [-4,4]:
        gable += stone(x,5,2,2.5,8,26)
    for x in [-15,0,15]:
        gable += stone(x,4.8,2,3,3,89)

    for x in (-40,40):
        gable += stone(x,0,2,21,9,53)
        gable -= lancet(x,14,36,15,-9,9)
    gable = thin_panel(gable) + winged_wheel(-3,78)
    parts.append(gable.translate([0,62,0]))
    parts.extend([crate(-42,45,2,27),crate(-42,18,2,27),crate(-43,43,28,20),
                  crate(43,-45,2,25), barrel(48.5,46),barrel(48.5,33)])
    return union_all(parts)


def water_tower(*, floorless=False):
    parts = [] if floorless else floor(110,110)
    # Two intersecting vaulted passageways close under the tank. The four
    # substantial piers become a single shell at the crown.
    base = stone(0,0,2,72,72,79,1)
    opening = lancet(0,46,25,0,-60,60)
    base -= opening + opening.rotate([0,0,90])
    wall = facade(520,[(-36,80),(36,80)],[(0,46,25,0)]).translate([0,-34,0])
    for angle in range(0,360,90):
        parts.append(wall.rotate([0,0,angle]))
        # Flared steel saddle carries each tank face and its straps.
        side = [relief(0,72,-36,68,16,6),stone(0,-38.8,79,72,5.4,34),
                relief(0,72,-41.5,104,9,2.5)]
        if angle:
            side.append(relief(0,72,-41.5,91,6,1.5))
        for x in ((-33,-11,11,33) if angle else (-33,-25,25,33)):
            side.append(relief(x,4,-41.5,80,32,2))
            for z in [86,90,99,103]:
                side.append(boss(x,-43.5,z))
        for x in range(-28,30,7):
            side.append(boss(x,-44,111))
        parts.append(union_all(side).rotate([0,0,angle]))
    parts.extend([base, stone(0,0,79,73,73,30), winged_wheel(-41.5,97)])
    for x in [-32,32]:
        for y in [-32,32]:
            parts.append(stone(x,y,2,17,17,81,1.75))
            parts.append(stone(x,y,2,20,20,14,2))
            parts.append(stone(x,y,79,17,17,34,1.75))
    # Service ladder and twin collared feed pipes, backed down to the bed.
    parts.append(stone(-30,-40,2,13,5,110))
    for x in (-36,-24):
        parts.append(stone(x,-43,2,2.6,5,111))
    for z in range(7,106,7):
        parts.append(relief(-30,12,-42.5,z,5,2.1))
    for x,r in [(27,4.5),(36,3.3)]:
        parts.append(md.Manifold.cylinder(82,r,r,24).translate([x,-42,2]))
        for z in range(9,78,17):
            band = md.Manifold.cylinder(2.8,r,r+1.25,24)
            band += md.Manifold.cylinder(2,r+1.25,r+1.25,24).translate([0,0,2.8])
            parts.append(band.translate([x,-42,z]))
    return union_all(parts)


YARD = [
    ("69_rail_station.stl", station),
    ("70_rail_freight_shed.stl", freight_shed),
    ("71_rail_water_tower.stl", water_tower),
]


if __name__ == "__main__":
    for filename, build in YARD:
        print(export_stl(build(), filename), flush=True)
