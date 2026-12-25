"""Runestone Golem: a heap of quarry stone that the wizards talked into standing up. No two of its rocks touch;
what holds them together is the light in between, and there's too much of it, so it leaks out through every
crack. It has no neck and not much of a head. Banners in the team colour hang from an iron collar, so that
everybody knows whose it is.

It throws what it stands on: it reaches into the ground, comes up with a boulder that's already glowing, gets
it over its head and lets go.

Renders the standing sprite plus four sheets:
  golem_walk    8 frames
  golem_attack  12 frames: down (1), hands in the ground (2), up with it (3), overhead (4), leant right back under
                it (5), let go (6), following it through (7, 8), and straightening up (9 to 11)
  golem_death   12 frames: the light goes out of it, from the outside in, and it's a heap of stone again
  boulder_roll  8 frames, looping: the boulder by itself, rolling the way it faces (golem_stone.gd)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/golem.py -- --frame 256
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
V = Vector
STONE = [C.material("golem_stone_%d" % i, c, rough=0.92) for i, c in enumerate(((0.13, 0.135, 0.165), (0.21, 0.21, 0.225), (0.33, 0.315, 0.29), (0.075, 0.08, 0.1)))]
team = C.material("golem_banner", (1, 1, 1), rough=0.85, team=True)
team_paint = C.material("golem_paint", (1, 1, 1), rough=0.8, team=True)
iron = C.material("golem_iron", (0.13, 0.12, 0.12), metal=0.8, rough=0.5)
gold = C.material("golem_gold", (0.7, 0.45, 0.13), metal=0.8, rough=0.35)
glow = C.material("golem_glow", (0.34, 0.1, 1.0), rough=0.3, emit=1.0)
glow_hot = C.material("golem_glow_hot", (0.62, 0.36, 1.0), rough=0.3, emit=1.6)
glow_low = C.material("golem_glow_low", (0.24, 0.1, 0.5), rough=0.5, emit=0.6)
b = C.Builder("golem")
HIP_Z = 0.6


# --- Stone ------------------------------------------------------------------------------------

def sphere(level):
    p = (1 + math.sqrt(5)) / 2
    vs = [V(v).normalized() for v in ((-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1))]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(level):
        mid, out = {}, []

        def m(i, j):
            k = (min(i, j), max(i, j))
            if k not in mid:
                mid[k] = len(vs)
                vs.append(((vs[i] + vs[j]) / 2).normalized())
            return mid[k]
        for x, y, z in fs:
            q, r, s = m(x, y), m(y, z), m(z, x)
            out += [(x, q, s), (y, r, q), (z, s, r), (q, r, s)]
        fs = out
    return vs, fs


BALLS = (sphere(1), sphere(2))
CUTS = {}


def cut(seed):
    """A boulder's shape, as how far out it goes along each direction: a ball split along a dozen planes."""
    if seed not in CUTS:
        rng = random.Random(seed)
        planes = []
        for k in range(13):
            h = 1 - 2 * (k + 0.5) / 13
            a = k * 2.39996 + rng.uniform(-0.35, 0.35)
            q = math.sqrt(1 - h * h)
            planes.append((V((q * math.cos(a), q * math.sin(a), h + rng.uniform(-0.12, 0.12))).normalized(), rng.uniform(0.74, 0.96)))
        CUTS[seed] = lambda d: min([1.06] + [far / d.dot(n) for n, far in planes if d.dot(n) > 0.05])
    return CUTS[seed]


def frame(z, roll=0.0):
    """Three axes with the third along z."""
    z = V(z).normalized()
    x = V((1, 0, 0)) if abs(z.x) < 0.9 else V((0, 1, 0))
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    c, s = math.cos(roll), math.sin(roll)
    return x * c + y * s, y * c - x * s, z


