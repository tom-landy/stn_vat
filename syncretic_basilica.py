#!/usr/bin/env python3
"""
Basilica of the Iron Word — 3-Story Magnetized Lift-Off Syncretic War-Basilica (STLs 121-123).

Lore-authentic Trench Crusade architecture (New Syncretic Orthodox Church + WWI Siege):
  - Explicitly NON-pointy-Gothic: heavy Byzantine-Romanesque Crusader basilica form with
    round stepped arches, bold vertical pilaster strips (lesenes), 45-deg Lombard corbel
    cornice bands, a semi-circular projecting eastern apse with stepped half-dome conch,
    and a monumental octagonal Byzantine drum + ribbed hemispherical cupola (artillery-breached
    on one quadrant for tabletop playability & zero-support FDM printing).
  - Religious & WWI siege details: three-barred Syncretic Orthodox Cross finial (with slanted
    footrest bar), carved 3-arch interior Iconostasis screen, entombed Saint's Reliquary Altar,
    riveted WWI bunker blast shields, sandbag firing positions, and a Synod of Strategic
    Prophecy acoustic/radio listening dish & mast on the upper roof terrace.
  - Shared modular engineering: thin 2.4 mm dead-flat Z=0 floors on ALL 3 stories, recessed
    6x2 mm neodymium magnet pockets (6.30 x 2.30 mm, 45-deg conical underside ceilings,
    6 pairs per seam = 24 magnets total), matching 78.4 mm (3.09") & 150.4 mm (5.92") decks,
    interior stairs & flush attic ladder, and <= 212 x 166 mm footprint (fits 220 mm beds!).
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
    FLOOR_T, H_FLOOR1, H_FLOOR2,
    corner_quoin, interior_staircase, magnet_pocket_bottom, magnet_pocket_top,
    sandbag_stack, thin_flagstone_floor, thin_plank_floor, timber_crate, wall_ladder,
)
from frontline_street import corbel_ledge_y

# ---------------------------------------------------------------------------
# Basilica Modular Dimensions & 6x2 mm Magnet Layout
# ---------------------------------------------------------------------------
NAVE_W = 168.0          # Main nave X span (-84 .. +84)
NAVE_D = 152.0          # Main nave Y span (-76 .. +76)
WX = 81.5               # Nave wall centerline X (+/-81.5)
WY = 73.5               # Nave wall centerline Y (+/-73.5)

APSE_CX = 81.5          # Semi-circular eastern apse center X (merges into +WX wall)
APSE_R_OUT = 36.0       # Apse outer radius -> max X = 117.5 (total X ~ 205 mm <= 220 mm bed!)
APSE_R_IN = 30.8        # Apse inner radius (5.2 mm thick curved masonry wall)

# 6 heavy Romanesque piers per seam (12 magnets Ground<->Gallery, 12 magnets Gallery<->Cupola)
MAGS_BASILICA = [
    (-WX, -WY), (0.0, -WY), (WX, -WY),
    (-WX, WY),  (0.0, WY),  (WX, WY),
]


# ---------------------------------------------------------------------------
# Byzantine-Romanesque Architectural Primitives (Round Arches, Domes, Crosses)
# ---------------------------------------------------------------------------

def romanesque_arch(cx, width, spring_z, base_z, y0, y1, n_seg=20):
    """
    True round semi-circular Byzantine-Romanesque arch prism along Y=[y0, y1].
    Traces a full 180-deg semi-circle (zero pointy gothic tip!) — standard 14-44 mm
    arches print cleanly without supports on 0.4 mm FDM nozzles thanks to the short
    crown bridge.
    """
    r = width * 0.5
    pts = [(cx - r, base_z)]
    for k in range(n_seg + 1):
        ang = math.pi * (1.0 - k / n_seg)  # pi -> 0
        pts.append((cx + r * math.cos(ang), spring_z + r * math.sin(ang)))
    pts.append((cx + r, base_z))
    return extrude_y(pts, y1 - y0, y0)


def romanesque_facade(seed, outline, openings=(), thickness=MASONRY, pilasters=()):
    """
    Heavy Byzantine-Romanesque coursed stone facade in local X/Z (exterior at -Y):
    - Chipped ashlar courses + projecting vertical pilaster strips (lesenes)
    - Concentric stepped round Romanesque archivolts + projecting keystone + impost blocks
    - Zero pointy Gothic tracery!
    """
    rng = np.random.default_rng(seed)
    lo, hi = outline[0][0], outline[-1][0]
    top = max(h for _, h in outline)
    y = -thickness * 0.5
    parts = [box(hi - lo, thickness, top, lo, y, 2.0)]

    # Coursed Romanesque ashlar blocks (slightly heavier courses than townhouse)
    for row, z in enumerate(np.arange(3.0, top, 7.2)):
        x = lo + 0.3
        while hi - x > 2.5:
            length = rng.uniform(11.0, 19.0) if row % 2 == 0 or x > lo + 1 else 8.0
            if hi - x < length + 4.0:
                length = hi - x - 0.2
            depth = rng.uniform(0.55, 1.05)
            block = relief(x + length * 0.5, length - 0.55, y, z, 6.75, depth)
            if rng.random() < 0.42:
                chip = rng.uniform(0.8, 3.0)
                corner = x + length - 0.275
                block -= extrude_y([(corner - chip, z + 6.9), (corner + 0.4, z + 6.9),
                                    (corner + 0.4, z + 6.6 - chip)], 2.2, y - 1.2)
            parts.append(block)
            parts.append(block.mirror([0, 1, 0]))
            x += length

    # Projecting vertical Romanesque pilaster strips (lesenes)
    for px in pilasters:
        parts.append(relief(px, 6.2, y, 2.0, top - 2.0, 2.0))
        parts.append(relief(px, 6.2, y, 2.0, top - 2.0, 2.0).mirror([0, 1, 0]))

    # Stepped round Romanesque archivolts, impost blocks, and keystones
    cuts = []
    for ox, ow, spring, bottom in openings:
        # Outer stepped archivolt ring & inner roll ring
        parts.append(romanesque_arch(ox, ow + 9.0, spring, max(2.0, bottom), y - 2.1, y + 1.0))
        parts.append(romanesque_arch(ox, ow + 4.5, spring, max(2.0, bottom), y - 3.3, y + 1.0))
        parts.append(romanesque_arch(ox, ow + 6.0, spring, max(2.0, bottom), -y - 1.0, -y + 1.2))
        # Carved impost capitals at arch springing line
        for side in (-1, 1):
            parts.append(relief(ox + side * (ow * 0.5 + 3.2), 6.2, y - 0.5, spring - 3.2, 3.4, 2.8))
        # Pronounced Romanesque keystone block at the round crown
        z_apex = spring + ow * 0.5
        parts.append(relief(ox, 4.8, y - 0.8, z_apex - 0.6, 5.6, 3.3))
        # Window/door cutout
        cuts.append(romanesque_arch(ox, ow, spring, bottom, y - 5.5, -y + 2.5))
        if bottom > 1.0:
            parts.append(relief(ox, ow + 10.0, y, bottom - 6.0, 6.0, 3.4))

    shape = extrude_y([(lo, 2.0), (hi, 2.0), *reversed(outline)], thickness + 12.0, y - 6.0)
    wall = (union_all(parts) ^ shape)
    if cuts:
        wall -= union_all(cuts)
    return wall


def syncretic_orthodox_cross(cx, cy, cz, scale=1.0):
    """
    Three-barred Syncretic Orthodox Cross (New Syncretic Orthodox Church of Trench Crusade):
    top titulus bar, main crossbeam, and slanted lower footrest bar — all with 45-deg
    self-supporting underside gussets for crisp support-free FDM printing.
    """
    s = scale
    parts = [
        stone(cx, cy, cz, 3.2 * s, 3.2 * s, 26.0 * s, 0.35 * s),
        # Top titulus bar
        box(8.4 * s, 2.8 * s, 2.4 * s, cx, cy, cz + 19.6 * s, center_xy=True),
        # Main crossbeam
        box(15.6 * s, 2.8 * s, 2.8 * s, cx, cy, cz + 13.6 * s, center_xy=True),
    ]
    # 45-deg self-supporting underside gussets for top & main bars
    for arm_w, arm_z in ((8.4 * s, cz + 19.6 * s), (15.6 * s, cz + 13.6 * s)):
        for side in (-1, 1):
            gp = [
                (0.0, arm_z - (arm_w * 0.5 - 1.4 * s)),
                (side * (arm_w * 0.5 - 0.3 * s), arm_z + 0.2 * s),
                (0.0, arm_z + 0.2 * s),
            ]
            if side < 0:
                gp = list(reversed(gp))
            parts.append(extrude_y(gp, 2.4 * s, cy - 1.2 * s).translate([cx, 0, 0]))

    # Classic Orthodox slanted lower footrest bar (tilted 24 deg, gusseted cleanly)
    foot_poly = [
        (-4.6 * s, cz + 5.2 * s),
        (4.6 * s, cz + 9.2 * s),
        (4.6 * s, cz + 11.4 * s),
        (-4.6 * s, cz + 7.4 * s),
    ]
    parts.append(extrude_y(foot_poly, 2.6 * s, cy - 1.3 * s).translate([cx, 0, 0]))
    # Footrest underside gusset so left/right wings stay <= 45 deg
    fg = [
        (0.0, cz + 2.8 * s),
        (4.4 * s, cz + 9.4 * s),
        (0.0, cz + 9.4 * s),
        (-4.4 * s, cz + 5.4 * s),
    ]
    parts.append(extrude_y(fg, 2.2 * s, cy - 1.1 * s).translate([cx, 0, 0]))
    return union_all(parts)


def wwi_bunker_blast_shield(cx, y_face, z_bot, width=28.0, height=22.0):
    """Riveted WWI poured-concrete & steel bunker blast hood bolted over a lower basilica window."""
    parts = [
        # Heavy sloped concrete glacis apron (0% overhang, resting on wall/ground)
        relief(cx, width, y_face, z_bot, height, 4.4),
        # Steel armor shutter plate with narrow horizontal firing loophole
        relief(cx, width - 4.0, y_face - 3.8, z_bot + 3.0, height - 6.0, 1.8),
    ]
    # Vertical iron bolt strips / rivets
    for dx in (-width * 0.5 + 3.0, width * 0.5 - 3.0):
        parts.append(relief(cx + dx, 2.4, y_face - 4.0, z_bot + 2.0, height - 4.0, 2.2))
    shield = union_all(parts)
    # Peaked 42-deg firing slit cut through the shield
    slit = romanesque_arch(cx, width - 12.0, z_bot + height * 0.42, z_bot + height * 0.34, y_face - 12.0, y_face + 8.0)
    return shield - slit


def synod_listening_dish(cx, cy, z0, rot_z=-35.0):
    """
    Synod of Strategic Prophecy acoustic/radio parabolic dish & tripod mast mounted on a
    concrete roof plinth (100% support-free: 45-deg upward-tilted thick parabolic bowl on
    heavy braced pedestal + vertical cross-antenna!).
    """
    # Octagonal concrete pedestal pad
    ped = union_all([
        md.Manifold.cylinder(4.5, 13.5, 12.0, 8),
        md.Manifold.cylinder(11.0, 6.2, 4.6, 12).translate([0, 0, 4.0]),
    ])
    # Upward-facing ribbed acoustic dish tilted 34 deg from horizontal (56 deg from vertical -> self-supporting!)
    dish_out = md.Manifold.cylinder(11.0, 4.6, 16.5, 24)
    dish_in = md.Manifold.cylinder(10.0, 3.0, 14.0, 24).translate([0, 0, 2.2])
    bowl = (dish_out - dish_in)
    # Central brass receiver horn spire rising straight out of dish center
    horn = union_all([
        md.Manifold.cylinder(13.0, 2.2, 0.9, 12).translate([0, 0, 2.0]),
        md.Manifold.cylinder(2.4, 3.2, 1.4, 12).translate([0, 0, 14.0]),
    ])
    # Exterior strengthening ribs on the dish underside
    ribs = []
    for k in range(8):
        rib = extrude_x([(-4.6, 0.0), (-16.2, 10.5), (-14.5, 11.2), (-3.8, 0.0)], 1.8, -0.9)
        ribs.append(rib.rotate([0, 0, k * 45.0]))
    dish_asm = union_all([bowl, horn] + ribs).rotate([26.0, 0.0, 0.0]).translate([0, 0, 13.0])

    # Flanking vertical Synod telegraph/radio mast with twin signal cross-bars
    mast = union_all([
        stone(11.5, 6.0, 0.0, 4.4, 4.4, 12.0, 0.4),
        md.Manifold.cylinder(34.0, 1.6, 0.9, 10).translate([11.5, 6.0, 11.5]),
        box(10.0, 1.6, 1.8, 11.5, 6.0, 34.0, center_xy=True),
        box(7.0, 1.6, 1.6, 11.5, 6.0, 40.0, center_xy=True),
    ])
    return union_all([ped, dish_asm, mast]).rotate([0, 0, rot_z]).translate([cx, cy, z0])


def reliquary_altar(cx, cy, z0):
    """Heavy carved stone Saint's Reliquary Altar & sarcophagus inside the eastern apse."""
    parts = [
        # Two-stepped stone sanctuary dais
        stone(0, 0, 0.0, 28.0, 42.0, 2.8, 0.4),
        stone(0, 0, 2.4, 22.0, 34.0, 2.8, 0.4),
        # Carved altar mensa & stone sarcophagus chest
        chamfered_box(14.5, 25.0, 13.5, 0.6).translate([0, 0, 4.8]),
        chamfered_box(16.5, 27.5, 2.4, 0.5).translate([0, 0, 17.8]),
        # Brass-style candlestick / reliquary shrine casket atop the altar
        chamfered_box(8.0, 14.0, 6.5, 0.6).translate([0, 0, 19.8]),
    ]
    # Relief blind-arcade pilasters along altar front
    for dy in (-9.0, -3.0, 3.0, 9.0):
        parts.append(relief(dy, 2.4, -7.2, 5.5, 11.5, 0.9).rotate([0, 0, -90]))
    return union_all(parts).translate([cx, cy, z0])


