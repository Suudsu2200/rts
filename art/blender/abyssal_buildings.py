"""The Abyssal Horde's buildings (docs/abyssal.md), rendered like the Human ones in buildings.py
(whose stage, passes, cropping and anchor bookkeeping this reuses): crude goblin work of black
stone, rusted iron, bone and hide, lit by hellfire, on pads of scorched, cracked earth.

  hellmaw    the Hellmaw: a mouth in the ground. A horned demon's skull as big as a hall roars out
             of a black crag over a lake of fire ringed with the fangs of its lower jaw; ribs
             rise on either side with team hides stretched between them; obelisks with fire bowls
             and team banners at the front, on ground split by the heat
  totem      the Skull Totem: three great skulls on a charred trunk, each with its own scowl, under a
             crown of horns; a team hide hangs from it
  warren     the Goblin Warren: a mound of spoil riddled with burrows, rats looking out, a giant
             rat's skull over the way in under its ribs
  altar      the Blood Altar: a stepped black dais, blood running down its channels from a full
             bowl, four horns bent in over it and a burning eye between them
  nest       the Brood Nest: eight chitin legs closing like fingers over a hollow of glowing eggs
             round one great one, webbed together and hung with shrouded prey
  bonespire  the Bone Spire: a spine standing on end with a horned skull wired on top
  works      the Blasted Works: a riveted foundry with a demon skull for a furnace door, iron
             running from its jaw to an anvil under a ram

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
        self.blood_pool = C.material("blood_pool", (0.6, 0.01, 0.01), rough=0.08, emit=0.45)
        self.blood_deep = C.material("blood_deep", (0.16, 0.002, 0.004), rough=0.1, emit=0.15)
        self.dark_dirt = B.rough_surface("dark_dirt", (0.018, 0.012, 0.009), (0.06, 0.042, 0.027), scale=6.0, bump=0.8)
        self.dirt_pale = B.rough_surface("dirt_pale", (0.06, 0.044, 0.028), (0.15, 0.11, 0.07), scale=6.0, bump=0.7)
        self.dead_grass = C.material("dead_grass", (0.2, 0.15, 0.06), rough=0.95)
        self.step_edge = B.rough_surface("step_edge", (0.07, 0.066, 0.066), (0.19, 0.18, 0.18), scale=6.0, bump=0.4)
        self.dark_stone_top = B.rough_surface("altar_top", (0.018, 0.016, 0.017), (0.055, 0.05, 0.052), scale=5.0, bump=0.4)
        self.rat_fur = C.material("rat_fur", (0.052, 0.043, 0.048), rough=0.95)
        self.sac = [C.material("sac_0", (0.085, 0.19, 0.02), rough=0.3, emit=0.25), C.material("sac_1", (0.2, 0.42, 0.035), rough=0.3, emit=0.45), C.material("sac_2", (0.42, 0.74, 0.1), rough=0.3, emit=0.7)]
        self.sac_dark = B.rough_surface("sac_dark", (0.018, 0.02, 0.01), (0.06, 0.06, 0.028), scale=7.0, bump=0.6, rough=0.4)
        self.plate = B.rough_surface("iron_plate", (0.03, 0.028, 0.028), (0.1, 0.09, 0.085), scale=5.0, bump=0.4, rough=0.55)
        self.rust_plate = B.rough_surface("rust_plate", (0.05, 0.022, 0.012), (0.17, 0.075, 0.035), scale=5.0, bump=0.5, rough=0.7)
        self.steel_tip = C.material("steel_tip", (0.45, 0.43, 0.42), metal=0.9, rough=0.35)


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


def waste(b, m, W, D, seed, cracks=5, bones=5, keep=1.5):
    """What lies about on the Horde's ground: cracks with fire in them, stones, bones, stakes along
    the edge, leaving clear a circle of radius keep round the middle."""
    rng = random.Random(seed)
    hw, hd = W / 2 - 0.25, D / 2 - 0.3

    def edge(q=1.0):
        a = rng.uniform(0, math.tau)
        x, y = math.cos(a), math.sin(a)
        f = min(hw / max(abs(x), 1e-3), hd / max(abs(y), 1e-3)) * q
        return Vector((x * f, y * f, 0)), Vector((x, y, 0))

    for _ in range(cracks):
        p, d = edge(rng.uniform(0.92, 1.0))
        pts = [(p.x, p.y)]
        for _k in range(3):
            q = Vector((pts[-1][0], pts[-1][1], 0)) - d * rng.uniform(0.2, 0.4) + Vector((-d.y, d.x, 0)) * rng.uniform(-0.25, 0.25)
            pts.append((q.x, q.y))
        lava_crack(b, m, pts, 0.024)
    for k in range(9):
        p, _d = edge(rng.uniform(0.72, 1.0))
        s = rng.uniform(0.07, 0.17)
        b.blob(m.blackstone, p + Vector((0, 0, s * 0.4)), (s, s * 0.85, s * 0.7), rot=(rng.uniform(0, 1), 0, rng.uniform(0, 6)))
    for k in range(bones):
        p, _d = edge(rng.uniform(0.75, 0.97))
        a = rng.uniform(0, 3)
        d = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.1, 0.17)
        c = p + Vector((0, 0, 0.06))
        if k % 3 == 2:
            skull(b, m, c + Vector((0, 0, 0.05)), s=0.55, horns=False, fwd=(rng.uniform(-0.6, 0.6), -1, 0.1))
            continue
        b.rod(m.bone, c - d, c + d, 0.027, verts=8)
        for e in (c - d, c + d):
            b.blob(m.bone, e, (0.043, 0.043, 0.035))


def stake(b, m, p, lean, h, r=0.055):
    tusk(b, (m.wood, m.iron), p, (lean[0], lean[1], 1.0), h, r, n=4)


def build_totem(b, g, m):
    """Three great skulls on a charred trunk, each with its own scowl, under a crown of horns and a
    bowl of hellfire, heaped about with everyone else's."""
    W, D = footprint(1)
    g.box(m.scorched, (0, 0, 0.02), (W - 0.12, D - 0.12, 0.04), bevel=0.2)
    cy = 0.2
    waste(b, m, W, D, 7, cracks=3, bones=3)
    b.cone(m.blackstone, (0, cy, 0), (0, cy, 0.22), 0.62, verts=7, radius2=0.5)
    b.cone(m.planks, (0, cy, 0.1), (0.03, cy + 0.05, 2.9), 0.19, verts=12, radius2=0.13, smooth=True)
    for k in range(11):                                                      # the heap at its foot
        a = k / 11 * math.tau + 0.2
        r = 0.62 if k % 2 else 0.48
        skull(b, m, (r * math.cos(a), cy + r * 0.92 * math.sin(a), 0.14 + 0.16 * ((k + 1) % 2)), s=0.62, horns=k % 4 == 0, fwd=(math.cos(a) * 0.7, math.sin(a) - 0.8, 0.15))
    for z, s, pitch in ((0.82, 0.5, 0.2), (1.55, 0.43, 0.3), (2.2, 0.37, 0.42)):
        great_skull(b, m, (0, cy - 0.16, z), s, pitch)
    for s in (-1, 1):                                                        # hides hung from a crossbar
        b.rod(m.wood, (0, cy + 0.12, 2.62), (0.78 * s, cy + 0.12, 2.7), 0.045, verts=8)
        top = Vector((0.56 * s, cy + 0.1, 2.66))
        b.box(m.team, top + Vector((0, 0, -0.42)), (0.34, 0.04, 0.8), bevel=0.01)
        for k in (-1, 0, 1):
            b.cone(m.team, top + Vector((0.11 * k, 0, -0.78)), top + Vector((0.11 * k, 0, -1.04 - 0.08 * (k == 0))), 0.06, verts=4)
        chain(b, m, (0.76 * s, cy + 0.1, 2.68), (0.76 * s, cy + 0.06, 1.95), 0.0, links=6)
        skull(b, m, (0.76 * s, cy + 0.04, 1.86), s=0.5, horns=False)
        tusk(b, (m.horn, m.horn_tip), (0.1 * s, cy, 2.8), (s, 0, 0.35), 0.5, 0.075, curl=(-0.12 * s, 0, 0.42), n=6)
    b.cone(m.iron, (0, cy, 2.82), (0, cy, 3.02), 0.13, verts=12, radius2=0.27, smooth=True)
    b.blob(m.fire_dim, (0, cy, 3.03), (0.23, 0.23, 0.08))
    for k, tone in enumerate((m.lava[2], m.lava[4], m.lava[7])):
        b.cone(tone, (0, cy, 3.02), (0.05 - 0.03 * k, cy, 3.62 - 0.14 * k), 0.17 - 0.045 * k, verts=12, smooth=True)
    return [(0, cy, 1.0, 1.0)], [(0, cy, 2.2, 2.6)]


