#!/usr/bin/env python3
"""
FDM Printability Auditor + Studio-Shaded Z-Buffer STL Renderer
==============================================================
1. Checks every STL for:
   - Watertight manifold status & consistent outward normals
   - Connected component count (flags any floating / disconnected shells!)
   - Flat bed contact area at Z <= 0.1 mm
   - Steep overhang analysis (faces with normal.z < -cos(48 deg) above Z=1mm)
2. Renders high-resolution, properly Z-buffered Phong-shaded multi-angle
   previews for visual inspection and user showcase.
"""

import glob
import math
import os
import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(BASE_DIR, "stl")
PREVIEW_DIR = os.path.join(BASE_DIR, "previews")
os.makedirs(PREVIEW_DIR, exist_ok=True)


def audit_stl(path):
    mesh = trimesh.load(path, force="mesh")
    components = mesh.split(only_watertight=False)
    n_comp = len(components)

    # Check bed contact area (triangles whose centroid z <= 0.15 and normal.z < -0.95)
    normals = mesh.face_normals
    areas = mesh.area_faces
    centroids = mesh.triangles_center
    bed_mask = (centroids[:, 2] <= 0.2) & (normals[:, 2] < -0.95)
    bed_area_cm2 = float(areas[bed_mask].sum() / 100.0)

    # Overhang check: faces ABOVE Z=1.0mm pointing downward steeper than 50 deg from vertical
    # Vertical wall has nz = 0; 45-deg overhang has nz = -sin(45) = -0.707;
    # 52-deg overhang has nz = -sin(52) = -0.788 (typically where FDM needs support).
    ov_mask = (centroids[:, 2] > 1.2) & (normals[:, 2] < -0.788)
    ov_area_mm2 = float(areas[ov_mask].sum())
    total_area_mm2 = float(areas.sum())
    ov_pct = 100.0 * ov_area_mm2 / max(total_area_mm2, 1.0)

    # Severe overhangs (>65 deg, nz < -0.906)
    sev_mask = (centroids[:, 2] > 1.2) & (normals[:, 2] < -0.906)
    sev_area_mm2 = float(areas[sev_mask].sum())

    return {
        "name": os.path.basename(path),
        "tris": len(mesh.faces),
        "watertight": bool(mesh.is_watertight),
        "winding_ok": bool(mesh.is_winding_consistent),
        "components": n_comp,
        "bed_area_cm2": round(bed_area_cm2, 1),
        "overhang_52_mm2": round(ov_area_mm2, 1),
        "overhang_52_pct": round(ov_pct, 2),
        "severe_65_mm2": round(sev_area_mm2, 1),
        "bounds": mesh.bounds,
        "mesh": mesh,
    }


