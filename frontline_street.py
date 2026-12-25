#!/usr/bin/env python3
"""
Frontline Street Expansion (STLs 112-120) — 3 Detached Magnetized Lift-Off Buildings.

Matches the exact architectural language & modular engineering of the Fortified
Frontline Townhouse Strongpoint (91-93):
  - Thin 2.4 mm dead-flat structural floors on ALL 9 pieces (low filament, flat Z=0 bed).
  - 4.8 mm coursed chipped ashlar stone ground walls + 3.6 mm half-timber upper walls +
    steep 52-deg overlapping staggered slate roofs.
  - Recessed 6x2 mm neodymium magnet pockets (6.30 mm dia x 2.30 mm deep; 45-deg conical
    self-supporting ceilings on every Z=0 underside) — zero protruding lugs, flat wall tops.
  - Matching 76.0 mm ground / 72.0 mm second-floor elevations (3.09" and 5.92" decks) so
    all 4 frontline street buildings align for gangplanks and street-fighting layouts.
  - Built-in floor-to-floor interior wooden staircases and flush timber attic/belfry ladders.

Buildings:
  112-114: Ruined Apothecary & Field Dressing Station (116 x 148 mm, stepped street gable)
  115-117: "The Black Chalice" Fortified Tavern (172 x 116 mm, wide taproom + street dormer)
  118-120: Frontline Bell-Tower Gatehouse (116 x 116 mm, pass-through arch + hipped slate spire)
"""
import math
import os
import time
import zipfile

import manifold3d as md
import numpy as np

from cinderbrook import batten, thin_panel, timber
from generate_trench_kit import (
    BASE_DIR, OUT_DIR, box, chamfered_box, export_stl, extrude_x, extrude_y, union_all,
)
from last_vigil import MASONRY, debris, facade, lancet, relief, stone
from townhouse import (
    FLOOR_T, H_FLOOR1, H_FLOOR2,
    corner_quoin, interior_staircase, magnet_pocket_bottom, magnet_pocket_top,
    pitched_slate_roof_section, sandbag_stack, shutter_pair,
    thin_flagstone_floor, thin_plank_floor, timber_crate, wall_ladder,
)


# ---------------------------------------------------------------------------
# Extra Reusable Architectural Helpers (Zero-Support FDM)
# ---------------------------------------------------------------------------

def wall_ladder_y(x_center, y_wall, z0, z1, facing_y=-1, width=16.0):
    """Flush wall-mounted timber ladder on a +/-Y wall (bevel-backed rungs)."""
    parts = []
    for rx in (-width / 2.0 + 1.2, width / 2.0 - 1.2):
        parts.append(stone(rx, -1.5, z0, 2.4, 3.0, z1 - z0, 0.35))
    for zr in np.arange(z0 + 5.5, z1 - 2.0, 7.2):
        parts.append(relief(0.0, width - 2.0, -0.5, zr, 2.6, 2.3))
    lad = union_all(parts)
    if facing_y > 0:
        lad = lad.rotate([0, 0, 180])
    return lad.translate([x_center, y_wall, 0])


def interior_staircase_y(y_top, y_bot, x_wall, z0, z1, width=21.0, n_steps=11, wall_side=1):
    """
    Playable interior wooden staircase climbing along a +/-X wall from y_bot (bottom)
    up to y_top (top) at z1, with solid stepped base and Gothic under-stair arch.
    wall_side=+1 means anchored against +X wall (stairs extend to x_wall - width).
    """
    run = abs(y_top - y_bot)
    rise = z1 - z0
    dy = run / n_steps
    dz = rise / n_steps
    dir_y = 1.0 if y_top > y_bot else -1.0
    x0 = x_wall - width if wall_side > 0 else x_wall
    parts = []
    for i in range(n_steps):
        ya = y_bot + dir_y * i * dy
        yb = y_bot + dir_y * (i + 1) * dy
        ymin, ymax = min(ya, yb), max(ya, yb)
        step_top = z0 + (i + 1) * dz
        parts.append(box(width, dy + 0.3, step_top - z0, x0, ymin - 0.15, z0))
    # Outer stringer handrail (strictly clamped below H_FLOOR1 - 0.5)
    rx = x0 - 0.2 if wall_side > 0 else x0 + width - 2.0
    rail_poly = [
        (y_bot, z0),
        (y_bot, z0 + 9.0),
        (y_top, min(z1 + 2.0, H_FLOOR1 - 0.5)),
        (y_top, z0),
    ]
    if dir_y < 0:
        rail_poly = list(reversed(rail_poly))
    parts.append(extrude_x(rail_poly, 2.2, rx))
    stair = union_all(parts)
    # Under-stair Gothic relieving arch for filament savings & visual interest
    arch_y = y_top - dir_y * run * 0.26
    arch = lancet(arch_y, min(20.0, run * 0.32), z0 + 19.0, z0 - 0.5, -width - 5.0, width + 5.0)
    arch = arch.rotate([0, 0, 90]).translate([x0 + width * 0.5, 0.0, 0.0])
    return stair - arch


def pitched_slate_roof_y(y_min, y_max, x_half, z_eave=FLOOR_T, pitch_deg=52.0, thick=3.8, seed=800):
    """
    Steep 52-deg overlapping staggered slate roof running along Y (gables face +/-Y).
    Built by rotating pitched_slate_roof_section 90 deg around Z.
    """
    # Map Y interval [y_min, y_max] -> X interval [-y_max, -y_min] then rotate +90 deg: (x, y) -> (-y, x)
    roof_x = pitched_slate_roof_section(y_min, y_max, y_half=x_half, z_eave=z_eave,
                                        pitch_deg=pitch_deg, thick=thick, seed=seed)
    # Rotate +90 around Z maps X -> +Y, Y -> -X (symmetric in Y anyway)
    return roof_x.rotate([0, 0, 90])


def hipped_slate_spire(half_span, z_eave, pitch_deg=52.0, thick=3.8, seed=900):
    """
    Four-sided steep 52-deg pyramidal/hipped slate spire with crisp overlapping staggered
    shingles on all 4 triangular slopes and beaded hip-ridge rolls (0% supports).
    """
    tan_p = math.tan(math.radians(pitch_deg))
    cos_p = math.cos(math.radians(pitch_deg))
    sin_p = math.sin(math.radians(pitch_deg))
    h_peak = half_span * tan_p
    z_peak = z_eave + h_peak
    d_in = thick / sin_p

    # Exact hollow pyramidal shell: intersection of two orthogonal 52-deg roof prisms
    # minus slightly inset inner pyramid
    def prism_x(hs, zp):
        poly = [(-hs, z_eave), (0.0, zp), (hs, z_eave), (hs, z_eave - 2.0), (-hs, z_eave - 2.0)]
        return extrude_x(poly, hs * 2.4, -hs * 1.2)

    outer = prism_x(half_span, z_peak) ^ prism_x(half_span, z_peak).rotate([0, 0, 90])
    inner_hs = max(4.0, half_span - d_in)
    inner_zp = z_eave + inner_hs * tan_p
    inner = prism_x(inner_hs, inner_zp) ^ prism_x(inner_hs, inner_zp).rotate([0, 0, 90])
    shell = (outer - inner).trim_by_plane([0, 0, 1], z_eave)

    # Shingle courses on each of the 4 triangular faces (build -Y face, rotate x4)
    slope_len = math.hypot(half_span, h_peak)
    course_step = 5.4
    tile_len = 6.2
    tile_w = 7.0
    n_rows = int((slope_len - 4.0) / course_step)
    parts = [shell]

    for face_idx in range(4):
        rng = np.random.default_rng(seed + face_idx * 37)
        ny, nz = -sin_p, cos_p
        uy, uz = cos_p, sin_p
        face_tiles = []
        for r in range(n_rows):
            u0 = r * course_step + 0.5
            u1 = min(slope_len - 2.5, u0 + tile_len)
            if u1 - u0 < 2.2:
                continue
            # Horizontal half-width of the triangular face at u0 and u1
            w_u0 = half_span - u0 * cos_p
            w_u1 = half_span - u1 * cos_p
            w_lim = max(0.0, min(w_u0, w_u1) - 0.8)
            if w_lim < 2.2:
                continue
            p0_y, p0_z = -(half_span - u0 * cos_p), z_eave + u0 * sin_p
            p1_y, p1_z = -(half_span - u1 * cos_p), z_eave + u1 * sin_p
            x_cur = -w_lim + (0.0 if r % 2 == 0 else -tile_w * 0.45)
            while x_cur < w_lim - 1.0:
                xa = max(-w_lim, x_cur)
                xb = min(w_lim, x_cur + tile_w - 0.55)
                x_cur += tile_w
                if xb - xa < 2.2 or rng.random() < 0.06:
                    continue
                proj_bot = rng.uniform(1.1, 1.6)
                proj_top = 0.42
                yz = [
                    (p0_y - ny * 0.8, p0_z - nz * 0.8),
                    (p0_y + ny * proj_bot + uy * 0.65, p0_z + nz * proj_bot + uz * 0.65),
                    (p1_y + ny * proj_top, p1_z + nz * proj_top),
                    (p1_y - ny * 0.8, p1_z - nz * 0.8),
                ]
                face_tiles.append(extrude_x(yz, xb - xa, xa))
        if face_tiles:
            parts.append(union_all(face_tiles).rotate([0, 0, face_idx * 90]))

    # 4 corner hip ridge rolls climbing from (+/-half_span, +/-half_span, z_eave) into spire cap
    hip_dx = math.hypot(half_span, half_span)
    hip_len = math.hypot(hip_dx, h_peak)
    hip_tilt = math.degrees(math.atan2(hip_dx, h_peak))
    for ang in (45.0, 135.0, 225.0, 315.0):
        roll = md.Manifold.cylinder(hip_len - 1.5, 2.3, 1.6, 10)
        roll = roll.rotate([0, -hip_tilt, 0]).translate([half_span * math.sqrt(2), 0.0, z_eave])
        parts.append(roll.rotate([0, 0, ang]))

    # Spire stone cap / finial plinth burying all 4 hip ridge tops cleanly
    parts.append(md.Manifold.cylinder(7.0, 6.4, 3.2, 12).translate([0.0, 0.0, z_peak - 3.6]))
    return union_all(parts).trim_by_plane([0, 0, 1], z_eave)


