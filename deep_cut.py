#!/usr/bin/env python3
"""The Deep Cut (94-111, 124-126): narrow drop-in trenches for boards built from 50 mm foam.

Cut foam into multiples of 60 mm and leave 60 mm lanes between the blocks. Each lane
piece fills one or more 60 mm cells with a floor and both walls, 50 mm deep, so its
rim sits level with the foam. Loose parapets then straddle the seam and hide it.
Nothing carries a faction's badge.

Lane pieces stand in the first quadrant with the way in at x = 0. A wall is dressed in
its own frame: u runs along it, the face is y = 0 and the lane is at -y. Millimetres.
"""
import numpy as np
import manifold3d as md

from iron_knell import V, boot, candle, plank, run, shell, skull
from iron_knell_warband import rifle
from sculpt import (
    F, Clay, Shape, _each, ball, blend, block, curve, lathe, lettering, noise, outline, ring, rod, slab, smin,
    smoothstep, wire,
)

CELL, WALL, DECK, RIM = 60.0, 5.0, 6.0, 50.0
STEP = .24
SANS = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


# --- plan ------------------------------------------------------------------

def rect(x0, y0, x1, y1):
    cx, cy, hx, hy = (x0+x1)/2, (y0+y1)/2, (x1-x0)/2, (y1-y0)/2

    def fn(x, y):
        a, b = np.abs(x-F(cx))-F(hx), np.abs(y-F(cy))-F(hy)
        return np.sqrt(np.maximum(a, 0)**2+np.maximum(b, 0)**2)+np.minimum(np.maximum(a, b), 0)
    return fn


def disc(cx, cy, r):
    return lambda x, y: np.sqrt((x-F(cx))**2+(y-F(cy))**2)-F(r)


def union(*fields):
    def fn(x, y):
        d = fields[0](x, y)
        for f in fields[1:]:
            d = np.minimum(d, f(x, y))
        return d
    return fn


class Wall:
    """Places shapes modelled against a wall facing -y. turn 0 is a north wall, 180 a south wall."""
    def __init__(self, clay, x, y, turn, length):
        self.clay, self.spot, self.turn, self.length = clay, (x, y), turn, length

    def put(self, *shapes, k=0.0):
        self.clay.add([s.rot(z=self.turn).at(*self.spot) for s in _each(shapes)], k=k)
        return self

    def cut(self, *shapes):
        self.clay.cut([s.rot(z=self.turn).at(*self.spot) for s in _each(shapes)])
        return self

    def recess(self, *shapes):
        self.clay.recess([s.rot(z=self.turn).at(*self.spot) for s in _each(shapes)])
        return self


# --- wall skins ------------------------------------------------------------

def skin(u0, u1, z0, z1, relief, back=1.8, most=3.0):
    """Sheet on the wall face standing relief(u, z) mm proud of it."""
    def fn(x, y, z):
        d = np.maximum((-y-relief(x, z))*F(.72), y-F(back))
        return np.maximum(d, np.maximum(np.maximum(F(u0)-x, x-F(u1)), np.maximum(F(z0)-z, z-F(z1))))
    return Shape(fn, [u0, -most, z0], [u1, back, z1])


def wattle(u0, u1, z0, z1, seed):
    """Hurdle of split hazel woven round thin stakes."""
    pitch, gap = 2.35, (u1-u0)/max(2, round((u1-u0)/7.4))

    def fn(x, y, z):
        row = np.floor(z/F(pitch))
        best = None
        for r in (row-1, row, row+1):
            h = np.sin(r*F(12.9898)+F(seed))*F(43758.5)
            h = h-np.floor(h)
            sway = F(.32)*noise(x, r*F(3.7), F(seed), 13, 1, seed)
            thick = F(1.0)+F(.3)*h+F(.2)*noise(x*F(.3), r*F(5.1), F(0), 2.0, 1, seed+1)
            swing = F(.72)*np.cos(F(np.pi)*((x-F(u0))/F(gap)+r))
            q = np.sqrt((y+F(.15)+swing)**2+(z-(r+F(.5))*F(pitch)-sway)**2)-thick
            best = q if best is None else np.minimum(best, q)
        best = best+F(.09)*np.abs(np.sin(x*F(.9)+F(4)*noise(x, y, z, .9, 1, seed+2)))
        return np.maximum(best*F(.8), np.maximum(np.maximum(F(u0)-x, x-F(u1)), np.maximum(F(z0)-z, z-F(z1))))
    rng = np.random.default_rng(seed)
    parts = [Shape(fn, [u0, -3.3, z0], [u1, 1.8, z1])]
    for i in np.arange(gap, u1-u0-1, gap):
        parts.append(rod((u0+i, -.1, z0-1), (u0+i+rng.uniform(-.4, .4), -.2, z1-.4), 1.1, .95).rough(.14, .8, seed))
    for _ in range(max(1, int((u1-u0)/12))):       # cut ends springing out of the weave
        x, z = rng.uniform(u0+3, u1-4), rng.uniform(z0+5, z1-6)
        parts.append(rod((x, -.8, z), (x+rng.choice([-1, 1])*rng.uniform(1.8, 3), -2.7, z+rng.uniform(1.6, 2.8)), .75, .5))
    return parts


def iron(u0, u1, z0, z1, seed):
    """Two lapped courses of corrugated sheet, dented, bolted and rusting through."""
    rng = np.random.default_rng(seed)
    lap, a, tilt = z0+(z1-z0)*rng.uniform(.48, .58), rng.uniform(0, 6), rng.uniform(-.02, .02)
    dents = [(rng.uniform(u0+4, u1-4), z0+(z1-z0)*rng.uniform(.15, .85), rng.uniform(2.2, 4.2)) for _ in range(3)]

    def sheet(proud, phase, lean):
        def h(u, z):
            v = u-F(lean)*z
            r = F(proud)+F(.95)*np.sin(v*F(2*np.pi/4.3)+F(phase))+F(.35)*noise(u, z, F(seed), 11, 1, seed)
            for x, y, s in dents:
                q = ((u-F(x))**2+(z-F(y))**2)/F(s*s)
                r = r-F(1.2)*np.exp(-q)
            return r+F(.12)*noise(u, z, F(3), .7, 2, seed+5)
        return h
    edge = lambda u: F(lap)+F(.5)*noise(u, F(0), F(seed), 4, 2, seed+7)
    low, high = sheet(1.35, a, tilt), sheet(.35, a+.6, -tilt)
    holes = noise
    body = skin(u0, u1, z0, z1, lambda u, z: np.where(z < edge(u), low(u, z), high(u, z)), most=3.4)

    def rust(u, z):
        eat = F(.62)-F(.42)*np.exp(-np.abs(z-F(z0+3))/F(5))-F(.2)*np.exp(-np.abs(z-F(lap))/F(2.5))
        return holes(u, z, F(9), 3.6, 3, seed+9) > eat
    body = body.carve(lambda x, y, z: F(-1.3)*rust(x, z), .1)
    bolts = []
    for z in (lap-1.8, z1-4.5) if z1-z0 > 14 else ():
        for u in np.arange(u0+3.5, u1-2, 8.6):
            bolts.append(lathe([(1.15, 0), (1.15, .35), (.7, .5), (.7, 1.0), (0, 1.15)]).rot(x=90).at(u, -(2.0 if z < lap else 1.0), z))
    return [body, bolts]


def boards(u0, u1, z0, z1, seed, pitch=7.4):
    """Rough planking with saw grain, knots, split ends and nails."""
    rng = np.random.default_rng(seed)
    n = int(np.ceil((z1-z0)/pitch))+1
    out = np.array([rng.uniform(.3, 1.25) for _ in range(n)], F)
    tilt = np.array([rng.uniform(-.012, .012) for _ in range(n)], F)
    a, b = np.array([rng.uniform(0, 1.4) for _ in range(n)], F), np.array([rng.uniform(0, 1.4) for _ in range(n)], F)
    mid = F((u0+u1)/2)
    knots = [(rng.uniform(u0+3, u1-3), z0+pitch*(rng.integers(0, n-1)+rng.uniform(.3, .7))) for _ in range(int((u1-u0)/9)+1)]

    def h(u, z):
        i = np.clip(np.floor((z-F(z0))/F(pitch)), 0, n-1).astype(int)
        v = (z-F(z0))-i*F(pitch)-(u-mid)*tilt[i]
        warp = F(0)
        for x, y in knots:
            q = np.exp(-(((u-F(x))/F(3.2))**2+((z-F(y))/F(1.5))**2))
            warp = warp+q*F(1.5)
        grain = noise(u*F(.07), z+warp, i*F(5.7), .62, 2, seed)
        r = out[i]-F(.34)*np.maximum(grain, F(-.2))-F(.22)*(noise(u*F(.05), z*F(1.4), i*F(3.1), .8, 1, seed+3) > .55)
        for x, y in knots:
            q = np.sqrt((u-F(x))**2+(z-F(y))**2*F(1.7))
            r = r+F(.35)*(q < .75)-F(.35)*((q > .75) & (q < 1.15))
        seam = np.minimum(v, F(pitch)-v)
        r = r-F(1.7)*smoothstep(.62, .3, seam+F(.18)*noise(u, z, F(1), 2.4, 1, seed+4))
        frayed = np.minimum(u-F(u0)-a[i], F(u1)-b[i]-u)+F(.5)*noise(u*F(.2), z, F(2), .7, 1, seed+6)
        return r-F(1.6)*(frayed < 0)
    nails = [ball(.55).at(u, -out[i]+.1, z0+pitch*(i+q)) for i in range(n) if z0+pitch*(i+.7) < z1 for u in (u0+3.6, u1-3.6) for q in (.3, .7)]
    return [skin(u0, u1, z0, z1, h, most=2.4), nails]


def bag(l, w, h, seed, end=False):
    """Filled sack lying along x: coarse weave, a stitched seam and creases at the choke."""
    rng = np.random.default_rng(seed)
    sag, tie = rng.uniform(.1, .5), rng.choice([-1, 1])

    def fn(x, y, z):
        weave = F(.13)*np.sin(x*F(4.7))*np.sin((y+z)*F(4.7))
        near = smoothstep(l*.24, l*.5, x*F(tie))
        crease = F(.34)*near*np.cos(F(7)*np.arctan2(z-F(h/2), y))
        seam = F(.3)*(np.abs(z-F(h*.5)-F(.25)*np.sin(x*F(.6)+F(seed))) < .27)*(1-near)
        return weave+crease+seam+F(.5)*noise(x, y, z, 3.6, 2, seed)-F(sag)*np.cos(x*F(2*np.pi/l))*(z > h*.5)
    body = block(l, w, h, min(w, h)*.47).carve(fn, 1.0)
    neck = lathe([(.5, 0), (1.3, .5), (1.05, 1.1), (1.7, 2.1), (1.2, 2.3), (0, 2.2)]).rot(y=90*tie).at(tie*(l*.5-.7), 0, h*.5)
    return blend(.45, body, neck) if end else body


