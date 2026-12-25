"""Hellpriest: a very old, very small goblin inside a very large religion. He's bent double under the skull
of something he once called up, ram-horned, with a fire burning in its brow; his own face peers out from
beneath its teeth. A robe the colour of old blood, pleated and burnt away at the hem; a mantle and a long
stole in the team colour, hung with finger bones; candles guttering on his back. His staff is a crooked
black thing with an iron cage at the top, and there's somebody's head in the cage.

Renders the standing sprite plus four animations:
  hellpriest_walk    8 frames: he hobbles, leaning on the staff
  hellpriest_attack  9 frames: the staff drawn up and back, the cage blazing (1, 2), swung over (3), the skull's
                     fire let go (4), and the staff coming home, dark, then lit again (5 to 8)
  hellpriest_cast    8 frames: both arms up, the staff high, the knife; down at 0.6
  hellpriest_death   11 frames

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/hellpriest.py -- --frame 256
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
V = Vector
robe = C.material("priest_robe", (0.36, 0.022, 0.018), rough=0.85)
robe_dark = C.material("priest_robe_dark", (0.15, 0.01, 0.01), rough=0.95)
burnt = C.material("priest_burnt", (0.03, 0.015, 0.012), rough=1.0)
skin = C.material("priest_skin", (0.26, 0.34, 0.1), rough=0.65)
skin_dark = C.material("priest_skin_dark", (0.12, 0.17, 0.045), rough=0.75)
bone = C.material("priest_bone", (0.62, 0.53, 0.37), rough=0.65)
horn = C.material("priest_horn", (0.25, 0.18, 0.12), rough=0.55)
horn_ring = C.material("priest_horn_ring", (0.44, 0.34, 0.22), rough=0.6)
hollow = C.material("priest_hollow", (0.012, 0.006, 0.006), rough=1.0)
wax = C.material("candle_wax", (0.8, 0.74, 0.58), rough=0.5)
gold = C.material("priest_gold", (0.6, 0.36, 0.1), metal=0.8, rough=0.4)
core = C.material("priest_flame", (1.0, 0.75, 0.3), rough=0.3, emit=1.6)
b = C.Builder("hellpriest")
HIP_Z, KNEE_Z = 0.48, 0.25
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.45


def thigh(y):
    b.rod(robe_dark, (0.0, y, HIP_Z), (0.02, y, KNEE_Z), 0.07, verts=10)


def shin(y):
    P.strand(b, skin_dark, [V((0.02, y, KNEE_Z + 0.02)), V((0.0, y, 0.06))], [0.045, 0.034], tip=False)
    b.blob(skin_dark, (0.05, y, 0.035), (0.075, 0.045, 0.034))
    for k in (-1, 0, 1):
        P.strand(b, skin_dark, [V((0.09, y + 0.022 * k, 0.03)), V((0.15, y + 0.04 * k, 0.012))], [0.02, 0.012])


hips, knees = P.leg_rig(b, body, 0.09, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.04, 0.2, 0.98)), P.R: Vector((0.04, -0.2, 0.98))}


def flame(at, size, mat=None, inner=True):
    """A candle flame's shape, whatever size it is."""
    at = V(at)
    P.strand(b, mat or m.fire, [at, at + V((0, 0, 0.55 * size)), at + V((-0.12 * size, 0, 1.7 * size))], [0.42 * size, 0.55 * size])
    if inner:
        b.blob(core, at + V((0.12 * size, 0, 0.4 * size)), (0.42 * size, 0.42 * size, 0.55 * size))


