"""Dryad: a birch that got up and walked. Tall and slight, pale as moonlight, dark flecks in her bark and a
thread of teal light under it; a crown of bare branches with leaves at the tips; a mane and a long trailing
gown of leaves in the team colour over an underskirt of fresh green. She carries a spear she grew herself,
and grows another when she's thrown it.

Renders the standing sprite plus four animations:
  dryad_walk    8 frames: she hardly seems to step; the gown follows her
  dryad_attack  9 frames: drawn back over her shoulder (1, 2), a step into it (3), and hurled with all of her
                behind it (4: it leaves her hand); then a twist of vine in her palm becomes the next (6 to 8)
  dryad_cast    8 frames: Entangle. She sweeps both arms up, then drives them down, roots bursting up round
                her feet as the spell is released (t = 0.6).
  dryad_death   10 frames

With --upgraded (the Hollow's Briarthorn) red briar roses bloom in her crown and mane, and her spear is
wound with red briar; the sheets are named dryad_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/dryad.py [-- --upgraded]
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "dryad_up" if UPGRADED else "dryad"
C.reset_scene()
m = F.Mats()
birch = C.material("birch", (0.62, 0.58, 0.5), rough=0.7)
birch_shade = C.material("birch_shade", (0.34, 0.3, 0.25), rough=0.8)
fleck = C.material("birch_fleck", (0.05, 0.04, 0.035), rough=0.9)
twig = C.material("birch_twig", (0.24, 0.17, 0.12), rough=0.85)
fresh = [C.material("fresh_leaf_%d" % k, c, rough=0.7) for k, c in enumerate(((0.06, 0.2, 0.03), (0.13, 0.34, 0.05), (0.3, 0.52, 0.1)))]
team = [C.material("team_leaf_%d" % k, (v, v, v), rough=0.7, team=True) for k, v in enumerate((0.16, 0.36, 0.78))]
spear_wood = C.material("spear_wood", (0.6, 0.5, 0.33), rough=0.6)
b = C.Builder("dryad")
HIP_Z, KNEE_Z = 0.9, 0.5
body = b.pivot("body", (0.0, 0.0, 0.0))


def thigh(y):
    b.cone(birch, (0.0, y, HIP_Z), (0.0, y, KNEE_Z), 0.07, verts=12, radius2=0.05, smooth=True)


def shin(y):
    b.blob(birch, (0.0, y, KNEE_Z), (0.052,) * 3)
    b.cone(birch, (0.0, y, KNEE_Z), (0.0, y, 0.08), 0.05, verts=12, radius2=0.036, smooth=True)
    b.blob(birch_shade, (0.03, y, 0.05), (0.075, 0.045, 0.045))
    for k in (-1, 0, 1):                                                       # toes like roots
        P.strand(b, birch_shade, [Vector((0.06, y + 0.015 * k, 0.045)), Vector((0.13, y + 0.035 * k, 0.03)), Vector((0.21, y + 0.055 * k, 0.005))], [0.02, 0.014])


hips, knees = P.leg_rig(b, body, 0.075, HIP_Z, KNEE_Z, thigh, shin)

with b.under(body):
    b.cone(birch, (0.0, 0.0, 0.86), (0.0, 0.0, 1.06), 0.12, verts=16, radius2=0.08, smooth=True)
    b.cone(birch, (0.0, 0.0, 1.06), (0.015, 0.0, 1.3), 0.08, verts=16, radius2=0.13, smooth=True)
    b.blob(birch, (0.0, 0.0, 1.32), (0.1, 0.155, 0.085))
    b.cone(birch, (0.0, 0.0, 1.36), (0.01, 0.0, 1.52), 0.045, verts=10, radius2=0.035, smooth=True)
    b.blob(birch, (0.03, 0.0, 1.61), (0.082, 0.072, 0.1))
    b.cone(birch, (0.05, 0.0, 1.57), (0.075, 0.0, 1.52), 0.05, verts=10, radius2=0.022, smooth=True)
    for s in (-1, 1):
        b.blob(m.glow, (0.1, 0.032 * s, 1.62), (0.018, 0.018, 0.012))
        b.blob(birch, (0.0, 0.155 * s, 1.34), (0.056, 0.052, 0.05))
        b.rod(m.glow, (0.1, 0.03 * s, 1.08), (0.125, 0.07 * s, 1.28), 0.009, verts=5)
    for x, y, z in ((0.075, -0.06, 0.98), (0.05, 0.075, 1.1), (0.11, 0.05, 1.33), (0.03, -0.13, 1.33)):
        b.blob(fleck, (x, y, z), (0.025, 0.035, 0.01))
    # A bodice of leaves, lapping upward.
    for k in range(9):
        a = (k - 4) * 0.42
        F.blade(b, team[1 + k % 2], (0.09 * math.cos(a), 0.105 * math.sin(a), 1.12), (0.25 * math.cos(a), 0.3 * math.sin(a), 1.0), 0.2, 0.05, (math.cos(a), math.sin(a), 0.0))
    # The crown: bare branches, forking, a leaf or two still on each.
    for s in (-1, 1):
        main = [Vector((-0.01, 0.05 * s, 1.68)), Vector((-0.04, 0.12 * s, 1.8)), Vector((-0.02, 0.2 * s, 1.9)), Vector((-0.06, 0.24 * s, 2.03))]
        P.strand(b, twig, main, [0.026, 0.021, 0.016])
        for at, end in ((main[1], (0.07, 0.15 * s, 1.93)), (main[2], (0.05, 0.3 * s, 1.98)), (main[1], (-0.15, 0.17 * s, 1.92))):
            P.strand(b, twig, [at, at.lerp(Vector(end), 0.5) + Vector((0, 0, 0.012)), Vector(end)], [0.016, 0.012])
            F.blade(b, team[2], end, Vector(end) - Vector((0, 0, 1.75)), 0.13, 0.042, (0.3, 0, 1))
        F.blade(b, team[1], main[3], (-0.3, 0.2 * s, 0.8), 0.14, 0.045, (0.3, 0, 1))
    if UPGRADED:                                                              # briar roses
        for q, r in (((0.05, 0.09, 1.72), 0.05), ((0.04, -0.1, 1.71), 0.045), ((-0.03, 0.2, 1.9), 0.04), ((-0.13, -0.09, 1.62), 0.05), ((-0.02, -0.21, 1.9), 0.035)):
            for k in range(5):
                a = k * math.tau / 5
                F.blade(b, m.rose, q, (math.cos(a), math.sin(a), 0.5), r * 1.5, r * 0.62, (0, 0, 1))
            b.blob(m.amber, Vector(q) + Vector((0, 0, 0.012)), (r * 0.25,) * 3)


def foliage(phase=0.0, wind=0.0, sway=0.0, lift=0.0):
    """Her mane and gown: wind (0..1) trails them behind her, sway swings them to her left, lift floats them
    up (the spell), phase runs a ripple down them."""
    w = phase * math.tau
    rng = random.Random(3)
    with b.rebuild("mane"), b.under(body):
        b.blob(team[0], (-0.02, 0.0, 1.635), (0.088, 0.092, 0.095))
        for row in range(6):                                                 # a mane of leaves, to the small of her back
            f = row / 5
            n = 7 if row < 4 else 5
            for k in range(n):
                y = (k - (n - 1) / 2) / ((n - 1) / 2)
                rip = 0.035 * math.sin(w - f * 4 + y) * (0.3 + wind) * f
                at = Vector((0.0 - 0.115 * math.sqrt(max(1 - 0.75 * y * y, 0)) - (0.05 + 0.3 * wind + 0.12 * lift) * f, y * (0.1 + 0.055 * f) + sway * f + rip, 1.7 - (0.62 - 0.22 * wind - 0.25 * lift) * f))
                way = Vector((-0.45 - 0.9 * wind, y * 0.35 + rip * 3, -1.0 + 0.75 * wind + 0.6 * lift))
                F.blade(b, team[min(2, rng.randrange(1, 4))] if row else team[2], at, way, 0.24 + 0.03 * (row % 2), 0.066, (-1, y * 0.5, 0.7))
        for s in (-1, 1):                                                    # and over her shoulders
            for k in range(3):
                F.blade(b, team[1 + k % 2], (0.05 + 0.02 * k, 0.092 * s, 1.63 - 0.1 * k), (0.15, 0.2 * s, -1), 0.2, 0.05, (0.5, s, 0.4))
    with b.rebuild("gown"), b.under(body):
        for layer, (z0, long, spread_, n, mats) in enumerate(((0.93, 0.42, 0.62, 15, fresh), (0.98, 0.3, 0.42, 13, team))):
            for ring in range(3 if layer == 0 else 2):
                for k in range(n):
                    a = (k + 0.5 * (ring % 2)) / n * math.tau
                    c, s = math.cos(a), math.sin(a)
                    back = max(-c, 0.0)                                      # longer behind: a train
                    f = ring * (0.26 + 0.1 * back)
                    r = 0.115 + (0.17 + 0.15 * back) * f + 0.03 * layer
                    rip = 0.05 * math.sin(w + a * 2 - ring) * (0.3 + wind + lift) * f
                    at = Vector((c * (r + rip) - 0.25 * wind * f, s * (r + rip) + sway * f, z0 - f * (0.72 - 0.35 * lift)))
                    way = Vector((c * (0.32 + 0.5 * back + 0.6 * lift) - 0.6 * wind * (0.4 + f), s * (0.32 + 0.6 * lift) + sway, -1.0 + 0.55 * lift + 0.15 * back))
                    F.blade(b, mats[(k + ring) % 3], at, way, long * (1.0 + 0.35 * back) * (1.0 if k % 2 else 0.88), 0.085, (c, s, 0.5))


L_SHOULDER, R_SHOULDER = Vector((0.0, 0.17, 1.34)), Vector((0.0, -0.17, 1.34))
ARM = 0.27


def spear(grip, direction, grow=1.0):
    """The thorn spear held at `grip`, pointing along `direction` (shaft 1.4 long). grow < 1 is
    a new spear still growing out of her hand, the vine it's made of not yet drawn straight."""
    d = Vector(direction).normalized()
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else Vector((0, 1, 0))
    up = d.cross(side).normalized()
    length = 1.4 * grow
    tail, head = grip - d * 0.5 * grow, grip + d * (length - 0.5 * grow)
    curl = 0.09 * (1.0 - grow)
    n = 8
    pts = [tail.lerp(head, k / n) + (side * math.sin(k * 1.9) + up * math.cos(k * 1.9)) * curl for k in range(n + 1)]
    P.strand(b, spear_wood, pts, [0.019] * (n + 1), tip=False)
    P.strand(b, m.leaf if not UPGRADED else m.rose, [tail.lerp(head, k / 14) + (side * math.cos(k * 1.3) + up * math.sin(k * 1.3)) * 0.026 for k in range(15)], [0.009] * 15, tip=False)
    b.cone(m.glow if not UPGRADED else m.blood, head, head + d * 0.24 * grow, 0.045 * grow, verts=6)     # a long thorn, and barbs behind it
    for s in (-1, 1):
        b.cone(m.glow_dim if not UPGRADED else m.rose, head + d * 0.03, head - d * 0.09 * grow + side * s * 0.075 * grow, 0.022 * grow, verts=5)
        F.blade(b, team[2], head - d * 0.08, -d * 0.7 + side * s, 0.13 * grow, 0.036, up)


