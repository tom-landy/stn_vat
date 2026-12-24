#!/usr/bin/env python3
"""Rank and file, specialists and elites for the Order of the Iron Knell (81-90).

They share the joints, clothing and base work in iron_knell.py, so they stand beside
75-78 at the same scale. Front is -y, dimensions are millimetres.
"""
import numpy as np

from iron_knell import (
    F, V, Stage, bell, boot, candle, drape, fist, fork, great_helm, mask_head, mud_base, on_base, pauldron,
    plank, rivets, run, sapper, scroll, skirt, skull, sleeve, trooper,
)
from sculpt import (
    Clay, Shape, ball, blend, block, chain, curve, lancet, lathe, noise, outline, ring, rod, slab, smoothstep, wire,
)

TOP = 2.9


# --- kit -------------------------------------------------------------------

def rifle(length=24.0, bayonet=7.0, scope=False):
    """Bolt-action rifle along +z: butt at 0, top of the barrel facing -y."""
    side = outline([(1.9, 0), (2.4, 0), (1.5, 7.5), (1.15, 9), (1.15, length-6), (.75, length-5), (-.35, length-5), (-.5, 9),
                    (-.35, 7.6), (.1, 6.2), (-.9, 0)])
    parts = [slab(side, 1.75, .45).rot(z=90), rod((0, -.45, 7), (0, -.45, length-1), .62)]
    parts += [ring(1.0, .34).at(0, .3, z) for z in (length*.55, length-6.4)]
    parts += [block(1.5, 2.0, 2.8, .25).at(0, 1.5, 9.3), wire([(0, 1.0, 6.6), (0, 2.3, 7.0), (0, 2.3, 8.6), (0, 1.2, 9.2)], .34),
              wire([(.4, -.4, 8.6), (1.7, -.2, 8.2), (2.0, .3, 7.8)], .4), ball(.6).at(2.0, .3, 7.8)]
    # Muzzle turned like the lip of a bell.
    parts.append(lathe([(.62, 0), (.75, .8), (1.0, 1.8), (1.4, 2.6), (1.3, 2.9), (0, 2.9)]).at(0, -.45, length-2.9))
    if bayonet:
        blade = outline([(-.75, 0), (.75, 0), (.75, bayonet*.62), (0, bayonet), (-.75, bayonet*.62)])
        parts += [slab(blade, .95, .2).at(0, .55, length-1.4), block(1.7, 1.9, 1.1, .2).at(0, .1, length-3.6)]
    if scope:
        parts += [rod((0, -2.0, 8), (0, -2.0, 14.5), .72), lathe([(.72, 0), (1.1, .9), (1.1, 1.8), (0, 1.8)]).at(0, -2.0, 14),
                  block(.9, 1.8, .9, .15).at(0, -1.2, 9.2), block(.9, 1.8, .9, .15).at(0, -1.2, 12.6)]
    return blend(.12, *parts)


def bomb(size=1.0):
    """Stick grenade with a bell for a head, handle down."""
    return blend(.1, rod((0, 0, 0), (0, 0, 4.4), .62), bell(1.65, 3.2, False, False).at(z=4.0), ring(1.6, .28).at(z=4.3),
                 rod((0, 0, 7), (0, 0, 8), .55, .45)).scale(size)


def mace(length=17.0, r=2.7):
    """Bell-headed trench club, head up."""
    head = bell(r, 5.4, True, False, .26)
    studs = [ball(.62).at(r*.93*np.cos(a), r*.93*np.sin(a), .9) for a in np.arange(8)*np.pi/4]
    return blend(.1, rod((0, 0, 0), (0, 0, length), .85), ball(1.2), *[ring(.88, .26).at(z=z) for z in (1.6, 2.8, 4.0, 5.2, length-6.4)],
                 blend(.05, head, *studs).at(z=length-5.6), lathe([(1.4, 0), (.8, 1.4), (.3, 2.6), (0, 2.8)]).at(z=length-.4))


def pavise(w=11.0, h=20.0):
    """Tall lancet shield standing on z = 0, bowed toward -y."""
    face = lancet(w, h*.52)
    face[:, 1] *= h/face[:, 1].max()
    inner = (face-[0, h*.45])*[.84, .87]+[0, h*.45]
    plate, rim, sign = outline(face), outline(face, holes=[inner]), fork(h*.56, h*.27)

    def bow(flat, front, back):
        def fn(x, y, z):
            q = y-x*x*F(1.5/(w*w/4))
            return np.maximum(flat(x, z), np.maximum(-F(front)-q, q-F(back)))*F(.93)
        return Shape(fn, [-w/2-.3, -front-.1, 0], [w/2+.3, back+1.7, h])
    parts = [bow(plate, .55, .75), bow(rim, 1.1, .8), slab(sign, 1.3).at(0, -.9, h*.2)]
    parts += [ball(.42).at(s*w*.455, 1.15-1.1, z) for s in (-1, 1) for z in np.linspace(1.5, h*.5, 5)]
    return blend(.1, *parts)


def tank(h, r):
    return blend(.1, rod((0, 0, r), (0, 0, h-r), r), *[ring(r, .3).at(z=z) for z in (r, h*.5, h-r)], rod((0, 0, h-.4), (0, 0, h+1.2), .75, .6))


