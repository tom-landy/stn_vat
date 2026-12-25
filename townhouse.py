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
import sys
import zipfile

import manifold3d as md
import numpy as np

from generate_trench_kit import (
    BASE_DIR, OUT_DIR, box, chamfered_box, extrude_x, extrude_y, make_sandbag, union_all,
)
from last_vigil import lancet, relief, stone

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


# The floors themselves are sculpted in townhouse_sculpt.py. The parts above also
# build the other street buildings and the basilica.
TOWNHOUSE = ["91_townhouse_ground_floor.stl", "92_townhouse_second_floor.stl", "93_townhouse_attic_roof.stl"]


def pack():
    """Package fortified_townhouse.zip and refresh both full-kit ZIPs."""
    set_zip = os.path.join(OUT_DIR, "fortified_townhouse.zip")
    with zipfile.ZipFile(set_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fn in TOWNHOUSE:
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
    print(f"Packaged 3 Fortified Townhouse STLs -> {set_zip} ({os.path.getsize(set_zip) / 1e6:.2f} MB)")

    from build_kit_zips import build_master_zips
    build_master_zips()


def main():
    """Sculpt any floors named on the command line (all by default), check the stack and repack."""
    import trimesh

    from townhouse_sculpt import TOWNHOUSE as FLOORS, make
    wanted = [a for a in sys.argv[1:] if a.isdigit()]
    for fn, build in FLOORS:
        if "--pack" not in sys.argv and (not wanted or fn.split("_")[0] in wanted):
            make(fn, build)

    def load(fn, z):
        t = trimesh.load(os.path.join(OUT_DIR, fn))
        t.merge_vertices()
        return md.Manifold(md.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32))).translate([0, 0, z])
    s1, s2, s3 = (load(fn, z) for fn, z in zip(TOWNHOUSE, (0, H_FLOOR1, H_FLOOR1+H_FLOOR2)))
    over = (s1 ^ s2).volume(), (s2 ^ s3).volume()
    print(f"Overlap between floors: {over[0]:.3f} and {over[1]:.3f} mm3")
    if max(over) > .01:
        raise SystemExit("The floors collide")
    pack()


if __name__ == "__main__":
    main()
