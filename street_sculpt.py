#!/usr/bin/env python3
"""Shared builder for the sculpted street buildings, and the Apothecary, Tavern and
Bell-Tower Gatehouse (112-120).

Every building is three storeys that lift apart on 6 x 2 mm magnets. Footprints, storey
heights and magnet positions are those of the first versions, so old and new floors stack.
Positions along a wall are world coordinates: x on the S and N walls, y on the E and W.
"""
import math
import sys

import numpy as np

from deep_cut import SANS, Wall, bag, barrel, bottle, bucket, crate, fitted, helmet, ladder, lantern, pick, poster, rat, shelf, shovel, sign, tin
from iron_knell import Stage, bell, candle, plank, saint, scroll, skull, stone
from iron_knell_warband import rifle
from sculpt import F, Clay, Shape, ball, blend, block, lancet, lathe, lettering, noise, outline, ring, rod, slab, smoothstep, wire
from townhouse import FLOOR_T, H_FLOOR1, H_FLOOR2, magnet_pocket_bottom, magnet_pocket_top
from townhouse_sculpt import (SLOPE, arch, balustrade, band, bags_on, bed, blast, bookcase, brick, cap, clock, deck, dice, dresser,
                              frame, hearth, heap, lattice, make, masonry, oak, panel, pier, plastered, profile, scars, shutter, slabs,
                              slates, strap, timbered)

TOP1, TOP2 = H_FLOOR1+3, H_FLOOR2+3
COS = F(math.cos(math.radians(52)))
ZF = FLOOR_T-.3
GATE = (39, 21)             # every front door, so the one barricade (132) fits them all


class House:
    """One storey on a clay grid, with helpers that place things on each wall."""
    TURN = dict(S=(0, 1), E=(90, 1), N=(180, -1), W=(-90, -1))

    def __init__(s, wx, wy, high, step, over=(8, 10, 8, 8), inset=2.4):
        s.wx, s.wy, s.high, s.inset = wx, wy, high, inset
        s.c = Clay((-wx-2.4-over[0], -wy-2.4-over[1], 0), (wx+2.4+over[2], wy+2.4+over[3], high+.6), step)
        s.c.brisk = True
        s.c.last = []

    def wall(s, side, inside=False, off=0.0):
        turn, sign_ = s.TURN[side]
        r = -s.inset if inside else off
        x, y = dict(S=(0, -s.wy-r), E=(s.wx+r, 0), N=(0, s.wy+r), W=(-s.wx-r, 0))[side]
        return Wall(s.c, x, y, turn+180 if inside else turn, 0), -sign_ if inside else sign_

    def o(s, side, pos, *shapes):
        w, q = s.wall(side)
        w.put([a.at(q*pos, 0, 0) for a in flat(shapes)])

    def i(s, side, pos, *shapes):
        w, q = s.wall(side, True)
        w.put([a.at(q*pos, 0, 0) for a in flat(shapes)])

    def cut(s, side, pos, *shapes):
        w, q = s.wall(side)
        w.cut([a.at(q*pos, 0, 0) for a in flat(shapes)])

    def late(s, side, pos, *shapes):
        """Cut after corbelling, for round arches."""
        w, q = s.wall(side)
        w.recess([a.at(q*pos, 0, 0) for a in flat(shapes)])

    def length(s, side):
        return 2*(s.wx if side in "SN" else s.wy)

    def strip(s, side, a, b, deep):
        """Floor rectangle (x0, x1, y0, y1) along the inside of a wall."""
        a, b = min(a, b), max(a, b)
        x, y = s.wx-1.9, s.wy-1.9
        return dict(S=(a, b, -y, -y+deep), N=(a, b, y-deep, y), E=(x-deep, x, a, b), W=(-x, -x+deep, a, b))[side]

    def shell(s, seed, tops=None, cover=.02):
        """Stone walls, plastered inside."""
        for i, side in enumerate("SENW"):
            top = (tops or {}).get(side, lambda u: np.full_like(u, TOP1))
            q = s.TURN[side][1]
            s.o(side, 0, panel(s.length(side), 4.8, lambda u, top=top, q=q: top(u*F(q)), masonry(seed+i), plastered(seed+10+i, masonry(seed+20+i), cover)))

    def course(s, skip=None, z=69.0):
        """String course with dentils under the storey above."""
        for side in "SENW":
            l = s.length(side)
            s.o(side, 0, Shape(lambda x, y, r, l=l: np.maximum(np.abs(x)-F(l/2), np.maximum(np.maximum(-y-F(2.4)-np.clip(r-F(z+.5), 0, 1.7), y), F(z)-r))-F(.12)*noise(x, y, r, 2.5, 2, 6), [-l/2, -4.4, z], [l/2, 0, H_FLOOR1+1]))
            gaps = (skip or {}).get(side, ())
            s.o(side, 0, [block(2.3, 1.7, 3.0, .25).at(s.TURN[side][1]*u, -3.1, z-1.4) for u in np.arange(-l/2+9, l/2-7, 5.4) if not any(abs(u-a) < b for a, b in gaps)])

    def timbers(s, seed, studs, braces, tops=None):
        """Oak frame walls. Studs and braces are in world coordinates along each wall."""
        for i, side in enumerate("SENW"):
            q, l = s.TURN[side][1], s.length(side)
            seg = [(q*u, 0, q*u, TOP2, 5.2) for u in studs[side]]+[(-l/2, z, l/2, z, 4.6) for z in (4.5, 41, 69.5)]+[(q*a, b, q*c, d, 4.4) for a, b, c, d in braces.get(side, ())]
            top = (tops or {}).get(side, lambda u: np.full_like(u, TOP2))
            s.o(side, 0, panel(l, 3.2, lambda u, top=top, q=q: top(u*F(q)), frame(seg, seed+2*i), frame(seg, seed+50+2*i)))
            s.o(side, 0, [ball(.75).at(q*u+p, y, z+p) for u in studs[side] for z in (4.5, 41) if z+3 < float(top(np.float32([u]))[0]) for p in (-1.1, 1.1) for y in (-2.5, 2.5)])

    def window(s, side, pos, w, spring, z, seed=1, gone=.1, stone_=True, shut=False, grille=True):
        q = s.TURN[side][1]
        s.cut(side, pos, arch(w, spring, z))
        deep = 6.4 if stone_ else 5.8
        trim = band(w, spring, 0, 2.5, deep, sill=1).at(0, -.4 if stone_ else 0, z)
        if not stone_:
            trim = trim.carve(lambda x, y, r: -F(.2)*np.maximum(noise(x, y, r*F(.15), .6, 2, seed), 0), .3)
        s.o(side, pos, trim, block(w+7, deep+.8, 2.8, .4).rough(.18, 2, seed).at(0, -.5 if stone_ else 0, z-2.8))
        if grille:
            s.o(side, pos, lattice(w, spring, 900+seed, gone=gone).at(0, .5 if stone_ else 0, z))
        if shut:
            for p in (-1, 1):
                s.o(side, pos, shutter(7.2, spring+7, seed+p).at(p*(w/2+6.4), -3.0, z-.8))

    def door(s, side, pos, w, spring, crest=True, step=True):
        s.cut(side, pos, arch(w, spring, 2.2))
        s.o(side, pos, band(w, spring, -.2, 2.4, 6.6).at(0, -.6, 0), band(w, spring, 1.6, 4.4, 4.2).at(0, -2, 0),
            [block(5.8, 8.0, 5.4, .5).rough(.25, 2, 7).at(p*(w/2+2.7), -.6, 0) for p in (-1, 1)], [block(5.4, 7.4, 2.3, .5).at(p*(w/2+2.6), -.5, spring-.6) for p in (-1, 1)])
        if step:
            s.o(side, pos, block(w+10, 6.0, 1.9, .5).rough(.3, 3, 8).at(0, -3, 0))
        if crest:
            top = max(p[1] for p in lancet(w, spring, 0))
            s.o(side, pos, slab(outline([(-3, 0), (3, 0), (4.2, 8.6), (-4.2, 8.6)]), 7.2, .4).rough(.15, 2, 5).at(0, -1.2, top-.4), skull(2.0).at(0, -4.5, top+1.6))

    def piers(s, spots, high, size=10.2, seed=940, wood=False):
        for i, (x, y) in enumerate(spots):
            h = high[(x, y)] if isinstance(high, dict) else high
            s.c.add(oak(size, h, seed+i).at(x, y, 0) if wood else pier(size, h, seed+i).at(x, y, 0))
            if wood:
                s.c.add([strap(size, z, i).at(x, y, 0) for z in (8, 58) if z+4 < h])

    def stair(s, side, foot, head, deep=23.0, seed=950, gap=True):
        """Stair along a wall whose top tread is one step below the deck above."""
        w, q = s.wall(side, True)
        u0, up = q*foot, 1 if q*head > q*foot else -1
        n, l = 12, abs(head-foot)
        run, rise = l/(n-1), H_FLOOR1/n

        def flight(x, y, z):
            t = (x-F(u0))*F(up)
            k = np.clip(np.floor(t/F(run))+1, 0, n-1)
            face = F(-deep+.7)+F(.35)*(np.abs(np.mod(x+F(400), F(5.6))-F(.2)) < .3)+F(.14)*np.maximum(noise(x, y, z*F(.08), .6, 2, seed), 0)
            return np.maximum(np.maximum(z-F(FLOOR_T-.9)-k*F(rise), np.maximum(-t, t-F(l))), np.maximum(face-y, y-F(1.3)))
        a, b = sorted((u0, u0+up*l))
        w.put(Shape(flight, [a, -deep, 1], [b, 1.3, H_FLOOR1]))
        if gap:
            mid = u0+up*l*.8
            w.cut(slab(outline(lancet(19, 20, 0)), 2*deep-3.6, .1).at(mid, -deep, FLOOR_T+.1))
            w.put(band(19, 20, 0, 2.2, 1.8).at(mid, -deep+.5, ZF), barrel(4.4, 12).at(mid-3, -deep+13, FLOOR_T-.2), barrel(3.6, 9.4).at(mid+5, -deep+14, FLOOR_T-.2))
        spots = [(u0+up*run*(i-.5), FLOOR_T+rise*i) for i in range(1, n)]
        for i, (x, z) in enumerate(spots):
            w.put(plank(deep+.6, run+.9, 1.7, seed+10+i).rot(z=90).at(x-up*.3, -deep/2, z-1.7))
        y = -deep+1.4
        w.put([rod((x, y, z-1), (x, y, z+9.6), .85) for x, z in spots[1:]], rod((spots[0][0], y, spots[0][1]+9.8), (spots[-1][0], y, spots[-1][1]+9.8), 1.25),
              oak(3.8, 21.5, seed).at(u0+up*1.6, y, 2), ball(2.1).at(u0+up*1.6, y, 24.4))

    def well(s, side, foot, head, deep=23.0):
        """The stair opening in the deck above, short of the foot by 10 mm for headroom."""
        near = foot+(10 if head > foot else -10)
        return s.strip(side, head, near, deep)

    def rails(s, side, foot, head, deep=23.0, seed=955):
        """Balustrade round the opening, left open where the stair arrives."""
        near = foot+(10 if head > foot else -10)
        w, q = s.wall(side, True)
        out = 1 if q*near > q*head else -1
        w.put(balustrade(abs(near-head)+2, seed).at(q*(near+head)/2+out, -deep-1.9+s.inset-1.9, ZF), balustrade(deep, seed+3).rot(z=90).at(q*near+out*1.9, -deep/2+s.inset-1.9, ZF))

    def climb(s, side, pos, seed=92):
        """Ladder to the hatch above."""
        s.i(side, pos, [r.rot(x=-1.6).at(0, -4.2, FLOOR_T-.4) for r in ladder(H_FLOOR2-1, 13.5, seed=seed)], [block(3, 5, 3, .4).at(p*6.7, -2.4, 62) for p in (-1, 1)])

    def done(s, triangles, below=(), above=(), high=None):
        def fit(body):
            if high:
                body = cap(high)(body)
            for x, y in below:
                body = body-magnet_pocket_bottom(x, y)
            for x, y in above:
                body = body-magnet_pocket_top(x, y, high)
            return max(body.decompose(), key=lambda m: m.volume())
        return s.c, triangles, fit


