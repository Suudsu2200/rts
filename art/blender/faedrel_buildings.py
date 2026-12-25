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


def rune_stone(b, m, x, y, h, lean=(0.0, 0.0), w=0.3):
    """A mossy standing stone with a rune glowing on its face."""
    b.cone(m.old_stone, (x, y, 0), (x + lean[0], y + lean[1], h), w, verts=6, radius2=w * 0.6)
    b.blob(m.moss_light, (x + lean[0], y + lean[1], h), (w * 0.62, w * 0.62, 0.07))
    b.blob(m.moss, (x, y, 0.05), (w * 1.35, w * 1.25, 0.1))
    f = Vector((x + lean[0] * 0.5, y + lean[1] * 0.5 - w * 0.74, h * 0.52))
    pts = [f + Vector(p) * w for p in ((-0.3, 0.0, 0.55), (0.3, 0.02, 0.2), (-0.3, -0.04, -0.2), (0.3, -0.06, -0.6))]
    for p, q in zip(pts, pts[1:]):
        b.rod(m.glow, p, q, 0.024, verts=6)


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
    rune_stone(b, m, -2.75, -2.75, 1.05, lean=(-0.08, 0.0))
    rune_stone(b, m, -2.85, -1.35, 1.25, lean=(-0.1, 0.05))
    rune_stone(b, m, 2.75, -1.1, 1.2, lean=(0.1, 0.0))
    rune_stone(b, m, 2.55, -2.85, 1.0, lean=(0.08, -0.05))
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
    W, D = footprint(1)
    g.box(m.moss_pad, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.2)
    cy = 0.3
    top = F.mushroom(b, m.team, m.cream, (0.0, cy, 0.0), 2.0, 0.62, tilt=(0.05, 0.0), gill_mat=m.glow_dim)
    for k in range(6):  # pale spots on the team cap
        a = k * 2.4
        b.blob(m.cream, top + Vector((math.cos(a) * 0.32, math.sin(a) * 0.32, 0.22)), (0.07, 0.07, 0.035))
    b.rod(m.leaf, top - Vector((0, 0, 0.2)), top - Vector((0, 0, 0.7)), 0.02, verts=5)
    b.blob(m.glow, top - Vector((0, 0, 0.82)), (0.2, 0.2, 0.26))          # the bulb of spores
    b.blob(m.glow_dim, top - Vector((0, 0, 0.82)), (0.27, 0.27, 0.1))
    F.mushroom(b, m.glow_dim, m.cream, (-0.45, cy - 0.25, 0.0), 1.2, 0.32, tilt=(-0.15, -0.1), gill_mat=m.gill)
    F.mushroom(b, m.amber, m.cream, (0.42, cy - 0.2, 0.0), 0.8, 0.24, tilt=(0.15, -0.1), gill_mat=m.gill)
    glowcaps(b, m, (0.0, cy - 0.35, 0.03), 6, seed=5, spread=0.55, size=0.09)
    b.blob(m.moss_light, (0.0, cy, 0.06), (0.4, 0.35, 0.1))
    return [(0, cy, 1.0, 1.0)], [(0, cy, 1.6, 1.6)]


def build_hollow(b, g, m):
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
    b.blob(m.glow, (-0.12, fy + 0.25, 0.35), (0.04, 0.03, 0.03))  # eyes glinting in the dark
    b.blob(m.glow, (0.1, fy + 0.25, 0.36), (0.04, 0.03, 0.03))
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
    # Claw-marked standing stones by the mouth, glowing mushrooms in the moss.
    for s, x in ((-1, -1.45), (1, 1.4)):
        b.box(m.old_stone, (x, fy + 0.1, 0.4), (0.32, 0.22, 0.85), bevel=0.06, rot=(0, 0.1 * s, 0.3 * s))
        for k in range(3):
            b.box(m.glow_dim, (x, fy - 0.02, 0.45 + 0.1 * k), (0.16, 0.02, 0.025), bevel=0.0, rot=(0.0, 0.5, 0.3 * s))
    glowcaps(b, m, (1.05, my + 0.6, 0.9), 5, seed=12, spread=0.4, size=0.1)
    glowcaps(b, m, (-1.2, fy - 0.3, 0.04), 4, seed=13, spread=0.35, size=0.1)
    rects = [(0, my, 3.4, 2.8)]
    return rects, rects


