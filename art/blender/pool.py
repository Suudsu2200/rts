"""The stone lip of an Essence pool (pool.gd draws what's in it): one picture, no facings, no team colour.
    blender -b --python art/blender/pool.py -- --frame 256
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
stone = C.material("lip", (0.26, 0.255, 0.27), rough=0.95)
pale = C.material("lip_worn", (0.4, 0.39, 0.4), rough=0.9)
moss = C.material("moss", (0.1, 0.17, 0.07), rough=1.0)
carved = C.material("carved", (0.72, 0.35, 0.95), emit=1.2)
b = C.Builder("pool")
rng = random.Random(11)
n = 17
for k in range(n):
    a = k * math.tau / n + rng.uniform(-0.05, 0.05)
    r = 1.16 + rng.uniform(-0.05, 0.07)
    h = rng.uniform(0.16, 0.3)
    b.box(pale if k % 3 == 0 else stone, (r * math.cos(a), r * math.sin(a), h * 0.42), (rng.uniform(0.26, 0.4), rng.uniform(0.34, 0.46), h), bevel=0.05, rot=(rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), a + rng.uniform(-0.12, 0.12)))
    if k % 4 == 1:
        b.blob(moss, (r * math.cos(a), r * math.sin(a), h * 0.85), (0.15, 0.17, 0.05))
for k, a in enumerate((0.6, 2.4, 4.0, 5.3)):                       # four standing stones round it, cut with something
    r, h = 1.33, (0.66, 0.82, 0.58, 0.72)[k]
    x, y = r * math.cos(a), r * math.sin(a)
    b.cone(stone, (x, y, 0), (x * 0.98, y * 0.98, h), 0.17, verts=5, radius2=0.1)
    f = (x + 0.0, y - 0.135)
    b.rod(carved, (f[0], f[1], h * 0.4), (f[0], f[1], h * 0.72), 0.018, verts=6)
    b.rod(carved, (f[0] - 0.05, f[1], h * 0.6), (f[0] + 0.05, f[1], h * 0.52), 0.016, verts=6)
C.setup_stage(look_at=(0, 0, 0.0), ortho_scale=3.2)
out = os.path.join(P.ROOT, "assets", "buildings", "pool.png")
C._render(out, 256)
print("DONE")
