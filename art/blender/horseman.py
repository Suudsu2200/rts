"""Horseman: a winged raider on a bay horse, raised at the Bestiary. Two tall feathered wings on gilded
frames bow up from behind his saddle, the Humans' oldest trick for frightening infantry: they're seen and
heard long before he arrives. Peaked helm and team plume, plate at the shoulder over a team tabard, a
wolfskin on his back, a heavy curved sabre. His horse wears a steel plate down its face and a saddle
cloth in the team colour that flies out behind.

Renders the standing sprite plus four animations:
  horseman_walk     12 frames: the gallop, low over its neck with the sabre held out ready.
  horseman_attack   9 frames: the horse goes up a little under him as he winds up (1, 2), then down
                    onto its forefeet with the cut (4), which carries on through and behind (5, 6).
  horseman_attack2  9 frames: the same from the other side, drawn across him and back-handed away.
  horseman_death    10 frames (the rider)
  horseman_loose    11 frames (his horse, bolting)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/horseman.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
coat = C.material("horse_coat", (0.16, 0.07, 0.03), rough=0.55)
coat_dark = C.material("horse_dark", (0.03, 0.02, 0.015), rough=0.6)
blaze = C.material("horse_blaze", (0.8, 0.78, 0.72), rough=0.6)
plume = C.material("wing_plume", (0.82, 0.8, 0.74), rough=0.7)
pelt = C.material("pelt", (0.13, 0.115, 0.1), rough=0.95)
hoof = C.material("hoof", (0.05, 0.045, 0.04), rough=0.5)

b = C.Builder("horseman")
body = b.pivot("body", (0.0, 0.0, 0.0))
neck = b.pivot("neck", (0.5, 0.0, 1.0), parent=body)
tail = b.pivot("tail", (-0.62, 0.0, 1.0), parent=body)
rider = b.pivot("rider", (-0.05, 0.0, 1.08), parent=body)

RIDER_AT = rider.location.copy()  # pivots rest at their joint; poses move them from there
HIP_Z = 0.86
legs = {}  # (side, end) -> (hip pivot, knee pivot)
for end, x in (("front", 0.42), ("back", -0.45)):
    for s in (P.L, P.R):
        y = 0.15 * s
        hip = b.pivot(f"hip_{end}{s}", (x, y, HIP_Z), parent=body)
        knee = b.pivot(f"knee_{end}{s}", (x, y, 0.42), parent=hip)
        with b.under(hip):
            b.blob(coat, (x, y, 0.72), (0.13, 0.09, 0.2))                  # upper leg
            b.rod(coat, (x, y, 0.72), (x, y, 0.42), 0.065, verts=12)
        with b.under(knee):
            b.blob(coat, (x, y, 0.42), (0.065, 0.065, 0.065))
            b.rod(coat_dark if end == "back" else coat, (x, y, 0.42), (x, y, 0.08), 0.045, verts=12)
            b.blob(coat_dark, (x, y, 0.1), (0.05, 0.05, 0.05))             # fetlock
            b.cone(hoof, (x + 0.01, y, 0.0), (x + 0.01, y, 0.08), 0.06, verts=12, radius2=0.045)
        legs[(s, end)] = (hip, knee)

with b.under(body):
    # Barrel, chest and rump.
    b.blob(coat, (0.0, 0.0, 1.0), (0.55, 0.24, 0.24))
    b.blob(coat, (0.38, 0.0, 0.98), (0.24, 0.23, 0.26))
    b.blob(coat, (-0.4, 0.0, 1.02), (0.26, 0.25, 0.25))
    for s in (-1, 1):                                                    # muscle under the coat
        b.blob(coat, (-0.42, 0.13 * s, 0.93), (0.2, 0.13, 0.22))
        b.blob(coat, (0.4, 0.12 * s, 0.93), (0.17, 0.12, 0.2))
    b.blob(m.team, (-0.03, 0.0, 1.06), (0.42, 0.245, 0.2))               # the saddle cloth (its skirts: cloth, below)
    b.ring(m.dark_leather, (0.33, 0.0, 1.02), 0.262, 0.02, axis="X")     # breast strap, studded
    for k in range(7):
        a = -math.pi / 2 + (k - 3) * 0.42
        b.blob(m.gold, (0.35, 0.27 * math.cos(a), 1.02 + 0.27 * math.sin(a)), (0.022, 0.024, 0.024))
    b.box(m.dark_leather, (-0.05, 0.0, 1.24), (0.36, 0.3, 0.07), bevel=0.04)
    b.box(m.dark_leather, (-0.22, 0.0, 1.3), (0.06, 0.26, 0.12), bevel=0.02)  # cantle

with b.under(neck):
    b.cone(coat, (0.42, 0.0, 1.0), (0.66, 0.0, 1.3), 0.21, verts=16, radius2=0.135, smooth=True)
    b.blob(coat, (0.66, 0.0, 1.3), (0.135,) * 3)
    b.cone(coat, (0.66, 0.0, 1.3), (0.82, 0.0, 1.47), 0.135, verts=16, radius2=0.1, smooth=True)
    b.blob(coat, (0.86, 0.0, 1.46), (0.12, 0.092, 0.1))                                  # poll
    b.blob(coat, (0.9, 0.0, 1.4), (0.1, 0.085, 0.11))                                    # cheek
    b.cone(coat, (0.9, 0.0, 1.42), (1.1, 0.0, 1.24), 0.088, verts=16, radius2=0.058, smooth=True)  # face
    b.blob(coat_dark, (1.115, 0.0, 1.225), (0.062, 0.058, 0.055))                        # muzzle
    # A steel plate down its face, crested with a tuft of feathers in the team colour.
    b.cone(m.steel, (0.93, 0.0, 1.5), (1.09, 0.0, 1.31), 0.06, verts=12, radius2=0.035, smooth=True)
    b.blob(m.gold, (0.97, 0.0, 1.5), (0.025, 0.03, 0.03))
    for k in range(5):
        b.cone(m.team, (0.92, (k - 2) * 0.014, 1.52), (0.80 - 0.012 * abs(k - 2), (k - 2) * 0.05, 1.77 - 0.025 * abs(k - 2)), 0.034, verts=8, radius2=0.012, smooth=True)
    for s in (-1, 1):
        b.cone(coat, (0.84, s * 0.055, 1.53), (0.82, s * 0.08, 1.67), 0.032, verts=8)     # ears
        b.blob(coat_dark, (0.945, s * 0.08, 1.44), (0.024, 0.016, 0.022))                 # eyes
    b.ring(m.dark_leather, (1.03, 0.0, 1.3), 0.075, 0.012, axis="X")                      # noseband
    b.rod(m.leather, (1.07, -0.07, 1.27), (0.15, -0.12, 1.28), 0.011, verts=6)            # reins
    b.rod(m.leather, (1.07, 0.07, 1.27), (0.15, 0.12, 1.28), 0.011, verts=6)


def strand(mat, pts, radii, tip=True):
    """A lock of hair or a fall of cloth through pts, tapering through radii."""
    for i in range(len(pts) - 1):
        last = tip and i == len(pts) - 2
        b.cone(mat, pts[i], pts[i + 1], radii[i], verts=8, radius2=0.004 if last else radii[i + 1], smooth=True)
        if not last:
            b.blob(mat, pts[i + 1], (radii[i + 1],) * 3)


def cloth(phase=0.0, wind=0.0):
    """Mane, tail and the skirts of the saddle cloth: wind (0..1) streams them back and phase runs the
    ripples down them."""
    w = phase * math.tau
    with b.rebuild("mane"), b.under(neck):
        for k in range(11):
            f = k / 10
            root = Vector((0.84, 0, 1.56)).lerp(Vector((0.4, 0, 1.22)), f) + Vector((0, 0.02 * (k % 3 - 1), 0))
            side = -1 if k % 2 else 1
            rip = 0.05 * math.sin(w - f * 4)
            mid_ = root + Vector((-0.11 - 0.06 * wind, 0.075 * side * (1 - 0.6 * wind), 0.03 * wind - 0.04))
            end = root + Vector((-0.15 - 0.2 * wind, 0.13 * side * (1 - 0.75 * wind) + rip * wind, -0.2 + 0.24 * wind + rip))
            strand(coat_dark, [root, mid_, end], [0.052, 0.045])
    with b.rebuild("tail"), b.under(tail):
        for k in range(6):
            y = (k - 2.5) * 0.024
            pts = [Vector((-0.6, y, 1.08)), Vector((-0.74, y * 1.3, 1.08 + 0.02 * wind))]
            for j in range(1, 4):
                f = j / 3
                rip = 0.07 * math.sin(w - f * 3.5 + k * 0.3)
                pts.append(Vector((-0.76 - (0.12 + 0.36 * wind) * f, y * (1.6 + f) + rip * f, 1.04 - (0.62 - 0.42 * wind) * f + 0.05 * wind * math.sin(w + 1 - f * 3) - 0.03 * (k % 2))))
            strand(coat_dark, pts, [0.045, 0.055, 0.058, 0.045])
    with b.rebuild("skirts"), b.under(body):
        for s in (-1, 1):
            for k in range(17):
                x = 0.31 - 0.042 * k
                top = Vector((x, 0.2 * s, 1.12))
                rip = 0.04 * math.sin(w - k * 0.55) * (0.3 + wind) + 0.012 * (k % 2)
                long = 0.4 + 0.05 * math.sin(k * 1.57)
                pts = [top, top + Vector((-0.02 * wind, 0.075 * s, -0.15)), top + Vector((-0.10 * wind, (0.1 + rip) * s, -long + 0.03 * wind))]
                strand(m.team, pts, [0.036, 0.036, 0.034], tip=False)
                b.cone(m.gold, pts[2] + Vector((0, 0, 0.012)), pts[2] - Vector((0, 0, 0.045)), 0.035, verts=8, radius2=0.03)


R_SHOULDER = Vector((-0.02, -0.17, 1.62))
L_SHOULDER = Vector((-0.02, 0.17, 1.62))

with b.under(rider):
    # Legs astride the saddle, boots in the stirrups.
    for s in (-1, 1):
        b.rod(m.wool, (-0.05, s * 0.12, 1.3), (0.12, s * 0.24, 1.05), 0.065, verts=12)
        b.rod(m.dark_leather, (0.12, s * 0.24, 1.05), (0.06, s * 0.26, 0.78), 0.055, verts=12)
        b.box(m.dark_leather, (0.1, s * 0.26, 0.76), (0.16, 0.07, 0.06), bevel=0.02)
    # Body: mail, team tabard with a gold edge, belt.
    b.blob(m.dark_steel, (-0.04, 0.0, 1.5), (0.14, 0.19, 0.22))
    b.box(m.team, (0.04, 0.0, 1.45), (0.12, 0.3, 0.38), bevel=0.04)
    b.box(m.gold, (0.1, 0.0, 1.27), (0.02, 0.3, 0.03), bevel=0.005)
    b.box(m.dark_leather, (-0.02, 0.0, 1.32), (0.26, 0.36, 0.05), bevel=0.01)
    for s in (-1, 1):                                                    # shoulder plates, gold at the edge
        b.blob(m.steel, (-0.02, 0.19 * s, 1.63), (0.1, 0.09, 0.075))
        b.cone(m.gold, (-0.02, 0.24 * s, 1.6), (-0.02, 0.27 * s, 1.585), 0.075, verts=12, radius2=0.075)
    b.blob(pelt, (-0.13, 0.0, 1.62), (0.09, 0.2, 0.09))                  # a wolfskin over his back
    for k in range(7):
        y = (k - 3) * 0.05
        b.cone(pelt, (-0.17, y, 1.62), (-0.27 - 0.02 * (k % 2), y * 1.25, 1.36 - 0.06 * (k % 2)), 0.055, verts=8)
    # Head: face, a peaked helm with cheek guards and a nasal bar, a team plume streaming back.
    b.blob(m.skin, (0.0, 0.0, 1.82), (0.085, 0.08, 0.095))
    b.blob(m.steel, (-0.01, 0.0, 1.87), (0.105, 0.105, 0.085))
    b.cone(m.steel, (-0.01, 0.0, 1.92), (-0.03, 0.0, 2.05), 0.08, verts=16)
    b.ring(m.gold, (-0.005, 0.0, 1.86), 0.104, 0.013, axis="Z")
    b.box(m.steel, (0.1, 0.0, 1.81), (0.018, 0.024, 0.1), bevel=0.003)
    for s in (-1, 1):
        b.blob(m.steel, (0.01, 0.088 * s, 1.79), (0.05, 0.018, 0.065))
    for k in range(3):
        b.cone(m.team, (-0.03, 0, 2.03), (-0.2 - 0.05 * k, 0.03 * (k - 1), 2.0 - 0.06 * k), 0.045, verts=8, radius2=0.03, smooth=True)
        b.cone(m.team, (-0.2 - 0.05 * k, 0.03 * (k - 1), 2.0 - 0.06 * k), (-0.38 - 0.03 * k, 0.05 * (k - 1), 1.86 - 0.07 * k), 0.03, verts=8)


def wings(sway=0.0, wind=0.0, size=0.95):
    """The great feathered wings of a raider, on two bowed frames behind his saddle: they rattle and
    hum at the gallop, and nobody who has heard it waits to see them."""
    with b.rebuild("wings"), b.under(rider):
        for s in (-1, 1):
            pts = []
            for k in range(9):
                f = k / 8
                a = 1.9 * f
                pts.append(Vector((-0.26 - 0.10 * wind * f - 0.17 * math.sin(a) + 0.32 * max(f - 0.55, 0.0), (0.15 + 0.12 * f + 0.02 * math.sin(sway + 2 * f)) * s, 1.28 + (0.98 * f - 0.24 * max(f - 0.6, 0.0) - 0.06 * wind * f) * size)))
            for i in range(8):
                b.cone(m.gold, pts[i], pts[i + 1], 0.024 - 0.0012 * i, verts=8, radius2=0.0228 - 0.0012 * i, smooth=True)
                b.blob(m.gold, pts[i + 1], (0.0228 - 0.0012 * i,) * 3)
            for i in range(17):
                f = 0.12 + 0.88 * i / 16
                x = f * 8
                q = pts[min(int(x), 7)].lerp(pts[min(int(x), 7) + 1], x - min(int(x), 7))
                way = Vector((-0.92 - 0.1 * wind, 0.10 * s, 0.62 * f - 0.38)).normalized()
                long = (0.2 + 0.15 * f + 0.02 * (i % 2)) * size
                flick = 0.02 * math.sin(sway * 2 + i)
                tip = q + way * long + Vector((0, flick, 0))
                b.cone(plume, q, q.lerp(tip, 0.6), 0.018, verts=8, radius2=0.034, smooth=True)
                b.cone(m.team if i % 4 == 1 else plume, q.lerp(tip, 0.6), tip, 0.034, verts=8, radius2=0.01, smooth=True)


def sabre(hand, d):
    """A curved blade, broad toward the point."""
    side = d.cross(Vector((0, 0, 1)))
    side = side if side.length > 0.05 else Vector((0, 1, 0))
    curve = d.cross(side).normalized()
    b.rod(m.dark_leather, hand - d * 0.07, hand + d * 0.05, 0.022, verts=8)
    b.blob(m.gold, hand - d * 0.08, (0.028,) * 3)
    b.blob(m.gold, hand + d * 0.055, (0.05, 0.05, 0.03))
    pts = [hand + d * (0.06 + 0.84 * f) + curve * 0.13 * math.sin(f * math.pi * 0.95) for f in (k / 6 for k in range(7))]
    for k in range(6):
        b.cone(m.steel, pts[k], pts[k + 1], (0.022, 0.024, 0.027, 0.03, 0.031, 0.026)[k], verts=8, radius2=(0.024, 0.027, 0.03, 0.031, 0.026, 0.003)[k], smooth=True)


def pose_arms(hand, blade_dir, rein=Vector((0.32, 0.16, 1.35)), dropped=None):
    """Sword arm reaching to `hand`, the sabre pointing along blade_dir; the other hand on the reins."""
    with b.rebuild("arms"), b.under(rider):
        elbow = P.ik(R_SHOULDER, hand, 0.25, 0.25, (-0.2, -1.0, -0.6))
        P.limb(b, m.dark_steel, m.dark_steel, R_SHOULDER, elbow, hand, r_up=0.05, r_fore=0.045,
               hand_mat=m.leather, hand_r=0.045)
        d = Vector(blade_dir).normalized()
        if dropped is None:
            sabre(hand, d)
        else:                                       # (where it is, which way it points)
            with b.under(b.ground):
                sabre(*dropped)
        elbow2 = P.ik(L_SHOULDER, rein, 0.25, 0.25, (-0.2, 1.0, -0.6))
        P.limb(b, m.dark_steel, m.dark_steel, L_SHOULDER, elbow2, rein, r_up=0.05, r_fore=0.045,
               hand_mat=m.leather, hand_r=0.045)


REST_HAND = Vector((0.18, -0.3, 1.38))
REST_BLADE = Vector((0.55, -0.1, 0.85))


def stand_pose():
    for hip, knee in legs.values():
        hip.rotation_euler = (0, 0, 0)
        knee.rotation_euler = (0, 0, 0)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    neck.rotation_euler = (0, 0, 0)
    tail.rotation_euler = (0, 0, 0)
    rider.location = RIDER_AT
    rider.rotation_euler = (0, 0, 0)
    cloth(0.1, 0.12)
    wings()


# Gallop footfall order (fraction of the cycle each leg strikes): back left, back right, front
# left, front right, then a moment of suspension.
STRIKE = {(P.L, "back"): 0.0, (P.R, "back"): 0.1, (P.L, "front"): 0.3, (P.R, "front"): 0.4}


def gallop_pose(t):
    stand_pose()
    a = t * math.tau
    for key, (hip, knee) in legs.items():
        ph = (t - STRIKE[key]) * math.tau
        swing = 0.55 * math.cos(ph)                 # forward when cos > 0
        fold = 0.9 * max(0.0, math.sin(ph)) ** 1.5  # the leg folds as it swings forward
        if key[1] == "back":
            hip.rotation_euler = (0, -swing, 0)
            knee.rotation_euler = (0, -fold * 0.8, 0)
        else:
            hip.rotation_euler = (0, -swing, 0)
            knee.rotation_euler = (0, fold, 0)
    body.location = (0, 0, 0.07 * math.sin(a * 1.0 + 1.2))
    body.rotation_euler = (0, 0.1 * math.sin(a + 0.4), 0)     # rocking horse
    neck.rotation_euler = (0, 0.16 - 0.15 * math.sin(a + 1.0), 0)   # stretched out, the head pumping
    cloth(t, 1.0)
    wings(a, 0.8)
    rider.location = RIDER_AT + Vector((0.03, 0, 0.05 + 0.04 * math.sin(a + 2.4)))  # up in the stirrups
    rider.rotation_euler = (0, 0.3 - 0.08 * math.sin(a + 0.4), 0)    # low over its neck
    # The sabre held out and low beside him, ready.
    pose_arms(Vector((0.16, -0.4, 1.4 + 0.02 * math.sin(a))), Vector((0.62, -0.42, 0.5)))


CUTS = {
    # frame: hand, blade, how far he leans (forward, to his right), the horse rearing (up > 0)
    "attack": [                                                  # high over the shoulder, down and through
        (REST_HAND, REST_BLADE, 0.0, 0.0, 0.0),
        (Vector((0.0, -0.36, 1.72)), Vector((-0.1, -0.25, 1.0)), -0.1, 0.05, 0.07),
        (Vector((-0.16, -0.34, 1.98)), Vector((-0.75, -0.1, 0.65)), -0.2, 0.0, 0.2),
        (Vector((0.14, -0.36, 1.98)), Vector((0.35, -0.1, 0.95)), 0.08, 0.1, 0.12),
        (Vector((0.42, -0.42, 1.34)), Vector((0.88, -0.25, -0.35)), 0.42, 0.28, -0.06),
        (Vector((0.24, -0.5, 1.2)), Vector((0.35, -0.6, -0.72)), 0.4, 0.3, -0.05),
        (Vector((0.05, -0.52, 1.25)), Vector((-0.25, -0.85, -0.45)), 0.28, 0.2, 0.0),
        (Vector((0.06, -0.46, 1.32)), Vector((0.1, -0.8, 0.2)), 0.14, 0.1, 0.0),
        (Vector((0.13, -0.36, 1.37)), Vector((0.4, -0.4, 0.65)), 0.05, 0.03, 0.0)],
    "attack2": [                                                 # drawn across him, and back-handed away
        (REST_HAND, REST_BLADE, 0.0, 0.0, 0.0),
        (Vector((0.26, 0.02, 1.62)), Vector((0.1, 0.5, 0.8)), -0.04, -0.08, 0.04),
        (Vector((0.18, 0.24, 1.74)), Vector((-0.55, 0.65, 0.5)), -0.08, -0.22, 0.12),
        (Vector((0.36, 0.1, 1.68)), Vector((0.45, 0.8, 0.3)), 0.1, -0.12, 0.08),
        (Vector((0.46, -0.2, 1.5)), Vector((0.97, -0.05, -0.12)), 0.36, 0.14, -0.05),
        (Vector((0.26, -0.48, 1.5)), Vector((0.42, -0.9, 0.0)), 0.3, 0.24, -0.03),
        (Vector((0.02, -0.56, 1.58)), Vector((-0.5, -0.82, 0.25)), 0.16, 0.18, 0.0),
        (Vector((0.04, -0.48, 1.5)), Vector((-0.1, -0.75, 0.6)), 0.08, 0.08, 0.0),
        (Vector((0.12, -0.36, 1.42)), Vector((0.3, -0.35, 0.8)), 0.03, 0.02, 0.0)],
}


def cut_pose(name, t):
    """One cut (frame 4 lands it): the horse goes up a little under him as he winds up and comes down
    onto its forefeet with the blow. unit_feel.gd plays the frames by feel."""
    k = int(round(t * 9))
    hand, blade, lean, right, rear = CUTS[name][k]
    stand_pose()
    body.rotation_euler = (0, -rear, 0)
    body.location = (0.0, 0, 0.24 * max(rear, 0.0))
    for (s, end), (hip, knee) in legs.items():
        if end == "front":
            f = max(rear, 0.0) * (1.0 if s > 0 else 0.6)
            hip.rotation_euler = (0, -3.2 * f + rear, 0)
            knee.rotation_euler = (0, 5.5 * f, 0)
        else:
            hip.rotation_euler = (0, 1.3 * rear, 0)
            knee.rotation_euler = (0, -0.3 * max(rear, 0.0), 0)
    neck.rotation_euler = (0, -0.5 * max(rear, 0.0) + 0.3 * max(lean, 0.0), 0)
    rider.rotation_euler = (right, lean, 0)
    cloth(0.1 + 0.11 * k, 0.12 + 0.6 * abs(lean))
    wings(k * 0.9, 0.5 * max(lean, 0.0))
    pose_arms(hand, blade)


AWAY = Vector((0, 0, -60))                                    # where whatever a sheet leaves out is kept


def death_pose(t, facing=0):
    """Out of the saddle: hit, he goes up and over backward, the frames of his wings snapping, and comes down
    flat on his back with his arms out. (Only him. The horse is horseman_loose: it doesn't wait.)"""
    stand_pose()
    tip, low, hop, out = P.keyframes([
        (0.00, 0.00, 0.00, 0.00, 0.0), (0.11, 0.25, 0.00, 0.10, 0.4), (0.22, 0.60, 0.15, 0.28, 0.9), (0.33, 0.98, 0.45, 0.26, 1.2), (0.44, 1.35, 0.85, 0.10, 1.1),
        (0.55, 1.66, 1.00, 0.00, 0.8), (0.66, 1.42, 1.00, 0.05, 1.1), (0.77, 1.58, 1.00, 0.00, 0.95), (1.00, 1.55, 1.00, 0.00, 1.0)], t)
    body.location = AWAY
    rider.location = RIDER_AT - AWAY + Vector((-0.1 * low, 0.0, -0.72 * low))
    cloth(0.0)
    wings(t * 9, 0.4 * out, 0.95 - 0.3 * min(4 * t, 1.0))
    k = min(out, 1.0)
    pose_arms(REST_HAND.lerp(Vector((0.0, -0.52, 1.9)), k), REST_BLADE.lerp(Vector((0.1, -0.6, 0.8)), k), rein=Vector((0.32, 0.16, 1.35)).lerp(Vector((0.0, 0.54, 1.85)), k),
              dropped=P.let_go(t, facing, (0.13, -0.32, 1.42), REST_BLADE, 0.05, 0.9, when=0.1, down=0.42, out=0.95, along=0.3, thick=0.03) if t > 0.08 else None)
    P.topple(b, facing, tip, lift=0.2, slide=0.72)
    x, y, z = b.tumble.location
    b.tumble.location = (x, y, z + hop)


death_pose.per_facing = True


def loose_pose(t):
    """The horse with nobody on it: three frames going up on its hind legs, and then a stride of the gallop."""
    k = int(round(t * 11))
    P.upright(b)
    if k >= 3:
        gallop_pose((k - 3) / 8)
    else:
        rear = (0.16, 0.42, 0.3)[k]
        stand_pose()
        body.rotation_euler, body.location = (0, -rear, 0), (0, 0, 0.3 * rear)
        for (s, end), (hip, knee) in legs.items():
            hip.rotation_euler = (0, (-2.6 if s > 0 else -1.7) * rear + rear, 0) if end == "front" else (0, 1.2 * rear, 0)
            knee.rotation_euler = (0, 4.2 * rear if end == "front" else -0.4 * rear, 0)
        neck.rotation_euler = (0, -0.7 * rear, 0)
        tail.rotation_euler = (0, 0.6 * rear, 0)
        cloth(0.2 * k, 0.4)
    wings()
    pose_arms(REST_HAND, REST_BLADE)
    rider.location = AWAY


stand_pose()
pose_arms(REST_HAND, REST_BLADE)
P.render(b, "horseman")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "horseman_walk", 12, gallop_pose)
P.render_anim(b, "horseman_attack", 9, lambda t: cut_pose("attack", t))
P.render_anim(b, "horseman_attack2", 9, lambda t: cut_pose("attack2", t))
P.render_anim(b, "horseman_death", 10, death_pose)
P.render_anim(b, "horseman_loose", 11, loose_pose)
print("DONE")
