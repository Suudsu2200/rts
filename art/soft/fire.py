"""The Hellmaw's fire, for when it is making something: two sprite sheets laid over its sprite.

  hellmaw_fire   a loop, 24 frames: tongues of flame off the lake, fire pouring from the skull's
                 throat, its eyes and the fire bowls flaring, embers going up
  hellmaw_birth  played once, 18 frames: the lake erupts as whatever it was making comes out

Each is a field of heat, worked out for every pixel and then coloured. Needs numpy and Pillow:
    python art/soft/fire.py
The places come from build_hellmaw in art/blender/abyssal_buildings.py; hellmaw_fire.gd draws them.
"""
import math
import os
import sys

import numpy as np
from PIL import Image

OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "buildings")
PX = 40.0                               # texture px per Blender unit, as in the building sprites
SIN, COS = math.sin(math.radians(55)), math.cos(math.radians(55))
W, H = 280, 300
ORIGIN = (140.0, 196.0)                 # where the middle of the footprint is in a frame
LOOP, BIRTH = 24, 18
COLS = 6
rng = np.random.default_rng(4)
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)


def at(x, y, z):
    return ORIGIN[0] + x * PX, ORIGIN[1] - (y * SIN + z * COS) * PX


def tile(rough):
    """A square of noise that repeats, 0..1."""
    f = np.fft.fftfreq(256) * 256
    r = np.hypot(f[:, None], f[None])
    n = np.real(np.fft.ifft2(np.fft.fft2(rng.standard_normal((256, 256))) * np.exp(-((r - rough) / (rough * 0.45)) ** 2)))
    n = n / n.std() * 0.2 + 0.5
    return np.clip(n, 0, 1).astype(np.float32)


BROAD, FINE = tile(5), tile(13)


def look(t, u, v):
    """t at (u, v), once round per unit, smoothly."""
    u, v = (u % 1.0) * 256, (v % 1.0) * 256
    i, j = np.floor(u).astype(int), np.floor(v).astype(int)
    a, b = u - i, v - j
    i, j, k, m = i % 256, j % 256, (i + 1) % 256, (j + 1) % 256
    return (t[j, i] * (1 - a) + t[j, k] * a) * (1 - b) + (t[m, i] * (1 - a) + t[m, k] * a) * b


def tongue(x, y, wide, tall, t, seed, rise=1):
    """One flame standing on (x, y): px wide and tall, t 0..1 round the loop."""
    v = (y - Y) / tall
    u = (X - x) / wide
    n = look(BROAD, u * 0.13 + seed * 0.37, v * 0.35 - t * rise + seed * 0.61)
    f = look(FINE, u * 0.17 + seed * 0.13, v * 0.45 - t * rise * 2 + seed * 0.29)
    u = u + (n - 0.5) * 2.6 * np.clip(v, 0, 1)
    body = np.clip(1.0 - np.maximum(v, 0), 0, 1) ** 0.75 * np.clip(0.55 + v * 3.0, 0, 1)
    heat = (1.0 - np.abs(u) / np.maximum(body, 0.02)) * np.clip(1.15 - v, 0, 1) + (f - 0.5) * 1.3 * np.clip(0.25 + v, 0, 1)
    foot = np.clip(1.0 + v * 5.0, 0, 1)                      # it goes out just below its foot
    return np.clip(heat, 0, 1) * foot * (v < 1.25) * (body > 0.02)


def spot(x, y, r, squash=1.0):
    return np.exp(-(((X - x) / r) ** 2 + ((Y - y) / (r * squash)) ** 2))


def colour(heat, glow, smoke=None):
    """Black-body colours: red at the edge, through orange, to a pale yellow heart."""
    stops = np.array([0.0, 0.16, 0.38, 0.62, 0.85, 1.0])
    tones = np.array([[120, 8, 0, 0], [205, 28, 2, 120], [250, 88, 10, 215], [255, 158, 32, 245], [255, 222, 105, 255], [255, 246, 196, 255]], np.float32)
    h = np.clip(heat, 0, 1)
    out = np.stack([np.interp(h, stops, tones[:, k]) for k in range(4)], -1)
    g = np.clip(glow, 0, 1)[..., None]                        # light on everything round about, under the flames
    a = out[..., 3:] / 255.0
    back, under = np.array([255.0, 92.0, 14.0]), g
    if smoke is not None:
        s = np.clip(smoke, 0, 1)[..., None]
        back = (np.array([26.0, 18.0, 17.0]) * s + back * under * (1 - s)) / np.maximum(s + under * (1 - s), 1e-4)
        under = s + under * (1 - s)
    alpha = a + under * (1 - a)
    rgb = (out[..., :3] * a + back * under * (1 - a)) / np.maximum(alpha, 1e-4)
    return np.concatenate([rgb, alpha * 255.0], -1)


