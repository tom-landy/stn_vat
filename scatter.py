"""Scatter, obstacles and objectives: 08-14, 34-39 and 134-143, modelled in sculpt.py clay.

    python3 scatter.py            build everything
    python3 scatter.py 09 139     build chosen pieces

Every piece stands on churned ground that thins to a 0.9 mm edge, so it sits down into a
battlefield instead of on a plinth. Origin at the middle, millimetres, fronts face -y.
"""
import math
import sys
import time

import numpy as np

from deep_cut import (bag, barrel, beam, boots, bottle, bucket, crate, fitted, footprints, hand, helmet, hung_shell, lantern, lashing,
                      litter, log, poster, sign, tin)
from deep_cut import shovel as thin_shovel
from generate_trench_kit import export_stl
from iron_knell import boot, candle, plank, saint, scroll, skull, spoked_wheel, stone, wall
from iron_knell_warband import rifle as thin_rifle
from sculpt import F, Clay, Shape, ball, blend, block, curve, lancet, lathe, noise, outline, ring, rod, slab, smoothstep, wire
from townhouse_sculpt import compact, heap, pier


def V(*v):
    return np.array(v, float)


def disc(r, n=48):
    a = np.linspace(0, 2*np.pi, n, endpoint=False)
    return np.column_stack([r*np.cos(a), r*np.sin(a)])


def rock(s, seed=0):
    """Weathered lump, never quite a block."""
    return block(s*1.4, s*1.05, s*.95, s*.3).rough(s*.24, s*.75, seed)


class Patch(Clay):
    """Clay with a ragged piece of churned ground in it, and a feel for how high that ground is."""

    def __init__(self, w, d, high, seed, step=.22, mud=2.7, shape=None, wet=.42, feather=10.0, rag=2.6, prints=5, scraps=12, clear=None):
        super().__init__((-w/2-1, -d/2-1, 0), (w/2+1, d/2+1, high), step)
        self.brisk, self.rng = True, np.random.default_rng(seed)
        a, b = w/2-rag, d/2-rag

        def inside(x, y):
            q = ((np.abs(x)/F(a))**F(2.5)+(np.abs(y)/F(b))**F(2.5))**F(.4)
            return (1-q)*F(min(a, b))+F(rag)*noise(x, y, F(0), 17, 2, seed)

        def height(x, y):
            s = inside(x, y)
            rise = smoothstep(0, feather, s)
            h = F(.9)+F(mud-.9)*rise+(F(1.0)*noise(x, y, F(0), 10, 2, seed+1)+F(.85)*np.abs(noise(x, y, F(0), 4.2, 2, seed+5))+F(.42)*noise(x, y, F(0), 1.7, 2, seed+2))*smoothstep(.3, 4, s)
            pool = smoothstep(wet, wet+.1, noise(x, y, F(0), 14, 1, seed+3))*smoothstep(4, 7, s)
            h = h+(F(mud-.75)-h)*pool
            if shape:
                h = shape(x, y, s, h)
            return np.maximum(h, F(.8))
        self.height, self.inside = height, inside
        self.add(Shape(lambda x, y, z: np.maximum((z-height(x, y))*F(.75), -inside(x, y)), [-w/2, -d/2, -2], [w/2, d/2, high]))
        if prints:
            spots = []
            for _ in range(prints*20):
                x, y = self.rng.uniform(-a, a), self.rng.uniform(-b, b)
                if float(inside(*np.float32([[x], [y]]))[0]) > 7 and (clear is None or clear(x, y)):
                    spots.append((x, y, self.rng.uniform(0, 360)))
                if len(spots) == prints:
                    break
            footprints(self, spots, height)
        if scraps:
            litter(self, lambda x, y: -inside(x, y), height, seed+4, scraps, (-a, -b, a, b), clear or (lambda x, y: True))

    def z(self, x, y):
        return float(self.height(np.float32([x]), np.float32([y]))[0])

    def put(self, what, x, y, dz=-.4, turn=0.0, k=0.0):
        """Set something down on the ground."""
        z = self.z(x, y)+dz
        for s in ([what] if isinstance(what, Shape) else what):
            self.add(s.rot(z=turn).at(x, y, z), k=k)
        return z

    def stones(self, spots, size=3.0):
        for i, (x, y) in enumerate(spots):
            s = size*self.rng.uniform(.7, 1.3)
            self.put(rock(s, i).rot(*self.rng.uniform(-18, 18, 2), self.rng.uniform(0, 180)), x, y, -.8)


# --- shared props, stout enough to survive a game bag -----------------------------

def rifle(length=24.0, bayonet=0):
    return thin_rifle(length, bayonet).grow(.3)


def shovel(length=24.0):
    return thin_shovel(length).grow(.32)


def pick(length=22.0):
    head = wire(curve([(-6, 0, length-2.6), (-3, 0, length-.6), (0, 0, length), (3, 0, length-.6), (6, 0, length-2.6)], 12), [.7]+[1.0]*11+[.7])
    return blend(.2, rod((0, 0, 0), (0, 0, length+.8), 1.1), head, ball(1.4).at(z=length))


# --- pieces of kit -------------------------------------------------------------

def sacks(c, spots, rows, seed, gaps=(), lift=0.0):
    """Courses of bags along a path. spots(t) gives (x, y, angle in degrees); rows gives the bags in each course."""
    rng = np.random.default_rng(seed)
    n = rows[0]
    for r, m in enumerate(rows):
        for j in range(m):
            if (r, j) in gaps:
                continue
            x, y, a = spots((j+.5+(n-m)/2)/n)
            z = c.z(x, y)-.9 if r == 0 else base+lift+4.35*r
            if r == 0 and j == 0:
                base = z
            c.add(bag(12.8, 8.4-.35*r, 5.35, int(rng.integers(1e6)), rng.random() < .3)
                  .rot(x=rng.uniform(-5, 5), y=rng.uniform(-4, 4), z=a+rng.uniform(-6, 6)).at(x, y, z if r else base), k=.15)
    return base


def round_shell(r=4.6, h=30.0, seed=0):
    """Heavy shell standing on its base, nose up: driving bands, fuse and a lifting eye."""
    p = [(r*.94, 0), (r, .5), (r, h*.1), (r*1.07, h*.115), (r*1.07, h*.16), (r, h*.175), (r, h*.52), (r*.97, h*.64), (r*.82, h*.77),
         (r*.52, h*.9), (r*.42, h*.915), (r*.42, h*.94), (r*.26, h*.985), (r*.18, h), (0, h)]
    body = lathe(p).carve(lambda x, y, z: F(-.16)*(np.sin(np.arctan2(y, x)*F(14)) > .1)*(np.abs(z-F(h*.137)) < h*.02), .3)
    return blend(0, body, ring(r*.99, .24).at(z=h*.5), ring(r*.44, .3).at(z=h*.9))


def drum(r=7.4, h=22.0, seed=0, dents=True):
    """Pressed-steel oil drum with rolling hoops, bungs and dents."""
    p = [(r*.98, 0), (r*1.02, .3), (r*1.02, 1.1), (r*.95, 1.8), (r*.95, h*.31), (r*1.03, h*.35), (r*.95, h*.39), (r*.95, h*.61),
         (r*1.03, h*.65), (r*.95, h*.69), (r*.95, h-1.8), (r*1.02, h-1.1), (r*1.02, h), (r*.92, h), (r*.92, h-.9), (0, h-.9)]
    body = lathe(p).carve(lambda x, y, z: -F(.9 if dents else .2)*np.maximum(noise(x, y, z, 7, 1, seed)-F(.25), 0)-F(.12)*np.maximum(noise(x, y, z, 1.1, 2, seed+1), 0), 1)
    return blend(0, body, lathe([(1.5, 0), (1.5, .9), (1.1, 1.2), (0, 1.2)]).at(r*.5, 0, h-1.1), lathe([(.9, 0), (.9, .8), (0, .8)]).at(-r*.55, 0, h-1.1))


def can(seed=0, h=11.5):
    """Petrol can: pressed cross, handle and a screw cap."""
    side = block(9, 4.4, h, .7).rough(.12, 2, seed)
    x = [rod((s*3, q*2.2, 2.2), (-s*3, q*2.2, h-2.6), .5) for s in (-1, 1) for q in (-1, 1)]
    return blend(0, side, *x, lathe([(1.3, 0), (1.3, 1.6), (1, 2), (0, 2)]).at(-2.9, 0, h-.2), wire([(-.6, 0, h-.4), (0, 0, h+1.5), (3.1, 0, h+1.5), (3.8, 0, h-.4)], .62))


def girder(length, w=6.0, d=6.0, web=1.5, lip=1.55, seed=0):
    """Rolled steel joist along +z, rusted, with a sheared end."""
    def fn(x, y, z):
        a = np.maximum(np.abs(np.abs(y)-F(d/2-lip/2))-F(lip/2), np.abs(x)-F(w/2))
        b = np.maximum(np.abs(x)-F(web/2), np.abs(y)-F(d/2))
        flat = np.minimum(a, b)+F(.2)*np.maximum(noise(x, y, z, 1.4, 2, seed), 0)
        return np.maximum(flat, np.maximum(-z, z-F(length)+F(1.1)*noise(x, y, F(seed), 2.4, 2, seed)))
    return Shape(fn, [-w/2-.3, -d/2-.3, 0], [w/2+.3, d/2+.3, length+1])


def rivet_row(a, b, n, r=.6):
    a, b = V(*a), V(*b)
    return [ball(r).at(*(a+(b-a)*t)) for t in np.linspace(0, 1, n)]


def wheel(r, spokes=10, thick=2.6, seed=0, lost=()):
    """Wooden cart wheel in the x-z plane, centred on its hub, with an iron tyre."""
    rim = Shape(lambda x, y, z: np.maximum(np.abs(np.sqrt(x*x+z*z)-F(r-1.5))-F(1.5), np.abs(y)-F(thick/2))-F(.1)*noise(x, y, z, 1.1, 2, seed), [-r-.2, -thick/2-.2, -r-.2], [r+.2, thick/2+.2, r+.2])
    tyre = Shape(lambda x, y, z: np.maximum(np.abs(np.sqrt(x*x+z*z)-F(r-.1))-F(.45), np.abs(y)-F(thick/2+.2)), [-r-.5, -thick/2-.2, -r-.5], [r+.5, thick/2+.2, r+.5])
    parts = [rim, tyre, lathe([(2.3, -thick), (2.6, -thick*.5), (2.6, thick*.5), (2.3, thick), (1.2, thick+.5), (1.2, thick+1), (0, thick+1)]).rot(x=90)]
    for i in range(spokes):
        if i not in lost:
            a = 2*np.pi*(i+.5)/spokes
            parts.append(rod((0, 0, 0), ((r-1.5)*math.cos(a), 0, (r-1.5)*math.sin(a)), .95, .8))
    return blend(.15, *parts)


def cloth(l, w, h, seed, flare=1.6, fold=.9):
    """Tarpaulin thrown over a box and hanging in folds to the ground."""
    def folds(x, y, z):
        around = np.where(np.abs(x)*F(w) > np.abs(y)*F(l), y, x)
        low = 1-z/F(h)
        return (F(flare)+F(fold)*np.sin(around*F(1.15)+F(2)*noise(x, y, F(0), 9, 1, seed)))*np.clip(low, 0, 1)+F(.35)*noise(x, y, z, 5, 2, seed+1)
    return block(l, w, h, 1.1).carve(folds, flare+fold+.4)


def timber_cross(h, arm, w=3.2, seed=0, brace=True):
    """Grave cross knocked up from trench timber. The braces under the arms keep it printable."""
    parts = [beam(h, w, w*.85, seed), beam(arm*2, w*.92, w*.8, seed+1).rot(y=90).at(-arm, -.35, h*.7)]
    if brace:
        parts += [rod((s*w*.3, -.2, h*.7-arm*.86), (s*arm*.84, -.2, h*.7-.6), 1.0) for s in (-1, 1)]
    return blend(0, *parts, *[s.scale(.72).rot(y=40*q).at(0, 0, h*.7-.6) for q in (-1, 1) for s in lashing(w*1.0, 2, .9)])


def barbed(points, r=.85, seed=0, pitch=4.2):
    """Fence wire with a twist and four-point barbs."""
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    out = [wire(points, r)]
    for i, t in enumerate(np.arange(pitch*.7, s[-1]-1.5, pitch)):
        q = V(*[np.interp(t, s, p[:, j]) for j in range(3)])
        a = i*1.9+seed
        d = V(math.cos(a), math.sin(a), 1.0)*1.05
        e = V(math.cos(a+1.6), math.sin(a+1.6), 1.0)*1.05
        out += [rod(q, q+d*1.25, .42, .36), rod(q, q+V(-d[0], -d[1], d[2])*1.25, .42, .36), rod(q, q+e*1.25, .42, .36)]
    return out


