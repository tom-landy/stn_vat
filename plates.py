"""Bed plates for the scatter set: several pieces nested on one 256 mm bed, saved as 3MF.

    python3 plates.py             pack and write the plates
    python3 plates.py --slice     also slice each one with PrusaSlicer, supports off

Sized for the Elegoo Centauri Carbon. Nothing sits within 10 mm of the edge of the bed, which also
clears the strip its slicer profile blocks off at the front right (246-256 x 0-20 mm). Every piece
stays its own object, so any of them can be moved, copied or deleted in the slicer.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import zipfile
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor

import numpy as np
import trimesh
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage, signal

from generate_trench_kit import OUT_DIR
from scatter import SCATTER

BED, EDGE, GAP = 256, 10, 3.0
FOLDER = os.path.join(OUT_DIR, "plates")
ORGAN = "40_objective_war_organ"
# Pieces that belong together on the table and take a similar time to print.
PLATES = {
    "scatter_plate_1_no_mans_land": ("Wire, craters and obstacles", [9, 10, 34, 35, 8, 141]),
    "scatter_plate_2_supply_lines": ("Stores and support", [11, 13, 135, 136, 138, 134]),
    "scatter_plate_3_faith_and_ruin": ("Graves, shrines and wreckage", [12, 14, 139, 140, 142, 37, 143]),
    "scatter_plate_4_strongpoints": ("Dugout, sump and objectives", [39, 38, 36, 137, 40]),
}


def load(n):
    name = ORGAN if n == 40 else SCATTER[n][0]
    mesh = trimesh.load(os.path.join(OUT_DIR, name+".stl"))
    mesh.apply_translation([*-mesh.bounds.mean(0)[:2], -mesh.bounds[0, 2]])
    return name, mesh


def shadow(mesh, turn):
    """Outline seen from above, as a 1 mm bitmap with its lower corner."""
    a = np.radians(turn)
    p = mesh.vertices[:, :2] @ np.array([[np.cos(a), np.sin(a)], [-np.sin(a), np.cos(a)]])
    lo = np.floor(p.min(0))-1
    n = np.ceil(p.max(0)-lo).astype(int)+2
    pic = Image.new("1", tuple(n*2))
    pen = ImageDraw.Draw(pic)
    for t in ((p-lo)*2)[mesh.faces]:
        pen.polygon([tuple(q) for q in t], fill=1)
    ink = np.asarray(pic).T.reshape(n[0], 2, n[1], 2).any((1, 3))
    return ink, lo


def nest(meshes):
    """Largest first, each in the turn and place that keeps the plate most compact."""
    size = BED-2*EDGE
    taken = np.zeros((size, size), bool)
    reach = np.hypot(*np.ogrid[-3:4, -3:4]) <= GAP
    where = {}
    for n in sorted(meshes, key=lambda n: -np.prod(meshes[n].extents[:2])):
        best = None
        blocked = ndimage.binary_dilation(taken, reach)
        for turn in range(0, 360, 15):
            ink, lo = shadow(meshes[n], turn)
            if (np.array(ink.shape) > size).any():
                continue
            hit = signal.fftconvolve(blocked.astype(np.float32), ink[::-1, ::-1].astype(np.float32), "valid") > .5
            free = np.argwhere(~hit)
            if len(free):
                far = free+ink.shape
                cost = np.maximum(far[:, 0], far[:, 1])*3+far.sum(1)+free.sum(1)*.3
                i = cost.argmin()
                if best is None or cost[i] < best[0]:
                    best = cost[i], turn, free[i], ink, lo
        if best is None:
            return None, n
        _, turn, at, ink, lo = best
        taken[at[0]:at[0]+ink.shape[0], at[1]:at[1]+ink.shape[1]] |= ink
        where[n] = turn, at-lo+EDGE
    used = np.argwhere(taken)
    shift = (size-1-used.max(0)-used.min(0))//2
    return {n: (t, at+shift) for n, (t, at) in where.items()}, taken.mean()


def write_3mf(path, title, parts):
    """parts: (name, mesh, turn, x, y). One object each, placed by its build item."""
    objects, items = [], []
    for i, (name, mesh, turn, x, y) in enumerate(parts, 1):
        v = "".join(f'<vertex x="{a:.3f}" y="{b:.3f}" z="{c:.3f}"/>' for a, b, c in mesh.vertices)
        t = "".join(f'<triangle v1="{a}" v2="{b}" v3="{c}"/>' for a, b, c in mesh.faces)
        objects.append(f'<object id="{i}" name="{name}" type="model"><mesh><vertices>{v}</vertices><triangles>{t}</triangles></mesh></object>')
        c, s = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        items.append(f'<item objectid="{i}" transform="{c:.6f} {s:.6f} 0 {-s:.6f} {c:.6f} 0 0 0 1 {x:.3f} {y:.3f} 0"/>')
    model = ('<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02">'
             f'<metadata name="Title">{title}</metadata><resources>{"".join(objects)}</resources><build>{"".join(items)}</build></model>')
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/></Types>')
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships"><Relationship Target="/3D/3dmodel.model" Id="rel0" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/></Relationships>')
        z.writestr("3D/3dmodel.model", model)


SETTINGS = {"bed-shape": "0x0,256x0,256x256,0x256", "max-print-height": 256, "nozzle-diameter": .4, "filament-diameter": 1.75, "layer-height": .2,
            "first-layer-height": .2, "perimeters": 3, "top-solid-layers": 4, "bottom-solid-layers": 3, "fill-density": "10%", "fill-pattern": "gyroid",
            "temperature": 215, "bed-temperature": 60, "filament-density": 1.24, "skirts": 1, "skirt-distance": 3, "perimeter-speed": 150, "external-perimeter-speed": 100,
            "small-perimeter-speed": 60, "infill-speed": 200, "solid-infill-speed": 180, "top-solid-infill-speed": 120, "travel-speed": 400, "bridge-speed": 40,
            "gap-fill-speed": 80, "first-layer-speed": 50, "default-acceleration": 6000, "machine-max-acceleration-extruding": "10000", "machine-max-acceleration-travel": "10000",
            "machine-max-acceleration-x": "10000", "machine-max-acceleration-y": "10000", "machine-max-feedrate-x": "500", "machine-max-feedrate-y": "500",
            "slowdown-below-layer-time": 8, "gcode-flavor": "marlin2"}


def slice_file(path, centre=False):
    """Slice with supports off. Returns hours, grams and anything the slicer complained about."""
    with tempfile.TemporaryDirectory() as tmp:
        out = os.path.join(tmp, "a.gcode")
        args = ["prusa-slicer", "--export-gcode", path, "--output", out]+([] if centre else ["--dont-arrange"])
        for k, v in SETTINGS.items():
            args += [f"--{k}", str(v)]
        run = subprocess.run(args, capture_output=True, text=True)
        text = open(out).read()
    d = dict(zip("dhms", (0, 0, 0, 0)))
    d.update({u: int(n) for n, u in re.findall(r"(\d+)([dhms])", re.search(r"estimated printing time \(normal mode\) = (.*)", text)[1])})
    xy = np.array(re.findall(r"^G1 X([\d.-]+) Y([\d.-]+).* E[\d.]", text, re.M), float)
    said = run.stdout+run.stderr
    notes = [l.strip() for l in said[said.find("stability issues"):].splitlines()[1:] if l.strip() and "=>" not in l and "enabling supports" not in l and "exported" not in l][:12] if "stability issues" in said else []
    return dict(hours=round(d["d"]*24+d["h"]+d["m"]/60, 1), grams=round(float(re.search(r"filament used \[g\] = ([\d.]+)", text)[1])),
                layers=text.count(";LAYER_CHANGE"), box=[xy.min(0).tolist(), xy.max(0).tolist()], notes=notes)


def pack(fname):
    title, numbers = PLATES[fname]
    loaded = {n: load(n) for n in numbers}
    where, fill = nest({n: m for n, (_, m) in loaded.items()})
    if where is None:
        raise SystemExit(f"{fname}: no room for {fill}")
    path = os.path.join(FOLDER, fname+".3mf")
    write_3mf(path, title, [(*loaded[n], where[n][0], *where[n][1]) for n in numbers])
    print(f"{fname}: {len(numbers)} pieces, {fill:.0%} of the bed, {os.path.getsize(path)/2**20:.1f} MB", flush=True)
    return dict(title=title, pieces=numbers, places={n: [int(t), *map(float, at)] for n, (t, at) in where.items()}, covered=round(float(fill), 2))


def bed(job):
    """One plate drawn on its bed, with the blocked-off corner marked."""
    from audit_and_render import render_smooth
    parts = [trimesh.creation.box((BED, BED, 3), trimesh.transformations.translation_matrix((BED/2, BED/2, -1.5)))]
    parts.append(trimesh.creation.box((10, 20, 1.2), trimesh.transformations.translation_matrix((251, 10, .6))))
    for n, (turn, x, y) in job[1]["places"].items():
        mesh = load(int(n))[1]
        mesh.apply_transform(trimesh.transformations.translation_matrix((x, y, 0)) @ trimesh.transformations.rotation_matrix(np.radians(turn), (0, 0, 1)))
        parts.append(mesh)
    return render_smooth(trimesh.util.concatenate(parts), -72, 48, img_w=900, img_h=700)


def picture(listed):
    face = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", s)
    with ProcessPoolExecutor(4) as pool:
        beds = list(pool.map(bed, listed.items()))
    sheet = Image.new("RGB", (1800, 1560), (19, 21, 26))
    pen = ImageDraw.Draw(sheet)
    for i, (im, d) in enumerate(zip(beds, listed.values())):
        x, y = 900*(i % 2), 780*(i//2)
        sheet.paste(im.convert("RGB"), (x, y+80))
        pen.text((x+30, y+16), f"Plate {i+1}: {d['title']}", (226, 196, 140), face(26))
        cost = f" · about {d['hours']:.0f} h · {d['grams']} g" if "hours" in d else ""
        pen.text((x+30, y+52), f"{len(d['pieces'])} pieces{cost}", (190, 184, 172), face(19))
    sheet.save(os.path.join(os.path.dirname(OUT_DIR), "previews", "scatter_plates.png"))


def main():
    os.makedirs(FOLDER, exist_ok=True)
    with ProcessPoolExecutor(4) as pool:
        listed = dict(zip(PLATES, pool.map(pack, PLATES)))
    if "--slice" in sys.argv:
        with ThreadPoolExecutor(4) as pool:
            for fname, got in zip(listed, pool.map(lambda f: slice_file(os.path.join(FOLDER, f+".3mf")), listed)):
                listed[fname].update(got)
                print(fname, got, flush=True)
    picture(listed)
    with open(os.path.join(FOLDER, "plates.json"), "w") as f:
        json.dump(listed, f, indent=1)


if __name__ == "__main__":
    main()
