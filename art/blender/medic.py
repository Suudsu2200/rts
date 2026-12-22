"""Medic: power-armoured field medic with a healing beam emitter and a pack of glowing canisters.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/medic.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import trooper as T  # noqa: E402

C.reset_scene()
m = T.Mats(visor=(0.3, 1.0, 0.45), glow=(0.15, 0.9, 0.3), glow_emit=0.8)
white = C.material("white", (0.9, 0.92, 0.95), metal=0.1, rough=0.4)
green = C.material("green", (0.15, 0.75, 0.3), metal=0.1, rough=0.4)
b = C.Builder("medic")
T.body(b, m)

# Medical pack: two glass canisters of glowing gel in a frame.
b.box(m.plate, (-0.40, 0.0, 1.36), (0.28, 0.56, 0.46), bevel=0.06)
for s in (T.L, T.R):
    y = 0.16 * s
    b.rod(m.glow, (-0.55, y, 1.20), (-0.55, y, 1.66), 0.075)
    for z in (1.20, 1.66):
        b.ring(m.plate, (-0.55, y, z), 0.08, 0.025, axis="Z")

# A white badge with a green cross on top of the helmet, where it reads from above.
b.blob(white, (0.03, 0.0, 1.915), (0.10, 0.10, 0.02))
b.box(green, (0.03, 0.0, 1.935), (0.13, 0.04, 0.02), bevel=0.005)
b.box(green, (0.03, 0.0, 1.935), (0.04, 0.13, 0.02), bevel=0.005)
for s in (T.L, T.R):  # white stripe along each pauldron
    b.box(white, (-0.02, 0.47 * s, 1.60), (0.42, 0.06, 0.03), bevel=0.01, rot=(-0.35 * s, 0, 0))

# Healing emitter, held in both hands in front of the chest.
gy, gz = -0.22, 1.17
b.box(m.gunmetal, (0.42, gy, gz), (0.30, 0.12, 0.15), bevel=0.03)            # body
b.box(white, (0.40, gy, gz + 0.08), (0.20, 0.13, 0.03), bevel=0.01)          # top plate
b.rod(m.glow, (0.34, gy, gz + 0.12), (0.48, gy, gz + 0.12), 0.03)            # gel vial
b.rod(m.bright, (0.56, gy, gz), (0.72, gy, gz), 0.035)                       # nozzle
b.ring(m.glow, (0.64, gy, gz), 0.06, 0.015)
b.blob(m.glow, (0.75, gy, gz), (0.045, 0.045, 0.045))                        # emitter tip
T.arm(b, m, T.R, (0.05, -0.47, 1.10), (0.30, gy - 0.02, gz - 0.04))
T.arm(b, m, T.L, (0.25, 0.33, 1.10), (0.46, gy + 0.10, gz - 0.08))

T.render(b, "medic")
print("DONE")
