"""Archer: a hooded ranger in a team-coloured hood and cloak and a leather jerkin, drawing a
longbow, with a quiver of white-fletched arrows on the back.

Renders the standing sprite plus two animations:
  archer_walk    8 frames: the walk cycle (legs hinged at hip and knee)
  archer_attack  6 frames: loose at t = 0, reach back to the quiver, nock, draw to full by t = 1
                 (the standing pose), so firing over and over loops smoothly.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/archer.py
"""
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
b = C.Builder("archer")
HIP_Z, KNEE_Z = 0.85, 0.48
body = b.pivot("body", (0.0, 0.0, 0.0))


def thigh(y):
    b.box(m.wool, (0.0, y, 0.665), (0.17, 0.14, 0.40), bevel=0.06)


def shin(y):
    b.blob(m.wool, (0.0, y, KNEE_Z), (0.08, 0.07, 0.07))
    b.box(m.wool, (0.0, y, 0.37), (0.16, 0.13, 0.24), bevel=0.05)
    b.box(m.dark_leather, (0.05, y, 0.13), (0.28, 0.14, 0.26), bevel=0.05)


hips, knees = P.leg_rig(b, body, 0.13, HIP_Z, KNEE_Z, thigh, shin)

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
    b.blob(m.team, (0.07, 0.0, 1.63), (0.08, 0.13, 0.05))                       # hood's brim

# --- Arms, bow and arrow: rebuilt for every pose ----------------------------------------

L_SHOULDER, R_SHOULDER = Vector((0.0, 0.22, 1.32)), Vector((0.0, -0.22, 1.32))
ARM = 0.28  # upper arm and forearm length
GRIP = Vector((0.52, 0.08, 1.26))   # bow hand at full draw
DRAW = Vector((0.12, -0.03, 1.33))  # string hand at full draw, by the cheek
ARROW = 0.59


def arms(grip, hand, mode):
    """mode: 'rest' (string slack, no arrow), 'carry' (an arrow in the string hand),
    'nocked' (arrow on the string, string pulled to the hand)."""
    with b.rebuild("arms"), b.under(body):
        # Longbow in the left hand, limbs curving back from the grip.
        top_mid, top = grip + Vector((-0.02, 0, 0.30)), grip + Vector((-0.09, 0, 0.56))
        low_mid, low = grip + Vector((-0.02, 0, -0.30)), grip + Vector((-0.09, 0, -0.56))
        for a, c in ((grip, top_mid), (top_mid, top), (grip, low_mid), (low_mid, low)):
            b.rod(m.wood, a, c, 0.025)
        b.rod(m.dark_leather, grip - Vector((0, 0, 0.06)), grip + Vector((0, 0, 0.06)), 0.032)
        string = hand if mode == "nocked" else grip + Vector((-0.08, 0, 0))
        for tip in (top, low):
            b.rod(m.linen, tip, string, 0.006)
        if mode == "nocked":
            fly = (grip + Vector((0.18, 0, 0.02)) - string).normalized()
            tail, head = string, string + fly * ARROW
        elif mode == "carry":
            fly = Vector((0.9, 0.15, -0.1)).normalized()
            tail, head = hand - fly * 0.1, hand + fly * (ARROW - 0.1)
        if mode in ("nocked", "carry"):
            b.rod(m.wood, tail, head, 0.011)
            b.cone(m.steel, head, head + fly * 0.06, 0.022)
            b.box(m.feather, tail + fly * 0.04, (0.07, 0.012, 0.04), bevel=0.0)
        # Arms: leather sleeves, dark bracers, bare hands; elbows solved from the hands.
        l_elbow = P.ik(L_SHOULDER, grip, ARM, ARM, (0.0, 1.0, -0.4))
        r_elbow = P.ik(R_SHOULDER, hand, ARM, ARM, (-1.0, -0.6, 0.15))
        P.limb(b, m.leather, m.dark_leather, L_SHOULDER, l_elbow, grip, hand_mat=m.skin)
        P.limb(b, m.leather, m.dark_leather, R_SHOULDER, r_elbow, hand, hand_mat=m.skin)


# Attack keyframes: (t, bow hand, string hand, mode). t = 0 is the moment the arrow leaves.
ATTACK = [
    (0.00, GRIP, Vector((0.02, -0.15, 1.37)), "rest"),                      # loosed: hand flicks back
    (0.20, GRIP + Vector((-0.03, 0.01, -0.06)), Vector((-0.10, -0.22, 1.44)), "rest"),
    (0.40, GRIP + Vector((-0.04, 0.01, -0.08)), Vector((-0.24, -0.12, 1.58)), "carry"),  # at the quiver
    (0.62, GRIP + Vector((-0.02, 0.0, -0.04)), Vector((0.36, 0.02, 1.29)), "nocked"),    # nocked
    (1.00, GRIP, DRAW, "nocked"),                                           # full draw
]


def attack_pose(t):
    P.stand(body, hips, knees)
    grip, hand, mode = P.keyframes(ATTACK, t)
    arms(grip, hand, mode)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    arms(GRIP, DRAW, "nocked")


print("WALK_STRIDE", P.walk_stride(HIP_Z))
attack_pose(1.0)
P.render(b, "archer")
P.render_anim(b, "archer_walk", 8, walk_pose)
P.render_anim(b, "archer_attack", 6, attack_pose)
print("DONE")
