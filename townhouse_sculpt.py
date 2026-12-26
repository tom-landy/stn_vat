#!/usr/bin/env python3
"""Fortified Townhouse (91-93), sculpted: three storeys that lift apart on 6 x 2 mm magnets.

Footprint, storey heights and magnet positions are those of the first version, so floors
from either print will stack. Millimetres. Walls are modelled facing -y and turned into place.
"""
import math
import sys
import time

import numpy as np

from deep_cut import Wall, bag, barrel, beam, bottle, bucket, crate, fitted, helmet, ladder, lantern, pick, poster, rat, shelf, shovel, tin
from generate_trench_kit import export_stl
from iron_knell import ashlar, candle, plank, saint, skull, stone
from iron_knell_warband import rifle
from sculpt import F, Clay, Shape, ball, blend, block, lancet, lathe, noise, outline, ring, rod, slab, smoothstep
from townhouse import FLOOR_T, H_FLOOR1, H_FLOOR2, MAGS_F1_F2, MAGS_F2_F3, WX, WY, magnet_pocket_bottom, magnet_pocket_top

SLOPE = math.tan(math.radians(52))
EAVE = WY+2.8


def dice(a, b, seed):
    """A number from 0 to 1 for each pair of whole numbers."""
    q = np.sin(a*F(12.99)+b*F(78.23)+F(seed)*F(3.7))*F(437.58)
    return q-np.floor(q)


def profile(points, seed, rag=1.6):
    """Broken wall top through (u, z) points."""
    p = np.array(points, F)
    return lambda u: np.interp(u, p[:, 0], p[:, 1]).astype(F)+F(rag)*noise(u, F(0), F(0), 3.2, 3, seed)+F(rag*1.3)*noise(u, F(1), F(0), 9, 1, seed+1)


# --- wall faces: relief in millimetres at (u, z) -----------------------------

def masonry(seed, course=6.9, length=14.0):
    return lambda u, z: ashlar(u, z, course, length, seed)


def brick(seed):
    return lambda u, z: ashlar(u, z, 3.3, 7.4, seed, .42, .5)*F(.75)


def plastered(seed, under, cover=.1):
    """Old plaster with the wall showing where it has come away."""
    def h(u, z):
        gone = noise(u, z, F(seed), 15, 3, seed)+F(.25)*noise(u, z, F(1), 2.2, 2, seed+1)
        coat = F(.35)+F(.12)*noise(u, z, F(2), 5, 2, seed+2)
        crack = np.abs(noise(u, z, F(5), 11, 2, seed+3))
        coat = coat-F(.4)*(crack < .018)
        return np.where(gone > cover, under(u, z)-F(.15), coat)
    return h


def frame(segments, seed, bare=.2, proud=.95):
    """Oak frame with plaster between, broken back to the laths."""
    segments = [np.array(s, F) for s in segments]

    def h(u, z):
        gone = noise(u, z, F(seed), 12, 3, seed)+F(.22)*noise(u, z, F(1), 1.9, 2, seed+1)
        v = z/F(2.15)+F(.12)*noise(u, z, F(4), 9, 1, seed)
        row = np.floor(v)
        lath = np.where(np.abs(v-row-F(.5)) < .33, F(-.25)-F(.2)*dice(row, np.floor(u/F(17)+row*F(.37)), seed), F(-1.0))
        lath = lath+F(.1)*noise(u*F(.1), z, F(3), .6, 1, seed)
        r = np.where(gone > bare, lath, F(.1)+F(.14)*noise(u, z, F(2), 6, 2, seed+2)-F(.3)*(np.abs(noise(u, z, F(8), 10, 2, seed+5)) < .02))
        for i, (a, b, c, d, w) in enumerate(segments):
            n = np.hypot(c-a, d-b)
            t, q = ((u-a)*(c-a)+(z-b)*(d-b))/n, ((z-b)*(c-a)-(u-a)*(d-b))/n
            edge = np.minimum(w/2-np.abs(q)+F(.22)*noise(t*F(.3), F(i), F(0), 1.5, 2, seed), np.minimum(t, n-t)+F(.6))
            grain = noise(t*F(.09), q, F(i*3.1), .55, 2, seed+i)
            split = noise(t*F(.05), q*F(1.3), F(i), .8, 1, seed+9)
            wood = F(proud)-F(.26)*np.maximum(grain, 0)-F(.5)*(split > .6)-F(.5)*smoothstep(.55, 0, edge)
            r = np.where(edge > 0, wood, np.where(edge > -.3, np.minimum(r, F(-.1)), r))
        return r
    return h


def panel(length, thick, top, out, inside):
    """Wall centred on y = 0, standing on z = 0."""
    high = float(np.max(top(np.linspace(-length/2, length/2, 400, dtype=F))))+.5

    def fn(x, y, z):
        d = np.maximum(-y-F(thick/2)-out(x, z), y-F(thick/2)-inside(x, z))*F(.72)
        return np.maximum(d, np.maximum(np.abs(x)-F(length/2), np.maximum(-z, (z-top(x))*F(.7))))
    return Shape(fn, [-length/2, -thick/2-1.4, 0], [length/2, thick/2+1.4, high])


def pier(size, high, seed, course=6.9):
    """Corner quoins, long and short in turn."""
    def fn(x, y, z):
        row = np.floor(z/F(course))
        edge = np.minimum(z-row*F(course), (row+1)*F(course)-z)
        flip = np.mod(row, 2)
        a = np.abs(x)-F(size/2)-F(.5)*flip+F(.25)
        b = np.abs(y)-F(size/2)-F(.5)*(1-flip)+F(.25)
        cut = F(.65)*(1-smoothstep(.2, .7, edge))+F(.6)*smoothstep(.45, .8, noise(x, y, z, 4.5, 2, seed))
        d = np.maximum(a, b)
        corner = (a+b+F(1.0))*F(.7)
        return np.maximum(np.maximum(d, corner)+cut-F(.16)*noise(x, y, z, 1.1, 2, seed+1), np.maximum(-z, z-F(high)))*F(.85)
    return Shape(fn, [-size/2-.5, -size/2-.5, 0], [size/2+.5, size/2+.5, high])


def oak(size, high, seed):
    """Heavy corner post with an iron strap."""
    def grain(x, y, z):
        return -F(.28)*np.maximum(noise(x, y, z*F(.08), .6, 2, seed), 0)-F(.6)*(noise(x*F(1.3), y*F(1.3), z*F(.04), .9, 1, seed+3) > .62)
    return block(size, size, high, .5).carve(grain, .3)


def strap(size, z, seed=0):
    parts = [block(size+1.1, size+1.1, 2.6, .3).at(z=z)]
    return blend(0, *parts, *[ball(.6).at(s*size*.28, q*(size/2+.6), z+1.3) for s in (-1, 1) for q in (-1, 1)], *[ball(.6).at(q*(size/2+.6), s*size*.28, z+1.3) for s in (-1, 1) for q in (-1, 1)])


