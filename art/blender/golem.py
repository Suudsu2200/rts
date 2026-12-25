"""Runestone Golem: a heap of quarry stone that the wizards talked into standing up. No two of its rocks touch;
what holds them together is the light in between, which is the only light there is on it: the stones themselves
are plain and weathered. It's built to be read from above: all its weight is up top, in the shoulders and the arms, and
that's the pale part of it; it gets darker and plainer on the way down, so nothing below competes. Whose it is, is
painted across the tops of its shoulders, its back and its forearms.

It throws what it stands on: it digs a fist into the ground, comes up with a boulder that's already glowing, winds
back with it in one hand, and lets fly.

Renders the standing sprite plus four sheets:
  golem_walk    8 frames
  golem_attack  12 frames: down (1), a fist in the ground (2), up with it (3), back with it (4), wound right round
                behind it (5), let go (6), following it through (7, 8), and straightening up (9 to 11)
  golem_death   18 frames: the light goes out of it, from the outside in; it stands there, dead; and it comes apart a
                stone at a time, each of them rolling a little way
  boulder_roll  8 frames, looping: the boulder by itself, rolling the way it faces (golem_stone.gd)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/golem.py -- --frame 256
"""
import math
import os
import random
import sys

import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
V = Vector
TONES = np.array(((0.072, 0.074, 0.088), (0.145, 0.147, 0.165), (0.40, 0.375, 0.325), (0.2, 0.195, 0.195)))    # legs; chest and arms; what's seen first; fists
STONE = [C.material("golem_stone_%d" % i, tuple(c), rough=0.95) for i, c in enumerate(TONES)]
paint = C.material("golem_paint", (1, 1, 1), rough=0.8, team=True)
glow = C.material("golem_glow", (0.2, 0.035, 0.7), rough=0.8, emit=0.95)
glow_hot = C.material("golem_glow_hot", (0.46, 0.17, 1.0), rough=0.7, emit=1.15)
glow_low = C.material("golem_glow_low", (0.2, 0.08, 0.42), rough=0.5, emit=0.5)
socket = C.material("golem_socket", (0.012, 0.01, 0.02), rough=1.0)
VIOLET = (0.26, 0.05, 0.85)
SPILL = 0.11                                                                   # how far over a stone the light from a gap reaches
b = C.Builder("golem")
HIP_Z = 0.6


# --- Stone ------------------------------------------------------------------------------------
# Each is a solid cut out by flat planes, then weathered: its corners rounded over and chipped, its edges rubbed pale
# here and there, its faces mottled. Nothing glows on a stone: all the light is in the gaps between them.

def planes(seed, square):
    """The cuts that make a stone: a rough block with its corners knocked off (square), or a boulder."""
    rng = random.Random(seed)
    out = []
    if square:
        for k in range(3):
            for sg in (-1, 1):
                n = [rng.uniform(-0.26, 0.26) for _ in range(3)]
                n[k] = sg
                out.append((np.array(n) / np.linalg.norm(n), rng.uniform(0.8, 1.0)))
        for q in np.ndindex(2, 2, 2):
            n = np.array(q) * 2.0 - 1.0 + np.array([rng.uniform(-0.55, 0.55) for _ in range(3)])
            out.append((n / np.linalg.norm(n), rng.uniform(0.98, 1.3)))
    else:
        for k in range(15):
            h = 1 - 2 * (k + 0.5) / 15
            a = k * 2.39996 + rng.uniform(-0.3, 0.3)
            q = math.sqrt(1 - h * h)
            n = np.array((q * math.cos(a), q * math.sin(a), h))
            out.append((n, rng.uniform(0.84, 0.98)))
    return out


def ball(level):
    p = (1 + math.sqrt(5)) / 2
    vs = [np.array(v) / math.hypot(1, p) for v in ((-1, p, 0), (1, p, 0), (-1, -p, 0), (1, -p, 0), (0, -1, p), (0, 1, p), (0, -1, -p), (0, 1, -p), (p, 0, -1), (p, 0, 1), (-p, 0, -1), (-p, 0, 1))]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    for _ in range(level):
        mid, out = {}, []

        def m(i, j):
            k = (min(i, j), max(i, j))
            if k not in mid:
                mid[k] = len(vs)
                vs.append((vs[i] + vs[j]) / np.linalg.norm(vs[i] + vs[j]))
            return mid[k]
        for x, y, w in fs:
            q, r, t = m(x, y), m(y, w), m(w, x)
            out += [(x, q, t), (y, r, q), (w, t, r), (q, r, t)]
        fs = out
    return np.array(vs), np.array(fs)


