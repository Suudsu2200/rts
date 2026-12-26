"""The interface's art, modelled and lit like everything else in the game, seen from straight above:
for each race a frame for the panels and a plate for the buttons (nine-patches, with a layer in the player's
colour), and an icon for every order, ability and upgrade. ui_skin.gd draws them.

    python art/soft/ui.py [names...] [--out dir]      # -> assets/ui/*.png

Frames and plates are drawn at 3 pixels to the interface's one, icons at 128 px.
"""
import math
import os
import random
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402
from render import Builder, Material, Vector  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
PX = 3
V = Vector

M = {n: Material(n, c, **k) for n, c, k in [
    ("stone", (0.20, 0.205, 0.215), dict(rough=0.9)), ("stone2", (0.155, 0.16, 0.175), dict(rough=0.9)), ("stone3", (0.25, 0.25, 0.25), dict(rough=0.9)),
    ("gold", (0.85, 0.55, 0.16), dict(metal=0.9, rough=0.32)), ("steel", (0.6, 0.63, 0.7), dict(metal=0.85, rough=0.32)), ("iron", (0.05, 0.05, 0.058), dict(metal=0.7, rough=0.45)),
    ("rust", (0.16, 0.07, 0.035), dict(metal=0.5, rough=0.6)), ("wood", (0.2, 0.1, 0.045), dict(rough=0.8)), ("wood2", (0.12, 0.06, 0.03), dict(rough=0.85)), ("oak", (0.32, 0.18, 0.08), dict(rough=0.8)),
    ("leather", (0.1, 0.045, 0.02), dict(rough=0.75)), ("bone", (0.62, 0.55, 0.42), dict(rough=0.7)), ("bone2", (0.4, 0.34, 0.25), dict(rough=0.75)), ("dark", (0.012, 0.01, 0.012), dict(rough=0.9)),
    ("moss", (0.09, 0.2, 0.045), dict(rough=0.9)), ("leaf", (0.12, 0.42, 0.08), dict(rough=0.7)), ("leaf2", (0.3, 0.62, 0.14), dict(rough=0.7)),
    ("red", (0.62, 0.03, 0.03), dict(rough=0.45)), ("blood", (0.42, 0.0, 0.01), dict(rough=0.2)), ("green", (0.12, 0.7, 0.16), dict(rough=0.4)), ("blue", (0.06, 0.22, 0.85), dict(rough=0.4)),
    ("white", (0.85, 0.86, 0.9), dict(rough=0.6)), ("violet", (0.32, 0.08, 0.9), dict(rough=0.35)), ("purple", (0.1, 0.03, 0.2), dict(rough=0.7)), ("skin", (0.32, 0.025, 0.02), dict(rough=0.6)),
    ("g_cyan", (0.1, 0.62, 1.0), dict(rough=0.2, emit=0.75)), ("g_teal", (0.05, 0.95, 0.7), dict(rough=0.3, emit=0.9)), ("g_violet", (0.5, 0.2, 1.0), dict(rough=0.3, emit=1.0)),
    ("g_fire", (1.0, 0.24, 0.02), dict(rough=0.3, emit=1.2)), ("g_hot", (1.0, 0.72, 0.2), dict(rough=0.3, emit=1.5)), ("g_gold", (1.0, 0.75, 0.25), dict(rough=0.3, emit=0.9)),
    ("g_red", (1.0, 0.04, 0.03), dict(rough=0.3, emit=1.1)), ("g_white", (0.8, 0.88, 1.0), dict(rough=0.3, emit=1.0)), ("g_green", (0.35, 1.0, 0.3), dict(rough=0.3, emit=0.8)),
]}
M["team"] = Material("team", (0.62, 0.62, 0.62), rough=0.6, team=True)
mat = lambda n: M[n]


class B(Builder):
    def strand(self, m, pts, radii, tip=False):
        for i in range(len(pts) - 1):
            last = tip and i == len(pts) - 2
            self.cone(mat(m), pts[i], pts[i + 1], radii[i], radius2=0.004 if last else radii[i + 1])
            if not last:
                self.blob(mat(m), pts[i + 1], (radii[i + 1],) * 3)
        self.blob(mat(m), pts[0], (radii[0],) * 3)

    def leaf(self, m, at, way, long, wide):
        """A leaf lying flat: narrow at the stem, broad, drawn out to a point."""
        at, way = V(at), V(way).normalized()
        side = V((-way.y, way.x, 0))
        shape = [(0.0, 0.0), (0.18, 0.55), (0.4, 1.0), (0.62, 0.72), (0.82, 0.3), (1.0, 0.0)]
        rib = [at + way * long * f + V((0, 0, 0.05 * long * math.sin(f * 3.1))) for f, _ in shape]
        for s in (-1, 1):
            edge = [r + side * s * wide * w - V((0, 0, 0.16 * wide * w)) for r, (_, w) in zip(rib, shape)]
            for i in range(5):
                self.sheet(mat(m), [rib[i], rib[i + 1], edge[i + 1], edge[i]] if s > 0 else [rib[i], edge[i], edge[i + 1], rib[i + 1]], [[0, 1, 2], [0, 2, 3]])

    def plate(self, m, pts, z=0.0, thick=0.1, edge=None):
        """A flat shape cut out of something, with a rounded rim."""
        pts = [V((x, y, z)) for x, y in pts]
        c = V((sum(p.x for p in pts) / len(pts), sum(p.y for p in pts) / len(pts), z + thick * 0.6))
        n = len(pts)
        self.sheet(mat(m), [c] + pts, [[0, i + 1, (i + 1) % n + 1] for i in range(n)])
        for i in range(n):
            self.rod(mat(edge or m), pts[i], pts[(i + 1) % n], thick * 0.5)
            self.blob(mat(edge or m), pts[i], (thick * 0.5,) * 3)

    def arc(self, m, center, r, a0, a1, width, n=16, taper=False, z=0.0):
        pts = [V((center[0] + math.cos(a0 + (a1 - a0) * k / n) * r, center[1] + math.sin(a0 + (a1 - a0) * k / n) * r, z)) for k in range(n + 1)]
        self.strand(m, pts, [width * (0.25 + 0.75 * math.sin(math.pi * k / n)) if taper else width for k in range(n + 1)])

    def star(self, m, at, r, points=5, inner=0.45, turn=math.pi / 2):
        x, y, z = at
        c = V((x, y, z + r * 0.4))
        pts = [V((x + math.cos(turn + k * math.pi / points) * r * (1 if k % 2 == 0 else inner), y + math.sin(turn + k * math.pi / points) * r * (1 if k % 2 == 0 else inner), z)) for k in range(points * 2)]
        self.sheet(mat(m), [c] + pts, [[0, i + 1, (i + 1) % (points * 2) + 1] for i in range(points * 2)])

    def gem(self, m, at, r, long, way=(0, 1, 0), hot=None):
        at, way = V(at), V(way).normalized()
        self.cone(mat(m), at, at + way * long, r)
        self.cone(mat(m), at, at - way * long * 0.8, r)
        if hot:
            self.blob(mat(hot), at + V((-r * 0.2, r * 0.2, r * 0.75)), (r * 0.35, r * 0.7, r * 0.35))

    def flame(self, at, r, way=(0, 1, 0), z=0.0):
        """Tongues of fire, hot in the middle."""
        way = V(way).normalized()
        side = V((-way.y, way.x, 0))
        at = V(at)
        for s, long, w in ((-0.62, 1.25, 0.42), (0.62, 1.45, 0.42), (0.0, 2.1, 0.62)):
            a = at + side * s * r
            self.strand("g_fire", [a, a + way * r * 0.5 + side * s * r * 0.35, a + way * r * long * 0.75 + side * s * 0.1 * r + side * 0.16 * r, a + way * r * long + side * 0.02 * r], [w * r, w * r * 0.95, w * r * 0.5], tip=True)
        self.blob(mat("g_fire"), at, (r * 0.85, r * 0.7, r * 0.5))
        self.strand("g_hot", [at + V((0, 0, r * 0.45)), at + way * r * 0.6 + V((0, 0, r * 0.45)), at + way * r * 1.25 + V((0, 0, r * 0.25))], [r * 0.45, r * 0.34], tip=True)

    def skull(self, at, r, horns=True, eyes="g_fire", m="bone"):
        x, y, z = at
        self.blob(mat(m), (x, y + r * 0.15, z), (r * 0.8, r * 0.78, r * 0.7))
        self.blob(mat(m), (x, y - r * 0.5, z + r * 0.15), (r * 0.47, r * 0.5, r * 0.5))
        for s in (-1, 1):
            self.blob(mat("dark"), (x + s * r * 0.33, y + r * 0.02, z + r * 0.58), (r * 0.25, r * 0.24, r * 0.2))
            if eyes:
                self.blob(mat(eyes), (x + s * r * 0.33, y + r * 0.02, z + r * 0.72), (r * 0.13, r * 0.12, r * 0.1))
            if horns:
                self.strand("bone2", [V((x + s * r * 0.6, y + r * 0.5, z)), V((x + s * r * 1.15, y + r * 0.7, z + r * 0.1)), V((x + s * r * 1.45, y + r * 1.1, z + r * 0.1)), V((x + s * r * 1.35, y + r * 1.6, z))], [r * 0.24, r * 0.21, r * 0.14], tip=True)
        self.blob(mat("dark"), (x, y - r * 0.32, z + r * 0.62), (r * 0.09, r * 0.14, r * 0.1))
        for k in range(4):
            self.blob(mat(m), (x + (k - 1.5) * r * 0.2, y - r * 0.95, z + r * 0.25), (r * 0.09, r * 0.15, r * 0.12))


