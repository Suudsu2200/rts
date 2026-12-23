"""Shared pieces for the Abyssal Horde (docs/abyssal.md): goblins, shades and monstrous vermin
under demon overlords. Figures face +X with Z up and stand on Z = 0; +Y is the figure's left, as
in people.py.

Palette (Blender colours are linear): sickly green-grey goblin hide, soot black and rusted iron,
bone, dried-blood crimson, and the race's signature hellfire, an angry orange-red glow, with a
cold violet for shadow magic. Team colour goes on rags, hoods, banners and war paint.
"""
import math
import random

from mathutils import Vector

import common as C


class Mats:
    def __init__(self):
        self.team = C.material("team_rag", (1, 1, 1), rough=0.9, team=True)
        self.team_paint = C.material("team_warpaint", (1, 1, 1), rough=0.5, team=True)
        self.hide = C.material("goblin_hide", (0.16, 0.22, 0.07), rough=0.65)
        self.hide_dark = C.material("goblin_hide_dark", (0.07, 0.1, 0.03), rough=0.7)
        self.rust = C.material("rust_iron", (0.2, 0.08, 0.03), metal=0.7, rough=0.7)
        self.iron = C.material("black_iron", (0.07, 0.065, 0.06), metal=0.85, rough=0.5)
        self.bone = C.material("bone", (0.62, 0.55, 0.4), rough=0.6)
        self.bone_dark = C.material("bone_dark", (0.3, 0.25, 0.17), rough=0.7)
        self.leather = C.material("filthy_leather", (0.12, 0.06, 0.03), rough=0.85)
        self.rag = C.material("rag_brown", (0.1, 0.07, 0.05), rough=0.95)
        self.soot = C.material("soot", (0.02, 0.018, 0.018), rough=0.95)
        self.wood = C.material("dead_wood", (0.12, 0.08, 0.05), rough=0.85)
        self.crimson = C.material("dried_blood", (0.25, 0.01, 0.01), rough=0.5)
        self.flesh = C.material("raw_flesh", (0.2, 0.025, 0.02), rough=0.45)
        self.fire = C.material("hellfire", (1.0, 0.1, 0.01), rough=0.3, emit=3.0)
        self.fire_dim = C.material("hellfire_dim", (0.9, 0.06, 0.01), rough=0.4, emit=1.2)
        self.eye = C.material("eye_yellow", (1.0, 0.85, 0.1), rough=0.3, emit=2.0)
        self.eye_red = C.material("eye_red", (1.0, 0.05, 0.02), rough=0.3, emit=2.5)
        self.shadow = C.material("shade_black", (0.004, 0.002, 0.008), rough=1.0)
        self.shadow_edge = C.material("shade_edge", (0.45, 0.15, 0.9), rough=0.6, emit=1.2)
        self.violet = C.material("void_violet", (0.6, 0.2, 1.0), rough=0.3, emit=2.2)
        self.fur = C.material("vermin_fur", (0.07, 0.06, 0.055), rough=0.95)
        self.fur_mange = C.material("vermin_mange", (0.3, 0.18, 0.16), rough=0.7)
        self.belly = C.material("brood_belly", (0.09, 0.05, 0.04), rough=0.6)
        self.tooth = C.material("yellow_tooth", (0.75, 0.62, 0.3), rough=0.4)
        self.chitin = C.material("chitin", (0.05, 0.04, 0.05), metal=0.2, rough=0.35)
        self.chitin_hi = C.material("chitin_sheen", (0.25, 0.1, 0.3), metal=0.3, rough=0.3)
        self.ichor = C.material("green_ichor", (0.35, 0.9, 0.05), rough=0.2, emit=1.4)


def goblin_head(b, m, at, fwd=(1, 0, 0), scale=1.0, grin=0.0, hood=False, horns=False):
    """A goblin's head: a big bald skull, long drooping ears, a hooked nose, glowing yellow eyes
    and a wide mouth of crooked teeth (grin opens it)."""
    at, fwd = Vector(at), Vector(fwd).normalized()
    side = Vector((0, 0, 1)).cross(fwd).normalized()
    up = fwd.cross(side).normalized()
    k = scale
    b.blob(m.hide, at, (0.17 * k, 0.16 * k, 0.15 * k))
    b.blob(m.hide, at + fwd * 0.07 * k - up * 0.07 * k, (0.12 * k, 0.13 * k, 0.07 * k))      # jaw
    b.cone(m.hide, at + fwd * 0.13 * k, at + fwd * 0.27 * k - up * 0.06 * k, 0.04 * k, verts=8)  # nose
    for s in (-1, 1):
        b.blob(m.eye, at + fwd * 0.13 * k + side * 0.07 * s * k + up * 0.03 * k, (0.03 * k, 0.025 * k, 0.02 * k))
        ear0 = at + side * 0.13 * s * k + up * 0.03 * k
        b.cone(m.hide, ear0, ear0 + side * 0.24 * s * k - fwd * 0.08 * k + up * 0.04 * k, 0.06 * k, verts=8)
    mouth = at + fwd * 0.14 * k - up * (0.08 + 0.03 * grin) * k
    b.blob(m.soot, mouth, (0.03 * k, 0.08 * k, (0.012 + 0.03 * grin) * k))
    for j in range(5):
        y = (j - 2) * 0.03 * k
        b.cone(m.tooth, mouth + side * y + up * 0.012 * k, mouth + side * y - up * 0.03 * k + fwd * 0.005, 0.01 * k, verts=4)
    if hood:
        b.blob(m.team, at - fwd * 0.08 * k + up * 0.06 * k, (0.15 * k, 0.15 * k, 0.13 * k))
        b.cone(m.team, at - fwd * 0.12 * k + up * 0.1 * k, at - fwd * 0.3 * k + up * 0.02 * k, 0.07 * k, verts=8)
    if horns:
        for s in (-1, 1):
            h0 = at + side * 0.08 * s * k + up * 0.12 * k
            mid = h0 + side * 0.08 * s * k + up * 0.14 * k - fwd * 0.05 * k
            b.rod(m.bone_dark, h0, mid, 0.035 * k, verts=8)
            b.cone(m.bone, mid, mid + up * 0.12 * k - fwd * 0.08 * k + side * 0.02 * s * k, 0.03 * k, verts=8)


def spikes(b, mat, center, radius, n, length, seed=1, z=0.0, tilt=0.4):
    """A ring of crooked bone spikes standing out round a centre."""
    rng = random.Random(seed)
    c = Vector(center)
    for k in range(n):
        a = k / n * math.tau + rng.uniform(-0.2, 0.2)
        d = Vector((math.cos(a), math.sin(a), 0))
        base = c + d * radius + Vector((0, 0, z))
        tip = base + d * length * tilt + Vector((0, 0, length * rng.uniform(0.8, 1.2)))
        b.cone(mat, base, tip, length * 0.12, verts=6)
