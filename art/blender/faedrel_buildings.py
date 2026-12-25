"""The Faedrel's buildings (docs/faedrel.md), rendered like the Human ones in buildings.py (whose
stage, passes, cropping and anchor bookkeeping this reuses) but grown, not built: organic,
asymmetric shapes of trunk, root, cap and old stone on pads of glowing moss.

  grove       the Heartgrove: a vast twisted tree on gripping roots, its crown tier on tier of
              team-coloured leaves hung with spore lanterns; a lit hall under a carved arch in
              its foot, a stair winding up past lit windows; a moon pool, rune stones,
              toadstools and ferns in the glade round it
  lantern     the Spore Lantern: a clump of tall glowcaps, the biggest with a team cap and a bulb
              of glowing spores hanging under it, toadstools round its foot
  hollow      the Wildwood Hollow: a mossy earth mound with a den mouth under a great arch of two
              twisted roots, team leaf banners hanging from it, a young tree on top, claw-marked
              stones and glowing mushrooms
  thornspire  the Thorn Spire: thick thorny vines spiralling up round each other to a glowing
              seed pod, team leaves at their foot
  moonwell    the Moonwell: a ring of runed standing stones round a pool of glowing moonlit water,
              a weeping tree with team leaves bowed over it, moonflowers
  enchanted   the Enchanted Grove: a ring of slender silver-barked trees arching in over a fairy
              ring of glowing flowers round an old rune stone, their crowns meeting in a bower of
              team leaves, lights hanging from the boughs, two twisted trunks making a gateway at
              its front and a rack of leaf-bladed spears
  ancient     the Elder Ancient: a vast, squat, ancient oak with a sleeping face in its bark,
              great root-arms resting on the ground, a crown of gnarled branches tipped with team
              leaves and glowing spore pods

Growth stages <name>_build0..2 replace the Human scaffolding: the building rises (cut off at the
same heights as Human walls) inside a cocoon of curling roots with glowing spores, from a seed
pod split open in the moss.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/faedrel_buildings.py [-- grove lantern ...]
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import buildings as B  # noqa: E402
import faedrel as F  # noqa: E402

footprint = B.footprint


class Mats(F.Mats):
    def __init__(self):
        super().__init__()
        self.moss_pad = B.rough_surface("moss_pad", (0.012, 0.03, 0.01), (0.05, 0.11, 0.025), scale=6.0, bump=0.5)
        self.earth = B.rough_surface("earth", (0.03, 0.02, 0.012), (0.09, 0.06, 0.035), scale=5.0, bump=0.6)
        self.rock = B.rough_surface("rock", (0.05, 0.05, 0.048), (0.17, 0.16, 0.145), scale=4.0, bump=0.9, voronoi=True)
        self.old_stone = B.rough_surface("old_stone", (0.05, 0.055, 0.05), (0.16, 0.17, 0.15), scale=3.0, bump=0.7, voronoi=True)
        self.bark_tex = B.rough_surface("bark_tex", (0.025, 0.015, 0.008), (0.09, 0.055, 0.03), scale=12.0, bump=0.9)
        self.water = C.material("moon_water", (0.35, 0.7, 1.0), rough=0.05, emit=1.0)
        self.pool = C.material("moon_pool", (0.12, 0.45, 0.8), rough=0.05, emit=0.75)
        self.water_deep = C.material("moon_water_deep", (0.05, 0.2, 0.45), rough=0.05, emit=0.6)
        self.flower = C.material("moonflower", (0.85, 0.9, 1.0), rough=0.5, emit=0.6)
        self.team_leaf_low = B.rough_surface("team_leaf_low", (0.1, 0.1, 0.1), (0.24, 0.24, 0.24), scale=7.0, bump=0.8, team=True)
        self.team_leaf = B.rough_surface("team_leaf_mid", (0.24, 0.24, 0.24), (0.5, 0.5, 0.5), scale=7.0, bump=0.8, team=True)
        self.team_leaf_hi = B.rough_surface("team_leaf_hi", (0.46, 0.46, 0.46), (0.8, 0.8, 0.8), scale=7.0, bump=0.8, team=True)
        self.team_cap = B.rough_surface("team_cap", (0.4, 0.4, 0.4), (0.7, 0.7, 0.7), scale=5.0, bump=0.3, team=True)
        self.leaf_low = B.rough_surface("leaf_low", (0.008, 0.025, 0.006), (0.025, 0.07, 0.015), scale=7.0, bump=0.8)
        self.leaf_mid = B.rough_surface("leaf_mid", (0.02, 0.06, 0.012), (0.06, 0.15, 0.03), scale=7.0, bump=0.8)
        self.leaf_hi = B.rough_surface("leaf_hi", (0.05, 0.13, 0.025), (0.13, 0.28, 0.05), scale=7.0, bump=0.8)
        self.petal_low = B.rough_surface("petal_low", (0.32, 0.05, 0.13), (0.5, 0.11, 0.24), scale=6.0, bump=0.3)
        self.petal = B.rough_surface("petal_mid", (0.55, 0.15, 0.3), (0.75, 0.3, 0.46), scale=6.0, bump=0.3)
        self.petal_hi = B.rough_surface("petal_hi", (0.75, 0.42, 0.55), (0.92, 0.68, 0.76), scale=6.0, bump=0.3)
        self.violet_dim = C.material("veil_violet", (0.2, 0.13, 0.5), rough=0.3, emit=0.5)
        self.lamp = C.material("hearth_light", (1.0, 0.72, 0.3), rough=0.3, emit=1.7)
        self.dark = C.material("den_dark", (0.004, 0.004, 0.003), rough=1.0)
        self.birch = B.rough_surface("silver_bark", (0.32, 0.33, 0.31), (0.62, 0.63, 0.6), scale=9.0, bump=0.5)
        self.birch_mark = C.material("birch_mark", (0.03, 0.03, 0.03), rough=0.9)


def glowcaps(b, m, center, n, seed, spread=0.5, size=0.12):
    """A scatter of little glowing toadstools."""
    rng = random.Random(seed)
    c = Vector(center)
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.1, 1.0) * spread
        s = size * rng.uniform(0.6, 1.3)
        F.mushroom(b, m.glow_dim if rng.random() < 0.6 else m.glow, m.cream, c + Vector((math.cos(a) * d, math.sin(a) * d, 0)),
                   s * 1.5, s, tilt=(rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2)))


def trunk(b, mat, base, top, r0, r1, bend=(0, 0, 0), n=5):
    pts = F.curve(base, top, bend, n=n)
    F.root(b, mat, pts, r0, r1, verts=20)
    return pts


def buttress_roots(b, m, center, r, count, reach, seed, z_top=0.9, thick=0.3):
    rng = random.Random(seed)
    c = Vector(center)
    for k in range(count):
        a = k / count * math.tau + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        top = c + d * r * 0.8 + Vector((0, 0, z_top))
        foot = c + d * (r + reach * rng.uniform(0.8, 1.15)) + Vector((0, 0, -0.05))
        F.root(b, m.bark_tex, F.curve(top, foot, (0, 0, 0.3), n=4), thick, thick * 0.25, verts=12)


# ---------------------------------------------------------------- the buildings
# Each builds the model into b and its ground pad into g and returns (rects, rising) as in
# buildings.py: rects is where the growth cocoon of roots goes, rising the parts that grow.

def foliage(b, mats, center, radii, seed, leaves=60, size=0.2):
    """A mass of leaves: a lumpy heart, and leaves all over it lying like shingles, each a pointed
    blade. mats runs from the shaded underside to the sunlit top."""
    rng = random.Random(seed)
    c = Vector(center)
    b.blob(mats[1], c, tuple(r * 0.86 for r in radii))
    for k in range(leaves):
        h = 1.0 - 1.55 * (k + 0.5) / leaves
        a = k * 2.39996 + rng.uniform(-0.25, 0.25)
        q = math.sqrt(max(1.0 - h * h, 0.0))
        n = Vector((q * math.cos(a), q * math.sin(a), h))
        p = c + Vector((n.x * radii[0], n.y * radii[1], n.z * radii[2])) * rng.uniform(0.86, 1.0)
        droop = (Vector((n.x, n.y, 0)) * 0.9 + n * 0.35 + Vector((rng.uniform(-0.35, 0.35), rng.uniform(-0.35, 0.35), -0.55))).normalized()
        long = size * rng.uniform(0.8, 1.35)
        tone = mats[min(max(int((h + 0.55) / 1.55 * len(mats) + rng.uniform(-0.7, 0.7)), 0), len(mats) - 1)]
        b.blob(tone, p + droop * long * 0.3, (long * 0.62, long * 0.4, long * 0.17), rot=(0.0, math.asin(max(-1.0, min(1.0, -droop.z))), math.atan2(droop.y, droop.x)))


def team_tones(m):
    return [m.team_leaf_low, m.team_leaf_low, m.team_leaf, m.team_leaf, m.team_leaf_hi]


def green_tones(m):
    return [m.leaf_low, m.leaf_low, m.leaf_mid, m.leaf_hi]


def bough(b, m, center, r, seed, leaves=46, size=0.22, sprigs=2, tones=None):
    """One mass of a crown: team-coloured leaves with a sprig or two of green showing among them."""
    c = Vector(center)
    foliage(b, tones or team_tones(m), c, (r, r * 0.95, r * 0.62), seed=seed, leaves=leaves, size=size)
    for q in range(sprigs):
        a = seed * 1.7 + q * math.tau / max(sprigs, 1)
        k = max(r * 0.36, 0.14)
        foliage(b, green_tones(m), c + Vector((math.cos(a) * r * 0.85, math.sin(a) * r * 0.75, -0.06 * r)), (k, k, k * 0.66),
                seed=seed * 3 + q, leaves=14, size=size * 0.75)


def old_stone(b, m, x, y, h, w, lean, mark):
    """A rough standing stone with one mark glowing in the face of it, cut in curves and dots."""
    def on(u, v, out=0.0):                                   # on its face: u across, v up from the ground
        return Vector((x + lean[0] * v + u, y + lean[1] * v - w * 0.36 - out - 0.03 * (1 - v / h), v))
    b.box(m.old_stone, (x + lean[0] * h * 0.3, y + lean[1] * h * 0.3, h * 0.3), (w * 1.16, w * 0.74, h * 0.62), bevel=0.07, rot=(-lean[1], lean[0], 0.0))
    b.box(m.old_stone, (x + lean[0] * h * 0.7, y + lean[1] * h * 0.7, h * 0.7), (w * 0.94, w * 0.66, h * 0.62), bevel=0.08, rot=(-lean[1], lean[0], 0.06))
    c = h * 0.6
    k = w * 0.34

    def stroke(pts, r=0.024):
        q = [on(u * k, c + v * k, 0.012) for u, v in pts]
        for a, z in zip(q, q[1:]):
            b.rod(m.rune, a, z, r, verts=6)
            b.blob(m.rune, z, (r, r, r))
        b.blob(m.rune, q[0], (r, r, r))
    arc = lambda cx, cy, rad, a0, a1, n=9: [(cx + rad * math.cos(a0 + (a1 - a0) * i / n), cy + rad * math.sin(a0 + (a1 - a0) * i / n)) for i in range(n + 1)]   # noqa: E731
    if mark == "moon":                                       # a crescent, three drops falling from it
        for u, v in arc(0.1, 0.75, 0.8, 0.95, 5.35, 14):      # fat in the middle, thin at the horns
            fat = 0.018 + 0.034 * max(0.0, math.sin((math.atan2(v - 0.75, u - 0.1) % math.tau - 0.95) / 4.4 * math.pi))
            b.blob(m.rune, on(u * k, c + v * k, 0.012), (fat, 0.02, fat))
        for i in range(3):
            b.blob(m.rune, on(0, c - (0.75 + 0.55 * i) * k, 0.012), (0.032 - 0.006 * i,) * 3)
    elif mark == "spiral":                                   # water going round
        stroke([((0.12 + 0.062 * i) * math.cos(i * 0.52), (0.12 + 0.062 * i) * math.sin(i * 0.52)) for i in range(20)])
    else:                                                    # an eye, half shut
        stroke(arc(0, -0.75, 1.25, 0.65, 2.5, 8))
        stroke(arc(0, 0.75, 1.25, 3.8, 5.63, 8))
        b.blob(m.rune, on(0, c, 0.02), (0.045, 0.03, 0.045))


def tussocks(b, m, center, radii, count, seed, size=0.2, lift=0.0, skip=None):
    """Tufts of long grass scattered over a mound (or flat ground, with radii z 0)."""
    rng = random.Random(seed)
    c = Vector(center)
    tones = green_tones(m)
    for k in range(count):
        f = math.sqrt((k + 0.5) / count) * 0.96
        a = k * 2.39996
        p = c + Vector((math.cos(a) * f * radii[0], math.sin(a) * f * radii[1], math.sqrt(1.0 - f * f) * radii[2] + lift))
        if skip and skip(p):
            continue
        for _ in range(4):
            d = Vector((rng.uniform(-0.8, 0.8), rng.uniform(-0.9, 0.5), 0.75)).normalized()
            long = size * rng.uniform(0.7, 1.3)
            b.cone(tones[min(int(rng.random() * 3) + 1, 3)], p - d * 0.04, p + d * long, long * 0.16, verts=5)


def fern(b, m, x, y, z=0.04, size=0.32, seed=0, n=8):
    """A fern: fronds arching out of one crown, each with its tip curled over."""
    rng = random.Random(seed)
    for q in range(n):
        a = q / n * math.tau + rng.uniform(-0.25, 0.25)
        d = Vector((math.cos(a), math.sin(a) * 0.95, 0))
        k = size * rng.uniform(0.8, 1.2)
        mid, tip = Vector((x, y, z + 0.62 * k)) + d * k * 0.55, Vector((x, y, z + 0.4 * k)) + d * k * 1.1
        tone = (m.leaf_mid, m.leaf_hi, m.leaf_hi)[q % 3]
        b.cone(tone, (x, y, z), mid, 0.03 * k / 0.3, verts=6, radius2=0.075 * k / 0.3)
        b.cone(tone, mid, tip, 0.075 * k / 0.3, verts=6)


def blossom(b, m, x, y, z, size=0.09, mat=None, heart=None, n=5, stem=True):
    """A flower on its stem, petals open to the sky."""
    if stem:
        b.rod(m.leaf_mid, (x, y, 0.02), (x, y, z), 0.014, verts=5)
    for q in range(n):
        a = q / n * math.tau + x * 7
        b.blob(mat or m.flower, (x + 0.75 * size * math.cos(a), y + 0.75 * size * math.sin(a), z), (size * 0.62, size * 0.4, size * 0.2), rot=(0, -0.35, a))
    b.blob(heart or m.amber, (x, y, z + 0.02), (size * 0.36,) * 3)


def flagstones(b, m, pts, seed, size=0.24):
    """A path of worn stones sunk in the moss."""
    rng = random.Random(seed)
    for k, (x, y) in enumerate(pts):
        w = size * rng.uniform(0.85, 1.2)
        b.blob(m.old_stone, (x + rng.uniform(-0.05, 0.05), y, 0.05), (w, w * rng.uniform(0.62, 0.8), 0.055), rot=(0, 0, rng.uniform(-0.6, 0.6)))


def glade(b, m, W, D, seed, clear, ferns=9, flowers=9, fallen=8):
    """Everything that grows round a Faedrel building: ferns at the edges, flowers between them, long
    grass, and leaves the trees have dropped. clear(x, y) says where nothing may stand."""
    rng = random.Random(seed)
    done = 0
    for k in range(400):
        x, y = rng.uniform(-0.45, 0.45) * W, rng.uniform(-0.45, 0.45) * D
        if clear(x, y):
            continue
        edge = max(abs(x) / (0.45 * W), abs(y) / (0.45 * D))
        if done < ferns:
            if edge > 0.72:
                fern(b, m, x, y, size=rng.uniform(0.24, 0.38), seed=seed + k)
                done += 1
        elif done < ferns + flowers:
            blossom(b, m, x, y, rng.uniform(0.14, 0.26), rng.uniform(0.07, 0.1), (m.flower, m.violet, m.flower, m.amber)[k % 4], m.amber if k % 4 != 3 else m.cream)
            done += 1
        elif done < ferns + flowers + fallen:
            b.blob(m.team_leaf_hi if k % 3 else m.team_leaf, (x, y, 0.07), (0.13, 0.08, 0.03), rot=(0, 0, k))
            done += 1
        else:
            break
    tussocks(b, m, (0, 0, 0.05), (0.46 * W, 0.46 * D, 0.0), int(6.5 * W * D / 2), seed=seed, size=0.19, skip=lambda p: clear(p.x, p.y))


def lantern(b, m, at, tone, size=0.13):
    """A spore lantern: a glowing seed in a cage of twig under a leaf."""
    at = Vector(at)
    b.blob(tone, at, (size * 0.72, size * 0.72, size))
    for q in range(4):
        a = q * math.pi / 2 + 0.4
        d = Vector((math.cos(a), math.sin(a), 0)) * size
        F.root(b, m.bark_light, [at + Vector((0, 0, size * 1.25)), at + d + Vector((0, 0, size * 0.35)), at + d * 0.9 - Vector((0, 0, size * 0.55)), at - Vector((0, 0, size * 1.15))], 0.016, 0.014, verts=5)
    b.cone(m.leaf_hi, at + Vector((0, 0, size * 0.95)), at + Vector((0, 0, size * 1.6)), size * 0.85, verts=8)


def wolf_head(b, m, at, size=1.0):
    """A dire wolf's head looking out at us."""
    at = Vector(at)

    def on(x, y, z):
        return at + Vector((x, y, z)) * size
    k = size
    b.blob(m.fur, on(0, 0.3, 0.0), (0.4 * k, 0.4 * k, 0.36 * k))                         # the ruff
    for q in range(11):
        a = math.pi * (-0.15 + 1.3 * q / 10)
        b.cone(m.fur_dark if q % 2 else m.fur, on(0.24 * math.cos(a), 0.12, 0.24 * math.sin(a)), on(0.5 * math.cos(a), 0.2, 0.46 * math.sin(a)), 0.11 * k, verts=7)
    b.blob(m.fur, on(0, 0, 0.05), (0.25 * k, 0.25 * k, 0.22 * k))
    b.blob(m.fur_light, on(0, -0.24, -0.06), (0.115 * k, 0.25 * k, 0.1 * k))             # muzzle
    b.blob(m.dark, on(0, -0.47, -0.02), (0.055 * k, 0.04 * k, 0.04 * k))
    for e in (-1, 1):
        b.blob(m.fur_light, on(0.15 * e, -0.08, -0.05), (0.1 * k, 0.14 * k, 0.1 * k))
        b.blob(m.glow, on(0.1 * e, -0.21, 0.1), (0.042 * k, 0.03 * k, 0.03 * k))
        b.cone(m.fur_dark, on(0.15 * e, 0.03, 0.18), on(0.21 * e, 0.07, 0.48), 0.095 * k, verts=7)
        b.cone(m.cream, on(0.06 * e, -0.4, -0.1), on(0.065 * e, -0.41, -0.22), 0.02 * k, verts=5)