def hooded(style):
    """Heads that set the figures apart, chin at z = 0 and looking along -y."""
    face = blend(.5, ball(2.6, 2.8, 2.9).at(z=3.0), ball(2.0, 1.9, 1.8).at(0, -1.2, 1.5))
    snout = blend(.1, lathe([(1.15, 0), (1.15, 1.5), (.95, 1.8), (0, 1.8)]).rot(x=122).at(0, -2.3, 1.5), ring(1.15, .22).rot(x=122).at(0, -3.1, 1.0))
    eyes = [lathe([(1.15, 0), (1.15, 1.1), (.95, 1.35), (.74, 1.0), (0, .95)]).rot(x=90).rot(z=s*20).at(s*1.2, -2.2, 3.1) for s in (-1, 1)]
    if style == "hood":
        cowl = blend(.6, ball(3.75, 3.9, 4.2).at(0, .7, 3.6), ball(1.2, 1.6, 1.5).at(0, 1.6, 7.2)).carve(
            lambda x, y, z: F(.2)*np.cos(F(7)*np.arctan2(x, y))*smoothstep(6.5, 1, z))
        cowl = cowl - ball(2.95, 3.4, 3.5).at(0, -2.6, 3.0)
        return blend(.1, cowl, face, snout, *eyes)
    if style == "kettle":     # dented kettle hat with a stub of candle
        brim = lathe([(4.5, 0), (4.4, .45), (3.3, 1.1), (3.0, 2.0), (2.7, 3.0), (1.9, 3.8), (0, 4.2)], 1.05, 2)
        hat = blend(.1, brim, ring(3.12, .24).at(z=1.35), slab(outline([(-.35, 1), (.35, 1), (.3, 4.4), (-.3, 4.4)]), 6.6)).rot(x=-8).at(0, .6, 4.4)
        return blend(.1, face, snout, *eyes, hat, candle(1.6, .75, 2).at(1.2, .9, 8.2))
    if style == "sallet":     # closed bell with a single bridge and a neck guard
        shell = lathe([(3.75, 0), (3.6, .5), (3.25, 1.6), (3.1, 3.4), (2.9, 5.0), (2.1, 6.4), (0, 7.1)], 1.08, 2).at(0, .3, 1.8)
        shell = shell - block(4.8, 3, 1.15, .3).at(0, -3.6, 3.3)
        tail = lathe([(4.7, 0), (4.5, .4), (3.4, 1.7), (3.0, 2.4)], 1.1) & Shape(lambda x, y, z: -y-x*0+F(.2), [-9, -.2, -1], [9, 9, 9])
        return blend(.1, face, snout, *eyes, shell, tail.at(0, .4, 1.6), rod((0, -2.9, 5.2), (0, 2.8, 7.6), .4), ring(3.2, .24).at(0, .3, 5.4))
    if style == "mitre":      # founder's mitre over a veiled mask
        horn = outline([(-3.0, 0), (3.0, 0), (3.6, 4.2), (0, 9.2), (-3.6, 4.2)])
        horns = [slab(horn, 1.5, .3).rot(x=a).at(0, y, 5.0) for a, y in ((-6, 1.9), (6, -1.5))]
        sign = slab(fork(5.0, 2.5), 1.1).rot(x=6).at(0, -2.1, 6.0)
        band = lathe([(3.35, 0), (3.55, .25), (3.55, 1.3), (3.35, 1.6)], 1.02)
        veil = lathe([(4.2, 0), (3.5, 2.6), (3.1, 4.6), (2.9, 5.4), (0, 5.6)], 1.05).carve(lambda x, y, z: F(.22)*np.cos(F(11)*np.arctan2(y, x))*smoothstep(5, 1, z))
        veil = veil - ball(2.7, 3, 3.1).at(0, -3.0, 2.8)
        return blend(.12, face, snout, *eyes, veil, band.at(0, .1, 4.6), *horns, sign)
    raise ValueError(style)


def ground(c, radius, seed, clear=(), boards=2):
    rng = np.random.default_rng(seed)
    mud_base(c, radius, TOP, seed, int(radius*1.7), clear)
    for i in range(boards):
        a = rng.uniform(0, 360)
        r = radius*rng.uniform(.45, .7)
        c.add(on_base(radius-.95, plank(radius*rng.uniform(.9, 1.3), 2.6, 1.0, seed+i).rot(z=a+90+rng.uniform(-20, 20)).at(
            r*np.cos(np.radians(a)), r*np.sin(np.radians(a)), TOP-.4)))


def stance(kind="stand", **joints):
    """Joint positions for a figure on a 2.9 mm base."""
    legs = dict(
        stand=dict(lankle=(3.5, -2.0, 6), lknee=(3.2, -2.9, 11.5), rankle=(-3.5, 1.4, 6), rknee=(-3.2, .2, 11.5)),
        stride=dict(lankle=(3.6, -4.6, 6), lknee=(3.2, -4.4, 11.7), rankle=(-3.6, 4.4, 6), rknee=(-3.2, 1.4, 11.4)),
        lunge=dict(lankle=(-3.4, -4.8, 6), lknee=(-3.1, -4.6, 11.6), rankle=(3.8, 4.2, 6), rknee=(3.3, 1.2, 11.4)),
        wide=dict(lankle=(4.6, -2.4, 6), lknee=(3.9, -3.2, 11.4), rankle=(-4.6, .6, 6), rknee=(-3.9, -.9, 11.4)))[kind]
    if kind == "lunge":       # right foot forward
        legs = dict(rankle=legs["lankle"], rknee=legs["lknee"], lankle=legs["rankle"], lknee=legs["rknee"])
    pose = dict(hip=(0, .3, 17.0), neck=(0, -.6, 28.6), ltoe=(.35, -1), rtoe=(-.4, -1), rshoulder=(-5.5, -.4, 26.6), lshoulder=(5.5, -.4, 26.6),
                relbow=(-7.1, -1.4, 20.2), lelbow=(7.1, -1.4, 20.2), rhand=(-4, -6, 20), lhand=(4, -6, 20), ground=TOP)
    pose.update(legs, **joints)
    return pose


