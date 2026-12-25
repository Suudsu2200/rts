"""Mage: an old wizard who never touches the ground. A deep indigo robe trimmed in silver with
glowing runes at the hem, a team-coloured mantle and hat band, a tall bent pointed hat with a
wide brim, a long white beard, and a gnarled staff whose forked head cradles a floating violet
crystal with sparks orbiting it.

He floats: the robe ends in trailing points above the ground (the game draws his shadow and a
faint glow under him and bobs him gently), so he glides where the others walk.

Renders the standing sprite plus three animations:
  mage_walk    8 frames: the glide. He leans into it, the hem streams back and ripples, the
               sleeves trail, the sparks circle the crystal.
  mage_attack  6 frames: he thrusts the staff at the foe and the crystal flares as the orb leaves
               (at t = 0.4), then draws it back to the standing pose.
  mage_cast    8 frames: Starfall. Both hands raise the staff high, the crystal blazes, then he
               sweeps it down toward the target as the stars fall.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/mage.py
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
# Blender colours are linear: these read as deep indigo, silver and a bright violet.
robe_mat = C.material("robe", (0.03, 0.018, 0.10), metal=0.0, rough=0.8)
robe_dark = C.material("robe_dark", (0.018, 0.01, 0.06), metal=0.0, rough=0.85)
silver = C.material("silver", (0.72, 0.75, 0.85), metal=1.0, rough=0.3)
beard = C.material("beard", (0.78, 0.78, 0.8), metal=0.0, rough=0.7)
gnarl = C.material("gnarl", (0.09, 0.05, 0.03), metal=0.0, rough=0.8)
rune = C.material("rune", (0.2, 0.45, 1.0), rough=0.3, emit=1.1)
arcane = C.material("arcane", (0.28, 0.06, 1.0), rough=0.15, emit=1.1)
core = C.material("core", (0.7, 0.6, 1.0), rough=0.1, emit=1.4)

b = C.Builder("mage")
body = b.pivot("body", (0.0, 0.0, 0.0))
robe = b.pivot("robe", (0.0, 0.0, 1.0), parent=body)   # the skirt streams back from the waist
hat = b.pivot("hat", (0.0, 0.0, 1.62), parent=body)    # the hat tip flops as he glides

HEM_Z = 0.2  # the robe ends this far above the ground: he floats

# --- Robe, floating: flared skirt ending in trailing points, silver hem, glowing runes ----
with b.under(robe):
    b.cone(robe_mat, (0.0, 0.0, HEM_Z), (0.0, 0.0, 1.03), 0.29, verts=32, radius2=0.165, smooth=True)
    b.ring(silver, (0.0, 0.0, HEM_Z + 0.02), 0.285, 0.018, axis="Z")
    for k in range(7):  # ragged trailing points under the hem
        a = k / 7 * math.tau + 0.3
        at = Vector((math.cos(a) * 0.21, math.sin(a) * 0.21, HEM_Z + 0.03))
        b.cone(robe_dark, at, at + Vector((-0.02, 0.0, -0.13 - 0.04 * (k % 2))), 0.07, verts=8)
    for k in range(9):  # runes glowing just above the hem
        a = k / 9 * math.tau
        r = 0.283
        b.blob(rune, (math.cos(a) * r, math.sin(a) * r, HEM_Z + 0.09), (0.018, 0.018, 0.03))
    # Front panel: a silver-edged opening down the robe.
    b.box(silver, (0.215, 0.0, 0.62), (0.02, 0.05, 0.78), bevel=0.005, rot=(0, -0.13, 0))

with b.under(body):
    b.ring(silver, (0.0, 0.0, 1.0), 0.17, 0.02, axis="Z")
    b.blob(robe_mat, (0.0, 0.0, 1.2), (0.15, 0.19, 0.22))                       # chest
    # Team mantle over the shoulders and a team sash hanging at the front.
    b.blob(m.team, (-0.01, 0.0, 1.36), (0.17, 0.25, 0.08))
    b.box(m.team, (0.155, 0.06, 0.86), (0.03, 0.06, 0.34), bevel=0.01, rot=(0, -0.15, 0))
    b.box(m.team, (-0.18, 0.0, 1.05), (0.04, 0.34, 0.6), bevel=0.02, rot=(0, 0.12, 0))  # short cape

    # Head: face, bushy brows, a long white beard down the chest.
    b.blob(m.skin, (0.03, 0.0, 1.52), (0.09, 0.085, 0.1))
    b.blob(beard, (0.1, 0.0, 1.535), (0.025, 0.08, 0.018))                       # brows
    b.blob(beard, (0.08, 0.0, 1.43), (0.08, 0.09, 0.09))
    b.cone(beard, (0.1, 0.0, 1.42), (0.2, 0.0, 1.06), 0.075, verts=12)
    b.blob(beard, (-0.03, 0.0, 1.5), (0.08, 0.1, 0.09))                          # hair at the back

# Hat: wide floppy brim, a tall cone that bends back near the tip, team band, a silver star.
with b.under(hat):
    b.cone(robe_mat, (0.0, 0.0, 1.62), (0.0, 0.0, 1.66), 0.27, verts=32, radius2=0.2, smooth=True)
    b.cone(robe_mat, (0.0, 0.0, 1.64), (-0.03, 0.0, 1.98), 0.13, verts=24, radius2=0.075, smooth=True)
    b.cone(robe_mat, (-0.03, 0.0, 1.975), (-0.12, 0.0, 2.2), 0.078, verts=16, radius2=0.03, smooth=True)
    b.cone(robe_mat, (-0.12, 0.0, 2.195), (-0.24, 0.0, 2.24), 0.032, verts=12)
    b.ring(m.team, (0.0, 0.0, 1.69), 0.125, 0.028, axis="Z")
    b.blob(silver, (0.11, 0.0, 1.78), (0.015, 0.035, 0.035))
    b.blob(rune, (0.115, 0.0, 1.78), (0.012, 0.018, 0.018))

# --- Staff and arms: rebuilt for every pose -------------------------------------------------

STAFF_HAND = Vector((0.3, -0.27, 1.15))
STAFF_UP = Vector((0.1, 0.0, 1.86)).normalized()
R_SHOULDER = Vector((0.0, -0.21, 1.34))
L_SHOULDER = Vector((0.0, 0.21, 1.34))
REST_HAND = Vector((0.3, 0.2, 1.08))


def staff(hand, up, glow=1.0, spin=0.0):
    """The staff held at `hand` pointing `up`: a gnarled shaft, a forked head, the crystal
    floating in the fork (larger and brighter with glow) and three sparks orbiting it."""
    up = Vector(up).normalized()
    side = up.cross(Vector((0, 1, 0)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    foot, top = hand - up * 0.95, hand + up * 0.72
    b.rod(gnarl, foot, top, 0.024)
    for k in range(3):  # knots along the shaft
        b.blob(gnarl, foot.lerp(top, 0.25 + 0.3 * k), (0.035, 0.035, 0.035))
    width = Vector((0, 1, 0))
    for s in (-1, 1):  # the fork: two curling prongs around the crystal
        mid = top + up * 0.1 + width * 0.085 * s
        b.rod(gnarl, top, mid, 0.018)
        b.rod(gnarl, mid, top + up * 0.26 + width * 0.035 * s, 0.014)
    gem = top + up * 0.15
    b.blob(arcane, gem, (0.075 * glow, 0.075 * glow, 0.11 * glow))
    b.blob(core, gem + Vector((0.03, 0.0, 0.02)), (0.03 * glow, 0.03 * glow, 0.045 * glow))
    for k in range(3):
        a = spin * math.tau + k * math.tau / 3
        at = gem + side * math.cos(a) * 0.15 * glow ** 0.5 + width * math.sin(a) * 0.15 * glow ** 0.5 \
            + up * 0.04 * math.sin(2 * a)
        b.blob(rune, at, (0.014, 0.014, 0.014))
    return gem


def arm(shoulder, hand, pole, wisp=0.0):
    elbow = P.ik(shoulder, hand, 0.26, 0.27, pole)
    b.rod(robe_mat, shoulder, elbow, 0.065)
    b.blob(robe_mat, elbow, (0.068,) * 3)
    # Wide bell sleeve hanging from the forearm.
    b.cone(robe_mat, elbow, hand + (hand - elbow).normalized() * -0.02, 0.07, verts=16, radius2=0.11)
    b.blob(m.skin, hand, (0.042,) * 3)
    if wisp > 0.0:
        b.blob(arcane, hand + Vector((0.05, 0.0, 0.03)), (wisp,) * 3)


def pose_arms(staff_hand, staff_up, free_hand, glow=1.0, spin=0.0, wisp=0.025, both=False):
    with b.rebuild("arms"), b.under(body):
        gem = staff(staff_hand, staff_up, glow, spin)
        arm(R_SHOULDER, staff_hand, (-0.3, -1.0, -0.6))
        if both:  # second hand on the staff just below the first
            arm(L_SHOULDER, free_hand, (-0.3, 1.0, -0.6))
        else:
            arm(L_SHOULDER, free_hand, (0.1, 1.0, -0.5), wisp)
        return gem


def loose_staff(grip, up, right, left, glow, spin):
    """The staff let go, and both hands empty."""
    with b.rebuild("arms"):
        with b.under(b.ground):
            staff(grip, up, glow, spin)
        with b.under(body):
            arm(R_SHOULDER, right, (-0.3, -1.0, -0.6))
            arm(L_SHOULDER, left, (0.1, 1.0, -0.5))


def stand_pose():
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    robe.rotation_euler = (0, 0, 0)
    hat.rotation_euler = (0, 0, 0)


def glide_pose(t):
    """Gliding: lean forward, gentle bob, the hem streaming back and rippling side to side."""
    a = t * math.tau
    stand_pose()
    body.location = (0, 0, 0.025 * math.sin(a))
    body.rotation_euler = (0.03 * math.sin(a), 0.12, 0)
    robe.rotation_euler = (0.06 * math.sin(a + 0.8), -0.2 + 0.04 * math.cos(2 * a), 0)
    hat.rotation_euler = (0, -0.1 - 0.05 * math.sin(a + 1.2), 0)
    pose_arms(STAFF_HAND + Vector((0.06, 0.0, -0.02)), (0.45, 0.0, 1.8),
              REST_HAND + Vector((-0.12, 0.04, -0.02 + 0.02 * math.sin(a))), spin=t)


def attack_pose(t):
    """Thrust at t = 0.4 (the orb leaves), back to standing by t = 1."""
    stand_pose()
    push, glow, lean = P.keyframes([
        (0.0, 0.0, 1.0, 0.0),
        (0.25, -0.35, 1.25, -0.05),   # draw back, crystal brightening
        (0.4, 1.0, 1.9, 0.14),        # thrust: the crystal flares
        (0.6, 0.8, 1.3, 0.1),
        (1.0, 0.0, 1.0, 0.0),
    ], t)
    body.rotation_euler = (0, lean, 0)
    hand = STAFF_HAND + Vector((0.18 * push, 0.08 * max(push, 0.0), 0.06 * push))
    up = Vector((0.1 + 0.9 * max(push, 0.0), 0.0, 1.86 - 0.9 * max(push, 0.0)))
    free = REST_HAND + Vector((0.12 * max(push, 0.0), 0.0, 0.12 * max(push, 0.0)))
    pose_arms(hand, up, free, glow=glow, spin=t, wisp=0.025 + 0.03 * max(push, 0.0))


def cast_pose(t):
    """Starfall: raise the staff high in both hands as the crystal blazes, then sweep it down."""
    stand_pose()
    lift, glow, lean = P.keyframes([
        (0.0, 0.0, 1.0, 0.0),
        (0.35, 1.0, 2.2, -0.12),
        (0.6, 1.05, 2.6, -0.14),   # held high, blazing
        (0.8, -0.2, 1.8, 0.16),    # swept down toward the target
        (1.0, 0.0, 1.0, 0.0),
    ], t)
    body.location = (0, 0, 0.06 * max(lift, 0.0))
    body.rotation_euler = (0, lean, 0)
    robe.rotation_euler = (0, 0.08 * max(lift, 0.0), 0)
    hat.rotation_euler = (0, 0.05 * lift, 0)
    hand = STAFF_HAND.lerp(Vector((0.14, -0.08, 1.62)), max(lift, 0.0))
    if lift < 0:
        hand = STAFF_HAND + Vector((0.2 * -lift / 0.2, 0.0, 0.0))
    up = Vector((0.1, 0.0, 1.86)).lerp(Vector((0.02, 0.0, 1.9)), max(lift, 0.0))
    if lift < 0:
        up = Vector((0.1 + 4.0 * -lift, 0.0, 1.86 - 4.0 * -lift))
    free = hand + Vector((0.0, 0.14, -0.14)) if lift > 0.15 else REST_HAND + Vector((0.1, 0, 0.1))
    pose_arms(hand, up, free, glow=glow, spin=t * 2, both=lift > 0.15)


def death_pose(t, facing=0):
    """What held him up lets go: the crystal flares and gutters, he drops out of the air and over on his
    back, and his hat, which had not been told, comes down a moment later."""
    tip, gone, fling = P.drop(t)
    stand_pose()
    fall = P.keyframes([(0.0, 0.0), (0.12, 0.07), (0.3, -0.16), (1.0, -0.18)], t)[0]    # a jolt up, then the ground
    body.location = (0, 0, fall)
    body.rotation_euler = (0, 0.12 * gone * (1 - tip / 1.6), 0)
    billow = P.keyframes([(0.0, 0.0), (0.12, -0.15), (0.3, 0.25), (0.6, 0.55), (0.76, -0.1), (1.0, 0.0)], t)[0]
    robe.rotation_euler = (0, -billow, 0)
    off, roll = P.keyframes([(0.0, 0.0, 0.0), (0.12, 0.1, -0.2), (0.32, 0.34, 0.35), (0.55, 0.52, 0.9), (0.75, 0.3, 1.5), (0.84, 0.36, 1.25), (0.93, 0.28, 1.45), (1.0, 0.28, 1.45)], t)
    hat.location = (0.32 * min(t * 1.6, 1), 0.2 * min(t * 1.6, 1), 1.62 + off)
    hat.rotation_euler = (0.25 * roll, 0.3 * roll, 0)
    glow = P.keyframes([(0.0, 1.0), (0.12, 2.0), (0.4, 0.8), (0.7, 0.45), (1.0, 0.3)], t)[0]
    f = min(fling, 1.0)
    loose_staff(*P.let_go(t, facing, STAFF_HAND, STAFF_UP, 0.95, 0.95, down=0.56, stands=1.5, out=0.62, along=0.05, thick=0.05),
                STAFF_HAND.lerp(Vector((0.08, -0.58, 1.42)), f), REST_HAND.lerp(Vector((0.08, 0.56, 1.5)), f), glow, t * 2)
    P.topple(b, facing, tip, lift=0.2, slide=0.78)


death_pose.per_facing = True


stand_pose()
pose_arms(STAFF_HAND, STAFF_UP, REST_HAND)
P.render(b, "mage")
if "--still" in sys.argv:  # just the standing sprite, for checking the model
    sys.exit(0)
P.render_anim(b, "mage_walk", 8, glide_pose)
P.render_anim(b, "mage_attack", 6, attack_pose)
P.render_anim(b, "mage_cast", 8, cast_pose)
P.render_anim(b, "mage_death", 10, death_pose)
print("DONE")
