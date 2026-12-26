"""The Reliquary: the Humans' cathedral, and it keeps what the crown was made to guard. Pale stone and silver: two slender spires
either side of a deep pointed door, a rose window over it, a steep nave and transepts, flying buttresses, a pinnacle on
everything that can carry one; and over the crossing a steeple in the shape of a crown: eight ribs of silver curving up to
meet, with a star hung in the middle of them. Two
stone seraphs keep the steps. The light in it is the Argent Vigil's.

    python art/soft/buildings.py reliquary.py reliquary
door: 0 shut .. 1 open (life.py).
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import buildings as B  # noqa: E402

V = Vector
FRONT = -1.75                      # where the west front stands
CROSS = 1.0                        # and the crossing


class Mats(B.Mats):
    def __init__(self):
        super().__init__()
        self.wall = B.bricks("ashlar", (0.52, 0.55, 0.61), (0.42, 0.45, 0.51), (0.23, 0.25, 0.3), 0.36, 0.18, mortar_size=0.012, bump=0.3, weather=0.3)
        self.dressed = B.rough_surface("dressed", (0.52, 0.55, 0.61), (0.76, 0.79, 0.86), scale=5.0, bump=0.2)
        self.shade = B.rough_surface("shade_stone", (0.17, 0.18, 0.2), (0.28, 0.295, 0.32), scale=5.0, bump=0.3)
        self.paving = B.bricks("paving", (0.31, 0.32, 0.335), (0.235, 0.245, 0.26), (0.1, 0.11, 0.115), 0.5, 0.36, axes="x,y", mortar_size=0.022, bump=0.5, weather=0.35)
        self.silver = C.material("silver", (0.72, 0.77, 0.85), metal=0.75, rough=0.3)
        self.lead = B.rough_surface("lead", (0.36, 0.42, 0.55), (0.6, 0.68, 0.84), scale=6.0, bump=0.15, rough=0.35)
        self.slates = B.bricks("silver_slates", (0.46, 0.53, 0.67), (0.34, 0.4, 0.53), (0.12, 0.15, 0.22), 0.2, 0.1, axes="x,z", mortar_size=0.018, bump=0.6, rough=0.4, weather=0.15)
        self.glass = C.material("argent_glass", (0.26, 0.44, 1.0), emit=0.8)
        self.glass2 = C.material("argent_glass2", (0.62, 0.76, 1.0), emit=1.0)
        self.star = C.material("relic", (0.72, 0.84, 1.0), emit=1.5)
        self.dark = C.material("deep_shadow", (0.022, 0.026, 0.036), rough=1.0)
        self.oak = B.bricks("dark_oak", (0.1, 0.075, 0.06), (0.07, 0.053, 0.045), (0.02, 0.016, 0.014), 0.12, 2.0, mortar_size=0.012, bump=0.4)


def face(b, mat, pts, y):
    """A flat shape on the front of something."""
    B.mesh(b, mat, [(x, y, z) for x, z in pts], [list(range(len(pts)))[::-1]])


def ogive(x, z, w, h, n=8):
    """The outline of a pointed window: z its sill, h to its point."""
    spring, pts = h - 0.95 * w, [(x - w / 2, z)]
    for q in range(n + 1):
        f = q / n
        pts.append((x - w / 2 * (1 - f ** 1.7), z + spring + 0.95 * w * math.sin(f * math.pi / 2)))
    return pts + [(2 * x - px, pz) for px, pz in reversed(pts[:-1])]


def moulding(b, mat, pts, y, r):
    for p, q in zip(pts, pts[1:]):
        b.rod(mat, (p[0], y, p[1]), (q[0], y, q[1]), r, verts=8)


def lancet(b, m, x, y, z, w, h, glass=None, bars=True):
    """Tall and pointed, lit from inside, on a wall that faces us."""
    out = ogive(x, z, w, h)
    face(b, glass or m.glass, out, y - 0.015)
    moulding(b, m.dressed, out, y - 0.03, 0.035)
    b.box(m.dressed, (x, y - 0.05, z - 0.03), (w + 0.16, 0.13, 0.07), bevel=0.015)
    if bars:
        b.box(m.shade, (x, y - 0.03, z + h * 0.44), (0.028, 0.03, h * 0.86), bevel=0.0)
        for f in (0.3, 0.58):
            b.box(m.shade, (x, y - 0.03, z + h * f), (w, 0.03, 0.022), bevel=0.0)


def spirelet(b, mat, x, y, z, r, h, tip=None, n=8, ribs=None):
    """A pointed roof, n-sided, with a ball and a spike on it."""
    b.cone(mat, (x, y, z), (x, y, z + h), r, verts=n)
    if ribs is not None:
        for k in range(n):
            a = (k + 0.5) * math.tau / n
            b.cone(ribs, (x + r * math.sin(a), y + r * math.cos(a), z), (x, y, z + h), 0.03, verts=6, radius2=0.01)
    if tip is not None:
        b.blob(tip, (x, y, z + h - 0.02), (0.045, 0.045, 0.06))
        b.cone(tip, (x, y, z + h), (x, y, z + h + 0.22), 0.022, verts=6)


def pinnacle(b, m, x, y, z, w=0.2, h=0.8):
    b.box(m.dressed, (x, y, z + h * 0.2), (w, w, h * 0.4), bevel=0.015)
    b.box(m.dressed, (x, y, z + h * 0.4), (w * 1.3, w * 1.3, 0.05), bevel=0.01)
    b.cone(m.lead, (x, y, z + h * 0.42), (x, y, z + h), w * 0.66, verts=4)
    b.blob(m.silver, (x, y, z + h), (0.035, 0.035, 0.05))


def seraph(b, m, x, y, z, s, side):
    """In stone: standing with a sword point down in front, wings half open."""
    b.box(m.shade, (x, y, z + 0.13), (0.5, 0.5, 0.26), bevel=0.02)
    b.box(m.dressed, (x, y, z + 0.4), (0.38, 0.38, 0.3), bevel=0.02)
    z += 0.55
    b.cone(m.dressed, (x, y, z), (x, y, z + 0.62 * s), 0.17 * s, verts=16, radius2=0.09 * s, smooth=True)
    for k in range(8):
        a = k * math.tau / 8
        b.cone(m.dressed, (x + 0.15 * s * math.cos(a), y + 0.15 * s * math.sin(a), z), (x + 0.07 * s * math.cos(a), y + 0.07 * s * math.sin(a), z + 0.62 * s), 0.04 * s, verts=6, radius2=0.02 * s, smooth=True)
    b.cone(m.dressed, (x, y, z + 0.55 * s), (x, y, z + 0.86 * s), 0.09 * s, verts=14, radius2=0.12 * s, smooth=True)
    b.blob(m.dressed, (x, y - 0.03, z + 1.02 * s), (0.075 * s, 0.08 * s, 0.09 * s))
    for e in (-1, 1):
        b.cone(m.dressed, (x + 0.12 * e * s, y, z + 0.84 * s), (x + 0.03 * e * s, y - 0.17 * s, z + 0.62 * s), 0.045 * s, verts=8, radius2=0.032 * s, smooth=True)
        for row, (n, long, r) in enumerate(((9, 0.8, 0.075), (7, 0.52, 0.075), (5, 0.3, 0.06))):
            for k in range(n):
                a = 1.28 - 1.75 * k / (n - 1)
                root = V((x + 0.05 * e, y + 0.12 - 0.045 * row, z + 0.8 * s))
                b.cone(m.dressed, root, root + V((e * math.cos(a), 0.15, math.sin(a))) * long * s * (1 - 0.3 * k / n), r * s, verts=6, radius2=0.012, smooth=True)
    b.cone(m.silver, (x, y - 0.2 * s, z + 0.66 * s), (x, y - 0.2 * s, z + 0.02), 0.03 * s, verts=4, radius2=0.012)
    b.rod(m.silver, (x - 0.1 * s, y - 0.2 * s, z + 0.66 * s), (x + 0.1 * s, y - 0.2 * s, z + 0.66 * s), 0.02, verts=6)
    B.hoop(b, m.silver, (x, y + 0.02, z + 1.13 * s), 0.12 * s, 0.014, 1.1)


def candles(b, m, x, y, z, rng):
    b.rod(m.silver, (x, y, z), (x, y, z + 0.42), 0.02, verts=8)
    b.cone(m.silver, (x, y, z), (x, y, z + 0.06), 0.1, verts=12, radius2=0.03)
    b.rod(m.silver, (x - 0.16, y, z + 0.4), (x + 0.16, y, z + 0.4), 0.014, verts=6)
    for k in (-1, 0, 1):
        b.rod(m.linen, (x + 0.15 * k, y, z + 0.42), (x + 0.15 * k, y, z + (0.56 if k else 0.62)), 0.025, verts=8)
        b.cone(m.star, (x + 0.15 * k, y, z + (0.57 if k else 0.63)), (x + 0.15 * k, y, z + (0.7 if k else 0.78)), 0.028, verts=8)


def build_reliquary(b, g, m, door=0.0):
    W, D = B.footprint(3)
    rng = random.Random(5)
    g.box(m.turf, (0, 0, 0.0), (W - 0.1, D - 0.1, 0.05), bevel=0.02)
    g.box(m.paving, (0, FRONT - 0.95, 0.02), (4.7, 2.1, 0.08), bevel=0.02)
    g.box(m.paving, (0, 0.8, 0.02), (6.0, 5.2, 0.07), bevel=0.02)
    # --- the nave, its aisles and the transepts
    b.box(m.wall, (0, 0.95, 1.5), (1.9, 5.2, 3.0), bevel=0.02)
    B.courses(b, m.roof_y, (0, 1.25, 3.0), 4.6, 1.95, 1.35, axis="y", over=0.12, rows=8, gable=m.wall, ridge=m.silver)
    for e in (-1, 1):
        b.box(m.wall, (1.35 * e, 0.95, 0.85), (0.85, 4.9, 1.7), bevel=0.02)
        for q in range(5):                                                   # the aisles' roofs, leaning on it
            f = (q + 0.5) / 5
            b.box(m.lead, (e * (1.86 - 0.92 * f), 0.95, 1.74 + 0.5 * f), (0.27, 5.0, 0.05), bevel=0.01, rot=(0, e * 0.42, 0))
        b.box(m.wall, (2.05 * e, CROSS, 1.45), (1.5, 1.5, 2.9), bevel=0.02)          # a transept
        for q in (-1, 1):
            b.box(m.dressed, (2.8 * e, CROSS + 0.72 * q, 1.5), (0.22, 0.22, 3.0), bevel=0.02)
            pinnacle(b, m, 2.8 * e, CROSS + 0.72 * q, 3.0, 0.22, 0.95)
        for x in (1.98, 2.42):
            lancet(b, m, x * e, CROSS - 0.755, 0.95, 0.27, 1.6)
        b.box(m.dressed, (2.05 * e, CROSS - 0.78, 0.7), (1.5, 0.08, 0.07), bevel=0.015)
        b.box(m.dressed, (2.05 * e, CROSS - 0.79, 2.86), (1.55, 0.1, 0.1), bevel=0.015)
    B.courses(b, m.slates, (0, CROSS, 2.9), 5.35, 1.55, 1.2, axis="x", over=0.1, rows=7, gable=m.wall, ridge=m.silver, finial=m.silver)
    b.cone(m.wall, (0, 3.55, 0), (0, 3.55, 2.6), 0.95, verts=16, radius2=0.95)                   # the apse
    b.cone(m.lead, (0, 3.55, 2.6), (0, 3.45, 3.55), 1.03, verts=16)
    # --- flying buttresses
    for e in (-1, 1):
        for y in (-0.62, 0.0, 2.35, 3.0):
            x = 2.35 if y < CROSS else 2.2
            b.box(m.dressed, (x * e, y, 0.95), (0.34, 0.2, 1.9), bevel=0.02)
            b.box(m.shade, (x * e, y, 0.2), (0.44, 0.28, 0.4), bevel=0.02)
            pinnacle(b, m, x * e, y, 1.9, 0.2, 0.85)
            last = None
            for q in range(6):                                               # a quarter arch over the aisle
                a = q / 5 * math.pi / 2
                p = V((e * (0.95 + (x - 1.05) * math.cos(a)), y, 1.75 + 0.92 * math.sin(a)))
                if last is not None:
                    d = p - last
                    b.box(m.dressed, (p + last) / 2, (0.11, 0.13, d.length + 0.06), bevel=0.01, rot=(0, math.atan2(d.x, d.z), 0))
                last = p
    # --- the crossing: an open lantern with the star in it
    b.box(m.dressed, (0, CROSS, 3.95), (1.5, 1.5, 0.75), bevel=0.03)
    for e in (-1, 1):
        for q in (-1, 1):
            pinnacle(b, m, 0.68 * e, CROSS + 0.68 * q, 4.3, 0.22, 1.0)
    b.cone(m.dressed, (0, CROSS, 4.3), (0, CROSS, 4.55), 0.74, verts=8, radius2=0.7)
    b.rod(m.dark, (0, CROSS, 4.5), (0, CROSS, 4.56), 0.56, verts=8)
    B.hoop(b, m.silver, (0, CROSS, 4.6), 0.66, 0.05)
    for k in range(8):                                                       # the ribs, out and up and in again
        a = (k + 0.5) * math.tau / 8
        last = None
        for q in range(9):
            f = q / 8
            out = 0.66 + 0.16 * math.sin(f * math.pi * 0.8) - 0.74 * f ** 2.6
            p = V((out * math.sin(a), CROSS + out * math.cos(a), 4.6 + 1.7 * f ** 0.9))
            if last is not None:
                b.cone(m.silver, last, p, 0.062 - 0.02 * f, verts=8, radius2=0.06 - 0.02 * f)
                if q in (3, 5, 6):
                    way = V((math.sin(a), math.cos(a), 0.5))
                    b.cone(m.silver, p, p + way * 0.15, 0.04, verts=6)
            last = p
        b.cone(m.silver, (0.7 * math.sin(a), CROSS + 0.7 * math.cos(a), 4.55), (0.76 * math.sin(a), CROSS + 0.76 * math.cos(a), 5.05), 0.06, verts=4)
    spirelet(b, m.lead, 0, CROSS, 6.24, 0.17, 1.35, m.silver, 8)
    b.cone(m.silver, (0, CROSS, 6.2), (0, CROSS, 6.3), 0.2, verts=8, radius2=0.2)
    c = V((0, CROSS - 0.1, 4.98))
    b.blob(m.star, c, (0.17, 0.17, 0.17))
    for k in range(8):
        w = V((math.cos(k * math.tau / 8 + math.pi / 2), -0.57 * math.sin(k * math.tau / 8 + math.pi / 2), 0.82 * math.sin(k * math.tau / 8 + math.pi / 2)))
        b.cone(m.star, c, c + w * (0.62 if k % 4 == 0 else 0.46 if k % 2 == 0 else 0.26), 0.08, verts=6)
    # --- the west front
    y = FRONT
    b.box(m.wall, (0, y + 0.3, 1.65), (2.1, 0.6, 3.3), bevel=0.02)
    B.prism(b, m.wall, (0, y + 0.3, 3.3), 0.56, 2.1, 1.25, "y")
    for e in (-1, 1):                                                        # its gable's edge, crocketed
        b.rod(m.dressed, (1.1 * e, y + 0.02, 3.3), (0, y + 0.02, 4.62), 0.07, verts=8)
        for q in range(5):
            f = (q + 0.6) / 5
            p = V((1.1 * e * (1 - f), y + 0.02, 3.3 + 1.32 * f))
            b.cone(m.silver, p, p + V((0.08 * e, 0, 0.17)), 0.045, verts=6)
    b.blob(m.silver, (0, y, 4.72), (0.07, 0.07, 0.07))
    for k in range(4):                                                       # a silver star on the peak
        d = V((math.cos(k * math.pi / 2), 0, math.sin(k * math.pi / 2)))
        b.cone(m.silver, V((0, y, 4.95)), V((0, y, 4.95)) + d * (0.34 if k % 2 else 0.2), 0.06, verts=4)
    # the rose
    rz, r = 2.98, 0.56
    disc = [(r * math.cos(k * math.tau / 28), rz + r * math.sin(k * math.tau / 28)) for k in range(28)]
    face(b, m.glass, disc[::-1], y - 0.015)
    B.hoop(b, m.dressed, (0, y - 0.04, rz), r + 0.05, 0.065, math.pi / 2)
    B.hoop(b, m.silver, (0, y - 0.07, rz), r - 0.03, 0.022, math.pi / 2)
    B.hoop(b, m.silver, (0, y - 0.05, rz), 0.17, 0.022, math.pi / 2, n=14)
    b.rod(m.star, (0, y - 0.03, rz), (0, y - 0.05, rz), 0.14, verts=14)
    for k in range(12):
        a = k * math.tau / 12
        d = V((math.cos(a), 0, math.sin(a)))
        at = V((0, y - 0.045, rz))
        b.rod(m.silver, at + d * 0.17, at + d * (r - 0.05), 0.016, verts=6)
        a += math.tau / 24
        b.rod(m.glass2, V((0.4 * math.cos(a), y - 0.02, rz + 0.4 * math.sin(a))), V((0.4 * math.cos(a), y - 0.034, rz + 0.4 * math.sin(a))), 0.062, verts=10)
    # the door: four orders of arch, each inside the last
    for k in range(4):
        w, h, out = 1.42 - 0.2 * k, 2.12 - 0.17 * k, 0.24 - 0.09 * k
        pts = ogive(0, 0.3, w, h, 10)
        moulding(b, (m.dressed, m.silver, m.dressed, m.shade)[k], pts, y - out, 0.075 if k % 2 == 0 else 0.045)
    face(b, m.dark, ogive(0, 0.3, 0.9, 1.66), y - 0.02)
    if door > 0.0:
        face(b, m.star, ogive(0, 0.32, 0.8 * door + 0.02, 1.58), y - 0.03)
    for e in (-1, 1):
        leaf = [(px, pz) for px, pz in ogive(0, 0.32, 0.8, 1.58) if px * e >= -1e-6]
        turn = 1.25 * door
        c_, s_ = math.cos(turn), math.sin(turn)
        v = [(e * (0.4 - (0.4 - abs(px)) * c_), y - 0.04 - (0.4 - abs(px)) * s_, pz) for px, pz in leaf]
        B.mesh(b, m.oak, v, [list(range(len(v)))])
        for z in (0.55, 0.95, 1.3):                                          # strap hinges
            b.rod(m.silver, (e * 0.39, y - 0.05, z), (e * (0.4 - 0.3 * c_), y - 0.055 - 0.3 * s_, z), 0.018, verts=6)
        b.box(m.dressed, (0.98 * e, y - 0.1, 1.05), (0.2, 0.24, 2.1), bevel=0.02)
        pinnacle(b, m, 0.98 * e, y - 0.1, 2.1, 0.19, 0.85)
    # --- its towers
    for e in (-1, 1):
        x = 1.6 * e
        yy = y + 0.36
        b.box(m.shade, (x, yy, 0.22), (1.24, 1.24, 0.44), bevel=0.03)
        b.box(m.wall, (x, yy, 2.45), (1.02, 1.02, 4.7), bevel=0.02)
        for p in (-1, 1):
            for q in (-1, 1):
                b.box(m.dressed, (x + 0.5 * p, yy + 0.5 * q, 2.4), (0.2, 0.2, 4.8), bevel=0.02)
                pinnacle(b, m, x + 0.5 * p, yy + 0.5 * q, 4.8, 0.2, 0.95)
        for z in (1.75, 3.1, 4.78):
            b.box(m.dressed, (x, yy, z), (1.2, 1.2, 0.09), bevel=0.02)
        front = yy - 0.515
        for p in (-1, 1):
            lancet(b, m, x + 0.17 * p, front, 3.35, 0.22, 1.2, m.glass, False)          # the bells are behind these
        lancet(b, m, x, front, 0.62, 0.26, 0.95)
        b.cone(m.dressed, (x, yy, 4.8), (x, yy, 5.05), 0.52, verts=8, radius2=0.46)
        spirelet(b, m.lead, x, yy, 5.02, 0.5, 2.35, m.silver, 8, m.silver)
        for z, k in ((5.45, 0.42), (6.05, 0.29)):                            # bands of silver round it
            b.cone(m.silver, (x, yy, z), (x, yy, z + 0.06), k, verts=8, radius2=k - 0.013)
        for f in range(7):                                                   # the player's, from under the bells
            b.box(m.banner, (x, front - 0.05 - 0.012 * math.sin(f * 1.4), 2.98 - 0.18 * f), (0.5, 0.03, 0.2), bevel=0.005, rot=(0.08 * math.cos(f * 1.4), 0, 0))
        b.rod(m.silver, (x - 0.3, front - 0.06, 3.07), (x + 0.3, front - 0.06, 3.07), 0.028, verts=8)
        for p in (-1, 1):
            b.cone(m.banner, (x + 0.125 * p, front - 0.05, 1.82), (x + 0.125 * p, front - 0.05, 1.58), 0.13, verts=4)
        for k in range(4):                                                   # a star on it
            d = V((math.cos(k * math.pi / 2), 0, math.sin(k * math.pi / 2)))
            b.cone(m.silver, V((x, front - 0.09, 2.45)), V((x, front - 0.09, 2.45)) + d * (0.2 if k % 2 else 0.13), 0.035, verts=4)
    # --- the steps, and who's on them
    for k in range(4):
        b.box(m.dressed if k % 2 else m.shade, (0, y - 0.62 + 0.13 * k, 0.05 + 0.07 * k), (2.0 - 0.14 * k, 0.75, 0.09), bevel=0.012)
    for f in range(9):                                                       # a runner, down the middle of them
        z = 0.36 - 0.07 * max(f - 3, 0) if f < 8 else 0.09
        b.box(m.banner, (0, y - 0.3 - 0.15 * f, max(z, 0.085)), (0.46, 0.16, 0.02), bevel=0.003)
    for e in (-1, 1):
        seraph(b, m, 1.42 * e, y - 1.05, 0.05, 1.12, e)
        candles(b, m, 0.62 * e, y - 1.42, 0.06, rng)
        candles(b, m, 2.22 * e, y - 0.62, 0.06, rng)
        for k in range(5):                                                   # white roses along the wall
            q = V((e * (2.45 + 0.13 * k), 0.12 - 0.02 * k, 0.12))
            b.blob(m.leaves, q, (0.13, 0.11, 0.14))
            b.blob(m.white, q + V((0.03, -0.09, 0.08)), (0.045, 0.04, 0.045))
    B.yard(b, m, W, D, 9, lambda x_, y_: (abs(x_) < 2.4 and y_ < 0) or (abs(x_) < 3.0 and y_ > -0.9), tufts=22, stones=4)
    rects = [(0, 0.9, 2.0, 5.4), (0, CROSS, 5.7, 1.6), (0, FRONT + 0.3, 4.3, 1.1)]
    return rects, rects + [(0, FRONT - 0.7, 3.4, 1.4)]


if __name__ == "__main__":
    B.Mats = Mats
    B.BUILDINGS.clear()
    B.BUILDINGS["reliquary"] = build_reliquary
    B.SIZES["reliquary"], B.CELLS["reliquary"] = (16.5, 2.3), 3
    B.main()
