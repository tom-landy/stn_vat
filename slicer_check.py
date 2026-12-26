"""The "floating regions" test from ElegooSlicer and OrcaSlicer, so models can be checked before release.

    python3 slicer_check.py 38 39 134          chosen pieces at 0.2 mm layers
    python3 slicer_check.py --layer 0.16       every STL at another layer height

Follows TreeSupport::detect_overhangs: each layer loses whatever is thinner than one line, then any
part that touches nothing in the layer below is floating. A 6 mm cantilever is the other warning.
"""
import argparse
import glob
import math
import os
from concurrent.futures import ProcessPoolExecutor

import manifold3d as md
import numpy as np

LINE = .42
MITRE = md.JoinType.Miter


def manifold(file):
    raw = np.fromfile(file, np.uint8, offset=84).reshape(-1, 50)[:, 12:48].copy().view("<f4").reshape(-1, 3)
    v, i = np.unique(raw, axis=0, return_inverse=True)
    return md.Manifold(md.Mesh(v.astype(np.float32), i.reshape(-1, 3).astype(np.uint32)))


def _start(part, below, line):
    """The slicer's own question: does this part of a layer rest on anything?"""
    return (part.offset(.1*line, MITRE) ^ below).is_empty() and not part.offset(-.1*line, MITRE).is_empty()


def _middle(part):
    x0, y0, x1, y1 = part.bounds()
    return (x0+x1)/2, (y0+y1)/2


def _reaches(here, below, layer, line, limit):
    """Overhanging parts that run further than limit from where they are held: (x, y, mm)."""
    step = layer/math.tan(math.radians(31))
    held = below.offset(step, MITRE)
    wide = held.offset(max(line-step, 0)+.1, MITRE)
    for part in (here-held).decompose():
        x0, y0, x1, y1 = part.bounds()
        if math.hypot(x1-x0, y1-y0) < limit:
            continue
        near = (part ^ wide).to_polygons()
        if not near:
            continue
        near = np.concatenate([p+(np.roll(p, -1, 0)-p)*t for p in near for t in (0, .25, .5, .75)])
        rim = part.to_polygons()[0]
        far = np.sqrt(((rim[:, None]-near[None])**2).sum(2).min(1))
        if far.max() > limit:
            yield (*map(float, rim[far.argmax()]), float(far.max()))


def _layer(body, z, line):
    cut = body.slice(float(z))
    return cut ^ cut.offset(-line/2, MITRE).offset(line, MITRE)


def floating(body, layer=.2, line=LINE, first=.2, limit=6):
    """What the slicer would report: floating starts (x, y, z, mm2) and long reaches (x, y, z, mm)."""
    top = body.bounding_box()[5]
    found, reaching, below = [], [], None
    for z in [first/2, *np.arange(first+layer/2, top, layer)]:
        here = _layer(body, z, line)
        if below is not None:
            found += [(*np.round((*_middle(p), z, p.area()), 2).tolist(),) for p in here.decompose() if _start(p, below, line)]
            reaching += [(*np.round((x, y, z, far), 1).tolist(),) for x, y, far in _reaches(here, below, layer, line, limit)]
        below = here
    return found, reaching


def anywhere(body, line=LINE, step=.05, limit=4.5):
    """Stricter, for the generators: spots (x, y, z) that would float wherever the layers happen to
    fall and whether they are 0.1, 0.2 or 0.3 mm thick, plus reaches with some margin."""
    layers, spots = [], []
    for i, z in enumerate(np.arange(step/2, body.bounding_box()[5], step)):
        here = _layer(body, z, line)
        layers = [here, *layers[:6]]
        if len(layers) < 7:
            continue
        for part in here.decompose():
            if any(_start(part, layers[n], line) for n in (2, 4, 6)):
                spots.append((*_middle(part), float(z)))
        if i % 2 == 0:
            spots += [(x, y, float(z)) for x, y, _ in _reaches(here, layers[4], .2, line, limit)]
    apart = []
    for s in spots:
        if all(math.hypot(s[0]-t[0], s[1]-t[1]) > .5 or s[2]-t[2] > 1.2 for t in apart):
            apart.append(s)
    return apart


def profiles(body, limit=5.5):
    """The same, at exactly the layers of the usual profiles."""
    return [tuple(s[:3]) for h in (.2, .16, .12, .24, .28) for kind in floating(body, h, limit=limit) for s in kind]


def check(job):
    file, layer = job
    loose, reach = floating(manifold(file), layer)
    return os.path.basename(file), loose, reach


def main():
    a = argparse.ArgumentParser()
    a.add_argument("pieces", nargs="*")
    a.add_argument("--layer", type=float, default=.2)
    a = a.parse_args()
    files = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "stl", "[0-9]*.stl")))
    if a.pieces:
        files = [f for f in files if os.path.basename(f).split("_")[0].lstrip("0") in {p.lstrip("0") for p in a.pieces}]
    with ProcessPoolExecutor(4) as pool:
        for name, loose, reach in pool.map(check, [(f, a.layer) for f in files]):
            print(f"[{'!!' if loose or reach else 'OK'}] {name}", f"floating {loose[:12]}{' ...' if len(loose) > 12 else ''}" if loose else "", f"cantilever {reach[:6]}" if reach else "", flush=True)


if __name__ == "__main__":
    main()
