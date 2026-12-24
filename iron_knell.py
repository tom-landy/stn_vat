#!/usr/bin/env python3
"""The Order of the Iron Knell: four warband models and two pieces of terrain (75-80).

Every piece is sculpted as voxel clay (see sculpt.py), then corbelled at 45 degrees
so it prints upright without supports. Front is -y and all dimensions are millimetres.
"""
import os
import sys
import time
import zipfile

import numpy as np
from scipy.interpolate import PchipInterpolator

from generate_foam_trench_works import FC_LEN, finalize_fc_straight
from generate_trench_kit import BASE_DIR, OUT_DIR, export_stl
from sculpt import (
    Clay, Shape, ball, blend, block, chain, curve, lancet, lathe, lettering, noise,
    outline, ring, rod, slab, smoothstep, wire,
)

V = np.array
F = np.float32


# --- shared vocabulary -----------------------------------------------------

BELL = V([(1, 0), (1, .035), (.95, .07), (.9, .1), (.8, .19), (.71, .3), (.645, .42), (.6, .56),
          (.575, .7), (.555, .8), (.51, .87), (.42, .93), (.28, .97), (0, .985)])


def bell_radius(t):
    return np.interp(t, BELL[:, 1], BELL[:, 0])


def bell(r, h, bands=True, crown=True, relief=.3):
    """Cast bell, mouth down on z = 0."""
    parts = [lathe(BELL*[r, h], soft=2)]
    if bands:
        for t in (.13, .165, .60, .75, .79):
            parts.append(ring(r*bell_radius(t), relief, 1.1).at(z=h*t))
    if crown:
        c = r*.2
        parts.append(rod((0, 0, h*.95), (0, 0, h*.95+c*1.7), c*.55, c*.45))
        for a in range(3):
            loop = wire(curve([(-c*1.5, 0, h*.93), (-c*1.3, 0, h*.95+c*1.1), (0, 0, h*.95+c*1.8),
                               (c*1.3, 0, h*.95+c*1.1), (c*1.5, 0, h*.93)], 12), max(.32, c*.33))
            parts.append(loop.rot(z=60*a))
    return blend(.15, *parts)


def fork(h, w=None, bar=True):
    """The Order's sign: a tuning fork over a cross bar."""
    w = w or h*.46
    s = w*.27
    t = np.linspace(np.pi, 2*np.pi, 14)
    y0 = h*.52
    arms = np.vstack([[(-w/2, h), (-w/2+s*.35, h+s*.8), (-w/2+s, h)], [(-w/2+s, y0)],
                      np.column_stack([(w/2-s)*np.cos(t), y0+(w/2-s)*np.sin(t)]), [(w/2-s, y0)],
                      [(w/2-s, h), (w/2-s*.35, h+s*.8), (w/2, h)], [(w/2, y0)],
                      np.column_stack([w/2*np.cos(t), y0+w/2*np.sin(t)])[::-1]])
    loops = [arms, [(-s*.75, 0), (s*.75, 0), (s*.6, y0-w*.3), (-s*.6, y0-w*.3)]]
    if bar:
        z = h*.17
        loops.append([(-w*.36, z), (w*.36, z), (w*.42, z+s*.9), (-w*.42, z+s*.9)])
    return outline(*loops)


def cloth_wave(a, seed):
    """Folds round an angle: broad rounded ridges between tight valleys."""
    rng = np.random.default_rng(seed)
    out = 0
    for n, w in ((5, .5), (8, .34), (13, .16)):
        out = out + F(w)*(1.7*np.abs(np.cos(F(n/2)*a+F(rng.uniform(0, 6)))) - F(1.1))
    return out


def skirt(levels, seed, fold=1.0, split=0.0, tatter=.8, fold_top=.12):
    """Coat tails. Levels are (z, cx, cy, rx, ry) from hem to waist; split opens the front."""
    lv = V(sorted(levels), dtype=float)
    z0, z1 = lv[0, 0], lv[-1, 0]
    zz = np.linspace(z0, z1, 60)
    smooth = PchipInterpolator(lv[:, 0], lv[:, 1:])(zz)

    def fn(x, y, z):
        cx, cy, rx, ry = [np.interp(z, zz, smooth[:, i]).astype(F) for i in range(4)]
        t = np.clip((z1-z)/F(z1-z0), 0, 1)
        X, Y = x-cx, (y-cy)*(rx/ry)
        a = np.arctan2(Y, X)
        r = np.sqrt(X*X+Y*Y)
        R = rx + F(fold)*(F(fold_top)+t**1.3)*cloth_wave(a+F(.25)*t, seed)
        d = (r-R)*F(.72)
        if split:
            gap = np.abs(np.arctan2(np.sin(a+np.pi/2), np.cos(a+np.pi/2)))
            d = np.maximum(d, (F(split)*t**.8-gap)*np.maximum(r, 1)*F(.8))
        hem = z0 + F(tatter)*noise(a*3, 0*a, 0*a, .5, 2, seed)*F(1)
        return np.maximum(np.maximum(d, hem-z), z-F(z1))
    r = max(lv[:, 3].max(), lv[:, 4].max())+fold*1.2
    return Shape(fn, [lv[:, 1].min()-r, lv[:, 2].min()-r, z0-tatter], [lv[:, 1].max()+r, lv[:, 2].max()+r, z1])


def sleeve(a, b, ra, rb, seed, depth=.22):
    """Arm or leg in heavy cloth, creased across the bend."""
    a, b = V(a, dtype=float), V(b, dtype=float)
    w = (b-a)/np.linalg.norm(b-a)

    def crease(x, y, z):
        t = x*F(w[0])+y*F(w[1])+z*F(w[2])
        n = noise(x, y, z, 2.2, 1, seed)
        return F(depth)*(np.abs(np.sin(t*F(1.75)+n*F(2.4)))-F(.55))
    return rod(a, b, ra, rb).carve(crease)


def fist(p, haft, toward, size=1.0):
    """Gauntlet closed round a haft at p. Toward points from the knuckles back to the wrist."""
    p, w = V(p, dtype=float), V(haft, dtype=float)
    w /= np.linalg.norm(w)
    u = V(toward, dtype=float)
    u -= w*(u @ w)
    u /= np.linalg.norm(u)
    v = np.cross(w, u)
    parts = [rod(p+u*.75*size-w*.75*size, p+u*.75*size+w*.75*size, .95*size)]
    for i in range(4):
        c = p + w*(i-1.5)*.78*size
        parts.append(wire([c+u*.9*size+v*1.15*size, c-u*.55*size+v*1.2*size, c-u*1.3*size+v*.1,
                           c-u*.8*size-v*1.1*size], .44*size, .1))
    parts.append(wire([p+u*1.0*size-v*.8*size+w*.9*size, p-v*1.35*size+w*.9*size, p-u*.7*size-v*1.2*size+w*.5*size],
                      .47*size, .1))
    parts.append(rod(p+u*.9*size, p+u*2.7*size, 1.1*size, 1.0*size))
    return blend(.16, *parts)


def drape(line, feet, seed, r=1.0):
    """Hanging sleeve: a creased curtain from a line on the arm down to the coat."""
    line, feet = V(line, dtype=float), V(feet, dtype=float)
    lift = r*.35*np.cross(np.gradient(line, axis=0), [0, 0, 1])
    folds = []
    for i, (p, q) in enumerate(zip(line, feet)):
        out = -lift[i] if lift[i][1] > 0 else lift[i]
        folds.append(rod(p+out*(i % 2), q+out*(i % 2), r*(.85 if i % 2 else .7), r*(.75 if i % 2 else .5)))
    return blend(.35, *folds, wire(feet+[0, 0, .3], r*.62)).rough(.06, 1.4, seed)


def rivets(centre, radius, z, count, r=.33, squash=1.0, start=0.0, stop=360.0):
    for a in np.radians(np.linspace(start, stop, count, endpoint=(stop-start) < 360)):
        yield ball(r).at(centre[0]+radius*np.cos(a), centre[1]+radius*squash*np.sin(a), z)


def pauldron(r, h):
    """Bell-shaped shoulder guard with a rolled lip and rivets, mouth down."""
    dome = lathe([(r, 0), (r*.97, h*.1), (r*.86, h*.28), (r*.8, h*.5), (r*.68, h*.75), (r*.42, h*.95), (0, h)], soft=2)
    return blend(.12, dome, ring(r*.98, .42).at(z=.25), ring(r*.83, .22).at(z=h*.42),
                 *rivets((0, 0), r*.9, h*.22, 10, .3))


def boot(ankle, toe_dir, size=1.0, plated=False):
    """Hobnailed boot standing on z = 0 below the ankle."""
    x, y, z = ankle
    d = V(toe_dir, dtype=float)
    d = d/np.linalg.norm(d)
    heel, toe = V([x, y])-d*1.0*size, V([x, y])+d*3.1*size
    sole = blend(.5, rod((*heel, .55), (*toe, .55), 1.35*size, 1.5*size))
    sole = sole & Shape(lambda a, b, c: -c, [-99, -99, 0], [99, 99, 99])
    upper = blend(.7, rod((*heel, 1.2), (x, y, z), 1.35*size, 1.45*size),
                  rod((x, y, 2.0*size), (*(toe-d*.4), 1.25), 1.35*size, 1.2*size))
    out = [sole, upper]
    if plated:
        for t in (.25, .5, .75):
            c = V([x, y])*(1-t)+toe*t
            out.append(ring(1.3*size, .24).along((*d, -.55)).at(*c, 1.35))
    return blend(.12, *out)


def puttee(a, b, ra, rb):
    a, b = V(a, dtype=float), V(b, dtype=float)
    w = (b-a)/np.linalg.norm(b-a)
    return rod(a, b, ra, rb).carve(lambda x, y, z: F(.2)*(
        np.mod(x*F(w[0])+y*F(w[1])+z*F(w[2])+F(.16)*np.arctan2(y-F(a[1]), x-F(a[0])), 1)-F(.5)))


def candle(h, r=.75, seed=0):
    drip = Shape(lambda x, y, z: np.sqrt(x*x+y*y)-F(r)-F(.16)*np.cos(5*np.arctan2(y, x)+F(seed))
                 * smoothstep(h*.2, h, z), [-r-.3, -r-.3, 0], [r+.3, r+.3, h])
    drip = drip & Shape(lambda x, y, z: np.maximum(z-F(h), -z), [-9, -9, 0], [9, 9, h])
    return blend(.12, drip, rod((0, 0, h-.2), (0, 0, h+.45), .3, .24))


def skull(r=1.5):
    """Facing -y, resting on z = 0."""
    head = blend(.35, ball(r, r*1.15, r*.98).at(z=r*1.35), block(r*1.15, r*1.1, r*.9, .3).at(0, -r*.45, .05))
    for s in (-1, 1):
        head = head - ball(r*.34).at(s*r*.42, -r*1.05, r*1.2)
    head = head - rod((0, -r*1.3, r*.72), (0, -r*.9, r*.95), r*.13)
    for i in range(-2, 3):
        head = head - block(.12, 1, r*.36, .02).at(i*r*.21, -r*1.02, r*.1)
    return head


def scroll(w, h, seed=0):
    """Wax seal with a strip of parchment, hung on a surface facing -y, top at z = 0."""
    strip = Shape(lambda x, y, z: np.maximum(np.maximum(
        np.abs(x-F(.22)*np.sin(z*F(1.3)+F(seed)))-F(w/2), np.abs(y-F(.2)*np.sin(z*F(1.7)+F(seed)))-F(.3)),
        np.abs(z+F(h/2))-F(h/2)), [-w, -.8, -h], [w, .8, 0])
    lines = strip.carve(lambda x, y, z: F(-.14)*(np.sin(z*F(6.2)) > .35)*(np.abs(x) < w*.34))
    seal = lathe([(.95, 0), (.95, .3), (.6, .5), (0, .45)]).rot(x=90).at(0, -.1, -.25)
    return blend(.08, lines, seal)


def stone(sx, sy, sz, seed=0):
    return block(sx, sy, sz, .25).rough(min(sx, sy)*.13, min(sx, sy)*.7, seed)


