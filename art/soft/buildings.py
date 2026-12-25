"""Renders buildings without Blender, by running the scripts in art/blender (buildings.py,
abyssal_buildings.py, faedrel_buildings.py) with stand-ins for Blender, the way render.py does for
units: the same models, textures, lights, ground pad, cast shadow, construction stages and anchors.

    python art/soft/buildings.py abyssal_buildings.py hellmaw [--out dir] [--still]
Name the buildings to render. --still leaves out the construction stages. --out writes the sprites
and sprite_info.gd somewhere else (it is copied there first).
"""
import ctypes
import math
import os
import runpy
import shutil
import sys
import types

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import render as R  # noqa: E402

FAR = 1e9
textures = [None]                                        # index -> (kind, axes, a, b, c, params, bump, weather)


class Tex(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_int), ("axes", ctypes.c_int), ("a", ctypes.c_float * 3), ("b", ctypes.c_float * 3), ("c", ctypes.c_float * 3),
                ("p", ctypes.c_float * 4), ("bump", ctypes.c_float), ("weather", ctypes.c_float)]


def textured(mat, kind, axes, a, b, c, p, bump, weather):
    textures.append((kind, axes, a, b, c, p, bump, weather))
    mat.tex = len(textures) - 1
    return mat


def bricks(name, c1, c2, mortar, brick_w, row_h, axes="x+y,z", mortar_size=0.02, bump=0.5, rough=0.85, team=False, weather=0.3):
    m = R.Material(name, c1, rough=rough, team=team)
    return textured(m, 1, {"x+y,z": 0, "x,z": 1, "y,z": 2, "x,y": 3}[axes], c1, c2, mortar, (brick_w, row_h, mortar_size, 0), bump * 0.03, weather)


def rough_surface(name, dark, light, scale=8.0, bump=0.4, rough=0.85, voronoi=False, team=False):
    return textured(R.Material(name, light, rough=rough, team=team), 3 if voronoi else 2, 0, dark, light, dark, (scale, 0, 0, 0), bump * 0.04, 0.25)


class Shape:
    """One Blender object's worth of primitives."""
    def __init__(self, at):
        self.at, self.parts, self.clip, self.hidden, self.cap = np.array(tuple(R.Vector(at))), [], FAR, False, []


class Builder(R.Builder):
    """render.py's, remembering which primitives make up one object and where its origin is."""
    def __init__(self, name):
        super().__init__(name)
        self.shapes, self._shape, self._made, self._into = [], None, {}, None

    def _whole(self, at, make):
        if self._shape is not None:
            return make()
        self._shape = Shape(at)
        make()
        self.shapes.append(self._shape)
        if self._into is not None:
            self._into.append(self._shape)
        self._shape = None

    def _add(self, kind, mat, m, r0=1.0, r1=1.0):
        self._shape.parts.append((kind, mat, np.asarray(m), r0, r1))

    def rebuild(self, key):
        def enter():
            old = {id(s) for s in self._made.get(key, [])}
            self.shapes = [s for s in self.shapes if id(s) not in old]
            self._made[key] = self._into = []
        return R._Scope(enter, lambda: setattr(self, "_into", None))

    def blob(self, mat, center, radii, rot=(0, 0, 0)):
        self._whole(center, lambda: R.Builder.blob(self, mat, center, radii, rot))

    def cone(self, mat, base, tip, radius, verts=12, radius2=0.0, smooth=False):
        a, c = R.Vector(base), R.Vector(tip)
        if verts <= 8 and not smooth and self._shape is None:            # few-sided: facets, as Blender makes them
            return self.facets(mat, a, c, radius, radius2, verts)
        self._whole((a + c) / 2, lambda: R.Builder.cone(self, mat, base, tip, radius, verts, radius2, smooth))

    def facets(self, mat, a, c, r0, r1, n):
        turn = R._along(c - a)
        ring = [turn @ np.array([math.sin(k / n * math.tau), math.cos(k / n * math.tau), 0.0]) for k in range(n)]
        low, high = [np.array(tuple(a)) + r0 * p for p in ring], [np.array(tuple(c)) + r1 * p for p in ring]
        verts = low + high
        faces = [[k, (k + 1) % n, n + (k + 1) % n, n + k] for k in range(n)] + [list(range(n)), list(range(n, 2 * n))]
        self.mesh(mat, verts, faces, at=(a + c) / 2)

    def rod(self, mat, a, b, radius, verts=16, bevel=0.0):
        self._whole((R.Vector(a) + R.Vector(b)) / 2, lambda: R.Builder.cone(self, mat, a, b, radius, radius2=radius))

    def ring(self, mat, center, major, minor, axis="X"):
        self._whole(center, lambda: R.Builder.ring(self, mat, center, major, minor, axis))

    def box(self, mat, center, dims, bevel=0.03, rot=(0, 0, 0)):
        self._whole(center, lambda: R.Builder.box(self, mat, center, dims, bevel, rot))

    def mesh(self, mat, verts, faces, at=(0, 0, 0), smooth=False):
        def make():
            v = [np.array(tuple(R.Vector(p))) for p in verts]
            for f in faces:
                for k in range(1, len(f) - 1):
                    tri = np.stack([v[f[0]], v[f[k]] - v[f[0]], v[f[k + 1]] - v[f[0]]])
                    if np.linalg.norm(np.cross(tri[1], tri[2])) > 1e-9:
                        self._shape.parts.append((3, mat, tri, 0, 0))
        self._whole(at, make)


