"""The White Hart: the spirit of the wood, and it only comes when it's asked properly. A stag the size of a hay barn, made
of light: so white there's hardly a shadow on him. His antlers are two young trees in leaf, in the team colour, and in
flower. A new moon hangs between them.

He's meant to be the Baloth's opposite: long, light, and very quiet.

Renders the standing sprite plus five sheets:
  hart_walk    12 frames: long floating bounds. He comes down on his forefeet (0), gathers (2), goes (4), and hangs
               there (5 to 11). The game lifts him off the ground as he does it (hart.gd).
  hart_attack  9 frames: head round and down to his right (1, 2), the antlers raking across in front of him (3, 4),
               up and over to the left (5), and back (6 to 8)
  hart_leap    8 frames: down on his haunches (0, 1), away (2), over (3, 4), reaching for the ground (5), down (6), up (7)
  hart_call    10 frames: up on his hind legs with his head thrown back (3 to 6), and down with both forefeet (7)
  hart_emerge  72 frames, 320 px, 6 to a row, seen from in front only: he walks out of a tree. Whatever of him is still
               behind the bark (GATE) isn't drawn. His antlers are folded together to begin with, and open once they're out
  hart_death   16 frames: he looks up, begins to kneel, and comes apart into light from the tail forward. (The game sends
               a ghost of him off, and flowers come up where he was: hart.gd)

Render from the repo root:
    python3 art/soft/render.py hart.py --frame 256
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
import faedrel as F  # noqa: E402

C.reset_scene()
P.SPAN = 6.0
P.LOOK = 1.66
m = F.Mats()
V = Vector
fur = C.material("hart_fur", (0.58, 0.6, 0.65), rough=0.9)
fur_low = C.material("hart_fur_low", (0.24, 0.27, 0.36), rough=0.9)
horn = C.material("hart_antler", (0.62, 0.62, 0.66), rough=0.8, emit=0.3)
horn_hi = C.material("hart_antler_hi", (0.86, 0.88, 0.92), rough=0.75, emit=0.7)
hoof = C.material("hart_hoof", (0.06, 0.065, 0.085), rough=0.35)
dark = C.material("hart_dark", (0.02, 0.022, 0.035), rough=0.5)
moon = C.material("hart_moon", (0.72, 0.86, 1.0), rough=0.4, emit=1.25)
LEAF = [m.team, C.material("hart_leaf_mid", (0.42, 0.42, 0.42), rough=0.75, team=True), C.material("hart_leaf_low", (0.24, 0.24, 0.24), rough=0.75, team=True)]
petal = C.material("hart_petal", (0.72, 0.58, 0.68), rough=0.7, emit=0.1)
b = C.Builder("hart")
whole = b.tumble                                                               # (he only moves in hart_emerge)
PALE, SHADE, WARM = np.array((0.56, 0.6, 0.66)), np.array((0.13, 0.22, 0.5)), np.array((0.62, 0.6, 0.62))


def noise(p, seed):
    i = np.floor(p).astype(np.int64)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0.0
    for q in np.ndindex(2, 2, 2):
        c = i + np.array(q)
        h = np.sin(c[:, 0] * 127.1 + c[:, 1] * 311.7 + c[:, 2] * 74.7 + seed * 19.19) * 43758.5453
        out = out + (h - np.floor(h)) * np.prod(np.where(np.array(q) == 1, f, 1 - f), 1)
    return out * 2 - 1


def smooth(pts, n):
    """n points a stretch along a curve through all of pts (rows of any width)."""
    pts = np.array(pts, float)
    p = np.vstack([2 * pts[0] - pts[1], pts, 2 * pts[-1] - pts[-2]])
    out = []
    for i in range(1, len(p) - 2):
        for t in np.linspace(0, 1, n, endpoint=False):
            a, q, r, s = p[i - 1], p[i], p[i + 1], p[i + 2]
            out.append(0.5 * (2 * q + (r - a) * t + (2 * a - 5 * q + 4 * r - s) * t * t + (3 * q - a - 3 * r + s) * t ** 3))
    return np.array(out + [pts[-1]])


def tube(rows, around=20, n=5, seed=1, fall=1.0, tint=None, side=(0, 1, 0)):
    """A limb or a body: rows of (x, y, z, half width, half depth), skinned over smoothly. It's pale on top and goes
    blue in shadow below; fall: how much."""
    q = smooth(rows, n)
    at, wide, deep = q[:, :3], np.maximum(q[:, 3], 0.004), np.maximum(q[:, 4], 0.004)
    along = np.gradient(at, axis=0)
    along /= np.linalg.norm(along, axis=1)[:, None]
    side = np.array(side, float) - along * (along @ np.array(side, float))[:, None]
    side /= np.linalg.norm(side, axis=1)[:, None]
    up = np.cross(along, side)
    a = np.arange(around) / around * math.tau
    ring = at[:, None] + side[:, None] * (np.cos(a)[None, :, None] * wide[:, None, None]) + up[:, None] * (np.sin(a)[None, :, None] * deep[:, None, None])
    k, r = len(at), around
    vs = np.vstack([ring.reshape(-1, 3), at[:1] - along[:1] * wide[0] * 0.5, at[-1:] + along[-1:] * wide[-1] * 0.6])
    i, j = np.meshgrid(np.arange(k - 1), np.arange(r), indexing="ij")
    p, s = (i * r + j).ravel(), (i * r + (j + 1) % r).ravel()
    fs = [np.stack([p, s, p + r], 1), np.stack([s, s + r, p + r], 1)]
    e = np.arange(r)
    fs += [np.stack([e, np.full(r, k * r), (e + 1) % r], 1), np.stack([(k - 1) * r + e, (k - 1) * r + (e + 1) % r, np.full(r, k * r + 1)], 1)]
    fs = np.vstack(fs)
    c = vs[fs].mean(1)
    nm = np.cross(vs[fs[:, 1]] - vs[fs[:, 0]], vs[fs[:, 2]] - vs[fs[:, 0]])
    mid = at[np.clip(np.searchsorted(np.arange(k), np.minimum(fs[:, 0] // r, k - 1)), 0, k - 1)]
    nm *= np.sign((nm * (c - mid)).sum(1))[:, None]
    nm /= np.linalg.norm(nm, axis=1)[:, None] + 1e-12
    low = np.clip(0.45 - 0.75 * nm[:, 2], 0, 1) * fall
    col = PALE + (SHADE - PALE) * low[:, None] * 0.8
    col = col * (1 + 0.07 * noise(c * np.array((9.0, 14.0, 14.0)), seed) + 0.05 * noise(c * 27.0, seed + 1))[:, None]
    if tint is not None:
        col = tint(col, c, nm)
    b.mesh(vs, fs, np.clip(col, 0, 1), np.zeros(len(fs), bool), 0.85, 0.5, 0.0, 0.3)


class Mist:
    """Locks of a mane, drawn out to a point. They're gathered up here and laid down all at once."""

    def __init__(self):
        self.vs, self.fs, self.shade = [], [], []

    def lock(self, at, way, long, wide, face=(0, 0, 1), curl=0.1, shade=1.0):
        at, way, face = np.array(tuple(at)), np.array(tuple(V(way).normalized())), np.array(tuple(face), float)
        side = np.cross(way, face)
        side /= np.linalg.norm(side) + 1e-9
        up = np.cross(side, way)
        base, n = sum(len(v) for v in self.vs), 7
        f = np.linspace(0, 1, n)
        rib = at + way * (long * f)[:, None] + up * (long * curl * np.sin(f * 4.2))[:, None]
        w = wide * np.array((0.3, 0.85, 1.0, 0.85, 0.6, 0.34, 0.05))
        self.vs.append(np.vstack([rib, rib + side * w[:, None] - up * w[:, None] * 0.3, rib - side * w[:, None] - up * w[:, None] * 0.3]))
        for q in range(n - 1):
            for s in (1, 2):
                a, c = base + q, base + s * n + q
                self.fs += [(a, a + 1, c), (a + 1, c + 1, c)]
                self.shade += [shade] * 2

    def lay(self):
        if self.fs:
            n = len(self.fs)
            b.mesh(np.vstack(self.vs), np.array(self.fs), PALE * np.array(self.shade)[:, None], np.zeros(n, bool), 0.9, 0.5, 0.0, 0.2)


