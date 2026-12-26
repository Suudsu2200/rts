"""The Archer's Paragon: the ranger who took the crown. A longer cloak, feathered at the shoulders and tipped in silver; slate
leather under leaves of plate; one great swept pauldron, on the side he shows the enemy; a bow of white metal nearly as
tall as he is, strung with light, and arrows that are nothing else. He doesn't touch the ground.

  paragon_archer_walk     12 frames: a glide
  paragon_archer_attack   7 frames, as the Archer's (unit_feel.gd)
  paragon_archer_cast     16 frames: Dawnshot. A long slow draw, right back; held; and let go (at LOOSED)
  paragon_archer_death    16 frames: his bow falls, he goes to light from the feet up, and the cloak comes down with nobody in it
  paragon_archer_rise     54 frames, 256 px, 6 to a row, from the front only: up off one knee with the crown on, and the bow lifted

    python art/soft/render.py paragon_archer.py --frame 256
"""
import math
import os
import sys

from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

import faedrel as F  # noqa: E402

NAME = "paragon_archer"
P.SPAN, P.LOOK = 3.9, 1.08
C.reset_scene()
import regalia as G  # noqa: E402

m = P.Mats()
m.gold = G.trim
m.leather = C.material("slate_leather", (0.15, 0.17, 0.23), rough=0.6)
m.dark_leather = C.material("night_leather", (0.03, 0.035, 0.055), rough=0.75)
white_wood = C.material("white_metal", (0.62, 0.66, 0.74), metal=0.4, rough=0.3)
LOOSED = 0.72
hose = C.material("archer_hose", (0.05, 0.055, 0.08), rough=0.9)
boot = C.material("archer_boot", (0.12, 0.135, 0.18), rough=0.5)
tips = C.material("cloak_tips", (0.86, 0.9, 1.0), metal=0.3, rough=0.25, emit=0.12)
hair = C.material("archer_hair", (0.72, 0.5, 0.2), rough=0.6)
shade = C.material("archer_shade", (0.02, 0.018, 0.02), rough=1.0)
bow_wood, fletch, head_mat, wrap = white_wood, G.lit, G.lit, m.dark_leather
b = C.Builder("paragon_archer")
whole = b.pivot("whole", (0, 0, 0))

HIP = 0.86
REACH, GROUND = 0.36, 0.38              # how far a foot lands ahead, and how much of the stride it's down
STRIDE = 2 * REACH / GROUND
ARROW = 0.86
GRIP = Vector((0.52, 0.08, 1.27))       # bow hand at full draw
DRAW = Vector((0.07, -0.06, 1.36))      # string hand at full draw, by the cheek


def tube(mat, a, c, r0, r1):
    b.cone(mat, a, c, r0, verts=12, radius2=r1, smooth=True)
    b.blob(mat, c, (r1,) * 3)


def bow(grip, up, aim, pull=0.0, string=None):
    """The bow: its limbs sweep back from the grip toward the archer (aim points away, at the foe)
    and flick forward a little at the tips. The string is always behind them: tip to tip, or drawn
    to `string`. pull bends it."""
    def limb(f, s):
        return grip + up * s * (0.92 - 0.1 * pull) * f + aim * (-0.4 * f ** 1.7 + 0.2 * f ** 5 - 0.2 * pull * f * f)

    for s in (-1, 1):
        pts = [limb(k / 10, s) for k in range(11)]
        for k in range(10):
            b.cone(bow_wood, pts[k], pts[k + 1], 0.037 - 0.0022 * k, verts=8, radius2=0.035 - 0.0022 * k, smooth=True)
        for f in (0.22, 0.4):                                                                   # leaves of plate along it, like a wing's
            q = limb(f, s)
            F.blade(b, G.trim, q, (limb(f + 0.3, s) - q).normalized() + aim * 0.55, 0.26, 0.05, face=(0, 1, 0))
        b.blob(G.lit, pts[10], (0.027,) * 3)
        b.rod(m.gold, pts[1], pts[2], 0.041, verts=8)
    b.rod(wrap, grip - up * 0.065, grip + up * 0.065, 0.034, verts=10)
    tips = [limb(1.0, s) for s in (-1, 1)]
    if string is None:
        string = (tips[0] + tips[1]) / 2
    for q in tips:
        b.rod(G.lit, q, string, 0.011, verts=5)


