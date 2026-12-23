"""Dire Wolf: a shaggy grey-black wolf the size of a pony. Deep chest, long legs, a heavy ruff of
fur round its neck with a team-coloured braided collar and a crest of team-coloured fur tufts
down its spine, a long muzzle, pricked ears, glowing teal eyes, a bushy low tail.

Renders the standing sprite plus two animations:
  wolf_walk    8 frames: the gallop. Back legs push off together, then the front pair reach and
               land, the spine flexing and stretching and the head held low and level.
  wolf_attack  6 frames: it crouches, springs forward with jaws wide, snaps them shut on the
               target (at t = 0.45) and wrenches back.

With --upgraded (the Hollow's Blood Moon) its eyes burn blood-red and glowing red claw-mark
stripes run down its flanks and face; the sheets are named wolf_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/wolf.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "wolf_up" if UPGRADED else "wolf"

C.reset_scene()
m = F.Mats()
eye = m.blood if UPGRADED else m.glow
b = C.Builder("wolf")

SHOULDER_X, HIP_X, LEG_Y = 0.36, -0.34, 0.13
STAND = {(s, end): ((SHOULDER_X + 0.04) if end == "front" else (HIP_X - 0.02), LEG_Y * s * 1.1, 0.0)
         for s in (P.L, P.R) for end in ("front", "back")}
STRIDE = 0.3  # how far a foot swings either side of its rest (walk_stride is about 4x this)


def build(feet, pitch=0.0, lift=0.0, head=(0.0, 0.0), jaw=0.0, tail=0.0, stretch=0.0):
    """The whole wolf. feet: (side, end) -> foot point; pitch tips the body (nose down > 0); lift
    raises it; head = (raise, reach) moves the head up and forward; jaw opens the mouth (0..1);
    tail swings it up; stretch lengthens the body (the gallop's reach)."""
    with b.rebuild("all"):
        def at(x, y, z):
            # A point on the body: stretched about the middle, pitched about the hips, lifted.
            x = x * (1.0 + 0.12 * stretch)
            p = Vector((x, y, z - 0.7))
            p.rotate(Vector((0, 1, 0)).to_track_quat("Z", "Y") if False else _pitch(pitch))
            return p + Vector((0.0, 0.0, 0.7 + lift))

        # Body: deep chest, tucked belly, lean hips, a thick ruff over the shoulders.
        b.blob(m.fur, at(0.28, 0, 0.72), (0.3, 0.22, 0.26))
        b.blob(m.fur, at(-0.02, 0, 0.74), (0.32, 0.18, 0.18))
        b.blob(m.fur, at(-0.32, 0, 0.74), (0.22, 0.17, 0.17))
        b.blob(m.fur_light, at(0.24, 0, 0.56), (0.22, 0.15, 0.12))       # pale chest
        b.blob(m.fur_dark, at(0.08, 0, 0.9), (0.42, 0.15, 0.08))         # dark saddle along the back
        for k in range(5):  # shaggy ruff
            a = k / 4 * math.pi - math.pi / 2
            b.blob(m.fur, at(0.42, math.sin(a) * 0.2, 0.78 + math.cos(a) * 0.12), (0.14, 0.09, 0.1))
        # Team: a braided collar round the neck and a crest of fur tufts down the spine.
        hx, hz = 0.62 + head[1], 0.9 + head[0]
        neck_base = at(0.42, 0, 0.82)
        neck_top = at(hx - 0.06, 0, hz - 0.04)
        b.rod(m.fur, neck_base, neck_top, 0.14, verts=14)
        collar = neck_base.lerp(neck_top, 0.45)
        b.ring(m.team, collar, 0.15, 0.05, axis="X")
        for k in range(4):
            b.blob(m.team, collar + Vector((0.0, 0.1 * (1 if k % 2 else -1), -0.1 - 0.05 * k)), (0.03, 0.03, 0.05))
        for k in range(6):
            x = 0.4 - k * 0.15
            top = at(x, 0, 0.88 + 0.06 * (k < 3))
            b.cone(m.team, top, top + Vector((-0.14, 0, 0.15 - 0.015 * k)), 0.07, verts=8)
        if UPGRADED:  # blood-red claw-mark stripes on the flanks
            for s in (P.L, P.R):
                for k in range(3):
                    x = 0.05 - k * 0.14
                    p = at(x, s * 0.17, 0.76)
                    b.box(m.blood, p, (0.035, 0.02, 0.2), bevel=0.0, rot=(0, -0.45, 0))
        # Head: skull, long muzzle, nose, eyes, ears, jaw.
        hd = at(hx, 0, hz)
        fwd = Vector((math.cos(pitch * 0.5), 0, -math.sin(pitch * 0.5)))
        b.blob(m.fur, hd, (0.15, 0.13, 0.12))
        muzzle = hd + fwd * 0.18 - Vector((0, 0, 0.04))
        b.cone(m.fur, hd + fwd * 0.04, muzzle + fwd * 0.12, 0.09, verts=14, radius2=0.045, smooth=True)
        b.blob(m.fur_dark, muzzle + fwd * 0.13, (0.035, 0.035, 0.03))  # nose
        ja = 0.5 * jaw
        jaw_dir = Vector((math.cos(ja + pitch * 0.5), 0, -math.sin(ja + pitch * 0.5)))
        b.cone(m.fur_light, hd + fwd * 0.04 - Vector((0, 0, 0.06)), hd + fwd * 0.04 - Vector((0, 0, 0.07)) + jaw_dir * 0.24,
               0.06, verts=12, radius2=0.03, smooth=True)
        if jaw > 0.3:  # teeth showing in the open mouth
            for s in (-1, 1):
                b.cone(m.cream, muzzle + fwd * 0.08 + Vector((0, s * 0.03, -0.04)), muzzle + fwd * 0.08 + Vector((0, s * 0.03, -0.1)), 0.012, verts=5)
        for s in (P.L, P.R):
            b.blob(eye, hd + fwd * 0.1 + Vector((0, s * 0.075, 0.04)), (0.03, 0.022, 0.02))
            ear = hd + Vector((-0.04, s * 0.08, 0.09))
            b.cone(m.fur_dark, ear, ear + Vector((-0.04, s * 0.03, 0.15)), 0.05, verts=8)
            if UPGRADED:
                b.box(m.blood, hd + fwd * 0.02 + Vector((0, s * 0.1, 0.0)), (0.12, 0.01, 0.02), bevel=0.0, rot=(0, -0.3, 0))
        # Tail: bushy, low, swinging up with `tail`.
        t0 = at(-0.48, 0, 0.78)
        prev = t0
        for k in range(1, 5):
            a = k / 4
            p = t0 + Vector((-0.42 * a, 0, (-0.3 + 0.45 * tail) * a - 0.05 * a * a))
            b.rod(m.fur if k < 4 else m.fur_light, prev, p, 0.07 + 0.03 * math.sin(a * math.pi), verts=10)
            b.blob(m.fur, p, (0.08 + 0.03 * math.sin(a * math.pi),) * 3)
            prev = p
        # Legs: shoulder/hip to elbow/hock to paw, digitigrade.
        for (s, end), foot in feet.items():
            x = SHOULDER_X if end == "front" else HIP_X
            top = at(x, s * LEG_Y, 0.66)
            foot = Vector(foot)
            bend = (0.25, 0, 0) if end == "front" else (-0.4, 0, 0)  # elbows back, hocks back
            knee = P.ik(top, foot + Vector((0, 0, 0.12)), 0.32, 0.3, Vector(bend) * -1 if end == "front" else Vector(bend))
            b.blob(m.fur, top, (0.1, 0.08, 0.13))
            b.rod(m.fur, top, knee, 0.065, verts=10)
            b.blob(m.fur, knee, (0.055,) * 3)
            b.rod(m.fur_dark, knee, foot + Vector((0, 0, 0.12)), 0.045, verts=10)
            b.rod(m.fur_dark, foot + Vector((0, 0, 0.12)), foot + Vector((0.03, 0, 0.03)), 0.04, verts=8)
            b.blob(m.fur_dark, foot + Vector((0.05, 0, 0.03)), (0.07, 0.05, 0.035))
            for k in (-1, 0, 1):
                b.cone(m.claw, foot + Vector((0.09, k * 0.025, 0.02)), foot + Vector((0.14, k * 0.03, 0.0)), 0.012, verts=5)


def _pitch(p):
    from mathutils import Euler
    return Euler((0.0, p, 0.0)).to_quaternion()


def stand_pose():
    build(STAND, head=(0.02, 0.0))


def walk_pose(t):
    """The gallop: back pair strikes and pushes, the body flies with its legs gathered, then the
    front pair reaches and lands. Spine stretches on the reach and bunches on the gather."""
    a = t * math.tau
    feet = {}
    phases = {(P.L, "back"): 0.0, (P.R, "back"): 0.12, (P.L, "front"): 0.5, (P.R, "front"): 0.6}
    for key, base in STAND.items():
        ph = a - phases[key] * math.tau
        x = base[0] + STRIDE * math.cos(ph)
        z = 0.14 * max(0.0, math.sin(ph))
        feet[key] = (x, base[1], z)
    build(feet, pitch=0.08 * math.sin(a), lift=0.04 * math.sin(2 * a), head=(-0.04 + 0.03 * math.sin(a + 1), 0.02),
          tail=0.25 + 0.15 * math.sin(a), stretch=0.5 * math.cos(a))


def attack_pose(t):
    """Crouch, spring with jaws wide, snap shut on the target at t = 0.45, wrench back."""
    crouch, reach, jaw, pitch = P.keyframes([
        (0.0, 0.0, 0.0, 0.1, 0.0),
        (0.25, 1.0, -0.05, 0.6, 0.15),
        (0.4, -0.2, 0.25, 1.0, 0.1),
        (0.45, -0.2, 0.28, 0.0, 0.12),   # the bite
        (0.65, 0.0, 0.1, 0.0, 0.0),
        (1.0, 0.0, 0.0, 0.1, 0.0),
    ], t)
    feet = {k: (v[0] + (0.12 * max(reach, 0.0) if k[1] == "front" else 0.0), v[1], v[2]) for k, v in STAND.items()}
    build(feet, pitch=pitch, lift=-0.12 * max(crouch, 0.0) + 0.04 * max(-crouch, 0.0),
          head=(-0.06 * crouch, 0.12 + reach * 0.5), jaw=jaw, tail=0.5 * max(crouch, 0.0), stretch=reach * 2)


print("WALK_STRIDE", 4 * STRIDE)
stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 6, attack_pose)
print("DONE")