def bags(u0, u1, z0, z1, seed, bulge=2.7, skip=()):
    """Sandbag revetment, headers and stretchers, battered slightly into the wall."""
    rng = np.random.default_rng(seed)
    parts, high, rows = [], 4.75, int(round((z1-z0)/4.75))
    high = (z1-z0)/rows
    for r in range(rows):
        x = u0-(6 if r % 2 else 0)+rng.uniform(-.8, .8)
        while x < u1:
            header = rng.random() < .1
            l = 6.6 if header else rng.uniform(11, 12.6)
            if x+l > u0+1 and x < u1-1 and (r, int((x-u0)//12)) not in skip:
                b = bag(l+.8 if not header else 8.5, 7.0 if not header else 6.9, high+.35, int(rng.integers(1e6)), header)
                b = b.rot(z=90 if rng.random() < .5 else -90) if header else b.rot(z=rng.uniform(-3, 3))
                parts.append(b.rot(y=rng.uniform(-2, 2)).at(x+l/2, 3.55-bulge+rng.uniform(-.35, .35)+.018*r*high, z0+r*high-.3))
            x += l
    lo, hi = np.array([u0, -3.2, z0]), np.array([u1, 2.2, z1])
    trim = Shape(lambda x, y, z: np.maximum(np.maximum(np.maximum(F(lo[0])-x, x-F(hi[0])), y-F(hi[1])), np.maximum(F(lo[2])-z, z-F(hi[2]))), lo-[0, 2, 0], hi)
    return [earth(u0, u1, z0, z1, seed, .1)]+[b & trim for b in parts]


def earth(u0, u1, z0, z1, seed, proud=.5):
    """Cut clay with spade marks, flints and roots."""
    rng = np.random.default_rng(seed+50)

    def h(u, z):
        spade = F(.55)*np.abs(np.sin(u*F(.52)+F(1.6)*noise(u, z, F(4), 9, 1, seed)))
        return F(proud)+spade+F(.9)*noise(u, z, F(seed), 7, 3, seed)-F(.25)
    parts = [skin(u0, u1, z0, z1, h, most=3.2)]
    for _ in range(int((u1-u0)*(z1-z0)/75)):
        s = rng.uniform(1.2, 2.8)
        parts.append(ball(s, 1.5, s*.75).rough(.3, 1.3, int(rng.integers(999))).rot(y=rng.uniform(-30, 30)).at(rng.uniform(u0+2, u1-2), -.1, rng.uniform(z0+3, z1-3)))
    for _ in range(int((u1-u0)/14)):
        u, z = rng.uniform(u0+4, u1-4), z1-rng.uniform(0, 6)
        path = [(u, -.9, z)]
        for _ in range(4):
            path.append((path[-1][0]+rng.uniform(-2.8, 2.8), -.9-rng.uniform(0, .7), path[-1][2]-rng.uniform(2.5, 4.5)))
        parts.append(wire(curve(path, 14), list(np.linspace(.75, .38, len(curve(path, 14))))))
    return parts


SKINS = dict(wattle=wattle, iron=iron, boards=boards, bags=bags, earth=earth)


# --- carpentry -------------------------------------------------------------

def log(length, r, seed, bark=.34):
    """Unbarked pole along +z with ridges, knots and a cut end."""
    rng = np.random.default_rng(seed)
    bow, turn = rng.uniform(-.5, .5), rng.uniform(0, 6)

    def fn(x, y, z):
        q = x-F(bow)*np.sin(z*F(np.pi/length))
        d = np.sqrt(q*q+y*y)
        t = np.arctan2(y, q)
        ridge = np.abs(np.sin(t*F(5)+F(turn)+F(2.2)*noise(q, y, z*F(.16), 1.6, 2, seed)))
        side = d-F(r)-F(bark)*(ridge-F(.5))-F(.25)*noise(q, y, z, 5, 1, seed+1)
        rings = F(.12)*np.sin(d*F(7))
        return np.maximum(side*F(.85), np.maximum(-z, z-F(length)+rings))
    parts = [Shape(fn, [-r-1, -r-1, 0], [r+1, r+1, length+.1])]
    for _ in range(max(1, int(length/16))):
        a, z = rng.uniform(np.pi, 2*np.pi), rng.uniform(length*.15, length*.85)
        parts.append(lathe([(.95, 0), (.85, .5), (.5, .55), (.4, .25), (0, .25)]).along((np.cos(a), np.sin(a), .35)).at(r*.86*np.cos(a), r*.86*np.sin(a), z))
    return blend(.3, *parts)


def beam(length, w, t, seed):
    """Squared, adzed timber along +z."""
    def cutmarks(x, y, z):
        return F(.16)*np.sin(z*F(.9)+F(3)*noise(x, y, z, 4, 1, seed))-F(.3)*np.maximum(noise(x, y, z*F(.08), .7, 2, seed), 0)
    return block(w, t, length, .4).carve(cutmarks, .4)


def lashing(r, turns=4, pitch=.95):
    """Rope wound round a post standing on z."""
    return [ring(r, .55).rot(x=5*(-1)**i).at(z=i*pitch) for i in range(turns)]


def post(u, seed, r=2.75, top=RIM+2, y=-.1):
    return log(top, r, seed).rot(x=np.random.default_rng(seed).uniform(-.8, .3), y=np.random.default_rng(seed+1).uniform(-1.2, 1.2)).at(u, y, 0)


def waling(u0, u1, z, seed, r=1.75, y=-.6):
    """Horizontal pole along the wall."""
    return log(u1-u0, r, seed).rot(y=90).at(u0, y, z)


def dress(w, u0, u1, bays, seed, posts=True, rail=42.6, low=None, foot=True):
    """Fill a run of wall with bays of revetment between posts.

    A bay is a skin name, or (lower, upper, height) for two materials.
    """
    n = len(bays)
    at = np.linspace(u0, u1, n+1)
    for i, b in enumerate(bays):
        a, z = (at[i]-.2, at[i+1]+.2), seed*31+i*7
        if isinstance(b, tuple):
            w.put(SKINS[b[0]](*a, 2, b[2], z)).put(SKINS[b[1]](*a, b[2]-.4, RIM+1.5, z+3))
        else:
            w.put(SKINS[b](*a, 2, RIM+1.5, z))
    if posts:
        for i, u in enumerate(at):
            end = i in (0, n)
            w.put(log(RIM+2, 2.75, seed*13+i, .3).at(u, -.1, 0) if end else post(u, seed*13+i))
    if rail:
        w.put(waling(u0-3, u1+3, rail, seed+900))
        for i, u in enumerate(at[1:-1]):
            w.put([s.at(u, -.2, rail-3.4) for s in lashing(3.0, 3)])
    # Capping timber: a true, flat seat for the parapets.
    w.put(beam(u1-u0+6, 8.4, 3.4, seed+903).rot(x=90).rot(z=90).at(u0-3, 2.3, RIM-1.6))
    if low:
        w.put(waling(u0-3, u1+3, low, seed+901, 1.6))
    if foot:
        rng = np.random.default_rng(seed+77)
        lump = [ball(rng.uniform(3, 6.5), 2.2, rng.uniform(1.6, 3.6)).rough(.4, 2, int(rng.integers(999))).at(u, .4, 4) for u in np.arange(u0+2, u1, 7)]
        w.put(lump, k=1.6)


# --- ground ----------------------------------------------------------------

def mud(clay, region, seed, deep=3.45, level=4.25, wet=.32, bank=2.2, box=None, base=0.0):
    """Churned floor: puddles lie flat, the rest is lumpy and climbs a little at the walls."""
    lo, hi = box or (clay.lo[:2], clay.lo[:2]+(clay.n[:2]-1)*clay.step)

    def height(x, y):
        z0 = F(0)
        big, small = noise(x, y, z0, 13, 2, seed), noise(x, y, z0, 1.9, 2, seed+1)
        h = F(level)+F(.55)*big+F(.32)*small+F(bank)*smoothstep(-4.5, 0, region(x, y))
        pool = noise(x, y, z0, 17, 1, seed+2)
        still = F(deep)+F(.07)*np.sin(np.sqrt((x-F(31))**2+(y-F(9))**2)*F(2.4))
        return h+(still-h)*smoothstep(wet, wet+.1, pool)*(h < level+1.6)
    clay.add(Shape(lambda x, y, z: (z-F(base)-height(x, y))*F(.8), [*lo, -2+base], [*hi, base+level+bank+2]))
    return height


def duckboard(clay, a, b, seed, width=33.0, missing=(), snapped=(), top=DECK, pitch=5.0, runners=True):
    """Slatted walkway from a to b. Slats run down to the mud so nothing bridges."""
    a, b = np.array(a, float), np.array(b, float)
    d = b-a
    length = np.linalg.norm(d)
    turn = np.degrees(np.arctan2(d[1], d[0]))
    rng = np.random.default_rng(seed)
    parts = []
    if runners:
        for s in (-1, 1):
            parts.append(block(length, 2.4, 3.6, .2).rough(.12, 1.5, seed).at(length/2, s*width*.33, top-4.9))
    n = int(round(length/pitch))
    for i in range(n):
        x = (i+.5)*length/n
        if i in missing:
            continue
        w = pitch*rng.uniform(.8, .88)
        s = plank(width*rng.uniform(.95, 1.02), w, 3.4, seed*7+i).rot(z=90+rng.uniform(-1.8, 1.8)*(0 < i < n-1), x=0, y=0)
        s = s.at(x, rng.uniform(-.5, .5), top-3.4-rng.uniform(0, .14))
        if i in snapped:
            q = rng.uniform(-6, 6)
            s = s - Shape(lambda x, y, z, q=q: np.abs(y-F(q)-F(1.5)*noise(x, y, z, 1.0, 2, i))-F(1.7), [x-4, q-5, 0], [x+4, q+5, 9])
        parts.append(s)
        for q in (-1, 1):
            parts.append(ball(.5).at(x+rng.uniform(-.6, .6), q*width*.33, top))
    clay.add([p.rot(z=turn).at(*a, 0) for p in parts])


def footprints(clay, spots, height):
    """Hobnailed boot marks pressed into the mud."""
    sole = outline([(-1.25, 0), (1.25, 0), (1.15, 2.2), (1.7, 5), (1.3, 7.4), (0, 8.2), (-1.3, 7.4), (-1.7, 5), (-1.15, 2.2)])
    for x, y, a in spots:
        z = float(height(np.float32([x]), np.float32([y]))[0])
        def fn(p, q, r):
            return np.maximum(sole(p, q), -r-F(.9)+F(.3)*(np.sin(q*F(4.2)) > .2))
        clay.cut(Shape(fn, [-2.4, -.6, -1], [2.4, 9, 3]).rot(z=a).at(x, y, z))


def litter(clay, region, height, seed, n=26, box=(2, 2, 118, 58), keep=lambda x, y: True):
    """Flints, spent cases, tins and splinters along the edges of a floor."""
    rng = np.random.default_rng(seed)
    done = 0
    for _ in range(n*30):
        x, y = rng.uniform(box[0], box[2]), rng.uniform(box[1], box[3])
        r = float(region(np.float32([x]), np.float32([y]))[0])
        if not -8.5 < r < -1.2 or not keep(x, y):
            continue
        z = float(height(np.float32([x]), np.float32([y]))[0])
        kind = rng.random()
        if kind < .5:
            s = rng.uniform(.9, 2.0)
            clay.add(ball(s, s*.8, s*.6).rough(.3, 1, int(rng.integers(999))).rot(z=rng.uniform(0, 180)).at(x, y, z), k=.3)
        elif kind < .8:
            clay.add(lathe([(.55, 0), (.55, 2.3), (.4, 2.7), (.4, 3.2), (0, 3.2)]).rot(y=90, z=rng.uniform(0, 360)).at(x, y, z+.35))
        elif kind < .9:
            clay.add((lathe([(1.35, 0), (1.35, 2.2), (0, 2.2)])-rod((0, 0, 1.2), (0, 0, 3), .95)).rot(z=rng.uniform(0, 360)).at(x, y, z-.2))
        else:
            clay.add(block(rng.uniform(4, 7), 1.3, 1.1, .1).rough(.12, .8, done).rot(z=rng.uniform(0, 180), y=rng.uniform(-6, 6)).at(x, y, z-.3))
        done += 1
        if done == n:
            break


# --- props, facing -y with their back on y = 0 ------------------------------

def lantern():
    """Hurricane lamp hung by its bail. Origin is the hook."""
    parts = [lathe([(1.0, -7.4), (1.75, -7.2), (1.75, -5.9), (1.15, -5.5), (1.15, -5.2), (1.6, -4.4), (1.45, -3.2), (1.0, -2.6), (1.3, -2.4), (1.0, -1.7), (.5, -1.4), (0, -1.4)])]
    for s in (-1, 1):
        parts.append(rod((s*1.75, 0, -6.4), (s*1.6, 0, -2.4), .36))
    parts.append(wire([(-1.6, 0, -2.6), (-1.1, 0, -.6), (0, 0, .1), (1.1, 0, -.6), (1.6, 0, -2.6)], .36))
    parts.append(ring(1.55, .22).at(z=-4.4))
    return blend(.12, *parts, rod((0, 0, .1), (0, 2.4, .8), .5))


def fitted(text, width, size):
    """Lettering centred on u and kept inside width: narrowed first, then made smaller."""
    def drawn(size):
        flat = lettering(text, size, SANS, .07)
        ink = flat.lo[0]+np.flatnonzero((flat.img < 0).any(1))[[0, -1]]*flat.step
        return flat, ink[0], ink[1]
    flat, a, b = drawn(size)
    if (b-a)*.78 > width:
        flat, a, b = drawn(size*width/((b-a)*.78))
    q, mid = min(1.0, width/(b-a)), (a+b)/2

    def fn(u, v):
        return flat(u/F(q)+F(mid), v)*F(q)
    fn.lo, fn.hi = [(flat.lo[0]-mid)*q, flat.lo[1]], [(flat.hi[0]-mid)*q, flat.hi[1]]
    return fn


def sign(text, w, h=5.6, size=2.9, seed=0, tilt=0.0):
    """Stencilled board, standing 1.4 mm off the wall."""
    b = plank(w, 1.7, h, seed)
    board = block(w, 1.7, h, .15).carve(lambda x, y, z: F(-.22)*np.maximum(noise(x*F(.1), y, z, .7, 2, seed), 0), .3)
    letters = slab(fitted(text, w-3.4, size), 1.3, .05).at(0, -.75, (h-size)/2)
    fix = [ball(.55).at(s*(w/2-1.1), -.85, h/2) for s in (-1, 1)]
    return blend(0, board, letters, *fix).rot(y=tilt)


def crate(l=12.0, w=7.0, h=7.0, seed=0, lid=True):
    """Slatted ammunition box with battens and rope handles."""
    def seams(x, y, z):
        gap = np.abs((z+F(.4)) % F(2.6)-F(1.3)) > 1.12
        grain = np.maximum(noise(x*F(.1), y*F(.1), z, .6, 2, seed), 0)
        return F(-.4)*gap-F(.2)*grain
    parts = [block(l, w, h, .2).carve(seams, .3)]
    for s in (-1, 1):
        parts += [block(1.5, w+.9, h, .15).at(s*(l/2-1.7), 0, 0), wire([(s*l/2, -1.8, h*.72), (s*(l/2+.8), -1.2, h*.5), (s*(l/2+.8), 1.2, h*.5), (s*l/2, 1.8, h*.72)], .5)]
        parts += [ball(.42).at(s*(l/2-1.7), -w/2-.42, z) for z in (1.4, h-1.6)]
    if lid:
        parts += [plank(l+.8, w*.31, .9, seed+i).at(0, (i-1)*w*.335, h-.2) for i in range(3)]
    return blend(0, *parts)


def tin(r=1.2, h=2.6):
    return lathe([(r, 0), (r, .3), (r*.93, .45), (r*.93, h-.45), (r, h-.3), (r, h), (r*.8, h), (r*.8, h-.25), (0, h-.25)])


def bottle(h=5.0):
    return lathe([(.95, 0), (1.0, .3), (1.0, h*.52), (.42, h*.74), (.42, h*.93), (.55, h*.95), (.55, h), (0, h)])


def helmet(r=3.0):
    return blend(.1, lathe([(r*1.42, 0), (r*1.38, .35), (r, 1.1), (r*.94, r*.62), (r*.7, r*.95), (0, r*1.12)], 1.1, 2), ring(r*1.02, .22).at(z=1.3))


def bucket(r=3.0, h=6.0):
    shape = lathe([(r*.78, 0), (r, h), (r*1.08, h), (r*1.08, h-.5), (r*.86, h-.5), (r*.7, 1.6), (0, 1.6)])
    return blend(.05, shape, ring(r*.86, .24).at(z=h*.33), wire([(-r, 0, h-.7), (-r*.8, -r*1.02, h-1.8), (r*.8, -r*1.02, h-1.8), (r, 0, h-.7)], .42))


def barrel(r=4.6, h=12.0):
    staves = lathe([(r*.86, 0), (r*.97, h*.25), (r, h*.5), (r*.97, h*.75), (r*.86, h), (r*.78, h), (r*.78, h-.6), (0, h-.6)], 1, 1)
    staves = staves.carve(lambda x, y, z: F(-.28)*(np.abs(np.sin(np.arctan2(y, x)*F(9))) < .13)-F(.12)*np.maximum(noise(x, y, z*F(.1), .7, 2, 3), 0))
    return blend(.05, staves, *[ring(r*q+.05, .36, 1.7).at(z=h*t) for t, q in ((.12, .92), (.3, .98), (.7, .98), (.88, .92))])


def shovel(length=24.0):
    """Leaning tool along +z, blade down, face to -y."""
    blade = outline([(-2.3, 6), (-2.5, 2.2), (-1.2, .3), (0, -.3), (1.2, .3), (2.5, 2.2), (2.3, 6)])
    return blend(.2, slab(blade, .95, .2), rod((0, .2, 4), (0, .2, length), .72), rod((0, -.5, 2), (0, -.3, 6.6), .55),
                 rod((-1.7, .2, length), (1.7, .2, length), .68))


def pick(length=22.0):
    head = wire(curve([(-6, 0, length-2.6), (-3, 0, length-.6), (0, 0, length), (3, 0, length-.6), (6, 0, length-2.6)], 12), [.4]+[.75]*11+[.4])
    return blend(.2, rod((0, 0, 0), (0, 0, length+.8), .78), head, ball(1.2).at(z=length))


def ladder(length, w=12.0, r=.95, rung=7.2, seed=0):
    parts = [log(length, r, seed+i, .15).at(s*w/2, 0, 0) for i, s in enumerate((-1, 1))]
    for z in np.arange(5, length-2, rung):
        parts += [rod((-w/2-.9, -.35, z), (w/2+.9, -.35, z), .82), *[s.scale(.42).at(q*w/2, -.05, z-.6) for q in (-1, 1) for s in lashing(2.7, 3)]]
    return parts


def rat(seed=0):
    """Sitting along +x, on z = 0."""
    body = blend(.6, ball(2.1, 1.25, 1.35).at(0, 0, 1.2), ball(1.2, .9, .95).at(2.1, 0, 1.35), rod((2.6, 0, 1.3), (3.7, 0, .95), .55, .3))
    ears = [ball(.5).at(1.9, s*.65, 2.2) for s in (-1, 1)]
    return blend(.15, body, *ears, wire(curve([(-1.8, 0, .8), (-3.4, .5, .35), (-4.8, -.4, .3), (-6.2, .3, .3)], 12), .36), *[ball(.6, .4, .35).at(x, s*.9, .2) for x in (-.9, 1.5) for s in (-1, 1)])


def shelf(w, seed=0, items="tbctm"):
    """Bracketed shelf of small things. The bracket slopes, so it prints clean."""
    deep = 4.4
    parts = [plank(w, deep, 1.2, seed).at(0, -deep/2+.6, 0)]
    prop = outline([(0, 0), (0, -5.4), (.9, -5.4), (deep-.2, -.6), (deep-.2, 0)])
    parts += [slab(prop, 1.5).rot(z=-90).at(s*(w/2-2), 0, .1) for s in (-1, 1)]
    for i, k in enumerate(items):
        x, y = -w/2+(i+.5)*w/len(items), -1.7
        thing = dict(t=lambda: tin(1.25, 2.6), b=lambda: bottle(5.2), c=lambda: candle(2.6, .8, i), m=lambda: blend(.1, tin(1.1, 2), ring(.6, .28).rot(x=90).at(1.3, 0, 1)),
                     s=lambda: skull(1.5), k=lambda: block(2.8, 2.2, 3.4, .15), a=lambda: block(3, 2.6, 2.6, .2))[k]()
        parts.append(thing.at(x, y, 1.1))
    return parts


def cable(w, u0, u1, z, seed, n=2, step=30.0):
    """Telephone wire pinned along the wall on china insulators."""
    rng = np.random.default_rng(seed)
    pins = [u0-2, *np.arange(u0+step/2, u1, step), u1+2]
    for i in range(n):
        q = z+i*2.1
        path = []
        for a, b in zip(pins[:-1], pins[1:]):
            sag = rng.uniform(1.2, 2.6)
            path += [(a+(b-a)*t, -2.35+.35*np.sin(3.14*t), q-4*sag*t*(1-t)) for t in np.linspace(0, 1, 9)[:-1]]
        w.put(wire(path+[(pins[-1], -2.35, q)], .5))
        w.put([lathe([(.6, -1.5), (1.0, .8), (1.15, 1.4), (.75, 1.9), (1.05, 2.4), (.6, 2.9), (0, 3)]).rot(x=90).at(p, .6, q) for p in pins[1:-1]])


def coil(r=4.4):
    """Hank of barbed wire hung flat on the wall."""
    rng = np.random.default_rng(4)
    loops = [ring(r+rng.uniform(-.5, .5), .46).rot(x=90+rng.uniform(-6, 6), z=rng.uniform(-3, 3)).at(rng.uniform(-.3, .3), -1.2-.5*i, rng.uniform(-.3, .3)) for i in range(4)]
    barbs = [rod((r*np.cos(a)-.7*np.sin(a), -2.6, r*np.sin(a)-.7), (r*np.cos(a)+.7*np.sin(a), -3.2, r*np.sin(a)+.7), .3) for a in np.arange(0, 6.2, .52)]
    return loops+barbs


def poster(w, h, seed=0):
    sheet = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(w/2), np.abs(z-F(h/2))-F(h/2)), np.abs(y+F(.35)*np.sin(z*F(.8)+x*F(.3)))-F(.45)), [-w/2, -1.1, 0], [w/2, 1.1, h])
    lines = sheet.carve(lambda x, y, z: F(-.25)*(np.sin(z*F(4.4)) > .45)*(np.abs(x) < w*.38)*(z < h*.62)*(y < 0))
    return blend(0, lines, ball(1.3, .8, 1.3).at(0, -.3, h*.8), *[ball(.4).at(s*(w/2-.7), -.6, h-.7) for s in (-1, 1)])