# --- openings ---------------------------------------------------------------

def arch(w, spring, z, depth=20.0, y=0.0, grow=0.0):
    return slab(outline(lancet(w+2*grow, spring, 0)), depth, .05).at(0, y, z)


def band(w, spring, lo, hi, thick, soft=.3, sill=0.0):
    """Moulding round an arch, from lo to hi millimetres outside the opening."""
    return slab(outline(lancet(w+2*hi, spring, -sill), holes=[lancet(w+2*lo, spring, -9)]), thick, soft)


def lattice(w, spring, seed, pitch=5.2, gone=.12):
    """Leaded diamond panes, partly blown in. The bars slope, so they print without help."""
    opening = outline(lancet(w+.6, spring, -.4))
    a = F(math.radians(54))

    def fn(x, y, z):
        p, q = x*np.sin(a)-z*np.cos(a), x*np.sin(a)+z*np.cos(a)
        near = np.minimum(np.abs(np.mod(p, F(pitch))-F(pitch/2)), np.abs(np.mod(q, F(pitch))-F(pitch/2)))
        d = np.maximum(near-F(.62), np.abs(y)-F(.75))
        hole = (noise(x, z, F(seed), 9, 2, seed)-F(gone))*F(4)
        return np.maximum(np.maximum(d, opening(x, z)), hole)*F(.8)
    return Shape(fn, [-w/2-.3, -.8, 0], [w/2+.3, .8, spring+w])


def blast(r, seed, spall=3.5, thick=8.0):
    """Shell hole through a wall, torn wider on the face it left by."""
    def fn(x, y, z):
        ang = np.sqrt(x*x+(z*F(.86))**2)
        rag = F(r*.2)*noise(x, z, F(seed), 6, 2, seed)+F(.9)*noise(x, z, F(1), 1.9, 2, seed+1)
        return (ang-F(r)-rag-F(spall)*smoothstep(.2, 2.6, -y))*F(.7)
    m = r*1.35+spall+1
    return Shape(fn, [-m, -thick/2, -m], [m, thick/2, m])


def scars(w, seed, n, box):
    """Bullet strikes in clusters on an outer face."""
    rng = np.random.default_rng(seed)
    for _ in range(n):
        u, z = rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3])
        for _ in range(int(rng.integers(2, 6))):
            r = rng.uniform(.8, 1.5)
            w.cut(ball(r, r*.8, r).rough(.25, .9, int(rng.integers(999))).at(u+rng.normal(0, 4), box[4]-.1, z+rng.normal(0, 3)))


def shutter(w, h, seed):
    """Boarded shutter folded back flat on the wall."""
    n = 3
    parts = [block(w/n-.25, 1.7, h+(-1)**i*.3, .2).carve(lambda x, y, z, i=i: -F(.24)*np.maximum(noise(x, y, z*F(.08), .55, 2, seed+i), 0), .3).at((i-1)*w/n, 0, 0) for i in range(n)]
    for z in (h*.17, h*.74):
        parts.append(block(w-.4, 2.7, 1.9, .3).at(0, -.2, z))
        parts += [ball(.5).at(s*w*.32, -1.5, z+.95) for s in (-1, 0, 1)]
    return blend(0, *parts)


# --- floors -----------------------------------------------------------------

def slabs(lo, hi, seed):
    """Worn flagstones, cracked and sunk, 2.4 mm in all."""
    def fn(x, y, z):
        r = np.floor(y/F(12.4))
        q = x/F(16.5)+np.mod(r*F(.5)+F(.12)*np.sin(r*F(5)), 1)
        k = np.floor(q)
        edge = np.minimum(np.minimum(q-k, 1-(q-k))*F(16.5), np.minimum(y-r*F(12.4), (r+1)*F(12.4)-y))+F(.15)*noise(x, y, F(0), 2, 2, seed)
        h = (dice(r, k, seed)-F(.5))*F(.4)+F(.1)*noise(x, y, F(1), 1.5, 2, seed+1)
        crack = (np.abs(noise(x, y, k*3+r*5, 13, 2, seed+2)) < .02)*(dice(k, r, seed+1) > .55)
        return z-F(FLOOR_T)-h+F(.65)*(1-smoothstep(.2, .65, edge))+F(.5)*crack
    return Shape(lambda x, y, z: np.maximum(fn(x, y, z)*F(.8), np.maximum(np.maximum(F(lo[0])-x, x-F(hi[0])), np.maximum(F(lo[1])-y, y-F(hi[1])))), [*lo, -2], [*hi, FLOOR_T+.8])


def deck(plan, box, seed, pitch=6.3):
    """Boarded floor. plan(x, y) is negative where there is floor."""
    def fn(x, y, z):
        k = np.floor(y/F(pitch))
        run = x/F(44)+dice(k, k*0, seed)
        m = np.floor(run)
        seam = np.minimum(np.minimum(y-k*F(pitch), (k+1)*F(pitch)-y), np.minimum(run-m, 1-(run-m))*F(44))
        grain = noise(x*F(.07), y, k*7+m, .6, 2, seed)
        h = (dice(k, m, seed+2)-F(.5))*F(.35)-F(.24)*np.maximum(grain, 0)-F(.45)*(noise(x*F(.05), y*F(1.4), k, .9, 1, seed+4) > .6)
        nail = np.hypot(np.minimum(run-m, 1-(run-m))*F(44)-F(2), np.minimum(y-k*F(pitch), (k+1)*F(pitch)-y)-F(1.5))
        h = h+F(.35)*(nail < .55)
        rag = F(3.2)*dice(k, k*0+3, seed)+F(.7)*noise(x*F(2), y*F(.4), k, 1.0, 2, seed+5)
        return np.maximum((z-F(FLOOR_T)-h+F(.75)*(1-smoothstep(.15, .5, seam)))*F(.8), plan(x, y, rag))
    return Shape(fn, [box[0], box[1], -2], [box[2], box[3], FLOOR_T+.8])


def heap(x0, y0, rx, ry, h, base, seed):
    """Rubble bank with stones, broken timber and brick sticking out of it."""
    rng = np.random.default_rng(seed)
    parts = [Shape(lambda x, y, z: (z-F(base)-F(h)*np.exp(-F(1.6)*(((x-F(x0))/F(rx))**2+((y-F(y0))/F(ry))**2))+F(.6)-F(.8)*noise(x, y, F(0), 3.2, 3, seed))*F(.7),
                   [x0-rx*1.35, y0-ry*1.35, base-1.5], [x0+rx*1.35, y0+ry*1.35, base+h+1])
             & Shape(lambda x, y, z: (np.sqrt(((x-F(x0))/F(rx))**2+((y-F(y0))/F(ry))**2)-F(1.3))*F(min(rx, ry)), [x0-rx*1.35, y0-ry*1.35, -9], [x0+rx*1.35, y0+ry*1.35, 99])]
    for i in range(int(rx*ry*.16)+4):
        a, r = rng.uniform(0, 6.28), rng.uniform(0, 1.1)
        x, y = x0+np.cos(a)*r*rx, y0+np.sin(a)*r*ry
        s = rng.uniform(1.8, 4.2)
        z = base-.5+max(0, h*np.exp(-1.6*r*r)-s*.35)
        parts.append(stone(s*1.5, s, s*.85, seed+i).rot(rng.uniform(-22, 22), rng.uniform(-22, 22), rng.uniform(0, 180)).at(x, y, z))
    return parts