def arms(l_hand, r_hand, spear_dir=None, grow=1.0, glow_hands=0.0):
    with b.rebuild("arms"), b.under(body):
        for s, sh, hand, pole in ((P.L, L_SHOULDER, l_hand, (0.0, 1.0, -0.5)), (P.R, R_SHOULDER, r_hand, (-0.4, -1.0, -0.3))):
            hand = Vector(hand)
            elbow = P.ik(sh, hand, ARM, ARM, pole)
            b.cone(birch, sh, elbow, 0.043, verts=10, radius2=0.033, smooth=True)
            b.blob(birch, elbow, (0.034,) * 3)
            b.cone(birch, elbow, hand, 0.034, verts=10, radius2=0.024, smooth=True)
            b.blob(birch, hand, (0.032,) * 3)
            b.blob(fleck, sh.lerp(elbow, 0.55), (0.036, 0.036, 0.012))
            b.rod(m.glow, elbow.lerp(hand, 0.15) + Vector((0.012, 0, 0.026)), elbow.lerp(hand, 0.8) + Vector((0.008, 0, 0.02)), 0.008, verts=5)
            d = (hand - elbow).normalized()
            for k in range(2):                                               # leaves at her wrists
                F.blade(b, team[1 + k], elbow.lerp(hand, 0.62), -d * 0.6 + Vector((0, (k - 0.5) * 1.6, -0.5)), 0.14, 0.042, (0, 0, 1))
            if glow_hands > 0.0:
                b.blob(m.glow, hand, (0.07 * glow_hands,) * 3)
        if spear_dir is not None and grow > 0.0:
            spear(Vector(r_hand), spear_dir, grow)


