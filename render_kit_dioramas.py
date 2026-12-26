#!/usr/bin/env python3
"""Painted tabletop pictures of every terrain set, in the style of previews/deep_cut.jpg.

Needs Blender's Python module: pip install bpy scipy

    python3 render_kit_dioramas.py                  every picture
    python3 render_kit_dioramas.py street farm      only these
    PREVIEW=.4 OUT=/tmp python3 render_kit_dioramas.py rail     quick draft

Every model comes from stl/ and stands where it would on a table: trench walls joined
end to end, storeys stacked at their magnet heights. The ground is one sculpted sheet
that is level under each piece and heaped a little against its edge.
"""
import glob
import math
import os
import struct
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.join(HERE, "previews"))
SCALE = float(os.environ.get("PREVIEW", 1))
GRID = .8 if SCALE > .7 else 1.5
_meshes, _prints, _looks, _placed = {}, {}, {}, []

# dark and light of each paint; the first three are the Deep Cut's own
PAINT = dict(
    timber=((.105, .07, .043), (.42, .33, .22)), canvas=((.1, .074, .044), (.45, .37, .24)), earth=((.075, .052, .035), (.23, .172, .12)),
    figure=((.17, .115, .05), (.6, .47, .25)), stone=((.105, .09, .07), (.42, .365, .28)), concrete=((.095, .088, .073), (.36, .33, .27)),
    iron=((.06, .047, .038), (.3, .235, .18)), brick=((.115, .058, .038), (.36, .245, .17)), rust=((.075, .043, .028), (.32, .2, .125)),
    tile=((.095, .045, .03), (.31, .19, .125)), slate=((.06, .062, .065), (.27, .27, .26)), lead=((.07, .09, .08), (.3, .34, .28)),
    plaster=((.15, .118, .075), (.46, .385, .27)), green=((.035, .055, .042), (.2, .23, .165)), maroon=((.05, .014, .015), (.27, .115, .09)),
    blight=((.055, .058, .026), (.27, .27, .13)), basalt=((.042, .026, .022), (.24, .135, .09)), dead=((.08, .06, .042), (.38, .31, .22)),
    bronze=((.085, .058, .03), (.36, .275, .15)), bone=((.15, .115, .07), (.55, .48, .35)), linen=((.12, .1, .07), (.5, .43, .31)))


def path(piece, bare):
    if bare:
        hit = glob.glob(os.path.join(HERE, "stl", "floorless", f"{piece}_*.stl"))
        if hit:
            return hit[0]
    return glob.glob(os.path.join(HERE, "stl", f"{piece}_*.stl"))[0]


# ---------------------------------------------------------------- paint
class Nodes:
    """Just enough shorthand to write a shader as arithmetic."""

    def __init__(self, name):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.n, self.l = self.m.node_tree.nodes, self.m.node_tree.links
        self.body = self.n["Principled BSDF"]

    def put(self, socket, value):
        if isinstance(value, bpy.types.NodeSocket):
            self.l.new(value, socket)
        else:
            socket.default_value = value

    def math(self, op, a, b=0., c=0.):
        k = self.n.new("ShaderNodeMath")
        k.operation = op
        for s, v in zip(k.inputs, (a, b, c)):
            self.put(s, v)
        return k.outputs[0]

    def ramp(self, x, lo, hi):
        k = self.n.new("ShaderNodeMapRange")
        k.interpolation_type = "SMOOTHSTEP"
        for s, v in zip(k.inputs, (x, lo, hi, 0., 1.)):
            self.put(s, v)
        return k.outputs[0]

    def mix(self, t, a, b, how="MIX"):
        k = self.n.new("ShaderNodeMix")
        k.data_type, k.blend_type = "RGBA", how
        for s, v in zip((k.inputs[0], k.inputs[6], k.inputs[7]), (t, a, b)):
            self.put(s, (*v, 1) if isinstance(v, tuple) and len(v) == 3 else v)
        return k.outputs[2]

    def noise(self, at, scale, detail=5):
        k = self.n.new("ShaderNodeTexNoise")
        k.inputs["Scale"].default_value, k.inputs["Detail"].default_value = scale, detail
        self.l.new(at, k.inputs["Vector"])
        return k.outputs["Fac"]

    def ao(self, reach, inside=False):
        k = self.n.new("ShaderNodeAmbientOcclusion")
        k.inside, k.only_local, k.samples = inside, inside, 3
        k.inputs["Distance"].default_value = reach
        return k.outputs["AO"]


def look(name, foot=None, cap=None, roof=None, back=None):
    """A dry-brushed paint. Edges are found by measuring the solid, not the mesh, so a wall
    of two big triangles takes paint as well as a sculpted one.
    foot: height below which it is mud. cap: (height, paint) above. roof: (height, paint) on
    upward slopes. back: (op, [(nx, ny, c), ...]) earth where the op of nx*x+ny*y is over c."""
    key = (name, foot, cap, roof, str(back))
    if key in _looks:
        return _looks[key]
    k = Nodes(name)
    geo, tc = k.n.new("ShaderNodeNewGeometry"), k.n.new("ShaderNodeTexCoord")
    at, own = geo.outputs["Position"], tc.outputs["Object"]
    split, up = k.n.new("ShaderNodeSeparateXYZ"), k.n.new("ShaderNodeSeparateXYZ")
    k.l.new(own, split.inputs[0])
    k.l.new(geo.outputs["Normal"], up.inputs[0])
    x, y, z = split.outputs
    blotch, grit = k.noise(at, .045, 6), k.noise(at, .55, 3)
    wob = k.math("ADD", z, k.math("MULTIPLY_ADD", grit, 3., -1.5))
    dark, light = (tuple(v) for v in PAINT[name])

    def zone(mask, paint):
        nonlocal dark, light
        d, l = PAINT[paint]
        dark, light = k.mix(mask, dark, d), k.mix(mask, light, l)
    if cap:
        zone(k.ramp(wob, cap[0]-.4, cap[0]+.4), cap[1])
    if roof:
        zone(k.math("MULTIPLY", k.ramp(wob, roof[0]-.5, roof[0]+.5), k.ramp(up.outputs[2], .2, .3)), roof[1])
    bank = 0.
    if back:
        op, planes = back
        deep = None
        for nx, ny, c in planes:
            v = k.math("ADD", k.math("MULTIPLY", x, nx), k.math("MULTIPLY_ADD", y, ny, -c))
            deep = v if deep is None else k.math(op, deep, v)
        bank = k.ramp(k.math("MULTIPLY_ADD", grit, 3., k.math("ADD", deep, -1.5)), -.5, .5)
        zone(bank, "earth")
    if foot:
        zone(k.math("SUBTRACT", 1., k.ramp(wob, foot-.6, foot+.6)), "earth")
    edge = k.ramp(k.math("SUBTRACT", 1., k.ao(1.5, True)), .05, .42)
    edge = k.math("MULTIPLY", edge, k.ramp(k.math("ADD", grit, k.math("MULTIPLY", blotch, .5)), .4, .85))
    edge = k.math("MULTIPLY", edge, k.math("MULTIPLY_ADD", bank, -.85, 1.))     # joints in the earth stay plain
    wash = k.ramp(k.ao(5.), .25, .95)
    dust = k.math("MULTIPLY", k.ramp(up.outputs[2], .55, 1.), k.ramp(blotch, .3, .7))
    body = k.mix(k.math("MULTIPLY_ADD", dust, .2, k.math("MULTIPLY", k.ramp(grit, .3, .8), .12)), dark, light)
    body = k.mix(edge, body, light)
    body = k.mix(k.math("SUBTRACT", 1., wash), body, k.mix(1., dark, (.3, .27, .25), "MULTIPLY"))
    # mud splashed up from the ground, thinning out by about 18 mm
    splash = k.math("MULTIPLY", k.math("SUBTRACT", 1., k.ramp(k.math("MULTIPLY_ADD", blotch, 16., z), 6., 22.)), .55)
    if name != "figure":
        body = k.mix(splash, body, k.mix(edge, PAINT["earth"][0], PAINT["earth"][1]))
    tone = k.mix(k.ramp(blotch, .3, .7), (.52, .45, .38), (1., 1., 1.))
    k.put(k.body.inputs["Base Color"], k.mix(.75, body, tone, "MULTIPLY"))
    k.body.inputs["Roughness"].default_value = {"figure": .5, "iron": .55, "bronze": .5, "green": .6, "maroon": .6}.get(name, .86)
    _looks[key] = k.m
    return k.m


