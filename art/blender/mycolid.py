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


V = Vector
flesh = C.material("mycolid_flesh", (0.8, 0.68, 0.48), rough=0.8)
flesh_low = C.material("mycolid_flesh_low", (0.58, 0.45, 0.28), rough=0.85)
blush = C.material("mycolid_blush", (0.85, 0.38, 0.26), rough=0.8)
wart = C.material("mycolid_wart", (0.9, 0.84, 0.68), rough=0.85)
cap_low = C.material("mycolid_cap_low", (0.6, 0.6, 0.6), rough=0.75, team=True)
ink = C.material("mycolid_ink", (0.02, 0.02, 0.015), rough=0.4)
shell = C.material("snail_shell", (0.55, 0.28, 0.1), rough=0.5)
shell_hi = C.material("snail_shell_hi", (0.85, 0.6, 0.3), rough=0.5)
snail = C.material("snail", (0.55, 0.5, 0.35), rough=0.6)


def thigh(y):
    b.blob(flesh, (0.0, y, 0.34), (0.105, 0.095, 0.125))


def shin(y):
    P.strand(b, flesh, [V((0.0, y, 0.26)), V((0.0, y, 0.07))], [0.078, 0.07], tip=False)
    b.blob(flesh_low, (0.045, y, 0.045), (0.125, 0.09, 0.05))              # broad flat foot
    for k in (-1, 0, 1):
        b.blob(flesh, (0.155, y + 0.052 * k, 0.035), (0.035, 0.03, 0.03))


hips, knees = P.leg_rig(b, body, 0.13, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.0, 0.27, 0.86)), P.R: Vector((0.0, -0.27, 0.86))}


