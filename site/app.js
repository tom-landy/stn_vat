let THREE = null;
let STLLoader = null;
let OrbitControls = null;
let toCreasedNormals = null;

const PIECES = [
  // --- Modular Trench Network (01-07, 15-19) ---
  {
    id: '01',
    file: '01_wall_corrugated_iron.stl',
    preview: 'previews/01_wall_corrugated_iron.png',
    title: 'Corrugated Iron Trench Wall',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 82 × 57 mm',
    overhang: '0.53%',
    bed: '98.4 cm²',
    desc: 'Overlapping vertical corrugated panels, 37° corbeled retaining straps with rivets, heavy timber posts with 42° knee braces, planked firestep, and settled double-course sandbags.',
  },
  {
    id: '02',
    file: '02_wall_heavy_timber.stl',
    preview: 'previews/02_wall_heavy_timber.png',
    title: 'Heavy Timber & Pilgrim Cross Wall',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 83 × 57 mm',
    overhang: '0.29%',
    bed: '98.4 cm²',
    desc: 'Stacked rough-hewn horizontal timber beams, vertical log retention posts with bolted iron washers, planked firestep, settled sandbags, and a grimdark double-barred Pilgrim Cross on the outer berm.',
  },
  {
    id: '03',
    file: '03_wall_gothic_concrete.stl',
    preview: 'previews/03_wall_gothic_concrete.png',
    title: 'Gothic Ecclesiastic Concrete Wall',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 83 × 60 mm',
    overhang: '0.57%',
    bed: '98.4 cm²',
    desc: 'Weathered concrete masonry with triple pointed Gothic lancet niches, central Patriarchal reliquary cross, riveted iron pilasters, armored tread-plate firestep, and crenellated stone parapet.',
  },
  {
    id: '04',
    file: '04_corner_90deg_corrugated.stl',
    preview: 'previews/04_corner_90deg_corrugated.png',
    title: '90° Interior Trench Corner',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '110 × 110 × 57 mm',
    overhang: '0.43%',
    bed: '111.8 cm²',
    desc: 'True 90° interior elbow matching the exact 34 / 12 / 36 mm straight-wall profile on both connecting faces, with corner timber post, wrapping firestep, and mitered sandbag parapet.',
  },
  {
    id: '05',
    file: '05_bunker_embrasure_wall.stl',
    preview: 'previews/05_bunker_embrasure_wall.png',
    title: 'Fortified Bunker Embrasure Wall',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 82 × 64 mm',
    overhang: '0.01%',
    bed: '98.4 cm²',
    desc: 'Raised armored concrete casemate with twin true through-wall firing slits vaulted at 40° (zero flat bridge), riveted steel cheek plates, visor brow, and Trench Cross emblem.',
  },
  {
    id: '06',
    file: '06_wall_breached_damaged.stl',
    preview: 'previews/06_wall_breached_damaged.png',
    title: 'Artillery-Breached Trench Wall',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 83 × 53 mm',
    overhang: '0.10%',
    bed: '98.4 cm²',
    desc: 'Corrugated iron and timber section blown open by a shell impact, featuring intact modular end caps, jagged breach walls, climbable rubble ramp, broken beams, and spilled sandbags.',
  },
  {
    id: '07',
    file: '07_duckboard_floor_tile.stl',
    preview: 'previews/07_duckboard_floor_tile.png',
    title: 'Modular Duckboard Floor Tile',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 70 × 7 mm',
    overhang: '0.00%',
    bed: '84.0 cm²',
    desc: 'Textured muddy trench floor with longitudinal sleeper rails, 16 weathered duckboard slats (including a cracked plank), nail heads, and half-sunken mud stones.',
  },
  {
    id: '08',
    file: '08_scatter_sandbag_barricade.stl',
    preview: 'previews/08_scatter_sandbag_barricade.png',
    title: 'Sandbag & Iron-Stake Barricade',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '88 × 37 × 30 mm',
    overhang: '0.90%',
    bed: '25.5 cm²',
    desc: 'Curved freestanding 3-course pyramidal burlap sandbag barricade reinforced with three chunky angled iron stakes on a sculpted flat-bottomed mud base.',
  },
  {
    id: '09',
    file: '09_scatter_shell_crater.stl',
    preview: 'previews/09_scatter_shell_crater.png',
    title: 'Artillery Shell Crater & Blast Pit',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '124 × 105 × 24 mm',
    overhang: '0.41%',
    bed: '94.7 cm²',
    desc: 'Asymmetric blown-out WWI shell crater with a flat playable inner mud basin (~58 mm diameter for 25–40 mm bases), jagged blast rim, half-buried broken planks, rubble, and a dud shell tail.',
  },
  {
    id: '10',
    file: '10_scatter_barbed_wire_entanglement.stl',
    preview: 'previews/10_scatter_barbed_wire_entanglement.png',
    title: 'Barbed-Wire Spool Posts & Cheval-de-Frise',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '110 × 45 × 27 mm',
    overhang: '0.33%',
    bed: '39.2 cm²',
    desc: 'Sculpted mud strip with three X-crossed iron knife-rest posts, spiked cheval-de-frise spine, and two upright wire cable spools — print ready as-is or wrap with craft wire.',
  },
  {
    id: '11',
    file: '11_scatter_ammo_crates_supply.stl',
    preview: 'previews/11_scatter_ammo_crates_supply.png',
    title: 'Trench Supply & Ammo Crate Stack',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '76 × 58 × 31 mm',
    overhang: '0.44%',
    bed: '34.4 cm²',
    desc: 'Three stacked wooden ammunition crates with plank grooves, corner battens, and corbeled latch clasps on a mud-caked pallet beside a jerrycan and two standing shells.',
  },
  {
    id: '12',
    file: '12_scatter_grave_crosses_cairn.stl',
    preview: 'previews/12_scatter_grave_crosses_cairn.png',
    title: 'Pilgrim Grave Crosses & Shrine Cairn',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '85 × 57 × 49 mm',
    overhang: '0.07%',
    bed: '37.4 cm²',
    desc: 'Rocky battlefield grave mound crowned by a tall double-barred Patriarchal iron cross, two flanking tilted crosses, a settled sandbag, and a Brodie trench helmet atop a memorial stake.',
  },
  {
    id: '13',
    file: '13_scatter_artillery_shell_pile.stl',
    preview: 'previews/13_scatter_artillery_shell_pile.png',
    title: 'Artillery Shell Stack & Ordnance Dump',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '79 × 59 × 31 mm',
    overhang: '0.34%',
    bed: '36.1 cm²',
    desc: '3-2-1 pyramid stack of six heavy howitzer shells cradled between timber rack chocks on a planked ordnance deck, staged alongside three upright brass shells and a fuse crate.',
  },
  {
    id: '14',
    file: '14_scatter_ruined_shrine_pillar.stl',
    preview: 'previews/14_scatter_ruined_shrine_pillar.png',
    title: 'Shattered Wayside Shrine Pillar',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '70 × 65 × 56 mm',
    overhang: '0.28%',
    bed: '35.8 cm²',
    desc: 'Stepped octagonal Gothic stone plinth supporting a shell-shattered shrine corner pillar with a pointed lancet niche, raised double-barred cross, riveted buttress pier, and fallen masonry.',
  },
  // --- Expansion Pack: Trench Network & Traversal (15-19) ---
  {
    id: '15',
    file: '15_trench_corner_outer_90deg.stl',
    preview: 'previews/15_trench_corner_outer_90deg.png',
    title: '90° Outer (Convex) Trench Corner',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '110 × 110 × 57 mm',
    overhang: '0.19%',
    bed: '113.2 cm²',
    desc: 'Convex 90° trench corner pairing with piece 04 to build true zigzag WWI fire-bays, matching the exact 34 / 12 / 36 mm cross-section on both ends.',
  },
  {
    id: '16',
    file: '16_trench_endcap_left.stl',
    preview: 'previews/16_trench_endcap_left.png',
    title: 'Trench Terminus End-Cap (Left)',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '62 × 82 × 56 mm',
    overhang: '0.22%',
    bed: '48.4 cm²',
    desc: 'Tapered mud-and-sandbag terminus closing the left end of any straight trench line smoothly onto No-Man\'s-Land, with ramped firestep exit.',
  },
  {
    id: '17',
    file: '17_trench_endcap_right.stl',
    preview: 'previews/17_trench_endcap_right.png',
    title: 'Trench Terminus End-Cap (Right)',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '62 × 82 × 56 mm',
    overhang: '0.22%',
    bed: '48.4 cm²',
    desc: 'Mirror-matched tapered mud-and-sandbag terminus closing the right end of any modular trench line cleanly.',
  },
  {
    id: '18',
    file: '18_trench_assault_steps_ladder.stl',
    preview: 'previews/18_trench_assault_steps_ladder.png',
    title: 'Trench Assault Exit Steps Wall',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '120 × 83 × 53 mm',
    overhang: '0.37%',
    bed: '98.4 cm²',
    desc: 'Modular wall section with a wide 5-step timber assault staircase and exit landing so models can storm over the parapet into No-Man\'s-Land.',
  },
  {
    id: '19',
    file: '19_trench_crossing_bridge.stl',
    preview: 'previews/19_trench_crossing_bridge.png',
    title: 'Heavy Timber Trench Crossing Bridge',
    styleLabel: 'Trench Network',
    category: 'trench',
    dims: '130 × 56 × 12 mm',
    overhang: '0.24%',
    bed: '71.3 cm²',
    desc: '130 mm assault walkway plank with bolted transverse boards, wheel-guard curbs, and gentle approach ramps to span trenches or link elevated rooftops.',
  },
  // --- Expansion Pack: 3"+ Verticality & Centerpieces (20-25) ---
  {
    id: '20',
    file: '20_centerpiece_hex_pillbox_bunker.stl',
    preview: 'previews/20_centerpiece_hex_pillbox_bunker.png',
    title: 'New Antioch Hexagonal Pillbox (3.3")',
    styleLabel: '3"+ Centerpiece',
    category: 'centerpiece',
    dims: '144 × 144 × 90 mm',
    overhang: '0.67%',
    bed: '162.0 cm²',
    desc: 'Playable 77 mm (>3") roof deck for Trench Crusade Elevation & Diving Charge rules, with 3 peaked firing slits, rear armored door, and climbable ladder rungs.',
  },
  {
    id: '21',
    floorless: { title: 'Ruined Gothic Trench Chapel Apse (4.2″)', dims: '110.1 × 73 × 106.8 mm', bed: '35.0 cm²' },
    file: '21_centerpiece_ruined_chapel_apse.stl',
    preview: 'previews/21_centerpiece_ruined_chapel_apse.png',
    title: 'Ruined Gothic Trench Chapel Apse (4.3")',
    styleLabel: '3"+ Centerpiece',
    category: 'centerpiece',
    dims: '137 × 105 × 111 mm',
    overhang: '0.18%',
    bed: '115.3 cm²',
    desc: 'Towering LoS-blocking ruined church apse with 4 pointed Gothic lancet windows, playable 78 mm (>3") vaulted choir balcony, stone high altar, and Golgotha cross.',
  },
  {
    id: '22',
    file: '22_centerpiece_sniper_watchtower.stl',
    preview: 'previews/22_centerpiece_sniper_watchtower.png',
    title: 'Fortified Sniper & Radio Watchtower (4.1")',
    styleLabel: '3"+ Centerpiece',
    category: 'centerpiece',
    dims: '108 × 109 × 104 mm',
    overhang: '0.65%',
    bed: '91.8 cm²',
    desc: 'Battered concrete bastion rising to a 78 mm (>3") sandbagged firing deck (fits two 32 mm minis), rear iron ladder rungs, and armored cross radio mast.',
  },
  {
    id: '23',
    file: '23_centerpiece_derelict_tank_wreck.stl',
    preview: 'previews/23_centerpiece_derelict_tank_wreck.png',
    title: 'Steel Necropolis Derelict Tank Wreck',
    styleLabel: '3"+ Centerpiece',
    category: 'centerpiece',
    dims: '132 × 85 × 61 mm',
    overhang: '1.20%',
    bed: '88.8 cm²',
    desc: 'Half-sunk WWI Mark-IV lozenge tank wreck in churned mud with riveted side sponsons, blown command hatch, track cleats, and welded Trench Pilgrim cross.',
  },
  {
    id: '24',
    file: '24_centerpiece_mortar_emplacement.stl',
    preview: 'previews/24_centerpiece_mortar_emplacement.png',
    title: 'Sandbagged Heavy Trench Mortar Pit',
    styleLabel: '3"+ Centerpiece',
    category: 'centerpiece',
    dims: '116 × 104 × 43 mm',
    overhang: '1.22%',
    bed: '94.9 cm²',
    desc: 'Horseshoe 3-course sandbag gun pit with planked floor, ammo crate, mortar bombs, and a hollow-bore siege mortar on a steel recoil baseplate.',
  },
  {
    id: '25',
    file: '25_centerpiece_artillery_howitzer.stl',
    preview: 'previews/25_centerpiece_artillery_howitzer.png',
    title: 'New Antioch Field Howitzer Emplacement',
    styleLabel: '3"+ Centerpiece',
    category: 'centerpiece',
    dims: '118 × 74 × 61 mm',
    overhang: '0.88%',
    bed: '67.7 cm²',
    desc: 'Sloped gun-shielded WWI siege howitzer on a timber firing deck with artillery wheels, anchored split trails, breech carriage, and high-angle cannon barrel.',
  },
  // --- Expansion Pack: All 6 Factions (26-33) ---
  {
    id: '26',
    file: '26_faction_sultanate_iron_wall.stl',
    preview: 'previews/26_faction_sultanate_iron_wall.png',
    title: 'Iron Sultanate Modular Trench Wall',
    styleLabel: 'Iron Sultanate',
    category: 'faction',
    dims: '120 × 82 × 62 mm',
    overhang: '0.40%',
    bed: '98.4 cm²',
    desc: 'Exact 34 / 12 / 36 mm modular wall featuring pointed Saracenic ogee arch niches, 8-pointed Rub el Hizb geometric medallion, octagonal finials, and stepped Islamic merlons.',
  },
  {
    id: '27',
    file: '27_faction_sultanate_alchemical_brazier.stl',
    preview: 'previews/27_faction_sultanate_alchemical_brazier.png',
    title: 'Iron Sultanate Alchemical Brazier Shrine',
    styleLabel: 'Iron Sultanate',
    category: 'faction',
    dims: '78 × 78 × 66 mm',
    overhang: '1.03%',
    bed: '47.7 cm²',
    desc: 'Stepped octagonal stone dais with Saracenic arches and corner lantern pillars, crowned by a flared brass alchemical fire-basin and sculpted crucible flame.',
  },
  {
    id: '28',
    file: '28_faction_heretic_obelisk_pyramid.stl',
    preview: 'previews/28_faction_heretic_obelisk_pyramid.png',
    title: 'Heretic Legion Hell-Pyramid & Obelisk (3.5")',
    styleLabel: 'Heretic Legions',
    category: 'faction',
    dims: '108 × 108 × 90 mm',
    overhang: '0.03%',
    bed: '92.3 cm²',
    desc: 'Brutalist 4-tier stepped basalt ziggurat with ritual stair flight, corner torture spikes, and an inverted-cross obelisk monolith (>3.5" tall LoS blocker).',
  },
  {
    id: '29',
    file: '29_faction_heretic_trench_wall.stl',
    preview: 'previews/29_faction_heretic_trench_wall.png',
    title: 'Heretic Legion Modular Trench Wall',
    styleLabel: 'Heretic Legions',
    category: 'faction',
    dims: '120 × 82 × 67 mm',
    overhang: '0.21%',
    bed: '98.4 cm²',
    desc: 'Exact 34 / 12 / 36 mm modular trench wall clad in brutalist armor slabs, triple recessed inverted-cross alcoves, riveted iron buttresses, and spiked parapet.',
  },
  {
    id: '30',
    file: '30_faction_black_grail_blight_pool.stl',
    preview: 'previews/30_faction_black_grail_blight_pool.png',
    title: 'Black Grail Blight Pool & Corrupted Chalice',
    styleLabel: 'Black Grail',
    category: 'faction',
    dims: '109 × 94 × 29 mm',
    overhang: '0.35%',
    bed: '78.5 cm²',
    desc: 'Dangerous Terrain mire zone rimmed with bloated plague pustules and bone-like horns around a central overflowing corrupted Black Grail chalice monument.',
  },
  {
    id: '31',
    file: '31_faction_black_grail_ossuary_well.stl',
    preview: 'previews/31_faction_black_grail_ossuary_well.png',
    title: 'Black Grail Corrupted Ossuary Well',
    styleLabel: 'Black Grail',
    category: 'faction',
    dims: '75 × 74 × 58 mm',
    overhang: '0.58%',
    bed: '43.1 cm²',
    desc: 'Circular weathered stone plague well choked with oozing blight clusters and crowned by a steep 62°-pitched Gothic stone belfry arch.',
  },
  {
    id: '32',
    file: '32_faction_pilgrim_calvary_cross.stl',
    preview: 'previews/32_faction_pilgrim_calvary_cross.png',
    title: 'Trench Pilgrims Golgotha Calvary Cross (3.9")',
    styleLabel: 'Trench Pilgrims',
    category: 'faction',
    dims: '84 × 76 × 98 mm',
    overhang: '0.28%',
    bed: '50.7 cm²',
    desc: 'Towering 98 mm monumental double-barred Golgotha Cross braced with iron struts on a 3-tier octagonal Calvary stone dais with votive candles and sandbags.',
  },
  {
    id: '33',
    file: '33_faction_court_infernal_altar.stl',
    preview: 'previews/33_faction_court_infernal_altar.png',
    title: 'Court of the Serpent Infernal Altar',
    styleLabel: 'Court of the Serpent',
    category: 'faction',
    dims: '97 × 85 × 66 mm',
    overhang: '0.93%',
    bed: '63.3 cm²',
    desc: 'Stepped obsidian ritual podium with a flared central sacrificial slab, twin corner fire braziers, and three towering jagged horned basalt monoliths.',
  },
  // --- Expansion Pack: Obstacles, Hazards & Scenario Objectives (34-40) ---
  {
    id: '34',
    file: '34_obstacle_dragons_teeth_row.stl',
    preview: 'previews/34_obstacle_dragons_teeth_row.png',
    title: 'Anti-Tank Dragon\'s Teeth Row',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '120 × 51 × 37 mm',
    overhang: '0.13%',
    bed: '48.0 cm²',
    desc: 'Five staggered battle-chipped concrete pyramid tank traps rooted in a churned mud strip with an exposed rebar stub for heavy cover and armor denial.',
  },
  {
    id: '35',
    file: '35_obstacle_czech_hedgehogs.stl',
    preview: 'previews/35_obstacle_czech_hedgehogs.png',
    title: 'Twin Steel Czech Hedgehog Traps',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '108 × 47 × 33 mm',
    overhang: '0.01%',
    bed: '39.8 cm²',
    desc: 'Pair of chunky bolted steel-girder anti-tank hedgehogs (35° beam pitch -> zero supports!) anchored on mud mounds for Dangerous / Obstacle terrain.',
  },
  {
    id: '36',
    file: '36_objective_field_radio_post.stl',
    preview: 'previews/36_objective_field_radio_post.png',
    title: 'Field Radio & Telegraph Comms Post',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '78 × 66 × 70 mm',
    overhang: '1.40%',
    bed: '40.4 cm²',
    desc: 'Inspired by Trench Crusade\'s Radio Tower scenario: sandbag-shielded crate desk, vacuum-tube field transceiver with dials, battery bank, and 70 mm dipole mast.',
  },
  {
    id: '37',
    file: '37_objective_reliquary_chest_shrine.stl',
    preview: 'previews/37_objective_reliquary_chest_shrine.png',
    title: 'Sacred Reliquary Chest Objective',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '58 × 54 × 40 mm',
    overhang: '0.22%',
    bed: '24.6 cm²',
    desc: '50 mm-class scenario Objective Marker: stepped Gothic stone pedestal holding a banded peaked reliquary casket crowned with a cross finial and four pillar candles.',
  },
  {
    id: '38',
    file: '38_obstacle_mud_sump_duckboard.stl',
    preview: 'previews/38_obstacle_mud_sump_duckboard.png',
    title: 'Flooded Mud Sump & Sunken Duckboards',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '116 × 89 × 12 mm',
    overhang: '0.25%',
    bed: '74.5 cm²',
    desc: 'Difficult / Dangerous Terrain mire hazard with irregular slick mud banks, half-submerged tilted duckboard slats, sunken barrel rim, and rubble.',
  },
  {
    id: '39',
    file: '39_scatter_trench_dugout_entrance.stl',
    preview: 'previews/39_scatter_trench_dugout_entrance.png',
    title: 'Reinforced Trench Dugout Blast Door',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '96 × 77 × 54 mm',
    overhang: '1.01%',
    bed: '70.9 cm²',
    desc: 'Earthwork hillside bunker entrance with recessed Gothic concrete portal, riveted steel blast door with locking wheel, 37° blast hood, timber posts, and sandbag crown.',
  },
  {
    id: '40',
    file: '40_objective_war_organ.stl',
    preview: 'previews/40_objective_war_organ.png',
    title: 'The Last Choir — War Organ',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    dims: '104 × 60 × 108 mm',
    overhang: '0.00%',
    bed: '62.4 cm²',
    desc: 'A fifteen-pipe field organ with a candlelit shrine, foot pedals and armoured bellows. Use it as cover or an objective. Print upright as supplied, with supports off. Steepest overhang is 27.7° from vertical.',
  },
  // Blasted Forest (41–43)
  {
    id: '41',
    file: '41_forest_shattered_copse.stl',
    preview: 'previews/41_forest_shattered_copse.png',
    title: 'Shattered Copse',
    styleLabel: 'Blasted Forest',
    category: 'forest',
    dims: '121 × 70 × 93 mm',
    overhang: '0.00%',
    bed: '65.0 cm²',
    desc: 'Three blasted trees with torn crowns, exposed roots and a splintered stump. Place the copse along a trench to break up sightlines.',
  },
  {
    id: '42',
    file: '42_forest_shell_torn_clearing.stl',
    preview: 'previews/42_forest_shell_torn_clearing.png',
    title: 'Shell-Torn Clearing',
    styleLabel: 'Blasted Forest',
    category: 'forest',
    dims: '123 × 105 × 49 mm',
    overhang: '0.00%',
    bed: '98.2 cm²',
    desc: 'Five snapped trunks surround a shell crater. The flat centre holds a 32 mm base for an objective or a soldier.',
  },
  {
    id: '43',
    file: '43_forest_deadfall_barricade.stl',
    preview: 'previews/43_forest_deadfall_barricade.png',
    title: 'Deadfall Barricade',
    styleLabel: 'Blasted Forest',
    category: 'forest',
    dims: '136 × 66 × 58 mm',
    overhang: '0.00%',
    bed: '68.5 cm²',
    desc: 'Two fallen trunks lie between broken trees. Use the low stretch of cover to mark a path through the ruined woods.',
  },
  // Last Vigil Abbey (44–46)
  {
    id: '44',
    floorless: { dims: '151.6 × 83.7 × 114.8 mm', bed: '32.7 cm²' },
    file: '44_abbey_gatehouse.stl',
    preview: 'previews/44_abbey_gatehouse.png',
    title: 'West Gatehouse',
    styleLabel: 'Last Vigil Abbey',
    category: 'abbey',
    dims: '158 × 96 × 118 mm',
    overhang: '0.00%',
    bed: '151.7 cm²',
    desc: 'Twin guardrooms flank the pointed entrance to Last Vigil Abbey. The gate clears a 40 mm base and opens onto the courtyard.',
  },
  {
    id: '45',
    floorless: { dims: '112.8 × 125.5 × 118.8 mm', bed: '54.4 cm²' },
    file: '45_abbey_chapel.stl',
    preview: 'previews/45_abbey_chapel.png',
    title: 'Chapel of the Vigil',
    styleLabel: 'Last Vigil Abbey',
    category: 'abbey',
    dims: '124 × 146 × 122 mm',
    overhang: '0.00%',
    bed: '181.0 cm²',
    desc: 'A shell strike has opened the nave to the sky. A 32 mm base fits between the choir stalls on the way to the candlelit altar.',
  },
  {
    id: '46',
    floorless: { dims: '151.5 × 85.4 × 102.8 mm', bed: '37.6 cm²' },
    file: '46_abbey_infirmary.stl',
    preview: 'previews/46_abbey_infirmary.png',
    title: 'Cloister Infirmary',
    styleLabel: 'Last Vigil Abbey',
    category: 'abbey',
    dims: '166 × 104 × 106 mm',
    overhang: '0.00%',
    bed: '172.6 cm²',
    desc: 'Three arches lead to a ruined ward with two empty cots and a surviving chimney. Each arch clears a 32 mm base.',
  },
  // Cinderbrook Farm (47–49)
  {
    id: '47',
    floorless: { dims: '130 × 85.3 × 106.8 mm', bed: '29.9 cm²' },
    file: '47_farm_farmhouse.stl',
    preview: 'previews/47_farm_farmhouse.png',
    title: 'The Old Farmhouse',
    styleLabel: 'Cinderbrook Farm',
    category: 'farm',
    dims: '148 × 112 × 110 mm',
    overhang: '0.00%',
    bed: '165.8 cm²',
    desc: 'Shuttered windows and a half-timbered gable frame the entrance. A 32 mm base can pass through the ruined kitchen and out into the yard.',
  },
  {
    id: '48',
    floorless: { dims: '133.8 × 124 × 103.8 mm', bed: '43.6 cm²' },
    file: '48_farm_threshing_barn.stl',
    preview: 'previews/48_farm_threshing_barn.png',
    title: 'Threshing Barn',
    styleLabel: 'Cinderbrook Farm',
    category: 'farm',
    dims: '144 × 148 × 107 mm',
    overhang: '0.00%',
    bed: '213.1 cm²',
    desc: 'A splintered wagon bay opens onto bound hay bales and the remains of the loft. The central lane clears a 40 mm base.',
  },
  {
    id: '49',
    floorless: { dims: '146.6 × 77.3 × 112.8 mm', bed: '54.9 cm²' },
    file: '49_farm_silo_feed_store.stl',
    preview: 'previews/49_farm_silo_feed_store.png',
    title: 'Grain Silo & Feed Store',
    styleLabel: 'Cinderbrook Farm',
    category: 'farm',
    dims: '164 × 104 × 116 mm',
    overhang: '0.00%',
    bed: '170.6 cm²',
    desc: 'A banded grain silo with a fixed ladder, access hatch and ribbed cap blocks sightlines. A 32 mm base fits through the loading bay beside the feed sacks.',
  },
  // --- 50 mm XPS Foam-Core Sunken Trench Works (50-65) ---
  {
    id: '50',
    file: '50_fc_wall_corrugated_revetment.stl',
    preview: 'previews/50_fc_wall_corrugated_revetment.png',
    title: 'Corrugated Iron 50mm Foam-Core Wall',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 47 × 61 mm',
    overhang: '1.35%',
    bed: '55.1 cm²',
    desc: 'High-poly sunken trench liner with overlapping dented corrugated sheets, timber posts, 42° braces, 32 mm firestep, burlap sandbags, and a dead-flat 50 mm rear face with PVA glue keying grooves for 50 mm XPS foam blocks.',
  },
  {
    id: '51',
    file: '51_fc_wall_timber_cribbing.stl',
    preview: 'previews/51_fc_wall_timber_cribbing.png',
    title: 'Timber Cribbing & Culvert 50mm Wall',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 48 × 68 mm',
    overhang: '1.66%',
    bed: '55.1 cm²',
    desc: 'Rough-hewn horizontal timber logs, bolted vertical stanchions, vaulted firestep drainage culvert grate, recessed ammo cubby with standing brass shells, Pilgrim Cross, and flat 50 mm foam-mating rear.',
  },
  {
    id: '52',
    file: '52_fc_wall_riveted_steel_bulkhead.stl',
    preview: 'previews/52_fc_wall_riveted_steel_bulkhead.png',
    title: 'Riveted Steel Bulkhead 50mm Wall',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 46 × 62 mm',
    overhang: '0.64%',
    bed: '55.3 cm²',
    desc: 'New Antioch industrial bolted steel bulkhead panels with battle-worn armor texture, double rivet rows, I-beam stanchions, tread-plate firestep, and sloped cast-iron gun-shield parapet with firing loopholes.',
  },
  {
    id: '53',
    file: '53_fc_wall_gothic_buttress_revetment.stl',
    preview: 'previews/53_fc_wall_gothic_buttress_revetment.png',
    title: 'Gothic Cast-Concrete 50mm Wall',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 46 × 63 mm',
    overhang: '0.94%',
    bed: '55.3 cm²',
    desc: 'Chipped cast-concrete sunken trench lining with triple pointed Gothic lancets, central Patriarchal shrine cross with melted-wax votive candles, sloped buttresses, and crenellated stone parapet.',
  },
  {
    id: '54',
    file: '54_fc_wall_half_spacer_60mm.stl',
    preview: 'previews/54_fc_wall_half_spacer_60mm.png',
    title: '60 mm Half-Spacer & Assault Ladder',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '60 × 47 × 56 mm',
    overhang: '0.81%',
    bed: '27.5 cm²',
    desc: 'Exact 60 mm half-module corrugated revetment with integrated support-free iron rung assault ladder so players can match any 60 mm XPS foam grid increment and climb onto No-Man\'s-Land.',
  },
  {
    id: '55',
    file: '55_fc_corner_inner_90deg.stl',
    preview: 'previews/55_fc_corner_inner_90deg.png',
    title: '90° Inner (Concave) 50mm Trench Elbow',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '106 × 106 × 60 mm',
    overhang: '1.35%',
    bed: '56.9 cm²',
    desc: 'Concave 90° sunken trench corner matching the exact 32+14 mm profile on both ends, complete with wrapping planked firestep, corner wooden ammo crate, and mitered sandbags flush to 50 mm foam.',
  },
  {
    id: '56',
    file: '56_fc_corner_outer_90deg.stl',
    preview: 'previews/56_fc_corner_outer_90deg.png',
    title: '90° Outer Foam-Wrap Corner (60×60 Socket)',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '106 × 106 × 60 mm',
    overhang: '0.18%',
    bed: '76.1 cm²',
    desc: 'Convex 90° bastion corner featuring an exact 60 × 60 mm rear foam socket — four of these wrap a 120 × 120 × 50 mm XPS foam cube (or combine with 120 mm walls around 240/360 mm islands) with zero gaps.',
  },
  {
    id: '57',
    file: '57_fc_corner_outer_45deg.stl',
    preview: 'previews/57_fc_corner_outer_45deg.png',
    title: '45° Chamfered Bastion 50mm Corner',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '121 × 83 × 60 mm',
    overhang: '0.15%',
    bed: '56.3 cm²',
    desc: '45° mitered foam-wrap corner with planked firestep, corrugated armor, and double-course sandbags for building octagonal star-fort redoubts, beveled foam islands, and diagonal zigzag saps.',
  },
  {
    id: '58',
    file: '58_fc_bunker_dugout_facade.stl',
    preview: 'previews/58_fc_bunker_dugout_facade.png',
    title: 'Sunken Dugout Blast-Door 50mm Wall',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 46 × 62 mm',
    overhang: '0.64%',
    bed: '55.3 cm²',
    desc: 'Vaulted concrete dugout portal recessed into the 50 mm foam wall with riveted steel blast door, spoked submarine locking wheel, armored ventilation louvers, Pilgrim Cross, and flush entry threshold.',
  },
  {
    id: '59',
    file: '59_fc_mg_firing_bay_embrasure.stl',
    preview: 'previews/59_fc_mg_firing_bay_embrasure.png',
    title: 'Armored MG / Sniper Firing Bay (50mm)',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 46 × 67 mm',
    overhang: '0.34%',
    bed: '55.3 cm²',
    desc: 'Raised concrete & riveted steel firing casemate with a peaked 39° through-wall gun port looking out over the 50 mm XPS foam plateau, twin side vision slits, ammo crate, and standing shells.',
  },
  {
    id: '60',
    file: '60_fc_assault_stairs_exit.stl',
    preview: 'previews/60_fc_assault_stairs_exit.png',
    title: '50 mm Foam-Top Assault Stairwell',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 51 × 56 mm',
    overhang: '0.46%',
    bed: '58.4 cm²',
    desc: 'Wide 7-step rough-hewn timber assault staircase climbing cleanly from the sunken trench floor (Z = 0) up to Z = 50 mm dead flush with the top of the XPS foam block for over-the-top charges.',
  },
  {
    id: '61',
    file: '61_fc_breached_collapsed_wall.stl',
    preview: 'previews/61_fc_breached_collapsed_wall.png',
    title: 'Shell-Collapsed 50mm Foam Breach',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 52 × 62 mm',
    overhang: '0.55%',
    bed: '60.1 cm²',
    desc: 'Direct artillery strike blowing a 50 mm revetment wall inward into a sculpted mud, rubble boulder, shattered timber beam, and spilled-sandbag climbable ramp rising flush to the foam plateau.',
  },
  {
    id: '62',
    file: '62_fc_trench_floor_straight_90mm.stl',
    preview: 'previews/62_fc_trench_floor_straight_90mm.png',
    title: '90 mm Sunken Duckboard Trench Floor',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 90 × 8 mm',
    overhang: '0.02%',
    bed: '108.0 cm²',
    desc: 'Drops cleanly into the sunken trench floor channel between facing 50 mm foam walls: sculpted muddy drainage trough, sleeper rails, 16 high-res wood-grained duckboard slats, nail heads, and gutter rubble.',
  },
  {
    id: '63',
    file: '63_fc_trench_floor_t_junction.stl',
    preview: 'previews/63_fc_trench_floor_t_junction.png',
    title: 'Trench Crossroads Sump & Cast-Iron Grate',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 120 × 8 mm',
    overhang: '0.00%',
    bed: '144.0 cm²',
    desc: '120 × 120 mm T-junction and 4-way crossroads floor plate with a bolted cast-iron recessed drainage sump grate, four radiating wood-grained duckboard walkway approaches, and mud-caked rubble.',
  },
  {
    id: '64',
    file: '64_fc_foam_top_parapet_cap.stl',
    preview: 'previews/64_fc_foam_top_parapet_cap.png',
    title: 'Foam-Top Sandbag & Wire Parapet Cap',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '120 × 44 × 21 mm',
    overhang: '0.82%',
    bed: '52.8 cm²',
    desc: 'Sits flat on top of a 50 mm XPS foam block right behind any 120 mm FC-50 wall to blend the seam onto No-Man\'s-Land with sculpted mud skirt, double-course burlap sandbags, barbed-wire pickets, and shells.',
  },
  {
    id: '65',
    file: '65_fc_trench_span_bridge_heavy.stl',
    preview: 'previews/65_fc_trench_span_bridge_heavy.png',
    title: '150 mm Heavy Armored Trench Bridge',
    styleLabel: '50mm Foam-Core',
    category: 'foam',
    dims: '150 × 68 × 14 mm',
    overhang: '0.00%',
    bed: '102.0 cm²',
    desc: 'Heavy timber-and-steel assault bridge engineered to span across a 90–130 mm sunken trench channel resting flat on opposing 50 mm XPS foam plateaus, with bolted wheel-guard curbs and beveled ramps.',
  },
  // The Crooked Line (66–68)
  {
    id: '66',
    file: '66_trench_sally_port.stl',
    preview: 'previews/66_trench_sally_port.png',
    title: 'Sally Port',
    styleLabel: 'The Crooked Line',
    category: 'crooked',
    dims: '120 × 82 × 100 mm',
    overhang: '0.00%',
    bed: '98.4 cm²',
    desc: 'An arched gate through the trench wall. A 40 mm base passes from the duckboards to No-Man\'s-Land at ground level, with a half step up to the firestep on each side.',
  },
  {
    id: '67',
    file: '67_trench_bend_inner_45deg.stl',
    preview: 'previews/67_trench_bend_inner_45deg.png',
    title: '45° Inner Trench Bend',
    styleLabel: 'The Crooked Line',
    category: 'crooked',
    dims: '136 × 114 × 57 mm',
    overhang: '0.12%',
    bed: '103.2 cm²',
    desc: 'Turns the line 45° with the berm on the outside. It takes the place of any 120 mm wall, and two in a row make a wide 90° corner. Wrap craft wire round the screw pickets.',
  },
  {
    id: '68',
    file: '68_trench_bend_outer_45deg.stl',
    preview: 'previews/68_trench_bend_outer_45deg.png',
    title: '45° Outer Trench Bend',
    styleLabel: 'The Crooked Line',
    category: 'crooked',
    dims: '126 × 110 × 57 mm',
    overhang: '0.08%',
    bed: '93.6 cm²',
    desc: 'Turns the line 45° with the firestep on the outside. Alternate it with the inner bend for a zigzag trench, or use it to return to a straight line.',
  },
  // Blackbell Junction (69–74)
  {
    id: '69',
    floorless: { dims: '148 × 84.4 × 128.8 mm', bed: '32.0 cm²' },
    file: '69_rail_station.stl',
    preview: 'previews/69_rail_station.png',
    title: 'Station Clock Hall',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    dims: '168 × 104 × 132 mm',
    overhang: '0.00%',
    bed: '174.7 cm²',
    desc: 'The station clock stopped at ten past ten. A 32 mm base can pass beneath it, between the waiting benches and out through the shattered rear wall.',
  },
  {
    id: '70',
    floorless: { dims: '124 × 138.3 × 101.8 mm', bed: '47.9 cm²' },
    file: '70_rail_freight_shed.stl',
    preview: 'previews/70_rail_freight_shed.png',
    title: 'Freight Shed',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    dims: '148 × 160 × 105 mm',
    overhang: '0.00%',
    bed: '236.8 cm²',
    desc: 'The sliding doors stand open on a lane wide enough for a 40 mm base. Stacked crates and casks shelter the flanks beneath a broken sawtooth roofline.',
  },
  {
    id: '71',
    floorless: { dims: '88.9 × 92.2 × 109.8 mm', bed: '16.4 cm²' },
    file: '71_rail_water_tower.stl',
    preview: 'previews/71_rail_water_tower.png',
    title: 'Railway Water Tower',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    dims: '110 × 110 × 113 mm',
    overhang: '0.00%',
    bed: '121.0 cm²',
    desc: 'Two vaulted routes for 32 mm bases cross beneath a riveted tank. A service ladder leads to a lookout with room for a 40 mm base.',
  },
  {
    id: '72',
    file: '72_rail_bombed_carriage.stl',
    preview: 'previews/72_rail_bombed_carriage.png',
    title: 'Bombed-Out Passenger Carriage',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    aliases: 'The Last Train',
    dims: '230 × 58.8 × 81 mm',
    overhang: '0.00%',
    bed: '102.4 cm²',
    desc: 'A blast tore the roof off this train car and opened both sides. A 40 mm base fits on the exposed deck between the surviving rows of seats.',
  },
  {
    id: '73',
    floorless: { dims: '229.4 × 160.2 × 160.8 mm', bed: '79.8 cm²' },
    file: '73_rail_grand_concourse.stl',
    preview: 'previews/73_rail_grand_concourse.png',
    title: 'Grand Concourse',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    aliases: 'The Last Train',
    dims: '240 × 180 × 164 mm',
    overhang: '0.00%',
    bed: '432.0 cm²',
    desc: 'Two routes for 40 mm bases cross inside the ruined station hall. Climb the rear ladder to the signal gallery for a view over the ticket counters.',
  },
  {
    id: '74',
    file: '74_rail_steam_shunter.stl',
    preview: 'previews/74_rail_steam_shunter.png',
    title: 'Steam Shunter',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    aliases: 'The Last Train',
    dims: '166 × 58.8 × 112 mm',
    overhang: '0.00%',
    bed: '69.9 cm²',
    desc: 'A short yard locomotive with a banded boiler, spoked wheels and a shattered cab. Park the engine across a siding for cover or line it up with the wrecked coach.',
  },
  // Original Faction: The Order of the Iron Knell (75–90)
  {
    id: '75',
    file: '75_knell_bell_master_warden.stl',
    preview: 'previews/75_knell_bell_master_warden.png',
    title: 'Bell-Master Warden (32 mm Leader)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature leader bell master warden bronze diving helmet clapper maul saint barbara',
    dims: '32 × 32 × 55 mm',
    overhang: '2.64%',
    bed: '8.0 cm²',
    desc: "The Order's warband leader in a riveted bell helm and bell-shaped pauldrons, both hands on a clapper maul planted before them. A bronze bell hangs in the lancet frame of the reliquary pack. On a sculpted 32 mm base.",
  },
  {
    id: '76',
    file: '76_knell_clapper_penitent.stl',
    preview: 'previews/76_knell_clapper_penitent.png',
    title: 'Clapper-Penitent Sapper (25 mm Trooper)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature trooper sapper blunderbuss bell helmet trench coat saint barbara',
    dims: '25 × 25 × 40 mm',
    overhang: '3.36%',
    bed: '4.9 cm²',
    desc: "A sapper in gas mask and bell helmet, stepping forward with a bell-mouthed blunderbuss. Includes a torn greatcoat, canvas satchels, spade and three tubular chimes on the back. On a 25 mm base.",
  },
  {
    id: '77',
    file: '77_knell_belfry_anchorite.stl',
    preview: 'previews/77_knell_belfry_anchorite.png',
    title: 'Belfry Anchorite Mech-Reliquary (50 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature heavy elite mech shrine anchorite belfry organ cannon bell hammer 50mm',
    dims: '50 × 50 × 88 mm',
    overhang: '2.75%',
    bed: '19.6 cm²',
    desc: "A cathedral bell walking on clawed legs. A walled-in monk prays behind the lancet in its chest, under an open belfry and spire. Carries a three-rank organ gun and a bell cast as a hammer. On a 50 mm base.",
  },
  {
    id: '78',
    file: '78_knell_resonance_mortar_team.stl',
    preview: 'previews/78_knell_resonance_mortar_team.png',
    title: 'Resonance Bell-Mortar Emplacement (60 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband artillery mortar gun inverted cathedral bell gunshield emplacement 60mm',
    dims: '60 × 60 × 48 mm',
    overhang: '2.33%',
    bed: '28.3 cm²',
    desc: "An upturned cathedral bell on a pierced iron carriage, with hand wheels, elevating gear and a riveted shield. A loader hugs the next round while the gunner stands by with a maul. Sandbags cover the front of the 60 mm base.",
  },
  {
    id: '79',
    file: '79_knell_great_belfry_shrine.stl',
    preview: 'previews/79_knell_great_belfry_shrine.png',
    title: 'Fallen Great Belfry Shrine (3"+ Centerpiece)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction centerpiece terrain building shrine bell tower 3 inch elevated deck diving charge belfry',
    dims: '115 × 109 × 130 mm',
    overhang: '0.89%',
    bed: '120.9 cm²',
    desc: "A ruined belfry with two vaulted bays, a paved gallery 78 mm up and a ladder to reach it. The great bell lies cracked where it fell, still bolted to its headstock. 32 mm bases fit in the bays and on the gallery.",
  },
  {
    id: '80',
    file: '80_knell_modular_belfry_wall.stl',
    preview: 'previews/80_knell_modular_belfry_wall.png',
    title: 'Iron Knell Belfry Trench Wall (FC-50)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction trench wall foam core fc50 50mm xps bronze chime relief parapet bell cross',
    dims: '120 × 47 × 82 mm',
    overhang: '0.56%',
    bed: '54.0 cm²',
    desc: "A 50 mm foam-core trench wall with an alarm bell in a gabled shrine, bronze gongs, clustered shafts and a sandbagged parapet. Joins FC-50 pieces 50–61 flush at both ends, with a flat glue-keyed back.",
  },
  {
    id: '81',
    file: '81_knell_cantor.stl',
    preview: 'previews/81_knell_cantor.png',
    title: 'Cantor of the Knell (32 mm Elite)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature elite cleric priest bishop chaplain crozier bell book mitre 32mm',
    dims: '32 × 32 × 54 mm',
    overhang: '1.86%',
    bed: '8.0 cm²',
    desc: "The Order's battle priest, in mitre and cope with candles on the shoulders. Holds a crozier with a bell hung in its crook, and reads from a chained book. On a 32 mm base.",
  },
  {
    id: '82',
    file: '82_knell_long_toll_marksman.stl',
    preview: 'previews/82_knell_long_toll_marksman.png',
    title: 'Long-Toll Marksman (25 mm Elite)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature elite sniper marksman scoped rifle hood cape scrim 25mm',
    dims: '25 × 25 × 38 mm',
    overhang: '2.15%',
    bed: '4.9 cm²',
    desc: "A hooded sniper in a scrim-netted cape, both hands on a long scoped rifle grounded beside them. On a 25 mm base.",
  },
  {
    id: '83',
    file: '83_knell_sexton_shield_bearer.stl',
    preview: 'previews/83_knell_sexton_shield_bearer.png',
    title: 'Sexton Shield-Bearer (32 mm Heavy)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature elite heavy infantry mechanised armour tower shield pavise mace 32mm',
    dims: '32 × 32 × 45 mm',
    overhang: '3.38%',
    bed: '8.0 cm²',
    desc: "Gravedigger turned heavy infantry. Full plate over the coat, a crested great helm, a lancet tower shield and a bell-headed mace, with a grave shovel across the back. On a 32 mm base.",
  },
  {
    id: '84',
    file: '84_knell_penitent_signaller.stl',
    preview: 'previews/84_knell_penitent_signaller.png',
    title: 'Clapper-Penitent Signaller (25 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature core trooper rifle bayonet pointing sergeant kettle hat candle 25mm',
    dims: '25 × 25 × 40 mm',
    overhang: '2.61%',
    bed: '4.9 cm²',
    desc: "Grounds a bayoneted rifle and points the line forward, a candle burning on their kettle hat. On a 25 mm base.",
  },
  {
    id: '85',
    file: '85_knell_penitent_bayonet.stl',
    preview: 'previews/85_knell_penitent_bayonet.png',
    title: 'Clapper-Penitent with Bayonet (25 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature core trooper rifle bayonet charge melee sallet 25mm',
    dims: '25 × 25 × 38 mm',
    overhang: '2.91%',
    bed: '4.9 cm²',
    desc: "Lunges over the front foot and drives a bayonet down into the mud. Closed bell sallet and gas mask. On a 25 mm base.",
  },
  {
    id: '86',
    file: '86_knell_penitent_raider.stl',
    preview: 'previews/86_knell_penitent_raider.png',
    title: 'Clapper-Penitent Raider (25 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature core trooper trench raider shield pavise club mace melee 25mm',
    dims: '25 × 25 × 39 mm',
    overhang: '2.37%',
    bed: '4.9 cm²',
    desc: "A trench raider behind a planted lancet shield, with a bell-headed club ready to swing. On a 25 mm base.",
  },
  {
    id: '87',
    file: '87_knell_penitent_bomber.stl',
    preview: 'previews/87_knell_penitent_bomber.png',
    title: 'Clapper-Penitent Bomber (25 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature core trooper grenadier grenade bomb thrower basket 25mm',
    dims: '25 × 25 × 42 mm',
    overhang: '3.38%',
    bed: '4.9 cm²',
    desc: "Arm back to throw a bell-headed stick bomb, with a second in hand, three on the belt and a wicker pannier of spares. On a 25 mm base.",
  },
  {
    id: '88',
    file: '88_knell_penitent_toller.stl',
    preview: 'previews/88_knell_penitent_toller.png',
    title: 'Clapper-Penitent Toller (25 mm)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature core trooper standard bearer banner flag musician bell 25mm',
    dims: '27 × 25 × 62 mm',
    overhang: '2.74%',
    bed: '4.9 cm²',
    desc: "Carries the Order's colours on a fork-topped pole and rings a hand bell. The banner overhangs the 25 mm base by about 2 mm.",
  },
  {
    id: '89',
    file: '89_knell_anointer.stl',
    preview: 'previews/89_knell_anointer.png',
    title: 'Anointer (25 mm Medic)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature specialist combat medic surgeon syringe stretcher apron 25mm',
    dims: '25 × 25 × 38 mm',
    overhang: '2.37%',
    bed: '4.9 cm²',
    desc: "Field medic in hood, mask and apron. Raises a syringe of chrism, sets down a medical case and carries a rolled stretcher on the back. On a 25 mm base.",
  },
  {
    id: '90',
    file: '90_knell_furnace_penitent.stl',
    preview: 'previews/90_knell_furnace_penitent.png',
    title: 'Furnace-Penitent (32 mm Specialist)',
    styleLabel: 'Order of the Iron Knell',
    category: 'knell',
    aliases: 'faction warband miniature specialist combat engineer flamethrower fire tanks diving helmet 32mm',
    dims: '32 × 32 × 42 mm',
    overhang: '3.25%',
    bed: '8.0 cm²',
    desc: "A flamethrower engineer in diving helm and leather apron. The lance ends in a bell nozzle, fed by a ribbed hose from twin tanks and a small furnace. On a 32 mm base.",
  },
  // Fortified Frontline Townhouse Strongpoint (91–93 · 3 Magnetized Lift-Off Floors)
  {
    id: '91',
    file: '91_townhouse_ground_floor.stl',
    preview: 'previews/91_townhouse_ground_floor.png',
    title: 'Fortified Townhouse — Ground Floor (Magnetized)',
    styleLabel: 'Fortified Townhouse',
    category: 'townhouse',
    aliases: 'building ruin townhouse strongpoint modular stackable lift off magnet 6x2 stairs shrine ground floor decimated ruins',
    dims: '162 × 133 × 76 mm',
    overhang: '1.65%',
    bed: '191.0 cm²',
    desc: 'Ground story of the 3-level lift-off townhouse strongpoint: thin 2.4 mm weathered flagstone floor, 4.8 mm coursed ashlar stone walls, 42 mm-clear arched front doorway, rear breach, shuttered sandbagged windows, Gothic saint shrine niche, built-in interior wooden staircase, and 4 recessed 6×2 mm top magnet pockets.',
  },
  {
    id: '92',
    file: '92_townhouse_second_floor.stl',
    preview: 'previews/92_townhouse_second_floor.png',
    title: 'Fortified Townhouse — Second Floor (3.1" Deck)',
    styleLabel: 'Fortified Townhouse',
    category: 'townhouse',
    aliases: 'building ruin townhouse strongpoint modular stackable lift off magnet 6x2 half timber ladder stairwell crates upper floor',
    dims: '155 × 131 × 72 mm',
    overhang: '1.45%',
    bed: '172.2 cm²',
    desc: 'Lift-off second story (deck sits at 78.4 mm / 3.09" for Trench Crusade Elevation & Diving Charge): thin 2.4 mm scored plank floor, stairwell cutout with safety rail, 3.6 mm half-timber walls, sandbagged MG firing window, blown-out corner parapet, interior crates, flush attic ladder, and 6×2 mm top & bottom magnet pockets.',
  },
  {
    id: '93',
    file: '93_townhouse_attic_roof.stl',
    preview: 'previews/93_townhouse_attic_roof.png',
    title: 'Fortified Townhouse — Ruined Attic & Slate Roof (6" Deck)',
    styleLabel: 'Fortified Townhouse',
    category: 'townhouse',
    aliases: 'building ruin townhouse strongpoint modular stackable lift off magnet 6x2 slate roof shingles chimney cross sniper nest attic',
    dims: '156 × 129 × 116 mm',
    overhang: '1.58%',
    bed: '141.8 cm²',
    desc: 'Lift-off ruined attic & sniper roof (deck sits at 150.4 mm / 5.92"): thin 2.4 mm plank floor with attic hatch cutout over the 2nd-floor ladder, steep 52° overlapping slate-shingled gables, broken roof joists, sandbagged sniper parapets, coursed stone chimney, Patriarchal Cross finial, and 5 recessed 6×2 mm underside magnet pockets.',
  },
  // The Deep Cut: drop-in trenches for 50 mm foam (94–111)
  {
    id: '94',
    file: '94_deep_straight_wattle.stl',
    preview: 'previews/94_deep_straight_wattle.png',
    title: 'Wattle Straight',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'straight section hurdle revetment 120mm',
    dims: '120 × 60 × 50 mm',
    overhang: '1.36%',
    bed: '71.3 cm²',
    desc: "A tidy stretch of woven hurdle walls held by posts and lashings, with a duckboard floor and a sign telling you to keep low.",
  },
  {
    id: '95',
    file: '95_deep_straight_iron.stl',
    preview: 'previews/95_deep_straight_iron.png',
    title: 'Corrugated Iron Straight',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'straight section sheet metal gas 120mm',
    dims: '120 × 60 × 50 mm',
    overhang: '0.99%',
    bed: '71.3 cm²',
    desc: "Rusted corrugated iron held back by poles, with a gas warning sign on the wall.",
  },
  {
    id: '96',
    file: '96_deep_straight_flooded.stl',
    preview: 'previews/96_deep_straight_flooded.png',
    title: 'Flooded Sandbag Straight',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'straight section water mud 120mm',
    dims: '120 × 60 × 50 mm',
    overhang: '0.85%',
    bed: '71.3 cm²',
    desc: "Slumped sandbag walls over a flooded floor. The duckboards have broken up and something is reaching out of the wall.",
  },
  {
    id: '97',
    file: '97_deep_ladder_60mm.stl',
    preview: 'previews/97_deep_ladder_60mm.png',
    title: 'Ladder Section (60 mm)',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'half straight over the top trench ladder',
    dims: '60 × 60 × 56 mm',
    overhang: '1.23%',
    bed: '35.6 cm²',
    desc: "A half-length section with the ladder over the top and a shell case hung up as a gas alarm.",
  },
  {
    id: '98',
    file: '98_deep_corner.stl',
    preview: 'previews/98_deep_corner.png',
    title: 'Corner',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'bend turn 90 degree',
    dims: '120 × 120 × 50 mm',
    overhang: '0.94%',
    bed: '106.9 cm²',
    desc: "A right-angle turn on three 60 mm squares, with a post at the inside corner and a sign for the front line.",
  },
  {
    id: '99',
    file: '99_deep_dogleg.stl',
    preview: 'previews/99_deep_dogleg.png',
    title: 'Dog-Leg',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'traverse zigzag s bend',
    dims: '120 × 120 × 50 mm',
    overhang: '0.92%',
    bed: '106.9 cm²',
    desc: "Shifts the lane one square sideways, so nobody can shoot straight down the trench.",
  },
  {
    id: '100',
    file: '100_deep_t_junction.stl',
    preview: 'previews/100_deep_t_junction.png',
    title: 'T-Junction',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'three way crossroads drain signpost',
    dims: '120 × 120 × 50 mm',
    overhang: '0.74%',
    bed: '107.1 cm²',
    desc: "Joins three lanes round a drain grating and a finger post. Shells are stacked against the wall.",
  },
  {
    id: '101',
    file: '101_deep_steps.stl',
    preview: 'previews/101_deep_steps.png',
    title: 'Steps to Open Ground',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'stairs ramp exit entrance',
    dims: '120 × 60 × 50 mm',
    overhang: '0.82%',
    bed: '71.1 cm²',
    desc: "Log-faced steps climb from the duckboards to the top of the foam in four rises. Use it to end a lane.",
  },
  {
    id: '102',
    file: '102_deep_fire_bay.stl',
    preview: 'previews/102_deep_fire_bay.png',
    title: 'Fire Bay',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'firestep loophole sniper parapet periscope',
    dims: '120 × 120 × 65 mm',
    overhang: '0.83%',
    bed: '142.9 cm²',
    desc: "A lane with a fire step 26 mm up behind it, and three loopholes through a sandbag parapet. The middle one has a steel sniper plate. 32 mm bases fit on the step.",
  },
  {
    id: '103',
    file: '103_deep_dugout.stl',
    preview: 'previews/103_deep_dugout.png',
    title: 'Dugout',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'bunker bunk room interior furnished',
    dims: '120 × 120 × 50 mm',
    overhang: '1.20%',
    bed: '142.9 cm²',
    desc: "A lane with a doorway through to a boarded room, furnished with a bunk, boots and a footlocker. Print the roof (104) as its lid.",
  },
  {
    id: '104',
    file: '104_deep_log_roof.stl',
    preview: 'previews/104_deep_log_roof.png',
    title: 'Log and Sandbag Roof',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'lid cover dugout stovepipe',
    dims: '120 × 73 × 24 mm',
    overhang: '1.86%',
    bed: '83.6 cm²',
    desc: "A loose roof of logs, earth and sandbags. It lids the dugout (103) or covers any straight section. Lift it off to reach the models.",
  },
  {
    id: '105',
    file: '105_deep_gun_pit.stl',
    preview: 'previews/105_deep_gun_pit.png',
    title: 'Gun Pit',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'emplacement mortar artillery round',
    dims: '120 × 120 × 50 mm',
    overhang: '0.96%',
    bed: '142.8 cm²',
    desc: "A round sandbagged pit at the end of a lane, with a boarded platform for a gun or a 60 mm base.",
  },
  {
    id: '106',
    file: '106_deep_cave_in.stl',
    preview: 'previews/106_deep_cave_in.png',
    title: 'Cave-In',
    styleLabel: 'The Deep Cut · Trench',
    category: 'deep',
    aliases: 'collapsed breach blocked difficult ground rubble',
    dims: '120 × 60 × 50 mm',
    overhang: '0.92%',
    bed: '71.3 cm²',
    desc: "A near miss has brought one wall down across the lane. Models climb over it. A 25 mm base can squeeze past.",
  },
  {
    id: '107',
    file: '107_deep_parapet_bags.stl',
    preview: 'previews/107_deep_parapet_bags.png',
    title: 'Sandbag Parapet (120 mm)',
    styleLabel: 'The Deep Cut · Parapet',
    category: 'deep',
    aliases: 'cover breastwork loose',
    dims: '120 × 30 × 17 mm',
    overhang: '0.55%',
    bed: '34.0 cm²',
    desc: "Sits along the rim and hides the seam between print and foam.",
  },
  {
    id: '108',
    file: '108_deep_parapet_wire.stl',
    preview: 'previews/108_deep_parapet_wire.png',
    title: 'Wired Parapet (120 mm)',
    styleLabel: 'The Deep Cut · Parapet',
    category: 'deep',
    aliases: 'barbed wire stakes loose',
    dims: '120 × 32 × 26 mm',
    overhang: '0.83%',
    bed: '34.6 cm²',
    desc: "Timber and iron along the rim with a row of stakes, drilled so you can thread real wire.",
  },
  {
    id: '109',
    file: '109_deep_parapet_outer_corner.stl',
    preview: 'previews/109_deep_parapet_outer_corner.png',
    title: 'Outside Corner Parapet',
    styleLabel: 'The Deep Cut · Parapet',
    category: 'deep',
    aliases: 'cover breastwork corner loose',
    dims: '33 × 33 × 19 mm',
    overhang: '0.73%',
    bed: '10.7 cm²',
    desc: "Sandbags round a corner where the foam juts into the trench.",
  },
  {
    id: '110',
    file: '110_deep_parapet_inner_corner.stl',
    preview: 'previews/110_deep_parapet_inner_corner.png',
    title: 'Inside Corner Parapet',
    styleLabel: 'The Deep Cut · Parapet',
    category: 'deep',
    aliases: 'cover breastwork corner loose',
    dims: '56 × 56 × 16 mm',
    overhang: '1.23%',
    bed: '23.4 cm²',
    desc: "Sandbags round a corner where the trench cuts into the foam, with a barrel and a dud shell behind.",
  },
  {
    id: '111',
    file: '111_deep_parapet_half.stl',
    preview: 'previews/111_deep_parapet_half.png',
    title: 'Sandbag Parapet (60 mm)',
    styleLabel: 'The Deep Cut · Parapet',
    category: 'deep',
    aliases: 'cover breastwork half loose',
    dims: '60 × 30 × 21 mm',
    overhang: '0.82%',
    bed: '17.0 cm²',
    desc: "The half-length parapet, with a rifle left leaning on the bags.",
  },
  {
    id: '112',
    file: '112_apothecary_ground_floor.stl',
    preview: 'previews/112_apothecary_ground_floor.png',
    title: 'Ruined Apothecary — Ground Floor',
    styleLabel: 'Frontline Street · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'apothecary dressing station hospital ground stairs magnets 6x2 thin floor ashlar storefront',
    dims: '132 × 159 × 76 mm',
    overhang: '1.67%',
    bed: '177.9 cm²',
    desc: 'Thin 2.4 mm flat flagstone floor with 4.8 mm chipped ashlar walls, Gothic storefront archway, apothecary guild cross plaque, sandbagged street window, breached alley entry, triage counter, solid interior staircase, and 4 corner 6×2 mm magnet pockets.',
  },
  {
    id: '113',
    file: '113_apothecary_second_floor.stl',
    preview: 'previews/113_apothecary_second_floor.png',
    title: 'Ruined Apothecary — Second Floor (3.1" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'apothecary upper half timber corbel jetty balcony stairwell ladder magnets 6x2',
    dims: '123 × 156 × 72 mm',
    overhang: '1.51%',
    bed: '159.7 cm²',
    desc: 'Thin 2.4 mm plank deck (sits at 78.4 mm / 3.09") with framed stairwell opening & guard rail, 45° corbeled stone street sill, blown-out left sandbag firing balcony, flush rear timber attic ladder, and 4 underside + 4 top 6×2 mm magnet pockets.',
  },
  {
    id: '114',
    file: '114_apothecary_attic_roof.stl',
    preview: 'previews/114_apothecary_attic_roof.png',
    title: 'Ruined Apothecary — Stepped-Gable Attic (6" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'apothecary crow step dutch flemish gable slate roof chimney cross sniper hatch magnets 6x2',
    dims: '121 × 156 × 100 mm',
    overhang: '1.56%',
    bed: '136.2 cm²',
    desc: 'Thin 2.4 mm plank attic deck (sits at 150.4 mm / 5.92") with ladder hatch & blast crater, street-facing crow-stepped Flemish Gothic gable crowned by a Patriarchal Cross, steep 52° overlapping slate roof, stone chimney, exposed rafters, sandbags, and 4 underside magnet pockets.',
  },
  {
    id: '115',
    file: '115_tavern_ground_floor.stl',
    preview: 'previews/115_tavern_ground_floor.png',
    title: 'The Black Chalice Tavern — Ground Floor',
    styleLabel: 'Frontline Street · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'tavern inn pub black chalice taproom barrels bar hearth fireplace stairs magnets 6x2',
    dims: '182 × 127 × 76 mm',
    overhang: '1.92%',
    bed: '208.3 cm²',
    desc: 'Wide street-frontage fortified inn with thin 2.4 mm flagstone floor, broad 42 mm arched taproom entry, Black Chalice relief signboard, solid stone fireplace hearth breast, bar counter, hooped ale barrels, rear courtyard door, interior stairs, and 6 top 6×2 mm magnet pockets.',
  },
  {
    id: '116',
    file: '116_tavern_second_floor.stl',
    preview: 'previews/116_tavern_second_floor.png',
    title: 'The Black Chalice Tavern — Billeting Hall (3.1" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'tavern inn billeting hall second floor half timber mg nest sandbags ladder magnets 6x2',
    dims: '179 × 123 × 72 mm',
    overhang: '1.76%',
    bed: '188.8 cm²',
    desc: 'Thin 2.4 mm plank billeting hall (78.4 mm / 3.09" deck) with stairwell railing, X-braced half-timber walls, shelled front-right sandbagged heavy-weapon corner, stone chimney breast, flush wall ladder, supply crates, and 6 underside + 5 top 6×2 mm magnet pockets.',
  },
  {
    id: '117',
    file: '117_tavern_attic_roof.stl',
    preview: 'previews/117_tavern_attic_roof.png',
    title: 'The Black Chalice Tavern — Dormer Roof Loft (6" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'tavern dormer window slate roof chimney sniper loft crater hatch magnets 6x2',
    dims: '180 × 122 × 102 mm',
    overhang: '1.73%',
    bed: '158.1 cm²',
    desc: 'Thin 2.4 mm loft deck (150.4 mm / 5.92") with ladder hatch & blast cutout, steep 52° staggered slate roof featuring a projecting street-facing gabled sniper dormer, massive right-gable stone chimney stack, broken rafters, sandbags, and 5 underside 6×2 mm magnet pockets.',
  },
  {
    id: '118',
    file: '118_belltower_ground_arch.stl',
    preview: 'previews/118_belltower_ground_arch.png',
    title: 'Bell-Tower Gatehouse — Ground Archway',
    styleLabel: 'Frontline Street · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'bell tower gatehouse archway pass through street gate buttress stairs magnets 6x2',
    dims: '126 × 127 × 76 mm',
    overhang: '1.56%',
    bed: '139.8 cm²',
    desc: 'Fortified civic gatehouse base with thin 2.4 mm cobble floor, 42 mm pass-through Gothic street archway front-to-back, sloped buttresses, sandbagged checkpoint slit, side sally port, tucked right-wall staircase clear of the gate lane, and 4 heavy corner 6×2 mm magnet pockets.',
  },
  {
    id: '119',
    file: '119_belltower_second_guardroom.stl',
    preview: 'previews/119_belltower_second_guardroom.png',
    title: 'Bell-Tower Gatehouse — Watch Guardroom (3.1" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'bell tower guardroom watch gallery corbel ledge half timber breached rear ladder magnets 6x2',
    dims: '125 × 125 × 72 mm',
    overhang: '1.62%',
    bed: '125.4 cm²',
    desc: 'Thin 2.4 mm guardroom deck (78.4 mm / 3.09") with stairwell rail, 45° corbeled stone watch-gallery ledges on front & left walls, half-timber watch embrasures, breached rear parapet for hand access, flush belfry wall ladder, and 4 underside + 4 top 6×2 mm magnet pockets.',
  },
  {
    id: '120',
    file: '120_belltower_belfry_spire.stl',
    preview: 'previews/120_belltower_belfry_spire.png',
    title: 'Bell-Tower Gatehouse — Belfry & Slate Spire (6" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'bell tower belfry spire hipped slate roof cracked war bell patriarchal cross sniper magnets 6x2',
    dims: '125 × 125 × 147 mm',
    overhang: '1.86%',
    bed: '131.7 cm²',
    desc: 'Towering belfry & 52° 4-sided hipped slate spire (295 mm / 11.6" assembled!) with thin 2.4 mm deck at 150.4 mm, wide Gothic bell arches & twin lancets, cracked war bell resting in an oak cradle, jagged spire shell breach, Patriarchal Cross finial, and 4 underside magnet pockets.',
  },
  {
    id: '121',
    file: '121_basilica_ground_nave.stl',
    preview: 'previews/121_basilica_ground_nave.png',
    title: 'Basilica of the Iron Word — Ground Nave & Sanctuary',
    styleLabel: 'Syncretic Basilica · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'church basilica cathedral syncretic orthodox byzantine romanesque round arch iconostasis altar reliquary bunker stairs magnets 6x2',
    dims: '210 × 173 × 76 mm',
    overhang: '2.56%',
    bed: '283.0 cm²',
    desc: 'Large Byzantine-Romanesque war-basilica ground nave with thin 2.4 mm flagstone floor, round semi-circular stepped portals, WWI concrete window blast shields, 3-arch interior Iconostasis screen, semi-circular eastern apse housing a Saint\'s Reliquary Altar, interior stairs, and 6 top 6×2 mm magnet pockets.',
  },
  {
    id: '122',
    file: '122_basilica_second_gallery.stl',
    preview: 'previews/122_basilica_second_gallery.png',
    title: 'Basilica of the Iron Word — Triforium Gallery (3.1" Deck)',
    styleLabel: 'Syncretic Basilica · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'church basilica triforium balcony gallery apse conch half dome romanesque sandbags ladder magnets 6x2',
    dims: '208 × 160 × 72 mm',
    overhang: '2.63%',
    bed: '206.0 cm²',
    desc: 'U-shaped open Byzantine triforium gallery (78.4 mm / 3.09" deck) overlooking the nave below, with thin 2.4 mm plank walkways, round Romanesque arcade windows, shelled south-east sandbagged firing breach, rounded eastern apse half-dome conch, flush wall ladder, and 6 underside + 6 top magnet pockets.',
  },
  {
    id: '123',
    file: '123_basilica_cupola_dome.stl',
    preview: 'previews/123_basilica_cupola_dome.png',
    title: 'Basilica of the Iron Word — Byzantine Cupola & Synod Roof (6" Deck)',
    styleLabel: 'Syncretic Basilica · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'church basilica dome cupola drum syncretic orthodox cross synod listening dish radio sniper roof magnets 6x2',
    dims: '175 × 158 × 121 mm',
    overhang: '4.34%',
    bed: '237.8 cm²',
    desc: 'Fortified basilica roof terrace (150.4 mm / 5.92" deck) crowned by a broad ribbed hemispherical Byzantine dome on an 8-window octagonal drum, artillery-breached for sniper play, topped with a three-barred Syncretic Orthodox Cross, plus a Synod of Strategic Prophecy listening dish & 6 underside magnet pockets.',
  },
  {
    id: '124',
    file: '124_deep_junction_fc50.stl',
    preview: 'previews/124_deep_junction_fc50.png',
    title: 'FC-50 Junction',
    styleLabel: 'The Deep Cut · Junction',
    category: 'deep',
    aliases: 'connector link mouth entrance wide narrow foam core fire step wall',
    dims: '180 × 46 × 55 mm',
    overhang: '0.87%',
    bed: '81.1 cm²',
    desc: "Lets a narrow lane open off the wide foam-core trench. Takes the place of 180 mm of FC-50 wall, with a boarded fire step either side of the opening and signs for both trenches.",
  },
  {
    id: '125',
    file: '125_deep_sap_head.stl',
    preview: 'previews/125_deep_sap_head.png',
    title: 'Sap Head',
    styleLabel: 'The Deep Cut · Dead End',
    category: 'deep',
    aliases: 'dead end mine tunnel gallery canary listening post stop',
    dims: '60 × 60 × 50 mm',
    overhang: '0.90%',
    bed: '35.5 cm²',
    desc: "The end of a lane. A mine gallery has been started in the face, with the spoil bagged up, a pick to hand and a canary on the wall.",
  },
  {
    id: '126',
    file: '126_deep_footbridge.stl',
    preview: 'previews/126_deep_footbridge.png',
    title: 'Footbridge',
    styleLabel: 'The Deep Cut · Crossing',
    category: 'deep',
    aliases: 'bridge plank crossing walkway span duckboard',
    dims: '45 × 108 × 22 mm',
    overhang: '0.57%',
    bed: '46.2 cm²',
    desc: "A plank bridge over a lane, wide enough for 32 mm bases. Rests on the foam between parapets. The stakes are drilled for a wire or string handrail.",
  },
];

