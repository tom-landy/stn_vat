"""Voxel clay: a small signed-distance sculpting kit for support-free prints.

Shapes are functions of (x, y, z) in millimetres, negative inside. Clay holds the
field on a regular grid, blends shapes into it and turns it into a clean solid.
"""
import numpy as np
import manifold3d as md
from numba import njit, prange
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage
from skimage import measure

F = np.float32
SERIF = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"


# --- fields ----------------------------------------------------------------

@njit(parallel=True, fastmath=True, cache=True)
def _sample2(img, u, v, out):
    nu, nv = img.shape
    for i in prange(len(out)):
        a = min(max(u[i], 0.0), nu-1.001)
        b = min(max(v[i], 0.0), nv-1.001)
        p, q = int(a), int(b)
        a -= p
        b -= q
        out[i] = ((img[p, q]*(1-a) + img[p+1, q]*a)*(1-b)
                  + (img[p, q+1]*(1-a) + img[p+1, q+1]*a)*b)


@njit(parallel=True, fastmath=True, cache=True)
def _sample3(img, x, y, z, out):
    n = img.shape[0]
    for i in prange(len(out)):
        a, b, c = np.floor(x[i]), np.floor(y[i]), np.floor(z[i])
        fx, fy, fz = x[i]-a, y[i]-b, z[i]-c
        fx, fy, fz = fx*fx*(3-2*fx), fy*fy*(3-2*fy), fz*fz*(3-2*fz)
        p, q, r = int(a) % n, int(b) % n, int(c) % n
        p1, q1, r1 = (p+1) % n, (q+1) % n, (r+1) % n
        lo = ((img[p, q, r]*(1-fx)+img[p1, q, r]*fx)*(1-fy) + (img[p, q1, r]*(1-fx)+img[p1, q1, r]*fx)*fy)
        hi = ((img[p, q, r1]*(1-fx)+img[p1, q, r1]*fx)*(1-fy) + (img[p, q1, r1]*(1-fx)+img[p1, q1, r1]*fx)*fy)
        out[i] = lo*(1-fz) + hi*fz


_NOISE = np.random.default_rng(75).uniform(-1, 1, (32, 32, 32)).astype(F)


def _flat(*arrays):
    arrays = np.broadcast_arrays(*arrays)
    return arrays[0].shape, [np.ascontiguousarray(a, dtype=F).ravel() for a in arrays]


def noise(x, y, z, scale=1.0, octaves=2, seed=0):
    """Smooth value noise in about -1..1. Scale is the size of a lump in mm."""
    shape, (x, y, z) = _flat(x, y, z)
    total, out = np.zeros(len(x), F), np.empty(len(x), F)
    amp, norm = 1.0, 0.0
    for o in range(octaves):
        k = 2.03**o/scale
        s = seed*7.31 + o*11.7
        _sample3(_NOISE, x*F(k)+F(s), y*F(k)+F(s*.61), z*F(k)+F(s*.37), out)
        total += amp*out
        norm += amp
        amp *= .5
    return (total/F(norm)).reshape(shape)


def V3(*v):
    return np.array(v, float)


def smoothstep(a, b, x):
    t = np.clip((x-a)/(b-a), 0, 1)
    return t*t*(3-2*t)


def smin(a, b, k):
    if k <= 0:
        return np.minimum(a, b)
    t = np.maximum(k-np.abs(a-b), 0)/k
    return np.minimum(a, b) - t*t*k*.25


# --- 2D outlines -----------------------------------------------------------

class Flat:
    """A 2D distance field, sampled from an outline, a drawing or lettering."""
    def __init__(self, img, lo, step):
        self.img, self.lo, self.step = np.ascontiguousarray(img, dtype=F), np.array(lo, float), step
        self.hi = self.lo + (np.array(img.shape)-1)*step

    def __call__(self, u, v):
        shape, (u, v) = _flat(u, v)
        out = np.empty(len(u), F)
        _sample2(self.img, (u-F(self.lo[0]))/F(self.step), (v-F(self.lo[1]))/F(self.step), out)
        return out.reshape(shape)