# --- furniture: back on y = 0, facing -y, on z = 0 ---------------------------

def timbered(w, d, h, seed, r=.25):
    return block(w, d, h, r).carve(lambda x, y, z: -F(.2)*np.maximum(noise(x, y, z*F(.1), .6, 2, seed), 0), .3).at(0, -d/2, 0)


def dresser(w=22.0, h=14.0, seed=0):
    parts = [timbered(w, 7.6, h, seed), timbered(w+1.4, 8.4, 1.5, seed+1).at(z=h-.3), timbered(w+.8, 8.0, 1.6, seed+2)]
    for s in (-1, 1):
        parts += [block(w*.4, .9, h*.62, .15).at(s*w*.235, -7.7, 2.9), block(w*.26, .9, h*.38, .15).at(s*w*.235, -8.2, 4.6), ball(.65).at(s*1.4, -8.4, h*.55)]
    goods = [bottle(5.6).at(-w*.36, -3.6, h+1), bottle(4.8).at(-w*.25, -4.8, h+1), tin(1.4, 2.8).at(-w*.1, -4, h+1), skull(1.8).rot(z=14).at(w*.1, -4, h+1), candle(4.2, 1.0, seed).at(w*.27, -4.2, h+1), candle(2.8, .95, seed+1).at(w*.38, -3.2, h+1)]
    return blend(0, *parts, *goods)


def bookcase(w=20.0, h=36.0, seed=0):
    """Books are all relief, so there are no shelves to bridge."""
    d, row = 6.2, 8.2

    def books(x, y, z):
        k = np.floor((z-F(1.6))/F(row))
        v = z-F(1.6)-k*F(row)
        j = np.floor(x/F(1.75)+F(.3)*np.sin(k*F(4)))
        t = dice(j, k, seed)
        e = np.abs(x/F(1.75)+F(.3)*np.sin(k*F(4))-j-F(.5))
        spine = F(-.55)-F(.5)*t-F(.55)*(e > .4)+F(.16)*(np.abs(v-F(1.6)) < .3)+F(.16)*(np.abs(v-F(4.3)) < .3)
        spine = np.where(v > F(4.9)+F(1.7)*t, F(-2.0)+F(.9)*np.maximum(v-F(5.6), 0), spine)
        spine = np.where(dice(j, k, seed+8) < .1, F(-1.7)+F(.9)*np.maximum(v-F(5.6), 0), spine)
        inside = (np.abs(x) < w/2-1.3)*(v < row-1.4)*(z > 1.6)*(z < h-2)
        return np.where(inside*(y < -1.5), spine, F(-.12)*np.maximum(noise(x*F(.2), y, z*F(.2), .6, 2, seed), 0))
    return blend(0, block(w, d, h, .2).carve(books, .3).at(0, -d/2, 0), timbered(w+1.6, d+.8, 1.8, seed).at(z=h-.6), timbered(w+1, d+.5, 1.5, seed+1))


def bed(l=36.0, w=19.0, seed=0):
    """Iron-hard mattress in a box bed, blanket thrown back. Lies along x, head at -x."""
    def folds(x, y, z):
        return F(.55)*np.sin(x*F(.55)+y*F(.35)+F(1.6)*noise(x, y, F(0), 6, 2, seed))*(z > 5)*(x > -l*.12)+F(.2)*noise(x, y, z, 2.2, 2, seed)
    quilt = block(l*.62, w-.6, 4.2, 1.5).carve(folds, .8).at(l*.16, 0, 4.6)
    parts = [block(l, w, 6, .3).carve(lambda x, y, z: -F(.22)*np.maximum(noise(x*F(.1), y*F(.1), z, .6, 2, seed), 0)-F(.4)*(np.abs(z-F(3)) < .25), .3),
             block(l-2, w-2.4, 3, 1.1).rough(.2, 3, seed).at(0, 0, 5), quilt, block(7.4, w-6, 3.0, 1.3).rough(.35, 3, seed+1).rot(z=5).at(-l*.36, 0, 7.2)]
    head = outline([(-w/2, 0), (w/2, 0), (w/2, 14), (w*.22, 17.4), (0, 18.6), (-w*.22, 17.4), (-w/2, 14)])
    parts.append(slab(head, 2.2, .3).rot(z=90).at(-l/2, 0, 0))
    parts.append(block(2.2, w, 10, .4).at(l/2, 0, 0))
    parts += [lathe([(1.5, 0), (1.5, 1), (.9, 1.6), (1.5, 2.8), (0, 4)]).at(-l/2, s*(w/2-.8), 13.6) for s in (-1, 1)]
    return blend(0, *parts).at(0, -w/2, 0)


def clock(h=34.0, seed=0):
    """Longcase clock, stopped."""
    parts = [timbered(8.4, 6, 9, seed), timbered(6.4, 5, h-9, seed+1).at(z=8.6), timbered(8.6, 6.2, 9, seed+2).at(z=h-10),
             slab(outline([(-4.8, 0), (4.8, 0), (0, 4.6)]), 6.4, .2).at(0, -3.2, h-1.2)]
    face = [ring(3.1, .4).rot(x=90).at(0, -6.2, h-5.6), rod((0, -6.3, h-5.6), (0, -6.5, h-3.5), .35), rod((0, -6.3, h-5.6), (1.3, -6.5, h-6.4), .35)]
    face += [ball(.28).at(2.4*math.sin(a), -6.2, h-5.6+2.4*math.cos(a)) for a in np.linspace(0, 6.28, 13)[:-1]]
    return blend(0, *parts, *face, block(3.4, 1, 12, .2).at(0, -5.1, 11.5))


def hearth(w, h, d, seed, fire=13.0):
    """Chimney breast with a pointed fireplace, mantel, logs and a pot."""
    bricks = brick(seed)

    def lay(x, y, z):
        front = y < -d/2+1.2
        return np.where(front, bricks(x, z), bricks(y+F(3), z))
    body = block(w, d, h, .2).carve(lay, .4).at(0, -d/2, 0)
    body = body-slab(outline(lancet(fire, 9, -1)), 13, .05).at(0, -d, 1.8)
    trim = [band(fire, 9, 0, 2.6, 1.8).at(0, -d-.3, 1.8), plank(w+3.5, 4.4, 2.4, seed).at(0, -d-.6, 27.5)]
    trim += [block(3, 3.6, 5, .4).at(s*(w/2-3), -d-.8, 22.8) for s in (-1, 1)]
    fire_ = [rod((-4.6, -d+3+i*1.5, 2.6+i*.5), (4.6, -d+2.2+i*1.7, 2.9+i*.5), 1.15).rough(.2, .8, seed+i) for i in range(3)]
    goods = [candle(4.6, 1.0, 1).at(-w*.36, -d-.7, 29.6), candle(3, .95, 2).at(-w*.25, -d-.5, 29.6), skull(1.7).rot(z=-12).at(w*.3, -d-.4, 29.6), bottle(4.8).at(w*.12, -d-.5, 29.6)]
    return blend(0, body, *trim, *fire_, *goods)


