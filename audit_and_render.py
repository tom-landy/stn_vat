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
    amb = 0.22
    if isinstance(base_rgb, np.ndarray):
        frgb = base_rgb[facing] / 255.0
        br, bg, bb = frgb[:, 0], frgb[:, 1], frgb[:, 2]
    else:
        br, bg, bb = [c / 255.0 for c in base_rgb]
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


def piece_number(path):
    return int(os.path.basename(path).split("_")[0])


def render_smooth(mesh, *args, img_w, img_h, **kw):
    """render_mesh_view, drawn at three times the size and scaled down for dense meshes."""
    over = 3 if len(mesh.faces) > 60_000 else 1
    im = render_mesh_view(mesh, *args, img_w=img_w*over, img_h=img_h*over, **kw)
    return im.resize((img_w, img_h), Image.LANCZOS) if over > 1 else im


def _audit_and_render_one(args):
    idx, path = args
    w_view, h_view, pad = 500, 360, 16
    a = audit_stl(path)
    mesh = a.pop("mesh")
    tint = _TINTS[idx % len(_TINTS)]
    name = a["name"]
    if "_deep_" in name:
        # Look down past the near wall into the trench.
        view = (-82.0, 34.0) if "parapet" in name else (-62.0, 40.0) if "roof" in name else (-75.0, 34.0) if "junction_fc50" in name else (-162.0, 50.0) if "sap_head" in name else (-122.0, 50.0) if "gun_pit" in name else (-66.0, 47.0)
        if "corner" in name or "dogleg" in name:
            view = (-135.0, 36.0 if "parapet" in name else 50.0)
        az_front, el_front, az_rear, el_rear = *view, view[0]+180.0, view[1]
    elif "townhouse" in name:
        az_front, el_front, az_rear, el_rear = -118.0, 30.0, 40.0, 44.0
    elif "_door_" not in name and any(t in name for t in ("apothecary", "tavern", "belltower", "basilica")):
        # Street face from outside, then a higher look into the rooms.
        az_front, el_front, az_rear, el_rear = {
            "112": (-62, 28, 130, 48), "113": (-140, 34, 20, 46), "114": (-122, 32, 35, 40),
            "115": (-65, 30, 120, 50), "116": (-55, 38, 160, 46), "117": (-60, 34, 112, 40),
            "118": (-60, 30, 150, 50), "119": (-60, 34, 110, 46), "120": (-65, 18, 40, 26),
            "121": (-150, 30, -20, 50), "122": (-60, 35, 160, 46), "123": (-60, 25, -160, 30)}[name[:3]]
    elif "_door_" in name:
        az_front, el_front, az_rear, el_rear = -112.0, 12.0, 55.0, 28.0
    elif "abbey" in name or "farm" in name or "_rail_" in name:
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

    # Very dense meshes have triangles smaller than a pixel, so draw them large and scale down.
    over = 3 if len(mesh.faces) > 60_000 else 1
    img_front = render_mesh_view(mesh, az_front, el_front, w_view*over, h_view*over, base_rgb=tint)
    img_rear = render_mesh_view(mesh, az_rear, el_rear, w_view*over, h_view*over, base_rgb=tint)
    if over > 1:
        img_front, img_rear = (im.resize((w_view, h_view), Image.LANCZOS) for im in (img_front, img_rear))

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
        if ("_fc_" in a["name"] or "knell_modular" in a["name"]) and not any(k in a["name"] for k in ("floor", "bridge", "parapet_cap")):
            lbl_l = "Trench Interior View"
            lbl_r = "Rear 50mm Foam-Mating Face (Glue Keys)"
        else:
            use_front_rear_labels = any(tag in a["name"] for tag in ("scatter", "objective", "forest", "abbey", "farm", "_rail_", "_knell_", "townhouse", "apothecary", "tavern", "belltower", "basilica", "_door_", "_deep_", "floor", "bridge", "parapet_cap"))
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