def outline(*loops, holes=(), step=None, pad=1.5):
    """Closed polygons. Overlapping loops merge, holes are removed."""
    pts = np.vstack([np.asarray(p, float) for p in loops])
    lo, hi = pts.min(0)-pad, pts.max(0)+pad
    step = step or max(.03, (hi-lo).max()/900)
    n = np.ceil((hi-lo)/step).astype(int)+1
    sup = 3
    pic = Image.new("L", (int(n[0]*sup), int(n[1]*sup)))
    pen = ImageDraw.Draw(pic)
    for group, ink in ((loops, 255), (holes, 0)):
        for loop in group:
            q = (np.asarray(loop, float)-lo)/step*sup + sup/2
            pen.polygon([tuple(p) for p in q], fill=ink)
    return _from_ink(np.asarray(pic).T > 127, lo, step, sup)


def _from_ink(ink, lo, step, sup):
    d = ndimage.distance_transform_edt(~ink) - ndimage.distance_transform_edt(ink)
    d = d[sup//2::sup, sup//2::sup]*(step/sup)
    return Flat(d, lo, step)


def lettering(text, height, font=SERIF, spacing=.12):
    """Text as an outline, centred on u, sitting on v = 0."""
    px = 90
    face = ImageFont.truetype(font, px)
    widths = [face.getlength(c)+px*spacing for c in text]
    pic = Image.new("L", (int(sum(widths))+60, px*2))
    pen, x = ImageDraw.Draw(pic), 30
    for c, w in zip(text, widths):
        pen.text((x, px*1.5), c, font=face, fill=255, anchor="ls")
        x += w
    ink = np.asarray(pic)[::-1].T > 127
    step = height/(px*.73)
    d = (ndimage.distance_transform_edt(~ink) - ndimage.distance_transform_edt(ink))*step
    return Flat(d, (-ink.shape[0]*step/2, -px*.5*step), step)


def lancet(width, spring, bottom=0.0, lean=42, bend=.55):
    """Pointed-arch outline whose head never leans past `lean` degrees from vertical."""
    half, a = width/2, np.radians(lean)
    r = half*bend/(1-np.cos(a))
    t = np.linspace(0, a, 16)
    side = np.column_stack([half-r*(1-np.cos(t)), spring+r*np.sin(t)])
    apex = side[-1, 1] + side[-1, 0]/np.tan(a)
    return np.vstack([[-half, bottom], [half, bottom], side, [0, apex], (side*[-1, 1])[::-1]])


# --- shapes ----------------------------------------------------------------

class Shape:
    def __init__(self, fn, lo, hi):
        self.fn, self.lo, self.hi = fn, np.array(lo, float), np.array(hi, float)

    def __call__(self, x, y, z):
        return self.fn(x, y, z)

    def at(self, x=0.0, y=0.0, z=0.0):
        t = np.array([x, y, z], float)
        f = self.fn
        return Shape(lambda a, b, c: f(a-F(x), b-F(y), c-F(z)), self.lo+t, self.hi+t)

    def rot(self, x=0.0, y=0.0, z=0.0):
        """Rotate about the origin, in degrees, x then y then z."""
        a, b, c = np.radians([x, y, z])
        X = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
        Y = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
        Z = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
        return self.turn(Z @ Y @ X)

    def turn(self, m):
        f, i = self.fn, m.T.astype(F)
        corners = np.array([[p, q, r] for p in (self.lo[0], self.hi[0]) for q in (self.lo[1], self.hi[1])
                            for r in (self.lo[2], self.hi[2])]) @ m.T
        return Shape(lambda x, y, z: f(i[0, 0]*x+i[0, 1]*y+i[0, 2]*z, i[1, 0]*x+i[1, 1]*y+i[1, 2]*z,
                                       i[2, 0]*x+i[2, 1]*y+i[2, 2]*z), corners.min(0), corners.max(0))

    def along(self, direction, up=(0, 0, 1)):
        """Point local +z along a direction, keeping local -y facing as near -y as it can."""
        w = np.array(direction, float)
        w /= np.linalg.norm(w)
        ref = np.array([1.0, 0, 0]) if abs(w[0]) < .9 else np.array([0, 1.0, 0])
        v = np.cross(w, ref)
        v /= np.linalg.norm(v)
        return self.turn(np.column_stack([np.cross(v, w), v, w]))

    def flip(self):
        f = self.fn
        return Shape(lambda x, y, z: f(-x, y, z), self.lo*[1, 1, 1]*[0, 1, 1]+[-self.hi[0], 0, 0],
                     self.hi*[0, 1, 1]+[-self.lo[0], 0, 0])

    def scale(self, s):
        f = self.fn
        return Shape(lambda x, y, z: f(x/F(s), y/F(s), z/F(s))*F(s), self.lo*s, self.hi*s)

    def grow(self, r):
        f = self.fn
        return Shape(lambda x, y, z: f(x, y, z)-F(r), self.lo-r, self.hi+r)

    def carve(self, fn, room=.6):
        """Displace the surface. Positive values of fn(x, y, z) add material."""
        f = self.fn
        return Shape(lambda x, y, z: f(x, y, z)-fn(x, y, z), self.lo-room, self.hi+room)

    def rough(self, amp=.12, scale=1.2, seed=0, octaves=2):
        return self.carve(lambda x, y, z: F(amp)*noise(x, y, z, scale, octaves, seed), amp)

    def __sub__(self, other):
        f, g = self.fn, other.fn
        return Shape(lambda x, y, z: np.maximum(f(x, y, z), -g(x, y, z)), self.lo, self.hi)

    def __and__(self, other):
        f, g = self.fn, other.fn
        return Shape(lambda x, y, z: np.maximum(f(x, y, z), g(x, y, z)),
                     np.maximum(self.lo, other.lo), np.minimum(self.hi, other.hi))

    def __or__(self, other):
        return blend(0, self, other)


def blend(k, *shapes):
    def fn(x, y, z):
        d = shapes[0](x, y, z)
        for s in shapes[1:]:
            d = smin(d, s(x, y, z), k)
        return d
    return Shape(fn, np.min([s.lo for s in shapes], 0)-k*.3, np.max([s.hi for s in shapes], 0)+k*.3)


def ball(rx, ry=None, rz=None):
    r = np.array([rx, ry or rx, rz or rx], F)
    if ry is None and rz is None:
        return Shape(lambda x, y, z: np.sqrt(x*x+y*y+z*z)-F(rx), -r, r)

    def fn(x, y, z):
        a, b, c = x/r[0], y/r[1], z/r[2]
        k = np.sqrt(a*a+b*b+c*c)
        g = np.sqrt((a/r[0])**2+(b/r[1])**2+(c/r[2])**2)
        return k*(k-1)/np.maximum(g, F(1e-4))
    return Shape(fn, -r, r)


def block(sx, sy, sz, r=.2):
    """Rounded box centred in x and y, standing on z = 0."""
    def fn(x, y, z):
        a, b, c = np.abs(x)-F(sx/2-r), np.abs(y)-F(sy/2-r), np.abs(z-F(sz/2))-F(sz/2-r)
        out = np.sqrt(np.maximum(a, 0)**2+np.maximum(b, 0)**2+np.maximum(c, 0)**2)
        return out + np.minimum(np.maximum(np.maximum(a, b), c), 0) - F(r)
    return Shape(fn, [-sx/2, -sy/2, 0], [sx/2, sy/2, sz])


def rod(a, b, ra, rb=None):
    """Tapered capsule between two points."""
    a, b = np.array(a, F), np.array(b, F)
    rb = ra if rb is None else rb
    ab = b-a
    n = F(ab @ ab)

    def fn(x, y, z):
        p, q, s = x-a[0], y-a[1], z-a[2]
        t = np.clip((p*ab[0]+q*ab[1]+s*ab[2])/n, 0, 1)
        return np.sqrt((p-t*ab[0])**2+(q-t*ab[1])**2+(s-t*ab[2])**2) - (F(ra)+t*F(rb-ra))
    r = max(ra, rb)
    return Shape(fn, np.minimum(a, b)-r, np.maximum(a, b)+r)


def wire(points, r, k=0.0):
    points = [np.array(p, float) for p in points]
    rs = r if np.ndim(r) else [r]*len(points)
    return blend(k, *[rod(points[i], points[i+1], rs[i], rs[i+1]) for i in range(len(points)-1)])


def curve(points, n=24):
    """Catmull-Rom path through the given points."""
    p = np.array(points, float)
    p = np.vstack([2*p[0]-p[1], p, 2*p[-1]-p[-2]])
    out = []
    for i in range(1, len(p)-2):
        for t in np.linspace(0, 1, max(2, n//(len(p)-3)), endpoint=False):
            out.append(.5*(2*p[i]+(p[i+1]-p[i-1])*t+(2*p[i-1]-5*p[i]+4*p[i+1]-p[i+2])*t*t
                           + (3*p[i]-p[i-1]-3*p[i+1]+p[i+2])*t**3))
    return np.array(out+[p[-2]])


def lathe(profile, squash=1.0, soft=0):
    """Spin (radius, z) points about z. Squash scales y, soft rounds the profile's corners."""
    p = np.array(profile, float)
    for _ in range(soft):
        a, b = p[:-1], p[1:]
        p = np.vstack([p[:1], np.stack([a*.75+b*.25, a*.25+b*.75], 1).reshape(-1, 2), p[-1:]])
    loop = np.vstack([p, [[-1, p[-1, 1]], [-1, p[0, 1]]]])
    flat = outline(loop)
    r = p[:, 0].max()

    def fn(x, y, z):
        return flat(np.sqrt(x*x+(y/F(squash))**2), z)*F(min(1, squash))
    return Shape(fn, [-r, -r*squash, p[:, 1].min()], [r, r*squash, p[:, 1].max()])


def ring(radius, r, flat=1.0):
    def fn(x, y, z):
        q = np.sqrt(x*x+y*y)-F(radius)
        return np.sqrt(q*q+(z/F(flat))**2)-F(r)
    return Shape(fn, [-radius-r, -radius-r, -r*flat], [radius+r, radius+r, r*flat])


def slab(flat, thick, soft=.12):
    """Stand a 2D outline up in x-z, centred on y = 0, with softened edges."""
    def fn(x, y, z):
        d, w = flat(x, z)+F(soft), np.abs(y)-F(thick/2-soft)
        return np.minimum(np.maximum(d, w), 0) + np.sqrt(np.maximum(d, 0)**2+np.maximum(w, 0)**2) - F(soft)
    return Shape(fn, [flat.lo[0], -thick/2, flat.lo[1]], [flat.hi[0], thick/2, flat.hi[1]])


def chain(points, link=1.0, wire_r=.28):
    """Interlocked links following a path."""
    p = np.array(points, float)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]
    pitch = link*1.05
    parts = []
    for i, t in enumerate(np.arange(pitch/2, s[-1], pitch)):
        c = np.array([np.interp(t, s, p[:, j]) for j in range(3)])
        d = np.array([np.interp(t+.1, s, p[:, j])-np.interp(t-.1, s, p[:, j]) for j in range(3)])
        w = link*.36

        def fn(x, y, z, w=w):
            q = np.sqrt(x*x+np.maximum(np.abs(z)-F(link*.3), 0)**2)-F(w)
            return np.sqrt(q*q+y*y)-F(wire_r)
        r = w+wire_r
        parts.append(Shape(fn, [-r, -wire_r, -link*.3-r], [r, wire_r, link*.3+r])
                     .rot(z=90*(i % 2)).along(d).at(*c))
    return parts


# --- clay ------------------------------------------------------------------

class Clay:
    def __init__(self, lo, hi, step):
        """The grid starts a little below lo so the floor can be trimmed flat."""
        self.lo, self.step = np.array(lo, float), float(step)
        self.lo[2] -= 4.5*step
        self.late = []
        self.prop_size, self.brisk = .5, False
        self.n = np.ceil((np.array(hi, float)-self.lo)/step).astype(int)+1
        self.f = np.full(self.n, 4, F)

    def _window(self, s, pad):
        a = np.clip(np.floor((s.lo-pad-self.lo)/self.step).astype(int), 0, self.n)
        b = np.clip(np.ceil((s.hi+pad-self.lo)/self.step).astype(int)+1, 0, self.n)
        if (b <= a).any():
            return None, None
        axes = [(self.lo[i]+np.arange(a[i], b[i])*self.step).astype(F) for i in range(3)]
        return tuple(slice(p, q) for p, q in zip(a, b)), np.meshgrid(*axes, indexing="ij", sparse=True)

    def add(self, *shapes, k=0.0):
        for s in _each(shapes):
            w, p = self._window(s, 3*self.step+k)
            if w:
                self.f[w] = smin(self.f[w], np.broadcast_to(s(*p), self.f[w].shape), k)
        return self

    def cut(self, *shapes, k=0.0):
        for s in _each(shapes):
            w, p = self._window(s, 3*self.step+k)
            if w:
                self.f[w] = -smin(-self.f[w], np.broadcast_to(s(*p), self.f[w].shape), k)
        return self

    def emboss(self, s, depth):
        """Raise (or sink, if negative) the existing surface wherever s covers it."""
        w, p = self._window(s, 3*self.step)
        if w:
            cover = np.clip(.5-s(*p)/F(2*self.step), 0, 1)
            self.f[w] = self.f[w] - F(depth)*cover
        return self

    def recess(self, *shapes):
        """Cuts made after corbelling. Keep their roofs short enough to bridge."""
        self.late += list(_each(shapes))
        return self

    def corbel(self):
        """Give every underside a 45-degree start so nothing needs supports.

        Working down from the top, any part of a layer that reaches more than one
        voxel past the layer below gets a bracket: the outline shrunk by one voxel.
        Arches and slopes that already carry themselves are left open.
        """
        f = self.f
        before = f.copy()
        plus = ndimage.generate_binary_structure(2, 1)
        square = np.ones((3, 3), bool)
        for k in range(f.shape[2]-1, 0, -1):
            loose = (f[:, :, k] < 0) & ~ndimage.binary_dilation(f[:, :, k-1] < 0, square if k % 2 else plus)
            if not loose.any():
                continue
            i, j = np.nonzero(loose)
            w = (slice(max(0, i.min()-4), i.max()+5), slice(max(0, j.min()-4), j.max()+5))
            shrunk = ndimage.maximum_filter(f[w[0], w[1], k], **(dict(footprint=plus) if k % 2 else dict(size=3)))
            near = ndimage.binary_dilation(loose[w], square, 2)
            np.minimum(f[w[0], w[1], k-1], shrunk, out=f[w[0], w[1], k-1], where=near)
        # Smooth the stair-steps out of the new material only.
        soft = ndimage.gaussian_filter(f, 1.1)
        grown = ndimage.maximum_filter((before-f > .02).astype(np.uint8), 3).astype(bool)
        np.copyto(f, np.minimum(before, soft), where=grown)
        return self

    def finish(self):
        """Corbel, prop anything that still starts in mid-air, then make the late cuts."""
        self.corbel()
        for _ in range(6):
            loose = self.islands()
            if not loose:
                break
            props = [p for p in map(self._prop, loose) if p]
            self.props = getattr(self, "props", 0)+len(props)
            self.add(props, k=.4)
            self.corbel()
        self.cut(self.late)
        return self

    def settle(self, triangles, rounds=9):
        """Solid with nothing left for a slicer to call floating. Checks the finished mesh, props
        whatever starts in mid-air or reaches too far, and goes round again."""
        from slicer_check import anywhere, profiles
        for turn in range(rounds):
            body = self.solid(triangles)
            body = body.translate((0, 0, -body.bounding_box()[2]))     # as it will be exported
            spots = anywhere(body, limit=4.5 if turn < 3 else 5.5)     # slicers complain at 6 mm
            spots = spots or profiles(body)
            if not spots:
                break
            props = [p for p in (self._prop(s, sure=.25+.05*turn) for s in spots) if p]
            self.props = getattr(self, "props", 0)+len(props)
            self.add(props, k=.3)
            self.corbel()
        self.unsettled = spots
        return body

    def _prop(self, spot, sure=.15):
        """Short web from a floating start down to the nearest material within 45 degrees."""
        x, y, z = spot[:3]
        reach = 14
        i, j, k = [int(round((v-o)/self.step)) for v, o in zip((x, y, z), self.lo)]
        r = int(reach/self.step)
        a, b, c = max(0, i-r), max(0, j-r), max(0, k-r)
        q = np.argwhere(self.f[a:i+r+1:2, b:j+r+1:2, c:k-1:2] < -sure)*2 + [a, b, c] - [i, j, k]
        side = np.hypot(q[:, 0], q[:, 1])
        q = q[side <= .9*-q[:, 2]]
        if not len(q):
            return None
        foot = V3(x, y, z) + q[np.argmin((q**2).sum(1))]*self.step
        r, head = self.prop_size, V3(x, y, z+.5)
        strut = rod(head, foot, r*1.1, r*1.4)
        if r < .8:
            return strut
        # On big models the web is dressed as a ram with two collars.
        return blend(.2, strut, *[ring(r*1.5, r*.4).along(head-foot).at(*(foot+(head-foot)*t)) for t in (.3, .5)])

    def islands(self, smallest=.02, bead=.25):
        """Layers that start in mid-air more than a bead from anything below: (x, y, z, mm2)."""
        solid = self.f < 0
        found = []
        r = max(1, int(round(bead/self.step)))
        g = np.hypot(*np.ogrid[-r:r+1, -r:r+1]) <= r
        first = int(np.argmax(solid.any((0, 1))))
        for k in range(first+1, solid.shape[2]):
            lab, n = ndimage.label(solid[:, :, k], np.ones((3, 3)))
            if not n:
                break
            ids, touch = np.unique(lab[solid[:, :, k-1]], return_counts=True)
            held = set(ids[touch*self.step**2 > .05].tolist())
            for i in set(range(1, n+1))-held:
                part = lab == i
                c = np.round(ndimage.center_of_mass(part)).astype(int)
                area = part.sum()*self.step**2
                if area <= smallest:
                    continue
                p, q = np.maximum(c-r-1, 0), c+r+2
                near = ndimage.binary_dilation(part[p[0]:q[0], p[1]:q[1]], g)
                if (near & solid[p[0]:q[0], p[1]:q[1], k-1]).any():
                    continue
                found.append((*(self.lo[:2]+c*self.step).round(2).tolist(), round(float(self.lo[2]+k*self.step), 2), round(float(area), 2)))
        return found

    def solid(self, triangles=180_000, floor=0.0):
        """Watertight solid, cut flat at the floor and thinned to a triangle budget."""
        f = np.pad(self.f, 1, constant_values=4)
        f[np.abs(f) < .01] = .01  # keeps vertices off the grid points, where they would coincide
        v, t, _, _ = measure.marching_cubes(f, 0.0, allow_degenerate=False)
        v = (v-1)*self.step + self.lo
        body = md.Manifold(md.Mesh(v.astype(F), t[:, ::-1].astype(np.uint32)))
        if body.status() != md.Error.NoError:
            raise ValueError(body.status())
        if body.volume() < 0:
            body = md.Manifold(md.Mesh(v.astype(F), t.astype(np.uint32)))
        body = body.trim_by_plane([0, 0, 1], floor)
        body = max(body.decompose(), key=lambda c: c.volume())
        tol = .008
        out = first = body.simplify(tol)
        while out.num_tri() > triangles:
            # Big pieces start from the first pass and take larger steps, which is far quicker.
            tol *= 1.15 if self.brisk else 1.12
            out = (first if self.brisk else body).simplify(tol)
        out = _separate(out)
        self.tolerance = tol
        return out


def _separate(body):
    """STL files store loose triangles, so shift apart any two vertices sharing a spot."""
    m = body.to_mesh()
    v = np.asarray(m.vert_properties)[:, :3].copy()
    rng = np.random.default_rng(1)
    for _ in range(8):
        _, first = np.unique(v, axis=0, return_index=True)
        twin = np.setdiff1d(np.arange(len(v)), first)
        if not len(twin):
            return md.Manifold(md.Mesh(v, np.asarray(m.tri_verts)))
        v[twin] += rng.uniform(-.004, .004, (len(twin), 3)).astype(F)*(v[twin, 2:] > .01)
    raise ValueError("coincident vertices survive")


def _each(shapes):
    for s in shapes:
        if isinstance(s, Shape):
            yield s
        else:
            yield from _each(s)