def render_mesh_view(mesh, azim_deg, elev_deg, img_w=640, img_h=460,
                     base_rgb=(176, 168, 152), bg_rgb=(28, 30, 34)):
    """
    Fast vectorized NumPy Z-buffer rasterizer with 3-point studio lighting +
    subtle height/slope shading so FDM terrain details pop cleanly.
    """
    verts = np.asarray(mesh.vertices, dtype=np.float64)
    faces = np.asarray(mesh.faces, dtype=np.int64)
    fnorm = np.asarray(mesh.face_normals, dtype=np.float64)

    # Center model around bounding-box center
    center = 0.5 * (mesh.bounds[0] + mesh.bounds[1])
    v = verts - center

    # Camera basis from azimuth (around Z) and elevation
    az = math.radians(azim_deg)
    el = math.radians(elev_deg)
    # Camera looks from dir_cam toward origin
    cam_dir = np.array([
        math.cos(el) * math.cos(az),
        math.cos(el) * math.sin(az),
        math.sin(el),
    ], dtype=np.float64)
    up = np.array([0.0, 0.0, 1.0], dtype=np.float64)
    right = np.cross(up, cam_dir)
    right /= np.linalg.norm(right) + 1e-12
    cam_up = np.cross(cam_dir, right)

    # Orthographic projection in camera space
    px = v @ right
    py = v @ cam_up
    pz = v @ cam_dir  # larger pz = closer to camera

    # Back-face culling in camera space (only triangles facing camera)
    facing = (fnorm @ cam_dir) > -0.05
    f_vis = faces[facing]
    n_vis = fnorm[facing]

    # Fit bounding projection to viewport with margin
    min_x, max_x = px.min(), px.max()
    min_y, max_y = py.min(), py.max()
    span_x = max(max_x - min_x, 1.0)
    span_y = max(max_y - min_y, 1.0)
    scale = min((img_w * 0.86) / span_x, (img_h * 0.84) / span_y)
    cx_p = 0.5 * (min_x + max_x)
    cy_p = 0.5 * (min_y + max_y)

    sx = (px - cx_p) * scale + img_w * 0.5
    sy = img_h * 0.5 - (py - cy_p) * scale  # Y down in image coords

    # 3-point studio lighting (key + warm fill + cool rim + subtle vertical AO)
    l_key = cam_dir * 0.65 + right * 0.52 + cam_up * 0.55
    l_key /= np.linalg.norm(l_key)
    l_fill = cam_dir * 0.45 - right * 0.72 + cam_up * 0.30
    l_fill /= np.linalg.norm(l_fill)
    l_rim = -cam_dir * 0.2 + cam_up * 0.85 - right * 0.3
    l_rim /= np.linalg.norm(l_rim)

    nd_key = np.clip(n_vis @ l_key, 0.0, 1.0)
    nd_fill = np.clip(n_vis @ l_fill, 0.0, 1.0)
    nd_rim = np.clip(n_vis @ l_rim, 0.0, 1.0)

    # Subtle ambient occlusion proxy from triangle height (darker near ground crevices)
    tri_z = verts[f_vis][:, :, 2].mean(axis=1)
    z_norm = np.clip((tri_z - mesh.bounds[0, 2]) / max(mesh.bounds[1, 2] - mesh.bounds[0, 2], 1.0), 0.0, 1.0)
    ao = 0.78 + 0.22 * (z_norm ** 0.5)

    # Combine warm/cool studio light into per-face RGB
    br, bg, bb = [c / 255.0 for c in base_rgb]
    amb = 0.22
    r = (amb + 0.74 * nd_key + 0.20 * nd_fill + 0.14 * nd_rim) * br * ao
    g = (amb + 0.72 * nd_key + 0.19 * nd_fill + 0.16 * nd_rim) * bg * ao
    b = (amb + 0.67 * nd_key + 0.22 * nd_fill + 0.22 * nd_rim) * bb * ao
    face_cols = np.clip(np.stack([r, g, b], axis=1) * 255.0, 0, 255).astype(np.uint8)

    # Rasterize triangles via Painter's sort + exact per-pixel Z-buffer
    # Gather screen triangle coordinates
    x0, y0, z0 = sx[f_vis[:, 0]], sy[f_vis[:, 0]], pz[f_vis[:, 0]]
    x1, y1, z1 = sx[f_vis[:, 1]], sy[f_vis[:, 1]], pz[f_vis[:, 1]]
    x2, y2, z2 = sx[f_vis[:, 2]], sy[f_vis[:, 2]], pz[f_vis[:, 2]]

    # Screen bounding boxes
    bx0 = np.maximum(0, np.floor(np.minimum(np.minimum(x0, x1), x2)).astype(np.int32))
    bx1 = np.minimum(img_w - 1, np.ceil(np.maximum(np.maximum(x0, x1), x2)).astype(np.int32))
    by0 = np.maximum(0, np.floor(np.minimum(np.minimum(y0, y1), y2)).astype(np.int32))
    by1 = np.minimum(img_h - 1, np.ceil(np.maximum(np.maximum(y0, y1), y2)).astype(np.int32))

    # Signed area twice (screen space)
    denom = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
    valid = (np.abs(denom) > 1e-4) & (bx1 >= bx0) & (by1 >= by0)

    zbuf = np.full((img_h, img_w), -1e12, dtype=np.float32)
    img = np.zeros((img_h, img_w, 3), dtype=np.uint8)
    # Subtle vertical studio gradient background
    grad = np.linspace(0.85, 1.15, img_h)[:, None, None]
    img[:] = np.clip(np.array(bg_rgb, dtype=np.float32)[None, None, :] * grad, 0, 255).astype(np.uint8)

    idxs = np.nonzero(valid)[0]
    # Fast vectorized path for tiny <=2x2 px triangles (huge speedup on 30k-60k tri meshes!)
    bw = bx1[idxs] - bx0[idxs]
    bh = by1[idxs] - by0[idxs]
    tiny_mask = (bw <= 1) & (bh <= 1)
    tiny_idxs = idxs[tiny_mask]
    big_idxs = idxs[~tiny_mask]

    if len(tiny_idxs) > 0:
        cx_t = np.clip(np.round((x0[tiny_idxs] + x1[tiny_idxs] + x2[tiny_idxs]) / 3.0).astype(np.int32), 0, img_w - 1)
        cy_t = np.clip(np.round((y0[tiny_idxs] + y1[tiny_idxs] + y2[tiny_idxs]) / 3.0).astype(np.int32), 0, img_h - 1)
        cz_t = ((z0[tiny_idxs] + z1[tiny_idxs] + z2[tiny_idxs]) / 3.0).astype(np.float32)
        order = np.argsort(cz_t)  # Painter's back-to-front order so closer overwrites farther!
        cx_t = cx_t[order]
        cy_t = cy_t[order]
        cz_t = cz_t[order]
        cols_t = face_cols[tiny_idxs[order]]
        # Write back-to-front directly into zbuf & img
        zbuf[cy_t, cx_t] = np.maximum(zbuf[cy_t, cx_t], cz_t)
        img[cy_t, cx_t] = cols_t

    for i in big_idxs:
        ix0, ix1, iy0, iy1 = int(bx0[i]), int(bx1[i]), int(by0[i]), int(by1[i])
        inv_d = 1.0 / denom[i]
        xs = np.arange(ix0, ix1 + 1, dtype=np.float64)[None, :] + 0.5
        ys = np.arange(iy0, iy1 + 1, dtype=np.float64)[:, None] + 0.5

        w0 = ((y1[i] - y2[i]) * (xs - x2[i]) + (x2[i] - x1[i]) * (ys - y2[i])) * inv_d
        w1 = ((y2[i] - y0[i]) * (xs - x2[i]) + (x0[i] - x2[i]) * (ys - y2[i])) * inv_d
        w2 = 1.0 - w0 - w1

        inside = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
        if not np.any(inside):
            continue

        z_interp = (w0 * z0[i] + w1 * z1[i] + w2 * z2[i]).astype(np.float32)
        sub_z = zbuf[iy0:iy1 + 1, ix0:ix1 + 1]
        closer = inside & (z_interp > sub_z)
        if np.any(closer):
            sub_z[closer] = z_interp[closer]
            img[iy0:iy1 + 1, ix0:ix1 + 1][closer] = face_cols[i]

    return Image.fromarray(img, mode="RGB")


