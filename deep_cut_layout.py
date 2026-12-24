#!/usr/bin/env python3
"""A worked board for the Deep Cut: 840 x 540 mm of foam with every piece in place.

Used by render_deep_cut.py for the pictures and here, run on its own, to prove that the
pieces neither clash with each other nor with the foam. All positions are 60 mm cells.
"""
import glob
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CELL, W, H = 60, 14, 9
BEND, SQUARE = [(0, 0), (1, 0), (1, 1)], [(0, 0), (1, 0), (0, 1), (1, 1)]
CELLS = {94: [(0, 0), (1, 0)], 97: [(0, 0)], 98: BEND, 99: BEND, 100: BEND, 102: SQUARE, 103: SQUARE, 105: SQUARE}
# piece, column and row of its lowest cells once turned, quarter turns anticlockwise
LANES = [(101, 0, 6, 2), (102, 2, 6, 0), (100, 4, 5, 2), (103, 6, 5, 2), (99, 8, 6, 0), (97, 10, 7, 0), (105, 11, 7, 0),
         (106, 4, 3, 1), (98, 4, 1, 3), (96, 6, 1, 0), (94, 8, 1, 0), (95, 10, 1, 0)]
ROOF = (104, 6, 5)              # over the dugout's room


def turned(cells, q):
    """Cells after q quarter turns, moved so the lowest corner is (0, 0)."""
    c = np.array(cells)
    for _ in range(q):
        c = np.column_stack([-c[:, 1]-1, c[:, 0]])
    return c-c.min(0)


def place(cells, col, row, q):
    """Matrix taking the piece's own frame to the board."""
    size = np.array(cells).max(0)+1
    t, shift = np.eye(4), {0: (0, 0), 1: (size[1], 0), 2: (size[0], size[1]), 3: (0, size[0])}[q]
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]
    t[:2, :2] = [[c, -s], [s, c]]
    t[:2, 3] = (np.array(shift)+[col, row])*CELL
    return t


def turn_at(x, y, q, z=50.0):
    t = np.eye(4)
    c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][q % 4]
    t[:2, :2] = [[c, -s], [s, c]]
    t[:3, 3] = (x, y, z)
    return t


def solve():
    """Returns lane pieces, parapets and foam cells: lists of (piece, matrix) and a set."""
    trench, out = {}, []
    for piece, col, row, q in LANES:
        cells = CELLS.get(piece, CELLS[94])
        for a, b in turned(cells, q):
            assert (col+a, row+b) not in trench, (piece, col+a, row+b)
            trench[(col+a, row+b)] = piece
        out.append((piece, place(cells, col, row, q)))
    foam = {(i, j) for i in range(W) for j in range(H)}-set(trench)
    x, y = ROOF[1]*CELL, ROOF[2]*CELL
    out.append((ROOF[0], turn_at(x+2*CELL, y+63, 2)))
    # Seams: unit edges with foam on the left hand when walking along +u of a parapet.
    dirs = [((1, 0), (0, 1)), ((0, 1), (-1, 0)), ((-1, 0), (0, -1)), ((0, -1), (1, 0))]
    corner, edges = {}, {}
    is_foam = lambda i, j: (i, j) in foam
    roofed = {(ROOF[1]+a, ROOF[2]) for a in (0, 1)}
    fire = {c for c, p in trench.items() if p == 102}
    for q, (u, v) in enumerate(dirs):
        for i in range(W+1):
            for j in range(H+1):
                # edge from vertex (i, j) along u, foam on side v
                f = (i+(u[0] < 0)*-1+(v[0] < 0)*-1, j+(u[1] < 0)*-1+(v[1] < 0)*-1)
                t = (f[0]-v[0], f[1]-v[1])
                if is_foam(*f) and t in trench and t not in roofed and not (t in fire and t[1] == 7):
                    edges[(i, j, q)] = t
    parapets = []
    used = {e: [0, 0] for e in edges}
    for (i, j, q) in list(edges):
        u, v = dirs[q]
        end = (i+u[0], j+u[1])
        # Outside corner of foam: the next edge turns left. Inside corner: it turns right.
        if (*end, (q+1) % 4) in edges:
            parapets.append((109, turn_at(end[0]*CELL, end[1]*CELL, q+1)))
            used[(i, j, q)][1] = used[(*end, (q+1) % 4)][0] = 30
        elif (*end, (q-1) % 4) in edges:
            parapets.append((110, turn_at(end[0]*CELL, end[1]*CELL, q)))
            used[(i, j, q)][1] = used[(*end, (q-1) % 4)][0] = 30
    seen, k = set(), 0
    for (i, j, q) in sorted(edges):
        u, _ = dirs[q]
        if (i, j, q) in seen or (i-u[0], j-u[1], q) in edges:
            continue
        run, a, b = [], i, j
        while (a, b, q) in edges:
            run.append((a, b, q))
            seen.add((a, b, q))
            a, b = a+u[0], b+u[1]
        lo, hi = used[run[0]][0], len(run)*CELL-used[run[-1]][1]
        while hi-lo >= 59:
            long = hi-lo >= 119
            piece = (107, 108)[k % 2] if long else 111
            k += long
            parapets.append((piece, turn_at(i*CELL+u[0]*lo, j*CELL+u[1]*lo, q)))
            lo += 120 if long else 60
    return out, parapets, foam


def stl(piece):
    return glob.glob(os.path.join(HERE, "stl", f"{piece}_*.stl"))[0]


def check():
    import manifold3d as md
    import trimesh
    lanes, parapets, foam = solve()
    solids = {}

    def load(p):
        if p not in solids:
            t = trimesh.load(stl(p))
            t.merge_vertices()
            # STL drops the piece onto z = 0 but leaves x and y alone.
            solids[p] = md.Manifold(md.Mesh(t.vertices.astype(np.float32), t.faces.astype(np.uint32)))
        return solids[p]
    put = [(p, load(p).transform(m[:3])) for p, m in lanes if p != 104]
    roof = [(p, load(p).transform(m[:3])) for p, m in lanes if p == 104]
    top = roof+[(p, load(p).transform(m[:3])) for p, m in parapets]
    blocks = md.Manifold.batch_boolean([md.Manifold.cube((CELL, CELL, 50)).translate((i*CELL, j*CELL, 0)) for i, j in foam], md.OpType.Add)
    worst = 0
    for group in (put, top):
        for n, (p, a) in enumerate(group):
            for q, b in group[n+1:]:
                v = (a ^ b).volume()
                if v > 1:
                    print(f"  {p} meets {q}: {v:.0f} mm3")
                worst = max(worst, v)
    for p, a in put+top:
        v = (a ^ blocks).volume()
        if v > 1:
            print(f"  {p} meets the foam: {v:.0f} mm3")
        worst = max(worst, v)
    for p, a in top:
        for q, b in put:
            v = (a ^ b).volume()
            if v > 1:
                print(f"  {p} on {q}: {v:.0f} mm3")
    count = {}
    for p, _ in lanes+parapets:
        count[p] = count.get(p, 0)+1
    print("pieces used", dict(sorted(count.items())), "| foam cells", len(foam), "| worst clash %.1f mm3" % worst)


if __name__ == "__main__":
    if "--plan" in sys.argv:
        lanes, parapets, foam = solve()
        for j in range(H-1, -1, -1):
            print(" ".join(" ##" if (i, j) in foam else " ." for i in range(W)))
        print(len(parapets), [p for p, _ in parapets])
    else:
        check()
