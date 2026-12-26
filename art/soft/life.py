"""The castle and the Heartgrove at work: sprite sheets laid over their sprites while they train
(base_life.gd draws them; the Hellmaw's are from fire.py).

  hq_work      a loop, 24 frames: a smith at the forge in the yard, sparks, smoke, flickering windows
  hq_ready     once, 24 frames: the portcullis goes up on a lit gateway, and comes down again
  grove_work   a loop, 40 frames: light breathing through every lantern, window and rune, motes
               spiralling up from the pool, petals coming down
  grove_ready  once, 20 frames: light wells out of the door and climbs the tree to its crown
  warren_*     Gnawers pop out of the burrows, look about and duck; dirt flies as a litter comes out
  nest_*       the great egg beats like a heart while spiderlings circle it; it bursts
  altar_*      the blood heaves and drifts up to the sigil; a column of it stands on the altar
  hollow_*     a wolf looks out of the den and fireflies go round the hill; a howl, and leaves blow out
  moonwell_*   the moon's light falls on the water and the rings go out; the pool leaps up in a column
  enchanted_*  the great bud stirs, lights chase round the fairy ring; it bursts into flower
  ancient_*    its eyes open and close as it dozes, light in its leaves; it wakes, and shakes its crown
  barracks_*   two men spar in the yard; the hall doors are flung open
  tower_*      the orrery turns and rocks go round the tower; a bolt from the orb lands on the sign
  armory_*     hammer on anvil, the furnace breathing; it roars (an upgrade is finished)
  bestiary_*   the hawks bob and stretch, fire breathes in the den; the grate goes up on a gout of it
  reliquary_*  the star in its steeple breathes and the windows with it, motes going up; the doors open on its light
  works_*      the ram is hauled up and dropped on the block; the furnace roars

Where something moves (the smith, the portcullis) the building's own model is rendered again with
it moved, and what changed is kept. Light is found the same way: the model rendered with nothing
but its glowing parts, so what a leaf hides stays hidden. Needs what buildings.py needs:
    python art/soft/life.py [hq] [grove] [warren] [nest] [altar] [works] [hollow] [moonwell]
                              [enchanted] [ancient] [barracks] [tower] [armory] [bestiary] [reliquary] [--out dir]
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
        self.plain_team = self.team

    def cut(self, a):
        return a[self.y0:self.y0 + self.h, self.x0:self.x0 + self.w]

    def model(self, **moved):
        S.textures.__delitem__(slice(1, None))
        b, g = self.C.Builder("b"), self.C.Builder("g")
        self.build(b, g, self.mats(), **moved)
        return b, g

    def shot(self, **moved):
        b, g = self.model(**moved)
        color, team, _ = self.stage.render(b, g)
        self.team = self.cut(team)[..., 3]                                  # where it's in the player's colour
        return self.cut(color)

    def changed(self, **moved):
        """What's different in the picture when these parts move, as a layer to lay over it."""
        a = self.shot(**moved)
        diff = np.abs(a[..., :3] - self.plain[..., :3]).max(-1)
        out = a.copy()
        # These sheets aren't tinted: leave alone what was in the player's colour and still is.
        out[..., 3] = np.clip((diff - 0.02) * 25, 0, 1) * a[..., 3] * (1 - np.clip(np.minimum(self.team, self.plain_team) * 1.6, 0, 1))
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


# --- The rest of the Human base -------------------------------------------------------------------

FIRE, AMBER, SPELL = (1.0, 0.62, 0.22), (1.0, 0.76, 0.4), (0.72, 0.45, 1.0)


def lamplight(s, seed):
    """Every lit window and flame of a building, each flickering to its own time: call it with t (0..1)."""
    shine = s.glow()
    bloom = halo(shine)
    wild = blur(np.random.default_rng(seed).uniform(-1, 1, (s.h, s.w)), 9.0)
    wild = wild / np.abs(wild).max() * math.tau * 2
    return lambda t, power=1.0: bloom * ((0.6 + 0.22 * np.sin(math.tau * 2 * t + wild) + 0.15 * np.sin(math.tau * 5 * t + wild * 1.7)) * power)[..., None]


def barracks(B, C, out):
    s = Set(B, C, B.build_barracks, B.Mats, 11.0, 1.4, (96, 190, 192, 290))
    print("barracks anchor", s.anchor)
    lamps = lamplight(s, 3)
    stack = [s.at(1.37, 1.87, 3.6)]
    ring_ = s.at(0.0, -1.12, 0.62)
    n, frames = 40, []
    for k in range(n):
        t = k / n
        layer = s.changed(spar=t)
        rays = lamps(t)
        for hit, side in ((0.11, 1), (0.61, -1)):                             # steel on shield: a spark, and grit off the sand
            since = (t - hit) % 1.0
            if since < 0.16:
                q = since / 0.16
                at = (ring_[0] + 5 * side, ring_[1])
                rays = rays + tone(s.spot(*at, 5 + 5 * q) * (1 - q) ** 2 * 0.9, (1.0, 0.9, 0.65)) + specks(s, at, q, 9, 60 + side, (0, math.tau), (8, 24), (6, 26), 24, 1.4, (1.0, 0.86, 0.5))
            q = ((t - hit + 0.04) % 1.0) / 0.3
            layer = over(puff(s, (ring_[0] - 14 * side, ring_[1] + 15), q, 6, 9 + side, 12, 5, (0.52, 0.42, 0.28), 0.4), layer)
        frames.append(over(light(rays), over(column(s, stack, t, 58, 0.34, 0.66), layer)))
    save(frames, "barracks_work", out)
    door = s.at(0.22, 0.12, 0.45)
    frames = []
    for k in range(22):
        t = k / 21
        o = ease(0.02, 0.2, t) * 1.06 - 0.06 * ease(0.2, 0.3, t) - ease(0.66, 0.9, t)               # flung open, past and back; pulled to
        lit = min(max(o, 0), 1)
        down = np.maximum(s.Y - door[1] - 8, 0)
        spill = np.exp(-((s.X - door[0]) / (14 + 0.5 * down)) ** 4) * np.clip(down / 3, 0, 1) * np.exp(-down / 30)
        rays = lamps(t) + tone(spill * 0.7 * lit, AMBER) + tone(s.spot(door[0], door[1], 26, 0.9) * 0.35 * lit, AMBER)
        layer = s.changed(door=round(lit, 2))
        layer = over(puff(s, (door[0], door[1] + 18), (t - 0.12) / 0.6, 10, 4, 30, 8, (0.55, 0.49, 0.4), 0.35), layer)
        frames.append(over(light(rays), layer))
    save(frames, "barracks_ready", out)


