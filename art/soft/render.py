"""Renders a unit's sprites without Blender, by running its own script from art/blender.

The unit scripts build their models from spheres, cones, cylinders and boxes, so this swaps in a
small stand-in for `common` (and Blender's `mathutils`) and ray-traces the same shapes from the
same camera under the same lights (trace.c). The result is close to Blender's, not identical:
good for adding an animation to a unit when Blender isn't to hand. Rerun the script in Blender
whenever you like; it writes the same files.

Needs numpy, Pillow and a C compiler (gcc):
    python art/soft/render.py centaur.py --only centaur_death --frame 256
--only takes sheet names; without it, everything the script renders is rendered. --facing 1 does only that facing
of an animation, to look at (not for the game). Anything else
(--upgraded, say) is passed on to the script.
"""
import ctypes
import math
import os
import runpy
import subprocess
import sys
import tempfile
import types

import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
UNITS = os.path.join(HERE, "..", "blender")
DIRECTIONS, COLS = 16, 4
TEAM_GREY = (0.62, 0.62, 0.62)
SS = 4          # samples per pixel, each way


class Vector:
    """The parts of mathutils.Vector the unit scripts use."""
    __slots__ = ("x", "y", "z")

    def __init__(self, v=(0.0, 0.0, 0.0)):
        self.x, self.y, self.z = (float(c) for c in v)

    def __iter__(self):
        return iter((self.x, self.y, self.z))

    def __getitem__(self, i):
        return (self.x, self.y, self.z)[i]

    def __len__(self):
        return 3

    def __add__(self, o):
        return Vector(a + b for a, b in zip(self, o))

    __radd__ = __add__

    def __sub__(self, o):
        return Vector(a - b for a, b in zip(self, o))

    def __mul__(self, s):
        return Vector(a * s for a in self)

    __rmul__ = __mul__

    def __truediv__(self, s):
        return Vector(a / s for a in self)

    def __neg__(self):
        return self * -1.0

    @property
    def length(self):
        return math.sqrt(self.dot(self))

    def dot(self, o):
        return sum(a * b for a, b in zip(self, o))

    def cross(self, o):
        a, b = tuple(self), tuple(o)
        return Vector((a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]))

    def normalized(self):
        n = self.length
        return self / n if n > 1e-12 else Vector()

    def normalize(self):
        self.x, self.y, self.z = self.normalized()

    def lerp(self, o, f):
        return self + (Vector(o) - self) * f

    def copy(self):
        return Vector(self)

    def rotate(self, turn):
        self.x, self.y, self.z = turn.m @ np.array(tuple(self))

    def to_track_quat(self, *_axes):
        return _Turn(_along(self))


class _Turn:
    """A rotation, handed back to blob(rot=...) as is."""

    def __init__(self, m):
        self.m = m

    def to_euler(self):
        return self


class Euler:
    def __init__(self, angles=(0.0, 0.0, 0.0), _order="XYZ"):
        self.angles = tuple(angles)

    def to_quaternion(self):
        return _Turn(euler(self.angles))


def _along(d):
    """A rotation taking +Z to d."""
    z = np.array(tuple(Vector(d).normalized()))
    x = np.cross((0.0, 1.0, 0.0) if abs(z[1]) < 0.9 else (1.0, 0.0, 0.0), z)
    x /= np.linalg.norm(x)
    return np.stack([x, np.cross(z, x), z], 1)


def euler(r):
    if isinstance(r, _Turn):
        return r.m
    (cx, sx), (cy, sy), (cz, sz) = ((math.cos(a), math.sin(a)) for a in r)
    return np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) \
        @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])


def affine(m=None, t=(0, 0, 0)):
    a = np.eye(4)
    if m is not None:
        a[:3, :3] = m
    a[:3, 3] = tuple(t)
    return a


class Pivot(dict):
    def __init__(self, parent=None, at=(0, 0, 0)):
        super().__init__(at=tuple(at))
        self.parent = parent
        self._location = Vector(at) - Vector(parent["at"]) if parent is not None else Vector()
        self.rotation_euler = (0, 0, 0)

    @property
    def location(self):
        return self._location

    @location.setter
    def location(self, v):
        self._location = Vector(v)

    def world(self):
        m = affine(euler(self.rotation_euler), self._location)
        return self.parent.world() @ m if self.parent is not None else m


