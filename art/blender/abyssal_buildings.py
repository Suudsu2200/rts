"""The Abyssal Horde's buildings (docs/abyssal.md), rendered like the Human ones in buildings.py
(whose stage, passes, cropping and anchor bookkeeping this reuses): crude goblin work of black
stone, rusted iron, bone and hide, lit by hellfire, on pads of scorched, cracked earth.

  hellmaw    the Hellmaw: a mouth in the ground. A horned demon's skull as big as a hall roars out
             of a black crag over a lake of fire ringed with the fangs of its lower jaw; ribs
             rise on either side with team hides stretched between them; obelisks with fire bowls
             and team banners at the front, on ground split by the heat
  totem      the Skull Totem: a tall pole stacked with horned skulls, a brazier on top, a team
             hide banner, and chains of little skulls round its foot
  warren     the Goblin Warren: a mound of dirt and rubble burrowed full of holes, a crooked
             doorway of planks under a team hide awning, rat holes, bones and refuse
  altar      the Blood Altar: a stepped black stone dais with a slab running with blood, ringed
             by horned obelisks with burning sigils and braziers, team banners
  nest       the Brood Nest: a heap of webbed rubble and hide with egg sacs glowing green in
             it, broken bones and spines sticking out, a team rag flying from a spike
  bonespire  the Bone Spire: a jagged spire of fused vertebrae and ribs with a hellfire eye at
             its crest, team rags tied round it

Construction stages <name>_build0..2 replace the Human scaffolding: the building claws its way
up (cut off at the same heights as Human walls) out of a hellfire rift ringed by bone spikes.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/abyssal_buildings.py [-- hellmaw totem ...]
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import buildings as B  # noqa: E402
import abyssal as A  # noqa: E402

footprint = B.footprint


class Mats(A.Mats):
    def __init__(self):
        super().__init__()
        self.scorched = B.rough_surface("scorched", (0.02, 0.012, 0.01), (0.08, 0.05, 0.035), scale=6.0, bump=0.6)
        self.dirt = B.rough_surface("goblin_dirt", (0.04, 0.03, 0.02), (0.11, 0.08, 0.05), scale=5.0, bump=0.7)
        self.blackstone = B.rough_surface("blackstone", (0.02, 0.02, 0.022), (0.08, 0.075, 0.075), scale=4.0, bump=0.9, voronoi=True)
        self.planks = B.rough_surface("rot_planks", (0.05, 0.035, 0.02), (0.13, 0.09, 0.05), scale=10.0, bump=0.6)
        self.web = C.material("web", (0.6, 0.6, 0.55), rough=0.8)
        self.pit = C.material("pit_dark", (0.003, 0.002, 0.002), rough=1.0)
        self.old_bone = B.rough_surface("old_bone", (0.2, 0.15, 0.085), (0.6, 0.51, 0.36), scale=3.0, bump=0.5, rough=0.6)
        self.fang = C.material("fang", (0.72, 0.62, 0.42), rough=0.4)
        self.horn = B.rough_surface("demon_horn", (0.03, 0.02, 0.018), (0.1, 0.07, 0.055), scale=6.0, bump=0.6, rough=0.5)
        self.horn_ridge = C.material("horn_ridge", (0.035, 0.024, 0.022), rough=0.5)
        self.horn_tip = C.material("horn_tip", (0.3, 0.2, 0.12), rough=0.4)
        self.crust = C.material("lava_crust", (0.03, 0.016, 0.012), rough=0.95)
        self.lava = [C.material(f"lava_{k}", (0.55 + 0.45 * min(k / 3, 1), 0.02 + 0.3 * (k / 7) ** 1.5, 0.004 + 0.03 * k / 7), rough=0.4, emit=0.7 + 0.13 * k) for k in range(8)]
        self.blood_pool = C.material("blood_pool", (0.35, 0.0, 0.0), rough=0.05, emit=0.3)


def skull(b, m, at, s=1.0, horns=True, fwd=(0, -1, 0)):
    """A horned skull looking along fwd (default: toward the camera): cranium, eye holes, jaw."""
    at = Vector(at)
    f = Vector(fwd).normalized()
    side = Vector((0, 0, 1)).cross(f).normalized()
    up = Vector((0, 0, 1))
    b.blob(m.bone, at, (0.2 * s, 0.2 * s, 0.18 * s))
    b.blob(m.bone, at + f * 0.12 * s - up * 0.1 * s, (0.13 * s, 0.13 * s, 0.08 * s))
    for k in (-1, 1):
        b.blob(m.soot, at + f * 0.15 * s + side * 0.07 * k * s, (0.05 * s, 0.05 * s, 0.05 * s))
        b.blob(m.fire_dim, at + f * 0.17 * s + side * 0.07 * k * s, (0.02 * s, 0.02 * s, 0.02 * s))
        if horns:
            h0 = at + side * 0.14 * k * s + up * 0.1 * s
            b.cone(m.bone_dark, h0, h0 + (side * 0.25 * k - f * 0.15 + up * 0.25) * s, 0.06 * s, verts=8)


def brazier(b, m, at, s=1.0):
    at = Vector(at)
    b.cone(m.iron, at, at + Vector((0, 0, 0.18 * s)), 0.08 * s, verts=8, radius2=0.18 * s)
    b.blob(m.fire, at + Vector((0, 0, 0.24 * s)), (0.13 * s, 0.13 * s, 0.17 * s))
    b.blob(m.fire_dim, at + Vector((0, 0, 0.2 * s)), (0.18 * s, 0.18 * s, 0.08 * s))


def banner(b, m, top, w=0.4, h=0.8):
    top = Vector(top)
    b.rod(m.wood, top + Vector((0, -w / 2 - 0.05, 0)), top + Vector((0, w / 2 + 0.05, 0)), 0.025, verts=6)
    b.box(m.team, top + Vector((0.01, 0, -h / 2)), (0.03, w, h), bevel=0.01)
    b.cone(m.team, top + Vector((0.01, 0, -h)), top + Vector((0.01, 0, -h - 0.2)), w * 0.45, verts=3)


def rubble(b, m, center, n, spread, seed, size=0.2, mat=None):
    rng = random.Random(seed)
    c = Vector(center)
    for _ in range(n):
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.2, 1.0) * spread
        s = size * rng.uniform(0.5, 1.3)
        b.blob(mat or m.blackstone, c + Vector((math.cos(a) * d, math.sin(a) * d, s * 0.3)), (s, s * rng.uniform(0.7, 1.1), s * 0.7),
               rot=(rng.uniform(0, 1), rng.uniform(0, 1), rng.uniform(0, 6)))


# ---------------------------------------------------------------- the buildings
# Each builds the model into b and its ground pad into g and returns (rects, rising) as in
# buildings.py: rects is where the rift goes, rising the parts that rise.

def tusk(b, mats, base, out, length, r, curl=(0, 0, 0), n=8, rings=None):
    """A curved horn, rib or fang: smooth pieces tapering to a point, mats = (body, point), with
    ridges of `rings` round it."""
    base, d, curl = Vector(base), Vector(out).normalized(), Vector(curl)
    prev = base
    for k in range(n):
        f = (k + 1) / n
        p = base + d * length * f + curl * f * f
        r0, r1 = r * (1 - 0.92 * (k / n) ** 1.4), r * (1 - 0.92 * f ** 1.4)
        b.cone(mats[0] if f < 0.75 else mats[1], prev, p, r0, verts=14, radius2=r1, smooth=True)
        b.blob(mats[0] if f < 0.75 else mats[1], p, (r1,) * 3)
        if rings and f < 0.8:
            b.blob(rings, p, (r1 * 1.16, r1 * 1.16, r1 * 1.16))
        prev = p
    return prev


def crag(b, m, x, y, r, h, seed, lean=(0.0, 0.0), sides=6):
    """A splinter of black stone, chipped to a point."""
    rng = random.Random(seed)
    base, mid = Vector((x, y, 0)), Vector((x + lean[0] * 0.55, y + lean[1] * 0.55, h * 0.6))
    top = Vector((x + lean[0] + rng.uniform(-0.05, 0.05), y + lean[1], h))
    b.cone(m.blackstone, base, mid, r, verts=sides, radius2=r * 0.66)
    b.cone(m.blackstone, mid, top, r * 0.66, verts=sides)


def lava_crack(b, m, pts, w=0.05):
    """Fire showing through split ground."""
    for k in range(len(pts) - 1):
        p, q = Vector((*pts[k], 0.075)), Vector((*pts[k + 1], 0.075))
        thin = w * (1 - 0.7 * k / (len(pts) - 1))
        a, long, mid = math.atan2(q.y - p.y, q.x - p.x), (q - p).length, p.lerp(q, 0.5)
        b.box(m.pit, mid - Vector((0, 0, 0.01)), (long + thin * 2, thin * 3.4, 0.02), bevel=0.0, rot=(0, 0, a))
        b.box(m.fire_dim, mid + Vector((0, 0, 0.004)), (long + thin, thin * 1.9, 0.02), bevel=0.0, rot=(0, 0, a))
        b.box(m.fire, mid + Vector((0, 0, 0.012)), (long, thin * 0.8, 0.02), bevel=0.0, rot=(0, 0, a))


def hide_sail(b, m, a, c, low_a, low_c, sag=0.18):
    """A team-coloured hide stretched between two spars (a-low_a and c-low_c), torn along its foot."""
    a, c, low_a, low_c = (Vector(p) for p in (a, c, low_a, low_c))
    nx, nz = 6, 5
    grid = []
    for j in range(nz + 1):
        v = j / nz
        row = []
        for i in range(nx + 1):
            u = i / nx
            p = a.lerp(c, u).lerp(low_a.lerp(low_c, u), v)
            droop = sag * math.sin(u * math.pi) * (0.35 + 0.65 * v)
            tear = (0.16 if i % 2 else 0.0) if j == nz else 0.0
            row.append(p + Vector((0, 0, -droop + tear)))
        grid.append(row)
    verts = [p for row in grid for p in row]
    under = [p - Vector((0, 0, 0.045)) for p in verts]
    n = nx + 1
    faces = [[j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i] for j in range(nz) for i in range(nx)]
    k = len(verts)
    rim = [j * n for j in range(nz + 1)] + [nz * n + i for i in range(1, n)] + [j * n + nx for j in range(nz - 1, -1, -1)] + list(range(nx - 1, 0, -1))
    sides = [[rim[i], rim[(i + 1) % len(rim)], k + rim[(i + 1) % len(rim)], k + rim[i]] for i in range(len(rim))]
    B.mesh(b, m.team, verts + under, faces + [[k + q for q in reversed(f)] for f in faces] + sides)
    for p in (a, c, low_a, low_c):
        b.blob(m.rust, p, (0.05, 0.05, 0.05))


def great_skull(b, m, at, s, pitch):
    """The Hellmaw's head: a horned demon's skull thrown back in a roar, fire in its eyes."""
    at = Vector(at)
    f, u, side = Vector((0, -math.cos(pitch), math.sin(pitch))), Vector((0, math.sin(pitch), math.cos(pitch))), Vector((1, 0, 0))

    def on(x, y, z):
        return at + (side * x + f * y + u * z) * s

    lie = (-pitch, 0, 0)
    b.blob(m.old_bone, on(0, -0.12, 0.16), (0.62 * s, 0.72 * s, 0.54 * s), rot=lie)                     # cranium
    b.blob(m.old_bone, on(0, 0.42, 0.08), (0.47 * s, 0.42 * s, 0.36 * s), rot=lie)                       # face
    b.blob(m.old_bone, on(0, 0.84, -0.09), (0.27 * s, 0.46 * s, 0.2 * s), rot=lie)                       # muzzle
    b.blob(m.old_bone, on(0, 0.72, 0.1), (0.1 * s, 0.4 * s, 0.13 * s), rot=lie)                          # its ridge
    for k in (-1, 1):
        b.blob(m.old_bone, on(0.4 * k, 0.4, -0.14), (0.2 * s, 0.36 * s, 0.14 * s), rot=lie)               # cheekbones
        b.blob(m.pit, on(0.255 * k, 0.6, 0.17), (0.18 * s, 0.17 * s, 0.155 * s), rot=lie)                 # eyes
        b.blob(m.fire_dim, on(0.262 * k, 0.665, 0.2), (0.13 * s, 0.12 * s, 0.105 * s), rot=lie)
        b.blob(m.fire, on(0.268 * k, 0.72, 0.225), (0.075 * s, 0.07 * s, 0.06 * s), rot=lie)
        tusk(b, (m.old_bone, m.bone_dark), on(0.05 * k, 0.72, 0.3), side * 0.95 * k + u * 0.42 - f * 0.45, 0.52 * s, 0.1 * s, n=5)  # brow
        b.cone(m.pit, on(0.05 * k, 1.2, 0.03), on(0.125 * k, 0.93, 0.09), 0.022 * s, verts=10, radius2=0.06 * s, smooth=True)  # nostrils, slits
        b.blob(m.old_bone, on(0.2 * k, 0.95, -0.17), (0.09 * s, 0.24 * s, 0.09 * s), rot=lie)            # gums
        for j in range(5):                                                                              # upper teeth
            y, long = 1.16 - 0.17 * j, (0.42, 0.26, 0.3, 0.2, 0.16)[j]
            tusk(b, (m.fang, m.bone_dark), on((0.13 + 0.05 * j) * k, y, -0.22), -u + f * 0.12, long * s, 0.062 * s, n=4)
        # The horns: out, up, and hooked in at the tips, ridged like a ram's.
        tusk(b, (m.horn, m.horn_tip), on(0.46 * k, -0.05, 0.38), side * k + u * 0.25, 1.35 * s, 0.24 * s,
             curl=side * -0.45 * k * s + u * 1.15 * s - f * 0.1 * s, n=11, rings=m.horn_ridge)
        tusk(b, (m.horn, m.horn_tip), on(0.5 * k, 0.12, 0.04), side * k * 0.9 + f * 0.3 - u * 0.15, 0.55 * s, 0.11 * s, curl=f * 0.3 * s + u * 0.12 * s, n=6)
    for y, z in ((0.55, 0.42), (0.3, 0.55), (0.02, 0.69), (-0.28, 0.72), (-0.55, 0.62)):                 # a crest
        tusk(b, (m.bone_dark, m.horn_tip), on(0, y, z - 0.04), u - f * 0.55, 0.26 * s, 0.07 * s, n=4)
    for k in (-1, 0, 1):                                                                                # war paint in the team colour
        b.rod(m.team_paint, on(0.1 * k, 0.72, 0.262 - 0.02 * abs(k)), on(0.16 * k, 0.3, 0.455 - 0.03 * abs(k)), 0.035 * s, verts=8)


def obelisk(b, m, x, y, h, seed):
    """A fang of black stone cut with a burning rune, a fire bowl on top and a banner down its front."""
    b.cone(m.blackstone, (x, y, 0), (x, y, 0.3), 0.52, verts=6, radius2=0.44)
    b.cone(m.blackstone, (x, y, 0.28), (x, y, h), 0.36, verts=6, radius2=0.24)
    for k in range(6):
        a = k / 6 * math.tau + 0.3
        tusk(b, (m.iron, m.rust), (x + 0.24 * math.cos(a), y + 0.24 * math.sin(a), h - 0.05), (math.cos(a), math.sin(a), 0.9), 0.32, 0.045, n=3)
    b.cone(m.iron, (x, y, h - 0.04), (x, y, h + 0.16), 0.16, verts=12, radius2=0.29, smooth=True)
    b.blob(m.fire_dim, (x, y, h + 0.17), (0.25, 0.25, 0.09))
    b.blob(m.fire, (x, y, h + 0.27), (0.15, 0.15, 0.2))
    b.cone(m.fire, (x, y, h + 0.35), (x + 0.03, y, h + 0.72), 0.1, verts=10, smooth=True)
    b.rod(m.iron, (x - 0.33, y - 0.37, h - 0.28), (x + 0.33, y - 0.37, h - 0.28), 0.028, verts=8)
    b.box(m.team, (x, y - 0.39, h - 0.75), (0.5, 0.035, 0.92), bevel=0.01, rot=(-0.05, 0, 0))
    for k in (-1, 0, 1):
        b.cone(m.team, (x + 0.165 * k, y - 0.415, h - 1.18), (x + 0.165 * k, y - 0.43, h - 1.42 - 0.08 * (k == 0)), 0.085, verts=4)
    skull(b, m, (x, y - 0.43, h - 0.62), s=0.62)


def chain(b, m, a, c, sag, links=16):
    a, c = Vector(a), Vector(c)
    pts = [a.lerp(c, k / links) - Vector((0, 0, sag * math.sin(k / links * math.pi))) for k in range(links + 1)]
    for k in range(links):
        d = (pts[k + 1] - pts[k]) * 0.62
        q = pts[k].lerp(pts[k + 1], 0.5)
        b.rod(m.rust, q - d, q + d, 0.04 if k % 2 else 0.028, verts=8)


def build_hellmaw(b, g, m):
    """A mouth in the ground: a demon's skull as big as a hall roars up out of a black crag; the
    fangs of its lower jaw ring a lake of fire; its ribs rise on either side with hides stretched
    between them. Everything stands on ground the heat has split."""
    W, D = footprint(3)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.16, D - 0.16, 0.06), bevel=0.25)
    rng = random.Random(11)
    px, py, rx, ry = 0.0, -1.15, 1.72, 1.62                                       # the lake
    # Split ground, running out from it.
    for pts in (((-1.5, -2.2), (-2.0, -2.6), (-2.1, -3.0), (-2.7, -3.5)), ((1.5, -2.3), (1.9, -2.75), (2.4, -2.8), (2.95, -3.45)), ((0.5, -2.8), (0.35, -3.2), (0.7, -3.75)),
                ((1.8, -0.8), (2.35, -0.6), (2.6, -0.95), (3.15, -0.8)), ((-1.8, -1.0), (-2.4, -1.15), (-2.7, -0.75), (-3.15, -0.85)), ((-2.0, -2.6), (-1.6, -3.1), (-1.75, -3.6)),
                ((2.2, 2.6), (2.6, 3.0), (3.1, 3.1)), ((-2.2, 2.7), (-2.7, 2.9), (-2.9, 3.5))):
        lava_crack(b, m, pts, 0.06)
    # The lake: fire, brighter toward the middle, with plates of crust adrift on it.
    b.blob(m.pit, (px, py, 0.08), (rx + 0.24, ry + 0.24, 0.05))
    for k, tone in enumerate(m.lava):
        f = 1.0 - k / len(m.lava)
        b.blob(tone, (px, py + 0.35 * (1 - f), 0.1 + 0.011 * k), (rx * f ** 0.8, ry * f ** 0.8, 0.04))
    for _ in range(26):
        a, q = rng.uniform(0, math.tau), rng.uniform(0.3, 0.95)
        s = rng.uniform(0.05, 0.25) * (0.5 + 0.5 * q)
        b.cone(m.crust, (px + rx * q * math.cos(a), py + ry * q * math.sin(a), 0.1), (px + rx * q * math.cos(a), py + ry * q * math.sin(a), 0.255), s, verts=rng.choice((5, 6, 7)), radius2=s * 0.85)
    # Its rim: a jaw of black stone, set with fangs that curve in over the fire.
    for k in range(26):
        a = k / 26 * math.tau
        if math.sin(a) > 0.72:
            continue                                                             # the skull is there
        p = Vector((px + (rx + 0.2) * math.cos(a), py + (ry + 0.2) * math.sin(a), 0))
        s = rng.uniform(0.26, 0.38)
        b.blob(m.blackstone, p + Vector((0, 0, 0.1)), (s, s * 0.9, 0.3), rot=(rng.uniform(-0.2, 0.2), 0, a))
    for k in range(15):
        a = math.pi * (0.84 + 1.32 * k / 14)
        big = (0.92, 0.5, 0.66, 0.5)[k % 4] * (1.25 if k in (3, 11) else 1.0)
        p = Vector((px + (rx + 0.13) * math.cos(a), py + (ry + 0.13) * math.sin(a), 0.2))
        inward = Vector((-math.cos(a), -math.sin(a), 0))
        tusk(b, (m.fang, m.bone_dark), p, Vector((0, 0, 1)) - inward * 0.32, big, 0.155 if big > 0.6 else 0.11, curl=inward * big * 0.62, n=6)
    # The crag it comes out of.
    for x, y, r, h, lean in ((0.0, 3.0, 1.15, 5.3, (0.1, 0.2)), (-1.05, 2.75, 0.95, 4.3, (-0.35, 0.2)), (1.1, 2.85, 0.95, 4.6, (0.35, 0.15)), (-1.95, 2.6, 0.75, 2.9, (-0.45, 0.1)),
                             (2.0, 2.65, 0.75, 3.2, (0.45, 0.1)), (-0.6, 2.2, 0.9, 2.9, (-0.15, 0.0)), (0.65, 2.2, 0.9, 2.7, (0.15, 0.0)), (-1.55, 1.75, 0.68, 1.8, (-0.3, -0.1)),
                             (1.6, 1.75, 0.68, 1.65, (0.3, -0.1)), (-2.6, 2.9, 0.5, 1.7, (-0.3, 0.1)), (2.65, 3.0, 0.5, 1.8, (0.3, 0.1)), (-2.45, 1.95, 0.42, 1.0, (-0.25, 0.0)), (2.5, 2.0, 0.42, 1.1, (0.25, 0.0))):
        crag(b, m, x, y, r, h, seed=int(x * 10 + y * 100), lean=lean)
    for pts in (((-0.75, 1.45, 1.9), (-1.0, 1.55, 1.3), (-0.85, 1.2, 0.8), (-1.0, 0.75, 0.25)), ((0.8, 1.45, 1.8), (1.02, 1.5, 1.2), (0.86, 1.2, 0.7), (1.02, 0.75, 0.25))):  # fire running down to the lake
        for p, q in zip(pts, pts[1:]):
            b.rod(m.fire_dim, p, q, 0.075, verts=10)
            b.rod(m.fire, Vector(p) + Vector((0, -0.03, 0.03)), Vector(q) + Vector((0, -0.03, 0.03)), 0.045, verts=10)
            b.blob(m.fire_dim, q, (0.075, 0.075, 0.075))
    great_skull(b, m, (0.0, 1.35, 2.35), 1.5, 0.3)
    b.blob(m.pit, (0, 0.95, 1.25), (0.72, 0.62, 0.62))                            # its throat, and the glow in it
    b.blob(m.lava[1], (0, 0.62, 1.05), (0.5, 0.42, 0.42))
    for x, w, tone in ((0.0, 0.62, m.lava[1]), (0.03, 0.46, m.lava[3]), (0.0, 0.26, m.lava[5])):   # fire pouring from it into the lake
        b.blob(tone, (x, 0.36 - w * 0.1, 0.3 - w * 0.2), (w, 0.62, 0.32), rot=(-0.55, 0, 0))
    # Ribs either side of the lake, hides stretched between them.
    for s in (-1, 1):
        tops, lows = [], []
        for k, (y, h) in enumerate(((0.95, 2.75), (-0.35, 2.5), (-1.65, 2.15))):
            root = Vector((s * 2.72, y, 0))
            b.blob(m.blackstone, root, (0.36, 0.32, 0.24))
            tusk(b, (m.old_bone, m.bone_dark), root, (s * 0.22, 0, 1), h, 0.185, curl=(-s * 1.75, 0, -0.12), n=10)
            at = [root + Vector((s * 0.22, 0, 1)).normalized() * h * f + Vector((-s * 1.75, 0, -0.12)) * f * f for f in (0.68, 0.2)]
            tops.append(at[0] + Vector((s * 0.12, 0, 0.12)))
            lows.append(at[1] + Vector((s * 0.24, 0, 0)))
            tusk(b, (m.bone_dark, m.horn_tip), at[1] + Vector((s * 0.1, 0, 0.35)), (s, 0, 0.7), 0.42, 0.075, n=4)
        for k in range(2):
            hide_sail(b, m, tops[k], tops[k + 1], lows[k], lows[k + 1])
        obelisk(b, m, s * 2.62, -3.05, 2.1, seed=s)
        chain(b, m, (s * 2.62, -3.05, 1.95), (s * 2.35, -1.62, 2.05), 0.45, links=12)
    # Bones, skulls and stakes: what's left of whoever fed it.
    for x, y, s, look in ((-1.35, -3.45, 0.95, (0.3, -1, 0)), (-1.75, -3.3, 0.7, (-0.5, -1, 0)), (-1.5, -3.2, 0.6, (0, -1, 0.3)), (1.45, -3.5, 0.85, (-0.2, -1, 0)), (1.1, -3.62, 0.6, (0.5, -1, 0))):
        skull(b, m, (x, y, 0.16 * s + 0.05), s=s, horns=s > 0.8, fwd=look)
    for x, y, a in ((-1.05, -3.5, 0.4), (-1.95, -3.62, -0.5), (1.75, -3.65, 0.9), (0.85, -3.35, -0.3), (2.05, -3.45, 0.1)):
        d = Vector((math.cos(a), math.sin(a), 0)) * 0.22
        c = Vector((x, y, 0.1))
        b.rod(m.bone, c - d, c + d, 0.036, verts=10)
        for e in (c - d, c + d):
            b.blob(m.bone, e, (0.06, 0.06, 0.05))
    for s in (-1, 1):
        for k in range(5):
            y = 1.55 + 0.42 * k
            tusk(b, (m.wood, m.iron), (s * 3.08, y, 0), (s * 0.35, 0, 1), 0.75 + 0.15 * (k % 2), 0.07, n=4)
        rubble(b, m, (s * 3.0, -2.1, 0.0), 5, 0.4, seed=4 + s, size=0.17)
        rubble(b, m, (s * 1.9, 3.7, 0.0), 6, 0.6, seed=8 + s, size=0.2)
    rects = [(0, py, 3.6, 3.4)]
    return rects, rects + [(0, 0, 6.6, 8.0)]


def build_totem(b, g, m):
    W, D = footprint(1)
    g.box(m.scorched, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.2)
    cy = 0.25
    b.rod(m.wood, (0, cy, 0.0), (0, cy, 2.5), 0.1, verts=8)
    for k, z in enumerate((0.7, 1.25, 1.8)):
        skull(b, m, (0.08, cy, z), s=0.9 - 0.1 * k, horns=k != 1)
    brazier(b, m, (0, cy, 2.45), s=1.1)
    b.box(m.team, (0.0, cy + 0.32, 1.65), (0.04, 0.4, 0.8), bevel=0.02)
    b.rod(m.wood, (0.0, cy + 0.1, 2.05), (0.0, cy + 0.55, 2.05), 0.025, verts=6)
    for k in range(8):
        a = k / 8 * math.tau
        b.blob(m.bone, (math.cos(a) * 0.45, cy + math.sin(a) * 0.4, 0.07), (0.08, 0.07, 0.07))
    rubble(b, m, (0, cy, 0.0), 5, 0.5, seed=7, size=0.1)
    return [(0, cy, 1.0, 1.0)], [(0, cy, 1.6, 1.6)]


def build_warren(b, g, m):
    W, D = footprint(2)
    g.box(m.dirt, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    cy = 0.45

    def on_mound(a, h):
        """A point on the mound's surface at angle a round it and height fraction h."""
        r = math.sqrt(max(1.0 - h * h, 0.0))
        return Vector((math.cos(a) * 1.35 * r, cy + math.sin(a) * 1.15 * r, 1.0 * h))

    b.blob(m.dirt, (0.0, cy, 0.0), (1.35, 1.15, 1.0))                     # the mound
    b.blob(m.dirt, (-0.55, cy + 0.45, 0.55), (0.6, 0.5, 0.6))              # a lump on its back
    rng = random.Random(4)
    for k in range(14):  # stones and old planks pushed up through the dirt
        p = on_mound(rng.uniform(0, math.tau), rng.uniform(0.1, 0.8))
        if k % 3 == 0:
            b.box(m.planks, p, (0.4, 0.08, 0.05), bevel=0.01, rot=(rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(0, 3)))
        else:
            sz = rng.uniform(0.1, 0.2)
            b.blob(m.blackstone, p, (sz, sz, sz * 0.7))
    for a, h, r in ((-0.6, 0.45, 0.13), (-2.4, 0.4, 0.12), (0.5, 0.75, 0.11), (-1.1, 0.8, 0.1), (2.6, 0.3, 0.12)):
        p = on_mound(a, h)                                                 # burrow holes, rimmed with dirt
        b.blob(m.dirt, p, (r * 1.5, r * 1.5, r * 0.7))
        b.blob(m.pit, p + (p - Vector((0, cy, 0))).normalized() * 0.04, (r, r, r * 0.8))
    # The doorway in front: a crooked plank frame round a dark tunnel, a team hide awning on spears.
    door = Vector((0.15, cy - 1.12, 0.0))
    b.blob(m.pit, door + Vector((0, 0.05, 0.35)), (0.42, 0.2, 0.45))
    for s_ in (-1, 1):
        b.box(m.planks, door + Vector((0.45 * s_, -0.05, 0.4)), (0.1, 0.1, 0.85), bevel=0.01, rot=(0, 0.08 * s_, 0))
        b.rod(m.wood, door + Vector((0.65 * s_, -0.55, 0.0)), door + Vector((0.6 * s_, -0.5, 1.15)), 0.035, verts=6)
        b.cone(m.rust, door + Vector((0.6 * s_, -0.5, 1.15)), door + Vector((0.59 * s_, -0.5, 1.35)), 0.05, verts=4)
    b.box(m.planks, door + Vector((0, -0.05, 0.85)), (1.05, 0.1, 0.1), bevel=0.01, rot=(0, 0.06, 0))
    b.box(m.team, door + Vector((0, -0.35, 1.05)), (1.35, 0.7, 0.04), bevel=0.01, rot=(-0.3, 0, 0))
    banner(b, m, (-0.9, cy - 0.75, 1.5), w=0.35, h=0.7)
    b.rod(m.wood, (-0.9, cy - 0.75, 0.0), (-0.9, cy - 0.75, 1.55), 0.03, verts=6)
    for k in range(6):                                                     # bones and refuse by the door
        a = k * 1.3
        p0 = Vector((1.0 + 0.3 * math.cos(a), cy - 1.35 + 0.2 * math.sin(a), 0.05))
        b.rod(m.bone, p0, p0 + Vector((0.2 * math.cos(a + 0.6), 0.15 * math.sin(a + 0.6), 0.03)), 0.03, verts=5)
    brazier(b, m, (-1.45, cy - 1.25, 0.0), s=0.9)
    rects = [(0, cy, 3.0, 2.6)]
    return rects, rects + [(0, cy, 5.0, 5.0)]


