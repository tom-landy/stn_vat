"""Blackbell Junction, platform expansion. 32 mm scale, all measurements in mm."""
import math

import manifold3d as md

from blackbell import boss, crate, girder, ring, stroke, winged_wheel
from generate_trench_kit import box, export_stl, extrude_x, extrude_y, union_all
from last_vigil import facade, floor, lancet, relief, stone


def wheel(x, radius):
    """Cast flanges, spokes, crank pin and hub on the recessed chassis."""
    z = radius + .6
    parts = [ring(x,-23,z,radius,5.2,1), boss(x,-23,z,6.5,2.35,24)]
    for angle in range(0,360,30):
        parts.append(stroke(x,-23,z,angle,1,radius-2,1.6,.78))
    return union_all(parts)


def chassis(length, height, axles):
    # The keel provides continuous bed contact. Both running boards flare
    # from the chassis at 1:2, avoiding an unsupported lip under the body.
    half = length/2
    parts = [box(length,46,height,0,0,0,center_xy=True)]
    side = [relief(0,length,-23,height-16,16,6),relief(0,length,-23,.5,4,1.3)]
    for x,r in axles:
        side.append(wheel(x,r))
    for x in range(-int(half)+6,int(half),12):
        side.append(boss(x,-29,height-1.7,1.35,.42))
    if length == 216:
        # Leaf spring packs, struts and paired battery boxes between bogies.
        for sign in [-1,1]:
            x = 77.5*sign
            for i in range(3):
                side.append(relief(x,24-i*4,-23,6+i*3,3.5,1.3))
            side.append(stone(25*sign,-23,0,30,4,18))
            for dx in [-10,10]:
                side.append(stone(25*sign+dx,-25,0,2.5,2.5,18))
            for dx in [-45,45]:
                side.append(stone(x+dx*.45,-23,0,3,3.6,22))
    frame = union_all(side)
    parts.extend([frame,frame.mirror([0,1,0])])
    # End beam, coupling block and buffer heads. Their undersides sweep
    # back into the beam, so there are no bridge spans below the buffers.
    buffers = [relief(0,12,0,2,height-4,7)]
    for x in [-17,17]:
        buffers.extend([relief(x,9,0,height-22,21,5),
                        boss(x,-5,height-6,5,1.25,24)])
    head = union_all(buffers)
    for sign in [-1,1]:
        parts.append(head.rotate([0,0,90*sign]).translate([sign*half,0,0]))
    return union_all(parts)


def shell_holes(sites):
    cuts = []
    for x,z,r in sites:
        profile = [(x-r,z),(x-.6*r,z-r),(x+.45*r,z-1.4*r),
                   (x+r,z+.12*r),(x+.1*r,z+2.25*r)]
        cuts.append(extrude_y(profile,16,-8))
    return union_all(cuts)


def coach_side(rear):
    # Two different fracture lines expose the blasted central compartment.
    edge = [(-108,74),(-72,74),(-69,70),(-65,73),(-58,72),(-53,66),
            (-51,69),(-46,52),(-42,54),(-40,39),(-35,43),(-32,33),
            (-28,35),(-26,29),(-20,30),(-16,27),(17,27),(21,30),
            (26,29),(29,36),(33,33),(38,45),(40,41),(43,64),(47,52),
            (56,52),(58,65),(60,73),(66,69),(72,74),(108,74)]
    if rear:
        edge = [(-108,74),(-54,74),(-51,71),(-48,72),(-42,49),(-38,56),
                (-33,47),(-28,52),(-26,40),(-20,44),(-16,36),(-11,38),
                (-7,30),(3,31),(8,37),(11,35),(18,42),(22,40),(27,55),
                (30,52),(35,72),(41,68),(47,74),(108,74)]
    # Paired sash frames and a panelled lower skirt.
    parts = [box(216,3.6,50,-108,-1.8,26)]
    cuts = []
    for x in range(-90,91,20):
        parts.append(stone(x,0,26,17,5.3,15,.4))
        parts.append(stone(x,0,26,16,5.1,43,.5))
        parts.append(stone(x,0,26,13.8,6.4,12,.45))
        cuts.append(lancet(x,12,54,43,-8,8))
    for x in range(-100,101,20):
        parts.append(stone(x,0,26,3.5,6.6,49,.35))
        for z in (32,40,65):
            parts.append(boss(x,-3.3,z))
    for z,h in [(28,5),(38,5),(65,5),(70,5)]:
        parts.append(relief(0,216,-1.8,z,h,1.9))
    clip = extrude_y([(-108,26),(108,26),*reversed(edge)],16,-8)
    holes = [(-81,58,1.4),(-61,44,1.3),(-54,34,2.6),(61,49,1.3),
             (71,35,1.7),(82,60,1.3),(62,57,1.8),(88,32,1.4)]
    return ((union_all(parts) ^ clip)-union_all(cuts))-shell_holes(holes)


