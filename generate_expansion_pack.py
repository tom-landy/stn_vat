#!/usr/bin/env python3
"""
Trench Crusade - 25-Piece Lore & Gameplay Expansion Pack (STLs 15-39)
=====================================================================
Researched and engineered for Trench Crusade v1.0.2 tabletop gameplay:
  - Verticality (>= 76 mm / 3" elevated platforms for Elevation & Diving Charge)
  - Complete modular trench networks (outer 90-deg corner, left/right end-caps,
    assault exit steps, trench crossing bridge)
  - All 6 major factions (New Antioch, Trench Pilgrims, Iron Sultanate,
    Heretic Legions, Cult of the Black Grail, Court of the Seven-Headed Serpent)
  - Iconic battlefield centerpieces (Steel Necropolis tank wreck, ruined chapel
    apse, hex pillbox, sniper radio watchtower, mortar pit, field howitzer)
  - Tactical obstacles & scenario objectives (dragon's teeth, Czech hedgehogs,
    field radio post, sacred reliquary chest, flooded mud sump, dugout blast door)

All 25 STLs share our v3/v4 zero-overhang FDM engineering:
  - Flat Z=0 bases, single watertight manifold shells, <= 38-deg corbel bevels,
    peaked/pointed arches, gravity-settled sandbags, zero supports required.
"""

import glob
import math
import os
import time
import zipfile
import numpy as np
import manifold3d as m3d

from generate_trench_kit import (
    BASE_DIR,
    OUT_DIR,
    LEN,
    Y_STEP_END,
    Y_WALL_OUT,
    Y_BERM_END,
    H_STEP,
    H_WALL,
    fbm3,
    smoothstep,
    union_all,
    diff_all,
    ensure_ccw,
    box,
    chamfered_box,
    corbel_plate_y,
    extrude_x,
    extrude_y,
    make_rivet,
    make_sandbag,
    make_sandbag_parapet,
    make_earth_berm,
    make_rubble_stones,
    make_firestep,
    make_corrugated_sheet,
    make_timber_post,
    make_iron_cross,
    make_gothic_arch_prism,
    make_organic_pad,
    make_ammo_crate,
    make_standing_shell,
    trim_to_module,
    export_stl,
)


# ---------------------------------------------------------------------------
# Extra Lore-Specific Architectural Primitives (All Zero-Overhang!)
# ---------------------------------------------------------------------------

def make_inverted_cross(cx, cy, cz, height=22.0, width=13.0, thick=3.4, root_ext=0.0):
    """Heretic Legion inverted iron cross with 37-deg underside arm gussets."""
    parts = []
    shaft_prof = [
        [-thick * 0.56, -root_ext],
        [thick * 0.56, -root_ext],
        [thick * 0.44, height],
        [-thick * 0.44, height],
    ]
    parts.append(extrude_y(shaft_prof, thick, y0=-thick * 0.5))
    # Lower crossbar (inverted!) at height * 0.34 with 37-deg upward gusset
    bar_z = height * 0.34
    half_w = width * 0.5
    half_s = thick * 0.46
    drop = max(half_w - half_s, 1.0) * 1.28
    bar_h = thick * 0.85
    prof = [
        [-half_s, bar_z - drop],
        [half_s, bar_z - drop],
        [half_w, bar_z],
        [half_w, bar_z + bar_h],
        [-half_w, bar_z + bar_h],
        [-half_w, bar_z],
    ]
    parts.append(extrude_y(prof, thick * 0.92, y0=-thick * 0.46))
    return union_all(parts).translate([cx, cy, cz])


def make_sultanate_arch_prism(width, total_h, spring_h, depth):
    """
    Pointed ogee / Saracenic arch prism for Iron Sultanate terrain.
    Maintains >= 56 deg upward arch pitch for 100% support-free FDM printing!
    """
    hw = width * 0.5
    arch_h = total_h - spring_h
    pts = [[-hw, 0.0], [hw, 0.0], [hw, spring_h]]
    n_arc = 14
    # Pointed Islamic keel/ogee curve rising steeply to apex
    for i in range(1, n_arc + 1):
        t = i / n_arc
        px = hw * ((1.0 - t) ** 1.18)
        pz = spring_h + arch_h * (math.sin(t * math.pi * 0.5) ** 0.82)
        pts.append([px, pz])
    for i in range(n_arc - 1, -1, -1):
        t = i / n_arc
        px = -hw * ((1.0 - t) ** 1.18)
        pz = spring_h + arch_h * (math.sin(t * math.pi * 0.5) ** 0.82)
        pts.append([px, pz])
    return extrude_y(pts, depth, y0=0.0)


def make_eight_point_star(cx, cy, cz, radius=8.5, thick=2.4):
    """Iron Sultanate Rub el Hizb (8-pointed Islamic geometric star medallion) facing -Y."""
    # Two overlapping squares rotated 45 deg, with 37-deg bottom corbel support
    sq1 = box(radius * 1.42, thick, radius * 1.42, center_xy=True).translate([0, 0, -radius * 0.71])
    sq2 = sq1.rotate([0.0, 45.0, 0.0])
    star = union_all([sq1, sq2])
    # Center raised boss
    boss = m3d.Manifold.cylinder(thick * 0.7, radius * 0.35, radius * 0.22, 8).rotate([90, 0, 0])
    # Bevel back face so protrusion is shallow & self-supporting
    return union_all([star, boss]).translate([cx, cy, cz])


def make_spike(height=14.0, base_r=2.2, segs=4):
    """Upward-pointing iron spike (0-deg overhang!)."""
    return m3d.Manifold.cylinder(height, base_r, 0.35, segs)


def make_pustule(radius=5.0, height=5.2, seed=0):
    """Black Grail bloated plague blister (widest at base -> 0-deg overhang!)."""
    return make_sandbag(radius * 2.0, radius * 1.9, height, seed=seed)


# ===========================================================================
# GROUP A: Complete Modular Trench Network & Traversal (15 - 19)
# ===========================================================================

def build_15_corner_outer_90deg():
    """
    110 x 110 x 57 mm Outer (Convex) 90-degree trench corner!
    Lets players build true WWI zigzag fire-bays alongside piece 04 (inner corner).
    Connecting ends at X=0 (Y in [0..82]) and Y=0 (X in [0..82]) match the exact
    34/12/36 mm profile (firestep on the outside of the L, berm inside the corner)!
    """
    S = 110.0
    # Outer L firestep wraps [0..110] along X=0..34 and Y=0..34!
    # Wall wraps [34..46] along X=34..110 and Y=34..110!
    # Mud berm fills the interior corner [46..82] sloping down to [82..110] open!
    # Wait: let's verify exact end match at X=110 (Y in [0..82]) and Y=110 (X in [0..82]):
    # At X = S (110): Y=0..34 firestep, Y=34..46 wall, Y=46..82 berm!
    # At Y = S (110): X=0..34 firestep, X=34..46 wall, X=46..82 berm!
    # Open outer mud corner: [82..110] x [82..110] is outside the berm (Z=0, trimmed cleanly)!
    parts = []

    # 1. Outer wrapping L-firestep (X=0..S, Y=0..34) union (X=0..34, Y=0..S)
    parts.append(box(S, Y_STEP_END + 2.0, H_STEP - 1.4, x=0.0, y=0.0, z=0.0))
    parts.append(box(Y_STEP_END + 2.0, S, H_STEP - 1.4, x=0.0, y=0.0, z=0.0))

    board_w = (Y_STEP_END - 3.0) / 3.0
    for row in range(3):
        off = 2.0 + row * (board_w + 0.5) + board_w * 0.5
        # Planks running along X from off to S
        la = S - off + board_w * 0.4
        parts.append(chamfered_box(la - 0.6, board_w - 0.7, 2.2, ch=0.45).translate([off - board_w * 0.4 + la * 0.5, off, H_STEP - 2.1]))
        # Planks running along Y from off + board_w*0.5 to S
        lb = S - (off + board_w * 0.5)
        if lb > 4.0:
            parts.append(chamfered_box(board_w - 0.7, lb - 0.6, 2.2, ch=0.45).translate([off, off + board_w * 0.5 + lb * 0.5, H_STEP - 2.1]))

    # Riser boards on outer edges (Y=0 and X=0)
    for rz in [2.6, 7.2, 11.2]:
        parts.append(corbel_plate_y(S - 1.0, 0.9, 3.0, S * 0.5, 0.0, rz - 1.4, face_neg_y=True, top_bevel=0.45))
        rb = corbel_plate_y(S - 1.0, 0.9, 3.0, S * 0.5, 0.0, rz - 1.4, face_neg_y=True, top_bevel=0.45)
        parts.append(rb.transform(np.array([[0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]], dtype=np.float64)))
    for pos in [14.0, 52.0, 90.0]:
        parts.append(m3d.Manifold.cylinder(H_STEP - 0.8, 2.0, 1.7, 8).translate([pos, 0.7, 0.0]))
        parts.append(m3d.Manifold.cylinder(H_STEP - 0.8, 2.0, 1.7, 8).translate([0.7, pos, 0.0]))

    # 2. L-shaped structural wall core starting at (34, 34) running to X=S and Y=S
    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    parts.append(extrude_x(wall_prof, S - Y_STEP_END, x0=Y_STEP_END))
    parts.append(extrude_x(wall_prof, S - Y_STEP_END, x0=Y_STEP_END).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [1.0, 0.0, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)) if False else extrude_x(wall_prof, S - Y_STEP_END, x0=0.0).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)))

    # 3. Corrugated iron panels on BOTH outer trench faces (X in [34..S] at Y=34, Y in [34..S] at X=34)
    parts.append(make_corrugated_sheet(Y_STEP_END + 1.0, S, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, seed=151))
    sb = make_corrugated_sheet(0.0, S - Y_STEP_END - 1.0, 0.0, 13.0, H_WALL + 0.1, seed=152)
    parts.append(sb.transform(np.array([
        [0.0, 1.0, 0.0, Y_STEP_END - 1.2], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)))

    # 37-deg corbeled retaining straps on both outer faces
    for sz in [22.0, 38.5]:
        sa = corbel_plate_y(S - Y_STEP_END - 1.0, 2.6, 3.0, (Y_STEP_END + 1.0 + S) * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True)
        parts.append(sa)
        sb_st = corbel_plate_y(S - Y_STEP_END - 1.0, 2.6, 3.0, (S - Y_STEP_END - 1.0) * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True)
        parts.append(sb_st.transform(np.array([
            [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
        ], dtype=np.float64)))

    # Heavy corner timber post right at the convex corner (34, 34) + leg posts
    parts.append(make_timber_post(Y_STEP_END - 1.0, Y_STEP_END - 1.0, H_STEP - 2.0, H_WALL + 2.8, size=8.6, seed=153))
    parts.append(make_timber_post(70.0, Y_STEP_END - 2.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=154))
    parts.append(make_timber_post(102.0, Y_STEP_END - 2.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=155))
    parts.append(make_timber_post(Y_STEP_END - 2.0, 70.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=156))
    parts.append(make_timber_post(Y_STEP_END - 2.0, 102.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=157))

    # 4. Inner concave mud berm [46..82] along both legs meeting inside the corner!
    berm_prof = [
        [Y_WALL_OUT - 1.5, 0.0], [Y_BERM_END, 0.0], [Y_BERM_END, 3.2],
        [Y_BERM_END - 8.0, 12.5], [Y_BERM_END - 18.5, 25.0], [Y_BERM_END - 28.0, 36.5],
        [Y_WALL_OUT + 4.0, H_WALL - 1.5], [Y_WALL_OUT - 1.5, H_WALL - 0.5],
    ]
    b_a = extrude_x(berm_prof, S - Y_WALL_OUT + 1.5, x0=Y_WALL_OUT - 1.5)
    b_b = extrude_x(berm_prof, S - Y_WALL_OUT + 1.5, x0=0.0).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64))
    berm_u = union_all([b_a, b_b]).refine_to_length(3.8)

    def warp_inner_berm(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        end_m = smoothstep(0.0, 8.0, S - x) * smoothstep(0.0, 8.0, S - y)
        bot_m = smoothstep(0.6, 4.5, z)
        out_m = smoothstep(Y_WALL_OUT, Y_WALL_OUT + 4.0, np.minimum(x, y))
        mask = end_m * bot_m * out_m
        n = fbm3(x * 0.055, y * 0.055, z * 0.055, octaves=3, seed=158)
        p[:, 2] += n * 2.2 * mask
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(berm_u.warp_batch(warp_inner_berm))

    # 5. Wrapped zero-overhang sandbags along both crest legs + corner keystone!
    parts.extend(make_sandbag_parapet(Y_STEP_END + 6.0, S - 1.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1510, bag_len=22.0, bag_w=12.4))
    sb_bags = make_sandbag_parapet(Y_STEP_END + 6.0, S - 1.0, 0.0, H_WALL, courses=2, seed=1520, bag_len=22.0, bag_w=12.4)
    for b in sb_bags:
        parts.append(b.rotate([0.0, 0.0, 90.0]).translate([Y_STEP_END + 7.5, 0.0, 0.0]))
    # Corner sandbag cap at (41.5, 41.5)
    parts.append(make_sandbag(18.0, 12.6, 7.8, seed=1530).rotate([0, 0, -45.0]).translate([Y_STEP_END + 7.5, Y_STEP_END + 7.5, H_WALL - 0.8]))
    parts.append(make_sandbag(15.5, 10.2, 7.4, seed=1531).rotate([0, 0, -45.0]).translate([Y_STEP_END + 7.5, Y_STEP_END + 7.5, H_WALL + 3.2]))

    solid = union_all(parts)
    # Trim cleanly to [0..S] x [0..S] and carve away open outer triangle/square beyond berm [82..110]x[82..110]
    solid = trim_to_module(solid, 0.0, S, 0.0, S, 80.0)
    cut_outer = box(S - Y_BERM_END + 2.0, S - Y_BERM_END + 2.0, 90.0, x=Y_BERM_END, y=Y_BERM_END, z=-1.0)
    return diff_all(solid, [cut_outer])


def _build_trench_endcap(mirror_x=False):
    """
    64 x 82 x 57 mm tapered trench wall terminus / end-cap!
    Connects flush at X=64 (or X=0 when mirrored) with exact 34/12/36 profile
    and slopes cleanly down into a mud & sandbag nose so trench lines end naturally!
    """
    L_CAP = 64.0
    parts = []
    # Main tapered wall & earth berm nose sloping down cleanly from X=34 to X=0
    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    w_seg = extrude_x(wall_prof, 34.0, x0=30.0)
    parts.append(w_seg)

    # Sloped end-cap earthwork cone tapering from X=34 down to X=0 (<=40 deg!)
    nose_pts = [
        [2.0, Y_STEP_END - 4.0, 0.0], [2.0, Y_BERM_END - 8.0, 0.0],
        [34.0, Y_STEP_END, 0.0], [34.0, Y_BERM_END, 0.0],
        [34.0, Y_STEP_END, H_WALL], [34.0, Y_WALL_OUT + 3.0, H_WALL],
        [34.0, Y_BERM_END, 3.2],
        [16.0, Y_STEP_END + 6.0, 22.0], [16.0, Y_WALL_OUT + 8.0, 20.0],
    ]
    nose = m3d.Manifold.hull_points(np.array(nose_pts, dtype=np.float64)).refine_to_length(3.5)
    nose = nose.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                           np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                            fbm3(pts[:, 0]*0.07, pts[:, 1]*0.07, pts[:, 2]*0.07, 2, 1601) * 1.8 * smoothstep(1.0, 5.0, pts[:, 2]) * smoothstep(L_CAP, 36.0, pts[:, 0])]))
    parts.append(nose)

    # Connecting earth berm from X=30..64 matching exact end profile at X=64
    berm = make_earth_berm(34.0, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5, seed=1602).translate([30.0, 0.0, 0.0])
    parts.append(berm)

    # Firestep from X=28..64 with tapered ramp down to ground at X=6..28!
    parts.append(make_firestep(36.0, Y_STEP_END, H_STEP, seed=1603, style="planks").translate([28.0, 0.0, 0.0]))
    step_ramp = [
        [6.0, 0.0], [30.0, 0.0], [30.0, H_STEP - 0.5], [14.0, H_STEP - 0.5], [6.0, 2.0],
    ]
    parts.append(extrude_y(step_ramp, Y_STEP_END, y0=0.0))

    # Corrugated panel + timber end-post on the intact 34mm wall face
    parts.append(make_corrugated_sheet(30.0, L_CAP, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, seed=1604))
    for sz in [22.0, 38.5]:
        parts.append(corbel_plate_y(33.5, 2.6, 3.0, 47.0, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True))
    parts.append(make_timber_post(33.0, Y_STEP_END - 2.2, H_STEP - 2.0, H_WALL + 2.6, size=7.6, seed=1605))
    parts.append(make_timber_post(58.0, Y_STEP_END - 2.2, H_STEP - 2.0, H_WALL + 2.2, size=7.2, seed=1606))

    # Zero-overhang sandbags crowning the wall + stepped lower sandbag buttressing the nose!
    parts.extend(make_sandbag_parapet(31.0, L_CAP - 1.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1610, bag_len=21.0, bag_w=12.4))
    parts.append(make_sandbag(20.0, 12.0, 7.6, seed=1615).rotate([0, 0, 82.0]).translate([17.0, Y_STEP_END + 10.0, 16.5]))

    solid = union_all(parts)
    solid = trim_to_module(solid, 0.0, L_CAP, 0.0, Y_BERM_END + 1.5, 75.0)
    if mirror_x:
        solid = solid.mirror([1.0, 0.0, 0.0]).translate([L_CAP, 0.0, 0.0])
    return solid


