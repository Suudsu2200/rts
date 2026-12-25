"""Bulwark Bear: a wall that's fond of you. A great brown bear in a knight's plate: steel over his brow and
shoulders, greaves on his forelegs, a trapper cloth in the team colour edged with gold, and on each shoulder a shield.
He's the Humans' own: neither hungry, like the Abyssals' beasts, nor wild, like the Faedrel's.

Renders the standing sprite plus four animations:
  bear_walk    8 frames: he rolls along, both legs of a side almost together, head swinging low
  bear_attack  9 frames: up off his forefeet with a paw drawn back (1, 2), coming round (3), through (4, 5), down on
               all fours (6), settling (7, 8)
  bear_roar    10 frames: right up on his hind legs, arms wide, roaring (3 to 7), and down with a thump (8)
  bear_death   11 frames: he won't fall over. He sits, and lies down, and puts his head on his paws

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/bear.py -- --frame 256
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
P.SPAN = 3.6   # room to stand up in
V = Vector
fur = C.material("bear_fur", (0.17, 0.085, 0.038), rough=0.95)
fur_hi = C.material("bear_fur_hi", (0.28, 0.15, 0.07), rough=0.95)
fur_low = C.material("bear_fur_low", (0.085, 0.042, 0.02), rough=0.95)
muzzle = C.material("bear_muzzle", (0.42, 0.26, 0.14), rough=0.9)
dark = C.material("bear_nose", (0.02, 0.016, 0.014), rough=0.4)
mouth = C.material("bear_mouth", (0.4, 0.06, 0.05), rough=0.6)
fang = C.material("bear_fang", (0.86, 0.81, 0.68), rough=0.4)
steel = C.material("bear_steel", (0.6, 0.62, 0.66), metal=0.9, rough=0.32)
steel_dark = C.material("bear_steel_dark", (0.3, 0.31, 0.34), metal=0.85, rough=0.45)
gold = C.material("bear_gold", (0.85, 0.55, 0.14), metal=0.85, rough=0.3)
leather = C.material("bear_leather", (0.16, 0.085, 0.04), rough=0.85)
team = C.material("bear_cloth", (1, 1, 1), rough=0.85, team=True)
b = C.Builder("bear")
HAUNCH = V((-0.46, 0, 0.62))            # what he pivots on when he stands up
REST = {("f", 1): V((0.42, 0.24, 0)), ("f", -1): V((0.36, -0.24, 0)), ("h", 1): V((-0.5, 0.23, 0)), ("h", -1): V((-0.44, -0.23, 0))}
TUFTS = []
_rng = random.Random(3)
for k in range(430):
    TUFTS.append((_rng.uniform(-0.8, 0.5), _rng.uniform(-2.5, 2.5), _rng.uniform(0.8, 1.25), k))


def build(up=0.0, dz=0.0, dx=0.0, roll=0.0, feet=None, look=(0.0, 0.0), jaw=0.0, sway=0.0, blink=False, neck=0.0):
    """up: how far his front end is raised about his haunches (radians); feet: where each paw is, from REST, for
    those that differ; look: his head's (down, to his left); neck: how far it's stretched out ahead."""
    feet = {**REST, **(feet or {})}
    c, s = math.cos(up), math.sin(up)
    cr, sr = math.cos(roll), math.sin(roll)

    def t(x, y, z):
        y, z = y * cr - (z - 0.7) * sr, y * sr + (z - 0.7) * cr + 0.7
        x, z = x - HAUNCH.x, z - HAUNCH.z
        return V((x * c - z * s + HAUNCH.x + dx, y, x * s + z * c + HAUNCH.z + dz))

    def way(x, y, z):
        return t(x, y, z) - t(0, 0, 0)
    with b.rebuild("all"):
        P.strand(b, fur, [t(-0.6, 0, 0.68), t(-0.3, 0, 0.78), t(0.08, 0, 0.84), t(0.36, 0, 0.88), t(0.52, 0, 0.9)], [0.26, 0.31, 0.33, 0.29, 0.22], tip=False)
        b.blob(fur, t(0.18, 0, 1.0), (0.27, 0.24, 0.2))                     # the hump
        for x, a, long, k in TUFTS:
            r = (0.31 - 0.45 * max(-x - 0.55, 0)) * (1.0 + 0.1 * math.exp(-((x - 0.15) * 4) ** 2))
            q = t(x, math.sin(a) * r * 0.93, 0.81 + 0.1 * x + math.cos(a) * r * 0.95)
            d = way(-0.11 * long, math.sin(a) * 0.05, math.cos(a) * 0.03 - 0.035)
            P.strand(b, (fur_hi, fur, fur, fur_low, fur)[k % 5], [q - d * 0.4, q + d * 0.35 + way(0, math.sin(a), math.cos(a)) * 0.022, q + d * 1.15, q + d * 1.7 - V((0, 0, 0.02))], [0.032, 0.03, 0.021])
        for (end, q), foot in feet.items():
            foot = V(foot)
            if end == "f":
                hip, r0, r1, l1, l2 = t(0.3, 0.2 * q, 0.76), 0.16, 0.108, 0.36, 0.42
                knee = P.ik(hip, foot + V((0, 0, 0.1)), l1, l2, (-0.7, 0.5 * q, 0.1))
            else:
                hip, r0, r1, l1, l2 = t(-0.47, 0.18 * q, 0.64), 0.2, 0.105, 0.33, 0.34
                knee = P.ik(hip, foot + V((0, 0, 0.1)), l1, l2, (1.0, 0.35 * q, 0.1))
            wrist = foot + V((0, 0, 0.1))
            P.strand(b, fur, [hip, hip.lerp(knee, 0.5), knee, wrist], [r0, r0 * 0.92, (r0 + r1) / 2, r1], tip=False)
            for j in range(16):                                            # shaggy down the back of them
                f = 0.15 + 0.052 * j
                p = hip.lerp(knee, f * 1.6) if f < 0.62 else knee.lerp(wrist, (f - 0.62) * 2.4)
                P.strand(b, fur_hi if j % 3 == 0 else fur, [p + V((0, 0.05 * q * (j % 3 - 1), 0)), p + V((-0.12, 0.06 * q * (j % 3 - 0.6), -0.03)), p + V((-0.19, 0.07 * q * (j % 3 - 0.6), -0.13))], [0.042, 0.034])
            lifted = foot.z > 0.12
            d = (foot + V((0, 0, 0.1)) - knee).normalized() if lifted else V((1, 0, 0))
            palm = foot + (d * 0.05 + V((0, 0, 0.1)) if lifted else V((0.04, 0, 0.055)))
            b.blob(fur_low, palm, (0.13, 0.12, 0.075) if not lifted else (0.115, 0.12, 0.115))
            for j in range(5):                                             # claws
                y = (j - 2) * 0.052
                side = V((0, 1, 0))
                a0 = palm + d * 0.1 + side * y + (V((0, 0, -0.02)) if not lifted else V((0, 0, 0)))
                b.blob(fur_low, a0, (0.036, 0.03, 0.035))
                bend = V((0.03, 0, -0.045)) if not lifted else V((0.02, 0, -0.05))
                P.strand(b, fang, [a0 + d * 0.02, a0 + d * 0.075 + bend * 0.4, a0 + d * 0.12 + bend], [0.016, 0.013])
            if end == "f":                                                 # greaves
                g0, g1 = knee.lerp(wrist, 0.12), knee.lerp(wrist, 0.86)
                b.cone(steel, g0, g1, 0.148, verts=16, radius2=0.128, smooth=True)
                for p, r in ((g0, 0.15), (g1, 0.13)):
                    n = (g1 - g0).normalized()
                    ax = n.cross(V((0, 1, 0))).normalized()
                    ay = n.cross(ax)
                    P.strand(b, gold, [p + (ax * math.cos(a) + ay * math.sin(a)) * r for a in [m / 12 * math.tau for m in range(13)]], [0.019] * 13, tip=False)
        # Shoulders: three lames each, and a shield with a bear's paw on it.
        for q in (-1, 1):
            for j in range(3):
                b.blob(steel if j % 2 == 0 else steel_dark, t(0.27 - 0.03 * j, (0.255 + 0.045 * j) * q, 1.02 - 0.125 * j), (0.2, 0.1, 0.12))
            mid = t(0.27, 0.4 * q, 0.86)
            ax, az, out = way(1, 0, 0), way(0, 0, 1), way(0, q, 0)
            shape = [(-0.115, 0.14), (0.0, 0.165), (0.115, 0.14), (0.115, 0.0), (0.075, -0.1), (0.0, -0.18), (-0.075, -0.1), (-0.115, 0.0)]
            rim = [mid + ax * x + az * z for x, z in shape]
            P.sheet(b, team, [mid + out * 0.045] + rim, [[0, j + 1, (j + 1) % 8 + 1] for j in range(8)])
            P.strand(b, gold, rim + rim[:1], [0.018] * 9, tip=False)
            b.blob(gold, mid + out * 0.04 - az * 0.025, (0.035, 0.022, 0.03))
            for j in range(4):
                b.blob(gold, mid + out * 0.035 + ax * (0.045 * (j - 1.5)) + az * (0.045 - 0.012 * abs(j - 1.5)), (0.015, 0.014, 0.019))
        # The cloth over his back, plates down his spine.
        rows = []
        for i in range(13):
            x = -0.6 + 0.6 * i / 12
            row = []
            for k in range(-8, 9):
                f = k / 8
                a = f * math.pi / 2 * 0.98
                y, z = 0.365 * math.sin(a), 1.175 + 0.05 * i / 12 - 0.2 * (1 - math.cos(a))
                if abs(f) > 0.6:
                    g = (abs(f) - 0.6) / 0.4
                    z -= (0.15 + 0.15 * abs(math.sin(i / 12 * math.pi * 3))) * g      # cut in three points
                    y += math.copysign(0.045 * g + 0.012 * math.sin(i * 1.9 + sway) * g, f)
                row.append(t(x, y, z))
            rows.append(row)
        P.sheet(b, team, [p for r in rows for p in r], [[r * 17 + k, r * 17 + k + 1, (r + 1) * 17 + k + 1, (r + 1) * 17 + k] for r in range(12) for k in range(16)])
        for edge in (rows[0], rows[-1], [r[0] for r in rows], [r[-1] for r in rows]):
            P.strand(b, gold, edge, [0.019] * len(edge), tip=False)
        for q in (-1, 1):                                                  # a gold band down it, and a crown
            P.strand(b, gold, [r[8 + 5 * q] + way(0, 0.012 * q, 0.012) for r in rows], [0.012] * 13, tip=False)
        for i in range(4):
            x = -0.5 + 0.14 * i
            b.blob(steel if i % 2 else steel_dark, t(x, 0, 1.18 + 0.083 * (x + 0.6)), (0.1, 0.095, 0.035))
        P.strand(b, leather, [t(0.12, 0.37 * math.sin(a), 0.86 + 0.37 * math.cos(a)) for a in [m / 16 * math.tau for m in range(17)]], [0.028] * 17, tip=False)
        # Head and neck.
        down, turn = look
        base = t(0.5, 0, 0.96)
        head = base + V((0.27 + 0.05 * neck, 0.12 * turn, 0.0 - 0.16 * down))
        ch, sh = math.cos(-down * 0.7 + up * 0.0), math.sin(-down * 0.7)
        cy, sy = math.cos(turn * 0.8), math.sin(turn * 0.8)

        def h(x, y, z):
            x, z = x * ch - z * sh, x * sh + z * ch
            return head + V((x * cy - y * sy, x * sy + y * cy, z))
        P.strand(b, fur, [base - V((0.1, 0, 0)), base.lerp(head, 0.5), head], [0.25, 0.215, 0.17], tip=False)
        for k in range(20):                                                # a ruff
            a = k / 20 * math.tau
            q = base.lerp(head, 0.35 + 0.2 * (k % 2)) + V((0, math.sin(a) * 0.19, math.cos(a) * 0.19))
            P.strand(b, fur_hi if k % 3 == 0 else fur, [q, q + V((-0.08, math.sin(a) * 0.08, math.cos(a) * 0.07)), q + V((-0.18, math.sin(a) * 0.1, math.cos(a) * 0.07 - 0.03))], [0.065, 0.05])
        b.blob(fur, head, (0.19, 0.2, 0.175))
        for q in (-1, 1):                                                  # cheeks, and proper round ears
            b.blob(fur, h(0.03, 0.12 * q, -0.06), (0.12, 0.1, 0.1))
            b.blob(fur, h(-0.05, 0.17 * q, 0.145), (0.05, 0.075, 0.08))
            b.blob(muzzle, h(-0.012, 0.172 * q, 0.145), (0.026, 0.045, 0.05))
        b.blob(muzzle, h(0.165, 0, -0.045), (0.12, 0.1, 0.078))               # a short, square muzzle
        b.blob(muzzle, h(0.14, 0, -0.105 - 0.09 * jaw), (0.105, 0.078, 0.038))
        if jaw > 0.2:
            b.blob(mouth, h(0.165, 0, -0.085 - 0.045 * jaw), (0.09, 0.062, 0.02 + 0.045 * jaw))
        b.blob(dark, h(0.275, 0, -0.012), (0.032, 0.05, 0.034))
        for q in (-1, 1):
            for x0, z0, dn in ((0.24, -0.075, -1), (0.21, -0.1 - 0.085 * jaw, 1)):
                b.cone(fang, h(x0, 0.045 * q, z0), h(x0 + 0.006, 0.047 * q, z0 + 0.055 * dn), 0.014, verts=6)
            if blink:
                P.strand(b, dark, [h(0.17, 0.05 * q, 0.045), h(0.15, 0.1 * q, 0.04)], [0.01, 0.008], tip=False)
            else:
                b.blob(dark, h(0.162, 0.083 * q, 0.05), (0.02, 0.026, 0.026))
                b.blob(fang, h(0.181, 0.079 * q, 0.061), (0.006, 0.008, 0.008))
            P.strand(b, fur_low, [h(0.175, 0.045 * q, 0.082), h(0.155, 0.115 * q, 0.092)], [0.02, 0.014], tip=False)
        P.strand(b, steel, [h(-0.15, 0, 0.125), h(-0.02, 0, 0.17), h(0.095, 0, 0.135), h(0.17, 0, 0.065)], [0.095, 0.085, 0.056, 0.028], tip=False)    # a steel brow
        P.strand(b, gold, [h(0.075, -0.075, 0.13), h(0.115, 0, 0.165), h(0.075, 0.075, 0.13)], [0.017] * 3, tip=False)
        b.cone(gold, h(0.02, 0, 0.21), h(0.065, 0, 0.36), 0.038, verts=8)
        P.strand(b, team, [h(-0.02, 0, 0.23), h(-0.1, 0, 0.31), h(-0.22, 0, 0.29), h(-0.3, 0, 0.2)], [0.035, 0.05, 0.045])        # and a plume


def stand_pose():
    build()


def walk_pose(t):
    a = t * math.tau
    feet = {}
    for key, ph in ((("h", 1), 0.0), (("f", 1), 0.18), (("h", -1), 0.5), (("f", -1), 0.68)):
        w = a - ph * math.tau
        r = REST[key]
        feet[key] = V((r.x + 0.2 * math.cos(w), r.y, 0.13 * max(math.sin(w), 0.0) ** 1.2))
    build(feet=feet, dz=-0.02 + 0.02 * math.cos(a * 2), roll=0.07 * math.sin(a - 0.6), look=(0.55 + 0.12 * math.sin(a * 2), 0.35 * math.sin(a - 0.6)), sway=a)


SWIPE = [   # up, forward, right paw, left paw, look, jaw
    (0.0, 0.0, None, None, (0.1, 0.0), 0.0),
    (0.32, -0.06, (0.36, -0.5, 0.72), (0.5, 0.22, 0.1), (-0.1, -0.2), 0.3),
    (0.62, -0.1, (0.16, -0.72, 1.2), (0.62, 0.24, 0.5), (-0.25, -0.35), 0.7),        # up, and that paw right back
    (0.5, 0.02, (0.7, -0.5, 1.15), (0.56, 0.3, 0.42), (0.0, 0.0), 1.0),
    (0.22, 0.14, (0.98, 0.16, 0.5), (0.4, 0.34, 0.12), (0.35, 0.4), 1.0),            # through
    (0.08, 0.16, (0.74, 0.46, 0.22), (0.4, 0.3, 0.0), (0.5, 0.5), 0.8),
    (-0.03, 0.08, (0.55, -0.06, 0.0), (0.44, 0.28, 0.0), (0.5, 0.2), 0.4),
    (0.0, 0.04, (0.44, -0.2, 0.0), None, (0.3, 0.1), 0.15),
    (0.0, 0.0, (0.38, -0.24, 0.0), None, (0.15, 0.0), 0.0)]


def attack_pose(t):
    up, dx, r, l, look, jaw = SWIPE[int(round(t * len(SWIPE)))]
    feet = {}
    if r:
        feet[("f", -1)] = V(r)
    if l:
        feet[("f", 1)] = V(l)
    build(up=up, dx=dx, feet=feet, look=look, jaw=jaw, sway=t * 9)


def roar_pose(t):
    up, dx, wide, jaw, down, turn = P.keyframes([
        (0.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.0), (0.12, -0.05, -0.05, 0.0, 0.1, 0.7, 0.0), (0.3, 0.95, 0.0, 0.8, 0.7, -0.3, 0.0), (0.4, 1.12, 0.02, 1.0, 1.4, -0.9, -0.3),
        (0.55, 1.1, 0.02, 1.0, 1.5, -1.0, 0.35), (0.7, 1.08, 0.02, 1.0, 1.4, -0.85, -0.25), (0.8, 0.5, 0.05, 0.5, 0.7, 0.0, 0.0), (0.88, -0.06, 0.06, 0.0, 0.3, 0.6, 0.0), (1.0, 0.0, 0.0, 0.0, 0.0, 0.1, 0.0)], t)
    feet = {}
    for q in (1, -1):
        air = V((0.22, 0.74 * q, 1.28 + 0.05 * math.sin(t * 40 + q)))
        feet[("f", q)] = V(REST[("f", q)]).lerp(air, wide) + V((0, 0, 0.25 * wide * (1 - wide)))
    build(up=up, dx=dx, feet=feet, look=(down, turn), jaw=jaw, sway=t * 20)


def death_pose(t, facing=0):
    up, dz, dx, front, down, jaw, roll = P.keyframes([
        (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0), (0.1, 0.28, 0.0, -0.06, 0.0, -0.6, 1.0, 0.05), (0.22, 0.2, -0.14, -0.05, 0.1, 0.1, 0.5, 0.08),
        (0.4, 0.06, -0.3, 0.0, 0.5, 0.35, 0.2, -0.05), (0.55, -0.1, -0.4, 0.04, 0.9, 0.9, 0.1, 0.0), (0.66, -0.05, -0.39, 0.05, 1.0, 1.3, 0.15, 0.0),
        (0.78, -0.07, -0.42, 0.05, 1.0, 1.9, 0.05, 0.0), (1.0, -0.07, -0.43, 0.05, 1.0, 2.15, 0.0, 0.0)], t)
    feet = {}
    for q in (1, -1):
        feet[("f", q)] = V(REST[("f", q)]).lerp(V((0.86, 0.17 * q, 0.0)), front)
        feet[("h", q)] = V(REST[("h", q)]).lerp(V((-0.28, 0.42 * q, 0.0)), min(front * 1.4, 1.0))
    build(up=up, dz=dz, dx=dx, roll=roll, feet=feet, look=(down, 0.25 * front), jaw=jaw, blink=t > 0.7, neck=front)


stand_pose()
P.render(b, "bear")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "bear_walk", 8, walk_pose)
P.render_anim(b, "bear_attack", 9, attack_pose)
P.render_anim(b, "bear_roar", 10, roar_pose)
P.render_anim(b, "bear_death", 11, death_pose)
print("DONE")
