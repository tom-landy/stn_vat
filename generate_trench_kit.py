#!/usr/bin/env python3
"""
Trench Crusade - Modular FDM-Printable Terrain Kit Generator (v3 - Zero-Overhang)
=================================================================================
Generates 8 watertight, single-shell, ultra-clean support-free 32mm-scale
grimdark WWI/occult trench terrain STL files engineered specifically for FDM
printing (0.4 mm nozzle, 0.16-0.20 mm layer height, zero supports, flat Z=0).

v3 Overhang Engineering:
  - Gravity-settled sandbags: widest at the base with vertical/inward-sloping
    burlap walls (0-deg overhang on the bag itself!), seated completely inside
    the wall crest / berm shoulder in a pyramidal stepped stack so upper bags
    never cantilever over gaps or wall edges.
  - All horizontal straps, collars, sills, armor cheek plates, crossbars, and
    coping ledges use <= 38-deg upward corbel bevels (zero flat shelves).
  - Twin bunker firing embrasures use peaked ~40-deg vaulted roofs (0 mm flat
    bridge span).

Shared modular connecting cross-section on every wall section:
  - Interior Firestep : Y =  0 .. 34 mm, Z =  0 .. 14 mm (fits 32 mm bases)
  - Structural Wall   : Y = 34 .. 46 mm, Z =  0 .. 46 mm (+ parapet to ~56-64 mm)
  - Outer Earth Berm  : Y = 46 .. 82 mm, Z = 46 ->  0 mm (~38-42 deg mud slope)
  - Straight Length   : X =  0 .. 120 mm
"""

import math
import os
import time
import zipfile
import numpy as np
import manifold3d as m3d
import trimesh

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(BASE_DIR, "stl")
os.makedirs(OUT_DIR, exist_ok=True)

# Shared modular dimensions (mm)
LEN = 120.0
Y_STEP_END = 34.0
Y_WALL_OUT = 46.0
Y_BERM_END = 82.0
H_STEP = 14.0
H_WALL = 46.0


# ---------------------------------------------------------------------------
# Fast Vectorized Deterministic 3D Noise (Quintic Value Noise + fBm)
# ---------------------------------------------------------------------------

def _hash3(ix, iy, iz, seed):
    n = (
        ix * np.int64(374761393)
        + iy * np.int64(668265263)
        + iz * np.int64(2147483647)
        + np.int64(seed) * np.int64(1274126177)
    )
    n = (n ^ (n >> np.int64(13))) * np.int64(1274126177)
    n = n ^ (n >> np.int64(16))
    return ((n & np.int64(0xFFFFFF)).astype(np.float64) / float(0xFFFFFF)) * 2.0 - 1.0


def value_noise3(x, y, z, seed=0):
    ix = np.floor(x).astype(np.int64)
    iy = np.floor(y).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx = x - ix
    fy = y - iy
    fz = z - iz
    ux = fx * fx * fx * (fx * (fx * 6.0 - 15.0) + 10.0)
    uy = fy * fy * fy * (fy * (fy * 6.0 - 15.0) + 10.0)
    uz = fz * fz * fz * (fz * (fz * 6.0 - 15.0) + 10.0)

    c000 = _hash3(ix, iy, iz, seed)
    c100 = _hash3(ix + 1, iy, iz, seed)
    c010 = _hash3(ix, iy + 1, iz, seed)
    c110 = _hash3(ix + 1, iy + 1, iz, seed)
    c001 = _hash3(ix, iy, iz + 1, seed)
    c101 = _hash3(ix + 1, iy, iz + 1, seed)
    c011 = _hash3(ix, iy + 1, iz + 1, seed)
    c111 = _hash3(ix + 1, iy + 1, iz + 1, seed)

    x00 = c000 + (c100 - c000) * ux
    x10 = c010 + (c110 - c010) * ux
    x01 = c001 + (c101 - c001) * ux
    x11 = c011 + (c111 - c011) * ux
    y0 = x00 + (x10 - x00) * uy
    y1 = x01 + (x11 - x01) * uy
    return y0 + (y1 - y0) * uz


def fbm3(x, y, z, octaves=3, seed=0):
    val = np.zeros_like(x, dtype=np.float64)
    amp = 0.55
    freq = 1.0
    norm = 0.0
    for i in range(octaves):
        val += amp * value_noise3(x * freq, y * freq, z * freq, seed + i * 97)
        norm += amp
        amp *= 0.5
        freq *= 2.05
    return val / norm


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-12), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


# ---------------------------------------------------------------------------
# Manifold3D Geometry Helpers (Strictly <= 40-deg Overhang Primitives)
# ---------------------------------------------------------------------------

def union_all(parts):
    valid = [p for p in parts if p is not None and not p.is_empty()]
    if not valid:
        return m3d.Manifold()
    if len(valid) == 1:
        return valid[0]
    return m3d.Manifold.batch_boolean(valid, m3d.OpType.Add)


def diff_all(base, cutters):
    valid = [c for c in cutters if c is not None and not c.is_empty()]
    if not valid:
        return base
    return m3d.Manifold.batch_boolean([base] + valid, m3d.OpType.Subtract)


def ensure_ccw(pts):
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return pts if area >= 0.0 else list(reversed(pts))


def box(sx, sy, sz, x=0.0, y=0.0, z=0.0, center_xy=False):
    b = m3d.Manifold.cube([sx, sy, sz], center=False)
    if center_xy:
        b = b.translate([-sx * 0.5, -sy * 0.5, 0.0])
    return b.translate([x, y, z])


def chamfered_box(sx, sy, sz, ch=0.8):
    """Box centered in XY, resting at Z=0..sz, with 45-deg top/side bevels and flat bottom."""
    ch = min(ch, sx * 0.3, sy * 0.3, sz * 0.35)
    pts = [
        [-sx * 0.5 + ch, -sy * 0.5],
        [sx * 0.5 - ch, -sy * 0.5],
        [sx * 0.5, -sy * 0.5 + ch],
        [sx * 0.5, sy * 0.5 - ch],
        [sx * 0.5 - ch, sy * 0.5],
        [-sx * 0.5 + ch, sy * 0.5],
        [-sx * 0.5, sy * 0.5 - ch],
        [-sx * 0.5, -sy * 0.5 + ch],
    ]
    # Vertical bottom section (0..sz-ch) + 45-deg beveled top cap -> ZERO bottom overhang!
    lower = m3d.Manifold.extrude(m3d.CrossSection([pts]), sz - ch)
    top_cap = box(sx - 2.0 * ch, sy - 2.0 * ch, sz, center_xy=True)
    return m3d.Manifold.batch_hull([lower, top_cap])


def corbel_plate_y(width, depth, height, x, y_wall, z_bot, face_neg_y=True, top_bevel=0.6):
    """
    Wall-mounted plate/collar/sill protruding `depth` from `y_wall` along -Y (or +Y),
    with a strict <=38-deg upward underside corbel bevel (dz = 1.3 * depth) so it
    prints with ZERO flat horizontal overhang shelf!
    """
    corbel_h = depth * 1.32  # atan(1/1.32) = 37.1 deg from vertical!
    s = -1.0 if face_neg_y else 1.0
    # Embed 1.2mm back into the wall so it merges solidly
    y_back = y_wall - s * 1.2
    y_front = y_wall + s * depth
    prof = [
        [y_back, z_bot - corbel_h],
        [y_front, z_bot],
        [y_front, z_bot + height - top_bevel],
        [y_wall + s * max(0.2, depth - top_bevel), z_bot + height],
        [y_back, z_bot + height],
    ]
    return extrude_x(prof, width, x0=x - width * 0.5)


def extrude_x(profile_yz, length, x0=0.0):
    cs = m3d.CrossSection([ensure_ccw(profile_yz)])
    solid = m3d.Manifold.extrude(cs, length)
    mat = np.array([
        [0.0, 0.0, 1.0, x0],
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 1.0, 0.0, 0.0],
    ], dtype=np.float64)
    return solid.transform(mat)


def extrude_y(profile_xz, depth, y0=0.0):
    cs = m3d.CrossSection([ensure_ccw(profile_xz)])
    solid = m3d.Manifold.extrude(cs, depth)
    mat = np.array([
        [1.0, 0.0, 0.0, 0.0],
        [0.0, 0.0, -1.0, y0 + depth],
        [0.0, 1.0, 0.0, 0.0],
    ], dtype=np.float64)
    return solid.transform(mat)


def make_rivet(radius=1.0, height=0.8):
    """
    FDM-friendly diamond/bevel rivet facing -Y with a 38-deg self-supporting
    lower underside (instead of a 90-deg horizontal cylinder!).
    """
    pts = [
        [-radius, 0.6, 0.0],
        [radius, 0.6, 0.0],
        [0.0, 0.6, radius * 1.15],
        [0.0, 0.6, -radius * 1.35],
        [-radius * 0.5, -height, 0.0],
        [radius * 0.5, -height, 0.0],
        [0.0, -height, radius * 0.55],
        [0.0, -height, -radius * 0.45],
    ]
    return m3d.Manifold.hull_points(np.array(pts, dtype=np.float64))