const FILAMENTS = {
  clay: { color: 0xb9af9c, roughness: 0.78, metalness: 0.06 },
  concrete: { color: 0xa2a7ac, roughness: 0.84, metalness: 0.05 },
  iron: { color: 0x6f747a, roughness: 0.45, metalness: 0.55 },
  charcoal: { color: 0x3b3a38, roughness: 0.68, metalness: 0.14 },
};

const KITS = [
  {
    key: 'deep',
    pillar: 'trenchworks',
    pillarLabel: 'Trenchworks',
    shortName: 'The Deep Cut',
    title: 'The Deep Cut — Drop-In 50 mm Foam Trenches',
    range: 'Pieces 94–111 & 124–126',
    desc: 'One-piece sunken trench lanes (floor + both walls together) that drop into 60 mm-wide channels cut from standard 50 mm XPS foam, with loose sandbag & wire parapets plus FC-50 junction, sap head, and footbridge.',
    banner: 'previews/deep_cut.jpg',
    specs: ['50 mm XPS Foam Drop-In', '60 mm Cut Grid', '32 mm Base Lanes', 'Supports OFF'],
    downloads: [
      { label: 'Download Core Set (18 STLs · 83.6 MB .zip)', href: 'stl/deep_cut.zip', primary: true },
      { label: 'Download FC-50 Links (3 STLs · 10.8 MB .zip)', href: 'stl/deep_cut_links.zip', primary: false },
    ],
    extras: [
      { label: 'Inside view', href: 'previews/deep_cut_inside.jpg' },
      { label: 'Foam cutting plan', href: 'previews/deep_cut_foam.jpg' },
      { label: 'FC-50 junction', href: 'previews/deep_cut_links.jpg' },
      { label: 'Sheets 23–26 & 31', href: 'previews/sheet_23_deep_straights.png' },
    ],
    pieceIds: ['94','95','96','97','98','99','100','101','102','103','104','105','106','107','108','109','110','111','124','125','126'],
    aliases: 'deep cut sunken foam 50mm xps drop in lane trench trenches dugout gun pit parapet junction sap footbridge',
  },
  {
    key: 'foam',
    pillar: 'trenchworks',
    pillarLabel: 'Trenchworks',
    shortName: 'FC-50 Foam-Core',
    title: '50 mm XPS Foam-Core Trench Works (FC-50)',
    range: 'Pieces 50–65',
    desc: 'Modular sunken trench revetment liners with dead-flat 50 mm glue-keyed backs designed to wrap 60 mm-multiple XPS foam blocks — includes 4 wall styles, 90°/45° bastion corners, dugout portal, MG bay, stairs, breach, duckboards, parapet cap & 150 mm bridge.',
    banner: 'previews/foam_trench_diorama.png',
    specs: ['50 mm XPS Foam-Wrap', '60 mm Grid Multiples', '32 mm Firestep', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (16 STLs · 8.3 MB .zip)', href: 'stl/foam_trench_works.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 11', href: 'previews/sheet_11_fc_revetment_walls.png' },
      { label: 'Sheet 12', href: 'previews/sheet_12_fc_corners_spacers.png' },
      { label: 'Sheet 13', href: 'previews/sheet_13_fc_bunkers_breach.png' },
      { label: 'Sheet 14', href: 'previews/sheet_14_fc_floors_caps_bridge.png' },
    ],
    pieceIds: ['50','51','52','53','54','55','56','57','58','59','60','61','62','63','64','65'],
    aliases: 'fc50 fc-50 foam core 50mm xps trench revetment sunken bulkhead timber concrete bunker bridge duckboard',
  },
  {
    key: 'trench',
    pillar: 'trenchworks',
    pillarLabel: 'Trenchworks',
    shortName: 'Freestanding Trenches',
    title: 'Freestanding Modular Trench Network',
    range: 'Pieces 01–07 & 15–19',
    desc: 'Complete tabletop trenchworks with sloped outer mud berms (no foam required): corrugated iron, heavy timber & Gothic concrete walls, 90° inner/outer zigzag corners, bunker embrasure, artillery breach, end-caps, assault steps, duckboards & crossing bridge.',
    banner: 'previews/diorama_assembly.png',
    specs: ['No Foam Needed', '34 / 12 / 36 mm Profile', 'Zigzag Fire-Bays', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (12 STLs · 6.1 MB .zip)', href: 'stl/modular_trench_network.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 1', href: 'previews/sheet_1_walls_and_corner.png' },
      { label: 'Sheet 2', href: 'previews/sheet_2_bunker_breach_scatter.png' },
      { label: 'Sheet 4', href: 'previews/sheet_4_trench_network.png' },
    ],
    pieceIds: ['01','02','03','04','05','06','07','15','16','17','18','19'],
    aliases: 'freestanding modular trench network wall walls corrugated iron timber gothic concrete corner bunker breach duckboard bridge endcap',
  },
  {
    key: 'crooked',
    pillar: 'trenchworks',
    pillarLabel: 'Trenchworks',
    shortName: 'The Crooked Line',
    title: 'The Crooked Line — 45° Bends & Sally Port',
    range: 'Pieces 66–68',
    desc: 'Expansion kit matching the exact 34/12/36 mm Freestanding Trench Network profile: ground-level arched Sally Port gate for 40 mm bases plus inner and outer 45° zigzag trench bends.',
    banner: 'previews/crooked_line.jpg',
    specs: ['Matches Freestanding Kit', '45° Zigzag Angles', '40 mm Gate Clearance', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (3 STLs · 2.4 MB .zip)', href: 'stl/crooked_line.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 15', href: 'previews/sheet_15_crooked_line.png' },
    ],
    pieceIds: ['66','67','68'],
    aliases: 'crooked line 45 degree bend bends sally port gate freestanding trench expansion',
  },
  {
    key: 'rail',
    pillar: 'buildings',
    pillarLabel: 'Ruins & Railway',
    shortName: 'Blackbell Junction',
    title: 'Blackbell Junction — Ruined Railway Yard',
    range: 'Pieces 69–74',
    desc: 'Complete shelled WWI railhead complex: Station Clock Hall, sawtooth Freight Shed, vaulted Railway Water Tower, towering Grand Concourse hall, bombed-out passenger carriage, and Steam Shunter locomotive.',
    banner: 'previews/blackbell_junction_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'blackbell_junction',
    specs: ['Floorless & With-Floor', 'Thin 4.8 mm Stone Walls', '32–40 mm Lanes', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (6 STLs · 1.4 MB .zip)', setZip: 'blackbell_junction', primary: true },
    ],
    extras: [
      { label: 'Sheet 16', href: 'previews/sheet_16_blackbell_junction_floorless.png', floorPreview: true },
      { label: 'Sheet 17', href: 'previews/sheet_17_blackbell_platform_floorless.png', floorPreview: true },
    ],
    pieceIds: ['69','70','71','72','73','74'],
    aliases: 'blackbell junction railway train station depot concourse freight shed water tower steam shunter carriage last train',
  },
  {
    key: 'abbey',
    pillar: 'buildings',
    pillarLabel: 'Ruins & Railway',
    shortName: 'Last Vigil Abbey',
    title: 'Last Vigil Abbey — Courtyard Ruin Set',
    range: 'Pieces 44–46',
    desc: 'Three single-piece Gothic abbey ruins designed to frame a skirmish courtyard: twin-guardroom West Gatehouse (40 mm clearance), open-nave Chapel of the Vigil, and triple-arched Cloister Infirmary.',
    banner: 'previews/last_vigil_abbey_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'last_vigil_abbey',
    specs: ['Floorless & With-Floor', 'Thin 4.8 mm Walls', 'Single-Piece Prints', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (3 STLs · 0.6 MB .zip)', setZip: 'last_vigil_abbey', primary: true },
    ],
    extras: [
      { label: 'Sheet 9', href: 'previews/sheet_9_last_vigil_abbey_floorless.png', floorPreview: true },
      { label: 'Original thick-wall archive (.zip)', href: 'stl/original_farm_abbey.zip', download: true },
    ],
    pieceIds: ['44','45','46'],
    aliases: 'last vigil abbey monastery gatehouse chapel infirmary gothic ruin courtyard building',
  },
  {
    key: 'farm',
    pillar: 'buildings',
    pillarLabel: 'Ruins & Railway',
    shortName: 'Cinderbrook Farm',
    title: 'Cinderbrook Farm — Rural Strongpoint Set',
    range: 'Pieces 47–49',
    desc: 'Shelled countryside hamlet for open-ground firefights: half-timbered Old Farmhouse, wide-lane Threshing Barn (40 mm clearance), and banded Grain Silo & Feed Store LoS blocker.',
    banner: 'previews/cinderbrook_farm_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'cinderbrook_farm',
    specs: ['Floorless & With-Floor', 'Thin 3.6–4.8 mm Walls', 'Single-Piece Prints', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (3 STLs · 0.7 MB .zip)', setZip: 'cinderbrook_farm', primary: true },
    ],
    extras: [
      { label: 'Sheet 10', href: 'previews/sheet_10_cinderbrook_farm_floorless.png', floorPreview: true },
      { label: 'Original thick-wall archive (.zip)', href: 'stl/original_farm_abbey.zip', download: true },
    ],
    pieceIds: ['47','48','49'],
    aliases: 'cinderbrook farm farmhouse threshing barn grain silo rural ruins building',
  },
  {
    key: 'centerpiece',
    pillar: 'battlefield',
    pillarLabel: 'Battlefield & Scatter',
    shortName: 'Centerpieces & Artillery',
    title: '3″+ Battlefield Centerpieces & Heavy Artillery',
    range: 'Pieces 20–25',
    desc: 'Six high-impact tabletop focal points built for Trench Crusade Elevation & Diving Charge rules: Hex Pillbox Bunker, Ruined Chapel Apse, Sniper Radio Watchtower, Mark-IV Tank Wreck, Heavy Mortar Pit & Field Howitzer.',
    banner: 'previews/sheet_5_centerpieces_floorless.png',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'battlefield_centerpieces',
    specs: ['3″+ Elevated Decks', 'Heavy LoS Blockers', 'Artillery & Tank', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (6 STLs · 2.5 MB .zip)', setZip: 'battlefield_centerpieces', primary: true },
    ],
    extras: [
      { label: 'Sheet 5', href: 'previews/sheet_5_centerpieces_floorless.png', floorPreview: true },
    ],
    pieceIds: ['20','21','22','23','24','25'],
    aliases: 'centerpiece centerpieces pillbox bunker chapel watchtower tank wreck mortar howitzer artillery elevation 3 inch',
  },
  {
    key: 'faction',
    pillar: 'battlefield',
    pillarLabel: 'Battlefield & Scatter',
    shortName: 'All-Faction Shrines',
    title: 'All-Faction Shrines & Modular Trench Walls',
    range: 'Pieces 26–33',
    desc: 'Iconic faction-themed terrain covering all core Trench Crusade armies: Iron Sultanate wall & brazier, Heretic Legion wall & hell-pyramid, Black Grail blight pool & ossuary well, Trench Pilgrim Golgotha cross, and Court of the Serpent infernal altar.',
    banner: 'previews/sheet_6_faction_terrain.png',
    specs: ['All Core Factions', 'Walls Match 34/12/36 Profile', 'LoS & Objectives', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (8 STLs · 2.7 MB .zip)', href: 'stl/faction_terrain.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 6', href: 'previews/sheet_6_faction_terrain.png' },
    ],
    pieceIds: ['26','27','28','29','30','31','32','33'],
    aliases: 'faction shrines iron sultanate heretic legion black grail trench pilgrims court serpent altar brazier obelisk cross',
  },
  {
    key: 'forest',
    pillar: 'battlefield',
    pillarLabel: 'Battlefield & Scatter',
    shortName: 'Blasted Forest',
    title: 'Blasted Forest — Shell-Stripped Woodland',
    range: 'Pieces 41–43',
    desc: 'Three artillery-shattered woodland pieces for breaking sightlines across No-Man\'s-Land: Shattered Copse, Shell-Torn Clearing (fits a 32 mm base at center), and Deadfall Barricade.',
    banner: 'previews/sheet_8_blasted_forest.png',
    specs: ['Max 28.9° Overhang', 'Flat Bases', 'LoS & Cover', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (3 STLs · 0.9 MB .zip)', href: 'stl/blasted_forest.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 8', href: 'previews/sheet_8_blasted_forest.png' },
    ],
    pieceIds: ['41','42','43'],
    aliases: 'blasted forest woods trees copse clearing deadfall barricade natural cover',
  },
  {
    key: 'scatter',
    pillar: 'battlefield',
    pillarLabel: 'Battlefield & Scatter',
    shortName: 'Scatter & Objectives',
    title: 'No-Man\'s-Land Scatter, Obstacles & Objectives',
    range: 'Pieces 08–14 & 34–40',
    desc: 'Complete 14-piece battlefield dressing & scenario objective kit: sandbag barricades, shell craters, barbed wire, ammo crates, grave cairn, shell dump, shattered shrine, dragon\'s teeth, Czech hedgehogs, field radio post, reliquary chest, mud sump, dugout door & War Organ.',
    banner: 'previews/sheet_3_no_mans_land_scatter.png',
    specs: ['14 Battlefield Pieces', 'Scenario Objectives', 'Dangerous & Cover Terrain', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Kit (14 STLs · 3.6 MB .zip)', href: 'stl/scatter_and_objectives.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 3', href: 'previews/sheet_3_no_mans_land_scatter.png' },
      { label: 'Sheet 7', href: 'previews/sheet_7_obstacles_objectives.png' },
      { label: 'War Organ render', href: 'previews/war_organ_studio.jpg' },
    ],
    pieceIds: ['08','09','10','11','12','13','14','34','35','36','37','38','39','40'],
    aliases: 'scatter obstacles objectives sandbag crater barbed wire ammo crates grave cross shell dump shrine dragon teeth hedgehog radio reliquary mud sump dugout war organ',
  },
  {
    key: 'knell',
    pillar: 'warband',
    pillarLabel: 'Original Faction',
    shortName: 'Order of the Iron Knell',
    title: 'The Order of the Iron Knell — Faction & Warband',
    range: 'Pieces 75–90',
    desc: 'Complete original Trench Crusade warband & faction terrain set: 14 support-free miniatures on sculpted 25–60 mm bases (Bell-Master Warden, Cantor, Marksman, Sexton, 6 Penitents, Anointer, Furnace-Penitent, Belfry Anchorite & Bell-Mortar) plus Fallen Great Belfry Shrine & FC-50 Belfry Wall.',
    banner: 'previews/iron_knell_faction.jpg',
    specs: ['14 Warband Models + 2 Terrain', '25–60 mm Sculpted Bases', '0.12 mm Recommended', 'Supports OFF'],
    downloads: [
      { label: 'Download Full Faction (16 STLs · 43.5 MB .zip)', href: 'stl/iron_knell.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 18', href: 'previews/sheet_18_iron_knell.png' },
      { label: 'Sheet 19', href: 'previews/sheet_19_iron_knell_elites.png' },
      { label: 'Sheet 20', href: 'previews/sheet_20_iron_knell_penitents.png' },
      { label: 'Sheet 21', href: 'previews/sheet_21_iron_knell_support.png' },
    ],
    pieceIds: ['75','76','77','78','79','80','81','82','83','84','85','86','87','88','89','90'],
    aliases: 'order of the iron knell faction warband models miniatures bell warden penitent anchorite mortar cantor marksman sexton anointer furnace belfry',
  },
];