def render_foam_diorama_assembly(stl_dir, out_path):
    """
    Assemble a complete 50 mm XPS Foam-Core Sunken Trench Works tabletop layout!
    Blue = standard 50 mm (2") XPS foam filler blocks; warm grey = FDM STLs (50-65).
    """
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    def rot_z(deg):
        return trimesh.transformations.rotation_matrix(math.radians(deg), [0, 0, 1])

    printed = []
    foam_blocks = []

    # 1) Main 240 x 120 x 50 mm XPS Foam Island at X=[46..286], Y=[46..166], Z=[0..50]
    foam_main = trimesh.creation.box(extents=[240.0, 120.0, 50.0])
    foam_main.apply_translation([46.0 + 120.0, 46.0 + 60.0, 25.0])
    foam_blocks.append(foam_main)

    c_fl = load("56_fc_corner_outer_90deg.stl")
    printed.append(c_fl)

    w_front = load("58_fc_bunker_dugout_facade.stl")
    w_front.apply_translation([106.0, 0.0, 0.0])
    printed.append(w_front)

    c_fr = load("56_fc_corner_outer_90deg.stl")
    c_fr.apply_transform(rot_z(90.0))
    c_fr.apply_translation([332.0, 0.0, 0.0])
    printed.append(c_fr)

    c_rl = load("56_fc_corner_outer_90deg.stl")
    c_rl.apply_transform(rot_z(-90.0))
    c_rl.apply_translation([0.0, 212.0, 0.0])
    printed.append(c_rl)

    c_rr = load("56_fc_corner_outer_90deg.stl")
    c_rr.apply_transform(rot_z(180.0))
    c_rr.apply_translation([332.0, 212.0, 0.0])
    printed.append(c_rr)

    w_rear = load("59_fc_mg_firing_bay_embrasure.stl")
    w_rear.apply_transform(rot_z(180.0))
    w_rear.apply_translation([226.0, 212.0, 0.0])
    printed.append(w_rear)

    cap = load("64_fc_foam_top_parapet_cap.stl")
    cap.apply_translation([106.0, 46.0, 50.0])
    printed.append(cap)

    # 2) Sunken Trench Floor Channel (Y = -90..0, Z = 0)
    fl_1 = load("62_fc_trench_floor_straight_90mm.stl")
    fl_1.apply_translation([106.0, -90.0, 0.0])
    printed.append(fl_1)

    fl_2 = load("62_fc_trench_floor_straight_90mm.stl")
    fl_2.apply_translation([226.0, -90.0, 0.0])
    printed.append(fl_2)

    fl_j = load("63_fc_trench_floor_t_junction.stl")
    fl_j.apply_translation([-14.0, -105.0, 0.0])
    printed.append(fl_j)

    # 3) Opposing 240 x 90 x 50 mm XPS Foam Bank across the sunken trench
    foam_south = trimesh.creation.box(extents=[240.0, 90.0, 50.0])
    foam_south.apply_translation([46.0 + 120.0, -136.0 - 45.0, 25.0])
    foam_blocks.append(foam_south)

    w_s1 = load("50_fc_wall_corrugated_revetment.stl")
    w_s1.apply_transform(rot_z(180.0))
    w_s1.apply_translation([166.0, -90.0, 0.0])
    printed.append(w_s1)

    w_s2 = load("60_fc_assault_stairs_exit.stl")
    w_s2.apply_transform(rot_z(180.0))
    w_s2.apply_translation([286.0, -90.0, 0.0])
    printed.append(w_s2)

    # 4) Heavy Armored Trench-Spanning Bridge (65) resting at Z=50 across sunken trench
    bridge = load("65_fc_trench_span_bridge_heavy.stl")
    bridge.apply_transform(rot_z(90.0))
    bridge.apply_translation([278.0, -144.0, 50.0])
    printed.append(bridge)

    pla_mesh = trimesh.util.concatenate(printed)
    foam_mesh = trimesh.util.concatenate(foam_blocks)
    scene_mesh = trimesh.util.concatenate([pla_mesh, foam_mesh])

    n_pla = len(pla_mesh.faces)
    n_foam = len(foam_mesh.faces)
    face_rgbs = np.empty((n_pla + n_foam, 3), dtype=np.float64)
    face_rgbs[:n_pla] = (188.0, 178.0, 160.0)
    face_rgbs[n_pla:] = (96.0, 148.0, 186.0)

    img = render_mesh_view(scene_mesh, azim_deg=-134.0, elev_deg=34.0, img_w=960, img_h=620,
                           base_rgb=face_rgbs, bg_rgb=(20, 23, 28))
    draw = ImageDraw.Draw(img)
    try:
        font_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        font_t = font_s = ImageFont.load_default()
    draw.text((20, 16), "Trench Crusade FC-50 — 50 mm XPS Foam-Core Sunken Trench Works", fill=(240, 228, 200), font=font_t)
    draw.text((20, 44), "Blue = Standard 50 mm (2\") XPS Foam Filler Blocks   |   Warm Grey = Zero-Support High-Poly FDM Shells, Corners, Floors & Bridge",
              fill=(180, 208, 228), font=font_s)
    img.save(out_path)
    print(f"Saved foam-core diorama render: {out_path}")