def build(grip, hand, mode, bow_up=(-0.05, 0.0, 1.0), feet=None, lift=0.0, lean=0.0, twist=0.0, nod=0.0,
          wind=0.0, phase=0.0, hem=0.0, pull=0.0, dropped=None, out=0.0):
    """grip and hand are the bow hand and the string hand. mode: 'rest' (no arrow), 'carry' (an arrow
    in the string hand), 'nocked' (on the string, the string drawn to the hand). feet: (left, right)
    as (x, z, how far up on its toes). wind lifts the cloak out behind him and phase runs ripples
    down it; hem swings it sideways; pull bends the bow; dropped = (grip, up, aim) is where the bow is once
    it has left the hand."""
    turn = Euler((0.0, lean, twist)).to_quaternion()

    def at(x, y, z):
        """A point on his body: leant and turned about the hips, lifted."""
        p = Vector((x, y, z - HIP))
        p.rotate(turn)
        return p + Vector((0.0, 0.0, HIP + lift))

    grip, hand = Vector(grip) + Vector((0, 0, lift)), Vector(hand) + Vector((0, 0, lift))
    with b.under(whole), b.rebuild("all"):
        # Legs: slim, in tall soft boots.
        for s, (fx, fz, toe) in zip((1, -1), feet or ((0.1, 0.0, 0.0), (-0.1, 0.0, 0.0))):
            hip = Vector((0.0, 0.085 * s, HIP + lift - 0.02))
            ankle = Vector((fx - 0.05 - 0.05 * toe, 0.1 * s, 0.1 + fz + 0.09 * toe))
            knee = P.ik(hip, ankle, 0.41, 0.41, (1.0, 0.1 * s, 0.0))
            tube(hose, hip, knee, 0.088, 0.062)
            tube(boot, knee.lerp(ankle, 0.12), ankle, 0.07, 0.046)
            b.cone(m.gold, knee.lerp(ankle, 0.1), knee.lerp(ankle, 0.16), 0.075, verts=12, radius2=0.075)
            b.cone(boot, ankle, Vector((fx + 0.13, 0.1 * s, 0.035 + fz)), 0.05, verts=10, radius2=0.028, smooth=True)
        # Jerkin: narrow waist, a short skirt of leather leaves.
        b.cone(m.leather, at(0, 0, 0.86), at(0, 0, 1.06), 0.165, verts=16, radius2=0.125, smooth=True)
        b.cone(m.leather, at(0, 0, 1.05), at(0.01, 0, 1.3), 0.125, verts=16, radius2=0.165, smooth=True)
        b.blob(m.leather, at(0.0, 0, 1.29), (0.14, 0.2, 0.09))
        for k in range(9):
            a = k / 9 * math.tau
            top = at(0.13 * math.cos(a), 0.15 * math.sin(a), 0.95)
            b.cone(m.leather if k % 2 else m.dark_leather, top, top + Vector((0.07 * math.cos(a) - 0.04 * wind, 0.07 * math.sin(a), -0.25)), 0.068, verts=6)
        b.cone(m.dark_leather, at(0, 0, 0.965), at(0, 0, 1.015), 0.155, verts=16, radius2=0.148)
        b.blob(m.gold, at(0.15, 0, 0.99), (0.022, 0.035, 0.03))
        for row, (z, n_, w_) in enumerate(((1.3, 5, 0.06), (1.2, 5, 0.056), (1.1, 4, 0.05))):
            for k in range(n_):
                a = (k - (n_ - 1) / 2) * (0.5 if row < 2 else 0.55)
                p_ = at((0.17 if row == 0 else 0.15 if row == 1 else 0.13) * math.cos(a), (0.19 if row == 0 else 0.165 if row == 1 else 0.14) * math.sin(a), z)
                F.blade(b, G.plate if (k + row) % 2 else m.gold, p_, Vector((0.12 * math.cos(a), 0.12 * math.sin(a), -1.0)), 0.17, w_, face=(math.cos(a), math.sin(a), 0.2), curl=0.03)
        # The strap of the quiver, from the right shoulder down to the left hip.
        for k in range(6):
            f0, f1 = k / 6, (k + 1) / 6
            q = [at(0.13 + 0.05 * math.sin(f * math.pi), -0.16 + 0.29 * f, 1.35 - 0.36 * f) for f in (f0, f1)]
            b.rod(m.dark_leather, q[0], q[1], 0.026, verts=8)
        b.blob(m.gold, at(0.185, -0.03, 1.19), (0.018, 0.028, 0.028))
        # The cloak: a mantle over the shoulders, and pleats falling from it that the wind runs down.
        b.blob(m.team, at(-0.035, 0, 1.345), (0.15, 0.205, 0.075))
        for s in (-1, 1):
            b.blob(m.team, at(-0.03, 0.155 * s, 1.31), (0.1, 0.085, 0.07))
        n, rows = 17, 9
        for k in range(n):
            y = (k / (n - 1) - 0.5) * 2.0
            pts = []
            for j in range(rows + 1):
                f = j / rows
                wave = math.sin(f * 7.0 - phase * math.tau + y * 1.1) * (0.02 + 0.105 * wind) * f
                side = math.sin(f * 5.0 - phase * math.tau + 0.8) * 0.05 * wind * f + hem * f * f
                back = 0.12 + 0.06 * (1 - y * y) + 0.16 * f + wind * 0.62 * f ** 1.35 + (0.022 if k % 2 else -0.012) * f
                p = at(0, 0, 1.36) + Vector((-back - wave - lean * 0.3 * (1 - f), y * (0.21 + 0.2 * f) + side, -(1.27 - 0.4 * wind - 0.11 * (k % 2) - 0.06 * (k % 3)) * f + 0.06 * wave / 0.09 * f * wind))
                p.z = max(p.z, 0.05 + 0.03 * math.sin(k * 2.3 + j) * max(-lift - 0.4, 0.0))
                p.y *= 1.0 + 0.55 * max(-lift - 0.4, 0.0)
                pts.append(p)
            for j in range(rows):
                last = j == rows - 1                                                            # each ends in a point
                b.cone(tips if last else m.team, pts[j], pts[j + 1], 0.034 + 0.0015 * j, verts=8, radius2=0.008 if last else 0.0355 + 0.0015 * j, smooth=True)
                if not last:
                    b.blob(m.team, pts[j + 1], (0.0355 + 0.0015 * j,) * 3)
        for s in (-1, 1):                                                                       # feathers over his shoulders
            for k in range(8):
                a = 0.5 + 0.33 * k
                p_ = at(0.1 * math.cos(a) - 0.02, 0.17 * s + 0.03 * s * math.sin(a), 1.395 - 0.012 * k)
                F.blade(b, G.fur if k % 3 else m.feather, p_, Vector((0.5 * math.cos(a) - 0.25, s * (0.75 - 0.05 * k), -0.62)), 0.25, 0.05, face=(0, 0, 1), curl=0.02)
        for q, (y_, z_, rx, ry, rz) in enumerate(((0.275, 1.27, 0.1, 0.065, 0.08), (0.255, 1.345, 0.125, 0.09, 0.08))):      # one pauldron, on his bow side
            b.blob(G.plate, at(0.0, y_, z_), (rx, ry, rz))
        P.strand(b, G.plate, [at(0.0, 0.27, 1.4), at(-0.03, 0.36, 1.49), at(-0.08, 0.42, 1.62)], [0.07, 0.045, 0.01])
        P.strand(b, m.gold, [at(0.05, 0.28, 1.42), at(0.0, 0.37, 1.505), at(-0.075, 0.425, 1.63)], [0.013, 0.013, 0.009])
        # The quiver, slung over the cloak from his left hip to behind his right shoulder.
        low, high = at(-0.265, 0.15, 0.98), at(-0.275, -0.125, 1.46)
        axis = (high - low).normalized()
        b.cone(m.dark_leather, low, high, 0.056, verts=14, radius2=0.08, smooth=True)
        b.blob(m.dark_leather, low, (0.056,) * 3)
        for f in (0.1, 0.55, 0.97):
            p = low + (high - low) * f
            b.cone(m.gold, p - axis * 0.016, p + axis * 0.016, 0.068 + 0.02 * f, verts=14, radius2=0.068 + 0.02 * f)
        b.blob(shade, high, (0.07, 0.07, 0.04))
        for dx, dy, long in ((0.035, 0.0, 0.2), (-0.03, 0.03, 0.17), (-0.025, -0.035, 0.22), (0.01, 0.045, 0.24), (0.02, -0.045, 0.16)):
            base = high + Vector((dx, dy, 0))
            end = base + axis * long + Vector((dx, dy, 0)) * 0.5
            b.rod(G.deep, base - axis * 0.05, end, 0.011, verts=6)
            b.cone(fletch, end - axis * 0.1, end + axis * 0.015, 0.012, verts=4, radius2=0.034)
        # The head: a hood drawn deep round a pale face, its point falling back; a lock of fair hair.
        hd = at(0.02, 0, 1.56)
        tilt = Euler((0.0, lean * 0.4 + nod, twist * 0.3)).to_quaternion()

        def on(x, y, z):
            p = Vector((x, y, z))
            p.rotate(tilt)
            return hd + p

        b.cone(m.skin, at(0.0, 0, 1.36), hd, 0.052, verts=10, radius2=0.052)
        b.blob(m.team, on(-0.035, 0, 0.025), (0.125, 0.12, 0.14))
        b.cone(m.team, on(-0.07, 0, 0.07), on(-0.25 - 0.06 * wind, 0.02 * math.sin(phase * math.tau), -0.07 + 0.09 * wind), 0.1, verts=12, smooth=True)
        b.blob(shade, on(0.03, 0, 0.0), (0.078, 0.093, 0.115))
        b.blob(m.skin, on(0.062, 0, -0.005), (0.074, 0.076, 0.095))
        rim = [on(0.07 - 0.03 * abs(math.cos(a)), 0.108 * math.cos(a), 0.015 + 0.128 * math.sin(a)) for a in (math.pi * (-0.22 + 1.44 * k / 10) for k in range(11))]
        for p, q in zip(rim, rim[1:]):                                                          # the hood's edge, open round his face
            b.cone(m.team, p, q, 0.024, verts=8, radius2=0.024, smooth=True)
            b.blob(m.team, q, (0.024,) * 3)
        for s in (-1, 1):
            b.cone(hair, on(0.1, 0.02 * s, 0.092), on(0.085, 0.088 * s, -0.01), 0.026, verts=6, radius2=0.017, smooth=True)
            b.cone(hair, on(0.085, 0.088 * s, -0.01), on(0.07, 0.1 * s, -0.17), 0.018, verts=6, smooth=True)
            b.blob(shade, on(0.132, 0.031 * s, 0.01), (0.009, 0.013, 0.013))
        G.crown(b, m.paint, on(-0.035, 0, 0.128), 0.86, 0.0, out, -lean * 0.4 - nod - 0.06)
        b.blob(G.lit, at(0.135, 0, 1.36), (0.022, 0.03, 0.03))                                 # the cloak's clasp
        up = Vector(bow_up).normalized()
        aim = Vector((1, 0, 0)) - up * up.x if mode == "nocked" or abs(up.z) > 0.8 else Vector((up.z, 0, -up.x))
        if dropped is None:
            bow(grip, up, aim.normalized(), pull, hand if mode == "nocked" else None)
        if mode != "rest":
            fly = (grip + up * 0.03 - hand).normalized() if mode == "nocked" else Vector((0.75, 0.25, -0.35)).normalized()
            tail = hand if mode == "nocked" else hand - fly * 0.12
            tip = tail + fly * ARROW
            b.rod(G.lit, tail, tip, 0.017, verts=6)
            b.cone(head_mat, tip, tip + fly * 0.13, 0.04, verts=6)
            b.cone(fletch, tail + fly * 0.11, tail + fly * 0.01, 0.012, verts=4, radius2=0.036)
        # Arms: long sleeves, bracers, bare hands.
        for s, h in ((1, grip), (-1, hand)):
            sh = at(0.0, 0.185 * s, 1.31)
            elbow = P.ik(sh, h, 0.28, 0.28, (-0.5, 0.7, -0.6) if s > 0 else (-1.0, -0.6, 0.1 if mode == "nocked" else -0.4))
            reach = elbow + (h - elbow).normalized() * min((h - elbow).length, 0.3)
            tube(m.leather, sh, elbow, 0.062, 0.046)
            tube(m.dark_leather, elbow, elbow.lerp(reach, 0.9), 0.052, 0.036)
            b.cone(m.gold, elbow.lerp(reach, 0.2), elbow.lerp(reach, 0.27), 0.055, verts=10, radius2=0.054)
            b.blob(m.skin, h, (0.04, 0.038, 0.04))
    with b.rebuild("dropped"), b.under(b.ground):                      # not part of the body: it falls its own way
        if dropped is not None:
            bow(*dropped)


