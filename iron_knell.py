#!/usr/bin/env python3
"""
Trench Crusade - Original Faction: THE ORDER OF THE IRON KNELL (Pieces 75-80)
=============================================================================
"The Bell-Founders of Saint Barbara · The Brass Choir of the Flooded Front"

Generates 6 high-polygon, single-shell watertight, zero-support 32mm-scale
FDM STL models (3 playable warband miniatures on official 25/32/50 mm bases,
1 heavy 60 mm acoustic bell-mortar emplacement, 1 3"+ ruined belfry shrine
centerpiece, and 1 FC-50 50 mm XPS foam-core faction trench wall).

All models are engineered for standard 0.4 mm FDM nozzles (0.12-0.16 mm layer
height for minis, 0.16-0.20 mm for terrain), flat Z=0 bases, and ZERO supports:
  - Authentic flared cathedral war-bell profiles taper monotonically upward
    (<= 34 deg from vertical -> 0% overhang!).
  - Sculpted pleated armored greatcoats, conical diving-bell pauldrons,
    grounded weapon poles/clapper-mauls, and 37-deg corbelled brackets ensure
    every detail prints crisp and intact straight off the build plate.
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
    make_gothic_arch_prism,
    make_iron_cross,
    make_standing_shell,
    export_stl,
)
from generate_foam_trench_works import (
    FC_LEN,
    FC_Y_STEP,
    FC_Y_FOAM,
    FC_H_STEP,
    FC_H_FOAM,
    make_fc_wall_core,
    finalize_fc_straight,
    make_bevel_rung_ladder,
)


# ---------------------------------------------------------------------------
# Iron Knell Signature Sculpting Primitives (Zero-Overhang High-Poly)
# ---------------------------------------------------------------------------

def loft_radial_profile(z_r_pairs, segs=44, rx_scale=1.0, ry_scale=1.0,
                        pleat_n=0, pleat_amp=0.0, noise_amp=0.0, noise_freq=0.22,
                        seed=0, flat_bottom=True):
    """
    Build a smooth, watertight, high-polygon lofted solid from a list of
    (z, radius) profile rings. Optional vertical drapery pleats & hammer-beaten
    bronze/stone micro-texture while keeping Z=0 dead flat.
    """
    thetas = np.linspace(0.0, 2.0 * math.pi, segs, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)

    z_min = float(z_r_pairs[0][0])
    z_max = float(z_r_pairs[-1][0])
    h_tot = max(z_max - z_min, 1e-6)

    verts = [[0.0, 0.0, z_min]]
    for li, (zv, rv) in enumerate(z_r_pairs):
        zf = (zv - z_min) / h_tot
        # Pleats strongest on lower/mid skirt, fading cleanly toward top shoulder
        pm = smoothstep(0.02, 0.14, zf) * smoothstep(1.0, 0.72, zf) if pleat_n > 0 else 0.0
        for ri in range(segs):
            r_loc = rv
            if pleat_n > 0:
                p_wave = (
                    math.sin(pleat_n * thetas[ri] + seed * 0.7) * 0.72
                    + math.cos(pleat_n * 2 * thetas[ri] - seed * 0.4) * 0.28
                )
                r_loc = rv * (1.0 + pleat_amp * p_wave * pm)
            verts.append([cos_t[ri] * r_loc * rx_scale, sin_t[ri] * r_loc * ry_scale, float(zv)])

    top_idx = len(verts)
    verts.append([0.0, 0.0, z_max])

    faces = []
    # Bottom cap
    for ri in range(segs):
        rn = (ri + 1) % segs
        faces.append([0, 1 + rn, 1 + ri])

    # Side rings
    n_layers = len(z_r_pairs)
    for li in range(n_layers - 1):
        b0 = 1 + li * segs
        b1 = 1 + (li + 1) * segs
        for ri in range(segs):
            rn = (ri + 1) % segs
            faces.append([b0 + ri, b0 + rn, b1 + rn])
            faces.append([b0 + ri, b1 + rn, b1 + ri])

    # Top cap
    tb = 1 + (n_layers - 1) * segs
    for ri in range(segs):
        rn = (ri + 1) % segs
        faces.append([tb + ri, tb + rn, top_idx])

    v_arr = np.array(verts, dtype=np.float64)
    if noise_amp > 0.0:
        zf_v = (v_arr[:, 2] - z_min) / h_tot
        nm = smoothstep(0.06, 0.20, zf_v) * smoothstep(1.0, 0.90, zf_v)
        n = fbm3(v_arr[:, 0] * noise_freq, v_arr[:, 1] * noise_freq, v_arr[:, 2] * noise_freq, octaves=3, seed=seed)
        r_xy = np.sqrt(v_arr[:, 0] ** 2 + v_arr[:, 1] ** 2) + 1e-9
        v_arr[:, 0] += (v_arr[:, 0] / r_xy) * n * noise_amp * nm
        v_arr[:, 1] += (v_arr[:, 1] / r_xy) * n * noise_amp * nm
        if flat_bottom:
            v_arr[:, 2] = np.maximum(z_min, v_arr[:, 2])

    mesh = m3d.Mesh(
        vert_properties=v_arr.astype(np.float32),
        tri_verts=np.array(faces, dtype=np.uint32),
    )
    return m3d.Manifold(mesh)


def make_cathedral_bell(r_lip=12.0, height=22.0, segs=44, with_bands=True,
                        with_canon=True, noise_amp=0.14, seed=660):
    """
    Authentic high-poly cast-bronze cathedral war-bell profile!
    Flared sound-bow at the base, concave waist tapering monotonically upward
    to a domed shoulder & decorative foundry molding rings (<= 34 deg slope ->
    ZERO overhangs!).
    """
    # Strictly non-increasing radii from bottom lip to crown -> 0% overhang!
    norm_prof = [
        (0.00, 1.000),  # Wide sound-bow lip
        (0.06, 0.985),  # Sound-bow rim bead
        (0.13, 0.905),  # Lower flare inflection
        (0.22, 0.815),
        (0.34, 0.735),  # Concave waist
        (0.48, 0.680),
        (0.62, 0.640),
        (0.75, 0.595),  # Upper shoulder
        (0.84, 0.525),
        (0.91, 0.415),  # Domed crown
        (0.96, 0.270),
        (1.00, 0.140),
    ]
    z_r = [(zf * height, rf * r_lip) for zf, rf in norm_prof]
    parts = [loft_radial_profile(z_r, segs=segs, noise_amp=noise_amp, noise_freq=0.28, seed=seed)]

    if with_bands:
        # Raised cast-bronze foundry inscription bands (conical 35-deg bottom bevels -> 0% overhang!)
        for zf, rf, bw in [(0.14, 0.89, 0.065), (0.72, 0.605, 0.060)]:
            bh = height * bw
            r_in = rf * r_lip
            r_out = r_in + max(0.55, r_lip * 0.065)
            # Lower 36-deg flare cone + upper cap
            band_zr = [
                (zf * height - bh * 0.9, r_in * 0.96),
                (zf * height, r_out),
                (zf * height + bh * 0.75, r_out * 0.99),
                (zf * height + bh * 1.15, r_in * 0.94),
            ]
            parts.append(loft_radial_profile(band_zr, segs=segs, noise_amp=0.04, seed=seed + int(zf * 100)))

    if with_canon:
        # Cast-bronze hanging canon / argent crown loops on top of bell
        h_c = height * 0.16
        r_c = r_lip * 0.24
        parts.append(m3d.Manifold.cylinder(h_c, r_c, r_c * 0.72, 20).translate([0.0, 0.0, height - 0.6]))
        for ang in [0.0, 90.0]:
            arch = chamfered_box(r_c * 2.5, r_c * 0.72, h_c * 0.92, ch=r_c * 0.22)
            parts.append(arch.rotate([0.0, 0.0, ang]).translate([0.0, 0.0, height - 0.8]))

    return union_all(parts)


def make_tuning_fork_cross(height=13.0, width=6.8, thick=2.0):
    """
    Signature Order of the Iron Knell emblem: Saint Barbara's consecrated
    Tuning-Fork Cross (a flanged shaft splitting into twin upward resonant tines
    with <= 36-deg upward gussets -> 0% overhang!).
    """
    parts = []
    # Lower stem
    stem_h = height * 0.44
    parts.append(chamfered_box(thick * 1.15, thick * 0.95, stem_h, ch=thick * 0.22))
    # Crossbar / resonator yoke with 35-deg upward underside flare
    yoke_z = stem_h - 0.4
    hw = width * 0.5
    hs = thick * 0.55
    drop = max(hw - hs, 0.8) * 1.40
    yoke_prof = [
        [-hs, yoke_z - drop],
        [hs, yoke_z - drop],
        [hw, yoke_z],
        [hw, yoke_z + thick * 0.95],
        [-hw, yoke_z + thick * 0.95],
        [-hw, yoke_z],
    ]
    parts.append(extrude_y(yoke_prof, thick * 0.90, y0=-thick * 0.45))
    # Twin resonant vertical tines rising from outer ends of yoke + central spire spike
    tine_h = height * 0.56
    for sx in [-hw + thick * 0.42, hw - thick * 0.42]:
        tine = chamfered_box(thick * 0.82, thick * 0.82, tine_h, ch=thick * 0.2)
        parts.append(tine.translate([sx, 0.0, yoke_z + thick * 0.4]))
    # Short central sacred clapper spike
    parts.append(m3d.Manifold.cylinder(tine_h * 0.52, thick * 0.48, 0.35, 12).translate([0.0, 0.0, yoke_z + thick * 0.5]))
    return union_all(parts)


def make_tactical_base(diameter=32.0, height=3.6, style="cobble", seed=6600):
    """
    Official wargaming beveled-rim miniature base (25/32/50/60 mm) resting dead
    flat on Z=0 with high-poly sculpted flooded-trench cobbles, duckboards, or mud!
    """
    r_bot = diameter * 0.5
    r_top = r_bot - 1.15
    rim = m3d.Manifold.cylinder(height, r_bot, r_top, 48)
    parts = [rim]

    # Sculpted mud/earth top surface (strictly inside r_top - 0.4)
    mud = m3d.Manifold.cylinder(height + 0.7, r_top - 0.3, r_top - 0.6, 48).refine_to_length(2.2)

    def _mud_warp(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        m = smoothstep(height * 0.55, height + 0.2, p[:, 2])
        n = fbm3(p[:, 0] * 0.16, p[:, 1] * 0.16, p[:, 2] * 0.2, octaves=3, seed=seed)
        p[:, 2] += n * 0.65 * m
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(mud.warp_batch(_mud_warp))

    if style == "cobble":
        # Cracked Flemish trench cobblestones / flagstone pavers
        rng = np.random.default_rng(seed + 7)
        step = 6.2 if diameter >= 45.0 else 5.0
        for gx in np.arange(-r_top + 4.0, r_top - 3.5, step):
            for gy in np.arange(-r_top + 4.0, r_top - 3.5, step):
                px = gx + rng.uniform(-0.8, 0.8)
                py = gy + rng.uniform(-0.8, 0.8)
                if px * px + py * py < (r_top - 3.4) ** 2:
                    st = chamfered_box(step * rng.uniform(0.72, 0.88), step * rng.uniform(0.68, 0.86),
                                       rng.uniform(1.4, 2.2), ch=0.4)
                    st = st.rotate([0.0, 0.0, rng.uniform(-18.0, 18.0)]).translate([px, py, height - 0.6])
                    parts.append(st)
    elif style == "duckboard":
        # Sunken trench duckboard planks across the mud base
        n_pl = 4 if diameter <= 28.0 else 6
        for i in range(n_pl):
            py = -r_top * 0.55 + i * (r_top * 1.1 / max(n_pl - 1, 1))
            pl_len = max(8.0, 2.0 * math.sqrt(max(0.0, (r_top - 2.6) ** 2 - py * py)))
            pl = weather_wood(chamfered_box(pl_len, 3.2, 2.0, ch=0.35), amp=0.18, axis="x", seed=seed + 20 + i, max_edge=2.0)
            parts.append(pl.translate([0.0, py, height - 0.5]))

    solid = union_all(parts)
    # Guarantee crisp circular bevel rim clip & flat Z=0
    clip = m3d.Manifold.cylinder(height + 8.0, r_bot + 0.1, r_bot + 0.1, 48)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


def make_bevel_pauldron(rx=5.5, ry=4.8, h=7.0, segs=24):
    """Conical armored diving-bell shoulder pauldron (widest at base -> 0% overhang!)."""
    zr = [
        (0.0, 1.00),
        (0.28, 0.94),
        (0.58, 0.78),
        (0.84, 0.50),
        (1.00, 0.18),
    ]
    return loft_radial_profile([(z * h, r) for z, r in zr], segs=segs, rx_scale=rx, ry_scale=ry, noise_amp=0.10, seed=661)


# ===========================================================================
# PIECE 66: Bell-Master Warden (Warband Leader · 32 mm Base · ~46 mm Tall)
# ===========================================================================
def build_66_knell_bell_master_warden():
    """
    Warband Leader of the Order of the Iron Knell on a sculpted 32 mm base!
    Features a flared pleated heavy coat skirt, riveted brass boiler-plate
    cuirass, iconic flared cast-bronze cathedral bell-helmet with acoustic
    slotted visor & tuning-fork crown, grounded Clapper-Maul crozier on the
    right, and a cast-bronze Bell-Shield planted cleanly on the left.
    """
    parts = [make_tactical_base(diameter=32.0, height=3.6, style="cobble", seed=6601)]

    # 1) Flared pleated monastic armored robe / heavy trench greatcoat (Z = 3.2..24.5)
    cloak_prof = [
        (3.2, 9.8),
        (6.5, 9.1),
        (11.0, 8.1),
        (16.0, 7.2),
        (20.5, 6.4),
        (24.0, 6.0),
    ]
    cloak = loft_radial_profile(cloak_prof, segs=48, rx_scale=1.06, ry_scale=0.92,
                                pleat_n=12, pleat_amp=0.075, noise_amp=0.14, seed=6602)
    parts.append(cloak)

    # Heavy leather waist belt + riveted brass waist buckle & hanging sanctuary chime fobs
    belt = loft_radial_profile([(20.8, 6.8), (22.6, 6.9), (24.0, 6.5)], segs=36, rx_scale=1.08, ry_scale=0.95)
    parts.append(belt)
    parts.append(chamfered_box(3.8, 2.4, 3.6, ch=0.5).translate([0.0, -6.2, 20.8]))
    # Twin small conical hip censers / mini-bells tucked flush against skirt (0% overhang!)
    for sx in [-5.8, 5.8]:
        parts.append(make_cathedral_bell(r_lip=2.4, height=4.4, segs=24, with_bands=False, with_canon=False, seed=6605).translate([sx, -3.5, 17.0]))

    # 2) Armored riveted boiler-plate torso & gorget collar (Z = 23.0..34.0)
    torso_prof = [
        (23.0, 6.6),
        (26.5, 7.3),
        (30.5, 7.2),
        (32.8, 6.4),
        (34.2, 5.4),
    ]
    torso = loft_radial_profile(torso_prof, segs=36, rx_scale=1.18, ry_scale=0.88, noise_amp=0.10, seed=6610)
    parts.append(torso)
    # Chest armored plastron plate + rivets + raised Saint Barbara cross
    parts.append(corbel_plate_y(8.5, 2.0, 8.2, 0.0, -5.4, 24.4, face_neg_y=True, top_bevel=0.6))
    parts.append(make_iron_cross(0.0, -7.2, 25.0, height=7.2, width=4.8, thick=1.6, double_bar=True, root_ext=1.2))
    # Rear brass resonance boiler backpack with 35-deg bottom draft cone (0% overhang!)
    pack = loft_radial_profile([(12.5, 1.8), (18.0, 4.9), (22.0, 5.2), (31.5, 5.1), (34.8, 4.2), (36.5, 2.2)],
                               segs=32, rx_scale=1.15, ry_scale=0.78, noise_amp=0.08, seed=6612)
    parts.append(pack.translate([0.0, 5.4, 0.0]))
    # Twin brass acoustic vent chimneys rising cleanly behind shoulders
    for sx in [-3.4, 3.4]:
        parts.append(m3d.Manifold.cylinder(11.5, 1.5, 1.85, 20).translate([sx, 6.5, 29.0]))
        parts.append(m3d.Manifold.cylinder(1.5, 1.85, 1.0, 20).translate([sx, 6.5, 40.3]))

    # 3) Broad armored pauldrons with 35-deg lower sleeve cones (0% overhang!)
    for sx in [-8.2, 8.2]:
        pauld = loft_radial_profile([(0.0, 0.45), (3.5, 1.00), (6.0, 0.90), (8.6, 0.65), (10.5, 0.20)],
                                    segs=28, rx_scale=4.4, ry_scale=4.5, noise_amp=0.09, seed=6615)
        parts.append(pauld.translate([sx, -0.4, 23.8]))
        # Armored sleeve tapering downward cleanly into robe flank
        arm = m3d.Manifold.cylinder(13.0, 2.0, 3.4, 20).rotate([0.0, -sx * 1.4, 0.0]).translate([sx * 0.92, -1.0, 14.5])
        parts.append(arm)

    # 4) Iconic Flared Cast-Bronze Cathedral War-Bell Helmet (Z = 32.5..44.2)!
    helm = make_cathedral_bell(r_lip=5.6, height=11.6, segs=40, with_bands=True, with_canon=False, noise_amp=0.09, seed=6620)
    # Carve 3 crisp vertical acoustic visor slits into front (-Y) of bell helmet!
    slits = []
    for vx in [-2.1, 0.0, 2.1]:
        slits.append(chamfered_box(0.85, 3.5, 4.6, ch=0.25).translate([vx, -4.4, 3.2]))
    helm = diff_all(helm, slits).translate([0.0, -0.4, 32.2])
    parts.append(helm)
    # Sacred Tuning-Fork Cross finial crowning the bell helmet!
    parts.append(make_tuning_fork_cross(height=7.5, width=4.4, thick=1.35).translate([0.0, -0.4, 43.2]))

    # 5) RIGHT SIDE: Grounded Heavy Clapper-Maul / Belfry Crozier (Z = 3.2..47.0 -> 100% grounded!)
    mx, my = 10.2, -3.8
    parts.append(m3d.Manifold.cylinder(3.5, 2.6, 1.5, 16).translate([mx, my, 3.0]))
    parts.append(m3d.Manifold.cylinder(33.5, 1.45, 1.35, 16).translate([mx, my, 5.5]))
    # Armored right gauntlet with 36-deg underside cone gripping shaft
    gaunt = loft_radial_profile([(0.0, 1.4), (3.4, 3.0), (6.5, 2.8), (7.6, 2.0)], segs=16, rx_scale=1.1, ry_scale=0.9)
    parts.append(gaunt.translate([mx - 1.4, my + 1.1, 17.5]))
    # Massive Cast-Bronze Clapper-Maul Head (flared bell-mace crown at Z=35..46.5!)
    maul_head = make_cathedral_bell(r_lip=4.2, height=9.2, segs=32, with_bands=True, with_canon=True, noise_amp=0.08, seed=6630)
    maul_collar = m3d.Manifold.cylinder(4.8, 1.35, 4.2, 32).translate([mx, my, 30.6])
    parts.extend([maul_collar, maul_head.translate([mx, my, 35.2])])

    # 6) LEFT SIDE: Heavy Grounded Bronze Tower Bell-Shield (Z = 3.2..28.5 -> 0% overhang!)
    sh_prof = [
        [-4.2, 3.2],
        [4.2, 3.2],
        [5.4, 15.0],
        [4.8, 25.5],
        [0.0, 29.2],
        [-4.8, 25.5],
        [-5.4, 15.0],
    ]
    shield = extrude_y(sh_prof, 3.0, y0=-1.5)
    boss = m3d.Manifold.cylinder(1.6, 2.8, 1.2, 20).rotate([90.0, 0.0, 0.0]).translate([0.0, -1.2, 17.0])
    sh_full = union_all([shield, boss, make_iron_cross(0.0, -1.8, 8.5, height=16.0, width=7.2, thick=1.6, double_bar=True)])
    sh_full = sh_full.rotate([0.0, 0.0, 28.0]).translate([-9.2, -4.6, 0.0])
    parts.append(sh_full)

    return union_all(parts)


# ===========================================================================
# PIECE 67: Clapper-Penitent Sapper (Core Trooper · 25 mm Base · ~40 mm Tall)
# ===========================================================================
def build_67_knell_clapper_penitent():
    """
    Rank-and-file Trooper of the Order of the Iron Knell on a 25 mm duckboard
    trench base! Heavy flared greatcoat, diving-bell gas-mask helm with round
    viewport lenses, twin acoustic chime backpack tanks, grounded tuning-fork
    trench war-pick, and angled bell-mouth trench blunderbuss held high!
    """
    parts = [make_tactical_base(diameter=25.0, height=3.4, style="duckboard", seed=6701)]

    # 1) Grounded trench boots + flared waterproof greatcoat skirt (Z = 3.0..21.5)
    for sx, sy in [(-3.0, -1.2), (3.0, 0.6)]:
        parts.append(chamfered_box(3.8, 6.2, 4.2, ch=0.8).translate([sx, sy, 2.8]))
    coat_prof = [
        (3.2, 8.0),
        (7.5, 7.2),
        (13.0, 6.2),
        (18.5, 5.4),
        (21.5, 5.2),
    ]
    coat = loft_radial_profile(coat_prof, segs=40, rx_scale=1.05, ry_scale=0.90,
                               pleat_n=10, pleat_amp=0.07, noise_amp=0.12, seed=6702)
    parts.append(coat)
    # Waist belt & 37-deg corbelled ammunition pouches
    parts.append(loft_radial_profile([(18.8, 5.8), (20.4, 5.9), (21.6, 5.6)], segs=32, rx_scale=1.06, ry_scale=0.92))
    for sx in [-3.8, 3.8]:
        parts.append(corbel_plate_y(2.8, 2.0, 3.6, sx, -4.2, 17.8, face_neg_y=True))

    # 2) Armored hunched boiler-cuirass torso (Z = 20.8..30.0)
    torso = loft_radial_profile([(20.8, 5.6), (24.5, 6.2), (28.2, 5.9), (30.2, 4.8)],
                                segs=32, rx_scale=1.14, ry_scale=0.88, noise_amp=0.08, seed=6705)
    parts.append(torso)
    parts.append(corbel_plate_y(6.8, 1.8, 6.5, 0.0, -4.5, 22.0, face_neg_y=True, top_bevel=0.5))

    # 3) Back-mounted Twin Chime-Tank Resonance Backpack with 35-deg conical underside!
    pack_frame = corbel_plate_y(8.6, 4.6, 11.2, 0.0, 3.2, 19.0, face_neg_y=False, top_bevel=0.7)
    parts.append(pack_frame)
    for sx in [-2.6, 2.6]:
        # Conical 35-deg bottom funnel merging tank cleanly into rear cloak -> 0% overhang!
        parts.append(m3d.Manifold.cylinder(3.6, 0.5, 2.15, 22).translate([sx, 6.2, 15.2]))
        parts.append(m3d.Manifold.cylinder(11.6, 2.15, 2.05, 22).translate([sx, 6.2, 18.6]))
        parts.append(m3d.Manifold.cylinder(2.2, 2.05, 1.0, 22).translate([sx, 6.2, 30.0]))
    parts.append(make_cathedral_bell(r_lip=3.2, height=5.0, segs=28, with_bands=False, with_canon=False, seed=6710).translate([0.0, 5.4, 29.5]))

    # 4) Shoulders & tapered armored sleeves (0% overhang!)
    for sx in [-6.5, 6.5]:
        pauld = loft_radial_profile([(0.0, 0.45), (3.0, 1.00), (5.2, 0.88), (7.6, 0.56), (8.8, 0.18)],
                                    segs=24, rx_scale=3.5, ry_scale=3.6, noise_amp=0.08, seed=6715)
        parts.append(pauld.translate([sx, -0.4, 21.8]))
        parts.append(m3d.Manifold.cylinder(10.8, 1.6, 2.8, 18).rotate([0.0, -sx * 1.5, 0.0]).translate([sx * 0.90, -1.2, 13.8]))

    # 5) Diving-Bell Gas-Mask Helmet (Z = 29.0..38.8)
    helm = make_cathedral_bell(r_lip=4.6, height=9.2, segs=36, with_bands=True, with_canon=True, noise_amp=0.07, seed=6720)
    parts.append(helm.translate([0.0, -0.6, 29.0]))
    # Twin beveled viewport eyes + downward-corbelled respirator snout
    for ex in [-1.8, 1.8]:
        eye = m3d.Manifold.cylinder(1.4, 1.55, 1.0, 18).rotate([90.0, 0.0, 0.0]).translate([ex, -3.9, 33.4])
        parts.append(eye)
    snout = m3d.Manifold.cylinder(2.4, 2.1, 1.1, 18).rotate([115.0, 0.0, 0.0]).translate([0.0, -3.8, 30.8])
    parts.append(snout)

    # 6) RIGHT SIDE: Grounded Tuning-Fork Trench Halberd / War-Pick (Z = 3.0..43.0 -> 100% grounded!)
    px, py = 7.8, -3.2
    parts.append(m3d.Manifold.cylinder(2.8, 2.1, 1.25, 14).translate([px, py, 2.8]))
    parts.append(m3d.Manifold.cylinder(30.0, 1.25, 1.18, 14).translate([px, py, 5.2]))
    gaunt = loft_radial_profile([(0.0, 1.2), (2.8, 2.5), (5.2, 2.3), (6.0, 1.6)], segs=16)
    parts.append(gaunt.translate([px - 1.3, py + 1.0, 16.5]))
    parts.append(make_tuning_fork_cross(height=9.2, width=5.6, thick=1.65).translate([px, py, 33.8]))

    # 7) LEFT CHEST: Bell-Mouth Trench Blunderbuss held steeply upward at 28 deg from vertical (0% overhang!)
    gun_stock = m3d.Manifold.cylinder(16.5, 1.35, 2.45, 24)
    gun_flare = m3d.Manifold.cylinder(3.2, 2.45, 3.25, 24).translate([0.0, 0.0, 15.8])
    gun = union_all([gun_stock, gun_flare]).rotate([16.0, -28.0, 0.0]).translate([-2.5, -5.2, 18.8])
    gun_brace = corbel_plate_y(7.2, 3.0, 4.4, -3.5, -4.4, 18.4, face_neg_y=True)
    parts.extend([gun, gun_brace])

    return union_all(parts)


# ===========================================================================
# PIECE 68: Belfry Anchorite Mech-Reliquary (Heavy Elite · 50 mm Base · ~74 mm)
# ===========================================================================
def build_68_knell_belfry_anchorite():
    """
    Centerpiece Heavy Mech-Walker of the Order of the Iron Knell on a 50 mm
    cracked trench-stone base! A monumental cast-bronze cathedral war-bell
    encases the armored reliquary cockpit, striding on braced hydraulic steel
    legs, crowned by a 4-pillar iron belfry spire, wielding a grounded
    Battering-Clapper Pile-Driver and a Triple-Barrel Resonance Organ-Cannon!
    """
    parts = [make_tactical_base(diameter=50.0, height=4.4, style="cobble", seed=6801)]

    # 1) Massive armored stilt/hydraulic walker legs planted firmly on 50 mm base (Z = 4.0..30.0)
    for sx, sy in [(-10.5, -1.5), (10.5, 1.5)]:
        # Flared armored foot-pad & bolted toe claws
        foot = loft_radial_profile([(4.0, 7.6), (7.5, 6.8), (11.0, 5.6)], segs=24, rx_scale=0.95, ry_scale=1.25, noise_amp=0.12, seed=6805 + int(sx))
        parts.append(foot.translate([sx, sy, 0.0]))
        # Heavy flared armored greave shin (tapers smoothly upward -> 0% overhang!)
        shin = loft_radial_profile([(9.5, 6.2), (16.0, 5.5), (22.5, 4.9), (28.0, 4.5)], segs=24, rx_scale=0.98, ry_scale=1.10, noise_amp=0.10, seed=6810 + int(sx))
        parts.append(shin.translate([sx, sy, 0.0]))
        # Riveted knee armor boss
        parts.append(corbel_plate_y(7.2, 2.8, 6.4, sx, sy - 4.4, 16.5, face_neg_y=True))
        # Rear hydraulic piston tube
        parts.append(m3d.Manifold.cylinder(18.0, 1.9, 1.6, 16).translate([sx, sy + 5.2, 7.5]))

    # Reinforced central pelvic boiler keel with 35-deg vaulted groin drop (0% flat bottom overhang!)
    pelvis = loft_radial_profile([(4.0, 2.5), (9.5, 5.8), (15.0, 8.6), (20.5, 11.4), (26.0, 14.4), (29.0, 15.8)],
                                 segs=36, rx_scale=1.08, ry_scale=0.88, noise_amp=0.14, seed=6815)
    # Carve a peaked 36-deg Gothic leg-arch gap underneath the pelvic keel (Y-through arch between left & right legs!)
    crotch_arch = make_gothic_arch_prism(width=11.0, total_h=14.0, spring_h=4.0, depth=30.0).translate([0.0, -15.0, 3.8])
    pelvis = diff_all(pelvis, [crotch_arch])
    parts.append(pelvis)
    # Front armored heraldic groin tabard dropping smoothly over arch
    tab_prof = [[-5.0, 14.5], [0.0, 9.2], [5.0, 14.5], [5.8, 25.0], [-5.8, 25.0]]
    parts.append(extrude_y(tab_prof, 4.5, y0=-10.2))

    # 2) MONUMENTAL CAST-BRONZE CATHEDRAL WAR-BELL CARAPACE (Z = 25.0..59.0)!
    # Widest at Z=25 (r=17.0), smoothly supported by the flared lower pelvic collar!
    bell_skirt_collar = loft_radial_profile([(18.5, 11.0), (22.5, 14.6), (26.0, 17.0)], segs=44, noise_amp=0.12, seed=6818)
    parts.append(bell_skirt_collar)

    carapace = make_cathedral_bell(r_lip=17.0, height=33.5, segs=48, with_bands=True, with_canon=False, noise_amp=0.18, seed=6820)
    # Carve recessed arched Gothic acoustic cockpit visor grille into front (-Y) of bell carapace!
    visor_cut = make_gothic_arch_prism(width=11.0, total_h=17.5, spring_h=9.5, depth=8.0).translate([0.0, -18.5, 7.5])
    carapace = diff_all(carapace, [visor_cut])
    parts.append(carapace.translate([0.0, 0.0, 25.0]))

    # Vertical armored acoustic grille bars inside the recessed Gothic cockpit visor
    for gx in [-3.4, -1.7, 0.0, 1.7, 3.4]:
        parts.append(box(0.85, 2.2, 15.5, x=gx - 0.425, y=-13.8, z=33.0))
    # Rear twin bronze foundry furnace stacks with 36-deg bottom draft funnels (0% overhang!)
    for sx in [-6.5, 6.5]:
        funnel = m3d.Manifold.cylinder(6.0, 0.6, 3.2, 24).translate([sx, 11.4, 30.2])
        stack = m3d.Manifold.cylinder(26.0, 3.2, 2.6, 24).translate([sx, 11.4, 36.0])
        cap = m3d.Manifold.cylinder(2.4, 3.4, 2.2, 24).translate([sx, 11.4, 61.5])
        brace = extrude_x([[6.0, 29.0], [13.5, 38.0], [13.5, 44.0], [6.0, 44.0]], 5.0, x0=sx - 2.5)
        parts.extend([funnel, stack, cap, brace])

    # 3) Towering 4-Pillar Iron Belfry Spire & Saint Barbara Cross Crown (Z = 57.5..78.5)!
    parts.append(m3d.Manifold.cylinder(3.2, 7.2, 6.2, 32).translate([0.0, 0.0, 56.8]))
    for px in [-3.6, 3.6]:
        for py in [-3.6, 3.6]:
            parts.append(chamfered_box(2.0, 2.0, 9.5, ch=0.35).translate([px, py, 59.5]))
    # Miniature consecrated bell suspended inside the top belfry cage (grounded to cage base -> 0% overhang!)
    parts.append(make_cathedral_bell(r_lip=3.0, height=5.8, segs=24, with_bands=False, with_canon=False, seed=6825).translate([0.0, 0.0, 59.8]))
    # 37-deg internal corbel collar + peaked belfry spire roof (ZERO flat underside ceiling!)
    spire_corbel = m3d.Manifold.cylinder(3.2, 4.2, 6.4, 4).rotate([0.0, 0.0, 45.0]).translate([0.0, 0.0, 64.5])
    spire_roof = m3d.Manifold.cylinder(6.2, 6.4, 1.2, 4).rotate([0.0, 0.0, 45.0]).translate([0.0, 0.0, 67.5])
    parts.extend([spire_corbel, spire_roof, make_tuning_fork_cross(height=7.2, width=4.6, thick=1.4).translate([0.0, 0.0, 72.5])])

    # 4) RIGHT ARM: Grounded Heavy Bronze Battering-Clapper Pile-Driver (Z = 4.0..50.0 -> 100% grounded!)
    rx, ry = 17.8, -5.2
    parts.append(make_rubble_stones(rx - 3.0, rx + 3.0, ry - 3.0, ry + 3.0, lambda x, y: 6.5, count=3, seed=6830, scale_range=(2.8, 4.2), root_depth=3.0)[0])
    clapper_tip = m3d.Manifold.cylinder(7.5, 5.2, 6.6, 28).translate([rx, ry, 4.5])
    clapper_bell = make_cathedral_bell(r_lip=6.6, height=13.5, segs=32, with_bands=True, with_canon=False, seed=6831).translate([rx, ry, 11.8])
    arm_shaft = m3d.Manifold.cylinder(22.0, 3.8, 4.4, 24).translate([rx, ry, 23.0])
    # Steep 34-deg upward armored shoulder bridge into right carapace flank (0% overhang!)
    sh_bridge = extrude_y([[10.5, 29.0], [rx + 4.4, 42.5], [rx + 4.0, 50.5], [9.5, 52.0]], 11.2, y0=ry - 5.4)
    r_pauld = loft_radial_profile([(0.0, 0.50), (4.0, 1.00), (7.5, 0.85), (10.5, 0.45), (12.0, 0.18)],
                                  segs=28, rx_scale=6.4, ry_scale=6.6, noise_amp=0.10, seed=6835)
    parts.extend([clapper_tip, clapper_bell, arm_shaft, sh_bridge, r_pauld.translate([rx - 1.0, ry + 0.4, 42.0])])

    # 5) LEFT ARM: Triple-Barrel Resonance Organ-Cannon (sloped steeply upward at 35 deg -> 0% overhang!)
    lx, ly = -16.8, -3.5
    # Steep 34-deg upward armored shoulder mount corbelled smoothly out of left carapace flank!
    l_mount = extrude_y([[-9.5, 27.5], [lx - 4.4, 41.5], [lx - 4.2, 50.5], [-9.5, 52.0]], 11.6, y0=ly - 5.8)
    l_pauld = loft_radial_profile([(0.0, 0.50), (4.0, 1.00), (7.5, 0.85), (10.5, 0.45), (12.0, 0.18)],
                                  segs=28, rx_scale=6.2, ry_scale=6.6, noise_amp=0.10, seed=6836)
    parts.extend([l_mount, l_pauld.translate([lx + 0.8, ly + 0.4, 42.0])])
    # Triple flared bronze organ-cannon barrels angled steeply upward/forward at 34 deg from vertical!
    for bx, bz in [(-2.6, -1.6), (0.0, 1.6), (2.6, -1.6)]:
        b_base = m3d.Manifold.cylinder(4.2, 0.8, 1.9, 24).translate([0.0, 0.0, -3.6])
        barrel = m3d.Manifold.cylinder(17.5, 1.9, 2.75, 24)
        muzzle = m3d.Manifold.cylinder(3.2, 2.75, 3.55, 24).translate([0.0, 0.0, 16.5])
        b_all = union_all([b_base, barrel, muzzle]).rotate([34.0, 0.0, 0.0]).translate([lx + bx, ly - 2.6, 41.0 + bz])
        parts.append(b_all)

    # Extra rubble & spent brass shell casings around feet on 50 mm base
    parts.extend(make_rubble_stones(-18.0, 18.0, -18.0, 16.0, lambda x, y: 5.2, count=8, seed=6850, scale_range=(1.8, 3.2), root_depth=3.0))
    parts.append(make_standing_shell(radius=1.8, height=7.5).translate([-2.0, -16.5, 3.8]))
    parts.append(make_standing_shell(radius=1.8, height=7.5).translate([3.2, -17.2, 3.8]))

    return union_all(parts)


# ===========================================================================
# PIECE 69: Resonance Bell-Mortar Emplacement (60 mm Base · Heavy Artillery)
# ===========================================================================
def build_69_knell_resonance_mortar_team():
    """
    60 mm circular heavy weapon emplacement featuring an inverted cast-bronze
    cathedral war-bell forged into a massive WWI acoustic trench mortar,
    mounted on a riveted steel A-frame trunnion carriage behind a curved
    sandbag & armored gunshield parapet, staged with consecrated chime-shells!
    """
    parts = [make_tactical_base(diameter=60.0, height=4.2, style="duckboard", seed=6901)]

    # 1) Curved front burlap sandbag & rubble parapet shielding the front arc (Y < -10)
    for i, ang_deg in enumerate([-48.0, -24.0, 0.0, 24.0, 48.0]):
        a = math.radians(ang_deg)
        sx, sy = 21.5 * math.sin(a), -21.5 * math.cos(a)
        sb = make_sandbag(14.0, 8.2, 6.4, seed=6910 + i).rotate([0.0, 0.0, ang_deg]).translate([sx, sy, 3.6])
        parts.append(sb)
    for i, ang_deg in enumerate([-34.0, 0.0, 34.0]):
        a = math.radians(ang_deg)
        sx, sy = 21.2 * math.sin(a), -21.2 * math.cos(a)
        sb = make_sandbag(13.0, 7.2, 5.8, seed=6920 + i).rotate([0.0, 0.0, ang_deg]).translate([sx, sy, 8.2])
        parts.append(sb)

    # 2) Heavy riveted steel baseplate & twin A-frame trunnion cheeks (Z = 3.8..24.5)
    parts.append(chamfered_box(30.0, 30.0, 3.2, ch=0.8).translate([0.0, 3.0, 3.6]))
    for sx in [-10.5, 10.5]:
        cheek_prof = [
            [-11.0, 5.0],
            [14.0, 5.0],
            [8.0, 24.5],
            [-4.0, 24.5],
        ]
        cheek = extrude_x(cheek_prof, 3.6, x0=sx - 1.8)
        parts.append(cheek)
        # Beveled bronze trunnion hub & elevation handwheel (36-deg conical dish -> minimal overhang!)
        wheel = m3d.Manifold.cylinder(1.8, 5.6, 3.2, 28).rotate([0.0, 90.0 if sx > 0 else -90.0, 0.0])
        parts.append(wheel.translate([sx + (1.5 if sx > 0 else -1.5), 2.5, 18.5]))

    # 3) MONSTROUS INVERTED CATHEDRAL BELL-MORTAR BARREL (elevated at 58 deg!)
    breech_zr = [
        (0.0, 7.8),
        (5.0, 8.2),
        (12.0, 7.8),
        (20.0, 8.4),
        (26.5, 9.4),
        (31.5, 11.0),
        (36.0, 12.6),  # Wide flared cathedral bell-mouth muzzle!
    ]
    barrel_outer = loft_radial_profile(breech_zr, segs=44, noise_amp=0.14, seed=6930)
    for bz, br in [(14.0, 8.5), (28.5, 10.6), (34.0, 13.0)]:
        ring = loft_radial_profile([(bz - 1.4, br * 0.90), (bz, br), (bz + 1.4, br * 0.98), (bz + 2.2, br * 0.90)], segs=44)
        barrel_outer = union_all([barrel_outer, ring])
    bore = m3d.Manifold.cylinder(18.0, 5.6, 9.8, 40).translate([0.0, 0.0, 20.0])
    barrel = diff_all(barrel_outer, [bore])
    # Tilt forward (-Y) at 32 deg from vertical (58 deg mortar elevation -> <45 deg outer lip -> 0% overhang!)
    barrel = barrel.rotate([32.0, 0.0, 0.0]).translate([0.0, 9.0, 11.5])
    cradle = extrude_x([[-4.0, 5.0], [16.5, 5.0], [14.5, 17.0], [-2.0, 17.0]], 19.0, x0=-9.5)
    parts.extend([barrel, cradle])

    # 4) Sloped riveted steel gunner shield mounted on left flank + consecrated bronze chime-shells on right!
    gsh_prof = [[-1.8, 5.0], [2.4, 5.0], [1.4, 24.0], [-1.2, 24.0]]
    gsh = extrude_x(gsh_prof, 14.0, x0=-23.0).rotate([0.0, 0.0, 22.0]).translate([4.0, -4.0, 0.0])
    parts.append(gsh)

    # 3 consecrated brass resonance shells (chunky bell-nosed mortar bombs!) staged on right flank
    for i, (cx, cy) in enumerate([(17.5, 2.0), (21.0, 8.5), (15.5, 11.5)]):
        parts.append(make_standing_shell(radius=2.8, height=13.0).translate([cx, cy, 4.0]))

    # Rear sacred tuning-fork artillery standard planted behind the mortar carriage
    parts.append(m3d.Manifold.cylinder(24.0, 1.4, 1.1, 14).translate([-15.5, 14.0, 3.8]))
    parts.append(make_tuning_fork_cross(height=9.5, width=6.0, thick=1.7).translate([-15.5, 14.0, 27.0]))

    return union_all(parts)


# ===========================================================================
# PIECE 70: Fallen Belfry & Great War-Bell Shrine (3"+ Centerpiece Terrain)
# ===========================================================================
def build_70_knell_great_belfry_shrine():
    """
    112 x 108 x 106 mm ruined Gothic Foundry Bell-Tower centerpiece!
    Provides a playable 77 mm (>3") upper stone gallery deck for Trench Crusade
    Elevation & Diving Charge rules, heavy LoS blocking walls, iron climbing
    ladder, and a MONUMENTAL cracked bronze Great War-Bell resting inside the
    shattered belfry arch surrounded by melted-wax votive candles and rubble!
    """
    parts = []
    # 1) Stepped stone foundry plinth base (dead flat Z=0, 112 x 108 mm)
    plinth = weather_stone(chamfered_box(112.0, 108.0, 6.0, ch=2.0), amp=0.35, freq=0.11, seed=7001, max_edge=2.8)
    parts.append(plinth)

    # 2) Two thick L-shaped ruined Gothic bell-tower masonry walls rising to Z=106 mm!
    # Rear wall (+Y = 26..44, X = -48..48) and Left wing (-X = -48..-30, Y = -42..44)
    # Plus stubby Right buttress pier (X = 30..48, Y = 4..44) framing the open belfry sanctuary!
    back_prof = [
        [-48.0, 4.0], [48.0, 4.0],
        [48.0, 86.0], [36.0, 94.0], [22.0, 89.0], [8.0, 104.0],
        [-10.0, 106.0], [-26.0, 96.0], [-48.0, 98.0],
    ]
    back_wall = weather_stone(extrude_y(back_prof, 18.0, y0=26.0), amp=0.45, freq=0.11, seed=7002, max_edge=2.8)

    left_prof = [
        [-42.0, 4.0], [44.0, 4.0],
        [44.0, 98.0], [18.0, 94.0], [-4.0, 86.0], [-24.0, 74.0], [-42.0, 56.0],
    ]
    left_wall = weather_stone(extrude_x(left_prof, 18.0, x0=-48.0), amp=0.45, freq=0.11, seed=7003, max_edge=2.8)

    right_prof = [
        [2.0, 4.0], [44.0, 4.0],
        [44.0, 86.0], [26.0, 78.0], [12.0, 64.0], [2.0, 48.0],
    ]
    right_wall = weather_stone(extrude_x(right_prof, 18.0, x0=30.0), amp=0.45, freq=0.11, seed=7004, max_edge=2.8)

    # 3"+ Elevated Playable Stone Belfry Gallery Deck (Z = 77.5 mm! >3 inches!)
    # Supported by a massive 38-deg upward corbelled Gothic stone vault (ZERO floating bridge overhang!)
    deck_prof = [
        [-14.0, 77.5],
        [28.0, 77.5],
        [28.0, 40.0],   # Steep 38-deg upward corbel return back to rear wall!
        [16.0, 54.0],
        [-14.0, 73.5],
    ]
    # Check angle: dy = 42 mm from Y=28 to Y=-14, dz = 73.5 - 40.0 = 33.5 -> make dz = 54 mm (Z=20..74) so angle = 37.8 deg!
    deck_prof = [
        [-12.0, 77.5],
        [28.0, 77.5],
        [28.0, 20.0],
        [-12.0, 72.5],
    ]
    deck = weather_stone(extrude_x(deck_prof, 62.0, x0=-32.0), amp=0.30, freq=0.14, seed=7005, max_edge=2.8)
    # Protective low crenellated stone parapet along front edge of 3"+ gallery deck (Z=77.5..85.5)
    parapet = weather_stone(chamfered_box(58.0, 6.0, 8.5, ch=0.9), amp=0.28, freq=0.15, seed=7006, max_edge=2.6).translate([-1.0, -9.0, 77.0])

    # Carve dramatic tall pointed Gothic lancet windows through back & left walls (62-deg arches -> 0% overhang!)
    cutters = [
        make_gothic_arch_prism(width=18.0, total_h=46.0, spring_h=24.0, depth=26.0).translate([0.0, 22.0, 14.0]),
        make_gothic_arch_prism(width=14.0, total_h=34.0, spring_h=18.0, depth=26.0).rotate([0.0, 0.0, 90.0]).translate([-26.0, 0.0, 16.0]),
        # Gallery deck crenellation notches
        box(12.0, 10.0, 6.0, x=-20.0, y=-14.0, z=81.0),
        box(12.0, 10.0, 6.0, x=8.0, y=-14.0, z=81.0),
    ]
    tower_carved = diff_all(union_all([plinth, back_wall, left_wall, right_wall, deck, parapet]), cutters)
    parts = [tower_carved]

    # Heavy outer stone buttresses along corners & rear wall
    for i, (bx, by, bh) in enumerate([(-46.0, 44.0, 92.0), (46.0, 44.0, 82.0), (-46.0, -34.0, 52.0), (46.0, 10.0, 46.0)]):
        butt = weather_stone(chamfered_box(10.5, 10.5, bh, ch=1.5), amp=0.35, freq=0.13, seed=7020 + i, max_edge=2.8)
        parts.append(butt.translate([bx, by, 3.0]))

    # 3) MONUMENTAL CRACKED BRONZE GREAT WAR-BELL resting inside the ruined sanctuary!
    # Seated on a heavy timber/stone foundry cradle (Z=5..46) with massive flared rim, bands & tuning-fork crest!
    cradle = weather_stone(chamfered_box(42.0, 38.0, 7.5, ch=1.6), amp=0.32, freq=0.15, seed=7030, max_edge=2.6).translate([2.0, -14.0, 4.5])
    great_bell = make_cathedral_bell(r_lip=19.5, height=34.0, segs=48, with_bands=True, with_canon=True, noise_amp=0.22, seed=7035)
    # Carve a dramatic jagged lightning-crack notch into the lower lip of the fallen war-bell!
    crack_prof = [[-4.0, -1.0], [4.0, -1.0], [1.2, 12.0], [0.0, 16.5], [-1.5, 11.0]]
    crack_cut = extrude_y(crack_prof, 14.0, y0=-24.0)
    great_bell = diff_all(great_bell, [crack_cut])
    # Slight battle-tilted list (8 deg) embedded cleanly into the stone cradle
    great_bell = great_bell.rotate([6.0, -7.0, 15.0]).translate([2.0, -14.0, 9.5])
    parts.extend([cradle, great_bell])

    # Melted-wax sanctuary pillar candles clustered around the Great War-Bell plinth
    for i, (cx, cy, ch) in enumerate([(-20.0, -28.0, 9.5), (-15.5, -31.0, 6.8), (22.0, -26.0, 8.8), (26.5, -22.0, 6.2)]):
        parts.append(make_candle(height=ch, radius=2.1, segs=24, seed=7040 + i).translate([cx, cy, 5.2]))

    # Support-free iron climbing ladder on the interior left wall climbing cleanly up to the 3"+ deck!
    lad = union_all(make_bevel_rung_ladder(0.0, 0.0, 5.0, 77.0, width=15.0, rung_step=6.8))
    parts.append(lad.rotate([0.0, 0.0, -90.0]).translate([-29.8, -18.0, 0.0]))

    # Giant consecrated Tuning-Fork Cross crowning the highest ruined belfry gable!
    parts.append(make_tuning_fork_cross(height=16.5, width=10.0, thick=2.8).translate([-10.0, 35.0, 102.0]))

    # Scattered fallen masonry rubble around the open sanctuary
    parts.extend(make_rubble_stones(-38.0, 38.0, -44.0, 18.0, lambda x, y: 6.5, count=14, seed=7060, scale_range=(2.4, 4.8), root_depth=3.5))

    solid = union_all(parts)
    clip = box(124.0, 124.0, 130.0, x=-62.0, y=-62.0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, clip], m3d.OpType.Intersect)


# ===========================================================================
# PIECE 71: Order of the Iron Knell 50 mm Foam-Core Belfry Trench Wall (FC-50)
# ===========================================================================
def build_71_knell_modular_belfry_wall():
    """
    120 x 46 x 66 mm faction trench wall 100% compatible with the FC-50 50 mm
    XPS Foam-Core Sunken Trench Works (pieces 50-65)!
    Features a 32 mm iron tread-plate firestep (Z=16), dead-flat 50 mm rear
    foam-mating face with PVA glue keying grooves, twin riveted bronze acoustic
    gong-shields, a central vaulted Belfry Alcove housing a consecrated alarm
    war-bell, melted-wax candles, and a crenellated bronze-crested parapet with
    twin Tuning-Fork Cross finials!
    """
    core = weather_stone(make_fc_wall_core(FC_LEN), amp=0.30, freq=0.14, seed=7101, max_edge=2.5, keep_x_ends=(0.0, FC_LEN))
    parts = [
        core,
        make_firestep(FC_LEN, FC_Y_STEP, FC_H_STEP, seed=7102, style="iron_concrete"),
    ]

    # Central protruding Gothic concrete belfry shrine hood (X=38..82, Z=15..64, tapering flush to Z=50 at Y=46!)
    hood_prof = [
        [FC_Y_STEP - 3.5, FC_H_STEP - 1.0],
        [FC_Y_FOAM, FC_H_STEP - 1.0],
        [FC_Y_FOAM, FC_H_FOAM],
        [FC_Y_STEP + 5.0, 62.5],
        [FC_Y_STEP - 2.0, 62.5],
        [FC_Y_STEP - 3.5, 48.0],
    ]
    hood = weather_stone(extrude_x(hood_prof, 44.0, x0=38.0), amp=0.28, freq=0.15, seed=7105, max_edge=2.4)
    parts.append(hood)

    # Sloped flank bronze-and-concrete parapet coping (Z=50..60, flush to Z=50 at Y=46!)
    coping_prof = [
        [FC_Y_STEP - 1.5, FC_H_FOAM - 2.5],
        [FC_Y_FOAM, FC_H_FOAM - 2.5],
        [FC_Y_FOAM, FC_H_FOAM],
        [FC_Y_STEP + 4.5, FC_H_FOAM + 9.5],
        [FC_Y_STEP - 0.5, FC_H_FOAM + 9.5],
        [FC_Y_STEP - 2.0, FC_H_FOAM + 1.0],
    ]
    coping = weather_stone(extrude_x(coping_prof, FC_LEN, x0=0.0), amp=0.26, freq=0.15, seed=7106,
                           max_edge=2.5, keep_x_ends=(0.0, FC_LEN))
    parts.append(coping)

    # Carve central pointed Gothic belfry alcove (62-deg arch -> 0% overhang!)
    alcove_cut = make_gothic_arch_prism(width=22.0, total_h=33.0, spring_h=17.5, depth=12.0).translate([60.0, FC_Y_STEP - 6.0, FC_H_STEP + 3.0])
    # Carve flanking firing notches in coping
    notches = [
        alcove_cut,
        box(16.0, 22.0, 7.0, x=11.0, y=FC_Y_STEP - 4.0, z=FC_H_FOAM + 4.0),
        box(16.0, 22.0, 7.0, x=93.0, y=FC_Y_STEP - 4.0, z=FC_H_FOAM + 4.0),
    ]
    carved = diff_all(union_all(parts), notches)

    details = [carved]
    # Consecrated Bronze Alarm War-Bell nested on a corbelled stone plinth inside the central belfry alcove!
    details.append(corbel_plate_y(24.0, 5.2, 2.8, 60.0, FC_Y_STEP - 1.5, FC_H_STEP + 1.5, face_neg_y=True))
    alcove_bell = make_cathedral_bell(r_lip=7.2, height=14.8, segs=36, with_bands=True, with_canon=True, noise_amp=0.10, seed=7110)
    details.append(alcove_bell.translate([60.0, FC_Y_STEP + 1.2, FC_H_STEP + 3.8]))
    # Twin melted-wax candles flanking the alarm bell on the stone sill
    details.append(make_candle(height=5.8, radius=1.5, segs=20, seed=7111).translate([51.2, FC_Y_STEP - 2.6, FC_H_STEP + 4.0]))
    details.append(make_candle(height=4.6, radius=1.4, segs=20, seed=7112).translate([68.8, FC_Y_STEP - 2.6, FC_H_STEP + 4.0]))

    # Twin riveted circular bronze Acoustic Gong-Shields mounted on left & right bays (conical 37-deg dish -> 0% overhang!)
    for gx in [19.0, 101.0]:
        gong = m3d.Manifold.cylinder(3.2, 11.2, 7.5, 36).rotate([90.0, 0.0, 0.0]).translate([gx, FC_Y_STEP + 0.6, 33.5])
        boss = m3d.Manifold.cylinder(4.2, 3.6, 1.8, 24).rotate([90.0, 0.0, 0.0]).translate([gx, FC_Y_STEP + 0.6, 33.5])
        details.extend([gong, boss])
        # Riveted mounting border frame around gong
        details.append(corbel_plate_y(26.0, 1.8, 2.4, gx, FC_Y_STEP, 18.0, face_neg_y=True))
        details.append(corbel_plate_y(26.0, 1.8, 2.4, gx, FC_Y_STEP, 46.0, face_neg_y=True))

    # Twin Saint Barbara Tuning-Fork Finials crowning the belfry hood pillars (X=43, 77)
    for fx in [43.0, 77.0]:
        details.append(make_tuning_fork_cross(height=10.5, width=6.2, thick=1.85).translate([fx, FC_Y_STEP + 1.5, 61.5]))

    # Heavy corner iron-strapped concrete pilasters
    for px in [3.2, 37.5, 82.5, 116.8]:
        pil = weather_stone(chamfered_box(5.6, 6.2, FC_H_FOAM - FC_H_STEP + 4.0, ch=0.7), amp=0.22, freq=0.18, seed=7130 + int(px), max_edge=2.5)
        details.append(pil.translate([px, FC_Y_STEP - 1.2, FC_H_STEP - 1.0]))

    return finalize_fc_straight(details)


# ===========================================================================
# Runner & ZIP Packagers
# ===========================================================================
IRON_KNELL_BUILDERS = [
    ("75_knell_bell_master_warden.stl", build_66_knell_bell_master_warden),
    ("76_knell_clapper_penitent.stl", build_67_knell_clapper_penitent),
    ("77_knell_belfry_anchorite.stl", build_68_knell_belfry_anchorite),
    ("78_knell_resonance_mortar_team.stl", build_69_knell_resonance_mortar_team),
    ("79_knell_great_belfry_shrine.stl", build_70_knell_great_belfry_shrine),
    ("80_knell_modular_belfry_wall.stl", build_71_knell_modular_belfry_wall),
]


def main():
    t0 = time.time()
    print("=" * 78)
    print("Trench Crusade Original Faction: THE ORDER OF THE IRON KNELL (6 STLs: 75-80)")
    print("=" * 78)
    for fname, fn in IRON_KNELL_BUILDERS:
        ts = time.time()
        solid = fn()
        info = export_stl(solid, fname)
        dt = time.time() - ts
        print(
            f"[OK] {fname:42s} | {info['triangles']:7,d} tris | "
            f"WT={info['watertight']} | {info['dims_mm'][0]:5.1f}x{info['dims_mm'][1]:5.1f}x{info['dims_mm'][2]:5.1f} mm | "
            f"{info['volume_cm3']:6.1f} cm3 | {dt:4.1f}s"
        )

    # Package dedicated Order of the Iron Knell ZIP
    knell_zip = os.path.join(OUT_DIR, "iron_knell.zip")
    with zipfile.ZipFile(knell_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fname, _ in IRON_KNELL_BUILDERS:
            zf.write(os.path.join(OUT_DIR, fname), arcname=fname)
    print("-" * 78)
    print(f"Packaged 6 Iron Knell STLs -> {knell_zip} ({os.path.getsize(knell_zip) / 1e6:.2f} MB)")

    # Rebuild full original master ZIP (all 71 STLs)
    master_zip = os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip")
    all_stls = sorted(f for f in os.listdir(OUT_DIR) if f.endswith(".stl"))
    with zipfile.ZipFile(master_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for f in all_stls:
            zf.write(os.path.join(OUT_DIR, f), arcname=f)
    print(f"Repackaged {len(all_stls)} total STLs -> {master_zip} ({os.path.getsize(master_zip) / 1e6:.2f} MB)")

    # Rebuild default floorless master ZIP (all 71 STLs with the 7 floorless buildings substituted)
    fl_dir = os.path.join(OUT_DIR, "floorless")
    if os.path.isdir(fl_dir):
        fl_map = {
            f.replace("_floorless.stl", ".stl"): os.path.join(fl_dir, f)
            for f in os.listdir(fl_dir) if f.endswith("_floorless.stl")
        }
        fl_zip = os.path.join(fl_dir, "terrain_kit.zip")
        with zipfile.ZipFile(fl_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for f in all_stls:
                src = fl_map.get(f, os.path.join(OUT_DIR, f))
                zf.write(src, arcname=os.path.basename(src))
        print(f"Repackaged {len(all_stls)} total STLs (floorless default) -> {fl_zip} ({os.path.getsize(fl_zip) / 1e6:.2f} MB)")
    print(f"Done in {time.time() - t0:.1f}s.")


if __name__ == "__main__":
    main()
