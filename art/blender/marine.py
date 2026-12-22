"""Railgun trooper: a heavy power-armoured soldier with a two-handed railgun.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/marine.py
Writes assets/units/marine.png, marine_team.png, marine_flash.png and previews in art/previews/.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import common as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))

C.reset_scene()

armor = C.material("armor", (1, 1, 1), metal=0.35, rough=0.35, team=True)
under = C.material("undersuit", (0.08, 0.085, 0.1), metal=0.2, rough=0.7)
plate = C.material("plate", (0.28, 0.3, 0.33), metal=0.85, rough=0.3)
gunmetal = C.material("gunmetal", (0.12, 0.13, 0.15), metal=0.9, rough=0.25)
rail = C.material("rail", (0.55, 0.58, 0.62), metal=1.0, rough=0.15)
visor = C.material("visor", (1.0, 0.45, 0.05), rough=0.1, emit=1.6)
coil = C.material("coil", (0.15, 0.75, 1.0), rough=0.2, emit=1.5)

b = C.Builder("marine")
L, R = 1, -1  # +Y is the soldier's left (he faces +X)

# Legs: armoured shins and boots, knee plates, dark thighs.
for s in (L, R):
    y = 0.21 * s
    b.box(plate, (0.06, y, 0.09), (0.40, 0.22, 0.18), bevel=0.04)          # boot
    b.box(armor, (0.0, y, 0.36), (0.27, 0.22, 0.38), bevel=0.05)           # shin guard
    b.box(plate, (0.11, y, 0.57), (0.14, 0.20, 0.17), bevel=0.04)          # knee plate
    b.box(under, (-0.02, y, 0.76), (0.26, 0.21, 0.32), bevel=0.05)         # thigh
    b.box(armor, (0.0, y * 1.25, 0.80), (0.22, 0.08, 0.26), bevel=0.03)    # outer thigh plate

# Hips and torso.
b.box(plate, (0.0, 0.0, 0.96), (0.40, 0.58, 0.16), bevel=0.04)             # belt
b.box(under, (0.02, 0.0, 1.08), (0.36, 0.46, 0.18), bevel=0.05)            # abdomen
b.box(armor, (0.0, 0.0, 1.32), (0.56, 0.72, 0.42), bevel=0.10)             # chest
b.box(armor, (0.17, 0.0, 1.36), (0.28, 0.50, 0.30), bevel=0.08)            # chest plate
b.box(plate, (0.31, 0.0, 1.30), (0.04, 0.30, 0.10), bevel=0.015)           # chest vent

# Power pack on the back with twin exhausts and a glowing core strip.
b.box(plate, (-0.40, 0.0, 1.36), (0.30, 0.56, 0.48), bevel=0.06)
b.box(coil, (-0.56, 0.0, 1.34), (0.02, 0.30, 0.06), bevel=0.0)
for s in (L, R):
    b.rod(gunmetal, (-0.50, 0.18 * s, 1.40), (-0.50, 0.18 * s, 1.78), 0.075)
    b.rod(under, (-0.50, 0.18 * s, 1.77), (-0.50, 0.18 * s, 1.80), 0.055)

# Shoulder pauldrons: broad angled plates that slope down and out, with a metal ridge and trim.
for s in (L, R):
    tilt = (-0.35 * s, 0, 0)
    b.box(armor, (-0.02, 0.46 * s, 1.53), (0.44, 0.27, 0.17), bevel=0.07, rot=tilt)
    b.box(plate, (-0.02, 0.47 * s, 1.44), (0.46, 0.28, 0.04), bevel=0.015, rot=tilt)
    b.box(plate, (-0.02, 0.42 * s, 1.63), (0.40, 0.05, 0.03), bevel=0.01, rot=tilt)

# Head: collar, rounded helmet, wide visor slit.
b.box(under, (0.0, 0.0, 1.58), (0.30, 0.38, 0.10), bevel=0.04)
b.blob(armor, (0.03, 0.0, 1.73), (0.21, 0.19, 0.19))
b.box(plate, (0.17, 0.0, 1.66), (0.12, 0.22, 0.10), bevel=0.04)            # jaw guard
b.box(visor, (0.205, 0.0, 1.76), (0.06, 0.28, 0.08), bevel=0.02)

# Railgun, held at chest height on the right side, pointing forward (+X).
gy, gz = -0.16, 1.20
b.box(gunmetal, (-0.08, gy, gz - 0.02), (0.28, 0.11, 0.16), bevel=0.03)    # stock
b.box(gunmetal, (0.34, gy, gz), (0.64, 0.18, 0.23), bevel=0.04)            # receiver
b.box(armor, (0.36, gy, gz + 0.02), (0.40, 0.19, 0.08), bevel=0.02)        # team stripe
b.box(plate, (0.30, gy, gz + 0.14), (0.32, 0.07, 0.06), bevel=0.015)       # top housing
b.box(rail, (0.38, gy, gz + 0.20), (0.14, 0.06, 0.06), bevel=0.01)         # sight
b.rod(coil, (0.20, gy, gz - 0.15), (0.50, gy, gz - 0.15), 0.06)            # power cell
b.box(gunmetal, (0.22, gy, gz - 0.13), (0.08, 0.08, 0.18), bevel=0.02)     # grip
for dz in (0.075, -0.075):
    b.box(rail, (1.02, gy, gz + dz), (0.78, 0.08, 0.05), bevel=0.012)      # twin rails
b.box(gunmetal, (1.00, gy, gz + 0.115), (0.70, 0.05, 0.03), bevel=0.01)    # spine over the rails
b.box(coil, (1.02, gy, gz), (0.74, 0.025, 0.06), bevel=0.0)                # charged slug channel
for x in (0.74, 0.90, 1.06, 1.22):
    b.ring(plate, (x, gy, gz), 0.115, 0.03)                                # accelerator coils
    b.ring(coil, (x + 0.035, gy, gz), 0.10, 0.012)                         # their glow
b.box(gunmetal, (1.43, gy, gz), (0.08, 0.16, 0.24), bevel=0.025)           # muzzle cap

# Arms: right hand on the grip, left hand forward under the rails.
r_sh, l_sh = (0.0, -0.45, 1.44), (0.0, 0.45, 1.44)
r_el, l_el = (0.02, -0.44, 1.12), (0.26, 0.36, 1.12)
r_hand, l_hand = (0.24, gy - 0.03, gz - 0.06), (0.66, gy + 0.02, gz - 0.07)
b.rod(under, r_sh, r_el, 0.11)
b.rod(under, l_sh, l_el, 0.11)
b.rod(armor, r_el, r_hand, 0.12, bevel=0.02)                              # armoured forearms
b.rod(armor, l_el, l_hand, 0.12, bevel=0.02)
for p in (r_el, l_el):
    b.blob(plate, p, (0.11, 0.11, 0.11))                                   # elbow joints
for p in (r_hand, l_hand):
    b.box(plate, p, (0.15, 0.13, 0.12), bevel=0.04)                        # gauntlets

C.setup_stage(look_at=(0.0, 0.0, 0.95), ortho_scale=3.2)
C.render_unit(
    b, "marine",
    out_dir=os.path.join(ROOT, "assets", "units"),
    preview_dir=os.path.join(ROOT, "art", "previews"),
    tmp_dir=os.path.join(ROOT, "art", ".frames"),
)
print("DONE")