# --- 08-14 ----------------------------------------------------------------------

def build_08():
    """Sandbag barricade, bowed towards the enemy, with a firing notch and what the garrison left behind it."""
    c = Patch(98, 44, 33, 801, clear=lambda x, y: y > 6)
    bow = lambda y0, w: (lambda t: ((t-.5)*w, y0+30*(t-.5)**2, math.degrees(math.atan(60*(t-.5)/w))))
    sacks(c, bow(-10.5, 78), [6, 4], 802, {(1, 2)})
    base = sacks(c, bow(-3, 84), [7, 6, 7, 6, 4], 803, {(4, 1), (4, 2), (3, 5), (2, 6)}, 0)
    # A bag that took a round, still running out.
    c.put(ball(5.4, 4.2, 2.4).rough(.35, 1.6, 804), 27, -14.5, -.7, k=.8)
    for i, (x, tilt) in enumerate(((-27, 4), (0, -2), (25, 5))):
        y = 4.2+30*(x/84)**2
        c.add(log(29-2*i, 1.75, 805+i).rot(x=5, y=tilt).at(x, y+2.0, .6))
    c.add([plank(53, 4.2, 1.7, 808+i).rot(x=90).at(-1.5, 6.4, 7.4+5.2*i) for i in range(2)])
    c.add(rifle(27, 0).rot(z=180).rot(x=16, y=-5).at(13, 14.4, 2.4), rifle(26, 0).rot(z=180).rot(x=17, y=6).at(18.5, 14.8, 2.4))
    c.add(helmet(3.1).rot(x=8, z=30).at(16, .8, base+21.6))
    c.put(crate(14, 8, 7, 811, False).rot(z=-12), -13, 13.5)
    c.add([rod((-18.5+2.7*i, 11.6-.55*i, 7), (-17.9+2.7*i, 14.6-.55*i, 9.6), 1.0, .8) for i in range(5)])
    c.put(tin(1.5, 3.4), -25, 13), c.put(bottle(6), -28, 12, -.3)
    return c, 85_000


def build_09():
    """Shell crater. A 32 mm base stands on the floor, and the lip is high enough to lie behind."""
    rng = np.random.default_rng(901)
    waves = rng.uniform(0, 6.28, 5)

    def shape(x, y, s, h):
        a = np.arctan2(y, x)
        r = np.sqrt((x/F(1.16))**2+(y+F(1))**2)
        lip = F(33)+F(2.2)*np.sin(2*a+F(waves[0]))+F(1.6)*np.sin(5*a+F(waves[1]))+F(1.8)*noise(x, y, F(3), 9, 2, 903)
        crest = F(15.5)+F(4.2)*np.sin(3*a+F(waves[2]))+F(2.8)*noise(x, y, F(5), 12, 1, 904)
        bowl = smoothstep(.48, 1.0, r/lip)
        slump = F(.9)*np.abs(np.sin(bowl*F(7)+F(2)*noise(x, y, F(1), 10, 1, 905)))*bowl*(1-bowl)*4
        inner = F(2.1)+(crest-F(2.1))*bowl-slump
        spray = F(1.5)*np.abs(noise(np.cos(a)*F(13), np.sin(a)*F(13), r*F(.05), 1.6, 2, 906))
        fall = np.clip((r-lip)/np.maximum(s+(r-lip), F(1)), 0, 1)
        outer = F(.9)+(crest-F(.9))*(1-fall)**F(1.55)+spray*fall*(1-fall)*4
        clod = F(.95)*noise(x, y, F(2), 3.6, 3, 907)+F(.35)*noise(x, y, F(2), 1.2, 2, 908)
        out = np.where(r < lip, inner, outer)+clod*smoothstep(.35, .6, r/lip)*smoothstep(.2, 3, s)
        still = F(2.35)+F(.1)*np.sin(np.sqrt((x-F(8))**2+(y-F(5))**2)*F(2.3))
        return np.where((out < 2.45) & (r < lip*F(.8)), still, out)
    c = Patch(124, 106, 31, 902, .24, shape=shape, prints=0, scraps=26, clear=lambda x, y: math.hypot(x/1.16, y) > 30)
    c.stones([(math.cos(a)*r*1.16, math.sin(a)*r) for a, r in zip(rng.uniform(0, 6.28, 26), rng.uniform(26, 44, 26))], 2.9)
    # Boards someone laid to climb out, and what the shell dug up.
    for i, (x, y) in enumerate(((-27, 6), (-26.5, 11), (-25.6, 16))):
        c.add(plank(31, 4.4, 1.9, 910+i).rot(y=30, z=7*i-6).at(x, y-3, 9.2))
    c.add(round_shell(4.4, 25).rot(y=-146, z=35).at(29.5, 21, 25.5))
    c.add(ball(7, 7, 4).rough(.7, 2, 915).at(28, 20, 12.5), k=1.2)
    c.add(log(30, 2.1, 916).rot(y=52, z=-60).at(3, -21, 5))
    for i in range(7):
        a = 3.6+i*.33
        p = V(math.cos(a)*36, math.sin(a)*31, 0)
        q = c.z(p[0], p[1])
        c.add(wire(curve([(*p[:2], q-1.4), (*(p[:2]*.93), q-.4), (*(p[:2]*(.84-.02*(i % 3))+rng.uniform(-3, 3, 2)), q-5.5)], 9), .85))
    c.put(helmet(3.3).rot(x=158, z=20), 13, 13, 2.6), c.put(skull(2.3).rot(x=-18, z=35), -16, -15, -.6)
    c.put(hand().scale(1.4).rot(z=-30, y=14), -5, 26, 1.0)
    return c, 130_000


def build_10():
    """Double-apron wire fence. Every strand runs downhill at 45 degrees or more, so it prints as real wire."""
    c = Patch(114, 50, 31, 1001, .2, prints=6, scraps=10)
    rng = np.random.default_rng(1002)
    xs = [-42, -21, 0, 21, 42]
    tops = []
    for i, x in enumerate(xs):
        t = 26+rng.uniform(-1.5, 1)
        lean = rng.uniform(-2.5, 2.5)
        z = c.z(x, 0)
        if i % 2:                     # steel corkscrew picket
            c.add(rod((x, 0, 0), (x, 0, t), 1.05), [ring(1.6, .62).rot(x=52, z=90*k).at(x, 0, t*q) for k, q in enumerate((.32, .56, .8))])
            tops.append(V(x, 0, t-1.4))
        else:
            c.add(log(t+1, 1.75, 1003+i, .3).rot(y=lean).at(x, 0, .3))
            c.add([s.scale(.62).at(x+math.sin(math.radians(lean))*t*.84, 0, t*.84) for s in lashing(3.0, 3)])
            tops.append(V(x+math.sin(math.radians(lean))*(t-1.4), 0, t-1.6))
        c.put(ball(4.4, 4.0, 2.2).rough(.4, 2, i), x, 0, -.4, k=1)
        # Drilled for real wire as well.
        for q in (.42, .66):
            c.recess(rod((x-4, .1, t*q), (x+4, .1, t*q), .55)) if not i % 2 else None
    pegs = {s: [V(x+rng.uniform(-1.5, 1.5), s*((15 if abs(x) > 40 else 18)+rng.uniform(-1, 1)), 0) for x in (-44, -31, -10.5, 10.5, 31, 44)] for s in (-1, 1)}
    for s, row in pegs.items():
        for i, p in enumerate(row):
            p[2] = c.z(p[0], p[1])
            c.add(beam(6.4, 2.0, 1.8, i).rot(x=s*16).at(p[0], p[1], p[2]-1))
            p[2] += 2.0
        for i, top in enumerate(tops):
            for j in (i, i+1):
                if (s, i, j) in ((-1, 3, 4), (1, 1, 1)):    # cut by somebody
                    continue
                low = row[j]
                c.add(barbed([top-V(0, 0, 2.2*(j-i)), (top+low)/2-V(0, 0, .5), low], .85, i+j))
    for i in range(4):               # strands along the line, dipping from each post to the foot of the next
        a, b = (tops[i], tops[i+1]) if i % 2 else (tops[i+1], tops[i])
        c.add(barbed([a-V(0, 0, 1), V(b[0], b[1], 4)], .85, i))
    # A cut strand sprung back on itself and a spare coil.
    c.add([ring(5.0-.35*i, .62).rot(x=5*(-1)**i).at(33-.3*i, -9.5, c.z(33, -9.5)+.5+1.05*i) for i in range(4)])
    c.put(helmet(3).rot(x=20), -5, -12, -.6), c.put(skull(2.0).rot(z=20), 12, 9, -.4)
    return c, 105_000


def build_11():
    """Supply dump: crates on dunnage, one broken open, one under a tarpaulin."""
    c = Patch(84, 62, 37, 1101, clear=lambda x, y: abs(x) > 28 or y < -18)
    for i, x in enumerate((-18, 0, 18)):
        c.add(beam(40, 4.2, 3.6, 1102+i).rot(x=-90).at(x, -17, 2.8+.8))
    big = lambda seed, lid=True: crate(29, 15, 11.5, seed, lid)
    mark = lambda text, w=17, size=4.2: slab(fitted(text, w, size), 1.5, .05)
    c.add(big(1106).at(-14.5, 6.5, 4.6), mark("75 MM").at(-14.5, -1.2, 7.9))
    c.add(big(1107).rot(z=4).at(-13.5, 7, 16.6), mark("AMEN").rot(z=4).at(-13, -.7, 20.1))
    c.add(crate(18, 11, 8, 1108).rot(z=-16).at(-16, 7.4, 28.6))
    # Tarpaulin roped over the other stack.
    c.add(cloth(27, 23, 24, 1109).at(17.5, 5.5, 3.2))
    for x in (9.5, 25.5):
        c.add(wire([(x, -8.6, 4), (x, -6.6, 24), (x, -5, 27.6), (x, 5.5, 27.9), (x, 16, 27.6), (x, 17.8, 24), (x, 19.6, 4)], .75))
    # Broken-open box of shells in front.
    box = crate(25, 13, 9.5, 1110, False)-block(21.5, 9.6, 9, .2).at(z=3)
    c.add([s.rot(z=8).at(-13, -15.5, 2.8) for s in (box, *[round_shell(2.1, 19).rot(y=90).at(-9.8, y, 6.3+(i % 2)*.4) for i, y in enumerate((-3, 1.4, 4.2))], block(20, 9, 1.4, .1).at(z=3))])
    c.add(plank(25, 13, 1.7, 1111).carve(lambda x, y, z: F(-.5)*(np.abs(np.mod(y, F(4.4))-F(2.2)) < .25)).rot(x=62).rot(z=3).at(11, -11.5, 6.8+3))
    c.put(can(1112).rot(z=-24), 31, -13), c.put(can(1113).rot(z=12), 25.5, -18.5)
    c.put(tin(2, 4.6), 5.5, -20), c.put(tin(2, 4.6).rot(x=90, z=30), 12.5, -21, 1.4)
    return c, 100_000


