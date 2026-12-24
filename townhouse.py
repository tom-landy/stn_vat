#!/usr/bin/env python3
"""
Fortified Frontline Townhouse Strongpoint (STLs 91-93) — 3 Detached Lift-Off Floors.

Engineering specs:
- Thin 2.4 mm structural floors on ALL 3 stories (dead-flat Z=0, low filament).
- 4.8 mm coursed chipped ashlar stone walls (Ground) and 3.6 mm half-timber walls (Upper).
- Recessed 6x2 mm neodymium magnet pockets (6.3 mm dia x 2.3 mm deep; 45-deg self-supporting
  conical ceilings on Z=0 undersides) in every corner/pier — zero protruding lugs, flat wall tops!
- Built-in interior traversal: solid wooden staircase (Ground -> 2nd Floor stairwell cutout) +
  flush interior trench ladder (2nd Floor -> Attic hatch cutout).
- Steep 52-deg overlapping staggered slate roof shingles, stone chimney & Patriarchal Cross finial.
"""
import math
import os
import time
import zipfile

import manifold3d as md
import numpy as np

from cinderbrook import batten, thin_panel, timber
from generate_trench_kit import (
    BASE_DIR, OUT_DIR, box, chamfered_box, export_stl, extrude_x, extrude_y, make_sandbag, union_all,
)
from last_vigil import MASONRY, debris, facade, lancet, relief, stone

# ---------------------------------------------------------------------------
# Shared Modular Footprint, Thin Floors & 6x2 mm Magnet Pocket Spec
# ---------------------------------------------------------------------------
W_OUT = 148.0          # X span (-74 .. +74)
D_OUT = 124.0          # Y span (-62 .. +62)
WX = 71.5              # Wall centerline X (+/-71.5)
WY = 59.5              # Wall centerline Y (+/-59.5)

FLOOR_T = 2.4          # Thin 2.4 mm structural floor on ALL 3 stories
H_FLOOR1 = 76.0        # Ground floor wall top -> Floor 2 deck sits at Z = 78.4 mm (3.09" > 3"!)
H_FLOOR2 = 72.0        # 2nd floor wall top -> Attic deck sits at Z = 150.4 mm (5.92"!)

# Standard 6 x 2 mm neodymium disc magnet pockets (0.15 mm radial press-fit clearance)
MAG_DIA = 6.30
MAG_RAD = MAG_DIA * 0.5
MAG_DEPTH = 2.30

MAGS_F1_F2 = [(-WX, -WY), (WX, -WY), (-WX, WY), (WX, WY)]
MAGS_F2_F3 = [(-WX, -WY), (-WX, WY), (WX, WY), (-12.0, -WY), (WX, -6.0)]


# ---------------------------------------------------------------------------
# Reusable Architectural Primitives (Support-Free, Thin-Wall)
# ---------------------------------------------------------------------------

def magnet_pocket_top(x, y, z_top):
    """Recessed 6.3 mm dia x 2.3 mm deep pocket cut DOWN into a flat top wall/quoin face."""
    return md.Manifold.cylinder(MAG_DEPTH + 0.4, MAG_RAD, MAG_RAD, 32).translate([x, y, z_top - MAG_DEPTH])


def magnet_pocket_bottom(x, y, z_bot=0.0):
    """
    Recessed 6.3 mm dia x 2.3 mm deep pocket cut UP into dead-flat Z=0 underside,
    topped with a 45-deg self-supporting conical roof so zero bridging sag or supports.
    """
    cyl = md.Manifold.cylinder(MAG_DEPTH + 0.3, MAG_RAD, MAG_RAD, 32).translate([x, y, z_bot - 0.3])
    cone = md.Manifold.cylinder(MAG_RAD, MAG_RAD, 0.1, 32).translate([x, y, z_bot + MAG_DEPTH - 0.05])
    return union_all([cyl, cone])


