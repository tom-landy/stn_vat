# Trench Crusade — Complete Modular FDM Terrain Kit (52 STLs)

A complete **32 mm heroic-scale** modular trench warfare terrain, centerpiece, faction shrine, and No-Man's-Land scatter collection engineered for **support-free FDM 3D printing** and **Trench Crusade v1.0.2** tabletop rules (including `3"+ / 76+ mm` elevated playable decks for Elevation & Diving Charge bonuses, LoS blockers, Dangerous/Difficult terrain zones, and scenario objectives).

Every modular trench wall (`01–06`, `15–18`, `26`, `29`, `50–52`) shares an identical freestanding cross-section at its connecting ends (`34 mm` firestep fitting 25–32 mm round bases, `12 mm` wall core, `36 mm` sloped No-Man's-Land mud berm) so styles mix freely end-to-end with zero clips or magnets.

## Deploy Interactive 3D Showcase on Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/tom-landy/stn_vat)

Deploy [`render.yaml`](render.yaml) as a **free Render Static Site** featuring a live browser Three.js 3D STL viewer (with real-time `>52°` overhang heatmap, wireframe, and filament previews) plus 1-click downloads for all **52 STLs** and the master ZIP bundle.

## Building floors

The [building catalog](https://trench-crusade-terrain.onrender.com/?category=buildings#catalog) defaults to **No floor**. Choose **With floor** in the catalog or 3D inspector to switch back to the original files. The choice applies to individual STLs, both sets and the full kit. Your browser remembers it.

- [All seven floorless buildings](stl/floorless/buildings.zip) include the ruined chapel apse (21), [Last Vigil Abbey](stl/floorless/last_vigil_abbey.zip) (44–46) and [Cinderbrook Farm](stl/floorless/cinderbrook_farm.zip) (47–49).
- [Complete 52-piece kit with floorless buildings](stl/floorless/terrain_kit.zip) includes the other 45 models unchanged.

Print upright as supplied. The walls sit directly on the mat. Fittings attach to the walls, and the rebuilt apse retains its elevated choir balcony. Use `python3 floorless_buildings.py` after generating the originals to rebuild just the floorless versions and ZIPs.

## Original Master Bundle & Contact Sheets

- **Download all 52 High-Poly STLs (20.24 MB · 1,079,116 triangles):** [`trench_crusade_fdm_terrain_kit.zip`](trench_crusade_fdm_terrain_kit.zip)

![Battlefield Assembly](previews/diorama_assembly.png)
![Part 1: Modular Walls & 90° Corner](previews/sheet_1_walls_and_corner.png)
![Part 2: Bunker, Breach, Duckboards & Barricade](previews/sheet_2_bunker_breach_scatter.png)
![Part 3: No-Man's-Land Scatter](previews/sheet_3_no_mans_land_scatter.png)
![Part 4: Complete Trench Network & Traversal](previews/sheet_4_trench_network.png)
![Part 5: 3"+ Verticality & Battlefield Centerpieces](previews/sheet_5_centerpieces.png)
![Part 6: Faction Shrines & Fortifications](previews/sheet_6_faction_terrain.png)
![Part 7: Obstacles, Hazards & Scenario Objectives](previews/sheet_7_obstacles_objectives.png)

## Complete 52-STL High-Polygon Audit Manifest

All **52 STLs** are verified **100% watertight, single-shell (`1` connected component), dead-flat on `Z = 0`**, and **support-free** for standard `0.4 mm` FDM nozzles.

| # | STL File | Category / Faction | Triangles | Dimensions (mm) | Bed (cm²) | Overhang >52° |
|---|---|---|---:|---|---:|---:|
| 01 | [`01_wall_corrugated_iron.stl`](stl/01_wall_corrugated_iron.stl) | Trench Network | `38,948` | `120 × 82 × 57` | `98.4` | `0.53%` |
| 02 | [`02_wall_heavy_timber.stl`](stl/02_wall_heavy_timber.stl) | Trench Network | `26,202` | `120 × 83 × 57` | `98.4` | `0.29%` |
| 03 | [`03_wall_gothic_concrete.stl`](stl/03_wall_gothic_concrete.stl) | Trench Network | `16,046` | `120 × 83 × 60` | `98.4` | `0.57%` |
| 04 | [`04_corner_90deg_corrugated.stl`](stl/04_corner_90deg_corrugated.stl) | Trench Network | `41,520` | `110 × 110 × 57` | `111.8` | `0.43%` |
| 05 | [`05_bunker_embrasure_wall.stl`](stl/05_bunker_embrasure_wall.stl) | Trench Network | `13,854` | `120 × 82 × 64` | `98.4` | `0.01%` |
| 06 | [`06_wall_breached_damaged.stl`](stl/06_wall_breached_damaged.stl) | Trench Network | `29,810` | `120 × 83 × 53` | `98.4` | `0.10%` |
| 07 | [`07_duckboard_floor_tile.stl`](stl/07_duckboard_floor_tile.stl) | Trench Network | `19,488` | `120 × 70 × 7` | `84.0` | `0.00%` |
| 08 | [`08_scatter_sandbag_barricade.stl`](stl/08_scatter_sandbag_barricade.stl) | Scatter | `9,870` | `88 × 37 × 30` | `25.5` | `0.90%` |
| 09 | [`09_scatter_shell_crater.stl`](stl/09_scatter_shell_crater.stl) | Scatter | `15,960` | `124 × 105 × 24` | `94.7` | `0.41%` |
| 10 | [`10_scatter_barbed_wire_entanglement.stl`](stl/10_scatter_barbed_wire_entanglement.stl) | Scatter | `12,100` | `110 × 45 × 27` | `39.2` | `0.33%` |
| 11 | [`11_scatter_ammo_crates_supply.stl`](stl/11_scatter_ammo_crates_supply.stl) | Scatter | `15,868` | `76 × 58 × 31` | `34.4` | `0.44%` |
| 12 | [`12_scatter_grave_crosses_cairn.stl`](stl/12_scatter_grave_crosses_cairn.stl) | Scatter | `10,188` | `85 × 57 × 49` | `37.4` | `0.07%` |
| 13 | [`13_scatter_artillery_shell_pile.stl`](stl/13_scatter_artillery_shell_pile.stl) | Scatter | `16,220` | `79 × 59 × 31` | `36.1` | `0.34%` |
| 14 | [`14_scatter_ruined_shrine_pillar.stl`](stl/14_scatter_ruined_shrine_pillar.stl) | Scatter | `13,672` | `70 × 65 × 56` | `35.8` | `0.28%` |
| 15 | [`15_trench_corner_outer_90deg.stl`](stl/15_trench_corner_outer_90deg.stl) | Trench Network | `49,580` | `110 × 110 × 57` | `113.2` | `0.19%` |
| 16 | [`16_trench_endcap_left.stl`](stl/16_trench_endcap_left.stl) | Trench Network | `13,034` | `62 × 82 × 56` | `48.4` | `0.22%` |
| 17 | [`17_trench_endcap_right.stl`](stl/17_trench_endcap_right.stl) | Trench Network | `13,034` | `62 × 82 × 56` | `48.4` | `0.22%` |
| 18 | [`18_trench_assault_steps_ladder.stl`](stl/18_trench_assault_steps_ladder.stl) | Trench Network | `25,162` | `120 × 83 × 53` | `98.4` | `0.37%` |
| 19 | [`19_trench_crossing_bridge.stl`](stl/19_trench_crossing_bridge.stl) | Trench Network | `19,646` | `130 × 56 × 12` | `71.3` | `0.24%` |
| 20 | [`20_centerpiece_hex_pillbox_bunker.stl`](stl/20_centerpiece_hex_pillbox_bunker.stl) | 3"+ Centerpiece (New Antioch) | `27,258` | `144 × 144 × 90` | `162.0` | `0.67%` |
| 21 | [`21_centerpiece_ruined_chapel_apse.stl`](stl/21_centerpiece_ruined_chapel_apse.stl) | 3"+ Centerpiece (Ruined Chapel) | `36,124` | `137 × 105 × 111` | `115.3` | `0.18%` |
| 22 | [`22_centerpiece_sniper_watchtower.stl`](stl/22_centerpiece_sniper_watchtower.stl) | 3"+ Centerpiece (Watchtower) | `28,388` | `108 × 109 × 104` | `91.8` | `0.65%` |
| 23 | [`23_centerpiece_derelict_tank_wreck.stl`](stl/23_centerpiece_derelict_tank_wreck.stl) | Centerpiece (Steel Necropolis) | `15,690` | `132 × 85 × 61` | `88.8` | `1.20%` |
| 24 | [`24_centerpiece_mortar_emplacement.stl`](stl/24_centerpiece_mortar_emplacement.stl) | Centerpiece (Artillery) | `31,544` | `116 × 104 × 43` | `94.9` | `1.22%` |
| 25 | [`25_centerpiece_artillery_howitzer.stl`](stl/25_centerpiece_artillery_howitzer.stl) | Centerpiece (New Antioch) | `17,424` | `118 × 74 × 61` | `67.7` | `0.88%` |
| 26 | [`26_faction_sultanate_iron_wall.stl`](stl/26_faction_sultanate_iron_wall.stl) | Iron Sultanate | `14,400` | `120 × 82 × 62` | `98.4` | `0.40%` |
| 27 | [`27_faction_sultanate_alchemical_brazier.stl`](stl/27_faction_sultanate_alchemical_brazier.stl) | Iron Sultanate | `14,678` | `78 × 78 × 66` | `47.7` | `1.03%` |
| 28 | [`28_faction_heretic_obelisk_pyramid.stl`](stl/28_faction_heretic_obelisk_pyramid.stl) | Heretic Legions (3.5") | `18,934` | `108 × 108 × 90` | `92.3` | `0.03%` |
| 29 | [`29_faction_heretic_trench_wall.stl`](stl/29_faction_heretic_trench_wall.stl) | Heretic Legions | `13,880` | `120 × 82 × 67` | `98.4` | `0.21%` |
| 30 | [`30_faction_black_grail_blight_pool.stl`](stl/30_faction_black_grail_blight_pool.stl) | Cult of the Black Grail | `20,020` | `109 × 94 × 29` | `78.5` | `0.35%` |
| 31 | [`31_faction_black_grail_ossuary_well.stl`](stl/31_faction_black_grail_ossuary_well.stl) | Cult of the Black Grail | `16,828` | `75 × 74 × 58` | `43.1` | `0.58%` |
| 32 | [`32_faction_pilgrim_calvary_cross.stl`](stl/32_faction_pilgrim_calvary_cross.stl) | Trench Pilgrims (3.9") | `14,750` | `84 × 76 × 98` | `50.7` | `0.28%` |
| 33 | [`33_faction_court_infernal_altar.stl`](stl/33_faction_court_infernal_altar.stl) | Court of the Serpent | `17,010` | `97 × 85 × 66` | `63.3` | `0.93%` |
| 34 | [`34_obstacle_dragons_teeth_row.stl`](stl/34_obstacle_dragons_teeth_row.stl) | Obstacle | `11,792` | `120 × 51 × 37` | `48.0` | `0.13%` |
| 35 | [`35_obstacle_czech_hedgehogs.stl`](stl/35_obstacle_czech_hedgehogs.stl) | Obstacle (Dangerous) | `7,274` | `108 × 47 × 33` | `39.8` | `0.01%` |
| 36 | [`36_objective_field_radio_post.stl`](stl/36_objective_field_radio_post.stl) | Scenario Objective | `15,700` | `78 × 66 × 70` | `40.4` | `1.40%` |
| 37 | [`37_objective_reliquary_chest_shrine.stl`](stl/37_objective_reliquary_chest_shrine.stl) | Scenario Objective | `9,040` | `58 × 54 × 40` | `24.6` | `0.22%` |
| 38 | [`38_obstacle_mud_sump_duckboard.stl`](stl/38_obstacle_mud_sump_duckboard.stl) | Difficult / Dangerous | `14,974` | `116 × 89 × 12` | `74.5` | `0.25%` |
| 39 | [`39_scatter_trench_dugout_entrance.stl`](stl/39_scatter_trench_dugout_entrance.stl) | Scatter / Spawn Portal | `14,404` | `96 × 77 × 54` | `70.9` | `1.01%` |
| 40 | [`40_objective_war_organ.stl`](stl/40_objective_war_organ.stl) | Scenario Objective | `31,948` | `104 × 60 × 108` | `62.4` | `0.00%` |
| 41 | [`41_forest_shattered_copse.stl`](stl/41_forest_shattered_copse.stl) | Blasted Forest | `18,840` | `121 × 70 × 93` | `65.0` | `0.00%` |
| 42 | [`42_forest_shell_torn_clearing.stl`](stl/42_forest_shell_torn_clearing.stl) | Blasted Forest | `9,292` | `123 × 105 × 49` | `98.2` | `0.00%` |
| 43 | [`43_forest_deadfall_barricade.stl`](stl/43_forest_deadfall_barricade.stl) | Blasted Forest | `15,034` | `136 × 66 × 58` | `68.5` | `0.00%` |
| 44 | [`44_abbey_gatehouse.stl`](stl/44_abbey_gatehouse.stl) | Last Vigil Abbey | `23,128` | `158 × 96 × 118` | `151.7` | `0.00%` |
| 45 | [`45_abbey_chapel.stl`](stl/45_abbey_chapel.stl) | Last Vigil Abbey | `16,708` | `124 × 146 × 122` | `181.0` | `0.00%` |
| 46 | [`46_abbey_infirmary.stl`](stl/46_abbey_infirmary.stl) | Last Vigil Abbey | `15,468` | `166 × 104 × 106` | `172.6` | `0.00%` |
| 47 | [`47_farm_farmhouse.stl`](stl/47_farm_farmhouse.stl) | Cinderbrook Farm | `15,092` | `148 × 112 × 110` | `165.8` | `0.00%` |
| 48 | [`48_farm_threshing_barn.stl`](stl/48_farm_threshing_barn.stl) | Cinderbrook Farm | `25,270` | `144 × 148 × 107` | `213.1` | `0.00%` |
| 49 | [`49_farm_silo_feed_store.stl`](stl/49_farm_silo_feed_store.stl) | Cinderbrook Farm | `26,348` | `164 × 104 × 116` | `170.6` | `0.00%` |
| 50 | [`50_trench_sally_port.stl`](stl/50_trench_sally_port.stl) | The Crooked Line | `35,052` | `120 × 82 × 100` | `98.4` | `0.00%` |
| 51 | [`51_trench_bend_inner_45deg.stl`](stl/51_trench_bend_inner_45deg.stl) | The Crooked Line | `44,416` | `136 × 114 × 57` | `103.2` | `0.12%` |
| 52 | [`52_trench_bend_outer_45deg.stl`](stl/52_trench_bend_outer_45deg.stl) | The Crooked Line | `42,206` | `126 × 110 × 57` | `93.6` | `0.08%` |

## The Crooked Line

[Download the three pieces](stl/crooked_line.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=crooked#catalog) · [Front and rear views](previews/sheet_11_crooked_line.png)

![Zigzag trench line with a sally port, built from pieces 16, 51, 50, 52, 05, 52, 02, 51 and 17](previews/crooked_line.jpg)

The bends turn the line 45°. The inner bend (51) has its berm on the outside of the turn and the outer bend (52) has its firestep there. Each measures 120 mm along the wall face, the same as a straight section. Two of the same bend make a 90° corner and one of each brings the line back parallel.

The sally port (50) replaces a straight section and lets models walk through the wall. A 40 mm base clears the full passage.

Print upright as supplied with supports off. Use a 0.4 mm nozzle and 0.16–0.20 mm layers. Run `python3 crooked_line.py` to regenerate these three pieces and their ZIP.

## Cinderbrook Farm

[Download the three buildings](stl/cinderbrook_farm.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=farm#catalog) · [Front and rear views](previews/sheet_10_cinderbrook_farm.png)

![Half-timbered farmhouse, threshing barn and grain silo around a yard](previews/cinderbrook_farm.jpg)

Face the open wagon bay and feed store toward the yard. The farmhouse has a 32 mm route through the kitchen. A 40 mm base fits in the barn entrance and a 32 mm base fits in the loading bay.

Print each piece upright as supplied with supports off. Use a 0.4 mm nozzle and 0.16–0.20 mm layers. Run `python3 cinderbrook.py` to regenerate just the three farm buildings.

## Last Vigil Abbey

[Download the three buildings](stl/last_vigil_abbey.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=abbey#catalog) · [Front and rear views](previews/sheet_9_last_vigil_abbey.png)

![West Gatehouse, Chapel of the Vigil and Cloister Infirmary around a courtyard](previews/last_vigil_abbey.jpg)

Set the gatehouse across the approach with the chapel and infirmary facing the courtyard. Leave a 45 mm lane between buildings for a flanking route. A 40 mm base fits through the gate and a 32 mm base fits along the chapel aisle and through each infirmary arch.

Print each building upright as supplied, with supports off. Each is a single piece on a flat base. Use a 0.4 mm nozzle, 0.16–0.20 mm layers, three walls and 10% gyroid infill. Run `python3 last_vigil.py` to regenerate these three STLs alone.

## Blasted Forest

[Download the three forest STLs](stl/blasted_forest.zip) or [browse the forest collection](https://trench-crusade-terrain.onrender.com/?category=forest#catalog).

![Blasted Forest terrain](previews/sheet_8_blasted_forest.png)

Print upright as supplied, with supports off. Each piece has a single flat base. Maximum overhangs from vertical are 28.6° for the copse, 17.2° for the clearing and 28.9° for the barricade. The clearing has space for a 32 mm base.

## The Last Choir — War Organ

![Front and rear of the war organ](previews/war_organ_studio.jpg)

Use the organ as a field chapel objective or cover. Print it upright as supplied in one piece with supports off. The steepest downward-facing surface above the base is 27.7° from vertical. Recommended settings are a 0.4 mm nozzle, 0.16–0.20 mm layers, three walls and 10% gyroid infill.

## Regenerating Locally

```bash
pip install numpy trimesh manifold3d scipy pillow
python3 generate_trench_kit.py
python3 generate_expansion_pack.py
python3 audit_and_render.py
python3 audit_and_render.py --floorless
```