def build_12():
    """Soldiers' graves: timber crosses, a rifle for one with no timber left, and one still open."""
    def shape(x, y, s, h):
        for gx, gy, l in ((-23, 3, 1), (0, 6, 1.1)):
            q = np.sqrt(((x-F(gx))/F(7.6))**2+((y-F(gy))/F(14*l))**2)
            h = h+F(4.6)*np.clip(1-q**2, 0, 1)*(1+F(.25)*noise(x, y, F(4), 3, 3, 1202))
        spoil = np.sqrt(((x-F(37))/F(6))**2+((y-F(2))/F(14))**2)
        return h+F(7)*np.exp(-F(1.7)*spoil**2)*(1+F(.3)*noise(x, y, F(4), 3, 3, 1203))*smoothstep(0, 5, s)
    c = Patch(92, 62, 53, 1201, shape=shape, mud=5.0, prints=0, scraps=14, clear=lambda x, y: y < -12)
    c.cut(block(12.5, 27, 9, .7).rough(.5, 3, 1204).at(22, 1, 1.4))
    c.add(block(9.4, 23, 2.2, .3).carve(lambda x, y, z: F(-.35)*(np.abs(np.mod(x, F(3.1))-F(1.5)) < .2)).at(22, 1, 1), timber_cross(13, 3.4, 1.7, 1205, False).rot(x=90).at(22, 8, 3.4))
    c.add(timber_cross(45, 11.5, 4.2, 1206).rot(y=-3).at(0, 22, 1), timber_cross(32, 8.6, 3.3, 1207).rot(y=5, x=-2).at(-23, 18.5, 1))
    c.add(helmet(3.9).rot(x=6, y=-3).at(-2.4, 22, 44.4))
    c.add(sign("KNOWN TO GOD", 21, 5.4, 2.5, 8).at(-1.4, 20.2, 27.4))
    # Rifle and helmet at the head of the open one.
    c.add(rifle(30, 0).rot(x=180).at(22, 19.6, 30.5), ball(4, 4, 3).rough(.5, 2, 1208).at(22, 19.6, 3.5), helmet(3.7).rot(x=9).at(22, 19.2, 28.2))
    c.add(shovel(27).rot(x=-12, y=-13).at(38, 3, 6.5))
    slab_ = outline([(-6, 0), (6, 0), (6, 12), (4.4, 15.2), (0, 16.6), (-4.4, 15.2), (-6, 12)])
    c.add(blend(0, slab(slab_, 3.6, .5).rough(.2, 2, 1209), skull(1.9).at(0, -1.7, 9.4), slab(fitted("R.I.P", 8.6, 3), 1.2, .05).at(0, -1.8, 4)).rot(x=-7, y=4).at(-38, 5, 2.4))
    for i, (x, y, h) in enumerate(((-4.4, -10.5, 5), (-1.6, -12, 3.6), (1.5, -10.8, 6), (-25, -13, 4), (-21.6, -13.8, 5.6))):
        c.put(candle(h, 1.2, i), x, y)
    c.put(boots(), -31, -13, turn=20), c.put([ring(3.2, .7).at(z=.6), *[ball(.85).at(3.2*math.cos(a), 3.2*math.sin(a), 1) for a in np.arange(0, 6.2, .52)]], 8.4, 15, -.1)
    return c, 95_000


def build_13():
    """Heavy shells stacked on dunnage, with fuses, wicker carriers and a sack truck."""
    c = Patch(88, 62, 40, 1301, clear=lambda x, y: y < -14 or abs(x) > 33)
    for i, x in enumerate((-33, -9)):
        c.add(beam(40, 4.6, 3.8, 1302+i).rot(x=-90).at(x, -16.5, 4.4))
        c.add(block(4.4, 5, 7.5, .3).at(x, -15.6, 5), block(4.4, 5, 7.5, .3).at(x, 21.6, 5))
    r = 5.6
    for row, n in enumerate((3, 2, 1)):
        for j in range(n):
            y = 3+(j-(n-1)/2)*r*2.04
            flip = (row+j) % 2
            c.add(round_shell(r, 36, j).rot(y=-90 if flip else 90).at(-3 if flip else -39, y, 5.8+r+row*r*1.74))
    for i, (x, y, h) in enumerate(((10, 13, 32), (22.5, 15, 32), (34, 9, 30), (15.5, 2.5, 32))):
        c.put(round_shell(5.2, h, i), x, y, -.6)
    # Wicker carrier with a shell in it.
    def weave(x, y, z):
        row = np.floor(z/F(1.5))
        return F(.3)*np.sin(np.arctan2(y, x)*F(16)+F(np.pi)*np.mod(row, 2))-F(.25)*(np.abs(z/F(1.5)-row-F(.5)) > .4)
    basket = lathe([(6.3, 0), (6.5, 17), (6.9, 17.3), (6.9, 18.6), (5, 18.6), (5, 16), (0, 16)]).carve(weave, .7)
    c.put([basket, round_shell(4.3, 28, 5).at(z=1.5)], 29, -4, -.5)
    box = crate(17, 11, 7, 1306, False)-block(13.8, 7.8, 6, .2).at(z=3.4)
    c.put([box, *[lathe([(1.35, 0), (1.35, 1.6), (.9, 2.6), (.5, 4.2), (0, 4.4)]).at(x, y, 3) for x in (-5, -1.7, 1.7, 5) for y in (-2, 2)]], 13, -16, turn=-9)
    c.put(plank(16, 10, 1.4, 1307), 27, -17.5, -.2, 12)
    c.add(log(22, 1.7, 1308).rot(y=90).at(-30, -21.5, 3.6))
    c.put(pick(19).rot(x=88, z=30), 0, -22, .7)
    return c, 105_000


def build_14():
    """What is left of a wayside shrine: one pier, one saint, and people still lighting candles."""
    c = Patch(80, 70, 66, 1401, clear=lambda x, y: y < -18)
    c.add([block(w, d, 3.6, .4).rough(.3, 2.4, 1402+i).at(0, 5, 1.6+3.2*i) for i, (w, d) in enumerate(((40, 42), (33, 35)))])
    # Broken wall running off one side, higher against the pier.
    c.add(wall(66, 9.5, lambda u: float(np.interp(u, [-33, -22, -12, 12, 20, 33], [6, 14, 30, 38, 20, 6])), 1403, 6.9).at(0, 11, 3) & Shape(lambda x, y, z: -c.inside(x, y)+F(1), [-40, -35, 0], [40, 35, 70]))
    body = pier(21, 56, 1404)
    snap = Shape(lambda x, y, z: (F(45)+x*F(.62)+y*F(.3)+F(2.6)*noise(x, y, F(0), 6, 2, 1405)-z)*F(.7), [-14, -14, 28], [14, 14, 70])
    c.add((body-snap).at(0, 8, 7))
    # Niche with its moulding, sill and hood.
    c.cut(slab(outline(lancet(12.4, 19)), 11, .1).at(0, 0, 15.6))
    c.add(slab(outline(lancet(17.4, 19, -1.6), holes=[lancet(12.4, 19, -9)]), 2.6, .5).at(0, -2.7, 15.6))
    c.add(block(18.5, 5.5, 2.6, .5).at(0, -3.2, 13.2), saint().scale(1.12).at(0, .6, 15.4))
    c.add(sign("ORA PRO NOBIS", 18, 5, 2.4, 9).at(0, -2.4, 8.1))
    rng = np.random.default_rng(1406)
    for i, (x, y, z) in enumerate([(x, -9.5-rng.uniform(0, 1.8), 7.6) for x in np.linspace(-14, 14, 9)]+[(x, -14.2, 4.6) for x in (-16, -13, 9, 12.5, 16)]):
        c.add(candle(rng.uniform(2.6, 7), rng.uniform(1.0, 1.45), i).at(x, y, z))
    c.add(skull(2.1).rot(z=15).at(-7.6, -13.8, 4.7), scroll(4, 9).at(7.6, -3.4, 32), scroll(3.4, 7, 2).at(-8, -3.2, 30))
    # The rest of the pier, where it fell.
    c.add([s for s in heap(26, 6, 9, 13, 5, 1.6, 1407)], [s for s in heap(-27, 9, 7, 12, 4, 1.6, 1408)])
    c.put(block(15, 11, 9, .8).rough(.45, 3, 1409).rot(x=9, y=-7, z=30), 25, -17, -2), c.stones([(-26, -14), (-30, -8), (-20, -21), (14, -22), (33, -8)], 5)
    return c, 120_000


# --- 34-39 --------------------------------------------------------------------

def tooth(h, a, b, seed, broken=None):
    """Cast concrete pyramid showing its shutter boards, with chipped corners and rust runs."""
    def fn(x, y, z):
        half = F(a)+(F(b)-F(a))*np.clip(z/F(h), 0, 1)
        d = np.maximum(np.abs(x), np.abs(y))-half
        corner = (np.abs(x)+np.abs(y)-2*half+F(1.4))*F(.72)
        row = np.mod(z, F(4.6))
        face = F(.38)*(np.abs(row-F(.25)) < .3)+F(.25)*(np.mod(np.floor(z/F(4.6)), 2))
        chip = F(1.5)*smoothstep(.38, .7, noise(x, y, z, 4.6, 2, seed))*smoothstep(-3, 0, corner)
        pit = F(.45)*smoothstep(.5, .62, noise(x, y, z, 1.9, 1, seed+1))
        top = z-F(h)
        if broken:
            top = z-F(broken)-x*F(.55)-F(2.6)*noise(x, y, F(0), 4.5, 3, seed+2)
        return np.maximum(np.maximum(np.maximum(d, corner)*F(.94)+face+chip+pit, top*F(.8)), -z)
    return Shape(fn, [-a-.3, -a-.3, 0], [a+.3, a+.3, h+3])


def build_34():
    """Dragon's teeth: three standing, one sheared to its bars, one blown over."""
    c = Patch(126, 58, 45, 3401, prints=7)
    for i, (x, y, h, a, t) in enumerate(((-44, 6, 36, 10.5, 8), (-17, -9, 33, 10, -14), (13, 8, 38, 11, 5))):
        c.put(tooth(h, a, 4.2, 3402+i), x, y, -1.6, t)
        c.put(slab(fitted(str(17+i), 9, 6.4), 2.0, .1).rot(x=-math.degrees(math.atan((a-4.2)/h))).at(0, -a*.72-.35, 11), x, y, -1.6, t)
        c.put(blend(.3, *[ball(2.6, 2, 1.6).rough(.4, 1.6, i*9+j).at(math.cos(j)*a*1.12, math.sin(j)*a*1.12, 0) for j in range(6)]), x, y, -.2, t, k=.8)
    # Sheared off, reinforcement showing.
    c.put(tooth(36, 10.5, 4.2, 3406, 15), 41, -7, -1.6, 20)
    for i, (x, y, b) in enumerate(((-3.6, -3.6, .2), (3.6, -3.4, -.1), (3.4, 3.6, .3), (-3.6, 3.4, -.35))):
        c.add(wire(curve([(41+x, -7+y, 6), (41+x, -7+y, 19), (41+x*1.5+b*8, -7+y*1.3, 25), (41+x*1.6+b*16, -7+y*1.4, 29-i)], 10), 1.15))
    c.put(blend(0, *[rock(s, i).rot(i*20, i*35, i*50).at(x, y, 0) for i, (x, y, s) in enumerate(((0, 0, 7), (8, 3, 5), (5, -6, 4), (-6, 5, 4.4), (-5, -5, 3.4)))]), 41, 12, -1)
    # One on its side. Its face lies flat, so it needs nothing under it.
    c.add((tooth(33, 10, 4.2, 3409).rot(x=90-10)).rot(z=62).at(-20, 14, 9.6) & Shape(lambda x, y, z: -c.inside(x, y)+F(1), [-63, -29, 0], [63, 29, 46]))
    c.add(barbed([(-44, 1.4, 31), (-29, -4, 14), (-19, -14, 9)], .85, 1), barbed([(13, 3, 32), (28, -3, 16), (36, -8, 13)], .85, 2))
    return c, 95_000


def hedgehog(c, x, y, size, turn, seed, sink=2.5):
    """Three joists crossed at 48 degrees and riveted through gusset plates."""
    e = math.radians(48)
    mid = V(x, y, size/2*math.sin(e)-sink+2)
    for i in range(3):
        a = math.radians(turn+120*i)
        d = V(math.cos(a)*math.cos(e), math.sin(a)*math.cos(e), math.sin(e))
        side = V(-math.sin(a), math.cos(a), 0)*2.6
        start = mid+side-d*size/2
        c.add(girder(size, 6.4, 6.4, seed=seed+i).along(d).at(*start))
        for q in (.2, .36, .64, .8):
            for s in (-1, 1):
                c.add(ball(.62).at(*(start+d*size*q+V(math.cos(a)*math.sin(e), math.sin(a)*math.sin(e), -math.cos(e))*3.1*0+side/2.6*s*1.0)))
        f = start+d*(size*.5-mid[2]/math.sin(e)+2)
        c.add(ball(6, 5.4, 2.6).rough(.5, 2, seed+i).at(f[0], f[1], 2.2), k=1.2)
    c.add(lathe([(6.6, -1.4), (6.6, 1.4), (0, 1.4)]).rot(x=42, z=turn).at(*mid), ball(5.6).rough(.2, 2, seed).at(*mid))
    for a in np.arange(0, 6.2, np.pi/3):
        c.add(ball(.9).at(*(mid+V(math.cos(a)*5.2, math.sin(a)*5.2, 1.6))))


