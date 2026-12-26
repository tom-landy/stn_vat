#!/usr/bin/env python3
"""Blackbell Junction (69-74), sculpted: a shelled brick-and-iron railway yard.

Footprints and the lanes for bases are those of the first version. Openings are round or
segmental, as railway builders made them. A round head runs to 52 degrees from vertical and
closes on a short flat behind its keystone; wide windows are carried by their glazing bars.
Each building is sculpted once and saved twice, with its floor and trimmed level above it.
Millimetres. Walls are modelled facing -y and turned into place.
"""
import math
import os
import sys
import time
import zipfile

import manifold3d as md
import numpy as np

from deep_cut import bag, barrel, beam, bucket, crate, fitted, helmet, ladder, lantern, poster, rat, shovel, sign
from generate_trench_kit import OUT_DIR, export_stl
from iron_knell import plank, stone
from iron_knell_warband import rifle
from sculpt import F, Clay, Shape, ball, blend, block, lathe, noise, outline, ring, rod, slab, smoothstep
from street_sculpt import House, flat
from townhouse import FLOOR_T
from townhouse_sculpt import (bags_on, blast, brick, compact, dice, heap, masonry, oak, panel, pier, plastered, profile, scars, slabs,
                              timbered)

ZF = FLOOR_T-.3
PEAK = .5                   # rise of a round head across its closing flat
LEVEL = 3.3                 # floorless copies are cut here, just above the paving
FLOORLESS = os.path.join(OUT_DIR, "floorless")


# --- outlines ---------------------------------------------------------------

def round_head(w, spring, bottom=0.0, lean=51.8):
    """Round arch, eased near the crown so that it prints without supports."""
    r, a = w/2, math.radians(lean)
    t = np.linspace(0, a, 20)
    side = np.column_stack([r*np.cos(t), spring+r*np.sin(t)])
    flat_ = min(side[-1, 0], max(1.8, min(4.5, r*.3)))     # slicers call a flat over 12 mm a cantilever
    side = np.vstack([side, [flat_, side[-1, 1]+(side[-1, 0]-flat_)/math.tan(a)]])
    # A hint of a point, so that each half always grows from its own side.
    return np.vstack([[-r, bottom], [r, bottom], side, [0, side[-1, 1]+PEAK], (side*[-1, 1])[::-1]])


def segmental(w, spring, bottom=0.0, rise=.15):
    x = np.linspace(w/2, -w/2, 17)
    return np.vstack([[-w/2, bottom], [w/2, bottom], np.column_stack([x, spring+w*rise*(1-(2*x/w)**2)])])


def oblong(w, h, bottom=0.0, r=1.6):
    """Carriage window: square with rounded corners."""
    t = np.linspace(0, np.pi/2, 7)
    c = np.column_stack([np.cos(t), np.sin(t)])*r
    q = [(c*[sx, sz]+[sx*(w/2-r), bottom+(h-r if sz > 0 else r)])[::sx*sz] for sx, sz in ((1, 1), (-1, 1), (-1, -1), (1, -1))]
    return np.vstack(q)


def disc(r, z=0.0, n=48):
    t = np.linspace(0, 2*np.pi, n, endpoint=False)
    return np.column_stack([r*np.cos(t), z+r*np.sin(t)])


def crown(shape, w, spring):
    return float(shape(w, spring)[:, 1].max())-(PEAK if shape is round_head else 0)


# --- openings ---------------------------------------------------------------

def hole(shape, w, spring, z, depth=15.0):
    return slab(outline(shape(w, spring)), depth, .05).at(0, 0, z)


def surround(shape, w, spring, wide, thick, sill=0.0, lo=0.0, joint=3.0, deep=.45, soft=.25):
    """Moulding round an opening, jointed like brick or cut stone."""
    ring_ = outline(shape(w+2*(lo+wide), spring, -sill), holes=[shape(w+2*lo, spring, -9)])
    r = w/2+lo+wide/2

    def cut(x, y, z):
        up = z-F(spring)
        t = np.where(up > 0, np.arctan2(up, np.abs(x))*F(r), up)/F(joint)
        return -F(deep)*(np.abs(t-np.floor(t)-F(.5)) > .5-.22/joint)-F(.14)*np.maximum(noise(x, y, z, 1.3, 2, 4), 0)
    return slab(ring_, thick, soft).carve(cut, .3)


def keystone(z, h=8.0, w=5.0, thick=8.0):
    return slab(outline([(-w*.36, 0), (w*.36, 0), (w*.55, h), (-w*.55, h)]), thick, .35).rough(.14, 2, 5).at(0, 0, z)


def glazing(shape, w, spring, seed, nx=3, pitch=6.0, gone=.2, blind=.12, bar=.6):
    """Iron window. Uprights are whole and carry the head; cross bars and panes are partly lost."""
    opening = outline(shape(w+.8, spring, -.5))
    px = w/nx

    def fn(x, y, z):
        i, k = np.floor(x/F(px)+F(nx/2)), np.floor(z/F(pitch))
        u = np.abs(x-F(px)*np.round(x/F(px)+F(nx/2))+F(px*nx/2)*0)
        a = x/F(px)+F(nx/2)
        up = np.abs(a-np.round(a))*F(px)-F(bar)
        b = z/F(pitch)
        row = np.round(b)
        across = np.abs(b-row)*F(pitch)-F(bar)
        across = np.where((dice(i, row, seed) < gone) & (row > 0), F(3), across)
        pane = np.where(dice(i, k, seed+5) < blind, np.abs(y-F(.1))-F(.45), F(3))
        d = np.minimum(np.maximum(np.minimum(up, across), np.abs(y)-F(.8)), pane)
        return np.maximum(d, opening(x, z))*F(.9)
    top = crown(shape, w, spring)
    return Shape(fn, [-w/2-.4, -.9, -.5], [w/2+.4, .9, top+.5])


def fan(w, spring, seed, hub=5.5):
    """Sunburst light that fills a round head above its transom."""
    opening = outline(round_head(w+.8, 0, -.4))
    r = w/2

    def fn(x, y, z):
        q, t = np.hypot(x, z), np.arctan2(z, np.abs(x))
        n = np.radians(F(90/4))
        spoke = np.abs(np.sin(t-n*np.maximum(np.round(t/n), F(2))))*q-F(.7)
        rim = np.minimum(q-F(hub), np.abs(q-F(r*.62))-F(.65))
        rim = np.where((q > r*.5) & (t < .8), F(3), rim)
        return np.maximum(np.maximum(np.minimum(spoke, rim), np.abs(y)-F(.9)), np.maximum(opening(x, z), -z))*F(.9)
    return Shape(fn, [-r-.4, -1, 0], [r+.4, 1, r*1.3]).at(0, 0, spring)


def spandrel(reach, drop, thick=2.6, eyes=True):
    """Cast bracket: right angle at the origin, arm along +x, leg down -z. Its open side leans 45 degrees."""
    holes = []
    if eyes:
        s = min(reach, drop)
        holes = [disc(s*.17)+[s*.27, -s*.27]]
    pts = [(-.5, .4), (reach, .4), (reach, -1.6)]
    a = np.linspace(0, 1, 9)
    pts += [(reach*(1-t)+1.8*t+1.1*math.sin(math.pi*t)*0, -1.6-(drop-1.6)*t) for t in a]
    return slab(outline(pts+[(-.5, -drop)], holes=holes), thick, .3)


# --- iron -------------------------------------------------------------------

def dome(a, b, r=.72, high=.62):
    """Round rivet head in relief, a and b mm from its centre."""
    return F(high)*np.sqrt(np.maximum(F(1)-(a*a+b*b)/F(r*r), 0))


def rivet(x, y, z, r=.62):
    return ball(r).at(x, y, z)


def badge(r=9.0, wing=20.0):
    """The railway's winged wheel, cast in one plate."""
    parts = [ring(r-1.2, 1.2).rot(x=90), ball(2.6, 1.8, 2.6)]
    parts += [rod((0, -.2, 0), ((r-1)*math.sin(a), -.2, (r-1)*math.cos(a)), .75) for a in np.linspace(0, 2*np.pi, 8, endpoint=False)]
    for s in (-1, 1):
        for i in range(4):
            parts.append(rod((s*(r-.6), -.1, 2.6-i*2.5), (s*(wing-i*3.2), -.1, 6.4-i*3.1), 1.35, .7))
    return blend(.15, *parts, slab(outline(disc(r)), 1.4, .2))


def dial(r, hour=10, minute=10, seed=0):
    """Station clock, stopped. Face in x-z, looking towards -y."""
    parts = [slab(outline(disc(r)), 3.0, .3), ring(r-.6, 1.5).rot(x=90).at(0, -1.4, 0), ring(r*.62, .4).rot(x=90).at(0, -1.45, 0)]
    for i in range(12):
        a = math.radians(30*i)
        l = r*(.2 if i % 3 else .27)
        parts.append(block(1.7 if i % 3 == 0 else 1.05, 1.3, l, .15).at(0, -1.7, r*.88-l).rot(y=30*i))
    for a, l, w in ((30*hour+minute/2, .5, 1.9), (6*minute, .74, 1.35)):
        parts.append(slab(outline([(-w*.5, -r*.12), (w*.5, -r*.12), (w*.72, r*l*.75), (0, r*l), (-w*.72, r*l*.75)]), 1.5, .2).at(0, -2.4, 0).rot(y=a))
    return blend(0, *parts, ball(1.7, 1.3, 1.7).at(0, -2.8, 0))


def column(high, r=2.7, seed=0):
    """Cast-iron column with a plain base and a bell capital."""
    p = [(r*1.9, 0), (r*1.9, 2.4), (r*1.5, 3.2), (r*1.5, 7), (r*1.15, 8), (r, 9), (r*.86, high-9), (r*1.2, high-8), (r*1.2, high-7), (r*.95, high-6.4), (r*1.7, high-1.6), (r*1.7, high)]
    return lathe(p)


# --- skins ------------------------------------------------------------------

def stock(seed, plinth=11.0, bands=(), sooty=True):
    """Brick over a cut-stone plinth, laced with flat stone bands."""
    b, s = brick(seed), masonry(seed+1, 5.4, 12.5)

    def h(u, z):
        r = b(u, z)
        r = r-F(.75)*smoothstep(.52, .62, noise(u, z, F(seed), 5.5, 2, seed+3)) if sooty else r
        for v in bands:
            joint = np.abs(np.mod(u+F(v), F(13))-F(6.5)) > 6.25
            r = np.where(np.abs(z-F(v)) < 1.7, F(.65)-F(.5)*joint+F(.12)*noise(u, z, F(1), 1.7, 2, seed), r)
        return np.where(z < plinth, s(u, z)*F(.9)+F(.75), r)
    return h


def cornice(l, z, proud=2.6, teeth=True):
    """Moulded course with brick teeth under it."""
    body = Shape(lambda x, y, r: np.maximum(np.abs(x)-F(l/2), np.maximum(np.maximum(-y-F(proud-1.3)-np.clip(r-F(z+.4), 0, 1.6), y-F(1)), np.maximum(F(z)-r, r-F(z+4.4))))-F(.1)*noise(x, y, r, 2.5, 2, 6), [-l/2, -proud-.6, z], [l/2, 1, z+4.6])
    return [body]+([block(2.4, 2.2, 3.4, .2).at(u, -.9, z-2.6) for u in np.arange(-l/2+3, l/2-2, 4.9)] if teeth else [])


# --- furniture, back on y = 0, facing -y ------------------------------------