def apse_curved_wall(cx, cy, r_out, r_in, z0, h, window_angles=(-45.0, 0.0, 45.0), win_w=16.0, win_spring=32.0, win_bot=18.0, cap_half_dome=False):
    """
    Semi-circular Byzantine-Romanesque Eastern Apse wall (X >= cx) with projecting
    vertical stone pilaster ribs, Lombard cornice band, round Romanesque apse windows,
    and optional stepped self-supporting Byzantine half-dome conch cap!
    """
    n = 36
    outer = md.Manifold.cylinder(h, r_out, r_out, n)
    inner = md.Manifold.cylinder(h + 2.0, r_in, r_in, n).translate([0, 0, -1.0])
    ring = outer - inner
    # Keep only the +X semicircle (x >= -1.0 so it overlaps cleanly with +WX wall)
    semi = ring ^ box(r_out + 6.0, r_out * 2.4, h + 4.0, -1.0, -r_out * 1.2, -1.0)

    parts = [semi.translate([0, 0, z0])]
    # Projecting vertical Byzantine pilaster ribs around the apse exterior
    for ang in (-72.0, -24.0, 24.0, 72.0):
        rad = math.radians(ang)
        px = (r_out + 0.6) * math.cos(rad)
        py = (r_out + 0.6) * math.sin(rad)
        parts.append(stone(0, 0, z0, 4.4, 5.0, h, 0.5).rotate([0, 0, ang]).translate([px, py, 0]))

    # Corbeled upper stone cornice ring (45-deg self-supporting underside)
    corn_bot = md.Manifold.cylinder(2.4, r_out - 0.2, r_out + 2.0, n).translate([0, 0, z0 + h - 4.8])
    corn_top = md.Manifold.cylinder(2.5, r_out + 2.0, r_out + 2.0, n).translate([0, 0, z0 + h - 2.5])
    corn_in = md.Manifold.cylinder(8.0, r_in, r_in, n).translate([0, 0, z0 + h - 6.0])
    corn = ((union_all([corn_bot, corn_top]) - corn_in) ^ box(r_out + 8.0, r_out * 2.5, 12.0, -1.0, -r_out * 1.25, z0 + h - 6.0))
    parts.append(corn)

    if cap_half_dome:
        # Broad curved Byzantine half-dome conch roof (steep lower haunch rounding smoothly over)
        conch_layers = []
        r_cur = r_out + 1.8
        z_cur = z0 + h - 0.5
        n_steps = 10
        prof_c = [(r_cur, z_cur)]
        for s_idx in range(1, n_steps + 1):
            t = s_idx / n_steps
            # True quarter-ellipse dome shoulder (aspect 0.88: broad & rounded, not pointy!)
            theta = t * math.radians(78.0)
            ri = max(3.5, r_cur * math.cos(theta))
            zi = (z0 + h - 0.5) + r_cur * 0.88 * math.sin(theta)
            prof_c.append((ri, zi))
        for (ra, za), (rb, zb) in zip(prof_c[:-1], prof_c[1:]):
            dh = zb - za
            ring_o = md.Manifold.cylinder(dh + 0.35, ra, rb, n).translate([0, 0, za])
            ring_i = md.Manifold.cylinder(dh + 0.9, max(1.0, ra - 4.5), max(0.5, rb - 4.5), n).translate([0, 0, za - 0.3])
            conch_layers.append(ring_o - ring_i)
        # Low rounded top dome cap
        r_last, z_last = prof_c[-1]
        conch_layers.append(md.Manifold.cylinder(3.2, r_last + 0.3, 1.5, 16).translate([0, 0, z_last - 0.3]))
        conch = union_all(conch_layers) ^ box(r_out + 8.0, r_out * 2.5, 90.0, -1.0, -r_out * 1.25, z0 + h - 1.0)
        parts.append(conch)

    wall = union_all(parts)
    # Radial round Romanesque apse windows
    cuts = []
    for ang in window_angles:
        wcut = romanesque_arch(0.0, win_w, z0 + win_spring, z0 + win_bot, -r_out - 8.0, r_out + 8.0)
        # Rotate so arch prism aims radially along +X then rotate by ang
        cuts.append(wcut.rotate([0, 0, 90 + ang]))
    if cuts:
        wall -= union_all(cuts)
    return wall.translate([cx, cy, 0])


