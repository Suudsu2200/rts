"""The castle and the Heartgrove at work: sprite sheets laid over their sprites while they train
(base_life.gd draws them; the Hellmaw's are from fire.py).

  hq_work      a loop, 24 frames: a smith at the forge in the yard, sparks, smoke, flickering windows
  hq_ready     once, 24 frames: the portcullis goes up on a lit gateway, and comes down again
  grove_work   a loop, 40 frames: light breathing through every lantern, window and rune, motes
               spiralling up from the pool, petals coming down
  grove_ready  once, 20 frames: light wells out of the door and climbs the tree to its crown

Where something moves (the smith, the portcullis) the building's own model is rendered again with
it moved, and what changed is kept. Light is found the same way: the model rendered with nothing
but its glowing parts, so what a leaf hides stays hidden. Needs what buildings.py needs:
    python art/soft/life.py [hq] [grove] [--out dir]
"""
import math
import os
import runpy
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import buildings as S  # noqa: E402
import render as R  # noqa: E402

COLS = 6
LOOP = 24
GROVE_LOOP = 40          # slower, so it needs more
SIN, COS = math.sin(math.radians(55)), math.cos(math.radians(55))


def blur(a, r):
    """Gaussian blur of a (H, W) or (H, W, n) array."""
    k = np.exp(-(np.arange(-int(3 * r), int(3 * r) + 1) / r) ** 2 / 2)
    k /= k.sum()
    for axis in (0, 1):
        a = np.apply_along_axis(lambda v: np.convolve(v, k, "same"), axis, a)
    return a


class Set:
    """One building's stage: its plain sprite, its glow, and a canvas cropped round it."""

    def __init__(self, B, C, build, mats, ortho, look, box):
        self.B, self.C, self.build, self.mats, self.stage = B, C, build, mats, B.Stage(ortho, look)
        ax, ay = self.stage.anchor()
        self.x0, self.y0 = int(ax - box[0]), int(ay - box[1])
        self.w, self.h = box[2], box[3]
        self.anchor = (ax - self.x0, ay - self.y0)
        self.Y, self.X = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        self.plain = self.shot()

    def cut(self, a):
        return a[self.y0:self.y0 + self.h, self.x0:self.x0 + self.w]

    def model(self, **moved):
        S.textures.__delitem__(slice(1, None))
        b, g = self.C.Builder("b"), self.C.Builder("g")
        self.build(b, g, self.mats(), **moved)
        return b, g

    def shot(self, **moved):
        b, g = self.model(**moved)
        return self.cut(self.stage.render(b, g)[0])

    def changed(self, **moved):
        """What's different in the picture when these parts move, as a layer to lay over it."""
        a = self.shot(**moved)
        diff = np.abs(a[..., :3] - self.plain[..., :3]).max(-1)
        out = a.copy()
        out[..., 3] = np.clip((diff - 0.02) * 25, 0, 1) * a[..., 3]
        return out

    def glow(self):
        """Only what shines, on black (linear)."""
        b, _ = self.model()
        world, R.WORLD = R.WORLD, (0.0, 0.0, 0.0)
        img, _ = self.stage.shoot(b.shapes, [], [0, 0, 1, 0])
        R.WORLD = world
        return self.cut(img[..., :3] * img[..., 3:]) ** 2.2

    def at(self, x, y, z):
        return self.anchor[0] + x * 40.0, self.anchor[1] - (y * SIN + z * COS) * 40.0

    def spot(self, x, y, r, flat=1.0):
        return np.exp(-(((self.X - x) / r) ** 2 + ((self.Y - y) / (r * flat)) ** 2))


def light(rgb):
    """Light to add, as a layer to lay over: its colour at full strength, as opaque as it's bright."""
    a = np.clip(rgb.max(-1), 0, 1)
    return np.concatenate([np.clip(rgb / np.maximum(rgb.max(-1, keepdims=True), 1e-5), 0, 1), a[..., None]], -1)


