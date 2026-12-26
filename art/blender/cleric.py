"""Cleric: a young saint in layers of white that never quite fall still, a team-coloured mantle, stole
and long split cape, and hair to her waist under a gold circlet. Her staff ends in a sun with rays of
gold; a second light, the one she gives away, burns over her raised left hand.

Renders the standing sprite plus three animations:
  cleric_walk   8 frames: a light, quick step, everything she wears drifting behind it
  cleric_cast   10 frames, looping: healing. She's lifted onto her toes by it, staff high and her hand
                out to whoever needs it, robes and hair floating up in the light. (feats_fx.gd draws
                the light itself.)
  cleric_death 12 frames
  cleric_kneel  24 frames, 256 px, 6 to a row, from the front only: down on her knees, her robes round her, both hands on
                her staff, at the Argent Vigil (paragon.gd)

With --upgraded (the Armory's Blessed Silver) her gold turns to polished silver, sky-blue bands edge her
robe, her light turns pale blue and a halo stands behind her head; the sheets are named cleric_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/cleric.py [-- --upgraded]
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
NAME = "cleric_up" if UPGRADED else "cleric"
C.reset_scene()
m = P.Mats()
blessed = C.material("blessed", (0.3, 0.58, 1.0), rough=0.3, emit=0.9)   # sky-blue silver
halo = C.material("halo", (0.55, 0.78, 1.0), rough=0.2, emit=1.2)
if UPGRADED:  # every gold part becomes bright polished silver; the holy light turns pale blue
    m.gold = C.material("silver", (0.92, 0.94, 1.0), metal=1.0, rough=0.15)
    holy = C.material("holy_blue", (0.6, 0.82, 1.0), rough=0.2, emit=1.3)
if not UPGRADED:
    m.gold = C.material("bright_gold", (1.0, 0.6, 0.14), metal=0.35, rough=0.35, emit=0.12)
    holy = C.material("holy", (1.0, 0.82, 0.35), rough=0.2, emit=1.3)
hair = C.material("hair", (0.42, 0.2, 0.06), metal=0.0, rough=0.5)
hair_light = C.material("hair_light", (0.62, 0.36, 0.12), metal=0.0, rough=0.5)
white = C.material("robe_white", (0.86, 0.84, 0.78), rough=0.85)
ivory = C.material("robe_ivory", (0.66, 0.62, 0.54), rough=0.9)
plume = C.material("light_plume", (0.8, 0.9, 1.0) if UPGRADED else (1.0, 0.93, 0.72), rough=0.6, emit=0.75)
b = C.Builder("cleric")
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
            for k in range(5):
                y = 0.035 + 0.045 * k
                pts = []
                for j in range(7):
                    f = j / 6
                    rip = math.sin(f * 5.5 - w + y * 6 * s) * (0.018 + 0.06 * wind + 0.05 * rise) * f
                    pts.append(Vector((-0.125 - 0.08 * f - (0.42 * wind + 0.2 * rise) * f ** 1.35 - rip + 0.02 * k * f,
                                       s * y * (1.0 + (0.45 + 0.6 * rise) * f) + sway * 1.3 * f * f, 1.39 - (1.12 - 0.09 * k - 0.25 * wind - 0.28 * rise) * f)))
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
    b.ring(m.gold, (0.02, 0.0, 1.622), 0.097, 0.013, axis="Z")
    b.cone(m.gold, (0.118, 0.0, 1.62), (0.112, 0.0, 1.68), 0.02, verts=6)
    b.blob(holy, (0.124, 0.0, 1.625), (0.015, 0.018, 0.018))
    if UPGRADED:                                         # a halo standing behind her head
        b.ring(halo, (-0.115, 0.0, 1.69), 0.175, 0.014, axis="X")
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            d = Vector((0, math.cos(a), math.sin(a)))
            b.cone(halo, Vector((-0.115, 0, 1.69)) + d * 0.19, Vector((-0.115, 0, 1.69)) + d * 0.27, 0.016, verts=6)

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
    sun = top + up * 0.17
    flat = Vector((1, 0, 0)) - up * up.x                 # the sun faces the way she does
    flat = flat.normalized() if flat.length > 0.2 else Vector((0, 0, 1))
    side = up.cross(flat)
    ring = [sun + (up * math.cos(q) + side * math.sin(q)) * 0.115 for q in (k * math.tau / 16 for k in range(17))]
    P.strand(b, m.gold, ring, [0.017] * 17, tip=False)
    for k in range(8):
        a = spin * math.tau / 8 + k * math.pi / 4
        d = up * math.cos(a) + side * math.sin(a)
        b.cone(m.gold, sun + d * 0.12, sun + d * (0.235 if k % 2 == 0 else 0.185), 0.026, verts=6)
    b.blob(holy, sun, (0.07 * glow, 0.07 * glow, 0.07 * glow))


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


def cast_pose(t):
    """Looping: the light goes out of her in slow waves, and she rides up and down on them."""
    stand_pose()
    a = t * math.tau
    lift = 0.5 - 0.5 * math.cos(a)
    body.location = (0, 0, 0.05 + 0.035 * lift)
    body.rotation_euler = (0.025 * math.sin(a), 0.03 + 0.05 * lift, 0)
    cloth(t, 0.12, 0.65 + 0.35 * lift, 0.03 * math.sin(a))
    light_arm(Vector((0.47 + 0.05 * lift, 0.15, 1.34 + 0.09 * lift)), 0.055 + 0.035 * lift, t, 1.0)
    staff_arm(Vector((0.24, -0.3, 1.36 + 0.06 * lift)), (0.16, -0.1, 1.86), 1.15 + 0.4 * lift, t * 1.0, 1.0)


FOOT_REACH = 0.30


def walk_pose(t):
    a = t * math.tau
    for s, offset in ((P.L, 0.0), (P.R, math.pi)):
        p = a + offset
        feet[s].location = (0.08 + FOOT_REACH * math.sin(p), 0.09 * s, 0.04 + 0.07 * max(0.0, math.cos(p)))
    swing = math.sin(a)
    body.location = (0, 0, 0.03 * math.cos(2 * a) - 0.03)
    body.rotation_euler = (0, 0.07, 0.08 * swing)
    robe.rotation_euler = (0.05 * swing, -0.07 + 0.03 * math.cos(2 * a), 0)     # hem trails back
    cloth(t, 0.55, 0.0, -0.035 * swing)
    light_arm(REST_HAND + Vector((0, 0, 0.015 * math.cos(2 * a))), 0.045, t)
    # The staff swings with her stride, planted ahead on one step and trailing on the other.
    staff_arm(STAFF_HAND + Vector((0.06 * swing, 0.0, 0.03 * abs(swing))), Vector((0.12 + 0.3 * swing, 0.0, 1.86)))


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
    tip = 0.24 * bow
    hand = STAFF_HAND.lerp(Vector((0.34, -0.04, 1.08 + DOWN[0])), k)
    staff_arm(hand, STAFF_UP.lerp(Vector((-math.sin(tip), 0.0, math.cos(tip))), k), glow)
    light_arm(REST_HAND.lerp(hand + Vector((0.0, 0.05, -0.1)), k), 0.05 * (1 - k))
    DOWN[0] = 0.0


def kneel_pose(t):
    k, bow = P.keyframes([(0.0, 0.0, 0.0), (0.12, 0.0, 0.0), (0.7, 1.0, 0.4), (1.0, 1.0, 1.0)], t)
    knelt(k * k * (3 - 2 * k), bow, 0.12 + 0.4 * t)


def light_wings(size, at, fold):
    """Wings, and all of them light: long feathers fanned from between her shoulders."""
    with b.rebuild("wings"), b.under(body):
        if size < 0.02:
            return
        for s in (-1, 1):
            root = Vector((-0.1, 0.05 * s, at))
            for row, (n, long, wide) in enumerate(((9, 1.05, 0.12), (7, 0.62, 0.1))):
                for k in range(n):
                    f = k / (n - 1)
                    a = 1.25 - 1.75 * f - fold * (0.5 + f)
                    way = Vector((-0.32, s * math.cos(a), math.sin(a)))
                    F.blade(b, plume if (k + row) % 3 else holy, root + way * 0.1 + Vector((0.03 * row, 0, 0)), way, 0.88 * long * size * (1.0 - 0.45 * f), wide * size, face=(1, 0, 0.3), curl=-0.12)


def death_pose(t, facing=0):
    """She doesn't fall. The light she carried comes up through her and lifts her off her feet; for a moment
    it has wings; and it takes her, from the hem up. Her staff stands where she left it, and then tips over."""
    P.whole(b)
    stand_pose()
    up, lean, rise, open_, wing, line, fold = P.keyframes([
        (0.00, 0.00, 0.00, 0.0, 0.0, 0.00, -0.5, 1.0), (0.09, 0.00, -0.12, 0.2, 0.2, 0.00, -0.5, 1.0), (0.17, 0.05, 0.10, 0.5, 0.5, 0.10, -0.5, 0.9), (0.26, 0.16, -0.05, 0.9, 0.9, 0.55, -0.4, 0.45),
        (0.34, 0.27, -0.13, 1.1, 1.0, 0.95, 0.1, 0.0), (0.42, 0.34, -0.15, 1.2, 1.0, 1.05, 0.55, -0.12), (0.50, 0.38, -0.15, 1.2, 1.05, 1.0, 1.0, 0.0), (0.59, 0.44, -0.15, 1.2, 1.1, 0.9, 1.5, 0.1),
        (0.67, 0.52, -0.12, 1.2, 1.1, 0.7, 2.0, 0.0), (0.75, 0.80, -0.1, 1.2, 1.1, 0.4, 2.9, -0.3), (0.84, 0.9, 0.0, 1.0, 1.0, 0.0, 9.0, 0.0), (1.00, 0.9, 0.0, 1.0, 1.0, 0.0, 9.0, 0.0)], t)
    body.location = (0, 0, up)
    body.rotation_euler = (0, lean, 0)
    for s in (P.L, P.R):
        feet[s].location = (0.02, 0.05 * s, 0.0)
    cloth(t * 1.5, 0.0, rise)
    light_arm(REST_HAND.lerp(Vector((0.16, 0.5, 1.5)), open_), 0.045 + 0.04 * open_, t * 2, rise)
    light_wings(wing, 1.36, fold)
    loose_staff(*P.let_go(t, facing, STAFF_HAND, STAFF_UP, 1.05, 1.06, when=0.6, down=0.3, stands=1.3, out=0.5, along=0.05),
                STAFF_HAND.lerp(Vector((0.16, -0.5, 1.5)), open_))
    if t > 0.3:
        P.dissolve(b, holy, line)


death_pose.per_facing = True


stand_pose()
cloth(0.12, 0.06)
light_arm(REST_HAND, 0.05)
staff_arm(STAFF_HAND)
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_cast", 10, cast_pose)
P.render_anim(b, NAME + "_death", 12, death_pose)
if hasattr(C, "shoot_sheet"):
    P.whole(b)
    light_wings(0.0, 0, 0)
    C.shoot_sheet(b, NAME + "_kneel", 24, kneel_pose, 256, 6, P.SPAN, P.LOOK, 4, os.path.join(P.ROOT, "assets", "units"))
print("DONE")
