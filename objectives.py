"""Objective markers 144-149: six things worth fighting over, each on a 32 mm round base.

    python3 objectives.py            build all six
    python3 objectives.py 144        build one

The base is a true 32 mm circle and nothing overhangs it, so distances can be measured from its
edge. A Roman numeral is cut into the rim at front and back. Millimetres, fronts face -y.
"""
import math
import os
import sys
import time
import zipfile

import numpy as np

from deep_cut import bottle, crate, fitted, helmet, tin
from generate_trench_kit import OUT_DIR, export_stl
from iron_knell import candle, plank, sandbag, skull, stone
from scatter import V, disc, rivet_row, round_shell, shovel
from sculpt import F, Clay, Shape, ball, blend, block, curve, lancet, lathe, noise, outline, ring, rod, slab, smoothstep, wire
from townhouse_sculpt import compact

R, TOP = 16.0, 4.2


class Marker(Clay):
    def __init__(self, high, seed, number, step=.13, hump=None, stones=9, clear=()):
        super().__init__((-R-1, -R-1, 0), (R+1, R+1, high), step)
        self.brisk, self.rng = True, np.random.default_rng(seed)

        def height(x, y):
            r = np.sqrt(x*x+y*y)
            h = F(TOP)+(F(.5)*noise(x, y, F(0), 5, 2, seed)+F(.3)*noise(x, y, F(0), 1.6, 2, seed+1))*smoothstep(R-1, R-4, r)
            return h+(hump(x, y) if hump else 0)*smoothstep(R-1.2, R-5, r)
        self.height = height
        self.add(lathe([(R, 0), (R, 3.7), (R-.5, TOP), (0, TOP)]) - blend(0, *[
            slab(fitted(number, 9, 2.7), 1.1, .05).at(0, -R, .7).rot(z=a) for a in (0, 180)]))
        self.add(Shape(lambda x, y, z: np.maximum((z-height(x, y))*F(.75), np.sqrt(x*x+y*y)-F(R-.7)), [-R, -R, 1], [R, R, TOP+9]))
        for i in range(stones):
            a, q, s = self.rng.uniform(0, 6.28), self.rng.uniform(8, R-2.2), self.rng.uniform(1.0, 2.1)
            x, y = q*math.cos(a), q*math.sin(a)
            if all(math.hypot(x-u, y-v) > w for u, v, w in clear):
                self.put(stone(s*1.3, s, s, seed+i).rot(*self.rng.uniform(-20, 20, 2), self.rng.uniform(0, 180)), x, y, -s*.4)

    def z(self, x, y):
        return float(self.height(np.float32([x]), np.float32([y]))[0])

    def put(self, what, x, y, dz=-.4, turn=0.0):
        """Set something on the ground, trimmed to the circle of the base."""
        rim = lathe([(R-.3, -20), (R-.3, 120)])
        for s in ([what] if isinstance(what, Shape) else what):
            self.add(s.rot(z=turn).at(x, y, self.z(x, y)+dz) & rim)