LONG = [(6.0, 0, 1.4, 8.1, 7.4), (11, 0, .6, 6.6, 6.0), (18.6, 0, 0, 4.7, 3.9)]
SHORT = [(10.2, 0, .8, 7.0, 6.5), (14, 0, .4, 5.9, 5.3), (18.6, 0, 0, 4.7, 3.9)]


def grip(c, P, side, axis, size=.95, at=None):
    p = P[side+"hand"] if at is None else V(at)
    c.add(fist(p, axis, P[side+"elbow"]-p, size))


def spade(c, x=-5.2, y=5.2):
    blade = outline([(-1.6, 3.6), (-1.75, 1.2), (0, -.7), (1.75, 1.2), (1.6, 3.6)])
    c.add(slab(blade, .9).rot(z=125 if x < 0 else 55).at(x, y, 12.0), rod((x, y, 15.3), (x*.83, y-.5, 24), .55))


def cloak(levels, seed, gap=1.1, tatter=1.4):
    """Heavy cape hanging from the shoulders, open at the front."""
    return skirt(levels, seed, 1.7, gap, tatter, .3)


def finish(c, triangles=80_000):
    return c, triangles


def canvas(radius, height, step=.125):
    r = radius+2.4
    return Clay((-r, -r, 0), (r, r, height), step)


# --- 81 Cantor of the Knell ------------------------------------------------

def build_81():
    c = canvas(16, 60, .14)
    ground(c, 16, 811, [(-9, -6, 3), (0, -3, 7)])
    pose = stance("stand", hip=(0, .4, 18.4), neck=(0, -.3, 30.4), lknee=(3.2, -2.9, 12), rknee=(-3.2, .2, 12), rshoulder=(-5.4, -.2, 28.2),
                  lshoulder=(5.4, -.2, 28.2), relbow=(-8.6, -2.2, 22.2), lelbow=(7.3, -3.2, 22.0), rhand=(-9.2, -6.8, 25.4), lhand=(2.7, -8.0, 23.4))
    P = trooper(c, pose, 812)
    sapper(c, pose, [(3.9, 0, 1.0, 10.4, 9.4), (9, 0, .6, 8.2, 7.4), (15, 0, .2, 6.2, 5.4), (20, 0, 0, 4.9, 4.1)], 812, -4, hooded("mitre"),
           False, False, (), False, .28)
    # Cope over the shoulders, stole down the front.
    c.add(cloak([(8.5, 0, 2.6, 9.6, 7.6), (16, 0, 1.6, 8.0, 6.2), (24, 0, .8, 6.9, 5.2), (28.8, 0, .2, 5.4, 4.3), (30.6, 0, 0, 3.6, 3.4)], 813, 1.35, .5))
    c.add(ring(3.9, .75).at(0, -.2, 30.2), ball(1.1, .8, 1.1).at(0, -4.4, 29.4))
    for s in (-1, 1):
        band = Shape(lambda x, y, z, s=s: np.maximum(np.maximum(np.abs(x-F(s*1.75)-F(s*.05)*(28-z)), np.abs(y+F(4.5)+(F(27)-z)*F(.17))-F(.45))-F(1.0)*0
                     - F(1.0)*(np.abs(y+F(4.5)+(F(27)-z)*F(.17)) < 9), np.maximum(z-F(27.5), F(8.4)-z)), [min(s*.3, s*4), -8.8, 8.4], [max(s*.3, s*4), -3.6, 27.5])
        c.add(band, slab(fork(3.4, 1.7), 1.1).rot(x=-9.7).at(s*2.65, -7.6, 9.6))
    for i, (x, y, h) in enumerate([(-7.2, .4, 2.6), (-5.9, 1.2, 1.7), (6.6, 1.0, 2.2), (7.7, .2, 1.5)]):
        c.add(candle(h, .72, i).at(x, y, 29.6-.3*(abs(x) > 7)))
    # Crozier with a bell hung in the crook.
    st = V([-9.6, -7.6, 0])
    c.add(rod(st+[0, 0, 2], st+[0, 0, 40], .85), ring(.95, .4).at(*st[:2], 17), ring(.95, .4).at(*st[:2], 33), ring(1.0, .5).at(*st[:2], 39.6))
    crook = [st+[-3.6*np.sin(a)*1.0, 0, 47.4-4.6*np.cos(a)] for a in np.linspace(0, 5.1, 26)]
    c.add(wire([st+[0, 0, 40], *crook], .8), block(1.4, 1.4, 1.2, .2).at(*st[:2], 42.6), bell(1.75, 3.2, True, True, .16).at(*st[:2], 43.4))
    for a in np.linspace(.7, 4.6, 6):
        c.add(ball(.62).at(*(st+[-4.5*np.sin(a), 0, 47.4-5.5*np.cos(a)])))
    grip(c, P, "r", (0, 0, 1), 1.0, st+[0, 0, 25.4])
    # Open book on a chain.
    book = blend(.05, *[block(4.2, 1.1, 5.8, .2).rot(z=s*14).at(s*2.05, 0, 0) for s in (-1, 1)], *[block(3.5, 1.0, 5.1, .3).rot(z=s*14).at(s*1.95, -.75, .35) for s in (-1, 1)])
    lines = [block(2.4, .8, .32, .05).rot(z=s*14).at(s*2.0, -1.5, 1.3+.95*i) for s in (-1, 1) for i in range(4)]
    tome = lambda s: s.rot(x=-32).at(2.9, -9.2, 22.6)
    c.add(tome(book), drape([P["lelbow"]+(P["lhand"]-P["lelbow"])*t-[0, 0, .6] for t in np.linspace(-.05, .85, 8)],
                            curve([(6.9, -3.2, 11), (6.0, -5.0, 11.6), (4.6, -6.6, 13.4), (3.2, -7.4, 16.0)], 8)[:8], 814), k=.15)
    c.recess([tome(q) for q in lines])
    grip(c, P, "l", (1, 0, .1), .95)
    c.add(chain(curve([(5.2, -8.4, 22), (6.8, -7.8, 18.8), (6.4, -5.2, 17.6)], 16), 1.15, .28), skull(1.5).rot(z=-20).at(6.6, -11.2, TOP-.2))
    return finish(c, 95_000)