def soil(name="earth", stone="stone"):
    k = Nodes("ground")
    geo = k.n.new("ShaderNodeNewGeometry")
    at = geo.outputs["Position"]

    def layer(tag):
        a = k.n.new("ShaderNodeAttribute")
        a.attribute_name = tag
        return a.outputs["Fac"]
    wet, cob, sick = layer("wet"), layer("stone"), layer("sick")
    blotch, grit = k.noise(at, .03, 8), k.noise(at, .4, 6)
    d, l = PAINT[name]
    body = k.mix(k.math("ADD", k.math("MULTIPLY", k.ramp(blotch, .3, .72), .38), k.math("MULTIPLY", k.ramp(grit, .4, .8), .22)), d, l)
    sd, sl = (tuple(c*.62 for c in v) for v in PAINT[stone])
    rock = k.mix(k.math("MULTIPLY_ADD", k.ramp(k.noise(at, .16, 2), .35, .65), .4, k.math("MULTIPLY", k.ramp(grit, .3, .8), .3)), sd, sl)
    body = k.mix(cob, body, rock)
    body = k.mix(k.math("MULTIPLY", sick, .7), body, k.mix(k.ramp(grit, .3, .7), *PAINT["blight"]))
    body = k.mix(k.math("SUBTRACT", 1., k.ramp(k.ao(5.), .3, .95)), body, (.022, .016, .012))
    body = k.mix(wet, body, k.mix(1., body, (.3, .27, .25), "MULTIPLY"))
    k.put(k.body.inputs["Base Color"], body)
    k.put(k.body.inputs["Roughness"], k.math("MULTIPLY_ADD", wet, -.3, .95))
    return k.m


def water(colour=(.013, .012, .009)):
    k = Nodes("water")
    k.body.inputs["Base Color"].default_value = (*colour, 1)
    k.body.inputs["Roughness"].default_value = .1
    bump = k.n.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value, bump.inputs["Distance"].default_value = .25, .6
    k.l.new(k.noise(k.n.new("ShaderNodeNewGeometry").outputs["Position"], .07, 3), bump.inputs["Height"])
    k.l.new(bump.outputs["Normal"], k.body.inputs["Normal"])
    return k.m