def patriarchal_cross_finial(cx, cy, cz, scale=1.0):
    """Gusseted 45-deg self-supporting Trench Crusade Patriarchal Cross finial."""
    s = scale
    parts = [
        stone(cx, cy, cz, 2.8 * s, 2.8 * s, 20.0 * s, 0.35 * s),
        box(12.5 * s, 2.6 * s, 2.6 * s, cx, cy, cz + 9.5 * s, center_xy=True),
        box(8.5 * s, 2.6 * s, 2.4 * s, cx, cy, cz + 14.2 * s, center_xy=True),
    ]
    for arm_w, arm_z in ((12.5 * s, cz + 9.5 * s), (8.5 * s, cz + 14.2 * s)):
        for side in (-1, 1):
            g_poly = [
                (0.0, arm_z - (arm_w * 0.5 - 1.2 * s)),
                (side * (arm_w * 0.5 - 0.3 * s), arm_z + 0.2 * s),
                (0.0, arm_z + 0.2 * s),
            ]
            if side < 0:
                g_poly = list(reversed(g_poly))
            parts.append(extrude_y(g_poly, 2.2 * s, cy - 1.1 * s).translate([cx, 0, 0]))
    return union_all(parts)


def corbel_ledge_y(x_min, x_max, y_face, z_top, proj=4.6, n_brackets=5, outward_sign=-1):
    """
    45-deg self-supporting stone corbelled ledge along a +/-Y facade.
    outward_sign=-1 projects toward -Y; +1 projects toward +Y.
    """
    h_corb = proj + 2.2
    parts = []
    # Continuous bevel-backed stone sill band (45-deg underside)
    sill_poly = [
        (0.0, z_top - proj - 1.8),
        (outward_sign * proj, z_top - 1.8),
        (outward_sign * proj, z_top),
        (0.0, z_top),
    ]
    if outward_sign > 0:
        sill_poly = list(reversed(sill_poly))
    parts.append(extrude_x(sill_poly, x_max - x_min, x_min).translate([0, y_face, 0]))
    # Individual projecting stone corbel brackets below the sill
    xs = np.linspace(x_min + 5.0, x_max - 5.0, n_brackets)
    b_poly = [
        (0.0, z_top - h_corb - 2.6),
        (outward_sign * (proj + 1.0), z_top - 2.2),
        (outward_sign * (proj + 1.0), z_top - 0.2),
        (0.0, z_top - 0.2),
    ]
    if outward_sign > 0:
        b_poly = list(reversed(b_poly))
    for bx in xs:
        parts.append(extrude_x(b_poly, 3.8, bx - 1.9).translate([0, y_face, 0]))
    return union_all(parts)


def tavern_barrel(cx, cy, z0, r=5.4, h=13.5):
    """Staved wooden tavern barrel with bevel-backed iron hoops (0% overhangs)."""
    parts = [
        md.Manifold.cylinder(h * 0.5, r * 0.88, r, 16).translate([0, 0, 0]),
        md.Manifold.cylinder(h * 0.5, r, r * 0.88, 16).translate([0, 0, h * 0.5]),
    ]
    for zh, rh in ((2.0, r * 0.94), (h * 0.5 - 0.6, r * 1.03), (h - 3.0, r * 0.94)):
        parts.append(md.Manifold.cylinder(1.1, rh - 0.3, rh, 16).translate([0, 0, zh - 0.3]))
        parts.append(md.Manifold.cylinder(1.1, rh, rh - 0.2, 16).translate([0, 0, zh + 0.8]))
    # Recessed barrel lid rim
    parts.append(md.Manifold.cylinder(0.9, r * 0.88, r * 0.88, 16).translate([0, 0, h - 0.2]))
    return union_all(parts).translate([cx, cy, z0])


def cradled_war_bell(cx, cy, z0, rot_z=32.0):
    """
    Heavy Gothic bronze-style war bell resting slightly canted inside notched oak cradle
    beams on the belfry deck (0% overhangs, dramatic shelled-belfry centerpiece).
    """
    # Bell body built upright along Z (flared sound-bow mouth at bottom -> 0% overhangs!)
    rings = [
        (0.0, 12.8, 11.4, 3.2),
        (3.0, 11.4, 9.2, 4.5),
        (7.3, 9.2, 7.6, 6.2),
        (13.3, 7.6, 5.4, 4.2),
        (17.3, 5.4, 2.6, 2.4),
    ]
    bell_parts = []
    for zb, rb, rt, hh in rings:
        bell_parts.append(md.Manifold.cylinder(hh, rb, rt, 24).translate([0, 0, zb]))
    # Decorative cast inscription ribs around the waist & sound-bow
    for zr, rr in ((2.6, 12.2), (11.5, 8.6), (14.2, 7.8)):
        bell_parts.append(md.Manifold.cylinder(1.0, rr + 0.7, rr + 0.5, 24).translate([0, 0, zr]))
    # Top crown argent & yoke lug
    bell_parts.append(chamfered_box(7.2, 4.6, 4.2, 0.5).translate([0, 0, 19.2]))
    bell = union_all(bell_parts)
    # Hollow sound-bow recess (small bevelled hollow from bottom; bell sits on oak plinth so flat!)
    # Add battle-crack V-notch on front rim (apex offset from ring seam at 7.5 for 100% watertight manifold)
    crack = extrude_y([(-1.4, -0.5), (0.0, 8.3), (1.4, -0.5)], 14.0, -14.0)
    bell -= crack

    # Sturdy timber cradle base resting flat at z0 so bell sits proudly with 0% overhang
    cradle = union_all([
        stone(-9.5, 0.0, 0.0, 4.2, 24.0, 5.5, 0.4),
        stone(9.5, 0.0, 0.0, 4.2, 24.0, 5.5, 0.4),
        stone(0.0, -9.5, 0.0, 23.0, 4.2, 4.2, 0.4),
        stone(0.0, 9.5, 0.0, 23.0, 4.2, 4.2, 0.4),
        # Central timber bell-seat plinth
        md.Manifold.cylinder(3.2, 12.6, 12.0, 24).translate([0, 0, 0.0]),
    ])
    asm = union_all([cradle, bell.translate([0, 0, 2.8])])
    return asm.rotate([0, 0, rot_z]).translate([cx, cy, z0])


# ===========================================================================
# BUILDING 1 (112-114): Ruined Apothecary & Field Dressing Station
# Footprint: 116 x 148 mm | Street-facing stepped Flemish/Gothic gable
# ===========================================================================
AP_W, AP_D = 116.0, 148.0
AP_WX, AP_WY = 55.5, 71.5
AP_MAGS = [(-AP_WX, -AP_WY), (AP_WX, -AP_WY), (-AP_WX, AP_WY), (AP_WX, AP_WY)]