def bench(l=30.0, seed=0):
    """Slatted station bench on cast ends."""
    parts = []
    for i in range(3):
        parts.append(timbered(l, 2.9, 1.8, seed+i, .3).at(0, -1.4-3.1*i, 8.4))
    for i in range(3):
        parts.append(timbered(l, 1.7, 2.9, seed+4+i, .3).at(0, -.2, 11.4+3.6*i))
    side = outline([(-10.4, 0), (-7.9, 0), (-6.8, 5.4), (-3.2, 5.4), (-2.2, 0), (0, 0), (0, 21), (-1.9, 21), (-2.1, 9.6), (-10.4, 9.2)])
    parts += [slab(side, 2.4, .3).rot(z=90).at(x, 0, 0) for x in (-l/2+2, 0, l/2-2)]
    return blend(0, *parts, block(l-2, 1.6, 9, .2).at(0, -.8, 0), block(l-3, 1.2, 12, .2).at(0, -.3, 8.6))


def case_(w=9.0, d=4.0, h=6.4, seed=0):
    """Leather suitcase stood on edge."""
    parts = [block(w, d, h, .7).rough(.14, 1.6, seed)]
    parts += [block(1.2, d+.6, h+.4, .2).at(s*w*.3, 0, -.05) for s in (-1, 1)]
    parts += [ring(1.1, .42).rot(x=90).at(0, 0, h+.1), ball(.5).at(-w*.3, -d/2-.3, h*.7), ball(.5).at(w*.3, -d/2-.3, h*.7)]
    return blend(0, *parts)


def luggage(seed=0):
    """A heap of bags left by whoever missed the last train."""
    return [case_(13, 6, 8, seed).at(0, -2.6, 0), case_(10, 5, 6, seed+1).rot(z=9).at(1, -3.4, 7.8), case_(8.6, 4, 6.6, seed+2).rot(z=74).at(10.6, -5, 0), case_(7, 3.4, 5, seed+3).rot(x=-9).at(-1.6, -9.2, .2)]


def trolley(seed=0):
    """Porter's barrow, tipped on its handles."""
    d = [timbered(3.0, 1.8, 26, seed+i, .3).at(s*4.2, 0, 0) for i, s in enumerate((-1, 1))]
    d += [timbered(10.5, 1.7, 2.6, seed+4+i, .3).at(0, -.3, z) for i, z in enumerate((3, 9, 15, 21))]
    d += [block(12, 6, 1.6, .3).at(0, -3.4, .2), lathe([(3, -.8), (3, .8), (0, .8)]).rot(y=90).at(-6.4, .4, 3), lathe([(3, -.8), (3, .8), (0, .8)]).rot(y=90).at(6.4, .4, 3)]
    return blend(0, *d, block(8, 1, 22, .2).at(0, 0, 1)).rot(x=-7)


def lamp(seed=0):
    """Gas lamp on a wall bracket. Origin is the bracket's foot on the wall."""
    return blend(.1, block(3, 1.6, 9, .3).at(0, -.4, 0), rod((0, -.5, 1.5), (0, -5.6, 7.0), .8), lathe([(.8, 0), (1.4, .9), (2.4, 5.2), (2.8, 5.8), (1.2, 8.2), (.7, 9.2), (0, 9.8)]).at(0, -5.6, 6.6))


def enamel(text, w, h=6.0, size=3.6):
    """Enamelled name board."""
    return blend(0, block(w, 1.8, h, .3), slab(outline([(-w/2, 0), (w/2, 0), (w/2, h), (-w/2, h)], holes=[[(-w/2+.8, .8), (w/2-.8, .8), (w/2-.8, h-.8), (-w/2+.8, h-.8)]]), 2.6, .1), slab(fitted(text, w-3.6, size), 1.5, .05).at(0, -.85, (h-size)/2))


# --- builder ----------------------------------------------------------------

class Depot(House):
    """A House with railway openings. Positions along walls are world coordinates."""
    def screen(s, side, pos, *shapes):
        w, q = s.wall(side)
        s.c.last += [a.at(q*pos, 0, 0).rot(z=w.turn).at(*w.spot) for a in flat(shapes)]

    def light(s, side, pos, w, spring, z, seed, shape=segmental, nx=3, pitch=6.0, gone=.2, sill=True, thick=6.4, wide=2.6):
        """Glazed window with a dressed head."""
        s.late(side, pos, hole(shape, w, spring, z))
        s.o(side, pos, surround(shape, w, spring, wide, thick, joint=2.6).at(0, -.4, z), keystone(crown(shape, w, spring)+z-.6, 5.2, 4.0, 7.4).at(0, -.5, 0))
        if sill:
            s.o(side, pos, block(w+7, 7.4, 2.6, .4).rough(.15, 2, seed).at(0, -.6, z-2.6))
        if gone < 1:
            s.screen(side, pos, glazing(shape, w, spring, seed, nx, pitch, gone).at(0, .5, z))

    def portal(s, side, pos, w, spring, fanned=True, wide=4.0, step=True, seed=1):
        """Round-headed way through, with a sunburst light over bracketed transoms if fanned."""
        s.late(side, pos, hole(round_head, w, spring, ZF+.2, 30))
        top = crown(round_head, w, spring)
        s.o(side, pos, surround(round_head, w, spring, wide, 7.6, joint=4.4, deep=.6).at(0, -.8, ZF), surround(round_head, w, spring, 1.6, 9.2, lo=wide-.6, joint=99).at(0, -.8, ZF),
            keystone(top+ZF-.8, 9.5, max(7, w*.24), 11).at(0, -1.2, 0), [block(wide+3.4, 10, 3.0, .5).at(p*(w/2+wide/2+.8), -.6, spring+ZF-3) for p in (-1, 1)],
            [block(wide+3.4, 10.4, 7, .6).rough(.2, 2, 7).at(p*(w/2+wide/2+.8), -.6, 0) for p in (-1, 1)])
        if step:
            s.o(side, pos, block(w+13, 7.0, 1.9, .5).rough(.25, 3, 8).at(0, -3.4, 0))
        if fanned:
            arm = w/2-11.4            # leaves a 22 mm wide figure its full 40 mm of headroom
            s.screen(side, pos, fan(w, spring+ZF, seed), block(w+.8, 3.2, 2.6, .3).at(0, 0, spring+ZF-2.4),
                     [(spandrel(arm, arm, 2.6) if p < 0 else spandrel(arm, arm, 2.6).flip()).at(p*w/2, 0, spring+ZF-2.0) for p in (-1, 1)],
                     [rivet(x, -1.6, spring+ZF-1.1) for x in np.arange(-w/2+2, w/2, 3.6)])

    def finished(s, triangles):
        return s.c, triangles


def coping(points, thick=8.0, h=2.6, seed=0):
    """Stone capping along (u, z) points."""
    p = np.array(points, float)
    return slab(outline(np.vstack([p, p[::-1]+[0, h]])), thick, .4).rough(.14, 2, seed)


def finial(r=3.2):
    return lathe([(r*.95, 0), (r*.95, 1.4), (r*.5, 2.2), (r*.45, 3.2), (r*.8, 4.4), (r, 5.6), (r*.86, 7.6), (r*.35, 9.2), (0, 9.6)])


# --- 69 ---------------------------------------------------------------------

def build_69(step=.3):
    s = Depot(67, 35, 134, step, (14.7, 14.7, 14.7, 14.7))
    c = s.c
    c.add(slabs((-84, -52), (84, 52), 6901))
    skin, inner = stock(6911, bands=(46.5,)), plastered(6921, brick(6922), .05)
    # Front: clock pavilion between two wings, the right one badly hit.
    wings = profile([(-68, 63), (-58, 63), (-50, 60), (-44, 64), (-30, 66), (29, 66), (34, 62), (40, 57), (46, 60), (52, 47), (60, 42), (68, 38)], 6931, 1.8)
    s.o("S", 0, panel(136, 4.8, wings, skin, inner))
    arc = lambda u: F(109)+F(20)*np.sqrt(np.maximum(F(1)-(u/F(29.5))**2, 0))
    hit = profile([(-31, 146), (8, 146), (12, 130), (16, 120), (21, 116), (25, 103), (31, 97)], 6932, 2.2)
    s.o("S", 0, panel(61, 7.0, lambda u: np.minimum(arc(u), hit(u)), stock(6912, bands=(46.5, 68)), inner).at(0, -2.0, 0))
    t = np.linspace(-29.5, 6, 30)
    s.o("S", 0, coping(np.column_stack([t, 109+20*np.sqrt(np.maximum(1-(t/29.5)**2, 0))-.6]), 9.6, 2.8, 3).at(0, -2, 0))
    for u, h in ((-28, 109.5), (28, 98.5)):
        s.o("S", u, pier(8.4, h, 6940+int(u), 5.4).at(0, -2.2, 0))
    s.o("S", -28, block(10.6, 10.6, 2.4, .4).at(0, -2.2, 108.6), finial(3.6).at(0, -2.2, 110.8))
    s.portal("S", 0, 38, 43.8, seed=6941)
    s.o("S", 0, [q.at(-1, -5.2, 0) for q in cornice(50, 74)], dial(15.6).at(0, -6.6, 95.2), surround(lambda w, sp, b=0: disc(w/2, 95.2), 31.8, 95.2, 3.0, 5.0, joint=2.7).at(0, -4.4, 0))
    s.o("S", 0, enamel("BLACKBELL", 41, 7.2, 4.6).at(-3, -5.6, 112.6))
    for u in (-57.5, -41.5, 41.5, 57.5):
        s.light("S", u, 11, 24, 15, 6950+int(u), nx=3, gone=.15 if u < 0 else .5)
    # Glass canopy on the left wing; the right has only its brackets.
    s.o("S", -49.5, [q.at(0, 0, 4.6) for q in canopy(35, 8, 6961)])
    s.o("S", 49.5, [spandrel(9, 11, 2.6).rot(z=-90).at(x, -2.4, 52.5) for x in (-15.5, 0)])
    scars(s.wall("S")[0], 6962, 8, (-24, 66, 14, 90, -2.6))
    # Returns, broken down towards the platform.
    for side, pts, seed in (("W", [(-36, 63), (-22, 61), (-12, 55), (-4, 57), (6, 47), (14, 44), (20, 30), (28, 26), (34, 14), (42, 11)], 6970),
                            ("E", [(-36, 40), (-26, 46), (-14, 50), (4, 48), (12, 41), (19, 24), (28, 20), (35, 12), (42, 9)], 6975)):
        q = s.TURN[side][1]
        top = profile(pts, seed, 2.0)
        s.o(side, 3, panel(78, 4.8, lambda u, q=q, top=top: top(u*F(q)+3), stock(seed+1, bands=(46.5,)), plastered(seed+2, brick(seed+3), .05)))
    s.light("W", -14, 13, 24, 15, 6981, nx=3)
    s.light("W", 8, 11, 17, 15, 6982, nx=3, gone=.6)
    s.portal("E", -8, 21, 23, fanned=False, wide=3.0, step=False)
    s.piers([(-67, -35), (67, -35)], {(-67, -35): 64.5, (67, -35): 37}, 10.2, 6985)
    s.o("S", -67, block(12.4, 12.4, 2.6, .4).at(0, 0, 63.6), finial(3.6).at(0, 0, 66))
    # Waiting room.
    s.i("W", -6, bench(32, 6990).at(0, .4, ZF))
    s.i("W", -6, poster(9, 12, 6991).at(-14, -.6, 34))
    s.i("W", 24, [q.at(0, 0, ZF) for q in luggage(6992)])
    s.i("E", 24, bench(26, 6993).at(0, .4, ZF))
    s.i("S", -49, blend(0, timbered(25, 8, 12.5, 6994), timbered(27, 9.4, 1.6, 6995).at(z=12.2)).at(0, .4, ZF), sign("TICKETS", 19, 5, 2.8, 6996).at(0, -1.2, 50))
    s.i("S", 49, [q.at(0, -.4, ZF) for q in (trolley(6997),)], poster(9, 12, 6998).at(0, -.6, 30))
    s.i("S", -26, lamp().at(0, 1.0, 44))
    s.i("S", 26, lamp().at(0, 1.0, 44))
    c.add(heap(56, 38, 12, 8, 6.5, FLOOR_T, 6986), heap(-64, 40, 9, 6, 4.5, FLOOR_T, 6987), heap(74.5, 34, 5, 9, 4, FLOOR_T, 6988), heap(47, -42.5, 11, 4.5, 3.6, FLOOR_T, 6989))
    c.add(plank(28, 4, 2.6, 6999).rot(z=50, y=-12).at(48, 30, 6))
    return s.finished(280_000)


