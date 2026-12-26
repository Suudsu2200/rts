"""Outrider: a Human raider out of the Barracks, on a dapple grey. A broad hat with a long feather, a short cloak in the
team colour, and a sheaf of javelins at his saddle, each with a pennon on it: he throws them at the gallop, and whoever
he hits goes on carrying his colours. (The horse is the old Horseman's.)

  outrider_walk     12 frames: the gallop, low over its neck, a javelin up by his shoulder.
  outrider_attack   9 frames: drawn back (1, 2, 3), thrown (4), the arm following through (5, 6), the next one drawn (7, 8).
  outrider_death    9 frames: horse and all.

Render from the repo root:
    blender -b --python art/blender/outrider.py -- --frame 256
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
coat = C.material("horse_coat", (0.2, 0.2, 0.215), rough=0.55)
coat_dark = C.material("horse_dark", (0.035, 0.035, 0.042), rough=0.6)
blaze = C.material("horse_blaze", (0.8, 0.78, 0.72), rough=0.6)
plume = C.material("wing_plume", (0.82, 0.8, 0.74), rough=0.7)
felt = C.material("felt", (0.1, 0.075, 0.055), rough=0.95)
hoof = C.material("hoof", (0.05, 0.045, 0.04), rough=0.5)

b = C.Builder("outrider")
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
    b.blob(m.skin, (0.0, 0.0, 1.8), (0.085, 0.08, 0.1))
    b.blob(m.team, (-0.03, 0.0, 1.69), (0.12, 0.13, 0.06))                # a scarf
    b.cone(felt, (0.0, 0.0, 1.855), (0.0, 0.0, 1.885), 0.27, verts=28, radius2=0.255)   # the hat: a broad brim,
    b.cone(felt, (-0.01, 0.0, 1.88), (-0.03, 0.0, 2.02), 0.125, verts=20, radius2=0.095, smooth=True)
    b.blob(felt, (-0.03, 0.0, 2.02), (0.095, 0.095, 0.035))
    b.ring(m.gold, (-0.012, 0.0, 1.9), 0.122, 0.014, axis="Z")
    for k in range(3):                                                    # and a long feather
        b.cone(m.team, (0.02, 0.1, 1.93), (-0.2, 0.17 + 0.02 * k, 2.12 - 0.03 * k), 0.028, verts=8, radius2=0.045, smooth=True)
        b.cone(m.team, (-0.2, 0.17 + 0.02 * k, 2.12 - 0.03 * k), (-0.46, 0.14 + 0.03 * k, 2.02 - 0.05 * k), 0.045, verts=8, radius2=0.006, smooth=True)
    for k in range(4):                                                    # javelins in a sheath behind his leg
        y = -0.2 - 0.035 * (k % 2)
        x = -0.27 - 0.045 * k
        b.rod(m.wood, (x + 0.12, y - 0.02, 0.86), (x - 0.16, y, 1.9 + 0.05 * (k % 2)), 0.014, verts=6)
        b.cone(m.steel, (x - 0.16, y, 1.9 + 0.05 * (k % 2)), (x - 0.2, y, 2.06 + 0.05 * (k % 2)), 0.03, verts=6)
    b.cone(m.dark_leather, (-0.22, -0.22, 0.86), (-0.38, -0.21, 1.42), 0.075, verts=12, radius2=0.1, smooth=True)


def wings(sway=0.0, wind=0.0, size=0.95):
    """His cloak: short, and never still."""
    with b.rebuild("cloak"), b.under(rider):
        for k in range(9):
            y = (k - 4) * 0.045
            rip = 0.05 * math.sin(sway - k * 0.7)
            pts = [Vector((-0.12, y, 1.66)), Vector((-0.2 - 0.14 * wind, y * 1.25, 1.48 + 0.08 * wind)),
                   Vector((-0.24 - 0.42 * wind, y * 1.5 + rip * wind, 1.26 + 0.22 * wind + rip))]
            strand(m.team, pts, [0.05, 0.056, 0.05], tip=False)


def sabre(hand, d):
    """A javelin, held a little behind its middle, his pennon under the head of it."""
    if d is None:
        return
    b.rod(m.wood, hand - d * 0.5, hand + d * 0.62, 0.017, verts=8)
    b.cone(m.steel, hand + d * 0.6, hand + d * 0.8, 0.036, verts=8)
    side = d.cross(Vector((0, 1, 0)))
    side = side.normalized() if side.length > 0.05 else Vector((0, 0, 1))
    side = side if side.z > 0 else -side
    P.sheet(b, m.team, [tuple(hand + d * 0.56), tuple(hand + d * 0.36), tuple(hand + d * 0.3 + side * 0.2 - d * 0.18), tuple(hand + d * 0.46 + side * 0.12 - d * 0.12)], [(0, 1, 2, 3)])


def pose_arms(hand, blade_dir, rein=Vector((0.32, 0.16, 1.35)), dropped=None):
    """Sword arm reaching to `hand`, the sabre pointing along blade_dir; the other hand on the reins."""
    with b.rebuild("arms"), b.under(rider):
        elbow = P.ik(R_SHOULDER, hand, 0.25, 0.25, (-0.2, -1.0, -0.6))
        P.limb(b, m.dark_steel, m.dark_steel, R_SHOULDER, elbow, hand, r_up=0.05, r_fore=0.045,
               hand_mat=m.leather, hand_r=0.045)
        d = Vector(blade_dir).normalized() if blade_dir is not None else None
        if dropped is None:
            sabre(hand, d)
        else:                                       # (where it is, which way it points)
            with b.under(b.ground):
                sabre(*dropped)
        elbow2 = P.ik(L_SHOULDER, rein, 0.25, 0.25, (-0.2, 1.0, -0.6))
        P.limb(b, m.dark_steel, m.dark_steel, L_SHOULDER, elbow2, rein, r_up=0.05, r_fore=0.045,
               hand_mat=m.leather, hand_r=0.045)


REST_HAND = Vector((0.1, -0.32, 1.5))
REST_BLADE = Vector((0.45, 0.0, 0.9))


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
    pose_arms(Vector((0.02, -0.34, 1.66 + 0.02 * math.sin(a))), Vector((0.95, 0.0, 0.22)))


def ride_pose(t):
    """The gallop, with his arm out where the javelin left it."""
    gallop_pose(t)
    a = t * math.tau
    rider.rotation_euler = (0, 0.42 - 0.08 * math.sin(a + 0.4), 0)
    pose_arms(Vector((0.42, -0.22, 1.74 + 0.02 * math.sin(a))), None)


CUTS = {
    # frame: hand, which way the javelin points (None: it's gone), how far he leans (forward, to his right), the horse rearing (up > 0)
    "attack": [
        (REST_HAND, REST_BLADE, 0.0, 0.0, 0.0),
        (Vector((-0.12, -0.36, 1.78)), Vector((0.9, 0.0, 0.42)), -0.08, 0.06, 0.03),
        (Vector((-0.3, -0.38, 1.88)), Vector((0.94, 0.02, 0.3)), -0.2, 0.1, 0.07),
        (Vector((-0.36, -0.38, 1.92)), Vector((0.97, 0.02, 0.2)), -0.26, 0.12, 0.09),
        (Vector((0.38, -0.26, 1.86)), None, 0.3, 0.02, -0.04),
        (Vector((0.42, -0.12, 1.46)), None, 0.42, -0.04, -0.05),
        (Vector((0.16, -0.24, 1.3)), None, 0.2, 0.04, 0.0),
        (Vector((-0.26, -0.3, 1.5)), None, 0.02, 0.14, 0.0),
        (Vector((-0.08, -0.36, 1.6)), Vector((0.25, 0.0, 0.97)), 0.0, 0.06, 0.0)],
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


posed = [None]  # the moment it's in now (making the cloth anew is what takes the time)


def death_pose(t, facing=0):
    """Horse and all: its forelegs go, it pitches over onto its side, and he's thrown clear of the saddle."""
    tip, sink, off = P.keyframes([(0.0, 0.0, 0.0, 0.0), (0.2, 0.18, 0.3, 0.1), (0.45, 0.8, 0.8, 0.55), (0.65, 1.42, 1.0, 1.0), (0.8, 1.34, 1.0, 1.0), (1.0, 1.4, 1.0, 1.0)], t)
    if posed[0] == t:  # the same moment from another side: only the way it falls is different
        P.topple(b, facing, tip, lift=0.12, slide=0.2)
        return
    posed[0] = t
    stand_pose()
    for (s, end), (hip, knee) in legs.items():
        k = sink * (1.0 if end == "front" else 0.6)
        hip.rotation_euler = (0, (-0.9 if end == "front" else 0.7) * k + 0.25 * s * k, 0)
        knee.rotation_euler = (0, (1.5 if end == "front" else -0.9) * k, 0)
    neck.rotation_euler = (0, 0.5 * sink, 0)
    rider.location = RIDER_AT + Vector((0.12 * off, -0.1 * off, 0.1 * off * (1 - off)))
    rider.rotation_euler = (0.25 * off, 0.5 * off, 0)
    cloth(0.0, 0.3 * (1 - sink))
    wings(t * 6, 0.4 * (1 - sink))
    pose_arms(REST_HAND.lerp(Vector((0.3, -0.5, 1.6)), off), REST_BLADE if t < 0.2 else None, rein=Vector((0.32, 0.16, 1.35)).lerp(Vector((0.3, 0.45, 1.75)), off))
    P.topple(b, facing, tip, lift=0.12, slide=0.2)


death_pose.per_facing = True


stand_pose()
pose_arms(REST_HAND, REST_BLADE)
P.render(b, "outrider")
if "--still" in sys.argv:
    sys.exit(0)
if "--death" in sys.argv:
    P.render_anim(b, "outrider_death", 9, death_pose)
    sys.exit(0)
P.render_anim(b, "outrider_ride", 12, ride_pose)
if "--ride" in sys.argv:
    sys.exit(0)
P.render_anim(b, "outrider_walk", 12, gallop_pose)
P.render_anim(b, "outrider_attack", 9, lambda t: cut_pose("attack", t))
P.render_anim(b, "outrider_death", 9, death_pose)
print("DONE")