const STREET_BUILDINGS = [
  { key: 'basilica', name: 'Basilica of the Iron Word', zip: 'stl/syncretic_basilica.zip', pieceIds: ['121','122','123'] },
  { key: 'townhouse', name: 'Fortified Townhouse', zip: 'stl/fortified_townhouse.zip', pieceIds: ['91','92','93'] },
  { key: 'apothecary', name: 'Ruined Apothecary', zip: 'stl/ruined_apothecary.zip', pieceIds: ['112','113','114'] },
  { key: 'tavern', name: 'Black Chalice Tavern', zip: 'stl/black_chalice_tavern.zip', pieceIds: ['115','116','117'] },
  { key: 'belltower', name: 'Bell-Tower Gatehouse', zip: 'stl/belltower_gatehouse.zip', pieceIds: ['118','119','120'] },
];

const PIECE_BY_ID = new Map(PIECES.map(p => [p.id, p]));

// Keep the catalog identities stable for Prev/Next while changing the printable file.
let withFloor = false;
try { withFloor = localStorage.getItem('buildingFloors') === 'on'; } catch { /* private browsing */ }

function hasThinWalls(piece) {
  return !!piece.floorless && ['abbey', 'farm', 'rail'].includes(piece.category);
}

function stlPath(piece) {
  return 'stl/' + piece.file + (hasThinWalls(piece) ? '?v=74' : '');
}