_TINTS = [
    (182, 174, 160),
    (186, 170, 148),
    (174, 176, 180),
    (182, 174, 160),
    (170, 174, 178),
    (184, 170, 154),
    (182, 168, 148),
    (188, 178, 156),
]


def _audit_and_render_one(args):
    idx, path = args
    w_view, h_view, pad = 500, 360, 16
    a = audit_stl(path)
    mesh = a.pop("mesh")
    tint = _TINTS[idx % len(_TINTS)]
    name = a["name"]
    if "abbey" in name or "farm" in name:
        az_front, el_front, az_rear, el_rear = -63.0, 21.0, 115.0, 38.0
    elif "forest" in name:
        elevation = 42.0 if "clearing" in name else 21.0
        az_front, el_front, az_rear, el_rear = -110.0, elevation, 55.0, elevation+8
    elif "corner" in name:
        az_front, el_front, az_rear, el_rear = -135.0, 32.0, 45.0, 32.0
    elif "duckboard" in name or "crater" in name or "mud_sump" in name or "blight_pool" in name:
        az_front, el_front, az_rear, el_rear = -125.0, 46.0, 55.0, 38.0
    elif "barbed_wire" in name or "shell_pile" in name or "ammo" in name or "bridge" in name:
        az_front, el_front, az_rear, el_rear = -118.0, 32.0, 58.0, 30.0
    else:
        az_front, el_front, az_rear, el_rear = -122.0, 26.0, 52.0, 26.0

    img_front = render_mesh_view(mesh, az_front, el_front, w_view, h_view, base_rgb=tint)
    img_rear = render_mesh_view(mesh, az_rear, el_rear, w_view, h_view, base_rgb=tint)

    pair = Image.new("RGB", (w_view * 2 + pad, h_view), (20, 22, 26))
    pair.paste(img_front, (0, 0))
    pair.paste(img_rear, (w_view + pad, 0))
    pair_path = os.path.join(PREVIEW_DIR, name.replace(".stl", ".png"))
    pair.save(pair_path)
    a["pair_path"] = pair_path
    return a