def build_body(lean=0.0, glow=1.0, knife=False, sway=0.0):
    with b.rebuild("body"), b.under(body):
        # The robe: pleats from the chest to the shins, burnt away unevenly at the hem.
        b.cone(robe_dark, (-0.03, 0.0, 0.2), (0.0, 0.0, 0.98), 0.27, verts=20, radius2=0.13, smooth=True)
        n = 46
        for k in range(n):
            a = k / n * math.tau
            c, s = math.cos(a), math.sin(a)
            deep = (k * 3) % 5 in (0, 3)
            r = 0.285 - 0.022 * deep + 0.012 * math.sin(k * 1.9)
            low = 0.1 + 0.075 * ((k * 7) % 5) / 4
            flap = sway * 0.05 * math.sin(a + 1.0)
            pts = [V((0.0 + c * 0.12, s * 0.15, 0.97)), V((-0.02 + c * 0.185, s * 0.195, 0.66)), V((-0.03 + c * (r - 0.03) + flap, s * (r - 0.02), 0.36)), V((-0.03 + c * (r + 0.015) + flap * 1.6, s * (r + 0.02), low + 0.07))]
            P.strand(b, robe_dark if deep else robe, pts, [0.02, 0.025, 0.029, 0.026], tip=False)
            P.strand(b, burnt, [pts[-1], V((pts[-1].x + 0.012 * c, pts[-1].y + 0.012 * s, low - 0.02))], [0.025, 0.022])
        P.strand(b, gold, [V((0.19 * math.cos(a), 0.2 * math.sin(a), 0.63)) for a in [k / 16 * math.tau for k in range(17)]], [0.018] * 17, tip=False)   # his girdle
        # The mantle: a cape of ragged points over his shoulders, bones sewn along it.
        for k in range(18):
            a = k / 18 * math.tau
            c, s = math.cos(a), math.sin(a)
            if c > 0.8:
                continue                                                     # (open down the front)
            P.strand(b, m.team, [V((-0.01 + c * 0.09, s * 0.12, 1.09)), V((-0.02 + c * 0.19, s * 0.245, 1.0)), V((-0.03 + c * 0.24, s * 0.285, 0.86 - 0.05 * (k % 2))), V((-0.03 + c * 0.26, s * 0.3, 0.74 - 0.07 * (k % 2)))], [0.05, 0.058, 0.05, 0.03])
        for s in (-1, 1):                                                   # the stole, down the front, split into tails
            for j in (0, 1):
                y = (0.055 + 0.055 * j) * s
                P.strand(b, m.team, [V((0.13, y, 1.0)), V((0.185, y, 0.82)), V((0.215, y, 0.62)), V((0.245, y * 1.05, 0.42)), V((0.27, y * 1.1, 0.27 - 0.04 * j))], [0.032, 0.036, 0.036, 0.036, 0.034])
            b.blob(gold, (0.262, 0.085 * s, 0.4), (0.02, 0.05, 0.018))
        for k in range(9):                                                  # finger bones, on a cord
            a = (k - 4) * 0.3
            c, s = math.cos(a), math.sin(a)
            P.strand(b, bone, [V((0.03 + 0.165 * c, 0.19 * s, 0.985 - 0.05 * c)), V((0.04 + 0.18 * c, 0.2 * s, 0.9 - 0.05 * c))], [0.014, 0.011], tip=False)
        if not knife:
            P.strand(b, m.iron, [V((0.12, -0.17, 0.6)), V((0.17, -0.2, 0.44))], [0.02, 0.018])
        for k, (x, y, h) in enumerate(((-0.13, 0.15, 0.13), (-0.17, 0.02, 0.17), (-0.13, -0.13, 0.11))):   # candles, stuck to his back by their own wax
            z = 1.05
            b.rod(wax, (x, y, z - 0.03), (x, y, z + h), 0.03, verts=8)
            b.blob(wax, (x, y, z), (0.052, 0.052, 0.026))
            P.strand(b, wax, [V((x - 0.024, y, z + h - 0.01)), V((x - 0.037, y + 0.01, z + 0.01))], [0.013, 0.018], tip=False)
            flame((x, y, z + h + 0.01), 0.055)
        # His own face, low and forward.
        head = Vector((0.15 + 0.08 * lean, 0.0, 1.1 - 0.03 * lean))
        b.blob(skin, head, (0.12, 0.115, 0.1))
        P.strand(b, skin, [head + V((0.08, 0, 0.01)), head + V((0.17, 0, -0.03)), head + V((0.2, 0, -0.085))], [0.036, 0.03, 0.02])         # the nose has kept growing
        P.strand(b, skin, [head + V((0.06, 0.06, -0.06)), head + V((0.125, 0, -0.09)), head + V((0.06, -0.06, -0.06))], [0.035, 0.04, 0.035], tip=False)
        for s in (-1, 1):
            b.blob(m.eye, head + V((0.105, 0.05 * s, 0.03)), (0.022, 0.026, 0.018))
            P.strand(b, skin, [head + V((-0.02, 0.09 * s, 0.01)), head + V((-0.05, 0.21 * s, 0.015)), head + V((-0.09, 0.33 * s, -0.055))], [0.045, 0.042])   # ears
            b.cone(m.tooth, head + V((0.125, 0.035 * s, -0.085)), head + V((0.135, 0.04 * s, -0.035)), 0.011, verts=5)
        for k in range(5):                                                  # a wisp of beard
            P.strand(b, wax, [head + V((0.1, (k - 2) * 0.022, -0.1)), head + V((0.12, (k - 2) * 0.03, -0.19 - 0.03 * (2 - abs(k - 2)))), ], [0.016, 0.01])
        # The skull he wears.
        cap = head + V((-0.02, 0, 0.13))
        b.blob(bone, cap, (0.15, 0.135, 0.12))
        P.strand(b, bone, [cap + V((0.06, 0, 0.02)), cap + V((0.16, 0, -0.005)), cap + V((0.255, 0, -0.045))], [0.1, 0.075, 0.045], tip=False)
        P.strand(b, bone, [cap + V((0.1, 0.095, 0.05)), cap + V((0.155, 0, 0.075)), cap + V((0.1, -0.095, 0.05))], [0.03, 0.04, 0.03], tip=False)   # its brow
        for s in (-1, 1):
            b.blob(hollow, cap + V((0.125, 0.073 * s, 0.018)), (0.04, 0.03, 0.032))
            b.blob(m.fire_dim, cap + V((0.13, 0.083 * s, 0.018)), (0.018, 0.014, 0.014))
            b.blob(hollow, cap + V((0.262, 0.02 * s, -0.03)), (0.02, 0.012, 0.014))
            for k in range(4):
                b.cone(m.tooth, cap + V((0.235 - 0.045 * k, (0.035 + 0.014 * k) * s, -0.06)), cap + V((0.24 - 0.045 * k, (0.037 + 0.015 * k) * s, -0.115)), 0.013, verts=5)
            pts = []                                                        # ram horns, right round and out again
            for k in range(8):
                a = 0.5 + k * 0.72
                r = 0.135 - 0.006 * k
                pts.append(cap + V((-0.09 - r * math.sin(a) * 0.95, (0.095 + 0.034 * k) * s, 0.02 + r * math.cos(a) * 1.05)))
            P.strand(b, horn, pts, [0.062, 0.06, 0.056, 0.051, 0.045, 0.037, 0.028, 0.018])
            for k in range(1, 7):
                b.blob(horn_ring, pts[k], (0.063 - 0.0058 * k, 0.024, 0.063 - 0.0058 * k))
        flame(cap + V((0.0, 0, 0.1)), 0.1 * (0.8 + 0.35 * glow))


