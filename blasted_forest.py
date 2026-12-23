"""Bombed woodland for the 32 mm trench kit. All dimensions in millimetres."""
import manifold3d as md
import numpy as np

from generate_trench_kit import export_stl, union_all


def loft(rings):
    """Join matching CCW contours. Star-shaped end caps can be nonplanar."""
    n = len(rings[0])
    pts = np.vstack([*rings, rings[0].mean(axis=0), rings[-1].mean(axis=0)])
    faces = []
    for i in range(n):
        j = (i+1) % n
        faces.append([len(pts)-2, j, i])
        for k in range(len(rings)-1):
            a, b = k*n+i, k*n+j
            faces.extend([[a, b, b+n], [a, b+n, a+n]])
        faces.append([len(pts)-1, a+n, b+n])
    solid = md.Manifold(md.Mesh(pts.astype('float32'), np.array(faces, dtype='uint32')))
    if solid.status() != md.Error.NoError:
        raise ValueError(solid.status())
    return solid


def polar(theta, rx, ry, z):
    return np.column_stack([rx*np.cos(theta), ry*np.sin(theta), np.broadcast_to(z, theta.shape)])


def ground(rng, rx, ry, crater=False):
    """Unbroken flat sole, rolled mud rim, and optional shell impact with a 32 mm landing."""
    t = np.arange(96)*np.pi/48
    outline = 1 + 0.05*np.sin(3*t+1) + 0.036*np.cos(5*t) + 0.025*np.sin(9*t)
    rings = [polar(t, rx*outline, ry*outline, z) for z in (0, 1.15)]
    for scale in np.linspace(0.96, 0.06, 26):
        z = 2.95 + rng.uniform(-0.38, 0.38, len(t))
        if crater:
            ridge = np.exp(-((scale-0.65-0.035*np.cos(7*t))/0.135)**2)
            z += ridge*(8+2*np.sin(5*t)+rng.uniform(-1, 1, len(t)))
            if scale < 0.39:
                z = 2.2
        rings.append(polar(t, rx*outline*scale, ry*outline*scale, z))
    parts = [loft(rings)]
    for _ in range(62):
        a = rng.uniform(0, np.pi*2)
        scale = rng.uniform(0.70 if crater else 0.2, 0.82)
        r = rng.uniform(1.3, 4.8)
        rock = md.Manifold.cylinder(rng.uniform(2.2, 4.4), r, r*0.33, 7)
        parts.append(rock.scale([1, rng.uniform(.5, .86), 1]).rotate([0,0,np.degrees(a)])
                     .translate([scale*rx*np.cos(a), scale*ry*np.sin(a), 1]))
    return parts


