"""Centaur: the wild end of the Faedrel's line. A dappled chestnut stallion, long in the leg, deep in the
chest and tucked up behind it like a runner, and out of it a man built to match: braided, bearded, painted for war in light, with a
stag's antlers grown wide. A mantle of broad leaves on his shoulders, another over his rump, in the team colour.
His spear is a young ash tree with a leaf of moon-silver on the end as long as his forearm.

Renders the standing sprite plus three animations:
  centaur_walk    8 frames: the gallop (the horse legs strike in turn, the body rocks), the man's
                  torso riding steady over it, the spear held low and forward, mane streaming.
  centaur_attack  9 frames: forehand up and the spear drawn right back (1, 2), coming over with all that
                  weight behind it (3), home at full stretch (4), leant on (5), pulled out (6 to 8)
  centaur_death   9 frames : struck, he throws up his arms and the spear flies loose; the forelegs
                 buckle, the chest goes in (t = 0.3), the hindquarters come down after it and he
                 crashes onto his side (t = 0.6), legs kicking once, and lies still.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/centaur.py -- --frame 256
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
P.SPAN = 4.45   # he and his spear need the room (unit_types.gd sprite_scale makes up for it)
m = F.Mats()
V = Vector
coat = C.material("centaur_coat", (0.27, 0.105, 0.04), rough=0.6)
coat_hi = C.material("centaur_coat_hi", (0.4, 0.18, 0.075), rough=0.6)
dapple = C.material("centaur_dapple", (0.47, 0.25, 0.115), rough=0.65)
coat_dark = C.material("centaur_dark", (0.055, 0.028, 0.018), rough=0.65)
feather = C.material("centaur_feather", (0.72, 0.6, 0.42), rough=0.8)
hoof = C.material("centaur_hoof", (0.05, 0.04, 0.035), rough=0.4)
skin = C.material("centaur_skin", (0.52, 0.29, 0.16), rough=0.6)
skin_low = C.material("centaur_skin_low", (0.36, 0.18, 0.095), rough=0.65)
hair = C.material("centaur_hair", (0.08, 0.035, 0.02), rough=0.75)
antler = C.material("centaur_antler", (0.58, 0.46, 0.3), rough=0.6)
ash = C.material("ash_wood", (0.5, 0.38, 0.22), rough=0.6)
leather = C.material("centaur_leather", (0.13, 0.07, 0.035), rough=0.8)
team_low = C.material("centaur_leaf_low", (0.7, 0.7, 0.7), rough=0.75, team=True)

b = C.Builder("centaur")
body = b.pivot("body", (0.0, 0.0, 0.0))
torso = b.pivot("torso", (0.42, 0.0, 1.12), parent=body)
tail = b.pivot("tail", (-0.62, 0.0, 1.0), parent=body)
TORSO_AT = torso.location.copy()

HIP_Z = 0.86



def barrel(x):
    """The horse's body at x: (height of its middle, how thick). Deep at the girth, drawn up at the flank, round again over the
    quarters, with a dip along the back between."""
    keys = BARREL
    if x >= keys[0][0]:
        return keys[0][1:]
    for (x0, z0, r0), (x1, z1, r1) in zip(keys, keys[1:]):
        if x >= x1:
            k = (x0 - x) / (x0 - x1)
            k = k * k * (3 - 2 * k)
            return z0 + (z1 - z0) * k, r0 + (r1 - r0) * k
    return keys[-1][1:]


BARREL = ((0.45, 1.005, 0.17), (0.27, 0.985, 0.212), (0.02, 1.01, 0.178), (-0.2, 1.045, 0.15), (-0.42, 1.045, 0.192), (-0.58, 1.03, 0.135))
legs = {}
for end, x in (("front", 0.36), ("back", -0.45)):
    for s in (P.L, P.R):
        y = 0.128 * s
        hip = b.pivot(f"hip_{end}{s}", (x, y, HIP_Z), parent=body)
        big = end == "back"
        kx = x - 0.075 if big else x + 0.01                                 # the hock stands out behind him
        knee = b.pivot(f"knee_{end}{s}", (kx, y, 0.44), parent=hip)
        with b.under(hip):
            if big:                                                        # the haunch, and the second thigh under it
                b.blob(coat, (x + 0.01, y, 0.9), (0.168, 0.092, 0.185))
                P.strand(b, coat, [V((x + 0.05, y, 0.84)), V((x + 0.075, y, 0.68)), V((x - 0.005, y, 0.55)), V((kx, y, 0.45))], [0.118, 0.084, 0.052, 0.038], tip=False)
                b.blob(coat_hi, (x + 0.03, y + 0.058 * s, 0.89), (0.105, 0.042, 0.12))
            else:                                                          # shoulder and forearm
                b.blob(coat, (x + 0.01, y, 0.88), (0.115, 0.08, 0.18))
                P.strand(b, coat, [V((x + 0.01, y, 0.8)), V((x + 0.015, y, 0.63)), V((kx, y, 0.46))], [0.084, 0.058, 0.038], tip=False)
        with b.under(knee):
            b.blob(coat_dark, (kx + (-0.006 if big else 0.006), y, 0.44), (0.047, 0.041, 0.056))
            P.strand(b, coat_dark, [V((kx, y, 0.43)), V((kx + (0.012 if big else -0.006), y, 0.27)), V((kx + (0.02 if big else 0.0), y, 0.14))], [0.036, 0.027, 0.033], tip=False)
            x = kx + (0.02 if big else 0.0)
            for k in range(9):                                             # feathering, light, over the hoof
                a = k / 9 * math.tau
                P.strand(b, feather, [V((x + 0.022 * math.cos(a), y + 0.022 * math.sin(a), 0.19)), V((x + 0.046 * math.cos(a) - 0.008, y + 0.045 * math.sin(a), 0.11)), V((x + 0.06 * math.cos(a) - 0.016, y + 0.056 * math.sin(a), 0.045))], [0.019, 0.022])
            b.cone(hoof, (x + 0.022, y, 0.0), (x + 0.004, y, 0.11), 0.062, verts=14, radius2=0.04)
        legs[(s, end)] = (hip, knee)


def swirl(at, across, up, r, turns=1.4):
    """A coil of war paint, lit."""
    at, across, up = V(at), V(across), V(up)
    n = 13
    pts = [at + (across * math.cos(k / n * turns * math.tau) + up * math.sin(k / n * turns * math.tau)) * r * (1 - 0.8 * k / n) for k in range(n)]
    P.strand(b, m.glow, pts, [0.006] + [0.013] * (n - 2) + [0.008], tip=False)


import random  # noqa: E402
rng = random.Random(5)


def smooth(pts, radii, n=6):
    """The same line and thicknesses with n steps between each point and the next, so it bends rather than kinks."""
    p = [V((*q, r)) if len(q) == 3 else q for q, r in zip([tuple(q) for q in pts], radii)]
    out = []
    for k in range(len(p) - 1):
        a, c, d, e = p[max(k - 1, 0)], p[k], p[k + 1], p[min(k + 2, len(p) - 1)]
        for j in range(n):
            f = j / n
            out.append(c + (d - a) * 0.5 * f + (a - c * 2.5 + d * 2 - e * 0.5) * f * f + ((c - d) * 1.5 + (e - a) * 0.5) * f * f * f)
    out.append(p[-1])
    return [V(q[:3]) for q in out], [max(q[3], 0.002) for q in out]


def skinned(mat, pts, radii, wide=1.0, round_=24):
    """One unbroken skin round a line running fore and aft, `wide` times as broad as it is deep."""
    verts, faces = [], []
    pts, radii = [pts[0]] + list(pts) + [pts[-1]], [0.001] + list(radii) + [0.001]
    for k, (p, r) in enumerate(zip(pts, radii)):
        way = (pts[min(k + 1, len(pts) - 1)] - pts[max(k - 1, 0)])
        way = way.normalized() if way.length > 1e-6 else V((-1, 0, 0))
        up = V((0, 1, 0)).cross(way).normalized()
        for q in range(round_):
            a = q / round_ * math.tau
            verts.append(p + V((0, 1, 0)) * math.cos(a) * r * wide + up * math.sin(a) * r)
    for k in range(len(pts) - 1):
        for q in range(round_):
            n = (q + 1) % round_
            faces.append((k * round_ + q, k * round_ + n, (k + 1) * round_ + n, (k + 1) * round_ + q))
    o = P.sheet(b, mat, verts, faces)
    o.modifiers.clear()                                                    # it's closed: it needs no thickness given it
    for p in o.data.polygons:
        p.use_smooth = True
    return o


ALONG = [0.45 - k * 1.03 / 28 for k in range(29)]
with b.under(body):
    # The horse: chest, barrel, loin and rump in one line, then what lies over it.
    skinned(coat, [V((x, 0, barrel(x)[0])) for x in ALONG], [barrel(x)[1] for x in ALONG], wide=0.94)
    b.blob(coat, (-0.56, 0, 1.03), (0.085, 0.13, 0.135))                    # closed off, round, behind and before
    b.blob(coat, (0.43, 0, 1.005), (0.1, 0.158, 0.168))
    b.blob(coat_hi, (0.47, 0.0, 1.01), (0.115, 0.145, 0.175))                   # breast
    for s in (-1, 1):
        b.blob(coat_hi, (0.515, 0.062 * s, 0.985), (0.075, 0.07, 0.115))
        for k in range(26):                                                # dapples, thickest on the quarters
            x = -0.62 + 0.72 * rng.random() ** 1.5
            a = rng.uniform(0.35, 1.75)
            z, r = barrel(x)
            r -= 0.002
            size = rng.uniform(0.022, 0.042)
            b.blob(dapple, (x, math.sin(a) * r * s, z + math.cos(a) * r), (size, 0.012, size) if a > 0.9 else (size, size, 0.012))
        swirl((-0.42, 0.232 * s, 0.93), (1, 0, 0), (0, 0, 1), 0.075)          # his mark, on each quarter
    # Leaves over his rump and round his girth: broad ones, laid like tiles.
    for row, (x, n, r, long) in enumerate(((-0.53, 9, 0.165, 0.2), (-0.4, 9, 0.19, 0.2), (-0.27, 9, 0.168, 0.2))):
        for k in range(n):
            a = (k - (n - 1) / 2) * 0.34 + (0.17 if row % 2 else 0)
            out = V((0, math.sin(a), math.cos(a)))
            F.blade(b, m.team if (k + row) % 3 else team_low, V((x, 0, barrel(x)[0])) + out * r, V((-0.75, math.sin(a) * 0.9, -0.25 - 0.55 * abs(math.sin(a)))), long * rng.uniform(0.9, 1.15), 0.07, face=out, curl=0.16)
    P.strand(b, leather, [V((0.1, 0.2 * math.cos(a), 1.0 + 0.2 * math.sin(a))) for a in [k / 16 * math.tau for k in range(17)]], [0.021] * 17, tip=False)
    for k in range(5):                                                     # a strap of leaves across his breast
        a = (k - 2) * 0.42
        F.blade(b, m.team if k % 2 == 0 else team_low, (0.52 + 0.07 * math.cos(a), 0.17 * math.sin(a), 1.1), (0.35, math.sin(a) * 0.4, -1.0), 0.21, 0.066, face=(1, math.sin(a), 0.3))
    b.blob(m.moss, (0.06, -0.215, 0.92), (0.075, 0.042, 0.085))                  # a bag at his girth, with herbs in it
    for k in range(3):
        F.blade(b, m.moss_light, (0.06, -0.225, 0.985), (0.4 * (k - 1), -0.3, 1.0), 0.14, 0.035, face=(0, -1, 0.3))

with b.under(tail):
    # Locks round a core, no two the same length: carried high off the dock, then falling in a curve to a point.
    core, thick = smooth([V((-0.58, 0, 1.09)), V((-0.68, 0, 1.15)), V((-0.79, 0, 1.09)), V((-0.85, 0, 0.92)), V((-0.87, 0, 0.7)), V((-0.94, 0, 0.45)), V((-1.03, 0, 0.32))], [0.036, 0.042, 0.062, 0.075, 0.066, 0.036, 0.004])
    skinned(hair, core, thick, wide=1.0, round_=16)
    for k in range(12):
        a = k * math.tau / 12
        c, q = math.cos(a), math.sin(a)
        end = 0.36 + 0.13 * ((k * 5) % 12) / 12
        pts, r = smooth([V((-0.6, 0.015 * q, 1.1 + 0.012 * c)), V((-0.7, 0.03 * q, 1.15 + 0.02 * c)), V((-0.8 - 0.035 * c, 0.055 * q, 1.07)), V((-0.855 - 0.06 * c, 0.072 * q, 0.88)), V((-0.885 - 0.05 * c, 0.066 * q, 0.66)), V((-0.97 - 0.04 * c, 0.04 * q, end))], [0.012, 0.018, 0.026, 0.03, 0.026, 0.004], 4)
        skinned(hair, pts, r, round_=8)
    P.strand(b, leather, [V((-0.69, 0.07 * math.cos(a), 1.145 + 0.042 * math.sin(a))) for a in [k / 8 * math.tau for k in range(9)]], [0.016] * 9, tip=False)

R_SHOULDER = Vector((0.45, -0.22, 1.7))
L_SHOULDER = Vector((0.45, 0.22, 1.7))

with b.under(torso):
    # The man: his waist grows up out of the horse's shoulders and widens all the way.
    P.strand(b, coat, [V((0.33, 0, 1.04)), V((0.385, 0, 1.12)), V((0.42, 0, 1.22))], [0.185, 0.17, 0.138], tip=False)
    P.strand(b, skin, [V((0.42, 0, 1.2)), V((0.43, 0, 1.36)), V((0.43, 0, 1.54)), V((0.43, 0, 1.64))], [0.136, 0.13, 0.157, 0.143], tip=False)
    for s in (-1, 1):
        b.blob(skin, (0.52, 0.082 * s, 1.575), (0.08, 0.105, 0.082))        # chest
        b.blob(skin, (0.42, 0.13 * s, 1.55), (0.12, 0.09, 0.14))            # and the width of his back
        b.blob(skin, (0.45, 0.205 * s, 1.69), (0.09, 0.09, 0.088))          # shoulders
        for k in range(3):                                                 # stomach
            b.blob(skin_low if k == 9 else skin, (0.54 - 0.006 * k, 0.037 * s, 1.45 - 0.072 * k), (0.034, 0.041, 0.036))
        P.strand(b, coat_dark, [V((0.6, 0.012 * s, 1.52)), V((0.605, 0.07 * s, 1.505)), V((0.56, 0.16 * s, 1.53))], [0.006, 0.009, 0.006], tip=False)
        P.strand(b, m.glow, [V((0.598, 0.045 * s, 1.63)), V((0.585, 0.11 * s, 1.6)), V((0.535, 0.175 * s, 1.62))], [0.008, 0.013, 0.008], tip=False)   # paint
    P.strand(b, leather, [V((0.575, -0.13, 1.68)), V((0.61, -0.02, 1.5)), V((0.56, 0.13, 1.3)), V((0.42, 0.185, 1.22))], [0.022] * 4, tip=False)
    # The mantle: two rows of leaves off his shoulders, open at the front.
    for row, (n, r, z, long, drop) in enumerate(((13, 0.19, 1.69, 0.25, -0.85), (11, 0.13, 1.74, 0.2, -0.55))):
        for k in range(n):
            a = 0.75 + (k + 0.5 * row) / (n - 1 + row) * (math.tau - 1.5)
            c, q = math.cos(a), math.sin(a)
            F.blade(b, m.team if (k + row) % 3 else team_low, (0.42 + c * r * 0.8, q * r * 1.3, z), (c, q * 1.1, drop), long * rng.uniform(0.9, 1.15), 0.075, face=(c * 0.5, q * 0.5, 1.0), curl=0.2)
    # Head: strong-jawed, bearded, with a band round it and a stare.
    P.strand(b, skin, [V((0.44, 0, 1.68)), V((0.46, 0, 1.82))], [0.085, 0.07], tip=False)
    head = V((0.485, 0.0, 1.93))
    b.blob(skin, head, (0.105, 0.09, 0.11))
    b.cone(skin, head + V((0.09, 0, 0.02)), head + V((0.13, 0, -0.02)), 0.026, verts=8, radius2=0.018, smooth=True)
    P.strand(b, skin_low, [head + V((0.088, 0.055, 0.045)), head + V((0.108, 0, 0.038)), head + V((0.088, -0.055, 0.045))], [0.016, 0.018, 0.016], tip=False)
    for s in (-1, 1):
        b.blob(m.glow, head + V((0.098, 0.036 * s, 0.018)), (0.013, 0.015, 0.011))
        P.strand(b, skin, [head + V((-0.01, 0.085 * s, 0.01)), head + V((-0.05, 0.16 * s, 0.05))], [0.028, 0.022])          # long ears
        P.strand(b, m.glow, [head + V((0.097, 0.05 * s, -0.005)), head + V((0.085, 0.066 * s, -0.045))], [0.007, 0.007], tip=False)
        P.strand(b, hair, [head + V((0.1, 0.012 * s, -0.035)), head + V((0.1, 0.055 * s, -0.06)), head + V((0.07, 0.078 * s, -0.11))], [0.016, 0.022])
        P.strand(b, hair, [head + V((-0.01, 0.09 * s, 0.03)), head + V((0.06, 0.13 * s, -0.12)), head + V((0.11, 0.12 * s, -0.27)), head + V((0.12, 0.11 * s, -0.37))], [0.03, 0.03, 0.026])   # a braid each side
        for q in (0.35, 0.7):
            b.blob(m.silver, V(head + V((0.06, 0.13 * s, -0.12))).lerp(head + V((0.12, 0.11 * s, -0.37)), q), (0.029, 0.029, 0.016))
    for k in range(7):                                                     # beard, in locks
        y = (k - 3) / 3
        P.strand(b, hair, [head + V((0.075, 0.062 * y, -0.055)), head + V((0.115 - 0.02 * abs(y), 0.055 * y, -0.12)), head + V((0.12 - 0.02 * abs(y), 0.035 * y, -0.225 + 0.05 * abs(y)))], [0.03, 0.03])
    P.strand(b, leather, [head + V((0.108 * math.cos(a), 0.095 * math.sin(a), 0.06)) for a in [k / 12 * math.tau for k in range(13)]], [0.016] * 13, tip=False)
    b.blob(m.silver, head + V((0.112, 0, 0.062)), (0.014, 0.022, 0.024))
    for k in range(13):                                                    # hair, off his brow and right down his back
        y = (k - 6) / 6
        low = -0.6 + 0.12 * abs(y) + 0.1 * ((k * 5) % 7) / 7                # no two locks the same length
        lift = 0.018 * (k % 2)
        pts, r = smooth([head + V((0.045, 0.075 * y, 0.095 - 0.03 * y * y)), head + V((-0.09 - lift, 0.1 * y, 0.085 - 0.03 * y * y + lift)), head + V((-0.17 - lift, 0.125 * y, -0.1)), head + V((-0.2 - lift, 0.115 * y, -0.31)), head + V((-0.29 - lift, 0.07 * y, low))], [0.026, 0.038, 0.036, 0.03, 0.004], 5)
        skinned(hair, pts, r, round_=8)
    # Antlers: a stag's, wide and tined, with leaves come out on them.
    for s in (-1, 1):
        beam = [head + V((-0.01, 0.05 * s, 0.09)), head + V((-0.07, 0.15 * s, 0.17)), head + V((-0.1, 0.27 * s, 0.26)), head + V((-0.06, 0.35 * s, 0.38)), head + V((0.0, 0.37 * s, 0.49))]
        P.strand(b, antler, beam, [0.028, 0.026, 0.023, 0.019])
        for f, d in ((1, (0.1, 0.02 * s, 0.13)), (2, (0.07, 0.05 * s, 0.17)), (3, (0.05, 0.1 * s, 0.1))):
            P.strand(b, antler, [beam[f], beam[f] + V(d) * 0.5 + V((0.01, 0, 0)), beam[f] + V(d)], [0.018, 0.015])
        for f in (1, 2, 3):
            F.blade(b, m.team if f == 2 else m.moss_light, beam[f], (-0.4, 0.5 * s, 0.4), 0.1, 0.03, face=(0, 0, 1))


def arm(sh, elbow, hand):
    P.strand(b, skin, [sh, sh.lerp(elbow, 0.5), elbow], [0.078, 0.074, 0.05], tip=False)
    P.strand(b, skin, [elbow, elbow.lerp(hand, 0.35), hand], [0.052, 0.058, 0.036], tip=False)
    w0, w1 = elbow.lerp(hand, 0.45), elbow.lerp(hand, 0.9)
    b.cone(leather, w0, w1, 0.062, verts=12, radius2=0.05, smooth=True)      # a bracer, laced, with a leaf on it
    for f in (0.1, 0.9):
        b.blob(m.silver, w0.lerp(w1, f), (0.058, 0.058, 0.014) if abs((w1 - w0).normalized().z) > 0.7 else (0.02, 0.058, 0.058))
    b.blob(skin, hand, (0.052, 0.048, 0.05))


def pose_arms(grip, spear_dir, hands=None):
    """Both hands on the spear: the back hand at `grip`, the front a little further along it;
    the spear points along spear_dir. With hands (right, left) he has let go: the arms reach for
    those, and the spear flies free (grip and spear_dir are then in the unit's space, not his
    torso's)."""
    d = Vector(spear_dir).normalized()
    right, left = hands or (grip, grip + d * 0.34)
    with b.rebuild("arms"):
        with b.under(torso):
            e1 = P.ik(R_SHOULDER, right, 0.28, 0.27, (-0.6, -1.0, -0.4))
            right = e1 + (right - e1).normalized() * min((right - e1).length, 0.28)   # an arm is only so long
            arm(R_SHOULDER, e1, right)
            e2 = P.ik(L_SHOULDER, left, 0.28, 0.27, (-0.4, 1.0, -0.6))
            left = e2 + (left - e2).normalized() * min((left - e2).length, 0.28)
            arm(L_SHOULDER, e2, left)
            if not hands:
                spear(grip, d)
        if hands:
            spear(grip, d)


def spear(grip, d):
    butt, head = grip - d * 0.42, grip + d * 0.92
    side = d.cross(V((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else V((0, 1, 0))
    up = side.cross(d)
    P.strand(b, ash, [butt, butt.lerp(head, 0.35) + up * 0.008, butt.lerp(head, 0.7) - up * 0.006, head], [0.022, 0.026, 0.025, 0.022], tip=False)
    b.cone(m.silver, butt, butt - d * 0.09, 0.026, verts=8)
    for f in (0.3, 0.36, 0.42):
        b.blob(leather, butt.lerp(head, f), (0.034, 0.034, 0.034))
    F.blade(b, m.silver, head - d * 0.02, d, 0.44, 0.078, face=up, curl=0.0)     # the leaf: two of them crossed, so it's never edge-on
    F.blade(b, m.silver, head - d * 0.02, d, 0.44, 0.05, face=side, curl=0.0)
    P.strand(b, m.glow, [head + d * 0.05 + up * 0.012, head + d * 0.33 + up * 0.006], [0.009, 0.005], tip=False)
    for k in range(4):                                                     # leaves tied below it
        a = k * 1.7
        F.blade(b, m.team, head - d * 0.05, -d * 0.7 + side * math.cos(a) + up * (math.sin(a) - 0.4), 0.2, 0.048, face=up)


REST_GRIP = Vector((0.6, -0.2, 1.42))
REST_DIR = Vector((0.9, 0.05, -0.35))


def stand_pose():
    for hip, knee in legs.values():
        hip.rotation_euler = (0, 0, 0)
        knee.rotation_euler = (0, 0, 0)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    tail.rotation_euler = (0, 0, 0)
    torso.location = TORSO_AT
    torso.rotation_euler = (0, 0, 0)


STRIKE = {(P.L, "back"): 0.0, (P.R, "back"): 0.1, (P.L, "front"): 0.3, (P.R, "front"): 0.4}


def gallop_pose(t):
    stand_pose()
    a = t * math.tau
    for key, (hip, knee) in legs.items():
        ph = (t - STRIKE[key]) * math.tau
        swing = 0.55 * math.cos(ph)
        fold = 0.9 * max(0.0, math.sin(ph)) ** 1.5
        hip.rotation_euler = (0, -swing, 0)
        knee.rotation_euler = (0, -fold * 0.8 if key[1] == "back" else fold, 0)
    body.location = (0, 0, 0.05 * math.sin(a + 1.2))
    body.rotation_euler = (0, 0.07 * math.sin(a + 0.4), 0)
    torso.rotation_euler = (0, 0.1 - 0.07 * math.sin(a + 0.4), 0)   # leaning in, held steady
    tail.rotation_euler = (0, -0.55 + 0.12 * math.sin(a), 0)
    pose_arms(REST_GRIP + Vector((0.04, 0, 0.02 * math.sin(a * 2))), REST_DIR + Vector((0.1, 0, -0.05)))


THRUST = [   # rear, spear back, spear out, lean of the man, twist, whole body forward
    (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    (0.55, 0.6, 0.0, -0.1, -0.2, -0.05),
    (1.0, 1.15, 0.0, -0.22, -0.4, -0.1),          # up on his haunches, the spear drawn right back past his ear
    (0.45, 0.35, 0.45, 0.12, 0.05, 0.04),
    (-0.35, 0.0, 1.25, 0.42, 0.38, 0.16),          # home, with half a ton behind it
    (-0.3, 0.0, 1.15, 0.38, 0.34, 0.14),
    (-0.1, 0.0, 0.6, 0.2, 0.16, 0.06),
    (0.0, 0.12, 0.2, 0.08, 0.02, 0.02),
    (0.0, 0.05, 0.05, 0.02, 0.0, 0.0)]


def attack_pose(t):
    stand_pose()
    rear, back, out, lean, twist, fwd = THRUST[int(round(t * len(THRUST)))]
    body.rotation_euler = (0, -0.3 * rear, 0)
    body.location = (fwd - 0.12 * max(rear, 0.0), 0, 0.12 * max(rear, 0.0))
    for (s, end), (hip, knee) in legs.items():
        if end == "front":
            hip.rotation_euler = (0, -0.75 * max(rear, 0.0) * (1.0 if s > 0 else 0.7) - 0.35 * max(-rear, 0.0) * s, 0)
            knee.rotation_euler = (0, 1.5 * max(rear, 0.0) * (1.0 if s > 0 else 1.2), 0)
        else:
            hip.rotation_euler = (0, 0.3 * rear + 0.25 * max(-rear, 0.0), 0)
            knee.rotation_euler = (0, -0.25 * abs(rear), 0)
    torso.rotation_euler = (0, lean, twist)
    grip = REST_GRIP + Vector((-0.34 * back + 0.2 * out, -0.1 * back, 0.32 * back - 0.06 * out))
    sdir = REST_DIR.lerp(Vector((0.95, 0.12, -0.2)), min(back, 1.0)).lerp(Vector((0.95, -0.12, -0.42)), min(out, 1.0))
    tail.rotation_euler = (0, -0.5 * abs(rear), 0)
    pose_arms(grip, sdir)


def put_body(center, roll, pitch):
    """Turns the horse (roll onto its side, pitch nose-down) with the middle of its barrel at
    `center`, so a fall can be posed by where the body is, not where its feet would be."""
    x, y, z = -0.05, -math.sin(roll), math.cos(roll)         # the barrel's middle, rolled...
    x, z = x * math.cos(pitch) + z * math.sin(pitch), -x * math.sin(pitch) + z * math.cos(pitch)  # ...and pitched
    body.rotation_euler = (roll, pitch, 0)
    body.location = Vector(center) - Vector((x, y, z))


def death_pose(t, facing=0):
    """He rolls whichever way leaves his legs pointing away from the camera: with them toward it, a
    horse on its side seen from this high up looks like one standing."""
    side = -1 if C.DIRECTIONS // 4 < facing < C.DIRECTIONS * 3 // 4 else 1
    stand_pose()
    center, roll, pitch, t_pitch, t_roll, tail_a = P.keyframes([
        (0.0, Vector((0.0, 0.0, 1.03)), 0.0, -0.12, -0.35, 0.0, -0.3),    # the blow: thrown back
        (0.1, Vector((0.04, 0.0, 0.98)), 0.0, 0.06, -0.45, 0.05, -0.6),
        (0.2, Vector((0.12, 0.0, 0.80)), 0.06, 0.34, 0.05, 0.05, -0.9),   # the forelegs go
        (0.3, Vector((0.16, 0.0, 0.62)), 0.22, 0.50, 0.50, 0.0, -1.0),    # chest in the dirt
        (0.4, Vector((0.18, 0.03, 0.54)), 0.55, 0.38, 0.35, -0.1, -0.6),
        (0.5, Vector((0.18, 0.08, 0.42)), 1.05, 0.18, -0.10, -0.1, -0.2),  # over it goes
        (0.6, Vector((0.16, 0.12, 0.26)), 1.52, 0.02, -0.35, 0.0, 0.1),    # onto its side
        (0.7, Vector((0.16, 0.12, 0.32)), 1.44, 0.0, -0.10, 0.12, 0.3),    # it bounces
        (0.8, Vector((0.16, 0.12, 0.25)), 1.55, 0.0, 0.12, 0.0, 0.1),
        (0.9, Vector((0.16, 0.12, 0.25)), 1.55, 0.0, 0.16, 0.0, 0.05),
        (1.0, Vector((0.16, 0.12, 0.25)), 1.55, 0.0, 0.16, 0.0, 0.05),
    ], t)
    put_body((center[0], center[1] * side, center[2]), roll * side, pitch)
    torso.rotation_euler = (t_roll * side, t_pitch, 0)
    tail.rotation_euler = (0, tail_a, 0)
    f_hip, f_knee, h_hip, h_knee = P.keyframes([   # hips: negative swings the leg forward
        (0.0, -0.25, 0.5, 0.1, -0.1),
        (0.1, -0.60, 1.5, 0.2, -0.2),
        (0.2, -0.95, 2.3, 0.35, -0.3),             # folded right under
        (0.3, -1.05, 2.4, 0.5, -0.5),
        (0.4, -0.95, 2.0, 0.2, -1.0),
        (0.5, -0.75, 1.3, -0.4, -1.1),
        (0.6, -0.85, 0.7, -0.7, -0.6),
        (0.7, -1.05, 0.25, 0.35, -0.15),           # a last kick
        (0.8, -0.60, 0.8, -0.15, -0.6),
        (0.9, -0.45, 0.6, -0.1, -0.5),
        (1.0, -0.45, 0.6, -0.1, -0.5),
    ], t)
    for (s, end), (hip, knee) in legs.items():
        off = 0.16 * s * min(1.0, 0.4 + t)          # the pairs never move quite together
        if end == "front":
            hip.rotation_euler = (0, f_hip + off, 0)
            knee.rotation_euler = (0, max(f_knee - off, 0.0), 0)
        else:
            hip.rotation_euler = (0, h_hip - off, 0)
            knee.rotation_euler = (0, min(h_knee - off, 0.0), 0)
    r_hand, l_hand, grip, sdir = P.keyframes([       # hands ride with his torso; the spear is on its own
        (0.0, Vector((0.62, -0.38, 1.60)), Vector((0.72, 0.36, 1.62)), Vector((0.62, -0.30, 1.62)), Vector((0.9, 0.05, 0.05))),
        (0.1, Vector((0.35, -0.62, 1.88)), Vector((0.42, 0.62, 1.92)), Vector((0.80, -0.35, 1.75)), Vector((0.75, 0.25, 0.65))),
        (0.2, Vector((0.55, -0.60, 1.90)), Vector((0.60, 0.60, 1.90)), Vector((0.95, -0.45, 1.65)), Vector((0.35, 0.5, 0.8))),
        (0.3, Vector((0.90, -0.40, 1.60)), Vector((0.92, 0.38, 1.60)), Vector((1.00, -0.55, 1.35)), Vector((0.1, 0.8, 0.6))),
        (0.4, Vector((0.88, -0.32, 1.50)), Vector((0.80, 0.50, 1.70)), Vector((0.94, -0.60, 0.90)), Vector((0.1, 0.95, 0.2))),
        (0.5, Vector((0.80, -0.20, 1.55)), Vector((0.60, 0.62, 1.80)), Vector((0.94, -0.62, 0.35)), Vector((0.12, 1.0, -0.15))),
        (0.6, Vector((0.80, -0.16, 1.72)), Vector((0.72, 0.45, 1.75)), Vector((0.94, -0.62, 0.10)), Vector((0.14, 1.0, 0.1))),
        (0.7, Vector((0.84, -0.14, 1.78)), Vector((0.86, 0.10, 1.62)), Vector((0.94, -0.62, 0.12)), Vector((0.16, 1.0, -0.05))),
        (0.8, Vector((0.84, -0.16, 1.80)), Vector((0.84, -0.04, 1.50)), Vector((0.94, -0.62, 0.04)), Vector((0.17, 1.0, 0.0))),
        (1.0, Vector((0.84, -0.16, 1.80)), Vector((0.84, -0.06, 1.48)), Vector((0.94, -0.62, 0.04)), Vector((0.17, 1.0, 0.0))),
    ], t)
    if side < 0:
        flip = min(t / 0.3, 1.0)                    # the spear leaves the same hand, then goes the other way
        r_hand, l_hand = Vector((l_hand.x, -l_hand.y, l_hand.z)), Vector((r_hand.x, -r_hand.y, r_hand.z))
        grip = Vector((grip.x, grip.y * (1.0 - 2.0 * flip), grip.z))
        sdir = Vector((sdir.x, sdir.y * (1.0 - 2.0 * flip), sdir.z))
    pose_arms(grip, sdir, hands=(r_hand, l_hand))


death_pose.per_facing = True


stand_pose()
pose_arms(REST_GRIP, REST_DIR)
P.render(b, "centaur")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "centaur_walk", 8, gallop_pose)
P.render_anim(b, "centaur_attack", 9, attack_pose)
P.render_anim(b, "centaur_death", 9, death_pose, span=0.9)
print("DONE")
