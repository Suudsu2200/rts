"""What the White Hart brings with him: the blossom on an Elder Ancient that's calling him (blossom.gd draws it), and
his Wildwood (hart.gd).

    assets/units/blossom.png      8 sprays of blossom, 64 px each, seen from the front
    assets/units/thicket.png      a clump of bramble coming up, 128 px: 4 clumps (rows), 6 stages of each (columns), and
                                  thicket_team.png for what's in the player's colour
    assets/buildings/ancient_boughs.gd    where on the tree there's room for a spray: the grass at its foot, its roots and arms, its
                                  crown

    python3 art/soft/blossom.py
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
MOON, BLUSH, ROSE, GOLD, VIOLET, CORAL, SKY = mat("moon", (0.7, 0.72, 0.82)), mat("blush", (0.74, 0.46, 0.58)), mat("rose", (0.6, 0.22, 0.38)), mat("gold", (0.8, 0.52, 0.12)), mat("violet", (0.3, 0.16, 0.6)), mat("coral", (0.75, 0.2, 0.09)), mat("sky", (0.2, 0.42, 0.75))
TEAM, TEAM_LOW = R.Material("t", (1, 1, 1), team=True), R.Material("tl", (1, 1, 1), team=True)
TEAM_LOW.rgb = (0.3, 0.3, 0.3)
GREEN = [mat("g%d" % k, c) for k, c in enumerate(((0.02, 0.07, 0.015), (0.04, 0.13, 0.025), (0.08, 0.2, 0.04)))]


def spray(b, k):
    """Three or four open flowers and a bud or two, on a twig."""
    rng = random.Random(k)
    petal, low, heart = ((MOON, MOON, GOLD), (BLUSH, ROSE, GOLD), (GOLD, CORAL, MOON), (VIOLET, BLUSH, GOLD), (CORAL, GOLD, MOON), (SKY, MOON, GOLD), (ROSE, BLUSH, GOLD), (MOON, VIOLET, m.glow))[k]
    for q in range(4 if k % 2 else 3):
        a = q * 2.1 + k
        r = 0.0 if q == 0 else 0.36
        size = 0.42 if q == 0 else rng.uniform(0.24, 0.32)
        at = V((r * math.cos(a), r * math.sin(a), 0.1 if q == 0 else 0.0))
        for row in range(2):
            for i in range(5):
                t = (i + 0.5 * row) / 5 * math.tau + a
                F.blade(b, low if row == 0 and q else petal, at + V((0, 0, 0.03 * row)), (math.cos(t), math.sin(t), 0.35 + 0.5 * row), size * (1.0 - 0.3 * row), size * 0.36, face=(0, 0, 1), curl=0.2)
        b.blob(heart, at + V((0, 0, 0.07)), (size * 0.16,) * 3)
    for q in range(2):
        a = rng.uniform(0, math.tau)
        F.blade(b, GREEN[2], (0, 0, -0.03), (math.cos(a), math.sin(a), 0.1), 0.6, 0.12, face=(0, 0, 1))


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


def sheet(name, cells, px, cols, team=True):
    rows = (len(cells) + cols - 1) // cols
    out = [np.zeros((rows * px, cols * px, 4)) for _ in range(2)]
    for k, cell in enumerate(cells):
        at = (slice(k // cols * px, (k // cols + 1) * px), slice(k % cols * px, (k % cols + 1) * px))
        for o, c in zip(out, cell):
            o[at] = c
    for o, suffix in list(zip(out, ("", "_team")))[:2 if team else 1]:
        Image.fromarray((o * 255 + 0.5).clip(0, 255).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + suffix + ".png"))


def boughs():
    """Goes over the tree's own picture for bark and leaves, and spaces the sprays out over them."""
    where = os.path.join(HERE, "..", "..", "assets", "buildings")
    whole, team = (np.array(Image.open(os.path.join(where, n + ".png")).convert("RGBA")).astype(float) for n in ("ancient", "ancient_team"))
    y, x = np.mgrid[:whole.shape[0], :whole.shape[1]]
    crown = (team[..., 3] > 120) & (y < 190)
    r, g, bl = whole[..., 0], whole[..., 1], whole[..., 2]
    bark = (whole[..., 3] > 250) & (r > g * 1.08) & (g >= bl) & (r < 125) & (y > 150) & (y < 300)
    bark &= ~((abs(x - 131) < 52) & (y > 190))                                  # (not on his face)
    rng = np.random.default_rng(5)
    out = []
    for mask, gap in ((bark, 42.0), (crown, 37.0)):
        ys, xs = np.nonzero(mask)
        kept = []
        for i in rng.permutation(len(ys)):
            if all((xs[i] - px) ** 2 + (ys[i] - py) ** 2 > gap * gap for px, py in kept):
                kept.append((int(xs[i]), int(ys[i])))
        out.append(sorted(kept, key=lambda p: -p[1]))
    foot = []                                                                  # round the front of it, off the path
    for i in range(15):
        a, far = math.radians(4 + 172 * i / 14), (1.0, 0.8)[i % 2]
        x, y = 131 + 116 * far * math.cos(a) + rng.uniform(-5, 5), 252 + 84 * far * math.sin(a) + rng.uniform(-4, 4)
        if abs(x - 131) > 24:
            foot.append((int(x), int(y)))
    out.insert(0, [foot[i] for i in rng.permutation(len(foot))])
    with open(os.path.join(where, "ancient_boughs.gd"), "w") as f:
        f.write("extends RefCounted\n## Where blossom comes out on an Elder Ancient, in px on its sprite, in the order it does (written by art/soft/blossom.py).\n\n")
        for name, pts in zip(("FOOT", "BARK", "CROWN"), out):
            f.write("const %s := [%s]\n" % (name, ", ".join("Vector2(%d, %d)" % p for p in pts)))
    print([len(q) for q in out])


if __name__ == "__main__":
    boughs()
    sheet("blossom", [picture(lambda b, k=k: spray(b, k), 64, 1.5, (0, 0, 0.05)) for k in range(8)], 64, 8, team=False)
    sheet("thicket", [picture(lambda b, k=k, g=g: thicket(b, random.Random(80 + k), g), 128, 3.1, (0, 0, 0.42)) for k in range(4) for g in (0.18, 0.42, 0.68, 0.88, 1.06, 1.0)], 128, 6)