def carriage():
    parts = [chassis(216,28,[(-92,12),(-63,12),(63,12),(92,12)])]
    for side in [-1,1]:
        wall = coach_side(side>0)
        if side>0:
            wall = wall.mirror([0,1,0])
        parts.append(wall.translate([0,25*side,0]))
        # Arched vestibule ends, with torn-off roof and surviving jambs.
        end = extrude_y([(-27,26),(27,26),(27,74),(18,79),(8,81),
                         (-8,81),(-18,79),(-27,74)],3.6,-1.8)
        for x in [-23,-10,10,23]:
            end += stone(x,0,26,3,5.8,48)
        for x in [-16.5,16.5]:
            end -= lancet(x,8,55,43,-6,6)
        end -= lancet(0,16,50,27,-6,6)
        parts.append(end.rotate([0,0,side*90]).translate([side*105,0,0]))
        for x in (52,74,94):
            # The surviving seats flank a free 48 mm central patch of deck.
            for y in [-16,16]:
                parts.extend([stone(side*x,y,27,12,17,9),
                              stone(side*(x+3.7),y,35,3.1,17,12)])
    for x in range(-100,101,8):
        parts.append(stone(x,0,27,7.45,48,1.65,.23))
    return union_all(parts)


def boiler():
    # Round boiler with its lower quadrant buried in a tapered firebox.
    parts = [extrude_x([(-16.5,34),(16.5,34),(21.4,55),(21.4,60),
                        (-21.4,60),(-21.4,55)],102,-34)]
    def drum(x,length,r):
        return md.Manifold.cylinder(length,r,r,64).rotate([0,90,0]).translate([x,0,60])
    parts.append(drum(-34,102,21.4))
    for x in [-32,-12,12,34,54,64]:
        parts.append(drum(x,3.8,22.7))
    # Smokebox door, dog bolts and the central handwheel.
    door = [boss(0,0,60,20.6,1.4,64),ring(0,-1.4,60,17.3,6.6,1.0),
            ring(0,-1.4,60,10,4.5,.76),boss(0,-1.4,60,4.5,1.5,24)]
    for a in range(0,360,45):
        door.append(stroke(0,-1.4,60,a,0,9,1.6,.7))
        rad=math.radians(a)
        door.append(boss(14*math.sin(rad),-2.32,60+14*math.cos(rad),1.1,.43))
    parts.append(union_all(door).rotate([0,0,90]).translate([68,0,0]))
    # Banded flared stack, regulator dome and whistle.
    for x,y,z,h,r,t in [(46,0,74,10,10,8),(46,0,83,21,6.6,7.4),
                         (46,0,103,7,7.3,10.6),(46,0,110,2,10.6,10.6),
                         (0,0,75,12,10,10),(0,0,86,7,10,4),
                         (0,0,92,3,4,4),(-21,0,77,17,3,3),(-21,0,93,4,3,4)]:
        parts.append(md.Manifold.cylinder(h,r,t,32).translate([x,y,z]))
    return union_all(parts)-md.Manifold.cylinder(10,5,5,32).translate([46,0,105])


def shunter():
    parts = [chassis(152,36,[(-56,16),(-19,16),(18,16),(56,12)]),boiler()]
    for side in (-1,1):
        # Open cab with a sheared roof and firebox access.
        outline = [(-76,96),(-69,100),(-63,96),(-58,99),(-55,92),(-50,95),
                   (-46,101),(-34,101)]
        cab = extrude_y([(-76,34),(-34,34),*reversed(outline)],3.6,-1.8)
        for x in [-73,-55,-37]:
            cab += stone(x,0,34,3.6,6,59)
        for x in [-64,-46]:
            cab += stone(x,0,34,14,5,30)
            cab -= lancet(x,12,77,64,-6,6)
        cab -= shell_holes([(-60,58,1.7),(-72,84,1.4),(-42,57,1.4)])
        wall = extrude_y([(-26,34),(26,34),(26,94),(14,101),(-14,101),(-26,94)],4,-2)
        for x in [-15,15]:
            wall -= lancet(x,11,79,66,-6,6)
        if side==-1:
            wall -= lancet(0,15,63,35,-6,6)
        parts.append(wall.rotate([0,0,90]).translate([-55+19*side,0,0]))
        # Water tanks, valances and drive rods are bonded to the body.
        tank = [stone(-1,-20,34,66,12,29,1), stone(3,-20,62,55,10,3),
                relief(-1,66,-26,56,6,1.5), relief(-1,66,-26,35,7,2),
                winged_wheel(-26,49)]
        for x in [-31,29]:
            tank.append(stone(x,-26,35,3,3,27,.4))
            for z in [43,49,54]:
                tank.append(boss(x,-27.5,z))
        tank.append(stone(51,-21,33,22,12,13))
        tank.append(relief(-19,80,-23,6,15,3.1))
        for x in [-56,-19,18]:
            tank.append(boss(x,-26.1,17,4.5,1.55,20))
        body = union_all(tank+[cab.translate([0,-25,0])])
        parts.append(body if side==-1 else body.mirror([0,1,0]))
    return union_all(parts)


