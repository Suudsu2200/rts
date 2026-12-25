"""Three ideas for what the Bestiary could raise if the Salamander goes to the Abyssals (docs/bestiary.md): stills
only, nothing in the game uses them. Render: python3 art/soft/render.py concept_beasts.py --frame 256 --out <dir>"""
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
V = Vector
M = lambda n, c, **k: C.material("beast_" + n, c, **k)
team = M("team", (1, 1, 1), rough=0.85, team=True)
steel = M("steel", (0.62, 0.64, 0.68), metal=0.9, rough=0.3)
steel_dark = M("steel_dark", (0.3, 0.31, 0.34), metal=0.85, rough=0.45)
gold = M("gold", (0.85, 0.55, 0.14), metal=0.85, rough=0.3)
dark = M("dark", (0.03, 0.025, 0.02), rough=0.7)
fang = M("fang", (0.85, 0.8, 0.66), rough=0.4)
leather = M("leather", (0.2, 0.1, 0.045), rough=0.85)
wood = M("wood", (0.33, 0.2, 0.09), rough=0.85)
white = M("white", (0.86, 0.83, 0.76), rough=0.7)
b = C.Builder("concept_beasts")


def cloth(rows, trim=gold):
    """A cloth from rows of points, edged."""
    n = len(rows[0])
    P.sheet(b, team, [p for r in rows for p in r], [[r * n + k, r * n + k + 1, (r + 1) * n + k + 1, (r + 1) * n + k] for r in range(len(rows) - 1) for k in range(n - 1)])
    for edge in (rows[0], rows[-1], [r[0] for r in rows], [r[-1] for r in rows]):
        P.strand(b, trim, edge, [0.014] * len(edge), tip=False)


def caparison(x0, x1, top, half, drop, bulge=0.0, folds=0.02):
    """Hung over a back from x0 to x1: up one side and down the other."""
    rows = []
    for i in range(9):
        x = x0 + (x1 - x0) * i / 8
        row = []
        for k in range(-7, 8):
            f = k / 7
            a = f * math.pi / 2 * 1.02
            y, z = half * math.sin(a), top - (half * 0.55) * (1 - math.cos(a))
            if abs(f) > 0.6:
                g = (abs(f) - 0.6) / 0.4
                z -= drop * g
                y += math.copysign(bulge * g + folds * math.sin(i * 2.6), f)
            row.append(V((x, y, z)))
        rows.append(row)
    cloth(rows)


def limb(mat, hip, knee, foot, r0, r1, paw, toes=4, claw=fang, pad=None):
    P.strand(b, mat, [V(hip), V(knee), V(foot) + V((0, 0, 0.07))], [r0, (r0 + r1) / 2, r1], tip=False)
    b.blob(pad or mat, V(foot) + V((0.03, 0, 0.045)), (paw * 1.15, paw, 0.05))
    for k in range(toes):
        y = (k - (toes - 1) / 2) * paw * 0.5
        b.blob(pad or mat, V(foot) + V((0.03 + paw * 0.95, y, 0.035)), (0.035, 0.026, 0.032))
        b.cone(claw, V(foot) + V((0.055 + paw * 0.95, y, 0.03)), V(foot) + V((0.1 + paw * 0.95, y, 0.006)), 0.011, verts=5)