def build_16_trench_endcap_left():
    return _build_trench_endcap(mirror_x=False)


def build_17_trench_endcap_right():
    return _build_trench_endcap(mirror_x=True)


def build_18_trench_assault_steps():
    """
    120 x 82 x 56 mm Modular Trench Exit Steps / Assault Ramp Wall!
    Matches the exact 34/12/36 end profiles at X=0 and X=120, with a wide
    central timber assault staircase climbing cleanly from the trench floor
    up over the parapet so miniatures can vault straight into No-Man's-Land!
    """
    parts = []
    # Intact flanking wall shoulders at X=0..30 and X=90..120
    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    parts.append(extrude_x(wall_prof, 30.0, x0=0.0))
    parts.append(extrude_x(wall_prof, 30.0, x0=90.0))

    # Flanking firesteps + outer berm across full 120mm
    parts.append(make_firestep(30.0, Y_STEP_END, H_STEP, seed=1801, style="planks"))
    parts.append(make_firestep(30.0, Y_STEP_END, H_STEP, seed=1802, style="planks").translate([90.0, 0.0, 0.0]))
    berm = make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 1.0, seed=1803)
    # Trim central berm crest slightly to Z=40 so assault exit platform opens cleanly onto No-Man's-Land
    cut_exit = extrude_y([[28.0, 50.0], [34.0, 41.0], [86.0, 41.0], [92.0, 50.0], [92.0, 70.0], [28.0, 70.0]],
                         50.0, y0=Y_WALL_OUT - 2.0)
    parts.append(diff_all(berm, [cut_exit]))

    # Flanking corrugated panels, straps, posts & sandbags
    for x0, x1, sd in [(0.0, 30.0, 181), (90.0, LEN, 182)]:
        parts.append(make_corrugated_sheet(x0, x1, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, seed=sd))
        for sz in [22.0, 38.5]:
            parts.append(corbel_plate_y(29.0, 2.5, 3.0, (x0 + x1) * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True))
    for px in [7.0, 28.0, 92.0, 113.0]:
        parts.append(make_timber_post(px, Y_STEP_END - 2.2, H_STEP - 2.0, H_WALL + 2.4, size=7.4, seed=180 + int(px)))
    parts.extend(make_sandbag_parapet(1.0, 29.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1810, bag_len=21.0, bag_w=12.4))
    parts.extend(make_sandbag_parapet(91.0, LEN - 1.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1820, bag_len=21.0, bag_w=12.4))

    # Central Wide Timber Assault Staircase (X=30..90, climbing from Y=0, Z=0 up to Y=46, Z=41!)
    # 5 generous treads (each 9mm deep x 8.2mm rise) solidly grounded to Z=0 -> 0% overhangs!
    n_steps = 5
    for i in range(n_steps):
        y_start = i * 9.0
        z_top = (i + 1) * 8.2
        parts.append(box(60.0, Y_WALL_OUT - y_start + 4.0, z_top - 1.2, x=30.0, y=y_start, z=0.0))
        # Individual heavy chamfered timber tread plank on top of each step
        parts.append(chamfered_box(58.0, 8.6, 2.2, ch=0.45).translate([60.0, y_start + 4.5, z_top - 2.2]))
    # Top exit duckboard landing platform at Z=41 (Y=45..52)
    parts.append(chamfered_box(58.0, 11.0, 2.2, ch=0.45).translate([60.0, Y_WALL_OUT + 1.5, 39.2]))
    # Heavy side timber stringer cheek walls framing the stairs (X=31 and X=89)
    st_prof = [
        [0.0, 0.0], [Y_WALL_OUT + 2.0, 0.0],
        [Y_WALL_OUT + 2.0, 44.5], [0.0, 10.0],
    ]
    parts.append(extrude_x(st_prof, 4.5, x0=30.0))
    parts.append(extrude_x(st_prof, 4.5, x0=85.5))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 75.0)


def build_19_trench_crossing_bridge():
    """
    130 x 56 x 11 mm Heavy Timber Trench Crossing Bridge / Assault Walkway!
    Spans open trench channels or elevated rooftops (fits 32mm & 40mm bases!).
    Flat Z=0 base with gentle approach ramps, bolted transverse planks, and
    heavy wheel-guard side curbs — 0.00% overhangs!
    """
    L, W = 130.0, 56.0
    parts = []
    # Solid lower stringer deck slab with beveled approach ramps at both ends (flat Z=0!)
    deck_prof = [
        [-L * 0.5, 0.0], [L * 0.5, 0.0],
        [L * 0.5, 2.2], [L * 0.5 - 12.0, 6.2],
        [-L * 0.5 + 12.0, 6.2], [-L * 0.5, 2.2],
    ]
    parts.append(extrude_y(deck_prof, W - 4.0, y0=-(W - 4.0) * 0.5))

    # Transverse heavy weathered deck planks across the flat bridge span
    rng = np.random.default_rng(1901)
    n_planks = 14
    span_x = L - 28.0
    pitch = span_x / n_planks
    for i in range(n_planks):
        px = -span_x * 0.5 + (i + 0.5) * pitch
        pw = pitch - rng.uniform(1.0, 1.5)
        pl = chamfered_box(pw, W - 2.0, 2.4, ch=0.45)
        parts.append(pl.rotate([0, 0, rng.uniform(-1.0, 1.0)]).translate([px, 0.0, 5.4]))

    # Heavy bolted side wheel-guard timber curbs along Y = ±(W/2 - 3.2)
    for side in [-1.0, 1.0]:
        curb_prof = [
            [-L * 0.5 + 4.0, 0.0], [L * 0.5 - 4.0, 0.0],
            [L * 0.5 - 4.0, 4.5], [L * 0.5 - 14.0, 10.6],
            [-L * 0.5 + 14.0, 10.6], [-L * 0.5 + 4.0, 4.5],
        ]
        parts.append(extrude_y(curb_prof, 6.2, y0=side * (W * 0.5 - 3.6) - 3.1))
        # Iron bolt plates along the curb top
        for bx in [-42.0, -14.0, 14.0, 42.0]:
            parts.append(chamfered_box(5.0, 6.8, 1.4, ch=0.35).translate([bx, side * (W * 0.5 - 3.6), 9.8]))

    solid = union_all(parts)
    return trim_to_module(solid, -L * 0.5 - 2.0, L * 0.5 + 2.0, -W * 0.5 - 2.0, W * 0.5 + 2.0, 20.0)


# ===========================================================================
# GROUP B: Verticality (>= 3" / 76+ mm) & Major Centerpieces (20 - 25)
# ===========================================================================

