"""Treefolk: a walking tree, tall and slender. Long rooty legs ending in splayed root toes, a
thin, slightly crooked trunk of furrowed bark, a knot of a face where the trunk forks with two
glowing teal eyes, branch arms that fork at the ends into long clawed twig fingers, and a crown
that splits into branches with clumps of team-coloured leaves at the tips.

Renders the standing sprite plus three animations:
  treant_walk    8 frames: long creaking strides; the trunk sways, the arms swing, the crown
                 lags behind.
  treant_attack  10 frames: a two-fisted slam: it rears back with both arms over its crown, then
                 brings the whole tree down on them (frame 5) and drags them free.
  treant_death   10 frames: a shudder, a slow lean, and it topples like a felled oak (frame 7),
                 roots tearing out behind it.

With --upgraded (the Elder Ancient's Ironbark) iron-grey bark bands wrap the trunk and forearms,
carved with glowing blue runes; the sheets are named treant_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/treant.py [-- --upgraded] [-- --frame 256]
"""
import math
import os
import random
import sys

from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "treant_up" if UPGRADED else "treant"
C.reset_scene()
P.SPAN = 3.6      # room for its reach
m = F.Mats()
leafy = F.LeafTones()
b = C.Builder("treant")
whole = b.pivot("whole", (0.0, 0.0, 0.0))
HIP_Z = 0.8
L_REST = Vector((0.25, 0.52, 0.78))
R_REST = Vector((0.25, -0.52, 0.78))


def crown(tones, center, radii, seed, count=26, size=0.12, open_=0.0):
    """A bough's worth of real leaves, pointed ones, laid over a dark heart from the bottom up and hanging
    outward. open_ (0..1) flares them, as when the crown is thrown about."""
    rng = random.Random(seed)
    c = Vector(center)
    b.blob(tones[0], c, tuple(r * 0.8 for r in radii))
    n = int(count * 1.9)
    for k in range(n):
        h = -0.75 + 1.72 * (k + 0.5) / n
        a = k * 2.39996 + rng.uniform(-0.3, 0.3)
        q = math.sqrt(max(1.0 - h * h, 0.0))
        out = Vector((q * math.cos(a), q * math.sin(a), h))
        p = c + Vector((out.x * radii[0], out.y * radii[1], out.z * radii[2])) * (rng.uniform(0.78, 0.98) + 0.28 * open_)
        way = Vector((out.x, out.y, 0)).normalized() + Vector((rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), -0.6 * q + 1.1 * open_ + 0.1))
        long = size * rng.uniform(1.15, 1.75)
        mix = tones if k % 7 else leafy.green                 # the odd green one among the colour
        tone = mix[min(max(int((h + 0.75) / 1.72 * len(mix) + rng.uniform(-0.5, 0.5)), 1), len(mix) - 1)]
        F.blade(b, tone, p - way.normalized() * long * 0.3, way, long, long * 0.3 * rng.uniform(0.85, 1.15), face=out + Vector((0, 0, 0.4)), curl=0.16 + 0.3 * open_)


def claw_hand(hand, elbow, s):
    """Long twig fingers forking from the end of a branch arm, curling at the tips."""
    d = (hand - elbow).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-3 else Vector((0, 1, 0))
    up = side.cross(d).normalized()
    b.blob(m.bark, hand, (0.06, 0.06, 0.06))
    for k in range(4):
        spread = (k - 1.5) * 0.32
        tip_dir = (d + side * spread - up * 0.12).normalized()
        tip = hand + tip_dir * (0.3 if k in (1, 2) else 0.24)
        F.root(b, m.bark, F.curve(hand, tip, -up * 0.05, n=3), 0.034, 0.008, verts=6)
    # a short thumb twig the other way
    F.root(b, m.bark_light, [hand, hand + (d * 0.4 - up * 0.6 + side * 0.3 * s).normalized() * 0.14], 0.028, 0.008, verts=6)