def pyre(size, up):
    """Hellfire climbing over him from the hem."""
    with b.rebuild("pyre"), b.under(body):
        for k in range(12 if size > 0.02 else 0):
            a, z = k * 2.4, 0.1 + 0.8 * up * ((k * 5) % 12) / 12
            p = Vector((0.2 * math.cos(a), 0.2 * math.sin(a), z))
            b.cone(m.fire if k % 2 else m.fire_dim, p, p + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.34)) * size, 0.085 * size, verts=8, smooth=True)


def staff(hand, top_dir=(0.1, 0.0, 1.0), glow=1.0, loose=False):
    """The staff through the hand: down to the ground-ish, up to its iron cage and what's in it. loose:
    it has been dropped."""
    with b.rebuild("staff"), b.under(b.ground if loose else body):
        hand = Vector(hand)
        d = Vector(top_dir).normalized()
        side = d.cross(V((0, 1, 0)))
        side = side.normalized() if side.length > 0.1 else V((1, 0, 0))
        over = d.cross(side)
        P.strand(b, burnt, [hand - d * 0.62, hand - d * 0.3 + side * 0.02, hand, hand + d * 0.25 - side * 0.025, hand + d * 0.5 + side * 0.012], [0.024, 0.028, 0.026, 0.028, 0.03], tip=False)
        for q in (0.12, 0.2, 0.28):
            b.blob(gold, hand + d * q - side * 0.018, (0.033, 0.033, 0.02))
        mid = hand + d * 0.66
        b.blob(bone, mid + d * 0.015, (0.082, 0.076, 0.082))
        P.strand(b, bone, [mid - d * 0.02 + V((0.04, 0, 0)), mid - d * 0.075 + V((0.05, 0, 0))], [0.05, 0.034], tip=False)
        for s in (-1, 1):
            b.blob(m.fire if glow > 0.3 else hollow, mid + V((0.072, 0.032 * s, 0)) + d * 0.015, (0.02, 0.02, 0.022))
        for k in range(5):                                                   # the cage: ribs of iron, drawn in to a ring
            a = k / 5 * math.tau + 0.6
            out = side * math.cos(a) + over * math.sin(a)
            P.strand(b, m.iron, [hand + d * 0.5, mid + out * 0.115 - d * 0.03, mid + out * 0.115 + d * 0.06, mid + out * 0.05 + d * 0.15], [0.016, 0.016, 0.016, 0.014], tip=False)
            P.strand(b, m.iron, [mid + out * 0.115 + d * 0.05, mid + out * 0.19 + d * 0.12], [0.015, 0.013])
        if glow > 0.05:
            for k in range(5):
                a = k / 5 * math.tau
                q = mid + d * 0.06 + (side * math.cos(a) + over * math.sin(a)) * 0.055
                size = 0.085 * glow * (1.0 if k % 2 else 0.8)
                P.strand(b, m.fire if k % 2 else m.fire_dim, [q, q + V((0, 0, 0.09)) * glow + d * 0.02, q + V((-0.03, 0, 0.24)) * glow], [size * 0.6, size * 0.75])
            b.blob(core, mid + d * 0.1, (0.05 * glow, 0.05 * glow, 0.075 * glow))