def over(top, under):
    at, au = top[..., 3:], under[..., 3:]
    a = at + au * (1 - at)
    return np.concatenate([(top[..., :3] * at + under[..., :3] * au * (1 - at)) / np.maximum(a, 1e-5), a], -1)


def tone(mask, rgb):
    return mask[..., None] * np.array(rgb, np.float32)


def save(frames, name, out):
    h, w = frames[0].shape[:2]
    s = np.zeros((math.ceil(len(frames) / COLS) * h, COLS * w, 4), np.uint8)
    for k, f in enumerate(frames):
        s[k // COLS * h:(k // COLS + 1) * h, k % COLS * w:(k % COLS + 1) * w] = (np.clip(f, 0, 1) * 255 + 0.5).astype(np.uint8)
    Image.fromarray(s, "RGBA").save(os.path.join(out, name + ".png"))
    print(name, len(frames), "frames of", (w, h))


# --- The castle ---------------------------------------------------------------------------------

def swing(t):
    """How high the hammer is, 0..1, through one blow: down fast, a small bounce, up slowly."""
    if t < 0.12:
        return 0.0
    if t < 0.24:
        return 0.16 * math.sin((t - 0.12) / 0.12 * math.pi)
    if t < 0.76:
        k = (t - 0.24) / 0.52
        return k * k * (3 - 2 * k)
    return 1.0 if t < 0.84 else 1.0 - ((t - 0.84) / 0.16) ** 2


def castle(B, C, out):
    s = Set(B, C, B.build_hq, B.Mats, 15.0, 1.6, (140, 250, 280, 345))
    print("hq anchor", s.anchor)
    fx, fy, big = B.FORGE

    def smithy(x, y, z):
        return s.at(fx + x * big, fy + y * big, z * big)
    shine = s.glow()
    warm = shine * np.array([1.0, 0.75, 0.35])
    bloom = blur(warm, 3.0) * 1.3 + blur(warm, 9.0) * 2.0
    ember = np.clip(shine[..., 0] * 1.6, 0, 1) * (shine[..., 2] < 0.08 * shine[..., 0])            # the coals keep their own colour
    bloom = bloom * (1 - 0.95 * ember)[..., None]
    r = np.random.default_rng(6)
    wild = blur(r.uniform(-1, 1, (s.h, s.w)), 9.0)
    wild = wild / np.abs(wild).max() * math.tau * 2                         # each window flickers to its own time
    anvil, coals = smithy(-0.04, -0.04, 0.38), smithy(-0.4, 0.08, 0.42)
    stacks = [s.at(-2.28, 0.7, 2.95), smithy(-0.42, 0.27, 1.58)]
    poses = {}
    frames = []
    for k in range(LOOP):
        t = k / LOOP
        beat = (t * 2) % 1.0                                                # two blows a loop
        up = round(swing(beat), 3)
        if up not in poses:
            poses[up] = s.changed(swing=up)
        flick = 0.62 + 0.2 * np.sin(math.tau * 2 * t + wild) + 0.14 * np.sin(math.tau * 5 * t + wild * 1.7)
        rays = bloom * flick[..., None]
        rays = rays + tone(s.spot(*coals, 24, 0.8) * (0.34 + 0.1 * math.sin(math.tau * 3 * t)), (1.0, 0.52, 0.16))
        hit = math.exp(-beat * 11)
        rays = rays + tone(s.spot(*anvil, 40, 0.8) * 0.3 * hit, (1.0, 0.75, 0.36))
        flash = tone(s.spot(*anvil, 6.5) * 1.1 * hit, (1.0, 0.9, 0.6))
        q = np.random.default_rng(20 + int(t * 2))                          # sparks off the iron
        for _ in range(20):
            a, v, lift = q.uniform(-3.0, -0.1), q.uniform(18, 62), q.uniform(24, 78)
            for tail in range(3):
                p = max(beat - tail * 0.02, 0) * 0.95
                if beat < 0.62:
                    flash = flash + tone(s.spot(anvil[0] + math.cos(a) * v * p, anvil[1] - lift * p + 110 * p * p, 1.7 - 0.3 * tail) * (1 - beat / 0.62) * (1 - 0.25 * tail), (1.0, 0.72, 0.3))
        smoke = np.zeros((s.h, s.w), np.float32)
        for i, (x, y) in enumerate(stacks):
            for j in range(7):
                p = (t + j / 7 + 0.4 * i) % 1.0
                sway = 11 * p + 3.5 * math.sin(math.tau * (p * 1.3 + 0.37 * j))
                size = 4.0 + 13 * p
                smoke = 1 - (1 - smoke) * (1 - 0.46 * math.sin(min(p * 1.15 + 0.06, 1) * math.pi) ** 0.8 * s.spot(x + sway, y - 62 * p, size, 0.85))
        air = np.concatenate([np.full((s.h, s.w, 3), 0.62) * (0.8 + 0.2 * smoke[..., None]), smoke[..., None]], -1)
        frames.append(over(light(flash), over(air, over(poses[up], light(rays)))))   # the light falls behind him, the sparks in front
    save(frames, "hq_work", out)

    gate = s.at(0, -3.17, 0.0)                                             # the foot of the gateway, 48 px wide and 65 high
    inside = {}
    frames = []
    for k in range(24):
        t = k / 23
        open_ = min(t / 0.24, 1) if t < 0.66 else max(1 - (t - 0.66) / 0.2, 0)
        open_ = open_ * open_ * (3 - 2 * open_) if t < 0.66 else open_ ** 1.6     # winched up, let fall
        g = round(open_, 3)
        if g not in inside:
            inside[g] = s.changed(gate=g) if g > 0 else np.zeros((s.h, s.w, 4))
        lit = min(open_ * 1.3, 1)
        up = gate[1] - s.Y
        arch = np.where(up < 1.02 * COS * 40, np.abs(s.X - gate[0]) < 23.5, np.hypot(s.X - gate[0], (up - 1.02 * COS * 40) / COS) < 23.5) * (up > 0.5)
        now = over(inside[g], s.plain)[..., :3]
        dark = arch * (now.max(-1) < 0.3)                                      # behind the bars, not on them
        rays = tone(dark * (0.95 - 0.5 * np.clip(up / 40, 0, 1)) * lit, (1.0, 0.76, 0.38))
        below = np.maximum(-up, 0)
        spill = np.exp(-((s.X - gate[0]) / (22 + 0.5 * below)) ** 4) * np.clip(below / 3, 0, 1) * np.exp(-below / 24)
        rays = rays + tone(spill * 0.6 * lit, (1.0, 0.76, 0.4)) + tone(s.spot(gate[0], gate[1] - 12, 58, 0.75) * 0.16 * lit, (1.0, 0.72, 0.36))
        dust = np.zeros((s.h, s.w), np.float32)
        since = (t - 0.86) / 0.14
        if since > 0:                                                          # it lands: dust from under it
            for j in range(9):
                x = (j - 4) * 5.6
                dust = 1 - (1 - dust) * (1 - 0.45 * (1 - since) * s.spot(gate[0] + x * (1 + 0.7 * since), gate[1] - 1 - 6 * since, 6 + 6 * since, 0.6))
        air = np.concatenate([np.full((s.h, s.w, 3), (0.55, 0.49, 0.4)), dust[..., None]], -1)
        frames.append(over(air, over(light(rays), inside[g])))
    save(frames, "hq_ready", out)


# --- The Heartgrove -------------------------------------------------------------------------------

def grove(B, C, out):
    argv, sys.argv = sys.argv, ["faedrel_buildings.py", "--", "nothing"]
    F = runpy.run_path(os.path.join(R.UNITS, "faedrel_buildings.py"), run_name="grove")
    sys.argv = argv
    s = Set(B, C, F["build_grove"], F["Mats"], 16.0, 2.4, (150, 315, 300, 450))
    print("grove anchor", s.anchor)
    shine = s.glow()
    bloom = blur(shine, 2.5) * 1.1 + blur(shine, 7.0) * 1.8 + blur(shine, 18.0) * 1.3
    bloom = bloom * (1 - 0.8 * np.clip(shine.max(-1, keepdims=True) * 1.6, 0, 1))              # light round them: they shine already
    lamps = blur(shine, 1.2) * 0.55 * (shine.max(-1, keepdims=True) > 0.05) * (s.Y < s.at(0, -1.0, 0)[1])[..., None]
    alone, _ = s.stage.shoot(s.model()[0].shapes, [], [0, 0, 1, 1])
    solid = np.clip(blur(s.cut(alone)[..., 3], 1.0), 0, 1)                                    # the tree and its things, not the ground
    foot, crown = s.at(0, -0.4, 0)[1], s.at(0, 0.6, 7.6)[1]
    pool, door = s.at(-1.45, -2.15, 0.2), s.at(0, -0.4, 0.5)
    r = np.random.default_rng(8)
    motes = [(r.uniform(), r.uniform(0, math.tau), r.uniform(0.75, 1.15), r.uniform(1.7, 2.6), k % 3) for k in range(24)]
    petals = [(r.uniform(), r.uniform(-100, 100), r.uniform(0, math.tau), r.uniform(0.7, 1.0), k % 2) for k in range(16)]
    teal, violet, gold = (0.45, 1.0, 0.86), (0.75, 0.6, 1.0), (1.0, 0.82, 0.45)

    def mote(k, power=1.0):
        """Where one is, `k` of the way from the pool to the crown, and how it looks there."""
        ph, a, wide, size, tint = k
        return ph, a, wide, size * power, (teal, violet, gold)[tint]

    frames = []
    for k in range(GROVE_LOOP):
        t = k / GROVE_LOOP
        wave = 0.5 + 0.5 * np.sin(math.tau * (t + (s.Y - foot) / 210.0))              # light rising through the tree
        rays = bloom * (0.35 + 1.05 * wave ** 1.5)[..., None] + lamps * (wave ** 2)[..., None]
        for m in motes:
            ph, a, wide, size, tint = mote(m)
            p = (t + ph) % 1.0
            for tail in range(7):                                                               # each draws a ribbon of light behind it
                w = p - tail * 0.011
                if w <= 0:
                    break
                turn = a + w * 5.2
                x = pool[0] + (s.anchor[0] - pool[0]) * min(w * 1.7, 1) + (18 + 66 * w) * wide * math.cos(turn)
                y = pool[1] + (crown + 30 - pool[1]) * w + 11 * math.sin(turn)
                near = 1.0 if math.sin(turn) > -0.3 or w < 0.2 else 0.3                         # dimmer round the back
                rays = rays + tone(s.spot(x, y, size * (1 - 0.11 * tail)) * near * (1 - 0.13 * tail) * math.sin(p * math.pi) ** 0.6
                                   + (s.spot(x, y, size * 3.6) * 0.3 * near * math.sin(p * math.pi) if tail == 0 else 0), tint)
        for j in range(2):                                                                      # rings spreading on the pool
            p = (t + j / 2) % 1.0
            d = np.hypot(s.X - pool[0], (s.Y - pool[1]) / 0.72)
            rays = rays + tone(np.exp(-((d - 30 * p) / 1.7) ** 2) * (1 - p) * 0.8 * (d < 31), (0.8, 1.0, 1.0))
        fall = np.zeros((s.h, s.w, 4), np.float32)
        for ph, x, sway, scale, kind in petals:
            p = (t + ph) % 1.0
            px = s.anchor[0] + x + 9 * math.sin(sway + p * 7)
            py = s.at(0, 0.6, 5.0)[1] + 40 + 165 * p
            tip = 0.5 + 0.5 * math.sin(sway + p * 13)
            a = np.exp(-(((s.X - px) / (3.0 * scale)) ** 2 + ((s.Y - py) / (1.1 + 1.7 * tip)) ** 2) ** 2) * min(p * 8, 1) * min((1 - p) * 5, 1)
            c = (1.0, 0.95, 1.0) if kind else (0.72, 0.92, 0.5)
            fall = over(np.concatenate([np.full((s.h, s.w, 3), c), a[..., None] * 0.95], -1), fall)
        frames.append(over(fall, light(rays)))
    save(frames, "grove_work", out)

    lum = np.clip(s.plain[..., :3].max(-1), 0, 1)
    frames = []
    for k in range(20):
        t = k / 19
        rise = min(t / 0.62, 1.0)
        front = foot + 25 + (crown - 35 - foot - 25) * (1 - (1 - rise) ** 1.5)                      # the light's leading edge
        band = np.exp(-np.maximum(front - s.Y, 0) ** 2 / 90.0) * np.exp(-np.maximum(s.Y - front, 0) / 62.0)
        tree = solid * np.exp(-(np.abs(s.X - s.anchor[0]) / 132.0) ** 6)
        fade = 1 - max((t - 0.55) / 0.45, 0)
        rays = tone(band * tree * (0.2 + 1.0 * lum ** 1.3) * 0.95 * fade, (0.66, 1.0, 0.84)) + bloom * (0.5 + 1.6 * band * fade)[..., None] * min(t * 8, 1) * fade ** 0.5
        burst = math.sin(min(t / 0.5, 1) * math.pi)                                                 # out of the door, over the glade
        rays = rays + tone(s.spot(door[0], door[1] + 6, 20 + 16 * burst, 1.1) * 0.95 * burst, (1.0, 0.88, 0.55))
        beam = np.exp(-((s.X - door[0]) / (10 + 0.55 * np.maximum(s.Y - door[1], 0))) ** 4) * np.clip((s.Y - door[1]) / 8, 0, 1) * np.exp(-np.maximum(s.Y - door[1], 0) / 52)
        rays = rays + tone(beam * 0.55 * burst, (1.0, 0.86, 0.55))
        ring = 18 + 104 * (1 - (1 - t) ** 2)
        d = np.hypot(s.X - s.anchor[0], (s.Y - foot - 22) / SIN)
        rays = rays + tone(np.where(d > ring, np.exp(-((d - ring) / 2.2) ** 2), np.exp(-((ring - d) / 9) ** 2)) * (1 - t) ** 1.4 * 0.75 * np.clip((s.Y - foot + 42) / 34, 0, 1), teal)
        q = np.random.default_rng(31)
        for j in range(34):                                                                         # and up out of the crown
            a, v, start = q.uniform(-math.pi, 0), q.uniform(30, 85), q.uniform(0.25, 0.55)
            p = (t - start) / (1 - start)
            if p > 0:
                x = s.anchor[0] + math.cos(a) * (62 + v * p)
                y = crown + 75 + math.sin(a) * (42 + v * p * 0.8) + 24 * p * p
                rays = rays + tone((s.spot(x, y, 2.4) + 0.3 * s.spot(x, y, 6.5)) * (1 - p) ** 0.8, (teal, violet, gold)[j % 3])
        frames.append(light(rays))
    save(frames, "grove_ready", out)


if __name__ == "__main__":
    args = sys.argv[1:]
    B, C = S.load()
    out = B.OUT
    if "--out" in args:
        i = args.index("--out")
        out = args[i + 1]
        del args[i:i + 2]
        os.makedirs(out, exist_ok=True)
    if not args or "hq" in args:
        castle(B, C, out)
    if not args or "grove" in args:
        grove(B, C, out)
    print("DONE")
