"""Broodmother: a great bloated spider-thing from the deep pits. A swollen, pulsing abdomen of
mottled flesh studded with glowing green egg sacs, a black chitin body plated with violet sheen,
eight long jointed legs, a cluster of burning red eyes, dripping mandibles, and a team-colour
war banner of stitched hide hanging off a bone spike in its back.

It spits globs of ichor; where one lands a Broodling crawls out. Broodlings use this sheet too,
drawn small. Renders the standing sprite plus two animations:
  broodmother_walk    8 frames: the eight legs stepping in alternating fours, abdomen swaying.
  broodmother_attack  6 frames: it rears, abdomen clenching, and spits (t = HIT).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/broodmother.py [-- --still]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import abyssal as A  # noqa: E402

C.reset_scene()
m = A.Mats()
b = C.Builder("broodmother")
HIT = 0.55
LEG_ANGLES = (0.45, 0.95, 1.7, 2.35)   # each leg's direction from the body, from the front


def build(phase=None, rear=0.0, swell=0.0, gape=0.0, sway=0.0):
    """phase: walk phase (radians) or None standing. rear lifts the front, swell puffs the
    abdomen, gape opens the mandibles, sway swings the abdomen sideways."""
    with b.rebuild("all"):
        hz = 0.42 + 0.05 * rear
        cep = Vector((0.18, 0.0, hz + 0.12 * rear))
        b.blob(m.chitin, cep, (0.28, 0.24, 0.17))                                    # cephalothorax
        b.blob(m.chitin_hi, cep + Vector((0.0, 0.0, 0.1)), (0.2, 0.16, 0.08))
        ab = Vector((-0.42, 0.08 * sway, hz + 0.2))
        k = 1.0 + 0.08 * swell
        b.blob(m.flesh, ab, (0.42 * k, 0.36 * k, 0.32 * k))                          # swollen abdomen
        b.blob(m.belly, ab + Vector((-0.04, 0.0, 0.1)), (0.38 * k, 0.32 * k, 0.26 * k))
        for j in range(4):  # dark chitin bands across its back
            b.blob(m.chitin, ab + Vector((0.2 - 0.15 * j, 0.0, 0.2 * k)), (0.06, 0.28 * k, 0.12 * k))
        for j in range(9):  # glowing egg sacs on it
            a = j * 2.3
            d = Vector((math.cos(a) * 0.28, math.sin(a) * 0.26, 0.2 + 0.08 * math.sin(j)))
            b.blob(m.ichor, ab + d * k, (0.04, 0.04, 0.035))
        # A bone spike in its back with a stitched team banner hanging from it.
        spike0 = ab + Vector((0.1, 0.0, 0.25))
        spike1 = spike0 + Vector((-0.05, 0.0, 0.5))
        b.cone(m.bone, spike0, spike1, 0.04, verts=8)
        b.box(m.team, spike1 + Vector((-0.12, 0.0, -0.16)), (0.22, 0.02, 0.26), bevel=0.01)
        b.rod(m.bone_dark, spike1 + Vector((0.0, -0.01, -0.03)), spike1 + Vector((-0.24, -0.01, -0.03)), 0.012, verts=5)
        # Head: a cluster of red eyes and dripping mandibles.
        head = cep + Vector((0.27, 0.0, 0.02 + 0.08 * rear))
        b.blob(m.chitin, head, (0.12, 0.14, 0.1))
        for j, (x, y, z) in enumerate(((0.1, 0.05, 0.05), (0.1, -0.05, 0.05), (0.08, 0.1, 0.07), (0.08, -0.1, 0.07),
                                       (0.06, 0.03, 0.1), (0.06, -0.03, 0.1))):
            r = 0.03 if j < 2 else 0.02
            b.blob(m.eye_red, head + Vector((x, y, z)), (r, r, r))
        for s in (-1, 1):
            base = head + Vector((0.08, 0.05 * s, -0.06))
            tip = base + Vector((0.12, (0.02 + 0.07 * gape) * s, -0.1))
            b.cone(m.chitin_hi, base, tip, 0.03, verts=6)
            b.blob(m.ichor, tip, (0.015, 0.015, 0.02))
        # Eight legs: up to a knee high over the body, then down to the ground.
        for s in (-1, 1):
            for i, ang in enumerate(LEG_ANGLES):
                root = cep + Vector((0.08 - 0.08 * i, 0.15 * s, 0.0))
                d = Vector((math.cos(ang), math.sin(ang) * s, 0.0))
                reach = 0.62
                lift = 0.0
                if phase is not None:
                    f = phase + (0.0 if (i % 2 == 0) == (s > 0) else math.pi)
                    d = Vector((math.cos(ang) + 0.18 * math.cos(f), math.sin(ang) * s, 0.0))
                    lift = 0.1 * max(0.0, math.sin(f))
                foot = root + d * reach
                foot.z = 0.02 + lift + (0.2 * rear if i == 0 else 0.0)
                knee = root.lerp(foot, 0.4) + Vector((0, 0, 0.32))
                b.rod(m.chitin, root, knee, 0.035, verts=8)
                b.blob(m.chitin_hi, knee, (0.04, 0.04, 0.04))
                b.rod(m.chitin, knee, foot, 0.025, verts=8)
                b.cone(m.bone_dark, foot, foot + Vector((0, 0, -0.03)) + d * 0.05, 0.02, verts=5)


def stand_pose():
    build()


def walk_pose(t):
    a = t * math.tau
    build(phase=a, sway=math.sin(a), swell=0.5 + 0.5 * math.sin(a * 2))


def attack_pose(t):
    rear, swell, gape = P.keyframes([
        (0.0, 0.0, 0.0, 0.0),
        (0.35, 1.0, 1.0, 0.4),
        (HIT, 0.3, -0.6, 1.0),
        (0.8, 0.1, -0.2, 0.4),
        (1.0, 0.0, 0.0, 0.0),
    ], t)
    build(rear=rear, swell=swell, gape=gape)


stand_pose()
P.render(b, "broodmother")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "broodmother_walk", 8, walk_pose)
P.render_anim(b, "broodmother_attack", 6, attack_pose)
print("DONE")