def noise(p, seed):
    """Smooth noise, -1 to 1, at each of p."""
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for q in np.ndindex(2, 2, 2):
        c = i + np.array(q)
        h = np.sin(c[:, 0] * 127.1 + c[:, 1] * 311.7 + c[:, 2] * 74.7 + seed * 19.19) * 43758.5453
        out = out + (h - np.floor(h)) * np.prod(np.where(np.array(q) == 1, f, 1 - f), 1)
    return out * 2 - 1


BALLS = {}
SOLIDS = {}


def solid(seed, square=True, cuts=(), level=4):
    """Its corners and triangles; and for each triangle how light it is, which way the face it's on looks, how far in
    from that face's edge it is, and a blotch of noise. Worked out once."""
    key = (seed, square, tuple(cuts), level)
    if key not in SOLIDS:
        ps = planes(seed, square) + [(np.array(n) / np.linalg.norm(n), d) for n, d in cuts]
        N, D = np.array([p[0] for p in ps]), np.array([p[1] for p in ps])
        mid = np.zeros(3)                                                      # somewhere well inside it
        for _ in range(60):
            gap = D - N @ mid
            k = gap.argmin()
            if gap[k] > 0.33:
                break
            mid = mid - N[k] * 0.04
        if level not in BALLS:
            BALLS[level] = ball(level)
        dirs, tris = BALLS[level]

        def reach(u):
            along = np.maximum(u @ N.T, 1e-6)
            return (D - N @ mid) / along
        r = reach(dirs)
        two = np.sort(r, 1)[:, :2]
        edge = (two[:, 1] - two[:, 0]) / two[:, 0]                             # 0 right on an edge
        far = np.power(np.power(r, -26.0).sum(1), -1 / 26.0)                    # rounds the edges over
        at = dirs * far[:, None]
        chip = np.clip(noise(at * 4.2, seed) - 0.12, 0, 1) * np.clip(1 - edge / 0.22, 0, 1)
        far = far * (1 - 0.16 * chip + 0.014 * noise(at * 5.0, seed + 5) + 0.007 * noise(at * 13.0, seed + 9))
        pts = dirs * far[:, None] + mid
        c = pts[tris].mean(1)
        e = edge[tris].mean(1)
        u = c - mid
        face = N[reach(u / np.linalg.norm(u, axis=1)[:, None]).argmin(1)]
        blotch = noise(c * 2.3, seed + 3)
        light = 1.0 + 0.16 * blotch + 0.13 * noise(c * 8.0, seed + 4) + 0.1 * noise(c * 21.0, seed + 6)
        light = light * (1 + 0.55 * np.clip(1 - e / 0.1, 0, 1) * np.clip(0.35 + noise(c * 3.4, seed + 7), 0, 1))    # rubbed pale
        SOLIDS[key] = pts, tris, light, face, e, noise(c * 3.4, seed + 8)
    return SOLIDS[key]


def frame(z, roll=0.0):
    """Three axes with the third along z."""
    z = V(z).normalized()
    x = V((1, 0, 0)) if abs(z.x) < 0.9 else V((0, 1, 0))
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    c, s = math.cos(roll), math.sin(roll)
    return x * c + y * s, y * c - x * s, z