def stone_wolf(b, m, x, y, s=1.0, look=0.0):
    """A wolf of old stone sitting guard, moss on its back and light in its eyes."""
    c, n = math.cos(look), math.sin(look)

    def on(u, v, z):
        return Vector((x + (u * c - v * n) * s, y + (u * n + v * c) * s, z * s))
    b.box(m.old_stone, on(0, 0.05, 0.09), (0.62 * s, 0.74 * s, 0.18 * s), bevel=0.04, rot=(0, 0, look))
    b.blob(m.old_stone, on(0, 0.18, 0.42), (0.23 * s, 0.3 * s, 0.28 * s), rot=(0, 0, look))
    b.blob(m.old_stone, on(0, -0.02, 0.62), (0.19 * s, 0.2 * s, 0.32 * s), rot=(0, 0, look))
    b.blob(m.old_stone, on(0, -0.1, 0.98), (0.16 * s, 0.17 * s, 0.15 * s))
    b.blob(m.old_stone, on(0, -0.28, 0.93), (0.08 * s, 0.15 * s, 0.07 * s), rot=(0, 0, look))
    for e in (-1, 1):
        b.cone(m.old_stone, on(0.09 * e, -0.06, 1.06), on(0.12 * e, -0.02, 1.27), 0.06 * s, verts=6)
        b.cone(m.old_stone, on(0.11 * e, -0.14, 0.5), on(0.11 * e, -0.2, 0.18), 0.075 * s, verts=9, radius2=0.06 * s)
        b.blob(m.glow, on(0.07 * e, -0.23, 1.0), (0.028 * s,) * 3)
    b.blob(m.moss, on(0.02, 0.22, 0.66), (0.17 * s, 0.2 * s, 0.06 * s))
    b.blob(m.moss_light, on(-0.03, -0.02, 1.1), (0.08 * s, 0.08 * s, 0.03 * s))


