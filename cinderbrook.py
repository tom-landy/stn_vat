"""Cinderbrook Farm. Three ruined farmyard buildings at 32 mm scale."""
import math

import manifold3d as md
import numpy as np

from generate_trench_kit import box, export_stl, extrude_y, union_all, make_sandbag
from last_vigil import debris, facade, floor, lancet, relief, stone


def thin_panel(panel):
    """Reduce a local 6 mm timber core to 3.6 mm before placing the wall.

    Transform only the depth of the finished panel, including its battens,
    so the boards still meet the frame and the door and window sizes stay put.
    """
    return panel.scale([1, .6, 1])


def batten(x1, x2, z1, z2, width=6, projection=2.2, y=-3):
    """Shear a bevel-backed strip along a timber wall, including diagonal braces."""
    slope = (z2-z1)/(x2-x1)
    strip = relief((x1+x2)/2, x2-x1, y, z1, width, projection)
    return strip.transform([[1,0,0,0], [0,1,0,0], [slope,0,1,-slope*x1]])


def timber(seed, outline, studs, braces=(), rails=(), planks=True):
    """Continuous wall core with scored vertical boards and heavy framing."""
    lo, hi = outline[0][0], outline[-1][0]
    h = max(v for _,v in outline)
    clip = extrude_y([(lo,2),(hi,2), *reversed(outline)], 18, -9)
    parts = [box(hi-lo,6,h,lo,-3,2)]
    if planks:
        rng = np.random.default_rng(seed)
        n = round((hi-lo)/6)
        pitch = (hi-lo)/n
        for i in range(n):
            x = lo + (i+.5)*pitch
            d = rng.uniform(.55,.95)
            parts.append(stone(x,0,2,pitch-.62,6+2*d,h,.26))
            if i%3 != 1:
                parts.append(stone(x-1.25,-3-d,2,.87,.7,h,.15))
    for x in studs:
        parts.append(stone(x,0,2,5.4,11,h,.65))
    for z in rails:
        parts.append(batten(lo,hi,z,z,7,2.8))
        parts.append(batten(lo,hi,z,z,6,2.1).mirror([0,1,0]))
    for x1,x2,z1,z2 in braces:
        brace = batten(x1,x2,z1,z2,8,2.55)
        parts.extend([brace, brace.mirror([0,1,0])])
    return union_all(parts) ^ clip


def barrel(x, y):
    def lathe(z,h,r1,r2):
        return md.Manifold.cylinder(h,r1,r2,24).translate([x,y,z])
    parts = [lathe(2,10,7.1,8.3), lathe(12,10,8.3,7.1)]
    for z,r in [(4,7.3),(10,8),(17,7.7)]:
        parts += [lathe(z,1.7,r,r+.8),lathe(z+1.7,1.3,r+.8,r+.8)]
    return union_all(parts) - lathe(20.9,3,5.9,5.9)