# ---------------------------------------------------------------- pieces
def footprint(file):
    """Points over everything within 3 mm of the piece's underside, about one a square millimetre."""
    if file not in _prints:
        with open(file, "rb") as f:
            raw = f.read()
        v = np.frombuffer(raw[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].astype(float)
        box = v.reshape(-1, 3).min(0), v.reshape(-1, 3).max(0)
        v = v[v[:, :, 2].min(1) < box[0][2]+3]
        area = np.linalg.norm(np.cross(v[:, 1]-v[:, 0], v[:, 2]-v[:, 0]), axis=1)/2
        i = np.repeat(np.arange(len(v)), (area*1.5).astype(int)+1)
        r = np.random.default_rng(1).random((len(i), 2))
        over = r.sum(1) > 1
        r[over] = 1-r[over]
        p = v[i, 0]+(v[i, 1]-v[i, 0])*r[:, :1]+(v[i, 2]-v[i, 0])*r[:, 1:]
        _prints[file] = p[p[:, 2] < box[0][2]+3][:, :2], box
    return _prints[file]


def put(piece, x, y, z=0, turn=0, paint="timber", bare=False, settle=True, frame=True, **how):
    file = path(piece, bare)
    if how == SCRAP:
        how = DEEP_MUD.get(piece, how)
    if file not in _meshes:
        bpy.ops.wm.stl_import(filepath=file)
        first = bpy.context.object
        _meshes[file] = first.data
        first.data.materials.append(None)
        bpy.data.objects.remove(first)
    o = bpy.data.objects.new(str(piece), _meshes[file])
    bpy.context.collection.objects.link(o)
    o.matrix_world = Matrix.Translation((x, y, z)) @ Matrix.Rotation(math.radians(turn), 4, "Z")
    o.material_slots[0].link = "OBJECT"
    o.material_slots[0].material = look(paint, **how)
    _placed.append((file, x, y, z, turn, settle, frame))
    return o


def crew(*spots):
    """Figures: piece, x, y, floor height, turn."""
    for f, x, y, z, turn in spots:
        put(f, x, y, z, turn, "figure", settle=z < 1, foot=2.6)


def stack(ids, x, y, turn, looks):
    for piece, z, how in zip(ids, (0, 76, 148), looks):
        put(piece, x, y, z, turn, settle=z == 0, **how)


def turned(p, turn):
    a = math.radians(turn)
    return np.stack([p[:, 0]*math.cos(a)-p[:, 1]*math.sin(a), p[:, 0]*math.sin(a)+p[:, 1]*math.cos(a)], 1)


# ---------------------------------------------------------------- ground
def step(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


class Board:
    def __init__(self, x0, x1, y0, y1, seed=1, roll=2.2, clod=1.5):
        self.box, self.rng = (x0, x1, y0, y1), np.random.default_rng(seed)
        self.x, self.y = np.arange(x0, x1+.01, GRID), np.arange(y0, y1+.01, GRID)
        self.X, self.Y = np.meshgrid(self.x, self.y)
        zero = np.zeros_like(self.X)
        self.wet, self.stone, self.sick, self.level, self.pool = zero.copy(), zero.copy(), zero.copy(), zero.copy(), None
        self.H = self.noise(34)*roll+self.noise(6)*clod*.6+self.noise(2.2)*clod*.35

    def noise(self, size):
        """Smooth random hills about -1 to 1 high and `size` mm across."""
        shape = [int(n*GRID/size)+5 for n in self.X.shape]
        at = np.stack([(self.Y-self.box[2])/size+1.5, (self.X-self.box[0])/size+1.5])
        return ndimage.map_coordinates(self.rng.normal(0, .5, shape), at, order=3, mode="nearest")

    def lift(self, mask, z):
        """Set the general level: a mask of 0 to 1, or true where it applies."""
        self.level = self.level*(1-mask)+z*mask

    def rect(self, x0, x1, y0, y1, soft=0):
        d = np.minimum(np.minimum(self.X-x0, x1-self.X), np.minimum(self.Y-y0, y1-self.Y))
        return step(-soft/2, soft/2, d) if soft else (d >= 0).astype(float)

    def crater(self, x, y, r, deep, soak=True):
        d = np.hypot(self.X-x, self.Y-y)/r+self.noise(r*.5)*.09
        self.level += np.where(d < 1.7, -deep*np.clip(1-(d/.95)**2, 0, 1)+deep*.3*np.exp(-((d-1.08)/.2)**2), 0)
        if soak:
            self.wet = np.maximum(self.wet, .8*step(.95, .5, d))
        return self

    def ruts(self, points, gauge=26, width=8, deep=1.8, cleat=0):
        """Two wheel or track marks along a line of points."""
        p = np.array(points, float)
        t = np.linspace(0, len(p)-1, 60)
        p = np.stack([ndimage.map_coordinates(p[:, i], [t], order=min(2, len(p)-1), mode="nearest") for i in (0, 1)], 1)
        best, side, along = np.full(self.X.shape, 1e9), np.zeros(self.X.shape), np.zeros(self.X.shape)
        run = 0
        for a, b in zip(p[:-1], p[1:]):
            u = b-a
            n = np.hypot(*u)
            if n < 1e-6:
                continue
            u /= n
            s = np.clip((self.X-a[0])*u[0]+(self.Y-a[1])*u[1], 0, n)
            q = (self.X-a[0])*-u[1]+(self.Y-a[1])*u[0]
            d = np.hypot(self.X-a[0]-s*u[0], self.Y-a[1]-s*u[1])
            m = d < best
            best[m], side[m], along[m] = d[m], np.sign(q[m])*d[m], run+s[m]
            run += n
        off = np.abs(np.abs(side)-gauge/2)
        m = step(width/2+1.5, width/2-1, off)
        self.H = self.H*(1-.7*m)-m*deep+(np.exp(-((off-width/2-1.6)/1.3)**2))*deep*.4
        if cleat:
            self.H += m*.7*(np.mod(along, cleat) < cleat*.45)
        self.wet = np.maximum(self.wet, m*.6)

    def cobbles(self, mask, size=7.5):
        row = np.floor(self.Y/size)
        shift = np.mod(row*.5+np.sin(row*12.9)*.2, 1)
        col = np.floor(self.X/(size*1.35)+shift)
        fx, fy = np.mod(self.X/(size*1.35)+shift, 1)-.5, np.mod(self.Y/size, 1)-.5
        h = np.sin(row*127.1+col*311.7)*43758.5453
        h -= np.floor(h)
        there = mask+self.noise(26)*.5 > .5
        there &= h > .05
        dome = np.clip(1-(np.abs(fx)*2.12)**5-(np.abs(fy)*2.2)**5, 0, 1)**.5
        self.H = np.where(there, self.H*.25+dome*1.5+h*.6-.7, self.H)
        self.stone = np.maximum(self.stone, there*step(.2, .6, dome)*(.65+.35*h))

    def furrows(self, mask, turn, pitch=11, deep=2.6):
        a = math.radians(turn)
        s = self.X*math.cos(a)+self.Y*math.sin(a)+self.noise(40)*2
        self.H = self.H*(1-.3*mask)+mask*deep*np.cos(s*2*np.pi/pitch)*.6
        self.wet = np.maximum(self.wet, mask*.45*(np.cos(s*2*np.pi/pitch) < -.35))

    def rubble(self, n, spots=None, big=3.2):
        """Loose stones, thick around the given (x, y, spread) spots and thin elsewhere."""
        x0, x1, y0, y1 = self.box
        for i in range(n):
            if spots and i % 4:
                sx, sy, sp = spots[i % len(spots)]
                x, y = self.rng.normal((sx, sy), sp/2)
            else:
                x, y = self.rng.uniform((x0, y0), (x1, y1))
            r, a, e = self.rng.uniform(.9, big)*self.rng.uniform(.6, 1), self.rng.uniform(0, 3.14), self.rng.uniform(.6, 1)
            i0, i1 = np.searchsorted(self.x, (x-r-1, x+r+1))
            j0, j1 = np.searchsorted(self.y, (y-r-1, y+r+1))
            if i1-i0 < 2 or j1-j0 < 2:
                continue
            s = np.s_[j0:j1, i0:i1]
            dx, dy = self.X[s]-x, self.Y[s]-y
            u, v = dx*math.cos(a)+dy*math.sin(a), (dy*math.cos(a)-dx*math.sin(a))/e
            d = np.maximum(np.abs(u), np.abs(v))*.6+np.hypot(u, v)*.4
            on = d < r
            self.H[s] = np.where(on, self.H[s]+r*.8*(1-(d/r)**4), self.H[s])
            self.stone[s] = np.where(on, .55, self.stone[s])

    def flood(self, z, x0=None, x1=None, colour=(.013, .012, .009)):
        self.pool = z, self.box[0] if x0 is None else x0, self.box[1] if x1 is None else x1, colour

    def finish(self, thick=18, dirt="earth", stone="stone"):
        """Level the ground under every settled piece, then build the slab."""
        low = np.zeros(self.X.shape)
        rest = np.zeros(self.X.shape)
        for file, x, y, z, turn, settle, _ in _placed:
            if settle:
                p = turned(footprint(file)[0], turn)+(x, y)
                i, j = ((p[:, 0]-self.box[0])/GRID).round().astype(int), ((p[:, 1]-self.box[2])/GRID).round().astype(int)
                ok = (i >= 0) & (j >= 0) & (i < len(self.x)) & (j < len(self.y))
                low[j[ok], i[ok]], rest[j[ok], i[ok]] = 1, z
        base = self.level.copy()
        if low.any():
            low = ndimage.binary_closing(np.pad(low, 4), iterations=2)[4:-4, 4:-4].astype(float)
            near = ndimage.distance_transform_edt(low < .5, return_indices=True)
            far, (nj, ni) = near[0]*GRID, near[1]
            t = step(11, 1.5, far)
            z = rest[nj, ni]
            self.H = (base+self.H)*(1-t)+t*(z+.25+np.clip(self.H, -1, 1.2)*.35+.8*np.exp(-(far/1.6)**2)*(far > 0))
            self.stone *= 1-.8*step(5, 1, far)*(far > 0)
        else:
            self.H = base+self.H
        if self.pool:
            self.wet = np.maximum(self.wet, step(self.pool[0]+2.2, self.pool[0]+.3, self.H))
        ny, nx = self.X.shape
        floor = min(-thick, self.H.min()-6)
        top = np.stack([self.X, self.Y, self.H], -1).reshape(-1, 3)
        k = np.arange(nx*ny).reshape(ny, nx)
        faces = np.stack([k[:-1, :-1], k[:-1, 1:], k[1:, 1:], k[1:, :-1]], -1).reshape(-1, 4)
        self.slab(top, faces, dict(wet=self.wet, stone=self.stone, sick=self.sick), soil(dirt, stone), True)
        rim = np.concatenate([k[0, :], k[1:, -1], k[-1, -2::-1], k[-2:0:-1, 0]])
        n = len(rim)
        low = top[rim].copy()
        low[:, 2] = floor
        wall = np.concatenate([top[rim], low])
        i = np.arange(n)
        self.slab(wall, np.stack([i, i+n, (i+1) % n+n, (i+1) % n], -1), dict(wet=np.full(2*n, .35), stone=np.zeros(2*n), sick=np.zeros(2*n)), soil(dirt, stone), False)
        if self.pool:
            z, a, b, colour = self.pool
            x0, x1, y0, y1 = max(a, self.box[0]+.3), min(b, self.box[1]-.3), self.box[2]+.3, self.box[3]-.3
            v = np.array([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z)])
            self.slab(np.concatenate([v, v-(0, 0, z-floor-.5)]), np.array([(0, 1, 2, 3), (1, 0, 4, 5), (2, 1, 5, 6), (3, 2, 6, 7), (0, 3, 7, 4)]), {}, water(colour), False)
        return floor

    def slab(self, verts, faces, layers, material, smooth):
        m = bpy.data.meshes.new("ground")
        m.vertices.add(len(verts))
        m.vertices.foreach_set("co", verts.astype("f4").ravel())
        m.loops.add(faces.size)
        m.loops.foreach_set("vertex_index", faces.astype("i4").ravel())
        m.polygons.add(len(faces))
        m.polygons.foreach_set("loop_start", np.arange(0, faces.size, 4, dtype="i4"))
        m.polygons.foreach_set("use_smooth", np.full(len(faces), smooth))
        for tag, v in layers.items():
            m.attributes.new(tag, "FLOAT", "POINT").data.foreach_set("value", v.astype("f4").ravel())
        m.materials.append(material)
        m.update(calc_edges=True)
        bpy.context.collection.objects.link(bpy.data.objects.new("ground", m))


# ---------------------------------------------------------------- picture
def aim(o, spot, target):
    bpy.context.scene.collection.objects.link(o)
    o.location, o.rotation_euler = spot, (Vector(target)-Vector(spot)).to_track_quat("-Z", "Y").to_euler()


def shoot(name, board, view=(-165, -822, 800), sun=(-900, 640, 880), power=.86, floor=-18, fill=.96, ground=.5, lens=47, sky=.62):
    """Frame the pieces, plus the given share of the board, and light it like the Deep Cut."""
    scene = bpy.context.scene
    pts = []
    for file, x, y, z, turn, _, frame in _placed:
        if frame:
            lo, hi = footprint(file)[1]
            c = turned(np.array([(a, b) for a in (lo[0], hi[0]) for b in (lo[1], hi[1])]), turn)+(x, y)
            pts += [(*p, z+h) for p in c for h in (lo[2], hi[2])]
    x0, x1, y0, y1 = board.box
    mx, my = (x0+x1)/2, (y0+y1)/2
    pts += [(mx+sx*(x1-x0)/2*ground, my+sy*(y1-y0)/2*ground, 0) for sx in (-1, 1) for sy in (-1, 1)]
    pts = np.array(pts)
    f = -np.array(view, float)
    f /= np.linalg.norm(f)
    r = np.cross(f, (0, 0, 1))
    r /= np.linalg.norm(r)
    u = np.cross(r, f)
    wide, high = 1800, 1125
    target, far = pts.mean(0), 900.
    for _ in range(60):
        q = pts-target
        deep = far+q@f
        a, b = q@r/deep*lens/36, q@u/deep*lens/36*wide/high
        target = target+r*(a.max()+a.min())/2*far*36/lens*.7+u*(b.max()+b.min())/2*far*36/lens*high/wide*.7
        far *= 1+.6*(max(np.ptp(a), np.ptp(b))/fill-1)
    cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
    cam.data.lens, cam.data.clip_start, cam.data.clip_end = lens, 1, 20000
    aim(cam, target-f*far, target)
    scene.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=16000, location=(mx, my, floor-.2))
    k = Nodes("table")
    k.body.inputs["Base Color"].default_value, k.body.inputs["Roughness"].default_value = (.035, .035, .038, 1), .9
    bpy.context.object.data.materials.append(k.m)
    world = bpy.data.worlds.new("world")
    scene.world, world.use_nodes = world, True
    back = world.node_tree.nodes["Background"]
    back.inputs[0].default_value, back.inputs[1].default_value = (.5, .57, .68, 1), sky
    s = max(x1-x0, (y1-y0)*1.3)/840
    mid = Vector((mx, my, 20))
    for d, e, size, tint in ((sun, 6.5e7*power, 230, (1, .86, .68)), ((900, -760, 680), 6e6, 600, (.7, .82, 1))):
        lamp = bpy.data.lights.new("lamp", "AREA")
        lamp.energy, lamp.size, lamp.color = e*s*s, size*s, tint
        aim(bpy.data.objects.new("lamp", lamp), mid+Vector(d)*s, mid)
    scene.render.engine = "CYCLES"
    scene.cycles.samples, scene.cycles.use_denoising = (28 if SCALE == 1 else 16), True
    scene.cycles.use_adaptive_sampling, scene.cycles.adaptive_threshold = True, .03
    scene.cycles.max_bounces = 5
    scene.render.threads_mode, scene.render.threads = "FIXED", int(os.environ.get("THREADS", os.cpu_count()))
    scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = wide, high, int(100*SCALE)
    scene.view_settings.view_transform, scene.view_settings.look = "AgX", "AgX - Medium High Contrast"
    scene.render.image_settings.file_format, scene.render.image_settings.quality = "JPEG", 90
    scene.render.filepath = os.path.join(OUT, name+".jpg")
    bpy.ops.render.render(write_still=True)