def balustrade(l, seed, h=11.0):
    holes = [lancet(3.8, 3.2, 1.9)*[1, .9]+[x, 0] for x in np.arange(-l/2+4.2, l/2-3, 5.9)]
    rail = slab(outline([(-l/2, 0), (l/2, 0), (l/2, h-1.4), (-l/2, h-1.4)], holes=holes), 1.9, .25)
    posts = [oak(3.2, h+1.2, seed+i).at(s*(l/2-.6), 0, 0) for i, s in enumerate((-1, 1))]
    knobs = [ball(1.5).at(s*(l/2-.6), 0, h+1.6) for s in (-1, 1)]
    return blend(0, rail, block(l, 3.0, 2.0, .4).at(z=h-1.9), *posts, *knobs)


def bags_on(c, a, b, z, seed, rows=2, turn=0.0):
    """Courses of bags along a line; z may be a function of the distance along it."""
    a, b = np.array(a, float), np.array(b, float)
    n = max(2, int(round(np.linalg.norm(b-a)/11.6)))
    rng = np.random.default_rng(seed)
    ang = math.degrees(math.atan2(*(b-a)[::-1]))
    for r in range(rows):
        for j in range(n-r):
            t = (j+.5+r*.5)/n
            p = a+(b-a)*t
            c.add(bag(12.2, 7.6, 5.2, int(rng.integers(1e6)), rng.random() < .25).rot(x=rng.uniform(-4, 4), y=rng.uniform(-3, 3), z=ang+rng.uniform(-6, 6)).at(*p, (z(t) if callable(z) else z)+r*4.4), k=.15)


def clay(high, step):
    c = Clay((-83, -69, 0), (84, 69, high+.6), step)
    c.brisk = True
    return c


def cap(high):
    """Dead flat top, where the next storey sits."""
    return lambda body: body.trim_by_plane([0, 0, -1], -high)


# --- 91 ---------------------------------------------------------------------

STAIR = dict(x0=15.0, x1=-43.7, y=34.5, n=12)


