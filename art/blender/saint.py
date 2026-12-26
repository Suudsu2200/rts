"""Stone Saint: a statue off the Reliquary's front, got down and gone to war. Weathered limestone with moss in its folds, a
hooded head bowed, a gold ring of light behind it, and a tower shield as tall as a man with a painted cross in the team
colour. It hasn't any legs to speak of: it walks as you'd walk a wardrobe, one corner and then the other.

  saint_walk     8 frames: rocked over onto one edge, swung round, and set down; then the other.
  saint_attack   7 frames: the shield drawn up (1, 2), brought down on its edge (3), and settled (4-6).
  saint_plant    6 frames: it kneels in behind its shield, and its head comes up and the ring lights.
  saint_death    8 frames: cracked across, it comes down in pieces.

Render from the repo root:
    blender -b --python art/blender/saint.py -- --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
stone = C.material("limestone", (0.36, 0.345, 0.31), rough=0.92)
pale = C.material("limestone_worn", (0.5, 0.48, 0.43), rough=0.9)
shade = C.material("limestone_dark", (0.2, 0.19, 0.175), rough=0.95)
moss = C.material("moss", (0.13, 0.2, 0.07), rough=1.0)
light = C.material("light", (1.0, 0.86, 0.5), emit=3.0)
hollow = C.material("hood_dark", (0.03, 0.03, 0.03), rough=1.0)

b = C.Builder("saint")
lower = b.pivot("lower", (0.0, 0.0, 0.0))
upper = b.pivot("upper", (0.0, 0.0, 0.92), parent=lower)
head = b.pivot("head", (0.0, 0.0, 1.62), parent=upper)
arm = b.pivot("shield", (0.32, 0.1, 1.1), parent=upper)

with b.under(lower):
    b.box(shade, (0.0, 0.0, 0.06), (0.74, 0.74, 0.12), bevel=0.02)                 # the block it was cut from
    b.box(stone, (0.0, 0.0, 0.15), (0.66, 0.66, 0.08), bevel=0.02)
    b.cone(stone, (0.0, 0.0, 0.18), (0.0, 0.0, 0.96), 0.36, verts=22, radius2=0.24, smooth=True)
    for k in range(16):                                                            # the folds of its robe
        a = k * math.tau / 16
        r0, r1 = 0.35, 0.235
        b.cone(pale if k % 3 == 0 else stone, (r0 * math.cos(a), r0 * math.sin(a), 0.19), (r1 * math.cos(a + 0.1), r1 * math.sin(a + 0.1), 0.95), 0.062, verts=8, radius2=0.035, smooth=True)
    for x, y, z, r in ((-0.3, 0.18, 0.24, 0.1), (-0.2, -0.3, 0.22, 0.09), (0.26, -0.26, 0.2, 0.07), (-0.36, -0.05, 0.2, 0.08), (0.1, 0.36, 0.2, 0.07)):
        b.blob(moss, (x, y, z), (r, r, r * 0.45))

with b.under(upper):
    b.blob(stone, (0.0, 0.0, 1.16), (0.27, 0.33, 0.36))
    b.blob(pale, (0.03, 0.0, 1.42), (0.23, 0.38, 0.15))
    for s in (-1, 1):
        b.blob(stone, (0.0, 0.34 * s, 1.36), (0.16, 0.15, 0.18))
        b.cone(stone, (0.02, 0.36 * s, 1.34), (0.26, 0.24 * s, 1.08), 0.13, verts=14, radius2=0.1, smooth=True)   # its sleeves
        b.blob(pale, (0.29, 0.2 * s, 1.07), (0.075, 0.07, 0.075))
    b.ring(m.gold, (0.0, 0.0, 0.97), 0.285, 0.028, axis="Z")
    b.blob(moss, (-0.08, 0.3, 1.5), (0.13, 0.12, 0.05))
    b.blob(moss, (-0.2, -0.12, 1.36), (0.08, 0.14, 0.12))
    for k in range(7):                                                             # a stole down its back, painted once
        b.box(m.team, (-0.262 - 0.004 * k, 0.0, 1.42 - 0.09 * k), (0.03, 0.2, 0.095), bevel=0.01)

with b.under(head):
    b.blob(stone, (-0.02, 0.0, 1.76), (0.185, 0.175, 0.2))
    b.cone(stone, (-0.05, 0.0, 1.82), (-0.13, 0.0, 2.02), 0.14, verts=16, radius2=0.02, smooth=True)
    b.blob(hollow, (0.085, 0.0, 1.74), (0.1, 0.115, 0.135))
    b.blob(pale, (0.095, 0.0, 1.715), (0.075, 0.075, 0.105))
    for s in (-1, 1):
        b.blob(light, (0.163, 0.031 * s, 1.745), (0.016, 0.02, 0.011))
with b.under(head):
    b.ring(m.gold, (-0.2, 0.0, 1.84), 0.33, 0.026, axis="X")
    for k in range(12):
        a = k * math.tau / 12
        b.cone(m.gold, (-0.2, 0.35 * math.cos(a), 1.84 + 0.35 * math.sin(a)), (-0.2, (0.45 if k % 2 else 0.41) * math.cos(a), 1.84 + (0.45 if k % 2 else 0.41) * math.sin(a)), 0.028, verts=6)

with b.under(arm):                                                                 # the shield, stood up in front of it
    b.box(shade, (0.42, 0.0, 0.86), (0.09, 0.66, 1.12), bevel=0.04)
    b.box(stone, (0.45, 0.0, 0.86), (0.07, 0.6, 1.06), bevel=0.03)
    b.box(stone, (0.45, 0.0, 1.38), (0.07, 0.41, 0.41), bevel=0.02, rot=(math.pi / 4, 0, 0))
    b.box(m.team, (0.492, 0.0, 0.94), (0.02, 0.17, 1.2), bevel=0.006)
    b.box(m.team, (0.492, 0.0, 1.06), (0.02, 0.56, 0.18), bevel=0.006)
    b.blob(m.gold, (0.505, 0.0, 1.06), (0.05, 0.09, 0.09))
    for y in (-0.31, 0.31):
        b.rod(m.gold, (0.47, y, 0.36), (0.47, y, 1.38), 0.018, verts=8)
    b.blob(moss, (0.47, 0.2, 0.37), (0.05, 0.12, 0.06))


def halo(k):
    """The ring lights: k from 0 to 1."""
    with b.rebuild("halo"), b.under(head):
        if k > 0.02:
            b.ring(light, (-0.19, 0.0, 1.84), 0.33, 0.014 + 0.018 * k, axis="X")


def stand_pose():
    for p, at in ((lower, (0, 0, 0)), (upper, (0, 0, 0.92)), (head, (0, 0, 0.70)), (arm, (0.32, 0.1, 0.18))):
        p.location = at
        p.rotation_euler = (0, 0, 0)
    head.rotation_euler = (0, -0.42, 0)
    halo(0.0)


def walk_pose(t):
    stand_pose()
    a = t * math.tau
    roll = 0.17 * math.sin(a)
    lower.rotation_euler = (roll, 0.03, 0.2 * math.cos(a))
    lower.location = (0, 0.05 * math.sin(a), 0.36 * abs(math.sin(roll)))
    upper.rotation_euler = (-0.45 * roll, 0.03, -0.1 * math.cos(a))
    head.rotation_euler = (-0.4 * roll, -0.4, 0)


def attack_pose(t):
    k = int(round(t * 7))
    up, lean, out = [(0, 0, 0), (0.14, -0.07, -0.04), (0.3, -0.15, -0.05), (-0.02, 0.24, 0.22), (-0.03, 0.2, 0.2), (0.0, 0.1, 0.1), (0.0, 0.03, 0.03)][k]
    stand_pose()
    lower.rotation_euler = (0, lean * 0.5, 0)
    upper.rotation_euler = (0, lean, 0)
    arm.location = (0.32 + out, 0.1, 0.18 + up)
    arm.rotation_euler = (0, -0.5 * up, 0)


def plant_pose(t):
    k = min(t * 6 / 5, 1.0)
    stand_pose()
    lower.location = (0, 0, -0.1 * k)
    upper.location = (0.03 * k, 0, 0.92 - 0.12 * k)
    arm.location = (0.36, 0.1, 0.18 - 0.02 * k)
    head.rotation_euler = (0, -0.42 - 0.2 * k, 0)
    halo(max(k * 1.4 - 0.4, 0.0))


def death_pose(t, facing=0):
    stand_pose()
    f = lambda a, c: min(max((t - a) / (c - a), 0.0), 1.0) ** 2
    crack, hd, sh, low = f(0.0, 0.5), f(0.08, 0.5), f(0.15, 0.62), f(0.3, 0.8)
    upper.rotation_euler = (0.5 * crack, -1.35 * crack, 0.3 * crack)
    upper.location = (-0.32 * crack, 0.1 * crack, 0.92 - 0.62 * crack)
    head.location = (0.2 * hd, -0.42 * hd, 0.70 - 0.42 * hd)
    head.rotation_euler = (1.9 * hd, -0.42 + 1.4 * hd, 0)
    arm.location = (0.32 + 0.5 * sh, 0.1, 0.18 + 0.35 * sh)
    arm.rotation_euler = (0, 2.7 * sh, 0)
    lower.rotation_euler = (-0.16 * low, 0.1 * low, 0)


stand_pose()
P.render(b, "saint")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "saint_walk", 8, walk_pose)
P.render_anim(b, "saint_attack", 7, attack_pose)
P.render_anim(b, "saint_plant", 6, plant_pose)
P.render_anim(b, "saint_death", 8, death_pose)
print("DONE")