def mud_base(clay, radius, top, seed, rubble=16, clear=()):
    """Round tabletop base with churned mud and broken masonry."""
    rng = np.random.default_rng(seed)
    body = lathe([(radius, -2), (radius, .9), (radius-.75, top-.5), (radius-1.1, top-.2)])
    clay.add(body)
    clay.add(lathe([(radius-1.0, -2), (radius-1.0, top-.35), (radius-1.7, top)]).carve(
        lambda x, y, z: F(.42)*noise(x, y, 0*z, 3.2, 3, seed)*smoothstep(top-1.2, top-.4, z)))
    for i in range(rubble):
        a, r = rng.uniform(0, 2*np.pi), (radius-2.4)*np.sqrt(rng.uniform(.18, 1))
        x, y = r*np.cos(a), r*np.sin(a)
        if any(np.hypot(x-p, y-q) < s for p, q, s in clear):
            continue
        s = rng.uniform(.9, 2.3)
        clay.add(stone(s*1.3, s, s*1.1, seed+i).rot(rng.uniform(-22, 22), rng.uniform(-22, 22), rng.uniform(0, 180))
                 .at(x, y, top-s*.45))


def on_base(radius, *shapes):
    """Trim scatter to the rim of a round base."""
    disc = lathe([(radius, 0), (radius, 30)])
    return [s & disc for s in shapes]


def plank(length, width, thick, seed):
    """Weathered board lying along x."""
    def grain(x, y, z):
        return F(.13)*noise(x*F(.12), y, z, .55, 2, seed) - F(.3)*(noise(x*F(.05), y*F(1.3), 0*z, .8, 1, seed+3) > .62)
    b = block(length, width, thick, .15).carve(grain, .3)
    for s in (-1, 1):
        b = b | ball(.34).at(s*(length/2-.8), 0, thick)
    return b


class Stage:
    """Adds shapes to clay through a turn and a shift, so a figure can stand anywhere."""
    def __init__(self, clay, x=0.0, y=0.0, z=0.0, turn=0.0, size=1.0):
        self.clay, self.spot, self.turn, self.size = clay, (x, y, z), turn, size

    def _put(self, shapes):
        for s in shapes:
            if isinstance(s, Shape):
                yield (s if self.size == 1 else s.scale(self.size)).rot(z=self.turn).at(*self.spot)
            else:
                yield from self._put(s)

    def add(self, *shapes, k=0.0):
        self.clay.add(self._put(shapes), k=k)
        return self

    def cut(self, *shapes, k=0.0):
        self.clay.cut(self._put(shapes), k=k)
        return self

    def recess(self, *shapes):
        self.clay.recess(self._put(shapes))
        return self


def round_text(text, height, radius, relief, spacing=.12, r_in=None):
    """Lettering wrapped round a vertical drum, reading from outside and centred on -y."""
    flat = lettering(text, height, spacing=spacing)
    w = min(np.pi*radius*.98, -flat.lo[0])

    def fn(x, y, z):
        u = np.arctan2(x, -y)*F(radius)
        r = np.sqrt(x*x+y*y)
        return np.maximum(flat(u, z), np.maximum(np.abs(u)-F(w), r-F(radius+relief)))
    r = radius+relief
    return Shape(fn, [-r, -r, -height*.3], [r, r, height*1.2])


def sandbag(l, w, h, seed):
    """Full burlap bag along x with a weave, a seam and tied ears."""
    def skin(x, y, z):
        weave = F(.1)*np.sin(x*F(5.2))*np.sin((y+z)*F(5.2))
        seam = F(.22)*(np.abs(z-F(h*.52)) < .28)
        return weave + seam + F(.45)*noise(x, y, z, 3.4, 2, seed)
    bag = block(l, w, h, min(w, h)*.46).carve(skin, .9)
    ears = [ball(.9, .7, .6).at(s*l*.5, q*w*.22, h*.52) for s in (-1, 1) for q in (-1, 1)]
    return blend(.5, bag, *ears)


def shell(r, h):
    """Bell-nosed mortar bomb standing on its fins."""
    body = lathe([(r*.5, 0), (r*.5, h*.16), (r*.92, h*.34), (r, h*.5), (r, h*.62), (r*.8, h*.78), (r*.42, h*.93), (r*.3, h), (0, h)])
    fins = [block(r*1.95, .75, h*.27, .1).rot(z=45*i) for i in range(4)]
    return blend(.12, body, *fins, ring(r, .3).at(z=h*.42), ring(r, .3).at(z=h*.64), ring(r*.45, .28).at(z=h*.92))


def spoked_wheel(r, spokes=8):
    """Hand wheel in the x-y plane."""
    parts = [ring(r, .62), lathe([(1.35, -.9), (1.35, .9), (.7, 1.3), (0, 1.3)])]
    parts += [rod((0, 0, 0), (r*np.cos(a), r*np.sin(a), 0), .5) for a in np.arange(spokes)*2*np.pi/spokes]
    return blend(.25, *parts)


# --- 75 Bell-Master Warden -------------------------------------------------

def great_helm():
    """Bell-shaped helm: rolled lip, cruciform brow, lancet eye slits and breaths. Neck at z = 0."""
    prof = V([(4.7, 0), (4.72, .45), (4.3, .95), (3.85, 1.9), (3.62, 3.4), (3.52, 5.0), (3.35, 6.2), (2.85, 7.3),
              (1.9, 8.1), (.8, 8.45), (0, 8.5)])
    helm = blend(.12, lathe(prof, 1.06, 2), ring(4.66, .4).at(z=.35), ring(3.72, .24).at(z=2.35), ring(3.42, .28).at(z=6.0))
    face = lambda s: s.at(0, -3.55, 0)
    brow = outline([(-.5, 1.6), (.5, 1.6), (.42, 7.4), (-.42, 7.4)],
                   [(-3.3, 4.15), (3.3, 4.15), (3.3, 5.0), (-3.3, 5.0)])
    helm = blend(.1, helm, slab(brow, 1.1).at(0, -3.62, 0))
    holes = []
    for s in (-1, 1):
        eye = outline([(s*.62, 3.05), (s*2.3, 3.3), (s*2.75, 3.95), (s*.62, 3.85)])
        holes.append(face(slab(eye, 3.0, .03)))
        for i in range(3):
            for j in range(2):
                holes.append(rod((s*(1.05+.74*i), -6, 1.25+.78*j), (s*(1.0+.7*i), -3.1, 1.25+.78*j), .24))
    return helm | bell(1.25, 2.2, False).at(z=8.0), holes


def build_75():
    c = Clay((-17.2, -17.2, 0), (17.2, 17.2, 60), .135)
    top = 3.2
    mud_base(c, 16, top, 751, 26, [(0, -10.5, 4.6), (-4, -5, 3), (4, -5, 3)])
    for i, (y, l) in enumerate([(5.6, 23), (9.2, 19)]):
        c.add(on_base(15, plank(l, 3.1, 1.1, 760+i).rot(z=-9+4*i).at(0, y, top-.35)))
    c.add(skull(1.45).rot(z=25).at(9.4, -8.3, top-.2))

    # Greaves and sabatons show through the open coat.
    for s in (-1, 1):
        c.add(boot((s*3.7, -3.6, 5.2), (s*.28, -1), 1.12, True).at(z=top-.25))
        c.add(rod((s*3.7, -3.3, top+4), (s*3.0, -1.6, 13.4), 1.85, 2.25))
        c.add(ball(2.15, 1.9, 2.0).at(s*3.3, -3.55, 11.6), k=.3)
        c.add(ring(1.95, .3).at(s*3.68, -3.35, top+5.4), slab(outline([(-.35, 0), (.35, 0), (.25, 4.6), (-.25, 4.6)]), 1)
              .at(s*3.6, -5.1, top+2.6))
    c.add(skirt([(4.0, 0, 1.4, 10.9, 9.6), (9, 0, 1.0, 9.0, 7.9), (15, 0, .4, 6.9, 5.9), (21, 0, 0, 5.4, 4.7)],
                752, 1.75, .78))
    # Tabard between the coat tails.
    tab = Shape(lambda x, y, z: np.maximum(np.maximum(
        np.abs(x)-F(2.35)-F(.05)*(20-z), np.abs(y+F(5.2)+(20-z)*F(.13)-F(.28)*np.cos(x*F(2.1)+z*F(.12)))-F(.42)),
        np.maximum(z-F(20.5), F(5.6)+F(1.1)*noise(x, 0*x, 0*x, .8, 2, 5)-z)), [-3.6, -8.2, 4], [3.6, -4, 20.5])
    c.add(tab)
    c.add(slab(fork(8.2, 3.7), 1.3).rot(x=-7.4).at(0, -6.75, 9.3))

    # Fauld, breastplate and gorget.
    for i in range(3):
        z = 17.4+i*1.55
        c.add(lathe([(6.55-.36*i, 0), (6.6-.36*i, .35), (5.9-.36*i, 1.9), (5.2-.3*i, 2.2)], .84).at(z=z))
        c.add(rivets((0, 0), 6.35-.36*i, z+.85, 16, .27, .84))
    chest = blend(.8, ball(5.85, 4.75, 6.2).at(0, -.35, 26.2), ball(4.9, 4.2, 4.2).at(0, 0, 22.2))
    ridge = Shape(lambda x, y, z: np.maximum(np.abs(x)+F(1.4)*(y+F(5.75)), np.abs(z-F(25.6))-F(4.4)),
                  [-2.6, -5.8, 21], [2.6, -3, 30.2])
    c.add(blend(.5, chest, ridge & ball(6.4, 5.6, 6.4).at(0, -.35, 26)))
    c.add(ring(5.5, .36).rot(x=0).at(0, 0, 21.9))
    for s in (-1, 1):
        c.add(slab(fork(3.1, 1.5), 1.2).rot(z=s*24).at(s*2.75, -4.45, 25.0))
        c.add(wire(curve([(s*5.0, -3.0, 29.3), (s*3.4, -5.0, 27.6), (s*1.6, -5.65, 24.5)], 14), .3))
    c.add(chain(curve([(-4.9, -3.6, 28.4), (-2.6, -5.6, 24.6), (0, -6.1, 23.5), (2.6, -5.6, 24.6), (4.9, -3.6, 28.4)], 30), 1.15, .27))
    c.add(bell(1.25, 2.3, False).at(0, -6.35, 21.0))
    c.add(lathe([(4.3, 0), (4.55, 1.0), (5.0, 2.2), (4.6, 2.5), (3.4, 2.6)], .95).at(0, -.2, 29.4))
    c.add(rivets((0, -.2), 4.72, 30.9, 14, .25, .95))
    helm, holes = great_helm()
    c.add(helm.at(0, -.6, 31.2)).recess([h.at(0, -.6, 31.2) for h in holes])

    # Belt with keys, a chained book and a hand bell.
    c.add(lathe([(5.95, 0), (6.05, .2), (6.05, 1.2), (5.95, 1.4)], .87).at(z=20.4))
    c.add(block(2.3, 1.0, 1.9, .2).at(0, -5.5, 20.2))
    c.cut(block(1.2, 1.2, .8, .1).at(0, -6.3, 20.75))
    c.add(scroll(1.5, 5, 1).rot(z=150).at(-3.6, 6.2, 16.4))
    c.add(bell(1.7, 3.2, True, True, .16).at(7.2, 2.6, 13.6), chain([(5.6, 2.2, 20.4), (7.2, 2.6, 17.2)], 1, .25))
    c.add(block(2.6, 3.0, 3.1, .3).at(-7.0, 1.0, 15.8), block(2.9, 3.3, 1.2, .3).at(-7.0, 1.0, 18.0))

    # Arms fold down to the maul planted before him.
    haft = V([0, -10.7, 0])
    for s, hz in ((-1, 24.2), (1, 21.2)):
        sh, el, hand = V([s*7.0, -.2, 28.0]), V([s*8.3, -3.0, 21.9]), V([s*1.4, -9.9, hz])
        c.add(sleeve(sh, el, 2.25, 1.95, 755+s))
        cuff = hand-(hand-el)/np.linalg.norm(hand-el)*1.3
        c.add(sleeve(el, cuff, 1.9, 1.35, 757+s, .12))
        c.add(ball(1.9, 1.75, 1.75).at(*(el+V([s*.45, .5, -.1]))), k=.25)
        c.add(drape([el+(hand-el)*t+[0, 0, -.6] for t in np.linspace(-.06, .6, 9)],
                    curve([(s*7.7, -2.2, 9.6), (s*7.1, -3.6, 10.2), (s*6.2, -4.9, 11.4), (s*5.0, -5.9, 13.0), (s*4.0, -6.0, 15.2)], 8), 740+s), k=.2)
        c.add(blend(.1, lathe([(1.25, 0), (1.55, 1.2), (2.2, 3.4), (2.05, 3.7), (1.2, 3.8)]), ring(2.15, .26).at(z=3.4),
                    ring(1.45, .22).at(z=.8)).along(el-hand).at(*cuff))
        c.add(fist(haft+[0, 0, hz], (0, 0, 1), el-hand, 1.15))
        for i in range(2):
            c.add(pauldron(3.7-.25*i, 2.9).rot(y=s*(32-8*i)).at(s*(8.7-.5*i), -.35, 23.6+1.35*i))
        c.add(pauldron(4.45, 5.0).rot(y=s*17).at(s*7.9, -.2, 27.1))
    c.add(skull(1.4).rot(z=14).at(8.7, -.6, 31.4))
    for x, h, s in [(-8.6, 2.6, 1), (-7.1, 1.7, 3), (-9.7, 1.5, 2)]:
        c.add(candle(h, .68, s).at(x, .4+.8*(s-2), 31.0+(.5 if s == 3 else 0)))
    c.add(rod(haft+[0, 0, 9], haft+[0, 0, 28.2], .92))
    c.add(ring(1.0, .3).at(*haft[:2], 18.3), ring(1.0, .3).at(*haft[:2], 27.2), ball(1.35).at(*haft[:2], 28.6))
    c.add(Shape(lambda x, y, z: np.sqrt(x*x+(y+F(10.7))**2)-F(1.12)-F(.14)*np.sin(z*F(5)+np.arctan2(y+F(10.7), x)),
                [-1.4, -12.1, 12.8], [1.4, -9.3, 17.8]) & block(9, 40, 5, .1).at(0, -10, 12.8))
    clapper = lathe([(2.6, 0), (3.5, 1.1), (3.85, 2.5), (3.6, 4.0), (2.8, 5.4), (1.9, 6.8), (1.45, 8.6), (1.3, 9.6)])
    c.add(clapper.at(*haft[:2], top-.3), k=.1)
    for z, r in ((1.4, 3.75), (3.9, 3.62), (7.6, 1.75)):
        c.add(ring(r, .34).at(*haft[:2], top-.3+z))
    for i in range(6):
        a = np.pi*i/3+.52
        c.add(rod(haft+[3.7*np.cos(a), 3.7*np.sin(a), top+1.4], haft+[3.55*np.cos(a), 3.55*np.sin(a), top+3.3], .42))

    # Reliquary pack: boiler tanks, bellows and a bell hung in its own lancet frame.
    c.add(block(9.6, 5.6, 12.5, .5).at(0, 6.6, 18.5), block(10.6, 6.3, 1.2, .3).at(0, 6.7, 30.2))
    c.cut([block(8.6, .5, .32, .05).at(0, 9.5, z) for z in np.arange(20, 24.2, .95)])
    c.add(slab(fork(5.4, 2.8), .9).at(0, 9.45, 24.6))
    for s in (-1, 1):
        c.add(rod((s*4.6, 8.6, 20.0), (s*4.6, 8.6, 28.6), 2.1))
        for z in (20.6, 24.2, 27.8):
            c.add(ring(2.1, .3).at(s*4.6, 8.6, z))
        c.add(wire(curve([(s*4.6, 8.6, 30), (s*5.6, 7.4, 32.4), (s*4.4, 3.4, 32.2)], 16), .62))
        c.add(scroll(1.5, 5.2, 2+s).rot(z=180).at(s*2.9, 9.7, 24.0))
    frame = slab(outline(lancet(9.6, 7.6), holes=[lancet(6.7, 7.5, 1.2)]), 2.5, .2)
    c.add(frame.at(0, 7.0, 31.2))
    for s in (-1, 1):
        c.add(block(1.7, 3.2, 9.2, .2).at(s*4.75, 7.0, 31.2), lathe([(1.15, 0), (.8, .8), (.35, 2.6), (0, 3)]).at(s*4.75, 7.0, 40.2))
        for t in (.25, .52, .78):
            p = V([s*(4.6*(1-t)+.2), 7.0, 39.6+7.6*t])
            c.add(ball(.62).at(*(p+[s*.45, 0, .5])))
    c.add(block(4.8, 2.6, 1.6, .2).at(0, 7.0, 31.2), bell(2.85, 6.3, True, True, .2).at(0, 7.0, 32.6))
    c.add(slab(fork(7.4, 3.5), 1.5, .2).at(0, 7.0, 47.0))
    return c, 130_000