def build_apothecary_ground():
    """112: Apothecary Ground Floor — stone storefront, triage bay, right-wall staircase, 4 top magnets."""
    parts = [thin_flagstone_floor(AP_W, AP_D, FLOOR_T)]
    h = H_FLOOR1

    # Front street facade (-WY): arched shop entrance + sandbagged apothecary window + guild plaque
    w_front = facade(1121, [(-AP_WX, h), (AP_WX, h)],
                     [(-20.0, 36.0, 26.0, 0.0), (24.0, 20.0, 32.0, 15.0)], thickness=MASONRY)
    # Sculpted apothecary cross & mortar relief plaque above the right storefront window
    plaque = union_all([
        relief(24.0, 20.0, -MASONRY / 2, 57.0, 12.0, 2.0),
        relief(24.0, 3.0, -MASONRY / 2 - 1.6, 58.5, 9.0, 1.2),
        relief(24.0, 9.0, -MASONRY / 2 - 1.6, 61.5, 2.8, 1.2),
    ])
    sill_win = relief(24.0, 25.0, -MASONRY / 2, 11.5, 3.6, 2.2)
    step_ent = stone(-20.0, -MASONRY / 2 - 2.0, 0.0, 42.0, 5.5, 2.6, 0.4)
    parts.append(union_all([w_front, plaque, sill_win, step_ent]).translate([0, -AP_WY, 0]))
    # Sandbag firing parapet inside/below front window
    parts.append(sandbag_stack(24.0, -AP_WY - 5.5, 0.0, n_bot=3, layers=3,
                               bag_l=11.5, bag_w=7.6, bag_h=5.2, rot_z=0, seed=1122))

    # Right wall (+WX): 2 shuttered lancet windows + mid-wall buttress
    w_right = facade(1123, [(-AP_WY, h), (AP_WY, h)],
                     [(-32.0, 16.0, 36.0, 18.0), (32.0, 16.0, 36.0, 18.0)], thickness=MASONRY)
    shut = shutter_pair(-32.0, -MASONRY / 2, 18.0, 16.0, 24.0) + shutter_pair(32.0, -MASONRY / 2, 18.0, 16.0, 24.0)
    parts.append(union_all([w_right] + shut).rotate([0, 0, 90]).translate([AP_WX, 0, 0]))
    parts.append(stone(AP_WX + 3.8, 0.0, 0.0, 7.5, 10.0, 36.0, 0.8))
    parts.append(stone(AP_WX + 2.8, 0.0, 34.0, 5.5, 8.5, 28.0, 0.7))

    # Left wall (-WX): shell-breached alley entry at y=+24 + lancet slit at y=-32
    w_left = facade(1124, [(-AP_WY, h), (AP_WY, h)],
                    [(-32.0, 12.0, 38.0, 20.0), (24.0, 34.0, 26.0, 0.0)], thickness=MASONRY)
    parts.append(w_left.rotate([0, 0, -90]).translate([-AP_WX, 0, 0]))
    parts.extend(debris(1125, -AP_WX - 4.0, 24.0, 12.0, 14))

    # Rear wall (+WY, rotated 180 -> local +x is world -x): courtyard door on open left side + rear window
    w_back = facade(1126, [(-AP_WX, h), (AP_WX, h)],
                    [(16.0, 34.0, 26.0, 0.0), (-26.0, 14.0, 42.0, 32.0)], thickness=MASONRY)
    parts.append(w_back.rotate([0, 0, 180]).translate([0, AP_WY, 0]))

    # Corner quoins & stone cornice stringcourse
    for i, (cx, cy) in enumerate(AP_MAGS):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=10.2, seed=1130 + i))
    for sy in (-AP_WY, AP_WY):
        parts.append(relief(0.0, AP_W + 1.0, sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4))
        parts.append(relief(0.0, AP_W + 1.0, -sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4).mirror([0, 1, 0]))
    for sx in (-AP_WX, AP_WX):
        parts.append(relief(0.0, AP_D + 1.0, -MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4).rotate([0, 0, 90 if sx > 0 else -90]).translate([sx, 0, 0]))

    # Interior staircase climbing along Right wall (+WX) from y=-16 up to y=+56
    parts.append(interior_staircase_y(y_top=56.0, y_bot=-16.0, x_wall=AP_WX - 2.6,
                                      z0=FLOOR_T, z1=h - 3.0, width=21.0, n_steps=11, wall_side=1))
    # Interior triage/apothecary counter & supply crate
    parts.append(timber_crate(-28.0, -24.0, FLOOR_T, 22.0, 11.0, 12.5, rot_z=4.0))
    parts.append(timber_crate(-36.0, 48.0, FLOOR_T, 14.0, 12.0, 11.0, rot_z=-12.0))

    ground = union_all(parts)
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in AP_MAGS])
    return (ground - mags_top).trim_by_plane([0, 0, 1], 0.0)


def build_apothecary_second():
    """113: Apothecary Second Floor — corbeled street jetty, blown left firing parapet, stairwell & ladder."""
    h = H_FLOOR2
    stair_hole = box(22.5, 56.0, 10.0, 42.0, 26.0, -2.0, center_xy=True)
    parts = [thin_plank_floor(AP_W, AP_D, FLOOR_T, seed=1131, cutout_boxes=[stair_hole])]

    # Stairwell handrail & newel posts
    parts.append(box(2.2, 56.0, 8.5, 30.2, 26.0, FLOOR_T, center_xy=True))
    for py in (-1.0, 26.0, 53.0):
        parts.append(stone(30.2, py, FLOOR_T, 3.6, 3.6, 11.0, 0.35))

    # Front street half-timber wall (-WY): full height, twin lancets, stepped corbel sill
    w_front = timber(1132, [(-AP_WX, h), (AP_WX, h)],
                     studs=[-52, -32, 0, 32, 52],
                     braces=[(-52, -32, 8, 42), (32, 52, 42, 8)],
                     rails=[6, 42, h - 5], planks=False)
    w_front -= union_all([lancet(-20.0, 16.0, 40.0, 18.0, -10.0, 10.0),
                          lancet(20.0, 16.0, 40.0, 18.0, -10.0, 10.0)])
    parts.append(thin_panel(w_front).translate([0, -AP_WY, 0]))
    parts.append(corbel_ledge_y(-AP_WX + 5.0, AP_WX - 5.0, -AP_WY - 1.8, 17.5, proj=3.6, n_brackets=6, outward_sign=-1))
    parts.append(sandbag_stack(-20.0, -AP_WY + 1.4, 17.5, n_bot=2, layers=2, bag_l=10.5, bag_w=6.8, bag_h=4.6, seed=1133))

    # Left wall (-WX): dramatically shelled open in the middle to an 18 mm sandbagged firing balcony
    left_prof = [
        (-AP_WY, h), (-44.0, h), (-36.0, 48.0), (-28.0, 20.0),
        (-10.0, 16.0), (10.0, 18.0), (24.0, 22.0), (34.0, 44.0), (44.0, h), (AP_WY, h),
    ]
    w_left = timber(1134, left_prof,
                    studs=[-68, -46, -24, 0, 24, 46, 68],
                    braces=[(-68, -46, 8, 42), (46, 68, 42, 8)],
                    rails=[6, 42, h - 5], planks=False)
    parts.append(thin_panel(w_left).rotate([0, 0, -90]).translate([-AP_WX, 0, 0]))
    parts.append(sandbag_stack(-AP_WX + 1.8, -6.0, 16.5, n_bot=4, layers=2,
                               bag_l=13.5, bag_w=7.6, bag_h=5.0, rot_z=90, seed=1135))

    # Right wall (+WX): full-height half-timber with 2 lancet windows
    w_right = timber(1136, [(-AP_WY, h), (AP_WY, h)],
                     studs=[-68, -36, 0, 36, 68],
                     braces=[(-68, -36, 8, 42), (36, 68, 42, 8)],
                     rails=[6, 42, h - 5], planks=False)
    w_right -= union_all([lancet(-26.0, 14.0, 40.0, 20.0, -10.0, 10.0),
                          lancet(26.0, 14.0, 40.0, 20.0, -10.0, 10.0)])
    parts.append(thin_panel(w_right).rotate([0, 0, 90]).translate([AP_WX, 0, 0]))

    # Rear wall (+WY): full-height half-timber + flush attic wall ladder
    w_back = timber(1137, [(-AP_WX, h), (AP_WX, h)],
                    studs=[-52, -24, 0, 24, 52],
                    braces=[(24, 52, 8, 42)],
                    rails=[6, 42, h - 5], planks=False)
    w_back -= lancet(14.0, 14.0, 40.0, 20.0, -10.0, 10.0)
    parts.append(thin_panel(w_back).rotate([0, 0, 180]).translate([0, AP_WY, 0]))
    parts.append(wall_ladder_y(-24.0, AP_WY - 2.2, FLOOR_T, h, facing_y=-1, width=16.0))

    # 4 corner quoins & interior dressing crates
    for i, (cx, cy) in enumerate(AP_MAGS):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=10.2, seed=1138 + i))
    parts.append(timber_crate(24.0, -48.0, FLOOR_T, 16.0, 12.0, 11.5, rot_z=10.0))

    floor2 = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in AP_MAGS])
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in AP_MAGS])
    return (floor2 - mags_bot - mags_top).trim_by_plane([0, 0, 1], 0.0)