class Material:
    def __init__(self, name, rgb, metal=0.0, rough=0.5, emit=0.0, team=False):
        self.name, self.metal, self.rough, self.emit, self.team = name, metal, rough, emit, team
        self.rgb = TEAM_GREY if team else rgb


class _Scope:
    def __init__(self, enter, leave):
        self.enter, self.leave = enter, leave

    def __enter__(self):
        self.enter()

    def __exit__(self, *_exc):
        self.leave()


class Builder:
    def __init__(self, name):
        self.root = Pivot()
        self.tumble = Pivot(self.root)
        self.ground = Pivot(self.root)                    # what has left its hands: it falls its own way
        self.parts = []
        self._parent = self.tumble
        self._group = None
        self._groups = {}

    def pivot(self, name, at, parent=None):
        return Pivot(parent, at) if parent is not None else self._top(at)

    def _top(self, at):
        p = Pivot(self.tumble, at)
        p.location = at
        return p

    def under(self, pivot):
        saved = self._parent
        return _Scope(lambda: setattr(self, "_parent", pivot), lambda: setattr(self, "_parent", saved))

    def rebuild(self, key):
        def enter():
            old = {id(p) for p in self._groups.get(key, [])}
            self.parts = [p for p in self.parts if id(p) not in old]
            self._groups[key] = self._group = []
        return _Scope(enter, lambda: setattr(self, "_group", None))

    def scale_group(self, key, about, k):
        """Scales the parts made under `key` about a point (they must hang straight off the figure)."""
        about = np.array(tuple(Vector(about)))
        grow = affine(np.diag([k, k, k]), about * (1.0 - k))
        new = [(kind, mat, grow @ m, r0, r1, parent) for kind, mat, m, r0, r1, parent in self._groups[key]]
        old = {id(p) for p in self._groups[key]}
        self.parts = [p for p in self.parts if id(p) not in old] + new
        self._groups[key][:] = new

    def _add(self, kind, mat, m, r0=1.0, r1=1.0):
        m = np.asarray(m)
        part = (kind, mat, affine(t=[-c for c in self._parent["at"]]) @ m, r0, r1, self._parent)
        self.parts.append(part)
        if self._group is not None:
            self._group.append(part)

    def blob(self, mat, center, radii, rot=(0, 0, 0)):
        self._add(0, mat, affine(euler(rot) @ np.diag([float(r) for r in radii]), center))

    def cone(self, mat, base, tip, radius, verts=12, radius2=0.0, smooth=False):
        d = Vector(tip) - Vector(base)
        self._add(1, mat, affine(_along(d) @ np.diag([1.0, 1.0, d.length]), base), radius, radius2)

    def rod(self, mat, a, b, radius, verts=16, bevel=0.0):
        if verts == 4:                                   # a square bar: sword blades
            d = Vector(b) - Vector(a)
            turn = _along(d) @ euler((0, 0, math.pi / 4))
            self._add(2, mat, affine(turn @ np.diag([radius * 0.7071, radius * 0.7071, d.length / 2]), (Vector(a) + Vector(b)) / 2))
            return
        self.cone(mat, a, b, radius, radius2=radius)

    def ring(self, mat, center, major, minor, axis="X"):
        turn = euler({"X": (0, math.pi / 2, 0), "Y": (math.pi / 2, 0, 0), "Z": (0, 0, 0)}[axis])
        pts = [Vector(turn @ np.array([math.cos(k * math.tau / 20) * major, math.sin(k * math.tau / 20) * major, 0.0])) + Vector(center) for k in range(20)]
        for k, p in enumerate(pts):
            self.rod(mat, p, pts[(k + 1) % 20], minor)
            self.blob(mat, p, (minor,) * 3)

    def box(self, mat, center, dims, bevel=0.03, rot=(0, 0, 0)):
        turn, half = euler(rot), np.array([d / 2.0 for d in dims])
        r = min(bevel, half.min() * 0.98)
        if r < 0.012:
            self._add(2, mat, affine(turn @ np.diag(half), center))
            return
        # A box with rounded edges: three slabs, a rod along each edge and a ball at each corner.
        at, inner = np.array(tuple(Vector(center))), half - r
        for i in range(3):
            grow = inner.copy()
            grow[i] = half[i]
            self._add(2, mat, affine(turn @ np.diag(grow), center))
            j, k = (i + 1) % 3, (i + 2) % 3
            for sj in (-1, 1):
                for sk in (-1, 1):
                    a = np.zeros(3)
                    a[i], a[j], a[k] = -inner[i], sj * inner[j], sk * inner[k]
                    b = a.copy()
                    b[i] = inner[i]
                    if inner[i] > 1e-4:
                        self.cone(mat, at + turn @ a, at + turn @ b, r, radius2=r)
        for c in np.ndindex(2, 2, 2):
            self.blob(mat, at + turn @ (inner * (np.array(c) * 2 - 1)), (r, r, r))


    def mesh(self, verts, faces, colours, team, rough, emit=0.0, clear=0.0, rim=0.0):
        """A lot of triangles at once: verts (n, 3), faces (m, 3), and for each face a colour and whether it's team
        (whose colour should be about TEAM_GREY). emit: how much of its colour it gives off, clear: how
        much can be seen through it, rim: how much its edges glow; each for all of them, or for each."""
        pts = np.asarray(verts, float) - np.array(tuple(Vector(self._parent["at"])))
        a, b, c = (pts[faces[:, k]] for k in range(3))
        part = (5, (colours, np.asarray(team), rough, emit, clear, rim), np.stack([a, b - a, c - a], 1), 0.0, 0.0, self._parent)
        self.parts.append(part)
        if self._group is not None:
            self._group.append(part)

    def sheet(self, mat, verts, faces):
        """An open sheet (a wing) as triangles, each kept as a 3 x 3: a corner and two edges."""
        at = np.array(tuple(Vector(self._parent["at"])))
        pts = [np.array(tuple(Vector(p))) - at for p in verts]
        for f in faces:
            for j, k in zip(f[1:], f[2:]):
                part = (3, mat, np.stack([pts[f[0]], pts[j] - pts[f[0]], pts[k] - pts[f[0]]]), 0.0, 0.0, self._parent)
                self.parts.append(part)
                if self._group is not None:
                    self._group.append(part)