def frond(b, m, top, low, out, seed, size=0.16, tones=None):
    """A willow's hanging strand: a thin withy, paired leaves down it getting smaller, paler to the tip."""
    rng = random.Random(seed)
    tones = tones or team_tones(m)
    n = max(int((Vector(top) - Vector(low)).length / (size * 0.72)), 3)
    pts = F.curve(top, low, out, n=n)
    F.root(b, m.leaf_mid, pts, 0.028, 0.012, verts=5)
    for i, p in enumerate(pts[1:]):
        f = (i + 1) / n
        for s in (-1, 1):
            a = rng.uniform(-0.6, 0.6) + (0.0 if s > 0 else math.pi)
            d = Vector((math.cos(a) * 0.62, math.sin(a) * 0.62 - 0.12, -0.75)).normalized()
            long = size * (1.15 - 0.5 * f) * rng.uniform(0.85, 1.15)
            tone = tones[min(int((0.25 + 0.75 * f) * len(tones) + rng.uniform(-0.5, 0.5)), len(tones) - 1)]
            b.blob(tone, p + d * long * 0.5, (long * 0.66, long * 0.32, long * 0.14), rot=(0.0, math.asin(-d.z), math.atan2(d.y, d.x)))


def fairy_light(b, m, top, drop, tone, size=0.11):
    """A spore lantern hanging on a thread, with a little cap."""
    low = Vector(top) - Vector((0, 0, drop))
    b.rod(m.leaf, top, low, 0.016, verts=6)
    b.blob(tone, low, (size, size, size * 1.3))
    b.cone(m.bark_light, low + Vector((0, 0, size * 0.8)), low + Vector((0, 0, size * 1.7)), size * 0.85, verts=10, smooth=True)


def rune_stone(b, m, x, y, h, lean=(0.0, 0.0), w=0.3, mark=None):
    """A mossy standing stone; mark: what's cut in its face, glowing ("moon", "leaf" or "spiral"), if anything."""
    b.cone(m.old_stone, (x, y, 0), (x + lean[0], y + lean[1], h), w, verts=6, radius2=w * 0.6)
    b.blob(m.moss_light, (x + lean[0], y + lean[1], h), (w * 0.62, w * 0.62, 0.07))
    b.blob(m.moss, (x, y, 0.05), (w * 1.35, w * 1.25, 0.1))
    f = Vector((x + lean[0] * 0.5, y + lean[1] * 0.5 - w * 0.74, h * 0.52))

    def line(pts, r):
        q = [f + Vector((u, -0.02 - 0.12 * v, v)) * w for u, v in pts]
        for k, (p, z) in enumerate(zip(q, q[1:])):
            b.rod(m.glow, p, z, r[min(k, len(r) - 1)], verts=6)
            b.blob(m.glow, z, (r[min(k, len(r) - 1)],) * 3)
    if mark == "moon":
        a = [0.9 + k * 0.48 for k in range(10)]
        line([(0.4 * math.cos(q) + 0.08, 0.5 * math.sin(q)) for q in a], [0.012, 0.017, 0.022, 0.026, 0.028, 0.026, 0.022, 0.017, 0.012])
    elif mark == "leaf":                                     # two curves meeting at each end, and a rib
        for s in (-1, 1):
            line([(0.32 * s * math.sin(k / 6 * math.pi), 0.6 - 0.2 * k) for k in range(7)], [0.018])
        line([(0.0, 0.25), (0.0, -0.95)], [0.014])
    elif mark == "spiral":
        line([((0.08 + 0.032 * k) * math.cos(k * 0.6), (0.08 + 0.032 * k) * 1.15 * math.sin(k * 0.6)) for k in range(16)], [0.016])