def hung_shell():
    """Shell case on a cord with a striker beside it: the gas alarm. Origin at the top."""
    case = lathe([(1.7, -12), (2.05, -11.6), (2.05, -1), (1.8, -.6), (1.8, 0), (1.5, 0), (1.5, -1.4), (0, -1.4)])
    return blend(.1, case, ring(2.05, .3).at(z=-10.6), wire([(-1.6, 0, -.3), (0, 0, 3), (1.6, 0, -.3)], .42), rod((0, 0, 3), (0, 2.8, 3.6), .6),
                 rod((3.4, .6, -7.5), (3.1, .8, 1), .55), ball(1.05).at(3.4, .6, -7.8))


def boots():
    """A pair left out to dry."""
    one = lambda s: boot((0, 0, 3.1), (s*.2, -1), .95)
    return [one(-1).at(-2.1, 0, 0), one(1).rot(z=9).at(2.2, .5, 0)]


def hand(seed=0):
    """Reaching out of the earth along +z."""
    f = [wire([(x, 0, 2.4), (x*1.25, -.3, 4.2), (x*1.3, -1.3, 5.3)], [.5, .45, .36]) for x in (-1.1, -.35, .4, 1.1)]
    return blend(.3, rod((0, 0, -2), (0, 0, 1.4), .95), ball(1.45, .8, 1.35).at(z=2), *f, wire([(1.2, 0, 1.6), (2.2, -.3, 2.6), (2.3, -.9, 3.6)], [.5, .45, .36]))


# --- casting ---------------------------------------------------------------

def level(clay, z=RIM, where=None):
    """Plane the rim flat so parapets and foam sit true."""
    zs = (clay.lo[2]+np.arange(clay.n[2])*clay.step).astype(F)
    np.maximum(clay.f, (zs-F(z))[None, None, :], out=clay.f)
    return clay


def shell_core(clay, region, seed, top=RIM, back=.35):
    """Everything outside the lane, up to the rim, with a rough earth face."""
    n = clay.lo[:2]+(clay.n[:2]-1)*clay.step
    clay.add(Shape(lambda x, y, z: np.maximum((F(back)-region(x, y)-F(.5)*noise(x, y, z, 5, 2, seed))*F(.8), z-F(top)), [*clay.lo[:2], -2], [*n, top]))


def caster(cells, ports, top=RIM, slack=.2, flutes=True):
    """Trim to the grid: dead square at the ports, a hair under size against the foam."""
    plan = md.CrossSection()
    for i, j in cells:
        plan = plan + md.CrossSection.square((CELL, CELL)).translate((i*CELL, j*CELL))
    small = plan.offset(-slack, md.JoinType.Miter)
    joins = []
    for (i, j), side in ports:
        w = CELL-2*slack
        x, y, sx, sy = dict(w=(0, slack, 1, w), e=(CELL-1, slack, 1, w), s=(slack, 0, w, 1), n=(slack, CELL-1, w, 1))[side]
        small = small + md.CrossSection.square((sx, sy)).translate((i*CELL+x, j*CELL+y))
    if flutes:
        # Glue grooves in every face that meets foam.
        for i, j in cells:
            for side, (di, dj) in dict(w=(-1, 0), e=(1, 0), s=(0, -1), n=(0, 1)).items():
                if (i+di, j+dj) in cells or ((i, j), side) in ports:
                    continue
                for t in (18, 42):
                    x = i*CELL+(t if dj else (0 if di < 0 else CELL))
                    y = j*CELL+(t if di else (0 if dj < 0 else CELL))
                    joins.append(md.CrossSection([[(-2.6, 0), (0, -1.5), (2.6, 0), (0, 1.5)]] if dj else [[(-1.5, 0), (0, -2.6), (1.5, 0), (0, 2.6)]]).translate((x, y)))

    def fit(body):
        body = body ^ small.extrude(top)
        for g in joins:
            body = body - g.extrude(RIM-4).translate((0, 0, -1))
        return max(body.decompose(), key=lambda m: m.volume())
    return fit


def lane(cells, high=RIM, step=STEP):
    hi = np.max(cells, 0)*CELL+CELL
    c = Clay((-1.6, -1.6, 0), (hi[0]+1.6, hi[1]+1.6, high+1.6), step)
    c.brisk = True
    return c


STRAIGHT = [(0, 0), (1, 0)]
ENDS = [((0, 0), "w"), ((1, 0), "e")]


def straight(seed, north, south, wet=.32, missing=(), snapped=(), boardwalk=True, prints=()):
    """120 mm of lane with both walls dressed."""
    c = lane(STRAIGHT)
    region = rect(-10, WALL, 130, 60-WALL)
    shell_core(c, region, seed)
    n, s = Wall(c, 0, 60-WALL, 0, 120), Wall(c, 120, WALL, 180, 120)
    if north:
        dress(n, 0, 120, north, seed+1)
    dress(s, 0, 120, south, seed+2)
    h = mud(c, region, seed, wet=wet)
    if boardwalk:
        duckboard(c, (0, 30), (120, 30), seed+3, missing=missing, snapped=snapped)
    footprints(c, prints, h)
    litter(c, region, h, seed+4)
    return c, n, s, h