# --- the Order's sappers ---------------------------------------------------

def mask_head(hose_to=None):
    """Gas mask under a flared bell helmet. Chin at z = 0, looking along -y."""
    parts = [blend(.5, ball(2.75, 3.0, 3.1).at(z=3.0), ball(2.1, 2.0, 1.9).at(0, -1.3, 1.5))]
    for s in (-1, 1):
        lens = lathe([(1.2, 0), (1.2, 1.1), (1.0, 1.35), (.78, 1.0), (0, .95)])
        parts.append(lens.rot(x=90).rot(z=s*20).at(s*1.25, -2.4, 3.0))
        parts.append(rod((s*2.0, -1.8, 2.6), (s*2.6, 1.0, 3.0), .28))
    parts.append(lathe([(1.15, 0), (1.15, 1.5), (.95, 1.8), (0, 1.8)]).rot(x=122).at(0, -2.4, 1.5))
    parts.append(ring(1.15, .22).rot(x=122).at(0, -3.2, 1.0))
    brim = lathe([(4.15, 0), (4.1, .3), (3.5, .95), (3.1, 1.9), (2.95, 3.0), (2.55, 3.9), (1.5, 4.7), (0, 4.95)], 1.05, 2)
    parts.append(blend(.1, brim, ring(4.05, .28).at(z=.15), ring(3.16, .22).at(z=1.75), *rivets((0, 0), 3.42, 1.2, 12, .24, 1.05))
                 .rot(x=-9).at(0, .75, 4.35))
    parts.append(bell(.85, 1.4, False).at(0, 1.6, 8.8))
    return blend(.1, *parts)


def bell_gun(muzzle_r=3.5, length=19.0):
    """Blunderbuss along +z: butt at 0, bell mouth at the top."""
    stock = Shape(lambda x, y, z: np.maximum(np.sqrt((x/F(.75))**2+(y-F(.9)*smoothstep(5, 0, z))**2)
                                             - F(.95)-F(.85)*smoothstep(5, .3, z), np.maximum(-z, z-F(9))),
                  [-1.6, -2.2, 0], [1.6, 3, 9])
    m = muzzle_r
    barrel = lathe([(1.0, 7), (1.0, length-7.5), (1.25, length-6), (m*.5, length-4), (m*.7, length-2),
                    (m, length-.1), (m*.96, length+.3), (m*.72, length+.05), (m*.42, length-1.8), (0, length-3)])
    parts = [stock, barrel, ring(1.05, .3).at(z=8), ring(1.05, .28).at(z=11.5), ring(1.35, .28).at(z=length-3.4),
             ring(m*.97, .3).at(z=length), block(1.2, 1.5, 3.2, .25).at(0, -1.0, 6.0),
             wire([(0, 1, 5.2), (0, 2.1, 5.6), (0, 2.1, 7), (0, .9, 7.4)], .28), rod((.9, -.4, 7.2), (1.6, -1.2, 8.3), .42)]
    return blend(.12, *parts)


def trooper(c, pose, seed):
    """Dress a sapper on a set of joints given in base coordinates."""
    P = {k: V(v, dtype=float) for k, v in pose.items()}
    hip, neck = P["hip"], P["neck"]
    for s, side in ((-1, "r"), (1, "l")):
        ankle, knee = P[side+"ankle"], P[side+"knee"]
        ground = pose.get("ground", 3.0)
        c.add(boot((*ankle[:2], ankle[2]-ground), P[side+"toe"], 1.0).at(z=ground-.25))
        c.add(puttee(ankle, knee, 1.35, 1.75), sleeve(knee, hip+[s*2.0, 0, -.6], 2.0, 2.6, seed+s))
        c.add(block(2.3, 1.1, 2.6, .4).along(knee-ankle).at(*(knee+V([0, -1.5, -1.4]))), k=.2)
    chest = hip*.35+neck*.65
    c.add(blend(1.2, ball(4.3, 3.4, 3.6).at(*(hip+[0, 0, .8])), ball(5.0, 3.7, 4.9).at(*chest),
                ball(4.4, 3.0, 2.2).at(*(neck-[0, 0, 1.8]))).carve(
        lambda x, y, z: F(.16)*noise(x, y, z*F(.5), 1.6, 2, seed)))
    for s, side in ((-1, "r"), (1, "l")):
        sh, el, ha = P[side+"shoulder"], P[side+"elbow"], P[side+"hand"]
        d = (ha-el)/np.linalg.norm(ha-el)
        c.add(sleeve(sh, el, 2.05, 1.7, seed+5+s), sleeve(el, ha-d*1.6, 1.7, 1.25, seed+8+s))
        c.add(ball(1.75).at(*el), k=.3)
        c.add(lathe([(1.1, 0), (1.3, .8), (1.9, 2.4), (1.75, 2.7), (1, 2.8)]).along(-d).at(*(ha-d*1.1)))
        for i in range(3):
            c.add(blend(.08, lathe([(2.75-.12*i, 0), (2.72-.12*i, .3), (2.3-.1*i, 1.5), (1.2, 2.3)]),
                        ring(2.7-.12*i, .22).at(z=.15)).rot(y=s*(34-9*i)).at(*(sh+[s*(1.25-.45*i), 0, -1.7+1.25*i])))
        c.add(rivets(sh[:2]+[s*.35, 0], 2.55, sh[2]+1.0, 7, .22))
    # Webbing, pouches and a shell bandolier.
    c.add(lathe([(4.75, 0), (4.85, .2), (4.85, 1.0), (4.75, 1.2)], .82).at(*(hip+[0, 0, 1.4])))
    c.add(block(1.7, .9, 1.5, .2).at(*(hip+[0, -4.0, 1.25])))
    return P


def sapper(c, P, coat, seed, face=0.0, head=None, hose=True, bandolier=True, satchels=(-1, 1), chimes=True, split=.85):
    """Coat, collar, mask, webbing and chime tank shared by every Clapper-Penitent."""
    worn = head or mask_head()
    hip, neck = V(P["hip"]), V(P["neck"])
    c.add(skirt([(z, hip[0]+x, hip[1]+y, rx, ry) for z, x, y, rx, ry in coat], seed+3, 1.5, split, 1.0))
    c.add(Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x-F(hip[0]))-F(2.6), np.abs(y-F(hip[1]-.4))-F(.6)),
                                           np.maximum(z-F(hip[2]), F(coat[0][0]-1.5)-z)),
                [hip[0]-2.6, hip[1]-1.2, coat[0][0]-1.5], [hip[0]+2.6, hip[1]+.4, hip[2]]))
    c.add(lathe([(3.1, 0), (3.6, 1.2), (3.9, 2.3), (3.3, 2.5), (2, 2.4)], .95).carve(
        lambda x, y, z: F(.15)*np.cos(5*np.arctan2(y, x))).at(*(neck+[0, .2, -1.4])))
    head = neck+[0, -.9, .6]
    c.add(worn.rot(z=face).at(*head))
    chest = neck+[0, -3.3, -6.0]
    if hose:
        c.add(block(3.6, 2.0, 3.4, .35).at(*chest), block(3.9, 2.2, .8, .2).at(*(chest+[0, 0, 2.2])))
        tube = curve([head+[-.5, -3.4, .8], chest+[-1.5, -2.0, 5.4], chest+[-1.3, -1.6, 3.8], chest+[-.4, -.4, 2.8]], 22)
        c.add(wire(tube, .72).carve(lambda x, y, z: F(.16)*np.sin(z*F(7.5))))
    for t in (0, .14, .28, .74, .87, 1) if bandolier else ():
        p = neck+V([-4.6, -1.5, -2.2])*(1-t)+V([3.4, -2.8, -9.0])*t+[0, -1.5*np.sin(np.pi*t)-.3, 0]
        c.add(rod(p-[0, 0, .75], p+[0, 0, .6], .5, .45))
    for x, y, a in [(-3.4, -3.3, -35), (3.5, -3.2, 40)]:
        c.add(block(2.1, 1.4, 2.3, .25).rot(z=a).at(*(hip+[x, y, .4])), block(2.3, 1.7, .9, .2).rot(z=a).at(*(hip+[x, y, 1.9])))
    for i in range(4):
        c.add(ball(.36).at(*(hip+[1.5+.12*i, -3.55-.12*i, 3.2+1.7*i])))
    # Canvas satchels sit under the elbows and carry their weight to the coat.
    for s in satchels:
        c.add(block(2.7, 4.3, 4.8, .5).rough(.12, 1.5, seed+s).at(*(hip+[s*5.5, -.7, -3.3])),
              block(3.0, 4.6, 1.8, .4).at(*(hip+[s*5.5, -.7, .1])), ball(.42).at(*(hip+[s*7.0, -.7, .3])),
              rod(hip+[s*5.4, -.7, 1.2], V(P["rshoulder" if s > 0 else "lshoulder"])*[1, 1, 1]+[0, -2.2, 0], .4))
    if not chimes:
        return
    back = neck+[0, 5.6, -8.4]
    c.add(rod(back, back+[0, 0, 7.0], 2.5), block(6.4, 2.2, 1.0, .2).at(*(back-[0, .7, 1.2])))
    for z in (.2, 3.4, 6.6):
        c.add(ring(2.5, .28).at(*(back+[0, 0, z])))
    for i, x in enumerate((-3.0, 0, 3.0)):
        z = 10.0+(2.2 if i == 1 else 0)
        p = back+[x, 1.1, 0]
        c.add(rod(p-[0, 0, 1], p+[0, 0, z], .95), ring(.95, .27).at(*(p+[0, 0, z-.8])),
              lathe([(.95, 0), (1.35, 1), (1.3, 1.2), (.8, 1.1), (0, .3)]).at(*(p+[0, 0, z])))
        c.cut(block(.7, 1, 1.3, .1).at(*(p+[0, 1.1, 1.4+i % 2])))