def make_contact_sheet(audits, out_path, title="Trench Crusade — Modular FDM Terrain Kit"):
    """Build a crisp 2-column visual sheet showing Front (Trench) + Rear (No-Man's-Land) per piece."""
    w_view, h_view = 500, 360
    pad = 16
    header_h = 56
    label_h = 34
    cols = 2
    rows = len(audits)

    canvas_w = pad + cols * (w_view + pad)
    canvas_h = header_h + rows * (h_view + label_h + pad) + pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), (20, 22, 26))
    draw = ImageDraw.Draw(canvas)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 14)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except Exception:
        font_title = font_lbl = font_sub = ImageFont.load_default()

    draw.text((pad, 15), title, fill=(235, 228, 212), font=font_title)

    for idx, a in enumerate(audits):
        y_top = header_h + idx * (h_view + label_h + pad)
        pair = Image.open(a["pair_path"])
        img_front = pair.crop((0, 0, w_view, h_view))
        img_rear = pair.crop((w_view + pad, 0, w_view * 2 + pad, h_view))

        x_l = pad
        x_r = pad + w_view + pad
        canvas.paste(img_front, (x_l, y_top + label_h))
        canvas.paste(img_rear, (x_r, y_top + label_h))

        dims = a["bounds"][1] - a["bounds"][0]
        header_txt = (
            f"{a['name']}   |   {dims[0]:.0f} x {dims[1]:.0f} x {dims[2]:.0f} mm   |   "
            f"{a['tris']:,} tris   |   WT: {'YES' if a['watertight'] else 'NO'}   |   "
            f"Shells: {a['components']}   |   OV>52°: {a['overhang_52_pct']:.2f}%"
        )
        draw.text((x_l, y_top + 8), header_txt, fill=(238, 224, 194), font=font_lbl)
        use_front_rear_labels = any(tag in a["name"] for tag in ("scatter", "objective", "forest", "abbey", "farm"))
        lbl_l = "Front 3/4 View" if use_front_rear_labels else "Trench Interior View"
        lbl_r = "Rear 3/4 View" if use_front_rear_labels else "No-Man's-Land Exterior View"
        draw.text((x_l + 8, y_top + label_h + 8), lbl_l, fill=(210, 214, 220), font=font_sub)
        draw.text((x_r + 8, y_top + label_h + 8), lbl_r, fill=(210, 214, 220), font=font_sub)

    canvas.save(out_path)
    print(f"Saved contact sheet: {out_path}")


