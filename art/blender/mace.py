"""Mace trooper: power-armoured melee infantry with a spiked energy mace and an arm shield.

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
m = T.Mats(visor=(1.0, 0.25, 0.05), glow=(1.0, 0.35, 0.05))
b = C.Builder("mace")
T.body(b, m)
T.power_pack(b, m)
b.box(m.plate, (0.0, 0.0, 1.93), (0.34, 0.05, 0.07), bevel=0.02)             # helmet crest

# Mace in the right hand, raised forward and up, ready to swing.
hand = Vector((0.36, -0.42, 1.18))
head = Vector((0.80, -0.42, 1.56))
axis = (head - hand).normalized()
b.rod(m.gunmetal, hand - axis * 0.16, head, 0.04)                            # shaft
b.blob(m.plate, hand - axis * 0.18, (0.06, 0.06, 0.06))                      # pommel
b.blob(m.plate, head, (0.15, 0.15, 0.15))                                    # head
b.blob(m.glow, head + axis * 0.02, (0.12, 0.155, 0.12))                      # glowing core band
for d in ((0, 1, 0), (0, -1, 0), (0.6, 0, 0.8), (-0.8, 0, 0.6), (0.8, 0, -0.6),
          (0, 0.7, 0.7), (0, -0.7, 0.7), (0, 0.7, -0.7), (0, -0.7, -0.7)):
    d = Vector(d).normalized()
    b.cone(m.bright, head + d * 0.11, head + d * 0.29, 0.05)                 # spikes
T.arm(b, m, T.R, (0.10, -0.56, 1.13), tuple(hand))

# Shield on the left forearm, angled to cover the front and left.
T.arm(b, m, T.L, (0.14, 0.55, 1.13), (0.34, 0.42, 1.18))
turn = (0, 0, 0.35)
b.box(m.plate, (0.40, 0.47, 1.15), (0.05, 0.50, 0.70), bevel=0.03, rot=turn)  # rim
b.box(m.armor, (0.43, 0.46, 1.15), (0.06, 0.44, 0.62), bevel=0.04, rot=turn)  # face
b.box(m.glow, (0.465, 0.45, 1.15), (0.02, 0.05, 0.40), bevel=0.0, rot=turn)   # glow stripe

T.render(b, "mace")
print("DONE")