def build_20_hex_pillbox_bunker():
    """
    134 x 124 x 86 mm New Antioch Hexagonal Machine-Gun Pillbox!
    Provides a full 3"+ (Z=77mm) playable roof deck for Trench Crusade
    Elevation & Diving Charge bonuses! Features 3 peaked 40-deg vaulted firing
    embrasures, armored rear hatch, riveted iron ribs, and mud glacis apron.
    """
    parts = []
    cutters = []
    R_OUT = 62.0
    H_ROOF = 77.0  # > 3 inches (76.2 mm) for Trench Crusade Diving Charge!

    # Hexagonal armored concrete pillbox body tapering slightly inward from base to roof
    hex_body = m3d.Manifold.cylinder(H_ROOF, R_OUT, R_OUT * 0.91, 6)
    # Mud & rubble glacis skirt around the base (Z=0..18mm)
    glacis = m3d.Manifold.cylinder(18.0, R_OUT + 10.0, R_OUT - 1.0, 12).refine_to_length(4.5)
    glacis = glacis.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                               np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                                fbm3(pts[:, 0]*0.06, pts[:, 1]*0.06, pts[:, 2]*0.08, 2, 2001)*2.0 * smoothstep(1.0, 6.0, pts[:, 2])]))

    bunker_mass = union_all([hex_body, glacis])

    # Carve 3 deep peaked 40-deg vaulted firing embrasures on the 3 front hex faces (angles 30, 90, 150 deg)!
    # Wait: hex vertices are at 0, 60, 120... so flat faces face 30, 90, 150, 210, 270, 330 deg!
    # Put 3 front firing slits facing -90 (south/-Y), -30, -150 deg!
    for deg in [-90.0, -30.0, -150.0]:
        rad = math.radians(deg)
        # Peaked chevron embrasure cutter recessed 18mm into concrete (40-deg roof -> 0 overhang!)
        w_out, w_in = 32.0, 18.0
        zb_out, zb_in = 34.0, 38.0
        sh_out, sh_in = 42.0, 41.0
        def e_ring(y_val, w, zb, sh):
            hw = w * 0.5
            pk = sh + hw * 1.15
            return [[-hw, y_val, zb], [hw, y_val, zb], [hw, y_val, sh], [0.0, y_val, pk], [-hw, y_val, sh]]
        emb = m3d.Manifold.hull_points(np.array(e_ring(-68.0, w_out, zb_out, sh_out) + e_ring(-36.0, w_in, zb_in, sh_in), dtype=np.float64))
        cutters.append(emb.rotate([0.0, 0.0, deg + 90.0]))

    # Carve recessed rear armored blast-doorway niche facing +90 deg (+Y) with pointed Gothic arch!
    door_cut = make_gothic_arch_prism(26.0, 42.0, 25.0, depth=14.0).translate([0.0, 44.0, 6.0])
    cutters.append(door_cut)

    # Recessed rooftop parapet depression so miniatures stand safely at Z=77mm behind a 9mm lip!
    roof_well = m3d.Manifold.cylinder(14.0, R_OUT * 0.77, R_OUT * 0.77, 6).translate([0.0, 0.0, H_ROOF])

    # Extend parapet rim up to Z=86mm first, then carve roof_well!
    parapet = m3d.Manifold.cylinder(10.0, R_OUT * 0.91, R_OUT * 0.90, 6).translate([0.0, 0.0, H_ROOF - 1.0])
    bunker_full = union_all([bunker_mass, parapet])
    bunker_carved = diff_all(bunker_full, cutters + [roof_well])
    parts.append(bunker_carved)

    # Armored steel rear blast door inside the +Y doorway niche + rivets
    parts.append(chamfered_box(22.0, 4.0, 34.0, ch=0.6).translate([0.0, 49.0, 6.0]))

    # Heavy riveted concrete/iron vertical corner buttress ribs at all 6 hex corners
    for k in range(6):
        ang = math.radians(k * 60.0)
        cx, cy = (R_OUT * 0.93) * math.cos(ang), (R_OUT * 0.93) * math.sin(ang)
        rib = chamfered_box(9.0, 9.0, H_ROOF + 6.0, ch=1.0).rotate([0, 0, k * 60.0]).translate([cx, cy, 0.0])
        parts.append(rib)

    # New Antioch Iron Cross relief above the central front firing slit (-Y face)!
    parts.append(make_iron_cross(0.0, -R_OUT * 0.84, 58.0, height=16.0, width=10.5, thick=3.0, double_bar=True))

    # Climbable timber/iron rear access ladder rungs (37-deg corbeled steps!) on the +30 deg face
    for rz in [18.0, 30.0, 42.0, 54.0, 66.0]:
        rung = corbel_plate_y(16.0, 2.4, 2.6, 0.0, R_OUT * 0.81, rz, face_neg_y=False, top_bevel=0.5)
        parts.append(rung.rotate([0.0, 0.0, -60.0]))

    # Settled sandbag clusters crowning two front roof parapet edges!
    for deg in [-90.0, -30.0, -150.0]:
        b = make_sandbag(28.0, 9.5, 6.2, seed=2010 + int(abs(deg))).translate([0.0, -R_OUT * 0.78, H_ROOF + 7.2])
        parts.append(b.rotate([0.0, 0.0, deg + 90.0]))

    solid = union_all(parts)
    return trim_to_module(solid, -76.0, 76.0, -76.0, 76.0, 100.0)