# --- 82 Long-Toll Marksman -------------------------------------------------

def build_82():
    c = canvas(12.5, 50)
    ground(c, 12.5, 821, [(-5.6, -8, 2.6), (3.4, -3, 3)])
    gun = V([-5.6, -8.2, TOP-.3])
    pose = stance("stand", rhand=(-5.5, -8.2, 18.6), lhand=(-5.3, -8.2, 23.4), relbow=(-7.8, -2.6, 19.4), lelbow=(5.6, -6.0, 20.6), neck=(0, -.9, 28.4))
    P = trooper(c, pose, 822)
    sapper(c, pose, SHORT, 822, 14, hooded("hood"), False, True, (1,), False)
    # Hooded cape cut into strips, with a net of rag scrim.
    cape = cloak([(5.2, 0, 2.4, 9.2, 7.8), (13, 0, 1.6, 7.9, 6.4), (22, 0, .8, 7.1, 5.4), (27.6, 0, .2, 5.4, 4.5), (30.2, 0, 0, 3.6, 3.6)], 823, 1.25, 2.4)
    c.add(cape.carve(lambda x, y, z: F(.4)*np.maximum(0, np.sin(z*F(1.9)+F(2.2)*noise(x, y, z, 2.6, 1, 8)))*smoothstep(28, 24, z)))
    c.add(ring(3.7, .7).at(0, -.3, 28.6), bell(.9, 1.7, False).at(0, -4.6, 26.0))
    w = V([.02, 0, 1])
    c.add(rifle(32, 0, True).along(w).at(*gun))
    grip(c, P, "r", w)
    grip(c, P, "l", w)
    c.add(scroll(1.2, 5.0, 2).at(-5.2, -9.5, 14.6), skull(1.3).rot(z=20).at(5.4, -8.4, TOP-.2))
    # Ranging tube and shell tins at the belt.
    c.add(rod((6.6, -1.6, 12.6), (6.3, -2.0, 20), 1.25), ring(1.3, .3).at(6.55, -1.7, 14), ring(1.3, .3).at(6.35, -1.95, 18.8))
    return finish(c)


# --- 83 Sexton Shield-Bearer -----------------------------------------------