def build_144():
    """Radio mast: braced lattice with a loop aerial, and the set still warm at its foot."""
    c = Marker(76, 14401, "I", clear=((0, 5, 8), (-2, -8, 8)))
    mx, my, top = 0, 4.6, 49.0
    leg = lambda s, q, t: V(mx+s*(5.4-4.1*t), my+q*(5.4-4.1*t), TOP-.6+t*(top-TOP))
    corners = ((-1, -1), (1, -1), (1, 1), (-1, 1))
    c.add(*[block(3.4, 3.4, 1.7, .3).at(mx+s*5.4, my+q*5.4, TOP-.5) for s, q in corners])
    cuts = (.03, .25, .45, .62, .77, .90, .99)
    for i, (s, q) in enumerate(corners):
        p, r = corners[(i+1) % 4]
        c.add(rod(leg(s, q, 0), leg(s, q, 1), 1.0, .85))
        for a, b in zip(cuts[:-1], cuts[1:]):
            c.add(rod(leg(s, q, a), leg(p, r, b), .7), rod(leg(p, r, a), leg(s, q, b), .7))
    c.add(lathe([(1.4, -2.4), (2.7, -.6), (2.7, .8), (1.7, 1.6), (1.4, 3), (2.0, 3.8), (1.3, 4.6), (1.8, 5.4), (1.2, 6.2), (1.2, 9), (0, 9)]).at(mx, my, top-.8))
    # Loop aerial: a square stood on its corner, so every side climbs at 45 degrees.
    half = lambda s: [(0, -s), (s, 0), (0, s), (-s, 0)]
    c.add(slab(outline(half(8.6), holes=[half(6.6)]), 1.7, .3).at(mx, my, top+14), rod((mx, my, top+5), (mx, my, top+22), .95, .85),
          slab(outline(half(4.8), holes=[half(3.2)]), 1.5, .3).at(mx, my, top+14), lathe([(1.3, -1.6), (1.6, 0), (.5, 2.4), (0, 2.6)]).at(mx, my, top+22.4))
    # Two back stays.
    for s in (-1, 1):
        c.add(wire([(mx+s*1.7, my+1.7, 37), (s*9.6, 11.0, TOP)], .72), block(2.2, 2.2, 1.8, .3).rot(z=40).at(s*9.6, 11, TOP-.5))
    # The set, on an ammunition box.
    c.add(crate(14.5, 7.4, 5.2, 14402).rot(z=3).at(-1, -6.6, TOP-.5))
    face = [block(12.4, 6.0, 8.6, .4), block(10.8, .8, 6.8, .2).at(0, -3.1, .9)]
    face += [lathe([(1.6, 0), (1.6, .5), (.8, .6), (.6, 1.1), (0, 1.1)]).rot(x=90).at(x, -3.3, 5.6) for x in (-3.2, .4)]
    face += [ball(.6).at(x, -3.5, 2.5) for x in (-4, -2.2, -.4, 1.4)]+[block(2.6, .7, 4.2, .1).at(3.8, -3.4, 2), block(3.4, 1.4, 1.2, .2).at(0, 0, 8.3)]
    c.add([p.rot(z=3).at(-1, -6.4, TOP+5.2) for p in face])
    c.put([block(3.4, 3.4, 4.6, .3), ball(.6).at(-.8, 0, 4.7), ball(.6).at(.8, 0, 4.7)], 11.2, -4.6, -.4, 20)
    c.put(blend(0, lathe([(2.6, 0), (2.6, .9), (1.6, 1.1), (1.6, 3.2), (2.6, 4.2), (2.6, 5), (0, 5)])), -11.8, .6)
    return c, 90_000


def build_145():
    """Ammunition cache: boxed rounds, loose shells and a full belt."""
    c = Marker(40, 14501, "II", clear=((0, 0, 10),))
    z = TOP-.5
    c.add(crate(17, 9.6, 7.4, 14502).rot(z=6).at(-2.4, 2.6, z))
    # Open crate on top, packed with rounds standing on their bases.
    lid = z+7.9
    box = block(14, 8.6, 6.4, .2).carve(lambda x, y, zz: F(-.35)*(np.abs(np.mod(zz+F(.3), F(2.4))-F(1.2)) > 1.0), .3) - block(11.8, 6.4, 6, .1).at(0, 0, 2.2)
    batten = [block(1.3, 9.4, 6.4, .15).at(s*5.4, 0, 0) for s in (-1, 1)]
    rounds = [round_shell(1.35, 9.6).at(x, y, 1.6) for x in (-4.1, -1.4, 1.4, 4.1) for y in (-1.5, 1.5)]
    c.add([q.rot(z=-7).at(-2.6, 3.0, lid) for q in [box, *batten, *rounds]])
    # Three heavy shells.
    for x, y, h, t in ((9.6, 3.6, 21, 0), (10.6, -2.6, 19, 1), (7.6, 9.2, 20, 2)):
        c.put(round_shell(2.75, h, t), x, y, -.5)
    # Belt laid over the front box and down to the ground.
    c.add(crate(10.5, 6.2, 5.4, 14503).rot(z=-10).at(-4.2, -7.6, z))
    path = curve([(4.6, -12.0, z+.9), (3.4, -10.8, z+2.4), (2.0, -9.8, z+5.6), (-1.2, -9.0, z+6.8), (-5.4, -7.8, z+6.9), (-8.6, -6.6, z+6.9)], 40)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]
    for t in np.arange(.4, s[-1], 1.45):
        p = V(*[np.interp(t, s, path[:, j]) for j in range(3)])
        c.add(rod(p+V(-.5, -2.0, -.1), p+V(.5, 1.5, 0), .62), rod(p+V(.5, 1.5, 0), p+V(.75, 2.4, 0), .42, .25))
    c.add(wire(path-V(0, 0, .35), .55))
    c.put(helmet(2.1), 8.6, -8.6, -.3)
    c.put(tin(1.3, 3), -12.4, -3.4)
    return c, 95_000