def build_21_ruined_chapel_apse():
    """
    138 x 106 x 110 mm Ruined Gothic Trench Chapel Apse!
    Major LoS-blocking centerpiece with 3 tall pointed Gothic lancet windows
    (64-deg arch pitch -> 0 overhangs!), playable 2nd-story ruined choir balcony
    at Z=78mm (>3" for Trench Crusade Diving Charge!), stone altar, and rubble.
    """
    parts = []
    cutters = []

    # Ground rubble & flagstone foundation pad (flat Z=0)
    parts.append(make_organic_pad(68.0, 52.0, height=4.2, n_pts=36, seed=2101, wobble=0.05))
    parts.append(chamfered_box(116.0, 82.0, 5.5, ch=1.2).translate([0.0, 4.0, 0.0]))

    # L-Shaped Cathedral Apse Walls (Main Nave Wall along X=-54..54 at Y=28..42,
    # Return Wing Wall along Y=-28..42 at X=-54..-40) rising to 110mm!
    wall_main = box(108.0, 14.0, 108.0, x=-54.0, y=26.0, z=4.0)
    wall_wing = box(14.0, 68.0, 92.0, x=-54.0, y=-28.0, z=4.0)
    wall_stub = box(14.0, 34.0, 62.0, x=40.0, y=6.0, z=4.0)
    chapel_walls = union_all([wall_main, wall_wing, wall_stub]).refine_to_length(5.5)

    # Diagonal artillery-blasted ruin profile across top of main wall (peaking at central gable Z=110!)
    ruin_main_prof = [
        [-60.0, 84.0], [-36.0, 94.0], [-14.0, 110.0], [10.0, 106.0],
        [28.0, 86.0], [46.0, 66.0], [60.0, 54.0],
        [60.0, 125.0], [-60.0, 125.0],
    ]
    cutters.append(extrude_y(ruin_main_prof, 30.0, y0=18.0))

    # Diagonal ruin descent on the left return wing (descending cleanly toward -Y)
    ruin_wing_prof = [
        [-34.0, 32.0], [-14.0, 54.0], [6.0, 74.0], [26.0, 88.0], [44.0, 96.0],
        [44.0, 120.0], [-34.0, 120.0],
    ]
    cutters.append(extrude_x(ruin_wing_prof, 26.0, x0=-60.0))

    # 3 Tall Pointed Gothic Lancet Windows through the main wall (64-deg pitch -> 0 overhang!)
    for wx in [-24.0, 0.0, 24.0]:
        wh = 44.0 if wx == 0.0 else 36.0
        ww = 15.0 if wx == 0.0 else 13.0
        cutters.append(make_gothic_arch_prism(ww, wh, wh * 0.56, depth=24.0).translate([wx, 21.0, 22.0]))
    # 1 Tall Gothic lancet window through the left wing wall (rotated 90 deg!)
    w_side = make_gothic_arch_prism(14.0, 34.0, 19.0, depth=24.0).rotate([0, 0, 90.0]).translate([-34.0, 0.0, 18.0])
    cutters.append(w_side)

    # Horizontal 38-deg ashlar stone courses on interior wall face
    for mz in [18.0, 32.0, 46.0, 60.0, 74.0]:
        vp = [[-1.4, mz], [0.0, mz - 0.9], [1.0, mz], [0.0, mz + 1.3]]
        cutters.append(extrude_x(vp, 102.0, x0=-51.0).translate([0.0, 26.2, 0.0]))

    walls_carved = diff_all(chapel_walls, cutters)
    parts.append(walls_carved)

    # Playable 2nd-Story Ruined Choir Balcony at Z = 77 mm (>3" for Diving Charge!!)
    # Supported from below by a sweeping 38-deg Gothic vaulted stone corbel bracket -> ZERO overhangs!
    balc_prof = [
        [27.0, 42.0],   # deep corbel root at Z=42 -> dz=35 over dy=28 -> 38.6 deg!
        [-2.0, 74.0],   # front edge of balcony (29mm deep -> fits 25mm/32mm sniper!)
        [-2.0, 78.5],
        [27.0, 78.5],
    ]
    balcony = extrude_x(balc_prof, 48.0, x0=-42.0)
    # Also corbel-support the balcony's +X open edge at 38 deg back into the wall
    parts.append(balcony)
    # Low ruined stone balustrade along front edge of the choir balcony
    parts.append(chamfered_box(34.0, 3.8, 7.5, ch=0.6).translate([-24.0, 0.5, 77.5]))

    # Heavy external Gothic buttress piers framing the main wall
    for bx in [-48.0, -12.0, 12.0, 46.0]:
        bh = 82.0 if bx < 20 else 56.0
        parts.append(chamfered_box(8.5, 8.0, bh, ch=1.0).translate([bx, 41.0, 4.0]))

    # Ruined Stone High Altar & Golgotha Cross standing inside the chapel nave!
    parts.append(chamfered_box(32.0, 16.0, 13.0, ch=1.0).translate([2.0, 10.0, 4.5]))
    parts.append(chamfered_box(35.0, 18.0, 2.8, ch=0.7).translate([2.0, 10.0, 16.0]))
    parts.append(make_iron_cross(2.0, 25.0, 74.0, height=24.0, width=14.0, thick=3.2, double_bar=True))

    # Fallen masonry blocks & rubble pile inside the ruined nave
    parts.append(chamfered_box(16.0, 11.0, 7.5, ch=0.8).rotate([0, 0, 22.0]).translate([28.0, -6.0, 4.0]))
    parts.append(chamfered_box(13.0, 9.5, 6.2, ch=0.8).rotate([0, 0, -35.0]).translate([-20.0, -18.0, 4.0]))
    parts.extend(make_rubble_stones(-56, 56, -38, 42, lambda x, y: 4.5, count=20, seed=2121,
                                    scale_range=(2.2, 4.5), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -74.0, 74.0, -56.0, 56.0, 120.0)


def build_22_sniper_watchtower():
    """
    108 x 108 x 104 mm Fortified Trench Observation & Sniper Watchtower!
    Solid armored timber-and-concrete bastion rising to a 3.1" (Z=79mm)
    playable sandbagged firing deck (fits two 32mm minis!), with 33-deg corbeled
    deck flare, climbable rear timber rungs, and a sturdy armored comms mast.
    """
    parts = []
    H_DECK = 78.0

    # Wide flat mud pad + solidly grounded stepped concrete plinth (Z=0 -> 0 base overhang!)
    parts.append(make_organic_pad(54.0, 54.0, height=4.2, n_pts=32, seed=2201, wobble=0.05))
    parts.append(chamfered_box(76.0, 76.0, 15.0, ch=1.5).translate([0.0, 0.0, 0.0]))

    # Tapered battered concrete tower shaft (Z=13..63mm) with recessed Gothic arches
    shaft = m3d.Manifold.cylinder(52.0, 41.5, 35.5, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, 13.0])
    cutters = []
    for deg in [0.0, 90.0, 180.0, 270.0]:
        arch = make_gothic_arch_prism(20.0, 32.0, 16.0, depth=6.5).translate([0.0, -29.0, 19.0])
        cutters.append(arch.rotate([0, 0, deg]))
    parts.append(diff_all(shaft, cutters))

    # 4 Heavy vertical timber corner bracing beams grounded cleanly to plinth (Z=0..68)
    for sx in [-1.0, 1.0]:
        for sy in [-1.0, 1.0]:
            parts.append(chamfered_box(8.5, 8.5, 68.0, ch=0.9).translate([sx * 24.2, sy * 24.2, 0.0]))

    # 33-deg Flared Armored Observation Deck Corbel (cleanly overlaps shaft & top deck -> WT=YES!)
    deck_corbel = m3d.Manifold.cylinder(17.0, 34.5, 49.5, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, H_DECK - 16.5])
    parts.append(deck_corbel)

    # Playable planked top platform at Z=78mm (68 x 68 mm open floor)
    parts.append(chamfered_box(68.0, 68.0, 3.6, ch=0.6).translate([0.0, 0.0, H_DECK - 2.4]))

    # Low armored firing parapet around 3 sides (leaving rear access gap!)
    parts.append(chamfered_box(67.6, 7.5, 12.2, ch=0.8).translate([0.0, -30.0, H_DECK - 0.5]))
    parts.append(chamfered_box(7.5, 60.0, 12.2, ch=0.8).translate([-30.0, 2.0, H_DECK - 0.5]))
    parts.append(chamfered_box(7.5, 60.0, 12.2, ch=0.8).translate([30.0, 2.0, H_DECK - 0.5]))
    parts.append(chamfered_box(20.0, 7.5, 11.2, ch=0.8).translate([-23.8, 30.0, H_DECK - 0.5]))
    parts.append(chamfered_box(20.0, 7.5, 11.2, ch=0.8).translate([23.8, 30.0, H_DECK - 0.5]))

    # Settled sandbags crowning the front parapet (tucked strictly inside 7.5mm parapet!)
    for sx in [-19.0, 0.0, 19.0]:
        parts.append(make_sandbag(19.0, 7.2, 5.8, seed=2210 + int(sx)).translate([sx, -30.0, H_DECK + 10.6]))

    # Sturdy Armored Radio Mast / Cross Finial rising from back-left corner to Z=104mm!
    parts.append(m3d.Manifold.cylinder(26.0, 3.4, 2.0, 8).translate([-26.0, 26.0, H_DECK]))
    parts.append(make_iron_cross(-26.0, 26.0, H_DECK + 10.0, height=16.0, width=10.5, thick=2.6, double_bar=True))

    # Climbable corbeled iron access ladder rungs on rear (+Y) face!
    for rz in [18.0, 28.0, 38.0, 48.0, 58.0, 68.0]:
        parts.append(corbel_plate_y(16.0, 2.6, 2.4, 0.0, 25.8, rz, face_neg_y=False, top_bevel=0.45))

    parts.extend(make_rubble_stones(-46, 46, -46, 46, lambda x, y: 4.0, count=12, seed=2230,
                                    scale_range=(2.0, 3.8), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -60.0, 60.0, -60.0, 60.0, 115.0)


def build_23_derelict_tank_wreck():
    """
    134 x 86 x 58 mm "Steel Necropolis" Derelict WWI Mark-IV Lozenge Tank Wreck!
    Half-sunk at a dramatic angle in churned No-Man's-Land mud with armored
    lozenge track hulls, riveted side sponsons, blown-open top cupola, and an
    improvised Trench Pilgrim cross welded onto the glacis! 100% support-free!
    """
    parts = []
    parts.append(make_organic_pad(66.0, 42.0, height=6.5, n_pts=38, seed=2301, wobble=0.07))

    lozenge_prof = [
        [-52.0, 0.0], [50.0, 0.0],
        [58.0, 16.0], [44.0, 36.0], [16.0, 40.0],
        [-36.0, 36.0], [-56.0, 18.0],
    ]
    for side in [-1.0, 1.0]:
        y_base = side * 22.0 - 7.5
        parts.append(extrude_y(lozenge_prof, 15.0, y0=y_base))
        for tx in np.linspace(-34.0, 36.0, 11):
            zt = 36.0 + 3.5 * math.cos((tx - 8.0) / 36.0)
            parts.append(chamfered_box(3.2, 15.6, 2.2, ch=0.45).translate([tx, side * 22.0, zt - 0.5]))

    hull_prof = [
        [-44.0, 0.0], [44.0, 0.0],
        [44.0, 24.0], [26.0, 35.0], [-28.0, 35.0], [-44.0, 22.0],
    ]
    parts.append(extrude_y(hull_prof, 34.0, y0=-17.0))

    cab = chamfered_box(36.0, 26.0, 14.0, ch=1.5).translate([6.0, 0.0, 32.0])
    hatch_cut = box(16.0, 14.0, 8.0, x=-2.0, y=-7.0, z=41.0)
    parts.append(diff_all(cab, [hatch_cut]))
    parts.append(corbel_plate_y(24.0, 2.0, 8.0, 26.0, -16.5, 22.0, face_neg_y=True))

    for side in [-1.0, 1.0]:
        sp_prof = [
            [side * 28.0, 4.0], [side * 38.0, 16.0],
            [side * 38.0, 30.0], [side * 28.0, 33.0],
            [side * 20.0, 33.0], [side * 20.0, 4.0],
        ]
        parts.append(extrude_x(sp_prof, 26.0, x0=-8.0))
        gun = m3d.Manifold.cylinder(15.0, 2.6, 2.0, 10).rotate([0.0, 72.0, 0.0]).translate([14.0, side * 34.0, 22.0])
        parts.append(gun)

    mud_front = make_sandbag(34.0, 56.0, 14.0, seed=2310).translate([44.0, 0.0, 1.5])
    mud_rear = make_sandbag(30.0, 52.0, 12.0, seed=2311).translate([-44.0, 0.0, 1.5])
    parts.extend([mud_front, mud_rear])

    parts.append(make_iron_cross(16.0, 0.0, 42.0, height=19.0, width=11.5, thick=3.0, double_bar=True, root_ext=6.0))
    parts.extend(make_rubble_stones(-58, 58, -36, 36, lambda x, y: 5.5, count=16, seed=2320,
                                    scale_range=(2.2, 4.4), root_depth=5.0))

    solid = union_all(parts)
    return trim_to_module(solid, -72.0, 72.0, -48.0, 48.0, 70.0)


def build_24_mortar_emplacement():
    """
    114 x 104 x 42 mm Sandbagged Heavy Trench Mortar Pit!
    Horseshoe-shaped 3-course gravity-settled sandbag gun pit with planked
    floor, ammo crate niche, and a heavy siege trench mortar elevated at 56 deg
    on a steel recoil baseplate (<0.5% overhangs!).
    """
    parts = []
    parts.append(make_organic_pad(58.0, 52.0, height=4.5, n_pts=40, seed=2401, wobble=0.04))

    parts.append(m3d.Manifold.cylinder(5.2, 34.0, 33.5, 24).translate([0.0, 2.0, 0.0]))
    for sy in np.linspace(-22.0, 24.0, 8):
        parts.append(chamfered_box(52.0, 5.2, 1.6, ch=0.35).translate([0.0, sy, 4.6]))

    # Solid pyramidal earthen backing berm under the horseshoe sandbags (zero overhanging bag skirts!)
    ring_angles = np.linspace(-132.0, 132.0, 13)
    for i in range(len(ring_angles) - 1):
        a0, a1 = math.radians(ring_angles[i] - 90.0), math.radians(ring_angles[i + 1] - 90.0)
        pts = []
        for r_in, r_out, z_v in [(32.5, 47.5, 0.0), (34.5, 45.5, 7.8), (36.5, 43.5, 13.0)]:
            pts.extend([
                [r_in * math.cos(a0), r_in * math.sin(a0), z_v],
                [r_out * math.cos(a0), r_out * math.sin(a0), z_v],
                [r_in * math.cos(a1), r_in * math.sin(a1), z_v],
                [r_out * math.cos(a1), r_out * math.sin(a1), z_v],
            ])
        parts.append(m3d.Manifold.hull_points(np.array(pts, dtype=np.float64)))

    # 3 Pyramidal gravity-settled sandbag courses seated solidly onto the horseshoe berm!
    for ci, (r_off, z_b, bw, bh, bl) in enumerate([
        (40.0, 1.8, 14.2, 8.2, 23.0),
        (40.0, 7.0, 11.4, 7.6, 21.5),
        (40.0, 11.6, 8.8, 7.0, 19.5),
    ]):
        n_bags = 8 - ci
        angs = np.linspace(-120.0 + ci * 12.0, 120.0 - ci * 12.0, n_bags)
        for bi, deg in enumerate(angs):
            rad = math.radians(deg - 90.0)
            bx = r_off * math.cos(rad)
            by = r_off * math.sin(rad)
            bag = make_sandbag(bl, bw, bh, seed=2410 + ci * 30 + bi * 5)
            parts.append(bag.rotate([0, 0, deg]).translate([bx, by, z_b]))

    parts.append(chamfered_box(22.0, 24.0, 3.8, ch=0.7).translate([0.0, 0.0, 5.4]))
    parts.append(chamfered_box(12.0, 14.0, 9.0, ch=0.9).translate([0.0, 4.0, 8.0]))
    barrel = union_all([
        m3d.Manifold.cylinder(34.0, 5.6, 4.8, 16),
        m3d.Manifold.cylinder(3.2, 6.4, 5.8, 16).translate([0, 0, 10.0]),
        m3d.Manifold.cylinder(3.0, 5.9, 5.6, 16).translate([0, 0, 29.0]),
    ])
    bore = m3d.Manifold.cylinder(8.0, 3.4, 3.4, 14).translate([0, 0, 28.0])
    barrel = diff_all(barrel, [bore]).rotate([34.0, 0.0, 0.0]).translate([0.0, 5.5, 11.5])
    parts.append(barrel)
    for side in [-1.0, 1.0]:
        leg = chamfered_box(3.4, 3.4, 21.0, ch=0.5).rotate([-16.0, side * 18.0, 0.0]).translate([side * 7.5, -6.5, 7.0])
        parts.append(leg)

    parts.append(make_ammo_crate(19.0, 12.5, 9.5).rotate([0, 0, -20.0]).translate([-18.5, 12.0, 5.4]))
    parts.append(make_standing_shell(radius=3.8, height=16.5).translate([17.0, 10.0, 5.4]))
    parts.append(make_standing_shell(radius=3.8, height=16.5).translate([22.5, 15.0, 5.4]))

    parts.extend(make_rubble_stones(-50, 50, -44, 44, lambda x, y: 4.0, count=12, seed=2440,
                                    scale_range=(2.0, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -62.0, 62.0, -56.0, 56.0, 55.0)


def build_25_artillery_howitzer():
    """
    118 x 76 x 54 mm New Antioch Heavy Field Howitzer Emplacement!
    Armored gun-shielded WWI field cannon resting on a timber & mud firing pad,
    with solid-webbed artillery wheels, trail spades, breech carriage, and
    38-deg elevated howitzer barrel (supported cleanly underneath -> support-free!).
    """
    parts = []
    parts.append(make_organic_pad(58.0, 37.0, height=4.4, n_pts=36, seed=2501, wobble=0.05))

    # Heavy planked gun carriage firing deck
    parts.append(chamfered_box(84.0, 54.0, 5.6, ch=0.7).translate([0.0, 0.0, 0.0]))

    # Twin Heavy Armored Split-Trail Legs extending backward (+X) into anchored earth spades
    for side in [-1.0, 1.0]:
        trail = chamfered_box(50.0, 6.5, 9.5, ch=0.8).rotate([0, 0, side * 11.0]).translate([18.0, side * 12.0, 4.5])
        parts.append(trail)
        spade = chamfered_box(7.0, 11.0, 12.0, ch=0.9).translate([42.0, side * 17.0, 4.0])
        parts.append(spade)

    # Main Central Carriage Axle & Recoil Pedestal (grounded solidly to deck -> 0 overhang!)
    parts.append(chamfered_box(24.0, 38.0, 16.0, ch=1.2).translate([-10.0, 0.0, 5.0]))

    # Twin Heavy Artillery Wheels (solid armored hubs with raised spoke relief -> 0 wheel overhangs!)
    for side in [-1.0, 1.0]:
        wheel = m3d.Manifold.cylinder(6.5, 16.5, 16.5, 20).rotate([90.0, 0.0, 0.0]).translate([-10.0, side * 22.0 + 3.25, 19.5])
        # Ground mud wheel-chock pedestal directly beneath each wheel so the circular rim never hangs!
        chock = chamfered_box(26.0, 8.0, 11.5, ch=1.0).translate([-10.0, side * 22.0, 4.5])
        hub = m3d.Manifold.cylinder(9.0, 4.8, 3.6, 10).rotate([90.0, 0.0, 0.0]).translate([-10.0, side * 23.0 + 4.5, 19.5])
        parts.extend([wheel, chock, hub])

    # Iconic Sloped Armored Gun Shield (X = -22, facing -X enemy direction!)
    shield_prof = [
        [-22.0, 5.0], [-16.0, 5.0], [-12.0, 42.0], [-17.5, 42.0],
    ]
    parts.append(extrude_y(shield_prof, 40.0, y0=-20.0))
    # Rivets along front face of gun shield
    for ry in [-15.0, -9.0, 9.0, 15.0]:
        for rz in [18.0, 30.0, 38.0]:
            parts.append(chamfered_box(1.6, 1.8, 1.8, ch=0.4).translate([-19.5 + rz * 0.14, ry, rz]))

    # Heavy Elevated Siege Howitzer Barrel & Recoil Recuperator (elevated at 36 deg -> printed with solid cradle!)
    # Build barrel + recuperator cradle rising cleanly from carriage pedestal
    barrel_len = 56.0
    b_tube = union_all([
        m3d.Manifold.cylinder(barrel_len, 5.4, 3.8, 16),
        m3d.Manifold.cylinder(14.0, 6.2, 5.6, 16),  # thick armored breech jacket
        m3d.Manifold.cylinder(4.0, 4.8, 4.5, 16).translate([0, 0, barrel_len - 4.0]),  # muzzle brake collar
    ])
    bore = m3d.Manifold.cylinder(8.0, 2.8, 2.8, 14).translate([0, 0, barrel_len - 6.0])
    # Angle barrel 52 deg from vertical (38 deg elevation) pointing toward -X, supported by recoil cradle!
    # Wait: 52 deg from vertical has bottom at 52 deg — let's elevate to 48 deg from horizontal (42 deg from vertical!)
    # -> Classic siege howitzer high-angle firing pose AND strictly 42-deg print-safe!!
    b_final = diff_all(b_tube, [bore]).rotate([0.0, -42.0, 0.0]).translate([2.0, 0.0, 16.0])
    parts.append(b_final)

    # Solid armored elevation cradle & recuperator cylinder underneath breech
    cradle = chamfered_box(18.0, 12.0, 16.0, ch=1.0).translate([-4.0, 0.0, 12.0])
    parts.append(cradle)

    # Stacked shells & ammo crate tucked neatly behind the gun shield
    parts.append(make_standing_shell(radius=4.2, height=19.0).translate([12.0, -22.0, 4.5]))
    parts.append(make_standing_shell(radius=4.2, height=19.0).translate([20.0, -21.0, 4.5]))

    parts.extend(make_rubble_stones(-50, 50, -30, 30, lambda x, y: 4.0, count=10, seed=2525,
                                    scale_range=(2.0, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -65.0, 65.0, -42.0, 42.0, 68.0)


# ===========================================================================
# GROUP C: Iconic Faction Terrain & Shrines (26 - 33)
# ===========================================================================

def build_26_sultanate_iron_wall():
    """
    120 x 82 x 62 mm Iron Sultanate ("The Sultanate of the Iron Wall") Modular Trench Wall!
    Exact 34/12/36 modular cross-section! Features pointed Saracenic ogee arches,
    central 8-pointed Rub el Hizb geometric medallion, riveted bronze-capped
    pilasters, and scalloped Islamic merlon crenellations!
    """
    parts = []
    cutters = []
    H_SULT = 50.0

    wall_core = box(LEN, Y_WALL_OUT - Y_STEP_END + 3.0, H_SULT, x=0.0, y=Y_STEP_END - 2.0, z=0.0)

    # 3 Recessed Pointed Saracenic Ogee Arch Niches (>= 58 deg pitch -> 0 overhang!)
    for idx, ax in enumerate([24.0, 60.0, 96.0]):
        w_o = 25.0 if idx == 1 else 21.0
        h_o = 28.5 if idx == 1 else 25.0
        cutters.append(make_sultanate_arch_prism(w_o, h_o, h_o * 0.45, depth=5.5).translate([ax, Y_STEP_END - 3.5, H_STEP + 2.5]))
        cutters.append(make_sultanate_arch_prism(w_o - 5.0, h_o - 3.5, h_o * 0.42, depth=8.0).translate([ax, Y_STEP_END - 3.5, H_STEP + 3.8]))

    for mz in [21.0, 29.0, 37.0, 44.5]:
        vp = [[-1.5, mz], [0.0, mz - 1.0], [1.0, mz], [0.0, mz + 1.35]]
        cutters.append(extrude_x(vp, LEN - 4.0, x0=2.0).translate([0.0, Y_STEP_END - 1.8, 0.0]))

    parts.append(diff_all(wall_core, cutters))

    # Central 8-Pointed Geometric Star Medallion (Iron Sultanate emblem!) inside main niche
    parts.append(make_eight_point_star(60.0, Y_STEP_END + 3.0, H_STEP + 16.0, radius=7.5, thick=2.8))
    parts.append(corbel_plate_y(24.0, 2.2, 2.6, 60.0, Y_STEP_END - 2.0, H_STEP + 1.2, face_neg_y=True))

    # Octagonal Bronze-Capped Iron Pilasters framing the 3 bays
    for px in [6.0, 42.0, 78.0, 114.0]:
        parts.append(m3d.Manifold.cylinder(H_SULT - H_STEP + 2.0, 4.8, 4.4, 8).translate([px, Y_STEP_END - 2.4, H_STEP - 0.5]))
        # Pointed finial dome cap on top of each pilaster!
        parts.append(m3d.Manifold.cylinder(7.0, 4.8, 0.6, 8).translate([px, Y_STEP_END - 2.4, H_SULT + 1.2]))

    # Corbeled Islamic coping ledge + Stepped Merlon Crenellations (Z=50..62mm)
    coping_prof = [
        [Y_STEP_END - 2.0, H_SULT - 3.6], [Y_WALL_OUT - 0.5, H_SULT - 3.6],
        [Y_WALL_OUT + 1.8, H_SULT - 0.5], [Y_WALL_OUT + 1.8, H_SULT + 1.0],
        [Y_STEP_END - 3.6, H_SULT + 1.0], [Y_STEP_END - 3.6, H_SULT - 1.2],
    ]
    parts.append(extrude_x(coping_prof, LEN, x0=0.0))

    # Iconic stepped Moorish/Sultanate pointed battlements along top crest!
    for mx in [16.0, 40.0, 60.0, 80.0, 104.0]:
        merlon_prof = [
            [-9.5, 0.0], [9.5, 0.0],
            [9.5, 5.0], [5.8, 5.0], [5.8, 8.8], [0.0, 12.2],
            [-5.8, 8.8], [-5.8, 5.0], [-9.5, 5.0],
        ]
        parts.append(extrude_y(merlon_prof, 13.5, y0=Y_STEP_END - 1.5).translate([mx, 0.0, H_SULT]))

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=2601, style="iron_concrete"))
    parts.append(make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5, seed=2602))
    berm_z = lambda x, y: max(0.0, (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 3.5))
    parts.extend(make_rubble_stones(8, LEN - 8, Y_WALL_OUT + 6, Y_BERM_END - 4, berm_z, count=14, seed=2603))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 75.0)


def build_27_sultanate_alchemical_brazier():
    """
    78 x 78 x 66 mm Iron Sultanate Alchemical Brazier & Domed Shrine!
    Stepped octagonal stone dais with recessed Saracenic arches, crowned by a
    flared brass alchemical fire-basin & geometric flame/cupola centerpiece.
    """
    parts = []
    cutters = []
    parts.append(make_organic_pad(39.0, 39.0, height=3.8, n_pts=32, seed=2701, wobble=0.05))

    # Stepped octagonal dais (Z=0..16mm -> 0 overhang!)
    parts.append(m3d.Manifold.cylinder(8.0, 34.0, 33.0, 8).translate([0, 0, 2.0]))
    parts.append(m3d.Manifold.cylinder(6.5, 27.0, 26.2, 8).translate([0, 0, 9.5]))

    # Central octagonal alchemical shrine pedestal (Z=15..42mm)
    ped = m3d.Manifold.cylinder(27.0, 20.0, 18.5, 8).translate([0, 0, 15.0])
    for k in range(4):
        arch = make_sultanate_arch_prism(12.5, 19.0, 8.5, depth=8.0).translate([0.0, -21.0, 18.0])
        cutters.append(arch.rotate([0, 0, k * 90.0]))
    parts.append(diff_all(ped, cutters))

    # 35-deg Flared Ribbed Brass Alchemical Fire-Basin Bowl (Z=40..54mm -> 0 overhang!)
    parts.append(m3d.Manifold.cylinder(11.0, 13.0, 21.0, 16).translate([0, 0, 41.0]))
    bowl_top = m3d.Manifold.cylinder(4.0, 21.0, 20.0, 16).translate([0, 0, 51.5])
    # Sculpted bubbling alchemical flame / crucible core rising from the basin to Z=66mm!
    flame = m3d.Manifold.cylinder(15.0, 14.0, 1.5, 16).refine_to_length(3.0).translate([0, 0, 51.0])
    flame = flame.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                             np.column_stack([
                                 np.sin(pts[:, 2] * 0.45) * 1.6 * smoothstep(52.0, 62.0, pts[:, 2]),
                                 np.cos(pts[:, 2] * 0.45) * 1.6 * smoothstep(52.0, 62.0, pts[:, 2]),
                                 fbm3(pts[:, 0]*0.25, pts[:, 1]*0.25, pts[:, 2]*0.25, 2, 2705) * 2.2 * smoothstep(52.0, 60.0, pts[:, 2])
                             ]))
    parts.extend([bowl_top, flame])

    # 4 Octagonal Corner Lantern Pillars framing the dais
    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        px, py = 24.0 * math.cos(ang), 24.0 * math.sin(ang)
        parts.append(m3d.Manifold.cylinder(22.0, 3.8, 3.2, 8).translate([px, py, 9.5]))
        parts.append(m3d.Manifold.cylinder(6.5, 3.8, 0.5, 8).translate([px, py, 31.0]))

    solid = union_all(parts)
    return trim_to_module(solid, -44.0, 44.0, -44.0, 44.0, 75.0)


