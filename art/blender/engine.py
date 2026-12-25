"""Infernal Engine: a demon-forged siege catapult, crawling to where it means to stay. Black iron plate over
scorched timber with hellfire showing at the seams, on four iron drums set with spikes; two ribs of some
dead titan for uprights; a horned skull chained to the prow with fire in its jaws; a furnace behind, that
kindles its shot. The throwing arm ends in an iron claw round a burning boulder.

Renders the standing sprite plus three animations:
  engine_walk    8 frames: the drums grinding round, the frame jolting.
  engine_attack  14 frames: it strains and the shot swells (1, 2), whips up (3), slams the bar (4: the
                 shot's away) and rears on its back wheels, comes down (6), then is winched back a notch
                 at a time (8 to 11) as another boulder kindles (12, 13).
  engine_death   10 frames.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/engine.py -- --frame 256 [--still]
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
timber = C.material("scorched_timber", (0.07, 0.04, 0.025), rough=0.85)
timber_hi = C.material("scorched_timber_hi", (0.1, 0.05, 0.03), rough=0.8)
skull_bone = C.material("prow_bone", (0.42, 0.36, 0.26), rough=0.6)
sinew = C.material("sinew", (0.3, 0.08, 0.05), rough=0.6)
plate = C.material("black_iron", (0.035, 0.033, 0.038), metal=0.8, rough=0.45)
seam = C.material("hell_seam", (1.0, 0.16, 0.01), rough=0.4, emit=1.3)
flame = C.material("flame", (1.0, 0.36, 0.04), rough=0.4, emit=1.5)
flame_core = C.material("flame_core", (1.0, 0.75, 0.25), rough=0.4, emit=1.7)
b = C.Builder("engine")
HIT = 0.35

S = 0.78                    # the whole engine is built at this scale so it fits the frame
WHEEL_R = 0.3 * S
AXLES = (0.62 * S, -0.62 * S)
TRACK = 0.5 * S
PIVOT = Vector((-0.12 * S, 0.0, 0.78 * S))
ARM_L = 0.95 * S
REST, STOP = 192.0, 98.0    # arm angles (degrees from forward, in the side plane): lying back, hitting the bar


def v(x, y, z):
    return Vector((x * S, y * S, z * S))


hubs = {(ax, s): b.pivot("hub", (ax, s * TRACK, WHEEL_R)) for ax in AXLES for s in (-1, 1)}
hull = b.pivot("hull", (AXLES[1], 0.0, WHEEL_R))        # everything but the wheels
beam = b.pivot("beam", tuple(PIVOT), parent=hull)       # the throwing arm


def strand(mat, pts, radii, tip=True):
    """A run of rounded pieces through pts, tapering through radii: horns, claws, chain."""
    for i in range(len(pts) - 1):
        last = tip and i == len(pts) - 2
        b.cone(mat, pts[i], pts[i + 1], radii[i], verts=8, radius2=0.004 if last else radii[i + 1], smooth=True)
        if not last:
            b.blob(mat, pts[i + 1], (radii[i + 1],) * 3)


def wheels(spin=0.0):
    with b.rebuild("wheels"):
        for ax in AXLES:
            b.rod(m.iron, (ax, -TRACK - 0.08 * S, WHEEL_R), (ax, TRACK + 0.08 * S, WHEEL_R), 0.045 * S, verts=8)  # axle
            for s in (-1, 1):
                c = Vector((ax, s * TRACK, WHEEL_R))
                with b.under(hubs[(ax, s)]):
                    out = Vector((0, s, 0))
                    b.rod(plate, c - out * 0.075 * S, c + out * 0.075 * S, WHEEL_R, verts=20)              # a drum of black iron
                    b.rod(timber, c + out * 0.07 * S, c + out * 0.082 * S, WHEEL_R * 0.86, verts=20)
                    b.ring(m.rust, c + out * 0.07 * S, WHEEL_R * 0.95, 0.03 * S, axis="Y")
                    b.ring(m.rust, c - out * 0.07 * S, WHEEL_R * 0.95, 0.03 * S, axis="Y")
                    b.blob(plate, c + out * 0.085 * S, (0.1 * S, 0.05 * S, 0.1 * S))                       # hub, with a boss of bone
                    b.cone(m.bone, c + out * 0.1 * S, c + out * 0.24 * S, 0.05 * S, verts=8)
                    for k in range(6):                                           # iron spokes, turning
                        a = spin + k * math.tau / 6
                        d = Vector((math.cos(a), 0, math.sin(a)))
                        b.cone(m.iron, c + out * 0.09 * S + d * 0.05 * S, c + out * 0.085 * S + d * WHEEL_R * 0.9, 0.03 * S, verts=6, radius2=0.018 * S)
                    for k in range(9):                                           # and great spikes round the rim
                        a = spin + (k + 0.5) * math.tau / 9
                        d = Vector((math.cos(a), 0, math.sin(a)))
                        b.cone(m.iron, c + d * WHEEL_R * 0.94, c + d * (WHEEL_R + 0.1 * S), 0.045 * S, verts=6)


def frame(jolt=0.0, recoil=0.0, stoke=0.0, wave=0.0, winch=0.0):
    """The hull: black iron plate over scorched timber, hellfire showing through its seams; two great
    ribs of some dead thing for the uprights; a horned skull for a prow; the furnace behind that feeds
    it. jolt bobs it on the road; recoil tips the front up as the arm slams the bar; stoke is how hard
    the furnace burns; wave runs along the banners; winch turns the drum."""
    with b.rebuild("frame"), b.under(hull):
        lift = Vector((0, 0, 0.03 * S * jolt))

        def at(x, y, z):
            p = v(x, y, z)                                                    # tip about the rear axle for recoil
            dx = p.x - AXLES[1]
            return Vector((p.x, p.y, p.z + dx * 0.16 * recoil)) + lift
        for s in (-1, 1):                                                    # side rails, plated and studded
            b.rod(timber, at(-0.92, 0.4 * s, 0.42), at(0.92, 0.4 * s, 0.42), 0.075 * S)
            for x0, x1 in ((-0.9, -0.36), (-0.27, 0.27), (0.36, 0.9)):
                q0, q1 = at(x0, 0.43 * s, 0.45), at(x1, 0.43 * s, 0.45)
                b.rod(plate, q0, q1, 0.09 * S)
                for f in (0.08, 0.5, 0.92):
                    b.blob(m.rust, q0.lerp(q1, f) + v(0, 0.08 * s, 0.05), (0.025 * S,) * 3)
            for x in (-0.315, 0.315):                                        # fire in the gaps between them
                b.blob(seam, at(x, 0.42 * s, 0.45), (0.055 * S, 0.085 * S, 0.085 * S))
        for x in (-0.82, -0.3, 0.4, 0.82):                                   # cross beams
            b.rod(timber, at(x, -0.4, 0.42), at(x, 0.4, 0.42), 0.055 * S)
        for k in range(4):                                                   # deck plates over the fire
            y = (k - 1.5) * 0.17
            b.rod(timber_hi, at(-0.28, y, 0.45), at(0.78, y, 0.45), 0.062 * S, verts=8)
        for k in range(3):
            y = (k - 1) * 0.17
            b.rod(seam, at(-0.1, y, 0.485), at(0.6, y, 0.485), 0.014 * S, verts=6)
        for s in (-1, 1):                                                    # the uprights: ribs, curving in over it
            rib = [at(0.28, 0.42 * s, 0.5), at(0.2, 0.47 * s, 0.75), at(0.12, 0.46 * s, 1.0), at(0.05, 0.38 * s, 1.24), at(0.0, 0.24 * s, 1.42), at(-0.03, 0.1 * s, 1.52)]
            strand(m.bone, rib, [r * S for r in (0.1, 0.095, 0.085, 0.075, 0.06, 0.04)])
            for i in (1, 3):
                d = (rib[i + 1] - rib[i]).normalized()
                b.cone(m.iron, rib[i] - d * 0.035 * S, rib[i] + d * 0.035 * S, 0.108 * S, verts=12, radius2=0.1 * S)
                b.cone(m.iron, rib[i] + v(0, 0.08 * s, 0), rib[i] + v(0.02, 0.23 * s, 0.05), 0.04 * S, verts=6)
            back = [at(-0.45, 0.4 * s, 0.48), at(-0.28, 0.43 * s, 0.78), at(-0.06, 0.4 * s, 1.05), at(0.04, 0.37 * s, 1.2)]
            strand(m.bone_dark, back, [r * S for r in (0.07, 0.065, 0.055, 0.05)], tip=False)
        b.rod(plate, at(0.03, -0.4, 1.27), at(0.03, 0.4, 1.27), 0.075 * S)   # crossbar
        b.rod(m.leather, at(-0.02, -0.2, 1.27), at(-0.02, 0.2, 1.27), 0.1 * S)  # its pad
        for s in (-1, 1):
            b.ring(m.iron, at(-0.12, 0.33 * s, 0.78), 0.12 * S, 0.035 * S, axis="Y")
        b.rod(sinew, at(-0.12, -0.33, 0.78), at(-0.12, 0.33, 0.78), 0.1 * S, verts=12)   # twisted sinew
        for k in range(7):
            y = -0.27 + 0.09 * k
            b.ring(m.crimson if stoke < 0.6 or k % 2 else seam, at(-0.12, y, 0.78), 0.1 * S, 0.016 * S, axis="Y")

        # The prow: a great horned skull lashed on, fire behind its eyes and in its open jaws.
        sk = at(1.0, 0.0, 0.6)

        def on(x, y, z):
            return sk + v(x, y, z)
        b.blob(skull_bone, on(-0.02, 0, 0.05), (0.2 * S, 0.2 * S, 0.17 * S))
        b.cone(skull_bone, on(0.02, 0, 0.0), on(0.27, 0, -0.1), 0.145 * S, verts=12, radius2=0.085 * S, smooth=True)
        b.blob(seam, on(0.12, 0, -0.17), (0.14 * S, 0.075 * S, 0.05 * S))
        for s in (-1, 1):
            strand(m.bone_dark, [on(-0.04, 0.14 * s, -0.12), on(0.1, 0.12 * s, -0.24), on(0.28, 0.05 * s, -0.24)], [0.045 * S, 0.042 * S, 0.035 * S], tip=False)   # jaw
            for k in range(3):
                b.cone(m.bone, on(0.26 - 0.075 * k, (0.055 + 0.02 * k) * s, -0.13), on(0.27 - 0.075 * k, (0.06 + 0.02 * k) * s, -0.235), 0.02 * S, verts=6)
            b.blob(m.soot, on(0.13, 0.1 * s, 0.06), (0.055 * S, 0.05 * S, 0.05 * S))
            b.blob(flame, on(0.15, 0.105 * s, 0.06), (0.036 * S, 0.034 * S, 0.034 * S))
            b.cone(skull_bone, on(0.19, 0.03 * s, 0.12), on(0.05, 0.19 * s, 0.17), 0.035 * S, verts=8, radius2=0.03 * S, smooth=True)     # brows
            strand(m.bone_dark, [on(-0.06, 0.15 * s, 0.13), on(-0.1, 0.32 * s, 0.22), on(-0.02, 0.46 * s, 0.34), on(0.13, 0.5 * s, 0.47), on(0.27, 0.46 * s, 0.56)],
                   [r * S for r in (0.075, 0.066, 0.052, 0.034)])                                   # horns
            for f, r in ((0.3, 0.076), (0.75, 0.07)):
                q = on(-0.06, 0.15 * s, 0.13).lerp(on(-0.1, 0.32 * s, 0.22), f)
                b.blob(m.iron, q, (r * S, 0.022 * S, r * S))
            for k in range(6):                                               # chained to the hull
                f = k / 5
                b.blob(m.iron, at(0.62 + 0.3 * f, (0.42 - 0.2 * f) * s, 0.56 + 0.1 * f - 0.08 * math.sin(f * math.pi)), (0.036 * S, 0.026 * S, 0.026 * S))
        # The furnace behind, that kindles its shot: an iron belly with a grate, two short stacks.
        fu = at(-0.66, 0.0, 0.58)
        b.blob(plate, fu, (0.23 * S, 0.27 * S, 0.21 * S))
        b.ring(m.rust, fu, 0.255 * S, 0.022 * S, axis="X")
        b.blob(flame if stoke > 0.5 else seam, fu + v(-0.12, 0, 0.0), (0.135 * S, 0.17 * S, 0.12 * S))
        for k in range(4):
            y = (k - 1.5) * 0.08
            b.rod(m.iron, fu + v(-0.25, y, -0.12), fu + v(-0.23, y, 0.13), 0.016 * S, verts=6)
        for s in (-1, 1):
            q = fu + v(0.02, 0.2 * s, 0.1)
            b.cone(plate, q, q + v(-0.05, 0.05 * s, 0.32), 0.065 * S, verts=10, radius2=0.05 * S)
            b.ring(m.rust, q + v(-0.05, 0.05 * s, 0.32), 0.05 * S, 0.018 * S, axis="Z")
            b.cone(flame, q + v(-0.05, 0.05 * s, 0.3), q + v(-0.08, 0.05 * s, 0.4 + 0.14 * stoke + 0.03 * math.sin(wave + s)), 0.042 * S, verts=8)
        b.rod(timber, at(-0.95, -0.34, 0.55), at(-0.95, 0.34, 0.55), 0.06 * S, verts=8)  # the winch drum, and its handles
        for s in (-1, 1):
            for k in range(4):
                a = winch + k * math.pi / 2
                b.rod(m.rust, at(-0.95, 0.37 * s, 0.55), at(-0.95 + 0.13 * math.cos(a), 0.37 * s, 0.55 + 0.13 * math.sin(a)), 0.018 * S, verts=6)
        for s in (-1, 1):                                                    # banners in the team colour on rear posts
            post = at(-0.84, 0.47 * s, 0.42)
            top = post + v(0, 0, 1.02)
            b.rod(timber, post, top, 0.032 * S, verts=6)
            b.cone(m.bone, top, top + v(0, 0, 0.15), 0.035 * S, verts=6)
            for k in range(5):
                x = -0.045 - 0.055 * k
                rip = 0.05 * math.sin(wave - k * 0.9)
                q = top + v(x, rip * (0.4 + 0.2 * k), -0.04)
                long = (0.52, 0.44, 0.52, 0.4, 0.46)[k]
                strand(m.team, [q, q + v(-0.02, rip * 0.4, -long * 0.6), q + v(-0.03, rip * 0.8, -long)], [0.036 * S, 0.037 * S])
            b.rod(m.iron, top + v(0.0, 0, -0.03), top + v(-0.3, 0, -0.03), 0.016 * S, verts=6)
        for s in (-1, 1):                                                    # skulls of the last lot, along the side
            b.blob(m.bone, at(0.06, 0.535 * s, 0.44), (0.06 * S, 0.05 * S, 0.065 * S))
            b.blob(m.soot, at(0.08, 0.578 * s, 0.45), (0.018 * S, 0.012 * S, 0.018 * S))
            b.blob(m.soot, at(0.035, 0.578 * s, 0.45), (0.018 * S, 0.012 * S, 0.018 * S))


def arm(angle_deg, ball=1.0, recoil=0.0, stoke=0.0, wave=0.0, bow=0.0):
    """The throwing arm at an angle (degrees from forward, in the side plane): an iron claw at its end
    grips a burning boulder of size `ball` (0 = none). bow bends it as it's hauled back or whips."""
    with b.rebuild("arm"), b.under(beam):
        a = math.radians(angle_deg)
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        up = Vector((-math.sin(a), 0.0, math.cos(a)))  # off the arm, the way the claw opens
        if angle_deg < 180.0 or up.z < 0.0:
            pass
        up = -up if up.z < 0.0 and angle_deg > 150.0 else up
        pv = PIVOT + Vector((0, 0, (PIVOT.x - AXLES[1]) * 0.16 * recoil))
        pts = [pv + d * ARM_L * f + up * bow * 0.16 * S * f * f for f in (-0.12, 0.25, 0.55, 0.8, 1.0)]
        strand(timber, pts, [r * S for r in (0.08, 0.082, 0.074, 0.066, 0.06)], tip=False)
        for i in (1, 2, 3):
            e = (pts[i + 1] - pts[i]).normalized()
            b.cone(m.rust, pts[i] - e * 0.03 * S, pts[i] + e * 0.03 * S, 0.098 * S, verts=10, radius2=0.095 * S)
        tip = pts[-1]
        cup = tip + up * 0.09 * S + d * 0.05 * S
        b.blob(m.iron, tip + up * 0.02 * S, (0.095 * S,) * 3)
        r = 0.2 * S
        open_ = 1.0 if ball > 0 else 1.25
        for k in range(5):                                 # the claw
            q = k * math.tau / 5 + 0.3
            o = Vector((0, math.cos(q), 0)) + d * math.sin(q)
            strand(m.iron, [tip, tip + o * r * 0.8 * open_ - up * 0.0, tip + o * r * 1.12 * open_ + up * 0.15 * S, tip + o * r * 0.86 * open_ + up * 0.3 * S], [0.045 * S, 0.042 * S, 0.034 * S])
        if ball > 0.0:
            fb = cup + up * 0.10 * S
            R = 0.185 * S * ball
            b.blob(m.soot, fb, (R, R, R))
            for k in range(14):                            # cracked rock, the fire inside it showing
                h = 1 - 2 * (k + 0.5) / 14
                q = k * 2.39996
                n = Vector((math.sqrt(1 - h * h) * math.cos(q), math.sqrt(1 - h * h) * math.sin(q), h))
                b.blob(seam if k % 3 else flame, fb + n * R * 0.72, (R * 0.42,) * 3)
            for k in range(9):                             # flames licking up off it
                q = k * 2.39996 + wave
                o = Vector((math.cos(q), math.sin(q), 0)) * R * 0.75 * math.sqrt((k + 0.5) / 9)
                long = R * (1.5 + 0.9 * stoke + 0.45 * math.sin(wave * 2 + k * 2.1)) * (1.25 - 0.09 * k)
                foot = fb + o + Vector((0, 0, R * 0.35))
                b.cone(flame if k % 3 else flame_core, foot, foot + Vector((-0.16 * long, 0.0, long)) + o * 0.1, R * 0.42, verts=8)