def thin_flagstone_floor(width=W_OUT, depth=D_OUT, thickness=FLOOR_T):
    """Thin 2.4 mm weathered flagstone ground floor (dead-flat Z=0 base + 0.4 mm scored flagstones)."""
    core = thickness - 0.42
    parts = [box(width, depth, core, 0, 0, 0, center_xy=True)]
    nx, ny = round(width / 15.0), round(depth / 13.0)
    dx, dy = (width - 2.0) / nx, (depth - 2.0) / ny
    rng = np.random.default_rng(101)
    for j in range(ny):
        y = (j - (ny - 1) / 2.0) * dy
        for i in range(nx + (j % 2)):
            left = max(-nx / 2.0, i - nx / 2.0 - (j % 2) / 2.0) * dx
            right = min(nx / 2.0, i + 1 - nx / 2.0 - (j % 2) / 2.0) * dx
            if right - left < 3.0:
                continue
            h_tile = 0.42 + rng.uniform(-0.06, 0.08)
            parts.append(stone((left + right) / 2.0, y, core - 0.15, right - left - 0.55, dy - 0.55, h_tile + 0.15, 0.14))
    return union_all(parts)


def thin_plank_floor(width=W_OUT, depth=D_OUT, thickness=FLOOR_T, seed=202, cutout_boxes=()):
    """Thin 2.4 mm scored timber plank floor deck (dead-flat Z=0 base + 0.4 mm plank relief)."""
    core = thickness - 0.42
    parts = [box(width, depth, core, 0, 0, 0, center_xy=True)]
    rng = np.random.default_rng(seed)
    n_planks = round(depth / 7.2)
    dy = (depth - 2.0) / n_planks
    for j in range(n_planks):
        y = -depth / 2.0 + 1.0 + (j + 0.5) * dy
        splits = sorted([-width / 2.0 + 1.0, rng.uniform(-38, -8), rng.uniform(12, 42), width / 2.0 - 1.0])
        for a, b in zip(splits[:-1], splits[1:]):
            if b - a < 5.0:
                continue
            h_p = 0.42 + rng.uniform(-0.06, 0.08)
            parts.append(stone((a + b) / 2.0, y, core - 0.12, b - a - 0.45, dy - 0.48, h_p + 0.12, 0.12))
    deck = union_all(parts)
    if cutout_boxes:
        deck -= union_all(list(cutout_boxes))
    return deck


def corner_quoin(x, y, z0, h, w=10.2, seed=303):
    """Alternating bevel-backed stone corner quoin column (10.2x10.2 mm houses 6.3 mm magnet cleanly)."""
    parts = [box(w, w, h, x, y, z0, center_xy=True)]
    rng = np.random.default_rng(seed)
    row_h = 6.4
    for i, z in enumerate(np.arange(z0 + 1.0, z0 + h - 4.0, row_h)):
        bh = min(5.8, z0 + h - z - 0.2)
        if bh < 2.2:
            continue
        proj = 0.72 + rng.uniform(0.0, 0.30)
        sx = w + (2 * proj if i % 2 == 0 else 0.65)
        sy = w + (0.65 if i % 2 == 0 else 2 * proj)
        parts.append(chamfered_box(sx, sy, bh, 0.55).translate([x, y, z]))
    return union_all(parts)


def timber_crate(x, y, z0, sx=18.0, sy=14.0, sz=13.0, rot_z=0.0):
    """Sturdy banded wooden military supply crate (0% overhangs)."""
    parts = [chamfered_box(sx, sy, sz, 0.35)]
    for dx in (-sx / 2 + 1.1, sx / 2 - 1.1):
        for dy in (-sy / 2 + 1.1, sy / 2 - 1.1):
            parts.append(box(2.4, 2.4, sz + 0.2, dx, dy, 0, center_xy=True))
    for z in (0.6, sz - 2.4):
        parts.append(relief(0, sx + 0.2, -sy / 2, z, 2.2, 0.7))
        parts.append(relief(0, sx + 0.2, -sy / 2, z, 2.2, 0.7).mirror([0, 1, 0]))
        parts.append(relief(0, sy + 0.2, -sx / 2, z, 2.2, 0.7).rotate([0, 0, 90]))
        parts.append(relief(0, sy + 0.2, -sx / 2, z, 2.2, 0.7).rotate([0, 0, -90]))
    parts.append(batten(-sx / 2 + 1.5, sx / 2 - 1.5, 2.2, sz - 2.4, 2.2, 0.65, -sy / 2))
    parts.append(batten(-sx / 2 + 1.5, sx / 2 - 1.5, 2.2, sz - 2.4, 2.2, 0.65, -sy / 2).mirror([0, 1, 0]))
    return union_all(parts).rotate([0, 0, rot_z]).translate([x, y, z0])