def build_apothecary_attic():
    """114: Apothecary Stepped-Gable Attic & Roof — crow-step street gable, 52° slate roof, chimney & finial."""
    hatch_cut = box(20.0, 19.5, 10.0, -24.0, 58.0, -2.0, center_xy=True)
    breach_cut = box(54.0, 62.0, 14.0, -32.0, -4.0, -2.0, center_xy=True)
    parts = [thin_plank_floor(AP_W, AP_D, FLOOR_T, seed=1141, cutout_boxes=[hatch_cut, breach_cut])]

    # Splintered floor joists bordering the breach
    for idx, yj in enumerate([-26.0, -12.0, 2.0, 16.0]):
        parts.append(box(10.0 + (idx % 2) * 3.0, 2.6, FLOOR_T - 0.1, -6.0, yj, 0.0, center_xy=True))

    x_roof_half = AP_WX + 2.8
    peak_z = FLOOR_T + x_roof_half * math.tan(math.radians(52.0))

    # Front stepped Flemish/Gothic stone gable (-WY)
    crow_prof = [
        (-AP_WX, 12.0), (-44.0, 12.0), (-44.0, 27.0), (-32.0, 27.0),
        (-32.0, 42.0), (-20.0, 42.0), (-20.0, 58.0), (-9.0, 58.0),
        (-9.0, peak_z + 4.0), (9.0, peak_z + 4.0), (9.0, 58.0),
        (20.0, 58.0), (20.0, 42.0), (32.0, 42.0), (32.0, 27.0),
        (44.0, 27.0), (44.0, 12.0), (AP_WX, 12.0),
    ]
    g_front = facade(1142, crow_prof, [(0.0, 16.0, 34.0, 14.0)], thickness=MASONRY)
    parts.append(g_front.translate([0, -AP_WY, 0]))
    parts.append(patriarchal_cross_finial(0.0, -AP_WY, peak_z + 3.5, scale=0.95))

    # Rear masonry gable (+WY)
    g_rear = facade(1143, [(-AP_WX, FLOOR_T + 2.0), (-12.0, peak_z - 12.0), (0.0, peak_z + 2.0), (AP_WX, FLOOR_T + 2.0)],
                    [(0.0, 14.0, 30.0, 14.0)], thickness=MASONRY)
    parts.append(g_rear.rotate([0, 0, 180]).translate([0, AP_WY, 0]))

    # Front intact 52° slate roof section (y = -74 .. -26)
    front_roof = pitched_slate_roof_y(-74.0, -26.0, x_half=x_roof_half, z_eave=FLOOR_T, pitch_deg=52.0, thick=3.8, seed=1144)
    blast_f = extrude_x([(-38.0, 96.0), (-20.0, 96.0), (-20.0, 24.0), (-30.0, 48.0)], 140.0, -70.0)
    parts.append(front_roof - blast_f)

    # Rear intact 52° slate roof section (y = +26 .. +74)
    rear_roof = pitched_slate_roof_y(26.0, 74.0, x_half=x_roof_half, z_eave=FLOOR_T, pitch_deg=52.0, thick=3.8, seed=1145)
    blast_r = extrude_x([(20.0, 96.0), (38.0, 96.0), (30.0, 52.0), (20.0, 24.0)], 140.0, -70.0)
    parts.append(rear_roof - blast_r)

    # Right knee-wall & exposed broken roof rafters spanning the central crater
    w_right_knee = facade(1146, [(-AP_WY, 16.0), (-18.0, 22.0), (0.0, 16.0), (22.0, 20.0), (AP_WY, 16.0)], thickness=MASONRY)
    parts.append(w_right_knee.rotate([0, 0, 90]).translate([AP_WX, 0, 0]))
    tan_p = math.tan(math.radians(52.0))
    for ry in (-22.0, -10.0, 18.0):
        raf_poly = [
            (AP_WX, FLOOR_T), (AP_WX - 3.6, FLOOR_T),
            (10.0, FLOOR_T + (AP_WX - 10.0) * tan_p),
            (10.0 + 3.6, FLOOR_T + (AP_WX - 10.0) * tan_p),
        ]
        parts.append(extrude_y(raf_poly, 3.0, ry - 1.5))

    # Tall stone chimney stack on Right slope
    ch_x, ch_y = 36.0, -44.0
    chim = union_all([
        stone(ch_x, ch_y, FLOOR_T, 16.0, 16.0, 58.0, 0.8),
        stone(ch_x, ch_y, 58.0, 14.0, 14.0, 30.0, 0.7),
        stone(ch_x, ch_y, 86.0, 16.5, 16.5, 4.2, 0.6),
        md.Manifold.cylinder(7.5, 2.5, 2.1, 16).translate([ch_x, ch_y - 3.4, 89.5]),
        md.Manifold.cylinder(7.5, 2.5, 2.1, 16).translate([ch_x, ch_y + 3.4, 89.5]),
    ])
    parts.append(chim)

    # Sandbag sniper nest & ammo crate on attic deck
    parts.append(sandbag_stack(24.0, 0.0, FLOOR_T, n_bot=3, layers=3, bag_l=13.0, bag_w=7.6, bag_h=5.0, rot_z=90, seed=1147))
    parts.append(timber_crate(28.0, 42.0, FLOOR_T, 14.0, 11.0, 9.5, rot_z=-6.0))

    # 4 corner piers housing bottom Z=0 magnet pockets
    for cx, cy in AP_MAGS:
        parts.append(box(10.2, 10.2, 12.0, cx, cy, 0.0, center_xy=True))

    attic = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in AP_MAGS])
    return (attic - mags_bot).trim_by_plane([0, 0, 1], 0.0)


# ===========================================================================
# BUILDING 2 (115-117): "The Black Chalice" Fortified Tavern & Billeting Hall
# Footprint: 172 x 116 mm | Wide arched taproom, hearth chimney & street dormer
# ===========================================================================
TV_W, TV_D = 172.0, 116.0
TV_WX, TV_WY = 83.5, 55.5
TV_MAGS_12 = [(-TV_WX, -TV_WY), (0.0, -TV_WY), (TV_WX, -TV_WY),
              (-TV_WX, TV_WY), (0.0, TV_WY), (TV_WX, TV_WY)]
TV_MAGS_23 = [(-TV_WX, -TV_WY), (0.0, -TV_WY), (-TV_WX, TV_WY), (0.0, TV_WY), (TV_WX, TV_WY)]