def build_altar(b, g, m):
    W, D = footprint(2)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    cy = 0.35
    for k, (w, h) in enumerate(((2.6, 0.25), (2.0, 0.25), (1.4, 0.3))):
        b.box(m.blackstone, (0, cy, 0.12 + 0.25 * k), (w, w * 0.9, h), bevel=0.04)
    b.box(m.blackstone, (0, cy, 1.0), (1.0, 0.55, 0.3), bevel=0.05)        # the slab
    b.box(m.blood_pool, (0, cy, 1.16), (0.85, 0.42, 0.03), bevel=0.01)
    for s in (-1, 1):                                                     # blood running down the steps
        b.box(m.crimson, (0.45 * s, cy - 0.3, 0.6), (0.08, 0.04, 0.8), bevel=0.01)
    # Horned obelisks at the corners with burning sigils, braziers between.
    for sx in (-1, 1):
        for sy in (-1, 1):
            p = Vector((1.25 * sx, cy + 1.1 * sy, 0.0))
            b.cone(m.blackstone, p, p + Vector((0, 0, 2.2)), 0.22, verts=4, radius2=0.08)
            b.blob(m.fire, p + Vector((0.2 * sx * 0 + 0.21, 0, 1.4)), (0.02, 0.06, 0.09))
            b.cone(m.bone_dark, p + Vector((0, 0.05 * sy, 2.1)), p + Vector((-0.15, 0.3 * sy, 2.5)), 0.06, verts=6)
    for s in (-1, 1):
        brazier(b, m, (1.35 * s, cy - 0.2, 0.0), s=1.0)
    b.box(m.team, (0.0, cy - 0.3, 0.98), (0.9, 0.04, 0.32), bevel=0.01)   # a team hide draped over the slab's front
    b.box(m.team, (0.0, cy - 0.65, 0.5), (0.6, 0.04, 0.55), bevel=0.01, rot=(0.6, 0, 0))
    skull(b, m, (0.0, cy, 1.33), s=0.9)
    rects = [(0, cy, 3.0, 2.8)]
    return rects, rects + [(0, cy, 5.0, 5.0)]