def sandbag_stack(cx, cy, z0, n_bot=3, layers=2, bag_l=14.0, bag_w=8.0, bag_h=5.2, rot_z=0.0, seed=400):
    """Gravity-settled interlocking sandbag breastwork (support-free)."""
    bags = []
    for lyr in range(layers):
        cnt = max(1, n_bot - lyr)
        step_x = bag_l * 0.86
        for i in range(cnt):
            bx = (i - (cnt - 1) / 2.0) * step_x
            by = (lyr % 2) * 0.4
            bz = lyr * (bag_h * 0.76)
            b = make_sandbag(bag_l, bag_w, bag_h, seed + lyr * 19 + i)
            bags.append(b.translate([bx, by, bz]))
    return union_all(bags).rotate([0, 0, rot_z]).translate([cx, cy, z0])


def shutter_pair(cx, y_face, z_bot, win_w, win_h):
    """Slatted wooden storm shutters hinged open on both sides of a window (1:2 bevel-backed)."""
    parts = []
    sw = win_w * 0.52
    for side in (-1, 1):
        sx = cx + side * (win_w * 0.5 + sw * 0.5 + 1.2)
        for k in (-1, 0, 1):
            parts.append(relief(sx + k * (sw * 0.31), sw * 0.28, y_face, z_bot, win_h, 1.45))
        for zb in (z_bot + 3.5, z_bot + win_h - 6.5):
            parts.append(relief(sx, sw + 0.4, y_face, zb, 3.2, 2.2))
    return parts


def interior_staircase(x_start, x_end, y_back, z0, z1, width=22.0, n_steps=11):
    """
    Playable interior wooden staircase climbing along the back wall from x_end (bottom)
    up to x_start (top) at z1. Solid stepped substructure with under-stair Gothic archway
    to save filament (0% overhang).
    """
    run = abs(x_end - x_start)
    rise = z1 - z0
    dx = run / n_steps
    dz = rise / n_steps
    parts = []
    for i in range(n_steps):
        sx0 = x_end - (i + 1) * dx
        step_top = z0 + (i + 1) * dz
        parts.append(box(dx + 0.3, width, step_top - z0, sx0 - 0.15, y_back - width, z0))
        parts.append(relief(sx0 + dx * 0.5, dx - 0.2, y_back - width, step_top - 1.8, 1.8, 0.55))
    rail_poly = [(x_end, z0), (x_end, z0 + 9.0), (x_start, min(z1 + 2.0, H_FLOOR1 - 0.5)), (x_start, z0)]
    parts.append(extrude_y(rail_poly, 2.2, y_back - width - 0.2))
    stair = union_all(parts)
    arch_x = x_start + run * 0.24
    stair -= lancet(arch_x, 22.0, z0 + 20.0, z0 - 0.5, y_back - width - 4.0, y_back + 2.0)
    return stair


def wall_ladder(x_wall, y_center, z0, z1, facing_x=1, width=16.0):
    """Flush wall-mounted timber trench ladder (bevel-backed rungs = 26.5 deg max overhang)."""
    parts = []
    for rx in (-width / 2.0 + 1.2, width / 2.0 - 1.2):
        parts.append(stone(rx, -1.5, z0, 2.4, 3.0, z1 - z0, 0.35))
    for zr in np.arange(z0 + 5.5, z1 - 2.0, 7.2):
        parts.append(relief(0.0, width - 2.0, -0.5, zr, 2.6, 2.3))
    lad = union_all(parts)
    if facing_x > 0:
        lad = lad.rotate([0, 0, 90]).translate([x_wall, y_center, 0])
    else:
        lad = lad.rotate([0, 0, -90]).translate([x_wall, y_center, 0])
    return lad