def build_tavern_ground():
    """115: Tavern Ground Floor — wide Gothic taproom arch, stone hearth, bar/barrels, stairs, 6 magnets."""
    parts = [thin_flagstone_floor(TV_W, TV_D, FLOOR_T)]
    h = H_FLOOR1

    # Front street facade (-WY): broad 42 mm arched entry + shuttered taproom window + Chalice plaque
    w_front = facade(1151, [(-TV_WX, h), (TV_WX, h)],
                     [(-36.0, 42.0, 24.0, 0.0), (42.0, 22.0, 32.0, 18.0)], thickness=MASONRY)
    shut_f = shutter_pair(42.0, -MASONRY / 2, 18.0, 22.0, 22.0)
    # Sculpted "Black Chalice" relief sign board on the central stone pier (x=0)
    chalice_sign = union_all([
        relief(0.0, 18.0, -MASONRY / 2, 44.0, 18.0, 2.0),
        # Chalice cup, stem, foot in crisp relief
        relief(0.0, 9.0, -MASONRY / 2 - 1.6, 54.0, 5.5, 1.3),
        relief(0.0, 2.8, -MASONRY / 2 - 1.6, 48.0, 6.2, 1.3),
        relief(0.0, 8.0, -MASONRY / 2 - 1.6, 46.2, 2.2, 1.3),
    ])
    step_f = stone(-36.0, -MASONRY / 2 - 2.0, 0.0, 48.0, 6.0, 2.8, 0.4)
    parts.append(union_all([w_front, chalice_sign, step_f] + shut_f).translate([0, -TV_WY, 0]))
    parts.append(sandbag_stack(42.0, -TV_WY - 6.0, 0.0, n_bot=3, layers=3,
                               bag_l=13.0, bag_w=8.0, bag_h=5.4, rot_z=0, seed=1152))

    # Right wall (+WX): massive stone tavern hearth & fireplace breast
    w_right = facade(1153, [(-TV_WY, h), (TV_WY, h)],
                     [(-30.0, 12.0, 36.0, 20.0)], thickness=MASONRY)
    parts.append(w_right.rotate([0, 0, 90]).translate([TV_WX, 0, 0]))
    # Interior + exterior projecting hearth breast at y=+16 (matches chimney stack on F2 & Attic!)
    hearth = union_all([
        stone(TV_WX - 4.5, 16.0, FLOOR_T, 11.0, 28.0, 32.0, 0.7),
        stone(TV_WX - 3.5, 16.0, 32.0, 9.0, 22.0, h - 32.0, 0.6),
        stone(TV_WX + 3.5, 16.0, 0.0, 7.0, 24.0, h, 0.7),
    ])
    # Cut fireplace firebox ONLY on interior taproom side (keeps exterior chimney breast 100% solid)
    hearth_cut = lancet(16.0, 16.0, 14.0, FLOOR_T, 0.5, 14.0).rotate([0, 0, 90]).translate([TV_WX, 0.0, 0.0])
    parts.append(hearth - hearth_cut)

    # Left wall (-WX): twin shuttered windows + mid buttress
    w_left = facade(1154, [(-TV_WY, h), (TV_WY, h)],
                    [(-22.0, 16.0, 34.0, 18.0), (22.0, 16.0, 34.0, 18.0)], thickness=MASONRY)
    shut_l = shutter_pair(-22.0, -MASONRY / 2, 18.0, 16.0, 22.0) + shutter_pair(22.0, -MASONRY / 2, 18.0, 16.0, 22.0)
    parts.append(union_all([w_left] + shut_l).rotate([0, 0, -90]).translate([-TV_WX, 0, 0]))
    parts.append(stone(-TV_WX - 3.8, 0.0, 0.0, 7.6, 10.0, 42.0, 0.8))

    # Rear wall (+WY, rotated 180 -> local -x is world +x): courtyard door on open right side + landing window
    w_back = facade(1155, [(-TV_WX, h), (TV_WX, h)],
                    [(-38.0, 36.0, 26.0, 0.0), (42.0, 14.0, 46.0, 38.0)], thickness=MASONRY)
    parts.append(w_back.rotate([0, 0, 180]).translate([0, TV_WY, 0]))

    # 4 corner quoins + 2 mid-wall stone pilasters (all 10.2 mm to house 6.3 mm magnets)
    for i, (cx, cy) in enumerate(TV_MAGS_12):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=10.2, seed=1156 + i))
    for sy in (-TV_WY, TV_WY):
        parts.append(relief(0.0, TV_W + 1.0, sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4))
        parts.append(relief(0.0, TV_W + 1.0, -sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4).mirror([0, 1, 0]))
    for sx in (-TV_WX, TV_WX):
        parts.append(relief(0.0, TV_D + 1.0, -MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.4).rotate([0, 0, 90 if sx > 0 else -90]).translate([sx, 0, 0]))

    # Interior staircase climbing along Left-Rear wall (+WY) from x=-6 up to x=-74
    parts.append(interior_staircase(x_start=-74.0, x_end=-6.0, y_back=TV_WY - 2.6,
                                    z0=FLOOR_T, z1=h - 3.0, width=21.0, n_steps=11))

    # Taproom bar counter + hooped ale barrels + crate
    parts.append(stone(34.0, -14.0, FLOOR_T, 34.0, 7.5, 13.5, 0.45))
    parts.append(stone(34.0, -14.0, FLOOR_T + 13.0, 36.0, 9.2, 1.6, 0.35))
    parts.append(tavern_barrel(56.0, -34.0, FLOOR_T, r=5.4, h=13.5))
    parts.append(tavern_barrel(67.5, -31.0, FLOOR_T, r=5.4, h=13.5))
    parts.append(tavern_barrel(62.0, -42.5, FLOOR_T, r=5.2, h=13.0))
    parts.append(timber_crate(-68.0, -36.0, FLOOR_T, 15.0, 12.0, 11.5, rot_z=8.0))

    ground = union_all(parts)
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in TV_MAGS_12])
    return (ground - mags_top).trim_by_plane([0, 0, 1], 0.0)


def build_tavern_second():
    """116: Tavern Second Floor — billeting hall, blown front-right MG corner, hearth breast & attic ladder."""
    h = H_FLOOR2
    stair_hole = box(54.0, 22.0, 10.0, -48.0, 42.5, -2.0, center_xy=True)
    parts = [thin_plank_floor(TV_W, TV_D, FLOOR_T, seed=1161, cutout_boxes=[stair_hole])]

    # Stairwell handrail & newel posts
    parts.append(box(54.0, 2.2, 8.5, -48.0, 30.8, FLOOR_T, center_xy=True))
    for px in (-73.0, -48.0, -23.0):
        parts.append(stone(px, 30.8, FLOOR_T, 3.6, 3.6, 11.0, 0.35))

    # Front half-timber wall (-WY): intact on Left & Center (-83.5 .. +14), shelled open on Front-Right
    front_prof = [
        (-TV_WX, h), (10.0, h), (18.0, 52.0), (26.0, 28.0),
        (36.0, 18.0), (54.0, 16.0), (70.0, 19.0), (TV_WX, 22.0),
    ]
    w_front = timber(1162, front_prof,
                     studs=[-80, -56, -28, 0, 28, 56, 80],
                     braces=[(-80, -56, 8, 42), (-28, 0, 42, 8)],
                     rails=[6, 42, h - 5], planks=False)
    w_front -= lancet(-42.0, 18.0, 40.0, 18.0, -10.0, 10.0)
    parts.append(thin_panel(w_front).translate([0, -TV_WY, 0]))
    parts.append(sandbag_stack(-42.0, -TV_WY + 1.4, 17.5, n_bot=2, layers=2, bag_l=11.0, bag_w=6.8, bag_h=4.6, seed=1163))
    parts.append(sandbag_stack(52.0, -TV_WY + 1.6, 15.5, n_bot=4, layers=2, bag_l=13.5, bag_w=7.8, bag_h=5.0, seed=1164))

    # Right wall (+WX): blown low at front-right corner, rising past chimney breast to full height at rear
    right_prof = [
        (-TV_WY, 22.0), (-36.0, 18.0), (-20.0, 22.0), (-10.0, 44.0), (2.0, h), (TV_WY, h),
    ]
    w_right = timber(1165, right_prof,
                     studs=[-52, -26, 0, 26, 52],
                     braces=[(26, 52, 8, 42)],
                     rails=[6, 42, h - 5], planks=False)
    parts.append(thin_panel(w_right).rotate([0, 0, 90]).translate([TV_WX, 0, 0]))
    parts.append(sandbag_stack(TV_WX - 1.6, -34.0, 17.5, n_bot=3, layers=2, bag_l=12.5, bag_w=7.4, bag_h=4.8, rot_z=90, seed=1166))
    # Stone chimney breast continuing up on Right wall at y=+16 + attic ladder beside it at y=+38
    parts.append(stone(TV_WX - 2.5, 14.0, FLOOR_T, 7.5, 18.0, h - FLOOR_T, 0.5))
    parts.append(stone(TV_WX + 3.0, 14.0, 0.0, 6.0, 18.0, h, 0.5))
    parts.append(wall_ladder(TV_WX - 2.2, 36.0, FLOOR_T, h, facing_x=-1, width=15.0))

    # Left wall (-WX): full-height half-timber with central lancet
    w_left = timber(1167, [(-TV_WY, h), (TV_WY, h)],
                    studs=[-52, -24, 0, 24, 52],
                    braces=[(-52, -24, 8, 42), (24, 52, 42, 8)],
                    rails=[6, 42, h - 5], planks=False)
    w_left -= lancet(0.0, 16.0, 40.0, 20.0, -10.0, 10.0)
    parts.append(thin_panel(w_left).rotate([0, 0, -90]).translate([-TV_WX, 0, 0]))

    # Rear wall (+WY): full-height half-timber with 2 lancet windows
    w_back = timber(1168, [(-TV_WX, h), (TV_WX, h)],
                    studs=[-80, -40, 0, 40, 80],
                    braces=[(-80, -40, 8, 42), (40, 80, 42, 8)],
                    rails=[6, 42, h - 5], planks=False)
    w_back -= union_all([lancet(-20.0, 15.0, 40.0, 20.0, -10.0, 10.0),
                         lancet(32.0, 15.0, 40.0, 20.0, -10.0, 10.0)])
    parts.append(thin_panel(w_back).rotate([0, 0, 180]).translate([0, TV_WY, 0]))

    # Corner & mid-wall stone/timber piers
    col_h = {(-TV_WX, -TV_WY): h, (0.0, -TV_WY): h, (TV_WX, -TV_WY): 22.0,
             (-TV_WX, TV_WY): h, (0.0, TV_WY): h, (TV_WX, TV_WY): h}
    for i, (cx, cy) in enumerate(TV_MAGS_12):
        parts.append(corner_quoin(cx, cy, 0.0, col_h[(cx, cy)], w=10.2, seed=1169 + i))

    parts.append(timber_crate(24.0, 38.0, FLOOR_T, 17.0, 13.0, 12.0, rot_z=-10.0))
    parts.append(timber_crate(44.0, 36.0, FLOOR_T, 13.0, 11.0, 10.0, rot_z=14.0))

    floor2 = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in TV_MAGS_12])
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in TV_MAGS_23])
    return (floor2 - mags_bot - mags_top).trim_by_plane([0, 0, 1], 0.0)