TRAINS = [('72_rail_bombed_carriage.stl', carriage), ('74_rail_steam_shunter.stl', shunter)]


def fanlight():
    """A cast sunburst over the central arch with the railway badge at its hub."""
    center = 132
    parts = [ring(0,-4,center,20,6,1.1), boss(0,-4,center,6,1.8,32)]
    for a in range(0,360,30):
        parts.append(stroke(0,-4,center,a,2,17,2,1))
    for sign in [-1,1]:
        for j in range(3):
            parts.append(relief(sign*(28-j),17-2*j,-4,132-j*5,4.5,1.5))
    return union_all(parts)


def concourse(*, floorless=False):
    """Grand departures hall. Cross axes stay clear even below the signal gallery."""
    parts = [] if floorless else floor(240,180)
    # Deep central portal, two banks of ticket windows and shattered clerestory.
    skyline = [(-110,86),(-104,88),(-99,79),(-90,98),(-84,91),(-78,96),
               (-75,87),(-68,90),(-64,104),(-56,109),(-49,104),(-42,124),
               (-35,124),(-32,136),(-25,142),(-22,152),(-14,152),(-7,164),
               (7,164),(15,155),(23,154),(29,146),(36,139),(39,126),(46,128),
               (53,112),(59,115),(63,96),(67,99),(72,76),(77,84),(84,66),
               (88,71),(95,55),(99,59),(105,48),(110,51)]
    lights = [(x,15,55,24) for x in [-94,-72,-50,50,72,94]]
    front = facade(730,skyline,[(0,56,43,0),*lights])
    panel = stone(0,-2.5,2,76,3,153) - lancet(0,56,43,0,-8,0)
    panel ^= extrude_y([(-110,2),(110,2),*reversed(skyline)],9,-7)
    front += panel + fanlight()
    for x,h in [(-106,87),(-83,93),(-61,99),(-36,133),(36,141),(61,105),(83,70),(106,55)]:
        front += girder(x,0,h)
    for sign in [-1,1]:
        front += relief(sign*73,68,-2.4,7,9,3)
    parts.append(front.translate([0,-70,0]))
    # Each return has its own platform exit. Front is -Y in the wall's local frame.
    for side in [-1,1]:
        edge = [(-72,81),(-59,86),(-52,76),(-44,81),(-39,72),(-30,90),
                (-26,89),(-17,101),(1,110),(15,100),(22,93),(28,96),
                (36,72),(40,77),(48,57),(53,60),(56,34),(61,44),(68,42),(74,50)]
        if side<0:
            edge = [(-u,h) for u,h in reversed(edge)]
        end = facade(735+side,edge,[(0,46,39,0),(-48*side,15,44,19)])
        for u,h in [(-64,79),(-30,91),(30,88),(69,46)]:
            end += girder(side*u,0,h)
        parts.append(end.rotate([0,0,90*side]).translate([side*106,0,0]))
        # Front ticket counters run up to the wall, leaving a broad central lane.
        parts.extend([stone(side*74,-61,2,60,19,17),
                      stone(side*74,-61,18,59,18,3)])
        for x in (49,72,95):
            parts.append(stone(side*x,-61,20,3,15,7))
        for x in (61,83):
            parts.append(stone(side*x,-58,20,12,7,3))
        # Heavy iron braces with one sloped edge under each surviving truss.
        for y in [-30,30]:
            brace = extrude_y([(0,2),(6,2),(6,30),(24,69),(24,76),
                               (19,76),(9,65),(0,65)],5,-2.5)
            if side>0:
                brace = brace.mirror([1,0,0])
            parts.append(brace.translate([side*105,y,0]))
    # Back wall broken into two wings with a wide opening to the platforms.
    parts.append(facade(731,[(-109,54),(-96,58),(-89,42),(-82,46),(-74,31),
                             (-68,37),(-59,20),(-49,23),(-42,16)]).translate([0,72,0]))
    parts.append(facade(732,[(35,49),(44,54),(51,46),(62,69),(71,73),
                             (78,85),(90,94),(101,85),(109,88)]).translate([0,72,0]))
    parts += [crate(-87,56,2,31),crate(-60,60,2,24),crate(-89,58,32,20)]
    # The projecting platform is supported by a 1:2 corbel. The two rails
    # stay outside the 40 mm stand area. Access ladder faces the rear.
    parts += [extrude_x([(73,2),(61,2),(23,78),(23,82),(73,82)],50,56),
              stone(80,24.5,81,48,3,7),stone(57.5,47.5,81,3,48,7),
              stone(79,76,2,18,5,80)]
    for x in (72,86):
        parts.append(stone(x,79,2,3,5,83))
    for z in range(6,79,7):
        parts.append(relief(0,15,0,z,5.5,2.3).rotate([0,0,180]).translate([79,78.5,0]))
    return union_all(parts)


HALL = [('73_rail_grand_concourse.stl', concourse)]
PLATFORM = [TRAINS[0], *HALL, TRAINS[1]]


if __name__ == "__main__":
    for filename, build in PLATFORM:
        print(export_stl(build(), filename), flush=True)