def render_townhouse_showcase(stl_dir, out_path):
    """Side-by-side Assembled & Exploded studio showcase for the 3-Story Fortified Townhouse (91-93)."""
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    m1 = load("91_townhouse_ground_floor.stl")
    m2 = load("92_townhouse_second_floor.stl")
    m3 = load("93_townhouse_attic_roof.stl")

    m2_asm = m2.copy(); m2_asm.apply_translation([0.0, 0.0, 76.0])
    m3_asm = m3.copy(); m3_asm.apply_translation([0.0, 0.0, 148.0])
    assembled = trimesh.util.concatenate([m1, m2_asm, m3_asm])

    m2_exp = m2.copy(); m2_exp.apply_translation([0.0, 0.0, 110.0])
    m3_exp = m3.copy(); m3_exp.apply_translation([0.0, 0.0, 218.0])
    exploded = trimesh.util.concatenate([m1, m2_exp, m3_exp])

    img_l = render_mesh_view(assembled, azim_deg=-126.0, elev_deg=22.0, img_w=1860, img_h=1920,
                             base_rgb=(176, 169, 158), bg_rgb=(22, 23, 27))
    img_r = render_mesh_view(exploded, azim_deg=-126.0, elev_deg=20.0, img_w=1860, img_h=1920,
                             base_rgb=(176, 169, 158), bg_rgb=(22, 23, 27))

    # The sculpted floors have triangles smaller than a pixel, so draw large and scale down.
    img_l, img_r = (im.resize((620, 640), Image.LANCZOS) for im in (img_l, img_r))

    pad = 16
    hdr = 64
    canvas = Image.new("RGB", (620 * 2 + pad * 3, hdr + 640 + pad * 2), (18, 19, 22))
    canvas.paste(img_l, (pad, hdr + pad))
    canvas.paste(img_r, (pad * 2 + 620, hdr + pad))
    draw = ImageDraw.Draw(canvas)
    try:
        font_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
        font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        font_t = font_s = ImageFont.load_default()
    draw.text((pad, 14), "3-Story Fortified Frontline Townhouse Strongpoint (91–93) — Lift-Off Magnetized Floors", fill=(242, 224, 184), font=font_t)
    draw.text((pad, 42), "Thin 2.4 mm floors · 4.8 mm stone / 3.6 mm half-timber · Recessed 6×2 mm magnet pockets · Interior stairs & attic ladder · Support-free FDM",
              fill=(192, 198, 206), font=font_s)
    draw.text((pad + 12, hdr + pad + 10), "Assembled Strongpoint (260 mm tall · 3\" & 6\" Decks)", fill=(224, 228, 234), font=font_s)
    draw.text((pad * 2 + 632, hdr + pad + 10), "Exploded Lift-Off Stack (Dead-Flat Z=0 · 6×2 mm Magnets)", fill=(224, 228, 234), font=font_s)
    canvas.save(out_path)
    print(f"Saved fortified townhouse showcase: {out_path}")