def canopy(l, d, seed):
    """Platform canopy: ribbed glass on cast brackets, with a cut valance."""
    n = max(2, int(round(l/11.5)))
    teeth = [(-l/2, 5.4), (-l/2, 1.2)]
    k = int(l/3.4)
    for i in range(k):
        a, b = -l/2+l*i/k, -l/2+l*(i+1)/k
        teeth += [(a+(b-a)*.12, 1.2), ((a+b)/2, 0), (a+(b-a)*.88, 1.2)]
    teeth += [(l/2, 1.2), (l/2, 5.4)]
    roof = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(l/2), np.maximum(-y-F(d), y)), np.maximum(np.abs(z-F(3.6)-(y+F(d))*F(.42))-F(.9)-F(.55)*(np.abs(np.mod(x+F(l/2), F(l/9))-F(l/18)) > l/18-.55), F(-9)))*F(.85), [-l/2, -d-.1, 1], [l/2, 0, 5.4+d*.42+1])
    out = [roof.at(0, -2.2, 47), slab(outline(teeth), 1.6, .2).at(0, -d-2.2, 45.6)]
    out += [spandrel(d-1, d+1, 2.6).rot(z=-90).at(-l/2+1.6+(l-3.2)*i/n, -2.2, 47.4) for i in range(n+1)]
    return out


# --- 70 ---------------------------------------------------------------------

def boarding(seed, wide=6.2):
    """Upright weatherboards with cover strips, split and nailed."""
    def h(u, z):
        v = u/F(wide)
        i = np.floor(v)
        e = np.minimum(v-i, 1-(v-i))*F(wide)
        t = dice(i, i*0, seed)
        r = F(.1)+F(.3)*t-F(.3)*np.maximum(noise(u, z*F(.07), i*F(3.3), .6, 2, seed), 0)-F(.5)*(noise(u*F(1.4), z*F(.05), i, .9, 1, seed+3) > .6)
        r = np.where(e < .95, F(.95)-F(.15)*np.maximum(noise(u, z*F(.1), F(2), .6, 1, seed), 0), np.where(e < 1.25, F(-.3), r))
        nail = np.hypot(np.minimum(np.mod(z-F(4), F(17)), F(17)-np.mod(z-F(4), F(17))), e-F(2.1)) < .5
        return r+F(.35)*nail
    return h


def shed_skin(seed, plinth=17.0):
    b, w = stock(seed, 7.0), boarding(seed+5)
    return lambda u, z: np.where(z < plinth, b(u, z), np.where(z < plinth+2.4, F(1.1), w(u, z)))


def ledged(w, h, seed, flip=1):
    """Sliding loading door: boards, ledges and a brace, with its rollers."""
    skin = boarding(seed, 5.4)
    parts = [block(w, 3.0, h, .2).carve(lambda x, y, z: skin(x, z)*F(.6), .7)]
    for z in (3, h*.5-1.7, h-6.5):
        parts.append(timbered(w-.6, 5.0, 3.4, seed+int(z), .3).at(0, 2.5, z))
    for a, b in ((6.4, h*.5-1.7), (h*.5+1.7, h-6.5)):
        parts.append(slab(outline([(-flip*(w/2-1), a), (-flip*(w/2-4.6), a), (flip*(w/2-1), b), (flip*(w/2-4.6), b)]), 4.6, .25))
    for x in (-w*.3, w*.3):
        parts += [block(2.4, 4.8, 8, .3).at(x, -.6, h-5), lathe([(2.5, -.9), (2.5, .9), (0, .9)]).rot(x=90).at(x, -1.6, h+2.4), rivet(x, -3, h-2.6)]
    parts += [rivet(x, -2.6, z+1.7, .55) for z in (3, h*.5-1.7, h-6.5) for x in np.linspace(-w/2+2, w/2-2, 5)]
    parts += [block(1.6, 2.4, 9, .4).at(flip*(w/2-3), -2.6, h*.5+3)]
    return blend(0, *parts)


def iron_roof(half, eave, ridge, seed, edge):
    """Corrugated sheets over purlins at 45 degrees; ridge along y. edge(x, y) is negative where it survives."""
    def fn(x, y, z):
        a = np.abs(x)
        up = (z-F(eave)-(F(half)-a))*F(.7071)
        run_ = (F(half)-a)*F(1.4142)
        lap = np.mod(run_, F(27))/F(27)
        wave = F(.62)*np.sin(y*F(2*np.pi/4.1))+F(.5)*(1-lap)
        bolt = dome(np.mod(run_, F(13.5))-F(3), np.mod(y, F(8.2))-F(1.1), .8)
        rust = F(1.2)*smoothstep(.56, .64, noise(x, y, F(seed), 7, 2, seed))
        rib = F(1.7)*(np.abs(np.mod(y+F(200), F(13))-F(6.5)) < 1.5)
        d = np.maximum((up-wave-bolt+rust)*F(.7), -up-F(1.9)-rib)
        return np.maximum(d, np.maximum(edge(x, y), F(eave-2)-z))
    return Shape(fn, [-half-3, -80, eave-2], [half+3, 80, ridge+4])


def build_70(step=.32):
    s = Depot(57, 62, 111, step, (14.7, 15.7, 14.7, 15.7))
    c = s.c
    c.add(slabs((-74, -80), (74, 80), 7001))
    eave, half = 47.0, 59.5
    # Rear gable, whole, with the wheel in its tympanum.
    gable = lambda u: np.minimum(F(eave)+F(half)-np.abs(u), F(104))
    s.o("N", 0, panel(114, 4.8, gable, shed_skin(7011), boarding(7012)))
    s.o("N", 0, badge(10, 24).at(0, -3.0, 82), enamel("BLACKBELL GOODS", 58, 7.4, 4.4).at(0, -3.0, 58))
    s.o("N", 0, [blend(0, ledged(23, 44, 7015+i, f)).at(f*11.7, -4.2, 2) for i, f in enumerate((-1, 1))], block(52, 3.4, 2.6, .3).at(0, -4.0, 51), timbered(50, 3.4, 4.4, 7019).at(0, -5.4, 23))
    s.i("N", 0, timbered(100, 2.6, 4.2, 7022).at(0, .7, eave-2), timbered(44, 2.4, 4, 7023).at(0, .7, 76))
    s.i("N", 0, [timbered(4.4, 3.2, 44+59-abs(u)-2, 7024+int(u)).at(u, .8, 1.8) for u in (-27, 0, 27)])
    for u in (-41, 41):
        s.light("N", u, 14, 15, 23, 7030+u, nx=3, pitch=5.4, gone=.25)
    # Side walls: brick piers with boarding between, broken back towards the yard.
    tops = dict(W=profile([(-64, 46), (-48, 48), (-34, 44), (-28, 33), (-20, 38), (-10, 27), (-2, 40), (4, eave), (64, eave)], 7040, 1.6),
                E=profile([(-64, 44), (-54, 40), (-46, 24), (-36, 19), (-22, 22), (-10, 17), (4, 21), (14, 36), (20, 43), (26, eave), (64, eave)], 7041, 1.8))
    for side, seed in (("W", 7043), ("E", 7046)):
        q = s.TURN[side][1]
        s.o(side, 0, panel(124, 4.8, lambda u, q=q, t=tops[side]: np.minimum(t(u*F(q)), F(eave)), shed_skin(seed), boarding(seed+1)))
        for v in (-31, 0, 31):
            h = float(min(tops[side](np.float32([v]))[0], eave))-1.0
            s.o(side, v, pier(8.6, h, 7050+v, 5.4).at(0, -.8, 0))
    for side, v, gone in (("W", -15.5, .7), ("W", 15.5, .15), ("W", 46, .1), ("E", 46, .3)):
        s.light(side, v, 14, 14, 22, 7070+int(v), nx=3, pitch=5.2, gone=gone)
    # Surviving end of the roof over the rear bay.
    def edge(x, y):
        k = np.floor((F(half)-np.abs(x))/F(19))
        lim = np.where(x < 0, F(17), F(33))+F(9)*(dice(k, k*0+(x < 0), 7081)-F(.5))+F(1.8)*noise(x, y*F(.2), F(1), 3.2, 3, 7082)+F(17)*smoothstep(11, 0, np.abs(x))*(x < 0)
        return np.maximum(lim-y, y-F(66.5))
    c.add(iron_roof(half, eave, 107, 7080, edge))
    c.add([rod((0, y, 105.6), (0, y+8.4, 105.6), 2.3).rough(.12, 1.4, y) for y in range(40, 58, 9)])
    for x, y, l in ((-1, 6, 21), (-1, -6, 11), (1, 20, 19), (1, 7, 9)):
        c.add(beam(l, 3.2, 3.2, 7090+y).along((-x, 0, 1)).at(x*(half-3.4), y, eave-3.4))
    for x in (-57, 57):
        c.add(pier(10, eave-1.5, 7096+x, 5.4).at(x, 62, 0))
    # Gate piers, the lost front wall and the doors standing open before it.
    for x in (-57, 57):
        c.add(pier(11, 55, 7100+x, 5.4).at(x, -62, 0), block(13.4, 13.4, 2.8, .4).at(x, -62, 54), finial(3.6).at(x, -62, 56.4))
    fronts = profile([(-57, 53), (-44, 52), (-36, 47), (-30, 50), (-28, 50), (28, 34), (34, 36), (40, 45), (57, 50)], 7105, 1.6)
    for x in (-43, 43):
        s.o("S", x, panel(29, 4.8, lambda u, x=x: fronts(u+F(x)), shed_skin(7106+x), boarding(7107+x)))
        s.o("S", x*1.0, ledged(26, 46 if x < 0 else 43, 7110+x, -1 if x < 0 else 1).rot(y=0 if x < 0 else 2.5).at(-.5 if x < 0 else .5, -5.6, 1.6))
        s.o("S", x, pier(6.4, float(fronts(np.float32([np.sign(x)*30]))[0]), 7116+x, 5.4).at(-np.sign(x)*13.4, 0, 0))
    s.o("S", -43, block(31, 3.4, 2.6, .3).at(0, -4.4, 51.4))
    # Stores. The middle lane stays clear for a 40 mm base.
    c.add(crate(25, 21, 20, 7120).at(-42.5, 46, ZF), crate(23, 19, 18, 7121).rot(z=4).at(-43, 23, ZF), crate(17, 14, 13, 7122).rot(z=-9).at(-44, 45, ZF+19.8), crate(12, 9, 8, 7123).rot(z=17).at(-45, 22, ZF+17.8))
    c.add(barrel(6.2, 17).at(45, 50, ZF), barrel(6.2, 17).at(46, 36, ZF), barrel(5.2, 14).at(33.6, 51, ZF), barrel(5.2, 14).rot(x=90, z=8).at(46.4, 28, ZF+5))
    c.add(crate(20, 16, 15, 7125).rot(z=-5).at(43, -42, ZF), crate(13, 10, 9, 7126).rot(z=12).at(43, -43, ZF+14.8))
    s.i("W", -30, trolley(7130).at(0, -.8, ZF), shovel(25).rot(x=-7, y=5).at(10, -4, ZF), bucket(2.9, 6).at(-10, -5, ZF))
    s.i("E", -8, [bag(14, 9, 6, 7135+i).rot(z=90+6*i).at(5.5*(i % 3)-4+9*(i % 3), -8, ZF+0*i) for i in range(3)], [bag(14, 9, 6, 7140+i).rot(z=5*i).at(1+11*i-2, -7.6, ZF+5.2) for i in range(2)], bag(14, 9, 6, 7145).at(5, -7.4, ZF+10.2))
    s.i("N", 20, poster(9, 12, 7146).at(-9, -2.2, 26))
    s.o("W", -45, sign("NO SMOKING", 22, 5.4, 2.8, 7147).at(0, -3.4, 30))
    c.add(heap(58, -24, 9, 13, 6, FLOOR_T, 7150), heap(60, 6, 6, 8, 4.5, FLOOR_T, 7151), heap(-60, -10, 7, 7, 4.5, FLOOR_T, 7152))
    c.add(plank(30, 4.4, 2.8, 7155).rot(z=75, y=-14).at(49, -20, 7))
    scars(s.wall("S")[0], 7160, 6, (-56, 56, 8, 44, -7.5))
    return s.finished(290_000)