def build_83():
    c = canvas(16, 56, .14)
    ground(c, 16, 831, [(6, -10.5, 6), (-4, -3, 4)])
    st = Stage(c, z=TOP*(1-1.12), size=1.12)
    pose = stance("wide", rhand=(-9.2, -5.2, 23.0), relbow=(-8.2, -.8, 19.8), lelbow=(7.6, -3.0, 20.2), lhand=(5.4, -7.0, 18.4),
                  rshoulder=(-6.0, -.2, 26.8), lshoulder=(6.0, -.2, 26.8))
    P = trooper(st, pose, 832)
    sapper(st, pose, [(8.0, 0, 1.0, 7.8, 7.0), (12, 0, .5, 6.6, 6.0), (18.6, 0, 0, 5.0, 4.2)], 832, 0, ball(.5), False, False, (), False, 1.0)
    # Plate over the coat: greaves, tassets, breast and bell pauldrons.
    for s, side in ((-1, "r"), (1, "l")):
        a, q = V(pose[side+"ankle"]), V(pose[side+"knee"])
        st.add(lathe([(2.35, 0), (2.4, .5), (2.05, 1.8), (2.2, 4.6), (2.0, 5.2), (0, 5.2)], 1, 1).along(q-a).at(*(a-[0, 0, 1.0])),
               ball(2.3, 1.9, 2.1).at(*(q+[0, -1.0, .2])), slab(outline([(-.35, 0), (.35, 0), (.25, 4), (-.25, 4)]), 1.1).at(a[0], a[1]-2.2, 5.6))
        for i in range(3):
            st.add(blend(.06, block(4.4-.3*i, 1.3, 2.6, .35), ring(.3, .28).rot(x=90).at(1.4, -.6, 1.9)).rot(x=-13, z=s*24).at(s*2.9, -4.75+.33*i, 12.9+1.9*i))
        for i in range(2):
            st.add(pauldron(3.5-.25*i, 2.7).rot(y=s*(30-8*i)).at(s*(7.6-.4*i), -.3, 22.6+1.3*i))
        st.add(pauldron(4.3, 4.9).rot(y=s*15).at(s*6.9, -.2, 26.0))
    st.add(blend(.8, ball(5.4, 4.5, 5.6).at(0, -.4, 24.6), ball(4.8, 4.0, 3.6).at(0, 0, 20.6)), ring(5.0, .36).at(0, 0, 20.6), slab(fork(6.4, 3.2), 1.4).at(0, -4.9, 21.0))
    st.add(lathe([(4.1, 0), (4.4, 1.0), (4.7, 2.0), (4.3, 2.3), (3, 2.4)], .95).at(0, -.2, 27.6))
    helm, holes = great_helm()
    put = lambda s: s.scale(.94).at(0, -.6, 29.2)
    comb = slab(outline([(-3.4, 0), (3.6, 0), (3.0, 1.7), (.4, 2.6), (-2.6, 1.7)]), 1.1, .2).rot(z=90)
    st.add(put(helm), comb.at(0, -.6, 36.4)).recess([put(h) for h in holes])
    # Tower shield planted, bell mace at the ready.
    st.add(pavise(12.5, 22.5).rot(z=20).at(6.2, -9.6, TOP-.4), rod((5.2, -6.6, 18.2), (6.0, -8.8, 17.6), 1.2))
    st.add(rod((6.4, -7.9, 5), (6.4, -7.9, 21), .7))
    w = V([-.10, -.16, 1])
    st.add(mace(21, 3.3).along(w).at(*(P["rhand"]-w*5.2)))
    grip(st, P, "r", w, 1.05)
    # Coffin nails and grave ropes: a coil on the hip and a shovel on the back.
    st.add([ring(2.2, .5).rot(y=78).at(-6.6-.35*i, 1.6, 15.4) for i in range(3)])
    blade = outline([(-2.3, 5.0), (-2.5, 1.6), (0, -.8), (2.5, 1.6), (2.3, 5.0)])
    st.add(slab(blade, 1.1).at(-1.6, 5.4, 22.2), rod((-1.6, 5.2, 13), (-1.6, 5.2, 34), .75), rod((-3, 5.2, 34.2), (-.2, 5.2, 34.2), .7),
           block(6.5, 2.6, 6.4, .5).at(1.0, 4.4, 16.4), rod((-2.4, 6.4, 21.6), (4.4, 6.4, 21.6), 1.35))
    st.add(scroll(1.4, 5, 3).rot(z=180).at(2.6, 6.1, 20.4))
    return finish(c, 95_000)


# --- 84 to 88: Clapper-Penitents -------------------------------------------

def build_84():
    """Rifle grounded, signalling the line forward."""
    c = canvas(12.5, 47)
    ground(c, 12.5, 841, [(3.6, -4.6, 3.2), (-8, -5, 2.2)])
    gun = V([-7.9, -5.6, TOP-.3])
    pose = stance("stride", relbow=(-7.8, -.8, 20.4), rhand=(-7.7, -5.6, 21.6), lelbow=(7.5, -3.4, 21.6), lhand=(6.4, -8.8, 28.0))
    P = trooper(c, pose, 842)
    sapper(c, pose, LONG, 842, 6, hooded("kettle"))
    w = V([.02, .02, 1])
    c.add(rifle(24.5, 6.6).rot(z=20).along(w).at(*gun))
    grip(c, P, "r", w)
    # Open hand, first finger raised.
    h, d = P["lhand"], V([-.15, -.5, .85])
    c.add(blend(.2, ball(1.25).at(*h), wire([h+[-.6, 0, .4], h+[-.7, -.4, 1.7], h+d*3.7+[-.4, 0, 0]], [.55, .52, .45]),
                *[wire([h+[.2+.62*i, -.2, .7], h+[.2+.62*i, -1.4, 1.2], h+[.2+.62*i, -1.5, .1]], .46) for i in range(3)]))
    spade(c, 5.0)
    return finish(c)


def build_85():
    """Driving the bayonet home."""
    c = canvas(12.5, 47)
    ground(c, 12.5, 851, [(-3.4, -5, 3.4), (3.6, -9.4, 2.4)])
    butt, tip = V([-6.6, -1.8, 28.4]), V([4.2, -9.8, 3.4])
    w = (tip-butt)/np.linalg.norm(tip-butt)
    pose = stance("lunge", neck=(0, -1.6, 28.2), hip=(0, .4, 16.8), rshoulder=(-5.5, -1.2, 26.2), lshoulder=(5.4, -1.8, 26.0),
                  relbow=(-8.6, .4, 22.4), lelbow=(7.0, -4.6, 20.2))
    pose["rhand"], pose["lhand"] = tuple(butt+w*7.4), tuple(butt+w*14.4)
    P = trooper(c, pose, 852)
    sapper(c, pose, LONG, 852, 16, hooded("sallet"))
    c.add(rifle(21.5, 7.6).rot(z=180).along(w).at(*butt))
    grip(c, P, "r", w)
    grip(c, P, "l", w)
    c.add(bell(1.3, 2.5, False).at(-4.6, 5.0, 13.2), scroll(1.3, 4.2, 3).rot(z=-150).at(-2.4, 6.0, 17.6))
    return finish(c)