def build_35():
    """Two steel hedgehogs, a spare joist and the wire that caught on them."""
    c = Patch(114, 54, 42, 3501, prints=7)
    hedgehog(c, -29, 1, 50, 12, 3502)
    hedgehog(c, 27, -1, 45, 70, 3512)
    c.add(girder(34, 6, 6, seed=3520).rot(y=90).rot(z=24).at(-10, -17, 5.4))
    c.add(barbed([(-29, 3, 24), (-8, 8, 6), (6, 12, 3.6)], .85, 3), barbed([(27, 0, 22), (8, -3, 6), (-3, -5, 3.4)], .85, 4))
    c.put(helmet(3).rot(x=165), 1, 17, 2.4), c.put(shovel(20).rot(x=88, z=100), 20, 17, .6)
    return c, 90_000


def build_36():
    """Field wireless: set, horn, batteries, cable drum and a braced lattice mast."""
    c = Patch(86, 70, 86, 3601, clear=lambda x, y: y < -16)
    # Mast. The four legs lean in and the lacing is steep, so it climbs without help.
    mx, my, top = 22, 12, 68.0
    leg = lambda s, q, t: V(mx+s*(6.6-4.9*t), my+q*(6.6-4.9*t), 2+t*(top-2))
    c.add(block(18, 18, 4.6, .4).rough(.2, 2, 3602).at(mx, my, 1))
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    for i, (s, q) in enumerate(corners):
        p, r = corners[(i+1) % 4]
        c.add(rod(leg(s, q, 0), leg(s, q, 1), 1.15, .95))
        cuts = [0.05, .27, .46, .62, .76, .88, .98]
        for a, b in zip(cuts[:-1], cuts[1:]):
            c.add(rod(leg(s, q, a), leg(p, r, b), .75), rod(leg(p, r, a), leg(s, q, b), .75))
    c.add(lathe([(3.4, 0), (3.4, 1.4), (2.0, 2.4), (1.5, 4), (2.3, 5), (1.5, 6), (2.1, 7), (1.2, 8), (.95, 15), (1.5, 15.8), (0, 17)]).at(mx, my, top-.6))
    for i, (x, y) in enumerate(((1, 25), (6, -1))):
        c.add(wire([(mx-1.6, my, 58), (x, y, c.z(x, y)+1.4)], 1.0), beam(5, 2, 2, i).at(x, y, c.z(x, y)-1))
    # Operator's table: crates, set, key and headphones.
    c.add(crate(30, 15, 11, 3605).at(-12, 9, 2.2), plank(33, 17, 1.6, 3606).at(-12, 9, 13.4))
    s = (-15, 10.5, 15)
    face = [block(20, 10.5, 14.5, .6), block(17.4, 1, 11.8, .3).at(0, -5.4, 1.4)]
    face += [lathe([(2.5, 0), (2.5, .7), (2.0, 1), (1.0, 1), (.8, 1.8), (0, 1.8)]).rot(x=90).at(x, -5.6, 9.6) for x in (-5.4, 0, 5.4)]
    face += [ball(.8).at(x, -6.1, 4.6) for x in np.linspace(-7, 7, 6)]+[ring(1.6, .4).rot(x=90).at(x, 0, 14.4) for x in (-5, 5)]
    c.add([q.rot(z=5).at(*s) for q in face])
    c.add([block(.5, 11.5, 9, .1).at(s[0]+10+.1, s[1]-1.6+y*0, s[2]+2.6) for y in (0,)])
    horn = lathe([(1.0, 0), (1.1, 4), (1.7, 8), (3.0, 11.4), (5.4, 14.2), (6.4, 15), (5.6, 15.4), (2.6, 12.6), (0, 11)])
    c.add(blend(.2, lathe([(3.4, 0), (3.4, 2), (1.6, 3.4), (1.2, 6), (0, 6)]), horn.rot(x=26).at(0, 0, 5)).at(1.2, 10.5, 15))
    c.add(wire([(-9, 3.4, 15.2), (-6.5, 2.6, 15.4), (-4, 3.6, 15.3)], .6), *[lathe([(1.5, 0), (1.5, 1.3), (0, 1.3)]).at(x, 3.2, 14.9) for x in (-9.6, -3.4)])
    for i in range(3):
        c.put([block(6.6, 5.6, 7.4, .4), ball(.9).at(-1.6, 0, 7.6), ball(.9).at(1.6, 0, 7.6)], -31.5, 4+7*i-3, -.4, 90)
    c.add(wire([(-31, 1, 10.4), (-27, -2, 5), (-22, .4, 3.6)], .7))
    # Cable drum stood on its flange.
    d = lathe([(8.4, 0), (8.4, 1.8), (5.4, 2), (5.4, 2.4), (6.1, 3.2), (6.1, 9.8), (8, 11.8), (8.4, 12.2), (8.4, 13.6), (2, 13.6), (2, 12.4), (0, 12.4)]).carve(
        lambda x, y, z: F(.28)*np.sin(z*F(4.2))*(np.abs(z-F(6.6)) < 3.4)-F(.35)*(np.abs(np.mod(x, F(3.6))-F(1.8)) < .16)*(z > 12.5), .5)
    c.put(d, 8.5, -13, -.5)
    c.add([bag(12.4, 8, 5.2, 3610+i, i == 2).rot(z=a).at(x, y, z) for i, (x, y, z, a) in enumerate(((-24, -15, 1.8, 12), (-12, -14.5, 1.8, -8), (-17.6, -14.6, 6.2, 4)))], k=.15)
    c.add(sign("SILENCE", 17, 5.4, 3, 11).at(-12, .8, 5))
    return c, 130_000


def build_37():
    """Reliquary casket on worn steps: arcaded sides, scaled roof, and a sea of candles."""
    c = Patch(68, 62, 48, 3701, prints=3, scraps=8, feather=8, clear=lambda x, y: math.hypot(x, y) > 25)
    c.add([block(w, d, 3.8, .5).carve(lambda x, y, z: F(-.4)*(np.abs(np.mod(x+y*F(.02), F(11))-F(5.5)) < .22)-F(.35)*np.abs(noise(x, y, z, 3, 2, 3702)), .5).at(0, 2, 1.4+3.4*i)
           for i, (w, d) in enumerate(((49, 41), (42, 33)))])
    z0, l, w, h = 8.4, 32.0, 17.0, 13.0
    parts = [block(l+3, w+3, 2.4, .5), block(l+1.6, w+1.6, 1.2, .3).at(z=2.2), block(l, w, h, .3).at(z=2)]
    parts.append(block(l+2.6, w+2.6, 1.8, .4).at(z=h+1.2))
    # Lancet arcade with a figure in every bay.
    for s in (0, 180):
        for i in range(4):
            x = (i-1.5)*7.6
            parts += [q.at(x, -w/2, 3.6).rot(z=s) for q in (slab(outline(lancet(7.2, 6.2), holes=[lancet(5.2, 5.6, .8)]), 1.8, .25), ball(1.05, .9, 1.2).at(0, -.3, 7.0), lathe([(1.7, 0), (1.35, 3), (1.5, 5), (.6, 6), (0, 6)], .6).at(0, -.1, .6))]
        parts += [q.at(0, -l/2, 3.6).rot(z=s+90) for q in (slab(outline(lancet(10.5, 5.4), holes=[lancet(8, 4.8, .9)]), 1.8, .25), skull(2.2).at(0, 0, 2.2))]
    for sx in (-1, 1):
        for sy in (-1, 1):
            parts.append(lathe([(1.9, 0), (1.9, 1.6), (1.4, 2.2), (1.4, h-1), (2.1, h+.4), (2.1, h+2), (1.5, h+2.6), (1.5, h+4.4), (2.0, h+5), (.5, h+9), (0, h+9.4)]).at(sx*(l/2+.4), sy*(w/2+.4), .6))
    # Steep roof of overlapping scales with a cresting.
    pitch, ridge = math.radians(52), 0.0
    run = w/2+.9
    rise = run*math.tan(pitch)

    def roof(x, y, z):
        up = z/F(math.sin(pitch))
        row = np.floor(up/F(2.5))
        u = np.mod(x+F(1.6)*np.mod(row, 2), F(3.2))-F(1.6)
        inrow = up/F(2.5)-row
        scale = F(.55)*(1-inrow)*(np.abs(u) < F(1.6)*np.sqrt(np.clip(F(.25)+inrow*F(1.6), 0, 1)))
        d = (np.abs(y)-F(run)+z/F(math.tan(pitch)))*F(math.sin(pitch))-scale
        return np.maximum(np.maximum(d, np.abs(x)-F(l/2+.6)), -z)*F(.9)
    parts.append(Shape(roof, [-l/2-1, -run-1, 0], [l/2+1, run+1, rise+.4]).at(z=h+2.8))
    peak = h+2.8+rise
    parts += [rod((-l/2-.6, 0, peak-.5), (l/2+.6, 0, peak-.5), .9), *[ball(.95).at(x, 0, peak+.5) for x in np.arange(-13.5, 14, 4.5)]]
    parts += [slab(outline([(-1.1, 0), (1.1, 0), (1.1, 2.6), (2.7, 4.2), (2.7, 6), (1.1, 6), (1.1, 8.4), (-1.1, 8.4), (-1.1, 6), (-2.7, 6), (-2.7, 4.2), (-1.1, 2.6)]), 1.9, .3).at(0, 0, peak-.4)]
    c.add([p.at(0, 2, z0) for p in parts])
    rng = np.random.default_rng(3703)
    spots = [(x, -13.3+rng.uniform(-1, 1), 8) for x in np.linspace(-18, 18, 9)]+[(x, 17, 8) for x in (-12, -4, 7, 15)]+[(x, -17.8, 4.6) for x in np.linspace(-22, 22, 8)]+[(s*22.6, y, 4.6) for s in (-1, 1) for y in (-6, 4, 12)]
    for i, (x, y, z) in enumerate(spots):
        c.add(candle(rng.uniform(2.2, 6.5), rng.uniform(.95, 1.4), i).at(x, y, z))
    c.put(bottle(6), -28, -9), c.put(tin(2, 2), 27, -14), c.put(boots(), 17, -21.5, turn=-20)
    return c, 120_000


def build_38():
    """Flooded sump. The boards are going down and so is everything else."""
    def shape(x, y, s, h):
        r = np.sqrt((x/F(43))**2+(y/F(30))**2)+F(.12)*noise(x, y, F(6), 14, 2, 3802)
        bank = F(6.6)+F(4.5)*noise(x, y, F(7), 24, 2, 3803)-F(3)*np.exp(-((y+F(3))/F(15))**2)
        climb, fall = smoothstep(.72, 1.06, r), smoothstep(0, 13, s)
        pool = F(2.1)+F(.12)*np.sin(np.sqrt((x-F(12))**2+(y+F(5))**2)*F(2.0))+F(.1)*np.sin(np.sqrt((x+F(21))**2+(y-F(9))**2)*F(2.4))
        crust = F(1.2)*noise(x, y, F(2), 4, 3, 3804)+F(.4)*noise(x, y, F(2), 1.4, 2, 3805)
        out = F(.9)+(bank-F(.9))*np.minimum(climb, fall)+crust*np.minimum(climb, fall)
        return np.where(climb < .06, pool, np.maximum(out, pool*(s > 6)))
    c = Patch(122, 94, 30, 3801, .23, shape=shape, prints=0, scraps=18, clear=lambda x, y: (x/43)**2+(y/30)**2 > 1.15)
    rng = np.random.default_rng(3806)
    # A walkway breaking up as it crosses.
    for i in range(17):
        x = -47+i*5.6
        if i in (7, 11):
            continue
        sag = 2.6+4.8*(x/45)**2
        c.add(plank(27+rng.uniform(-2, 1.5), 4.5, 2.6, 3810+i).rot(x=0, y=rng.uniform(-3, 3)+(9 if i in (6, 12) else 0), z=90+rng.uniform(-5, 5)).at(x, -3+rng.uniform(-1, 1), sag-1.2))
    c.add(plank(23, 4.4, 2.4, 3830).rot(y=-13, z=28).at(-6, 17, 2.6))
    c.add([q.at(18, 17.6, 2.4) for q in (hand().scale(1.35).rot(z=20), ring(3.4, .3), ring(5.4, .26))])
    # Cart wheel, half gone, and the last of a rifle.
    c.add(wheel(13, 10, 3, 3831, (3,)).rot(x=20, z=-32).at(-27, 21, 4.5))
    c.add(rifle(27, 0).rot(y=52, z=200).at(33, -17, 3.0))
    c.add(helmet(3.2).at(-15, -19, 1.7), ring(5.2, .25).at(-15, -19, 2.2))
    c.add(log(27, 1.9, 3832).rot(y=4).at(47, 22, 1), sign("DEEP", 15, 6, 3.7, 12, -5).at(47.4, 19.8, 20.4), block(3, 3, 13, .3).at(47.6, 20.8, 11))
    c.stones([(math.cos(a)*47, math.sin(a)*34) for a in rng.uniform(0, 6.28, 18)], 2.7)
    return c, 115_000