function edition(piece) {
  if (!piece.floorless) return piece;
  const version = hasThinWalls(piece) ? '?v=74' : '';
  if (withFloor) return { ...piece, preview: piece.preview + version };
  return {
    ...piece, ...piece.floorless,
    file: 'floorless/' + piece.file.replace('.stl', '_floorless.stl'),
    preview: piece.preview.replace('.png', '_floorless.png') + version,
    overhang: '0.00%',
  };
}

function resolveSetZip(zipBase) {
  const href = (withFloor ? 'stl/' + zipBase : 'stl/floorless/' + zipBase) + '.zip?v=127';
  const download = zipBase + (withFloor ? '.zip' : '_floorless.zip');
  return { href, download };
}

function resolveFloorPreview(path) {
  const clean = path.split('?')[0].replace('_floorless.', '.');
  return (withFloor ? clean : clean.replace(/\.(jpg|png)$/, '_floorless.$1')) + '?v=127';
}

function getParentBundle(piece) {
  const street = STREET_BUILDINGS.find(b => b.pieceIds.includes(piece.id));
  if (street) {
    return {
      name: street.name,
      href: street.zip + '?v=127',
      download: street.zip.split('/').pop(),
      jumpHref: '#frontline-street',
      btnLabel: `Download ${street.name.split(' ')[0]} (.zip)`,
    };
  }
  if (['124', '125', '126'].includes(piece.id)) {
    return {
      name: 'Deep Cut FC-50 Links',
      href: 'stl/deep_cut_links.zip?v=127',
      download: 'deep_cut_links.zip',
      jumpHref: '#kit-deep',
      btnLabel: 'Download Deep Cut Links (.zip)',
    };
  }
  const kit = KITS.find(k => k.pieceIds.includes(piece.id)) || KITS[0];
  const dl = kit.downloads[0];
  const resolved = dl.setZip ? resolveSetZip(dl.setZip) : { href: dl.href + '?v=127', download: dl.href.split('/').pop() };
  return {
    name: kit.shortName,
    href: resolved.href,
    download: resolved.download,
    jumpHref: `#kit-${kit.key}`,
    btnLabel: `Download ${kit.shortName} (.zip)`,
  };
}