# --- 94 to 96: straights ---------------------------------------------------

def build_94():
    """Hurdle revetment, the tidy stretch."""
    c, n, s, _ = straight(911, ["wattle", ("boards", "wattle", 21), "wattle", "wattle"], ["wattle", "wattle", ("bags", "wattle", 16.3), "wattle"],
                          snapped=(6,), prints=[(20, 10.6, -80), (86, 50, 84)])
    cable(n, 0, 120, 38.5, 5)
    n.put(sign("KEEP LOW", 21, seed=3, tilt=2).at(45, -3.1, 26.6))
    n.put(lantern().at(90, -3.7, 34), shovel(25).rot(x=-7, y=4).at(101.5, -4.2, 5))
    n.put(crate(11, 5.2, 6.4, 1).at(73.5, -2.6, 4))
    s.put([q.at(44, -.9, 27) for q in shelf(17, 4, "tbcts")])
    s.put([q.at(104, -.6, 30) for q in coil(4.3)], rod((104, 0, 34.6), (104, -3.4, 35.2), .7))
    s.put([rifle(24, 0).rot(x=-6, y=a).at(x, -4.0, 4.6) for x, a in ((12.5, 5), (18, 2))])
    s.put(rat().rot(z=12).at(70, -3.6, 4.6))
    level(c)
    return c, 260_000, caster(STRAIGHT, ENDS)


def build_95():
    """Corrugated iron held back by poles and struts."""
    c, n, s, _ = straight(921, ["iron", "iron", ("earth", "iron", 20), "iron"], ["iron", ("iron", "boards", 26), "iron", "iron"],
                          missing=(15,), prints=[(66, 9.6, 80), (70, 13.5, 86)])
    for w in (n, s):
        for u in (30, 90):       # raking struts footed in the mud
            w.put(log(26, 1.35, int(u)).rot(x=-7.5).at(u+4.4, -5.0, 2.5))
    s.put(waling(-3, 123, 27, 17, 1.5))
    n.put([q.at(14.5, -.9, 25) for q in shelf(16, 8, "kcm")], hung_shell().at(60, -4.3, 37))
    n.put(bucket(2.7, 5.6).at(79, -2.9, 4.4), pick(23).rot(x=-6, y=-5).at(107, -3.6, 4.6))
    n.put(sign("GAS", 11, 5.8, 3.5, 7, -3).at(73, -3.1, 28))
    s.put(poster(8.5, 11, 2).at(45, -2.2, 32), helmet(2.9).rot(x=62).at(75, -2.6, 32), rod((75, 0, 35), (75, -4.2, 36), .7))
    s.put([tin(1.4, 3).at(x, -2.6, 4.5) for x in (101, 104.4)], barrel(3.0, 8.5).at(110.5, -2.3, 4))
    cable(s, 0, 120, 40, 8, 1)
    level(c)
    return c, 260_000, caster(STRAIGHT, ENDS)


def build_96():
    """Flooded sandbag stretch with the duckboards coming apart."""
    c, n, s, h = straight(931, ["bags", "bags", ("bags", "earth", 30), "bags"], ["bags", ("bags", "earth", 21), "bags", "bags"],
                          wet=-.12, missing=(9, 10, 17), snapped=(5, 13))
    n.put(skull(1.7).rot(x=8, z=12).at(74, -1.6, 34.5), hand().rot(x=48, z=-14).at(84, .2, 37.5))
    s.put(hand(1).rot(x=70, z=20).at(43, .3, 29), boot((52, -3.8, 28.5), (.2, -1), 1.0).at(0, 1.5, 0))
    n.put(lantern().at(30, -3.8, 36), rod((97, -1, 4), (99.5, -2.6, 24), .9).rough(.15, 1, 2))
    s.put([q.at(98, -3.2, 3.9) for q in boots()], bottle(5).rot(y=78).at(14, -3.6, 5))
    c.add(plank(30, 5.2, 1.4, 88).rot(z=17, y=-3).at(51, 27, 4.6))
    c.add(helmet(3.0).rot(x=172, z=20).at(88, 43.5, 7.6))
    level(c)
    return c, 250_000, caster(STRAIGHT, ENDS)


# --- 97: ladder, one cell --------------------------------------------------

def build_97():
    """Half length: the ladder over the top."""
    cells = [(0, 0)]
    c = lane(cells, 57)
    region = rect(-10, WALL, 70, 60-WALL)
    shell_core(c, region, 941)
    n, s = Wall(c, 0, 60-WALL, 0, 60), Wall(c, 60, WALL, 180, 60)
    dress(n, 0, 60, ["boards", "boards"], 942, low=20)
    dress(s, 0, 60, [("boards", "wattle", 24), "iron"], 943)
    h = mud(c, region, 944)
    duckboard(c, (0, 30), (60, 30), 945)
    litter(c, region, h, 946, 12, (2, 2, 58, 58))
    s.put(hung_shell().at(30, -4.4, 37), sign("OVER", 14, 5.6, 3.1, 4, 3).at(45, -3.1, 28))
    s.put([rifle(24, 0).rot(x=-6, y=a).at(x, -4.2, 4.6) for x, a in ((8, 4), (13.5, 7))])
    n.put(crate(9.5, 5, 6, 5).at(9, -2.6, 4), [bottle(4.6).at(x, -2.8, 10.6) for x in (7, 10)])
    level(c)
    n.put([q.rot(x=-3.4).at(30, -5.0, 3) for q in ladder(53, 13, seed=94)])
    return c, 150_000, caster(cells, [((0, 0), "w"), ((0, 0), "e")], 57)


# --- 98 to 100: turns on three cells ----------------------------------------

BEND = [(0, 0), (1, 0), (1, 1)]


def bend(seed, exits):
    """Three cells in an L. exits picks from 'e' (low), 'n' and 'E' (high)."""
    c = lane(BEND)
    lo, hi, L = WALL, 60-WALL, 120-WALL
    rooms = [rect(-10, lo, L, hi), rect(60+lo, lo, L, L)]
    if "e" in exits:
        rooms.append(rect(60, lo, 130, hi))
    if "n" in exits:
        rooms.append(rect(60+lo, 60, L, 130))
    if "E" in exits:
        rooms.append(rect(60+lo, 60+lo, 130, L))
    region = union(*rooms)
    shell_core(c, region, seed)
    w = dict(south=Wall(c, 120, lo, 180, 120), inner=Wall(c, 0, hi, 0, 65), west=Wall(c, 65, hi, 90, 65))
    if "e" in exits:
        w["east"] = Wall(c, L, 120, -90, 65)
    elif "E" in exits:
        w["east"] = Wall(c, L, 60+lo, -90, 65)
    else:
        w["east"] = Wall(c, L, 120, -90, 120)
    if "n" not in exits:
        w["north"] = Wall(c, 60, L, 0, 60)
    h = mud(c, region, seed)
    ports = [((0, 0), "w")]+[dict(e=((1, 0), "e"), n=((1, 1), "n"), E=((1, 1), "e"))[k] for k in exits]
    return c, w, region, h, ports


def corner_post(c, x, y, seed, r=3.4):
    c.add(log(RIM+2, r, seed).at(x, y, 0), [q.at(x, y, z) for z in (12, 39) for q in lashing(r+.2, 4)])


def build_98():
    """Ninety degree turn."""
    c, w, region, h, ports = bend(951, "n")
    dress(w["south"], 5, 120, ["boards", "boards", ("bags", "boards", 21), "boards"], 952)
    dress(w["inner"], 0, 63, ["boards", "wattle"], 953)
    dress(w["west"], 2, 65, ["wattle", "boards"], 954)
    dress(w["east"], 0, 115, ["boards", "wattle", "boards", ("bags", "boards", 25)], 955)
    corner_post(c, 66, 54, 956)
    duckboard(c, (0, 30), (72.5, 30), 957, snapped=(8,))
    duckboard(c, (90, 13), (90, 120), 958, missing=(15,))
    litter(c, region, h, 959, 34, (2, 2, 118, 118))
    s, e = w["south"], w["east"]
    s.put(lantern().at(62.5, -3.9, 36), sign("FRONT LINE", 25, 5.6, 2.9, 6, -2).at(48, -3.1, 27))
    s.put(crate(12, 6, 7, 9).at(13.4, -4, 4), crate(9, 5, 5, 10).rot(z=8).at(13, -3.8, 11.5), helmet(2.6).at(13.4, -3.8, 16.8))
    e.put([q.at(43, -.8, 29) for q in shelf(18, 5, "bbtcs")], [rifle(24, 0).rot(x=-6, y=a).at(x, -4.2, 4.6) for x, a in ((62, 4), (67, 2), (72, 5))])
    w["west"].put(shovel(24).rot(x=-7, y=-4).at(47, -4.2, 5))
    cable(w["inner"], 0, 60, 39, 3, 2, 28)
    level(c)
    return c, 320_000, caster(BEND, ports)


def build_99():
    """Dog-leg traverse: no straight shot from one end to the other."""
    c, w, region, h, ports = bend(961, "E")
    dress(w["south"], 5, 120, ["iron", "wattle", "iron", "wattle"], 962)
    dress(w["inner"], 0, 63, ["wattle", "iron"], 963)
    dress(w["west"], 2, 60, ["iron", "wattle"], 964)
    dress(w["east"], 2, 60, ["wattle", "iron"], 965)
    dress(w["north"], 5, 60, ["wattle", "wattle"], 966)
    corner_post(c, 66, 54, 967)
    corner_post(c, 114, 66, 968)
    duckboard(c, (0, 30), (72.5, 30), 969, missing=(4,))
    duckboard(c, (90, 13), (90, 72.5), 970)
    duckboard(c, (72.5, 90), (120, 90), 971, snapped=(3,))
    litter(c, region, h, 972, 34, (2, 2, 118, 118))
    s, n = w["south"], w["north"]
    s.put(bucket(3, 6.4).at(12.8, -4.2, 4.3), hung_shell().at(33.7, -4.4, 37), sign("QUIET", 15, 5.6, 3.1, 8, 3).at(47.5, -3.1, 28))
    s.put([q.at(77, -.9, 27) for q in shelf(16, 12, "ackt")])
    n.put(barrel(3.9, 11).at(10.6, -3.6, 4), poster(8, 10, 4).at(46, -3.0, 27), lantern().at(32.5, -3.9, 36))
    w["west"].put([q.at(17, -1.6, 30) for q in coil(4.2)], rod((17, 0, 34.4), (17, -4.4, 35.2), .7))
    level(c)
    return c, 320_000, caster(BEND, ports)


def build_100():
    """T-junction with a drain and a finger post."""
    c, w, region, h, ports = bend(971, "en")
    dress(w["south"], 0, 120, ["bags", ("boards", "bags", 22), ("boards", "bags", 22), "bags"], 972)
    dress(w["inner"], 0, 63, ["bags", "boards"], 973)
    dress(w["west"], 2, 65, ["boards", "bags"], 974)
    dress(w["east"], 0, 63, ["bags", "boards"], 975)
    corner_post(c, 66, 54, 976)
    corner_post(c, 114, 54, 977)
    duckboard(c, (0, 30), (70, 30), 978, missing=(6,))
    duckboard(c, (110, 30), (120, 30), 979)
    duckboard(c, (90, 50), (90, 120), 980, snapped=(9,))
    # Iron drain set in a timber curb.
    curb = block(40, 40, 6, .3) - block(31, 31, 20, .2).at(z=3.0)
    c.add(curb.carve(lambda x, y, z: F(-.25)*np.maximum(noise(x, y, z, 1.1, 2, 9), 0)).at(90, 30, 0))
    for q in np.arange(-13.5, 14, 4.5):
        c.add(block(1.9, 32, 5.6, .25).at(90+q, 30, 0))
    for q in (-10.5, 0, 10.5):
        c.add(block(32, 2.1, 5.9, .3).at(90, 30+q, 0), [ball(.65).at(90+p, 30+q, 5.9) for p in np.arange(-13.5, 14, 9)])
    litter(c, region, h, 981, 30, (2, 2, 118, 118), lambda x, y: abs(x-90) > 21 or abs(y-30) > 21)
    s = w["south"]
    s.put(beam(47, 3.2, 3.2, 5).at(30, -3.2, 2))
    for z, text, dx in ((38, "FRONT", 6), (30.5, "STORES", -6.5), (23, "AID POST", 5)):
        half = 9.5
        tip = outline([(-half, 0), (half, 0), (half+(3.4 if dx > 0 else 0), 2.9), (half, 5.8), (-half, 5.8), (-half-(3.4 if dx < 0 else 0), 2.9)])
        s.put(blend(0, slab(tip, 1.7, .15), slab(fitted(text, 18.0, 2.9), 1.2, .05).at(0, -.75, 1.45)).rot(y=dx*.35).at(30+dx, -5.0, z))
    s.put(crate(11, 5, 6, 12).at(103, -2.6, 4), [shell(1.7, 8).at(x, -3.2, 4) for x in (85, 89.6)])
    w["east"].put(lantern().at(32, -3.9, 36))
    w["west"].put(rat(2).rot(z=170).at(24, -3.2, 4.8), shovel(23).rot(x=-7, y=5).at(50, -4.2, 5))
    level(c)
    return c, 320_000, caster(BEND, ports)


