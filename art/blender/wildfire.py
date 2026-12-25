"""Wildfire: a prisoner made of fire, on loan from the forges and still in its irons. A horned skull and a cage of ribs, burned black and cracked through,
hang in the middle of a blaze that has a mind of its own: it whirls beneath it for legs, streams off its
arms and stands up off its head like a mane. The iron they caught it in, collar, shoulder plates and
shackles, is in the team colour; a chain is wound round it and padlocked, there's a cage over its mouth, and it
drags an iron ball. When it gets loose (wildfire_free) there's none of that, and half as much again of it.

Renders the standing sprite plus three animations:
  wildfire_walk    8 frames, looping: it leans into its own heat and streams
  wildfire_attack  9 frames: an arm drawn back as the fire runs down into the fist (1, 2), whipped over (3) and
                   let go (4); the arm guttering, then catching again (5 to 8)
  wildfire_free    8 frames, looping: its irons gone, arms flung wide, running
  wildfire_death   9 frames

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/wildfire.py -- --frame 256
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
core = C.material("wf_core", (1.0, 0.86, 0.5), emit=1.35)
hot = C.material("wf_hot", (1.0, 0.5, 0.07), emit=0.85)
flame = C.material("wf_flame", (0.95, 0.2, 0.015), emit=0.6)
deep = C.material("wf_deep", (0.5, 0.04, 0.008), emit=0.35)
char = C.material("wf_char", (0.03, 0.022, 0.022), rough=0.95)
char_hi = C.material("wf_char_hi", (0.09, 0.055, 0.045), rough=0.9)
ember = char
link = C.material("wf_chain", (0.34, 0.33, 0.35), metal=0.85, rough=0.4)
link_dark = C.material("wf_chain_dark", (0.16, 0.15, 0.16), metal=0.85, rough=0.5)
b = C.Builder("wildfire")
V = Vector


def tongue(base, up, length, width, t, k, mat=flame, inner=None):
    """A lick of flame from `base` along `up`: fat near the foot, bending as it goes, drawn to a point;
    inner lays a hotter one inside it."""
    a = t * math.tau
    base, up = V(base), V(up).normalized()
    side = up.cross(V((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else V((0, 1, 0))
    over = side.cross(up)
    sway = side * 0.16 * math.sin(a * 2 + k * 1.7) + over * 0.12 * math.cos(a + k * 2.3)
    long = length * (1.0 + 0.16 * math.sin(a * 2 + k * 2.9))
    pts = [base, base + up * long * 0.28 + sway * long * 0.15, base + up * long * 0.62 + sway * long * 0.7, base + up * long + sway * long * 0.25]
    P.strand(b, mat, pts, [width * 0.72, width, width * 0.55])
    if inner is not None:
        P.strand(b, inner, [p + V((0.035, 0, 0.0)) for p in (pts[0], pts[1], pts[0].lerp(pts[2], 0.85))], [width * 0.5, width * 0.62])


def chain(pts, size=0.03):
    """Links along pts, one flat, one on edge."""
    pts = [V(p) for p in pts]
    way, gap, n = 0.0, size * 1.25, 0
    for p, q in zip(pts, pts[1:]):
        long = (q - p).length
        while way < long:
            d = (q - p) / max(long, 1e-6)
            at = p + d * way
            side = d.cross(V((0, 0, 1)))
            side = side.normalized() if side.length > 0.1 else V((0, 1, 0))
            over = side.cross(d) if n % 2 else side
            for s in (-1, 1):                                                 # each link's two sides
                P.strand(b, link if n % 2 else link_dark, [at - d * size * 0.75 + over * s * size * 0.3, at + over * s * size * 0.55, at + d * size * 0.75 + over * s * size * 0.3], [size * 0.3] * 3, tip=False)
            way += gap
            n += 1
        way -= long


def irons(t, chest, head, z0, lean, jaw):
    """Everything that's holding it."""
    a = t * math.tau
    for s in (-1, 1):                                                        # wound across its chest, both ways
        chain([chest + V((-0.12, 0.17 * s, 0.13)), chest + V((0.12, 0.16 * s, 0.1)), chest + V((0.2, 0.0, -0.03)), chest + V((0.14, -0.16 * s, -0.16)), chest + V((-0.06, -0.19 * s, -0.24))], 0.05)
    waist = V((0.02, 0, z0 + 0.3))
    chain([waist + V((0.17 * math.cos(k / 14 * math.tau), 0.18 * math.sin(k / 14 * math.tau), 0.02 * math.sin(k))) for k in range(15)], 0.05)
    lock = chest + V((0.215, 0.0, -0.05))                                    # the padlock where they cross
    b.box(m.team, lock, (0.05, 0.11, 0.1), bevel=0.015)
    P.strand(b, link, [lock + V((0, 0.035, 0.05)), lock + V((0, 0.03, 0.1)), lock + V((0, -0.03, 0.1)), lock + V((0, -0.035, 0.05))], [0.014] * 4, tip=False)
    b.blob(char, lock + V((0.027, 0, 0.0)), (0.008, 0.013, 0.02))
    for k in range(4):                                                       # a cage over its mouth
        y = (k - 1.5) * 0.033
        P.strand(b, link, [head + V((0.105, y * 1.3, -0.02)), head + V((0.185, y, -0.05)), head + V((0.18, y * 0.9, -0.105 - 0.05 * jaw)), head + V((0.09, y * 1.2, -0.14 - 0.05 * jaw))], [0.011] * 4, tip=False)
    P.strand(b, link, [head + V((-0.06, 0.1, -0.05)), head + V((0.1, 0.075, -0.05)), head + V((0.19, 0, -0.06)), head + V((0.1, -0.075, -0.05)), head + V((-0.06, -0.1, -0.05))], [0.014] * 5, tip=False)
    ball = V((-0.62 - 0.22 * lean, 0.13 + 0.03 * math.sin(a), 0.13))         # and the ball it drags
    b.blob(link_dark, ball, (0.13, 0.13, 0.13))
    b.ring(m.team, ball, 0.128, 0.02, axis="Z")
    for k in range(6):
        w = k / 6 * math.tau
        d = V((math.cos(w), math.sin(w), 0.45 if k % 2 else -0.1)).normalized()
        b.cone(link, ball + d * 0.11, ball + d * 0.19, 0.03, verts=6)
    chain([waist + V((-0.17, 0.02, -0.02)), V((-0.3, 0.06, z0 * 0.55)), V((-0.42 - 0.1 * lean, 0.1, 0.09)), ball + V((0.1, 0, 0.05))], 0.05)