function updateFloorControls() {
  document.querySelectorAll('[data-floor]').forEach(button => {
    const selected = (button.dataset.floor === 'on') === withFloor;
    button.classList.toggle('is-active', selected);
    button.setAttribute('aria-pressed', String(selected));
  });
  const floorlessPack = document.getElementById('floorless-pack');
  if (floorlessPack) floorlessPack.hidden = withFloor;

  const kit = 'trench_crusade_fdm_terrain_kit';
  document.querySelectorAll('[data-kit], [data-set-zip]').forEach(link => {
    const name = link.dataset.setZip || kit;
    const original = name === kit ? kit : 'stl/' + name;
    const variant = name === kit ? 'terrain_kit' : name;
    link.href = (withFloor ? original : 'stl/floorless/' + variant) + '.zip?v=127';
    link.download = name + (withFloor ? '.zip' : '_floorless.zip');
  });
  document.querySelectorAll('[data-floor-preview]').forEach(el => {
    const attr = el.tagName === 'IMG' ? 'src' : 'href';
    const cur = el.getAttribute(attr);
    if (!cur) return;
    el.setAttribute(attr, resolveFloorPreview(cur));
  });
  document.querySelectorAll('.piece-list-btn').forEach(btn => {
    const base = PIECE_BY_ID.get(btn.dataset.id);
    if (!base || !base.floorless) return;
    const piece = edition(base);
    btn.querySelector('.piece-dim-mini').textContent = piece.overhang;
    btn.querySelector('.piece-name').textContent = piece.title;
  });
  [...pieceSelect.options].forEach(opt => {
    const base = PIECE_BY_ID.get(opt.value);
    if (!base || !base.floorless) return;
    const piece = edition(base);
    opt.text = `${piece.id} · ${piece.title}`;
  });
}