REST_L = Vector((0.16, 0.27, 1.02))
REST_R = Vector((0.22, -0.25, 1.05))
UPRIGHT = Vector((0.16, 0.0, 1.0))


def stand_pose():
    P.stand(body, hips, knees)
    hips[P.L].rotation_euler = (0, -0.1, 0)
    hips[P.R].rotation_euler = (0, 0.08, 0)
    knees[P.R].rotation_euler = (0, 0.12, 0)
    foliage(0.1, 0.04)
    arms(REST_L, REST_R, UPRIGHT)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    sw = math.sin(a)
    body.rotation_euler = (0.02 * math.cos(a), 0.09, 0.09 * sw)
    foliage(t, 0.4, -0.03 * sw)
    arms(REST_L + Vector((0.14 * sw, 0.03, 0.03)), REST_R + Vector((-0.04 * sw, 0, 0.012 * math.cos(2 * a))), UPRIGHT + Vector((0.12, 0, 0)))


THROW = [   # spear hand, how far the spear points up, off hand, lean, turn, step, wind, grown
    (REST_R, None, REST_L, 0.0, 0.0, 0.0, 0.04, 1.0),
    (Vector((-0.04, -0.3, 1.42)), 0.35, Vector((0.32, 0.18, 1.3)), -0.08, -0.35, 0.1, 0.05, 1.0),
    (Vector((-0.3, -0.27, 1.5)), 0.24, Vector((0.44, 0.1, 1.42)), -0.2, -0.65, 0.2, 0.0, 1.0),      # all the way back
    (Vector((0.02, -0.3, 1.62)), 0.1, Vector((0.36, 0.2, 1.3)), 0.05, -0.1, 0.75, 0.2, 1.0),
    (Vector((0.5, -0.06, 1.36)), None, Vector((0.05, 0.36, 1.1)), 0.36, 0.55, 1.0, 0.75, 0.0),       # gone
    (Vector((0.4, 0.08, 1.05)), None, Vector((-0.1, 0.34, 1.12)), 0.32, 0.65, 0.9, 0.55, 0.0),
    (Vector((0.38, -0.12, 1.02)), 0.6, Vector((0.04, 0.32, 1.05)), 0.16, 0.3, 0.55, 0.2, 0.25),      # the next one stirring
    (Vector((0.32, -0.2, 1.05)), 1.4, Vector((0.1, 0.3, 1.03)), 0.07, 0.12, 0.25, 0.06, 0.6),
    (Vector((0.25, -0.24, 1.05)), 3.5, REST_L, 0.02, 0.03, 0.08, 0.04, 0.9)]