def build_nest(b, g, m):
    W, D = footprint(2)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    cy = 0.35
    b.blob(m.belly, (0, cy, 0.0), (1.4, 1.25, 0.7))                        # a heap of hide and rubble
    rubble(b, m, (0, cy, 0.0), 14, 1.5, seed=9, size=0.22)
    rng = random.Random(3)
    for k in range(13):  # glowing egg sacs clustered over it
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.0, 1.0)
        z = 0.7 * math.sqrt(max(1.0 - d * d, 0.0)) + 0.05
        sz = rng.uniform(0.14, 0.22)
        b.blob(m.ichor, (math.cos(a) * d * 1.2, cy + math.sin(a) * d * 1.05, z), (sz, sz, sz * 1.15))
    for k in range(12):  # strands of web stretched between the spines
        a = k / 12 * math.tau
        p0 = Vector((math.cos(a) * 1.55, cy + math.sin(a) * 1.4, 0.05))
        p1 = Vector((math.cos(a + 2.0) * 0.6, cy + math.sin(a + 2.0) * 0.5, 1.4))
        b.rod(m.web, p0, p1, 0.012, verts=4)
    for k in range(7):  # spines and bones jutting out
        a = k / 7 * math.tau + 0.3
        p = Vector((math.cos(a) * 1.0, cy + math.sin(a) * 0.9, 0.4))
        b.cone(m.bone, p, p + Vector((math.cos(a) * 0.6, math.sin(a) * 0.5, 1.0)), 0.07, verts=6)
    b.cone(m.bone_dark, (0.3, cy + 0.2, 0.6), (0.4, cy + 0.1, 2.4), 0.08, verts=6)
    banner(b, m, (0.38, cy + 0.12, 2.3), w=0.35, h=0.6)
    rects = [(0, cy, 3.2, 3.0)]
    return rects, rects + [(0, cy, 5.0, 5.0)]