def build_76():
    c = Clay((-14.2, -14.2, 0), (14.2, 14.2, 47), .125)
    top = 2.9
    mud_base(c, 12.5, top, 761, 20, [(4, -5, 3.4), (-4, 3.2, 3.2)])
    c.add(on_base(11.6, plank(15, 2.6, 1.0, 763).rot(z=28).at(-3.5, -6.3, top-.4), plank(12, 2.6, 1.0, 764).rot(z=35).at(4.2, 6.2, top-.4)))
    pose = dict(hip=(0, .3, 17.0), neck=(0, -.7, 28.6), lankle=(3.7, -4.0, 6.0), lknee=(3.2, -4.0, 11.6), ltoe=(.3, -1),
                rankle=(-3.8, 3.9, 6.0), rknee=(-3.2, 1.2, 11.6), rtoe=(-.45, -1), rshoulder=(-5.5, -.1, 26.6),
                lshoulder=(5.5, -.9, 26.6), relbow=(-6.9, -1.0, 20.2), lelbow=(7.4, -3.2, 20.9), ground=top)
    butt, mouth = V([-5.9, -5.0, 11.6]), V([5.4, -8.2, 29.8])
    axis = (mouth-butt)/np.linalg.norm(mouth-butt)
    for side, t in (("rhand", 7.6), ("lhand", 13.8)):
        pose[side] = tuple(butt+axis*t)
    P = trooper(c, pose, 762)
    sapper(c, pose, [(6.0, 0, 1.4, 8.3, 7.6), (11, 0, .6, 6.7, 6.1), (18.6, 0, 0, 4.7, 3.9)], 762, 9)
    c.add(bell_gun(3.5, 23).along(axis).at(*butt))
    for side, el in (("rhand", "relbow"), ("lhand", "lelbow")):
        c.add(fist(P[side], axis, P[el]-P[side], .95))
    blade = outline([(-1.6, 3.6), (-1.75, 1.2), (0, -.7), (1.75, 1.2), (1.6, 3.6)])
    c.add(slab(blade, .9).rot(z=125).at(-5.3, 5.2, 12.0), rod((-5.2, 5.1, 15.3), (-4.3, 4.6, 24), .55),
          rod((-5.2, 5.6, 24.2), (-3.4, 3.8, 24.2), .5))
    c.add(bell(1.3, 2.5, False).at(4.6, 5.0, 13.2), scroll(1.3, 4.2, 3).rot(z=150).at(2.4, 6.0, 17.6))
    return c, 120_000


# --- 77 Belfry Anchorite ---------------------------------------------------

def pinnacle(w, h):
    """Square shaft with a crocketed spirelet, standing on z = 0."""
    s = h*.5
    spire = Shape(lambda x, y, z: (np.maximum(np.abs(x), np.abs(y))-F(w*.52)*(h-z)/F(h-s))*F(.93),
                  [-w, -w, s], [w, w, h]) & block(4*w, 4*w, h-s, .1).at(z=s)
    parts = [block(w, w, s+.1, .15), block(w*1.35, w*1.35, w*.35, .1).at(z=s-w*.3), spire, ball(w*.24).at(z=h)]
    for t in (.3, .62):
        for a in (0, 90, 180, 270):
            parts.append(ball(w*.17).at(w*.52*(1-t)+.05, 0, s+(h-s)*t).rot(z=a+45))
    return blend(.08, *parts)


def build_77():
    c = Clay((-26, -26, 0), (26, 26, 92), .19)
    c.prop_size = .9
    top = 4.0
    mud_base(c, 25, top, 771, 44, [(-8, -4, 7), (8, 1, 7), (17, -10, 7.5)])
    c.add(skull(1.7).rot(z=-30).at(-2.5, -17.5, top-.2), skull(1.5).rot(z=35, y=14).at(1.2, -19, top-.4),
          on_base(23.8, plank(19, 3.6, 1.4, 772).rot(z=-20).at(-8, 17, top-.5), plank(15, 3.6, 1.4, 773).rot(z=-28).at(3, 19.5, top-.5)))

    # Legs: clawed feet, banded greaves, bell knees and exposed rams.
    for s, fy in ((-1, -5.5), (1, 1.0)):
        x = s*8.3
        foot = blend(.6, block(8.6, 10.5, 3.4, 1.0).at(x, fy+.5, top-.4), block(6.6, 7, 3.2, 1.0).at(x, fy+1, top+2))
        c.add(foot)
        for i in (-1, 0, 1):
            c.add(blend(.3, rod((x+i*2.8, fy-4.0, top+1.3), (x+i*3.3, fy-7.3, top+.6), 1.5, .9)))
            c.add(ball(.5).at(x+i*2.6, fy-3.4, top+2.8))
        c.add(rod((x, fy+3.5, top+1.2), (x, fy+6.6, top+.6), 1.7, 1.1))
        ankle, knee, hip = V([x, fy+.6, top+4]), V([s*8.7, fy-.8, 17.0]), V([s*6.6, 0, 26])
        c.add(rod(ankle, knee, 2.4, 2.8), rod(knee, hip, 3.0, 4.4))
        shin = lathe([(4.1, 0), (4.3, .6), (3.6, 2.0), (3.35, 5), (3.7, 8), (3.4, 8.6), (0, 8.6)], 1, 1).rot(x=6)
        c.add(shin.at(x, fy+.4, top+3.4), ring(4.15, .4).at(x, fy+.4, top+3.8))
        c.add(slab(fork(6.2, 3.0), 1.3).rot(x=4).at(x, fy-3.4, top+5.4))
        c.add(pauldron(4.1, 4.4).rot(x=22).at(s*8.7, fy-1.6, 15.2))
        for q in (-1, 1):
            a, b = V([x+q*3.5, fy+4.0, top+3.0]), V([s*7.5+q*2.4, 3.4, 23.5])
            c.add(rod(a, a*.45+b*.55, 1.15), rod(a, b, .68), ring(1.15, .28).along(b-a).at(*(a*.5+b*.5)))
    # Hips, with lancet tassets and a chained reliquary between them.
    c.add(lathe([(4.8, 18.6), (6.4, 20), (8.6, 22.4), (11.4, 26.2), (12.4, 28.4), (0, 28.4)], .93))
    for a in np.arange(0, 360, 30):
        c.add(rod((0, -5.4, 19.4), (0, -11.6, 27.2), .5).rot(z=a))
    tasset = lambda w, h: blend(.1, slab(outline(lancet(w, h*.5)), 1.4, .3), slab(outline(lancet(w, h*.5), holes=[lancet(w-1.7, h*.5, .85)]), 2.2, .2))
    for a, w in ((-62, 6.6), (62, 6.6), (118, 6.6), (-118, 6.6), (180, 7.6)):
        c.add(tasset(w, 9).rot(y=180).rot(x=36).at(0, -11.0, 28.2).rot(z=a))
    c.add(tasset(7.4, 10.5).rot(y=180).rot(x=30).at(0, -11.8, 28.4), slab(fork(6.2, 3.2), 1.2).rot(x=30).at(0, -7.5, 19.6))
    # The bell's own clapper hangs between the legs and rests on the ground.
    c.add(lathe([(2.2, 0), (3.1, 1.2), (3.5, 2.8), (3.1, 4.6), (2.0, 6.8), (1.4, 10), (1.5, 15), (3, 17)], 1, 1).at(0, 0, top-.4),
          ring(3.4, .4).at(z=top+2.4), ring(1.6, .4).at(z=top+8))

    # The great bell that serves as a body.
    base, R, H = 28.0, 13.6, 29.5
    c.add(bell(R, H, True, False, .42).at(z=base))
    c.add(rivets((0, 0), R*.93, base+2.5, 28, .42))
    c.add(round_text("VIVOS · VOCO · MORTVOS · PLANGO · FVLGVRA · FRANGO · ", 2.35, 10.5, .55, .05).at(z=base+5.2))
    for a in np.arange(0, 360, 30):
        if a not in (0, 30, 330):
            c.add(wire([V([0, -R*bell_radius(t)-.05, base+H*t]) for t in (.40, .5, .59)], .36).rot(z=a+15))
    # Niche: a walled-in anchorite prays behind a broken grille.
    door = lancet(9.4, 8.6)
    c.cut(slab(outline(door), 9, .1).at(0, -8.6, base+6.0))
    frame = slab(outline(lancet(13.0, 8.9, -1.0), holes=[door]), 5.2, .25)
    c.add(frame.at(0, -9.0, base+6.0), slab(outline(lancet(11.3, 8.8, -.2), holes=[lancet(10.4, 8.7, -.2)]), 6.0, .15).at(0, -9.0, base+6.0))
    c.add(block(13.6, 5.6, 1.4, .3).at(0, -9.4, base+4.4))
    for s in (-1, 1):
        c.add(pinnacle(2.0, 17).at(s*7.1, -9.6, base+5.6))
    c.add(slab(fork(5.6, 2.9), 1.2).at(0, -9.6, base+24.6))
    monk = blend(.5, lathe([(3.9, 0), (3.4, 2.4), (3.0, 5.0), (2.1, 7.4), (0, 8)]).carve(
        lambda x, y, z: F(.3)*np.cos(9*np.arctan2(y, x))*smoothstep(8, 2, z)),
        blend(.4, ball(2.2, 2.3, 2.5).at(0, 0, 9.2), ball(1.0, 1.2, 1.4).at(0, .5, 11.2)))
    monk = monk - ball(1.55, 1.6, 1.8).at(0, -1.7, 9.0)
    c.add(monk.at(0, -6.7, base+5.8), skull(1.2).at(0, -7.6, base+13.6))
    for s in (-1, 1):
        c.add(sleeve((s*2.4, -7.2, base+12.0), (s*2.3, -9.2, base+9.2), 1.2, 1.1, 780+s), sleeve((s*2.3, -9.2, base+9.2), (s*.5, -10.3, base+11.0), 1.1, .8, 782+s),
              wire([(s*.42, -10.4, base+11), (s*.3, -10.5, base+12.9)], [.6, .35]))
        c.add(candle(2.6 if s < 0 else 1.7, .72, s).at(s*3.6, -10.8, base+5.6), rod((s*3.2, -11.0, base+6), (s*3.2, -11.0, base+(17 if s < 0 else 9.4)), .42))

    # Belfry: open lantern, hanging bell, crocketed spire.
    z = base+H*.93
    c.add(lathe([(8.0, 0), (8.3, .5), (8.3, 1.5), (7.0, 2.4), (6.6, 3.2), (0, 3.2)], 1, 0).at(z=z), rivets((0, 0), 8.1, z+1, 20, .34))
    z += 3.0
    c.add(bell(2.7, 5.6, True, True, .22).at(z=z+.4), block(4.2, 4.2, .9, .2).at(z=z-.2))
    arch = outline([(-4.9, 0), (4.9, 0), (4.9, 9.8), (-4.9, 9.8)], holes=[lancet(6.0, 3.9, -.5)])
    for a in (0, 90):
        for s in (-1, 1):
            c.add(slab(arch, 1.5, .15).at(0, s*4.2, z).rot(z=a), slab(outline([(-3.6, 9.2), (3.6, 9.2), (0, 14.4)]), 1.7, .2).at(0, s*4.3, z).rot(z=a))
    for x in (-1, 1):
        for y in (-1, 1):
            c.add(pinnacle(1.9, 15.5).at(x*4.6, y*4.6, z-.3))
    spire = Shape(lambda x, y, q: (np.maximum(np.maximum(np.abs(x), np.abs(y)), (np.abs(x)+np.abs(y))*F(.7071))
                                   - F(4.7)*(17.5-q)/F(17.5))*F(.96) - F(.1)*(np.mod(q, 1.5) < .85), [-5, -5, 0], [5, 5, 15.8])
    c.add((spire & block(12, 12, 15.8, .1)).at(z=z+9.2))
    for t in (.24, .46, .68):
        for a in range(4):
            c.add(ball(.62).at(4.5*(1-t)*1.0, 0, z+9.2+17.5*t).rot(z=90*a))
    c.add(slab(fork(6.0, 3.2), 1.7, .25).at(0, 0, z+23.0))

    # Shoulders.
    for s in (-1, 1):
        c.add(rod((s*7, 0, 47), (s*13.4, 0, 45.5), 4.2, 4.6))
        for i in range(2):
            c.add(pauldron(6.0-.4*i, 4.2).rot(y=s*(24-6*i)).at(s*(16.2-.7*i), 0, 39.6+2.3*i))
        c.add(pauldron(7.2, 8.4).rot(y=s*13).at(s*14.9, 0, 45.0), rivets((s*14.9, 0), 6.6, 46.8, 14, .42))
        c.add(slab(fork(5.4, 2.9), 1.4).rot(x=-14).rot(z=s*26).at(s*17.4, -5.6, 46.4))
        for i, (x, y, h) in enumerate([(14, -1.6, 3.8), (15.8, .6, 2.4), (13.1, 1.4, 2.8), (15.9, -2.4, 1.7)]):
            c.add(candle(h, .82, i).at(s*x, y, 52.4 if i else 52.8))
        c.add(chain(curve([(s*9.0, -8.6, 45), (s*11.6, -9.0, 41), (s*14.6, -7.0, 44.6)], 20), 1.7, .4))

    # Left arm: a bell cast as a hammer, planted at rest.
    h = V([17.2, -10.2, 0])
    c.add(sleeve((15.6, 0, 43), (18.2, -1.4, 33.5), 3.3, 2.8, 790), ball(3.1).at(18.2, -1.4, 33.6))
    d = h+[0, 0, 28]-V([18.2, -1.4, 33.6])
    d /= np.linalg.norm(d)
    c.add(lathe([(2.4, 0), (2.7, 1.4), (3.5, 4.6), (3.3, 5.2), (0, 5.2)]).along(-d).at(*(h+[0, 0, 28]-d*2.0)))
    c.add(fist(h+[0, 0, 28], (0, 0, 1), -d, 1.75))
    c.add(rod(h+[0, 0, 12], h+[0, 0, 36], 1.35), ball(2.0).at(*h[:2], 37), ring(1.5, .45).at(*h[:2], 33.8), ring(1.5, .45).at(*h[:2], 22.6))
    c.add(bell(6.6, 12.8, True, False, .36).at(*h[:2], top-.4), block(4.6, 4.6, 2.6, .4).at(*h[:2], 15.0), rivets(h[:2], 5.9, top+.8, 14, .36))
    c.add(scroll(2.2, 7.5, 4).scale(1.0).rot(z=20).at(18.4, -11.9, 24.0))

    # Right arm: three-rank organ gun.
    g, ax = V([-16.4, 1.6, 26.5]), V([.05, -.64, .77])
    ax /= np.linalg.norm(ax)
    c.add(sleeve((-15.6, 0, 43), (-17.6, 1.6, 34.0), 3.3, 3.0, 791), ball(3.2).at(-17.6, 1.6, 34))
    chest = block(8.8, 5.6, 9.5, .6) | block(9.6, 6.4, 1.2, .3).at(z=1.0) | block(9.6, 6.4, 1.2, .3).at(z=7.4)
    c.add(chest.along(ax).at(*g))
    side = np.cross(ax, [1, 0, 0])
    for i, x in enumerate((-2.9, 0, 2.9)):
        l = (22.5, 25.5, 22.5)[i]
        pipe = blend(.15, lathe([(1.25, 6), (1.25, l-4), (1.6, l-1.8), (2.55, l), (2.35, l+.25), (1.5, l-.9), (.8, l-3), (0, l-3.2)]),
                     ring(1.3, .34).at(z=11.5), ring(1.3, .34).at(z=l-4.2), ring(2.4, .3).at(z=l))
        c.add(pipe.along(ax).at(*(g+[x, 0, 0])))
        c.recess(rod((0, -1.6, 13.2), (0, -1.6, 14.6), .55).along(ax).at(*(g+[x, 0, 0])))
        c.add(rod(g+[x*.8, 0, 0]+side*3.0+ax*2, g+[x*.8, 0, 0]+side*3.0+ax*11, .62))
    c.add((block(9.2, 1.4, 1.6, .3)).along(ax).at(*(g+ax*16)))
    c.add(chain(curve([g+[-3.6, -1, 1], (-20.4, -4.5, 21.5), (-17.4, -7.0, 24.0), g+ax*11+[-2, 1, -1]], 24), 1.7, .4))
    c.add(rod((-14.2, 1.2, 20.5), (-16.2, 1.8, 28), 3.0, 3.8))

    # Furnace and organ stacks on the back.
    c.add(rod((-4.8, 11.6, 34), (-4.8, 11.6, 46), 3.7), rod((4.8, 11.6, 34), (4.8, 11.6, 46), 3.7))
    for s in (-1, 1):
        for q in (34.5, 40, 45.5):
            c.add(ring(3.7, .46).at(s*4.8, 11.6, q))
        c.add(rivets((s*4.8, 11.6), 3.75, 37.2, 12, .36), rivets((s*4.8, 11.6), 3.75, 42.8, 12, .36))
        for i, (dx, l) in enumerate(((6.4, 62), (3.2, 66.5))):
            x = s*dx
            c.add(rod((x, 12.8, 45), (x, 12.8, l-2), 1.5), lathe([(1.5, 0), (1.7, 1), (2.6, 2.6), (2.4, 2.9), (1.5, 2.0), (0, 1.5)]).at(x, 12.8, l-2.6),
                  ring(1.55, .36).at(x, 12.8, 52), ring(1.55, .36).at(x, 12.8, l-3.4))
            c.recess(block(1.5, 1.4, 1.5, .1).at(x, 14.4, 54.5))
        c.add(wire(curve([(s*8.2, 12, 37), (s*11.6, 10, 40), (s*11.4, 6, 45)], 18), .95).carve(
            lambda x, y, z: F(.2)*np.sin((x*x+z*z)*F(.09)*4)))
    c.add(block(5.6, 5, 10.5, .4).at(0, 12.6, 34), slab(outline(lancet(4.4, 4.6)), 1.4, .2).at(0, 15.2, 35.4))
    c.recess([block(3.0, 1.2, .6, .05).at(0, 16.0, 36.6+1.3*i) for i in range(4)])
    return c, 190_000