def build_146():
    """Relic: a saint's skull in a stone shrine, and everyone who has lit a candle to it."""
    c = Marker(60, 14601, "III", clear=((0, 2, 10),), stones=7)
    z = TOP-.6
    c.add(block(19, 14.4, 2.6, .35).rough(.2, 2.4, 1).at(0, 2.4, z), block(15.6, 11.4, 2.4, .3).rough(.16, 2.4, 2).at(0, 2.8, z+2.4))
    b = z+4.6
    niche = outline(lancet(8.2, 8.6, 1.6))
    body = blend(0, block(13, 8, 15, .25), slab(outline([(-6.9, 14.2), (6.9, 14.2), (0, 25.4)]), 7.4, .25))
    body = body.rough(.12, 1.6, 3) - slab(niche, 7.2, .1).at(0, -2.6, 0)
    c.add(body.at(0, 3, b))
    # Moulding round the niche, crockets up the gable, corner pinnacles.
    c.add(slab(outline(lancet(10.2, 8.6, .4), holes=[lancet(8.2, 8.6, -3)]), 1.6, .3).at(0, -1.2, b))
    for s in (-1, 1):
        c.add(lathe([(1.5, 0), (1.5, 1.2), (1.1, 1.8), (1.1, 13), (1.75, 14.2), (1.75, 15.6), (1.25, 16.2), (.45, 22), (0, 22.2)]).at(s*6.6, -1.2, b))
        c.add([ball(.85).at(s*x, -.6, b+14.6+(6.9-x)*1.62) for x in (5.0, 3.5, 2.0)])
    # Sword-rays behind the point: a fan that only ever climbs.
    fan = [[(-.8, 0), (.8, 0), (.45, 13.6), (0, 14.6), (-.45, 13.6)]]
    rays = [slab(outline(*fan), 1.6, .25).rot(y=a).at(0, 4.6, b+17.5) for a in (-39, -20, 20, 39)]
    c.add(*rays, slab(outline([(-1, 0), (1, 0), (1, 6.6), (3.2, 8.8), (3.2, 10.8), (1, 10.8), (1, 14.4), (-1, 14.4), (-1, 10.8), (-3.2, 10.8), (-3.2, 8.8), (-1, 6.6)]), 2, .3).at(0, 3, b+22.6))
    c.add(block(6.6, 5, 2.0, .3).at(0, 1.6, b+1.0), skull(2.95).at(0, 1.4, b+2.8))
    # The back: a blind lancet with a cross in it, between two buttresses.
    c.cut(slab(outline(lancet(7.4, 8.0, 2.2)), 1.6, .1).at(0, 7.0, b))
    c.add(slab(outline([(-.9, 2), (.9, 2), (.9, 5.6), (2.3, 7.0), (2.3, 8.6), (.9, 8.6), (.9, 11), (-.9, 11), (-.9, 8.6), (-2.3, 8.6), (-2.3, 7.0), (-.9, 5.6)]), 1.8, .2).at(0, 6.6, b))
    c.add([Shape(lambda x, y, zz: np.maximum(np.maximum(np.abs(x)-F(1.1), (y-F(9.2)+zz*F(.13)+np.maximum(zz-F(10), 0)*F(.9))*F(.74)), np.maximum(-zz, F(5)-y)), [-1.2, 5, 0], [1.2, 9.4, 14]).at(s*5.2, 0, z+2.0) for s in (-1, 1)])
    rng = np.random.default_rng(14602)
    for i, (x, y) in enumerate([(-9.6, -7.6), (-6.4, -9.6), (-3.0, -8.4), (.6, -10.2), (3.6, -8.2), (6.8, -9.4), (9.8, -6.8), (11.8, -2.4), (-12, -3.2), (12, 2.4), (-12.2, 1.8), (4.4, -12.2), (-3.6, -12.4)]):
        c.put(candle(rng.uniform(2.2, 6.4), rng.uniform(.85, 1.2), i), x, y, -.4)
    return c, 95_000


