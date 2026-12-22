"""Cleric: a priestess in long white robes with gold trim, a team stole and cape, long hair
under a gold circlet, a staff topped with a glowing sun, and holy light gathering in her raised
left hand (where the healing beam starts).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/cleric.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
holy = C.material("holy", (1.0, 0.82, 0.35), rough=0.2, emit=1.3)
hair = C.material("hair", (0.28, 0.15, 0.07), metal=0.0, rough=0.55)
b = C.Builder("cleric")

# Long flared robe down to the ground, gold hem and sash.
b.cone(m.linen, (0.0, 0.0, 0.02), (0.0, 0.0, 1.02), 0.33, verts=32, radius2=0.17, smooth=True)
b.ring(m.gold, (0.0, 0.0, 0.05), 0.325, 0.022, axis="Z")
b.ring(m.gold, (0.0, 0.0, 0.99), 0.175, 0.025, axis="Z")
b.blob(m.linen, (0.01, 0.0, 1.20), (0.15, 0.20, 0.22))                     # bodice

# Team stole: over the shoulders and hanging down the front; team cape down the back.
b.blob(m.team, (0.0, 0.0, 1.36), (0.16, 0.23, 0.06))
for s in (P.L, P.R):
    b.box(m.team, (0.17, 0.08 * s, 0.95), (0.03, 0.07, 0.72), bevel=0.01, rot=(0, -0.2, 0))
    b.box(m.gold, (0.24, 0.08 * s, 0.62), (0.03, 0.075, 0.03), bevel=0.0, rot=(0, -0.2, 0))
b.box(m.team, (-0.20, 0.0, 0.80), (0.04, 0.40, 1.08), bevel=0.02, rot=(0, 0.1, 0))

# Head: face, hair gathered at the back and falling down between the shoulders, gold circlet.
b.blob(m.skin, (0.03, 0.0, 1.53), (0.095, 0.085, 0.11))
b.blob(hair, (-0.02, 0.0, 1.57), (0.11, 0.105, 0.12))
b.blob(hair, (0.04, 0.0, 1.63), (0.08, 0.10, 0.04))                        # hair over the brow
for i in range(8):
    t = i / 7.0
    r = 0.075 - 0.02 * t
    b.blob(hair, (-0.08 - 0.07 * t, 0.0, 1.50 - 0.32 * t), (r, r * 1.2, r * 1.3))
b.ring(m.gold, (0.02, 0.0, 1.60), 0.10, 0.012, axis="Z")
b.blob(holy, (0.12, 0.0, 1.605), (0.018, 0.018, 0.018))                     # circlet gem

# Staff in the right hand, topped with a gold ring around a glowing sun.
foot, head = (0.30, -0.26, 0.04), (0.37, -0.26, 1.90)
b.rod(m.wood, foot, head, 0.025)
b.ring(m.gold, (0.37, -0.26, 1.96), 0.09, 0.016, axis="X")
b.blob(holy, (0.37, -0.26, 1.96), (0.06, 0.06, 0.06))
b.cone(m.gold, (0.37, -0.26, 1.86), (0.37, -0.26, 1.90), 0.04, radius2=0.025)

# Wide white sleeves with gold cuffs; the left hand raised with light gathering in it.
P.limb(b, m.linen, m.linen, (0.0, -0.20, 1.34), (0.06, -0.31, 1.08), (0.33, -0.26, 1.12),
       r_up=0.06, r_fore=0.075, hand_mat=m.skin, hand_r=0.045)
P.limb(b, m.linen, m.linen, (0.0, 0.20, 1.34), (0.16, 0.28, 1.14), (0.38, 0.16, 1.25),
       r_up=0.06, r_fore=0.075, hand_mat=m.skin, hand_r=0.045)
b.blob(holy, (0.45, 0.16, 1.27), (0.045, 0.045, 0.045))

P.render(b, "cleric")
print("DONE")
