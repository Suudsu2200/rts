"""Shared pieces for the Faedrel (docs/faedrel.md): the race's palette and a few organic parts.
Figures face +X with Z up and stand on Z = 0; +Y is the figure's left, as in people.py.

Palette (Blender colours are linear): deep moss green, dark wet bark, fungal cream, and the
race's signature bioluminescent teal glow, with soft violet for fae light and amber for warm
accents. Team colour goes on the big soft shapes (caps, leaf hair, crowns, collars, dresses).
"""
import math
import random

from mathutils import Vector

import common as C


class Mats:
    def __init__(self):
        self.team = C.material("team_leaf", (1, 1, 1), rough=0.7, team=True)
        self.team_glow = C.material("team_glow", (1, 1, 1), rough=0.4, emit=0.0, team=True)
        self.moss = C.material("moss", (0.03, 0.08, 0.02), rough=0.9)
        self.moss_light = C.material("moss_light", (0.07, 0.16, 0.03), rough=0.85)
        self.leaf = C.material("leaf", (0.04, 0.14, 0.03), rough=0.65)
        self.bark = C.material("bark", (0.05, 0.03, 0.015), rough=0.9)
        self.bark_light = C.material("bark_light", (0.11, 0.07, 0.035), rough=0.85)
        self.wood = C.material("living_wood", (0.2, 0.12, 0.05), rough=0.7)
        self.cream = C.material("fungal_cream", (0.75, 0.62, 0.42), rough=0.75)
        self.gill = C.material("gill", (0.55, 0.42, 0.28), rough=0.8)
        self.glow = C.material("glow_teal", (0.1, 1.0, 0.75), rough=0.3, emit=1.6)
        self.glow_dim = C.material("glow_teal_dim", (0.05, 0.6, 0.45), rough=0.4, emit=0.7)
        self.violet = C.material("glow_violet", (0.55, 0.3, 1.0), rough=0.3, emit=1.5)
        self.amber = C.material("glow_amber", (1.0, 0.6, 0.15), rough=0.3, emit=1.4)
        self.stone = C.material("old_stone", (0.12, 0.13, 0.12), rough=0.85)
        self.fur = C.material("fur", (0.055, 0.052, 0.05), rough=0.95)
        self.fur_dark = C.material("fur_dark", (0.03, 0.028, 0.025), rough=0.95)
        self.fur_light = C.material("fur_light", (0.22, 0.2, 0.18), rough=0.95)
        self.claw = C.material("claw", (0.06, 0.055, 0.05), rough=0.4)
        self.blood = C.material("blood_glow", (1.0, 0.05, 0.02), rough=0.3, emit=2.0)
        self.rose = C.material("briar_rose", (0.6, 0.01, 0.03), rough=0.5, emit=0.25)
        self.silver = C.material("moon_silver", (0.55, 0.65, 0.85), metal=0.6, rough=0.25, emit=0.55)
        self.iron_bark = C.material("iron_bark", (0.32, 0.33, 0.36), metal=0.85, rough=0.4)
        self.rune = C.material("rune_blue", (0.2, 0.55, 1.0), rough=0.3, emit=2.0)
        self.skin_wood = C.material("dryad_skin", (0.14, 0.085, 0.04), rough=0.6)
        self.fae_skin = C.material("fae_skin", (0.55, 0.62, 0.45), rough=0.5, emit=0.12)
        self.wing = C.material("fae_wing", (0.08, 0.55, 0.15), rough=0.2, emit=0.45)


def leaf_cluster(b, mat, center, radius, count=7, seed=1, flat=0.7):
    """A rough ball of leaves: overlapping squashed blobs round a centre."""
    rng = random.Random(seed)
    c = Vector(center)
    b.blob(mat, c, (radius * 0.8, radius * 0.8, radius * 0.7 * flat))
    for _ in range(count):
        d = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.4, 0.7))).normalized()
        r = radius * rng.uniform(0.4, 0.6)
        b.blob(mat, c + d * radius * 0.65, (r, r * rng.uniform(0.8, 1.1), r * flat))


class LeafTones:
    """The tones a clump of real leaves is built from, shaded underside to sunlit top."""
    def __init__(self):
        self.team = [C.material("team_leaf_%d" % k, (v, v, v), rough=0.75, team=True) for k, v in enumerate((0.09, 0.19, 0.38, 0.78))]
        self.green = [C.material("leaf_%d" % k, c, rough=0.75) for k, c in enumerate(((0.014, 0.045, 0.01), (0.03, 0.095, 0.018), (0.055, 0.16, 0.028), (0.12, 0.28, 0.05)))]


