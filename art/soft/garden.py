"""The White Hart's garden, and his Wildwood (hart.gd, garden.gd draw them).

    garden.png   16 things that grow, 64 px each, in a row of 8 and another: flowers (0 to 9), then ferns and moss (10 to 15)
    thicket.png  a clump of bramble coming up, 128 px: 4 clumps (rows), 6 stages of each (columns)
Both with a _team sheet beside them, for what's in the player's colour.

    python3 art/soft/garden.py
"""
import math
import os
import random
import sys
import types

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, "..", "blender")]
import render as R  # noqa: E402
sys.modules["mathutils"] = types.SimpleNamespace(Vector=R.Vector, Euler=R.Euler)
sys.modules["common"] = types.SimpleNamespace(material=R.Material, Builder=R.Builder)
import faedrel as F  # noqa: E402
import people as P  # noqa: E402

OUT = os.path.join(HERE, "..", "..", "assets", "units")
V = R.Vector
m = F.Mats()
mat = lambda n, c, **k: R.Material(n, c, rough=0.7, **k)
MOON, ROSE, GOLD, VIOLET = mat("moon", (0.62, 0.68, 0.82)), mat("rose", (0.7, 0.3, 0.46)), mat("gold", (0.8, 0.52, 0.12)), mat("violet", (0.36, 0.2, 0.62))
TEAM, TEAM_LOW = R.Material("t", (1, 1, 1), team=True), R.Material("tl", (1, 1, 1), team=True)
TEAM_LOW.rgb = (0.3, 0.3, 0.3)
GREEN = [mat("g%d" % k, c) for k, c in enumerate(((0.02, 0.07, 0.015), (0.04, 0.13, 0.025), (0.08, 0.2, 0.04)))]


def flower(b, at, r, petal, heart, n, rng, tall=0.25, open_=0.55, rows=2):
    """A stem, a couple of leaves, and petals that are widest in the middle and drawn out to a point."""
    at = V(at)
    top = at + V((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), tall))
    P.strand(b, GREEN[1], [at, at.lerp(top, 0.5) + V((0.03, 0, 0)), top], [0.022, 0.02, 0.018], tip=False)
    for k in range(3):
        a = rng.uniform(0, math.tau)
        F.blade(b, GREEN[k], at + V((0, 0, 0.02)), (math.cos(a), math.sin(a), 0.5), r * rng.uniform(0.9, 1.3), r * 0.26)
    for row in range(rows):
        for k in range(n):
            a = (k + 0.5 * row) / n * math.tau + rng.uniform(-0.1, 0.1)
            F.blade(b, petal, top + V((0, 0, 0.03 * row)), (math.cos(a), math.sin(a), open_ * (0.7 + 0.9 * row)), r * (1.0 - 0.3 * row) * rng.uniform(0.92, 1.08), r * 0.3, face=(0, 0, 1), curl=0.2)
    b.blob(heart, top + V((0, 0, 0.05)), (r * 0.17,) * 3)


def fern(b, rng, moss):
    if moss:
        for k in range(16):
            a, d = rng.uniform(0, math.tau), 0.5 * math.sqrt(rng.random())
            s = rng.uniform(0.1, 0.2)
            b.blob(m.moss_light if k % 3 else GREEN[1], (d * math.cos(a), d * math.sin(a), 0.0), (s, s, s * 0.45))
        for k in range(4):
            a, d = rng.uniform(0, math.tau), rng.uniform(0.1, 0.4)
            b.blob(m.glow, (d * math.cos(a), d * math.sin(a), 0.12), (0.022,) * 3)
        return
    for k in range(7):
        a = k / 7 * math.tau + rng.uniform(-0.3, 0.3)
        long = rng.uniform(0.45, 0.65)
        for q in range(1, 7):
            f = q / 7
            p = V((math.cos(a) * long * f, math.sin(a) * long * f, 0.34 * math.sin(f * 2.4)))
            for s in (-1, 1):
                F.blade(b, GREEN[(k + q) % 3], p, (math.cos(a) * 0.5 - s * math.sin(a), math.sin(a) * 0.5 + s * math.cos(a), 0.15), 0.24 * (1.05 - f), 0.05, face=(0, 0, 1))