def flat(shapes):
    for a in shapes:
        if isinstance(a, Shape):
            yield a
        else:
            yield from flat(a)


# --- parts ------------------------------------------------------------------

def floorplan(x, y, holes=(), breaks=()):
    """Deck outline: rectangular holes, and breaks given as functions, negative where floor is gone."""
    def plan(p, q, rag):
        d = np.maximum(np.abs(p)-F(x), np.abs(q)-F(y))
        for a, b, e, g in holes:
            d = np.maximum(d, -np.maximum(np.maximum(F(a)-p, p-F(b)), np.maximum(F(e)-q, q-F(g))))
        for br in breaks:
            d = np.maximum(d, -br(p, q, rag))
        return d
    return deck_box(plan, x, y)


def deck_box(plan, x, y):
    return lambda seed: deck(plan, (-x, -y, x, y), seed)


def stepped(w, stages, skin, back=1.0):
    """Buttress or chimney breast on a wall facing -y: stages of (width, depth, z0, z1) with sloped set-offs."""
    parts = []
    for i, (w_, d, z0, z1) in enumerate(stages):
        parts.append(block(w_, d*2, z1-z0, .3).carve(lambda x, y, z, w_=w_: np.where(np.abs(x) > w_/2-.7, skin(y+F(3), z), skin(x, z)), .5).at(0, 0, z0)
                     & Shape(lambda x, y, z: y-F(back), [-99, -99, -9], [99, back, 999]))
        if i:
            pw, pd = stages[i-1][0], stages[i-1][1]
            h = max(3.0, (pd-d)*1.6)
            parts.append(Shape(lambda x, y, z, w_=w_, d=d, h=h, pw=pw, pd=pd: np.maximum(np.maximum(np.abs(x)-F(w_/2)-(F(h)-z)*F((pw-w_)/2/h), -y-F(d)-(F(h)-z)*F((pd-d)/h)), np.maximum(y, np.maximum(-z, z-F(h))))*F(.7)
                               -F(.12)*noise(x, y, z, 1.6, 2, i), [-pw/2-.3, -pd-.3, 0], [pw/2+.3, 0, h]).at(0, 0, z0))
    return parts


def smoke_stack(w, d, z0, z1, top, seed, pots=((0, 9.0),)):
    """Brick stack centred on x = y = 0 with an oversailing head and pots."""
    b = brick(seed)
    skin = lambda half: lambda x, y, z: np.where(np.abs(x) > half-.6, b(y+F(3), z), b(x, z))
    parts = [block(w+2.5, d+1, z1-z0, .3).carve(skin((w+2.5)/2), .4).at(0, 0, z0), block(w, d, top-z1+1, .3).carve(skin(w/2), .4).at(0, 0, z1-1)]
    for z, g in ((0, 1.0), (2.4, 1.9), (5.0, 1.0)):
        parts.append(block(w+2*g, d+2*g, 2.8, .4).rough(.18, 1.6, int(z)).at(0, 0, top+z-3))
    for x, l in pots:
        parts.append(lathe([(2.9, 0), (2.9, 1.2), (2.3, 1.9), (2.0, l-1.6), (2.7, l-1), (2.7, l), (1.7, l), (1.5, l-3), (0, l-3)]).rough(.1, 1.2, int(l)).at(x, 0, top+4))
    return parts


def pitched(half, sides, edge, seed, x0, x1, z0=FLOOR_T, high=None, thick=2.9):
    """Slated roof with its ridge along x. sides: 0 both, 1 the +y slope, -1 the -y slope."""
    tiles = slates(seed)
    high = high or z0+half*SLOPE+7

    def fn(x, y, z):
        a = np.abs(y)
        up = (z-F(z0)-(F(half)-a)*F(SLOPE))*COS
        s = (F(half)-a)/COS+F(20)
        rib = F(.9)*(np.abs(np.mod(x+F(200), F(11))-F(5.5)) < 1.3)
        d = np.maximum((up-np.where(z < z0-.2, F(.7), tiles(x, s)))*F(.75), -up-F(thick)-rib)
        d = np.maximum(d, np.maximum(edge(x, s-F(20)), np.maximum(F(x0)-x, x-F(x1))))
        return np.maximum(d, -y*F(sides)) if sides else d
    return Shape(fn, [x0, 0 if sides > 0 else -half-3, z0-FLOOR_T], [x1, 0 if sides < 0 else half+3, high])


def torn(at, lean, side, seed):
    """Ragged roof edge by courses. side 1 keeps what is below x = at, -1 what is above."""
    def edge(x, s):
        row = np.floor(s/F(6.4))
        return (x-F(at)+F(side)*(F(lean)*s-F(5.5)*(dice(row, F(1), seed)-F(.4))-F(.8)*noise(x, s, F(0), 2, 2, seed)))*F(side)
    return edge


def ridge(xs, peak):
    return [blend(.1, rod((x, 0, peak-.6), (x+7, 0, peak-.6), 2.5), ring(2.6, .5).rot(y=90).at(x+.6, 0, peak-.6)).rough(.12, 1.5, int(x+99)) for x in xs]


def rafters(half, spots):
    """Bare rafters: (x, length, side)."""
    out = []
    for x, l, side in spots:
        d = np.array([1, -side, SLOPE])*[0, 1, 1]
        out.append(timber_beam(l, int(x*3+950)).along(d).at(x, side*(half-4.2), 1.2))
    return out


def timber_beam(l, seed):
    return block(3.4, 3.4, l, .3).carve(lambda x, y, z: -F(.25)*np.maximum(noise(x, y, z*F(.08), .6, 2, seed), 0)+F(1.5)*(z > l-4)*np.maximum(noise(x*F(2), y*F(2), z*F(.2), 1.2, 2, seed+1), 0)*F(-1), .3)


def joists(xs, y, seed, out=-1):
    """Snapped joist ends sticking out over a break in the floor, along y."""
    rng = np.random.default_rng(seed)
    parts = []
    for i, x in enumerate(xs):
        l = rng.uniform(5, 11)
        parts.append(Shape(lambda p, q, r, l=l, i=i: np.maximum(np.maximum(np.abs(p)-F(1.7), F(-l)-q*F(-out)+F(1.4)*noise(p*F(2), F(i), r, 1.2, 2, 3)), np.maximum(q*F(-out)-F(3), r-F(FLOOR_T-.25))),
                           [-1.7, min(out*(l+1.6), -out*3), -1], [1.7, max(out*(l+1.6), -out*3), 2.4]).at(x, y, 0))
    return parts


def point_cap(size=12.0, h=7.0, seed=0):
    return Shape(lambda p, q, r: np.maximum(np.maximum(np.abs(p), np.abs(q))+r*F(.8)-F(size/2), -r), [-size/2]*2+[0], [size/2]*2+[h]).rough(.15, 2, seed)


