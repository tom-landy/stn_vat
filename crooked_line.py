"""The Crooked Line: 45-degree trench bends and a sally port. Dimensions in millimetres."""
import os
import zipfile

import manifold3d as md
import numpy as np

from generate_trench_kit import (
    H_STEP, H_WALL, LEN, OUT_DIR, Y_BERM_END, Y_STEP_END, Y_WALL_OUT,
    box, chamfered_box, corbel_plate_y, diff_all, export_stl, extrude_x, extrude_y, fbm3,
    make_candle, make_corrugated_sheet, make_earth_berm, make_firestep, make_iron_cross,
    make_rivet, make_rubble_stones, make_sandbag, make_sandbag_parapet, make_timber_post,
    smoothstep, trim_to_module, union_all, weather_stone, weather_wood,
)

MID = LEN / 2
TOP = Y_WALL_OUT + 3
WALL = [[Y_STEP_END, 0], [Y_WALL_OUT, 0], [TOP, H_WALL-3.5], [TOP, H_WALL], [Y_STEP_END, H_WALL]]
# The same section make_earth_berm gives the straight walls.
BERM = [[44.5, 0], [82, 0], [82, 3.2], [74, 12.5], [63.5, 25], [54, 36.5], [50, 44.5], [44.5, 45.5]]
BAGS_Y = Y_STEP_END + 7.5


def berm_height(x, y):
    return max(0.0, (Y_BERM_END-y) / (Y_BERM_END-Y_WALL_OUT) * (H_WALL-3.5))


def collar(x, z):
    """Iron band round a post, with a 37-degree underside starting inside the timber."""
    return extrude_x([[29.5, z-3.9], [26.6, z], [26.6, z+2.8], [27.2, z+3.4], [29.5, z+3.4]], 8.8, x-4.4)


# --- Bends -----------------------------------------------------------------
# Model both arms on one straight 120 mm wall, then swing the right-hand arm
# about the wall face at mid-length and mitre the joint. The wall face stays
# 120 mm long, so a bend takes the place of any straight section.

def swing(solid, turn):
    return solid.translate([-MID, -Y_STEP_END, 0]).rotate([0, 0, turn]).translate([MID, Y_STEP_END, 0])


def bend(left, right, turn):
    a = np.radians(turn/2)
    normal = np.array([np.cos(a), np.sin(a), 0])
    offset = normal @ [MID, Y_STEP_END, 0]
    left = left.trim_by_plane([1, 0, 0], 0).trim_by_plane(-normal, -offset)
    right = right.trim_by_plane([-1, 0, 0], -LEN)
    return left + swing(right, turn).trim_by_plane(normal, offset)


def bent_profile(profile, turn):
    bar = extrude_x(profile, LEN+80, -40)
    return bend(bar, bar, turn)


def bent_berm(turn, seed):
    berm = bent_profile(BERM, turn).refine_to_length(2.2)

    def mud(pts):
        p = np.array(pts, dtype=np.float64)
        x, y, z = p.T
        a = np.radians(turn)
        far = MID - ((x-MID)*np.cos(a) + (y-Y_STEP_END)*np.sin(a))
        # Depth behind the wall, measured on whichever arm the point sits.
        depth = -(x-MID)*np.sin(a) + (y-Y_STEP_END)*np.cos(a)
        near_side = (x-MID)*np.cos(a/2) + (y-Y_STEP_END)*np.sin(a/2) < 0
        depth = np.where(near_side, y-Y_STEP_END, depth)
        end = np.where(near_side, x, far)
        mask = smoothstep(0, 9, end)*smoothstep(0.6, 4.5, z)*smoothstep(11, 15.5, depth)
        p[:, 2] += mask*(2.2*fbm3(x*.05, y*.05, z*.05, 3, seed) + .9*fbm3(x*.15, y*.15, z*.15, 3, seed+1))
        return p
    return berm.warp_batch(mud)


def picket(x, y):
    """Screw picket for craft wire. Collars are cones, widest at the bottom of a 1:1.4 flare."""
    root = berm_height(x, y) - 6
    parts = [md.Manifold.cylinder(27, 1.7, 1.4, 16)]
    for z in (13, 19, 24.5):
        parts.append(md.Manifold.cylinder(1.8, 1.3, 2.5, 16).translate([0, 0, z-1.8]))
        parts.append(md.Manifold.cylinder(1.2, 2.5, 1.5, 16).translate([0, 0, z]))
    return union_all(parts).translate([x, y, root])


