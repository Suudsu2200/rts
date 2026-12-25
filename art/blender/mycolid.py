"""Mycolid: the Faedrel worker, a squat fungus-person. A pale cream, bulb-shaped stalk body on two
stubby legs, big soft three-fingered hands, a broad domed cap in team colour with cream spots,
glowing teal gills under its rim, two glowing teal eyes peering out from under it, and a little
satchel of seeds on a vine strap.

Renders the standing sprite plus two animations:
  mycolid_walk  8 frames: a bouncy waddle, the cap bobbing and the arms swinging.
  mycolid_work  8 frames, looping: it raises both fists and pounds them down into the ground in
                front (landing at t = HIT) in a puff of glowing spores. Played while it mines,
                tends a growing building and fights.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/mycolid.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

C.reset_scene()
m = F.Mats()
b = C.Builder("mycolid")
HIP_Z, KNEE_Z = 0.42, 0.22
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.45


def thigh(y):
    b.blob(m.cream, (0.0, y, 0.34), (0.1, 0.09, 0.12))


def shin(y):
    b.rod(m.cream, (0.0, y, 0.24), (0.0, y, 0.06), 0.075, verts=12)
    b.blob(m.gill, (0.05, y, 0.05), (0.13, 0.09, 0.06))  # broad flat foot


hips, knees = P.leg_rig(b, body, 0.13, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.0, 0.27, 0.86)), P.R: Vector((0.0, -0.27, 0.86))}


def build_body(squash=0.0, cap_tilt=0.0, puff=0.0):
    """The stalk body, cap and satchel. squash flattens it (the pound), cap_tilt nods the cap
    forward, puff (0..1) shows a cloud of glowing spores at the feet."""
    with b.rebuild("body"), b.under(body):
        k = 1.0 - 0.12 * squash
        b.blob(m.cream, (0.0, 0.0, 0.66 * k), (0.27, 0.27, 0.34 * k))      # bulb belly
        b.blob(m.cream, (0.0, 0.0, 0.95 * k), (0.2, 0.2, 0.16))            # neck under the cap
        for s in (P.L, P.R):
            b.blob(m.glow, (0.19, 0.08 * s, 1.0 * k), (0.035, 0.04, 0.045))  # eyes
        b.blob(m.gill, (0.24, 0.0, 0.92 * k), (0.03, 0.08, 0.02))           # a small slit mouth
        b.rod(m.leaf, (0.12, 0.25, 0.9), (-0.14, -0.26, 0.5), 0.022, verts=6)  # vine strap
        b.blob(m.leaf, (-0.18, -0.24, 0.5), (0.1, 0.07, 0.11))             # seed satchel
        b.blob(m.glow_dim, (-0.2, -0.3, 0.55), (0.03, 0.03, 0.03))          # a seed glowing in it
        # The cap: a wide dome with a lip, glowing gills under it, cream spots on top.
        cap = Vector((0.03 + 0.12 * cap_tilt, 0.0, 1.13 * k))
        R, H = 0.44, 0.3
        b.blob(m.team, cap, (R, R, H))
        b.blob(m.glow, cap - Vector((0, 0, 0.05)), (R * 0.97, R * 0.97, 0.07))   # glowing gills at the rim
        b.blob(m.gill, cap - Vector((0, 0, 0.07)), (R * 0.8, R * 0.8, 0.07))
        for j in range(9):  # cream spots on the dome, sitting on its surface
            a = j * 2.4 + 0.4
            d = (0.1, 0.22, 0.32)[j % 3]
            z = H * math.sqrt(max(1.0 - (d / R) ** 2, 0.0))
            p = cap + Vector((math.cos(a) * d, math.sin(a) * d, z - 0.01))
            s = 0.075 - 0.015 * (j % 3)
            b.blob(m.glow if j % 4 == 1 else m.cream, p, (s, s, 0.035))
        if puff > 0.0:
            for j in range(6):
                a = j * 1.05
                p = Vector((0.5 + math.cos(a) * 0.18 * (0.5 + puff), math.sin(a) * 0.2 * (0.5 + puff), 0.06 + 0.1 * puff))
                b.blob(m.glow, p, (0.05 * (1.3 - puff), 0.05 * (1.3 - puff), 0.05 * (1.3 - puff)))


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            elbow = P.ik(SHOULDER[s], hand, 0.22, 0.22, (-0.3, 0.6 * s, -0.6))
            b.rod(m.cream, SHOULDER[s], elbow, 0.07, verts=12)
            b.blob(m.cream, elbow, (0.07,) * 3)
            b.rod(m.cream, elbow, hand, 0.065, verts=12)
            b.blob(m.cream, hand, (0.09, 0.09, 0.08))  # big soft fist
            for f in (-1, 0, 1):
                b.blob(m.gill, hand + Vector((0.07, f * 0.04, -0.03)), (0.03, 0.025, 0.025))


REST_L, REST_R = Vector((0.06, 0.36, 0.56)), Vector((0.06, -0.36, 0.56))


def stand_pose():
    P.stand(body, hips, knees)
    build_body()
    arms(REST_L, REST_R)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.location.z += 0.03 * abs(math.sin(a))  # a bouncy waddle
    body.rotation_euler = (0.08 * math.sin(a), 0, 0.1 * math.sin(a))
    swing = math.sin(a)
    build_body(cap_tilt=0.15 * abs(swing))
    arms(REST_L + Vector((0.16 * swing, 0, 0.04)), REST_R + Vector((-0.16 * swing, 0, 0.04)))


def work_pose(t):
    """Fists up over the cap, then pounded into the ground in front at t = HIT."""
    P.stand(body, hips, knees)
    up, lean, squash, puff = P.keyframes([
        (0.0, 0.2, 0.0, 0.0, 0.0),
        (0.3, 1.0, -0.15, 0.0, 0.0),     # fists raised
        (HIT, -1.0, 0.35, 1.0, 0.2),     # pounded down
        (0.6, -0.9, 0.3, 0.7, 0.8),
        (0.8, -0.2, 0.12, 0.2, 1.0),
        (1.0, 0.2, 0.0, 0.0, 0.0),
    ], t)
    knees[P.L].rotation_euler = (0, 0.2 * squash, 0)
    knees[P.R].rotation_euler = (0, 0.2 * squash, 0)
    body.rotation_euler = (0, lean, 0)
    body.location.z = -0.05 * squash
    hi = Vector((0.12, 0.0, 1.45))
    low = Vector((0.52, 0.0, 0.12))
    u, d = max(up, 0.0), max(-up, 0.0)
    l = Vector((0.2, 0.3, 0.7)).lerp(hi + Vector((0, 0.12, 0)), u).lerp(low + Vector((0, 0.12, 0)), d)
    r = Vector((0.2, -0.3, 0.7)).lerp(hi - Vector((0, 0.12, 0)), u).lerp(low - Vector((0, 0.12, 0)), d)
    build_body(squash=squash, cap_tilt=0.3 * max(lean, 0.0) * 3, puff=puff if t > HIT - 0.01 else 0.0)
    arms(l, r)


def death_pose(t, facing=0):
    """It squashes flat with the blow, springs back up, and rolls over on its cap, which bounces."""
    tip, squash, tilt, fling, puff = P.keyframes([
        (0.00, 0.00, 0.0, 0.0, 0.0, 0.0), (0.10, 0.00, 1.9, 0.1, 0.4, 0.0), (0.22, 0.05, -0.9, -0.4, 1.0, 0.0), (0.36, 0.30, -0.3, -0.7, 1.0, 0.0),
        (0.50, 0.95, 0.0, -0.9, 0.9, 0.0), (0.62, 1.85, 1.0, 0.8, 0.7, 0.4), (0.74, 1.55, -0.3, -0.3, 0.9, 0.8), (0.87, 1.80, 0.3, 0.2, 0.6, 1.0), (1.00, 1.76, 0.0, 0.0, 0.6, 1.0)], t)
    P.stand(body, hips, knees)
    kick = max(0.0, tip - 0.6)
    for s in hips:
        hips[s].rotation_euler = (0, -0.5 * kick * (1.0 if s > 0 else 0.6), 0)
    build_body(squash=squash, cap_tilt=tilt)
    arms(REST_L.lerp(Vector((0.1, 0.44, 1.02)), fling), REST_R.lerp(Vector((0.1, -0.44, 1.02)), fling))
    P.topple(b, facing, tip, lift=0.34, slide=0.45)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
stand_pose()
P.render(b, "mycolid")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "mycolid_walk", 8, walk_pose)
P.render_anim(b, "mycolid_work", 8, work_pose)
P.render_anim(b, "mycolid_death", 9, death_pose)
print("DONE")