def reliquary(B, C, out):
    import importlib
    M = importlib.import_module("reliquary")
    M.B = B
    s = Set(B, C, M.build_reliquary, M.Mats, 16.5, 2.3, (150, 262, 300, 400))
    print("reliquary anchor", s.anchor)
    shine = s.glow()
    near, far = halo(shine, 0.7), halo(shine, 2.2)
    star, rose, sill = s.at(0, M.CROSS - 0.1, 4.98), s.at(0, M.FRONT, 2.98), s.at(0, M.FRONT, 0.5)
    pale, blue = (0.85, 0.93, 1.0), (0.4, 0.58, 1.0)

    def rays(at, t, n, long, turn, wide=0.09):
        """Long thin rays from a point, going slowly round."""
        dx, dy = s.X - at[0], (s.Y - at[1]) / 0.82
        r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
        spread = np.abs(((a - turn) * n / math.tau + 0.5) % 1.0 - 0.5) * math.tau / n
        return np.exp(-(spread * r / (1.2 + wide * r)) ** 2) * np.exp(-r / long) * np.clip(r / 5, 0, 1)

    def motes(t, count, seed, loops=1):
        """Light, going up past the windows and the spires."""
        rng, got = np.random.default_rng(seed), np.zeros((s.h, s.w), np.float32)
        for _ in range(count):
            x, y0, ph, up, sway = rng.uniform(-88, 88), rng.uniform(-40, 70), rng.uniform(0, 1), rng.uniform(70, 150), rng.uniform(3, 8)
            q = (t * loops + ph) % 1.0
            got += s.spot(s.anchor[0] + x + sway * math.sin(q * 7 + ph * 9), s.anchor[1] + y0 - 60 - up * q, 1.3 + 0.5 * math.sin(ph * 40)) * math.sin(q * math.pi)
        return got
    # Nothing it gives off gets as far as the edge of the frame.
    edge = np.clip(np.minimum(np.minimum(s.X, s.w - 1 - s.X), np.minimum(s.Y, s.h - 1 - s.Y)) / 34, 0, 1)[..., None]
    n, frames = 48, []
    for k in range(n):
        t = k / n
        beat = 0.5 - 0.5 * math.cos(math.tau * t)
        glow = near * (0.35 + 0.5 * beat) + far * (0.15 + 0.4 * beat)
        glow = glow + tone(s.spot(*star, 13 + 5 * beat) * (0.5 + 0.4 * beat), pale) + tone(rays(star, t, 8, 26 + 12 * beat, t * math.tau / 8) * 0.8, pale)
        glow = glow + tone(motes(t, 34, 4), pale) * 0.9
        frames.append(light(glow * edge))
    save(frames, "reliquary_work", out)
    frames, doors = [], {0.0: np.zeros((s.h, s.w, 4), np.float32)}
    for k in range(30):
        t = k / 29
        o = ease(0.04, 0.3, t) * (1 - ease(0.72, 0.97, t))
        step = round(o * 5) / 5                                               # (a cathedral takes a while to render: five places for the door to be)
        if step not in doors:
            doors[step] = s.changed(door=step)
        layer = doors[step]
        down = np.maximum(s.Y - sill[1], 0)
        spill = np.exp(-((s.X - sill[0]) / (15 + 0.62 * down)) ** 4) * np.clip(down / 4, 0, 1) * np.exp(-down / 52)
        flare = math.sin(min(t / 0.8, 1) * math.pi) ** 0.8
        glow = near * (0.5 + 1.0 * flare) * (1 - 0.6 * t) + far * (0.9 * flare)
        glow = glow + tone(spill * 0.9 * o, pale) + tone(s.spot(sill[0], sill[1] - 12, 30, 1.1) * 0.45 * o, blue)
        glow = glow + tone(rays(star, t, 12, 34 + 74 * flare, 0.4 * t) * flare, pale) + tone(s.spot(*star, 18 + 20 * flare) * 0.9 * flare, pale)
        up = np.exp(-((s.X - star[0]) / (3 + 5 * flare)) ** 2) * np.clip((star[1] - s.Y) / 6, 0, 1)      # and it stands up off the steeple
        glow = glow + tone(up * 0.75 * flare, pale) + tone(motes(t, 50, 12) * flare, pale)
        frames.append(over(light(glow * edge), layer))
    save(frames, "reliquary_ready", out)


def tower(B, C, out):
    s = Set(B, C, B.build_tower, B.Mats, 14.0, 3.2, (96, 215, 192, 315))
    print("tower anchor", s.anchor)
    shine = s.glow()
    bloom = halo(shine)
    violet = (shine[..., 2] > shine[..., 1] * 1.25)[..., None]
    warm = blur(shine * ~violet, 4.0) * 1.2
    orb, sign = s.at(0.0, 0.9, 5.9), s.at(0.1, -1.62, 0.08)
    q = np.random.default_rng(5)
    motes = [(q.uniform(), q.uniform(0, math.tau), q.uniform(0.7, 1.15), q.uniform(1.4, 2.2)) for _ in range(14)]
    n, frames = 48, []
    for k in range(n):
        t = k / n
        pulse = 0.5 + 0.5 * math.sin(math.tau * 2 * t)
        rays = bloom * (0.4 + 0.5 * pulse) + warm * 0.4 + tone(s.spot(*orb, 21) * (0.3 + 0.22 * pulse), SPELL)
        d = np.arctan2((s.Y - sign[1]) / SIN, s.X - sign[0])                  # light running round the sign on the floor
        rim = np.exp(-((np.hypot(s.X - sign[0], (s.Y - sign[1]) / SIN) - 26) / 5.5) ** 2)
        rays = rays + tone(rim * np.clip(np.cos(d - math.tau * t), 0, 1) ** 5 * 0.75, SPELL)
        for ph, a, wide, size in motes:                                       # and drawn up from it to the orb
            p = (t * 2 + ph) % 1.0
            x = sign[0] + (orb[0] - sign[0]) * p + (24 + 22 * math.sin(p * math.pi)) * wide * math.cos(a + p * 7)
            y = sign[1] + (orb[1] - sign[1]) * p + 9 * math.sin(a + p * 7)
            rays = rays + tone((s.spot(x, y, size) + 0.28 * s.spot(x, y, size * 3.2)) * math.sin(p * math.pi) ** 0.7 * (1.0 if math.sin(a + p * 7) > -0.2 else 0.25), (0.8, 0.62, 1.0))
        frames.append(over(light(np.clip(rays, 0, None)), s.changed(spin=t)))
    save(frames, "tower_work", out)
    frames = []
    for k in range(22):
        t = k / 21
        charge = ease(0.0, 0.24, t) * (1 - ease(0.3, 0.44, t))                # gathered up in the orb, thrown down on the sign
        strike = math.exp(-((t - 0.3) / 0.09) ** 2)
        tail = np.exp(-max(t - 0.3, 0) * 5.5) * (t > 0.24)
        rays = bloom * (0.5 + 1.3 * charge + strike) + tone(s.spot(*orb, 12 + 20 * charge) * charge, SPELL)
        beam = np.exp(-((s.X - (orb[0] + (sign[0] - orb[0]) * (s.Y - orb[1]) / (sign[1] - orb[1]))) / (3.5 + 5 * strike)) ** 2) * (s.Y > orb[1]) * (s.Y < sign[1] + 6)
        rays = rays + tone(beam * strike * 0.9, (0.86, 0.72, 1.0))
        rim = ring(s, sign, 27, 2.4)
        rays = rays + tone(rim * tail, (0.85, 0.66, 1.0)) + tone(s.spot(*sign, 30, SIN) * 0.75 * tail, SPELL)
        up = np.maximum(sign[1] - s.Y, 0)                                     # a wall of light standing on it
        wall = np.clip(1 - (np.abs(s.X - sign[0]) / 27) ** 6, 0, 1) * np.exp(-up / (8 + 34 * tail)) * (s.Y < sign[1] + 12) * (0.45 + 0.55 * np.sin(s.X / 2.6 + t * 26) ** 2)
        rays = rays + tone(wall * tail * 0.7, (0.78, 0.55, 1.0))
        since = max((t - 0.3) / 0.7, 0)
        rays = rays + tone(ring(s, sign, 27 + 52 * (1 - (1 - since) ** 2), 1.7) * (1 - since) ** 1.6 * 0.6 * (since > 0), SPELL) + specks(s, sign, since, 26, 8, (0, math.tau), (12, 60), (22, 84), 60, 1.7, (0.84, 0.66, 1.0))
        frames.append(light(np.clip(rays, 0, None)))
    save(frames, "tower_ready", out)