def rock(at, size, seed, tone=1, along=(0, 0, 1), roll=0.0, cracks=2, light=1.0):
    """One stone: size is its half-widths across, across and along; cracks run over it, lit (0: gone dark)."""
    at, shape = V(at), cut(seed)
    ax, ay, az = frame(along, roll)

    def out(d, k=1.0):
        r = shape(d) * k
        return at + ax * d.x * size[0] * r + ay * d.y * size[1] * r + az * d.z * size[2] * r
    ball, faces = BALLS[1 if sum(size) > 0.5 else 0]
    P.sheet(b, STONE[tone], [out(d) for d in ball], [list(f) for f in faces])
    rng = random.Random(seed * 7 + 1)
    mean = sum(size) / 3
    for n in range(cracks * 2):                                                # a jagged main crack, and a finer one off it
        if n % 2 == 0:
            d = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.5, 1))).normalized()
            way = V((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
        else:
            d, way = pts[2], way.cross(d).normalized()
        pts = [d]
        for k in range(6 if n % 2 == 0 else 3):
            d = (d + way * 0.24 + way.cross(d) * (0.2 if k % 2 else -0.2) * rng.uniform(0.5, 1.2)).normalized()
            pts.append(d)
        w = (0.052 if n % 2 == 0 else 0.034) * mean + 0.0035
        P.strand(b, glow if light > 0.5 else (glow_low if light > 0.05 else STONE[3]), [out(q, 0.995) for q in pts], [w * 0.6] + [w * (1.0 if k % 2 else 0.75) for k in range(len(pts) - 2)] + [w * 0.6], tip=True)
        if light > 0.9 and n % 2 == 0:
            P.strand(b, glow_hot, [out(q, 1.008) for q in pts[1:5]], [w * 0.55] * 4)


def spark(p, q, light):
    """The light between two stones."""
    if light > 0.05:
        p, q = V(p), V(q)
        P.strand(b, glow if light > 0.5 else glow_low, [p, p.lerp(q, 0.5), q], [0.066 * light, 0.05 * light, 0.066 * light], tip=False)
        if light > 0.5:
            P.strand(b, glow_hot, [p, q], [0.03 * light, 0.03 * light], tip=False)


def boulder(at, r, roll=0.0, light=1.0):
    c, s = math.cos(roll), math.sin(roll)
    rock(at, (r, r, r), 77, tone=1, along=(s, 0.0, c) if abs(s) < 2 else (0, 0, 1), cracks=10, light=light)


# --- The figure -------------------------------------------------------------------------------

L, R = P.L, P.R


def stones(lean=0.0, twist=0.0, bob=0.0, hands=None, feet=None, light=1.0, nod=0.0, sway=0.0):
    """Every stone in it as (where, half-widths, seed, tone, along, roll, cracks), and the lights between as pairs of
    points. lean tips the body forward from the hips; twist turns its shoulders."""
    c, s, ct, st = math.cos(lean), math.sin(lean), math.cos(twist), math.sin(twist)

    def up(x, y, z):
        x, y = x * ct - y * st, x * st + y * ct
        z -= HIP_Z
        return V((x * c + z * s, y, -x * s + z * c + HIP_Z + bob))

    def turn(x, y, z):
        return up(x, y, z) - up(0, 0, 0)
    out, lights = [], []
    hip = V((0, 0, HIP_Z + bob))
    out.append((hip + V((0, 0, 0.04)), (0.17, 0.22, 0.13), 3, 0, (0.1, 0, 1), 0.0, 1))
    out.append((up(0.03, 0, 1.06), (0.29, 0.38, 0.29), 8, 1, turn(0.15, 0, 1), 0.2, 8))
    out.append((up(-0.13, 0.06, 1.24), (0.22, 0.3, 0.17), 12, 0, turn(-0.3, 0, 1), 0.6, 5))
    lights.append((hip + V((0, 0, 0.12)), up(0.0, 0, 0.86)))
    head = up(0.3 + 0.03 * nod, 0, 1.24 - 0.1 * nod)
    out.append((head, (0.12, 0.125, 0.115), 21, 2, turn(0.3, 0, 1), 0.0, 1))
    lights.append((up(0.16, 0, 1.16), head))
    feet = feet or {L: (V((0.02, 0.17, 0.0)), 0.0), R: (V((0.02, -0.17, 0.0)), 0.0)}
    for q in (L, R):
        foot, lift = feet[q]
        ankle = foot + V((0, 0, 0.13 + lift))
        hp = hip + V((0, 0.15 * q, -0.05))
        knee = P.ik(hp, ankle, 0.25, 0.25, (1.0, 0.25 * q, 0.0))
        out.append((hp.lerp(knee, 0.5), (0.105, 0.115, 0.13), 31 + q, 0, knee - hp, 0.4 * q, 1))
        out.append((knee.lerp(ankle, 0.62), (0.125, 0.13, 0.15), 41 + q, 1, ankle - knee, 0.2, 2))
        out.append((foot + V((0.05, 0, 0.055 + lift)), (0.17, 0.125, 0.07), 51 + q, 3, (0.05, 0, 1), 0.0, 0))
        lights += [(hp, knee), (knee, ankle)]
    for q in (L, R):
        sh = up(0.0, 0.42 * q, 1.2)
        hand = V(hands[q]) if hands else up(0.2, 0.55 * q, 0.62)
        elbow = P.ik(sh, hand, 0.38, 0.4, (-0.7, 0.9 * q, -0.1))
        out.append((up(-0.02, 0.41 * q, 1.27), (0.2, 0.18, 0.16) if q == R else (0.23, 0.2, 0.19), 61 + q, 2 if q == L else 1, turn(0, 0.5 * q, 1), 0.3, 4))
        out.append((sh.lerp(elbow, 0.62), (0.1, 0.1, 0.13), 71 + q, 0, elbow - sh, 0.0, 1))
        out.append((elbow.lerp(hand, 0.5), (0.145, 0.15, 0.21), 81 + q, 1, hand - elbow, 0.5 * q, 5))
        d = (hand - elbow).normalized()
        out.append((hand + d * 0.05, (0.125, 0.115, 0.1), 91 + q, 3, d, 0.0, 1))
        for j in (-1, 0, 1):                                                 # three thick fingers
            side = d.cross(V((0, q, 0.2))).normalized()
            out.append((hand + d * 0.17 + side * 0.065 * j + V((0, -0.03 * q, 0)), (0.036, 0.036, 0.07), 101 + j, 1, d + V((0, -0.35 * q, 0)), 0.0, 0))
        lights += [(sh, elbow), (elbow, hand)]
    return out, lights, up, turn, head


def dress(up, turn, head, light, sway=0.0, flags=1.0):
    """What's been added since: a collar and its banners, a sigil in its chest, eyes."""
    for q in (-1, 1):
        e = head + turn(0.108, 0.048 * q, 0.012)
        b.blob(glow_hot if light > 0.3 else STONE[3], e, (0.022, 0.028, 0.016))
    if light > 0.3:
        n = turn(1, 0, 0.0)
        mid = up(0.318, 0.0, 1.0)
        for k in range(2):                                                    # the word they wrote on it
            pts = [mid + (turn(0, 1, 0) * math.cos(a) + turn(0, 0, 1) * math.sin(a)) * (0.095 - 0.045 * k) + n * 0.012 for a in [i / (4 if k else 10) * math.tau + 0.4 for i in range(5 if k else 11)]]
            P.strand(b, glow_hot, pts, [0.013] * len(pts), tip=False)
    if flags > 0:
        ring = [up(0.02 + 0.28 * math.cos(a), 0.33 * math.sin(a), 1.26 - 0.09 * math.cos(a)) for a in [k / 18 * math.tau for k in range(19)]]
        P.strand(b, iron, ring, [0.04] * 19, tip=False)
        for q in (-1, 1):
            b.blob(gold, up(0.25, 0.17 * q, 1.2), (0.035, 0.035, 0.035))
        for n_, (x, w, top, low) in enumerate(((0.32, 0.105, 1.27, 0.62), (-0.36, 0.17, 1.33, 0.5))):     # a banner in front, a longer one behind
            sg = 1 if x > 0 else -1
            rows = []
            for r in range(6):
                f = r / 5
                wave = 0.035 * math.sin(sway * math.tau - f * 4 + n_) * f
                rows.append([up(x + sg * 0.035 * math.sin(f * 3) + wave, y * w * (1 - 0.12 * f), top + (low - top) * f - (0.07 * (1 - abs(y)) if r == 5 else 0)) for y in (-1, -0.5, 0, 0.5, 1)])
            vs = [p for row in rows for p in row]
            P.sheet(b, team, vs, [[r * 5 + k, r * 5 + k + 1, r * 5 + k + 6, r * 5 + k + 5] for r in range(5) for k in range(4)])
            P.strand(b, gold, rows[-1], [0.013] * 5, tip=False)


def build(light=1.0, stone=None, sway=0.0, **pose):
    with b.rebuild("all"):
        out, lights, up, turn, head = stones(light=light, sway=sway, **pose)
        for k, s in enumerate(out):
            rock(s[0], s[1], s[2], s[3], s[4], s[5], s[6], light)
        for p, q in lights:
            spark(p, q, light)
        dress(up, turn, head, light, sway)
        for q in (0, 1):                                                      # bands of paint round its forearms
            at, size, _, _, along, *_ = out[-7 + 7 * q - 4] if False else [s for s in out if s[2] in (80, 82)][q]
            ax, ay, az = frame(along)
            P.strand(b, team_paint, [V(at) + az * 0.06 + (ax * math.cos(a) + ay * math.sin(a)) * 0.143 for a in [i / 14 * math.tau for i in range(15)]], [0.022] * 15, tip=False)
        if stone is not None:
            boulder(stone[0], stone[1], stone[2] if len(stone) > 2 else 0.0)


def stand_pose():
    build(lean=0.1)


def walk_pose(t):
    a = t * math.tau
    feet = {}
    for q in (L, R):
        w = a + (0 if q == L else math.pi)
        feet[q] = (V((0.02 + 0.2 * math.cos(w), 0.18 * q, 0.0)), 0.12 * max(math.sin(w), 0.0))
    s = math.cos(a)
    build(lean=0.16, twist=0.12 * s, bob=-0.03 + 0.03 * abs(math.sin(a)), feet=feet, sway=t,
          hands={L: V((0.24 - 0.2 * s, 0.58, 0.6)), R: V((0.24 + 0.2 * s, -0.58, 0.6))}, nod=0.2)


HEAVE = [   # lean, bob, hands (x, half apart, z), boulder (x, z, size), nod
    (0.1, 0.0, None, None, 0.0),
    (0.62, -0.12, (0.6, 0.36, 0.42), None, 0.6),
    (0.92, -0.2, (0.72, 0.25, 0.1), (0.76, 0.06, 0.24), 0.9),             # in up to the wrists
    (0.45, -0.1, (0.62, 0.26, 0.72), (0.66, 0.74, 0.25), 0.3),
    (-0.05, 0.0, (0.28, 0.27, 1.6), (0.28, 1.68, 0.26), -0.2),
    (-0.34, -0.04, (-0.12, 0.27, 1.72), (-0.16, 1.8, 0.26), -0.4),        # right back under it
    (0.42, 0.0, (0.78, 0.3, 1.3), None, 0.4),                             # away
    (0.78, -0.08, (0.78, 0.36, 0.62), None, 0.8),
    (0.72, -0.1, (0.66, 0.42, 0.42), None, 0.7),
    (0.5, -0.06, (0.5, 0.48, 0.46), None, 0.4),
    (0.28, -0.02, (0.34, 0.53, 0.54), None, 0.2),
    (0.15, 0.0, (0.25, 0.55, 0.6), None, 0.05)]


def attack_pose(t):
    k = int(round(t * len(HEAVE)))
    lean, bob, hands, stone, nod = HEAVE[k]
    build(lean=lean, bob=bob, nod=nod, sway=k * 0.17, stone=None if stone is None else (V((stone[0], 0, stone[1])), stone[2], 0.3 * k),
          hands=None if hands is None else {q: V((hands[0], hands[1] * q, hands[2])) for q in (L, R)})


def death_pose(t, facing=0):
    """The light flares, and goes, hands and feet first; and each stone, let go of, drops where it was, bounces and rolls."""
    with b.rebuild("all"):
        out, lights, up, turn, head = stones(lean=0.1 - 0.25 * min(t / 0.2, 1.0), nod=-0.4 * min(t / 0.2, 1.0))
        rng = random.Random(4)
        shudder = 0.012 * math.sin(t * 90) if t < 0.25 else 0.0
        order = sorted(range(len(out)), key=lambda k: -(V(out[k][0]) - V((0, 0, 0.95))).length)
        when = {k: 0.14 + 0.2 * i / len(out) for i, k in enumerate(order)}      # the far ones first
        for k, s in enumerate(out):
            at, size = V(s[0]), s[1]
            go = t - when[k]
            low = min(size) * 0.8
            push = V((at.x, at.y, 0)) * rng.uniform(0.5, 1.0) + V((rng.uniform(-0.18, 0.18), rng.uniform(-0.18, 0.18), 0))
            wobble, along, light = rng.uniform(-3, 3), V(s[4]).normalized(), 1.0
            if go > 0:
                fall = math.sqrt(max(at.z - low, 0.0) / 5.2)                  # how long it takes to reach the ground
                light = 0.6 if go < 0.05 else (0.2 if go < 0.14 else 0.0)
                f = min(go / max(fall, 0.02), 1.0)
                z = at.z - (at.z - low) * f * f
                if f >= 1.0:
                    b1 = min((go - fall) / 0.16, 1.0)
                    z = low + 0.12 * at.z * 4 * b1 * (1 - b1)
                spread = min(go / (fall + 0.25), 1.0)
                spread = 1 - (1 - spread) ** 2
                at = V((at.x + push.x * spread, at.y + push.y * spread, z))
                c, q = math.cos(wobble * spread * 0.5), math.sin(wobble * spread * 0.5)
                along = V((along.x * c + along.z * q, along.y, along.z * c - along.x * q))
            else:
                at = at + V((shudder, -shudder, 0))
            rock(at, size, s[2], s[3], along, s[5], s[6], light)
        for p, q in lights:
            gone = min(max((t - 0.12) / 0.16, 0.0), 1.0)
            if gone < 1:
                spark(p, q, (1.0 + 0.5 * math.sin(t * 40)) * (1 - gone))
        if t < 0.3:
            dress(up, turn, head, 1.0 if t < 0.2 else 0.0, flags=0)
        f = min(max((t - 0.2) / 0.45, 0.0), 1.0)                              # the banner comes down last, over the top of it
        z = 1.3 - 0.93 * f * f
        flat = f ** 2
        vs = []
        for r in range(6):
            for y in (-1, -0.5, 0, 0.5, 1):
                g = r / 5
                vs.append(V((0.3 - 0.1 * flat - (0.0 + 0.62 * g) * flat, y * 0.15 + 0.06 * flat, z - 0.62 * g * (1 - flat) + 0.05 * math.sin(g * 6 + y) * flat + 0.05 * flat)))
        P.sheet(b, team, vs, [[r * 5 + k, r * 5 + k + 1, r * 5 + k + 6, r * 5 + k + 5] for r in range(5) for k in range(4)])
        if 0.12 < t < 0.6:                                                    # and what was in it gets out
            f = (t - 0.12) / 0.48
            for k in range(7):
                a = k * 2.4 + f * 3
                p = V((0.28 * f * math.cos(a), 0.28 * f * math.sin(a), 1.0 + 0.75 * f + 0.1 * (k % 3)))
                b.blob(glow_hot, p, (0.055 * (1 - f),) * 3)


def roll_pose(t):
    with b.rebuild("all"):
        boulder(V((0, 0, 0.95)), 0.95, t * math.tau)


stand_pose()
P.render(b, "golem")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "golem_walk", 8, walk_pose)
P.render_anim(b, "golem_attack", 12, attack_pose)
P.render_anim(b, "golem_death", 12, death_pose)
P.render_anim(b, "boulder_roll", 8, roll_pose)
print("DONE")
