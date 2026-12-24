"""Swordsman: a knight in steel plate over mail, a team surcoat, a great helm with a team plume,
a team heater shield with a gold boss, and a longsword raised ready.

Renders the standing sprite plus three animations:
  swordsman_walk    8 frames: the walk cycle (legs hinged at hip and knee)
  swordsman_attack  12 frames: from guard he winds up, sword cocked back over his right shoulder
                    and body turned away, whips it out to his right and cuts across his front
                    (landing at t = HIT), follows through past his left side, and comes back
                    up to guard. A wide flat arc reads best from the high camera.
  swordsman_death   9 frames: he reels back a step, totters as his knees go, and crashes flat on
                    his back in full plate (t = 0.6); his legs bounce, his sword is flung clear.

With --upgraded (the Armory's Tower Shield) the heater shield becomes a tall rectangular tower
shield with a gold rim and a gold star, and his pauldrons are gilded, so the upgrade shows as
a flash of gold; the sheets are named swordsman_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/swordsman.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "swordsman_up" if UPGRADED else "swordsman"
C.reset_scene()
m = P.Mats()
# Tower Shield's gilding: a deeper, more saturated gold than the shared one, with a faint glow
# so it still reads as gold on the shadowed side at sprite size.
trim = C.material("tower_gold", (1.0, 0.52, 0.0), metal=0.7, rough=0.2, emit=0.45)
b = C.Builder("swordsman")
HIP_Z, KNEE_Z = 0.90, 0.56
body = b.pivot("body", (0.0, 0.0, 0.0))


def thigh(y):
    b.box(m.dark_steel, (-0.01, y, 0.73), (0.22, 0.18, 0.34), bevel=0.07)    # mail


def shin(y):
    b.blob(m.steel, (0.09, y, 0.57), (0.08, 0.08, 0.08))                      # knee cop
    b.box(m.steel, (0.0, y, 0.37), (0.20, 0.17, 0.38), bevel=0.06)           # greave
    b.box(m.steel, (0.06, y, 0.09), (0.34, 0.17, 0.18), bevel=0.05)          # sabaton


hips, knees = P.leg_rig(b, body, 0.17, HIP_Z, KNEE_Z, thigh, shin)

with b.under(body):
    # Team surcoat: a skirt below the belt and a panel over the breastplate, with a gold emblem.
    b.box(m.team, (0.0, 0.0, 0.80), (0.38, 0.50, 0.34), bevel=0.04)
    b.box(m.leather, (0.0, 0.0, 0.98), (0.40, 0.52, 0.08), bevel=0.02)
    b.box(m.steel, (0.0, 0.0, 1.22), (0.40, 0.58, 0.46), bevel=0.14)
    b.box(m.team, (0.03, 0.0, 1.18), (0.40, 0.44, 0.38), bevel=0.08)
    b.box(m.gold, (0.235, 0.0, 1.22), (0.02, 0.09, 0.09), bevel=0.0, rot=(0.785, 0, 0))

    # Layered steel pauldrons sloping down and out (gilded when upgraded).
    for s in (P.L, P.R):
        for i in range(3):
            b.box(trim if UPGRADED else m.steel, (-0.01, (0.30 + 0.035 * i) * s, 1.45 - 0.06 * i), (0.34 - 0.03 * i, 0.20, 0.07),
                  bevel=0.03, rot=(-(0.45 + 0.1 * i) * s, 0, 0))

    # Great helm with a dark eye slit and a team plume sweeping back over the top.
    b.rod(m.steel, (0.02, 0.0, 1.50), (0.02, 0.0, 1.76), 0.15, bevel=0.03)
    b.blob(m.steel, (0.02, 0.0, 1.76), (0.15, 0.15, 0.06))
    b.box(m.black, (0.165, 0.0, 1.66), (0.02, 0.20, 0.03), bevel=0.0)
    b.box(m.steel, (0.17, 0.0, 1.59), (0.015, 0.025, 0.12), bevel=0.0)     # nasal ridge
    for i in range(16):
        t = i / 15.0
        b.blob(m.team, (0.08 - 0.36 * t, 0.0, 1.84 - 0.14 * t * t), (0.065, 0.045 - 0.012 * t, 0.065 - 0.02 * t))

    turn = 0.35
    n = Vector((0.94, 0.34, 0.0))
    if UPGRADED:
        # Tower shield: a tall slightly curved rectangle from shin to shoulder, steel rim,
        # team face, a gold ringed star.
        c = Vector((0.40, 0.37, 1.02))
        side = Vector((-0.34, 0.94, 0.0))
        for k in (-1, 0, 1):  # three slats, the outer ones bent back a little: a curved face
            o = c + side * (0.19 * k) - n * (0.035 * abs(k))
            b.box(trim, o - n * 0.02, (0.04, 0.215, 0.92), bevel=0.02, rot=(0, 0, turn - 0.3 * k))
            b.box(m.paint, o + n * 0.006, (0.04, 0.17, 0.85), bevel=0.015, rot=(0, 0, turn - 0.3 * k))
        # The Warden's star: a gold ring with eight even points radiating through it round a
        # raised boss, set a little above the middle of the shield.
        up = Vector((0, 0, 1))
        across = side.normalized()
        star = c + n * 0.04 + up * 0.16
        for k in range(8):
            d = across * math.cos(k * math.pi / 4 + math.pi / 8) + up * math.sin(k * math.pi / 4 + math.pi / 8)
            b.rod(trim, star + d * 0.05, star + d * 0.2, 0.024, verts=6)
        ring = [star + (across * math.cos(j * math.tau / 16) + up * math.sin(j * math.tau / 16)) * 0.12 for j in range(17)]
        for p0, p1 in zip(ring, ring[1:]):
            b.rod(trim, p0, p1, 0.02, verts=6)
        b.blob(trim, star + n * 0.01, (0.05, 0.065, 0.065))
    else:
        # Heater shield on the left arm, angled forward and out.
        c = Vector((0.38, 0.36, 1.12))
        b.box(m.steel, c - n * 0.015, (0.04, 0.44, 0.50), bevel=0.02, rot=(0, 0, turn))
        b.box(m.steel, c - n * 0.015 + Vector((0, 0, -0.23)), (0.04, 0.31, 0.31), bevel=0.02, rot=(0.785, 0, turn))
        b.box(m.paint, c, (0.05, 0.40, 0.46), bevel=0.02, rot=(0, 0, turn))
        b.box(m.paint, c + Vector((0, 0, -0.23)), (0.05, 0.28, 0.28), bevel=0.02, rot=(0.785, 0, turn))
        b.blob(m.gold, c + n * 0.04 + Vector((0, 0, 0.02)), (0.04, 0.07, 0.07))  # boss
    P.limb(b, m.dark_steel, m.steel, (0.0, 0.31, 1.36), (0.14, 0.42, 1.10), (0.30, 0.33, 1.14),
           r_up=0.08, r_fore=0.075, joint=m.steel)

# --- Sword arm: rebuilt for every pose -------------------------------------------------

SHOULDER = Vector((0.0, -0.31, 1.36))
READY_HAND, READY_DIR = Vector((0.34, -0.30, 1.10)), Vector((0.55, -0.05, 0.83))


def sword(hand, blade):
    blade = Vector(blade).normalized()
    side = blade.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else Vector((0, 1, 0))
    b.blob(m.gold, hand - blade * 0.13, (0.04, 0.04, 0.04))                # pommel
    b.rod(m.leather, hand - blade * 0.11, hand + blade * 0.05, 0.022)       # grip
    guard = hand + blade * 0.07
    b.rod(m.gold, guard - side * 0.12, guard + side * 0.12, 0.02)           # crossguard
    b.rod(m.steel, hand + blade * 0.08, hand + blade * 0.80, 0.035, verts=4)  # blade
    b.cone(m.steel, hand + blade * 0.80, hand + blade * 0.92, 0.035, verts=4)


def sword_arm(hand, blade, dropped=None):
    """His right arm, the hand at `hand`, the sword in it pointing along `blade`. With dropped
    (where the grip is now, in the unit's space) the sword is out of his hand and on its own."""
    with b.rebuild("sword"):
        if dropped is not None:
            sword(dropped, blade)
        with b.under(body):
            if dropped is None:
                sword(hand, blade)
            arm(hand)


def arm(hand):
    elbow = P.ik(SHOULDER, hand, 0.31, 0.29, (-0.2, -1.0, -0.6))
    P.limb(b, m.dark_steel, m.steel, SHOULDER, elbow, hand, r_up=0.08, r_fore=0.075, joint=m.steel)
    b.box(m.steel, hand, (0.12, 0.11, 0.10), bevel=0.03)                   # gauntlet


# Attack keyframes: (t, sword hand, blade direction, body turn, forward lean).
# A positive turn brings the right (sword) shoulder forward.
HIT = 5 / 12  # the frame the blade connects (unit_types.gd attack_hit)
ATTACK = [
    (0.00, READY_HAND, READY_DIR, 0.0, 0.0),                                         # on guard
    (0.25, Vector((-0.08, -0.40, 1.55)), Vector((-0.70, -0.45, 0.55)), -0.50, -0.06),  # cocked back
    (1 / 3, Vector((0.28, -0.44, 1.36)), Vector((0.25, -0.95, 0.12)), -0.15, 0.04),    # out to the right
    (HIT, Vector((0.55, -0.06, 1.12)), Vector((0.95, 0.15, -0.20)), 0.35, 0.14),      # cuts across the front
    (0.50, Vector((0.42, 0.16, 0.98)), Vector((0.45, 0.85, -0.30)), 0.50, 0.12),
    (0.60, Vector((0.28, 0.26, 0.90)), Vector((-0.05, 0.95, -0.30)), 0.55, 0.10),     # past the left side
    (0.80, Vector((0.30, -0.20, 0.98)), Vector((0.85, -0.20, 0.30)), 0.15, 0.03),     # recover
    (1.00, READY_HAND, READY_DIR, 0.0, 0.0),                                         # back on guard
]


def attack_pose(t):
    P.stand(body, hips, knees)
    hand, blade, turn, lean = P.keyframes(ATTACK, t)
    body.rotation_euler = (0, lean, turn)
    sword_arm(hand, blade)


def death_pose(t, facing=0):
    """He falls backwards, twisting as he goes so that he always ends up lying across the picture:
    a man on his back with his head away from the camera, seen from this high up, looks like one
    standing."""
    P.stand(body, hips, knees)
    x, z, pitch, l_hip, l_knee, r_hip, r_knee = P.keyframes([   # x, z: where his hips are
        (0.0, 0.00, 0.90, -0.12, 0.00, 0.05, 0.00, 0.05),    # struck
        (0.1, -0.06, 0.88, -0.24, 0.35, 0.20, -0.25, 0.30),  # a step back to save himself
        (0.2, -0.13, 0.86, -0.26, -0.15, 0.45, 0.30, 0.45),  # and another
        (0.3, -0.18, 0.80, -0.42, -0.35, 0.75, -0.10, 0.70),  # the knees go
        (0.4, -0.20, 0.68, -0.78, -0.50, 0.90, -0.30, 0.85),
        (0.5, -0.14, 0.42, -1.22, -0.75, 0.90, -0.50, 0.80),
        (0.6, -0.04, 0.21, -1.57, -0.95, 0.60, -0.60, 0.45),  # flat on his back, legs flying up
        (0.7, -0.04, 0.26, -1.48, -0.35, 0.25, -0.12, 0.25),  # he bounces
        (0.8, -0.04, 0.21, -1.56, -0.22, 0.45, 0.02, 0.06),
        (1.0, -0.04, 0.21, -1.56, -0.22, 0.45, 0.02, 0.06),
    ], t)
    step = math.tau / C.DIRECTIONS
    lie = facing                                         # his head goes the opposite way to his facing
    if 0 < facing < C.DIRECTIONS // 2:                   # facing us: turn him to the nearer side
        lie = min(facing, 1) if facing <= C.DIRECTIONS // 4 else max(facing, C.DIRECTIONS // 2 - 1)
    twist = min(max((t - 0.1) / 0.45, 0.0), 1.0)
    yaw = (facing - lie) * step * twist * twist * (3 - 2 * twist)
    cy, sy = math.cos(yaw), math.sin(yaw)

    def turned(v):
        return Vector((v[0] * cy - v[1] * sy, v[0] * sy + v[1] * cy, v[2]))

    body.rotation_euler = (0, pitch, yaw)
    # Put his hips at (x, z) whatever the pitch: undo where the turn about his feet would take them.
    body.location = turned((x - HIP_Z * math.sin(pitch), 0.0, z - HIP_Z * math.cos(pitch)))
    for s, hip, knee in ((P.L, l_hip, l_knee), (P.R, r_hip, r_knee)):
        hips[s].rotation_euler = (0.06 * s * twist, hip, 0)
        knees[s].rotation_euler = (0, knee, 0)
    hand, grip, blade = P.keyframes([                    # the hand is his; the sword goes its own way
        (0.0, Vector((0.32, -0.36, 1.16)), Vector((0.32, -0.36, 1.18)), Vector((0.45, -0.15, 0.85))),
        (0.1, Vector((0.22, -0.55, 1.34)), Vector((0.05, -0.58, 1.38)), Vector((0.20, -0.45, 0.85))),
        (0.2, Vector((0.20, -0.66, 1.45)), Vector((-0.10, -0.72, 1.50)), Vector((-0.10, -0.60, 0.75))),
        (0.3, Vector((0.18, -0.66, 1.55)), Vector((-0.28, -0.86, 1.55)), Vector((-0.50, -0.70, 0.45))),
        (0.4, Vector((0.16, -0.70, 1.55)), Vector((-0.36, -0.90, 1.20)), Vector((-0.70, -0.70, 0.05))),
        (0.5, Vector((0.10, -0.74, 1.50)), Vector((-0.38, -0.94, 0.72)), Vector((-0.25, -0.95, -0.15))),
        (0.6, Vector((0.02, -0.78, 1.45)), Vector((-0.36, -0.96, 0.24)), Vector((0.45, -0.85, -0.12))),
        (0.7, Vector((0.10, -0.80, 1.42)), Vector((-0.34, -0.97, 0.10)), Vector((0.85, -0.45, 0.06))),
        (0.8, Vector((-0.08, -0.82, 1.40)), Vector((-0.33, -0.97, 0.03)), Vector((0.95, -0.20, 0.00))),
        (1.0, Vector((-0.08, -0.82, 1.40)), Vector((-0.33, -0.97, 0.03)), Vector((0.95, -0.20, 0.00))),
    ], t)
    if t < 0.05:
        sword_arm(hand, blade)
    else:
        sword_arm(hand, turned(blade), dropped=turned(grip))


death_pose.per_facing = True


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    sword_arm(READY_HAND, READY_DIR)


print("WALK_STRIDE", P.walk_stride(HIP_Z))
attack_pose(0.0)
P.render(b, NAME)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 12, attack_pose)
P.render_anim(b, NAME + "_death", 9, death_pose, span=0.9)
print("DONE")