class Prim(ctypes.Structure):
    _fields_ = [("kind", ctypes.c_int), ("inv", ctypes.c_float * 12), ("r0", ctypes.c_float), ("r1", ctypes.c_float),
                ("col", ctypes.c_float * 3), ("metal", ctypes.c_float), ("rough", ctypes.c_float), ("emit", ctypes.c_float),
                ("team", ctypes.c_int), ("bc", ctypes.c_float * 3), ("br", ctypes.c_float), ("clip", ctypes.c_float), ("tex", ctypes.c_int),
                ("org", ctypes.c_float * 3)]


FIELDS = np.dtype([(n, "i4" if t is ctypes.c_int else "f4", (t._length_,) if hasattr(t, "_length_") else ()) for n, t in Prim._fields_])


def _library():
    out = os.path.join(tempfile.gettempdir(), "rts_soft_trace.so")
    subprocess.run(["gcc", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-shared", "-fPIC", os.path.join(HERE, "trace.c"), "-o", out, "-lm"], check=True)
    return ctypes.CDLL(out)


def _light(energy, rx, rz):
    d = euler((math.radians(rx), 0, math.radians(rz))) @ np.array([0, 0, 1.0])
    return [*d, energy]


LIGHTS = _light(3.5, 45, -40) + _light(1.2, 65, 150) + _light(2.5, -60, 20)      # common.py setup_stage
WORLD = (0.22, 0.23, 0.26)
_lib = None
stage = {"look": (0.0, 0.0, 0.95), "scale": 3.2}


def shoot(b, size):
    """One picture as [rgba (sRGB, straight alpha), team share], floats 0..1. Where a part's material has `thin` (0..1, how
    solid it is), whatever's behind it shows through."""
    thin = {p[1].thin for p in b.parts if getattr(p[1], "thin", 1.0) < 1.0}
    if thin:
        whole, solid = b.parts, max(thin)                 # (all of them as solid as the most solid: they read as one thing)
        (c1, s1) = _shoot(b, size)
        b.parts = [p for p in whole if getattr(p[1], "thin", 1.0) >= 1.0]
        (c0, s0) = _shoot(b, size)
        b.parts = whole
        w0, w1 = (1 - solid) * c0[..., 3], solid * c1[..., 3]
        a = w0 + w1
        k = np.where(a > 1e-6, w1 / np.maximum(a, 1e-6), 0.0)
        rgb = c0[..., :3] * (1 - k)[..., None] + c1[..., :3] * k[..., None]
        return np.concatenate([rgb, a[..., None]], -1), s0 * (1 - k) + s1 * k
    return _shoot(b, size)


def _shoot(b, size):
    global _lib
    _lib = _lib or _library()
    meshes = [p for p in b.parts if p[0] == 5]
    singles = [p for p in b.parts if p[0] != 5]
    prims = (Prim * (len(singles) + sum(len(p[2]) for p in meshes)))()
    at = len(singles)
    table = np.frombuffer(prims, FIELDS)
    for _, (colours, team, rough, emit, clear, rim), tris, _, _, parent in meshes:
        w = parent.world()
        t = tris @ w[:3, :3].T
        t[:, 0] += w[:3, 3]
        rows = table[at:at + len(t)]
        at += len(t)
        rows["kind"], rows["clip"], rows["rough"], rows["col"], rows["team"], rows["emit"], rows["r1"], rows["r0"] = 3, 1e9, rough, colours, team, emit, clear, rim
        rows["inv"][:, :9] = t.reshape(-1, 9)
        mid = t[:, 0] + (t[:, 1] + t[:, 2]) / 3
        rows["bc"] = mid
        rows["br"] = np.max([np.linalg.norm(q - mid, axis=1) for q in (t[:, 0], t[:, 0] + t[:, 1], t[:, 0] + t[:, 2])], 0) * 1.001
    worlds = {}
    for p, (kind, mat, local, r0, r1, parent) in zip(prims, singles):
        if id(parent) not in worlds:
            worlds[id(parent)] = parent.world()
        if kind == 3:                                    # a triangle: turned about, not inverted
            w = worlds[id(parent)]
            tri = np.stack([w[:3, :3] @ local[0] + w[:3, 3], w[:3, :3] @ local[1], w[:3, :3] @ local[2]])
            p.kind, p.r0, p.r1, p.clip = 3, 0.0, 0.0, 1e9
            p.inv[:] = tri.ravel().tolist() + [0.0, 0.0, 0.0]
            p.col[:] = mat.rgb
            p.metal, p.rough, p.emit, p.team = mat.metal, mat.rough, mat.emit, int(mat.team)
            p.bc[:] = (tri[0] + (tri[1] + tri[2]) / 3).tolist()
            p.br = float(max(np.linalg.norm(q - np.array(p.bc[:])) for q in (tri[0], tri[0] + tri[1], tri[0] + tri[2]))) * 1.001
            continue
        m = worlds[id(parent)] @ local
        p.kind, p.r0, p.r1, p.clip = kind, r0, r1, 1e9
        p.inv[:] = np.linalg.inv(m)[:3].ravel().tolist()
        p.col[:] = mat.rgb
        p.metal, p.rough, p.emit, p.team = mat.metal, mat.rough, mat.emit, int(mat.team)
        a = m[:3, :3]
        if kind == 1:                                    # sphere round the frustum
            r = max(r0, r1)
            p.bc[:] = (m[:3, 3] + a[:, 2] * 0.5).tolist()
            p.br = math.hypot(np.linalg.norm(a[:, 2]) * 0.5, r) * 1.001
        else:
            p.bc[:] = m[:3, 3].tolist()
            p.br = (max(np.linalg.norm(a[:, i]) for i in range(3)) if kind == 0 else np.linalg.norm(np.abs(a).sum(1))) * 1.001
    f = ctypes.c_float
    out = np.zeros((size, size, 5), np.float32)
    _lib.render(prims, len(prims), None, prims, len(prims), size, SS, f(stage["scale"]), (f * 3)(*stage["look"]), f(math.radians(stage.get("tilt", 55.0))),
                (f * len(LIGHTS))(*LIGHTS), len(LIGHTS) // 4, (f * 3)(*WORLD), out.ctypes.data_as(ctypes.POINTER(f)))
    rgb = np.clip(out[..., :3], 0, 1)
    rgb = np.where(rgb <= 0.0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - 0.055)
    return np.concatenate([rgb, out[..., 3:4]], -1), out[..., 4]


def _write(name, color, share, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    team, flash = color.copy(), color.copy()
    team[..., 3] *= share
    flash[..., :3] = 1.0
    for suffix, a in (("", color), ("_team", team), ("_flash", flash)):
        Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA").save(os.path.join(out_dir, name + suffix + ".png"))


def main():
    args = sys.argv[1:]
    script = args.pop(0)
    frame, only, out, rest, one = 128, None, None, [], None
    while args:
        a = args.pop(0)
        if a == "--frame":
            frame = int(args.pop(0))
        elif a == "--only":
            only = args.pop(0).split(",")
        elif a == "--out":
            out = args.pop(0)
        elif a == "--facing":
            one = int(args.pop(0))
        else:
            rest.append(a)                               # the script's own, such as --upgraded

    def turn(b, i, dirs=DIRECTIONS):
        b.root.rotation_euler = (0, 0, -i * math.tau / dirs)

    def render_unit(b, name, out_dir, **_kw):
        if only and name not in only:
            return
        color, share = np.zeros((4 * frame, COLS * frame, 4)), np.zeros((4 * frame, COLS * frame))
        for i in range(DIRECTIONS):
            turn(b, i)
            at = (slice(i // COLS * frame, (i // COLS + 1) * frame), slice(i % COLS * frame, (i % COLS + 1) * frame))
            color[at], share[at] = shoot(b, frame)
        _write(name, color, share, out or out_dir)

    def render_animation(b, name, frames, pose, out_dir, dirs=DIRECTIONS, **_kw):
        if only and name not in only:
            return
        ways = range(dirs) if one is None else [one]
        color, share = np.zeros((len(ways) * frame, frames * frame, 4)), np.zeros((len(ways) * frame, frames * frame))
        for f in range(frames):
            per_facing = getattr(pose, "per_facing", False)
            if not per_facing:
                pose(f / frames)
            for row, i in enumerate(ways):
                if per_facing:
                    pose(f / frames, i)
                turn(b, i, dirs)
                at = (slice(row * frame, (row + 1) * frame), slice(f * frame, (f + 1) * frame))
                color[at], share[at] = shoot(b, frame)
        _write(name, color, share, out or out_dir)

    def shoot_sheet(b, name, frames, pose, px, cols, span, look, facing, out_dir):
        """Something seen from one side only: `frames` pictures, `cols` to a row, with a camera of its own."""
        if only and name not in only:
            return
        was = dict(stage)
        stage.update(look=(0.0, 0.0, look), scale=span)
        rows = (frames + cols - 1) // cols
        color, share = np.zeros((rows * px, cols * px, 4)), np.zeros((rows * px, cols * px))
        for f in range(frames):
            pose(f / (frames - 1))
            turn(b, facing)
            at = (slice(f // cols * px, (f // cols + 1) * px), slice(f % cols * px, (f % cols + 1) * px))
            color[at], share[at] = shoot(b, px)
        stage.update(was)
        _write(name, color, share, out or out_dir)

    common = types.ModuleType("common")
    common.shoot_sheet = shoot_sheet
    common.reset_scene = lambda: None
    common.material = Material
    common.Builder = Builder
    common.setup_stage = lambda look_at=(0, 0, 0.9), ortho_scale=3.2: stage.update(look=look_at, scale=ortho_scale)
    common.render_unit, common.render_animation = render_unit, render_animation
    common.FRAME, common.DIRECTIONS = frame, DIRECTIONS
    mathutils = types.ModuleType("mathutils")
    mathutils.Vector, mathutils.Euler = Vector, Euler
    sys.modules.update(common=common, mathutils=mathutils)
    sys.argv = [script] + rest
    sys.path.insert(0, UNITS)
    runpy.run_path(os.path.join(UNITS, script), run_name="__main__")


if __name__ == "__main__":
    main()