def build(lean=0.12, roll=0.0, twist=0.0, l_hand=None, r_hand=None, feet=((0.0, 0.0), (0.0, 0.0)), sway=0.0):
    """The whole tree, rebuilt for each pose. lean tips it forward, roll sways it side to side,
    twist turns the trunk (positive: toward its left); hands are where the claws are; feet are
    each foot's (forward offset, lift); sway swings the crown."""
    whole.location, whole.rotation_euler = (0, 0, 0), (0, 0, 0)
    with b.rebuild("all"), b.under(whole):
        rot = Euler((roll, lean, twist)).to_quaternion()

        def at(x, y, z):  # a point on the body, leaned, rolled and twisted about the hips
            p = Vector((x, y, z - HIP_Z))
            p.rotate(rot)
            return p + Vector((0.0, 0.0, HIP_Z))

        # Legs: long and rooty, bending forward at the knee, splayed root toes.
        for s, (f, lift) in ((1, feet[0]), (-1, feet[1])):
            hip = Vector((0.0, 0.16 * s, HIP_Z))
            foot = Vector((f, 0.22 * s, 0.05 + lift))
            knee = hip.lerp(foot, 0.5) + Vector((0.1 + 0.42 * lift, 0.03 * s, 0.34 * lift))
            F.root(b, m.bark, [hip, knee, foot], 0.11, 0.07, verts=10)
            for k in range(4):
                a = (k - 1.5) * 0.6
                d = Vector((math.cos(a), math.sin(a) * 0.9 + 0.2 * s, 0))
                F.root(b, m.bark, F.curve(foot, foot + d * 0.26 - Vector((0, 0, 0.05)), (0, 0, 0.05), n=2), 0.045, 0.012, verts=6)
        b.blob(m.bark, Vector((0.0, 0.0, HIP_Z)), (0.17, 0.22, 0.13))
        # The trunk: thin, a little crooked, ridged with lighter bark.
        zs = (HIP_Z, 1.05, 1.32, 1.58, 1.82)
        xs = (0.0, 0.04, 0.0, 0.05, 0.03)
        F.root(b, m.bark, [at(x, 0.0, z) for x, z in zip(xs, zs)], 0.19, 0.11, verts=12)
        for k in range(4):
            a = k / 4 * math.tau + 0.4
            pts = []
            for i, (x, z) in enumerate(zip(xs, zs)):
                r = 0.19 - 0.08 * i / 4 + 0.006
                pts.append(at(x + math.cos(a) * r, math.sin(a) * r, z))
            F.root(b, m.bark_light, pts, 0.022, 0.012, verts=5)
        b.blob(m.moss, at(-0.12, 0.06, 1.18), (0.08, 0.12, 0.1))
        b.blob(m.moss_light, at(-0.1, -0.08, 1.45), (0.06, 0.08, 0.07))
        for z, s in ((1.12, 1), (1.38, -1)):  # a twig or two off the trunk, a leaf on each
            base = at(-0.06, 0.12 * s, z)
            tip = at(-0.2, 0.38 * s, z + 0.22)
            F.root(b, m.bark_light, [base, tip], 0.025, 0.008, verts=6)
            crown(leafy.green, tip, (0.06, 0.06, 0.045), seed=70 + s, count=7, size=0.1)
        if UPGRADED:  # iron-grey bark bands round the trunk, runes glowing on them
            for z, r in ((1.0, 0.2), (1.34, 0.18)):
                b.rod(m.iron_bark, at(0.03, 0.0, z - 0.06), at(0.03, 0.0, z + 0.06), r, verts=14)
                b.blob(m.rune, at(0.03 + r, 0.0, z), (0.02, 0.045, 0.03))
                for s in (-1, 1):
                    b.blob(m.rune, at(0.03 + r * 0.8, r * 0.6 * s, z), (0.02, 0.025, 0.02))
        # Head: a knot where the trunk forks, glowing eyes under a heavy brow, a crooked slit mouth.
        hd = at(0.13, 0.0, 1.7)
        b.blob(m.bark, hd, (0.12, 0.13, 0.16))
        b.blob(m.bark_light, hd + Vector((0.09, 0.0, 0.06)), (0.045, 0.12, 0.03))
        for s in (-1, 1):
            b.blob(m.fur_dark, hd + Vector((0.1, 0.055 * s, 0.01)), (0.035, 0.04, 0.035))
            b.blob(m.glow, hd + Vector((0.115, 0.055 * s, 0.01)), (0.022, 0.026, 0.022))
        b.box(m.fur_dark, hd + Vector((0.11, 0.0, -0.07)), (0.03, 0.09, 0.018), bevel=0.0, rot=(0.25, 0, 0))
        # Arms: branches out of the trunk, forking into claws.
        l_hand = Vector(l_hand) if l_hand is not None else L_REST
        r_hand = Vector(r_hand) if r_hand is not None else R_REST
        for s, hand in ((1, l_hand), (-1, r_hand)):
            sh = at(0.0, 0.17 * s, 1.52)
            elbow = P.ik(sh, hand, 0.55, 0.55, (-0.3, 1.0 * s, 0.2))
            b.blob(m.bark, sh, (0.09, 0.09, 0.09))
            F.root(b, m.bark, F.curve(sh, elbow, (0, 0.03 * s, 0.04), n=2), 0.085, 0.062, verts=10)
            b.blob(m.bark, elbow, (0.065,) * 3)
            F.root(b, m.bark, F.curve(elbow, hand, (0, 0.03 * s, 0.03), n=2), 0.062, 0.045, verts=10)
            if UPGRADED:
                b.rod(m.iron_bark, elbow.lerp(hand, 0.25), elbow.lerp(hand, 0.7), 0.072, verts=10)
                b.blob(m.rune, elbow.lerp(hand, 0.48) + Vector((0, 0, 0.07)), (0.022,) * 3)
            p = elbow.lerp(hand, 0.4)  # a leafy twig off the forearm
            F.root(b, m.bark_light, [p, p + Vector((-0.06, 0.1 * s, 0.18))], 0.02, 0.008, verts=5)
            crown(leafy.green, p + Vector((-0.06, 0.1 * s, 0.2)), (0.06, 0.06, 0.045), seed=60 + s, count=7, size=0.1)
            claw_hand(hand, elbow, s)
        # Crown: the trunk splits into branches, clumps of leaves at their tips.
        cs = Vector((-0.04 + 0.06 * sway, 0.05 * sway, -0.26 * min(abs(lean - 0.12), 1.0)))     # it closes up as it bends
        top = at(0.03, 0.0, 1.82)
        for k in range(5):
            a = k / 5 * math.tau + math.pi / 5  # no branch straight out front, over the face
            out = Vector((math.cos(a), math.sin(a), 0.0))
            tip = at(-0.05 + out.x * 0.46, out.y * 0.54, 2.1 + 0.08 * (k % 2)) + cs
            pts = F.curve(top, tip, (0, 0, 0.1), n=3)
            F.root(b, m.bark, pts, 0.055, 0.018, verts=8)
            twig = pts[1] + out * 0.26 + Vector((0, 0, 0.2)) + cs * 0.5
            F.root(b, m.bark, [pts[1], twig], 0.028, 0.01, verts=6)
            fling = min(abs(sway) * 0.45, 0.6)                     # thrown about, the leaves flare
            front = 0.8 if out.x > 0 else 1.0                      # smaller over the face
            crown(leafy.team if k != 3 else leafy.green, tip + Vector((0, 0, 0.02)), (0.21 * front, 0.21 * front, 0.15), seed=11 + k, count=28, size=0.125, open_=fling)
            crown(leafy.green if k % 2 == 0 else leafy.team, twig, (0.12, 0.12, 0.08), seed=31 + k, count=12, size=0.1, open_=fling)
        crown(leafy.team, at(-0.12, 0.0, 2.2) + cs * 1.3, (0.2, 0.2, 0.14), seed=51, count=26, size=0.125, open_=min(abs(sway) * 0.45, 0.6))
        for k in range(5):  # a few glowing spores among the leaves
            a = k * 2.3
            b.blob(m.glow, at(math.cos(a) * 0.38, math.sin(a) * 0.42, 2.15 + 0.12 * math.sin(a * 3)) + cs, (0.022,) * 3)