def picture(b, scale, size):
    R.stage.update(look=(0.0, 0.0, 0.0), scale=scale, tilt=89.0)
    return R.shoot(b, size)


# --- Frames -----------------------------------------------------------------------------------
# One unit is 10 px of interface. The picture is 96 px square: 26 of corner, 44 of edge that repeats, 26 of
# corner. The panel's own edge runs 11 px in from the picture's.

EDGE, TILE, MID = 4.8, 4.4, 3.75


def round_the_square(fn):
    """Calls fn(place) for each side; place(along, out, up) puts a point on it."""
    for q in range(4):
        c, s = [(1, 0), (0, 1), (-1, 0), (0, -1)][q]
        fn(q, lambda a, o, z, c=c, s=s: V((a * c - (MID + o) * -s * -1, a * s + (MID + o) * c, z)) if False else V((a * c + (MID + o) * s, -a * s + (MID + o) * c, z)))


def human_frame(b):
    rng = random.Random(4)
    tones = [rng.choice(["stone", "stone2", "stone3", "stone"]) for _ in range(4)]
    nudge = [rng.uniform(-0.03, 0.03) for _ in range(4)]

    def side(q, at):
        for k in range(-4, 4):                            # dressed blocks, four to the tile
            i = k % 4
            c = at((k + 0.5) * TILE / 4, nudge[i], -0.1)
            long, wide = TILE / 4 - 0.07, 0.86 + nudge[(i + 1) % 4]
            b.box(mat(tones[i]), c, (long, wide, 0.7) if q % 2 == 0 else (wide, long, 0.7), bevel=0.11)
        b.rod(mat("dark"), at(-4, 0, -0.35), at(4, 0, -0.35), 0.42)
        b.rod(mat("gold"), at(-3.4, -0.55, 0.08), at(3.4, -0.55, 0.08), 0.075)
        for k in range(-4, 4):
            b.blob(mat("gold"), at((k + 0.5) * TILE / 4, -0.55, 0.12), (0.115,) * 3)
    round_the_square(side)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = V((sx * (MID + 0.02), sy * (MID + 0.02), 0))
            b.box(mat("stone3"), c, (1.5, 1.5, 0.95), bevel=0.2)
            b.ring(mat("gold"), c + V((0, 0, 0.45)), 0.5, 0.1, axis="Z")
            b.blob(mat("team"), c + V((0, 0, 0.42)), (0.42, 0.42, 0.24))
            for k in range(4):
                a = k * math.pi / 2 + math.pi / 4
                b.blob(mat("gold"), c + V((math.cos(a) * 0.83, math.sin(a) * 0.83, 0.4)), (0.1,) * 3)


def faedrel_frame(b):
    rng = random.Random(9)

    def side(q, at):
        n = 44
        for j, (m, r, ph) in enumerate((("wood", 0.27, 0.0), ("oak", 0.2, math.pi), ("wood2", 0.13, math.pi / 2))):   # living wood, wound round itself
            pts = [at(a, 0.2 * math.sin(a / TILE * 2 * math.tau + ph), 0.05 + 0.2 * math.cos(a / TILE * 2 * math.tau + ph)) for a in (-4.2 + 8.4 * k / n for k in range(n + 1))]
            b.strand(m, pts, [r] * (n + 1))
        for k in range(-4, 4):
            a = (k + 0.5) * TILE / 4
            i = k % 4
            s = 1 if i % 2 else -1
            b.leaf("team" if i != 2 else "leaf", at(a, 0.18 * s, 0.34), at(a + 0.3, 0.6 * s, 0) - at(a, 0.18 * s, 0), 0.62, 0.17)
            if i == 1:
                b.blob(mat("g_teal"), at(a + 0.4, -0.3, 0.3), (0.075,) * 3)
    round_the_square(side)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = V((sx * MID, sy * MID, 0))
            b.arc("oak", (c.x, c.y), 0.52, 0, math.tau, 0.2, 20, z=0.12)
            b.blob(mat("wood2"), c, (0.55, 0.55, 0.25))
            out = math.atan2(sy, sx)
            for k in range(7):                            # a rosette of leaves round a glowing seed
                a = out + k * math.tau / 7
                w = V((math.cos(a), math.sin(a), 0))
                b.leaf("team", c + w * 0.12 + V((0, 0, 0.36)), w, 0.86, 0.25)
            b.blob(mat("g_teal"), c + V((0, 0, 0.45)), (0.2, 0.2, 0.18))


def abyssal_frame(b):
    def side(q, at):
        b.rod(mat("iron"), at(-4, 0.02, 0), at(4, 0.02, 0), 0.36)
        b.rod(mat("g_fire"), at(-3.5, -0.42, 0.05), at(3.5, -0.42, 0.05), 0.065)
        b.rod(mat("iron"), at(-3.6, -0.58, 0.05), at(3.6, -0.58, 0.05), 0.1)
        for k in range(-4, 4):
            a = (k + 0.5) * TILE / 4
            i = k % 4
            m = "bone" if i % 2 else "bone2"              # ribs clenched round a bar of black iron
            b.strand(m, [at(a - 0.05, -0.62, 0.1), at(a - 0.02, -0.25, 0.42), at(a + 0.03, 0.18, 0.44), at(a + 0.02, 0.55, 0.15), at(a - 0.12, 0.86, 0.0)], [0.13, 0.16, 0.165, 0.14], tip=True)
            b.blob(mat("rust"), at(a + TILE / 8, 0.0, 0.33), (0.1,) * 3)
    round_the_square(side)
    for sx in (-1, 1):
        for sy in (-1, 1):
            c = V((sx * MID, sy * MID, 0))
            b.blob(mat("iron"), c, (0.82, 0.82, 0.4))
            for k in range(8):
                a = (k + 0.5) * math.tau / 8
                w = V((math.cos(a), math.sin(a), 0))
                b.cone(mat("iron"), c + w * 0.7, c + w * 1.04, 0.13)
            b.blob(mat("team"), c + V((0, 0, 0.18)), (0.68, 0.68, 0.32))
            b.skull((c.x, c.y + 0.03, 0.42), 0.46, horns=False)


