"""The Swordsman's Paragon: a knight who has knelt at the Argent Vigil and got up with its crown on. The same man, half as big again, and everything he wears has grown up with him: plate edged in silver, pauldrons that
sweep up to a point, a white fur collar over a long mantle in the player's colour, a kite shield with the crown on it, and
a longer sword with the vigil's light still running down the middle of it.

  paragon_swordsman_walk     12 frames: a glide; his feet never touch the ground
  paragon_swordsman_attack   12 frames: a wide flat cut from far out on his right to past his left (t = HIT is the blow)
  paragon_swordsman_cast     12 frames: the sword goes straight up, holds, and comes down pointing where they're to go
  paragon_swordsman_death    18 frames: he sets the point of his sword in the ground, goes down on one knee behind it, and
                             his head sinks; the crown goes out and comes to pieces. He doesn't fall over
  paragon_swordsman_rise     54 frames, 256 px, 6 to a row, from the front only: up off one knee with the crown on, and
                             the sword lifted (paragon.gd)
  crown                      24 frames, 96 px, 6 to a row: the crown by itself, turning once round (vigil.gd)
and the Swordsman as he is, for the same moment:
  swordsman_kneel is in swordsman.py.

    python art/soft/render.py paragon_swordsman.py --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

NAME = "paragon_swordsman"
P.SPAN, P.LOOK = 3.9, 1.08                 # (unit_types.gd sprite_scale and walk_stride allow for it)
C.reset_scene()
m = P.Mats()
lit = C.material("vigil_light", (0.5, 0.66, 0.92), rough=0.3, emit=0.5)       # the crown, and what runs down the sword
lit_deep = C.material("vigil_deep", (0.3, 0.42, 0.66), metal=0.3, rough=0.3, emit=0.34)
trim = C.material("argent", (0.86, 0.9, 1.0), metal=0.3, rough=0.25, emit=0.12)
fur = C.material("ermine", (0.86, 0.84, 0.8), rough=0.95)
fur_dark = C.material("ermine_tip", (0.09, 0.08, 0.08), rough=0.95)
mail = C.material("mail", (0.2, 0.205, 0.225), metal=0.6, rough=0.6)
blade_mat = C.material("blade", (0.84, 0.87, 0.94), metal=0.45, rough=0.22)
plate_mat = C.material("plate", (0.5, 0.52, 0.59), metal=0.5, rough=0.34)
b = C.Builder("paragon_swordsman")
HIP_Z, KNEE_Z, WAIST = 0.90, 0.50, 1.0
body = b.pivot("body", (0.0, 0.0, 0.0))
torso = b.pivot("torso", (0.0, 0.0, WAIST), parent=body)  # everything above the belt turns on it


def thigh(y):
    s = 1 if y > 0 else -1
    b.cone(mail, (0.0, y * 0.9, 0.92), (0.0, y, 0.52), 0.105, verts=14, radius2=0.07, smooth=True)
    b.cone(plate_mat, (0.025, y * 1.0, 0.82), (0.025, y, 0.56), 0.1, verts=14, radius2=0.074, smooth=True)     # cuisse
    b.cone(trim, (0.025, y * 1.0, 0.835), (0.025, y * 1.0, 0.815), 0.102, verts=14, radius2=0.102)


def shin(y):
    s = 1 if y > 0 else -1
    b.blob(plate_mat, (0.03, y, 0.5), (0.085, 0.078, 0.085))                                      # knee cop, winged
    b.cone(plate_mat, (0.03, y + 0.05 * s, 0.5), (-0.01, y + 0.13 * s, 0.52), 0.055, verts=10, radius2=0.02, smooth=True)
    b.cone(plate_mat, (0.015, y, 0.45), (-0.005, y, 0.3), 0.07, verts=14, radius2=0.076, smooth=True)     # greave, with a calf to it
    b.cone(plate_mat, (-0.005, y, 0.3), (0.0, y, 0.1), 0.076, verts=14, radius2=0.05, smooth=True)
    b.blob(plate_mat, (0.0, y, 0.085), (0.062, 0.058, 0.06))
    for q in range(3):                                                                            # lames of the sabaton
        b.blob(plate_mat, (0.055 + 0.055 * q, y + 0.006 * q * s, 0.055 - 0.006 * q), (0.06, 0.056 - 0.006 * q, 0.05 - 0.007 * q))
    b.cone(plate_mat, (0.17, y + 0.012 * s, 0.035), (0.25, y + 0.02 * s, 0.02), 0.038, verts=10, smooth=True)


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
    b.blob(trim, (0.16, 0.0, 1.01), (0.02, 0.045, 0.04))
    # Gorget, and the sallet: a rounded skull sweeping to a tail, the visor drawn to a prow.
    b.cone(plate_mat, (0.0, 0.0, 1.38), (0.01, 0.0, 1.47), 0.115, verts=16, radius2=0.085, smooth=True)
    b.cone(trim, (0.0, 0.0, 1.385), (0.0, 0.0, 1.4), 0.119, verts=16, radius2=0.116)
    b.blob(plate_mat, (0.0, 0.0, 1.61), (0.138, 0.124, 0.142))
    b.cone(plate_mat, (-0.04, 0.0, 1.57), (-0.2, 0.0, 1.505), 0.118, verts=14, radius2=0.03, smooth=True)
    b.blob(m.black, (0.085, 0.0, 1.6), (0.07, 0.1, 0.024))                                      # the sight
    for s in (-1, 1):
        b.cone(plate_mat, (0.03, 0.066 * s, 1.545), (0.165, 0.006 * s, 1.535), 0.062, verts=12, radius2=0.022, smooth=True)
        b.cone(plate_mat, (0.05, 0.06 * s, 1.49), (0.15, 0.006 * s, 1.5), 0.05, verts=12, radius2=0.02, smooth=True)
        b.cone(plate_mat, (0.035, 0.085 * s, 1.635), (0.135, 0.02 * s, 1.632), 0.026, verts=10, radius2=0.016, smooth=True)  # the brow over it
        b.blob(trim, (0.01, 0.112 * s, 1.59), (0.022, 0.016, 0.022))
    b.blob(lit_deep, (0.128, 0.0, 1.6), (0.034, 0.078, 0.013))                                  # there's light behind the sight
    # Pauldrons: three plates one over another, edged in gold, the top one swept up to a point.
    for s in (P.L, P.R):
        for q, (y, z, rx, ry, rz) in enumerate(((0.315, 1.25, 0.115, 0.07, 0.085), (0.3, 1.335, 0.14, 0.095, 0.09), (0.255, 1.42, 0.155, 0.125, 0.095))):
            b.blob(plate_mat, (-0.005, y * s, z), (rx, ry, rz))
            edge = [Vector((rx * 1.0 * math.sin(a), (y + ry * 0.88 * math.cos(a)) * s, z - 0.03)) for a in (-1.5 + 0.375 * n for n in range(9))]
            P.strand(b, trim, edge, [0.013] * 9, tip=False)
        P.strand(b, plate_mat, [Vector((-0.01, 0.3 * s, 1.46)), Vector((-0.03, 0.375 * s, 1.545)), Vector((-0.06, 0.425 * s, 1.66))], [0.075, 0.05, 0.012])
        P.strand(b, trim, [Vector((0.05, 0.31 * s, 1.475)), Vector((0.01, 0.39 * s, 1.56)), Vector((-0.055, 0.432 * s, 1.675))], [0.014, 0.014, 0.01])
    for q in range(15):                                                                          # the fur, round his neck
        a = -2.45 + 4.9 * q / 14
        x, y = -0.045 - 0.125 * math.cos(a), 0.2 * math.sin(a)
        b.blob(fur, (x, y, 1.455 - 0.035 * abs(math.sin(a)) - 0.03 * (math.cos(a) < 0)), (0.07, 0.068, 0.058))
        if q % 2:
            b.cone(fur_dark, (x * 1.32 - 0.01, y * 1.17, 1.475), (x * 1.5 - 0.02, y * 1.26, 1.435), 0.017, verts=6)


def crown(at, k=1.0, turn=0.0, out=0.0, lean=0.0):
    """The crown: a band and eight points, every other one tall. out: 0 whole, 1 gone to sparks."""
    if out >= 1.0:
        return
    at = Vector(at)
    r = 0.15 * k

    def on(a, rr, z):
        x, y = rr * math.cos(a + turn), rr * math.sin(a + turn)
        return at + Vector((x + z * math.sin(lean), y, z * math.cos(lean) - x * math.sin(lean)))
    n = 32
    for q in range(n):
        if out > 0 and (q * 7 % n) / n < out * 1.15 - 0.1:
            continue
        a0, a1 = q * math.tau / n, (q + 1) * math.tau / n
        for z in (0.0, 0.055 * k):
            b.cone(lit, on(a0, r, z), on(a1, r, z), 0.017 * k, verts=8, radius2=0.017 * k)
        b.cone(lit_deep, on((a0 + a1) / 2, r * 0.985, 0.0), on((a0 + a1) / 2, r * 0.985, 0.055 * k), 0.018 * k, verts=8, radius2=0.018 * k)
    for q in range(8):
        a = q * math.tau / 8
        if out > 0 and (q * 5 % 8) / 8 < out * 1.3 - 0.05:
            continue
        up = (0.25 if q % 2 == 0 else 0.15) * k
        lift = out * 0.35 * (1 + q % 3) * 0.5
        b.cone(lit, on(a, r, 0.05 * k + lift), on(a, r * 1.17, up + lift), 0.041 * k * (1 - 0.6 * out), verts=8, radius2=0.005, smooth=True)
        b.blob(lit, on(a, r * 1.175, up + lift), (0.021 * k,) * 3)
        b.blob(m.paint, on(a, r * 1.03, 0.03 * k), (0.02 * k,) * 3)


def crowned(out=0.0):
    with b.rebuild("crown"), b.under(torso):
        crown((-0.005, 0.0, 1.69), 1.0, 0.0, out, -0.08)


def cloth(phase=0.0, wind=0.0, sway=0.0, flat=0.0, lift=0.0):
    """His mantle and tabard (lift: how far down he's knelt, so the mantle lies on the ground): wind (0..1) carries them back, sway throws them to his left, phase runs
    the folds along them; flat lets them fall out round him (lying down)."""
    w = phase * math.tau
    with b.rebuild("cloth"):
        with b.under(torso):
            n, rows = 17, 9
            for k in range(n):                                       # the cape, pinned at the shoulders
                y = (k / (n - 1) - 0.5) * 2.0
                pts = []
                for r in range(rows + 1):
                    f = r / rows
                    rip = math.sin(f * 6.0 - w + y * 1.4) * (0.018 + 0.075 * wind) * f
                    out = 0.13 + 0.06 * (1 - y * y) + (0.2 + 0.46 * wind) * f ** 1.4 + (0.026 if k % 2 else -0.012) * f + rip
                    pts.append(Vector((-out + 0.1 * flat * f, y * (0.24 + (0.17 + 0.14 * flat) * f) + sway * f * f, max(1.43 - (1.3 - 0.26 * wind) * f, 0.05 - lift))))
                P.strand(b, m.team, pts, [0.036 + 0.0019 * r for r in range(rows + 1)], tip=False)
                b.cone(trim, pts[-1], pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.05, 0.053, verts=8, radius2=0.05)
            for s in (-1, 1):
                b.blob(trim, (0.085, 0.14 * s, 1.405), (0.034, 0.036, 0.034))
        with b.under(body):                                          # the tabard, front and back
            for fb in (1, -1):
                for k in range(5):
                    y = (k - 2) * 0.05
                    swing = (0.05 * math.sin(w + (0 if fb > 0 else 2)) - 0.12 * wind) * 1.0
                    long = 0.56 + 0.05 * (1 - abs(k - 2) / 2) - 0.2 * lift
                    P.strand(b, m.team, [Vector((0.155 * fb, y, 1.0)), Vector((0.195 * fb + swing * 0.4, y * 1.15 + sway * 0.2, 0.8)), Vector((0.205 * fb + swing, y * 1.35 + sway * 0.6, 1.0 - long))], [0.036, 0.04, 0.036], tip=False)
                    b.cone(trim, (0.205 * fb + swing, y * 1.35 + sway * 0.6, 1.012 - long), (0.205 * fb + swing * 1.05, y * 1.38 + sway * 0.63, 0.965 - long), 0.038, verts=8, radius2=0.036)
            for s in (-1, 1):                                        # tassets over the hips
                for q in range(2):
                    b.cone(plate_mat, (0.05 - 0.1 * q, 0.15 * s, 0.98), (0.06 - 0.12 * q, 0.205 * s, 0.79), 0.06, verts=10, radius2=0.066, smooth=True)
        with b.under(torso):
            for k in range(5):                                       # its bib, over the breastplate
                y = (k - 2) * 0.05
                P.strand(b, m.team, [Vector((0.115, y * 1.1, 1.38)), Vector((0.172 - 0.05 * abs(y) * 4, y * 1.1, 1.24)), Vector((0.158 - 0.03 * abs(y) * 4, y, 1.02))], [0.026, 0.034, 0.03], tip=False)
            P.strand(b, trim, [Vector((0.2, 0.0, 1.31)), Vector((0.21, 0.0, 1.17))], [0.017, 0.012], tip=False)     # a sword on it, in gold
            P.strand(b, trim, [Vector((0.195, -0.045, 1.275)), Vector((0.21, 0.0, 1.275)), Vector((0.195, 0.045, 1.275))], [0.013] * 3, tip=False)


SHIELD_AT, SHIELD_TURN = Vector((0.36, 0.33, 1.12)), 0.35


def shield(at, turn, tip=0.0):
    """The shield on his left arm, facing `turn` to his left of straight ahead: a curved board, rimmed."""
    n = Vector((math.cos(turn), math.sin(turn), 0.0))
    side = Vector((-math.sin(turn), math.cos(turn), 0.0))
    up = (Vector((0, 0, 1)) - n * tip).normalized()
    hw, top, low = 0.285, 0.34, -0.55
    cols, rows = 6, 8

    def width(v):                                        # how wide it is at height v
        f = max(0.0, (top - 0.24 - v) / (top - 0.24 - low))
        return hw * max(1.0 - f ** 2.1, 0.0)

    def on(u, v, lift=0.0):
        x = u * width(v)
        crown = 0.035 * (1 - u * u) if v == top else 0.0
        return at + side * x + up * (v + crown) + n * (lift - 1.9 * x * x - 0.12 * v * v)
    heights = [top + (low - top) * r / rows for r in range(rows + 1)]
    verts = [on(-1 + 2 * c / cols, v) for v in heights for c in range(cols + 1)]
    faces = [[r * (cols + 1) + c, r * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c + 1, (r + 1) * (cols + 1) + c] for r in range(rows) for c in range(cols)]
    P.sheet(b, m.paint, verts, faces)
    P.sheet(b, m.leather, [q - n * 0.022 for q in verts], faces)
    rim = [on(-1 + 2 * c / cols, top) for c in range(cols + 1)] + [on(1, v) for v in heights[1:]] + [on(1 - 2 * c / cols, low) for c in range(1, cols + 1)] + [on(-1, v) for v in heights[::-1][1:]]
    P.strand(b, trim, [q - n * 0.008 for q in rim], [0.02] * len(rim), tip=False)
    P.strand(b, plate_mat, [on(-0.8, top - 0.05, 0.004), on(0.8, top - 0.05, 0.004), on(0.78, -0.12, 0.004), on(0, low * 0.8, 0.004), on(-0.78, -0.12, 0.004), on(-0.8, top - 0.05, 0.004)], [0.011] * 6, tip=False)
    P.strand(b, lit_deep, [on(-0.5, 0.0, 0.016), on(0, -0.02, 0.022), on(0.5, 0.0, 0.016)], [0.026] * 3, tip=False)      # the crown on it
    for u, v in ((-0.56, 0.15), (-0.27, 0.11), (0.0, 0.2), (0.27, 0.11), (0.56, 0.15)):
        b.cone(lit_deep, on(u * 0.86, 0.0, 0.018), on(u, v, 0.022), 0.034, verts=8, radius2=0.008, smooth=True)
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
READY_HAND, READY_DIR = Vector((0.34, -0.30, 1.10)), Vector((0.55, -0.05, 0.83))


def sword(hand, blade, glow=0.92):
    blade = Vector(blade).normalized()
    side = blade.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else Vector((0, 1, 0))
    flat = side.cross(blade).normalized()
    b.blob(trim, hand - blade * 0.14, (0.042, 0.042, 0.042))             # pommel
    b.rod(m.dark_leather, hand - blade * 0.12, hand + blade * 0.05, 0.023)  # grip
    guard = hand + blade * 0.07
    P.strand(b, trim, [guard + side * 0.2 + blade * 0.05, guard + side * 0.08, guard - side * 0.08, guard - side * 0.2 + blade * 0.05], [0.024, 0.028, 0.028, 0.024], tip=False)
    root, neck, point = hand + blade * 0.08, hand + blade * 1.02, hand + blade * 1.22
    for f in (-1, 1):                                                      # broad, with a ridge to catch the light
        P.sheet(b, blade_mat, [root + side * 0.062, neck + side * 0.046, point, neck - side * 0.046, root - side * 0.062, root + flat * 0.02 * f, neck + flat * 0.016 * f],
                [[0, 1, 6, 5], [1, 2, 6], [2, 3, 6], [3, 4, 5, 6]])
    for s in (-1, 1):
        b.cone(blade_mat, root + side * 0.058 * s, neck + side * 0.043 * s, 0.008, verts=6, radius2=0.007)
        b.cone(lit, root + flat * 0.022 * s, root.lerp(neck, glow) + flat * 0.012 * s, 0.017, verts=8, radius2=0.006)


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


def afloat(t=0.0, sweep=0.0, step=0.0):
    """His feet are off the ground (how far is up to the game). sweep: his legs trail behind him; step: one's thrown forward."""
    P.stand(body, hips, knees)
    torso.rotation_euler = (0, 0, 0)
    sway = 0.05 * math.sin(t * math.tau)
    hips[P.L].rotation_euler = (0.04, -0.3 + 0.62 * sweep - 0.42 * step + sway, 0)
    knees[P.L].rotation_euler = (0, 0.62 + 0.1 * sweep + 0.1 * step, 0)
    hips[P.R].rotation_euler = (-0.03, 0.1 + 0.5 * sweep + 0.3 * step - sway, 0)
    knees[P.R].rotation_euler = (0, 0.34 + 0.12 * sweep + 0.2 * step, 0)
    body.location = (0, 0, 0)


def stance(step=0.0):
    """One foot forward, knees soft; step (0..1) lunges onto it."""
    P.stand(body, hips, knees)
    torso.rotation_euler = (0, 0, 0)
    hips[P.L].rotation_euler = (0.05, -0.22 - 0.34 * step, 0)
    knees[P.L].rotation_euler = (0, 0.2 + 0.3 * step, 0)
    hips[P.R].rotation_euler = (-0.05, 0.12 + 0.30 * step, 0)
    knees[P.R].rotation_euler = (0, 0.14, 0)
    body.location = (0, 0, -0.012 - 0.055 * step)


# Attack keyframes: (t, sword hand, blade direction, body turn, forward lean).
HIT = 5 / 12
ATTACK = [
    (0.00, READY_HAND, READY_DIR, 0.0, 0.0),
    (0.25, Vector((-0.2, -0.5, 1.42)), Vector((-0.85, -0.5, 0.3)), -0.75, -0.08),      # right back, the whole of him turned away
    (1 / 3, Vector((0.2, -0.58, 1.28)), Vector((0.1, -1.0, 0.05)), -0.3, 0.05),
    (HIT, Vector((0.6, -0.08, 1.12)), Vector((1.0, 0.1, -0.06)), 0.35, 0.16),          # level, across everyone in front of him
    (0.50, Vector((0.44, 0.24, 1.06)), Vector((0.35, 0.95, -0.05)), 0.7, 0.14),
    (0.60, Vector((0.24, 0.32, 1.05)), Vector((-0.35, 0.95, 0.0)), 0.85, 0.11),
    (0.80, Vector((0.30, -0.16, 1.0)), Vector((0.85, -0.05, 0.3)), 0.25, 0.03),
    (1.00, READY_HAND, READY_DIR, 0.0, 0.0),
]
STEP = [(0.0, 0.0, 0.0, 0.05, 0.0), (0.25, -0.45, -0.2, 0.15, 0.0), (1 / 3, 0.4, -0.26, 0.4, 0.25), (HIT, 1.0, -0.14, 0.85, 1.0), (0.5, 1.0, 0.2, 0.65, 1.0),
        (0.6, 0.9, 0.3, 0.4, 0.8), (0.8, 0.4, 0.12, 0.15, 0.35), (1.0, 0.0, 0.0, 0.05, 0.0)]


def attack_pose(t):
    hand, blade, turn, lean = P.keyframes(ATTACK, t)
    step, sway, wind, tuck = P.keyframes(STEP, t)
    afloat(0.0, 0.0, step)
    body.rotation_euler = (0, lean * 0.4, turn * 0.3)
    torso.rotation_euler = (0.05 * turn, lean * 0.9, turn * 0.7)
    cloth(0.1 + t, 0.2 + wind, sway)
    crowned()
    shield_arm(SHIELD_AT + Vector((-0.14 * tuck, 0.1 * tuck, -0.03 * tuck)), SHIELD_TURN + 0.6 * tuck, 0.1 * tuck)
    sword_arm(hand, blade)


def walk_pose(t):
    """He doesn't walk. He leans, and goes: his legs trailing, the mantle streaming, his sword low and behind him."""
    w = t * math.tau
    afloat(t, 0.85)
    body.rotation_euler = (0.025 * math.sin(w), 0.2, 0)
    body.location = (0, 0, 0.018 * math.sin(w))
    torso.rotation_euler = (0.02 * math.sin(w + 1), 0.05, -0.12)
    cloth(t, 0.72, 0.05 * math.sin(w))
    crowned()
    shield_arm(SHIELD_AT + Vector((-0.06, 0.02, -0.03 + 0.012 * math.sin(w))), SHIELD_TURN + 0.25)
    sword_arm(Vector((-0.08, -0.46, 0.98 + 0.015 * math.sin(w + 0.6))), Vector((-0.78, -0.34, -0.24 + 0.05 * math.sin(w))))


def cast_pose(t):
    """Follow me."""
    hand, blade, turn, lean, step, wind = P.keyframes([
        (0.0, READY_HAND, READY_DIR, 0.0, 0.0, 0.0, 0.2),
        (0.22, Vector((0.12, -0.3, 1.62)), Vector((0.12, -0.1, 1.0)), -0.15, -0.05, 0.0, 0.4),
        (0.34, Vector((0.06, -0.2, 1.86)), Vector((0.0, 0.0, 1.0)), -0.1, -0.1, 0.0, 0.6),          # up, and the light with it
        (0.6, Vector((0.06, -0.2, 1.88)), Vector((-0.02, 0.0, 1.0)), -0.1, -0.1, 0.0, 0.5),
        (0.74, Vector((0.55, -0.2, 1.34)), Vector((1.0, 0.0, 0.12)), 0.3, 0.14, 1.0, 0.85),         # and that way
        (0.88, Vector((0.55, -0.2, 1.3)), Vector((1.0, 0.0, 0.05)), 0.3, 0.13, 1.0, 0.6),
        (1.0, READY_HAND, READY_DIR, 0.0, 0.0, 0.1, 0.2)], t)
    afloat(t, 0.0, step)
    body.rotation_euler = (0, lean * 0.4, turn * 0.3)
    torso.rotation_euler = (0, lean * 0.8, turn * 0.7)
    cloth(0.2 + t, wind, 0.05)
    crowned()
    shield_arm(SHIELD_AT + Vector((-0.05, 0.1, -0.05)), SHIELD_TURN + 0.5, 0.05)
    sword_arm(hand, blade)


def kneel(k, bow, breath=0.0):
    P.genuflect(body, torso, hips, knees, k, bow, breath)


def planted(k, bow):
    return P.planted(WAIST, k, bow)


def death_pose(t):
    k, bow, out, hold, sag = P.keyframes([
        (0.0, 0.0, -0.25, 0.0, 0.0, 0.0), (0.1, 0.05, 0.1, 0.0, 0.35, 0.0), (0.26, 0.3, 0.3, 0.0, 1.0, 0.0), (0.44, 1.0, 0.45, 0.0, 1.0, 0.0), (0.52, 0.95, 0.4, 0.05, 1.0, 0.0),
        (0.7, 1.0, 0.75, 0.45, 1.0, 0.5), (0.88, 1.0, 1.0, 1.0, 1.0, 1.0), (1.0, 1.0, 1.05, 1.1, 1.0, 1.0)], t)
    kneel(k, bow)
    cloth(0.1 + 0.5 * t, 0.1 * (1 - k), 0.0, 0.0, 0.43 * k)
    crowned(out)
    shield_arm(SHIELD_AT.lerp(Vector((0.18, 0.43, 0.98)), hold), SHIELD_TURN + 0.75 * hold, -0.1 * sag)
    hand, blade = planted(k, bow)
    sword_arm(READY_HAND.lerp(hand, hold), Vector(READY_DIR).lerp(blade, hold) if hold < 1 else blade)


def rise_pose(t):
    """Up off his knee; then the sword, to the sky; and down to guard."""
    k, bow, hold, up, wind = P.keyframes([
        (0.0, 1.0, 1.0, 1.0, 0.0, 0.0), (0.16, 1.0, 0.95, 1.0, 0.0, 0.05), (0.3, 1.0, 0.2, 1.0, 0.0, 0.2), (0.38, 0.95, 0.05, 1.0, 0.0, 0.3), (0.56, 0.0, -0.1, 1.0, 0.0, 0.5),
        (0.66, 0.0, -0.2, 0.0, 0.6, 0.55), (0.74, 0.0, -0.3, 0.0, 1.0, 0.6), (0.87, 0.0, -0.28, 0.0, 1.0, 0.35), (1.0, 0.0, 0.0, 0.0, 0.0, 0.2)], t)
    if k <= 0:
        off = min(max((t - 0.58) / 0.2, 0.0), 1.0)                             # and his feet come off the stone
        afloat(0.0, 0.0, 0.0)
        for joint, stood in ((hips[P.L], (0.05, -0.22, 0)), (knees[P.L], (0, 0.2, 0)), (hips[P.R], (-0.05, 0.12, 0)), (knees[P.R], (0, 0.14, 0))):
            now = joint.rotation_euler
            joint.rotation_euler = tuple(p + (q - p) * off for p, q in zip(stood, (now[0], now[1], now[2])))
        torso.rotation_euler = (0, 0.3 * bow, 0)
    else:
        kneel(k, bow, math.sin(t * 40))
    cloth(0.1 + 1.3 * t, wind, 0.04 * math.sin(t * 9), 0.0, 0.43 * k)
    crowned()
    shield_arm(SHIELD_AT.lerp(Vector((0.18, 0.43, 0.98)), max(k, 0)), SHIELD_TURN + 0.75 * max(k, 0) + 0.4 * up)
    hand, blade = planted(max(k, 0), bow)
    high, sky = Vector((0.1, -0.27, 1.84)), Vector((0.04, -0.06, 1.0))
    free, way = READY_HAND.lerp(high, up), Vector(READY_DIR).lerp(sky, up)
    sword_arm(free.lerp(hand, hold), way.lerp(blade, hold) if hold < 1 else blade)


def crown_alone(t):
    for part in ("cloth", "shield", "sword", "crown"):
        with b.rebuild(part):
            pass
    with b.rebuild("crown"):
        crown((0.0, 0.0, 0.0), 1.0, t * math.tau * 23 / 24)
    b.parts = [q for q in b.parts if any(q is o for o in b._groups["crown"])]


UNITS = os.path.join(P.ROOT, "assets", "units")
print("WALK_STRIDE", P.walk_stride(HIP_Z))
attack_pose(0.0)
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 12, walk_pose)
P.render_anim(b, NAME + "_attack", 12, attack_pose)
P.render_anim(b, NAME + "_cast", 12, cast_pose)
P.render_anim(b, NAME + "_death", 18, death_pose)
if hasattr(C, "shoot_sheet"):
    stance()
    C.shoot_sheet(b, NAME + "_rise", 54, rise_pose, 256, 6, 3.9, 1.08, 4, UNITS)
    C.shoot_sheet(b, "crown", 24, crown_alone, 96, 6, 0.62, 0.1, 4, UNITS)
print("DONE")
