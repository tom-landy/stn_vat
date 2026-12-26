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
    title: 'Sandbag Barricade',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'sandbag barricade cover rifle',
    dims: '92 × 39 × 30 mm',
    overhang: '1.44%',
    bed: '30.3 cm²',
    desc: 'Two courses of bags bowed towards the enemy, with a firing notch, iron stakes, and a rifle, helmet and shovel left behind.',
  },
  {
    id: '09',
    file: '09_scatter_shell_crater.stl',
    preview: 'previews/09_scatter_shell_crater.png',
    title: 'Shell Crater',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'shell crater dud blast pit',
    dims: '119 × 102 × 28 mm',
    overhang: '0.35%',
    bed: '102.0 cm²',
    desc: 'Torn-up crater with a flat, flooded floor that takes a 32 mm base and a lip high enough to lie behind. A dud shell and broken boards stick out of the side.',
  },
  {
    id: '10',
    file: '10_scatter_barbed_wire_entanglement.stl',
    preview: 'previews/10_scatter_barbed_wire_entanglement.png',
    title: 'Barbed-Wire Entanglement',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'barbed wire fence entanglement obstacle',
    dims: '109 × 46 × 28 mm',
    overhang: '0.48%',
    bed: '40.6 cm²',
    desc: 'Double-apron fence with barbed wire already on it. Every strand slopes at 45° or steeper, so it prints as real wire with nothing to add.',
  },
  {
    id: '11',
    file: '11_scatter_ammo_crates_supply.stl',
    preview: 'previews/11_scatter_ammo_crates_supply.png',
    title: 'Ammunition & Supply Crates',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'ammo crates supply dump tarpaulin',
    dims: '78 × 58 × 37 mm',
    overhang: '0.77%',
    bed: '37.3 cm²',
    desc: 'Crates on dunnage, one broken open and one under a tarpaulin.',
  },
  {
    id: '12',
    file: '12_scatter_grave_crosses_cairn.stl',
    preview: 'previews/12_scatter_grave_crosses_cairn.png',
    title: 'Soldiers’ Graves',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'grave crosses cairn burial',
    dims: '89 × 59 × 49 mm',
    overhang: '1.31%',
    bed: '42.5 cm²',
    desc: 'Timber crosses, a rifle for the man with no timber left, and one grave still open. The board reads KNOWN TO GOD.',
  },
  {
    id: '13',
    file: '13_scatter_artillery_shell_pile.stl',
    preview: 'previews/13_scatter_artillery_shell_pile.png',
    title: 'Heavy Shell Dump',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'artillery shell pile dump',
    dims: '84 × 57 × 37 mm',
    overhang: '1.49%',
    bed: '39.3 cm²',
    desc: 'Shells racked on their sides and standing on their bases, with fuses, a wicker carrier and an open crate.',
  },
  {
    id: '14',
    file: '14_scatter_ruined_shrine_pillar.stl',
    preview: 'previews/14_scatter_ruined_shrine_pillar.png',
    title: 'Wayside Shrine',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'ruined shrine pillar saint candles',
    dims: '75 × 67 × 62 mm',
    overhang: '0.31%',
    bed: '41.6 cm²',
    desc: 'One pier still up, with a saint in the niche and candles on the steps.',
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
    overhang: '1.08%',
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
    title: 'Dragon’s Teeth',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'dragons teeth anti tank concrete',
    dims: '120 × 54 × 40 mm',
    overhang: '0.69%',
    bed: '53.2 cm²',
    desc: 'Five cast teeth showing their shutter boards: three standing, one sheared to its bars, one blown over.',
  },
  {
    id: '35',
    file: '35_obstacle_czech_hedgehogs.stl',
    preview: 'previews/35_obstacle_czech_hedgehogs.png',
    title: 'Czech Hedgehogs',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'czech hedgehog steel girder anti tank',
    dims: '110 × 49 × 40 mm',
    overhang: '0.60%',
    bed: '44.8 cm²',
    desc: 'Two riveted steel hedgehogs, a spare joist and the wire that caught on them.',
  },
  {
    id: '36',
    file: '36_objective_field_radio_post.stl',
    preview: 'previews/36_objective_field_radio_post.png',
    title: 'Field Wireless Post',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'field radio telegraph wireless mast objective',
    dims: '81 × 65 × 84 mm',
    overhang: '0.66%',
    bed: '43.2 cm²',
    desc: 'Set, horn, batteries and cable drum beside a braced lattice mast, 84 mm tall. The sign asks for SILENCE.',
  },
  {
    id: '37',
    file: '37_objective_reliquary_chest_shrine.stl',
    preview: 'previews/37_objective_reliquary_chest_shrine.png',
    title: 'Reliquary Casket',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'reliquary chest shrine objective casket',
    dims: '65 × 57 × 44 mm',
    overhang: '0.66%',
    bed: '31.0 cm²',
    desc: 'Arcaded casket with a scaled roof on worn steps, surrounded by candles.',
  },
  {
    id: '38',
    file: '38_obstacle_mud_sump_duckboard.stl',
    preview: 'previews/38_obstacle_mud_sump_duckboard.png',
    title: 'Flooded Sump & Duckboards',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'mud sump duckboard flooded difficult',
    dims: '116 × 89 × 28 mm',
    overhang: '1.53%',
    bed: '86.6 cm²',
    desc: 'A drowned stretch of path: boards going under, a wheel, a helmet, and a sign that says DEEP. A 32 mm base stands on the boards.',
  },
  {
    id: '39',
    file: '39_scatter_trench_dugout_entrance.stl',
    preview: 'previews/39_scatter_trench_dugout_entrance.png',
    title: 'Dugout Entrance',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'trench dugout entrance bunker door',
    dims: '105 × 82 × 61 mm',
    overhang: '1.23%',
    bed: '70.5 cm²',
    desc: 'Log portal under a sandbagged bank, with a stovepipe and the name HOTEL PURGATORY over the door. The doorway takes a 32 mm base.',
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
    overhang: '0.63%',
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
    overhang: '0.74%',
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
    floorless: { dims: '152.8 × 97.7 × 128 mm', bed: '26.9 cm²' },
    file: '69_rail_station.stl',
    preview: 'previews/69_rail_station.png',
    title: 'Station Clock Hall',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    dims: '168 × 104 × 131 mm',
    overhang: '1.99%',
    bed: '174.7 cm²',
    desc: 'A brick clock hall with quoined corners, an iron platform canopy and a ticket hatch. The clock stopped at ten past ten. A 32 mm base can pass through the arch beneath it and out through the shattered rear wall.',
  },
  {
    id: '70',
    floorless: { dims: '134.8 × 142.3 × 105.5 mm', bed: '50.5 cm²' },
    file: '70_rail_freight_shed.stl',
    preview: 'previews/70_rail_freight_shed.png',
    title: 'Freight Shed',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    dims: '148 × 160 × 109 mm',
    overhang: '1.10%',
    bed: '236.8 cm²',
    desc: 'The sliding doors stand open on a lane wide enough for a 40 mm base. Half the slate roof still hangs from its trusses over stacked crates and casks.',
  },
  {
    id: '71',
    floorless: { dims: '100.8 × 92.6 × 109.5 mm', bed: '16.2 cm²' },
    file: '71_rail_water_tower.stl',
    preview: 'previews/71_rail_water_tower.png',
    title: 'Railway Water Tower',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    dims: '110 × 110 × 113 mm',
    overhang: '2.65%',
    bed: '121.0 cm²',
    desc: 'Two brick arches for 32 mm bases cross beneath a riveted iron tank. A service ladder leads to a lookout with room for a 40 mm base.',
  },
  {
    id: '72',
    file: '72_rail_bombed_carriage.stl',
    preview: 'previews/72_rail_bombed_carriage.png',
    title: 'Bombed-Out Passenger Carriage',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    aliases: 'The Last Train',
    dims: '227 × 54 × 81 mm',
    overhang: '2.14%',
    bed: '80.8 cm²',
    desc: 'A panelled third-class coach with its roof blown off and both sides opened up. A 40 mm base fits on the exposed deck between the surviving compartments.',
  },
  {
    id: '73',
    floorless: { dims: '228.4 × 165.5 × 154.2 mm', bed: '72.8 cm²' },
    file: '73_rail_grand_concourse.stl',
    preview: 'previews/73_rail_grand_concourse.png',
    title: 'Grand Concourse',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    aliases: 'The Last Train',
    dims: '240.1 × 180.1 × 157.5 mm',
    overhang: '1.60%',
    bed: '432.0 cm²',
    desc: 'Two routes for 40 mm bases cross inside the ruined station hall. Round-headed windows with iron glazing bars, a clock gable and a booking office below. Climb the ladder to the signal gallery and its lever frame.',
  },
  {
    id: '74',
    file: '74_rail_steam_shunter.stl',
    preview: 'previews/74_rail_steam_shunter.png',
    title: 'Steam Shunter',
    styleLabel: 'Blackbell Junction',
    category: 'rail',
    aliases: 'The Last Train',
    dims: '163 × 57 × 112 mm',
    overhang: '2.13%',
    bed: '52.6 cm²',
    desc: 'A short tank engine with riveted plates, coupled spoked wheels, a dome, whistle and shattered cab. Park the engine across a siding for cover or line it up with the wrecked coach.',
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
    dims: '163 × 134 × 76 mm',
    overhang: '0.92%',
    bed: '191.7 cm²',
    desc: 'Ground storey, sculpted stone by stone: worn ashlar and quoins, a 39 mm front door with one leaf still hanging, Saint Barbara in her niche, a ragged shell hole with rubble both sides, leaded and shuttered windows, sandbags and a wide rear door. Inside are flagstones, a pointed hearth, dresser, stores, and a timber stair that climbs to the deck above with 45 mm of headroom on every tread. Four 6×2 mm magnet pockets on top.',
  },
  {
    id: '92',
    file: '92_townhouse_second_floor.stl',
    preview: 'previews/92_townhouse_second_floor.png',
    title: 'Fortified Townhouse — Second Floor (3.1" Deck)',
    styleLabel: 'Fortified Townhouse',
    category: 'townhouse',
    aliases: 'building ruin townhouse strongpoint modular stackable lift off magnet 6x2 half timber ladder stairwell crates upper floor',
    dims: '156 × 132 × 72 mm',
    overhang: '0.90%',
    bed: '171.7 cm²',
    desc: 'Second storey, deck at 78.4 mm (3.09") for Trench Crusade Elevation and Diving Charge: oak frame and cracked plaster broken back to the laths, one corner blown out behind sandbags. The stairwell rail is open at the head of the stairs so models can step off. Furnished with a hearth, bed, bookcase, longcase clock and dresser, plus a ladder that lines up with the attic hatch. 6×2 mm magnet pockets top and bottom.',
  },
  {
    id: '93',
    file: '93_townhouse_attic_roof.stl',
    preview: 'previews/93_townhouse_attic_roof.png',
    title: 'Fortified Townhouse — Ruined Attic & Slate Roof (6" Deck)',
    styleLabel: 'Fortified Townhouse',
    category: 'townhouse',
    aliases: 'building ruin townhouse strongpoint modular stackable lift off magnet 6x2 slate roof shingles chimney cross sniper nest attic',
    dims: '155 × 131 × 112 mm',
    overhang: '0.42%',
    bed: '154.1 cm²',
    desc: 'Ruined attic, deck at 150.4 mm (5.92"): slipped and missing slates on a 52° roof, bare rafters, snapped joists over the drop, a sandbagged firing line, a brick stack clear of the hatch and a Patriarchal cross on the gable. Five 6×2 mm magnet pockets underneath.',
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
    overhang: '0.98%',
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
    overhang: '1.22%',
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
    overhang: '1.19%',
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
    dims: '129 × 161 × 76 mm',
    overhang: '0.88%',
    bed: '178.9 cm²',
    desc: 'Shopfront with a guild sign, a wall of labelled drawers, a counter with a mortar and jars, a bed for the wounded, a brick hearth and a stair to the ward. A shell has come through the alley wall. Front door takes barricade 132. Four magnet pockets.',
  },
  {
    id: '113',
    file: '113_apothecary_second_floor.stl',
    preview: 'previews/113_apothecary_second_floor.png',
    title: 'Ruined Apothecary — Second Floor (3.1" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'apothecary upper half timber corbel jetty balcony stairwell ladder magnets 6x2',
    dims: '124 × 156 × 72 mm',
    overhang: '0.96%',
    bed: '159.4 cm²',
    desc: 'The ward, on a plank deck at 78.4 mm (3.09"). Beds, dresser, drawers and a hearth inside an oak frame with plaster broken back to the laths. The alley wall is shot down to a sandbagged sill. Ladder to the attic. Eight magnet pockets.',
  },
  {
    id: '114',
    file: '114_apothecary_attic_roof.stl',
    preview: 'previews/114_apothecary_attic_roof.png',
    title: 'Ruined Apothecary — Stepped-Gable Attic (6" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'apothecary crow step dutch flemish gable slate roof chimney cross sniper hatch magnets 6x2',
    dims: '124 × 154 × 102 mm',
    overhang: '0.52%',
    bed: '152.8 cm²',
    desc: 'Attic at 150.4 mm (5.92") behind a crow-stepped street gable with a saint and a cross. Torn slate roof, bare rafters, a floor blown through to the ward, and a brick stack that lines up with the hearths below. Four magnet pockets.',
  },
  {
    id: '115',
    file: '115_tavern_ground_floor.stl',
    preview: 'previews/115_tavern_ground_floor.png',
    title: 'The Black Chalice Tavern — Ground Floor',
    styleLabel: 'Frontline Street · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'tavern inn pub black chalice taproom barrels bar hearth fireplace stairs magnets 6x2',
    dims: '183 × 127 × 76 mm',
    overhang: '0.87%',
    bed: '204.0 cm²',
    desc: 'Taproom with a bar, four casks on stillage, tables and stools, a great brick hearth and a stair. Carved chalice sign outside. Front door takes barricade 132. Six magnet pockets.',
  },
  {
    id: '116',
    file: '116_tavern_second_floor.stl',
    preview: 'previews/116_tavern_second_floor.png',
    title: 'The Black Chalice Tavern — Billeting Hall (3.1" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'tavern inn billeting hall second floor half timber mg nest sandbags ladder magnets 6x2',
    dims: '180 × 124 × 72 mm',
    overhang: '0.92%',
    bed: '187.0 cm²',
    desc: 'Billets on a plank deck at 78.4 mm (3.09"). Beds, a card table, dresser, bookcase and long-case clock. The front corner is shot away behind sandbags for a heavy weapon. Ladder to the loft. Eleven magnet pockets.',
  },
  {
    id: '117',
    file: '117_tavern_attic_roof.stl',
    preview: 'previews/117_tavern_attic_roof.png',
    title: 'The Black Chalice Tavern — Dormer Roof Loft (6" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'tavern dormer window slate roof chimney sniper loft crater hatch magnets 6x2',
    dims: '179 × 123 × 106 mm',
    overhang: '0.58%',
    bed: '171.7 cm²',
    desc: 'Loft at 150.4 mm (5.92") under a torn slate roof. The street dormer is hollow, so a model can stand at its window. Bedrolls, stores, bare rafters and a tall brick stack. Five magnet pockets.',
  },
  {
    id: '118',
    file: '118_belltower_ground_arch.stl',
    preview: 'previews/118_belltower_ground_arch.png',
    title: 'Bell-Tower Gatehouse — Ground Archway',
    styleLabel: 'Frontline Street · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'bell tower gatehouse archway pass through street gate buttress stairs magnets 6x2',
    dims: '125 × 133 × 76 mm',
    overhang: '0.70%',
    bed: '140.2 cm²',
    desc: 'A cobbled lane with wheel ruts runs straight through the tower between two 39 mm arches. Beside it are the stair, a rifle rack, a fallen portcullis and a side door. Both arches take barricade 132. Four magnet pockets.',
  },
  {
    id: '119',
    file: '119_belltower_second_guardroom.stl',
    preview: 'previews/119_belltower_second_guardroom.png',
    title: 'Bell-Tower Gatehouse — Watch Guardroom (3.1" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'bell tower guardroom watch gallery corbel ledge half timber breached rear ladder magnets 6x2',
    dims: '124 × 124 × 72 mm',
    overhang: '1.11%',
    bed: '123.4 cm²',
    desc: 'Guardroom at 78.4 mm (3.09") with a town clock on its street face, stopped at five to twelve. Stove, bunk, table and stools inside, stone ledges outside, and the rear wall shot down to a sandbagged sill. Eight magnet pockets.',
  },
  {
    id: '120',
    file: '120_belltower_belfry_spire.stl',
    preview: 'previews/120_belltower_belfry_spire.png',
    title: 'Bell-Tower Gatehouse — Belfry & Slate Spire (6" Deck)',
    styleLabel: 'Frontline Street · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'bell tower belfry spire hipped slate roof cracked war bell patriarchal cross sniper magnets 6x2',
    dims: '127 × 127 × 151 mm',
    overhang: '1.05%',
    bed: '128.9 cm²',
    desc: 'Belfry at 150.4 mm (5.92") with open arches on two sides and saints on the others. The cracked bell sits on oak beams below a hipped slate spire with a shell hole through it. 299 mm tall when stacked. Four magnet pockets.',
  },
  {
    id: '121',
    file: '121_basilica_ground_nave.stl',
    preview: 'previews/121_basilica_ground_nave.png',
    title: 'Basilica of the Iron Word — Ground Nave & Sanctuary',
    styleLabel: 'Syncretic Basilica · Lift-Off Tier 1',
    category: 'townhouse',
    aliases: 'church basilica cathedral syncretic orthodox byzantine romanesque round arch iconostasis altar reliquary bunker stairs magnets 6x2',
    dims: '208 × 161 × 76 mm',
    overhang: '1.55%',
    bed: '280.7 cm²',
    desc: 'Nave and apse. Stepped portals on carved columns, pierced stone windows, an iconostasis with three gates, saints and icons, an altar in the apse, pews, a font and a stair to the gallery. West portal takes barricade 133. Six magnet pockets.',
  },
  {
    id: '122',
    file: '122_basilica_second_gallery.stl',
    preview: 'previews/122_basilica_second_gallery.png',
    title: 'Basilica of the Iron Word — Triforium Gallery (3.1" Deck)',
    styleLabel: 'Syncretic Basilica · Lift-Off Tier 2',
    category: 'townhouse',
    aliases: 'church basilica triforium balcony gallery apse conch half dome romanesque sandbags ladder magnets 6x2',
    dims: '207 × 159 × 72 mm',
    overhang: '1.51%',
    bed: '206.7 cm²',
    desc: 'Gallery at 78.4 mm (3.09") looking down into the nave. Bookcases, sacristy drawers, a shrine, and a breach in the south wall with a sandbagged gun position. Tiled half dome over the apse. Twelve magnet pockets.',
  },
  {
    id: '123',
    file: '123_basilica_cupola_dome.stl',
    preview: 'previews/123_basilica_cupola_dome.png',
    title: 'Basilica of the Iron Word — Byzantine Cupola & Synod Roof (6" Deck)',
    styleLabel: 'Syncretic Basilica · Lift-Off Tier 3',
    category: 'townhouse',
    aliases: 'church basilica dome cupola drum syncretic orthodox cross synod listening dish radio sniper roof magnets 6x2',
    dims: '177 × 161 × 146 mm',
    overhang: '1.89%',
    bed: '235.0 cm²',
    desc: 'Roof at 150.4 mm (5.92"). A ribbed dome of lead scales on an eight-sided drum, with a doorway in and a shell hole out. Bell gable, battlements, three-barred cross and the Synod\'s listening dish. Six magnet pockets.',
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
    overhang: '0.86%',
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
    overhang: '0.89%',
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
  // Ironbound Crossing — 5-Piece Fortified Stone & Iron Bridge Kit (127–131)
  {
    id: '127',
    file: '127_bridge_ramp_approach.stl',
    preview: 'previews/127_bridge_ramp_approach.png',
    title: 'Bridge Approach Ramp & Checkpoint',
    styleLabel: 'Ironbound Crossing · Bridge',
    category: 'bridge',
    aliases: 'bridge ramp approach cobblestone incline bollards checkpoint stairs crossing 50mm magnets 6x2',
    dims: '131 × 115 × 71 mm',
    overhang: '1.01%',
    bed: '143.4 cm²',
    desc: 'Stepped cobblestone approach ramp rising smoothly from Z = 0 to the 50 mm bridge deck for flat battle mats, with ashlar wing walls, iron bollards, sandbag checkpoint, riveted steel shields, supply crate, and 6×2 mm mating magnet pockets.',
  },
  {
    id: '128',
    file: '128_bridge_arch_span_intact.stl',
    preview: 'previews/128_bridge_arch_span_intact.png',
    title: 'Twin-Arch Stone Bridge Span (Intact)',
    styleLabel: 'Ironbound Crossing · Bridge',
    category: 'bridge',
    aliases: 'bridge arch span intact twin arch cutwater pier canal river crossing cobblestone 50mm xps foam magnets 6x2',
    dims: '150 × 138 × 71 mm',
    overhang: '2.75%',
    bed: '64.8 cm²',
    desc: '150 mm twin-arch fortified stone river span with 86 mm clear cobblestone roadway sitting dead-flush at Z = 50 mm (matches 50 mm XPS foam banks or Approach Ramps), pointed triangular cutwater piers, parapet embrasures, WWI iron repair plates, sandbags & 6×2 mm magnet pockets.',
  },
  {
    id: '129',
    file: '129_bridge_arch_span_breached.stl',
    preview: 'previews/129_bridge_arch_span_breached.png',
    title: 'Artillery-Breached Bridge Span',
    styleLabel: 'Ironbound Crossing · Bridge',
    category: 'bridge',
    aliases: 'bridge damaged blown out breached span steel girders i-beams assault planks crater rubble crossing 50mm magnets 6x2',
    dims: '150 × 138 × 71 mm',
    overhang: '3.39%',
    bed: '114.7 cm²',
    desc: 'Interchangeable shell-shattered span: heavy artillery blew open the right arch and parapet, exposing twin riveted steel I-beam girders with hasty timber assault planks across the breach (32 mm crossing path), sandbag barricade, rubble riverbed & matching 6×2 mm magnet pockets.',
  },
  {
    id: '130',
    file: '130_bridge_guardhouse_tower.stl',
    preview: 'previews/130_bridge_guardhouse_tower.png',
    title: 'Bridgehead Toll & Bastion Gatehouse (3.1")',
    styleLabel: 'Ironbound Crossing · Bridge',
    category: 'bridge',
    aliases: 'bridge guardhouse gatehouse toll tower bastion archway 3 inch rooftop battlements ladder syncretic cross',
    dims: '108 × 122 × 118 mm',
    overhang: '1.16%',
    bed: '111.6 cm²',
    desc: 'Fortified 110 mm-wide bridgehead gatehouse matching the exact bridge width: 48 mm-wide pass-through vaulted archway (fits 40 mm bases), firing loopholes, flush exterior climb ladder to a playable 78 mm (3.1") crenellated rooftop watch deck, sandbags & three-barred Syncretic Cross.',
  },
  {
    id: '131',
    file: '131_bridge_canal_pier_buttress.stl',
    preview: 'previews/131_bridge_canal_pier_buttress.png',
    title: 'Canal Quay Wall & Cutwater Buttress (50 mm)',
    styleLabel: 'Ironbound Crossing · Quay',
    category: 'bridge',
    aliases: 'bridge canal quay wall riverbank pier buttress cutwater steps bollards sandbags 50mm xps foam',
    dims: '120 × 78 × 62 mm',
    overhang: '0.48%',
    bed: '82.2 cm²',
    desc: 'Exact 50 mm-tall fortified canal riverbank wall with projecting triangular cutwater pier, stone waterline steps, iron bollards, sandbag breastwork, and a dead-flat glue-keyed rear face for 50 mm XPS foam banks or freestanding riverfront cover.',
  },
  {
    id: '132',
    file: '132_door_barricade_street.stl',
    preview: 'previews/132_door_barricade_street.png',
    title: 'Door Barricade — Street',
    styleLabel: 'Frontline Street · Freestanding',
    category: 'townhouse',
    aliases: 'door barricade reinforced blocked sealed gate freestanding townhouse apothecary tavern gatehouse',
    dims: '37 × 19 × 51 mm',
    overhang: '2.34%',
    bed: '4.5 cm²',
    desc: 'Freestanding barricaded door for the townhouse, apothecary and tavern, and for either end of the gatehouse lane. Boarded and plated outside; barred, propped and sandbagged inside. Stands in the opening without glue.',
  },
  {
    id: '133',
    file: '133_door_barricade_basilica.stl',
    preview: 'previews/133_door_barricade_basilica.png',
    title: 'Door Barricade — Basilica',
    styleLabel: 'Frontline Street · Freestanding',
    category: 'townhouse',
    aliases: 'door barricade reinforced blocked sealed gate freestanding basilica church west portal round arch',
    dims: '42 × 19 × 52 mm',
    overhang: '2.99%',
    bed: '5.1 cm²',
    desc: 'Freestanding barricaded door for the Basilica\'s west portal. Boarded and plated outside; barred, propped and sandbagged inside. Stands in the opening without glue.',
  },
  // Scatter, second batch (134–143)
  {
    id: '134',
    file: '134_scatter_machine_gun_nest.stl',
    preview: 'previews/134_scatter_machine_gun_nest.png',
    title: 'Machine-Gun Nest',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'machine gun nest mg emplacement sandbag',
    dims: '96 × 82 × 26 mm',
    overhang: '1.21%',
    bed: '63.6 cm²',
    desc: 'A horseshoe of sandbags with the gun laid over the top and ammunition behind it. A 32 mm base fits behind the gun.',
  },
  {
    id: '135',
    file: '135_scatter_bogged_supply_cart.stl',
    preview: 'previews/135_scatter_bogged_supply_cart.png',
    title: 'Bogged Supply Cart',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'supply cart wagon bogged barrels',
    dims: '107 × 67 × 27 mm',
    overhang: '2.09%',
    bed: '56.9 cm²',
    desc: 'Cart sunk to its axle with one wheel off and half its load over the side.',
  },
  {
    id: '136',
    file: '136_scatter_field_kitchen.stl',
    preview: 'previews/136_scatter_field_kitchen.png',
    title: 'Field Kitchen',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'field kitchen stove cooker flue goulash',
    dims: '86 × 61 × 61 mm',
    overhang: '1.64%',
    bed: '44.0 cm²',
    desc: 'Twin coppers on a wheeled stove, with a tall flue, a ladle and the wood to feed it.',
  },
  {
    id: '137',
    file: '137_scatter_standing_orders_board.stl',
    preview: 'previews/137_scatter_standing_orders_board.png',
    title: 'Standing Orders Board',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'standing orders notice board sign gas hoarding',
    dims: '81 × 39 × 45 mm',
    overhang: '1.51%',
    bed: '25.8 cm²',
    desc: 'A plank hoarding with notices (NO FIRES, NO PRAYERS, NO RETREAT), a gas gong and a lamp. Solid enough to hide a 32 mm base.',
  },
  {
    id: '138',
    file: '138_scatter_fuel_dump.stl',
    preview: 'previews/138_scatter_fuel_dump.png',
    title: 'Fuel Dump',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'fuel dump oil drums petrol cans',
    dims: '86 × 60 × 49 mm',
    overhang: '0.56%',
    bed: '42.4 cm²',
    desc: 'Oil drums stacked two high, petrol cans, and one drum shot through and draining.',
  },
  {
    id: '139',
    file: '139_scatter_fallen_angel.stl',
    preview: 'previews/139_scatter_fallen_angel.png',
    title: 'Fallen Angel',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'fallen angel statue monument wing',
    dims: '103 × 74 × 69 mm',
    overhang: '1.01%',
    bed: '59.7 cm²',
    desc: 'A plinth with the hem of the robe still on it, and the rest of the angel in the mud beside it, hands still together and one wing whole. The plinth reads SHE FELL FIRST.',
  },
  {
    id: '140',
    file: '140_scatter_crashed_scout_plane.stl',
    preview: 'previews/140_scatter_crashed_scout_plane.png',
    title: 'Crashed Scout Plane',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'crashed scout plane aeroplane aircraft wreck tail',
    dims: '97 × 69 × 77 mm',
    overhang: '0.92%',
    bed: '55.5 cm²',
    desc: 'The tail of a scout that went straight in, fabric gone and ribs showing, with a wheel and a propeller blade nearby.',
  },
  {
    id: '141',
    file: '141_scatter_gabion_barricade.stl',
    preview: 'previews/141_scatter_gabion_barricade.png',
    title: 'Gabion Barricade',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'gabion wicker basket barricade fascine',
    dims: '93 × 42 × 37 mm',
    overhang: '0.59%',
    bed: '29.4 cm²',
    desc: 'Three wicker baskets of spoil and a bundle of brushwood. The oldest cover there is.',
  },
  {
    id: '142',
    file: '142_objective_ossuary_cairn.stl',
    preview: 'previews/142_objective_ossuary_cairn.png',
    title: 'Ossuary Cairn',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'ossuary cairn skulls sword objective',
    dims: '62 × 58 × 57 mm',
    overhang: '1.09%',
    bed: '29.6 cm²',
    desc: 'A mound of skulls ringed with candles, and one sword.',
  },
  {
    id: '143',
    file: '143_objective_poisoned_well.stl',
    preview: 'previews/143_objective_poisoned_well.png',
    title: 'Poisoned Well',
    styleLabel: 'Scatter & Objectives',
    category: 'scatter',
    aliases: 'poisoned well water village objective',
    dims: '73 × 67 × 58 mm',
    overhang: '0.76%',
    bed: '40.0 cm²',
    desc: 'Worn stone kerb under a timber tripod, with a bucket and a painted warning.',
  },
  // Objective markers on 32 mm bases (144–149)
  {
    id: '144',
    file: '144_objective_marker_radio_mast.stl',
    preview: 'previews/144_objective_marker_radio_mast.png',
    title: 'I · Radio Mast',
    styleLabel: 'Objective Markers',
    category: 'markers',
    aliases: 'radio tower mast wireless aerial antenna signals objective marker token 32mm',
    dims: '32 × 32 × 74 mm',
    overhang: '0.31%',
    bed: '8.0 cm²',
    desc: 'Braced lattice mast with a loop aerial and two back stays. The wireless set stands on an ammunition box at its foot.',
  },
  {
    id: '145',
    file: '145_objective_marker_ammunition_cache.stl',
    preview: 'previews/145_objective_marker_ammunition_cache.png',
    title: 'II · Ammunition Cache',
    styleLabel: 'Objective Markers',
    category: 'markers',
    aliases: 'ammo ammunition cache shells crates belt supplies objective marker token 32mm',
    dims: '32 × 32 × 25 mm',
    overhang: '0.65%',
    bed: '8.0 cm²',
    desc: 'Stacked crates, one open and packed with rounds, three heavy shells and a full belt laid over the front box.',
  },
  {
    id: '146',
    file: '146_objective_marker_relic_shrine.stl',
    preview: 'previews/146_objective_marker_relic_shrine.png',
    title: 'III · Relic Shrine',
    styleLabel: 'Objective Markers',
    category: 'markers',
    aliases: 'relic shrine skull saint reliquary candles holy objective marker token 32mm',
    dims: '32 × 32 × 45 mm',
    overhang: '0.24%',
    bed: '8.0 cm²',
    desc: 'A saint\'s skull in a gabled stone niche with a fan of rays and a cross above, ringed with candles.',
  },
  {
    id: '147',
    file: '147_objective_marker_aid_post.stl',
    preview: 'previews/147_objective_marker_aid_post.png',
    title: 'IV · Aid Post',
    styleLabel: 'Objective Markers',
    category: 'markers',
    aliases: 'aid post medical medic surgeon stretcher bandages objective marker token 32mm',
    dims: '32 × 32 × 35 mm',
    overhang: '0.92%',
    bed: '8.0 cm²',
    desc: 'The surgeon\'s chest thrown open, a stretcher stood on end, and a signpost so the wounded can find it.',
  },
  {
    id: '148',
    file: '148_objective_marker_pigeon_loft.stl',
    preview: 'previews/148_objective_marker_pigeon_loft.png',
    title: 'V · Pigeon Loft',
    styleLabel: 'Objective Markers',
    category: 'markers',
    aliases: 'pigeon loft dispatch message intelligence birds orders objective marker token 32mm',
    dims: '32 × 32 × 36 mm',
    overhang: '1.14%',
    bed: '8.0 cm²',
    desc: 'Shingled loft on a crate, four birds, a dispatch satchel and message tubes. The one line to headquarters nobody can cut.',
  },
  {
    id: '149',
    file: '149_objective_marker_unexploded_bomb.stl',
    preview: 'previews/149_objective_marker_unexploded_bomb.png',
    title: 'VI · Unexploded Bomb',
    styleLabel: 'Objective Markers',
    category: 'markers',
    aliases: 'unexploded bomb uxo shell crater demolition danger objective marker token 32mm',
    dims: '32 × 32 × 50 mm',
    overhang: '0.61%',
    bed: '8.0 cm²',
    desc: 'A heavy bomb nose down in its crater with "AMEN" cut in the casing, a shovel beside it and a warning board.',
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
    key: 'markers',
    launch: true,
    pillar: 'battlefield',
    pillarLabel: 'Battlefield & Scatter',
    shortName: 'Objective Markers',
    title: 'Objective Markers — Six on 32 mm Bases',
    range: 'Pieces 144–149',
    desc: 'Six things worth fighting over: Radio Mast, Ammunition Cache, Relic Shrine, Aid Post, Pigeon Loft and Unexploded Bomb. Each stands on a true 32 mm round base that nothing overhangs, so you can measure from the edge, with a Roman numeral from I to VI cut into the rim at front and back.',
    banner: 'previews/objective_markers.jpg',
    specs: ['~34 g PLA', '180 mm Bed', '32 mm Round Bases', 'Numbered I–VI'],
    downloads: [
      { label: 'Download All Six (6 STLs · 7.2 MB .zip)', href: 'stl/objective_markers.zip', primary: true },
      { label: 'One plate (6 pieces · 5.0 MB .3mf)', href: 'stl/plates/objective_markers_plate.3mf', primary: false },
    ],
    extras: [
      { label: 'Sheet 36', href: 'previews/sheet_36_objective_markers.png' },
    ],
    pieceIds: ['144','145','146','147','148','149'],
    aliases: 'objective markers objectives tokens 32mm base radio tower mast ammo ammunition relic shrine aid medic pigeon loft bomb uxo scenario',
  },
  {
    key: 'bridge',
    pillar: 'buildings',
    pillarLabel: 'Bridge, Ruins & Rail',
    shortName: 'Ironbound Crossing',
    title: 'Ironbound Crossing — Fortified Stone & Iron Bridge',
    range: 'Pieces 127–131',
    desc: '5-piece modular river & canal crossing with a 50 mm-high cobblestone deck (86 mm wide) that sits dead-flush with 50 mm XPS foam banks or connects to flat battle mats via stepped Approach Ramps: intact & shell-breached twin-arch spans (with exposed steel girders & assault planks), 3.1" Bridgehead Gatehouse, and 50 mm Canal Quay Wall.',
    banner: 'previews/fortified_bridge_diorama.jpg',
    specs: ['~900 g PLA', '180 mm Bed', '50 mm Foam OR Flat Table', '6×2 mm Magnet Ends'],
    downloads: [
      { label: 'Download Full Bridge Kit (5 STLs · 1.0 MB .zip)', href: 'stl/fortified_bridge.zip', primary: true },
    ],
    extras: [
      { label: 'Sheet 32', href: 'previews/sheet_32_fortified_bridge.png' },
    ],
    pieceIds: ['127','128','129','130','131'],
    aliases: 'bridge crossing river canal ironbound span ramp arch breached girder gatehouse guardhouse quay buttress 50mm xps foam',
  },
  {
    key: 'deep',
    pillar: 'trenchworks',
    pillarLabel: 'Trenchworks',
    shortName: 'The Deep Cut',
    title: 'The Deep Cut — Drop-In 50 mm Foam Trenches',
    range: 'Pieces 94–111 & 124–126',
    desc: 'One-piece sunken trench lanes (floor + both walls together) that drop into 60 mm-wide channels cut from standard 50 mm XPS foam, with loose sandbag & wire parapets plus FC-50 junction, sap head, and footbridge.',
    banner: 'previews/deep_cut.jpg',
    specs: ['~1,365 g PLA', '220 mm Bed', '50 mm XPS Drop-In', '60 mm Cut Grid'],
    downloads: [
      { label: 'Download Core Set (18 STLs · 54.1 MB .zip)', href: 'stl/deep_cut.zip', primary: true },
      { label: 'Download FC-50 Links (3 STLs · 7.3 MB .zip)', href: 'stl/deep_cut_links.zip', primary: false },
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
    banner: 'previews/foam_trench_diorama.jpg',
    specs: ['~900 g PLA', '180 mm Bed', '50 mm XPS Foam-Wrap', '60 mm Grid Multiples'],
    downloads: [
      { label: 'Download Full Kit (16 STLs · 7.5 MB .zip)', href: 'stl/foam_trench_works.zip', primary: true },
    ],
    extras: [
      { label: 'Foam diagram', href: 'previews/foam_trench_diorama.png' },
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
    banner: 'previews/diorama_assembly.jpg',
    specs: ['~790 g PLA', '180 mm Bed', 'No Foam Needed', '34 / 12 / 36 mm Profile'],
    downloads: [
      { label: 'Download Full Kit (12 STLs · 5.9 MB .zip)', href: 'stl/modular_trench_network.zip', primary: true },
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
    specs: ['~240 g PLA', '180 mm Bed', 'Matches Freestanding Kit', '45° Zigzag Angles'],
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
    pillarLabel: 'Bridge, Ruins & Rail',
    shortName: 'Blackbell Junction',
    title: 'Blackbell Junction — Ruined Railway Yard',
    range: 'Pieces 69–74',
    desc: 'A shelled First World War railhead in brick, slate and riveted iron: clock hall, freight shed, water tower, Grand Concourse, bombed-out carriage and steam shunter. Every lane still takes 32 or 40 mm bases.',
    banner: 'previews/blackbell_junction_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'blackbell_junction',
    specs: ['~935 g PLA', '256 mm Bed', 'Floorless & With-Floor', 'Sculpted Brick & Iron'],
    downloads: [
      { label: 'Download Full Kit (6 STLs · 21.0 MB .zip)', setZip: 'blackbell_junction', primary: true },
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
    pillarLabel: 'Bridge, Ruins & Rail',
    shortName: 'Last Vigil Abbey',
    title: 'Last Vigil Abbey — Courtyard Ruin Set',
    range: 'Pieces 44–46',
    desc: 'Three single-piece Gothic abbey ruins designed to frame a skirmish courtyard: twin-guardroom West Gatehouse (40 mm clearance), open-nave Chapel of the Vigil, and triple-arched Cloister Infirmary.',
    banner: 'previews/last_vigil_abbey_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'last_vigil_abbey',
    specs: ['~290 g PLA', '180 mm Bed', 'Floorless & With-Floor', 'Thin 4.8 mm Walls'],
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
    pillarLabel: 'Bridge, Ruins & Rail',
    shortName: 'Cinderbrook Farm',
    title: 'Cinderbrook Farm — Rural Strongpoint Set',
    range: 'Pieces 47–49',
    desc: 'Shelled countryside hamlet for open-ground firefights: half-timbered Old Farmhouse, wide-lane Threshing Barn (40 mm clearance), and banded Grain Silo & Feed Store LoS blocker.',
    banner: 'previews/cinderbrook_farm_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'cinderbrook_farm',
    specs: ['~275 g PLA', '180 mm Bed', 'Floorless & With-Floor', 'Thin 3.6–4.8 mm Walls'],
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
    banner: 'previews/battlefield_centerpieces_floorless.jpg',
    floorPreview: true,
    hasFloorless: true,
    zipBase: 'battlefield_centerpieces',
    specs: ['~560 g PLA', '180 mm Bed', '3″+ Elevated Decks', 'Heavy LoS Blockers'],
    downloads: [
      { label: 'Download Full Kit (6 STLs · 1.4 MB .zip)', setZip: 'battlefield_centerpieces', primary: true },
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
    banner: 'previews/faction_terrain_diorama.jpg',
    specs: ['~395 g PLA', '180 mm Bed', 'All Core Factions', 'Matches 34/12/36 Profile'],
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
    banner: 'previews/blasted_forest_diorama.jpg',
    specs: ['~120 g PLA', '180 mm Bed', 'Max 28.9° Overhang', 'Flat Bases'],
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
    range: 'Pieces 08–14, 34–40 & 134–143',
    desc: 'Twenty-four pieces of battlefield dressing and scenario objectives: wire, craters, graves, a machine-gun nest, a bogged cart, a field kitchen, a crashed plane, a fallen angel, the War Organ and more. Print them singly, or load one of four bed plates packed for the Elegoo Centauri Carbon and other 256 mm beds.',
    banner: 'previews/scatter_objectives_diorama.jpg',
    specs: ['~710 g PLA', '180 mm Bed', '24 Battlefield Pieces', '4 Plates for 256 mm Beds'],
    downloads: [
      { label: 'Download Full Kit (24 STLs · 36.5 MB .zip)', href: 'stl/scatter_and_objectives.zip', primary: true },
      { label: 'Plate 1 (6 pieces · 6.0 MB .3mf)', href: 'stl/plates/scatter_plate_1_no_mans_land.3mf', primary: false },
      { label: 'Plate 2 (6 pieces · 6.7 MB .3mf)', href: 'stl/plates/scatter_plate_2_supply_lines.3mf', primary: false },
      { label: 'Plate 3 (7 pieces · 8.3 MB .3mf)', href: 'stl/plates/scatter_plate_3_faith_and_ruin.3mf', primary: false },
      { label: 'Plate 4 (5 pieces · 4.7 MB .3mf)', href: 'stl/plates/scatter_plate_4_strongpoints.3mf', primary: false },
    ],
    extras: [
      { label: 'Bed plates', href: 'previews/scatter_plates.png' },
      { label: 'New pieces', href: 'previews/scatter_new_pieces.jpg' },
      { label: 'Sheet 3', href: 'previews/sheet_3_no_mans_land_scatter.png' },
      { label: 'Sheet 7', href: 'previews/sheet_7_obstacles_objectives.png' },
      { label: 'Sheet 34', href: 'previews/sheet_34_supply_lines.png' },
      { label: 'Sheet 35', href: 'previews/sheet_35_ruin_and_relics.png' },
      { label: 'War Organ render', href: 'previews/war_organ_studio.jpg' },
    ],
    pieceIds: ['08','09','10','11','12','13','14','34','35','36','37','38','39','40','134','135','136','137','138','139','140','141','142','143'],
    aliases: 'scatter obstacles objectives sandbag crater barbed wire ammo crates grave cross shell dump shrine dragon teeth hedgehog radio reliquary mud sump dugout war organ machine gun cart kitchen fuel drums angel plane gabion skulls well plate 3mf centauri carbon elegoo',
  },
];

const STREET_BUILDINGS = [
  {
    key: 'basilica',
    name: 'Basilica of the Iron Word',
    pillarLabel: 'Flagship Centerpiece · New Syncretic Orthodox Church',
    title: 'Basilica of the Iron Word — 3-Story Syncretic War-Basilica',
    range: 'Pieces 121–123 + Door 133',
    desc: 'Our largest building. A stepped west portal, pierced stone windows and a tiled apse outside. Inside, an iconostasis with three gates, an altar, pews and an open gallery above. The roof is battlemented round a ribbed dome with a shell hole through it, a bell gable and the Synod’s listening dish. Fits a 220 mm bed.',
    banner: 'previews/card_basilica.jpg',
    zip: 'stl/syncretic_basilica.zip',
    btnLabel: 'Download Basilica + Door (4 STLs · 12.7 MB .zip)',
    specs: ['~790 g PLA', '220 mm Bed', '208 × 161 × 294 mm', '24 × 6×2 mm Magnets'],
    extras: [
      { label: 'Exploded view', href: 'previews/syncretic_basilica.png' },
      { label: 'Sheet 30', href: 'previews/sheet_30_syncretic_basilica.png' },
    ],
    aliases: 'basilica church syncretic orthodox cathedral dome cupola apse iconostasis altar synod dish frontline street building',
    pieceIds: ['121','122','123'],
    zipPieceIds: ['121','122','123','133'],
  },
  {
    key: 'townhouse',
    name: 'Fortified Townhouse',
    pillarLabel: 'Frontline Street · Corner Strongpoint',
    title: 'Fortified Townhouse Strongpoint',
    range: 'Pieces 91–93 + Door 132',
    desc: 'Remade in full detail: worn ashlar with Saint Barbara’s niche and a shell hole through the front, a half-timbered 2nd floor broken back to the laths, and a torn slate attic. Every room is furnished, and models can climb from street to roof.',
    banner: 'previews/card_townhouse.jpg',
    zip: 'stl/fortified_townhouse.zip',
    btnLabel: 'Download Building + Door (4 STLs · 12.0 MB .zip)',
    specs: ['~535 g PLA', '180 mm Bed', '148 × 124 × 260 mm', '18 × 6×2 mm Magnets'],
    extras: [
      { label: 'Exploded view', href: 'previews/fortified_townhouse.png' },
      { label: 'Sheet 22', href: 'previews/sheet_22_fortified_townhouse.png' },
    ],
    aliases: 'townhouse house strongpoint corner saint barbara half timber frontline street building',
    pieceIds: ['91','92','93'],
    zipPieceIds: ['91','92','93','132'],
  },
  {
    key: 'apothecary',
    name: 'Ruined Apothecary',
    pillarLabel: 'Frontline Street · Street-Gable Townhouse',
    title: 'Ruined Apothecary & Dressing Station',
    range: 'Pieces 112–114 + Door 132',
    desc: 'Tall narrow street house with a crow-stepped Flemish gable and cross finial. Shopfront and guild sign, labelled drawers, a counter with mortar and jars, hospital beds and a blown-out upper wall behind sandbags. One brick stack runs from hearth to chimney pots.',
    banner: 'previews/card_apothecary.jpg',
    zip: 'stl/ruined_apothecary.zip',
    btnLabel: 'Download Building + Door (4 STLs · 11.7 MB .zip)',
    specs: ['~535 g PLA', '180 mm Bed', '116 × 148 × 250 mm', '16 × 6×2 mm Magnets'],
    extras: [
      { label: 'Exploded view', href: 'previews/card_apothecary.png' },
      { label: 'Sheet 27', href: 'previews/sheet_27_ruined_apothecary.png' },
    ],
    aliases: 'apothecary hospital dressing station medic gable storefront balcony chimney frontline street building',
    pieceIds: ['112','113','114'],
    zipPieceIds: ['112','113','114','132'],
  },
  {
    key: 'tavern',
    name: 'Black Chalice Tavern',
    pillarLabel: 'Frontline Street · Wide Street Inn',
    title: '“The Black Chalice” Fortified Tavern',
    range: 'Pieces 115–117 + Door 132',
    desc: 'Wide inn with a carved chalice sign. Bar, casks on stillage, tables, stools and a great hearth below; billets above, with the front corner shot away for a gun; a loft with a dormer you can see into.',
    banner: 'previews/card_tavern.jpg',
    zip: 'stl/black_chalice_tavern.zip',
    btnLabel: 'Download Building + Door (4 STLs · 12.0 MB .zip)',
    specs: ['~580 g PLA', '220 mm Bed', '172 × 116 × 254 mm', '22 × 6×2 mm Magnets'],
    extras: [
      { label: 'Exploded view', href: 'previews/card_tavern.png' },
      { label: 'Sheet 28', href: 'previews/sheet_28_black_chalice_tavern.png' },
    ],
    aliases: 'tavern inn pub black chalice bar taproom barrels hearth dormer frontline street building',
    pieceIds: ['115','116','117'],
    zipPieceIds: ['115','116','117','132'],
  },
  {
    key: 'belltower',
    name: 'Bell-Tower Gatehouse',
    pillarLabel: 'Frontline Street · Civic Watchtower (11.8″ Tall)',
    title: 'Frontline Bell-Tower Gatehouse',
    range: 'Pieces 118–120 + Door 132',
    desc: 'Cobbled, rutted lane straight through a 42 mm street arch, fallen portcullis, town clock stopped at five to twelve, guardroom above, and a cracked bell shored in oak beneath a slate spire with a shell hole.',
    banner: 'previews/card_belltower.jpg',
    zip: 'stl/belltower_gatehouse.zip',
    btnLabel: 'Download Building + Door (4 STLs · 12.1 MB .zip)',
    specs: ['~520 g PLA', '180 mm Bed', '116 × 116 × 299 mm', '16 × 6×2 mm Magnets'],
    extras: [
      { label: 'Exploded view', href: 'previews/card_belltower.png' },
      { label: 'Sheet 29', href: 'previews/sheet_29_belltower_gatehouse.png' },
    ],
    aliases: 'belltower bell tower gatehouse clock portcullis belfry spire watchtower frontline street building',
    pieceIds: ['118','119','120'],
    zipPieceIds: ['118','119','120','132'],
  },
  {
    key: 'doors',
    name: 'Door Barricades',
    pillarLabel: 'Frontline Street · Freestanding Add-On',
    title: 'Door Barricades — Street & Basilica Portals',
    range: 'Pieces 132–133',
    desc: 'Seal any building by standing one of these in its front door. Boarded and plated outside; barred, propped and sandbagged inside. No glue needed, so doors can come and go during a game — also bundled inside each building’s ZIP above.',
    banner: 'previews/card_doors.jpg',
    zip: 'stl/door_barricades.zip',
    btnLabel: 'Download Doors (2 STLs · 2.9 MB .zip)',
    specs: ['~25 g PLA', '180 mm Bed', 'No Glue Required', 'Fits All 5 Buildings'],
    extras: [
      { label: 'Sheet 33', href: 'previews/sheet_33_door_barricades.png' },
    ],
    aliases: 'door doors barricade barricades sealed portal entrance frontline street basilica',
    pieceIds: ['132','133'],
    zipPieceIds: ['132','133'],
  },
];

const PIECE_BY_ID = new Map(PIECES.map(p => [p.id, p]));
const DEFAULT_PIECE = PIECE_BY_ID.get('128') || PIECES[0];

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
  const href = (withFloor ? 'stl/' + zipBase : 'stl/floorless/' + zipBase) + '.zip?v=139';
  const download = zipBase + (withFloor ? '.zip' : '_floorless.zip');
  return { href, download };
}

function resolveFloorPreview(path) {
  const clean = path.split('?')[0].replace('_floorless.', '.');
  return (withFloor ? clean : clean.replace(/\.(jpg|png)$/, '_floorless.$1')) + '?v=139';
}

function getParentBundle(piece) {
  const street = STREET_BUILDINGS.find(b => b.pieceIds.includes(piece.id));
  if (street) {
    return {
      name: street.name,
      href: street.zip + '?v=139',
      download: street.zip.split('/').pop(),
      jumpHref: `#building-${street.key}`,
      btnLabel: `Download ${street.name.split(' ')[0]} (.zip)`,
    };
  }
  if (['124', '125', '126'].includes(piece.id)) {
    return {
      name: 'Deep Cut FC-50 Links',
      href: 'stl/deep_cut_links.zip?v=139',
      download: 'deep_cut_links.zip',
      jumpHref: '#kit-deep',
      btnLabel: 'Download Deep Cut Links (.zip)',
    };
  }
  const kit = KITS.find(k => k.pieceIds.includes(piece.id)) || KITS[0];
  const dl = kit.downloads[0];
  const resolved = dl.setZip ? resolveSetZip(dl.setZip) : { href: dl.href + '?v=139', download: dl.href.split('/').pop() };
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
    link.href = (withFloor ? original : 'stl/floorless/' + variant) + '.zip?v=139';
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
let activePiece = DEFAULT_PIECE;
let activePillar = 'all';
let collapseAllPieces = true;
let collapseStreetPieces = true;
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
const streetStack = document.getElementById('street-stack');
const toggleStreetBtn = document.getElementById('toggle-street-pieces');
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

function scrollToTarget(el, hash) {
  if (!el) return;
  if (hash) {
    const url = new URL(location.href);
    url.hash = hash.startsWith('#') ? hash : '#' + hash;
    history.replaceState(null, '', url);
  }
  el.scrollIntoView({ behavior: 'instant', block: 'start' });
  requestAnimationFrame(() => {
    el.scrollIntoView({ behavior: 'instant', block: 'start' });
  });
}

function selectPiece(piece, scrollToWorkbench = false) {
  activePiece = piece;
  updateInspectorUI(piece);
  loadPieceSTL(piece);
  if (scrollToWorkbench) {
    scrollToTarget(document.getElementById('workbench'), '#workbench');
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

function escapeAttr(text) {
  return String(text || '').replace(/&/g, '&amp;').replace(/"/g, '&quot;').replace(/</g, '&lt;');
}

function appendPieceCards(pieceGrid, pieces, onOpen3d) {
  pieces.forEach(base => {
    const p = edition(base);
    const safeTitle = escapeAttr(p.title);
    const card = document.createElement('div');
    card.className = 'kit-piece-card';
    card.innerHTML = `
      <div class="kit-piece-thumb" title="Inspect ${safeTitle} in 3D">
        <img src="${p.preview}" alt="${safeTitle} studio preview" width="1016" height="360" loading="lazy" />
        <span class="kit-piece-num">#${p.id}</span>
      </div>
      <div class="kit-piece-body">
        <h4 class="kit-piece-title">${p.title}</h4>
        <div class="kit-piece-foot">
          <span>${p.dims}</span>
          <button type="button" class="chip-btn btn-inspect-3d">3D</button>
        </div>
      </div>
    `;
    const open3d = () => {
      if (onOpen3d) onOpen3d();
      setViewMode('3d');
      selectPiece(base, true);
    };
    card.querySelector('.btn-inspect-3d').addEventListener('click', open3d);
    card.querySelector('.kit-piece-thumb').addEventListener('click', open3d);
    pieceGrid.appendChild(card);
  });
}

function renderSpecPills(specs) {
  return (specs || []).map(s => {
    const isPrint = /^~\d|mm Bed$/i.test(s);
    return `<span class="kit-meta-pill${isPrint ? ' is-print-stat' : ''}">${s}</span>`;
  }).join('');
}

// Build normalized modal descriptor for any Street building or Kit
function buildStreetModalItem(b, filteredPieces = null) {
  const allIds = b.zipPieceIds || b.pieceIds;
  const allPieces = allIds.map(id => PIECE_BY_ID.get(id)).filter(Boolean);
  const shown = filteredPieces || allPieces;
  return {
    eyebrow: `${b.pillarLabel} · ${b.range}`,
    title: b.title,
    specs: b.specs || [],
    downloadsHtml: `<a class="btn btn-primary btn-sm" href="${b.zip}?v=139" download>${b.btnLabel}</a>`,
    extrasHtml: (b.extras || []).map(ex => `<a href="${ex.href}" target="_blank" rel="noopener">${ex.label}</a>`).join(''),
    allPieces,
    pieces: shown,
  };
}

function buildKitModalItem(kit, filteredPieces = null) {
  const allPieces = kit.pieceIds.map(id => PIECE_BY_ID.get(id)).filter(Boolean);
  const shown = filteredPieces || allPieces;
  const downloadsHtml = kit.downloads.map(dl => {
    if (dl.setZip) {
      const res = resolveSetZip(dl.setZip);
      return `<a class="btn ${dl.primary ? 'btn-primary' : 'btn-secondary'} btn-sm" data-set-zip="${dl.setZip}" href="${res.href}" download="${res.download}">${dl.label}</a>`;
    }
    return `<a class="btn ${dl.primary ? 'btn-primary' : 'btn-secondary'} btn-sm" href="${dl.href}?v=139" download>${dl.label}</a>`;
  }).join('');
  const extrasHtml = (kit.extras || []).map(ex => {
    const href = ex.floorPreview ? resolveFloorPreview(ex.href) : ex.href;
    const attrs = ex.download ? 'download' : 'target="_blank" rel="noopener"';
    const fpAttr = ex.floorPreview ? 'data-floor-preview' : '';
    return `<a ${fpAttr} href="${href}" ${attrs}>${ex.label}</a>`;
  }).join('');
  return {
    eyebrow: `${kit.pillarLabel} · ${kit.range}`,
    title: kit.title,
    specs: kit.specs || [],
    downloadsHtml,
    extrasHtml,
    allPieces,
    pieces: shown,
  };
}

function renderStreetBuildings() {
  if (!streetStack) return;
  streetStack.innerHTML = '';

  const modalList = STREET_BUILDINGS.map(b => () => buildStreetModalItem(b));

  STREET_BUILDINGS.forEach((b, idx) => {
    const pieceIds = b.zipPieceIds || b.pieceIds;
    const pieces = pieceIds.map(id => PIECE_BY_ID.get(id)).filter(Boolean);
    const totalPieces = pieces.length;

    const panel = document.createElement('article');
    panel.className = 'kit-panel';
    panel.id = `building-${b.key}`;

    const bannerSrc = `${b.banner}?v=139`;
    const specsHtml = renderSpecPills(b.specs);
    const extrasHtml = (b.extras || []).map(ex => `<a href="${ex.href}" target="_blank" rel="noopener">${ex.label}</a>`).join('');
    const safeTitle = escapeAttr(b.title);

    panel.innerHTML = `
      <div class="kit-header">
        <a class="kit-banner" href="${bannerSrc}" target="_blank" rel="noopener" title="${safeTitle}">
          <img src="${bannerSrc}" alt="${safeTitle}" width="1440" height="900" loading="lazy" />
          <span class="kit-banner-badge">${totalPieces} STLs in 1 ZIP</span>
        </a>
        <div class="kit-info">
          <div>
            <div class="kit-eyebrow">
              <span class="kit-eyebrow-cat">${b.pillarLabel}</span>
              <span class="kit-eyebrow-range">${b.range}</span>
            </div>
            <h3 class="kit-title">${b.title}</h3>
            <p class="kit-desc">${b.desc}</p>
          </div>
          <div class="kit-meta-pills">${specsHtml}</div>
          <div class="kit-actions">
            <a class="btn btn-primary btn-sm" href="${b.zip}?v=139" download>${b.btnLabel}</a>
            <div class="kit-extra-links">${extrasHtml}</div>
          </div>
        </div>
      </div>
      <div class="kit-contents">
        <button type="button" class="chip-btn btn-open-kit-modal">
          View ${totalPieces} pieces &amp; 3D ↗
        </button>
      </div>
    `;

    panel.querySelector('.btn-open-kit-modal').addEventListener('click', () => {
      openKitModal(modalList, idx);
    });

    streetStack.appendChild(panel);
  });
}

function renderKits() {
  const words = normalize(search.value).split(/\s+/).filter(Boolean);
  const isSearching = words.length > 0;
  const isStreetTab = activePillar === 'street';
  kitsStack.innerHTML = '';

  // Keep the leading Street & Basilica pill, rebuild dynamic kit jump pills
  kitJumpStrip.querySelectorAll('[data-kit-pill]').forEach(el => el.remove());

  const matchedStreet = [];
  const matchedKits = [];
  const allShownPieces = [];

  // Show Frontline Street & Basilica inside #kits when Street tab is active OR during search
  if (isStreetTab || (isSearching && (activePillar === 'all' || activePillar === 'buildings'))) {
    STREET_BUILDINGS.forEach(b => {
      const bText = normalize([b.name, b.title, b.desc, b.aliases].join(' '));
      const ids = b.zipPieceIds || b.pieceIds;
      const bPieces = ids.map(id => PIECE_BY_ID.get(id)).filter(Boolean);
      const headerMatches = !isSearching || words.every(w => bText.includes(w));
      const matchingPieces = headerMatches
        ? bPieces
        : bPieces.filter(p => pieceMatchesWords(p, bText, words));
      if (!matchingPieces.length) return;
      matchedStreet.push({ building: b, pieces: matchingPieces, totalPieces: bPieces.length });
      allShownPieces.push(...matchingPieces);
    });
  }

  if (!isStreetTab) {
    KITS.forEach(kit => {
      if (activePillar !== 'all' && kit.pillar !== activePillar) return;
      const kitText = normalize([kit.title, kit.shortName, kit.desc, kit.pillarLabel, kit.aliases].join(' '));
      const kitPieces = kit.pieceIds.map(id => PIECE_BY_ID.get(id)).filter(Boolean);

      const kitHeaderMatches = isSearching && words.every(w => kitText.includes(w));
      const matchingPieces = !isSearching || kitHeaderMatches
        ? kitPieces
        : kitPieces.filter(p => pieceMatchesWords(p, kitText, words));

      if (!matchingPieces.length) return;
      matchedKits.push({ kit, pieces: matchingPieces, totalPieces: kitPieces.length });
      allShownPieces.push(...matchingPieces);
    });
  }

  // Dedupe piece count for display when Street tab includes shared door barricades across buildings
  const uniquePieceIds = new Set(allShownPieces.map(p => p.id));
  visiblePieces = allShownPieces.length ? allShownPieces : PIECES;
  resetFilters.hidden = !isSearching && activePillar === 'all';

  document.querySelectorAll('.pillar-tab').forEach(tab => {
    const active = tab.dataset.pillar === activePillar;
    tab.classList.toggle('is-active', active);
    tab.setAttribute('aria-selected', String(active));
  });

  const totalMatches = matchedStreet.length + matchedKits.length;
  const totalPieceCount = uniquePieceIds.size;
  if (totalMatches) {
    let label;
    if (isSearching) {
      label = `Found ${totalMatches} ${totalMatches === 1 ? 'set' : 'sets'} (${totalPieceCount} ${totalPieceCount === 1 ? 'piece' : 'pieces'}) matching "${search.value.trim()}"`;
    } else if (isStreetTab) {
      label = `Showing ${matchedStreet.length} Frontline Street & Basilica sets (${totalPieceCount} STLs) · 10% infill PLA estimates`;
    } else {
      label = `Showing ${matchedKits.length} ${matchedKits.length === 1 ? 'kit' : 'kits'} (${totalPieceCount} ${totalPieceCount === 1 ? 'piece' : 'pieces'}) · Plus 6 Street & Basilica sets`;
    }
    document.getElementById('result-count').textContent = label;
  } else {
    document.getElementById('result-count').textContent = 'No kits or buildings match your search — try clearing the filter.';
  }

  if (!totalMatches) {
    const empty = document.createElement('div');
    empty.className = 'kit-empty';
    empty.innerHTML = `
      <p>No matching kits or buildings found for <strong>&ldquo;${search.value.replace(/</g, '&lt;')}&rdquo;</strong>.</p>
      <p style="margin-top:0.5rem;font-size:0.86rem;color:var(--ink-ash)">Try searching by piece number (e.g. <code>121</code>, <code>128</code>), kit name (<code>bridge</code>, <code>deep cut</code>, <code>basilica</code>), or clear the filter to browse all 13 sets.</p>
    `;
    kitsStack.appendChild(empty);
    return;
  }

  const modalList = [
    ...matchedStreet.map(({ building, pieces }) => () => buildStreetModalItem(building, pieces)),
    ...matchedKits.map(({ kit, pieces }) => () => buildKitModalItem(kit, pieces)),
  ];

  // Render Frontline Street & Basilica cards (when Street tab is selected OR matched during search)
  matchedStreet.forEach(({ building, pieces, totalPieces }, sIdx) => {
    const targetId = `kit-street-${building.key}`;
    if (isStreetTab) {
      const pill = document.createElement('a');
      pill.className = 'kit-jump-pill';
      pill.href = `#${targetId}`;
      pill.dataset.kitPill = `street-${building.key}`;
      pill.textContent = `${building.name} (${pieces.length})`;
      pill.addEventListener('click', event => {
        if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        scrollToTarget(document.getElementById(targetId), `#${targetId}`);
      });
      kitJumpStrip.appendChild(pill);
    }

    const panel = document.createElement('article');
    panel.className = 'kit-panel' + (isSearching ? ' is-street-match' : '');
    panel.id = targetId;

    const bannerSrc = `${building.banner}?v=139`;
    const specsHtml = renderSpecPills(building.specs);
    const extrasHtml = (building.extras || []).map(ex => `<a href="${ex.href}" target="_blank" rel="noopener">${ex.label}</a>`).join('');
    const safeTitle = escapeAttr(building.title);
    const btnText = isSearching && pieces.length < totalPieces
      ? `View ${pieces.length} matching of ${totalPieces} pieces ↗`
      : `View ${totalPieces} pieces & 3D ↗`;

    panel.innerHTML = `
      <div class="kit-header">
        <a class="kit-banner" href="${bannerSrc}" target="_blank" rel="noopener" title="${safeTitle}">
          <img src="${bannerSrc}" alt="${safeTitle}" width="1440" height="900" loading="lazy" />
          <span class="kit-banner-badge">${isSearching ? 'Frontline Street' : `${totalPieces} STLs in 1 ZIP`}</span>
        </a>
        <div class="kit-info">
          <div>
            <div class="kit-eyebrow">
              <span class="kit-eyebrow-cat">${building.pillarLabel}</span>
              <span class="kit-eyebrow-range">${building.range}</span>
            </div>
            <h3 class="kit-title">${building.title}</h3>
            <p class="kit-desc">${building.desc}</p>
          </div>
          <div class="kit-meta-pills">${specsHtml}</div>
          <div class="kit-actions">
            <a class="btn btn-primary btn-sm" href="${building.zip}?v=139" download>${building.btnLabel}</a>
            <div class="kit-extra-links">
              ${extrasHtml}
              <a href="#building-${building.key}" data-jump-street="${building.key}">Top Section ↑</a>
            </div>
          </div>
        </div>
      </div>
      <div class="kit-contents">
        <button type="button" class="chip-btn btn-open-kit-modal">${btnText}</button>
      </div>
    `;
    const jumpLink = panel.querySelector('[data-jump-street]');
    jumpLink.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      scrollToTarget(document.getElementById(`building-${building.key}`), `#building-${building.key}`);
    });
    panel.querySelector('.btn-open-kit-modal').addEventListener('click', () => {
      openKitModal(modalList, sIdx);
    });
    kitsStack.appendChild(panel);
  });

  matchedKits.forEach(({ kit, pieces, totalPieces }, kIdx) => {
    const pill = document.createElement('a');
    pill.className = 'kit-jump-pill';
    pill.href = `#kit-${kit.key}`;
    pill.dataset.kitPill = kit.key;
    pill.textContent = `${kit.shortName} (${pieces.length})`;
    pill.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      scrollToTarget(document.getElementById(`kit-${kit.key}`), `#kit-${kit.key}`);
    });
    kitJumpStrip.appendChild(pill);

    const panel = document.createElement('article');
    panel.className = 'kit-panel' + (kit.launch ? ' is-wide' : '');
    panel.id = `kit-${kit.key}`;

    const bannerSrc = kit.floorPreview ? resolveFloorPreview(kit.banner) : `${kit.banner}?v=139`;
    const downloadsHtml = kit.downloads.map(dl => {
      if (dl.setZip) {
        const res = resolveSetZip(dl.setZip);
        return `<a class="btn ${dl.primary ? 'btn-primary' : 'btn-secondary'} btn-sm" data-set-zip="${dl.setZip}" href="${res.href}" download="${res.download}">${dl.label}</a>`;
      }
      return `<a class="btn ${dl.primary ? 'btn-primary' : 'btn-secondary'} btn-sm" href="${dl.href}?v=139" download>${dl.label}</a>`;
    }).join('');

    const extrasHtml = (kit.extras || []).map(ex => {
      const href = ex.floorPreview ? resolveFloorPreview(ex.href) : ex.href;
      const attrs = ex.download ? 'download' : 'target="_blank" rel="noopener"';
      const fpAttr = ex.floorPreview ? 'data-floor-preview' : '';
      return `<a ${fpAttr} href="${href}" ${attrs}>${ex.label}</a>`;
    }).join('');

    const specsHtml = renderSpecPills(kit.specs);
    const safeTitle = escapeAttr(kit.title);
    const btnText = isSearching && pieces.length < totalPieces
      ? `View ${pieces.length} matching of ${totalPieces} pieces ↗`
      : `View ${totalPieces} pieces & 3D ↗`;

    panel.innerHTML = `
      <div class="kit-header">
        <a class="kit-banner" href="${bannerSrc}" ${kit.floorPreview ? 'data-floor-preview' : ''} target="_blank" rel="noopener" title="${safeTitle}">
          <img src="${bannerSrc}" ${kit.floorPreview ? 'data-floor-preview' : ''} alt="${safeTitle} kit overview" width="800" height="500" loading="lazy" />
          <span class="kit-banner-badge">${totalPieces} STLs in 1 ZIP</span>
        </a>
        <div class="kit-info">
          <div>
            <div class="kit-eyebrow">
              <span class="kit-eyebrow-cat">${kit.pillarLabel}</span>
              <span class="kit-eyebrow-range">${kit.range}</span>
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
        <button type="button" class="chip-btn btn-open-kit-modal">${btnText}</button>
      </div>
    `;

    panel.querySelector('.btn-open-kit-modal').addEventListener('click', () => {
      openKitModal(modalList, matchedStreet.length + kIdx);
    });
    kitsStack.appendChild(panel);
  });
}

// In-Page Kit Contents Modal (Zero Grid Layout Shift)
const kitModalEl = document.getElementById('kit-modal');
const kitModalEyebrow = document.getElementById('kit-modal-eyebrow');
const kitModalTitle = document.getElementById('kit-modal-title');
const kitModalPills = document.getElementById('kit-modal-pills');
const kitModalDownloads = document.getElementById('kit-modal-downloads');
const kitModalExtras = document.getElementById('kit-modal-extras');
const kitModalCount = document.getElementById('kit-modal-count');
const kitModalShowAll = document.getElementById('kit-modal-show-all');
const kitModalGrid = document.getElementById('kit-modal-grid');
const kitModalPrev = document.getElementById('kit-modal-prev');
const kitModalNext = document.getElementById('kit-modal-next');
let kitModalList = [];
let kitModalIndex = 0;
let lastFocusedBeforeKitModal = null;

function renderKitModalAt(index, forceShowAll = false) {
  if (!kitModalEl || !kitModalList.length) return;
  kitModalIndex = (index + kitModalList.length) % kitModalList.length;
  const item = kitModalList[kitModalIndex]();
  const shownPieces = forceShowAll ? item.allPieces : item.pieces;
  const isFiltered = !forceShowAll && shownPieces.length < item.allPieces.length;

  kitModalEyebrow.textContent = item.eyebrow;
  kitModalTitle.textContent = item.title;
  kitModalPills.innerHTML = renderSpecPills(item.specs);
  kitModalDownloads.innerHTML = item.downloadsHtml;
  kitModalExtras.innerHTML = item.extrasHtml;
  kitModalCount.innerHTML = isFiltered
    ? `Showing <strong>${shownPieces.length}</strong> matching of <strong>${item.allPieces.length}</strong> STLs`
    : `Included in this ZIP — <strong>${item.allPieces.length}</strong> support-free STLs`;

  kitModalShowAll.hidden = !isFiltered;
  if (isFiltered) {
    kitModalShowAll.textContent = `Show all ${item.allPieces.length} pieces`;
    kitModalShowAll.onclick = () => renderKitModalAt(kitModalIndex, true);
  }

  kitModalPrev.hidden = kitModalList.length <= 1;
  kitModalNext.hidden = kitModalList.length <= 1;

  kitModalGrid.innerHTML = '';
  appendPieceCards(kitModalGrid, shownPieces, () => closeKitModal(false));
  const body = kitModalEl.querySelector('.kit-modal-body');
  if (body) body.scrollTop = 0;
}

function openKitModal(list, index) {
  if (!kitModalEl || !list.length) return;
  lastFocusedBeforeKitModal = document.activeElement;
  kitModalList = list;
  renderKitModalAt(index, false);
  kitModalEl.hidden = false;
  document.body.style.overflow = 'hidden';
  document.getElementById('kit-modal-close')?.focus();
}

function closeKitModal(restoreFocus = true) {
  if (!kitModalEl || kitModalEl.hidden) return;
  kitModalEl.hidden = true;
  kitModalGrid.innerHTML = '';
  if (!lightboxEl || lightboxEl.hidden) {
    document.body.style.overflow = '';
  }
  if (restoreFocus && lastFocusedBeforeKitModal && typeof lastFocusedBeforeKitModal.focus === 'function') {
    lastFocusedBeforeKitModal.focus();
  }
}

// In-Page Lightbox for Diorama Banners & Contact Sheets
const lightboxEl = document.getElementById('lightbox');
const lightboxImg = document.getElementById('lightbox-img');
const lightboxTitle = document.getElementById('lightbox-title');
const lightboxRaw = document.getElementById('lightbox-raw');
let lastFocusedBeforeLightbox = null;

function openLightbox(src, title) {
  if (!lightboxEl || !lightboxImg) return;
  lastFocusedBeforeLightbox = document.activeElement;
  lightboxImg.src = src;
  lightboxImg.alt = title || 'Terrain diorama preview';
  if (lightboxTitle) lightboxTitle.textContent = title || 'Terrain Preview';
  if (lightboxRaw) lightboxRaw.href = src;
  lightboxEl.hidden = false;
  document.body.style.overflow = 'hidden';
  document.getElementById('lightbox-close')?.focus();
}

function closeLightbox() {
  if (!lightboxEl || lightboxEl.hidden) return;
  lightboxEl.hidden = true;
  lightboxImg.src = '';
  if (!kitModalEl || kitModalEl.hidden) {
    document.body.style.overflow = '';
  }
  if (lastFocusedBeforeLightbox && typeof lastFocusedBeforeLightbox.focus === 'function') {
    lastFocusedBeforeLightbox.focus();
  }
}

function setPillar(pillar, scrollToKits = false) {
  activePillar = pillar;
  saveFilters();
  renderKits();
  if (scrollToKits) {
    scrollToTarget(document.getElementById('kits'), '#kits');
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

  if (pillarParam && ['all', 'street', 'trenchworks', 'buildings', 'battlefield'].includes(pillarParam)) {
    activePillar = pillarParam;
  } else if (legacy) {
    if (legacy === 'townhouse') {
      activePillar = 'all';
      requestAnimationFrame(() => scrollToTarget(document.getElementById('frontline-street')));
    } else if (['deep', 'foam', 'trench', 'crooked'].includes(legacy)) {
      activePillar = 'trenchworks';
    } else if (['bridge', 'rail', 'platform', 'abbey', 'farm', 'buildings'].includes(legacy)) {
      activePillar = 'buildings';
    } else if (['centerpiece', 'faction', 'forest', 'scatter', 'obstacles', 'artillery', 'objectives'].includes(legacy)) {
      activePillar = 'battlefield';
    } else {
      activePillar = 'all';
    }
  } else {
    activePillar = 'all';
  }

  renderKits();

  if (legacy && KITS.some(k => k.key === legacy)) {
    requestAnimationFrame(() => scrollToTarget(document.getElementById(`kit-${legacy}`)));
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

  // In-page kit modal & lightbox interception
  document.addEventListener('click', event => {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return;
    if (event.target.closest('[data-lightbox-close]')) {
      closeLightbox();
      return;
    }
    if (event.target.closest('[data-kit-modal-close]')) {
      closeKitModal();
      return;
    }
    const link = event.target.closest('a[href]');
    if (!link || link.hasAttribute('download') || link.id === 'lightbox-raw') return;
    const rawHref = link.getAttribute('href') || '';
    if (!/^previews\/.+\.(?:jpg|png)(?:\?.*)?$/i.test(rawHref)) return;
    event.preventDefault();
    const imgAlt = link.querySelector('img')?.alt;
    const label = link.getAttribute('title') || imgAlt || link.textContent.trim();
    openLightbox(rawHref, label.replace(/^Open\s+(full-resolution\s+)?/i, ''));
  });

  if (kitModalPrev) kitModalPrev.addEventListener('click', () => renderKitModalAt(kitModalIndex - 1, false));
  if (kitModalNext) kitModalNext.addEventListener('click', () => renderKitModalAt(kitModalIndex + 1, false));

  document.addEventListener('keydown', event => {
    if (event.key === 'Escape') {
      if (lightboxEl && !lightboxEl.hidden) closeLightbox();
      else if (kitModalEl && !kitModalEl.hidden) closeKitModal();
    } else if (kitModalEl && !kitModalEl.hidden && (!lightboxEl || lightboxEl.hidden)) {
      if (event.key === 'ArrowLeft') renderKitModalAt(kitModalIndex - 1, false);
      else if (event.key === 'ArrowRight') renderKitModalAt(kitModalIndex + 1, false);
    }
  });

  if (inspJumpKit) {
    inspJumpKit.addEventListener('click', event => {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      const targetHash = inspJumpKit.getAttribute('href') || '#kits';
      const targetId = targetHash.replace(/^#/, '');
      let target = document.getElementById(targetId);
      if (!target && targetId.startsWith('kit-')) {
        activePillar = 'all';
        search.value = '';
        homeSearch.value = '';
        saveFilters();
        renderKits();
        target = document.getElementById(targetId);
      }
      scrollToTarget(target || document.getElementById('kits'), targetHash);
    });
  }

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
      scrollToTarget(document.getElementById(`kit-${key}`), `#kit-${key}`);
    });
  });

  document.querySelectorAll('[data-floor]').forEach(button => {
    button.addEventListener('click', () => {
      const next = button.dataset.floor === 'on';
      if (next === withFloor) return;
      withFloor = next;
      try { localStorage.setItem('buildingFloors', button.dataset.floor); } catch { /* session only */ }
      updateFloorControls();
      renderKits();
      if (kitModalEl && !kitModalEl.hidden) renderKitModalAt(kitModalIndex, false);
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
    scrollToTarget(kitsEl, '#kits');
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
renderStreetBuildings();
updateFloorControls();
bindEvents();
readFilters();
updateInspectorUI(DEFAULT_PIECE);
studioFallbackImg.src = DEFAULT_PIECE.preview;
initThree().then(() => {
  if (webglAvailable) {
    loadPieceSTL(activePiece);
  }
});