def patriarch(h=23.5, thick=3.2, orthodox=False):
    """Two-barred cross, or the three-barred one, with bars that slope out of the shaft."""
    q = h/23.5
    pts = [(1.5, 0), (1.5, 6.5), (6.6, 11.6), (6.6, 14), (1.5, 14), (1.5, 14.8), (4.4, 17.7), (4.4, 19.8), (1.5, 19.8), (1.5, 23.5)]
    if orthodox:
        pts = [(1.4, 0), (1.4, 9.2), (6.4, 14.2), (6.4, 16), (1.4, 16), (1.4, 17), (4, 19.6), (4, 21.2), (1.4, 21.2), (1.4, 24)]
    loops = [np.array([(-a, b) for a, b in pts]+pts[::-1])*q]
    if orthodox:
        loops.append(np.array([(-1.3, 3.4), (1.3, .4), (4.2, 3.2), (4.2, 4.9), (-4.2, 8.1), (-4.2, 6.3)])*q)
    return slab(outline(*loops), thick, .4)


def cobbles(lo, hi, seed, ruts=()):
    """Setts with wheel ruts worn along y, 2.4 mm in all."""
    def fn(x, y, z):
        r = np.floor(y/F(4.3))
        u = x/F(5.4)+np.mod(r, 2)*F(.5)
        k = np.floor(u)
        a, b = (np.minimum(u-k, 1-(u-k))*F(5.4)), np.minimum(y-r*F(4.3), (r+1)*F(4.3)-y)
        dome = smoothstep(.1, 1.5, a)*smoothstep(.1, 1.5, b)
        h = F(-.6)+F(.9)*dome+F(.35)*(dice(r, k, seed)-F(.5))-F(1.2)*(dice(k, r, seed+3) < .03)
        for c in ruts:
            h = h-F(.55)*np.exp(-((x-F(c)-F(.6)*noise(y, F(c), F(0), 14, 1, seed))/F(2.0))**2)
        return np.maximum((z-F(FLOOR_T)-h)*F(.7), np.maximum(np.maximum(F(lo[0])-x, x-F(hi[0])), np.maximum(F(lo[1])-y, y-F(hi[1]))))
    return Shape(fn, [*lo, -2], [*hi, FLOOR_T+.8])


# --- furniture: back on y = 0, facing -y, on z = 0 ----------------------------

def drawers(w, h, seed, nx=5, nz=5, d=7.0):
    """Apothecary's cabinet of labelled drawers with jars on top."""
    a, b = (w-2)/nx, (h-3)/nz

    def face(x, y, z):
        u, v = (x+F(w/2-1))/F(a), (z-F(1.8))/F(b)
        e = np.minimum(np.minimum(u-np.floor(u), 1-(u-np.floor(u)))*F(a), np.minimum(v-np.floor(v), 1-(v-np.floor(v)))*F(b))
        on = (np.abs(x) < w/2-1)*(z > 1.8)*(z < h-1.2)*(y < -d/2+1)
        return np.where(on > 0, F(-.7)*(1-smoothstep(.25, .6, e)), F(-.15)*np.maximum(noise(x, y, z*F(.1), .6, 2, seed), 0))
    parts = [block(w, d, h, .2).carve(face, .4).at(0, -d/2, 0), timbered(w+1.4, d+.9, 1.5, seed).at(z=h-.4)]
    parts += [ball(.55).at(-w/2+1+(i+.5)*a, -d-.1, 1.8+(j+.42)*b) for i in range(nx) for j in range(nz)]
    rng = np.random.default_rng(seed)
    for i in range(int(w/4)):
        x = -w/2+2.4+i*4
        parts.append((jar(rng.uniform(4, 6)) if i % 3 else skull(1.7) if i == 3 else bottle(5.4)).at(x, -d/2+rng.uniform(-1, 1), h+.9))
    return blend(0, *parts)


def jar(h=5.0):
    return lathe([(1.3, 0), (1.5, .6), (1.5, h*.62), (1.0, h*.75), (1.35, h*.8), (1.35, h*.9), (.5, h*.95), (.5, h+.3), (0, h+.3)])


def mortar(r=3.0):
    bowl = lathe([(r*.8, 0), (r*.8, r*.25), (r*.5, r*.5), (r*.75, r*.9), (r, r*1.6), (r*1.08, r*1.75), (r*.85, r*1.75), (r*.6, r*1.1), (0, r*1.0)])
    return blend(.05, bowl, rod((0, 0, r*1.1), (r*.95, 0, r*2.5), r*.2, r*.3))


def chalice(h=6.0):
    return lathe([(h*.3, 0), (h*.28, h*.08), (h*.09, h*.2), (h*.08, h*.3), (h*.16, h*.36), (h*.08, h*.42), (h*.12, h*.48), (h*.34, h*.72), (h*.38, h), (h*.3, h), (h*.25, h*.75), (0, h*.65)])


def mug(h=2.8):
    return blend(.1, tin(h*.42, h), ring(h*.25, .3).rot(x=90).at(h*.58, 0, h*.5))


def counter(l, h=13.0, d=7.0, seed=0, goods=()):
    """Panelled shop or bar counter, free-standing, centred on y = 0."""
    n = max(3, int(l/8))
    body = block(l, d, h, .25).carve(lambda x, y, z: F(-.7)*(np.abs(np.mod((x+F(l/2))/F(l/n), 1)-F(.5)) < .36)*(z > 2.6)*(z < h-3)-F(.18)*np.maximum(noise(x, y, z*F(.1), .6, 2, seed), 0), .5)
    parts = [body, timbered(l+2, d+2, 1.7, seed+1).at(0, d/2+1, h-.5), timbered(l+1, d+1, 1.5, seed+2).at(0, d/2+.5, 0)]
    return blend(0, *parts, *[g.at(x, y, h+1) for g, x, y in goods])


def table(r=7.0, h=10.0, seed=0, goods=()):
    """Round table on a flared pedestal, which needs no support."""
    top = lathe([(r*.6, 0), (r*.6, 1), (r*.28, 2.6), (r*.26, h-r*.8), (r-.4, h-1.5), (r, h-1.3), (r, h), (0, h)]).carve(
        lambda x, y, z: F(-.4)*(np.abs(np.mod(x+F(40), F(3.6))-F(.2)) < .25)*(z > h-1)-F(.15)*np.maximum(noise(x, y*F(.1), z, .6, 2, seed), 0), .3)
    return blend(0, top, *[g.at(x, y, h-.1) for g, x, y in goods])


def stool(h=5.6, seed=0):
    return lathe([(1.7, 0), (1.2, 1.4), (1.1, h-3), (2.5, h-1.2), (2.6, h), (0, h)]).rough(.1, 1, seed)


def stove(h=17.0):
    """Pot-bellied stove with its pipe turned into the wall behind."""
    body = lathe([(3.6, 0), (3.6, 1), (2.6, 1.8), (2.6, 2.6), (4.0, 4.6), (4.6, 8), (4.0, 11), (2.8, 13), (3.2, 13.6), (3.2, 14.4), (1.6, 15), (1.6, h), (0, h)])
    pipe = wire([(0, 0, 14), (0, 0, 34), (0, 6.4, 40.4)], 1.6)
    return blend(.1, body, pipe, ring(1.7, .45).at(z=24), ring(4.55, .35).at(z=8), block(3.4, 1, 3.4, .2).at(0, -4.4, 5.8), ball(.5).at(1, -5.1, 7.4)).at(0, -6.2, 0)


def bench(l, seed=0, h=5.6):
    return blend(0, timbered(l, 3.6, 1.5, seed).at(0, 1.8, h-1.5), *[block(1.8, 3.0, h-1, .3).at(s*l*q, 0, 0) for s in (-1, 1) for q in (.14, .4)])


def portcullis(w, h, seed):
    """Iron gate, bent and thrown down against a wall."""
    bars = [rod((x, 0, 0), (x+1.2*math.sin(x), -.6, h+1.5*math.sin(x*2.1)), 1.0) for x in np.linspace(-w/2+1, w/2-1, 6)]
    bars += [rod((-w/2, -.5, z), (w/2, -.5, z+1), .95) for z in np.arange(3, h-1, 4.6)]
    return blend(.1, *bars)


def dial(r):
    """Clock face for a wall facing -y, stopped at five to twelve."""
    parts = [ring(r, .9, 1).rot(x=90).at(0, -.6, 0), ring(r*.66, .4).rot(x=90).at(0, -.5, 0), lathe([(r, 0), (r, 1.0), (0, 1.0)]).rot(x=90)]
    for i in range(12):
        a = math.radians(30*i)
        parts.append(rod((r*.74*math.sin(a), -1.1, r*.74*math.cos(a)), (r*.9*math.sin(a), -1.1, r*.9*math.cos(a)), .55 if i % 3 == 0 else .36))
    parts += [rod((0, -1.4, 0), (0, -1.4, r*.55), .6, .4), rod((0, -1.5, 0), (-r*.4, -1.5, r*.7), .5, .34), ball(1.0).at(0, -1.4, 0)]
    return blend(0, *parts)


def corbel_gallery(x0, x1, z, proj, seed):
    """Stone ledge on a wall facing -y, carried on carved brackets."""
    parts = [block(x1-x0, proj*2, 2.6, .4).rough(.2, 2.4, seed).at((x0+x1)/2, 0, z-2.6)]
    shape = outline([(1, -proj-5.4), (-1.0, -proj-5.4), (-1.6, -proj-3.6), (-proj+.6, -2.6), (-proj+.6, 0), (1, 0)])
    for u in np.arange(x0+4, x1-2, (x1-x0-8)/round((x1-x0-8)/11)):
        parts.append(slab(shape, 3.4, .3).rot(z=90).at(u, 0, z-2.2))
    return parts


