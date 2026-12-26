# Trench Crusade — Complete Modular FDM, 50 mm Foam-Core & Architectural Terrain Kit (149 STLs)

A complete **32 mm heroic-scale** modular trench warfare terrain, 50 mm XPS foam-core sunken trench works, **5 magnetized lift-off Frontline Street & Syncretic Basilica buildings (`91–93`, `112–123`)**, **Ironbound Crossing 5-piece Fortified Stone & Iron Bridge (`127–131`)**, centerpiece, faction shrine, No-Man's-Land scatter, and **original fan-faction warband** (**The Order of the Iron Knell**, `75–90`) collection engineered for **support-free FDM 3D printing** and **Trench Crusade v1.0.2** tabletop rules (including `3"+ / 76+ mm` elevated playable decks for Elevation & Diving Charge bonuses, LoS blockers, Dangerous/Difficult terrain zones, and scenario objectives).

Every freestanding modular trench wall (`01–06`, `15–18`, `26`, `29`, `66–68`) shares an identical cross-section at its connecting ends (`34 mm` firestep fitting 25–32 mm round bases, `12 mm` wall core, `36 mm` sloped No-Man's-Land mud berm), while the **`FC-50` 50 mm Foam-Core Sunken Trench Works (`50–65`, plus Iron Knell Belfry Wall `80`)** and **Ironbound Crossing Bridge (`127–131`)** match standard **50 mm (2") XPS foam blocks**.

## Deploy Interactive 3D Showcase on Render

[![Deploy to Render](https://render.com/images/deploy-to-render-button.svg)](https://render.com/deploy?repo=https://github.com/tom-landy/stn_vat)

Deploy [`render.yaml`](render.yaml) as a **free Render Static Site** featuring a live browser Three.js 3D STL viewer (with real-time `>52°` overhang heatmap, wireframe, and filament previews) plus 1-click `.zip` kit bundle downloads for all **14 active terrain kits** (`133` catalogue STLs).

### Website Layout & New Releases

When adding a new terrain section or kit to `site/`:
1. **Top Hero Spotlight (`.hero-plate`):** Keep **Frontline Street & Syncretic Basilica** (`previews/frontline_street.jpg`) as the default hero header image unless explicitly asked to replace it with a major new flagship.
2. **Launch in wide format:** Present the newest release in **wide full-width format** (`launch: true` / `.is-wide`, spanning all 3 columns) at the top of `#kits` while it is the latest addition.
3. **Move to the 3-column grid when replaced:** Once an even newer release takes over the wide spotlight, rotate the previous release into the standard **3-column vertical card grid** (`.kits-stack`, with pieces opening in `#kit-modal`).

## Building floors

The [building catalog](https://trench-crusade-terrain.onrender.com/?category=buildings#catalog) defaults to **No floor**. Choose **With floor** in the catalog or 3D inspector to switch back to the original files. The choice applies to individual STLs, each set with a building and the full kit. Your browser remembers it.

- [All eleven floorless buildings](stl/floorless/buildings.zip) include the ruined chapel apse (21), [Last Vigil Abbey](stl/floorless/last_vigil_abbey.zip) (44–46), [Cinderbrook Farm](stl/floorless/cinderbrook_farm.zip) (47–49) and the four buildings from [Blackbell Junction](stl/floorless/blackbell_junction.zip) (69–71 and 73).
- [Pieces 01–07, 15–33, 41–68, 91–93, 112–123 & 127–133 with floorless buildings](stl/floorless/terrain_kit.zip) (`78.88 MB`, `76` STLs) includes the other 69 models unchanged. Blackbell Junction, the Deep Cut and the scatter set have their own ZIPs, which keeps every file under GitHub's 100 MB limit.

Print upright as supplied. The walls sit directly on the mat. Fittings attach to the walls, and the rebuilt apse retains its elevated choir balcony. Use `python3 floorless_buildings.py` after generating the originals to rebuild just the floorless versions and ZIPs.

### Thinner exterior walls

The Abbey, Farm, Blackbell, Frontline Street and Syncretic Basilica buildings (`91–93`, `112–123`) use 4.8 mm stone cores and 3.6 mm timber cores, plus raised detail. The tank, buttresses and corner posts have their own dimensions. The changes leave the modular trench joints and firesteps untouched. For matching older prints, [download the earlier Abbey and Farm buildings](stl/original_farm_abbey.zip) with 8 mm stone and 6 mm timber cores, both with and without floors.

## Master Bundle with Floors & Contact Sheets

- **Download pieces `01–07`, `15–33`, `41–68`, `91–93`, `112–123` & `127–133` (76 STLs · 79.43 MB):** [`trench_crusade_fdm_terrain_kit.zip`](trench_crusade_fdm_terrain_kit.zip)
- **Download Scatter & Objectives (`08–14`, `34–40` and `134–143`, 24 STLs · 36.52 MB):** [`stl/scatter_and_objectives.zip`](stl/scatter_and_objectives.zip), or [ready-packed bed plates](#scatter-and-objectives-0814-3440-and-134143)
- **Download Objective Markers (`144–149`, 7.18 MB):** [`stl/objective_markers.zip`](stl/objective_markers.zip), or [all six on one plate](stl/plates/objective_markers_plate.3mf)
- **Download Blackbell Junction (`69–74`, 20.79 MB):** [`stl/blackbell_junction.zip`](stl/blackbell_junction.zip)
- **Download Ironbound Crossing — 5-Piece Fortified Stone & Iron Bridge (`127–131`, 0.97 MB · 102,572 triangles):** [`stl/fortified_bridge.zip`](stl/fortified_bridge.zip)
- **Download Basilica of the Iron Word — 3-Story Syncretic Orthodox War-Basilica (`121–123` and door `133`, 12.69 MB · 956,126 triangles):** [`stl/syncretic_basilica.zip`](stl/syncretic_basilica.zip)
- **Download Frontline Street & Basilica — all 5 Magnetized Lift-Off Buildings (`91–93`, `112–123` and doors `132–133`, 55.91 MB · 4,322,522 triangles):** [`stl/frontline_street.zip`](stl/frontline_street.zip)
- **Download The Deep Cut (`94–111`, 54.07 MB · 3,792,816 triangles):** [`stl/deep_cut.zip`](stl/deep_cut.zip), plus [its junction, sap head and footbridge](stl/deep_cut_links.zip) (`124–126`, 7.33 MB). It has its own ZIPs because one file holding everything would pass GitHub's 100 MB limit.
- **Download Original Faction: The Order of the Iron Knell (`75–90`, 29.30 MB · 1,959,798 triangles):** [`stl/iron_knell.zip`](stl/iron_knell.zip)
- **Download 16-piece 50 mm Foam-Core Trench Works (`50–65`, 7.49 MB · 425,844 triangles):** [`stl/foam_trench_works.zip`](stl/foam_trench_works.zip)

![Battlefield Assembly](previews/diorama_assembly.jpg)
![Part 1: Modular Walls & 90° Corner](previews/sheet_1_walls_and_corner.png)
![Part 2: Bunker, Breach, Duckboards & Barricade](previews/sheet_2_bunker_breach_scatter.png)
![Part 3: No-Man's-Land Scatter](previews/sheet_3_no_mans_land_scatter.png)
![Part 4: Complete Trench Network & Traversal](previews/sheet_4_trench_network.png)
![Part 5: 3"+ Verticality & Battlefield Centerpieces](previews/sheet_5_centerpieces.png)
![Part 6: Faction Shrines & Fortifications](previews/sheet_6_faction_terrain.png)
![Part 7: Obstacles, Hazards & Scenario Objectives](previews/sheet_7_obstacles_objectives.png)

## Complete 149-STL High-Polygon Audit Manifest

All **149 STLs** are verified **100% watertight, single-shell (`1` connected component), dead-flat on `Z = 0`**, and **support-free** for standard `0.4 mm` FDM nozzles.

| # | STL File | Category / Faction | Triangles | Dimensions (mm) | Bed (cm²) | Overhang >52° |
|---|---|---|---:|---|---:|---:|
| 01 | [`01_wall_corrugated_iron.stl`](stl/01_wall_corrugated_iron.stl) | Trench Network | `38,948` | `120 × 82 × 57` | `98.4` | `0.53%` |
| 02 | [`02_wall_heavy_timber.stl`](stl/02_wall_heavy_timber.stl) | Trench Network | `26,202` | `120 × 83 × 57` | `98.4` | `0.29%` |
| 03 | [`03_wall_gothic_concrete.stl`](stl/03_wall_gothic_concrete.stl) | Trench Network | `16,046` | `120 × 83 × 60` | `98.4` | `0.57%` |
| 04 | [`04_corner_90deg_corrugated.stl`](stl/04_corner_90deg_corrugated.stl) | Trench Network | `41,520` | `110 × 110 × 57` | `111.8` | `0.43%` |
| 05 | [`05_bunker_embrasure_wall.stl`](stl/05_bunker_embrasure_wall.stl) | Trench Network | `13,764` | `120 × 82 × 64` | `98.4` | `0.01%` |
| 06 | [`06_wall_breached_damaged.stl`](stl/06_wall_breached_damaged.stl) | Trench Network | `29,810` | `120 × 83 × 53` | `98.4` | `0.10%` |
| 07 | [`07_duckboard_floor_tile.stl`](stl/07_duckboard_floor_tile.stl) | Trench Network | `19,488` | `120 × 70 × 7` | `84.0` | `0.00%` |
| 08 | [`08_scatter_sandbag_barricade.stl`](stl/08_scatter_sandbag_barricade.stl) | Scatter | `82,574` | `92 × 39 × 30` | `30.3` | `1.44%` |
| 09 | [`09_scatter_shell_crater.stl`](stl/09_scatter_shell_crater.stl) | Scatter | `118,218` | `119 × 102 × 28` | `102.0` | `0.35%` |
| 10 | [`10_scatter_barbed_wire_entanglement.stl`](stl/10_scatter_barbed_wire_entanglement.stl) | Scatter | `103,036` | `109 × 46 × 28` | `40.6` | `0.48%` |
| 11 | [`11_scatter_ammo_crates_supply.stl`](stl/11_scatter_ammo_crates_supply.stl) | Scatter | `89,810` | `78 × 58 × 37` | `37.3` | `0.77%` |
| 12 | [`12_scatter_grave_crosses_cairn.stl`](stl/12_scatter_grave_crosses_cairn.stl) | Scatter | `90,056` | `89 × 59 × 49` | `42.5` | `1.31%` |
| 13 | [`13_scatter_artillery_shell_pile.stl`](stl/13_scatter_artillery_shell_pile.stl) | Scatter | `101,504` | `84 × 57 × 37` | `39.3` | `1.49%` |
| 14 | [`14_scatter_ruined_shrine_pillar.stl`](stl/14_scatter_ruined_shrine_pillar.stl) | Scatter | `119,310` | `75 × 67 × 62` | `41.6` | `0.31%` |
| 15 | [`15_trench_corner_outer_90deg.stl`](stl/15_trench_corner_outer_90deg.stl) | Trench Network | `49,580` | `110 × 110 × 57` | `113.2` | `0.19%` |
| 16 | [`16_trench_endcap_left.stl`](stl/16_trench_endcap_left.stl) | Trench Network | `13,034` | `62 × 82 × 56` | `48.4` | `0.22%` |
| 17 | [`17_trench_endcap_right.stl`](stl/17_trench_endcap_right.stl) | Trench Network | `13,034` | `62 × 82 × 56` | `48.4` | `0.22%` |
| 18 | [`18_trench_assault_steps_ladder.stl`](stl/18_trench_assault_steps_ladder.stl) | Trench Network | `25,194` | `120 × 83 × 53` | `98.4` | `0.37%` |
| 19 | [`19_trench_crossing_bridge.stl`](stl/19_trench_crossing_bridge.stl) | Trench Network | `19,646` | `130 × 56 × 12` | `71.3` | `0.24%` |
| 20 | [`20_centerpiece_hex_pillbox_bunker.stl`](stl/20_centerpiece_hex_pillbox_bunker.stl) | 3"+ Centerpiece (New Antioch) | `27,340` | `144 × 144 × 90` | `162.0` | `0.67%` |
| 21 | [`21_centerpiece_ruined_chapel_apse.stl`](stl/21_centerpiece_ruined_chapel_apse.stl) | 3"+ Centerpiece (Ruined Chapel) | `36,718` | `137 × 105 × 111` | `115.3` | `0.18%` |
| 22 | [`22_centerpiece_sniper_watchtower.stl`](stl/22_centerpiece_sniper_watchtower.stl) | 3"+ Centerpiece (Watchtower) | `29,256` | `108 × 109 × 104` | `91.8` | `0.65%` |
| 23 | [`23_centerpiece_derelict_tank_wreck.stl`](stl/23_centerpiece_derelict_tank_wreck.stl) | Centerpiece (Steel Necropolis) | `16,580` | `132 × 85 × 61` | `88.8` | `1.08%` |
| 24 | [`24_centerpiece_mortar_emplacement.stl`](stl/24_centerpiece_mortar_emplacement.stl) | Centerpiece (Artillery) | `31,548` | `116 × 104 × 43` | `94.9` | `1.22%` |
| 25 | [`25_centerpiece_artillery_howitzer.stl`](stl/25_centerpiece_artillery_howitzer.stl) | Centerpiece (New Antioch) | `17,402` | `118 × 74 × 61` | `67.7` | `0.88%` |
| 26 | [`26_faction_sultanate_iron_wall.stl`](stl/26_faction_sultanate_iron_wall.stl) | Iron Sultanate | `14,400` | `120 × 82 × 62` | `98.4` | `0.40%` |
| 27 | [`27_faction_sultanate_alchemical_brazier.stl`](stl/27_faction_sultanate_alchemical_brazier.stl) | Iron Sultanate | `14,678` | `78 × 78 × 66` | `47.7` | `1.03%` |
| 28 | [`28_faction_heretic_obelisk_pyramid.stl`](stl/28_faction_heretic_obelisk_pyramid.stl) | Heretic Legions (3.5") | `18,934` | `108 × 108 × 90` | `92.3` | `0.03%` |
| 29 | [`29_faction_heretic_trench_wall.stl`](stl/29_faction_heretic_trench_wall.stl) | Heretic Legions | `13,880` | `120 × 82 × 67` | `98.4` | `0.21%` |
| 30 | [`30_faction_black_grail_blight_pool.stl`](stl/30_faction_black_grail_blight_pool.stl) | Cult of the Black Grail | `20,020` | `109 × 94 × 29` | `78.5` | `0.35%` |
| 31 | [`31_faction_black_grail_ossuary_well.stl`](stl/31_faction_black_grail_ossuary_well.stl) | Cult of the Black Grail | `16,828` | `75 × 74 × 58` | `43.1` | `0.58%` |
| 32 | [`32_faction_pilgrim_calvary_cross.stl`](stl/32_faction_pilgrim_calvary_cross.stl) | Trench Pilgrims (3.9") | `14,750` | `84 × 76 × 98` | `50.7` | `0.28%` |
| 33 | [`33_faction_court_infernal_altar.stl`](stl/33_faction_court_infernal_altar.stl) | Court of the Serpent | `17,010` | `97 × 85 × 66` | `63.3` | `0.93%` |
| 34 | [`34_obstacle_dragons_teeth_row.stl`](stl/34_obstacle_dragons_teeth_row.stl) | Obstacle | `92,252` | `120 × 54 × 40` | `53.2` | `0.69%` |
| 35 | [`35_obstacle_czech_hedgehogs.stl`](stl/35_obstacle_czech_hedgehogs.stl) | Obstacle (Dangerous) | `81,684` | `110 × 49 × 40` | `44.8` | `0.60%` |
| 36 | [`36_objective_field_radio_post.stl`](stl/36_objective_field_radio_post.stl) | Scenario Objective | `115,310` | `81 × 65 × 84` | `43.2` | `0.66%` |
| 37 | [`37_objective_reliquary_chest_shrine.stl`](stl/37_objective_reliquary_chest_shrine.stl) | Scenario Objective | `116,816` | `65 × 57 × 44` | `31.0` | `0.66%` |
| 38 | [`38_obstacle_mud_sump_duckboard.stl`](stl/38_obstacle_mud_sump_duckboard.stl) | Difficult / Dangerous | `108,512` | `116 × 89 × 28` | `86.6` | `1.53%` |
| 39 | [`39_scatter_trench_dugout_entrance.stl`](stl/39_scatter_trench_dugout_entrance.stl) | Scatter / Spawn Portal | `118,086` | `105 × 82 × 61` | `70.5` | `1.23%` |
| 40 | [`40_objective_war_organ.stl`](stl/40_objective_war_organ.stl) | Scenario Objective | `31,948` | `104 × 60 × 108` | `62.4` | `0.00%` |
| 41 | [`41_forest_shattered_copse.stl`](stl/41_forest_shattered_copse.stl) | Blasted Forest | `18,840` | `121 × 70 × 93` | `65.0` | `0.00%` |
| 42 | [`42_forest_shell_torn_clearing.stl`](stl/42_forest_shell_torn_clearing.stl) | Blasted Forest | `9,292` | `123 × 105 × 49` | `98.2` | `0.00%` |
| 43 | [`43_forest_deadfall_barricade.stl`](stl/43_forest_deadfall_barricade.stl) | Blasted Forest | `15,034` | `136 × 66 × 58` | `68.5` | `0.00%` |
| 44 | [`44_abbey_gatehouse.stl`](stl/44_abbey_gatehouse.stl) | Last Vigil Abbey | `23,972` | `158 × 96 × 118` | `151.7` | `0.00%` |
| 45 | [`45_abbey_chapel.stl`](stl/45_abbey_chapel.stl) | Last Vigil Abbey | `17,542` | `124 × 146 × 122` | `181.0` | `0.00%` |
| 46 | [`46_abbey_infirmary.stl`](stl/46_abbey_infirmary.stl) | Last Vigil Abbey | `15,824` | `166 × 104 × 106` | `172.6` | `0.00%` |
| 47 | [`47_farm_farmhouse.stl`](stl/47_farm_farmhouse.stl) | Cinderbrook Farm | `15,680` | `148 × 112 × 110` | `165.8` | `0.00%` |
| 48 | [`48_farm_threshing_barn.stl`](stl/48_farm_threshing_barn.stl) | Cinderbrook Farm | `25,966` | `144 × 148 × 107` | `213.1` | `0.00%` |
| 49 | [`49_farm_silo_feed_store.stl`](stl/49_farm_silo_feed_store.stl) | Cinderbrook Farm | `26,464` | `164 × 104 × 116` | `170.6` | `0.00%` |
| 50 | [`50_fc_wall_corrugated_revetment.stl`](stl/50_fc_wall_corrugated_revetment.stl) | 50mm Foam-Core (Wall) | `35,746` | `120 × 47 × 61` | `55.1` | `1.35%` |
| 51 | [`51_fc_wall_timber_cribbing.stl`](stl/51_fc_wall_timber_cribbing.stl) | 50mm Foam-Core (Wall) | `21,552` | `120 × 48 × 68` | `55.1` | `1.66%` |
| 52 | [`52_fc_wall_riveted_steel_bulkhead.stl`](stl/52_fc_wall_riveted_steel_bulkhead.stl) | 50mm Foam-Core (Wall) | `14,256` | `120 × 46 × 62` | `55.3` | `0.64%` |
| 53 | [`53_fc_wall_gothic_buttress_revetment.stl`](stl/53_fc_wall_gothic_buttress_revetment.stl) | 50mm Foam-Core (Wall) | `13,192` | `120 × 46 × 63` | `55.3` | `0.94%` |
| 54 | [`54_fc_wall_half_spacer_60mm.stl`](stl/54_fc_wall_half_spacer_60mm.stl) | 50mm Foam-Core (60 mm Ladder) | `15,234` | `60 × 47 × 56` | `27.5` | `0.81%` |
| 55 | [`55_fc_corner_inner_90deg.stl`](stl/55_fc_corner_inner_90deg.stl) | 50mm Foam-Core (Inner 90°) | `53,022` | `106 × 106 × 60` | `56.9` | `1.35%` |
| 56 | [`56_fc_corner_outer_90deg.stl`](stl/56_fc_corner_outer_90deg.stl) | 50mm Foam-Core (Outer 90°) | `45,544` | `106 × 106 × 60` | `76.1` | `0.18%` |
| 57 | [`57_fc_corner_outer_45deg.stl`](stl/57_fc_corner_outer_45deg.stl) | 50mm Foam-Core (Outer 45°) | `32,476` | `121 × 83 × 60` | `56.3` | `0.15%` |
| 58 | [`58_fc_bunker_dugout_facade.stl`](stl/58_fc_bunker_dugout_facade.stl) | 50mm Foam-Core (Dugout Door) | `30,540` | `120 × 46 × 62` | `55.3` | `0.63%` |
| 59 | [`59_fc_mg_firing_bay_embrasure.stl`](stl/59_fc_mg_firing_bay_embrasure.stl) | 50mm Foam-Core (MG Bay) | `27,762` | `120 × 46 × 67` | `55.3` | `0.34%` |
| 60 | [`60_fc_assault_stairs_exit.stl`](stl/60_fc_assault_stairs_exit.stl) | 50mm Foam-Core (Assault Stairs) | `19,494` | `120 × 51 × 56` | `58.4` | `0.46%` |
| 61 | [`61_fc_breached_collapsed_wall.stl`](stl/61_fc_breached_collapsed_wall.stl) | 50mm Foam-Core (Breach) | `20,128` | `120 × 52 × 62` | `60.1` | `0.55%` |
| 62 | [`62_fc_trench_floor_straight_90mm.stl`](stl/62_fc_trench_floor_straight_90mm.stl) | 50mm Foam-Core (90 mm Floor) | `31,334` | `120 × 90 × 8` | `108.0` | `0.02%` |
| 63 | [`63_fc_trench_floor_t_junction.stl`](stl/63_fc_trench_floor_t_junction.stl) | 50mm Foam-Core (Crossroads) | `28,704` | `120 × 120 × 8` | `144.0` | `0.00%` |
| 64 | [`64_fc_foam_top_parapet_cap.stl`](stl/64_fc_foam_top_parapet_cap.stl) | 50mm Foam-Core (Foam Cap) | `14,004` | `120 × 44 × 21` | `52.8` | `0.74%` |
| 65 | [`65_fc_trench_span_bridge_heavy.stl`](stl/65_fc_trench_span_bridge_heavy.stl) | 50mm Foam-Core (150 mm Bridge) | `22,856` | `150 × 68 × 14` | `102.0` | `0.00%` |
| 66 | [`66_trench_sally_port.stl`](stl/66_trench_sally_port.stl) | The Crooked Line | `35,052` | `120 × 82 × 100` | `98.4` | `0.00%` |
| 67 | [`67_trench_bend_inner_45deg.stl`](stl/67_trench_bend_inner_45deg.stl) | The Crooked Line | `44,416` | `136 × 114 × 57` | `103.2` | `0.12%` |
| 68 | [`68_trench_bend_outer_45deg.stl`](stl/68_trench_bend_outer_45deg.stl) | The Crooked Line | `42,206` | `126 × 110 × 57` | `93.6` | `0.08%` |
| 69 | [`69_rail_station.stl`](stl/69_rail_station.stl) | Blackbell Junction | `256,352` | `168 × 104 × 131` | `174.7` | `1.99%` |
| 70 | [`70_rail_freight_shed.stl`](stl/70_rail_freight_shed.stl) | Blackbell Junction | `260,560` | `148 × 160 × 109` | `236.8` | `1.10%` |
| 71 | [`71_rail_water_tower.stl`](stl/71_rail_water_tower.stl) | Blackbell Junction | `232,966` | `110 × 110 × 113` | `121.0` | `2.65%` |
| 72 | [`72_rail_bombed_carriage.stl`](stl/72_rail_bombed_carriage.stl) | Blackbell Junction | `257,598` | `227 × 54 × 81` | `80.8` | `2.14%` |
| 73 | [`73_rail_grand_concourse.stl`](stl/73_rail_grand_concourse.stl) | Blackbell Junction | `290,514` | `240.1 × 180.1 × 157.5` | `432.0` | `1.57%` |
| 74 | [`74_rail_steam_shunter.stl`](stl/74_rail_steam_shunter.stl) | Blackbell Junction | `251,314` | `163 × 57 × 112` | `52.6` | `2.13%` |
| 75 | [`75_knell_bell_master_warden.stl`](stl/75_knell_bell_master_warden.stl) | Order of the Iron Knell (32 mm Leader) | `118,622` | `32 × 32 × 55` | `8.0` | `2.64%` |
| 76 | [`76_knell_clapper_penitent.stl`](stl/76_knell_clapper_penitent.stl) | Order of the Iron Knell (25 mm Trooper) | `117,708` | `25 × 25 × 40` | `4.9` | `3.33%` |
| 77 | [`77_knell_belfry_anchorite.stl`](stl/77_knell_belfry_anchorite.stl) | Order of the Iron Knell (50 mm Mech) | `183,878` | `50 × 50 × 88` | `19.6` | `2.74%` |
| 78 | [`78_knell_resonance_mortar_team.stl`](stl/78_knell_resonance_mortar_team.stl) | Order of the Iron Knell (60 mm Artillery) | `215,344` | `60 × 60 × 48` | `28.3` | `2.33%` |
| 79 | [`79_knell_great_belfry_shrine.stl`](stl/79_knell_great_belfry_shrine.stl) | Order of the Iron Knell (3"+ Shrine) | `311,516` | `115 × 109 × 130` | `120.9` | `0.88%` |
| 80 | [`80_knell_modular_belfry_wall.stl`](stl/80_knell_modular_belfry_wall.stl) | Order of the Iron Knell (FC-50 Wall) | `219,784` | `120 × 47 × 82` | `54.0` | `0.56%` |
| 81 | [`81_knell_cantor.stl`](stl/81_knell_cantor.stl) | Order of the Iron Knell (32 mm Elite) | `85,150` | `32 × 32 × 54` | `8.0` | `1.85%` |
| 82 | [`82_knell_long_toll_marksman.stl`](stl/82_knell_long_toll_marksman.stl) | Order of the Iron Knell (25 mm Elite) | `74,074` | `25 × 25 × 38` | `4.9` | `2.07%` |
| 83 | [`83_knell_sexton_shield_bearer.stl`](stl/83_knell_sexton_shield_bearer.stl) | Order of the Iron Knell (32 mm Heavy) | `92,128` | `32 × 32 × 45` | `8.0` | `3.36%` |
| 84 | [`84_knell_penitent_signaller.stl`](stl/84_knell_penitent_signaller.stl) | Order of the Iron Knell (25 mm Core) | `71,542` | `25 × 25 × 40` | `4.9` | `2.59%` |
| 85 | [`85_knell_penitent_bayonet.stl`](stl/85_knell_penitent_bayonet.stl) | Order of the Iron Knell (25 mm Core) | `74,898` | `25 × 25 × 38` | `4.9` | `2.91%` |
| 86 | [`86_knell_penitent_raider.stl`](stl/86_knell_penitent_raider.stl) | Order of the Iron Knell (25 mm Core) | `77,126` | `25 × 25 × 39` | `4.9` | `2.35%` |
| 87 | [`87_knell_penitent_bomber.stl`](stl/87_knell_penitent_bomber.stl) | Order of the Iron Knell (25 mm Core) | `76,456` | `25 × 25 × 42` | `4.9` | `3.38%` |
| 88 | [`88_knell_penitent_toller.stl`](stl/88_knell_penitent_toller.stl) | Order of the Iron Knell (25 mm Core) | `76,298` | `27 × 25 × 62` | `4.9` | `2.69%` |
| 89 | [`89_knell_anointer.stl`](stl/89_knell_anointer.stl) | Order of the Iron Knell (25 mm Medic) | `77,158` | `25 × 25 × 38` | `4.9` | `2.36%` |
| 90 | [`90_knell_furnace_penitent.stl`](stl/90_knell_furnace_penitent.stl) | Order of the Iron Knell (32 mm Specialist) | `88,116` | `32 × 32 × 42` | `8.0` | `3.20%` |
| 91 | [`91_townhouse_ground_floor.stl`](stl/91_townhouse_ground_floor.stl) | Fortified Townhouse (Ground · 6×2 Magnets) | `312,416` | `163 × 134 × 76` | `191.7` | `0.92%` |
| 92 | [`92_townhouse_second_floor.stl`](stl/92_townhouse_second_floor.stl) | Fortified Townhouse (2nd Floor · 3.1" Deck) | `287,718` | `156 × 132 × 72` | `171.7` | `0.90%` |
| 93 | [`93_townhouse_attic_roof.stl`](stl/93_townhouse_attic_roof.stl) | Fortified Townhouse (Ruined Attic · 6" Deck) | `292,954` | `155 × 131 × 112` | `154.1` | `0.42%` |
| 94 | [`94_deep_straight_wattle.stl`](stl/94_deep_straight_wattle.stl) | The Deep Cut (Wattle Straight) | `210,622` | `120 × 60 × 50` | `71.3` | `1.36%` |
| 95 | [`95_deep_straight_iron.stl`](stl/95_deep_straight_iron.stl) | The Deep Cut (Corrugated Iron Straight) | `244,842` | `120 × 60 × 50` | `71.3` | `0.98%` |
| 96 | [`96_deep_straight_flooded.stl`](stl/96_deep_straight_flooded.stl) | The Deep Cut (Flooded Sandbag Straight) | `244,624` | `120 × 60 × 50` | `71.3` | `0.85%` |
| 97 | [`97_deep_ladder_60mm.stl`](stl/97_deep_ladder_60mm.stl) | The Deep Cut (Ladder Section (60 mm)) | `140,794` | `60 × 60 × 56` | `35.6` | `1.22%` |
| 98 | [`98_deep_corner.stl`](stl/98_deep_corner.stl) | The Deep Cut (Corner) | `290,182` | `120 × 120 × 50` | `106.9` | `0.94%` |
| 99 | [`99_deep_dogleg.stl`](stl/99_deep_dogleg.stl) | The Deep Cut (Dog-Leg) | `263,576` | `120 × 120 × 50` | `106.9` | `0.92%` |
| 100 | [`100_deep_t_junction.stl`](stl/100_deep_t_junction.stl) | The Deep Cut (T-Junction) | `293,234` | `120 × 120 × 50` | `107.1` | `0.74%` |
| 101 | [`101_deep_steps.stl`](stl/101_deep_steps.stl) | The Deep Cut (Steps to Open Ground) | `245,802` | `120 × 60 × 50` | `71.1` | `0.82%` |
| 102 | [`102_deep_fire_bay.stl`](stl/102_deep_fire_bay.stl) | The Deep Cut (Fire Bay) | `341,712` | `120 × 120 × 65` | `142.9` | `0.83%` |
| 103 | [`103_deep_dugout.stl`](stl/103_deep_dugout.stl) | The Deep Cut (Dugout) | `338,466` | `120 × 120 × 50` | `142.9` | `1.19%` |
| 104 | [`104_deep_log_roof.stl`](stl/104_deep_log_roof.stl) | The Deep Cut (Log and Sandbag Roof) | `176,292` | `120 × 73 × 24` | `83.6` | `1.86%` |
| 105 | [`105_deep_gun_pit.stl`](stl/105_deep_gun_pit.stl) | The Deep Cut (Gun Pit) | `319,610` | `120 × 120 × 50` | `142.8` | `0.96%` |
| 106 | [`106_deep_cave_in.stl`](stl/106_deep_cave_in.stl) | The Deep Cut (Cave-In) | `246,308` | `120 × 60 × 50` | `71.3` | `0.92%` |
| 107 | [`107_deep_parapet_bags.stl`](stl/107_deep_parapet_bags.stl) | The Deep Cut (Sandbag Parapet (120 mm)) | `107,560` | `120 × 30 × 17` | `34.0` | `0.55%` |
| 108 | [`108_deep_parapet_wire.stl`](stl/108_deep_parapet_wire.stl) | The Deep Cut (Wired Parapet (120 mm)) | `121,982` | `120 × 32 × 26` | `34.6` | `0.83%` |
| 109 | [`109_deep_parapet_outer_corner.stl`](stl/109_deep_parapet_outer_corner.stl) | The Deep Cut (Outside Corner Parapet) | `61,042` | `33 × 33 × 19` | `10.7` | `0.73%` |
| 110 | [`110_deep_parapet_inner_corner.stl`](stl/110_deep_parapet_inner_corner.stl) | The Deep Cut (Inside Corner Parapet) | `81,012` | `56 × 56 × 16` | `23.4` | `1.23%` |
| 111 | [`111_deep_parapet_half.stl`](stl/111_deep_parapet_half.stl) | The Deep Cut (Sandbag Parapet (60 mm)) | `65,156` | `60 × 30 × 21` | `17.0` | `0.82%` |
| 112 | [`112_apothecary_ground_floor.stl`](stl/112_apothecary_ground_floor.stl) | Frontline Street · Apothecary (Ground) | `253,012` | `129 × 161 × 76` | `178.9` | `0.88%` |
| 113 | [`113_apothecary_second_floor.stl`](stl/113_apothecary_second_floor.stl) | Frontline Street · Apothecary (3.1" Deck) | `252,528` | `124 × 156 × 72` | `159.4` | `0.96%` |
| 114 | [`114_apothecary_attic_roof.stl`](stl/114_apothecary_attic_roof.stl) | Frontline Street · Apothecary (Stepped Gable) | `260,118` | `124 × 154 × 102` | `152.8` | `0.52%` |
| 115 | [`115_tavern_ground_floor.stl`](stl/115_tavern_ground_floor.stl) | Frontline Street · Black Chalice Tavern (Ground) | `252,898` | `183 × 127 × 76` | `204.0` | `0.87%` |
| 116 | [`116_tavern_second_floor.stl`](stl/116_tavern_second_floor.stl) | Frontline Street · Black Chalice Tavern (3.1" Deck) | `262,732` | `180 × 124 × 72` | `187.0` | `0.92%` |
| 117 | [`117_tavern_attic_roof.stl`](stl/117_tavern_attic_roof.stl) | Frontline Street · Black Chalice Tavern (Dormer Loft) | `275,738` | `179 × 123 × 106` | `171.7` | `0.58%` |
| 118 | [`118_belltower_ground_arch.stl`](stl/118_belltower_ground_arch.stl) | Frontline Street · Bell-Tower Gatehouse (Arch) | `256,738` | `125 × 133 × 76` | `140.2` | `0.70%` |
| 119 | [`119_belltower_second_guardroom.stl`](stl/119_belltower_second_guardroom.stl) | Frontline Street · Bell-Tower Gatehouse (3.1" Deck) | `280,530` | `124 × 124 × 72` | `123.4` | `1.11%` |
| 120 | [`120_belltower_belfry_spire.stl`](stl/120_belltower_belfry_spire.stl) | Frontline Street · Bell-Tower Gatehouse (Spire) | `266,006` | `127 × 127 × 151` | `128.9` | `1.05%` |
| 121 | [`121_basilica_ground_nave.stl`](stl/121_basilica_ground_nave.stl) | Basilica of the Iron Word (Ground Nave & Apse) | `271,894` | `208 × 161 × 76` | `280.7` | `1.55%` |
| 122 | [`122_basilica_second_gallery.stl`](stl/122_basilica_second_gallery.stl) | Basilica of the Iron Word (3.1" Gallery Deck) | `281,090` | `207 × 159 × 72` | `206.7` | `1.51%` |
| 123 | [`123_basilica_cupola_dome.stl`](stl/123_basilica_cupola_dome.stl) | Basilica of the Iron Word (Octagonal Dome & Dish) | `298,104` | `177 × 161 × 146` | `235.0` | `1.89%` |
| 124 | [`124_deep_junction_fc50.stl`](stl/124_deep_junction_fc50.stl) | The Deep Cut (FC-50 Junction) | `241,358` | `180 × 46 × 55` | `81.1` | `0.86%` |
| 125 | [`125_deep_sap_head.stl`](stl/125_deep_sap_head.stl) | The Deep Cut (Sap Head) | `145,086` | `60 × 60 × 50` | `35.5` | `0.89%` |
| 126 | [`126_deep_footbridge.stl`](stl/126_deep_footbridge.stl) | The Deep Cut (Footbridge) | `105,774` | `45 × 108 × 22` | `46.2` | `0.57%` |
| 127 | [`127_bridge_ramp_approach.stl`](stl/127_bridge_ramp_approach.stl) | Ironbound Crossing (Approach Ramp) | `12,482` | `131 × 115 × 71` | `143.4` | `1.01%` |
| 128 | [`128_bridge_arch_span_intact.stl`](stl/128_bridge_arch_span_intact.stl) | Ironbound Crossing (Intact 150 mm Arch Span) | `23,856` | `150 × 138 × 71` | `64.8` | `2.75%` |
| 129 | [`129_bridge_arch_span_breached.stl`](stl/129_bridge_arch_span_breached.stl) | Ironbound Crossing (Breached Girder Span) | `29,202` | `150 × 138 × 71` | `114.7` | `3.39%` |
| 130 | [`130_bridge_guardhouse_tower.stl`](stl/130_bridge_guardhouse_tower.stl) | Ironbound Crossing (Guardhouse Tower) | `22,382` | `108 × 122 × 118` | `111.6` | `1.16%` |
| 131 | [`131_bridge_canal_pier_buttress.stl`](stl/131_bridge_canal_pier_buttress.stl) | Ironbound Crossing (Canal Pier Buttress) | `14,650` | `120 × 78 × 62` | `82.2` | `0.48%` |
| 132 | [`132_door_barricade_street.stl`](stl/132_door_barricade_street.stl) | Frontline Street (Door Barricade, Street) | `113,008` | `37 × 19 × 51` | `4.5` | `2.34%` |
| 133 | [`133_door_barricade_basilica.stl`](stl/133_door_barricade_basilica.stl) | Frontline Street (Door Barricade, Basilica) | `105,038` | `42 × 19 × 52` | `5.1` | `2.99%` |
| 134 | [`134_scatter_machine_gun_nest.stl`](stl/134_scatter_machine_gun_nest.stl) | Scatter | `121,878` | `96 × 82 × 26` | `63.6` | `1.21%` |
| 135 | [`135_scatter_bogged_supply_cart.stl`](stl/135_scatter_bogged_supply_cart.stl) | Scatter | `131,926` | `107 × 67 × 27` | `56.9` | `2.09%` |
| 136 | [`136_scatter_field_kitchen.stl`](stl/136_scatter_field_kitchen.stl) | Scatter | `124,992` | `86 × 61 × 61` | `44.0` | `1.64%` |
| 137 | [`137_scatter_standing_orders_board.stl`](stl/137_scatter_standing_orders_board.stl) | Scatter | `104,262` | `81 × 39 × 45` | `25.8` | `1.51%` |
| 138 | [`138_scatter_fuel_dump.stl`](stl/138_scatter_fuel_dump.stl) | Scatter | `104,772` | `86 × 60 × 49` | `42.4` | `0.56%` |
| 139 | [`139_scatter_fallen_angel.stl`](stl/139_scatter_fallen_angel.stl) | Scatter | `138,646` | `103 × 74 × 69` | `59.7` | `1.01%` |
| 140 | [`140_scatter_crashed_scout_plane.stl`](stl/140_scatter_crashed_scout_plane.stl) | Scatter | `131,614` | `97 × 69 × 77` | `55.5` | `0.92%` |
| 141 | [`141_scatter_gabion_barricade.stl`](stl/141_scatter_gabion_barricade.stl) | Scatter | `115,856` | `93 × 42 × 37` | `29.4` | `0.59%` |
| 142 | [`142_objective_ossuary_cairn.stl`](stl/142_objective_ossuary_cairn.stl) | Scenario Objective | `138,034` | `62 × 58 × 57` | `29.6` | `1.09%` |
| 143 | [`143_objective_poisoned_well.stl`](stl/143_objective_poisoned_well.stl) | Scenario Objective | `108,576` | `73 × 67 × 58` | `40.0` | `0.76%` |
| 144 | [`144_objective_marker_radio_mast.stl`](stl/144_objective_marker_radio_mast.stl) | Objective Marker | `86,710` | `32 × 32 × 74` | `8.0` | `0.31%` |
| 145 | [`145_objective_marker_ammunition_cache.stl`](stl/145_objective_marker_ammunition_cache.stl) | Objective Marker | `83,556` | `32 × 32 × 25` | `8.0` | `0.65%` |
| 146 | [`146_objective_marker_relic_shrine.stl`](stl/146_objective_marker_relic_shrine.stl) | Objective Marker | `94,856` | `32 × 32 × 45` | `8.0` | `0.24%` |
| 147 | [`147_objective_marker_aid_post.stl`](stl/147_objective_marker_aid_post.stl) | Objective Marker | `84,256` | `32 × 32 × 35` | `8.0` | `0.92%` |
| 148 | [`148_objective_marker_pigeon_loft.stl`](stl/148_objective_marker_pigeon_loft.stl) | Objective Marker | `90,226` | `32 × 32 × 36` | `8.0` | `1.14%` |
| 149 | [`149_objective_marker_unexploded_bomb.stl`](stl/149_objective_marker_unexploded_bomb.stl) | Objective Marker | `85,510` | `32 × 32 × 50` | `8.0` | `0.61%` |

## Ironbound Crossing — Fortified Stone & Iron Bridge (`127–131`)

[Download Bridge Kit — 5 STLs (`0.97 MB`)](stl/fortified_bridge.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=bridge#kits) · [Contact sheet 32](previews/sheet_32_fortified_bridge.png)

![Ironbound Crossing — 5-Piece Modular Fortified Stone & Iron Bridge](previews/fortified_bridge_diorama.jpg)

A **5-piece modular WWI fortified stone river & canal crossing** engineered to work seamlessly **both on 50 mm XPS foam boards** (*The Deep Cut* / *FC-50* — cobblestone roadway sits dead-flush at `Z = 50.0 mm`) **and on flat tabletop battle mats** (using Approach Ramps `127` rising smoothly from `Z = 0` to `Z = 50.0 mm`):
- **Approach Ramp (`127`):** Stepped cobblestone causeway (`86 mm` clear roadway), ashlar wing walls, steel bollards, sandbag checkpoint, riveted steel blast shields, supply crate, and `6 × 2 mm` end-face magnet pockets.
- **Intact Twin-Arch Span (`128`):** `150 mm` fortified stone river bridge with projecting triangular cutwater piers, support-free `<=47°` vaulted arches, parapet firing embrasures, WWI iron repair plates, sandbags, and `6 × 2 mm` magnet pockets at both ends.
- **Breached Girder Span (`129`):** Interchangeable artillery-cratered span with a blown-out right arch and south parapet, twin riveted steel I-beam girders with 45° knee-braces, hasty timber assault planks (`32 mm` crossing), riverbed rubble, and sandbag barricade.
- **Bridgehead Guardhouse Tower (`130`):** `110 mm`-wide pass-through toll/bastion gatehouse (`48 mm` archway clears `40 mm` bases), firing loopholes, flush exterior climb ladder up to a playable `78 mm` (`3.07"`) crenellated watch deck, and a three-barred Syncretic Cross finial.
- **Canal Pier Buttress (`131`):** Exact `50.0 mm`-tall fortified riverbank quay wall with projecting cutwater pier, waterline stone steps, iron bollards, sandbag breastwork, and a dead-flat glue-grooved rear face for 50 mm XPS foam canal banks.
- **Support-free FDM print:** Every piece is verified `100%` watertight (`WT=OK | COMP=1`), flat on `Z = 0`, `0.64%–3.41%` overhangs `>52°`, fits `180 mm` beds. Run `python3 fortified_bridge.py` to regenerate.

## Basilica of the Iron Word (`121–123`) — Byzantine-Romanesque Syncretic Church

[Download Basilica — 4 STLs (`12.69 MB`)](stl/syncretic_basilica.zip) · [All 5 Frontline Buildings — 17 STLs (`55.91 MB`)](stl/frontline_street.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/#frontline-street) · [Contact sheet 30](previews/sheet_30_syncretic_basilica.png)

![Basilica of the Iron Word — Painted 3-Story Byzantine-Romanesque Syncretic Church Diorama](previews/card_basilica.jpg)

A **3-storey church that lifts apart on magnets** (`208 × 161 mm`, `294 mm` tall), built for Trench Crusade's **New Syncretic Orthodox Church** in the Byzantine and Romanesque manner:
- **Outside:** a stepped west portal on carved columns, stone-screened windows, pilaster strips with a frieze of small arches, a tiled apse, and battlements round the roof.
- **Inside:** an iconostasis with three gates, saints and icons, an altar in the apse, pews, a font and a stair to the gallery. The gallery has a sacristy, bookcases, a shrine and a breach with a gun position.
- **Roof:** an eight-sided drum with a doorway, a ribbed dome of lead scales with a shell hole through it, a three-barred cross, a bell gable and the Synod's listening dish. The dome is helmet-shaped, because a true hemisphere has a flat crown that needs supports.
- **Printing:** `2.4 mm` flat floors, `24` magnets of `6 × 2 mm` (`6 + 6` pairs), supports off, on a `220 × 220 mm` bed or larger. Footprint, storey heights and magnets have not changed, so floors from the first version still stack with these.

## Frontline Town Street — 5 Magnetized Lift-Off Buildings (`91–93` & `112–123`) and Doors (`132–133`)

[Download all 5 buildings — 17 STLs (`55.91 MB`)](stl/frontline_street.zip) · [Basilica alone (`12.69 MB`)](stl/syncretic_basilica.zip) · [Townhouse alone (`11.99 MB`)](stl/fortified_townhouse.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/#frontline-street) · Contact sheets [22](previews/sheet_22_fortified_townhouse.png), [27](previews/sheet_27_ruined_apothecary.png), [28](previews/sheet_28_black_chalice_tavern.png), [29](previews/sheet_29_belltower_gatehouse.png), [30](previews/sheet_30_syncretic_basilica.png), [33](previews/sheet_33_door_barricades.png)

![Frontline Town Street — 5 Magnetized Lift-Off Buildings Tabletop Diorama](previews/frontline_street.jpg)

Five **3-story detached, lift-off ruined street buildings** engineered on matching floor elevations (`78.4 mm / 3.09"` 2nd-floor decks and `150.4 mm / 5.92"` attic/belfry/dome decks) for low-filament FDM printing and full interior skirmish play:
- **Basilica of the Iron Word (`121–123`):** The largest building in the set, `294 mm` tall. See above.
- **Fortified Townhouse Strongpoint (`91–93`):** Corner strongpoint (`148 × 124 mm`, `260 mm` tall), remade as a sculpted ruin: worn ashlar, a shell hole through the front, oak frame with plaster broken back to the laths, and torn slates. Each room is furnished. The stairs and ladder line up with openings a `25 mm` base can step off from (`18` magnets: `4 + 5` pairs). The footprint, storey heights and magnets have not changed, so floors from the first version still stack with these. Run `python3 townhouse.py` for all three, or add a number to rebuild one floor. The sculpting is in `townhouse_sculpt.py`.
- **Ruined Apothecary & Field Dressing Station (`112–114`):** Tall, narrow house with a crow-stepped street gable (`116 × 148 mm`, `250 mm` tall). Shopfront and guild sign, a wall of labelled drawers, a counter with mortar and jars, beds for the wounded, and an upper wall blown out behind sandbags. One brick stack now runs from the hearth to the chimney pots (`16` magnets: `4 + 4` pairs).
- **"The Black Chalice" Fortified Tavern (`115–117`):** Wide inn (`172 × 116 mm`, `254 mm` tall) with a carved chalice sign. Bar, casks on stillage, tables, stools and a great hearth below; billets above, with the front corner shot away for a gun; a loft with a dormer you can see into (`22` magnets: `6 + 5` pairs).
- **Frontline Bell-Tower Gatehouse (`118–120`):** Square gate tower (`116 × 116 mm`, `299 mm` tall) with a cobbled, rutted lane straight through it, a fallen portcullis, a town clock stopped at five to twelve, a guardroom, and a cracked bell shored in oak beneath a slate spire with a shell hole (`16` magnets: `4 + 4` pairs).
- **Door Barricades (`132–133`):** Freestanding doors that seal a building. Boarded and plated outside; barred, propped and sandbagged inside. Door `132` fits the front door of all four street buildings and both ends of the gatehouse lane. Door `133` fits the Basilica's west portal. Stand them in the opening from inside. They need no glue and come in [their own ZIP](stl/door_barricades.zip) (`2.90 MB`) as well as with each building.
- **Thin `2.4 mm` dead-flat floors & recessed `6 × 2 mm` magnets:** Every single tier prints flat on `Z = 0` with **zero protruding lugs** and **supports OFF** (`6.3 × 2.3 mm` pockets with 45°-tapered self-supporting underside ceilings). Slice at `0.16–0.20 mm` layers, `2` walls, `10%` lightning/gyroid infill (`~300–520 g` PLA per 3-story building). Run `python3 townhouse.py`, `python3 frontline_street.py` and `python3 syncretic_basilica.py` to regenerate, with piece numbers to rebuild only some. The sculpting is in `street_sculpt.py` and `basilica_sculpt.py`.

## The Deep Cut (`94–111`, `124–126`)

[Download 94–111 (`54.07 MB`)](stl/deep_cut.zip) · [Download 124–126 (`7.33 MB`)](stl/deep_cut_links.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=deep#catalog) · Contact sheets [23](previews/sheet_23_deep_straights.png), [24](previews/sheet_24_deep_turns.png), [25](previews/sheet_25_deep_positions.png), [26](previews/sheet_26_deep_parapets.png), [31](previews/sheet_31_deep_links.png)

![A finished board of The Deep Cut](previews/deep_cut.jpg)

A trench for any faction, sunk into 50 mm foam so models stand below ground with walls over their heads. Each section is one print: floor and both walls together. You cut a lane out of the foam, drop the sections in, and the rim finishes level with the ground.

![Looking along the trench from a model's height](previews/deep_cut_inside.jpg)

### Cutting the foam

![Foam blocks, trench sections and parapets lifted apart](previews/deep_cut_foam.jpg)

1. Use 50 mm XPS sheet. Mark it out in 60 mm squares.
2. Cut away every square a section covers. Lanes are one square (60 mm) wide. The sections are 0.2 mm under size on the sides that touch foam.
3. Glue the foam to a baseboard and drop the sections in. The grooves in their outer faces take PVA or foam-safe adhesive. Solvent glue and most spray paint melt XPS.
4. Fill and texture the top of the foam, then set the loose parapets along the edge. They overhang the rim by 3 mm and cover the join.

| Squares | Pieces |
| --- | --- |
| 1 | Ladder `97`, sap head `125` |
| 2 in a row | Straights `94–96`, steps `101`, cave-in `106` |
| 3 in an L | Corner `98`, dog-leg `99`, T-junction `100` |
| 2 × 2 | Fire bay `102`, dugout `103`, gun pit `105` |
| On top | Roof `104`, parapets `107–111`, footbridge `126` |
| In an `FC-50` wall | Junction `124` |

The board above is 840 × 540 mm. It uses one of each section and the roof, plus seven `107`, seven `108` and six each of `109`, `110` and `111`. Run `python3 deep_cut_layout.py --plan` to print its cutting plan, or without `--plan` to check that nothing on it collides.

### Playing on it

- The lanes take 32 mm bases throughout. A 40 mm base is a tight squeeze and will rub against props in places. A 60 mm base fits only in the gun pit.
- The cave-in (`106`) blocks its lane. Models climb over, or squeeze past on a 25 mm base.
- The fire step is 26 mm up and takes a 32 mm base behind each of the three loopholes.
- The roof (`104`) lifts off. It lids the dugout or covers any straight.
- The sap head (`125`) ends a lane. A 32 mm base fits up to the foot of the mine entrance.
- The footbridge (`126`) takes 32 mm bases. It lies across any straight lane, on the foam, in a 60 mm gap left between parapets. Seven stakes are drilled for wire or string.

### Joining it to `FC-50`

![A narrow lane opening off a wide FC-50 trench, with the sap head and footbridge](previews/deep_cut_links.jpg)

Junction `124` stands in for 180 mm of `FC-50` wall (`50–54`) and has the same fire step, face and foam line at both ends. The 60 mm opening in its middle takes any Deep Cut section with a plain end. Cut the lane square to the back of the wall, 60 mm in from either end of the junction. Its duckboards are 6 mm up, level with the `FC-50` floor tiles.

### Printing

Print upright as supplied with supports off, 0.16–0.20 mm layers and a 0.4 mm nozzle. Two or three walls and 10% infill are plenty, because the foam carries the walls. Nothing is larger than 120 × 120 mm except the junction (`124`), which is 180 × 46 mm. For `108`, thread thin craft wire through the holes in the stakes after painting.

Run `python3 deep_cut.py` to rebuild the set and its ZIP, or add a number to rebuild one piece. `python3 render_deep_cut.py` redraws the four pictures and needs `pip install bpy`.

## Original Faction: The Order of the Iron Knell (`75–90`)

[Download all 16 Iron Knell STLs (`29.30 MB`)](stl/iron_knell.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=knell#catalog) · Contact sheets [18](previews/sheet_18_iron_knell.png), [19](previews/sheet_19_iron_knell_elites.png), [20](previews/sheet_20_iron_knell_penitents.png), [21](previews/sheet_21_iron_knell_support.png)

![The Order of the Iron Knell Faction Diorama](previews/iron_knell_faction.jpg)

**Bell-Founders of Saint Barbara · The Brass Choir of the Flooded Front** — an original Faithful Trench Crusade faction sworn to Saint Barbara (patron saint of gunners, miners, sappers, and bell-founders) who refused to melt Flanders' cathedral bells into cannon, casting them instead into hermetic bronze diving-bell armor, walking 50 mm **Belfry Anchorite** mech-reliquaries, and inverted-bell **Resonance Mortars** that shatter Heretic morale and cleanse gas-choked trenches with thunderous acoustic tolling.

### Fielding a warband

A 700 ducat warband is usually about 8 models. There are no official rules for the Order, so use the figures as stand-ins for a Faithful list. These pairings with New Antioch are suggestions:

| Slot | Models | Stands in for |
| --- | --- | --- |
| Leader | `75` | Lieutenant |
| Elites | `81`, `82` | Trench Cleric, Sniper Priest |
| Core | `76`, `84–88` | Yeomen or Shocktroopers |
| Specialists | `89`, `90` | Combat Medic, Combat Engineer |
| Heavy | `83` | Mechanised Heavy Infantry |
| Set pieces | `77`, `78` | Agree a profile with your opponent |

An 8-model start: `75`, `81`, `82`, `83`, `76`, `84`, `85`, `86`. Check each unit's base size in the current rulebook before you print, because the bases here are part of the model.

### The models

- **Leader, trooper and heavies (`75–78`):** the `75` **Bell-Master Warden** stands over a planted clapper maul, a bell hung in the lancet frame on the reliquary pack. The `76` **Clapper-Penitent Sapper** wears a gas mask under a bell helmet and carries a bell-mouthed blunderbuss. The `77` **Belfry Anchorite** walks as a cathedral bell on clawed legs, with a walled-in monk praying behind the lancet in its chest. The `78` **Resonance Bell-Mortar** now has a crew of two behind its sandbags.
- **Elites (`81–83`):** the `81` **Cantor** is a battle priest with a bell in the crook of the crozier. The `82` **Long-Toll Marksman** leans on a long scoped rifle. The `83` **Sexton Shield-Bearer** is heavy infantry behind a lancet tower shield.
- **Core Clapper-Penitents (`76`, `84–88`):** six poses and three helmets: blunderbuss, signaller with rifle, bayonet, raider with shield and club, bomber, and the Toller with banner and hand bell.
- **Specialists (`89–90`):** the `89` **Anointer** is a medic with a stretcher and chrism syringe. The `90` **Furnace-Penitent** carries a flamethrower.
- **Terrain (`79–80`):** the `79` **Fallen Great Belfry** has two vaulted bays that take 32 mm bases, a gallery at 78 mm for 32 mm bases, a ladder, Saint Barbara in her niche and the cracked great bell where it fell. The `80` **Belfry Trench Wall** keeps the `FC-50` cross-section and joins `50–61` flush at both ends.
- Print upright as supplied with supports off. Use 0.12 mm layers for `75–78` and `81–90` (a 0.2 mm nozzle brings out the finest detail) and 0.16–0.20 mm for `79–80`. Small rams and webs under elbows and pipes are part of the sculpt, and they hold up parts that would otherwise start in mid-air.
- Run `python3 iron_knell.py` for `75–80` and `python3 iron_knell_warband.py` for `81–90`. Each also refreshes the set and kit ZIPs. Add a number, such as `python3 iron_knell.py 77`, to rebuild one piece. The sculpting kit is in `sculpt.py`. `python3 render_iron_knell.py` redraws the picture above and needs `pip install bpy`.

## Blackbell Junction

[All six with floorless buildings](stl/floorless/blackbell_junction.zip) · [All six with floors](stl/blackbell_junction.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=rail#catalog) · [Views of 69–71](previews/sheet_16_blackbell_junction_floorless.png) · [Views of 72–74](previews/sheet_17_blackbell_platform_floorless.png)

![Station clock hall, freight shed, water tower, wrecked carriage, Grand Concourse and steam shunter](previews/blackbell_junction_floorless.jpg)

The yard is sculpted brick, slate and riveted iron, with round-headed windows, glazing bars, platform canopies and a signal lever frame. It replaces a plainer Gothic version on the same footprints.

Both ZIPs contain the same carriage and engine. The floor choice applies to the clock hall, freight shed, water tower and Grand Concourse.

Face the station clock toward the main approach. Leave a lane to the open freight shed for a 40 mm base. The station entrance and both passages under the water tower clear 32 mm bases. A 40 mm base fits on the tank lid.

Set the wrecked carriage beside one of the side exits. A 40 mm base fits on its open deck, on the signal gallery and through both routes across the ticket hall. The steam shunter makes a shorter block of cover at the other end of the platform.

Print each piece separately, upright as supplied with supports off. The train decks are integral to the vehicles. The floorless hall measures 228.4 × 165.5 × 154.2 mm. The tiled version leaves 8 mm on either end when centred on a [256 mm Centauri Carbon bed](https://www.elegoo.com/products/centauri-carbon). The hall and carriage exceed the compact 180 mm bed target.

The [Trench Crusade rulebook, p. 30](https://www.trenchcrusade.com/app/uploads/2026/12/Trench-Crusade-Digital-Rulebook.pdf#page=30) allows ruins of any size or height and recommends a maximum span of 12″. Even the tiled hall measures just 300 mm (11.81″) corner to corner. Both versions exceed 8″ in length, so either counts as two buildings towards the minimum of six in [Decimated Ruins, p. 32](https://www.trenchcrusade.com/app/uploads/2026/12/Trench-Crusade-Digital-Rulebook.pdf#page=32).

Suggested settings are a 0.4 mm nozzle, 0.16–0.20 mm layers, three walls and 10% gyroid infill. `python3 blackbell.py` rebuilds the six pieces (add a number for one) and `python3 blackbell.py --pack` refreshes the ZIPs. Run `python3 verify_buildings.py` to check both editions for steep faces, disconnected layers and miniature clearance.

## The Crooked Line

[Download the three pieces](stl/crooked_line.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=crooked#catalog) · [Front and rear views](previews/sheet_15_crooked_line.png)

![Zigzag trench line with a sally port, built from pieces 16, 67, 66, 68, 05, 68, 02, 67 and 17](previews/crooked_line.jpg)

The bends turn the line 45°. The inner bend (67) has its berm on the outside of the turn and the outer bend (68) has its firestep there. Each measures 120 mm along the wall face, the same as a straight section. Two of the same bend make a 90° corner and one of each brings the line back parallel.

The sally port (66) replaces a straight section and lets models walk through the wall. A 40 mm base clears the full passage.

Print upright as supplied with supports off. Use a 0.4 mm nozzle and 0.16–0.20 mm layers. Run `python3 crooked_line.py` to regenerate these three pieces and their ZIP.

## `FC-50` 50 mm XPS Foam-Core Sunken Trench Works (`50–65`)

[Download the 16 Foam-Core STLs](stl/foam_trench_works.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=foam#catalog) · [Sheets 11–14](previews/sheet_11_fc_revetment_walls.png)

![50 mm XPS Foam-Core Sunken Trench Works Diorama](previews/foam_trench_diorama.jpg)

Engineered specifically so you fill large raised No-Man's-Land plateaus and bastions with cheap **50 mm (2") XPS insulation foam blocks** cut on a simple **60 mm grid** (`120`, `180`, `240`, `300`, `360`… mm):
- Every wall & corner (`50–61`) shares an identical **32 mm firestep** (`Z = 16 mm`) + **14 mm revetment shell** + **dead-flat `50.0 mm` vertical rear face** with recessed PVA/hot-glue keying grooves.
- Four **Outer 90° Corners (`56`)** wrap a `120 × 120 × 50 mm` foam cube with zero gaps (`60 + 60 = 120 mm`); add `120 mm` straight walls (`50–53`, `58–61`) or the `60 mm` **Ladder Spacer (`54`)** to wrap any larger foam island.
- Cut facing foam blocks `186 mm` apart: two `46 mm` walls, a `90 mm` floor and 2 mm of play each side for the walls' studs. Drop in **Sunken Duckboard Floors (`62`)** and **Crossroads Sump Grates (`63`)**, blend the foam top seam with **Parapet Caps (`64`)**, and span across trenches with the **150 mm Heavy Bridge (`65`)**.
- Run `python3 generate_foam_trench_works.py` to regenerate just these 16 STLs and update all ZIP bundles.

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

## Scatter and Objectives (`08–14`, `34–40` and `134–143`)

[Download all 24 STLs (`36.52 MB`)](stl/scatter_and_objectives.zip) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=scatter#kits) · Contact sheets [3](previews/sheet_3_no_mans_land_scatter.png), [7](previews/sheet_7_obstacles_objectives.png), [34](previews/sheet_34_supply_lines.png), [35](previews/sheet_35_ruin_and_relics.png)

![The whole scatter set](previews/scatter_objectives_diorama.jpg)
![The ten new pieces](previews/scatter_new_pieces.jpg)

Everything except the War Organ (`40`) was sculpted again, and `134–143` are new. Filenames and rough footprints of the old pieces are the same. Each stands on its own patch of ground that thins to 0.9 mm at the edge.

### Bed plates for the Elegoo Centauri Carbon

![Four bed plates](previews/scatter_plates.png)

| Plate | Pieces | Time | PLA |
|---|---|---:|---:|
| [1. Wire, craters and obstacles](stl/plates/scatter_plate_1_no_mans_land.3mf) | Shell Crater, Barbed-Wire Entanglement, Dragon’s Teeth, Czech Hedgehogs, Sandbag Barricade, Gabion Barricade | 8.7 h | 138 g |
| [2. Stores and support](stl/plates/scatter_plate_2_supply_lines.3mf) | Ammunition & Supply Crates, Heavy Shell Dump, Bogged Supply Cart, Field Kitchen, Fuel Dump, Machine-Gun Nest | 10.2 h | 175 g |
| [3. Graves, shrines and wreckage](stl/plates/scatter_plate_3_faith_and_ruin.3mf) | Soldiers’ Graves, Wayside Shrine, Fallen Angel, Crashed Scout Plane, Ossuary Cairn, Reliquary Casket, Poisoned Well | 9.7 h | 154 g |
| [4. Dugout, sump and objectives](stl/plates/scatter_plate_4_strongpoints.3mf) | Dugout Entrance, Flooded Sump & Duckboards, Field Wireless Post, Standing Orders Board, War Organ | 13.6 h | 241 g |

The plates suit any 256 mm bed. Pieces stay 10 mm or more from the edge, which also clears the strip the Centauri Carbon profile blocks off at the front right, and at least 3 mm apart. Every piece is a separate object, so you can delete or copy them. If your slicer moves things when it opens the file, press Arrange.

Print with supports off: 0.4 mm nozzle, 0.2 mm layers. Times and weights come from PrusaSlicer with assumed speeds, so expect ElegooSlicer to differ. It flags the wire, rifles and poles as thin. `slicer_check.py` repeats ElegooSlicer's own "floating regions" test, and every STL in the repo, floorless copies included, passes it at 0.12, 0.16, 0.2, 0.24 and 0.28 mm layers. `export_stl` runs the same test on every rebuild and adds a small prop under anything loose. Slow the outer walls down for plates 1 and 4 and lift the pieces off a cold plate. None of these have been test printed yet.

Run `python3 scatter.py` to rebuild the models (`python3 scatter.py 134` for one) and `python3 plates.py --slice` to pack and time the plates.

## Objective Markers (`144–149`)

[Download all six (`7.18 MB`)](stl/objective_markers.zip) · [One ready-packed plate, 3MF](stl/plates/objective_markers_plate.3mf) · [Inspect in 3D](https://trench-crusade-terrain.onrender.com/?category=markers#kits) · [Contact sheet 36](previews/sheet_36_objective_markers.png)

![Six objective markers](previews/objective_markers.jpg)

| Marker | Piece | Height |
|---|---|---:|
| I | Radio Mast (`144`) | 74 mm |
| II | Ammunition Cache (`145`) | 25 mm |
| III | Relic Shrine (`146`) | 45 mm |
| IV | Aid Post (`147`) | 35 mm |
| V | Pigeon Loft (`148`) | 36 mm |
| VI | Unexploded Bomb (`149`) | 50 mm |

Each base is a true 32 mm circle and nothing overhangs it, so you can measure from the edge. The numeral is cut into the rim at front and back.

Print upright with supports off: 0.4 mm nozzle, 0.12 to 0.2 mm layers. PrusaSlicer puts the whole plate at about 2.4 h and 34 g at 0.2 mm. All six pass `slicer_check.py`. The mast's lacing is 1.4 mm thick, so lift that one by its base. None have been test printed yet.

Run `python3 objectives.py` to rebuild them.

## Listing Pictures

`listing_photos/` holds plain studio pictures of the five Frontline Street buildings for shop listings: 1600 px square, bare grey plastic, no text or borders, numbered in upload order. They are renders of the STLs, not photographs. `python3 ebay_shots.py` makes them again.

## The Last Choir — War Organ

![Front and rear of the war organ](previews/war_organ_studio.jpg)

Use the organ as a field chapel objective or cover. Print it upright as supplied in one piece with supports off. The steepest downward-facing surface above the base is 27.7° from vertical. Recommended settings are a 0.4 mm nozzle, 0.16–0.20 mm layers, three walls and 10% gyroid infill.

## Regenerating Locally

```bash
pip install numpy trimesh manifold3d scipy pillow networkx shapely numba scikit-image
python3 generate_trench_kit.py
python3 generate_expansion_pack.py
python3 generate_foam_trench_works.py
python3 iron_knell.py
python3 iron_knell_warband.py
python3 townhouse.py
python3 deep_cut.py
python3 frontline_street.py
python3 syncretic_basilica.py
python3 fortified_bridge.py
python3 scatter.py
python3 plates.py                     # bed plates; --slice also times them, needs prusa-slicer
python3 build_kit_zips.py
python3 audit_and_render.py
python3 audit_and_render.py --floorless
python3 render_kit_dioramas.py        # painted pictures of every set; needs pip install bpy scipy
```
