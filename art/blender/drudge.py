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


def thigh(y):
    b.rod(m.hide, (0.0, y, HIP_Z), (0.02, y, KNEE_Z), 0.055, verts=10)


def shin(y):
    b.rod(m.hide, (0.02, y, KNEE_Z), (0.0, y, 0.05), 0.045, verts=10)
    b.blob(m.hide_dark, (0.06, y, 0.035), (0.1, 0.055, 0.04))  # long bare foot


hips, knees = P.leg_rig(b, body, 0.1, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.05, 0.19, 0.72)), P.R: Vector((0.05, -0.19, 0.72))}


def build_body(lean=0.0, grin=0.0):
    with b.rebuild("body"), b.under(body):
        b.blob(m.hide, (0.03, 0.0, 0.5), (0.2, 0.2, 0.2))                  # pot belly
        b.blob(m.hide, (0.0, 0.0, 0.68), (0.17, 0.2, 0.14))                # hunched chest
        b.blob(m.team, (0.0, 0.0, 0.4), (0.19, 0.19, 0.08))                # loincloth band
        b.box(m.team, (0.17, 0.0, 0.3), (0.04, 0.16, 0.18), bevel=0.02)   # its front flap
        b.blob(m.team, (-0.02, 0.0, 0.76), (0.18, 0.23, 0.07))             # rag shoulder wrap
        b.ring(m.iron, (0.06, 0.0, 0.82), 0.1, 0.025, axis="Z")            # iron collar
        for k in range(3):                                                  # a broken chain hanging off it
            b.ring(m.rust, (0.16, -0.02, 0.76 - 0.06 * k), 0.025, 0.008, axis="X" if k % 2 else "Y")
        b.blob(m.rag, (-0.19, 0.0, 0.66), (0.12, 0.15, 0.16))              # sack on its back
        b.rod(m.leather, (0.1, 0.17, 0.78), (-0.15, -0.12, 0.55), 0.015, verts=6)
        A.goblin_head(b, m, (0.2 + 0.08 * lean, 0.0, 0.88 - 0.04 * lean), scale=0.95, grin=grin)


def loose_pick(hand, d):
    """The pick once it's out of its hand."""
    with b.rebuild("pick"), b.under(b.ground):
        top = hand + d * 0.42
        b.rod(m.wood, hand - d * 0.1, top, 0.018, verts=6)
        fwd = Vector((0, 0, 1)).cross(d)
        fwd = fwd.normalized() if fwd.length > 0.1 else Vector((1, 0, 0))
        b.cone(m.rust, top, top + fwd * 0.22, 0.035, verts=6)
        b.cone(m.rust, top, top - fwd * 0.12, 0.03, verts=6)


def pick(hand, angle):
    """The pick in the right hand: the haft along `angle` (radians from straight up, toward +X)."""
    with b.rebuild("pick"), b.under(body):
        hand = Vector(hand)
        d = Vector((math.sin(angle), 0.0, math.cos(angle)))
        top = hand + d * 0.42
        b.rod(m.wood, hand - d * 0.1, top, 0.018, verts=6)
        fwd = Vector((math.cos(angle), 0.0, -math.sin(angle)))
        b.cone(m.rust, top, top + fwd * 0.22, 0.035, verts=6)
        b.cone(m.rust, top, top - fwd * 0.12, 0.03, verts=6)


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            elbow = P.ik(SHOULDER[s], hand, 0.2, 0.2, (-0.4, 0.5 * s, -0.5))
            b.rod(m.hide, SHOULDER[s], elbow, 0.045, verts=10)
            b.rod(m.hide, elbow, hand, 0.04, verts=10)
            b.blob(m.hide_dark, hand, (0.055, 0.05, 0.05))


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
    build_body(lean=0.6)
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
P.render_anim(b, "drudge_work", 8, work_pose)
P.render_anim(b, "drudge_death", 9, death_pose)
print("DONE")
