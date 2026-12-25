#!/usr/bin/env python3
"""
Ironbound Crossing — 5-Piece Fortified Stone & Iron Bridge Kit (STLs 127-131).

Dual-mode Trench Crusade No-Man's-Land river/canal crossing engineered for:
  1. 50 mm XPS Foam Tables (The Deep Cut / FC-50): Deck sits dead-flush at Z = 50.0 mm!
     Cut a 150 mm or 300 mm canal gap through 50 mm foam and drop spans 128/129 right across.
  2. Flat Tabletop Battle Mats: Snap two Approach Ramps (127) onto either end to climb
     smoothly from Z = 0 to the Z = 50.0 mm cobblestone roadway (21° stepped treads).

Pieces:
  127_bridge_ramp_approach.stl      - Fortified Cobblestone Approach Ramp & Checkpoint
  128_bridge_arch_span_intact.stl   - Twin-Arch Romanesque Stone Bridge Span (Intact)
  129_bridge_arch_span_breached.stl - Artillery-Breached Span w/ Exposed Girders & Planks
  130_bridge_guardhouse_tower.stl   - Fortified Bridgehead Toll Gatehouse (3.1" Deck)
  131_bridge_canal_pier_buttress.stl- Fortified Canal Quay Wall & Cutwater Buttress (50 mm)

All 5 pieces print flat on Z = 0 with supports OFF, true Romanesque-parabolic arches
(matching the Syncretic Basilica aesthetic, zero pointy Gothic), recessed 6x2 mm
end-face magnet pockets, and 100% single-shell watertight manifold3d CSG meshes.
"""
import math
import os
import time
import zipfile

import manifold3d as md
import numpy as np

from generate_trench_kit import (
    BASE_DIR, OUT_DIR, box, chamfered_box, export_stl, extrude_x, extrude_y, union_all,
)
from last_vigil import MASONRY, debris, relief, stone
from townhouse import (
    corner_quoin, sandbag_stack, wall_ladder,
)
from syncretic_basilica import romanesque_arch, syncretic_orthodox_cross


def supply_crate(x, y, z0, sx=12.0, sy=10.0, sz=9.5):
    """Self-contained WWI wooden ammo/supply crate with framed corner battens and planked lid."""
    parts = [stone(x, y, z0, sx, sy, sz, 0.35)]
    bt = 1.6
    # Vertical corner battens
    for dx in (-sx * 0.5 + bt * 0.4, sx * 0.5 - bt * 0.4):
        for dy in (-sy * 0.5 + bt * 0.4, sy * 0.5 - bt * 0.4):
            parts.append(stone(x + dx, y + dy, z0, bt, bt, sz + 0.3, 0.25))
    # Top & bottom horizontal rail strips
    for dz in (0.4, sz - 2.0):
        parts.append(stone(x, y, z0 + dz, sx + 0.7, sy + 0.7, 1.5, 0.25))
    return union_all(parts)

# ---------------------------------------------------------------------------
# Shared Bridge Dimensions (Exact 50.0 mm XPS Foam Flush Deck!)
# ---------------------------------------------------------------------------
BRIDGE_W = 110.0        # Total Y width (-55 .. +55)
ROAD_HALF_W = 43.0      # 86 mm clear cobblestone roadway (fits 60 mm bases or 2x 32 mm!)
PARAPET_T = 12.0        # 12 mm thick fortified stone parapet walls
DECK_Z = 50.0           # Exact 50.0 mm deck elevation (matches 50 mm XPS foam / Deep Cut!)
PARAPET_TOP_Z = 71.0    # 21 mm chest-high stone parapet cover above road deck
SPAN_L = 150.0          # Bridge span length along X (-75 .. +75)
RAMP_L = 130.0          # Approach ramp length along X (-65 .. +65)

# Horizontal 6x2 mm magnet pockets on mating X end faces (support-free 45° peaked top!)
MAG_Y_OFFSETS = (-37.0, 37.0)
MAG_Z = 24.0


# ---------------------------------------------------------------------------
# Sculpted Bridge Primitives
# ---------------------------------------------------------------------------

def end_magnet_pocket_x(x_face, inward_sign, cy, cz):
    """
    Recessed horizontal 6.3 mm diameter x 2.3 mm deep magnet pocket on an X face,
    crowned with a 45-deg self-supporting teardrop peak so it prints cleanly without supports.
    """
    r = 3.15
    pts = []
    # Bottom half circle (pi -> 2*pi) + sides up to 45 deg + 45 deg peak
    for k in range(13):
        ang = math.pi + math.pi * (k / 12.0)  # pi .. 2*pi (bottom semicircle)
        pts.append((cy + r * math.cos(ang), cz + r * math.sin(ang)))
    # Right side up to 45-deg tangent
    pts.append((cy + r * 0.707, cz + r * 0.707))
    # 45-deg peak at top
    pts.append((cy, cz + r * 1.414))
    # Left side 45-deg tangent
    pts.append((cy - r * 0.707, cz + r * 0.707))
    x0 = x_face - 0.5 if inward_sign > 0 else x_face - 2.35
    length = 2.85
    return extrude_x(pts, length, x0)