# --- Antlers ----------------------------------------------------------------------------------

def branches():
    """One antler (his left) from its root, as [points, radii] in the head's own space (x ahead, y left, z up), and where
    its leaves go: (where, which way, how long)."""
    limbs, leaves = [], []
    beam = [V((0, 0, 0)), V((-0.1, 0.13, 0.17)), V((-0.2, 0.32, 0.38)), V((-0.2, 0.55, 0.62)), V((-0.08, 0.72, 0.9)), V((0.1, 0.78, 1.16)), V((0.22, 0.72, 1.36))]
    limbs.append((beam, [0.072, 0.068, 0.058, 0.049, 0.038, 0.028, 0.013]))
    tines = [   # which joint of the beam, then the points out from it
        (1, [V((0.12, 0.05, 0.1)), V((0.3, 0.06, 0.24)), V((0.4, 0.03, 0.42))]),
        (2, [V((0.12, 0.08, 0.12)), V((0.28, 0.14, 0.32)), V((0.34, 0.12, 0.54))]),
        (3, [V((-0.1, 0.13, 0.08)), V((-0.16, 0.3, 0.24)), V((-0.14, 0.4, 0.44))]),
        (3, [V((0.12, 0.02, 0.17)), V((0.24, -0.04, 0.38))]),
        (4, [V((-0.12, 0.08, 0.13)), V((-0.2, 0.16, 0.36)), V((-0.18, 0.16, 0.54))]),
        (5, [V((-0.1, -0.03, 0.14)), V((-0.16, -0.08, 0.34))]),
        (5, [V((0.1, 0.1, 0.1)), V((0.18, 0.18, 0.26))])]
    rng = random.Random(3)
    for j, out in tines:
        pts = [beam[j]] + [beam[j] + o for o in out]
        r = (0.05, 0.046, 0.04, 0.034, 0.027, 0.02)[j] * 0.8
        limbs.append((pts, [r * (1 - 0.72 * k / (len(pts) - 1)) for k in range(len(pts))]))
        for k in range(1, len(pts)):
            d = (pts[k] - pts[k - 1]).normalized()
            for q in range(3 if k == len(pts) - 1 else 2):
                way = d + V((rng.uniform(-0.9, 0.9), rng.uniform(-0.9, 0.9), rng.uniform(-0.3, 0.8)))
                leaves.append((pts[k - 1].lerp(pts[k], rng.uniform(0.55, 1.0)), way, rng.uniform(0.17, 0.27)))
    for k in range(3, 7):
        for q in range(3 if k == 6 else 2):
            leaves.append((beam[k], V((rng.uniform(-1, 1), rng.uniform(-0.6, 1), rng.uniform(0, 1))), rng.uniform(0.18, 0.27)))
    return limbs, leaves