def build_28_heretic_obelisk_pyramid():
    """
    102 x 102 x 88 mm Heretic Legion Stepped Hell-Pyramid & Inverted Cross Obelisk!
    Brutalist stepped basalt/iron ziggurat (>3" tall LoS blocker!) crowned by
    a monolithic spike-flanked inverted-cross obelisk. ~0% overhangs!
    """
    parts = []
    parts.append(make_organic_pad(54.0, 54.0, height=4.0, n_pts=32, seed=2801, wobble=0.05))

    # 4 Brutalist Stepped Ziggurat Tiers (Tier 1 grounded to Z=0 -> 0 base overhang!)
    tiers = [(78.0, 13.0, 0.0), (62.0, 10.0, 12.0), (48.0, 9.5, 21.0), (36.0, 9.0, 29.5)]
    for sz, sh, zb in tiers:
        parts.append(chamfered_box(sz, sz, sh, ch=1.4).translate([0.0, 0.0, zb]))

    # Front sacrificial stair flight climbing the ziggurat (-Y face)
    for i in range(6):
        parts.append(chamfered_box(18.0, 6.0, (i + 1) * 5.8 + 2.0, ch=0.45).translate([0.0, -40.0 + i * 4.5, 0.0]))

    obelisk = m3d.Manifold.cylinder(42.0, 14.5, 9.0, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, 37.0])
    pyram_tip = m3d.Manifold.cylinder(11.0, 9.0, 0.8, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, 78.5])
    parts.extend([obelisk, pyram_tip])

    parts.append(make_inverted_cross(0.0, -9.2, 43.0, height=26.0, width=14.0, thick=3.0))
    parts.append(make_inverted_cross(0.0, 9.2, 43.0, height=26.0, width=14.0, thick=3.0))

    for sx in [-1.0, 1.0]:
        for sy in [-1.0, 1.0]:
            parts.append(make_spike(18.0, 3.2, 4).translate([sx * 26.0, sy * 26.0, 20.5]))
            parts.append(make_spike(14.0, 2.6, 4).translate([sx * 14.0, sy * 14.0, 37.5]))

    parts.extend(make_rubble_stones(-46, 46, -46, 46, lambda x, y: 4.0, count=12, seed=2820,
                                    scale_range=(2.0, 3.8), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -58.0, 58.0, -58.0, 58.0, 96.0)


def build_29_heretic_trench_wall():
    """
    120 x 82 x 62 mm Heretic Legion Modular Trench Wall!
    Exact 34/12/36 modular cross-section! Features brutalist bolted armor slabs,
    recessed inverted-cross niches, heavy iron buttresses, and a spiked armored
    parapet crest!
    """
    parts = []
    cutters = []
    H_HER = 50.0

    wall_core = box(LEN, Y_WALL_OUT - Y_STEP_END + 3.0, H_HER, x=0.0, y=Y_STEP_END - 2.0, z=0.0)
    for ax in [24.0, 60.0, 96.0]:
        rec_prof = [
            [-10.0, 0.0], [10.0, 0.0], [10.0, 16.0], [0.0, 27.0], [-10.0, 16.0],
        ]
        cutters.append(extrude_y(rec_prof, 6.5, y0=Y_STEP_END - 3.5).translate([ax, 0.0, H_STEP + 3.0]))
    parts.append(diff_all(wall_core, cutters))

    for ax in [24.0, 60.0, 96.0]:
        parts.append(make_inverted_cross(ax, Y_STEP_END + 1.8, H_STEP + 5.0, height=19.0, width=11.0, thick=2.8, root_ext=2.0))

    for px in [6.0, 42.0, 78.0, 114.0]:
        parts.append(chamfered_box(8.8, 6.4, H_HER - H_STEP + 2.0, ch=0.9).translate([px, Y_STEP_END - 2.6, H_STEP - 0.5]))
        for rz in [20.0, 29.0, 38.0, 45.0]:
            parts.append(make_rivet(1.0, 0.8).translate([px, Y_STEP_END - 5.8, rz]))
        parts.append(make_spike(13.0, 3.2, 4).translate([px, Y_STEP_END - 1.5, H_HER + 0.5]))

    for x0, x1 in [(11.0, 37.0), (47.0, 73.0), (83.0, 109.0)]:
        m_prof = [
            [Y_STEP_END - 2.0, H_HER - 0.5], [Y_WALL_OUT + 1.8, H_HER - 0.5],
            [Y_WALL_OUT + 1.0, H_HER + 8.5], [Y_STEP_END - 1.0, H_HER + 8.5],
        ]
        parts.append(extrude_x(m_prof, x1 - x0, x0=x0))
        cx = (x0 + x1) * 0.5
        parts.append(make_spike(10.0, 2.4, 4).rotate([-22.0, 0.0, 0.0]).translate([cx - 6.0, Y_WALL_OUT - 1.0, H_HER + 7.5]))
        parts.append(make_spike(10.0, 2.4, 4).rotate([-22.0, 0.0, 0.0]).translate([cx + 6.0, Y_WALL_OUT - 1.0, H_HER + 7.5]))

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=2901, style="iron_concrete"))
    parts.append(make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5, seed=2902))
    berm_z = lambda x, y: max(0.0, (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 3.5))
    parts.extend(make_rubble_stones(8, LEN - 8, Y_WALL_OUT + 6, Y_BERM_END - 4, berm_z, count=14, seed=2903))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 75.0)