def build_thornspire(b, g, m):
    W, D = footprint(1)
    g.box(m.moss_pad, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.2)
    cy, top = 0.25, 2.8
    rng = random.Random(7)
    for v in range(3):  # three vines spiralling round each other
        pts = []
        for k in range(13):
            f = k / 12
            a = v * math.tau / 3 + f * 2.6 * math.pi
            r = 0.38 * (1 - f) + 0.12
            pts.append(Vector((math.cos(a) * r, cy + math.sin(a) * r, f * top)))
        F.root(b, m.bark_tex, pts, 0.16, 0.06, verts=10)
        for k in range(1, 12):  # thorns
            p = pts[k]
            out = Vector((p.x, p.y - cy, 0)).normalized()
            d = (out + Vector((0, 0, rng.uniform(-0.2, 0.5)))).normalized()
            b.cone(m.cream if k % 3 else m.bark_light, p + out * 0.08, p + d * 0.3, 0.035, verts=5)
    # The glowing seed pod at the top, in a cup of thorns.
    pod = Vector((0, cy, top + 0.25))
    b.blob(m.glow, pod, (0.26, 0.26, 0.34))
    b.blob(m.leaf, pod - Vector((0, 0, 0.18)), (0.3, 0.3, 0.14))
    for k in range(6):
        a = k / 6 * math.tau
        b.cone(m.bark_tex, pod + Vector((math.cos(a) * 0.2, math.sin(a) * 0.2, -0.15)), pod + Vector((math.cos(a) * 0.42, math.sin(a) * 0.42, 0.25)), 0.05, verts=5)
    for k in range(7):  # team leaves round its foot
        a = k / 7 * math.tau
        b.blob(m.team, (math.cos(a) * 0.5, cy + math.sin(a) * 0.45, 0.1), (0.22, 0.12, 0.06), rot=(0, 0, a))
    glowcaps(b, m, (0.0, cy - 0.45, 0.02), 3, seed=9, spread=0.35, size=0.08)
    return [(0, cy, 1.2, 1.2)], [(0, cy, 1.4, 1.4)]


def build_moonwell(b, g, m):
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
    for k in range(5):  # motes of light rising off it
        a = k * 1.3
        b.blob(m.silver, (math.cos(a) * 0.45, py + math.sin(a) * 0.4, 0.6 + 0.25 * k), (0.05,) * 3)
    # Six runed standing stones round it.
    for k in range(6):
        a = k / 6 * math.tau + 0.25
        x, y = math.cos(a) * 1.75, py + math.sin(a) * 1.75 * 1.15
        h = 1.4 + 0.3 * ((k * 7) % 3) / 2
        rot = (0.06 * math.sin(a * 3), 0.06 * math.cos(a * 2), a + math.pi / 2)
        b.box(m.old_stone, (x, y, h / 2), (0.42, 0.26, h), bevel=0.08, rot=rot)
        b.box(m.rune, (x - math.cos(a) * 0.14, y - math.sin(a) * 0.14, h * 0.55), (0.07, 0.06, 0.4), bevel=0.0, rot=rot)
        b.blob(m.moss, (x, y, h - 0.02), (0.24, 0.16, 0.08))
    # A great willow bowed over the pool from behind, its strands trailing down round it like a curtain
    # drawn back at the front, so the water shows.
    tt = trunk(b, m.bark_tex, (0.75, py + 1.8, 0.0), (0.1, py + 1.05, 3.0), 0.34, 0.17, bend=(0.45, 0.25, 0.3))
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
    for k, x in enumerate((-0.62, -0.2, 0.28, 0.7)):  # short ones over the water
        top = crown + Vector((x, -0.62, 0.42))
        frond(b, m, top, top + Vector((0, -0.06, -0.55 - 0.2 * (k % 2))), (0, -0.08, 0.05), seed=340 + k, size=0.17)
    tussocks(b, m, (0, py, 0.05), (2.0, 2.45, 0.0), 60, seed=23, size=0.2, skip=lambda p: math.hypot(p.x, p.y - py) < 1.45)
    for k in range(7):  # moonflowers
        a = k / 7 * math.tau + 0.6
        p = Vector((math.cos(a) * 1.35, py + math.sin(a) * 1.4, 0.06))
        b.blob(m.flower, p, (0.07, 0.07, 0.04))
    rects = [(0, py, 3.6, 3.6)]
    return rects, rects + [(0.4, py + 1.2, 2.0, 2.0)]