LIMBS, LEAVES = branches()


def antlers(put, grown=1.0, phase=1.0, spread=1.0):
    """put: takes a point of the head's space to the world."""
    zero = put(V((0, 0, 0)))
    for s in (-1, 1):
        def at(p):
            return put(V((p.x - 0.03, s * (p.y * spread + 0.06), p.z * (0.7 + 0.3 * spread) + 0.08)))
        for pts, radii in LIMBS:
            q = smooth([(*p, r) for p, r in zip(pts, radii)], 3)
            P.strand(b, horn, [at(V(p[:3])) for p in q], [float(p[3]) for p in q])
            P.strand(b, horn_hi, [at(V(p[:3])) + V((0.004, 0, 0.55 * float(p[3]))) for p in q[:-2]], [float(p[3]) * 0.6 for p in q[:-2]], tip=False)
        for k, (p, way, long) in enumerate(LEAVES):
            d = put(V((way.x, way.y * s, way.z))) - zero
            size = long * max(0.95 + 0.85 * (grown - 1.0), 0.02)
            F.blade(b, m.moss_light if k % 9 == 4 else LEAF[(0, 1, 0, 2, 1, 0, 2)[k % 7]], at(p), d, size, size * 0.4, face=(0.2, 0, 1), curl=0.15)
        for k in range(0, len(LEAVES), 7):                                      # blossom, and a light here and there
            p = at(LEAVES[k][0])
            for q in range(5):
                a = q * math.tau / 5
                F.blade(b, petal, p, (math.cos(a), math.sin(a), 0.5), 0.085 * grown, 0.036 * grown, face=(0, 0, 1))
            b.blob(m.glow, p + V((0, 0, 0.02)), (0.018,) * 3)
    if phase > 0.02:                                                            # the moon: a thin one, lying on its back
        n = 17
        rim = [put(V((0.02, 0.27 * math.cos(math.pi * (1 + k / (n - 1))), 0.92 * (0.7 + 0.3 * spread) + 0.27 * math.sin(math.pi * (1 + k / (n - 1)))))) for k in range(n)]
        P.strand(b, moon, rim, [(0.004 + 0.05 * math.sin(math.pi * k / (n - 1)) ** 1.3) * phase for k in range(n)], tip=False)


# --- The beast ---------------------------------------------------------------------------------

L, R = 1, -1
REST = {("f", L): (0.52, 0.0), ("f", R): (0.42, 0.0), ("h", L): (-0.62, 0.0), ("h", R): (-0.76, 0.0)}