def build_147():
    """Aid post: the surgeon's chest, a rolled stretcher and not nearly enough bottles."""
    c = Marker(48, 14701, "IV", clear=((0, 0, 9),))
    z = TOP-.5
    # Chest with its lid thrown back.
    chest = block(15, 9, 7.6, .4) - block(12.8, 6.8, 6, .2).at(0, 0, 4.6)
    parts = [chest, *[block(1.5, 9.8, 7.6, .2).at(s*5.4, 0, 0) for s in (-1, 1)], block(15, 1.8, 9.4, .4).rot(x=-10).at(0, 4.6, 6.6)]
    cross = [(-.9, 0), (.9, 0), (.9, 1.6), (2.5, 1.6), (2.5, 3.4), (.9, 3.4), (.9, 5), (-.9, 5), (-.9, 3.4), (-2.5, 3.4), (-2.5, 1.6), (-.9, 1.6)]
    parts += [slab(outline(cross), 1.4, .15).at(0, -4.6, 1.3), slab(outline(cross), 1.4, .15).rot(x=-10).at(0, 3.9, 9.2)]
    parts += [bottle(q).scale(1.35).at(x, y, 3.6) for x, y, q in ((-4.6, -1.8, 5), (-1.6, -2, 5.6), (1.4, -1.8, 4.8), (4.6, -2, 5.4), (-3.2, 1.6, 5.8))]
    parts += [lathe([(1.5, 0), (1.5, 5), (0, 5)]).carve(lambda x, y, zz: F(.18)*np.sin(np.arctan2(y, x)*F(1)+zz*F(3)), .3).at(x, 1.6, 3.8) for x in (.6, 4.2)]
    c.add([p.rot(z=5).at(-1.6, -1.6, z) for p in parts])
    # Signpost, and a stretcher stood up against the chest.
    c.add(block(3, 3, 31, .3).rough(.16, 1.4, 5).at(3.4, 9.8, z), plank(9.6, 1.8, 3.2, 14703).at(3.4, 7.9, z+24.6), slab(fitted("AID", 7.6, 2.4), 1.3, .05).at(3.4, 7.1, z+25))
    canvas = Shape(lambda x, y, zz: np.maximum(np.maximum(np.abs(x)-F(3.5), np.abs(zz-F(15))-F(10.4)), np.abs(y-F(.5)+F(.9)*(1-(x/F(3.5))**2)+F(.2)*np.sin(zz*F(1.1)+x*F(.5)))-F(.6)), [-3.6, -1.6, 4], [3.6, 1.4, 26])
    stretcher = [canvas, *[rod((s*3.6, 0, 0), (s*3.6, 0, 30.5), .95) for s in (-1, 1)], *[block(8.6, 1.7, 1.5, .3).at(0, .2, q) for q in (3.8, 25.4)]]
    stretcher += [ring(1.05, .3).at(s*3.6, 0, q) for s in (-1, 1) for q in (7, 12, 18, 23)]
    c.add([p.rot(x=-7).rot(z=16).at(-6.4, 6.6, z) for p in stretcher])
    # Bandage bin and empties.
    c.put(blend(0, lathe([(2.5, 0), (3, 5), (3.2, 5), (3.2, 5.6), (2.3, 5.6), (2.1, 3.4), (0, 3.4)]), *[ball(1.1, .9, .8).at(1.1*math.cos(a), 1.1*math.sin(a), 3.9) for a in (0, 2, 4)]), 10.8, 1.6, -.4)
    c.put(bottle(5).scale(1.25), 9.6, -7.0), c.put(bottle(4.4).scale(1.25), 7.0, -10), c.put(tin(1.6, 2.6), -9.6, -9.6)
    c.put(sandbag(8, 4.6, 3.6, 14704), -1.6, -11.4, -.4, 4)
    return c, 95_000


def pigeon(turn=0.0, up=0.0):
    """Facing -y, sat down on its feet."""
    body = blend(.5, ball(1.35, 2.1, 1.35).rot(x=-24).at(0, 0, 1.5), ball(1.0).at(0, -1.45, 3.0+up), rod((0, 1.4, 1.2), (0, 3.4, 1.15), .8, .55), block(1.7, 2.4, 1.2, .3))
    return blend(.1, body, rod((0, -2.2, 3.0+up), (0, -2.9, 2.8+up), .42, .25), *[ball(.4, 1.7, .9).rot(x=-20).at(s*1.25, .4, 1.8) for s in (-1, 1)]).rot(z=turn)