def build_tavern_attic():
    """117: Tavern Slate Roof & Street Dormer Loft — gabled sniper dormer, chimney stack & blown crater."""
    hatch_cut = box(19.5, 19.0, 10.0, 70.5, 36.0, -2.0, center_xy=True)
    breach_cut = box(78.0, 54.0, 14.0, 49.0, -34.0, -2.0, center_xy=True)
    parts = [thin_plank_floor(TV_W, TV_D, FLOOR_T, seed=1171, cutout_boxes=[hatch_cut, breach_cut])]

    # Splintered deck joists edging the blast cutout
    for idx, yj in enumerate([-4.0, 8.0, 20.0]):
        parts.append(box(10.0, 2.6, FLOOR_T - 0.1, 10.0 + (idx % 2) * 3.0, yj, 0.0, center_xy=True))
    for idx, xj in enumerate([20.0, 34.0, 48.0, 62.0]):
        parts.append(box(2.6, 10.0 + (idx % 2) * 3.0, FLOOR_T - 0.1, xj, -8.0, 0.0, center_xy=True))

    y_roof_half = TV_WY + 2.8
    peak_z = FLOOR_T + y_roof_half * math.tan(math.radians(52.0))

    # Left intact 52° slate roof wing (x = -86 .. -14)
    left_roof = pitched_slate_roof_section(-86.0, -14.0, y_half=y_roof_half, z_eave=FLOOR_T,
                                           pitch_deg=52.0, thick=3.8, seed=1172)
    blast_l = extrude_y([(-32.0, 96.0), (-10.0, 96.0), (-10.0, 24.0), (-22.0, 48.0)], 140.0, -70.0)
    parts.append(left_roof - blast_l)

    # Projecting Street-Facing Gabled Sniper Dormer at x = -50 on the -Y slope (0% overhangs!)
    dm_x = -50.0
    dm_w = 26.0
    dm_half = dm_w * 0.5 + 2.2
    dm_eave_z = 26.0
    dm_peak_z = dm_eave_z + dm_half * math.tan(math.radians(52.0))
    # Dormer front face + side cheeks rising straight from deck (y = -TV_WY .. -24)
    dm_front = facade(1173, [(-dm_w * 0.5, dm_eave_z), (0.0, dm_peak_z + 1.0), (dm_w * 0.5, dm_eave_z)],
                      [(0.0, 12.0, 20.0, 8.0)], thickness=4.0).translate([dm_x, -TV_WY, 0])
    dm_cheek_l = box(3.6, 30.0, dm_eave_z + 2.0, dm_x - dm_w * 0.5, -TV_WY, FLOOR_T)
    dm_cheek_r = box(3.6, 30.0, dm_eave_z + 2.0, dm_x + dm_w * 0.5 - 3.6, -TV_WY, FLOOR_T)
    dm_roof = pitched_slate_roof_y(-TV_WY - 3.0, -14.0, x_half=dm_half, z_eave=dm_eave_z,
                                   pitch_deg=52.0, thick=3.4, seed=1174).translate([dm_x, 0, 0])
    # Clip dormer roof cleanly behind main roof ridge so it never pokes past the main back slope
    dm_roof ^= box(46.0, 60.0, 120.0, dm_x, -TV_WY + 26.0, dm_eave_z - 1.0, center_xy=True)
    parts.extend([dm_front, dm_cheek_l, dm_cheek_r, dm_roof])

    # Left stone gable (-WX)
    g_left = facade(1175, [(-TV_WY, FLOOR_T + 2.0), (0.0, peak_z + 2.0), (TV_WY, FLOOR_T + 2.0)],
                    [(0.0, 14.0, 32.0, 12.0)], thickness=MASONRY)
    parts.append(g_left.rotate([0, 0, -90]).translate([-TV_WX, 0, 0]))

    # Right-rear intact slate roof wing (x = +28 .. +86, rear half y >= -4)
    right_roof = pitched_slate_roof_section(28.0, 86.0, y_half=y_roof_half, z_eave=FLOOR_T,
                                            pitch_deg=52.0, thick=3.8, seed=1176)
    right_roof ^= box(68.0, 66.0, 140.0, 57.0, 30.0, 0.0, center_xy=True)
    blast_r = extrude_y([(24.0, 96.0), (44.0, 96.0), (34.0, 52.0), (24.0, 22.0)], 140.0, -70.0)
    parts.append(right_roof - blast_r)

    # Right half-shattered gable (+WX)
    g_right = facade(1177, [(-6.0, 14.0), (0.0, peak_z + 2.0), (TV_WY, FLOOR_T + 2.0)],
                     [(24.0, 12.0, 26.0, 12.0)], thickness=MASONRY)
    parts.append(g_right.rotate([0, 0, 90]).translate([TV_WX, 0, 0]))

    # Tall tavern hearth chimney stack on Right gable at (TV_WX - 4, +14)
    ch_x, ch_y = TV_WX - 4.0, 14.0
    chim = union_all([
        stone(ch_x, ch_y, FLOOR_T, 18.0, 18.0, 60.0, 0.85),
        stone(ch_x, ch_y, 60.0, 15.5, 15.5, 32.0, 0.75),
        stone(ch_x, ch_y, 90.0, 18.2, 18.2, 4.4, 0.65),
        md.Manifold.cylinder(8.0, 2.6, 2.2, 16).translate([ch_x, ch_y - 4.0, 93.8]),
        md.Manifold.cylinder(8.0, 2.6, 2.2, 16).translate([ch_x, ch_y + 4.0, 93.8]),
    ])
    parts.append(chim)

    # Rear knee-wall, broken rafters & sandbagged loft firing position
    w_rear_knee = facade(1178, [(-TV_WX, 18.0), (-20.0, 22.0), (4.0, 16.0), (30.0, 20.0), (TV_WX, 18.0)], thickness=MASONRY)
    parts.append(w_rear_knee.rotate([0, 0, 180]).translate([0, TV_WY, 0]))
    tan_p = math.tan(math.radians(52.0))
    for rx in (-12.0, 4.0, 24.0):
        raf_poly = [
            (TV_WY, FLOOR_T), (TV_WY - 3.6, FLOOR_T),
            (10.0, FLOOR_T + (TV_WY - 10.0) * tan_p),
            (10.0 + 3.6, FLOOR_T + (TV_WY - 10.0) * tan_p),
        ]
        parts.append(extrude_x(raf_poly, 3.0, rx - 1.5))

    parts.append(sandbag_stack(-4.0, -TV_WY + 6.0, FLOOR_T, n_bot=3, layers=3, bag_l=13.0, bag_w=7.6, bag_h=5.0, rot_z=4, seed=1179))
    parts.append(sandbag_stack(46.0, -2.0, FLOOR_T, n_bot=3, layers=2, bag_l=12.5, bag_w=7.4, bag_h=4.8, rot_z=-6, seed=1180))
    parts.append(timber_crate(12.0, 38.0, FLOOR_T, 15.0, 12.0, 10.0, rot_z=6.0))

    # 5 pier bases housing bottom Z=0 magnet pockets
    for cx, cy in TV_MAGS_23:
        parts.append(box(10.2, 10.2, 10.0, cx, cy, 0.0, center_xy=True))

    attic = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in TV_MAGS_23])
    return (attic - mags_bot).trim_by_plane([0, 0, 1], 0.0)


