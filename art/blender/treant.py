"""Treefolk: a walking oak, huge and top-heavy. Two short trunk legs ending in splayed root feet,
a great barrel of a body of dark furrowed bark leaning forward, moss heaped on its shoulders,
long arms of twisted branch ending in gnarled root-fists, a knotted head sunk between the
shoulders with two glowing teal eyes deep in hollows and a crooked mouth, and over it all a
canopy of team-coloured leaves with branches poking through.

Renders the standing sprite plus two animations:
  treant_walk    8 frames: a slow, heavy stomp; the body rolls from side to side, the arms
                 swing low, the canopy sways after.
  treant_attack  8 frames: it raises both fists high and clubs them down in front (the blow
                 lands at t = 0.55), splinters of bark and moss flying.

With --upgraded (the Elder Ancient's Ironbark) it is plated in silvery iron-grey bark over the
chest, shoulders and forearms, carved with glowing blue runes; the sheets are named treant_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/treant.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "treant_up" if UPGRADED else "treant"
C.reset_scene()
m = F.Mats()
b = C.Builder("treant")
HIP_Z = 0.62


def build(lean=0.25, roll=0.0, l_hand=None, r_hand=None, feet=(0.0, 0.0), sway=0.0, splinters=0.0):
    """The whole tree, rebuilt for each pose. lean tips it forward, roll sways it side to side;
    hands are where the fists are; feet are each foot's forward offset; sway swings the canopy."""
    with b.rebuild("all"):
        rot = Euler((roll, lean, 0.0)).to_quaternion()

        def at(x, y, z):  # a point on the body, leaned and rolled about the hips
            p = Vector((x, y, z - HIP_Z))
            p.rotate(rot)
            return p + Vector((0.0, 0.0, HIP_Z))

        # Legs: short trunks down to splayed root feet.
        for s, f in ((1, feet[0]), (-1, feet[1])):
            y = 0.27 * s
            hip = at(0.0, y, HIP_Z)
            foot = Vector((f, y * 1.1, 0.05 + 0.06 * max(0.0, math.sin(f * 6))))
            b.cone(m.bark, foot, hip, 0.2, verts=14, radius2=0.15, smooth=True)
            for k in range(5):
                a = (k - 2) * 0.55
                d = Vector((math.cos(a), math.sin(a) * 0.9 + 0.15 * s, 0))
                F.root(b, m.bark, F.curve(foot + Vector((0, 0, 0.05)), foot + d * 0.32 - Vector((0, 0, 0.05)), (0, 0, 0.06), n=2), 0.07, 0.02)
        # The trunk: a barrel of furrowed bark, a mossy hump over the shoulders.
        b.cone(m.bark, at(0.0, 0.0, HIP_Z - 0.05), at(0.02, 0.0, 1.55), 0.38, verts=16, radius2=0.45, smooth=True)
        for k in range(8):  # furrows of lighter bark running up it
            a = k / 8 * math.tau
            p0, p1 = at(math.cos(a) * 0.38, math.sin(a) * 0.38, 0.65), at(math.cos(a) * 0.45, math.sin(a) * 0.45, 1.5)
            b.rod(m.bark_light, p0, p1, 0.035, verts=6)
        b.blob(m.moss, at(-0.02, 0.0, 1.6), (0.48, 0.58, 0.22))
        b.blob(m.moss_light, at(0.05, 0.3, 1.66), (0.2, 0.2, 0.1))
        if UPGRADED:  # iron-grey bark plates with glowing runes over chest and shoulders
            b.blob(m.iron_bark, at(0.3, 0.0, 1.15), (0.18, 0.38, 0.32))
            for s in (-1, 1):
                b.blob(m.iron_bark, at(0.0, 0.5 * s, 1.58), (0.26, 0.2, 0.16))
            for k in range(3):
                b.box(m.rune, at(0.47, -0.12 + 0.12 * k, 1.12 + 0.06 * (k % 2)), (0.02, 0.03, 0.22), bevel=0.0, rot=(0, -lean, 0.3 * (k - 1)))
            b.box(m.rune, at(0.47, 0.0, 1.32), (0.02, 0.26, 0.03), bevel=0.0, rot=(0, -lean, 0))
        # Head: a knot of bark sunk between the shoulders, glowing eyes in hollows, a crooked mouth.
        hd = at(0.32, 0.0, 1.62)
        b.blob(m.bark, hd, (0.24, 0.26, 0.24))
        b.blob(m.bark_light, hd + Vector((0.18, 0.0, 0.1)), (0.08, 0.22, 0.05))  # heavy brow
        for s in (-1, 1):
            b.blob(m.bark_light.copy() if False else m.fur_dark, hd + Vector((0.19, 0.1 * s, 0.03)), (0.05, 0.06, 0.05))
            b.blob(m.glow, hd + Vector((0.21, 0.1 * s, 0.03)), (0.03, 0.035, 0.03))
        b.box(m.fur_dark, hd + Vector((0.22, 0.0, -0.1)), (0.04, 0.16, 0.03), bevel=0.0, rot=(0.2, 0, 0))
        # Arms of twisted branch, gnarled fists.
        l_hand = Vector(l_hand) if l_hand is not None else Vector((0.45, 0.7, 0.55))
        r_hand = Vector(r_hand) if r_hand is not None else Vector((0.45, -0.7, 0.55))
        for s, hand in ((1, l_hand), (-1, r_hand)):
            sh = at(0.02, 0.55 * s, 1.5)
            elbow = P.ik(sh, hand, 0.55, 0.55, (-0.5, 0.9 * s, -0.1))
            b.blob(m.bark, sh, (0.2, 0.2, 0.2))
            F.root(b, m.bark, [sh, elbow], 0.15, 0.12, verts=12)
            b.blob(m.bark, elbow, (0.12,) * 3)
            F.root(b, m.bark, F.curve(elbow, hand, (0, 0.05 * s, 0.03), n=2), 0.12, 0.1, verts=12)
            if UPGRADED:
                b.rod(m.iron_bark, elbow.lerp(hand, 0.2), elbow.lerp(hand, 0.75), 0.13, verts=12)
                b.blob(m.rune, elbow.lerp(hand, 0.5) + Vector((0, 0, 0.12)), (0.03, 0.03, 0.03))
            b.blob(m.bark, hand, (0.17, 0.16, 0.15))
            d = (hand - elbow).normalized()
            side = d.cross(Vector((0, 0, 1))).normalized()
            for k in (-1, 0, 1):  # knuckles of root
                F.root(b, m.bark, [hand + d * 0.08 + side * 0.08 * k, hand + d * 0.22 + side * 0.1 * k - Vector((0, 0, 0.05))], 0.05, 0.02)
            for k in range(2):  # a twig or two sprouting from the forearm
                p = elbow.lerp(hand, 0.3 + 0.3 * k)
                F.root(b, m.bark_light, [p, p + Vector((-0.05, 0.12 * s, 0.22))], 0.025, 0.01, verts=6)
                b.blob(m.leaf, p + Vector((-0.05, 0.12 * s, 0.25)), (0.06, 0.06, 0.04))
        # Canopy of team leaves on the head and shoulders, branches through it.
        cs = Vector((-0.05 + 0.05 * sway, 0.04 * sway, 0.0))
        F.leaf_cluster(b, m.leaf, at(-0.08, 0.0, 1.86) + cs * 0.8, 0.4, count=7, seed=9)
        F.leaf_cluster(b, m.team, at(-0.05, 0.0, 2.04) + cs, 0.38, count=10, seed=3)
        for s in (-1, 1):
            F.leaf_cluster(b, m.team if s > 0 else m.leaf, at(-0.08, 0.42 * s, 1.8) + cs * 0.6, 0.24, count=5, seed=5 + s)
        for k in range(4):
            a = k / 4 * math.tau + 0.5
            base = at(-0.05, 0.0, 1.7)
            tip = at(-0.05 + math.cos(a) * 0.55, math.sin(a) * 0.6, 2.25) + cs
            F.root(b, m.bark, F.curve(base, tip, (0, 0, 0.1), n=2), 0.06, 0.02, verts=8)
        for k in range(5):  # a few glowing spores in the leaves
            a = k * 2.3
            b.blob(m.glow, at(-0.05 + math.cos(a) * 0.35, math.sin(a) * 0.4, 2.0 + 0.15 * math.sin(a * 3)) + cs, (0.025,) * 3)
        if splinters > 0.0:  # splinters and moss flung up by the blow
            for k in range(8):
                a = k / 8 * math.tau
                p = Vector((1.05 + math.cos(a) * 0.3 * splinters, math.sin(a) * 0.3 * splinters, 0.1 + 0.25 * splinters * (1 + math.sin(a * 3)) / 2))
                b.box(m.bark_light if k % 2 else m.moss_light, p, (0.06, 0.03, 0.03), bevel=0.0, rot=(a, a * 2, a))