def build_86():
    """Trench-raider with pavise and bell club."""
    c = canvas(12.5, 48)
    ground(c, 12.5, 861, [(-3.6, 0, 3), (4.6, -7.4, 5)])
    pose = stance("stand", relbow=(-7.6, -.8, 19.8), rhand=(-8.0, -5.2, 23.4), lelbow=(7.2, -2.8, 20.4), lhand=(4.6, -5.6, 17.8))
    P = trooper(c, pose, 862)
    sapper(c, pose, SHORT, 862, -10, hooded("sallet"), True, False, (-1,))
    c.add(pavise(10.5, 19.5).rot(z=16).at(4.4, -8.3, TOP-.4), rod((4.4, -5.4, 17.6), (4.3, -7.6, 17.2), 1.1), rod((4.4, -6.9, 5), (4.4, -6.9, 18.6), .6))
    w = V([-.06, -.16, 1])
    c.add(mace(17.5, 2.7).along(w).at(*(P["rhand"]-w*4.4)))
    grip(c, P, "r", w)
    # Two short knives and a wire cutter at the back of the belt.
    spade(c, -5.2)
    c.add(block(1.6, 1.4, 5.6, .3).rot(x=0, z=40).at(4.9, 3.3, 12.6), rod((4.9, 3.3, 18), (4.8, 3.2, 20.4), .62))
    return finish(c)


def build_87():
    """Bomber about to throw."""
    c = canvas(12.5, 48)
    ground(c, 12.5, 871, [(3.6, -4.6, 3.2), (-4, 4, 3)])
    pose = stance("stride", rshoulder=(-5.6, .2, 26.9), relbow=(-9.0, 1.4, 29.0), rhand=(-9.0, .2, 34.8), lelbow=(7.2, -2.6, 20.6), lhand=(3.0, -7.4, 22.6))
    P = trooper(c, pose, 872)
    sapper(c, pose, SHORT, 872, 12, None, True, False, (-1, 1), False)
    w = V([-.08, .1, 1])
    c.add(bomb(1.1).along(w).at(*(P["rhand"]-w*1.9)), bomb(1.0).along((.2, -.12, 1)).at(*(P["lhand"]-V([.2, -.12, 1])*1.7)))
    grip(c, P, "r", w)
    grip(c, P, "l", (.2, -.12, 1))
    # Bombs racked across the chest and in a wicker pannier on the back.
    for i, x in enumerate((-2.7, 0, 2.7)):
        c.add(bomb(.72).at(x, -4.6-.25*(i == 1), 18.4))
    basket = lathe([(2.6, 0), (3.3, 2), (3.6, 8.4), (3.9, 9), (3.7, 9.6), (0, 9.4)], .8, 1).carve(
        lambda x, y, z: F(.22)*np.sign(np.sin(F(9)*np.arctan2(y, x)))*np.sin(z*F(3.6)))
    c.add(basket.at(0, 5.3, 16.6), [bomb(.85).rot(x=q*6, y=p*7).at(p*1.7, 5.3+q*1.1, 22.6) for p in (-1, 0, 1) for q in (-1, 1)])
    c.add(wire(curve([(-3.0, 3.2, 26), (-3.6, -2.2, 27.4), (-3.4, -4.0, 22)], 12), .55), wire(curve([(3.0, 3.2, 26), (3.6, -2.2, 27.4), (3.4, -4.0, 22)], 12), .55))
    return finish(c)


def build_88():
    """Toller: colours and hand bell."""
    c = canvas(12.5, 64)
    ground(c, 12.5, 881, [(3.5, -2, 3), (-8, -6, 2.6)])
    pole = V([-8.2, -6.0, 0])
    pose = stance("stand", relbow=(-7.9, -1.0, 20.6), rhand=(-8.2, -6.0, 23.6), lelbow=(7.6, -2.6, 20.4), lhand=(6.6, -7.2, 21.4))
    P = trooper(c, pose, 882)
    sapper(c, pose, LONG, 882, 8)
    c.add(rod(pole+[0, 0, 2], pole+[0, 0, 53], .85), [ring(.92, .32).at(*pole[:2], z) for z in (15, 31, 38.4)])
    flag = outline([(-5.2, 42.6), (-5.2, 53), (5.2, 53), (5.2, 42.6), (2.7, 40.2), (2.6, 41.6), (0, 38.6), (-2.6, 41.6), (-2.7, 40.2)])
    cloth = Shape(lambda x, y, z: np.maximum(flat_wave(flag, x, y, z), np.abs(y-wave(x, z))-F(.6))*F(.85), [-5.4, -1.8, 38.4], [5.4, 1.8, 53])
    c.add(cloth.at(*pole), rod(pole+[-5.8, 0, 53], pole+[5.8, 0, 53], .75), ball(1.05).at(*(pole+[-5.9, 0, 53])), ball(1.05).at(*(pole+[5.9, 0, 53])))
    c.add(slab(fork(8.6, 4.4), 3.0, .2).at(*(pole+[0, 0, 42.6])), slab(fork(8.0, 4.0), 1.6, .25).at(*(pole+[0, 0, 53])))
    grip(c, P, "r", (0, 0, 1))
    c.add(rod(P["lhand"]+[0, 0, -1.6], P["lhand"]+[0, 0, 1.6], .7), bell(2.7, 4.8, True, False, .22).at(*(P["lhand"]-[0, 0, 6.2])))
    grip(c, P, "l", (0, 0, 1))
    c.add(scroll(1.3, 6, 1).at(*(pole+[.2, -1.0, 21])))
    return finish(c)


