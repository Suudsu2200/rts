"""The Argent Vigil, the Humans' last building: a hallowed courtyard. A cloister of pointed arches stands round the back
of it under the player's banners, with a low wall either side and nothing across the front, so a soldier can walk in.
The floor is pale flagstone laid in rings round a low dais, and round the ring stand eight braziers. They're cold: the
game lights them (vigil.gd, from the flame that art/soft/vigil.py makes), and floats the crown over the dais.

    python art/soft/buildings.py vigil.py vigil
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import buildings as B  # noqa: E402

RING = (2.3, 2.62, -0.45)       # the braziers' ring: how wide, how deep, how far forward (vigil.gd BRAZIERS has them in px)
BOWL = 1.12                     # and how high their bowls are


def braziers():
    """Where they stand, in the order they light: from the back round both sides to the front."""
    out = []
    for k in (1, 2, 0, 3, 7, 4, 6, 5):
        a = math.pi / 8 + k * math.pi / 4
        out.append((RING[0] * math.cos(a), RING[2] + RING[1] * math.sin(a)))
    return out


class Mats(B.Mats):
    def __init__(self):
        super().__init__()
        self.ashlar = B.bricks("ashlar", (0.3, 0.28, 0.25), (0.22, 0.205, 0.185), (0.1, 0.095, 0.085), 0.46, 0.23, mortar_size=0.012, bump=0.35, weather=0.35)
        self.flag = B.rough_surface("flagstone", (0.13, 0.125, 0.115), (0.25, 0.24, 0.22), scale=3.2, bump=0.35)
        self.flag2 = B.rough_surface("flagstone2", (0.1, 0.1, 0.095), (0.19, 0.185, 0.17), scale=3.2, bump=0.35)
        self.marble = B.rough_surface("marble", (0.27, 0.255, 0.225), (0.46, 0.44, 0.395), scale=2.6, bump=0.2)
        self.silver = C.material("silver", (0.78, 0.8, 0.85), metal=1.0, rough=0.3)
        self.ash = C.material("ash", (0.05, 0.046, 0.044), rough=1.0)
        self.recess = C.material("recess", (0.05, 0.05, 0.062), rough=1.0)


def ring_of_flags(b, m, c, r0, r1, n, z, turn=0.0, squash=1.14):
    """One course of the floor: wedges of stone, each a little off from the next."""
    for k in range(n):
        a0, a1 = (k + turn + 0.035) / n * math.tau, (k + 1 + turn - 0.035) / n * math.tau
        lift = 0.012 * ((k * 7 + n) % 5) / 4
        steps = 3
        verts, faces = [], []
        for h in (0.0, z + lift):
            for r in (r0 + 0.02, r1 - 0.02):
                for q in range(steps + 1):
                    a = a0 + (a1 - a0) * q / steps
                    verts.append((c[0] + r * math.cos(a), c[1] + r * math.sin(a) * squash, h))
        s = steps + 1
        for q in range(steps):
            faces += [[2 * s + q, 3 * s + q, 3 * s + q + 1, 2 * s + q + 1], [s + q, s + q + 1, 3 * s + q + 1, 3 * s + q], [q, 2 * s + q, 2 * s + q + 1, q + 1]]
        faces += [[0, s, 3 * s, 2 * s], [s - 1, 3 * s - 1, 4 * s - 1, 2 * s - 1]]
        B.mesh(b, m.flag if (k * 5 + n) % 3 else m.flag2, verts, faces)


def pointed(b, m, x, y, w, spring, rise, thick=0.17, deep=0.34, mat=None):
    """A pointed arch across x: two curves of stone meeting at the top."""
    mat = mat or m.marble
    for s in (-1, 1):
        pts = []
        for q in range(7):
            f = q / 6
            pts.append(Vector((x + s * w / 2 * (1 - f ** 1.75), y, spring + rise * math.sin(f * math.pi / 2) ** 0.92)))
        for u, v in zip(pts, pts[1:]):
            d = v - u
            b.box(mat, (u + v) / 2, (thick, deep, d.length + 0.07), bevel=0.02, rot=(0, math.atan2(d.x, d.z), 0))


def pillar(b, m, x, y, h, r=0.15):
    b.box(m.ashlar, (x, y, 0.16), (r * 3.0, r * 3.0, 0.32), bevel=0.03)
    b.rod(m.marble, (x, y, 0.3), (x, y, 0.4), r * 1.35, verts=20)
    for q in range(4):                                                       # four shafts in one
        a = math.pi / 4 + q * math.pi / 2
        b.rod(m.marble, (x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), 0.36), (x + r * 0.55 * math.cos(a), y + r * 0.55 * math.sin(a), h), r * 0.62, verts=12)
    b.cone(m.marble, (x, y, h - 0.02), (x, y, h + 0.16), r * 1.0, verts=16, radius2=r * 1.7)
    b.box(m.marble, (x, y, h + 0.2), (r * 3.3, r * 3.3, 0.1), bevel=0.02)


def pinnacle(b, m, x, y, z, s=1.0):
    b.box(m.marble, (x, y, z + 0.14 * s), (0.3 * s, 0.3 * s, 0.28 * s), bevel=0.02)
    b.cone(m.marble, (x, y, z + 0.26 * s), (x, y, z + 0.98 * s), 0.19 * s, verts=8)
    b.blob(m.silver, (x, y, z + 1.0 * s), (0.055 * s, 0.055 * s, 0.075 * s))


def brazier(b, m, x, y):
    """A shallow silver bowl on a stone column, with ash and cold logs in it."""
    b.rod(m.ashlar, (x, y, 0.0), (x, y, 0.13), 0.3, verts=20)
    b.rod(m.marble, (x, y, 0.1), (x, y, 0.22), 0.22, verts=20)
    b.cone(m.marble, (x, y, 0.2), (x, y, 0.82), 0.125, verts=16, radius2=0.095, smooth=True)
    b.rod(m.silver, (x, y, 0.5), (x, y, 0.56), 0.13, verts=16)
    b.cone(m.silver, (x, y, 0.8), (x, y, BOWL), 0.1, verts=24, radius2=0.33, smooth=True)
    B.hoop(b, m.silver, (x, y, BOWL), 0.33, 0.034)
    b.rod(m.ash, (x, y, BOWL - 0.05), (x, y, BOWL - 0.01), 0.3, verts=20)
    for k in range(4):
        a = 0.35 + k * 0.28 + math.sin(x * 9 + k * 2.3) * 0.5
        d = Vector((math.cos(a), math.sin(a), 0.1)) * 0.2
        p = Vector((x + 0.05 * math.sin(k * 2.1), y + 0.075 * (k - 1.5), BOWL + 0.01 + 0.03 * (k % 2)))
        b.rod(m.timber, p - d, p + d, 0.045, verts=8)


def hanging(b, m, x, y, top, w, long):
    """A long banner in the player's colour, on a silver bar, a crown on it."""
    b.rod(m.silver, (x - w / 2 - 0.08, y, top), (x + w / 2 + 0.08, y, top), 0.032, verts=8)
    for s in (-1, 1):
        b.blob(m.silver, (x + s * (w / 2 + 0.09), y, top), (0.05, 0.05, 0.05))
    n = 7
    for q in range(n):
        z = top - long * (q + 0.5) / n
        b.box(m.banner, (x, y - 0.02 - 0.022 * math.sin(q * 1.5), z), (w * (1 - 0.012 * q), 0.035, long / n * 1.08), bevel=0.008, rot=(0.13 * math.cos(q * 1.5), 0, 0))
    B.mesh(b, m.banner, [(x - w * 0.46, y - 0.02, top - long), (x + w * 0.46, y - 0.02, top - long), (x, y - 0.03, top - long - w * 0.55), (x - w * 0.46, y + 0.02, top - long), (x + w * 0.46, y + 0.02, top - long), (x, y + 0.02, top - long - w * 0.55)],
           [[0, 1, 2], [3, 5, 4], [0, 2, 5, 3], [1, 4, 5, 2]])
    cz = top - long * 0.45
    b.box(m.gold, (x, y - 0.065, cz - 0.05), (w * 0.56, 0.03, 0.06), bevel=0.008)
    for s in (-1, 0, 1):
        b.cone(m.gold, (x + s * w * 0.2, y - 0.065, cz - 0.03), (x + s * w * 0.23, y - 0.065, cz + (0.17 if s == 0 else 0.12)), 0.042, verts=6)