BURROWS = [(-0.92, 0.86, 0.36), (0.9, 1.0, 0.34), (-0.02, 1.62, 0.32), (-1.5, 0.3, 0.26), (1.5, 0.36, 0.27)]   # x, how high, how wide


def rat(b, m, at, s=1.0, look=0.0):
    """A Gnawer's head, looking out of a hole."""
    at = Vector(at)

    def on(x, y, z):                                                         # x to its left, y the way it looks
        c, q = math.cos(look), math.sin(look)
        return at + Vector((x * c - y * q * -1, -(y * c) + x * q, z)) * s

    b.blob(m.rat_fur, on(0, 0, 0), (0.2 * s, 0.2 * s, 0.17 * s))
    b.blob(m.fur_mange, on(0, 0.2, -0.04), (0.1 * s, 0.13 * s, 0.085 * s))
    b.blob(m.soot, on(0, 0.32, -0.015), (0.04 * s, 0.035 * s, 0.032 * s))
    b.box(m.tooth, on(0, 0.28, -0.12), (0.07 * s, 0.03 * s, 0.08 * s), bevel=0.005)
    for k in (-1, 1):
        b.blob(m.eye_red, on(0.095 * k, 0.14, 0.085), (0.04 * s, 0.04 * s, 0.04 * s))
        b.blob(m.rat_fur, on(0.17 * k, -0.06, 0.15), (0.1 * s, 0.04 * s, 0.11 * s))
        b.blob(m.fur_mange, on(0.17 * k, -0.03, 0.155), (0.072 * s, 0.03 * s, 0.082 * s))


def rat_skull(b, m, at, s):
    """The skull of a rat as big as an ox: long, low, all front teeth."""
    at = Vector(at)

    def on(x, y, z):
        return at + Vector((x, -y, z)) * s

    lie = (0.38, 0, 0)
    b.blob(m.old_bone, on(0, -0.05, 0.2), (0.44 * s, 0.56 * s, 0.33 * s), rot=lie)
    b.cone(m.old_bone, on(0, 0.3, 0.16), on(0, 1.1, -0.2), 0.32 * s, verts=16, radius2=0.17 * s, smooth=True)
    b.blob(m.old_bone, on(0, 1.1, -0.2), (0.18 * s, 0.16 * s, 0.15 * s))
    b.blob(m.pit, on(0, 1.23, -0.16), (0.09 * s, 0.06 * s, 0.06 * s))
    for k in (-1, 1):
        b.blob(m.old_bone, on(0.36 * k, 0.32, 0.02), (0.13 * s, 0.34 * s, 0.09 * s), rot=(0.38, 0, 0.25 * k))
        b.blob(m.pit, on(0.25 * k, 0.4, 0.21), (0.15 * s, 0.2 * s, 0.13 * s), rot=lie)
        b.blob(m.fire_dim, on(0.25 * k, 0.46, 0.25), (0.075 * s, 0.09 * s, 0.065 * s))
        b.blob(m.fire, on(0.25 * k, 0.5, 0.27), (0.04 * s, 0.05 * s, 0.035 * s))
        tusk(b, (m.fang, m.bone_dark), on(0.075 * k, 1.12, -0.27), (0, -0.25, -1), 0.62 * s, 0.085 * s, curl=(0, 0.16 * s, 0), n=5)
        for j in range(3):
            b.cone(m.fang, on(0.2 * k, 0.62 - 0.14 * j, -0.12), on(0.21 * k, 0.62 - 0.14 * j, -0.27), 0.05 * s, verts=8)
        b.cone(m.team_paint, on(0.1 * k, 0.72, 0.12), on(0.16 * k, -0.1, 0.5), 0.05 * s, verts=8, radius2=0.035 * s)