def stand_pose():
    build()


def walk_pose(t):
    a = t * math.tau
    swing = 0.2 * math.sin(a)
    build(lean=0.14 + 0.02 * math.sin(2 * a), roll=0.04 * math.sin(a), twist=0.08 * math.sin(a),
          l_hand=L_REST + Vector((-swing, 0, 0.04 * math.cos(a))),
          r_hand=R_REST + Vector((swing, 0, -0.04 * math.cos(a))),
          feet=((0.28 * math.sin(a), 0.09 * max(0.0, math.cos(a))), (-0.28 * math.sin(a), 0.09 * max(0.0, -math.cos(a)))),
          sway=math.sin(a - 0.8))


def attack_pose(t):
    """A stomp. It leans back on one leg with its arms out for balance, the other foot coming up as high as it will go,
    roots and all; hangs there; and puts it down with the whole tree behind it. unit.gd's _heavy_pose picks the
    frames by feel (the foot lands on frame 5), so they needn't be evenly spaced in time."""
    lean, roll, fore, lift, back, reach, height, spread, sink, sway = P.keyframes([
        (0.0, 0.12, 0.00, 0.00, 0.00, 0.00, 0.25, 0.78, 0.52, 0.00, 0.0),
        (0.1, 0.06, 0.07, 0.06, 0.32, -0.04, 0.22, 1.05, 0.72, 0.02, -0.3),    # its weight goes over
        (0.2, -0.10, 0.15, 0.10, 0.76, -0.08, 0.08, 1.45, 0.92, 0.00, -0.7),   # up it comes
        (0.3, -0.24, 0.19, 0.14, 1.02, -0.10, -0.10, 1.78, 0.98, 0.00, -1.0),  # as high as it goes, and held
        (0.4, 0.12, 0.04, 0.44, 0.40, -0.16, 0.05, 1.70, 0.95, 0.00, 1.1),     # coming down, the crown trailing
        (0.5, 0.46, -0.10, 0.46, 0.00, -0.26, 0.10, 0.92, 0.88, 0.13, -1.3),   # into the ground; the crown whips past
        (0.6, 0.50, -0.10, 0.46, 0.00, -0.26, 0.12, 0.74, 0.84, 0.15, 0.7),    # driven in
        (0.7, 0.36, -0.05, 0.40, 0.00, -0.20, 0.18, 0.72, 0.72, 0.08, 0.4),
        (0.8, 0.24, 0.00, 0.24, 0.06, -0.10, 0.22, 0.75, 0.60, 0.03, -0.2),    # dragging it free
        (0.9, 0.15, 0.00, 0.08, 0.02, -0.03, 0.25, 0.78, 0.54, 0.00, 0.0),
        (1.0, 0.12, 0.00, 0.00, 0.00, 0.00, 0.25, 0.78, 0.52, 0.00, 0.0),
    ], t)
    build(lean=lean, roll=roll, l_hand=(reach + 0.1, spread, height + 0.12 * lift), r_hand=(reach - 0.05, -spread, height),
          feet=((back, sink), (fore, lift + sink)), sway=sway)
    whole.location = (0, 0, -sink)