def farmhouse(*, floorless=False):
    parts = [] if floorless else floor(148,112)
    # Stone farmhouse with a half-timbered gable and paired shuttered windows.
    front = timber(47,[(-59,56),(-4,101),(4,101),(59,56)],
                   [-56,-21,0,21,56],
                   [(-58,-3,49,94),(3,58,94,49),(-38,-21,52,69),(21,38,69,52)],
                   [46,69],planks=False)
    skirt = facade(470,[(-59,47),(59,47)],thickness=6)
    parts_front = [front,skirt, lancet(0,42,32,2,-6.3,6.3)]
    holes = [lancet(0,36,32,0,-10,10)]
    for side in (-1,1):
        cx = side*38
        parts_front.append(stone(cx,0,2,17,9.1,44))
        for x in [cx-4.2,cx+4.2]:
            holes.append(lancet(x,6.4,34,16,-10,10))
        parts_front.append(relief(cx,21,-3,8,8,3.2))
        for dx in [-12,12]:
            for offset in [-2,0,2]:
                parts_front.append(relief(cx+dx+offset,1.65,-3,11,31,1.75))
            for z in [16,33]:
                parts_front.append(relief(cx+dx,6.3,-3,z,7.4,3))
        holes.append(lancet(side*10,6,81,74,-10,10))
    parts.append(thin_panel(union_all(parts_front)-union_all(holes)).translate([0,-38,0]))
    for side in [-1,1]:
        profile = [(0,56),(15,54),(25,48),(34,51),(39,36),(46,39),(48,22),
                   (57,18),(63,20),(72,11),(81,15)]
        wall = facade(471+side,profile,[(20,10,29,14)])
        parts.append(wall.rotate([0,0,90]).translate([side*55,-38,0]))
        parts.extend(debris(474+side,side*53,31,10,22))
    # Broken kitchen wall with a masonry hearth and open chimney pot.
    hearth = union_all([stone(0,0,2,30,23,34,1.2), stone(0,0,34,25,20,15,1),
                        stone(0,0,47,19,16,12,1), stone(0,0,57,15,14,49,1),
                        stone(0,0,104,13,12,6)])
    hearth -= lancet(0,17,12,3.2,-14,3)
    hearth -= box(8,7,14,0,0,100,center_xy=True)
    parts.append(hearth.rotate([0,0,90]).translate([-54,4,0]))
    for row in range(8):
        z = 59 + row*5.6
        for angle in [0,90,180,270]:
            edge = -7 if angle%180 else -7.5
            for dx in [-3.1,3.1]:
                brick = relief(dx,5.6,edge,z,5,.82)
                parts.append(brick.rotate([0,0,angle]).translate([-54,4,0]))
    # Bench, plank table and two casks beside the breached return.
    table = 45.5 if floorless else 35
    parts.append(stone(table,4,2,18,32,13))
    for x in (table-6,table,table+6):
        parts.append(stone(x,4,14,5.5,31,2.5,.4))
    parts.append(stone(35.5 if floorless else 21,4,2,6,29,8))
    casks = [(-32,-30.5),(-32,-17.5)] if floorless else [(-32,-21),(-34,-4)]
    parts.extend(barrel(x,y) for x,y in casks)
    return union_all(parts)


def bale(x,y,z):
    # Rounded straw bundles with a pair of raised binding cords.
    parts = [stone(x,y,z,29,17,15,2)]
    for i in range(3):
        for side in (-1,1):
            ridge = relief(x,25,y-8.5,z+.65+i*4.2,3.8,.82)
            parts.append(ridge if side==-1 else ridge.mirror([0,1,0]).translate([0,2*y,0]))
    for dx in [-8,8]:
        parts.append(stone(x+dx,y,z,1.65,19,15.8,.4))
    return union_all(parts)


def barn(*, floorless=False):
    parts = [] if floorless else floor(144,148)
    # A torn-open wagon entrance faces the surviving hayloft gable.
    gable = timber(481,[(-59,59),(-4,107),(4,107),(59,59)],
                   [-56,-26,-10,10,26,56],
                   [(-57,-2,51,99),(2,57,99,51),(-55,-27,9,48),(27,55,48,9),
                    (-55,-27,48,9),(27,55,9,48)], [5,49,61])
    gable += stone(0,0,2,18,9.1,94)
    gable -= lancet(0,14,77,60,-8,8)
    parts.append(thin_panel(gable).rotate([0,0,180]).translate([0,56,0]))
    for side in [-1,1]:
        door = timber(482+side,[(24,64),(27,70),(31,61),(36,72),(41,66),(45,72),(59,59)],
                      [27,56],[(27,56,10,43)],[6,46,56])
        if side < 0:
            door = door.mirror([1,0,0])
        parts.append(thin_panel(door).translate([0,-56,0]))
        wall = timber(484+side,[(-59,59),(-35,59),(-29,47),(-23,54),(-19,24),
                                (-14,30),(-9,15),(4,12),(8,28),(11,21),(18,44),
                                (22,33),(26,54),(31,49),(36,59),(59,59)],
                      [-56,-30,-8,19,35,56],[(-54,-30,9,45),(34,56,44,10)],[6,44])
        parts.append(thin_panel(wall).rotate([0,0,90*side]).translate([56*side,0,0]))
        parts.extend(debris(486+side,side*55,0,10,24))
        for y in [-56,56]:
            parts.append(stone(56*side,y,2,12,12,14))
    stack = 41.5 if floorless else 35
    for y in (18,38):
        parts.append(bale(-stack,y,2))
    parts.append(bale(-stack,28,2))
    parts.append(bale(-stack,28,14))
    parts.append(bale(stack,-35,2))
    casks = [(46,48.5),(32,48.5)] if floorless else [(40,39),(27,27)]
    parts.extend(barrel(x,y) for x,y in casks)
    return union_all(parts)