# --- 78 Resonance Bell-Mortar ----------------------------------------------

def build_78():
    c = Clay((-31, -31, 0), (31, 31, 56), .21)
    top = 4.0
    c.add(lathe([(30, -2), (30, 1.0), (29.1, top-.6), (28.6, top-.2)]), lathe([(28.8, -2), (28.8, top-.5), (28, top-.1)]).carve(
        lambda x, y, z: F(.4)*noise(x, y, 0*z, 4, 3, 780)*smoothstep(top-1.4, top-.5, z)))
    rng = np.random.default_rng(781)
    disc = lathe([(27.6, 0), (27.6, 8)])
    for i, y in enumerate(np.arange(-7.6, 26, 4.75)):
        c.add(plank(55+rng.uniform(-4, 0), 4.35, 1.7, 782+i).rot(z=rng.uniform(-1.2, 1.2)).at(rng.uniform(-1, 1), y, top-.6+rng.uniform(-.12, .15)) & disc)
    deck = top+1.0

    # Sandbag breastwork across the front.
    for row, (rad, n, a0) in enumerate(((23.6, 8, 63), (23.2, 7, 55), (22.9, 4, 27))):
        for i, a in enumerate(np.linspace(-a0, a0, n)):
            if row == 2 and i in (1, 2):
                continue
            q = np.radians(a)
            c.add(sandbag(8.6, 5.6, 4.1, 800+10*row+i).rot(x=rng.uniform(-4, 4), z=a+rng.uniform(-6, 6)).at(
                rad*np.sin(q), -rad*np.cos(q), top-.7+3.35*row), k=.15)
    for i in range(18):
        a, r = np.radians(rng.uniform(-150, -30)), rng.uniform(24.5, 27.5)
        s = rng.uniform(1.2, 2.6)
        c.add(stone(s*1.3, s, s, 840+i).rot(rng.uniform(-20, 20), 0, rng.uniform(0, 180)).at(r*np.cos(a), r*np.sin(a), top-.7))

    # Carriage: iron bed, pierced lancet cheeks, trunnion caps and hand wheels.
    pivot = V([0, 1.5, 21.0])
    c.add(block(25, 25, 2.4, .5).at(0, 1.5, deck-.5), block(21.5, 21, 2.0, .4).at(0, 1.5, deck+1.6))
    c.add([ball(.62).at(x, y, deck+1.9) for x in (-11.6, 11.6) for y in np.linspace(-9.5, 12.5, 8)])
    cheek = outline([(-10.5, 0), (10.5, 0), (8.7, 5), (5.4, 14.2), (3.8, 16.6), (-3.8, 16.6), (-5.4, 14.2), (-8.7, 5)],
                    holes=[lancet(3.8, 4.4, 2.0)+[-4.0, 0], lancet(3.8, 4.4, 2.0)+[4.0, 0]])
    rim = outline([(-10.5, 0), (10.5, 0), (8.7, 5), (5.4, 14.2), (3.8, 16.6), (-3.8, 16.6), (-5.4, 14.2), (-8.7, 5)],
                  holes=[[(-8.8, 1.2), (8.8, 1.2), (7.3, 4.8), (4.2, 13.6), (3, 15.4), (-3, 15.4), (-4.2, 13.6), (-7.3, 4.8)]])
    for s in (-1, 1):
        c.add(slab(cheek, 2.6, .3).rot(z=90).at(s*11.0, 1.5, deck+1.8), slab(rim, 3.8, .3).rot(z=90).at(s*11.0, 1.5, deck+1.8))
        c.add(rod((0, *pivot[1:]), (s*13.4, *pivot[1:]), 2.6), lathe([(3.6, 0), (3.6, 1.4), (2.8, 2.2), (0, 2.6)]).rot(y=s*90).at(s*12.2, *pivot[1:]))
        c.add([ball(.45).at(s*13.7, pivot[1]+2.8*np.cos(a), pivot[2]+2.8*np.sin(a)) for a in np.arange(0, 6.2, np.pi/3)])
        c.add(slab(fork(5.8, 3.0), 1.2).rot(z=90).at(s*12.6, 1.5, deck+9.5))
        c.add(spoked_wheel(4.3).rot(y=s*78).at(s*14.6, 9.5, deck+7.6), rod((s*9.8, 9.5, deck+7.2), (s*14.6, 9.5, deck+7.6), 1.1),
              rod((s*16.0, 9.5, deck+3.8), (s*17.6, 9.5, deck+3.6), .7))
        for y in (-6.4, 9.4):
            c.add(rod((s*11, y, deck+2), (s*11, y, deck+5.4), 1.7, 1.2))

    # Inverted cathedral bell, muzzle up and forward.
    ax = V([0, -.6, .8])
    L, R = 33.0, 15.2
    outer = blend(.15, lathe((BELL*[R, L])[::-1]*[1, -1]+[0, L], soft=2),
                  *[ring(R*bell_radius(t), .48, 1.1).at(z=L*(1-t)) for t in (.0, .12, .17, .43, .47, .78, .84)])
    outer = blend(.1, outer, *[wire([V([R*bell_radius(t)+.05, 0, L*(1-t)]) for t in (.5, .6, .7, .76)], .42).rot(z=a) for a in range(0, 360, 30)])
    # Lettering reads from below the muzzle, so it is turned over with the bell.
    words = round_text("SANCTA · BARBARA · ORA · PRO · NOBIS · ", 3.0, R*.70, .62, .06)
    axis_at = pivot-ax*13.5
    tilt = lambda s: s.along(ax).at(*axis_at)
    c.add(tilt(outer), tilt(words.at(z=L*.62)))
    c.add(tilt(lathe([(0, -3.4), (2.2, -3.2), (3.2, -1.6), (4.2, .6), (4.2, 1.4)])))
    c.add(slab(outline([(-8.5, 0), (8.5, 0), (10.5, 11), (-10.5, 11)]), 3.4, .4).at(0, -8.7, deck+1))
    bore = lathe((BELL*[R-1.9, L-4.5])[::-1]*[1, -1]+[0, L+.6], soft=2)
    c.cut(tilt(bore))
    c.add(tilt(rod((0, 0, 4), (0, 0, 19), 1.2)), tilt(lathe([(1.2, 0), (3.0, 2.2), (3.4, 4), (2.7, 6), (0, 7)]).at(z=17.5)))
    # Toothed elevating arc and a breech cradle.
    arc = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(1.3), np.abs(np.sqrt(y*y+z*z)-F(12.2)
                - F(.55)*np.sign(np.sin(np.arctan2(z, y)*F(44))))-F(1.3)), np.maximum(z-F(-4), y-F(11.6))), [-1.3, -4, -14.6], [1.3, 13, -4])
    c.add(arc.at(*pivot), block(9, 12, 6.5, .6).at(0, 7.4, deck+2.4))
    # Riveted gun shield with a fork-shaped sight slot.
    plate = outline([(-15.5, 0), (15.5, 0), (15.5, 9), (12.6, 12.8), (8, 13.4), (6.4, 8.4), (-6.4, 8.4), (-8, 13.4), (-12.6, 12.8), (-15.5, 9)])
    c.add(slab(plate, 1.7, .25).rot(x=6).at(0, -11.6, deck))
    c.add([ball(.52).at(x, -12.5-(.1 if z < 5 else -.5), deck+z) for x in (-14.2, -10.6, 10.6, 14.2) for z in (1.6, 5, 8.4)])
    for s in (-1, 1):
        c.add(slab(fork(6.4, 3.3), 1.2).rot(x=6).at(s*12.3, -12.0, deck+3.0), rod((s*13, -10.8, deck+8), (s*11.4, -4, deck+2.4), .9))

    # Crew: a loader hugging the next round and a gunner on the lanyard.
    crew = [(19.4, 12.8, -58, 7801), (-19.4, 12.8, 52, 7802)]
    for n, (x, y, turn, seed) in enumerate(crew):
        st = Stage(c, x, y, deck-3.0, turn)
        pose = dict(hip=(0, .3, 16.6), neck=(0, -.9, 28.0), lankle=(3.5, -2.2, 6.0), lknee=(3.3, -3.4, 11.4), ltoe=(.3, -1),
                    rankle=(-3.5, 2.4, 6.0), rknee=(-3.2, .6, 11.4), rtoe=(-.4, -1), rshoulder=(-5.4, -.3, 26.0),
                    lshoulder=(5.4, -.3, 26.0), relbow=(-7.0, -2.4, 19.9), lelbow=(7.0, -2.4, 19.9), ground=3.0)
        if n == 0:
            pose.update(rhand=(-2.4, -7.5, 20.2), lhand=(2.4, -7.6, 22.0))
        else:
            pose.update(rhand=(-3.6, -6.6, 22.4), lhand=(1.6, -7.2, 20.4))
        P = trooper(st, pose, seed)
        sapper(st, pose, [(5.6, 0, 1.1, 7.4, 6.9), (11, 0, .5, 6.2, 5.8), (18.2, 0, 0, 4.7, 3.9)], seed, 0)
        if n == 0:
            st.add(shell(3.1, 15).at(0, -8.3, 13.6), rod((0, -5.6, 10), (0, -7.6, 14.4), 1.6))
            st.add(fist(P["rhand"]+[-.5, -.8, 0], (0, 0, 1), P["relbow"]-P["rhand"], .95), fist(P["lhand"]+[.5, -.8, 0], (0, 0, 1), P["lelbow"]-P["lhand"], .95))
        else:
            # A clapper maul for sounding the bell between shots.
            haft = (V([-3.0, -7.6, 26]), V([1.4, -9.4, 8]))
            w = haft[0]-haft[1]
            st.add(rod(*haft, .72), ball(1.0).at(*haft[0]), bell(3.0, 5.6, True, False, .22).at(1.6, -9.5, 2.8))
            for side in ("rhand", "lhand"):
                t = (P[side][2]-8)/18
                st.add(fist(haft[1]+w*t, w, P[side[0]+"elbow"]-P[side], .95))
    # Ready rounds, a crate and the battery's standard.
    for x, y, h in [(-4.6, 22.2, 12.6), (1.2, 24.2, 12.6), (6.6, 21.8, 12.6)]:
        c.add(shell(2.5, h).at(x, y, deck-.2))
    pole = V([-25.2, -.6, deck-1])
    c.add(rod(pole, pole+[0, 0, 31], 1.15, .95), slab(fork(13, 6.4), 1.8, .3).rot(z=90).at(*(pole+[0, 0, 29.6])), lathe([(2.6, 0), (2.4, 1.2), (1.2, 2.6), (0, 2.6)]).at(*pole))
    for q in (10, 28):
        c.add(ring(1.15, .4).at(*(pole+[0, 0, q])))
    cloth = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x-F(.5)*np.sin(y*F(1.2)+z*F(.15)))-F(.55), np.maximum(y-F(8.6), -y)),
                                             np.maximum(z, F(-13)+np.abs(y-F(4.3))*F(.9)-z)), [-1.2, 0, -13], [1.2, 8.6, 0])
    c.add(cloth.at(*(pole+[0, .3, 27])), rod(pole+[0, 0, 27], pole+[0, 9, 27], .7), slab(fork(7.6, 3.9), 2.7).rot(z=90).at(*(pole+[0, 4.6, 16.6])))
    c.add(scroll(2, 7, 5).rot(z=-90).at(*(pole+[-1.0, 0, 21])))
    return c, 230_000


