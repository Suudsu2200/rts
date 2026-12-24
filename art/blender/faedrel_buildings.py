"""The Faedrel's buildings (docs/faedrel.md), rendered like the Human ones in buildings.py (whose
stage, passes, cropping and anchor bookkeeping this reuses) but grown, not built: organic,
asymmetric shapes of trunk, root, cap and old stone on pads of glowing moss.

  grove       the Heartgrove: a great tree with a broad, flat-topped canopy of team leaves like a
              parasol, glowing spore lanterns hanging from its boughs, a hollow in its trunk
              glowing amber between huge buttress roots, and glowcaps among the roots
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
        self.water_deep = C.material("moon_water_deep", (0.05, 0.2, 0.45), rough=0.05, emit=0.6)
        self.flower = C.material("moonflower", (0.85, 0.9, 1.0), rough=0.5, emit=0.6)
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

def build_grove(b, g, m):
    W, D = footprint(3)
    g.box(m.moss_pad, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    ty = 0.9
    tr = 1.15
    # Huge buttress roots and the trunk rising, leaning a little, the hollow at its foot.
    buttress_roots(b, m, (0, ty, 0), tr, 9, 1.4, seed=4, z_top=1.3, thick=0.38)
    pts = trunk(b, m.bark_tex, (0, ty, 0.0), (0.1, ty + 0.2, 4.6), tr * 1.15, 0.75, bend=(0.25, 0, 0))
    b.blob(m.dark, (0.0, ty - tr + 0.1, 0.85), (0.55, 0.25, 0.8))          # the hollow
    b.blob(m.amber, (0.0, ty - tr + 0.05, 0.75), (0.42, 0.18, 0.62))       # glowing inside
    b.blob(m.bark_tex, (0.0, ty - tr - 0.05, 1.7), (0.6, 0.25, 0.18))      # its lip of bark
    for s in (-1, 1):  # the doorway's root pillars
        F.root(b, m.bark_tex, F.curve((0.55 * s, ty - tr - 0.05, 1.6), (0.7 * s, ty - tr - 0.35, 0.0), (0.1 * s, -0.1, 0)), 0.2, 0.14, verts=12)
    # Boughs spreading out flat at the top, the parasol canopy on them.
    top = pts[-1]
    canopy_z = 5.3
    for k in range(6):
        a = k / 6 * math.tau + 0.3
        tip = Vector((math.cos(a) * 2.4, ty + 0.3 + math.sin(a) * 2.2, canopy_z - 0.35))
        F.root(b, m.bark_tex, F.curve(top, tip, (0, 0, 0.5), n=3), 0.38, 0.12, verts=12)
        # A spore lantern hanging from each bough.
        hang = top.lerp(tip, 0.7) + Vector((0, 0, 0.1))
        low = hang - Vector((0, 0, 1.0 + 0.3 * (k % 2)))
        b.rod(m.leaf, hang, low, 0.02, verts=5)
        b.blob(m.glow if k % 2 else m.amber, low, (0.17, 0.17, 0.22))
    b.blob(m.leaf, (0.1, ty + 0.3, canopy_z - 0.15), (2.9, 2.7, 0.45))     # the underside, dark
    F.leaf_cluster(b, m.team, (0.1, ty + 0.3, canopy_z + 0.15), 2.5, count=16, seed=11, flat=0.35)
    for k in range(9):  # spores glowing in the canopy's edge
        a = k / 9 * math.tau
        b.blob(m.glow, (0.1 + math.cos(a) * 2.6, ty + 0.3 + math.sin(a) * 2.4, canopy_z + 0.05), (0.08,) * 3)
    glowcaps(b, m, (-1.9, -1.2, 0.05), 7, seed=3, spread=0.8, size=0.16)
    glowcaps(b, m, (2.0, -0.6, 0.05), 6, seed=8, spread=0.7, size=0.14)
    for k in range(3):  # a few stepping stones to the hollow
        b.blob(m.old_stone, (0.15 * (k % 2) - 0.05, ty - tr - 0.8 - 0.55 * k, 0.04), (0.3, 0.22, 0.07))
    rects = [(0, ty, 2 * tr + 1.0, 2 * tr + 1.0)]
    return rects, rects + [(0.1, ty + 0.3, 6.0, 6.0)]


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
    b.blob(m.moss_light, (-0.4, my + 0.2, 1.35), (0.7, 0.6, 0.25))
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
        for k in range(4):
            b.blob(m.team, top - Vector((0, 0.02, 0.22 + 0.16 * k)), (0.12 - 0.015 * k, 0.04, 0.1))
    b.blob(m.glow, (-0.12, fy + 0.25, 0.35), (0.04, 0.03, 0.03))  # eyes glinting in the dark
    b.blob(m.glow, (0.1, fy + 0.25, 0.36), (0.04, 0.03, 0.03))
    # A young tree growing out of the mound's top.
    tt = trunk(b, m.bark_tex, (0.4, my + 0.4, 1.3), (0.55, my + 0.5, 2.9), 0.2, 0.09, bend=(0.15, 0, 0))
    F.leaf_cluster(b, m.team, tt[-1] + Vector((0, 0, 0.3)), 0.7, count=9, seed=2)
    F.leaf_cluster(b, m.leaf, tt[-1] + Vector((-0.35, 0.2, 0.0)), 0.45, count=5, seed=6)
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
    b.rod(m.water, (0, py, 0.3), (0, py, 0.32), pr * 0.7, verts=32)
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
    # A weeping tree bowed over the pool from behind, its team leaves trailing down.
    tt = trunk(b, m.bark_tex, (0.6, py + 1.75, 0.0), (0.1, py + 0.6, 3.0), 0.28, 0.12, bend=(0.4, 0.3, 0.3))
    crown = tt[-1]
    F.leaf_cluster(b, m.team, crown + Vector((0, 0, 0.2)), 0.85, count=9, seed=21, flat=0.5)
    for k in range(9):  # trailing fronds of leaves
        a = k / 9 * math.tau
        top = crown + Vector((math.cos(a) * 0.7, math.sin(a) * 0.6, 0.0))
        low = top + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, -1.1 - 0.3 * (k % 2)))
        F.root(b, m.team if k % 2 else m.leaf, F.curve(top, low, (math.cos(a) * 0.15, math.sin(a) * 0.15, 0), n=3), 0.07, 0.03, verts=6)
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
        b.blob(m.dark, (0.42 * s, fy + 0.05, 2.18), (0.28, 0.15, 0.12))
        b.box(m.glow, (0.42 * s, fy - 0.06, 2.18), (0.32, 0.03, 0.04), bevel=0.0, rot=(0, 0.12 * s, 0))
    F.root(b, m.bark_tex, [Vector((0, fy + 0.05, 2.3)), Vector((0, fy - 0.3, 1.85)), Vector((0.05, fy - 0.35, 1.6))], 0.2, 0.14, verts=12)
    b.blob(m.dark, (0.0, fy + 0.02, 1.25), (0.55, 0.15, 0.1))              # mouth
    for k in range(7):
        x = -0.6 + 0.2 * k
        F.root(b, m.moss, F.curve((x, fy - 0.03, 1.12), (x * 1.1, fy - 0.15, 0.55 - 0.1 * (k % 2)), (0, -0.05, 0), n=2), 0.09, 0.03, verts=6)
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
        F.leaf_cluster(b, m.team, tip + Vector((0, 0, 0.2)), 0.55, count=6, seed=40 + k)
        b.blob(m.glow, tip + Vector((0.25, -0.2, -0.25)), (0.12, 0.12, 0.16))
    F.leaf_cluster(b, m.leaf, top + Vector((0, 0.1, 0.9)), 0.9, count=8, seed=50)
    # A broken ring of old stones and glowcaps round its feet.
    for k in range(5):
        a = -math.pi / 2 + (k - 2) * 0.55
        b.box(m.old_stone, (math.cos(a) * 3.0, ty + math.sin(a) * 2.7, 0.3), (0.35, 0.25, 0.6), bevel=0.06, rot=(0.05, 0.08, a))
    glowcaps(b, m, (-1.7, -1.6, 0.05), 7, seed=33, spread=0.6, size=0.15)
    glowcaps(b, m, (1.0, -2.6, 0.05), 5, seed=34, spread=0.5, size=0.13)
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
        F.leaf_cluster(b, m.team, top + Vector((0, 0, 0.12)), 0.42, count=6, seed=70 + k)
        F.leaf_cluster(b, m.leaf, top + out * 0.25 + Vector((0, 0, -0.1)), 0.28, count=4, seed=80 + k)
        # A thin bough reaching in toward the middle, the bower, with a light hanging from it.
        mid = pts[3]
        reach = mid.lerp(centre + Vector((0, 0, h + 0.1)), 0.7)
        F.root(b, m.birch, F.curve(mid, reach, (0, 0, 0.35), n=4), 0.045, 0.015, verts=8)
        F.leaf_cluster(b, m.team, reach, 0.22, count=4, seed=100 + k)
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
    F.leaf_cluster(b, m.team, (0.0, fy, 2.35), 0.28, count=5, seed=95)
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