def build_warren(b, g, m, peek=None, eyes=0.0):
    """A rotting hill riddled with burrows, heaped over the bones of some huge thing: its ribs
    stand out of the earth and its skull hangs over the way in, under hides in the team colour.
    peek (one 0..1 for each burrow) has rats look out and eyes lights the dark of the great tunnel:
    for its animation (art/soft/life.py)."""
    W, D = footprint(2)
    g.box(m.dirt, (0, 0, 0.03), (W - 0.16, D - 0.16, 0.06), bevel=0.25)
    cy, rx, ry, rz = 0.42, 1.72, 1.5, 1.5
    rng = random.Random(4)
    waste(b, m, W, D, 21, cracks=4, bones=6)
    b.blob(m.dirt, (0, cy, 0), (rx * 0.93, ry * 0.93, rz * 0.93))
    n = Vector((0, -0.74, 0.67))
    holes = [(Vector((x, cy - ry * math.sqrt(max(1 - (x / rx) ** 2 - (z / rz) ** 2, 0.0)), z)) + n * 0.1, r) for x, z, r in BURROWS]
    for k in range(120):                                                     # clods
        h = 1.0 - (k + 0.5) / 120
        a = k * 2.39996
        q = math.sqrt(1 - h * h)
        s = rng.uniform(0.15, 0.29)
        p = Vector((rx * q * math.cos(a), cy + ry * q * math.sin(a), rz * h)) * 0.98
        if all((p - c).length > r + s * 0.55 for c, r in holes):
            b.blob((m.dirt, m.dark_dirt, m.dirt, m.dirt_pale)[k % 4], p, (s, s * 0.9, s * 0.6), rot=(rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), a))
        if k % 5 == 0 and h > 0.25:                                          # dead grass
            for j in range(4):
                e = p + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), rng.uniform(0.22, 0.36) + s * 0.4))
                b.cone(m.dead_grass, p + Vector((0, 0, s * 0.3)), e, 0.03, verts=5)
    for k in range(16):                                                      # stones and roots in it
        a, h = rng.uniform(0, math.tau), rng.uniform(0.1, 0.9)
        q = math.sqrt(1 - h * h) * 1.08
        p = Vector((rx * q * math.cos(a), cy + ry * q * math.sin(a), rz * h * 1.08))
        if k % 2:
            s = rng.uniform(0.09, 0.17)
            b.blob(m.blackstone, p, (s, s, s * 0.8))
        else:
            tusk(b, (m.wood, m.wood), p, (math.cos(a), math.sin(a), 0.2), rng.uniform(0.3, 0.5), 0.05, curl=(0, 0, -0.35), n=5)
    # The burrows, all facing the way you come.
    lie = (math.atan2(0.74, 0.67), 0, 0)
    up = Vector((0, 0.67, 0.74))
    peek = peek or [0.0] * len(BURROWS)
    for (p, r), out in zip(holes, peek):
        x = p.x
        for k in range(11):
            a = k / 11 * math.tau
            s = r * rng.uniform(0.24, 0.34)
            b.blob(m.dirt_pale if k % 2 else m.dirt, p + Vector((1, 0, 0)) * r * 1.1 * math.cos(a) + up * r * 1.1 * math.sin(a) + n * 0.03, (s, s, s * 0.9))
        b.blob(m.pit, p + n * 0.02, (r * 1.02, r * 1.02, 0.08), rot=lie)
        if out > 0.03:
            k = r / 0.31
            rat(b, m, p + n * (-0.2 + 0.36 * out) * k + up * -0.03, 1.02 * k, look=0.35 * math.sin(x * 5))
            for s in (-1, 1):                                                # paws on the edge
                if out > 0.6:
                    b.blob(m.fur_mange, p + Vector((0.13 * s * k, 0, 0)) + n * 0.13 - up * r * 0.8, (0.05, 0.05, 0.04))
    # The bones it's heaped over.
    for s in (-1, 1):
        for k, (y, h) in enumerate(((1.35, 1.9), (0.7, 2.25), (0.05, 2.0))):
            tusk(b, (m.old_bone, m.bone_dark), (s * (1.5 - 0.1 * abs(k - 1)), y, 0.1), (s * 0.25, 0, 1), h, 0.12, curl=(-s * 1.15, 0, -0.1), n=9)
    # The great tunnel, with the beast's skull over it.
    dy = cy - ry - 0.1
    b.blob(m.pit, (0, dy + 0.12, 0.4), (0.52, 0.22, 0.5))
    for k in range(9):
        a = math.pi * k / 8
        b.blob(m.blackstone if k % 2 else m.dark_dirt, (0.6 * math.cos(a), dy - 0.02, 0.05 + 0.62 * math.sin(a)), (0.17, 0.17, 0.15), rot=(0, a, 0))
    if eyes > 0:
        for k, (x, z) in enumerate(((-0.24, 0.42), (0.2, 0.55), (0.02, 0.27), (0.3, 0.25), (-0.12, 0.66))):
            if k < eyes * 5:
                for s in (-1, 1):
                    b.blob(m.eye_red, (x + 0.055 * s, dy - 0.1, z), (0.034, 0.03, 0.036))
    rat_skull(b, m, (0, dy + 0.42, 1.05), 0.72)
    # Hides on tusks either side of the way in.
    for s in (-1, 1):
        feet = [Vector((s * 0.78, dy - 0.05, 0)), Vector((s * 1.62, dy + 0.1, 0))]
        tops = []
        for p, h in zip(feet, (1.25, 0.95)):
            tusk(b, (m.old_bone, m.bone_dark), p, (0.12 * s, -0.25, 1), h, 0.075, n=6)
            tops.append(p + Vector((0.12 * s, -0.25, 1)).normalized() * h * 0.88)
        hide_sail(b, m, tops[0], tops[1], feet[0] + Vector((0.08 * s, -0.42, 0.42)), feet[1] + Vector((0.05 * s, -0.4, 0.3)), sag=0.1)
        for k in range(3):
            stake(b, m, (s * (1.05 + 0.33 * k), dy - 0.55 - 0.1 * k, 0), (0.25 * s, -0.5), 0.5 + 0.1 * (k % 2))
    rects = [(0, cy, 3.0, 2.6)]
    return rects, rects + [(0, 0, 4.4, 5.4)]