def weather_stone(solid, amp=0.38, freq=0.14, seed=0, max_edge=2.4, keep_x_ends=None, z_floor=0.8):
    """
    High-res battle-damaged concrete / chiselled ashlar stone weathering.
    Subdivides planar faces down to `max_edge` mm and displaces with 3-octave fBm
    stone pitting & chipping while keeping Z=0 dead-flat and optional modular
    X end-planes razor-flush.
    """
    ref = solid.refine_to_length(max_edge)

    def _warp(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        mask = smoothstep(z_floor, z_floor + 3.0, z)
        if keep_x_ends is not None:
            x0, x1 = keep_x_ends
            mask = mask * smoothstep(x0, x0 + 4.5, x) * smoothstep(x1, x1 - 4.5, x)
        n1 = fbm3(x * freq, y * freq, z * freq, octaves=3, seed=seed)
        n2 = fbm3(x * freq * 2.2, y * freq * 2.2, z * freq * 2.2, octaves=2, seed=seed + 37)
        # Chipped pitting profile (slightly sharper indentations than bumps)
        chip = n1 * 0.72 + n2 * 0.28
        p[:, 0] += chip * amp * mask
        p[:, 1] += fbm3(x * freq + 11.3, y * freq, z * freq, octaves=3, seed=seed + 19) * amp * mask
        p[:, 2] += chip * (amp * 0.42) * mask
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    return ref.warp_batch(_warp)


def weather_wood(solid, amp=0.28, axis="x", seed=0, max_edge=2.6, z_floor=0.6):
    """
    High-res anisotropic rough-hewn timber wood grain displacement.
    Stretches 3-octave fBm along the plank/post axis while keeping Z=0 dead-flat.
    """
    ref = solid.refine_to_length(max_edge)
    if axis == "x":
        fx, fy, fz = 0.045, 0.36, 0.36
    elif axis == "y":
        fx, fy, fz = 0.36, 0.045, 0.36
    else:
        fx, fy, fz = 0.40, 0.40, 0.05

    def _warp(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        mask = smoothstep(z_floor, z_floor + 1.8, z)
        g = fbm3(x * fx, y * fy, z * fz, octaves=3, seed=seed)
        if axis == "z":
            p[:, 0] += g * amp * mask
            p[:, 1] += g * amp * mask
        elif axis == "x":
            p[:, 1] += g * amp * 0.55 * mask
            p[:, 2] += g * amp * mask
        else:
            p[:, 0] += g * amp * 0.55 * mask
            p[:, 2] += g * amp * mask
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    return ref.warp_batch(_warp)


def make_candle(height=10.0, radius=2.1, segs=24, seed=0):
    """Smooth high-poly melted-wax votive pillar candle (0-deg overhang!)."""
    body = m3d.Manifold.cylinder(height, radius * 1.06, radius * 0.88, segs).refine_to_length(1.6)

    def _wax(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        th = np.arctan2(p[:, 1], p[:, 0])
        tm = smoothstep(1.2, height * 0.85, p[:, 2])
        # Subtle melted wax drip flutes running vertically down the pillar
        drips = 0.08 * np.sin(5.0 * th + seed) + 0.05 * np.cos(8.0 * th - seed * 0.7)
        p[:, 0] *= (1.0 + drips * tm)
        p[:, 1] *= (1.0 + drips * tm)
        # Slightly sloped melted candle rim at top
        top_m = smoothstep(height * 0.82, height, p[:, 2])
        p[:, 2] += (0.55 * np.sin(th + seed) + 0.25 * np.cos(2.0 * th)) * top_m
        return p

    wick = m3d.Manifold.cylinder(1.8, radius * 0.28, 0.22, 12).translate([0.0, 0.0, height - 0.5])
    return union_all([body.warp_batch(_wax), wick])


def make_sandbag(length=23.5, width=12.4, height=8.2, seed=0):
    """
    HIGH-POLY ZERO-OVERHANG gravity-settled burlap sandbag!
    Built by lofting 11 smooth organic rounded-rectangle slices (44 radial segments)
    from Z=0..height where the footprint is WIDEST AT THE BASE and tapers
    monotonically inward toward the pillowed crown. Sculpted with 3-octave burlap
    cloth creases, tied ears, and side stitching seam (0-deg overhang guaranteed!).
    """
    n_ring = 44
    slices = [
        (0.00, 1.00, 1.00),  # Wide flat gravity-settled foot (embeds solidly)
        (0.12, 1.00, 1.00),  # Vertical lower cheek (0-deg overhang!)
        (0.26, 0.995, 0.99), # Soft settled burlap bulge
        (0.40, 0.975, 0.965),
        (0.54, 0.935, 0.915),
        (0.67, 0.865, 0.825),
        (0.78, 0.765, 0.695),
        (0.87, 0.630, 0.525),
        (0.94, 0.450, 0.330),
        (0.98, 0.250, 0.155),
        (1.00, 0.050, 0.025),
    ]

    thetas = np.linspace(0.0, 2.0 * math.pi, n_ring, endpoint=False)
    cos_t = np.cos(thetas)
    sin_t = np.sin(thetas)
    exp_n = 2.0 / 2.85
    ux = np.sign(cos_t) * (np.abs(cos_t) ** exp_n)
    uy = np.sign(sin_t) * (np.abs(sin_t) ** exp_n)

    # Slight pinch in Y near the two tied ends (|ux| > 0.72) for authentic burlap ears
    end_pinch = 1.0 - 0.18 * (np.abs(ux) ** 4)
    uy_shaped = uy * end_pinch

    verts = []
    faces = []
    n_layers = len(slices)

    verts.append([0.0, 0.0, 0.0])

    for li, (zf, sx, sy) in enumerate(slices):
        for ri in range(n_ring):
            vx = ux[ri] * (length * 0.5) * sx
            vy = uy_shaped[ri] * (width * 0.5) * sy
            vz = zf * height
            if zf > 0.32:
                end_drop = 0.17 * (ux[ri] ** 4) * height * smoothstep(0.32, 0.95, zf)
                crease = 0.48 * math.exp(-((abs(ux[ri]) - 0.74) / 0.11) ** 2) * smoothstep(0.32, 0.85, zf)
                sag = 0.34 * (1.0 - ux[ri] * ux[ri]) * smoothstep(0.48, 1.0, zf)
                vz = max(0.16 * height, vz - end_drop - crease - sag)
            verts.append([vx, vy, vz])

    top_center_idx = len(verts)
    verts.append([0.0, 0.0, height * 0.965])

    for ri in range(n_ring):
        r_next = (ri + 1) % n_ring
        faces.append([0, 1 + r_next, 1 + ri])

    for li in range(n_layers - 1):
        base0 = 1 + li * n_ring
        base1 = 1 + (li + 1) * n_ring
        for ri in range(n_ring):
            r_next = (ri + 1) % n_ring
            v00 = base0 + ri
            v01 = base0 + r_next
            v10 = base1 + ri
            v11 = base1 + r_next
            faces.append([v00, v01, v11])
            faces.append([v00, v11, v10])

    top_base = 1 + (n_layers - 1) * n_ring
    for ri in range(n_ring):
        r_next = (ri + 1) % n_ring
        faces.append([top_base + ri, top_base + r_next, top_center_idx])

    verts_arr = np.array(verts, dtype=np.float64)
    faces_arr = np.array(faces, dtype=np.int32)

    # 3-octave organic burlap wrinkles + fine cloth folds (keeps Z=0 flat & base widest!)
    z_frac_v = verts_arr[:, 2] / max(height, 1e-6)
    mask_top = smoothstep(0.20, 0.52, z_frac_v)
    n_wrinkle = fbm3(verts_arr[:, 0] * 0.17, verts_arr[:, 1] * 0.22, verts_arr[:, 2] * 0.24, octaves=3, seed=seed)
    n_cloth = fbm3(verts_arr[:, 0] * 0.42, verts_arr[:, 1] * 0.48, verts_arr[:, 2] * 0.40, octaves=2, seed=seed + 53)
    verts_arr[:, 2] += (n_wrinkle * 0.50 + n_cloth * 0.16) * mask_top
    mask_xy = smoothstep(0.28, 0.62, z_frac_v)
    verts_arr[:, 0] *= (1.0 - (0.042 * np.abs(n_wrinkle) + 0.015 * np.abs(n_cloth)) * mask_xy)
    verts_arr[:, 1] *= (1.0 - (0.042 * np.abs(n_wrinkle) + 0.015 * np.abs(n_cloth)) * mask_xy)
    verts_arr[:, 2] = np.maximum(0.0, verts_arr[:, 2])

    mesh = m3d.Mesh(
        vert_properties=verts_arr.astype(np.float32),
        tri_verts=faces_arr.astype(np.uint32),
    )
    return m3d.Manifold(mesh)


def make_sandbag_parapet(x_start, x_end, y_center, z_base, courses=2, seed=10,
                         bag_len=24.0, bag_w=12.6, bag_h=7.8, with_plinth=True):
    """
    Build a tightly-packed, gravity-settled pyramidal sandbag parapet along X
    with ZERO overhanging undersides.
    """
    rng = np.random.default_rng(seed)
    parts = []

    if with_plinth and courses >= 2:
        p_len = max(4.0, (x_end - x_start) - 4.0)
        p_w = bag_w * 0.70
        p_h = bag_h * 0.58
        plinth = chamfered_box(p_len, p_w, p_h, ch=1.4)
        parts.append(plinth.translate([(x_start + x_end) * 0.5, y_center + 0.3, z_base - 0.6]))

    for c in range(courses):
        w_scale = 1.0 if c == 0 else 0.82
        h_scale = 1.0 if c == 0 else 0.94
        z_c = z_base + c * (bag_h * 0.52) - 0.8
        margin = 0.0 if c == 0 else 3.5
        xs0 = x_start + margin
        xs1 = x_end - margin
        if xs1 - xs0 < 10.0:
            continue

        offset = (bag_len * 0.42) if (c % 2 == 1) else 0.0
        cur_x = xs0 - offset + bag_len * 0.42
        idx = 0
        while cur_x < xs1 + bag_len * 0.15:
            bl = bag_len * rng.uniform(0.93, 1.06)
            bw = (bag_w * w_scale) * rng.uniform(0.95, 1.04)
            bh = (bag_h * h_scale) * rng.uniform(0.94, 1.06)
            cx = cur_x
            if c > 0:
                if cx - bl * 0.48 < xs0 - 1.5 or cx + bl * 0.48 > xs1 + 1.5:
                    cur_x += bl * 0.78
                    idx += 1
                    continue
            if cx + bl * 0.45 > xs0 and cx - bl * 0.45 < xs1:
                bag = make_sandbag(bl, bw, bh, seed=seed + c * 100 + idx * 7)
                yaw = rng.uniform(-3.0, 3.0)
                bag = bag.rotate([0.0, 0.0, yaw])
                dy = rng.uniform(-0.45, 0.45) + (0.35 if c == 1 else 0.0)
                bag = bag.translate([cx, y_center + dy, z_c])
                parts.append(bag)
            cur_x += bl * rng.uniform(0.77, 0.83)
            idx += 1

    return parts


def make_earth_berm(length=LEN, y_start=Y_WALL_OUT - 2.0, y_end=Y_BERM_END,
                    h_back=H_WALL - 1.0, seed=42, crater_center=None, crater_r=0.0):
    """
    High-res sculpted No-Man's-Land mud embankment sloping from (y_start, h_back)
    down to (y_end, 0) at <=42 deg. Flat bottom Z=0 and flush modular ends X=0, L.
    """
    prof = [
        [y_start, 0.0],
        [y_end, 0.0],
        [y_end, 3.2],
        [y_end - 8.0, 12.5],
        [y_end - 18.5, 25.0],
        [y_end - 28.0, 36.5],
        [y_start + 5.5, h_back - 1.0],
        [y_start, h_back],
    ]
    berm = extrude_x(prof, length, x0=0.0).refine_to_length(2.2)

    def warp_mud(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]

        end_mask = smoothstep(0.0, 9.0, x) * smoothstep(0.0, 9.0, length - x)
        bot_mask = smoothstep(0.6, 4.5, z)
        back_mask = smoothstep(y_start + 0.5, y_start + 5.0, y)
        mask = end_mask * bot_mask * back_mask

        n_coarse = fbm3(x * 0.045, y * 0.055, z * 0.055, octaves=3, seed=seed)
        n_clod = fbm3(x * 0.14, y * 0.14, z * 0.14, octaves=3, seed=seed + 31)
        n_grit = fbm3(x * 0.34, y * 0.34, z * 0.34, octaves=2, seed=seed + 71)

        disp = (n_coarse * 2.4 + n_clod * 0.95 + n_grit * 0.28) * mask
        p[:, 1] += disp * 0.62
        p[:, 2] += disp * 0.58

        if crater_center is not None and crater_r > 0:
            cx, cy = crater_center
            dist = np.sqrt((x - cx) ** 2 + (y - cy) ** 2)
            t = dist / crater_r
            rim = np.exp(-((t - 0.95) / 0.25) ** 2) * 2.1
            pit = -np.exp(-(t / 0.58) ** 2) * 3.8
            c_mask = smoothstep(2.0, 7.0, z) * end_mask * back_mask
            p[:, 2] += (pit + rim) * c_mask
            p[:, 1] += (pit * 0.35 + rim * 0.25) * c_mask

        p[:, 2] = np.maximum(0.0, p[:, 2])
        p[:, 1] = np.minimum(y_end + 1.0, p[:, 1])
        return p

    return berm.warp_batch(warp_mud)


def make_rubble_stones(x_min, x_max, y_min, y_max, z_fn, count=12, seed=77,
                       scale_range=(2.2, 4.4), root_depth=5.0):
    """
    High-res angular fractured rubble boulders with downward-flaring skirts
    (widest at base, embedded into the mud) so rocks NEVER overhang or float!
    """
    rng = np.random.default_rng(seed)
    stones = []
    for i in range(count):
        sx = rng.uniform(x_min, x_max)
        sy = rng.uniform(y_min, y_max)
        sz = z_fn(sx, sy)
        if sz < 2.5:
            continue
        r = rng.uniform(*scale_range)
        rock = m3d.Manifold.cylinder(r * 0.95 + root_depth, r * 1.45, r * 0.42, 14).refine_to_length(2.0)
        s_seed = seed + i * 23

        def warp_rock(pts, _s=s_seed, _h=r * 0.95 + root_depth):
            p = np.asarray(pts, dtype=np.float64).copy()
            tm = smoothstep(1.0, _h * 0.52, p[:, 2])
            n = fbm3(p[:, 0] * 0.35, p[:, 1] * 0.35, p[:, 2] * 0.35, octaves=3, seed=_s)
            p[:, 0] *= (1.0 + 0.30 * n * tm)
            p[:, 1] *= (1.0 + 0.30 * n * tm)
            p[:, 2] += n * 0.60 * tm
            return p

        rock = rock.warp_batch(warp_rock)
        rock = rock.rotate([0.0, 0.0, rng.uniform(0, 360)])
        rock = rock.translate([sx, sy, sz - root_depth - r * 0.25])
        stones.append(rock)
    return stones


def make_firestep(length=LEN, y_end=Y_STEP_END, height=H_STEP, seed=101, style="planks"):
    """Solid interior firestep (Y=0..y_end, Z=0..height) with fine wood grain & zero overhangs."""
    parts = []
    core_h = height - 1.4
    parts.append(box(length, y_end + 2.5, core_h, x=0.0, y=0.0, z=0.0))

    rng = np.random.default_rng(seed)

    if style == "planks":
        board_w = (y_end - 3.0) / 3.0
        for row in range(3):
            yc = 2.0 + row * (board_w + 0.5) + board_w * 0.5
            if length > 55.0:
                split_x = rng.uniform(length * 0.32, length * 0.68)
                segs = [(0.5, split_x - 0.4), (split_x + 0.4, length - 0.5)]
            else:
                segs = [(0.5, length - 0.5)]
            for idx, (x0, x1) in enumerate(segs):
                bl = x1 - x0
                bh = 2.2 + rng.uniform(-0.15, 0.15)
                plank = chamfered_box(bl, board_w - 0.7, bh, ch=0.45).refine_to_length(2.6)
                pseed = seed + row * 31 + idx * 13

                def wood_grain(pts, _s=pseed):
                    p = np.asarray(pts, dtype=np.float64).copy()
                    top_m = smoothstep(0.6, 1.6, p[:, 2])
                    g = fbm3(p[:, 0] * 0.05, p[:, 1] * 0.42, p[:, 2] * 0.2, octaves=3, seed=_s)
                    p[:, 2] += g * 0.30 * top_m
                    return p

                plank = plank.warp_batch(wood_grain)
                plank = plank.translate([(x0 + x1) * 0.5, yc, core_h - 0.7])
                parts.append(plank)

        for rz in [2.6, 7.2, 11.2]:
            parts.append(corbel_plate_y(length - 1.0, 0.9, 3.0, length * 0.5, 0.0, rz - 1.4, face_neg_y=True, top_bevel=0.45))
        n_pegs = max(2, int(round(length / 30.0)))
        for px in np.linspace(min(10.0, length * 0.22), max(length - 10.0, length * 0.78), n_pegs):
            parts.append(m3d.Manifold.cylinder(height - 0.8, 2.0, 1.7, 14).translate([px, 0.7, 0.0]))

    elif style == "iron_concrete":
        parts.append(box(length, y_end + 2.5, height - 0.8, x=0.0, y=0.0, z=0.0))
        n_plates = 3
        pw = (length - 4.0) / n_plates
        for i in range(n_plates):
            px = 2.0 + i * pw + pw * 0.5
            plate = chamfered_box(pw - 1.6, y_end - 4.0, 1.8, ch=0.45)
            parts.append(plate.translate([px, y_end * 0.5, height - 1.7]))
            for rx in [-pw * 0.36, pw * 0.36]:
                for ry in [-y_end * 0.32, y_end * 0.32]:
                    parts.append(m3d.Manifold.cylinder(0.65, 1.0, 0.6, 14).translate([px + rx, y_end * 0.5 + ry, height - 0.1]))
            for tx in np.linspace(-pw * 0.28, pw * 0.28, 4):
                parts.append(chamfered_box(1.5, y_end - 9.0, 0.75, ch=0.25).translate([px + tx, y_end * 0.5, height - 0.2]))
        for i in range(4):
            bx = 15.0 + i * 30.0
            parts.append(chamfered_box(28.6, 2.0, height - 1.4, ch=0.55).translate([bx, 0.7, 0.0]))

    return union_all(parts)


def make_corrugated_sheet(x0, x1, y_face, z0, z1, pitch=6.5, amp=1.35, thick=3.2, seed=0):
    """High-res vertical corrugated iron sheet with realistic battle dents (0-deg overhang!)."""
    span = x1 - x0
    n_pts = max(36, int(span * 3.2))
    xs = np.linspace(x0, x1, n_pts)
    phase = seed * 0.7
    ys_front = y_face + amp * np.sin(2.0 * math.pi * (xs - x0) / pitch + phase)
    ys_back = ys_front + thick

    poly = [[float(xs[i]), float(ys_front[i])] for i in range(n_pts)]
    poly += [[float(xs[i]), float(ys_back[i])] for i in range(n_pts - 1, -1, -1)]
    cs = m3d.CrossSection([ensure_ccw(poly)])
    sheet = m3d.Manifold.extrude(cs, z1 - z0).translate([0.0, 0.0, z0])

    sheet = sheet.refine_to_length(2.6)
    rng = np.random.default_rng(seed + 500)
    dent_x = rng.uniform(x0 + span * 0.2, x1 - span * 0.2)
    dent_z = rng.uniform(z0 + (z1 - z0) * 0.25, z1 - (z1 - z0) * 0.25)
    dent_r = rng.uniform(7.0, 13.0)
    dent_d = rng.uniform(0.6, 1.2)
    dent2_x = rng.uniform(x0 + span * 0.2, x1 - span * 0.2)
    dent2_z = rng.uniform(z0 + (z1 - z0) * 0.25, z1 - (z1 - z0) * 0.25)

    def warp_dent(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        d2 = (p[:, 0] - dent_x) ** 2 + (p[:, 2] - dent_z) ** 2
        d2_b = (p[:, 0] - dent2_x) ** 2 + (p[:, 2] - dent2_z) ** 2
        dent = dent_d * np.exp(-d2 / (dent_r ** 2)) + 0.55 * np.exp(-d2_b / 28.0)
        rust = fbm3(p[:, 0] * 0.22, p[:, 1] * 0.22, p[:, 2] * 0.22, octaves=2, seed=seed + 91) * 0.14
        mask = smoothstep(z0 + 1.0, z0 + 5.0, p[:, 2])
        p[:, 1] += (dent + rust) * mask
        return p

    return sheet.warp_batch(warp_dent)


def make_timber_post(x, y, z0, z1, size=7.6, seed=0):
    """High-res square hewn vertical timber post with 45-deg chamfered top & wood grain."""
    h = z1 - z0
    post = chamfered_box(size, size, h, ch=0.9).refine_to_length(2.4)

    def grain(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        m = smoothstep(1.0, 4.0, p[:, 2]) * smoothstep(h, h - 2.0, p[:, 2])
        g = fbm3(p[:, 0] * 0.55, p[:, 1] * 0.55, p[:, 2] * 0.06, octaves=3, seed=seed)
        p[:, 0] += g * 0.34 * m
        p[:, 1] += g * 0.34 * m
        return p

    return post.warp_batch(grain).translate([x, y, z0])


def make_iron_cross(cx, cy, cz, height=20.0, width=12.5, thick=3.4, double_bar=True, root_ext=0.0):
    """
    Chunky FDM-printable Trench Crusade grimdark iron/pilgrim cross.
    All horizontal arms have strict <=38-deg upward gusset bevels -> ZERO overhangs!
    """
    parts = []
    shaft_prof = [
        [-thick * 0.60, -root_ext],
        [thick * 0.60, -root_ext],
        [thick * 0.45, height],
        [-thick * 0.45, height],
    ]
    parts.append(extrude_y(shaft_prof, thick, y0=-thick * 0.5))

    def add_bar(bar_z, bar_w, bar_h):
        half_w = bar_w * 0.5
        half_s = thick * 0.46
        drop = max(half_w - half_s, 1.0) * 1.28
        prof = [
            [-half_s, bar_z - drop],
            [half_s, bar_z - drop],
            [half_w, bar_z],
            [half_w, bar_z + bar_h],
            [-half_w, bar_z + bar_h],
            [-half_w, bar_z],
        ]
        parts.append(extrude_y(prof, thick * 0.92, y0=-thick * 0.46))

    add_bar(height * 0.56, width, thick * 0.85)
    if double_bar:
        add_bar(height * 0.78, width * 0.62, thick * 0.68)

    return union_all(parts).translate([cx, cy, cz])


def make_gothic_arch_prism(width, total_h, spring_h, depth):
    """High-res pointed Gothic lancet arch prism extruded along +Y (~62-deg pitch -> 0 overhangs!)."""
    hw = width * 0.5
    arch_h = total_h - spring_h
    c = (arch_h * arch_h - hw * hw) / (2.0 * hw)
    R = hw + c

    n_arc = 28
    pts = [[-hw, 0.0], [hw, 0.0]]
    a0 = 0.0
    a1 = math.atan2(arch_h, c)
    for i in range(n_arc + 1):
        a = a0 + (a1 - a0) * (i / n_arc)
        pts.append([-c + R * math.cos(a), spring_h + R * math.sin(a)])
    for i in range(1, n_arc + 1):
        a = a1 - (a1 - a0) * (i / n_arc)
        pts.append([c - R * math.cos(a), spring_h + R * math.sin(a)])

    return extrude_y(pts, depth, y0=0.0)


def trim_to_module(solid, x0=0.0, x1=LEN, y0=0.0, y1=Y_BERM_END + 2.0, z_max=100.0):
    bounds = box(x1 - x0, y1 - y0, z_max, x=x0, y=y0, z=0.0)
    return m3d.Manifold.batch_boolean([solid, bounds], m3d.OpType.Intersect)


def keep_main_shell(solid):
    comps = solid.decompose()
    if len(comps) <= 1:
        return solid
    vols = [c.volume() for c in comps]
    main_idx = int(np.argmax(vols))
    kept = [c for i, c in enumerate(comps) if i == main_idx or vols[i] > vols[main_idx] * 0.05]
    return union_all(kept)


def export_stl(manifold_obj, filename):
    manifold_obj = keep_main_shell(manifold_obj)
    status = manifold_obj.status()
    if str(status) != "Error.NoError" and "No error" not in str(status):
        raise RuntimeError(f"Manifold error on {filename}: {status}")
    mesh = manifold_obj.to_mesh()
    verts = np.array(mesh.vert_properties[:, :3], dtype=np.float64)
    faces = np.array(mesh.tri_verts, dtype=np.int64)
    tm = trimesh.Trimesh(vertices=verts, faces=faces, process=False)

    # Strip any microscopic enclosed negative-volume cavities
    shells = tm.split(only_watertight=False)
    if len(shells) > 1:
        outer = [s for s in shells if s.volume > 1.0]
        if outer:
            tm = trimesh.util.concatenate(outer) if len(outer) > 1 else outer[0]

    z_min = tm.bounds[0, 2]
    if abs(z_min) > 1e-6:
        tm.apply_translation([0.0, 0.0, -z_min])

    path = os.path.join(OUT_DIR, filename)
    tm.export(path)
    dims = tm.bounds[1] - tm.bounds[0]
    return {
        "file": filename,
        "path": path,
        "triangles": len(tm.faces),
        "vertices": len(tm.vertices),
        "watertight": bool(tm.is_watertight),
        "volume_cm3": float(tm.volume / 1000.0),
        "dims_mm": [round(float(d), 1) for d in dims],
        "z_min": round(float(tm.bounds[0, 2]), 4),
    }


# ===========================================================================
# PIECE 1: Corrugated Iron & Timber Posts Trench Wall
# ===========================================================================
def build_01_corrugated_iron_wall():
    parts = []
    # Structural wall core — top shelf spans Y=34..49 (15mm wide!) to fully cradle sandbags
    wall_prof = [
        [Y_STEP_END, 0.0],
        [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5],
        [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    parts.append(extrude_x(wall_prof, LEN, x0=0.0))

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=101, style="planks"))

    parts.append(make_earth_berm(
        LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5,
        seed=11, crater_center=(74.0, 67.0), crater_r=15.0
    ))
    berm_z = lambda x, y: max(0.0, (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 3.5))
    parts.extend(make_rubble_stones(10, LEN - 10, Y_WALL_OUT + 7, Y_BERM_END - 5, berm_z, count=14, seed=12))

    # 3 Overlapping corrugated iron panels along interior trench face
    panels = [
        (0.0, 42.0, Y_STEP_END - 1.1, 13.0, H_WALL + 0.1, 1),
        (39.0, 82.0, Y_STEP_END - 1.7, 13.0, H_WALL + 0.0, 2),
        (79.0, LEN, Y_STEP_END - 1.2, 13.0, H_WALL + 0.1, 3),
    ]
    for x0, x1, yf, z0, z1, sd in panels:
        parts.append(make_corrugated_sheet(x0, x1, yf, z0, z1, pitch=6.5, amp=1.35, thick=3.2, seed=sd))

    # Horizontal steel retaining straps with strict 37-deg bottom corbel (ZERO overhang!)
    for sz in [22.0, 38.5]:
        parts.append(corbel_plate_y(LEN - 0.8, 2.8, 3.0, LEN * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True))
        for rx in np.linspace(8.0, LEN - 8.0, 10):
            parts.append(make_rivet(0.95, 0.8).translate([rx, Y_STEP_END - 3.1, sz + 0.1]))

    # Heavy vertical timber bracing posts + 37-deg corbeled iron collar brackets
    post_xs = [6.5, 40.5, 80.5, 113.5]
    for i, px in enumerate(post_xs):
        parts.append(make_timber_post(px, Y_STEP_END - 2.4, H_STEP - 2.0, H_WALL + 2.4, size=7.4, seed=20 + i))
        for bz in [22.0, 38.5]:
            # Front corbeled iron bracket strap wrapping post cleanly (zero flat overhang!)
            parts.append(corbel_plate_y(8.8, 1.4, 3.4, px, Y_STEP_END - 6.0, bz - 1.6, face_neg_y=True))
            # Left/right vertical side flanges of collar
            for sx in [-4.0, 4.0]:
                parts.append(corbel_plate_y(1.2, 7.6, 3.4, px + sx, Y_STEP_END + 1.2, bz - 1.6, face_neg_y=True))
        # 42-deg timber knee brace resting cleanly on firestep
        brace_prof = [
            [Y_STEP_END - 12.5, H_STEP - 1.0],
            [Y_STEP_END - 4.0, H_STEP - 1.0],
            [Y_STEP_END - 4.0, H_STEP + 11.5],
            [Y_STEP_END - 12.5, H_STEP + 2.0],
        ]
        parts.append(extrude_x(brace_prof, 5.4, x0=px - 2.7))

    # Zero-overhang gravity-settled sandbag parapet seated completely inside wall crest + berm!
    # Wall top spans Y = 34.0..49.0 (center = 41.5), bag_w = 12.6 -> Y = 35.2..47.8 (100% supported!)
    parts.extend(make_sandbag_parapet(
        1.0, LEN - 1.0, y_center=Y_STEP_END + 7.5, z_base=H_WALL,
        courses=2, seed=105, bag_len=24.0, bag_w=12.6, bag_h=8.0, with_plinth=True
    ))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 80.0)


# ===========================================================================
# PIECE 2: Heavy Weathered Timber Planks & Vertical Log Posts Wall
# ===========================================================================
def build_02_heavy_timber_wall():
    parts = []
    wall_prof = [
        [Y_STEP_END, 0.0],
        [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5],
        [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    parts.append(extrude_x(wall_prof, LEN, x0=0.0))

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=202, style="planks"))

    parts.append(make_earth_berm(
        LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5,
        seed=22, crater_center=(42.0, 68.0), crater_r=14.0
    ))
    berm_z = lambda x, y: max(0.0, (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 3.5))
    parts.extend(make_rubble_stones(8, LEN - 8, Y_WALL_OUT + 6, Y_BERM_END - 5, berm_z, count=16, seed=23))

    # Stacked horizontal heavy rough-hewn timber beams (5 courses) — beveled ONLY at top/joints (0 overhang!)
    rng = np.random.default_rng(204)
    n_courses = 5
    course_h = (H_WALL - H_STEP + 1.5) / n_courses
    for c in range(n_courses):
        zc = H_STEP - 1.0 + c * course_h
        if c % 2 == 0:
            splits = [0.0, rng.uniform(54.0, 66.0), LEN]
        else:
            splits = [0.0, rng.uniform(32.0, 42.0), rng.uniform(80.0, 90.0), LEN]
        for j in range(len(splits) - 1):
            x0, x1 = splits[j], splits[j + 1]
            bl = (x1 - x0) - (0.6 if j > 0 else 0.0)
            cx = (x0 + x1) * 0.5
            # Slight progressive step or uniform depth with 38-deg bottom corbel on proud beams
            protrusion = 2.8 + rng.uniform(-0.35, 0.35)
            beam = corbel_plate_y(bl, protrusion, course_h - 0.35, cx, Y_STEP_END + 0.2, zc + 0.3,
                                  face_neg_y=True, top_bevel=0.95).refine_to_length(2.6)
            bseed = 300 + c * 41 + j * 17

            def hewn_grain(pts, _s=bseed):
                p = np.asarray(pts, dtype=np.float64).copy()
                g = fbm3(p[:, 0] * 0.05, p[:, 1] * 0.25, p[:, 2] * 0.42, octaves=3, seed=_s)
                p[:, 1] += g * 0.42
                return p

            parts.append(beam.warp_batch(hewn_grain))

    # Heavy vertical round/hewn log posts + 37-deg corbeled iron washers & bolts
    for i, px in enumerate([10.0, 43.0, 77.0, 110.0]):
        h_post = H_WALL + rng.uniform(1.5, 3.2) - (H_STEP - 2.0)
        log = m3d.Manifold.cylinder(h_post, 4.4, 3.9, 20).refine_to_length(2.4)
        lseed = 410 + i * 19

        def bark_warp(pts, _s=lseed):
            p = np.asarray(pts, dtype=np.float64).copy()
            g = fbm3(p[:, 0] * 0.45, p[:, 1] * 0.45, p[:, 2] * 0.08, octaves=3, seed=_s)
            m = smoothstep(1.0, 4.0, p[:, 2])
            p[:, 0] += g * 0.38 * m
            p[:, 1] += g * 0.38 * m
            return p

        parts.append(log.warp_batch(bark_warp).translate([px, Y_STEP_END - 3.2, H_STEP - 2.0]))

        for bz in [24.0, 38.0]:
            parts.append(corbel_plate_y(5.2, 1.4, 4.2, px, Y_STEP_END - 6.8, bz - 2.1, face_neg_y=True, top_bevel=0.7))
            parts.append(make_rivet(1.3, 1.1).translate([px, Y_STEP_END - 8.1, bz]))

    # Zero-overhang gravity-settled sandbag parapet
    parts.extend(make_sandbag_parapet(
        1.0, LEN - 1.0, y_center=Y_STEP_END + 7.5, z_base=H_WALL,
        courses=2, seed=215, bag_len=23.5, bag_w=12.6, bag_h=8.0, with_plinth=True
    ))

    # Trench Crusade Iron Pilgrim Cross rising proudly from a stone cairn on the outer berm
    cross_x, cross_y = 88.0, Y_WALL_OUT + 17.5
    cross = make_iron_cross(0.0, 0.0, 0.0, height=23.0, width=13.5, thick=3.6, double_bar=True, root_ext=14.0)
    cross = cross.rotate([5.0, -4.0, -12.0]).translate([cross_x, cross_y, 24.5])
    parts.append(cross)
    cairn_pts = [
        [cross_x - 8.5, cross_y - 7.0, 12.0], [cross_x + 8.5, cross_y - 7.0, 12.0],
        [cross_x - 8.0, cross_y + 8.0, 10.0], [cross_x + 8.0, cross_y + 8.0, 10.0],
        [cross_x - 4.5, cross_y - 3.5, 27.5], [cross_x + 4.5, cross_y - 3.5, 27.5],
        [cross_x - 4.0, cross_y + 4.5, 26.0], [cross_x + 4.0, cross_y + 4.5, 26.0],
    ]
    cairn = m3d.Manifold.hull_points(np.array(cairn_pts, dtype=np.float64)).refine_to_length(2.2)
    cairn = cairn.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                             np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                              fbm3(pts[:, 0]*0.2, pts[:, 1]*0.2, pts[:, 2]*0.2, 3, 298)*0.95]))
    parts.append(cairn)

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 85.0)


