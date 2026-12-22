"""Archer: a hooded ranger in a team-coloured hood and cloak and a leather jerkin, drawing a
longbow, with a quiver of white-fletched arrows on the back. Also renders a walk cycle: the legs
swing from hip and knee joints while the body bobs and twists.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/archer.py
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
b = C.Builder("archer")

HIP_Z, KNEE_Z = 0.85, 0.48
body = b.pivot("body", (0.0, 0.0, 0.0))
hips, knees = {}, {}

# Legs, each hinged at the hip and knee: dark trousers, soft boots.
for s in (P.L, P.R):
    y = 0.13 * s
    hips[s] = b.pivot(f"hip{s}", (0.0, y, HIP_Z), parent=body)
    knees[s] = b.pivot(f"knee{s}", (0.0, y, KNEE_Z), parent=hips[s])
    with b.under(hips[s]):
        b.box(m.wool, (0.0, y, 0.665), (0.17, 0.14, 0.40), bevel=0.06)      # thigh
    with b.under(knees[s]):
        b.blob(m.wool, (0.0, y, KNEE_Z), (0.08, 0.07, 0.07))                 # knee
        b.box(m.wool, (0.0, y, 0.37), (0.16, 0.13, 0.24), bevel=0.05)       # shin
        b.box(m.dark_leather, (0.05, y, 0.13), (0.28, 0.14, 0.26), bevel=0.05)  # boot

with b.under(body):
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

# Walk cycle. Each leg swings SWING radians either side of straight down, half a cycle apart;
# the swinging leg bends at the knee; the body drops so the planted foot stays on the ground,
# and twists a little with the stride. One cycle covers two steps.
SWING, KNEE_BEND, TWIST = 0.42, 0.8, 0.06
LEG = HIP_Z
print("WALK_STRIDE", 4.0 * LEG * math.sin(SWING))  # ground covered per cycle, in Blender units


def walk_pose(t):
    phase = t * math.tau
    for s, offset in ((P.L, 0.0), (P.R, math.pi)):
        a = phase + offset
        hips[s].rotation_euler = (0, -SWING * math.sin(a), 0)  # negative swings the foot forward
        knees[s].rotation_euler = (0, KNEE_BEND * max(0.0, math.cos(a)) ** 1.5, 0)
    body.location.z = -LEG * (1.0 - math.cos(SWING * math.sin(phase)))
    body.rotation_euler = (0, 0, TWIST * math.sin(phase))


def stand_pose(_t=0.0):
    for s in (P.L, P.R):
        hips[s].rotation_euler = (0, 0, 0)
        knees[s].rotation_euler = (0, 0, 0)
    body.location.z = 0.0
    body.rotation_euler = (0, 0, 0)


stand_pose()
P.render(b, "archer")
C.render_animation(
    b, "archer_walk", 8, walk_pose,
    out_dir=os.path.join(P.ROOT, "assets", "units"),
    preview_dir=os.path.join(P.ROOT, "art", "previews"),
    tmp_dir=os.path.join(P.ROOT, "art", ".frames"),
)
print("DONE")