def build_ancient(b, g, m):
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
        b.blob(m.dark, (0.46 * s, fy - 0.12, 2.12), (0.36, 0.24, 0.24), rot=(0, 0.2 * s, 0))
        b.blob(m.glow, (0.44 * s, fy - 0.3, 2.17), (0.21, 0.09, 0.12), rot=(0, 0.2 * s, 0))
    F.root(b, m.bark_tex, [Vector((0, fy + 0.05, 2.3)), Vector((0, fy - 0.3, 1.85)), Vector((0.05, fy - 0.35, 1.6))], 0.2, 0.14, verts=12)
    b.blob(m.dark, (0.0, fy + 0.02, 1.25), (0.55, 0.15, 0.1))              # mouth
    for k in range(9):  # a beard of leaves, longest in the middle
        x = -0.72 + 0.18 * k
        frond(b, m, (x, fy - 0.06, 1.14 + 0.1 * abs(x)), (x * 1.05, fy - 0.26, 0.72 * abs(x) + 0.14), (0, -0.1, 0), seed=400 + k, size=0.19, tones=green_tones(m))
    for s in (-1, 1):  # and brows of them
        foliage(b, green_tones(m), (0.52 * s, fy + 0.05, 2.72), (0.5, 0.2, 0.16), seed=430 + s, leaves=22, size=0.18)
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
    # A broken ring of old stones and glowcaps round its feet.
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.55
        b.box(m.old_stone, (math.cos(a) * 3.0, ty + math.sin(a) * 2.7, 0.3), (0.35, 0.25, 0.6), bevel=0.06, rot=(0.05, 0.08, a))
    glowcaps(b, m, (-1.7, -1.6, 0.05), 7, seed=33, spread=0.6, size=0.15)
    glowcaps(b, m, (1.0, -2.6, 0.05), 5, seed=34, spread=0.5, size=0.13)
    tussocks(b, m, (0, 0, 0.05), (3.0, 3.75, 0.0), 120, seed=35, size=0.24, skip=lambda p: math.hypot(p.x, p.y - ty) < 2.0)
    for k in range(16):  # leaves it has let fall
        a = 2.4 * k
        rr = 1.9 + 0.09 * k
        b.blob(m.team_leaf if k % 3 else m.team_leaf_hi, (rr * math.cos(a) * 0.85, ty - 0.9 + rr * math.sin(a), 0.08), (0.14, 0.09, 0.03), rot=(0, 0, a))
    rects = [(0, ty, 2 * tr + 0.8, 2 * tr + 0.8)]
    return rects, rects + [(0, ty, 6.0, 6.0)]