def build_39():
    """Way down into a dugout: log portal, sandbagged face, stovepipe. The doorway takes a 32 mm base."""
    front = -27.0

    def shape(x, y, s, h):
        back = np.clip((y-F(front))/F(3.4), 0, 1)
        dome = 1-np.maximum(np.abs(x)/F(52), 0)**F(2.4)-(np.maximum(y+F(12), 0)/F(56))**F(2.0)
        hill = F(47)*np.sqrt(np.clip(dome, 0, 1))+F(1.4)*noise(x, y, F(1), 9, 3, 3902)+F(.5)*noise(x, y, F(1), 2.2, 2, 3903)
        cap = F(43.5)+F(.5)*noise(x, y, F(1), 4, 2, 3904)
        steep = F(1)+np.maximum(s, 0)*F(1.9)*(1+F(.22)*noise(x, y, F(2), 12, 2, 3905))+(F(3.2)*np.abs(noise(x, y, F(2), 8, 3, 3906))+F(.9)*noise(x, y, F(2), 2.4, 2, 3907))*smoothstep(1, 5, s)
        return np.maximum(h, np.minimum(np.minimum(hill, cap), steep)*back)
    c = Patch(108, 86, 66, 3901, .25, shape=shape, prints=0, scraps=16, clear=lambda x, y: y < front-2)
    for i in range(46):
        x, y = c.rng.uniform(-46, 46), c.rng.uniform(front+12, 40)
        if float(c.inside(*np.float32([[x], [y]]))[0]) > 4:
            c.stones([(x, y)], 3.4)
    # The way in, falling away behind the frame.
    c.cut(slab(outline([(-17, -2), (17, -2), (17, 22), (0, 40), (-17, 22)]), 30, .1).at(0, front+13, 3.4))
    for i in range(3):
        c.add(block(34, 7, 1.7, .2).rough(.15, 2, i).at(0, front+4+i*8, 2.0-.55*i+.2))
    c.add([log(30, 1.9, 3910+i).at(x, front+21.5, 1.5) for i, x in enumerate(np.linspace(-13, 13, 7))])
    c.add([q.rot(z=0).at(-11, front+20, 12) for q in (skull(2),)])
    # Frame.
    for s in (-1, 1):
        c.add(log(41, 3.1, 3920+s, .4).at(s*20.4, front-1.6, .6))
        c.add(beam(26, 4, 4, 3930+s).along((-s*.69, 0, .72)).at(s*19.6, front-.6, 23.6))
        c.add([q.scale(1.02).at(s*20.4, front-1.6, 34.5) for q in lashing(3.3, 3, 1)])
    c.add(log(53, 3.3, 3940, .4).rot(y=90).at(-26.5, front-1.8, 43.6))
    c.add([log(17, 2.6, 3941+i, .4).rot(x=-90).at(x, front-3.6, 47.6) for i, x in enumerate(np.linspace(-23.5, 23.5, 10))])
    # Sandbags either side of the mouth and along the top.
    rng = np.random.default_rng(3950)
    for r in range(9):
        for s in (-1, 1):
            for j in range(2 if r < 6 else 1):
                c.add(bag(12.8, 9, 5.4, int(rng.integers(1e6)), rng.random() < .25).rot(z=rng.uniform(-5, 5)+s*7, x=rng.uniform(-4, 4)).at(s*(29.2+j*11.4+(r % 2)*2.6-.25*r), front+1.2+j*2.6+.35*r, 1.4+4.4*r), k=.15)
    c.add([bag(12.8, 9, 5.4, 3960+i).rot(z=rng.uniform(-6, 6)).at(x, front+9.4, 49.5) for i, x in enumerate((-19, -6.4, 6.4, 19))], k=.15)
    c.add([bag(12.6, 8.6, 5.3, 3970+i).rot(z=rng.uniform(-6, 6)).at(x, front+9.6, 53.7) for i, x in enumerate((-12.6, 0))], k=.15)
    c.add(sign("HOTEL PURGATORY", 31, 7, 3.1, 13, 1).at(0, front-5.4, 40.2))
    c.add(lathe([(2.4, 0), (2.4, 11), (2.9, 11.3), (2.9, 12.4), (2.4, 12.8), (2.4, 15.4), (4.1, 17.4), (4.1, 18), (0, 21)]).at(23, 7, 40))
    c.add(shovel(25).rot(x=-7, y=6).at(-31, front-9, 2.6), bucket(3, 6.4).at(32, front-8.5, 2))
    return c, 135_000


# --- 134-143 ------------------------------------------------------------------

def build_134():
    """Machine-gun nest. The gun rests on the bags, and a 32 mm base fits behind it."""
    c = Patch(100, 84, 36, 13401, .24, clear=lambda x, y: y > 12 and abs(x) < 24)
    arc = lambda R, a0, a1, y0=2.0: (lambda t: (R*math.cos(math.radians(a0+(a1-a0)*t)), y0+R*math.sin(math.radians(a0+(a1-a0)*t)), a0+(a1-a0)*t+90))
    sacks(c, arc(38.5, 205, 335), [7], 13402)
    base = sacks(c, arc(31, 172, 368), [9, 8, 9, 8, 5], 13403, {(4, 2), (3, 0), (3, 7), (2, 0), (3, 4), (3, 3), (4, 1), (4, 3), (2, 8)})
    # Water-cooled gun on a sledge mount, looking out through the notch.
    g = 17.4
    gun = [lathe([(1.2, -7), (1.5, -6.4), (1.0, -5), (1.0, -1.4), (2.9, -1), (3.0, 0), (3.0, 17.4), (2.7, 18), (0, 18)]).carve(lambda x, y, z: F(.2)*np.cos(np.arctan2(y, x)*F(12))*(z > 1)*(z < 16.6), .3).rot(x=-90).at(0, -28.5, g)]
    gun += [block(6, 15, 7.4, .4).at(0, -3.5, g-3.8), block(5, 11, 1.4, .3).at(0, -4, g+3.3), rod((0, 4, g-1.2), (0, 6.8, g+1.2), .8), rod((-2.4, 6, g+.4), (2.4, 6, g+.4), .85)]
    gun += rivet_row((3.1, -9, g+2.4), (3.1, 2, g+2.4), 5, .55)+rivet_row((-3.1, -9, g+2.4), (-3.1, 2, g+2.4), 5, .55)
    shield = slab(outline([(-9, 0), (9, 0), (9, 11), (6, 14.4), (-6, 14.4), (-9, 11)]), 1.8, .25)
    gun += [shield.at(0, -11.5, g-6), *[ball(.7).at(x, -12.4, z+g-6) for x in (-7.6, 7.6) for z in (2, 9.8)], slab(outline([(-3, 0), (3, 0), (3, 1.3), (-3, 1.3)]), 1, .1).at(0, -12.4, g+5)]
    c.add([q.at(0, -1.5, 0) for q in gun])
    c.add(block(5, 9, g-3, .5).at(0, -4.5, 1.5), [rod((0, -5, g-4), (s*10, y, 2.4), 1.5, 1.3) for s in (-1, 1) for y in (-10.5, 7)])
    # Belt running down to its box.
    box = crate(10.5, 7, 6.4, 13404, False)
    c.put(box, 14, -3, -.4, 90)
    belt = curve([(3, -4.2, g), (7.5, -4, g-3.4), (11, -3.6, 11.4), (13.6, -3.2, 8)], 14)
    c.add([rod(p+V(0, -2, 0), p+V(0, 2.2, 0), .82) for p in belt], wire(belt, .7))
    c.add([q.rot(z=100).at(-17, 3, c.z(-17, 3)-.4) for q in (crate(12, 7, 6.6, 13405), helmet(3).at(1, 0, 7.4))])
    c.add(bucket(3, 6.4).at(-13, -12, 2.2), wire(curve([(-1.8, -18, g-2.6), (-7, -16, 9), (-12.4, -12.4, 8)], 10), .85))
    rng = np.random.default_rng(13406)
    for _ in range(22):
        x, y = rng.normal(8, 5), rng.normal(9, 5)
        c.put(lathe([(.62, 0), (.62, 3), (.45, 3.4), (.45, 4), (0, 4)]).rot(y=90, z=rng.uniform(0, 360)), x, y, .25)
    return c, 130_000


def build_135():
    """Supply cart bogged to its axle, one wheel gone, half its load over the side."""
    def shape(x, y, s, h):
        bump = np.exp(-((x+F(2))/F(27))**4-(y/F(15))**4)
        ruts = np.exp(-((np.abs(y)-F(18.5))/F(3))**2)*(x > 8)*smoothstep(8, 16, x)
        return h+F(6.5)*bump*(1+F(.12)*noise(x, y, F(1), 4, 2, 13502))-F(1.5)*ruts*smoothstep(3, 8, s)
    c = Patch(112, 68, 44, 13501, shape=shape, mud=3.4, prints=4, clear=lambda x, y: abs(y) > 18 or abs(x) > 34)
    l, w, z = 50, 26, 8.6
    c.add([plank(l, w/5*.95, 2.4, 13503+i).at(0, (i-2)*w/5, z) for i in range(5)])
    # Sides: planks between stakes, one side stove in.
    for s in (-1, 1):
        for r in range(3):
            length = l if s > 0 or r == 0 else (30 if r == 1 else 17)
            c.add(plank(length, 4.5, 1.9, 13510+r+s*4).rot(x=90).at((length-l)/2, s*(w/2-.4)+.9, z+4.6+4.8*r))
        for x in (-23.4, -8, 8, 23.4):
            if s > 0 or x < 5:
                c.add(beam(18.4 if s > 0 or x < -20 else 12, 2.8, 2.2, int(x)+90).at(x, s*(w/2+1), z-3))
    for r in range(3):
        c.add(plank(w-1, 4.5, 1.9, 13520+r).rot(x=90).rot(z=90).at(-l/2+.6+.9, 0, z+4.6+4.8*r))
    c.add(plank(w-1, 4.5, 1.9, 13524).rot(x=90).rot(z=90).at(l/2-.6+.9, 0, z+4.6))
    # Wheels: three on, one leaning against the side.
    for x, y, lost in ((-15, 17.6, ()), (15, 17.6, (4,)), (-15, -17.6, ())):
        c.add(wheel(12.5, 12, 3, int(x)+13530, lost).rot(z=180 if y < 0 else 0).at(x, y, 11.4))
        c.add(block(5, 7, 6, .6).at(x, y*.86, 5.6))
    c.add(rod((15, -12, 7.6), (15, -20.4, 7.6), 1.9, 1.7), block(4.6, 7, 6, .5).at(15, -15, 2.4))
    c.add(wheel(12.5, 12, 3, 13540, (7, 8)).rot(x=-17).rot(z=9).at(34, -19.4, 13.4))
    # Shafts let down into the mud.
    for s in (-1, 1):
        c.add(log(29, 1.7, 13545+s).along((.93, s*.05, -.36)).at(24, s*9, 12.4))
    c.put(ball(6, 11, 2).rough(.5, 2.4, 1), 48, 0, -.2, k=1.2)
    # Load.
    c.add(barrel(6.4, 16).at(-15.5, 3.6, z+2), barrel(6.4, 16).at(-1.5, 4.4, z+2), crate(17, 11, 9, 13550).rot(z=7).at(15, 4.6, z+2))
    c.add([bag(13, 8.6, 6, 13551+i, True).rot(z=a).at(x, y, q) for i, (x, y, q, a) in enumerate(((-12, -6.6, z+1.6, 5), (3, -7, z+1.6, -12), (14, 4.6, z+11, 20), (-4, -7, z+6.4, 50)))], k=.2)
    c.put(barrel(6, 15).rot(y=90, z=-24), -5, -25, 4.6), c.put(bag(12.6, 8.4, 5.8, 13560, True), -29, -23, -.6, 15)
    c.put(crate(12, 8, 6.4, 13561, False).rot(x=9), 15, -28.4, -.8, -14)
    return c, 140_000