def build_altar(b, g, m, blood=0.0):
    """Steps of black stone up to a basin that never empties: blood wells over its lip and down
    channels to the ground, under four great horns that curve in to hold the thing it's offered to,
    a burning sigil. blood (0..1) makes the basin heave."""
    W, D = footprint(2)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.16, D - 0.16, 0.06), bevel=0.25)
    cy = 0.2
    waste(b, m, W, D, 33, cracks=5, bones=5)
    for k, (r, z) in enumerate(((1.85, 0.0), (1.5, 0.24), (1.14, 0.5), (0.8, 0.76))):
        b.cone(m.blackstone, (0, cy, z), (0, cy, z + 0.24), r + 0.06, verts=8, radius2=r)
        b.cone(m.step_edge, (0, cy, z + 0.23), (0, cy, z + 0.3), r + 0.04, verts=8, radius2=r + 0.02)
        b.cone(m.dark_stone_top, (0, cy, z + 0.28), (0, cy, z + 0.31), r - 0.07, verts=8, radius2=r - 0.08)
        for j in range(8):                                                    # studs of bone along each step
            a = (j + 0.5) / 8 * math.tau
            if k < 3:
                b.blob(m.bone, ((r - 0.1) * math.cos(a), cy + (r - 0.1) * math.sin(a), z + 0.31), (0.055, 0.055, 0.04))
    z = 1.05
    b.cone(m.iron, (0, cy, z), (0, cy, z + 0.3), 0.42, verts=16, radius2=0.68, smooth=True)
    for k in range(12):
        a = k / 12 * math.tau
        tusk(b, (m.fang, m.bone_dark), (0.66 * math.cos(a), cy + 0.66 * math.sin(a), z + 0.24), (math.cos(a), math.sin(a), 0.9), 0.26, 0.055, n=3)
    b.blob(m.blood_deep, (0, cy, z + 0.27), (0.62, 0.62, 0.06 + 0.1 * blood))
    b.blob(m.blood_pool, (0.05, cy + 0.05, z + 0.29 + 0.1 * blood), (0.42, 0.4, 0.05 + 0.04 * blood))
    for a0 in (-1.57, -0.72, -2.42):                                          # it runs down the steps
        x, y = math.cos(a0), math.sin(a0)
        last = Vector((0.66 * x, cy + 0.66 * y, z + 0.24))
        for r, h in ((0.8, 1.07), (0.84, 0.8), (1.12, 0.81), (1.18, 0.54), (1.48, 0.55), (1.54, 0.28), (1.83, 0.3), (1.93, 0.07)):
            q = Vector((r * x, cy + r * y, h))
            b.rod(m.blood_deep, last, q, 0.075, verts=10)
            b.rod(m.blood_pool, last + Vector((0, -0.02, 0.025)), q + Vector((0, -0.02, 0.025)), 0.04, verts=8)
            last = q
        b.blob(m.blood_deep, last + Vector((0.12 * x, 0.12 * y, 0.0)), (0.3, 0.2, 0.03))
    for sx in (-1, 1):                                                       # the horns
        for sy, h in ((-1, 1.5), (1, 2.35)):
            p = Vector((1.55 * sx, cy + 1.25 * sy, 0))
            b.cone(m.blackstone, p, p + Vector((0, 0, 0.42)), 0.34, verts=6, radius2=0.26)
            tusk(b, (m.horn, m.horn_tip), p + Vector((0, 0, 0.35)), (0.3 * sx, 0.12 * sy, 1), h, 0.2, curl=(-1.0 * sx, -0.45 * sy, 0.1), n=10, rings=m.horn_ridge)
            b.ring(m.rust, p + Vector((0.05 * sx, 0, 0.62)), 0.21, 0.035, axis="Z")
            top = p + Vector((0.3 * sx, 0, 0.5))
            b.box(m.team, p + Vector((0.02 * sx, -0.24, 0.68)), (0.3, 0.035, 0.62), bevel=0.01, rot=(-0.08, 0, 0))
            b.cone(m.team, p + Vector((0.02 * sx, -0.27, 0.38)), p + Vector((0.02 * sx, -0.29, 0.14)), 0.12, verts=4)
    c = Vector((0, cy + 0.95, 2.35))                                         # the sigil, hung on chains between them
    for k in range(20):
        a, a1 = k / 20 * math.tau, (k + 1) / 20 * math.tau
        b.rod(m.fire_dim, c + Vector((0.5 * math.cos(a), 0, 0.5 * math.sin(a))), c + Vector((0.5 * math.cos(a1), 0, 0.5 * math.sin(a1))), 0.04, verts=8)
    for k in range(3):                                                       # three horns round a slit eye
        a = 1.571 + k * math.tau / 3
        d, w = Vector((math.cos(a), 0, math.sin(a))), Vector((-math.sin(a), 0, math.cos(a)))
        tusk(b, (m.fire_dim, m.fire), c + d * 0.42, d, 0.34, 0.06, curl=w * 0.2, n=5)
        b.rod(m.fire_dim, c + d * 0.47, c + d * 0.24 + w * 0.12, 0.028, verts=8)
    b.blob(m.fire_dim, c, (0.2, 0.05, 0.28))
    b.blob(m.lava[7], c - Vector((0, 0.02, 0)), (0.11, 0.05, 0.2))
    b.blob(m.pit, c - Vector((0, 0.05, 0)), (0.03, 0.04, 0.16))
    for s in (-1, 1):
        chain(b, m, c + Vector((0.5 * s, 0, 0.05)), (1.2 * s, cy + 1.1, 2.45), 0.08, links=6)
        for k in range(4):                                                   # candles on the steps
            x, y, h = s * (0.62 + 0.36 * (k % 2)), cy - (1.0 if k < 2 else 1.34), 0.8 if k < 2 else 0.55
            x, y = (s * (0.5 + 0.24 * k), cy - 1.12 + 0.02 * k * k)
            b.rod(m.bone, (x, y, 0.5), (x, y, 0.72 - 0.05 * (k % 2)), 0.04, verts=8)
            b.blob(m.lava[6], (x, y, 0.78 - 0.05 * (k % 2)), (0.032, 0.032, 0.06))
    rects = [(0, cy, 3.0, 2.8)]
    return rects, rects + [(0, 0, 4.4, 5.4)]