def leaves(b, tones, center, radii, seed, count=26, size=0.12, heart=0.8, open_=0.0):
    """A clump of real leaves for a unit: a dark heart and pointed blades lying over it like shingles.
    open_ (0..1) flares them out and up, as when the clump is thrown about."""
    rng = random.Random(seed)
    c = Vector(center)
    b.blob(tones[0], c, tuple(r * heart for r in radii))
    for k in range(count):
        h = 1.0 - 1.6 * (k + 0.5) / count
        a = k * 2.39996 + rng.uniform(-0.25, 0.25)
        q = math.sqrt(max(1.0 - h * h, 0.0))
        n = Vector((q * math.cos(a), q * math.sin(a), h))
        p = c + Vector((n.x * radii[0], n.y * radii[1], n.z * radii[2])) * (rng.uniform(0.85, 1.0) + 0.25 * open_)
        d = (Vector((n.x, n.y, 0)) * 0.9 + n * (0.35 + open_) + Vector((rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3), -0.5 + 0.8 * open_))).normalized()
        long = size * rng.uniform(0.8, 1.3)
        tone = tones[min(max(int((h + 0.6) / 1.6 * len(tones) + rng.uniform(-0.6, 0.6)), 0), len(tones) - 1)]
        b.blob(tone, p + d * long * 0.3, (long * 0.62, long * 0.38, long * 0.17), rot=(0.0, math.asin(max(-1.0, min(1.0, -d.z))), math.atan2(d.y, d.x)))


def blade(b, mat, at, way, long, wide, face=(0, 0, 1), curl=0.12):
    """One real leaf: narrow at the stem, broad in the middle, drawn out to a point, creased along its rib and
    curling over. face is roughly which way its upper side looks."""
    at, way = Vector(at), Vector(way).normalized()
    face = Vector(face)
    side = way.cross(face)
    side = side.normalized() if side.length > 0.05 else Vector((0, 1, 0))
    up = side.cross(way).normalized()
    shape = ((0.0, 0.06), (0.2, 0.62), (0.42, 1.0), (0.62, 0.72), (0.82, 0.3), (1.0, 0.0))
    rib = [at + way * long * f + up * long * curl * math.sin(f * 2.6) - up * long * curl * 0.9 * f * f for f, _ in shape]
    verts = list(rib)
    for s in (-1, 1):
        verts += [r + side * s * wide * w - up * wide * 0.32 * w for r, (_, w) in zip(rib, shape)]
    n = len(shape)
    faces = [[i, i + 1, n + i + 1, n + i] for i in range(n - 1)] + [[i, 2 * n + i, 2 * n + i + 1, i + 1] for i in range(n - 1)]
    sheet(b, mat, verts, faces)


def root(b, mat, pts, r0, r1, verts=8):
    """A tapering root or branch through a list of points, radius r0 at the start to r1."""
    n = len(pts) - 1
    for i in range(n):
        ra = r0 + (r1 - r0) * i / n
        rb = r0 + (r1 - r0) * (i + 1) / n
        b.rod(mat, pts[i], pts[i + 1], (ra + rb) / 2, verts=verts)
        if i < n - 1:
            b.blob(mat, pts[i + 1], (rb,) * 3)


def curve(a, c, bend, n=4):
    """Points from a to c bowing out by `bend` (a vector) at the middle."""
    a, c, bend = Vector(a), Vector(c), Vector(bend)
    return [a.lerp(c, k / n) + bend * math.sin(math.pi * k / n) for k in range(n + 1)]


def mushroom(b, cap_mat, stem_mat, base, height, cap_r, tilt=(0.0, 0.0), gill_mat=None, spots=None):
    """A mushroom: a stem up to a domed cap, optionally with gills under it and glowing spots."""
    base = Vector(base)
    top = base + Vector((tilt[0] * height, tilt[1] * height, height))
    b.rod(stem_mat, base, top, cap_r * 0.22, verts=10)
    b.blob(cap_mat, top, (cap_r, cap_r, cap_r * 0.45))
    if gill_mat is not None:
        b.blob(gill_mat, top - Vector((0, 0, cap_r * 0.08)), (cap_r * 0.92, cap_r * 0.92, cap_r * 0.12))
    if spots is not None:
        for k in range(5):
            a = k * 2.4
            p = top + Vector((math.cos(a) * cap_r * 0.55, math.sin(a) * cap_r * 0.55, cap_r * 0.33))
            b.blob(spots, p, (cap_r * 0.13, cap_r * 0.13, cap_r * 0.06))
    return top


def sheet(b, mat, verts, faces, thick=0.012):
    """An open sheet from raw vertices and faces (wings, leaves): solidified a little so both
    sides render."""
    if hasattr(b, "sheet"):                              # art/soft/render.py, which needs no Blender
        return b.sheet(mat, verts, faces)
    import bmesh
    import bpy
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = thick
    return b._finish(o, mat, smooth=False)


def wing(b, mat, root, out, length, width, vein=None):
    """A dragonfly wing: a long ellipse from `root` along `out` (a vector, need not be unit), its
    broad side facing up. vein (a material) draws a glowing rib along it."""
    root, out = Vector(root), Vector(out).normalized()
    side = out.cross(Vector((0, 0, 1)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    pts = [root]
    n = 10
    for k in range(n + 1):
        a = math.pi * k / n
        along = (1 - math.cos(a)) / 2 * length
        w = math.sin(a) * width * (1.0 - 0.3 * k / n)
        pts.append(root + out * along + side * w * 0.5)
    for k in range(n, -1, -1):
        a = math.pi * k / n
        along = (1 - math.cos(a)) / 2 * length
        w = math.sin(a) * width * (1.0 - 0.3 * k / n)
        pts.append(root + out * along - side * w * 0.5)
    faces = [[0, i, i + 1] for i in range(1, len(pts) - 1)]
    sheet(b, mat, pts, faces)
    if vein is not None:
        b.rod(vein, root, root + out * length * 0.92, 0.006, verts=5)