# --- 71 ---------------------------------------------------------------------

def tank_side(w, high, nx, nz, seed):
    """Flanged iron tank plates, each pressed with a cross, facing -y."""
    pw, ph = w/nx, high/nz

    def h(u, z):
        a, b = (u+F(w/2))/F(pw), z/F(ph)
        i, k = np.floor(a), np.floor(b)
        p, q = (a-i-F(.5))*F(pw), (b-k-F(.5))*F(ph)
        e = np.minimum(F(pw/2)-np.abs(p), F(ph/2)-np.abs(q))
        flange = np.where(e < .5, F(1.35), np.where(e < 1.9, F(1.75), F(0)))
        gx, gz = np.abs(p)/F(pw/2-2), np.abs(q)/F(ph/2-2)
        press = F(1.15)*(1-smoothstep(.10, .24, np.abs(gx-gz)))+F(.8)*smoothstep(.95, .35, np.maximum(gx, gz))
        along = np.where(F(pw/2)-np.abs(p) < F(ph/2)-np.abs(q), q, p)
        bolt = dome(e-F(1.2), np.mod(along+F(80), F(3.3))-F(1.65))
        eaten = F(.5)*smoothstep(.5, .62, noise(u, z, F(seed), 4.5, 3, seed))
        return np.where(e < 1.9, flange+bolt, press)-eaten+F(.07)*noise(u, z, F(1), 1, 2, seed)
    return h


def build_71(step=.26):
    s = Depot(33.6, 33.6, 116, step, (19, 19, 19, 19))
    c = s.c
    c.add(slabs((-55, -55), (55, 55), 7201))
    H, W, SP = 74.0, 44, 33
    skin = stock(7211, 11, (SP+2.2,))
    # Brick base, crossed by two round-headed ways.
    c.add(Shape(lambda x, y, z: np.maximum(np.maximum(np.maximum(np.abs(x)-F(36)-skin(y, z)*(np.abs(y) < 35.4), np.abs(y)-F(36)-skin(x+F(5), z)*(np.abs(x) < 35.4))*F(.72), -z), z-F(H)), [-38, -38, 0], [38, 38, H]))
    for i, (x, y) in enumerate(((-33, -33), (33, -33), (-33, 33), (33, 33))):
        c.add(pier(12.5, H-1, 7220+i, 5.4).at(x, y, 0), block(15, 15, 6.5, .6).rough(.2, 2, i).at(x, y, 0))
    for side in "SENW":
        s.portal(side, 0, W, SP, fanned=False, wide=3.8, step=False)
        s.o(side, 0, [q.at(0, -3.4, 0) for q in cornice(76, 67.4)])
    bricks = brick(7230)
    way = slab(outline(round_head(W, SP)), 90, .05).carve(lambda x, y, z: -F(.9)*bricks(y, z)*smoothstep(SP+12, SP+8, z)-F(.3), .1)
    # Inside, the crown runs up to a ridge: two flat crowns crossing would leave 44 mm to bridge.
    crown = max(z for _, z in round_head(W, SP))-PEAK
    ridge = slab(outline([(-7, crown-.4), (7, crown-.4), (0, crown+6.6)]), 62, .05)
    c.recess(way.at(0, 0, 1), way.rot(z=90).at(0, 0, 1), ridge.at(0, 0, 1), ridge.rot(z=90).at(0, 0, 1))
    c.last.append(slabs((-40, -40), (40, 40), 7201))
    # Tank on a corbelled curb.
    base, high = 78.0, 32.0
    c.add(Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x), np.abs(y))-F(38.5)-np.clip(z-F(H-2.5), 0, 2.4), np.maximum(F(H-4)-z, z-F(base)))*F(.7), [-41, -41, H-4], [41, 41, base]).rough(.1, 2, 3))
    faces = [tank_side(77, high, 4, 2, 7240+i) for i in range(4)]
    dip = profile([(-40, 0), (-24, 0), (-23.6, 9), (-14, 9), (-13.6, 0), (40, 0)], 7245, .1)

    def tank(x, y, z):
        u = np.where(np.abs(y) > np.abs(x), x, y)
        r = np.where(np.abs(y) > np.abs(x), np.where(y < 0, faces[0](x, z), faces[1](x, z)), np.where(x < 0, faces[2](y, z), faces[3](y, z)))
        m = np.maximum(np.abs(x), np.abs(y))
        inner = np.maximum(m-F(36.6), F(high-8.5)-z)
        d = np.maximum((m-F(38.3)-r)*F(.7), np.maximum(-z, z-F(high)))
        return np.maximum(d, -inner)
    c.add(Shape(tank, [-41, -41, 0], [41, 41, high]).at(0, 0, base-.2))
    top = base+high-8.5
    # Cover boards make the lookout; two are gone and the water shows.
    for i, y in enumerate(np.arange(-33.4, 34, 7.42)):
        if i in (8,):
            c.add(plank(30, 6.7, 2.4, 7250+i).at(-21, y, top-.9))
        else:
            c.add(plank(73.4, 6.7, 2.4, 7250+i).at(0, y, top-.9))
    lip = base+high
    c.cut(block(11.6, 9, 12, .3).at(-29.4, -39, top+1.2))
    for x0, y0, a, l in ((9, -39.6, 0, 62), (0, 39.6, 0, 80), (-39.6, 0, 90, 80), (39.6, 0, 90, 80)):
        c.add(block(l, 4.0, 2.2, .3).rot(z=a).at(x0-(0 if a else 0), y0, lip-1.8))
    # Ladder, feed pipe with its valve, float gauge.
    c.add([q.at(-29.4, -42.6, ZF) for q in ladder(lip-1, 11.5, seed=7260)], [block(3, 9, 3, .4).at(-29.4+p*5.2, -39.6, z) for p in (-1, 1) for z in (22, 48, 72, 96)])
    for x, r in ((27.4, 3.6), (35.6, 2.6)):
        c.add(rod((x, -42.6, 1), (x, -42.6, 88), r), rod((x, -42.6, 88), (x, -37, 93.6), r))
        c.add([lathe([(r+1.5, 0), (r+1.5, 2.6), (0, 2.6)]).at(x, -42.6, z) for z in (2, 26, 50, 74)], [block(2*r+1, 6, 2.2, .3).at(x, -39.6, z) for z in (38, 62)])
    c.add(block(8.4, 8.4, 8, 1.2).at(27.4, -42.8, 14.6), rod((27.4, -45, 18.4), (27.4, -49, 18.4), 1.0), [ring(3.4, .75).rot(x=90).at(27.4, -49, 18.4)], [rod((27.4-3.2*math.cos(a), -49, 18.4-3.2*math.sin(a)), (27.4+3.2*math.cos(a), -49, 18.4+3.2*math.sin(a)), .6) for a in (0, 1.05, 2.1)])
    c.add(blend(0, block(5.6, 1.6, 26, .2), *[block(3.4 if i % 5 == 0 else 2, 2.4, .8, .1).at(-.8, 0, 2+i*2.2) for i in range(11)], slab(outline([(0, 0), (3, 1.6), (0, 3.2)]), 3, .2).at(.4, 0, 9)).at(12, -40.8, base+2.6))
    # East face hit: plates holed, patched and streaming.
    e = s.wall("E")[0]
    e.cut(blast(3.4, 7270, 1.6, 9).at(9, -7, base+14))
    e.put(block(11, 1.5, 9, .3).rot(y=7).at(-14, -7.4, base+5), [rivet(-14+a, -8.2, base+5+b, .6) for a in (-4.2, 0, 4.2) for b in (1.5, 7.6)])
    scars(e, 7271, 5, (-30, 30, 12, 60, -2.8))
    s.o("N", 0, enamel("BLACKBELL", 40, 7, 4.4).at(0, -7.4, base+12.4))
    # Men up top, and what they keep below.
    bags_on(c, (8, 32.4), (35, 32.4), top+1.0, 7280, 2)
    bags_on(c, (32.6, 6), (32.6, 27), top+1.0, 7281, 2)
    c.add(crate(11, 7, 6, 7282).rot(z=14).at(-28, 27, top+1.0), helmet(3.0).rot(z=30, x=5).at(-28, 27, top+7.8))
    c.add(bucket(3, 6).at(45, -38, ZF), barrel(5, 13).at(45, 33, ZF), barrel(4.4, 11.6).at(46.5, 21.6, ZF), heap(-46, -45, 6, 7, 3.6, FLOOR_T, 7285), rat().rot(z=70).at(-46, 20, ZF))
    c.add(crate(12, 8, 7.4, 7286).rot(z=82).at(-45.4, 31, ZF))
    return s.finished(270_000)


# --- 72 and 74: rolling stock, along x --------------------------------------

def wheel(r, spokes=10, crank=None):
    """Spoked wheel in relief, axis along y, facing -y."""
    def fn(x, y, z):
        q, t = np.hypot(x, z), np.arctan2(z, x)
        n = F(np.pi/spokes)
        side = np.abs(np.sin(np.mod(t, 2*n)-n))*q
        h = np.where(q > r-2.0, F(2.6), np.where(q > r-3.4, F(1.7), np.where(side < .95, F(1.2), F(-.6))))
        h = np.where(q < 3.2, F(2.4), h)
        h = np.where((q < 1.5), F(3.1), h)
        if crank is not None:                    # balance weight opposite the crank
            h = np.where((q > r*.52) & (q < r-1) & (np.cos(t-F(crank+np.pi)) > .74), F(2.0), h)
        return np.maximum(q-F(r), np.maximum(-y-h, y-F(2)))*F(.8)
    return Shape(fn, [-r, -3.2, -r], [r, 2, r])


def spring(l=19.0):
    """Leaf spring over an axlebox; origin at the axle, on the frame face."""
    parts = [block(5.4, 4.6, 6.4, .5).at(0, -1.6, -3.2), block(3.6, 5.2, 2, .3).at(0, -1.8, -1)]
    for i in range(4):
        w = l-3.6*i
        parts.append(slab(outline([(-w/2, 4.6+1.35*(3-i)*0+1.5*i), (0, 3.4+1.5*i), (w/2, 4.6+1.5*i), (w/2, 5.9+1.5*i), (0, 4.8+1.5*i), (-w/2, 5.9+1.5*i)]), 3.4, .2).at(0, -1.5, 0))
    parts += [block(3, 4.2, 7, .3).at(0, -1.7, 3), rod((-l/2, -1.4, 5), (-l/2, -1.4, 10), .9), rod((l/2, -1.4, 5), (l/2, -1.4, 10), .9)]
    return blend(0, *parts)


def both(c, *shapes):
    """The same on either side: modelled at y = 0 facing -y, set at the given half width."""
    for half, group in shapes:
        for a in flat(group if isinstance(group, list) else [group]):
            c.add(a.at(0, -half, 0))
            f = a.fn
            c.add(Shape(lambda x, y, z, f=f: f(x, -y, z), a.lo*[1, 0, 1]+[0, -a.hi[1], 0], a.hi*[1, 0, 1]+[0, -a.lo[1], 0]).at(0, half, 0))