def thicket(b, rng, grown):
    """Roots over and under each other, waist high, thorned and in leaf."""
    for k in range(11):
        a = rng.uniform(0, math.tau)
        x, y = rng.uniform(-0.5, 0.5), rng.uniform(-0.42, 0.42)
        lean, high = rng.uniform(0.35, 0.85), rng.uniform(0.75, 1.25) * grown
        pts = [V((x + math.cos(a) * lean * f * grown, y + math.sin(a) * lean * f * 0.8 * grown, high * math.sin(f * 2.5))) for f in (0, 0.22, 0.45, 0.7, 1.0)]
        r = rng.uniform(0.06, 0.095) * (0.5 + 0.5 * grown)
        P.strand(b, m.bark if k % 3 else m.bark_light, pts, [r, r * 0.9, r * 0.75, r * 0.5])
        for q in range(1, 5):
            for _ in range(3):
                d = (rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0.0, 1.0))
                kind = rng.random()
                if grown > 0.35:
                    F.blade(b, TEAM if kind < 0.3 else (TEAM_LOW if kind < 0.45 else GREEN[rng.randrange(3)]), pts[q], d, rng.uniform(0.24, 0.36) * grown, 0.095 * grown)
        if grown > 0.85 and k % 2 == 0:
            c = pts[2]
            for q in range(5):
                t = q * math.tau / 5
                F.blade(b, MOON, c, (math.cos(t), math.sin(t), 0.6), 0.15, 0.06, face=(0, 0, 1))
            b.blob(m.glow, c + V((0, 0, 0.03)), (0.03,) * 3)


def picture(make, px, span, look):
    b = R.Builder("x")
    make(b)
    R.stage.update(look=look, scale=span)
    c, share = R.shoot(b, px)
    t = c.copy()
    t[..., 3] *= share
    return c, t


def sheet(name, cells, px, cols):
    rows = (len(cells) + cols - 1) // cols
    out = [np.zeros((rows * px, cols * px, 4)) for _ in range(2)]
    for k, cell in enumerate(cells):
        at = (slice(k // cols * px, (k // cols + 1) * px), slice(k % cols * px, (k % cols + 1) * px))
        for o, c in zip(out, cell):
            o[at] = c
    for o, suffix in zip(out, ("", "_team")):
        Image.fromarray((o * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + suffix + ".png"))


if __name__ == "__main__":
    KINDS = [(MOON, m.amber, 6), (TEAM, m.amber, 6), (MOON, m.glow, 8), (ROSE, m.amber, 5), (TEAM, MOON, 7), (VIOLET, m.amber, 6), (MOON, GOLD, 5), (GOLD, TEAM_LOW, 7), (TEAM, GOLD, 5), (ROSE, MOON, 7)]
    cells = []
    for k, (petal, heart, n) in enumerate(KINDS):
        def grow(b, k=k, petal=petal, heart=heart, n=n):
            rng = random.Random(k)
            flower(b, (0, 0, 0), 0.4, petal, heart, n, rng)
            if k % 2 == 0:                                                     # a smaller one beside it
                flower(b, (0.34, -0.26, 0), 0.22, petal, heart, 5, rng, tall=0.12, rows=1)
        cells.append(picture(grow, 64, 1.35, (0, 0, 0.15)))
    for k in range(6):
        cells.append(picture(lambda b, k=k: fern(b, random.Random(40 + k), k % 2 == 1), 64, 1.45, (0, 0, 0.12)))
    sheet("garden", cells, 64, 8)
    sheet("thicket", [picture(lambda b, k=k, g=g: thicket(b, random.Random(80 + k), g), 128, 3.1, (0, 0, 0.42)) for k in range(4) for g in (0.18, 0.42, 0.68, 0.88, 1.06, 1.0)], 128, 6)