def knife_in(hand):
    with b.rebuild("knife"), b.under(body):
        hand = Vector(hand)
        b.rod(m.iron, hand, hand + Vector((0.03, 0.0, -0.22)), 0.014, verts=5)
        b.cone(m.crimson, hand + Vector((0.03, 0.0, -0.22)), hand + Vector((0.04, 0.0, -0.3)), 0.014, verts=5)


def no_knife():
    with b.rebuild("knife"):
        pass


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            sh = SHOULDER[s]
            elbow = P.ik(sh, hand, 0.26, 0.26, (-0.4, 0.5 * s, -0.5))
            P.strand(b, robe, [sh, elbow], [0.062, 0.062], tip=False)
            d = (hand - elbow).normalized()
            cuff = elbow.lerp(hand, 0.72)
            b.cone(robe, elbow, cuff, 0.06, verts=12, radius2=0.092, smooth=True)     # wide sleeves, hanging
            P.strand(b, robe_dark, [cuff - V((0, 0, 0.05)), cuff - d * 0.02 - V((0, 0, 0.14)), cuff - d * 0.05 - V((0, 0, 0.21))], [0.055, 0.045])
            P.strand(b, skin, [elbow.lerp(hand, 0.55), hand], [0.03, 0.026], tip=False)
            b.blob(skin, hand, (0.043, 0.04, 0.042))
            for j in (-1, 0, 1):
                P.strand(b, skin_dark, [hand + V((0.02, 0.018 * j, 0.01)), hand + V((0.055, 0.02 * j, -0.012))], [0.017, 0.01])


def stand_pose():
    P.stand(body, hips, knees)
    build_body()
    arms((0.15, 0.25, 0.7), (0.22, -0.28, 0.72))
    staff((0.22, -0.28, 0.72))
    no_knife()


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.rotation_euler = (0, 0.12, 0.06 * math.sin(a))
    build_body(lean=0.3, sway=math.sin(a))
    hand = (0.22 + 0.08 * math.sin(a), -0.28, 0.75)
    arms((0.1 - 0.1 * math.sin(a), 0.25, 0.68), hand)
    staff(hand, (0.15 + 0.1 * math.sin(a), 0.0, 1.0))
    no_knife()


BLESSING = [   # staff hand, which way it points, how bright, lean of the head, off hand, pitch
    ((0.22, -0.28, 0.72), (0.08, 0.0, 1.0), 1.0, 0.0, (0.17, 0.25, 0.7), 0.0),
    ((0.12, -0.31, 0.86), (-0.15, -0.05, 1.0), 1.25, -0.15, (0.28, 0.2, 0.86), -0.05),
    ((0.0, -0.31, 1.0), (-0.45, -0.08, 1.0), 1.6, -0.3, (0.36, 0.14, 1.02), -0.12),        # up and back, blazing
    ((0.2, -0.27, 1.02), (0.35, 0.0, 1.0), 1.7, 0.3, (0.28, 0.24, 0.8), 0.08),
    ((0.36, -0.2, 0.86), (1.25, 0.08, 0.8), 0.0, 1.0, (0.02, 0.34, 0.66), 0.26),           # gone
    ((0.36, -0.2, 0.8), (1.2, 0.08, 0.6), 0.0, 0.9, (0.0, 0.34, 0.66), 0.25),
    ((0.32, -0.23, 0.76), (0.8, 0.04, 0.85), 0.25, 0.6, (0.06, 0.31, 0.67), 0.15),
    ((0.26, -0.26, 0.73), (0.35, 0.0, 1.0), 0.55, 0.25, (0.13, 0.27, 0.69), 0.06),
    ((0.23, -0.28, 0.72), (0.14, 0.0, 1.0), 0.8, 0.08, (0.16, 0.25, 0.7), 0.01)]