def build_grove(b, g, m):
    """The first tree: a vast twisted trunk astride a glowing hall, on roots like the fingers of a
    hand, holding up tier on tier of leaves in the team colour hung with spore lanterns. A
    stair of root and stone winds round it past lit windows; a moon pool wells up at its foot in a
    ring of rune stones."""
    W, D = footprint(3)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    rng = random.Random(21)
    ty, tr = 0.75, 1.02
    # Roots: long, forked, gripping the ground.
    for k in range(13):
        a = k / 13 * math.tau + rng.uniform(-0.12, 0.12) + 0.24
        if -2.0 < a - math.tau * 0.75 < -5 or abs(math.sin(a) + 1) < 0.1:
            continue                                                                    # the way in
        d = Vector((math.cos(a), math.sin(a), 0))
        reach = rng.uniform(1.15, 1.75) * (1.0 if d.y > -0.3 else 0.95)
        top = Vector((0, ty, 1.25 + 0.4 * (k % 2))) + d * tr * 0.72
        knee = Vector((0, ty, 0.42)) + d * (tr + reach * 0.42)
        foot = Vector((0, ty, 0.0)) + d * (tr + reach) + Vector((-d.y, d.x, 0)) * rng.uniform(-0.35, 0.35)
        F.root(b, m.bark_tex, F.curve(top, knee, (0, 0, 0.12), n=4), 0.34, 0.2, verts=14)
        F.root(b, m.bark_tex, F.curve(knee, foot, (0, 0, 0.14), n=4), 0.2, 0.05, verts=12)
        side = Vector((-d.y, d.x, 0)) * (1 if k % 2 else -1)
        F.root(b, m.bark_tex, F.curve(knee, foot + side * 0.6 - d * 0.35, (0, 0, 0.1), n=3), 0.13, 0.03, verts=10)
        b.blob(m.moss, top + d * 0.13 + Vector((0, 0, 0.05)), (0.2, 0.2, 0.09))
        if k % 2:
            b.blob(m.moss_light, knee + Vector((0, 0, 0.17)), (0.17, 0.17, 0.06))
    # The trunk: strands of it twisted together, flaring at the foot and again under the crown.
    crown = 5.3
    for k in range(9):
        a0 = k / 9 * math.tau
        pts = []
        for j in range(9):
            f = j / 8
            a = a0 + 1.5 * f
            r = tr * (0.86 - 0.62 * math.sin(f * math.pi * 0.62) + 0.32 * f ** 3)
            pts.append(Vector((r * math.cos(a) + 0.1 * math.sin(f * 3), ty + r * math.sin(a), crown * f)))
        F.root(b, m.bark_tex, pts, 0.42, 0.24, verts=14)
    b.cone(m.bark_tex, (0, ty, 0), (0, ty, 1.6), tr * 0.95, verts=20, radius2=tr * 0.55, smooth=True)
    b.cone(m.bark_tex, (0, ty, 1.5), (0.05, ty, crown), tr * 0.56, verts=20, radius2=tr * 0.42, smooth=True)
    for x, z, s in ((-0.24, 2.75, 0.14), (0.26, 3.3, 0.13), (-0.12, 3.95, 0.12), (0.52, 2.2, 0.11)):   # lit windows
        y = ty - (0.6 if z > 2.5 else 0.74)
        b.blob(m.bark_light, (x, y, z), (s * 1.45, 0.12, s * 1.75))
        b.blob(m.amber, (x, y - 0.07, z), (s, 0.09, s * 1.3))
    # The hall under it: a pointed arch of living wood, carved leaves over the door, light inside.
    fy = ty - tr - 0.14
    b.blob(m.dark, (0, fy + 0.26, 0.78), (0.52, 0.3, 0.92))
    b.blob(m.amber, (0, fy + 0.2, 0.6), (0.38, 0.3, 0.78))
    b.blob(m.lamp, (0, fy + 0.08, 0.38), (0.22, 0.24, 0.5))
    for s in (-1, 1):
        F.root(b, m.bark_tex, F.curve((s * 0.68, fy - 0.12, 0.0), (0.0, fy - 0.1, 1.92), (s * 0.34, -0.06, 0.1), n=7), 0.2, 0.1, verts=14)
        F.root(b, m.bark_light, F.curve((s * 0.52, fy - 0.2, 0.0), (0.0, fy - 0.2, 1.68), (s * 0.27, -0.03, 0.06), n=7), 0.075, 0.05, verts=10)
        for k in range(4):
            b.blob(m.glow, (s * (0.61 - 0.05 * k * k * 0.45), fy - 0.29, 0.4 + 0.33 * k), (0.045, 0.03, 0.06))
        fairy_light(b, m, (s * 0.86, fy - 0.2, 1.5), 0.42, m.amber, 0.1)
    for k in range(5):
        a = math.pi * (0.1 + 0.2 * k)
        b.blob(m.team_leaf_hi if k % 2 else m.team_leaf, (0.27 * math.cos(a), fy - 0.24, 1.86 + 0.17 * math.sin(a)), (0.19, 0.07, 0.1), rot=(0, -a, 0))
    # A stair winding up round the trunk, with a rail of vine.
    last = None
    for k in range(31):
        f = k / 30
        a = -2.3 - 5.5 * f                                                              # from left of the door, round the back
        r = tr + 0.4 - 0.5 * f
        p = Vector((r * math.cos(a), ty + r * math.sin(a), 0.25 + 4.1 * f))
        b.box(m.bark_light, p, (0.46, 0.24, 0.07), bevel=0.02, rot=(0, 0, a))
        F.root(b, m.bark_tex, [p - Vector((0, 0, 0.04)), Vector((0.7 * (p.x), ty + 0.7 * (p.y - ty), p.z - 0.32))], 0.06, 0.05, verts=8)
        rail = p + Vector((0.21 * math.cos(a), 0.21 * math.sin(a), 0.3))
        if k % 2 == 0:
            b.rod(m.wood, p + Vector((0.21 * math.cos(a), 0.21 * math.sin(a), 0)), rail, 0.02, verts=6)
            if last is not None:
                b.rod(m.leaf, last, rail, 0.022, verts=6)
            last = rail
        if k % 4 == 1:
            b.blob(m.glow, rail, (0.05, 0.05, 0.05))
    # Boughs, and the crown they carry: tiers of leaves, dark beneath and bright on top.
    team = [m.team_leaf_low, m.team_leaf_low, m.team_leaf, m.team_leaf, m.team_leaf_hi]
    green = [m.leaf_low, m.leaf_low, m.leaf_mid, m.leaf_hi]
    hub = Vector((0.05, ty, crown - 0.15))
    masses = [(-1.75, -0.45, 5.45, 0.92), (1.8, -0.4, 5.55, 0.92), (0.05, -0.8, 6.0, 0.86), (-2.05, 0.95, 5.85, 0.98), (2.1, 1.0, 5.75, 0.98), (-1.2, 2.0, 6.1, 0.98), (1.25, 2.05, 6.15, 0.98),
              (-0.95, 0.1, 6.5, 0.95), (1.0, 0.15, 6.55, 0.95), (0.0, 1.15, 7.0, 1.12), (0.0, 0.25, 7.35, 0.72)]
    for k, (x, y, z, r) in enumerate(masses):
        tip = Vector((x, y + ty * 0.75, z - 0.35))
        if k < 7:
            F.root(b, m.bark_tex, F.curve(hub, tip, (x * 0.12, y * 0.1, 0.35), n=5), 0.3, 0.09, verts=12)
            F.root(b, m.bark_tex, F.curve(hub.lerp(tip, 0.55), tip + Vector((0.35 * (-1) ** k, -0.3, 0.05)), (0, 0, 0.1), n=3), 0.12, 0.04, verts=10)
        at = (x, y + ty * 0.75, z)
        foliage(b, team, at, (r, r * 0.95, r * 0.6), seed=40 + k, leaves=74, size=0.3)
        for q in range(4):                                                              # sprigs of green among the colour
            a = q * 1.57 + k
            foliage(b, green, (x + r * 0.84 * math.cos(a), y + ty * 0.75 + r * 0.74 * math.sin(a), z + 0.05 * (q % 2) - 0.1), (0.3, 0.3, 0.2), seed=90 + k * 4 + q, leaves=16, size=0.21)
        if k < 7:
            for q in range(2):
                a = -1.9 + 0.7 * q + k
                fairy_light(b, m, (x + 0.55 * r * math.cos(a), y + ty * 0.75 - 0.6 * r, z - 0.4), 0.45 + 0.28 * ((k + q) % 3), (m.glow, m.amber, m.violet)[(k + q) % 3])
        for q in range(5):                                                              # blossom
            a, h = q * 1.257 + k * 0.7, 0.3 + 0.13 * (q % 3)
            c = math.sqrt(1 - h * h)
            b.blob(m.flower if q % 2 else m.glow, (x + r * 1.02 * c * math.cos(a), y + ty * 0.75 + r * 0.97 * c * math.sin(a), z + r * 0.62 * h + 0.06), (0.055, 0.055, 0.045))
    for k in range(6):                                                                  # vines trailing from it
        x = -2.3 + 0.92 * k
        p = Vector((x, -0.6 + 0.12 * abs(x), 5.2))
        for q in range(4 + k % 3):
            n = p + Vector((0.05 * math.sin(q * 2 + k), 0, -0.24))
            b.rod(m.leaf, p, n, 0.018, verts=6)
            b.blob(m.leaf_mid if q % 2 else m.leaf_hi, n, (0.075, 0.05, 0.06))
            p = n
    # The moon pool, and the stream it lets fall toward the edge of the glade.
    x, y = -1.45, -2.15
    b.blob(m.moss, (x, y, 0.05), (1.12, 0.95, 0.12))
    for k in range(17):
        a = k / 17 * math.tau
        s = rng.uniform(0.13, 0.2)
        b.blob(m.old_stone, (x + 0.95 * math.cos(a), y + 0.79 * math.sin(a), 0.1), (s, s * 0.85, 0.14), rot=(0, 0, a))
    b.blob(m.water_deep, (x, y, 0.12), (0.88, 0.72, 0.06))
    b.blob(m.pool, (x + 0.04, y + 0.06, 0.145), (0.64, 0.5, 0.06))
    b.blob(m.water, (x + 0.12, y + 0.14, 0.17), (0.25, 0.2, 0.05))
    for a, q in ((0.4, 0.6), (2.2, 0.5), (3.9, 0.62)):
        p = (x + 0.88 * q * math.cos(a), y + 0.72 * q * math.sin(a), 0.19)
        b.blob(m.leaf_hi, p, (0.15, 0.13, 0.02))
        b.blob(m.flower, (p[0], p[1], 0.23), (0.05, 0.05, 0.045))
    rune_stone(b, m, -2.75, -2.75, 1.05, lean=(-0.08, 0.0), mark="spiral")
    rune_stone(b, m, -2.85, -1.35, 1.25, lean=(-0.1, 0.05), mark="leaf")
    rune_stone(b, m, 2.75, -1.1, 1.2, lean=(0.1, 0.0))
    rune_stone(b, m, 2.55, -2.85, 1.0, lean=(0.08, -0.05), mark="moon")
    rune_stone(b, m, 0.75, -3.45, 0.75, lean=(0.05, 0.0), w=0.24)
    # A path of flat stones to the door; toadstools, ferns and flowers everywhere else.
    for k in range(6):
        b.blob(m.old_stone, (0.16 * (-1) ** k + 0.05 * k, fy - 0.42 - 0.42 * k, 0.05), (0.27, 0.19, 0.06), rot=(0, 0, 0.3 * k))
    for cx, cy, tall, cap in ((1.75, -2.35, 0.75, 0.42), (2.2, -2.15, 0.5, 0.3), (1.4, -2.75, 0.4, 0.25), (-2.75, 1.6, 0.6, 0.34), (2.8, 1.9, 0.65, 0.36)):
        F.mushroom(b, m.team_cap, m.cream, (cx, cy, 0.03), tall, cap, tilt=(0.1, 0.05))
        for q in range(5):
            a = q * 1.257 + cx
            b.blob(m.cream, (cx + cap * 0.62 * math.cos(a), cy + cap * 0.62 * math.sin(a), tall + cap * 0.2), (0.045, 0.045, 0.025))
    glowcaps(b, m, (2.0, -1.55, 0.04), 7, seed=8, spread=0.5, size=0.12)
    glowcaps(b, m, (-2.35, -0.35, 0.04), 7, seed=3, spread=0.5, size=0.12)
    glowcaps(b, m, (-0.3, -3.35, 0.04), 5, seed=5, spread=0.4, size=0.1)
    glowcaps(b, m, (2.7, 0.4, 0.04), 5, seed=6, spread=0.4, size=0.12)
    for k in range(20):
        a = rng.uniform(0, math.tau)
        x, y = 2.95 * math.cos(a) * rng.uniform(0.8, 1.02), 3.5 * math.sin(a) * rng.uniform(0.75, 1.0)
        if abs(x) < 0.6 and y < 0:
            continue
        for q in range(6):                                                              # a fern
            t = q * 1.047 + k
            b.cone(m.leaf_mid if q % 2 else m.leaf_hi, (x, y, 0.05), (x + 0.24 * math.cos(t), y + 0.24 * math.sin(t), 0.2), 0.045, verts=6)
        if k % 3 == 0:
            b.blob(m.flower, (x + 0.1, y - 0.1, 0.24), (0.05, 0.05, 0.05))
    rects = [(0, ty, 2 * tr + 1.0, 2 * tr + 1.0)]
    return rects, rects + [(0, 0.6, 6.4, 6.2)]


def build_lantern(b, g, m):
    """A lamp the forest grew for itself: a twisted stalk under three tiers of team-coloured cap, light
    in the gills, and spore lanterns hung round the brims."""
    W, D = footprint(1)
    g.box(m.moss_pad, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.2)
    cy = 0.25
    lean = lambda z: Vector((0.1 * math.sin(z * 1.5), cy + 0.05 * math.sin(z * 2.1), z))    # noqa: E731
    for v in range(4):                                                       # strands of stalk wound together
        pts = []
        for k in range(11):
            f = k / 10
            a = v * math.tau / 4 + f * 3.4
            q = 0.27 * (1 - f) ** 1.6 + 0.085
            pts.append(lean(f * 2.75) + Vector((math.cos(a) * q, math.sin(a) * q, 0)))
        F.root(b, m.cream if v % 2 else m.bark_light, pts, 0.15, 0.07, verts=10)
        a = v * math.tau / 4 + 0.5
        F.root(b, m.bark_light, F.curve(pts[0] + Vector((0, 0, 0.12)), (0.72 * math.cos(a), cy + 0.6 * math.sin(a), 0.0), (0, 0, 0.12), n=3), 0.11, 0.03, verts=8)
    for z, rad, high in ((1.35, 0.66, 0.3), (2.1, 0.52, 0.27), (2.75, 0.4, 0.34)):         # the tiers
        c = lean(z)
        b.cone(m.gill, c - Vector((0, 0, 0.05)), c - Vector((0, 0, 0.3)), rad * 0.88, verts=24, radius2=0.1, smooth=True)
        b.ring(m.glow, c - Vector((0, 0, 0.05)), rad * 0.86, 0.035, axis="Z")
        b.blob(m.team_cap, c, (rad, rad * 0.98, high))
        b.blob(m.team_leaf, c - Vector((0, 0, 0.02)), (rad * 1.05, rad * 1.03, high * 0.36))
        for k in range(9):                                                   # pale warts, thicker near the top
            a, f = k * 2.39996 + z, math.sqrt((k + 0.6) / 9) * 0.86
            q = c + Vector((rad * f * math.cos(a), rad * f * math.sin(a), high * math.sqrt(1 - f * f)))
            b.blob(m.cream, q, (0.062, 0.062, 0.034))
        for k in range(5):
            a = k / 5 * math.tau + z * 2 - 0.4
            if math.sin(a) > 0.55:
                continue
            q = c + Vector((rad * 0.96 * math.cos(a), rad * 0.96 * math.sin(a), -0.03))
            drop = 0.2 + 0.12 * (k % 3)
            b.rod(m.leaf, q, q - Vector((0, 0, drop)), 0.011, verts=5)
            lantern(b, m, q - Vector((0, 0, drop + 0.13)), (m.glow, m.amber, m.violet)[(k + int(z * 2)) % 3], 0.1)
    tip = lean(2.75) + Vector((0, 0, 0.34))
    F.root(b, m.bark_light, [tip - Vector((0, 0, 0.05)), tip + Vector((0.02, 0, 0.16))], 0.05, 0.02, verts=7)
    lantern(b, m, tip + Vector((0.03, 0, 0.3)), m.glow, 0.17)
    for x, y, h, c in ((-0.62, cy - 0.42, 0.52, 0.2), (0.6, cy - 0.5, 0.4, 0.17), (0.74, cy + 0.1, 0.6, 0.2)):
        F.mushroom(b, m.team_cap, m.cream, (x, y, 0.02), h, c, tilt=(0.12 * x, -0.1), gill_mat=m.glow_dim)
    glowcaps(b, m, (-0.15, cy - 0.85, 0.03), 5, seed=5, spread=0.4, size=0.08)
    glade(b, m, W, D, 11, lambda x, y: math.hypot(x, y - cy) < 0.75, ferns=5, flowers=4, fallen=0)
    return [(0, cy, 1.0, 1.0)], [(0, cy, 1.6, 1.6)]