def cases(spots, z=FLOOR_T+.5):
    return [lathe([(.6, 0), (.6, 2.8), (.42, 3.2), (.42, 3.8), (0, 3.8)]).rot(y=90, z=a).at(x, y, z) for x, y, a in spots]


def bedroll(a, b, turn, seed):
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return [bag(20, 11, 4.4, seed).rot(z=turn).at(a, b, ZF), bag(8, 6, 3.6, seed+1).rot(z=turn+90).at(a+8*c, b+8*s, FLOOR_T+2.6)]


# === 112-114 Ruined Apothecary and Field Dressing Station ===================

AP = (55.5, 71.5)
AP_MAGS = [(-55.5, -71.5), (55.5, -71.5), (-55.5, 71.5), (55.5, 71.5)]
AP_STAIR = ("E", -17.0, 41.5)


def build_112(step=.28):
    h = House(*AP, H_FLOOR1, step)
    c = h.c
    c.add(slabs((-57.6, -73.6), (57.6, 73.6), 1121))
    h.shell(1122)
    h.course(skip=dict(E=[(-44, 13)]))
    h.door("S", -22, *GATE)
    # Shop window with its counter sill, and the guild's sign.
    h.window("S", 27, 25, 13, 15, seed=3, gone=.22)
    h.o("S", 27, block(36, 8.4, 3.2, .5).rough(.2, 2, 4).at(0, -1.4, 11.6), [stepped(4, [(4, 3.4, 5, 12)], masonry(9))])
    h.o("S", 27, block(37, 2.4, 6.6, .3).rough(.12, 2, 5).at(0, -2.9, 55), slab(fitted("APOTHECARY", 33, 3.8), 1.4, .05).at(0, -4.1, 56.4),
        [mortar(1.9).at(-14.8, -3.4, 61.4), mortar(1.9).at(14.8, -3.4, 61.4)])
    h.o("S", 7, poster(7, 10, 6).at(0, -2.9, 24), scroll(3, 7, 2).at(0, -3.0, 44))
    h.o("S", -46, slab(outline([(-1.4, 0), (1.4, 0), (1.4, 3.4), (4.8, 3.4), (4.8, 6.2), (1.4, 6.2), (1.4, 9.6), (-1.4, 9.6), (-1.4, 6.2), (-4.8, 6.2), (-4.8, 3.4), (-1.4, 3.4)]), 2.6, .3).at(0, -2.8, 40))
    scars_on(h, "S", 11, 8, (-4, 50, 6, 50))
    # East: hearth stack and one window over the stair foot. West: the shell came in here.
    h.o("E", -44, stepped(24, [(24, 8, 0, 30), (20, 6.4, 29, 56), (17, 5, 55, TOP1)], brick(1123)))
    h.window("E", -14, 11, 16, 28, seed=5)
    h.window("E", 56, 11, 16, 28, seed=6, gone=.3)
    h.window("W", -36, 12, 16, 22, seed=7, shut=True)
    h.cut("W", 22, blast(14.5, 1124, 4.5).at(0, 0, 17), blast(10, 1125, 3).at(-6, 0, 8))
    h.o("W", -4, stepped(10, [(10, 7.4, 0, 30), (8.4, 5.6, 29, 56)], masonry(1126)))
    scars_on(h, "W", 12, 8, (-60, 62, 8, 62))
    h.door("N", -16, 32, 21, crest=False)
    h.window("N", 27, 12, 16, 24, seed=8, gone=.35)
    scars_on(h, "N", 13, 5, (4, 48, 10, 60))
    h.piers(AP_MAGS, H_FLOOR1+1)
    # Room: hearth, stair, the dispensary and the dressing station.
    h.i("E", -44, hearth(25, H_FLOOR1+1, 8.6, 1127).at(0, .2, FLOOR_T-.4))
    h.stair(*AP_STAIR, seed=1128)
    h.i("W", -58, drawers(17, 26, 1129, 4, 6).at(0, .3, ZF))
    h.i("W", -36, [q.at(0, -.8, 46) for q in shelf(20, 1, "bbtbc")])
    h.i("W", -12, bookcase(20, 32, 1130).at(0, .3, ZF))
    c.add(counter(28, 13, 7, 1131, [(mortar(1.9), -9, 0), (jar(4.6), -3, 1), (jar(5.4), 0, -1.2), (bottle(5), 3, .6), (skull(1.7), 8, 0), (candle(3.4, .95, 3), 12, .8)]).rot(z=90).at(-24, -42, ZF))
    h.i("N", 27, bed(33, 16, 1132).rot(z=0).at(2, 0, ZF))
    h.i("N", 5.5, bucket(2.7, 5.6).at(0, -4, FLOOR_T-.1))
    h.i("N", -44, shovel(25).rot(x=-7, y=4).at(3, -4.3, FLOOR_T), pick(23).rot(x=-6, y=-4).at(-3, -3.6, FLOOR_T))
    h.i("S", 5, lantern().at(0, -3.9, 46), crate(11, 7, 7, 1133).at(0, -4.6, FLOOR_T-.2))
    h.i("S", 48, barrel(3.8, 10.5).at(-2, -5, FLOOR_T-.2))
    c.add(heap(-46, 22, 9, 13, 6, FLOOR_T, 1134), heap(-61, 22, 3.6, 13, 4, 0, 1135))
    c.add(plank(26, 4.2, 2.6, 1136).rot(z=20, y=-13).at(-38, 20, 6), rat().rot(z=40).at(-30, 5, FLOOR_T))
    bags_on(c, (16, -78.6), (40, -78.6), -.8, 1137, 2)
    return h.done(290_000, (), AP_MAGS, H_FLOOR1)


def scars_on(h, side, seed, n, box):
    """Bullet strikes; box is (from, to) along the wall in world coordinates, then heights."""
    w, q = h.wall(side)
    a, b = sorted((q*box[0], q*box[1]))
    scars(w, seed, n, (a, b, box[2], box[3], -2.6))


def build_113(step=.27):
    h = House(*AP, H_FLOOR2, step, over=(6, 8, 8, 6), inset=1.7)
    c = h.c
    c.add(floorplan(57.6, 73.6, [h.well(*AP_STAIR)])(1141))
    west = profile([(-72, TOP2), (-44, TOP2), (-41, 56), (-35, 46), (-30, 27), (-22, 17), (-8, 14), (10, 16), (22, 15), (31, 24), (36, 44), (40, 56), (43, TOP2), (72, TOP2)], 1142, 2.2)
    h.timbers(1143, dict(S=(-38, 0, 38), E=(-62, -36, -4, 26, 52), N=(-40, -8, 22, 42), W=(-62, -44, -18, 6, 28, 44, 62)),
              dict(S=[(-52, 38, -38, 7), (38, 7, 52, 38), (0, 44, -18, 68), (0, 44, 18, 68)], E=[(-4, 7, -20, 38), (26, 38, 52, 7), (-4, 68, 26, 44)], N=[(-40, 38, -8, 7), (22, 44, 42, 68)], W=[(-62, 7, -44, 38), (44, 38, 62, 7), (44, 68, 62, 44)]), dict(W=west))
    for x, s in ((-20, 1), (20, 2)):
        h.window("S", x, 16, 15, 20, seed=s, gone=.04 if s == 1 else .3, stone_=False, shut=True)
    h.window("E", 10, 13, 16, 18, 3, stone_=False)
    h.window("E", 39, 13, 16, 18, 4, gone=.3, stone_=False)
    h.window("N", 7, 14, 16, 18, 5, stone_=False)
    h.window("W", -53, 10, 16, 18, 6, stone_=False, gone=.3)
    h.o("S", 0, corbel_gallery(-49, 49, 13.6, 5.0, 1144))
    h.o("S", 0, slab(outline(lancet(9, 9, 0)), 2.6, .3).at(0, -1.8, 50), chalice(9).at(0, -3.4, 51))
    scars_on(h, "S", 14, 6, (-50, 50, 22, 66))
    h.piers(AP_MAGS, H_FLOOR2+1, wood=True)
    b = brick(1145)
    h.o("E", -44, stepped(17, [(17, 5, 0, TOP2)], b))
    h.i("E", -44, hearth(21, H_FLOOR2+1, 7.6, 1146, 10).at(0, .2, FLOOR_T-.4))
    h.rails(*AP_STAIR, seed=1147)
    h.climb("N", -24)
    # The ward: beds, a cabinet and a surgeon's table.
    h.i("S", -41, clock(34, 1148).at(0, .3, ZF))
    h.i("N", 25, drawers(16, 16, 1149, 4, 4).at(0, .3, ZF))
    h.i("W", -53, bed(30, 16, 1150).at(-2, 0, ZF))
    h.i("W", 56, bed(27, 15, 1151).at(-1, 0, ZF))
    h.i("S", 0, dresser(20, 13, 1152).at(0, .3, ZF), poster(8, 11, 7).at(0, -1.0, 32))
    h.i("S", 40, crate(11, 7, 7, 1153).at(0, -4, FLOOR_T-.2), crate(8, 6, 5.5, 1154).rot(z=12).at(0, -4, FLOOR_T+7.2))
    h.i("N", 42, lantern().at(0, -4.0, 47))
    bags_on(c, (-54.8, -25), (-54.8, 26), 14.2, 1155, 2)
    c.add(heap(-45, 26, 7, 8, 5, FLOOR_T, 1156), plank(27, 4.4, 2.8, 1157).rot(z=-25, y=-13).at(-37, 19, 6), helmet(2.9).rot(z=20, x=6).at(-43, -20, FLOOR_T-.2))
    c.add(cases([(-44, -4, 20), (-46, 1, 100), (-42, 4, 160), (-45, -9, 60)]))
    return h.done(290_000, AP_MAGS, AP_MAGS, H_FLOOR2)