def pitched_slate_roof_section(x_min, x_max, y_half=WY + 2.8, z_eave=FLOOR_T, pitch_deg=52.0, thick=3.8, seed=700):
    """
    Self-supporting steep pitched gable roof shell (52 deg from horizontal = 38 deg from vertical)
    with crisp overlapping staggered slate roof shingles projecting proudly on BOTH slopes.
    """
    tan_p = math.tan(math.radians(pitch_deg))
    h_ridge = y_half * tan_p
    z_ridge = z_eave + h_ridge
    dy_in = thick / math.sin(math.radians(pitch_deg))
    poly_yz = [
        (-y_half, z_eave), (0.0, z_ridge), (y_half, z_eave),
        (y_half - dy_in, z_eave), (0.0, z_ridge - dy_in * tan_p), (-y_half + dy_in, z_eave),
    ]
    shell = extrude_x(poly_yz, x_max - x_min, x_min)
    cap_poly = [(-3.0, z_ridge - 2.2), (0.0, z_ridge + 2.4), (3.0, z_ridge - 2.2), (0.0, z_ridge - 3.6)]
    shell = union_all([shell, extrude_x(cap_poly, x_max - x_min, x_min)])

    rng = np.random.default_rng(seed)
    tiles = [shell]
    slope_len = math.hypot(y_half, h_ridge)
    cos_p = math.cos(math.radians(pitch_deg))
    sin_p = math.sin(math.radians(pitch_deg))
    course_step = 5.4
    tile_len = 6.2
    tile_w = 7.2
    n_rows = int((slope_len - 3.5) / course_step)

    for side in (-1, 1):
        ny, nz = side * sin_p, cos_p
        uy, uz = -side * cos_p, sin_p
        for r in range(n_rows):
            u0 = r * course_step + 0.4
            u1 = min(slope_len - 1.5, u0 + tile_len)
            if u1 - u0 < 2.4:
                continue
            p0_y, p0_z = side * (y_half - u0 * cos_p), z_eave + u0 * sin_p
            p1_y, p1_z = side * (y_half - u1 * cos_p), z_eave + u1 * sin_p
            x_cur = x_min + (0.3 if r % 2 == 0 else -tile_w * 0.48)
            while x_cur < x_max - 1.2:
                xa = max(x_min + 0.2, x_cur)
                xb = min(x_max - 0.2, x_cur + tile_w - 0.55)
                x_cur += tile_w
                if xb - xa < 2.2 or rng.random() < 0.08:
                    continue
                proj_bot = rng.uniform(1.15, 1.65)
                proj_top = 0.45
                yz = [
                    (p0_y - ny * 0.8, p0_z - nz * 0.8),
                    (p0_y + ny * proj_bot + uy * 0.65, p0_z + nz * proj_bot + uz * 0.65),
                    (p1_y + ny * proj_top, p1_z + nz * proj_top),
                    (p1_y - ny * 0.8, p1_z - nz * 0.8),
                ]
                if side > 0:
                    yz = list(reversed(yz))
                tiles.append(extrude_x(yz, xb - xa, xa))

    roof = union_all(tiles)
    roof ^= box(W_OUT + 20, D_OUT + 24, 140, 0, 0, z_eave, center_xy=True)
    return roof


# ---------------------------------------------------------------------------
# 91: Ground Floor (Thin 2.4 mm Flagstone Floor + 4.8 mm Stone + Stairs + 4 Top Magnets)
# ---------------------------------------------------------------------------

