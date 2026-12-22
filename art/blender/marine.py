"""Railgun trooper: a heavy power-armoured soldier with a two-handed railgun.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/marine.py
Writes assets/units/marine.png, marine_team.png, marine_flash.png and previews in art/previews/.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import trooper as T  # noqa: E402

C.reset_scene()
m = T.Mats()
b = C.Builder("marine")
T.body(b, m)
T.power_pack(b, m)

# Railgun, held at chest height on the right side, pointing forward (+X).
gy, gz = -0.16, 1.20
b.box(m.gunmetal, (-0.08, gy, gz - 0.02), (0.28, 0.11, 0.16), bevel=0.03)    # stock
b.box(m.gunmetal, (0.34, gy, gz), (0.64, 0.18, 0.23), bevel=0.04)            # receiver
b.box(m.armor, (0.36, gy, gz + 0.02), (0.40, 0.19, 0.08), bevel=0.02)        # team stripe
b.box(m.plate, (0.30, gy, gz + 0.14), (0.32, 0.07, 0.06), bevel=0.015)       # top housing
b.box(m.bright, (0.38, gy, gz + 0.20), (0.14, 0.06, 0.06), bevel=0.01)       # sight
b.rod(m.glow, (0.20, gy, gz - 0.15), (0.50, gy, gz - 0.15), 0.06)            # power cell
b.box(m.gunmetal, (0.22, gy, gz - 0.13), (0.08, 0.08, 0.18), bevel=0.02)     # grip
for dz in (0.075, -0.075):
    b.box(m.bright, (1.02, gy, gz + dz), (0.78, 0.08, 0.05), bevel=0.012)    # twin rails
b.box(m.gunmetal, (1.00, gy, gz + 0.115), (0.70, 0.05, 0.03), bevel=0.01)    # spine over the rails
b.box(m.glow, (1.02, gy, gz), (0.74, 0.025, 0.06), bevel=0.0)                # charged slug channel
for x in (0.74, 0.90, 1.06, 1.22):
    b.ring(m.plate, (x, gy, gz), 0.115, 0.03)                                # accelerator coils
    b.ring(m.glow, (x + 0.035, gy, gz), 0.10, 0.012)                         # their glow
b.box(m.gunmetal, (1.43, gy, gz), (0.08, 0.16, 0.24), bevel=0.025)           # muzzle cap

# Arms: right hand on the grip, left hand forward under the rails.
T.arm(b, m, T.R, (0.02, -0.44, 1.12), (0.24, gy - 0.03, gz - 0.06))
T.arm(b, m, T.L, (0.26, 0.36, 1.12), (0.66, gy + 0.02, gz - 0.07))

T.render(b, "marine")
print("DONE")