def build_114(step=.28):
    h = House(*AP, 104, step, over=(5, 5, 7, 5))
    c = h.c
    half = AP[0]+2.8
    peak = FLOOR_T+half*SLOPE
    hatch = (-34.5, -13.5, 47.5, 68)
    c.add(floorplan(57.6, 73.6, [hatch], [lambda x, y, rag: np.maximum(np.abs(y+F(5))-F(31)+rag, x+F(24)+F(.8)*noise(y, x, F(0), 2, 2, 3))])(1161))
    # Everything under the ridge is built with the ridge along x, then turned: x here is world y, y is world -x.
    r = Stage(c, turn=90)
    r.add(joists(np.arange(-30, 24, 9), 24, 1162, out=1))
    r.add(pitched(half, 0, torn(-27, .13, 1, 1163), 1164, -73.5, -14), pitched(half, 0, torn(30, .11, -1, 1165), 1166, 20, 73.5))
    r.add(ridge(np.arange(-66, -42, 7.4), peak), ridge(np.arange(47, 66, 7.4), peak))
    r.add(rafters(half, [(-20, 60, -1), (-9, 44, -1), (3, 33, -1), (15, 49, -1), (25, 58, -1), (28, 24, 1)]))
    # Street gable in crow steps with stone copings.
    steps = [(52, 13), (43, 27), (32, 42), (21, 57), (10.5, 72), (0, 80)]

    def crow(u):
        a, z = np.abs(u), np.full_like(u, 13)
        for w, t in ((50, 13), (43, 27), (32, 42), (21, 57), (11, 77)):
            z = np.where(a < w, F(t), z)
        return z
    h.o("S", 0, panel(2*AP[0], 4.8, crow, masonry(1167), plastered(1168, masonry(1169), .02)))
    for a, b_, z in ((43, 55.5, 13), (32, 43, 27), (21, 32, 42), (11, 21, 57)):
        h.o("S", 0, [block(b_-a+1.6, 7.2, 2.6, .4).rough(.2, 2, int(z+p)).at(p*(a+b_)/2, 0, z-.4) for p in (-1, 1)])
    h.o("S", 0, block(24, 7.4, 2.8, .4).rough(.2, 2, 3).at(0, 0, 76.6), block(8, 6.6, 4, .4).at(0, 0, 79))
    h.o("S", 0, patriarch(20).at(0, 0, 82.4))
    h.window("S", 0, 15, 17, 14, 9, gone=.2)
    h.o("S", 0, saint().scale(.8).at(0, -2.6, 53.5), slab(outline([(-6, 5), (6, 5), (6, 3.4), (3, 0), (-3, 0), (-6, 3.4)]), 7, .3).at(0, -1.6, 48.8))
    for x in (-24, 24):
        h.cut("S", x, slab(outline(lancet(5.5, 9, 0)), 4, .1).at(0, -3, 16))
    # Rear gable.
    slope = lambda u: F(FLOOR_T+1.4)+(F(half)-np.abs(u))*F(SLOPE)
    h.o("N", 0, panel(2*AP[0], 4.8, slope, masonry(1170), plastered(1171, masonry(1172), .02)))
    h.window("N", 4, 13, 15, 14, 10, gone=.35)
    h.o("N", 4, dial(4.2).at(0, -2.6, 52))
    knee = profile([(-38, 15), (-26, 19), (-12, 12), (0, 16), (14, 12), (26, 17), (36, 15)], 1173, 2.0)
    w, _ = h.wall("E")
    w.put(panel(72, 4.8, knee, masonry(1174), masonry(1175)))
    h.piers(AP_MAGS, 13.8, seed=1176)
    c.add([point_cap(seed=i).at(x, y, 13.6) for i, (x, y) in enumerate(AP_MAGS) if y > 0], [ball(3.4).at(x, y, 17.4) for x, y in AP_MAGS if y < 0], [block(5, 5, 2, .4).at(x, y, 13.4) for x, y in AP_MAGS if y < 0])
    # Stack straight up from the hearths two floors below.
    c.add([q.rot(z=90).at(54.6, -44, 0) for q in smoke_stack(14, 12.5, 0, 56, 84, 1177, ((-3.4, 9), (3.6, 6.8)))])
    for p, q, l, a in ((hatch[1]+1.4, 57, 21, 90), (-24, hatch[2]-1.4, 24, 0)):
        c.add(plank(l, 2.6, 3.4, int(l+a)).rot(z=a).at(p, q, ZF))
    bags_on(c, (-20, -28), (-20, 19), ZF, 1178, 2)
    c.add(crate(13, 9, 8, 1179).rot(z=86).at(38, 6, FLOOR_T-.2), crate(9, 7, 6, 1180).rot(z=70).at(38, 6, FLOOR_T+8.2), barrel(4.2, 11).at(34, 50, FLOOR_T-.2), barrel(3.4, 9).at(26, 56, FLOOR_T-.2))
    c.add(bedroll(22, -48, 90, 1181), heap(36, 26, 7, 8, 4.4, FLOOR_T, 1182), cases([(-12, -8, 20), (-13, -2, 100), (-10, 3, 160)]))
    c.add([jar(5).at(x, y, ZF) for x, y in ((-8, -62), (-3.6, -64), (1, -62.5))], crate(12, 7, 6.5, 1183).at(-22, -62, FLOOR_T-.2))
    return h.done(290_000, AP_MAGS)


# === 115-117 The Black Chalice ================================================

TV = (83.5, 55.5)
TV_MAGS = [(-83.5, -55.5), (0.0, -55.5), (83.5, -55.5), (-83.5, 55.5), (0.0, 55.5), (83.5, 55.5)]
TV_MAGS_UP = [m for m in TV_MAGS if m != (83.5, -55.5)]
TV_STAIR = ("N", 5.0, -53.5)


def build_115(step=.29):
    h = House(*TV, H_FLOOR1, step)
    c = h.c
    c.add(slabs((-85.6, -57.6), (85.6, 57.6), 1201))
    h.shell(1202)
    h.course(skip=dict(E=[(14, 14)]))
    h.door("S", -40, *GATE)
    h.window("S", 45, 24, 13, 17, 11, gone=.2, shut=True)
    # The sign: a black chalice in a carved shield on the middle pier.
    shield = outline([(-9.5, 20), (9.5, 20), (9.5, 8), (5.5, 2.4), (0, -1), (-5.5, 2.4), (-9.5, 8)])
    h.o("S", 18, slab(shield, 5, .5).at(0, -2.4, 33), chalice(13).at(0, -4.8, 36.5), block(25, 2.4, 6, .3).rough(.12, 2, 6).at(0, -2.9, 55.4), slab(fitted("BLACK CHALICE", 22.5, 3.3), 1.4, .05).at(0, -4.1, 56.8),
        [ring(1.3, .45).rot(x=90).at(p*8, -4.4, 51.5) for p in (-1, 1)])
    h.o("S", -11.6, poster(7, 10, 8).at(0, -2.9, 22), lantern().at(0, -4.6, 48))
    scars_on(h, "S", 21, 10, (10, 78, 8, 62))
    h.o("E", 14, stepped(26, [(26, 8, 0, 30), (22, 6.4, 29, 56), (18.5, 5, 55, TOP1)], brick(1203)))
    h.window("E", -26, 12, 16, 22, 12, gone=.3)
    h.window("E", 42, 10, 16, 24, 13)
    for y, s in ((-24, 14), (24, 15)):
        h.window("W", y, 14, 14, 20, s, shut=True)
    h.o("W", 0, stepped(10, [(10, 7.4, 0, 34), (8.4, 5.6, 33, 58)], masonry(1204)))
    h.door("N", 38, 34, 21, crest=False)
    h.window("N", -15, 11, 15, 38, 16)
    scars_on(h, "N", 22, 6, (-76, 14, 8, 62))
    scars_on(h, "W", 23, 5, (-50, 50, 8, 62))
    h.piers(TV_MAGS, H_FLOOR1+1)
    h.i("E", 14, hearth(28, H_FLOOR1+1, 9.4, 1205, 15).at(0, .2, FLOOR_T-.4))
    h.stair(*TV_STAIR, seed=1206)
    # Taproom: bar with casks behind it, tables, and a corner given over to the garrison.
    c.add(counter(36, 13, 7, 1207, [(mug(), -14, 1), (mug(), -10.5, -1), (bottle(5.4), -5, 1.4), (bottle(4.8), -2, .6), (chalice(5.2), 3, 0), (mug(), 8, -1.2), (candle(3.6, .95, 2), 14, 1), (skull(1.6), 11, .4)]).at(46, -30, ZF))
    for i, x in enumerate((24, 36, 54, 66)):
        h.i("S", x, timbered(9.6, 10, 4, 1208+i).at(0, 0, ZF), barrel(4.5, 10.6).rot(x=90).at(0, .2, FLOOR_T+7.2), rod((0, -10.4, FLOOR_T+5), (0, -12, FLOOR_T+4.6), .7))
    h.i("S", 71, [q.at(-1, -.8, 42) for q in shelf(17, 2, "bbmb")])
    c.add(table(7, 10, 1212, [(mug(), 3, 2), (mug(), -3.4, -1), (candle(3, .95, 4), 0, 1), (bottle(4.8), 1, -3.4)]).at(-56, -30, ZF), [stool(seed=i).at(-56+10.4*math.cos(a), -30+10.4*math.sin(a), ZF) for i, a in enumerate((.6, 2.6, 4.4))])
    c.add(table(6.4, 10, 1213, [(mug(), 2, 2), (chalice(4.6), -2, 0)]).at(40, 8, ZF), stool(seed=8).at(32, 13, ZF), stool(seed=9).rot(x=90).at(48, 2, FLOOR_T+2))
    h.i("W", -42, crate(13, 8, 8, 1214).at(0, -4.6, FLOOR_T-.2), crate(10, 7, 6, 1215).rot(z=9).at(0, -4.4, FLOOR_T+8.2))
    h.i("W", 0, bench(22, 1216).at(0, -2, ZF), poster(9, 12, 9).at(0, -.5, 34))
    h.i("W", 24, [rifle(24, 0).rot(x=-6, y=a).at(u, -4.4, FLOOR_T) for u, a in ((-3, 3), (2, 6))])
    h.i("S", -11, bucket(2.8, 6).at(0, -4.4, FLOOR_T-.1))
    h.i("N", 64, shovel(25).rot(x=-7, y=4).at(3, -4.3, FLOOR_T), lantern().at(-4, -3.9, 47))
    h.i("E", 42, barrel(4, 11).at(4, -5, FLOOR_T-.2), barrel(3.4, 9).at(-4.4, -4.6, FLOOR_T-.2))
    c.add(rat().rot(z=200).at(10, -30, FLOOR_T))
    bags_on(c, (31, -63), (60, -63), -.8, 1217, 2)
    return h.done(290_000, (), TV_MAGS, H_FLOOR1)


