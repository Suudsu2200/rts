"""Infernal Engine: a demon-forged catapult. A heavy chassis of scorched black timber bound in
rusted iron, on four great iron-shod wheels studded with spikes; a horned skull lashed to the
prow, team-colour banners on the rear posts, a brazier of hellfire riding behind. Its single
throwing arm is sprung by a twisted skein of sinew between two great uprights and stopped by a
padded crossbar; at rest the arm lies back, its iron bucket cradling a churning ball of hellfire.

Renders the standing sprite plus two animations:
  engine_walk    8 frames: the wheels grinding round, the frame jolting and the arm rattling.
  engine_attack  8 frames: the arm whips up and slams the crossbar (t = HIT), the fireball
                 leaves, the whole frame bucks, then the crew winch the arm back down and a new
                 ball kindles in the bucket.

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


def wheels(spin=0.0):
    with b.rebuild("wheels"):
        for ax in AXLES:
            b.rod(m.iron, (ax, -TRACK - 0.08 * S, WHEEL_R), (ax, TRACK + 0.08 * S, WHEEL_R), 0.035 * S, verts=8)  # axle
            for s in (-1, 1):
                c = Vector((ax, s * TRACK, WHEEL_R))
                with b.under(hubs[(ax, s)]):
                    b.rod(timber, c - Vector((0, 0.05 * S, 0)), c + Vector((0, 0.05 * S, 0)), WHEEL_R, verts=20)
                    b.ring(m.rust, c + Vector((0, 0.055 * S * s, 0)), WHEEL_R * 0.97, 0.025 * S, axis="Y")   # iron tyre
                    b.ring(m.iron, c + Vector((0, 0.06 * S * s, 0)), WHEEL_R * 0.35, 0.02 * S, axis="Y")
                    b.blob(m.iron, c + Vector((0, 0.07 * S * s, 0)), (0.06 * S, 0.03 * S, 0.06 * S))       # hub
                    for k in range(6):                                           # spokes, turning
                        a = spin + k * math.tau / 6
                        d = Vector((math.cos(a), 0, math.sin(a)))
                        b.rod(timber_hi, c + Vector((0, 0.06 * S * s, 0)) + d * 0.05 * S, c + Vector((0, 0.06 * S * s, 0)) + d * WHEEL_R * 0.9, 0.018 * S, verts=5)
                    for k in range(8):                                           # spikes round the rim
                        a = spin + (k + 0.5) * math.tau / 8
                        d = Vector((math.cos(a), 0, math.sin(a)))
                        b.cone(m.iron, c + d * WHEEL_R * 0.95, c + d * (WHEEL_R + 0.08 * S), 0.025 * S, verts=4)


def frame(jolt=0.0, recoil=0.0):
    """The chassis, uprights, crossbar, skull prow, banners and brazier. jolt bobs it on the
    road; recoil tips the front up as the arm slams the bar."""
    with b.rebuild("frame"), b.under(hull):
        lift = Vector((0, 0, 0.02 * S * jolt))
        def at(x, y, z):
            # Tip about the rear axle for recoil.
            p = v(x, y, z)
            dx = p.x - AXLES[1]
            return Vector((p.x, p.y, p.z + dx * 0.12 * recoil)) + lift
        for s in (-1, 1):                                                    # side rails
            b.box(timber, at(0.0, 0.42 * s, 0.42), (1.75 * S, 0.12 * S, 0.12 * S), bevel=0.01)
            for x in (-0.6, 0.0, 0.6):
                b.box(m.rust, at(x, 0.42 * s, 0.42), (0.05 * S, 0.135 * S, 0.135 * S), bevel=0.005)
        for x in (-0.82, -0.2, 0.45, 0.85):                                  # cross beams
            b.box(timber, at(x, 0.0, 0.42), (0.1 * S, 0.9 * S, 0.09 * S), bevel=0.01)
        b.box(timber_hi, at(0.15, 0.0, 0.47), (1.0 * S, 0.7 * S, 0.03 * S), bevel=0.005)   # deck planks
        for s in (-1, 1):                                                    # the uprights and their braces
            b.box(timber, at(0.05, 0.32 * s, 0.9), (0.13 * S, 0.11 * S, 0.95 * S), bevel=0.01)
            b.rod(timber, at(0.55, 0.36 * s, 0.48), at(0.08, 0.34 * s, 1.15), 0.04 * S, verts=6)
            b.rod(timber, at(-0.45, 0.36 * s, 0.48), at(0.0, 0.34 * s, 1.0), 0.035 * S, verts=6)
            b.cone(m.bone, at(0.05, 0.32 * s, 1.37), at(0.08, 0.36 * s, 1.55), 0.04 * S, verts=6)  # bone finials
        b.box(timber, at(0.05, 0.0, 1.3), (0.14 * S, 0.8 * S, 0.12 * S), bevel=0.01)   # crossbar
        b.box(m.leather, at(-0.02, 0.0, 1.28), (0.08 * S, 0.4 * S, 0.14 * S), bevel=0.03)  # its pad
        for s in (-1, 1):                                                    # the sinew skein's iron cheeks
            b.ring(m.iron, at(-0.12, 0.3 * s, 0.78), 0.1 * S, 0.03 * S, axis="Y")
        b.rod(sinew, at(-0.12, -0.32, 0.78), at(-0.12, 0.32, 0.78), 0.085 * S, verts=12)   # twisted sinew
        for k in range(5):
            y = -0.24 + 0.12 * k
            b.ring(m.crimson, at(-0.12, y, 0.78), 0.09 * S, 0.012 * S, axis="Y")
        # The prow: a horned skull lashed on, glowing eyes.
        sk = at(1.02, 0.0, 0.5)
        b.blob(skull_bone, sk, (0.15 * S, 0.17 * S, 0.15 * S))
        b.blob(m.bone_dark, sk + v(0.1, 0.0, -0.08), (0.08 * S, 0.12 * S, 0.06 * S))
        for s in (-1, 1):
            b.blob(m.eye_red, sk + v(0.11, 0.07 * s, 0.03), (0.03 * S, 0.03 * S, 0.025 * S))
            c0 = sk + v(-0.02, 0.12 * s, 0.08)
            pts = [c0]
            for k in range(1, 5):
                pts.append(c0 + v(0.05 * k, (0.08 + 0.02 * k) * s, 0.1 * k - 0.025 * k * k))
            for k in range(4):
                b.rod(m.bone_dark, pts[k], pts[k + 1], (0.045 - 0.009 * k) * S, verts=7)
        for s in (-1, 1):                                                    # rear posts with team banners
            post = at(-0.85, 0.4 * s, 0.42)
            b.rod(timber, post, post + v(0, 0, 0.75), 0.03 * S, verts=6)
            b.box(m.team, post + v(-0.06, 0, 0.55), (0.12 * S, 0.02 * S, 0.32 * S), bevel=0.005)
            b.cone(m.team, post + v(-0.06, 0, 0.39), post + v(-0.06, 0, 0.3), 0.06 * S, verts=4)
            b.cone(m.bone, post + v(0, 0, 0.75), post + v(0, 0, 0.86), 0.025 * S, verts=5)
        br = at(-0.62, 0.0, 0.5)                                             # brazier of hellfire behind
        b.cone(m.iron, br, br + v(0, 0, 0.16), 0.07 * S, verts=8, radius2=0.12 * S)
        b.blob(m.fire, br + v(0, 0, 0.18), (0.08 * S, 0.08 * S, 0.06 * S))
        b.blob(m.fire_dim, br + v(0, 0, 0.22), (0.11 * S, 0.11 * S, 0.08 * S))
        b.rod(m.iron, at(-0.95, -0.3, 0.55), at(-0.95, 0.3, 0.55), 0.04 * S, verts=8)  # the winch drum
        b.ring(m.rust, at(-0.95, 0.33, 0.55), 0.08 * S, 0.015 * S, axis="Y")


def arm(angle_deg, ball=1.0, recoil=0.0):
    """The throwing arm at an angle (degrees from forward, in the side plane), the bucket at its
    end with a fireball of size `ball` (0 = none)."""
    with b.rebuild("arm"), b.under(beam):
        a = math.radians(angle_deg)
        d = Vector((math.cos(a), 0.0, math.sin(a)))
        pv = PIVOT + Vector((0, 0, (PIVOT.x - AXLES[1]) * 0.12 * recoil))
        tip = pv + d * ARM_L
        b.rod(timber, pv - d * 0.1 * S, tip, 0.06 * S, verts=8)
        for k in (0.3, 0.65):
            b.ring(m.rust, pv + d * ARM_L * k, 0.065 * S, 0.015 * S, axis="X")
        # The bucket: an iron cup at the end, opening away from the arm's swing.
        up = Vector((-math.sin(a), 0.0, math.cos(a)))  # perpendicular, toward the bucket's mouth
        cup = tip + up * 0.06 * S
        b.cone(m.iron, cup - up * 0.06 * S, cup + up * 0.08 * S, 0.1 * S, verts=10, radius2=0.16 * S)
        for k in range(4):
            q = k * math.tau / 4 + 0.4
            rim = cup + up * 0.08 * S + Vector((0, math.cos(q), 0)) * 0.15 * S + d * math.sin(q) * 0.15 * S
            b.cone(m.iron, rim, rim + up * 0.07 * S, 0.02 * S, verts=4)
        if ball > 0.0:
            fb = cup + up * 0.14 * S
            b.blob(m.fire, fb, (0.13 * S * ball,) * 3)
            b.blob(m.fire_dim, fb, (0.19 * S * ball,) * 3)
            b.blob(m.soot, fb + Vector((0, 0, 0.12 * S * ball)), (0.06 * S * ball, 0.06 * S * ball, 0.03 * S * ball))


def stand_pose():
    wheels(0.0)
    frame()
    arm(REST)


def walk_pose(t):
    a = t * math.tau
    wheels(-t * math.tau * 0.5)  # half a turn a cycle (stride = pi * r)
    jolt = abs(math.sin(a * 2))
    frame(jolt=jolt)
    arm(REST - 2.0 * math.sin(a * 2), ball=1.0)


def attack_pose(t):
    ang, ball, recoil = P.keyframes([
        (0.0, REST, 1.0, 0.0),
        (0.12, REST + 4.0, 1.1, 0.0),       # strains back against the catch
        (0.3, STOP + 20.0, 1.0, 0.0),       # whipping up
        (HIT, STOP, 0.0, 1.0),              # slams the bar: the fireball's gone
        (0.45, STOP + 6.0, 0.0, -0.4),      # the frame bucks and settles
        (0.55, STOP, 0.0, 0.2),
        (0.9, REST, 0.0, 0.0),              # winched back down
        (1.0, REST, 0.9, 0.0),              # a new ball kindles
    ], t)
    wheels(0.0)
    frame(recoil=recoil)
    arm(ang, ball=ball, recoil=recoil)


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
P.render_anim(b, "engine_attack", 8, attack_pose)
P.render_anim(b, "engine_death", 10, death_pose)
print("DONE")