def rock(at, size, seed, tone=1, along=(0, 0, 1), roll=0.0, square=True, cuts=(), painted=None, over=0.8, lights=(), bright=1.0, move=None):
    """One stone: size is its half-widths across, across and along. painted: which way its painted faces look.
    lights: what's glowing near it (where, how big), which it's lit up by where it looks into the gap.
    move: takes its corners and gives back where they've got to."""
    pts, tris, light, face, edge, rub = solid(seed, square, cuts, 4 if max(size) > 0.17 else 3)
    m = np.array([tuple(a) for a in frame(along, roll)]).T
    vs = (pts * np.array(size)) @ m.T + np.array(tuple(V(at)))
    team = np.zeros(len(tris), bool)
    if painted is not None:                                                    # brushed on, and rubbed off again toward the edges
        way = (face / np.array(size)) @ m.T
        way /= np.linalg.norm(way, axis=1)[:, None]
        team = (way @ np.array(tuple(V(painted).normalized())) > over) & (edge + 0.2 * rub > 0.2) & (rub > -0.7)
    if move is not None:
        vs = move(vs)
    if hasattr(b, "mesh"):
        c = vs[tris].mean(1)
        n = np.cross(vs[tris[:, 1]] - vs[tris[:, 0]], vs[tris[:, 2]] - vs[tris[:, 0]])
        n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12
        lit = np.zeros(len(tris))
        for p, r in lights:
            r = np.array(r if hasattr(r, "__len__") else (r, r, r))
            to = np.array(tuple(V(p))) - c
            away = np.linalg.norm(to / r, axis=1)
            near = np.clip(1 - (away - 0.95) * r.min() / SPILL, 0, 1) ** 2
            lit += near * np.clip((to * n).sum(1) / (np.linalg.norm(to, axis=1) + 1e-9) + 0.55, 0, 1)
        lit = np.where(team, 0, np.clip(lit, 0, 1)) * min(max(bright, 0.0), 1.0)
        base = np.where(team[:, None], 0.52, TONES[tone][None]) * light[:, None] ** np.where(team, 1.5, 1.0)[:, None]
        b.mesh(vs, tris, base + (np.array(VIOLET) - base) * 0.9 * lit[:, None], team, 0.95, 1.25 * lit)
    else:
        P.sheet(b, STONE[tone], [V(p) for p in vs], [list(map(int, f)) for f in tris])


def spark(p, r, light):
    """The light between two stones: a small hot lump of it, well down in the gap. (The stones round it do the rest.)"""
    if light > 0.05:
        r = r if hasattr(r, "__len__") else (r, r, r)
        b.blob(glow_hot if light > 0.5 else glow_low, V(p), tuple(0.74 * q * (0.5 + 0.5 * min(light, 1.2)) for q in r))


CLEFT = ((0.25, 1.0, 0.45), (1.0, -0.35, 0.5))                                 # how a boulder's split


def boulder(at, r, roll=0.0):
    """Four pieces of one, held together the way the Golem is."""
    along = (math.sin(roll), 0.0, math.cos(roll))
    for k, (i, j) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        cuts = tuple((tuple(c * s for c in n), -0.1) for n, s in zip(CLEFT, (i, j)))
        rock(at, (r, r, r), 77, (2, 1, 1, 2)[k], along, square=False, cuts=cuts, lights=((at, r * 0.72),))
    spark(at, r * 0.95, 1.0)


# --- The figure -------------------------------------------------------------------------------

L, R = P.L, P.R


SPLIT = (0.25, 1.0, 0.4)                                                        # the way its chest is split
SHAPES = {8: dict(cuts=((SPLIT, -0.115),)), 9: dict(cuts=((tuple(-c for c in SPLIT), -0.115),))}     # stone: how it's cut
PAINT = {62: ((0.1, 0.55, 0.9), 0.72), 60: ((0.1, -0.55, 0.9), 0.72), 12: ((-0.35, 0, 1.0), 0.72)}   # stone: which side
FOREARM = (80, 82)