def fdm_vault_arch_y(cx, half_w, spring_z, crown_z, base_z, y0, y1, n_seg=16, max_deg=47.0):
    """
    Support-free vaulted Romanesque bridge arch along Y=[y0, y1]:
    curves smoothly from vertical haunches up to a gentle max_deg (<=47 deg from vertical)
    beveled keystone soffit — zero flat horizontal tunnel ceiling to sag on FDM printers
    while keeping a broad, low, non-pointy Romanesque bridge silhouette!
    """
    slope = 1.0 / math.tan(math.radians(max_deg))  # dz/dx >= ~0.93
    r = half_w
    # Smooth circular haunch up to tangent angle max_deg, then straight 47-deg soffit to apex
    # Tangent point on circle of radius r: x_t = r * cos(theta), where sin(theta) = cos(max_deg)
    ang_t = math.acos(math.sin(math.radians(max_deg)))  # angle from horizontal where tangent is max_deg from vertical
    # Adjust spring_z so peak hits crown_z cleanly
    x_t = r * math.cos(ang_t)
    z_circle_t = r * math.sin(ang_t)
    z_peak_rel = z_circle_t + x_t * slope
    actual_spring = max(base_z + 4.0, crown_z - z_peak_rel)

    pts = [(cx - r, base_z)]
    # Left haunch: angle pi -> pi - ang_t
    for k in range(n_seg // 2 + 1):
        ang = math.pi - ang_t * (k / (n_seg // 2))
        pts.append((cx + r * math.cos(ang), actual_spring + r * math.sin(ang)))
    # Crisp 47-deg keystone soffit crown (never flat >52 deg!)
    pts.append((cx, actual_spring + z_peak_rel))
    # Right haunch: angle ang_t -> 0
    for k in range(n_seg // 2 + 1):
        ang = ang_t * (1.0 - k / (n_seg // 2))
        pts.append((cx + r * math.cos(ang), actual_spring + r * math.sin(ang)))
    pts.append((cx + r, base_z))
    return extrude_y(pts, y1 - y0, y0)


def corbeled_band_x(x0, x1, y_face, z_bot, z_top, proj, out_dir):
    """45-degree self-supporting corbeled stone cornice band running along X (zero flat underside!)."""
    p = min(proj, (z_top - z_bot) * 0.85)
    pts = [
        (y_face - out_dir * 2.0, z_bot),
        (y_face, z_bot),
        (y_face + out_dir * p, z_bot + p),
        (y_face + out_dir * p, z_top),
        (y_face - out_dir * 2.0, z_top),
    ]
    if out_dir < 0:
        pts = list(reversed(pts))
    return extrude_x(pts, x1 - x0, x0)


def cobblestone_deck(x0, x1, y0, y1, z_top, seed=101, thickness=6.0):
    """Weathered cobblestone roadway slab with staggered crowned stone pavers and side gutters."""
    rng = np.random.default_rng(seed)
    parts = [box(x1 - x0, y1 - y0, thickness - 0.8, x0, y0, z_top - thickness)]
    # Curb stones along Y edges
    curb_w = 5.0
    for cy in (y0 + curb_w * 0.5, y1 - curb_w * 0.5):
        cx = x0 + 0.5
        while cx < x1 - 1.5:
            cl = min(rng.uniform(13.0, 20.0), x1 - cx - 0.4)
            if cl < 3.5:
                break
            ch = rng.uniform(1.4, 2.0)
            parts.append(stone(cx + cl * 0.5, cy, z_top - 1.0, cl - 0.4, curb_w - 0.5, ch + 1.0, 0.35))
            cx += cl

    # Staggered cobblestone courses across roadway
    course_x = 6.2
    row_idx = 0
    x = x0 + 0.8
    while x < x1 - 1.2:
        w = min(course_x - 0.55, x1 - x - 0.6)
        if w < 2.2:
            break
        y = y0 + curb_w + 0.4 + (3.2 if row_idx % 2 else 0.0)
        while y < y1 - curb_w - 1.5:
            pl = min(rng.uniform(6.4, 9.2), y1 - curb_w - y - 0.4)
            if pl < 2.5:
                break
            ph = rng.uniform(0.55, 1.05)
            parts.append(stone(x + w * 0.5, y + pl * 0.5, z_top - 1.2, w, pl - 0.45, ph + 1.2, 0.25))
            y += pl
        x += course_x
        row_idx += 1
    return union_all(parts)


def ashlar_face_blocks(x0, x1, y_face, z0, z1, out_dir, seed=202, course_h=7.4, min_l=12.0, max_l=21.0):
    """Generates chipped coursed Romanesque ashlar relief blocks with 45-deg sloped bottoms (zero FDM overhang)."""
    rng = np.random.default_rng(seed)
    blocks = []
    z = z0
    row = 0
    while z < z1 - 1.2:
        h = min(course_h - 0.55, z1 - z - 0.3)
        if h < 2.2:
            break
        x = x0 + 0.4
        if row % 2 == 1:
            first = min(rng.uniform(6.5, 10.5), x1 - x - 0.5)
            if first > 3.0:
                d = rng.uniform(0.65, 1.2)
                blk = relief(x + first * 0.5, first - 0.55, 0.0, z, h, d)
                if out_dir > 0:
                    blk = blk.mirror([0, 1, 0])
                blocks.append(blk.translate([0, y_face, 0]))
                x += first
        while x < x1 - 2.0:
            bl = rng.uniform(min_l, max_l)
            if x1 - x < bl + 4.0:
                bl = x1 - x - 0.4
            if bl < 2.8:
                break
            d = rng.uniform(0.65, 1.25)
            blk = relief(x + bl * 0.5, bl - 0.55, 0.0, z, h, d)
            if out_dir > 0:
                blk = blk.mirror([0, 1, 0])
            blocks.append(blk.translate([0, y_face, 0]))
            x += bl
        z += course_h
        row += 1
    return blocks


def riveted_steel_plate(cx, y_face, cz, w, h, out_dir, thickness=1.8):
    """WWI bolted/riveted battlefield iron repair plate with 45-deg self-supporting bottom bevel."""
    plate = relief(cx, w, 0.0, cz - h * 0.5, h, thickness)
    if out_dir > 0:
        plate = plate.mirror([0, 1, 0])
    parts = [plate.translate([0, y_face, 0])]
    nx = max(2, int(round(w / 9.0)))
    for ix in range(nx):
        rx = cx - w * 0.5 + 2.4 + (w - 4.8) * (ix / max(1, nx - 1))
        for rz in (cz - h * 0.5 + 2.4, cz + h * 0.5 - 2.4):
            parts.append(md.Manifold.sphere(0.85, 8).translate([rx, y_face + out_dir * thickness, rz]))
    return union_all(parts)


def _ccw(pts):
    area = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    return pts if area > 0 else list(reversed(pts))


def cutwater_pier(cx, y_face, out_dir, width_x=22.0, proj_y=11.0, z0=0.0, z1=49.0):
    """
    Triangular pointed stone bridge cutwater pier projecting from an exterior bridge face,
    capped with a steep 55-deg pyramidal stone hood (zero overhang, authentic river bridge form).
    """
    hw = width_x * 0.5
    z_hood = z1 - 9.0
    pts = _ccw([
        (cx - hw, y_face - out_dir * 2.0),
        (cx - hw, y_face + out_dir * 2.0),
        (cx, y_face + out_dir * proj_y),
        (cx + hw, y_face + out_dir * 2.0),
        (cx + hw, y_face - out_dir * 2.0),
    ])
    base = md.Manifold.extrude(md.CrossSection([pts]), z_hood - z0).translate([0, 0, z0])
    n_steps = 8
    hood_parts = [base]
    for k in range(n_steps):
        t0 = k / n_steps
        t1 = (k + 1) / n_steps
        scale = 1.0 - 0.85 * t0
        zh0 = z_hood + t0 * (z1 - z_hood)
        zh1 = z_hood + t1 * (z1 - z_hood)
        hpts = _ccw([
            (cx - hw * scale, y_face - out_dir * 2.0),
            (cx - hw * scale, y_face + out_dir * (2.0 * scale)),
            (cx, y_face + out_dir * (proj_y * scale)),
            (cx + hw * scale, y_face + out_dir * (2.0 * scale)),
            (cx + hw * scale, y_face - out_dir * 2.0),
        ])
        hood_parts.append(md.Manifold.extrude(md.CrossSection([hpts]), (zh1 - zh0) + 0.15).translate([0, 0, zh0]))
    fpts = _ccw([
        (cx - hw - 2.2, y_face - out_dir * 2.0),
        (cx - hw - 2.2, y_face + out_dir * 3.0),
        (cx, y_face + out_dir * (proj_y + 2.8)),
        (cx + hw + 2.2, y_face + out_dir * 3.0),
        (cx + hw + 2.2, y_face - out_dir * 2.0),
    ])
    hood_parts.append(md.Manifold.extrude(md.CrossSection([fpts]), 6.5).translate([0, 0, z0]))
    return union_all(hood_parts)


def parapet_wall_segment(x0, x1, y_center, z_deck, z_top, seed=303, embrasures=(), steel_patch=None):
    """
    Fortified stone bridge parapet wall with heavy chamfered coping stones, ashlar relief,
    optional recessed firing embrasures, and optional riveted WWI steel repair patch.
    """
    parts = [box(x1 - x0, PARAPET_T, z_top - z_deck - 2.2, x0, y_center - PARAPET_T * 0.5, z_deck - 1.5)]
    out_dir = -1.0 if y_center < 0 else 1.0
    y_ext = y_center + out_dir * (PARAPET_T * 0.5)
    y_int = y_center - out_dir * (PARAPET_T * 0.5)

    # Ashlar relief both exterior & interior
    parts.extend(ashlar_face_blocks(x0, x1, y_ext, z_deck, z_top - 2.5, out_dir, seed=seed, course_h=6.2))
    parts.extend(ashlar_face_blocks(x0, x1, y_int, z_deck, z_top - 2.5, -out_dir, seed=seed + 11, course_h=6.2))

    # Heavy chamfered stone coping caps flush with parapet wall (zero overhang!)
    rng = np.random.default_rng(seed + 55)
    cx = x0 + 0.3
    while cx < x1 - 1.5:
        cl = min(rng.uniform(16.0, 24.0), x1 - cx - 0.3)
        if cl < 4.0:
            break
        parts.append(stone(cx + cl * 0.5, y_center, z_top - 3.2, cl - 0.5, PARAPET_T, 3.2, 0.55))
        cx += cl

    wall = union_all(parts)

    # Cut firing embrasures (sloped splayed sides, open top or deep notch)
    if embrasures:
        cuts = []
        for ex, ew, depth in embrasures:
            cuts.append(box(ew, PARAPET_T + 6.0, depth + 2.0, ex - ew * 0.5, y_center - PARAPET_T * 0.5 - 3.0, z_top - depth))
        wall -= union_all(cuts)

    # Optional riveted iron battle-repair plate
    if steel_patch is not None:
        sx, sw, sh = steel_patch
        wall = union_all([wall, riveted_steel_plate(sx, y_ext, z_deck + (z_top - z_deck) * 0.52, sw, sh, out_dir)])

    return wall


def steel_bollard(cx, cy, cz, h=14.0):
    """Chunky ribbed cast-iron bridgehead anti-vehicle bollard."""
    return union_all([
        md.Manifold.cylinder(2.5, 4.4, 3.8, 12).translate([cx, cy, cz]),
        md.Manifold.cylinder(h - 3.0, 3.2, 2.7, 12).translate([cx, cy, cz + 2.0]),
        md.Manifold.cylinder(2.0, 3.6, 3.2, 12).translate([cx, cy, cz + h - 3.5]),
        md.Manifold.sphere(2.7, 12).translate([cx, cy, cz + h - 1.4]),
    ])


# ---------------------------------------------------------------------------
# STL 127: Fortified Cobblestone Approach Ramp & Checkpoint (130 x 110 x 71 mm)
# ---------------------------------------------------------------------------

def build_bridge_ramp():
    """
    Rises smoothly from Z = 0 (at X = -65) up to Z = 50.0 mm (at X = +65) so flat-table
    players can drive onto the 50 mm bridge deck. Includes stepped cobblestone treads,
    coursed ashlar wing walls, sandbagged checkpoint nest, iron bollards & 6x2 magnet pockets.
    """
    x0, x1 = -RAMP_L * 0.5, RAMP_L * 0.5  # -65 .. +65
    parts = []

    # Solid structural ramp prism rising from Z=2.2 at x0 to Z=49.2 at x1 (with 14 mm level apron at top!)
    x_crest = x1 - 16.0  # +49 -> +65 is level Z=50.0 mating apron
    ramp_profile = [
        (x0, 0.0),
        (x1, 0.0),
        (x1, DECK_Z - 0.6),
        (x_crest, DECK_Z - 0.6),
        (x0 + 8.0, 4.2),
        (x0, 2.2),
    ]
    parts.append(extrude_y(ramp_profile, BRIDGE_W, -BRIDGE_W * 0.5))

    # Stepped cobblestone ramp treads so 25-60 mm miniatures stand rock-steady without sliding!
    rng = np.random.default_rng(1271)
    n_treads = 15
    dx = (x_crest - (x0 + 6.0)) / n_treads
    for i in range(n_treads):
        tx0 = x0 + 6.0 + i * dx
        tx1 = tx0 + dx + 0.8
        tz = 3.2 + (DECK_Z - 3.4) * ((i + 0.5) / n_treads)
        # Base tread step
        parts.append(box(tx1 - tx0, ROAD_HALF_W * 2.0 + 1.0, 4.5, tx0, -ROAD_HALF_W - 0.5, tz - 4.2))
        # Individual weathered stone pavers across the tread
        py = -ROAD_HALF_W + 2.0 + (2.8 if i % 2 else 0.0)
        while py < ROAD_HALF_W - 3.0:
            pl = min(rng.uniform(7.5, 11.5), ROAD_HALF_W - py - 1.2)
            if pl < 3.0:
                break
            parts.append(stone(tx0 + dx * 0.5, py + pl * 0.5, tz - 0.8, dx - 0.5, pl - 0.45, 1.35, 0.25))
            py += pl

    # Top level cobblestone apron matching span 128/129 seamlessly
    parts.append(cobblestone_deck(x_crest - 1.0, x1, -ROAD_HALF_W, ROAD_HALF_W, DECK_Z, seed=1272, thickness=6.0))

    # Stepped fortified ashlar wing-walls rising along both sides (Y = +/-49)
    for side in (-1, 1):
        yc = side * (ROAD_HALF_W + PARAPET_T * 0.5)
        y_ext = side * (BRIDGE_W * 0.5)
        y_int = side * ROAD_HALF_W
        # Sloped wing parapet rising from Z = 18 at x0 to Z = PARAPET_TOP_Z (71) at x_crest..x1
        wing_pts = [
            (x0 + 2.0, 0.0),
            (x1, 0.0),
            (x1, PARAPET_TOP_Z - 2.2),
            (x_crest - 4.0, PARAPET_TOP_Z - 2.2),
            (x0 + 14.0, 24.0),
            (x0 + 2.0, 16.0),
        ]
        wing = extrude_y(wing_pts, PARAPET_T, yc - PARAPET_T * 0.5)
        parts.append(wing)

        # Stepped ashlar relief on exterior side face (clipped cleanly to wing silhouette!)
        ext_blocks = union_all(ashlar_face_blocks(x0 + 2.0, x1, y_ext, 1.0, PARAPET_TOP_Z - 3.0, side, seed=1275 + (10 if side > 0 else 0)))
        clip_wing = extrude_y(wing_pts, PARAPET_T + 8.0, yc - PARAPET_T * 0.5 - 4.0)
        parts.append(ext_blocks ^ clip_wing)

        # Heavy chamfered coping blocks stepped down the wing wall (flush width -> zero overhang)
        for step in range(6):
            sx0 = x0 + 10.0 + step * 16.5
            sx1 = min(sx0 + 16.0, x_crest - 3.0)
            if sx1 - sx0 < 5.0:
                break
            sz = 22.0 + (PARAPET_TOP_Z - 24.5) * (step / 5.2)
            parts.append(stone((sx0 + sx1) * 0.5, yc, sz - 2.6, sx1 - sx0 - 0.4, PARAPET_T + 0.8, 3.2, 0.5))
        # Level top coping block at bridgehead end
        parts.append(stone((x_crest - 3.0 + x1) * 0.5, yc, PARAPET_TOP_Z - 3.2, x1 - (x_crest - 3.0) - 0.4, PARAPET_T + 0.8, 3.2, 0.5))

        # End-post stone pier pillar at the entry mouth (X = x0 + 8) with beveled cap
        parts.append(stone(x0 + 7.5, yc, 0.0, 15.0, PARAPET_T + 2.4, 23.0, 0.6))
        parts.append(stone(x0 + 7.5, yc, 22.5, 15.6, PARAPET_T + 3.0, 3.2, 0.65))
        # Riveted WWI steel repair shield near upper wing wall
        parts.append(riveted_steel_plate(x_crest - 12.0, y_ext, 46.0, 20.0, 14.0, side))

    # Checkpoint details: anti-vehicle steel bollards at the road mouth + sandbag checkpoint + ammo crate
    parts.append(steel_bollard(x0 + 10.0, -33.0, 3.0, h=14.0))
    parts.append(steel_bollard(x0 + 10.0, 33.0, 3.0, h=14.0))
    # Sandbag firing breastwork tucked on the right upper apron (Z = DECK_Z)
    parts.append(sandbag_stack(x_crest + 6.0, -31.0, DECK_Z - 0.5, n_bot=2, layers=2, bag_l=11.0, bag_w=7.2, bag_h=4.6, rot_z=0.0, seed=1278))
    # Supply crate on the left entry kerb
    parts.append(supply_crate(x_crest + 7.0, 32.0, DECK_Z - 0.3, sx=12.0, sy=10.0, sz=9.5))

    ramp = union_all(parts)

    # Subtract 2 recessed 6x2 mm magnet pockets on the +X mating end face (X = +65)
    mags = [end_magnet_pocket_x(x1, -1.0, my, MAG_Z) for my in MAG_Y_OFFSETS]
    ramp -= union_all(mags)

    # Trim dead-flat at Z = 0
    ramp ^= box(RAMP_L + 16.0, BRIDGE_W + 20.0, PARAPET_TOP_Z + 12.0, x0 - 8.0, -BRIDGE_W * 0.5 - 10.0, 0.0)
    return ramp


# ---------------------------------------------------------------------------
# STL 128: Twin-Arch Romanesque Stone Bridge Span — Intact (150 x 110 x 71 mm)
# ---------------------------------------------------------------------------

def build_bridge_span_intact():
    """
    Monumental 150 mm twin-arch Romanesque stone river bridge span:
      - Flush Z = 50.0 mm cobblestone deck (86 mm clear roadway)
      - Twin support-free Romanesque-parabolic arches with stepped archivolts & keystones
      - Central triangular cutwater piers on both upstream & downstream faces
      - Fortified stone parapets with firing embrasures, riveted iron plates & sandbags
      - Recessed 6x2 mm magnet pockets at both X = +/-75 mating ends
    """
    x0, x1 = -SPAN_L * 0.5, SPAN_L * 0.5  # -75 .. +75
    arch_centers = (-35.5, 35.5)
    arch_half_w = 24.0
    spring_z = 16.0
    crown_z = 44.0

    parts = []
    # Main solid masonry bridge body (Z = 0 .. DECK_Z - 1)
    parts.append(box(SPAN_L, BRIDGE_W, DECK_Z - 0.8, x0, -BRIDGE_W * 0.5, 0.0))

    # Coursed ashlar masonry relief on both upstream (-Y) and downstream (+Y) faces
    for side in (-1, 1):
        y_ext = side * (BRIDGE_W * 0.5)
        parts.extend(ashlar_face_blocks(x0, x1, y_ext, 1.0, DECK_Z - 1.5, side, seed=1280 + (5 if side > 0 else 0)))

        # Stepped Romanesque archivolt moldings & keystones around both arches
        for acx in arch_centers:
            y_lo = y_ext - 2.2 if side > 0 else y_ext - 1.8
            y_hi = y_ext + 1.8 if side > 0 else y_ext + 2.2
            parts.append(fdm_vault_arch_y(acx, arch_half_w + 5.0, spring_z, crown_z + 4.5, 0.0, y_lo, y_hi))
            # Projecting stone keystone at crown
            parts.append(stone(acx, y_ext + side * 1.1, crown_z - 1.5, 6.2, 2.8, 6.2, 0.4))
            # Impost capital blocks at arch springing line
            for s2 in (-1, 1):
                parts.append(stone(acx + s2 * (arch_half_w + 3.2), y_ext + side * 0.9, spring_z - 3.0, 6.4, 2.4, 3.4, 0.35))

        # 45-deg corbeled cornice stringcourse band right below roadway deck (zero overhang!)
        parts.append(corbeled_band_x(x0 + 0.3, x1 - 0.3, y_ext, 45.5, 50.0, 2.6, side))

        # Central pointed triangular cutwater pier between the twin arches (X = 0)
        parts.append(cutwater_pier(0.0, y_ext, side, width_x=21.0, proj_y=11.0, z0=0.0, z1=48.0))

        # End abutment vertical stone pilasters (X = +/-67)
        for px in (-67.0, 67.0):
            parts.append(stone(px, y_ext + side * 0.9, 0.0, 14.0, 2.6, PARAPET_TOP_Z - 2.0, 0.45))

        # Central parapet lookout pilaster bay above the cutwater pier
        parts.append(stone(0.0, y_ext + side * 1.1, 48.0, 22.0, 3.2, PARAPET_TOP_Z - 48.0, 0.5))

    # Cobblestone roadway deck (Z = 50.0 mm)
    parts.append(cobblestone_deck(x0, x1, -ROAD_HALF_W, ROAD_HALF_W, DECK_Z, seed=1283, thickness=6.5))

    # Fortified parapets along both sides with firing embrasures & WWI riveted steel repair patches
    parts.append(parapet_wall_segment(
        x0, x1, -(ROAD_HALF_W + PARAPET_T * 0.5), DECK_Z, PARAPET_TOP_Z,
        seed=1284, embrasures=[(-35.5, 16.0, 8.5), (35.5, 16.0, 8.5)],
        steel_patch=(-14.0, 22.0, 14.5),
    ))
    parts.append(parapet_wall_segment(
        x0, x1, (ROAD_HALF_W + PARAPET_T * 0.5), DECK_Z, PARAPET_TOP_Z,
        seed=1285, embrasures=[(-35.5, 16.0, 8.5), (35.5, 16.0, 8.5)],
        steel_patch=(16.0, 22.0, 14.5),
    ))

    # Settled sandbag firing cover tucked behind the parapet embrasures
    parts.append(sandbag_stack(-35.5, -38.0, DECK_Z - 0.5, n_bot=2, layers=2, bag_l=11.5, bag_w=7.2, bag_h=4.6, rot_z=0.0, seed=1286))
    parts.append(sandbag_stack(35.5, 38.0, DECK_Z - 0.5, n_bot=2, layers=2, bag_l=11.5, bag_w=7.2, bag_h=4.6, rot_z=0.0, seed=1287))

    bridge = union_all(parts)

    # Subtract twin support-free vaulted water arches clean through the bridge body!
    arch_cuts = [
        fdm_vault_arch_y(acx, arch_half_w, spring_z, crown_z, -2.0, -BRIDGE_W * 0.5 - 8.0, BRIDGE_W * 0.5 + 8.0)
        for acx in arch_centers
    ]
    bridge -= union_all(arch_cuts)

    # Subtract recessed 6x2 mm magnet pockets on both mating X end faces
    mags = []
    for my in MAG_Y_OFFSETS:
        mags.append(end_magnet_pocket_x(x0, 1.0, my, MAG_Z))
        mags.append(end_magnet_pocket_x(x1, -1.0, my, MAG_Z))
    bridge -= union_all(mags)

    # Trim dead-flat on Z = 0
    bridge ^= box(SPAN_L + 20.0, BRIDGE_W + 30.0, PARAPET_TOP_Z + 12.0, x0 - 10.0, -BRIDGE_W * 0.5 - 15.0, 0.0)
    return bridge


# ---------------------------------------------------------------------------
# STL 129: Artillery-Breached Bridge Span w/ Girders & Assault Planks (150 x 110 x 71 mm)
# ---------------------------------------------------------------------------

def build_bridge_span_breached():
    """
    Shell-shattered companion to Span 128:
      - Left arch intact; right arch & front-right parapet blown open by heavy siege artillery
      - Twin exposed riveted steel I-beam girders bridging the shell hole
      - Hasty WWI engineer timber assault planks laid across the girders (32 mm playable path!)
      - Continuous mud/rubble riverbed base strip underneath so the STL prints as ONE solid
        single-shell watertight mesh (COMP=1) with zero floating parts!
      - Identical X = +/-75 mating ends & 6x2 mm magnet pockets (interchangeable with 128!)
    """
    x0, x1 = -SPAN_L * 0.5, SPAN_L * 0.5
    # Start from the intact twin-arch bridge base!
    bridge = build_bridge_span_intact()

    # Carve a dramatic asymmetric artillery blast crater out of the right arch deck & south parapet!
    # Keep X > +58 solid so the +X mating end face & its 2 magnet pockets stay 100% intact!
    blast_cuts = [
        # Main breach crater through the right arch crown (X = +16 .. +54, Y = -58 .. +24)
        md.Manifold.cylinder(42.0, 21.0, 25.0, 18).translate([35.0, -8.0, 36.0]),
        md.Manifold.cylinder(42.0, 16.0, 20.0, 16).translate([28.0, -28.0, 38.0]),
        md.Manifold.cylinder(38.0, 15.0, 19.0, 16).translate([43.0, -26.0, 38.0]),
        # Blow out the south (-Y) parapet wall across the blast zone (X = +12 .. +56)
        box(44.0, 24.0, 34.0, 12.0, -64.0, 44.0),
        # Jagged nick in the north (+Y) parapet above the blast
        md.Manifold.cylinder(26.0, 11.0, 14.0, 12).translate([36.0, 50.0, 56.0]),
    ]
    bridge -= union_all(blast_cuts)

    additions = [bridge]

    # Solid sunken mud & fallen-masonry rubble bed spanning the right arch floor (keeps COMP=1 & dresses the riverbed!)
    additions.append(box(56.0, BRIDGE_W - 6.0, 4.2, 8.0, -(BRIDGE_W - 6.0) * 0.5, 0.0))
    additions.append(union_all(debris(1291, 35.0, -10.0, 22.0, 22)).translate([0, 0, 3.2]))
    additions.append(union_all(debris(1292, 34.0, -34.0, 18.0, 16)).translate([0, 0, 3.2]))

    # Two heavy WWI steel I-beam bridge girders spanning cleanly across the shell breach (X = +10 .. +60)
    # Supported by solid masonry on both ends + 45-deg knee-braces!
    for gy in (-24.0, 2.0):
        girder_pts = [
            (gy - 2.6, 45.0),
            (gy + 2.6, 45.0),
            (gy + 2.6, 46.2),
            (gy + 1.3, 47.5),
            (gy + 1.3, 48.3),
            (gy + 2.8, 49.6),
            (gy + 2.8, 50.6),
            (gy - 2.8, 50.6),
            (gy - 2.8, 49.6),
            (gy - 1.3, 48.3),
            (gy - 1.3, 47.5),
            (gy - 2.6, 46.2),
        ]
        additions.append(extrude_x(girder_pts, 52.0, 9.0))
        for end_x, dir_x in ((13.0, 1.0), (57.0, -1.0)):
            brace_pts = [
                (end_x, 31.0),
                (end_x + dir_x * 3.5, 31.0),
                (end_x + dir_x * 16.0, 45.5),
                (end_x + dir_x * 11.5, 45.5),
            ]
            if dir_x < 0:
                brace_pts = list(reversed(brace_pts))
            additions.append(extrude_y(brace_pts, 4.2, gy - 2.1))

    # Hasty WWI engineer timber assault planks laid across the exposed girders (playable 32 mm walkway!)
    rng = np.random.default_rng(1295)
    for i in range(9):
        px = 14.5 + i * 4.85
        plen = rng.uniform(34.0, 40.0)
        py_off = -11.0 + rng.uniform(-2.0, 2.0)
        plank = stone(px, py_off, 50.2, 4.1, plen, 2.0, 0.25)
        additions.append(plank)

    # Desperate sandbag barricade thrown up behind the breach on the intact left deck!
    additions.append(sandbag_stack(2.0, -14.0, DECK_Z - 0.5, n_bot=3, layers=2, bag_l=11.0, bag_w=7.2, bag_h=4.6, rot_z=78.0, seed=1296))
    additions.append(supply_crate(-16.0, 26.0, DECK_Z - 0.4, sx=12.0, sy=10.0, sz=9.5))

    breached = union_all(additions)
    # Re-ensure magnet pockets on both ends are crisp & clear
    mags = []
    for my in MAG_Y_OFFSETS:
        mags.append(end_magnet_pocket_x(x0, 1.0, my, MAG_Z))
        mags.append(end_magnet_pocket_x(x1, -1.0, my, MAG_Z))
    breached -= union_all(mags)
    breached ^= box(SPAN_L + 20.0, BRIDGE_W + 30.0, PARAPET_TOP_Z + 12.0, x0 - 10.0, -BRIDGE_W * 0.5 - 15.0, 0.0)
    return breached


# ---------------------------------------------------------------------------
# STL 130: Fortified Bridgehead Toll Gatehouse Tower (110 x 110 x 118 mm)
# ---------------------------------------------------------------------------

def build_bridge_guardhouse():
    """
    Fortified Romanesque-WWI Bridgehead Toll & Bastion Gatehouse (110 x 110 x 118 mm):
      - Matches exact 110 mm bridge width — place at either bridgehead (on table or 50 mm foam!)
      - Pass-through 48 mm-wide x 52 mm-high vaulted archway front-to-back (fits 40 mm bases!)
      - Coursed ashlar walls, heavy corner quoins, WWI firing loopholes, rear iron climb ladder
      - Playable 78.0 mm (3.07") rooftop firing deck (Trench Crusade Elevation & Diving Charge!)
      - 45-deg corbeled battlements, sandbag parapet cover & Syncretic Orthodox Cross finial!
    """
    W = 110.0       # Y width (-55 .. +55, matches bridge!)
    L = 96.0        # X depth (-48 .. +48)
    DECK_TOP = 78.0 # 3.07" Elevation & Diving Charge deck!
    CREN_TOP = 98.0 # Chest-high rooftop battlements
    WALL_T = 10.0

    parts = []
    # Flat cobble ground slab (Z = 0 .. 2.8)
    parts.append(cobblestone_deck(-L * 0.5, L * 0.5, -W * 0.5, W * 0.5, 2.8, seed=1301, thickness=2.8))

    # Solid tower shell from Z = 2.0 to DECK_TOP (hollow pass-through archway cut below!)
    parts.append(box(L, W, DECK_TOP - 2.0, -L * 0.5, -W * 0.5, 2.0))

    # Heavy ashlar stonework on all 4 exterior faces
    for side in (-1, 1):
        parts.extend(ashlar_face_blocks(-L * 0.5, L * 0.5, side * W * 0.5, 2.0, DECK_TOP - 2.0, side, seed=1302 + (4 if side > 0 else 0)))
    # X faces via 90° rotated ashlar blocks
    for side in (-1, 1):
        xblocks = union_all(ashlar_face_blocks(-W * 0.5, W * 0.5, 0.0, 2.0, DECK_TOP - 2.0, 1.0, seed=1309 + (4 if side > 0 else 0)))
        if side > 0:
            xblocks = xblocks.rotate([0, 0, -90]).translate([L * 0.5, 0, 0])
        else:
            xblocks = xblocks.rotate([0, 0, 90]).translate([-L * 0.5, 0, 0])
        parts.append(xblocks)

    # Heavy corner quoins on all 4 corners
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(corner_quoin(sx * (L * 0.5), sy * (W * 0.5), 2.0, CREN_TOP - 2.0, w=10.2, seed=1300 + sx * 3 + sy * 7))

    # Stepped Romanesque archivolt frames around front (-X) & rear (+X) pass-through gate arches
    for side in (-1, 1):
        arch_ring = fdm_vault_arch_y(0.0, 28.5, 28.0, 58.0, 2.0, -2.2, 2.2)
        arch_ring = arch_ring.rotate([0, 0, 90]).translate([side * (L * 0.5 + 0.3), 0, 0])
        parts.append(arch_ring)
        parts.append(stone(side * (L * 0.5 + 1.4), 0.0, 54.0, 3.2, 6.4, 6.8, 0.4))

    # Smooth 45-deg self-supporting corbeled flare supporting the 3.1" rooftop watch deck (zero flat steps!)
    for side in (-1, 1):
        parts.append(corbeled_band_x(-L * 0.5 - 3.2, L * 0.5 + 3.2, side * W * 0.5, 72.0, 78.0, 3.2, side))
        xband = corbeled_band_x(-W * 0.5 - 3.2, W * 0.5 + 3.2, 0.0, 72.0, 78.0, 3.2, 1.0)
        xband = xband.rotate([0, 0, -90 if side > 0 else 90]).translate([side * L * 0.5, 0, 0])
        parts.append(xband)

    # Rooftop weathered flagstone deck (Z = 78.0)
    parts.append(cobblestone_deck(-L * 0.5 + 6.0, L * 0.5 - 6.0, -W * 0.5 + 6.0, W * 0.5 - 6.0, DECK_TOP + 0.4, seed=1305, thickness=3.0))

    # Rooftop crenellated battlements around perimeter (Z = 78 .. 98) with merlons & firing embrasures!
    rooftop_walls = []
    for sx in (-1, 1):
        xw = box(WALL_T, W + 6.0, CREN_TOP - DECK_TOP, sx * (L * 0.5 + 3.0 - WALL_T * 0.5) - WALL_T * 0.5, -(W * 0.5 + 3.0), DECK_TOP - 1.0)
        rooftop_walls.append(xw)
    for sy in (-1, 1):
        yw = box(L + 6.0, WALL_T, CREN_TOP - DECK_TOP, -(L * 0.5 + 3.0), sy * (W * 0.5 + 3.0 - WALL_T * 0.5) - WALL_T * 0.5, DECK_TOP - 1.0)
        rooftop_walls.append(yw)

    battlements = union_all(rooftop_walls)
    emb_cuts = [
        box(24.0, 20.0, 12.0, -L * 0.5 - 10.0, -28.0, CREN_TOP - 10.0),
        box(24.0, 20.0, 12.0, -L * 0.5 - 10.0, 8.0, CREN_TOP - 10.0),
        box(24.0, 20.0, 12.0, L * 0.5 - 14.0, -28.0, CREN_TOP - 10.0),
        box(24.0, 20.0, 12.0, L * 0.5 - 14.0, 8.0, CREN_TOP - 10.0),
        box(20.0, 24.0, 12.0, -26.0, W * 0.5 - 12.0, CREN_TOP - 10.0),
        box(20.0, 24.0, 12.0, 6.0, W * 0.5 - 12.0, CREN_TOP - 10.0),
        box(20.0, 24.0, 12.0, -26.0, -W * 0.5 - 12.0, CREN_TOP - 10.0),
        box(18.0, 24.0, 21.0, 14.0, -W * 0.5 - 12.0, DECK_TOP + 0.5),
    ]
    battlements -= union_all(emb_cuts)
    parts.append(battlements)

    # Rooftop sandbags, ammo crate, riveted front gun-shield & Syncretic Orthodox Cross finial!
    parts.append(sandbag_stack(-L * 0.5 + 11.0, 0.0, DECK_TOP - 0.2, n_bot=3, layers=2, bag_l=12.0, bag_w=7.5, bag_h=4.6, rot_z=90.0, seed=1306))
    parts.append(supply_crate(24.0, 30.0, DECK_TOP - 0.2, sx=13.0, sy=10.5, sz=9.5))
    parts.append(syncretic_orthodox_cross(-L * 0.5 + 2.0, 0.0, CREN_TOP - 1.0, scale=0.82))

    # Exterior flush iron climb ladder on the -Y flank climbing from Z=2.5 right into the rooftop gap!
    ladder = wall_ladder(0.0, 0.0, 2.5, DECK_TOP + 1.5, facing_x=-1, width=12.0).rotate([0, 0, 90]).translate([23.0, -W * 0.5 - 0.2, 0.0])
    parts.append(ladder)

    tower = union_all(parts)

    # Cut the wide pass-through support-free vaulted gate tunnel (48 mm wide x 54 mm tall)
    gate_cut = fdm_vault_arch_y(0.0, 24.0, 28.0, 54.0, 2.8, -L * 0.5 - 12.0, L * 0.5 + 12.0)
    gate_cut = gate_cut.rotate([0, 0, 90])
    slit_cuts = [
        fdm_vault_arch_y(-22.0, 4.5, 32.0, 43.0, 24.0, -W * 0.5 - 6.0, -W * 0.5 + 6.0),
        fdm_vault_arch_y(-22.0, 4.5, 32.0, 43.0, 24.0, W * 0.5 - 6.0, W * 0.5 + 6.0),
        fdm_vault_arch_y(22.0, 4.5, 32.0, 43.0, 24.0, W * 0.5 - 6.0, W * 0.5 + 6.0),
    ]
    tower -= union_all([gate_cut, *slit_cuts])

    # Trim dead-flat on Z = 0
    tower ^= box(L + 24.0, W + 24.0, CREN_TOP + 35.0, -L * 0.5 - 12.0, -W * 0.5 - 12.0, 0.0)
    return tower


# ---------------------------------------------------------------------------
# STL 131: Fortified Canal Quay Wall & Cutwater Buttress (120 x 68 x 58 mm)
# ---------------------------------------------------------------------------

def build_canal_quay_buttress():
    """
    Fortified River/Canal Quay Wall & Cutwater Buttress (120 x 68 x 58 mm):
      - Exact 50.0 mm masonry quay top (dead flush with 50 mm XPS foam & bridge deck!)
      - Flat glue-keyed rear face (+Y) to bond cleanly onto 50 mm XPS foam canal banks,
        OR stand freestanding on a flat table as a fortified riverbank / pier!
      - Stepped stone waterline embankment, projecting triangular cutwater buttress,
        stone landing steps descending to the water, cast-iron mooring rings, and top
        sandbag breastwork + barbed-wire stakes (Z = 50 .. 58 mm).
    """
    L = 120.0
    D = 56.0  # Main masonry quay depth (Y = -28 .. +28)
    parts = []

    # Main masonry quay core (Z = 0 .. 50.0)
    parts.append(box(L, D, DECK_Z, -L * 0.5, -D * 0.5, 0.0))

    # Sloped mud & cobble waterline apron in front (-Y = -40 .. -26)
    apron_pts = [
        (-D * 0.5 - 12.0, 0.0),
        (-D * 0.5 + 2.0, 0.0),
        (-D * 0.5 + 2.0, 8.5),
        (-D * 0.5 - 5.0, 6.2),
        (-D * 0.5 - 12.0, 2.0),
    ]
    parts.append(extrude_x(apron_pts, L, -L * 0.5))

    # Coursed Romanesque ashlar face along waterfront (-Y = -28)
    parts.extend(ashlar_face_blocks(-L * 0.5, L * 0.5, -D * 0.5, 3.0, DECK_Z - 2.5, -1.0, seed=1311))

    # Projecting central triangular cutwater buttress (X = -12)
    parts.append(cutwater_pier(-14.0, -D * 0.5, -1.0, width_x=22.0, proj_y=12.0, z0=0.0, z1=48.5))

    # Stepped stone water-landing stairs descending along the right side (X = +12 .. +54)
    for step in range(7):
        sz = 6.0 + step * 6.0
        sy = -D * 0.5 - 8.0 + step * 1.1
        parts.append(stone(16.0 + step * 5.2, sy, 0.0, 6.2, 8.5, sz, 0.35))

    # Heavy cobblestone quay deck surface (Z = 50.0)
    parts.append(cobblestone_deck(-L * 0.5, L * 0.5, -D * 0.5 + 1.0, D * 0.5 - 1.0, DECK_Z, seed=1312, thickness=5.0))

    # Cast-iron bollards & mooring plates along the quay edge
    parts.append(steel_bollard(-44.0, -D * 0.5 + 7.5, DECK_Z - 0.5, h=11.0))
    parts.append(steel_bollard(46.0, -D * 0.5 + 7.5, DECK_Z - 0.5, h=11.0))

    # Fortified sandbag firing breastwork along the front edge (Z = 50 .. 58)
    parts.append(sandbag_stack(-22.0, -D * 0.5 + 9.0, DECK_Z - 0.4, n_bot=3, layers=2, bag_l=12.0, bag_w=7.5, bag_h=4.6, rot_z=0.0, seed=1313))
    parts.append(sandbag_stack(24.0, -D * 0.5 + 9.0, DECK_Z - 0.4, n_bot=2, layers=1, bag_l=12.0, bag_w=7.5, bag_h=4.6, rot_z=0.0, seed=1314))
    parts.append(supply_crate(-42.0, 12.0, DECK_Z - 0.3, sx=12.0, sy=10.0, sz=9.0))

    # Waterline rubble stones along the front apron
    parts.append(union_all(debris(1315, -40.0, -D * 0.5 - 6.0, 14.0, 12)).translate([0, 0, 2.2]))

    quay = union_all(parts)

    # Cut rear PVA glue keying grooves on the dead-flat +Y foam-mating face (Y = +28)
    grooves = []
    for gx in (-42.0, -18.0, 6.0, 30.0, 48.0):
        grooves.append(box(4.0, 3.0, DECK_Z - 6.0, gx - 2.0, D * 0.5 - 1.6, 3.0))
    quay -= union_all(grooves)

    # Trim dead-flat on Z = 0 and clean +Y = +28 foam back
    quay ^= box(L + 8.0, D + 24.0, DECK_Z + 22.0, -L * 0.5 - 4.0, -D * 0.5 - 24.0, 0.0)
    return quay


# ---------------------------------------------------------------------------
# Build & Package All 5 Bridge STLs + stl/fortified_bridge.zip
# ---------------------------------------------------------------------------

BRIDGE_PIECES = [
    ("127_bridge_ramp_approach.stl", build_bridge_ramp),
    ("128_bridge_arch_span_intact.stl", build_bridge_span_intact),
    ("129_bridge_arch_span_breached.stl", build_bridge_span_breached),
    ("130_bridge_guardhouse_tower.stl", build_bridge_guardhouse),
    ("131_bridge_canal_pier_buttress.stl", build_canal_quay_buttress),
]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    t0 = time.time()
    built = []
    for fname, builder in BRIDGE_PIECES:
        ts = time.time()
        mesh = builder()
        out_path = os.path.join(OUT_DIR, fname)
        export_stl(mesh, fname)
        built.append(out_path)
        print(f"  -> {fname} built in {time.time() - ts:.1f}s")

    # Package 1-click Bridge Kit ZIP
    zip_path = os.path.join(OUT_DIR, "fortified_bridge.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for p in built:
            zf.write(p, arcname=os.path.basename(p))
    mb = os.path.getsize(zip_path) / (1024 * 1024)
    print(f"\nPackaged {zip_path} ({len(built)} STLs, {mb:.2f} MB) in {time.time() - t0:.1f}s")


if __name__ == "__main__":
    main()
