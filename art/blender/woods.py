"""The forest: trees in real leaves, firs in real needles, bushes, ferns and split rock. (These took over from
trees.py, whose leaves were lumps.) They're drawn by forest.gd: 256 px each, 5.2 units across, looked at from the
units' camera with the base at PROP_ANCHOR.

A wood is a backdrop. So the leaves are there when you look, but light and dark go by whole boughs, not leaf by
leaf: each has a dark heart, a lit top and not much in between.

Each model is rendered from all round and two or three of the views are kept as separate trees:
    python3 art/soft/render.py woods.py --frame 256 --out <dir>
    python3 art/blender/woods_pick.py <dir>
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

C.reset_scene()
P.SPAN, P.LOOK = 5.2, 1.6
V = Vector
tones = lambda n, cs: [C.material("%s_%d" % (n, k), c, rough=0.8) for k, c in enumerate(cs)]
OAK = tones("oak", ((0.012, 0.034, 0.008), (0.032, 0.085, 0.016), (0.055, 0.135, 0.024), (0.085, 0.185, 0.035)))
ASH = tones("ash", ((0.016, 0.04, 0.008), (0.045, 0.1, 0.018), (0.08, 0.155, 0.028), (0.125, 0.215, 0.042)))
ELM = tones("elm", ((0.008, 0.028, 0.012), (0.02, 0.066, 0.024), (0.036, 0.105, 0.036), (0.06, 0.15, 0.05)))
RUST = tones("rust", ((0.06, 0.014, 0.004), (0.2, 0.05, 0.01), (0.36, 0.1, 0.016), (0.5, 0.17, 0.03)))
GOLD = tones("golden", ((0.07, 0.035, 0.005), (0.24, 0.125, 0.015), (0.4, 0.23, 0.025), (0.54, 0.35, 0.05)))
FIR = tones("fir", ((0.005, 0.018, 0.012), (0.012, 0.042, 0.026), (0.022, 0.07, 0.04), (0.04, 0.105, 0.058)))
FERN = tones("fern", ((0.012, 0.04, 0.008), (0.035, 0.1, 0.016), (0.07, 0.165, 0.026), (0.12, 0.24, 0.04)))
bark = C.material("wood_bark", (0.085, 0.052, 0.03), rough=0.95)
bark_dark = C.material("wood_bark_dark", (0.045, 0.028, 0.017), rough=0.95)
stone = [C.material("crag_%d" % k, c, rough=0.95) for k, c in enumerate(((0.13, 0.13, 0.125), (0.19, 0.185, 0.17)))]
moss = C.material("crag_moss", (0.06, 0.13, 0.025), rough=0.95)
berry = C.material("wood_berry", (0.45, 0.03, 0.03), rough=0.4)
petal = C.material("wood_petal", (0.8, 0.74, 0.55), rough=0.7)
b = C.Builder("woods")


def bough(leaf, at, r, rng, lit, count=None, size=0.21):
    """A bough's worth of leaves: a dark heart, and blades laid over it from the bottom up, hanging outward."""
    at = V(at)
    b.blob(leaf[0], at, (r * 0.86, r * 0.86, r * 0.7))
    n = count or int(135 * r * r / 0.36)
    for k in range(n):
        h = -0.6 + 1.6 * (k + 0.5) / n
        a = k * 2.39996 + rng.uniform(-0.3, 0.3)
        q = math.sqrt(max(1 - h * h, 0.0))
        out = V((q * math.cos(a), q * math.sin(a), h))
        way = V((out.x, out.y, 0)).normalized() + V((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), -0.75 * q - 0.05))
        long = size * rng.uniform(0.8, 1.25)
        p = at + V((out.x * r, out.y * r, out.z * r * 0.8)) * rng.uniform(0.86, 0.99) - way.normalized() * long * 0.4
        tone = min(max(int(1.1 + 1.7 * max(h, -0.2) + lit + rng.uniform(-0.4, 0.4)), 1), 3)
        F.blade(b, leaf[tone], p, way, long, long * 0.34 * rng.uniform(0.85, 1.15), face=out + V((0, 0, 0.35)), curl=0.16)