def build_hollow(b, g, m, peek=0.55, eyes=1.0):
    """A den under a hill with an oak on it. Two stone wolves keep the door, and something looks out:
    peek (0..1) is how far out of the dark it has come, eyes how brightly others shine behind it."""
    W, D = footprint(2)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.15, D - 0.15, 0.06), bevel=0.25)
    my = 0.55
    # The den: a mound of earth under a cap of moss.
    b.blob(m.earth, (0, my, 0.4), (1.75, 1.45, 1.05))
    b.blob(m.moss, (0, my + 0.1, 0.75), (1.65, 1.35, 0.8))
    tussocks(b, m, (0, my + 0.1, 0.75), (1.6, 1.3, 0.78), 95, seed=8, size=0.21, skip=lambda p: p.y < my - 0.75 and abs(p.x) < 0.85)
    for k in range(9):  # daisies in it
        a = 2.4 * k + 0.4
        f = 0.35 + 0.06 * k
        b.blob(m.flower, (1.6 * f * math.cos(a), my + 0.1 + 1.3 * f * math.sin(a), 0.86 + 0.76 * math.sqrt(1 - f * f)), (0.05, 0.05, 0.035))
    # The mouth, under an arch of two great twisted roots.
    fy = my - 1.3
    b.blob(m.dark, (0.05, fy + 0.15, 0.45), (0.62, 0.35, 0.55))
    for s in (-1, 1):
        F.root(b, m.bark_tex, F.curve((0.85 * s, fy - 0.15, 0.0), (-0.05 * s, fy + 0.05, 1.55), (0.25 * s, -0.15, 0.35), n=5), 0.24, 0.12, verts=12)
        F.root(b, m.bark_tex, F.curve((1.1 * s, fy - 0.45, 0.0), (0.6 * s, fy, 0.6), (0.2 * s, -0.1, 0.2), n=3), 0.14, 0.06, verts=10)
    b.blob(m.bark_tex, (0.0, fy + 0.02, 1.55), (0.22, 0.2, 0.18))
    for x in (-0.38, 0.4):  # team leaf banners hanging from the arch
        top = Vector((x, fy - 0.05, 1.35 - 0.25 * abs(x)))
        F.root(b, m.leaf, [top, top - Vector((0, 0, 0.15))], 0.015, 0.012, verts=5)
        frond(b, m, top - Vector((0, 0.03, 0.05)), top - Vector((0, 0.05, 0.85)), (0, 0, 0), seed=int(x * 10) + 9, size=0.2)
    if peek > 0.02:
        wolf_head(b, m, (0.04, fy + 0.35 - 0.85 * peek, 0.44 + 0.08 * peek), 0.88)
    for x, z in ((-0.38, 0.72), (0.42, 0.78), (0.36, 0.38)):                    # the rest of the pack
        for e in (-1, 1):
            b.blob(m.glow, (x + 0.055 * e, fy - 0.1, z), (0.03, 0.02, 0.022 * max(eyes, 0.08)))
    # A young tree growing out of the mound's top.
    tt = trunk(b, m.bark_tex, (0.35, my + 0.45, 1.2), (0.2, my + 0.55, 2.75), 0.3, 0.16, bend=(0.15, 0, 0))
    for k, (dx, dy, dz, r) in enumerate(((-0.95, 0.1, 0.25, 0.62), (1.0, 0.05, 0.1, 0.62), (-0.35, 0.65, 0.7, 0.66), (0.6, 0.6, 0.75, 0.62), (0.05, -0.15, 0.95, 0.72))):
        at = tt[-1] + Vector((dx, dy, dz))
        F.root(b, m.bark_tex, F.curve(tt[-1], at, (dx * 0.1, 0, 0.12), n=3), 0.13, 0.05, verts=9)
        bough(b, m, at, r, seed=20 + k, leaves=44, size=0.23, sprigs=2)
    for s in (-1, 1):  # roots of it gripping the mound
        F.root(b, m.bark_tex, F.curve(tt[0] + Vector((0, 0, 0.15)), (0.35 + 1.25 * s, my - 0.25, 0.75), (0.1 * s, -0.1, 0.35), n=4), 0.17, 0.05, verts=9)
    for k in range(7):  # ferns in the moss
        a = 0.2 + k * 0.52
        foliage(b, green_tones(m), (1.6 * math.cos(a), my + 1.25 * math.sin(a), 0.42), (0.34, 0.3, 0.24), seed=60 + k, leaves=16, size=0.22)
    stone_wolf(b, m, -1.5, fy - 0.28, 0.95, look=0.18)
    stone_wolf(b, m, 1.55, fy - 0.28, 0.95, look=-0.18)
    for x, y, z, tone, size in ((-0.8, fy + 0.0, 1.05, m.amber, 0.13), (0.88, fy + 0.0, 1.02, m.glow, 0.13)):   # lanterns on the arch
        lantern(b, m, (x, y - 0.22, z), tone, size)
    for k, (x, y, z) in enumerate(((-1.35, my + 0.1, 2.05), (1.45, my + 0.0, 2.0), (0.1, my - 0.35, 2.5))):      # and in the oak
        b.rod(m.leaf, (x, y, z + 0.5), (x, y, z + 0.15), 0.012, verts=5)
        lantern(b, m, (x, y, z), (m.glow, m.violet, m.amber)[k], 0.12)
    for k, (a, z) in enumerate(((2.75, 0.35), (0.35, 0.4), (3.3, 0.6), (-0.15, 0.62))):          # boulders shouldering out of the hill
        b.blob(m.rock, (1.62 * math.cos(a), my + 1.3 * math.sin(a), z), (0.34, 0.3, 0.27), rot=(0, 0.2, a))
        b.blob(m.moss, (1.62 * math.cos(a), my + 1.3 * math.sin(a), z + 0.2), (0.24, 0.2, 0.08))
    for k in range(5):                                                       # shelf fungus up the arch
        f = k / 4
        b.blob(m.team_cap if k % 2 else m.cream, (-1.02 + 0.22 * k * 0.6, fy - 0.3 + 0.03 * k, 0.3 + 0.24 * k), (0.12, 0.1, 0.045))
    flagstones(b, m, [(0.05 + 0.12 * math.sin(k * 1.3), fy - 0.62 - 0.33 * k) for k in range(4)], seed=4)
    for x, y, a in ((-0.55, fy - 0.85, 0.4), (0.62, fy - 1.05, -0.7), (-0.75, fy - 1.35, 2.2)):                 # what they've brought home
        d = Vector((math.cos(a), math.sin(a), 0)) * 0.17
        b.rod(m.cream, Vector((x, y, 0.06)) - d, Vector((x, y, 0.06)) + d, 0.025, verts=6)
        for e in (-1, 1):
            b.blob(m.cream, Vector((x, y, 0.06)) + d * e, (0.05, 0.05, 0.04))
    glowcaps(b, m, (1.05, my + 0.6, 0.9), 5, seed=12, spread=0.4, size=0.1)
    glowcaps(b, m, (-1.95, my - 0.55, 0.04), 4, seed=13, spread=0.3, size=0.1)
    glade(b, m, W, D, 29, lambda x, y: (abs(x) < 0.45 and y < my) or math.hypot(x / 1.85, (y - my) / 1.6) < 1 or (abs(abs(x) - 1.5) < 0.45 and abs(y - fy + 0.25) < 0.55), ferns=10, flowers=9, fallen=9)
    rects = [(0, my, 3.4, 2.8)]
    return rects, rects


def build_thornspire(b, g, m):
    """A briar that has grown up to guard the wood: three thorned stems wound into a spire, and at the
    top of it a great flower with teeth, its petals in the team colour, spitting light."""
    W, D = footprint(1)
    g.box(m.moss_pad, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.2)
    cy, top = 0.3, 2.9
    rng = random.Random(7)
    for v in range(3):
        pts = []
        for k in range(17):
            f = k / 16
            a = v * math.tau / 3 + f * 2.7 * math.pi
            q = 0.44 * (1 - f) ** 1.3 + 0.13 + 0.05 * math.sin(f * 9)
            pts.append(Vector((math.cos(a) * q, cy + math.sin(a) * q, f * top)))
        F.root(b, m.bark_tex if v else m.bark_light, pts, 0.2, 0.09, verts=12)
        foot = pts[0]
        for q in (-0.5, 0.5):                                                # its toes in the ground
            a = v * math.tau / 3 + q
            F.root(b, m.bark_tex, F.curve(foot + Vector((0, 0, 0.2)), (0.98 * math.cos(a), cy + 0.95 * math.sin(a), 0.0), (0, 0, 0.18), n=4), 0.13, 0.03, verts=9)
        for k in range(1, 16):                                               # thorns, hooked upward
            p = pts[k]
            out = Vector((p.x, p.y - cy, 0)).normalized()
            long = 0.38 * (1 - 0.4 * k / 16) * rng.uniform(0.8, 1.2)
            mid = p + out * (0.08 + long * 0.6) + Vector((0, 0, 0.03))
            b.cone(m.bark_light, p + out * 0.05, mid, 0.062, verts=7, radius2=0.036, smooth=True)
            b.cone(m.cream, mid, mid + out * long * 0.35 + Vector((0, 0, long * 0.5)), 0.036, verts=7)
            if k % 4 == 2:
                foliage(b, green_tones(m), p + out * 0.1, (0.15, 0.15, 0.1), seed=v * 20 + k, leaves=9, size=0.15)
    c = Vector((0.0, cy - 0.03, top + 0.12))
    b.blob(m.leaf_mid, c - Vector((0, 0, 0.1)), (0.26, 0.26, 0.2))
    for tier, (n, long, open_, tone) in enumerate(((7, 0.8, 0.35, m.team_leaf), (6, 0.6, 0.85, m.team_leaf_hi))):     # petals
        for k in range(n):
            a = k / n * math.tau + tier * 0.5 - math.pi / 2
            d = Vector((math.cos(a), math.sin(a), 0))
            dirn = (d * math.cos(open_) + Vector((0, 0, math.sin(open_)))).normalized()
            p0, p1 = c + d * 0.1, c + d * 0.1 + dirn * long
            b.blob(tone, p0.lerp(p1, 0.5), (long * 0.52, 0.17, 0.05), rot=(0, -open_, a))
            b.cone(tone, p0.lerp(p1, 0.78), p1 + Vector((0, 0, 0.1)), 0.11, verts=8)
            if tier:                                                         # and teeth round its throat
                b.cone(m.cream, c + d * 0.2 + Vector((0, 0, 0.16)), c + d * 0.29 + Vector((0, 0, 0.44)), 0.04, verts=6)
    b.blob(m.glow_dim, c + Vector((0, 0, 0.14)), (0.2, 0.2, 0.16))
    b.blob(m.glow, c + Vector((0, 0, 0.24)), (0.14, 0.14, 0.14))
    for k in range(6):                                                       # buds on the way up, waiting
        a, z = k * 2.4, 0.55 + 0.3 * k
        q = 0.5 * (1 - z / top) ** 1.5 + 0.34
        p = Vector((q * math.cos(a), cy + q * math.sin(a), z))
        b.blob(m.team_leaf_hi, p, (0.085, 0.085, 0.12))
        b.blob(m.leaf_mid, p - Vector((0, 0, 0.08)), (0.075, 0.075, 0.06))
    glade(b, m, W, D, 19, lambda x, y: math.hypot(x, y - cy) < 0.95, ferns=5, flowers=4, fallen=4)
    return [(0, cy, 1.2, 1.2)], [(0, cy, 1.4, 1.4)]