def build_enchanted(b, g, m):
    W, D = footprint(2)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.15, D - 0.15, 0.06), bevel=0.25)
    cy = 0.25
    rng = random.Random(61)
    # The fairy ring: glowing flowers and toadstools round an old rune stone.
    b.blob(m.moss_light, (0, cy, 0.06), (1.15, 1.0, 0.08))
    for k in range(16):
        a = k / 16 * math.tau
        p = Vector((math.cos(a) * 0.95, cy + math.sin(a) * 0.8, 0.07))
        if k % 3 == 0:
            F.mushroom(b, m.glow_dim, m.cream, p, 0.22, 0.09)
        else:
            b.blob(m.violet if k % 2 else m.flower, p + Vector((0, 0, 0.04)), (0.07, 0.07, 0.05))
    b.box(m.old_stone, (0.0, cy + 0.15, 0.32), (0.42, 0.3, 0.62), bevel=0.08, rot=(0.05, -0.04, 0.2))
    b.box(m.rune, (0.06, cy - 0.01, 0.38), (0.09, 0.02, 0.32), bevel=0.0, rot=(0.05, -0.04, 0.2))
    b.blob(m.moss, (0.0, cy + 0.15, 0.64), (0.24, 0.17, 0.07))
    # Silver-barked trees round the back and sides, leaning in so their crowns meet overhead.
    centre = Vector((0.0, cy + 0.1, 0.0))
    angles = [0.3, 0.95, 1.57, 2.2, 2.85]  # behind and beside (pi/2 is straight back)
    for k, a in enumerate(angles):
        out = Vector((math.cos(a), math.sin(a) * 0.85, 0))
        foot = centre + out * 1.55
        h = 2.9 + 0.35 * ((k * 3) % 2)
        top = foot - out * 0.45 + Vector((0, 0, h))
        pts = F.curve(foot, top, (-out.x * 0.1, -out.y * 0.1, 0), n=6)
        F.root(b, m.birch, pts, 0.11, 0.045, verts=14)
        for j in range(5):  # dark birch marks
            q = pts[1 + j % 4]
            b.blob(m.birch_mark, q + Vector((0, -0.06, 0.07 * j)), (0.06, 0.025, 0.016), rot=(0, 0, a))
        b.blob(m.moss, foot + Vector((0, 0, 0.06)), (0.22, 0.18, 0.08))
        bough(b, m, top + Vector((0, 0, 0.12)), 0.6, seed=70 + k, leaves=44, size=0.19, sprigs=2)
        bough(b, m, top + out * 0.32 + Vector((0, 0, -0.42)), 0.36, seed=80 + k, leaves=24, size=0.17, sprigs=0, tones=green_tones(m))
        # A thin bough reaching in toward the middle, the bower, with a light hanging from it.
        mid = pts[3]
        reach = mid.lerp(centre + Vector((0, 0, h + 0.1)), 0.7)
        F.root(b, m.birch, F.curve(mid, reach, (0, 0, 0.35), n=4), 0.045, 0.015, verts=8)
        bough(b, m, reach, 0.27, seed=100 + k, leaves=20, size=0.15, sprigs=0)
        low = reach + Vector((0, 0, -0.65 - 0.25 * (k % 2)))
        b.rod(m.leaf, reach, low, 0.012, verts=5)
        b.blob(m.violet if k % 2 else m.amber, low, (0.08, 0.08, 0.1))
    for k in range(7):  # motes of light drifting in the bower
        a = k * 2.1
        b.blob(m.glow, (math.cos(a) * 0.6, cy + math.sin(a) * 0.45, 1.0 + 0.25 * k), (0.045,) * 3)
    # The gateway at the front: two slender trunks twisting round each other into an arch.
    fy = cy - 1.3
    for s in (-1, 1):
        pts = []
        for k in range(9):
            f = k / 8
            x = 0.75 * s * math.sin(f * math.pi * 0.5 + 0.2) * (1 - 0.15 * f)
            pts.append(Vector((x + 0.07 * math.sin(f * 9) * s, fy + 0.05 * math.cos(f * 9), f * 2.1)))
        pts.append(Vector((0.0, fy, 2.25)))
        F.root(b, m.birch, pts, 0.13, 0.06, verts=12)
    for x, r in ((-0.3, 0.27), (0.3, 0.27), (0.0, 0.34)):
        bough(b, m, (x, fy, 2.3 + 0.1 * (x == 0)), r, seed=95 + int(x * 10), leaves=24, size=0.16, sprigs=1)
    for x in (-0.3, 0.32):  # vines with flowers trailing from the arch
        top = Vector((x, fy - 0.03, 2.05))
        F.root(b, m.leaf, F.curve(top, top - Vector((0, 0, 0.7 + 0.2 * (x > 0))), (0.05, -0.02, 0), n=3), 0.02, 0.012, verts=5)
        for j in range(3):
            b.blob(m.flower if j % 2 else m.violet, top - Vector((0, 0.02, 0.2 + 0.22 * j)), (0.05, 0.04, 0.05))
    # A rack of leaf-bladed spears leaning on a mossy stone at the side.
    rx, ry = 1.5, cy - 0.95
    b.box(m.old_stone, (rx, ry, 0.25), (0.4, 0.3, 0.5), bevel=0.06, rot=(0, 0, 0.4))
    for j in range(3):
        base = Vector((rx - 0.25 + 0.17 * j, ry - 0.3, 0.0))
        tip = Vector((rx - 0.05 + 0.12 * j, ry + 0.15, 1.75 + 0.1 * j))
        b.rod(m.wood, base, tip, 0.03, verts=8)
        d = (tip - base).normalized()
        b.blob(m.silver, tip + d * 0.14, (0.06, 0.03, 0.18), rot=(0.25, -0.05 * j, 0.0))
    glowcaps(b, m, (-1.45, cy - 1.0, 0.04), 5, seed=66, spread=0.35, size=0.1)
    tussocks(b, m, (0, 0, 0.05), (2.0, 2.45, 0.0), 70, seed=67, size=0.2, skip=lambda p: math.hypot(p.x, (p.y - cy) * 1.15) < 1.2)
    rects = [(0, cy - 0.2, 3.6, 3.2)]
    return rects, rects + [(0, cy, 3.8, 3.8)]


BUILDINGS = {"grove": build_grove, "lantern": build_lantern, "hollow": build_hollow,
             "thornspire": build_thornspire, "moonwell": build_moonwell, "ancient": build_ancient,
             "enchanted": build_enchanted}
CELLS = {"grove": 3, "lantern": 1, "hollow": 2, "thornspire": 1, "moonwell": 2, "ancient": 3, "enchanted": 2}
SIZES = {"grove": (16.0, 2.4), "lantern": (5.5, 1.0), "hollow": (10.0, 1.0), "thornspire": (6.5, 1.5),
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