def lion():
    """The Dawnlion: off the banners. Its mane is daylight."""
    hide, low = M("lion", (0.72, 0.42, 0.13), rough=0.85), M("lion_low", (0.86, 0.66, 0.36), rough=0.85)
    ray = [M("ray0", (0.95, 0.5, 0.06), rough=0.6, emit=0.35), M("ray1", (1.0, 0.72, 0.18), rough=0.5, emit=0.6), M("ray2", (1.0, 0.92, 0.6), rough=0.4, emit=0.9)]
    P.strand(b, hide, [V((-0.52, 0, 0.72)), V((-0.3, 0, 0.76)), V((0.0, 0, 0.72)), V((0.28, 0, 0.8)), V((0.46, 0, 0.92))], [0.2, 0.22, 0.2, 0.26, 0.2], tip=False)
    P.strand(b, low, [V((-0.3, 0, 0.62)), V((0.0, 0, 0.6)), V((0.25, 0, 0.66))], [0.14, 0.14, 0.18], tip=False)
    for s in (-1, 1):
        limb(hide, (0.3, 0.15 * s, 0.74), (0.3 + 0.06 * s, 0.18 * s, 0.4), (0.33 + 0.12 * s, 0.18 * s, 0), 0.12, 0.07, 0.09)
        limb(hide, (-0.45, 0.14 * s, 0.68), (-0.34 - 0.08 * s, 0.18 * s, 0.4), (-0.5 - 0.1 * s, 0.17 * s, 0), 0.15, 0.062, 0.085)
        limb(steel, (0.3 + 0.07 * s, 0.2 * s, 0.36), (0.32 + 0.08 * s, 0.2 * s, 0.25), (0.33 + 0.12 * s, 0.18 * s, 0.05), 0.08, 0.082, 0.03, toes=0)
    P.strand(b, hide, [V((-0.68, 0, 0.78)), V((-0.9, 0.06, 0.62)), V((-1.06, 0.1, 0.72)), V((-1.1, 0.1, 0.95))], [0.05, 0.036, 0.03, 0.026], tip=False)
    for k in range(7):
        a = k * 0.9
        P.strand(b, ray[k % 3], [V((-1.1, 0.1, 0.93)), V((-1.1 + 0.07 * math.cos(a), 0.1 + 0.07 * math.sin(a), 1.02)), V((-1.1 + 0.05 * math.cos(a), 0.1 + 0.05 * math.sin(a), 1.16))], [0.028, 0.034])
    head = V((0.68, 0, 1.08))
    b.blob(hide, head, (0.15, 0.135, 0.135))
    P.strand(b, hide, [head + V((0.08, 0, -0.01)), head + V((0.19, 0, -0.05))], [0.1, 0.075], tip=False)
    P.strand(b, low, [head + V((0.1, 0, -0.08)), head + V((0.2, 0, -0.1))], [0.075, 0.055], tip=False)
    b.blob(dark, head + V((0.255, 0, -0.025)), (0.025, 0.04, 0.028))
    for s in (-1, 1):
        b.blob(ray[2], head + V((0.12, 0.066 * s, 0.045)), (0.02, 0.022, 0.018))
        P.strand(b, hide, [head + V((0.13, 0.03 * s, 0.07)), head + V((0.1, 0.1 * s, 0.075))], [0.026, 0.02], tip=False)
        b.blob(hide, head + V((-0.02, 0.12 * s, 0.12)), (0.035, 0.045, 0.05))
        b.cone(fang, head + V((0.215, 0.035 * s, -0.1)), head + V((0.222, 0.035 * s, -0.15)), 0.012, verts=5)
    for ring, (n, back, r, long, wide) in enumerate(((13, 0.02, 0.13, 0.27, 0.062), (15, -0.06, 0.15, 0.37, 0.075), (15, -0.15, 0.17, 0.44, 0.085), (13, -0.26, 0.17, 0.42, 0.09))):   # the mane: rings of rays
        for k in range(n):
            a = (k + 0.5 * (ring % 2)) / n * math.tau
            up = V((0, math.sin(a), math.cos(a)))
            sweep = V((-0.45 - 0.25 * ring, 0, 0)) + (V((0, 0, -0.35)) if math.cos(a) < 0 else V((0, 0, 0.0)))
            F.blade(b, ray[(k + ring) % 3 if ring < 3 else 0], head + V((back, 0, -0.02 * ring)) + up * r, up + sweep, long * (1.0 + 0.18 * (k % 2)), wide, face=V((1, 0, 0)) + up * 0.3, curl=0.12)
    P.strand(b, gold, [head + V((0.03, -0.11, 0.1)), head + V((0.07, 0, 0.145)), head + V((0.03, 0.11, 0.1))], [0.018] * 3, tip=False)     # a crown
    for k in range(5):
        y = (k - 2) * 0.05
        b.cone(gold, head + V((0.06 - abs(y) * 0.3, y, 0.135)), head + V((0.05 - abs(y) * 0.3, y * 1.15, 0.225 - abs(y) * 0.3)), 0.022, verts=5)
    caparison(-0.62, 0.16, 0.99, 0.25, 0.3, bulge=0.05)
    for s in (-1, 1):                                                        # wings, folded: gold-shafted, white (its Aspect)
        for k in range(9):
            f = k / 8
            F.blade(b, white if k % 3 else ray[2], (0.16 - 0.16 * f, 0.2 * s, 1.0 - 0.02 * k), V((-0.9 - 0.2 * f, 0.55 * s * (1 - 0.6 * f), 0.75 - 0.95 * f)), 0.72 - 0.25 * f, 0.075, face=(0.2, s, 0.5), curl=0.12)
        P.strand(b, gold, [V((0.2, 0.17 * s, 0.94)), V((0.12, 0.27 * s, 1.08)), V((-0.05, 0.36 * s, 1.2))], [0.05, 0.04, 0.026], tip=False)