# --- 101: way up ------------------------------------------------------------

def build_101():
    """Log-faced steps from the duckboards to open ground."""
    c = lane(STRAIGHT)
    region = rect(-10, WALL, 130, 60-WALL)
    shell_core(c, region, 981)
    n, s = Wall(c, 0, 60-WALL, 0, 120), Wall(c, 120, WALL, 180, 120)
    dress(n, 0, 120, [("bags", "wattle", 25), "wattle", "bags", "bags"], 982, rail=None)
    dress(s, 0, 120, ["bags", "bags", "boards", ("bags", "boards", 25)], 983, rail=None)
    h = mud(c, rect(-10, WALL, 20, 55), 984, box=((-2, -2), (24, 62)))
    duckboard(c, (0, 30), (15, 30), 985)
    edge, rise = [16, 42, 68, 94], 11.0
    for i, x0 in enumerate(edge):
        z = DECK+rise*(i+1)
        far = 125
        # Packed earth tread with worn boards, held by two logs and pegs.
        c.add(Shape(lambda x, y, zz, x0=x0, z=z, i=i: np.maximum(F(x0+1.5)-x, (zz-F(z-.55)-F(.35)*noise(x, y, F(0), 5, 3, 60+i)-F(.8)*smoothstep(-3, 0, region(x, y)))*F(.8)),
                    [x0+1, -2, -2], [far, 62, z+1.5]))
        for q, r in ((z-1.9, 1.9), (z-5.3, 1.8), (z-8.6, 1.7)):
            c.add(log(54, r, 990+i*3+int(q)).rot(x=-90).at(x0+1.7, 3, q))
        for y in (13, 30, 47):
            c.add(log(rise+1.4, 1.35, 991+i+y).at(x0-.6, y, z-rise-1))
        for j, x in enumerate((x0+7.5, x0+14.5, x0+21.5)):
            if (i, j) in ((1, 1), (2, 2)):
                continue
            c.add(plank(33, 5.0, 1.6, 40+i*5+j).rot(z=90+(-1)**j*1.6).at(x, 30, z-1.6))
    n.put(rod((3, -2.8, 22), (62, -2.6, 48.5), .85).rough(.12, 1, 3))      # rope handrail
    n.put([ball(1.5).at(u, -2.4, 22+(u-3)*.449) for u in (4, 30, 58)])
    s.put(sign("WAY UP", 17, 5.6, 3.0, 9, -4).at(103, -3.1, 28), helmet(2.7).at(73, -4.3, 27.9))
    s.put(bottle(5).at(47, -3.4, 38.7))
    level(c)
    return c, 260_000, caster(STRAIGHT, [((0, 0), "w")])


# --- 102: fire bay ----------------------------------------------------------

SQUARE = [(0, 0), (1, 0), (0, 1), (1, 1)]


def build_102():
    """Fire bay: lane, fire step 26 mm up, elbow rest and loopholes."""
    c = lane(SQUARE, 66, .26)
    bay = rect(6, 50, 114, 98)
    region = union(rect(-10, WALL, 130, 60-WALL), bay)
    shell_core(c, region, 991)
    s = Wall(c, 120, WALL, 180, 120)
    front, west, east = Wall(c, 0, 98, 0, 120), Wall(c, 6, 55, 90, 45), Wall(c, 114, 98, -90, 43)
    dress(s, 0, 120, ["wattle", ("boards", "wattle", 21), "boards", "wattle"], 992)
    dress(west, 0, 45, ["bags"], 993, posts=False, rail=None)
    dress(east, 0, 43, ["bags"], 994, posts=False, rail=None)
    h = mud(c, region, 995, box=((-2, -2), (122, 58)))
    duckboard(c, (0, 30), (120, 30), 996, snapped=(4, 16))
    litter(c, region, h, 997, 24, (2, 2, 118, 56), lambda x, y: y < 14 or y > 47)
    corner_post(c, 6, 55, 1072, 3.0)
    corner_post(c, 114, 55, 1073, 3.0)
    # Two steps up, faced with poles and floored with boards.
    for y0, z, pegs in ((55.5, 16.0, np.arange(12, 116, 16)), (64.0, 26.0, np.arange(20, 110, 16))):
        c.add(block(110, 45, z-.9, .2).at(60, y0+23.4, 0))
        q = z-1.7
        while q > (3 if y0 < 60 else 16):
            c.add(log(109, 1.75, int(1000+q*7+y0)).rot(y=90).at(5.5, y0+1.2, q))
            q -= 3.35
        for x in pegs:
            c.add(log(11.4 if y0 > 60 else 13.5, 1.3, int(x+y0)).at(x, y0-.9, z-(11.2 if y0 > 60 else 13.2)))
    for i in range(3):
        for x0, x1 in ((6, 47), (47.4, 84), (84.4, 114)):
            c.add(plank(x1-x0, 2.6, 1.5, 1010+i*3+int(x0)).at((x0+x1)/2, 58.4+i*2.85, 14.5))
    for i, x in enumerate(np.arange(8.6, 114, 5.35)):
        c.add(plank(33.6, 5.0, 1.5, 1030+i).rot(z=90+(.8 if i % 3 else -1)).at(x, 82, 24.5))
    dress(front, 6, 114, ["boards", ("boards", "iron", 38), "boards"], 998, foot=False, rail=45.4)
    # Elbow board, then three loopholes through a bag parapet on a spoil bank.
    front.put(plank(107, 5.2, 1.7, 1060).at(60, -.4, 46.6), [slab(outline([(0, 0), (0, -6), (.8, -6), (3.0, -.8), (3.0, 0)]), 1.8).rot(z=-90).at(x, 0, 46.8) for x in (16, 45, 75, 104)])
    level(c)
    holes = (28.0, 60.0, 92.0)

    def bank(x, y, z):
        top = F(RIM-.4)+F(9.2)*smoothstep(100.5, 107, y)*smoothstep(119.6, 109, y)*smoothstep(0, 7, x)*smoothstep(120, 113, x)+F(.7)*noise(x, y, F(0), 5, 3, 1070)*smoothstep(120, 115, y)
        top = np.where(y > 98.5, top, F(0))
        return (z-top)*F(.7)
    c.add(Shape(bank, [0, 98, RIM-3], [120, 121.6, 62]))
    rng = np.random.default_rng(1071)
    for row, (y, z) in enumerate(((102.4, 49.6), (103.0, 53.9), (104.2, 58.2))):
        for i, x in enumerate(np.arange(11 if row % 2 else 5.5, 118, 11.2)):
            if min(abs(x-q) for q in holes) < 8.4 and row < 3:
                continue
            c.add(bag(12.0, 8.0, 5.2, 1080+row*20+i, rng.random() < .2).rot(z=rng.uniform(-5, 5), y=rng.uniform(-3, 3)).at(x, y+rng.uniform(-.4, .4), z), k=.12)
    for q in holes:
        slot = outline([(-3.4, 97), (3.4, 97), (4.0, 102), (9.5, 122), (-9.5, 122), (-4.0, 102)])
        c.cut(Shape(lambda x, y, z, q=q: np.maximum(slot(x-F(q), y), F(50.4)-z), [q-11, 95, 50], [q+11, 123, 70]))
        for d in (-1, 1):       # side bags square up the opening
            for r in range(3):
                c.add(bag(9.4, 5.6, 5.0, int(1200+q+r*3+d)).rot(z=90-d*9).at(q+d*(6.9+.35*r), 103.8+.5*r, 49.6+4.3*r), k=.12)
    # Steel sniper plate in the middle loophole.
    plate = slab(outline([(-8.2, 0), (8.2, 0), (8.2, 10.5), (6.0, 13), (-6.0, 13), (-8.2, 10.5)], holes=[[(-1.7, 3.2), (1.7, 3.2), (1.7, 7.4), (0, 9.4), (-1.7, 7.4)]]), 2.0, .2)
    c.add(plate.at(60, 101.6, 49.4), [ball(.7).at(60+x, 100.4, 49.4+z) for x in (-6.8, -3.6, 3.6, 6.8) for z in (2, 10.4)], [rod((60+q*6.6, 101.8, 58), (60+q*6.6, 108, 50), .95) for q in (-1, 1)])
    # Clutter that leaves the step clear.
    c.add(crate(13, 7, 7, 21).at(17, 93.3, 25.4), [tin(1.3, 2.8).at(x, 93, 33) for x in (13.5, 17)], crate(8, 5, 4.6, 22).rot(z=4).at(105, 94, 25.4))
    front.put(rod((78.5, -2.8, 27), (78.5, -1.4, 62), 1.15), block(2.8, 3.2, 4.4, .3).at(78.5, -1.5, 60.4), block(2.9, 3.4, 4.2, .3).at(78.5, -2.8, 40))       # periscope
    west.put(rifle(24, 6.5).rot(x=-6, y=4).at(33, -4.0, 25.6))
    s.put(lantern().at(60, -3.8, 36), [q.at(45, -.9, 26) for q in shelf(17, 31, "tkbcm")], shovel(24).rot(x=-7, y=4).at(76, -4.2, 5), sign("HEADS DOWN", 25, 5.6, 2.8, 12, 1.5).at(75, -3.1, 33))
    cable(s, 0, 120, 40, 14, 1)
    return c, 360_000, caster(SQUARE, ENDS, 70)


# --- 103: dugout -----------------------------------------------------------