def upright():
    whole.location = (0, 0, 0)
    whole.rotation_euler = (0, 0, 0)


EASE_GRIP, EASE_HAND = Vector((0.3, 0.31, 1.06)), Vector((0.12, -0.27, 0.88))
HANG = ((0.1, 0.0, 1.5), (-0.13, 0.07, 1.8))                    # his feet, off the ground, toes down


def stand_pose():
    upright()
    build(EASE_GRIP, EASE_HAND, "rest", bow_up=(-0.3, 0.08, 1.0), feet=HANG, wind=0.2, phase=0.2, lean=0.02)


def walk_pose(t):
    """Leaning into the wind of it, his feet trailing, the bow held out low to one side."""
    upright()
    w = t * math.tau
    sway = math.sin(w)
    build(EASE_GRIP + Vector((-0.1, 0.1, 0.02 * sway)), EASE_HAND + Vector((-0.16, -0.05, 0.05 + 0.015 * math.sin(w + 1))), "rest", bow_up=(-0.85, 0.2, 0.62),
          feet=((-0.24, 0.12 + 0.015 * sway, 1.6), (-0.42, 0.22 - 0.015 * sway, 1.9)), lift=0.012 * sway, lean=0.3, twist=0.03 * sway, nod=-0.12, wind=1.0, phase=t, hem=0.04 * sway)


