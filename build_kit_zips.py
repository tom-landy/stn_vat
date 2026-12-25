#!/usr/bin/env python3
"""
Builds per-kit 1-click ZIP bundles for every Trench Crusade terrain set that
does not already have its own generator-produced ZIP archive, and verifies that
every single one of the 126 STLs belongs to at least one kit ZIP.
"""
import os
import zipfile

ROOT = os.path.dirname(os.path.abspath(__file__))
STL_DIR = os.path.join(ROOT, "stl")
FLOORLESS_DIR = os.path.join(STL_DIR, "floorless")

NEW_BUNDLES = {
    "stl/modular_trench_network.zip": [
        "01_wall_corrugated_iron.stl",
        "02_wall_heavy_timber.stl",
        "03_wall_gothic_concrete.stl",
        "04_corner_90deg_corrugated.stl",
        "05_bunker_embrasure_wall.stl",
        "06_wall_breached_damaged.stl",
        "07_duckboard_floor_tile.stl",
        "15_trench_corner_outer_90deg.stl",
        "16_trench_endcap_left.stl",
        "17_trench_endcap_right.stl",
        "18_trench_assault_steps_ladder.stl",
        "19_trench_crossing_bridge.stl",
    ],
    "stl/scatter_and_objectives.zip": [
        "08_scatter_sandbag_barricade.stl",
        "09_scatter_shell_crater.stl",
        "10_scatter_barbed_wire_entanglement.stl",
        "11_scatter_ammo_crates_supply.stl",
        "12_scatter_grave_crosses_cairn.stl",
        "13_scatter_artillery_shell_pile.stl",
        "14_scatter_ruined_shrine_pillar.stl",
        "34_obstacle_dragons_teeth_row.stl",
        "35_obstacle_czech_hedgehogs.stl",
        "36_objective_field_radio_post.stl",
        "37_objective_reliquary_chest_shrine.stl",
        "38_obstacle_mud_sump_duckboard.stl",
        "39_scatter_trench_dugout_entrance.stl",
        "40_objective_war_organ.stl",
    ],
    "stl/battlefield_centerpieces.zip": [
        "20_centerpiece_hex_pillbox_bunker.stl",
        "21_centerpiece_ruined_chapel_apse.stl",
        "22_centerpiece_sniper_watchtower.stl",
        "23_centerpiece_derelict_tank_wreck.stl",
        "24_centerpiece_mortar_emplacement.stl",
        "25_centerpiece_artillery_howitzer.stl",
    ],
    "stl/floorless/battlefield_centerpieces.zip": [
        "20_centerpiece_hex_pillbox_bunker.stl",
        "floorless/21_centerpiece_ruined_chapel_apse_floorless.stl",
        "22_centerpiece_sniper_watchtower.stl",
        "23_centerpiece_derelict_tank_wreck.stl",
        "24_centerpiece_mortar_emplacement.stl",
        "25_centerpiece_artillery_howitzer.stl",
    ],
    "stl/faction_terrain.zip": [
        "26_faction_sultanate_iron_wall.stl",
        "27_faction_sultanate_alchemical_brazier.stl",
        "28_faction_heretic_obelisk_pyramid.stl",
        "29_faction_heretic_trench_wall.stl",
        "30_faction_black_grail_blight_pool.stl",
        "31_faction_black_grail_ossuary_well.stl",
        "32_faction_pilgrim_calvary_cross.stl",
        "33_faction_court_infernal_altar.stl",
    ],
}


def build_bundles():
    for rel_zip, files in NEW_BUNDLES.items():
        zip_path = os.path.join(ROOT, rel_zip)
        os.makedirs(os.path.dirname(zip_path), exist_ok=True)
        with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for rel_stl in files:
                src = os.path.join(STL_DIR, rel_stl)
                if not os.path.isfile(src):
                    raise FileNotFoundError(f"Missing STL: {src}")
                zf.write(src, arcname=os.path.basename(src))
        mb = os.path.getsize(zip_path) / (1024 * 1024)
        print(f"Built {rel_zip:44s} -> {len(files):2d} STLs ({mb:.2f} MB)")


def verify_coverage():
    kit_zips = [
        "stl/modular_trench_network.zip",
        "stl/crooked_line.zip",
        "stl/foam_trench_works.zip",
        "stl/deep_cut.zip",
        "stl/deep_cut_links.zip",
        "stl/frontline_street.zip",
        "stl/blackbell_junction.zip",
        "stl/last_vigil_abbey.zip",
        "stl/cinderbrook_farm.zip",
        "stl/battlefield_centerpieces.zip",
        "stl/faction_terrain.zip",
        "stl/blasted_forest.zip",
        "stl/scatter_and_objectives.zip",
        "stl/iron_knell.zip",
    ]
    covered = set()
    for rel_zip in kit_zips:
        zip_path = os.path.join(ROOT, rel_zip)
        with zipfile.ZipFile(zip_path) as zf:
            names = [os.path.basename(n) for n in zf.namelist() if n.endswith(".stl")]
            covered.update(names)
            mb = os.path.getsize(zip_path) / (1024 * 1024)
            print(f"  [OK] {rel_zip:40s} {len(names):2d} STLs  {mb:5.2f} MB")

    all_stls = {f for f in os.listdir(STL_DIR) if f.endswith(".stl")}
    missing = sorted(all_stls - covered)
    if missing:
        raise RuntimeError(f"Uncovered STLs: {missing}")
    print(f"\nVerified 100% coverage: {len(covered)}/{len(all_stls)} STLs packaged into per-kit ZIP bundles.")


if __name__ == "__main__":
    build_bundles()
    print("\nKit bundle inventory:")
    verify_coverage()
