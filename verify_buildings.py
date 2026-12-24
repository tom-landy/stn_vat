"""Check geometry and miniature clearances on thin-wall buildings, floor variants and rolling stock."""
from pathlib import Path

import manifold3d as md
import numpy as np

from audit_and_render import audit_stl
from blackbell import YARD
from blackbell_platform import PLATFORM, HALL
from cinderbrook import FARM
from last_vigil import ABBEY
from generate_trench_kit import OUT_DIR, box, union_all


def check_wall(solid, number, floorless):
    # Probe between the raised courses or planks. The tower has a solid
    # load-bearing vault instead, tested by its two traversable spans below.
    probes = {
        # X, Y, Z (before floor removal), axis normal to the wall, core width
        44: (63, 10.15, 22.11, 0, 4.8),
        45: (43, .15, 22.11, 0, 4.8),
        46: (13.25, 34, 9.23, 1, 4.8),
        47: (55, .21, 22.11, 0, 4.8),
        48: (56, 5.9, 13.09, 0, 3.6),
        49: (-14+83/14*6, 35, 26.48, 1, 3.6),
        69: (67, 10.2, 28.48, 0, 4.8),
        70: (56, -65+131/22*10, 15.67, 0, 3.6),
        73: (44, 72, 28.48, 1, 4.8),
    }
    if number not in probes:
        return
    x,y,z,axis,width = probes[number]
    center = np.array([x,y,z-(3.22 if floorless else 0)])
    offset = np.eye(3)[axis]*4
    hits = solid.ray_cast(center-offset,center+offset)
    assert len(hits) == 2, number
    measured = hits[1].position[axis] - hits[0].position[axis]
    assert abs(measured-width) < .01, (number,measured)


def verify(path, floorless):
    report = audit_stl(str(path))
    mesh = report["mesh"]
    assert report["components"] == 1 and mesh.is_volume
    assert abs(mesh.bounds[0,2]) < 1e-5
    above_bed = mesh.triangles[:,:,2].max(axis=1) > 1e-5
    angle = np.degrees(np.arcsin(-mesh.face_normals[above_bed,2].min()))
    assert angle < 30, (path,angle)
    solid = md.Manifold(md.Mesh(mesh.vertices.astype('float32'),mesh.faces.astype('uint32')))
    assert solid.status() == md.Error.NoError

    # Sweep the base and a 22 mm wide figure together down the central lane.
    number = int(path.name[:2])
    check_wall(solid,number,floorless)
    # Routes are (center X, start Y, end Y, base diameter), in mm.
    routes = {
        44: [(0,-72,72,40)],
        45: [(0,-20,100,32)],
        46: [(x,-80,-12,32) for x in (-46,0,46)],
        47: [(0,-81,81,32)],
        48: [(0,-98,9,40)],
        49: [(16,-81,1,32)],
        69: [(0,-90,90,32)],
        70: [(0,-90,51,40)],
        71: [(0,-90,90,32)],
        72: [],
        73: [(0,-105,105,40)],
        74: [],
    }
    z0 = .01 if floorless else 3.21
    for x,start,end,diameter in routes[number]:
        gauge = union_all([box(w,end-start,h,x-w/2,start,z0) for w,h in [(diameter,4),(22,40)]])
        assert (solid ^ gauge).is_empty(), path
    if number in (72,73,74):
        assert (mesh.extents <= [240.01,240.01,240.01]).all()
    if number == 72:
        assert (solid ^ md.Manifold.cylinder(40,20,20,64).translate([0,0,28.66])).is_empty()
    if number == 73:
        assert np.linalg.norm(mesh.extents[:2]) <= 304.8
        side = union_all([box(260,w,h,-130,-w/2,z0) for w,h in [(40,4),(22,40)]])
        assert (solid ^ side).is_empty(), path
        top = 82.01 - (3.22 if floorless else 0)
        assert (solid ^ md.Manifold.cylinder(40,20,20,64).translate([80,47,top])).is_empty()
    if number == 71:
        assert (solid ^ gauge.rotate([0,0,90])).is_empty(), path
        top = 109 - (3.22 if floorless else 0)
        assert solid.slice(top-.1).area() >= 64**2
        assert (solid ^ md.Manifold.cylinder(40,20,20,64).translate([0,0,top+.01])).is_empty()
    print(path.name, report["tris"], report["bed_area_cm2"], "cm²", round(angle,2), "degrees", flush=True)
    for height in (.2,.16):
        previous = solid.slice(height/2)
        for z in np.arange(1.5*height,mesh.bounds[1,2],height):
            layer = solid.slice(z)
            for island in layer.decompose():
                assert not (island ^ previous).is_empty(), (path,z,island.area())
            previous = layer
        print("Passed",height,"mm layers",flush=True)


def verify_platform():
    for name,_ in HALL:
        verify(Path(OUT_DIR)/"floorless"/name.replace(".stl","_floorless.stl"), True)
    for name,_ in PLATFORM:
        verify(Path(OUT_DIR)/name, False)


if __name__ == "__main__":
    verify_platform()
    for name,_ in YARD + ABBEY + FARM:
        verify(Path(OUT_DIR)/"floorless"/name.replace(".stl","_floorless.stl"), True)
        verify(Path(OUT_DIR)/name, False)