def sheet(frames, name):
    rows = math.ceil(len(frames) / COLS)
    s = np.zeros((rows * H, COLS * W, 4), np.uint8)
    for k, f in enumerate(frames):
        s[k // COLS * H:(k // COLS + 1) * H, k % COLS * W:(k % COLS + 1) * W] = np.clip(f + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(s, "RGBA").save(os.path.join(OUT, name + ".png"))


LAKE = at(0, -1.15, 0.2)
THROAT = at(0, 0.45, 1.0)
EYES = [at(s * 0.4, 0.42, 3.0) for s in (-1, 1)]
BOWLS = [at(s * 2.62, -3.05, 2.35) for s in (-1, 1)]


def seats():
    """Where the lake's flames stand: [x, y, width, height, speed, seed]."""
    r = np.random.default_rng(9)
    out = []
    for ring, n, tall in ((0.9, 15, 30), (0.58, 9, 46), (0.22, 4, 60)):
        for k in range(n):
            a = k / n * math.tau + ring * 3 + r.uniform(-0.1, 0.1)
            x, y = at(1.62 * ring * math.cos(a), -1.15 + 1.5 * ring * math.sin(a), 0.2)
            out.append((x, y + 3, r.uniform(8, 13), tall * r.uniform(0.75, 1.25), int(r.integers(1, 3)), r.uniform(0, 1)))
    return out


def breath(t, strength=1.0):
    """Fire pouring out of the throat, down and forward into the lake."""
    (x0, y0), (x1, y1) = THROAT, (LAKE[0], LAKE[1] + 6)
    s = (Y - y0) / (y1 - y0)
    wide = 13 + 27 * np.clip(s, 0, 1) ** 0.8
    n = look(BROAD, X / 210.0, s * 0.3 - t * 2 + 0.2)
    f = look(FINE, X / 170.0 + 0.4, s * 0.4 - t * 3)
    u = (X - x0 + (n - 0.5) * 34 * np.clip(s, 0, 1)) / wide
    heat = (1 - np.abs(u) ** 1.4) * np.clip(1.25 - s, 0, 1) * np.clip(1 + s * 7, 0, 1) + (f - 0.5) * 0.9
    return np.clip(heat, 0, 1) * (np.abs(u) < 1.15) * (s < 1.2) * (s > -0.16) * strength


def embers(t, count, seed, reach=150.0):
    r = np.random.default_rng(seed)
    heat = np.zeros((H, W), np.float32)
    for _ in range(count):
        ph, x, sway, up = r.uniform(), r.uniform(-62, 62), r.uniform(0, math.tau), r.uniform(0.6, 1.0)
        k = (t + ph) % 1.0
        px = LAKE[0] + x * (1 - 0.35 * k) + 7 * math.sin(sway + k * 9)
        py = LAKE[1] - 10 - reach * up * k
        heat = np.maximum(heat, spot(px, py, 1.1 + 0.5 * (1 - k)) * (1 - k) ** 0.6 * min(k * 8, 1))
    return heat


def burning():
    frames = []
    for k in range(LOOP):
        t = k / LOOP
        cool = np.ones((H, W), np.float32)
        for x, y, w, h, rise, seed in seats():
            flick = 0.82 + 0.18 * math.sin(math.tau * (t * rise + seed))
            cool *= 1 - 0.85 * tongue(x, y, w, h * flick, t, seed, rise)
        heat = 1 - cool
        heat = 1 - (1 - heat) * (1 - 0.95 * breath(t))
        for i, (x, y) in enumerate(EYES):
            heat = np.maximum(heat, tongue(x, y + 5, 5.5, 25, t, 0.3 + 0.4 * i, 2))
        for i, (x, y) in enumerate(BOWLS):
            heat = np.maximum(heat, tongue(x, y + 6, 9.5, 42, t, 0.15 + 0.5 * i, 2))
        heat = np.maximum(heat, embers(t, 24, 3))
        beat = 0.85 + 0.15 * math.sin(math.tau * 2 * t)
        glow = 0.36 * beat * spot(*LAKE, 88, 0.72) + 0.2 * spot(*THROAT, 34)
        for x, y in EYES + BOWLS:
            glow = np.maximum(glow, 0.32 * spot(x, y, 15))
        frames.append(colour(heat, np.clip(glow - 0.02, 0, 1)))
    return frames


def birth():
    """The lake heaves, throws up a pillar of fire with a rolling head, and that goes to smoke."""
    frames = []
    for k in range(BIRTH):
        t = k / (BIRTH - 1)
        up = 1 - (1 - min(t / 0.5, 1)) ** 2.2
        gone = max((t - 0.36) / 0.64, 0.0)
        top = LAKE[1] - 25 - 122 * up - 16 * gone                    # how high its head has got
        wide = 17 + 17 * up + 10 * gone
        x = X - LAKE[0]
        n = look(BROAD, x / 260.0 + 0.3, Y / 260.0 + t * 0.8)
        f = 0.65 * look(BROAD, x / 130.0 + 0.1, Y / 130.0 + t * 1.3) + 0.35 * look(FINE, x / 200.0, Y / 200.0 + t * 1.5)
        x = x + (n - 0.5) * 38 * up
        head = 1 - np.hypot(x / (wide * 1.45), (Y - top) / (wide * 1.15)) ** 2
        v = np.clip((LAKE[1] + 8 - Y) / max(LAKE[1] + 8 - top, 1), 0, 1.05)                                     # 0 at the lake, 1 at the head
        stem = (1 - np.abs(x / (wide * (0.95 - 0.45 * np.sin(np.clip(v, 0, 1) * math.pi)))) ** 1.8) * np.clip((Y - top + 6) / 12, 0, 1) * np.clip((LAKE[1] + 14 - Y) / 14, 0, 1)
        stem = stem - 2.6 * np.clip(gone * 1.6 - v, 0, 1)              # burnt out from below
        body = np.clip(np.maximum(head, stem), 0, 1)
        heat = np.clip(body * 1.12 + (f - 0.5) * 1.9 * (0.5 + gone) - 1.5 * gone, 0, 1) * np.clip(body * 6, 0, 1) * min(t * 9 + 0.4, 1)
        smoke = None
        if gone > 0:
            smoke = np.clip(body * 1.6 + (f - 0.5) * 1.4 - 0.2, 0, 1) * np.clip(body * 4, 0, 1) * 0.6 * math.sin(min(gone * 1.04, 1) * math.pi) ** 0.8
        ring = 16 + 92 * (1 - (1 - t) ** 2)                          # a skirt of flame running out over the ground
        a = np.arctan2((Y - LAKE[1]) / SIN, X - LAKE[0])
        d = np.hypot(X - LAKE[0], (Y - LAKE[1] - 2) / SIN) + (look(BROAD, np.cos(a) * 0.35 + 0.5, np.sin(a) * 0.35 + t) - 0.5) * 26 * min(t * 4, 1)
        wall = np.where(d > ring, 1 - (d - ring) / 3.0, 1 - (ring - d) / (20 * (1 - t) + 4))
        heat = np.maximum(heat, np.clip(wall, 0, 1) * (1 - t) ** 1.2 * 0.85)
        r = np.random.default_rng(12)                                # and gobs of it thrown clear
        for _ in range(26):
            b, s, lift = r.uniform(0, math.tau), r.uniform(35, 105), r.uniform(120, 260)
            q = t * 0.95
            for trail in range(4):
                p = max(q - trail * 0.018, 0)
                px, py = LAKE[0] + math.cos(b) * s * p, LAKE[1] + math.sin(b) * s * p * 0.7 - lift * p + 290 * p * p
                heat = np.maximum(heat, spot(px, py, 2.5 - 0.4 * trail) * (1 - t) ** 0.6 * (1 - 0.2 * trail))
        frames.append(colour(heat, np.clip((0.8 * (1 - t) ** 1.5) * spot(*LAKE, 72, 0.75) - 0.03, 0, 1), smoke))
    return frames


if __name__ == "__main__":
    sheet(burning(), "hellmaw_fire")
    sheet(birth(), "hellmaw_birth")
    print("DONE")
