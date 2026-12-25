#!/usr/bin/env python3
"""Basilica of the Iron Word (121-123), sculpted, and the two door barricades (132-133).

Round arches here lean no more than 57 degrees from upright at the crown, and the dome is
the Orthodox helmet shape, so both print without supports.
"""
import math
import sys

import numpy as np

from deep_cut import crate, fitted, helmet, lantern, pick, poster, rat, shovel
from iron_knell import Stage, candle, plank, saint, scroll, skull
from iron_knell_warband import rifle
from sculpt import F, Clay, Shape, ball, blend, block, lancet, lathe, noise, outline, ring, rod, slab, smoothstep, wire
from street_sculpt import (GATE, TOP1, TOP2, ZF, House, bedroll, bench, cases, counter, drawers, floorplan, jar, patriarch, point_cap, scars_on, stepped, table, timbered)
from townhouse import FLOOR_T, H_FLOOR1, H_FLOOR2
from townhouse_sculpt import balustrade, bags_on, blast, bookcase, dice, dresser, heap, make, masonry, panel, plastered, profile, slabs

BA = (81.5, 73.5)
BA_MAGS = [(-81.5, -73.5), (0.0, -73.5), (81.5, -73.5), (-81.5, 73.5), (0.0, 73.5), (81.5, 73.5)]
BA_STAIR = ("N", 8.0, -50.5)
PORTAL = (44, 29)
LEAN = 57
R_OUT, R_IN = 36.0, 30.8


def rounded(w, spring, bottom=0.0, lean=LEAN):
    """Semicircular arch whose very crown is drawn up to a shallow point so it bridges nothing."""
    return lancet(w, spring, bottom, lean, 1-math.cos(math.radians(lean)))


def void(w, spring, z, deep=16.0):
    return slab(outline(rounded(w, spring)), deep, .05).at(0, 0, z)


def voussoirs(w, spring, lo, hi, thick, sill=0.0, n=9):
    """Arch ring cut into wedge stones."""
    body = slab(outline(rounded(w+2*hi, spring, -sill), holes=[rounded(w+2*lo, spring, -9)]), thick, .3)

    def joint(x, y, z):
        a = np.arctan2(z-F(spring), x)*F(n/math.pi)
        up = np.where(z > spring, np.abs(a-np.round(a))*F(math.pi/n*(w/2+hi)), np.abs(np.mod(z, F(6.2))-F(3.1)))
        return -F(.6)*(up < .32)+F(.12)*noise(x, y, z, 1.4, 2, int(w))
    return body.carve(joint, .3)


def transenna(w, spring, thick=1.9):
    """Pierced stone window screen."""
    inside = outline(rounded(w+.8, spring, -.5))

    def fn(x, y, z):
        r = np.round(z/F(4.3))
        u = x/F(5.0)+F(.5)*np.mod(r, 2)
        hole = F(1.75)-np.hypot((u-np.round(u))*F(5.0), z-r*F(4.3))
        return np.maximum(np.maximum(inside(x, z), np.abs(y)-F(thick/2)), hole)
    return Shape(fn, [-w/2-.4, -thick/2, -.5], [w/2+.4, thick/2, spring+w*.65])


class Church(House):
    def light(s, side, pos, w, spring, z, seed=1, screen=True):
        s.late(side, pos, void(w, spring, z))
        s.o(side, pos, voussoirs(w, spring, -.1, 2.7, 6.4, 1, 7).at(0, -.4, z), block(w+8, 7.2, 3, .4).rough(.18, 2, seed).at(0, -.5, z-3))
        if screen:
            w_, q = s.wall(side)
            s.c.last.append(transenna(w, spring).at(q*pos, .4, z).rot(z=w_.turn).at(*w_.spot))

    def portal(s, side, pos, w, spring, step=True, orders=2):
        s.late(side, pos, void(w, spring, 2.2))
        s.o(side, pos, voussoirs(w, spring, -.1, 2.6, 6.6).at(0, -.6, 0), voussoirs(w, spring, 2.2, 5.4, 4.4, n=13).at(0, -2, 0))
        if orders > 2:
            s.o(side, pos, voussoirs(w, spring, 5.2, 7.8, 3.0, n=17).at(0, -2.2, 0))
        for p in (-1, 1):
            # Column with a basket capital on each jamb.
            x = p*(w/2+3.4)
            s.o(side, pos, lathe([(2.9, 0), (2.9, 1.6), (2.1, 2.6), (1.7, 3.6), (1.7, spring-6), (2.1, spring-5.4), (1.8, spring-4.8), (3.1, spring-1.4), (3.3, spring-.6), (3.3, spring+.8), (0, spring+.8)]).carve(
                lambda a, b, z: -F(.35)*(np.abs(np.sin(np.arctan2(b, a)*F(5)+z*F(1.1))) < .22)*(z > spring-5)*(z < spring-1.2)-F(.3)*(np.abs(np.mod(np.arctan2(b, a)*F(3/math.pi)+z*F(.16), F(1))-F(.5)) < .1)*(z > 4)*(z < spring-6.4), .3).at(x, -3.4, 0))
        if step:
            s.o(side, pos, block(w+14, 6.4, 1.9, .5).rough(.3, 3, 8).at(0, -3.4, 0))

    def lesenes(s, side, spots, z0, z1, seed):
        """Pilaster strips joined by a blind arcade under the cornice."""
        s.o(side, 0, [block(5, 3.6, z1-z0, .3).rough(.15, 2, seed+i).at(s.TURN[side][1]*u, -2.2, z0) for i, u in enumerate(spots)])

    def lombard(s, side, z, seed, runs):
        """Band of small round arches on brackets."""
        q = s.TURN[side][1]
        for a, b in runs:
            n = max(1, round((b-a)/6.2))
            p = (b-a)/n
            holes = [rounded(p-1.9, 2.0, -3)+[(i+.5)*p, 0] for i in range(n)]
            strip = outline([(0, 0), (b-a, 0), (b-a, 6.4), (0, 6.4)], holes=holes)
            x = min(q*a, q*b)
            s.o(side, 0, slab(strip, 3.4, .25).at(x, -2.2, z-6.2))

    def cornice(s, high, z, seed, sides="SENW", skip=None):
        for side in sides:
            l = s.length(side)
            s.o(side, 0, Shape(lambda x, y, r, l=l: np.maximum(np.maximum(np.abs(x)-F(l/2), -y-F(2.4)-np.clip((r-F(z))*F(.9), 0, 2.4)-F(.4)*(np.abs(r-F(z+3)) < .5)), np.maximum(y, F(z)-r))*F(.8)-F(.12)*noise(x, y, r, 2.5, 2, seed),
                               [-l/2, -5.4, z], [l/2, 0, high]))