def build_136():
    """Field kitchen: twin coppers, a tall flue, and the wood to feed it."""
    c = Patch(92, 66, 64, 13601, clear=lambda x, y: abs(y) > 19 or x > 26)
    z = 3.0
    # Stove on its carriage, ash pan right down in the mud.
    parts = [block(40, 18, 5.4, .4).at(0, 0, -1.4), block(44, 21, 15.6, .7).at(0, 0, 3.6), block(46.4, 23.4, 1.8, .4).at(0, 0, 18.6)]
    parts += rivet_row((-20.6, -10.6, 5.4), (20.6, -10.6, 5.4), 13, .62)+rivet_row((-20.6, -10.6, 17), (20.6, -10.6, 17), 13, .62)+rivet_row((-20.6, 10.6, 5.4), (20.6, 10.6, 5.4), 13, .62)
    for i, x in enumerate((-13, 5)):
        parts += [slab(outline(lancet(11, 3.2)), 1.6, .3).at(x, -10.9, 5.6), slab(outline(lancet(8, 2.4)), 1.1, .25).at(x, -11.7, 6.6), rod((x+3.4, -12.2, 10.4), (x+3.4, -13.0, 7.4), .8)]
        parts += [block(2.6, 1.8, 1.8, .2).at(x-5.6, -11.2, q) for q in (7, 12)]
    copper = [(7.4, 0), (7.4, 1.4), (6.9, 2), (7.1, 6.4), (7.9, 7.4), (7.9, 8.4)]
    lid = [(7.9, 8.4), (7.3, 9), (5.4, 11), (2, 12.2), (1.1, 12.4), (1.1, 13.6), (1.7, 14.4), (1.1, 15.2), (0, 15.3)]
    parts.append(lathe(copper+lid).at(-13.4, 0, 20))
    open_ = lathe(copper+[(6.8, 8.4), (6.4, 5.6), (0, 5.6)])
    stew = Shape(lambda x, y, r: np.maximum(np.sqrt(x*x+y*y)-F(6.6), np.maximum(r-F(6.2)-F(.5)*noise(x, y, F(0), 1.9, 2, 5), -r)), [-7, -7, 0], [7, 7, 7.2])
    parts += [open_.at(4.6, 0, 20), stew.at(4.6, 0, 20), rod((5.4, 1, 26), (9.6, 6.6, 36.5), 1.15), ball(1.25).at(9.7, 6.7, 36.8)]
    flue = [(4.4, 0), (4.4, 1.6), (3.3, 2.6), (3.2, 19), (3.8, 19.5), (3.8, 21), (3.2, 21.5), (3.1, 31), (3.4, 31.6), (5.0, 33.4), (5.0, 34.2), (0, 38.4)]
    parts.append(lathe(flue).carve(lambda x, y, r: -F(.5)*np.maximum(noise(x, y, r, 5, 1, 6)-F(.2), 0), .4).at(17.4, 0, 20))
    c.add([p.rot(z=0).at(-6, 6, z) for p in parts])
    for x in (-19, 7):
        for y in (-7.4, 19.4):
            c.add(wheel(10.4, 10, 2.8, int(x+y)+60).at(x, y, 9.6), block(4.4, 4, 5.4, .5).at(x, y*.62+2.2 if y > 0 else -4.4, 6))
    # Woodpile, chopping block and axe, and the queue's mess tins.
    rng = np.random.default_rng(13602)
    for r, n in enumerate((4, 3, 2)):
        for j in range(n):
            y = 7+(j-(n-1)/2)*5.3
            c.add(log(16+rng.uniform(-1.5, 1.5), 2.55, 13610+r*5+j, .4).rot(y=90).at(20+rng.uniform(0, 1.5), y, 4.4+r*4.4))
    c.put(lathe([(5.4, 0), (4.9, 2), (4.8, 8.6), (4.4, 9), (0, 9)]).rough(.3, 1.8, 7), 29, -13, -.6)
    c.add(rod((27, -14.5, 10.6), (36, -9, 18.6), 1.25, 1.1), slab(outline([(-2, 0), (2.6, -.6), (3.4, 5.6), (-1.4, 4.6)]), 1.7, .4).rot(z=30).at(27.4, -14.4, 8.8))
    c.put(block(20, 9, 6.2, .4).carve(lambda x, y, q: F(-.35)*(np.abs(np.mod(y, F(3))-F(1.5)) < .2)), -22, -21, -.5, 5)
    c.add([q.rot(z=5).at(-22, -21, c.z(-22, -21)+5.4) for q in (tin(2, 3).at(-7, 0, 0), tin(2, 3).at(-2.4, 1.4, 0), bottle(6.4).at(1.6, -1.4, 0), ball(3.2, 2.1, 1.9).rough(.2, 1.2, 8).at(6.4, .4, 1.2))])
    c.put(bucket(3.4, 7), 3, -20.6)
    c.put([ball(1.7, 1.4, 1.3).rough(.2, 1, i).at(x, y, .7) for i, (x, y) in enumerate(((0, 0), (3, 1), (1.4, 2.8), (4.4, -1.2), (2, 1.4)))], 12, -21.5)
    return c, 135_000


def build_137():
    """Standing orders: a hoarding of planks with notices, a gas gong and a lamp. Solid cover for a 32 mm base."""
    c = Patch(82, 44, 52, 13701, prints=7, scraps=10, clear=lambda x, y: abs(y) > 8)
    tops = [36, 38.6, 35.4, 38, 39, 36.6, 37.6, 31, 24.5, 27]
    for i, t in enumerate(tops):
        x = -25.6+i*5.7
        face = beam(t, 5.4, 3.0, 13702+i)
        end = Shape(lambda a, b, z, t=t, i=i: (z-F(t-1.6)-F(1.7)*noise(a, b, F(i), 1.5, 2, i)-a*F(.4 if i % 2 else -.5))*F(.8), [-4, -4, t-6], [4, 4, t+3])
        c.add((face-Shape(lambda a, b, z, e=end: -e(a, b, z), [-4, -4, t-6], [4, 4, t+4])).rot(y=[0, .6, -.5][i % 3]).at(x, 0, .5))
    for x in (-24.6, 1.4, 25):
        c.add(log(44 if x < 20 else 33, 2.3, int(x)+13740).at(x, 3.2, .6))
        c.add(log(26, 1.6, int(x)+13750).rot(x=30).at(x, 16.4, .6))
    c.add([beam(53, 3.4, 2.4, 13760+i).rot(y=90).at(-27.4, 2.2, q) for i, q in enumerate((9, 27))])
    # Notices.
    c.add(sign("STANDING ORDERS", 33, 7, 3.2, 16, 1).at(-9, -1.8, 28))
    c.add(sign("NO FIRES", 17, 5.4, 2.8, 17, -3).at(-15.4, -1.8, 19.6), sign("NO PRAYERS", 20, 5.4, 2.6, 18, 2).at(-14.4, -1.8, 12.2), sign("NO RETREAT", 20, 5.4, 2.6, 19, -1).at(-14.6, -1.8, 4.9))
    c.add(poster(9.5, 13.5, 20).rot(y=-4).at(4.6, -1.6, 12.6), poster(8, 10.5, 21).rot(y=5).at(15, -1.6, 9), scroll(4.4, 9, 3).at(6.4, -1.9, 11))
    c.add(sign("GAS", 11, 6, 3.9, 22, 2).at(17.2, -1.8, 21.4))
    c.add([q.scale(1.15).at(24.6, -2.9, 25.6) for q in (hung_shell(),)])
    # Someone has been waiting.
    c.put(crate(13, 8, 7, 13770), -25, -11.5, turn=16), c.put(bag(12.4, 8, 5.4, 13771, True), 8, -8, -.6, 6), c.put(bag(12, 8, 5.4, 13772), 21, -8.6, -.6, -8)
    c.add(helmet(3).at(-25, -11.5, c.z(-25, -11.5)+7.4))
    c.put(boots(), -3, -11, turn=25)
    return c, 105_000


def build_138():
    """Fuel dump: drums stacked two high, one shot through and draining."""
    c = Patch(90, 64, 52, 13801, clear=lambda x, y: y < -17 or abs(x) > 34)
    r, h = 8.0, 23.0
    low = [(-23, 12), (-6, 13.4), (-14.6, -2.6), (10.8, 12.4), (2.6, -2)]
    for i, (x, y) in enumerate(low):
        c.put(drum(r, h, 13802+i), x, y, -.7, 40*i)
    top = c.z(-14.6, 7)+h-1.6
    c.add(plank(33, 5, 1.8, 13810).rot(z=4).at(-13, 5, top), plank(33, 5, 1.8, 13811).rot(z=-3).at(-13, 11, top), plank(29, 5, 1.8, 13812).rot(z=1).at(-13.4, -1, top))
    c.add(drum(r, h, 13808).rot(z=70).at(-15, 5.6, top+1.6))
    # On its side, chocked, with holes in it and a pool below.
    lie = drum(r, 24, 13809).rot(y=90, z=-24)
    zz = c.z(24, -7)
    c.add(lie.at(16, -5.4, zz+r-1.6))
    for i, q in enumerate((7, 11.5, 15)):
        p = V(16+q*math.cos(math.radians(-24)), -5.4+q*math.sin(math.radians(-24)), zz+r-1.6)
        c.recess(ball(1.35).at(p[0]-3.0, p[1]-7.0, p[2]+(-1.2, 1.5, .4)[i]))
    pool = Shape(lambda x, y, z: np.maximum(np.sqrt((x/F(12))**2+(y/F(6.4))**2)*F(6.4)-F(6.4)+F(1.6)*noise(x, y, F(0), 6, 2, 9), np.abs(z)-F(.55)-F(.1)*np.sin(np.sqrt(x*x+y*y)*F(2.4))), [-14, -9, -1], [14, 9, 1])
    c.add(pool.at(20, -20.5, c.z(20, -20.5)+.3), k=.3)
    c.put(block(6, 4.4, 4, .3).rough(.2, 1.5, 1), 31.5, -3.6, -.4, 60)
    for i, (x, y, a) in enumerate(((29, 16, 80), (34, 12.6, 95), (28, 8.6, 70), (-35, -4, 60), (-31.6, -10, 25))):
        c.put(can(13820+i), x, y, -.5, a)
    # Pump and hose left in the end drum.
    c.add([q.at(10.8, 12.4, c.z(10.8, 12.4)+h-1.4) for q in (lathe([(1.9, 0), (1.9, 1), (1.2, 2), (1.2, 11), (1.9, 12), (1.9, 14), (0, 15)]), rod((0, 0, 12.6), (-5.6, 0, 18.4), .85), ball(1.3).at(-5.8, 0, 18.6))])
    c.add(wire(curve([(12, 11.4, h+9), (15.6, 8.4, h+4), (18.4, 5.6, h-6), (19.4, 4.6, 6), (24, 3, 3.6), (28, 1.8, 3.4)], 22), 1.05))
    c.put(bucket(3.6, 7.4), -8.5, -19.5), c.put(helmet(3), -20, -19.5, -.4)
    return c, 115_000


def wing(size=1.0, seed=0, lost=()):
    """Carved stone wing in the x-z plane, root at the origin, reaching up. Three ranks of feathers."""
    lead = curve([(0, 0, 0), (.5, 0, 13), (3, 0, 27), (10, 0, 39), (19, 0, 46)], 30)
    feather = lambda a, b, r, y: Shape(lambda x, yy, z, f=rod((a[0], 0, a[1]), (b[0], 0, b[1]), r, r*.8): f(x, (yy-F(y))*F(2.1), z)*F(.6), [min(a[0], b[0])-r, y-r*.5, min(a[1], b[1])-r], [max(a[0], b[0])+r, y+r*.5, max(a[1], b[1])+r]) \
        .carve(lambda x, yy, z, q=math.atan2(b[1]-a[1], b[0]-a[0]): F(-.28)*(np.abs((x-F(a[0]))*F(math.sin(q))-(z-F(a[1]))*F(math.cos(q))) < .24), .3)
    parts = [wire([tuple(p) for p in lead], list(np.linspace(3.3, 1.8, len(lead)))).carve(lambda x, y, z: F(.22)*noise(x, y, z, 2, 2, seed), .4)]
    for rank, (n, l0, l1, r, y, t0) in enumerate(((11, 15, 25, 2.35, .5, .1), (10, 10.5, 16, 2.1, -.75, .12), (9, 6, 9, 1.8, -1.8, .14))):
        for i in range(n):
            if (rank, i) in lost:
                continue
            t = t0+(1-t0)*i/(n-1)
            p = lead[int(t*(len(lead)-1))]
            ang = math.radians(6+66*t**1.6)
            l = (l0+(l1-l0)*t)
            parts.append(feather((p[0], p[2]), (p[0]+l*math.cos(ang), p[2]+l*math.sin(ang)), r, y))
            if y < 0 or rank == 0:
                parts.append(feather((p[0], p[2]), (p[0]+l*.96*math.cos(ang), p[2]+l*.96*math.sin(ang)), r, -y))
    return blend(.12, *parts).scale(size)


