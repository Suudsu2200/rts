"""Generates the ground tileset: seamless 512 px textures in assets/terrain/.

    grass.png       lush grass: tens of thousands of individually drawn blades, a few flowers
    grass_dry.png   drier, yellower, thinner grass with soil showing through
    dirt.png        packed dirt with pebbles and stones
    forest.png      forest floor: dark soil, moss and fallen leaves, twigs

RGB is the lit colour; alpha is the surface height (0..1), which the ground shader uses to blend
the textures the way real ground meets: dirt shows between grass clumps before it covers them.

Everything is built on a torus (periodic noise and wrap-around drawing), so the textures tile with
no seams. Shading uses the same upper-left key light as the unit renders.

Run with any Python 3 that has numpy (Blender's bundled one works):
    "C:/Program Files/Blender Foundation/Blender 3.0/3.0/python/bin/python.exe" art/terrain/make_ground.py
"""
import os
import struct
import zlib

import numpy as np

N = 512
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
OUT = os.path.join(ROOT, "assets", "terrain")
LIGHT = np.array([-0.55, -0.62, 0.56])  # towards the light: up-left on screen, and above
LIGHT /= np.linalg.norm(LIGHT)


# --- Seamless building blocks --------------------------------------------------------------

def fbm(rng, beta=2.0, lo=1.0, hi=None):
    """Periodic fractal noise in 0..1: white noise shaped to a 1/f^beta power spectrum."""
    f = np.fft.fftfreq(N) * N
    r = np.sqrt(f[:, None] ** 2 + f[None, :] ** 2)
    r[0, 0] = 1.0
    spec = np.fft.fft2(rng.standard_normal((N, N))) * r ** (-beta / 2.0)
    spec[r < lo] = 0.0
    if hi is not None:
        spec[r > hi] = 0.0
    x = np.real(np.fft.ifft2(spec))
    return (x - x.min()) / (x.max() - x.min())


def blur(x, radius):
    """Periodic Gaussian blur (via FFT)."""
    f = np.fft.fftfreq(N)
    g = np.exp(-0.5 * (2 * np.pi * radius) ** 2 * (f[:, None] ** 2 + f[None, :] ** 2))
    if x.ndim == 3:
        return np.stack([np.real(np.fft.ifft2(np.fft.fft2(x[..., c]) * g)) for c in range(x.shape[2])], -1)
    return np.real(np.fft.ifft2(np.fft.fft2(x) * g))