def wave(x, z):
    return F(.55)*np.sin(x*F(1.05)+z*F(.12))


def flat_wave(flag, x, y, z):
    return flag(x, z)


# --- 89 Anointer -----------------------------------------------------------

def build_89():
    c = canvas(12.5, 48)
    ground(c, 12.5, 891, [(-3.6, 0, 3), (7, -6.4, 4)])
    pose = stance("stand", relbow=(-7.2, -2.0, 20.4), rhand=(-6.6, -7.4, 24.6), lelbow=(7.6, -2.0, 19.8), lhand=(7.4, -6.2, 16.2))
    P = trooper(c, pose, 892)
    sapper(c, pose, LONG, 892, -8, hooded("hood"), True, False, (-1,), False)
    # Butcher's apron with the Order's sign.
    apron = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(2.9)-F(.09)*(20-z), np.abs(y+F(4.9)+(19-z)*F(.17)-F(.2)*np.cos(x*F(1.7)))-F(.45)),
                  np.maximum(z-F(18.6), F(7.2)+F(.6)*noise(x, 0*x, 0*x, .9, 2, 5)-z)), [-4.4, -8.2, 6.4], [4.4, -4.2, 18.6])
    c.add(apron, slab(fork(6.4, 3.2), 1.2).rot(x=-9.7).at(0, -7.05, 9.2))
    # Case at the left foot, held by its strap.
    case = blend(.05, block(6.2, 4.0, 7.6, .4), block(6.6, 4.4, .9, .2).at(z=5.0), *[block(.9, 4.4, 7.8, .15).at(x, 0, 0) for x in (-2, 2)], block(1.2, .8, 1.5, .15).at(0, -2.2, 4.4))
    c.add(case.rot(z=-14).at(7.0, -6.6, TOP-.3), wire(curve([(5.0, -6.2, 10.0), (6.2, -6.2, 14.2), (7.4, -6.2, 16.0), (8.4, -6.6, 14.2), (9.0, -7.0, 10.0)], 20), .62))
    c.add(slab(outline([(-.45, 0), (.45, 0), (.45, 3.2), (-.45, 3.2)], [(-1.6, 1.15), (1.6, 1.15), (1.6, 2.05), (-1.6, 2.05)]), 1.0).rot(z=-14).at(6.45, -8.7, TOP+.7))
    grip(c, P, "l", (1, -.15, 0))
    # Chrism syringe raised to the light.
    w = V([-.06, -.10, 1])
    syringe = blend(.08, rod((0, 0, 0), (0, 0, 4.6), 1.15), ring(1.15, .3), ring(1.15, .3).at(z=2.4), ring(1.15, .3).at(z=4.4), rod((0, 0, -3), (0, 0, 0), .5), rod((-1.1, 0, -3), (1.1, 0, -3), .5),
                    lathe([(1.0, 0), (.5, 1.0), (.45, 3.6), (0, 4.2)]).at(z=5.2))
    c.add(syringe.along(w).at(*(P["rhand"]+w*.8)))
    grip(c, P, "r", w)
    # Stretcher rolled on the back, with a lantern and flasks.
    for s in (-1, 1):
        c.add(rod((s*1.9, 5.6, 13.4), (s*1.9, 5.6, 36.5), .72))
        c.add(blend(.1, rod((s*4.8, 3.4, 18.6), (s*4.8, 3.4, 22.6), 1.25), rod((s*4.8, 3.4, 22), (s*4.8, 3.4, 24.6), .6)))
    roll = rod((0, 5.4, 17.4), (0, 5.4, 31), 2.7).carve(lambda x, y, z: F(.22)*np.sin(F(3)*np.arctan2(y-F(5.4), x)+F(2)*np.sqrt(x*x+(y-F(5.4))**2)))
    c.add(roll, ring(2.75, .42).at(0, 5.4, 19.6), ring(2.75, .42).at(0, 5.4, 28.6), block(5.8, 2, 1.2, .2).at(0, 4.2, 23.4))
    return finish(c)


# --- 90 Furnace-Penitent ---------------------------------------------------