def attack_pose(t):
    k = int(round(t * len(THROW)))
    hand, up, off, lean, turn, step, wind, grow = THROW[k]
    P.stand(body, hips, knees)
    hips[P.L].rotation_euler = (0, -0.1 - 0.5 * step, 0)
    knees[P.L].rotation_euler = (0, 0.42 * step, 0)
    hips[P.R].rotation_euler = (0, 0.08 + 0.42 * step, 0)
    body.location = (0, 0, -0.05 * step)
    body.rotation_euler = (0, lean, turn)
    foliage(0.1 + 0.12 * k, wind, -0.10 * turn)
    way = UPRIGHT if up is None else Vector((1.0, 0.0, up))
    way = Vector((way.x * math.cos(-turn), way.x * math.sin(-turn), way.z))      # it points where it's going, however she's turned
    arms(off, hand, way, grow)


def cast_pose(t):
    """Entangle: both arms sweep up glowing, then drive down; roots burst at her feet."""
    P.stand(body, hips, knees)
    up, glow, roots = P.keyframes([
        (0.0, 0.0, 0.0, 0.0),
        (0.4, 1.0, 1.0, 0.0),
        (0.6, -0.6, 1.4, 1.0),
        (0.85, -0.4, 0.6, 0.7),
        (1.0, 0.0, 0.0, 0.0),
    ], t)
    u, d = max(up, 0.0), max(-up, 0.0)
    hi_l, hi_r = Vector((0.2, 0.3, 2.0)), Vector((0.2, -0.3, 2.0))
    lo_l, lo_r = Vector((0.45, 0.25, 0.7)), Vector((0.45, -0.25, 0.7))
    l = REST_L.lerp(hi_l, u).lerp(lo_l, d)
    r = REST_R.lerp(hi_r, u).lerp(lo_r, d)
    body.rotation_euler = (0, 0.25 * d - 0.1 * u, 0)
    knees[P.L].rotation_euler = (0, 0.3 * d, 0)
    knees[P.R].rotation_euler = (0, 0.3 * d, 0)
    foliage(t * 1.5, 0.1 * d, 0.0, 0.9 * u + 0.35 * d)
    arms(l, r, None, 0.0, glow_hands=glow)
    with b.rebuild("roots"):
        if roots > 0.0:
            for k in range(7):
                a = k / 7 * math.tau + 0.3
                base = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, -0.05))
                tip = base + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0.45 * roots))
                P.strand(b, twig, F.curve(base, tip, (math.cos(a + 1) * 0.12, math.sin(a + 1) * 0.12, 0), n=4), [0.055, 0.045, 0.033, 0.02])
                b.blob(m.glow, tip, (0.025,) * 3)