def build_vigil(b, g, m):
    W, D = B.footprint(3)
    rng = random.Random(4)
    g.box(m.turf, (0, 0, 0.0), (W - 0.1, D - 0.1, 0.05), bevel=0.02)
    c = (0.0, RING[2])
    # The floor, in rings.
    g.rod(m.dark_stone, (0, c[1], 0.0), (0, c[1], 0.04), 2.5, verts=48)
    ring_of_flags(b, m, c, 2.22, 2.86, 26, 0.07)
    ring_of_flags(b, m, c, 1.66, 2.2, 20, 0.075, 0.5)
    ring_of_flags(b, m, c, 1.2, 1.64, 14, 0.08)
    for q in range(4):                                                       # the way in
        for s in (-1, 0, 1):
            b.box(m.flag if (q + s) % 2 else m.flag2, (s * 0.62 + 0.03 * (q % 2), -3.12 - 0.0 - 0.0 * q + (0.42 * (q - 1.2)) * -0.55, 0.03 + 0.004 * q), (0.56, 0.22, 0.07), bevel=0.015, rot=(0, 0, 0.03 * (q - s)))
    # The dais: two steps, a silver line let into the edge of the top one.
    b.rod(m.ashlar, (0, c[1], 0.0), (0, c[1], 0.17), 1.18, verts=48)
    b.rod(m.marble, (0, c[1], 0.15), (0, c[1], 0.31), 0.9, verts=48)
    B.hoop(b, m.silver, (0, c[1], 0.312), 0.76, 0.02)
    B.hoop(b, m.silver, (0, c[1], 0.312), 0.3, 0.014)
    for k in range(8):
        a = k * math.pi / 4 + math.pi / 8
        u, v = Vector((math.cos(a), math.sin(a), 0)), Vector((0, c[1], 0.314))
        b.rod(m.silver, v + u * 0.32, v + u * 0.74, 0.012, verts=6)
    # The cloister: five bays round the back, the middle one tallest.
    yb = 2.95
    xs = [-2.86, -1.78, -0.68, 0.68, 1.78, 2.86]
    ys = [yb - 0.62, yb - 0.12, yb + 0.12, yb + 0.12, yb - 0.12, yb - 0.62]
    tall = [1.75, 2.05, 2.5, 2.5, 2.05, 1.75]
    back = 0.62
    for x, y, h in zip(xs, ys, tall):
        pillar(b, m, x, y, h, 0.16)
        pinnacle(b, m, x, y, h + 0.22, 0.92)
    for k in range(5):
        x0, x1, y0, y1 = xs[k], xs[k + 1], ys[k], ys[k + 1]
        x, y, w = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0
        h = min(tall[k], tall[k + 1])
        rise = w * 0.74 if k != 2 else w * 0.86
        turn = math.atan2(y1 - y0, w)
        b.box(m.ashlar, (x, y + back, (h + 0.4) / 2), (w + 0.12, 0.26, h + 0.4), bevel=0.03, rot=(0, 0, turn))        # the wall behind
        b.box(m.recess, (x, y + back - 0.15, h * 0.5 + 0.1), (w * 0.72, 0.04, h * 0.95), bevel=0.0, rot=(0, 0, turn))
        pointed(b, m, x, y, w - 0.1, h + 0.16, rise, thick=0.16)
        for s in (-1, 1):                                                   # the spandrels, and a coping on them
            b.box(m.ashlar, (x + s * w * 0.4, y + 0.04, h + 0.24 + rise * 0.36), (w * 0.2, 0.22, rise * 0.72), bevel=0.02, rot=(0, 0, turn))
        top = h + 0.16 + rise
        for s in (-1, 1):
            u, v = Vector((x, y + 0.03, top + 0.14)), Vector((x + s * w * 0.5, y + 0.03 + s * (y1 - y0) / 2, top - rise * 0.44))
            d = v - u
            b.box(m.marble, (u + v) / 2, (d.length, 0.36, 0.11), bevel=0.02, rot=(0, -math.atan2(d.z, math.hypot(d.x, d.y)) if s > 0 else math.atan2(d.z, math.hypot(d.x, d.y)) , 0))
        if k == 2:
            pinnacle(b, m, x, y, top + 0.1, 0.95)
            b.rod(m.marble, (x, y - 0.12, top - 0.26), (x, y - 0.2, top - 0.26), 0.17, verts=20)            # a silver sun over the middle arch
            b.rod(m.silver, (x, y - 0.2, top - 0.26), (x, y - 0.23, top - 0.26), 0.11, verts=18)
        else:
            b.blob(m.silver, (x, y, top + 0.2), (0.06, 0.06, 0.09))
        if k in (1, 3):
            hanging(b, m, x, y - 0.17, h + 0.36, 0.52, 1.35)
    hanging(b, m, 0.0, yb - 0.02, 2.92, 0.74, 1.75)
    for x, y, z, n in ((-2.7, 2.35, 1.5, 13), (2.95, 2.3, 1.1, 9), (1.1, 2.8, 0.9, 8)):       # and up the pillars
        for k in range(n):
            q = 0.7 + z * k / n
            b.blob(m.leaves if k % 3 else m.leaves_light, (x + 0.2 * math.sin(k * 2.4), y - 0.14 + 0.05 * math.cos(k * 1.7), q), (0.13, 0.1, 0.12))
    # A low wall down each side, stepping down toward the front.
    for s in (-1, 1):
        for q in range(4):
            y = 1.72 - 0.95 * q
            h = 0.82 - 0.13 * q
            b.box(m.ashlar, (s * 3.02, y, h / 2), (0.3, 0.97, h), bevel=0.02)
            b.box(m.marble, (s * 3.02, y, h + 0.04), (0.42, 0.99, 0.09), bevel=0.02)
        b.box(m.ashlar, (s * 3.02, -1.78, 0.4), (0.44, 0.44, 0.8), bevel=0.03)
        pinnacle(b, m, s * 3.02, -1.78, 0.78, 0.7)
        # Ivy on it, and a sapling in the corner.
        for k in range(26):
            f = rng.random() ** 1.5
            y = 2.1 - (2.3 if s < 0 else 1.5) * f
            b.blob(m.leaves if k % 3 else m.leaves_light, (s * (3.02 - rng.uniform(-0.1, 0.24)), y, (0.93 - 0.14 * (1.9 - y)) * rng.uniform(0.35, 1.04)), (rng.uniform(0.08, 0.15), rng.uniform(0.1, 0.18), 0.09))
    for x, y in braziers():
        brazier(b, m, x, y)
    B.yard(b, m, W, D, 21, lambda x, y: math.hypot(x, (y - c[1]) / 1.14) < 2.95 or (y > 1.9 and abs(x) < 3.1) or (abs(x) < 1.1 and y < -2.5), tufts=26, stones=7)
    rects = [(0, yb + 0.25, 5.9, 1.3)]
    return rects, rects + [(-3.02, 0.0, 0.7, 4.2), (3.02, 0.0, 0.7, 4.2), (0, c[1], 5.6, 6.2)]


if __name__ == "__main__":
    B.Mats = Mats
    B.BUILDINGS.clear()
    B.BUILDINGS["vigil"] = build_vigil
    B.SIZES["vigil"], B.CELLS["vigil"] = (15.0, 1.6), 3
    B.main()