# ---------------------------------------------------------------- the sets
LINE, INNER, OUTER = ("MAXIMUM", [(0, 1, 47)]), ("MAXIMUM", [(0, 1, 75), (1, 0, 75)]), ("MINIMUM", [(0, 1, 47), (1, 0, 47)])
Q = math.sqrt(.5)
BENDS = {67: ("MAXIMUM", [(0, 1, 47), (Q, Q, 94*Q+13)]), 68: ("MINIMUM", [(0, 1, 47), (-Q, Q, -26*Q+13)])}
SCRAP = dict(foot=3.9)
# Scatter with deeper ground of its own.
DEEP_MUD = {"12": dict(foot=7.2), "40": dict(foot=2.6), "39": dict(foot=3.9, back=("MINIMUM", [(0, 1, -15.5)])), "38": dict(foot=2.9), "140": dict(foot=5.2), "135": dict(foot=5)}


def wall(piece, x, y, turn, paint="timber", bags=46.5, **kw):
    n = int(piece)
    back = {4: INNER, 15: OUTER, **BENDS}.get(n, LINE)
    put(piece, x, y, 0, turn, paint, back=back, cap=(bags, "canvas") if bags else None, **kw)


def trench():
    b = Board(-345, 400, -300, 330, 3)
    for p, x, y, a, c, bags in (("16", -304, 70, 0, "timber", 46.5), ("06", -240, 70, 0, "timber", 46.5), ("18", -120, 70, 0, "timber", 46.5), ("01", 0, 70, 0, "timber", 46.5),
                                ("05", 120, 70, 0, "concrete", None), ("04", 240, 42, 0, "timber", 46.5), ("03", 268, 42, -90, "stone", None), ("02", 268, -78, -90, "timber", 46.5),
                                ("17", 268, -198, -90, "timber", 46.5), ("15", 198, 0, 180, "timber", 46.5), ("02", 88, 0, 180, "timber", 46.5), ("01", -32, 0, 180, "timber", 46.5),
                                ("18", -152, 0, 180, "timber", 46.5), ("17", -272, 0, 180, "timber", 46.5), ("01", 198, -230, 90, "timber", 46.5), ("16", 198, -294, 90, "timber", 46.5)):
        wall(p, x, y, a, c, bags)
    for x in (78, -42, -162, -282):
        put("07", x, 0)
    for y in (-50, -170, -290):
        put("07", 268, y, 0, 90)
    put("19", 38, 35, 16, 90, settle=False)
    for p, x, y, a, c in (("10", -205, 215, 6, "timber"), ("10", -60, 232, -10, "timber"), ("12", 105, 215, 18, "stone"), ("35", 235, 225, -12, "iron"), ("08", -260, -165, 8, "canvas"),
                          ("11", -120, -160, 20, "timber"), ("13", -20, -195, -15, "iron"), ("39", -215, -262, 0, "timber"), ("14", 85, -195, 15, "stone")):
        put(p, x, y, 0, a, c, **SCRAP)
    for c in ((-290, 235, 30, 8), (20, 290, 34, 9), (-130, 285, 22, 6), (180, 285, 26, 7), (300, 170, 26, 7), (-60, -258, 26, 7), (30, -140, 17, 4)):
        b.crater(*c)
    b.ruts([(-345, -215), (-170, -212), (-60, -235), (40, -300)], 24, 6, 1.4)
    b.rubble(500, [(-180, 150, 60), (290, 240, 60), (60, 230, 60)])
    b.wet = np.maximum(b.wet, .55*b.rect(-300, 268, 2, 68, 8))
    b.flood(-4.5)
    crew(("84", 150, 84, 16, 178), ("85", 205, 84, 16, 184), ("75", 40, 34, 28, 95), ("86", -70, 34, 7, 85), ("88", -205, 36, 7, 95), ("87", 252, -140, 16, 92), ("90", 232, -60, 7, 5),
         ("89", 225, -190, 7, 0), ("82", -110, -225, 0, 200), ("78", 40, 175, 0, 10))
    shoot("diorama_assembly", b, floor=b.finish())


