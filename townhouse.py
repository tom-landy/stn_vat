#!/usr/bin/env python3
"""
Fortified Frontline Townhouse Strongpoint (STLs 91-93) — 3 Detached Lift-Off Floors.

Engineering specs:
- Thin 2.4 mm structural floors on ALL 3 stories (dead-flat Z=0, low filament).
- 4.8 mm coursed chipped ashlar stone walls (Ground) and 3.6 mm half-timber walls (Upper).
- Recessed 6x2 mm neodymium magnet pockets (6.3 mm dia x 2.3 mm deep; 45-deg self-supporting
  conical ceilings on Z=0 undersides) in every corner/pier — zero protruding lugs, flat wall tops!
- Built-in interior traversal: solid wooden staircase (Ground -> 2nd Floor stairwell cutout) +
  flush interior trench ladder (2nd Floor -> Attic hatch cutout).
- Steep 52-deg overlapping staggered slate roof shingles, stone chimney & Patriarchal Cross finial.
"""
import os
import sys
import zipfile

import manifold3d as md
import numpy as np

from generate_trench_kit import OUT_DIR, union_all

# ---------------------------------------------------------------------------
# Shared Modular Footprint, Thin Floors & 6x2 mm Magnet Pocket Spec
# ---------------------------------------------------------------------------
WX = 71.5              # Wall centerline X (+/-71.5)
WY = 59.5              # Wall centerline Y (+/-59.5)

FLOOR_T = 2.4          # Thin 2.4 mm structural floor on ALL 3 stories
H_FLOOR1 = 76.0        # Ground floor wall top -> Floor 2 deck sits at Z = 78.4 mm (3.09" > 3"!)
H_FLOOR2 = 72.0        # 2nd floor wall top -> Attic deck sits at Z = 150.4 mm (5.92"!)

# Standard 6 x 2 mm neodymium disc magnet pockets (0.15 mm radial press-fit clearance)
MAG_DIA = 6.30
MAG_RAD = MAG_DIA * 0.5
MAG_DEPTH = 2.30

MAGS_F1_F2 = [(-WX, -WY), (WX, -WY), (-WX, WY), (WX, WY)]
MAGS_F2_F3 = [(-WX, -WY), (-WX, WY), (WX, WY), (-12.0, -WY), (WX, -6.0)]


# ---------------------------------------------------------------------------
# Reusable Architectural Primitives (Support-Free, Thin-Wall)
# ---------------------------------------------------------------------------

def magnet_pocket_top(x, y, z_top):
    """Recessed 6.3 mm dia x 2.3 mm deep pocket cut DOWN into a flat top wall/quoin face."""
    return md.Manifold.cylinder(MAG_DEPTH + 0.4, MAG_RAD, MAG_RAD, 32).translate([x, y, z_top - MAG_DEPTH])


def magnet_pocket_bottom(x, y, z_bot=0.0):
    """
    Recessed 6.3 mm dia x 2.3 mm deep pocket cut UP into dead-flat Z=0 underside,
    topped with a 45-deg self-supporting conical roof so zero bridging sag or supports.
    """
    cyl = md.Manifold.cylinder(MAG_DEPTH + 0.3, MAG_RAD, MAG_RAD, 32).translate([x, y, z_bot - 0.3])
    cone = md.Manifold.cylinder(MAG_RAD, MAG_RAD, 0.1, 32).translate([x, y, z_bot + MAG_DEPTH - 0.05])
    return union_all([cyl, cone])


# The floors are sculpted in townhouse_sculpt.py. The other street buildings share the
# heights and magnet pockets above.
TOWNHOUSE = ["91_townhouse_ground_floor.stl", "92_townhouse_second_floor.stl", "93_townhouse_attic_roof.stl"]


def pack():
    """Package fortified_townhouse.zip and refresh both full-kit ZIPs."""
    set_zip = os.path.join(OUT_DIR, "fortified_townhouse.zip")
    with zipfile.ZipFile(set_zip, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for fn in [*TOWNHOUSE, "132_door_barricade_street.stl"]:
            zf.write(os.path.join(OUT_DIR, fn), arcname=fn)
    print(f"Packaged 4 Fortified Townhouse STLs -> {set_zip} ({os.path.getsize(set_zip) / 1e6:.2f} MB)")

    from build_kit_zips import build_master_zips
    build_master_zips()


def main():
    """Sculpt any floors named on the command line (all by default), check the stack and repack."""
    import trimesh

    from townhouse_sculpt import TOWNHOUSE as FLOORS, make
    wanted = [a for a in sys.argv[1:] if a.isdigit()]
    for fn, build in FLOORS:
        if "--pack" not in sys.argv and (not wanted or fn.split("_")[0] in wanted):
            make(fn, build)

    def load(fn, z):
        t = trimesh.load(os.path.join(OUT_DIR, fn))
        t.merge_vertices()
        return md.Manifold(md.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32))).translate([0, 0, z])
    s1, s2, s3 = (load(fn, z) for fn, z in zip(TOWNHOUSE, (0, H_FLOOR1, H_FLOOR1+H_FLOOR2)))
    over = (s1 ^ s2).volume(), (s2 ^ s3).volume()
    print(f"Overlap between floors: {over[0]:.3f} and {over[1]:.3f} mm3")
    if max(over) > .01:
        raise SystemExit("The floors collide")
    pack()


if __name__ == "__main__":
    main()
