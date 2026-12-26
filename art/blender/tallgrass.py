"""Tall grass (wilds.gd): four clumps on one picture, two by two.
    blender -b --python art/blender/tallgrass.py -- --frame 256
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

C.reset_scene()
mats = [C.material("blade_a", (0.13, 0.19, 0.05), rough=0.9), C.material("blade_b", (0.2, 0.24, 0.07), rough=0.9), C.material("blade_c", (0.3, 0.28, 0.11), rough=0.9), C.material("blade_d", (0.08, 0.13, 0.04), rough=0.9)]
seed = C.material("seed", (0.42, 0.34, 0.17), rough=0.95)
b = C.Builder("grass")
C.setup_stage(look_at=(0, 0, 0.62), ortho_scale=2.6)
tmp = os.path.join(P.ROOT, "art", ".frames", "grass.png")
tiles = []
for v in range(4):
    rng = random.Random(30 + v)
    with b.rebuild("clump"):
        for k in range(52):
            a, r = rng.uniform(0, math.tau), 0.62 * math.sqrt(rng.random())
            root = Vector((r * math.cos(a) * 1.35, r * math.sin(a), 0))
            lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.08, 0.34) + Vector((rng.uniform(-0.12, 0.12), 0, 0))
            tall = rng.uniform(0.75, 1.32)
            pts = [root + lean * (f * f) + Vector((0, 0, tall * f * (1 - 0.12 * f))) for f in (0, 0.4, 0.75, 1.0)]
            mat = mats[rng.choice((0, 0, 1, 1, 2, 3))]
            for i in range(3):
                b.cone(mat, pts[i], pts[i + 1], (0.04, 0.034, 0.022)[i], verts=4, radius2=(0.034, 0.022, 0.003)[i])
            if k % 8 == 0:
                b.blob(seed, pts[3], (0.026, 0.026, 0.085))
    C._render(tmp, 256)
    tiles.append(C._load(tmp))
sheet = np.concatenate([np.concatenate(tiles[:2], axis=1), np.concatenate(tiles[2:], axis=1)], axis=0)
C._save(sheet, os.path.join(P.ROOT, "assets", "terrain", "tallgrass.png"))
print("DONE")
