"""The Argent Vigil, the Humans' last building: a shrine of quiet beauty, very old, and mostly given back to the moss. A
still silver pool, edged with cobbles, with a flat stone out in the middle of it and two more to step across on. Round the
back of it runs what's left of a wall, one arch of it standing, off to the left; a veiled lady of stone holds out her hands
over the water. Along the wall six silver bowls stand on stones of all different heights. They're cold: the game lights them
(vigil.gd, with the flame that art/soft/vigil.py makes), and brings the crown up out of the pool.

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

BOWLS = [(-2.72, 1.05, 0.72), (-1.98, 2.35, 1.78), (-0.72, 2.62, 1.12), (0.3, 2.95, 2.42), (1.98, 2.3, 0.92), (2.72, 1.35, 1.66)]
"""Where they stand and how high each is, from left to right (vigil.gd BRAZIERS has them in px, in the order they light)."""
POOL = (0.05, -0.42, 2.34, 2.2)     # its middle, and how wide and deep
STONE = (0.0, -0.45)                # the flat one, where he kneels


def shore(a, grow=0.0):
    """The edge of the pool at this bearing: nothing like a circle."""
    r = 1.0 + 0.055 * math.sin(2 * a + 0.7) + 0.045 * math.sin(3 * a - 1.1) + 0.03 * math.sin(5 * a + 2.0)
    return POOL[0] + (POOL[2] * r + grow) * math.cos(a), POOL[1] + (POOL[3] * r + grow) * math.sin(a)


class Mats(B.Mats):
    def __init__(self):
        super().__init__()
        self.old = B.rough_surface("old_stone", (0.1, 0.105, 0.1), (0.27, 0.27, 0.25), scale=5.0, bump=0.6)
        self.old2 = B.rough_surface("old_stone2", (0.075, 0.085, 0.08), (0.19, 0.2, 0.185), scale=5.0, bump=0.6)
        self.pale = B.rough_surface("pale_old_stone", (0.22, 0.225, 0.215), (0.43, 0.43, 0.405), scale=4.0, bump=0.3)
        self.moss = B.rough_surface("shrine_moss", (0.02, 0.055, 0.02), (0.075, 0.15, 0.05), scale=11.0, bump=0.9)
        self.moss2 = B.rough_surface("shrine_moss2", (0.045, 0.09, 0.03), (0.15, 0.24, 0.085), scale=11.0, bump=0.9)
        self.deep = C.material("deep_water", (0.0, 0.0, 0.0), emit=0.0) if os.environ.get("VIGIL_DRY") else C.material("deep_water", (0.085, 0.115, 0.135), rough=0.1)
        self.silver = C.material("silver", (0.72, 0.76, 0.82), metal=0.8, rough=0.3)
        self.ash = C.material("ash", (0.05, 0.046, 0.044), rough=1.0)
        self.petal = C.material("shrine_petal", (0.66, 0.68, 0.72), rough=0.8)
        self.lily = B.rough_surface("lilypad", (0.03, 0.09, 0.045), (0.09, 0.2, 0.09), scale=6.0, bump=0.2)


def pointed(b, m, x, y, w, spring, rise, thick=0.17, deep=0.34, mat=None):
    """A pointed arch across x: two curves of stone meeting at the top."""
    mat = mat or m.pale
    for s in (-1, 1):
        pts = []
        for q in range(7):
            f = q / 6
            pts.append(Vector((x + s * w / 2 * (1 - f ** 1.75), y, spring + rise * math.sin(f * math.pi / 2) ** 0.92)))
        for u, v in zip(pts, pts[1:]):
            d = v - u
            b.box(mat, (u + v) / 2, (thick, deep, d.length + 0.07), bevel=0.02, rot=(0, math.atan2(d.x, d.z), 0))


def stone(b, mat, at, size, rng, flat=0.7):
    """A cobble: rounded, and never quite the shape of the last."""
    b.blob(mat, at, (size * rng.uniform(0.85, 1.25), size * rng.uniform(0.8, 1.1), size * flat * rng.uniform(0.85, 1.15)), rot=(rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(0, 3)))


def moss(b, m, x, y, z, r, rng, n=4):
    for _ in range(n):
        q = r * rng.uniform(0.35, 0.65)
        b.blob(m.moss if rng.random() < 0.6 else m.moss2, (x + rng.uniform(-r, r) * 0.7, y + rng.uniform(-r, r) * 0.6, z + rng.uniform(-0.2, 0.25) * r), (q * 1.25, q * 1.1, q * 0.6))


def rubble(b, m, pts, heights, rng):
    """What's left of a wall: cobbles, course on course along pts, up to a different height at each."""
    for (p, q), (h0, h1) in zip(zip(pts, pts[1:]), zip(heights, heights[1:])):
        p, q = Vector((*p, 0)), Vector((*q, 0))
        long = (q - p).length
        turn = math.atan2(q.y - p.y, q.x - p.x)
        b.box(m.old2, (p + q) / 2 + Vector((0, 0.06, min(h0, h1) * 0.45)), (long, 0.3, min(h0, h1) * 0.9), bevel=0.03, rot=(0, 0, turn))
        n = max(2, round(long / 0.27))
        for k in range(n):
            f = (k + 0.5) / n
            top = h0 + (h1 - h0) * f + rng.uniform(-0.1, 0.12)
            z, row = 0.1, 0
            while z < top:
                at = p.lerp(q, min(max(f + (0.5 / n if row % 2 else 0.0), 0.0), 1.0))
                stone(b, m.old if rng.random() < 0.6 else m.old2 if rng.random() < 0.6 else m.pale, (at.x, at.y - 0.05 + rng.uniform(-0.04, 0.04), z), 0.155, rng, 0.72)
                z += 0.19
                row += 1
            if rng.random() < 0.62:
                moss(b, m, at.x, at.y - 0.06, z - 0.06, 0.2, rng, 3)