def build_ground_floor():
    parts = [thin_flagstone_floor(W_OUT, D_OUT, FLOOR_T)]
    h = H_FLOOR1

    w_front = facade(501, [(-WX, h), (WX, h)], [(-32.0, 42.0, 34.0, 0.0)], thickness=MASONRY)
    niche_cut = lancet(12.0, 14.0, 38.0, 18.0, -MASONRY / 2 - 4.0, 0.4)
    niche_frame = lancet(12.0, 19.0, 38.0, 15.0, -MASONRY / 2 - 2.4, -MASONRY / 2 + 0.8) - niche_cut
    sill = relief(12.0, 18.0, -MASONRY / 2, 13.0, 5.5, 3.2)
    relic = union_all([
        stone(12.0, -1.0, 18.0, 5.2, 2.8, 12.0, 0.6),
        md.Manifold.cylinder(6.0, 2.2, 0.4, 12).translate([12.0, -1.0, 29.5]),
        box(1.8, 1.4, 14.0, 12.0, -1.8, 20.0, center_xy=True),
        box(7.5, 1.4, 1.8, 12.0, -1.8, 28.0, center_xy=True),
        box(5.0, 1.4, 1.5, 12.0, -1.8, 31.5, center_xy=True),
    ])
    scar = lancet(-4.0, 13.0, 34.0, 24.0, -MASONRY / 2 - 4.0, MASONRY / 2 + 4.0)
    w_front = union_all([w_front - niche_cut - scar, niche_frame, sill, relic,
                         stone(-32.0, -MASONRY / 2 - 2.0, 0.0, 48.0, 6.0, 2.8, 0.4)])
    parts.append(w_front.translate([0, -WY, 0]))

    w_right = facade(502, [(-WY, h), (WY, h)],
                     [(-22.0, 16.0, 34.0, 17.0), (22.0, 16.0, 34.0, 17.0)], thickness=MASONRY)
    shutters = shutter_pair(-22.0, -MASONRY / 2, 17.0, 16.0, 24.0) + shutter_pair(22.0, -MASONRY / 2, 17.0, 16.0, 24.0)
    parts.append(union_all([w_right] + shutters).rotate([0, 0, 90]).translate([WX, 0, 0]))
    parts.append(sandbag_stack(WX + 6.8, -22.0, 0.0, n_bot=3, layers=3, bag_l=13.5, bag_w=8.2, bag_h=5.6, rot_z=90, seed=510))

    w_left = facade(503, [(-WY, h), (WY, h)],
                    [(-24.0, 10.0, 38.0, 22.0), (24.0, 10.0, 38.0, 22.0)], thickness=MASONRY)
    parts.append(w_left.rotate([0, 0, -90]).translate([-WX, 0, 0]))
    parts.append(stone(-WX - 4.2, 0.0, 0.0, 8.5, 11.0, 34.0, 0.9))
    parts.append(stone(-WX - 3.4, 0.0, 32.0, 6.8, 9.5, 28.0, 0.8))
    parts.append(stone(-WX - 2.6, 0.0, 58.0, 5.2, 8.0, 18.0, 0.7))

    w_back = facade(504, [(-WX, h), (WX, h)], [(-34.0, 36.0, 34.0, 0.0)], thickness=MASONRY)
    parts.append(w_back.rotate([0, 0, 180]).translate([0, WY, 0]))

    for i, (cx, cy) in enumerate(MAGS_F1_F2):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=10.2, seed=520 + i))
    for sy in (-WY, WY):
        parts.append(relief(0.0, W_OUT + 1.0, sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4))
        parts.append(relief(0.0, W_OUT + 1.0, -sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4).mirror([0, 1, 0]))
    for sx in (-WX, WX):
        parts.append(relief(0.0, D_OUT + 1.0, -MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4).rotate([0, 0, 90 if sx > 0 else -90]).translate([sx, 0, 0]))

    parts.append(interior_staircase(x_start=-62.0, x_end=6.0, y_back=WY - 2.6, z0=FLOOR_T, z1=h - 3.0, width=22.0, n_steps=11))
    parts.extend(debris(530, -2.0, -52.0, 12.0, 16))
    parts.append(timber_crate(54.0, -42.0, FLOOR_T, 16.0, 13.0, 12.0, rot_z=12.0))

    ground = union_all(parts)
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in MAGS_F1_F2])
    return (ground - mags_top).trim_by_plane([0, 0, 1], 0.0)


# ---------------------------------------------------------------------------
# 92: Second Floor (Thin 2.4 mm Plank Deck + 3.6 mm Half-Timber + Ladder + Magnets)
# ---------------------------------------------------------------------------

