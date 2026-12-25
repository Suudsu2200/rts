"""The Cleric's Paragon: the saint, crowned; and the light has given her wings. Silver-white robes with a train to them, a deep
mantle in the player's colour with white fur at the neck, and on the end of her staff the moon with a star in its arms.
Her wings are the same light as the fires at the Vigil: half folded as she goes, thrown open when she does something about it.

  paragon_cleric_walk    12 frames: she drifts, wings half open behind her
  paragon_cleric_heal    12 frames, looping
  paragon_cleric_cast    16 frames: Hold the Vigil. Arms and wings thrown wide, and held
  paragon_cleric_death   18 frames: her wings close round her like hands round a candle; when they open there's nobody there
  paragon_cleric_rise    54 frames, 256 px, 6 to a row, from the front only: up off her knees with the crown on, and the
                         wings come open for the first time

    python art/soft/render.py paragon_cleric.py --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = False
NAME = "paragon_cleric"
P.SPAN, P.LOOK = 4.2, 1.16
C.reset_scene()
import regalia as G  # noqa: E402

m = P.Mats()
blessed = C.material("blessed", (0.3, 0.58, 1.0), rough=0.3, emit=0.9)   # sky-blue silver
halo = C.material("halo", (0.55, 0.78, 1.0), rough=0.2, emit=1.2)
if UPGRADED:  # every gold part becomes bright polished silver; the holy light turns pale blue
    m.gold = C.material("silver", (0.92, 0.94, 1.0), metal=1.0, rough=0.15)
    holy = C.material("holy_blue", (0.6, 0.82, 1.0), rough=0.2, emit=1.3)
if not UPGRADED:
    m.gold = G.trim
    holy = C.material("holy", (0.6, 0.74, 1.0), rough=0.2, emit=0.95)
m.wood = C.material("white_staff", (0.5, 0.53, 0.6), metal=0.3, rough=0.4)
hair = C.material("hair", (0.5, 0.4, 0.28), metal=0.0, rough=0.5)
hair_light = C.material("hair_light", (0.68, 0.58, 0.42), metal=0.0, rough=0.5)
white = C.material("robe_white", (0.62, 0.66, 0.74), rough=0.8)
ivory = C.material("robe_ivory", (0.36, 0.41, 0.53), rough=0.85)
plume = C.material("light_plume", (0.42, 0.55, 0.82), rough=0.6, emit=0.42)
quill = C.material("light_quill", (0.62, 0.76, 1.0), rough=0.5, emit=0.62)
b = C.Builder("paragon_cleric")
body = b.pivot("body", (0.0, 0.0, 0.0))
robe = b.pivot("robe", (0.0, 0.0, 1.0), parent=body)   # the skirt sways from the waist
feet = {s: b.pivot(f"foot{s}", (0.08, 0.09 * s, 0.04), parent=body) for s in (P.L, P.R)}

for s in (P.L, P.R):                                    # soft shoes that peek out under the hem
    with b.under(feet[s]):
        b.blob(m.gold, (0.08, 0.09 * s, 0.045), (0.085, 0.045, 0.04))


DOWN = [0.0]                                             # how far she's sunk to her knees: her robes lie out on the ground


def cloth(phase=0.0, wind=0.0, rise=0.0, sway=0.0):
    """Robe, cape, stole and hair. wind carries them back; rise floats them up and out in the light;
    phase runs the folds along them; sway throws them to her left."""
    w = phase * math.tau
    with b.rebuild("skirt"), b.under(robe):
        n = 40
        for layer, (long, wide, mat) in enumerate(((0.99, 1.0, ivory), (0.74, 0.98, white))):    # an under-robe, and a shorter one over it
            trim = blessed if UPGRADED and layer == 0 else m.gold
            for k in range(n):
                a = (k + 0.5 * layer) / n * math.tau
                c, s = math.cos(a), math.sin(a)
                gap = math.pi - abs(a - math.pi)                                                  # open down the front
                if layer == 1 and gap < 0.34:
                    continue
                pts = []
                for j in range(6):
                    f = j / 5
                    fold = 0.024 * math.sin(a * 9 + layer * 2 + 0.5 * math.sin(f * 4 - w)) * f            # broad soft folds, not pipes
                    r = (0.135 + 0.014 * layer) + (0.165 + 0.09 * rise) * wide * f ** 1.25 + fold
                    rip = 0.035 * math.sin(f * 4.5 - w + a * 2 + layer) * f * (0.4 + wind + rise)
                    pts.append(Vector((c * (r + rip) - 0.2 * wind * f ** 1.6, s * (r + rip) + sway * f * f, 1.03 - long * f + (0.1 * rise + 0.05 * wind) * f * f + 0.02 * math.sin(a * 9 + layer * 2) * f)))
                pts = [P.grounded(q, DOWN[0]) for q in pts]
                edge = layer == 1 and gap < 0.34 + math.tau / n
                P.strand(b, m.gold if edge else mat, pts, [0.034, 0.036, 0.039, 0.042, 0.044, 0.044] if not edge else [0.026] * 6, tip=False)
                e = pts[5]
                b.cone(trim, e + Vector((c * 0.004, s * 0.004, 0.03)), e + Vector((c * 0.012, s * 0.012, -0.03)), 0.047, verts=8, radius2=0.047)
    with b.rebuild("cape"), b.under(body):
        for s in (-1, 1):                                # a cape in two long tails, like folded wings
            for k in range(8):
                y = 0.03 + 0.036 * k
                pts = []
                for j in range(7):
                    f = j / 6
                    rip = math.sin(f * 5.5 - w + y * 6 * s) * (0.018 + 0.06 * wind + 0.05 * rise) * f
                    pts.append(Vector((-0.125 - 0.08 * f - (0.42 * wind + 0.2 * rise) * f ** 1.35 - rip + 0.02 * k * f,
                                       s * y * (1.0 + (0.7 + 0.6 * rise) * f) + sway * 1.3 * f * f, 1.4 - (1.36 - 0.075 * k - 0.32 * wind - 0.28 * rise) * f)))
                pts = [P.grounded(q, DOWN[0]) for q in pts]
                P.strand(b, m.team, pts, [0.034, 0.036, 0.037, 0.037, 0.035, 0.03], tip=True)
            P.strand(b, m.gold, [Vector((0.12, 0.05 * s, 1.36)), Vector((0.03, 0.16 * s, 1.39)), Vector((-0.09, 0.17 * s, 1.37))], [0.016, 0.016, 0.014], tip=False)
        for s in (-1, 1):                                # the stole, down the front
            sw = 0.03 * math.sin(w + s) * (0.6 + rise)
            pts = [Vector((0.13, 0.055 * s, 1.34)), Vector((0.178, 0.058 * s, 1.16)), Vector((0.165, 0.06 * s, 0.98)), Vector((0.235 + 0.04 * rise - 0.06 * wind, 0.075 * s + sw * 0.5, 0.72)), Vector((0.29 + 0.1 * rise - 0.14 * wind, 0.085 * s + sw, 0.47 + 0.08 * rise + max(DOWN[0] - 0.34, 0)))]
            P.strand(b, m.team, pts, [0.036, 0.04, 0.04, 0.044, 0.046], tip=False)
            d = (pts[4] - pts[3]).normalized()
            b.cone(m.gold, pts[4], pts[4] + d * 0.06, 0.05, verts=10, radius2=0.05)
            b.blob(holy, pts[3].lerp(pts[4], 0.45) + Vector((0.042, 0, 0.01)), (0.012, 0.022, 0.022))
    with b.rebuild("hair"), b.under(body):
        for k in range(11):                              # long waves, some of them over her shoulders
            y = (k - 5) / 5
            pts = []
            for j in range(7):
                f = j / 6
                wav = 0.035 * math.sin(f * 7.0 - w + k * 0.7) * (0.35 + f) * (0.6 + 0.7 * wind + 0.7 * rise)
                pts.append(Vector((-0.04 - 0.085 * math.sqrt(max(1 - y * y, 0)) * (1 - 0.3 * f) - 0.05 * f - (0.3 * wind + 0.16 * rise) * f ** 1.4 + wav * 0.5,
                                   y * (0.105 + 0.03 * f + 0.09 * rise * f) + wav + sway * f * f, 1.64 - 0.045 * y * y - (0.58 - 0.17 * wind - 0.2 * rise) * f * (1.0 - 0.2 * abs(y)))))
            P.strand(b, hair_light if k % 3 == 1 else hair, pts, [0.05, 0.053, 0.048, 0.044, 0.038, 0.028])
        for s in (-1, 1):
            P.strand(b, hair_light, [Vector((0.075, 0.035 * s, 1.655)), Vector((0.095, 0.088 * s, 1.57)), Vector((0.07, 0.105 * s, 1.45)), Vector((0.1 - 0.05 * wind, 0.12 * s, 1.32 + 0.04 * rise))], [0.026, 0.026, 0.024], tip=True)


with b.under(body):
    b.cone(white, (0.0, 0.0, 0.98), (0.0, 0.0, 1.1), 0.142, verts=18, radius2=0.125, smooth=True)
    b.cone(white, (0.0, 0.0, 1.1), (0.01, 0.0, 1.27), 0.125, verts=18, radius2=0.155, smooth=True)
    b.blob(white, (0.0, 0.0, 1.28), (0.135, 0.175, 0.1))
    b.ring(blessed if UPGRADED else m.gold, (0.0, 0.0, 1.0), 0.148, 0.026, axis="Z")
    b.blob(m.gold, (0.16, 0.0, 1.0), (0.022, 0.05, 0.045))
    # A mantle in the team colour, clasped with a little sun.
    b.blob(m.team, (-0.015, 0.0, 1.365), (0.145, 0.2, 0.06))
    for s in (P.L, P.R):
        b.blob(m.team, (-0.01, 0.165 * s, 1.335), (0.1, 0.075, 0.065))
    b.blob(holy, (0.135, 0.0, 1.355), (0.02, 0.03, 0.03))
    b.cone(m.skin, (0.0, 0.0, 1.38), (0.015, 0.0, 1.48), 0.045, verts=10, radius2=0.042, smooth=True)
    b.blob(m.skin, (0.035, 0.0, 1.55), (0.085, 0.078, 0.1))
    b.blob(hair, (-0.015, 0.0, 1.585), (0.1, 0.1, 0.108))
    b.cone(hair, (0.065, 0.0, 1.66), (0.02, 0.0, 1.68), 0.055, verts=10, radius2=0.06, smooth=True)
    for s in (-1, 1):
        b.blob(m.black, (0.112, 0.03 * s, 1.555), (0.01, 0.013, 0.014))
    G.collar(b, 1.44, 0.195, 0.12, 15)
    for s in (P.L, P.R):
        b.blob(G.plate, (-0.005, 0.235 * s, 1.36), (0.1, 0.075, 0.07))
        P.strand(b, m.gold, [Vector((0.075, 0.22 * s, 1.385)), Vector((0.02, 0.29 * s, 1.41)), Vector((-0.06, 0.32 * s, 1.47))], [0.014, 0.014, 0.008])
    if UPGRADED:                                         # a halo standing behind her head
        b.ring(halo, (-0.115, 0.0, 1.69), 0.175, 0.014, axis="X")
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            d = Vector((0, math.cos(a), math.sin(a)))
            b.cone(halo, Vector((-0.115, 0, 1.69)) + d * 0.19, Vector((-0.115, 0, 1.69)) + d * 0.27, 0.016, verts=6)

OUT = [0.0]


def crowned():
    with b.rebuild("crown"), b.under(body):
        G.crown(b, m.paint, (0.015, 0.0, 1.655), 0.88, 0.0, OUT[0])


# --- Arms, staff and the light in her hand: rebuilt for every pose ------------------------

STAFF_HAND = Vector((0.32, -0.27, 1.12))
STAFF_UP = Vector((0.07, 0.0, 1.86)).normalized()


def staff(hand, up, glow=1.0, spin=0.0):
    """Pale wood bound in gold, and a sun on the end of it, its rays turning slowly."""
    foot, top = hand - up * 1.05, hand + up * 0.66
    b.cone(m.wood, foot, top, 0.02, verts=10, radius2=0.026, smooth=True)
    for f in (0.02, 0.5, 0.56, 0.97):
        q = foot.lerp(top, f)
        b.cone(m.gold, q - up * 0.018, q + up * 0.018, 0.034, verts=10, radius2=0.034)
    flat = Vector((1, 0, 0)) - up * up.x                 # the moon faces the way she does
    flat = flat.normalized() if flat.length > 0.2 else Vector((0, 0, 1))
    side = up.cross(flat)
    moon = top + up * 0.22
    for e in (-1, 1):
        arc = [moon + (-up * math.cos(q) + side * e * math.sin(q)) * 0.21 for q in (k / 7 * 2.6 for k in range(8))]
        P.strand(b, m.gold, arc, [0.034, 0.034, 0.032, 0.028, 0.023, 0.017, 0.009, 0.004], tip=False)
    star = moon + up * 0.03
    b.blob(G.lit, star, (0.05 * glow,) * 3)
    for k in range(8):
        a = spin * math.tau / 8 + k * math.pi / 4
        d = up * math.cos(a) + side * math.sin(a)
        b.cone(G.lit, star, star + d * (0.17 if k % 2 == 0 else 0.1) * glow, 0.026 * glow, verts=6)


def sleeve(shoulder, hand, pole, float_=0.0):
    elbow = P.ik(shoulder, hand, 0.26, 0.27, pole)
    b.cone(white, shoulder, elbow, 0.062, verts=12, radius2=0.056, smooth=True)
    b.blob(white, elbow, (0.058,) * 3)
    d = (hand - elbow).normalized()
    cuff = hand - d * 0.05
    b.cone(white, elbow, cuff, 0.056, verts=14, radius2=0.092, smooth=True)
    b.cone(blessed if UPGRADED else m.gold, cuff - d * 0.018, cuff, 0.092, verts=14, radius2=0.095)
    P.strand(b, ivory, [cuff - d * 0.03 + Vector((0, 0, -0.03)), cuff - d * 0.09 + Vector((0, 0, -0.14 + 0.05 * float_)), cuff - d * 0.2 + Vector((0, 0, -0.25 + 0.14 * float_))], [0.062, 0.05], tip=True)
    b.blob(m.skin, hand, (0.04, 0.036, 0.038))


def staff_arm(hand, up=STAFF_UP, glow=1.0, spin=0.0, float_=0.0):
    up = Vector(up).normalized()
    with b.rebuild("staff"), b.under(body):
        staff(Vector(hand), up, glow, spin)
        sleeve(Vector((0.0, -0.185, 1.325)), Vector(hand), (-0.3, -1.0, -0.6), float_)


def loose_staff(grip, up, hand):
    """The staff let go, and the empty hand that held it."""
    with b.rebuild("staff"):
        with b.under(b.ground):
            staff(grip, up)
        with b.under(body):
            sleeve(Vector((0.0, -0.185, 1.325)), hand, (-0.3, -1.0, -0.6))


SHOULDER = Vector((0.0, 0.185, 1.325))
REST_HAND = Vector((0.36, 0.17, 1.24))


def light_arm(hand, glow, spin=0.0, float_=0.0):
    with b.rebuild("light"), b.under(body):
        sleeve(SHOULDER, Vector(hand), (0.1, 1.0, -0.5), float_)
        if glow > 0.01:
            at = Vector(hand) + Vector((0.07, 0.0, 0.055))
            b.blob(holy, at, (glow,) * 3)
            for k in range(5):                           # sparks of it, circling
                a = spin * math.tau + k * math.tau / 5
                b.blob(holy, at + Vector((math.cos(a) * 0.4, math.sin(a), 0.5 * math.sin(a + k))) * glow * 1.9, (glow * 0.17,) * 3)


def afloat(t=0.0, trail=0.0):
    for s in (P.L, P.R):
        feet[s].location = (0.04 - 0.3 * trail, 0.055 * s, -0.02 - 0.03 * (s > 0) + 0.16 * trail)


def heal_pose(t):
    """Looping: the light goes out of her in slow waves, and she rides up and down on them."""
    stand_pose()
    a = t * math.tau
    lift = 0.5 - 0.5 * math.cos(a)
    afloat()
    body.location = (0, 0, 0.03 * lift)
    body.rotation_euler = (0.02 * math.sin(a), 0.03 + 0.05 * lift, 0)
    cloth(t, 0.12, 0.5 + 0.3 * lift, 0.03 * math.sin(a))
    crowned()
    light_arm(Vector((0.47 + 0.05 * lift, 0.15, 1.34 + 0.09 * lift)), 0.07 + 0.04 * lift, t, 1.0)
    staff_arm(Vector((0.24, -0.32, 1.32 + 0.06 * lift)), (0.16, -0.1, 1.86), 1.15 + 0.3 * lift, t * 1.0, 1.0)
    light_wings(0.98 + 0.03 * lift, 1.34, 0.12 - 0.16 * lift)


def walk_pose(t):
    a = t * math.tau
    stand_pose()
    afloat(t, 1.0)
    body.location = (0, 0, 0.02 * math.sin(a))
    body.rotation_euler = (0.02 * math.sin(a), 0.2, 0)
    robe.rotation_euler = (0, 0.12, 0)
    cloth(t, 0.8, 0.0, 0.03 * math.sin(a))
    crowned()
    light_arm(REST_HAND + Vector((-0.06, 0.02, -0.04 + 0.015 * math.sin(a))), 0.05, t)
    staff_arm(STAFF_HAND + Vector((0.02, -0.05, 0.02 * math.sin(a + 1))), Vector((0.62, -0.1, 1.7)))
    light_wings(0.96, 1.34, 0.42 + 0.1 * math.sin(a))


def cast_pose(t):
    """Hold the Vigil."""
    stand_pose()
    open_, rise, wing, glow, lean, up = P.keyframes([(0.0, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0), (0.14, -0.3, 0.1, 0.95, 1.1, 0.14, -0.02), (0.3, 1.0, 0.9, -0.28, 2.0, -0.12, 0.1), (0.42, 0.95, 0.8, -0.12, 1.7, -0.08, 0.12),
                                               (0.8, 1.0, 0.85, -0.18, 1.8, -0.09, 0.13), (1.0, 0.0, 0.0, 0.5, 1.0, 0.0, 0.0)], t)
    afloat()
    body.location = (0, 0, up + 0.008 * math.sin(t * 25))
    body.rotation_euler = (0, lean, 0)
    cloth(t * 2, 0.08, max(rise, 0))
    crowned()
    out, in_ = max(open_, 0.0), max(-open_, 0.0)
    light_arm(REST_HAND.lerp(Vector((0.14, 0.5, 1.52)), out).lerp(Vector((0.34, 0.03, 1.24)), in_), 0.05 + 0.05 * out, t * 2, out)
    staff_arm(STAFF_HAND.lerp(Vector((0.14, -0.48, 1.5)), out), STAFF_UP.lerp(Vector((0.0, -0.16, 1.0)), out), glow, t * 3, out)
    light_wings(1.0 + 0.16 * out, 1.34, wing)


def stand_pose():
    for s in (P.L, P.R):
        feet[s].location = (0.08, 0.09 * s, 0.04)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    robe.rotation_euler = (0, 0, 0)


def knelt(k, bow, phase=0.12, wind=0.06, glow=1.0):
    """k: 0 on her feet, 1 on her knees; bow: her head and back bent over her staff."""
    stand_pose()
    DOWN[0] = 0.46 * k
    body.location = (0, 0, -DOWN[0])
    body.rotation_euler = (0, 0.24 * bow, 0)
    for s in (P.L, P.R):
        feet[s].location = (0.08 - 0.4 * k, 0.09 * s, 0.04 + DOWN[0])
    cloth(phase, wind)
    crowned()
    tip = 0.24 * bow
    hand = STAFF_HAND.lerp(Vector((0.34, -0.04, 1.08 + DOWN[0])), k)
    staff_arm(hand, STAFF_UP.lerp(Vector((-math.sin(tip), 0.0, math.cos(tip))), k), glow)
    light_arm(REST_HAND.lerp(hand + Vector((0.0, 0.05, -0.1)), k), 0.05 * (1 - k))
    DOWN[0] = 0.0


def rise_pose(t):
    k, bow, up, wind, rise, wing, fold = P.keyframes([
        (0.0, 1.0, 1.0, 0.0, 0.05, 0.0, 0.0, 1.0), (0.16, 1.0, 0.95, 0.0, 0.05, 0.0, 0.0, 1.0), (0.3, 1.0, 0.15, 0.0, 0.08, 0.0, 0.25, 1.0), (0.56, 0.0, 0.0, 0.0, 0.15, 0.2, 0.85, 0.8),
        (0.66, 0.0, -0.2, 0.6, 0.12, 0.6, 1.1, 0.0), (0.74, 0.0, -0.4, 1.0, 0.08, 0.8, 1.14, -0.24), (0.87, 0.0, -0.4, 1.0, 0.08, 0.7, 1.12, -0.12), (1.0, 0.0, 0.0, 0.0, 0.08, 0.0, 0.96, 0.5)], t)
    if k > 0:
        knelt(k * k * (3 - 2 * k), bow, 0.12 + t, wind)
        light_wings(wing, 1.34, fold)
        return
    stand_pose()
    afloat()
    body.rotation_euler = (0, 0.24 * bow, 0)
    cloth(0.12 + t, wind, rise)
    crowned()
    light_arm(REST_HAND.lerp(Vector((0.14, 0.5, 1.5)), up), 0.05 + 0.04 * up, t, up)
    staff_arm(STAFF_HAND.lerp(Vector((0.14, -0.48, 1.5)), up), STAFF_UP.lerp(Vector((0.0, -0.16, 1.0)), up), 1.0 + 0.7 * up, t * 2, up)
    light_wings(wing, 1.34, fold)


def light_wings(size, at, fold, round_=0.0, thin=0.0):
    """Wings, and all of them light: three rows of long feathers from between her shoulders. fold: 1 shut down her back, 0 open,
    below that thrown wide. round_: brought round in front of her, 1 closed. thin: how many have come away."""
    with b.rebuild("wings"), b.under(body):
        if size < 0.02:
            return
        for s in (-1, 1):
            root = Vector((-0.12, 0.06 * s, at))
            for row, (n, long, wide, mat) in enumerate(((11, 1.12, 0.105, plume), (9, 0.72, 0.1, quill), (6, 0.4, 0.085, G.trim))):
                for k in range(n):
                    if thin > 0 and (k * 7 + row * 3 + (s > 0)) % 11 < thin * 11:
                        continue
                    f = k / (n - 1)
                    a = 1.15 - 1.75 * f - fold * (0.55 + 0.55 * f)
                    y, x, z = math.cos(a), -0.34, math.sin(a)
                    if round_ > 0:                                  # each feather goes round her, as far as it's far out
                        z = z * (1 - round_) + (0.75 - 1.75 * f) * 0.8 * round_
                    way = Vector((x, s * y, z))
                    start = root + Vector((-0.03 + 0.03 * row, s * 0.05, 0.05))
                    reach = 0.9 * long * size * (1.0 - 0.42 * f)
                    if round_ > 0:
                        open_mid = start + way * reach * 0.5
                        side = Vector((0.16 + 0.05 * row, s * (0.4 - 0.03 * row), at + 0.22 - 0.75 * f - 0.05 * row))
                        mid = open_mid.lerp(side, round_)
                        way2 = way.lerp(Vector((0.3 - 0.1 * f, -s * (0.95 - 0.3 * f), -0.75 - 0.5 * f)), round_).normalized()
                        F.blade(b, mat, start, mid - start, max((mid - start).length * 1.2, 0.05), wide * size * 1.1, face=(-1, s * 0.6 * round_, 0.3), curl=-0.05)
                        F.blade(b, mat, mid - way2 * 0.06, way2, reach * 0.5 * (1 - round_) + (0.75 - 0.12 * row) * round_, wide * size * 1.15, face=(1, s * 0.4 * round_, 0.3), curl=-0.12 - 0.14 * round_)
                    else:
                        F.blade(b, mat, start + way * 0.08, way, reach, wide * size, face=(1, 0, 0.3), curl=-0.12)


def death_pose(t, facing=0):
    P.whole(b)
    stand_pose()
    fold, round_, bow, thin, OUT[0], up, there = P.keyframes([(0.0, 0.4, 0.0, -0.2, 0.0, 0.0, 0.0, 1.0), (0.08, 0.1, 0.0, -0.3, 0.0, 0.0, 0.02, 1.0), (0.18, -0.1, 0.15, 0.1, 0.0, 0.0, 0.05, 1.0), (0.34, 0.1, 1.0, 0.7, 0.0, 0.0, 0.06, 1.0),
                                                       (0.5, 0.1, 1.04, 0.9, 0.0, 0.0, 0.06, 0.4), (0.54, 0.1, 1.0, 0.9, 0.0, 1.1, 0.08, 0.0), (0.72, -0.2, 0.0, 0.0, 0.15, 1.1, 0.12, 0.0), (0.86, -0.25, 0.0, 0.0, 0.6, 1.1, 0.16, 0.0), (1.0, -0.25, 0.0, 0.0, 1.05, 1.1, 0.2, 0.0)], t)
    afloat()
    body.location = (0, 0, up)
    body.rotation_euler = (0, 0.24 * bow if there > 0 else 0, 0)
    cloth(0.2 + t, 0.05, 0.1)
    crowned()
    light_arm(REST_HAND.lerp(Vector((0.26, 0.05, 1.28)), min(t / 0.3, 1)), 0.05)
    loose_staff(*P.let_go(t, facing, STAFF_HAND, STAFF_UP, 1.05, 1.1, when=0.12, down=0.3, stands=1.3, out=0.62, along=0.05), STAFF_HAND.lerp(Vector((0.26, -0.05, 1.28)), min(t / 0.3, 1)))
    if there <= 0:                                       # only the wings, and her staff on the ground
        wings = b._groups["wings"] if "wings" in b._groups else []
        with b.rebuild("skirt"):
            pass
        for part in ("cape", "hair", "crown", "light"):
            with b.rebuild(part):
                pass
    light_wings(1.0, 1.34, fold, round_, thin)
    if there <= 0:
        b._whole = b.parts
        mine = {id(q) for q in b._groups["wings"]}
        b.parts = [q for q in b.parts if id(q) in mine or q[5] is b.ground]


death_pose.per_facing = True


stand_pose()
afloat()
cloth(0.12, 0.1)
crowned()
light_arm(REST_HAND, 0.05)
staff_arm(STAFF_HAND)
light_wings(0.96, 1.34, 0.5)
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 12, walk_pose)
P.render_anim(b, NAME + "_heal", 12, heal_pose)
P.render_anim(b, NAME + "_cast", 16, cast_pose)
if hasattr(C, "shoot_sheet"):
    C.shoot_sheet(b, NAME + "_rise", 54, rise_pose, 256, 6, P.SPAN, P.LOOK, 4, os.path.join(P.ROOT, "assets", "units"))
P.render_anim(b, NAME + "_death", 18, death_pose)
print("DONE")