def stones(lean=0.0, twist=0.0, bob=0.0, hands=None, feet=None, nod=0.0):
    """Every stone in it as (where, half-widths, seed, tone, along, roll), and the lights between as (where, how big).
    Next to a pale stone there's always a dark one. lean tips the body forward from the hips; twist turns its shoulders."""
    c, s, ct, st = math.cos(lean), math.sin(lean), math.cos(twist), math.sin(twist)

    def up(x, y, z):
        x, y = x * ct - y * st, x * st + y * ct
        z -= HIP_Z
        return V((x * c + z * s, y, -x * s + z * c + HIP_Z + bob))

    def turn(x, y, z):
        return up(x, y, z) - up(0, 0, 0)
    out, lights = [], []
    hip = V((0, 0, HIP_Z + bob))
    out.append((hip, (0.16, 0.22, 0.11), 3, 0, (0.1, 0, 1), 0.0))
    for seed in (8, 9):                                                        # one great block, split down the middle
        out.append((up(0.03, 0, 1.08), (0.3, 0.38, 0.27), seed, 1, turn(0.12, 0, 1), 0.0))
    out.append((up(-0.13, 0.03, 1.46), (0.2, 0.27, 0.1), 12, 2, turn(-0.3, 0, 1), 0.0))
    lights += [(up(0.0, 0, 0.75), (0.17, 0.215, 0.085)), (up(0.03, 0, 1.08), (0.262, 0.15, 0.24)), (up(-0.09, 0.02, 1.33), (0.2, 0.28, 0.065))]
    head = up(0.36 + 0.03 * nod, 0, 1.33 - 0.1 * nod)
    out.append((head, (0.155, 0.16, 0.14), 21, 2, turn(0.25, 0, 1), 0.0))
    lights.append((up(0.25, 0, 1.27), 0.09))
    feet = feet or {L: (V((0.02, 0.19, 0.0)), 0.0), R: (V((0.02, -0.19, 0.0)), 0.0)}
    for q in (L, R):
        foot, lift = feet[q]
        ankle = foot + V((0, 0, 0.13 + lift))
        hp = hip + V((0, 0.17 * q, -0.06))
        knee = P.ik(hp, ankle, 0.24, 0.24, (1.0, 0.25 * q, 0.0))
        out.append((knee.lerp(ankle, 0.35) + V((0, 0, 0.02)), (0.135, 0.14, 0.15), 41 + q, 0, ankle - knee, 0.0))
        out.append((foot + V((0.05, 0, 0.06 + lift)), (0.19, 0.14, 0.065), 51 + q, 0, (0.05, 0, 1), 0.0))
        lights += [(hp.lerp(knee, 0.45), 0.075), (ankle, 0.085)]
    for q in (L, R):
        sh = up(0.0, 0.58 * q, 1.24)
        hand = V(hands[q]) if hands else up(0.2, 0.68 * q, 0.58)
        elbow = P.ik(sh, hand, 0.36, 0.42, (-0.7, 0.9 * q, -0.1))
        out.append((up(-0.02, 0.58 * q, 1.33), (0.2, 0.19, 0.17) if q == R else (0.24, 0.22, 0.2), 61 + q, 2, turn(0, 0.45 * q, 1), 0.0))
        out.append((sh.lerp(elbow, 0.68), (0.095, 0.095, 0.1), 71 + q, 0, elbow - sh, 0.0))
        out.append((elbow.lerp(hand, 0.52), (0.15, 0.155, 0.19), 81 + q, 1, hand - elbow, 0.0))
        d = (hand - elbow).normalized()
        out.append((hand + d * 0.1, (0.125, 0.125, 0.09), 91 + q, 3, d, 0.0))
        for j in (-1, 1):                                                      # two blunt fingers
            side = d.cross(V((0, q, 0.2))).normalized()
            out.append((hand + d * 0.225 + side * 0.07 * j + V((0, -0.03 * q, 0)), (0.05, 0.05, 0.055), 101 + j, 0, d + V((0, -0.35 * q, 0)), 0.0))
        lights += [(up(0.0, 0.41 * q, 1.22), (0.12, 0.1, 0.13)), (sh.lerp(elbow, 0.38), 0.085), (elbow.lerp(sh, 0.06), 0.092), (hand, 0.098)]
    return out, lights, up, turn, head


def lay(s, turn, lights=(), bright=1.0, move=None):
    """Puts down one of stones()'s."""
    more = dict(SHAPES.get(s[2], {}))
    if s[2] in PAINT:
        more.update(painted=turn(*PAINT[s[2]][0]), over=PAINT[s[2]][1])
    elif s[2] in FOREARM:
        more.update(painted=V((0, 1.0 if s[2] == 81 + L else -1.0, 0.6)), over=0.75)
    rock(s[0], s[1], 8 if s[2] == 9 else s[2], s[3], s[4], s[5], lights=lights, bright=bright, move=move, **more)


