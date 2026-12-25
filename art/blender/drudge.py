"""Goblin Drudge: the Abyssal Horde's worker. A small, hunched, pot-bellied goblin in a team-colour
loincloth and rag shoulder wrap, an iron collar and a broken chain round its neck, a sack on its
back, and a crude rusted pick.

Renders the standing sprite plus two animations:
  drudge_walk  8 frames: a hunched scurry, the pick over its shoulder.
  drudge_work  8 frames, looping: the pick raised high and brought down in front (t = HIT).
               Played while it mines and fights.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/drudge.py [-- --still]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import abyssal as A  # noqa: E402

C.reset_scene()
m = A.Mats()
b = C.Builder("drudge")
HIP_Z, KNEE_Z = 0.36, 0.19
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.45


V = Vector
hide = C.material("drudge_hide", (0.27, 0.36, 0.1), rough=0.7)
hide_dark = C.material("drudge_hide_dark", (0.13, 0.18, 0.045), rough=0.8)
hide_hi = C.material("drudge_hide_hi", (0.4, 0.48, 0.17), rough=0.7)
sack = C.material("drudge_sack", (0.3, 0.19, 0.09), rough=0.95)
sack_patch = C.material("drudge_patch", (0.45, 0.32, 0.17), rough=0.95)
wrap = C.material("drudge_wrap", (0.5, 0.42, 0.28), rough=0.95)
iron = C.material("drudge_iron", (0.2, 0.19, 0.19), metal=0.8, rough=0.5)
ore = C.material("drudge_ore", (0.15, 0.55, 1.0), rough=0.25, emit=0.8)
inner = C.material("drudge_ear", (0.55, 0.3, 0.2), rough=0.8)


def thigh(y):
    P.strand(b, hide, [V((0.0, y, HIP_Z)), V((0.03, y, KNEE_Z))], [0.062, 0.05], tip=False)


def shin(y):
    P.strand(b, hide, [V((0.03, y, KNEE_Z)), V((0.0, y, 0.06))], [0.048, 0.036], tip=False)
    b.ring(iron, (0.004, y, 0.085), 0.045, 0.014, axis="Z")                 # shackled
    b.blob(hide_dark, (0.05, y, 0.032), (0.09, 0.052, 0.034))               # long bare feet
    for k in (-1, 0, 1):
        P.strand(b, hide_dark, [V((0.1, y + 0.03 * k, 0.03)), V((0.165, y + 0.048 * k, 0.016))], [0.024, 0.014])


hips, knees = P.leg_rig(b, body, 0.1, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.05, 0.19, 0.72)), P.R: Vector((0.05, -0.19, 0.72))}


def build_body(lean=0.0, grin=0.0, sway=0.0):
    with b.rebuild("body"), b.under(body):
        b.blob(hide, (0.045, 0.0, 0.47), (0.17, 0.18, 0.17))                # pot belly
        b.blob(hide_hi, (0.1, 0.0, 0.45), (0.13, 0.135, 0.13))
        b.blob(hide_dark, (0.225, 0.0, 0.43), (0.012, 0.014, 0.014))
        P.strand(b, hide, [V((-0.03, 0, 0.5)), V((-0.05, 0, 0.68)), V((0.05, 0, 0.78))], [0.14, 0.16, 0.12], tip=False)      # hunched back
        for k in range(4):
            b.blob(hide_dark, (-0.185 + 0.03 * k, 0.0, 0.6 + 0.06 * k), (0.026, 0.03, 0.026))
        for k in range(9):                                                  # what's left of its breeches
            a = k / 9 * math.tau
            c, s = math.cos(a), math.sin(a)
            P.strand(b, m.team, [V((0.02 + c * 0.13, s * 0.15, 0.4)), V((0.02 + c * 0.165, s * 0.18, 0.31)), V((0.03 + c * 0.175, s * 0.19, 0.2 + 0.045 * (k % 3)))], [0.05, 0.055])
        P.strand(b, m.leather, [V((0.02 + 0.165 * math.cos(a), 0.18 * math.sin(a), 0.395)) for a in [k / 12 * math.tau for k in range(13)]], [0.026] * 13, tip=False)
        for k in range(11):                                                 # a hood pushed back: a ragged cape, with holes in it
            a = 0.55 + k / 10 * (math.tau - 1.1)
            c, s = math.cos(a), math.sin(a)
            P.strand(b, m.team, [V((0.03 + c * 0.1, s * 0.12, 0.83)), V((0.0 + c * 0.2, s * 0.23, 0.75)), V((-0.02 + c * 0.25, s * 0.27, 0.58 + 0.05 * (k % 3)))], [0.05, 0.06, 0.04])
        P.strand(b, iron, [V((0.07 + 0.1 * math.cos(a), 0.115 * math.sin(a), 0.85)) for a in [k / 10 * math.tau for k in range(11)]], [0.024] * 11, tip=False)    # its collar, and what's left of the chain
        for k in range(4):
            z = 0.79 - 0.045 * k
            b.blob(iron, (0.185 + 0.006 * k + 0.02 * sway * k, 0.012 * (-1) ** k, z), (0.012, 0.022 if k % 2 else 0.012, 0.026))
        # The sack: more than it can carry, patched, and bits of ore out of the top of it.
        b.blob(sack, (-0.27, 0.02, 0.66), (0.15, 0.19, 0.2))
        b.blob(sack, (-0.23, 0.0, 0.83), (0.1, 0.12, 0.07))
        b.box(sack_patch, (-0.4, 0.05, 0.68), (0.03, 0.12, 0.12), bevel=0.01, rot=(0.2, 0.1, 0))
        b.box(sack_patch, (-0.3, -0.16, 0.6), (0.1, 0.03, 0.09), bevel=0.01, rot=(0, 0.3, 0.1))
        P.strand(b, m.leather, [V((-0.23 + 0.1 * math.cos(a), 0.12 * math.sin(a), 0.81)) for a in [k / 8 * math.tau for k in range(9)]], [0.014] * 9, tip=False)
        for x, y, h, a in ((-0.24, 0.04, 0.13, 0.3), (-0.19, -0.05, 0.1, -0.4), (-0.29, -0.03, 0.1, 0.9)):
            top = V((x + 0.05 * math.cos(a), y + 0.05 * math.sin(a), 0.86 + h))
            b.cone(ore, (x, y, 0.84), V((x, y, 0.84)).lerp(top, 0.65), 0.036, verts=6, radius2=0.032)
            b.cone(ore, V((x, y, 0.84)).lerp(top, 0.65), top, 0.032, verts=6)
        for s in (-1, 1):
            P.strand(b, m.leather, [V((-0.17, 0.12 * s, 0.82)), V((0.03, 0.17 * s, 0.86)), V((0.14, 0.13 * s, 0.7)), V((0.06, 0.19 * s, 0.52)), V((-0.15, 0.15 * s, 0.52))], [0.02] * 5, tip=False)
        head(V((0.2 + 0.08 * lean, 0.0, 0.93 - 0.04 * lean)), grin, sway)


def head(at, grin, sway):
    """Nearly all ears and nose, and it still manages to look hopeful."""
    b.blob(hide, at, (0.145, 0.135, 0.125))
    b.blob(hide, at + V((0.06, 0, -0.06)), (0.105, 0.115, 0.065))
    P.strand(b, hide_hi, [at + V((0.11, 0, 0.0)), at + V((0.2, 0, -0.01)), at + V((0.27, 0, -0.06))], [0.046, 0.042, 0.03], tip=False)
    P.strand(b, hide_dark, [at + V((0.115, 0.085, -0.075)), at + V((0.155, 0, -0.09 - 0.025 * grin)), at + V((0.115, -0.085, -0.075))], [0.014, 0.018 + 0.02 * grin, 0.014], tip=False)
    for s in (-1, 1):
        b.blob(m.eye, at + V((0.115, 0.063 * s, 0.03)), (0.03, 0.034, 0.034))
        b.blob(hide_dark, at + V((0.142, 0.06 * s, 0.028)), (0.01, 0.012, 0.016))
        P.strand(b, hide_dark, [at + V((0.13, 0.025 * s, 0.085)), at + V((0.105, 0.1 * s, 0.07))], [0.018, 0.014], tip=False)
        droop = -0.05 + 0.03 * sway * s
        P.strand(b, hide, [at + V((-0.02, 0.11 * s, 0.01)), at + V((-0.05, 0.23 * s, 0.045)), at + V((-0.09, 0.35 * s, 0.03 + droop)), at + V((-0.12, 0.45 * s, -0.02 + droop * 1.6))], [0.055, 0.058, 0.04])
        P.strand(b, inner, [at + V((0.008, 0.14 * s, 0.015)), at + V((-0.012, 0.23 * s, 0.05)), at + V((-0.055, 0.33 * s, 0.035 + droop))], [0.026, 0.032])
        b.cone(m.tooth, at + V((0.14, 0.045 * s, -0.09)), at + V((0.15, 0.048 * s, -0.045)), 0.011, verts=5)
    b.ring(m.eye if False else wrap, at + V((-0.095, 0.365, -0.01)), 0.022, 0.007, axis="X")
    for k in range(4):                                                       # four hairs, of which it's proud
        P.strand(b, hide_dark, [at + V((-0.01, 0.012 * (k - 1.5), 0.115)), at + V((-0.05, 0.03 * (k - 1.5), 0.19)), at + V((-0.11, 0.045 * (k - 1.5), 0.2))], [0.011, 0.008])


def haft(hand, d, fwd):
    """A pick somebody else threw away, mended with string."""
    top = hand + d * 0.42
    P.strand(b, m.wood, [hand - d * 0.12, hand + d * 0.1 + fwd * 0.01, top + d * 0.03], [0.022, 0.02, 0.022], tip=False)
    b.blob(wrap, top - d * 0.02, (0.036, 0.036, 0.036))
    P.strand(b, iron, [top - fwd * 0.01, top + fwd * 0.11 - d * 0.005, top + fwd * 0.23 - d * 0.06], [0.036, 0.03])
    P.strand(b, iron, [top, top - fwd * 0.08, top - fwd * 0.14 - d * 0.03], [0.034, 0.028, 0.02], tip=False)


def loose_pick(hand, d):
    """The pick once it's out of its hand."""
    with b.rebuild("pick"), b.under(b.ground):
        fwd = Vector((0, 0, 1)).cross(d)
        haft(hand, d, fwd.normalized() if fwd.length > 0.1 else Vector((1, 0, 0)))