// State
let activePiece = PIECES[0];
let activePillar = 'all';
let collapseAllPieces = false;
let viewMode = '3d'; // '3d' | 'studio'
let wireframe = false;
let overhangMode = false;
let turntable = true;
let activeFilament = 'clay';
let webglAvailable = false;

// Three.js objects
let renderer, scene, camera, controls, currentMesh, currentGeo, basePlane, stlLoader;
const geoCache = new Map();

// DOM references
const canvasHost = document.getElementById('stl-canvas-host');
const studioFallback = document.getElementById('studio-fallback');
const studioFallbackImg = document.getElementById('studio-fallback-img');
const viewerStatus = document.getElementById('viewer-status');
const viewerStatusText = document.getElementById('viewer-status-text');

const inspCode = document.getElementById('insp-code');
const inspTitle = document.getElementById('insp-title');
const inspDesc = document.getElementById('insp-desc');
const inspDims = document.getElementById('insp-dims');
const inspOv = document.getElementById('insp-ov');
const inspBed = document.getElementById('insp-bed');
const inspKitName = document.getElementById('insp-kit-name');
const inspDownload = document.getElementById('insp-download');
const inspJumpKit = document.getElementById('insp-jump-kit');
const inspOpenRender = document.getElementById('insp-open-render');

const btnMode3d = document.getElementById('btn-mode-3d');
const btnModeStudio = document.getElementById('btn-mode-studio');
const btnWireframe = document.getElementById('btn-wireframe');
const btnOverhang = document.getElementById('btn-overhang');
const btnTurntable = document.getElementById('btn-turntable');