def mesh(b, mat, verts, faces, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, smooth=False):
    turn, at = R.euler(rot), np.array(tuple(R.Vector(loc)))
    b.mesh(mat, [turn @ np.array(tuple(v), float) + at for v in verts], faces, at=loc)


def span(part):
    """A primitive's (lowest, highest) corner."""
    kind, _mat, m, r0, r1 = part
    if kind == 3:
        p = np.stack([m[0], m[0] + m[1], m[0] + m[2]])
        return p.min(0), p.max(0)
    a, t = m[:3, :3], m[:3, 3]
    if kind == 0:
        e = np.sqrt((a ** 2).sum(1))
    elif kind == 2:
        e = np.abs(a).sum(1)
    else:
        z = a[:, 2] / np.linalg.norm(a[:, 2])
        flat = np.sqrt(np.maximum(1 - z ** 2, 0))
        p, q = t, t + a[:, 2]
        return np.minimum(p - r0 * flat, q - r1 * flat), np.maximum(p + r0 * flat, q + r1 * flat)
    return t - e, t + e


def lid(shape, cut):
    """The flat top of a shape made of triangles, sawn off at height `cut` (tracing closes the rest)."""
    tris = [p for p in shape.parts if p[0] == 3]
    pts = []
    for _, _, m, _, _ in tris:
        c = [m[0], m[0] + m[1], m[0] + m[2]]
        for p, q in ((c[0], c[1]), (c[1], c[2]), (c[2], c[0])):
            if (p[2] - cut) * (q[2] - cut) < 0:
                pts.append(p + (q - p) * (cut - p[2]) / (q[2] - p[2]))
    if len(pts) < 3 or np.ptp([p[0] for p in pts]) < 0.02 or np.ptp([p[1] for p in pts]) < 0.06:
        return []
    mid = np.mean(pts, 0)
    pts.sort(key=lambda p: math.atan2(p[1] - mid[1], p[0] - mid[0]))
    down = np.array([0, 0, -2e-3])
    return [(3, tris[0][1], np.stack([mid + down, p - mid, q - mid]), 0, 0) for p, q in zip(pts, pts[1:] + pts[:1])]


def prims(shapes):
    flat = [(s, p) for s in shapes if not s.hidden for p in s.parts + s.cap]
    out = (R.Prim * max(len(flat), 1))()
    for o, (s, (kind, mat, m, r0, r1)) in zip(out, flat):
        o.kind, o.r0, o.r1, o.clip, o.tex = kind, r0, r1, s.clip, getattr(mat, "tex", 0)
        o.org[:] = s.at.tolist()
        o.col[:] = mat.rgb
        o.metal, o.rough, o.emit, o.team = mat.metal, mat.rough, mat.emit, int(mat.team)
        lo, hi = span((kind, mat, m, r0, r1))
        o.bc[:], o.br = ((lo + hi) / 2).tolist(), float(np.linalg.norm(hi - lo) / 2 * 1.001 + 1e-4)
        if kind == 3:
            o.inv[:9] = m.ravel().tolist()
        else:
            o.inv[:] = np.linalg.inv(m)[:3].ravel().tolist()
    return out, len(flat)


def srgb(rgb):
    rgb = np.clip(rgb, 0, 1)
    return np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)