def curved(c, high, seed, windows, cap=None, crown=0.0):
    """The apse: a half drum of ashlar on the east wall."""
    cx = BA[0]
    stone_, inner = masonry(seed), plastered(seed+1, masonry(seed+2), .06)

    def fn(x, y, z):
        r = np.hypot(x-F(cx), y)
        u = np.arctan2(y, x-F(cx))*F(R_OUT)
        rib = F(1.5)*(np.abs(np.mod(u+F(100*7.54+7.54), F(15.08))-F(7.54)) < 2.0)
        band_ = np.clip(F(2.4)-np.abs(z-F(high-1.6))*F(.8), 0, 2.2)
        trim = np.maximum(rib, band_)
        out = r-F(R_OUT-.6)-np.where(trim > 0, trim, stone_(u, z))
        return np.maximum(np.maximum(out*F(.75), (F(R_IN)-r-inner(u, z))*F(.75)), np.maximum(F(cx-1)-x, z-F(high)))
    c.add(Shape(fn, [cx-1, -R_OUT-3, 0], [cx+R_OUT+3, R_OUT+3, high]))
    for a in windows:
        t = math.radians(a)
        q = Stage(c, cx+33.6*math.cos(t), 33.6*math.sin(t), 0, 90+a)
        yield q


# --- church furniture --------------------------------------------------------

def icon(w=9.0, h=13.0, seed=0):
    """Painted panel in a gabled frame, for a wall facing -y, base at z = 0."""
    frame = slab(outline([(-w/2, 0), (w/2, 0), (w/2, h*.78), (0, h), (-w/2, h*.78)], holes=[[(-w/2+1, 1), (w/2-1, 1), (w/2-1, h*.74), (0, h*.74+w*.4-1.3), (-w/2+1, h*.74)]]), 2.4, .2)
    back = slab(outline([(-w/2+.4, .4), (w/2-.4, .4), (w/2-.4, h*.77), (0, h*.96), (-w/2+.4, h*.77)]), 1.2, .1)
    robe = lathe([(w*.3, 1.2), (w*.27, h*.36), (w*.12, h*.5), (0, h*.52)], .45)
    halo = [lathe([(w*.24, 0), (w*.24, .9), (0, .9)]).rot(x=90).at(0, -.3, h*.6), ball(w*.12, 1.0, w*.15).at(0, -1.1, h*.6)]
    return blend(0, frame, back, robe.at(0, -.4, 0), *halo)


def standing_light(h=15.0, seed=0):
    """Tall church candlestick."""
    return blend(.1, lathe([(2.4, 0), (2.4, .8), (1.0, 1.9), (.75, h*.4), (1.25, h*.45), (.75, h*.5), (.75, h*.84), (2.0, h*.94), (2.1, h), (0, h)]), candle(4.6, 1.1, seed).at(0, 0, h-.3))


def pew(l=26.0, seed=0):
    """Seat along x, back at +y."""
    end = outline([(-3.4, 0), (3.2, 0), (3.6, 12), (2.0, 13), (1.2, 8), (-3.4, 6.6)])
    return blend(0, timbered(l, 1.4, 11, seed).at(0, 3.3, 0), block(l, 5.4, 5.4, .3).at(0, .2, 0), *[slab(end, 1.8, .25).rot(z=90).at(p*l/2, 0, 0) for p in (-1, 1)])


def font_():
    return lathe([(5, 0), (5, 1.2), (3.8, 2), (2.4, 3.2), (2.2, 6), (3.0, 7), (5.6, 10.2), (6, 11), (6, 13), (5, 13), (4.4, 11.4), (0, 11)]).carve(lambda x, y, z: -F(.4)*(np.abs(np.sin(np.arctan2(y, x)*F(4))) < .12)*(z > 7), .2)


