#!/usr/bin/env python3
"""
Trench Crusade - 50 mm Foam-Core Sunken Trench Works Generator (FC-50 High-Poly)
================================================================================
Generates 16 high-polygon, single-shell watertight, zero-support FDM STL modules
(pieces 50-65) engineered specifically to wrap around standard 50 mm (2 inch)
XPS insulation foam blocks so players can fill large raised No-Man's-Land
plateaus and bastions with cheap foam instead of solid printed earth.

Exact Modular FC-50 Standard (mm):
  - Foam Block Height Datum : Z =  0.0 .. 50.0 mm (flush with 50 mm / 2" XPS!)
  - Playable Firestep       : Y =  0.0 .. 32.0 mm, Z = 0.0 .. 16.0 mm (32 mm bases)
  - Structural Revetment    : Y = 32.0 .. 46.0 mm, Z = 0.0 .. 50.0 mm (14 mm core)
  - Dead-Flat Foam Face     : Y = 46.0 mm, Z = 0.0 .. 50.0 mm (with recessed
                              34-deg beveled vertical adhesive keying flutes)
  - Parapet Crest           : Z = 50.0 .. 60-66 mm along the trench edge,
                              sloping cleanly back to Z = 50.0 mm at Y = 46.0 mm
                              (zero rear overhang -> 100% support-free FDM!)
  - 60 mm Foam Grid         : Straight walls = 120 mm, Half-spacer = 60 mm,
                              Outer 90-deg foam corner = 60 x 60 mm internal
                              foam socket -> wraps ANY 60 mm multiple XPS block
                              (120, 180, 240, 300, 360... mm) with zero gaps!
"""

import math
import os
import time
import zipfile
import numpy as np
import manifold3d as m3d

from generate_trench_kit import (
    OUT_DIR,
    BASE_DIR,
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
    make_rubble_stones,
    make_firestep,
    make_corrugated_sheet,
    make_timber_post,
    make_iron_cross,
    make_gothic_arch_prism,
    make_ammo_crate,
    make_standing_shell,
    export_stl,
)

# ---------------------------------------------------------------------------
# FC-50 Foam-Core Shared Constants (mm)
# ---------------------------------------------------------------------------
FC_LEN = 120.0
FC_HALF = 60.0
FC_Y_STEP = 32.0     # Playable firestep width (fits 25 mm & 32 mm bases flat)
FC_Y_FOAM = 46.0     # Flat rear mating plane against 50 mm XPS foam block
FC_H_STEP = 16.0     # Firestep deck height (leaves 34 mm to 50 mm foam top)
FC_H_FOAM = 50.0     # Standard 50 mm / 2" XPS foam block thickness


# ---------------------------------------------------------------------------
# FC-50 Shared Helpers (Zero Overhang + Dead-Flat Foam Mating Plane)
# ---------------------------------------------------------------------------

def make_glue_key_cutters_y(xs, y_plane=FC_Y_FOAM, z_top=46.0, width=5.0, depth=1.3, face_pos_y=True):
    """
    Vertical PVA / hot-glue keying flutes on the flat foam-mating rear face.
    Top terminates in a 34-deg upward bevel (dz = 1.9 * depth) -> 0% overhang!
    """
    cutters = []
    s = 1.0 if face_pos_y else -1.0
    bevel_h = depth * 1.65
    for cx in xs:
        prof = [
            [y_plane - s * depth, -0.5],
            [y_plane + s * 1.5, -0.5],
            [y_plane + s * 1.5, z_top + bevel_h],
            [y_plane, z_top + bevel_h],
            [y_plane - s * depth, z_top],
        ]
        cutters.append(extrude_x(prof, width, x0=cx - width * 0.5))
    return cutters


def make_glue_key_cutters_x(ys, x_plane=FC_Y_FOAM, z_top=46.0, width=5.0, depth=1.3, face_pos_x=True):
    """Same vertical adhesive keying flutes for X-aligned foam mating faces."""
    cutters = []
    s = 1.0 if face_pos_x else -1.0
    bevel_h = depth * 1.65
    for cy in ys:
        prof = [
            [x_plane - s * depth, -0.5],
            [x_plane + s * 1.5, -0.5],
            [x_plane + s * 1.5, z_top + bevel_h],
            [x_plane, z_top + bevel_h],
            [x_plane - s * depth, z_top],
        ]
        # extrude_y extrudes XZ profile along Y from y0..y0+depth
        cutters.append(extrude_y(prof, width, y0=cy - width * 0.5))
    return cutters


def make_fc_wall_core(length=FC_LEN, x0=0.0, h_wall=FC_H_FOAM, y_front=FC_Y_STEP, y_back=FC_Y_FOAM):
    """Solid structural revetment core (Y = y_front..y_back, Z = 0..h_wall)."""
    return box(length, y_back - y_front, h_wall, x=x0, y=y_front, z=0.0)


