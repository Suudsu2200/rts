"""The Grey Hawk: bred at the Bestiary to be let off a fist at something and not miss. A storm-grey hunting hawk the size of a
man, lean as a knife: barred breast, black fingers to its wings, a steel hood cut back from the eyes and steel over its
talons. Its harness, the band across its wings and the long jesses streaming from its feet are in the player's colour.

  grey_hawk_walk    12 frames: three quick beats and a glide
  grey_hawk_attack   9 frames: it checks, tips, shuts its wings and drops; feet through; and up out of it
  grey_hawk_dive     4 frames: the long stoop, wings shut, shown while it's coming in fast (unit_feel.gd)
  grey_hawk_death   12 frames: hit, it spins down on one wing and goes in on its back; a wing comes down last

    python art/soft/render.py grey_hawk.py --frame 256
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

NAME = "grey_hawk"
P.SPAN = 3.7
C.reset_scene()
V = Vector
m = P.Mats()
slate = C.material("hawk_slate", (0.11, 0.13, 0.165), rough=0.75)
grey = C.material("hawk_grey", (0.21, 0.24, 0.29), rough=0.75)
ash = C.material("hawk_ash", (0.38, 0.42, 0.49), rough=0.8)
pale = C.material("hawk_pale", (0.76, 0.78, 0.8), rough=0.85)
black = C.material("hawk_black", (0.035, 0.04, 0.052), rough=0.6)
yellow = C.material("hawk_yellow", (0.85, 0.55, 0.06), rough=0.45)
eye = C.material("hawk_eye", (1.0, 0.62, 0.05), rough=0.2, emit=0.9)
steel = C.material("hawk_steel", (0.68, 0.72, 0.8), metal=0.5, rough=0.28)
b = C.Builder(NAME)
MID = 0.85


def quill(q, way, long, wide, mat, end=None, face=(0, 0, 1), curl=0.06):
    face = V(face)
    F.blade(b, mat, q, way, long, wide, face=face, curl=curl)
    if end is not None:
        F.blade(b, end, q + way * long * 0.66 + face.normalized() * 0.008, way, long * 0.38, wide * 0.85, face=face, curl=curl)


def wing(at, s, up1, up2, sweep, spread, tilt=0.0):
    """One wing. up1, up2: how far the arm and the hand are raised; sweep: 0 straight out, 1 shut along the body."""
    root = at(0.14, 0.12 * s, MID + 0.07)

    def out(long, up, back):
        c = math.cos(up)
        return V((-math.sin(back) * c, s * math.cos(back) * c, math.sin(up))) * long * spread
    wrist = root + out(0.46, up1, -0.5 + 1.0 * sweep)
    tip = wrist + out(0.5, up2, 0.3 + 1.1 * sweep)
    arm, hand = (wrist - root).normalized(), (tip - wrist).normalized()
    trail = V((-1.0, 0.0, -0.05 + tilt))

    def top(way, along):
        n = along.cross(way) * s
        return (n if n.length > 1e-3 else V((0, 0, 1))).normalized()
    P.strand(b, slate, [root, wrist, tip], [0.075, 0.052, 0.018], tip=False)
    for k in range(9):                                                        # the long black fingers
        f = k / 8
        q = wrist.lerp(tip, 0.05 + 0.95 * f)
        way = (trail * (1.0 - 0.86 * f) + hand * (0.2 + 1.25 * f)).normalized()
        n = top(way, hand)
        quill(q - n * 0.004 * k, way, 0.43 + 0.24 * math.sin(0.5 + 1.8 * f), 0.066, grey if k < 4 else slate, black, face=n)
    for k in range(9):
        f = k / 8
        q = root.lerp(wrist, 0.04 + 0.96 * f)
        way = (trail + arm * (0.08 + 0.3 * f)).normalized()
        n = top(way, arm)
        quill(q - n * 0.003 * k, way, 0.42 + 0.04 * f, 0.068, ash if k % 2 else grey, slate, face=n)
    for row, (long, mats, gap) in enumerate(((0.26, (m.team, m.team), 15), (0.17, (grey, slate), 16), (0.11, (slate, slate), 14))):   # and the band
        for k in range(gap):
            f = k / (gap - 1)
            x = f * 1.8
            along = arm if x < 1 else hand
            q = root.lerp(wrist, x) if x < 1 else wrist.lerp(tip, x - 1)
            way = (trail + (tip - root).normalized() * (0.1 + 0.55 * f)).normalized()
            n = top(way, along)
            quill(q + n * (0.03 + 0.022 * row) * (1 - 0.4 * f), way, long * (1 - 0.35 * f), 0.058 * (1 - 0.25 * f), mats[k % 2], face=n, curl=0.12)


def build(lift=0.0, pitch=0.0, roll=0.0, beat=0.4, hand=None, sweep=0.0, spread=1.0, feet=(-0.3, 0.55), grip=0.4, look=0.0, gape=0.0, fan=0.4, wind=0.6, phase=0.0, uneven=0.0):
    """feet: where they are, ahead and up; tucked back in flight. fan: how wide its tail is. wind: how far its jesses stream."""
    with b.rebuild("all"):
        cp, sp, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(roll), math.sin(roll)

        def at(x, y, z):
            z -= MID
            y, z = y * cr - z * sr, y * sr + z * cr
            return V((x * cp - z * sp, y, MID + lift + x * sp + z * cp))
        # The body, a teardrop; and the feathers on it.
        b.cone(grey, at(0.24, 0, MID + 0.02), at(-0.36, 0, MID), 0.15, verts=16, radius2=0.07, smooth=True)
        b.blob(grey, at(0.2, 0, MID + 0.01), (0.2, 0.16, 0.165))
        for ring in range(7):
            f = ring / 6
            x, r = 0.36 - 0.66 * f, 0.125 + 0.05 * math.sin(math.pi * min(f * 1.4, 1)) - 0.07 * f
            for k in range(12):
                a = (k + 0.5 * (ring % 2)) * math.tau / 12
                ny, nz = math.cos(a), math.sin(a)
                q, e = at(x, ny * r, MID + nz * r), at(x - 0.2, ny * r * 1.08, MID + nz * r * 1.05)
                under = nz < 0.15
                quill(q, (e - q).normalized(), 0.2, 0.07, (pale if ring % 2 else ash) if under else (slate if (k + ring) % 3 else grey), face=e - at(x - 0.2, 0, MID), curl=0.16)
        for k in range(9):                                                     # its harness: a strap round the breast, and a cloth over the back
            a = math.pi * (0.08 + 0.84 * k / 8)
            q = at(0.12, math.cos(a) * 0.17, MID + 0.01 + math.sin(a) * 0.17)
            e = at(-0.24, math.cos(a) * 0.15, MID + math.sin(a) * 0.145)
            quill(q, (e - q).normalized(), 0.38, 0.085, m.team, face=q - at(0.12, 0, MID), curl=0.05)
        strap = [at(0.16, math.cos(k * math.tau / 14) * 0.175, MID + 0.01 + math.sin(k * math.tau / 14) * 0.178) for k in range(15)]
        P.strand(b, steel, strap, [0.017] * 15, tip=False)
        b.blob(steel, at(0.19, 0, MID - 0.165), (0.035, 0.045, 0.03))
        # The head, in its steel hood.
        neck, head = at(0.32, 0, MID + 0.06), at(0.47, 0, MID + 0.12 - 0.04 * look)
        b.cone(ash, neck, head, 0.13, verts=14, radius2=0.09, smooth=True)
        dip = pitch * 0.45 - 0.15 - look
        fwd = V((math.cos(dip), 0, math.sin(dip)))
        up = V((-fwd.z, 0, fwd.x))

        def on(x, y, z):
            return head + fwd * x + V((0, y, 0)) + up * z
        b.blob(ash, head, (0.115, 0.095, 0.095))
        b.blob(steel, on(-0.015, 0, 0.03), (0.105, 0.088, 0.08))
        b.cone(steel, on(0.04, 0, 0.085), on(0.135, 0, 0.045), 0.032, verts=8, radius2=0.018, smooth=True)
        for k in range(3):                                                     # a short plume on it
            quill(on(-0.03 - 0.03 * k, 0, 0.1), (fwd * -1 + up * (0.55 - 0.18 * k)).normalized(), 0.25 - 0.02 * k, 0.05, m.team, face=(0, 1, 0.05))
        P.strand(b, yellow, [on(0.08, 0, 0.018), on(0.145, 0, 0.018 + 0.01 * gape), on(0.17, 0, -0.012)], [0.042, 0.034, 0.024], tip=False)
        P.strand(b, black, [on(0.15, 0, 0.008), on(0.183, 0, -0.03), on(0.178, 0, -0.068)], [0.03, 0.022])
        P.strand(b, yellow, [on(0.08, 0, -0.022), on(0.14, 0, -0.03 - 0.06 * gape)], [0.03, 0.012])
        for s in (-1, 1):
            b.blob(black, on(0.06, 0.07 * s, 0.018), (0.03, 0.02, 0.022))
            b.blob(eye, on(0.066, 0.079 * s, 0.02), (0.021, 0.014, 0.017))
            b.cone(steel, on(0.095, 0.052 * s, 0.05), on(-0.02, 0.092 * s, 0.05), 0.017, verts=8, radius2=0.012, smooth=True)
        # Tail: barred, a fan that opens.
        root = at(-0.34, 0, MID)
        back = (at(-1, 0, MID) - at(0, 0, MID)).normalized()
        n_ = (at(0, 0, MID + 1) - at(0, 0, MID)).normalized()
        side = (at(0, 1, MID) - at(0, 0, MID)).normalized()
        for k in range(9):
            f = k / 4 - 1
            way = (back + side * f * (0.12 + 0.62 * fan)).normalized()
            q = root + side * 0.03 * f - n_ * 0.006 * abs(k - 4)
            quill(q, way, 0.62 - 0.05 * abs(f), 0.07, ash if k % 2 else grey, black, face=n_, curl=0.02)
            F.blade(b, slate, q + way * 0.24 + n_ * 0.006, way, 0.13, 0.066, face=n_, curl=0.0)
        # Feet, with steel over the claws; and what trails from them.
        for s in (-1, 1):
            hip = at(-0.02, 0.085 * s, MID - 0.1)
            foot = at(feet[0], 0.085 * s, feet[1])
            knee = P.ik(hip, foot, 0.17, 0.2, at(1, 0.1 * s, MID + 0.3) - at(0, 0, MID))
            P.strand(b, pale, [hip, knee], [0.075, 0.045], tip=False)
            for k in range(5):
                a = k * 2.4
                quill(hip.lerp(knee, 0.12 * k), ((knee - hip).normalized() + V((-0.25, 0.15 * math.cos(a), 0))).normalized(), 0.17, 0.05, pale if k % 2 else ash, face=(math.sin(a), math.cos(a), 0.2))
            P.strand(b, yellow, [knee, foot], [0.03, 0.024], tip=False)
            d = (foot - knee).normalized()
            g = d.cross(V((0, 1, 0))).normalized()
            g = -g if (g.x < 0) else g
            for k in (-1, 0, 1):
                toe = foot + (d * 0.45 + g * (0.85 * grip + 0.1) + V((0, 0.6 * k * (0.3 + grip), 0))).normalized() * 0.085
                P.strand(b, yellow, [foot, toe], [0.021, 0.017], tip=False)
                P.strand(b, steel, [toe, toe + (d * 0.7 + g * 0.4).normalized() * 0.045, toe + (d * 1.0 - g * 0.2).normalized() * 0.105], [0.021, 0.014])
            rear = foot + (d * 0.3 - g * 0.8).normalized() * 0.05
            P.strand(b, steel, [rear, rear + (d * 0.9 - g * 0.1).normalized() * 0.08], [0.02, 0.006])
            pts = []
            for q in range(7):
                f = q / 6
                ripple = 0.05 * math.sin(f * 7 - phase * math.tau * 2 + s) * f
                pts.append(foot - d * 0.05 + V((-wind * 0.62 * f, 0.03 * s * f + ripple, ripple * 0.7 - (1 - wind) * 0.4 * f)))
            for p, q in zip(pts, pts[1:]):
                e = (q - p)
                F.blade(b, m.team, p - e * 0.15, e.normalized(), e.length * 1.5, 0.042, face=(0, 0.4, 1), curl=0.0)
        hand = beat if hand is None else hand
        for s in (-1, 1):
            wing(at, s, 0.85 * beat + 0.08 + s * roll * 0.9 + uneven * s, 0.95 * hand + s * roll * 0.9 + uneven * s, sweep, spread)


def fly_pose(t):
    """Two beats, and then it holds them out and slides."""
    beat, hand, spread, lift = P.keyframes([(0.0, 0.8, 0.45, 1.0, 0.0), (0.1, -0.35, 0.35, 1.0, 0.03), (0.18, -0.6, -0.6, 1.0, 0.06), (0.32, 0.85, 0.3, 0.92, 0.03), (0.42, -0.35, 0.4, 1.0, 0.05), (0.5, -0.6, -0.6, 1.0, 0.09),
                                            (0.64, 0.25, 0.0, 1.0, 0.1), (0.75, 0.14, 0.2, 1.04, 0.07), (0.88, 0.2, 0.24, 1.03, 0.03), (1.0, 0.8, 0.45, 1.0, 0.0)], t)
    build(lift=lift, pitch=0.03, beat=beat, hand=hand, spread=spread, fan=0.25 + 0.2 * (t > 0.6), phase=t, wind=0.95)


#       lift pitch  beat  hand sweep spread feet          grip look gape fan
STOOP = [(0.0, 0.05, 0.3, 0.3, 0.0, 1.0, (-0.25, 0.6), 0.4, 0.0, 0.0, 0.4), (0.1, 0.4, 0.95, 0.7, 0.0, 1.0, (0.0, 0.5), 0.6, 0.35, 0.3, 0.9), (0.16, 0.1, 1.05, 1.2, 0.35, 0.95, (0.1, 0.52), 0.8, 0.6, 0.5, 0.6),
         (0.06, -0.55, 0.45, 0.75, 1.0, 0.9, (0.2, 0.62), 1.0, 0.1, 0.8, 0.1), (-0.08, 0.55, 0.75, 1.0, -0.15, 1.08, (0.52, 0.55), 1.0, 0.7, 1.0, 1.0), (-0.08, 0.4, 0.0, 0.6, -0.1, 1.08, (0.42, 0.4), 0.5, 0.7, 0.8, 1.0),
         (-0.02, 0.28, -0.6, -0.35, 0.0, 1.05, (0.2, 0.42), 0.3, 0.3, 0.3, 0.8), (0.04, 0.16, 0.1, -0.6, 0.05, 1.0, (0.0, 0.5), 0.3, 0.1, 0.0, 0.5), (0.03, 0.08, 0.6, 0.2, 0.0, 1.0, (-0.15, 0.56), 0.4, 0.0, 0.0, 0.4)]


def attack_pose(t):
    k = int(round(t * 9))
    lift, pitch, beat, hand, sweep, spread, feet, grip, look, gape, fan = STOOP[min(k, 8)]
    build(lift, pitch, 0.0, beat, hand, sweep, spread, feet, grip, look, gape, fan, 0.7, t)


def dive_pose(t):
    """Shut like a knife."""
    a = t * math.tau
    build(0.0, -0.22, 0.05 * math.sin(a), 0.1 + 0.03 * math.sin(a), 0.16, 0.92 + 0.03 * math.cos(a), 0.95, (-0.28, 0.68), 0.2, -0.1, 0.0, 0.05, 1.0, t)


LANDS = 0.5


def death_pose(t, facing=0):
    drop, pitch, roll, beat, hand, sweep, gape, fan, uneven = P.keyframes([
        (0.0, 0.0, 0.1, 0.0, 0.5, 0.4, 0.0, 0.5, 0.6, 0.0), (0.1, 0.05, 0.5, 0.5, 0.8, 0.6, 0.0, 1.0, 1.0, 0.4), (0.25, 0.0, 0.0, 1.5, 0.7, 0.9, 0.2, 0.8, 0.8, 0.5), (0.4, -0.1, -0.5, 2.6, 0.6, 0.9, 0.3, 0.6, 0.6, 0.3),
        (LANDS, -0.68, -0.12, 3.0, 0.25, 0.6, 0.1, 1.0, 0.9, 0.2), (0.6, -0.58, 0.05, 3.1, 0.0, 0.5, 0.15, 0.6, 0.6, 0.25), (0.7, -0.68, 0.0, 3.14, -0.12, 0.3, 0.25, 0.4, 0.4, 0.3), (0.85, -0.69, 0.0, 3.14, -0.16, -0.1, 0.35, 0.3, 0.3, 0.0), (1.0, -0.69, 0.0, 3.14, -0.18, -0.16, 0.4, 0.3, 0.3, 0.0)], t)
    turned = min(roll / math.pi, 1.0)
    sweep, wide = sweep + 0.55 * turned, 1.0 - 0.2 * turned
    build(drop, pitch, roll, beat * (1 - 0.6 * turned), hand * (1 - 0.6 * turned), sweep, wide, (-0.05, 0.5), 0.9 * (1 - 0.4 * t), 0.3, gape, fan, 0.6 * (1 - turned), t, 0.0)


build(lift=0.02, pitch=0.12, beat=0.5, hand=0.42, fan=0.5, wind=0.5, phase=0.1)
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 12, fly_pose)
P.render_anim(b, NAME + "_attack", 9, attack_pose)
P.render_anim(b, NAME + "_dive", 4, dive_pose)
P.render_anim(b, NAME + "_death", 12, death_pose)
print("DONE")