def bear():
    """The Bulwark Bear: a wall that's fond of you."""
    fur, hi = M("bear", (0.16, 0.08, 0.035), rough=0.95), M("bear_hi", (0.28, 0.15, 0.07), rough=0.95)
    P.strand(b, fur, [V((-0.55, 0, 0.7)), V((-0.25, 0, 0.8)), V((0.1, 0, 0.84)), V((0.38, 0, 0.88))], [0.27, 0.32, 0.33, 0.28], tip=False)
    rng = random.Random(3)
    for k in range(120):                                                     # shaggy
        a, x = rng.uniform(-2.4, 2.4), rng.uniform(-0.75, 0.5)
        r = 0.31 - 0.12 * max(-x - 0.45, 0)
        up = V((0, math.sin(a), math.cos(a)))
        P.strand(b, hi if k % 3 == 0 else fur, [V((x, 0, 0.8 + 0.1 * x)) + up * r * 0.9, V((x - 0.1, 0, 0.78 + 0.1 * x)) + up * (r + 0.05) + V((0, 0, -0.05))], [0.055, 0.04])
    for s in (-1, 1):
        limb(fur, (0.32, 0.2 * s, 0.78), (0.36 + 0.05 * s, 0.25 * s, 0.4), (0.4 + 0.1 * s, 0.24 * s, 0), 0.17, 0.115, 0.13, toes=5)
        limb(fur, (-0.48, 0.18 * s, 0.68), (-0.42 - 0.05 * s, 0.24 * s, 0.38), (-0.5 - 0.08 * s, 0.23 * s, 0), 0.2, 0.11, 0.13, toes=5)
        b.rod(steel, V((0.37 + 0.06 * s, 0.25 * s, 0.4)), V((0.4 + 0.1 * s, 0.24 * s, 0.13)), 0.135, verts=14)
        for z in (0.4, 0.14):
            b.ring(gold, V((0.37 + 0.06 * s + (0.4 - z) * 0.1, 0.25 * s, z)), 0.135, 0.018, axis="Z")
        for k in range(3):                                                   # shoulder plates, one over another
            b.blob(steel if k % 2 == 0 else steel_dark, V((0.27 - 0.02 * k, (0.27 + 0.045 * k) * s, 0.98 - 0.12 * k)), (0.21, 0.09, 0.115))
        b.blob(team, V((0.29, 0.385 * s, 0.86)), (0.1, 0.035, 0.12))
        b.cone(gold, V((0.29, 0.4 * s, 0.86)), V((0.29, 0.47 * s, 0.86)), 0.04, verts=8)
    head = V((0.76, 0, 0.94))
    b.blob(fur, head, (0.18, 0.17, 0.16))
    P.strand(b, hi, [head + V((0.1, 0, -0.03)), head + V((0.25, 0, -0.07))], [0.105, 0.075], tip=False)
    b.blob(dark, head + V((0.315, 0, -0.045)), (0.03, 0.045, 0.032))
    for s in (-1, 1):
        b.blob(fur, head + V((-0.05, 0.15 * s, 0.13)), (0.04, 0.06, 0.06))
        b.blob(dark, head + V((0.15, 0.08 * s, 0.04)), (0.016, 0.02, 0.018))
    P.strand(b, steel, [head + V((-0.12, 0, 0.15)), head + V((0.03, 0, 0.165)), head + V((0.15, 0, 0.09)), head + V((0.24, 0, 0.03))], [0.1, 0.095, 0.065, 0.04], tip=False)   # a chamfron
    b.cone(gold, head + V((0.07, 0, 0.2)), head + V((0.13, 0, 0.36)), 0.035, verts=8)
    caparison(-0.72, 0.12, 1.2, 0.36, 0.42, bulge=0.06)
    for x in (-0.6, -0.3, 0.0):
        P.strand(b, steel_dark, [V((x, 0.36 * math.sin(a), 1.215 - 0.2 * (1 - math.cos(a)))) for a in [k / 6 * math.pi - math.pi / 2 for k in range(7)]], [0.03] * 7, tip=False)