def web_line(b, m, a, c, sag=0.08, n=5):
    a, c = Vector(a), Vector(c)
    pts = [a.lerp(c, k / n) - Vector((0, 0, sag * math.sin(k / n * math.pi))) for k in range(n + 1)]
    for p, q in zip(pts, pts[1:]):
        b.rod(m.web, p, q, 0.0095, verts=5)


def egg(b, m, p, r, lit=0, veins=True, squash=1.0):
    """A brood sac: a skin gone thin over something glowing, veined, on a collar of slime."""
    p = Vector(p)
    b.blob(m.sac_dark, p - Vector((0, 0, r * 0.55)), (r * 1.18, r * 1.12, r * 0.6))
    b.blob(m.sac[min(lit, 2)], p, (r * squash, r * squash, r * 1.22 / squash))
    b.blob(m.sac[min(lit + 1, 2)], p + Vector((-0.12 * r, -0.42 * r, 0.42 * r)), (r * 0.62, r * 0.62, r * 0.75))
    if veins:
        for k in range(5):
            a = k / 5 * math.tau + r * 9
            q = [p + Vector((r * 1.03 * squash * math.sin(t) * math.cos(a + 0.5 * t), r * 1.03 * squash * math.sin(t) * math.sin(a + 0.5 * t), r * 1.25 / squash * math.cos(t))) for t in (0.25, 0.8, 1.35, 1.9)]
            for u, w in zip(q, q[1:]):
                b.rod(m.sac_dark, u, w, r * 0.05, verts=6)


BROOD_EGG = (0.0, -0.2, 0.62)     # where the Nest's great egg sits


def build_nest(b, g, m, swell=0.0, crawl=None):
    """A lair spun under eight black legs of chitin that curve up out of the earth like something's
    fingers closing: a hollow full of glowing egg sacs round one great one, webs strung from leg to
    leg, and what's been caught hung up in team-coloured shrouds. swell (0..1) stretches the great
    egg; crawl puts spiderlings out, each at its place (0..1) round the hollow."""
    W, D = footprint(2)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.16, D - 0.16, 0.06), bevel=0.25)
    cy = 0.15
    rng = random.Random(3)
    waste(b, m, W, D, 41, cracks=2, bones=6)
    for k in range(30):                                                      # the hollow's rim: earth, hide and slime
        a = k / 30 * math.tau
        r = 1.5 + 0.12 * math.sin(k * 2.3)
        s = rng.uniform(0.24, 0.36)
        b.blob(m.dark_dirt if k % 3 else m.sac_dark, (r * math.cos(a), cy + 0.93 * r * math.sin(a), 0.1), (s, s, s * 0.8), rot=(0, rng.uniform(-0.3, 0.3), a))
    b.blob(m.sac_dark, (0, cy, 0.03), (1.42, 1.3, 0.12))
    tips = []
    for k in range(8):                                                       # the legs
        a = (k + 0.5) / 8 * math.tau
        d = Vector((math.cos(a), 0.93 * math.sin(a), 0))
        back = math.sin(a) > 0
        h = 2.5 if back else (1.45 if abs(math.cos(a)) > 0.6 else 0.95)
        foot = Vector((0, cy, 0)) + d * 1.72
        knee = foot + d * 0.34 + Vector((0, 0, h * 0.62))
        tip = Vector((0, cy, 0)) + d * (0.62 if back else 1.18) + Vector((0, 0, h))
        b.blob(m.dark_dirt, foot, (0.34, 0.3, 0.24))
        for (p, q, r0, r1) in ((foot, knee, 0.2, 0.13), (knee, tip, 0.14, 0.02)):
            b.cone(m.chitin, p, q, r0, verts=12, radius2=r1, smooth=True)
        b.blob(m.chitin, knee, (0.135, 0.135, 0.135))
        b.cone(m.chitin_hi, knee.lerp(tip, 0.04), knee.lerp(tip, 0.16), 0.142, verts=12, radius2=0.122, smooth=True)
        for f in (0.3, 0.62):
            p = foot.lerp(knee, f)
            tusk(b, (m.chitin, m.chitin_hi), p, d + Vector((0, 0, 0.5)), 0.3, 0.05, n=3)
            q = knee.lerp(tip, f)
            tusk(b, (m.chitin, m.chitin_hi), q, d + Vector((0, 0, 0.9)), 0.24, 0.04, n=3)
        tips.append((foot, knee, tip))
    for k in range(8):                                                       # webs between them
        a, c = tips[k], tips[(k + 1) % 8]
        for f in (0.25, 0.55, 0.85):
            web_line(b, m, a[1].lerp(a[2], f), c[1].lerp(c[2], f), 0.14 - 0.06 * f)
        for f in (0.7,):
            web_line(b, m, a[0].lerp(a[1], f), c[0].lerp(c[1], f), 0.1)
        web_line(b, m, a[1], c[2], 0.05)
        if k in (0, 1, 2, 3):
            web_line(b, m, a[2], Vector((0, cy + 0.1, 2.15)), 0.12)
    for k in range(19):                                                      # the clutch
        a, r = k * 2.39996, 0.62 + 0.62 * ((k * 7) % 19) / 19
        p = Vector((r * 1.02 * math.cos(a), cy + r * 0.92 * math.sin(a), 0.16))
        if (p - Vector((0, BROOD_EGG[1], 0.16))).length > 0.6:
            egg(b, m, p + Vector((0, 0, 0.08)), rng.uniform(0.13, 0.27), lit=int(k % 3 == 0), veins=k % 2 == 0)
    grow = 1.0 + 0.16 * swell
    egg(b, m, (BROOD_EGG[0], BROOD_EGG[1], 0.52 + 0.1 * swell), 0.5 * grow, lit=1, squash=1.0 + 0.07 * swell)
    for k, (x, y, top) in enumerate(((-1.02, 0.95, 1.95), (0.98, 1.0, 2.05), (0.05, 1.3, 2.35))):   # caught
        b.rod(m.web, (x, y, top + 0.35), (x, y, top), 0.02, verts=6)
        b.blob(m.team, (x, y, top - 0.36), (0.17, 0.16, 0.42))
        b.blob(m.team, (x, y - 0.02, top - 0.02), (0.11, 0.11, 0.12))
        for j in range(4):
            b.ring(m.web, (x, y, top - 0.1 - 0.17 * j), 0.13 + 0.05 * math.sin((j + 0.6) / 4 * math.pi), 0.02, axis="Z")
    b.rod(m.wood, (1.75, cy - 1.35, 0), (1.8, cy - 1.4, 1.15), 0.045, verts=8)     # a rag on a spike by the way in
    b.box(m.team, (1.6, cy - 1.42, 0.86), (0.36, 0.035, 0.5), bevel=0.01)
    b.cone(m.team, (1.6, cy - 1.42, 0.62), (1.6, cy - 1.42, 0.36), 0.17, verts=4)
    for f in crawl or ():
        a = f * math.tau
        p = Vector((1.5 * math.cos(a), cy + 1.4 * math.sin(a), 0.34))
        w = Vector((-math.sin(a), math.cos(a), 0))
        b.blob(m.chitin_hi, p - w * 0.09, (0.12, 0.12, 0.1))
        b.blob(m.chitin, p + w * 0.05, (0.08, 0.08, 0.065))
        for e in (-1, 1):
            b.blob(m.ichor, p + w * 0.12 + Vector((-w.y, w.x, 0)) * 0.03 * e + Vector((0, 0, 0.03)), (0.022, 0.022, 0.022))
            for j in range(4):
                g_ = (j - 1.5) * 0.42 + 0.3 * math.sin(f * math.tau * 20 + j * 3.1 + e)
                o = (Vector((-w.y, w.x, 0)) * e + w * g_).normalized()
                mid = p + o * 0.13 + Vector((0, 0, 0.1))
                b.rod(m.chitin, p, mid, 0.016, verts=6)
                b.rod(m.chitin, mid, p + o * 0.24 - Vector((0, 0, 0.09)), 0.013, verts=6)
    rects = [(0, cy, 3.2, 3.0)]
    return rects, rects + [(0, 0, 4.4, 5.4)]