def buffers(c, end, z, plank_z, half=25.0):
    """Buffer beam, two buffers and a hanging coupling at x = end."""
    s = np.sign(end)
    c.add(block(3.4, 2*half+2, 11, .3).at(end-s*1.2, 0, plank_z))
    for y in (-16.5, 16.5):
        c.add(lathe([(3.8, 0), (3.8, 1.2), (2.7, 1.8), (2.6, 3.0), (4.5, 4.0), (4.5, 5.0), (0, 5.4)]).rot(y=90*s).at(end, y, z), block(1.6, 9, 9, .3).at(end+s*.4, y, z-4.5))
        c.add([rivet(end+s*1.3, y+a, z+b, .6) for a in (-3.7, 3.7) for b in (-3.7, 3.7)])
    c.add(block(4, 4, 4, .5).at(end+s*.8, 0, z-2), ring(1.6, .8).rot(x=90).at(end+s*2.2, 0, z-2.2), ring(1.9, .8).rot(y=90).at(end+s*1.6, 0, z-5.0), ring(1.6, .8).rot(x=90).at(end+s*.9, 0, z-7.8))


def number(text, size, w=30.0, thick=1.2):
    return slab(fitted(text, w, size), thick, .05)


def build_72(step=.25):
    c = Clay((-116, -31, 0), (116, 31, 82), step)
    c.brisk, c.last = True, []
    L, HALF, SILL, PLATE = 108.0, 24.5, 25.0, 71.0
    # Underframe: a dark core to the bed, with the running gear in front of it.
    c.add(block(2*L, 37, SILL, .4), block(2*L, 2*HALF+1.5, 5.4, .3).at(0, 0, 20.4))
    gear = []
    for x in (-91, -62, 62, 91):
        gear += [wheel(12.2, 9).at(x, -.5, 12.2), spring(17).at(x, -2.2, 12.2)]
    for x in (-76.5, 76.5):
        gear += [slab(outline([(-24, 13.5), (24, 13.5), (24, 17.2), (8, 17.2), (5, 21), (-5, 21), (-8, 17.2), (-24, 17.2)]), 2.4, .3).at(x, -2.9, 0), [rivet(x+a, -4.2, 15.3, .6) for a in (-21, -17, 17, 21)], block(6, 6, 10, .4).at(x, .4, 10)]
        gear += [slab(outline([(-1.5, 0), (1.5, 0), (2.2, 8), (.6, 15), (-1.6, 15), (-.4, 8)]), 3, .3).at(x+a, .6, 4) for a in (-1.4,)]
    gear += [block(30, 8, 13, .5).at(-20, 1.6, 7.6), [block(.9, 9, 12, .2).at(-20+a, 1.2, 8) for a in (-14, -5, 5, 14)], rod((14, -1, 14), (34, -1, 14), 5.2), [ring(5.3, .6).rot(y=90).at(x, -1, 14) for x in (17, 24, 31)]]
    gear += [rod((-46, -3, 19), (-34, -3, 6.5), .95), rod((-34, -3, 6.5), (36, -3, 6.5), .95), rod((36, -3, 6.5), (46, -3, 19), .95), [rod((x, -3, 6.5), (x, -3, 20), 1.0) for x in (-34, 36)]]
    gear.append(block(14, 6.4, 1.8, .3).at(0, -4.4, 11.4))
    both(c, (18.5, gear))
    both(c, (HALF+.8, [[rivet(x, 0, 23.1, .55) for x in np.arange(-L+4, L, 6)]]))
    for e in (-L, L):
        buffers(c, e, 20.5, 14.6)
    # Teak sides: doors with drop lights between fixed lights, six compartments.
    P = 36.0

    def teak(seed):
        def h(u, z):
            v = np.mod(u+F(P*6.5), F(P))-F(P/2)
            a = np.abs(v)
            grain = -F(.12)*np.maximum(noise(u*F(.12), z, F(seed), .7, 2, seed), 0)
            lower = (z > 28.6) & (z < 40.4)
            inset = np.minimum(np.minimum(np.where(a < 5.9, F(5.2)-a, np.minimum(a-F(6.9), F(17)-a)), z-F(28.6)), F(40.4)-z)
            r = np.where(lower & (inset > 0), F(-.15)+F(.5)*smoothstep(1.3, 0, inset), F(.55))
            r = np.where((z > 42) & (z < 44.6), F(1.0), r)
            r = np.where(z > 67.6, F(1.0)+F(.5)*(z > 69.2), r)
            r = np.where(np.abs(a-F(6.4)) < .42, F(-.75), r)
            r = np.where(np.abs(a-F(17.9)) < .5, F(-.05), r)
            return r+grain-F(1.2)*(noise(u, z, F(seed+3), 6, 3, seed) > .62)
        return h
    lost = {-1: [(-120, 80), (-58, 80), (-55, 66), (-51, 70), (-47, 51), (-43, 55), (-40, 41), (-33, 44), (-29, 34), (-20, 36), (-14, 29), (12, 28.5), (18, 33), (27, 31), (33, 43), (37, 40), (41, 58), (46, 54), (50, 71), (54, 80), (120, 80)],
            1: [(-120, 80), (-42, 80), (-39, 68), (-35, 72), (-30, 52), (-24, 56), (-19, 40), (-12, 45), (-6, 34), (2, 37), (8, 30), (16, 33), (22, 45), (27, 43), (31, 60), (36, 56), (39, 70), (43, 80), (120, 80)]}
    lights = []
    for s in (-1, 1):
        rag = profile(lost[s], 7205+s, 1.8)
        skin = teak(7210+s)
        top = lambda u, rag=rag: np.minimum(rag(u), F(PLATE))
        q = lambda a, s=s: (a if s < 0 else a.rot(z=180)).at(0, s*(HALF-1.2), 0)
        topq = (lambda u, t=top: t(u)) if s < 0 else (lambda u, t=top: t(-u))
        c.add(q(panel(2*L, 2.8, topq, skin, lambda x, z: F(.1)-F(.15)*np.maximum(noise(x*F(.12), z, F(1), .7, 2, 9), 0))).at(0, 0, 0) & block(400, 400, 300, .1).at(0, 0, SILL-.5))
        for i in range(6):
            x = -P*2.5+P*i
            for dx, w in ((-12.1, 8.2), (0, 8.4), (12.1, 8.2)):
                u = (x+dx)*(1 if s < 0 else -1)
                if float(top(np.float32([x+dx]))[0]) > 60:
                    lights.append(q(slab(outline(oblong(w, 18.5, 47, 2.0)), 9, .05).at(u, 0, 0)))
                    c.add(q(slab(outline(oblong(w+2.2, 20.7, 45.9, 2.8), holes=[oblong(w, 18.5, 47, 2.0)]), 1.6, .2).at(u, -1.8, 0)))
                    if dx == 0:                  # drop light left half down on its strap
                        c.last.append(q(slab(outline(oblong(w+.6, 7+(i*7 % 5), 46.5, .4)), 1.1, .1).at(u, .3, 0)))
            if float(top(np.float32([x]))[0]) > 44:
                u = x*(1 if s < 0 else -1)
                c.add(q(blend(0, rod((3.4, -2.6, 42), (3.4, -2.6, 38.6), .7), ball(.9).at(3.4, -2.4, 42)).at(u, 0, 0)), q(blend(0, *[rod((a, -2.9, 48), (a, -2.9, 60), .55) for a in (8.0,)], *[rod((8.0, -2.9, z), (8.0, 0, z), .55) for z in (48, 60)]).at(u, 0, 0)))
                c.add(q(blend(0, *[block(1.15, 1.5, 5.6, .15).at(a-.8, 0, 0) for a in (-2.2, 0, 2.2)], block(6.6, 1.5, .9, .1).at(-.8, 0, 0), block(6.6, 1.5, .9, .1).at(-.8, 0, 4.7)).at(u, -1.6, 31)))
        # Cantrail curving in towards the lost roof.
        def cove(x, y, z, s=s, rag=rag):
            a = y*F(s)
            q_ = np.hypot(a-F(HALF-13.6), z-F(PLATE-1))-F(14.2)
            d = np.maximum(np.abs(q_+F(1.2))-F(1.25)-F(.35)*(np.abs(np.mod(x, F(18))-F(9)) < .8), F(PLATE-2)-z)
            return np.maximum(d, z-np.minimum(rag(x)+F(4), F(79.3)+F(1.4)*noise(x, F(0), F(s), 3.4, 3, 7220)))*F(.85)
        c.add(Shape(cove, [-L, min(s*8, s*(HALF+2)), PLATE-2], [L, max(s*8, s*(HALF+2)), 81.5]))
    c.recess(lights)
    # Ends, with an open gangway door.
    arc = lambda u: F(PLATE)+F(9.6)*np.sqrt(np.maximum(F(1)-(u/F(HALF+.6))**2, 0))
    for e in (-1, 1):
        turn = 90*e
        end = panel(2*HALF, 3.0, arc, lambda x, z: F(.35)-F(.55)*(np.abs(np.mod(x+F(30), F(5.2))-F(2.6)) < .35)-F(.12)*np.maximum(noise(x, z*F(.1), F(3), .7, 2, 5), 0), lambda x, z: F(0)*x)
        c.add((end & block(200, 200, 200, .1).at(0, 0, SILL-.5)).rot(z=turn).at(e*(L-1.6), 0, 0))
        c.recess(slab(outline(segmental(16, 38.5, 0, .14)), 8, .05).at(0, 0, SILL+2.4).rot(z=turn).at(e*(L-1.6), 0, 0))
        c.add(surround(segmental, 16, 38.5, 1.8, 5.4, joint=99).at(0, 0, SILL+2.4).rot(z=turn).at(e*(L-1.6), 0, 0))
        for y in (-16.5, 16.5):
            c.recess(slab(outline(oblong(8, 17, 48, 2)), 9, .05).at(y, 0, 0).rot(z=turn).at(e*(L-1.6), 0, 0))
            c.add(slab(outline(oblong(10.4, 19.4, 46.8, 2.8), holes=[oblong(8, 17, 48, 2)]), 1.6, .2).at(y, -1.9, 0).rot(z=turn).at(e*(L-1.6), 0, 0))
        c.add(blend(0, *[rod((12, -3.2, z), (12, 0, z), .55) for z in (38, 58)], rod((12, -3.2, 38), (12, -3.2, 58), .6)).rot(z=turn).at(e*(L-1.6), 0, 0))
    # Floor: boards along the car, sprung and holed by the blast.
    crater = lambda x, y: np.sqrt(((x-F(4))/F(17))**2+((y+F(26))/F(6.5))**2)*F(6.5)-F(6.5)-F(2.2)*noise(x*F(.4), y, F(0), 2.4, 2, 7230)

    def floor_(x, y, z):
        k = np.floor((y+F(200))/F(5.4))
        e = np.minimum(np.mod(y+F(200), F(5.4)), F(5.4)-np.mod(y+F(200), F(5.4)))
        h = F(27.3)+F(.35)*dice(k, k*0, 7231)-F(.25)*np.maximum(noise(x*F(.07), y, k*7, .6, 2, 7232), 0)-F(.8)*(1-smoothstep(.12, .42, e))
        h = np.where(np.abs(np.mod(x+F(5)+k*F(11), F(37))) < .3, h-F(.6), h)
        h = np.where(crater(x, y) < 0, F(23.4)+F(.5)*noise(x, y, F(1), 1.6, 2, 5), h)
        return np.maximum((z-h)*F(.8), np.maximum(np.maximum(np.abs(x)-F(L-1), np.abs(y)-F(HALF-1)), F(20)-z))
    c.add(Shape(floor_, [-L+1, -HALF+1, 20], [L-1, HALF-1, 28.6]))
    for i, (x, y, a, l) in enumerate(((-11, -20.8, 62, 5), (-2, -21.6, 100, 4), (7, -21.6, 76, 3.4), (17, -20.8, 118, 5.4))):
        c.add(beam(l, 4.9, 1.6, 7240+i).along((.25*math.cos(math.radians(a)), -.55, .8)).at(x, y, 26.6))
    # Third class: slatted seats, luggage above, an aisle down the middle.
    for s in (-1, 1):
        for i, x in enumerate((98, 79.5, 74.5, 55.5)):
            face = -1 if i % 2 == 0 else 1
            for y in (-15.4, 15.4):
                seat = blend(0, *[timbered(15, 2.7, 1.8, 7250+i+j, .3).at(0, -.8-3.0*j, 7.6) for j in range(3)], *[timbered(15, 1.6, 3.0, 7255+i+j, .3).at(0, .3, 10.4+3.6*j) for j in range(4)],
                             block(14.4, 8.6, 8, .3).at(0, -4.8, 0), block(14.4, 1.4, 24, .2).at(0, .5, 0))
                c.add(seat.rot(z=90*face*s).at(s*x, y, 27))
    c.add(case_(9, 4, 6.4, 7260).rot(z=20).at(-44, 13, 27.2), case_(7.4, 3.6, 5.4, 7261).rot(x=84, z=40).at(-40, 6, 29), helmet(3.0).rot(z=40, x=8).at(43, 15, 27.4), rifle(24, 0).rot(x=-88, z=66).at(-38, -4, 28.4), bag(13, 7.4, 5, 7262).rot(z=8).at(34, 18, 27.2), bag(13, 7.4, 5, 7263).rot(z=-4).at(21, 18.6, 27.2), bag(13, 7.4, 5, 7264).rot(z=3).at(27.4, 18.4, 31.4))
    return c, 270_000