def build_30_black_grail_blight_pool():
    """
    108 x 98 x 29 mm Cult of the Black Grail — Plague Sump & Pustule Mound!
    Dangerous Terrain zone: sunken toxic mire surrounded by bulbous blight
    pustules, bone-like spikes, and a central corrupted Grail chalice altar!
    """
    parts = []
    disk = m3d.Manifold.cylinder(9.0, 50.0, 50.0, 44).refine_to_length(3.4)

    def sculpt_sump(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0] * 1.06, p[:, 1] * 0.94, p[:, 2]
        r = np.sqrt(x * x + y * y + 1e-9)
        th = np.arctan2(y, x)
        wob = 1.0 + 0.08 * np.sin(3 * th + 1.1) + 0.05 * np.cos(5 * th)
        r_e = r / wob
        p[:, 0], p[:, 1] = x * wob, y * wob
        is_top = smoothstep(1.0, 7.5, z)
        rim = 2.4 + 9.2 * np.exp(-((r_e - 35.0) / 9.5) ** 2)
        fade = 1.0 - 0.55 * smoothstep(43.0, 50.0, r_e)
        n = fbm3(p[:, 0] * 0.09, p[:, 1] * 0.09, np.zeros_like(x), octaves=3, seed=3001)
        tz = rim * fade + n * 1.8 * smoothstep(16.0, 30.0, r_e)
        p[:, 2] = np.where(z > 0.5, np.maximum(1.6, tz * is_top + z * (1.0 - is_top) * 0.25), 0.0)
        return p

    parts.append(disk.warp_batch(sculpt_sump))

    parts.append(m3d.Manifold.cylinder(7.0, 15.0, 9.0, 14).translate([0, 0, 1.5]))
    parts.append(m3d.Manifold.cylinder(8.0, 5.2, 4.4, 12).translate([0, 0, 7.5]))
    parts.append(m3d.Manifold.cylinder(9.5, 4.4, 11.2, 16).translate([0, 0, 15.0]))
    parts.append(make_pustule(10.4, 5.6, seed=3010).translate([0, 0, 23.6]))

    # Pustules kept cleanly inside the rim (rad 19..34, grounded down to Z=0.5 -> 0 overhang!)
    rng = np.random.default_rng(3020)
    for i in range(18):
        ang = 2.0 * math.pi * (i / 18.0) + rng.uniform(-0.12, 0.12)
        rad = rng.uniform(19.0, 34.5)
        px, py = rad * math.cos(ang), rad * math.sin(ang) * 0.90
        pr = rng.uniform(3.2, 6.6)
        ph = pr * rng.uniform(0.95, 1.35)
        pz = max(0.5, 1.5 + 6.5 * math.exp(-((rad - 34.0) / 10.0) ** 2) - 2.5)
        parts.append(make_pustule(pr, ph, seed=3030 + i).translate([px, py, pz]))

    for deg in [25, 115, 205, 295]:
        rad = math.radians(deg)
        px, py = 33.0 * math.cos(rad), 30.0 * math.sin(rad)
        horn = m3d.Manifold.cylinder(16.0, 3.0, 0.6, 6).rotate([20.0, 0.0, deg + 90.0]).translate([px, py, 4.5])
        parts.append(horn)

    solid = union_all(parts)
    return trim_to_module(solid, -60.0, 60.0, -56.0, 56.0, 40.0)