def build_ground(step=.28):
    c, h = clay(H_FLOOR1, step), H_FLOOR1
    c.add(slabs((-73.6, -61.6), (73.6, 61.6), 911))
    flat = lambda u: np.full_like(u, h+3)
    south, east, north, west = Wall(c, 0, -WY, 0, 0), Wall(c, WX, 0, 90, 0), Wall(c, 0, WY, 180, 0), Wall(c, -WX, 0, -90, 0)
    for i, (w, l) in enumerate(((south, 2*WX), (east, 2*WY), (north, 2*WX), (west, 2*WY))):
        w.put(panel(l, 4.8, flat, masonry(9111+i), plastered(9121+i, masonry(9131+i), .02)))
    # Inside faces, for things that hang on them.
    s_in, e_in, n_in, w_in = Wall(c, 0, -WY+2.4, 180, 0), Wall(c, WX-2.4, 0, -90, 0), Wall(c, 0, WY-2.4, 0, 0), Wall(c, -WX+2.4, 0, 90, 0)

    # Front: door, saint's niche and a shell hole.
    door = (39, 21, 0)
    south.cut(arch(39, 21, 2.2).at(-32, 0, 0))
    for lo, hi, t, y in ((-.2, 2.4, 6.6, -.6), (1.6, 4.6, 4.2, -2.0)):
        south.put(band(39, 21, lo, hi, t, sill=0).at(-32, y, 0))
    south.put(slab(outline([(-3.2, 0), (3.2, 0), (4.4, 9), (-4.4, 9)]), 7.4, .4).rough(.15, 2, 5).at(-32, -1.2, 57.2), skull(2.1).at(-32, -4.6, 59.4))
    for s in (-1, 1):
        south.put(block(6.0, 8.2, 5.6, .5).rough(.25, 2, 7).at(-32+s*22.3, -.6, 0), block(5.6, 7.6, 2.4, .5).at(-32+s*22.1, -.5, 20.4))
    south.put(block(50, 6.2, 1.9, .5).rough(.3, 3, 8).at(-32, -3.0, 0))
    south.cut(slab(outline(lancet(13, 22, 0)), 6, .1).at(14, -3.4, 18))
    south.put(band(13, 22, 0, 2.8, 5.4).at(14, -1.6, 18), slab(outline([(-9, 5), (9, 5), (9, 3.4), (5, 0), (-5, 0), (-9, 3.4)]), 6.2, .3).at(14, -2.4, 13.4),
              saint().scale(1.12).at(14, -2.7, 18.2), [candle(q, .9, i).at(14+x, -4.4, 18.2) for i, (x, q) in enumerate(((-6.4, 4), (6.5, 3), (7.6, 1.8)))])
    south.put(block(23, 2.2, 5.6, .3).rough(.15, 2, 3).at(14, -2.9, 55.6), slab(fitted("ANNO MCMXIV", 19.5, 3.0), 1.3, .05).at(14, -4.0, 56.9))
    south.cut(blast(11.5, 917).at(49, 0, 31))
    scars(south, 918, 9, (-4, 64, 10, 62, -2.6))

    # Sides and back.
    for u in (-24, 24):
        east.cut(arch(14, 15, 19).at(u, 0, 0))
        east.put(band(14, 15, 0, 2.6, 6.4, sill=1).at(u, -.4, 19), block(21, 6.6, 3, .4).rough(.2, 2, u+90).at(u, -.8, 15.8), lattice(14, 15, 920+u).at(u, .6, 19))
        for s in (-1, 1):
            east.put(shutter(7.4, 22, 925+u+s).at(u+s*13.4, -3.0, 18.2))
    for u in (-37, 32):                    # west: u runs towards the front
        west.cut(arch(10.5, 17, 24).at(u, 0, 0))
        west.put(band(10.5, 17, 0, 2.4, 6.4, sill=1).at(u, -.4, 24), block(17, 6.4, 3, .4).rough(.2, 2, u+90).at(u, -.7, 20.8))
        west.put([rod((u+x, 0, 23.5), (u+x, 0, 45.5), .8) for x in (-2.7, 0, 2.7)])
    north.cut(arch(29, 22, 2.2).at(-42, 0, 0))
    north.put(band(29, 22, 0, 3.0, 6.4).at(-42, -.4, 0), block(38, 5.6, 1.9, .5).rough(.3, 3, 9).at(-42, -2.8, 0))
    scars(north, 933, 6, (-20, 62, 12, 62, -2.6))
    scars(east, 934, 5, (-55, 55, 48, 66, -2.6))
    # Chimney breast shows outside as a stepped stack.
    bricks = brick(935)
    for w_, d_, z0, z1 in ((24, 8.0, 0, 30), (20, 6.4, 29, 56), (17, 5.0, 55, h+3)):
        west.put(block(w_, d_*2, z1-z0, .3).carve(lambda x, y, z: np.where(np.abs(x) > w_/2-.6, bricks(y+F(3), z), bricks(x, z)), .4).at(-4, 0, z0))
        if z0:
            west.put(Shape(lambda x, y, z, w_=w_, d_=d_: np.maximum(np.abs(x)-F(w_/2)-(F(3)-z)*F(.7), np.maximum(-y-F(d_)-(F(3)-z)*F(.55), y)), [-w_/2-2, -d_-2, 0], [w_/2+2, 0, 3]).at(-4, 0, z0))
    c.cut(block(30, 30, 90, .1).at(-WX+2.4+15, 4, FLOOR_T+.1) & Shape(lambda x, y, z: F(-WX+2.6)-x, [-70, -30, 0], [70, 30, 90]))

    # String course with dentils carries the storey above.
    for w, l in ((south, 2*WX), (north, 2*WX), (east, 2*WY), (west, 2*WY)):
        w.put(Shape(lambda x, y, z, l=l: np.maximum(np.abs(x)-F(l/2), np.maximum(np.maximum(-y-F(2.4)-np.clip(z-F(69.5), 0, 1.7), y), F(69)-z))-F(.12)*noise(x, y, z, 2.5, 2, 6), [-l/2, -4.4, 69], [l/2, 0, h+1]))
        w.put([block(2.3, 1.7, 3.0, .25).at(u, -3.1, 67.6) for u in np.arange(-l/2+9, l/2-7, 5.4) if not (w is west and abs(u+4) < 11)])
    for i, (x, y) in enumerate(MAGS_F1_F2):
        c.add(pier(10.2, h+1, 940+i).at(x, y, 0))

    # Stair up the back wall; the top tread meets the deck above.
    s = STAIR
    run, rise = (s["x0"]-s["x1"])/(s["n"]-1), H_FLOOR1/s["n"]
    ny, my = s["y"], (s["y"]+57.4)/2

    def flight(x, y, z):
        k = np.clip(np.floor((F(s["x0"])-x)/F(run))+1, 0, s["n"]-1)
        face = F(ny+.7)+F(.35)*(np.abs(np.mod(x+F(400), F(5.6))-F(.2)) < .3)+F(.14)*np.maximum(noise(x, y, z*F(.08), .6, 2, 950), 0)
        return np.maximum(np.maximum(z-F(FLOOR_T-.9)-k*F(rise), np.maximum(F(s["x1"])-x, x-F(s["x0"]))), np.maximum(face-y, y-F(58.6)))
    c.add(Shape(flight, [s["x1"], ny, 1], [s["x0"], 58.6, h]))
    c.cut(slab(outline(lancet(19, 20, 0)), 26, .1).at(-32, ny+9, FLOOR_T+.1))
    c.add(band(19, 20, 0, 2.2, 1.8).at(-32, ny+.5, FLOOR_T-.3))
    for i in range(1, s["n"]):
        x, z = s["x0"]-run*(i-.5), FLOOR_T+rise*i
        c.add(plank(57.2-ny+.6, run+.9, 1.7, 960+i).rot(z=90).at(x+.3, my-.2, z-1.7))
    rail_y = ny+1.4
    posts = [(s["x0"]-run*(i-.5), FLOOR_T+rise*i) for i in range(1, s["n"])]
    c.add([rod((x, rail_y, z-1), (x, rail_y, z+9.6), .85) for x, z in posts[1:]], rod((posts[0][0], rail_y, posts[0][1]+9.8), (posts[-1][0], rail_y, posts[-1][1]+9.8), 1.25))
    c.add(oak(3.8, 21.5, 970).at(s["x0"]-1.6, rail_y, 2), ball(2.1).at(s["x0"]-1.6, rail_y, 24.4))
    c.add(barrel(4.6, 12.5).at(-35, 47.5, FLOOR_T-.2), barrel(3.8, 10).at(-26.6, 49, FLOOR_T-.2))

    # The room: hearth, dresser, stores, and what came through the wall.
    w_in.put(hearth(25, h+1, 8.6, 975).at(4, .2, FLOOR_T-.4))
    c.add(slabs((-61, -11), (-54.5, 19), 976).at(0, 0, .9))
    e_in.put(dresser(23, 14, 977).at(0, .3, FLOOR_T-.3), poster(9, 12, 978).at(0, -.5, 36))
    e_in.put(crate(13, 8, 8, 979).at(-47, -4.4, FLOOR_T-.2), crate(10, 7, 6, 980).rot(z=9).at(-47.5, -4.2, FLOOR_T+8.2))
    s_in.put([rifle(24, 0).rot(x=-6, y=a).at(u, -4.4, FLOOR_T) for u, a in ((4, 3), (9, 6))], lantern().at(0, -3.9, 48), [q.at(-19, -.8, 32) for q in shelf(19, 981, "bbtmc")])
    n_in.put(lantern().at(23, -3.9, 47), bucket(2.9, 6).at(63, -4.4, FLOOR_T))
    w_in.put(shovel(25).rot(x=-7, y=4).at(-21, -4.3, FLOOR_T), pick(23).rot(x=-6, y=-4).at(-14, -3.6, FLOOR_T))
    c.add(heap(50, -48, 13, 9.5, 6.5, FLOOR_T, 985), heap(50, -63.5, 11, 3.6, 4.2, 0, 1005))
    c.add(plank(27, 4.2, 2.6, 986).rot(z=62, y=-13).at(41, -41, 6.4), rat().rot(z=200).at(28, -53, FLOOR_T))
    # One leaf of the front door still hangs.
    leaf = lancet(39, 21, 0)
    half = outline(np.vstack([leaf[leaf[:, 0] <= .01], [[0, 0]]]))
    boarded = slab(half, 2.6, .2).carve(lambda x, y, z: -F(.5)*(np.abs(np.mod(x+F(60), F(4.8))-F(.2)) < .26)-F(.24)*np.maximum(noise(x, y, z*F(.08), .6, 2, 987), 0), .3)
    leafs = blend(0, boarded, *[block(16, 3.7, 2.2, .3).at(-10.5, 0, z) for z in (7, 27)], *[ball(.6).at(-17+4.2*i, q*1.8, z+1.1) for i in range(4) for z in (7, 27) for q in (-1, 1)], ring(1.7, .45).rot(x=90).at(-3, -1.7, 19))
    c.add(leafs.at(19.5, 0, 0).rot(z=82).at(-51.0, -57, FLOOR_T-.3))
    # Bags banked under the east windows.
    bags_on(c, (78.2, -41), (78.2, -7), -.8, 990, 3)
    bags_on(c, (78.2, 12), (78.2, 36), -.8, 991, 2)

    def fit(body):
        body = cap(h)(body)
        for x, y in MAGS_F1_F2:
            body = body-magnet_pocket_top(x, y, h)
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 360_000, fit