def build(bob=0.0, pitch=0.0, fwd=0.0, head=(0.98, 0.0, 2.2), nod=-0.42, yaw=0.0, roll=0.0, feet=None, grown=1.0, phase=1.0, tail=0.0, flare=0.0, bent=None, spread=1.0, back=0.34):
    """pitch: nose up, about his hips. head: where the back of his skull is (it isn't carried by pitch). nod: which way his
    face points, up or down. feet: {(f or h, side): (x, lift)}. bent: hooves tucked under, {leg: how much}."""
    feet = {**REST, **(feet or {})}
    bent = bent or {}
    c, s = math.cos(pitch), math.sin(pitch)

    def T(x, y, z):
        x, z = x + 0.5, z - 1.25
        return V((x * c - z * s - 0.5 + fwd, y, x * s + z * c + 1.25 + bob))
    with b.rebuild("all"):
        mist = Mist()
        # Barrel: deep in the chest, tucked at the waist.
        rows = [((0.74, 1.38), 0.12, 0.17), ((0.62, 1.36), 0.2, 0.28), ((0.36, 1.37), 0.25, 0.32), ((0.0, 1.41), 0.245, 0.28), ((-0.34, 1.45), 0.215, 0.225), ((-0.62, 1.43), 0.225, 0.24), ((-0.84, 1.35), 0.12, 0.15)]
        tube([(*T(x, 0, z), w, d) for (x, z), w, d in rows], around=28, n=6, seed=2)
        # Neck and head.
        h = V(head)
        base = T(0.55, 0, 1.55)
        mid = base.lerp(h, 0.5) + V((-0.02, 0, -0.03)) + V((h.x - base.x, 0, 0)) * 0.12
        tube([(*T(0.4, 0, 1.45), 0.15, 0.2), (*base, 0.165, 0.23), (*mid, 0.12, 0.155), (*h, 0.092, 0.11)], around=22, n=6, seed=4)
        cy, sy, cn, sn, cr, sr = math.cos(yaw), math.sin(yaw), math.cos(nod), math.sin(nod), math.cos(roll), math.sin(roll)

        def turn(p):
            y, z = p.y * cr - p.z * sr, p.y * sr + p.z * cr
            x, z = p.x * cn - z * sn, p.x * sn + z * cn
            return V((x * cy - y * sy, x * sy + y * cy, z))

        def on(p):
            return h + turn(V(p))
        up = turn(V((0, 1, 0)))
        tube([(*on((-0.05, 0, 0.0)), 0.085, 0.1), (*on((0.07, 0, 0.02)), 0.102, 0.112), (*on((0.2, 0, -0.005)), 0.083, 0.09), (*on((0.34, 0, -0.03)), 0.056, 0.062), (*on((0.46, 0, -0.045)), 0.05, 0.05)], around=18, n=5, seed=6, side=tuple(up))
        b.blob(dark, on((0.495, 0, -0.03)), (0.034, 0.036, 0.028))
        for q in (L, R):
            b.blob(moon, on((0.155, 0.088 * q, 0.038)), (0.036, 0.02, 0.022))
            ear = on((-0.03, 0.09 * q, 0.05))
            F.blade(b, fur, ear, turn(V((-0.55, 1.0 * q, 0.35))), 0.27, 0.075, face=turn(V((0.8, 0, 0.6))), curl=0.1)
            F.blade(b, fur_low, ear + turn(V((0.012, 0, 0.004))), turn(V((-0.55, 1.0 * q, 0.35))), 0.2, 0.042, face=turn(V((0.8, 0, 0.6))), curl=0.1)
        # (back: they sweep back off his brow, out of the way of his face)
        antlers(lambda p: on((p.x * math.cos(back) - p.z * math.sin(back), p.y, p.x * math.sin(back) + p.z * math.cos(back))), grown, phase, spread)
        # A ruff down his throat and over his chest, like snow about to slide off a roof.
        rng = random.Random(9)
        for k in range(110):
            f = rng.random()
            spine = (h.lerp(mid, f * 2) if f < 0.5 else mid.lerp(base, f * 2 - 1)) if f < 0.86 else T(0.62, 0, 1.45)
            a = rng.uniform(-1.9, 1.9)
            w = 0.09 + 0.13 * f
            root = spine + V((0.75 * w * math.cos(a), w * math.sin(a), -0.02 if abs(a) < 1.4 else 0.05))
            long = (0.16 + 0.3 * f) * (1.0 - 0.28 * abs(a) / 1.9) * rng.uniform(0.8, 1.15)
            way = V((0.42 * math.cos(a) - 0.25 * flare, 0.42 * math.sin(a), -1.0 + 0.8 * flare)).normalized()
            mist.lock(root, way, long * 1.5, 0.075 + 0.04 * f, face=(math.cos(a), math.sin(a), 0.35), shade=rng.uniform(0.55, 1.1))
        for k in range(15):                                                    # and a crest along the top of his neck
            f = k / 14
            p = (h.lerp(mid, f * 2) if f < 0.5 else mid.lerp(base, f * 2 - 1))
            q = p + V((-0.07 - 0.07 * f, 0, 0.07 + 0.07 * f))
            y = 0.045 * (-1 if k % 2 else 1)
            mist.lock(q - V((0, 0, 0.03)), V((-0.8, y * 6, 0.1 + 0.3 * flare - 0.3 * f)), 0.5, 0.085, face=(0, 0, 1), curl=0.14)
        # And his edges, coming off him.
        for k in range(26):
            x, q = rng.uniform(-0.7, 0.4), rng.choice((-1, 1))
            mist.lock(T(x, 0.2 * q, 1.3 + rng.uniform(-0.08, 0.1)), V((-1.0, 0.25 * q, -0.35 + 0.5 * flare)), rng.uniform(0.35, 0.6), 0.07, face=(0, q, 0.4), curl=0.12)
        # Tail.
        t0 = T(-0.86, 0, 1.42)
        for k in range(9):
            y = (k - 4) * 0.02
            mist.lock(t0 + V((0, y, 0)), V((-0.9, y * 4, -0.55 + 1.1 * tail)), 0.5 + 0.06 * (k % 3), 0.06, face=(0, y * 8, 1), curl=-0.12)
        # Legs.
        for (end, q), (x, lift) in feet.items():
            tuck = bent.get((end, q), 0.0)
            foot = V((x + fwd * (0.0 if lift <= 0 else 1.0), 0.17 * q if end == "f" else 0.18 * q, 0.13 + max(lift, 0.0)))
            if end == "f":
                top = T(0.44, 0.17 * q, 1.3)
                knee = P.ik(top, foot, 0.56, 0.62, (1.0, 0.0, 0.1))
                tube([(*T(0.4, 0.13 * q, 1.42), 0.1, 0.17), (*top, 0.1, 0.15), (*top.lerp(knee, 0.55), 0.072, 0.09), (*knee, 0.056, 0.064), (*knee.lerp(foot, 0.5), 0.04, 0.045), (*foot, 0.045, 0.046), (*(foot + (foot - knee).normalized() * 0.1), 0.05, 0.05)], around=14, n=4, seed=11 + q, fall=0.8)
            else:
                top = T(-0.55, 0.16 * q, 1.32)
                hock = foot + V((-0.12 - 0.2 * tuck, 0, 0.55 - 0.46 * tuck))
                stifle = P.ik(top, hock, 0.37, 0.36, (1.0, 0.0, 0.0))
                tube([(*T(-0.58, 0.11 * q, 1.46), 0.13, 0.2), (*top, 0.13, 0.21), (*stifle, 0.095, 0.13), (*stifle.lerp(hock, 0.6), 0.055, 0.07), (*hock, 0.048, 0.06), (*hock.lerp(foot, 0.5), 0.038, 0.044), (*foot, 0.045, 0.046), (*(foot + (foot - hock).normalized() * 0.1), 0.05, 0.05)], around=14, n=4, seed=21 + q, fall=0.8)
            way = (foot - (knee if end == "f" else hock)).normalized()          # a small bright hoof, and a little feather over it
            b.cone(horn_hi, foot + way * 0.15, foot + way * 0.05, 0.066, verts=12, radius2=0.048, smooth=True)
            for k in range(5):
                a = k * 1.257
                mist.lock(foot + V((0.02 * math.cos(a), 0.02 * math.sin(a), 0.08)), V((0.35 * math.cos(a) - 0.3, 0.35 * math.sin(a), -1.0)), 0.15, 0.03, face=(math.cos(a), math.sin(a), 0.3))
        mist.lay()