def build_moonwell(b, g, m):
    """A pool of moonlight under a willow, with the moon itself, a great silver crescent, standing in the
    water at the back of it."""
    W, D = footprint(2)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.15, D - 0.15, 0.06), bevel=0.25)
    py, pr = 0.0, 1.05
    # The pool: a rim of old stone round glowing moonlit water.
    b.rod(m.old_stone, (0, py, 0.0), (0, py, 0.28), pr + 0.25, verts=32)
    b.rod(m.water_deep, (0, py, 0.2), (0, py, 0.3), pr, verts=32)
    b.rod(m.pool, (0, py, 0.3), (0, py, 0.315), pr * 0.86, verts=32)
    for q, (rr, w) in enumerate(((0.62, 0.022), (0.4, 0.018))):  # ripples
        b.ring(m.water, (-0.12, py - 0.05, 0.32), pr * rr, w, axis="Z")
    b.rod(m.silver, (-0.12, py - 0.05, 0.3), (-0.12, py - 0.05, 0.325), pr * 0.2, verts=24)  # the moon in it
    for k in range(18):  # the rim is laid stones, not a pipe
        a = k / 18 * math.tau
        b.box(m.old_stone, (math.cos(a) * (pr + 0.13), py + math.sin(a) * (pr + 0.13), 0.29 + 0.025 * ((k * 7) % 3)), (0.3, 0.36, 0.17), bevel=0.05, rot=(0, 0.05 * ((k % 3) - 1), a))
    for k in range(5):  # lily pads
        a = 3.6 + 0.62 * k
        b.blob(m.leaf_hi, (math.cos(a) * pr * 0.72, py + math.sin(a) * pr * 0.7, 0.325), (0.12, 0.1, 0.015))
    # The crescent, on a plinth in the water: horns up, a drop of light hung between them.
    mc = Vector((0.0, py + 0.66, 1.12))
    b.box(m.old_stone, (0, py + 0.68, 0.36), (0.62, 0.3, 0.34), bevel=0.06)
    arc = []
    for k in range(17):
        a = math.pi * (0.62 + 1.76 * k / 16)
        arc.append((mc + Vector((0.62 * math.cos(a), 0, 0.62 * math.sin(a))), 0.02 + 0.13 * math.sin(math.pi * k / 16) ** 0.8))
    for (p0, r0), (p1, r1) in zip(arc, arc[1:]):
        b.cone(m.silver, p0, p1, r0, verts=12, radius2=r1, smooth=True)
        b.blob(m.silver, p1, (r1, r1, r1))
    b.blob(m.water, mc + Vector((0, 0, 0.12)), (0.13, 0.13, 0.17))
    b.blob(m.flower, mc + Vector((-0.02, -0.08, 0.15)), (0.05, 0.05, 0.07))
    # Four old stones, no two alike: a tall one, a leaning one, a broken stump, and one gone over in the
    # grass. Each has its own mark cut in it.
    for x, y, h, w, lean, mark in ((-1.72, py + 0.85, 1.75, 0.4, (-0.05, 0.04), "moon"), (1.74, py - 0.35, 1.3, 0.34, (0.2, 0.02), "spiral"),
                                   (-1.62, py - 1.3, 0.72, 0.42, (-0.04, 0.0), "eye")):
        old_stone(b, m, x, y, h, w, lean, mark)
        b.blob(m.moss, (x + lean[0] * h, y + lean[1] * h, h - 0.03), (w * 0.62, w * 0.5, 0.09))
        b.blob(m.moss_light, (x + 0.1, y - 0.14, 0.06), (0.26, 0.2, 0.07))
    b.box(m.old_stone, (1.42, py - 1.78, 0.15), (0.95, 0.4, 0.27), bevel=0.07, rot=(0.12, 0.05, 0.42))     # the fallen one
    b.blob(m.moss, (1.68, py - 1.62, 0.29), (0.27, 0.17, 0.06))
    # A great willow bowed over the pool from behind, its strands trailing down round it like a curtain
    # drawn back at the front, so the water shows.
    tt = trunk(b, m.bark_tex, (0.75, py + 1.8, 0.0), (0.1, py + 1.35, 3.0), 0.34, 0.17, bend=(0.45, 0.25, 0.3))
    buttress_roots(b, m, (0.75, py + 1.8, 0.0), 0.3, 5, 0.45, seed=22, z_top=0.5, thick=0.13)
    crown = tt[-1]
    for k, (dx, dy, dz, r) in enumerate(((-1.05, 0.15, 0.15, 0.66), (1.05, 0.2, 0.1, 0.66), (-0.5, 0.55, 0.45, 0.7), (0.55, 0.6, 0.45, 0.7), (0.0, -0.05, 0.62, 0.78))):
        at = crown + Vector((dx, dy, dz))
        F.root(b, m.bark_tex, F.curve(crown, at, (0, 0, 0.18), n=3), 0.13, 0.05, verts=9)
        bough(b, m, at, r, seed=21 + k, leaves=48, size=0.22, sprigs=2 if k < 4 else 0)
    for k in range(17):
        a = math.pi * (-0.22 + 1.44 * k / 16)
        ex, ey = math.cos(a), math.sin(a)
        top = crown + Vector((ex * 1.45, ey * 0.95 + 0.15, 0.2))
        drop = (1.15 + 0.45 * ((k * 5) % 3) / 2) * (1.0 if ey > 0 else 0.92)
        green = k % 4 == 2
        frond(b, m, top, top + Vector((ex * 0.18, ey * 0.12, -drop)), (ex * 0.14, ey * 0.1, 0.1), seed=300 + k, size=0.19,
              tones=green_tones(m) if green else None)
    for k in range(11):                                                      # moonflowers all round the rim
        a = k / 11 * math.tau + 0.4
        blossom(b, m, math.cos(a) * 1.46, py + math.sin(a) * 1.5, 0.2, 0.115, m.flower if k % 3 else m.violet, m.glow)
    flagstones(b, m, [(0.06 * math.sin(k * 2), py - 1.72 - 0.3 * k) for k in range(3)], seed=14, size=0.27)
    for x in (-0.5, 0.52):                                                   # a lantern either side of the step
        F.root(b, m.bark_light, [Vector((x, py - 1.95, 0)), Vector((x * 1.04, py - 1.98, 0.6)), Vector((x * 0.9, py - 2.06, 0.82)), Vector((x * 0.72, py - 2.1, 0.72))], 0.045, 0.02, verts=7)
        lantern(b, m, (x * 0.72, py - 2.1, 0.5), m.glow, 0.11)
    glade(b, m, W, D, 37, lambda x, y: math.hypot(x, (y - py) * 0.95) < 1.6 or (x > 0.8 and y < py - 1.35) or (abs(x) < 0.62 and y < -1.4), ferns=9, flowers=5, fallen=8)
    rects = [(0, py, 3.6, 3.6)]
    return rects, rects + [(0.4, py + 1.2, 2.0, 2.0)]