def render_frontline_street_showcase(stl_dir, out_path):
    """Multi-panel studio showcase for the 3 new Frontline Street buildings (112-120) + full 4-building street block."""
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    def stack(f1, f2, f3, gap=0.0):
        m1, m2, m3 = load(f1), load(f2), load(f3)
        m2.apply_translation([0.0, 0.0, 76.0 + gap])
        m3.apply_translation([0.0, 0.0, 148.0 + gap * 2.0])
        return trimesh.util.concatenate([m1, m2, m3])

    b_ap = stack("112_apothecary_ground_floor.stl", "113_apothecary_second_floor.stl", "114_apothecary_attic_roof.stl")
    b_tv = stack("115_tavern_ground_floor.stl", "116_tavern_second_floor.stl", "117_tavern_attic_roof.stl")
    b_bt = stack("118_belltower_ground_arch.stl", "119_belltower_second_guardroom.stl", "120_belltower_belfry_spire.stl")
    b_th = stack("91_townhouse_ground_floor.stl", "92_townhouse_second_floor.stl", "93_townhouse_attic_roof.stl")

    # Full 4-building frontline street diorama lineup (slight alleys between buildings)
    b_ap_s = b_ap.copy(); b_ap_s.apply_translation([-260.0, 12.0, 0.0])
    b_tv_s = b_tv.copy(); b_tv_s.apply_translation([-88.0, 0.0, 0.0])
    b_th_s = b_th.copy(); b_th_s.apply_translation([104.0, 4.0, 0.0])
    b_bt_s = b_bt.copy(); b_bt_s.apply_translation([268.0, 0.0, 0.0])
    street_mesh = trimesh.util.concatenate([b_ap_s, b_tv_s, b_th_s, b_bt_s])

    top_img = render_mesh_view(street_mesh, azim_deg=-116.0, elev_deg=20.0, img_w=3960, img_h=1560,
                               base_rgb=(178, 170, 158), bg_rgb=(20, 22, 26)).resize((1320, 520), Image.LANCZOS)

    # Bottom row: 3 exploded individual studio shots of the 3 new buildings
    e_ap = stack("112_apothecary_ground_floor.stl", "113_apothecary_second_floor.stl", "114_apothecary_attic_roof.stl", gap=30.0)
    e_tv = stack("115_tavern_ground_floor.stl", "116_tavern_second_floor.stl", "117_tavern_attic_roof.stl", gap=30.0)
    e_bt = stack("118_belltower_ground_arch.stl", "119_belltower_second_guardroom.stl", "120_belltower_belfry_spire.stl", gap=30.0)

    pw, ph = 430, 460
    img_ap = render_smooth(e_ap, azim_deg=-124.0, elev_deg=20.0, img_w=pw, img_h=ph, base_rgb=(180, 172, 160), bg_rgb=(22, 23, 27))
    img_tv = render_smooth(e_tv, azim_deg=-124.0, elev_deg=20.0, img_w=pw, img_h=ph, base_rgb=(182, 171, 156), bg_rgb=(22, 23, 27))
    img_bt = render_smooth(e_bt, azim_deg=-124.0, elev_deg=20.0, img_w=pw, img_h=ph, base_rgb=(174, 172, 164), bg_rgb=(22, 23, 27))

    pad = 15
    hdr = 64
    canvas_w = 1320 + pad * 2
    canvas_h = hdr + 520 + pad * 2 + ph + pad
    canvas = Image.new("RGB", (canvas_w, canvas_h), (16, 17, 20))
    canvas.paste(top_img, (pad, hdr + pad))
    y_bot = hdr + pad * 2 + 520
    canvas.paste(img_ap, (pad, y_bot))
    canvas.paste(img_tv, (pad + pw + 15, y_bot))
    canvas.paste(img_bt, (pad + (pw + 15) * 2, y_bot))

    draw = ImageDraw.Draw(canvas)
    try:
        font_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        font_t = font_s = ImageFont.load_default()
    draw.text((pad, 13), "Frontline Town Street — 4 Magnetized Lift-Off Buildings (STLs 91–93 & 112–120)", fill=(242, 224, 184), font=font_t)
    draw.text((pad, 42), "All 12 modules: Thin 2.4 mm flat floors · 4.8 mm ashlar / 3.6 mm half-timber · Recessed 6×2 mm magnets · Interior stairs & ladders · Support-free FDM",
              fill=(192, 198, 206), font=font_s)
    draw.text((pad + 12, hdr + pad + 10), "Assembled Street Block: Ruined Apothecary (112–114)  ·  Black Chalice Tavern (115–117)  ·  Townhouse Strongpoint (91–93)  ·  Bell-Tower Gatehouse (118–120)",
              fill=(228, 232, 238), font=font_s)
    draw.text((pad + 10, y_bot + 10), "112–114: Ruined Apothecary (Stepped Gable · 16 Magnets)", fill=(228, 232, 238), font=font_s)
    draw.text((pad + pw + 25, y_bot + 10), "115–117: Black Chalice Tavern (Street Dormer · 22 Magnets)", fill=(228, 232, 238), font=font_s)
    draw.text((pad + (pw + 15) * 2 + 10, y_bot + 10), "118–120: Bell-Tower Gatehouse (299 mm Spire · 16 Magnets)", fill=(228, 232, 238), font=font_s)

    canvas.save(out_path)
    print(f"Saved frontline street showcase: {out_path}")


def render_street_building_cards(stl_dir, preview_dir):
    """Render 4 matching side-by-side (Assembled | Exploded) 760x400 card banners for the Frontline Street section."""
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    def stack(f1, f2, f3, gap=0.0):
        m1, m2, m3 = load(f1), load(f2), load(f3)
        m2.apply_translation([0.0, 0.0, 76.0 + gap])
        m3.apply_translation([0.0, 0.0, 148.0 + gap * 2.0])
        return trimesh.util.concatenate([m1, m2, m3])

    cards = [
        ("card_townhouse.png",
         ("91_townhouse_ground_floor.stl", "92_townhouse_second_floor.stl", "93_townhouse_attic_roof.stl"),
         (180, 172, 160)),
        ("card_apothecary.png",
         ("112_apothecary_ground_floor.stl", "113_apothecary_second_floor.stl", "114_apothecary_attic_roof.stl"),
         (182, 174, 162)),
        ("card_tavern.png",
         ("115_tavern_ground_floor.stl", "116_tavern_second_floor.stl", "117_tavern_attic_roof.stl"),
         (184, 172, 156)),
        ("card_belltower.png",
         ("118_belltower_ground_arch.stl", "119_belltower_second_guardroom.stl", "120_belltower_belfry_spire.stl"),
         (176, 174, 166)),
    ]
    pw, ph, gap_px = 374, 400, 12
    for fname, (f1, f2, f3), rgb in cards:
        asm = stack(f1, f2, f3, gap=0.0)
        exp = stack(f1, f2, f3, gap=30.0)
        over = 3 if len(asm.faces) > 60_000 else 1
        img_l = render_mesh_view(asm, azim_deg=-124.0, elev_deg=21.0, img_w=pw*over, img_h=ph*over, base_rgb=rgb, bg_rgb=(21, 20, 18))
        img_r = render_mesh_view(exp, azim_deg=-124.0, elev_deg=19.0, img_w=pw*over, img_h=ph*over, base_rgb=rgb, bg_rgb=(21, 20, 18))
        if over > 1:
            img_l, img_r = (im.resize((pw, ph), Image.LANCZOS) for im in (img_l, img_r))
        canvas = Image.new("RGB", (pw * 2 + gap_px, ph), (16, 15, 13))
        canvas.paste(img_l, (0, 0))
        canvas.paste(img_r, (pw + gap_px, 0))
        out_path = os.path.join(preview_dir, fname)
        canvas.save(out_path)
        print(f"Saved street building card: {out_path}")