def build_bonespire(b, g, m):
    """A tower of some great beast's spine set on end, ribs hooked out of it like fingers, and its
    skull wired on top looking for you, hellfire behind its eyes."""
    W, D = footprint(1)
    g.box(m.scorched, (0, 0, 0.02), (W - 0.12, D - 0.12, 0.04), bevel=0.2)
    cy = 0.2
    waste(b, m, W, D, 11, cracks=3, bones=3)
    for k in range(9):
        a = k / 9 * math.tau
        s = 0.2 + 0.05 * (k % 3)
        b.cone(m.blackstone, (0.5 * math.cos(a), cy + 0.47 * math.sin(a), 0), (0.42 * math.cos(a), cy + 0.4 * math.sin(a), 0.5 + 0.22 * (k % 2)), s, verts=6, radius2=0.04)
    for k in range(10):
        z, r = 0.32 + 0.27 * k, 0.33 - 0.017 * k
        x = 0.05 * math.sin(k * 0.8)
        b.blob(m.old_bone, (x, cy, z), (r, r * 0.92, 0.15))
        b.blob(m.bone_dark, (x, cy, z + 0.135), (r * 0.72, r * 0.68, 0.06))
        tusk(b, (m.old_bone, m.bone_dark), (x, cy + r * 0.6, z), (0, 1, 0.45), 0.34, 0.07, n=4)       # the spines down its back
        if k % 2 == 0 and k < 9:
            for s in (-1, 1):
                tusk(b, (m.old_bone, m.bone_dark), (x + r * 0.7 * s, cy - 0.05, z), (s, -0.1, 0.35), 0.72 - 0.045 * k, 0.075, curl=(-0.42 * s, -0.42, 0.1), n=7)
    for z in (0.95, 1.95):
        b.ring(m.team, (0.03, cy, z), 0.3, 0.06, axis="Z")
        for s in (-1, 0, 1):
            b.box(m.team, (0.03 + 0.17 * s, cy - 0.33 + 0.05 * abs(s), z - 0.24), (0.13, 0.03, 0.4 + 0.08 * (s == 0)), bevel=0.01, rot=(-0.06, 0, 0.35 * s))
    b.blob(m.fire_dim, (0, cy + 0.02, 3.08), (0.32, 0.3, 0.26))
    great_skull(b, m, (0, cy - 0.02, 3.08), 0.56, 0.12)
    return [(0, cy, 1.0, 1.0)], [(0, cy, 2.2, 2.6)]