def build_second_floor():
    h = H_FLOOR2
    stair_hole = box(54.0, 23.0, 10.0, -38.0, 45.5, -2.0, center_xy=True)
    parts = [thin_plank_floor(W_OUT, D_OUT, FLOOR_T, seed=601, cutout_boxes=[stair_hole])]

    parts.append(box(54.0, 2.2, 8.5, -38.0, 33.2, FLOOR_T, center_xy=True))
    for px in (-64.0, -38.0, -12.0):
        parts.append(stone(px, 33.2, FLOOR_T, 3.6, 3.6, 11.0, 0.35))

    front_prof = [
        (-WX, h), (-10.0, h), (-6.0, 56.0), (0.0, 46.0), (6.0, 28.0),
        (14.0, 17.0), (26.0, 15.0), (42.0, 16.0), (54.0, 19.0), (WX, 22.0),
    ]
    w_front = timber(602, front_prof,
                     studs=[-68, -48, -28, -12, 16, 44, 68],
                     braces=[(-68, -48, 8, 44), (-28, -12, 44, 8)],
                     rails=[6, 44, h - 5], planks=False)
    w_front -= lancet(-38.0, 18.0, 40.0, 20.0, -10.0, 10.0)
    parts.append(thin_panel(w_front).translate([0, -WY, 0]))
    parts.append(sandbag_stack(-38.0, -WY + 1.0, 19.5, n_bot=2, layers=2, bag_l=11.0, bag_w=7.0, bag_h=4.6, rot_z=0, seed=610))
    parts.append(sandbag_stack(36.0, -WY + 1.5, 14.5, n_bot=4, layers=2, bag_l=13.5, bag_w=7.8, bag_h=5.0, rot_z=0, seed=615))

    right_prof = [
        (-WY, 22.0), (-42.0, 18.0), (-26.0, 21.0), (-18.0, 38.0),
        (-12.0, 54.0), (-4.0, h), (WY, h),
    ]
    w_right = timber(603, right_prof,
                     studs=[-56, -30, -6, 20, 44, 56],
                     braces=[(20, 44, 8, 44)],
                     rails=[6, 44, h - 5], planks=False)
    w_right -= lancet(32.0, 16.0, 42.0, 20.0, -10.0, 10.0)
    parts.append(thin_panel(w_right).rotate([0, 0, 90]).translate([WX, 0, 0]))
    parts.append(sandbag_stack(WX - 1.5, -38.0, 17.5, n_bot=3, layers=2, bag_l=13.0, bag_w=7.5, bag_h=4.8, rot_z=90, seed=620))

    w_left = timber(604, [(-WY, h), (WY, h)],
                    studs=[-56, -28, 0, 28, 56],
                    braces=[(-56, -28, 8, 44), (28, 56, 44, 8)],
                    rails=[6, 44, h - 5], planks=False)
    w_left -= lancet(14.0, 14.0, 42.0, 20.0, -10.0, 10.0)
    parts.append(thin_panel(w_left).rotate([0, 0, -90]).translate([-WX, 0, 0]))
    parts.append(wall_ladder(-WX + 2.2, -22.0, FLOOR_T, h, facing_x=1, width=16.0))

    w_back = timber(605, [(-WX, h), (WX, h)],
                    studs=[-68, -36, 0, 36, 68],
                    braces=[(-68, -36, 8, 44), (36, 68, 44, 8)],
                    rails=[6, 44, h - 5], planks=False)
    w_back -= union_all([lancet(-18.0, 14.0, 42.0, 20.0, -10.0, 10.0),
                         lancet(18.0, 14.0, 42.0, 20.0, -10.0, 10.0)])
    parts.append(thin_panel(w_back).rotate([0, 0, 180]).translate([0, WY, 0]))

    col_heights = {(-WX, -WY): h, (WX, -WY): 22.0, (-WX, WY): h, (WX, WY): h}
    for i, (cx, cy) in enumerate(MAGS_F1_F2):
        parts.append(corner_quoin(cx, cy, 0.0, col_heights[(cx, cy)], w=10.2, seed=630 + i))
    parts.append(box(9.6, 9.6, h, -12.0, -WY, 0.0, center_xy=True))
    parts.append(box(9.6, 9.6, h, WX, -6.0, 0.0, center_xy=True))

    parts.append(timber_crate(46.0, 38.0, FLOOR_T, 18.0, 14.0, 13.0, rot_z=-8.0))
    parts.append(timber_crate(24.0, 42.0, FLOOR_T, 14.0, 12.0, 10.5, rot_z=14.0))

    floor2 = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in MAGS_F1_F2])
    mags_top = union_all([magnet_pocket_top(lx, ly, h) for lx, ly in MAGS_F2_F3])
    return (floor2 - mags_bot - mags_top).trim_by_plane([0, 0, 1], 0.0)


# ---------------------------------------------------------------------------
# 93: Ruined Attic & Sniper Parapet (Thin 2.4 mm Deck + 52° Slate Roof + 5 Bottom Magnets)
# ---------------------------------------------------------------------------