def build_116(step=.29):
    h = House(*TV, H_FLOOR2, step, over=(6, 6, 8, 6), inset=1.7)
    c = h.c
    c.add(floorplan(85.6, 57.6, [h.well(*TV_STAIR)])(1221))
    south = profile([(-84, TOP2), (9, TOP2), (12, 56), (18, 46), (24, 30), (32, 18), (44, 14), (60, 16), (72, 14), (84, 21)], 1222, 2.4)
    east = profile([(-56, 21), (-46, 16), (-34, 18), (-24, 21), (-16, 38), (-8, 52), (-4, TOP2), (56, TOP2)], 1223, 2.4)
    h.timbers(1224, dict(S=(-62, -28, 20, 44, 66), E=(-40, -16, 24, 46), N=(-62, -36, -12, 12, 42, 64), W=(-38, -14, 14, 38)),
              dict(S=[(-78, 7, -62, 38), (-28, 38, -6, 7), (-62, 68, -78, 44), (20, 5, 36, 30)], E=[(24, 44, 46, 68)], N=[(-62, 38, -78, 7), (-12, 44, -36, 68), (64, 7, 78, 38), (42, 68, 64, 44)], W=[(-52, 38, -38, 7), (38, 7, 52, 38), (-14, 44, -38, 68), (14, 44, 38, 68)]), dict(S=south, E=east))
    h.window("S", -45, 18, 15, 17, 21, stone_=False, shut=True, gone=.2)
    h.window("N", -24, 14, 16, 18, 22, stone_=False)
    h.window("N", 27, 14, 16, 18, 23, stone_=False, gone=.3)
    h.window("N", 53, 13, 16, 18, 24, stone_=False)
    h.window("W", 0, 17, 15, 18, 25, stone_=False, shut=True, gone=.28)
    h.o("S", -45, corbel_gallery(-28, 28, 13.4, 4.4, 1225))
    scars_on(h, "S", 24, 7, (-78, -4, 22, 66))
    h.piers(TV_MAGS, {m: 23.0 if m == (83.5, -55.5) else H_FLOOR2+1 for m in TV_MAGS}, wood=True)
    h.o("E", 14, stepped(18.5, [(18.5, 5, 0, TOP2)], brick(1226)))
    h.i("E", 13, hearth(18, H_FLOOR2+1, 7.6, 1227, 9).at(0, .2, FLOOR_T-.4))
    h.rails(*TV_STAIR, seed=1228)
    h.climb("E", 32)
    # Billets.
    h.i("W", -34, bed(33, 17, 1229).at(0, 0, ZF))
    h.i("N", 17, dresser(20, 13, 1230).at(0, .3, ZF))
    h.i("N", 43, bed(29, 16, 1231).at(0, 0, ZF))
    h.i("S", -18, bookcase(18, 36, 1232).at(0, .3, ZF))
    h.i("S", -70, clock(34, 1233).at(0, .3, ZF))
    h.i("S", -45, crate(12, 7.5, 7, 1234).at(3, -4.6, FLOOR_T-.2), helmet(2.9).rot(z=-20, x=5).at(3, -4.6, FLOOR_T+7.2))
    c.add(table(6.4, 10, 1235, [(mug(), 2, 2), (candle(3, .95, 4), -2, 0), (block(4, 3, .8, .1), 1, -2.6)]).at(12, 12, ZF), stool(seed=4).at(20.5, 15, ZF), stool(seed=5).at(8, 2.4, ZF))
    bags_on(c, (26, -54.9), (78, -54.9), 14.2, 1236, 2)
    bags_on(c, (82.9, -48), (82.9, -22), 15.4, 1237, 2)
    c.add(heap(68, -42, 11, 9, 6, FLOOR_T, 1238), plank(30, 4.6, 3, 1239).rot(z=-52, y=-14).at(57, -36, 6.4), crate(12, 7, 6.5, 1240).rot(z=-14).at(38, -45, FLOOR_T-.2))
    c.add(cases([(26, -46, 20), (28, -42, 100), (24, -40, 160), (50, -46, 60), (47, -43, 215)]))
    return h.done(290_000, TV_MAGS, TV_MAGS_UP, H_FLOOR2)


def build_117(step=.3):
    h = House(*TV, 114, step, over=(5, 6, 6, 5))
    c = h.c
    half = TV[1]+2.8
    peak = FLOOR_T+half*SLOPE
    hatch = (59.5, 80, 22.5, 43)
    c.add(floorplan(85.6, 57.6, [hatch], [lambda x, y, rag: np.maximum(F(9)+rag*F(1.2)-x, y+F(18.5))])(1251))
    c.add(joists(np.arange(20, 78, 9.5), -18.5, 1252))
    c.add(pitched(half, 0, torn(-20, .13, 1, 1253), 1254, -83.5, -8), pitched(half, 1, torn(34, .11, -1, 1255), 1256, 24, 83.5))
    c.add(ridge(np.arange(-78, -36, 7.4), peak), ridge(np.arange(50, 72, 7.4), peak))
    c.add(rafters(half, [(-13, 60, 1), (-2, 46, 1), (9, 31, 1), (20, 40, 1), (30, 58, 1), (-11.5, 25, -1)]))
    # Dormer: a small gabled room pushed through the street slope.
    x0, w, eave = -52.0, 13.0, 25.0
    under = Shape(lambda x, y, z: ((F(half)-np.abs(y))*F(SLOPE)+F(FLOOR_T)-z)*COS-F(4.2), [-83, -60, 0], [83, 0, 90])
    d_half = w+2.4
    face = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(w), (z-F(eave)-(F(w+1.2)-np.abs(x))*F(SLOPE))*COS), np.maximum(-y-F(TV[1]+2.2)-masonry(1257)(x, z), y+F(8))), [-w, -TV[1]-3.2, 0], [w, -8, eave+w*SLOPE+3])
    c.add(face.at(x0, 0, 0) & under)
    c.add(pitched(d_half, 0, lambda x, s: F(-9)*np.ones_like(x+s), 1258, -TV[1]-4.6, -8, eave, thick=2.4).rot(z=90).at(x0, 0, 0) & under)
    c.add([q.rot(z=90).at(x0, 0, 0) for q in ridge(np.arange(-59, -32, 7.4), eave+d_half*SLOPE-.2)])
    room = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(w-3.2), (z-F(eave-2.6)-(F(w-3.2)-np.abs(x))*F(SLOPE))*COS), np.maximum(np.maximum(-y-F(TV[1]-2.4), y+F(9)), F(FLOOR_T+.3)-z)), [-w, -TV[1]+2, 2], [w, -9, eave+w*SLOPE])
    c.cut(room.at(x0, 0, 0))
    h.window("S", x0, 12, 13, 9, 31, gone=.35)
    h.o("S", x0, block(24, 6.6, 2.2, .4).at(0, -.8, 0), ball(2.0).at(0, -3, 45))
    # Gables, west whole and east torn.
    slope = lambda u: F(FLOOR_T+1.4)+(F(half)-np.abs(u))*F(SLOPE)
    h.o("W", 0, panel(2*TV[1], 4.8, slope, masonry(1259), plastered(1260, masonry(1261), .02)))
    broken = profile([(-10, 9), (-5, 15), (-2, 34), (0, 50), (1, peak+3), (58, peak+3)], 1262, 2.0)
    h.o("E", 0, panel(2*TV[1], 4.8, lambda u: np.minimum(slope(u), np.where(u < -9.5, F(-5), broken(u))), masonry(1263), plastered(1264, masonry(1265), .02)))
    for y, s in ((-22, 32), (22, 33)):
        h.window("W", y, 10, 13, 12, s)
    h.window("W", 0, 9, 9, 42, 34, gone=.3)
    knee = profile([(-40, 15), (-24, 19), (-8, 12), (8, 16), (24, 12), (40, 17)], 1266, 2.2)
    w_, _ = h.wall("N")
    w_.put(panel(68, 4.8, knee, masonry(1267), masonry(1268)).at(-6, 0, 0))
    h.piers([m for m in TV_MAGS_UP if m[0]], 13.8, seed=1269)
    c.add([point_cap(seed=i).at(x, y, 13.6) for i, (x, y) in enumerate(TV_MAGS_UP) if x], oak(10, 9, 1270).at(0, -55.5, 0), oak(10, 14, 1271).at(0, 55.5, 0))
    c.add([q.rot(z=90).at(77.6, 13.5, 0) for q in smoke_stack(15.5, 13.5, 0, 60, 92, 1272, ((-3.8, 9.5), (4, 7)))])
    h.o("E", 26, patriarch(17).at(0, 0, float(slope(np.float32([26]))[0])-1.2), block(7, 6.6, 4, .4).at(0, 0, float(slope(np.float32([26]))[0])-3.6))
    for p, q, l, a in ((hatch[0]-1.4, 32, 22, 90), (70, hatch[2]-1.4, 22, 0)):
        c.add(plank(l, 2.6, 3.4, int(l+a)).rot(z=a).at(p, q, ZF))
    bags_on(c, (18, -14.6), (72, -14.6), ZF, 1273, 2)
    bags_on(c, (-12, -44), (2.5, -47.4), ZF, 1274, 2)
    c.add(crate(14, 9, 8, 1275).rot(z=4).at(6, 44, FLOOR_T-.2), crate(10, 7, 6, 1276).rot(z=-12).at(6, 44, FLOOR_T+8.2), barrel(4.4, 11.5).at(34, 43, FLOOR_T-.2), barrel(3.6, 9.4).at(43, 45, FLOOR_T-.2))
    c.add(bedroll(-62, 26, 0, 1277), bedroll(-30, 30, 90, 1279), heap(20, 34, 8, 8, 4.5, FLOOR_T, 1281), cases([(26, -8, 20), (31, -8.5, 100), (22, -7, 160), (40, -8, 60)]), crate(11, 7, 6.5, 1282).at(-76, 2, FLOOR_T-.2))
    return h.done(290_000, TV_MAGS_UP)