def render_door_card(stl_dir, preview_dir):
    """Site card: the street door from outside and the Basilica door from inside."""
    canvas = Image.new("RGB", (760, 400), (16, 15, 13))
    for x, name, azim in ((0, "132_door_barricade_street.stl", -112.0), (386, "133_door_barricade_basilica.stl", 55.0)):
        mesh = trimesh.load(os.path.join(stl_dir, name), force="mesh")
        canvas.paste(render_smooth(mesh, azim_deg=azim, elev_deg=16.0, img_w=374, img_h=400, base_rgb=(182, 172, 156), bg_rgb=(21, 20, 18)), (x, 0))
    canvas.save(os.path.join(preview_dir, "card_doors.png"))


def render_basilica_showcase(stl_dir, preview_dir):
    """Render both the full studio showcase (syncretic_basilica.png) and 760x400 site card (card_basilica.png)."""
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    m1 = load("121_basilica_ground_nave.stl")
    m2 = load("122_basilica_second_gallery.stl")
    m3 = load("123_basilica_cupola_dome.stl")

    m2_asm = m2.copy(); m2_asm.apply_translation([0.0, 0.0, 76.0])
    m3_asm = m3.copy(); m3_asm.apply_translation([0.0, 0.0, 148.0])
    assembled = trimesh.util.concatenate([m1, m2_asm, m3_asm])

    m2_exp = m2.copy(); m2_exp.apply_translation([0.0, 0.0, 110.0])
    m3_exp = m3.copy(); m3_exp.apply_translation([0.0, 0.0, 218.0])
    exploded = trimesh.util.concatenate([m1, m2_exp, m3_exp])

    # Full studio showcase (Assembled Front-South 3/4 | Exploded Stack | Rear-East Apse 3/4)
    img_l = render_smooth(assembled, azim_deg=-124.0, elev_deg=21.0, img_w=460, img_h=540,
                             base_rgb=(180, 172, 158), bg_rgb=(21, 22, 26))
    img_m = render_smooth(exploded, azim_deg=-124.0, elev_deg=19.0, img_w=460, img_h=540,
                             base_rgb=(180, 172, 158), bg_rgb=(21, 22, 26))
    img_r = render_smooth(assembled, azim_deg=-42.0, elev_deg=22.0, img_w=460, img_h=540,
                             base_rgb=(180, 172, 158), bg_rgb=(21, 22, 26))

    pad, hdr = 14, 64
    canvas = Image.new("RGB", (460 * 3 + pad * 4, hdr + 540 + pad * 2), (16, 17, 20))
    canvas.paste(img_l, (pad, hdr + pad))
    canvas.paste(img_m, (pad * 2 + 460, hdr + pad))
    canvas.paste(img_r, (pad * 3 + 920, hdr + pad))
    draw = ImageDraw.Draw(canvas)
    try:
        font_t = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 21)
        font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        font_t = font_s = ImageFont.load_default()
    draw.text((pad, 13), "Basilica of the Iron Word (121–123) — 3-Story Syncretic Orthodox War-Basilica", fill=(242, 224, 184), font=font_t)
    draw.text((pad, 41), "Round arches & ribbed helmet dome · Three-barred cross · Iconostasis, altar & pews · Synod dish · 2.4 mm flat floors · 24 × 6×2 mm magnets",
              fill=(192, 198, 206), font=font_s)
    draw.text((pad + 10, hdr + pad + 10), "West Portal & South Nave (294 mm tall)", fill=(228, 232, 238), font=font_s)
    draw.text((pad * 2 + 470, hdr + pad + 10), "Exploded Lift-Off Stack (3.1\" & 5.9\" Decks)", fill=(228, 232, 238), font=font_s)
    draw.text((pad * 3 + 930, hdr + pad + 10), "East Sanctuary Apse Conch & Breached Cupola", fill=(228, 232, 238), font=font_s)
    out_show = os.path.join(preview_dir, "syncretic_basilica.png")
    canvas.save(out_show)
    print(f"Saved Syncretic Basilica showcase: {out_show}")

    # Matching 760x400 card banner for the website section
    pw, ph, gap_px = 374, 400, 12
    c_l = render_smooth(assembled, azim_deg=-124.0, elev_deg=21.0, img_w=pw, img_h=ph,
                           base_rgb=(180, 172, 158), bg_rgb=(21, 20, 18))
    c_r = render_smooth(exploded, azim_deg=-124.0, elev_deg=19.0, img_w=pw, img_h=ph,
                           base_rgb=(180, 172, 158), bg_rgb=(21, 20, 18))
    card = Image.new("RGB", (pw * 2 + gap_px, ph), (16, 15, 13))
    card.paste(c_l, (0, 0))
    card.paste(c_r, (pw + gap_px, 0))
    out_card = os.path.join(preview_dir, "card_basilica.png")
    card.save(out_card)
    print(f"Saved Syncretic Basilica card: {out_card}")