def human_slot(b):
    for s in (-1, 1):
        for a, w in (((s * 1.86, 0), (0.22, 4.0)), ((0, s * 1.86), (4.0, 0.22))):
            b.box(mat("steel"), (a[0], a[1], 0.05), (w[0], w[1], 0.3), bevel=0.09)
        for t in (-1, 1):
            b.blob(mat("gold"), (s * 1.8, t * 1.8, 0.16), (0.2, 0.2, 0.16))


def faedrel_slot(b):
    for s in (-1, 1):
        for q in range(2):
            n = 16
            pts = []
            for k in range(n + 1):
                a = -1.95 + 3.9 * k / n
                o = s * (1.84 + 0.035 * math.sin(a * 5.5 + q + s))
                pts.append(V((a, o, 0.06) if q == 0 else (o, a, 0.06)))
            b.strand("oak", pts, [0.12 + 0.015 * math.sin(k * 2.0) for k in range(n + 1)])
        for t in (-1, 1):
            w = V((s, t, 0)).normalized()
            for d in (-0.55, 0.55):
                b.leaf("team", (s * 1.72, t * 1.72, 0.2), (-w.x * 0.3 + (-w.y) * d, -w.y * 0.3 + w.x * d, 0), 0.5, 0.13)


def abyssal_slot(b):
    for s in (-1, 1):
        b.rod(mat("iron"), (s * 1.85, -1.95, 0.05), (s * 1.85, 1.95, 0.05), 0.15)
        b.rod(mat("iron"), (-1.95, s * 1.85, 0.05), (1.95, s * 1.85, 0.05), 0.15)
        for t in (-1, 1):
            b.strand("bone", [V((s * 1.55, t * 1.92, 0.12)), V((s * 1.9, t * 1.88, 0.2)), V((s * 1.93, t * 1.5, 0.12))], [0.06, 0.15, 0.05])


def noise(n, period, seed):
    """Smooth noise that repeats every `period` pixels."""
    rng = np.random.default_rng(seed)
    out = np.zeros((n, n))
    y, x = np.mgrid[0:n, 0:n] / period
    for o, amp in ((4, 1.0), (9, 0.6), (21, 0.4), (44, 0.25)):
        g = rng.uniform(-1, 1, (o, o))
        fx, fy = x * o, y * o
        ix, iy = np.floor(fx).astype(int), np.floor(fy).astype(int)
        tx, ty = fx - ix, fy - iy
        tx, ty = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
        a = g[iy % o, ix % o] * (1 - tx) + g[iy % o, (ix + 1) % o] * tx
        c = g[(iy + 1) % o, ix % o] * (1 - tx) + g[(iy + 1) % o, (ix + 1) % o] * tx
        out += amp * (a * (1 - ty) + c * ty)
    return out / 1.6


GROUND = {"human": ((30, 33, 38), 7), "faedrel": ((25, 31, 22), 8), "abyssal": ((31, 20, 21), 9)}


def frame(name, b, scale, px):
    """Renders b, and the shade it throws on whatever it's laid round."""
    color, share = picture(b, scale, px)
    y, x = (np.mgrid[0:px, 0:px] + 0.5) / px * scale - scale / 2
    far = np.maximum(abs(x), abs(y))
    al = 0.5 * np.clip((far - 2.45) / 0.8, 0, 1) ** 2 * (far < MID)
    a = color[..., 3]
    out = a + al * (1 - a)
    save(name, np.dstack([color[..., :3] * (a / np.maximum(out, 1e-6))[..., None], out]))
    save(name + "_team", np.dstack([color[..., :3], a * share]))


def ground(race):
    px = 44 * PX
    c = np.array(GROUND[race][0], float)[None, None] * (1 + 0.16 * noise(px, px, GROUND[race][1]))[..., None] / 255
    save("ground_" + race, np.dstack([c, np.full((px, px), 0.94)]))


def nine(name, b, scale, px, reach, ground, tile):
    """Renders b over a dark ground filling the square out to `reach` units."""
    (color, share) = picture(b, scale, px)
    y, x = (np.mgrid[0:px, 0:px] + 0.5) / px * scale - scale / 2
    far = np.maximum(abs(x), abs(y))
    base = np.array(ground[0], float)[None, None] * (1 + 0.16 * noise(px, tile, ground[1]))[..., None] / 255
    base = base * (1 - 0.4 * np.clip((far - reach + 1.1) / 1.1, 0, 1))[..., None]                        # darker under the frame
    al = np.clip((reach - far) / (scale / px), 0, 1) * 0.93
    a = color[..., 3]
    out = a + al * (1 - a)
    rgb = (color[..., :3] * a[..., None] + base * (al * (1 - a))[..., None]) / np.maximum(out, 1e-6)[..., None]
    save(name, np.dstack([rgb, out]))
    team = np.dstack([color[..., :3], a * share])
    save(name + "_team", team)


def save(name, a):
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(OUT, name + ".png"))


# --- Icons ------------------------------------------------------------------------------------
# Laid out in a square from -1 to 1.

def arrow(b, m, a, c, w=0.16):
    a, c = V(a), V(c)
    d = (c - a).normalized()
    neck = c - d * w * 2.6
    b.rod(mat(m), a, neck, w)
    b.blob(mat(m), a, (w,) * 3)
    b.cone(mat(m), neck, c, w * 2.3)


def sword(b, a, c, w=0.1, m="steel"):
    a, c = V(a), V(c)
    d = (c - a).normalized()
    s = V((-d.y, d.x, 0))
    g = a + d * 0.5
    b.rod(mat("leather"), a, g, 0.075)
    b.blob(mat("gold"), a, (0.12,) * 3)
    b.strand("gold", [g - s * 0.3, g, g + s * 0.3], [0.07, 0.09, 0.07])
    tip = c - d * 0.25
    b.sheet(mat(m), [g + V((0, 0, w)), g + s * w * 1.25, tip + s * w * 1.1, c, tip + V((0, 0, w)), tip - s * w * 1.1, g - s * w * 1.25], [[0, 1, 2], [0, 2, 4], [4, 2, 3], [4, 3, 5], [0, 4, 5], [0, 5, 6]])