def shade(height, strength):
    """Lambert lighting from a height map (wrap-around gradients)."""
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * strength
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * strength
    n = np.stack([-dx, -dy, np.ones_like(height)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return np.clip(n @ LIGHT, 0.0, 1.0)


class Canvas:
    """Colour + height buffers. Things are drawn as point clouds and depth-tested: where two
    overlap, the higher point wins, like looking down on real stuff lying in a heap."""

    def __init__(self, color, height):
        self.c = np.array(color, dtype=float).reshape(N, N, 3).copy()
        self.h = np.array(height, dtype=float).reshape(N, N).copy()

    def splat(self, xy, h, col):
        """xy (k, 2) float pixel positions, h (k,), col (k, 3)."""
        ix = np.floor(xy[:, 0]).astype(int) % N
        iy = np.floor(xy[:, 1]).astype(int) % N
        keep = h > self.h[iy, ix]
        ix, iy, h, col = ix[keep], iy[keep], h[keep], col[keep]
        order = np.argsort(h)  # ascending: the highest point at a pixel is written last
        self.h[iy[order], ix[order]] = h[order]
        self.c[iy[order], ix[order]] = col[order]


def blades(cv, rng, count, length, width, base_h, palette, tip_light=0.45, lean=None, root=None):
    """Grass blades: thin strokes, dark at the root, light and higher at the tip."""
    root = rng.uniform(0, N, (count, 2)) if root is None else root
    count = len(root)
    ang = rng.uniform(0, 2 * np.pi, count) if lean is None else rng.normal(lean, 0.9, count)
    ln = rng.uniform(*length, count)
    d = np.stack([np.cos(ang), np.sin(ang)], -1)
    side = np.stack([-d[:, 1], d[:, 0]], -1)
    col0 = palette[rng.integers(0, len(palette), count)] * rng.uniform(0.85, 1.15, (count, 1))
    hb = base_h + rng.uniform(0.25, 0.55, count) * (ln / length[1])
    steps = int(length[1] * 1.6)
    s = np.linspace(0.0, 1.0, steps)
    for w in range(width):
        off = (w - (width - 1) / 2.0) * 0.8
        taper = 1.0 - s * 0.6 if w else np.ones(steps)  # outer strokes stop short: pointed tips
        pts = root[:, None, :] + d[:, None, :] * (ln[:, None] * s[None, :] * taper[None, :])[..., None] \
            + side[:, None, :] * off
        h = hb[:, None] * s[None, :] ** 0.8 + base_h * 0.2
        light = (0.55 + tip_light * s[None, :, None])
        col = col0[:, None, :] * light
        cv.splat(pts.reshape(-1, 2), h.reshape(-1), col.reshape(-1, 3))


def stones(cv, rng, count, size, palette, base_h, height, flat=1.0, template=17):
    """Rounded stones / pebbles: domes with a little colour speckle."""
    g = np.linspace(-1, 1, template)
    gx, gy = np.meshgrid(g, g)
    inside = gx ** 2 + gy ** 2 <= 1.0
    tx, ty = gx[inside], gy[inside]
    dome = np.sqrt(np.clip(1.0 - tx ** 2 - ty ** 2, 0, 1))
    c = rng.uniform(0, N, (count, 2))
    sx = rng.uniform(*size, count)
    sy = sx * rng.uniform(0.6, 1.0, count) * flat
    a = rng.uniform(0, np.pi, count)
    ca, sa = np.cos(a), np.sin(a)
    px = tx[None, :] * sx[:, None]
    py = ty[None, :] * sy[:, None]
    xy = np.stack([c[:, 0:1] + px * ca[:, None] - py * sa[:, None], c[:, 1:2] + px * sa[:, None] + py * ca[:, None]], -1)
    hh = base_h + height * rng.uniform(0.6, 1.0, (count, 1)) * dome[None, :]
    col = palette[rng.integers(0, len(palette), count)] * rng.uniform(0.8, 1.15, (count, 1))
    col = col[:, None, :] * (0.9 + 0.2 * rng.random((count, len(tx), 1)))
    cv.splat(xy.reshape(-1, 2), hh.reshape(-1), col.reshape(-1, 3))


def leaves(cv, rng, count, size, palette, base_h):
    """Fallen leaves: pointed ovals with a midrib, curled a little, in loose drifts."""
    g = np.linspace(-1, 1, 17)
    gx, gy = np.meshgrid(g, g)
    inside = (gx ** 2 + (gy / (1.0 - 0.55 * np.abs(gx))) ** 2 <= 1.0) & (np.abs(gx) < 0.98)
    tx, ty = gx[inside], gy[inside]
    curl = 0.25 * ty ** 2
    rib = np.abs(ty) < 0.12
    drift = blur(rng.random((N, N)), 18)
    drift = (drift - drift.min()) / (drift.max() - drift.min())
    c = rng.uniform(0, N, (count * 3, 2))
    keep = rng.random(count * 3) < drift[c[:, 1].astype(int) % N, c[:, 0].astype(int) % N] ** 2
    c = c[keep][:count]
    k = len(c)
    ln = rng.uniform(*size, k)
    a = rng.uniform(0, 2 * np.pi, k)
    ca, sa = np.cos(a), np.sin(a)
    px = tx[None, :] * ln[:, None]
    py = ty[None, :] * ln[:, None] * 0.55
    xy = np.stack([c[:, 0:1] + px * ca[:, None] - py * sa[:, None], c[:, 1:2] + px * sa[:, None] + py * ca[:, None]], -1)
    hh = base_h + rng.uniform(0.0, 0.5, (k, 1)) + curl[None, :] * 0.3
    col = palette[rng.integers(0, len(palette), k)] * rng.uniform(0.75, 1.15, (k, 1))
    col = np.repeat(col[:, None, :], len(tx), 1) * np.where(rib, 0.78, 1.0)[None, :, None]
    cv.splat(xy.reshape(-1, 2), hh.reshape(-1), col.reshape(-1, 3))


def twigs(cv, rng, count, base_h):
    for _ in range(2):
        c = rng.uniform(0, N, (count, 2))
        a = rng.uniform(0, 2 * np.pi, count)
        ln = rng.uniform(8, 26, count)
        s = np.linspace(0, 1, 40)
        d = np.stack([np.cos(a), np.sin(a)], -1)
        bend = rng.normal(0, 0.15, count)
        side = np.stack([-d[:, 1], d[:, 0]], -1)
        pts = c[:, None, :] + d[:, None, :] * (ln[:, None] * s)[..., None] + side[:, None, :] * (bend[:, None] * ln[:, None] * s * (1 - s))[..., None]
        h = np.full(pts.shape[:2], base_h) + rng.uniform(0.3, 0.6, (count, 1))
        col = np.array([0.24, 0.16, 0.09]) * rng.uniform(0.8, 1.3, (count, 1, 1)) * np.ones((1, 40, 1))
        cv.splat(pts.reshape(-1, 2), h.reshape(-1), col.reshape(-1, 3))


def finish(cv, relief, ao_strength, ambient=0.5):
    """Light the colour by the height field, darken crevices, pack height into alpha."""
    h = cv.h
    lit = ambient + (1.0 - ambient) * shade(blur(h, 0.7), relief) / LIGHT[2]
    cavity = np.clip(1.0 + (h - blur(h, 3.0)) * ao_strength, 0.55, 1.15)
    rgb = np.clip(cv.c * (lit * cavity)[..., None], 0, 1)
    return np.concatenate([rgb, np.clip(h, 0, 1)[..., None]], -1)


# --- The textures --------------------------------------------------------------------------

def soil(rng, a, b, spots):
    low = fbm(rng, 2.4)
    mid = fbm(rng, 1.4, lo=8)
    col = np.array(a) * (1 - low[..., None]) + np.array(b) * low[..., None]
    col = col * (0.85 + 0.3 * mid[..., None])
    speck = rng.random((N, N)) < spots
    col[speck] *= rng.uniform(0.45, 1.5, (speck.sum(), 1))
    return col, 0.08 * low + 0.06 * mid


def grass(rng):
    col, h = soil(rng, (0.20, 0.17, 0.10), (0.13, 0.15, 0.07), 0.05)
    cv = Canvas(col, h)
    clump = fbm(rng, 2.2, lo=3)
    under = np.array([[0.16, 0.30, 0.08], [0.20, 0.34, 0.09], [0.13, 0.26, 0.08]])
    top = np.array([[0.30, 0.50, 0.14], [0.36, 0.55, 0.16], [0.26, 0.46, 0.12], [0.42, 0.56, 0.18], [0.46, 0.52, 0.20]])
    blades(cv, rng, 26000, (5, 10), 2, 0.12, under, tip_light=0.35)
    blades(cv, rng, 34000, (7, 15), 2, 0.25, top, tip_light=0.5)
    # Extra blades where the turf is thick, fewer where it's thin.
    dense = rng.uniform(0, N, (40000, 2))
    keep = rng.random(40000) < clump[dense[:, 1].astype(int), dense[:, 0].astype(int)] ** 1.5
    blades(cv, rng, 0, (8, 16), 2, 0.35, top * 1.05, tip_light=0.55, root=dense[keep])
    # A few clover leaves and tiny flowers.
    stones(cv, rng, 260, (1.5, 2.6), np.array([[0.22, 0.42, 0.12], [0.18, 0.38, 0.10]]), 0.55, 0.15, template=9)
    stones(cv, rng, 70, (0.9, 1.4), np.array([[0.95, 0.95, 0.85], [0.98, 0.85, 0.3], [0.85, 0.7, 0.95]]), 0.8, 0.1, template=7)
    return finish(cv, 5.0, 2.2, ambient=0.45)


def grass_dry(rng):
    col, h = soil(rng, (0.34, 0.27, 0.16), (0.27, 0.22, 0.13), 0.08)
    cv = Canvas(col, h)
    stones(cv, rng, 900, (1.0, 2.2), np.array([[0.45, 0.40, 0.33], [0.36, 0.31, 0.24]]), 0.05, 0.15, template=9)
    pal = np.array([[0.46, 0.45, 0.20], [0.55, 0.50, 0.24], [0.40, 0.42, 0.17], [0.62, 0.55, 0.30], [0.34, 0.40, 0.15]])
    blades(cv, rng, 24000, (5, 12), 2, 0.15, pal * 0.85, tip_light=0.45)
    blades(cv, rng, 16000, (7, 14), 2, 0.28, pal * 0.9, tip_light=0.5)
    return finish(cv, 5.0, 2.0, ambient=0.5)


def dirt(rng):
    col, h = soil(rng, (0.47, 0.36, 0.23), (0.38, 0.28, 0.17), 0.12)
    ruts = fbm(rng, 3.0, lo=2)
    cv = Canvas(col, h + 0.18 * ruts)
    stones(cv, rng, 2400, (0.8, 2.2), np.array([[0.46, 0.38, 0.28], [0.40, 0.33, 0.24], [0.52, 0.47, 0.40], [0.33, 0.27, 0.20]]),
           0.25, 0.2, template=9)
    stones(cv, rng, 170, (2.5, 5.0), np.array([[0.50, 0.46, 0.41], [0.44, 0.40, 0.35], [0.52, 0.45, 0.36]]), 0.3, 0.35)
    stones(cv, rng, 18, (6.0, 9.0), np.array([[0.53, 0.51, 0.48], [0.45, 0.42, 0.38]]), 0.32, 0.45, template=21)
    return finish(cv, 7.0, 2.5, ambient=0.5)


def forest(rng):
    col, h = soil(rng, (0.17, 0.12, 0.08), (0.12, 0.10, 0.06), 0.1)
    cv = Canvas(col, h)
    moss = fbm(rng, 2.6, lo=2)
    m = moss > 0.5
    cv.c[m] = cv.c[m] * 0.4 + np.array([0.16, 0.24, 0.07]) * (0.7 + 0.6 * rng.random((m.sum(), 1)))
    cv.h[m] += 0.12
    blades(cv, rng, 9000, (4, 9), 1, 0.15, np.array([[0.20, 0.30, 0.09], [0.16, 0.26, 0.08]]), tip_light=0.4)
    twigs(cv, rng, 140, 0.2)
    leaf_pal = np.array([[0.30, 0.20, 0.10], [0.36, 0.25, 0.11], [0.26, 0.17, 0.08], [0.40, 0.31, 0.13],
                         [0.26, 0.27, 0.11], [0.33, 0.17, 0.08]])
    leaves(cv, rng, 2000, (4.0, 8.0), leaf_pal, 0.25)
    stones(cv, rng, 60, (2.0, 4.0), np.array([[0.40, 0.40, 0.38], [0.30, 0.31, 0.28]]), 0.2, 0.3)
    return finish(cv, 5.0, 2.4, ambient=0.45)


def slabs(rng, count, warp):
    """Periodic Voronoi slabs: for each pixel, the nearest seed's index, and the gap to the
    second nearest (small along the cracks between slabs). Coordinates are warped by noise so
    the edges are irregular."""
    yy, xx = np.mgrid[0:N, 0:N].astype(float)
    xx += (fbm(rng, 2.4, lo=2, hi=24) - 0.5) * warp
    yy += (fbm(rng, 2.4, lo=2, hi=24) - 0.5) * warp
    pts = rng.random((count, 2)) * N
    d1 = np.full((N, N), 1e9)
    d2 = np.full((N, N), 1e9)
    idx = np.zeros((N, N), dtype=int)
    for k, (px, py) in enumerate(pts):
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                d = np.hypot(xx - px - ox, yy - py - oy)
                closer = d < d1
                d2 = np.where(closer, d1, np.minimum(d2, d))
                idx = np.where(closer, k, idx)
                d1 = np.where(closer, d, d1)
    return idx, d2 - d1, (xx, yy, pts)


def rock(rng):
    """Cliff rock: angular grey-brown slabs, each its own tone and tilt, split by dark cracks,
    with a fine grain and a little lichen. The ground shader stretches it vertically on cliff
    faces."""
    idx, gap, (xx, yy, pts) = slabs(rng, 70, 60.0)
    tone = rng.uniform(0.8, 1.15, len(pts))[idx]
    tilt = rng.normal(0, 1, (len(pts), 2))
    h = 0.5 + 0.004 * (tilt[idx, 0] * (xx - pts[idx, 0]) + tilt[idx, 1] * (yy - pts[idx, 1]))
    h = np.clip(h, 0.2, 0.8)
    crack = np.clip(1.0 - gap / 5.0, 0, 1) ** 1.5
    fine = fbm(rng, 1.8, lo=16)
    big = fbm(rng, 2.8)
    col = np.array((0.47, 0.44, 0.40)) * (1 - big[..., None]) + np.array((0.33, 0.32, 0.31)) * big[..., None]
    col = col * tone[..., None] * (0.88 + 0.24 * fine[..., None])
    lichen = (fbm(rng, 2.8, lo=3) > 0.74) & (crack < 0.2)
    col[lichen] = col[lichen] * 0.6 + np.array((0.25, 0.29, 0.14)) * 0.45
    h = h + 0.06 * fine - 0.4 * crack
    cv = Canvas(col * (1 - 0.8 * crack)[..., None], h)
    return finish(cv, 5.0, 2.5, ambient=0.5)


# --- Output --------------------------------------------------------------------------------

def save_png(path, rgba):
    a = (np.clip(rgba, 0, 1) * 255 + 0.5).astype(np.uint8)
    h, w = a.shape[:2]
    raw = b"".join(b"\x00" + a[y].tobytes() for y in range(h))

    def chunk(t, d):
        return struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) \
        + chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    os.makedirs(OUT, exist_ok=True)
    for i, (name, gen) in enumerate((("grass", grass), ("grass_dry", grass_dry), ("dirt", dirt), ("forest", forest), ("rock", rock))):
        rgba = gen(np.random.default_rng(7000 + i))
        save_png(os.path.join(OUT, name + ".png"), rgba)
        print(name, "mean rgb", np.round(rgba[..., :3].mean((0, 1)), 3), "height", round(float(rgba[..., 3].mean()), 2))


if __name__ == "__main__":
    main()