def death_pose(t, facing=0):
    """It goes the way a tree goes: a shudder, a slow lean, then all of it at once. It always topples
    across the picture (to the side it faces), its roots tearing out behind it."""
    tip, lean, arm, lift, sway = P.keyframes([
        (0.0, 0.00, -0.10, 0.0, 0.0, 0.8),      # the blow
        (0.1, 0.04, 0.10, 0.3, 0.0, -0.8),      # a shudder
        (0.2, 0.10, 0.06, 0.6, 0.0, 0.4),       # it starts to go
        (0.3, 0.22, 0.02, 0.8, 0.02, -0.3),
        (0.4, 0.46, 0.00, 1.0, 0.06, -0.8),
        (0.5, 0.82, 0.00, 1.0, 0.12, -1.2),
        (0.6, 1.22, 0.02, 1.0, 0.18, -1.5),
        (0.7, 1.54, 0.05, 0.7, 0.10, 1.4),      # down: the crown bursts on the ground
        (0.8, 1.44, 0.03, 0.3, 0.12, -0.6),     # it rocks once
        (0.9, 1.53, 0.05, 0.2, 0.06, 0.0),
        (1.0, 1.53, 0.05, 0.2, 0.06, 0.0),
    ], t)
    up, out = Vector((0.1, 0.62, 2.25)), Vector((0.45, 0.60, 1.05))
    hand = out.lerp(up, arm)
    build(lean=lean, l_hand=hand, r_hand=(hand.x - 0.15, -hand.y, hand.z - 0.1 * arm),
          feet=((0.12 * tip, lift), (-0.18 * tip, lift * 1.6)), sway=sway)
    # Tip the whole tree over about its foot, in a direction fixed on the screen: turn to it, pitch,
    # and turn back, written out as the angles Blender wants.
    turn = facing * math.tau / C.DIRECTIONS
    fall = turn + (-0.2 if math.cos(turn) > -0.01 else math.pi + 0.2)
    c, s, cp, sp = math.cos(fall), math.sin(fall), math.cos(tip), math.sin(tip)
    m00, m10 = c * c * cp + s * s, c * s * (cp - 1.0)
    m20, m21, m22 = -sp * c, -sp * s, cp
    whole.rotation_euler = (math.atan2(m21, m22), math.asin(max(-1.0, min(1.0, -m20))), math.atan2(m10, m00))
    down = tip / 1.54
    slide = 1.05 * sp                                    # keeps it in the picture; treefolk_fx.gd puts most of it back
    whole.location = (-c * slide, -s * slide, 0.30 * down * down)


death_pose.per_facing = True


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 10, attack_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