def altar():
    """Steps, an altar with saints in its front, tabernacle and lights. Faces -y."""
    parts = [block(40, 25, 1.6, .3).rough(.15, 3, 1), block(34, 20, 1.6, .3).rough(.15, 3, 2).at(0, 1, 1.5), block(25, 11, 12, .3).rough(.12, 2, 3).at(0, 2, 3), block(28, 13.4, 2, .4).rough(.12, 2, 4).at(0, 2, 14.6)]
    parts += [slab(outline(rounded(5.4, 5, 0), holes=[rounded(3.6, 5, .9)]), 1.6, .15).at(x, -3.8, 4.4) for x in (-9, -3, 3, 9)]
    parts += [block(9, 6, 7, .3).at(0, 4, 16), slab(outline([(-5.4, 0), (5.4, 0), (0, 5)]), 7, .3).at(0, 4, 22.8), patriarch(9, 1.8, True).at(0, 4, 26.4), slab(outline(rounded(4.4, 3, 0)), 1.2, .2).at(0, .8, 17)]
    parts += [candle(5.4-abs(x)*.12, 1.1, int(x+20)).at(x, 1.2, 16.2) for x in (-11, -8, 8, 11)]
    return parts


# --- 121 --------------------------------------------------------------------

def build_121(step=.31):
    h = Church(*BA, H_FLOOR1, step, over=(7, 10, 37, 8))
    c = h.c
    c.add(slabs((-83.6, -75.6), (83.6, 75.6), 2101), Shape(lambda x, y, z, f=slabs((78, -37), (119, 37), 2102): np.maximum(f(x, y, z), np.hypot(x-F(BA[0]), y)-F(35.4)), [82, -36, -2], [118, 36, FLOOR_T+.8]))
    h.shell(2103, cover=.06)
    h.cornice(H_FLOOR1+1, 71.5, 5)
    # West front.
    h.portal("W", 0, *PORTAL, orders=3)
    for y in (-50, 50):
        h.light("W", y, 14, 13, 24, int(y+60))
    h.lesenes("W", (-34, 34), 0, 72, 2104)
    h.lombard("W", 71.6, 1, [(-67.6, -37), (-31, 31), (37, 67.6)])
    h.o("W", 0, patriarch(12.5, 2.4, True).at(0, -3.4, 58.2))
    # South, with a side door, a window and a shell hole.
    h.portal("S", 30, 33, 27)
    h.light("S", -46, 20, 14, 22, 11)
    h.lesenes("S", (-24, 58), 0, 72, 2105)
    h.lombard("S", 71.6, 2, [(-75.6, -27), (-21, -5.6), (5.6, 55), (61, 75.6)])
    h.cut("S", -10, blast(7.5, 2106, 3).at(0, 0, 48))
    h.portal("N", 34, 33, 27)
    h.light("N", -18, 13, 12, 42, 12)
    h.lesenes("N", (-34, 60), 0, 72, 2107)
    h.lombard("N", 71.6, 3, [(-75.6, -37), (-31, -5.6), (5.6, 57), (63, 75.6)])
    for y in (-54, 54):
        h.light("E", y, 12, 13, 24, int(y+80))
    h.late("E", 0, void(55, 27, 2.2, 13))
    w_, _ = h.wall("E", True)
    w_.put(voussoirs(55, 27, -.1, 3.4, 2.6, n=15).at(0, -.7, 0), voussoirs(55, 27, 3.2, 5.4, 1.8, n=21).at(0, -.5, 0))
    for q in curved(c, H_FLOOR1+1, 2108, (-48, 0, 48)):
        q.add(voussoirs(12, 14, -.1, 2.6, 7, 1, 7).at(0, -.8, 24), block(20, 7.4, 3, .4).at(0, -.8, 21))
        q.recess(void(12, 14, 24, 11))
        c.last.append(transenna(12, 14).rot(z=q.turn).at(q.spot[0], q.spot[1], 24))
    for side, box in (("S", (-76, 10, 8, 60)), ("W", (-70, 70, 8, 62)), ("N", (-76, 10, 8, 60))):
        scars_on(h, side, ord(side)+7, 8, box)
    h.piers(BA_MAGS, H_FLOOR1+1, 11.4, seed=2110)
    # Iconostasis: three gates, four saints, and a row of icons under a scalloped head.
    iw = Stage(c, 56, 0, 0, -90)      # faces west, into the nave; x here is -y in the world
    lobes = lambda u: np.where(np.abs(u) < 16, F(47)+np.sqrt(np.maximum(F(256)-u*u, 0))*F(.62), F(43)+F(4.2)*np.sqrt(np.maximum(1-(np.mod(np.abs(u)-F(16), F(13.6))/F(6.8)-1)**2, 0)))
    wood = lambda u, z: F(.1)*noise(u, z*F(.1), F(3), .7, 2, 5)-F(.45)*(np.abs(np.mod(z, F(14.2))-F(.4)) < .3)
    iw.add(panel(137, 3.6, lambda u: lobes(u).astype(F), wood, wood))
    for u, wd, sp in ((0, 30, 17), (-44, 19, 18), (44, 19, 18)):
        iw.add(voussoirs(wd, sp, -.1, 2.2, 5.4, n=9).at(u, 0, 0))
        iw.recess(void(wd, sp, 2.2, 10).at(u, 0, 0))
    iw.add([lathe([(1.7, 0), (1.7, 1.6), (1.1, 2.4), (1.2, 36), (1.9, 38.6), (1.9, 40), (0, 40)]).carve(lambda a, b, z: -F(.35)*(np.abs(np.mod(np.arctan2(b, a)/F(math.pi)+z*F(.14), F(1))-F(.5)) < .13)*(z > 3)*(z < 36), .3).at(u, -2.2, 0) for u in (-67, -58, -30.6, -18.8, 18.8, 30.6, 58, 67)])
    iw.add([saint().scale(.92).at(u, -2.4, 13) for u in (-24.7, 24.7)], [block(9, 6.4, 13, .3).rough(.12, 2, 9).at(u, -1.6, 0) for u in (-24.7, 24.7)], [icon(8, 11, i).at(u, -1.9, 24) for i, u in enumerate((-62.6, 62.6))])
    iw.add(block(136, 5, 1.6, .3).at(0, 0, 40.4))
    iw.add([icon(8.4, 11, i).rot(z=180).at(u, 1.6, 26) for i, u in enumerate((-24.7, 24.7))])
    iw.add(patriarch(12, 2.4, True).at(0, 0, 56.2))
    Stage(c, 97, 0, FLOOR_T-.3, -90).add(altar())
    # Nave.
    h.stair(*BA_STAIR, seed=2111)
    for i, (x, y, a) in enumerate(((-30, -30, 90), (-14, -30, 90), (2, -34, 97), (-46, -30, 90))):
        c.add(pew(27, 2120+i).rot(z=-a).at(x, y, ZF))
    c.add(font_().at(-62, 16, ZF), [standing_light(15, i).at(46.5, y, ZF) for i, y in enumerate((-13.5, 13.5))])
    h.i("W", -42, crate(13, 8, 8, 2130).at(-8, -4.8, FLOOR_T-.2), crate(10, 7, 6, 2131).rot(z=9).at(-8, -4.6, FLOOR_T+8.2))
    h.i("W", 36, icon(9, 13, 4).at(0, -.8, 26), standing_light(12, 5).at(0, -4, ZF))
    h.i("S", -70, [rifle(24, 0).rot(x=-6, y=a).at(u, -4.4, FLOOR_T) for u, a in ((-3, 3), (2, 6))])
    h.i("S", -14, poster(9, 12, 6).at(0, -.5, 22))
    h.i("E", -54, counter(17, 12, 6, 2132, [(jar(4), -4, 0), (candle(3.4, 1, 3), 2, 0), (skull(1.7), 5.6, 0)]).at(0, -4.6, ZF))
    h.i("E", 56, dresser(17, 13, 2133).at(0, .3, ZF))
    c.add(heap(-8, -64, 11, 5.4, 5, FLOOR_T, 2134), rat().rot(z=130).at(18, -12, FLOOR_T))
    bags_on(c, (-60, -81), (-32, -81), -.8, 2135, 3)
    return h.done(310_000, (), BA_MAGS, H_FLOOR1)