def vine(b, m, x, y, z, long, rng, flowers=0.0, out=-0.06):
    """Hanging down from there."""
    n = max(3, int(long / 0.085))
    sway = rng.uniform(0, 6)
    for k in range(n):
        f = k / n
        r = 0.066 * (1 - 0.45 * f)
        p = (x + 0.05 * math.sin(sway + f * 5.0) + rng.uniform(-0.03, 0.03), y + out - 0.03 * (k % 2), z - long * f)
        b.blob(m.moss if k % 3 else m.moss2, p, (r * 1.15, r * 0.8, r))
        if rng.random() < flowers:
            b.blob(m.petal, (p[0], p[1] - 0.05, p[2]), (0.032, 0.028, 0.032))


def bowl(b, m, x, y, h, rng):
    """A silver bowl on a rough old pillar, or on a boulder if it's a low one."""
    if h < 1.0:
        stone(b, m.old, (x, y, h * 0.3), 0.36, rng, 0.95)
        b.cone(m.pale, (x, y, h * 0.3), (x, y, h - 0.16), 0.24, verts=14, radius2=0.14, smooth=True)
    else:
        lean = rng.uniform(-0.05, 0.05)
        b.rod(m.old2, (x, y, 0.0), (x, y, 0.14), 0.28, verts=14)
        n = max(2, round(h / 0.45))
        for k in range(n):                                                   # drums, not all of them square on
            z0, z1 = 0.1 + (h - 0.28) * k / n, 0.1 + (h - 0.28) * (k + 1) / n
            dx = lean * k + 0.012 * (-1) ** k
            b.cone(m.pale if k % 2 else m.old, (x + dx, y, z0), (x + dx, y, z1 - 0.012), 0.172 - 0.012 * k, verts=16, radius2=0.165 - 0.012 * k, smooth=True)
        moss(b, m, x + 0.1, y - 0.12, 0.2 + 0.25 * h, 0.17, rng, 3)
    moss(b, m, x, y - 0.14, 0.09, 0.3, rng, 5)
    b.cone(m.silver, (x, y, h - 0.2), (x, y, h), 0.06, verts=22, radius2=0.215, smooth=True)
    B.hoop(b, m.silver, (x, y, h), 0.215, 0.022)
    b.rod(m.ash, (x, y, h - 0.045), (x, y, h + 0.004), 0.19, verts=18)


