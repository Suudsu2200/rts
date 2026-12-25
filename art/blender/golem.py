"""Runestone Golem: a heap of quarry stone that the wizards talked into standing up. No two of its rocks touch;
what holds them together is the light in between, which is the only light there is on it: the stones themselves
are plain, cut square, pale next to dark, with a line round each. Whose it is, is painted across the tops of its
shoulders, its back and its forearms.

It throws what it stands on: it digs a fist into the ground, comes up with a boulder that's already glowing, winds
back with it in one hand, and lets fly.

Renders the standing sprite plus four sheets:
  golem_walk    8 frames
  golem_attack  12 frames: down (1), a fist in the ground (2), up with it (3), back with it (4), wound right round
                behind it (5), let go (6), following it through (7, 8), and straightening up (9 to 11)
  golem_death   12 frames: the light goes out of it, from the outside in, and it's a heap of stone again
  boulder_roll  8 frames, looping: the boulder by itself, rolling the way it faces (golem_stone.gd)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/golem.py -- --frame 256
"""
import itertools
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
TONES = ((0.05, 0.055, 0.075), (0.125, 0.13, 0.16), (0.36, 0.34, 0.30))          # dark, middling, pale
STONE = [C.material("golem_stone_%d" % i, c, rough=0.92) for i, c in enumerate(TONES)]
WORN = [C.material("golem_worn_%d" % i, c, rough=0.9) for i, c in enumerate(((0.075, 0.08, 0.105), (0.18, 0.185, 0.22), (0.47, 0.445, 0.395)))]
ink = C.material("golem_ink", (0.004, 0.004, 0.008), rough=1.0)
paint = C.material("golem_paint", (1, 1, 1), rough=0.8, team=True)
glow = C.material("golem_glow", (0.24, 0.05, 0.8), rough=0.6, emit=1.25)
glow_hot = C.material("golem_glow_hot", (0.62, 0.36, 1.0), rough=0.4, emit=1.5)
glow_low = C.material("golem_glow_low", (0.2, 0.08, 0.42), rough=0.5, emit=0.5)
INK = 0.021                                                                    # how thick the line round each stone is
b = C.Builder("golem")
HIP_Z = 0.6


# --- Stone ------------------------------------------------------------------------------------
# Each is a solid cut out by flat planes, so that it has faces and corners, with its edges worn pale and a dark line
# round it. Nothing's drawn on a stone: all the light is in the gaps between them.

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


SOLIDS = {}


def solid(seed, square=True, cuts=()):
    """Its corners, and its faces as (which corners, in order round it), worked out once."""
    key = (seed, square, tuple(cuts))
    if key not in SOLIDS:
        ps = planes(seed, square) + [(np.array(n) / np.linalg.norm(n), d) for n, d in cuts]
        N, D = np.array([p[0] for p in ps]), np.array([p[1] for p in ps])
        pts = []
        for i, j, k in itertools.combinations(range(len(ps)), 3):
            m = N[[i, j, k]]
            if abs(np.linalg.det(m)) > 1e-4:
                p = np.linalg.solve(m, D[[i, j, k]])
                if (N @ p <= D + 1e-6).all() and all(np.linalg.norm(p - o) > 0.03 for o in pts):
                    pts.append(p)
        pts = np.array(pts)
        faces = []
        for n, d in ps:
            on = [i for i, p in enumerate(pts) if abs(n @ p - d) < 0.035]
            if len(on) > 2:
                mid = pts[on].mean(0)
                u = pts[on[0]] - mid
                w = np.cross(n, u)
                faces.append(sorted(on, key=lambda i: math.atan2((pts[i] - mid) @ w / np.linalg.norm(w), (pts[i] - mid) @ u / np.linalg.norm(u))))
        SOLIDS[key] = pts, faces
    return SOLIDS[key]


def frame(z, roll=0.0):
    """Three axes with the third along z."""
    z = V(z).normalized()
    x = V((1, 0, 0)) if abs(z.x) < 0.9 else V((0, 1, 0))
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    c, s = math.cos(roll), math.sin(roll)
    return x * c + y * s, y * c - x * s, z


def rock(at, size, seed, tone=1, along=(0, 0, 1), roll=0.0, square=True, cuts=(), painted=None, over=0.8):
    """One stone: size is its half-widths across, across and along. painted: which way its painted faces look."""
    pts, faces = solid(seed, square, cuts)
    m = np.array([tuple(a) for a in frame(along, roll)]).T
    at = np.array(tuple(V(at)))
    vs = (pts * np.array(size)) @ m.T + at
    mid = vs.mean(0)
    normals, sides = [], []
    for f in faces:
        n = np.zeros(3)
        for i, j in zip(f, f[1:] + f[:1]):
            n += np.cross(vs[i] - mid, vs[j] - mid)
        n /= np.linalg.norm(n)
        if n @ (vs[f].mean(0) - mid) < 0:
            n, f = -n, f[::-1]
        normals.append(n)
        sides.append(f)
    corners = [V(p) for p in vs]
    way = None if painted is None else np.array(tuple(V(painted).normalized()))
    for f, n in zip(sides, normals):
        P.sheet(b, STONE[tone], corners, [f])
        if way is not None and n @ way > over and sum(np.linalg.norm(np.cross(vs[i] - vs[f[0]], vs[j] - vs[f[0]])) for i, j in zip(f[1:], f[2:])) > 0.028:                  # a patch of paint, inside its edges
            c = vs[f].mean(0) + n * 0.006
            P.sheet(b, paint, [V(c + (vs[i] - vs[f].mean(0)) * 0.7) for i in f], [list(range(len(f)))])
    seen = set()
    r = min(0.011, 0.075 * min(size))
    for f in sides:                                                            # its edges, worn
        for i, j in zip(f, f[1:] + f[:1]):
            if (min(i, j), max(i, j)) not in seen:
                seen.add((min(i, j), max(i, j)))
                b.cone(WORN[tone], corners[i], corners[j], r, verts=5, radius2=r)
    if hasattr(b, "ink"):
        out = []
        for i, p in enumerate(vs):
            ns = [n for f, n in zip(sides, normals) if i in f]
            way = np.sum(ns, 0)
            way /= np.linalg.norm(way)
            out.append(V(p + way * INK / max(min(way @ n for n in ns), 0.45)))
        b.ink(ink, out, sides)


