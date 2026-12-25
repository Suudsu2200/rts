"""Worker: a miner built like a barrel, sleeves rolled over forearms like hams. Straw hat with a dip in the
brim and a feather in the band, a beard you could lose a chisel in, team tunic under a scarred leather
apron, a bedroll and a lit lantern on his back, and a pickaxe worn bright at the point.

Renders the standing sprite plus three animations:
  worker_walk   8 frames: a rolling walk, the pick on his right shoulder and his left arm swinging
  worker_work   12 frames, looping: both hands on the haft, he heaves the pick up over his shoulder, rises
                onto his toes and drives it down in front of him (landing at t = HIT), then works it loose.
                Played while he mines, builds and fights; unit_feel.gd times it.
  worker_death  9 frames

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
straw_gap = C.material("straw_gap", (0.42, 0.29, 0.12), rough=0.9)
shirt = C.material("shirt", (0.62, 0.56, 0.45), rough=0.9)
trouser = C.material("trouser", (0.17, 0.13, 0.095), rough=0.9)
lamp = C.material("lamp", (1.0, 0.66, 0.2), rough=0.3, emit=1.3)
iron = C.material("iron", (0.4, 0.4, 0.42), metal=1.0, rough=0.5)
b = C.Builder("worker")
HIP_Z, KNEE_Z = 0.80, 0.44
body = b.pivot("body", (0.0, 0.0, 0.0))
torso = b.pivot("torso", (0.0, 0.0, 0.86), parent=body)
hat = b.pivot("hat", (0.0, 0.0, 1.57), parent=torso)


def thigh(y):
    b.cone(trouser, (0.0, y * 0.9, 0.84), (0.01, y, 0.45), 0.125, verts=14, radius2=0.092, smooth=True)


def shin(y):
    s = 1 if y > 0 else -1
    b.blob(trouser, (0.015, y, 0.45), (0.094, 0.092, 0.09))
    b.blob(m.leather, (0.085, y, 0.45), (0.03, 0.055, 0.06))                              # a knee patch
    b.cone(trouser, (0.0, y, 0.45), (0.0, y, 0.28), 0.09, verts=14, radius2=0.085, smooth=True)
    b.cone(m.dark_leather, (0.0, y, 0.33), (0.0, y, 0.1), 0.105, verts=14, radius2=0.082, smooth=True)   # boot, turned down at the top
    b.cone(m.leather, (0.0, y, 0.345), (0.0, y, 0.29), 0.112, verts=14, radius2=0.11, smooth=True)
    b.blob(m.dark_leather, (0.03, y, 0.075), (0.1, 0.08, 0.075))
    b.blob(m.dark_leather, (0.13, y + 0.01 * s, 0.065), (0.09, 0.078, 0.062))


hips, knees = P.leg_rig(b, body, 0.14, HIP_Z, KNEE_Z, thigh, shin)

SHOULDER = {P.L: Vector((0.0, 0.265, 1.27)), P.R: Vector((0.0, -0.265, 1.27))}

with b.under(body):
    b.cone(m.team, (0.0, 0.0, 0.74), (0.0, 0.0, 0.92), 0.225, verts=18, radius2=0.2, smooth=True)      # skirt of the tunic
    for k in range(9):
        a = k * math.tau / 9 + 0.2
        b.cone(m.team, (0.17 * math.cos(a), 0.18 * math.sin(a), 0.86), (0.225 * math.cos(a), 0.235 * math.sin(a), 0.69), 0.075, verts=10, radius2=0.07, smooth=True)

with b.under(torso):
    # A barrel of a man: belly, chest, thick neck.
    b.blob(m.team, (0.025, 0.0, 1.0), (0.21, 0.225, 0.2))
    b.blob(m.team, (0.0, 0.0, 1.17), (0.185, 0.25, 0.18))
    for s in (P.L, P.R):
        b.blob(m.team, (0.0, 0.225 * s, 1.265), (0.115, 0.1, 0.1))
    b.cone(m.skin, (0.0, 0.0, 1.28), (0.02, 0.0, 1.42), 0.085, verts=12, radius2=0.08, smooth=True)
    P.strand(b, straw, [Vector((-0.09, 0.0, 1.35)), Vector((0.0, 0.12, 1.33)), Vector((0.12, 0.05, 1.285)), Vector((0.135, 0.0, 1.26))], [0.035, 0.038, 0.038, 0.034], tip=False)    # neckerchief
    P.strand(b, straw, [Vector((-0.09, 0.0, 1.35)), Vector((0.0, -0.12, 1.33)), Vector((0.12, -0.05, 1.285)), Vector((0.135, 0.0, 1.26))], [0.035, 0.038, 0.038, 0.034], tip=False)
    # Leather apron from the chest, over a broad belt with a brass buckle and a hammer through it.
    for k in range(5):
        y = (k - 2) * 0.062
        P.strand(b, m.leather, [Vector((0.165 - 0.05 * abs(k - 2) / 2, y * 0.8, 1.22)), Vector((0.232 - 0.045 * abs(k - 2) / 2, y, 1.02)), Vector((0.235 - 0.04 * abs(k - 2) / 2, y * 1.1, 0.86))], [0.034, 0.038, 0.04], tip=False)
    for s in (-1, 1):
        P.strand(b, m.dark_leather, [Vector((0.16, 0.085 * s, 1.24)), Vector((0.05, 0.15 * s, 1.35)), Vector((-0.12, 0.1 * s, 1.26)), Vector((-0.19, 0.0, 1.05))], [0.02] * 4, tip=False)
    # On his back: a bedroll, and a lantern that's always lit.
    b.cone(shirt, (-0.235, -0.22, 1.235), (-0.235, 0.22, 1.235), 0.085, verts=16, radius2=0.085)
    for y in (-0.22, 0.22):
        b.blob(straw_dark, (-0.235, y, 1.235), (0.07, 0.02, 0.07))
    for y in (-0.12, 0.12):
        b.cone(m.dark_leather, (-0.235, y - 0.017, 1.235), (-0.235, y + 0.017, 1.235), 0.093, verts=16, radius2=0.093)
    b.blob(m.leather, (-0.225, 0.0, 1.03), (0.1, 0.155, 0.13))                                       # a pack under it
    lx = Vector((-0.24, 0.2, 0.93))
    b.cone(iron, lx + Vector((0, 0, -0.09)), lx + Vector((0, 0, -0.065)), 0.055, verts=10, radius2=0.055)
    b.cone(lamp, lx + Vector((0, 0, -0.065)), lx + Vector((0, 0, 0.04)), 0.042, verts=10, radius2=0.036)
    b.cone(iron, lx + Vector((0, 0, 0.04)), lx + Vector((0, 0, 0.09)), 0.056, verts=10, radius2=0.015)
    for k in range(4):
        a = k * math.pi / 2 + 0.4
        q = Vector((math.cos(a) * 0.046, math.sin(a) * 0.046, 0))
        b.rod(iron, lx + q + Vector((0, 0, -0.07)), lx + q + Vector((0, 0, 0.045)), 0.008, verts=5)

    # Head: weathered face, big nose, brows, a great beard in locks.
    b.blob(m.skin, (0.035, 0.0, 1.475), (0.118, 0.112, 0.125))
    b.blob(m.skin, (0.15, 0.0, 1.47), (0.042, 0.036, 0.036))
    for s in (-1, 1):
        b.blob(m.skin, (0.03, 0.115 * s, 1.475), (0.025, 0.022, 0.035))
        b.blob(m.black, (0.138, 0.042 * s, 1.505), (0.012, 0.014, 0.014))
        b.cone(beard, (0.145, 0.015 * s, 1.53), (0.115, 0.09 * s, 1.535), 0.02, verts=8, radius2=0.012, smooth=True)
        P.strand(b, beard, [Vector((0.155, 0.012 * s, 1.435)), Vector((0.15, 0.075 * s, 1.41)), Vector((0.125, 0.125 * s, 1.375))], [0.028, 0.026], tip=True)
    b.blob(beard, (0.075, 0.0, 1.385), (0.09, 0.115, 0.07))
    for k in range(7):
        y = (k - 3) / 3
        P.strand(b, beard, [Vector((0.115 - 0.03 * y * y, 0.085 * y, 1.4)), Vector((0.175 - 0.045 * y * y, 0.08 * y, 1.28)), Vector((0.185 - 0.03 * y * y, 0.045 * y, 1.15 + 0.045 * abs(y)))], [0.045, 0.04], tip=True)

with b.under(hat):                                                                                    # brim dipping fore and aft
    n = 20
    def brim(r, k):
        a = k * math.tau / n
        return Vector((math.cos(a) * r * 1.04, math.sin(a) * r, 1.6 - 0.062 * (r / 0.31) ** 2 * math.cos(2 * a) - 0.018 * (r / 0.31) + 0.006 * math.sin(5 * a)))
    for i, r in enumerate((0.155, 0.187, 0.219, 0.251, 0.283, 0.313)):                                # plaited, ring by ring
        P.strand(b, straw if i % 2 == 0 else straw_dark, [brim(r, k) for k in range(n + 1)], [0.0215] * (n + 1), tip=False)
    for i in range(6):
        z, r = 1.605 + 0.026 * i, (0.142, 0.14, 0.136, 0.129, 0.115, 0.09)[i]
        P.strand(b, straw if i % 2 else straw_dark, [Vector((math.cos(k * math.tau / n) * r, math.sin(k * math.tau / n) * r, z)) for k in range(n + 1)], [0.021] * (n + 1), tip=False)
    b.blob(straw, (0.0, 0.0, 1.735), (0.1, 0.1, 0.024))
    b.cone(straw_gap, (0, 0, 1.59), (0, 0, 1.735), 0.137, verts=20, radius2=0.09, smooth=True)
    b.cone(m.team, (0, 0, 1.612), (0, 0, 1.66), 0.166, verts=24, radius2=0.16, smooth=True)
    for k in range(4):                                                                                # a feather stuck in it
        f = k / 3
        b.cone(m.feather, (-0.02 - 0.05 * k, -0.155 - 0.018 * k, 1.64 + 0.05 * k), (-0.07 - 0.05 * k, -0.173 - 0.018 * k, 1.69 + 0.05 * k), 0.022 + 0.01 * math.sin(f * 3), verts=8, radius2=0.03 - 0.022 * f, smooth=True)


def arm(s, hand, pole):
    elbow = P.ik(SHOULDER[s], hand, 0.26, 0.26, pole)
    b.cone(m.team, SHOULDER[s], elbow, 0.092, verts=12, radius2=0.078, smooth=True)     # sleeve
    d = (elbow - SHOULDER[s]).normalized()
    b.cone(shirt, elbow - d * 0.07, elbow + d * 0.0, 0.088, verts=12, radius2=0.088)     # rolled up
    b.blob(m.skin, elbow, (0.068,) * 3)
    mid = elbow.lerp(hand, 0.35)
    b.cone(m.skin, elbow, mid, 0.066, verts=12, radius2=0.075, smooth=True)              # a forearm that does this all day
    b.cone(m.skin, mid, hand, 0.075, verts=12, radius2=0.046, smooth=True)
    b.blob(m.leather, hand, (0.06, 0.058, 0.058))                                        # glove
    e = (hand - elbow).normalized()
    b.cone(m.leather, hand - e * 0.075, hand - e * 0.02, 0.068, verts=12, radius2=0.056, smooth=True)


def pickaxe(grip, haft):
    """The pick, held at `grip` (the right hand), haft pointing along `haft`."""
    haft = Vector(haft).normalized()
    head = grip + haft * 0.62
    side = Vector((0, 1, 0))
    blade = haft.cross(side).normalized()           # the head lies across the haft, in the swing plane
    if blade.z > 0:
        blade = -blade                              # the long spike points down / forward on the blow
    b.cone(m.wood, grip - haft * 0.14, head + haft * 0.05, 0.036, verts=10, radius2=0.03, smooth=True)
    b.rod(m.dark_leather, grip - haft * 0.13, grip - haft * 0.05, 0.041, verts=10)
    b.cone(iron, head - haft * 0.055, head + haft * 0.055, 0.056, verts=10, radius2=0.052)
    P.strand(b, iron, [head, head + blade * 0.17 + haft * 0.012, head + blade * 0.33 - haft * 0.05], [0.055, 0.047, 0.032], tip=False)      # a curved spike, bright at the point
    b.cone(m.steel, head + blade * 0.33 - haft * 0.05, head + blade * 0.45 - haft * 0.12, 0.032, verts=8)
    P.strand(b, iron, [head, head - blade * 0.15 + haft * 0.008, head - blade * 0.26 - haft * 0.03], [0.055, 0.045, 0.04], tip=False)
    b.blob(m.steel, head - blade * 0.28 - haft * 0.04, (0.045, 0.06, 0.045))


def empty_hands(left, right, l_pole, grip, haft):
    """The pick lies where it fell; his hands are open."""
    with b.rebuild("tool"):
        with b.under(b.ground):
            pickaxe(grip, haft)
        with b.under(torso):
            arm(P.R, right, (-0.2, -1.0, -0.7))
            arm(P.L, left, l_pole)


def hold(grip, haft, left_hand=None, l_pole=(0.3, 1.0, -0.6)):
    with b.rebuild("tool"), b.under(torso):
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
    (0.14, Vector((0.24, -0.12, 1.18)), Vector((0.12, 0.05, 1.0)), -0.05),
    (0.28, Vector((0.10, -0.10, 1.44)), Vector((-0.62, 0.05, 0.8)), -0.2),  # heaved over the shoulder
    (0.36, Vector((0.28, -0.08, 1.30)), Vector((0.30, 0.04, 0.95)), -0.08),   # coming over the top
    (HIT, Vector((0.48, -0.06, 0.78)), Vector((0.74, 0.02, -0.67)), 0.42),    # driven into the ground
    (0.58, Vector((0.46, -0.06, 0.80)), Vector((0.70, 0.02, -0.71)), 0.4),   # stuck for a beat
    (0.80, Vector((0.38, -0.10, 0.92)), Vector((0.85, 0.04, 0.20)), 0.16),    # pried loose
    (1.00, Vector((0.32, -0.12, 0.98)), Vector((0.75, 0.05, 0.66)), 0.00),
]


def work_pose(t):
    P.stand(body, hips, knees)
    grip, haft, lean = P.keyframes(SWING, t)
    up, down, tug = P.keyframes([(0.0, 0.15, 0.0, 0.0), (0.28, 1.0, 0.0, 0.0), (0.36, 0.7, 0.2, 0.0), (HIT, 0.0, 1.0, 0.0), (0.58, 0.0, 0.95, 0.0), (0.68, 0.0, 0.6, 1.0), (0.8, 0.0, 0.3, 0.2), (1.0, 0.15, 0.0, 0.0)], t)
    # Up on his toes behind it, then all his weight down through his knees.
    body.location = (0.03 * down - 0.02 * tug, 0, 0.045 * up - 0.085 * down)
    body.rotation_euler = (0, 0.25 * lean, 0.10 * up - 0.06 * down)
    torso.rotation_euler = (0.05 * tug, 0.75 * lean, 0.12 * up - 0.10 * down)
    hat.rotation_euler = (0, 0.10 * up - 0.16 * down, 0)
    for s, fwd in ((P.L, 1.0), (P.R, -0.8)):                   # a wide, braced stance
        hips[s].rotation_euler = (0.09 * s, -0.24 * fwd - 0.42 * down * (1.0 if fwd > 0 else 0.35), 0)
        knees[s].rotation_euler = (0, 0.2 + 0.62 * down, 0)
    hold(grip, haft)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    swing = math.sin(t * math.tau)                             # the left arm swings against the left leg
    torso.rotation_euler = (0.055 * math.cos(t * math.tau), 0.08, -0.14 * swing)        # he rolls as he goes
    hat.rotation_euler = (-0.05 * math.cos(t * math.tau), 0.03 * math.cos(2 * t * math.tau), 0)
    hold(CARRY_GRIP + Vector((0, 0, 0.012 * math.cos(2 * t * math.tau))), CARRY_HAFT, left_hand=Vector((0.22 * swing + 0.04, 0.35, 0.88 + 0.06 * abs(swing))),
         l_pole=(-0.6, 0.3, -0.4))


def death_pose(t, facing=0):
    """Struck: his hat jumps, his knees go, and he lands flat on his back with his arms flung out, the pick
    dropped beside him. The
    hat comes down after him."""
    tip, gone, fling = P.drop(t)
    P.give(hips, knees, body, HIP_Z, gone)
    torso.rotation_euler = (0, 0, 0)
    body.rotation_euler = (0, 0.25 * gone * (1 - tip / 1.6), 0)
    left = Vector((0.04, 0.34, 0.86)).lerp(Vector((0.05, 0.66, 1.45)), fling)
    empty_hands(left, CARRY_GRIP.lerp(Vector((0.05, -0.62, 1.32)), fling), (-0.6, 0.3, -0.4),
                *P.let_go(t, facing, CARRY_GRIP, CARRY_HAFT, 0.1, 0.62, down=0.36, out=0.62, along=0.35, thick=0.07))
    off, turn = P.keyframes([(0.0, 0.0, 0.0), (0.1, 0.16, -0.2), (0.3, 0.42, 0.5), (0.5, 0.5, 1.1), (0.68, 0.34, 1.75), (0.78, 0.38, 1.45), (0.9, 0.34, 1.6), (1.0, 0.34, 1.6)], t)
    hat.location = (0.22 * min(t * 3, 1), 0.12 * min(t * 3, 1), 1.57 - 0.86 + off)
    hat.rotation_euler = (0.2 * turn, -turn * 0.15, 0)
    P.topple(b, facing, tip, lift=0.2, slide=0.62)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.stand(body, hips, knees)
hips[P.L].rotation_euler = (0.06, -0.1, 0)
hips[P.R].rotation_euler = (-0.06, 0.08, 0)
knees[P.L].rotation_euler = knees[P.R].rotation_euler = (0, 0.08, 0)
hold(CARRY_GRIP, CARRY_HAFT, left_hand=Vector((0.04, 0.36, 0.88)), l_pole=(-0.6, 0.3, -0.4))
P.render(b, "worker")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "worker_walk", 8, walk_pose)
P.render_anim(b, "worker_work", 12, work_pose)
P.render_anim(b, "worker_death", 9, death_pose)
print("DONE")