def foam():
    b = Board(-332, 272, -322, 178, 5)
    b.lift(1, 50)
    b.lift(b.rect(-400, 400, -140, 46), 0)
    b.lift(b.rect(-93, 93, -400, -100), 0)
    top = dict(cap=(50.5, "canvas"))
    for p, x, y, a, c in ((50, -330, 0, 0, "timber"), (53, -210, 0, 0, "stone"), (58, -90, 0, 0, "concrete"), (51, 30, 0, 0, "timber"), (50, 150, 0, 0, "timber"), (54, -273, -94, 180, "timber"), (56, -47, -94, 180, "timber"),
                          (60, -153, -94, 180, "timber"), (56, 47, -94, -90, "timber"), (59, 273, -94, 180, "timber"), (52, -47, -320, 90, "iron"), (61, 47, -200, -90, "timber")):
        put(p, x, y, 0, a, c, settle=False, **top)
    for x in (-330, -210, -90, 30, 150):
        put(62, x, -92, 0, 0, settle=False)
    for y in (-202, -322):
        put(62, 45, y, -.3, 90, settle=False)
    put(65, 222, -122, 16, 90, settle=False)
    for x, y, a in ((-330, 46, 0), (-210, 46, 0), (150, 46, 0), (-213, -140, 180), (-93, -318, 90), (93, -198, -90)):
        put(64, x, y, 50, a, "canvas", foot=2.2)
    for p, x, y, a, c in (("09", -250, 128, 15, "earth"), ("10", -90, 130, -8, "timber"), ("12", 70, 128, 20, "stone"), ("11", 215, 132, -14, "timber"), ("08", -260, -250, 12, "canvas"), ("36", 205, -245, -20, "iron")):
        put(p, x, y, 50, a, c, **SCRAP)
    b.crater(5, 85, 20, 5, False).crater(-180, -230, 24, 6, False).crater(160, -185, 15, 4, False)
    b.rubble(300, [(-150, 130, 60), (180, -210, 40)])
    crew(("84", -150, 14, 16, 180), ("85", -270, 14, 16, 176), ("75", 30, -30, 8, 170), ("86", -215, -50, 8, 90), ("88", 190, -46, 31, 95), ("89", 10, -170, 8, 5), ("90", -20, -262, 8, 190),
         ("82", 120, 82, 50, 185), ("87", 100, -50, 8, 270))
    shoot("foam_trench_diorama", b, floor=b.finish(14), ground=1, fill=1.0)


def crooked():
    b = Board(-150, 700, -175, 290, 7)
    x, y, a = -60., 125., 0
    face = 34.

    def add(p, turn=0, length=120, paint="timber", bags=46.5):
        nonlocal x, y, a
        c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
        wall(p, x+s*face, y-c*face, a, paint, bags)
        spots.append((x, y, a))
        x, y = (x+c*length, y+s*length) if not turn else (x+c*60, y+s*60)
        if turn:
            a += turn
            x, y = x+math.cos(math.radians(a))*60, y+math.sin(math.radians(a))*60
    spots = []
    wall("16", x-64, y-face, 0)
    add(67, -45)
    add(66)
    add(68, 45)
    add("05", paint="concrete", bags=None)
    add(68, 45)
    add("02")
    add(67, -45)
    add("17", 0, 62)
    for i, reach in ((1, -72), (3, -72), (5, -72)):
        px, py, t = spots[i]
        c, s = math.cos(math.radians(t)), math.sin(math.radians(t))
        put("07", px-s*(reach-30)*1., py+c*(reach-30), 0, t)
    for p, px, py, t, c in (("10", 150, 185, -14, "timber"), ("10", 285, 195, 6, "timber"), ("12", 420, 235, 20, "stone"), ("35", 45, 235, 10, "iron"), ("11", -45, -40, 15, "timber"),
                            ("08", 60, -120, 10, "canvas"), ("13", 440, -85, -12, "iron"), ("36", 545, -45, 15, "iron"), ("37", 620, 60, 10, "stone")):
        put(p, px, py, 0, t, c, **SCRAP)
    for c in ((210, 245, 26, 8), (350, 245, 24, 7), (110, 240, 18, 5), (500, 262, 24, 6), (-100, 245, 26, 7), (-90, -115, 26, 7), (590, -125, 28, 8), (330, -135, 16, 4)):
        b.crater(*c)
    b.ruts([(-150, 20), (20, -75), (200, -130), (420, -140), (700, -60)], 26, 6, 1.5)
    b.rubble(500, [(200, 200, 80), (450, 230, 70)])
    b.flood(-4.5)
    out = [("75", 118, 62, 0, 40), ("84", 85, 100, 0, 35)]
    px, py, t = spots[3]
    out += [("85", px+35, py-17, 16, 178), ("86", px+88, py-17, 16, 183), ("88", px+60, py-75, 7, 90), ("90", px-55, py-85, 0, 60), ("89", 560, 60, 0, 40), ("82", 20, -30, 0, 130)]
    crew(*out)
    shoot("crooked_line", b, floor=b.finish(), ground=.62, fill=.98)


ROAD = dict(paint="stone")


def bridge():
    b = Board(-400, 335, -205, 205, 9, 1.6, 1.2)
    bank = b.noise(30)*5
    b.lift(1, 7)
    b.lift(step(80, 60, np.abs(b.Y)+bank)*step(-262, -282, b.X), 0)
    b.lift(step(-176, -146, b.X+bank*(np.abs(b.Y) > 70)*1.5), -6)
    b.lift(((b.X > 166) | (b.X > 150.4) & (np.abs(b.Y) < 60)).astype(float), 50)
    for p, x, y, a in ((128, -75, 0, 0), (129, 75, 0, 0), (127, -215, 0, 0), (130, -335, 0, 0), (131, 150, -118, -90), (131, 150, 118, -90)):
        put(p, x, y, 0, a, settle=p in (127, 130), **ROAD, frame=True)
    road = step(58, 40, np.abs(b.Y+b.noise(50)*6))
    b.cobbles(np.clip(road*(b.X > 151)+road*(b.X < -262), 0, 1))
    b.crater(-250, -150, 26, 7).crater(262, 130, 22, 6, False).crater(-345, 150, 28, 7)
    for p, x, y, z, a, c in (("10", -330, -130, 7, 12, "timber"), ("11", -205, 135, 7, -20, "timber"), ("08", 265, -95, 50, 100, "canvas"), ("35", 262, 60, 50, 80, "iron"), ("13", 290, -160, 50, 10, "iron"), ("12", -210, -105, 7, 20, "stone")):
        put(p, x, y, z, a, c, **SCRAP)
    b.rubble(450, [(-165, -120, 45), (-165, 120, 45), (240, 100, 50), (-150, -60, 25)], 4)
    b.flood(1.4, -260, 170, (.011, .014, .011))
    crew(("75", -105, -8, 50, 85), ("84", -45, 20, 50, 80), ("85", 20, 22, 50, 95), ("82", -335, 0, 78, 85), ("88", 218, -8, 50, 270), ("89", 292, 12, 50, 290), ("90", 150, -120, 50, 270), ("86", -258, -92, 7, 20))
    shoot("fortified_bridge_diorama", b, view=(-330, -822, 640), sun=(-900, -420, 820), floor=b.finish(16), ground=.8, fill=.97)