# === 118-120 Bell-Tower Gatehouse ============================================

BT = (55.5, 55.5)
BT_MAGS = [(-55.5, -55.5), (55.5, -55.5), (-55.5, 55.5), (55.5, 55.5)]
BT_STAIR = ("E", -33.5, 25.0)
LANE = -12.0


def build_118(step=.27):
    h = House(*BT, H_FLOOR1, step, over=(8, 10, 5, 8))
    c = h.c
    c.add(slabs((-57.6, -57.6), (LANE-20.5, 57.6), 1301), slabs((LANE+20.5, -57.6), (57.6, 57.6), 1302), cobbles((LANE-20.6, -57.6), (LANE+20.6, 57.6), 1303, (LANE-9, LANE+9)))
    for x in (-20.7, 20.7):
        c.add([block(2.2, 9.6, 3.5, .5).rough(.2, 2, i).at(LANE+x, -52+i*10.4, 0) for i in range(11)])
    h.shell(1304)
    h.course()
    for side in "SN":
        h.door(side, LANE, *GATE, crest=side == "N", step=False)
        h.o(side, LANE-26.4 if side == "S" else LANE+26.4, stepped(8.4, [(8.4, 7.4, 0, 34), (7, 5.4, 33, 60)], masonry(1305)))
        h.o(side, LANE+26.4 if side == "S" else LANE-26.4, stepped(8.4, [(8.4, 7.4, 0, 34), (7, 5.4, 33, 60)], masonry(1306)))
    # Over the gate: the town's arms and name.
    h.o("S", LANE, slab(outline([(-6.5, 11.5), (6.5, 11.5), (6.5, 5), (0, 0), (-6.5, 5)]), 5.6, .4).at(0, -2.2, 56), slab(outline([(-1, 1.6), (1, 1.6), (1, 5), (3.6, 5), (3.6, 7), (1, 7), (1, 10), (-1, 10), (-1, 7), (-3.6, 7), (-3.6, 5), (-1, 5)]), 1.6, .2).at(0, -5.4, 56.2))
    h.window("S", 33, 11, 15, 22, 41, gone=.25)
    h.o("S", 33, block(21, 2.2, 5.6, .3).rough(.15, 2, 3).at(0, -2.9, 55.6), slab(fitted("PORTA FERREA", 18.6, 3.0), 1.3, .05).at(0, -4.0, 56.9))
    for y, s in ((-24, 42),):
        h.window("W", y, 9, 18, 22, s)
    h.door("W", 24, 23, 24, crest=False, step=True)
    h.o("W", 0, stepped(10, [(10, 7.4, 0, 36), (8.4, 5.4, 35, 60)], masonry(1307)))
    h.window("E", 38, 9, 18, 24, 43)
    h.window("E", -20, 9, 14, 40, 44)
    h.cut("N", 33, blast(9, 1308, 3).at(0, 0, 34))
    for side, box in (("S", (12, 48, 6, 62)), ("E", (-48, 48, 8, 62)), ("W", (-48, 12, 8, 62)), ("N", (20, 48, 8, 62))):
        scars_on(h, side, ord(side), 6, box)
    h.piers(BT_MAGS, H_FLOOR1+1, 11)
    h.stair(*BT_STAIR, deep=21.5, seed=1309)
    # Gatekeeper's side, clear of the lane.
    h.i("W", -4, [rifle(24, 0).rot(x=-6, y=a).at(u, -4.4, FLOOR_T) for u, a in ((-6, 3), (-1, 6), (4, -4))], poster(8, 11, 3).at(-1, -.5, 34))
    h.i("W", -26, crate(13, 8, 8, 1310).at(0, -4.8, FLOOR_T-.2), crate(10, 7, 6, 1311).rot(z=9).at(0, -4.6, FLOOR_T+8.2), helmet(2.9).rot(z=25).at(0, -4.6, FLOOR_T+14.3))
    h.i("W", -43, barrel(4.3, 11.5).at(0, -5.4, FLOOR_T-.2))
    h.i("W", 45, shovel(25).rot(x=-7, y=4).at(-2, -4.3, FLOOR_T), pick(23).rot(x=-6, y=-4).at(3, -3.6, FLOOR_T))
    h.i("N", 33, portcullis(25, 27, 1312).rot(x=-9).at(-2, -5.2, FLOOR_T-.3))
    h.i("S", 33, lantern().at(-9.6, -3.9, 48))
    c.add(rat().rot(z=70).at(17, -30, FLOOR_T))
    bags_on(c, (24, -62.6), (47, -62.6), -.8, 1314, 3)
    c.add(heap(33, 61.6, 9, 3.4, 4, 0, 1315))
    return h.done(290_000, (), BT_MAGS, H_FLOOR1)


def build_119(step=.27):
    h = House(*BT, H_FLOOR2, step, over=(7, 7, 7, 7), inset=1.7)
    c = h.c
    c.add(floorplan(57.6, 57.6, [h.well(*BT_STAIR, deep=21.5)])(1321))
    north = profile([(-56, TOP2), (-36, TOP2), (-33, 54), (-27, 42), (-22, 24), (-12, 16), (4, 14), (16, 17), (24, 25), (29, 44), (34, 56), (36, TOP2), (56, TOP2)], 1322, 2.2)
    h.timbers(1323, dict(S=(-40, -14, 14, 40), E=(-38, -6, 18, 42), N=(-40, -18, 10, 40), W=(-38, -4, 34)),
              dict(S=[(-50, 7, -40, 38), (40, 38, 50, 7)], E=[(-38, 7, -6, 38), (18, 44, 42, 68)], N=[(-50, 38, -40, 7), (40, 7, 50, 38)], W=[(-50, 7, -38, 38), (34, 38, 50, 7), (-4, 44, -38, 68), (-4, 44, 34, 68)]), dict(N=north))
    for x, s in ((-27, 51), (27, 52)):
        h.window("S", x, 14, 15, 18, s, stone_=False, gone=.05 if s == 51 else .3)
    # The town clock.
    h.o("S", 0, slab(outline([(-13.4, 36), (13.4, 36), (13.4, 65), (0, 70), (-13.4, 65)]), 5.4, .4).carve(lambda x, y, z: F(-.2)*np.maximum(noise(x, y, z*F(.1), .6, 2, 5), 0), .3).at(0, -.8, 0), dial(11.4).at(0, -3.2, 51))
    h.o("S", 0, slab(fitted("VIGILATE", 21, 3.4), 1.5, .05).at(0, -3.6, 30), block(26, 2.6, 6, .3).at(0, -2.2, 28.6))
    h.window("E", -22, 13, 15, 18, 53, stone_=False)
    h.window("E", 30, 13, 15, 18, 54, stone_=False, gone=.3)
    h.window("W", -21, 14, 15, 18, 55, stone_=False, gone=.2)
    for side in "SW":
        h.o(side, 0, corbel_gallery(-49, 49, 13.6, 5.4, 1324))
    scars_on(h, "S", 31, 5, (-48, 48, 20, 28))
    h.piers(BT_MAGS, H_FLOOR2+1, 11, wood=True)
    h.rails(*BT_STAIR, deep=21.5, seed=1325)
    h.climb("W", 18)
    # Guardroom.
    h.i("W", -36, stove().at(0, .2, ZF))
    h.i("W", -9, bed(30, 16, 1326).at(-3, 0, ZF))
    h.i("S", 0, dresser(21, 13, 1327).at(0, .3, ZF), poster(8, 11, 4).at(0, -1, 32))
    h.i("S", 38, crate(11, 7, 7, 1328).at(0, -4, FLOOR_T-.2))
    h.i("N", -43, [rifle(24, 0).rot(x=-6, y=a).at(u, -4.2, FLOOR_T) for u, a in ((-5, 3), (-1, 5))])
    h.i("N", -31, crate(10, 7, 6.5, 1329).at(0, -4, FLOOR_T-.2))
    c.add(table(6.4, 10, 1330, [(mug(), 2, 2), (candle(3, .95, 4), -2, 1), (block(6, 4, .7, .1).rot(z=20), 0, -2)]).at(6, -8, ZF), stool(seed=2).at(-3, -13, ZF), stool(seed=3).at(8, 2.6, ZF))
    bags_on(c, (-20, 54.9), (22, 54.9), 14.2, 1331, 2)
    c.add(heap(-14, 45, 10, 6, 4.5, FLOOR_T, 1332), plank(25, 4.2, 2.8, 1333).rot(z=60, y=-13).at(12, 42, 6), cases([(2, 46, 20), (5, 48, 100), (0, 42, 160), (17, 47, 60)]))
    return h.done(290_000, BT_MAGS, BT_MAGS, H_FLOOR2)