def bend_wall(turn, seed):
    # Arm length along the parapet and across the berm varies with the mitre.
    slope = np.tan(np.radians(turn/2))
    crest = MID - (BAGS_Y-Y_STEP_END)*slope
    toe = MID - (68-Y_STEP_END)*slope

    def arms(make):
        """Dress the left arm and a mirrored right arm with different seeds."""
        left = union_all(make(seed))
        right = union_all(make(seed+50)).mirror([1, 0, 0]).translate([LEN, 0, 0])
        return bend(left, right, turn)

    def boards(s):
        width = (Y_STEP_END-3) / 3
        for row in range(3):
            y = 2 + row*(width+.5) + width/2
            plank = chamfered_box(LEN, width-.7, 2.2, .45).translate([MID+.5, 0, 0])
            yield weather_wood(plank, .24, seed=s+row).translate([0, y, H_STEP-2.1])

    def cladding(s):
        yield make_corrugated_sheet(0, LEN, Y_STEP_END-1.2, 12, H_WALL+.1, seed=s)
        for z in (22, 38.5):
            yield corbel_plate_y(LEN, 2.8, 3, MID+.4, Y_STEP_END-.3, z-1.4)
            for x in np.arange(13, MID-8, 7.5):
                yield make_rivet(.95, .8).translate([x, Y_STEP_END-3.1, z+.1])
        for x in (6.5, 33):
            yield make_timber_post(x, Y_STEP_END-2.4, H_STEP-2, H_WALL+2.4, 7.4, s+int(x))
            for z in (22, 38.5):
                yield collar(x, z-1.6)

    def field(s):
        yield from make_rubble_stones(8, toe-9, Y_WALL_OUT+8, Y_BERM_END-7, berm_height, 7, s)
        yield picket(14, 66)
        if toe > 50:
            yield picket(toe-20, 67)

    # Bags must finish short of the mitre, or the cut would slice through them.
    def parapet(s):
        yield from make_sandbag_parapet(1, crest-6, BAGS_Y, H_WALL, 2, s, 22, 12.4, 8)

    parts = [bent_profile(WALL, turn),
             bent_profile([[0, 0], [Y_STEP_END+2, 0], [Y_STEP_END+2, H_STEP-1.4], [0, H_STEP-1.4]], turn),
             bent_berm(turn, seed), arms(boards), arms(cladding), arms(field), arms(parapet)]

    # A heavy post and a stack of bags on the bisector cover the joint.
    a = np.radians(turn/2)
    across = np.array([-np.sin(a), np.cos(a)])
    post = across*-1.6 + [MID, Y_STEP_END]
    parts.append(make_timber_post(0, 0, H_STEP-2, H_WALL+3.4, 9, seed+90).rotate([0, 0, turn/2])
                 .translate([*post, 0]))
    bag = across*(BAGS_Y-Y_STEP_END)/np.cos(a) + [MID, Y_STEP_END]
    for length, width, z, s in [(22, 12.6, H_WALL-.8, 91), (18, 10.4, H_WALL+3.4, 92)]:
        parts.append(make_sandbag(length, width, 7.8, seed+s).rotate([0, 0, turn/2]).translate([*bag, z]))
    return union_all(parts).trim_by_plane([0, 0, 1], 0)


def build_51_inner_bend():
    """Berm on the outside of the turn, like the 90-degree corner 04."""
    return bend_wall(-45, 5100)


def build_52_outer_bend():
    """Firestep on the outside of the turn, like the 90-degree corner 15."""
    return bend_wall(45, 5200)


# --- Sally port ------------------------------------------------------------

def port_arch(width, spring, start, end, bottom=0.0):
    """Pointed arch that never leans past 42 degrees from vertical."""
    half, lean, r = width/2, np.radians(42), 20
    t = np.linspace(0, lean, 14)
    side = np.column_stack([half - r*(1-np.cos(t)), spring + r*np.sin(t)])
    apex = side[-1, 1] + side[-1, 0]/np.tan(lean)
    outline = [[-half, bottom], [half, bottom], *side.tolist(), [0, apex],
               *(side[::-1]*[-1, 1]).tolist()]
    return extrude_y(outline, end-start, start).translate([MID, 0, 0])