def lady(b, m, x, y, look, s=1.0):
    """A veiled figure of pale stone, her head bent and her hands held out."""
    c, sn = math.cos(look), math.sin(look)

    def on(f, l, z):
        return Vector((x + (f * c - l * sn) * s, y + (f * sn + l * c) * s, 0.42 + z * s))
    b.rod(m.old, (x, y, 0.0), (x, y, 0.3), 0.5, verts=16)
    b.rod(m.old2, (x, y, 0.28), (x, y, 0.43), 0.4, verts=16)
    b.cone(m.pale, on(0, 0, 0.0), on(0.0, 0, 0.95), 0.33 * s, verts=20, radius2=0.155 * s, smooth=True)
    for k in range(11):                                                      # the folds of her robe
        a = k / 11 * math.tau
        b.cone(m.pale, on(0.31 * math.cos(a), 0.31 * math.sin(a), 0.0), on(0.11 * math.cos(a), 0.12 * math.sin(a), 1.02), 0.062 * s, verts=8, radius2=0.03 * s, smooth=True)
    b.cone(m.pale, on(0, 0, 0.9), on(0.03, 0, 1.28), 0.15 * s, verts=18, radius2=0.13 * s, smooth=True)
    b.blob(m.pale, on(0.03, 0, 1.28), (0.12 * s, 0.175 * s, 0.1 * s), rot=(0, 0, look))
    b.blob(m.pale, on(0.1, 0, 1.5), (0.1 * s, 0.092 * s, 0.12 * s))
    for k in range(9):                                                       # her veil, over her head and down her back
        a = 1.05 + (math.tau - 2.1) * k / 8
        top = on(0.07 + 0.1 * math.cos(a), 0.108 * math.sin(a), 1.56)
        b.cone(m.pale, on(0.07, 0, 1.63), top, 0.05 * s, verts=8, radius2=0.052 * s, smooth=True)
        b.cone(m.pale, top, on(-0.03 + 0.23 * math.cos(a), 0.23 * math.sin(a), 0.82), 0.052 * s, verts=8, radius2=0.04 * s, smooth=True)
    for e in (-1, 1):
        elbow, hand = on(0.16, 0.2 * e, 1.02), on(0.44, 0.075 * e, 1.1)
        b.cone(m.pale, on(0.03, 0.16 * e, 1.27), elbow, 0.062 * s, verts=10, radius2=0.066 * s, smooth=True)
        b.cone(m.pale, elbow, hand, 0.085 * s, verts=10, radius2=0.035 * s, smooth=True)
        b.cone(m.pale, elbow, on(0.17, 0.2 * e, 0.72), 0.075 * s, verts=8, radius2=0.015 * s, smooth=True)     # her sleeve
        b.blob(m.pale, hand, (0.055 * s, 0.036 * s, 0.026 * s), rot=(0, 0, look))


def cloth(b, m, x, y, top, w, long, lean=0.0):
    """A long thin banner in the player's colour, hanging quite still."""
    b.rod(m.silver, (x - w / 2 - 0.06, y, top), (x + w / 2 + 0.06, y, top), 0.026, verts=8)
    n = 9
    for q in range(n):
        f = (q + 0.5) / n
        b.box(m.banner, (x + lean * f, y - 0.03 - 0.018 * math.sin(q * 1.3), top - long * f), (w * (1 - 0.1 * f), 0.03, long / n * 1.1), bevel=0.006, rot=(0.1 * math.cos(q * 1.3), 0, 0))
    for e in (-1, 1):
        b.cone(m.banner, (x + lean + e * w * 0.22, y - 0.04, top - long), (x + lean + e * w * 0.3, y - 0.045, top - long - (0.24 if e > 0 else 0.15)), w * 0.2, verts=4)