def build_148():
    """Pigeon loft: the only line to headquarters nobody can cut."""
    c = Marker(52, 14801, "V", clear=((0, 2, 10),))
    z = TOP-.5
    c.add(crate(16.4, 11.4, 6.4, 14802).at(0, 2.8, z))
    b, w, d, h = z+6.9, 15.0, 10.6, 12.4
    shell = block(w, d, h, .25).carve(lambda x, y, zz: F(-.35)*(np.abs(np.mod(zz, F(2.5))-F(1.25)) > 1.08)*(np.abs(x) < w/2-1.2)-F(.12)*np.maximum(noise(x*F(.2), y*F(.2), zz, .7, 2, 4), 0), .3)
    # Two arched pop-holes above a landing board, bars below.
    for x in (-3.5, 3.5):
        shell = shell - slab(outline(lancet(4.6, 5.6, 0)), 7, .05).at(x, -d/2, 2.6)
    parts = [shell, *[block(1.5, 1.5, h, .2).at(sx*(w/2-.4), sy*(d/2-.4), 0) for sx in (-1, 1) for sy in (-1, 1)]]
    parts += [rod((x, -d/2+.5, 1.8), (x, -d/2+.5, 11.4), .55) for x in (3.5,)]
    ledge = Shape(lambda x, y, zz: np.maximum(np.maximum(np.abs(x)-F(6.6), zz-F(2.7)), np.maximum(-y-F(d/2+2.7), F(-.7)*(zz-F(1.9))-F(.7)*(y+F(d/2+2.7)))), [-6.7, -d/2-2.8, -2], [6.7, -d/2+1, 2.8])
    parts.append(ledge & block(30, 30, 30, .1).at(0, 0, -1.6))
    # Shingled roof, steep, with small eaves.
    run = w/2+1.0

    def roof(x, y, zz):
        row = np.floor(zz/F(1.9))
        lap = F(.42)*(1-(zz/F(1.9)-row))
        gap = F(.2)*(np.abs(np.mod(y+F(1.1)*np.mod(row, 2), F(2.6))-F(1.3)) > 1.15)
        return np.maximum(np.maximum((np.abs(x)+zz*F(.93)-F(run))*F(.73)-lap+gap, np.abs(y)-F(d/2+.9)), -zz-F(1.0)*np.clip((np.abs(x)-F(w/2-.4)), -1, 0)*0)
    parts.append(Shape(roof, [-run-.6, -d/2-1, 0], [run+.6, d/2+1, run/.93+.6]).at(z=h-.2))
    peak = h+run/.93-.4
    parts += [rod((0, -d/2-.6, peak-.3), (0, d/2+.6, peak-.3), .8), slab(outline(disc(1.5)), 1.6, .2).at(0, -d/2-.6, h+4.2)]
    parts += [pigeon(14).at(-3.4, -d/2-.6, 2.5), pigeon(-74).at(.2, 1.8, peak-.1)]
    c.add([p.at(0, 2.8, b) for p in parts])
    c.put(pigeon(150), 8.0, -9.6, -.3), c.put(pigeon(-30), 11.4, -5.0, -.3)
    # Dispatch satchel and message tubes.
    sat = [block(6.4, 3, 5, .7), block(6.6, 1.2, 3, .4).at(0, -1.3, 2.2), ball(.6).at(0, -2, 2.7), wire(curve([(-3.1, 0, 4), (-4.6, -.6, 1.8), (-4.2, -2.4, .7), (-1.4, -3.3, .6), (1, -2.9, .6)], 14), .62)]
    c.put(blend(.05, *sat), -6.4, -8.6, -.4, 16)
    c.put([rod((x, 0, .4), (x, 0, 3.4+i*.6), .75) for i, x in enumerate((-1.6, 0, 1.6))], .4, -11.6, -.2)
    return c, 95_000