# --- masonry ---------------------------------------------------------------

def ashlar(u, z, course, length, seed, joint=.62, depth=.75):
    """Displacement for coursed stone: sunk joints, uneven faces, tooling and chips."""
    row = np.floor(z/F(course))
    shift = np.mod(row*F(.5)+np.sin(row*F(7.3)+F(seed))*F(.16), 1)
    c = u/F(length)+shift
    col = np.floor(c)
    pick = np.sin(row*F(12.99)+col*F(78.23)+F(seed)*F(3.7))*F(43.758)
    pick = pick-np.floor(pick)
    edge = np.minimum(np.minimum(c-col, 1-(c-col))*F(length), np.minimum(z-row*F(course), (row+1)*F(course)-z))
    groove = -F(depth)*(1-smoothstep(joint*.35, joint*1.15, edge))
    return groove + (pick-F(.5))*F(.5) + F(.16)*noise(u, z, pick*9, 1.1, 2, seed) - F(.7)*smoothstep(.45, .75, noise(u, z, 0*z, 5.5, 2, seed+4))


def wall(length, thick, top, seed, course=7.0, block_len=13.0):
    """Ruined wall along x centred on y = 0. Top(u) gives a height, snapped to whole stones."""
    half = length/2
    samples = np.arange(-half, half+.01, block_len/2)
    hs = V([np.round(top(u+block_len/4)/course)*course for u in samples])

    def fn(x, y, z):
        end = np.abs(x) > half-1.4
        face = np.abs(y) > thick/2-1.6
        u = np.where(end & ~face, y+F(half), x)
        d = np.maximum(np.abs(x)-F(half-.5), np.abs(y)-F(thick/2-.5))
        i = np.clip(((x+F(half))/F(block_len/2)).astype(int), 0, len(hs)-1)
        h = hs[i].astype(F)
        lid = z-h+F(.5)+F(.5)*np.abs(noise(x, y, 0*z, 3.0, 2, seed+9))
        return np.maximum(d-ashlar(u, z, course, block_len, seed), lid)
    return Shape(fn, [-half-.7, -thick/2-.7, 0], [half+.7, thick/2+.7, hs.max()])


def buttress(w, d, h, seed):
    """Stepped buttress projecting along -y, with weathered set-offs."""
    parts = []
    for i, (t, q) in enumerate(((.42, 1.0), (.72, .72), (1.0, .46))):
        H, D = h*t, d*q
        body = Shape(lambda x, y, z, H=H, D=D: np.maximum(np.maximum(np.abs(x)-F(w/2-.4), np.maximum(-y-F(D-.4), y-F(2))), (z-F(H)-(y+F(D))*F(1.2))*F(.64))
                     - ashlar(np.where(np.abs(x) > w/2-1.2, y, x+F(w/2)), z, 7.0, w*1.01, seed+i)*F(.8), [-w/2-.5, -D-.5, 0], [w/2+.5, 2, H+D*1.2+2.4])
        parts.append(body)
        parts.append(Shape(lambda x, y, z, H=H, D=D: np.maximum(np.maximum(np.abs(x)-F(w/2+.5), np.abs(z-F(H)-(y+F(D))*F(1.2))*F(.64)-F(.7)), np.maximum(-y-F(D+.8), y-F(1))),
                           [-w/2-.5, -D-.8, H-2.2], [w/2+.5, 1, H+D*1.2+3]))
    return blend(0, *parts)


def saint():
    """Saint Barbara with her tower and palm, about 21 mm tall."""
    gown = lathe([(3.3, 0), (2.9, 3), (2.45, 7.5), (1.9, 11.5), (2.3, 13.4), (2.45, 15), (1.3, 16.6), (0, 16.9)], .82, 1).carve(
        lambda x, y, z: F(.34)*np.cos(8*np.arctan2(y, x)+z*F(.12))*smoothstep(13, 5, z))
    veil = blend(.3, ball(1.5, 1.65, 1.8).at(0, .1, 18.3), ball(2.2, 1.5, 2.4).at(0, .8, 15.6)) - ball(.95, 1, 1.25).at(0, -1.35, 18.1)
    crown = ring(1.35, .28).at(0, .1, 19.6) | blend(0, *[rod((1.3*np.cos(a), .1+1.3*np.sin(a), 19.5), (1.45*np.cos(a), .1+1.45*np.sin(a), 20.8), .3, .2) for a in np.arange(0, 6.2, np.pi/3)])
    tower = blend(.05, lathe([(1.05, 0), (1.05, 4), (1.3, 4.3), (1.3, 5.2), (0, 5.2)]), lathe([(1.2, 5.1), (0, 7.4)])).at(1.7, -2.0, 11.2)
    arms = blend(.3, sleeve((-2.1, -.4, 14.6), (-2.3, -1.9, 11.6), .85, .75, 1), sleeve((-2.3, -1.9, 11.6), (-1.0, -2.6, 13.2), .7, .5, 2),
                 sleeve((2.1, -.4, 14.6), (2.9, -1.4, 11.6), .85, .75, 3), sleeve((2.9, -1.4, 11.6), (1.3, -2.6, 11.0), .7, .5, 4))
    palm = wire(curve([(-1.0, -2.7, 11.6), (-1.3, -2.8, 15), (-1.9, -2.5, 18)], 10), .4)
    return blend(.1, gown, veil, crown, tower, arms, palm, ball(1.0, 1.0, 1.25).at(0, -.5, 18.1))


# --- 79 Fallen Great Belfry ------------------------------------------------

