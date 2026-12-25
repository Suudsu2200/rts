"""Worker: a stocky miner in a team tunic with rolled sleeves, a leather apron and boots, a bushy
beard under a wide straw hat (a big round brim reads well from the high camera), and a pickaxe.

Renders the standing sprite plus two animations:
  worker_walk  8 frames: the walk cycle with the pick resting on his right shoulder and his left
               arm swinging
  worker_work  8 frames, looping: both hands on the haft, he heaves the pick up over his
               shoulder and drives it down into the ground in front of him (landing at t = HIT),
               then lifts it again. Played while he mines, builds and fights.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/worker.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
straw = C.material("straw", (0.86, 0.7, 0.38), metal=0.0, rough=0.8)
straw_dark = C.material("straw_dark", (0.6, 0.45, 0.2), metal=0.0, rough=0.85)
beard = C.material("beard", (0.35, 0.2, 0.09), metal=0.0, rough=0.7)
iron = C.material("iron", (0.4, 0.4, 0.42), metal=1.0, rough=0.5)
b = C.Builder("worker")
HIP_Z, KNEE_Z = 0.80, 0.46
body = b.pivot("body", (0.0, 0.0, 0.0))
hat = b.pivot("hat", (0.0, 0.0, 1.57), parent=body)


def thigh(y):
    b.box(m.wool, (0.0, y, 0.64), (0.22, 0.19, 0.36), bevel=0.07)          # trousers


def shin(y):
    b.box(m.wool, (0.0, y, 0.36), (0.18, 0.16, 0.26), bevel=0.06)
    b.box(m.dark_leather, (0.0, y, 0.18), (0.21, 0.19, 0.22), bevel=0.06)  # boot
    b.box(m.dark_leather, (0.07, y, 0.06), (0.33, 0.19, 0.12), bevel=0.05)


hips, knees = P.leg_rig(b, body, 0.15, HIP_Z, KNEE_Z, thigh, shin)

SHOULDER = {P.L: Vector((0.0, 0.29, 1.27)), P.R: Vector((0.0, -0.29, 1.27))}

with b.under(body):
    # Broad team tunic, belted, with a leather apron over the front.
    b.box(m.team, (0.0, 0.0, 1.06), (0.42, 0.56, 0.52), bevel=0.14)
    b.box(m.team, (0.0, 0.0, 0.80), (0.38, 0.50, 0.16), bevel=0.06)       # tunic skirt
    b.box(m.leather, (0.0, 0.0, 0.84), (0.44, 0.58, 0.07), bevel=0.02)    # belt
    b.box(iron, (0.225, 0.0, 0.84), (0.02, 0.07, 0.06), bevel=0.0)      # buckle
    b.box(m.leather, (0.185, 0.0, 0.80), (0.06, 0.40, 0.36), bevel=0.04)  # apron, belt to knee
    b.box(m.dark_leather, (0.05, -0.30, 0.74), (0.14, 0.08, 0.14), bevel=0.03)  # pouch
    for s in (P.L, P.R):                                                    # tunic shoulders
        b.blob(m.team, SHOULDER[s] + Vector((0, -0.02 * s, -0.02)), (0.12, 0.11, 0.10))

    # Head: face, big nose, bushy beard, under a wide-brimmed straw hat.
    b.blob(m.skin, (0.03, 0.0, 1.47), (0.13, 0.12, 0.14))
    b.blob(m.skin, (0.16, 0.0, 1.47), (0.04, 0.035, 0.04))
    b.blob(beard, (0.10, 0.0, 1.37), (0.10, 0.13, 0.11))
    b.blob(beard, (0.06, 0.0, 1.32), (0.09, 0.11, 0.07))
with b.under(hat):
    b.cone(straw, (0.0, 0.0, 1.57), (0.0, 0.0, 1.61), 0.34, verts=32, radius2=0.30, smooth=True)  # brim
    b.ring(straw_dark, (0.0, 0.0, 1.585), 0.335, 0.012, axis="Z")
    b.cone(straw, (0.0, 0.0, 1.59), (0.0, 0.0, 1.74), 0.15, verts=24, radius2=0.11, smooth=True)  # crown
    b.blob(straw, (0.0, 0.0, 1.74), (0.11, 0.11, 0.03))
    b.ring(m.team, (0.0, 0.0, 1.625), 0.145, 0.02, axis="Z")                # team hat band


def arm(s, hand, pole):
    elbow = P.ik(SHOULDER[s], hand, 0.27, 0.26, pole)
    b.rod(m.team, SHOULDER[s], elbow, 0.075)                  # sleeve
    b.blob(m.team, elbow, (0.08, 0.08, 0.08))                 # rolled cuff
    b.rod(m.skin, elbow, hand, 0.06)                          # bare forearm
    b.blob(m.skin, hand, (0.06, 0.06, 0.06))


def pickaxe(grip, haft):
    """The pick, held at `grip` (the right hand), haft pointing along `haft`."""
    haft = Vector(haft).normalized()
    head = grip + haft * 0.62
    side = Vector((0, 1, 0))
    blade = haft.cross(side).normalized()           # the head lies across the haft, in the swing plane
    if blade.z > 0:
        blade = -blade                              # the long spike points down / forward on the blow
    b.rod(m.wood, grip - haft * 0.10, head + haft * 0.05, 0.035)
    b.box(iron, head, (0.11, 0.10, 0.11), bevel=0.02)
    b.cone(iron, head, head + blade * 0.40 - haft * 0.08, 0.06, verts=6)   # spike
    b.cone(iron, head, head - blade * 0.26 - haft * 0.04, 0.055, verts=6)  # back pick


def empty_hands(left, right, l_pole, grip, haft):
    """The pick lies where it fell; his hands are open."""
    with b.rebuild("tool"):
        with b.under(b.ground):
            pickaxe(grip, haft)
        with b.under(body):
            arm(P.R, right, (-0.2, -1.0, -0.7))
            arm(P.L, left, l_pole)


def hold(grip, haft, left_hand=None, l_pole=(0.3, 1.0, -0.6)):
    with b.rebuild("tool"), b.under(body):
        pickaxe(grip, haft)
        arm(P.R, grip, (-0.2, -1.0, -0.7))
        h = Vector(haft).normalized()
        arm(P.L, left_hand if left_hand is not None else grip + h * 0.24, l_pole)


# Carry pose: the pick on his right shoulder, head behind him.
CARRY_GRIP, CARRY_HAFT = Vector((0.20, -0.30, 1.08)), Vector((-0.52, 0.02, 0.85))

# Swing keyframes: (t, right-hand grip, haft direction, body lean forward).
HIT = 0.45  # the frame the pick lands (unit_types.gd attack_hit)
SWING = [
    (0.00, Vector((0.32, -0.12, 0.98)), Vector((0.75, 0.05, 0.66)), 0.00),   # held up in front
    (0.28, Vector((0.12, -0.10, 1.38)), Vector((-0.55, 0.05, 0.84)), -0.12),  # heaved over the shoulder
    (0.36, Vector((0.28, -0.08, 1.30)), Vector((0.30, 0.04, 0.95)), -0.04),   # coming over the top
    (HIT, Vector((0.48, -0.06, 0.78)), Vector((0.74, 0.02, -0.67)), 0.28),    # driven into the ground
    (0.58, Vector((0.46, -0.06, 0.80)), Vector((0.70, 0.02, -0.71)), 0.26),   # stuck for a beat
    (0.80, Vector((0.38, -0.10, 0.92)), Vector((0.85, 0.04, 0.20)), 0.10),    # pried loose
    (1.00, Vector((0.32, -0.12, 0.98)), Vector((0.75, 0.05, 0.66)), 0.00),
]


def work_pose(t):
    P.stand(body, hips, knees)
    knees[P.L].rotation_euler = (0, 0.12, 0)          # a wide, braced stance
    grip, haft, lean = P.keyframes(SWING, t)
    body.rotation_euler = (0, lean, 0)
    body.location.z = -0.04 * math.sin(math.pi * min(t / HIT, 1.0))
    hold(grip, haft)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    swing = math.sin(t * math.tau)                    # the left arm swings against the left leg
    hold(CARRY_GRIP, CARRY_HAFT, left_hand=Vector((0.22 * swing, 0.33, 0.86 + 0.06 * abs(swing))),
         l_pole=(-0.6, 0.3, -0.4))


def death_pose(t, facing=0):
    """Struck: his hat jumps, his knees go, and he lands flat on his back with his arms flung out, the pick
    dropped beside him. The
    hat comes down after him."""
    tip, gone, fling = P.drop(t)
    P.give(hips, knees, body, HIP_Z, gone)
    body.rotation_euler = (0, 0.25 * gone * (1 - tip / 1.6), 0)
    left = Vector((0.04, 0.34, 0.86)).lerp(Vector((0.05, 0.66, 1.45)), fling)
    empty_hands(left, CARRY_GRIP.lerp(Vector((0.05, -0.62, 1.32)), fling), (-0.6, 0.3, -0.4),
                *P.let_go(t, facing, CARRY_GRIP, CARRY_HAFT, 0.1, 0.62, down=0.36, out=0.62, along=0.35, thick=0.07))
    off, turn = P.keyframes([(0.0, 0.0, 0.0), (0.1, 0.16, -0.2), (0.3, 0.42, 0.5), (0.5, 0.5, 1.1), (0.68, 0.34, 1.75), (0.78, 0.38, 1.45), (0.9, 0.34, 1.6), (1.0, 0.34, 1.6)], t)
    hat.location = (0.22 * min(t * 3, 1), 0.12 * min(t * 3, 1), 1.57 + off)
    hat.rotation_euler = (0.2 * turn, -turn * 0.15, 0)
    P.topple(b, facing, tip, lift=0.2, slide=0.62)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.stand(body, hips, knees)
hold(CARRY_GRIP, CARRY_HAFT, left_hand=Vector((0.04, 0.34, 0.86)), l_pole=(-0.6, 0.3, -0.4))
P.render(b, "worker")
P.render_anim(b, "worker_walk", 8, walk_pose)
P.render_anim(b, "worker_work", 8, work_pose)
P.render_anim(b, "worker_death", 9, death_pose)
print("DONE")
