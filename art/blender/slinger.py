"""Goblin Slinger: a scrawny, sneering goblin skirmisher. A team-colour hood and ragged cape, a
leather jerkin studded with bone, a pouch of jagged stones at its hip, bare clawed feet, and a
leather sling it whirls over its head.

Renders the standing sprite plus two animations:
  slinger_walk    8 frames: a quick crouched trot, the sling swinging loose in its hand.
  slinger_attack  6 frames: the sling whirls round overhead and the stone is let fly (t = HIT).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/slinger.py [-- --still]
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
b = C.Builder("slinger")
HIP_Z, KNEE_Z = 0.42, 0.22
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.55


def thigh(y):
    b.rod(m.hide, (0.0, y, HIP_Z), (0.03, y, KNEE_Z), 0.05, verts=10)


def shin(y):
    b.rod(m.hide, (0.03, y, KNEE_Z), (0.0, y, 0.05), 0.04, verts=10)
    b.blob(m.hide_dark, (0.06, y, 0.035), (0.1, 0.05, 0.035))
    b.cone(m.tooth, (0.15, y, 0.03), (0.2, y, 0.02), 0.012, verts=4)


hips, knees = P.leg_rig(b, body, 0.1, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.0, 0.17, 0.8)), P.R: Vector((0.0, -0.17, 0.8))}


def build_body(lean=0.0, grin=0.3):
    with b.rebuild("body"), b.under(body):
        b.blob(m.leather, (0.0, 0.0, 0.66), (0.15, 0.17, 0.2))             # jerkin
        b.blob(m.hide, (0.0, 0.0, 0.47), (0.13, 0.15, 0.08))               # bare midriff
        b.blob(m.rag, (0.0, 0.0, 0.43), (0.15, 0.16, 0.06))                # belt of rags
        for k in range(4):                                                  # bone studs on the jerkin
            b.blob(m.bone, (0.14, (k - 1.5) * 0.07, 0.7), (0.025, 0.025, 0.025))
        b.blob(m.leather, (0.04, -0.17, 0.42), (0.07, 0.05, 0.07))          # stone pouch
        b.blob(m.bone_dark, (0.06, -0.19, 0.48), (0.035, 0.03, 0.025))
        # Ragged team cape over the shoulders, hanging down behind.
        b.blob(m.team, (-0.06, 0.0, 0.84), (0.1, 0.19, 0.05))
        for k in range(5):
            y = (k - 2) * 0.08
            b.box(m.team, (-0.14, y, 0.62 - 0.03 * (k % 2)), (0.025, 0.08, 0.34 - 0.06 * (k % 2)), bevel=0.01)
        A.goblin_head(b, m, (0.06 + 0.06 * lean, 0.0, 0.98 - 0.03 * lean), scale=0.9, grin=grin, hood=True)


def sling(hand, spin, loaded=True):
    """The sling hanging from the right hand, its pouch at angle `spin` round the hand."""
    with b.rebuild("sling"), b.under(body):
        hand = Vector(hand)
        pouch = hand + Vector((0.32 * math.cos(spin), -0.08, 0.32 * math.sin(spin)))
        b.rod(m.leather, hand, pouch, 0.008, verts=5)
        b.blob(m.leather, pouch, (0.04, 0.03, 0.03))
        if loaded:
            b.blob(m.bone_dark, pouch, (0.032, 0.032, 0.032))


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            elbow = P.ik(SHOULDER[s], hand, 0.21, 0.21, (-0.4, 0.5 * s, -0.4))
            b.rod(m.hide, SHOULDER[s], elbow, 0.04, verts=10)
            b.rod(m.hide, elbow, hand, 0.036, verts=10)
            b.blob(m.hide_dark, hand, (0.045, 0.04, 0.04))


def stand_pose():
    P.stand(body, hips, knees)
    body.rotation_euler = (0, 0.1, 0)
    build_body(lean=0.2)
    hand = (0.12, -0.24, 0.55)
    arms((0.14, 0.22, 0.52), hand)
    sling(hand, -1.4)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.rotation_euler = (0.04 * math.sin(a), 0.22, 0.08 * math.sin(a))
    build_body(lean=0.4)
    sw = math.sin(a)
    hand = (0.08 - 0.1 * sw, -0.24, 0.52)
    arms((0.08 + 0.12 * sw, 0.22, 0.52), hand)
    sling(hand, -1.6 + 0.4 * sw)


def attack_pose(t):
    """Whirl overhead (two turns), then the throw toward +X at HIT, the stone gone after."""
    P.stand(body, hips, knees)
    lean, raise_, grin = P.keyframes([
        (0.0, 0.1, 0.0, 0.3),
        (0.25, -0.1, 1.0, 0.6),
        (HIT, 0.35, 0.6, 1.0),
        (0.8, 0.2, 0.2, 0.6),
        (1.0, 0.1, 0.0, 0.3),
    ], t)
    body.rotation_euler = (0, lean, 0)
    hand = Vector((0.1 + 0.3 * max(0.0, t - 0.4) * 2, -0.16, 0.62 + 0.5 * raise_))
    spin = -1.6 + t * 4.0 * math.pi if t < HIT else 0.3
    build_body(lean=lean, grin=grin)
    arms((0.22, 0.22, 0.62), hand)
    sling(hand, spin, loaded=t < HIT)


stand_pose()
P.render(b, "slinger")
if "--still" in sys.argv:
    sys.exit(0)
print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.render_anim(b, "slinger_walk", 8, walk_pose)
P.render_anim(b, "slinger_attack", 6, attack_pose)
print("DONE")