def attack_pose(t):
    P.stand(body, hips, knees)
    hand, way, glow, lean, off, pitch = BLESSING[int(round(t * len(BLESSING)))]
    body.rotation_euler = (0, pitch, 0)
    build_body(lean=lean, glow=max(glow, 0.4))
    arms(off, hand)
    staff(hand, way, glow=glow)
    no_knife()


def cast_pose(t):
    """Both arms up, staff high, coal blazing, knife raised in the left; thrust down at 0.6."""
    P.stand(body, hips, knees)
    up, glow, stab = P.keyframes([
        (0.0, 0.0, 1.0, 0.0),
        (0.35, 1.0, 2.6, 0.0),
        (0.6, 0.6, 2.2, 1.0),
        (0.85, 0.3, 1.6, 0.6),
        (1.0, 0.0, 1.0, 0.0),
    ], t)
    body.rotation_euler = (0, -0.1 * up + 0.3 * stab, 0)
    build_body(lean=-0.2 * up + 0.4 * stab, knife=True)
    r = Vector((0.15, -0.3, 0.72 + 0.55 * up))
    l = Vector((0.15 + 0.25 * stab, 0.22 - 0.1 * stab, 0.7 + 0.7 * up - 0.6 * stab))
    arms(l, r)
    staff(r, (0.05, -0.1, 1.0), glow=glow)
    knife_in(l)


def death_pose(t, facing=0):
    """The pact is called in: he drops to his knees with the staff thrown up, his own fire climbs him,
    and he pitches onto his face and burns down to a glow."""
    down, reach, tip, fire, up = P.keyframes([
        (0.00, 0.0, 0.0, 0.00, 0.0, 0.0),
        (0.10, 0.2, 0.4, -0.12, 0.5, 0.2),
        (0.22, 1.0, 1.0, -0.05, 0.8, 0.4),     # on his knees
        (0.42, 1.0, 1.1, 0.06, 1.25, 1.0),     # held there, alight
        (0.54, 1.0, 0.7, 0.55, 1.3, 1.0),
        (0.66, 0.9, 0.3, 1.58, 1.1, 1.0),      # on his face
        (0.76, 0.9, 0.4, 1.44, 0.8, 1.0),
        (0.88, 0.9, 0.3, 1.55, 0.45, 0.9),
        (1.00, 0.9, 0.3, 1.55, 0.2, 0.8),
    ], t)
    P.kneel(hips, knees, body, KNEE_Z, down)
    build_body(lean=0.5 * tip)
    r = Vector((0.22, -0.28, 0.72)).lerp(Vector((0.18, -0.34, 1.32)), reach)
    arms(Vector((0.15, 0.25, 0.7)).lerp(Vector((0.18, 0.4, 1.36)), reach), r)
    glow = 0.15 + 0.95 * min(fire, 1.0) if t > 0.1 else 1.0
    held, up_ = r, Vector((0.1, 0.0, 1.0)).lerp(Vector((0.35, -0.3, 1.0)), min(reach, 1.0))
    if t < 0.44:
        staff(held, up_, glow=glow)
    else:                                                    # it goes out of his hand as he goes over
        staff(*P.let_go(t, facing, (0.18, -0.34, 1.14), (0.35, -0.3, 1.0), 0.6, 0.62, when=0.44, down=0.3, out=0.55, along=0.1, thick=0.06), glow=glow, loose=True)
    no_knife()
    pyre(fire, up)
    P.topple(b, facing, tip, back=False, lift=0.24, slide=0.36)


death_pose.per_facing = True


stand_pose()
P.render(b, "hellpriest")
if "--still" in sys.argv:
    sys.exit(0)
print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.render_anim(b, "hellpriest_walk", 8, walk_pose)
P.render_anim(b, "hellpriest_attack", 9, attack_pose)
P.render_anim(b, "hellpriest_cast", 8, cast_pose)
P.render_anim(b, "hellpriest_death", 11, death_pose)
print("DONE")