def silo():
    """Ribbed steel grain bin with a standing-seam cap and a breather."""
    def drum(z,h,r,top):
        return md.Manifold.cylinder(h,r,top,80).translate([0,0,z])
    parts = [drum(2,7,31,30), drum(8,80,27,27)]
    for angle in range(0,360,12):
        parts.append(stone(26.9,0,8,1.5,1.6,80,.3).rotate([0,0,angle]))
    for z in [11,27,43,59,75,84]:
        parts += [drum(z,2.8,27,28.25),drum(z+2.8,1.4,28.25,28.25)]
    parts.append(drum(88,18,28,5))
    for angle in range(0,360,24):
        seam = extrude_y([(4,87.8),(27.9,87.8),(27.9,89),(4,107.7)],1.1,-.55)
        parts.append(seam.rotate([0,0,angle]))
    parts.extend([drum(105,6,5.2,5.2), drum(110,2,5.2,6),drum(112,4,6,1.3)])
    # Flush access hatch and a fixed ladder backed by the wall.
    hatch = [lancet(0,18,21,3,-29,-24),lancet(0,14,20,3,-30.4,-26)]
    for z in [10,21]:
        hatch.append(relief(0,13,-30.4,z,5,1.3))
    parts.append(union_all(hatch).rotate([0,0,-30]))
    ladder = [box(13,4,80,0,-26,5,center_xy=True)]
    for x in [-6,6]:
        ladder.append(stone(x,-28,2,2.5,4,85))
    for z in range(10,81,7):
        ladder.append(relief(0,12,-28,z,4.6,1.6))
    parts.append(union_all(ladder).rotate([0,0,25]))
    return union_all(parts)


def feed_store(*, floorless=False):
    parts = [] if floorless else floor(164,104)
    parts.append(silo().translate([-41 if floorless else -44,0,0]))
    back = timber(491,[(-14,57),(21,57),(24,47),(29,52),(38,38),(44,42),
                       (53,36),(61,51),(69,47)],[-11,16,43,65],
                  [(-10,16,9,45),(16,43,45,11),(44,65,10,36)], [5,42])
    parts.append(thin_panel(back).translate([0,35,0]))
    for side,x in [(-1,-11),(1,66)]:
        end = timber(492+side,[(-36,35),(-21,38),(-14,29),(-8,39),(-4,32),(5,47),(36,55)],
                     [-33,1,33],[(-33,1,7,30),(1,34,29,7)], [6,28])
        parts.append(thin_panel(end).rotate([0,0,90]).translate([x,0,0]))
        parts.append(stone(x,-33,2,12,12,12))
    parts.append(thin_panel(timber(495,[(43,24),(47,29),(52,25),(59,31),(68,31)],
                        [46,65],[(46,65,5,20)],[5,20])).translate([0,-33,0]))
    x = 57 if floorless else 48
    for i,y in enumerate([19,5,-9,-22]):
        parts.append(make_sandbag(24,13,10,496+i).translate([x,y,2]))
    y = 27.5 if floorless else 18
    parts.extend([barrel(4,y),barrel(25,y)])
    parts.extend(debris(499,65,20,8,18))
    return union_all(parts)


FARM = [
    ("47_farm_farmhouse.stl", farmhouse),
    ("48_farm_threshing_barn.stl", barn),
    ("49_farm_silo_feed_store.stl", feed_store),
]

if __name__ == "__main__":
    for filename, build in FARM:
        print(export_stl(build(), filename))