def byzantine_dome_on_drum(cx, cy, z0, r_drum=54.0, h_drum=34.0, breach=True):
    """
    Monumental Byzantine 8-sided stone drum (pierced by 8 round Romanesque arched windows)
    supporting a broad, heavy ribbed hemispherical Byzantine dome crowned with a low
    stepped lantern collar and three-barred Syncretic Orthodox Cross!
    """
    n_drum = 8
    drum_out = md.Manifold.cylinder(h_drum, r_drum, r_drum, n_drum).rotate([0, 0, 22.5])
    drum_in = md.Manifold.cylinder(h_drum + 2.0, r_drum - 5.4, r_drum - 5.4, n_drum).rotate([0, 0, 22.5]).translate([0, 0, -1.0])
    drum = drum_out - drum_in

    drum_parts = [drum]
    for k in range(8):
        ang = math.radians(k * 45.0 + 22.5)
        vx, vy = (r_drum - 0.5) * math.cos(ang), (r_drum - 0.5) * math.sin(ang)
        drum_parts.append(stone(0, 0, 0.0, 4.6, 4.6, h_drum, 0.5).rotate([0, 0, k * 45.0 + 22.5]).translate([vx, vy, 0]))
    corn = (
        union_all([
            md.Manifold.cylinder(2.6, r_drum - 0.5, r_drum + 2.6, n_drum).rotate([0, 0, 22.5]).translate([0, 0, h_drum - 4.8]),
            md.Manifold.cylinder(2.4, r_drum + 2.6, r_drum + 2.6, n_drum).rotate([0, 0, 22.5]).translate([0, 0, h_drum - 2.4]),
        ])
        - md.Manifold.cylinder(8.0, r_drum - 5.4, r_drum - 5.4, n_drum).rotate([0, 0, 22.5]).translate([0, 0, h_drum - 6.0])
    )
    drum_parts.append(corn)

    drum_solid = union_all(drum_parts)
    # 8 true round Romanesque drum windows (one per octagonal face)
    win_cuts = []
    for k in range(8):
        w = romanesque_arch(0.0, 14.0, 17.5, 6.5, -r_drum - 10.0, 0.0)
        win_cuts.append(w.rotate([0, 0, k * 45.0]))
    drum_solid -= union_all(win_cuts)

    # Broad hemispherical Byzantine Dome rising from z = h_drum - 0.5
    # Follows a true full hemispherical arc (height ~ 0.96 * R) with 12 lead-seam ribs!
    r_base = r_drum * math.cos(math.radians(22.5)) + 2.0  # ~51.9 mm
    dome_parts = []
    n_rings = 14
    r_top_oculus = 15.0
    z_base = h_drum - 0.6
    # Map angle from 0 deg (vertical haunch) up to 73 deg (broad rounded crown meeting lantern collar)
    ang_max = math.acos(r_top_oculus / r_base)  # ~73.2 deg
    profile = []
    for i in range(n_rings + 1):
        theta = (i / n_rings) * ang_max
        ri = r_base * math.cos(theta)
        zi = z_base + (r_base * 0.94) * math.sin(theta)
        profile.append((ri, zi))

    n_dome = 28
    shell_thick = 4.8
    for (ra, za), (rb, zb) in zip(profile[:-1], profile[1:]):
        hh = zb - za
        ro = md.Manifold.cylinder(hh + 0.35, ra, rb, n_dome).translate([0, 0, za])
        ri = md.Manifold.cylinder(hh + 0.95, max(2.0, ra - shell_thick), max(2.0, rb - shell_thick), n_dome).translate([0, 0, za - 0.3])
        dome_parts.append(ro - ri)

    # 12 projecting vertical Byzantine lead-seam dome ribs hugging the hemisphere
    for k in range(12):
        ang = k * 30.0
        rib_segs = []
        for (ra, za), (rb, zb) in zip(profile[:-1], profile[1:]):
            p_yz = [
                (ra - 1.5, za), (ra + 1.4, za),
                (rb + 1.2, zb + 0.15), (rb - 1.5, zb + 0.15),
            ]
            rib_segs.append(extrude_x(p_yz, 2.3, -1.15))
        dome_parts.append(union_all(rib_segs).rotate([0, 0, ang]))

    # Low stepped Byzantine lantern collar & shallow domed cap (NOT a pointy spire!)
    z_crown = profile[-1][1]
    lantern = union_all([
        md.Manifold.cylinder(6.5, r_top_oculus + 1.6, r_top_oculus + 1.6, 16).translate([0, 0, z_crown - 1.5]),
        md.Manifold.cylinder(4.0, r_top_oculus + 2.4, r_top_oculus * 0.62, 16).translate([0, 0, z_crown + 4.8]),
        md.Manifold.cylinder(3.2, r_top_oculus * 0.62, 3.2, 16).translate([0, 0, z_crown + 8.6]),
    ])
    # Solid stepped inner ceiling inside the lantern cap for clean FDM bridging
    lantern -= md.Manifold.cylinder(6.0, r_top_oculus - 3.6, r_top_oculus - 6.0, 16).translate([0, 0, z_crown - 2.2])
    dome_parts.append(lantern)

    # Crown the Byzantine cupola with a bold three-barred Syncretic Orthodox Cross!
    dome_parts.append(syncretic_orthodox_cross(0.0, 0.0, z_crown + 11.2, scale=1.12))

    full_dome = union_all([drum_solid] + dome_parts)

    if breach:
        # Dramatic artillery shell blast on Front-Right quadrant (+X, -Y) of the cupola
        breach_poly = [
            (8.0, h_drum - 12.0),
            (58.0, h_drum - 12.0),
            (54.0, h_drum + 16.0),
            (32.0, h_drum + 34.0),
            (14.0, h_drum + 18.0),
        ]
        shell_cut = extrude_y(breach_poly, 68.0, -68.0).rotate([0, 0, 26.0])
        full_dome -= shell_cut

    return full_dome.translate([cx, cy, z0])