def build_50_sally_port():
    """Arched gate through the line. The 42 mm passage clears a 40 mm base."""
    sides = []
    sides.append(extrude_x(WALL, LEN))
    sides.append(make_earth_berm(LEN, 44.5, Y_BERM_END, H_WALL-.5, seed=5001))
    sides.extend(make_rubble_stones(6, 27, 54, 75, berm_height, 6, 5002))
    sides.extend(make_rubble_stones(93, 114, 54, 75, berm_height, 6, 5003))
    for x, s in [(0, 5004), (LEN-39, 5005)]:
        sides.append(make_firestep(39, seed=s).translate([x, 0, 0]))
    for x0, x1, s in [(0, 33, 1), (87, LEN, 2)]:
        sides.append(make_corrugated_sheet(x0, x1, Y_STEP_END-1.2, 12, H_WALL+.1, seed=5006+s))
        for z in (22, 38.5):
            sides.append(corbel_plate_y(x1-x0, 2.8, 3, (x0+x1)/2, Y_STEP_END-.3, z-1.4))
            for x in np.linspace(x0+13, x1-13, 2):
                sides.append(make_rivet(.95, .8).translate([x, Y_STEP_END-3.1, z+.1]))
    for x in (6.5, LEN-6.5):
        sides.append(make_timber_post(x, Y_STEP_END-2.4, H_STEP-2, H_WALL+2.4, 7.4, 5010+int(x)))
        sides.extend(collar(x, z-1.6) for z in (22, 38.5))
    for x0, s in [(1, 5011), (92, 5012)]:
        sides.extend(make_sandbag_parapet(x0, x0+27, BAGS_Y, H_WALL, 2, s, 21, 12.4, 8))
    # Clear the passage, then cut a half-height step up to each firestep.
    cuts = [box(42, 50, 60, MID-21, -1, -1), box(53, 60, 90, MID-26.5, 43, -1)]
    cuts += [box(12, 32, 20, x, -1, 7) for x in (MID-32, MID+20)]
    parts = [diff_all(union_all(sides), cuts)]

    # Concrete portal with a stepped order around each face of the arch.
    outline = [[30, 0], [90, 0], [90, 50], [82, 50], [60, 79], [38, 50], [30, 50]]
    portal = extrude_y(outline, 17, 33)
    for x in (32.5, 87.5):
        portal += extrude_x([[29.5, 0], [34, 0], [34, 49], [29.5, 43]], 7, x-3.5)
    portal = weather_stone(portal, .32, seed=5020)
    portal = diff_all(portal, [port_arch(42, 28, 28, 52, -1), port_arch(49, 28, 32, 34.6, -1),
                               port_arch(49, 28, 48.4, 52, -1)])
    grooves = []
    for z in (13, 23, 33, 43):
        for y in (33, 50):
            grooves.append(extrude_x([[y-.9, z], [y, z-1.1], [y+.9, z], [y, z+1.1]], 60, 30))
    parts.append(diff_all(portal, grooves))
    parts.append(make_iron_cross(MID, 41.5, 76, 24, 13, 3.4, root_ext=4))
    for x, y, h in [(33, 38, 9), (35, 44, 6), (32.8, 46.5, 4.5), (87, 39, 6.5), (85.5, 45, 10)]:
        parts.append(make_candle(h, 1.8, seed=int(h*10)).translate([x, y, 49]))

    # Retaining walls hold back the berm. The gate leaves stand open against them.
    for side in (-1, 1):
        cheek = extrude_x([[48, 0], [82, 0], [82, 6], [79, 11], [54, 43], [48, 43]], 5.5)
        cheek = weather_stone(cheek, .25, seed=5030+side)
        cheek = cheek.trim_by_plane([0, -1, 0], -82).trim_by_plane([0, 0, 1], 0)
        # y runs out from the hinge, z up. Build facing +x, then mirror for the far leaf.
        leaf = extrude_x([[50.5, 1], [71, 1], [71, 41], [50.5, 34]], 2.2, 5)
        for y in (54, 60.7, 67.4):
            leaf -= box(1, .8, 60, 6.7, y, 4)
        for z in (11, 27):
            strap = extrude_y([[7, z-1.6], [8.2, z], [8.2, z+2.6], [7, z+3]], 20.5, 50.5)
            leaf += strap
        wall = cheek + leaf
        if side > 0:
            wall = wall.mirror([1, 0, 0])
        parts.append(wall.translate([MID + side*29.3, 0, 0]))

    # One duckboard sole ties both halves together.
    parts.append(box(60, 82, 1.8, 30, 0, 0))
    rng = np.random.default_rng(5040)
    for i, y in enumerate(np.arange(4, 80, 6.4)):
        slat = chamfered_box(rng.uniform(38, 41.2), 5.2, 2, .4)
        parts.append(weather_wood(slat, .18, seed=5041+i).rotate([0, 0, rng.uniform(-1.5, 1.5)])
                     .translate([MID, y, 1.3]))
    return trim_to_module(union_all(parts), 0, LEN, 0, Y_BERM_END+1.5, 110)


CROOKED_LINE = [
    ("50_trench_sally_port.stl", build_50_sally_port),
    ("51_trench_bend_inner_45deg.stl", build_51_inner_bend),
    ("52_trench_bend_outer_45deg.stl", build_52_outer_bend),
]

if __name__ == "__main__":
    for filename, build in CROOKED_LINE:
        print(export_stl(build(), filename))
    with zipfile.ZipFile(os.path.join(OUT_DIR, "crooked_line.zip"), "w", zipfile.ZIP_DEFLATED) as bundle:
        for filename, _ in CROOKED_LINE:
            bundle.write(os.path.join(OUT_DIR, filename), filename)