def build_works(b, g, m, hammer=0.0, pour=0.35):
    """The Blasted Works: a forge with a demon's face for a furnace, hellfire running out between
    its teeth down a channel to the anvil block, where a great iron ram drops on it. Chimneys, a
    pipe, chains; the wheels and arm of an Engine waiting in the yard. hammer 0 is the ram down,
    1 is it hauled up."""
    W, D = footprint(3)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.16, D - 0.16, 0.06), bevel=0.25)
    cy = 0.85
    waste(b, m, W, D, 51, cracks=6, bones=7)
    # The hall: battered walls of black stone in courses, buttressed, under plates of rusted iron.
    b.box(m.blackstone, (-0.3, cy + 0.6, 0.22), (4.7, 2.9, 0.44), bevel=0.06)
    b.box(m.blackstone, (-0.3, cy + 0.6, 1.0), (4.2, 2.5, 1.6), bevel=0.08)
    for k in range(6):
        x = -2.3 + 0.8 * k
        if abs(x + 0.3) > 0.8:
            b.cone(m.blackstone, (x, cy - 0.78, 0), (x, cy - 0.62, 1.95), 0.27, verts=4, radius2=0.15)
            tusk(b, (m.iron, m.rust), (x, cy - 0.64, 1.9), (0, -0.4, 1), 0.42, 0.075, n=4)
    for s, a in ((-1, -0.52), (1, 0.52)):
        for k in range(7):
            x = -2.2 + 0.64 * k
            b.box((m.plate, m.plate, m.rust_plate, m.plate, m.rust_plate, m.rust_plate, m.plate)[(k * 3 + (2 if s > 0 else 0)) % 7], (x, cy + 0.6 + 0.66 * s, 2.05 + 0.02 * (k % 2)), (0.68, 1.56, 0.07), bevel=0.015, rot=(-a, 0, 0))
            for e in (-1, 1):
                b.blob(m.iron, (x - 0.26, cy + 0.6 + s * (0.66 + 0.55 * e), 2.05 - 0.315 * e + 0.05), (0.04, 0.04, 0.03))
    b.rod(m.iron, (-2.6, cy + 0.6, 2.46), (2.0, cy + 0.6, 2.46), 0.09, verts=10)
    for k in range(6):
        tusk(b, (m.iron, m.rust), (-2.3 + 0.8 * k, cy + 0.6, 2.5), (0, 0, 1), 0.36, 0.07, n=3)
    # The furnace: a face in the wall.
    b.cone(m.blackstone, (-0.3, cy - 0.5, 0), (-0.3, cy - 0.35, 2.2), 1.05, verts=8, radius2=0.72)
    b.blob(m.pit, (-0.3, cy - 1.28, 0.62), (0.56, 0.3, 0.46))
    b.blob(m.lava[2], (-0.3, cy - 1.32, 0.52), (0.46, 0.27, 0.34))
    b.blob(m.lava[5], (-0.3, cy - 1.4, 0.42), (0.32, 0.22, 0.2))
    great_skull(b, m, (-0.3, cy - 0.75, 1.5), 0.86, 0.18)
    for k in range(7):                                                       # its lower teeth
        x = -0.3 + 0.16 * (k - 3)
        tusk(b, (m.fang, m.bone_dark), (x, cy - 1.56 + 0.1 * abs(k - 3) * 0.5, 0.05), (0, -0.15, 1), 0.36 if k % 2 else 0.24, 0.065, n=4)
    # Chimneys, belching.
    for x, y, h, r in ((1.35, cy + 1.05, 4.1, 0.44), (-1.95, cy + 1.15, 3.3, 0.33)):
        b.cone(m.blackstone, (x, y, 1.0), (x, y, h), r, verts=8, radius2=r * 0.68)
        for z in (1.9, 2.7, 3.5):
            if z < h - 0.2:
                b.ring(m.rust, (x, y, z), r * (1 - 0.32 * (z - 1) / (h - 1)) + 0.03, 0.05, axis="Z")
        for k in range(7):
            a = k / 7 * math.tau
            tusk(b, (m.iron, m.rust), (x + r * 0.66 * math.cos(a), y + r * 0.66 * math.sin(a), h - 0.05), (math.cos(a) * 0.6, math.sin(a) * 0.6, 1), 0.34, 0.055, n=3)
        b.blob(m.lava[3], (x, y, h - 0.02), (r * 0.62, r * 0.62, 0.1))
        for k, tone in enumerate((m.lava[2], m.lava[4], m.lava[6])):
            b.cone(tone, (x, y, h), (x + 0.08, y, h + (0.75 - 0.18 * k) * r / 0.44), r * (0.5 - 0.13 * k), verts=12, smooth=True)
    b.rod(m.rust, (1.35, cy + 0.6, 1.6), (2.45, cy + 0.2, 1.6), 0.15, verts=12)  # a pipe down the side
    b.blob(m.rust, (2.45, cy + 0.2, 1.6), (0.17, 0.17, 0.17))
    b.rod(m.rust, (2.45, cy + 0.2, 1.6), (2.45, cy + 0.2, 0.0), 0.15, verts=12)
    # The channel, and the ram over the block at the end of it.
    hx, hy = 1.05, cy - 2.55
    pts = [(-0.3, cy - 1.6), (-0.22, cy - 1.95), (0.15, cy - 2.3), (0.55, cy - 2.52), (hx, hy)]
    for p, q in zip(pts, pts[1:]):
        p, q = Vector((*p, 0)), Vector((*q, 0))
        a, long, mid = math.atan2(q.y - p.y, q.x - p.x), (q - p).length + 0.1, p.lerp(q, 0.5)
        side = Vector((-math.sin(a), math.cos(a), 0))
        for e in (-1, 1):                                                    # iron sides, fire between them
            b.box(m.iron, mid + side * 0.2 * e + Vector((0, 0, 0.12)), (long, 0.09, 0.24), bevel=0.02, rot=(0, 0, a))
        b.box(m.lava[2], mid + Vector((0, 0, 0.09)), (long + 0.05, 0.36, 0.1), bevel=0.0, rot=(0, 0, a))
        b.box(m.lava[5], mid + Vector((0, 0, 0.1)), (long + 0.05, 0.2, 0.1), bevel=0.0, rot=(0, 0, a))
        b.box(m.lava[7], mid + Vector((0, 0, 0.11)), (long + 0.05, 0.07, 0.1), bevel=0.0, rot=(0, 0, a))
    b.cone(m.iron, (hx, hy, 0), (hx, hy, 0.34), 0.56, verts=8, radius2=0.46)
    b.blob(m.lava[4], (hx, hy, 0.37), (0.34, 0.32, 0.1 if hammer > 0.05 else 0.05))
    for s in (-1, 1):
        p = Vector((hx + 0.72 * s, hy + 0.12, 0))
        b.box(m.blackstone, p + Vector((0, 0, 0.12)), (0.36, 0.42, 0.24), bevel=0.03)
        b.box(m.iron, p + Vector((0, 0, 1.25)), (0.16, 0.2, 2.3), bevel=0.02)
        tusk(b, (m.iron, m.rust), p + Vector((0, 0, 2.4)), (0.5 * s, 0, 1), 0.45, 0.09, curl=(-0.1 * s, 0, 0.1), n=4)
    b.box(m.iron, (hx, hy + 0.12, 2.36), (1.7, 0.26, 0.22), bevel=0.03)
    b.rod(m.rust, (hx, hy - 0.06, 2.36), (hx, hy + 0.3, 2.36), 0.24, verts=16)
    lift = 0.42 + 0.98 * hammer
    b.box(m.iron, (hx, hy + 0.04, lift + 0.3), (0.74, 0.6, 0.56), bevel=0.05)
    b.box(m.rust, (hx, hy + 0.04, lift + 0.5), (0.84, 0.7, 0.12), bevel=0.02)
    for k in range(4):
        b.cone(m.steel_tip, (hx - 0.27 + 0.18 * k, hy - 0.12, lift + 0.04), (hx - 0.27 + 0.18 * k, hy - 0.12, lift - 0.07), 0.07, verts=8)
    skull(b, m, (hx, hy - 0.3, lift + 0.32), s=0.95)
    chain(b, m, (hx - 0.16, hy + 0.04, lift + 0.58), (hx - 0.16, hy + 0.04, 2.3), 0.0, links=max(2, int((1.72 - lift) * 9)))
    chain(b, m, (hx + 0.16, hy + 0.04, lift + 0.58), (hx + 0.16, hy + 0.04, 2.3), 0.0, links=max(2, int((1.72 - lift) * 9)))
    # An Engine in pieces: a wheel leant on the wall, another on the ground, the throwing arm.
    for c, up in ((Vector((-2.05, cy - 1.15, 0.55)), Vector((0.12, -0.62, 0.78))), (Vector((-1.95, cy - 2.55, 0.1)), Vector((0, 0, 1)))):
        side = Vector((1, 0, 0))
        other = up.cross(side).normalized()
        side = other.cross(up).normalized()
        up = up.normalized()
        for k in range(16):
            a, a1 = k / 16 * math.tau, (k + 1) / 16 * math.tau
            b.rod(m.wood, c + (side * math.cos(a) + other * math.sin(a)) * 0.52, c + (side * math.cos(a1) + other * math.sin(a1)) * 0.52, 0.075, verts=10)
            if k % 2 == 0:
                b.rod(m.wood, c, c + (side * math.cos(a) + other * math.sin(a)) * 0.5, 0.035, verts=8)
                b.cone(m.iron, c + (side * math.cos(a) + other * math.sin(a)) * 0.55, c + (side * math.cos(a) + other * math.sin(a)) * 0.74, 0.055, verts=6)
        b.rod(m.iron, c - up * 0.08, c + up * 0.12, 0.13, verts=12)
    b.rod(m.wood, (-1.2, cy - 2.95, 0.12), (0.1, cy - 2.75, 0.14), 0.085, verts=10)
    b.cone(m.iron, (-1.28, cy - 2.96, 0.1), (-1.3, cy - 2.96, 0.32), 0.17, verts=10, radius2=0.26)
    # Team hides: a sail over the yard's side, a banner on the furnace's either cheek.
    for s in (-1, 1):
        x = -0.3 + 1.22 * s
        b.rod(m.iron, (x - 0.3, cy - 0.98, 1.78), (x + 0.3, cy - 0.98, 1.78), 0.035, verts=8)
        b.box(m.team, (x, cy - 1.0, 1.28), (0.5, 0.04, 0.95), bevel=0.01, rot=(-0.05, 0, 0))
        for k in (-1, 0, 1):
            b.cone(m.team, (x + 0.165 * k, cy - 1.03, 0.85), (x + 0.165 * k, cy - 1.05, 0.58), 0.085, verts=4)
        skull(b, m, (x, cy - 1.06, 1.42), s=0.62)
    tops = [Vector((-2.9, cy - 0.7, 1.75)), Vector((-2.9, cy - 2.1, 1.45))]
    for p in tops:
        tusk(b, (m.old_bone, m.bone_dark), Vector((p.x - 0.1, p.y, 0)), (0.06, 0, 1), p.z + 0.25, 0.09, n=6)
    hide_sail(b, m, tops[0], tops[1], tops[0] + Vector((0.95, 0, -0.35)), tops[1] + Vector((0.95, 0, -0.4)), sag=0.12)
    for p in (tops[0] + Vector((0.95, 0, -0.35)), tops[1] + Vector((0.95, 0, -0.4))):
        b.rod(m.wood, (p.x, p.y, 0), p, 0.04, verts=8)
    rects = [(-0.3, cy + 0.6, 4.2, 2.5)]
    return rects, rects + [(0, 0, 6.6, 8.0)]


BUILDINGS = {"hellmaw": build_hellmaw, "totem": build_totem, "warren": build_warren,
             "altar": build_altar, "nest": build_nest, "bonespire": build_bonespire,
             "works": build_works}
SIZES = {"hellmaw": (16.0, 2.4), "totem": (6.5, 1.5), "warren": (10.0, 1.0), "altar": (10.0, 1.2),
         "nest": (10.0, 1.0), "bonespire": (7.0, 1.7), "works": (16.0, 2.0)}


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