def eyes(turn, head, light):
    """Two slits, burning well down in the dark."""
    b.blob(socket, head + turn(0.132, 0, 0.052), (0.045, 0.13, 0.04), rot=(0, 0.5, 0))
    for q in (-1, 1):
        inner, outer = head + turn(0.17, 0.036 * q, 0.05), head + turn(0.142, 0.1 * q, 0.082)
        if light > 0.3:
            P.strand(b, glow_hot, [inner, inner.lerp(outer, 0.5), outer], [0.021, 0.025, 0.013], tip=False)


def build(light=1.0, stone=None, **pose):
    with b.rebuild("all"):
        out, lights, up, turn, head = stones(**pose)
        for s in out:
            lay(s, turn, lights, light)
        for p, r in lights:
            spark(p, r, light)
        eyes(turn, head, light)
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
    build(lean=0.16, twist=0.12 * s, bob=-0.03 + 0.03 * abs(math.sin(a)), feet=feet,
          hands={L: V((0.24 - 0.2 * s, 0.58, 0.6)), R: V((0.24 + 0.2 * s, -0.58, 0.6))}, nod=0.2)


HEAVE = [   # lean, twist (+: its right shoulder forward), bob, throwing hand, other hand, boulder (where, size), nod, stride
    (0.10, 0.0, 0.0, None, None, None, 0.0, 0.0),
    (0.48, 0.25, -0.12, (0.52, -0.42, 0.46), (0.22, 0.62, 0.6), None, 0.5, 0.06),
    (0.82, 0.42, -0.2, (0.66, -0.24, 0.1), (0.02, 0.78, 0.72), (0.70, -0.24, 0.05, 0.25), 0.8, 0.1),           # in up to the wrist
    (0.36, 0.05, -0.08, (0.52, -0.52, 0.78), (0.3, 0.66, 0.74), (0.57, -0.54, 1.02, 0.26), 0.2, 0.08),
    (-0.02, -0.45, 0.0, (0.02, -0.72, 1.36), (0.52, 0.42, 0.98), (0.0, -0.74, 1.62, 0.27), -0.2, 0.1),
    (-0.30, -0.95, -0.04, (-0.42, -0.62, 1.34), (0.72, 0.12, 1.2), (-0.50, -0.64, 1.58, 0.27), -0.3, 0.22),     # wound right round
    (0.40, 0.42, 0.0, (0.88, -0.12, 1.34), (-0.08, 0.72, 0.86), None, 0.4, 0.34),                               # away
    (0.76, 0.9, -0.08, (0.74, 0.32, 0.6), (-0.36, 0.56, 1.0), None, 0.8, 0.34),
    (0.70, 0.86, -0.1, (0.58, 0.36, 0.44), (-0.3, 0.6, 0.86), None, 0.7, 0.32),
    (0.48, 0.45, -0.06, (0.5, -0.02, 0.48), (-0.02, 0.62, 0.66), None, 0.4, 0.22),
    (0.27, 0.15, -0.02, (0.34, -0.42, 0.55), (0.18, 0.57, 0.6), None, 0.2, 0.1),
    (0.15, 0.0, 0.0, (0.24, -0.55, 0.6), (0.22, 0.55, 0.6), None, 0.05, 0.03)]


def attack_pose(t):
    k = int(round(t * len(HEAVE)))
    lean, twist, bob, right, left, stone, nod, stride = HEAVE[k]
    build(lean=lean, twist=twist, bob=bob, nod=nod, stone=None if stone is None else (V(stone[:3]), stone[3], 0.3 * k),
          hands=None if right is None else {R: V(right), L: V(left)},
          feet={L: (V((0.02 + stride, 0.18, 0)), 0.0), R: (V((0.02 - 0.6 * stride, -0.18, 0)), 0.0)})