def build_103():
    """Lane with a furnished dugout behind it. 104 is the lid."""
    c = lane(SQUARE, step=.26)
    door = 58.0
    hall, room = rect(-10, WALL, 130, 60-WALL), rect(WALL, 63, 120-WALL, 120-WALL)
    region = union(hall, room)
    shell_core(c, region, 1001)
    s, n = Wall(c, 120, WALL, 180, 120), Wall(c, 0, 60-WALL, 0, 120)
    back, west, east = Wall(c, 0, 115, 0, 120), Wall(c, 5, 63, 90, 52), Wall(c, 115, 115, -90, 52)
    inner = Wall(c, 120, 63, 180, 120)
    dress(s, 0, 120, ["boards", ("bags", "wattle", 26), "wattle", "boards"], 1002)
    dress(n, 0, 120, ["bags", ("bags", "boards", 30.5), "bags", "bags"], 1003)
    dress(back, 5, 115, ["boards", "boards", "iron", "boards"], 1004, foot=False)
    for i, w in enumerate((west, east)):
        dress(w, 0, 52, ["boards", "boards"], 1005+i, foot=False)
    dress(inner, 5, 115, ["boards", "earth", "boards", "boards"], 1007, foot=False, rail=None, posts=False)
    h = mud(c, hall, 1008, box=((-2, -2), (122, 58)))
    # Doorway and firing slit through the party wall, both with pitched heads.
    way = outline([(-17.6, 3), (17.6, 3), (17.6, 28.4), (0, 46.0), (-17.6, 28.4)])
    c.cut(slab(way, 24, .1).at(door, 59, 0))
    slit = outline([(-7, 27), (7, 27), (7, 32), (0, 39), (-7, 32)])
    c.cut(slab(slit, 24, .1).at(98, 59, 0))
    for y, t in ((54.6, 4.6), (63.6, 3.2)):
        for q in (-1, 1):
            c.add(beam(30.4, 3.6, t, int(1010+q+y)).at(door+q*19.4, y, 0))
            c.add(beam(26.5, 3.6, t, int(1012+q+y)).rot(y=-q*45).at(door+q*19.4, y, 28.4))
            c.add(slab(outline([(98+q*7, 26), (98+q*9.4, 26), (98+q*9.4, 32.8), (98, 42.2), (98, 38.9), (98+q*7, 31.9)]), t).at(0, y, 0))
        c.add(block(22, t+1, 2.0, .3).rough(.12, 1.2, 5).at(98, y, 25.2))
    c.add([ball(.7).at(door+q*19.4, 52.2, z) for q in (-1, 1) for z in (8, 17, 26)])
    for q in np.arange(-15, 16, 5.0):          # threshold boards level with both floors
        c.add(plank(17, 4.6, 3, int(1020+q)).rot(z=90).at(door+q, 59, DECK-3))
    duckboard(c, (0, 30), (120, 30), 1022, missing=(20,))
    litter(c, hall, h, 1023, 22, (2, 2, 118, 54), lambda x, y: y < 14 or abs(x-door) > 22)
    # Boarded floor.
    c.add(block(112, 54, 4.7, .1).at(60, 89, 0))
    for i, y in enumerate(np.arange(66, 115, 6.1)):
        cutx = 45+(i*37) % 40
        c.add(plank(cutx-5, 5.7, 1.5, 1030+i).at((cutx+5)/2, y, 4.5), plank(115-cutx-.5, 5.7, 1.5, 1050+i).at((cutx+115.5)/2, y, 4.5))
    # Bunk, blankets, footlocker.
    bed = [block(43, 15, 6.4, .3).carve(lambda x, y, z: F(-.35)*(np.abs((z+F(.6)) % F(3.2)-F(1.6)) > 1.35), .2).at(29, 106.6, 5.6)]
    bed += [beam(11, 2.2, 2.2, int(x)).at(x, y, 5.6) for x in (8.4, 49.6) for y in (100, 113)]
    quilt = Shape(lambda x, y, z: (np.maximum(np.maximum(np.abs(x-F(33))-F(15.6), np.abs(y-F(106))-F(7.6)), np.abs(z-F(12.3))-F(1.3))
                  - F(.55)*noise(x, y, z, 4.2, 2, 77)-F(.25)*np.sin(x*F(.9)+F(2)*noise(x, y, F(0), 6, 1, 3)))*F(.7), [16, 97, 9], [50, 115, 15.5])
    c.add(bed, quilt, blend(.4, block(8, 11, 2.8, 1.2)).rough(.4, 3, 5).at(14, 106.4, 11.6))
    c.add(crate(11, 7, 6.5, 1061).at(57.5, 109.5, 5.6), [q.rot(z=8).at(68, 107.5, 5.7) for q in boots()])
    # Table with the map, candle and mugs.
    c.add(plank(22, 5.0, 1.5, 1062).at(100, 104.0, 15.4), plank(22, 5.0, 1.5, 1063).at(100, 109.2, 15.4), block(18, 8, 10.4, .3).carve(
        lambda x, y, z: F(-.5)*(np.abs((z+F(.3)) % F(3.5)-F(1.75)) > 1.5), .2).at(100, 107, 5.6))
    chart = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(6.6), np.abs(y)-F(4.2)), np.abs(z-F(.2)*np.sin(x*F(.9)))-F(.42))
                  + F(.2)*(np.abs(np.sin(x*F(.75)+F(2)*noise(x, y, F(0), 4, 2, 8))) < .16), [-7, -4.6, -.7], [7, 4.6, .9])
    c.add(chart.rot(z=6).at(98, 106.6, 17.2), candle(3, .85, 1).at(108.4, 108.6, 16.6), tin(1.2, 2.1).at(107.6, 104.4, 16.8), bottle(5).at(91.4, 110.4, 16.8))
    # Stove with its pipe up the east wall.
    stove = blend(.15, lathe([(4.4, 0), (4.4, 1), (3.8, 1.4), (4.2, 5), (4.2, 8), (3.6, 9.6), (3.0, 10.2), (0, 10.4)]), ring(4.25, .4).at(z=5), ring(3.8, .4).at(z=9.3),
                  slab(outline([(-1.7, 2.2), (1.7, 2.2), (1.7, 4.4), (0, 6.1), (-1.7, 4.4)]), 2.2).at(0, -4, 0))
    c.add(stove.rot(z=-60).at(108.4, 74.5, 5.6), rod((110.4, 76.5, 14), (112.3, 77, 52), 1.7), [ring(1.75, .45).at(110.4+.05*(z-14), 76.5, z) for z in (22, 34)])
    back.put([q.at(29, -.9, 31) for q in shelf(24, 71, "tbkcstb")], poster(11, 9, 6).at(72.8, -2.3, 30), lantern().at(87.5, -3.8, 38))
    west.put([rifle(24, 0).rot(x=-6, y=a).at(x, -4.1, 5.6) for x, a in ((9, 3), (14.5, 5), (20, 2))], block(20, 2.6, 1.7, .2).at(16, -1.6, 21))
    n.put(sign("MIND HEAD", 23, 5.6, 2.7, 15, 0).at(98.5, -3.4, 15.5), lantern().at(30, -3.9, 35))
    s.put(sign("WIPE FEET", 23, 5.6, 2.7, 16, -1.5).at(62, -3.4, 30), crate(12, 5.2, 6.6, 1070).at(104, -3.1, 4), shell(1.7, 8).at(93.6, -3, 4))
    level(c)
    return c, 360_000, caster(SQUARE, ENDS)


def build_104():
    """Log and sandbag roof. Lids the dugout or roofs any straight."""
    c = Clay((-1.6, -4.6, 0), (121.6, 74.6, 26), .24)
    c.brisk = True
    x, i = 0.0, 0
    rng = np.random.default_rng(1101)
    while x < 120:
        r = min(rng.uniform(3.1, 3.7), (120-x)/2+.6)
        lo, hi = -rng.uniform(0, 1.4), 70+rng.uniform(0, 1.4)
        c.add(log(hi-lo, r, 1110+i, .4).rot(x=-90).at(x+r, lo, 2.2))
        x += 2*r-.25
        i += 1
    c.add(block(117, 63, 4.0, .3).at(60, 35, 0))

    def spoil(x, y, z):
        edge = np.minimum(np.minimum(x-F(4), F(116)-x), np.minimum(y-F(5), F(65)-y))+F(1.4)*noise(x, y, F(0), 6, 2, 1102)
        top = F(4)+F(7.0)*smoothstep(0, 9, edge)+F(.95)*noise(x, y, F(0), 6, 3, 1103)
        return np.maximum((z-top)*F(.72), F(-.2)-edge)
    c.add(Shape(spoil, [2, 3, 3], [118, 67, 14]))
    # Iron sheets lapped under the earth.
    for k, (a, b, y) in enumerate(((8, 44, 6.8), (70, 112, 63.2), (40, 74, 63.6))):
        c.add(Shape(lambda x, y, z, k=k: np.abs(z-F(5.6)-F(.75)*np.sin(x*F(1.46)+k))-F(.75), [a, y-5, 3], [b, y+5, 8]) & block(b-a, 9.4, 9, .2).rot(z=1.5*(-1)**k).at((a+b)/2, y, 2))
    # Bags round the rim and a few thrown across the top.
    for (ax, ay), (bx, by) in (((8, 9), (112, 9)), ((112, 61), (8, 61)), ((8, 20), (8, 52)), ((112, 20), (112, 52))):
        d = V([bx-ax, by-ay])
        n = max(3, int(np.linalg.norm(d)/11.6))
        t = np.degrees(np.arctan2(d[1], d[0]))
        for r in range(2 if ay != by else 2):
            for j in range(n+(1-r)):
                q = (j+(.5 if r else 0))/n
                if r and rng.random() < .16:
                    continue
                inn = V([60, 35])-V([ax+d[0]*q, ay+d[1]*q])
                p = V([ax, ay])+d*q+inn/np.linalg.norm(inn)*r*1.8
                c.add(bag(12.4, 7.8, 5.2, int(rng.integers(1e6)), rng.random() < .2).rot(z=t+rng.uniform(-7, 7), x=rng.uniform(-5, 5)).at(*p, 7.0+4.3*r), k=.15)
    c.add(plank(50, 7, 1.6, 1120).rot(z=8).at(52, 30, 10.4), plank(38, 6, 1.6, 1121).rot(z=-5).at(80, 41, 10.4))
    for _ in range(60):
        q = rng.uniform(.9, 2.4)
        c.add(ball(q, q*.8, q*.6).rough(.3, 1.2, int(rng.integers(999))).rot(z=rng.uniform(0, 180)).at(rng.uniform(16, 104), rng.uniform(16, 54), 10.8), k=.3)
    c.add([lathe([(.55, 0), (.55, 2.6), (.4, 3), (.4, 3.5), (0, 3.5)]).rot(y=90, z=float(rng.uniform(0, 360))).at(rng.uniform(70, 98), rng.uniform(45, 53), 11.6) for _ in range(9)])
    c.add(crate(12, 7, 6.5, 1122).rot(z=-14).at(23, 26, 10.6), wire(curve([(38, 50, 11.6), (48, 46, 11.4), (57, 51, 11.6), (68, 47, 11.4), (74, 52, 11.6)], 30), .6))
    # Stovepipe with its cowl, over the stove in piece 103.
    c.add(lathe([(3.6, 0), (3.6, 1), (2.3, 1.8), (2.3, 9.6), (3.4, 11.2), (3.4, 11.9), (2.2, 13.6), (0, 14.4)]).at(104, 25, 9.4), ring(2.4, .45).at(104, 25, 15), ring(2.4, .45).at(104, 25, 12.6))
    c.add(helmet(3.1).at(33, 44, 10.8), shovel(24).rot(x=-88, z=60).at(62, 52, 12))

    def fit(body):
        body = body.trim_by_plane((1, 0, 0), .15).trim_by_plane((-1, 0, 0), -119.85)
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 190_000, fit


# --- 105: gun pit ----------------------------------------------------------

def build_105():
    """Round emplacement at the end of a lane, room for a 60 mm base."""
    c = lane(SQUARE, step=.26)
    cx, cy, r = 61.0, 61.0, 53.0
    way = rect(-10, WALL, 45, 60-WALL)
    region = union(way, disc(cx, cy, r))
    shell_core(c, region, 1201)
    h = mud(c, region, 1202, wet=.4)
    s, n = Wall(c, 45, WALL, 180, 45), Wall(c, 0, 60-WALL, 0, 12)
    dress(s, 13, 45, ["boards"], 1203)
    dress(n, 0, 12, ["boards"], 1204, rail=None)
    rng = np.random.default_rng(1205)
    rows, high = 10, 4.72
    for q in range(rows):
        a = rng.uniform(0, .2)
        while a < 2*np.pi+.02:
            l = rng.uniform(11.2, 12.6)
            x, y = cx+(r+1.7)*np.cos(a), cy+(r+1.7)*np.sin(a)
            if way(np.float32([x]), np.float32([y]))[0] > 1.2:
                c.add(bag(l+.7, 7, high+.8, int(rng.integers(1e6)), rng.random() < .15).rot(z=np.degrees(a)+90+rng.uniform(-4, 4), x=0).rot(y=0).at(x+rng.uniform(-.3, .3), y+rng.uniform(-.3, .3), 3+q*high))
            a += l/(r+.4)
    for a in np.radians([-62, -22, 18, 58, 98, 138]):
        c.add(log(RIM+2, 2.6, int(1210+a*9)).at(cx+(r-.6)*np.cos(a), cy+(r-.6)*np.sin(a), 0))
        c.add([k.at(cx+(r-.6)*np.cos(a), cy+(r-.6)*np.sin(a), 37) for k in lashing(2.85, 4)])
    corner_post(c, 12.5, 55.5, 1216, 3.0)
    # Capping timbers in short lengths round the rim.
    def rim_beam(x, y, z):
        d, a = np.sqrt((x-F(cx))**2+(y-F(cy))**2), np.arctan2(y-F(cy), x-F(cx))
        joint = np.abs((a*F(9/np.pi)+F(40)) % F(1)-F(.5)) > .482
        wob = F(.35)*noise(x, y, z, 3.5, 2, 1217)
        ringed = np.maximum(np.abs(d-F(r+2.2))-F(5.0)-wob+F(.7)*joint, np.abs(z-F(48.6))-F(1.9)+F(.5)*joint)
        return np.maximum(ringed, F(1.0)-way(x, y))
    c.add(Shape(rim_beam, [cx-r-9, cy-r-9, 46], [cx+r+9, cy+r+9, 51]))
    # Boarded gun platform inside an iron traversing ring.
    px, py, pr = 66.0, 66.0, 33.5
    bed = Shape(lambda x, y, z: np.maximum(np.sqrt((x-F(px))**2+(y-F(py))**2)-F(pr), z-F(6.0)), [px-pr, py-pr, 0], [px+pr, py+pr, 6.0])
    c.add(bed)
    inside = Shape(lambda x, y, z: np.sqrt((x-F(px))**2+(y-F(py))**2)-F(pr-.6), [px-pr, py-pr, 0], [px+pr, py+pr, 12])
    for i, y in enumerate(np.arange(-pr+3.4, pr, 6.3)):
        half = np.sqrt(max(pr*pr-max(0, abs(y)-3)**2, 20))
        cutx = rng.uniform(-10, 10)
        for a, b in ((-half, cutx-.3), (cutx+.3, half)):
            c.add(plank(b-a, 5.3, 2.3, 1220+i).at((a+b)/2, y, 6.0).rot(z=35).at(px, py, 0) & inside)
    c.add(ring(pr, 1.0, 1.0).at(px, py, 7.4), [ball(.85).at(px+pr*np.cos(a), py+pr*np.sin(a), 8.3) for a in np.arange(24)*np.pi/12])
    duckboard(c, (0, 30), (36, 30), 1230)
    litter(c, region, h, 1231, 34, (2, 2, 118, 118), lambda x, y: np.hypot(x-px, y-py) > pr+2)

    # Ready ammunition and tools round the edge.
    def rim(a, *shapes, inset=6.0):
        t = np.radians(a)
        for q in _each(shapes):
            c.add(q.rot(z=a-90).at(cx+(r-inset)*np.cos(t), cy+(r-inset)*np.sin(t), 0))
    rim(-42, crate(13, 7.5, 7.5, 1240).at(0, 0, 4), crate(12, 7, 6.5, 1241).rot(z=6).at(.4, .4, 11.6))
    rim(-4, [shell(2.0, 10.5).at(x, y, 4) for x, y in ((-7, 1.6), (-2.4, 1.2), (2.2, 1.2), (6.8, 1.6), (0, -2.6))])
    rim(38, barrel(4.6, 12.5).at(-1, 0, 4), bucket(2.8, 6).at(8, .5, 4.2))
    rim(78, crate(12, 7, 7, 1242).at(0, 0, 4), tin(1.4, 3).at(-3, 0, 11.6), tin(1.4, 3).at(0, 1, 11.6), helmet(2.6).at(3.4, 0, 11.6))
    rim(118, pick(23).rot(x=-7, y=6).at(-3, 1.2, 4.4), shovel(24).rot(x=-7, y=-4).at(4, 1.2, 4.6))
    s.put(sign("LIVE SHELL", 23, 5.6, 2.8, 17, 0).at(29, -3.1, 29))
    rim(58, lantern().at(0, -4.0, 36), inset=.6)
    level(c)
    return c, 360_000, caster(SQUARE, [((0, 0), "w")])