def build_vigil(b, g, m):
    W, D = B.footprint(3)
    rng = random.Random(11)
    g.box(m.turf, (0, 0, 0.0), (W - 0.1, D - 0.1, 0.05), bevel=0.02)
    # The pool. (vigil.gd puts the shine on it, and what's reflected in it.)
    n = 64
    rim = [shore(k / n * math.tau, 0.06) for k in range(n)]
    B.mesh(b, m.deep, [(POOL[0], POOL[1], 0.075)] + [(x, y, 0.075) for x, y in rim], [[0, k + 1, (k + 1) % n + 1] for k in range(n)])
    # Cobbles round it, two and three deep, some of them gone under the moss.
    k = 0
    a = 0.0
    while a < math.tau:
        size = rng.uniform(0.13, 0.24)
        x, y = shore(a, 0.1)
        gap = abs(a - 1.5 * math.pi) < 0.2
        if not gap:
            stone(b, (m.old, m.old2, m.old, m.pale)[k % 4], (x, y, 0.08), size, rng, 0.6)
            if rng.random() < 0.42:
                moss(b, m, x, y, 0.15, size * 1.25, rng, 3)
        a += size * 1.75 / 2.2
        k += 1
    for k in range(74):
        a = rng.uniform(0, math.tau)
        x, y = shore(a, rng.uniform(0.3, 0.72))
        if abs(x) > 0.47 * W or abs(y) > 0.46 * D:
            continue
        stone(b, m.old if k % 3 else m.old2, (x, y, 0.045), rng.uniform(0.09, 0.19), rng, 0.45)
        if rng.random() < 0.5:
            moss(b, m, x + rng.uniform(-0.15, 0.15), y, 0.06, 0.2, rng, 3)
    # The way in, sunk in the turf and the water, and the flat stone.
    for x, y, r in ((0.28, -3.42, 0.3), (-0.22, -3.12, 0.33), (0.2, -2.62, 0.36)):
        b.rod(m.old, (x, y, 0.0), (x, y, 0.1), r, verts=11)
    for x, y, r in ((-0.12, -1.98, 0.35), (0.16, -1.36, 0.32)):
        b.rod(m.old2, (x, y, 0.0), (x, y, 0.13), r + 0.03, verts=11)
        b.rod(m.old, (x, y, 0.1), (x, y, 0.16), r, verts=11)
        moss(b, m, x + r * 0.7, y - r * 0.2, 0.15, 0.13, rng, 3)
    b.rod(m.old2, (*STONE, 0.0), (*STONE, 0.15), 0.72, verts=13)
    b.rod(m.pale, (*STONE, 0.12), (*STONE, 0.21), 0.68, verts=13)
    for a in (0.5, 2.2, 2.5, 4.1, 5.6):
        moss(b, m, STONE[0] + 0.66 * math.cos(a), STONE[1] + 0.66 * math.sin(a), 0.2, 0.17, rng, 4)
    # What's left of the wall, and the one arch.
    pts = [(-3.02, 0.7), (-2.95, 1.6), (-2.5, 2.45), (-1.9, 2.95), (-1.1, 3.25), (-0.3, 3.4), (0.55, 3.42), (1.35, 3.2), (2.05, 2.85), (2.65, 2.25), (3.02, 1.45), (3.05, 0.75)]
    rubble(b, m, pts, [0.22, 0.62, 1.15, 1.5, 1.1, 1.55, 1.95, 1.2, 0.62, 0.95, 0.5, 0.18], rng)
    ax, ay, aw, spring = -1.3, 3.02, 1.34, 1.72
    for s in (-1, 1):
        for q in range(5):
            b.box(m.pale if q % 2 else m.old, (ax + s * aw / 2 + 0.01 * (-1) ** q, ay, 0.18 + 0.36 * q), (0.3, 0.34, 0.345), bevel=0.02, rot=(0, 0, 0.03 * (q % 3 - 1)))
    pointed(b, m, ax, ay, aw + 0.02, spring, 1.12, thick=0.24, deep=0.36, mat=m.pale)
    b.cone(m.pale, (ax, ay, spring + 1.18), (ax, ay, spring + 1.52), 0.1, verts=8)
    for x, y, z, long in ((-1.88, ay, 2.1, 1.25), (-1.72, ay, 2.5, 0.75), (-1.02, ay, 2.62, 0.55), (-0.72, ay, 2.2, 1.5), (-0.62, ay, 1.8, 0.9), (-1.98, ay, 1.6, 0.9)):
        moss(b, m, x, y - 0.1, z, 0.17, rng, 4)
        vine(b, m, x, y - 0.14, z, long, rng, 0.12)
    cloth(b, m, ax + 0.02, ay - 0.08, spring + 0.34, 0.5, 1.62, 0.03)
    for x, y, z, long in ((0.12, 3.3, 1.7, 1.0), (0.62, 3.28, 1.95, 0.7), (0.95, 3.2, 1.6, 1.2), (2.4, 2.4, 0.8, 0.6), (-2.75, 1.95, 0.85, 0.6), (2.95, 1.6, 0.6, 0.4)):
        vine(b, m, x, y - 0.2, z, long, rng, 0.1)
    cloth(b, m, 2.42, 2.32, 1.62, 0.36, 1.05, -0.03)                         # another, on a leaning pole
    b.rod(m.timber, (2.5, 2.42, 0.0), (2.4, 2.38, 1.78), 0.035, verts=8)
    b.blob(m.silver, (2.4, 2.38, 1.82), (0.05, 0.05, 0.07))
    lady(b, m, 1.14, 2.42, -1.95, 1.12)
    moss(b, m, 0.86, 2.0, 0.3, 0.2, rng, 5)
    vine(b, m, 1.42, 2.22, 0.95, 0.5, rng, 0.2, -0.1)
    for x, y, h in BOWLS:
        bowl(b, m, x, y, h, rng)
    # On the water, and beside it.
    for x, y, r in ((-1.45, -1.25, 0.19), (-1.72, -0.98, 0.15), (-1.32, -0.86, 0.12), (1.5, 0.35, 0.17), (1.72, 0.08, 0.13), (1.25, -1.62, 0.14)):
        b.rod(m.lily, (x, y, 0.08), (x, y, 0.092), r, verts=16)
    for x, y in ((-1.5, -1.18), (1.56, 0.4)):
        for q in range(6):
            a = q * math.tau / 6
            b.cone(m.petal, (x, y, 0.1), (x + 0.1 * math.cos(a), y + 0.1 * math.sin(a), 0.17), 0.034, verts=6)
        b.blob(m.gold, (x, y, 0.13), (0.022, 0.022, 0.02))
    for cx, cy, n in ((-2.32, -0.95, 13), (2.3, -1.5, 9), (-2.05, 0.75, 8)):    # rushes
        for q in range(n):
            x, y = cx + rng.uniform(-0.2, 0.2), cy + rng.uniform(-0.25, 0.25)
            h = rng.uniform(0.45, 0.95)
            b.cone(m.moss2 if q % 2 else m.leaves_light, (x, y, 0.03), (x + rng.uniform(-0.14, 0.14), y, h), 0.026, verts=5)
            if q % 5 == 0:
                b.blob(m.timber, (x, y, h * 0.92), (0.034, 0.034, 0.1))
    for k in range(60):
        x, y = rng.uniform(-0.46, 0.46) * W, rng.uniform(-0.46, 0.4) * D
        if math.hypot((x - POOL[0]) / 2.75, (y - POOL[1]) / 2.6) < 1 or math.hypot(x / 3.1, y / 3.75) > 1:
            continue
        moss(b, m, x, y, 0.02, rng.uniform(0.15, 0.3), rng, 3)
        if k % 3 == 0:
            b.blob(m.petal, (x + 0.05, y - 0.05, 0.15), (0.032, 0.032, 0.026))
    B.yard(b, m, W, D, 21, lambda x, y: math.hypot((x - POOL[0]) / 2.8, (y - POOL[1]) / 2.65) < 1 or y > 1.2 or (abs(x) < 0.7 and y < -2.4), tufts=20, stones=3)
    rects = [(0, 2.95, 5.6, 1.4)]
    return rects, rects + [(-2.9, 0.9, 1.0, 1.6), (2.9, 0.9, 1.0, 1.6), (0, POOL[1], 5.4, 6.4)]


if __name__ == "__main__":
    B.Mats = Mats
    B.BUILDINGS.clear()
    B.BUILDINGS["vigil"] = build_vigil
    B.SIZES["vigil"], B.CELLS["vigil"] = (15.0, 1.6), 3
    B.main()
