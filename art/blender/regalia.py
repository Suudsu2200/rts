"""What every Paragon has in common (paragon_*.py): the argent light, the crown, and fur or feathers at the collar."""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

lit = C.material("vigil_light", (0.5, 0.66, 0.92), rough=0.3, emit=0.5)           # the crown, and whatever they fight with
deep = C.material("vigil_deep", (0.3, 0.42, 0.66), metal=0.3, rough=0.3, emit=0.34)
trim = C.material("argent", (0.86, 0.9, 1.0), metal=0.3, rough=0.25, emit=0.12)
plate = C.material("paragon_plate", (0.5, 0.52, 0.59), metal=0.5, rough=0.34)
fur = C.material("ermine", (0.86, 0.84, 0.8), rough=0.95)
fur_dark = C.material("ermine_tip", (0.09, 0.08, 0.08), rough=0.95)


def crown(b, paint, at, k=1.0, turn=0.0, out=0.0, lean=0.0):
    """A band and eight points, every other one tall. out: 0 whole, 1 gone to sparks."""
    if out >= 1.0:
        return
    at = Vector(at)
    r = 0.15 * k

    def on(a, rr, z):
        x, y = rr * math.cos(a + turn), rr * math.sin(a + turn)
        return at + Vector((x + z * math.sin(lean), y, z * math.cos(lean) - x * math.sin(lean)))
    n = 32
    for q in range(n):
        if out > 0 and (q * 7 % n) / n < out * 1.15 - 0.1:
            continue
        a0, a1 = q * math.tau / n, (q + 1) * math.tau / n
        for z in (0.0, 0.055):
            b.cone(lit, on(a0, r, z), on(a1, r, z), 0.017, verts=8, radius2=0.017)
        b.cone(deep, on((a0 + a1) / 2, r * 0.985, 0.0), on((a0 + a1) / 2, r * 0.985, 0.055), 0.018, verts=8, radius2=0.018)
    for q in range(8):
        a = q * math.tau / 8
        if out > 0 and (q * 5 % 8) / 8 < out * 1.3 - 0.05:
            continue
        up = 0.25 if q % 2 == 0 else 0.15
        lift = out * 0.35 * (1 + q % 3) * 0.5
        b.cone(lit, on(a, r, 0.05 + lift), on(a, r * 1.17, up + lift), 0.041 * (1 - 0.6 * out), verts=8, radius2=0.005, smooth=True)
        b.blob(lit, on(a, r * 1.175, up + lift), (0.021,) * 3)
        b.blob(paint, on(a, r * 1.03, 0.03), (0.02,) * 3)


def collar(b, z=1.43, wide=0.2, deep_=0.125, n=15, at=lambda x, y, z: Vector((x, y, z))):
    for q in range(n):
        a = -2.45 + 4.9 * q / (n - 1)
        x, y = -0.045 - deep_ * math.cos(a), wide * math.sin(a)
        b.blob(fur, at(x, y, z - 0.035 * abs(math.sin(a)) - 0.03 * (math.cos(a) < 0)), (0.066, 0.064, 0.055))
        if q % 2:
            b.cone(fur_dark, at(x * 1.32 - 0.01, y * 1.17, z + 0.02), at(x * 1.5 - 0.02, y * 1.26, z - 0.02), 0.016, verts=6)