const pieceSelect = document.getElementById('piece-select');
const search = document.getElementById('piece-search');
const homeSearch = document.getElementById('home-search');
const resetFilters = document.getElementById('reset-filters');
const kitsStack = document.getElementById('kits-stack');
const kitJumpStrip = document.getElementById('kit-jump-strip');
const toggleAllBtn = document.getElementById('toggle-all-pieces');
let visiblePieces = PIECES;

function showStatus(msg) {
  viewerStatusText.textContent = msg;
  viewerStatus.classList.add('is-visible');
}

function hideStatus() {
  viewerStatus.classList.remove('is-visible');
}

async function initThree() {
  try {
    const [threeMod, stlMod, orbitMod, utilsMod] = await Promise.all([
      import('three'),
      import('three/addons/loaders/STLLoader.js'),
      import('three/addons/controls/OrbitControls.js'),
      import('three/addons/utils/BufferGeometryUtils.js'),
    ]);
    THREE = threeMod;
    STLLoader = stlMod.STLLoader;
    OrbitControls = orbitMod.OrbitControls;
    toCreasedNormals = utilsMod.toCreasedNormals;
    stlLoader = new STLLoader();

    renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
    renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
    renderer.setSize(canvasHost.clientWidth || 720, canvasHost.clientHeight || 460);
    renderer.toneMapping = THREE.ACESFilmicToneMapping;
    renderer.toneMappingExposure = 1.08;
    renderer.shadowMap.enabled = true;
    renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    canvasHost.appendChild(renderer.domElement);
    webglAvailable = true;
  } catch (err) {
    webglAvailable = false;
    btnMode3d.disabled = true;
    setViewMode('studio');
    return;
  }

  scene = new THREE.Scene();

  camera = new THREE.PerspectiveCamera(
    36,
    (canvasHost.clientWidth || 720) / (canvasHost.clientHeight || 460),
    1,
    2000
  );

  controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.07;
  controls.minDistance = 40;
  controls.maxDistance = 480;
  controls.maxPolarAngle = Math.PI * 0.495;

  // 3-point foundry lighting (warm key, cool fill, crisp rim)
  scene.add(new THREE.HemisphereLight(0xf3ebd9, 0x2a2520, 0.72));

  const keyLight = new THREE.DirectionalLight(0xfff1dc, 1.55);
  keyLight.position.set(140, 210, 160);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(1024, 1024);
  keyLight.shadow.camera.near = 20;
  keyLight.shadow.camera.far = 520;
  const s = 110;
  keyLight.shadow.camera.left = -s;
  keyLight.shadow.camera.right = s;
  keyLight.shadow.camera.top = s;
  keyLight.shadow.camera.bottom = -s;
  keyLight.shadow.bias = -0.0005;
  scene.add(keyLight);

  const fillLight = new THREE.DirectionalLight(0x9ab3c8, 0.55);
  fillLight.position.set(-160, 90, -120);
  scene.add(fillLight);

  const rimLight = new THREE.DirectionalLight(0xd9a861, 0.45);
  rimLight.position.set(40, 120, -180);
  scene.add(rimLight);

  // Build-plate pedestal disc (subtle grounded stage)
  const plateGeo = new THREE.CylinderGeometry(115, 118, 2, 64);
  const plateMat = new THREE.MeshStandardMaterial({
    color: 0x191816,
    roughness: 0.92,
    metalness: 0.08,
  });
  basePlane = new THREE.Mesh(plateGeo, plateMat);
  basePlane.position.y = -1.05;
  basePlane.receiveShadow = true;
  scene.add(basePlane);

  const resizeObserver = new ResizeObserver(() => {
    if (!renderer || !canvasHost) return;
    const w = canvasHost.clientWidth;
    const h = canvasHost.clientHeight;
    if (w > 0 && h > 0) {
      camera.aspect = w / h;
      camera.updateProjectionMatrix();
      renderer.setSize(w, h);
    }
  });
  resizeObserver.observe(canvasHost);

  let inView = true;
  const visibility = new IntersectionObserver(([entry]) => {
    inView = entry.isIntersecting;
  });
  visibility.observe(canvasHost);
  let lastFrame = performance.now();
  const animate = (now) => {
    requestAnimationFrame(animate);
    const seconds = Math.min((now - lastFrame) / 1000, 0.1);
    lastFrame = now;
    if (!inView || viewMode !== '3d') return;
    if (turntable && currentMesh) {
      currentMesh.rotation.y += 0.27 * seconds;
    }
    controls.update();
    renderer.render(scene, camera);
  };
  requestAnimationFrame(animate);
}

function buildOverhangColors(geometry, baseHex) {
  const pos = geometry.attributes.position;
  const count = pos.count;
  const colors = new Float32Array(count * 3);

  const baseColor = new THREE.Color(baseHex);
  const warnColor = new THREE.Color(0xd94834);
  const v0 = new THREE.Vector3();
  const v1 = new THREE.Vector3();
  const v2 = new THREE.Vector3();
  const e1 = new THREE.Vector3();
  const e2 = new THREE.Vector3();
  const fn = new THREE.Vector3();

  for (let i = 0; i < count; i += 3) {
    v0.fromBufferAttribute(pos, i);
    v1.fromBufferAttribute(pos, i + 1);
    v2.fromBufferAttribute(pos, i + 2);
    const cy = (v0.y + v1.y + v2.y) / 3;
    e1.subVectors(v1, v0);
    e2.subVectors(v2, v0);
    fn.crossVectors(e1, e2).normalize();
    const isOverhang = cy > 1.2 && fn.y < -0.788;
    const c = isOverhang ? warnColor : baseColor;
    for (let k = 0; k < 3; k++) {
      colors[(i + k) * 3] = c.r;
      colors[(i + k) * 3 + 1] = c.g;
      colors[(i + k) * 3 + 2] = c.b;
    }
  }
  return new THREE.BufferAttribute(colors, 3);
}

function makeMaterial(geometry) {
  const preset = FILAMENTS[activeFilament];
  if (overhangMode) {
    geometry.setAttribute('color', buildOverhangColors(geometry, preset.color));
    return new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.75,
      metalness: 0.08,
      wireframe,
      flatShading: true,
    });
  }
  return new THREE.MeshStandardMaterial({
    color: preset.color,
    roughness: preset.roughness,
    metalness: preset.metalness,
    wireframe,
    flatShading: false,
  });
}

function setCameraPreset(preset) {
  if (!camera || !controls || !currentGeo) return;
  const box = currentGeo.boundingBox;
  const size = new THREE.Vector3();
  box.getSize(size);
  const maxDim = Math.max(size.x, size.y, size.z, 60);
  const dist = maxDim * (size.y > maxDim * 0.75 ? 2.08 : 1.72) / Math.min(1, camera.aspect);
  const targetY = size.y * 0.5;

  controls.target.set(0, targetY, 0);
  if (currentMesh) currentMesh.rotation.y = 0;

  if (preset === 'front') {
    camera.position.set(-dist * 0.58, dist * 0.52, dist * 0.88);
  } else if (preset === 'rear') {
    camera.position.set(dist * 0.62, dist * 0.54, -dist * 0.86);
  } else if (preset === 'top') {
    camera.position.set(0, dist * 1.35, 16);
  }
  const halfFov = THREE.MathUtils.degToRad(camera.fov / 2);
  const limit = Math.atan(Math.tan(halfFov) * Math.min(1, camera.aspect));
  const fit = 0.52 * size.length() / Math.sin(limit);
  const offset = camera.position.clone().sub(controls.target);
  if (offset.length() < fit) camera.position.copy(controls.target).add(offset.setLength(fit));
  controls.update();
}

function displayGeometry(geometry) {
  if (currentMesh) {
    scene.remove(currentMesh);
    currentMesh.material.dispose();
  }
  currentGeo = geometry;
  const mat = makeMaterial(geometry);
  currentMesh = new THREE.Mesh(geometry, mat);
  currentMesh.castShadow = true;
  currentMesh.receiveShadow = true;
  scene.add(currentMesh);
  setCameraPreset('front');
  hideStatus();
}

function loadPieceSTL(base) {
  const piece = edition(base);
  const isCurrent = () => edition(activePiece).file === piece.file && viewMode === '3d';
  studioFallbackImg.src = piece.preview;
  studioFallbackImg.alt = `${piece.title} dual-angle studio preview`;

  if (!webglAvailable || viewMode === 'studio') {
    hideStatus();
    return;
  }

  const url = stlPath(piece);
  if (geoCache.has(url)) {
    displayGeometry(geoCache.get(url));
    return;
  }

  showStatus(`Loading ${piece.file}…`);
  stlLoader.load(
    url,
    (rawGeo) => {
      rawGeo.rotateX(-Math.PI / 2);
      rawGeo.computeBoundingBox();
      const box = rawGeo.boundingBox;
      const cx = (box.min.x + box.max.x) * 0.5;
      const cz = (box.min.z + box.max.z) * 0.5;
      const minY = box.min.y;
      rawGeo.translate(-cx, -minY, -cz);
      const smoothGeo = toCreasedNormals ? toCreasedNormals(rawGeo, Math.PI / 5) : rawGeo;
      if (smoothGeo !== rawGeo) rawGeo.dispose();
      smoothGeo.computeBoundingBox();
      geoCache.set(url, smoothGeo);
      if (isCurrent()) {
        displayGeometry(smoothGeo);
      }
    },
    undefined,
    () => {
      if (!isCurrent()) return;
      showStatus('Live 3D unavailable — showing studio render');
      setTimeout(() => { if (isCurrent()) setViewMode('studio'); }, 600);
    }
  );
}

function normalize(text) {
  return (text || '').toLowerCase().replace(/[-_]/g, ' ').trim();
}