def thin_basilica_floor(include_apse=True, is_flagstone=True, seed=1210, cutout_boxes=()):
    """Thin 2.4 mm dead-flat basilica floor deck covering nave + semi-circular eastern apse."""
    if is_flagstone:
        nave = thin_flagstone_floor(NAVE_W, NAVE_D, FLOOR_T)
    else:
        nave = thin_plank_floor(NAVE_W, NAVE_D, FLOOR_T, seed=seed)

    if include_apse:
        # Matching thin 2.4 mm semi-circular apse sanctuary floor
        apse_core = md.Manifold.cylinder(FLOOR_T, APSE_R_OUT, APSE_R_OUT, 36)
        apse_semi = (apse_core ^ box(APSE_R_OUT + 4.0, APSE_R_OUT * 2.2, FLOOR_T + 2.0, -2.0, -APSE_R_OUT * 1.1, -0.5))
        deck = union_all([nave, apse_semi.translate([APSE_CX, 0.0, 0.0])])
    else:
        deck = nave

    if cutout_boxes:
        deck -= union_all(list(cutout_boxes))
    return deck


# ===========================================================================
# 121: Basilica Ground Floor (Nave, Apse Sanctuary, Iconostasis, Stairs & 6 Magnets)
# ===========================================================================

def build_basilica_ground():
    h = H_FLOOR1
    parts = [thin_basilica_floor(include_apse=True, is_flagstone=True, seed=1210)]

    # West Front Portal Wall (-WX): grand 44 mm round-arched Romanesque entry + flanking blind niches
    w_west = romanesque_facade(
        1211, [(-WY, h), (WY, h)],
        openings=[(0.0, 44.0, 32.0, 0.0), (-48.0, 16.0, 36.0, 18.0), (48.0, 16.0, 36.0, 18.0)],
        thickness=MASONRY, pilasters=[-30.0, 30.0],
    )
    # Sculpted Syncretic Cross tympanum plaque above main portal + entrance threshold steps
    portal_cross = union_all([
        relief(0.0, 18.0, -MASONRY * 0.5, 58.0, 13.0, 2.0),
        relief(0.0, 2.6, -MASONRY * 0.5 - 1.6, 59.5, 10.0, 1.3),
        relief(0.0, 9.0, -MASONRY * 0.5 - 1.6, 65.2, 2.4, 1.3),
        relief(0.0, 5.4, -MASONRY * 0.5 - 1.6, 68.0, 1.8, 1.3),
    ])
    step_west = stone(0.0, -MASONRY * 0.5 - 2.6, 0.0, 52.0, 6.5, 2.6, 0.4)
    # WWI bunker blast shields bolted over the two flanking lower west windows
    sh_wl = wwi_bunker_blast_shield(-48.0, -MASONRY * 0.5, 16.0, width=22.0, height=20.0)
    sh_wr = wwi_bunker_blast_shield(48.0, -MASONRY * 0.5, 16.0, width=22.0, height=20.0)
    parts.append(union_all([w_west, portal_cross, step_west, sh_wl, sh_wr]).rotate([0, 0, -90]).translate([-WX, 0, 0]))

    # South Street Wall (-WY): 3-bay Romanesque nave facade — arched portal at x=+30 (clear of Iconostasis) + sandbagged window
    w_south = romanesque_facade(
        1212, [(-WX, h), (WX, h)],
        openings=[(-44.0, 22.0, 36.0, 16.0), (30.0, 34.0, 30.0, 0.0)],
        thickness=MASONRY, pilasters=[-20.0, 56.0],
    )
    parts.append(w_south.translate([0, -WY, 0]))
    parts.append(sandbag_stack(-44.0, -WY - 6.0, 0.0, n_bot=3, layers=3,
                               bag_l=13.0, bag_w=8.0, bag_h=5.2, rot_z=0, seed=1213))
    parts.extend(debris(1214, 30.0, -WY - 5.0, 13.0, 14))

    # North Wall (+WY, rotated 180 -> local -x is world +x): open east side portal (local x=-30 -> world +30) + high stair window
    w_north = romanesque_facade(
        1215, [(-WX, h), (WX, h)],
        openings=[(-30.0, 34.0, 30.0, 0.0), (44.0, 18.0, 46.0, 34.0)],
        thickness=MASONRY, pilasters=[-56.0, 20.0],
    )
    parts.append(w_north.rotate([0, 0, 180]).translate([0, WY, 0]))

    # East Wall (+WX): pierced by wide 56 mm Sanctuary Triumphal Arch opening straight into the semi-circular Apse!
    w_east = romanesque_facade(
        1216, [(-WY, h), (WY, h)],
        openings=[(0.0, 56.0, 34.0, 0.0), (-54.0, 14.0, 38.0, 18.0), (54.0, 14.0, 38.0, 18.0)],
        thickness=MASONRY, pilasters=[-38.0, 38.0],
    )
    parts.append(w_east.rotate([0, 0, 90]).translate([WX, 0, 0]))

    # Semi-circular Byzantine Eastern Apse Sanctuary (+X) with 3 round Romanesque apse windows
    parts.append(apse_curved_wall(APSE_CX, 0.0, APSE_R_OUT, APSE_R_IN, 0.0, h,
                                  window_angles=(-46.0, 0.0, 46.0), win_w=15.0, win_spring=32.0, win_bot=18.0,
                                  cap_half_dome=False))

    # Interior Orthodox Iconostasis Screen at x = +58 (completely clear of side portals at x=+30)
    ico_wall = romanesque_facade(
        1217, [(-WY + 6.0, 50.0), (WY - 6.0, 50.0)],
        openings=[(0.0, 34.0, 24.0, 0.0), (-42.0, 18.0, 24.0, 0.0), (42.0, 18.0, 24.0, 0.0)],
        thickness=4.4, pilasters=[-24.0, 24.0],
    )
    parts.append(ico_wall.rotate([0, 0, 90]).translate([58.0, 0.0, 0.0]))
    # Carved stone Saint's Reliquary Altar inside the Apse Sanctuary
    parts.append(reliquary_altar(APSE_CX + 11.0, 0.0, FLOOR_T))

    # 6 heavy 11.4 mm Romanesque corner & mid-nave piers + 45-deg Lombard cornice bands
    for i, (cx, cy) in enumerate(MAGS_BASILICA):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=11.4, seed=1220 + i))
    parts.append(corbel_ledge_y(-WX, WX, -WY - 2.4, h, proj=3.2, n_brackets=10, outward_sign=-1))
    parts.append(corbel_ledge_y(-WX, WX, WY + 2.4, h, proj=3.2, n_brackets=10, outward_sign=1))
    parts.append(corbel_ledge_y(-WY, WY, -WX - 2.4, h, proj=3.2, n_brackets=9, outward_sign=-1).rotate([0, 0, -90]))

    # Solid interior wooden/stone staircase climbing NW wall (+WY) from x=-6 up to x=-74
    parts.append(interior_staircase(x_start=-74.0, x_end=-6.0, y_back=WY - 2.6,
                                    z0=FLOOR_T, z1=h - 3.0, width=21.0, n_steps=11))
    # Interior fortified pews / supply barricades on South side of nave
    parts.append(timber_crate(-42.0, -48.0, FLOOR_T, 22.0, 11.0, 11.5, rot_z=6.0))
    parts.append(sandbag_stack(10.0, -46.0, FLOOR_T, n_bot=3, layers=2, bag_l=13.0, bag_w=7.6, bag_h=4.8, rot_z=-8, seed=1228))

    ground = union_all(parts)
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in MAGS_BASILICA])
    return (ground - mags_top).trim_by_plane([0, 0, 1], 0.0)