def install(B, C):
    """Puts the stand-ins into the real buildings.py (B)."""
    f = ctypes.c_float
    el = math.radians(B.SHADOW_SUN_ELEVATION)
    g = R.Vector((13.0, -16.0 / B.SIN_E, 0.0)).normalized()
    sun = (-g.x * math.cos(el), -g.y * math.cos(el), math.sin(el))

    class Stage:
        def __init__(self, ortho, look_z):
            self.ortho, self.look_z, self.size = ortho, look_z, int(round(ortho * B.PX_PER_UNIT))
            R._lib = R._lib or R._library()

        def anchor(self):
            return self.size / 2, self.size / 2 + self.look_z * B.COS_E * B.PX_PER_UNIT

        def shoot(self, seen, shade, lights):
            tex = (Tex * len(textures))()
            for t, spec in zip(tex, textures):
                if spec:
                    t.kind, t.axes = spec[0], spec[1]
                    t.a[:], t.b[:], t.c[:], t.p[:] = spec[2], spec[3], spec[4], spec[5]
                    t.bump, t.weather = spec[6], spec[7]
            (a, na), (s, ns) = prims(seen), prims(shade)
            out = np.zeros((self.size, self.size, 5), np.float32)
            R._lib.render(a, na, tex, s, ns, self.size, 4, f(self.ortho), (f * 3)(0, 0, self.look_z), f(math.radians(C.ELEVATION)),
                          (f * len(lights))(*lights), len(lights) // 4, (f * 3)(*R.WORLD), out.ctypes.data_as(ctypes.POINTER(f)))
            return np.concatenate([srgb(out[..., :3]), out[..., 3:4]], -1), out[..., 4]

        def render(self, b, ground, team=True):
            color, share = self.shoot(b.shapes, b.shapes, R.LIGHTS)
            s, ns = prims(b.shapes)
            dark = np.zeros((self.size, self.size), np.float32)
            R._lib.ground_shadow(s, ns, self.size, 8, f(self.ortho), (f * 3)(0, 0, self.look_z), f(math.radians(C.ELEVATION)), (f * 3)(*sun), dark.ctypes.data_as(ctypes.POINTER(f)))
            base = np.zeros_like(color)
            base[..., 1], base[..., 3] = 0.02, dark * B.SHADOW_ALPHA
            if ground and ground.shapes:
                fill = R.LIGHTS[4:7] + [-R.LIGHTS[7]]
                pad, _ = self.shoot(ground.shapes, b.shapes, [*sun, 3.5, *fill])
                base = B._over(B.wear_edges(pad, self.anchor()), base)
            out = B._over(color, base)
            layer = None
            if team:
                layer = color.copy()
                layer[..., 3] *= share
            flash = color.copy()
            flash[..., :3] = 1.0
            return out, layer, flash

    def stage_cut(b, frac, rising):
        marks = []
        for s in b.shapes:
            lo, hi = (np.array(v) for v in zip(*(span(p) for p in s.parts)))
            lo, hi = lo.min(0), hi.max(0)
            mid = (lo + hi) / 2
            inside = any(abs(mid[0] - cx) <= w / 2 + 0.3 and abs(mid[1] - cy) <= d / 2 + 0.3 for cx, cy, w, d in rising)
            marks.append((s, lo[2], hi[2], inside))
        cut = max(hi for _, _, hi, ok in marks if ok) * frac
        for s, lo, hi, ok in marks:
            s.hidden, s.clip = not ok or lo >= cut, cut if hi > cut else FAR
            s.cap = lid(s, cut) if ok and lo < cut < hi else []

        def undo():
            for s, *_ in marks:
                s.hidden, s.clip, s.cap = False, FAR, []
        return cut, undo

    B.Stage, B.stage_cut, B.mesh, B.bricks, B.rough_surface = Stage, stage_cut, mesh, bricks, rough_surface
    B.clear_all = lambda: textures.__delitem__(slice(1, None))
    B.crystal_material = lambda: R.Material("crystal", (0.02, 0.18, 0.6), rough=0.08, emit=1.1)


def load():
    """art/blender/buildings.py with the stand-ins in place, and `common`."""
    C = types.ModuleType("common")
    C.material = R.Material
    C.Builder, C.ELEVATION, C.DIRECTIONS = Builder, 55.0, R.DIRECTIONS
    C.reset_scene = lambda: None

    def save(px, path):
        Image.fromarray((np.clip(px, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(path)
    C._save = save
    maths = types.ModuleType("mathutils")
    maths.Vector, maths.Euler = R.Vector, R.Euler
    maths.noise = types.ModuleType("mathutils.noise")
    sys.modules.update({"common": C, "mathutils": maths, "mathutils.noise": maths.noise, "bpy": types.ModuleType("bpy"), "bmesh": types.ModuleType("bmesh")})
    sys.path.insert(0, R.UNITS)
    import importlib.util
    spec = importlib.util.spec_from_file_location("buildings", os.path.join(R.UNITS, "buildings.py"))
    B = importlib.util.module_from_spec(spec)
    sys.modules["buildings"] = B
    spec.loader.exec_module(B)
    install(B, C)
    return B, C


def main():
    args, out, still = sys.argv[1:], None, False
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
    if "--still" in args:
        still = True
        args.remove("--still")
    script, names = args[0], args[1:]
    sys.argv = [script, "--", *names]
    B, C = load()
    if still:
        B.STAGE_CUTS = ()
    if out:
        os.makedirs(out, exist_ok=True)
        shutil.copy(os.path.join(B.OUT, "sprite_info.gd"), out)
        B.OUT = B.PREVIEW = out
    if script == "buildings.py":
        B.main()
    else:
        runpy.run_path(os.path.join(R.UNITS, script), run_name="__main__")


if __name__ == "__main__":
    main()