def build_74(step=.24):
    c = Clay((-84, -31, 0), (84, 31, 113), step)
    c.brisk, c.last = True, []
    L, W, DECKZ, AX = 76.0, 26.0, 33.0, 61.0
    c.add(block(2*L, 34, DECKZ, .4), block(2*L, 2*W, 3.4, .3).at(0, 0, DECKZ-3.0))
    c.add([rivet(x, s*W, DECKZ-1.3, .5) for x in np.arange(-L+4, L, 5) for s in (-1, 1)])
    # Six coupled wheels, rods, cylinders, sand pipes and brakes.
    gear, r, z0 = [], 15.0, 15.0
    pin = V = (5.2*math.cos(-2.2), 5.2*math.sin(-2.2))
    spots = (-42, -8, 26)
    for x in spots:
        gear.append(wheel(r, 12, crank=-2.2).at(x, -.5, z0))
        gear.append(ball(2.4, 2.4, 2.4).at(x+pin[0], -3.8, z0+pin[1]))
        gear.append(slab(outline([(-1.4, 0), (1.4, 0), (2.2, 9), (.8, 17), (-1.4, 17), (-.2, 9)]), 3, .3).at(x+r+1.4, .4, 6))
    gear += [block(spots[2]-spots[0]+4, 1.9, 3.4, .4).at((spots[0]+spots[2])/2+pin[0], -4.6, z0+pin[1]-1.7), [lathe([(3, -1.3), (3, 1.3), (0, 1.6)]).rot(x=90).at(x+pin[0], -4.6, z0+pin[1]) for x in spots]]
    gear += [block(19, 12, 14, 2.4).at(58, 0, 9.5), [block(1.6, 13, 15, 2.6).at(x, 0, 9) for x in (49, 67)], [rivet(58+a, -6.1, 16.5+b, .55) for a in (-6, -2, 2, 6) for b in (-5, 5)]]
    gear += [rod((49, -3.6, 16), (30, -3.6, 16), 1.15), block(7, 4, 6, .5).at(37, -3, 13), slab(outline([(37, 14.4), (37, 17.6), (-8+pin[0], z0+pin[1]+1.7), (-8+pin[0], z0+pin[1]-1.7)]), 1.9, .3).at(0, -6.2, 0)]
    gear += [slab(outline([(30, 21), (50, 21), (50, 23), (30, 23)]), 2.4, .2).at(0, -2.4, 0), block(11, 8, 11, .6).at(-66, -1, 13), [block(12, 9, 1.6, .3).at(-66, -2, z) for z in (6, 15, 24)]]
    both(c, (17.0, gear))
    for e in (-L, L):
        buffers(c, e, 26, 19.5, W-1)
    # Boiler, smokebox and the plate skirts beneath them.
    R = 19.0

    def drum(x0, x1, rad, rows=()):
        def fn(x, y, z):
            q, t = np.hypot(y, z-F(AX)), np.arctan2(y, z-F(AX))
            h = F(0)
            for a in rows:
                h = h+dome(x-F(a), np.mod(t*F(rad), F(3.2))-F(1.6))
            return np.maximum(q-F(rad)-h-F(.08)*noise(x, y, z, 2.2, 2, 3), np.maximum(F(x0)-x, x-F(x1)))
        return Shape(fn, [x0, -rad-.8, AX-rad-.8], [x1, rad+.8, AX+rad+.8])
    c.add(drum(-36, 46, R), drum(45, 67, R+1.3, (47, 65)), [drum(x, x+2.2, R+.8) for x in (-20, -2, 16, 32)])
    c.add(Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(y)-F(12.5)-F(7.2)*smoothstep(33, 58, z), F(DECKZ-1)-z), np.maximum(np.maximum(z-F(AX), F(45)-x), x-F(67))), [45, -20, DECKZ-1], [67, 20, AX]), block(82, 27, 26, .3).at(5, 0, DECKZ-1))
    # Smokebox door with its straps, dogs and dart, and a number plate.
    door = [lathe([(16.6, 0), (16.6, 1.2), (15.6, 1.8), (13, 3.0), (7, 4.3), (0, 4.7)]), ring(16.6, .8).at(z=1.0)]
    door += [block(3.0, 3.4, 5.8, .4).rot(x=0).at(0, 0, 0)]
    for a in np.linspace(0, 2*np.pi, 10, endpoint=False):
        door.append(block(2.0, 3.6, 2.4, .3).rot(z=math.degrees(a)-90).at(17.2*math.cos(a), 17.2*math.sin(a), .4))
    c.add([d.rot(y=90).at(66.6, 0, AX) for d in door])
    c.add([rod((71.6, 0, AX), (71.8, 5.6*math.sin(a), AX+5.6*math.cos(a)), .75) for a in (.5, 3.5)], ball(1.7).at(71.6, 0, AX))
    c.add([block(1.4, 15, 2.2, .3).rot(x=0).at(70.4-abs(q)*.0, 7.4, AX-1.1+q) for q in (-7.5, 7.5)])
    c.add(blend(0, block(17, 1.6, 6, .3), number("No 74", 3.9, 14.5).at(0, -.8, 1)).rot(z=90).at(70.8, 0, AX+9.4))
    # Fittings along the top.
    c.add(lathe([(10, 0), (8.6, 1.6), (7.2, 4), (6.5, 8), (6.1, 20), (6.4, 25), (7.4, 27.4), (8.6, 28.2), (9.0, 30.4), (8.4, 32.2), (5.4, 32.2), (5.2, 27), (0, 27)]).at(56, 0, AX+19.0))
    c.add(lathe([(9.4, 0), (8.4, 2), (7.6, 5), (7.5, 11), (6.6, 14), (4.6, 16.4), (0, 17.4)], soft=1).at(24, 0, AX+R-2.4))
    c.add(block(13, 13, 5, 1).at(-7, 0, AX+R-2.6), lathe([(5.4, 0), (5.4, 5), (4.4, 6.4), (0, 7)]).at(-7, 0, AX+R+2))
    c.add([lathe([(1.7, 0), (1.7, 6), (2.3, 6.8), (2.3, 9), (1.2, 10), (0, 10)]).at(-26, y, AX+R-1.6) for y in (-3, 3)], rod((-26, 9, AX+R-5), (-26, 9, AX+R+7), 1.0), ball(1.6).at(-26, 9, AX+R+7.4))
    rail = [rod((-34, -R-1.8, AX+9.5), (62, -R-1.8, AX+9.5), .85), [rod((x, -R-1.8, AX+9.5), (x, -R+5, AX+9.5), .85) for x in (-20, 5, 32, 60)]]
    both(c, (0, rail))
    # Side tanks, riveted at the edges, with a nameplate and the wheel.
    T0, T1, TW, TH = -33.5, 34.0, 10.0, 31.5
    TX = (T0+T1)/2

    def tankskin(x, y, z):
        a, b = np.minimum(x+F((T1-T0)/2), F((T1-T0)/2)-x), np.minimum(z, F(TH)-z)
        e = np.minimum(np.minimum(a, b), np.abs(x-F(2)))
        run_ = np.where(b < np.minimum(a, np.abs(x-F(2))), x, z)
        riv = dome(e-F(1.7), np.mod(run_+F(90), F(2.9))-F(1.45))
        dent = F(-.5)*np.exp(-(((x-F(19))/F(6))**2+((z-F(14))/F(5))**2))
        return np.where(y < -TW/2+1.5, riv+F(.3)*(e < 3)+dent, F(0))
    both(c, (W-1-TW/2, [block(T1-T0, TW, TH, .7).carve(tankskin, .9).at(TX, 0, DECKZ), block(T1-T0+.6, TW+.4, 1.8, .4).at(TX, 0, DECKZ+TH-1.2), lathe([(3.2, 0), (3.2, 2), (3.6, 2.2), (3.6, 3), (0, 3.6)]).at(12, 1.6, DECKZ+TH)]))
    both(c, (W-1, badge(6.4, 13.4).at(19, -.6, DECKZ+16)))
    c.add([enamel("BARBARA", 25, 6.2, 3.7).at(0, -.6, DECKZ+13.4).rot(z=a).at(-15, s*(W-1), 0) for a, s in ((0, -1), (180, 1))])
    # Cab and bunker: plate sides with a cutaway, spectacle windows, half its roof gone.
    CX0, CX1, CT = -74.5, -34.5, 95.0
    rag = {-1: profile([(-90, 97), (-60, 97), (-57, 88), (-52, 90), (-49, 97), (-30, 97)], 7401, 1.3), 1: profile([(-90, 74), (-73, 78), (-68, 84), (-62, 82), (-57, 90), (-53, 97), (-30, 97)], 7402, 1.6)}
    cut_ = outline([(-60.5, DECKZ+19), (-60.5, DECKZ+1), (-47, DECKZ+1), (-47, DECKZ+19), (-44.6, DECKZ+22), (-43.6, DECKZ+27), (-43.6, CT-13), (-46.8, CT-9), (-58, CT-9), (-62, CT-13), (-62, DECKZ+24)])
    for s in (-1, 1):
        def side(x, y, z, s=s):
            a = y*F(s)
            edge = np.minimum(np.minimum(x-F(CX0), F(CX1)-x), z-F(DECKZ))
            riv = dome(edge-F(1.6), np.mod(np.where(edge == z-F(DECKZ), x, z)+F(90), F(2.9))-F(1.45))
            d = np.maximum((a-F(W-.6)-riv)*F(.8), F(W-3.4)-a)
            return np.maximum(d, np.maximum(np.maximum(F(CX0)-x, x-F(CX1)), np.maximum(F(DECKZ-.5)-z, z-np.minimum(rag[s](x), F(CT)))))
        c.add(Shape(side, [CX0, min(s*(W-3.4), s*W), DECKZ-.5], [CX1, max(s*(W-3.4), s*W), CT]))
        c.recess(slab(cut_, 9, .05).at(0, s*(W-2), 0))
        c.add([rod((x, s*(W+1.6), DECKZ+3), (x, s*(W+1.6), DECKZ+30), .7) for x in (-63.6, -42)], [rod((x, s*(W-1), z), (x, s*(W+1.6), z), .7) for x in (-63.6, -42) for z in (DECKZ+3, DECKZ+30)])
        def cove(x, y, z, s=s):
            a = y*F(s)
            q = np.hypot((a-F(W-16)), z-F(CT-2))-F(16.4)
            d = np.maximum(np.abs(q+F(1.1))-F(1.1), np.maximum(F(CT-3)-z, np.maximum(F(CX0-1.4)-x, x-F(CX1+1.6))))
            return np.maximum(d, z-np.minimum(rag[s](x)+F(6), F(CT+7.8)+F(1.2)*noise(x, F(0), F(s), 3, 3, 7410)))*F(.85)
        c.add(Shape(cove, [CX0-1.4, min(s*10, s*(W+1)), CT-3], [CX1+1.6, max(s*10, s*(W+1)), CT+9.5]))
    sheet = lambda u: F(CT-1)+F(10)*np.sqrt(np.maximum(F(1)-(u/F(W))**2, 0))
    torn_ = profile([(-30, 112), (4, 112), (9, 98), (14, 92), (19, 84), (30, 76)], 7415, 1.4)
    for x, seed, tops in ((CX1-1.4, 0, sheet), (CX0+1.4, 1, lambda u: np.minimum(sheet(u), torn_(u)))):
        c.add((panel(2*W-2, 2.8, tops, lambda a, z: dome(np.abs(a)-F(W-3), np.mod(z, F(2.9))-F(1.45)), lambda a, z: F(0)*a) & block(200, 200, 300, .1).at(0, 0, DECKZ-.5)).rot(z=90).at(x, 0, 0))
        for y in (-15.6, 15.6):
            if seed and y > 0:
                continue
            c.recess(slab(outline(disc(5.0)), 8, .05).rot(z=90).at(x, y, CT-9))
            c.add(slab(outline(disc(6.6), holes=[disc(5.0)]), 4.6, .3).rot(z=90).at(x, y, CT-9))
    # Bunker, coal, backhead with its gauges and regulator.
    c.add(block(13.5, 2*W-4, 27, .4).at(CX0+7, 0, DECKZ-.5), Shape(lambda x, y, z: z-F(DECKZ+27)-F(3.4)*np.exp(-((x-F(CX0+7))/F(6))**2)-F(.8)*noise(x, y, F(0), 2.4, 2, 3), [CX0+1, -W+3, DECKZ+22], [CX0+13, W-3, DECKZ+33]) & block(12.5, 2*W-6, 40, .3).at(CX0+7, 0, DECKZ))
    rng = np.random.default_rng(7420)
    c.add([stone(rng.uniform(2.4, 4.4), 3, 2.6, 7421+i).rot(*rng.uniform(-30, 30, 3)).at(CX0+rng.uniform(3, 12), rng.uniform(-20, 20), DECKZ+28.6+rng.uniform(-.5, 1.4)) for i in range(34)])
    c.add(block(7, 30, 38, 3).at(-38.6, 0, DECKZ), slab(outline(round_head(11, 7, 0)), 2, .3).rot(z=-90).at(-42.6, 0, DECKZ+5), [ring(1.9, .6).rot(y=90).at(-42.4, y, DECKZ+z) for y, z in ((-8, 30), (0, 33), (8, 30))], [lathe([(2.2, 0), (2.2, .8), (0, 1)]).rot(y=-90).at(-42, y, DECKZ+z) for y, z in ((-8, 30), (0, 33), (8, 30))],
          rod((-43, -5, DECKZ+24), (-43.6, 6, DECKZ+26.4), .9), rod((-41, -5, DECKZ+24), (-43, -5, DECKZ+24), 1.0), shovel(20).rot(x=-8, z=90).at(-58.6, 6, DECKZ))
    c.add([plank(48, 5.6, 1.5, 7440+i).rot(z=90).at(-58.6+5.6*i, 0, DECKZ-.4) for i in range(4)])
    # Lamps, tool box, bucket on the lamp iron.
    c.add([blend(0, block(5.4, 5.4, 7, .6), lathe([(1.6, 0), (1.6, 1), (.8, 2), (0, 2.2)]).at(z=6.8), lathe([(2.0, 0), (2.0, 1.1), (1.3, 1.1), (1.1, .5), (0, .5)]).rot(y=90).at(2.4, 0, 3.8)).at(70.6, y, DECKZ+.2) for y in (-19, 19)])
    c.add(crate(10, 7, 6, 7450).rot(z=90).at(52, -21.4, DECKZ), crate(10, 7, 6, 7451).rot(z=90).at(52, 21.4, DECKZ))
    # Shell splinters.
    for x, y, z, r_ in ((-38, -W, 78, 1.4), (-66, -W, 68, 1.7), (-52, W, 45, 1.3), (-40, W, 52, 1.8), (5, -W+.8, 58, 1.6), (12, W-.8, 42, 1.5), (28, W-.8, 56, 1.2)):
        c.cut(ball(r_, 2.2, r_).rough(.3, .9, int(z)).at(x, y, z))
    return c, 260_000