# --- 122 --------------------------------------------------------------------

def build_122(step=.31):
    h = Church(*BA, H_FLOOR2, step, over=(7, 8, 37, 8))
    c = h.c
    atrium = (-30, 40, -33, 25)
    c.add(floorplan(83.6, 75.6, [h.well(*BA_STAIR), atrium])(2201))
    south = profile([(-82, TOP2), (12, TOP2), (15, 58), (20, 48), (25, 28), (33, 17), (46, 14), (58, 18), (64, 34), (67, 52), (70, TOP2), (82, TOP2)], 2202, 2.4)
    h.shell(2203, dict(S=south, E=lambda u: np.full_like(u, TOP2)), cover=.05)
    h.cornice(H_FLOOR2+1, 67.6, 6, "ENW")
    h.c.add(Shape(lambda x, y, z: np.maximum(np.maximum(F(-81.5)-x, x-F(9)-F(1.5)*noise(z, y, F(1), 2.5, 2, 3)), np.maximum(-y-F(75.9)-np.clip((z-F(67.6))*F(.9), 0, 2.4), np.maximum(y+F(73.5), F(67.6)-z)))*F(.8)-F(.12)*noise(x, y, z, 2.5, 2, 6), [-81.5, -79, 67.6], [11, -73.5, 73]))
    # Triple arcade over the west door.
    for y, w, s in ((0, 19, 1), (-23, 15, 2), (23, 15, 3)):
        h.light("W", y, w, 15, 19, s)
    h.light("W", 55, 13, 15, 19, 4)
    h.lesenes("W", (-36, 36), 0, 68, 2204)
    h.lombard("W", 67.8, 4, [(-67.6, -39), (-33, 33), (39, 67.6)])
    h.light("S", -46, 19, 15, 20, 5)
    h.lesenes("S", (-24,), 0, 68, 2205)
    h.lombard("S", 67.8, 5, [(-75.6, -27), (-21, -5.6)])
    for x, s in ((-22, 6), (24, 7), (50, 8)):
        h.light("N", x, 15, 15, 20, s)
    h.lesenes("N", (-40, 37), 0, 68, 2206)
    h.lombard("N", 67.8, 6, [(-75.6, -43), (-37, -5.6), (5.6, 34), (40, 75.6)])
    for y in (-54, 54):
        h.light("E", y, 13, 15, 20, int(y+90))
    scars_on(h, "S", 55, 7, (-76, 6, 8, 60))
    scars_on(h, "N", 56, 6, (-76, 76, 8, 60))
    h.piers(BA_MAGS, H_FLOOR2+1, 11.4, seed=2210)
    # Half dome over the apse, solid above a 45-degree soffit, tiled and ribbed.
    for q in curved(c, 17.0, 2211, ()):
        pass
    cx = BA[0]

    def conch(x, y, z):
        rho = np.hypot(x-F(cx), y)
        ang = np.arctan2(y, x-F(cx))
        t = np.clip((z-F(16))/F(34), 0, 1)
        r = F(R_OUT+.8)*np.sqrt(np.maximum(1-t*t, 0))
        v = (z-F(16))/F(4.2)
        k = np.floor(v)
        u = ang*F(14/math.pi)+F(.5)*np.mod(k, 2)
        tile = F(.9)-F(.8)*(v-k)-F(.5)*(np.abs(u-np.round(u)) > .46)
        d = (np.hypot(rho/F(R_OUT+.8), t)-1)*F(30)-tile
        return np.maximum(np.maximum(d*F(.8), np.minimum(F(R_IN)-(z-F(16))-rho, F(9))*F(.7)), np.maximum(F(cx-1)-x, F(16)-z))
    c.add(Shape(conch, [cx-1, -R_OUT-3, 16], [cx+R_OUT+3, R_OUT+3, 53]))
    h.o("E", 0, icon(11, 15, 3).at(0, -2.8, 52.5))
    # Gallery rails and stair.
    h.rails(*BA_STAIR, seed=2212)
    x0, x1, y0, y1 = atrium
    for a, b, l, t in (((x0+x1)/2, y0-2, x1-x0+6, 0), ((x0+x1)/2, y1+2, x1-x0+6, 0), (x0-2, (y0+y1)/2, y1-y0, 90), (x1+2, (y0+y1)/2, y1-y0, 90)):
        c.add(balustrade(l, int(a+b+99)).rot(z=t).at(a, b, ZF))
    h.climb("W", -44)
    # Gallery: choir stalls, sacristy, scriptorium and a gun position.
    h.i("E", -20, bookcase(22, 40, 2220).at(0, .3, ZF))
    h.i("E", 4, bookcase(20, 36, 2221).at(0, .3, ZF))
    h.i("E", 27, drawers(18, 20, 2222, 4, 4).at(0, .3, ZF))
    h.i("N", 24, dresser(20, 13, 2223).at(0, .3, ZF))
    h.i("N", 64, crate(12, 8, 7.5, 2224).at(0, -4.6, FLOOR_T-.2))
    h.i("W", 0, bench(20, 2225).at(0, -2, ZF))
    h.i("S", -18, saint().scale(1.1).at(0, -4, 9), block(9, 8, 9.4, .3).rough(.15, 2, 3).at(0, -4, ZF-.3), [standing_light(11, i).at(p*8, -4, ZF) for i, p in enumerate((-1, 1))])
    h.i("S", -70, lantern().at(0, -3.9, 46))
    h.i("S", -46, [pew(22, 2226).at(0, -5, ZF)])
    bags_on(c, (28, -72.8), (64, -72.8), 14.4, 2227, 2)
    c.add(heap(62, -58, 10, 8, 5.4, FLOOR_T, 2228), plank(27, 4.4, 3, 2229).rot(z=-30, y=-13).at(51, -52, 6.2), crate(12, 7, 6.5, 2230).rot(z=-16).at(27, -62, FLOOR_T-.2), helmet(2.9).rot(z=20).at(27, -62, FLOOR_T+6.8))
    c.add(cases([(38, -61, 20), (42, -58, 100), (36, -55, 160), (47, -62, 60)]))
    return h.done(310_000, BA_MAGS, BA_MAGS, H_FLOOR2)


