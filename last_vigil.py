"""Last Vigil Abbey. Three standalone ruins for 32 mm gaming, dimensions in mm."""
import math

import manifold3d as md
import numpy as np

from generate_trench_kit import box, chamfered_box, extrude_x, extrude_y, union_all, export_stl


def stone(x, y, z, w, d, h, bevel=0.65):
    return chamfered_box(w, d, h, bevel).translate([x, y, z])


def floor(width, depth):
    """Level flagstone tops at 3.2, including the doorway thresholds."""
    parts = [stone(0, 0, 0, width, depth, 2.65, .6)]
    nx, ny = round(width/17), round(depth/14)
    dx, dy = (width-2)/nx, (depth-2)/ny
    for j in range(ny):
        y = (j-(ny-1)/2)*dy
        for i in range(nx+j%2):
            left = max(-nx/2, i-nx/2-(j%2)/2)*dx
            right = min(nx/2, i+1-nx/2-(j%2)/2)*dx
            parts.append(stone((left+right)/2, y, 2.4, right-left-.48, dy-.48, .8, .17))
    return parts


def lancet(x, width, spring, bottom, start, end):
    """Steep two-stage vault, with at most 0.51 mm of inward travel per mm up."""
    r = width/2
    return extrude_y([(x-r, bottom), (x+r, bottom), (x+r, spring),
                      (x+.85*r, spring+.55*r), (x, spring+2.25*r),
                      (x-.85*r, spring+.55*r), (x-r, spring)], end-start, start)


def relief(x, width, y, z, height, depth):
    # Return the underside to the backing stone at a 1:2 slope.
    return extrude_x([(y+.25, z-.5), (y-depth, z+2*depth),
                      (y-depth, z+height-.45), (y-depth+.4, z+height), (y+.25, z+height)],
                     width, x-width/2)


def emblem(x, y, z):
    return [relief(x, w, y, z+offset, h, 2.4)
            for w, offset, h in [(3.8, 0, 23), (16, 5, 8), (11, 12.5, 7.5)]]


# The bearing wall is independent of the projecting ashlar and window reveals.
MASONRY = 4.8


def facade(seed, outline, openings=(), thickness=MASONRY):
    """Draw in local X/Z with the front at -Y. Clip the courses to the fracture."""
    rng = np.random.default_rng(seed)
    lo, hi = outline[0][0], outline[-1][0]
    top = max(h for _, h in outline)
    y = -thickness/2
    parts = [box(hi-lo, thickness, top, lo, y, 2)]
    courses = []
    for row, z in enumerate(np.arange(3, top, 6.4)):
        x = lo + .3
        while hi-x > 2.5:
            length = rng.uniform(10, 17) if row%2 == 0 or x>lo+1 else 6.7
            if hi-x < length+4:
                length = hi-x-.2
            courses.append((x+length/2,z+3.25,length))
            depth = rng.uniform(.52, .95)
            # Break the top corners and return the masonry around the interior.
            block = relief(x+length/2, length-.55, y, z, 6.05, depth)
            if rng.random() < .52:
                chip = rng.uniform(.8, 3.4)
                corner = x + length - .275
                block -= extrude_y([(corner-chip, z+6.2), (corner+.4,z+6.2),
                                     (corner+.4,z+5.9-chip)], 2, y-1.1)
            parts.append(block)
            parts.append(block.mirror([0,1,0]))
            x += length
    # Projecting archivolts and a second recessed reveal. Each arch reaches
    # down into the foundation, even when the window itself has a tall sill.
    cuts = []
    for x, w, spring, bottom in openings:
        parts.append(lancet(x, w+8, spring, 2, y-1.95, y+1))
        parts.append(lancet(x, w+4, spring, 2, y-3.15, y+1))
        parts.append(lancet(x, w+6, spring, 2, -y-1, -y+1.15))
        cuts.append(lancet(x, w, spring, bottom, y-5, -y+2))
        if bottom:
            parts.append(relief(x, w+11, y, bottom-9, 9, 3.95))
    shape = extrude_y([(lo, 2), (hi, 2), *reversed(outline)], thickness+10, y-5)
    # Long splinter scars with pitched tops. The recesses do not bridge.
    # Keep each pit inside one course so adjacent chips cannot leave a
    # disconnected tip above a mortar joint.
    for cx, cz, length in courses:
        if rng.random() > .29 or length < 8 or cz>85:
            continue
        x, z = cx + rng.uniform(-1.8, .6), cz
        r = rng.uniform(.65, 1.02)
        if any(abs(x-cx) < width/2+4+r and z < spring+1.125*(width+8)+4
               for cx, width, spring, _ in openings):
            continue
        cuts.append(extrude_y([(x-r,z), (x+.3*r,z-1.6*r), (x+r,z),
                               (x+.15*r,z+2.45*r)], 4.6, y-3.4))
    return (union_all(parts) ^ shape) - union_all(cuts)