def pick(hand, angle):
    """The pick in the right hand: the haft along `angle` (radians from straight up, toward +X)."""
    with b.rebuild("pick"), b.under(body):
        haft(Vector(hand), Vector((math.sin(angle), 0.0, math.cos(angle))), Vector((math.cos(angle), 0.0, -math.sin(angle))))


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            elbow = P.ik(SHOULDER[s], hand, 0.2, 0.2, (-0.4, 0.5 * s, -0.5))
            P.strand(b, hide, [SHOULDER[s], elbow, hand], [0.05, 0.036, 0.036], tip=False)
            if s > 0:                                                       # one of them's been bandaged
                for k in range(3):
                    b.blob(wrap, elbow.lerp(hand, 0.35 + 0.18 * k), (0.043, 0.043, 0.026))
            b.blob(hide_dark, hand, (0.05, 0.046, 0.046))
            d = (hand - elbow).normalized()
            for k in (-1, 0, 1):
                P.strand(b, hide_dark, [hand + V((0, 0.02 * k, 0)), hand + d * 0.06 + V((0.02, 0.028 * k, 0))], [0.02, 0.013])


def stand_pose():
    P.stand(body, hips, knees)
    body.rotation_euler = (0, 0.15, 0)
    build_body(lean=0.3)
    arms((0.18, 0.24, 0.45), (0.22, -0.22, 0.5))
    pick((0.22, -0.22, 0.5), 0.5)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.rotation_euler = (0.05 * math.sin(a), 0.3, 0.1 * math.sin(a))
    build_body(lean=0.6, sway=math.sin(a))
    sw = math.sin(a)
    arms((0.12 + 0.12 * sw, 0.25, 0.48), (0.0, -0.22, 0.85))
    pick((0.0, -0.22, 0.85), -1.9)   # over the shoulder, head behind