def rail(bare):
    b = Board(-270, 375, -200, 245, 11, 1.6, 1.3)
    how = {73: dict(paint="brick", roof=(60, "slate")), 71: dict(paint="brick", cap=(62, "iron")), 69: dict(paint="brick"), 70: dict(paint="timber", roof=(55, "slate")), 72: dict(paint="iron", cap=(21, "maroon")), 74: dict(paint="iron", cap=(20, "green"))}
    for p, x, y, a in ((73, -112, 138, 0), (71, 205, 150, 0), (69, -160, -78, 0), (70, 78, 62, 0), (72, 62, -122, 0), (74, 280, -122, 0)):
        put(p, x, y, 0, a, bare=bare, **how[p])
    b.level += 2.2*step(44, 30, np.abs(b.Y+122))*step(-72, -60, b.X)
    yard = b.rect(-275, 170, -72, 80, 24)
    b.cobbles(yard*.95)
    b.ruts([(375, 50), (290, 40), (200, 10), (140, -55)], 24, 6, 1.5)
    for p, x, y, a, c in (("11", 300, -20, 20, "timber"), ("08", -110, -175, 6, "canvas"), ("13", 320, 110, 80, "iron"), ("10", 180, -180, 4, "timber")):
        put(p, x, y, 0, a, c, **SCRAP)
    b.crater(225, 45, 24, 7).crater(320, 200, 28, 7).crater(330, -180, 20, 5)
    b.rubble(700, [(-160, -150, 40), (60, -175, 60), (220, 40, 50), (-60, 20, 40)], 3.4)
    b.flood(-4)
    crew(("75", -160, -150, 0, 10), ("84", -95, 10, 0, 40), ("85", 170, -20, 0, 330), ("82", 205, 150, 103.3, 20), ("88", 235, -65, 0, 20), ("86", -235, -160, 0, 340), ("90", 270, 105, 0, 30), ("89", -45, 5, 0, 300), ("87", 62, -122, 27.8, 10))
    shoot("blackbell_junction"+("_floorless" if bare else ""), b, view=(-330, -822, 700), sun=(-900, -560, 860), floor=b.finish(dirt="earth"), ground=.75)


def platform(bare):
    b = Board(-215, 265, -165, 180, 13, 1.4, 1.2)
    put(73, 0, 72, 0, 0, "brick", bare, roof=(60, "slate"))
    put(72, -72, -92, 0, 0, "iron", cap=(21, "maroon"))
    put(74, 145, -92, 0, 0, "iron", cap=(20, "green"))
    b.level += 2.2*step(44, 30, np.abs(b.Y+92))
    b.cobbles(b.rect(-215, 190, -50, 180, 30)*.95)
    put("11", 190, 5, 0, 20, "timber", **SCRAP)
    put("13", -170, 20, 0, 70, "iron", **SCRAP)
    b.crater(205, 95, 26, 7)
    b.rubble(450, [(0, -135, 90), (200, 60, 50)], 3.4)
    b.flood(-4)
    crew(("75", -20, -38, 0, 190), ("84", 20, -34, 0, 170), ("85", 150, -36, 0, 200), ("90", -150, -36, 0, 160))
    shoot("blackbell_platform"+("_floorless" if bare else ""), b, view=(-330, -822, 640), sun=(-900, -560, 860), floor=b.finish(), ground=.8)


def abbey(bare):
    b = Board(-225, 235, -170, 185, 15, 1.8, 1.4)
    for p, x, y, a in ((44, -12, -78, 0), (45, -120, 82, 25), (46, 105, 88, -8)):
        put(p, x, y, 0, a, "stone", bare, roof=(70, "slate") if p == 46 else None)
    d = np.hypot((b.X+5)/110, (b.Y-10)/75)
    b.cobbles(np.maximum(step(1.15, .8, d), b.rect(-40, 16, -180, 0, 12)))
    for p, x, y, a, c in (("12", 175, -25, -15, "stone"), ("12", 150, -105, 20, "stone"), ("14", 5, 25, 10, "stone"), ("08", -140, -120, 12, "canvas"), ("10", 60, -145, -6, "timber"), ("37", -25, 130, 5, "stone")):
        put(p, x, y, 0, a, c, **SCRAP)
    b.crater(-180, -35, 28, 8).crater(200, -145, 22, 6).crater(195, 25, 14, 4)
    b.rubble(700, [(-60, -40, 40), (60, 30, 40), (-120, 20, 35), (100, 30, 35)], 4)
    b.flood(-4.2)
    crew(("75", -12, -112, 0, 0), ("84", -45, 5, 0, 60), ("85", 55, -20, 0, 30), ("88", 60, 20, 0, 10), ("89", -145, -75, 0, 330))
    shoot("last_vigil_abbey"+("_floorless" if bare else ""), b, view=(-300, -822, 700), sun=(-900, -520, 860), floor=b.finish(), ground=.86)


def farm(bare):
    b = Board(-235, 245, -175, 190, 17, 2, 1.4)
    for p, x, y, a, c, how in ((47, 5, -62, 0, "plaster", dict(foot=14)), (48, -118, 88, 20, "timber", {}), (49, 112, 92, -8, "timber", {})):
        put(p, x, y, 0, a, c, bare, roof=(60, "tile") if p == 47 else (60, "slate"), **how)
    field = b.rect(118, 260, -190, -8, 10)
    b.furrows(field, 12)
    b.cobbles(step(1.1, .7, np.hypot((b.X-10)/75, (b.Y-22)/36))*.8)
    b.ruts([(-235, -120), (-130, -75), (-60, 15), (30, 28), (90, 20), (245, 14)], 26, 7, 2)
    for p, x, y, a, c in (("11", 62, 30, 12, "timber"), ("08", -110, -140, 14, "canvas"), ("41", -190, -10, 60, "dead"), ("13", -20, 60, 30, "timber"), ("10", 185, -60, 78, "timber")):
        put(p, x, y, 0, a, c, **SCRAP)
    b.crater(-175, -135, 24, 7).crater(195, -135, 26, 8)
    b.rubble(350, [(0, 10, 60), (-120, 20, 40)], 3)
    b.flood(-4.4)
    crew(("75", 8, -15, 0, 10), ("84", -70, -35, 0, 120), ("85", -115, 60, 0, 20), ("88", 105, 25, 0, 50), ("89", -45, -135, 0, 340))
    shoot("cinderbrook_farm"+("_floorless" if bare else ""), b, view=(-300, -822, 700), sun=(-900, -520, 860), floor=b.finish(), ground=.86)