def stand_pose():
    wheels(0.0)
    frame()
    arm(REST)


def walk_pose(t):
    a = t * math.tau
    wheels(-t * math.tau * 0.5)  # half a turn a cycle (stride = pi * r)
    jolt = abs(math.sin(a * 2))
    frame(jolt=jolt, wave=a)
    arm(REST - 2.5 * math.sin(a * 2), ball=1.0, wave=a, bow=0.12 * math.sin(a * 2 + 1.0))


SHOT = [    # arm angle, ball, recoil, stoke, bow, winch turns: unit_feel.gd plays these by feel
    (REST, 1.0, 0.0, 0.0, 0.0, 0.0),
    (REST + 4.0, 1.12, -0.12, 0.5, 0.35, 0.0),      # it strains back against the catch, and the shot swells
    (REST + 7.0, 1.24, -0.2, 1.0, 0.6, 0.0),
    (STOP + 38.0, 1.2, 0.2, 1.0, -0.9, 0.0),        # loosed: the arm bends with it
    (STOP, 0.0, 1.0, 1.0, 0.8, 0.0),                # it slams the bar, and the whole engine goes up on its back wheels
    (STOP + 9.0, 0.0, 0.8, 0.8, -0.35, 0.0),
    (STOP + 1.0, 0.0, -0.3, 0.5, 0.2, 0.0),         # and comes down
    (STOP + 3.0, 0.0, 0.1, 0.3, 0.0, 0.0),
    (STOP + 22.0, 0.0, 0.0, 0.15, 0.1, 0.8),        # hauled down again, a notch at a time
    (STOP + 48.0, 0.0, 0.0, 0.1, 0.12, 1.6),
    (STOP + 74.0, 0.0, 0.0, 0.2, 0.14, 2.4),
    (REST, 0.0, 0.0, 0.5, 0.0, 3.1),
    (REST, 0.45, 0.0, 0.9, 0.0, 3.1),               # and another kindles in the claw
    (REST, 0.78, 0.0, 0.5, 0.0, 3.1)]