def stand_pose():
    build()


STRIDE = [   # t, pitch, bob, head (x, z), nod, forefeet (x, lift), hind feet (x, lift), hind legs folded, mane lifted
    (0.00, -0.17, -0.04, (1.04, 2.02), -0.55, (0.72, 0.02), (-0.86, 0.72), 0.45, 0.6),      # his forefeet find the ground
    (0.10, -0.12, -0.12, (1.04, 1.98), -0.55, (0.44, 0.0), (-0.42, 0.42), 0.35, 0.25),
    (0.20, 0.03, -0.17, (1.02, 2.0), -0.5, (0.42, 0.22), (-0.22, 0.04), 0.0, 0.1),           # gathered: hind feet right under him
    (0.32, 0.27, 0.0, (0.98, 2.34), -0.28, (0.72, 0.78), (-0.72, 0.0), 0.0, 0.3),            # and away
    (0.45, 0.22, 0.05, (1.0, 2.36), -0.25, (0.9, 0.86), (-1.12, 0.42), 0.2, 0.6),
    (0.62, 0.06, 0.05, (1.04, 2.26), -0.32, (0.92, 0.74), (-1.16, 0.62), 0.35, 0.8),         # nothing under him at all
    (0.82, -0.1, 0.02, (1.06, 2.12), -0.45, (0.96, 0.36), (-1.0, 0.76), 0.45, 0.8)]


def walk_pose(t):
    """A bound: he's hardly on the ground, and in no hurry to come back to it."""
    rows = np.array([(k[0], k[1], k[2], *k[3], k[4], *k[5], *k[6], k[7], k[8]) for k in STRIDE])
    n = len(rows)
    i = int(np.searchsorted(rows[:, 0], t, side="right")) - 1
    a, q, r, s = (rows[(i + d) % n] for d in (-1, 0, 1, 2))
    t1 = rows[(i + 1) % n][0] + (1.0 if i + 1 == n else 0.0)
    f = (t - q[0]) / (t1 - q[0])
    v = 0.5 * (2 * q + (r - a) * f + (2 * a - 5 * q + 4 * r - s) * f * f + (3 * q - a - 3 * r + s) * f ** 3)
    _, pitch, bob, hx, hz, nod, fx, fl, bx, bl, tuck, flare = v
    fl, bl = max(fl, 0.0), max(bl, 0.0)
    build(bob=bob, pitch=pitch, head=(hx, 0, hz), nod=nod, feet={("f", L): (fx + 0.07, fl), ("f", R): (fx - 0.07, fl * 0.9), ("h", L): (bx + 0.05, bl), ("h", R): (bx - 0.06, bl * 0.92)},
          bent={("h", L): max(tuck, 0), ("h", R): max(tuck, 0)}, flare=flare, tail=0.2 + 0.6 * flare)


