"""Gryphon: a great eagle-lion the Faedrel ride to war. A tawny lion's body and hind legs, the
chest, neck and head of a white eagle with a hooked gold beak and glowing teal eyes, scaled gold
eagle forelegs with black talons, vast wings of brown feathers banded in cream, a lion's tail
with a dark tuft. A team-coloured saddle cloth and neck band, its harness wound with living vine
and glowing leaves.

It flies from birth, so the walk is its flight. Renders the standing sprite plus three
animations:
  gryphon_walk    12 frames: a slow lift and a hard drive down, the wingtips always a moment behind.
  gryphon_attack  9 frames: up, a hang with its wings closing (2), the stoop (3), both feet through
                  whatever's there with its wings flung wide (4), a rake, and one great beat to get clear.
  gryphon_cast    8 frames: the screech, every feather up.
  gryphon_death   10 frames.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/gryphon.py [-- --still]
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

NAME = "gryphon"
C.reset_scene()
P.SPAN = 4.2                                             # room for its wings
m = F.Mats()
fur = C.material("lion_fur", (0.42, 0.25, 0.09), rough=0.85)
fur_dark = C.material("lion_fur_dark", (0.2, 0.11, 0.04), rough=0.9)
tawny = C.material("lion_tawny", (0.58, 0.36, 0.14), rough=0.85)
white_shade = C.material("eagle_shade", (0.58, 0.56, 0.52), rough=0.8)
silver = C.material("gryphon_silver", (0.75, 0.78, 0.85), metal=1.0, rough=0.25)
gaze = C.material("gryphon_gaze", (1.0, 0.7, 0.12), rough=0.2, emit=1.2)
white = C.material("eagle_white", (0.8, 0.78, 0.72), rough=0.75)
beak = C.material("beak_gold", (0.85, 0.55, 0.08), rough=0.35)
scale = C.material("leg_scale", (0.7, 0.48, 0.1), rough=0.5)
talon = C.material("talon", (0.03, 0.025, 0.02), rough=0.3)
feather = C.material("feather_brown", (0.16, 0.08, 0.03), rough=0.8)
feather_band = C.material("feather_band", (0.62, 0.55, 0.42), rough=0.8)
primary = C.material("primary", (0.075, 0.04, 0.022), rough=0.75)
neckring = C.material("gold_pale", (0.62, 0.44, 0.2), rough=0.8)
mouth = C.material("gryphon_mouth", (0.25, 0.03, 0.03), rough=0.6)
b = C.Builder("gryphon")
HIT = 0.45


def strand(mat, pts, radii, tip=True):
    """A run of rounded pieces through pts, tapering through radii."""
    for i in range(len(pts) - 1):
        last = tip and i == len(pts) - 2
        b.cone(mat, pts[i], pts[i + 1], radii[i], verts=8, radius2=0.004 if last else radii[i + 1], smooth=True)
        if not last:
            b.blob(mat, pts[i + 1], (radii[i + 1],) * 3)


def quill(q, way, long, wide, mat, end=None, face=(0, 0, 1), curl=0.1):
    """One feather from q along way: a flat blade with a point to it, lying with its face up; its last
    third in another colour if end is given."""
    face = Vector(face)
    F.blade(b, mat, q, way, long, wide, face=face, curl=curl)
    if end is not None:
        F.blade(b, end, q + way * long * 0.62 + face.normalized() * 0.012, way, long * 0.42, wide * 0.8, face=face, curl=curl)


def wings(root_at, beat, spread=1.0, fold=0.0, lag=None):
    """Both wings from the shoulders. beat -1 (down) .. 1 (up); the hand of the wing follows by lag (its
    own beat); fold sweeps them back along the body. Long dark primaries fingered at the tip and dipped
    in the team colour, barred secondaries, and three rows of coverts laid over them like slates."""
    lag = beat if lag is None else lag
    for s in (-1, 1):
        root = Vector((root_at.x, s * 0.2, root_at.z))
        up1, up2 = 0.75 * beat + 0.12, 0.95 * lag + 0.02
        back1, back2 = -0.3 + 1.1 * fold, 0.35 + 0.95 * fold

        def out(long, up, back):
            c = math.cos(up)
            return Vector((-math.sin(back) * c, s * math.cos(back) * c, math.sin(up))) * long * spread

        wrist = root + out(0.6, up1, back1)
        tip = wrist + out(0.5, up2, back2)
        trail = Vector((-1.0, 0.0, -0.10 - 0.3 * (lag - beat)))   # behind the wing, and a little down off one that's rising

        def top(way, along):                                  # which way a feather's upper side looks
            n = along.cross(way) * s
            return (n if n.length > 1e-3 else Vector((0, 0, 1))).normalized()
        strand(feather, [root, root.lerp(wrist, 0.5) + Vector((0.02, 0, 0.02)), wrist, tip], [0.105, 0.085, 0.066, 0.026], tip=False)
        hand, arm_ = (tip - wrist).normalized(), (wrist - root).normalized()
        for k in range(11):                                   # primaries, spread like fingers
            f = k / 10
            q = wrist.lerp(tip, 0.06 + 0.94 * f)
            way = (trail * (1.0 - 0.8 * f) + hand * (0.25 + 1.1 * f)).normalized()
            n = top(way, hand)
            quill(q - n * 0.004 * k, way, 0.56 + 0.26 * math.sin(0.4 + 1.9 * f), 0.074, primary if k % 2 else feather, m.team, face=n, curl=0.06)
        for k in range(12):                                   # secondaries along the arm
            f = k / 11
            q = root.lerp(wrist, 0.02 + 0.98 * f)
            way = (trail + arm_ * (0.10 + 0.34 * f)).normalized()
            n = top(way, arm_)
            quill(q - n * 0.003 * k, way, 0.54 + 0.06 * math.sin(f * 3), 0.072, primary if k % 2 else feather, feather_band, face=n, curl=0.06)
        for row, (long, wide, mats, gap) in enumerate(((0.36, 0.068, (fur_dark, feather), 16), (0.24, 0.06, (tawny, fur_dark), 18), (0.15, 0.055, (neckring, white), 20))):
            for k in range(gap):                              # coverts
                f = k / (gap - 1)
                x = f * 1.85
                along = arm_ if x < 1 else hand
                q = root.lerp(wrist, x) if x < 1 else wrist.lerp(tip, x - 1)
                way = (trail + (tip - root).normalized() * (0.1 + 0.6 * f)).normalized()
                n = top(way, along)
                quill(q + n * (0.05 + 0.028 * row) * (1 - 0.45 * f) - way * 0.03 * row, way, long * (1 - 0.32 * f), wide * (1 - 0.25 * f), mats[k % 2], face=n, curl=0.14)
        for k in range(12):                                   # and the shoulder it all grows out of
            a = k * 2.39996
            n = Vector((math.cos(a) * 0.7, s * 0.5 + 0.4 * math.sin(a), 0.9)).normalized()
            quill(root + Vector((n.x * 0.12, n.y * 0.08, n.z * 0.05 + 0.01)), (Vector((-1, 0.25 * s, -0.1)) + n * 0.12).normalized(), 0.2, 0.055, neckring if k % 3 else white, face=n)


def pelt(at, x0, x1, r0, r1, z0, z1, count, long, seed):
    """Short fur over the lion in it: tufts lying back along a barrel from x0 to x1."""
    rng = random.Random(seed)
    for k in range(count):
        f, a = (k + 0.5) / count, k * 2.39996
        n = Vector((0, math.cos(a), math.sin(a)))
        if n.z < -0.55:
            continue
        r = r0 + (r1 - r0) * f
        x, z = x0 + (x1 - x0) * f, z0 + (z1 - z0) * f
        q = at(x, n.y * r * 0.97, z + n.z * r * 0.97)
        e = at(x - long, n.y * (r + 0.03), z + n.z * (r + 0.03) - 0.02)
        quill(q, (e - q).normalized(), long * rng.uniform(0.8, 1.2), 0.045, (fur, tawny, fur_dark)[0 if k % 5 < 3 else (1 if k % 5 == 3 else 2)], face=n, curl=0.2)


def build(lift=0.0, pitch=0.0, beat=0.5, spread=1.0, head_back=0.0, gape=0.0, fore=None, hind=None, tail_sw=0.0,
          fold=0.0, lag=None, nod=0.0, ruff=0.0, open_=0.6):
    """The whole gryphon for one pose. lift raises it, pitch tilts the front up (+) or down; fore and hind
    are the forefoot and hind-foot offsets from the body (None: tucked in flight); fold sweeps the wings
    back; nod drops the beak; ruff raises the feathers of its neck; open_ spreads its talons."""
    with b.rebuild("all"):
        def at(x, y, z):  # a point on the body, pitched about its middle and lifted
            c, s_ = math.cos(pitch), math.sin(pitch)
            return Vector((x * c - (z - 0.75) * s_, y, 0.75 + x * s_ + (z - 0.75) * c + lift))

        # Lion's body: ribs, a tucked waist, heavy haunches; the feathered eagle chest in front.
        b.cone(fur, at(0.12, 0, 0.77), at(-0.3, 0, 0.77), 0.235, verts=16, radius2=0.185, smooth=True)
        b.blob(fur, at(-0.42, 0, 0.78), (0.27, 0.215, 0.215))
        b.blob(neckring, at(0.18, 0, 0.8), (0.27, 0.245, 0.27))
        for ring, (x, r, long) in enumerate(((0.22, 0.25, 0.24), (0.34, 0.235, 0.23), (0.45, 0.2, 0.2))):
            for k in range(13):                               # breast feathers, lying back like tiles
                a = (k + 0.5 * (ring % 2)) / 13 * math.tau
                n = Vector((0.0, math.cos(a), math.sin(a)))
                q = at(x, n.y * r * 0.88, 0.83 + 0.03 * ring + n.z * r)
                e = at(x - long, n.y * r * 1.02, 0.80 + n.z * r * 1.02)
                quill(q, (e - q).normalized(), long * 1.15, 0.082, (white if k % 3 else white_shade) if n.z < 0.35 + 0.3 * ring else neckring, face=n, curl=0.18)
        pelt(at, -0.24, -0.62, 0.2, 0.17, 0.775, 0.77, 110, 0.16, 4)
        # A mantle of leaves in the team colour over its back, hanging down its sides, on a silver harness.
        for row in range(4):
            for k in range(11):
                a = math.pi * (0.04 + 0.92 * (k + 0.5 * (row % 2)) / 10.5)
                n = Vector((0, math.cos(a), math.sin(a)))
                x = -0.3 + 0.1 * row
                r = 0.225 + 0.012 * row
                q = at(x, n.y * r, 0.775 + n.z * r)
                way = (Vector((-1.0, 0, 0)) + Vector((0, n.y * 0.55, -0.5 * abs(n.y)))).normalized()
                quill(q, way, 0.27 if (k + row) % 2 else 0.21, 0.078, m.leaf if (k * 3 + row * 5) % 7 == 0 else m.team, face=n, curl=0.24)
        b.ring(silver, at(0.06, 0, 0.78), 0.268, 0.018, axis="X")
        b.ring(silver, at(0.1, 0, 0.785), 0.272, 0.011, axis="X")
        for k in range(7):
            a = k * math.tau / 7 + 0.3
            b.blob(m.glow if k % 2 else silver, at(0.08, math.cos(a) * 0.285, 0.78 + math.sin(a) * 0.285), (0.034, 0.028, 0.028))
        # The neck, ruffed; the head, held low in flight and drawn back to scream.
        neck = at(0.45, 0, 0.97)
        head = at(0.72 - 0.2 * head_back, 0, 1.13 + 0.09 * head_back - 0.1 * nod)
        b.cone(white, neck, head, 0.175, verts=14, radius2=0.12, smooth=True)
        axis = (head - neck).normalized()
        upn = Vector((-axis.z, 0, axis.x))
        for ring, (f, r, long) in enumerate(((0.9, 0.112, 0.16), (0.62, 0.13, 0.2), (0.32, 0.152, 0.25), (0.0, 0.175, 0.3))):
            for k in range(14):
                a = (k + 0.5 * (ring % 2)) / 14 * math.tau
                n = upn * math.cos(a) + Vector((0, math.sin(a), 0))
                q = neck.lerp(head, f) + n * r * 0.8
                quill(q, (n * (0.42 + 0.7 * ruff) - axis).normalized(), long * (1 + 0.25 * ruff), 0.066, white if (k + ring) % 4 else white_shade, face=n, curl=0.22)
        b.blob(white, head, (0.15, 0.115, 0.12))
        dip = -0.12 - 0.45 * nod + 0.35 * max(pitch, 0.0) * 0.5
        fwd = Vector((math.cos(dip), 0, math.sin(dip)))
        top_ = Vector((-fwd.z, 0, fwd.x))

        def on(x, y, z):
            return head + fwd * x + Vector((0, y, 0)) + top_ * z

        # A great hooked beak.
        strand(beak, [on(0.08, 0, 0.025 + 0.02 * gape), on(0.2, 0, 0.035 + 0.03 * gape), on(0.29, 0, 0.0 + 0.02 * gape), on(0.305, 0, -0.085 + 0.01 * gape)], [0.078, 0.062, 0.042])
        strand(beak, [on(0.08, 0, -0.035), on(0.17, 0, -0.045 - 0.09 * gape), on(0.23, 0, -0.055 - 0.15 * gape)], [0.05, 0.036])
        if gape > 0.2:
            b.blob(mouth, on(0.13, 0, -0.02 - 0.03 * gape), (0.07, 0.045, 0.04 * gape))
        for s in (-1, 1):
            b.cone(white_shade, on(0.145, 0.05 * s, 0.05), on(-0.03, 0.112 * s, 0.1), 0.03, verts=8, radius2=0.02, smooth=True)     # a scowling brow
            b.blob(talon, on(0.075, 0.09 * s, 0.028), (0.032, 0.02, 0.022))
            b.blob(gaze, on(0.08, 0.1 * s, 0.03), (0.026, 0.02, 0.02))
            quill(on(-0.05, 0.07 * s, 0.08), (fwd * -0.8 + top_ * (0.55 + 0.4 * ruff) + Vector((0, 0.25 * s, 0))).normalized(), 0.3, 0.06, white, face=(0, s, 0.3))  # ears
            quill(on(-0.06, 0.09 * s, 0.05), (fwd * -1 + top_ * (0.15 + 0.4 * ruff) + Vector((0, 0.45 * s, 0))).normalized(), 0.26, 0.05, white_shade, face=(0, s, 0.5))
        for k in range(9):                                    # a crest, in the team colour, long plumes of it
            j = k // 3
            quill(on(0.03 - 0.055 * j, 0.034 * (k % 3 - 1), 0.1 - 0.008 * j), (fwd * -1 + top_ * (0.42 + 0.7 * ruff - 0.08 * j) + Vector((0, 0.2 * (k % 3 - 1), 0))).normalized(), 0.34 + 0.05 * j, 0.052, m.team, face=top_, curl=0.3)
        # Tail: a lion's, with a dark tuft.
        t0, t1 = at(-0.64, 0, 0.82), at(-0.9, 0.12 * tail_sw, 0.74)
        t2, t3 = at(-1.1, 0.3 * tail_sw, 0.82), at(-1.26, 0.46 * tail_sw, 0.98)
        strand(fur, [t0, t1, t2, t3], [0.05, 0.04, 0.035, 0.032], tip=False)
        way = (t3 - t2).normalized()
        for k in range(14):
            a = k * 2.39996
            n = Vector((0.0, math.cos(a), math.sin(a)))
            quill(t3 - way * 0.05 * (k % 3), (way + n * (0.22 + 0.25 * (k % 2))).normalized(), 0.3, 0.05, fur_dark if k % 3 else primary, face=n, curl=-0.15)
        # Legs: eagle forelegs with talons, lion hind legs with paws.
        for s in (-1, 1):
            hip = at(0.26, 0.17 * s, 0.68)
            ff = at(*fore[s]) if fore is not None else at(0.12, 0.17 * s, 0.42)
            knee = P.ik(hip, ff, 0.24, 0.26, at(0.7, 0.1 * s, 0.6) - at(0, 0, 0.7) if fore is None else (0.1, 0.35 * s, 0.6))
            strand(white, [hip, knee], [0.1, 0.06], tip=False)
            for k in range(9):                                # feathered to the knee
                a = k * 2.39996
                n = Vector((math.cos(a), math.sin(a), 0.1))
                quill(hip.lerp(knee, 0.1 + 0.09 * k) + n * 0.06, ((ff - hip).normalized() + Vector((-0.4, 0.1 * s, -0.1)) + n * 0.15).normalized(), 0.2, 0.06, white if k % 3 else white_shade, face=n)
            strand(scale, [knee, ff], [0.05, 0.04], tip=False)
            d = (ff - knee).normalized()
            side = Vector((0, 1, 0))
            grip = d.cross(side).normalized()                 # which way the claws close
            if grip.x < 0:
                grip = -grip
            for k in (-1, 0, 1):
                toe = ff + (d * 0.45 + grip * 0.75 + side * 0.65 * k * open_).normalized() * 0.115
                strand(scale, [ff, toe], [0.034, 0.026], tip=False)
                strand(talon, [toe, toe + (d * 0.8 + grip * 0.35 + side * 0.2 * k).normalized() * 0.055, toe + (d * 1.0 - grip * 0.25).normalized() * 0.135], [0.027, 0.02])
            back = ff + (d * 0.3 - grip * 0.8).normalized() * 0.07
            strand(talon, [back, back + (d * 0.9 - grip * 0.1).normalized() * 0.1], [0.027, 0.01])
            haunch = at(-0.46, 0.17 * s, 0.7)
            hf = at(*hind[s]) if hind is not None else at(-0.82, 0.17 * s, 0.5)
            hk = P.ik(haunch, hf, 0.27, 0.27, (0.6, 0.1 * s, 0.4))
            b.blob(fur, haunch, (0.18, 0.12, 0.19))
            for k in range(26):                               # its haunches, furred
                h, a = 1 - 2 * (k + 0.5) / 26, k * 2.39996
                r = math.sqrt(1 - h * h)
                n = Vector((r * math.cos(a), r * math.sin(a), h))
                if n.y * s > -0.3:
                    quill(haunch + Vector((n.x * 0.17, n.y * 0.115, n.z * 0.18)), (Vector((-0.8, 0, -0.75)) + n * 0.15).normalized(), 0.17, 0.05, (fur, tawny, fur_dark)[k % 3], face=n, curl=0.2)
            for k in range(6):                                # and feathering behind the hock
                quill(hk.lerp(hf, k / 6), (Vector((-0.7, 0.1 * s, -0.5))).normalized(), 0.12, 0.032, fur_dark if k % 2 else fur, face=(0, s, 0.2))
            strand(fur, [haunch, hk, hf], [0.13, 0.075, 0.05], tip=False)
            b.blob(fur_dark, hf + Vector((0.04, 0, -0.01)), (0.09, 0.062, 0.05))
        wings(at(0.12, 0, 0.98), beat, spread, fold, lag)


STAND_FORE = {1: (0.45, 0.17, 0.02), -1: (0.45, -0.17, 0.02)}
STAND_HIND = {1: (-0.55, 0.2, 0.02), -1: (-0.55, -0.2, 0.02)}


def stand_pose():
    """The portrait: hovering, wings raised."""
    build(lift=0.04, beat=0.62, lag=0.8, tail_sw=0.4)


def fly_pose(t):
    """Two thirds of each beat is the slow lift, one third the drive down: its body rises on it."""
    a = t * math.tau
    beat, lag = P.keyframes([(0.0, 0.95, 0.75), (0.12, 0.55, 0.95), (0.26, -0.35, 0.35), (0.36, -0.62, -0.5), (0.5, -0.25, -0.75), (0.68, 0.3, -0.25), (0.85, 0.8, 0.35), (1.0, 0.95, 0.75)], t)
    build(lift=0.04 - 0.07 * math.cos(a - 1.9), pitch=0.05 + 0.05 * math.sin(a - 1.0), beat=beat, lag=lag, spread=1.0 - 0.1 * math.sin(math.pi * max(t - 0.45, 0) / 0.55),
          tail_sw=0.5 * math.sin(a - 1.5), nod=0.1 * math.sin(a))


def feet(x, z, spread_=0.0):
    return {s: (x, (0.15 + spread_) * s, z) for s in (-1, 1)}


STOOP = [   # lift, pitch, beat, lag, fold, spread, head back, gape, fore (x, z), nod, ruff, talons open, tail
    (0.22, 0.05, 0.6, 0.5, 0.0, 1.0, 0.0, 0.0, (0.14, 0.42), 0.0, 0.0, 0.3, 0.0),
    (0.34, 0.30, 0.95, 0.6, 0.0, 1.0, 0.4, 0.2, (0.30, 0.40), 0.2, 0.3, 0.5, 0.5),      # it stands on the air
    (0.38, 0.12, 1.15, 1.3, 0.35, 0.95, 0.5, 0.5, (0.36, 0.44), 0.7, 0.5, 0.9, 0.8),    # and hangs there, wings closing
    (0.26, -0.18, 0.75, 1.0, 1.0, 0.95, -0.1, 0.8, (0.62, 0.50), 0.5, 0.3, 1.0, 0.2),   # the stoop
    (0.10, 0.42, 0.45, 0.75, -0.15, 1.08, 0.5, 1.0, (0.78, 0.52), 0.6, 1.0, 1.0, -0.6),  # talons in, wings flung wide to stop it
    (0.09, 0.30, -0.2, 0.35, -0.1, 1.08, 0.2, 0.9, (0.62, 0.30), 0.7, 0.8, 0.5, -0.8),   # it rakes down through
    (0.12, 0.16, -0.65, -0.45, 0.0, 1.05, 0.0, 0.5, (0.40, 0.26), 0.4, 0.4, 0.3, -0.4),  # one great beat to lift off
    (0.20, 0.10, -0.2, -0.75, 0.1, 0.95, 0.0, 0.2, (0.26, 0.34), 0.1, 0.1, 0.3, 0.0),
    (0.23, 0.06, 0.35, -0.1, 0.05, 0.95, 0.0, 0.0, (0.17, 0.40), 0.0, 0.0, 0.3, 0.2)]


def attack_pose(t):
    """It stoops: up, a hang, a drop with its wings shut, and both feet through whatever's there."""
    lift, pitch, beat, lag, fold, spread, back, gape, (x, z), nod, ruff, open_, tail = STOOP[int(round(t * len(STOOP)))]
    build(lift=lift - 0.18, pitch=pitch, beat=beat, lag=lag, fold=fold, spread=spread, head_back=back, gape=gape, fore=feet(x, z, 0.03 * open_), nod=nod, ruff=ruff, open_=open_, tail_sw=tail)


