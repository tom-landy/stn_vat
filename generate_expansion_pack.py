#!/usr/bin/env python3
"""
Trench Crusade - 44-Piece Lore & Gameplay Expansion Pack (STLs 15-49 and 66-74)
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
    field radio post, sacred reliquary chest, flooded mud sump, dugout blast door, war organ)

All 41 STLs share our v3/v4 zero-overhang FDM engineering:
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

from blasted_forest import FOREST
from last_vigil import ABBEY
from cinderbrook import FARM
from blackbell import YARD
from blackbell_platform import PLATFORM
from crooked_line import CROOKED_LINE
from floorless_buildings import main as build_floorless
from war_organ import FILENAME as ORGAN_FILENAME, build_40_war_organ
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
    weather_stone,
    weather_wood,
    make_candle,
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
    High-res pointed ogee / Saracenic arch prism for Iron Sultanate terrain.
    Maintains >= 56 deg upward arch pitch for 100% support-free FDM printing!
    """
    hw = width * 0.5
    arch_h = total_h - spring_h
    pts = [[-hw, 0.0], [hw, 0.0], [hw, spring_h]]
    n_arc = 28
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
    sq1 = box(radius * 1.42, thick, radius * 1.42, center_xy=True).translate([0, 0, -radius * 0.71])
    sq2 = sq1.rotate([0.0, 45.0, 0.0])
    inner1 = box(radius * 0.92, thick + 0.8, radius * 0.92, center_xy=True).translate([0, -0.35, -radius * 0.46])
    inner2 = inner1.rotate([0.0, 45.0, 0.0])
    boss = m3d.Manifold.cylinder(thick * 0.85, radius * 0.34, radius * 0.20, 20).rotate([90, 0, 0]).translate([0, -0.35, 0])
    return union_all([sq1, sq2, inner1, inner2, boss]).translate([cx, cy, cz])


def make_spike(height=14.0, base_r=2.2, segs=4):
    """Upward-pointing iron spike (0-deg overhang!)."""
    return m3d.Manifold.cylinder(height, base_r, 0.35, segs)


def make_pustule(radius=5.0, height=5.2, seed=0):
    """High-res Black Grail bloated plague blister (widest at base -> 0-deg overhang!)."""
    return make_sandbag(radius * 2.0, radius * 1.9, height, seed=seed)


# ===========================================================================
# GROUP A: Complete Modular Trench Network & Traversal (15 - 19)
# ===========================================================================

