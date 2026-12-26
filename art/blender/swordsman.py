"""Swordsman: a knight who has worn this armour for years. Fluted plate, rounded and fitted, over mail; a
sallet with its visor down and a long plume; a tabard and a heavy cape in the team colour that swing and
drag behind everything he does; a curved heater shield; a broad longsword. He stands like a swordsman,
one foot forward and his weight low.

He's made to be looked down on, small, in a crowd of others like him: his helm and shoulders are bigger than a man's,
and brightest, and his legs are dark steel.
Renders the standing sprite plus his animations:
  swordsman_walk    12 frames: the walk cycle, his shoulders turning against his hips
  swordsman_attack, _attack2, _attack3   12 frames each: his three blows (see "His blows"), landing at t = HIT
  swordsman_death   9 frames: he reels back a step, totters as his knees go, and crashes flat on
                    his back in full plate (t = 0.6); his legs bounce, his sword is flung clear.
  swordsman_kneel   24 frames, 256 px, 6 to a row, from the front only: he sets his sword's point down and goes
                    down on one knee behind it, at the Argent Vigil (paragon.gd)

With --upgraded (the Armory's Tower Shield) the heater shield becomes a tall curved tower shield with a
gold rim and a gold star, and his pauldrons are gilded, so the upgrade shows as a flash of gold; the
sheets are named swordsman_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/swordsman.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "swordsman_up" if UPGRADED else "swordsman"
C.reset_scene()
m = P.Mats()
# Tower Shield's gilding: a deeper, more saturated gold than the shared one, with a faint glow
# so it still reads as gold on the shadowed side at sprite size.
silver = C.material("shield_silver", (0.50, 0.53, 0.58), metal=0.3, rough=0.35)     # the band round the plain shield
trim = C.material("tower_gold", (1.0, 0.52, 0.0), metal=0.7, rough=0.2, emit=0.45)
mail = C.material("mail", (0.2, 0.205, 0.225), metal=0.6, rough=0.6)
blade_mat = C.material("blade", (0.75, 0.78, 0.85), metal=0.9, rough=0.22)
plate_mat = C.material("plate", (0.72, 0.75, 0.82), metal=0.75, rough=0.36)
leg_mat = C.material("leg_plate", (0.23, 0.24, 0.28), metal=0.7, rough=0.45)
b = C.Builder("swordsman")
HIP_Z, KNEE_Z, WAIST = 0.90, 0.50, 1.0
P.WALK_SWING = 0.56      # a longer step than most: at his pace a short one has him scuttling
body = b.pivot("body", (0.0, 0.0, 0.0))
torso = b.pivot("torso", (0.0, 0.0, WAIST), parent=body)  # everything above the belt turns on it
head = b.pivot("head", (0.0, 0.0, 1.42), parent=torso)
head.scale = (1.24, 1.24, 1.2)


def thigh(y):
    s = 1 if y > 0 else -1
    b.cone(mail, (0.0, y * 0.9, 0.92), (0.0, y, 0.52), 0.105, verts=14, radius2=0.07, smooth=True)
    b.cone(leg_mat, (0.025, y * 1.0, 0.82), (0.025, y, 0.56), 0.1, verts=14, radius2=0.074, smooth=True)     # cuisse
    b.cone(m.gold, (0.025, y * 1.0, 0.835), (0.025, y * 1.0, 0.815), 0.102, verts=14, radius2=0.102)


def shin(y):
    s = 1 if y > 0 else -1
    b.blob(leg_mat, (0.03, y, 0.5), (0.085, 0.078, 0.085))                                      # knee cop, winged
    b.cone(leg_mat, (0.03, y + 0.05 * s, 0.5), (-0.01, y + 0.13 * s, 0.52), 0.055, verts=10, radius2=0.02, smooth=True)
    b.cone(leg_mat, (0.015, y, 0.45), (-0.005, y, 0.3), 0.07, verts=14, radius2=0.076, smooth=True)     # greave, with a calf to it
    b.cone(leg_mat, (-0.005, y, 0.3), (0.0, y, 0.1), 0.076, verts=14, radius2=0.05, smooth=True)
    b.blob(leg_mat, (0.0, y, 0.085), (0.062, 0.058, 0.06))
    for q in range(3):                                                                            # lames of the sabaton
        b.blob(leg_mat, (0.055 + 0.055 * q, y + 0.006 * q * s, 0.055 - 0.006 * q), (0.06, 0.056 - 0.006 * q, 0.05 - 0.007 * q))
    b.cone(leg_mat, (0.17, y + 0.012 * s, 0.035), (0.25, y + 0.02 * s, 0.02), 0.038, verts=10, smooth=True)


hips, knees = P.leg_rig(b, body, 0.125, HIP_Z, KNEE_Z, thigh, shin)

with b.under(body):
    b.cone(mail, (0.0, 0.0, 0.8), (0.0, 0.0, 1.0), 0.185, verts=18, radius2=0.145, smooth=True)

with b.under(torso):
    # Waist, and a breastplate that swells and has a ridge down it.
    b.cone(mail, (0.0, 0.0, 0.97), (0.0, 0.0, 1.12), 0.142, verts=16, radius2=0.155, smooth=True)
    b.blob(plate_mat, (0.02, 0.0, 1.22), (0.165, 0.2, 0.2))
    b.blob(plate_mat, (-0.03, 0.0, 1.29), (0.14, 0.215, 0.13))
    b.cone(plate_mat, (0.175, 0.0, 1.3), (0.15, 0.0, 1.07), 0.022, verts=8, radius2=0.012, smooth=True)
    b.cone(m.leather, (0.0, 0.0, 0.985), (0.0, 0.0, 1.04), 0.163, verts=18, radius2=0.156)
    b.blob(m.gold, (0.16, 0.0, 1.01), (0.02, 0.045, 0.04))
    # Gorget, and the sallet: a rounded skull sweeping to a tail, the visor drawn to a prow.
    b.cone(plate_mat, (0.0, 0.0, 1.38), (0.01, 0.0, 1.47), 0.115, verts=16, radius2=0.085, smooth=True)
    b.cone(m.gold, (0.0, 0.0, 1.385), (0.0, 0.0, 1.4), 0.119, verts=16, radius2=0.116)
with b.under(head):
    b.blob(plate_mat, (0.0, 0.0, 1.61), (0.138, 0.124, 0.142))
    b.cone(plate_mat, (-0.04, 0.0, 1.57), (-0.2, 0.0, 1.505), 0.118, verts=14, radius2=0.03, smooth=True)
    b.blob(m.black, (0.085, 0.0, 1.6), (0.07, 0.1, 0.024))                                      # the sight
    for s in (-1, 1):
        b.cone(plate_mat, (0.03, 0.066 * s, 1.545), (0.165, 0.006 * s, 1.535), 0.062, verts=12, radius2=0.022, smooth=True)
        b.cone(plate_mat, (0.05, 0.06 * s, 1.49), (0.15, 0.006 * s, 1.5), 0.05, verts=12, radius2=0.02, smooth=True)
        b.cone(plate_mat, (0.035, 0.085 * s, 1.635), (0.135, 0.02 * s, 1.632), 0.026, verts=10, radius2=0.016, smooth=True)  # the brow over it
        b.blob(m.gold, (0.01, 0.112 * s, 1.59), (0.022, 0.016, 0.022))
    b.cone(plate_mat, (0.09, 0.0, 1.725), (-0.13, 0.0, 1.685), 0.02, verts=8, radius2=0.012, smooth=True)    # its comb
with b.under(torso):
    # Pauldrons: great domes, one lame sliding under another, rolled at the edge.
    for s in (P.L, P.R):
        pm = trim if UPGRADED else plate_mat
        b.blob(pm, (-0.005, 0.255 * s, 1.41), (0.172, 0.135, 0.12))
        b.blob(pm, (-0.005, 0.33 * s, 1.345), (0.158, 0.105, 0.108))
        b.blob(pm, (-0.005, 0.37 * s, 1.27), (0.132, 0.078, 0.085))
        edge = [Vector((0.165 * math.sin(q), (0.315 + 0.07 * math.cos(q * 0.5)) * s, 1.305)) for q in (-1.5 + 0.375 * n for n in range(9))]
        P.strand(b, m.gold if not UPGRADED else plate_mat, edge, [0.02] * 9, tip=False)


def cloth(phase=0.0, wind=0.0, sway=0.0, flat=0.0):
    """His cape, tabard and plume: wind (0..1) carries them back, sway throws them to his left, phase runs
    the folds along them; flat lets them fall out round him (lying down)."""
    w = phase * math.tau
    with b.rebuild("cloth"):
        with b.under(torso):
            n, rows = 11, 7
            for k in range(n):                                       # the cape, pinned at the shoulders
                y = (k / (n - 1) - 0.5) * 2.0
                pts = []
                for r in range(rows + 1):
                    f = r / rows
                    rip = math.sin(f * 6.0 - w + y * 1.4) * (0.018 + 0.075 * wind) * f
                    out = 0.115 + 0.045 * (1 - y * y) + (0.10 + 0.42 * wind) * f ** 1.3 + (0.024 if k % 2 else -0.012) * f + rip
                    pts.append(Vector((-out + 0.1 * flat * f, y * (0.22 + (0.03 + 0.17 * flat) * f) + sway * f * f, 1.4 - (0.86 - 0.14 * wind) * f)))
                P.strand(b, m.team, pts, [0.036 + 0.0014 * r for r in range(rows + 1)], tip=False)
            for s in (-1, 1):
                b.blob(m.gold, (0.055, 0.15 * s, 1.415), (0.028, 0.03, 0.028))
        with b.under(head):
            for k in range(7):                                       # the plume, a long horse-tail of feathers
                y = (k - 3) / 3
                pts = [Vector((-0.02, 0, 1.74)), Vector((-0.10, 0.018 * y, 1.82 - 0.02 * abs(y)))]
                for r in range(1, 4):
                    f = r / 3
                    wav = 0.05 * math.sin(w - f * 3.0)
                    pts.append(Vector((-0.12 - (0.2 + 0.13 * wind) * f, y * (0.018 + 0.045 * f) + wav * f + sway * 0.8 * f * f, 1.82 - 0.02 * abs(y) - (0.27 - 0.17 * wind) * f * f + 0.02 * f)))
                P.strand(b, m.team, pts, [0.02, 0.036, 0.042, 0.036])
        with b.under(body):                                          # the tabard, front and back
            for fb in (1, -1):
                for k in range(5):
                    y = (k - 2) * 0.05
                    swing = (0.05 * math.sin(w + (0 if fb > 0 else 2)) - 0.12 * wind) * 1.0
                    long = 0.44 + 0.04 * (1 - abs(k - 2) / 2)
                    P.strand(b, m.team, [Vector((0.155 * fb, y, 1.0)), Vector((0.195 * fb + swing * 0.4, y * 1.15 + sway * 0.2, 0.8)), Vector((0.205 * fb + swing, y * 1.35 + sway * 0.6, 1.0 - long))], [0.036, 0.04, 0.036], tip=False)
                    b.cone(m.gold, (0.205 * fb + swing, y * 1.35 + sway * 0.6, 1.012 - long), (0.205 * fb + swing * 1.05, y * 1.38 + sway * 0.63, 0.965 - long), 0.038, verts=8, radius2=0.036)
            for s in (-1, 1):                                        # tassets over the hips
                for q in range(2):
                    b.cone(plate_mat, (0.05 - 0.1 * q, 0.15 * s, 0.98), (0.06 - 0.12 * q, 0.205 * s, 0.79), 0.06, verts=10, radius2=0.066, smooth=True)
        with b.under(torso):
            for k in range(5):                                       # its bib, over the breastplate
                y = (k - 2) * 0.05
                P.strand(b, m.team, [Vector((0.115, y * 1.1, 1.38)), Vector((0.172 - 0.05 * abs(y) * 4, y * 1.1, 1.24)), Vector((0.158 - 0.03 * abs(y) * 4, y, 1.02))], [0.026, 0.034, 0.03], tip=False)
            P.strand(b, m.gold, [Vector((0.2, 0.0, 1.31)), Vector((0.21, 0.0, 1.17))], [0.017, 0.012], tip=False)     # a sword on it, in gold
            P.strand(b, m.gold, [Vector((0.195, -0.045, 1.275)), Vector((0.21, 0.0, 1.275)), Vector((0.195, 0.045, 1.275))], [0.013] * 3, tip=False)


SHIELD_AT, SHIELD_TURN = Vector((0.13, 0.50, 1.08)), 1.05     # on guard he carries it at his side, not out in front of him


BAND = 0.035           # how wide the silver round the shield is


def shield(at, turn, tip=0.0):
    """The shield on his left arm, facing `turn` to his left of straight ahead: a curved board, rimmed."""
    n = Vector((math.cos(turn), math.sin(turn), 0.0))
    side = Vector((-math.sin(turn), math.cos(turn), 0.0))
    up = (Vector((0, 0, 1)) - n * tip).normalized()
    hw, top, low = (0.34, 0.52, -0.62) if UPGRADED else (0.32, 0.37, -0.50)     # bigger than life: it's half of his outline
    cols, rows = 6, 8

    def width(v):                                        # how wide it is at height v
        if UPGRADED:
            return hw
        f = max(0.0, (top - 0.33 - v) / (top - 0.33 - low))
        return hw * max(1.0 - f ** 2.1, 0.0)

    def on(u, v, lift=0.0):
        x = u * width(v)
        crown = 0.035 * (1 - u * u) if v == top else 0.0
        return at + side * x + up * (v + crown) + n * (lift - 1.35 * x * x - 0.10 * v * v)
    heights = [top + (low - top) * r / rows for r in range(rows + 1)]
    verts = [on(-1 + 2 * c / cols, v) for v in heights for c in range(cols + 1)]
    faces = [[r * (cols + 1) + c, r * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c] for r in range(rows) for c in range(cols)]
    P.sheet(b, m.paint, verts, faces)
    P.sheet(b, m.leather, [q - n * 0.022 for q in verts], faces)
    rim = [on(-1 + 2 * c / cols, top) for c in range(cols + 1)] + [on(1, v) for v in heights[1:]] + [on(1 - 2 * c / cols, low) for c in range(1, cols + 1)] + [on(-1, v) for v in heights[::-1][1:]]
    P.strand(b, trim if UPGRADED else silver, [q - n * 0.008 for q in rim], [0.026] * len(rim), tip=False)
    if not UPGRADED:                                     # a flat band of silver round the face, so the colour stops short of the edge
        flat = [(-hw + 2 * hw * c / cols, top + 0.035 * (1 - (-1 + 2 * c / cols) ** 2)) for c in range(cols + 1)] + [(width(v), v) for v in heights[1:]] + [(-width(v), v) for v in heights[::-1][1:-1]]
        cx, cy = 0.0, 0.02
        band = []
        for x, v in flat:
            d = math.hypot(x - cx, v - cy)
            k = 1 - BAND * (1.3 if v == low else 1.0) / d
            for q, w in ((x, v), (cx + (x - cx) * k, cy + (v - cy) * k)):
                band.append(at + side * q + up * w + n * (0.034 - 1.35 * q * q - 0.10 * w * w))     # (the board is 0.02 thick)
        N = len(flat)
        P.sheet(b, silver, band, [[2 * i, 2 * i + 1, 2 * ((i + 1) % N) + 1, 2 * ((i + 1) % N)] for i in range(N)])
    mid = 0.12 if UPGRADED else 0.05
    if UPGRADED:                                         # the Warden's star
        for k in range(8):
            a = k * math.pi / 4 + math.pi / 8
            c, s = math.cos(a), math.sin(a)
            P.strand(b, trim, [on(c * 0.2, mid + s * 0.055, 0.02), on(c * 0.8, mid + s * 0.215, 0.02)], [0.026, 0.01], tip=False)
        P.strand(b, trim, [on(math.cos(j * math.tau / 16) * 0.47, mid + math.sin(j * math.tau / 16) * 0.127, 0.02) for j in range(17)], [0.018] * 17, tip=False)
    else:                                                # a chevron
        P.strand(b, m.gold, [on(-0.92, -0.06, 0.012), on(0, 0.12, 0.016), on(0.92, -0.06, 0.012)], [0.02, 0.022, 0.02], tip=False)
    b.blob(trim if UPGRADED else m.gold, on(0, mid, 0.02), (0.07, 0.07, 0.07))
    return at - n * 0.05 - up * 0.02


def plated(shoulder, elbow, hand):
    b.cone(mail, shoulder, elbow, 0.07, verts=12, radius2=0.058, smooth=True)
    b.cone(plate_mat, shoulder.lerp(elbow, 0.35), shoulder.lerp(elbow, 0.85), 0.075, verts=12, radius2=0.064, smooth=True)
    b.blob(plate_mat, elbow, (0.072, 0.072, 0.072))
    b.cone(plate_mat, elbow, elbow + (elbow - shoulder.lerp(hand, 0.5)).normalized() * 0.115, 0.05, verts=10, radius2=0.01, smooth=True)
    b.cone(plate_mat, elbow, hand, 0.068, verts=12, radius2=0.048, smooth=True)
    d = (hand - elbow).normalized()
    b.cone(plate_mat, hand - d * 0.1, hand - d * 0.02, 0.078, verts=12, radius2=0.05, smooth=True)          # the flare of the gauntlet
    b.blob(plate_mat, hand, (0.056, 0.053, 0.053))


def shield_arm(at=SHIELD_AT, turn=SHIELD_TURN, tip=0.0):
    with b.rebuild("shield"), b.under(torso):
        hand = shield(Vector(at), turn, tip)
        shoulder = Vector((0.0, 0.265, 1.34))
        plated(shoulder, P.ik(shoulder, hand, 0.27, 0.27, (-0.5, 0.8, -0.7)), hand)


# --- Sword arm: rebuilt for every pose -------------------------------------------------

SHOULDER = Vector((0.0, -0.265, 1.34))
READY_HAND, READY_DIR = Vector((0.27, -0.40, 1.03)), Vector((0.68, -0.12, 0.72))


def sword(hand, blade):
    blade = Vector(blade).normalized()
    side = blade.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else Vector((0, 1, 0))
    flat = side.cross(blade).normalized()
    b.blob(m.gold, hand - blade * 0.14, (0.042, 0.042, 0.042))             # pommel
    b.rod(m.dark_leather, hand - blade * 0.12, hand + blade * 0.05, 0.023)  # grip
    guard = hand + blade * 0.07
    P.strand(b, m.gold, [guard + side * 0.15 + blade * 0.03, guard + side * 0.06, guard - side * 0.06, guard - side * 0.15 + blade * 0.03], [0.022, 0.024, 0.024, 0.022], tip=False)
    root, neck, point = hand + blade * 0.08, hand + blade * 0.8, hand + blade * 0.96
    for f in (-1, 1):                                                      # broad, with a ridge to catch the light
        P.sheet(b, blade_mat, [root + side * 0.05, neck + side * 0.036, point, neck - side * 0.036, root - side * 0.05, root + flat * 0.018 * f, neck + flat * 0.014 * f],
                [[0, 1, 6, 5], [1, 2, 6], [2, 3, 6], [3, 4, 5, 6]])
    for s in (-1, 1):
        b.cone(blade_mat, root + side * 0.046 * s, neck + side * 0.033 * s, 0.008, verts=6, radius2=0.007)


def sword_arm(hand, blade, dropped=None):
    """His right arm, the hand at `hand`, the sword in it pointing along `blade`. With dropped
    (where the grip is now, in the unit's space) the sword is out of his hand and on its own."""
    with b.rebuild("sword"):
        if dropped is not None:
            sword(dropped, blade)
        with b.under(torso):
            if dropped is None:
                sword(hand, blade)
            plated(SHOULDER, P.ik(SHOULDER, hand, 0.29, 0.28, (-0.2, -1.0, -0.6)), hand)


def stance(step=0.0):
    """One foot forward, knees soft; step (0..1) lunges onto it."""
    P.stand(body, hips, knees)
    torso.rotation_euler = (0, 0, 0)
    head.rotation_euler = (0, 0, 0)
    hips[P.L].rotation_euler = (0.05, -0.22 - 0.34 * step, 0)
    knees[P.L].rotation_euler = (0, 0.2 + 0.3 * step, 0)
    hips[P.R].rotation_euler = (-0.05, 0.12 + 0.30 * step, 0)
    knees[P.R].rotation_euler = (0, 0.14, 0)
    body.location = (0, 0, -0.012 - 0.055 * step)


# --- His blows ------------------------------------------------------------------------
# Three of them, one after another (unit_feel.gd), each starting from about where the last one left him: a cut down from
# his right shoulder, a backhand up out of it from his left hip, and an overhead chop with all his weight. In each his
# hips go first, his shoulders whip round after them, the arm comes last and the blade last of all; and the shield is
# never idle: it covers him as he winds up, and is hauled back as the cut goes in, which is what pulls him round.
#
# A key: t; hips and shoulders (which way they're turned: + brings his sword side forward; the shoulders' is from straight
# ahead, not from the hips); lean (forward) and tilt (down to his right); step (0..1, onto his front foot) and drop (how far
# he sinks); then, in his chest's space, his sword hand and blade, and the shield's place, turn and tip; then the cape: thrown
# to his left, and back.
HIT = 5 / 12  # the frame the blade connects (unit_types.gd attack_hit)
K = 1 / 12
V = Vector
GUARD = (0.0, 0.0, 0.0, 0.0, 0.0, 0.0, READY_HAND, READY_DIR, SHIELD_AT, SHIELD_TURN, 0.0, 0.0, 0.08)
CUT = [
    (0,) + GUARD,
    (1 * K, -0.27, -0.45, -0.02, 0.05, -0.15, 0.02, V((0.16, -0.46, 1.22)), V((0.05, -0.45, 0.90)), V((0.24, 0.42, 1.16)), 0.75, 0.0, -0.05, 0.10),
    (2 * K, -0.51, -0.95, -0.08, 0.10, -0.40, 0.05, V((-0.06, -0.48, 1.50)), V((-0.55, -0.25, 0.80)), V((0.30, 0.36, 1.22)), 0.65, 0.08, -0.14, 0.12),
    (3 * K, -0.57, -1.12, -0.12, 0.12, -0.50, 0.07, V((-0.10, -0.42, 1.60)), V((-0.80, 0.05, 0.60)), V((0.31, 0.35, 1.24)), 0.65, 0.10, -0.18, 0.12),
    (4 * K, 0.22, -0.25, 0.10, 0.02, 0.55, 0.06, V((0.12, -0.55, 1.50)), V((-0.45, -0.85, 0.30)), V((0.14, 0.50, 1.14)), 1.10, 0.0, -0.20, 0.45),
    (5 * K, 0.51, 0.55, 0.30, -0.08, 1.05, 0.10, V((0.46, -0.36, 1.12)), V((0.82, -0.50, -0.25)), V((-0.12, 0.56, 1.12)), 1.65, -0.10, 0.02, 0.75),
    (6 * K, 0.62, 1.02, 0.36, -0.14, 1.10, 0.13, V((0.48, 0.02, 0.92)), V((0.62, 0.62, -0.45)), V((-0.24, 0.52, 1.14)), 2.00, -0.15, 0.26, 0.55),
    (7 * K, 0.62, 1.16, 0.34, -0.14, 1.05, 0.14, V((0.38, 0.16, 0.86)), V((0.10, 0.92, -0.35)), V((-0.27, 0.50, 1.15)), 2.10, -0.15, 0.32, 0.30),
    (8 * K, 0.54, 0.98, 0.27, -0.10, 0.85, 0.11, V((0.36, 0.12, 0.88)), V((0.20, 0.95, -0.20)), V((-0.18, 0.54, 1.13)), 1.85, -0.08, 0.22, 0.16),
    (9 * K, 0.32, 0.58, 0.16, -0.05, 0.55, 0.07, V((0.38, -0.04, 0.95)), V((0.60, 0.65, 0.20)), V((0.0, 0.54, 1.10)), 1.45, 0.0, 0.08, 0.10),
    (10 * K, 0.14, 0.24, 0.07, 0.0, 0.25, 0.03, V((0.36, -0.20, 1.02)), V((0.65, 0.25, 0.60)), V((0.10, 0.51, 1.09)), 1.15, 0.0, 0.0, 0.08),
    (1.0,) + GUARD,
]
BACKHAND = [      # not from his guard: it comes straight up out of the end of the cut, and he only coils tighter meanwhile
    (0, 0.61, 1.18, 0.30, -0.14, 0.85, 0.14, V((0.33, 0.18, 0.88)), V((-0.04, 0.93, -0.36)), V((-0.20, 0.54, 1.17)), 1.90, -0.10, 0.26, 0.18),
    (1 * K, 0.60, 1.21, 0.26, -0.14, 0.58, 0.15, V((0.28, 0.20, 0.90)), V((-0.18, 0.92, -0.35)), V((-0.10, 0.55, 1.20)), 1.65, -0.04, 0.22, 0.12),
    (2 * K, 0.61, 1.26, 0.22, -0.14, 0.30, 0.16, V((0.24, 0.20, 0.91)), V((-0.32, 0.88, -0.34)), V((0.0, 0.53, 1.23)), 1.42, 0.04, 0.20, 0.10),
    (3 * K, 0.64, 1.32, 0.20, -0.14, 0.14, 0.17, V((0.21, 0.19, 0.92)), V((-0.42, 0.84, -0.33)), V((0.06, 0.51, 1.25)), 1.28, 0.08, 0.20, 0.10),
    (4 * K, -0.07, 0.45, 0.16, -0.02, 0.60, 0.09, V((0.42, -0.02, 1.06)), V((0.40, 0.90, 0.05)), V((0.12, 0.51, 1.18)), 1.05, 0.05, 0.22, 0.40),
    (5 * K, -0.35, -0.32, 0.10, 0.08, 0.95, 0.06, V((0.50, -0.26, 1.24)), V((0.93, 0.30, 0.12)), V((-0.04, 0.57, 1.13)), 1.45, 0.0, 0.0, 0.72),
    (6 * K, -0.49, -0.80, 0.02, 0.14, 0.95, 0.04, V((0.34, -0.55, 1.40)), V((0.50, -0.78, 0.38)), V((-0.14, 0.57, 1.14)), 1.70, -0.08, -0.26, 0.50),
    (7 * K, -0.51, -0.95, -0.03, 0.15, 0.85, 0.04, V((0.16, -0.62, 1.46)), V((-0.10, -0.86, 0.50)), V((-0.16, 0.56, 1.15)), 1.75, -0.08, -0.30, 0.28),
    (8 * K, -0.43, -0.80, -0.02, 0.11, 0.65, 0.03, V((0.14, -0.58, 1.38)), V((-0.10, -0.74, 0.68)), V((-0.08, 0.56, 1.13)), 1.55, 0.0, -0.18, 0.15),
    (9 * K, -0.24, -0.45, 0.0, 0.06, 0.40, 0.02, V((0.20, -0.48, 1.24)), V((0.15, -0.45, 0.88)), V((0.04, 0.54, 1.10)), 1.30, 0.0, -0.06, 0.10),
    (10 * K, -0.09, -0.18, 0.0, 0.02, 0.18, 0.01, V((0.28, -0.38, 1.15)), V((0.38, -0.20, 0.88)), V((0.11, 0.51, 1.09)), 1.12, 0.0, 0.0, 0.08),
    (1.0,) + GUARD,
]
CHOP = [      # out of the end of the backhand: the sword's already up on his right, and goes on up and over
    (0, -0.50, -0.93, -0.05, 0.14, 0.66, 0.04, V((0.13, -0.59, 1.51)), V((-0.22, -0.76, 0.61)), V((-0.11, 0.56, 1.16)), 1.62, -0.05, -0.24, 0.18),
    (1 * K, -0.46, -0.87, -0.11, 0.13, 0.25, 0.05, V((0.07, -0.49, 1.62)), V((-0.44, -0.50, 0.74)), V((0.03, 0.54, 1.18)), 1.32, 0.02, -0.16, 0.12),
    (2 * K, -0.40, -0.77, -0.19, 0.10, -0.28, 0.03, V((0.01, -0.36, 1.74)), V((-0.70, -0.18, 0.69)), V((0.22, 0.44, 1.23)), 0.88, 0.10, -0.10, 0.10),
    (3 * K, -0.34, -0.68, -0.27, 0.08, -0.65, -0.02, V((-0.04, -0.26, 1.80)), V((-0.90, 0.10, 0.28)), V((0.33, 0.35, 1.28)), 0.58, 0.16, -0.08, 0.10),
    (4 * K, 0.16, -0.10, 0.12, 0.0, 0.60, 0.0, V((0.30, -0.26, 1.76)), V((0.05, 0.05, 1.0)), V((0.16, 0.49, 1.15)), 1.05, 0.0, -0.05, 0.55),
    (5 * K, 0.38, 0.42, 0.52, -0.04, 1.25, 0.17, V((0.54, -0.18, 1.14)), V((0.93, -0.10, -0.38)), V((-0.12, 0.56, 1.12)), 1.65, -0.10, 0.02, 0.95),
    (6 * K, 0.41, 0.55, 0.62, -0.06, 1.25, 0.22, V((0.46, -0.06, 0.96)), V((0.70, 0.05, -0.72)), V((-0.20, 0.54, 1.13)), 1.85, -0.12, 0.06, 0.60),
    (7 * K, 0.41, 0.55, 0.60, -0.06, 1.20, 0.22, V((0.45, -0.05, 0.94)), V((0.68, 0.08, -0.73)), V((-0.18, 0.55, 1.13)), 1.80, -0.12, 0.08, 0.26),
    (8 * K, 0.34, 0.46, 0.48, -0.04, 1.00, 0.17, V((0.43, -0.10, 0.97)), V((0.80, 0.08, -0.55)), V((-0.08, 0.56, 1.11)), 1.60, -0.05, 0.05, 0.16),
    (9 * K, 0.20, 0.28, 0.26, 0.0, 0.62, 0.09, V((0.40, -0.20, 1.03)), V((0.88, 0.02, 0.10)), V((0.04, 0.53, 1.09)), 1.30, 0.0, 0.0, 0.10),
    (10 * K, 0.08, 0.10, 0.10, 0.0, 0.28, 0.03, V((0.36, -0.27, 1.08)), V((0.72, 0.0, 0.60)), V((0.11, 0.51, 1.08)), 1.12, 0.0, 0.0, 0.08),
    (1.0,) + GUARD,
]


def blow(keys):
    def pose(t):
        hipped, turn, lean, tilt, step, sink, hand, blade, at, faces, tip, sway, wind = P.keyframes(keys, t)
        stance(max(step, 0.0))
        back = max(-step, 0.0)                               # his weight on his back foot, the front one light
        front, rear = 0.55 * sink * 4, 0.45 * sink * 4
        hips[P.L].rotation_euler = (0.05, -0.22 - 0.36 * max(step, 0.0) - 0.10 * back - front * 0.5, 0)
        knees[P.L].rotation_euler = (0, 0.2 + 0.34 * max(step, 0.0) + 0.16 * back + front, 0)
        hips[P.R].rotation_euler = (-0.05 - 0.05 * max(step, 0.0), 0.12 + 0.36 * max(step, 0.0) - 0.16 * back - rear * 0.35, 0)
        knees[P.R].rotation_euler = (0, 0.14 + 0.16 * max(step, 0.0) + 0.42 * back + rear, 0)
        body.location = (0.07 * step, 0.0, -0.012 - 0.06 * abs(step) - sink * 0.8)
        body.rotation_euler = (0, 0, hipped)
        body_lean, chest = lean * 0.25, lean * 0.85
        body.rotation_euler = (body_lean * math.sin(hipped), body_lean * math.cos(hipped), hipped)
        torso.rotation_euler = (chest * math.sin(turn) + tilt * math.cos(turn), chest * math.cos(turn) - tilt * math.sin(turn), turn - hipped)
        head.rotation_euler = (0, 0, -0.75 * turn)           # his eyes stay on his man
        cloth(0.1 + t, wind, sway)
        shield_arm(at, faces, tip)
        sword_arm(hand, blade)
    return pose


attack_pose, backhand_pose, chop_pose = blow(CUT), blow(BACKHAND), blow(CHOP)


def death_pose(t, facing=0):
    """He falls backwards, twisting as he goes so that he always ends up lying across the picture:
    a man on his back with his head away from the camera, seen from this high up, looks like one
    standing."""
    P.stand(body, hips, knees)
    torso.rotation_euler = (0, 0, 0)
    head.rotation_euler = (0, 0, 0)
    cloth(t * 1.2, 0.35 * math.sin(math.pi * min(t / 0.6, 1.0)), 0.12 * math.sin(t * 9) * (1 - t), min(t / 0.6, 1.0))
    shield_arm(SHIELD_AT.lerp(Vector((0.2, 0.52, 1.16)), min(t / 0.6, 1.0)), SHIELD_TURN + 0.5 * min(t / 0.6, 1.0))
    x, z, pitch, l_hip, l_knee, r_hip, r_knee = P.keyframes([   # x, z: where his hips are
        (0.0, 0.00, 0.90, -0.12, 0.00, 0.05, 0.00, 0.05),    # struck
        (0.1, -0.06, 0.88, -0.24, 0.35, 0.20, -0.25, 0.30),  # a step back to save himself
        (0.2, -0.13, 0.86, -0.26, -0.15, 0.45, 0.30, 0.45),  # and another
        (0.3, -0.18, 0.80, -0.42, -0.35, 0.75, -0.10, 0.70),  # the knees go
        (0.4, -0.20, 0.68, -0.78, -0.50, 0.90, -0.30, 0.85),
        (0.5, -0.14, 0.42, -1.22, -0.75, 0.90, -0.50, 0.80),
        (0.6, -0.04, 0.21, -1.57, -0.95, 0.60, -0.60, 0.45),  # flat on his back, legs flying up
        (0.7, -0.04, 0.26, -1.48, -0.35, 0.25, -0.12, 0.25),  # he bounces
        (0.8, -0.04, 0.21, -1.56, -0.22, 0.45, 0.02, 0.06),
        (1.0, -0.04, 0.21, -1.56, -0.22, 0.45, 0.02, 0.06),
    ], t)
    step = math.tau / C.DIRECTIONS
    lie = facing                                         # his head goes the opposite way to his facing
    if 0 < facing < C.DIRECTIONS // 2:                   # facing us: turn him to the nearer side
        lie = min(facing, 1) if facing <= C.DIRECTIONS // 4 else max(facing, C.DIRECTIONS // 2 - 1)
    twist = min(max((t - 0.1) / 0.45, 0.0), 1.0)
    yaw = (facing - lie) * step * twist * twist * (3 - 2 * twist)
    cy, sy = math.cos(yaw), math.sin(yaw)

    def turned(v):
        return Vector((v[0] * cy - v[1] * sy, v[0] * sy + v[1] * cy, v[2]))

    body.rotation_euler = (0, pitch, yaw)
    # Put his hips at (x, z) whatever the pitch: undo where the turn about his feet would take them.
    body.location = turned((x - HIP_Z * math.sin(pitch), 0.0, z - HIP_Z * math.cos(pitch)))
    for s, hip, knee in ((P.L, l_hip, l_knee), (P.R, r_hip, r_knee)):
        hips[s].rotation_euler = (0.06 * s * twist, hip, 0)
        knees[s].rotation_euler = (0, knee, 0)
    hand, grip, blade = P.keyframes([                    # the hand is his; the sword goes its own way
        (0.0, Vector((0.32, -0.36, 1.16)), Vector((0.32, -0.36, 1.18)), Vector((0.45, -0.15, 0.85))),
        (0.1, Vector((0.22, -0.55, 1.34)), Vector((0.05, -0.58, 1.38)), Vector((0.20, -0.45, 0.85))),
        (0.2, Vector((0.20, -0.66, 1.45)), Vector((-0.10, -0.72, 1.50)), Vector((-0.10, -0.60, 0.75))),
        (0.3, Vector((0.18, -0.66, 1.55)), Vector((-0.28, -0.86, 1.55)), Vector((-0.50, -0.70, 0.45))),
        (0.4, Vector((0.16, -0.70, 1.55)), Vector((-0.36, -0.90, 1.20)), Vector((-0.70, -0.70, 0.05))),
        (0.5, Vector((0.10, -0.74, 1.50)), Vector((-0.38, -0.94, 0.72)), Vector((-0.25, -0.95, -0.15))),
        (0.6, Vector((0.02, -0.78, 1.45)), Vector((-0.36, -0.96, 0.24)), Vector((0.45, -0.85, -0.12))),
        (0.7, Vector((0.10, -0.80, 1.42)), Vector((-0.34, -0.97, 0.10)), Vector((0.85, -0.45, 0.06))),
        (0.8, Vector((-0.08, -0.82, 1.40)), Vector((-0.33, -0.97, 0.03)), Vector((0.95, -0.20, 0.00))),
        (1.0, Vector((-0.08, -0.82, 1.40)), Vector((-0.33, -0.97, 0.03)), Vector((0.95, -0.20, 0.00))),
    ], t)
    if t < 0.05:
        sword_arm(hand, blade)
    else:
        sword_arm(hand, turned(blade), dropped=turned(grip))


death_pose.per_facing = True


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    twist = math.sin(a)
    torso.rotation_euler = (0.03 * math.cos(a), 0.07, -0.2 * twist)      # shoulders against hips
    cloth(t, 0.42, -0.05 * twist)
    shield_arm(SHIELD_AT + Vector((0.07 * twist, 0.02 * twist, 0.03 * math.cos(2 * a - 0.6))), SHIELD_TURN - 0.16 * twist, 0.05 * math.sin(2 * a))   # heavy: it swings with his arm, and lags
    sword_arm(READY_HAND + Vector((-0.03 - 0.05 * twist, 0.0, 0.02 * math.cos(2 * a))), READY_DIR + Vector((0.08 * twist, 0, 0)))


def kneel_pose(t):
    k, bow, hold = P.keyframes([(0.0, 0.0, 0.0, 0.0), (0.3, 0.0, 0.0, 1.0), (0.72, 1.0, 0.45, 1.0), (1.0, 1.0, 1.0, 1.0)], t)
    P.genuflect(body, torso, hips, knees, k, bow)
    cloth(0.1 + t, 0.05, 0.0, 0.0)
    shield_arm(SHIELD_AT.lerp(Vector((0.18, 0.43, 0.98)), k), SHIELD_TURN + 0.75 * k)
    hand, blade = P.planted(WAIST, k, bow, (0.5, -0.1, 0.99))
    sword_arm(READY_HAND.lerp(hand, hold), Vector(READY_DIR).lerp(blade, hold) if hold < 1 else blade)


print("WALK_STRIDE", P.walk_stride(HIP_Z))
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""   # one sheet by itself (still, walk, attack, attack2, attack3, death, kneel), so several can be drawn at once
if ONLY not in ("", "still"):
    C.setup_stage(look_at=(0.0, 0.0, P.LOOK), ortho_scale=P.SPAN)       # (P.render does this for the still)
if ONLY in ("", "still"):
    attack_pose(0.0)
    P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
if ONLY in ("", "walk"):
    P.render_anim(b, NAME + "_walk", 12, walk_pose)
if ONLY in ("", "attack"):
    P.render_anim(b, NAME + "_attack", 12, attack_pose)
if ONLY in ("", "attack2"):
    P.render_anim(b, NAME + "_attack2", 12, backhand_pose)
if ONLY in ("", "attack3"):
    P.render_anim(b, NAME + "_attack3", 12, chop_pose)
if ONLY in ("", "death"):
    P.render_anim(b, NAME + "_death", 9, death_pose, span=0.9)
if ONLY in ("", "kneel"):
    if hasattr(C, "shoot_sheet"):
        C.shoot_sheet(b, NAME + "_kneel", 24, kneel_pose, 256, 6, P.SPAN, P.LOOK, 4, os.path.join(P.ROOT, "assets", "units"))
    else:
        P.render_sheet(b, NAME + "_kneel", 24, kneel_pose, 256, 6, 4)
print("DONE")