def cast_pose(t):
    """The screech: rear back, wings flung up, every feather up, then drive the head forward with the beak wide."""
    rear, gape, beat, ruff = P.keyframes([
        (0.0, 0.0, 0.0, 0.3, 0.0),
        (0.3, 1.0, 0.3, 1.0, 0.8),
        (0.45, -0.3, 1.0, 0.1, 1.0),
        (0.8, -0.2, 0.9, 0.25, 1.0),
        (1.0, 0.0, 0.0, 0.3, 0.0),
    ], t)
    build(lift=0.04, pitch=0.35 * rear, beat=beat, spread=1.0 + 0.06 * max(rear, 0), fold=-0.1 * ruff,
          head_back=max(rear, 0.0) - 0.6 * max(-rear, 0.0), gape=gape * 1.2, tail_sw=0.5 * rear, ruff=ruff)


def death_pose(t, facing=0):
    """Its wings are beaten up over its back by its own fall; it hits on its side, bounces, and one wing
    comes down after the rest of it."""
    drop, pitch, roll, beat, spread, gape, tail = P.keyframes([
        (0.00, 0.06, 0.00, 0.00, 0.3, 1.00, 0.0, 0.0), (0.10, 0.16, 0.30, 0.10, -0.6, 1.05, 1.0, 1.0), (0.25, 0.10, -0.15, 0.35, 0.9, 0.9, 0.8, -1.0), (0.42, 0.02, -0.35, 0.8, 1.45, 0.8, 0.6, 1.0),
        (0.56, -0.12, -0.10, 1.35, 1.5, 0.75, 0.5, 0.6), (0.66, -0.2, 0.05, 1.62, 0.6, 0.85, 0.9, -0.6), (0.76, -0.12, 0.0, 1.38, 0.9, 0.8, 0.4, 0.3), (0.88, -0.2, 0.0, 1.52, 0.35, 0.85, 0.3, 0.0), (1.00, -0.2, 0.0, 1.5, 0.3, 0.85, 0.3, 0.0)], t)
    build(lift=drop, pitch=pitch, beat=beat, spread=spread * (1.0 - 0.12 * min(roll, 1.0)), fold=0.45 * min(roll, 1.0), head_back=0.8 * max(pitch, 0.0) - 0.5 * min(roll, 1.0), gape=gape, tail_sw=tail)
    P.roll_over(b, facing, roll, 0.3, axis_z=0.75 + drop)
    x, y, z = b.tumble.location                        # the wing beneath it lies toward us: room for that
    b.tumble.location = (x, y + (0.24 if math.cos(facing * math.tau / C.DIRECTIONS) > -0.01 else -0.24) * min(roll, 1.0), z)


death_pose.per_facing = True


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 12, fly_pose)
P.render_anim(b, NAME + "_attack", 9, attack_pose)
P.render_anim(b, NAME + "_cast", 8, cast_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
