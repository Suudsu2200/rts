"""Medic: a lightly armoured woman with a sleek rounded suit, a ponytail out the back of her
helmet, a round medical shield on her left arm and a healing emitter in her right hand.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/medic.py
"""
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import trooper as T  # noqa: E402

C.reset_scene()
m = T.Mats(visor=(0.3, 1.0, 0.45), glow=(0.15, 0.9, 0.3), glow_emit=0.8)
white = C.material("white", (0.9, 0.92, 0.95), metal=0.1, rough=0.4)
green = C.material("green", (0.12, 0.7, 0.28), metal=0.1, rough=0.4)
hair = C.material("hair", (0.4, 0.13, 0.05), metal=0.0, rough=0.55)
b = C.Builder("medic")

# Long slim legs: sleek boots, team shin guards, small knee caps.
for s in (T.L, T.R):
    y = 0.14 * s
    b.box(white, (0.05, y, 0.08), (0.30, 0.15, 0.16), bevel=0.05)
    b.box(m.armor, (0.0, y, 0.34), (0.18, 0.15, 0.38), bevel=0.06)
    b.blob(white, (0.07, y, 0.55), (0.07, 0.07, 0.07))
    b.box(m.under, (-0.01, y, 0.76), (0.19, 0.16, 0.36), bevel=0.07)
    b.box(m.armor, (0.0, y * 1.3, 0.88), (0.17, 0.05, 0.16), bevel=0.02)    # hip plates

# Pelvis, narrow waist, rounded chest armour with a white panel and green cross.
b.box(m.plate, (0.0, 0.0, 0.94), (0.26, 0.40, 0.13), bevel=0.05)
b.box(m.under, (0.01, 0.0, 1.06), (0.20, 0.26, 0.16), bevel=0.07)
b.blob(m.armor, (0.02, 0.0, 1.27), (0.18, 0.24, 0.20))
b.box(white, (0.16, 0.0, 1.29), (0.06, 0.16, 0.16), bevel=0.03)
b.box(green, (0.195, 0.0, 1.29), (0.01, 0.11, 0.035), bevel=0.0)
b.box(green, (0.195, 0.0, 1.29), (0.01, 0.035, 0.11), bevel=0.0)
b.box(m.under, (0.0, 0.0, 1.45), (0.16, 0.20, 0.08), bevel=0.03)            # collar

# Small rounded pauldrons with white trim.
for s in (T.L, T.R):
    b.blob(m.armor, (-0.01, 0.27 * s, 1.41), (0.11, 0.085, 0.065))
    b.blob(white, (-0.01, 0.275 * s, 1.37), (0.115, 0.09, 0.025))

# Slim back pack with two short gel canisters.
b.box(m.plate, (-0.20, 0.0, 1.18), (0.12, 0.30, 0.28), bevel=0.04)
for s in (T.L, T.R):
    b.rod(m.glow, (-0.27, 0.09 * s, 1.04), (-0.27, 0.09 * s, 1.26), 0.05)

# Sleek helmet, longer at the back, with a wraparound visor.
b.blob(m.armor, (0.01, 0.0, 1.60), (0.15, 0.13, 0.14))
b.blob(m.armor, (-0.06, 0.0, 1.62), (0.11, 0.115, 0.11))
b.blob(m.visor, (0.08, 0.0, 1.605), (0.075, 0.125, 0.045))
b.box(white, (0.0, 0.0, 1.74), (0.20, 0.04, 0.02), bevel=0.01)              # white crest line

# Ponytail: a band at the back of the helmet, then hair tapering down her back.
b.ring(white, (-0.16, 0.0, 1.655), 0.05, 0.018, axis="X")
# A smooth tail: overlapping blobs along a curve that flicks slightly to one side.
for i in range(12):
    t = i / 11.0
    x = -0.19 - 0.16 * t + 0.03 * t * t
    z = 1.65 - 0.36 * t
    y = 0.04 * t * t
    r = 0.068 - 0.035 * t
    b.blob(hair, (x, y, z), (r, r * 0.9, r * 1.2))

# Healing emitter in the right hand.
gy, gz = -0.18, 1.12
b.box(m.gunmetal, (0.40, gy, gz), (0.22, 0.09, 0.11), bevel=0.03)
b.box(white, (0.39, gy, gz + 0.06), (0.16, 0.10, 0.025), bevel=0.01)
b.rod(m.bright, (0.51, gy, gz), (0.62, gy, gz), 0.028)
b.ring(m.glow, (0.58, gy, gz), 0.045, 0.012)
b.blob(m.glow, (0.645, gy, gz), (0.04, 0.04, 0.04))
T.arm(b, m, T.R, (0.04, -0.33, 1.08), (0.28, gy - 0.01, gz - 0.03), (0.11, 0.10, 0.09),
      shoulder=(0.0, -0.29, 1.38), size=0.75, joint=white, glove=white)

# Round medical shield on the left arm, angled forward and out: team face, white rim,
# a thin green energy edge and a green cross on a white disc.
T.arm(b, m, T.L, (0.12, 0.36, 1.10), (0.28, 0.31, 1.13), (0.11, 0.10, 0.09),
      shoulder=(0.0, 0.29, 1.38), size=0.75, joint=white, glove=white)
n = Vector((0.92, 0.39, 0.0)).normalized()
c = Vector((0.36, 0.36, 1.10))
b.rod(m.glow, c - n * 0.006, c + n * 0.006, 0.345, verts=40)
b.rod(white, c - n * 0.02, c + n * 0.02, 0.33, verts=40, bevel=0.01)
b.rod(m.armor, c, c + n * 0.035, 0.29, verts=40)
b.rod(white, c + n * 0.03, c + n * 0.045, 0.12, verts=32)
turn = (0, 0, 0.40)
b.box(green, c + n * 0.05, (0.015, 0.16, 0.05), bevel=0.0, rot=turn)
b.box(green, c + n * 0.05, (0.015, 0.05, 0.16), bevel=0.0, rot=turn)

T.render(b, "medic")
print("DONE")