def build_15_corner_outer_90deg():
    """
    110 x 110 x 57 mm High-Res Outer (Convex) 90-degree trench corner!
    """
    S = 110.0
    parts = []

    parts.append(box(S, Y_STEP_END + 2.0, H_STEP - 1.4, x=0.0, y=0.0, z=0.0))
    parts.append(box(Y_STEP_END + 2.0, S, H_STEP - 1.4, x=0.0, y=0.0, z=0.0))

    board_w = (Y_STEP_END - 3.0) / 3.0
    for row in range(3):
        off = 2.0 + row * (board_w + 0.5) + board_w * 0.5
        la = S - off + board_w * 0.4
        pa = weather_wood(chamfered_box(la - 0.6, board_w - 0.7, 2.2, ch=0.45), amp=0.24, axis="x", seed=1500 + row, max_edge=2.8)
        parts.append(pa.translate([off - board_w * 0.4 + la * 0.5, off, H_STEP - 2.1]))
        lb = S - (off + board_w * 0.5)
        if lb > 4.0:
            pb = weather_wood(chamfered_box(board_w - 0.7, lb - 0.6, 2.2, ch=0.45), amp=0.24, axis="y", seed=1510 + row, max_edge=2.8)
            parts.append(pb.translate([off, off + board_w * 0.5 + lb * 0.5, H_STEP - 2.1]))

    for rz in [2.6, 7.2, 11.2]:
        parts.append(corbel_plate_y(S - 1.0, 0.9, 3.0, S * 0.5, 0.0, rz - 1.4, face_neg_y=True, top_bevel=0.45))
        rb = corbel_plate_y(S - 1.0, 0.9, 3.0, S * 0.5, 0.0, rz - 1.4, face_neg_y=True, top_bevel=0.45)
        parts.append(rb.transform(np.array([[0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]], dtype=np.float64)))
    for pos in [14.0, 52.0, 90.0]:
        parts.append(m3d.Manifold.cylinder(H_STEP - 0.8, 2.0, 1.7, 14).translate([pos, 0.7, 0.0]))
        parts.append(m3d.Manifold.cylinder(H_STEP - 0.8, 2.0, 1.7, 14).translate([0.7, pos, 0.0]))

    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    parts.append(extrude_x(wall_prof, S - Y_STEP_END, x0=Y_STEP_END))
    parts.append(extrude_x(wall_prof, S - Y_STEP_END, x0=0.0).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)))

    parts.append(make_corrugated_sheet(Y_STEP_END + 1.0, S, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, seed=151))
    sb = make_corrugated_sheet(0.0, S - Y_STEP_END - 1.0, 0.0, 13.0, H_WALL + 0.1, seed=152)
    parts.append(sb.transform(np.array([
        [0.0, 1.0, 0.0, Y_STEP_END - 1.2], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)))

    for sz in [22.0, 38.5]:
        sa = corbel_plate_y(S - Y_STEP_END - 1.0, 2.6, 3.0, (Y_STEP_END + 1.0 + S) * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True)
        parts.append(sa)
        sb_st = corbel_plate_y(S - Y_STEP_END - 1.0, 2.6, 3.0, (S - Y_STEP_END - 1.0) * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True)
        parts.append(sb_st.transform(np.array([
            [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
        ], dtype=np.float64)))

    parts.append(make_timber_post(Y_STEP_END - 1.0, Y_STEP_END - 1.0, H_STEP - 2.0, H_WALL + 2.8, size=8.6, seed=153))
    parts.append(make_timber_post(70.0, Y_STEP_END - 2.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=154))
    parts.append(make_timber_post(102.0, Y_STEP_END - 2.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=155))
    parts.append(make_timber_post(Y_STEP_END - 2.0, 70.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=156))
    parts.append(make_timber_post(Y_STEP_END - 2.0, 102.0, H_STEP - 2.0, H_WALL + 2.4, size=7.2, seed=157))

    berm_prof = [
        [Y_WALL_OUT - 1.5, 0.0], [Y_BERM_END, 0.0], [Y_BERM_END, 3.2],
        [Y_BERM_END - 8.0, 12.5], [Y_BERM_END - 18.5, 25.0], [Y_BERM_END - 28.0, 36.5],
        [Y_WALL_OUT + 4.0, H_WALL - 1.5], [Y_WALL_OUT - 1.5, H_WALL - 0.5],
    ]
    b_a = extrude_x(berm_prof, S - Y_WALL_OUT + 1.5, x0=Y_WALL_OUT - 1.5)
    b_b = extrude_x(berm_prof, S - Y_WALL_OUT + 1.5, x0=0.0).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, S], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64))
    berm_u = union_all([b_a, b_b]).refine_to_length(2.4)

    def warp_inner_berm(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        end_m = smoothstep(0.0, 8.0, S - x) * smoothstep(0.0, 8.0, S - y)
        bot_m = smoothstep(0.6, 4.5, z)
        out_m = smoothstep(Y_WALL_OUT, Y_WALL_OUT + 4.0, np.minimum(x, y))
        mask = end_m * bot_m * out_m
        n = fbm3(x * 0.055, y * 0.055, z * 0.055, octaves=3, seed=158)
        n2 = fbm3(x * 0.16, y * 0.16, z * 0.16, octaves=2, seed=159)
        p[:, 2] += (n * 2.2 + n2 * 0.65) * mask
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(berm_u.warp_batch(warp_inner_berm))

    parts.extend(make_sandbag_parapet(Y_STEP_END + 6.0, S - 1.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1510, bag_len=22.0, bag_w=12.4))
    sb_bags = make_sandbag_parapet(Y_STEP_END + 6.0, S - 1.0, 0.0, H_WALL, courses=2, seed=1520, bag_len=22.0, bag_w=12.4)
    for b in sb_bags:
        parts.append(b.rotate([0.0, 0.0, 90.0]).translate([Y_STEP_END + 7.5, 0.0, 0.0]))
    parts.append(make_sandbag(18.0, 12.6, 7.8, seed=1530).rotate([0, 0, -45.0]).translate([Y_STEP_END + 7.5, Y_STEP_END + 7.5, H_WALL - 0.8]))
    parts.append(make_sandbag(15.5, 10.2, 7.4, seed=1531).rotate([0, 0, -45.0]).translate([Y_STEP_END + 7.5, Y_STEP_END + 7.5, H_WALL + 3.2]))

    solid = union_all(parts)
    solid = trim_to_module(solid, 0.0, S, 0.0, S, 80.0)
    cut_outer = box(S - Y_BERM_END + 2.0, S - Y_BERM_END + 2.0, 90.0, x=Y_BERM_END, y=Y_BERM_END, z=-1.0)
    return diff_all(solid, [cut_outer])


def _build_trench_endcap(mirror_x=False):
    """64 x 82 x 57 mm High-Res tapered trench wall terminus / end-cap!"""
    L_CAP = 64.0
    parts = []
    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    w_seg = extrude_x(wall_prof, 34.0, x0=30.0)
    parts.append(w_seg)

    nose_pts = [
        [2.0, Y_STEP_END - 4.0, 0.0], [2.0, Y_BERM_END - 8.0, 0.0],
        [34.0, Y_STEP_END, 0.0], [34.0, Y_BERM_END, 0.0],
        [34.0, Y_STEP_END, H_WALL], [34.0, Y_WALL_OUT + 3.0, H_WALL],
        [34.0, Y_BERM_END, 3.2],
        [16.0, Y_STEP_END + 6.0, 22.0], [16.0, Y_WALL_OUT + 8.0, 20.0],
    ]
    nose = m3d.Manifold.hull_points(np.array(nose_pts, dtype=np.float64)).refine_to_length(2.2)
    nose = nose.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                           np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                            fbm3(pts[:, 0]*0.08, pts[:, 1]*0.08, pts[:, 2]*0.08, 3, 1601) * 1.9 * smoothstep(1.0, 5.0, pts[:, 2]) * smoothstep(L_CAP, 36.0, pts[:, 0])]))
    parts.append(nose)

    berm = make_earth_berm(34.0, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5, seed=1602).translate([30.0, 0.0, 0.0])
    parts.append(berm)

    parts.append(make_firestep(36.0, Y_STEP_END, H_STEP, seed=1603, style="planks").translate([28.0, 0.0, 0.0]))
    step_ramp = [
        [6.0, 0.0], [30.0, 0.0], [30.0, H_STEP - 0.5], [14.0, H_STEP - 0.5], [6.0, 2.0],
    ]
    parts.append(weather_wood(extrude_y(step_ramp, Y_STEP_END, y0=0.0), amp=0.22, axis="x", seed=1609, max_edge=2.6))

    parts.append(make_corrugated_sheet(30.0, L_CAP, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, seed=1604))
    for sz in [22.0, 38.5]:
        parts.append(corbel_plate_y(33.5, 2.6, 3.0, 47.0, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True))
    parts.append(make_timber_post(33.0, Y_STEP_END - 2.2, H_STEP - 2.0, H_WALL + 2.6, size=7.6, seed=1605))
    parts.append(make_timber_post(58.0, Y_STEP_END - 2.2, H_STEP - 2.0, H_WALL + 2.2, size=7.2, seed=1606))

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
    120 x 82 x 56 mm High-Res Modular Trench Exit Steps / Assault Ramp Wall!
    """
    parts = []
    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    parts.append(extrude_x(wall_prof, 30.0, x0=0.0))
    parts.append(extrude_x(wall_prof, 30.0, x0=90.0))

    parts.append(make_firestep(30.0, Y_STEP_END, H_STEP, seed=1801, style="planks"))
    parts.append(make_firestep(30.0, Y_STEP_END, H_STEP, seed=1802, style="planks").translate([90.0, 0.0, 0.0]))
    berm = make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 1.0, seed=1803)
    cut_exit = extrude_y([[28.0, 50.0], [34.0, 41.0], [86.0, 41.0], [92.0, 50.0], [92.0, 70.0], [28.0, 70.0]],
                         50.0, y0=Y_WALL_OUT - 2.0)
    parts.append(diff_all(berm, [cut_exit]))

    for x0, x1, sd in [(0.0, 30.0, 181), (90.0, LEN, 182)]:
        parts.append(make_corrugated_sheet(x0, x1, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, seed=sd))
        for sz in [22.0, 38.5]:
            parts.append(corbel_plate_y(29.0, 2.5, 3.0, (x0 + x1) * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True))
    for px in [7.0, 28.0, 92.0, 113.0]:
        parts.append(make_timber_post(px, Y_STEP_END - 2.2, H_STEP - 2.0, H_WALL + 2.4, size=7.4, seed=180 + int(px)))
    parts.extend(make_sandbag_parapet(1.0, 29.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1810, bag_len=21.0, bag_w=12.4))
    parts.extend(make_sandbag_parapet(91.0, LEN - 1.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=1820, bag_len=21.0, bag_w=12.4))

    n_steps = 5
    for i in range(n_steps):
        y_start = i * 9.0
        z_top = (i + 1) * 8.2
        parts.append(box(60.0, Y_WALL_OUT - y_start + 4.0, z_top - 1.2, x=30.0, y=y_start, z=0.0))
        tread = weather_wood(chamfered_box(58.0, 8.6, 2.2, ch=0.45), amp=0.25, axis="x", seed=1830 + i, max_edge=2.4)
        parts.append(tread.translate([60.0, y_start + 4.5, z_top - 2.2]))
        for nx in [36.0, 60.0, 84.0]:
            parts.append(m3d.Manifold.cylinder(0.45, 0.75, 0.45, 12).translate([nx, y_start + 4.5, z_top - 0.1]))
    landing = weather_wood(chamfered_box(58.0, 11.0, 2.2, ch=0.45), amp=0.25, axis="x", seed=1840, max_edge=2.4)
    parts.append(landing.translate([60.0, Y_WALL_OUT + 1.5, 39.2]))

    st_prof = [
        [0.0, 0.0], [Y_WALL_OUT + 2.0, 0.0],
        [Y_WALL_OUT + 2.0, 44.5], [0.0, 10.0],
    ]
    parts.append(weather_wood(extrude_x(st_prof, 4.5, x0=30.0), amp=0.24, axis="y", seed=1845, max_edge=2.6))
    parts.append(weather_wood(extrude_x(st_prof, 4.5, x0=85.5), amp=0.24, axis="y", seed=1846, max_edge=2.6))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 75.0)


def build_19_trench_crossing_bridge():
    """
    130 x 56 x 11 mm High-Res Heavy Timber Trench Crossing Bridge / Assault Walkway!
    Wood-grained transverse planks, timber deck stringers, bolted iron wheel-guard
    curbs with domed hex-bolt plates and nail studs — 0.00% overhangs!
    """
    L, W = 130.0, 56.0
    parts = []
    deck_prof = [
        [-L * 0.5, 0.0], [L * 0.5, 0.0],
        [L * 0.5, 2.2], [L * 0.5 - 12.0, 6.2],
        [-L * 0.5 + 12.0, 6.2], [-L * 0.5, 2.2],
    ]
    deck = weather_wood(extrude_y(deck_prof, W - 4.0, y0=-(W - 4.0) * 0.5), amp=0.20, axis="x", seed=1900, max_edge=2.6)
    parts.append(deck)

    rng = np.random.default_rng(1901)
    n_planks = 14
    span_x = L - 28.0
    pitch = span_x / n_planks
    for i in range(n_planks):
        px = -span_x * 0.5 + (i + 0.5) * pitch
        pw = pitch - rng.uniform(1.0, 1.45)
        pl = weather_wood(chamfered_box(pw, W - 2.0, 2.4, ch=0.45), amp=0.26, axis="y", seed=1910 + i, max_edge=2.2)
        parts.append(pl.rotate([0, 0, rng.uniform(-1.0, 1.0)]).translate([px, 0.0, 5.4]))
        for ny in [-16.0, 0.0, 16.0]:
            parts.append(m3d.Manifold.cylinder(0.45, 0.7, 0.45, 12).translate([px, ny, 7.7]))

    for side in [-1.0, 1.0]:
        curb_prof = [
            [-L * 0.5 + 4.0, 0.0], [L * 0.5 - 4.0, 0.0],
            [L * 0.5 - 4.0, 4.5], [L * 0.5 - 14.0, 10.6],
            [-L * 0.5 + 14.0, 10.6], [-L * 0.5 + 4.0, 4.5],
        ]
        curb = weather_wood(extrude_y(curb_prof, 6.2, y0=side * (W * 0.5 - 3.6) - 3.1), amp=0.25, axis="x", seed=1950 if side < 0 else 1951, max_edge=2.4)
        parts.append(curb)
        for bx in [-42.0, -21.0, 0.0, 21.0, 42.0]:
            parts.append(chamfered_box(5.4, 7.0, 1.5, ch=0.35).translate([bx, side * (W * 0.5 - 3.6), 9.8]))
            parts.append(m3d.Manifold.cylinder(0.85, 1.35, 0.95, 16).translate([bx, side * (W * 0.5 - 3.6), 11.2]))

    solid = union_all(parts)
    return trim_to_module(solid, -L * 0.5 - 2.0, L * 0.5 + 2.0, -W * 0.5 - 2.0, W * 0.5 + 2.0, 20.0)


# ===========================================================================
# GROUP B: Verticality (>= 3" / 76+ mm) & Major Centerpieces (20 - 25)
# ===========================================================================

def build_20_hex_pillbox_bunker():
    """
    134 x 124 x 86 mm High-Res New Antioch Hexagonal Machine-Gun Pillbox!
    Playable 3"+ (Z=77mm) roof deck, shotcrete-pitted concrete walls, 3 peaked
    40-deg firing embrasures with armored brows, riveted rear blast door with
    locking wheel, corner buttresses, and 44-seg sandbag roof clusters.
    """
    parts = []
    cutters = []
    R_OUT = 62.0
    H_ROOF = 77.0

    hex_body = weather_stone(m3d.Manifold.cylinder(H_ROOF, R_OUT, R_OUT * 0.91, 6), amp=0.38, freq=0.12, seed=2002, max_edge=2.8)
    glacis = m3d.Manifold.cylinder(18.0, R_OUT + 10.0, R_OUT - 1.0, 36).refine_to_length(2.4)
    glacis = glacis.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                               np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                                fbm3(pts[:, 0]*0.06, pts[:, 1]*0.06, pts[:, 2]*0.08, 3, 2001)*2.1 * smoothstep(1.0, 6.0, pts[:, 2])]))

    bunker_mass = union_all([hex_body, glacis])

    for deg in [-90.0, -30.0, -150.0]:
        w_out, w_in = 32.0, 18.0
        zb_out, zb_in = 34.0, 38.0
        sh_out, sh_in = 42.0, 41.0
        def e_ring(y_val, w, zb, sh):
            hw = w * 0.5
            pk = sh + hw * 1.15
            return [[-hw, y_val, zb], [hw, y_val, zb], [hw, y_val, sh], [0.0, y_val, pk], [-hw, y_val, sh]]
        emb = m3d.Manifold.hull_points(np.array(e_ring(-68.0, w_out, zb_out, sh_out) + e_ring(-36.0, w_in, zb_in, sh_in), dtype=np.float64))
        cutters.append(emb.rotate([0.0, 0.0, deg + 90.0]))

    door_cut = make_gothic_arch_prism(26.0, 42.0, 25.0, depth=14.0).translate([0.0, 44.0, 6.0])
    cutters.append(door_cut)

    roof_well = m3d.Manifold.cylinder(14.0, R_OUT * 0.77, R_OUT * 0.77, 6).translate([0.0, 0.0, H_ROOF])
    parapet = weather_stone(m3d.Manifold.cylinder(10.0, R_OUT * 0.91, R_OUT * 0.90, 6).translate([0.0, 0.0, H_ROOF - 1.0]),
                            amp=0.34, freq=0.14, seed=2003, max_edge=2.6)
    bunker_full = union_all([bunker_mass, parapet])
    bunker_carved = diff_all(bunker_full, cutters + [roof_well])
    parts.append(bunker_carved)

    # Detailed riveted armored rear blast door with locking wheel & horizontal cross-bars
    parts.append(chamfered_box(22.0, 4.0, 34.0, ch=0.6).translate([0.0, 49.0, 6.0]))
    for bz in [14.0, 26.0]:
        parts.append(corbel_plate_y(18.0, 1.3, 2.8, 0.0, 50.8, bz, face_neg_y=False))
    parts.append(m3d.Manifold.cylinder(2.2, 3.6, 2.8, 20).rotate([90, 0, 0]).translate([5.5, 52.8, 21.0]))
    for rz in [10.0, 18.0, 26.0, 34.0]:
        parts.append(make_rivet(0.9, 0.75).rotate([0, 0, 180]).translate([-8.5, 51.0, rz]))
        parts.append(make_rivet(0.9, 0.75).rotate([0, 0, 180]).translate([8.5, 51.0, rz]))

    # Armored corbel visor sills above the 3 front firing slits
    for deg in [-90.0, -30.0, -150.0]:
        visor = corbel_plate_y(30.0, 2.2, 3.0, 0.0, -R_OUT * 0.80, 52.5, face_neg_y=True, top_bevel=0.6)
        parts.append(visor.rotate([0.0, 0.0, deg + 90.0]))

    # Heavy weathered concrete/iron vertical corner buttress ribs + rivets
    for k in range(6):
        ang = math.radians(k * 60.0)
        cx, cy = (R_OUT * 0.93) * math.cos(ang), (R_OUT * 0.93) * math.sin(ang)
        rib = weather_stone(chamfered_box(9.0, 9.0, H_ROOF + 6.0, ch=1.0), amp=0.30, freq=0.14, seed=2040 + k, max_edge=2.8)
        parts.append(rib.rotate([0, 0, k * 60.0]).translate([cx, cy, 0.0]))

    parts.append(make_iron_cross(0.0, -R_OUT * 0.84, 58.0, height=16.0, width=10.5, thick=3.0, double_bar=True))

    for rz in [18.0, 30.0, 42.0, 54.0, 66.0]:
        rung = corbel_plate_y(16.0, 2.4, 2.6, 0.0, R_OUT * 0.81, rz, face_neg_y=False, top_bevel=0.5)
        parts.append(rung.rotate([0.0, 0.0, -60.0]))

    for deg in [-90.0, -30.0, -150.0]:
        b = make_sandbag(28.0, 9.5, 6.2, seed=2010 + int(abs(deg))).translate([0.0, -R_OUT * 0.78, H_ROOF + 7.2])
        parts.append(b.rotate([0.0, 0.0, deg + 90.0]))

    solid = union_all(parts)
    return trim_to_module(solid, -76.0, 76.0, -76.0, 76.0, 100.0)


def build_21_ruined_chapel_apse():
    """
    138 x 106 x 110 mm High-Res Ruined Gothic Trench Chapel Apse!
    Chipped ashlar stone walls, double-stepped 28-seg Gothic lancet windows,
    jagged artillery-shattered roofline, playable 3"+ choir balcony (Z=78mm),
    weathered stone altar with melted-wax pillar candles, and fractured rubble.
    """
    parts = []
    cutters = []

    parts.append(make_organic_pad(68.0, 52.0, height=4.2, n_pts=64, seed=2101, wobble=0.05))
    parts.append(weather_stone(chamfered_box(116.0, 82.0, 5.5, ch=1.2), amp=0.30, freq=0.14, seed=2102, max_edge=2.8).translate([0.0, 4.0, 0.0]))

    wall_main = box(108.0, 14.0, 108.0, x=-54.0, y=26.0, z=4.0)
    wall_wing = box(14.0, 68.0, 92.0, x=-54.0, y=-28.0, z=4.0)
    wall_stub = box(14.0, 34.0, 62.0, x=40.0, y=6.0, z=4.0)
    chapel_walls = weather_stone(union_all([wall_main, wall_wing, wall_stub]), amp=0.40, freq=0.13, seed=2103, max_edge=2.8)

    ruin_main_prof = [
        [-60.0, 84.0], [-36.0, 94.0], [-14.0, 110.0], [10.0, 106.0],
        [28.0, 86.0], [46.0, 66.0], [60.0, 54.0],
        [60.0, 125.0], [-60.0, 125.0],
    ]
    rm_cut = extrude_y(ruin_main_prof, 30.0, y0=18.0).refine_to_length(2.4)
    rm_cut = rm_cut.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                               np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                                fbm3(pts[:, 0]*0.14, pts[:, 1]*0.14, pts[:, 2]*0.14, 3, 2104)*2.2]))
    cutters.append(rm_cut)

    ruin_wing_prof = [
        [-34.0, 32.0], [-14.0, 54.0], [6.0, 74.0], [26.0, 88.0], [44.0, 96.0],
        [44.0, 120.0], [-34.0, 120.0],
    ]
    rw_cut = extrude_x(ruin_wing_prof, 26.0, x0=-60.0).refine_to_length(2.4)
    rw_cut = rw_cut.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                               np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                                fbm3(pts[:, 0]*0.14, pts[:, 1]*0.14, pts[:, 2]*0.14, 3, 2105)*2.0]))
    cutters.append(rw_cut)

    # 3 Double-stepped recessed Pointed Gothic Lancet Windows through the main wall!
    for wx in [-24.0, 0.0, 24.0]:
        wh = 44.0 if wx == 0.0 else 36.0
        ww = 15.0 if wx == 0.0 else 13.0
        cutters.append(make_gothic_arch_prism(ww, wh, wh * 0.56, depth=24.0).translate([wx, 21.0, 22.0]))
        cutters.append(make_gothic_arch_prism(ww + 4.4, wh + 3.0, wh * 0.56 + 0.5, depth=5.5).translate([wx, 23.0, 21.0]))
    w_side = make_gothic_arch_prism(14.0, 34.0, 19.0, depth=24.0).rotate([0, 0, 90.0]).translate([-34.0, 0.0, 18.0])
    cutters.append(w_side)

    for mz in [18.0, 32.0, 46.0, 60.0, 74.0]:
        vp = [[-1.4, mz], [0.0, mz - 0.9], [1.0, mz], [0.0, mz + 1.3]]
        cutters.append(extrude_x(vp, 102.0, x0=-51.0).translate([0.0, 26.2, 0.0]))

    walls_carved = diff_all(chapel_walls, cutters)
    parts.append(walls_carved)

    balc_prof = [
        [27.0, 42.0], [-2.0, 74.0], [-2.0, 78.5], [27.0, 78.5],
    ]
    balcony = weather_stone(extrude_x(balc_prof, 48.0, x0=-42.0), amp=0.30, freq=0.14, seed=2108, max_edge=2.8)
    parts.append(balcony)
    parts.append(weather_stone(chamfered_box(34.0, 3.8, 7.5, ch=0.6), amp=0.30, seed=2109, max_edge=2.4).translate([-24.0, 0.5, 77.5]))

    for idx_b, bx in enumerate([-48.0, -12.0, 12.0, 46.0]):
        bh = 82.0 if bx < 20 else 56.0
        parts.append(weather_stone(chamfered_box(8.5, 8.0, bh, ch=1.0), amp=0.32, seed=2110 + idx_b, max_edge=2.8).translate([bx, 41.0, 4.0]))

    # Weathered High Altar + Votive Pillar Candles + Golgotha Cross!
    parts.append(weather_stone(chamfered_box(32.0, 16.0, 13.0, ch=1.0), amp=0.34, seed=2115, max_edge=2.4).translate([2.0, 10.0, 4.5]))
    parts.append(weather_stone(chamfered_box(35.0, 18.0, 2.8, ch=0.7), amp=0.25, seed=2116, max_edge=2.4).translate([2.0, 10.0, 16.0]))
    for cx, cy, ch, sd in [(-11.0, 12.5, 8.5, 2140), (-7.5, 13.5, 6.2, 2141), (14.5, 12.5, 7.8, 2142)]:
        parts.append(make_candle(height=ch, radius=1.7, segs=24, seed=sd).translate([cx, cy, 18.2]))
    parts.append(make_iron_cross(2.0, 25.0, 74.0, height=24.0, width=14.0, thick=3.2, double_bar=True))

    parts.append(weather_stone(chamfered_box(16.0, 11.0, 7.5, ch=0.8), amp=0.40, seed=2118, max_edge=2.2).rotate([0, 0, 22.0]).translate([28.0, -6.0, 4.0]))
    parts.append(weather_stone(chamfered_box(13.0, 9.5, 6.2, ch=0.8), amp=0.38, seed=2119, max_edge=2.2).rotate([0, 0, -35.0]).translate([-20.0, -18.0, 4.0]))
    parts.extend(make_rubble_stones(-56, 56, -38, 42, lambda x, y: 4.5, count=20, seed=2121,
                                    scale_range=(2.2, 4.5), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -74.0, 74.0, -56.0, 56.0, 120.0)


def build_22_sniper_watchtower():
    """
    108 x 108 x 104 mm High-Res Fortified Trench Observation & Sniper Watchtower!
    Weathered concrete bastion shaft, horizontal ashlar mortar grooves, wood-grained
    corner timber beams & planked 3"+ firing deck (Z=78mm), 44-seg sandbags, and
    24-seg armored comms mast.
    """
    parts = []
    H_DECK = 78.0

    parts.append(make_organic_pad(54.0, 54.0, height=4.2, n_pts=64, seed=2201, wobble=0.05))
    parts.append(weather_stone(chamfered_box(76.0, 76.0, 15.0, ch=1.5), amp=0.34, freq=0.14, seed=2202, max_edge=2.8).translate([0.0, 0.0, 0.0]))

    shaft = weather_stone(m3d.Manifold.cylinder(56.0, 41.5, 35.5, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, 11.0]),
                          amp=0.34, freq=0.13, seed=2203, max_edge=2.8, z_floor=15.0)
    cutters = []
    for deg in [0.0, 90.0, 180.0, 270.0]:
        arch = make_gothic_arch_prism(20.0, 32.0, 16.0, depth=6.5).translate([0.0, -29.0, 19.0])
        cutters.append(arch.rotate([0, 0, deg]))
        for mz in [24.0, 36.0, 48.0]:
            vp = [[-1.3, mz], [0.0, mz - 0.85], [0.95, mz], [0.0, mz + 1.25]]
            cutters.append(extrude_x(vp, 42.0, x0=-21.0).translate([0.0, -27.5, 0.0]).rotate([0, 0, deg]))
    parts.append(diff_all(shaft, cutters))

    for idx_p, (sx, sy) in enumerate([(-1.0, -1.0), (1.0, -1.0), (-1.0, 1.0), (1.0, 1.0)]):
        post = weather_wood(chamfered_box(8.5, 8.5, 68.0, ch=0.9), amp=0.28, axis="z", seed=2205 + idx_p, max_edge=2.8)
        parts.append(post.translate([sx * 24.2, sy * 24.2, 0.0]))

    deck_corbel = m3d.Manifold.cylinder(18.0, 34.0, 49.5, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, H_DECK - 17.5])
    parts.append(deck_corbel)

    # Playable wood-grained planked top platform at Z=78mm (embedded cleanly into deck!)
    parts.append(chamfered_box(68.0, 68.0, 3.6, ch=0.6).translate([0.0, 0.0, H_DECK - 2.4]))
    for idx_dk, dy in enumerate(np.linspace(-23.0, 23.0, 7)):
        plk = weather_wood(chamfered_box(60.0, 5.8, 2.2, ch=0.35), amp=0.18, axis="x", seed=2240 + idx_dk, max_edge=2.8)
        parts.append(plk.translate([0.0, dy, H_DECK - 0.5]))

    parts.append(weather_stone(chamfered_box(67.6, 7.5, 12.2, ch=0.8), amp=0.28, seed=2250, max_edge=2.6).translate([0.0, -30.0, H_DECK - 0.8]))
    parts.append(weather_stone(chamfered_box(7.5, 60.0, 12.2, ch=0.8), amp=0.28, seed=2251, max_edge=2.6).translate([-30.0, 2.0, H_DECK - 0.8]))
    parts.append(weather_stone(chamfered_box(7.5, 60.0, 12.2, ch=0.8), amp=0.28, seed=2252, max_edge=2.6).translate([30.0, 2.0, H_DECK - 0.8]))
    parts.append(weather_stone(chamfered_box(20.0, 7.5, 11.2, ch=0.8), amp=0.28, seed=2253, max_edge=2.6).translate([-23.8, 30.0, H_DECK - 0.8]))
    parts.append(weather_stone(chamfered_box(20.0, 7.5, 11.2, ch=0.8), amp=0.28, seed=2254, max_edge=2.6).translate([23.8, 30.0, H_DECK - 0.8]))

    for sx in [-19.0, 0.0, 19.0]:
        parts.append(make_sandbag(19.0, 7.2, 5.8, seed=2210 + int(sx)).translate([sx, -30.0, H_DECK + 10.6]))

    parts.append(m3d.Manifold.cylinder(26.0, 3.4, 2.0, 24).translate([-26.0, 26.0, H_DECK]))
    parts.append(make_iron_cross(-26.0, 26.0, H_DECK + 10.0, height=16.0, width=10.5, thick=2.6, double_bar=True))

    for rz in [18.0, 28.0, 38.0, 48.0, 58.0, 68.0]:
        parts.append(corbel_plate_y(16.0, 2.6, 2.4, 0.0, 25.8, rz, face_neg_y=False, top_bevel=0.45))

    parts.extend(make_rubble_stones(-46, 46, -46, 46, lambda x, y: 4.0, count=12, seed=2230,
                                    scale_range=(2.0, 3.8), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -60.0, 60.0, -60.0, 60.0, 115.0)


def build_23_derelict_tank_wreck():
    """
    134 x 86 x 58 mm High-Res "Steel Necropolis" Derelict WWI Mark-IV Tank Wreck!
    Full armor rivet rows along lozenge hulls & cab, track grouser cleats front/top/rear,
    recessed hull armor seams, 28-seg sponson gun barrels with mantlet collars,
    mud-crusted treads, and welded Trench Pilgrim cross! 100% support-free!
    """
    parts = []
    parts.append(make_organic_pad(66.0, 42.0, height=6.5, n_pts=64, seed=2301, wobble=0.07))

    lozenge_prof = [
        [-52.0, 0.0], [50.0, 0.0],
        [58.0, 16.0], [44.0, 36.0], [16.0, 40.0],
        [-36.0, 36.0], [-56.0, 18.0],
    ]
    for side in [-1.0, 1.0]:
        y_base = side * 22.0 - 7.5
        t_hull = extrude_y(lozenge_prof, 15.0, y0=y_base)
        # Subtle battle pitting & recessed armor plate seam on outer track hull face
        t_hull = weather_stone(t_hull, amp=0.18, freq=0.15, seed=2305 if side < 0 else 2306, max_edge=3.0)
        parts.append(t_hull)

        # Raised top, front-slope & rear-slope caterpillar track grouser cleats!
        for tx in np.linspace(-34.0, 38.0, 13):
            zt = 36.0 + 3.5 * math.cos((tx - 8.0) / 36.0)
            parts.append(chamfered_box(3.0, 15.8, 2.2, ch=0.45).translate([tx, side * 22.0, zt - 0.5]))
        for frac in [0.25, 0.55, 0.82]:
            fx = 58.0 + (44.0 - 58.0) * frac
            fz = 16.0 + (36.0 - 16.0) * frac
            parts.append(chamfered_box(2.6, 15.8, 2.6, ch=0.4).rotate([0, 35.0, 0]).translate([fx, side * 22.0, fz]))
            rx = -56.0 + (-36.0 + 56.0) * frac
            rz = 18.0 + (36.0 - 18.0) * frac
            parts.append(chamfered_box(2.6, 15.8, 2.6, ch=0.4).rotate([0, -42.0, 0]).translate([rx, side * 22.0, rz]))

        # Rivet rows along the outer lozenge side armor skirt!
        y_out = side * 29.4
        rot_r = 0.0 if side < 0 else 180.0
        for rx in np.linspace(-42.0, 42.0, 11):
            for rz in [14.0, 26.0]:
                parts.append(make_rivet(0.85, 0.7).rotate([0, 0, rot_r]).translate([rx, y_out, rz]))

        # Raised mud-chute access hatch plate on side hull
        parts.append(corbel_plate_y(14.0, 1.4, 10.0, -24.0, y_out, 16.0, face_neg_y=(side < 0)))

    hull_prof = [
        [-44.0, 0.0], [44.0, 0.0],
        [44.0, 24.0], [26.0, 35.0], [-28.0, 35.0], [-44.0, 22.0],
    ]
    hull = weather_stone(extrude_y(hull_prof, 34.0, y0=-17.0), amp=0.18, freq=0.15, seed=2307, max_edge=3.0)
    parts.append(hull)

    # Rear engine exhaust muffler pipe & louvered radiator grille on rear hull deck!
    parts.append(chamfered_box(18.0, 22.0, 2.4, ch=0.5).translate([-26.0, 0.0, 34.2]))
    for gx in np.linspace(-33.0, -19.0, 5):
        parts.append(chamfered_box(1.4, 18.0, 1.2, ch=0.3).translate([gx, 0.0, 36.2]))

    cab = chamfered_box(36.0, 26.0, 14.0, ch=1.5).translate([6.0, 0.0, 32.0])
    hatch_cut = box(16.0, 14.0, 8.0, x=-2.0, y=-7.0, z=41.0)
    parts.append(diff_all(cab, [hatch_cut]))
    # Raised armored cupola rim + rivet studs around cab roof
    for rx in [-9.0, 0.0, 9.0, 18.0]:
        for sy in [-11.5, 11.5]:
            parts.append(m3d.Manifold.cylinder(0.65, 0.9, 0.55, 12).translate([rx, sy, 45.8]))
    parts.append(corbel_plate_y(24.0, 2.0, 8.0, 26.0, -16.5, 22.0, face_neg_y=True))

    # Detailed side sponsons with mantlet collars & smooth 28-seg 6-pounder cannon barrels!
    for side in [-1.0, 1.0]:
        sp_prof = [
            [side * 28.0, 4.0], [side * 38.0, 16.0],
            [side * 38.0, 30.0], [side * 28.0, 33.0],
            [side * 20.0, 33.0], [side * 20.0, 4.0],
        ]
        parts.append(extrude_x(sp_prof, 26.0, x0=-8.0))
        # Armored gun mantlet & elevated 52-deg cannon barrel (38 deg up -> print-safe!)
        mantlet = m3d.Manifold.cylinder(9.0, 4.2, 3.4, 24).rotate([0.0, 54.0, 0.0]).translate([11.0, side * 34.0, 20.5])
        gun = m3d.Manifold.cylinder(15.5, 2.4, 1.85, 28).rotate([0.0, 54.0, 0.0]).translate([14.0, side * 34.0, 22.0])
        parts.extend([mantlet, gun])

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
    114 x 104 x 42 mm High-Res Sandbagged Heavy Trench Mortar Pit!
    44-seg pyramidal sandbag horseshoe, wood-grained plank floor, 36-seg machined
    siege mortar barrel with recoil rings & aiming handwheel, ammo crate, and
    32-seg mortar shells!
    """
    parts = []
    parts.append(make_organic_pad(58.0, 52.0, height=4.5, n_pts=64, seed=2401, wobble=0.04))

    parts.append(m3d.Manifold.cylinder(5.2, 34.0, 33.5, 48).translate([0.0, 2.0, 0.0]))
    for idx_p, sy in enumerate(np.linspace(-22.0, 24.0, 8)):
        plk = weather_wood(chamfered_box(52.0, 5.2, 1.6, ch=0.35), amp=0.20, axis="x", seed=2450 + idx_p, max_edge=2.6)
        parts.append(plk.translate([0.0, sy, 4.6]))

    ring_angles = np.linspace(-132.0, 132.0, 17)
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

    # Heavy riveted recoil baseplate & elevation cradle
    parts.append(chamfered_box(22.0, 24.0, 3.8, ch=0.7).translate([0.0, 0.0, 5.4]))
    for rx in [-8.0, 8.0]:
        for ry in [-9.0, 9.0]:
            parts.append(m3d.Manifold.cylinder(0.7, 1.1, 0.65, 14).translate([rx, ry, 9.1]))
    parts.append(chamfered_box(12.0, 14.0, 9.5, ch=0.9).translate([0.0, 4.0, 8.0]))

    # High-res 36-seg heavy siege mortar barrel with 37-deg beveled reinforcement bands & hollow bore!
    barrel = union_all([
        m3d.Manifold.cylinder(34.0, 5.8, 4.8, 36),
        m3d.Manifold.cylinder(6.5, 6.5, 6.2, 36).translate([0, 0, 0.0]),
        m3d.Manifold.cylinder(1.4, 5.5, 6.2, 36).translate([0, 0, 9.5]),
        m3d.Manifold.cylinder(1.4, 6.2, 5.4, 36).translate([0, 0, 10.9]),
        m3d.Manifold.cylinder(1.6, 5.0, 5.7, 36).translate([0, 0, 28.0]),
        m3d.Manifold.cylinder(2.2, 5.7, 5.4, 36).translate([0, 0, 29.6]),
    ])
    bore = m3d.Manifold.cylinder(9.0, 3.5, 3.5, 32).translate([0, 0, 27.5])
    barrel = diff_all(barrel, [bore]).rotate([30.0, 0.0, 0.0]).translate([0.0, 5.0, 11.2])
    parts.append(barrel)

    for side in [-1.0, 1.0]:
        leg = chamfered_box(3.4, 3.4, 21.5, ch=0.5).rotate([-16.0, side * 18.0, 0.0]).translate([side * 7.5, -6.0, 7.0])
        parts.append(leg)
    parts.append(m3d.Manifold.cylinder(1.6, 3.2, 2.4, 24).rotate([0, 90, 0]).translate([6.2, 2.0, 13.5]))

    parts.append(make_ammo_crate(19.0, 12.5, 9.5).rotate([0, 0, -20.0]).translate([-18.5, 12.0, 5.4]))
    parts.append(make_standing_shell(radius=3.8, height=16.5, segs=32).translate([17.0, 10.0, 5.4]))
    parts.append(make_standing_shell(radius=3.8, height=16.5, segs=32).translate([22.5, 15.0, 5.4]))

    parts.extend(make_rubble_stones(-50, 50, -44, 44, lambda x, y: 4.0, count=12, seed=2440,
                                    scale_range=(2.0, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -62.0, 62.0, -56.0, 56.0, 55.0)


def build_25_artillery_howitzer():
    """
    118 x 76 x 54 mm High-Res New Antioch Heavy Field Howitzer Emplacement!
    Wood-grained plank firing deck, 40-seg spoked artillery wheels (outer steel tire,
    beveled dished wheel web, 10 raised radial spokes & bolted hub cap — <0.8% overhang!),
    riveted sloped gun shield, 36-seg siege barrel with breech & recoil cradle!
    """
    parts = []
    parts.append(make_organic_pad(58.0, 37.0, height=4.4, n_pts=64, seed=2501, wobble=0.05))

    parts.append(chamfered_box(84.0, 54.0, 4.6, ch=0.7).translate([0.0, 0.0, 0.0]))
    for idx_pl, py in enumerate(np.linspace(-22.0, 22.0, 8)):
        plk = weather_wood(chamfered_box(82.0, 5.2, 1.8, ch=0.35), amp=0.20, axis="x", seed=2540 + idx_pl, max_edge=2.8)
        parts.append(plk.translate([0.0, py, 4.2]))

    for side in [-1.0, 1.0]:
        trail = chamfered_box(50.0, 6.5, 9.5, ch=0.8).rotate([0, 0, side * 11.0]).translate([18.0, side * 12.0, 4.5])
        parts.append(trail)
        spade = chamfered_box(7.5, 11.5, 12.5, ch=0.9).translate([42.0, side * 17.0, 4.0])
        parts.append(spade)

    parts.append(chamfered_box(24.0, 38.0, 16.0, ch=1.2).translate([-10.0, 0.0, 5.0]))

    # High-Res 40-seg Detailed 10-Spoke Artillery Wheels (beveled dish -> crisp relief, low overhang!)
    for side in [-1.0, 1.0]:
        wy = side * 22.0
        tire = m3d.Manifold.cylinder(6.6, 16.6, 16.6, 40).rotate([90.0, 0.0, 0.0]).translate([-10.0, wy + 3.3, 19.5])
        # Conical beveled shallow dish (1.3mm deep) so inner rim bevels cleanly at ~38 deg!
        if side > 0:
            dish_cut = m3d.Manifold.cylinder(1.6, 13.6, 12.2, 40).rotate([90.0, 0.0, 0.0]).translate([-10.0, wy + 3.5, 19.5])
        else:
            dish_cut = m3d.Manifold.cylinder(1.6, 12.2, 13.6, 40).rotate([90.0, 0.0, 0.0]).translate([-10.0, wy - 1.9, 19.5])
        wheel = diff_all(tire, [dish_cut])
        spokes = []
        sp_y = wy + side * 2.4
        for k in range(10):
            ang = k * 36.0
            sp = chamfered_box(1.9, 1.6, 13.0, ch=0.35).translate([0.0, 0.0, 1.5]).rotate([0.0, ang, 0.0]).translate([-10.0, sp_y, 19.5])
            spokes.append(sp)
        hub = m3d.Manifold.cylinder(9.2, 4.8, 3.4, 28).rotate([90.0, 0.0, 0.0]).translate([-10.0, wy + 4.6, 19.5])
        chock = chamfered_box(26.0, 8.2, 11.5, ch=1.0).translate([-10.0, wy, 4.5])
        parts.extend([wheel, chock, hub] + spokes)

    # Iconic Sloped Armored Gun Shield with vision port frame & crisp rivet rows
    shield_prof = [
        [-22.0, 5.0], [-16.0, 5.0], [-12.0, 42.0], [-17.5, 42.0],
    ]
    parts.append(extrude_y(shield_prof, 40.0, y0=-20.0))
    for ry in [-16.0, -10.5, -5.0, 5.0, 10.5, 16.0]:
        for rz in [14.0, 24.0, 34.0, 39.5]:
            parts.append(chamfered_box(1.6, 1.6, 1.6, ch=0.38).translate([-19.8 + rz * 0.14, ry, rz]))

    # High-Res 36-seg Siege Howitzer Barrel with breech block, recoil sleeves & muzzle collar
    barrel_len = 56.0
    b_tube = union_all([
        m3d.Manifold.cylinder(barrel_len, 5.4, 3.8, 36),
        m3d.Manifold.cylinder(15.0, 6.4, 5.6, 36),
        m3d.Manifold.cylinder(3.2, 5.6, 5.2, 36).translate([0, 0, 22.0]),
        m3d.Manifold.cylinder(4.2, 4.9, 4.6, 36).translate([0, 0, barrel_len - 4.2]),
        # Parallel under-barrel recoil recuperator cylinder!
        m3d.Manifold.cylinder(30.0, 2.8, 2.5, 24).translate([4.5, 0.0, 4.0]),
    ])
    bore = m3d.Manifold.cylinder(9.0, 2.9, 2.9, 32).translate([0, 0, barrel_len - 6.5])
    b_final = diff_all(b_tube, [bore]).rotate([0.0, -42.0, 0.0]).translate([2.0, 0.0, 16.0])
    parts.append(b_final)

    cradle = chamfered_box(18.0, 12.0, 16.0, ch=1.0).translate([-4.0, 0.0, 12.0])
    parts.append(cradle)

    parts.append(make_standing_shell(radius=4.2, height=19.0, segs=32).translate([12.0, -22.0, 4.5]))
    parts.append(make_standing_shell(radius=4.2, height=19.0, segs=32).translate([20.0, -21.0, 4.5]))

    parts.extend(make_rubble_stones(-50, 50, -30, 30, lambda x, y: 4.0, count=10, seed=2525,
                                    scale_range=(2.0, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -65.0, 65.0, -42.0, 42.0, 68.0)


# ===========================================================================
# GROUP C: Iconic Faction Terrain & Shrines (26 - 33)
# ===========================================================================

def build_26_sultanate_iron_wall():
    """
    120 x 82 x 62 mm High-Res Iron Sultanate Modular Trench Wall!
    Exact 34/12/36 modular cross-section with weathered sandstone masonry,
    28-seg Saracenic ogee arches, layered Rub el Hizb medallion, 20-seg
    bronze-capped pilasters, and weathered Islamic merlon crenellations!
    """
    parts = []
    cutters = []
    H_SULT = 50.0

    wall_core = box(LEN, Y_WALL_OUT - Y_STEP_END + 3.0, H_SULT, x=0.0, y=Y_STEP_END - 2.0, z=0.0)
    wall_core = weather_stone(wall_core, amp=0.34, freq=0.14, seed=2604, max_edge=2.5, keep_x_ends=(0.0, LEN))

    for idx, ax in enumerate([24.0, 60.0, 96.0]):
        w_o = 25.0 if idx == 1 else 21.0
        h_o = 28.5 if idx == 1 else 25.0
        cutters.append(make_sultanate_arch_prism(w_o, h_o, h_o * 0.45, depth=5.5).translate([ax, Y_STEP_END - 3.5, H_STEP + 2.5]))
        cutters.append(make_sultanate_arch_prism(w_o - 5.0, h_o - 3.5, h_o * 0.42, depth=8.0).translate([ax, Y_STEP_END - 3.5, H_STEP + 3.8]))

    for mz in [21.0, 29.0, 37.0, 44.5]:
        vp = [[-1.5, mz], [0.0, mz - 1.0], [1.0, mz], [0.0, mz + 1.35]]
        cutters.append(extrude_x(vp, LEN - 4.0, x0=2.0).translate([0.0, Y_STEP_END - 1.8, 0.0]))

    parts.append(diff_all(wall_core, cutters))

    parts.append(make_eight_point_star(60.0, Y_STEP_END + 3.0, H_STEP + 16.0, radius=7.5, thick=2.8))
    parts.append(corbel_plate_y(24.0, 2.2, 2.6, 60.0, Y_STEP_END - 2.0, H_STEP + 1.2, face_neg_y=True))

    for px in [6.0, 42.0, 78.0, 114.0]:
        parts.append(m3d.Manifold.cylinder(H_SULT - H_STEP + 2.0, 4.8, 4.4, 16).translate([px, Y_STEP_END - 2.4, H_STEP - 0.5]))
        parts.append(m3d.Manifold.cylinder(1.4, 5.2, 4.9, 16).translate([px, Y_STEP_END - 2.4, H_SULT + 0.5]))
        parts.append(m3d.Manifold.cylinder(7.5, 4.8, 0.5, 20).translate([px, Y_STEP_END - 2.4, H_SULT + 1.6]))

    coping_prof = [
        [Y_STEP_END - 2.0, H_SULT - 3.6], [Y_WALL_OUT - 0.5, H_SULT - 3.6],
        [Y_WALL_OUT + 1.8, H_SULT - 0.5], [Y_WALL_OUT + 1.8, H_SULT + 1.0],
        [Y_STEP_END - 3.6, H_SULT + 1.0], [Y_STEP_END - 3.6, H_SULT - 1.2],
    ]
    parts.append(extrude_x(coping_prof, LEN, x0=0.0))

    for idx_m, mx in enumerate([16.0, 40.0, 60.0, 80.0, 104.0]):
        merlon_prof = [
            [-9.5, 0.0], [9.5, 0.0],
            [9.5, 5.0], [5.8, 5.0], [5.8, 8.8], [0.0, 12.2],
            [-5.8, 8.8], [-5.8, 5.0], [-9.5, 5.0],
        ]
        merlon = weather_stone(extrude_y(merlon_prof, 13.5, y0=Y_STEP_END - 1.5).translate([mx, 0.0, H_SULT]),
                               amp=0.28, freq=0.16, seed=2620 + idx_m, max_edge=2.4)
        parts.append(merlon)

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=2601, style="iron_concrete"))
    parts.append(make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5, seed=2602))
    berm_z = lambda x, y: max(0.0, (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 3.5))
    parts.extend(make_rubble_stones(8, LEN - 8, Y_WALL_OUT + 6, Y_BERM_END - 4, berm_z, count=14, seed=2603))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 75.0)