def build_bonespire(b, g, m):
    W, D = footprint(1)
    g.box(m.scorched, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.2)
    cy = 0.25
    for k in range(9):  # stacked vertebrae, narrowing
        z = 0.15 + k * 0.32
        r = 0.42 - 0.03 * k
        b.blob(m.bone if k % 2 else m.bone_dark, (0.03 * math.sin(k), cy, z), (r, r * 0.9, 0.16))
        for s in (-1, 1):
            b.cone(m.bone, (0.0, cy + r * 0.8 * s, z), (-0.1, cy + (r + 0.35) * s, z + 0.25), 0.05, verts=5)
    top = Vector((0.1, cy, 3.1))
    skull(b, m, top, s=1.1)
    b.blob(m.fire, top + Vector((0.0, 0.0, 0.35)), (0.12, 0.12, 0.12))
    b.blob(m.fire_dim, top + Vector((0.0, 0.0, 0.35)), (0.2, 0.2, 0.2))
    for k in range(3):
        b.box(m.team, (0.3, cy + 0.15 * (k - 1), 1.6 - 0.45 * k), (0.03, 0.15, 0.5), bevel=0.01, rot=(0.2 * (k - 1), 0, 0))
    b.ring(m.team, (0.0, cy, 1.9), 0.34, 0.05, axis="Z")
    rubble(b, m, (0, cy, 0.0), 6, 0.55, seed=11, size=0.12)
    return [(0, cy, 1.0, 1.0)], [(0, cy, 1.6, 1.6)]