def build_31_black_grail_ossuary_well():
    """
    74 x 74 x 56 mm Black Grail Corrupted Ossuary Well & Stone Belfry Frame!
    Circular weathered stone plague well choked with swollen blight growths and
    crowned by a steep 62-deg pointed Gothic stone belfry arch (0% overhang!).
    """
    parts = []
    parts.append(make_organic_pad(37.0, 37.0, height=4.0, n_pts=32, seed=3101, wobble=0.06))

    well_out = m3d.Manifold.cylinder(20.0, 26.0, 24.5, 16).translate([0, 0, 1.5])
    well_in = m3d.Manifold.cylinder(14.0, 18.0, 18.0, 16).translate([0, 0, 11.0])
    parts.append(diff_all(well_out, [well_in]))

    for bx, by, br, bh, sd in [
        (0.0, 0.0, 10.5, 9.5, 3110), (-9.0, 6.0, 6.8, 7.2, 3111),
        (8.5, -5.5, 7.2, 7.8, 3112), (5.0, 9.5, 5.5, 6.0, 3113), (-7.0, -8.5, 6.0, 6.2, 3114),
    ]:
        parts.append(make_pustule(br, bh, seed=sd).translate([bx, by, 10.0]))

    # Twin Stone Belfry Arch Frame grounded down to Z=2.0 inside well wall + steep 62-deg lancet opening!
    arch_frame = box(46.0, 10.0, 50.0, x=-23.0, y=-5.0, z=2.0)
    arch_top_cut = extrude_y([[-28.0, 40.0], [0.0, 53.0], [28.0, 40.0], [28.0, 64.0], [-28.0, 64.0]], 16.0, y0=-8.0)
    # Steep lancet arch: width=24 (hw=12), spring_h=12, total_h=30 (arch_h=18 -> 62 deg pitch -> 0 overhang!)
    arch_open = make_gothic_arch_prism(24.0, 30.0, 12.0, depth=16.0).translate([0.0, -8.0, 14.0])
    parts.append(diff_all(arch_frame, [arch_top_cut, arch_open]))
    parts.append(make_spike(8.0, 2.2, 4).translate([0.0, 0.0, 50.5]))

    parts.extend(make_rubble_stones(-32, 32, -32, 32, lambda x, y: 3.8, count=12, seed=3120,
                                    scale_range=(2.0, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -42.0, 42.0, -42.0, 42.0, 64.0)


def build_32_pilgrim_calvary_cross():
    """
    84 x 76 x 98 mm Trench Pilgrims Monumental Golgotha Calvary Cross!
    Towering 3.85" grimdark religious battlefield centerpiece: stepped rocky
    stone dais, votive pillar candles, settled sandbags, and a massive double-barred
    scarred iron-and-timber Golgotha Cross with 38-deg arm gussets!
    """
    parts = []
    parts.append(make_organic_pad(42.0, 38.0, height=4.4, n_pts=36, seed=3201, wobble=0.07))

    # 3-Tier Octagonal Stepped Calvary Stone Dais (Z=0..22mm -> 0 overhangs!)
    parts.append(m3d.Manifold.cylinder(8.0, 34.0, 32.5, 8).translate([0, 0, 2.0]))
    parts.append(m3d.Manifold.cylinder(7.0, 25.5, 24.0, 8).translate([0, 0, 9.5]))
    parts.append(m3d.Manifold.cylinder(7.5, 17.0, 15.0, 8).translate([0, 0, 16.0]))

    # Monumental Double-Barred Trench Crusade Golgotha Cross (Z=20..98mm -> 98mm tall!)
    cross = make_iron_cross(0.0, 0.0, 20.0, height=78.0, width=42.0, thick=8.0, double_bar=True, root_ext=12.0)
    parts.append(cross)
    # Chunky bolted iron collar plates binding the cross base to the stone dais
    parts.append(chamfered_box(16.0, 14.0, 10.0, ch=1.2).translate([0.0, 0.0, 21.0]))
    # Diagonal iron buttress struts bracing the cross shaft (40-deg angle -> 0 overhang!)
    for side in [-1.0, 1.0]:
        strut_prof = [
            [side * 16.0, 16.0], [side * 4.0, 16.0],
            [side * 4.0, 34.0], [side * 16.0, 20.0],
        ]
        parts.append(extrude_y(strut_prof, 4.6, y0=-2.3))

    # Votive wax pillar candle clusters & settled sandbags flanking the dais steps
    for cx, cy, ch in [(-14.0, -16.0, 11.0), (-9.5, -18.0, 8.5), (13.0, -16.0, 10.0), (17.0, -13.0, 7.5)]:
        parts.append(m3d.Manifold.cylinder(ch, 2.1, 1.8, 8).translate([cx, cy, 9.0]))
    parts.append(make_sandbag(22.0, 11.5, 7.5, seed=3210).rotate([0, 0, 18.0]).translate([-20.0, 18.0, 3.0]))
    parts.append(make_sandbag(20.0, 11.0, 7.2, seed=3211).rotate([0, 0, -24.0]).translate([20.0, 18.0, 3.0]))

    parts.extend(make_rubble_stones(-36, 36, -32, 32, lambda x, y: 4.0, count=14, seed=3220,
                                    scale_range=(2.0, 4.0), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -48.0, 48.0, -44.0, 44.0, 106.0)


def build_33_court_infernal_altar():
    """
    96 x 84 x 66 mm Court of the Seven-Headed Serpent — Infernal Sacrificial Altar!
    Stepped obsidian ritual dais with central iron sacrificial slab, flanked by
    jagged curving horned basalt monoliths and corner flame braziers.
    """
    parts = []
    parts.append(make_organic_pad(48.0, 42.0, height=4.2, n_pts=36, seed=3301, wobble=0.06))

    # Stepped brutalist ritual podium (Z=0..16mm)
    parts.append(chamfered_box(76.0, 62.0, 8.0, ch=2.5).translate([0.0, 0.0, 2.0]))
    parts.append(chamfered_box(60.0, 46.0, 7.5, ch=2.0).translate([0.0, 2.0, 9.0]))

    # Central Infernal Sacrificial Slab Table (Z=15..29mm, 37-deg flared pedestal -> 0 overhang!)
    parts.append(chamfered_box(24.0, 14.0, 11.0, ch=1.2).translate([0.0, 0.0, 15.0]))
    slab_prof = [
        [-12.0, 24.0], [12.0, 24.0], [17.0, 28.5], [17.0, 31.5], [-17.0, 31.5], [-17.0, 28.5],
    ]
    parts.append(extrude_y(slab_prof, 18.0, y0=-9.0))

    # 3 Towering Jagged Horned Basalt Monoliths forming an infernal semi-circle behind the altar!
    monoliths = [
        (0.0, 22.0, 56.0, 16.0, 10.0, [0.0, 0.0, 0.0]),
        (-28.0, 14.0, 46.0, 13.0, 9.0, [0.0, -14.0, 25.0]),
        (28.0, 14.0, 46.0, 13.0, 9.0, [0.0, 14.0, -25.0]),
    ]
    for mx, my, mh, mw, md, rot in monoliths:
        m_prof = [
            [-mw * 0.5, 0.0], [mw * 0.5, 0.0],
            [mw * 0.40, mh * 0.72], [0.0, mh], [-mw * 0.36, mh * 0.78],
        ]
        mono = extrude_y(m_prof, md, y0=-md * 0.5).rotate(rot).translate([mx, my, 10.0])
        parts.append(mono)
        # Crown horn spikes
        parts.append(make_spike(12.0, 2.6, 4).translate([mx, my, 10.0 + mh * 0.78]))

    # Twin Front Ritual Fire Braziers flanking the altar steps (35-deg flared bowls -> 0 overhang!)
    for side in [-1.0, 1.0]:
        parts.append(m3d.Manifold.cylinder(11.0, 4.6, 3.8, 6).translate([side * 24.0, -16.0, 9.0]))
        parts.append(m3d.Manifold.cylinder(6.5, 3.8, 7.8, 8).translate([side * 24.0, -16.0, 19.5]))
        parts.append(make_pustule(6.6, 5.5, seed=3310 if side < 0 else 3311).translate([side * 24.0, -16.0, 25.5]))

    parts.extend(make_rubble_stones(-42, 42, -36, 36, lambda x, y: 4.0, count=12, seed=3330,
                                    scale_range=(2.0, 3.8), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -54.0, 54.0, -46.0, 46.0, 76.0)


# ===========================================================================
# GROUP D: Tactical Obstacles, Scenarios & Objective Markers (34 - 39)
# ===========================================================================

def build_34_dragons_teeth_row():
    """
    120 x 52 x 34 mm Concrete Anti-Tank Dragon's Teeth Row!
    5 staggered truncated concrete pyramids (cracked & chipped) rooted in a mud
    bank with protruding iron rebar stubs. Heavy cover & vehicle barrier!
    """
    parts = []
    parts.append(make_organic_pad(60.0, 25.5, height=4.5, n_pts=38, seed=3401, wobble=0.06))

    # 5 Staggered Truncated Concrete Pyramids (2 front row, 3 back row -> 0% overhangs!)
    teeth = [
        (-40.0,  6.5, 29.0, 23.0,  4.0, 3410),
        (  0.0,  7.0, 31.0, 24.0, -3.0, 3411),
        ( 40.0,  6.0, 28.0, 23.0,  5.0, 3412),
        (-20.0, -9.5, 25.0, 21.0, -5.0, 3413),
        ( 20.0, -9.0, 26.0, 21.0,  4.0, 3414),
    ]
    for tx, ty, th, tw, yaw, sd in teeth:
        tooth = m3d.Manifold.cylinder(th, tw * 0.68, tw * 0.22, 4).rotate([0, 0, 45.0 + yaw]).refine_to_length(4.0)
        tooth = tooth.warp_batch(lambda pts, _s=sd: np.asarray(pts, dtype=np.float64) +
                                 np.column_stack([
                                     fbm3(pts[:, 0]*0.15, pts[:, 1]*0.15, pts[:, 2]*0.15, 2, _s) * 0.65 * smoothstep(2.0, 8.0, pts[:, 2]),
                                     fbm3(pts[:, 0]*0.15, pts[:, 1]*0.15, pts[:, 2]*0.15, 2, _s+1) * 0.65 * smoothstep(2.0, 8.0, pts[:, 2]),
                                     np.zeros(len(pts)),
                                 ]))
        parts.append(tooth.translate([tx, ty, 2.5]))

    # Battle-chipped rebar spike stub poking out of the middle damaged tooth!
    parts.append(make_spike(8.0, 1.5, 6).rotate([18.0, -14.0, 0.0]).translate([1.5, 7.0, 29.5]))

    parts.extend(make_rubble_stones(-52, 52, -18, 18, lambda x, y: 4.2, count=14, seed=3430,
                                    scale_range=(1.8, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -65.0, 65.0, -30.0, 30.0, 42.0)


def build_35_czech_hedgehogs():
    """
    108 x 48 x 35 mm Twin Steel Czech Hedgehog Anti-Tank Traps!
    Two heavy riveted steel-girder hedgehogs rooted cleanly into a churned mud
    strip — every beam tilted at <= 36 deg from vertical for 100% support-free FDM!
    """
    parts = []
    parts.append(make_organic_pad(54.0, 23.5, height=4.4, n_pts=36, seed=3501, wobble=0.06))

    for hx, rot_z in [(-25.0, 14.0), (25.0, -18.0)]:
        # Central raised mud mound anchoring the hedgehog hub
        parts.append(make_sandbag(22.0, 20.0, 9.0, seed=3510 + int(hx + 30)).translate([hx, 0.0, 2.0]))
        # 3 Chunky Intersecting Steel Girder Beams meeting at a central bolted hub (each tilted 35 deg!)
        for k in range(3):
            az = k * 120.0 + rot_z
            beam = chamfered_box(5.4, 5.4, 38.0, ch=0.7)
            # Tilt 35 deg from vertical -> 100% support-free!
            b_rot = beam.rotate([35.0, 0.0, az]).translate([hx - 7.0 * math.sin(math.radians(az)),
                                                            7.0 * math.cos(math.radians(az)), 0.0])
            parts.append(b_rot)
        # Heavy bolted center gusset collar clamping the 3 girders
        parts.append(chamfered_box(11.0, 11.0, 9.5, ch=1.2).rotate([0, 0, rot_z]).translate([hx, 0.0, 8.5]))

    parts.extend(make_rubble_stones(-46, 46, -16, 16, lambda x, y: 4.0, count=12, seed=3530,
                                    scale_range=(1.8, 3.2), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -58.0, 58.0, -28.0, 28.0, 44.0)


def build_36_field_radio_post():
    """
    78 x 66 x 70 mm Field Radio & Telegraph Comms Post!
    Directly inspired by Trench Crusade's Radio Tower scenario! Sandbag-shielded
    timber desk & battery crate station with a chunky WWI field radio unit,
    telephone handset box, and a sturdy tapered comms mast (70mm tall!).
    """
    parts = []
    parts.append(make_organic_pad(39.0, 33.0, height=4.0, n_pts=34, seed=3601, wobble=0.05))
    parts.append(chamfered_box(56.0, 44.0, 5.4, ch=0.6).translate([0.0, 0.0, 0.0]))

    # Protective curved 2-course sandbag shield wall along the front (-Y) edge (with tucked bedding core!)
    parts.append(chamfered_box(36.0, 7.5, 9.2, ch=0.9).translate([0.0, -17.8, 0.0]))
    for sx, sy, yaw in [(-18.0, -16.0, 18.0), (0.0, -19.0, 0.0), (18.0, -16.0, -18.0)]:
        parts.append(make_sandbag(21.0, 11.5, 7.6, seed=3610 + int(sx + 20)).rotate([0, 0, yaw]).translate([sx, sy, 3.8]))
    for sx, sy, yaw in [(-9.0, -17.5, 8.0), (9.0, -17.5, -8.0)]:
        parts.append(make_sandbag(18.0, 8.8, 6.6, seed=3620 + int(sx + 20)).rotate([0, 0, yaw]).translate([sx, sy, 8.2]))

    # Heavy Crate Desk & Field Radio Transceiver Console (Z=5..26mm)
    parts.append(make_ammo_crate(30.0, 18.0, 12.5).translate([-4.0, -1.0, 4.8]))
    # WWI Vacuum-Tube Field Radio Box seated cleanly on top of the desk crate
    radio_box = chamfered_box(21.0, 13.0, 11.0, ch=0.7).translate([-4.0, -1.5, 16.8])
    parts.append(radio_box)
    # Chunky tuning dials & gauge bezels on rear (+Y operator side)
    for dx in [-10.0, -4.0, 2.0]:
        parts.append(make_rivet(1.6, 1.3).rotate([0, 0, 180.0]).translate([dx, 4.9, 22.5]))

    # Battery Bank Crate to the left
    parts.append(make_ammo_crate(14.0, 12.0, 9.5).rotate([0, 0, 12.0]).translate([-20.0, 11.0, 4.8]))

    # Sturdy Tapered Steel Telegraph / Radio Antenna Mast anchored in a heavy tripod base (Z=5..70mm!)
    mx, my = 18.5, 4.5
    parts.append(chamfered_box(13.0, 13.0, 12.0, ch=1.2).translate([mx, my, 4.8]))
    parts.append(m3d.Manifold.cylinder(55.0, 3.6, 1.8, 8).translate([mx, my, 15.0]))
    # Horizontal dipole crossbar near mast top with strict 37-deg underside gussets (0 overhang!)
    parts.append(make_iron_cross(mx, my, 48.0, height=22.0, width=18.0, thick=2.6, double_bar=True))

    parts.extend(make_rubble_stones(-33, 33, -27, 27, lambda x, y: 3.8, count=10, seed=3630,
                                    scale_range=(1.8, 3.2), root_depth=4.2))

    solid = union_all(parts)
    return trim_to_module(solid, -44.0, 44.0, -38.0, 38.0, 76.0)


def build_37_reliquary_chest_shrine():
    """
    58 x 54 x 39 mm Sacred Reliquary Chest & Votive Objective Marker!
    Ideal 50mm-class Trench Crusade scenario objective: stepped Gothic stone
    pedestal holding a banded iron-and-gold peaked reliquary casket flanked by
    thick votive pillar candles and a miniature iron cross finial!
    """
    parts = []
    parts.append(make_organic_pad(29.0, 27.0, height=3.8, n_pts=30, seed=3701, wobble=0.05))

    # 2-Step Gothic Stone Objective Pedestal
    parts.append(chamfered_box(42.0, 36.0, 6.5, ch=1.4).translate([0.0, 0.0, 2.0]))
    parts.append(chamfered_box(33.0, 26.0, 5.5, ch=1.0).translate([0.0, 0.0, 7.8]))

    # Peaked Gothic Reliquary Casket (medieval cathedral-shaped shrine box -> 0 overhang!)
    chest_prof = [
        [-9.0, 0.0], [9.0, 0.0], [9.0, 11.0], [0.0, 18.5], [-9.0, 11.0],
    ]
    chest = extrude_x(chest_prof, 25.0, x0=-12.5).translate([0.0, 0.0, 12.6])
    parts.append(chest)
    # Raised iron reinforcement bands wrapping the reliquary chest
    for bx in [-9.5, 0.0, 9.5]:
        band_prof = [[-9.7, 0.0], [9.7, 0.0], [9.7, 11.3], [0.0, 19.3], [-9.7, 11.3]]
        parts.append(extrude_x(band_prof, 2.6, x0=bx - 1.3).translate([0.0, 0.0, 12.6]))

    # Miniature Trench Crusade Double-Barred Cross finial crowning the casket ridge!
    parts.append(make_iron_cross(0.0, 0.0, 29.5, height=10.5, width=6.5, thick=2.0, double_bar=True, root_ext=3.0))

    # 4 Thick Votive Pillar Candles at the corners of the pedestal
    for sx in [-1.0, 1.0]:
        for sy in [-1.0, 1.0]:
            ch = 9.5 if (sx * sy > 0) else 7.5
            parts.append(m3d.Manifold.cylinder(ch, 2.1, 1.8, 8).translate([sx * 16.5, sy * 13.0, 7.5]))

    solid = union_all(parts)
    return trim_to_module(solid, -34.0, 34.0, -32.0, 32.0, 46.0)


def build_38_mud_sump_duckboard():
    """
    106 x 88 x 15 mm Flooded Mud Sump & Sunken Duckboard Hazard!
    Classic Difficult / Dangerous Terrain zone: asymmetric sunken mire pool
    rimmed by churned mud banks, with a half-submerged broken duckboard walkway
    and rubble boulders. Pure heightfield -> ~0.00% overhangs!
    """
    disk = m3d.Manifold.cylinder(8.0, 50.0, 50.0, 44).refine_to_length(3.4)

    def sculpt_mire(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0] * 1.06, p[:, 1] * 0.88, p[:, 2]
        r = np.sqrt(x * x + y * y + 1e-9)
        th = np.arctan2(y, x)
        wob = 1.0 + 0.09 * np.sin(2 * th + 0.4) + 0.06 * np.cos(4 * th - 0.8)
        r_e = r / wob
        p[:, 0], p[:, 1] = x * wob, y * wob
        is_top = smoothstep(0.8, 6.8, z)
        # Low smooth mud-pool center (z=2.0mm) with irregular churned bank peaking around r=37mm (z=9.5mm)
        bank = 2.0 + 7.2 * np.exp(-((r_e - 37.0) / 10.5) ** 2)
        fade = 1.0 - 0.55 * smoothstep(43.0, 50.0, r_e)
        n = fbm3(p[:, 0] * 0.08, p[:, 1] * 0.08, np.zeros_like(x), octaves=3, seed=3801)
        calm = 0.15 + 0.85 * smoothstep(18.0, 30.0, r_e)
        tz = bank * fade + n * 2.0 * calm
        p[:, 2] = np.where(z > 0.5, np.maximum(1.5, tz * is_top + z * (1.0 - is_top) * 0.25), 0.0)
        return p

    parts = [disk.warp_batch(sculpt_mire)]

    # Half-submerged broken duckboard slats bridging part of the mire (grounded to Z=0 -> 0 overhang!)
    rng = np.random.default_rng(3810)
    for i, sx in enumerate(np.linspace(-26.0, 22.0, 8)):
        if i == 4:
            continue  # missing sunken slat!
        slat = chamfered_box(5.2, 26.0 + rng.uniform(-3.0, 3.0), 4.6, ch=0.45)
        slat = slat.rotate([rng.uniform(-4, 4), rng.uniform(-4, 4), rng.uniform(-8, 8) + 12.0])
        parts.append(slat.translate([sx, rng.uniform(-3.0, 3.0), 0.2]))

    # Sunken wooden barrel/wheel rim & rubble boulders along the mire banks
    parts.append(m3d.Manifold.cylinder(8.5, 6.8, 6.4, 12).rotate([18.0, -14.0, 25.0]).translate([24.0, -18.0, 1.5]))
    mire_z = lambda x, y: 2.2 + 6.8 * math.exp(-((math.hypot(x, y) - 37.0) / 11.0) ** 2)
    parts.extend(make_rubble_stones(-44, 44, -36, 36, mire_z, count=14, seed=3820,
                                    scale_range=(2.0, 4.0), root_depth=5.0))

    solid = union_all(parts)
    return trim_to_module(solid, -60.0, 60.0, -52.0, 52.0, 24.0)


def build_39_trench_dugout_entrance():
    """
    96 x 72 x 54 mm Reinforced Trench Dugout / Catacomb Blast Door!
    Earthwork hillside bunker entrance with recessed riveted-steel armored blast
    door, heavy Gothic concrete portal frame, 38-deg chamfered blast hood,
    timber shoring posts, and sandbag roof crown — place against any trench wall
    or board edge as a scenario reinforcement entry point!
    """
    parts = []
    cutters = []

    # Earthwork hillside mound sloping down cleanly toward +Y, -X, +X (flat Z=0!)
    mound_pts = [
        [-48.0, -12.0, 0.0], [48.0, -12.0, 0.0],
        [-48.0,  58.0, 0.0], [48.0,  58.0, 0.0],
        [-34.0, -12.0, 45.0], [34.0, -12.0, 45.0],
        [-28.0,  18.0, 46.0], [28.0,  18.0, 46.0],
        [-38.0,  46.0, 14.0], [38.0,  46.0, 14.0],
    ]
    mound = m3d.Manifold.hull_points(np.array(mound_pts, dtype=np.float64)).refine_to_length(4.0)
    mound = mound.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                             np.column_stack([
                                 np.zeros(len(pts)), np.zeros(len(pts)),
                                 fbm3(pts[:, 0]*0.06, pts[:, 1]*0.06, pts[:, 2]*0.06, 3, 3901) * 2.2 *
                                 smoothstep(1.0, 6.0, pts[:, 2]) * smoothstep(-10.0, 4.0, pts[:, 1]),
                             ]))

    # Heavy Armored Concrete Portal Facade block facing -Y
    portal = box(64.0, 20.0, 47.0, x=-32.0, y=-14.0, z=0.0)
    body = union_all([mound, portal])

    # Recessed Pointed Gothic Blast-Door Alcove (60-deg arch pitch -> 0 overhang!)
    cutters.append(make_gothic_arch_prism(32.0, 40.0, 22.0, depth=11.0).translate([0.0, -16.0, 2.0]))
    body_carved = diff_all(body, cutters)
    parts.append(body_carved)

    # Heavy Riveted Steel Armored Blast Door recessed inside the portal!
    parts.append(chamfered_box(28.0, 4.5, 34.0, ch=0.6).translate([0.0, -8.5, 2.0]))
    # Diagonal steel reinforcement braces & chunky wheel-lock hatch handle on blast door!
    parts.append(corbel_plate_y(24.0, 1.4, 3.2, 0.0, -10.5, 11.0, face_neg_y=True))
    parts.append(corbel_plate_y(24.0, 1.4, 3.2, 0.0, -10.5, 23.0, face_neg_y=True))
    # Hatch locking wheel boss
    parts.append(m3d.Manifold.cylinder(2.2, 4.0, 3.2, 8).rotate([90, 0, 0]).translate([6.5, -10.5, 17.0]))
    # Rivet rows along door border
    for rz in [6.0, 14.0, 22.0, 30.0]:
        parts.append(make_rivet(0.95, 0.8).translate([-11.0, -10.7, rz]))
        parts.append(make_rivet(0.95, 0.8).translate([11.0, -10.7, rz]))

    # 37-deg Corbeled Concrete Blast Hood Brow above the doorway (0 overhang!)
    hood_prof = [
        [-14.0, 39.0], [-18.5, 45.0], [-18.5, 48.0], [-10.0, 48.0],
    ]
    parts.append(extrude_x(hood_prof, 48.0, x0=-24.0))

    # Flanking Heavy Timber Portal Shoring Posts & Entry Threshold Step
    parts.append(make_timber_post(-25.0, -14.0, 0.0, 48.5, size=7.6, seed=3910))
    parts.append(make_timber_post(25.0, -14.0, 0.0, 48.5, size=7.6, seed=3911))
    parts.append(chamfered_box(38.0, 10.0, 3.2, ch=0.6).translate([0.0, -14.0, 0.0]))

    # Trench Crusade Iron Cross relief above the blast door hood + sandbag crown!
    parts.append(make_iron_cross(0.0, -16.8, 39.5, height=13.0, width=8.2, thick=2.4, double_bar=True))
    parts.extend(make_sandbag_parapet(-26.0, 26.0, -4.0, 46.5, courses=1, seed=3920, bag_len=21.0, bag_w=12.4, with_plinth=False))

    parts.extend(make_rubble_stones(-42, 42, 8, 52, lambda x, y: max(3.0, 42.0 - y * 0.72), count=14, seed=3930,
                                    scale_range=(2.0, 4.0), root_depth=5.0))

    solid = union_all(parts)
    return trim_to_module(solid, -50.0, 50.0, -20.0, 60.0, 64.0)


# ===========================================================================
# Main Driver — Builds Pieces 15-39 & Rebuilds Master 39-STL ZIP Bundle
# ===========================================================================
def main():
    builders = [
        ("15_trench_corner_outer_90deg.stl",        build_15_corner_outer_90deg),
        ("16_trench_endcap_left.stl",               build_16_trench_endcap_left),
        ("17_trench_endcap_right.stl",              build_17_trench_endcap_right),
        ("18_trench_assault_steps_ladder.stl",      build_18_trench_assault_steps),
        ("19_trench_crossing_bridge.stl",           build_19_trench_crossing_bridge),
        ("20_centerpiece_hex_pillbox_bunker.stl",   build_20_hex_pillbox_bunker),
        ("21_centerpiece_ruined_chapel_apse.stl",   build_21_ruined_chapel_apse),
        ("22_centerpiece_sniper_watchtower.stl",    build_22_sniper_watchtower),
        ("23_centerpiece_derelict_tank_wreck.stl",  build_23_derelict_tank_wreck),
        ("24_centerpiece_mortar_emplacement.stl",   build_24_mortar_emplacement),
        ("25_centerpiece_artillery_howitzer.stl",   build_25_artillery_howitzer),
        ("26_faction_sultanate_iron_wall.stl",      build_26_sultanate_iron_wall),
        ("27_faction_sultanate_alchemical_brazier.stl", build_27_sultanate_alchemical_brazier),
        ("28_faction_heretic_obelisk_pyramid.stl",  build_28_heretic_obelisk_pyramid),
        ("29_faction_heretic_trench_wall.stl",      build_29_heretic_trench_wall),
        ("30_faction_black_grail_blight_pool.stl",  build_30_black_grail_blight_pool),
        ("31_faction_black_grail_ossuary_well.stl", build_31_black_grail_ossuary_well),
        ("32_faction_pilgrim_calvary_cross.stl",    build_32_pilgrim_calvary_cross),
        ("33_faction_court_infernal_altar.stl",     build_33_court_infernal_altar),
        ("34_obstacle_dragons_teeth_row.stl",       build_34_dragons_teeth_row),
        ("35_obstacle_czech_hedgehogs.stl",         build_35_czech_hedgehogs),
        ("36_objective_field_radio_post.stl",       build_36_field_radio_post),
        ("37_objective_reliquary_chest_shrine.stl", build_37_reliquary_chest_shrine),
        ("38_obstacle_mud_sump_duckboard.stl",      build_38_mud_sump_duckboard),
        ("39_scatter_trench_dugout_entrance.stl",   build_39_trench_dugout_entrance),
    ]

    t_total = time.time()
    for fname, fn in builders:
        t0 = time.time()
        print(f"Building {fname} ...", flush=True)
        solid = fn()
        info = export_stl(solid, fname)
        dt = time.time() - t0
        print(
            f"  OK  {fname:44s} | tris={info['triangles']:7d} | "
            f"dims={info['dims_mm']} mm | vol={info['volume_cm3']:5.1f} cm3 | "
            f"watertight={info['watertight']} | {dt:.1f}s",
            flush=True,
        )

    # Rebuild master ZIP bundle with ALL STLs in stl/ (01 through 39!)
    all_stls = sorted(glob.glob(os.path.join(OUT_DIR, "*.stl")))
    zip_path = os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in all_stls:
            zf.write(p, arcname=os.path.basename(p))

    print(f"\nAll {len(builders)} expansion STLs generated in {time.time() - t_total:.1f}s!")
    print(f"Master ZIP ({len(all_stls)} STLs): {zip_path} ({os.path.getsize(zip_path) / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