# --- 92 ---------------------------------------------------------------------

def build_second(step=.27):
    c, h = clay(H_FLOOR2, step), H_FLOOR2
    s = STAIR
    well = (s["x1"], 5.0, s["y"], 57.6)
    plan = lambda x, y, rag: np.maximum(np.maximum(np.abs(x)-F(73.6), np.abs(y)-F(61.6)), -np.maximum(np.maximum(F(well[0])-x, x-F(well[1])), np.maximum(F(well[2])-y, y-F(well[3]))))
    c.add(deck(plan, (-73.6, -61.6, 73.6, 61.6), 921))
    south, east, north, west = Wall(c, 0, -WY, 0, 0), Wall(c, WX, 0, 90, 0), Wall(c, 0, WY, 180, 0), Wall(c, -WX, 0, -90, 0)
    top = h+3
    whole = lambda u: np.full_like(u, top)
    front = profile([(-72, top), (-9, top), (-6.5, 57), (0, 46), (6, 29), (13, 18), (26, 14), (42, 16), (54, 14), (64, 20), (72, 21)], 9201, 2.4)
    side = profile([(-60, 21), (-50, 16), (-40, 18), (-27, 20), (-19, 37), (-13, 52), (-10, top), (60, top)], 9202, 2.4)

    def members(studs, braces, l, rails=(4.5, 41, 69.5)):
        return [(u, 0, u, top, 5.2) for u in studs]+[(-l/2, z, l/2, z, 4.6) for z in rails]+[(a, b, p, q, 4.4) for a, b, p, q in braces]
    faces = [
        (south, 2*WX, front, members([-51, -25, -12, 14, 40], [(-68, 7, -51, 38), (-25, 38, -12, 7), (-51, 44, -66, 68), (14, 5, 34, 30)], 2*WX), 921),
        (east, 2*WY, side, members([-34, -6, 18, 40], [(18, 7, -4, 38), (40, 7, 56, 38), (18, 44, -4, 68)], 2*WY), 923),
        (north, 2*WX, whole, members([-48, -22, 6, 34, 52], [(-68, 7, -48, 38), (-22, 44, 4, 68), (6, 68, 34, 44), (52, 38, 68, 7)], 2*WX), 925),
        (west, 2*WY, whole, members([-42, -20, 12, 40], [(-56, 7, -42, 38), (12, 7, 40, 38), (40, 44, 56, 68)], 2*WY), 927)]
    for w, l, t, seg, seed in faces:
        w.put(panel(l, 3.2, t, frame(seg, seed), frame(seg, seed+50)))
        pegs = [(a, z) for a, b, p, q, _ in seg if a == p for z in (4.5, 41)]
        w.put([ball(.75).at(a+q, y, z+q) for a, z in pegs for q in (-1.1, 1.1) for y in (-2.5, 2.5) if z+3 < float(t(np.float32([a]))[0])])
    for w, u, wd, sp, z, seed in ((south, -38, 15, 16, 17, 1), (east, 29, 13, 16, 17, 2), (north, 20, 14, 16, 17, 3), (north, -8, 14, 16, 17, 4), (west, 26, 13, 16, 17, 5), (west, -31, 11, 16, 17, 7)):
        w.cut(arch(wd, sp, z).at(u, 0, 0))
        w.put(band(wd, sp, 0, 2.4, 5.8, sill=1).carve(lambda x, y, z: -F(.2)*np.maximum(noise(x, y, z*F(.15), .6, 2, 3), 0), .3).at(u, 0, z), block(wd+7, 7.0, 2.6, .4).rough(.15, 2, seed).at(u, 0, z-2.6), lattice(wd, sp, 930+seed, gone=.05 if seed % 2 else .3).at(u, 0, z))
    south.put(shutter(7.4, 22, 935).at(-38-13.4, -2.9, 16.4))
    south.put(shutter(7.4, 22, 936).rot(y=9).at(-38+14.2, -3.1, 15.4))
    scars(south, 937, 6, (-66, -14, 8, 66, -2.2))
    # Corner posts and the two posts that carry the attic's inner magnets.
    for i, (x, y) in enumerate(MAGS_F1_F2):
        tall = 23.5 if (x > 0 and y < 0) else h+1
        c.add(oak(10.2, tall, 940+i).at(x, y, 0), strap(10.2, 8, i).at(x, y, 0))
        if tall > 40:
            c.add(strap(10.2, 58, i).at(x, y, 0))
    for i, (x, y) in enumerate(((-12, -WY), (WX, -6))):
        c.add(oak(9.6, h+1, 945+i).at(x, y, 0), strap(9.6, 60).at(x, y, 0))
    # Stack carries on up the gable.
    bricks = brick(947)
    west.put(block(17, 10, h+3, .3).carve(lambda x, y, z: np.where(np.abs(x) > 7.9, bricks(y+F(3), z), bricks(x, z)), .4).at(-4, 0, 0))
    c.cut(block(30, 30, 90, .1).at(-WX+1.8+15, 4, FLOOR_T+.1) & Shape(lambda x, y, z: F(-WX+2.0)-x, [-70, -30, 0], [70, 30, 90]))
    s_in, e_in, n_in, w_in = Wall(c, 0, -WY+1.7, 180, 0), Wall(c, WX-1.7, 0, -90, 0), Wall(c, 0, WY-1.7, 0, 0), Wall(c, -WX+1.7, 0, 90, 0)
    w_in.put(hearth(21, h+1, 7.6, 948, 10).at(4, .2, FLOOR_T-.4))
    # Rails round the stairwell, open at the head of the stairs.
    c.add(balustrade(well[1]-well[0]+2, 950).at((well[0]+well[1])/2+1, well[2]-1.9, FLOOR_T-.3), balustrade(24, 953).rot(z=90).at(well[1]+1.9, 46, FLOOR_T-.3))
    # Ladder to the attic hatch.
    w_in.put([q.rot(x=-1.6).at(-22, -4.2, FLOOR_T-.4) for q in ladder(71, 13.5, seed=92)])
    w_in.put([block(3, 5, 3, .4).at(-22+s_*6.7, -2.4, 62) for s_ in (-1, 1)])
    # Furniture against the walls, floor left clear.
    n_in.put(bookcase(21, 38, 955).at(36, .3, FLOOR_T-.3), clock(35, 956).at(56, .3, FLOOR_T-.3))
    e_in.put(bed(36, 18, 957).at(-32, 0, FLOOR_T-.3))
    s_in.put(dresser(20, 13, 958).at(60-1, .3, FLOOR_T-.3), poster(8, 11, 959).at(62, -1.2, 32), lantern().at(25, -4.4, 48))
    e_in.put(crate(11, 7, 7, 960).at(-6, -4.0, FLOOR_T-.2))
    # Gun position in the ruined corner.
    bags_on(c, (12, -WY+.6), (65, -WY+.6), 14.2, 961, 2)
    bags_on(c, (WX-.6, -52), (WX-.6, -24), 15.4, 962, 2)
    c.add(heap(58, -46, 12, 9.5, 6, FLOOR_T, 963), crate(12, 7, 6.5, 964).rot(z=-24).at(34, -47, FLOOR_T-.2), helmet(3.0).rot(z=20, x=6).at(34, -47, FLOOR_T+6.8))
    c.add(plank(30, 4.6, 3, 965).rot(z=-52, y=-14).at(47, -38, 6.4), [lathe([(.6, 0), (.6, 2.8), (.42, 3.2), (.42, 3.8), (0, 3.8)]).rot(y=90, z=a).at(x, y, FLOOR_T+.5) for x, y, a in ((22, -48, 20), (25, -51, 100), (19, -52, 160), (27, -46, 60), (16, -47, 215))])

    def fit(body):
        body = cap(h)(body)
        for x, y in MAGS_F1_F2:
            body = body-magnet_pocket_bottom(x, y)
        for x, y in MAGS_F2_F3:
            body = body-magnet_pocket_top(x, y, h)
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 320_000, fit