def angel():
    """Bust in the round, 27 mm from the ribs up: bowed head, plaited hair, hands together."""
    chest = lathe([(5.2, 0), (5.7, 4), (6.3, 9), (5.6, 12.4), (3.0, 14.4), (2.1, 16), (0, 16.4)], .74, 1).carve(lambda x, y, z: F(.45)*np.cos(x*F(1.7)+z*F(.25))*smoothstep(12, 8, z), .6)
    head = blend(.8, ball(3.7, 3.9, 4.5).at(0, -.5, 20.4), ball(2.4, 2.4, 2.4).at(0, -1.9, 17.7))
    face = [blend(.35, rod((0, -4.3, 20.9), (0, -4.9, 18.9), .5, .75), *[rod((s*.5, -4.2, 21.2), (s*2.5, -3.5, 21.3), .5) for s in (-1, 1)], rod((-.8, -4.25, 17.4), (.8, -4.25, 17.4), .42))]
    head = blend(.25, head, *face)-ball(1.0, .8, .7).at(1.45, -4.2, 20.2)-ball(1.0, .8, .7).at(-1.45, -4.2, 20.2)
    head = blend(.1, head, *[ball(.62, .4, .42).at(s*1.45, -3.75, 20.1) for s in (-1, 1)])
    curls = [wire(curve([(s*.3, -3.9, 24.2), (s*3.0, -2.6, 23.0), (s*4.0, -.6, 19.6), (s*3.9, -.6, 15.6), (s*4.4, -2.4, 12.2)], 16), 1.25).carve(lambda x, y, z: F(.3)*np.sin(z*F(2.4)+y), .4) for s in (-1, 1)]
    curls.append(ball(3.9, 3.3, 4.6).at(0, 1.1, 20.4).carve(lambda x, y, z: F(.3)*np.sin(x*F(2.2)+z*F(.4)), .4))
    crown = [ring(3.75, .55).rot(x=-6).at(0, -.2, 23.2), *[ball(.75).at(3.8*math.cos(a), -.2+3.8*math.sin(a), 23.6) for a in np.arange(0, 6.2, .52)]]
    arms = []
    for s in (-1, 1):
        arms.append(blend(.6, rod((s*5.0, -.2, 11.4), (s*6.4, -3.4, 5.6), 2.0, 1.7), rod((s*6.4, -3.4, 5.6), (s*1.2, -6.6, 9.2), 1.65, 1.1), block(1.5, 2.0, 5.0, .6).rot(x=-6).at(s*.75, -6.9, 8.8)))
    return [chest, *arms, *curls, head, *crown]


def build_139():
    """Fallen angel: the plinth and half the figure still up, the rest of her in the mud."""
    c = Patch(106, 76, 72, 13901, .24, prints=5, scraps=12, clear=lambda x, y: x > 8 and y < -10)
    # Plinth with its inscription.
    px, py = -18, 8
    parts = [block(31, 28, 4, .5), block(27, 24, 3, .8).at(z=3.6), block(23.5, 20.5, 15, .4).at(z=6), block(27.6, 24.6, 3.2, .8).at(z=20.4), block(24.6, 21.6, 1.6, .3).at(z=23.4)]
    c.add([p.rough(.24, 3, 13902).carve(lambda x, y, z: F(-1.3)*smoothstep(.42, .66, noise(x, y, z, 6.5, 2, 13903)), .3).at(px, py, 1.4) for p in parts])
    c.add([slab(fitted(t, 19, 4.2), 1.7, .05).at(px, py-10.4, z) for t, z in (("SHE FELL", 15.6), ("FIRST", 9.6))])
    # What still stands: the gown, sheared at the waist.
    gown = lathe([(8.6, 0), (7.6, 8), (6.4, 18), (5.3, 26), (5.8, 32), (0, 33)], .84, 1).carve(
        lambda x, y, z: F(.95)*np.cos(F(9)*np.arctan2(y, x)+z*F(.06))*smoothstep(31, 10, z), 1)
    snap = Shape(lambda x, y, z: (z-F(25)-x*F(.35)-F(2.0)*noise(x, y, F(0), 4.5, 3, 13904))*F(.75), [-12, -12, -5], [12, 12, 33])
    c.add((gown & snap).at(px, py+1, 25.6), *[ball(2.3, 3.4, 1.6).at(px+s*3, py-7, 26) for s in (-1, 1)], k=.3)
    c.add(wire([(px+1, py+1, 36), (px+1.4, py+1, 56)], [1.1, .95]))     # the iron that held her
    # The other half came down upright and went in to the ribs, one wing whole and one snapped.
    c.add([s for s in heap(18.5, -5, 17, 11, 6.0, 1.6, 13905)])
    turn = lambda s: s.rot(x=-7, y=2).rot(z=-10).at(17, -7, 4.6)
    c.add([turn(q) for q in angel()], k=.15)
    c.add(turn(wing(.86, 13906, ((0, 5), (1, 7))).at(3.6, 4.4, 5)))
    broken = Shape(lambda x, y, z: (z-F(20)+x*F(.5)-F(2.6)*noise(x, y, z, 4, 3, 13909))*F(.75), [-6, -7, -5], [40, 7, 34])
    c.add(turn((wing(1.0, 13908, ((0, 1),)) & broken).flip().at(-3.6, 4.4, 5)))
    c.add([s.at(41, 17, 1.4) for s in ((wing(.62, 13910) & Shape(lambda x, y, z: F(12)-z, [-9, -9, 8], [40, 9, 40])).at(-4, 0, -12).rot(x=9, z=-20),)])
    c.stones([(-38, -9), (-34, -17), (-22, -20), (42, 8), (44, -8), (2, 24), (-40, 16)], 4.4)
    for i, (x, h) in enumerate(((-27, 5), (-24.4, 3.4), (-10.6, 6), (-7.8, 4))):
        c.put(candle(h, 1.25, i), x, -10-(i % 2)*1.6, -.3)
    return c, 150_000


def build_140():
    """Tail of a scout plane that went straight in. Fabric gone in places, ribs showing."""
    c = Patch(100, 74, 90, 14001, .24, prints=5, scraps=14, mud=3.0, clear=lambda x, y: y < -16 or abs(x) > 26,
              shape=lambda x, y, s, h: h+F(9)*np.exp(-((x+F(2))/F(17))**2-((y-F(4))/F(14))**2)*(1+F(.35)*noise(x, y, F(1), 5, 3, 14002)))
    L = 72.0
    # Local frame: z runs up the fuselage, x along the tailplane, the fin stands on +y.
    lean = lambda s: s.rot(x=-9, y=8).rot(z=9).at(-4, 1, .6)
    half = lambda z: (F(10.4)-F(8.4)*np.clip(z/F(L), 0, 1), F(9.6)-F(7.4)*np.clip(z/F(L), 0, 1))
    bay = 9.0

    def hull(x, y, z):
        a, b = half(z)
        d = np.sqrt(np.maximum(np.abs(x)-a+F(1.6), 0)**2+np.maximum(np.abs(y)-b+F(1.6), 0)**2)+np.minimum(np.maximum(np.abs(x)-a, np.abs(y)-b)+F(1.6), 0)-F(1.6)
        off = np.abs(np.mod(z, F(bay))-F(bay/2))              # 0 mid-bay, 4.5 on a frame
        frame = smoothstep(3.3, 3.8, off)
        spar = smoothstep(3.2, 2.6, np.minimum(np.abs(np.abs(x)-a), 9)+np.minimum(np.abs(np.abs(y)-b), 9))
        mid = smoothstep(.95, .6, np.minimum(np.abs(x), np.abs(y)))
        keep = np.maximum(np.maximum(frame, spar), mid)
        torn = smoothstep(.02, .1, noise(x, y, z, 15, 1, 14003))*smoothstep(58, 50, z)
        return np.maximum(d+F(.5)*(1-frame)*(1-torn)*(1-off/F(4.5))+F(3.4)*torn*(1-keep)-F(.3)*keep, np.maximum(-z, z-F(L)))*F(.8)
    c.add(lean(Shape(hull, [-11.2, -10.4, 0], [11.2, 10.4, L])))

    def surface(poly, thick, crosses=(), hinge=None):
        flat = outline(poly)

        def relief(x, y, z):
            u = np.abs(np.mod(x, F(5.6))-F(2.8))
            q = F(.4)*smoothstep(.95, .35, u)+F(.45)*smoothstep(1.5, .9, np.abs(flat(x, z)))
            for cx, cz in crosses:
                a, b = np.abs(x-F(cx)), np.abs(z-F(cz))
                far, near = np.maximum(a, b), np.minimum(a, b)
                arm = F(1.25)+F(2.2)*np.clip(far/F(6.2), 0, 1)**2
                q = np.where(far < 7.2, q*smoothstep(6.4, 7.2, far), q)+F(.95)*smoothstep(.25, -.25, np.maximum(far-F(6.2), near-arm))
            if hinge:
                q = q-F(1.0)*smoothstep(.75, .3, np.abs(z-F(hinge)))
            return q
        return slab(flat, thick, .5).carve(relief, 1.2)
    # Tailplane: swept leading edge, elevators hinged across it, one tip shot away.
    edge = curve([(2, 28, 0), (12, 42, 0), (22, 53, 0), (27.5, 61, 0), (27, 68, 0), (21, 72.5, 0), (12, 74, 0), (2, 71, 0)], 40)[:, :2]
    tail = surface(np.vstack([edge, (edge*[-1, 1])[::-1]]), 2.5, ((14.6, 56), (-14.6, 56)), 63.6)
    bite = Shape(lambda x, y, z: np.sqrt((x+F(28))**2+(z-F(70))**2)-F(8.5)-F(2.4)*noise(x, z, F(1), 4, 2, 14005), [-40, -5, 58], [-17, 5, 82])
    c.add(lean(tail-bite))
    c.add([lean(rod((-24.5, 0, z), (-19-2*i, 0, z+1.5), .8)) for i, z in enumerate((64.6, 68.0))])
    fin = curve([(0, 40, 0), (9, 54, 0), (14.5, 63, 0), (14.6, 71, 0), (9, 77, 0), (2, 78, 0), (0, 77, 0)], 34)[:, :2]
    c.add(lean(surface(fin, 2.4, (), 66).rot(z=90)))
    c.add([lean(rod((s*15, 0, 62), (0, 11, 62.5), .7)) for s in (-1, 1)])
    c.add([lean(rod((s*17, -.4, 57), (s*4.6, -4.6, 42), .75)) for s in (-1, 1)])
    # Tail skid, and a flap of fabric still hanging on.
    c.add(lean(wire(curve([(0, -3.4, 52), (0, -7.6, 60), (0, -9, 66)], 10), 1.05)))
    # Wreckage at the foot: wheel, propeller blade, ribs and an engine cylinder or two.
    c.add(wheel(9.6, 14, 3.4, 14010).rot(x=-20, z=-14).at(31, -8, 10.4))
    blade = Shape(lambda x, y, z: (np.sqrt((x/(F(1.2)+F(2.6)*np.sin(np.clip(z/F(34), 0, 1)*F(3.0))))**2+(y/F(1.25))**2)-1)*F(1.05), [-4.2, -1.4, 0], [4.2, 1.4, 34])
    c.add((blade & block(9, 5, 33, .3)).rot(z=14, y=-20).at(-31, -13, 1.5), ball(5.5, 5, 3).rough(.6, 2, 3).at(-30.6, -13, 2.4), k=.4)
    for i, (x, y, a, l) in enumerate(((4, -23, 12, 34), (8, -19, -9, 27), (22, -23, 58, 15))):
        c.put(plank(l, 2.4, 1.9, 14020+i), x, y, .1, a)
    pot = lathe([(2.6, 0)]+[(3.0 if i % 2 else 2.2, .5+i*.8) for i in range(11)]+[(2.0, 9.4), (0, 9.6)])
    c.put(pot.rot(y=62, z=30), -17, -18, 1.6), c.put(pot.rot(x=-20, y=10), 25, 15, -.8)
    c.stones([(-36, 8), (-28, 16), (-20, 21), (10, 22), (-9, -25), (40, 7)], 3)
    c.put(helmet(2.9), 36, 14, -.4)
    return c, 140_000