def spark(p, r, light):
    """The light between two stones: a lump of it, that they're both half sunk in."""
    if light > 0.05:
        r = r if hasattr(r, "__len__") else (r, r, r)
        b.blob(glow if light > 0.5 else glow_low, V(p), tuple(q * (0.5 + 0.5 * min(light, 1.2)) for q in r))


CLEFT = ((0.25, 1.0, 0.45), (1.0, -0.35, 0.5))                                 # how a boulder's split


def boulder(at, r, roll=0.0):
    """Four pieces of one, held together the way the Golem is."""
    along = (math.sin(roll), 0.0, math.cos(roll))
    for k, (i, j) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))):
        cuts = tuple((tuple(c * s for c in n), -0.1) for n, s in zip(CLEFT, (i, j)))
        rock(at, (r, r, r), 77, (2, 1, 1, 2)[k], along, square=False, cuts=cuts)
    spark(at, r * 0.8, 1.0)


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
        out.append((knee.lerp(ankle, 0.35) + V((0, 0, 0.02)), (0.135, 0.14, 0.15), 41 + q, 2, ankle - knee, 0.0))
        out.append((foot + V((0.05, 0, 0.06 + lift)), (0.19, 0.14, 0.065), 51 + q, 0, (0.05, 0, 1), 0.0))
        lights += [(hp.lerp(knee, 0.45), 0.085), (ankle + V((0, 0, 0.0)), 0.09)]
    for q in (L, R):
        sh = up(0.0, 0.58 * q, 1.24)
        hand = V(hands[q]) if hands else up(0.2, 0.68 * q, 0.58)
        elbow = P.ik(sh, hand, 0.36, 0.42, (-0.7, 0.9 * q, -0.1))
        out.append((up(-0.02, 0.58 * q, 1.33), (0.2, 0.19, 0.17) if q == R else (0.24, 0.22, 0.2), 61 + q, 2, turn(0, 0.45 * q, 1), 0.0))
        out.append((sh.lerp(elbow, 0.68), (0.095, 0.095, 0.1), 71 + q, 0, elbow - sh, 0.0))
        out.append((elbow.lerp(hand, 0.52), (0.15, 0.155, 0.19), 81 + q, 1, hand - elbow, 0.0))
        d = (hand - elbow).normalized()
        out.append((hand + d * 0.1, (0.125, 0.125, 0.09), 91 + q, 2, d, 0.0))
        for j in (-1, 1):                                                      # two blunt fingers
            side = d.cross(V((0, q, 0.2))).normalized()
            out.append((hand + d * 0.225 + side * 0.07 * j + V((0, -0.03 * q, 0)), (0.05, 0.05, 0.055), 101 + j, 0, d + V((0, -0.35 * q, 0)), 0.0))
        lights += [(up(0.0, 0.41 * q, 1.22), (0.12, 0.1, 0.13)), (sh.lerp(elbow, 0.38), 0.085), (elbow.lerp(sh, 0.06), 0.092), (hand, 0.098)]
    return out, lights, up, turn, head


def lay(s, turn):
    """Puts down one of stones()'s."""
    more = dict(SHAPES.get(s[2], {}))
    if s[2] in PAINT:
        more.update(painted=turn(*PAINT[s[2]][0]), over=PAINT[s[2]][1])
    elif s[2] in FOREARM:
        more.update(painted=V((0, 1.0 if s[2] == 81 + L else -1.0, 0.6)), over=0.75)
    rock(s[0], s[1], 8 if s[2] == 9 else s[2], s[3], s[4], s[5], **more)


def eyes(turn, head, light):
    for q in (-1, 1):
        b.blob(glow_hot if light > 0.3 else ink, head + turn(0.128, 0.068 * q, 0.07), (0.04, 0.042, 0.034))


def build(light=1.0, stone=None, **pose):
    with b.rebuild("all"):
        out, lights, up, turn, head = stones(**pose)
        for s in out:
            lay(s, turn)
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
            push = V((at.x, at.y, 0)) * rng.uniform(0.02, 0.3) + V((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), 0))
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
            lay((at, size, s[2], s[3], along, s[5]), turn)
        for p, r in lights:
            gone = min(max((t - 0.12) / 0.16, 0.0), 1.0)
            if gone < 1:
                spark(p, r, (1.0 + 0.5 * math.sin(t * 40)) * (1 - gone))
        if t < 0.3:
            eyes(turn, head, 1.0 if t < 0.2 else 0.0)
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