def build_79():
    c = Clay((-58, -56, 0), (58, 56, 130), .3)
    ground, deck = 5.0, 78.0
    rng = np.random.default_rng(790)

    # Broken paved floor.
    def paving(x, y, z):
        r = np.floor(y/F(13))
        q = x/F(15)+np.mod(r*F(.5), 1)
        k = np.floor(q)
        e = np.minimum(np.minimum(q-k, 1-(q-k))*F(15), np.minimum(y-r*F(13), (r+1)*F(13)-y))
        h = np.sin(r*F(17.1)+k*F(41.3))*F(.35)
        return smoothstep(2.5, 4, z)*(-F(.8)*(1-smoothstep(.25, .8, e))+h+F(.14)*noise(x, y, 0*z, 1.3, 2, 3))
    edge = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(56)+F(.35)*z, np.abs(y)-F(54)+F(.35)*z)
                 + F(1.1)*np.maximum(0, noise(x, y, z, 7, 2, 4))*(z > .8), z-F(ground)), [-56, -54, -3], [56, 54, ground])
    c.add(edge.carve(paving, .6))

    # Walls. Back runs along x, the wing along y, with a stub on the right.
    back = lambda u: 112 if u < -37 else (105 if u < -13 else (98 if u < -6 else (91 if u < 33 else 98)))
    c.add(wall(100, 12, back, 791).at(0, 38, 0))
    wing = lambda u: 112 if u > 28 else (105 if u > 2 else (98 if u > -8 else (91 if u > -21 else (70 if u > -27 else (49 if u > -34 else 28)))))
    c.add(wall(84, 12, wing, 792).rot(z=90).at(-44, 2, 0))
    stub = lambda u: 98 if u > 8 else (91 if u > -6 else 84)
    c.add(wall(50, 12, stub, 793).rot(z=90).at(44, 19, 0))

    # Two vaulted bays carry the gallery.
    front, rear = -7.0, 33.0
    def vault(x, y, z):
        d = np.maximum(np.maximum(np.abs(x)-F(39), np.maximum(F(front)-y, y-F(rear))), z-F(deck))
        face = y < front+2
        return d-np.where(face, ashlar(x, z, 6.5, 12, 7), F(.25)*noise(x, y, z, 4, 2, 6))
    c.add(Shape(vault, [-39, front-.6, 2], [39, rear, deck]))
    bay = lancet(35.4, 25, 0)
    for s in (-1, 1):
        x = s*20.7
        c.cut(slab(outline(bay), rear-front+4, .05).at(x, (rear+front)/2-.2, ground))
        for grow, y, t in ((3.0, front-.9, 3.0), (1.5, front-1.7, 3.0)):
            ribs = outline(lancet(35.4+2*grow, 25, 0), holes=[bay])
            c.add(slab(ribs, t, .4).at(x, y+.6, ground))
        for y in (8.5, 24.5):
            rib = outline(lancet(36.6, 25, 0), holes=[lancet(34, 25.3, -4)])
            c.add(slab(rib, 3.2, .7).at(x, y, ground))
        for q in (-1, 1):
            c.add(lathe([(2.7, 0), (2.7, 1.2), (1.9, 2.4), (1.6, 3.2), (1.6, 21.6), (2.0, 22.4), (2.9, 25), (2.9, 26.2), (0, 26.2)]).at(x+q*19.4, front-1.4, ground-.4))
    c.cut(slab(outline(lancet(28, 20, 0)), 10, .05).rot(z=90).at(0, 15, ground))
    # Doors out of each bay.
    door = lancet(26, 24, 0)
    c.cut(slab(outline(door), 20, .05).at(20.7, 38, ground), slab(outline(lancet(27, 24, 0)), 20, .05).rot(z=90).at(-44, 12, ground))
    for sh in (slab(outline(lancet(30, 24, 0), holes=[door]), 3, .4).at(20.7, 44.4, ground), slab(outline(lancet(33, 24, 0), holes=[lancet(30.8, 24, 0)]), 4.4, .4).at(20.7, 44.4, ground),
               slab(outline(lancet(31, 24, 0), holes=[lancet(27, 24, -4)]), 3, .4).rot(z=90).at(-50.4, 12, ground), slab(outline(lancet(34, 24, 0), holes=[lancet(31.8, 24, 0)]), 4.4, .4).rot(z=90).at(-50.4, 12, ground)):
        c.add(sh)
    # Blind tracery on the outside of the left bay.
    tall = lancet(15, 27, 0)
    c.cut(slab(outline(tall), 4, .1).at(-20.7, 44.4, 16))
    c.add(slab(outline(lancet(19, 27, -2), holes=[tall]), 3.4, .4).at(-20.7, 44.4, 16),
          slab(outline(lancet(7.9, 21, 0)+[-3.6, 0], lancet(7.9, 21, 0)+[3.6, 0], holes=[lancet(5.6, 21, 1)+[-3.75, 0], lancet(5.6, 21, 1)+[3.75, 0]]), 2.4, .3).at(-20.7, 43.6, 16))
    c.add(slab(fork(9.5, 5), 3, .3).at(-20.7, 43.6, 49.5))

    # Belfry openings above the deck, their tracery half shot away.
    lights = lancet(14.5, 5, 0)
    for x, broken in ((-25, False), (3, True)):
        c.cut(slab(outline(lights), 20, .05).at(x, 38, deck+3))
        c.add(slab(outline(lancet(18, 5, -1.5), holes=[lights]), 13.6, .5).at(x, 38, deck+3) & wall(100, 16, back, 791).at(0, 38, 0))
        c.add(rod((x, 38, deck+4), (x, 38, deck+(12 if not broken else 8)), 1.3, 1.1))
        if not broken:
            pair = outline(lancet(8.4, 5, 0)+[-3.7, 0], lancet(8.4, 5, 0)+[3.7, 0], holes=[lancet(5.6, 5, -1)+[-3.8, 0], lancet(5.6, 5, -1)+[3.8, 0]])
            c.add(slab(pair, 2.6, .5).at(x, 38, deck+3))
    c.cut(slab(outline(lancet(12.5, 5, 0)), 20, .05).rot(z=90).at(-44, 14, deck+3))
    c.add(slab(outline(lancet(16, 5, -1.5), holes=[lancet(12.5, 5, 0)]), 13.6, .5).rot(z=90).at(-44, 14, deck+3) & wall(84, 16, wing, 792).rot(z=90).at(-44, 2, 0))

    # String courses, buttresses and gargoyle spouts.
    strip = outline([(-1.0, 0), (1.6, 2.6), (1.6, 3.8), (-1, 5)])
    for x, y, l, a in ((0, 44, 100, 180), (-50, 14, 59, 90), (50, 19, 50, -90)):
        run = Shape(lambda p, q, r, l=l: np.maximum(strip(q, r), np.abs(p)-F(l/2+.8)), [-l/2-.8, -1, 0], [l/2+.8, 1.7, 5]).rough(.15, 3, 5)
        c.add(run.rot(z=180 if a == 180 else a).rot(z=180).at(x, y, deck-3.5))
    for x, y, a, h in ((-44, 43, 180, 96), (44, 43, 180, 78), (-1.5, 43, 180, 70), (-49, 36, -90, 92), (-49, -30, -90, 40), (49, 36, 90, 78), (49, 0, 90, 60)):
        c.add(buttress(9.5, 7.5, h, int(abs(x*3+y))).rot(z=a).at(x, y, 1))

    # Gallery front: cornice, pierced balustrade with a breach for the ladder side.
    c.add(Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(39.4), z-F(deck)), np.maximum(F(front-3)-y-np.minimum(0, z-F(deck-3.2))*F(1.0), y-F(front+4)))
                - F(.12)*noise(x, y, z, 1.6, 2, 9), [-39.4, front-3.2, deck-8], [39.4, front+4, deck+.2]))
    c.cut(Shape(lambda x, y, z: np.maximum(np.minimum(np.abs(np.mod(x+F(6)*np.mod(np.floor(y/F(10)), 2), 12)-6)-F(0), 9)*0+np.minimum(
        np.abs(np.mod(x+F(6)*np.mod(np.floor(y/F(10)), 2)+6, 12)-6), np.abs(np.mod(y+5, 10)-5))-F(.35), F(deck-.55)-z), [-37.5, front-1, deck-1], [37.5, 31.8, deck+1]))
    rail = outline([(-26, 0), (38, 0), (38, 9), (29, 9), (29, 6.5), (24, 6.5), (24, 9), (-14, 9), (-16.5, 7), (-19, 7.2), (-21, 4), (-24, 3.4)],
                   holes=[lancet(4.4, 2.4, 1.6)*[1, .84]+[x, 0] for x in np.arange(-11, 37, 6.4)])
    c.add(slab(rail, 3.0, .35).at(0, front-1.0, deck-.2))
    for x in (-13.9, 5.3, 24.5):
        c.add(block(3.6, 4.2, 10.4, .4).at(x-.1, front-1.0, deck-.2), lathe([(2.2, 0), (2.4, .7), (1, 1.7), (1.5, 3.0), (0, 4.4)]).at(x-.1, front-1, deck+10))

    # Saint Barbara under a canopy on the middle pier.
    c.add(lathe([(.8, 0), (2.0, 3), (3.0, 5), (4.6, 7.4), (4.6, 8.8), (0, 8.8)]).at(0, front-2.2, 27), saint().scale(1.08).at(0, front-3.2, 35.6))
    canopy = blend(.1, *[slab(outline([(-3.9, 0), (3.9, 0), (3.9, 2), (0, 9), (-3.9, 2)], holes=[lancet(5.2, 0, -2)*[1, .8]]), 1.6, .2).at(0, -3.4, 0).rot(z=a) for a in (-60, 0, 60)],
                   lathe([(4.2, 2), (3.4, 5), (1.2, 11), (0, 14)]))
    c.add(canopy.at(0, front-2.4, 59.5))
    for s in (-1, 1):
        c.add(rod((s*4.4, front-2, 30), (s*4.4, front-2, 62), .95))

    # Ladder up the inside of the wing.
    lx, ly = -38.0, -17.0
    for s in (-1, 1):
        c.add(block(2.3, 2.3, deck+5-ground, .35).at(lx+3.4, ly+s*6.2, ground-.3))
        for z in np.arange(ground+8, deck, 17):
            c.add(rod((lx-.5, ly+s*6.2, z-1.5), (lx+3.4, ly+s*6.2, z+1.8), 1.0))
    for z in np.arange(ground+5, deck+3, 6.6):
        c.add(rod((lx+3.4, ly-6.2, z), (lx+3.4, ly+6.2, z), 1.0))

    # The great bell where it fell, cracked and half buried.
    bx, by = 17.5, -31.0
    R, H = 18.5, 33.0
    great = blend(.2, bell(R, H, True, True, .55), round_text("+ BARBARA · VOCOR · VIVOS · VOCO · MORTVOS · PLANGO ", 4.0, R*.765, .9, .02).at(z=H*.235),
                  round_text("ANNO · DOMINI · MCCCXCVI · IN · FLANDRIA · ", 2.7, R*.565, .6, .06).at(z=H*.64))
    crest = slab(fork(8.6, 4.6), 3.0, .3).at(0, -R*.60, H*.385)
    crack = wire(curve([(-9.5, -17, -1), (-7.6, -15, 5), (-9.0, -12, 9.5), (-6.8, -12, 14), (-7.9, -11, 19)], 24), [1.7-.055*i for i in range(25)][:len(curve([(0, 0, 0)]*5, 24))])
    great = (blend(.1, great, crest) - crack)
    pose = lambda s: s.rot(x=9, y=-13, z=14).at(bx, by, ground-1.0)
    mound = Shape(lambda x, y, z: (z-F(ground)-F(6.5)*np.exp(-(((x-F(bx-9))/F(15))**2+((y-F(by+2))/F(15))**2))-F(.9)*noise(x, y, 0*z, 5, 3, 12))*F(.75),
                  [-10, -52, 0], [44, -9, 17]) & Shape(lambda x, y, z: np.sqrt(((x-F(bx))/F(24))**2+((y-F(by))/F(21))**2)*F(20)-F(20), [-10, -52, 0], [44, -9, 17])
    c.add(mound, pose(great))
    # Oak headstock still bolted to its crown.
    stock = plank(27, 7.5, 7.0, 17).at(0, 0, H+1.6)
    c.add(pose(stock), *[pose(block(2.4, 8.6, 8.0, .3).at(x, 0, H+1.1)) for x in (-6.5, 6.5)])
    c.add(*[pose(ball(.8).at(x, -4.4, H+3+3*i)) for x in (-6.5, 6.5) for i in range(2)])
    c.add(pose(slab(outline([(4.6*np.cos(a), 4.6*np.sin(a)) for a in np.linspace(0, 6.2, 30)]), 2.2, .3).rot(z=90).at(14.5, 0, H+5.0)))
    # Fallen beams lean from the floor to the arcade.
    c.add(plank(55, 5.5, 5.0, 18).rot(y=-50).rot(z=108).at(41, -25, 19), plank(30, 5, 4.6, 19).rot(z=-28).at(-22, -45, ground-.8))
    for s in range(34):
        x, y = rng.uniform(-50, 50), rng.uniform(-50, -12)
        near_bell = np.hypot((x-bx)/1.25, y-by) < 23
        if not near_bell and rng.uniform() < .55 and abs(y) < 47:
            continue
        a = rng.uniform(2.4, 6.2)
        z = ground-.9+(max(0, 3.5-abs(np.hypot(x-bx+8, y-by)-14)*.3) if near_bell else 0)
        if np.hypot(x+31, y+17) > 9:
            c.add(stone(a*1.5, a, a*.95, 900+s).rot(rng.uniform(-16, 16), rng.uniform(-16, 16), rng.uniform(0, 180)).at(x, y, z))
    for i in range(16):
        x, y = rng.uniform(-34, 34), rng.uniform(28, 31)
        c.add(stone(rng.uniform(2, 4.4), rng.uniform(2, 3.2), rng.uniform(1.6, 3), 950+i).rot(0, rng.uniform(-14, 14), rng.uniform(0, 90)).at(x, y, deck-.7))
    # Offerings.
    for i, (x, y, h, r) in enumerate([(-6, -47.5, 9, 1.7), (-2.6, -49, 6, 1.6), (-9.2, -49.4, 5, 1.5), (-5.8, -50.6, 3.6, 1.5), (37, -48, 8, 1.7), (40.4, -46.2, 5, 1.6), (35.2, -50.6, 4, 1.5)]):
        c.add(candle(h, r, i).at(x, y, ground-.4))
    c.add(skull(2.3).rot(z=-24).at(-12.6, -46.2, ground-.2), skull(2.2).rot(z=20).at(44, -49, ground-.2), skull(2.2).rot(z=35, x=12).at(40.8, -51, ground-.3))
    c.add(slab(fork(16, 7.8), 2.8, .4).at(-43.5, 38, 112.5), block(7, 7, 3.5, .5).rough(.3, 3, 2).at(-43.5, 38, 110.5))
    return c, 330_000