# --- 73 ---------------------------------------------------------------------

def chequer(lo, hi, seed, size=11.0):
    """Tiled hall floor, laid on the square with a border."""
    def fn(x, y, z):
        a, b = x/F(size), y/F(size)
        i, k = np.floor(a), np.floor(b)
        e = np.minimum(np.minimum(a-i, 1-(a-i)), np.minimum(b-k, 1-(b-k)))*F(size)+F(.1)*noise(x, y, F(0), 2, 2, seed)
        h = F(.18)*(np.mod(i+k, 2)*2-1)+(dice(i, k, seed)-F(.5))*F(.2)
        crack = (np.abs(noise(x, y, F(4), 17, 2, seed+2)) < .013)
        gone = dice(k, i, seed+3) < .05
        d = z-F(FLOOR_T)-h+F(.55)*(1-smoothstep(.2, .6, e))+F(.5)*crack+F(.6)*gone+F(.25)*gone*noise(x, y, F(2), 1.4, 2, seed)
        return np.maximum(d*F(.8), np.maximum(np.maximum(F(lo[0])-x, x-F(hi[0])), np.maximum(F(lo[1])-y, y-F(hi[1]))))
    return Shape(fn, [*lo, -2], [*hi, FLOOR_T+.8])


def levers(n=6, seed=0):
    """Signal frame, some pulled."""
    parts = [block(n*3.6+3, 6.4, 3.4, .4).at(0, 0, 0)]
    for i in range(n):
        lean = 1.0 if (i*5+seed) % 3 else -3.4
        x = (i-(n-1)/2)*3.6
        parts += [rod((x, -.4, 2.6), (x, -.4-lean, 13.4), .85), rod((x, -.4-lean, 13.2), (x, -.4-lean*1.14, 15.6), 1.05)]
    return blend(0, *parts)


def departures(w=46.0, h=30.0):
    """Board of trains that will not run."""
    rows = ("DEPARTURES", "ANTIOCH   CANCELLED", "ALEPPO    CANCELLED", "NICAEA       DELAYED", "HOME    NO SERVICE")
    parts = [block(w, 2.4, h, .4), slab(outline([(-w/2-1, 0), (w/2+1, 0), (w/2+1, h+1), (0, h+5.5), (-w/2-1, h+1)], holes=[[(-w/2+1.6, 1.6), (w/2-1.6, 1.6), (w/2-1.6, h-7.6), (-w/2+1.6, h-7.6)]]), 3.8, .3)]
    parts.append(slab(fitted(rows[0], w-9, 4.4), 1.6, .05).at(0, -2, h-5.6))
    parts += [slab(fitted(t, w-6, 2.7), 1.3, .05).at(0, -1.2, h-12.6-5*i) for i, t in enumerate(rows[1:])]
    return blend(0, *parts)