def crystal(b, x=0.0, y=0.0, k=1.0, base=True):
    for dx, dy, r, long, lean in ((0.0, 0.1, 0.24, 0.8, 0.0), (-0.36, -0.1, 0.17, 0.55, -0.45), (0.36, -0.12, 0.18, 0.58, 0.42), (-0.16, -0.3, 0.13, 0.36, -0.2), (0.2, -0.36, 0.12, 0.32, 0.3)):
        way = V((math.sin(lean), math.cos(lean), 0.0))
        p = V((x + dx * k, y + dy * k, 0.1))
        b.cone(mat("g_cyan"), p - way * long * 0.7 * k, p + way * long * 0.45 * k, r * 0.75 * k, radius2=r * k)
        b.cone(mat("g_cyan"), p + way * long * 0.45 * k, p + way * long * k, r * k)
        b.rod(mat("g_white"), p - way * long * 0.4 * k + V((-r * 0.3 * k, 0, r * 0.75 * k)), p + way * long * 0.4 * k + V((-r * 0.35 * k, 0, r * 0.85 * k)), 0.028 * k)
    if base:
        for dx, dy, r in ((-0.45, -0.62, 0.24), (0.0, -0.7, 0.3), (0.45, -0.6, 0.25)):
            b.blob(mat("stone"), (x + dx * k, y + dy * k, 0), (r * k, r * 0.75 * k, r * k))


def hammer(b, dx=0.0, dy=0.0, k=1.0):
    a, c = V((-0.6 * k + dx, -0.75 * k + dy, 0)), V((0.3 * k + dx, 0.4 * k + dy, 0))
    d = (c - a).normalized()
    s = V((-d.y, d.x, 0))
    b.cone(mat("oak"), a, c + d * 0.2 * k, 0.085 * k, radius2=0.1 * k)
    b.rod(mat("leather"), a, a + d * 0.4 * k, 0.11 * k)
    h0, h1 = c - s * 0.42 * k, c + s * 0.42 * k
    b.rod(mat("steel"), h0, h1, 0.22 * k)
    for p in (h0, h1):
        b.rod(mat("steel"), p - s * 0.07 * k, p + s * 0.07 * k, 0.27 * k)
    b.rod(mat("gold"), c - s * 0.09 * k, c + s * 0.09 * k, 0.24 * k)


SHIELD = [(-0.68, 0.72), (0.0, 0.9), (0.68, 0.72), (0.72, 0.1), (0.5, -0.45), (0.0, -0.95), (-0.5, -0.45), (-0.72, 0.1)]


def shield(b, m, rim, z=0.0, k=1.0):
    b.plate(m, [(x * k, y * k) for x, y in SHIELD], z, 0.2, rim)