# ===========================================================================
# PIECE 3: Gothic Ecclesiastic Concrete & Iron Trench Wall
# ===========================================================================
def build_03_gothic_concrete_wall():
    parts = []
    cutters = []

    H_GOTHIC = 50.0
    wall_core = box(LEN, Y_WALL_OUT - Y_STEP_END + 3.0, H_GOTHIC, x=0.0, y=Y_STEP_END - 2.0, z=0.0)
    wall_core = weather_stone(wall_core, amp=0.35, freq=0.14, seed=303, max_edge=2.4, keep_x_ends=(0.0, LEN))

    # 3 Recessed Pointed Gothic Lancet Arch Alcoves (~62-deg arch pitch -> 0 overhangs!)
    arch_xs = [24.0, 60.0, 96.0]
    for idx, ax in enumerate(arch_xs):
        w_outer = 24.0 if idx == 1 else 20.0
        h_outer = 28.5 if idx == 1 else 25.5
        sp_h = 15.5 if idx == 1 else 14.0
        a1 = make_gothic_arch_prism(w_outer, h_outer, sp_h, depth=5.5)
        cutters.append(a1.translate([ax, Y_STEP_END - 3.5, H_STEP + 2.5]))
        a2 = make_gothic_arch_prism(w_outer - 5.0, h_outer - 3.2, sp_h - 0.5, depth=8.0)
        cutters.append(a2.translate([ax, Y_STEP_END - 3.5, H_STEP + 3.8]))

    # Horizontal 38-deg beveled masonry mortar grooves (dy=1.0, dz_top=1.35 -> 36.5 deg!)
    for mz in [21.0, 29.0, 37.0, 44.5]:
        v_prof = [[-1.5, mz], [0.0, mz - 1.0], [1.0, mz], [0.0, mz + 1.35]]
        cutters.append(extrude_x(v_prof, LEN - 4.0, x0=2.0).translate([0.0, Y_STEP_END - 1.8, 0.0]))

    wall_carved = diff_all(wall_core, cutters)
    parts.append(wall_carved)

    # Raised Trench Crusade Reliquary Cross inside central Gothic alcove
    parts.append(make_iron_cross(60.0, Y_STEP_END + 2.8, H_STEP + 5.5,
                                 height=19.5, width=10.5, thick=3.2, double_bar=True, root_ext=2.5))
    # Corbeled Gothic altar sill (37-deg underside bevel -> ZERO flat overhang!)
    parts.append(corbel_plate_y(24.0, 2.2, 2.6, 60.0, Y_STEP_END - 2.0, H_STEP + 1.2, face_neg_y=True, top_bevel=0.6))

    # Heavy riveted iron pilasters resting cleanly on firestep
    for px in [6.0, 42.0, 78.0, 114.0]:
        parts.append(chamfered_box(10.0, 6.2, 6.0, ch=0.9).translate([px, Y_STEP_END - 2.8, H_STEP - 1.0]))
        parts.append(chamfered_box(7.6, 5.2, H_GOTHIC - H_STEP + 1.5, ch=0.75).translate([px, Y_STEP_END - 2.4, H_STEP - 0.5]))
        # Corbeled vertical central flange rib (37-deg bottom bevel!)
        parts.append(corbel_plate_y(3.0, 1.4, H_GOTHIC - H_STEP - 3.5, px, Y_STEP_END - 4.5, H_STEP + 3.0, face_neg_y=True))
        for rz in [20.0, 28.0, 36.0, 44.0]:
            parts.append(make_rivet(0.9, 0.75).translate([px - 2.3, Y_STEP_END - 4.9, rz]))
            parts.append(make_rivet(0.9, 0.75).translate([px + 2.3, Y_STEP_END - 4.9, rz]))

    # Heavy 37-deg corbeled stone coping ledge (bevels smoothly on both front and rear!)
    coping_prof = [
        [Y_STEP_END - 2.0, H_GOTHIC - 3.6],
        [Y_WALL_OUT - 0.5, H_GOTHIC - 3.6],
        [Y_WALL_OUT + 1.8, H_GOTHIC - 0.5],
        [Y_WALL_OUT + 1.8, H_GOTHIC + 1.0],
        [Y_STEP_END - 3.6, H_GOTHIC + 1.0],
        [Y_STEP_END - 3.6, H_GOTHIC - 1.2],
    ]
    parts.append(extrude_x(coping_prof, LEN, x0=0.0))

    # 3 Heavy weathered beveled stone merlons (seated strictly inside coping footprint!)
    for idx_m, (x0, x1) in enumerate([(2.0, 34.0), (43.0, 77.0), (86.0, 118.0)]):
        mw = x1 - x0
        mx = (x0 + x1) * 0.5
        m_prof = [
            [Y_STEP_END - 2.4, H_GOTHIC - 0.5],
            [Y_WALL_OUT + 1.8, H_GOTHIC - 0.5],
            [Y_WALL_OUT + 1.0, H_GOTHIC + 7.5],
            [Y_STEP_END - 1.4, H_GOTHIC + 10.0],
            [Y_STEP_END - 2.4, H_GOTHIC + 9.0],
        ]
        merlon = weather_stone(extrude_x(m_prof, mw, x0=x0), amp=0.34, freq=0.16, seed=320 + idx_m, max_edge=2.4)
        parts.append(merlon)
        strap = chamfered_box(4.0, 14.0, 10.4, ch=0.6).translate([mx, Y_STEP_END + 4.8, H_GOTHIC - 0.2])
        parts.append(strap)

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=303, style="iron_concrete"))

    parts.append(make_earth_berm(
        LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5,
        seed=33, crater_center=(32.0, 68.0), crater_r=13.0
    ))
    berm_z = lambda x, y: max(0.0, (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 3.5))
    parts.extend(make_rubble_stones(8, LEN - 8, Y_WALL_OUT + 6, Y_BERM_END - 4, berm_z, count=18, seed=34))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 80.0)


