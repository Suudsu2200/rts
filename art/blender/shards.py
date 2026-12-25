"""Turning somebody to stone, and breaking them. What a petrified figure comes apart into."""
import math
import random

from mathutils import Vector

import common as C
import people as P

P5 = (1 + math.sqrt(5)) / 2
CORNERS = [Vector(v).normalized() for v in ((-1, P5, 0), (1, P5, 0), (-1, -P5, 0), (1, -P5, 0), (0, -1, P5), (0, 1, P5), (0, -1, -P5), (0, 1, -P5), (P5, 0, -1), (P5, 0, 1), (-P5, 0, -1), (-P5, 0, 1))]
SIDES = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]


def materials(prefix):
    """Four greys of the same stone."""
    return [C.material("%s_stone_%d" % (prefix, k), c, rough=0.95) for k, c in enumerate(((0.2, 0.2, 0.21), (0.3, 0.3, 0.3), (0.4, 0.39, 0.38), (0.13, 0.13, 0.145)))]


def shard(b, mat, at, size, seed, along=(0, 0, 1)):
    """One broken piece: size is its half-widths across, across and along."""
    rng = random.Random(seed)
    z = Vector(along).normalized()
    x = Vector((1, 0, 0)) if abs(z.x) < 0.9 else Vector((0, 1, 0))
    x = (x - z * x.dot(z)).normalized()
    y = z.cross(x)
    out = []
    for c in CORNERS:
        k = rng.uniform(0.7, 1.15)
        out.append(Vector(at) + x * c.x * size[0] * k + y * c.y * size[1] * k + z * c.z * size[2] * k)
    P.sheet(b, mat, out, [list(f) for f in SIDES])


def burst(b, mats, pieces, t, seed=1, throw=1.0):
    """The pieces [(where, half-widths, along)], t (0..1) after it breaks: thrown out and up a little, turning,
    falling, one bounce, still. (Build it under b.ground.)"""
    rng = random.Random(seed)
    for k, (at, size, along) in enumerate(pieces):
        at, along = Vector(at), Vector(along).normalized()
        out = Vector((at.x, at.y, 0)) * rng.uniform(0.25, 1.0) + Vector((rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0))
        up, low, spin = rng.uniform(0.2, 1.7) * throw, min(size) * 0.7, rng.uniform(-7, 7)
        s = t * 1.25                                         # in units where g is 9
        land = (up + math.sqrt(up * up + 18 * max(at.z - low, 0.0))) / 9
        if s < land:
            z, far = at.z + up * s - 4.5 * s * s, s / land
        else:
            q = min((s - land) / 0.2, 1.0)
            z, far = low + 0.1 * at.z * 4 * q * (1 - q), 1.0 + 0.18 * q
        ang = spin * min(far, 1.1) * 0.6
        c, w = math.cos(ang), math.sin(ang)
        shard(b, mats[k % 3], at + out * far * throw + Vector((0, 0, z - at.z)), size, seed * 100 + k, Vector((along.x * c + along.z * w, along.y, along.z * c - along.x * w)))