def spire(half, z0, seed, edge):
    """Four-sided slated roof; edge(face, along, up the slope) is negative where slates survive."""
    tiles = slates(seed)
    peak = z0+half*SLOPE

    def fn(x, y, z):
        ax, ay = np.abs(x), np.abs(y)
        a = np.maximum(ax, ay)
        side = np.where(ay >= ax, np.where(y < 0, F(0), F(2)), np.where(x > 0, F(1), F(3)))
        u = np.where(ay >= ax, x, y)
        up = (z-F(z0)-(F(half)-a)*F(SLOPE))*COS
        s = (F(half)-a)/COS+F(20)
        rib = F(.9)*(np.abs(np.mod(u+F(200), F(11))-F(5.5)) < 1.3)
        d = np.maximum((up-tiles(u+side*F(61), s))*F(.72), np.where(z > peak-13, F(-9), -up-F(2.9)-rib))
        return np.maximum(np.maximum(d, edge(side, u, s-F(20))), F(z0-.8)-z)
    return Shape(fn, [-half-3, -half-3, z0-.8], [half+3, half+3, peak+2])


def build_120(step=.3):
    h = House(*BT, 150, step, over=(8, 8, 8, 8))
    c = h.c
    hatch = (-52, -31.5, 7.5, 28.5)
    c.add(floorplan(57.6, 57.6, [hatch])(1341))
    eave = 48.0
    for i, side in enumerate("SENW"):
        h.o(side, 0, panel(2*BT[0], 4.8, lambda u: np.full_like(u, eave+3), masonry(1342+i), masonry(1352+i)))
        if side in "SE":
            h.cut(side, 0, arch(34, 9, 7))
            h.o(side, 0, band(34, 9, 0, 3, 6.8, sill=1).at(0, -.4, 7), block(44, 7.6, 3.2, .4).rough(.2, 2, i).at(0, -.8, 4))
            h.o(side, 0, [lathe([(1.7, 0), (1.7, .8), (1.15, 1.4), (1.35, 3.4), (1.0, 5.4), (1.5, 6.2), (1.5, 7), (0, 7)]).at(x, 0, 6.8) for x in np.arange(-13.5, 14, 4.5)], block(33, 3.4, 2, .4).at(0, 0, 13.4))
        else:
            for x in (-18, 18):
                h.window(side, x, 17, 14, 12, 60+i, gone=.3 if x > 0 else .1)
            h.o(side, 0, saint().scale(.95).at(0, -2.7, 20), slab(outline([(-6, 5), (6, 5), (6, 3.4), (3, 0), (-3, 0), (-6, 3.4)]), 7, .3).at(0, -1.6, 15.2))
        l = 2*BT[0]+5
        h.o(side, 0, Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(l/2)-np.clip(z-F(43), 0, 3.4), -y-F(2.4)-np.clip(z-F(43), 0, 3.4)), np.maximum(y, np.maximum(F(42)-z, z-F(eave+.6))))*F(.75)-F(.12)*noise(x, y, z, 2.5, 2, 6), [-l/2-3.6, -6, 42], [l/2+3.6, 0, eave+.8]))
        h.o(side, 0, [block(2.6, 2.4, 3.6, .25).at(u, -3.2, 40.6) for u in np.arange(-48, 49, 6) if side in "NW" or abs(u) > 11])
        scars_on(h, side, 40+i, 4, (-50, 50, 6, 40))
    h.piers(BT_MAGS, eave+1, 11)
    half = BT[0]+6.2

    def edge(side, u, s):
        rag = F(4.5)*dice(np.floor(s/F(6.4)), np.floor(u/F(7.6)), 7)+F(1.2)*noise(u, s, side, 2.4, 2, 9)
        hole = np.maximum(np.abs(u-F(11))+np.maximum(s-F(34), 0)*F(.95)-F(23), np.maximum(F(8)-s, s-F(66)))+rag   # torn south slope
        small = np.maximum(np.abs(u+F(14))+np.maximum(s-F(24), 0)*F(.9)-F(8), np.maximum(F(14)-s, s-F(44)))+rag*F(.7)
        return np.where(side == 0, -hole, np.where(side == 3, -small, F(-9)))
    c.add(spire(half, eave, 1360, edge))
    peak = eave+half*SLOPE
    for sx in (-1, 1):
        for sy in (-1, 1):
            a, b = np.array([sx*(half-.5), sy*(half-.5), eave+.6]), np.array([sx*2, sy*2, peak-2.4])
            n = 13
            c.add([rod(a+(b-a)*i/n, a+(b-a)*(i+1.04)/n, 2.1, 1.75) for i in range(n)])
    # Broken rafters showing in the hole.
    d = np.array([0, 1, SLOPE])
    c.add([timber_beam(l, int(x+99)).along(d).at(x, -half+4.6, eave-1) for x, l in ((1, 19), (11, 14), (21, 23))])
    c.add(block(9, 9, 9, .6).rough(.2, 2, 3).at(0, 0, peak-10), block(6.4, 6.4, 4, .5).at(0, 0, peak-1.6), ball(3.4).at(0, 0, peak+4), patriarch(20, 3.4).at(0, 0, peak+5.2))
    # The bell, down off its headstock and shored in oak.
    bx, by = 16, 14
    q = Stage(c, bx, by, 0, 28)
    q.add([timbered(30, 5, 5, 1361+i).at(0, y+2.5, ZF) for i, y in enumerate((-10, 10))], [timbered(26, 5, 5, 1363+i).rot(z=90).at(x+2.5, 0, ZF) for i, x in enumerate((-10, 10))], lathe([(12, 0), (12, 5.4), (0, 5.4)]).at(0, 0, ZF))
    q.add(bell(13.4, 24).at(0, 0, ZF+5), [ball(1).at(x, y, ZF+5) for x in (-12.6, 12.6) for y in (-12.6, 12.6)])
    q.cut(slab(outline([(-1.1, -1), (1.1, -1), (.5, 4), (1.2, 8), (.1, 14), (-.6, 8), (-.2, 4)]), 9, .05).rot(z=35).at(-7, -10, ZF+4.6))
    for p, r, l, a in ((hatch[1]+1.4, 18, 22, 90), (-42, hatch[2]-1.4, 22, 0)):
        c.add(plank(l, 2.6, 3.4, int(l+a)).rot(z=a).at(p, r, ZF))
    bags_on(c, (-15, -47), (15, -47), ZF, 1370, 2)
    c.add(crate(12, 8, 7.5, 1371).rot(z=6).at(-43, -42, FLOOR_T-.2), crate(9, 7, 6, 1372).rot(z=-14).at(-43, -42, FLOOR_T+7.7), barrel(4, 11).at(-30, -46, FLOOR_T-.2), heap(28, -34, 9, 8, 5, FLOOR_T, 1373), cases([(-6, -38, 20), (-2, -40, 100), (3, -38, 160)]))
    c.add(rod((-46, 43, FLOOR_T+.6), (-20, 47, FLOOR_T+.6), 1.0), [ring(4.6-i*.3, .9).at(-42, 42, FLOOR_T+.4+i*1.5) for i in range(3)])
    return h.done(290_000, BT_MAGS)


STREET = [
    ("112_apothecary_ground_floor.stl", build_112),
    ("113_apothecary_second_floor.stl", build_113),
    ("114_apothecary_attic_roof.stl", build_114),
    ("115_tavern_ground_floor.stl", build_115),
    ("116_tavern_second_floor.stl", build_116),
    ("117_tavern_attic_roof.stl", build_117),
    ("118_belltower_ground_arch.stl", build_118),
    ("119_belltower_second_guardroom.stl", build_119),
    ("120_belltower_belfry_spire.stl", build_120),
]


if __name__ == "__main__":
    for name, build in STREET:
        if len(sys.argv) < 2 or name.split("_")[0] in sys.argv[1:]:
            make(name, build)