# loosed, follow-through, quiver, nocked, half drawn, full draw, leaning into it
SHOTS = [
    dict(grip=GRIP + Vector((0.04, 0.01, 0.0)), hand=Vector((-0.07, -0.2, 1.4)), mode="rest", lean=0.04, twist=-0.2, wind=0.3, phase=0.1, pull=0.0, hem=0.02),
    dict(grip=GRIP + Vector((0.02, 0.02, -0.05)), hand=Vector((-0.12, -0.27, 1.42)), mode="rest", bow_up=(0.18, 0, 1.0), lean=0.02, twist=-0.12, wind=0.22, phase=0.35),
    dict(grip=GRIP + Vector((-0.06, 0.05, -0.12)), hand=Vector((-0.2, -0.2, 1.62)), mode="carry", bow_up=(0.05, 0.25, 1.0), lean=0.0, twist=0.05, nod=0.08, wind=0.14, phase=0.55),
    dict(grip=GRIP + Vector((-0.05, 0.02, -0.07)), hand=Vector((0.25, 0.03, 1.22)), mode="nocked", bow_up=(-0.05, 0.12, 1.0), lean=0.03, twist=0.08, nod=0.1, wind=0.1, phase=0.7, pull=0.0),
    dict(grip=GRIP + Vector((-0.01, 0.01, -0.01)), hand=Vector((0.17, -0.02, 1.31)), mode="nocked", lean=0.0, twist=-0.06, wind=0.1, phase=0.85, pull=0.5),
    dict(grip=GRIP, hand=DRAW, mode="nocked", lean=-0.04, twist=-0.16, wind=0.12, phase=1.0, pull=0.95),
    dict(grip=GRIP + Vector((0.01, 0.0, 0.01)), hand=DRAW + Vector((-0.045, -0.02, 0.01)), mode="nocked", lean=-0.06, twist=-0.2, wind=0.14, phase=1.1, pull=1.1),
]