petal_mats = ([C.material("bed_rose", (0.62, 0.02, 0.05), rough=0.6), C.material("bed_rose_deep", (0.32, 0.005, 0.03), rough=0.6), m.team] if UPGRADED else
              [C.material("bed_white", (0.88, 0.86, 0.78), rough=0.6), C.material("bed_pink", (0.85, 0.32, 0.5), rough=0.6), m.team, m.team])
bed_green = [C.material("bed_green_%d" % k, c, rough=0.85) for k, c in enumerate(((0.03, 0.09, 0.02), (0.06, 0.17, 0.03), (0.12, 0.28, 0.05)))]
heart = C.material("bed_heart", (0.95, 0.6, 0.1), rough=0.5, emit=0.4)


def flower(at, face, size, mat, turn):
    """Five petals, wide in the middle and drawn to a point, round a yellow heart."""
    at, face = Vector(at), Vector(face).normalized()
    side = face.cross(Vector((0.3, 0.2, 1.0)))
    side = side.normalized() if side.length > 0.05 else Vector((1, 0, 0))
    over = face.cross(side)
    for k in range(5):
        a = turn + k * math.tau / 5
        F.blade(b, mat, at, side * math.cos(a) + over * math.sin(a) + face * 0.35, size, size * 0.36, face=face, curl=0.2)
    b.blob(heart, at + face * size * 0.12, (size * 0.17,) * 3)