def build_body(squash=0.0, cap_tilt=0.0, puff=0.0, blink=False):
    """The stalk body, cap and satchel. squash flattens it (the pound), cap_tilt nods the cap
    forward, puff (0..1) shows a cloud of glowing spores at the feet."""
    with b.rebuild("body"), b.under(body):
        k = 1.0 - 0.12 * squash
        fat = 1.0 + 0.1 * squash
        b.blob(flesh, (0.0, 0.0, 0.62 * k), (0.27 * fat, 0.28 * fat, 0.3 * k))    # a belly like a bulb
        b.blob(flesh, (0.0, 0.0, 0.9 * k), (0.2, 0.2, 0.2))
        for q in range(16):                                                 # the skirt round its neck, frilled
            a = q / 16 * math.tau
            c, s = math.cos(a), math.sin(a)
            if c > 0.75:
                continue
            P.strand(b, wart if q % 2 else flesh, [V((c * 0.17, s * 0.17, 0.86 * k)), V((c * 0.255, s * 0.265, 0.8 * k)), V((c * 0.3, s * 0.31, (0.72 - 0.03 * (q % 2)) * k))], [0.034, 0.046, 0.034], tip=False)
        for s in (P.L, P.R):
            b.blob(ink, (0.185, 0.08 * s, 0.965 * k), (0.024, 0.032, 0.012 if blink else 0.044))    # button eyes, a light in each
            if not blink:
                b.blob(m.glow, (0.207, 0.074 * s, 0.982 * k), (0.009, 0.012, 0.015))
            b.blob(blush, (0.172, 0.135 * s, 0.905 * k), (0.02, 0.034, 0.024))
        P.strand(b, ink, [V((0.2, 0.04, 0.9 * k)), V((0.208, 0.0, 0.888 * k)), V((0.2, -0.04, 0.9 * k))], [0.009, 0.012, 0.009], tip=False)    # and a smile
        P.strand(b, m.leaf, [V((0.17, 0.19, 0.78 * k)), V((0.23, 0.02, 0.64 * k)), V((0.12, -0.24, 0.5 * k)), V((-0.14, -0.27, 0.46 * k))], [0.02] * 4, tip=False)   # vine strap
        b.blob(m.bark_light, (-0.12, -0.31, 0.44 * k), (0.11, 0.075, 0.115))        # a satchel, with something sprouting in it
        for q in range(4):
            a = q * 1.6
            F.blade(b, m.leaf if q % 2 else m.moss_light, (-0.12, -0.31, 0.53 * k), (math.cos(a) * 0.6, math.sin(a) * 0.5 - 0.2, 0.9), 0.15, 0.042, face=(0, 0, 1))
        b.blob(m.glow, (-0.12, -0.36, 0.52 * k), (0.028, 0.028, 0.028))
        # The cap: a dome with its edge rolled under, gills behind it, warts, and passengers.
        cap = V((0.02 + 0.12 * cap_tilt, 0.0, 1.1 * k))
        lean = V((0.12 * cap_tilt, 0, 0))
        R, H = 0.46, 0.32 * (1 - 0.18 * squash)
        dome = lambda d, a, up=0.0: cap + V((math.cos(a) * d * R, math.sin(a) * d * R, H * math.sqrt(max(1 - d * d, 0.0)) + up)) + lean * (1 - d)
        rings = (0.0, 0.25, 0.48, 0.68, 0.84, 0.95, 1.0)
        vs, fs, n = [], [], 28
        for d in rings:
            for q in range(n):
                a = q / n * math.tau
                vs.append(dome(d * (1 + 0.025 * math.sin(a * 5) * d), a))
        for r_ in range(len(rings) - 1):
            for q in range(n):
                fs.append([r_ * n + q, r_ * n + (q + 1) % n, (r_ + 1) * n + (q + 1) % n, (r_ + 1) * n + q])
        P.sheet(b, m.team, vs[: 5 * n], fs[: 4 * n])
        b.blob(m.team, cap + V((0, 0, H * 0.35)) + lean * 0.5, (R * 0.82, R * 0.82, H * 0.6))
        P.strand(b, cap_low, [dome(0.96 * (1 + 0.025 * math.sin(q / n * math.tau * 5)), q / n * math.tau, -0.035) for q in range(n + 1)], [0.052] * (n + 1), tip=False)
        P.strand(b, m.team, [dome(0.9, q / n * math.tau, -0.0) for q in range(n + 1)], [0.045] * (n + 1), tip=False)
        for q in range(22):                                                 # gills, lit from inside
            a = q / 22 * math.tau
            P.strand(b, m.glow_dim if q % 2 else m.gill, [cap + V((math.cos(a) * 0.17, math.sin(a) * 0.17, -0.06)), cap + V((math.cos(a) * 0.41, math.sin(a) * 0.41, -0.04))], [0.016, 0.016], tip=False)
        b.blob(m.gill, cap - V((0, 0, 0.05)), (R * 0.8, R * 0.8, 0.045))
        for j, (d, a, s) in enumerate(((0.12, 0.6, 0.075), (0.42, 2.2, 0.062), (0.46, 5.4, 0.07), (0.5, 3.9, 0.045), (0.66, 0.9, 0.055), (0.72, 4.7, 0.05), (0.74, 2.9, 0.06), (0.62, 1.6, 0.034), (0.8, 5.9, 0.042), (0.84, 1.9, 0.036), (0.82, 3.7, 0.034), (0.3, 4.4, 0.03))):
            b.blob(m.glow if j in (3, 7, 11) else wart, dome(d, a, -0.004), (s, s, s * 0.55))
        top = dome(0.55, 3.35)                                              # two of its children
        for (dx, dy, h, r_) in ((0.0, 0.0, 0.14, 0.066), (0.07, 0.05, 0.085, 0.045)):
            q = top + V((dx, dy, -0.015))
            P.strand(b, flesh, [q, q + V((-0.015, 0, h))], [0.02, 0.016], tip=False)
            b.blob(m.team, q + V((-0.015, 0, h)), (r_, r_, r_ * 0.62))
            b.blob(wart, q + V((-0.01, 0.01, h + r_ * 0.55)), (0.015, 0.015, 0.009))
        s0 = dome(0.6, 5.35, 0.015)                                         # and a snail, who isn't in any hurry
        P.strand(b, snail, [s0 + V((-0.075, 0.02, 0)), s0, s0 + V((0.075, -0.01, 0.0)), s0 + V((0.105, -0.012, 0.035))], [0.016, 0.026, 0.025, 0.02], tip=False)
        for q in (-1, 1):
            P.strand(b, snail, [s0 + V((0.105, -0.012, 0.045)), s0 + V((0.13, -0.012 + 0.024 * q, 0.09))], [0.007, 0.009], tip=False)
        b.blob(shell, s0 + V((-0.01, 0, 0.05)), (0.055, 0.032, 0.05))
        P.strand(b, shell_hi, [s0 + V((-0.01 + (0.045 - 0.0045 * q) * math.cos(q * 0.8), -0.034, 0.05 + (0.042 - 0.0042 * q) * math.sin(q * 0.8))) for q in range(9)], [0.009] * 9, tip=False)
        if puff > 0.0:
            for j in range(9):
                a = j * 0.7
                far = 0.1 + 0.26 * puff
                b.blob(m.glow, V((0.5 + math.cos(a) * far, math.sin(a) * far * 1.1, 0.06 + (0.1 + 0.05 * (j % 3)) * puff)), (0.045 * (1.25 - puff),) * 3)


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            sh = SHOULDER[s] + V((0, -0.05 * s, -0.08))
            elbow = P.ik(sh, hand, 0.22, 0.22, (-0.3, 0.6 * s, -0.6))
            P.strand(b, flesh, [sh, elbow, hand], [0.062, 0.058, 0.066], tip=False)
            b.blob(flesh, hand, (0.085, 0.085, 0.075))                      # big soft fists
            for f in (-1, 0, 1):
                b.blob(flesh_low, hand + Vector((0.065, f * 0.042, -0.02)), (0.032, 0.026, 0.03))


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
P.render_anim(b, "mycolid_work", 12, work_pose)
P.render_anim(b, "mycolid_death", 9, death_pose)
print("DONE")