# --- 80 Belfry trench wall -------------------------------------------------

def build_80():
    c = Clay((-1.5, -1.8, 0), (121.5, 48, 84), .24)
    step, foam, h_step, h_foam = 32.0, 46.0, 16.0, 50.0
    # Stone core with the same sloping lip as the other foam-core walls at both ends.
    def core(x, y, z):
        lip = np.minimum(F(h_foam+5.2)-np.maximum(0, y-F(step+4.5))*F(.6), F(h_foam)+(F(foam)-y)*F(1.0))
        d = np.maximum(np.maximum(F(step)-y, y-F(foam+1)), z-np.maximum(lip, F(h_foam)))
        away = smoothstep(0, 1.2, np.minimum(x, 120-x))
        return d-ashlar(x, z-F(h_step), 6.8, 13.0, 31)*away*(y < foam-3)
    c.add(Shape(core, [-1.5, step-.7, -1], [121.5, foam+1, 56]))
    # Firestep: joist front, plank deck, iron straps.
    c.add(block(124, step+1.9, h_step-.9+3, .05).at(60, (step+1.9)/2+1.1, -3))
    rng = np.random.default_rng(801)
    ends = Shape(lambda x, y, z: np.abs(x-60)-F(63), [-3, -5, 0], [123, 60, 80])
    x = -5.0
    i = 0
    while x < 125:
        w = rng.uniform(7.2, 9.4)
        c.add(plank(step-.6, w-.5, 1.5, 810+i).rot(z=90).at(x+w/2, (step-.6)/2+.3, h_step-1.5) & ends)
        x += w
        i += 1
    c.cut(block(3, 60, 1.2, .1).at(-1.45, 20, h_step), block(3, 60, 1.2, .1).at(121.45, 20, h_step))
    for z in (1.0, 6.0, 11.0):
        for j, (a, b) in enumerate(((-2, 40), (40, 82), (82, 122))):
            c.add(plank(b-a-.6, 4.5, 1.6, 830+int(z)+j).rot(x=90).at((a+b)/2, 1.7, z+2.25))
    for px in (12, 38, 60, 82, 108):
        c.add(block(4.2, 3, h_step-1.2, .5).rough(.18, 1.4, px).at(px, .85, 0))
        c.add([ball(.62).at(px, -.7, z) for z in (3.2, 8.2, 12.4)])

    # Pilasters: clustered shafts with capitals and pinnacles.
    for px in (6.5, 36.0, 84.0, 113.5):
        c.add(block(7.4, 5, 6.5, .5).at(px, step+.2, h_step-.5), block(6.2, 4.4, 34, .3).at(px, step+.7, h_step))
        for q in (-1.9, 0, 1.9):
            c.add(rod((px+q, step-1.3, h_step+5.6), (px+q, step-1.3, 47.6), 1.05))
        c.add(ring(3.1, .6).at(px, step+.9, 34), Shape(lambda x, y, z, px=px: np.maximum(np.maximum(np.abs(x-F(px)), np.abs(y-F(step+1)))-F(2.7)-np.clip((z-F(47))*F(.72), 0, 1.9), np.abs(z-F(49.6))-F(2.6)), [px-5, step-4, 47], [px+5, step+6, 52.2]))
        c.add(pinnacle(4.0, 15 if px in (36.0, 84.0) else 12).at(px, step+2.6, 52))

    # Middle shrine: deep niche, bell, gable, tracery and glory of forks.
    cx = 60.0
    niche = lancet(25, 15.5, -1)
    gable = outline([(-19.6, 0), (19.6, 0), (19.6, 33), (0, 54), (-19.6, 33)], holes=[niche+[0, 4.5]])
    c.add(slab(gable, 9, .4).carve(lambda x, y, z: ashlar(x, z, 6.8, 13, 33)*F(.55)*(np.abs(x) > 14.4)).at(cx, step+3.0, h_step-1))
    c.cut(slab(outline(niche), 15, .1).at(cx, step+1.4, h_step+3.5))
    for grow, t in ((1.9, 11.6), (.95, 12.8)):
        c.add(slab(outline(lancet(25+2*grow, 15.5, -1), holes=[niche]), t, .4).at(cx, step+3.0, h_step+3.5))
    for s in (-1, 1):
        coping = outline([(-s*.6, 53.4), (s*20.8, 30.6), (s*20.8, 35.6), (0, 57.6), (-s*.6, 57)])
        c.add(slab(coping, 11.4, .4).at(cx, step+3.4, h_step-1))
        for t in (.14, .34, .54, .74):
            p = V([cx+s*20*t, step+.4, h_step+56.2-21.6*t])
            c.add(blend(.3, rod(p, p+[s*.9, 0, 1.6], 1.0, .8), ball(1.05).at(*(p+[s*1.9, 0, 1.7])), ball(.8).at(*(p+[s*1.2, -1.3, .9])), ball(.8).at(*(p+[s*1.2, 1.3, .9]))))
    c.add(slab(fork(9.4, 4.8), 3.2, .3).at(cx, step-1.2, h_step+37.6), slab(fork(9.5, 5.0), 2.6, .3).at(cx, step+3.4, h_step+55.5))
    c.add(block(31, 9, 3.0, .5).at(cx, step+.8, h_step-.2), block(28, 9.6, 1.4, .4).at(cx, step+.8, h_step+2.6))
    c.add([ball(.7).at(cx+q, step-3.6, h_step+1.4) for q in np.arange(-13.5, 14, 3)])
    sill = h_step+3.8
    c.add(bell(8.6, 18.5, True, True, .42).at(cx, step+2.4, sill), round_text("VOCO · VIVOS · VOCO · VIVOS · ", 2.9, 6.6, .6, .05).at(cx, step+2.4, sill+4.0))
    c.add(slab(fork(5.6, 3.0), 2.2, .2).at(cx, step-2.6, sill+7.6))
    c.add(rod((cx-11, step+4.6, sill+22), (cx, step+4.6, sill+21.4), 1.5), rod((cx, step+4.6, sill+21.4), (cx+11, step+4.6, sill+22), 1.5))
    for i, (x, y, h, r) in enumerate([(-10.4, 1.0, 6.5, 1.3), (-11, -2, 3.6, 1.2), (-8.4, -2.2, 2.2, 1.15), (10.6, .8, 5, 1.3), (10, -2.4, 3.0, 1.2)]):
        c.add(candle(h, r, i).at(cx+x, step+y, sill-.1))
    c.add(skull(1.75).rot(z=-14).at(cx+7.2, step-2.0, sill-.1))

    # Bronze gongs in the side bays.
    for s, gx in ((1, 21.2), (-1, 98.8)):
        gz = 34.0
        n = 24
        sun = outline([((8.9 if j % 2 else 6.1)*np.cos(a), (8.9 if j % 2 else 6.1)*np.sin(a)) for j, a in enumerate(np.arange(2*n)*np.pi/n)])
        disc = lathe([(10.9, -2), (10.9, 1.4), (10.2, 2.4), (9.4, 2.3), (9.1, 1.6), (4.2, 1.9), (3.9, 3.2), (2.6, 4.3), (0, 4.7)], 1, 1).rot(x=90)
        c.add(disc.at(gx, step, gz), slab(sun, 4.6, .3).at(gx, step, gz), ring(4.3, .5).rot(x=90).at(gx, step-2.3, gz))
        c.add([ball(.62).at(gx+10.2*np.cos(a), step-2.2, gz+10.2*np.sin(a)) for a in np.arange(16)*np.pi/8+.2])
        c.add(slab(fork(4.6, 2.5), 2.0, .2).at(gx, step-4.4, gz-2.4))
        # Brackets and a slung striker.
        for q in (-1, 1):
            c.add(rod((gx+q*8.6, step, gz+9.6), (gx+q*10.6, step-1.2, gz+12.8), 1.1), ring(1.3, .55).rot(x=90).at(gx+q*8, step-1.5, gz+8.2))
        p = V([gx+s*11.6, step-1.4, h_step])
        c.add(rod(p+[0, 0, .4], p+[0, 0, 13.5], .8), lathe([(1.6, 0), (2.3, 1.2), (2.3, 3), (1.1, 5.4), (0, 5.4)]).at(*p))
        c.add(scroll(3.4, 9.0, 3).scale(1.15).at(gx-s*8.8, step-.45, 29))

    # Parapet: sandbags bedded behind the lip.
    for lo, hi in ((8, 38), (82, 112)):
        for row, (y, z, off) in enumerate(((step+4.4, h_foam+2.6, 0), (step+5.6, h_foam+6.3, 4.4))):
            xs = np.arange(lo+4.6+off, hi-3.5+(off > 0)*-3.5, 9.0)
            for j, x in enumerate(xs):
                c.add(sandbag(9.4, 6.0, 4.4, 850+row*20+j+int(lo)).rot(z=rng.uniform(-5, 5), x=rng.uniform(-4, 4)).at(x, y, z), k=.15)

    def fit(body):
        body = finalize_fc_straight([body], FC_LEN, 0.0, y_min=-1.25, z_max=90.0)
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 230_000, fit


KNELL = [
    ("75_knell_bell_master_warden.stl", build_75),
    ("76_knell_clapper_penitent.stl", build_76),
    ("77_knell_belfry_anchorite.stl", build_77),
    ("78_knell_resonance_mortar_team.stl", build_78),
    ("79_knell_great_belfry_shrine.stl", build_79),
    ("80_knell_modular_belfry_wall.stl", build_80),
]


def pack():
    """Write the faction's own ZIP and refresh both full-kit ZIPs."""
    def write(path, files):
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for f in files:
                zf.write(f, arcname=os.path.basename(f))
        print(f"Packed {len(files)} STLs into {path} ({os.path.getsize(path)/1e6:.2f} MB)")

    every = sorted(os.path.join(OUT_DIR, f) for f in os.listdir(OUT_DIR) if f.endswith(".stl"))
    deep = [f for f in every if "_deep_" in f]
    number = lambda f: int(os.path.basename(f).split("_")[0])
    write(os.path.join(OUT_DIR, "deep_cut.zip"), sorted((f for f in deep if number(f) < 112), key=number))
    write(os.path.join(OUT_DIR, "deep_cut_links.zip"), sorted((f for f in deep if number(f) > 111), key=number))
    every = [f for f in every if f not in deep]  # one ZIP of everything would pass GitHub's 100 MB limit
    write(os.path.join(OUT_DIR, "iron_knell.zip"), [f for f in every if "_knell_" in f])
    write(os.path.join(BASE_DIR, "trench_crusade_fdm_terrain_kit.zip"), every)
    bare = os.path.join(OUT_DIR, "floorless")
    if os.path.isdir(bare):
        swap = {f.replace("_floorless.stl", ".stl"): os.path.join(bare, f) for f in os.listdir(bare) if f.endswith("_floorless.stl")}
        write(os.path.join(bare, "terrain_kit.zip"), [swap.get(os.path.basename(f), f) for f in every])


def run(models):
    """Build everything, or only the piece numbers given; --pack just refreshes the ZIPs."""
    wanted = [a for a in sys.argv[1:] if a.isdigit()]
    for fname, build in models:
        if (wanted and fname.split("_")[0] not in wanted) or (not wanted and "--pack" in sys.argv):
            continue
        start = time.time()
        clay, triangles, *fit = build()
        solid = clay.finish().solid(triangles)
        if clay.islands():
            print(f"[!!] {fname}: starts in mid-air at {clay.islands()}")
        info = export_stl(fit[0](solid) if fit else solid, fname)
        x, y, z = info["dims_mm"]
        print(f"[OK] {fname:40s} {info['triangles']:7,d} tris | WT={info['watertight']} | {x} x {y} x {z} mm | within {clay.tolerance:.3f} mm | {time.time()-start:.0f}s", flush=True)
    if not wanted:
        pack()


if __name__ == "__main__":
    run(KNELL)
