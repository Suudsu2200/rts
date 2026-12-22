"""Archer: a hooded ranger in a team-coloured hood and cloak and a leather jerkin, drawing a
longbow, with a quiver of white-fletched arrows on the back.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/archer.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
b = C.Builder("archer")

# Legs: soft boots and dark trousers.
for s in (P.L, P.R):
    y = 0.13 * s
    b.box(m.dark_leather, (0.05, y, 0.13), (0.28, 0.14, 0.26), bevel=0.05)
    b.box(m.wool, (0.0, y, 0.55), (0.17, 0.14, 0.60), bevel=0.06)

# Leather jerkin with a belt and a short skirt.
b.box(m.leather, (0.0, 0.0, 0.82), (0.30, 0.46, 0.18), bevel=0.05)
b.box(m.dark_leather, (0.0, 0.0, 0.92), (0.33, 0.48, 0.07), bevel=0.02)
b.blob(m.gold, (0.17, 0.0, 0.92), (0.025, 0.04, 0.03))                      # buckle
b.box(m.leather, (0.0, 0.0, 1.14), (0.30, 0.44, 0.44), bevel=0.10)
b.box(m.dark_leather, (0.15, 0.0, 1.16), (0.02, 0.04, 0.36), bevel=0.0)     # lacing

# Team cloak hanging down the back from a mantle over the shoulders.
b.box(m.team, (-0.19, 0.0, 0.98), (0.05, 0.52, 0.86), bevel=0.02, rot=(0, 0.12, 0))
b.blob(m.team, (-0.03, 0.0, 1.37), (0.19, 0.29, 0.08))

# Quiver across the back with arrows poking out over the right shoulder.
b.rod(m.dark_leather, (-0.25, 0.13, 0.98), (-0.27, -0.10, 1.48), 0.07)
for dy, dz in ((0.0, 0.0), (0.03, 0.02), (-0.03, 0.01), (0.0, 0.04)):
    top = (-0.28 + dy * 0.5, -0.12 + dy, 1.62 + dz)
    b.rod(m.wood, (-0.27, -0.10 + dy, 1.46), top, 0.008)
    b.box(m.feather, top, (0.05, 0.012, 0.07), bevel=0.0)

# Head in a team hood with a pointed back; the face peeks out the front.
b.blob(m.team, (0.0, 0.0, 1.57), (0.15, 0.14, 0.16))
b.cone(m.team, (-0.07, 0.0, 1.61), (-0.25, 0.0, 1.50), 0.10, smooth=True)
b.blob(m.skin, (0.09, 0.0, 1.54), (0.07, 0.09, 0.10))
b.blob(m.team, (0.07, 0.0, 1.63), (0.08, 0.13, 0.05))                       # hood's brim over the brow

# Longbow held out in the left hand, drawn back to the cheek with an arrow nocked.
grip = (0.52, 0.08, 1.26)
top_mid, top = (0.50, 0.08, 1.56), (0.43, 0.08, 1.82)
low_mid, low = (0.50, 0.08, 0.96), (0.43, 0.08, 0.70)
for a, c in ((grip, top_mid), (top_mid, top), (grip, low_mid), (low_mid, low)):
    b.rod(m.wood, a, c, 0.025)
b.rod(m.dark_leather, (0.52, 0.08, 1.20), (0.52, 0.08, 1.32), 0.032)         # grip wrap
draw = (0.12, -0.03, 1.33)
for tip in (top, low):
    b.rod(m.linen, tip, draw, 0.006)                                         # string
b.rod(m.wood, draw, (0.70, 0.07, 1.28), 0.011)                               # arrow
b.cone(m.steel, (0.70, 0.07, 1.28), (0.76, 0.075, 1.278), 0.022)             # arrowhead
b.box(m.feather, (0.16, -0.02, 1.33), (0.07, 0.012, 0.04), bevel=0.0)        # fletching

# Arms: leather sleeves, dark bracers, bare hands.
P.limb(b, m.leather, m.dark_leather, (0.0, 0.22, 1.32), (0.25, 0.17, 1.29), grip,
       hand_mat=m.skin)
P.limb(b, m.leather, m.dark_leather, (0.0, -0.22, 1.32), (-0.10, -0.26, 1.34), draw,
       hand_mat=m.skin)

P.render(b, "archer")
print("DONE")