def tree(leaf, seed, height=3.5, spread=1.0):
    """Roots, a trunk that forks, and a bough on the end of every limb."""
    rng = random.Random(seed)
    top = V((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), height * 0.44))
    P.strand(b, bark, [V((0, 0, 0)), V((0.03, 0.02, height * 0.16)), top], [0.25, 0.185, 0.16], tip=False)
    for k in range(6):
        a = k / 6 * math.tau + rng.uniform(-0.3, 0.3)
        P.strand(b, bark if k % 2 else bark_dark, [V((0.1 * math.cos(a), 0.1 * math.sin(a), 0.34)), V((0.24 * math.cos(a), 0.24 * math.sin(a), 0.1)), V((0.52 * math.cos(a + 0.2), 0.52 * math.sin(a + 0.2), 0.0))], [0.11, 0.095, 0.03])
    n = 7
    for k in range(n):
        a = k / n * math.tau + rng.uniform(-0.25, 0.25)
        far = spread * rng.uniform(0.9, 1.22)
        end = V((far * math.cos(a), far * math.sin(a), height * rng.uniform(0.53, 0.68)))
        P.strand(b, bark, [top - V((0, 0, 0.1)), top.lerp(end, 0.5) + V((0, 0, -0.06)), end], [0.11, 0.075, 0.05], tip=False)
        bough(leaf, end, rng.uniform(0.5, 0.64), rng, -0.45)
    for k in range(4):
        a = (k + 0.5) / 4 * math.tau + rng.uniform(-0.3, 0.3)
        bough(leaf, (0.58 * spread * math.cos(a), 0.58 * spread * math.sin(a), height * rng.uniform(0.74, 0.86)), rng.uniform(0.5, 0.62), rng, 0.05)
    bough(leaf, (rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), height * 0.96), 0.52, rng, 0.45)


def fir(leaf, seed, height=4.3):
    """Whorl on whorl of drooping branches, every one fledged with needles."""
    rng = random.Random(seed)
    P.strand(b, bark_dark, [V((0, 0, 0)), V((0, 0, height * 0.5)), V((0, 0, height * 0.98))], [0.17, 0.11, 0.03], tip=False)
    b.cone(leaf[0], (0, 0, 0.42), (0, 0, height * 0.94), 0.92, verts=16, radius2=0.03, smooth=True)
    tiers = 11
    for t in range(tiers):
        f = t / (tiers - 1)
        z, reach = 0.55 + (height - 0.75) * f ** 0.92, 1.42 * (1 - f) ** 0.82 + 0.16
        n = int(6 + 9 * (1 - f))
        for k in range(n):
            a = (k + 0.5 * (t % 2)) / n * math.tau + rng.uniform(-0.12, 0.12)
            long = reach * rng.uniform(0.88, 1.1)
            c, s = math.cos(a), math.sin(a)
            pts = [V((c * long * q, s * long * q, z + 0.1 * math.sin(q * 3) - 0.34 * long * q * q)) for q in (0.15, 0.45, 0.75, 1.0)]
            lit = 0.9 * f + rng.uniform(-0.35, 0.35)
            for j in range(1, 4):                                          # fronds down each side of it
                base = pts[j - 1].lerp(pts[j], 0.5)
                for side in (-1, 1):
                    way = V((c, s, -0.35)) + V((-s, c, 0)) * side * (0.95 - 0.2 * j)
                    F.blade(b, leaf[min(max(int(1.2 + lit + 0.35 * j), 1), 3)], base, way, (0.3 + 0.3 * long * (1.15 - 0.3 * j)) * rng.uniform(0.85, 1.15), 0.075, face=(0, 0, 1), curl=0.12)
            F.blade(b, leaf[min(max(int(1.9 + lit), 1), 3)], pts[1], pts[3] - pts[1], (pts[3] - pts[1]).length * 1.3, 0.1, face=(0, 0, 1), curl=0.1)
    for k in range(5):
        F.blade(b, leaf[3], (0, 0, height * 0.93), (0.35 * math.cos(k * 1.26), 0.35 * math.sin(k * 1.26), 1.0), 0.34, 0.05, face=(math.cos(k * 1.26), math.sin(k * 1.26), 0.2))


def bush(leaf, seed, spots):
    rng = random.Random(seed)
    for x, y, z, r in ((0.0, 0.0, 0.42, 0.5), (0.46, -0.16, 0.3, 0.37), (-0.42, 0.12, 0.32, 0.38), (0.08, 0.4, 0.3, 0.34)):
        bough(leaf, (x, y, z), r, rng, 0.1, size=0.17)
    for k in range(13):
        a, h = k * 2.4, rng.uniform(0.35, 0.95)
        q = math.sqrt(1 - h * h) * 0.62
        b.blob(spots, (q * math.cos(a) * 1.15, q * math.sin(a), 0.38 + 0.52 * h), (0.045, 0.045, 0.042))