def build_141():
    """Gabions: three wicker baskets of spoil and a fascine, the oldest cover there is."""
    c = Patch(96, 42, 38, 14101, prints=5, clear=lambda x, y: y < -11 or y > 12)
    rng = np.random.default_rng(14102)

    def gabion(r, h, seed, stakes=13):
        def fn(x, y, z):
            a = np.arctan2(y, x)
            row = np.floor(z/F(1.75))
            t = z/F(1.75)-row-F(.5)
            wave = F(.75)*np.cos(a*F(stakes/2)+F(np.pi)*np.mod(row, 2)+F(np.pi)*0)
            withy = F(.55)*np.sqrt(np.maximum(1-(2*t)**2, 0))
            bulge = F(.8)*np.sin(np.clip(z/F(h), 0, 1)*F(np.pi))
            return np.maximum(np.sqrt(x*x+y*y)-F(r)-bulge-withy-wave*F(.75)+F(.5), np.maximum(-z, z-F(h)-F(.6)*noise(x, y, F(0), 3, 1, seed)))*F(.8)
        parts = [Shape(fn, [-r-2.4, -r-2.4, 0], [r+2.4, r+2.4, h+1])]
        for i in range(stakes):
            a = 2*np.pi*(i+.5)/stakes
            t = h+rng.uniform(1.2, 4)
            parts.append(rod(((r+.2)*math.cos(a), (r+.2)*math.sin(a), 0), ((r+.2)*math.cos(a), (r+.2)*math.sin(a), t), 1.1, 1.0))
        crown = Shape(lambda x, y, z: (z-F(1.4)-F(4.6)*(1-(x*x+y*y)/F(r*r))-F(1.2)*noise(x, y, F(1), 3, 3, seed))*F(.7), [-r, -r, -3], [r, r, 8])
        parts.append((crown & lathe([(r-.6, -3), (r-.6, 9)])).at(z=h))
        parts += [stone(4*q, 3*q, 2.6*q, i).rot(20*i, 14*i, 60*i).at(rng.uniform(-5, 5), rng.uniform(-5, 5), h+3.6) for i, q in enumerate((1.2, .9, 1.4, 1))]
        return parts
    for i, (x, y, r, h) in enumerate(((-27, 1.4, 11, 26), (-1.6, -.8, 11.6, 27.5), (24, 1.8, 11, 25))):
        c.put(gabion(r, h, 14110+i, 13+2*(i % 2)), x, y, -.9, 14*i)
    # Fascine: a bundle of brushwood tied with rope, lying along the front.
    parts = []
    for i in range(34):
        q, a = 4.6*math.sqrt((i+.5)/34), i*2.4
        parts.append(rod((rng.uniform(-24, -21), q*math.cos(a), q*math.sin(a)), (rng.uniform(21, 24), q*math.cos(a+.2), q*math.sin(a+.2)), .95, .8))
    parts += [ring(5.6, .8).rot(y=90).at(x+d, 0, 0) for x in (-14, 0, 14) for d in (-.6, .7)]
    c.add([p.rot(z=4).at(2, -14.8, 6.2) for p in parts], block(38, 6, 5, .5).at(2, -14.8, 1.2))
    c.put(shovel(25).rot(z=180).rot(x=13, y=-5), 10, 16.4, -.5)
    c.put(bag(12, 8, 5.4, 14130, True), -14, 13, -.6, 9), c.put(bucket(3.3, 7), -33.6, 14)
    return c, 125_000


def build_142():
    """Ossuary cairn: the ones nobody could name, and one sword."""
    c = Patch(66, 64, 58, 14201, .2, prints=3, scraps=6, feather=8, clear=lambda x, y: math.hypot(x, y) > 23)
    rng = np.random.default_rng(14202)
    c.add(Shape(lambda x, y, z: (np.sqrt(x*x+y*y)-F(19)*(1-np.clip(z/F(27), 0, 1.2))**F(.8)-F(.5)*noise(x, y, z, 3, 2, 1))*F(.7), [-20, -20, 0], [20, 20, 25]).at(z=1))
    r0, z = 20.6, 1.4
    for row in range(6):
        R = r0*(1-row/6.4)**.85
        size = 2.75-.05*row
        n = max(1, int(2*np.pi*R/(size*2.3)))
        for i in range(n):
            a = 2*np.pi*(i+.5*(row % 2))/n+rng.uniform(-.04, .04)
            if row in (1, 3) and i % 4 == 1:       # long bones, ends outward
                p = V(math.cos(a)*(R+.8), math.sin(a)*(R+.8), z+size)
                q = V(math.cos(a)*(R-6), math.sin(a)*(R-6), z+size+1)
                side = V(-math.sin(a), math.cos(a), 0)*.85
                c.add(rod(p, q, 1.1), ball(1.35).at(*(p+side)), ball(1.35).at(*(p-side)))
                continue
            c.add(skull(size).rot(x=rng.uniform(-14, 6), y=rng.uniform(-14, 14)).rot(z=math.degrees(a)+90+rng.uniform(-18, 18)).at(math.cos(a)*R, math.sin(a)*R, z), k=.1)
        z += size*1.55
    c.add(skull(3.1).rot(z=8).at(-3.6, 0, z-1.8))
    # Sword driven down through the top, hilt up: a cross for whoever wants one.
    s = 19.5
    c.add(slab(outline([(-1.9, 0), (1.9, 0), (1.9, 26), (-1.9, 26)]), 1.9, .5).at(2.4, 1, s-1), rod((2.4, 1, s+24), (2.4, 1, s+34), 1.15))
    c.add(blend(.3, block(4.6, 3, 3.6, .5).at(2.4, 1, s+20.6), *[q for d in (-1, 1) for q in (rod((2.4, 1, s+21.6), (2.4+d*5.8, 1, s+27.2), 1.35, 1.0), ball(1.25).at(2.4+d*5.9, 1, s+27.3))]), [ring(1.2, .35).at(2.4, 1, s+q) for q in np.arange(26, 33, 1.3)], ball(2.1, 1.7, 2.1).at(2.4, 1, s+35.4))
    c.add([ring(2.4, .45).rot(x=12, y=20).at(2.4, .9, s+16)], scroll(4, 9, 1).at(2.4, -.4, s+16.6))
    for i in range(15):
        a = 2*np.pi*i/15+rng.uniform(-.1, .1)
        q = 25.2+rng.uniform(-.8, 1.2)
        c.put(candle(rng.uniform(2.4, 7), rng.uniform(1.0, 1.5), i), math.cos(a)*q, math.sin(a)*q, -.4)
    return c, 150_000


def build_143():
    """Village well: worn kerb, a tripod over it, and nobody drinking."""
    c = Patch(76, 72, 62, 14301, .23, clear=lambda x, y: math.hypot(x, y) > 23)

    def kerb(x, y, z):
        r, a = np.sqrt(x*x+y*y), np.arctan2(y, x)
        row = np.floor(z/F(5.2))
        joint = np.minimum(z-row*F(5.2), (row+1)*F(5.2)-z)
        u = np.mod(a*F(17/9.4)*F(9.4)/F(9.71)+F(.5)*np.mod(row, 2), 1)
        side = np.minimum(u, 1-u)*F(9.4)
        cut = F(.75)*(1-smoothstep(.15, .7, np.minimum(joint, side)))
        ident = noise(np.floor(a*F(1.75)+F(.5)*np.mod(row, 2)), row, F(3), 1.3, 1, 5)
        d = np.maximum(r-F(17.6)-F(.5)*ident, F(11.4)-r)
        return np.maximum(d+cut-F(.35)*noise(x, y, z, 2.4, 2, 14302), np.maximum(-z, z-F(15.6)))*F(.85)
    c.add(Shape(kerb, [-19, -19, 0], [19, 19, 16]).at(z=1))
    c.add(Shape(lambda x, y, z: np.maximum(np.maximum(np.sqrt(x*x+y*y)-F(19), F(11)-np.sqrt(x*x+y*y))-F(.3)*noise(x, y, z, 2, 2, 7), np.maximum(-z, z-F(3.2)-F(.3)*noise(x, y, F(0), 3, 2, 8)))+F(.5)*(np.abs(np.mod(np.arctan2(y, x)*F(8/np.pi), 1)-F(.5)) > .47), [-19.6, -19.6, 0], [19.6, 19.6, 3.8]).at(z=16)
          - Shape(lambda x, y, z: (np.maximum(np.abs(np.arctan2(y, x)-F(.6))*F(14)-F(4), F(1.2)-z)), [6, 2, 0], [20, 20, 5]).at(z=16))
    c.cut(lathe([(11, 0), (11, 30)]).at(z=3.4))
    c.add(Shape(lambda x, y, z: np.maximum(np.sqrt(x*x+y*y)-F(12), z-F(4)-F(.14)*np.sin(np.sqrt((x-F(3))**2+(y-F(2))**2)*F(2.2))), [-12, -12, 0], [12, 12, 4.4]))
    # Tripod of poles, footed on the ground outside the kerb.
    apex = V(0, 0, 53)
    for i, a in enumerate((90, 212, 328)):
        f = V(25*math.cos(math.radians(a)), 25*math.sin(math.radians(a)), 1.4)
        d = apex-f
        c.add(log(np.linalg.norm(d)+4, 2.1, 14310+i, .4).along(d).at(*f), ball(4.6, 4.6, 2.6).rough(.5, 2, i).at(f[0], f[1], 2.2), k=.3)
    c.add([ring(3.3, .8).rot(x=8*(-1)**i).at(0, 0, 48.6+i*1.4) for i in range(4)])
    # Rope from the lashing to the rim, and the bucket standing where it was put down.
    end = V(-14, -5.2, 19.4)
    c.add(wire(curve([(-1.6, -.6, 49), (-6.6, -2.6, 36), (-12.6, -4.8, 25), tuple(end)], 14), 1.1), blend(.05, bucket(3.7, 8)).rot(z=200).at(-14.4, -5.4, 18.8))
    c.add([ring(3.8-.25*i, .75).at(11.6, -9.4, 19.4+1.3*i) for i in range(3)])
    c.add(sign("POISONED", 19, 6.2, 3.3, 24, -4).rot(x=-6).at(0, -19.6, 2.4), skull(2.6).rot(z=-14).at(4.4, -14.4, 18.9))
    c.put(barrel(5.4, 13), 28, 13, -.6), c.put(bucket(3.4, 7).rot(x=84, z=40), -28, 8, 3), c.put(bottle(6), 26, -10)
    c.stones([(-24, -17), (-20, -23), (27, -17), (18, 24), (-22, 20)], 4.4)
    return c, 120_000


SCATTER = {8: ("08_scatter_sandbag_barricade", build_08), 9: ("09_scatter_shell_crater", build_09), 10: ("10_scatter_barbed_wire_entanglement", build_10),
           11: ("11_scatter_ammo_crates_supply", build_11), 12: ("12_scatter_grave_crosses_cairn", build_12), 13: ("13_scatter_artillery_shell_pile", build_13),
           14: ("14_scatter_ruined_shrine_pillar", build_14), 34: ("34_obstacle_dragons_teeth_row", build_34), 35: ("35_obstacle_czech_hedgehogs", build_35),
           36: ("36_objective_field_radio_post", build_36), 37: ("37_objective_reliquary_chest_shrine", build_37), 38: ("38_obstacle_mud_sump_duckboard", build_38),
           39: ("39_scatter_trench_dugout_entrance", build_39), 134: ("134_scatter_machine_gun_nest", build_134), 135: ("135_scatter_bogged_supply_cart", build_135),
           136: ("136_scatter_field_kitchen", build_136), 137: ("137_scatter_standing_orders_board", build_137), 138: ("138_scatter_fuel_dump", build_138),
           139: ("139_scatter_fallen_angel", build_139), 140: ("140_scatter_crashed_scout_plane", build_140), 141: ("141_scatter_gabion_barricade", build_141),
           142: ("142_objective_ossuary_cairn", build_142), 143: ("143_objective_poisoned_well", build_143)}


def make(n):
    start = time.time()
    name, build = SCATTER[n]
    c, triangles = build()
    c.finish()
    solid = c.solid(triangles)
    loose = [i for i in c.islands() if i[2] > 0]
    if loose:
        print(f"[!!] {name}: starts in mid-air at {loose}")
    info = export_stl(solid, name+".stl")
    compact(info["path"])
    print(f"[OK] {name} {info['triangles']:,} tris | WT={info['watertight']} | {info['dims_mm']} | {info['volume_cm3']:.0f} cm3 | props {getattr(c, 'props', 0)} | within {c.tolerance:.3f} mm | {time.time()-start:.0f}s", flush=True)


if __name__ == "__main__":
    for i in SCATTER:
        if len(sys.argv) < 2 or str(i) in [a.lstrip("0") for a in sys.argv[1:]]:
            make(i)