DEATH = 1.75                                                                   # s (falls.gd has it too)
FRAMES = 18
# What lets go, in order: (which of stones(), which way it rolls, how far).
DROPS = [((18, 19, 20), (0.3, -1.0), 0.16), ((12, 13, 14), (0.5, 1.0), 0.14), ((17,), (0.7, -0.8), 0.2), ((11,), (-0.4, 1.0), 0.2), ((16,), (-0.8, -0.6), 0.18), ((10,), (0.9, 0.5), 0.2),
         ((15,), (-0.2, -1.0), 0.26), ((9,), (0.25, 1.0), 0.26), ((4,), (1.0, -0.15), 0.34), ((3,), (-1.0, 0.2), 0.42), ((2,), (0.35, 0.9), 0.26), ((1,), (0.1, -1.0), 0.26),
         ((0,), (-1.0, -0.3), 0.16), ((5,), (0.9, 0.6), 0.16), ((7,), (0.6, -0.9), 0.18), ((6,), (-0.3, 1.0), 0.08), ((8,), (-0.5, -1.0), 0.08)]


def tumbling(way, far, since):
    """How a stone that let go `since` s ago has got to where it is: straight down, then over and over along `way`."""
    way = np.array((*way, 0.0)) / math.hypot(*way)

    def move(vs):
        mid = vs.mean(0)
        high = max(vs[:, 2].min(), 0.0)
        down = math.sqrt(2 * high / 11.0)
        drift = 0.3 * far * min(since / max(down, 0.05), 1.0)                   # (it's nudged off as it goes)
        if since < down:
            return vs + way * drift - np.array((0, 0, 5.5 * since * since))
        k = 1 - (1 - min((since - down) / 0.38, 1.0)) ** 2
        size = 0.5 * (vs.max(0) - vs.min(0)).mean()
        a = k * far * 1.15 / size                                              # as far round as it's gone along
        x, y, z = np.cross((0, 0, 1.0), way)
        c, q = math.cos(a), math.sin(a)
        turn = c * np.eye(3) + q * np.array(((0, -z, y), (z, 0, -x), (-y, x, 0))) + (1 - c) * np.outer((x, y, z), (x, y, z))
        out = (vs - mid) @ turn.T + mid + way * (drift + 0.7 * far * k)
        hop = 0.05 * min(high, 1.0) * max(math.sin(min((since - down) / 0.13, 1.0) * math.pi), 0.0)
        out[:, 2] += hop - out[:, 2].min()                                     # it rolls on whatever part of it is lowest
        return out
    return move


def death_pose(t, facing=0):
    """The light stutters and goes, hands and feet first and the chest last. For a moment it stands there, a stack of
    stones. Then they let go, one after another, quicker and quicker; each drops, and rolls a little way."""
    now = t * DEATH
    with b.rebuild("all"):
        out, lights, up, turn, head = stones(lean=0.1 + 0.1 * min(now / 0.4, 1.0), nod=0.5 * min(now / 0.4, 1.0))
        far = [(V(p) - V((0, 0, 1.1))).length for p, _ in lights]
        alive = []
        for d in far:
            off = 0.4 - 0.3 * d / max(far)                                     # when this one goes out
            left = min(max((off - now) / 0.09, 0.0), 1.0)
            alive.append(left * (1.0 if now < 0.05 or int(now * 21) % 2 == 0 else 0.55))
        lit = [q for q, k in zip(lights, alive) if k > 0.05]
        level = max(alive)
        since = {}
        for i, (which, way, roll) in enumerate(DROPS):
            for k in which:
                since[k] = (now - (0.47 + 0.76 * (i / (len(DROPS) - 1)) ** 0.85), way, roll)
        for k, s in enumerate(out):
            gone, way, roll = since[k]
            if gone > 0:
                lay(s, turn, move=tumbling(way, roll, gone))
            else:
                lay(s, turn, lit, level)
        for (p, r), k in zip(lights, alive):
            spark(p, r, k)
        if since[4][0] <= 0:
            eyes(turn, head, 1.0 if now < 0.36 else 0.0)


def roll_pose(t):
    with b.rebuild("all"):
        boulder(V((0, 0, 0.95)), 0.95, t * math.tau)


stand_pose()
P.render(b, "golem")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "golem_walk", 8, walk_pose)
P.render_anim(b, "golem_attack", 12, attack_pose)
P.render_anim(b, "golem_death", FRAMES, death_pose)
P.render_anim(b, "boulder_roll", 8, roll_pose)
print("DONE")