def render_bridge_showcase(stl_dir, preview_dir):
    """Render clean text-free assembled Fortified Bridge kit diorama banner (fortified_bridge.png)."""
    def load(name):
        return trimesh.load(os.path.join(stl_dir, name), force="mesh")

    ramp_l = load("127_bridge_ramp_approach.stl")
    span_ok = load("128_bridge_arch_span_intact.stl")
    span_br = load("129_bridge_arch_span_breached.stl")
    tower = load("130_bridge_guardhouse_tower.stl")
    quay = load("131_bridge_canal_pier_buttress.stl")

    # Assemble full crossing: Guardhouse + Left Ramp + Intact Span + Breached Span + Right Mirrored Ramp + Quay Wall
    meshes = []
    # Intact span at X = -75, Breached span at X = +75 (joined flush at X = 0!)
    m_ok = span_ok.copy()
    m_ok.apply_translation([-75.0, 0.0, 0.0])
    meshes.append(m_ok)

    m_br = span_br.copy()
    m_br.apply_translation([75.0, 0.0, 0.0])
    meshes.append(m_br)

    # Left approach ramp mating flush at X = -150 (ramp +X end is at +65 -> translate X = -215)
    m_rl = ramp_l.copy()
    m_rl.apply_translation([-215.0, 0.0, 0.0])
    meshes.append(m_rl)

    # Right approach ramp rotated 180 deg around Z mating flush at X = +150
    m_rr = ramp_l.copy()
    rot180 = trimesh.transformations.rotation_matrix(np.pi, [0, 0, 1])
    m_rr.apply_transform(rot180)
    m_rr.apply_translation([215.0, 0.0, 0.0])
    meshes.append(m_rr)

    # Bridgehead Guardhouse Tower standing at the far left approach (-330, 0, 0)
    m_tw = tower.copy()
    m_tw.apply_translation([-332.0, 0.0, 0.0])
    meshes.append(m_tw)

    # Canal Quay Wall flanking the downstream bank behind the intact span
    m_qy = quay.copy()
    m_qy.apply_translation([-75.0, 108.0, 0.0])
    meshes.append(m_qy)

    scene_mesh = trimesh.util.concatenate(meshes)
    img = render_mesh_view(
        scene_mesh,
        azim_deg=-62.0,
        elev_deg=24.0,
        img_w=1200,
        img_h=720,
        base_rgb=(184, 175, 160),
        bg_rgb=(20, 19, 17),
    )
    out_banner = os.path.join(preview_dir, "fortified_bridge.png")
    img.save(out_banner)
    print(f"Saved Fortified Bridge diorama banner: {out_banner}")