def build_attic_roof():
    hatch_cut = box(19.5, 20.0, 10.0, -58.5, -22.0, -2.0, center_xy=True)
    breach_cut = box(78.0, 56.0, 14.0, 39.0, -37.0, -2.0, center_xy=True)
    parts = [thin_plank_floor(W_OUT, D_OUT, FLOOR_T, seed=701, cutout_boxes=[hatch_cut, breach_cut])]

    for idx, yj in enumerate([-8.0, 2.0, 12.0, 22.0]):
        parts.append(box(11.0, 2.6, FLOOR_T - 0.1, -5.5 + (idx % 2) * 3.0, yj, 0.0, center_xy=True))
    for idx, xj in enumerate([4.0, 16.0, 28.0, 42.0, 56.0]):
        parts.append(box(2.6, 10.0 + (idx % 2) * 3.5, FLOOR_T - 0.1, xj, -10.0, 0.0, center_xy=True))

    left_roof = pitched_slate_roof_section(-74.0, -22.0, y_half=WY + 2.8, z_eave=FLOOR_T, pitch_deg=52.0, thick=3.8, seed=710)
    blast_l = extrude_y([(-36.0, 96.0), (-16.0, 96.0), (-16.0, 24.0), (-26.0, 44.0), (-30.0, 62.0)], 150.0, -75.0)
    parts.append(left_roof - blast_l)

    peak_z = FLOOR_T + (WY + 2.8) * math.tan(math.radians(52.0))
    g_left = facade(712, [(-WY, FLOOR_T + 2.0), (0.0, peak_z + 3.0), (WY, FLOOR_T + 2.0)],
                    [(0.0, 15.0, 34.0, 12.0)], thickness=MASONRY)
    parts.append(g_left.rotate([0, 0, -90]).translate([-WX, 0, 0]))
    parts.append(stone(-WX, -WY, 0.0, 10.2, 10.2, 14.0, 0.6))
    parts.append(stone(-WX, WY, 0.0, 10.2, 10.2, 14.0, 0.6))

    right_roof = pitched_slate_roof_section(20.0, 74.0, y_half=WY + 2.8, z_eave=FLOOR_T, pitch_deg=52.0, thick=3.8, seed=720)
    right_roof ^= box(64.0, 68.0, 140.0, 47.0, 34.0, 0.0, center_xy=True)
    blast_r = extrude_y([(16.0, 96.0), (36.0, 96.0), (28.0, 56.0), (24.0, 36.0), (16.0, 24.0)], 150.0, -75.0)
    parts.append(right_roof - blast_r)

    g_right = facade(722, [(-6.0, 16.0), (-2.0, 48.0), (0.0, peak_z + 2.0), (WY, FLOOR_T + 2.0)],
                     [(22.0, 14.0, 32.0, 12.0)], thickness=MASONRY)
    parts.append(g_right.rotate([0, 0, 90]).translate([WX, 0, 0]))
    parts.append(stone(WX, WY, 0.0, 10.2, 10.2, 14.0, 0.6))

    tan_p = math.tan(math.radians(52.0))
    for rx in (-21.0, -13.0, 21.0):
        raf_poly = [
            (WY, FLOOR_T), (WY - 3.6, FLOOR_T),
            (10.0, FLOOR_T + (WY - 10.0) * tan_p),
            (10.0 + 3.6, FLOOR_T + (WY - 10.0) * tan_p),
        ]
        parts.append(extrude_x(raf_poly, 3.0, rx - 1.5))

    w_rear_knee = facade(725, [(-WX, 18.0), (-20.0, 22.0), (0.0, 16.0), (22.0, 20.0), (WX, 18.0)], thickness=MASONRY)
    parts.append(w_rear_knee.rotate([0, 0, 180]).translate([0, WY, 0]))
    parts.append(sandbag_stack(-22.0, -WY + 6.0, FLOOR_T, n_bot=3, layers=3, bag_l=13.0, bag_w=7.8, bag_h=5.2, rot_z=6, seed=730))
    parts.append(sandbag_stack(42.0, -4.0, FLOOR_T, n_bot=3, layers=2, bag_l=13.0, bag_w=7.6, bag_h=5.0, rot_z=-8, seed=735))
    parts.append(timber_crate(2.0, 44.0, FLOOR_T, 15.0, 12.0, 10.0, rot_z=5.0))

    ch_x, ch_y = -52.0, -16.0
    chim = union_all([
        stone(ch_x, ch_y, FLOOR_T, 18.0, 16.0, 62.0, 0.9),
        stone(ch_x, ch_y, 62.0, 16.0, 14.0, 32.0, 0.8),
        stone(ch_x, ch_y, 92.0, 18.5, 16.5, 4.5, 0.7),
        md.Manifold.cylinder(8.0, 2.6, 2.2, 16).translate([ch_x - 3.6, ch_y, 95.5]),
        md.Manifold.cylinder(8.0, 2.6, 2.2, 16).translate([ch_x + 3.6, ch_y, 95.5]),
    ])
    for row in range(5):
        zc = 64.0 + row * 5.4
        for ang in (0, 90, 180, 270):
            edge = -7.0 if ang % 180 == 0 else -8.0
            for dx in (-3.2, 3.2):
                parts.append(relief(dx, 5.8, edge, zc, 4.8, 0.75).rotate([0, 0, ang]).translate([ch_x, ch_y, 0]))
    parts.append(chim)

    cx_f, cy_f, cz_f = ch_x, ch_y, 95.5
    cross_parts = [
        stone(cx_f, cy_f, cz_f, 2.8, 2.8, 20.0, 0.35),
        box(12.5, 2.6, 2.6, cx_f, cy_f, cz_f + 9.5, center_xy=True),
        box(8.5, 2.6, 2.4, cx_f, cy_f, cz_f + 14.2, center_xy=True),
    ]
    for arm_w, arm_z in ((12.5, cz_f + 9.5), (8.5, cz_f + 14.2)):
        for s in (-1, 1):
            g_poly = [(0.0, arm_z - (arm_w * 0.5 - 1.2)), (s * (arm_w * 0.5 - 0.3), arm_z + 0.2), (0.0, arm_z + 0.2)]
            if s < 0:
                g_poly = list(reversed(g_poly))
            cross_parts.append(extrude_y(g_poly, 2.2, cy_f - 1.1).translate([cx_f, 0, 0]))
    parts.extend(cross_parts)

    for lx, ly in MAGS_F2_F3:
        parts.append(box(10.0, 10.0, 8.0, lx, ly, 0.0, center_xy=True))

    attic = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(lx, ly, 0.0) for lx, ly in MAGS_F2_F3])
    return (attic - mags_bot).trim_by_plane([0, 0, 1], 0.0)