# --- 93 ---------------------------------------------------------------------

def slates(seed, row=6.4, wide=7.6):
    """Relief at (x, distance up the slope): lapped slates, some slipped, some gone."""
    def h(x, s):
        def course(k):
            u = x/F(wide)+F(.5)*np.mod(k, 2)+F(.08)*np.sin(k*F(9))
            j = np.floor(u)
            a, b = dice(j, k, seed), dice(j, k, seed+4)
            v = s/F(row)-k+F(.12)*b+F(.35)*(b < .05)      # 0 at the butt, 1 at the next course
            side = np.minimum(u-j, 1-(u-j))*F(wide)
            r = F(1.15)-F(.95)*v+F(.35)*(a-F(.5))+F(.1)*noise(x, s, j, 1.6, 2, seed)
            chip = (side+v*F(row) < F(2.6)*dice(j, k, seed+7))
            gone = (a < .07) | (side < .26) | chip
            return np.where(gone | (v < 0), F(-9), r)
        k = np.floor(s/F(row))
        batten = F(-.55)+F(.45)*(np.abs(np.mod(s, F(row))-F(3.2)) < .8)
        return np.maximum(np.maximum(course(k), course(k-1)), batten)
    return h


def pitch(sides, edge, seed, x0, x1):
    """Slated roof slope or slopes; edge(x, s) is negative where roof survives."""
    tiles, cos = slates(seed), F(math.cos(math.radians(52)))

    def fn(x, y, z):
        a = np.abs(y)
        up = (z-F(FLOOR_T)-(F(EAVE)-a)*F(SLOPE))*cos
        s = (F(EAVE)-a)/cos+F(20)
        rib = F(.9)*(np.abs(np.mod(x+F(200), F(11))-F(5.5)) < 1.3)
        d = np.maximum((up-np.where(z < 2.2, F(.7), tiles(x, s)))*F(.75), -up-F(2.9)-rib)
        d = np.maximum(d, np.maximum(edge(x, s-F(20)), np.maximum(F(x0)-x, x-F(x1))))
        return d if sides == 2 else np.maximum(d, -y)
    return Shape(fn, [x0, -EAVE-3 if sides == 2 else 0, 0], [x1, EAVE+3, 84])


