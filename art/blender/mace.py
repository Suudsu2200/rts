"""Mace trooper: a hulking, hunched brute in rough bronze and iron, with a horned bucket helm,
a spiked pauldron, a team-coloured tabard and a two-handed spiked great mace.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/mace.py
"""
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import trooper as T  # noqa: E402

C.reset_scene()
m = T.Mats(visor=(1.0, 0.12, 0.04), glow=(1.0, 0.3, 0.04))
bronze = C.material("bronze", (0.5, 0.3, 0.12), metal=0.9, rough=0.35)
iron = C.material("iron", (0.2, 0.2, 0.21), metal=0.8, rough=0.55)
leather = C.material("leather", (0.2, 0.12, 0.07), metal=0.0, rough=0.8)
horn = C.material("horn", (0.85, 0.8, 0.68), metal=0.0, rough=0.5)
cloth = C.material("cloth", (1, 1, 1), metal=0.0, rough=0.85, team=True)
b = C.Builder("mace")
lean = (0, 0.22, 0)  # the torso hunches forward

# Thick legs in a wide stance: heavy bronze boots, iron greaves, leather thighs.
for s in (T.L, T.R):
    y = 0.27 * s
    b.box(bronze, (0.07, y, 0.10), (0.44, 0.29, 0.20), bevel=0.05)
    b.box(iron, (0.02, y, 0.34), (0.31, 0.27, 0.32), bevel=0.05)
    b.blob(bronze, (0.15, y, 0.50), (0.11, 0.12, 0.10))
    b.box(leather, (-0.02, y, 0.62), (0.33, 0.28, 0.30), bevel=0.08)

# Belt, tabard front and back (team colour), leather gut.
b.box(bronze, (0.0, 0.0, 0.80), (0.52, 0.72, 0.14), bevel=0.04)
b.blob(bronze, (0.27, 0.0, 0.80), (0.05, 0.09, 0.09))                        # buckle
b.box(cloth, (0.27, 0.0, 0.60), (0.04, 0.34, 0.40), bevel=0.01, rot=(0, -0.1, 0))
b.box(cloth, (-0.27, 0.0, 0.62), (0.04, 0.42, 0.38), bevel=0.01, rot=(0, 0.1, 0))
b.box(leather, (0.05, 0.0, 0.93), (0.46, 0.66, 0.18), bevel=0.07)

# Barrel chest of riveted iron with a team-coloured breastplate.
b.box(iron, (0.06, 0.0, 1.12), (0.62, 0.90, 0.50), bevel=0.15, rot=lean)
b.box(m.armor, (0.31, 0.0, 1.13), (0.10, 0.60, 0.38), bevel=0.05, rot=lean)
for y in (-0.22, 0.0, 0.22):
    b.blob(bronze, (0.37, y, 1.26), (0.03, 0.03, 0.03))                      # rivets

# Furnace pack on the back: an iron box with a glowing grille and one tall chimney.
b.box(iron, (-0.31, 0.0, 1.22), (0.24, 0.50, 0.40), bevel=0.05, rot=lean)
for z in (1.14, 1.22, 1.30):
    b.box(m.glow, (-0.44, 0.0, z), (0.02, 0.30, 0.03), bevel=0.0)
b.rod(bronze, (-0.38, 0.14, 1.30), (-0.40, 0.14, 1.70), 0.07)
b.rod(iron, (-0.40, 0.14, 1.68), (-0.40, 0.14, 1.74), 0.09)

# Shoulders: a huge spiked team pauldron on the right, stacked bronze plates on the left.
b.blob(m.armor, (0.0, -0.50, 1.36), (0.30, 0.26, 0.22))
b.blob(bronze, (0.0, -0.50, 1.27), (0.31, 0.27, 0.08))
for x, y in ((-0.12, -0.52), (0.04, -0.58), (0.18, -0.50)):
    b.cone(horn, (x, y, 1.50), (x, y - 0.06, 1.74), 0.055)
for i, z in enumerate((1.34, 1.25)):
    b.box(bronze if i == 0 else iron, (0.0, 0.48 + 0.04 * i, z), (0.34, 0.24, 0.10), bevel=0.03,
          rot=(-0.45 - 0.1 * i, 0, 0))

# Head sunk low and forward: an iron bucket helm with a glowing T-slit, a team stripe and horns.
hx = 0.30
b.rod(iron, (hx, 0, 1.30), (hx, 0, 1.58), 0.17, bevel=0.03)
b.blob(iron, (hx, 0, 1.58), (0.17, 0.17, 0.07))
b.box(m.armor, (hx, 0, 1.645), (0.36, 0.07, 0.03), bevel=0.01)
b.box(m.visor, (hx + 0.165, 0, 1.47), (0.03, 0.22, 0.045), bevel=0.0)
b.box(m.visor, (hx + 0.165, 0, 1.40), (0.03, 0.055, 0.15), bevel=0.0)
for s in (T.L, T.R):
    root, mid, tip = (hx, 0.15 * s, 1.52), (hx + 0.04, 0.32 * s, 1.60), (hx + 0.16, 0.37 * s, 1.80)
    b.rod(horn, root, mid, 0.06)
    b.blob(horn, mid, (0.06, 0.06, 0.06))
    b.cone(horn, mid, tip, 0.06)

# Two-handed great mace held across the body, head forward and to the left.
r_hand, l_hand = Vector((0.28, -0.22, 1.05)), Vector((0.52, 0.02, 1.18))
axis = (l_hand - r_hand).normalized()
head = r_hand + axis * 0.98
b.rod(leather, r_hand - axis * 0.26, head, 0.045)                           # haft
b.blob(bronze, r_hand - axis * 0.29, (0.07, 0.07, 0.07))                    # pommel
b.blob(iron, head, (0.17, 0.17, 0.17))
b.blob(m.glow, head, (0.145, 0.145, 0.145 * 1.18))                          # glowing core seams
for d in ((0, 0, 1), (0, 0, -1), (1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0),
          (0.7, 0.7, 0), (-0.7, 0.7, 0), (0.7, -0.7, 0), (-0.7, -0.7, 0)):
    d = Vector(d).normalized()
    b.cone(horn if d.z > 0.5 else bronze, head + d * 0.13, head + d * 0.33, 0.06)
b.cone(horn, head + axis * 0.15, head + axis * 0.40, 0.065)                 # top spike

# Thick arms with bronze gauntlets.
gl = (0.20, 0.18, 0.16)
T.arm(b, m, T.R, (0.05, -0.58, 1.05), tuple(r_hand), gl, shoulder=(0.0, -0.50, 1.32), size=1.3,
      fore=iron, joint=bronze, glove=bronze)
T.arm(b, m, T.L, (0.22, 0.50, 1.02), tuple(l_hand), gl, shoulder=(0.0, 0.48, 1.30), size=1.3,
      fore=iron, joint=bronze, glove=bronze)

T.render(b, "mace")
print("DONE")
