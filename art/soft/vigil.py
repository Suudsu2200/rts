"""Two things for the Argent Vigil, once buildings.py has rendered it (vigil.py in art/blender):

  the water   what stands along the back of the pool is reflected in it, and it's turned from slate to silver. This is laid
              straight into assets/buildings/vigil.png and its stages, so run it once after each time they're rendered
  the flame   assets/buildings/vigil_flame.png: one, in 24 frames, 8 to a row, that loops. vigil.gd stands one in each bowl
              that's lit. Small, pale and slow: nobody's warming their hands at it

    python art/soft/buildings.py vigil.py vigil && python art/soft/vigil.py
"""
import math
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

ARGS, sys.argv = sys.argv, sys.argv[:1]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fire as F  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "..", "assets", "buildings")
BASE = 2.55          # how far back, in the model's units, what's reflected stands


def water():
    dry = tempfile.mkdtemp()
    subprocess.run([sys.executable, os.path.join(HERE, "buildings.py"), "vigil.py", "vigil", "--out", dry], check=True, env=dict(os.environ, VIGIL_DRY="1"), stdout=subprocess.DEVNULL)
    anchors = {k: (float(x), float(y)) for k, x, y in re.findall(r'"(vigil\w*)": Vector2\(([\d.]+), ([\d.]+)\)', open(os.path.join(OUT, "sprite_info.gd")).read())}
    F.rng = np.random.default_rng(7)
    ripple = F.tile(4)
    for name, (ax, ay) in anchors.items():
        path = os.path.join(OUT, name + ".png")
        img = np.asarray(Image.open(path).convert("RGBA")).astype(np.float32)
        bare = np.asarray(Image.open(os.path.join(dry, name + ".png")).convert("RGBA")).astype(np.float32)
        if bare.shape != img.shape:
            raise SystemExit("render the building first")
        wet = np.clip((np.abs(img[..., :3] - bare[..., :3]).max(-1) - 4) / 14, 0, 1)
        h, w = wet.shape
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = (x - ax) / 40, (ay - y) / 40                                    # across, and up the screen, in units
        foot = ay - BASE * F.SIN * 40                                         # the row they stand on
        wob = (F.look(ripple, x / 330.0, y / 90.0) - 0.5) * 7
        sy, sx = 2 * foot - y, x + wob
        yi, xi = np.clip(sy, 0, h - 1).astype(int), np.clip(sx, 0, w - 1).astype(int)
        seen = sum(img[np.clip(yi + k, 0, h - 1), np.clip(xi + q, 0, w - 1)] for k in (-2, -1, 0, 1, 2) for q in (-1, 0, 1)) / 15
        there = seen[..., 3] / 255 * (sy >= 0) * np.clip((v - 0.1) / 0.9, 0, 1)
        sky = 0.5 + 0.5 * np.clip((0.25 * -u - v) / 2.0, -1, 1)                  # brightest toward us and to the left
        band = F.look(ripple, x / 420.0 + 0.3, y / 110.0) - 0.5
        k = np.clip(0.3 + 0.6 * sky + 0.55 * band, 0, 1)[..., None]
        silver = np.array([58.0, 72, 84]) * (1 - k) + np.array([158.0, 172, 183]) * k
        lum = img[..., :3].mean(-1, keepdims=True) / 92.0                       # (its shadows, and the light on it)
        silver = silver * np.clip(0.35 + 0.65 * lum, 0.45, 1.15)
        t = (0.62 * there)[..., None]
        out = silver * (1 - t) + seen[..., :3] * 0.85 * t
        img[..., :3] = img[..., :3] * (1 - wet[..., None]) + out * wet[..., None]
        Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8), "RGBA").save(path)


if "--flame" not in ARGS:
    water()
W, H, N, COLS = 56, 88, 24, 8
F.Y, F.X = np.mgrid[0:H, 0:W].astype(np.float32)
STOPS = [0.0, 0.14, 0.34, 0.58, 0.82, 1.0]
TONES = np.array([[70, 96, 150, 0], [104, 134, 188, 80], [150, 182, 226, 185], [196, 218, 246, 238], [230, 241, 255, 255], [255, 255, 255, 255]], np.float32)

sheet = np.zeros((math.ceil(N / COLS) * H, COLS * W, 4), np.uint8)
for k in range(N):
    t = k / N
    heat = 1 - (1 - F.tongue(28, 72, 10.5, 46 + 4 * math.sin(math.tau * t), t, 0.2)) * (1 - 0.7 * F.tongue(28, 74, 9.5, 29, t, 0.55))
    v = np.clip((73 - F.Y) / (43 + 3 * math.sin(math.tau * t + 1)), 0, 1.2)                 # a candle's shape holds it together
    lean = 2.2 * np.sin(math.tau * t + v * 2.4) * v
    shape = np.clip(1 - np.abs(F.X - 28 - lean) / np.maximum(10.5 * np.clip(np.sin(np.clip(v * 0.8 + 0.2, 0, 1) * math.pi), 0, 1) ** 0.9, 0.3), 0, 1) * (v < 1.15) * (F.Y < 75)
    heat = np.clip((0.75 * heat * np.clip(shape * 5, 0, 1) + 0.6 * np.clip(shape, 0, 1) ** 0.8) * np.clip((75 - F.Y) / 5, 0, 1), 0, 1)
    for s in range(2):                                       # a spark
        p = (t + s * 0.5) % 1.0
        heat = np.maximum(heat, F.spot(28 + 7 * math.sin(s * 2.1 + p * 5), 40 - 34 * p, 0.8) * 0.8 * math.sin(p * math.pi))
    out = np.stack([np.interp(heat, STOPS, TONES[:, c]) for c in range(4)], -1)
    glow = 0.2 * F.spot(28, 58, 21, 1.15)
    a = out[..., 3] / 255
    al = a + glow * (1 - a)
    rgb = (out[..., :3] * a[..., None] + np.array([170.0, 200, 245]) * (glow * (1 - a))[..., None]) / np.maximum(al, 1e-4)[..., None]
    sheet[k // COLS * H:(k // COLS + 1) * H, k % COLS * W:(k % COLS + 1) * W] = np.clip(np.concatenate([rgb, al[..., None] * 255], -1) + 0.5, 0, 255).astype(np.uint8)
Image.fromarray(sheet, "RGBA").save(os.path.join(OUT, "vigil_flame.png"))
print("DONE")