def build(t=0.0, lean=0.0, rise=0.0, l_hand=None, r_hand=None, glow=0.0, lit=(1.0, 1.0), jaw=0.15, free=False):
    """t flickers the flames (0..1, a loop), lean tips it forward, rise lifts it; glow swells the fire
    gathering in the right hand; lit is how much of each arm (left, right) is burning; jaw opens its mouth."""
    big = 1.35 if free else 1.0
    with b.rebuild("all"):
        z0 = 0.35 + rise
        a = t * math.tau
        back = Vector((-0.4 - 0.75 * lean, 0, 1.0)).normalized()
        # What it rides on: two rings of flame turning into one another, a coal at the root.
        b.blob(char, V((-0.02, 0, z0 - 0.2)), (0.07, 0.07, 0.05))
        for k in range(9):
            ang = k / 9 * math.tau + a * 0.5
            c, s = math.cos(ang), math.sin(ang)
            tongue((c * 0.13, s * 0.13, z0 - 0.17), V((c * 0.45, s * 0.45, 1.0)) + back * 0.3, (0.44 + 0.1 * ((k * 5) % 3)) * big, 0.085 * big, t, k, deep if k % 3 == 0 else flame, hot if k % 3 else None)
        for k in range(6):
            ang = k / 6 * math.tau - a * 0.5
            c, s = math.cos(ang), math.sin(ang)
            tongue((c * 0.06, s * 0.06, z0 - 0.1), V((-s * 0.35, c * 0.35, 1.0)) + back * 0.2, 0.6, 0.085, t, k + 11, flame if k % 2 else hot, core if k % 2 == 0 else hot)
        chest = Vector((0.08 * lean, 0, z0 + 0.62))
        for k in range(5):                                                    # vertebrae, going down into it
            b.blob(char, V((0.0 + 0.012 * k * lean, 0, z0 + 0.14 + 0.085 * k)), (0.05, 0.042, 0.032))
        b.blob(hot, chest + V((0.0, 0, 0.0)), (0.12, 0.15, 0.14))
        b.blob(core, chest + V((0.05, 0, 0.01)), (0.085, 0.09, 0.09))
        for k in range(4):                                                    # ribs, burned black over the heart of it
            z = 0.1 - 0.062 * k
            r = (0.165, 0.18, 0.17, 0.14)[k]
            for s in (-1, 1):
                P.strand(b, char if k % 2 else char_hi, [chest + V((-0.13, 0.03 * s, z + 0.05)), chest + V((-0.03, r * s, z + 0.012)), chest + V((0.1, r * 0.78 * s, z - 0.02)), chest + V((0.16, 0.035 * s, z - 0.04))], [0.026, 0.028, 0.026, 0.016], tip=False)
        P.strand(b, char_hi, [chest + V((0.15, 0, 0.11)), chest + V((0.17, 0, -0.03))], [0.028, 0.018], tip=False)
        for s in (-1, 1):                                                     # iron: shoulder plates, spiked
            sh = chest + V((-0.01, 0.215 * s, 0.13))
            b.blob(m.team, sh, (0.105, 0.085, 0.075))
            b.blob(m.team, sh + V((0, 0.035 * s, -0.045)), (0.095, 0.07, 0.055))
            b.cone(char_hi, sh + V((0, 0.02 * s, 0.05)), sh + V((-0.03, 0.08 * s, 0.2)), 0.034, verts=6)
            tongue(sh + V((-0.05, 0, 0.03)), back + V((-0.3, 0.35 * s, 0.1)), 0.34 * big * big, 0.065 * big, t, s + 30, flame, hot)
        if not free:
            b.ring(m.team, chest + V((0.02, 0, 0.17)), 0.125, 0.045, axis="Z")
        # The head: a horned skull with fire for a face, and all of it standing up behind.
        head = chest + V((0.11 + 0.08 * lean, 0, 0.32 - 0.05 * lean))
        for k in range(9):
            y = (k - 4) / 4
            tongue(head + V((-0.055, 0.075 * y, 0.05 - 0.03 * y * y)), back + V((-0.12, 0.42 * y, 0.35)), (0.46 - 0.12 * abs(y)) * big, 0.066 * big, t, k + 20, flame if k % 2 else hot, core if k % 4 == 2 else (hot if k % 2 else None))
        b.blob(char_hi, head + V((0.0, 0, 0.015)), (0.105, 0.09, 0.1))
        b.cone(char_hi, head + V((0.05, 0, -0.01)), head + V((0.155, 0, -0.045)), 0.075, verts=10, radius2=0.045, smooth=True)
        P.strand(b, char, [head + V((0.095, 0.065, 0.055)), head + V((0.125, 0, 0.035)), head + V((0.095, -0.065, 0.055))], [0.026, 0.03, 0.026], tip=False)
        for s in (-1, 1):
            b.blob(core, head + V((0.108, 0.043 * s, 0.012)), (0.026, 0.026, 0.02))
            P.strand(b, char, [head + V((-0.01, 0.075 * s, 0.06)), head + V((-0.0, 0.155 * s, 0.1)), head + V((0.05, 0.185 * s, 0.19)), head + V((0.12, 0.155 * s, 0.27))], [0.036, 0.031, 0.022])
            P.strand(b, char, [head + V((0.02, 0.07 * s, -0.07)), head + V((0.1, 0.045 * s, -0.095 - 0.06 * jaw)), head + V((0.155, 0.01 * s, -0.09 - 0.09 * jaw))], [0.024, 0.024, 0.02], tip=False)
        b.blob(core, head + V((0.1, 0, -0.062 - 0.03 * jaw)), (0.055, 0.038, 0.014 + 0.05 * jaw))
        # Arms: burned bone in a sleeve of fire, shackled, the chains swinging.
        for s, hand, on in ((1, l_hand, lit[0]), (-1, r_hand, lit[1])):
            shoulder = chest + Vector((0.0, 0.2 * s, 0.07))
            hand = Vector(hand if hand is not None else (0.22, 0.3 * s, z0 + 0.35))
            elbow = P.ik(shoulder, hand, 0.28, 0.28, (-0.5, 0.6 * s, -0.2))
            P.strand(b, char_hi, [shoulder, elbow, hand], [0.042, 0.034, 0.032], tip=False)
            d = (hand - elbow).normalized()
            if on > 0.05:
                for k in range(3):
                    q = shoulder.lerp(elbow, 0.35 + 0.3 * k) if k < 2 else elbow.lerp(hand, 0.25)
                    tongue(q, back * 0.9 - d * 0.5, 0.24 * on, 0.058 * on, t, k + 40 + s, flame, hot)
                P.strand(b, hot, [elbow, elbow.lerp(hand, 0.5) + V((0.01, 0, 0.012)), hand], [0.042 * on, 0.052 * on, 0.045 * on], tip=False)
            wrist = elbow.lerp(hand, 0.72)
            b.cone(m.team, wrist - d * 0.04, wrist + d * 0.04, 0.062, verts=10, radius2=0.06)
            if free:                                                          # a couple of links, still on
                chain([wrist + V((0, 0, -0.05)), wrist + V((-0.1, 0.02 * s, -0.13))], 0.045)
            else:                                                             # wrist to wrist, slack
                hang = V((-0.12 - 0.1 * lean, 0.1 * s, -0.2))
                chain([wrist + V((0, 0, -0.05)), wrist + hang * 0.6, V((0.1, 0.0, z0 + 0.22))], 0.045)
            b.blob(hot, hand, (0.052, 0.05, 0.046))
            for j in (-1, 0, 1):
                P.strand(b, char, [hand + V((0, 0.024 * j, 0)), hand + d * 0.07 + V((0, 0.042 * j, 0.012)), hand + d * 0.13 + V((0.012, 0.036 * j, -0.022))], [0.021, 0.017])
        if not free:
            irons(t, chest, head, z0, lean, jaw)
        if glow > 0.0:  # the fire swelling in the right hand
            at = Vector(r_hand) + V((0.03, 0, 0.06))
            b.blob(core, at, (0.05 + 0.085 * glow,) * 3)
            for k in range(7):
                ang = k / 7 * math.tau + a * 2
                tongue(at + V((math.cos(ang), math.sin(ang), 0)) * 0.07 * glow, V((math.cos(ang) * 0.5, math.sin(ang) * 0.5, 1.0)) + back * 0.6, 0.28 * glow, 0.066 * glow, t, k + 60, flame if k % 2 else hot, None)