def pier(x, y, h, pinnacle=False):
    """Battered foot and three weathered setbacks. Y is the wall's centre."""
    parts = [stone(x, y-5, 2, 13, 16, 16, 1.3),
             stone(x, y-4.5, 15, 10.8, 13, h*.57-14, 1.1),
             stone(x, y-4, h*.57-1, 9, 10, h*.43+1, .85),
             stone(x, y-9, 15, 4, 5, h*.57-16, .5)]
    if pinnacle:
        parts.extend([stone(x, y-4, h-1, 7.4, 8, 4),
                      md.Manifold.cylinder(14, 3.55, 1.15, 8).translate([x,y-4,h+2])])
    parts.append(stone(x, y-8.6, h*.57-2, 2.8, 2.4, h*.43-1, .45))
    return union_all(parts)


def debris(seed, x, y, radius, count):
    rng = np.random.default_rng(seed)
    rubble = []
    for _ in range(count):
        a, r = rng.uniform(0, 2*math.pi), radius*rng.random()
        size = rng.uniform(2, 5.4)
        rock = md.Manifold.cylinder(2.6+(1-r/radius)*rng.uniform(2, 8), size, size*.58, 6)
        rubble.append(rock.scale([1,.65,1]).rotate([0,0,math.degrees(a)])
                      .translate([x+r*math.cos(a), y+r*math.sin(a), 2.2]))
    return rubble


def return_wall(seed, x, y, side, outline, windows=()):
    return facade(seed, outline, windows).rotate([0,0,90*side]).translate([x,y,0])


def gatehouse(*, floorless=False):
    parts = [] if floorless else floor(158, 96)
    # A 44 mm clear entrance between two hollow guard rooms.
    parts.append(facade(44, [(-64,100),(-27,100),(-21,97),(-17,99),(-14,94),
                              (-7,104),(0,118),(8,104),(14,98),(20,99),(26,96),(64,96)],
                        [(0,44,44,0),(-46,8,50,23),(46,8,50,23)]).translate([0,-27,0]))
    for side in (-1,1):
        for x in (29, 63):
            parts.append(pier(side*x,-27,102 if x==63 else 93, True))
        for x in (36, 46, 56):
            parts.append(stone(side*x,-27,94,7,MASONRY,13))
        # A cross above the arrow loop on each guard room.
        parts.extend(emblem(side*46,-27-MASONRY/2,73))
        outer = [(0,102),(15,102),(21,91),(26,93),(32,77),(36,81),
                 (41,67),(47,66),(51,48),(56,39),(61,40),(65,27)]
        if side==-1:
            outer = [(65-u,h) for u,h in reversed(outer)]
        parts.append(return_wall(440+side,side*63,-27 if side==1 else 38,side,
                                 outer,[(19 if side==1 else 46,10,48,21)]))
        parts.append(return_wall(450+side,side*29,-27 if side==1 else 19,side,
                                 [(0,90),(12,84),(17,59),(24,61),(30,42),(35,48),(46,23)]
                                 if side==1 else [(0,21),(11,43),(19,45),(25,60),(32,52),(46,92)]))
        parts.extend(debris(100+side,side*54,29,12,34))
        parts.extend(debris(200+side,side*70,-12,4,13))
        parts.extend(debris(300+side,side*32,23,8,25))
    return union_all(parts)