RAKE = [   # head (x, y, z), nod, yaw, roll, body forward, pitch, feet spread
    ((0.98, 0.0, 2.2), -0.42, 0.0, 0.0, 0.0, 0.0, 0.0),
    ((0.9, -0.14, 2.1), -0.55, -0.5, 0.2, -0.05, 0.03, 0.0),
    ((1.1, -0.3, 1.32), -1.15, -0.85, 0.3, 0.0, -0.07, 0.08),                   # down on his right, tines to the front
    ((1.14, -0.05, 1.08), -1.35, -0.2, 0.0, 0.12, -0.13, 0.2),                    # across
    ((1.12, 0.22, 1.2), -1.25, 0.65, -0.3, 0.12, -0.1, 0.2),
    ((1.08, 0.24, 1.78), -0.6, 0.9, -0.4, 0.06, 0.02, 0.14),                     # and up: whatever was there isn't now
    ((1.0, 0.12, 2.16), -0.3, 0.5, -0.2, 0.02, 0.03, 0.06),
    ((0.99, 0.04, 2.2), -0.36, 0.2, -0.05, 0.0, 0.01, 0.0),
    ((0.98, 0.0, 2.2), -0.42, 0.04, 0.0, 0.0, 0.0, 0.0)]


def attack_pose(t):
    head, nod, yaw, roll, fwd, pitch, out = RAKE[int(round(t * len(RAKE)))]
    build(head=head, nod=nod, yaw=yaw, roll=roll, fwd=fwd, pitch=pitch, bob=-0.25 * out, feet={("f", L): (0.52 + out, 0), ("f", R): (0.42 - 0.3 * out, 0), ("h", L): (-0.62 - 0.5 * out, 0), ("h", R): (-0.76, 0)}, flare=0.5 * out)


BOUND = [   # bob, pitch, head, nod, feet fl, fr, hl, hr (x, lift), tuck of the hind legs, flare
    (-0.16, -0.05, (1.02, 0, 1.78), -0.45, (0.5, 0), (0.42, 0), (-0.55, 0), (-0.62, 0), 0.0, 0.0),
    (-0.34, 0.1, (0.95, 0, 1.75), -0.25, (0.48, 0), (0.44, 0), (-0.46, 0), (-0.52, 0), 0.0, 0.0),
    (0.12, 0.5, (0.98, 0, 2.55), 0.1, (0.72, 1.05), (0.62, 0.95), (-0.95, 0.0), (-1.05, 0.0), 0.0, 0.4),
    (0.2, 0.2, (1.12, 0, 2.32), -0.15, (0.72, 0.82), (0.62, 0.76), (-1.1, 0.55), (-1.2, 0.5), 0.35, 0.7),
    (0.2, -0.04, (1.16, 0, 2.12), -0.3, (0.92, 0.7), (0.8, 0.66), (-1.05, 0.72), (-1.15, 0.7), 0.5, 0.7),
    (0.12, -0.3, (1.12, 0, 1.78), -0.5, (0.98, 0.12), (0.88, 0.08), (-0.9, 0.95), (-1.0, 0.95), 0.5, 0.5),
    (-0.3, -0.13, (1.12, 0, 1.5), -0.75, (0.62, 0), (0.52, 0), (-0.42, 0), (-0.5, 0), 0.0, -0.1),
    (-0.12, 0.0, (1.05, 0, 1.88), -0.5, (0.56, 0), (0.46, 0), (-0.55, 0), (-0.66, 0), 0.0, 0.0)]


def leap_pose(t):
    bob, pitch, head, nod, fl, fr, hl, hr, tuck, flare = BOUND[int(round(t * len(BOUND)))]
    build(bob=bob, pitch=pitch, head=head, nod=nod, feet={("f", L): fl, ("f", R): fr, ("h", L): hl, ("h", R): hr}, bent={("h", L): tuck, ("h", R): tuck}, flare=flare, tail=0.8 if hl[1] > 0 else 0.2)