# ===========================================================================
# 122: Basilica Second Floor — Triforium Gallery, Apse Half-Dome Conch & Ladder
# ===========================================================================

def build_basilica_second():
    h = H_FLOOR2
    # Open central Byzantine Triforium atrium + NW stairwell cutout (wide playable U-gallery all around!)
    stair_hole = box(54.0, 22.0, 10.0, -46.0, 60.5, -2.0, center_xy=True)
    # Central nave atrium opening so players see down to the altar & Iconostasis while keeping generous 36 mm+ wide walkways!
    atrium_hole = box(72.0, 62.0, 10.0, 4.0, -4.0, -2.0, center_xy=True)
    parts = [thin_basilica_floor(include_apse=False, is_flagstone=False, seed=1230,
                                 cutout_boxes=[stair_hole, atrium_hole])]

    # Protective carved stone & timber gallery balustrades around the central atrium & stairwell
    # Atrium south, north, west, east parapet walls (11 mm tall low cover)
    parts.append(box(74.0, 2.8, 10.5, 4.0, -36.0, FLOOR_T, center_xy=True))
    parts.append(box(74.0, 2.8, 10.5, 4.0, 28.0, FLOOR_T, center_xy=True))
    parts.append(box(2.8, 66.0, 10.5, -33.0, -4.0, FLOOR_T, center_xy=True))
    parts.append(box(2.8, 66.0, 10.5, 41.0, -4.0, FLOOR_T, center_xy=True))
    for px in (-33.0, 4.0, 41.0):
        for py in (-36.0, 28.0):
            parts.append(stone(px, py, FLOOR_T, 4.4, 4.4, 13.0, 0.4))
    # Stairwell railing
    parts.append(box(54.0, 2.4, 8.8, -46.0, 48.5, FLOOR_T, center_xy=True))
    for px in (-72.0, -46.0, -20.0):
        parts.append(stone(px, 48.5, FLOOR_T, 3.8, 3.8, 11.2, 0.35))

    # West Facade (-WX): Romanesque gallery triple-arcade windows + central circular rose/oculus recess
    w_west = romanesque_facade(
        1231, [(-WY, h), (WY, h)],
        openings=[(-36.0, 18.0, 38.0, 18.0), (0.0, 22.0, 36.0, 18.0), (36.0, 18.0, 38.0, 18.0)],
        thickness=MASONRY, pilasters=[-56.0, -20.0, 20.0, 56.0],
    )
    parts.append(w_west.rotate([0, 0, -90]).translate([-WX, 0, 0]))

    # South Wall (-WY): intact on West half (-WX..+10), shelled open on South-East (+14..+68) into a sandbagged heavy-weapon gallery!
    south_prof = [
        (-WX, h), (10.0, h), (18.0, 48.0), (26.0, 20.0),
        (42.0, 16.0), (58.0, 18.0), (66.0, 46.0), (72.0, h), (WX, h),
    ]
    w_south = romanesque_facade(
        1232, south_prof,
        openings=[(-44.0, 20.0, 38.0, 18.0)],
        thickness=MASONRY, pilasters=[-22.0],
    )
    parts.append(w_south.translate([0, -WY, 0]))
    parts.append(sandbag_stack(42.0, -WY + 1.8, 16.5, n_bot=3, layers=2, bag_l=13.5, bag_w=7.6, bag_h=5.0, seed=1233))
    parts.append(sandbag_stack(-44.0, -WY + 1.5, 17.5, n_bot=2, layers=2, bag_l=11.0, bag_w=6.8, bag_h=4.6, seed=1234))

    # North Wall (+WY): intact Romanesque gallery with 2 round windows
    w_north = romanesque_facade(
        1235, [(-WX, h), (WX, h)],
        openings=[(-42.0, 20.0, 38.0, 18.0), (42.0, 20.0, 38.0, 18.0)],
        thickness=MASONRY, pilasters=[-18.0, 18.0],
    )
    parts.append(w_north.rotate([0, 0, 180]).translate([0, WY, 0]))

    # East Wall (+WX): intact above the apse, with stepped Byzantine half-dome Apse Conch capping the sanctuary!
    w_east = romanesque_facade(
        1236, [(-WY, h), (WY, h)],
        openings=[(-50.0, 16.0, 38.0, 18.0), (50.0, 16.0, 38.0, 18.0)],
        thickness=MASONRY, pilasters=[-36.0, 36.0],
    )
    parts.append(w_east.rotate([0, 0, 90]).translate([WX, 0, 0]))
    # Byzantine Eastern Apse Conch Half-Dome sitting cleanly on top of Ground Floor Apse!
    parts.append(apse_curved_wall(APSE_CX, 0.0, APSE_R_OUT, APSE_R_IN, 0.0, 22.0,
                                  window_angles=(-44.0, 0.0, 44.0), win_w=12.0, win_spring=10.0, win_bot=4.0,
                                  cap_half_dome=True))

    # Flush interior timber wall ladder on West wall (-WX) climbing up to Tier 3 Clerestory hatch
    parts.append(wall_ladder(-WX + 2.6, -24.0, FLOOR_T, h, facing_x=1, width=16.0))

    # 6 heavy 11.4 mm corner & mid piers + 45-deg corbel cornice + supply crates
    for i, (cx, cy) in enumerate(MAGS_BASILICA):
        parts.append(corner_quoin(cx, cy, 0.0, h, w=11.4, seed=1240 + i))
    parts.append(corbel_ledge_y(-WX, 10.0, -WY - 2.4, h, proj=3.0, n_brackets=6, outward_sign=-1))
    parts.append(corbel_ledge_y(-WX, WX, WY + 2.4, h, proj=3.0, n_brackets=10, outward_sign=1))
    parts.append(corbel_ledge_y(-WY, WY, -WX - 2.4, h, proj=3.0, n_brackets=9, outward_sign=-1).rotate([0, 0, -90]))
    parts.append(timber_crate(58.0, 48.0, FLOOR_T, 16.0, 12.0, 11.5, rot_z=-10.0))

    floor2 = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in MAGS_BASILICA])
    mags_top = union_all([magnet_pocket_top(cx, cy, h) for cx, cy in MAGS_BASILICA])
    return (floor2 - mags_bot - mags_top).trim_by_plane([0, 0, 1], 0.0)