def build_ancient(b, g, m, wake=0.35):
    """A vast old oak sitting with its hands on its knees, most of the way asleep. wake (0..1) is how far its eyes have opened."""
    W, D = footprint(3)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    ty, tr = 0.9, 1.55
    buttress_roots(b, m, (0, ty, 0), tr, 7, 1.0, seed=31, z_top=1.6, thick=0.45)
    pts = trunk(b, m.bark_tex, (0, ty, 0.0), (0.0, ty + 0.1, 3.6), tr * 1.1, 1.2, bend=(0.0, 0, 0))
    b.blob(m.moss, (0, ty + 0.1, 3.55), (1.45, 1.35, 0.45))
    # The sleeping face in the bark: a heavy brow, glowing slit eyes, a long knotted nose, a
    # mouth like a split in the wood, a beard of moss.
    fy = ty - tr - 0.1
    b.blob(m.bark_tex, (0.0, fy + 0.1, 2.5), (0.95, 0.35, 0.22))           # brow
    for s in (-1, 1):
        b.blob(m.dark, (0.46 * s, fy - 0.12, 2.12), (0.36, 0.24, 0.17 + 0.13 * wake), rot=(0, 0.2 * s, 0))
        b.blob(m.glow, (0.44 * s, fy - 0.3, 2.15 + 0.03 * wake), (0.2 + 0.04 * wake, 0.09, 0.05 + 0.13 * wake), rot=(0, 0.2 * s, 0))
    F.root(b, m.bark_tex, [Vector((0, fy + 0.05, 2.3)), Vector((0, fy - 0.3, 1.85)), Vector((0.05, fy - 0.35, 1.6))], 0.2, 0.14, verts=12)
    b.blob(m.dark, (0.0, fy + 0.02, 1.25), (0.55, 0.15, 0.1))              # mouth
    for k in range(9):  # a beard of leaves, longest in the middle
        x = -0.72 + 0.18 * k
        frond(b, m, (x, fy - 0.06, 1.14 + 0.1 * abs(x)), (x * 1.05, fy - 0.26, 0.72 * abs(x) + 0.14), (0, -0.1, 0), seed=400 + k, size=0.19, tones=green_tones(m))
    for s in (-1, 1):  # and brows of them
        foliage(b, green_tones(m), (0.52 * s, fy + 0.05, 2.68 + 0.16 * wake), (0.5, 0.2, 0.16), seed=430 + s, leaves=22, size=0.18)
    # Great root-arms resting on the ground either side, gnarled fingers.
    for s in (-1, 1):
        sh = Vector((1.35 * s, ty - 0.4, 2.3))
        hand = Vector((2.4 * s, ty - 1.9, 0.15))
        F.root(b, m.bark_tex, F.curve(sh, hand, (0.5 * s, 0.2, 0.4), n=5), 0.38, 0.22, verts=14)
        for k in range(4):
            a = -math.pi / 2 + (k - 1.5) * 0.4 + (0.3 * s)
            d = Vector((math.cos(a) * 0.9 + 0.2 * s, math.sin(a), 0))
            F.root(b, m.bark_tex, F.curve(hand, hand + d * 0.6 - Vector((0, 0, 0.12)), (0, 0, 0.12), n=2), 0.12, 0.04, verts=8)
    # The crown: gnarled branches tipped with team leaves and glowing spore pods.
    top = pts[-1]
    for k in range(7):
        a = k / 7 * math.tau + 0.2
        tip = top + Vector((math.cos(a) * 1.9, math.sin(a) * 1.7, 1.4 + 0.5 * math.sin(a * 2)))
        F.root(b, m.bark_tex, F.curve(top, tip, (math.cos(a + 1) * 0.4, math.sin(a + 1) * 0.4, 0.4), n=4), 0.42, 0.08, verts=12)
        F.root(b, m.bark_tex, F.curve(top.lerp(tip, 0.55), tip + Vector((0.4 * (-1) ** k, -0.2, 0.25)), (0, 0, 0.1), n=3), 0.15, 0.04, verts=9)
        bough(b, m, tip + Vector((0, 0, 0.15)), 0.88 if math.sin(a) > -0.5 else 0.74, seed=40 + k, leaves=60, size=0.27, sprigs=3)
        fairy_light(b, m, tip + Vector((0.3, -0.45, -0.15)), 0.4 + 0.15 * (k % 3), m.glow if k % 2 else m.amber)
    for k, (dx, dy, dz, r) in enumerate(((-0.75, 0.5, 1.55, 0.9), (0.75, 0.55, 1.6, 0.9), (0.0, -0.1, 1.95, 0.95))):
        bough(b, m, top + Vector((dx, dy, dz)), r, seed=50 + k, leaves=66, size=0.27, sprigs=2)
    # A door in the root at its foot, a lantern in either hand's reach, and the glade it sits in.
    for s in (-1, 1):
        lantern(b, m, (1.9 * s, ty - 1.62, 1.32), m.amber if s < 0 else m.glow, 0.17)
        b.rod(m.leaf, (1.9 * s, ty - 1.55, 1.8), (1.9 * s, ty - 1.62, 1.55), 0.016, verts=5)
    for k in range(6):                                                       # moss on its shoulders and knuckles
        a = 0.3 + k * 0.5
        b.blob(m.moss if k % 2 else m.moss_light, (1.5 * math.cos(a), ty + 0.1 + 1.2 * math.sin(a), 2.55 + 0.1 * (k % 2)), (0.36, 0.3, 0.12))
    for x, y, h, c in ((-2.75, -0.4, 0.62, 0.32), (-2.45, -0.85, 0.42, 0.22), (2.8, 0.2, 0.6, 0.32), (2.55, -0.3, 0.4, 0.2)):
        F.mushroom(b, m.team_cap, m.cream, (x, y, 0.02), h, c, tilt=(0.1, -0.05), gill_mat=m.glow_dim)
    log = F.curve((0.9, -3.0, 0.2), (2.5, -2.45, 0.22), (0, 0.1, 0.0), n=3)                       # a fallen bough
    F.root(b, m.bark_tex, log, 0.2, 0.17, verts=12)
    b.blob(m.bark_light, log[0] + Vector((-0.1, -0.03, 0)), (0.05, 0.15, 0.15))
    for k in range(4):
        b.blob(m.moss_light if k % 2 else m.moss, log[0].lerp(log[-1], 0.2 + 0.2 * k) + Vector((0, 0, 0.16)), (0.2, 0.14, 0.07))
    flagstones(b, m, [(-0.1 + 0.18 * math.sin(k * 1.4), -1.65 - 0.4 * k) for k in range(5)], seed=24, size=0.3)
    glade(b, m, W, D, 43, lambda x, y: math.hypot(x, y - ty) < 2.35 or (abs(x) < 0.5 and y < 0) or (0.6 < x < 2.8 and -3.4 < y < -2.0), ferns=15, flowers=16, fallen=14)
    # A broken ring of old stones and glowcaps round its feet.
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.55
        b.box(m.old_stone, (math.cos(a) * 3.0, ty + math.sin(a) * 2.7, 0.3), (0.35, 0.25, 0.6), bevel=0.06, rot=(0.05, 0.08, a))
    glowcaps(b, m, (-1.7, -1.6, 0.05), 7, seed=33, spread=0.6, size=0.15)
    glowcaps(b, m, (1.0, -2.6, 0.05), 5, seed=34, spread=0.5, size=0.13)
    rects = [(0, ty, 2 * tr + 0.8, 2 * tr + 0.8)]
    return rects, rects + [(0, ty, 6.0, 6.0)]