def build_works(b, g, m):
    """The Blasted Works: a squat foundry of black stone hunched over a roaring soul-forge. A great
    chimney belches hellfire; a half-built Engine's spiked wheel and throwing arm lie in the yard
    by an anvil and a rack of iron; chains and a team banner hang off the gantry."""
    W, D = footprint(3)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    cy = 0.5
    # The forge hall: a sloping-walled block of black stone, a plank roof, the furnace mouth.
    b.box(m.blackstone, (-0.35, cy + 0.35, 0.75), (2.9, 1.9, 1.5), bevel=0.08)
    b.box(m.blackstone, (-0.35, cy + 0.35, 0.08), (3.2, 2.2, 0.16), bevel=0.04)
    for s in (-1, 1):  # the roof's two slopes
        b.box(m.planks, (-0.35, cy + 0.35 + 0.5 * s, 1.72), (3.1, 1.15, 0.1), bevel=0.02, rot=(0.55 * s, 0, 0))
    for x in (-1.6, -0.35, 0.9):  # iron straps over the ridge
        b.box(m.rust, (x, cy + 0.35, 1.98), (0.1, 0.25, 0.08), bevel=0.01)
    b.box(m.pit, (-0.6, cy - 0.62, 0.55), (1.0, 0.06, 0.8), bevel=0.04)      # the furnace mouth
    b.blob(m.fire, (-0.6, cy - 0.6, 0.45), (0.42, 0.08, 0.3))
    b.blob(m.fire_dim, (-0.6, cy - 0.66, 0.5), (0.6, 0.05, 0.45))
    for k in range(5):  # teeth round the furnace mouth
        x = -1.05 + 0.225 * k
        b.cone(m.bone, (x, cy - 0.66, 1.0), (x, cy - 0.72, 0.82), 0.05, verts=5)
    skull(b, m, (-0.6, cy - 0.7, 1.15), s=0.8)
    # The chimney: tall, tapering, banded, belching fire.
    ch = Vector((0.85, cy + 0.65, 0.0))
    b.cone(m.blackstone, ch, ch + Vector((0, 0, 3.4)), 0.5, verts=8, radius2=0.32)
    for z in (1.2, 2.2, 3.1):
        b.ring(m.rust, ch + Vector((0, 0, z)), 0.48 - 0.05 * z, 0.05, axis="Z")
    b.blob(m.fire_dim, ch + Vector((0, 0, 3.55)), (0.4, 0.4, 0.35))
    b.blob(m.fire, ch + Vector((0, 0, 3.5)), (0.3, 0.3, 0.3))
    b.cone(m.fire, ch + Vector((0, 0, 3.6)), ch + Vector((0.15, 0.1, 4.3)), 0.2, verts=6)
    for k in range(4):  # glowing seams in the hall's stone where the forge-heat leaks out
        x = -1.6 + 0.55 * k
        b.box(m.fire_dim, (x, cy - 0.62, 0.9 - 0.15 * (k % 2)), (0.04, 0.03, 0.5), bevel=0.0, rot=(0, 0.3 * (k - 1.5), 0))
    A.spikes(b, m.bone_dark, ch + Vector((0, 0, 3.3)), 0.32, 6, 0.4, seed=5, tilt=0.5)
    # The yard in front: a spiked wheel waiting to be fitted, an anvil, a throwing arm, iron.
    wh = Vector((1.05, cy - 1.05, 0.12))
    b.rod(m.wood, wh - Vector((0, 0, 0.06)), wh + Vector((0, 0, 0.06)), 0.42, verts=18)  # lying flat
    b.ring(m.rust, wh + Vector((0, 0, 0.07)), 0.41, 0.04, axis="Z")
    for k in range(8):
        a = k * math.tau / 8
        d = Vector((math.cos(a), math.sin(a), 0))
        b.cone(m.iron, wh + d * 0.4, wh + d * 0.56, 0.04, verts=4)
    b.box(m.iron, (0.15, cy - 1.15, 0.25), (0.35, 0.2, 0.3), bevel=0.03)        # anvil
    b.box(m.iron, (0.15, cy - 1.15, 0.44), (0.5, 0.22, 0.1), bevel=0.03)
    b.rod(m.wood, (-1.65, cy - 1.25, 0.1), (-0.35, cy - 0.95, 0.12), 0.08, verts=8)  # a throwing arm
    b.cone(m.iron, (-1.65, cy - 1.25, 0.12), (-1.6, cy - 1.25, 0.32), 0.18, verts=8, radius2=0.25)
    # A gantry over the yard: two posts, a beam, a chain and hook.
    for x in (-1.75, 1.55):
        b.rod(m.wood, (x, cy - 0.75, 0.0), (x, cy - 0.75, 2.0), 0.07, verts=6)
    b.rod(m.wood, (-1.85, cy - 0.75, 1.95), (1.65, cy - 0.75, 1.95), 0.07, verts=6)
    for k in range(7):
        b.ring(m.iron, (0.5, cy - 0.75, 1.85 - 0.12 * k), 0.04, 0.012, axis="X" if k % 2 else "Y")
    b.cone(m.iron, (0.5, cy - 0.75, 1.0), (0.55, cy - 0.75, 0.88), 0.04, verts=5)
    banner(b, m, (-1.75, cy - 0.75, 1.95), w=0.4, h=0.7)
    for s in (-1, 1):
        brazier(b, m, (-0.6 + 1.2 * s, cy - 0.95, 0.0), s=0.8)
    rects = [(-0.35, cy + 0.35, 3.2, 2.2), (0.0, cy - 1.0, 3.6, 1.2)]
    return rects, rects + [(0, cy, 6.0, 6.0)]


