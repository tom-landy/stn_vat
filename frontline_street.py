#!/usr/bin/env python3
"""
Frontline Street (STLs 112-120) and the door barricades (132-133).

  112-114  Ruined Apothecary and Field Dressing Station (116 x 148 mm)
  115-117  The Black Chalice (172 x 116 mm)
  118-120  Bell-Tower Gatehouse (116 x 116 mm)
  132-133  Freestanding barricaded doors, for the four street buildings and the Basilica

The models are sculpted in street_sculpt.py and basilica_sculpt.py. Storeys lift apart on
recessed 6 x 2 mm magnets and share the townhouse's 76 and 72 mm heights.

    python3 frontline_street.py             build everything, check the stacks and repack
    python3 frontline_street.py 113 132     build some pieces, then check and repack
    python3 frontline_street.py --pack      check and repack the STLs already in stl/
"""
import os
import sys
import zipfile

import manifold3d as md
import numpy as np

from generate_trench_kit import OUT_DIR
from townhouse import H_FLOOR1, H_FLOOR2, TOWNHOUSE

STREET_DOOR = "132_door_barricade_street.stl"
BASILICA_DOOR = "133_door_barricade_basilica.stl"
APOTHECARY = ["112_apothecary_ground_floor.stl", "113_apothecary_second_floor.stl", "114_apothecary_attic_roof.stl"]
TAVERN = ["115_tavern_ground_floor.stl", "116_tavern_second_floor.stl", "117_tavern_attic_roof.stl"]
BELLTOWER = ["118_belltower_ground_arch.stl", "119_belltower_second_guardroom.stl", "120_belltower_belfry_spire.stl"]
BASILICA = ["121_basilica_ground_nave.stl", "122_basilica_second_gallery.stl", "123_basilica_cupola_dome.stl"]
ZIPS = {
    "ruined_apothecary.zip": APOTHECARY+[STREET_DOOR],
    "black_chalice_tavern.zip": TAVERN+[STREET_DOOR],
    "belltower_gatehouse.zip": BELLTOWER+[STREET_DOOR],
    "syncretic_basilica.zip": BASILICA+[BASILICA_DOOR],
    "door_barricades.zip": [STREET_DOOR, BASILICA_DOOR],
    "frontline_street.zip": list(TOWNHOUSE)+APOTHECARY+TAVERN+BELLTOWER+BASILICA+[STREET_DOOR, BASILICA_DOOR],
}


def load(name, z=0.0):
    import trimesh
    t = trimesh.load(os.path.join(OUT_DIR, name))
    t.merge_vertices()
    return md.Manifold(md.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32))).translate([0, 0, z])


def check_stack(floors):
    """Stop if two storeys of a building would collide."""
    a, b, c = (load(fn, z) for fn, z in zip(floors, (0, H_FLOOR1, H_FLOOR1+H_FLOOR2)))
    over = (a ^ b).volume(), (b ^ c).volume()
    print(f"{floors[0]}: overlap between floors {over[0]:.3f} and {over[1]:.3f} mm3")
    if max(over) > .01:
        raise SystemExit("The floors collide")


def pack():
    """Rebuild every ZIP that holds a street building, then both full kits."""
    for name, files in ZIPS.items():
        path = os.path.join(OUT_DIR, name)
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for fn in files:
                zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
        print(f"Packaged {len(files)} STLs -> {name} ({os.path.getsize(path) / 1e6:.2f} MB)")
    from townhouse import pack as pack_townhouse
    pack_townhouse()


def run(pieces, stacks):
    from townhouse_sculpt import make
    wanted = [a for a in sys.argv[1:] if a.isdigit()]
    for fn, build in pieces:
        if "--pack" not in sys.argv and (not wanted or fn.split("_")[0] in wanted):
            make(fn, build)
    for floors in stacks:
        check_stack(floors)
    pack()


if __name__ == "__main__":
    from basilica_sculpt import DOORS
    from street_sculpt import STREET
    run(STREET+DOORS, (APOTHECARY, TAVERN, BELLTOWER))