def build_attic(step=.29):
    c = clay(113, step)
    hatch = (-68.0, -47.5, -33.0, -11.0)

    def plan(x, y, rag):
        whole = np.maximum(np.abs(x)-F(73.6), np.abs(y)-F(61.6))
        hole = np.maximum(np.maximum(F(hatch[0])-x, x-F(hatch[1])), np.maximum(F(hatch[2])-y, y-F(hatch[3])))
        gone = np.maximum(F(-5)+rag*F(1.2)-x, y+F(22.5))
        return np.maximum(whole, -np.minimum(hole, gone))
    c.add(deck(plan, (-73.6, -61.6, 73.6, 61.6), 931))
    rng = np.random.default_rng(932)
    for i, x in enumerate(np.arange(6, 66, 9.5)):         # joists, snapped off
        l = rng.uniform(5, 11)
        c.add(Shape(lambda p, q, r, l=l, i=i: np.maximum(np.maximum(np.abs(p)-F(1.7), F(-l)-q+F(1.4)*noise(p*F(2), F(i), r, 1.2, 2, 3)), np.maximum(q-F(3), r-F(FLOOR_T-.25))), [-1.7, -l-1.6, -1], [1.7, 3, 2.4]).at(x, -22.5, 0))
    row = lambda s: np.floor(s/F(6.4))
    left_edge = lambda x, s: x+F(21)+F(.13)*s-F(5.5)*(dice(row(s), F(1), 3)-F(.4))-F(.8)*noise(x, s, F(0), 2, 2, 4)
    right_edge = lambda x, s: F(24)+F(.11)*s+F(5.5)*(dice(row(s), F(2), 5)-F(.4))+F(.8)*noise(x, s, F(3), 2, 2, 6)-x
    c.add(pitch(2, left_edge, 933, -73.5, -14), pitch(1, right_edge, 934, 16, 73.5))
    peak = FLOOR_T+EAVE*SLOPE
    # Ridge tiles.
    for x in list(np.arange(-56, -34, 7.4))+list(np.arange(44, 70, 7.4)):
        c.add(blend(.1, rod((x, 0, peak-.6), (x+7, 0, peak-.6), 2.5), ring(2.6, .5).rot(y=90).at(x+.6, 0, peak-.6)).rough(.12, 1.5, int(x+99)))
    # Bare rafters.
    along = np.array([0, -1, SLOPE])
    for x, l, side in ((-15.5, 61, 1), (-4.5, 47, 1), (7, 30, 1), (18.5, 56, 1), (-13.5, 23, -1)):
        d = along*[1, side, 1]
        c.add(beam(l, 3.4, 3.4, int(x+950)).along(d).at(x, side*(WY-1.4), 1.2))
    # Gables.
    west, east, north = Wall(c, -WX, 0, -90, 0), Wall(c, WX, 0, 90, 0), Wall(c, 0, WY, 180, 0)
    roofline = lambda u: F(FLOOR_T+1.4)+(F(EAVE)-np.abs(u))*F(SLOPE)
    west.put(panel(2*WY, 4.8, roofline, masonry(9301), plastered(9302, masonry(9303), .02)))
    broken = profile([(-12, 9), (-7, 15), (-4, 34), (-2, 50), (-1, peak+3), (62, peak+3)], 9304, 2.0)
    east.put(panel(2*WY, 4.8, lambda u: np.minimum(roofline(u), np.where(u < -9.5, F(-5), broken(u))), masonry(9305), plastered(9306, masonry(9307), .02)))
    for w, u, wd, z in ((west, 26, 10, 12), (west, -26, 10, 12), (east, 21, 13, 13)):
        w.cut(arch(wd, 13, z).at(u, 0, 0))
        w.put(band(wd, 13, 0, 2.4, 6.4, sill=1).at(u, -.4, z), block(wd+6.4, 6.4, 2.8, .4).rough(.2, 2, u+70).at(u, -.7, z-2.8), lattice(wd, 13, 940+u, gone=.1).at(u, .4, z))
    scars(east, 945, 4, (6, 40, 10, 40, -2.6))
    knee = profile([(-26, 15), (-14, 19), (-4, 12), (6, 16), (18, 12), (26, 17)], 9308, 2.2)
    north.put(panel(52, 4.8, knee, masonry(9309), masonry(9310)))
    for i, (x, y) in enumerate(((-WX, -WY), (-WX, WY), (WX, WY))):
        c.add(pier(10.2, 13.8, 950+i).at(x, y, 0))
        c.add(Shape(lambda p, q, r: np.maximum(np.maximum(np.abs(p), np.abs(q))+r*F(.8)-F(6.0), -r), [-6, -6, 0], [6, 6, 7]).rough(.15, 2, i).at(x, y, 13.6))
    c.add(oak(10, 9, 955).at(-12, -WY, 0), oak(10, 9, 956).at(WX, -6, 0))
    # Stack through the ridge, with pots.
    bricks = brick(957)
    lay = lambda half: lambda x, y, z: np.where(np.abs(x) > half-.6, bricks(y+F(3), z), bricks(x, z))
    c.add(block(16, 17, 60, .3).carve(lambda x, y, z: np.where(np.abs(y) > 7.9, bricks(x+F(3), z), bricks(y, z)), .4).at(-66.5, 4, 0))
    c.add(block(13.5, 16, 40, .3).carve(lambda x, y, z: np.where(np.abs(y) > 7.4, bricks(x+F(3), z), bricks(y, z)), .4).at(-66, 4, 58.8))
    for z, g in ((90.6, 1.0), (93.0, 1.9), (95.6, 1.0)):
        c.add(block(13.5+2*g, 16+2*g, 2.8, .4).rough(.18, 1.6, int(z)).at(-66, 4, z))
    for y, l in ((0, 9), (8, 6.6)):
        c.add(lathe([(2.9, 0), (2.9, 1.2), (2.3, 1.9), (2.0, l-1.6), (2.7, l-1), (2.7, l), (1.7, l), (1.5, l-3), (0, l-3)]).rough(.1, 1.2, l).at(-66, y, 97.6))
    # Patriarchal cross on the east gable.
    c.add(block(7.4, 7.4, 8, .5).rough(.25, 2, 5).at(WX, 2.6, peak-3.4), block(5.4, 5.4, 3, .5).at(WX, 2.6, peak+4.2))
    arms = outline([(-1.5, 0), (1.5, 0), (1.5, 6.5), (6.6, 11.6), (6.6, 14), (1.5, 14), (1.5, 14.8), (4.4, 17.7), (4.4, 19.8), (1.5, 19.8), (1.5, 23.5), (-1.5, 23.5), (-1.5, 19.8), (-4.4, 19.8), (-4.4, 17.7), (-1.5, 14.8), (-1.5, 14), (-6.6, 14), (-6.6, 11.6), (-1.5, 6.5)])
    c.add(slab(arms, 3.2, .4).rot(z=90).at(WX, 2.6, peak+6.6))
    # Hatch curb, sniper's nest and what the family left.
    for x0, y0, l, a in ((-57.7, hatch[3]+1.4, 24, 0), (hatch[1]+1.4, -22, 22, 90)):
        c.add(plank(l, 2.6, 3.4, int(l+a)).rot(z=a).at(x0, y0, FLOOR_T-.3))
    bags_on(c, (20, -18.4), (66, -18.4), FLOOR_T-.3, 960, 2)
    bags_on(c, (-14, -52), (-9.6, -29), FLOOR_T-.3, 961, 2)
    n_in = Wall(c, 0, WY-2.4, 0, 0)
    c.add(crate(14, 9, 8, 962).rot(z=4).at(5, 46, FLOOR_T-.2), crate(10, 7, 6, 963).rot(z=-12).at(5, 46, FLOOR_T+8.2), crate(12, 8, 7.5, 964).rot(z=84).at(-24, 43, FLOOR_T-.2))
    c.add(barrel(4.4, 11.5).at(27, 46, FLOOR_T-.2), skull(1.8).rot(z=-20).at(-24, 43, FLOOR_T+7.9))
    c.add(heap(56, 38, 9, 7, 4.5, FLOOR_T, 965), [lathe([(.6, 0), (.6, 2.8), (.42, 3.2), (.42, 3.8), (0, 3.8)]).rot(y=90, z=a).at(x, y, FLOOR_T+.5) for x, y, a in ((30, -11.5, 20), (36, -12, 100), (25, -11, 160), (42, -11.5, 60))])
    c.add(bag(20, 11, 4.4, 966).rot(z=88).at(-38, 32, FLOOR_T-.3), bag(8, 6, 3.6, 967).at(-38, 40, FLOOR_T+2.6))

    def fit(body):
        for x, y in MAGS_F2_F3:
            body = body-magnet_pocket_bottom(x, y)
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 300_000, fit


TOWNHOUSE = [
    ("91_townhouse_ground_floor.stl", build_ground),
    ("92_townhouse_second_floor.stl", build_second),
    ("93_townhouse_attic_roof.stl", build_attic),
]


def compact(path):
    """Round the facet normals, which slicers work out again. The points are left alone.
    The file is the same size but zips about a third smaller."""
    with open(path, "rb") as f:
        head, raw = f.read(84), f.read()
    facets = np.frombuffer(raw, np.dtype([("n", "<f4", 3), ("v", "<f4", 9), ("a", "<u2")])).copy()
    facets["n"] = np.round(facets["n"]*16)/16+0
    with open(path, "wb") as f:
        f.write(head+facets.tobytes())


def make(fname, build):
    start = time.time()
    body, triangles, fit = build()
    body.finish()
    body.add(getattr(body, "last", []))   # screens for openings cut after corbelling
    solid = body.solid(triangles)
    loose = [i for i in body.islands() if i[2] > 0]
    if loose:
        print(f"[!!] {fname}: starts in mid-air at {loose}")
    side = {"132": 18.28, "133": 20.78}.get(fname[:3])     # the doors push into an opening
    info = export_stl(fit(solid).trim_by_plane([0, 0, 1], 0), fname, side=side)
    compact(info["path"])
    print(f"[OK] {fname} {info['triangles']:,} tris | WT={info['watertight']} | {info['dims_mm']} | within {body.tolerance:.3f} mm | {time.time()-start:.0f}s", flush=True)


if __name__ == "__main__":
    for name, build in TOWNHOUSE:
        if len(sys.argv) < 2 or name.split("_")[0] in sys.argv[1:]:
            make(name, build)