def work_pose(t):
    P.stand(body, hips, knees)
    ang, lean, grin = P.keyframes([
        (0.0, 0.3, 0.2, 0.0),
        (0.3, -1.1, -0.1, 0.6),     # raised up and back
        (HIT, 2.0, 0.45, 1.0),      # brought down in front
        (0.65, 1.8, 0.4, 0.5),
        (1.0, 0.3, 0.2, 0.0),
    ], t)
    body.rotation_euler = (0, lean, 0)
    up = max(0.0, -ang)
    hand = Vector((0.25 - 0.2 * up, -0.15, 0.55 + 0.35 * up))
    build_body(lean=lean, grin=grin)
    arms(hand + Vector((0, 0.12, 0)), hand)
    pick(hand, ang)


def death_pose(t, facing=0):
    """Bowled over: down on its back so hard its feet fly up, and then they flop too."""
    tip, gone, fling = P.drop(t)
    kick = P.keyframes([(0.0, 0.0), (0.5, 0.2), (0.62, 1.0), (0.74, 1.15), (0.86, 0.35), (0.94, 0.5), (1.0, 0.42)], t)[0]
    P.give(hips, knees, body, HIP_Z, gone * (1 - 0.7 * kick))
    for s in hips:
        hips[s].rotation_euler = (0.25 * s * kick, -1.25 * kick * (1.0 if s > 0 else 0.75), 0)
    body.rotation_euler = (0, 0.15 * (1 - fling), 0)
    build_body(lean=0.3 - 0.6 * min(fling, 1.0), grin=min(fling, 1.0))
    arms(Vector((0.18, 0.24, 0.45)).lerp(Vector((0.02, 0.44, 0.92)), fling), Vector((0.22, -0.22, 0.5)).lerp(Vector((0.02, -0.46, 0.84)), fling))
    loose_pick(*P.let_go(t, facing, (0.22, -0.22, 0.5), (0.48, 0.0, 0.88), 0.1, 0.42, down=0.3, out=0.42, along=0.25))
    P.topple(b, facing, tip, lift=0.2, slide=0.32)


death_pose.per_facing = True


stand_pose()
P.render(b, "drudge")
if "--still" in sys.argv:
    sys.exit(0)
print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.render_anim(b, "drudge_walk", 8, walk_pose)
P.render_anim(b, "drudge_work", 12, work_pose)
P.render_anim(b, "drudge_death", 9, death_pose)
print("DONE")