# --- 106: cave-in ----------------------------------------------------------

def build_106():
    """A near miss has brought one wall down. Climb it or squeeze past."""
    c, n, s, h = straight(1031, None, ["boards", "boards", ("bags", "boards", 21), "boards"], missing=(11, 13), snapped=(9, 10, 15))
    cx = 60.0
    dress(n, 0, 29, ["wattle"], 1044)
    dress(n, 91, 120, ["iron"], 1045)
    n.put(earth(28, 92, 2, 51, 1046, -.1))

    def slump(x, y, z):
        u = (x-F(cx))/F(35)
        wide = np.clip(1-u*u, 0, 1)
        toe = F(57)-F(20)*np.sqrt(wide)+F(1.6)*noise(x, y, F(0), 7, 2, 1032)
        t = np.clip((y-toe)/F(60-37), 0, 1.3)
        steps = t+F(.055)*np.sin(t*F(22)+F(2)*noise(x, y, F(0), 12, 1, 9))
        top = F(3.6)+F(46.6)*steps*(F(.35)+F(.65)*wide)+F(2.6)*noise(x, y, z*F(.3), 5.5, 3, 1033)*smoothstep(0, .12, t)
        return np.maximum((z-top)*F(.45), (toe-y)*F(.7))
    c.add(Shape(slump, [cx-37, 33, -2], [cx+37, 61.6, 54]), k=1.0)
    rng = np.random.default_rng(1034)

    def surface(x, y):
        zs = np.arange(50, 3, -.25, dtype=F)
        inside = slump(np.full_like(zs, x), np.full_like(zs, y), zs) < 0
        return float(zs[np.argmax(inside)]) if inside.any() else 4.0
    for _ in range(85):
        x, y = rng.uniform(cx-29, cx+29), rng.uniform(39, 59)
        q = rng.uniform(1, 3)
        c.add(ball(q, q*.85, q*.7).rough(.35, 1.4, int(rng.integers(999))).at(x, y, surface(x, y)), k=.4)
    # Smashed hurdle, snapped posts, a sheet of iron and a hand.
    c.add(log(33, 2.3, 1035).rot(x=24, y=40).at(37, 49, 8), log(27, 2.1, 1036).rot(x=16, y=-56).at(88, 45, 9), log(20, 2.2, 1039).rot(x=30, y=-8).at(69, 56, 26))
    c.add(plank(27, 5, 1.5, 1037).rot(y=-30, z=66).at(51, 45.5, 22), plank(20, 5, 1.5, 1038).rot(y=20, z=-36).at(74, 43.5, 16))
    tinplate = Shape(lambda x, y, z: np.abs(z-F(.8)*np.sin(x*F(1.46))-F(.012)*x*x)-F(.8), [-10, -8, -3], [10, 8, 4]) & block(19, 15, 12, .2).at(z=-6)
    c.add(tinplate.rot(x=48, z=8).at(64, 50.5, 35), hand(3).rot(x=38, y=-14).at(57, 42.5, surface(57, 42.5)-1), helmet(3).rot(x=28, y=12).at(76, 41.5, surface(76, 41.5)-.4))
    c.add([bag(11.5, 7, 5, 1040+i).rot(z=a, x=t).at(x, y, surface(x, y)-1.6) for i, (x, y, a, t) in enumerate(((48, 41, 20, 12), (39, 48, -30, 15), (81, 52, 40, 20), (62, 46, -12, 25), (52, 55, 10, 20)))], k=.15)
    s.put(lantern().at(60, -3.8, 36), sign("DANGER", 18, 5.6, 3.1, 18, -9).at(76, -3.1, 27))
    level(c)
    return c, 260_000, caster(STRAIGHT, ENDS)


# --- 107 to 110: parapets, laid across the seam -----------------------------

LIP, SPREAD = -3.4, 27.0


def parapet(field, box, seed, crest=9.0):
    """Spoil bank whose section depends only on field(x, y), the distance back from the trench."""
    lo, hi = box
    c = Clay((*lo, 0), (*hi, 30), .22)
    c.brisk = True

    def bank(x, y, z):
        s = field(x, y)
        back = F(SPREAD)+F(1.6)*noise(x, y, F(0), 6, 2, seed)-F(1.5)
        fade = smoothstep(0, 1, (back-s)/F(17))
        top = F(.9)+F(crest)*fade*smoothstep(LIP, 3, s)+(F(.9)*noise(x, y, F(0), 6, 3, seed+1)+F(.25)*noise(x, y, F(0), 1.5, 2, seed+2))*smoothstep(0, .25, fade)
        return np.maximum((z-top)*F(.7), np.maximum(F(LIP+.4)-s, s-back))
    c.add(Shape(bank, [*lo, -1.2], [*hi, crest+4]))
    return c


def bag_line(c, a, b, seed, rows=3, gaps=(), inward=(0, 1)):
    """Courses of bags from a to b. Both ends finish on a joint or the same half bag."""
    a, b = V(a), V(b)
    d = b-a
    length = np.linalg.norm(d)
    turn, rng = np.degrees(np.arctan2(d[1], d[0])), np.random.default_rng(seed)
    n = int(np.ceil(length/12))
    for r in range(rows):
        for j in range(n+(r % 2)):
            t = (j+(0 if r % 2 else .5))/n
            if (r, j) in gaps:
                continue
            tidy = t < .01 or t > .99
            p = a+d*t+V(inward)*(.45+1.4*r+(0 if tidy else rng.uniform(-.4, .4)))
            c.add(bag(12.7, 8.2, 5.4, 7 if tidy else int(rng.integers(1e6)), (not tidy) and rng.random() < .2)
                  .rot(z=turn+(0 if tidy else rng.uniform(-5, 5)), x=0 if tidy else rng.uniform(-4, 4)).at(*p, -.2+4.45*r), k=.15)


def strip(c, x0=0.0, x1=120.0, y0=None, y1=None):
    def fit(body):
        body = body.trim_by_plane((1, 0, 0), x0+.05).trim_by_plane((-1, 0, 0), -x1+.05).trim_by_plane((0, 1, 0), LIP if y0 is None else y0)
        if y1 is not None:
            body = body.trim_by_plane((0, -1, 0), -y1+.05)
        return max(body.decompose(), key=lambda m: m.volume())
    return fit


def build_107():
    """Sandbag parapet, 120 mm."""
    c = parapet(lambda x, y: y+x*0, ((-1.5, -4.6), (121.5, 29)), 1041)
    bag_line(c, (0, 1.2), (120, 1.2), 1042, 3, gaps=((2, 3), (2, 6), (2, 7)))
    c.add(plank(34, 5.5, 1.5, 1043).rot(z=9).at(80, 14.5, 7.4), helmet(3.0).rot(x=-14, z=30).at(34, 13.5, 8.9))
    c.add([log(9, 1.3, 1044+i).rot(x=-14, y=a).at(x, 17, 2) for i, (x, a) in enumerate(((14, 10), (61, -8), (106, 14)))])
    c.add(skull(1.7).rot(z=20).at(43.5, 4.4, 13.0), [lathe([(.55, 0), (.55, 2.6), (.4, 3), (.4, 3.5), (0, 3.5)]).rot(y=90, z=a).at(x, y, 9.7) for x, y, a in ((52, 11, 20), (55, 12.6, 70), (50, 13.4, -30))])
    return c, 120_000, strip(c)


def build_108():
    """Wired parapet, 120 mm. The stakes are drilled for real wire."""
    c = parapet(lambda x, y: y-F(1.7)+x*0, ((-1.5, -4.6), (121.5, 30.5)), 1051, 9.0)
    # Low iron and board facing instead of bags.
    face = Wall(c, 0, -1.0, 0, 120)
    for i, (a, b, k) in enumerate(((0, 29, "boards"), (29, 62, "iron"), (62, 91, "boards"), (91, 120, "iron"))):
        face.put([q for q in _each(SKINS[k](a, b, -1, 11.4, 1052+i))])
    face.put([log(14, 2.0, 1056+i).at(u, -.3, 0) for i, u in enumerate((0, 29, 62, 91, 120))])
    bag_line(c, (26, 4.6), (62, 4.6), 1057, 1)
    rng = np.random.default_rng(1058)
    for i, x in enumerate((11, 35.5, 60, 84.5, 109)):
        p, q = V([x, 15.5, 2]), V([x+rng.uniform(-2, 2), 15.5+rng.uniform(-1.4, 1.4), 25.5])
        c.add(log(24, 1.7, 1060+i, .3).along(q-p).at(*p))
        c.add([s.scale(.6).along(q-p).at(*(p+(q-p)*.62)) for s in lashing(2.9, 4)])
        for t in (.5, .74, .92):
            m = p+(q-p)*t
            c.recess(rod(m-[3, 0, 0], m+[3, 0, 0], .62))
    # Slack barbed wire lying on the bank, printed solid.
    for k in range(3):
        path = []
        for x in np.arange(-2, 123, 4.0):
            y = 13.5+3.6*k+2.4*np.sin(x*.31+k*2)
            path.append((x, y, max(1.6, .9+9.0*float(smoothstep(0, 1, np.float32((27.2-y)/17)))+.55)))
        c.add(wire(path, .55), [rod((x-.7, y-.7, z-.2), (x+.7, y+.7, z+1.0), .36) for x, y, z in path[1:-1:2]])
    c.add(shell(2.1, 11).rot(x=38, z=-30).at(74, 20, 5.4), skull(1.8).rot(z=-20).at(47, 22, 5.2))
    return c, 125_000, strip(c)


def build_109():
    """Parapet round an outside corner of the foam. The arms reach 30 mm."""
    c = parapet(lambda x, y: np.minimum(x, y), ((-4.6, -4.6), (31.5, 31.5)), 1061)
    bag_line(c, (0, 1.2), (30, 1.2), 1062, 3, gaps=((1, 0),))
    bag_line(c, (1.2, 0), (1.2, 30), 1063, 3, gaps=((1, 0), (2, 1)), inward=(1, 0))
    c.add(bag(11.5, 8.2, 5.4, 1067).rot(z=-45).at(4.0, 4.0, 4.25), k=.15)
    c.add(bag(11, 9, 6, 1064).rot(z=45).at(3.6, 3.6, 12.2), log(15, 1.5, 1065).rot(x=-9, y=9).at(18, 18, 2))
    c.add(bag(11.5, 7.6, 5, 1066).rot(z=24).at(16, 12, 7.8), k=.15)

    def fit(body):
        body = body.trim_by_plane((-1, 0, 0), -29.95).trim_by_plane((0, -1, 0), -29.95).trim_by_plane((1, 0, 0), LIP).trim_by_plane((0, 1, 0), LIP)
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 70_000, fit


def build_110():
    """Parapet round an inside corner of the foam. The arms reach 30 mm."""
    c = parapet(lambda x, y: np.maximum(x, y), ((-31.5, -31.5), (29, 29)), 1071)
    bag_line(c, (0, 1.2), (-30, 1.2), 1072, 3, gaps=((2, 1),))
    bag_line(c, (1.2, 0), (1.2, -30), 1073, 3, inward=(1, 0))
    c.add(bag(12, 8.4, 5.6, 1074).rot(z=-45).at(3, 3, 3.6), bag(12, 8.4, 5.6, 1075).rot(z=-45).at(4.4, 4.4, 8.0))
    c.add(barrel(4.8, 12).rot(x=78, z=30).at(17, 14, 8.6), shell(2.0, 10).rot(y=82, z=-60).at(10, 19, 9.6), plank(18, 5, 1.5, 1076).rot(z=-62, y=5).at(15, -15, 7.6))

    def fit(body):
        body = body.trim_by_plane((1, 0, 0), -29.95).trim_by_plane((0, 1, 0), -29.95)
        body = body - md.Manifold.cube((60+LIP, 60+LIP, 70)).translate((-60, -60, -2))
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 90_000, fit