# ===========================================================================
# PIECE 4: 90-Degree Corner / Elbow Trench Wall
# ===========================================================================
def build_04_corner_90deg():
    S = 110.0
    C0 = S - Y_BERM_END          # 28.0
    C_WALL_IN = C0 + Y_STEP_END  # 62.0
    C_WALL_OUT = C0 + Y_WALL_OUT # 74.0

    parts = []

    # 1. L-shaped Firestep base
    parts.append(box(C_WALL_IN + 2.0, Y_STEP_END + 2.0, H_STEP - 1.4, x=0.0, y=C0, z=0.0))
    parts.append(box(Y_STEP_END + 2.0, C_WALL_IN + 2.0, H_STEP - 1.4, x=C0, y=0.0, z=0.0))

    board_w = (Y_STEP_END - 3.0) / 3.0
    for row in range(3):
        off = C0 + 2.0 + row * (board_w + 0.5) + board_w * 0.5
        len_a = off + board_w * 0.42
        parts.append(chamfered_box(len_a - 0.6, board_w - 0.7, 2.2, ch=0.45).translate([len_a * 0.5 + 0.2, off, H_STEP - 2.1]))
        len_b = off - board_w * 0.55
        if len_b > 4.0:
            parts.append(chamfered_box(board_w - 0.7, len_b - 0.6, 2.2, ch=0.45).translate([off, len_b * 0.5 + 0.2, H_STEP - 2.1]))

    for rz in [2.6, 7.2, 11.2]:
        parts.append(corbel_plate_y(C0 - 0.4, 0.9, 3.0, C0 * 0.5, C0, rz - 1.4, face_neg_y=True, top_bevel=0.45))
        rb = corbel_plate_y(C0 - 0.4, 0.9, 3.0, C0 * 0.5, C0, rz - 1.4, face_neg_y=True, top_bevel=0.45)
        parts.append(rb.transform(np.array([
            [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, C0], [0.0, 0.0, 1.0, 0.0]
        ], dtype=np.float64)))
    for pos in [10.0, 24.0]:
        parts.append(m3d.Manifold.cylinder(H_STEP - 0.8, 2.0, 1.7, 8).translate([pos, C0 + 0.7, 0.0]))
        parts.append(m3d.Manifold.cylinder(H_STEP - 0.8, 2.0, 1.7, 8).translate([C0 + 0.7, pos, 0.0]))

    # 2. L-shaped structural wall core (15mm top shelf to cradle sandbags 100%)
    wall_prof_a = [
        [C_WALL_IN, 0.0], [C_WALL_OUT, 0.0],
        [C_WALL_OUT + 3.0, H_WALL - 3.5], [C_WALL_OUT + 3.0, H_WALL],
        [C_WALL_IN, H_WALL],
    ]
    parts.append(extrude_x(wall_prof_a, C_WALL_OUT + 3.0, x0=0.0))
    parts.append(extrude_x(wall_prof_a, C_WALL_OUT + 3.0, x0=0.0).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, C_WALL_OUT + 3.0], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)))

    # 3. Corrugated iron panels on both interior faces
    parts.append(make_corrugated_sheet(0.0, C_WALL_IN - 2.0, C_WALL_IN - 1.3, 13.0, H_WALL + 0.1,
                                       pitch=6.5, amp=1.35, thick=3.2, seed=41))
    sheet_b_raw = make_corrugated_sheet(0.0, C_WALL_IN - 2.0, 0.0, 13.0, H_WALL + 0.1,
                                        pitch=6.5, amp=1.35, thick=3.2, seed=42)
    parts.append(sheet_b_raw.transform(np.array([
        [0.0, 1.0, 0.0, C_WALL_IN - 1.3], [-1.0, 0.0, 0.0, C_WALL_IN - 2.0], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64)))

    # Strict 37-deg corbeled retaining straps on both arms
    for sz in [22.0, 38.5]:
        sa = corbel_plate_y(C_WALL_IN - 2.0, 2.8, 3.0, (C_WALL_IN - 2.0) * 0.5, C_WALL_IN - 0.3, sz - 1.4, face_neg_y=True)
        parts.append(sa)
        parts.append(sa.transform(np.array([
            [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, C_WALL_IN - 2.0], [0.0, 0.0, 1.0, 0.0]
        ], dtype=np.float64)))

    # Corner & leg timber posts
    parts.append(make_timber_post(C_WALL_IN - 2.0, C_WALL_IN - 2.0, H_STEP - 2.0, H_WALL + 2.8, size=8.6, seed=401))
    parts.append(make_timber_post(8.0, C_WALL_IN - 2.2, H_STEP - 2.0, H_WALL + 2.2, size=7.2, seed=402))
    parts.append(make_timber_post(C_WALL_IN - 2.2, 8.0, H_STEP - 2.0, H_WALL + 2.2, size=7.2, seed=403))
    parts.append(make_timber_post(36.0, C_WALL_IN - 2.2, H_STEP - 2.0, H_WALL + 2.2, size=7.2, seed=404))
    parts.append(make_timber_post(C_WALL_IN - 2.2, 36.0, H_STEP - 2.0, H_WALL + 2.2, size=7.2, seed=405))

    # 4. Outer L-shaped sloped earthwork berm + rubble stones
    berm_prof = [
        [C_WALL_OUT - 1.5, 0.0], [S, 0.0], [S, 3.2],
        [S - 8.0, 12.5], [S - 18.5, 25.0], [S - 28.0, 36.5],
        [C_WALL_OUT + 4.0, H_WALL - 1.5], [C_WALL_OUT - 1.5, H_WALL - 0.5],
    ]
    berm_a = extrude_x(berm_prof, C_WALL_OUT, x0=0.0)
    berm_b = extrude_x(berm_prof, C_WALL_OUT, x0=0.0).transform(np.array([
        [0.0, 1.0, 0.0, 0.0], [-1.0, 0.0, 0.0, C_WALL_OUT], [0.0, 0.0, 1.0, 0.0]
    ], dtype=np.float64))

    cone_pts = [
        [C_WALL_OUT - 1.5, C_WALL_OUT - 1.5, 0.0], [S, C_WALL_OUT - 1.5, 0.0],
        [C_WALL_OUT - 1.5, S, 0.0], [S - 4.0, S - 4.0, 0.0],
        [S, C_WALL_OUT - 1.5, 3.2], [C_WALL_OUT - 1.5, S, 3.2], [S - 5.0, S - 5.0, 2.5],
        [C_WALL_OUT - 1.5, C_WALL_OUT - 1.5, H_WALL - 0.5],
        [C_WALL_OUT + 4.0, C_WALL_OUT - 1.5, H_WALL - 1.5],
        [C_WALL_OUT - 1.5, C_WALL_OUT + 4.0, H_WALL - 1.5],
        [C_WALL_OUT + 2.5, C_WALL_OUT + 2.5, H_WALL - 2.5],
    ]
    corner_mound = m3d.Manifold.hull_points(np.array(cone_pts, dtype=np.float64))
    berm_combined = union_all([berm_a, berm_b, corner_mound]).refine_to_length(2.4)

    def warp_corner_mud(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        end_m = smoothstep(0.0, 8.0, x) * smoothstep(0.0, 8.0, y)
        bot_m = smoothstep(0.6, 4.5, z)
        out_m = smoothstep(C_WALL_OUT - 0.5, C_WALL_OUT + 4.0, np.maximum(x, y))
        mask = end_m * bot_m * out_m
        n = fbm3(x * 0.055, y * 0.055, z * 0.055, octaves=3, seed=44)
        n2 = fbm3(x * 0.16, y * 0.16, z * 0.16, octaves=2, seed=49)
        p[:, 2] += (n * 2.2 + n2 * 0.65) * mask
        p[:, 0] += n * 1.2 * mask * smoothstep(C_WALL_OUT, C_WALL_OUT + 8.0, x)
        p[:, 1] += n * 1.2 * mask * smoothstep(C_WALL_OUT, C_WALL_OUT + 8.0, y)
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(berm_combined.warp_batch(warp_corner_mud))

    c_berm_z_a = lambda x, y: max(0.0, (S - y) / (S - C_WALL_OUT) * (H_WALL - 4.0))
    c_berm_z_b = lambda x, y: max(0.0, (S - x) / (S - C_WALL_OUT) * (H_WALL - 4.0))
    parts.extend(make_rubble_stones(10, C_WALL_OUT - 4, C_WALL_OUT + 7, S - 6, c_berm_z_a, count=8, seed=46))
    parts.extend(make_rubble_stones(C_WALL_OUT + 7, S - 6, 10, C_WALL_OUT - 4, c_berm_z_b, count=8, seed=47))

    # 5. Zero-overhang wrapped sandbag parapet turning the 90-deg corner!
    parts.extend(make_sandbag_parapet(
        1.0, C_WALL_IN + 12.0, y_center=C_WALL_IN + 7.5, z_base=H_WALL,
        courses=2, seed=420, bag_len=23.0, bag_w=12.6, bag_h=7.8, with_plinth=True
    ))
    arm_b_bags = make_sandbag_parapet(
        1.0, C_WALL_IN + 2.0, y_center=0.0, z_base=H_WALL,
        courses=2, seed=430, bag_len=23.0, bag_w=12.6, bag_h=7.8, with_plinth=True
    )
    for b in arm_b_bags:
        parts.append(b.rotate([0.0, 0.0, 90.0]).translate([C_WALL_IN + 7.5, 0.0, 0.0]))

    # Corner keystone sandbags (base + upper) resting squarely on the corner wall intersection
    k0 = make_sandbag(18.0, 12.6, 7.8, seed=449).rotate([0.0, 0.0, -45.0])
    parts.append(k0.translate([C_WALL_IN + 7.5, C_WALL_IN + 7.5, H_WALL - 0.8]))
    k1 = make_sandbag(16.0, 10.4, 7.4, seed=450).rotate([0.0, 0.0, -45.0])
    parts.append(k1.translate([C_WALL_IN + 7.5, C_WALL_IN + 7.5, H_WALL + 3.2]))

    solid = union_all(parts)
    solid = trim_to_module(solid, 0.0, S, 0.0, S, 85.0)
    floor_cut = box(C0, C0, 90.0, x=-1.0, y=-1.0, z=-1.0)
    return diff_all(solid, [floor_cut])


# ===========================================================================
# PIECE 5: Fortified Firing Embrasure / Bunker Slit Wall (ZERO Overhangs!)
# ===========================================================================
def build_05_bunker_embrasure_wall():
    H_CAS = 64.0
    cutters = []

    # 1. Union base wall + raised casemate + outer berm FIRST so slits cut cleanly through!
    wall_prof = [
        [Y_STEP_END - 1.0, 0.0], [Y_WALL_OUT + 1.0, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.0], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END - 1.0, H_WALL],
    ]
    base_wall = extrude_x(wall_prof, LEN, x0=0.0)

    cas_prof = [
        [14.0, 0.0], [106.0, 0.0], [106.0, H_WALL],
        [92.0, H_CAS], [28.0, H_CAS], [14.0, H_WALL],
    ]
    casemate = extrude_y(cas_prof, (Y_WALL_OUT - Y_STEP_END) + 6.0, y0=Y_STEP_END - 2.5)
    roof_cut_prof = [
        [Y_STEP_END - 5.0, H_CAS + 1.0], [Y_WALL_OUT + 6.0, H_CAS - 4.0],
        [Y_WALL_OUT + 6.0, H_CAS + 15.0], [Y_STEP_END - 5.0, H_CAS + 15.0],
    ]
    casemate = diff_all(casemate, [extrude_x(roof_cut_prof, LEN, x0=0.0)])
    casemate = weather_stone(casemate, amp=0.36, freq=0.14, seed=505, max_edge=2.4)
    base_wall = weather_stone(base_wall, amp=0.30, freq=0.14, seed=506, max_edge=2.6, keep_x_ends=(0.0, LEN))

    berm = make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 1.0, seed=55)
    s_prof = [
        [24.0, 46.0], [36.0, 32.0], [84.0, 32.0], [96.0, 46.0],
        [96.0, 75.0], [24.0, 75.0],
    ]
    berm = diff_all(berm, [extrude_y(s_prof, 45.0, y0=Y_WALL_OUT + 2.0)])
    bunker_body = union_all([base_wall, casemate, berm])

    # 2. Carve TRUE THROUGH-WALL Twin-Bay Peaked <=40-deg Vaulted Firing Embrasures!
    for bay_x in [45.0, 75.0]:
        y_mid = Y_STEP_END + 5.5
        z_bot = 35.0
        z_sh_t = 38.5
        z_pk_t = 47.0

        def make_splay_half(y_inner, y_outer, w_in, w_out, zb_in, zb_out, sh_in, sh_out):
            def ring(y_val, w, zb, sh):
                hw = w * 0.5
                pk = sh + hw * 1.18
                return [
                    [bay_x - hw, y_val, zb],
                    [bay_x + hw, y_val, zb],
                    [bay_x + hw, y_val, sh],
                    [bay_x,      y_val, pk],
                    [bay_x - hw, y_val, sh],
                ]
            pts = ring(y_inner, w_in, zb_in, sh_in) + ring(y_outer, w_out, zb_out, sh_out)
            return m3d.Manifold.hull_points(np.array(pts, dtype=np.float64))

        cutters.append(make_splay_half(
            Y_STEP_END - 8.0, y_mid + 0.8,
            w_in=22.0, w_out=14.0,
            zb_in=z_bot - 3.0, zb_out=z_bot,
            sh_in=z_sh_t + 1.5, sh_out=z_sh_t,
        ))
        cutters.append(make_splay_half(
            y_mid - 0.8, Y_WALL_OUT + 20.0,
            w_in=14.0, w_out=25.0,
            zb_in=z_bot, zb_out=z_bot - 5.0,
            sh_in=z_sh_t, sh_out=z_sh_t + 1.5,
        ))

    # 38-deg beveled concrete masonry grooves
    for mz in [22.0, 29.5, 55.0]:
        v_prof = [[-1.4, mz], [0.0, mz - 1.0], [1.0, mz], [0.0, mz + 1.35]]
        cutters.append(extrude_x(v_prof, 84.0, x0=18.0).translate([0.0, Y_STEP_END - 2.4, 0.0]))

    bunker_carved = diff_all(bunker_body, cutters)
    parts = [bunker_carved]

    # 3. Corbeled Armored Steel Cheek Plates & Central Pier (ZERO flat overhang shelves!)
    parts.append(chamfered_box(7.2, 16.5, 22.0, ch=0.9).translate([60.0, Y_STEP_END + 5.5, 31.0]))

    for sx in [27.0, 93.0]:
        parts.append(corbel_plate_y(9.5, 1.8, 22.0, sx, Y_STEP_END - 2.4, 30.5, face_neg_y=True))
        for rz in [33.5, 39.5, 45.5, 49.5]:
            parts.append(make_rivet(0.95, 0.8).translate([sx - 2.8, Y_STEP_END - 4.2, rz]))
            parts.append(make_rivet(0.95, 0.8).translate([sx + 2.8, Y_STEP_END - 4.2, rz]))
        parts.append(corbel_plate_y(10.5, 2.0, 21.0, sx, Y_WALL_OUT + 3.2, 31.0, face_neg_y=False))

    # Strict 37-deg corbeled exterior armored visor brow (dy=4.0, dz=5.4 -> 36.5 deg!)
    brow_prof = [
        [Y_WALL_OUT + 2.5, 49.0], [Y_WALL_OUT + 6.5, 54.4],
        [Y_WALL_OUT + 6.5, 57.5], [Y_WALL_OUT + 1.5, 57.5],
    ]
    parts.append(extrude_x(brow_prof, 66.0, x0=27.0))

    # Trench Crusade iron cross relief emblem above central pier
    parts.append(make_iron_cross(60.0, Y_STEP_END - 3.0, 51.0, height=11.0, width=7.0, thick=2.4, double_bar=True))

    # Zero-overhang flanking sandbags on both shoulder wings
    parts.extend(make_sandbag_parapet(0.5, 21.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=510, bag_len=20.0, bag_w=12.4))
    parts.extend(make_sandbag_parapet(99.0, LEN - 0.5, Y_STEP_END + 7.5, H_WALL, courses=2, seed=520, bag_len=20.0, bag_w=12.4))

    parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=505, style="iron_concrete"))

    berm_z = lambda x, y: max(0.0, min(29.0 if 28 < x < 92 else 42.0,
                                       (Y_BERM_END - y) / (Y_BERM_END - Y_WALL_OUT) * (H_WALL - 4.0)))
    parts.extend(make_rubble_stones(8, LEN - 8, Y_WALL_OUT + 10, Y_BERM_END - 4, berm_z, count=14, seed=56))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 80.0)


