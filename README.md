# Trench Crusade — Modular FDM Terrain Kit (8 STLs)

A complete **32 mm heroic-scale** modular trench warfare terrain set engineered for **support-free FDM 3D printing**. Covers three distinct grimdark styles (**Corrugated Iron**, **Heavy Weathered Timber**, and **Gothic Ecclesiastic Concrete**) plus a **90° Corner**, **Twin-Bay Bunker Embrasure**, **Artillery-Breached Wall**, **Duckboard Floor Tile**, and **Standalone Sandbag Barricade**.

Every wall module shares an identical freestanding cross-section at its connecting ends (`34 mm` firestep fitting 25–32 mm round bases, `12 mm` wall core, `36 mm` sloped No-Man's-Land mud berm, `120 mm` straight length) so sections line up seamlessly with zero clips or magnets.

## Deploy Interactive 3D Showcase on Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/tom-landy/stn_vat)

This repository includes a ready-to-deploy [`render.yaml`](render.yaml) Blueprint for a **free Render Static Site** featuring an interactive browser Three.js 3D STL viewer (with live `>52°` overhang heatmap, wireframe, and filament previews) plus 1-click downloads for every STL and the ZIP bundle.

1. Click **Deploy to Render** above (or go to **Render Dashboard → New → Blueprint** and select `tom-landy/stn_vat`).
2. Render automatically reads `render.yaml`, builds `dist/` from `site/`, `stl/`, `previews/`, and the ZIP archive, and publishes the static site.

## Full Tabletop Assembly Preview

![Full Modular Tabletop Assembly](previews/diorama_assembly.png)

## Individual Piece Previews

![Part 1: Modular Walls & 90° Corner](previews/sheet_1_walls_and_corner.png)

![Part 2: Bunker, Breach, Duckboards & Scatter](previews/sheet_2_bunker_breach_scatter.png)

## Included STLs & Printability Audit

All 8 STLs are generated via exact CSG boolean operations (`manifold3d`) and verified **100% watertight, single-shell (`1` connected component), flat on `Z = 0`**, with **`< 0.85%` overhangs steeper than 52°**.

- **All-in-one bundle:** [`trench_crusade_fdm_terrain_kit.zip`](trench_crusade_fdm_terrain_kit.zip)

| # | STL File | Description | Dimensions (mm) | Shells / Bed | Overhang > 52° |
|---|---|---|---|---|---|
| 1 | [`stl/01_wall_corrugated_iron.stl`](stl/01_wall_corrugated_iron.stl) | Corrugated iron panels, 37° corbeled straps, timber posts & braces, settled sandbags | `120 × 82 × 57` | `1` / `98.4 cm²` | `0.54%` |
| 2 | [`stl/02_wall_heavy_timber.stl`](stl/02_wall_heavy_timber.stl) | Rough-hewn timber beams, vertical log posts, sandbags & outer Pilgrim Cross cairn | `120 × 83 × 57` | `1` / `98.4 cm²` | `0.32%` |
| 3 | [`stl/03_wall_gothic_concrete.stl`](stl/03_wall_gothic_concrete.stl) | Pointed Gothic lancet niches, Patriarchal reliquary cross, riveted pilasters, iron firestep | `120 × 83 × 60` | `1` / `98.4 cm²` | `0.55%` |
| 4 | [`stl/04_corner_90deg_corrugated.stl`](stl/04_corner_90deg_corrugated.stl) | 90° interior elbow matching the `34 / 12 / 36 mm` wall profile on both connecting ends | `110 × 110 × 57` | `1` / `111.8 cm²` | `0.43%` |
| 5 | [`stl/05_bunker_embrasure_wall.stl`](stl/05_bunker_embrasure_wall.stl) | Fortified armored casemate with true through-wall twin 40°-vaulted gun slits | `120 × 82 × 64` | `1` / `98.4 cm²` | `0.01%` |
| 6 | [`stl/06_wall_breached_damaged.stl`](stl/06_wall_breached_damaged.stl) | Artillery-blasted V-breach with climbable rubble ramp, broken beams & spilled sandbags | `120 × 82 × 53` | `1` / `98.4 cm²` | `0.10%` |
| 7 | [`stl/07_duckboard_floor_tile.stl`](stl/07_duckboard_floor_tile.stl) | Muddy trench floor with raised duckboard slats & broken-plank detail | `120 × 70 × 7` | `1` / `84.0 cm²` | `0.00%` |
| 8 | [`stl/08_scatter_sandbag_barricade.stl`](stl/08_scatter_sandbag_barricade.stl) | Curved 3-course pyramidal sandbag barricade with angled iron stakes on flat mud base | `88 × 37 × 30` | `1` / `25.5 cm²` | `0.85%` |

## Recommended FDM Slicer Settings

- **Supports:** None (100% support-free, flat on `Z = 0` as exported)
- **Nozzle / Layer Height:** `0.4 mm` nozzle at `0.16 mm` (crisp detail) or `0.20 mm` (faster batch runs)
- **Walls / Perimeters:** `2–3` perimeters
- **Infill:** `8–12%` **Lightning** (fast, minimal filament) or **Gyroid** (extra tabletop weight)
- **Top / Bottom Layers:** `4` top, `3` bottom
- **Brim:** Not required (`25.5–111.8 cm²` flat base contact)

## Regenerating or Customizing

```bash
pip install numpy trimesh manifold3d scipy pillow
python3 generate_trench_kit.py
python3 audit_and_render.py
```
