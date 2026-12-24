"""Single-piece buildings that sit directly on a game mat, in millimetres."""
from pathlib import Path
import zipfile

import manifold3d as md

from blackbell import YARD
from blackbell_platform import HALL, PLATFORM
from cinderbrook import FARM
from generate_trench_kit import OUT_DIR, export_stl, extrude_x, union_all
from last_vigil import ABBEY, emblem, facade, lancet, stone


def apse():
    """Rebuild the apse on bare walls, preserving the elevated choir balcony."""
    windows = [(-24,13,42,22),(0,15,48,22),(24,13,42,22)]
    back = facade(2103, [(-54,86),(-36,94),(-14,110),(10,106),(28,86),
                         (46,66),(54,59)], windows, 14).translate([0,33,0])
    wing = facade(2105, [(-28,38),(-14,54),(6,74),(26,88),(40,94)],
                  [(0,14,37,18)], 14).rotate([0,0,90]).translate([-47,0,0])
    stub = facade(2106, [(6,66),(40,66)], thickness=14).rotate([0,0,90]).translate([47,0,0])
    # Return the balcony to the rear wall at 1:2 and continue the lancets
    # through the corbel so the windows still let light through.
    balcony = extrude_x([(28,19),(-2,79),(-2,81.7),(28,81.7)],48,-42)
    for x,w,spring,bottom in windows:
        balcony -= lancet(x,w,spring,bottom,-4,30)
    parts = [back, wing, stub, balcony, stone(-24,.5,81,34,3.8,7.5)]
    for x in [-48,-12,12,46]:
        parts.append(stone(x,41,2,8.5,8,84 if x<20 else 58,1))
    parts.extend(emblem(1,26,79))
    parts.extend([stone(2,20,2,35,18,14), stone(2,20,15,33,17,3)])
    for x,h in [(-11,8.5),(-7,6.2),(14.5,7.8)]:
        parts.append(md.Manifold.cylinder(h,1.7,1.5,20).translate([x,15,17]))
    return union_all(parts)


def on_bed(solid):
    # A single plane through all the wall feet and fittings gives a flat
    # first layer. Only loose chips of rubble may be discarded.
    base = 3.22
    cut = solid.trim_by_plane([0,0,1],base).translate([0,0,-base])
    body, *chips = sorted(cut.decompose(), key=lambda part: -part.volume())
    if any(abs(part.volume()) > 80 for part in chips):
        raise ValueError("Detached building detail")
    return body


def main():
    root = Path(OUT_DIR)
    output = root / "floorless"
    output.mkdir(exist_ok=True)
    variants = {}
    buildings = [("21_centerpiece_ruined_chapel_apse.stl", apse), *ABBEY, *FARM, *YARD, *HALL]
    for name, build in buildings:
        solid = build() if build is apse else build(floorless=True)
        target = output / name.replace(".stl", "_floorless.stl")
        print(export_stl(on_bed(solid), str(target)), flush=True)
        variants[name] = target

    def archive(filename, names):
        with zipfile.ZipFile(output / filename, "w", zipfile.ZIP_DEFLATED) as bundle:
            for name in names:
                path = variants.get(name, root / name)
                bundle.write(path, path.name)

    archive("last_vigil_abbey.zip", [name for name, _ in ABBEY])
    archive("cinderbrook_farm.zip", [name for name, _ in FARM])
    archive("blackbell_junction.zip", [name for name, _ in YARD + PLATFORM])
    archive("blackbell_platform.zip", [name for name, _ in PLATFORM])
    archive("buildings.zip", variants)
    archive("terrain_kit.zip", sorted(p.name for p in root.glob("*.stl") if "_deep_" not in p.name))


if __name__ == "__main__":
    main()