def elephant():
    """The Castle-beast: a small keep that goes where it's told, more or less."""
    skin, low = M("eleph", (0.27, 0.26, 0.27), rough=0.95), M("eleph_low", (0.4, 0.35, 0.33), rough=0.95)
    P.strand(b, skin, [V((-0.5, 0, 0.86)), V((-0.2, 0, 0.93)), V((0.15, 0, 0.92)), V((0.36, 0, 0.94))], [0.3, 0.36, 0.35, 0.27], tip=False)
    for s in (-1, 1):
        for x, k in ((0.28, 0.06), (-0.46, -0.05)):
            P.strand(b, skin, [V((x, 0.19 * s, 0.75)), V((x + k * s, 0.21 * s, 0.4)), V((x + k * 1.4 * s, 0.21 * s, 0.05))], [0.16, 0.125, 0.135], tip=False)
            for t in range(4):
                b.blob(low, V((x + k * 1.4 * s + 0.115, 0.21 * s + (t - 1.5) * 0.06, 0.035)), (0.028, 0.03, 0.035))
            b.ring(gold, V((x + k * 1.2 * s, 0.21 * s, 0.2)), 0.135, 0.022, axis="Z")
    head = V((0.66, 0, 1.06))
    b.blob(skin, head, (0.2, 0.2, 0.22))
    P.strand(b, skin, [head + V((0.12, 0, -0.03)), head + V((0.24, 0, -0.22)), head + V((0.26, 0.02, -0.48)), head + V((0.3, 0.04, -0.72)), head + V((0.42, 0.05, -0.8)), head + V((0.5, 0.05, -0.7))], [0.12, 0.095, 0.075, 0.058, 0.046, 0.036], tip=False)
    for s in (-1, 1):
        P.strand(b, fang, [head + V((0.13, 0.1 * s, -0.16)), head + V((0.28, 0.17 * s, -0.3)), head + V((0.46, 0.19 * s, -0.28)), head + V((0.58, 0.15 * s, -0.16))], [0.045, 0.042, 0.034])
        b.rod(steel, head + V((0.4, 0.183 * s, -0.29)), head + V((0.47, 0.19 * s, -0.27)), 0.045, verts=10)
        vs = [head + V((0.02, 0.17 * s, 0.1))] + [head + V((-0.04 - 0.16 * math.sin(a) * (0.6 + 0.4 * math.cos(a)), (0.2 + 0.27 * math.sin(a)) * s, 0.12 - 0.2 * (1 - math.cos(a)))) for a in [k / 9 * math.pi for k in range(10)]] + [head + V((0.0, 0.17 * s, -0.16))]
        P.sheet(b, skin, vs, [[0, k, k + 1] for k in range(1, len(vs) - 1)])
        b.blob(dark, head + V((0.15, 0.125 * s, 0.03)), (0.018, 0.02, 0.02))
    P.strand(b, steel, [head + V((-0.05, 0, 0.21)), head + V((0.12, 0, 0.17)), head + V((0.2, 0, 0.02))], [0.12, 0.11, 0.07], tip=False)
    b.blob(gold, head + V((0.21, 0, 0.12)), (0.03, 0.05, 0.05))
    P.strand(b, skin, [V((-0.79, 0, 0.95)), V((-0.9, 0.02, 0.7)), V((-0.9, 0.04, 0.5))], [0.03, 0.022, 0.018], tip=False)
    caparison(-0.72, 0.3, 1.29, 0.39, 0.45, bulge=0.05)
    base, top = 1.3, 1.62                                                    # the keep on its back
    b.box(wood, (-0.2, 0, base + 0.02), (0.62, 0.56, 0.06), bevel=0.01)
    for s in (-1, 1):
        b.box(wood, (-0.2, 0.27 * s, base + 0.17), (0.62, 0.04, 0.27), bevel=0.01)
        b.box(wood, (-0.2 + 0.3 * s, 0, base + 0.17), (0.04, 0.56, 0.27), bevel=0.01)
        for k in range(4):
            b.box(wood, (-0.44 + 0.16 * k, 0.27 * s, base + 0.34), (0.085, 0.045, 0.1), bevel=0.008)
        for y in (-0.18, 0.0, 0.18):
            b.box(wood, (-0.2 + 0.3 * s, y, base + 0.34), (0.045, 0.085, 0.1), bevel=0.008)
        b.box(team, (-0.2, 0.298 * s, base + 0.15), (0.2, 0.012, 0.2), bevel=0.0)
    b.rod(wood, (-0.45, 0, base), (-0.45, 0, base + 0.85), 0.02, verts=8)
    cloth([[V((-0.45 - 0.09 * k, 0.03 * math.sin(k * 1.4 + r), base + 0.83 - 0.1 * r)) for k in range(5)] for r in range(3)])
    for y in (-0.13, 0.13):                                                  # two men with bows
        b.blob(team, (-0.1, y, base + 0.33), (0.07, 0.075, 0.13))
        b.blob(M("face", (0.7, 0.45, 0.3), rough=0.7), (-0.08, y, base + 0.52), (0.055, 0.055, 0.06))
        b.blob(steel, (-0.09, y, base + 0.55), (0.065, 0.065, 0.055))
        P.strand(b, wood, [V((0.08, y + 0.02, base + 0.6)), V((0.13, y + 0.02, base + 0.42)), V((0.08, y + 0.02, base + 0.24))], [0.012, 0.016, 0.012], tip=False)


for name, make in (("concept_lion", lion), ("concept_bear", bear), ("concept_elephant", elephant)):
    with b.rebuild("all"):
        make()
    P.render(b, name)
print("DONE")
