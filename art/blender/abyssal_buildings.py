"""The Abyssal Horde's buildings (docs/abyssal.md), rendered like the Human ones in buildings.py
(whose stage, passes, cropping and anchor bookkeeping this reuses): crude goblin work of black
stone, rusted iron, bone and hide, lit by hellfire, on pads of scorched, cracked earth.

  hellmaw    the Hellmaw: a great pit gaping in the earth, ringed with black stone teeth and
             lit from below by hellfire, under a towering arch of a demon's ribs and skull; a
             crane of bone and chain over it, team banners on the ribs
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

def build_hellmaw(b, g, m):
    W, D = footprint(3)
    g.box(m.scorched, (0, 0, 0.03), (W - 0.2, D - 0.2, 0.06), bevel=0.25)
    cy = 0.4
    # The pit: a dark mouth lit from below, ringed with black stone teeth.
    b.blob(m.pit, (0, cy, 0.02), (1.5, 1.4, 0.04))
    b.blob(m.fire_dim, (0, cy, 0.05), (1.2, 1.1, 0.03))
    b.blob(m.fire, (0, cy, 0.07), (0.75, 0.7, 0.03))
    for k in range(14):
        a = k / 14 * math.tau
        p = Vector((math.cos(a) * 1.6, cy + math.sin(a) * 1.5, 0.0))
        tip = p + Vector((-math.cos(a) * 0.25, -math.sin(a) * 0.25, 0.5 + 0.25 * (k % 3)))
        b.cone(m.blackstone, p, tip, 0.25, verts=6)
    # A demon's ribcage arching over it, the skull at the top.
    # Ribs arching side to side, the spine running back from the camera, rising to the skull.
    for k in range(4):
        y = cy - 0.9 + k * 0.6
        h = 2.2 + 0.35 * k
        for s in (-1, 1):
            pts = [Vector((s * 1.75, y, 0.0)), Vector((s * 1.7, y, h * 0.5)), Vector((s * 1.1, y, h * 0.88)), Vector((s * 0.2, y, h))]
            for j in range(3):
                b.rod(m.bone, pts[j], pts[j + 1], 0.13 - 0.02 * j, verts=10)
            b.cone(m.bone_dark, pts[1], pts[1] + Vector((s * 0.35, -0.1, 0.25)), 0.06, verts=6)  # spurs
    b.rod(m.bone_dark, (0.0, cy - 1.0, 2.25), (0.0, cy + 1.3, 3.4), 0.16, verts=12)   # the spine
    skull(b, m, (0.0, cy + 1.35, 3.6), s=2.4)
    # Team banners hanging off the ribs, braziers at the front corners.
    for s in (-1, 1):
        banner(b, m, (s * 1.85, cy - 0.9, 1.7), w=0.5, h=1.0)
        brazier(b, m, (s * 1.9, cy - 1.7, 0.0), s=1.3)
    # A bone crane with a chain and a dangling cage over the pit.
    for j in range(7):  # a chain from the spine with a cage dangling over the pit
        b.ring(m.rust, (0.0, cy + 0.1, 2.5 - 0.15 * j), 0.05, 0.015, axis="X" if j % 2 else "Y")
    b.cone(m.rust, (0.0, cy + 0.1, 1.0), (0.0, cy + 0.1, 1.5), 0.24, verts=8, radius2=0.08)
    rubble(b, m, (-1.9, -1.6, 0.0), 6, 0.6, seed=2, size=0.2)
    rects = [(0, cy, 3.4, 3.4)]
    return rects, rects + [(0, cy, 6.0, 6.0)]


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