def render_diorama_assembly(stl_dir, out_path):
    """Assemble all 14 modular STLs into a tabletop Trench Crusade battlefield diorama!"""
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    m_corner = load("04_corner_90deg_corrugated.stl")
    m_corr   = load("01_wall_corrugated_iron.stl")
    m_bunker = load("05_bunker_embrasure_wall.stl")
    m_gothic = load("03_wall_gothic_concrete.stl")
    m_timber = load("02_wall_heavy_timber.stl")
    m_breach = load("06_wall_breached_damaged.stl")
    m_duck1  = load("07_duckboard_floor_tile.stl")
    m_duck2  = load("07_duckboard_floor_tile.stl")
    m_barric = load("08_scatter_sandbag_barricade.stl")

    m_bunker.apply_translation([-120.0, 28.0, 0.0])
    m_corr.apply_translation([-240.0, 28.0, 0.0])
    m_breach.apply_translation([-360.0, 28.0, 0.0])

    rot_m90 = trimesh.transformations.rotation_matrix(-math.pi * 0.5, [0, 0, 1])
    m_gothic.apply_transform(rot_m90)
    m_gothic.apply_translation([28.0, 0.0, 0.0])

    m_timber.apply_transform(rot_m90)
    m_timber.apply_translation([28.0, -120.0, 0.0])

    m_duck1.apply_translation([-120.0, -44.0, 0.0])
    m_duck2.apply_translation([-240.0, -44.0, 0.0])

    m_barric.apply_transform(trimesh.transformations.rotation_matrix(math.radians(155), [0, 0, 1]))
    m_barric.apply_translation([-110.0, -110.0, 0.0])

    meshes = [m_corner, m_bunker, m_corr, m_breach, m_gothic, m_timber, m_duck1, m_duck2, m_barric]

    scatter_placements = [
        ("09_scatter_shell_crater.stl",            -255.0, -162.0,  20.0),
        ("10_scatter_barbed_wire_entanglement.stl",-142.0, -215.0,  15.0),
        ("11_scatter_ammo_crates_supply.stl",       -35.0, -108.0, -18.0),
        ("12_scatter_grave_crosses_cairn.stl",      -42.0, -205.0, -25.0),
        ("13_scatter_artillery_shell_pile.stl",     -25.0,  -45.0,  90.0),
        ("14_scatter_ruined_shrine_pillar.stl",    -342.0, -102.0, -35.0),
    ]
    for fn, tx, ty, rot_deg in scatter_placements:
        p = os.path.join(stl_dir, fn)
        if os.path.exists(p):
            sm = trimesh.load(p, force="mesh")
            sm.apply_transform(trimesh.transformations.rotation_matrix(math.radians(rot_deg), [0, 0, 1]))
            sm.apply_translation([tx, ty, 0.0])
            meshes.append(sm)

    scene_mesh = trimesh.util.concatenate(meshes)

    img_a = render_mesh_view(scene_mesh, azim_deg=-132.0, elev_deg=35.0, img_w=960, img_h=620,
                             base_rgb=(184, 175, 158), bg_rgb=(22, 24, 28))
    draw = ImageDraw.Draw(img_a)
    try:
        font_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        font_t = font_s = ImageFont.load_default()
    draw.text((20, 16), "Trench Crusade FDM Kit — High-Poly Modular Battlefield Assembly", fill=(240, 228, 200), font=font_t)
    draw.text((20, 44), "High-Polygon Sculpted Walls, Corner, Bunker & Breach + Duckboards, Shell Crater, Wire Posts, Ammo Crates, Grave Crosses, Shell Stack & Ruined Shrine",
              fill=(196, 202, 210), font=font_s)
    img_a.save(out_path)
    print(f"Saved diorama assembly render: {out_path}")