def blade(b, path, width, light, dark, rib, cup=0.3, veins=0):
    """A leaf-shaped blade along `path`: narrow where it starts, widest a little before the middle, then
    sweeping in to a drawn-out point; creased down the middle, one side of the crease in shadow."""
    n = len(path) - 1

    def half(f):
        if f < 0.4:
            return 0.16 + 0.84 * math.sin(math.pi / 2 * f / 0.4) ** 0.85
        g = (f - 0.4) / 0.6
        return max(math.cos(math.pi / 2 * min(g / 0.9, 1.0)) ** 1.12, 0.07 * (1.0 - g))
    rows = []
    for k, p in enumerate(path):
        t = (path[min(k + 1, n)] - path[max(k - 1, 0)]).normalized()
        flat = Vector((-t.y, t.x, 0.0))
        flat = flat.normalized() if flat.length > 1e-3 else rows[-1][3]
        if rows and flat.dot(rows[-1][3]) < 0:
            flat = flat * -1.0
        up = t.cross(flat).normalized()
        up = up if up.z >= 0 or k and up.dot(rows[-1][4]) > 0 else up * -1.0
        w = width * half(k / n)
        rows.append((p + flat * w + up * (cup * w), p, p - flat * w + up * (cup * w), flat, up, w))
    for side, mat in ((0, light), (2, dark)):
        verts, faces = [], []
        for k, r in enumerate(rows):
            verts += [r[side], r[1].lerp(r[side], 0.5) - r[4] * (0.09 * r[5]), r[1]]
            if k:
                q = 3 * k
                for c in (0, 1):
                    faces += [[q - 3 + c, q - 2 + c, q + 1 + c], [q - 3 + c, q + 1 + c, q + c]]
        B.mesh(b, mat, verts, faces)
    for k in range(n):
        r = 0.02 * (1.0 - 0.75 * k / n) * width / 0.36
        b.rod(rib, path[k] + rows[k][4] * 0.008, path[k + 1] + rows[k + 1][4] * 0.008, r, verts=6)
    for q in range(veins):                                                   # veins sweeping forward from the crease
        k = int(n * (0.16 + 0.62 * q / max(veins - 1, 1)))
        z = min(k + max(2, n // 9), n)
        for side in (0, 2):
            b.rod(rib, rows[k][1] + rows[k][4] * 0.004, rows[z][1].lerp(rows[z][side], 0.82) + rows[z][4] * 0.004, 0.005 * width / 0.36, verts=4)


def great_bloom(b, m, at, open_, size=1.0):
    """The flower the Dryads come out of, taller than a man: a bud when open_ is 0, spread wide at 1, gold
    light in its heart. Every petal has the shape of a leaf."""
    at = Vector(at)
    for k in range(8):                                                       # sepals lying round it, in the team colour
        a = k / 8 * math.tau + 0.2
        d = Vector((math.cos(a), math.sin(a) * 0.95, 0))
        long = size * (1.12 if k % 2 else 0.96)
        path = [at + d * (0.12 * size + long * f) + Vector((0, 0, size * (0.1 + 0.3 * math.sin(f * 2.75)))) for f in (q / 14 for q in range(15))]
        blade(b, path, 0.23 * size, m.team_leaf_hi, m.team_leaf, m.team_leaf_low)
    b.cone(m.leaf_mid, at, at + Vector((0, 0, 0.45 * size)), 0.36 * size, verts=16, radius2=0.24 * size, smooth=True)
    b.blob(m.lamp, at + Vector((0, 0, 0.66 * size)), (0.22 * size, 0.22 * size, 0.28 * size))
    for k in range(9):                                                       # stamens
        a = k * 2.4
        tip = at + Vector((0.25 * math.cos(a) * size, 0.25 * math.sin(a) * size, (0.92 + 0.06 * (k % 3)) * size))
        b.rod(m.cream, at + Vector((0.1 * math.cos(a) * size, 0.1 * math.sin(a) * size, 0.6 * size)), tip, 0.016 * size, verts=5)
        b.blob(m.amber, tip, (0.042 * size,) * 3)
    for ring, (n, light, dark, wide, tall, lag) in enumerate(((6, m.petal_hi, m.petal, 0.35, 1.18, 0.25), (7, m.petal, m.petal_low, 0.39, 1.02, 0.0))):
        o = max(0.0, min(1.0, open_ * 1.25 - lag * (1 - open_)))              # the outer ring goes first
        for k in range(n):
            a = k / n * math.tau + ring * 0.45 - math.pi / 2
            d = Vector((math.cos(a), math.sin(a), 0))
            path = []
            for q in range(23):
                f = q / 22
                shut = (0.13 + 0.42 * math.sin(f * 2.95), 0.3 + tall * 1.1 * f)            # bellied, the points meeting at the top
                spread = (0.15 + 1.28 * f, 0.32 + (0.72 - 0.22 * ring) * math.sin(f * 2.25) - 0.1 * f)
                out, up = (shut[0] + (spread[0] - shut[0]) * o, shut[1] + (spread[1] - shut[1]) * o)
                path.append(at + (d * out + Vector((0, 0, up))) * size)
            blade(b, path, wide * size, light, dark, m.petal if ring == 0 else m.petal_low, cup=0.34 - 0.12 * o, veins=5)


def build_enchanted(b, g, m, open_=0.0):
    """A glade got up for a feast: slim silver birches in a ring, strung from one to the
    next with pennants in the team colour; and in the middle, the only pink in the wood, a flower taller than a man, from which the
    wood's daughters step. open_ (0..1) is how far it has opened."""
    W, D = footprint(2)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.15, D - 0.15, 0.06), bevel=0.25)
    cy = -0.1
    rng = random.Random(61)
    b.blob(m.moss_light, (0, cy, 0.05), (1.5, 1.42, 0.07))
    for k in range(20):                                                      # the fairy ring
        a = k / 20 * math.tau
        x, y = 1.36 * math.cos(a), cy + 1.28 * math.sin(a)
        if k % 4 == 0:
            F.mushroom(b, m.cream, m.cream, (x, y, 0.05), 0.24, 0.12, gill_mat=m.amber)
        else:
            blossom(b, m, x, y, 0.15, 0.085, (m.flower, m.petal_hi, m.amber)[k % 3], m.amber if k % 3 != 2 else m.cream, stem=False)
    great_bloom(b, m, (0, cy, 0.05), open_, 1.16)
    # The birches: tall and short, each leaning its own way, none of them meeting overhead.
    trees = []
    for k, (x, y, h, lx, ly) in enumerate(((-1.72, -0.75, 2.05, -0.14, -0.05), (-1.62, 0.85, 3.1, -0.05, 0.12), (-0.55, 1.95, 3.55, -0.12, 0.1), (0.75, 1.85, 2.9, 0.1, 0.12), (1.7, 0.75, 3.35, 0.12, 0.05), (1.78, -0.7, 2.3, 0.1, -0.08))):
        foot, top = Vector((x, y, 0)), Vector((x + lx, y + ly, h))
        pts = F.curve(foot, top, (-lx * 0.9, -ly * 0.9, 0), n=7)
        F.root(b, m.birch, pts, 0.105, 0.045, verts=14)
        for q in range(4):
            a = q * 1.57 + k
            F.root(b, m.birch, [foot + Vector((0, 0, 0.14)), foot + Vector((0.24 * math.cos(a), 0.24 * math.sin(a), 0.0))], 0.06, 0.02, verts=7)
        for q in range(9):
            c = pts[0].lerp(pts[-1], 0.08 + 0.085 * q)
            b.blob(m.birch_mark, c + Vector((0.045 * math.sin(q * 2.3), -0.085 + 0.004 * q, 0)), (0.055, 0.022, 0.014))
        for q, (dx, dy, dz, rad) in enumerate(((0.0, 0.0, 0.12, 0.44), (-0.34, 0.05, -0.18, 0.3), (0.34, -0.03, -0.26, 0.3))):
            at = top + Vector((dx, dy, dz))
            F.root(b, m.birch, [top - Vector((0, 0, 0.35)), at], 0.035, 0.015, verts=6)
            foliage(b, team_tones(m), at, (rad, rad * 0.95, rad * 0.68), seed=70 + 5 * k + q, leaves=34 if q == 0 else 22, size=0.155)
        foliage(b, green_tones(m), top + Vector((0.3 * (-1) ** k, -0.22, -0.12)), (0.17, 0.15, 0.11), seed=170 + k, leaves=11, size=0.13)
        trees.append(pts)
    for k, (u, v) in enumerate(zip(trees, trees[1:])):                       # the garland and its pennants
        a, z = u[0].lerp(u[-1], 0.66 if len(u) else 0), v[0].lerp(v[-1], 0.62)
        n = 7
        line = [a.lerp(z, i / n) - Vector((0, 0, 0.42 * math.sin(math.pi * i / n))) for i in range(n + 1)]
        for i in range(n):
            b.rod(m.leaf_mid, line[i], line[i + 1], 0.017, verts=5)
            c = line[i].lerp(line[i + 1], 0.5)
            run = (line[i + 1] - line[i])
            way = math.atan2(run.y, run.x)
            for q in range(3):                                               # each a little triangle of cloth
                w = 0.115 * (1 - q / 3)
                b.box(m.team if (i + k) % 3 else m.cream, c - Vector((0, 0.01, 0.055 + 0.085 * q)), (2 * w, 0.02, 0.09), bevel=0.0, rot=(0, 0, way))
    for x, y, z, tone in ((-1.95, -0.85, 1.3, m.amber), (1.98, -0.85, 1.5, m.amber), (0.1, 1.7, 1.75, m.amber)):
        b.rod(m.leaf, (x, y, z + 0.35), (x, y, z + 0.12), 0.012, verts=5)
        lantern(b, m, (x, y, z), tone, 0.12)
    # Spears for them to take up, stood ready in a stump.
    sx, sy = 1.55, -1.75
    b.cone(m.bark_tex, (sx, sy, 0), (sx, sy, 0.34), 0.3, verts=14, radius2=0.23, smooth=True)
    b.rod(m.bark_light, (sx, sy, 0.33), (sx, sy, 0.35), 0.21, verts=14)
    for k, (dx, dy) in enumerate(((-0.14, 0.05), (0.02, 0.1), (0.13, -0.02))):
        base, tip = Vector((sx + dx * 0.5, sy + dy * 0.5, 0.3)), Vector((sx + dx * 2.0, sy + dy * 2.0, 1.35 + 0.1 * k))
        b.rod(m.wood, base, tip, 0.026, verts=7)
        b.cone(m.silver, tip, tip + (tip - base).normalized() * 0.24, 0.055, verts=6)
        b.blob(m.team, tip, (0.05, 0.05, 0.06))
    flagstones(b, m, [(0.06 * math.sin(k * 2.0), -1.68 - 0.3 * k) for k in range(3)], seed=34, size=0.25)
    for k in range(34):                                                      # its petals round about, and the birches' leaves
        a, q = k * 2.39996, math.sqrt((k + 0.5) / 34)
        b.blob((m.petal_hi if k % 3 else m.petal) if q < 0.72 else (m.team_leaf_hi if k % 3 else m.team_leaf), (2.0 * q * math.cos(a), 2.4 * q * math.sin(a), 0.075), (0.07, 0.045, 0.018), rot=(0, 0, a))
    glade(b, m, W, D, 67, lambda x, y: math.hypot(x, y - cy) < 1.5 or (abs(x) < 0.4 and y < cy) or math.hypot(x - sx, y - sy) < 0.4, ferns=6, flowers=9, fallen=0)
    rects = [(0, cy, 3.6, 3.4)]
    return rects, rects + [(0, cy, 3.9, 4.2)]


BUILDINGS = {"grove": build_grove, "lantern": build_lantern, "hollow": build_hollow,
             "thornspire": build_thornspire, "moonwell": build_moonwell, "ancient": build_ancient,
             "enchanted": build_enchanted}
CELLS = {"grove": 3, "lantern": 1, "hollow": 2, "thornspire": 1, "moonwell": 2, "ancient": 3, "enchanted": 2}
SIZES = {"grove": (16.0, 2.4), "lantern": (7.0, 1.7), "hollow": (10.0, 1.0), "thornspire": (7.0, 1.7),
         "moonwell": (10.0, 1.0), "ancient": (16.0, 2.4), "enchanted": (10.0, 1.2)}


# ---------------------------------------------------------------- growth stages

def cocoon(b, m, rects, height, k, seed):
    """A cocoon of curling roots round the growing parts, rising to `height`, with spores glowing
    in it; stage 0 adds the seed pod split open in the middle."""
    rng = random.Random(seed + k)
    for cx, cy, w, d in rects:
        n = max(5, int((w + d) * 1.6))
        for i in range(n):
            a = i / n * math.tau + rng.uniform(-0.15, 0.15)
            ex, ey = math.cos(a) * (w / 2 + 0.15), math.sin(a) * (d / 2 + 0.15)
            base = Vector((cx + ex * 1.15, cy + ey * 1.15, -0.05))
            tip = Vector((cx + ex * 0.75, cy + ey * 0.75, max(height, 0.4) + 0.2 + rng.uniform(0.0, 0.5)))
            bend = Vector((math.cos(a + 1.5), math.sin(a + 1.5), 0)) * 0.3
            F.root(b, m.bark_tex if i % 3 else m.wood, F.curve(base, tip, bend, n=4), 0.14, 0.025, verts=8)
            if i % 2 == 0:
                b.blob(m.glow, tip + Vector((0, 0, 0.05)), (0.06,) * 3)
        if k == 0:  # the split seed pod
            pod = Vector((cx, cy, 0.35))
            b.blob(m.glow_dim, pod, (0.4, 0.4, 0.4))
            for j in range(5):
                a = j / 5 * math.tau
                b.blob(m.bark_tex, pod + Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, -0.05)), (0.25, 0.12, 0.38), rot=(0.4 * math.sin(a), -0.4 * math.cos(a), a))
        b.blob(m.moss_light, (cx, cy, 0.03), (w * 0.55, d * 0.55, 0.05))


def render_building(name, build, ortho, look_z, info, tiles):
    B.clear_all()
    stage = B.Stage(ortho, look_z)
    m = Mats()
    b = C.Builder(name)
    g = C.Builder(name + "_ground")
    rects, rising = build(b, g, m)
    layers = stage.render(b, g)
    tiles.append(B.preview_tile(*B.crop_save(name, layers, stage.anchor(), info)))
    for k, frac in enumerate(B.STAGE_CUTS):
        cut, undo = B.stage_cut(b, frac, rising)
        with b.rebuild("cocoon"):
            cocoon(b, m, rects, cut, k, seed=len(name))
        layers = stage.render(b, g)
        tiles.append(B.preview_tile(*B.crop_save(f"{name}_build{k}", layers, stage.anchor(), info)))
        with b.rebuild("cocoon"):
            pass
        undo()


def main():
    for d in (B.OUT, B.PREVIEW, B.TMP):
        os.makedirs(d, exist_ok=True)
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    info = {}
    path = os.path.join(B.OUT, "sprite_info.gd")
    if os.path.exists(path):  # keep the Human buildings' (and any others') anchors
        for line in open(path):
            if line.strip().startswith('"'):
                k = line.split('"')[1]
                nums = line.split("(")[1].split(")")[0].split(",")
                info[k] = (float(nums[0]), float(nums[1]))
    for name, build in BUILDINGS.items():
        if only and name not in only:
            continue
        tiles = []
        render_building(name, build, *SIZES[name], info, tiles)
        B.save_preview(tiles, os.path.join(B.PREVIEW, f"{name}_building_preview.png"))
    B.write_info(info)
    print("DONE")


main()