def main():
    import sys
    from concurrent.futures import ProcessPoolExecutor

    only_expansion = "--expansion" in sys.argv
    only_foam = "--foam" in sys.argv
    only_knell = "--knell" in sys.argv
    only_townhouse = "--townhouse" in sys.argv
    only_street = "--street" in sys.argv
    only_basilica = "--basilica" in sys.argv
    only_bridge = "--bridge" in sys.argv
    only_deep = "--deep" in sys.argv
    only_rail = "--rail" in sys.argv
    only_scatter = "--scatter" in sys.argv
    only_markers = "--markers" in sys.argv
    floorless = "--floorless" in sys.argv
    pattern = "floorless/*.stl" if floorless else "*.stl"
    paths = sorted(glob.glob(os.path.join(STL_DIR, pattern)))
    if not paths:
        raise SystemExit(f"Generate the STLs first ({pattern})")
    if only_scatter:
        paths = [p for p in paths if piece_number(p) in (*range(5, 15), *range(34, 41), *range(134, 144))]
    elif only_markers:
        paths = [p for p in paths if 144 <= piece_number(p) <= 149]
    elif only_rail:
        paths = [p for p in paths if 69 <= piece_number(p) <= 74]
    elif only_deep:
        paths = [p for p in paths if "_deep_" in p]
    elif only_bridge:
        paths = [p for p in paths if 127 <= piece_number(p) <= 131]
    elif only_basilica:
        paths = [p for p in paths if 121 <= piece_number(p) <= 123]
    elif only_street:
        paths = [p for p in paths if 112 <= piece_number(p) <= 120 or 132 <= piece_number(p) <= 133]
    elif only_townhouse:
        paths = [p for p in paths if 91 <= piece_number(p) <= 93]
    elif only_knell:
        paths = [p for p in paths if 75 <= piece_number(p) <= 90]
    elif only_foam:
        paths = [p for p in paths if 50 <= piece_number(p) <= 65]
    elif only_expansion:
        paths = [p for p in paths if 15 <= piece_number(p) <= 74 and not 50 <= piece_number(p) <= 65]

    workers = min(len(paths), os.cpu_count() or 4)
    with ProcessPoolExecutor(max_workers=workers) as ex:
        jobs = ((piece_number(p)-1, p) for p in paths)
        audits = list(ex.map(_audit_and_render_one, jobs))

    print(f"{'FILE':44s} | {'TRIS':8s} | {'WT':3s} | {'COMP':4s} | {'BED cm2':7s} | {'OV>52%':6s} | {'SEV>65 mm2':10s}")
    print("-" * 101)
    for a in audits:
        print(
            f"{a['name']:44s} | {a['tris']:8d} | {'OK' if a['watertight'] else 'NO':3s} | "
            f"{a['components']:4d} | {a['bed_area_cm2']:7.1f} | "
            f"{a['overhang_52_pct']:5.2f}% | {a['severe_65_mm2']:10.1f}"
        )

    by_prefix = {a["name"].split("_")[0]: a for a in audits}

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
        (range(47, 50), "sheet_10_cinderbrook_farm.png",      "Trench Crusade (Part 10: Cinderbrook Farm)"),
        (range(50, 54), "sheet_11_fc_revetment_walls.png",    "FC-50 Foam-Core Trench Works (Part 11: 50 mm Revetment Walls)"),
        (range(54, 58), "sheet_12_fc_corners_spacers.png",    "FC-50 Foam-Core Trench Works (Part 12: 90°/45° Corners & 60 mm Ladder)"),
        (range(58, 62), "sheet_13_fc_bunkers_breach.png",     "FC-50 Foam-Core Trench Works (Part 13: Dugout, MG Bay, Stairs & Breach)"),
        (range(62, 66), "sheet_14_fc_floors_caps_bridge.png", "FC-50 Foam-Core Trench Works (Part 14: Floors, Parapet Cap & Bridge)"),
        (range(66, 69), "sheet_15_crooked_line.png",          "Trench Crusade (Part 15: The Crooked Line)"),
        (range(69, 72), "sheet_16_blackbell_junction.png",    "Trench Crusade (Part 16: Blackbell Junction)"),
        (range(72, 75), "sheet_17_blackbell_platform.png",    "Blackbell Junction · The Last Train"),
        (range(75, 81), "sheet_18_iron_knell.png",            "The Order of the Iron Knell (Part 18: Warband and Belfry Terrain)"),
        (range(81, 84), "sheet_19_iron_knell_elites.png",     "The Order of the Iron Knell (Part 19: Elites)"),
        (range(84, 89), "sheet_20_iron_knell_penitents.png",  "The Order of the Iron Knell (Part 20: Clapper-Penitents)"),
        (range(89, 91), "sheet_21_iron_knell_support.png",    "The Order of the Iron Knell (Part 21: Anointer and Furnace-Penitent)"),
        (range(91, 94), "sheet_22_fortified_townhouse.png",   "Fortified Frontline Townhouse (Part 22: 3-Story Magnetized Lift-Off Strongpoint)"),
        (range(94, 98), "sheet_23_deep_straights.png",        "The Deep Cut (Part 23: Straights and Ladder)"),
        (range(98, 102), "sheet_24_deep_turns.png",           "The Deep Cut (Part 24: Turns, Junction and Steps)"),
        (range(102, 107), "sheet_25_deep_positions.png",      "The Deep Cut (Part 25: Fire Bay, Dugout, Gun Pit and Cave-in)"),
        (range(107, 112), "sheet_26_deep_parapets.png",       "The Deep Cut (Part 26: Parapets)"),
        (range(112, 115), "sheet_27_ruined_apothecary.png",   "Frontline Street (Part 27: Ruined Apothecary & Field Dressing Station)"),
        (range(115, 118), "sheet_28_black_chalice_tavern.png","Frontline Street (Part 28: The Black Chalice Fortified Tavern)"),
        (range(118, 121), "sheet_29_belltower_gatehouse.png", "Frontline Street (Part 29: Frontline Bell-Tower Gatehouse)"),
        (range(121, 124), "sheet_30_syncretic_basilica.png",  "Basilica of the Iron Word (Part 30: 3-Story Syncretic Orthodox War-Basilica)"),
        (range(124, 127), "sheet_31_deep_links.png",         "The Deep Cut (Part 31: Junction, Sap Head and Footbridge)"),
        (range(127, 132), "sheet_32_fortified_bridge.png",   "Ironbound Crossing (Part 32: 5-Piece Fortified Stone & Iron Bridge Kit)"),
        (range(132, 134), "sheet_33_door_barricades.png",    "Frontline Street (Part 33: Door Barricades)"),
        (range(134, 139), "sheet_34_supply_lines.png",       "No-Man's-Land (Part 34: Guns, Carts and Stores)"),
        (range(139, 144), "sheet_35_ruin_and_relics.png",    "No-Man's-Land (Part 35: Wrecks, Relics and Old Cover)"),
        (range(144, 150), "sheet_36_objective_markers.png",  "Objective Markers (Part 36: Six Objectives on 32 mm Bases)"),
    ]
    for rng_nums, fname, title in sheets:
        group = pick(rng_nums)
        if group:
            if floorless:
                for n in rng_nums:
                    if f"{n:02d}" not in by_prefix:
                        path, = glob.glob(os.path.join(STL_DIR, f"{n:02d}_*.stl"))
                        entry = audit_stl(path)
                        entry["pair_path"] = os.path.join(PREVIEW_DIR, entry["name"].replace(".stl", ".png"))
                        by_prefix[f"{n:02d}"] = entry
                group = pick(rng_nums)
                fname = fname.replace(".png", "_floorless.png")
                title += " · Floorless hall" if rng_nums.start == 72 else " · Floorless"
            make_contact_sheet(group, os.path.join(PREVIEW_DIR, fname), title)

    if only_rail or only_scatter or only_markers:
        return
    if only_bridge or (not only_expansion and not only_foam and not only_knell and not only_deep and not only_townhouse and not only_street and not only_basilica and not floorless and any(f"{n:02d}" in by_prefix for n in range(127, 132))):
        render_bridge_showcase(STL_DIR, PREVIEW_DIR)

    if only_basilica or (not only_expansion and not only_foam and not only_knell and not only_deep and not only_townhouse and not only_street and not only_bridge and not floorless and any(f"{n:02d}" in by_prefix for n in range(121, 124))):
        render_basilica_showcase(STL_DIR, PREVIEW_DIR)

    if only_street or (not only_expansion and not only_foam and not only_knell and not only_deep and not only_townhouse and not only_basilica and not only_bridge and not floorless and any(f"{n:02d}" in by_prefix for n in range(112, 121))):
        render_frontline_street_showcase(STL_DIR, os.path.join(PREVIEW_DIR, "frontline_street.png"))
        render_street_building_cards(STL_DIR, PREVIEW_DIR)
        render_door_card(STL_DIR, PREVIEW_DIR)

    if only_townhouse or (not only_expansion and not only_foam and not only_knell and not only_deep and not only_street and not only_basilica and not only_bridge and not floorless and any(f"{n:02d}" in by_prefix for n in range(91, 94))):
        render_townhouse_showcase(STL_DIR, os.path.join(PREVIEW_DIR, "fortified_townhouse.png"))

    if only_foam or (not only_expansion and not only_knell and not only_deep and not only_townhouse and not only_street and not only_basilica and not only_bridge and not floorless and any(f"{n:02d}" in by_prefix for n in range(50, 66))):
        render_foam_diorama_assembly(STL_DIR, os.path.join(PREVIEW_DIR, "foam_trench_diorama.png"))

    if not only_expansion and not floorless and not only_foam and not only_knell and not only_deep and not only_townhouse and not only_street and not only_basilica and not only_bridge:
        render_diorama_assembly(STL_DIR, os.path.join(PREVIEW_DIR, "diorama_assembly.png"))


if __name__ == "__main__":
    main()