def build_73(step=.38):
    s = Depot(106, 70, 160, step, (11.7, 17.7, 11.7, 17.7))
    c = s.c
    c.add(chequer((-120, -90), (120, 90), 7301))
    W, SP = 46, 45
    skin, inner = stock(7311, 14.0, (43.5, 78)), plastered(7321, brick(7322), .02)
    # Street front: a tall gabled bay between two arcades, the right one shelled.
    wings = profile([(-108, 88), (-97, 88), (-92, 84), (-84, 88), (-66, 90), (-58, 96), (-36, 98), (38, 98), (46, 92), (54, 95), (62, 84), (68, 86), (76, 70), (83, 73), (90, 60), (97, 62), (108, 50)], 7331, 2.4)
    s.o("S", 0, panel(212, 4.8, wings, skin, inner))
    curve_ = lambda u: np.where(np.abs(u) < 27, F(131)+F(24)*np.sqrt(np.maximum(F(1)-(u/F(27.2))**2, 0)), F(126))
    hit = profile([(-41, 170), (11, 170), (15, 149), (20, 143), (24, 131), (29, 126), (33, 114), (41, 107)], 7332, 2.4)
    s.o("S", 0, panel(78, 7.6, lambda u: np.minimum(curve_(u), hit(u)), stock(7312, 14.0, (43.5, 100)), inner).at(0, -2.2, 0))
    t = np.linspace(-27, 8, 36)
    s.o("S", 0, coping(np.column_stack([t, 131+24*np.sqrt(np.maximum(1-(t/27.2)**2, 0))-.8]), 10.6, 3.2, 3).at(0, -2.2, 0), block(14, 10.6, 3, .4).at(-33, -2.2, 125))
    for u, h in ((-35.5, 126), (35.5, 109)):
        s.o("S", u, pier(9.4, h, 7340+int(u), 6.2).at(0, -2.8, 0))
    s.o("S", -35.5, finial(4.6).at(0, -2.6, 127.6))
    s.portal("S", 0, W, SP, seed=7341, wide=4.4)
    s.o("S", 0, [q.at(0, -5.6, 0) for q in cornice(62, 86, 3)], enamel("BLACKBELL JUNCTION", 58, 9.2, 5.6).at(0, -6.2, 92.6))
    s.o("S", 0, dial(15.5).at(0, -7.2, 124), surround(lambda w, sp, b=0: disc(w/2, 124), 31.6, 124, 3.0, 5.0, joint=2.7).at(0, -5.0, 0))
    for u in (-28.4, 28.4):
        s.o("S", u, badge(5.4, 9).at(0, -6.2, 113) if u < 0 else [])
    for u in (-92, -72, -52, 52, 72, 92):
        s.light("S", u, 13, 30, 19, 7350+int(u), shape=round_head, nx=3, pitch=6.4, gone=.12 if u < 0 else .45, wide=3.0)
        if u < 0:
            s.late("S", u, slab(outline(disc(4.6)), 15, .05).at(0, 0, 71))
            s.o("S", u, surround(lambda w, sp, b=0: disc(w/2, 71), 9.2, 71, 2.6, 6.4, joint=2.6).at(0, -.4, 0))
            s.screen("S", u, rod((0, .4, 66), (0, .4, 76), .7), rod((-5, .4, 71), (5, .4, 71), .7))
    for u, h in ((-102, 90), (-82, 85), (-62, 91), (-42.5, 96), (42.5, 90), (62, 81), (82, 69), (102, 52)):
        s.o("S", u, block(5.4, 8.4, h, .3).carve(lambda x, y, z: -F(.45)*(np.abs(np.mod(z, F(6.2))-F(3.1)) > 2.85)-F(.12)*noise(x, y, z, 1.6, 2, 7), .2).at(0, -.8, 0), block(7.6, 11, 9, .5).at(0, -.8, 0))
    s.o("S", -72, cornice(60, 80.4, 2.8))
    # Sides, each with a wide way out to the yard.
    west = profile([(-74, 88), (-60, 88), (-52, 82), (-46, 86), (-30, 88), (-12, 90), (10, 84), (20, 88), (28, 76), (38, 80), (46, 62), (54, 60), (60, 46), (74, 40)], 7360, 2.4)
    east = profile([(-74, 50), (-62, 60), (-52, 58), (-44, 68), (-30, 74), (-14, 82), (8, 86), (22, 84), (30, 94), (44, 98), (74, 98)], 7361, 2.4)
    for side, top, seed in (("W", west, 7362), ("E", east, 7366)):
        q = s.TURN[side][1]
        s.o(side, 0, panel(144, 4.8, lambda u, q=q, top=top: top(u*F(q)), stock(seed, 14.0, (43.5, 78)), plastered(seed+2, brick(seed+3), .02)))
        s.portal(side, 0, 45, 38, fanned=False, wide=4.2, step=False)
        for v in (-31, 31):
            s.o(side, v, pier(7, float(top(np.float32([v]))[0])-1.5, seed+v, 6.2).at(0, -1.2, 0))
    for side, v in (("W", -49), ("W", 49), ("E", -49)):
        s.light(side, v, 14, 24, 19, 7370+v, shape=round_head, nx=3, pitch=6.4, gone=.15 if side == "W" and v < 0 else .5, wide=3.0)
    s.piers([(-106, -70), (106, -70), (106, 70), (-106, 70)], {(-106, -70): 91, (106, -70): 49, (106, 70): 97, (-106, 70): 40}, 11, 7375)
    s.c.add(block(13.4, 13.4, 3, .4).at(-106, -70, 90), finial(4.4).at(-106, -70, 92.6))
    # Back wall: two stubs either side of the opening to the platforms.
    back = profile([(-108, 41), (-98, 45), (-90, 34), (-82, 37), (-74, 25), (-66, 28), (-56, 14), (-46, 17), (-40, 9)], 7380, 2.2)
    s.o("N", -74, panel(68, 4.8, lambda u: back(-u-F(74)), stock(7381, 14.0), plastered(7383, brick(7384), .02)))
    rear = profile([(30, 20), (38, 28), (46, 40), (54, 98), (108, 98)], 7385, 2.0)
    s.o("N", 72, panel(74, 4.8, lambda u: rear(-u+F(72)), stock(7386, 14.0, (43.5, 78)), plastered(7388, brick(7389), .02)))
    s.o("N", 80, enamel("TO THE FRONT", 42, 8, 4.6).at(0, -3.2, 58))
    # Iron columns against the sides carry the stumps of the shed roof.
    for side, v, l in (("W", -31, 25), ("W", 31, 17), ("E", -31, 15)):
        k = s.TURN[side][1]
        s.i(side, v, column(58, 2.9).at(0, -3.4, ZF), block(6, 6, 24, .4).at(0, -2.6, 60))
        w, q = s.wall(side, True)
        w.put(blend(0, spandrel(l, l, 3.0), block(l+3, 4.2, 2.6, .3).at(l/2-1, 0, -.4), *[rivet(x, -2, 1, .6) for x in np.arange(2, l, 3.6)]).rot(z=-90).at(q*v, -3, 83))
    # Signal gallery over iron columns whose heads spread to meet each other.
    X0, X1, Y0, Y1, TOP = 57.0, 104.0, 23.0, 68.5, 80.0
    posts = [(X0+2.6, Y0+2.6), (80.5, Y0+2.6), (X0+2.6, 47), (80.5, 47)]
    def vault(x, y, z):
        d = np.minimum(F(X1)-x, F(Y1)-y)
        for a, b in posts:
            d = np.minimum(d, np.hypot(x-F(a), y-F(b))-F(2.4))
        rib = F(.6)*(np.minimum(np.abs(np.mod(x-F(X0+2.6), F(10.45))-F(5.2)), np.abs(np.mod(y-F(Y0+2.6), F(10.7))-F(5.3))) > 4.6)
        under = F(62)+np.maximum(d, 0)*F(1.12)-rib
        return np.maximum(np.maximum((under-z)*F(.68), z-F(TOP-1.6)), np.maximum(np.maximum(F(X0)-x, x-F(X1)), np.maximum(F(Y0)-y, y-F(Y1))))
    c.add(Shape(vault, [X0, Y0, 60], [X1, Y1, TOP]), [column(64, 2.6).at(a, b, ZF) for a, b in posts])
    c.add([plank(X1-X0+2, 5.7, 2.4, 7390+i).at((X0+X1)/2, y, TOP-2) for i, y in enumerate(np.arange(Y0+2.6, Y1, 6.0))])
    c.add(block(X1-X0+1.6, 2.2, 5.2, .3).at((X0+X1)/2-.4, Y0-.2, TOP-5), block(2.2, Y1-Y0+1.6, 5.2, .3).at(X0-.2, (Y0+Y1)/2, TOP-5), [rivet(x, Y0-1.4, TOP-2.4, .6) for x in np.arange(X0+2, X1, 4)], [rivet(X0-1.4, y, TOP-2.4, .6) for y in np.arange(Y0+2, Y1, 4)])
    c.add([rod((x, Y0+.6, TOP-1), (x, Y0+.6, TOP+11.6), .9) for x in np.arange(X0+.6, X1, 7.6)], [rod((X0+.6, y, TOP-1), (X0+.6, y, TOP+11.6), .9) for y in np.arange(Y0+.6, 48, 7.6)], [rod((X0+.6, Y0+.6, TOP+z), (X1, Y0+.6, TOP+z), .85) for z in (6, 11.6)], [rod((X0+.6, Y0+.6, TOP+z), (X0+.6, 46.2, TOP+z), .85) for z in (6, 11.6)])
    s.i("E", 44, levers(6).at(0, -1.7, TOP))
    # Iron ladder from the hall to the open corner of the gallery.
    c.add([q.rot(z=-90).at(X0-2.6, 58.5, ZF) for q in ladder(TOP+9, 12.5, seed=7395)], [block(4, 3, 3, .4).at(X0-1.4, 58.5+p*5.8, z) for p in (-1, 1) for z in (TOP-5,)])
    c.add(column(64, 2.6).at(X0+2.6, 66, ZF))
    # Booking office in the front corners.
    for x, seed in ((-73, 7400), (73, 7404)):
        w = blend(0, timbered(56, 13, 15, seed), timbered(58.4, 15.4, 2.0, seed+1).at(z=14.6), *[slab(outline([(-6, 1.6), (6, 1.6), (6, 12.6), (-6, 12.6)], holes=[[(-5, 2.6), (5, 2.6), (5, 11.6), (-5, 11.6)]]), 1.4, .2).at(-21+14*i, -13.2, .4) for i in range(4)])
        s.i("S", x, w.at(0, .4, ZF))
        s.i("S", x, [blend(0, *[rod((a, 0, 0), (a, 0, 12.6), .75) for a in np.arange(-4.8, 5, 2.4)], block(13, 1.8, 1.8, .3).at(z=12), block(13, 1.8, 1.4, .3)).at(-14+28*i, -10, ZF+16.2) for i in range(2) if x < 0 or i == 0])
        s.i("S", x, enamel("TICKETS", 26, 6, 3.8).at(0, -1.8, 60 if x < 0 else 54))
    s.i("S", -73, case_(9, 4, 6, 7406).at(0, -16, ZF))
    s.i("W", 49, [q.at(0, 0, ZF) for q in luggage(7410)])
    s.i("E", -49, bench(27, 7412).at(0, .4, ZF))
    s.i("N", -78, bench(30, 7413).at(6, .4, ZF))
    c.add(departures_stand().at(-86, 47, ZF))
    c.add(crate(20, 15, 14, 7420).rot(z=6).at(88, 56, ZF), crate(13, 10, 9, 7421).rot(z=-12).at(88, 57, ZF+13.8), barrel(5.4, 14).at(70, 59, ZF), [q.rot(z=14).at(92, 36, ZF) for q in luggage(7425)])
    s.i("S", -36, trolley(7430).at(0, -.8, ZF))
    s.i("S", 35, lamp().scale(1.15).at(0, 1, 50), poster(9, 13, 7431).at(0, -.8, 26))
    c.add(heap(84, -36, 13, 10, 7, FLOOR_T, 7440), heap(97, -52, 7, 8, 6, FLOOR_T, 7441), heap(-52, 70, 11, 7, 5.5, FLOOR_T, 7442), heap(56, -81, 12, 5, 4, FLOOR_T, 7443), heap(38, 71, 8, 6, 5, FLOOR_T, 7444))
    c.add(beam(40, 5, 5, 7450).rot(x=78, z=30).at(94, -28, 5.4), plank(34, 4.6, 3, 7451).rot(z=-30, y=-11).at(72, -39, 6))
    s.o("S", -72, bench(30, 7455).at(0, -4.2, ZF))
    scars(s.wall("S")[0], 7456, 12, (-32, 100, 16, 100, -2.6))
    scars(s.wall("E")[0], 7457, 6, (-60, 60, 20, 70, -2.6))
    return s.finished(300_000)


def departures_stand():
    """The board on two iron posts, facing the hall."""
    return blend(0, departures().at(0, 0, 21), *[column(24, 2.2).at(x, .6, 0) for x in (-17, 17)], block(44, 5, 2, .4))


BUILDINGS = {69: ("69_rail_station", build_69), 70: ("70_rail_freight_shed", build_70), 71: ("71_rail_water_tower", build_71), 73: ("73_rail_grand_concourse", build_73)}
TRAINS = {72: ("72_rail_bombed_carriage", build_72), 74: ("74_rail_steam_shunter", build_74)}


# --- output -----------------------------------------------------------------

def sculpt(build, *args):
    c, triangles = build(*args)
    c.finish()
    c.add(getattr(c, "last", []))
    return c, c.solid(triangles)


def whole(body, base=0.0, chips=60.0):
    """Trim level at base and set down on the bed. Only loose chips of rubble may go."""
    body, *rest = sorted(body.trim_by_plane([0, 0, 1], base).translate([0, 0, -base]).decompose(), key=lambda m: -m.volume())
    lost = [(round(m.volume()), [round(v) for v in m.bounding_box()]) for m in rest if m.volume() > chips]
    return body, lost


def make(n):
    start = time.time()
    name, build = {**BUILDINGS, **TRAINS}[n]
    c, solid = sculpt(build)
    if n == 73:         # haunches under the flat crown of the front arch, tied to its ring
        for shape in (((3.6, 45.2), (12.6, 36.2), (12.6, 45.2)), ((11.8, 37), (12.4, 36.1), (14.6, 36.1), (14.6, 38))):
            for k in (-1, 1):
                solid += md.Manifold.hull_points(np.array([(k*x+.3, y, z) for x, z in shape for y in (-72.2, -68.2)], float))
        solid += md.Manifold.cube([2.2, 1.2, 1.4]).translate([-15.4, -72.2, 35.8])
    loose = [i for i in c.islands() if i[2] > 0]
    if loose:
        print(f"[!!] {name}: starts in mid-air at {loose}")
    jobs = [(name+".stl", 0.0)]+([(os.path.join(FLOORLESS, name+"_floorless.stl"), LEVEL)] if n in BUILDINGS else [])
    for path, base in jobs:
        body, lost = whole(solid, base)
        info = export_stl(body, path)
        compact(info["path"])
        print(f"[OK] {os.path.basename(path)} {info['triangles']:,} tris | WT={info['watertight']} | {info['dims_mm']} | within {c.tolerance:.3f} mm | {time.time()-start:.0f}s | left off: {lost}", flush=True)


def pack():
    """Both editions of the set, the train on its own, and the kit ZIPs."""
    from build_kit_zips import build_master_zips
    names = [name for _, (name, _) in sorted({**BUILDINGS, **TRAINS}.items())]
    built = [name for name, _ in BUILDINGS.values()]
    for folder, bare in ((OUT_DIR, False), (FLOORLESS, True)):
        for zip_, wanted in (("blackbell_junction.zip", names), ("blackbell_platform.zip", names[3:])):
            path = os.path.join(folder, zip_)
            with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
                for n in wanted:
                    n += "_floorless.stl" if bare and n in built else ".stl"
                    z.write(os.path.join(FLOORLESS if "_floorless" in n else OUT_DIR, n), n)
            print(f"Packaged {len(wanted)} STLs -> {os.path.relpath(path, OUT_DIR)} ({os.path.getsize(path)/2**20:.2f} MB)")
    path = os.path.join(FLOORLESS, "buildings.zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for n in sorted(os.listdir(FLOORLESS)):
            if n.endswith("_floorless.stl"):
                z.write(os.path.join(FLOORLESS, n), n)
    build_master_zips()


if __name__ == "__main__":
    if "--pack" in sys.argv:
        pack()
        sys.exit()
    for i in {**BUILDINGS, **TRAINS}:
        if len(sys.argv) < 2 or str(i) in sys.argv[1:]:
            make(i)