BUILDINGS = {"hellmaw": build_hellmaw, "totem": build_totem, "warren": build_warren,
             "altar": build_altar, "nest": build_nest, "bonespire": build_bonespire,
             "works": build_works}
SIZES = {"hellmaw": (16.0, 2.4), "totem": (5.5, 1.2), "warren": (10.0, 1.0), "altar": (10.0, 1.2),
         "nest": (10.0, 1.0), "bonespire": (6.5, 1.5), "works": (16.0, 2.0)}


# ---------------------------------------------------------------- summoning stages

def rift(b, m, rects, height, k, seed):
    """The rift the building claws its way out of: a crack of hellfire in scorched ground,
    ringed by bone spikes rising to `height`; stage 0 shows only the burning crack."""
    rng = random.Random(seed + k)
    for cx, cy, w, d in rects:
        b.blob(m.fire, (cx, cy, 0.0), (w * 0.4, d * 0.35, 0.05))
        b.blob(m.fire_dim, (cx, cy, 0.01), (w * 0.52, d * 0.47, 0.04))
        n = max(6, int((w + d) * 2.0))
        for i in range(n):
            a = i / n * math.tau + rng.uniform(-0.1, 0.1)
            base = Vector((cx + math.cos(a) * (w / 2 + 0.1), cy + math.sin(a) * (d / 2 + 0.1), 0.0))
            tip = base + Vector((-math.cos(a) * 0.3, -math.sin(a) * 0.3, max(height, 0.3) + 0.2 + rng.uniform(0.0, 0.5)))
            b.cone(m.bone if i % 2 else m.bone_dark, base, tip, 0.09, verts=6)
            if i % 3 == 0:
                b.blob(m.fire, base + Vector((0, 0, 0.05)), (0.08, 0.08, 0.1))
        if k == 0:
            for j in range(5):
                a = j / 5 * math.tau
                b.box(m.pit, (cx + math.cos(a) * w * 0.2, cy + math.sin(a) * d * 0.2, 0.02), (w * 0.35, 0.06, 0.03), bevel=0.0, rot=(0, 0, a))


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
        with b.rebuild("rift"):
            rift(b, m, rects, cut, k, seed=len(name))
        layers = stage.render(b, g)
        tiles.append(B.preview_tile(*B.crop_save(f"{name}_build{k}", layers, stage.anchor(), info)))
        with b.rebuild("rift"):
            pass
        undo()


def main():
    for d in (B.OUT, B.PREVIEW, B.TMP):
        os.makedirs(d, exist_ok=True)
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    info = {}
    path = os.path.join(B.OUT, "sprite_info.gd")
    if os.path.exists(path):  # keep the other buildings' anchors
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