function pieceMatchesWords(piece, kitText, words) {
  if (!words.length) return true;
  const pText = normalize([piece.title, piece.styleLabel, piece.desc, piece.aliases || '', kitText].join(' '));
  return words.every(word => {
    if (/^#?\d+$/.test(word)) return Number(piece.id) === Number(word.replace('#', ''));
    return pText.includes(word) || (word.length > 3 && word.endsWith('s') && pText.includes(word.slice(0, -1)));
  });
}

function updateInspectorUI(base) {
  const piece = edition(base);
  const bundle = getParentBundle(base);
  document.getElementById('inspector-floors').hidden = !base.floorless;
  pieceSelect.value = piece.id;
  inspCode.textContent = `${piece.id} · ${bundle.name.toUpperCase()}${hasThinWalls(piece) ? ' · THIN WALLS' : ''}`;
  inspTitle.textContent = piece.title;
  inspDesc.textContent = piece.desc;
  inspDims.textContent = piece.dims;
  inspOv.textContent = piece.overhang;
  inspBed.textContent = piece.bed;
  if (inspKitName) inspKitName.textContent = bundle.name;
  inspDownload.href = bundle.href;
  inspDownload.download = bundle.download;
  inspDownload.textContent = bundle.btnLabel;
  if (inspJumpKit) inspJumpKit.href = bundle.jumpHref;
  inspOpenRender.href = piece.preview;

  document.querySelectorAll('.piece-list-btn').forEach((btn) => {
    btn.classList.toggle('is-active', btn.dataset.id === piece.id);
    btn.setAttribute('aria-selected', btn.dataset.id === piece.id ? 'true' : 'false');
  });
}

function selectPiece(piece, scrollToWorkbench = false) {
  activePiece = piece;
  updateInspectorUI(piece);
  loadPieceSTL(piece);
  if (scrollToWorkbench) {
    location.hash = 'workbench';
    document.getElementById('workbench').scrollIntoView();
  }
}

function setViewMode(mode) {
  viewMode = webglAvailable ? mode : 'studio';
  btnMode3d.classList.toggle('is-active', viewMode === '3d');
  btnModeStudio.classList.toggle('is-active', viewMode === 'studio');
  studioFallback.classList.toggle('is-visible', viewMode === 'studio');
  if (viewMode === '3d') {
    loadPieceSTL(activePiece);
  } else {
    hideStatus();
  }
}

function refreshMaterial() {
  if (!currentMesh || !currentGeo) return;
  currentMesh.material.dispose();
  currentMesh.material = makeMaterial(currentGeo);
}

function renderSidebarList() {
  const ul = document.getElementById('piece-list');
  ul.innerHTML = '';
  pieceSelect.innerHTML = '';

  const groups = [
    ...STREET_BUILDINGS.map(b => ({ label: `Street · ${b.name}`, ids: b.pieceIds })),
    ...KITS.map(k => ({ label: k.shortName, ids: k.pieceIds })),
  ];

  groups.forEach(group => {
    const og = document.createElement('optgroup');
    og.label = `${group.label} (${group.ids.length})`;
    pieceSelect.appendChild(og);

    const heading = document.createElement('li');
    heading.className = 'piece-group-heading';
    heading.setAttribute('role', 'presentation');
    heading.textContent = `${group.label} · ${group.ids.length}`;
    ul.appendChild(heading);

    group.ids.forEach(id => {
      const p = PIECE_BY_ID.get(id);
      if (!p) return;
      og.appendChild(new Option(`${p.id} · ${p.title}`, p.id));
      const li = document.createElement('li');
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'piece-list-btn';
      btn.dataset.id = p.id;
      btn.setAttribute('role', 'option');
      btn.innerHTML = `
        <span><span class="piece-num">${p.id}</span><span class="piece-name">${p.title}</span></span>
        <span class="piece-dim-mini">${p.overhang}</span>
      `;
      btn.addEventListener('click', () => selectPiece(p, false));
      li.appendChild(btn);
      ul.appendChild(li);
    });
  });
}

function renderKits() {
  const words = normalize(search.value).split(/\s+/).filter(Boolean);
  kitsStack.innerHTML = '';

  // Keep the leading Street & Basilica pill, rebuild dynamic kit jump pills
  kitJumpStrip.querySelectorAll('[data-kit-pill]').forEach(el => el.remove());

  const matchedKits = [];
  const allShownPieces = [];

  KITS.forEach(kit => {
    if (activePillar !== 'all' && kit.pillar !== activePillar) return;
    const kitText = normalize([kit.title, kit.shortName, kit.desc, kit.pillarLabel, kit.aliases].join(' '));
    const kitPieces = kit.pieceIds.map(id => PIECE_BY_ID.get(id)).filter(Boolean);

    const kitHeaderMatches = words.length > 0 && words.every(w => kitText.includes(w));
    const matchingPieces = !words.length || kitHeaderMatches
      ? kitPieces
      : kitPieces.filter(p => pieceMatchesWords(p, kitText, words));

    if (!matchingPieces.length) return;
    matchedKits.push({ kit, pieces: matchingPieces, totalPieces: kitPieces.length });
    allShownPieces.push(...matchingPieces);
  });

  visiblePieces = allShownPieces.length ? allShownPieces : PIECES;
  resetFilters.hidden = !words.length && activePillar === 'all';

  document.querySelectorAll('.pillar-tab').forEach(tab => {
    const active = tab.dataset.pillar === activePillar;
    tab.classList.toggle('is-active', active);
    tab.setAttribute('aria-selected', String(active));
  });

  const totalPieceCount = allShownPieces.length;
  document.getElementById('result-count').textContent = matchedKits.length
    ? `Showing ${matchedKits.length} ${matchedKits.length === 1 ? 'kit' : 'kits'} (${totalPieceCount} ${totalPieceCount === 1 ? 'piece' : 'pieces'}) · Plus 5 magnetized buildings above`
    : 'No kits match your filter — try clearing the search or check Frontline Street above.';

  if (!matchedKits.length) {
    const empty = document.createElement('div');
    empty.className = 'kit-empty';
    empty.innerHTML = `
      <p>No matching kits found for <strong>&ldquo;${search.value.replace(/</g, '&lt;')}&rdquo;</strong>.</p>
      <p style="margin-top:0.5rem;font-size:0.86rem;color:var(--ink-ash)">Looking for the Syncretic Basilica, Townhouse, Apothecary, Tavern, or Bell-Tower? Check the <a href="#frontline-street" style="color:var(--brass-bright);text-decoration:underline">Frontline Street &amp; Basilica</a> section directly above.</p>
    `;
    kitsStack.appendChild(empty);
    return;
  }

  matchedKits.forEach(({ kit, pieces, totalPieces }) => {
    // Jump pill in sticky bar
    const pill = document.createElement('a');
    pill.className = 'kit-jump-pill';
    pill.href = `#kit-${kit.key}`;
    pill.dataset.kitPill = kit.key;
    pill.textContent = `${kit.shortName} (${pieces.length})`;
    kitJumpStrip.appendChild(pill);

    // Bounded Kit Panel
    const panel = document.createElement('article');
    panel.className = 'kit-panel' + (collapseAllPieces ? ' is-collapsed' : '');
    panel.id = `kit-${kit.key}`;

    const bannerSrc = kit.floorPreview ? resolveFloorPreview(kit.banner) : kit.banner;
    const downloadsHtml = kit.downloads.map(dl => {
      if (dl.setZip) {
        const res = resolveSetZip(dl.setZip);
        return `<a class="btn ${dl.primary ? 'btn-primary' : 'btn-secondary'} btn-sm" data-set-zip="${dl.setZip}" href="${res.href}" download="${res.download}">${dl.label}</a>`;
      }
      return `<a class="btn ${dl.primary ? 'btn-primary' : 'btn-secondary'} btn-sm" href="${dl.href}?v=127" download>${dl.label}</a>`;
    }).join('');

    const extrasHtml = (kit.extras || []).map(ex => {
      const href = ex.floorPreview ? resolveFloorPreview(ex.href) : ex.href;
      const attrs = ex.download ? 'download' : 'target="_blank" rel="noopener"';
      const fpAttr = ex.floorPreview ? 'data-floor-preview' : '';
      return `<a ${fpAttr} href="${href}" ${attrs}>${ex.label}</a>`;
    }).join('');

    const specsHtml = (kit.specs || []).map(s => `<span class="kit-meta-pill">${s}</span>`).join('');

    const filterNote = pieces.length < totalPieces
      ? `Showing <strong>${pieces.length}</strong> matching of <strong>${totalPieces}</strong> STLs included in this ZIP`
      : `Included in this ZIP — <strong>${totalPieces}</strong> support-free STLs`;

    panel.innerHTML = `
      <div class="kit-header">
        <a class="kit-banner" href="${bannerSrc}" ${kit.floorPreview ? 'data-floor-preview' : ''} target="_blank" rel="noopener" title="Open full-resolution ${kit.title} preview">
          <img src="${bannerSrc}" ${kit.floorPreview ? 'data-floor-preview' : ''} alt="${kit.title} kit overview" loading="lazy" />
          <span class="kit-banner-badge">${totalPieces} STLs in 1 ZIP</span>
        </a>
        <div class="kit-info">
          <div>
            <div class="kit-eyebrow">
              <span>${kit.pillarLabel}</span>
              <span>·</span>
              <span>${kit.range}</span>
            </div>
            <h3 class="kit-title">${kit.title}</h3>
            <p class="kit-desc">${kit.desc}</p>
          </div>
          <div class="kit-meta-pills">${specsHtml}</div>
          <div class="kit-actions">
            ${downloadsHtml}
            <div class="kit-extra-links">${extrasHtml}</div>
          </div>
        </div>
      </div>
      <div class="kit-contents">
        <div class="kit-contents-bar">
          <span class="kit-contents-title">${filterNote}</span>
          <button type="button" class="chip-btn btn-toggle-kit-pieces" aria-expanded="${String(!collapseAllPieces)}">
            ${collapseAllPieces ? `Show ${pieces.length} pieces` : 'Hide pieces'}
          </button>
        </div>
        <div class="kit-piece-grid"></div>
      </div>
    `;

    const toggleBtn = panel.querySelector('.btn-toggle-kit-pieces');
    toggleBtn.addEventListener('click', () => {
      const collapsed = panel.classList.toggle('is-collapsed');
      toggleBtn.setAttribute('aria-expanded', String(!collapsed));
      toggleBtn.textContent = collapsed ? `Show ${pieces.length} pieces` : 'Hide pieces';
    });

    const pieceGrid = panel.querySelector('.kit-piece-grid');
    pieces.forEach(base => {
      const p = edition(base);
      const card = document.createElement('div');
      card.className = 'kit-piece-card';
      card.innerHTML = `
        <div class="kit-piece-thumb" title="Inspect ${p.title} in 3D">
          <img src="${p.preview}" alt="${p.title} studio preview" loading="lazy" />
          <span class="kit-piece-num">#${p.id}</span>
        </div>
        <div class="kit-piece-body">
          <h4 class="kit-piece-title">${p.title}</h4>
          <p class="kit-piece-desc">${p.desc}</p>
          <div class="kit-piece-foot">
            <span>${p.dims} · &gt;52° ${p.overhang}</span>
            <button type="button" class="chip-btn btn-inspect-3d">Inspect 3D</button>
          </div>
        </div>
      `;
      const open3d = () => {
        setViewMode('3d');
        selectPiece(base, true);
      };
      card.querySelector('.btn-inspect-3d').addEventListener('click', open3d);
      card.querySelector('.kit-piece-thumb').addEventListener('click', open3d);
      pieceGrid.appendChild(card);
    });

    kitsStack.appendChild(panel);
  });
}

function setPillar(pillar, scrollToKits = false) {
  activePillar = pillar;
  saveFilters();
  renderKits();
  if (scrollToKits) {
    const kitsEl = document.getElementById('kits');
    kitsEl.scrollIntoView({ behavior: 'smooth' });
  }
}

function saveFilters() {
  const url = new URL(location.href);
  if (activePillar === 'all') url.searchParams.delete('pillar');
  else url.searchParams.set('pillar', activePillar);
  const q = search.value.trim();
  if (!q) url.searchParams.delete('q');
  else url.searchParams.set('q', q);
  url.searchParams.delete('category');
  url.searchParams.delete('set');
  history.replaceState(null, '', url);
  homeSearch.value = search.value;
}

// Keep legacy ?category=deep / ?set=foam / ?q=... links working cleanly
function readFilters() {
  const params = new URLSearchParams(location.search);
  const q = params.get('q') || '';
  search.value = q;
  homeSearch.value = q;

  const pillarParam = params.get('pillar');
  const legacy = params.get('set') || params.get('category');

  if (pillarParam && ['all', 'trenchworks', 'buildings', 'battlefield', 'warband'].includes(pillarParam)) {
    activePillar = pillarParam;
  } else if (legacy) {
    if (legacy === 'townhouse') {
      activePillar = 'all';
      requestAnimationFrame(() => document.getElementById('frontline-street')?.scrollIntoView());
    } else if (['deep', 'foam', 'trench', 'crooked'].includes(legacy)) {
      activePillar = 'trenchworks';
    } else if (['rail', 'platform', 'abbey', 'farm', 'buildings'].includes(legacy)) {
      activePillar = 'buildings';
    } else if (['centerpiece', 'faction', 'forest', 'scatter', 'obstacles', 'artillery', 'objectives'].includes(legacy)) {
      activePillar = 'battlefield';
    } else if (['knell', 'warband'].includes(legacy)) {
      activePillar = 'warband';
    } else {
      activePillar = 'all';
    }
  } else {
    activePillar = 'all';
  }

  renderKits();

  if (legacy && KITS.some(k => k.key === legacy)) {
    requestAnimationFrame(() => document.getElementById(`kit-${legacy}`)?.scrollIntoView());
  }
}

function bindEvents() {
  document.querySelectorAll('[data-inspect-id]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const piece = PIECE_BY_ID.get(btn.dataset.inspectId);
      if (!piece) return;
      setViewMode('3d');
      selectPiece(piece, true);
    });
  });

  document.querySelectorAll('.pillar-tab').forEach(tab => {
    tab.addEventListener('click', () => setPillar(tab.dataset.pillar, false));
  });

  document.querySelectorAll('[data-pillar-link]').forEach(link => {
    link.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      search.value = '';
      homeSearch.value = '';
      setPillar(link.dataset.pillarLink, true);
    });
  });

  document.querySelectorAll('[data-jump-kit]').forEach(link => {
    link.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const key = link.dataset.jumpKit;
      activePillar = 'all';
      search.value = '';
      homeSearch.value = '';
      saveFilters();
      renderKits();
      const target = document.getElementById(`kit-${key}`);
      if (target) target.scrollIntoView({ behavior: 'smooth' });
    });
  });

  toggleAllBtn.addEventListener('click', () => {
    collapseAllPieces = !collapseAllPieces;
    toggleAllBtn.textContent = collapseAllPieces ? 'Expand piece grids' : 'Collapse piece grids';
    renderKits();
  });

  document.querySelectorAll('[data-floor]').forEach(button => {
    button.addEventListener('click', () => {
      const next = button.dataset.floor === 'on';
      if (next === withFloor) return;
      withFloor = next;
      try { localStorage.setItem('buildingFloors', button.dataset.floor); } catch { /* session only */ }
      updateFloorControls();
      renderKits();
      updateInspectorUI(activePiece);
      if (activePiece.floorless) loadPieceSTL(activePiece);
    });
  });

  btnMode3d.addEventListener('click', () => setViewMode('3d'));
  btnModeStudio.addEventListener('click', () => setViewMode('studio'));

  btnWireframe.addEventListener('click', () => {
    wireframe = !wireframe;
    btnWireframe.classList.toggle('is-active', wireframe);
    refreshMaterial();
  });

  btnOverhang.addEventListener('click', () => {
    overhangMode = !overhangMode;
    btnOverhang.classList.toggle('is-active', overhangMode);
    if (viewMode !== '3d') setViewMode('3d');
    refreshMaterial();
  });

  btnTurntable.addEventListener('click', () => {
    turntable = !turntable;
    btnTurntable.classList.toggle('is-active', turntable);
    btnTurntable.setAttribute('aria-pressed', String(turntable));
  });

  document.getElementById('btn-cam-front').addEventListener('click', () => setCameraPreset('front'));
  document.getElementById('btn-cam-rear').addEventListener('click', () => setCameraPreset('rear'));
  document.getElementById('btn-cam-top').addEventListener('click', () => setCameraPreset('top'));

  document.querySelectorAll('.swatch').forEach((sw) => {
    sw.addEventListener('click', () => {
      activeFilament = sw.dataset.mat;
      document.querySelectorAll('.swatch').forEach((s) => s.classList.toggle('is-active', s === sw));
      refreshMaterial();
    });
  });

  pieceSelect.onchange = () => {
    const p = PIECE_BY_ID.get(pieceSelect.value);
    if (p) selectPiece(p);
  };

  function stepPiece(delta) {
    const pool = visiblePieces.length > 1 && visiblePieces.includes(activePiece) ? visiblePieces : PIECES;
    selectPiece(pool[(pool.indexOf(activePiece) + delta + pool.length) % pool.length]);
  }
  document.getElementById('piece-prev').onclick = () => stepPiece(-1);
  document.getElementById('piece-next').onclick = () => stepPiece(1);

  search.oninput = () => {
    saveFilters();
    renderKits();
  };

  resetFilters.onclick = () => {
    activePillar = 'all';
    search.value = '';
    homeSearch.value = '';
    saveFilters();
    renderKits();
  };

  document.getElementById('terrain-search').onsubmit = event => {
    event.preventDefault();
    search.value = homeSearch.value.trim();
    activePillar = 'all';
    saveFilters();
    renderKits();
    const kitsEl = document.getElementById('kits');
    kitsEl.focus({ preventScroll: true });
    kitsEl.scrollIntoView({ behavior: 'smooth' });
  };

  window.addEventListener('popstate', readFilters);

  const tabs = [...document.querySelectorAll('.mobile-nav a')];
  const sections = tabs.map(tab => document.querySelector(tab.hash));
  function markSection() {
    if (!tabs[0] || !tabs[0].offsetWidth) return;
    const active = sections.findLastIndex(section => section && section.getBoundingClientRect().top <= 85);
    tabs.forEach((tab, index) => {
      if (index === Math.max(0, active)) tab.setAttribute('aria-current', 'location');
      else tab.removeAttribute('aria-current');
    });
  }
  window.addEventListener('scroll', markSection, { passive: true });
  window.addEventListener('resize', markSection);
  markSection();
}

// Boot
renderSidebarList();
updateFloorControls();
bindEvents();
readFilters();
updateInspectorUI(PIECES[0]);
studioFallbackImg.src = PIECES[0].preview;
initThree().then(() => {
  if (webglAvailable) {
    loadPieceSTL(activePiece);
  }
});