def snag(rng, radius, height, lean=(0, 0), limb=False):
    """Fluted bark, buttress roots and a torn crown with a split heartwood core."""
    n = 18 if limb else 48
    t = np.arange(n)*2*np.pi/n
    bark = rng.uniform(-0.045, 0.07, n)
    bark[::3] -= 0.12
    roots = (0.5+0.5*np.sin(t*6+rng.random()*5))**4
    tear = min(height*0.34, radius*1.8)
    splinters = rng.uniform(0.15, 0.95, n//2).repeat(2)
    splinters *= 0.75 + 0.25*np.cos(t*3)
    ztop = height - tear*(1-splinters)
    neck = height - tear
    rings = []
    phase = rng.uniform(0, 2*np.pi)
    for z in np.linspace(0, neck, max(6, int(neck/2.5))):
        f = z / neck
        r = radius*(1 - 0.23*f + bark + 0.048*np.sin(5*t+f*6))
        if not limb:
            r += radius*(0.42+0.91*roots)*max(0, 1-z/17)**2
        # Winding bark furrows and small local scars vary along the grain.
        r += min(0.21, radius*0.035)*rng.uniform(-1,1,n)
        angle = t + 0.08*np.sin(z/10+phase)
        section = polar(angle, r, r, z)
        section[:, :2] += min(0.7, neck*0.018)*np.array([np.sin(f*7+phase), np.cos(f*6)])
        section[:, :2] += np.array(lean)*f
        rings.append(section)
    # Vertical split faces and an inward-sloping break avoid underside shelves.
    for scale, z in [(0.97, ztop), (0.66, ztop-0.6), (0.42, neck+0.6)]:
        ring = section.copy()
        centre = section[:,:2].mean(axis=0)
        ring[:,:2] = centre + (section[:,:2]-centre)*scale
        ring[:,2] = z
        rings.append(ring)
    return loft(rings)


def tree(rng, x, y, radius, height, lean, branches=()):
    parts = [snag(rng, radius, height, lean)]
    for z, angle, length in branches:
        direction = np.array([np.cos(angle), np.sin(angle)])
        start = np.array(lean)*z/(height-radius*1.8) + direction*radius*0.10
        limb = snag(rng, radius*0.45, length, direction*length*0.285, limb=True)
        parts.append(limb.translate([*start, z]))
    return union_all(parts).translate([x,y,1])


def build_41_shattered_copse():
    rng = np.random.default_rng(410)
    parts = ground(rng, 59, 35)
    parts.extend([
        tree(rng, -34, 3, 8, 72, (-5, 2), [(24, 3.6, 32), (41, 0.2, 26)]),
        tree(rng, 1, 12, 9, 94, (5, -4), [(30, 0, 37), (50, 3.7, 35), (64, 1.8, 25)]),
        tree(rng, 34, -4, 7, 54, (4, 3), [(18, 2.8, 29)]),
        tree(rng, -9, -16, 6.5, 24, (-1, 1)),
    ])
    return union_all(parts)


def build_42_shell_torn_clearing():
    rng = np.random.default_rng(420)
    parts = ground(rng, 60, 52, crater=True)
    for x, y, r, h in [(-34, -5, 7, 33), (-17, 30, 6, 23), (21, 25, 8, 49),
                       (38, -7, 6, 20), (7, -33, 5, 17)]:
        parts.append(tree(rng, x, y, r, h, (x*0.045, y*0.045)))
    return union_all(parts)


def fallen_log(rng, length, radius):
    """Half-buried bole with irregular fractured ends and long bark furrows."""
    # A height field keeps even the deepest bark channels supported. The
    # two end contours follow individual splits down to the ground.
    x, y = np.meshgrid(np.linspace(-1,1,33), np.linspace(-1,1,39))
    cuts = rng.uniform(1, 7, (len(x),2))
    X = x*length/2 + np.where(x < 0, -x*cuts[:,0:1], -x*cuts[:,1:2])
    Y = radius*(y*(0.91-0.08*x) + 0.025*np.sin(5*x+2*y))
    bark = rng.uniform(-0.6,0.6,(len(x),1)) + rng.uniform(-0.3,0.3,x.shape)
    bark[1::3] -= 1.5 + np.sin(6*x[1::3])
    Z = 1.7 + radius*(1-0.09*x)*np.sqrt(1-0.93*y*y) + bark
    Z = np.maximum(Z, 2.2)
    top = np.column_stack([v.ravel() for v in (X,Y,Z)])
    grid = np.arange(len(top)).reshape(X.shape)
    rim = np.r_[grid[0,:-1], grid[:-1,-1], grid[-1,:0:-1], grid[:0:-1,0]]
    base = top.copy()
    base[:,2] = 1
    faces = []
    for row in grid[:-1,:-1]:
        for i in row:
            j = i+grid.shape[1]
            faces.extend([[i,i+1,j+1], [i,j+1,j]])
    faces.extend((np.array(faces)[:, ::-1]+len(top)).tolist())
    for k, i in enumerate(rim):
        j = rim[k-1]
        a, b = len(top)+i, len(top)+j
        faces.extend([[b,a,i],[b,i,j]])
    pts = np.vstack([top,base])
    return md.Manifold(md.Mesh(pts.astype('float32'), np.array(faces,dtype='uint32')))


def build_43_deadfall_barricade():
    rng = np.random.default_rng(430)
    parts = ground(rng, 66, 33)
    parts.extend([tree(rng,-40,7,8,43,(-3,0),[(14,3.6,24)]),
                  tree(rng,29,10,7,59,(4,-2),[(23,2.6,30)]),
                  tree(rng,42,-6,5,25,(1,0)),
                  fallen_log(rng, 85, 15).rotate([0,0,-5]).translate([-4,-6,0]),
                  fallen_log(rng, 56, 9).rotate([0,0,11]).translate([-3,12,0])])
    return union_all(parts)


FOREST = [
    ("41_forest_shattered_copse.stl", build_41_shattered_copse),
    ("42_forest_shell_torn_clearing.stl", build_42_shell_torn_clearing),
    ("43_forest_deadfall_barricade.stl", build_43_deadfall_barricade),
]

if __name__ == "__main__":
    for filename, build in FOREST:
        print(export_stl(build(), filename))