def armory(B, C, out):
    s = Set(B, C, B.build_armory, B.Mats, 11.5, 1.8, (96, 205, 192, 305))
    print("armory anchor", s.anchor)
    lamps = lamplight(s, 7)
    ax, ay, big = B.ANVIL
    iron, mouth, stack = s.at(ax - 0.05 * big, ay - 0.02 * big, 0.38 * big), s.at(-0.12, 0.28, 0.6), [s.at(-0.12, 1.14, 4.1)]
    n, frames, memo = 32, [], {}
    for k in range(n):
        t = k / n
        beat = (t * 2) % 1.0
        up = round(swing(beat), 2)
        if up not in memo:
            memo[up] = s.changed(swing=up)
        blast = 0.5 + 0.5 * math.sin(math.tau * t - 0.8)                      # the bellows: the fire breathes
        down = np.maximum(s.Y - mouth[1], 0)
        rays = lamps(t) + tone(s.spot(*mouth, 20 + 6 * blast, 0.9) * (0.25 + 0.4 * blast), FIRE)
        rays = rays + tone(np.exp(-((s.X - mouth[0]) / (18 + 0.6 * down)) ** 4) * np.clip(down / 6, 0, 1) * np.exp(-down / 34) * (0.18 + 0.2 * blast), FIRE)
        hit = math.exp(-beat * 11)
        rays = rays + tone(s.spot(*iron, 26, 0.8) * 0.4 * hit + s.spot(*iron, 6) * hit, (1.0, 0.86, 0.55)) + specks(s, iron, beat / 0.55, 18, 20 + int(t * 2), (0, math.tau), (14, 46), (12, 50), 62, 1.6, (1.0, 0.72, 0.3))
        frames.append(over(light(rays), over(column(s, stack, t, 64, 0.42, 0.3), memo[up])))
    save(frames, "armory_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        roar = math.sin(min(t / 0.5, 1) * math.pi) ** 0.7
        rays = lamps(t, 1 + 0.6 * roar) + tone(s.spot(*mouth, 30 + 18 * roar, 0.9) * 0.8 * roar, FIRE) + specks(s, mouth, t, 30, 8, (0.2, 2.9), (14, 72), (14, 66), 78, 1.8, (1.0, 0.7, 0.3))
        rays = rays + specks(s, stack[0], t, 16, 9, (0, math.tau), (4, 24), (40, 80), 50, 1.6, (1.0, 0.6, 0.25))
        frames.append(light(rays))
    save(frames, "armory_ready", out)


def bestiary(B, C, out):
    s = Set(B, C, B.build_bestiary, B.Mats, 15.0, 1.6, (142, 205, 284, 350))
    print("bestiary anchor", s.anchor)
    lamps = lamplight(s, 9)
    den, vent, clutch = s.at(2.02, 0.42, 0.45), s.at(2.02, 1.77, 2.8), s.at(1.62, -1.9, 0.12)
    n, frames = 40, []

    def dip(t, a, w):
        q = ((t - a) % 1.0) / w
        return math.sin(math.pi * q) ** 2 * (1 + 0.25 * math.sin(q * 19)) if q < 1 else 0.0
    for k in range(n):
        t = k / n
        breath = 0.5 - 0.5 * math.cos(math.tau * t)
        nod = (round(dip(t, 0.05, 0.4), 2), round(-0.6 * dip(t, 0.35, 0.25) + dip(t, 0.62, 0.34), 2), round(0.8 * dip(t, 0.2, 0.3), 2))    # each to its own time; one throws its head
        layer = s.changed(nod=nod, breath=round(breath, 2))
        rays = lamps(t) + tone(s.spot(den[0], den[1], 24, 0.85) * (0.15 + 0.55 * breath), FIRE) + tone(s.spot(*vent, 15, 0.8) * (0.2 + 0.4 * breath), FIRE)
        rays = rays + tone(s.spot(*clutch, 24, 0.75) * (0.26 + 0.1 * math.sin(math.tau * 3 * t)), FIRE)
        for j in range(7):                                                    # embers off the clutch and out of the vent
            for at, high in ((clutch, 46), (vent, 58)):
                p = (t + j / 7) % 1.0
                x = at[0] + 13 * math.sin(j * 2.4) * (0.4 + p) + 3 * math.sin(p * 9 + j)
                rays = rays + tone(s.spot(x, at[1] - high * p, 1.5) * math.sin(p * math.pi) ** 0.7, (1.0, 0.7, 0.3))
        frames.append(over(light(rays), over(column(s, [vent], t, 60, 0.34, 0.28), layer)))
    save(frames, "bestiary_work", out)
    frames, memo = [], {}
    for k in range(22):
        t = k / 21
        g = round(ease(0.04, 0.24, t) - ease(0.72, 0.84, t) ** 2, 2)          # heaved up; let drop
        if g not in memo:
            memo[g] = s.changed(gate=g, breath=1.0 if 0 < g else 0.0, nod=(-0.5 * g, -0.7 * g, -0.6 * g))
        roar = math.exp(-((t - 0.3) / 0.13) ** 2)
        down = np.maximum(s.Y - den[1], 0)
        jet = np.exp(-((s.X - den[0] + 4 * np.sin(down / 8 - t * 25)) / (12 + 0.4 * down)) ** 2) * np.clip(down / 5, 0, 1) * np.exp(-(down / (14 + 46 * roar)) ** 3)
        rays = lamps(t) + tone(jet * roar, (1.0, 0.45, 0.1)) + tone(np.clip(jet - 0.35, 0, 1) * 1.5 * roar, (1.0, 0.86, 0.45)) + tone(s.spot(den[0], den[1], 34, 0.85) * 0.5 * (0.4 * g + roar), FIRE)
        rays = rays + specks(s, den, (t - 0.2) / 0.8, 24, 5, (0.2, 2.9), (20, 82), (12, 54), 84, 1.8, (1.0, 0.68, 0.28))
        layer = memo[g]
        layer = over(puff(s, (den[0], den[1] + 16), (t - 0.82) / 0.18, 8, 3, 22, 7, (0.5, 0.44, 0.36), 0.5), layer)
        frames.append(over(light(rays), layer))
    save(frames, "bestiary_ready", out)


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


def forest():
    argv, sys.argv = sys.argv, ["faedrel_buildings.py", "--", "nothing"]
    F = runpy.run_path(os.path.join(R.UNITS, "faedrel_buildings.py"), run_name="forest")
    sys.argv = argv
    return F


TEAL, VIOLET, GOLD, MOON = (0.45, 1.0, 0.86), (0.75, 0.6, 1.0), (1.0, 0.82, 0.45), (0.78, 0.92, 1.0)


def halo(shine, wide=1.0):
    """The light round everything that shines (it shines already itself)."""
    bloom = blur(shine, 2.5 * wide) * 1.0 + blur(shine, 7.0 * wide) * 1.6
    return bloom * (1 - 0.8 * np.clip(shine.max(-1, keepdims=True) * 1.6, 0, 1))


def leaves(s, at, t, count, seed, arc, speed, lift, fall, size, tones):
    """Leaves blown out of a point, turning over as they go."""
    q = np.random.default_rng(seed)
    out = np.zeros((s.h, s.w, 4), np.float32)
    for j in range(count):
        a, v, up, spin, k = q.uniform(*arc), q.uniform(*speed), q.uniform(*lift), q.uniform(0, 6.3), size * q.uniform(0.7, 1.3)
        go = 1 - (1 - t) ** 1.7
        x = at[0] + math.cos(a) * v * go + 5 * math.sin(spin + 7 * t)
        y = at[1] + math.sin(a) * v * 0.6 * go - up * go + fall * t * t
        turn, thin = spin + 5 * t, 0.3 + 0.7 * abs(math.sin(spin + 9 * t))
        c, n = math.cos(turn), math.sin(turn)
        u, w = (s.X - x) * c + (s.Y - y) * n, (-(s.X - x) * n + (s.Y - y) * c) / thin
        m = np.clip((1 - (u / (k * 1.9)) ** 2 - (w / k) ** 2) * k, 0, 1) * min((1 - t) * 3, 1) * min(t * 12, 1)
        out = over(np.concatenate([np.broadcast_to(np.array(tones[j % len(tones)], np.float32), (s.h, s.w, 3)), m[..., None]], -1), out)
    return out


def ring(s, at, r, width, squash=SIN):
    d = np.hypot(s.X - at[0], (s.Y - at[1]) / squash)
    return np.where(d > r, np.exp(-((d - r) / width) ** 2), np.exp(-((r - d) / (width * 3)) ** 2))


def flies(s, t, count, seed, centre, wide, high, tones, size=1.9):
    """Lights wandering round a place, each on its own looping path."""
    q = np.random.default_rng(seed)
    out = np.zeros((s.h, s.w, 3), np.float32)
    for j in range(count):
        a, turns, ph, k = q.uniform(0, math.tau), int(q.integers(1, 3)) * (1 if j % 2 else -1), q.uniform(0, math.tau), q.uniform(0.5, 1.05)
        for tail in range(4):
            w = math.tau * (t - 0.008 * tail)
            x = centre[0] + wide * k * math.cos(a + turns * w) + 7 * math.sin(2 * w + ph)
            y = centre[1] + wide * 0.5 * k * math.sin(a + turns * w) - high * (0.5 + 0.5 * math.sin(w + ph))
            pulse = 0.45 + 0.55 * math.sin(2 * w + ph * 2)
            out += tone(s.spot(x, y, size * (1 - 0.15 * tail)) * (1 - 0.24 * tail) * max(pulse, 0.12) + (s.spot(x, y, size * 3.4) * 0.28 * max(pulse, 0) if tail == 0 else 0), tones[j % len(tones)])
    return out


def ease(a, b, x):
    k = min(max((x - a) / (b - a), 0.0), 1.0)
    return k * k * (3 - 2 * k)


LEAF = ((0.12, 0.3, 0.06), (0.22, 0.46, 0.1), (0.4, 0.58, 0.16), (0.72, 0.68, 0.3))
BLOSSOM = ((0.98, 0.86, 0.91), (0.93, 0.58, 0.72), (0.99, 0.94, 0.95))


def hollow(B, C, out):
    F = forest()
    s = Set(B, C, F["build_hollow"], F["Mats"], 10.0, 1.0, (92, 170, 184, 285))
    print("hollow anchor", s.anchor)
    bloom = halo(s.glow())
    door = s.at(0.04, -1.0, 0.55)
    n, frames, memo = 36, [], {}
    for k in range(n):
        t = k / n
        # It draws back into the dark, waits, then comes out to look: quick out, slow to settle.
        peek = round(0.55 - 0.55 * ease(0.04, 0.16, t) + 0.78 * ease(0.42, 0.52, t) - 0.23 * ease(0.6, 0.74, t), 2)
        eyes = 0.0 if k in (9, 10, 24, 25) else 1.0
        if (peek, eyes) not in memo:
            memo[(peek, eyes)] = s.changed(peek=peek, eyes=eyes)
        rays = bloom * (0.35 + 0.35 * math.sin(math.tau * t)) + flies(s, t, 13, 5, s.at(0.1, 0.4, 1.3), 74, 34, (GOLD, TEAL, GOLD))
        frames.append(over(light(np.maximum(rays, 0)), memo[(peek, eyes)]))
    save(frames, "hollow_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        peek = round(0.55 - 0.4 * ease(0.0, 0.14, t) + 1.15 * ease(0.16, 0.3, t) - 0.75 * ease(0.62, 1.0, t), 2)      # back, and out
        layer = s.changed(peek=peek)
        since = (t - 0.2) / 0.8
        rays = bloom * (0.4 + 1.2 * math.exp(-((t - 0.3) / 0.16) ** 2))
        if since > 0:
            for j in range(3):                                               # the howl, going out over the grass
                p = (since - 0.13 * j) / (1 - 0.13 * j)
                if p > 0:
                    rays = rays + tone(ring(s, (door[0], door[1] + 8), 10 + 88 * (1 - (1 - p) ** 1.7), 1.5) * (1 - p) ** 1.5 * 0.55, MOON)
            layer = over(leaves(s, door, since, 24, 7, (0.15, 3.0), (26, 95), (4, 60), 46, 2.6, LEAF), layer)
        frames.append(over(light(rays), layer))
    save(frames, "hollow_ready", out)


def moonwell(B, C, out):
    F = forest()
    s = Set(B, C, F["build_moonwell"], F["Mats"], 10.0, 1.0, (92, 196, 184, 311))
    print("moonwell anchor", s.anchor)
    bloom = halo(s.glow())
    pool, drop = s.at(-0.05, -0.05, 0.32), s.at(0.0, 0.62, 1.26)
    inside = np.hypot((s.X - s.at(0, 0, 0.32)[0]), (s.Y - s.at(0, 0, 0.32)[1]) / SIN) < 41
    clear = np.clip((s.Y - drop[1] - 26) / 8, 0, 1)                          # not over the crescent
    q = np.random.default_rng(12)
    motes = [(q.uniform(), q.uniform(0, math.tau), q.uniform(6, 36), q.uniform(1.5, 2.4), j % 3) for j in range(16)]
    n, frames = 32, []
    for k in range(n):
        t = k / n
        breath = 0.5 + 0.5 * math.sin(math.tau * t)
        rays = bloom * (0.3 + 0.55 * breath)
        for j in range(3):                                                   # rings on the water, each from a drop
            p = (t + j / 3) % 1.0
            rays = rays + tone(ring(s, pool, 3 + 36 * p, 1.3) * inside * clear * (1 - p) * 0.8, (0.85, 1.0, 1.0))
        fall = (t * 3) % 1.0                                                 # the drop that makes it, falling from the moon
        y = drop[1] + 8 + (pool[1] - drop[1] - 8) * fall * fall
        rays = rays + tone(s.spot(drop[0], y, 1.6 + 0.5 * fall, 1.6) * min(fall * 6, 1) + s.spot(*drop, 8) * 0.5 * breath, MOON)
        width = 9 + 0.2 * np.maximum(s.Y - drop[1] + 60, 0)                   # moonlight slanting down on it
        beam = np.exp(-((s.X - drop[0] + 0.12 * (s.Y - pool[1])) / width) ** 2) * np.clip((s.Y - drop[1] + 74) / 50, 0, 1) * np.clip((pool[1] + 26 - s.Y) / 22, 0, 1)
        rays = rays + tone(beam * (0.12 + 0.1 * breath), MOON)
        for ph, a, wide, size, tint in motes:
            p = (t + ph) % 1.0
            x, y = pool[0] + wide * math.cos(a + p * 4), pool[1] + wide * 0.6 * math.sin(a + p * 4) - 92 * p
            rays = rays + tone((s.spot(x, y, size) + 0.25 * s.spot(x, y, size * 3.2)) * math.sin(math.pi * p) ** 0.7, (MOON, TEAL, VIOLET)[tint])
        frames.append(light(rays))
    save(frames, "moonwell_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        up = max(math.sin(min(t / 0.62, 1) * math.pi), 0) ** 0.6 if t > 0.06 else -0.3
        tall = 118 * max(up, 0)
        above = pool[1] - s.Y
        wobble = 2.2 * np.sin(above / 8 + t * 24)
        body = np.exp(-((s.X - pool[0] + wobble) / (5.5 + 9 * np.exp(-np.maximum(above, 0) / 13) + 0.03 * np.maximum(above, 0))) ** 4) * np.clip(above + 5, 0, 1) * np.clip((tall - above) / 12, 0, 1)
        core = np.exp(-((s.X - pool[0] + wobble) / 3.2) ** 2) * np.clip(above + 4, 0, 1) * np.clip((tall - above) / 20, 0, 1)
        water = np.concatenate([np.broadcast_to(np.array((0.4, 0.78, 0.98), np.float32), (s.h, s.w, 3)) * (0.75 + 0.35 * np.sin(above / 6 + t * 30))[..., None], (body * 0.82)[..., None]], -1)
        rays = bloom * (0.4 + 1.2 * max(up, 0)) + tone(core * 0.9, (0.9, 1.0, 1.0)) + tone(s.spot(pool[0], pool[1], 38, 0.7) * 0.5 * max(up, 0), MOON)
        if up < 0:                                                           # it draws in before it goes
            rays = rays + tone(ring(s, pool, 40 * (1 - t / 0.08), 2) * 0.8, MOON)
        since = max((t - 0.12) / 0.88, 0)
        rays = rays + tone(ring(s, (pool[0], pool[1] + 3), 38 + 62 * (1 - (1 - since) ** 2), 1.8) * (1 - since) ** 1.5 * 0.6 * (since > 0), TEAL)
        rays = rays + specks(s, (pool[0], pool[1] - 60), since, 34, 15, (0, math.tau), (10, 62), (0, 55), 120, 2.0, (0.75, 0.95, 1.0))
        frames.append(over(light(rays), water))
    save(frames, "moonwell_ready", out)


def enchanted(B, C, out):
    F = forest()
    s = Set(B, C, F["build_enchanted"], F["Mats"], 10.0, 1.2, (104, 196, 208, 312))
    print("enchanted anchor", s.anchor)
    cy = -0.1
    heart = s.at(0, cy, 1.0)
    ground = s.at(0, cy, 0.1)
    lamps = halo(s.glow())
    lights = [s.at(1.36 * math.cos(k / 20 * math.tau), cy + 1.28 * math.sin(k / 20 * math.tau), 0.16) for k in range(20)]
    q = np.random.default_rng(23)
    falling = [(q.uniform(), q.uniform(-92, 92), q.uniform(0, math.tau), q.uniform(0.8, 1.2), j % 3) for j in range(13)]

    def petals(t):
        """A leaf or two always coming down off the birches."""
        layer = np.zeros((s.h, s.w, 4), np.float32)
        for ph, x, sway, size, kind in falling:
            p = (t + ph) % 1.0
            px, py = s.anchor[0] + x + 9 * math.sin(sway + p * 6.3), s.at(0, 0, 0)[1] - 105 + 150 * p + 18 * math.sin(sway)
            thin, turn = 0.3 + 0.7 * abs(math.sin(sway + p * 12)), sway + 1.3 * math.sin(p * 6.3)
            c, d = math.cos(turn), math.sin(turn)
            u, w = (s.X - px) * c + (s.Y - py) * d, (-(s.X - px) * d + (s.Y - py) * c) / thin
            a = np.clip((1 - (u / (3.4 * size)) ** 2 - (w / (2.1 * size)) ** 2) * 2.5, 0, 1) * min(p * 8, 1) * min((1 - p) * 6, 1)
            layer = over(np.concatenate([np.broadcast_to(np.array(LEAF[kind], np.float32), (s.h, s.w, 3)), a[..., None]], -1), layer)
        return layer

    n, frames, memo = 36, [], {}
    for k in range(n):
        t = k / n
        # The bud stirring: two slow breaths, the second deeper, never quite opening.
        o = round(0.13 * math.sin(math.pi * min(t / 0.42, 1)) ** 2 + 0.26 * math.sin(math.pi * min(max((t - 0.42) / 0.58, 0), 1)) ** 2, 2)
        if o not in memo:
            memo[o] = s.changed(open_=o)
        rays = lamps * (0.3 + 0.25 * math.sin(math.tau * t) ** 2) + tone(s.spot(*heart, 24, 0.9) * (0.1 + 1.5 * o), (1.0, 0.78, 0.5))
        for i, (x, y) in enumerate(lights):                                  # two lights chasing round the ring
            d = min(((i / 20 - t - j / 2) % 1.0) for j in range(2))
            glow = math.exp(-((0.5 - d) if d > 0.35 else d) * 15)
            rays = rays + tone((s.spot(x, y, 2.4) + 0.32 * s.spot(x, y, 7)) * glow, ((1.0, 0.82, 0.5), (1.0, 0.66, 0.8))[i % 2])
        rays = rays + flies(s, t, 9, 9, (ground[0], ground[1] - 26), 66, 34, (GOLD, (1.0, 0.7, 0.82), GOLD))
        frames.append(over(petals(t), over(light(np.maximum(rays, 0)), memo[o])))
    save(frames, "enchanted_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        # It shuts tight, bursts open past wide, settles, and folds itself up again.
        o = round(1.12 * ease(0.1, 0.26, t) - 0.14 * ease(0.26, 0.36, t) - 0.98 * ease(0.6, 1.0, t), 2)
        layer = s.changed(open_=max(o, 0.0))
        flare = math.exp(-((t - 0.25) / 0.13) ** 2) + 0.45 * max(o, 0)
        rays = lamps * (0.4 + 0.6 * flare) + tone(s.spot(heart[0], heart[1], 26 + 12 * flare, 0.9) * 0.6 * flare, (1.0, 0.8, 0.45)) + tone(s.spot(*heart, 62, 0.8) * 0.26 * flare, (1.0, 0.62, 0.74))
        since = max((t - 0.18) / 0.82, 0)
        if since > 0:
            rays = rays + tone(ring(s, ground, 14 + 76 * (1 - (1 - since) ** 2), 1.8) * (1 - since) ** 1.5 * 0.6, (1.0, 0.72, 0.8))
            rays = rays + specks(s, heart, since, 22, 31, (0, math.tau), (14, 60), (20, 70), 70, 1.7, (1.0, 0.84, 0.5))
            layer = over(leaves(s, heart, since, 40, 17, (0.0, math.tau), (28, 98), (6, 58), 62, 2.2, BLOSSOM), layer)
        frames.append(over(light(rays), layer))
    save(frames, "enchanted_ready", out)


def ancient(B, C, out):
    F = forest()
    s = Set(B, C, F["build_ancient"], F["Mats"], 16.0, 2.4, (150, 330, 300, 475))
    print("ancient anchor", s.anchor)
    bloom = halo(s.glow())
    fy = 0.9 - 1.55 - 0.1
    eyes = [s.at(0.44 * e, fy - 0.36, 2.17) for e in (-1, 1)]
    foot, crown = s.at(0, 0.9, 0)[1], s.at(0, 1.0, 7.0)[1]
    lum = np.clip(s.plain[..., :3].max(-1), 0, 1) * s.plain[..., 3]
    alone, _ = s.stage.shoot(s.model()[0].shapes, [], [0, 0, 1, 1])
    tree = np.clip(blur(s.cut(alone)[..., 3], 1.0), 0, 1) * np.clip((s.at(0, -1.2, 0)[1] - s.Y) / 24, 0, 1)      # it, not the ground
    q = np.random.default_rng(18)
    drift = [(q.uniform(), q.uniform(-95, 95), q.uniform(0, math.tau), q.uniform(0.8, 1.2), j % 4) for j in range(11)]
    n, frames, memo = 40, [], {}
    for k in range(n):
        t = k / n
        # Dozing: the lids sink, start open, and sink again.
        wake = round(0.35 - 0.35 * ease(0.1, 0.4, t) + 0.6 * ease(0.52, 0.6, t) - 0.25 * ease(0.72, 0.98, t), 2)
        if wake not in memo:
            memo[wake] = s.changed(wake=wake)
        wave = 0.5 + 0.5 * np.sin(math.tau * (t + (s.Y - foot) / 230.0))
        rays = bloom * (0.3 + 0.7 * wave ** 1.5)[..., None] + tone(tree * wave ** 5 * lum * 0.16, TEAL)
        for x, y in eyes:
            rays = rays + tone(s.spot(x, y, 15, 0.7) * 0.5 * wake, TEAL)
        layer = memo[wake]
        for ph, x, sway, size, kind in drift:                                # a leaf or two always coming down
            p = (t + ph) % 1.0
            px, py = s.anchor[0] + x + 10 * math.sin(sway + p * 7), crown + 130 + 205 * p
            thin, turn = 0.35 + 0.65 * abs(math.sin(sway + p * 11)), sway + 1.2 * math.sin(p * 7)
            c, d = math.cos(turn), math.sin(turn)
            u, w = (s.X - px) * c + (s.Y - py) * d, (-(s.X - px) * d + (s.Y - py) * c) / thin
            m = np.clip((1 - (u / (5.4 * size)) ** 2 - (w / (2.9 * size)) ** 2) * 3, 0, 1) * min(p * 8, 1) * min((1 - p) * 6, 1)
            layer = over(np.concatenate([np.broadcast_to(np.array(LEAF[kind], np.float32), (s.h, s.w, 3)), m[..., None]], -1), layer)
        frames.append(over(light(rays), layer))
    save(frames, "ancient_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        wake = round(min(0.35 - 0.35 * ease(0, 0.12, t) + 1.15 * ease(0.14, 0.26, t) - 0.8 * ease(0.66, 1.0, t), 1.2), 2)
        fade = 1 - ease(0.5, 1.0, t)
        front = foot + (crown - 20 - foot) * min(max(t - 0.12, 0) / 0.42, 1)
        band = np.exp(-np.maximum(front - s.Y, 0) ** 2 / 110.0) * np.exp(-np.maximum(s.Y - front, 0) / 60.0)
        rays = bloom * (0.4 + 1.3 * band * fade)[..., None] + tone(tree * band * (0.15 + 0.85 * lum) * 0.8 * fade * (t > 0.1), (0.66, 1.0, 0.84))
        for x, y in eyes:
            rays = rays + tone((s.spot(x, y, 24, 0.7) * 0.8 + np.exp(-((s.Y - y) / 1.7) ** 2) * np.exp(-np.abs(s.X - x) / 22) * 0.6) * max(wake - 0.35, 0) * fade, TEAL)
        layer = s.changed(wake=wake)
        since = max((t - 0.3) / 0.7, 0)
        if since > 0:
            layer = over(leaves(s, (s.anchor[0], crown + 92), since, 44, 21, (0, math.tau), (60, 150), (-10, 50), 120, 3.0, LEAF), layer)
        frames.append(over(light(rays), layer))
    save(frames, "ancient_ready", out)


# --- The Horde ----------------------------------------------------------------------------------

def horde():
    argv, sys.argv = sys.argv, ["abyssal_buildings.py", "--", "nothing"]
    A = runpy.run_path(os.path.join(R.UNITS, "abyssal_buildings.py"), run_name="horde")
    sys.argv = argv
    return A


def specks(s, at, t, count, seed, arc, speed, lift, fall, size, rgb, tails=3, life=1.0):
    """Things thrown out of a point: t 0..1 through their flight. Light, to be added."""
    q = np.random.default_rng(seed)
    out = np.zeros((s.h, s.w, 3), np.float32)
    if 0 <= t < life:
        for _ in range(count):
            a, v, up = q.uniform(*arc), q.uniform(*speed), q.uniform(*lift)
            for k in range(tails):
                p = max(t - 0.025 * k, 0)
                out += tone(s.spot(at[0] + math.cos(a) * v * p, at[1] + math.sin(a) * v * 0.6 * p - up * p + fall * p * p, size * (1 - 0.18 * k)) * (1 - t / life) ** 0.7 * (1 - 0.25 * k), rgb)
    return out


def clods(s, at, t, count, seed, arc, speed, lift, fall, size, rgb):
    """The same, but solid: dirt, not light."""
    q = np.random.default_rng(seed)
    out = np.zeros((s.h, s.w, 4), np.float32)
    for _ in range(count):
        a, v, up, r = q.uniform(*arc), q.uniform(*speed), q.uniform(*lift), size * q.uniform(0.6, 1.3)
        x, y = at[0] + math.cos(a) * v * t, at[1] + math.sin(a) * v * 0.6 * t - up * t + fall * t * t
        d = np.hypot(s.X - x, s.Y - y)
        m = np.clip(r - d + 0.5, 0, 1) * min((1 - t) * 4, 1)
        lit = 0.75 + 0.45 * np.clip((y - s.Y) / r, -1, 1)
        out = over(np.concatenate([np.array(rgb) * lit[..., None], m[..., None]], -1), out)
    return out


def puff(s, at, t, count, seed, reach, size, rgb, strong=0.45):
    """Dust or smoke rolling outward."""
    q = np.random.default_rng(seed)
    a = np.zeros((s.h, s.w), np.float32)
    if 0 <= t <= 1:
        for _ in range(count):
            w, v = q.uniform(0, math.tau), q.uniform(0.4, 1.0)
            go = reach * v * (1 - (1 - t) ** 2)
            a = 1 - (1 - a) * (1 - strong * (1 - t) ** 1.3 * s.spot(at[0] + math.cos(w) * go, at[1] + math.sin(w) * go * 0.55 - 6 * t, size * (0.6 + 0.9 * t), 0.8))
    return np.concatenate([np.full((s.h, s.w, 3), rgb), a[..., None]], -1)


def column(s, stacks, t, height, strong=0.4, grey=0.2):
    """Smoke going up from chimneys, round the loop."""
    a = np.zeros((s.h, s.w), np.float32)
    for i, (x, y) in enumerate(stacks):
        for j in range(8):
            p = (t + j / 8 + 0.3 * i) % 1.0
            a = 1 - (1 - a) * (1 - strong * math.sin(min(p * 1.12 + 0.08, 1) * math.pi) ** 0.8 * s.spot(x + 12 * p + 3.5 * math.sin(math.tau * (p * 1.3 + 0.37 * j)), y - height * p, 5 + 12 * p, 0.85))
    return np.concatenate([np.full((s.h, s.w, 3), grey), a[..., None]], -1)


def pop(t):
    """Up out of a hole with a start: past where it means to be, back, a long look, and gone."""
    if t < 0.0 or t > 1.0:
        return 0.0
    if t < 0.1:
        return 1.14 * (t / 0.1) ** 0.6
    if t < 0.2:
        return 1.14 - 0.14 * math.sin((t - 0.1) / 0.1 * math.pi / 2)
    if t < 0.84:
        return 1.0 + 0.04 * math.sin((t - 0.2) * 30)
    if t < 0.9:
        return 1.0 + 0.07 * (t - 0.84) / 0.06                                   # a stretch before it ducks
    return max(1.07 * (1 - (t - 0.9) / 0.1), 0.0)


def warren(B, C, out):
    A = horde()
    s = Set(B, C, A["build_warren"], A["Mats"], 10.0, 1.0, (92, 118, 184, 232))
    print("warren anchor", s.anchor)
    starts = [0.0, 0.42, 0.68, 0.2, 0.83]
    last = [0.46, 0.4, 0.5, 0.34, 0.36]
    n, frames, memo = 36, [], {}
    for k in range(n):
        t = k / n
        up = [round(pop(((t - a) % 1.0) / d), 2) for a, d in zip(starts, last)]
        key = tuple(up)
        if key not in memo:
            memo[key] = s.changed(peek=up, eyes=1.0 if k % 18 not in (7, 8) else 0.0)
        crumbs = np.zeros((s.h, s.w, 4), np.float32)
        for i, (x, z, _r) in enumerate(A["BURROWS"]):
            q = ((t - starts[i]) % 1.0) / 0.2
            if q < 1:
                crumbs = over(clods(s, s.at(x, -1.0 + 0.75 * z, z), q, 5, 50 + i, (0.2, 2.9), (8, 22), (4, 16), 26, 1.9, (0.2, 0.15, 0.1)), crumbs)
        frames.append(over(crumbs, memo[key]))
    save(frames, "warren_work", out)
    door = s.at(0, -1.45, 0.1)
    frames = []
    for k in range(20):
        t = k / 19
        out_ = [round(max(0.0, min(1.0, 1.15 - abs(t - 0.28 - 0.05 * i) * 4.2)), 1) for i in range(5)]
        layer = s.changed(peek=out_, eyes=1.0 if t < 0.5 else 0.0)
        layer = over(puff(s, door, t, 16, 3, 46, 13, (0.3, 0.24, 0.17), 0.5), layer)
        frames.append(over(clods(s, door, t, 26, 4, (0.1, 3.0), (20, 68), (25, 80), 105, 3.4, (0.22, 0.16, 0.1)), layer))
    save(frames, "warren_ready", out)


def nest(B, C, out):
    A = horde()
    s = Set(B, C, A["build_nest"], A["Mats"], 10.0, 1.0, (92, 146, 184, 262))
    print("nest anchor", s.anchor)
    shine = s.glow()
    bloom = blur(shine, 4.0) * 1.0 + blur(shine, 11.0) * 1.5
    x, y, z = A["BROOD_EGG"]
    egg = s.at(x, y, z)
    n, frames = 28, []
    for k in range(n):
        t = k / n
        beat = math.exp(-((t - 0.16) / 0.055) ** 2) + 0.62 * math.exp(-((t - 0.36) / 0.065) ** 2)       # lub, dub
        layer = s.changed(swell=round(beat, 2), crawl=[(j + t) / 5 for j in range(5)])
        rays = bloom * (0.28 + 0.8 * beat) + tone(s.spot(*egg, 22, 0.95) * 0.34 * beat, (0.78, 1.0, 0.36))
        frames.append(over(layer, light(rays)) if beat < 0.02 else over(light(rays * 0.8), over(layer, light(rays))))
    save(frames, "nest_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        grow = 2.6 * (t / 0.22) ** 2 if t < 0.22 else max(2.6 * (1 - (t - 0.22) / 0.07), -1.2) if t < 0.36 else -1.2 * (1 - (t - 0.36) / 0.64) ** 2
        layer = s.changed(swell=round(grow, 1))                                                       # it strains, bursts and hangs slack
        since = (t - 0.22) / 0.78
        rays = tone(s.spot(*egg, 24 + 30 * t, 0.9) * (0.9 * (t / 0.22) if t < 0.22 else 0.9 * (1 - since) ** 2), (0.8, 1.0, 0.4))
        if since > 0:
            ring = 12 + 74 * (1 - (1 - since) ** 2)
            d = np.hypot(s.X - egg[0], (s.Y - egg[1] - 6) / SIN)
            rays = rays + tone(np.exp(-((d - ring) / (5 * (1 - since) + 1.5)) ** 2) * (1 - since) ** 1.3 * 0.7, (0.7, 1.0, 0.3))
            layer = over(clods(s, egg, since, 30, 6, (0, math.tau), (18, 72), (30, 95), 125, 2.9, (0.5, 0.78, 0.13)), layer)
        frames.append(over(light(rays), layer))
    save(frames, "nest_ready", out)


def altar(B, C, out):
    A = horde()
    s = Set(B, C, A["build_altar"], A["Mats"], 10.0, 1.2, (92, 150, 184, 262))
    print("altar anchor", s.anchor)
    shine = s.glow()
    bloom = blur(shine, 3.0) * 1.0 + blur(shine, 9.0) * 1.5
    basin, sigil, ground = s.at(0, 0.2, 1.4), s.at(0, 1.15, 2.35), s.at(0, 0.2, 0.05)
    red = (1.0, 0.1, 0.06)
    r = np.random.default_rng(15)
    drops = [(r.uniform(), r.uniform(-1, 1), r.uniform(0, math.tau), r.uniform(1.7, 2.8)) for _ in range(20)]
    spin = np.arctan2((s.Y - ground[1]) / SIN, s.X - ground[0])
    dist = np.hypot(s.X - ground[0], (s.Y - ground[1]) / SIN) / 40.0
    alone, _ = s.stage.shoot(s.model()[0].shapes, [], [0, 0, 1, 1])
    bare = 1 - np.clip(blur(s.cut(alone)[..., 3], 0.8), 0, 1)                                          # the ground round the steps
    n, frames, memo = 30, [], {}
    for k in range(n):
        t = k / n
        heave = round(0.5 + 0.5 * math.sin(math.tau * t), 1)
        if heave not in memo:
            memo[heave] = s.changed(blood=heave)
        rays = bloom * (0.45 + 0.5 * (0.5 + 0.5 * math.sin(math.tau * t - 0.8)))
        runes = np.exp(-((dist - 2.02) / 0.05) ** 2) + np.exp(-((dist - 2.0) / 0.13) ** 2) * (np.cos(spin * 9 + math.tau * t) > 0.55)
        rays = rays + tone(runes * bare * 0.75, (1.0, 0.3, 0.08))
        for ph, side, sway, size in drops:
            p = (t + ph) % 1.0
            x = basin[0] + side * 17 * (1 - p) ** 0.7 + 5 * math.sin(sway + p * 8) * (1 - p)
            y = basin[1] + (sigil[1] - basin[1]) * p ** 1.4                                         # slow off the blood, quick into the sigil
            for tail in range(3):
                rays = rays + tone(s.spot(x, y + 2.4 * tail * (0.4 + p), size * (1 - 0.25 * tail)) * min(p * 8, 1) * min((1 - p) * 8, 1) * (1 - 0.3 * tail), red)
        frames.append(over(light(rays), memo[heave]))
    save(frames, "altar_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        draw = min(t / 0.2, 1.0)                                                                     # everything goes down into the basin...
        blast = max((t - 0.2) / 0.8, 0.0)                                                           # ...and comes back up
        rays = bloom * (0.6 + 1.2 * draw) * (1 - blast)
        if blast == 0:
            rays = rays + tone(np.exp(-((dist - 2.0 * (1 - draw) - 0.35) / 0.14) ** 2) * 0.8 * draw, red) + tone(s.spot(*basin, 16) * draw, (1.0, 0.25, 0.1))
        else:
            wide = (15 + 5 * math.sin(blast * 9)) * (1 - blast) ** 0.6 + 1
            top = basin[1] - 150 * (1 - (1 - min(blast / 0.35, 1)) ** 2)
            beam = np.exp(-((s.X - basin[0]) / wide) ** 2) * np.clip((s.Y - top) / 30, 0, 1) * np.clip((basin[1] + 8 - s.Y) / 6, 0, 1)
            core = np.exp(-((s.X - basin[0]) / (wide * 0.42)) ** 2) * np.clip((s.Y - top) / 30, 0, 1) * np.clip((basin[1] + 5 - s.Y) / 6, 0, 1)
            rays = rays + tone(beam * 0.95 * (1 - blast) ** 0.5, red) + tone(core * (1 - blast) ** 0.8, (1.0, 0.72, 0.5))
            ring = 0.5 + 1.75 * (1 - (1 - blast) ** 2)
            rays = rays + tone(np.exp(-((dist - ring) / 0.12) ** 2) * (1 - blast) ** 1.2 * 0.9, (1.0, 0.24, 0.08)) + tone(s.spot(*sigil, 26) * (1 - blast) ** 1.5 * 0.8, (1.0, 0.5, 0.15))
            rays = rays + specks(s, basin, blast, 24, 9, (0, math.tau), (16, 62), (35, 105), 120, 2.3, red)
        frames.append(over(light(rays), s.changed(blood=round(draw * (1 - blast), 1))))
    save(frames, "altar_ready", out)


def works(B, C, out):
    A = horde()
    s = Set(B, C, A["build_works"], A["Mats"], 16.0, 2.0, (140, 214, 280, 376))
    print("works anchor", s.anchor)
    shine = s.glow()
    bloom = blur(shine, 3.0) * 0.9 + blur(shine, 10.0) * 1.5
    r = np.random.default_rng(6)
    wild = blur(r.uniform(-1, 1, (s.h, s.w)), 10.0)
    wild = wild / np.abs(wild).max() * math.tau * 2
    cy = 0.85
    block, mouth = s.at(1.05, cy - 2.6, 0.42), s.at(-0.3, cy - 1.4, 0.5)
    stacks = [s.at(1.35, cy + 1.05, 4.7), s.at(-1.95, cy + 1.15, 3.8)]

    def ram(t):
        """Down: a bounce, then hauled up link by link, a hang at the top, and let go."""
        if t < 0.08:
            return 0.0
        if t < 0.17:
            return 0.07 * math.sin((t - 0.08) / 0.09 * math.pi)
        if t < 0.74:
            q = (t - 0.17) / 0.57 * 6
            return (int(q) + min((q % 1.0) / 0.55, 1.0) ** 0.7) / 6
        if t < 0.88:
            return 1.0 + 0.03 * math.sin((t - 0.74) / 0.14 * math.pi)
        return 1.0 - ((t - 0.88) / 0.12) ** 2

    n, frames, memo = 30, [], {}
    for k in range(n):
        t = k / n
        up = round(ram(t), 2)
        if up not in memo:
            memo[up] = s.changed(hammer=up)
        flick = 0.5 + 0.2 * np.sin(math.tau * 2 * t + wild) + 0.14 * np.sin(math.tau * 5 * t + wild * 1.6)
        hit = math.exp(-t * 15)
        rays = bloom * flick[..., None] + tone(s.spot(*block, 46, 0.7) * 0.5 * hit, (1.0, 0.62, 0.2))
        sparks = specks(s, block, t / 0.5, 26, 7, (-0.4, 3.5), (30, 92), (22, 78), 100, 2.1, (1.0, 0.72, 0.28)) + tone(s.spot(*block, 11, 0.7) * hit, (1.0, 0.9, 0.6))
        layer = over(puff(s, block, t / 0.45, 10, 5, 40, 10, (0.24, 0.2, 0.18), 0.4) if t < 0.45 else np.zeros((s.h, s.w, 4)), over(memo[up], light(rays)))
        frames.append(over(column(s, stacks, t, 66), over(light(sparks), layer)))
    save(frames, "works_work", out)
    frames = []
    for k in range(20):
        t = k / 19
        roar = math.sin(min(t / 0.55, 1) * math.pi) ** 0.7                                          # the furnace blows out over the yard
        down = np.maximum(s.Y - mouth[1], 0)
        jet = np.exp(-((s.X - mouth[0] + 5 * np.sin(down / 9 - t * 26)) / (9 + 0.42 * down)) ** 2) * np.clip(down / 5, 0, 1) * np.exp(-(down / (18 + 66 * roar)) ** 3)
        rays = tone(jet * roar, (1.0, 0.4, 0.07)) + tone(np.clip(jet - 0.35, 0, 1) * 1.5 * roar, (1.0, 0.85, 0.45)) + bloom * (0.4 + 1.3 * roar) * (1 - t)
        rays = rays + tone(s.spot(*mouth, 60, 0.7) * 0.4 * roar, (1.0, 0.45, 0.12)) + specks(s, mouth, t, 30, 8, (0.2, 2.9), (30, 130), (20, 90), 120, 2.2, (1.0, 0.66, 0.24))
        steam = puff(s, (mouth[0], mouth[1] + 50), (t - 0.25) / 0.75, 14, 9, 70, 18, (0.55, 0.52, 0.5), 0.4)
        frames.append(over(steam, light(rays)))
    save(frames, "works_ready", out)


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
    for name, make in (("warren", warren), ("nest", nest), ("altar", altar), ("works", works),
                       ("hollow", hollow), ("moonwell", moonwell), ("enchanted", enchanted), ("ancient", ancient),
                       ("barracks", barracks), ("tower", tower), ("armory", armory), ("bestiary", bestiary), ("reliquary", reliquary)):
        if not args or name in args:
            make(B, C, out)
    print("DONE")
