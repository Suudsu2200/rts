"""Lodestone: a standing stone the wizards woke up. A tall black menhir in three pieces that don't quite touch, runes
burning in its faces, an iron band in the team colour hung round it, and whatever iron was lying about following it.

  lodestone_attack   8 frames: the pieces part (1, 2), and slam together (3); it rings (4-7).
  lodestone_death    8 frames: it goes out, and drops.

Render from the repo root:
    blender -b --python art/blender/lodestone.py -- --frame 256
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
rock = C.material("menhir", (0.115, 0.12, 0.145), rough=0.7)
edge = C.material("menhir_edge", (0.27, 0.28, 0.33), rough=0.7)
rune = C.material("rune", (0.2, 0.62, 1.0), emit=1.5)
iron = C.material("iron", (0.22, 0.21, 0.2), metal=0.9, rough=0.55)
rust = C.material("rust", (0.35, 0.15, 0.07), metal=0.4, rough=0.85)

b = C.Builder("lodestone")
base = b.pivot("base", (0.0, 0.0, 0.62))
mid = b.pivot("mid", (0.0, 0.0, 1.1))
top = b.pivot("top", (0.0, 0.0, 1.62))
band = b.pivot("band", (0.0, 0.0, 1.1))
REST = {base: 0.62, mid: 1.1, top: 1.62, band: 1.1}


def block(z0, z1, r0, r1, turn, faces=6):
    b.cone(rock, (0, 0, z0), (0, 0, z1), r0, verts=faces, radius2=r1)
    for k in range(faces):                                             # its worn edges catch the light
        a = k * math.tau / faces + math.pi / 2
        p0 = Vector((r0 * math.cos(a), r0 * math.sin(a), z0))
        p1 = Vector((r1 * math.cos(a), r1 * math.sin(a), z1))
        b.rod(edge, p0.lerp(p1, 0.04), p0.lerp(p1, 0.96), 0.014, verts=6)


def mark(z, r, a, kind):
    """A rune cut in one of its faces."""
    out = Vector((math.cos(a), math.sin(a), 0))
    side = Vector((-math.sin(a), math.cos(a), 0))
    at = out * r + Vector((0, 0, z))
    lines = {0: [((-0.06, 0.09), (0.06, 0.0)), ((0.06, 0.0), (-0.06, -0.09)), ((-0.06, 0.09), (-0.06, -0.09))],
             1: [((0.0, 0.1), (0.0, -0.1)), ((0.0, 0.1), (0.07, 0.03)), ((0.0, 0.02), (-0.07, -0.05))],
             2: [((-0.06, 0.08), (0.06, 0.08)), ((0.0, 0.08), (0.0, -0.1)), ((-0.05, -0.03), (0.05, -0.03))]}[kind]
    for (u0, v0), (u1, v1) in lines:
        b.rod(rune, at + side * u0 + Vector((0, 0, v0)), at + side * u1 + Vector((0, 0, v1)), 0.015, verts=6)


FACES = [k * math.tau / 6 for k in range(6)]
with b.under(base):
    b.cone(rock, (0, 0, 0.8), (0, 0, 0.28), 0.3, verts=6, radius2=0.03)
    for k in range(6):
        a = k * math.tau / 6 + math.pi / 2
        b.rod(edge, (0.29 * math.cos(a), 0.29 * math.sin(a), 0.79), (0.03 * math.cos(a), 0.03 * math.sin(a), 0.3), 0.012, verts=6)
with b.under(mid):
    block(0.86, 1.36, 0.31, 0.285, 0)
    for i, a in enumerate(FACES):
        mark(1.11, 0.262, a, i % 3)
with b.under(top):
    block(1.42, 1.86, 0.28, 0.2, 0)
    b.cone(rock, (0, 0, 1.86), (0.03, 0, 2.1), 0.2, verts=6, radius2=0.035)
    for i, a in enumerate(FACES):
        mark(1.63, 0.212, a, (i + 1) % 3)
with b.under(band):
    b.ring(m.paint, (0, 0, 1.1), 0.47, 0.04, axis="Z")
    b.ring(iron, (0, 0, 1.14), 0.47, 0.022, axis="Z")
    b.ring(iron, (0, 0, 1.06), 0.47, 0.022, axis="Z")
    for k in range(6):
        a = k * math.tau / 6
        b.box(m.team, (0.5 * math.cos(a), 0.5 * math.sin(a), 1.02), (0.05, 0.05, 0.22), bevel=0.012, rot=(0, 0, a))


def scrap(turn=0.0, near=1.0, drop=0.0):
    """Nails, a broken sword, a horseshoe: going round with it."""
    rng = random.Random(4)
    with b.rebuild("scrap"):
        for k in range(9):
            a = k * math.tau / 9 + turn + rng.uniform(-0.2, 0.2)
            r = (0.62 + 0.12 * rng.random()) * near
            z = (0.7 + 0.9 * rng.random()) * (1.0 - drop) + 0.04
            at = Vector((r * math.cos(a), r * math.sin(a), z))
            way = Vector((math.cos(a), math.sin(a), rng.uniform(-0.6, 0.6))).normalized()
            if k % 3 == 0:
                b.box(iron, at, (0.09, 0.05, 0.06), bevel=0.01, rot=(a, a * 2, 0))
            else:
                b.cone(iron if k % 2 else rust, at + way * 0.08, at - way * 0.1, 0.024, verts=6)


def stand_pose():
    for p, z in REST.items():
        p.location = (0, 0, z)
        p.rotation_euler = (0, 0, 0)
    band.rotation_euler = (0.16, 0.1, 0)
    scrap()


def attack_pose(t):
    k = int(round(t * 8))
    part, near, turn = [(0, 1, 0), (0.09, 1.12, 0.15), (0.17, 1.22, 0.4), (-0.03, 0.62, 0.9), (-0.02, 0.6, 1.15), (0.02, 0.72, 1.3), (0.03, 0.86, 1.4), (0.01, 0.95, 1.42)][k]
    stand_pose()
    base.location = (0, 0, 0.62 - part)
    top.location = (0, 0, 1.62 + part)
    top.rotation_euler = (0, 0, turn * 0.5)
    base.rotation_euler = (0, 0, -turn * 0.5)
    band.rotation_euler = (0.16 - part, 0.1 + part, turn)
    scrap(turn, near)


def death_pose(t, facing=0):
    stand_pose()
    f = lambda a, c: min(max((t - a) / (c - a), 0.0), 1.0) ** 2
    d0, d1, d2 = f(0.0, 0.35), f(0.06, 0.5), f(0.12, 0.62)
    base.location, base.rotation_euler = (0.1 * d0, 0.05 * d0, 0.62 - 0.4 * d0), (1.2 * d0, 0.4 * d0, 0)
    mid.location, mid.rotation_euler = (-0.18 * d1, 0.12 * d1, 1.1 - 0.84 * d1), (0.3 * d1, 1.5 * d1, 0)
    top.location, top.rotation_euler = (0.3 * d2, -0.24 * d2, 1.62 - 1.4 * d2), (1.5 * d2, 0.5 * d2, 0)
    band.location, band.rotation_euler = (0, 0, 1.1 - 1.04 * d1), (0.16 * (1 - d1), 0.1 * (1 - d1), 0)
    scrap(0.0, 1.0 + 0.2 * d0, d0)


stand_pose()
P.render(b, "lodestone")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "lodestone_attack", 8, attack_pose)
P.render_anim(b, "lodestone_death", 8, death_pose)
print("DONE")