def fern(leaf, seed):
    rng = random.Random(seed)
    for k in range(15):
        a = k * 2.39996
        long = rng.uniform(0.65, 0.95) * (0.6 if k > 10 else 1.0)
        rise = 0.9 if k > 10 else rng.uniform(0.45, 0.7)
        c, s = math.cos(a), math.sin(a)
        rib = [V((c * long * q, s * long * q, 0.06 + rise * math.sin(q * 2.5) * long * 0.8)) for q in [j / 8 for j in range(9)]]
        P.strand(b, leaf[1], rib, [0.018] * 8 + [0.006])
        for j in range(1, 8):
            for side in (-1, 1):
                way = V((-s, c, 0)) * side + (rib[j + 1] - rib[j]).normalized() * 0.7
                F.blade(b, leaf[min(1 + (j > 2) + (k % 3 == 0), 3)], rib[j], way, 0.27 * math.sin(0.5 + j * 0.31), 0.05, face=(0, 0, 1), curl=0.14)


def ball(level):
    p = (1 + math.sqrt(5)) / 2
    vs = [V(v).normalized() for v in ((-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1))]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(level):
        mid, out = {}, []

        def m(i, j):
            k = (min(i, j), max(i, j))
            if k not in mid:
                mid[k] = len(vs)
                vs.append(((vs[i] + vs[j]) / 2).normalized())
            return mid[k]
        for x, y, z in fs:
            q, r, s = m(x, y), m(y, z), m(z, x)
            out += [(x, q, s), (y, r, q), (z, s, r), (q, r, s)]
        fs = out
    return vs, fs


BALL = ball(3)


def crag(at, size, seed, tone=0, mossy=True):
    """A boulder split along a dozen planes, moss on the flat of it, grass round its foot."""
    rng = random.Random(seed)
    planes = []
    for k in range(12):
        h, a = 1 - 2 * (k + 0.5) / 12, k * 2.39996 + rng.uniform(-0.4, 0.4)
        q = math.sqrt(1 - h * h)
        planes.append((V((q * math.cos(a), q * math.sin(a), h + rng.uniform(-0.15, 0.15))).normalized(), rng.uniform(0.66, 0.95)))
    at = V(at)

    def out(d, k=1.0):
        r = min([1.04] + [far / d.dot(n) for n, far in planes if d.dot(n) > 0.05]) * k
        return at + V((d.x * size[0] * r, d.y * size[1] * r, max(d.z * size[2] * r, -at.z)))
    vs, fs = BALL
    P.sheet(b, stone[tone], [out(d) for d in vs], [list(f) for f in fs])
    if mossy:
        way = V((rng.uniform(-0.5, 0.5), rng.uniform(-0.4, 0.4), 1)).normalized()
        P.sheet(b, moss, [out(d, 1.012) for d in vs], [list(f) for f in fs if all(vs[i].dot(way) + 0.07 * math.sin(vs[i].x * 9 + vs[i].y * 7) > 0.83 for i in f)])
    for k in range(16):
        a = k * 2.39996
        p = at + V((math.cos(a) * size[0] * 0.93, math.sin(a) * size[1] * 0.93, -at.z))
        F.blade(b, FERN[1 + k % 3], p, (math.cos(a) * 0.5, math.sin(a) * 0.5, 1.0), rng.uniform(0.16, 0.3), 0.026, face=(math.cos(a), math.sin(a), 0.2), curl=0.25)


def rocks(seed, big):
    crag((0, 0, 0.3 * big), (0.62 * big, 0.52 * big, 0.5 * big), seed, 0)
    crag((0.62 * big, -0.24 * big, 0.12 * big), (0.27 * big, 0.23 * big, 0.2 * big), seed + 1, 1, mossy=False)
    if big > 1.1:
        crag((-0.6 * big, -0.2 * big, 0.17 * big), (0.33 * big, 0.3 * big, 0.3 * big), seed + 2, 1)


for name, make in (("w_oak", lambda: tree(OAK, 3)), ("w_ash", lambda: tree(ASH, 11, 3.7, 0.94)), ("w_elm", lambda: tree(ELM, 23, 3.6, 1.02)),
                   ("w_rust", lambda: tree(RUST, 31, 3.5, 0.98)), ("w_gold", lambda: tree(GOLD, 47, 3.6, 0.95)), ("w_fir", lambda: fir(FIR, 5)), ("w_fir2", lambda: fir(FIR, 9, 4.6)),
                   ("w_bush", lambda: bush(OAK, 2, berry)), ("w_fern", lambda: fern(FERN, 7)), ("w_rock1", lambda: rocks(51, 0.85)), ("w_rock2", lambda: rocks(64, 1.0)), ("w_rock3", lambda: rocks(78, 1.25))):
    if "--only" in sys.argv and name not in sys.argv[sys.argv.index("--only") + 1]:
        continue
    with b.rebuild("all"):
        make()
    P.render(b, name)
print("DONE")