def attack_pose(t):
    upright()
    build(feet=((0.2, 0.0, 1.3), (-0.24, 0.08, 1.8)), **SHOTS[min(int(t * 7 + 0.5), 6)])


def cast_pose(t):
    """Dawnshot."""
    upright()
    full, lift, lean, wind = P.keyframes([(0.0, 0.0, 0.0, 0.03, 0.15), (0.16, 0.0, 0.0, 0.03, 0.15), (0.52, 0.85, 0.05, -0.1, 0.35), (0.69, 1.0, 0.07, -0.13, 0.5), (0.7, 1.0, 0.07, -0.13, 0.5),
                                          (0.76, 0.0, 0.04, -0.02, 1.0), (0.88, 0.0, 0.01, 0.02, 0.6), (1.0, 0.0, 0.0, 0.02, 0.25)], t)
    feet = ((0.24, 0.0, 1.2), (-0.3, 0.1, 1.9))
    if t < LOOSED:
        nocked = min(max((t - 0.06) / 0.1, 0.0), 1.0)
        hand = Vector((-0.1, -0.2, 1.6)).lerp(Vector((0.3, 0.03, 1.27)), nocked).lerp(DRAW + Vector((-0.13, -0.05, 0.03)), full)
        shake = 0.006 * math.sin(t * 170) * (full > 0.8)
        build(GRIP + Vector((-0.04 + 0.07 * full, 0.01, -0.03 + 0.05 * full + shake)), hand, "nocked" if nocked >= 1 else "carry", feet=feet, lift=lift, lean=lean, twist=0.05 - 0.27 * full, wind=wind, phase=t * 2.2, pull=1.25 * full)
    else:
        back = min((t - LOOSED) / 0.12, 1.0)
        ease = max((t - 0.86) / 0.14, 0.0)
        build((GRIP + Vector((0.05, 0.03, 0.02 - 0.08 * back))).lerp(EASE_GRIP, ease), Vector((-0.2, -0.34, 1.42)).lerp(EASE_HAND, ease), "rest", bow_up=Vector((0.25 * back, 0, 1.0)).lerp(Vector((-0.3, 0.08, 1.0)), ease),
              feet=feet, lift=lift, lean=lean, twist=-0.24 * (1 - ease), wind=wind, phase=t * 2.2)