def build_90():
    c = canvas(16, 54, .14)
    ground(c, 16, 901, [(4, -5, 4), (-4, 4, 4)])
    st = Stage(c, z=TOP*(1-1.1), size=1.1)
    butt, mouth = V([-7.0, -4.4, 13.4]), V([5.0, -10.4, 28.4])
    w = (mouth-butt)/np.linalg.norm(mouth-butt)
    pose = stance("stride", rhand=tuple(butt+w*5.0), lhand=tuple(butt+w*12.0), relbow=(-7.8, -.4, 19.8), lelbow=(7.6, -4.2, 20.4),
                  rshoulder=(-5.8, -.2, 26.7), lshoulder=(5.8, -.8, 26.7))
    P = trooper(st, pose, 902)
    sapper(st, pose, LONG, 902, 6, ball(.5), False, False, (-1, 1), False)
    helm = lathe([(4.2, 0), (4.1, .5), (3.6, 1.5), (3.45, 3.6), (3.3, 5.4), (2.5, 7.0), (0, 7.7)], 1.06, 2)
    window = blend(.05, *[ring(1.9, .42).rot(x=90)], *[rod((x, 0, -1.6), (x, 0, 1.6), .36) for x in (-.85, .85)], rod((-1.8, 0, 0), (1.8, 0, 0), .36))
    helm = blend(.1, helm - rod((0, -5, 4.0), (0, -2.9, 4.0), 1.75), window.at(0, -3.5, 4.0), ring(4.1, .36).at(z=.3), *rivets((0, 0), 3.85, 1.35, 12, .27, 1.06),
                 *[lathe([(1.0, 0), (1.0, .9), (.6, 1.3), (0, 1.3)]).rot(y=s*90).at(s*3.1, -.2, 4.0) for s in (-1, 1)], bell(1.0, 1.8, False).at(z=7.4))
    st.add(helm.rot(z=8).at(0, -1.5, 28.6))
    for s in (-1, 1):
        st.add(pauldron(3.9, 4.4).rot(y=s*16).at(s*6.6, -.3, 25.6))
    # Scorched leather apron.
    apron = Shape(lambda x, y, z: np.maximum(np.maximum(np.abs(x)-F(3.4)-F(.1)*(24-z)*(z < 24), np.abs(y+F(4.4)+np.maximum(F(20)-z, 0)*F(.2)-F(.22)*np.cos(x*F(1.6)))-F(.5)),
                  np.maximum(z-F(24.5), F(6.8)+F(.8)*noise(x, 0*x, 0*x, .9, 2, 15)-z)), [-5.4, -8.4, 5.8], [5.4, -3.6, 24.5])
    st.add(apron, slab(fork(8.4, 4.2), 1.5).rot(x=-11.3).at(0, -7.0, 10.6), block(8.4, 1.6, 1.3, .25).at(0, -4.6, 20.2), block(2.4, 1.3, 2.2, .25).at(0, -5.3, 19.8))
    st.add([ball(.45).at(s*3.0, -4.95, z) for s in (-1, 1) for z in (22.4, 24.0)],
           [wire(curve([(s*2.8, -4.6, 24), (s*3.7, -3.9, 26.8), (s*3.9, -1.0, 28.4)], 10), .6) for s in (-1, 1)])
    # Lance: valve, twin feed, bell nozzle with its pilot flame.
    lance = [rod((0, 0, 0), (0, 0, 17), .95), block(2.0, 2.4, 3.4, .35).at(0, .2, 6.6), ring(1.0, .34).at(z=11), ring(1.0, .34).at(z=14.5), rod((0, 1.7, 5.4), (0, 1.7, 16), .5),
             block(1, 1.8, .9, .2).at(0, .9, 14.6), lathe([(1.0, 0), (1.3, 1.4), (2.1, 3.2), (3.0, 4.8), (2.8, 5.1), (1.9, 4.3), (.9, 2.8), (0, 2.6)]).at(z=15),
             wire([(-1.0, 0, 7.4), (-2.2, 0, 7.4)], .4), ring(1.0, .36).rot(y=90).at(-2.4, 0, 7.4)]
    st.add(blend(.12, *lance).along(w).at(*butt))
    flame = blend(.5, *[wire(curve([(x, 0, 0), (x*1.5+.2, .2, 1.8), (x*.8, -.1, 3.4+h)], 8), list(np.linspace(1.0, .42, len(curve([(0, 0, 0)]*3, 8))))) for x, h in ((0, 1.8), (-.8, .4), (.8, .8))])
    st.add(flame.scale(1.25).along(V([.12, -.12, 1])).at(*(butt+w*18.6)))
    grip(st, P, "r", w, 1.0)
    grip(st, P, "l", w, 1.0)
    # Fuel bells and a small furnace on the back.
    for s in (-1, 1):
        st.add(tank(15.5, 2.5).at(s*3.3, 6.0, 15.4))
    st.add(block(7, 3, 11, .4).at(0, 4.4, 16.6), slab(outline(lancet(4.0, 4.2)), 1.6, .2).at(0, 8.0, 18.4), rod((0, 6.4, 27), (0, 6.4, 34), 1.3),
           lathe([(1.3, 0), (1.5, .8), (2.3, 2.2), (2.1, 2.5), (1.3, 1.6), (0, 1.2)]).at(0, 6.4, 33.4), ring(1.35, .34).at(0, 6.4, 31.4))
    st.recess([block(2.6, 1.4, .5, .05).at(0, 9.0, 19.4+1.15*i) for i in range(3)])
    tube = curve([(-3.4, 7.8, 17), (-7.8, 6.4, 14.8), (-9.2, 1.0, 13.0), (-7.8, -3.4, 13.6), butt+w*1.0], 34)
    st.add(wire(tube, .85).carve(lambda x, y, z: F(.17)*np.sin((x+y*F(1.3)+z)*F(5))))
    st.add(scroll(1.4, 5, 4).rot(z=40).at(4.9, -3.6, 18.4), bell(1.5, 2.8, False).at(6.0, 3.4, 11.4))
    return finish(c, 95_000)


WARBAND = [
    ("81_knell_cantor.stl", build_81),
    ("82_knell_long_toll_marksman.stl", build_82),
    ("83_knell_sexton_shield_bearer.stl", build_83),
    ("84_knell_penitent_signaller.stl", build_84),
    ("85_knell_penitent_bayonet.stl", build_85),
    ("86_knell_penitent_raider.stl", build_86),
    ("87_knell_penitent_bomber.stl", build_87),
    ("88_knell_penitent_toller.stl", build_88),
    ("89_knell_anointer.stl", build_89),
    ("90_knell_furnace_penitent.stl", build_90),
]


if __name__ == "__main__":
    run(WARBAND)