def build_111():
    """Sandbag parapet, 60 mm."""
    c = parapet(lambda x, y: y+x*0, ((-1.5, -4.6), (61.5, 29)), 1081)
    bag_line(c, (0, 1.2), (60, 1.2), 1082, 3, gaps=((2, 2),))
    c.add(crate(12, 7, 7, 1083).rot(z=11, x=-5).at(40, 14, 7.6), [q.rot(z=-18).at(17, 13, 9.0) for q in boots()], bag(11, 7.6, 5, 1084).rot(z=-30).at(29, 10, 8.2))
    c.add(rifle(22, 0).rot(x=62, z=24).at(33, 6.0, 13.2))
    return c, 70_000, strip(c, 0, 60)


# --- 124 to 126: ways in, across and nowhere ----------------------------------

FC_STEP, FC_FACE, FC_BACK = 15.0, 32.0, 46.0      # section of the FC-50 walls, 50 to 61


def build_124():
    """Mouth of a lane in the side of an FC-50 trench. Takes the place of 180 mm of wall."""
    c = Clay((-1.6, -1.6, 0), (181.6, FC_BACK+1.6, 62), .25)
    c.brisk = True
    region = union(rect(-10, -10, 190, FC_FACE), rect(65, 20, 115, 60))
    shell_core(c, region, 1211)
    left, right = Wall(c, 0, FC_FACE, 0, 60), Wall(c, 120, FC_FACE, 0, 60)
    dress(left, 0, 62, ["bags", ("boards", "iron", 30)], 1212)
    dress(right, -2, 60, [("boards", "wattle", 28), "bags"], 1213)
    west, east = Wall(c, 65, FC_FACE, 90, 16), Wall(c, 115, 48, -90, 16)
    dress(west, 0, 16, ["boards"], 1214, posts=False, rail=None)
    dress(east, 0, 16, ["boards"], 1215, posts=False, rail=None)
    for i, x in enumerate((65.5, 114.5)):
        corner_post(c, x, FC_FACE+.5, 1216+i, 3.7)
    # Fire steps stop either side of the mouth, faced with poles and boarded on top.
    for i, (a, b) in enumerate(((-2, 62), (118, 182))):
        c.add(block(b-a, 36, FC_STEP-.9, .2).at((a+b)/2, 19.6, 0))
        for j, z in enumerate((2.0, 5.3, 8.6, 11.9)):
            c.add(log(b-a, 1.7, 1220+i*9+j).rot(y=90).at(a, 1.75, z))
            c.add(log(33, 1.7, 1240+i*9+j).rot(x=-90).at(62-.5 if i == 0 else 118.5, .6, z))
        for x in np.arange(a+10, b-4, 17):
            c.add(log(13.6, 1.25, int(1250+x)).at(x, .9, 0))
        for j, x in enumerate(np.arange(a+2.7, b, 5.35)):
            c.add(plank(29.5, 5.0, 1.5, 1260+i*20+j).rot(z=90+(.7 if j % 3 else -.9)).at(x, 17.2, FC_STEP-1.5))
    way = rect(62, -10, 118, 60)
    h = mud(c, way, 1218, box=((60, -2), (120, 48)), bank=1.2)
    duckboard(c, (90, 0), (90, FC_BACK), 1219, snapped=(6,))
    litter(c, way, h, 1220, 12, (63, 1, 117, 44), lambda x, y: abs(x-90) > 19)
    # Finger boards on the posts. The low one points into the lane.
    left.put(sign("FIRE TRENCH", 24.4, 5.6, 2.35, 21, 1.5).at(46.6, -3.7, 33))
    right.put(sign("LOW ROAD", 21, 5.6, 2.7, 22, -2).at(13.2, -3.7, 31))
    left.put([q.at(15, -.9, 32) for q in shelf(17, 23, "tbck")], rifle(24, 0).rot(x=-6, y=4).at(27, -4.0, FC_STEP-.2))
    right.put(lantern().at(29, -3.9, 40), crate(12, 6.4, 7, 24).at(46, -3.6, FC_STEP-.3), helmet(2.7).at(46, -3.6, FC_STEP+7.4))
    cable(right, 0, 60, 41, 25, 1, 28)
    level(c)
    # Crest of bags, as high as the caps on the walls either side.
    for x0, seed in ((0, 1226), (120, 1227)):
        bags_ = Wall(c, x0, 0, 0, 60)
        rng = np.random.default_rng(seed)
        for j in range(6):
            if (x0, j) == (120, 2):
                continue
            u = (j+.5)*10
            bags_.put(bag(10.9, 9.6, 5.6, int(rng.integers(1e6)), j == 4).rot(z=0 if j in (0, 5) else rng.uniform(-4, 4)).at(u, 38.4, RIM-.7), k=.15)

    def fit(body):
        plan = md.CrossSection.square((180, FC_BACK-.2)) + md.CrossSection.square((60-.4, 1)).translate((60.2, FC_BACK-1))
        body = body ^ plan.extrude(62)
        for x in (18, 42, 138, 162):
            body = body - md.CrossSection([[(-2.6, 0), (0, -1.5), (2.6, 0), (0, 1.5)]]).translate((x, FC_BACK)).extrude(RIM-4).translate((0, 0, -1))
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 260_000, fit


def build_125():
    """Sap head: the end of a lane, with a mine gallery started in the face."""
    cells = [(0, 0)]
    c = lane(cells, 51)
    region = rect(-10, WALL, 51, 60-WALL)
    shell_core(c, region, 1221)
    n, s, e = Wall(c, 0, 60-WALL, 0, 51), Wall(c, 51, WALL, 180, 51), Wall(c, 51, 55, -90, 50)
    dress(n, 0, 51, [("boards", "earth", 26), "bags"], 1222)
    dress(s, 0, 51, ["bags", ("boards", "bags", 22)], 1223)
    e.put(earth(-1, 51, 2, 51, 1224, -.1))
    e.put(beam(56, 8.4, 3.4, 1225).rot(x=90).rot(z=90).at(-3, 2.3, RIM-1.6))
    # The gallery: a black hole behind a pitched frame, so nothing needs support.
    hole = outline([(-8.5, 0), (8.5, 0), (8.5, 18), (0, 26.5), (-8.5, 18)])
    e.cut(slab(hole, 13, .1).at(25, 0, 5.6))
    e.put([beam(24, 3.2, 3.4, 1226+i).at(25+q*10, -.6, 2) for i, q in enumerate((-1, 1))])
    e.put([beam(17.4, 3.4, 3.4, 1236+q).along((-q*11.6, 0, 11.9)).at(25+q*11.8, -.7, 21.6) for q in (-1, 1)])
    e.put([rod((25+q*7.6, 5.4, 4), (25+q*7.6, 5.4, 25.5), 1.0) for q in (-1, 1)])
    # Broken face at the back, with the last candle and a wedge of spoil.
    e.put([ball(3.4, 2.4, 2.8).rough(.7, 2.2, 1240+i).at(x, 6.8, z) for i, (x, z) in enumerate(((19, 8), (25.5, 11), (31, 8.5), (21.5, 15.5), (29, 17), (25, 21.5)))], k=.6)
    e.put(candle(3.2, .85, 4).at(29.8, 3.0, 5.4), plank(13, 3.2, 1.3, 1246).rot(y=9).at(22.4, 2.2, 5.4))
    h = mud(c, region, 1228)
    duckboard(c, (0, 30), (40, 30), 1229, snapped=(3,))
    litter(c, region, h, 1230, 14, (2, 2, 52, 58))
    e.put(sign("SILENCE", 17, 5.6, 3.1, 26).at(25, -2.3, 38))
    # Spoil going out, tools going in, and the canary.
    c.add([bag(11, 7.4, 5, 1231+i, i == 2).rot(z=a).at(x, y, z) for i, (x, y, z, a) in enumerate(((44, 48.5, 4, 82), (36.5, 49.5, 4, 74), (41, 49, 8.4, 80)))], k=.15)
    e.put(pick(22).rot(x=-6, y=-4).at(42.5, -3.4, 4.6))
    s.put(shovel(22).rot(x=-7, y=4).at(17, -4.2, 5), candle(3.4, .9, 3).at(33.4, -2.0, 28.2), [q.at(35, -.9, 27) for q in shelf(12, 27, "tb")])
    cage = lathe([(2.5, 0), (2.7, .4), (2.7, 5.2), (2.2, 6.8), (1.1, 8), (.5, 8.6), (0, 8.7)])
    cage = cage.carve(lambda x, y, z: F(-.45)*(np.sin(np.arctan2(y, x)*F(9)) < .25)*(z > .9)*(z < 6.4), .5)
    n.put(blend(.1, cage, ring(.8, .32).rot(x=90).at(0, 0, 9.3), rod((0, 0, 9.8), (0, 3.8, 11), .7)).at(39, -4.0, 27))
    n.put(bucket(2.7, 5.6).at(9, -3.6, 4.3))
    level(c)
    return c, 150_000, caster(cells, [((0, 0), "w")])


def build_126():
    """Footbridge over a lane. Stands on the foam in a 60 mm gap in the parapets."""
    c = Clay((-25, -1, 0), (25, 109, 24), .22)
    c.brisk = True
    half, length = 21.5, 108.0
    # Solid under the boards, so the flat side goes on the bed and nothing bridges.
    c.add(block(2*half, length-2, 2.6, .3).at(0, length/2, 0))
    rng = np.random.default_rng(1231)
    pitch = length/20
    for i in range(20):
        w, y = 2*half+rng.uniform(-1.2, 1.6), (i+.5)*pitch
        s = plank(w, pitch*rng.uniform(.84, .91), 4.2, 1240+i).rot(z=rng.uniform(-1.3, 1.3)*(0 < i < 19)).at(rng.uniform(-.5, .5), y, rng.uniform(-.12, .12))
        if i in (7, 13):         # boards broken off short at one side
            q = rng.uniform(9, 14)*(1 if i == 7 else -1)
            s = s - Shape(lambda x, yy, z, q=q: np.maximum((F(q)-x)*F(np.sign(q))+F(1.8)*noise(x, yy, z, 1.0, 2, 5), F(2.6)-z), [min(q, 40*np.sign(q))-3, y-5, 2], [max(q, 40*np.sign(q))+3, y+5, 9])
        c.add(s)
        c.add([ball(.5).at(x, y+rng.uniform(-.8, .8), 4.2) for x in (-15, 15)])
    c.add([log(length-1, 1.7, 1262+i).rot(x=-90).at(q*(half-1.9), .5, 4.7) for i, q in enumerate((-1, 1))])
    # Drilled stakes: thread wire or string through for the handrail.
    for i, (q, y) in enumerate(((-1, 9), (-1, 39), (-1, 69), (-1, 99), (1, 9), (1, 39), (1, 99))):
        top = 21.5+rng.uniform(-1.2, .8)
        c.add(log(top, 1.9, 1270+i, .3).rot(x=rng.uniform(-1.5, 1.5)).at(q*(half-1.9), y, 0), [s.at(q*(half-1.9), y, 9.4) for s in lashing(2.1, 3)])
        for z in (13.4, 18.2):
            c.recess(rod((q*(half-1.9), y-3.4, z), (q*(half-1.9), y+3.4, z), .62))
    # Ends bedded in the dirt with a bag at each corner.
    for i, (x, y) in enumerate(((-13.6, 4.2), (13.6, 4.2), (-13.6, 103.8), (13.6, 103.8))):
        if i != 1:
            c.add(ball(6, 3.4, 1.6).rough(.4, 2, i).at(x*.6, y, 4), k=.8)
    c.add(plank(24, 5, 1.4, 1290).rot(z=74).at(-6, 40, 4.0))
    c.add([lathe([(.55, 0), (.55, 2.6), (.4, 3), (.4, 3.5), (0, 3.5)]).rot(y=90, z=a).at(x, y, 4.5) for x, y, a in ((4, 62, 20), (9, 66, 130), (-9, 74, 75))])

    def fit(body):
        body = body ^ md.Manifold.cube((50, length, 30)).translate((-25, 0, 0))
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 110_000, fit


DEEP = [
    ("94_deep_straight_wattle.stl", build_94),
    ("95_deep_straight_iron.stl", build_95),
    ("96_deep_straight_flooded.stl", build_96),
    ("97_deep_ladder_60mm.stl", build_97),
    ("98_deep_corner.stl", build_98),
    ("99_deep_dogleg.stl", build_99),
    ("100_deep_t_junction.stl", build_100),
    ("101_deep_steps.stl", build_101),
    ("102_deep_fire_bay.stl", build_102),
    ("103_deep_dugout.stl", build_103),
    ("104_deep_log_roof.stl", build_104),
    ("105_deep_gun_pit.stl", build_105),
    ("106_deep_cave_in.stl", build_106),
    ("107_deep_parapet_bags.stl", build_107),
    ("108_deep_parapet_wire.stl", build_108),
    ("109_deep_parapet_outer_corner.stl", build_109),
    ("110_deep_parapet_inner_corner.stl", build_110),
    ("111_deep_parapet_half.stl", build_111),
    ("124_deep_junction_fc50.stl", build_124),
    ("125_deep_sap_head.stl", build_125),
    ("126_deep_footbridge.stl", build_126),
]


if __name__ == "__main__":
    run(DEEP)