HALF = 0.92     # half his bow


def knelt(k, bow_down, nod, wind=0.1, phase=0.2, **more):
    """k: 0 on his feet, 1 on his right knee. bow_down: his bow stood on the ground in front of him, his hand on it."""
    front, rear = Vector((0.1, 0, 0)).lerp(Vector((0.34, 0, 0)), k), Vector((-0.09, 0, 0)).lerp(Vector((-0.34, 0, 1.2)), k)
    drop = -0.4 * k
    build(EASE_GRIP.lerp(Vector((0.46, 0.13, HALF - 0.02 - drop)), bow_down), EASE_HAND.lerp(Vector((0.3, -0.13, 0.62 - drop * 0.9)), k), "rest",
          bow_up=Vector((-0.3, 0.08, 1.0)).lerp(Vector((0.0, 0.0, 1.0)), bow_down), feet=(tuple(front), tuple(rear)), lift=drop, lean=0.02 + 0.2 * nod, nod=0.3 * nod, wind=wind, phase=phase, **more)


def rise_pose(t):
    """Up off his knee; then the bow, held to the sky; and down to rest, with the ground let go of."""
    upright()
    k, bow_down, nod, up, wind = P.keyframes([
        (0.0, 1.0, 1.0, 1.0, 0.0, 0.05), (0.16, 1.0, 1.0, 0.95, 0.0, 0.1), (0.3, 1.0, 1.0, 0.1, 0.0, 0.2), (0.38, 0.95, 1.0, 0.0, 0.0, 0.3), (0.56, 0.0, 1.0, -0.1, 0.0, 0.5),
        (0.67, 0.0, 0.0, -0.3, 0.7, 0.55), (0.75, 0.0, 0.0, -0.4, 1.0, 0.6), (0.87, 0.0, 0.0, -0.4, 1.0, 0.4), (1.0, 0.0, 0.0, 0.0, 0.0, 0.2)], t)
    if k > 0:
        knelt(k, bow_down, nod, wind=wind, phase=0.2 + 1.2 * t)
        return
    off = min(max((t - 0.58) / 0.2, 0.0), 1.0)
    feet = [tuple(Vector(a).lerp(Vector(c), off)) for a, c in zip(((0.1, 0, 0), (-0.09, 0, 0)), HANG)]
    grip = EASE_GRIP.lerp(Vector((0.46, 0.13, HALF - 0.02)), bow_down).lerp(Vector((0.2, 0.3, 1.62)), up)
    build(grip, EASE_HAND, "rest", bow_up=Vector((-0.3, 0.08, 1.0)).lerp(Vector((0, 0, 1.0)), max(bow_down, up)), feet=feet, lean=0.02 + 0.2 * nod, nod=0.3 * nod, wind=wind, phase=0.2 + 1.2 * t)


