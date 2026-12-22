"""Swordsman: a knight in steel plate over mail, a team surcoat, a great helm with a team plume,
a team heater shield with a gold boss, and a longsword raised ready.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/swordsman.py
"""
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
b = C.Builder("swordsman")

# Legs: steel sabatons and greaves, knee cops, mail thighs.
for s in (P.L, P.R):
    y = 0.17 * s
    b.box(m.steel, (0.06, y, 0.09), (0.34, 0.17, 0.18), bevel=0.05)
    b.box(m.steel, (0.0, y, 0.37), (0.20, 0.17, 0.38), bevel=0.06)
    b.blob(m.steel, (0.09, y, 0.57), (0.08, 0.08, 0.08))
    b.box(m.dark_steel, (-0.01, y, 0.73), (0.22, 0.18, 0.34), bevel=0.07)

# Team surcoat: a skirt below the belt and a panel over the breastplate, with a gold emblem.
b.box(m.team, (0.0, 0.0, 0.80), (0.38, 0.50, 0.34), bevel=0.04)
b.box(m.leather, (0.0, 0.0, 0.98), (0.40, 0.52, 0.08), bevel=0.02)
b.box(m.steel, (0.0, 0.0, 1.22), (0.40, 0.58, 0.46), bevel=0.14)
b.box(m.team, (0.03, 0.0, 1.18), (0.40, 0.44, 0.38), bevel=0.08)
b.box(m.gold, (0.235, 0.0, 1.22), (0.02, 0.09, 0.09), bevel=0.0, rot=(0.785, 0, 0))

# Layered steel pauldrons sloping down and out.
for s in (P.L, P.R):
    for i in range(3):
        b.box(m.steel, (-0.01, (0.30 + 0.035 * i) * s, 1.45 - 0.06 * i), (0.34 - 0.03 * i, 0.20, 0.07),
              bevel=0.03, rot=(-(0.45 + 0.1 * i) * s, 0, 0))

# Great helm with a dark eye slit and a team plume sweeping back over the top.
b.rod(m.steel, (0.02, 0.0, 1.50), (0.02, 0.0, 1.76), 0.15, bevel=0.03)
b.blob(m.steel, (0.02, 0.0, 1.76), (0.15, 0.15, 0.06))
b.box(m.black, (0.165, 0.0, 1.66), (0.02, 0.20, 0.03), bevel=0.0)
b.box(m.steel, (0.17, 0.0, 1.59), (0.015, 0.025, 0.12), bevel=0.0)         # nasal ridge
for i in range(16):
    t = i / 15.0
    b.blob(m.team, (0.08 - 0.36 * t, 0.0, 1.84 - 0.14 * t * t), (0.065, 0.045 - 0.012 * t, 0.065 - 0.02 * t))

# Heater shield on the left arm, angled forward and out.
turn = 0.35
n = Vector((0.94, 0.34, 0.0))
c = Vector((0.38, 0.36, 1.12))
b.box(m.steel, c - n * 0.015, (0.04, 0.44, 0.50), bevel=0.02, rot=(0, 0, turn))
b.box(m.steel, c - n * 0.015 + Vector((0, 0, -0.23)), (0.04, 0.31, 0.31), bevel=0.02, rot=(0.785, 0, turn))
b.box(m.paint, c, (0.05, 0.40, 0.46), bevel=0.02, rot=(0, 0, turn))
b.box(m.paint, c + Vector((0, 0, -0.23)), (0.05, 0.28, 0.28), bevel=0.02, rot=(0.785, 0, turn))
b.blob(m.gold, c + n * 0.04 + Vector((0, 0, 0.02)), (0.04, 0.07, 0.07))      # boss

# Longsword raised forward in the right hand.
hand = Vector((0.34, -0.30, 1.10))
up = Vector((0.55, -0.05, 0.83)).normalized()
b.blob(m.gold, hand - up * 0.13, (0.04, 0.04, 0.04))                         # pommel
b.rod(m.leather, hand - up * 0.11, hand + up * 0.05, 0.022)                   # grip
b.box(m.gold, hand + up * 0.07, (0.05, 0.24, 0.035), bevel=0.01,
      rot=(0, -1.0, 0))                                                      # crossguard
b.rod(m.steel, hand + up * 0.08, hand + up * 0.80, 0.035, verts=4)            # blade
b.cone(m.steel, hand + up * 0.80, hand + up * 0.92, 0.035, verts=4)           # point

# Arms: mail upper arms, steel vambraces and gauntlets.
P.limb(b, m.dark_steel, m.steel, (0.0, -0.31, 1.36), (0.08, -0.40, 1.08), tuple(hand),
       r_up=0.08, r_fore=0.075, joint=m.steel)
b.box(m.steel, hand, (0.12, 0.11, 0.10), bevel=0.03)
P.limb(b, m.dark_steel, m.steel, (0.0, 0.31, 1.36), (0.14, 0.42, 1.10), (0.30, 0.33, 1.14),
       r_up=0.08, r_fore=0.075, joint=m.steel)

P.render(b, "swordsman")
print("DONE")