def death_pose(t, facing=0):
    """She drives her spear into the ground, goes down on her knees beside it and bows her head, and the wood takes
    her back: it comes up round her in leaves and flowers till she's under them, and when they settle there's
    only a bank of flowers, and her spear in it with leaves on."""
    import random
    down, bow, cover, high = P.keyframes([   # on her knees; bowed; how far up the flowers have come; how tall the bank is
        (0.00, 0.0, 0.0, 0.0, 0.3), (0.08, 0.1, -0.2, 0.0, 0.3), (0.2, 0.9, 0.05, 0.15, 0.7), (0.32, 1.0, 0.25, 0.45, 1.05),
        (0.46, 1.0, 0.4, 0.95, 1.32), (0.56, 1.0, 0.45, 1.0, 1.25), (0.7, 1.0, 0.45, 1.0, 0.62), (0.84, 1.0, 0.45, 1.0, 0.3), (1.00, 1.0, 0.45, 1.0, 0.27)], t)
    P.kneel(hips, knees, body, KNEE_Z, down)
    body.rotation_euler = (0, bow, 0)
    body.location = body.location + Vector((-0.55 * max(bow, 0.0), 0, 0))
    in_ = min(down, 1.0)
    arms(REST_L.lerp(Vector((0.24, 0.1, 1.12)), in_), REST_R.lerp(Vector((0.24, -0.1, 1.08)), in_))
    foliage(t, 0.1 * (1 - in_), 0.0)
    if t >= 0.54:                                             # she's gone: nothing under there but leaves
        body.location = (0, 0, -60)
    with b.rebuild("roots"):
        pass
    turn = facing * math.tau / C.DIRECTIONS
    c, s = math.cos(turn), math.sin(turn)
    right = 1.0 if c > -0.01 else -1.0
    x, y = 0.3 * right, 0.42                                 # beside her and a little behind, as we see it
    stand = Vector((x * c + y * s, -x * s + y * c, 0.0)) if False else Vector((x * c - y * -s, -x * s + y * c, 0.0))
    grow = lambda a, z: min(max((t - a) / (z - a), 0.0), 1.0)
    pop = lambda f: f * (1.0 + 0.5 * math.sin(f * math.pi))   # they open a little too far, and settle
    with b.rebuild("loose"), b.under(b.ground):
        lean = Vector((0.1 * math.sin(t * 40) * max(0.2 - t, 0.0) * 4 + 0.05, 0.04, 1.0))
        f = grow(0.0, 0.08)
        spear(REST_R.lerp(stand + Vector((0, 0, 0.42)), f), UPRIGHT.lerp(lean, f))
        for k in range(9):                                   # it takes root, and puts out leaves
            f = pop(grow(0.45 + 0.04 * k, 0.6 + 0.04 * k))
            if f > 0:
                a = k * 2.4
                q = stand + lean.normalized() * (0.55 + 0.1 * k)
                F.blade(b, m.team if k % 3 == 0 else bed_green[2], q, (math.cos(a), math.sin(a), 0.55), 0.2 * f, 0.055 * f, face=(0, 0, 1))
    with b.rebuild("bank"), b.under(b.ground):
        rng = random.Random(6)
        wide = 0.3 + 0.16 * (1.3 - high) + 0.1 * cover
        if cover > 0.02:
            b.blob(bed_green[0], (0.02, 0, high * cover * 0.36), (wide * 0.74, wide * 0.74, max(high * cover * 0.5, 0.03)))
        for k in range(120):                                  # leaves underneath, from the ground up
            h = (k + 0.5) / 120
            f = pop(min(max((cover * 1.3 - h) / 0.3, 0.0), 1.0))
            if f <= 0:
                continue
            a = k * 2.39996 + rng.uniform(-0.2, 0.2)
            r = wide * math.sqrt(max(1 - h * h, 0.0)) * rng.uniform(0.88, 1.05)
            n = Vector((math.cos(a) * (1 - h), math.sin(a) * (1 - h), 0.25 + h))
            F.blade(b, bed_green[k % 3], (r * math.cos(a), r * math.sin(a), high * h * 0.92), Vector((math.cos(a), math.sin(a), 0.5 - 0.4 * h)), 0.25 * f, 0.085 * f, face=n)
        for k in range(38):                                  # and the flowers
            h = 0.05 + 0.93 * (k + 0.5) / 38
            f = pop(min(max((cover * 1.25 - h - 0.12) / 0.22, 0.0), 1.0))
            if f <= 0:
                continue
            a = k * 2.39996 + rng.uniform(-0.3, 0.3)
            r = (wide + 0.06) * math.sqrt(max(1 - h * h, 0.0))
            n = Vector((math.cos(a) * (1.1 - h), math.sin(a) * (1.1 - h), 0.35 + h))
            flower((r * math.cos(a), r * math.sin(a), high * h * 0.95 + 0.04), n, 0.135 * f * rng.uniform(0.75, 1.3), petal_mats[k % len(petal_mats)], k)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 9, attack_pose)
P.render_anim(b, NAME + "_cast", 8, cast_pose)
P.render_anim(b, NAME + "_death", 12, death_pose)
print("DONE")