def death_pose(t, facing=0):
    """He isn't there any more; and it takes his cloak a moment to find out."""
    P.whole(b)
    upright()
    line, down, wind, nod, hem, out = P.keyframes([
        (0.0, -0.5, 0.0, 0.2, -0.2, 0.0, 0.0), (0.1, -0.5, 0.0, 0.05, -0.35, 0.02, 0.0), (0.2, 0.05, 0.02, 0.1, 0.2, 0.0, 0.0), (0.4, 1.0, 0.0, 0.15, 0.4, -0.02, 0.1), (0.5, 1.9, -0.12, 0.05, 0.5, 0.0, 0.5),
        (0.6, 9.0, -0.55, 0.0, 0.6, 0.03, 0.9), (0.72, 9.0, -1.22, 0.1, 0.9, 0.05, 1.1), (0.8, 9.0, -1.3, 0.25, 1.0, 0.04, 1.1), (1.0, 9.0, -1.33, 0.05, 1.0, 0.04, 1.1)], t)
    f = min(t / 0.35, 1.0)
    build(Vector((0.4, 0.3, 1.1)).lerp(Vector((0.2, 0.42, 1.2)), f), Vector((0.24, -0.12, 1.15)).lerp(Vector((0.2, -0.42, 1.15)), f), "rest", feet=HANG, lift=down, lean=0.03 + 0.12 * max(nod, 0), nod=nod * 0.6, wind=wind, phase=t * 1.4, hem=hem,
          dropped=loose_bow(t, facing) if t > 0.05 else None, out=out)
    cloth = (m.team, G.fur, m.feather, tips)
    b._whole = b.parts
    kept = []
    for i, part in enumerate(b.parts):
        kind, mat, local, r0, r1, parent = part
        if parent is not b.ground and mat not in cloth and mat not in (G.lit, G.deep, m.paint):
            z = float(local[0][2] if kind == 3 else local[2, 3]) + 0.14 * math.sin(i * 12.9898)
            if z < line:
                continue
            if z < line + 0.22:
                part = (kind, G.lit, local, r0, r1, parent)
        elif line >= 9 and parent is not b.ground and mat in (G.lit, G.deep, m.paint) and out >= 1:
            continue
        kept.append(part)
    b.parts = kept


def loose_bow(t, facing):
    grip, up = P.let_go(t, facing, (0.4, 0.3, 1.1), (-0.3, 0.1, 1.0), 0.86, 0.86, when=0.05, down=0.42, out=0.66, along=0.3)
    flat = Vector((0, 0, 1)).cross(up)
    aim = flat.normalized() if flat.length > 0.35 else Vector((1, 0, 0)) - up * up.x
    return grip, up, aim.normalized()


death_pose.per_facing = True

stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 12, walk_pose)
P.render_anim(b, NAME + "_attack", 7, attack_pose)
P.render_anim(b, NAME + "_cast", 16, cast_pose)
if hasattr(C, "shoot_sheet"):
    C.shoot_sheet(b, NAME + "_rise", 54, rise_pose, 256, 6, P.SPAN, P.LOOK, 4, os.path.join(P.ROOT, "assets", "units"))
P.render_anim(b, NAME + "_death", 16, death_pose)
print("DONE")