TOWNHOUSE = [
    ("91_townhouse_ground_floor.stl", build_ground_floor),
    ("92_townhouse_second_floor.stl", build_second_floor),
    ("93_townhouse_attic_roof.stl", build_attic_roof),
]


def pack():
    """Package fortified_townhouse.zip and refresh both 93-STL master kit ZIPs."""
    set_zip = os.path.join(OUT_DIR, "fortified_townhouse.zip")
    with zipfile.ZipFile(set_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fn, _ in TOWNHOUSE:
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
    print(f"Packaged 3 Fortified Townhouse STLs -> {set_zip} ({os.path.getsize(set_zip) / 1e6:.2f} MB)")

    all_stls = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".stl") and "_deep_" not in f)
    master_zip = os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip")
    with zipfile.ZipFile(master_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in all_stls:
            zf.write(os.path.join(OUT_DIR, f), arcname=f)
    print(f"Repackaged {len(all_stls)} total STLs -> {master_zip} ({os.path.getsize(master_zip) / 1e6:.2f} MB)")

    fl_dir = os.path.join(OUT_DIR, "floorless")
    fl_zip = os.path.join(fl_dir, "terrain_kit.zip")
    if os.path.isdir(fl_dir):
        with zipfile.ZipFile(fl_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for f in all_stls:
                alt = os.path.join(fl_dir, f.replace(".stl", "_floorless.stl"))
                if os.path.exists(alt):
                    zf.write(alt, arcname=os.path.basename(alt))
                else:
                    zf.write(os.path.join(OUT_DIR, f), arcname=f)
        print(f"Repackaged {len(all_stls)} total STLs (floorless default) -> {fl_zip} ({os.path.getsize(fl_zip) / 1e6:.2f} MB)")


def main():
    t0 = time.time()
    print("=" * 78)
    print("Fortified Frontline Townhouse Strongpoint (3 Magnetized Lift-Off STLs: 91-93)")
    print("=" * 78)
    solids = {}
    for fn, builder in TOWNHOUSE:
        s = builder()
        solids[fn] = s
        print(export_stl(s, fn))

    # Mathematical stack interference check
    s1 = solids["91_townhouse_ground_floor.stl"]
    s2 = solids["92_townhouse_second_floor.stl"].translate([0, 0, H_FLOOR1])
    s3 = solids["93_townhouse_attic_roof.stl"].translate([0, 0, H_FLOOR1 + H_FLOOR2])
    ov12 = (s1 ^ s2).volume()
    ov23 = (s2 ^ s3).volume()
    print(f"[FIT CHECK] Floor1^Floor2 overlap = {ov12:.4f} mm3 | Floor2^Floor3 overlap = {ov23:.4f} mm3")
    assert ov12 < 0.01 and ov23 < 0.01, f"Stack collision detected: {ov12}, {ov23}"

    pack()
    print(f"Done in {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()