# --- 123 --------------------------------------------------------------------

HELM = np.array([(1.0, 0), (1.035, .12), (1.03, .26), (.985, .42), (.90, .58), (.77, .74), (.60, .90), (.42, 1.05), (.27, 1.19), (.18, 1.32), (.15, 1.42)])


def build_123(step=.32):
    h = Church(*BA, 152, step, over=(7, 7, 7, 7))
    c = h.c
    hatch = (-78, -57, -55, -33)
    dx, high, ap = 12.0, 31.0, 49.5
    c.add(Shape(lambda x, y, z, f=slabs((-83.6, -75.6), (83.6, 75.6), 2301): np.maximum(f(x, y, z), np.maximum(-np.maximum(np.maximum(F(hatch[0])-x, x-F(hatch[1])), np.maximum(F(hatch[2])-y, y-F(hatch[3]))), F(21)-np.hypot(x-F(dx), y))), [-83.6, -75.6, -2], [83.6, 75.6, FLOOR_T+.8]))
    # Parapets: battlements, a scalloped west gable with a bell, and a torn south-east corner.
    crenel = lambda lo, hi, p=15.0, gap=5.6: lambda u: np.where(np.abs(np.mod(u+F(p/2), F(p))-F(p/2)) < gap/2, F(lo), F(hi))
    torn_ = profile([(14, 60), (20, 17), (30, 9), (46, 7), (62, 10), (82, 13)], 2302, 2.0)
    h.o("S", 0, panel(2*BA[0], 4.8, lambda u: np.minimum(crenel(12, 20)(u), torn_(u)), masonry(2303), masonry(2304)))
    h.o("N", 0, panel(2*BA[0], 4.8, crenel(12, 20), masonry(2305), masonry(2306)))
    east = profile([(-74, 13), (-60, 9), (-48, 12), (-38, 60), (74, 60)], 2307, 2.0)
    h.o("E", 0, panel(2*BA[1], 4.8, lambda u: np.minimum(crenel(12, 20)(u), east(u)), masonry(2308), masonry(2309)))
    lobe = lambda u: np.where(np.abs(u) < 17, F(29)+np.sqrt(np.maximum(F(289)-u*u, 0)), np.where(np.abs(u) < 41, F(18)+np.sqrt(np.maximum(F(144)-(np.abs(u)-F(29))**2, 0)), crenel(12, 20)(u)))
    h.o("W", 0, panel(2*BA[1], 4.8, lambda u: lobe(u).astype(F), masonry(2310), plastered(2311, masonry(2312), .02)))
    h.late("W", 0, void(15, 12, 13))
    h.o("W", 0, voussoirs(15, 12, -.1, 3, 6.6, 1, 7).at(0, -.4, 13), block(24, 7.4, 3, .4).at(0, -.5, 10), block(7, 6.8, 5, .4).at(0, 0, 44.6), patriarch(17, 3, True).at(0, 0, 48.6))
    from iron_knell import bell
    h.o("W", 0, bell(5.6, 10).at(0, .3, 12.8))
    for y in (-29, 29):
        h.o("W", y, icon(10, 14, int(y+40)).at(0, -2.7, 9))
    h.piers(BA_MAGS, 24, 11.4, seed=2320)
    c.add([point_cap(13.6, 8, i).at(x, y, 23.8) for i, (x, y) in enumerate(BA_MAGS)])
    # Drum.
    skin = masonry(2330)
    ca, sa = math.cos(math.radians(45)), math.sin(math.radians(45))

    def faces(x, y):
        x = x-F(dx)
        k = np.round(np.arctan2(y, x)/F(math.pi/4))*F(math.pi/4)
        co, si = np.cos(k), np.sin(k)
        return x*co+y*si, y*co-x*si, k

    def drum(x, y, z):
        n, u, k = faces(x, y)
        flare = np.clip((z-F(high-5))*F(.9), 0, 3.4)
        corner = F(1.3)*(np.abs(u) > 17.4)
        trim = np.maximum(corner, flare)
        d = np.maximum(n-F(ap)-np.where(trim > 0, trim, skin(u+k*F(40), z)), F(ap-5)-n)
        return np.maximum(d*F(.75), z-F(high+2))
    c.add(Shape(drum, [dx-60, -60, 0], [dx+60, 60, high+2]))
    for i in range(8):
        a = i*45
        t = math.radians(a)
        q = Stage(c, dx+(ap-2.4)*math.cos(t), (ap-2.4)*math.sin(t), 0, 90+a)
        if i == 4:         # the way in, facing the terrace
            q.add(voussoirs(26, 9, -.1, 2.8, 7.6, 0, 9).at(0, -.8, 0))
            q.recess(void(26, 9, 2.2, 14))
            continue
        q.add(voussoirs(13.5, 9, -.1, 2.6, 7.4, 1, 7).at(0, -.8, 8), block(22, 8, 2.8, .4).at(0, -.8, 5.2))
        q.recess(void(13.5, 9, 8, 14))
        if i not in (0, 7, 6):
            c.last.append(transenna(13.5, 9).rot(z=q.turn).at(q.spot[0], q.spot[1], 8))
    # Helmet dome in overlapping lead scales between twelve ribs.
    R = 49.0
    hz, hr = (HELM[:, 1]*R).astype(F), (HELM[:, 0]*R).astype(F)
    zd = high+1

    def dome(x, y, z):
        rho = np.hypot(x-F(dx), y)
        ang = np.arctan2(y, x-F(dx))
        q = z-F(zd)
        r = np.interp(q, hz, hr).astype(F)
        lean = np.interp(q, [0, .5*R, .7*R, 1.1*R, 1.42*R], [1, .93, .78, .72, .85]).astype(F)
        a = ang*F(6/math.pi)
        rib = np.abs(a-np.round(a))*F(math.pi/6)*r
        f = ang*F(24/math.pi)
        v0 = q/F(6.2)
        k = np.floor(v0)
        for _ in range(1):
            du = f+F(.5)*np.mod(k, 2)
            du = du-np.round(du)
            v = v0-k+F(.9)*du*du*2
        wrap = v >= 1
        v = np.where(wrap, v-1, v)
        scale = (F(1.3)-F(1.1)*v)*smoothstep(1.5, 9, r)*smoothstep(4, 14, r)
        rise = np.maximum(scale, F(1.9)*smoothstep(1.9, 1.1, rib))
        inner = np.where((q > 1.08*R) | (r < 12), F(-9), r-F(3.7)-rho)
        return np.maximum(np.maximum((rho-r-rise)*lean*F(.85), inner*lean), np.maximum(-q, q-F(1.42*R)))
    c.add(Shape(dome, [dx-55, -55, zd], [dx+55, 55, zd+1.42*R]))

    def shot(x, y, z):
        """Shell strike through the south-east of the dome, drawn up to a point so its head holds."""
        t = math.radians(-46)
        u = -(x-F(dx))*F(math.sin(t))+y*F(math.cos(t))
        n = (x-F(dx))*F(math.cos(t))+y*F(math.sin(t))
        q = z-F(zd+17)
        w = np.where(q > 0, q*F(.86), -q*F(1.1))
        rag = F(4.2)*noise(u, z, n*F(.3), 8, 3, 2340)+F(1.3)*noise(u, z, n, 2.2, 2, 2341)
        return np.maximum((np.hypot(u, w*F(.5))+w*F(.5)-F(20)-rag)*F(.65), F(12)-n)
    c.cut(Shape(shot, [dx-10, -62, zd-11], [dx+62, 10, zd+48]))
    tip = zd+1.42*R
    r1 = float(hr[-1])
    c.add(lathe([(r1-.5, tip-3), (r1+2.4, tip), (r1+2.4, tip+2), (r1+.4, tip+3), (r1+.4, tip+9), (r1+2.2, tip+10.8), (r1+2.2, tip+12.2), (r1*.7, tip+15), (3, tip+17.6), (0, tip+18)]).at(dx, 0, 0),
          [rod((dx+(r1+.6)*math.cos(a), (r1+.6)*math.sin(a), tip+2.4), (dx+(r1+.6)*math.cos(a), (r1+.6)*math.sin(a), tip+10), .8) for a in np.arange(8)*math.pi/4], ball(3.2).at(dx, 0, tip+18.6),
          patriarch(24, 3.4, True).rot(z=90).at(dx, 0, tip+20))
    # The Synod's listening dish on the terrace.
    q = Stage(c, -60, 38, 0, 40)
    q.add(lathe([(11, 0), (11, 2.4), (9.6, 3.4), (4.4, 5), (3.6, 7), (3.6, 13), (5, 15), (0, 16)]).at(0, 0, ZF))
    bowl = lathe([(3, -2.4), (6, -.6), (11, 3.6), (15.4, 9.4), (15.6, 10.6), (14.4, 10.6), (10, 5), (5.6, 1.6), (0, .6)])
    ribs = [wire([(3, 0, -2.4), (6.2, 0, -.9), (11.3, 0, 3.4), (15.5, 0, 9.4)], .8).rot(z=a) for a in range(0, 360, 45)]
    horn = [rod((0, 0, 0), (0, 0, 11), .9), lathe([(.9, 9.6), (2.6, 11.6), (2.6, 12.8), (1.7, 12.8), (0, 12)])]
    q.add(blend(0, bowl, *ribs, *horn).rot(x=24).at(0, 0, 18))
    q.add([lathe([(2.4, 0), (2.4, 5), (1.4, 6), (1.3, 32), (.9, 42), (0, 43)]).at(17, 8, ZF)], [slab(outline([(-1, -l), (1, -l), (l, -1.2), (l, .4), (-l, .4), (-l, -1.2)]), 1.8, .2).at(17, 8, z) for l, z in ((6, 31), (4.6, 38))],
          wire([(17, 8, 6), (10, 5, 3.4), (4, 0, 5)], .8))
    # Terrace: gun nests, stores and a way up.
    for p, r, l, a in ((hatch[1]+1.4, -44, 22, 90), (-67.5, hatch[3]+1.4, 21, 0)):
        c.add(plank(l, 2.6, 3.4, int(l+a+99)).rot(z=a).at(p, r, ZF))
    bags_on(c, (22, -66), (56, -66), ZF, 2350, 2)
    c.add(crate(13, 8, 8, 2351).rot(z=88).at(-73, -4, FLOOR_T-.2), crate(10, 7, 6, 2352).rot(z=76).at(-73, -4, FLOOR_T+8.2), crate(12, 7, 6.5, 2353).at(66, 64, FLOOR_T-.2), heap(66, -56, 9, 9, 5, FLOOR_T, 2354), heap(46, -31, 7, 6, 4, FLOOR_T, 2355))
    c.add(bedroll(64, 48, 90, 2356), cases([(30, -61, 20), (36, -60, 100), (42, -61, 160)]))
    return h.done(310_000, BA_MAGS)