# ===========================================================================
# BUILDING 3 (118-120): Frontline Bell-Tower Gatehouse
# Footprint: 116 x 116 mm | Pass-through Gothic arch, corbeled gallery & slate spire
# ===========================================================================
BT_W, BT_D = 116.0, 116.0
BT_WX, BT_WY = 55.5, 55.5
BT_MAGS = [(-BT_WX, -BT_WY), (BT_WX, -BT_WY), (-BT_WX, BT_WY), (BT_WX, BT_WY)]


def build_belltower_ground():
    """118: Bell-Tower Gatehouse Ground — pass-through 48 mm Gothic street arch, stairs & 4 top magnets."""
    parts = [thin_flagstone_floor(BT_W, BT_D, FLOOR_T)]
    h = H_FLOOR1

    # Front (-WY) & Rear (+WY) fortified gate walls: wide 42 mm pass-through Gothic arch (apex 71.25 mm < 76 mm)
    w_front = facade(1181, [(-BT_WX, h), (BT_WX, h)],
                     [(-12.0, 42.0, 24.0, 0.0), (32.0, 12.0, 34.0, 22.0)], thickness=MASONRY)
    parts.append(w_front.translate([0, -BT_WY, 0]))
    # Flanking heavy sloped street gate buttresses
    for bx in (-43.0, 18.0):
        parts.append(stone(bx, -BT_WY - 4.0, 0.0, 9.0, 8.0, 38.0, 0.8))
        parts.append(stone(bx, -BT_WY - 3.0, 36.0, 7.2, 6.2, 26.0, 0.7))
    parts.append(sandbag_stack(34.0, -BT_WY - 6.0, 0.0, n_bot=2, layers=3,
                               bag_l=12.0, bag_w=7.6, bag_h=5.2, rot_z=0, seed=1182))

    w_back = facade(1183, [(-BT_WX, h), (BT_WX, h)],
                    [(-12.0, 42.0, 24.0, 0.0)], thickness=MASONRY)
    parts.append(w_back.rotate([0, 0, 180]).translate([0, BT_WY, 0]))

    # Left wall (-WX): twin fortified arrow-slit embrasures + buttress
    w_left = facade(1184, [(-BT_WY, h), (BT_WY, h)],
                    [(-22.0, 10.0, 38.0, 22.0), (22.0, 10.0, 38.0, 22.0)], thickness=MASONRY)
    parts.append(w_left.rotate([0, 0, -90]).translate([-BT_WX, 0, 0]))
    parts.append(stone(-BT_WX - 4.0, 0.0, 0.0, 8.0, 10.0, 42.0, 0.8))
    parts.append(stone(-BT_WX - 3.0, 0.0, 40.0, 6.2, 8.5, 24.0, 0.7))

    # Right wall (+WX): sally-port lancet door + firing slit
    w_right = facade(1185, [(-BT_WY, h), (BT_WY, h)],
                     [(-24.0, 24.0, 32.0, 0.0), (24.0, 10.0, 38.0, 22.0)], thickness=MASONRY)
    parts.append(w_right.rotate([0, 0, 90]).translate([BT_WX, 0, 0]))

    # Beefy 11.0 mm fortified tower corner quoins & stone cornice
    for i, (cx, cy) in enumerate(BT_MAGS):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=11.0, seed=1186 + i))
    for sy in (-BT_WY, BT_WY):
        parts.append(relief(0.0, BT_W + 1.0, sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.5))
        parts.append(relief(0.0, BT_W + 1.0, -sy - MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.5).mirror([0, 1, 0]))
    for sx in (-BT_WX, BT_WX):
        parts.append(relief(0.0, BT_D + 1.0, -MASONRY / 2 - 0.1, h - 3.6, 3.6, 1.5).rotate([0, 0, 90 if sx > 0 else -90]).translate([sx, 0, 0]))

    # Interior staircase tucked cleanly along Right wall (+WX) from y=-12 up to y=+48 (clear of gate lane!)
    parts.append(interior_staircase_y(y_top=48.0, y_bot=-12.0, x_wall=BT_WX - 2.6,
                                      z0=FLOOR_T, z1=h - 3.0, width=19.0, n_steps=10, wall_side=1))
    parts.append(timber_crate(28.0, -36.0, FLOOR_T, 14.0, 11.0, 11.0, rot_z=-8.0))

    ground = union_all(parts)
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in BT_MAGS])
    return (ground - mags_top).trim_by_plane([0, 0, 1], 0.0)


def build_belltower_second():
    """119: Bell-Tower Guardroom — corbeled watch gallery ledges, half-timber walls, breached rear & belfry ladder."""
    h = H_FLOOR2
    stair_hole = box(20.5, 50.0, 10.0, 42.8, 22.0, -2.0, center_xy=True)
    parts = [thin_plank_floor(BT_W, BT_D, FLOOR_T, seed=1191, cutout_boxes=[stair_hole])]

    # Stairwell handrail & newel posts
    parts.append(box(2.2, 50.0, 8.5, 31.8, 22.0, FLOOR_T, center_xy=True))
    for py in (-2.0, 22.0, 46.0):
        parts.append(stone(31.8, py, FLOOR_T, 3.6, 3.6, 11.0, 0.35))

    # Front watch facade (-WY): half-timber guard chamber + twin embrasures + 45° corbeled stone watch ledge
    w_front = timber(1192, [(-BT_WX, h), (BT_WX, h)],
                     studs=[-50, -24, 0, 24, 50],
                     braces=[(-50, -24, 8, 42), (24, 50, 42, 8)],
                     rails=[6, 42, h - 5], planks=False)
    w_front -= union_all([lancet(-18.0, 14.0, 40.0, 18.0, -10.0, 10.0),
                          lancet(18.0, 14.0, 40.0, 18.0, -10.0, 10.0)])
    parts.append(thin_panel(w_front).translate([0, -BT_WY, 0]))
    parts.append(corbel_ledge_y(-BT_WX + 5.0, BT_WX - 5.0, -BT_WY - 1.8, 18.0, proj=4.6, n_brackets=6, outward_sign=-1))
    parts.append(sandbag_stack(-18.0, -BT_WY + 1.4, 17.5, n_bot=2, layers=2, bag_l=10.5, bag_w=6.8, bag_h=4.6, seed=1193))

    # Left watch facade (-WX): half-timber + corbeled watch ledge + flush belfry wall ladder inside
    w_left = timber(1194, [(-BT_WY, h), (BT_WY, h)],
                    studs=[-50, -24, 0, 24, 50],
                    braces=[(-50, -24, 8, 42), (24, 50, 42, 8)],
                    rails=[6, 42, h - 5], planks=False)
    w_left -= lancet(-18.0, 14.0, 40.0, 18.0, -10.0, 10.0)
    parts.append(thin_panel(w_left).rotate([0, 0, -90]).translate([-BT_WX, 0, 0]))
    parts.append(corbel_ledge_y(-BT_WY + 5.0, BT_WY - 5.0, -BT_WX - 1.8, 18.0, proj=4.6, n_brackets=6, outward_sign=-1).rotate([0, 0, -90]))
    parts.append(wall_ladder(-BT_WX + 2.2, 18.0, FLOOR_T, h, facing_x=1, width=16.0))

    # Right watch facade (+WX): full-height half-timber with firing embrasure
    w_right = timber(1195, [(-BT_WY, h), (BT_WY, h)],
                     studs=[-50, -24, 0, 24, 50],
                     braces=[(-50, -24, 42, 8), (24, 50, 8, 42)],
                     rails=[6, 42, h - 5], planks=False)
    w_right -= lancet(-20.0, 14.0, 40.0, 18.0, -10.0, 10.0)
    parts.append(thin_panel(w_right).rotate([0, 0, 90]).translate([BT_WX, 0, 0]))

    # Rear wall (+WY): shell-breached in the middle for easy hand access to the guardroom interior
    rear_prof = [
        (-BT_WX, h), (-36.0, h), (-28.0, 44.0), (-20.0, 20.0),
        (0.0, 17.0), (18.0, 22.0), (28.0, 46.0), (36.0, h), (BT_WX, h),
    ]
    w_back = timber(1196, rear_prof,
                    studs=[-50, -34, 0, 34, 50],
                    braces=[(-50, -34, 8, 42), (34, 50, 42, 8)],
                    rails=[6, 42, h - 5], planks=False)
    parts.append(thin_panel(w_back).rotate([0, 0, 180]).translate([0, BT_WY, 0]))
    parts.append(sandbag_stack(-2.0, BT_WY - 1.8, 17.0, n_bot=3, layers=2, bag_l=12.0, bag_w=7.4, bag_h=4.8, seed=1197))

    # 4 heavy 11.0 mm corner piers + ammo crate
    for i, (cx, cy) in enumerate(BT_MAGS):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=11.0, seed=1198 + i))
    parts.append(timber_crate(-28.0, -34.0, FLOOR_T, 15.0, 12.0, 11.0, rot_z=12.0))

    floor2 = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in BT_MAGS])
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in BT_MAGS])
    return (floor2 - mags_bot - mags_top).trim_by_plane([0, 0, 1], 0.0)