def free_pose(t):
    a = t * math.tau
    build(t=t, lean=0.75, rise=0.1 + 0.05 * math.sin(a), jaw=1.0, free=True, lit=(1.5, 1.5),
          l_hand=(-0.12 + 0.1 * math.sin(a), 0.52, 0.98), r_hand=(-0.12 - 0.1 * math.sin(a), -0.52, 0.98))


def stand_pose():
    build(t=0.1)


def walk_pose(t):
    a = t * math.tau
    build(t=t, lean=0.42, rise=0.04 * math.sin(a),
          l_hand=(-0.02 + 0.08 * math.sin(a), 0.36, 0.62), r_hand=(-0.02 - 0.08 * math.sin(a), -0.36, 0.62))


HURL = [   # right hand, glow, lean, left hand, how much of the right arm is alight, jaw
    ((0.22, -0.3, 0.7), 0.0, 0.05, (0.22, 0.3, 0.7), 1.0, 0.15),
    ((0.02, -0.38, 1.02), 0.45, -0.05, (0.32, 0.26, 0.85), 1.3, 0.3),
    ((-0.16, -0.36, 1.24), 1.0, -0.22, (0.42, 0.16, 1.0), 1.5, 0.5),       # all of it in one fist
    ((0.12, -0.34, 1.36), 1.15, 0.12, (0.3, 0.3, 0.8), 1.5, 0.8),
    ((0.52, -0.1, 0.86), 0.0, 0.62, (-0.05, 0.4, 0.62), 0.0, 1.0),         # gone
    ((0.42, 0.06, 0.6), 0.0, 0.55, (-0.1, 0.4, 0.66), 0.0, 0.8),
    ((0.36, -0.12, 0.58), 0.0, 0.32, (0.05, 0.37, 0.66), 0.25, 0.4),       # and the arm catches again
    ((0.28, -0.24, 0.62), 0.0, 0.16, (0.15, 0.33, 0.68), 0.6, 0.25),
    ((0.24, -0.29, 0.67), 0.0, 0.08, (0.2, 0.31, 0.7), 0.85, 0.15)]