# --- 132-133 barricaded doors -------------------------------------------------

def door(outline_, w, top, seed, ties, slack, words):
    """Freestanding barricaded door: outside face to -y, shored from within."""
    c = Clay((-w/2-1, -9, 0), (w/2+1, 19, top+1), .14)
    c.brisk = True
    c.last = []
    y0 = 0.0
    rng = np.random.default_rng(seed)
    n = round((w-2*slack)/5.4)
    pitch = (w-2*slack)/n

    def boards(x, y, z):
        k = np.floor((x+F(w))/F(pitch))
        gap = np.abs(np.mod(x+F(w/2-slack), F(pitch))-F(pitch/2)) > pitch/2-.28
        grain = noise(x, y, z*F(.07)+k*5, .6, 2, seed)
        return -F(.6)*gap-F(.3)*np.maximum(grain, 0)-F(.5)*(noise(x*F(1.4), k, z*F(.05), .9, 1, seed+2) > .6)+F(.3)*(dice(k, k*0, seed)-F(.5))
    leaf = slab(outline_, 3.4, .2).carve(boards, .3)
    c.add(leaf)
    # Iron straps, studs, wicket grille.
    inside = Shape(lambda x, y, z, g=outline_: np.maximum(g(x, z)+F(.05), np.abs(y)-F(20)), [-w/2, -20, 0], [w/2, 20, top])
    for z in ties:
        c.add((block(w, 5.0, 2.8, .3)).at(0, 0, z) & inside, [ball(.65).at(x, p*2.5, z+1.4) & inside for x in np.arange(-w/2+3, w/2-2, pitch) for p in (-1, 1)])
    # Planks and iron plate nailed across the outside.
    for i, (u, z, l, a) in enumerate(((0, top*.24, w*1.02, 17), (1, top*.42, w*1.0, -20), (-1, top*.56, w*.86, 8))):
        c.add(plank(l, 2.6, 5.2, seed+i).rot(y=a).at(u, -3.0-i*.35, z-2.6) & inside, [(ball(.75).at(p*l*.41+q, -4.5-i*.35, 1.2)).rot(y=a).at(u, 0, z-1.2+q) & inside for p in (-1, 1) for q in (-1, 1)])
    plate = block(w*.46, 1.6, 13, .3).carve(lambda x, y, z: F(.18)*noise(x, y, z, 5, 2, seed)-F(.7)*smoothstep(.45, .6, noise(x, z, F(1), 3.4, 2, seed+9)), .3)
    c.add(plate.rot(y=-4).at(-w*.13, -2.6, 2.2), [ball(.7).at(-w*.13+p*w*.19, -3.5, 2.2+z) for p in (-1, 1) for z in (1.8, 11.2)])
    c.add(ring(2.2, .55).rot(x=90).at(w*.17, -2.4, top*.36), ball(1.1).at(w*.17, -2.2, top*.36+2.3))
    board = block(w*.62, 1.5, 6, .2).at(0, -5.0, 0)
    c.add(blend(0, board, slab(fitted(words, w*.55, 3.5), 1.3, .05).at(0, -5.7, 1.25)).rot(y=-5).at(0, .1, top*.63) & inside)
    # Inside: cross bar in brackets, two raking shores on a sole plate, and bags to weigh it down.
    c.add(block(w*.9, 3.4, 3.6, .4).rough(.15, 2, seed).at(0, 3.0, top*.4) & inside, [block(3.2, 5.6, 5.6, .4).at(p*w*.27, 2.6, top*.4-1.6) for p in (-1, 1)])
    foot = w*.36
    c.add(block(w*.84, 13.6, 2.4, .5).rough(.2, 2.4, seed+5).at(0, 5.6, -.8))
    for p in (-1, 1):
        c.add(rod((p*foot*.72, 10.8, 1.6), (p*foot*.72, 1.4, top*.46), 1.9).rough(.18, 1.2, seed+p+6), block(5, 3.4, 4.6, .4).at(p*foot*.72, 10.5, 0))
    for i, (x, y, z, a) in enumerate(((-3.2, 6.6, 1.2, 4), (4.2, 7.2, 1.2, -9), (.4, 6.4, 5.4, 7))):
        from deep_cut import bag
        c.add(bag(11.4, 7.4, 5, seed+20+i, i == 1).rot(z=a).at(x, y, z))

    def fit(body):
        return max(body.decompose(), key=lambda m: m.volume())
    return c, 120_000, fit


def build_132(step=None):
    a = lancet(GATE[0]-2.4, GATE[1]-4.8, -.8)
    return door(outline(a), GATE[0]-2.4, float(a[:, 1].max()), 2701, (8, 33), .6, "SEALED")


def build_133(step=None):
    a = rounded(PORTAL[0]-2.4, PORTAL[1]-1.6, -.8)
    return door(outline(a), PORTAL[0]-2.4, float(a[:, 1].max()), 2801, (8, 34), .6, "SANCTVARY")


BASILICA = [
    ("121_basilica_ground_nave.stl", build_121),
    ("122_basilica_second_gallery.stl", build_122),
    ("123_basilica_cupola_dome.stl", build_123),
]
DOORS = [
    ("132_door_barricade_street.stl", build_132),
    ("133_door_barricade_basilica.stl", build_133),
]


if __name__ == "__main__":
    for name, build in BASILICA+DOORS:
        if len(sys.argv) < 2 or name.split("_")[0] in sys.argv[1:]:
            make(name, build)