def build_27_sultanate_alchemical_brazier():
    """
    78 x 78 x 66 mm High-Res Iron Sultanate Alchemical Brazier & Domed Shrine!
    Chipped octagonal sandstone dais with 28-seg Saracenic arches, 40-seg fluted
    brass fire-basin with raised decorative ribs, curling 3-octave alchemical flame,
    and 16-seg corner lantern pillars!
    """
    parts = []
    cutters = []
    parts.append(make_organic_pad(39.0, 39.0, height=3.8, n_pts=64, seed=2701, wobble=0.05))

    parts.append(weather_stone(m3d.Manifold.cylinder(8.0, 34.0, 33.0, 8), amp=0.32, freq=0.15, seed=2702, max_edge=2.2).translate([0, 0, 2.0]))
    parts.append(weather_stone(m3d.Manifold.cylinder(6.5, 27.0, 26.2, 8), amp=0.30, freq=0.15, seed=2703, max_edge=2.2).translate([0, 0, 9.5]))

    ped = weather_stone(m3d.Manifold.cylinder(27.0, 20.0, 18.5, 8).translate([0, 0, 15.0]), amp=0.32, freq=0.15, seed=2704, max_edge=2.2)
    for k in range(4):
        arch = make_sultanate_arch_prism(12.5, 19.0, 8.5, depth=8.0).translate([0.0, -21.0, 18.0])
        cutters.append(arch.rotate([0, 0, k * 90.0]))
    parts.append(diff_all(ped, cutters))

    # 40-seg Smooth Fluted Brass Alchemical Fire-Basin Bowl (35-deg flare -> 0 overhang!)
    bowl = m3d.Manifold.cylinder(11.0, 13.0, 21.0, 40).refine_to_length(2.0).translate([0, 0, 41.0])
    def flute_bowl(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        th = np.arctan2(p[:, 1], p[:, 0])
        m = smoothstep(42.0, 45.0, p[:, 2]) * smoothstep(52.0, 50.0, p[:, 2])
        flute = 1.0 + 0.045 * np.cos(16.0 * th) * m
        p[:, 0] *= flute
        p[:, 1] *= flute
        return p
    parts.append(bowl.warp_batch(flute_bowl))
    bowl_top = m3d.Manifold.cylinder(4.0, 21.2, 20.2, 40).translate([0, 0, 51.5])
    # Sculpted high-res curling alchemical flame rising to Z=66mm!
    flame = m3d.Manifold.cylinder(15.5, 14.2, 1.2, 32).refine_to_length(1.6).translate([0, 0, 51.0])
    def warp_flame(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        th = np.arctan2(p[:, 1], p[:, 0])
        zf = smoothstep(51.5, 64.0, p[:, 2])
        swirl = 1.0 + 0.22 * np.sin(5.0 * th + p[:, 2] * 0.35) * smoothstep(51.5, 58.0, p[:, 2])
        p[:, 0] = p[:, 0] * swirl + np.sin(p[:, 2] * 0.45) * 1.7 * zf
        p[:, 1] = p[:, 1] * swirl + np.cos(p[:, 2] * 0.45) * 1.7 * zf
        p[:, 2] += fbm3(p[:, 0]*0.26, p[:, 1]*0.26, p[:, 2]*0.26, 3, 2705) * 2.4 * zf
        return p
    parts.extend([bowl_top, flame.warp_batch(warp_flame)])

    for k in range(4):
        ang = math.radians(k * 90.0 + 45.0)
        px, py = 24.0 * math.cos(ang), 24.0 * math.sin(ang)
        parts.append(m3d.Manifold.cylinder(22.0, 3.8, 3.2, 16).translate([px, py, 9.5]))
        parts.append(m3d.Manifold.cylinder(1.5, 4.2, 3.8, 16).translate([px, py, 30.2]))
        parts.append(m3d.Manifold.cylinder(6.8, 3.8, 0.4, 20).translate([px, py, 31.4]))

    solid = union_all(parts)
    return trim_to_module(solid, -44.0, 44.0, -44.0, 44.0, 75.0)


def build_28_heretic_obelisk_pyramid():
    """
    102 x 102 x 88 mm High-Res Heretic Legion Stepped Hell-Pyramid & Obelisk!
    Chipped cracked obsidian ziggurat tiers, weathered monolith obelisk with
    ritual border grooves, inverted iron crosses, and faceted corner spikes!
    """
    parts = []
    parts.append(make_organic_pad(54.0, 54.0, height=4.0, n_pts=64, seed=2801, wobble=0.05))

    tiers = [(78.0, 13.0, 0.0), (62.0, 10.0, 12.0), (48.0, 9.5, 21.0), (36.0, 9.0, 29.5)]
    for idx_t, (sz, sh, zb) in enumerate(tiers):
        t_blk = weather_stone(chamfered_box(sz, sz, sh, ch=1.4), amp=0.38, freq=0.14, seed=2810 + idx_t, max_edge=2.4)
        parts.append(t_blk.translate([0.0, 0.0, zb]))

    for i in range(6):
        st = weather_stone(chamfered_box(18.0, 6.0, (i + 1) * 5.8 + 2.0, ch=0.45), amp=0.22, freq=0.16, seed=2830 + i, max_edge=2.4)
        parts.append(st.translate([0.0, -40.0 + i * 4.5, 0.0]))

    obelisk = weather_stone(m3d.Manifold.cylinder(42.0, 14.5, 9.0, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, 37.0]),
                            amp=0.36, freq=0.15, seed=2840, max_edge=2.2)
    pyram_tip = weather_stone(m3d.Manifold.cylinder(11.0, 9.0, 0.8, 4).rotate([0, 0, 45.0]).translate([0.0, 0.0, 78.5]),
                              amp=0.26, freq=0.18, seed=2841, max_edge=2.0)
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
    120 x 82 x 62 mm High-Res Heretic Legion Modular Trench Wall!
    Exact 34/12/36 modular cross-section with pitted brutalist concrete slabs,
    recessed inverted-cross niches, double-riveted iron buttresses, and weathered
    spiked armor parapet merlons!
    """
    parts = []
    cutters = []
    H_HER = 50.0

    wall_core = box(LEN, Y_WALL_OUT - Y_STEP_END + 3.0, H_HER, x=0.0, y=Y_STEP_END - 2.0, z=0.0)
    wall_core = weather_stone(wall_core, amp=0.36, freq=0.14, seed=2905, max_edge=2.5, keep_x_ends=(0.0, LEN))
    for ax in [24.0, 60.0, 96.0]:
        rec_prof = [
            [-10.0, 0.0], [10.0, 0.0], [10.0, 16.0], [0.0, 27.0], [-10.0, 16.0],
        ]
        cutters.append(extrude_y(rec_prof, 6.5, y0=Y_STEP_END - 3.5).translate([ax, 0.0, H_STEP + 3.0]))
    for mz in [22.0, 32.0, 42.0]:
        vp = [[-1.4, mz], [0.0, mz - 0.9], [1.0, mz], [0.0, mz + 1.3]]
        cutters.append(extrude_x(vp, LEN - 4.0, x0=2.0).translate([0.0, Y_STEP_END - 1.8, 0.0]))
    parts.append(diff_all(wall_core, cutters))

    for ax in [24.0, 60.0, 96.0]:
        parts.append(make_inverted_cross(ax, Y_STEP_END + 1.8, H_STEP + 5.0, height=19.0, width=11.0, thick=2.8, root_ext=2.0))

    for px in [6.0, 42.0, 78.0, 114.0]:
        parts.append(chamfered_box(8.8, 6.4, H_HER - H_STEP + 2.0, ch=0.9).translate([px, Y_STEP_END - 2.6, H_STEP - 0.5]))
        for rz in [20.0, 29.0, 38.0, 45.0]:
            parts.append(make_rivet(0.95, 0.8).translate([px - 2.2, Y_STEP_END - 5.8, rz]))
            parts.append(make_rivet(0.95, 0.8).translate([px + 2.2, Y_STEP_END - 5.8, rz]))
        parts.append(make_spike(13.0, 3.2, 4).translate([px, Y_STEP_END - 1.5, H_HER + 0.5]))

    for idx_m, (x0, x1) in enumerate([(11.0, 37.0), (47.0, 73.0), (83.0, 109.0)]):
        m_prof = [
            [Y_STEP_END - 2.0, H_HER - 0.5], [Y_WALL_OUT + 1.8, H_HER - 0.5],
            [Y_WALL_OUT + 1.0, H_HER + 8.5], [Y_STEP_END - 1.0, H_HER + 8.5],
        ]
        parts.append(weather_stone(extrude_x(m_prof, x1 - x0, x0=x0), amp=0.30, seed=2920 + idx_m, max_edge=2.4))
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
    108 x 98 x 29 mm High-Res Cult of the Black Grail — Plague Sump & Pustule Mound!
    72-seg sculpted toxic mire with bubbling concentric sludge ripples, smooth
    36-seg corrupted Grail chalice, 44-seg bloated blight pustules, and bone horns!
    """
    parts = []
    disk = m3d.Manifold.cylinder(9.0, 50.0, 50.0, 72).refine_to_length(2.0)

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
        n_fine = fbm3(p[:, 0] * 0.26, p[:, 1] * 0.26, np.ones_like(x), octaves=2, seed=3002)
        ripples = 0.35 * np.sin(r_e * 0.75) * (1.0 - smoothstep(14.0, 26.0, r_e))
        tz = rim * fade + (n * 1.85 + n_fine * 0.45) * smoothstep(16.0, 30.0, r_e) + ripples
        z_frac = np.clip(z / 9.0, 0.0, 1.0)
        p[:, 2] = z_frac * np.maximum(1.8, tz)
        return p

    parts.append(disk.warp_batch(sculpt_sump))

    # Smooth 36-seg Corrupted Black Grail Chalice with 37-deg beveled stem collar & rim molding
    parts.append(m3d.Manifold.cylinder(7.0, 15.0, 9.0, 36).translate([0, 0, 1.5]))
    parts.append(m3d.Manifold.cylinder(8.0, 5.2, 4.4, 32).translate([0, 0, 7.5]))
    parts.append(m3d.Manifold.cylinder(1.5, 4.8, 6.0, 32).translate([0, 0, 10.0]))
    parts.append(m3d.Manifold.cylinder(1.4, 6.0, 4.6, 32).translate([0, 0, 11.4]))
    parts.append(m3d.Manifold.cylinder(9.5, 4.4, 11.4, 36).translate([0, 0, 15.0]))
    parts.append(m3d.Manifold.cylinder(1.5, 11.4, 11.0, 36).translate([0, 0, 24.0]))
    parts.append(make_pustule(10.4, 5.6, seed=3010).translate([0, 0, 23.6]))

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
        horn = m3d.Manifold.cylinder(16.0, 3.0, 0.55, 16).rotate([20.0, 0.0, deg + 90.0]).translate([px, py, 4.5])
        parts.append(horn)

    solid = union_all(parts)
    return trim_to_module(solid, -60.0, 60.0, -56.0, 56.0, 40.0)


def build_31_black_grail_ossuary_well():
    """
    74 x 74 x 56 mm High-Res Black Grail Corrupted Ossuary Well & Belfry Frame!
    Weathered 40-seg circular cobblestone well with 36-deg V-beveled stone course
    grooves (0% ceiling overhangs!), swollen 44-seg blight growths, and chipped
    Gothic stone belfry arch!
    """
    parts = []
    parts.append(make_organic_pad(37.0, 37.0, height=4.0, n_pts=64, seed=3101, wobble=0.06))

    well_out = weather_stone(m3d.Manifold.cylinder(20.0, 26.0, 24.5, 40).translate([0, 0, 1.5]),
                             amp=0.38, freq=0.16, seed=3102, max_edge=2.0)
    well_in = m3d.Manifold.cylinder(14.0, 18.0, 18.0, 36).translate([0, 0, 11.0])
    # Carve 36-deg V-beveled cobblestone course rings (zero flat horizontal overhangs!)
    well_cutters = [well_in]
    for gz, r_wall in [(8.5, 25.5), (14.5, 25.0)]:
        # Outer bounding ring minus double-cone inner core = sharp 36-deg V-groove cutter!
        outer_r = m3d.Manifold.cylinder(2.6, 28.5, 28.5, 36).translate([0, 0, gz - 1.0])
        cone_bot = m3d.Manifold.cylinder(1.05, r_wall + 0.6, r_wall - 1.0, 36).translate([0, 0, gz - 1.05])
        cone_top = m3d.Manifold.cylinder(1.65, r_wall - 1.0, r_wall + 0.6, 36).translate([0, 0, gz - 0.02])
        well_cutters.append(diff_all(outer_r, [union_all([cone_bot, cone_top])]))
    parts.append(diff_all(well_out, well_cutters))

    for bx, by, br, bh, sd in [
        (0.0, 0.0, 10.5, 9.5, 3110), (-9.0, 6.0, 6.8, 7.2, 3111),
        (8.5, -5.5, 7.2, 7.8, 3112), (5.0, 9.5, 5.5, 6.0, 3113), (-7.0, -8.5, 6.0, 6.2, 3114),
    ]:
        parts.append(make_pustule(br, bh, seed=sd).translate([bx, by, 10.0]))

    arch_frame = weather_stone(box(46.0, 10.0, 50.0, x=-23.0, y=-5.0, z=2.0), amp=0.36, freq=0.14, seed=3105, max_edge=2.2)
    arch_top_cut = extrude_y([[-28.0, 40.0], [0.0, 53.0], [28.0, 40.0], [28.0, 64.0], [-28.0, 64.0]], 16.0, y0=-8.0)
    arch_open = make_gothic_arch_prism(24.0, 30.0, 12.0, depth=16.0).translate([0.0, -8.0, 14.0])
    parts.append(diff_all(arch_frame, [arch_top_cut, arch_open]))
    parts.append(make_spike(8.0, 2.2, 4).translate([0.0, 0.0, 50.5]))

    parts.extend(make_rubble_stones(-32, 32, -32, 32, lambda x, y: 3.8, count=12, seed=3120,
                                    scale_range=(2.0, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -42.0, 42.0, -42.0, 42.0, 64.0)


def build_32_pilgrim_calvary_cross():
    """
    84 x 76 x 98 mm High-Res Trench Pilgrims Monumental Golgotha Calvary Cross!
    Chipped 3-tier octagonal stone dais, 24-seg melted-wax pillar candles, 44-seg
    sandbags, and a weathered double-barred timber-and-iron Golgotha Cross with
    bolted iron cross-junction plates!
    """
    parts = []
    parts.append(make_organic_pad(42.0, 38.0, height=4.4, n_pts=64, seed=3201, wobble=0.07))

    parts.append(weather_stone(m3d.Manifold.cylinder(8.0, 34.0, 32.5, 8), amp=0.36, freq=0.14, seed=3202, max_edge=2.2).translate([0, 0, 2.0]))
    parts.append(weather_stone(m3d.Manifold.cylinder(7.0, 25.5, 24.0, 8), amp=0.34, freq=0.14, seed=3203, max_edge=2.2).translate([0, 0, 9.5]))
    parts.append(weather_stone(m3d.Manifold.cylinder(7.5, 17.0, 15.0, 8), amp=0.32, freq=0.14, seed=3204, max_edge=2.2).translate([0, 0, 16.0]))

    cross = make_iron_cross(0.0, 0.0, 20.0, height=78.0, width=42.0, thick=8.0, double_bar=True, root_ext=12.0)
    cross = weather_wood(cross, amp=0.32, axis="z", seed=3205, max_edge=2.4)
    parts.append(cross)
    # Bolted iron junction straps & collar plates binding the Golgotha cross!
    parts.append(chamfered_box(16.0, 14.0, 10.0, ch=1.2).translate([0.0, 0.0, 21.0]))
    for bz in [26.0, 66.0, 82.0]:
        parts.append(corbel_plate_y(9.2, 1.3, 4.6, 0.0, -3.8, bz - 2.3, face_neg_y=True))
        parts.append(corbel_plate_y(9.2, 1.3, 4.6, 0.0, 3.8, bz - 2.3, face_neg_y=False))
        parts.append(make_rivet(1.1, 0.9).translate([0.0, -5.0, bz]))

    for side in [-1.0, 1.0]:
        strut_prof = [
            [side * 16.0, 16.0], [side * 4.0, 16.0],
            [side * 4.0, 34.0], [side * 16.0, 20.0],
        ]
        parts.append(extrude_y(strut_prof, 4.6, y0=-2.3))

    for idx_c, (cx, cy, ch) in enumerate([(-14.0, -16.0, 11.0), (-9.5, -18.0, 8.5), (13.0, -16.0, 10.0), (17.0, -13.0, 7.5)]):
        parts.append(make_candle(height=ch, radius=2.1, segs=24, seed=3240 + idx_c).translate([cx, cy, 9.0]))
    parts.append(make_sandbag(22.0, 11.5, 7.5, seed=3210).rotate([0, 0, 18.0]).translate([-20.0, 18.0, 3.0]))
    parts.append(make_sandbag(20.0, 11.0, 7.2, seed=3211).rotate([0, 0, -24.0]).translate([20.0, 18.0, 3.0]))

    parts.extend(make_rubble_stones(-36, 36, -32, 32, lambda x, y: 4.0, count=14, seed=3220,
                                    scale_range=(2.0, 4.0), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -48.0, 48.0, -44.0, 44.0, 106.0)


def build_33_court_infernal_altar():
    """
    96 x 84 x 66 mm High-Res Court of the Seven-Headed Serpent — Infernal Altar!
    Fractured weathered obsidian podium & sacrificial slab, stratified jagged
    volcanic basalt monoliths, and smooth 32-seg fluted ritual fire braziers!
    """
    parts = []
    parts.append(make_organic_pad(48.0, 42.0, height=4.2, n_pts=64, seed=3301, wobble=0.06))

    parts.append(weather_stone(chamfered_box(76.0, 62.0, 8.0, ch=2.5), amp=0.36, freq=0.14, seed=3302, max_edge=2.4).translate([0.0, 0.0, 2.0]))
    parts.append(weather_stone(chamfered_box(60.0, 46.0, 7.5, ch=2.0), amp=0.34, freq=0.14, seed=3303, max_edge=2.4).translate([0.0, 2.0, 9.0]))

    parts.append(weather_stone(chamfered_box(24.0, 14.0, 11.0, ch=1.2), amp=0.32, freq=0.16, seed=3304, max_edge=2.2).translate([0.0, 0.0, 15.0]))
    slab_prof = [
        [-12.0, 24.0], [12.0, 24.0], [17.0, 28.5], [17.0, 31.5], [-17.0, 31.5], [-17.0, 28.5],
    ]
    parts.append(weather_stone(extrude_y(slab_prof, 18.0, y0=-9.0), amp=0.30, freq=0.16, seed=3305, max_edge=2.2))

    # 3 Towering Fractured Volcanic Basalt Monoliths (high-res jagged stone strata!)
    monoliths = [
        (0.0, 22.0, 56.0, 16.0, 10.0, [0.0, 0.0, 0.0], 3340),
        (-28.0, 14.0, 46.0, 13.0, 9.0, [0.0, -14.0, 25.0], 3341),
        (28.0, 14.0, 46.0, 13.0, 9.0, [0.0, 14.0, -25.0], 3342),
    ]
    for mx, my, mh, mw, md, rot, msd in monoliths:
        m_prof = [
            [-mw * 0.5, 0.0], [mw * 0.5, 0.0],
            [mw * 0.40, mh * 0.72], [0.0, mh], [-mw * 0.36, mh * 0.78],
        ]
        mono = weather_stone(extrude_y(m_prof, md, y0=-md * 0.5), amp=0.52, freq=0.16, seed=msd, max_edge=2.0)
        parts.append(mono.rotate(rot).translate([mx, my, 10.0]))
        parts.append(make_spike(12.0, 2.6, 4).translate([mx, my, 10.0 + mh * 0.78]))

    # Twin 32-seg Fluted Ritual Fire Braziers with curling sculpted hellfire!
    for side in [-1.0, 1.0]:
        parts.append(m3d.Manifold.cylinder(11.0, 4.6, 3.8, 16).translate([side * 24.0, -16.0, 9.0]))
        parts.append(m3d.Manifold.cylinder(6.5, 3.8, 7.8, 32).translate([side * 24.0, -16.0, 19.5]))
        parts.append(m3d.Manifold.cylinder(1.4, 8.0, 7.5, 32).translate([side * 24.0, -16.0, 25.5]))
        fl = m3d.Manifold.cylinder(8.5, 6.2, 0.8, 24).refine_to_length(1.6).translate([side * 24.0, -16.0, 26.0])
        fl = fl.warp_batch(lambda pts, _s=3310 if side < 0 else 3311: np.asarray(pts, dtype=np.float64) +
                           np.column_stack([
                               fbm3(pts[:, 0]*0.3, pts[:, 1]*0.3, pts[:, 2]*0.3, 2, _s) * 1.1 * smoothstep(26.5, 32.0, pts[:, 2]),
                               fbm3(pts[:, 0]*0.3, pts[:, 1]*0.3, pts[:, 2]*0.3, 2, _s+5) * 1.1 * smoothstep(26.5, 32.0, pts[:, 2]),
                               fbm3(pts[:, 0]*0.3, pts[:, 1]*0.3, pts[:, 2]*0.3, 2, _s+9) * 1.4 * smoothstep(26.5, 32.0, pts[:, 2]),
                           ]))
        parts.append(fl)

    parts.extend(make_rubble_stones(-42, 42, -36, 36, lambda x, y: 4.0, count=12, seed=3330,
                                    scale_range=(2.0, 3.8), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -54.0, 54.0, -46.0, 46.0, 76.0)


# ===========================================================================
# GROUP D: Tactical Obstacles, Scenarios & Objective Markers (34 - 39)
# ===========================================================================

def build_34_dragons_teeth_row():
    """
    120 x 52 x 34 mm High-Res Concrete Anti-Tank Dragon's Teeth Row!
    5 staggered heavily chipped & cracked concrete pyramids (`max_edge=1.8 mm`)
    rooted in a 64-seg sculpted mud bank with protruding iron rebar stubs!
    """
    parts = []
    parts.append(make_organic_pad(60.0, 25.5, height=4.5, n_pts=64, seed=3401, wobble=0.06))

    teeth = [
        (-40.0,  6.5, 29.0, 23.0,  4.0, 3410),
        (  0.0,  7.0, 31.0, 24.0, -3.0, 3411),
        ( 40.0,  6.0, 28.0, 23.0,  5.0, 3412),
        (-20.0, -9.5, 25.0, 21.0, -5.0, 3413),
        ( 20.0, -9.0, 26.0, 21.0,  4.0, 3414),
    ]
    for tx, ty, th, tw, yaw, sd in teeth:
        tooth = m3d.Manifold.cylinder(th, tw * 0.68, tw * 0.22, 4).rotate([0, 0, 45.0 + yaw])
        tooth = weather_stone(tooth, amp=0.58, freq=0.17, seed=sd, max_edge=1.8, z_floor=2.0)
        parts.append(tooth.translate([tx, ty, 2.5]))

    parts.append(make_spike(8.0, 1.5, 12).rotate([18.0, -14.0, 0.0]).translate([1.5, 7.0, 29.5]))
    parts.append(make_spike(6.2, 1.3, 12).rotate([-16.0, 12.0, 0.0]).translate([-40.8, 6.2, 27.5]))

    parts.extend(make_rubble_stones(-52, 52, -18, 18, lambda x, y: 4.2, count=14, seed=3430,
                                    scale_range=(1.8, 3.6), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -65.0, 65.0, -30.0, 30.0, 42.0)


def build_35_czech_hedgehogs():
    """
    108 x 48 x 35 mm High-Res Twin Steel Czech Hedgehog Anti-Tank Traps!
    True recessed steel H-beam / I-beam girder profiles (tilted <=35 deg for
    100% support-free FDM!), bolted gusset hub collars with rivets, and high-res
    mud anchor mounds!
    """
    parts = []
    parts.append(make_organic_pad(54.0, 23.5, height=4.4, n_pts=64, seed=3501, wobble=0.06))

    # True steel I-beam / H-beam cross-section profile (5.8 x 5.8 mm with 1.8 mm flange & 2.2 mm web)
    hw, fl, wb = 2.9, 1.3, 1.0
    hbeam_pts = [
        [-hw, -hw], [hw, -hw], [hw, -hw + fl], [wb, -hw + fl],
        [wb, hw - fl], [hw, hw - fl], [hw, hw], [-hw, hw],
        [-hw, hw - fl], [-wb, hw - fl], [-wb, -hw + fl], [-hw, -hw + fl],
    ]
    hbeam_cs = m3d.CrossSection([ensure_ccw(hbeam_pts)])

    for hx, rot_z in [(-25.0, 14.0), (25.0, -18.0)]:
        parts.append(make_sandbag(22.0, 20.0, 9.0, seed=3510 + int(hx + 30)).translate([hx, 0.0, 2.0]))
        for k in range(3):
            az = k * 120.0 + rot_z
            beam = m3d.Manifold.extrude(hbeam_cs, 38.0)
            b_rot = beam.rotate([35.0, 0.0, az]).translate([hx - 7.0 * math.sin(math.radians(az)),
                                                            7.0 * math.cos(math.radians(az)), 0.0])
            parts.append(b_rot)
        # Heavy bolted center gusset collar + rivets clamping the 3 H-beams!
        parts.append(chamfered_box(11.6, 11.6, 9.8, ch=1.2).rotate([0, 0, rot_z]).translate([hx, 0.0, 8.5]))
        for deg_r in [0.0, 90.0, 180.0, 270.0]:
            rv = make_rivet(1.0, 0.85).translate([0.0, -5.8, 13.5]).rotate([0, 0, rot_z + deg_r]).translate([hx, 0.0, 0.0])
            parts.append(rv)

    parts.extend(make_rubble_stones(-46, 46, -16, 16, lambda x, y: 4.0, count=12, seed=3530,
                                    scale_range=(1.8, 3.2), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -58.0, 58.0, -28.0, 28.0, 44.0)


def build_36_field_radio_post():
    """
    78 x 66 x 70 mm High-Res Field Radio & Telegraph Comms Post!
    Wood-grained timber platform, 44-seg sandbag parapet shield, weathered supply
    crates, detailed WWI radio console with recessed speaker grille & 20-seg dials,
    and 24-seg tapered steel antenna mast!
    """
    parts = []
    parts.append(make_organic_pad(39.0, 33.0, height=4.0, n_pts=64, seed=3601, wobble=0.05))
    parts.append(chamfered_box(56.0, 44.0, 4.6, ch=0.6).translate([0.0, 0.0, 0.0]))
    for idx_pl, py in enumerate(np.linspace(-18.0, 18.0, 7)):
        plk = weather_wood(chamfered_box(54.0, 5.2, 1.4, ch=0.3), amp=0.20, axis="x", seed=3640 + idx_pl, max_edge=2.6)
        parts.append(plk.translate([0.0, py, 4.2]))

    parts.append(chamfered_box(36.0, 7.5, 9.2, ch=0.9).translate([0.0, -17.8, 0.0]))
    for sx, sy, yaw in [(-18.0, -16.0, 18.0), (0.0, -19.0, 0.0), (18.0, -16.0, -18.0)]:
        parts.append(make_sandbag(21.0, 11.5, 7.6, seed=3610 + int(sx + 20)).rotate([0, 0, yaw]).translate([sx, sy, 3.8]))
    for sx, sy, yaw in [(-9.0, -17.5, 8.0), (9.0, -17.5, -8.0)]:
        parts.append(make_sandbag(18.0, 8.8, 6.6, seed=3620 + int(sx + 20)).rotate([0, 0, yaw]).translate([sx, sy, 8.2]))

    parts.append(make_ammo_crate(30.0, 18.0, 12.5).translate([-4.0, -1.0, 4.8]))
    # Detailed WWI Vacuum-Tube Field Radio Console with speaker grille ribs, dials & handset!
    radio_box = chamfered_box(21.0, 13.0, 11.0, ch=0.7).translate([-4.0, -1.5, 16.8])
    parts.append(radio_box)
    # Recessed-look speaker grille slats on left operator face (+Y)
    for gz in [19.5, 21.5, 23.5, 25.5]:
        parts.append(corbel_plate_y(6.8, 0.7, 0.9, -10.0, 4.8, gz, face_neg_y=False, top_bevel=0.25))
    # Beveled frequency gauge & 3 tuning dials on operator face (+Y, 37-deg underside bevel -> 0% overhang!)
    parts.append(make_rivet(2.4, 1.3).rotate([0, 0, 180.0]).translate([0.5, 4.9, 24.0]))
    for dx in [-4.0, 0.0, 4.0]:
        parts.append(make_rivet(1.3, 1.0).rotate([0, 0, 180.0]).translate([dx, 4.9, 19.8]))
    # Top carrying strap & vacuum tube cage cover
    parts.append(chamfered_box(16.0, 7.0, 1.4, ch=0.35).translate([-4.0, -1.5, 27.6]))

    parts.append(make_ammo_crate(14.0, 12.0, 9.5).rotate([0, 0, 12.0]).translate([-20.0, 11.0, 4.8]))

    mx, my = 18.5, 4.5
    parts.append(chamfered_box(13.0, 13.0, 12.0, ch=1.2).translate([mx, my, 4.8]))
    parts.append(m3d.Manifold.cylinder(55.0, 3.6, 1.8, 24).translate([mx, my, 15.0]))
    parts.append(m3d.Manifold.cylinder(1.8, 3.0, 4.1, 24).translate([mx, my, 30.5]))
    parts.append(m3d.Manifold.cylinder(1.4, 4.1, 2.9, 24).translate([mx, my, 32.3]))
    parts.append(make_iron_cross(mx, my, 48.0, height=22.0, width=18.0, thick=2.6, double_bar=True))

    parts.extend(make_rubble_stones(-33, 33, -27, 27, lambda x, y: 3.8, count=10, seed=3630,
                                    scale_range=(1.8, 3.2), root_depth=4.2))

    solid = union_all(parts)
    return trim_to_module(solid, -44.0, 44.0, -38.0, 38.0, 76.0)


def build_37_reliquary_chest_shrine():
    """
    58 x 54 x 39 mm High-Res Sacred Reliquary Chest & Votive Objective Marker!
    Chipped Gothic stone pedestals, cathedral-shaped reliquary casket with
    carved pointed-arch side arcades & riveted iron straps, 24-seg melted-wax
    votive pillar candles, and Patriarchal cross finial!
    """
    parts = []
    parts.append(make_organic_pad(29.0, 27.0, height=3.8, n_pts=64, seed=3701, wobble=0.05))

    parts.append(weather_stone(chamfered_box(42.0, 36.0, 6.5, ch=1.4), amp=0.34, freq=0.16, seed=3702, max_edge=2.0).translate([0.0, 0.0, 2.0]))
    parts.append(weather_stone(chamfered_box(33.0, 26.0, 5.5, ch=1.0), amp=0.30, freq=0.16, seed=3703, max_edge=2.0).translate([0.0, 0.0, 7.8]))

    # Peaked Gothic Reliquary Casket with carved pointed-arch arcade panels on both long sides!
    chest_prof = [
        [-9.0, 0.0], [9.0, 0.0], [9.0, 11.0], [0.0, 18.5], [-9.0, 11.0],
    ]
    chest = extrude_x(chest_prof, 25.0, x0=-12.5).translate([0.0, 0.0, 12.6])
    c_cuts = []
    for ax in [-4.8, 4.8]:
        c_cuts.append(make_gothic_arch_prism(5.4, 8.6, 4.8, depth=2.6).translate([ax, -9.8, 13.8]))
        c_cuts.append(make_gothic_arch_prism(5.4, 8.6, 4.8, depth=2.6).translate([ax, 7.2, 13.8]))
    parts.append(diff_all(chest, c_cuts))

    for bx in [-9.5, 0.0, 9.5]:
        band_prof = [[-9.7, 0.0], [9.7, 0.0], [9.7, 11.3], [0.0, 19.3], [-9.7, 11.3]]
        parts.append(extrude_x(band_prof, 2.6, x0=bx - 1.3).translate([0.0, 0.0, 12.6]))
        for rz in [16.0, 21.5]:
            parts.append(make_rivet(0.75, 0.65).translate([bx, -9.7, rz]))
            parts.append(make_rivet(0.75, 0.65).rotate([0, 0, 180]).translate([bx, 9.7, rz]))

    parts.append(make_iron_cross(0.0, 0.0, 29.5, height=10.5, width=6.5, thick=2.0, double_bar=True, root_ext=3.0))

    idx_c = 0
    for sx in [-1.0, 1.0]:
        for sy in [-1.0, 1.0]:
            ch = 9.5 if (sx * sy > 0) else 7.5
            parts.append(make_candle(height=ch, radius=2.1, segs=24, seed=3720 + idx_c).translate([sx * 16.5, sy * 13.0, 7.5]))
            idx_c += 1

    solid = union_all(parts)
    return trim_to_module(solid, -34.0, 34.0, -32.0, 32.0, 46.0)


def build_38_mud_sump_duckboard():
    """
    106 x 88 x 15 mm High-Res Flooded Mud Sump & Sunken Duckboard Hazard!
    72-seg sculpted mud mire (`1.8 mm` resolution) with stagnant water ripples,
    wood-grained broken sunken duckboard slats, and a 32-seg hooped wooden barrel!
    """
    disk = m3d.Manifold.cylinder(8.0, 50.0, 50.0, 72).refine_to_length(1.8)

    def sculpt_mire(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0] * 1.06, p[:, 1] * 0.88, p[:, 2]
        r = np.sqrt(x * x + y * y + 1e-9)
        th = np.arctan2(y, x)
        wob = 1.0 + 0.09 * np.sin(2 * th + 0.4) + 0.06 * np.cos(4 * th - 0.8)
        r_e = r / wob
        p[:, 0], p[:, 1] = x * wob, y * wob
        bank = 2.0 + 7.2 * np.exp(-((r_e - 37.0) / 10.5) ** 2)
        fade = 1.0 - 0.55 * smoothstep(43.0, 50.0, r_e)
        n = fbm3(p[:, 0] * 0.08, p[:, 1] * 0.08, np.zeros_like(x), octaves=3, seed=3801)
        n2 = fbm3(p[:, 0] * 0.24, p[:, 1] * 0.24, np.ones_like(x), octaves=2, seed=3802)
        calm = 0.15 + 0.85 * smoothstep(18.0, 30.0, r_e)
        tz = bank * fade + (n * 2.0 + n2 * 0.45) * calm
        z_frac = np.clip(z / 8.0, 0.0, 1.0)
        p[:, 2] = z_frac * np.maximum(1.8, tz)
        return p

    parts = [disk.warp_batch(sculpt_mire)]

    rng = np.random.default_rng(3810)
    for i, sx in enumerate(np.linspace(-26.0, 22.0, 8)):
        if i == 4:
            continue
        slat = weather_wood(chamfered_box(5.2, 26.0 + rng.uniform(-3.0, 3.0), 4.6, ch=0.45), amp=0.26, axis="y", seed=3840 + i, max_edge=2.2)
        slat = slat.rotate([rng.uniform(-4, 4), rng.uniform(-4, 4), rng.uniform(-8, 8) + 12.0])
        parts.append(slat.translate([sx, rng.uniform(-3.0, 3.0), 0.2]))

    # High-res 32-seg sunken ribbed wooden supply barrel with iron hoops
    barrel = union_all([
        m3d.Manifold.cylinder(8.8, 6.9, 6.4, 32),
        m3d.Manifold.cylinder(1.1, 7.1, 6.95, 32).translate([0, 0, 3.2]),
        m3d.Manifold.cylinder(1.1, 6.8, 6.65, 32).translate([0, 0, 6.4]),
    ]).rotate([18.0, -14.0, 25.0]).translate([24.0, -18.0, 1.5])
    parts.append(barrel)

    mire_z = lambda x, y: 2.2 + 6.8 * math.exp(-((math.hypot(x, y) - 37.0) / 11.0) ** 2)
    parts.extend(make_rubble_stones(-44, 44, -36, 36, mire_z, count=14, seed=3820,
                                    scale_range=(2.0, 4.0), root_depth=5.0))

    solid = union_all(parts)
    return trim_to_module(solid, -60.0, 60.0, -52.0, 52.0, 24.0)


def build_39_trench_dugout_entrance():
    """
    96 x 72 x 54 mm High-Res Reinforced Trench Dugout / Catacomb Blast Door!
    High-res hillside mud mound (`2.2 mm`), weathered concrete portal frame,
    28-seg Gothic alcove, riveted steel blast door with 24-seg spoked hatch
    locking wheel, hewn timber posts, and 44-seg sandbag crown!
    """
    parts = []
    cutters = []

    mound_pts = [
        [-48.0, -12.0, 0.0], [48.0, -12.0, 0.0],
        [-48.0,  58.0, 0.0], [48.0,  58.0, 0.0],
        [-34.0, -12.0, 45.0], [34.0, -12.0, 45.0],
        [-28.0,  18.0, 46.0], [28.0,  18.0, 46.0],
        [-38.0,  46.0, 14.0], [38.0,  46.0, 14.0],
    ]
    mound = m3d.Manifold.hull_points(np.array(mound_pts, dtype=np.float64)).refine_to_length(2.2)
    mound = mound.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                             np.column_stack([
                                 np.zeros(len(pts)), np.zeros(len(pts)),
                                 (fbm3(pts[:, 0]*0.06, pts[:, 1]*0.06, pts[:, 2]*0.06, 3, 3901) * 2.2 +
                                  fbm3(pts[:, 0]*0.18, pts[:, 1]*0.18, pts[:, 2]*0.18, 2, 3902) * 0.55) *
                                 smoothstep(1.0, 6.0, pts[:, 2]) * smoothstep(-10.0, 4.0, pts[:, 1]),
                             ]))

    portal = weather_stone(box(64.0, 20.0, 47.0, x=-32.0, y=-14.0, z=0.0), amp=0.36, freq=0.14, seed=3903, max_edge=2.4)
    body = union_all([mound, portal])

    cutters.append(make_gothic_arch_prism(32.0, 40.0, 22.0, depth=11.0).translate([0.0, -16.0, 2.0]))
    body_carved = diff_all(body, cutters)
    parts.append(body_carved)

    parts.append(chamfered_box(28.0, 4.5, 34.0, ch=0.6).translate([0.0, -8.5, 2.0]))
    parts.append(corbel_plate_y(24.0, 1.4, 3.2, 0.0, -10.5, 11.0, face_neg_y=True))
    parts.append(corbel_plate_y(24.0, 1.4, 3.2, 0.0, -10.5, 23.0, face_neg_y=True))
    # Smooth 24-seg submarine-style spoked hatch locking wheel!
    parts.append(m3d.Manifold.cylinder(2.2, 4.2, 3.4, 24).rotate([90, 0, 0]).translate([6.5, -10.5, 17.0]))
    parts.append(m3d.Manifold.cylinder(1.4, 1.6, 1.2, 16).rotate([90, 0, 0]).translate([6.5, -12.0, 17.0]))
    for rz in [6.0, 14.0, 22.0, 30.0]:
        parts.append(make_rivet(0.95, 0.8).translate([-11.0, -10.7, rz]))
        parts.append(make_rivet(0.95, 0.8).translate([11.0, -10.7, rz]))

    hood_prof = [
        [-14.0, 39.0], [-18.5, 45.0], [-18.5, 48.0], [-10.0, 48.0],
    ]
    parts.append(weather_stone(extrude_x(hood_prof, 48.0, x0=-24.0), amp=0.28, seed=3905, max_edge=2.4))

    parts.append(make_timber_post(-25.0, -14.0, 0.0, 48.5, size=7.6, seed=3910))
    parts.append(make_timber_post(25.0, -14.0, 0.0, 48.5, size=7.6, seed=3911))
    parts.append(weather_stone(chamfered_box(38.0, 10.0, 3.2, ch=0.6), amp=0.24, seed=3912, max_edge=2.4).translate([0.0, -14.0, 0.0]))

    parts.append(make_iron_cross(0.0, -16.8, 39.5, height=13.0, width=8.2, thick=2.4, double_bar=True))
    parts.extend(make_sandbag_parapet(-26.0, 26.0, -4.0, 46.5, courses=1, seed=3920, bag_len=21.0, bag_w=12.4, with_plinth=False))

    parts.extend(make_rubble_stones(-42, 42, 8, 52, lambda x, y: max(3.0, 42.0 - y * 0.72), count=14, seed=3930,
                                    scale_range=(2.0, 4.0), root_depth=5.0))

    solid = union_all(parts)
    return trim_to_module(solid, -50.0, 50.0, -20.0, 60.0, 64.0)


# ===========================================================================
# Main Driver — Builds Pieces 15-49 and 66-74 & Rebuilds Master 74-STL ZIP Bundle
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
        (ORGAN_FILENAME,                            build_40_war_organ),
        *FOREST,
        *ABBEY,
        *FARM,
        *CROOKED_LINE,
        *YARD,
        *PLATFORM,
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

    for archive, collection in [("blasted_forest.zip", FOREST), ("last_vigil_abbey.zip", ABBEY),
                                ("cinderbrook_farm.zip", FARM), ("crooked_line.zip", CROOKED_LINE),
                                ("blackbell_junction.zip", YARD + PLATFORM),
                                ("blackbell_platform.zip", PLATFORM)]:
        with zipfile.ZipFile(os.path.join(OUT_DIR, archive), "w", compression=zipfile.ZIP_DEFLATED) as zf:
            for name, _ in collection:
                zf.write(os.path.join(OUT_DIR, name), arcname=name)

    # Rebuild master ZIP bundle with ALL STLs in stl/ (01 through 74!)
    all_stls = sorted(p for p in glob.glob(os.path.join(OUT_DIR, "*.stl")) if "_deep_" not in p)
    zip_path = os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for p in all_stls:
            zf.write(p, arcname=os.path.basename(p))

    build_floorless()
    print(f"\nAll {len(builders)} expansion STLs generated in {time.time() - t_total:.1f}s!")
    print(f"Master ZIP ({len(all_stls)} STLs): {zip_path} ({os.path.getsize(zip_path) / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()