# ===========================================================================
# PIECE 6: Artillery-Breached / Battle-Damaged Wall Section
# ===========================================================================
def build_06_breached_wall():
    intact_parts = []
    wall_prof = [
        [Y_STEP_END, 0.0], [Y_WALL_OUT, 0.0],
        [Y_WALL_OUT + 3.0, H_WALL - 3.5], [Y_WALL_OUT + 3.0, H_WALL],
        [Y_STEP_END, H_WALL],
    ]
    intact_parts.append(extrude_x(wall_prof, LEN, x0=0.0))
    intact_parts.append(make_firestep(LEN, Y_STEP_END, H_STEP, seed=601, style="planks"))
    intact_parts.append(make_earth_berm(LEN, Y_WALL_OUT - 1.5, Y_BERM_END, H_WALL - 0.5, seed=61))

    for x0, x1, yf, sd in [(0.0, 46.0, Y_STEP_END - 1.1, 61), (74.0, LEN, Y_STEP_END - 1.2, 62),
                           (42.0, 78.0, Y_STEP_END - 1.7, 63)]:
        intact_parts.append(make_corrugated_sheet(x0, x1, yf, 13.0, H_WALL + 0.1, seed=sd))
    for sz in [22.0, 38.5]:
        intact_parts.append(corbel_plate_y(LEN - 0.8, 2.8, 3.0, LEN * 0.5, Y_STEP_END - 0.3, sz - 1.4, face_neg_y=True))
    for i, px in enumerate([7.0, 34.0, 86.0, 113.0]):
        intact_parts.append(make_timber_post(px, Y_STEP_END - 2.4, H_STEP - 2.0, H_WALL + 2.4, size=7.4, seed=620 + i))

    intact_parts.extend(make_sandbag_parapet(0.5, 30.0, Y_STEP_END + 7.5, H_WALL, courses=2, seed=630, bag_w=12.4))
    intact_parts.extend(make_sandbag_parapet(90.0, LEN - 0.5, Y_STEP_END + 7.5, H_WALL, courses=2, seed=640, bag_w=12.4))

    wall = union_all(intact_parts)

    # Carve jagged artillery V-breach (kept strictly widening upward so ZERO undercut cliffs!)
    breach_prof = [
        [27.0, 66.0], [36.0, 36.0], [48.0, 20.0], [61.0, 17.0],
        [74.0, 21.0], [85.0, 37.0], [94.0, 66.0], [94.0, 76.0], [27.0, 76.0],
    ]
    cutter = extrude_y(breach_prof, Y_BERM_END + 14.0, y0=-6.0).refine_to_length(2.4)

    def jagged_blast(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        n = fbm3(p[:, 0] * 0.12, p[:, 1] * 0.08, p[:, 2] * 0.10, octaves=3, seed=666)
        p[:, 0] += n * 2.3
        p[:, 2] += n * 1.6
        return p

    blasted_wall = diff_all(wall, [cutter.warp_batch(jagged_blast)])

    # Climbable rubble & mud ramp spilling cleanly through the breach
    debris = [blasted_wall]
    ramp_pts = [
        [36.0, 4.0, 0.0], [84.0, 4.0, 0.0],
        [30.0, Y_BERM_END, 0.0], [90.0, Y_BERM_END, 0.0],
        [42.0, 24.0, 15.0], [78.0, 24.0, 15.0],
        [46.0, 42.0, 22.0], [74.0, 42.0, 22.5],
        [52.0, 56.0, 20.0], [68.0, 56.0, 19.5],
        [58.0, 38.0, 23.5],
    ]
    rubble_mound = m3d.Manifold.hull_points(np.array(ramp_pts, dtype=np.float64)).refine_to_length(2.2)

    def warp_rubble_mound(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        bm = smoothstep(0.6, 4.0, p[:, 2])
        n = fbm3(p[:, 0] * 0.12, p[:, 1] * 0.12, p[:, 2] * 0.12, octaves=3, seed=677)
        p[:, 2] += n * 2.3 * bm
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    debris.append(rubble_mound.warp_batch(warp_rubble_mound))

    # Spilled sandbags seated deeply into the rubble mound
    tumbled_bags = [
        (45.0, 38.0, 16.5, [0, 0, 25]),
        (74.0, 41.0, 17.0, [0, 0, -18]),
        (56.0, 22.0, 11.5, [0, 0, 42]),
        (66.0, 54.0, 12.5, [0, 0, -35]),
        (50.0, 58.0, 11.0, [0, 0, 15]),
    ]
    for idx, (bx, by, bz, rot) in enumerate(tumbled_bags):
        b = make_sandbag(19.5, 11.8, 7.6, seed=680 + idx).rotate(rot).translate([bx, by, bz])
        debris.append(b)
        skirt = m3d.Manifold.cylinder(10.0, 7.5, 5.2, 20).translate([bx, by, bz - 8.5])
        debris.append(skirt)

    # Half-buried broken timber beams lying flat/gently sloped on the rubble ramp
    broken_beams = [
        (48.0, 30.0, 15.0, [10, 10, 35], 20.0),
        (70.0, 48.0, 14.0, [-10, -10, -28], 20.0),
        (59.0, 14.0, 11.5, [0, 0, 72], 18.0),
    ]
    for idx_b, (bx, by, bz, rot, blen) in enumerate(broken_beams):
        bm = weather_wood(chamfered_box(blen, 5.0, 5.5, ch=0.7), amp=0.30, axis="x", seed=685 + idx_b, max_edge=2.4)
        debris.append(bm.rotate(rot).translate([bx, by, bz - 1.5]))

    rubble_z = lambda x, y: max(3.5, 20.0 - abs(y - 40.0) * 0.36 - abs(x - 60.0) * 0.22)
    debris.extend(make_rubble_stones(36, 84, 12, 72, rubble_z, count=20, seed=690, scale_range=(2.4, 5.0)))

    solid = union_all(debris)
    return trim_to_module(solid, 0.0, LEN, 0.0, Y_BERM_END + 1.5, 80.0)


# ===========================================================================
# PIECE 7: Modular Trench Duckboard Floor Tile (0.00% Overhangs!)
# ===========================================================================
def build_07_duckboard_floor():
    W, D = 120.0, 70.0
    parts = []

    mud = box(W, D, 3.8, x=0.0, y=0.0, z=0.0).refine_to_length(2.2)

    def warp_floor_mud(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        top_m = smoothstep(0.8, 3.2, p[:, 2])
        end_m = smoothstep(0.0, 4.0, p[:, 0]) * smoothstep(0.0, 4.0, W - p[:, 0])
        n = fbm3(p[:, 0] * 0.07, p[:, 1] * 0.09, p[:, 2] * 0.2, octaves=3, seed=701)
        n2 = fbm3(p[:, 0] * 0.22, p[:, 1] * 0.22, p[:, 2] * 0.2, octaves=2, seed=702)
        ridge = (np.exp(-((p[:, 1] - 5.5) / 5.5) ** 2) + np.exp(-((p[:, 1] - (D - 5.5)) / 5.5) ** 2)) * 1.3
        p[:, 2] += (n * 0.78 + n2 * 0.22 + ridge) * top_m * end_m
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(mud.warp_batch(warp_floor_mud))

    for ry in [18.0, D - 18.0]:
        parts.append(chamfered_box(W - 2.0, 5.4, 4.8, ch=0.5).translate([W * 0.5, ry, 0.0]))

    rng = np.random.default_rng(707)
    n_slats = 16
    pitch = (W - 4.0) / n_slats
    for i in range(n_slats):
        sx = 2.0 + (i + 0.5) * pitch
        if i == 10:
            s1 = weather_wood(chamfered_box(pitch - 1.5, 22.0, 3.6, ch=0.45), amp=0.28, axis="y", seed=740, max_edge=2.4)
            s2 = weather_wood(chamfered_box(pitch - 1.5, 21.0, 3.5, ch=0.45), amp=0.28, axis="y", seed=741, max_edge=2.4)
            parts.append(s1.rotate([0, 0, 5.0]).translate([sx - 0.3, 21.0, 2.7]))
            parts.append(s2.rotate([0, 0, -6.5]).translate([sx + 0.5, D - 21.5, 2.6]))
            continue
        slat_w = pitch - rng.uniform(1.3, 1.8)
        slat_l = (D - 18.0) + rng.uniform(-1.5, 1.5)
        slat = weather_wood(chamfered_box(slat_w, slat_l, 3.8, ch=0.45), amp=0.26, axis="y", seed=750 + i, max_edge=2.6)
        yaw = rng.uniform(-1.6, 1.6)
        slat = slat.rotate([0.0, 0.0, yaw]).translate([sx, D * 0.5 + rng.uniform(-0.8, 0.8), 2.6 + rng.uniform(-0.15, 0.15)])
        parts.append(slat)
        for ny in [18.0, D - 18.0]:
            parts.append(m3d.Manifold.cylinder(0.45, 0.75, 0.5, 12).translate([sx, ny, 6.3]))

    parts.extend(make_rubble_stones(6, W - 6, 3.5, 10.0, lambda x, y: 4.0, count=8, seed=710, scale_range=(1.8, 3.2), root_depth=4.0))
    parts.extend(make_rubble_stones(6, W - 6, D - 10.0, D - 3.5, lambda x, y: 4.0, count=8, seed=720, scale_range=(1.8, 3.2), root_depth=4.0))

    solid = union_all(parts)
    return trim_to_module(solid, 0.0, W, 0.0, D, 20.0)


# ===========================================================================
# PIECE 8: Standalone Sandbag & Iron-Stake Barricade (ZERO Overhangs!)
# ===========================================================================
def build_08_scatter_sandbag_barricade():
    """
    92 x 42 x 30 mm curved freestanding 3-course pyramidal sandbag barricade
    with chunky angled iron defense stakes (<=28 deg tilt) on a solid flat
    sculpted mud base — engineered for ZERO sandbag overhangs!
    """
    parts = []
    W, D = 92.0, 42.0

    # Solid curved crescent mud base (flat Z=0, bed > 25 cm2)
    base_pts = []
    n_arc = 44
    for i in range(n_arc + 1):
        t = -1.0 + 2.0 * (i / n_arc)
        x = W * 0.5 + t * 44.0
        y_mid = 20.0 + 6.5 * (1.0 - t * t)
        base_pts.append([x, y_mid - 14.5])
    for i in range(n_arc, -1, -1):
        t = -1.0 + 2.0 * (i / n_arc)
        x = W * 0.5 + t * 44.0
        y_mid = 20.0 + 6.5 * (1.0 - t * t)
        base_pts.append([x, y_mid + 14.5])

    base = m3d.Manifold.extrude(m3d.CrossSection([ensure_ccw(base_pts)]), 4.4).refine_to_length(2.2)

    def warp_sc_mud(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        tm = smoothstep(0.8, 3.6, p[:, 2])
        n = fbm3(p[:, 0] * 0.1, p[:, 1] * 0.1, p[:, 2] * 0.2, octaves=3, seed=801)
        p[:, 2] += n * 0.95 * tm
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    parts.append(base.warp_batch(warp_sc_mud))

    # Narrow internal bedding core strictly hidden inside the curved sandbag stack
    # so zero smooth walls peek out while preventing any gap bridging between courses
    core_slices = [
        (0.0, 0.72, 7.6),
        (7.5, 0.54, 6.2),
        (12.6, 0.28, 4.6),
    ]
    for idx_c in range(len(core_slices) - 1):
        z0, ts0, w0 = core_slices[idx_c]
        z1, ts1, w1 = core_slices[idx_c + 1]
        pts_3d = []
        for z_val, ts_v, hw_v in [(z0, ts0, w0 * 0.5), (z1, ts1, w1 * 0.5)]:
            for t in np.linspace(-ts_v, ts_v, 11):
                x = W * 0.5 + t * 41.0
                y = 20.0 + 6.5 * (1.0 - t * t)
                pts_3d.append([x, y - hw_v, z_val])
                pts_3d.append([x, y + hw_v, z_val])
        parts.append(m3d.Manifold.hull_points(np.array(pts_3d, dtype=np.float64)))

    # 3 Pyramidal staggered curved courses of ZERO-OVERHANG gravity-settled sandbags!
    rng = np.random.default_rng(808)
    course_specs = [
        # (n_bags, t_span, z_base, bag_len, bag_w, bag_h)
        (4, 0.72, 2.8, 24.5, 13.8, 8.2),
        (3, 0.48, 7.4, 23.0, 11.4, 7.8),
        (2, 0.22, 11.8, 21.5, 9.6, 7.4),
    ]
    for ci, (nb, t_span, zb, bl, bw, bh) in enumerate(course_specs):
        ts = np.linspace(-t_span, t_span, nb)
        for bi, t in enumerate(ts):
            x = W * 0.5 + t * 41.0
            y = 20.0 + 6.5 * (1.0 - t * t) + rng.uniform(-0.35, 0.35)
            ang = math.degrees(math.atan2(-13.0 * t, 41.0)) + rng.uniform(-2.5, 2.5)
            bag = make_sandbag(bl * rng.uniform(0.95, 1.04), bw, bh, seed=810 + ci * 30 + bi * 5)
            bag = bag.rotate([0.0, 0.0, ang]).translate([x, y, zb])
            parts.append(bag)

    # Front-flank reinforcing sandbags seated flat on the crescent mud base
    for side in [-1.0, 1.0]:
        fb = make_sandbag(18.0, 11.5, 7.4, seed=870 if side < 0 else 871)
        fb = fb.rotate([0.0, 0.0, -side * 28.0]).translate([W * 0.5 + side * 25.0, 27.5, 2.8])
        parts.append(fb)

    # Chunky angled iron defense stakes (<=28 deg tilt -> well under 45 deg!)
    stakes = [
        (21.0, 25.0, 0.0, [-22.0, -14.0, 10.0], 28.0),
        (46.0, 28.0, 0.0, [-26.0, 4.0, -8.0], 30.0),
        (71.0, 25.0, 0.0, [-21.0, 14.0, -12.0], 28.0),
    ]
    for sx, sy, sz, rot, sh in stakes:
        post = chamfered_box(4.6, 4.6, sh, ch=0.7)
        tip = m3d.Manifold.cylinder(4.2, 2.8, 0.5, 4).rotate([0, 0, 45]).translate([0, 0, sh - 0.5])
        parts.append(union_all([post, tip]).rotate(rot).translate([sx, sy, sz]))

    parts.extend(make_rubble_stones(14, W - 14, 13.0, 32.0, lambda x, y: 4.2, count=10, seed=890,
                                    scale_range=(1.8, 3.2), root_depth=4.5))

    solid = union_all(parts)
    return trim_to_module(solid, -5.0, W + 5.0, -5.0, D + 8.0, 50.0)


# ===========================================================================
# Helper Primitives for No-Man's-Land Scatter (Pieces 09-14)
# ===========================================================================

def make_organic_pad(rx, ry, height=4.0, n_pts=64, seed=900, wobble=0.10):
    """High-res flat-bottomed organic irregular mud base centered at (0, 0), Z=0..height."""
    n_pts = max(n_pts, 64)
    rng = np.random.default_rng(seed)
    ph1, ph2, ph3 = rng.uniform(0, 2 * math.pi, 3)
    pts = []
    for i in range(n_pts):
        th = 2.0 * math.pi * (i / n_pts)
        r_mod = 1.0 + wobble * (0.55 * math.sin(3 * th + ph1) + 0.30 * math.cos(5 * th + ph2) + 0.15 * math.sin(7 * th + ph3))
        pts.append([rx * r_mod * math.cos(th), ry * r_mod * math.sin(th)])
    bot = m3d.Manifold.extrude(m3d.CrossSection([ensure_ccw(pts)]), height * 0.45)
    top_pts = [[x * 0.93, y * 0.93] for x, y in pts]
    top = m3d.Manifold.extrude(m3d.CrossSection([ensure_ccw(top_pts)]), height * 0.55).translate([0.0, 0.0, height * 0.45])
    pad = m3d.Manifold.batch_hull([bot, top]).refine_to_length(2.2)

    def warp_pad(v):
        p = np.asarray(v, dtype=np.float64).copy()
        tm = smoothstep(0.8, height * 0.85, p[:, 2])
        n = fbm3(p[:, 0] * 0.09, p[:, 1] * 0.09, p[:, 2] * 0.2, octaves=3, seed=seed)
        n2 = fbm3(p[:, 0] * 0.26, p[:, 1] * 0.26, p[:, 2] * 0.25, octaves=2, seed=seed + 19)
        p[:, 2] += (n * 0.88 + n2 * 0.22) * tm
        p[:, 2] = np.maximum(0.0, p[:, 2])
        return p

    return pad.warp_batch(warp_pad)


def make_ammo_crate(lx=34.0, ly=21.0, lz=14.0):
    """
    High-res support-free WWI wooden ammunition crate centered in XY, Z=0..lz.
    Features wood-grained panels, 38-deg beveled plank grooves, corner battens,
    raised lid, riveted iron corner brackets, and corbeled latch clasps!
    """
    body = weather_wood(chamfered_box(lx, ly, lz, ch=0.6), amp=0.22, axis="x", seed=int(lx * 7 + ly * 3), max_edge=2.8)
    cutters = []
    for zf in [0.34, 0.68]:
        gz = lz * zf
        v_prof = [[-1.2, gz], [0.0, gz - 0.85], [0.9, gz], [0.0, gz + 1.15]]
        cutters.append(extrude_x(v_prof, lx + 2.0, x0=-lx * 0.5 - 1.0).translate([0.0, -ly * 0.5 + 0.1, 0.0]))
        v_prof_r = [[-0.9, gz], [0.0, gz - 0.85], [1.2, gz], [0.0, gz + 1.15]]
        cutters.append(extrude_x(v_prof_r, lx + 2.0, x0=-lx * 0.5 - 1.0).translate([0.0, ly * 0.5 - 0.1, 0.0]))
    crate = diff_all(body, cutters)

    parts = [crate]
    bw = 3.2
    for sx in [-1.0, 1.0]:
        for sy in [-1.0, 1.0]:
            parts.append(chamfered_box(bw, bw, lz - 0.2, ch=0.45).translate([
                sx * (lx * 0.5 - bw * 0.35), sy * (ly * 0.5 - bw * 0.35), 0.0
            ]))
    lid = weather_wood(chamfered_box(lx, ly, 2.2, ch=0.55), amp=0.20, axis="x", seed=int(lx * 11), max_edge=2.8)
    parts.append(lid.translate([0.0, 0.0, lz - 2.2]))
    for tx in [-lx * 0.32, lx * 0.32]:
        parts.append(chamfered_box(3.4, ly - 0.4, 1.2, ch=0.35).translate([tx, 0.0, lz - 0.4]))
        for ry in [-ly * 0.36, ly * 0.36]:
            parts.append(m3d.Manifold.cylinder(0.5, 0.75, 0.45, 12).translate([tx, ry, lz + 0.7]))
    for cx in [-lx * 0.22, lx * 0.22]:
        parts.append(corbel_plate_y(2.6, 1.1, 4.2, cx, -ly * 0.5, lz - 5.2, face_neg_y=True, top_bevel=0.4))
        parts.append(corbel_plate_y(2.6, 1.1, 4.2, cx, ly * 0.5, lz - 5.2, face_neg_y=False, top_bevel=0.4))

    return union_all(parts)


def make_standing_shell(radius=5.0, height=23.0, segs=32):
    """High-res upright WWI heavy artillery shell (0-deg overhang!) centered in XY, Z=0..height."""
    pts = [
        [0.0, 0.0],
        [radius * 1.10, 0.0],
        [radius * 1.10, 1.6],
        [radius * 1.00, 2.3],
        [radius * 1.00, height * 0.18],
        [radius * 1.08, height * 0.21],
        [radius * 1.08, height * 0.27],
        [radius * 1.01, height * 0.29],
        [radius * 1.08, height * 0.32],
        [radius * 1.08, height * 0.37],
        [radius * 1.00, height * 0.40],
        [radius * 1.00, height * 0.60],
        [radius * 0.93, height * 0.68],
        [radius * 0.80, height * 0.76],
        [radius * 0.62, height * 0.84],
        [radius * 0.42, height * 0.91],
        [radius * 0.25, height * 0.95],
        [radius * 0.22, height * 0.97],
        [radius * 0.12, height],
        [0.0, height],
    ]
    layers = []
    for i in range(1, len(pts) - 1):
        r0, z0 = pts[i]
        r1, z1 = pts[i + 1]
        if z1 > z0 + 1e-4:
            layers.append(m3d.Manifold.cylinder(z1 - z0 + 0.05, max(r0, 0.2), max(r1, 0.2), segs).translate([0, 0, z0]))
    return union_all(layers)


def make_horizontal_shell(radius=5.2, length=31.0):
    """
    High-res support-free horizontal artillery shell oriented along +X, centered in X,
    resting flat at Z=0..2*radius with smooth 21-point circular arc & ogive curve!
    """
    def shell_ring(x_val, r):
        pts = []
        y_bot = r * 0.55
        z_floor = 0.0
        pts.append([x_val, -y_bot, z_floor])
        pts.append([x_val, y_bot, z_floor])
        for deg in np.linspace(-10.0, 190.0, 21):
            rad = math.radians(deg)
            pts.append([x_val, r * math.cos(rad), max(0.0, radius + r * math.sin(rad))])
        return pts

    stations = [
        (-length * 0.50, radius * 1.06),
        (-length * 0.44, radius * 1.06),
        (-length * 0.41, radius * 0.98),
        (-length * 0.24, radius * 0.98),
        (-length * 0.21, radius * 1.07),
        (-length * 0.12, radius * 1.07),
        (-length * 0.09, radius * 0.98),
        (length * 0.14,  radius * 0.98),
        (length * 0.23,  radius * 0.90),
        (length * 0.32,  radius * 0.76),
        (length * 0.40,  radius * 0.56),
        (length * 0.46,  radius * 0.34),
        (length * 0.50,  radius * 0.18),
    ]
    segs = []
    for i in range(len(stations) - 1):
        p0 = shell_ring(stations[i][0], stations[i][1])
        p1 = shell_ring(stations[i + 1][0], stations[i + 1][1])
        segs.append(m3d.Manifold.hull_points(np.array(p0 + p1, dtype=np.float64)))
    return union_all(segs)


# ===========================================================================
# PIECE 9: Artillery Shell Crater & Muddy Blast Pit
# ===========================================================================
def build_09_shell_crater():
    """
    115 x 105 x 19 mm high-res asymmetric No-Man's-Land shell crater with a flat
    playable inner mud basin (~58 mm diameter for 25-40 mm bases), jagged
    churned-earth blast rim, radial blast striations, weathered broken timbers,
    fractured boulders, and a 32-seg dud shell tail.
    """
    R_OUT = 55.0
    disk = m3d.Manifold.cylinder(10.0, R_OUT, R_OUT, 72).refine_to_length(2.0)

    def sculpt_crater(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        x, y, z = p[:, 0], p[:, 1], p[:, 2]
        x_s = x * 1.04
        y_s = y * 0.95
        r = np.sqrt(x_s * x_s + y_s * y_s + 1e-9)
        th = np.arctan2(y_s, x_s)

        edge_wob = 1.0 + 0.08 * np.sin(3 * th + 0.6) + 0.05 * np.cos(5 * th - 1.1) + 0.03 * np.sin(7 * th)
        r_eff = r / edge_wob
        p[:, 0] = x_s * edge_wob
        p[:, 1] = y_s * edge_wob

        is_top = smoothstep(1.0, 8.5, z)
        rim_gauss = np.exp(-((r_eff - 37.0) / 10.2) ** 2)
        rim_var = 0.78 + 0.34 * np.sin(2 * th - 0.5) + 0.22 * np.cos(4 * th + 1.2)
        apron = 2.6 + 13.5 * rim_gauss * np.clip(rim_var, 0.55, 1.28)
        outer_fade = 1.0 - 0.55 * smoothstep(45.0, R_OUT, r_eff)

        # Radial blast ejecta furrows + 3-octave clods + fine mud grit
        blast_striations = (np.sin(14.0 * th + 0.4 * r_eff * 0.1) * 0.55 + np.cos(23.0 * th) * 0.35) * rim_gauss
        n_clod = fbm3(p[:, 0] * 0.075, p[:, 1] * 0.075, np.zeros_like(x), octaves=3, seed=901)
        n_fine = fbm3(p[:, 0] * 0.22, p[:, 1] * 0.22, np.ones_like(x), octaves=3, seed=902)
        basin_calm = 0.22 + 0.78 * smoothstep(20.0, 34.0, r_eff)
        target_z = apron * outer_fade + (n_clod * 2.4 + n_fine * 0.95 + blast_striations * 1.15) * basin_calm

        # Strictly monotonic linear Z-scaling from Z=0..10 -> Z=0..target_z (100% watertight, 0 self-intersections!)
        z_frac = np.clip(z / 10.0, 0.0, 1.0)
        p[:, 2] = z_frac * np.maximum(1.8, target_z)
        return p

    crater = disk.warp_batch(sculpt_crater)
    parts = [crater]

    planks = [
        (33.0, -14.0, 6.2, [10, -12, 28], 21.0, 6.0),
        (-31.0, 18.0, 5.8, [-10, 10, -34], 20.0, 5.6),
        (10.0, 35.0, 6.4, [12, 6, 76], 18.0, 5.2),
    ]
    for idx_p, (px, py, pz, rot, pl, pw) in enumerate(planks):
        pk = weather_wood(chamfered_box(pl, pw, 7.2, ch=0.55), amp=0.30, axis="x", seed=940 + idx_p, max_edge=2.4)
        parts.append(pk.rotate(rot).translate([px, py, pz - 3.5]))

    dud = make_standing_shell(radius=4.8, height=22.0, segs=32).rotate([18.0, -12.0, 35.0]).translate([-28.0, -25.0, 3.0])
    parts.append(dud)

    crater_z = lambda x, y: 2.8 + 12.0 * math.exp(-((math.hypot(x, y) - 37.0) / 11.0) ** 2)
    parts.extend(make_rubble_stones(-46, 46, -44, 44, crater_z, count=18, seed=909,
                                    scale_range=(2.0, 4.2), root_depth=5.5))

    solid = union_all(parts)
    return trim_to_module(solid, -65.0, 65.0, -60.0, 60.0, 40.0)


# ===========================================================================
# PIECE 10: Barbed-Wire Spool Posts & Cheval-de-Frise Entanglement
# ===========================================================================
def build_10_barbed_wire_entanglement():
    """
    112 x 46 x 25 mm high-res No-Man's-Land wire obstacle: sculpted mud strip,
    3 chunky X-crossed iron knife-rest posts (<=28 deg tilt), wood-grained
    cheval-de-frise spine with bristling iron spikes, and 2 smooth 32-seg
    coiled cable wire spools seated on the mud flanks.
    """
    parts = []
    parts.append(make_organic_pad(55.0, 22.5, height=4.2, n_pts=64, seed=1001, wobble=0.07))

    ridge_pts = [
        [-44.0, -10.0, 0.0], [44.0, -10.0, 0.0],
        [-44.0,  10.0, 0.0], [44.0,  10.0, 0.0],
        [-38.0, -4.5, 9.2],  [38.0, -4.5, 9.2],
        [-38.0,  4.5, 9.2],  [38.0,  4.5, 9.2],
    ]
    ridge = m3d.Manifold.hull_points(np.array(ridge_pts, dtype=np.float64)).refine_to_length(2.2)
    ridge = ridge.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                             np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                              fbm3(pts[:, 0]*0.12, pts[:, 1]*0.15, pts[:, 2]*0.15, 3, 1002)*1.05 * smoothstep(1.0, 4.0, pts[:, 2])]))
    parts.append(ridge)

    spine = weather_wood(chamfered_box(82.0, 6.2, 5.2, ch=0.75), amp=0.28, axis="x", seed=1005, max_edge=2.4)
    parts.append(spine.translate([0.0, 0.0, 6.8]))

    for idx, x_pos in enumerate([-32.0, 0.0, 32.0]):
        for side in [-1.0, 1.0]:
            post = chamfered_box(4.6, 4.6, 26.5, ch=0.65)
            tip = m3d.Manifold.cylinder(4.0, 2.8, 0.5, 4).rotate([0, 0, 45]).translate([0, 0, 26.0])
            hook = corbel_plate_y(4.8, 1.4, 2.2, 0.0, -2.1, 16.5, face_neg_y=True)
            leg = union_all([post, tip, hook])
            leg = leg.rotate([side * 27.0, 0.0, (idx - 1) * 5.0])
            leg = leg.translate([x_pos, -side * 5.2, 0.0])
            parts.append(leg)
        parts.append(chamfered_box(7.2, 8.0, 6.4, ch=0.9).translate([x_pos, 0.0, 7.2]))

    for sx in [-16.0, 16.0]:
        for side in [-1.0, 1.0]:
            spike = chamfered_box(3.8, 3.8, 17.5, ch=0.5)
            tip = m3d.Manifold.cylinder(3.5, 2.3, 0.4, 4).rotate([0, 0, 45]).translate([0, 0, 17.0])
            parts.append(union_all([spike, tip]).rotate([side * 24.0, side * 10.0, 0.0]).translate([sx, side * 2.5, 6.0]))

    # 2 High-res 32-seg Half-Buried Upright Wooden Barbed-Wire Spools with 37-deg beveled coil ridges!
    for sx, sy, rot_z in [(-39.0, -7.0, 18.0), (39.0, 7.0, -24.0)]:
        f_bot = m3d.Manifold.cylinder(4.8, 7.6, 7.4, 32).translate([0, 0, 0.0])
        coils = [m3d.Manifold.cylinder(8.2, 5.3, 5.3, 32).translate([0, 0, 4.4])]
        for cz in [4.9, 6.2, 7.5, 8.8]:
            # 37-deg bottom flare (dr=0.55 over dz=0.75 -> 36 deg!) + crisp top taper
            coils.append(m3d.Manifold.cylinder(0.75, 5.3, 5.85, 32).translate([0, 0, cz]))
            coils.append(m3d.Manifold.cylinder(0.45, 5.85, 5.35, 32).translate([0, 0, cz + 0.72]))
        coils.append(m3d.Manifold.cylinder(3.0, 5.4, 7.5, 32).translate([0, 0, 9.8]))
        coils.append(m3d.Manifold.cylinder(2.0, 7.5, 7.1, 32).translate([0, 0, 12.7]))
        coils.append(m3d.Manifold.cylinder(0.8, 2.4, 2.2, 20).translate([0, 0, 14.5]))
        spool = union_all([f_bot] + coils).rotate([0, 0, rot_z]).translate([sx, sy, 0.0])
        parts.append(spool)

    parts.extend(make_rubble_stones(-46, 46, -15, 15, lambda x, y: 4.0, count=12, seed=1010,
                                    scale_range=(1.8, 3.2), root_depth=4.2))

    solid = union_all(parts)
    return trim_to_module(solid, -62.0, 62.0, -28.0, 28.0, 40.0)


# ===========================================================================
# PIECE 11: Trench Supply & Ammunition Crate Stack (Objective / Cover)
# ===========================================================================
def build_11_ammo_crates_supply():
    """
    76 x 58 x 30 mm high-res stacked wooden ammo crates on a wood-grained pallet
    skid, accompanied by a detailed X-stamped jerrycan and 32-seg artillery shells.
    """
    parts = []
    parts.append(make_organic_pad(38.0, 28.5, height=4.2, n_pts=64, seed=1101, wobble=0.06))

    parts.append(chamfered_box(58.0, 41.0, 5.4, ch=0.6).translate([-1.0, 0.0, 0.0]))
    for idx_s, sx in enumerate(np.linspace(-25.0, 23.0, 7)):
        slat = weather_wood(chamfered_box(6.4, 40.5, 6.2, ch=0.45), amp=0.22, axis="y", seed=1120 + idx_s, max_edge=2.6)
        parts.append(slat.translate([sx, 0.0, 0.0]))

    crate_a = make_ammo_crate(36.0, 22.0, 14.0).rotate([0, 0, 4.0]).translate([-6.0, -7.5, 5.0])
    parts.append(crate_a)

    crate_b = make_ammo_crate(30.0, 19.0, 12.5).rotate([0, 0, -8.0]).translate([5.5, 10.2, 5.0])
    parts.append(crate_b)

    crate_c = make_ammo_crate(24.0, 15.5, 11.2).rotate([0, 0, -6.0]).translate([-6.2, -7.2, 18.2])
    parts.append(crate_c)

    # Detailed WWI Fuel/Water Jerrycan with embossed side X-stamping ribs & 24-seg spout!
    j_body = chamfered_box(13.0, 8.2, 14.8, ch=0.9)
    j_ribs = []
    for side_y in [-4.0, 4.0]:
        for ang_x in [-35.0, 35.0]:
            j_ribs.append(chamfered_box(8.5, 1.0, 1.3, ch=0.3).rotate([0, ang_x, 0]).translate([0.0, side_y, 7.6]))
    j_top = chamfered_box(11.0, 6.2, 2.8, ch=0.7).translate([0.0, 0.0, 14.2])
    j_handle = chamfered_box(6.5, 2.2, 2.2, ch=0.4).translate([-1.8, 0.0, 16.2])
    j_cap = m3d.Manifold.cylinder(2.6, 2.0, 1.7, 24).translate([3.4, 0.0, 16.5])
    jerry = union_all([j_body, j_top, j_handle, j_cap] + j_ribs).rotate([0, 0, 14.0]).translate([20.5, -10.0, 5.0])
    parts.append(jerry)

    parts.append(make_standing_shell(radius=4.2, height=20.0, segs=32).translate([-23.5, 11.0, 4.8]))
    parts.append(make_standing_shell(radius=4.2, height=20.0, segs=32).translate([-14.5, 14.5, 4.8]))

    parts.extend(make_rubble_stones(-32, 32, -23, 23, lambda x, y: 3.8, count=10, seed=1111,
                                    scale_range=(1.8, 3.0), root_depth=4.0))

    solid = union_all(parts)
    return trim_to_module(solid, -44.0, 44.0, -34.0, 34.0, 45.0)


# ===========================================================================
# PIECE 12: No-Man's-Land Pilgrim Grave Crosses & Shrine Cairn
# ===========================================================================
def build_12_grave_crosses_cairn():
    """
    84 x 58 x 49 mm high-res grimdark Trench Crusade battlefield grave mound:
    sculpted rocky mud cairn, weathered stone plinth, tall central Patriarchal
    iron cross, two tilted battlefield crosses, high-res sandbag, and a smooth
    36-seg Brodie trench helmet resting on a memorial stake.
    """
    parts = []
    parts.append(make_organic_pad(41.5, 28.5, height=4.4, n_pts=64, seed=1201, wobble=0.08))

    mound = m3d.Manifold.cylinder(11.5, 31.0, 16.0, 40).refine_to_length(2.2).translate([0.0, 2.0, 2.5])

    def warp_cairn(pts):
        p = np.asarray(pts, dtype=np.float64).copy()
        tm = smoothstep(3.0, 12.0, p[:, 2])
        n = fbm3(p[:, 0] * 0.08, p[:, 1] * 0.09, p[:, 2] * 0.12, octaves=3, seed=1202)
        n2 = fbm3(p[:, 0] * 0.24, p[:, 1] * 0.24, p[:, 2] * 0.24, octaves=2, seed=1203)
        p[:, 0] *= 1.12
        p[:, 1] *= 0.78
        p[:, 2] += (n * 2.2 + n2 * 0.45) * tm
        return p

    parts.append(mound.warp_batch(warp_cairn))
    parts.append(weather_stone(chamfered_box(18.0, 12.0, 6.5, ch=0.9), amp=0.35, seed=1204, max_edge=2.2).translate([0.0, -8.0, 7.5]))

    main_cross = make_iron_cross(0.0, 2.0, 12.0, height=37.0, width=18.5, thick=4.4, double_bar=True, root_ext=10.0)
    parts.append(main_cross)
    parts.append(weather_stone(chamfered_box(11.0, 9.5, 7.5, ch=1.1), amp=0.32, seed=1205, max_edge=2.2).translate([0.0, 2.0, 10.5]))

    left_cross = make_iron_cross(0.0, 0.0, 0.0, height=25.0, width=13.0, thick=3.6, double_bar=False, root_ext=10.0)
    left_cross = left_cross.rotate([4.0, -11.0, 12.0]).translate([-21.5, 4.5, 7.5])
    parts.append(left_cross)

    right_cross = make_iron_cross(0.0, 0.0, 0.0, height=22.0, width=11.5, thick=3.4, double_bar=False, root_ext=10.0)
    right_cross = right_cross.rotate([-5.0, 13.0, -15.0]).translate([20.5, 6.0, 7.0])
    parts.append(right_cross)

    bag = make_sandbag(21.0, 11.5, 7.4, seed=1210).rotate([0, 0, -18.0]).translate([-16.0, -13.0, 3.2])
    parts.append(bag)

    # Smooth 36-seg Brodie Trench Helmet on memorial stake (0 overhangs!)
    stake = m3d.Manifold.cylinder(11.0, 2.6, 2.2, 16).translate([15.5, -11.5, 3.0])
    brim_corbel = m3d.Manifold.cylinder(4.8, 2.2, 6.6, 36).translate([15.5, -11.5, 11.0])
    brim_lip = m3d.Manifold.cylinder(1.0, 6.6, 6.4, 36).translate([15.5, -11.5, 15.6])
    dome = make_sandbag(10.6, 10.6, 5.0, seed=1220).translate([15.5, -11.5, 16.0])
    parts.extend([stake, brim_corbel, brim_lip, dome])

    cairn_z = lambda x, y: max(3.5, 13.5 - math.hypot(x * 0.85, (y - 2.0) * 1.2) * 0.32)
    parts.extend(make_rubble_stones(-32, 32, -20, 20, cairn_z, count=18, seed=1230,
                                    scale_range=(2.2, 4.4), root_depth=5.5))

    solid = union_all(parts)
    return trim_to_module(solid, -48.0, 48.0, -34.0, 34.0, 60.0)


# ===========================================================================
# PIECE 13: Artillery Shell Stack & Powder Casing Pile
# ===========================================================================
def build_13_artillery_shell_pile():
    """
    78 x 60 x 26 mm high-res heavy howitzer ordnance dump: 3-2-1 pyramid stack
    of 6 smooth horizontal artillery shells nestled between wood-grained timber
    rack chocks, plus 3 standing 32-seg brass shells and a weathered fuse box.
    """
    parts = []
    parts.append(make_organic_pad(39.0, 29.5, height=4.2, n_pts=64, seed=1301, wobble=0.06))

    parts.append(chamfered_box(39.0, 41.0, 5.6, ch=0.5).translate([-6.0, 0.0, 0.0]))
    for idx_s, sy in enumerate(np.linspace(-16.0, 16.0, 5)):
        slat = weather_wood(chamfered_box(38.0, 6.2, 6.2, ch=0.4), amp=0.22, axis="x", seed=1340 + idx_s, max_edge=2.6)
        parts.append(slat.translate([-6.0, sy, 0.0]))

    for side in [-1.0, 1.0]:
        chock_prof = [
            [side * 19.5, 4.5],
            [side * 14.0, 4.5],
            [side * 16.5, 11.2],
            [side * 19.5, 11.2],
        ]
        parts.append(weather_wood(extrude_x(chock_prof, 32.0, x0=-22.0), amp=0.22, axis="x", seed=1350 if side < 0 else 1351, max_edge=2.6))

    R = 5.2
    L = 33.0
    for y_sh in [-10.6, 0.0, 10.6]:
        parts.append(make_horizontal_shell(radius=R, length=L).translate([-6.0, y_sh, 5.6]))
    parts.append(chamfered_box(L - 3.0, 14.0, R * 1.45, ch=0.8).translate([-6.2, 0.0, 5.6]))
    for y_sh in [-5.3, 5.3]:
        parts.append(make_horizontal_shell(radius=R, length=L - 1.5).translate([-6.2, y_sh, 5.6 + R * 1.38]))
    parts.append(chamfered_box(L - 5.0, 6.0, R * 1.45, ch=0.8).translate([-6.5, 0.0, 5.6 + R * 1.38]))
    parts.append(make_horizontal_shell(radius=R, length=L - 3.0).translate([-6.5, 0.0, 5.6 + R * 2.74]))

    parts.append(make_standing_shell(radius=5.0, height=25.0, segs=32).translate([22.5, -11.0, 3.2]))
    parts.append(make_standing_shell(radius=5.0, height=25.0, segs=32).translate([28.5, -2.5, 3.2]))
    parts.append(make_standing_shell(radius=4.6, height=21.5, segs=32).translate([19.0, 1.5, 3.2]))

    parts.append(make_ammo_crate(17.0, 13.0, 9.5).rotate([0, 0, -14.0]).translate([21.5, 13.5, 3.2]))

    parts.extend(make_rubble_stones(-33, 33, -24, 24, lambda x, y: 3.8, count=10, seed=1313,
                                    scale_range=(1.8, 3.2), root_depth=4.0))

    solid = union_all(parts)
    return trim_to_module(solid, -44.0, 44.0, -34.0, 34.0, 40.0)


# ===========================================================================
# PIECE 14: Shattered Wayside Shrine / Ruined Gothic Pillar
# ===========================================================================
def build_14_ruined_shrine_pillar():
    """
    70 x 66 x 56 mm high-res No-Man's-Land scatter cover: chipped weathered
    Gothic octagonal plinth supporting a shell-shattered shrine corner pillar
    with a smooth pointed lancet niche, raised Trench Crusade cross, votive
    candles, riveted iron corner strap, and fractured fallen masonry rubble.
    """
    parts = []
    parts.append(make_organic_pad(35.0, 32.5, height=4.0, n_pts=64, seed=1401, wobble=0.07))

    # Stepped Chipped Gothic Stone Foundation Plinth (octagonal chamfered steps)
    parts.append(weather_stone(chamfered_box(50.0, 46.0, 6.2, ch=3.5), amp=0.38, freq=0.15, seed=1402, max_edge=2.2).translate([0.0, 0.0, 2.4]))
    parts.append(weather_stone(chamfered_box(40.0, 36.0, 5.4, ch=2.8), amp=0.36, freq=0.15, seed=1403, max_edge=2.2).translate([0.0, 1.0, 7.8]))

    # L-Shaped Ruined Gothic Shrine Wall & Buttress Pier rising from Z=12..56 mm
    shrine_wall = union_all([
        box(32.0, 13.0, 44.0, x=-16.0, y=-2.0, z=12.0),
        box(12.0, 22.0, 40.0, x=-16.0, y=-10.0, z=12.0),
        box(10.0, 17.0, 32.0, x=6.0, y=-5.0, z=12.0),
    ])
    shrine_wall = weather_stone(shrine_wall, amp=0.40, freq=0.14, seed=1404, max_edge=2.2)

    ruin_cut_prof = [
        [-22.0, 58.0],
        [-8.0,  55.0],
        [4.0,   46.0],
        [14.0,  34.0],
        [24.0,  28.0],
        [24.0,  72.0],
        [-22.0, 72.0],
    ]
    ruin_cutter = extrude_y(ruin_cut_prof, 44.0, y0=-22.0).refine_to_length(2.2)
    ruin_cutter = ruin_cutter.warp_batch(lambda pts: np.asarray(pts, dtype=np.float64) +
                                         np.column_stack([np.zeros(len(pts)), np.zeros(len(pts)),
                                                          fbm3(pts[:, 0]*0.16, pts[:, 1]*0.16, pts[:, 2]*0.16, 3, 1405)*2.1]))

    cutters = [ruin_cutter]
    cutters.append(make_gothic_arch_prism(16.0, 24.5, 13.0, depth=6.0).translate([1.0, -4.5, 15.5]))
    cutters.append(make_gothic_arch_prism(12.0, 21.5, 12.0, depth=8.5).translate([1.0, -4.5, 16.5]))

    for mz in [20.0, 27.5, 35.0, 42.5]:
        v_prof = [[-1.5, mz], [0.0, mz - 0.9], [1.0, mz], [0.0, mz + 1.3]]
        cutters.append(extrude_x(v_prof, 38.0, x0=-19.0).translate([0.0, -2.0, 0.0]))

    shrine_carved = diff_all(shrine_wall, cutters)
    parts.append(shrine_carved)

    parts.append(make_iron_cross(1.0, 2.2, 17.5, height=17.5, width=9.2, thick=2.8, double_bar=True, root_ext=2.5))
    parts.append(corbel_plate_y(16.5, 2.4, 2.5, 1.0, -2.0, 14.5, face_neg_y=True, top_bevel=0.5))

    # Melted-wax votive pillar candles tucked beside the wayside shrine niche!
    parts.append(make_candle(height=9.2, radius=1.9, segs=24, seed=1420).translate([-7.5, -12.5, 12.6]))
    parts.append(make_candle(height=6.8, radius=1.7, segs=24, seed=1421).translate([-3.8, -14.2, 12.6]))

    parts.append(chamfered_box(6.4, 5.2, 39.0, ch=0.7).translate([-13.5, -9.8, 12.0]))
    for rz in [18.0, 26.0, 34.0, 42.0]:
        parts.append(make_rivet(0.9, 0.75).translate([-13.5, -12.3, rz]))

    fallen_blk = weather_stone(chamfered_box(16.0, 11.0, 8.2, ch=0.9), amp=0.40, seed=1430, max_edge=2.0).rotate([0, 0, 24.0]).translate([11.0, -14.5, 7.2])
    parts.append(fallen_blk)
    parts.append(weather_stone(chamfered_box(11.0, 8.5, 6.2, ch=0.8), amp=0.38, seed=1431, max_edge=2.0).rotate([0, 0, -32.0]).translate([-8.0, -17.0, 5.2]))

    plinth_z = lambda x, y: 8.5 if (abs(x) < 20 and abs(y) < 18) else 3.8
    parts.extend(make_rubble_stones(-30, 30, -26, 26, plinth_z, count=16, seed=1414,
                                    scale_range=(2.0, 4.2), root_depth=5.0))

    solid = union_all(parts)
    return trim_to_module(solid, -40.0, 40.0, -38.0, 38.0, 65.0)


# ===========================================================================
# Main Driver
# ===========================================================================
def main():
    builders = [
        ("01_wall_corrugated_iron.stl", build_01_corrugated_iron_wall),
        ("02_wall_heavy_timber.stl", build_02_heavy_timber_wall),
        ("03_wall_gothic_concrete.stl", build_03_gothic_concrete_wall),
        ("04_corner_90deg_corrugated.stl", build_04_corner_90deg),
        ("05_bunker_embrasure_wall.stl", build_05_bunker_embrasure_wall),
        ("06_wall_breached_damaged.stl", build_06_breached_wall),
        ("07_duckboard_floor_tile.stl", build_07_duckboard_floor),
        ("08_scatter_sandbag_barricade.stl", build_08_scatter_sandbag_barricade),
        ("09_scatter_shell_crater.stl", build_09_shell_crater),
        ("10_scatter_barbed_wire_entanglement.stl", build_10_barbed_wire_entanglement),
        ("11_scatter_ammo_crates_supply.stl", build_11_ammo_crates_supply),
        ("12_scatter_grave_crosses_cairn.stl", build_12_grave_crosses_cairn),
        ("13_scatter_artillery_shell_pile.stl", build_13_artillery_shell_pile),
        ("14_scatter_ruined_shrine_pillar.stl", build_14_ruined_shrine_pillar),
    ]

    results = []
    t_total = time.time()
    for fname, fn in builders:
        t0 = time.time()
        print(f"Building {fname} ...", flush=True)
        solid = fn()
        info = export_stl(solid, fname)
        dt = time.time() - t0
        info["elapsed_s"] = round(dt, 2)
        results.append(info)
        print(
            f"  OK  {fname:40s} | tris={info['triangles']:7d} | "
            f"dims={info['dims_mm']} mm | vol={info['volume_cm3']:5.1f} cm3 | "
            f"watertight={info['watertight']} | {dt:.1f}s",
            flush=True,
        )

    zip_path = os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip")
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for info in results:
            zf.write(info["path"], arcname=info["file"])

    print(f"\nAll {len(results)} STLs generated in {time.time() - t_total:.1f}s!")
    print(f"ZIP bundle: {zip_path} ({os.path.getsize(zip_path) / (1024*1024):.2f} MB)")


if __name__ == "__main__":
    main()