CALL = [   # bob, pitch, head, nod, forefeet (x, lift), flare
    (0.0, 0.0, (0.98, 0, 2.2), -0.42, (0.5, 0), 0.0),
    (-0.12, 0.02, (1.02, 0, 1.82), -0.6, (0.5, 0), 0.0),
    (0.0, 0.32, (0.82, 0, 2.42), -0.1, (0.62, 0.7), 0.2),
    (0.02, 0.62, (0.5, 0, 2.78), 0.35, (0.66, 1.25), 0.5),
    (0.02, 0.7, (0.4, 0, 2.86), 0.55, (0.62, 1.42), 0.6),
    (0.02, 0.7, (0.38, 0, 2.86), 0.62, (0.66, 1.36), 0.6),
    (0.02, 0.6, (0.52, 0, 2.76), 0.3, (0.76, 1.2), 0.4),
    (-0.14, -0.08, (1.14, 0, 1.68), -0.8, (0.64, 0), -0.1),                       # down, both feet
    (-0.09, -0.03, (1.1, 0, 1.8), -0.66, (0.6, 0), 0.0),
    (-0.02, 0.0, (1.0, 0, 2.14), -0.48, (0.52, 0), 0.0)]


def call_pose(t):
    bob, pitch, head, nod, (fx, lift), flare = CALL[int(round(t * len(CALL)))]
    build(bob=bob, pitch=pitch, head=head, nod=nod, feet={("f", L): (fx + 0.05, lift), ("f", R): (fx - 0.05, lift * 0.9), ("h", L): (-0.55, 0), ("h", R): (-0.7, 0)}, flare=flare, tail=0.4 if lift > 0 else 0.0)


def death_pose(t, facing=0):
    """Nothing knocks him over. He lifts his head and looks up, starts to go down on his knees, and never gets there:
    from the tail forward he comes apart into light, and it drifts up off him. His antlers are the last to go."""
    bob, pitch, hx, hz, nod, fx, fl, gone = P.keyframes([
        (0.00, 0.0, 0.03, 1.0, 2.2, -0.3, 0.5, 0.0, 0.0),
        (0.14, -0.04, 0.05, 0.94, 2.36, 0.05, 0.5, 0.0, 0.14),                 # he feels it, and looks up
        (0.32, -0.1, -0.02, 0.92, 2.34, 0.18, 0.42, 0.0, 0.34),
        (0.55, -0.24, -0.16, 0.96, 2.14, 0.1, 0.26, 0.0, 0.6),
        (0.80, -0.36, -0.24, 1.0, 1.96, -0.05, 0.16, 0.0, 0.87),
        (1.00, -0.4, -0.26, 1.02, 1.9, -0.1, 0.14, 0.0, 1.1)], t)
    build(bob=bob, pitch=pitch, head=(hx, 0, hz), nod=nod, feet={("f", L): (fx + 0.06, fl), ("f", R): (fx - 0.06, fl)}, flare=0.25 + 0.5 * gone, tail=0.3, phase=1.0 - 0.6 * gone)
    if gone <= 0:
        return

    def share(c, seed):
        """How far gone each of these places is: tail first, feet before back, and raggedly."""
        when = 0.44 * np.clip((c[:, 0] + 1.3) / 2.5, 0, 1) + 0.16 * np.clip(c[:, 2] / 2.6, 0, 1) + 0.2 * (0.5 + 0.5 * noise(c * 3.1, seed)) + 0.06 * noise(c * 11.0, seed + 1)
        return np.clip((gone * 1.25 - when) / 0.5, 0, 1)
    kept = []
    for part in b.parts:
        if part[0] == 5:
            tris = part[2].copy()
            c = tris[:, 0] + (tris[:, 1] + tris[:, 2]) / 3
            k = share(c, 7)
            on = k < 0.98
            tris, c, k = tris[on], c[on], k[on]
            lift = k ** 1.5
            tris[:, 0] += np.stack([-0.35 * lift + 0.22 * lift * noise(c * 2.0, 3), 0.4 * lift * noise(c * 2.0, 4), lift * (0.95 + 0.6 * noise(c * 1.7, 5))], 1)
            tris[:, 1:] *= (1.0 - 0.45 * k)[:, None, None]
            colours, team, rough, emit, clear, rim = part[1]
            cold = np.array((0.34, 0.5, 0.72))
            kept.append((5, (colours[on] + (cold - colours[on]) * 0.7 * k[:, None], team[on], rough, emit, np.clip(k ** 0.7, 0, 0.97), rim), tris, *part[3:]))
            continue
        at = part[2][0] if part[0] == 3 else part[2][:3, 3]
        late = np.array((0.4, 0, 0.3)) if at[2] > 0.4 else 0.0                 # (antlers and leaves go last; hooves with their legs)
        k = float(share(np.array([at]) + late, 9 if at[2] > 0.4 else 7)[0])
        if k > 0.9:
            continue
        m2 = np.array(part[2])
        drift = np.array((-0.2 * k, 0.25 * k * math.sin(at[1] * 9 + at[0] * 5), (-0.7 if part[1].team else 0.55) * k * k))     # leaves fall; the rest goes up
        if part[0] == 3:
            m2[0] += drift
            m2[1:] *= 1.0 - 0.6 * k
        else:
            m2[:3, 3] += drift
            m2[:3, :3] *= 1.0 - 0.75 * k
        kept.append((part[0], part[1], m2, *part[3:]))
    b.parts = kept
    b._groups["all"] = kept