def make_fc_parapet_mud_crest(x0=0.0, x1=FC_LEN, y_front=FC_Y_STEP, y_back=FC_Y_FOAM,
                              z_foam=FC_H_FOAM, h_lip=5.2, seed=401):
    """
    Sculpted mud/earth parapet lip along the top of the 50 mm wall that rises to
    (z_foam + h_lip) near the front and slopes cleanly back to EXACT z_foam at y_back
    so it meets the top of a 50 mm XPS foam block flush with ZERO rear overhang!
    """
    prof = [
        [y_front, z_foam - 3.0],
        [y_back, z_foam - 3.0],
        [y_back, z_foam],
        [y_back - 3.0, z_foam + h_lip * 0.52],
        [y_front + 4.5, z_foam + h_lip],
        [y_front, z_foam + h_lip * 0.65],
    ]
    crest = extrude_x(prof, x1 - x0, x0=x0).refine_to_length(2.4)

    def _warp(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        m_end = smoothstep(x0, x0 + 6.0, x) * smoothstep(x1, x1 - 6.0, x)
        m_top = smoothstep(z_foam - 1.5, z_foam + 1.5, z)
        m_back = smoothstep(y_back - 0.6, y_back - 3.5, y)
        m = m_end * m_top * m_back
        n = fbm3(x * 0.08, y * 0.14, z * 0.14, octaves=3, seed=seed)
        p[:, 2] += n * 1.15 * m
        return p

    return crest.warp_batch(_warp)


def finalize_fc_straight(parts, length=FC_LEN, x0=0.0, y_min=-10.0, y_foam=FC_Y_FOAM,
                         z_max=82.0, glue_xs=None, cutters=None):
    """
    Unions all parts, subtracts optional detail cutters and vertical rear glue
    flutes, and trims strictly to flush modular ends [x0, x0+length] and
    dead-flat vertical foam mating face Y = y_foam!
    """
    solid = union_all(parts)
    all_cuts = list(cutters) if cutters else []
    if glue_xs is None:
        if length >= 100.0:
            glue_xs = [x0 + 24.0, x0 + length * 0.5, x0 + length - 24.0]
        else:
            glue_xs = [x0 + length * 0.30, x0 + length * 0.70]
    if glue_xs:
        all_cuts.extend(make_glue_key_cutters_y(glue_xs, y_plane=y_foam, z_top=FC_H_FOAM - 4.0))
    if all_cuts:
        solid = diff_all(solid, all_cuts)
    bounds = box(length, y_foam - y_min, z_max, x=x0, y=y_min, z=0.0)
    return m3d.Manifold.batch_boolean([solid, bounds], m3d.OpType.Intersect)


def make_riveted_plate_y(w, h, thick, cx, y_wall, z_bot, face_neg_y=True, n_riv_x=4, n_riv_z=3):
    """Bolted industrial steel bulkhead plate with 37-deg corbel bottom and bevel rivets."""
    parts = [corbel_plate_y(w, thick, h, cx, y_wall, z_bot, face_neg_y=face_neg_y, top_bevel=0.55)]
    s = -1.0 if face_neg_y else 1.0
    y_face = y_wall + s * thick
    for rx in np.linspace(cx - w * 0.40, cx + w * 0.40, n_riv_x):
        for rz in np.linspace(z_bot + 2.4, z_bot + h - 2.4, n_riv_z):
            riv = make_rivet(0.85, 0.75)
            if not face_neg_y:
                riv = riv.rotate([0.0, 0.0, 180.0])
            parts.append(riv.translate([rx, y_face, rz]))
    return parts


def make_bevel_rung_ladder(cx, y_wall, z0, z1, width=16.5, rung_step=6.8):
    """
    Support-free vertical iron assault ladder mounted flush onto a trench wall
    at y_wall (facing -Y). Every rung has a 37-deg upward underside corbel bevel!
    """
    parts = []
    # Side rails
    for sx in [-width * 0.5, width * 0.5]:
        parts.append(corbel_plate_y(2.4, 2.8, z1 - z0, cx + sx, y_wall, z0, face_neg_y=True, top_bevel=0.5))
    # Horizontal corbelled rungs
    z = z0 + 3.2
    while z < z1 - 2.0:
        parts.append(corbel_plate_y(width - 1.2, 2.3, 1.9, cx, y_wall, z, face_neg_y=True, top_bevel=0.45))
        z += rung_step
    return parts


# ===========================================================================
# PIECE 40: Corrugated Iron & Timber 50 mm Foam-Core Revetment Wall
# ===========================================================================
def build_40_fc_wall_corrugated_revetment():
    parts = [
        make_fc_wall_core(FC_LEN),
        make_firestep(FC_LEN, FC_Y_STEP, FC_H_STEP, seed=4001, style="planks"),
        make_fc_parapet_mud_crest(0.0, FC_LEN, seed=4002),
    ]

    # 3 overlapping high-res corrugated iron sheets from firestep to 50 mm foam rim
    panels = [
        (0.0, 42.0, FC_Y_STEP - 1.1, FC_H_STEP - 1.0, FC_H_FOAM + 0.5, 401),
        (39.0, 82.0, FC_Y_STEP - 1.7, FC_H_STEP - 1.0, FC_H_FOAM + 0.3, 402),
        (79.0, FC_LEN, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.5, 403),
    ]
    for x0, x1, yf, z0, z1, sd in panels:
        parts.append(make_corrugated_sheet(x0, x1, yf, z0, z1, pitch=6.5, amp=1.35, thick=3.2, seed=sd))

    # Horizontal steel waler straps with 37-deg corbel undersides + bevel rivets
    for sz in [25.5, 42.5]:
        parts.append(corbel_plate_y(FC_LEN - 0.8, 2.7, 3.0, FC_LEN * 0.5, FC_Y_STEP - 0.3, sz - 1.4, face_neg_y=True))
        for rx in np.linspace(10.0, FC_LEN - 10.0, 10):
            parts.append(make_rivet(0.95, 0.80).translate([rx, FC_Y_STEP - 3.0, sz + 0.1]))

    # 4 heavy hewn vertical timber posts + bracket collars + 42-deg firestep knee braces
    for i, px in enumerate([7.0, 41.0, 79.0, 113.0]):
        parts.append(make_timber_post(px, FC_Y_STEP - 2.3, FC_H_STEP - 2.0, FC_H_FOAM + 3.0, size=7.2, seed=410 + i))
        for bz in [25.5, 42.5]:
            parts.append(corbel_plate_y(8.4, 1.3, 3.2, px, FC_Y_STEP - 5.8, bz - 1.5, face_neg_y=True))
            for sx in [-3.8, 3.8]:
                parts.append(corbel_plate_y(1.2, 7.2, 3.2, px + sx, FC_Y_STEP + 1.0, bz - 1.5, face_neg_y=True))
        brace = extrude_x([
            [FC_Y_STEP - 11.5, FC_H_STEP - 1.0],
            [FC_Y_STEP - 3.5, FC_H_STEP - 1.0],
            [FC_Y_STEP - 3.5, FC_H_STEP + 11.0],
            [FC_Y_STEP - 11.5, FC_H_STEP + 1.8],
        ], 5.2, x0=px - 2.6)
        parts.append(weather_wood(brace, amp=0.22, axis="z", seed=420 + i, max_edge=2.6))

    # Double-course burlap sandbag parapet seated cleanly inside Y=33..45.5 (<= FC_Y_FOAM!)
    parts.extend(make_sandbag_parapet(
        2.0, FC_LEN - 2.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.5,
        courses=2, seed=409, bag_len=23.0, bag_w=11.4, bag_h=7.4, with_plinth=True
    ))

    return finalize_fc_straight(parts)


# ===========================================================================
# PIECE 41: Heavy Timber Cribbing & Drainage 50 mm Foam-Core Wall
# ===========================================================================
def build_41_fc_wall_timber_cribbing():
    parts = [
        make_fc_wall_core(FC_LEN),
        make_firestep(FC_LEN, FC_Y_STEP, FC_H_STEP, seed=4101, style="planks"),
        make_fc_parapet_mud_crest(0.0, FC_LEN, seed=4102, h_lip=4.8),
    ]

    # Stacked rough-hewn horizontal timber logs along interior wall face (Z = 16..50)
    # Uniform depth (monotonically flush -> ZERO horizontal log-step overhangs!)
    rng = np.random.default_rng(4103)
    z_cur = FC_H_STEP - 0.5
    row = 0
    while z_cur < FC_H_FOAM - 1.0:
        log_h = rng.uniform(5.2, 6.0)
        if z_cur + log_h > FC_H_FOAM + 1.2:
            log_h = FC_H_FOAM + 1.0 - z_cur
        split_x = rng.uniform(34.0, 86.0)
        for j, (x0, x1) in enumerate([(0.0, split_x - 0.4), (split_x + 0.4, FC_LEN)]):
            log_d = 5.6
            log = chamfered_box(x1 - x0, log_d, log_h, ch=0.65)
            log = weather_wood(log, amp=0.24, axis="x", seed=4110 + row * 11 + j, max_edge=2.5)
            parts.append(log.translate([(x0 + x1) * 0.5, FC_Y_STEP + 0.6 - log_d * 0.25, z_cur]))
        z_cur += log_h - 0.55
        row += 1

    # Recessed drainage culvert grate (peaked 37-deg roof -> 0% overhang!)
    culvert_prof = [
        [48.0, 2.0],
        [72.0, 2.0],
        [72.0, 5.5],
        [60.0, 14.5],
        [48.0, 5.5],
    ]
    culvert_cut = extrude_y(culvert_prof, 7.5, y0=-1.5)

    # Recessed ammo cubby niche (peaked 37-deg vaulted top -> 0% overhang!)
    cubby_prof = [
        [25.5, 22.0],
        [44.5, 22.0],
        [44.5, 31.0],
        [35.0, 42.5],
        [25.5, 31.0],
    ]
    cubby_cut = extrude_y(cubby_prof, 7.5, y0=FC_Y_STEP - 3.0)

    # 3 Heavy timber stanchions + iron bolt washers
    for i, px in enumerate([10.0, 60.0, 110.0]):
        parts.append(make_timber_post(px, FC_Y_STEP - 2.6, FC_H_STEP - 2.0, FC_H_FOAM + 3.2, size=8.0, seed=4140 + i))
        for bz in [24.0, 35.0, 45.0]:
            parts.append(corbel_plate_y(4.0, 1.2, 3.6, px, FC_Y_STEP - 6.5, bz - 1.8, face_neg_y=True))
            parts.append(make_rivet(1.0, 0.8).translate([px, FC_Y_STEP - 7.7, bz]))

    carved = diff_all(union_all(parts), [culvert_cut, cubby_cut])
    details = [carved]

    # Culvert header & grate bars installed inside carved culvert
    details.append(corbel_plate_y(32.0, 1.8, 2.2, 60.0, 0.0, 11.4, face_neg_y=True))
    for gx in np.linspace(49.5, 70.5, 6):
        details.append(box(1.5, 2.2, 9.8, x=gx - 0.75, y=0.6, z=1.6))

    # Cubby sill + two standing brass artillery shells tucked inside!
    details.append(corbel_plate_y(24.0, 4.0, 2.2, 35.0, FC_Y_STEP, 20.0, face_neg_y=True))
    details.append(make_standing_shell(radius=2.2, height=11.2).translate([31.0, FC_Y_STEP - 0.5, 21.8]))
    details.append(make_standing_shell(radius=2.2, height=11.2).translate([38.5, FC_Y_STEP - 0.5, 21.8]))

    # Pilgrim Cross mounted on the right timber stanchion parapet crest
    details.append(make_iron_cross(90.0, FC_Y_STEP + 5.8, FC_H_FOAM + 1.0, height=16.5, width=10.0, thick=3.2, double_bar=True, root_ext=4.0))

    # Sandbags on left & right of cross
    details.extend(make_sandbag_parapet(2.0, 80.0, y_center=FC_Y_STEP + 6.5, z_base=FC_H_FOAM + 0.3,
                                        courses=2, seed=4155, bag_len=22.5, bag_w=11.2, bag_h=7.2))
    details.extend(make_sandbag_parapet(98.0, FC_LEN - 2.0, y_center=FC_Y_STEP + 6.5, z_base=FC_H_FOAM + 0.3,
                                        courses=1, seed=4156, bag_len=20.0, bag_w=11.2, bag_h=7.2, with_plinth=False))

    return finalize_fc_straight(details)


# ===========================================================================
# PIECE 42: New Antioch Riveted Steel Bulkhead 50 mm Foam-Core Wall
# ===========================================================================
def build_42_fc_wall_riveted_steel_bulkhead():
    core = weather_stone(make_fc_wall_core(FC_LEN), amp=0.14, freq=0.18, seed=4200, max_edge=2.6, keep_x_ends=(0.0, FC_LEN))
    parts = [
        core,
        make_firestep(FC_LEN, FC_Y_STEP, FC_H_STEP, seed=4201, style="iron_concrete"),
    ]

    # 3 heavy armored bulkhead panels with battle-scarred rolled steel surface + double rivet rows
    for idx, cx in enumerate([20.0, 60.0, 100.0]):
        plate = corbel_plate_y(36.4, 2.5, 31.5, cx, FC_Y_STEP, FC_H_STEP + 1.0, face_neg_y=True, top_bevel=0.55)
        parts.append(weather_stone(plate, amp=0.18, freq=0.22, seed=4230 + idx, max_edge=2.4))
        for rx in np.linspace(cx - 14.5, cx + 14.5, 5):
            for rz in np.linspace(FC_H_STEP + 3.4, FC_H_STEP + 30.2, 4):
                parts.append(make_rivet(0.85, 0.78).translate([rx, FC_Y_STEP - 2.5, rz]))
        # Horizontal armor reinforcement ribs + inspection hatch plate
        parts.append(corbel_plate_y(28.0, 1.4, 2.4, cx, FC_Y_STEP - 2.3, FC_H_STEP + 15.0, face_neg_y=True))
        parts.append(corbel_plate_y(16.0, 1.5, 9.0, cx, FC_Y_STEP - 2.3, FC_H_STEP + 4.0, face_neg_y=True))

    # Heavy vertical I-beam steel ribs separating the bulkhead plates
    for i, px in enumerate([1.8, 40.0, 80.0, 118.2]):
        rib = weather_stone(chamfered_box(3.8, 6.2, FC_H_FOAM - FC_H_STEP + 4.0, ch=0.6), amp=0.14, freq=0.24, seed=4240 + i, max_edge=2.6)
        parts.append(rib.translate([px, FC_Y_STEP - 1.8, FC_H_STEP - 1.0]))
        gus = extrude_x([
            [FC_Y_STEP - 10.0, FC_H_STEP - 0.8],
            [FC_Y_STEP - 2.0, FC_H_STEP - 0.8],
            [FC_Y_STEP - 2.0, FC_H_STEP + 9.0],
            [FC_Y_STEP - 10.0, FC_H_STEP + 1.4],
        ], 3.4, x0=px - 1.7)
        parts.append(gus)

    # Armored steel cable conduit running horizontally along upper bulkhead (37-deg underside)
    parts.append(corbel_plate_y(FC_LEN - 2.0, 2.2, 2.4, FC_LEN * 0.5, FC_Y_STEP - 2.0, FC_H_FOAM - 4.5, face_neg_y=True))

    # Sloped cast-iron armored gun-shield parapet along top edge (Z=50..62), sloping flush to Z=50 at Y=46!
    shield_prof = [
        [FC_Y_STEP - 1.5, FC_H_FOAM - 3.5],
        [FC_Y_FOAM, FC_H_FOAM - 3.5],
        [FC_Y_FOAM, FC_H_FOAM],
        [FC_Y_STEP + 5.0, FC_H_FOAM + 11.5],
        [FC_Y_STEP + 0.5, FC_H_FOAM + 11.5],
        [FC_Y_STEP - 1.5, FC_H_FOAM + 2.0],
    ]
    shield = extrude_x(shield_prof, FC_LEN, x0=0.0)
    parts.append(weather_stone(shield, amp=0.22, freq=0.18, seed=4210, max_edge=2.2, keep_x_ends=(0.0, FC_LEN)))

    # Cut 3 narrow V-peaked infantry firing loopholes into the armored gun-shield parapet!
    loopholes = []
    for lx in [20.0, 60.0, 100.0]:
        lp = [
            [lx - 6.0, FC_H_FOAM + 4.5],
            [lx + 6.0, FC_H_FOAM + 4.5],
            [lx + 4.5, FC_H_FOAM + 13.5],
            [lx - 4.5, FC_H_FOAM + 13.5],
        ]
        loopholes.append(extrude_y(lp, 22.0, y0=FC_Y_STEP - 4.0))

    return finalize_fc_straight(parts, cutters=loopholes)


# ===========================================================================
# PIECE 43: Ecclesiastic Gothic Cast-Concrete 50 mm Foam-Core Wall
# ===========================================================================
def build_43_fc_wall_gothic_buttress_revetment():
    core = make_fc_wall_core(FC_LEN)
    # Weather the cast concrete interior wall face while keeping X ends & Y_FOAM flat!
    core_w = weather_stone(core, amp=0.35, freq=0.13, seed=4301, max_edge=2.5, keep_x_ends=(0.0, FC_LEN))

    parts = [
        core_w,
        make_firestep(FC_LEN, FC_Y_STEP, FC_H_STEP, seed=4302, style="iron_concrete"),
    ]

    # Cut 3 deep pointed Gothic lancet niches into the concrete revetment face
    niches = []
    for nx in [22.0, 60.0, 98.0]:
        arch = make_gothic_arch_prism(width=18.0, total_h=27.0, spring_h=15.0, depth=7.0)
        niches.append(arch.translate([nx, FC_Y_STEP - 1.8, FC_H_STEP + 2.5]))

    # 4 tapered concrete buttress piers between niches
    for i, bx in enumerate([4.0, 41.0, 79.0, 116.0]):
        butt_prof = [
            [FC_Y_STEP - 6.8, FC_H_STEP - 1.0],
            [FC_Y_STEP + 1.5, FC_H_STEP - 1.0],
            [FC_Y_STEP + 1.5, FC_H_FOAM + 3.0],
            [FC_Y_STEP - 2.2, FC_H_FOAM + 3.0],
            [FC_Y_STEP - 5.2, FC_H_STEP + 18.0],
        ]
        b_solid = weather_stone(extrude_x(butt_prof, 6.2, x0=bx - 3.1), amp=0.28, freq=0.18, seed=4310 + i, max_edge=2.4)
        parts.append(b_solid)

    # Central Patriarchal shrine cross + 2 melted-wax votive candles inside the central lancet!
    parts.append(make_iron_cross(60.0, FC_Y_STEP + 2.2, FC_H_STEP + 5.0, height=19.5, width=11.0, thick=2.6, double_bar=True, root_ext=2.0))
    parts.append(make_candle(height=6.2, radius=1.7, segs=24, seed=4321).translate([54.2, FC_Y_STEP + 1.0, FC_H_STEP + 2.0]))
    parts.append(make_candle(height=4.8, radius=1.5, segs=24, seed=4322).translate([65.8, FC_Y_STEP + 1.0, FC_H_STEP + 2.0]))

    # Crenellated Gothic stone parapet coping sloping cleanly to Z=50 at Y=46!
    coping_prof = [
        [FC_Y_STEP - 1.5, FC_H_FOAM - 2.0],
        [FC_Y_FOAM, FC_H_FOAM - 2.0],
        [FC_Y_FOAM, FC_H_FOAM],
        [FC_Y_STEP + 4.5, FC_H_FOAM + 12.5],
        [FC_Y_STEP - 0.5, FC_H_FOAM + 12.5],
        [FC_Y_STEP - 2.5, FC_H_FOAM + 1.2],
    ]
    coping = weather_stone(extrude_x(coping_prof, FC_LEN, x0=0.0), amp=0.32, freq=0.14, seed=4330,
                           max_edge=2.5, keep_x_ends=(0.0, FC_LEN))
    parts.append(coping)

    # Crenellation embrasure notches cut into coping
    for ex in [22.0, 60.0, 98.0]:
        niches.append(box(16.0, 22.0, 9.5, x=ex - 8.0, y=FC_Y_STEP - 4.0, z=FC_H_FOAM + 5.2))

    # Build wall minus niches first, then add candles & cross so cutters don't clip them!
    wall_base = diff_all(union_all(parts[:-3]), niches)
    final_parts = [wall_base] + parts[-3:]
    # Wait: keep coping in wall_base! Let's re-order cleanly:
    base_parts = [core_w, parts[1], coping] + parts[2:6]
    carved = diff_all(union_all(base_parts), niches)
    shrine_details = [
        make_iron_cross(60.0, FC_Y_STEP + 2.6, FC_H_STEP + 5.0, height=19.5, width=11.0, thick=2.8, double_bar=True, root_ext=2.0),
        make_candle(height=6.2, radius=1.7, segs=24, seed=4321).translate([54.2, FC_Y_STEP + 1.2, FC_H_STEP + 2.2]),
        make_candle(height=4.8, radius=1.5, segs=24, seed=4322).translate([65.8, FC_Y_STEP + 1.2, FC_H_STEP + 2.2]),
    ]
    return finalize_fc_straight([carved] + shrine_details)


# ===========================================================================
# PIECE 44: 60 mm Half-Length Revetment & Iron Assault Ladder Spacer
# ===========================================================================
def build_44_fc_wall_half_spacer_60mm():
    L = FC_HALF  # 60.0 mm
    parts = [
        make_fc_wall_core(L),
        make_firestep(L, FC_Y_STEP, FC_H_STEP, seed=4401, style="planks"),
        make_fc_parapet_mud_crest(0.0, L, seed=4402, h_lip=4.0),
        make_corrugated_sheet(0.0, L, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, pitch=6.5, amp=1.3, thick=3.2, seed=4403),
    ]

    # Framing timber posts at both ends
    for i, px in enumerate([6.5, L - 6.5]):
        parts.append(make_timber_post(px, FC_Y_STEP - 2.2, FC_H_STEP - 2.0, FC_H_FOAM + 2.6, size=7.0, seed=4410 + i))
        brace = extrude_x([
            [FC_Y_STEP - 11.0, FC_H_STEP - 1.0],
            [FC_Y_STEP - 3.5, FC_H_STEP - 1.0],
            [FC_Y_STEP - 3.5, FC_H_STEP + 10.5],
            [FC_Y_STEP - 11.0, FC_H_STEP + 1.6],
        ], 5.0, x0=px - 2.5)
        parts.append(weather_wood(brace, amp=0.22, axis="z", seed=4415 + i, max_edge=2.6))

    # Central support-free iron rung assault ladder climbing from firestep over the 50 mm foam parapet!
    parts.extend(make_bevel_rung_ladder(L * 0.5, FC_Y_STEP - 1.0, FC_H_STEP - 0.5, FC_H_FOAM + 2.5, width=18.0, rung_step=6.5))

    # Flank sandbags leaving clean climbing gap at top of ladder
    parts.extend(make_sandbag_parapet(1.0, 19.0, y_center=FC_Y_STEP + 6.8, z_base=FC_H_FOAM + 0.2,
                                      courses=1, seed=4421, bag_len=17.5, bag_w=11.0, bag_h=6.8, with_plinth=False))
    parts.extend(make_sandbag_parapet(41.0, L - 1.0, y_center=FC_Y_STEP + 6.8, z_base=FC_H_FOAM + 0.2,
                                      courses=1, seed=4422, bag_len=17.5, bag_w=11.0, bag_h=6.8, with_plinth=False))

    return finalize_fc_straight(parts, length=L)


# ===========================================================================
# PIECE 45: 90-Degree Inner (Concave) 50 mm Trench Elbow
# ===========================================================================
def build_45_fc_corner_inner_90deg():
    """
    Fits inside a 90-deg concave notch of 50 mm XPS foam blocks.
    Footprint: X = 0..106, Y = 0..106.
    Open trench floor quadrant: X = 0..60, Y = 0..60.
    Foam-mating rear faces: Y = 106 (X=0..106) and X = 106 (Y=0..106), Z=0..50!
    """
    S = 106.0
    O = 60.0       # inner open trench length
    W_IN = O + FC_Y_STEP  # 92.0 mm (wall front face)
    parts = []

    # L-shaped structural wall core (Z = 0..50)
    parts.append(box(S, FC_Y_FOAM - FC_Y_STEP, FC_H_FOAM, x=0.0, y=W_IN, z=0.0))
    parts.append(box(FC_Y_FOAM - FC_Y_STEP, S, FC_H_FOAM, x=W_IN, y=0.0, z=0.0))

    # L-shaped planked firestep (Z = 0..16)
    fs_x = make_firestep(W_IN, FC_Y_STEP, FC_H_STEP, seed=4501, style="planks").translate([0.0, O, 0.0])
    fs_y = make_firestep(O + 4.0, FC_Y_STEP, FC_H_STEP, seed=4502, style="planks")
    # Rotate fs_y so its firestep front (-Y) faces -X (x = O..W_IN, y = 0..O+4)
    fs_y = fs_y.rotate([0.0, 0.0, -90.0]).translate([W_IN, O + 4.0, 0.0])
    # Wait: let's verify rotation of fs_y!
    # Original fs_y spans x=[0..64], y=[0..32] (front at y=0, back at y=32).
    # Rotating by +90 deg around Z sends (x, y) -> (-y, x):
    #   x_new in [-32..0], y_new in [0..64], front at x_new=0!
    # Translating by (+W_IN, 0, 0) puts x_new in [60..92], y_new in [0..64] with front at x=92? No!
    # We want front at x=60 (facing -X) and back at x=92 (against wall X=92)!
    # Rotate by -90 deg sends (x, y) -> (y, -x):
    #   x_new in [0..32], y_new in [-64..0], front at x_new=0 (facing -X), back at x_new=32!
    # Translating by (+O, +64, 0) puts x_new in [60..92], y_new in [0..64], front at x=60 facing -X! EXACT!
    parts.extend([fs_x, fs_y])

    # Corrugated iron panels along both inner walls
    parts.append(make_corrugated_sheet(0.0, W_IN, W_IN - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4510))
    sh_y = make_corrugated_sheet(0.0, W_IN, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4511)
    sh_y = sh_y.rotate([0.0, 0.0, -90.0]).translate([O, W_IN, 0.0])
    parts.append(sh_y)

    # Horizontal straps on both legs
    for sz in [25.5, 42.5]:
        parts.append(corbel_plate_y(W_IN - 2.0, 2.5, 2.8, W_IN * 0.5, W_IN - 0.3, sz - 1.3, face_neg_y=True))
        st_y = corbel_plate_y(W_IN - 2.0, 2.5, 2.8, W_IN * 0.5, FC_Y_STEP - 0.3, sz - 1.3, face_neg_y=True)
        parts.append(st_y.rotate([0.0, 0.0, -90.0]).translate([O, W_IN, 0.0]))

    # Heavy vertical timber posts including corner anchor post at (W_IN - 2.5, W_IN - 2.5)
    for i, (px, py) in enumerate([(8.0, W_IN - 2.3), (50.0, W_IN - 2.3), (W_IN - 2.5, W_IN - 2.5),
                                  (W_IN - 2.3, 50.0), (W_IN - 2.3, 8.0)]):
        parts.append(make_timber_post(px, py, FC_H_STEP - 2.0, FC_H_FOAM + 3.0, size=7.4, seed=4520 + i))

    # Corner wooden ammo crate stacked snugly in the inner firestep corner!
    parts.append(make_ammo_crate(18.0, 12.0, 9.5).rotate([0.0, 0.0, 45.0]).translate([81.0, 81.0, FC_H_STEP - 0.4]))

    # Parapet mud crests + mitered burlap sandbags along both legs (<= S=106!)
    parts.append(make_fc_parapet_mud_crest(0.0, S, y_front=W_IN, y_back=S, seed=4540))
    crest_y = make_fc_parapet_mud_crest(0.0, S, y_front=FC_Y_STEP, y_back=FC_Y_FOAM, seed=4541)
    parts.append(crest_y.rotate([0.0, 0.0, -90.0]).translate([O, S, 0.0]))

    parts.extend(make_sandbag_parapet(2.0, S - 4.0, y_center=W_IN + 6.6, z_base=FC_H_FOAM + 0.4,
                                      courses=2, seed=4550, bag_len=22.5, bag_w=11.4, bag_h=7.2))
    sb_y = make_sandbag_parapet(2.0, W_IN - 2.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.4,
                                courses=2, seed=4551, bag_len=22.5, bag_w=11.4, bag_h=7.2)
    for b in sb_y:
        parts.append(b.rotate([0.0, 0.0, -90.0]).translate([O, W_IN, 0.0]))

    solid = union_all(parts)
    # Subtract vertical glue keying grooves on BOTH flat rear foam faces (Y=S and X=S)
    glue_cuts = (
        make_glue_key_cutters_y([26.0, 62.0, 88.0], y_plane=S, z_top=FC_H_FOAM - 4.0, face_pos_y=True)
        + make_glue_key_cutters_x([26.0, 62.0, 88.0], x_plane=S, z_top=FC_H_FOAM - 4.0, face_pos_x=True)
    )
    solid = diff_all(solid, glue_cuts)
    # Trim cleanly to L-shape bounding box [0..S] x [0..S] (minus empty open quadrant [0..O]x[0..O] kept clean)
    clip = box(S, S, 82.0, x=0.0, y=0.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# PIECE 46: 90-Degree Outer (Convex) 50 mm Foam-Wrap Corner (60 x 60 mm Socket!)
# ===========================================================================
def build_46_fc_corner_outer_90deg():
    """
    Wraps cleanly around the OUTSIDE 90-deg corner of a 50 mm XPS foam block!
    Footprint: X = 0..106, Y = 0..106.
    Empty 60 x 60 mm Foam Socket Quadrant: X = 46..106, Y = 46..106 (Z = 0..50+).
    Exact matching cross-sections at X = 106 and Y = 106!
    Four of these wrap a 120x120x50 mm foam cube with ZERO gaps!
    """
    S = 106.0      # 46 mm wall+firestep + 60 mm foam leg
    F = FC_Y_FOAM  # 46.0 mm (foam socket inner walls at X=46, Y=46)
    W = FC_Y_STEP  # 32.0 mm (revetment front faces at X=32, Y=32)
    parts = []

    # L-shaped structural revetment core wrapping around the foam corner (X>=32, Y>=32 minus X>46&Y>46)
    parts.append(box(S - W, F - W, FC_H_FOAM, x=W, y=W, z=0.0))
    parts.append(box(F - W, S - W, FC_H_FOAM, x=W, y=W, z=0.0))

    # L-shaped outer firestep wrapping outside (Y=0..32 for X=0..106, and X=0..32 for Y=0..106)
    fs_x = make_firestep(S, W, FC_H_STEP, seed=4601, style="planks")
    fs_y = make_firestep(S - W + 4.0, W, FC_H_STEP, seed=4602, style="planks")
    # Rotate fs_y by -90 deg -> x in [0..32] (front at x=0 facing -X), y in [-(S-W+4)..0]; translate Y by +S
    fs_y = fs_y.rotate([0.0, 0.0, -90.0]).translate([0.0, S, 0.0])
    parts.extend([fs_x, fs_y])

    # Corrugated iron sheets wrapping around both outer revetment faces
    parts.append(make_corrugated_sheet(W, S, W - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4610))
    sh_y = make_corrugated_sheet(0.0, S - W, W - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4611)
    sh_y = sh_y.rotate([0.0, 0.0, -90.0]).translate([0.0, S, 0.0])
    parts.append(sh_y)

    # Horizontal steel waler straps + corner armored steel bumper angle plate
    for sz in [25.5, 42.5]:
        parts.append(corbel_plate_y(S - W - 1.0, 2.5, 2.8, (W + S) * 0.5, W - 0.3, sz - 1.3, face_neg_y=True))
        st_y = corbel_plate_y(S - W - 1.0, 2.5, 2.8, (S - W) * 0.5, W - 0.3, sz - 1.3, face_neg_y=True)
        parts.append(st_y.rotate([0.0, 0.0, -90.0]).translate([0.0, S, 0.0]))

    # Heavy vertical corner bastion timber post right at (W - 2.0, W - 2.0) + leg posts
    for i, (px, py) in enumerate([(W - 2.0, W - 2.0), (66.0, W - 2.2), (98.0, W - 2.2),
                                  (W - 2.2, 66.0), (W - 2.2, 98.0)]):
        sz_p = 8.4 if i == 0 else 7.2
        parts.append(make_timber_post(px, py, FC_H_STEP - 2.0, FC_H_FOAM + 3.4, size=sz_p, seed=4620 + i))

    # Parapet mud crests + double-course sandbags wrapping smoothly around the outer corner
    parts.append(make_fc_parapet_mud_crest(W, S, y_front=W, y_back=F, seed=4630))
    cr_y = make_fc_parapet_mud_crest(0.0, S - W, y_front=W, y_back=F, seed=4631)
    parts.append(cr_y.rotate([0.0, 0.0, -90.0]).translate([0.0, S, 0.0]))

    parts.extend(make_sandbag_parapet(W + 1.0, S - 2.0, y_center=W + 6.6, z_base=FC_H_FOAM + 0.4,
                                      courses=2, seed=4640, bag_len=22.0, bag_w=11.4, bag_h=7.2))
    sb_y = make_sandbag_parapet(2.0, S - W - 8.0, y_center=W + 6.6, z_base=FC_H_FOAM + 0.4,
                                courses=2, seed=4641, bag_len=22.0, bag_w=11.4, bag_h=7.2)
    for b in sb_y:
        parts.append(b.rotate([0.0, 0.0, -90.0]).translate([0.0, S, 0.0]))

    solid = union_all(parts)

    # STRICTLY carve out the exact 60 x 60 mm empty foam corner socket (X > 46 AND Y > 46)
    # PLUS vertical glue keying flutes along both inner foam-contact planes!
    foam_socket_cut = box(S - F + 4.0, S - F + 4.0, 84.0, x=F, y=F, z=-1.0)
    glue_cuts = (
        make_glue_key_cutters_y([62.0, 88.0], y_plane=F, z_top=FC_H_FOAM - 4.0, face_pos_y=True)
        + make_glue_key_cutters_x([62.0, 88.0], x_plane=F, z_top=FC_H_FOAM - 4.0, face_pos_x=True)
    )
    solid = diff_all(solid, [foam_socket_cut] + glue_cuts)
    clip = box(S, S, 82.0, x=0.0, y=0.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# PIECE 47: 45-Degree Chamfered Bastion 50 mm Foam-Wrap Corner
# ===========================================================================
def build_47_fc_corner_outer_45deg():
    """
    Wraps around a 45-deg beveled / chamfered corner of a 50 mm XPS foam block
    (two 50 mm foam-contact legs meeting at 135-deg interior foam angle).
    Both ends match the exact 32 mm firestep + 14 mm wall + 50 mm foam datum!
    """
    L_ARM = 52.0
    a = math.radians(45.0)
    ca, sa = math.cos(a), math.sin(a)
    # Vertex of foam bend is at P0 = (0.0, 46.0)
    # Arm A runs along +X from (0, 46) to (L_ARM, 46); outward normal = (0, -1)
    # Arm B runs along (-ca, +sa) from (0, 46) to (-L_ARM*ca, 46 + L_ARM*sa); outward normal = (-sa, -ca)
    # Miter bisector direction for outward offset d:
    #   normal_A = (0, -1), normal_B = (-sa, -ca)
    #   At distance d from both lines, intersection is P0 + d * (-tan(22.5 deg), -1.0)!
    t22 = math.tan(math.radians(22.5))

    def miter_pt(d):
        return [-d * t22, FC_Y_FOAM - d]

    def end_a(d):
        return [L_ARM, FC_Y_FOAM - d]

    def end_b(d):
        return [-L_ARM * ca - d * sa, FC_Y_FOAM + L_ARM * sa - d * ca]

    # Exact 2D polygon for wall core (d = 0..14) and firestep (d = 14..46)
    wall_poly = ensure_ccw([
        [0.0, FC_Y_FOAM],
        end_a(0.0),
        end_a(14.0),
        miter_pt(14.0),
        end_b(14.0),
        end_b(0.0),
    ])
    step_poly = ensure_ccw([
        miter_pt(13.0),
        end_a(13.0),
        end_a(46.0),
        miter_pt(46.0),
        end_b(46.0),
        end_b(13.0),
    ])

    parts = [
        m3d.Manifold.extrude(m3d.CrossSection([wall_poly]), FC_H_FOAM),
        m3d.Manifold.extrude(m3d.CrossSection([step_poly]), FC_H_STEP - 1.6),
    ]

    # Planked firestep deck overlays along both arms
    fs_a = make_firestep(L_ARM + 5.0, FC_Y_STEP, FC_H_STEP, seed=4701, style="planks").translate([-5.0, 0.0, 0.0])
    # Arm B rotated by -45 deg around (0, FC_Y_FOAM):
    # Take straight arm along X in [-L_ARM..6], Y in [0..FC_Y_FOAM], rotate around (0, FC_Y_FOAM) by -45 deg!
    def to_arm_b(solid):
        return solid.translate([0.0, -FC_Y_FOAM, 0.0]).rotate([0.0, 0.0, -45.0]).translate([0.0, FC_Y_FOAM, 0.0])

    fs_b = to_arm_b(make_firestep(L_ARM + 5.0, FC_Y_STEP, FC_H_STEP, seed=4702, style="planks").translate([-L_ARM, 0.0, 0.0]))
    # Clip firesteps strictly to step_poly!
    step_clip = m3d.Manifold.extrude(m3d.CrossSection([step_poly]), FC_H_STEP + 2.0)
    parts.append(m3d.Manifold.batch_boolean([union_all([fs_a, fs_b]), step_clip], m3d.OpType.Intersect))

    # Corrugated steel + riveted armor plates on both 45-deg faces
    parts.append(make_corrugated_sheet(-3.0, L_ARM, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4710))
    sh_b = make_corrugated_sheet(-L_ARM, 3.0, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4711)
    parts.append(to_arm_b(sh_b))

    # Heavy corner armored steel bastion post right at miter_pt(15.5) + flank timber posts
    mx, my = miter_pt(15.8)
    parts.append(make_timber_post(mx, my, FC_H_STEP - 2.0, FC_H_FOAM + 3.4, size=7.8, seed=4720).rotate([0.0, 0.0, -22.5]))
    parts.append(make_timber_post(L_ARM - 7.0, FC_Y_STEP - 2.2, FC_H_STEP - 2.0, FC_H_FOAM + 2.8, size=7.0, seed=4721))
    parts.append(to_arm_b(make_timber_post(-L_ARM + 7.0, FC_Y_STEP - 2.2, FC_H_STEP - 2.0, FC_H_FOAM + 2.8, size=7.0, seed=4722)))

    # Horizontal corbelled iron straps along both faces
    for sz in [25.5, 42.5]:
        parts.append(corbel_plate_y(L_ARM + 2.0, 2.4, 2.8, L_ARM * 0.5 - 1.0, FC_Y_STEP - 0.3, sz - 1.3, face_neg_y=True))
        parts.append(to_arm_b(corbel_plate_y(L_ARM + 2.0, 2.4, 2.8, -L_ARM * 0.5 + 1.0, FC_Y_STEP - 0.3, sz - 1.3, face_neg_y=True)))

    # Mitered parapet mud crest + double-course burlap sandbags along both 45-deg legs
    parts.append(make_fc_parapet_mud_crest(-4.0, L_ARM, seed=4730))
    parts.append(to_arm_b(make_fc_parapet_mud_crest(-L_ARM, 4.0, seed=4731)))
    parts.extend(make_sandbag_parapet(1.0, L_ARM - 2.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.4,
                                      courses=2, seed=4740, bag_len=21.5, bag_w=11.2, bag_h=7.2))
    for b in make_sandbag_parapet(-L_ARM + 2.0, -1.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.4,
                                  courses=2, seed=4741, bag_len=21.5, bag_w=11.2, bag_h=7.2):
        parts.append(to_arm_b(b))

    solid = union_all(parts)

    # Strictly clip everything to the exact 45-deg wedge footprint (keeping both end planes & both foam planes razor-flat!)
    full_poly = ensure_ccw([
        [0.0, FC_Y_FOAM],
        end_a(0.0),
        end_a(48.0),
        miter_pt(48.0),
        end_b(48.0),
        end_b(0.0),
    ])
    wedge_clip = m3d.Manifold.extrude(m3d.CrossSection([full_poly]), 82.0)
    solid = m3d.Manifold.batch_boolean([solid, wedge_clip], m3d.OpType.Intersect)

    # Add rear adhesive keying flutes on both flat foam faces
    g_a = make_glue_key_cutters_y([16.0, 38.0], y_plane=FC_Y_FOAM, z_top=FC_H_FOAM - 4.0)
    g_b = [to_arm_b(c) for c in make_glue_key_cutters_y([-38.0, -16.0], y_plane=FC_Y_FOAM, z_top=FC_H_FOAM - 4.0)]
    solid = diff_all(solid, g_a + g_b)

    # Translate cleanly so bounding box starts at X=0, Y=0
    b = solid.bounding_box()
    return solid.translate([-b[0], -b[1], 0.0])


# ===========================================================================
# PIECE 48: Sunken Dugout & Armored Blast-Door 50 mm Foam-Core Wall
# ===========================================================================
def build_48_fc_bunker_dugout_facade():
    """
    Armored concrete & riveted blast-door dugout entrance recessed right into
    the 50 mm foam trench wall! Both flanks match the exact 32+14 mm profile
    while the center drops to a threshold so models can walk up to the door.
    """
    core = weather_stone(make_fc_wall_core(FC_LEN), amp=0.30, freq=0.14, seed=4801, max_edge=2.5, keep_x_ends=(0.0, FC_LEN))
    parts = [core]

    # Flank firesteps (X = 0..26 and X = 94..120) matching exact modular end profiles
    parts.append(make_firestep(26.0, FC_Y_STEP, FC_H_STEP, seed=4802, style="iron_concrete"))
    parts.append(make_firestep(26.0, FC_Y_STEP, FC_H_STEP, seed=4803, style="iron_concrete").translate([94.0, 0.0, 0.0]))

    # Concrete entry threshold pad between firesteps (X = 24..96, Y = 0..34, Z = 0..3.0)
    thresh = weather_stone(box(72.0, FC_Y_STEP + 2.0, 3.0, x=24.0, y=0.0, z=0.0), amp=0.18, freq=0.18, seed=4804, max_edge=2.6)
    parts.append(thresh)

    # Heavy protruding concrete bunker portal frame (X = 28..92, Y = 22..46, Z = 0..56)
    portal_prof = [
        [28.0, 0.0],
        [92.0, 0.0],
        [92.0, 44.0],
        [84.0, 56.0],
        [36.0, 56.0],
        [28.0, 44.0],
    ]
    portal = weather_stone(extrude_y(portal_prof, 24.0, y0=22.0), amp=0.32, freq=0.14, seed=4805, max_edge=2.5)
    parts.append(portal)

    # Sloped sandbag & concrete header tapering flush down to Z=50 at Y=46!
    cap_prof = [
        [22.0, 48.0],
        [FC_Y_FOAM, 48.0],
        [FC_Y_FOAM, FC_H_FOAM],
        [27.0, 58.0],
        [22.0, 55.0],
    ]
    parts.append(weather_stone(extrude_x(cap_prof, 64.0, x0=28.0), amp=0.28, freq=0.15, seed=4806, max_edge=2.6))

    # Deep vaulted 38-deg doorway recess cut into portal (Y = 20..36 -> 14 mm deep recess!)
    door_cut_prof = [
        [43.0, 2.8],
        [77.0, 2.8],
        [77.0, 31.0],
        [60.0, 49.0],
        [43.0, 31.0],
    ]
    door_cut = extrude_y(door_cut_prof, 15.0, y0=19.0)

    # Carve doorway out of portal & core first
    carved = diff_all(union_all(parts), [door_cut])

    # Recessed riveted armored blast door inside doorway (at Y = 33.0)
    details = [carved]
    details.extend(make_riveted_plate_y(33.0, 38.0, 3.0, 60.0, 35.5, 3.0, face_neg_y=True, n_riv_x=5, n_riv_z=6))
    # Heavy armored horizontal lock bars & 37-deg corbelled hinge blocks
    for hz in [12.0, 28.0]:
        details.append(corbel_plate_y(30.0, 1.8, 3.2, 60.0, 32.6, hz, face_neg_y=True))
    for hx in [45.0, 75.0]:
        for hz in [10.0, 29.0]:
            details.append(corbel_plate_y(3.2, 2.2, 5.5, hx, 33.0, hz, face_neg_y=True))

    # 24-segment conical-dish submarine vault hatch locking wheel (37-deg bevel -> minimal overhang!)
    wheel_ring = m3d.Manifold.cylinder(2.0, 7.6, 5.2, 24).rotate([90.0, 0.0, 0.0]).translate([60.0, 33.0, 22.0])
    wheel_hub = m3d.Manifold.cylinder(2.6, 2.5, 1.4, 20).rotate([90.0, 0.0, 0.0]).translate([60.0, 33.0, 22.0])
    details.extend([wheel_ring, wheel_hub])
    for ang in range(0, 180, 45):
        spoke = box(12.2, 1.4, 1.6, center_xy=True).translate([0.0, 0.0, -0.8]).rotate([0.0, ang, 0.0])
        details.append(spoke.translate([60.0, 31.8, 22.0]))

    # Trench Crusade Pilgrim Cross relief emblem above portal lintel
    details.append(make_iron_cross(60.0, 22.5, 46.5, height=11.0, width=7.5, thick=2.4, double_bar=True, root_ext=1.5))

    # Armored flank ventilation louver boxes on left/right cheeks
    for vx in [35.0, 85.0]:
        details.append(corbel_plate_y(7.5, 2.4, 12.0, vx, 22.2, 26.0, face_neg_y=True))
        for lz in [28.0, 31.0, 34.0]:
            details.append(corbel_plate_y(5.8, 1.4, 1.5, vx, 20.0, lz, face_neg_y=True))

    # Flank corrugated iron & sandbags matching adjacent walls
    details.append(make_corrugated_sheet(0.0, 28.5, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.3, seed=4810))
    details.append(make_corrugated_sheet(91.5, FC_LEN, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.3, seed=4811))
    details.extend(make_sandbag_parapet(1.0, 30.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.3,
                                        courses=2, seed=4820, bag_len=21.0, bag_w=11.2, bag_h=7.0))
    details.extend(make_sandbag_parapet(90.0, FC_LEN - 1.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.3,
                                        courses=2, seed=4821, bag_len=21.0, bag_w=11.2, bag_h=7.0))
    details.extend(make_sandbag_parapet(32.0, 88.0, y_center=34.0, z_base=56.2,
                                        courses=1, seed=4822, bag_len=22.0, bag_w=11.0, bag_h=6.8, with_plinth=False))

    return finalize_fc_straight(details)


# ===========================================================================
# PIECE 49: Recessed Machine-Gun / Sniper Firing Bay (50 mm Foam-Core)
# ===========================================================================
def build_49_fc_mg_firing_bay_embrasure():
    """
    Armored firing casemate integrated into a 50 mm foam trench wall!
    Features a raised concrete & riveted steel gun-bay roof (Z=50..66) with a
    peaked 38-deg through-wall firing embrasure looking out over the 50 mm
    foam plateau, armored cheek plates, ammo crate, and spent brass shells.
    """
    core = weather_stone(make_fc_wall_core(FC_LEN), amp=0.30, freq=0.14, seed=4901, max_edge=2.5, keep_x_ends=(0.0, FC_LEN))
    parts = [
        core,
        make_firestep(FC_LEN, FC_Y_STEP, FC_H_STEP, seed=4902, style="iron_concrete"),
        make_corrugated_sheet(0.0, 26.0, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4903),
        make_corrugated_sheet(94.0, FC_LEN, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=4904),
    ]

    # Raised armored concrete casemate superstructure (X = 24..96, Y = 26..46, Z = 15..67)
    # Rear slopes cleanly from Z=67 at Y=35 down to Z=50.0 at Y=46 (flush with 50 mm foam!)
    casemate_prof = [
        [27.0, FC_H_STEP - 1.0],
        [FC_Y_FOAM, FC_H_STEP - 1.0],
        [FC_Y_FOAM, FC_H_FOAM],
        [35.0, 67.0],
        [27.0, 67.0],
        [25.2, 54.0],
        [27.0, 44.0],
    ]
    casemate = weather_stone(extrude_x(casemate_prof, 72.0, x0=24.0), amp=0.28, freq=0.14, seed=4910, max_edge=2.4)
    parts.append(casemate)

    # Peaked 39-deg through-slot firing embrasure ABOVE the 50 mm foam line (half-width 12 mm, rise 14.5 mm -> 39.6 deg!)
    emb_prof = [
        [48.0, 48.0],
        [72.0, 48.0],
        [72.0, 49.5],
        [60.0, 64.0],
        [48.0, 49.5],
    ]
    emb_cut = extrude_y(emb_prof, 28.0, y0=20.0)

    # Side vision slits on angled armored cheeks (steep 35-deg peak -> 0% overhang!)
    side_cuts = []
    for sx in [34.5, 85.5]:
        sc = [
            [sx - 4.0, 48.0],
            [sx + 4.0, 48.0],
            [sx + 4.0, 50.5],
            [sx, 56.5],
            [sx - 4.0, 50.5],
        ]
        side_cuts.append(extrude_y(sc, 28.0, y0=20.0))

    carved = diff_all(union_all(parts), [emb_cut] + side_cuts)

    # Armored steel firing sill, riveted cheek plates, gun-shield mount & interior ammo crate
    details = [carved]
    # Thick steel gun-rest sill at Z=45.5..48.2 with 37-deg underside corbel
    details.append(corbel_plate_y(36.0, 3.6, 2.8, 60.0, 27.5, 45.4, face_neg_y=True))
    # Riveted steel cheek plates flanking the embrasure
    details.extend(make_riveted_plate_y(14.0, 25.0, 2.2, 34.0, 27.2, 20.0, face_neg_y=True, n_riv_x=3, n_riv_z=4))
    details.extend(make_riveted_plate_y(14.0, 25.0, 2.2, 86.0, 27.2, 20.0, face_neg_y=True, n_riv_x=3, n_riv_z=4))
    # Central riveted bulkhead panel under the firing slot
    details.extend(make_riveted_plate_y(34.0, 25.0, 2.0, 60.0, 27.2, 18.0, face_neg_y=True, n_riv_x=5, n_riv_z=4))

    # Ammo crate & standing artillery shells staged on the firestep for the MG crew
    details.append(make_ammo_crate(17.5, 11.5, 9.0).rotate([0.0, 0.0, 8.0]).translate([36.0, 15.0, FC_H_STEP - 0.5]))
    details.append(make_standing_shell(radius=2.0, height=10.5).translate([85.0, 18.0, FC_H_STEP - 0.5]))
    details.append(make_standing_shell(radius=2.0, height=10.5).translate([90.5, 15.0, FC_H_STEP - 0.5]))

    # Flank sandbags blending into adjacent walls
    details.extend(make_sandbag_parapet(1.0, 24.5, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.3,
                                        courses=2, seed=4930, bag_len=21.0, bag_w=11.2, bag_h=7.0))
    details.extend(make_sandbag_parapet(95.5, FC_LEN - 1.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.3,
                                        courses=2, seed=4931, bag_len=21.0, bag_w=11.2, bag_h=7.0))

    return finalize_fc_straight(details)


# ===========================================================================
# PIECE 50: 50 mm Foam-Top Assault Stairwell & Exit Ramp
# ===========================================================================
def build_50_fc_assault_stairs_exit():
    """
    Wide 7-step timber-and-mud assault staircase climbing from the sunken
    trench floor (Z = 0) all the way up to Z = 50.0 mm dead flush with the
    50 mm XPS foam top! Flanks match the exact 32+14 mm modular cross-section.
    """
    parts = []
    # Intact flanking wall & firestep modules (X = 0..22 and X = 98..120)
    for x0, sd in [(0.0, 5001), (98.0, 5002)]:
        parts.append(make_fc_wall_core(22.0, x0=x0))
        parts.append(make_firestep(22.0, FC_Y_STEP, FC_H_STEP, seed=sd, style="planks").translate([x0, 0.0, 0.0]))
        parts.append(make_corrugated_sheet(x0, x0 + 22.0, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=sd + 10))
        parts.append(make_fc_parapet_mud_crest(x0, x0 + 22.0, seed=sd + 20, h_lip=4.2))
        parts.extend(make_sandbag_parapet(x0 + 1.0, x0 + 21.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.2,
                                          courses=1, seed=sd + 30, bag_len=19.0, bag_w=11.2, bag_h=6.8, with_plinth=False))

    # Recessed under-stair backing wedge (sits 6 mm below stair line so all 7 risers & treads pop!)
    ramp_prof = [
        [-4.0, 0.0],
        [FC_Y_FOAM, 0.0],
        [FC_Y_FOAM, FC_H_FOAM - 4.0],
        [-4.0, 1.5],
    ]
    parts.append(extrude_x(ramp_prof, 76.0, x0=22.0))

    # 7 crisp heavy rough-hewn timber stair risers & treads climbing from Z=7.1 to Z=50.0!
    n_steps = 7
    step_run = (FC_Y_FOAM + 4.0) / n_steps
    for s in range(n_steps):
        t = (s + 1) / n_steps
        z_top = t * FC_H_FOAM
        y_front = -4.0 + s * step_run
        y_back = FC_Y_FOAM
        tread_d = (y_back - y_front)
        # Solid riser under each step (zero overhang!)
        parts.append(box(74.0, tread_d, z_top - 1.8, x=23.0, y=y_front, z=0.0))
        # Crisp weathered wood-grain step tread plank on top
        pl_d = min(step_run + 1.5, tread_d)
        pl = chamfered_box(72.6, pl_d, 2.5, ch=0.45)
        pl = weather_wood(pl, amp=0.28, axis="x", seed=5040 + s, max_edge=2.5)
        parts.append(pl.translate([60.0, y_front + pl_d * 0.5, z_top - 2.3]))
        # Iron anchor stakes at left & right of each tread
        for sx in [26.5, 93.5]:
            parts.append(m3d.Manifold.cylinder(z_top + 1.2, 1.8, 1.4, 12).translate([sx, y_front + 1.6, 0.0]))

    # Heavy sloped timber stringer cheek rails flanking the stairwell (X = 21.5 and X = 98.5)
    for i, sx in enumerate([22.5, 97.5]):
        rail_prof = [
            [-5.0, 0.0],
            [FC_Y_FOAM, 0.0],
            [FC_Y_FOAM, FC_H_FOAM + 4.5],
            [-5.0, 12.0],
        ]
        rail = weather_wood(extrude_x(rail_prof, 4.6, x0=sx - 2.3), amp=0.25, axis="y", seed=5060 + i, max_edge=2.6)
        parts.append(rail)

    return finalize_fc_straight(parts, y_min=-6.0)


# ===========================================================================
# PIECE 51: Shell-Collapsed 50 mm Foam Revetment Breach
# ===========================================================================
def build_51_fc_breached_collapsed_wall():
    """
    Direct artillery hit on a 50 mm foam trench wall: intact modular ends
    (X=0..22, 98..120) with the center blown inward into a sculpted mud,
    rubble, splintered-beam & spilled-sandbag climbable ramp up to Z=50!
    """
    parts = []
    # Intact flanking ends
    for x0, sd in [(0.0, 5101), (98.0, 5102)]:
        parts.append(make_fc_wall_core(22.0, x0=x0))
        parts.append(make_firestep(22.0, FC_Y_STEP, FC_H_STEP, seed=sd, style="planks").translate([x0, 0.0, 0.0]))
        parts.append(make_corrugated_sheet(x0, x0 + 22.0, FC_Y_STEP - 1.2, FC_H_STEP - 1.0, FC_H_FOAM + 0.4, seed=sd + 10))
        parts.append(make_fc_parapet_mud_crest(x0, x0 + 22.0, seed=sd + 20, h_lip=4.8))
        parts.extend(make_sandbag_parapet(x0 + 1.0, x0 + 21.0, y_center=FC_Y_STEP + 6.6, z_base=FC_H_FOAM + 0.3,
                                          courses=2, seed=sd + 30, bag_len=19.5, bag_w=11.2, bag_h=7.0))

    # Jagged blown-out revetment stubs leaning inward on left & right of breach
    parts.append(make_timber_post(23.5, FC_Y_STEP - 1.8, FC_H_STEP - 2.0, 42.0, size=7.2, seed=5110).rotate([0.0, 12.0, 0.0]))
    parts.append(make_timber_post(96.5, FC_Y_STEP - 1.8, FC_H_STEP - 2.0, 39.0, size=7.2, seed=5111).rotate([0.0, -14.0, 0.0]))

    # High-res sculpted collapsed mud & rubble debris fan cascading from (Y=46, Z=50) to (Y=-6, Z=0)!
    fan_prof = [
        [-6.0, 0.0],
        [FC_Y_FOAM, 0.0],
        [FC_Y_FOAM, FC_H_FOAM],
        [FC_Y_FOAM - 4.0, FC_H_FOAM - 2.0],
        [30.0, 35.0],
        [15.0, 20.0],
        [2.0, 8.5],
        [-6.0, 2.2],
    ]
    fan = extrude_x(fan_prof, 82.0, x0=19.0).refine_to_length(2.2)

    def _warp_breach(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        m_z = smoothstep(0.6, 4.0, z)
        m_y = smoothstep(FC_Y_FOAM - 0.5, FC_Y_FOAM - 4.5, y)
        m_x = smoothstep(19.0, 26.0, x) * smoothstep(101.0, 94.0, x)
        m = m_z * m_y * m_x
        # Concave central shell-blast scoop + cloddy mud/debris lumps
        scoop = -4.8 * np.exp(-((x - 60.0) / 22.0) ** 2) * smoothstep(5.0, 28.0, y)
        n1 = fbm3(x * 0.06, y * 0.07, z * 0.07, octaves=3, seed=5120)
        n2 = fbm3(x * 0.18, y * 0.18, z * 0.18, octaves=3, seed=5121)
        p[:, 2] += (scoop + n1 * 3.0 + n2 * 1.1) * m
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(fan.warp_batch(_warp_breach))

    # Fractured masonry rubble boulders & spilled sandbags embedded into the breach slope!
    def slope_z(x, y):
        t = np.clip((y + 6.0) / (FC_Y_FOAM + 6.0), 0.0, 1.0)
        return float(t * 45.0 - 3.5 * math.exp(-((x - 60.0) / 22.0) ** 2))

    parts.extend(make_rubble_stones(26.0, 94.0, 2.0, FC_Y_FOAM - 6.0, slope_z, count=18, seed=5130, scale_range=(2.6, 5.2)))

    # 4 tumbled gravity-settled sandbags spilled down the breach ramp (grounded solidly!)
    for i, (bx, by, yaw) in enumerate([(36.0, 28.0, -24.0), (52.0, 18.0, 16.0), (74.0, 24.0, 28.0), (84.0, 12.0, -18.0)]):
        bz = max(2.5, slope_z(bx, by) - 2.2)
        sb = make_sandbag(20.5, 11.0, 7.2, seed=5140 + i).rotate([0.0, 0.0, yaw]).translate([bx, by, bz])
        parts.append(sb)
        # Grounding pedestal under each spilled bag so zero underside floats!
        ped = m3d.Manifold.cylinder(bz + 2.0, 7.0, 5.5, 16).translate([bx, by, 0.0])
        parts.append(ped)

    # Half-buried splintered timber beam lying across the rubble slope
    beam = weather_wood(chamfered_box(36.0, 5.5, 5.5, ch=0.7), amp=0.35, axis="x", seed=5150, max_edge=2.4)
    parts.append(beam.rotate([28.0, 18.0, -32.0]).translate([62.0, 20.0, 17.5]))

    return finalize_fc_straight(parts, y_min=-8.0)


# ===========================================================================
# PIECE 52: 90 mm Wide Sunken Duckboard Trench Floor (120 mm Straight Run)
# ===========================================================================
def build_52_fc_trench_floor_straight_90mm():
    """
    Drops straight into the sunken trench floor channel between opposing 50 mm
    foam walls! 120 x 90 x 8 mm sculpted muddy sump bed with sleeper rails,
    16 individual high-res wood-grained duckboard slats, nail heads, and rubble.
    """
    L, W = FC_LEN, 90.0
    # High-res sculpted mud trench-floor bed (flat Z=0 bottom, shallow drainage trough in center)
    base = box(L, W, 4.2, x=0.0, y=0.0, z=0.0).refine_to_length(2.4)

    def _warp_mud(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        m = smoothstep(0.6, 2.2, z) * smoothstep(0.0, 3.5, x) * smoothstep(L, L - 3.5, x)
        # Shallow mud drainage trough along center Y=45
        trough = -1.1 * np.exp(-((y - W * 0.5) / 24.0) ** 2)
        n1 = fbm3(x * 0.08, y * 0.08, z * 0.2, octaves=3, seed=5201)
        n2 = fbm3(x * 0.24, y * 0.24, z * 0.2, octaves=2, seed=5202)
        p[:, 2] += (trough + n1 * 0.95 + n2 * 0.35) * m
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts = [base.warp_batch(_warp_mud)]

    # 3 longitudinal timber sleeper rails supporting the duckboard walkway
    for sy in [18.0, 45.0, 72.0]:
        rail = weather_wood(chamfered_box(L - 0.8, 5.2, 3.2, ch=0.5), amp=0.18, axis="x", seed=5210 + int(sy), max_edge=2.8)
        parts.append(rail.translate([L * 0.5, sy, 2.5]))

    # 16 transverse rough-hewn duckboard slats grounded solidly into mud bed (Z=1.8..7.3 -> 0% overhang!)
    rng = np.random.default_rng(5220)
    n_slats = 16
    pitch = L / n_slats
    for i in range(n_slats):
        cx = (i + 0.5) * pitch
        sw = pitch - rng.uniform(1.3, 1.9)
        sl = rng.uniform(68.0, 73.0)
        sh = rng.uniform(5.2, 5.8)
        slat = chamfered_box(sw, sl, sh, ch=0.45)
        slat = weather_wood(slat, amp=0.28, axis="y", seed=5230 + i, max_edge=2.4)
        tilt = rng.uniform(-1.2, 1.2)
        if i == 6:
            # Battle-damaged cracked plank slightly skewed for authentic grimdark character
            tilt = 4.2
        slat = slat.rotate([0.0, 0.0, tilt]).translate([cx, W * 0.5 + rng.uniform(-1.5, 1.5), 1.8])
        parts.append(slat)
        # Iron nail studs over outer sleeper rails
        for ny in [18.0, 72.0]:
            parts.append(m3d.Manifold.cylinder(0.65, 0.85, 0.50, 10).translate([cx, ny, 7.1]))

    # Mud-caked edge rubble stones along both gutter flanks (Y=4..12 and Y=78..86)
    parts.extend(make_rubble_stones(6.0, L - 6.0, 4.0, 11.5, lambda x, y: 4.5, count=8, seed=5260, scale_range=(1.8, 3.2), root_depth=3.0))
    parts.extend(make_rubble_stones(6.0, L - 6.0, 78.5, 86.0, lambda x, y: 4.5, count=8, seed=5261, scale_range=(1.8, 3.2), root_depth=3.0))

    solid = union_all(parts)
    clip = box(L, W, 16.0, x=0.0, y=0.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# PIECE 53: Sunken Trench 4-Way / T-Junction Sump & Cast-Iron Grate
# ===========================================================================
def build_53_fc_trench_floor_t_junction():
    """
    120 x 120 x 8 mm sunken trench intersection plate featuring a heavy bolted
    cast-iron drainage sump grate in the center, 4 radiating wood-grained
    duckboard walkway approaches, and mud/rubble corners.
    """
    S = FC_LEN  # 120 mm
    base = box(S, S, 4.6, x=0.0, y=0.0, z=0.0).refine_to_length(2.5)

    def _warp_mud(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        m = smoothstep(0.6, 2.2, z) * smoothstep(0.0, 4.0, x) * smoothstep(S, S - 4.0, x) * smoothstep(0.0, 4.0, y) * smoothstep(S, S - 4.0, y)
        n = fbm3(x * 0.08, y * 0.08, z * 0.2, octaves=3, seed=5301)
        p[:, 2] += n * 0.9 * m
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    mud_base = base.warp_batch(_warp_mud)
    # Recessed sump pit under central grate (Z = 2.0..5.0 -> 2.6 mm recessed water/mud pit!)
    sump_cut = box(38.0, 38.0, 4.0, x=41.0, y=41.0, z=2.2)
    parts = [diff_all(mud_base, [sump_cut])]

    # Heavy bolted cast-iron square sump grate frame grounded to Z=2.0 (0% overhang!)
    frame_outer = chamfered_box(46.0, 46.0, 5.6, ch=0.65).translate([60.0, 60.0, 2.0])
    frame_inner = box(37.0, 37.0, 7.0, x=41.5, y=41.5, z=2.2)
    parts.append(diff_all(frame_outer, [frame_inner]))
    # Corner mounting bolts on cast-iron frame
    for bx in [39.5, 60.0, 80.5]:
        for by in [39.5, 60.0, 80.5]:
            if bx == 60.0 and by == 60.0:
                continue
            parts.append(m3d.Manifold.cylinder(0.9, 1.35, 0.95, 6).translate([bx, by, 7.4]))
    # Heavy cast-iron drainage grate bars spanning across the recessed sump pit (grounded to pit floor Z=2.0 -> 0 overhang!)
    for gx in np.linspace(44.5, 75.5, 7):
        parts.append(chamfered_box(2.2, 39.0, 4.8, ch=0.35).translate([gx, 60.0, 2.0]))
    for gy in [51.0, 69.0]:
        parts.append(chamfered_box(39.0, 2.4, 4.6, ch=0.35).translate([60.0, gy, 2.0]))

    # 4 radiating duckboard walkway arms grounded solidly into mud bed (Z=2.0..7.4 -> 0% overhang!)
    rng = np.random.default_rng(5310)
    for arm_ang in [0, 90, 180, 270]:
        arm_parts = []
        # 2 sleeper rails
        for sy in [-21.0, 21.0]:
            arm_parts.append(chamfered_box(34.0, 4.8, 3.6, ch=0.45).translate([41.0, sy, 2.0]))
        for i in range(5):
            cx = 26.5 + i * 7.2
            slat = chamfered_box(5.6, 56.0 + rng.uniform(-2.0, 2.0), 5.4, ch=0.4)
            slat = weather_wood(slat, amp=0.25, axis="y", seed=5320 + arm_ang + i, max_edge=2.5)
            arm_parts.append(slat.translate([cx, 0.0, 2.0]))
            for ny in [-21.0, 21.0]:
                arm_parts.append(m3d.Manifold.cylinder(0.6, 0.85, 0.5, 10).translate([cx, ny, 7.2]))
        arm = union_all(arm_parts).rotate([0.0, 0.0, arm_ang]).translate([60.0, 60.0, 0.0])
        parts.append(arm)

    # Corner mud rubble stones in all 4 diagonal quadrants
    for qx, qy, sd in [(14.0, 14.0, 5350), (106.0, 14.0, 5351), (14.0, 106.0, 5352), (106.0, 106.0, 5353)]:
        parts.extend(make_rubble_stones(qx - 10.0, qx + 10.0, qy - 10.0, qy + 10.0, lambda x, y: 4.8,
                                        count=4, seed=sd, scale_range=(2.0, 3.8), root_depth=3.2))

    solid = union_all(parts)
    clip = box(S, S, 16.0, x=0.0, y=0.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# PIECE 54: Foam-Edge Sandbag & Barbed-Wire Parapet Cap (Sits on 50 mm Foam Top)
# ===========================================================================
def build_54_fc_foam_top_parapet_cap():
    """
    Sits flat on top of a 50 mm XPS foam block right behind any 120 mm FC-50 wall
    to seamlessly blend the printed parapet seam into No-Man's-Land!
    Features sculpted mud apron tapering to Z=0, nested double-course burlap
    sandbags, angled iron barbed-wire pickets, rubble stones, and spent shells.
    """
    L, W = FC_LEN, 44.0
    # Sculpted organic earth mound highest along Y=0..16 (kissing wall seam) and tapering smoothly to Z=0 at Y=44!
    prof = [
        [0.0, 0.0],
        [W, 0.0],
        [W, 1.6],
        [34.0, 4.8],
        [22.0, 9.2],
        [8.0, 11.2],
        [0.0, 9.5],
    ]
    apron = extrude_x(prof, L, x0=0.0).refine_to_length(2.2)

    def _warp_apron(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        m_z = smoothstep(0.6, 2.8, z)
        m_x = smoothstep(0.0, 7.0, x) * smoothstep(L, L - 7.0, x)
        m_y = smoothstep(0.5, 4.5, y) * smoothstep(W, W - 5.0, y)
        n1 = fbm3(x * 0.07, y * 0.08, z * 0.12, octaves=3, seed=5401)
        n2 = fbm3(x * 0.22, y * 0.22, z * 0.22, octaves=2, seed=5402)
        p[:, 2] += (n1 * 1.9 + n2 * 0.55) * m_z * m_x * m_y
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts = [apron.warp_batch(_warp_apron)]

    # Staggered burlap sandbags nestled onto the parapet crest (Y = 8..22)
    parts.extend(make_sandbag_parapet(3.0, L - 3.0, y_center=10.5, z_base=8.0,
                                      courses=2, seed=5410, bag_len=23.0, bag_w=12.0, bag_h=7.2))

    # 4 chunky angled iron barbed-wire picket stakes (tilted <=26 deg -> 0% overhang!)
    for i, (px, py, tilt_x) in enumerate([(18.0, 28.0, 22.0), (48.0, 31.0, 24.0), (76.0, 27.5, 20.0), (104.0, 30.5, 24.0)]):
        stake = chamfered_box(3.0, 3.0, 20.0, ch=0.55)
        # Spool notches / collar bosses along stake (37-deg conical collars)
        for cz in [9.0, 14.5]:
            stake = union_all([stake, m3d.Manifold.cylinder(2.2, 2.5, 1.5, 14).translate([0.0, 0.0, cz])])
        stake = stake.rotate([tilt_x, (i % 2 * 2 - 1) * 8.0, 0.0]).translate([px, py, 1.5])
        parts.append(stake)

    # Rubble stones & 2 spent brass shells scattered on the mud apron
    parts.extend(make_rubble_stones(8.0, L - 8.0, 18.0, 38.0, lambda x, y: max(2.2, 10.5 * (1.0 - y / W)),
                                    count=12, seed=5420, scale_range=(2.0, 3.8), root_depth=3.5))
    parts.append(make_standing_shell(radius=1.8, height=8.5).translate([34.0, 24.0, 5.2]))
    parts.append(make_standing_shell(radius=1.8, height=8.5).translate([90.0, 22.0, 6.0]))

    solid = union_all(parts)
    clip = box(L, W, 36.0, x=0.0, y=0.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# PIECE 55: Heavy Armored Trench-Spanning Assault Bridge (150 mm)
# ===========================================================================
def build_55_fc_trench_span_bridge_heavy():
    """
    150 x 68 x 14 mm heavy armored timber-and-steel assault bridge engineered
    to span across a 90-130 mm wide sunken trench channel resting flat on top
    of two opposing 50 mm XPS foam blocks! Dead-flat Z=0 bottom -> 0% overhang!
    """
    L, W = 150.0, 68.0
    # Solid deck chassis with gentle beveled approach ramps at both ends (X=0..14 and X=136..150)
    deck_prof = [
        [0.0, 0.0],
        [L, 0.0],
        [L, 1.8],
        [L - 14.0, 6.2],
        [14.0, 6.2],
        [0.0, 1.8],
    ]
    parts = [extrude_y(deck_prof, W, y0=0.0)]

    # 3 heavy armored longitudinal steel deck stringers along outer & center rails
    for sy in [5.5, W * 0.5, W - 5.5]:
        h_s = 7.4 if sy != W * 0.5 else 6.8
        parts.append(chamfered_box(L - 22.0, 4.5, h_s, ch=0.5).translate([L * 0.5, sy, 0.0]))

    # 18 heavy wood-grained transverse bridge deck planks + bolt heads
    rng = np.random.default_rng(5501)
    n_planks = 18
    x_start, x_end = 14.5, L - 14.5
    pitch = (x_end - x_start) / n_planks
    for i in range(n_planks):
        cx = x_start + (i + 0.5) * pitch
        pw = pitch - rng.uniform(0.9, 1.3)
        pl = chamfered_box(pw, W - 12.0, 3.0, ch=0.42)
        pl = weather_wood(pl, amp=0.28, axis="y", seed=5510 + i, max_edge=2.4)
        parts.append(pl.translate([cx, W * 0.5, 5.2]))
        for by in [10.0, W - 10.0]:
            parts.append(m3d.Manifold.cylinder(0.75, 0.95, 0.55, 10).translate([cx, by, 8.0]))

    # Heavy riveted steel wheel-guard side curbs along both bridge edges (Z = 0..14 mm)
    for sy in [3.2, W - 3.2]:
        curb_prof = [
            [4.0, 0.0],
            [L - 4.0, 0.0],
            [L - 4.0, 5.0],
            [L - 15.0, 13.8],
            [15.0, 13.8],
            [4.0, 5.0],
        ]
        curb = extrude_y(curb_prof, 6.2, y0=sy - 3.1)
        parts.append(weather_stone(curb, amp=0.14, freq=0.22, seed=5540 + int(sy), max_edge=2.6))
        # Bolted vertical steel web stiffeners along the curb flanks
        for rx in np.linspace(22.0, L - 22.0, 7):
            parts.append(chamfered_box(3.4, 8.0, 13.4, ch=0.5).translate([rx, sy, 0.0]))
            parts.append(m3d.Manifold.cylinder(0.85, 1.1, 0.7, 10).translate([rx, sy, 13.3]))

    # Steel approach tread-plates bolted onto both sloped entry ramps (X=2..14 and X=136..148)
    for rx, sign in [(7.5, 1.0), (L - 7.5, -1.0)]:
        ramp_t = chamfered_box(11.5, W - 10.0, 1.8, ch=0.35).rotate([0.0, -sign * 17.5, 0.0])
        parts.append(ramp_t.translate([rx, W * 0.5, 3.2]))

    solid = union_all(parts)
    clip = box(L, W, 20.0, x=0.0, y=0.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# Runner & Dedicated Foam-Core ZIP Packager
# ===========================================================================
FOAM_BUILDERS = [
    ("50_fc_wall_corrugated_revetment.stl", build_40_fc_wall_corrugated_revetment),
    ("51_fc_wall_timber_cribbing.stl", build_41_fc_wall_timber_cribbing),
    ("52_fc_wall_riveted_steel_bulkhead.stl", build_42_fc_wall_riveted_steel_bulkhead),
    ("53_fc_wall_gothic_buttress_revetment.stl", build_43_fc_wall_gothic_buttress_revetment),
    ("54_fc_wall_half_spacer_60mm.stl", build_44_fc_wall_half_spacer_60mm),
    ("55_fc_corner_inner_90deg.stl", build_45_fc_corner_inner_90deg),
    ("56_fc_corner_outer_90deg.stl", build_46_fc_corner_outer_90deg),
    ("57_fc_corner_outer_45deg.stl", build_47_fc_corner_outer_45deg),
    ("58_fc_bunker_dugout_facade.stl", build_48_fc_bunker_dugout_facade),
    ("59_fc_mg_firing_bay_embrasure.stl", build_49_fc_mg_firing_bay_embrasure),
    ("60_fc_assault_stairs_exit.stl", build_50_fc_assault_stairs_exit),
    ("61_fc_breached_collapsed_wall.stl", build_51_fc_breached_collapsed_wall),
    ("62_fc_trench_floor_straight_90mm.stl", build_52_fc_trench_floor_straight_90mm),
    ("63_fc_trench_floor_t_junction.stl", build_53_fc_trench_floor_t_junction),
    ("64_fc_foam_top_parapet_cap.stl", build_54_fc_foam_top_parapet_cap),
    ("65_fc_trench_span_bridge_heavy.stl", build_55_fc_trench_span_bridge_heavy),
]


def main():
    t0 = time.time()
    print("=" * 78)
    print("Trench Crusade 50 mm Foam-Core Sunken Trench Works (16 High-Poly STLs: 50-65)")
    print("=" * 78)
    results = []
    for fname, fn in FOAM_BUILDERS:
        ts = time.time()
        solid = fn()
        info = export_stl(solid, fname)
        dt = time.time() - ts
        results.append(info)
        print(
            f"[OK] {fname:42s} | {info['triangles']:7,d} tris | "
            f"WT={info['watertight']} | {info['dims_mm'][0]:5.1f}x{info['dims_mm'][1]:5.1f}x{info['dims_mm'][2]:4.1f} mm | "
            f"{info['volume_cm3']:6.1f} cm3 | {dt:4.1f}s"
        )

    # Package dedicated Foam-Core set ZIP (under stl/ matching forest/abbey/farm sets)
    fc_zip = os.path.join(OUT_DIR, "foam_trench_works.zip")
    with zipfile.ZipFile(fc_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fname, _ in FOAM_BUILDERS:
            zf.write(os.path.join(OUT_DIR, fname), arcname=fname)
    print("-" * 78)
    print(f"Packaged 16 Foam-Core STLs -> {fc_zip} ({os.path.getsize(fc_zip) / 1e6:.2f} MB)")

    # Rebuild full original master ZIP (all 65 STLs)
    master_zip = os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip")
    all_stls = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".stl") and "_deep_" not in f and "_knell_" not in f)
    with zipfile.ZipFile(master_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in all_stls:
            zf.write(os.path.join(OUT_DIR, f), arcname=f)
    print(f"Repackaged {len(all_stls)} total STLs -> {master_zip} ({os.path.getsize(master_zip) / 1e6:.2f} MB)")

    # Rebuild default floorless master ZIP (all 65 STLs with the 7 floorless buildings substituted)
    fl_dir = os.path.join(OUT_DIR, "floorless")
    if os.path.isdir(fl_dir):
        fl_map = {}
        for f in os.listdir(fl_dir):
            if f.endswith("_floorless.stl"):
                fl_map[f.replace("_floorless.stl", ".stl")] = os.path.join(fl_dir, f)
        fl_zip = os.path.join(fl_dir, "terrain_kit.zip")
        with zipfile.ZipFile(fl_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for f in all_stls:
                src = fl_map.get(f, os.path.join(OUT_DIR, f))
                zf.write(src, arcname=os.path.basename(src))
        print(f"Repackaged {len(all_stls)} total STLs (floorless default) -> {fl_zip} ({os.path.getsize(fl_zip) / 1e6:.2f} MB)")
    print(f"Done in {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()