def build_belltower_belfry():
    """120: Belfry & Ruined 52° Hipped Slate Spire — open Gothic bell arches, cradled war bell & Patriarchal Cross."""
    hatch_cut = box(19.5, 20.0, 10.0, -43.5, 18.0, -2.0, center_xy=True)
    parts = [thin_plank_floor(BT_W, BT_D, FLOOR_T, seed=1201, cutout_boxes=[hatch_cut])]

    h_belfry = 48.0
    # Wide open Gothic arches on Front/Right (34 mm wide, apex 46.25 mm < 48 mm) &
    # classic twin paired Gothic belfry lancets on Rear/Left (apex 42.25 mm < 48 mm)
    for idx, ang in enumerate((0, 90, 180, 270)):
        if ang in (0, 90):
            openings = [(0.0, 34.0, 8.0, 6.0)]
        else:
            openings = [(-17.0, 18.0, 22.0, 12.0), (17.0, 18.0, 22.0, 12.0)]
        w_arch = facade(1202 + idx, [(-BT_WX, h_belfry), (BT_WX, h_belfry)],
                        openings, thickness=MASONRY)
        parts.append(w_arch.translate([0, -BT_WY, 0]).rotate([0, 0, ang]))

    # 4 corner stone piers up to belfry eave + corbeled cornice ring supporting the 52° spire
    for i, (cx, cy) in enumerate(BT_MAGS):
        parts.append(corner_quoin(cx, cy, 0.0, h_belfry, w=11.0, seed=1206 + i))
    for ang in (0, 90, 180, 270):
        parts.append(corbel_ledge_y(-BT_WX - 4.0, BT_WX + 4.0, -BT_WY - 2.4, h_belfry, proj=3.4, n_brackets=5, outward_sign=-1).rotate([0, 0, ang]))

    # 4-sided steep 52° overlapping hipped slate spire resting at Z = h_belfry - 1.5
    spire_hs = BT_WX + 5.2
    spire_eave = h_belfry - 1.5
    spire_peak = spire_eave + spire_hs * math.tan(math.radians(52.0))
    spire = hipped_slate_spire(spire_hs, z_eave=spire_eave, pitch_deg=52.0, thick=3.8, seed=1210)
    # Clean pointed-top artillery shell breach on the Front (-Y) right-hand spire slope
    # (pointed >56 deg upper crown = zero floating shingle rim and 100% watertight)
    breach_poly = [
        (4.0, spire_eave + 2.0),
        (34.0, spire_eave + 2.0),
        (28.0, spire_eave + 20.0),
        (19.0, spire_eave + 34.0),
        (10.0, spire_eave + 22.0),
    ]
    spire_breach = extrude_y(breach_poly, 48.0, -spire_hs - 4.0)
    parts.append(spire - spire_breach)

    # Tall iron Patriarchal Cross finial crowning the spire apex
    parts.append(patriarchal_cross_finial(0.0, 0.0, spire_peak + 2.0, scale=1.05))

    # Cracked bronze-style war bell resting on oak cradle beams + sandbagged sniper perch
    parts.append(cradled_war_bell(20.0, 20.0, FLOOR_T, rot_z=30.0))
    parts.append(sandbag_stack(-10.0, -BT_WY + 7.0, FLOOR_T, n_bot=3, layers=2,
                               bag_l=12.5, bag_w=7.4, bag_h=4.8, rot_z=0, seed=1212))

    belfry = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in BT_MAGS])
    return (belfry - mags_bot).trim_by_plane([0, 0, 1], 0.0)


# ---------------------------------------------------------------------------
# Build Manifest, Interference Check & ZIP Packaging
# ---------------------------------------------------------------------------

STREET_BUILDINGS = [
    ("Ruined Apothecary & Dressing Station", [
        ("112_apothecary_ground_floor.stl", build_apothecary_ground),
        ("113_apothecary_second_floor.stl", build_apothecary_second),
        ("114_apothecary_attic_roof.stl", build_apothecary_attic),
    ]),
    ("The Black Chalice Fortified Tavern", [
        ("115_tavern_ground_floor.stl", build_tavern_ground),
        ("116_tavern_second_floor.stl", build_tavern_second),
        ("117_tavern_attic_roof.stl", build_tavern_attic),
    ]),
    ("Frontline Bell-Tower Gatehouse", [
        ("118_belltower_ground_arch.stl", build_belltower_ground),
        ("119_belltower_second_guardroom.stl", build_belltower_second),
        ("120_belltower_belfry_spire.stl", build_belltower_belfry),
    ]),
]


def pack():
    """Package frontline_street.zip, per-building ZIPs, and refresh master ZIPs."""
    per_building_zips = [
        ("ruined_apothecary.zip", STREET_BUILDINGS[0][1]),
        ("black_chalice_tavern.zip", STREET_BUILDINGS[1][1]),
        ("belltower_gatehouse.zip", STREET_BUILDINGS[2][1]),
    ]
    for zname, pieces in per_building_zips:
        zpath = os.path.join(OUT_DIR, zname)
        with zipfile.ZipFile(zpath, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for fn, _ in pieces:
                zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
        print(f"Packaged 3 STLs -> {zpath} ({os.path.getsize(zpath) / 1e6:.2f} MB)")

    street_files = [
        "91_townhouse_ground_floor.stl",
        "92_townhouse_second_floor.stl",
        "93_townhouse_attic_roof.stl",
    ] + [fn for _, group in STREET_BUILDINGS for fn, _ in group]

    set_zip = os.path.join(OUT_DIR, "frontline_street.zip")
    with zipfile.ZipFile(set_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fn in street_files:
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
    print(f"Packaged {len(street_files)} Frontline Street STLs (4 buildings) -> {set_zip} ({os.path.getsize(set_zip) / 1e6:.2f} MB)")

    all_stls = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".stl") and "_deep_" not in f and "_knell_" not in f)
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
    print("=" * 84)
    print("Frontline Street Expansion — 3 Magnetized Lift-Off Buildings (STLs 112-120)")
    print("=" * 84)
    for bname, pieces in STREET_BUILDINGS:
        print(f"\n--- {bname} ---")
        solids = []
        for fn, builder in pieces:
            s = builder()
            solids.append(s)
            print(export_stl(s, fn))

        s1 = solids[0]
        s2 = solids[1].translate([0, 0, H_FLOOR1])
        s3 = solids[2].translate([0, 0, H_FLOOR1 + H_FLOOR2])
        ov12 = (s1 ^ s2).volume()
        ov23 = (s2 ^ s3).volume()
        print(f"[FIT CHECK] {bname}: F1^F2 = {ov12:.4f} mm3 | F2^F3 = {ov23:.4f} mm3")
        assert ov12 < 0.01 and ov23 < 0.01, f"Stack collision in {bname}: {ov12}, {ov23}"

    pack()
    print(f"\nDone in {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()