GATE = -2.76    # where the bark is, in units behind where he ends up (hart.gd DEEP)


def eased(keys, t):
    """People.keyframes, but he doesn't start and stop at every key: a smooth curve through them that never overshoots."""
    ts = [k[0] for k in keys]
    n = min(max(sum(1 for q in ts if q <= t) - 1, 0), len(ts) - 2)
    out = []
    for c in range(1, len(keys[0])):
        v = [k[c] for k in keys]
        d = [(v[q + 1] - v[q]) / (ts[q + 1] - ts[q]) for q in range(len(v) - 1)]
        m = [0.0] + [0.0 if d[q] * d[q + 1] <= 0 else 2 * d[q] * d[q + 1] / (d[q] + d[q + 1]) for q in range(len(d) - 1)] + [0.0]
        h = ts[n + 1] - ts[n]
        f = min(max((t - ts[n]) / h, 0.0), 1.0)
        out.append(v[n] * (1 + 2 * f) * (1 - f) ** 2 + m[n] * h * f * (1 - f) ** 2 + v[n + 1] * f * f * (3 - 2 * f) + m[n + 1] * h * f * f * (f - 1))
    return out


EMERGE = [   # when, where he is, how low his head is, how far his antlers are open, how far their leaves are out, his moon
    (0.00, -4.45, 1.0, 0.16, 0.0, 0.0), (0.15, -3.7, 1.0, 0.16, 0.0, 0.0),
    (0.27, -2.74, 0.92, 0.17, 0.0, 0.0), (0.37, -2.62, 0.62, 0.18, 0.06, 0.1),      # one hoof down in the grass; he stops, and looks
    (0.46, -2.38, 0.72, 0.2, 0.12, 0.2), (0.63, -1.6, 0.5, 0.3, 0.3, 0.4), (0.80, -0.78, 0.1, 0.72, 0.7, 0.8),
    (0.91, -0.2, -0.06, 1.05, 1.0, 1.0), (1.00, 0.0, 0.0, 1.0, 1.0, 1.0)]


def emerge_pose(t):
    """Out of a tree, and in no hurry: he comes nose first with his head down, sets one hoof in the grass, and stops to look.
    Then the rest of him follows a step at a time, and he lifts his head and shakes his antlers open."""
    at, low, spread, grown, phase = eased(EMERGE, t)
    feet = {}
    for key, ph in ((("h", L), 0.0), (("f", L), 0.22), (("h", R), 0.5), (("f", R), 0.72)):    # a walk, one foot at a time
        w = (-at / 1.5 + ph) % 1.0
        w = 1.0 - w
        mid = 0.48 if key[0] == "f" else -0.68
        still = min(max((t - 0.86) / 0.14, 0.0), 1.0)
        if w < 0.66:
            x, up = mid + 0.42 - 0.84 * w / 0.66, 0.0
        else:
            f = (w - 0.66) / 0.34
            x, up = mid - 0.42 + 0.84 * (0.5 - 0.5 * math.cos(math.pi * f)), 0.3 * math.sin(math.pi * f)
        feet[key] = (x + (REST[key][0] - x) * still, up * (1 - still))
    build(bob=-0.06 * low + 0.02 * math.sin(at * 8), head=(1.16 - 0.18 * (1 - low), 0.0, 2.2 - 0.72 * low), nod=-0.42 - 0.35 * low, feet=feet, grown=grown, phase=phase, spread=spread, back=0.34 + 0.75 * low)
    gate = GATE - at                                                            # the bark, from where he is now
    kept = []
    for part in b.parts:
        if part[0] == 5:
            tris = part[2]
            on = tris[:, 0, 0] + (tris[:, 1, 0] + tris[:, 2, 0]) / 3 > gate
            c, team, rough, emit, clear, rim = part[1]
            kept.append((5, (c[on], team[on], rough, emit, clear, rim), tris[on], *part[3:]))
        elif (part[2][0, 0] if part[0] == 3 else part[2][0, 3]) > gate:
            kept.append(part)
    b.parts = kept
    b._groups["all"] = kept
    whole.location = (at, 0, 0)


if "--emerge" in sys.argv:      # only that one (it takes a while)
    C.shoot_sheet(b, "hart_emerge", 72, emerge_pose, 320, 6, 6.4, 2.45, 4, os.path.join(P.ROOT, "assets", "units"))
    sys.exit(0)
stand_pose()
P.render(b, "hart")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "hart_walk", 12, walk_pose)
P.render_anim(b, "hart_attack", 9, attack_pose)
P.render_anim(b, "hart_leap", 8, leap_pose)
P.render_anim(b, "hart_call", 10, call_pose)
P.render_anim(b, "hart_death", 16, death_pose)
if hasattr(C, "shoot_sheet"):
    C.shoot_sheet(b, "hart_emerge", 72, emerge_pose, 320, 6, 6.4, 2.45, 4, os.path.join(P.ROOT, "assets", "units"))
print("DONE")