def attack_pose(t):
    k = int(round(t * len(SHOT)))
    ang, ball, recoil, stoke, bow, winch = SHOT[k]
    wheels(0.0)
    frame(recoil=recoil, stoke=stoke, wave=k * 1.3, winch=winch)
    arm(ang, ball=ball, recoil=recoil, stoke=stoke, wave=k * 1.3, bow=bow)


def death_pose(t, facing=0):
    """It flies apart under its own strain: the arm snaps loose, a wheel goes, the near corner drops, the
    others splay flat and the whole frame lands on its belly and burns."""
    drop, heel, dive, snap, off = P.keyframes([
        (0.00, 0.00, 0.00, 0.00, 0.0, 0.0), (0.10, -0.06, -0.06, -0.10, 0.15, 0.05), (0.24, 0.04, 0.10, -0.04, 0.5, 0.3), (0.38, 0.30, 0.22, 0.10, 0.9, 0.6),
        (0.52, 0.75, 0.12, 0.16, 1.3, 0.85), (0.62, 1.06, -0.05, 0.05, 1.7, 1.0), (0.72, 0.88, 0.05, 0.03, 1.5, 1.08), (0.84, 1.00, 0.03, 0.05, 1.62, 1.0), (1.00, 1.00, 0.03, 0.05, 1.6, 1.0)], t)
    wheels(-0.6 * off)
    frame()
    arm(REST, ball=max(0.0, 1.0 - 1.6 * t))
    hull.location = (AXLES[1], 0.0, WHEEL_R - drop * 0.26 * S)
    hull.rotation_euler = (heel, dive, 0.12 * off)
    beam.rotation_euler = (0.35 * snap, 0.30 * snap, 0.55 * snap)
    for i, ((ax, s), hub) in enumerate(hubs.items()):
        f = max(0.0, min((off - 0.12 * i) / (1.0 - 0.12 * i), 1.1))
        roll = 1.45 * f
        hub.rotation_euler = (s * roll, 0, 0.3 * f * (1 if i % 2 else -1))
        hub.location = (ax + 0.12 * f * (1 if ax > 0 else -1), s * (TRACK + 0.2 * S * f), WHEEL_R * abs(math.cos(roll)) + 0.07 * S * abs(math.sin(roll)))



death_pose.per_facing = True


stand_pose()
P.render(b, "engine")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "engine_walk", 8, walk_pose)
P.render_anim(b, "engine_attack", 14, attack_pose)
P.render_anim(b, "engine_death", 10, death_pose)
print("DONE")
