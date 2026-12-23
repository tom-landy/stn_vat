"""The Last Choir, a freestanding 32 mm scale battlefield organ. Dimensions in mm."""
import manifold3d as m3d

from generate_trench_kit import box, chamfered_box, extrude_x, extrude_y, union_all

FILENAME = "40_objective_war_organ.stl"


def block(x, y, z, w, d, h, bevel=0.5):
    return chamfered_box(w, d, h, bevel).translate([x, y, z])


def pipe(radius, top):
    """Closed foot, pointed voicing slit and shallow open bore with a stout rim."""
    def round_section(z, h, r, end):
        return m3d.Manifold.cylinder(h, r, end, 48).translate([0, 0, z])

    r = radius
    parts = [round_section(33, top - 33, r, r)]
    for z, lip in [(35, 0.6), (top - 5.8, 0.58), (top - 2.6, 0.68)]:
        parts.extend([
            round_section(z, 1.5, r, r + lip),
            round_section(z + 1.5, 1.1, r + lip, r + lip),
        ])
    w = r * 0.56
    z = top - 15 - w
    slit = extrude_y([(-w, z), (w, z), (w, z + 2.5),
                      (0, z + 2.5 + 2*w), (-w, z + 2.5)], r, -r - 1)
    bore = round_section(top - 5, 6, r - 1.35, r - 1.35)
    return union_all(parts) - slit - bore


def lancet(x, y, bottom, width, shoulder, peak, depth):
    half = width / 2
    return extrude_y([(x-half, bottom), (x+half, bottom), (x+half, shoulder),
                      (x, peak), (x-half, shoulder)], depth, y)


def stud(x, y, z):
    # Faceted bolt with a sloping lower face embedded in the casing.
    return m3d.Manifold.hull_points([
        [x + dx, y + dy, z + dz]
        for dy, w, h in [(0.25, 1.25, 2.4), (-0.65, 0.68, 0.65)]
        for dx, dz in [(-w, -h), (w, -h), (w, 0.65), (-w, 0.65)]
    ])


def shrine():
    # Three offset gables form a raised moulding around the central icon.
    parts = [lancet(0, -12, 32, 24, 51, 68, 11),
             lancet(0, -13, 32, 21, 50, 65, 2),
             lancet(0, -14, 32, 18, 49, 62, 2)]
    parts.append(extrude_x([(-13, 27), (-15.7, 33), (-15.7, 35),
                            (-13, 35)], 25, -12.5))
    parts.append(lancet(0, -15.4, 33, 3, 55, 57, 2))
    for w, z in [(13, 43), (8, 50)]:
        # Corbel each arm back to the panel, leaving no horizontal underside.
        parts.append(extrude_x([(-13.5, z-4), (-15.4, z), (-15.4, z+2.3),
                                (-13.5, z+2.3)], w, -w/2))
    for side in (-1, 1):
        parts.append(block(side*10.6, -13.2, 32, 2.6, 3.4, 19))
    return parts


def console():
    # Sloped console under the manual, with short raised accidentals.
    parts = [extrude_x([(-12, 4), (-15, 4), (-22, 18), (-22, 21),
                        (-12, 21)], 39, -19.5)]
    for i in range(21):
        x = (i-10) * 1.8
        parts.append(box(1.46, 8, 1.6, x, -17.5, 20.6, center_xy=True))
        if i % 7 in (0, 1, 3, 4, 5):
            parts.append(block(x+0.9, -15.8, 20.8, 0.96, 4.6, 2.6, 0.16))
    for i in range(-6, 7):
        parts.append(block(i*2.9, -21, 4.6, 2.1, 11, 1.6, 0.32))
    for side in (-1, 1):
        parts.append(block(side*21, -17.2, 4, 4, 11, 20, 0.8))
    return parts


def candle(x, y, height):
    """Votives with pooled wax and short, tapered flames."""
    def taper(z, h, start, end):
        return m3d.Manifold.cylinder(h, start, end, 20).translate([x, y, z])
    return [taper(5, 0.9, 2.45, 1.85), taper(5.4, height, 1.56, 1.48),
            taper(5+height, 2.8, 1.15, 0.55)]


def air_tank(x):
    """Armoured air reservoir with compression bands and hex fitting."""
    def ring(z, h, start, end, sides=32):
        return m3d.Manifold.cylinder(h, start, end, sides).translate([x, 21.5, z])

    parts = [ring(5, 28, 4.35, 4.35), ring(33, 2.4, 4.35, 2.5),
             ring(35, 3, 2.5, 2.5, 6), ring(37, 2.5, 1.5, 1.5)]
    for z in (10, 28):
        parts.extend([ring(z, 1.6, 4.35, 5), ring(z+1.6, 1.8, 5, 5)])
    return parts


def build_40_war_organ():
    parts = [
        block(0, 0, 0, 104, 60, 3, 1),
        block(0, 0, 2.5, 100, 56, 2.7, 0.8),
        block(0, 0, 5, 94, 38, 4, 1),
        block(0, 0, 8, 90, 28, 26, 0.8),
    ]
    parts.extend(console())
    parts.extend(shrine())

    # Seven bass pipes and two banks of smaller trebles.
    for i in range(-3, 4):
        parts.append(pipe(5.15, [108, 97, 86, 75][abs(i)]).translate([12*i, 6, 0]))
    for side in (-1, 1):
        for i in range(4):
            parts.append(pipe(2.65, 67 - 4*i).translate([side*(16 + 7*i), -4, 0]))

        for x, y, h in [(27, -22, 6), (32, -22, 9), (36, -24, 4), (37, -19.8, 7)]:
            parts.extend(candle(x*side, y, h))
        for x in (11, 29):
            parts.extend(air_tank(x*side))

        # Stepped buttresses with pointed caps and raised vertical ribs.
        for y, h in [(-12, 50), (12, 42)]:
            x = side*44
            parts.extend([block(x, y, 4, 10, 13, 12, 1),
                          block(x, y, 14, 8, 10, h-14, 0.7),
                          block(x, y, h-1, 7.6, 8, 3),
                          m3d.Manifold.cylinder(8, 3.6, 1.2, 8).translate([x, y, h+1])])
            parts.append(stud(x, y-6.5, 11.5))
            for dx in (-2, 2):
                parts.append(block(x+dx, y-5, 15, 1.5, 1.6, h-16, 0.3))
        for x in [25, 31, 37]:
            parts.append(lancet(side*x, -16.5, 8, 5, 25, 31, 4))
            parts.append(lancet(side*x, -17.5, 8, 2.4, 24, 27, 2))
        for y in [-5, 0, 5]:
            parts.append(lancet(y, -47, 8, 4, 24, 31, 3).rotate([0, 0, side*90]))

    # Pleated bellows, iron stays and riveted armour on the reverse.
    for z in range(9, 30, 4):
        parts.append(extrude_x([(13.5, z-1), (15.6, z+3), (13.5, z+3.9)], 80, -40))
    for x in [-37, -21, -5, 5, 21, 37]:
        parts.append(block(x, 15, 8, 4.5, 4.6, 26))
        for z in [12, 21, 30]:
            parts.append(stud(-x, -17.3, z).rotate([0, 0, 180]))
    for x in range(-18, 19, 6):
        parts.append(stud(x, -14, 29))
    return union_all(parts)


if __name__ == "__main__":
    from generate_trench_kit import export_stl
    print(export_stl(build_40_war_organ(), FILENAME))