# ===========================================================================
# 123: Basilica Third Floor — Clerestory Terrace, Byzantine Cupola & Synod Dish
# ===========================================================================

def build_basilica_cupola():
    # Flat 2.4 mm roof/clerestory firing terrace with ladder hatch on West (-WX)
    # and open circular well inside the dome so minis stand on the terrace or inside the drum!
    hatch_cut = box(19.5, 20.0, 10.0, -68.5, -24.0, -2.0, center_xy=True)
    # Small central light-well under the dome (keeps a 24 mm+ circular catwalk inside the drum!)
    oculus_well = md.Manifold.cylinder(10.0, 22.0, 22.0, 24).translate([12.0, 0.0, -2.0])
    parts = [thin_basilica_floor(include_apse=False, is_flagstone=True, seed=1250,
                                 cutout_boxes=[hatch_cut, oculus_well])]

    # Fortified Romanesque battlemented parapet ring around the entire upper basilica terrace
    # (low crenellated/fortified stone parapets + breached front-right corner for commanding sightlines)
    p_south = romanesque_facade(
        1251, [(-WX, 22.0), (-20.0, 22.0), (0.0, 18.0), (24.0, 16.0), (54.0, 14.0), (WX, 18.0)],
        thickness=MASONRY, pilasters=[-42.0, 0.0, 42.0],
    )
    parts.append(p_south.translate([0, -WY, 0]))

    p_north = romanesque_facade(
        1252, [(-WX, 22.0), (0.0, 22.0), (WX, 20.0)],
        thickness=MASONRY, pilasters=[-42.0, 0.0, 42.0],
    )
    parts.append(p_north.rotate([0, 0, 180]).translate([0, WY, 0]))

    # West parapet rises into a classic Romanesque rounded-pediment gable bell-cote / parapet
    w_ped_prof = [(-WY, 22.0), (-32.0, 24.0), (-18.0, 36.0), (0.0, 42.0), (18.0, 36.0), (32.0, 24.0), (WY, 22.0)]
    p_west = romanesque_facade(1253, w_ped_prof, openings=[(0.0, 14.0, 18.0, 10.0)], thickness=MASONRY)
    parts.append(p_west.rotate([0, 0, -90]).translate([-WX, 0, 0]))

    p_east = romanesque_facade(1254, [(-WY, 20.0), (0.0, 22.0), (WY, 20.0)], thickness=MASONRY)
    parts.append(p_east.rotate([0, 0, 90]).translate([WX, 0, 0]))

    # Monumental Byzantine Octagonal Drum & Ribbed Hemispherical Cupola centered at (12, 0)
    # (artillery-breached on Front-Right quadrant + crowned with 3-barred Syncretic Orthodox Cross!)
    parts.append(byzantine_dome_on_drum(12.0, 0.0, FLOOR_T, r_drum=54.0, h_drum=32.0, breach=True))

    # Synod of Strategic Prophecy Listening Dish & Radio Mast on the West roof terrace (-52, +34)
    parts.append(synod_listening_dish(-52.0, 34.0, FLOOR_T, rot_z=-32.0))

    # Sandbagged roof sniper nests & ammo crates on the terrace corners
    parts.append(sandbag_stack(-52.0, -WY + 8.0, FLOOR_T, n_bot=3, layers=3, bag_l=13.0, bag_w=7.6, bag_h=5.0, rot_z=8, seed=1255))
    parts.append(sandbag_stack(56.0, -WY + 9.0, FLOOR_T, n_bot=2, layers=2, bag_l=12.5, bag_w=7.4, bag_h=4.8, rot_z=-24, seed=1256))
    parts.append(timber_crate(-56.0, 4.0, FLOOR_T, 14.0, 11.0, 10.0, rot_z=6.0))

    # 6 pier bases housing the underside Z=0 conical-ceiling 6x2 mm magnet pockets
    for cx, cy in MAGS_BASILICA:
        parts.append(stone(cx, cy, 0.0, 11.4, 11.4, 22.0, 0.6))

    cupola = union_all(parts)
    mags_bot = union_all([magnet_pocket_bottom(cx, cy, 0.0) for cx, cy in MAGS_BASILICA])
    return (cupola - mags_bot).trim_by_plane([0, 0, 1], 0.0)