L_REST = Vector((0.45, 0.7, 0.55))
R_REST = Vector((0.45, -0.7, 0.55))


def stand_pose():
    build()


def walk_pose(t):
    a = t * math.tau
    swing = 0.22 * math.sin(a)
    build(lean=0.27 + 0.03 * math.sin(2 * a), roll=0.06 * math.sin(a),
          l_hand=L_REST + Vector((-swing, 0, 0.04 * math.cos(a))),
          r_hand=R_REST + Vector((swing, 0, -0.04 * math.cos(a))),
          feet=(0.25 * math.sin(a), -0.25 * math.sin(a)), sway=math.sin(a - 0.8))


def attack_pose(t):
    lift, lean, spl = P.keyframes([
        (0.0, 0.0, 0.25, 0.0),
        (0.35, 1.0, -0.1, 0.0),   # fists raised high
        (0.55, -1.0, 0.55, 0.3),  # clubbed down in front
        (0.75, -0.8, 0.5, 1.0),
        (1.0, 0.0, 0.25, 0.0),
    ], t)
    up, down = max(lift, 0.0), max(-lift, 0.0)
    hi, low = Vector((0.15, 0.0, 2.5)), Vector((1.1, 0.0, 0.15))
    l = L_REST.lerp(hi + Vector((0, 0.25, 0)), up).lerp(low + Vector((0, 0.22, 0)), down)
    r = R_REST.lerp(hi + Vector((0, -0.25, 0)), up).lerp(low + Vector((0, -0.22, 0)), down)
    build(lean=lean, l_hand=l, r_hand=r, sway=-lift, splinters=spl if t > 0.5 else 0.0)


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 8, attack_pose)
print("DONE")