def centre(bare):
    b = Board(-275, 285, -190, 200, 19, 2.6, 1.7)
    for p, x, y, a, c, how in ((20, 165, 95, 0, "concrete", dict(foot=3)), (22, -25, 118, 12, "timber", dict(foot=3)), (21, -190, 95, 14, "stone", {}), (23, -120, -52, -28, "rust", dict(foot=6)),
                               (24, 25, -12, 0, "canvas", dict(foot=3)), (25, 170, -75, -20, "iron", dict(foot=3))):
        put(p, x, y, 0, a, c, bare, **how)
    b.ruts([(-275, 60), (-190, -5), (-120, -52)], 48, 13, 2.4, 6)
    for p, x, y, a, c in (("10", -20, -120, 6, "timber"), ("35", -210, -130, 20, "iron"), ("34", 75, 40, 55, "concrete"), ("11", 235, -20, 30, "timber"), ("13", 105, -120, 10, "iron"), ("08", 50, -165, 0, "canvas")):
        put(p, x, y, 0, a, c, **SCRAP)
    for c in ((-55, 30, 32, 10), (-120, -140, 26, 8), (235, -150, 28, 8), (90, 170, 20, 6), (-105, 165, 24, 7), (255, 40, 18, 5), (-245, -50, 20, 6)):
        b.crater(*c)
    b.rubble(600, [(-190, 40, 40), (165, 20, 40), (-60, 30, 40)], 3.6)
    b.flood(-5)
    crew(("82", -25, 118, 79, 190), ("90", 165, 95, 77, 200), ("84", -185, 80, 0 if bare else 3, 190), ("85", 25, 32, 4, 185), ("86", 130, -125, 0, 150), ("88", 110, -30, 0, 50), ("75", -60, -90, 0, 35), ("89", -185, -85, 0, 340))
    shoot("battlefield_centerpieces"+("_floorless" if bare else ""), b, view=(-230, -822, 740), sun=(-900, -300, 860), floor=b.finish(), ground=.86)


def faction():
    b = Board(-285, 285, -190, 205, 21, 2.2, 1.5)
    wall(26, -265, 85, 0, "stone", None)
    wall(26, -145, 85, 0, "stone", None)
    wall(29, 25, 85, 0, "basalt", None)
    wall(29, 145, 85, 0, "basalt", None)
    for p, x, y, a, c in ((27, -205, 20, 0, "bronze"), (28, 190, 8, -10, "basalt"), (33, 75, 20, 8, "basalt"), (30, -190, -100, 15, "blight"), (31, -75, -105, 10, "blight"), (32, 65, -100, 0, "stone"),
                          ("12", 150, -130, 10, "stone"), ("37", 0, -155, 12, "stone"), ("08", -110, 28, -8, "canvas")):
        put(p, x, y, 0, a, c, **SCRAP)
    near = np.hypot((b.X+150)/150, (b.Y+110)/75)+b.noise(30)*.12
    b.sick = step(1.05, .55, near)
    b.wet = np.maximum(b.wet, .5*step(.9, .5, near))
    b.crater(-255, -40, 20, 6).crater(-125, -165, 20, 6).crater(-15, -45, 24, 7).crater(235, -110, 26, 7).crater(-250, -160, 18, 6).crater(5, 165, 22, 6)
    b.cobbles(step(1, .6, np.hypot((b.X-65)/62, (b.Y+100)/55)))
    b.rubble(500, [(130, 20, 60), (60, -100, 50), (-150, 40, 60)], 3.4)
    b.flood(-3.8, colour=(.02, .021, .009))
    crew(("84", -205, 100, 16, 178), ("85", -85, 100, 16, 184), ("75", 85, 100, 16, 176), ("86", 205, 100, 16, 182), ("88", 30, -65, 0, 320), ("90", 235, -75, 0, 210), ("89", 135, -40, 0, 340), ("82", -130, -30, 0, 190))
    shoot("faction_terrain_diorama", b, view=(-200, -822, 720), sun=(-900, -300, 860), floor=b.finish(), ground=.86)


def forest():
    b = Board(-255, 265, -180, 190, 23, 3, 1.8)
    for p, x, y, a in ((41, -150, 95, 10), (41, 140, 110, 160), (42, 5, 55, 0), (43, -75, -70, 8), (43, 150, -30, -30), (42, -190, -85, 90), (41, 85, -120, 200)):
        put(p, x, y, 0, a, "dead", foot=3.4)
    for p, x, y, a, c in (("10", 10, -140, 6, "timber"), ("12", 215, 60, 15, "stone"), ("10", -30, 145, -5, "timber"), ("38", 20, -30, 10, "timber")):
        put(p, x, y, 0, a, c, **SCRAP)
    for c in ((-85, 20, 26, 8), (85, 15, 26, 9), (225, -120, 28, 8), (-125, -145, 22, 7), (75, 165, 22, 6), (-225, 20, 20, 6), (-215, 150, 22, 6), (210, 155, 20, 6)):
        b.crater(*c)
    b.rubble(500, None, 2.6)
    b.flood(-4.2)
    crew(("75", 0, 45, 0, 10), ("84", -110, -30, 0, 160), ("85", 100, -55, 0, 20), ("88", -35, -115, 0, 350), ("89", 180, 20, 0, 50))
    shoot("blasted_forest_diorama", b, view=(-230, -822, 700), sun=(-900, 300, 760), floor=b.finish(), ground=.84)


def scatter():
    b = Board(-345, 350, -212, 205, 25, 2.2, 1.6)
    b.ruts([(-345, -8), (-200, 2), (-40, -4), (120, -2), (350, -12)], 28, 6, 2)
    for p, x, y, a, c in (("39", -268, 140, 6, "timber"), ("40", -150, 158, 0, "bronze"), ("140", -36, 150, 0, "linen"), ("36", 72, 152, -10, "iron"), ("14", 164, 148, -6, "stone"), ("139", 272, 140, 16, "bone"),
                          ("143", -296, 38, 0, "stone"), ("136", -204, 58, 6, "iron"), ("138", -104, 62, -6, "iron"), ("37", -14, 66, 6, "bronze"), ("142", 66, 60, 0, "bone"), ("135", 166, 56, -8, "timber"), ("12", 284, 42, -8, "dead"),
                          ("134", -286, -62, 14, "canvas"), ("13", -182, -58, -8, "iron"), ("11", -86, -62, 8, "timber"), ("38", 32, -60, 4, "timber"), ("35", 160, -48, -8, "iron"), ("34", 284, -46, 8, "concrete"),
                          ("09", -262, -152, 12, "earth"), ("137", -146, -142, -4, "timber"), ("141", -42, -150, 5, "timber"), ("08", 72, -146, 4, "canvas"), ("10", 186, -134, -8, "timber"), ("10", 292, -128, 10, "timber")):
        put(p, x, y, 0, a, c, **SCRAP)
    for c in ((-214, -8, 18, 5), (118, 104, 20, 6), (-90, -190, 18, 5), (232, -186, 20, 6), (330, 96, 18, 5), (-330, 90, 14, 4), (12, -182, 18, 5), (118, -182, 18, 5)):
        b.crater(*c)
    b.rubble(600, [(160, 100, 60), (-20, 60, 60)], 2.6)
    b.flood(-4.2)
    crew(("75", -246, 12, 0, 0), ("84", 112, -92, 0, 150), ("85", -140, 2, 0, 10), ("88", 228, 4, 0, 240), ("89", -226, -112, 0, 120), ("86", 16, 6, 0, 170))
    shoot("scatter_objectives_diorama", b, view=(-160, -822, 860), sun=(-900, -260, 860), floor=b.finish(), ground=.86)


def newcomers():
    """The ten additions, 134-143, closer to."""
    b = Board(-228, 232, -138, 142, 25, 2.2, 1.6)
    b.ruts([(-228, 8), (-90, 12), (40, 2), (232, 12)], 28, 6, 2)
    for p, x, y, a, c in (("136", -176, 82, 8, "iron"), ("140", -64, 90, 6, "linen"), ("143", 38, 88, 0, "stone"), ("139", 152, 82, 14, "bone"),
                          ("138", -172, -26, 6, "iron"), ("142", -74, -8, 0, "bone"), ("135", 24, -14, -6, "timber"), ("137", 134, -14, -8, "timber"),
                          ("134", -92, -92, 14, "canvas"), ("141", 48, -98, 5, "timber")):
        put(p, x, y, 0, a, c, **SCRAP)
    for c in ((-186, -98, 26, 8), (184, -84, 28, 8), (196, 14, 16, 5), (-208, 28, 14, 4), (-16, 42, 14, 4)):
        b.crater(*c)
    b.rubble(420, [(130, 40, 50), (30, 40, 50)], 2.4)
    b.flood(-4.2)
    crew(("75", 92, 46, 0, 0), ("85", -118, 36, 0, 20), ("88", 128, -66, 0, 340), ("84", -18, -58, 0, 150))
    shoot("scatter_new_pieces", b, view=(-130, -822, 800), sun=(-900, -300, 820), floor=b.finish(), ground=.86)