def attack_pose(t):
    k = int(round(t * len(HURL)))
    rh, glow, lean, lh, on, jaw = HURL[k]
    build(t=(k * 0.13) % 1.0, lean=lean, l_hand=lh, r_hand=rh, glow=glow, lit=(1.0, on), jaw=jaw)


def death_pose(t, facing=0):
    """It burns itself up: throws its arms wide and blazes twice as high, then there's nothing left to
    burn, and it falls in on its knot of embers. (It's always loose by then.)"""
    s, z, wide, lean = P.keyframes([(0.0, 1.0, 0.0, 0.0, 0.0), (0.14, 0.9, -0.08, -0.4, 0.5), (0.3, 1.28, 0.2, 1.0, -0.5), (0.42, 1.34, 0.24, 1.1, -0.6), (0.58, 0.85, 0.05, 0.6, 0.0), (0.74, 0.45, -0.05, 0.0, 0.2), (0.88, 0.24, -0.08, 0.0, 0.0), (1.0, 0.12, -0.1, 0.0, 0.0)], t)
    build(t=(t * 2) % 1.0, free=True, lean=lean, rise=z, l_hand=(0.12, 0.3 + 0.24 * wide, 0.75 + 0.5 * wide + z), r_hand=(0.12, -0.3 - 0.24 * wide, 0.75 + 0.5 * wide + z))
    P.shrink(b, "all", (0.0, 0.0, 0.12), s)


death_pose.per_facing = True


stand_pose()
P.render(b, "wildfire")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "wildfire_walk", 8, walk_pose)
P.render_anim(b, "wildfire_attack", 9, attack_pose)
P.render_anim(b, "wildfire_free", 8, free_pose)
P.render_anim(b, "wildfire_death", 9, death_pose)
print("DONE")