def roots(b, r=0.75, n=7, m="oak", curl=0.5):
    for k in range(n):
        a = k * math.tau / n + 0.3
        w, s = V((math.cos(a), math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        b.strand(m if k % 2 else "wood", [w * r * 1.15, w * r * 0.95 + s * 0.12 + V((0, 0, 0.2)), w * r * 0.68 + s * curl * 0.45 + V((0, 0, 0.35)), w * r * 0.42 + s * curl * 0.55 + V((0, 0, 0.4)), w * r * 0.3 + s * curl * 0.2 + V((0, 0, 0.35))], [0.15, 0.13, 0.1, 0.065], tip=True)


def ring_of(b, m, r, w, z=0.0):
    b.arc(m, (0, 0), r, 0, math.tau, w, 28, z=z)


def i_move(b):
    # a winged boot
    b.strand("leather", [V((-0.12, 0.72, 0)), V((-0.1, 0.1, 0)), V((-0.08, -0.38, 0))], [0.3, 0.25, 0.28])
    b.strand("leather", [V((-0.1, -0.45, 0)), V((0.25, -0.5, 0)), V((0.6, -0.56, 0))], [0.27, 0.23, 0.17])
    b.strand("dark", [V((-0.32, -0.74, -0.02)), V((0.2, -0.75, -0.02)), V((0.72, -0.72, -0.02))], [0.09, 0.09, 0.08])
    b.strand("gold", [V((-0.42, 0.74, 0.1)), V((-0.12, 0.76, 0.3)), V((0.18, 0.74, 0.1))], [0.09, 0.1, 0.09])
    for k in range(5):
        q = V((-0.28 - 0.03 * k, -0.18 + 0.12 * k, 0.24))
        b.leaf("white", q, (-1, 0.5 + 0.16 * k, 0), 0.45 + 0.1 * k, 0.1)


def i_attack(b):
    sword(b, (-0.8, -0.82, 0), (0.85, 0.85, 0))
    sword(b, (0.8, -0.82, 0.22), (-0.85, 0.85, 0.22))


def i_stop(b):
    # an open gauntlet, held up
    b.blob(mat("steel"), (0, -0.2, 0), (0.42, 0.42, 0.2))
    b.cone(mat("steel"), (0, -0.92, 0), (0, -0.5, 0), 0.42, radius2=0.3)
    b.strand("gold", [V((-0.4, -0.88, 0.1)), V((0, -0.9, 0.36)), V((0.4, -0.88, 0.1))], [0.07, 0.08, 0.07])
    for k, (x, long) in enumerate(((-0.3, 0.5), (-0.1, 0.66), (0.11, 0.62), (0.31, 0.45))):
        p = V((x, 0.12, 0.06))
        for j in range(3):
            q = p + V((x * 0.12, long / 3 * 1.12, 0))
            b.rod(mat("steel"), p, q, 0.092)
            b.blob(mat("iron"), q, (0.085,) * 3)
            p = q
    b.strand("steel", [V((0.34, -0.3, 0.08)), V((0.62, -0.05, 0.1)), V((0.72, 0.2, 0.1))], [0.13, 0.11, 0.1])
    b.star("red", (0, -0.2, 0.2), 0.24, 4, 0.4)


def i_protect(b):
    shield(b, "blue", "steel")
    b.strand("gold", [V((0, 0.62, 0.17)), V((0, -0.6, 0.17))], [0.08, 0.08])
    b.strand("gold", [V((-0.46, 0.2, 0.16)), V((0.46, 0.2, 0.16))], [0.08, 0.08])


def i_gather(b):
    crystal(b, 0.2, -0.1, 0.92)
    a, c = V((-0.8, -0.7, 0.45)), V((-0.28, 0.42, 0.45))
    b.rod(mat("oak"), a, c, 0.075)
    b.strand("steel", [V((-0.85, 0.42, 0.45)), V((-0.55, 0.56, 0.45)), V((-0.22, 0.52, 0.45)), V((0.16, 0.2, 0.45))], [0.03, 0.09, 0.1, 0.02])


def i_return(b):
    b.blob(mat("leather"), (-0.05, -0.3, 0), (0.62, 0.52, 0.35))
    b.strand("oak", [V((-0.5, 0.08, 0.1)), V((-0.05, 0.16, 0.25)), V((0.4, 0.08, 0.1))], [0.1, 0.11, 0.1])
    for x, y, l in ((-0.25, 0.2, -0.3), (0.12, 0.25, 0.2)):
        b.gem("g_cyan", (x, y, 0.2), 0.15, 0.42, (l, 1, 0), "g_white")
    arrow(b, "green", (0.82, 0.85, 0.35), (0.42, -0.35, 0.45), 0.09)


def i_build(b):
    hammer(b, 0.05, 0.05, 1.05)


def i_advanced(b):
    hammer(b, -0.05, -0.02, 0.98)
    b.star("g_gold", (0.55, -0.5, 0.2), 0.42)


def i_back(b):
    for s in (-1, 1):
        b.strand("red", [V((-0.6 * s, 0.6, 0)), V((0, 0, 0.12 if s > 0 else 0)), V((0.6 * s, -0.6, 0))], [0.17, 0.19, 0.17])


def i_help(b):
    ring_of(b, "gold", 0.84, 0.08)
    b.arc("g_gold", (0, 0.22), 0.28, math.pi * 0.95, -math.pi * 0.42, 0.095, 14, z=0.1)
    b.strand("g_gold", [V((0.08, -0.04, 0.1)), V((0, -0.24, 0.1))], [0.095, 0.095])
    b.blob(mat("g_gold"), (0, -0.52, 0.1), (0.12,) * 3)


def i_blink(b):
    b.arc("violet", (-0.42, -0.42), 0.38, 0, math.tau, 0.055, 22)
    b.arc("g_violet", (0.38, 0.36), 0.46, 0, math.tau, 0.085, 24, z=0.1)
    b.blob(mat("g_white"), (0.38, 0.36, 0.1), (0.2, 0.2, 0.15))
    for k in range(5):
        f = k / 4
        a = math.pi * (1.02 - 0.55 * f)
        b.blob(mat("g_violet"), (0.42 + math.cos(a) * 1.0 - 0.12, -0.5 + math.sin(a) * 0.95, 0.15), (0.05 + 0.045 * f,) * 3)


def i_starfall(b):
    for x, y, r, long in ((0.3, -0.42, 0.44, 1.35), (-0.5, -0.02, 0.29, 0.95), (0.6, 0.42, 0.22, 0.6)):
        for k in range(3):
            o = (k - 1) * r * 0.36
            b.strand("violet" if k != 1 else "g_violet", [V((x - o * 0.7, y - o * 0.7 * -1, -0.1)), V((x - o * 0.7 + 0.42 * long * -0.7, y + o * 0.7 + long * 0.75 * (1 - 0.2 * abs(k - 1)), -0.15))], [r * 0.24, 0.01], tip=True)
        b.star("g_violet", (x, y, 0.1), r)
        b.blob(mat("g_white"), (x, y, 0.1 + r * 0.32), (r * 0.24,) * 3)


def i_screech(b):
    # an eagle's head, and what comes out of it
    b.blob(mat("white"), (-0.45, 0.02, 0), (0.42, 0.4, 0.34))
    for k in range(6):
        a = 2.0 + k * 0.42
        b.leaf("white", (-0.55 + 0.3 * math.cos(a), 0.3 * math.sin(a), 0.1), (math.cos(a) - 0.4, math.sin(a), 0), 0.46, 0.12)
    b.strand("gold", [V((-0.12, 0.12, 0.1)), V((0.1, 0.17, 0.1)), V((0.22, 0.02, 0.1))], [0.15, 0.1], tip=True)
    b.strand("gold", [V((-0.14, -0.12, 0.08)), V((0.08, -0.24, 0.08))], [0.1], tip=True)
    b.blob(mat("dark"), (-0.35, 0.14, 0.3), (0.07, 0.06, 0.05))
    for k in range(3):
        b.arc("g_gold", (-0.1, 0), 0.5 + 0.24 * k, -0.62, 0.62, 0.06, 14, taper=True, z=0.05)


def i_immolate(b):
    b.flame((0.1, -0.35, 0), 0.5)
    for k in range(3):
        b.strand("g_fire", [V((-0.42, -0.62 + 0.28 * k, 0)), V((-0.95, -0.66 + 0.3 * k, 0))], [0.06], tip=True)


def i_moonleap(b):
    """A pair of antlers going over a moon."""
    b.arc("g_white", (0.0, -0.1), 0.72, 0.35, math.pi - 0.35, 0.1, 20, taper=True)
    for s in (-1, 1):
        b.strand("wood", [V((0.06 * s, -0.62, 0.1)), V((0.34 * s, -0.36, 0.1)), V((0.52 * s, 0.05, 0.1)), V((0.44 * s, 0.42, 0.1))], [0.09, 0.08, 0.06], tip=True)
        b.strand("wood", [V((0.34 * s, -0.36, 0.1)), V((0.26 * s, -0.05, 0.1))], [0.06], tip=True)
        b.strand("wood", [V((0.5 * s, -0.02, 0.1)), V((0.74 * s, 0.2, 0.1))], [0.06], tip=True)
    b.strand("g_white", [V((-0.85, -0.75, 0)), V((0.85, -0.75, 0))], [0.05, 0.05], tip=True)


def i_wildwood(b):
    """Thorns, woven."""
    for k in range(4):
        x = -0.72 + 0.48 * k
        b.strand("wood", [V((x - 0.2, -0.75, 0.05 * k)), V((x + 0.1, -0.1, 0.1)), V((x - 0.08, 0.5, 0.05)), V((x + 0.22, 0.82, 0))], [0.11, 0.09, 0.07], tip=True)
        b.strand("wood", [V((x + 0.28, -0.75, 0)), V((x - 0.02, -0.05, 0.02)), V((x + 0.2, 0.6, 0.1))], [0.09, 0.07], tip=True)
        for y in (-0.35, 0.15, 0.55):
            b.strand("g_green", [V((x + 0.05, y, 0.2)), V((x + 0.26, y + 0.2, 0.2))], [0.08], tip=True)


def _crown(b, y, r, mat_="g_white", low="steel"):
    b.strand(low, [V((-0.62 * r, y, 0.05)), V((0.0, y - 0.1 * r, 0.2)), V((0.62 * r, y, 0.05))], [0.11 * r] * 3)
    b.strand(low, [V((-0.62 * r, y + 0.16 * r, 0.05)), V((0.0, y + 0.06 * r, 0.2)), V((0.62 * r, y + 0.16 * r, 0.05))], [0.07 * r] * 3)
    for k, x in enumerate((-0.62, -0.32, 0.0, 0.32, 0.62)):
        up = (0.62, 0.46, 0.84, 0.46, 0.62)[k] * r
        b.cone(mat(mat_), V((x * r, y + 0.1 * r, 0.1)), V((x * r * 1.16, y + 0.1 * r + up, 0.1)), 0.14 * r, radius2=0.02)
        b.blob(mat(mat_), (x * r * 1.17, y + 0.12 * r + up, 0.1), (0.07 * r,) * 3)


def i_crown(b):
    """The crown, over the water."""
    _crown(b, -0.12, 1.0)
    for y, w in ((-0.5, 0.72), (-0.7, 0.5), (-0.88, 0.26)):
        b.strand("steel", [V((-w, y, 0)), V((0, y - 0.05, 0.05)), V((w, y, 0))], [0.02, 0.045, 0.02], tip=True)


def i_lead(b):
    """A sword pointing the way, under a crown, with others behind it."""
    d = V((0.78, 0.55, 0.0))
    for off, s in ((-0.62, 0.62), (0.62, 0.62)):
        p = V((-0.5, -0.35, -0.1)) + V((-d.y, d.x, 0)) * off * 0.62
        b.strand("steel", [p, p + d * 1.0 * s], [0.07, 0.05], tip=True)
    b.strand("steel", [V((-0.55, -0.55, 0.12)), V((-0.55, -0.55, 0.12)) + d * 1.5], [0.12, 0.09], tip=True)
    b.strand("g_white", [V((-0.45, -0.48, 0.22)), V((-0.45, -0.48, 0.22)) + d * 1.1], [0.04, 0.02], tip=True)
    q = V((-0.55, -0.55, 0.14))
    b.strand("gold", [q + V((-d.y, d.x, 0)) * 0.3, q + V((d.y, -d.x, 0)) * 0.3], [0.075, 0.075])
    b.strand("wood", [q, q + d * -0.34], [0.075, 0.07])
    _crown(b, 0.36, 0.5)


def i_dawnshot(b):
    """One arrow, straight up the middle, and the air opening round it."""
    d, o = V((0.707, 0.707, 0.0)), V((-0.707, 0.707, 0.0))
    b.strand("g_white", [d * -0.95 + V((0, 0, 0.1)), d * 0.98 + V((0, 0, 0.1))], [0.06, 0.09], tip=True)
    b.strand("steel", [d * 0.5 + o * 0.36 + V((0, 0, 0.12)), d * 1.08 + V((0, 0, 0.12))], [0.05, 0.13])
    b.strand("steel", [d * 0.5 - o * 0.36 + V((0, 0, 0.12)), d * 1.08 + V((0, 0, 0.12))], [0.05, 0.13])
    for at, r in ((-0.55, 0.62), (-0.08, 0.46), (0.3, 0.3)):
        b.strand("steel", [d * (at + 0.26 * r * math.cos(q)) + o * r * math.sin(q) for q in (k * math.tau / 20 for k in range(21))], [0.045] * 21)


def i_fallen_star(b):
    """It's coming down here."""
    at = V((-0.2, -0.28, 0.2))
    for k in range(8):
        a = k * math.pi / 4 + 0.2
        w = V((math.cos(a), math.sin(a), 0.0))
        b.strand("g_white", [at, at + w * (0.62 if k % 2 == 0 else 0.36)], [0.15, 0.02], tip=True)
    b.blob(mat("g_white"), at, (0.2, 0.2, 0.2))
    up = V((0.707, 0.707, 0.0))
    side = V((-0.707, 0.707, 0.0))
    for off, far, wide in ((0.0, 1.35, 0.13), (0.24, 1.0, 0.08), (-0.24, 1.0, 0.08)):
        b.strand("steel", [at + side * off + up * 0.3, at + side * off * 0.5 + up * far], [wide, 0.02], tip=True)
    b.strand("steel", [V((-0.2 + 0.85 * math.cos(q), -0.62 + 0.3 * math.sin(q), -0.1)) for q in (k * math.tau / 24 for k in range(25))], [0.045] * 25)


def i_hold_vigil(b):
    """Wings, held open over a ring of flames."""
    for s in (-1, 1):
        for k in range(6):
            a = 1.15 - 0.3 * k
            w = V((s * math.cos(a), math.sin(a), 0.0))
            b.strand("g_white" if k % 2 == 0 else "steel", [V((s * 0.1, 0.02 - 0.03 * k, 0.02 * k)), V((s * 0.1, 0.02, 0.02 * k)) + w * (0.95 - 0.08 * k)], [0.05, 0.12 - 0.008 * k, 0.02][:2], tip=True)
    for k in range(5):
        x = -0.72 + 0.36 * k
        y = -0.86 + 0.14 * (abs(k - 2) / 2.0) ** 2
        b.strand("g_white", [V((x, y, 0.2)), V((x + 0.02, y + 0.15, 0.2)), V((x, y + 0.36, 0.2))], [0.09, 0.075, 0.01], tip=True)


def i_stand_fast(b):
    """A shield with a bear's paw on it."""
    rim = [(-0.72, 0.78), (0.0, 0.92), (0.72, 0.78), (0.68, 0.0), (0.4, -0.58), (0.0, -0.95), (-0.4, -0.58), (-0.68, 0.0)]
    b.strand("gold", [V((x, y, 0.06)) for x, y in rim + rim[:1]], [0.1] * 9)
    for k in range(9):
        y = 0.68 - 0.17 * k
        w = 0.6 if y > 0 else 0.6 * max(1 + y * 1.05, 0.12)
        b.strand("steel", [V((-w, y, 0)), V((w, y, 0))], [0.1, 0.1])
    b.blob(mat("wood"), (0.0, -0.22, 0.2), (0.3, 0.24, 0.1))
    for x, y in ((-0.38, 0.12), (-0.14, 0.32), (0.14, 0.32), (0.38, 0.12)):
        b.blob(mat("wood"), (x, y, 0.2), (0.12, 0.15, 0.09))


def i_firewake(b):
    # clawed prints, burning, one after another
    for k, (x, y, r) in enumerate(((-0.55, -0.62, 0.2), (0.0, -0.12, 0.25), (0.5, 0.42, 0.3))):
        b.blob(mat("dark"), (x, y, -0.05), (r * 1.5, r * 1.15, 0.06))
        b.blob(mat("g_fire"), (x, y, 0), (r * 0.8, r * 0.7, 0.12))
        for q in (0.2, 0.8, 1.4):
            w = V((math.cos(q), math.sin(q), 0))
            b.cone(mat("g_hot"), V((x, y, 0.04)) + w * r * 0.7, V((x, y, 0.04)) + w * r * 1.65, r * 0.26)
        b.flame((x - r * 0.1, y + r * 0.1, 0.1), r * 0.52)


def i_offering(b):
    # a crooked knife over a bowl
    b.strand("steel", [V((-0.1, 0.05, 0.2)), V((0.2, 0.32, 0.2)), V((0.36, 0.62, 0.2)), V((0.3, 0.95, 0.2))], [0.12, 0.13, 0.09], tip=True)
    b.strand("bone", [V((-0.18, -0.02, 0.2)), V((-0.55, -0.3, 0.2))], [0.09, 0.1])
    b.blob(mat("gold"), (-0.14, 0.02, 0.2), (0.14,) * 3)
    b.blob(mat("iron"), (0.28, -0.58, 0), (0.58, 0.32, 0.3))
    b.blob(mat("blood"), (0.28, -0.46, 0.16), (0.46, 0.18, 0.2))
    for y, r in ((0.02, 0.1), (-0.22, 0.075)):
        b.blob(mat("g_red"), (0.28, y, 0.25), (r, r * 1.25, r))
        b.cone(mat("g_red"), (0.28, y + r * 0.6, 0.25), (0.28, y + r * 2.6, 0.25), r * 0.75)


def i_entangle(b):
    ring_of(b, "g_green", 0.84, 0.045, -0.1)
    roots(b, 0.72, 7, "oak", 0.9)
    for k in range(5):
        a = k * 1.3
        b.leaf("leaf2", (0.5 * math.cos(a), 0.5 * math.sin(a), 0.45), (math.cos(a + 1), math.sin(a + 1), 0), 0.34, 0.1)


def i_anchor(b):
    for x in (-0.42, 0.42):
        b.cone(mat("iron"), (x, 0.55, 0.1), (x * 0.9, -0.62, 0.1), 0.17, radius2=0.12)
        b.cone(mat("iron"), (x * 0.9, -0.62, 0.1), (x * 0.85, -0.92, 0.1), 0.12)
        b.rod(mat("rust"), (x, 0.55, 0.1), (x, 0.74, 0.1), 0.26)
        b.arc("rust", (x, 0.36), 0.2, 0, math.tau, 0.05, 14, z=0.22)
    for k in range(5):
        f = (k + 0.5) / 5
        b.arc("steel", (-0.42 + 0.84 * f, 0.18 - 0.16 * math.sin(f * math.pi)), 0.095, 0, math.tau, 0.04, 10, z=0.28)
    for k in range(7):
        b.blob(mat("stone2"), (-0.8 + 0.27 * k, -0.66 - 0.05 * (k % 2), 0.12), (0.17, 0.11, 0.12))


def i_root(b):
    b.strand("oak", [V((0, 0.95, 0)), V((0.03, 0.45, 0.05)), V((0, 0.0, 0.05))], [0.23, 0.25, 0.3])
    for k, (x, y) in enumerate(((-0.9, -0.5), (-0.55, -0.88), (-0.08, -0.95), (0.4, -0.9), (0.9, -0.52))):
        b.strand("oak" if k % 2 else "wood", [V((x * 0.12, 0.05, 0.08)), V((x * 0.5, -0.28, 0.12)), V((x * 0.8, y * 0.72, 0.05)), V((x, y, 0))], [0.18, 0.14, 0.09], tip=True)
    for x, y, d in ((-0.25, 0.75, -1), (0.27, 0.6, 1), (-0.27, 0.38, -1)):
        b.leaf("leaf2", (x, y, 0.2), (d, 0.5, 0), 0.5, 0.16)


def i_rite(b):
    ring_of(b, "purple", 0.8, 0.07)
    pts = [V((math.cos(a) * 0.8, math.sin(a) * 0.8, 0.12)) for a in (math.pi / 2 + k * math.tau / 3 for k in range(3))]
    for k in range(3):
        b.rod(mat("g_violet"), pts[k], (0, 0, 0.12), 0.05)
        b.blob(mat("g_violet"), pts[k], (0.17,) * 3)
    b.blob(mat("g_red"), (0, 0, 0.15), (0.26, 0.26, 0.2))
    b.blob(mat("dark"), (0, 0, 0.33), (0.06, 0.2, 0.06))


def i_army(b):
    for x, y in ((-0.5, -0.25), (0.5, -0.25), (0.0, 0.3)):
        b.blob(mat("steel"), (x, y + 0.2, 0.1), (0.24, 0.26, 0.24))
        b.cone(mat("blue"), (x, y - 0.45, 0), (x, y, 0), 0.32, radius2=0.2)


def i_base(b):
    b.box(mat("stone3"), (0, -0.3, 0), (1.1, 0.9, 0.4), bevel=0.06)
    b.plate("blue", [(-0.85, 0.1), (0, 0.85), (0.85, 0.1)], 0.1, 0.16)
    b.box(mat("wood"), (0, -0.48, 0.2), (0.34, 0.56, 0.12), bevel=0.04)


def i_fullscreen(b):
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.strand("steel", [V((sx * 0.75, sy * 0.3, 0)), V((sx * 0.75, sy * 0.75, 0)), V((sx * 0.3, sy * 0.75, 0))], [0.1, 0.1, 0.1])


# upgrades

def u_tower_shield(b):
    k = [(-0.55, 0.8), (0, 0.95), (0.55, 0.8), (0.58, -0.7), (0, -0.95), (-0.58, -0.7)]
    b.plate("steel", k, 0, 0.2, "gold")
    b.rod(mat("gold"), (0, 0.72, 0.15), (0, -0.72, 0.15), 0.09)
    b.rod(mat("gold"), (-0.42, 0.25, 0.15), (0.42, 0.25, 0.15), 0.09)
    b.blob(mat("blue"), (0, 0.25, 0.24), (0.17, 0.17, 0.12))


def u_blessed_silver(b):
    b.arc("g_white", (0, 0.55), 0.42, 0, math.tau, 0.07, 22, z=0.1)
    for x, y, r in ((-0.38, -0.3, 0.42), (0.45, -0.42, 0.34)):
        b.box(mat("steel"), (x, y, 0.1), (r * 0.52, r * 2, 0.24), bevel=0.07)
        b.box(mat("steel"), (x, y, 0.1), (r * 2, r * 0.52, 0.24), bevel=0.07)


def u_deadly_shot(b):
    a, c = V((-0.8, -0.8, 0.1)), V((0.62, 0.62, 0.1))
    b.rod(mat("dark"), a, c, 0.055)
    b.gem("steel", (0.68, 0.68, 0.1), 0.17, 0.32, (1, 1, 0))
    d, s = V((0.707, 0.707, 0)), V((-0.707, 0.707, 0))
    for sd in (-1, 1):
        for k in range(3):
            b.leaf("red", a + d * (0.08 + 0.14 * k) + V((0, 0, 0.05)), s * sd - d * 0.6, 0.38, 0.09)
    for k in range(3):
        b.blob(mat("g_red"), (0.78 - 0.02 * k, 0.3 - 0.22 * k, 0.1), (0.075 - 0.012 * k, 0.1 - 0.015 * k, 0.07))


def u_forbidden_rite(b):
    i_rite(b)


def u_draconic_aspect(b):
    w = V((-0.75, -0.75, 0.15))
    tips = [V((-0.55, 0.92, 0.1)), V((0.15, 0.85, 0.1)), V((0.7, 0.45, 0.1)), V((0.92, -0.15, 0.1))]
    for k in range(3):
        mid = tips[k].lerp(tips[k + 1], 0.5).lerp(w, 0.24)
        b.sheet(mat("red"), [w, tips[k + 1], mid, tips[k]], [[0, 1, 2], [0, 2, 3]])
    for t in tips:
        b.strand("skin", [w, w.lerp(t, 0.5) + V((0, 0, 0.12)), t], [0.12, 0.08], tip=True)
    b.blob(mat("skin"), w, (0.16,) * 3)


def u_bloodmoon(b):
    b.blob(mat("g_red"), (0.08, 0.2, -0.3), (0.72, 0.72, 0.4))
    b.blob(mat("red"), (0.3, 0.42, 0.02), (0.16, 0.14, 0.08))
    b.blob(mat("red"), (-0.15, 0.55, 0.0), (0.11, 0.1, 0.07))
    # a wolf's head, howling at it
    b.strand("iron", [V((-0.55, -0.95, 0.2)), V((-0.35, -0.45, 0.3)), V((-0.12, -0.12, 0.3))], [0.4, 0.3, 0.2])
    b.strand("iron", [V((-0.12, -0.12, 0.3)), V((0.12, 0.2, 0.3))], [0.18, 0.08])
    b.strand("iron", [V((0.02, -0.22, 0.3)), V((0.28, 0.0, 0.3))], [0.12, 0.05])
    b.cone(mat("iron"), (-0.32, -0.15, 0.3), (-0.62, 0.12, 0.3), 0.13)
    b.blob(mat("g_red"), (-0.14, -0.08, 0.5), (0.05,) * 3)


def u_briarthorn(b):
    b.strand("wood", [V((-0.8, -0.85, 0)), V((-0.3, -0.25, 0.05)), V((0.2, 0.3, 0.05)), V((0.6, 0.65, 0))], [0.09, 0.085, 0.075, 0.06])
    b.gem("steel", (0.7, 0.75, 0.0), 0.12, 0.28, (0.8, 0.7, 0))
    for k in range(6):
        f = 0.12 + 0.13 * k
        p = V((-0.8, -0.85, 0.05)).lerp(V((0.6, 0.65, 0.05)), f)
        s = 1 if k % 2 else -1
        b.cone(mat("oak"), p, p + V((-0.2 * s + 0.08, 0.2 * s + 0.08, 0.1)), 0.05)
    for ring, (n, r, long) in enumerate(((5, 0.12, 0.42), (5, 0.04, 0.3))):
        for k in range(n):
            a = k * math.tau / n + ring * 0.6
            b.leaf("red", (0.35 + r * math.cos(a), -0.4 + r * math.sin(a), 0.1 + 0.12 * ring), (math.cos(a), math.sin(a), 0), long, 0.2)
    b.blob(mat("g_gold"), (0.35, -0.4, 0.3), (0.08,) * 3)


def u_verdant(b):
    b.leaf("leaf2", (-0.55, -0.85, 0), (0.5, 1, 0), 1.65, 0.52)
    b.strand("leaf", [V((-0.6, -0.95, 0.05)), V((-0.15, -0.05, 0.14)), V((0.15, 0.55, 0.08))], [0.05, 0.04, 0.02])
    for x, y, r in ((0.62, -0.1, 0.09), (0.45, -0.5, 0.07), (0.8, 0.35, 0.06), (-0.55, 0.45, 0.08), (-0.75, 0.05, 0.05)):
        b.blob(mat("g_green"), (x, y, 0.2), (r,) * 3)


def u_wildfervor(b):
    for k in range(3):
        x = (k - 1) * 0.46
        b.strand("g_gold", [V((x + 0.28, 0.85 - 0.1 * abs(k - 1), 0)), V((x + 0.05, 0.3, 0.05)), V((x - 0.1, -0.3, 0.05)), V((x - 0.32, -0.88 + 0.12 * abs(k - 1), 0))], [0.03, 0.13, 0.12], tip=True)


def u_swiftmoss(b):
    b.blob(mat("moss"), (0.3, -0.25, 0), (0.5, 0.42, 0.3))
    for k in range(16):
        a = k * 2.4
        r = 0.4 * math.sqrt((k + 0.5) / 16)
        b.leaf("leaf2" if k % 3 else "leaf", (0.3 + r * math.cos(a), -0.25 + r * math.sin(a), 0.25), (1, 0.4 * math.sin(a), 0), 0.32, 0.08)
    for y, x0, x1 in ((0.72, -0.8, 0.45), (0.42, -0.95, 0.1), (0.05, -0.95, -0.2), (-0.35, -0.9, -0.32)):
        b.strand("g_white", [V((x0, y, 0.1)), V(((x0 + x1) / 2, y + 0.06, 0.1)), V((x1, y, 0.1))], [0.01, 0.055, 0.045])
    b.arc("g_white", (0.45, 0.56), 0.16, math.pi / 2, -math.pi * 0.8, 0.045, 10, z=0.1)


def u_mossguard(b):
    b.blob(mat("oak"), (0, 0, 0), (0.78, 0.78, 0.2))
    b.arc("wood2", (0, 0), 0.78, 0, math.tau, 0.1, 26, z=0.05)
    for k in range(34):
        a, r = k * 2.4, 0.66 * math.sqrt((k + 0.5) / 34)
        b.leaf("moss" if k % 3 == 0 else "leaf", (r * math.cos(a), r * math.sin(a), 0.2), (math.cos(a + 0.5), math.sin(a + 0.5), 0), 0.28, 0.1)
    b.blob(mat("g_teal"), (0, 0, 0.32), (0.15, 0.15, 0.1))
    for k in range(8):
        a = k * math.tau / 8
        b.blob(mat("g_teal"), (0.78 * math.cos(a), 0.78 * math.sin(a), 0.18), (0.055,) * 3)


def u_moonwings(b):
    b.arc("g_white", (0, 0.62), 0.26, math.pi * 0.85, math.pi * 2.15, 0.07, 14, taper=True, z=0.1)
    for s in (-1, 1):
        for dy, long, w in ((0.35, 0.95, 0.2), (-0.32, 0.8, 0.18)):
            b.leaf("white", (0.04 * s, -0.15, 0.1), (s, dy, 0), long, w)
            b.strand("g_cyan", [V((0.06 * s, -0.15, 0.14)), V((s * long * 0.8 * 0.94, -0.15 + dy * long * 0.75, 0.16))], [0.025, 0.012])
    b.strand("steel", [V((0, 0.12, 0.15)), V((0, -0.2, 0.18)), V((0, -0.9, 0.1))], [0.11, 0.09, 0.035])


def u_rabidfangs(b):
    b.blob(mat("skin"), (0, 0.62, 0), (0.8, 0.3, 0.25))
    for x, long in ((-0.4, 1.05), (0.4, 1.05), (-0.12, 0.42), (0.12, 0.42)):
        b.strand("bone", [V((x, 0.55, 0.15)), V((x * 1.02, 0.55 - long * 0.55, 0.2)), V((x * 0.86, 0.55 - long, 0.12))], [0.15 if long > 0.6 else 0.1, 0.12 if long > 0.6 else 0.06], tip=True)
    for x, y, r in ((-0.36, -0.68, 0.1), (-0.3, -0.9, 0.06), (0.37, -0.65, 0.08), (0.05, 0.05, 0.06), (0.36, -0.84, 0.055)):
        b.blob(mat("g_green"), (x, y, 0.2), (r, r * 1.2, r))


def u_deathfrenzy(b):
    for k in range(12):
        a = k * math.tau / 12
        w = V((math.cos(a), math.sin(a), 0))
        b.cone(mat("g_red"), w * 0.45 - V((0, 0, 0.2)), w * (0.98 if k % 2 else 0.8) - V((0, 0, 0.2)), 0.13)
    b.skull((0, 0.02, 0.1), 0.6, horns=False, eyes="g_red")


def u_infernal_pact(b):
    ring_of(b, "g_fire", 0.84, 0.065)
    pts = [V((math.cos(a) * 0.82, math.sin(a) * 0.82, 0.1)) for a in (-math.pi / 2 + k * math.tau / 5 for k in range(5))]
    for k in range(5):
        b.rod(mat("g_fire"), pts[k], pts[(k + 2) % 5], 0.045)
    b.skull((0, 0.03, 0.2), 0.3, eyes="g_hot")


def u_ironbark(b):
    k = [(-0.55, 0.8), (0, 0.95), (0.55, 0.8), (0.62, 0.0), (0.0, -0.95), (-0.62, 0.0)]
    b.plate("wood", k, 0, 0.2, "wood2")
    for j in range(7):
        x = -0.42 + 0.14 * j
        b.strand("oak" if j % 2 else "wood2", [V((x, 0.72, 0.14)), V((x + 0.03, 0.2, 0.17)), V((x * 0.7, -0.55 + 0.5 * abs(x), 0.14))], [0.06, 0.075, 0.05])
    for y, w in ((0.42, 0.6), (-0.12, 0.55)):
        b.rod(mat("steel"), (-w, y, 0.2), (w, y, 0.2), 0.085)
        for x in (-w * 0.75, 0, w * 0.75):
            b.blob(mat("iron"), (x, y, 0.29), (0.055,) * 3)
    b.blob(mat("g_teal"), (0, 0.15, 0.24), (0.13, 0.13, 0.1))


OUT = os.path.join(ROOT, "assets", "ui")


def main():
    global OUT
    args = sys.argv[1:]
    if "--out" in args:
        i = args.index("--out")
        OUT = args[i + 1]
        del args[i:i + 2]
    jobs = {}
    for race in GROUND:
        jobs["frame_" + race] = lambda b, race=race: (globals()[race + "_frame"](b), frame("frame_" + race, b, 9.6, 96 * PX), ground(race))
        jobs["slot_" + race] = lambda b, race=race: (globals()[race + "_slot"](b), nine("slot_" + race, b, 4.0, 40 * PX, 1.93, (tuple(c * 1.55 for c in GROUND[race][0]), 3), 40 * PX))
    for n, fn in list(globals().items()):
        if n[:2] in ("i_", "u_"):
            jobs["icon_" + ("research_" if n[0] == "u" else "") + n[2:]] = lambda b, n=n, fn=fn: (fn(b), save("icon_" + ("research_" if n[0] == "u" else "") + n[2:], picture(b, 2.3, 128)[0]))
    for name, job in jobs.items():
        if args and name not in args:
            continue
        job(B(name))
        print(name)


if __name__ == "__main__":
    main()