def main():
    import sys
    from concurrent.futures import ProcessPoolExecutor

    only_expansion = "--expansion" in sys.argv
    floorless = "--floorless" in sys.argv
    pattern = "floorless/*.stl" if floorless else "*.stl"
    paths = sorted(glob.glob(os.path.join(STL_DIR, pattern)))
    if not paths:
        raise SystemExit(f"Generate the STLs first ({pattern})")
    if only_expansion:
        paths = [p for p in paths if os.path.basename(p)[:2] >= "15"]

    workers = min(len(paths), os.cpu_count() or 4)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        jobs = ((int(os.path.basename(p)[:2])-1, p) for p in paths)
        audits = list(ex.map(_audit_and_render_one, jobs))

    print(f"{'FILE':44s} | {'TRIS':8s} | {'WT':3s} | {'COMP':4s} | {'BED cm2':7s} | {'OV>52%':6s} | {'SEV>65 mm2':10s}")
    print("-" * 101)
    for a in audits:
        print(
            f"{a['name']:44s} | {a['tris']:8d} | {'OK' if a['watertight'] else 'NO':3s} | "
            f"{a['components']:4d} | {a['bed_area_cm2']:7.1f} | "
            f"{a['overhang_52_pct']:5.2f}% | {a['severe_65_mm2']:10.1f}"
        )

    by_prefix = {a["name"][:2]: a for a in audits}

    def pick(nums):
        return [by_prefix[f"{n:02d}"] for n in nums if f"{n:02d}" in by_prefix]

    sheets = [
        (range(1, 5),   "sheet_1_walls_and_corner.png",       "Trench Crusade High-Poly FDM Kit (Part 1: Modular Walls & 90° Corner)"),
        (range(5, 9),   "sheet_2_bunker_breach_scatter.png",  "Trench Crusade High-Poly FDM Kit (Part 2: Bunker, Breach, Duckboards & Barricade)"),
        (range(9, 15),  "sheet_3_no_mans_land_scatter.png",   "Trench Crusade High-Poly FDM Kit (Part 3: No-Man's-Land Scatter)"),
        (range(15, 20), "sheet_4_trench_network.png",         "Trench Crusade High-Poly Expansion (Part 4: Complete Trench Network & Traversal)"),
        (range(20, 26), "sheet_5_centerpieces.png",           "Trench Crusade High-Poly Expansion (Part 5: 3\"+ Verticality & Battlefield Centerpieces)"),
        (range(26, 34), "sheet_6_faction_terrain.png",        "Trench Crusade High-Poly Expansion (Part 6: Faction Shrines & Fortifications)"),
        (range(34, 41), "sheet_7_obstacles_objectives.png",   "Trench Crusade High-Poly Expansion (Part 7: Obstacles, Hazards & Scenario Objectives)"),
        (range(41, 44), "sheet_8_blasted_forest.png",         "Trench Crusade (Part 8: Blasted Forest)"),
        (range(44, 47), "sheet_9_last_vigil_abbey.png",       "Trench Crusade (Part 9: Last Vigil Abbey)"),
        (range(47, 50), "sheet_10_cinderbrook_farm.png",     "Trench Crusade (Part 10: Cinderbrook Farm)"),
        (range(50, 53), "sheet_11_crooked_line.png",          "Trench Crusade (Part 11: The Crooked Line)"),
    ]
    for rng_nums, fname, title in sheets:
        group = pick(rng_nums)
        if group:
            if floorless:
                # Sheet 5 also includes unmodified centerpieces.
                for n in rng_nums:
                    if f"{n:02d}" not in by_prefix:
                        path, = glob.glob(os.path.join(STL_DIR, f"{n:02d}_*.stl"))
                        entry = audit_stl(path)
                        entry["pair_path"] = os.path.join(PREVIEW_DIR, entry["name"].replace(".stl", ".png"))
                        by_prefix[f"{n:02d}"] = entry
                group = pick(rng_nums)
                fname = fname.replace(".png", "_floorless.png")
                title += " · Floorless"
            make_contact_sheet(group, os.path.join(PREVIEW_DIR, fname), title)

    if not only_expansion and not floorless:
        render_diorama_assembly(STL_DIR, os.path.join(PREVIEW_DIR, "diorama_assembly.png"))


if __name__ == "__main__":
    main()