def markers():
    """The six objective markers, 144-149, with somebody arguing over each."""
    b = Board(-128, 130, -74, 78, 25, 1.6, 1.2)
    for p, x, y, a, c in (("144", -84, 26, 0, "iron"), ("148", -28, 34, 6, "timber"), ("146", 32, 32, -4, "stone"), ("149", 88, 34, 0, "iron"),
                          ("145", -52, -30, 8, "timber"), ("147", 46, -36, -8, "timber")):
        put(p, x, y, 0, a, c, **SCRAP)
    for c in ((-4, -48, 15, 5), (100, -56, 13, 4), (-108, -48, 14, 4), (62, 66, 14, 4)):
        b.crater(*c)
    b.rubble(260, None, 1.7)
    b.flood(-3.2)
    crew(("75", -4, -4, 0, 0), ("84", -98, -22, 0, 150), ("85", -4, 62, 0, 20), ("88", 104, -18, 0, 240))
    shoot("objective_markers", b, view=(-90, -620, 430), sun=(-700, -300, 560), floor=b.finish(), ground=.86)


HOMES = dict(
    apothecary=((112, 113, 114), [dict(paint="stone"), dict(paint="brick"), dict(paint="brick", roof=(6, "tile"))]),
    tavern=((115, 116, 117), [dict(paint="stone"), dict(paint="plaster"), dict(paint="plaster", roof=(6, "tile"))]),
    townhouse=((91, 92, 93), [dict(paint="stone"), dict(paint="plaster"), dict(paint="plaster", roof=(6, "tile"))]),
    belltower=((118, 119, 120), [dict(paint="stone"), dict(paint="stone"), dict(paint="stone", roof=(6, "slate"))]),
    basilica=((121, 122, 123), [dict(paint="stone"), dict(paint="stone"), dict(paint="stone", roof=(14, "lead"))]))


def street():
    b = Board(-400, 420, -215, 130, 27, 1.2, 1)
    for who, x, y, a in (("apothecary", -325, 22, 0), ("tavern", -160, 18, 0), ("basilica", 22, 22, 90), ("townhouse", 185, 14, 0), ("belltower", 335, 12, -4)):
        stack(HOMES[who][0], x, y, a, HOMES[who][1])
    b.cobbles(b.rect(-500, 500, -260, 200)*.9, 8.5)
    for p, x, y, a, c in (("08", -265, -120, 8, "canvas"), ("10", -130, -150, -6, "timber"), ("35", 255, -135, 12, "iron"), ("11", -205, -90, 12, "timber"), ("13", 130, -105, 20, "iron"), ("08", 60, -165, -4, "canvas"), ("36", 370, -110, 10, "iron")):
        put(p, x, y, 0, a, c, **SCRAP)
    b.crater(-20, -135, 26, 7).crater(190, -165, 22, 6).crater(-345, -165, 20, 5)
    b.rubble(900, [(-240, -70, 50), (110, -75, 50), (270, -75, 50), (-20, -130, 40)], 4.5)
    b.flood(-4)
    crew(("75", 22, -110, 0, 0), ("84", -60, -100, 0, 150), ("85", 90, -125, 0, 20), ("88", 300, -90, 0, 350), ("89", -300, -90, 0, 10), ("90", 215, -100, 0, 160), ("86", -170, -170, 0, 200))
    shoot("frontline_street", b, view=(-300, -1000, 520), sun=(-1050, -420, 620), power=.95, floor=b.finish(), ground=.9, lens=50)


def home(who, seed, props, people, turn=0, craters=(), w=140, d=(-165, 105), view=(-420, -850, 420)):
    b = Board(-w, w, *d, seed, 1.2, 1)
    stack(HOMES[who][0], 0, 0, turn, HOMES[who][1])
    b.cobbles(b.rect(-w-50, w+50, -300, 300)*.9, 8.5)
    for p, x, y, a, c in props:
        put(p, x, y, 0, a, c, **SCRAP)
    for c in craters:
        b.crater(*c)
    b.rubble(420, [(-w*.6, -80, 40), (w*.6, -80, 40), (0, -90, 50)], 4)
    b.flood(-4)
    crew(*people)
    shoot("card_"+who, b, view=view, sun=(-1050, -420, 620), power=.95, floor=b.finish(), ground=.9, lens=50)


def doors():
    b = Board(-92, 92, -62, 62, 29, .7, .6)
    b.cobbles(b.rect(-200, 200, -200, 200)*.95, 7)
    put(132, -45, 8, 0, -8, "timber", cap=None)
    put(133, 45, 10, 0, 170, "timber")
    crew(("84", 1, -6, 0, 15))
    b.rubble(140, None, 2.6)
    shoot("card_doors", b, view=(-160, -822, 430), sun=(-1000, -500, 640), power=.85, floor=b.finish(10), ground=.62)


SCENES = dict(
    bridge=bridge, trench=trench, foam=foam, crooked=crooked, faction=faction, forest=forest, scatter=scatter, newcomers=newcomers, markers=markers, street=street, doors=doors,
    **{n: lambda f=f: f(True) for n, f in dict(rail=rail, platform=platform, abbey=abbey, farm=farm, centre=centre).items()},
    **{n+"_floor": lambda f=f: f(False) for n, f in dict(rail=rail, platform=platform, abbey=abbey, farm=farm, centre=centre).items()},
    apothecary=lambda: home("apothecary", 31, [("08", -85, -125, 8, "canvas"), ("11", 95, -110, -15, "timber")], [("75", 5, -118, 0, 0), ("89", -40, -105, 0, 330), ("84", 60, -140, 0, 200)], craters=[(-105, -70, 18, 5)]),
    tavern=lambda: home("tavern", 33, [("10", -70, -130, 6, "timber"), ("11", 105, -100, -12, "timber")], [("75", 10, -100, 0, 0), ("85", 50, -125, 0, 20), ("90", -105, -90, 0, 140)], craters=[(125, -145, 18, 5)], w=155),
    townhouse=lambda: home("townhouse", 35, [("08", -90, -115, 10, "canvas"), ("13", 95, -110, 20, "iron")], [("75", 20, -105, 0, 0), ("84", -20, -130, 0, 160), ("88", 60, -135, 0, 25)], craters=[(-110, -60, 16, 4)]),
    belltower=lambda: home("belltower", 37, [("35", -75, -125, 8, "iron"), ("08", 90, -120, -8, "canvas")], [("75", 0, -105, 0, 0), ("85", 40, -135, 0, 20), ("86", -30, -95, 0, 150)], craters=[(-110, -65, 18, 5)]),
    basilica=lambda: home("basilica", 39, [("08", -105, -150, 10, "canvas"), ("12", 115, -145, -12, "stone")], [("75", 0, -140, 0, 0), ("84", 40, -165, 0, 200), ("90", -45, -135, 0, 150)], turn=90, craters=[(120, -90, 18, 5)], w=160, d=(-205, 130)))


if __name__ == "__main__":
    for name in sys.argv[1:] or SCENES:
        for store in (_meshes, _looks, _placed):
            store.clear()
        bpy.ops.wm.read_factory_settings(use_empty=True)
        SCENES[name]()
        print("rendered", name, flush=True)
