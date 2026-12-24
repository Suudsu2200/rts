"""Dire Wolf: a great silver-black wolf in a bristling coat, a rune of the Faedrel burning on
each flank. Deep chest, lean waist, long legs, a heavy mane and a line of raised hackles in the team
colour behind a braided collar, a broad head with pricked ears and glowing eyes, a plume of a tail.
Every tuft of the coat is its own piece, laid along the lie of the fur (coat, below).

Renders the standing sprite plus three animations:
  wolf_walk    12 frames: a bounding gallop. Back legs land and drive, it flies stretched out, the
               front pair land and roll over, and it flies again gathered up, back arched. A foot on
               the ground moves back exactly as fast as the wolf goes forward (STRIDE), so none slide.
  wolf_attack  8 frames: crouched and snarling, the spring with jaws wide, the snap (frame 4),
               and its head wrenched one way and the other.
  wolf_death   8 frames: its legs go, it rolls onto its side and stretches out still.

With --upgraded (the Hollow's Blood Moon) its eyes and rune burn blood-red; the sheets are named
wolf_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/wolf.py [-- --upgraded]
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
NAME = "wolf_up" if UPGRADED else "wolf"

C.reset_scene()
m = F.Mats()
if UPGRADED:
    glow = C.material("wolf_rune_blood", (1.0, 0.035, 0.015), rough=0.3, emit=1.5)
    glow_hot = C.material("wolf_eye_blood", (1.0, 0.16, 0.06), rough=0.3, emit=1.9)
else:
    glow = C.material("wolf_rune", (0.02, 0.75, 0.62), rough=0.3, emit=1.0)
    glow_hot = C.material("wolf_eye", (0.06, 1.0, 0.78), rough=0.3, emit=1.35)
dark = C.material("wolf_dark", (0.022, 0.023, 0.03), rough=0.95)
fur = C.material("wolf_fur", (0.052, 0.055, 0.07), rough=0.9)
mid = C.material("wolf_fur_mid", (0.1, 0.105, 0.13), rough=0.9)
silver = C.material("wolf_silver", (0.25, 0.265, 0.32), rough=0.85)
pale = C.material("wolf_pale", (0.36, 0.36, 0.38), rough=0.9)
nose = C.material("wolf_nose", (0.008, 0.008, 0.01), rough=0.35)
mouth = C.material("wolf_mouth", (0.22, 0.015, 0.02), rough=0.5)
fang = C.material("wolf_fang", (0.8, 0.76, 0.65), rough=0.35)

b = C.Builder("wolf")
whole = b.pivot("whole", (0, 0, 0))

SHOULDER_X, HIP_X, LEG_Y = 0.32, -0.34, 0.135
STAND = {(s, end): ((SHOULDER_X + 0.05) if end == "front" else (HIP_X - 0.04), LEG_Y * s * 1.1, 0.0)
         for s in (P.L, P.R) for end in ("front", "back")}
REACH = 0.4       # how far a foot lands ahead of its rest, and leaves behind it
GROUND = 0.28     # how much of the stride each foot is down
STRIDE = 2 * REACH / GROUND


def build(feet, pitch=0.0, lift=0.0, head=(0.0, 0.0), jaw=0.0, tail=0.0, stretch=0.0, bow=0.0, turn=0.0, ears=0.0, hackles=0.0):
    """The whole wolf. feet: (side, end) -> foot point; pitch tips the body (nose down > 0); lift
    raises it; head = (raise, reach); jaw opens the mouth (0..1); tail swings it up; stretch
    lengthens the body; bow arches the back (> 0) or hollows it; turn swings the head to its left;
    ears lays them back; hackles raises its fur."""
    rng = random.Random(7)
    lean = Euler((0.0, pitch, 0.0)).to_quaternion()

    def at(x, y, z):
        """A point on the body: stretched along it, arched, pitched about its middle, lifted."""
        x = x * (1.0 + 0.13 * stretch)
        p = Vector((x, y, z - 0.7 + 0.13 * bow * (1.0 - min((x / 0.42) ** 2, 1.6))))
        p.rotate(lean)
        return p + Vector((0.0, 0.0, 0.7 + lift))

    def coat(center, radii, count, length, mats, thick=0.045, lie=1.0, low=-0.75):
        """Tufts of fur all over an ellipsoid, lying back along the body, each a little different."""
        cx, cy, cz = center
        for k in range(count):
            h = 1.0 - (1.0 - low) * (k + 0.5) / count
            a = k * 2.39996 + rng.uniform(-0.2, 0.2)
            r = math.sqrt(1.0 - h * h)
            n = Vector((r * math.cos(a), r * math.sin(a), h))
            root = Vector((cx + n.x * radii[0] * 0.93, cy + n.y * radii[1] * 0.93, cz + n.z * radii[2] * 0.93))
            way = n * (0.45 + 0.5 * hackles) + Vector((-1.0 * lie, 0.0, -0.28 * (1.0 - max(n.z, 0.0))))
            tip = root + way.normalized() * length * rng.uniform(0.75, 1.25)
            tone = mats[min(int(len(mats) * (0.5 * (n.z + 1.0) * 0.75 + rng.uniform(0.0, 0.25))), len(mats) - 1)]
            b.cone(tone, at(*root), at(*tip), thick * rng.uniform(0.85, 1.15), verts=6)

    def rune(x, strokes, side, zc, r, size):
        """A glyph burning through the coat: strokes of (along, up) points, -1..1, wrapped round it."""
        for line in strokes:
            pts = []
            for u, v in line:
                a = 0.92 - 0.6 * v
                pts.append(at(x + u * size, side * r * math.sin(a), zc + r * 1.12 * math.cos(a)))
            for p, q in zip(pts, pts[1:]):
                b.rod(glow, p, q, 0.019, verts=6)
                b.blob(glow, q, (0.019,) * 3)

    with b.under(whole), b.rebuild("all"):
        # Body: deep chest, tucked waist, lean hips.
        b.blob(fur, at(0.26, 0, 0.73), (0.27, 0.2, 0.24))
        b.blob(fur, at(-0.04, 0, 0.75), (0.3, 0.155, 0.165))
        b.blob(fur, at(-0.32, 0, 0.75), (0.2, 0.165, 0.175))
        coat((0.26, 0, 0.73), (0.27, 0.2, 0.24), 105, 0.21, [silver, mid, mid, fur, dark, mid], 0.034)
        coat((-0.05, 0, 0.75), (0.26, 0.155, 0.165), 70, 0.2, [silver, mid, fur, dark, dark, mid], 0.031)
        coat((-0.33, 0, 0.75), (0.2, 0.165, 0.175), 72, 0.21, [mid, silver, mid, fur, dark, mid], 0.033)
        for k in range(8):                                                          # pale fur of the chest
            p = Vector((0.4 + 0.03 * (k % 2), (k - 3.5) * 0.045, 0.66 - 0.02 * (k % 3)))
            b.cone(pale, at(*p), at(p.x - 0.02, p.y * 1.1, p.z - 0.2), 0.045, verts=6)
        # One rune on each flank.
        for s in (P.L, P.R):
            rune(-0.12, [[(-1, 0), (0, 1), (1, 0), (0, -1), (-1, 0)], [(-1.5, 0), (-1, 0)], [(1, 0), (1.5, 0)], [(0, 0.45), (0, -0.45)]], s, 0.76, 0.205, 0.17)
        # Neck, collar and mane.
        hx, hz = 0.63 + head[1], 0.98 + head[0]
        hd = at(hx, 0, hz)
        base = at(0.36, 0, 0.82)
        neck = hd + Vector((-0.05, 0, -0.03))
        b.cone(fur, base, neck, 0.2, verts=14, radius2=0.125, smooth=True)
        axis = (neck - base).normalized()
        up = Vector((-axis.z, 0, axis.x))
        for ring, (f, r, count, long) in enumerate(((0.95, 0.125, 14, 0.2), (0.68, 0.15, 16, 0.24), (0.4, 0.17, 18, 0.27), (0.1, 0.19, 20, 0.29))):
            for k in range(count):
                a = (k + 0.5 * (ring % 2)) / count * math.tau
                out = up * math.cos(a) + Vector((0, math.sin(a), 0))
                p = base.lerp(neck, f) + out * r * 0.85
                crown = math.cos(a) > 0.45
                tone = m.team if crown and ring > 0 and (k + ring) % 4 else (pale if math.cos(a) < -0.5 else (silver if (k + ring) % 3 else mid))
                b.cone(tone, p, p + (out * (0.62 + 0.5 * hackles) - axis * 0.9).normalized() * long * rng.uniform(0.85, 1.15), 0.04, verts=6)
        b.ring(m.team, base.lerp(neck, 0.8), 0.142, 0.034, axis="X")
        # Hackles in the team colour, standing along its spine.
        for k in range(15):
            x = 0.27 - k * 0.05
            top = 0.955 - 0.05 * min(max((0.2 - x) / 0.3, 0.0), 1.0)
            y = 0.034 * (k % 3 - 1)
            b.cone(m.team, at(x, y, top - 0.03), at(x - 0.12, y * 1.6, top + 0.15 + 0.09 * hackles - 0.005 * k), 0.036, verts=6)
        # The head.
        ha = pitch * 0.4
        fwd = Vector((math.cos(ha) * math.cos(turn), math.sin(turn), -math.sin(ha) - 0.1)).normalized()
        left = Vector((-math.sin(turn), math.cos(turn), 0.0))
        top_ = fwd.cross(left)

        K = 1.22                                     # its head is modelled small, then sized to fit

        def on(x, y, z):
            return hd + (fwd * x + left * y + top_ * z) * K

        b.blob(fur, hd, (0.145 * K, 0.135 * K, 0.12 * K))
        b.blob(mid, on(0.04, 0, 0.045), (0.11 * K, 0.1 * K, 0.075 * K))
        b.cone(mid, on(0.06, 0, 0.0), on(0.27, 0, -0.035), 0.098 * K, verts=14, radius2=0.062 * K, smooth=True)     # muzzle
        b.blob(mid, on(0.27, 0, -0.035), (0.062 * K, 0.062 * K, 0.055 * K))
        b.cone(dark, on(0.08, 0, 0.075), on(0.29, 0, 0.005), 0.034 * K, verts=8, radius2=0.03 * K, smooth=True)     # its bridge
        b.blob(nose, on(0.315, 0, -0.01), (0.03 * K, 0.036 * K, 0.028 * K))
        drop = 0.62 * jaw
        jaw_dir = fwd * math.cos(drop) - top_ * math.sin(drop)
        hinge = on(0.05, 0, -0.065)
        b.cone(pale, hinge, hinge + jaw_dir * 0.21 * K, 0.062 * K, verts=12, radius2=0.034 * K, smooth=True)
        if jaw > 0.2:
            b.cone(mouth, on(0.07, 0, -0.05), hinge + jaw_dir * 0.19 * K + top_ * 0.025, 0.045 * K, verts=10, radius2=0.026 * K, smooth=True)
            for s in (-1, 1):
                for x, long in ((0.27, 0.085), (0.22, 0.04), (0.17, 0.045)):
                    b.cone(fang, on(x, 0.034 * s, -0.065), on(x + 0.005, 0.036 * s, -0.065 - long), 0.016 * K, verts=6)
                for x, long in ((0.195, 0.07), (0.14, 0.035)):
                    q = hinge + (jaw_dir * x + left * 0.03 * s + top_ * 0.02) * K
                    b.cone(fang, q, q + top_ * long * K, 0.014 * K, verts=6)
        for s in (P.L, P.R):
            b.blob(dark, on(0.095, 0.078 * s, 0.04), (0.05 * K, 0.04 * K, 0.034 * K))
            b.blob(glow_hot, on(0.115, 0.083 * s, 0.046), (0.038 * K, 0.03 * K, 0.025 * K))
            b.cone(silver, on(0.13, 0.05 * s, 0.085), on(0.02, 0.12 * s, 0.1), 0.026 * K, verts=6)                 # brow
            b.cone(glow, on(0.09, 0.1 * s, 0.035), on(-0.05, 0.145 * s, 0.05), 0.017 * K, verts=6)                 # a mark swept back from the eye
            for k in range(4):                                                                              # cheek ruff
                p = on(-0.0 - 0.02 * k, 0.1 * s, 0.03 - 0.045 * k)
                b.cone((silver, mid, pale, pale)[k], p, p - fwd * 0.17 + left * 0.08 * s - top_ * 0.035 * k, 0.045 * K, verts=6)
            e0 = on(-0.035, 0.08 * s, 0.09)
            e1 = e0 + (left * (0.035 + 0.02 * ears) * s + top_ * (0.17 - 0.085 * ears) - fwd * (0.02 + 0.11 * ears)) * K
            b.cone(dark, e0, e1, 0.058 * K, verts=8)
            b.cone(mid, e0 + fwd * 0.024, e0.lerp(e1, 0.8) + fwd * 0.014, 0.036 * K, verts=8)
        # Tail: a plume.
        t0 = at(-0.48, 0, 0.8)
        pts = [t0 + Vector((-0.5 * a, 0.05 * math.sin(3 * a) * (1 + turn), (-0.24 + 0.5 * tail) * a - 0.14 * a * a * (1.0 - tail))) for a in (k / 6 for k in range(7))]
        for k in range(6):
            r = 0.05 + 0.055 * math.sin((k + 1) / 7 * math.pi)
            b.blob(fur, pts[k], (r,) * 3)
            d = (pts[k + 1] - pts[k]).normalized()
            u2 = Vector((-d.z, 0, d.x))
            for j in range(11):
                a = (j + 0.5 * (k % 2)) / 11 * math.tau
                out = u2 * math.cos(a) + Vector((0, math.sin(a), 0))
                p = pts[k] + out * r * 0.75
                tone = pale if k == 5 else (silver if k == 4 else ((dark if math.cos(a) < 0 else mid) if (j + k) % 3 else silver))
                b.cone(tone, p, p + (d + out * 0.42).normalized() * 0.22 * rng.uniform(0.8, 1.2), 0.034, verts=6)
        # Legs: shoulder or hip to elbow or knee, to hock, to paw.
        for (s, end), foot in feet.items():
            front = end == "front"
            top = at(SHOULDER_X if front else HIP_X, s * LEG_Y, 0.68)
            foot = Vector(foot)
            swing = min(max((foot.x - top.x) * 0.35, -0.12), 0.12)
            ankle = foot + Vector((-0.02 if front else -0.07 + swing * 0.3, 0, 0.13 if front else 0.19))
            knee = P.ik(top, ankle, 0.33 if front else 0.31, 0.31 if front else 0.29, Vector((-0.5, 0, 0)) if front else Vector((0.6, 0, 0)))
            thick = 0.098 if front else 0.125
            b.blob(fur, top, (thick, 0.075, thick * 1.25))
            b.cone(fur, top, knee, thick * 0.88, verts=10, radius2=0.054, smooth=True)
            b.blob(fur, knee, (0.054,) * 3)
            b.cone(dark, knee, ankle, 0.052, verts=10, radius2=0.034, smooth=True)
            b.blob(dark, ankle, (0.036,) * 3)
            b.cone(dark, ankle, foot + Vector((0.005, 0, 0.03)), 0.034, verts=8, radius2=0.034, smooth=True)
            for k in range(5):                                                      # feathering down the back of it
                p = top.lerp(knee, 0.1 + 0.2 * k) + Vector((-0.045, 0.03 * s, 0))
                b.cone((mid, silver, mid, fur, mid)[k], p, p + Vector((-0.12, 0.025 * s, -0.1)), 0.04, verts=6)
            if front:
                b.ring(glow, knee.lerp(ankle, 0.72), 0.047, 0.013, axis="Z")          # a band of light at the wrist
            b.blob(mid, foot + Vector((0.045, 0, 0.032)), (0.075, 0.056, 0.036))
            for k in (-1, 0, 1):
                b.cone(nose, foot + Vector((0.1, k * 0.028, 0.03)), foot + Vector((0.155, k * 0.034, 0.004)), 0.014, verts=5)


def upright():
    whole.location = (0, 0, 0)
    whole.rotation_euler = (0, 0, 0)


def stand_pose():
    upright()
    build(STAND, head=(0.02, 0.0), tail=0.15)


def bump(t, at, wide):
    """1 at `at`, falling smoothly to 0 `wide` away, round and round the stride."""
    d = abs((t - at + 0.5) % 1.0 - 0.5) / wide
    return 0.0 if d >= 1.0 else 0.5 + 0.5 * math.cos(d * math.pi)


# When each foot lands. Back pair, a flight; front pair, a longer flight.
LANDS = {(P.L, "back"): 0.0, (P.R, "back"): 0.07, (P.L, "front"): 0.45, (P.R, "front"): 0.54}


def walk_pose(t):
    upright()
    out, gathered = bump(t, 0.41, 0.3), bump(t, 0.92, 0.28)     # the two flights
    feet = {}
    for key, rest in STAND.items():
        k = (t - LANDS[key]) % 1.0
        if k < GROUND:
            x, z = REACH * (1.0 - 2.0 * k / GROUND), 0.0
        else:
            f = (k - GROUND) / (1.0 - GROUND)
            x = -REACH * math.cos(f * math.pi) * (1.0 + 0.22 * math.sin(f * math.pi * 2) * -1)
            z = (0.27 if key[1] == "front" else 0.23) * math.sin(f * math.pi) ** 0.8
        feet[key] = (rest[0] + x, rest[1], z)
    build(feet, pitch=-0.13 * bump(t, 0.3, 0.3) + 0.12 * bump(t, 0.72, 0.3), lift=-0.05 + 0.1 * out + 0.13 * gathered,
          head=(-0.09 + 0.05 * out - 0.02 * gathered, 0.05 + 0.05 * out), tail=0.42 + 0.18 * math.sin((t - 0.15) * math.tau),
          stretch=1.15 * out - 0.9 * gathered, bow=1.25 * gathered - 0.7 * out, ears=0.7, jaw=0.12)


def attack_pose(t):
    upright()
    crouch, reach, jaw, pitch, turn, bow, paws = P.keyframes([
        (0.0, 0.0, 0.0, 0.15, 0.0, 0.0, 0.0, 0.0),
        (0.125, 1.0, -0.4, 0.4, 0.1, 0.0, 0.7, 0.0),       # down and back, snarling
        (0.25, 0.3, 0.3, 1.0, -0.2, 0.0, -0.3, 0.6),       # up off its front feet
        (0.375, -0.2, 0.9, 1.15, -0.05, 0.0, -0.6, 1.0),   # flying
        (0.5, 0.2, 1.0, 0.0, 0.16, 0.0, -0.2, 0.4),        # the snap
        (0.625, 0.5, 0.6, 0.05, 0.14, 0.6, 0.2, 0.0),      # and wrench
        (0.75, 0.5, 0.45, 0.05, 0.1, -0.55, 0.3, 0.0),
        (0.875, 0.3, 0.1, 0.25, 0.04, -0.1, 0.3, 0.0),
        (1.0, 0.0, 0.0, 0.15, 0.0, 0.0, 0.0, 0.0),
    ], t)
    feet = {}
    for (s, end), v in STAND.items():
        far = max(reach, 0.0)
        feet[(s, end)] = (v[0] + (0.3 * far if end == "front" else -0.14 * far), v[1] * (1.15 if end == "front" else 1.0),
                          (0.3 * paws if end == "front" else 0.0) * (1.0 if s > 0 else 0.8))
    build(feet, pitch=pitch, lift=-0.17 * max(crouch, 0.0) + 0.06 * paws, head=(-0.16 * max(crouch, 0.0) - 0.05 * max(reach, 0.0), 0.02 + 0.13 * reach),
          jaw=jaw, tail=0.35 + 0.3 * crouch, stretch=0.9 * reach, bow=bow, turn=turn, ears=0.9, hackles=0.8)


def death_pose(t, facing):
    """Its front goes, then it rolls onto its side; its head comes down last. It rolls whichever
    way leaves its legs pointing away from the camera: toward it, it would look to be standing."""
    way = -1.0 if 4 < facing < 12 else 1.0
    roll, sink, fold, head, kick = P.keyframes([
        (0.0, 0.0, 0.02, 0.0, 0.05, 0.0),
        (0.2, 0.15, 0.2, 0.6, -0.16, 0.2),
        (0.4, 0.6, 0.3, 1.0, -0.1, 0.8),
        (0.6, 1.2, 0.24, 0.8, 0.1, 1.0),
        (0.75, 1.5, 0.2, 0.4, 0.05, 0.6),
        (0.9, 1.53, 0.2, 0.15, -0.1, 0.1),
        (1.0, 1.53, 0.2, 0.1, -0.14, 0.0),
    ], t)
    over = math.sin(min(roll, math.pi / 2))
    whole.rotation_euler = (roll * way, 0, 0)
    whole.location = (0, 0.5 * over * way, 0.2 * over)
    feet = {}
    for (s, end), v in STAND.items():
        k = 0.12 * fold + 0.12 * kick * (1 if s * way > 0 else -1)
        feet[(s, end)] = (v[0] + (0.14 - k if end == "front" else -0.12 + k), v[1], 0.16 * fold * (1.0 if s * way > 0 else 0.6) + (0.04 if over > 0.5 else 0.0))
    build(feet, pitch=0.12 * fold * (1.0 - over), lift=-sink * (1.0 - over), head=(head, 0.02), jaw=0.45 * fold + 0.2 * over, tail=0.25 * (1.0 - over),
          stretch=0.3 * over, bow=0.5 * fold, ears=0.8)


death_pose.per_facing = True

print("WALK_STRIDE", STRIDE)
stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 12, walk_pose)
P.render_anim(b, NAME + "_attack", 8, attack_pose)
P.render_anim(b, NAME + "_death", 8, death_pose, span=1.0)
print("DONE")