# ---------------------------------------------------------------------------
# Build Manifest, Fit Check & Packaging
# ---------------------------------------------------------------------------

BASILICA = [
    ("121_basilica_ground_nave.stl", build_basilica_ground),
    ("122_basilica_second_gallery.stl", build_basilica_second),
    ("123_basilica_cupola_dome.stl", build_basilica_cupola),
]


def pack():
    """Package syncretic_basilica.zip, update frontline_street.zip (all 5 buildings), and refresh master ZIPs."""
    b_zip = os.path.join(OUT_DIR, "syncretic_basilica.zip")
    with zipfile.ZipFile(b_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fn, _ in BASILICA:
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
    print(f"Packaged 3 Syncretic Basilica STLs -> {b_zip} ({os.path.getsize(b_zip) / 1e6:.2f} MB)")

    # Also update frontline_street.zip to bundle all 5 magnetized lift-off buildings (15 STLs)
    street_files = [
        "91_townhouse_ground_floor.stl", "92_townhouse_second_floor.stl", "93_townhouse_attic_roof.stl",
        "112_apothecary_ground_floor.stl", "113_apothecary_second_floor.stl", "114_apothecary_attic_roof.stl",
        "115_tavern_ground_floor.stl", "116_tavern_second_floor.stl", "117_tavern_attic_roof.stl",
        "118_belltower_ground_arch.stl", "119_belltower_second_guardroom.stl", "120_belltower_belfry_spire.stl",
    ] + [fn for fn, _ in BASILICA]
    set_zip = os.path.join(OUT_DIR, "frontline_street.zip")
    with zipfile.ZipFile(set_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fn in street_files:
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
    print(f"Packaged {len(street_files)} Frontline Street & Basilica STLs (5 buildings) -> {set_zip} ({os.path.getsize(set_zip) / 1e6:.2f} MB)")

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
    print("Basilica of the Iron Word — 3-Story Syncretic Orthodox War-Basilica (STLs 121-123)")
    print("=" * 84)
    solids = []
    for fn, builder in BASILICA:
        s = builder()
        solids.append(s)
        print(export_stl(s, fn))

    s1 = solids[0]
    s2 = solids[1].translate([0, 0, H_FLOOR1])
    s3 = solids[2].translate([0, 0, H_FLOOR1 + H_FLOOR2])
    ov12 = (s1 ^ s2).volume()
    ov23 = (s2 ^ s3).volume()
    print(f"[FIT CHECK] Basilica: F1^F2 = {ov12:.4f} mm3 | F2^F3 = {ov23:.4f} mm3")
    assert ov12 < 0.01 and ov23 < 0.01, f"Stack collision in Basilica: {ov12}, {ov23}"

    pack()
    print(f"\nDone in {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()