def chapel(*, floorless=False):
    parts = [] if floorless else floor(124, 146)
    # Broken western gable and triplet of lancets.
    front = [(-47,79),(-40,83),(-33,82),(-29,90),(-24,89),(-9,112),(-3,122),
             (4,122),(11,110),(16,111),(21,96),(26,93),(31,84),(36,85),(46,69)]
    parts.append(facade(45, front, [(-23,12,59,23),(0,16,73,23),(23,12,59,23)])
                 .translate([0,-52,0]))
    for x in (-42,-12,12,42):
        parts.append(pier(x,-52,83 if abs(x)>15 else 69,abs(x)>15))
    parts.extend(emblem(0,-52-MASONRY/2,96))
    for side in (-1,1):
        profile = [(0,76),(14,77),(21,72),(31,75),(38,60),(43,61),(49,38),
                   (56,40),(60,27),(65,30),(69,15),(81,9),(92,12),(96,21),(101,23),(111,42)]
        if side==1:
            profile = [(u,h if u<38 else max(8,h-12)) for u,h in profile]
        else:
            profile = [(111-u,h) for u,h in reversed(profile)]
        parts.append(return_wall(457+side,side*43,-52 if side==1 else 59,side,profile,
                                 [(20 if side==1 else 91,14,45,21)]))
        for y,h in [(-15,52),(54,30)]:
            parts.append(pier(0,0,h).rotate([0,0,90*side]).translate([side*43,y,0]))
        parts.extend(debris(500+side,side*43,27,11,29))
    # Two rows of surviving choir stalls flank a 38 mm central aisle.
    for side in (-1, 1):
        for y in [-7, 15]:
            x = side*(34 if floorless else 28)
            parts.extend([stone(x,y,2,17,9,9),stone(x,y+3,9,17,2.6,11),
                          stone(x+side*7,y,9,2.6,7,6)])
        parts.extend(debris(540+side,side*39,41,12,29))
    # The altar and short votive lights face the surviving nave.
    parts.extend([stone(0,-39 if floorless else -35,2,54,24,4),stone(0,-35,5,43,14,13,1),
                  stone(0,-35,17,40,12,3)])
    for x,h in [(-17,7),(-12,4),(12,6),(17,9)]:
        parts.append(md.Manifold.cylinder(h,1.65,1.45,16).translate([x,-35,19]))
    return union_all(parts)


def infirmary(*, floorless=False):
    parts = [] if floorless else floor(166, 104)
    arcade = [(-70,78),(-58,78),(-54,75),(-42,77),(-34,73),(-31,76),
              (-22,78),(-16,73),(-11,74),(0,77),(8,75),(15,70),(19,72),
              (23,76),(45,76),(51,67),(58,74),(63,56),(70,53)]
    arcade = [(x,h+8) for x,h in arcade]
    parts.append(facade(46,arcade,[(-46,36,34,0),(0,36,34,0),(46,36,34,0)])
                 .translate([0,-32,0]))
    for x in (-69,-23,23,69):
        parts.append(pier(x,-32,65 if x<60 else 46))
    # Surviving end ward with a tapering chimney and a broken back wall.
    parts.append(return_wall(464,-69,36,-1,[(0,49),(8,56),(23,55),(29,64),
                              (37,62),(44,79),(54,76),(68,78)],[(45,11,47,19)]))
    parts.append(facade(465,[(-70,50),(-49,43),(-42,41),(-37,27),(-24,29),(-18,17),
                              (-9,21),(-3,12),(35,10),(40,21),(53,32),(61,30),(70,46)])
                 .rotate([0,0,180]).translate([0,34,0]))
    parts.append(return_wall(466,69,-32,1,[(0,54),(9,45),(15,32),(24,33),
                               (31,21),(40,12),(49,19),(55,31),(60,29),(66,50)]))
    parts.extend([stone(-64,16,2,24,24,53,1.5), stone(-64,16,52,19,19,24,1.35),
                  stone(-64,16,74,15,15,27,1),stone(-64,16,100,13,13,6)])
    parts.extend(emblem(-64,4,24))
    for x in [-23,23]:
        parts.extend(emblem(x,-32-MASONRY/2,57))
    # Two empty recovery cots along the back wall. Solid plinths support
    # the rolled blankets, headboards and pillows all the way to the floor.
    y = 25.5 if floorless else 17
    for x in (-35, 29):
        parts.extend([stone(x,y,2,31,15,8),stone(x,y,9,28,14,4),
                      stone(x-10,y,12,6,11,3),stone(x-14,y,9,2.5,15,9),
                      stone(x+13,y,9,2.5,15,6)])
        for dx in [4,7,10]:
            parts.append(stone(x+dx,y,12,2.6,13,2.6))
    parts.extend(debris(468,57,26,13,28))
    parts.extend(debris(469,-49,28,10,22))
    return union_all(parts) - box(8,8,12,-64,16,97,center_xy=True)


ABBEY = [
    ("44_abbey_gatehouse.stl", gatehouse),
    ("45_abbey_chapel.stl", chapel),
    ("46_abbey_infirmary.stl", infirmary),
]

if __name__ == "__main__":
    for filename, build in ABBEY:
        print(export_stl(build(), filename), flush=True)
