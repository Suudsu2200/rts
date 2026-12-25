"""The Argent Vigil's fire: assets/buildings/vigil_flame.png, one flame in 24 frames, 8 to a row, that loops. vigil.gd
stands one in each brazier that's lit, each a little out of step with the next. A candle's colours, not a forge's.

    python art/soft/vigil.py
"""
import math
import os
import sys

import numpy as np
from PIL import Image

sys.argv = sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fire as F  # noqa: E402

W, H, N, COLS = 56, 88, 24, 8
F.Y, F.X = np.mgrid[0:H, 0:W].astype(np.float32)
STOPS = [0.0, 0.14, 0.34, 0.58, 0.82, 1.0]
TONES = np.array([[190, 70, 10, 0], [235, 104, 24, 95], [255, 158, 52, 205], [255, 206, 104, 245], [255, 238, 176, 255], [255, 252, 232, 255]], np.float32)

sheet = np.zeros((math.ceil(N / COLS) * H, COLS * W, 4), np.uint8)
for k in range(N):
    t = k / N
    heat = 1 - (1 - F.tongue(28, 72, 10.5, 50 + 5 * math.sin(math.tau * t), t, 0.2)) * (1 - 0.8 * F.tongue(22, 74, 7, 30, t, 0.55)) * (1 - 0.8 * F.tongue(34, 74, 7, 33 + 4 * math.sin(math.tau * t + 2), t, 0.85))
    for s in range(4):                                       # a spark or two
        p = (t + s * 0.27) % 1.0
        heat = np.maximum(heat, F.spot(28 + 9 * math.sin(s * 2.1 + p * 5), 48 - 44 * p, 1.0) * math.sin(p * math.pi))
    out = np.stack([np.interp(heat, STOPS, TONES[:, c]) for c in range(4)], -1)
    glow = 0.2 * F.spot(28, 58, 21, 1.15)
    a = out[..., 3] / 255
    al = a + glow * (1 - a)
    rgb = (out[..., :3] * a[..., None] + np.array([255.0, 176, 80]) * (glow * (1 - a))[..., None]) / np.maximum(al, 1e-4)[..., None]
    sheet[k // COLS * H:(k // COLS + 1) * H, k % COLS * W:(k % COLS + 1) * W] = np.clip(np.concatenate([rgb, al[..., None] * 255], -1) + 0.5, 0, 255).astype(np.uint8)
Image.fromarray(sheet, "RGBA").save(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "buildings", "vigil_flame.png"))
print("DONE")