def build_149():
    """Unexploded bomb: nose down, still ticking as far as anyone knows."""
    crater = lambda x, y: F(3.4)*np.exp(-((np.sqrt(x*x+(y-F(1.5))**2)-F(8.6))/F(2.5))**2)
    c = Marker(66, 14901, "VI", hump=crater, stones=12, clear=((0, 1.5, 6), (0, -12, 8), (9.4, -4.6, 4)))
    p = [(0, -3), (2.0, -2.8), (3.6, -.6), (5.2, 3), (6.1, 7), (6.4, 11), (6.4, 22), (5.9, 27), (4.6, 32), (3.0, 37), (2.4, 41), (2.4, 42), (0, 42)]
    body = lathe(p, 1, 1).carve(lambda x, y, z: -F(.28)*(np.abs(z-F(12.5)) < .28)-F(.28)*(np.abs(z-F(23)) < .28)-F(.14)*np.maximum(noise(x, y, z, 1.4, 2, 3), 0)
                                - F(.7)*np.maximum(noise(x, y, z, 6, 1, 8)-F(.3), 0), .8)
    parts = [body]
    # Fins spread at 45 degrees from the tail cone, tied by a square shroud with sloped lower edges.
    for a in (45, 135):
        parts.append(slab(outline([(-3, 28.5), (3, 28.5), (8.0, 34.5), (8.0, 45), (6.4, 46), (2.2, 42), (-2.2, 42), (-6.4, 46), (-8.0, 45), (-8.0, 34.5)]), 1.5, .25).rot(z=a))
    parts += [slab(outline([(-5.7, 36), (-5.7, 34.9), (0, 40.4), (5.7, 34.9), (5.7, 44), (-5.7, 44)]), 1.5, .2).at(0, -5.4, 0).rot(z=a) for a in (0, 90, 180, 270)]
    parts += [q.rot(z=8) for q in rivet_row((-4.4, -4.4, 14.6), (4.4, -4.4, 14.6), 5, .5)]
    # Chalked by somebody with time on their hands.
    text = fitted("AMEN", 11, 4.4)
    parts[0] = body - Shape(lambda x, y, z: np.maximum(text(np.arctan2(x, -y)*F(6.3), z-F(15.6)), F(5.75)-np.sqrt(x*x+y*y)), [-7.1, -7.1, 15], [7.1, 0, 21.4])
    parts.append(lathe([(1.7, 0), (1.7, .5), (.9, .7), (0, .7)]).rot(x=90).at(0, -6.2, 9.4))
    c.add([q.rot(x=7, y=11).rot(z=-14).at(-1.4, 1.6, TOP-.2) for q in parts])
    c.put(shovel(21).rot(z=170).rot(x=-13, y=8), 9.4, -4.6, -.6)
    c.put(blend(0, plank(12.4, 1.8, 4.6, 14902), slab(fitted("DANGER", 10.8, 2.8), 1.3, .05).at(0, -.8, .95)).rot(x=-12), .8, -12.2, -.5, 4)
    c.put(sandbag(7.4, 4.4, 3.4, 14903), -9.8, -7.2, -.6, -42), c.put(sandbag(7.2, 4.4, 3.4, 14904), 10.6, 6.2, -.6, 62)
    return c, 95_000


MARKERS = {144: ("144_objective_marker_radio_mast", build_144), 145: ("145_objective_marker_ammunition_cache", build_145),
           146: ("146_objective_marker_relic_shrine", build_146), 147: ("147_objective_marker_aid_post", build_147),
           148: ("148_objective_marker_pigeon_loft", build_148), 149: ("149_objective_marker_unexploded_bomb", build_149)}


def make(n):
    start = time.time()
    name, build = MARKERS[n]
    c, triangles = build()
    c.finish()
    solid = c.settle(triangles)
    info = export_stl(solid, name+".stl")
    compact(info["path"])
    print(f"[OK] {name} {info['triangles']:,} tris | WT={info['watertight']} | {info['dims_mm']} | {info['volume_cm3']:.1f} cm3 | props {getattr(c, 'props', 0)} | left {c.unsettled} | "
          f"within {c.tolerance:.3f} mm | {time.time()-start:.0f}s", flush=True)


def pack():
    path = os.path.join(OUT_DIR, "objective_markers.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for name, _ in MARKERS.values():
            z.write(os.path.join(OUT_DIR, name+".stl"), name+".stl")
    print(f"Packaged {len(MARKERS)} STLs -> objective_markers.zip ({os.path.getsize(path)/2**20:.2f} MB)")
    # All six in the middle of a bed, 8 mm apart.
    import trimesh
    from plates import BED, write_3mf
    parts = []
    for i, (name, _) in enumerate(MARKERS.values()):
        mesh = trimesh.load(os.path.join(OUT_DIR, name+".stl"))
        parts.append((name, mesh, 0, BED/2+(i % 3-1)*(2*R+8), BED/2+(.5-i//3)*(2*R+8)))
    write_3mf(os.path.join(OUT_DIR, "plates", "objective_markers_plate.3mf"), "Objective markers", parts)


if __name__ == "__main__":
    for i in MARKERS:
        if len(sys.argv) < 2 or str(i) in sys.argv[1:]:
            make(i)
    if all(os.path.exists(os.path.join(OUT_DIR, n+".stl")) for n, _ in MARKERS.values()):
        pack()
