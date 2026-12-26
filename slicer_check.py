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
            yield (*map(float, rim[far.argmax()]), float(far.max()), part)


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
            reaching += [(*np.round((x, y, z, far), 1).tolist(),) for x, y, far, _ in _reaches(here, below, layer, line, limit)]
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
            spots += [(x, y, float(z)) for x, y, *_ in _reaches(here, layers[4], .2, line, limit)]
    apart = []
    for s in spots:
        if all(math.hypot(s[0]-t[0], s[1]-t[1]) > .5 or s[2]-t[2] > 1.2 for t in apart):
            apart.append(s)
    return apart


def profiles(body, limit=5.5):
    """The same, at exactly the layers of the usual profiles."""
    return [tuple(s[:3]) for h in (.2, .16, .12, .24, .28) for kind in floating(body, h, limit=limit) for s in kind]


# ---------------------------------------------------------------- mending
def _starts(body, layer, line=LINE, first=.2, limit=5.5):
    """Floating starts with their outlines, and long reaches as a bare point: (z, x, y, outline, what to
    stand on the bed if nothing is below)."""
    below, spots = None, []
    for z in [first/2, *np.arange(first+layer/2, body.bounding_box()[5], layer)]:
        here = _layer(body, z, line)
        if below is not None:
            spots += [(float(z), *_middle(p), np.concatenate(p.to_polygons()), p) for p in here.decompose() if _start(p, below, line)]
            spots += [(float(z), x, y, None, p.offset(.6, MITRE) ^ here) for x, y, _, p in _reaches(here, below, layer, line, limit)]
        below = here
    return spots


def _wedge(body, spot, reach, thick):
    """Bracket from a floating start down to the nearest solid material, never flatter than 45 degrees."""
    z, x, y, rim = spot[:4]
    at = np.array([x, y])
    if rim is None or np.hypot(*(rim-at).T).max() < .4:
        rim = at+thick*.55*np.array([(math.cos(a), math.sin(a)) for a in np.linspace(0, 2*math.pi, 9)[:-1]])
    near = body ^ md.Manifold.cube([2*reach, 2*reach, reach+1]).translate([x-reach, y-reach, z-reach-1])
    for drop in np.arange(.3, reach, .3):
        if z-drop < .15:
            break
        solid = near.slice(float(z-drop)).offset(-thick*.5, MITRE)
        if solid.is_empty():
            continue
        pts = np.concatenate([p+(np.roll(p, -1, 0)-p)*t for p in solid.to_polygons() for t in np.linspace(0, 1, 9)[:-1]])
        dot = md.CrossSection.circle(.02, 8).translate((x, y))
        if not (dot ^ solid).is_empty():
            pts = np.vstack([pts, at])
        far = np.sqrt(((pts[:, None]-rim[None])**2).sum(2)).max(1)
        if far.min() > .97*drop+.1:
            continue
        foot = pts[far.argmin()]
        ring = foot+thick*.45*np.array([(math.cos(a), math.sin(a)) for a in np.linspace(0, 2*math.pi, 9)[:-1]])
        cloud = [(*q, h) for q in rim for h in (z-.05, z+.35)]+[(*q, h) for q in ring for h in (z-drop-.5, z-drop)]
        return md.Manifold.hull_points(np.array(cloud, np.float64))
    return None


def _under(body, spot, reach, thick):
    """Whatever it takes to carry one spot: a wedge, a row of them, or solid down to the bed."""
    z, x, y, rim, part = spot
    one = _wedge(body, spot, reach, thick)
    if one:
        return [one]
    if rim is not None and np.ptp(rim, 0).max() > 3:
        side = np.concatenate([rim+(np.roll(rim, -1, 0)-rim)*t for t in np.linspace(0, 1, 9)[:-1]])
        row = []
        for q in side:
            if all(np.hypot(*(q-o)) > 3.5 for o in row):
                row.append(q)
        row.sort(key=lambda q: q[np.ptp(rim, 0).argmax()])
        row = [(q, w) for q, w in ((q, _wedge(body, (z, *q, None), reach, thick)) for q in row) if w]
        if row:     # neighbours run together into one fillet
            deep = [w.bounding_box()[5]-w.bounding_box()[2] for _, w in row]
            return [w for _, w in row]+[md.Manifold.batch_hull([row[i][1], row[i+1][1]]) for i in range(len(row)-1)
                                        if np.hypot(*(row[i][0]-row[i+1][0])) < 7 and max(deep[i:i+2]) < 4]
    if z < 8 and (body ^ md.Manifold.extrude(part, z-.3)).volume() < .2*part.area()*z:
        return [md.Manifold.extrude(part, z+.1)]
    # A flat span over an opening: brackets as far in from each side as 45 degrees allows.
    side = np.concatenate([p+(np.roll(p, -1, 0)-p)*t for p in part.to_polygons() for t in np.linspace(0, 1, 13)[:-1]])
    side = side[np.argsort(np.hypot(*(side-[x, y]).T))]
    tried, row = [], []
    for q in side:
        if len(row) == 2 or len(tried) == 60:
            break
        if all(np.hypot(*(q-o)) > .5 for o in tried) and all(np.hypot(*(q-o)) > 5 for o, _ in row):
            tried.append(q)
            w = _wedge(body, (z, *q, None), reach, thick)
            if w:
                row.append((q, w))
    return [w for _, w in row]


def _trim(body, spot, most=1.6):
    """Last resort: the hanging tip, up to where it joins something held, to be cut away."""
    z, tip = spot[0], spot[4]
    for up in np.arange(.1, most, .1):
        now = [p for p in body.slice(z+up).decompose() if not (p ^ tip).is_empty()]
        if len(now) != 1 or now[0].area() > 30:
            return md.Manifold.extrude(tip.offset(.3, MITRE), up+.5).translate((0, 0, z-.2)) if now else None
        tip = now[0]


def mend(body, rounds=8, thick=.9, reach=16, heights=(.2, .16, .12, .24, .28), say=None, side=None):
    """Prop every floating start, checking all the usual layer heights. No prop reaches past
    x = +-side, for pieces that push into an opening. Returns (body, props, spots left)."""
    drop = body.bounding_box()[2]
    body = body.translate((0, 0, -drop))
    count, left = 0, {}
    for layer in (*heights, *heights):
        for turn in range(rounds):
            stuck, props, tips = [], [], []
            for s in _starts(body, layer):
                got = _under(body, s, reach, thick)
                if side:
                    got = [g.trim_by_plane((1, 0, 0), -side).trim_by_plane((-1, 0, 0), -side) for g in got]
                props += got
                tip = None if got or s[3] is None else _trim(body, s)
                if tip:
                    tips.append(tip)
                elif not got:
                    stuck.append(tuple(round(v, 1) for v in s[:3]))
            if not props and not tips:
                break
            count += len(props)+len(tips)
            body = md.Manifold.batch_boolean([md.Manifold.batch_boolean([body, *tips], md.OpType.Subtract), *props], md.OpType.Add)
        left[layer] = stuck
        if say:
            say(layer, count, stuck)
        if layer == heights[-1] and count == 0:
            break
    return body.translate((0, 0, drop)), count, [s for spots in left.values() for s in spots]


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
