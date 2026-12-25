"""Gorewheel: what the Blasted Works does with its spare iron. A roller as wide as a cart, hooped, spiked in
crooked rows and burning inside, so that light shows through the slits as it turns; a horned skull bolted out
in front to run into things; a boiler behind with two pipes. And on top, because somebody has to steer, a
goblin in goggles, running for his life in the wrong direction.

Renders the standing sprite plus three animations:
  gorewheel_walk    8 frames: 144 degrees of roll (it has five spikes to a row, so it comes round to itself)
  gorewheel_attack  9 frames: it rolls back, burners opening (1, 2), lurches (3) and rams (4), and grinds there
                    (5, 6) before it settles (7, 8)
  gorewheel_death   12 frames: the boiler goes, the goblin goes further, and it's scrap

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/gorewheel.py -- --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import abyssal as A  # noqa: E402

C.reset_scene()
m = A.Mats()
V = Vector
drum = C.material("drum_iron", (0.075, 0.066, 0.064), metal=0.7, rough=0.55)
hoop = C.material("drum_hoop", (0.24, 0.1, 0.045), metal=0.6, rough=0.65)
spike = C.material("drum_spike", (0.42, 0.4, 0.38), metal=0.85, rough=0.35)
bone = C.material("ram_skull", (0.66, 0.57, 0.4), rough=0.6)
hollow = C.material("ram_hollow", (0.012, 0.006, 0.006), rough=1.0)
skin = C.material("driver_skin", (0.26, 0.36, 0.1), rough=0.65)
skin_dark = C.material("driver_skin_dark", (0.12, 0.17, 0.045), rough=0.75)
brass = C.material("goggle_brass", (0.6, 0.36, 0.1), metal=0.8, rough=0.35)
lens = C.material("goggle_lens", (1.0, 0.75, 0.2), rough=0.2, emit=1.2)
core = C.material("burner_core", (1.0, 0.8, 0.35), rough=0.3, emit=1.7)
b = C.Builder("gorewheel")
R, WIDE, AXLE = 0.36, 0.44, 0.47


def flame(at, way, size, inner=True):
    at, way = V(at), V(way).normalized()
    if size < 0.02:
        return
    bend = V((0, 0, 0.35 * size))
    P.strand(b, m.fire, [at, at + way * size * 0.8 + bend * 0.2, at + way * size * 2.1 + bend], [size * 0.42, size * 0.55])
    P.strand(b, m.fire_dim, [at + V((0, 0.3 * size, 0)), at + V((0, 0.4 * size, 0)) + way * size * 0.7, at + way * size * 1.5 + V((0, 0.35 * size, 0.2 * size))], [size * 0.25, size * 0.3])
    if inner:
        P.strand(b, core, [at + V((0, 0, 0.12 * size)), at + way * size * 0.6 + V((0, 0, 0.2 * size)), at + way * size * 1.2 + bend * 0.7], [size * 0.28, size * 0.33])


def wheel(t, roll, heat, scale=1.0):
    """The drum, turned by roll; t places a point of the machine."""
    b.rod(drum, t(0, -WIDE, 0), t(0, WIDE, 0), R, verts=24)
    for y in (-WIDE + 0.03, -0.15, 0.15, WIDE - 0.03):
        pts = [t(math.sin(a) * (R + 0.012), y, math.cos(a) * (R + 0.012)) for a in [k / 20 * math.tau for k in range(21)]]
        P.strand(b, hoop, pts, [0.036] * 21, tip=False)
    for row, y in enumerate((-0.29, 0.0, 0.29)):
        for k in range(5):                                                   # slits, with the fire showing through
            a = roll + (k + 0.5) * math.tau / 5 + row * 0.42
            q = [t(math.sin(a + d) * (R + 0.004), y + e, math.cos(a + d) * (R + 0.004)) for d, e in ((0.0, -0.085), (0.0, 0.085))]
            P.strand(b, m.fire if heat < 1.4 else core, q, [0.03 * min(heat, 1.3)] * 2, tip=False)
        for k in range(5):
            a = roll + k * math.tau / 5 + row * 0.42
            for e in (-0.075, 0.075):
                w = a + (0.12 if e > 0 else 0.0)
                P.strand(b, spike, [t(math.sin(w) * (R - 0.02), y + e, math.cos(w) * (R - 0.02)), t(math.sin(w + 0.03) * (R + 0.07), y + e, math.cos(w + 0.03) * (R + 0.07)),
                                    t(math.sin(w + 0.2) * (R + 0.17), y + e, math.cos(w + 0.2) * (R + 0.17))], [0.05, 0.036])


def driver(at, face, run, crouch=0.0, arms=0.0, flat=0.0):
    """The goblin: at his feet; face, which way he looks (radians); run, his stride 0..1 (or None); arms: 0 out for
    balance, 1 thrown up; flat tips him over backwards."""
    at = V(at)
    cf, sf, ct, st = math.cos(face), math.sin(face), math.cos(flat), math.sin(flat)

    def g(x, y, z):
        x, z = x * ct - z * st, x * st + z * ct
        return at + V((x * cf - y * sf, x * sf + y * cf, z))
    low = 0.07 * crouch
    for s in (-1, 1):
        w = math.tau * (run or 0.0) + (math.pi if s > 0 else 0.0)
        fx, fz = (0.13 * math.sin(w), 0.09 * max(math.cos(w), 0.0)) if run is not None else (0.03 * s, 0.0)
        hip, foot = V((0.0, 0.05 * s, 0.21 - low)), V((fx, 0.07 * s, fz + 0.02))
        knee = P.ik(hip, foot, 0.12, 0.12, (1.0, 0.3 * s, 0.0))
        P.strand(b, skin, [g(*hip), g(*knee), g(*foot)], [0.04, 0.032, 0.026], tip=False)
        P.strand(b, m.leather, [g(foot.x - 0.02, foot.y, foot.z), g(foot.x + 0.075, foot.y * 1.1, foot.z - 0.005)], [0.035, 0.028], tip=False)
    b.blob(m.team, g(0.0, 0, 0.27 - low), (0.082, 0.09, 0.09))                 # his jerkin
    P.strand(b, m.leather, [g(0.08 * math.cos(a), 0.09 * math.sin(a), 0.215 - low) for a in [k / 8 * math.tau for k in range(9)]], [0.022] * 9, tip=False)
    for k in range(3):                                                        # a scarf, going out behind
        w = 0.5 + k * 0.5 + math.tau * (run or 0.0)
        P.strand(b, m.team, [g(-0.03, 0.02 * (k - 1), 0.36 - low), g(-0.15, 0.03 * (k - 1), 0.36 - low + 0.015 * math.sin(w)), g(-0.29, 0.05 * (k - 1), 0.33 - low + 0.04 * math.sin(w + 1))], [0.034, 0.03])
    h = lambda x, y, z: g(0.04 + x, y, 0.45 - low + z)
    b.blob(skin, h(0, 0, 0), (0.115, 0.11, 0.1))
    P.strand(b, skin, [h(0.08, 0, 0.0), h(0.15, 0, -0.02), h(0.2, 0, -0.055)], [0.034, 0.026], tip=True)
    b.blob(hollow, h(0.095, 0, -0.055), (0.026, 0.055, 0.016 + 0.018 * arms))
    for s in (-1, 1):
        b.blob(brass, h(0.085, 0.052 * s, 0.03), (0.036, 0.046, 0.044))
        b.blob(lens, h(0.112, 0.053 * s, 0.03), (0.017, 0.032, 0.03))
        P.strand(b, skin, [h(-0.01, 0.09 * s, 0.0), h(-0.05, 0.19 * s, 0.03), h(-0.1, 0.28 * s, 0.05)], [0.045, 0.036])
        P.strand(b, m.leather, [h(0.06, 0.09 * s, 0.035), h(-0.04, 0.11 * s, 0.045), h(-0.1, 0.04 * s, 0.05)], [0.016] * 3, tip=False)
        sh = V((0.0, 0.085 * s, 0.33 - low))
        wave = 0.05 * math.sin(math.tau * (run or 0.0) + s)
        hand = V((0.1, 0.2 * s, 0.3 - low + wave)).lerp(V((0.02, 0.15 * s, 0.56)), arms)
        el = P.ik(sh, hand, 0.11, 0.11, (-0.4, s, -0.3))
        P.strand(b, skin, [g(*sh), g(*el), g(*hand)], [0.03, 0.024, 0.022], tip=False)
        b.blob(skin_dark, g(*hand), (0.03, 0.03, 0.028))


def build(roll=0.0, dx=0.0, dz=0.0, pitch=0.0, heat=1.0, run=None, crouch=0.0, arms=0.0, shake=0.0, up=0.0):
    """The whole machine, shifted by dx, dz and tipped nose-up by pitch."""
    with b.rebuild("all"):
        c, s = math.cos(pitch), math.sin(pitch)

        def t(x, y, z):
            return V((x * c - z * s + dx, y, x * s + z * c + AXLE + dz))
        wheel(t, roll, heat)
        for q in (-1, 1):                                                     # the ends: shields in the team colour, a boss in the middle
            y = (WIDE + 0.03) * q
            b.rod(m.team, t(0, WIDE * q, 0), t(0, y + 0.02 * q, 0), 0.27, verts=20)
            P.strand(b, hoop, [t(math.sin(a) * 0.27, y + 0.02 * q, math.cos(a) * 0.27) for a in [k / 16 * math.tau for k in range(17)]], [0.028] * 17, tip=False)
            for k in range(5):                                                # (its bolts turn with it)
                a = roll + k * math.tau / 5
                b.blob(spike, t(math.sin(a) * 0.17, y + 0.035 * q, math.cos(a) * 0.17), (0.03, 0.022, 0.03))
            b.cone(spike, t(0, y, 0), t(0, y + 0.17 * q, 0), 0.075, verts=8)
            # The frame: an iron beam each side, from the boiler to the ram.
            by = (WIDE + 0.1) * q
            P.strand(b, drum, [t(-0.56, 0.28 * q, 0.06), t(-0.4, by, 0.03), t(0.0, by, 0.0), t(0.4, by * 0.95, -0.03), t(0.58, 0.13 * q, 0.0)], [0.045, 0.045, 0.05, 0.045, 0.045], tip=False)
        # The ram: a horned skull, jaws open.
        for a_, r_ in (((0.55, 0, 0.03), (0.14, 0.15, 0.12)),):
            b.blob(bone, t(*a_), r_)
        P.strand(b, bone, [t(0.6, 0, 0.02), t(0.72, 0, -0.04), t(0.83, 0, -0.1)], [0.11, 0.085, 0.055], tip=False)
        P.strand(b, bone, [t(0.62, 0.1, 0.09), t(0.69, 0, 0.08), t(0.62, -0.1, 0.09)], [0.035, 0.045, 0.035], tip=False)
        P.strand(b, bone, [t(0.58, 0, -0.11), t(0.74, 0, -0.18 - 0.03 * heat)], [0.07, 0.045], tip=False)
        b.blob(m.fire_dim, t(0.68, 0, -0.105), (0.075, 0.05, 0.03))
        for q in (-1, 1):
            b.blob(hollow, t(0.66, 0.085 * q, 0.035), (0.042, 0.035, 0.036))
            b.blob(m.fire, t(0.675, 0.1 * q, 0.035), (0.022, 0.018, 0.02))
            P.strand(b, hoop, [t(0.55, 0.11 * q, 0.08), t(0.55, 0.25 * q, 0.14), t(0.66, 0.36 * q, 0.13), t(0.83, 0.37 * q, 0.06)], [0.06, 0.054, 0.042])
            for k in range(3):
                b.cone(m.tooth, t(0.82 - 0.055 * k, (0.035 + 0.02 * k) * q, -0.13 + 0.025 * k), t(0.83 - 0.055 * k, (0.035 + 0.02 * k) * q, -0.2 + 0.025 * k), 0.014, verts=5)
        # The boiler, and its pipes.
        b.rod(hoop, t(-0.6, -0.25, 0.06), t(-0.6, 0.25, 0.06), 0.13, verts=16)
        for y in (-0.24, 0.0, 0.24):
            P.strand(b, drum, [t(-0.6 + math.sin(a) * 0.135, y, 0.06 + math.cos(a) * 0.135) for a in [k / 14 * math.tau for k in range(15)]], [0.02] * 15, tip=False)
        for q in (-1, 1):
            P.strand(b, drum, [t(-0.62, 0.14 * q, 0.16), t(-0.7, 0.16 * q, 0.27), t(-0.8, 0.18 * q, 0.31)], [0.05, 0.05, 0.058], tip=False)
            flame(t(-0.81, 0.18 * q, 0.31), V((-1.0, 0.1 * q, 0.25)), 0.11 * heat * (1.0 + 0.15 * math.sin(shake + q)))
        b.rod(drum, t(-0.6, 0.0, 0.18), t(-0.68, 0.0, 0.66), 0.018, verts=6)   # a rag on a pole
        for k in range(4):
            z = 0.63 - 0.055 * k
            wv = 0.04 * math.sin(shake + k)
            P.strand(b, m.team, [t(-0.675, 0, z), t(-0.8, wv, z + 0.01), t(-0.94 + 0.04 * (k % 2), -wv, z - 0.02)], [0.034, 0.034, 0.02])
        driver(t(0.0, 0.0, R + 0.02 + up), 0.0, run, crouch, arms)


def stand_pose():
    build(roll=0.2, run=None, arms=0.0)


def walk_pose(t):
    a = t * math.tau
    build(roll=0.2 + t * math.tau * 2 / 5, dz=0.012 * abs(math.sin(a * 2)), heat=1.15, run=(1.0 - t) % 1.0, shake=a, crouch=0.3)


RAM = [   # roll, forward, up, nose-up, heat, crouch, arms, his hop, stride
    (0.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, None),
    (-0.25, -0.08, 0.0, 0.05, 1.5, 0.5, 0.0, 0.0, 0.3),
    (-0.42, -0.15, 0.01, 0.12, 2.1, 1.0, 0.1, 0.0, 0.55),       # wound back against its own burners
    (-0.05, -0.02, 0.03, 0.16, 2.3, 0.6, 0.4, 0.02, 0.8),
    (0.5, 0.17, -0.02, -0.15, 1.9, 0.0, 1.0, 0.09, 0.1),         # bang
    (0.95, 0.15, 0.0, -0.1, 1.7, 0.2, 0.9, 0.06, 0.4),           # and it keeps turning
    (1.4, 0.13, 0.01, -0.05, 1.5, 0.4, 0.6, 0.0, 0.7),
    (1.65, 0.07, 0.0, -0.02, 1.2, 0.4, 0.3, 0.0, 0.0),
    (1.75, 0.02, 0.0, 0.0, 1.05, 0.2, 0.1, 0.0, 0.3)]


def attack_pose(t):
    k = int(round(t * len(RAM)))
    roll, dx, dz, pitch, heat, crouch, arms, up, run = RAM[k]
    build(0.2 + roll, dx, dz, pitch, heat, run, crouch, arms, shake=k * 1.9, up=up)


def death_pose(t, facing=0):
    """The boiler goes up; the drum drops off its axle on one side and rocks; the skull lands in front of it; one
    end-shield rolls off by itself and spins down like a coin; and some way behind, eventually, the goblin."""
    turn = facing * math.tau / C.DIRECTIONS
    cx, sx = math.cos(turn), math.sin(turn)

    def scr(x, y):                                             # from the screen (right, away) to its own space
        return V((x * cx + y * sx, -x * sx + y * cx, 0.0)) if False else V((x * cx - y * sx, x * sx + y * cx, 0.0))
    right = 1.0 if cx > -0.01 else -1.0
    sag, pitch, burst, roll = P.keyframes([
        (0.0, 0.0, 0.0, 0.0, 0.0), (0.08, 0.0, 0.16, 1.6, -0.2), (0.2, 0.1, 0.3, 2.8, -0.1), (0.34, 0.5, 0.05, 1.6, 0.3), (0.46, 1.0, -0.06, 0.9, 0.55),
        (0.58, 0.82, 0.02, 0.6, 0.5), (0.7, 1.0, -0.02, 0.4, 0.52), (0.85, 1.0, 0.0, 0.25, 0.52), (1.0, 1.0, 0.0, 0.12, 0.52)], t)
    with b.rebuild("all"):
        tilt = 0.3 * sag
        c, s, cr, sr = math.cos(pitch), math.sin(pitch), math.cos(tilt), math.sin(tilt)
        hop = 0.12 * math.sin(min(t / 0.34, 1.0) * math.pi)

        def p(x, y, z):
            x, z = x * c - z * s, x * s + z * c
            y, z = y * cr - z * sr, y * sr + z * cr
            return V((x, y, z + AXLE + hop - 0.05 * sag))
        wheel(p, 0.2 + roll, max(1.0 - t * 1.1, 0.12))
        b.rod(m.team, p(0, -WIDE, 0), p(0, -WIDE - 0.05, 0), 0.27, verts=20)
        for q, fall in ((-1, 0.0), (1, 1.0)):                                   # the beams, one of them sprung
            by = (WIDE + 0.1) * q
            P.strand(b, drum, [p(-0.56, 0.28 * q, 0.06 - 0.3 * sag * fall), p(-0.4, by, 0.03 - 0.2 * sag * fall), p(0.0, by + 0.1 * sag * fall, -0.1 * sag), p(0.4, by * 0.95 + 0.16 * sag * fall, -0.18 * sag)], [0.045, 0.045, 0.05, 0.045], tip=False)
        if t < 0.12:
            b.rod(hoop, p(-0.6, -0.25, 0.06), p(-0.6, 0.25, 0.06), 0.13 + 0.4 * t, verts=16)
        else:                                                                    # what's left of the boiler: petals of plate
            for k in range(7):
                a = k / 7 * math.tau
                o = V((0, math.cos(a), math.sin(a)))
                P.sheet(b, hoop, [p(-0.52, o.y * 0.12, 0.05 + o.z * 0.12), p(-0.52, math.cos(a + 0.7) * 0.12, 0.05 + math.sin(a + 0.7) * 0.12), p(-0.74, math.cos(a + 0.35) * 0.25, 0.05 + math.sin(a + 0.35) * 0.25)], [[0, 1, 2]])
        for k in range(8):
            a = k / 8 * math.tau
            flame(p(-0.6, 0.16 * math.cos(a), 0.08 + 0.1 * math.sin(a)), V((-0.5, 0.8 * math.cos(a), 0.9 + 0.5 * math.sin(a))), 0.11 * burst * (1.0 if k % 2 else 0.7), inner=burst > 0.8)
        # The skull drops off the front, on its side.
        f = min(max((t - 0.1) / 0.36, 0.0), 1.0)
        at = V((0.55 + 0.2 * f, 0.1 * f, AXLE + 0.03 + 0.15 * math.sin(f * math.pi) - (AXLE - 0.08) * f * f))
        yaw = 0.7 * f
        k_ = lambda x, y, z: at + V((x * math.cos(yaw) - y * math.sin(yaw), x * math.sin(yaw) + y * math.cos(yaw), z * (1 - 0.3 * f)))
        b.blob(bone, k_(0, 0, 0), (0.14, 0.15, 0.12))
        P.strand(b, bone, [k_(0.05, 0, 0), k_(0.17, 0, -0.03), k_(0.28, 0, -0.05)], [0.11, 0.085, 0.055], tip=False)
        for q in (-1, 1):
            b.blob(hollow, k_(0.11, 0.085 * q, 0.02), (0.042, 0.035, 0.036))
            P.strand(b, hoop, [k_(0, 0.11 * q, 0.05), k_(0, 0.25 * q, 0.1), k_(0.11, 0.36 * q, 0.09), k_(0.28, 0.37 * q, 0.04)], [0.06, 0.054, 0.042])
        # An end-shield rolls away and goes down like a dropped coin.
        f = min(max((t - 0.3) / 0.7, 0.0), 1.0)
        if t < 0.3:
            b.rod(m.team, p(0, WIDE, 0), p(0, WIDE + 0.05, 0), 0.27, verts=20)
        else:
            out = scr(0.55 * right * math.sin(min(f * 1.4, 1.0) * math.pi / 2) + 0.12 * right, -0.62 - 0.1 * f)
            lean = math.pi / 2 * min(f * 1.15, 1.0) ** 2.2                       # 0: on its edge, 1/4 turn: flat
            spin = 9.0 * f + 5.0 * f * f
            n = V((math.cos(spin) * math.cos(lean), math.sin(spin) * math.cos(lean), math.sin(lean)))
            z = 0.27 * math.cos(lean) + 0.03
            mid = V((out.x, out.y, z))
            b.rod(m.team, mid - n * 0.025, mid + n * 0.025, 0.27, verts=20)
            side = n.cross(V((0, 0, 1))) if lean < 1.5 else V((1, 0, 0))
            side = side.normalized() if side.length > 0.01 else V((1, 0, 0))
            over = n.cross(side)
            P.strand(b, hoop, [mid + side * math.cos(a) * 0.27 + over * math.sin(a) * 0.27 for a in [k / 16 * math.tau for k in range(17)]], [0.028] * 17, tip=False)
            b.cone(spike, mid, mid + n * 0.14, 0.07, verts=8)
        # And the driver.
        f = min(max((t - 0.06) / 0.62, 0.0), 1.0)
        there = scr(-0.85 * right, -0.42)
        z = AXLE + R + 0.02 + 1.9 * f * (1 - f) * 1.15 - (AXLE + R - 0.02) * f * f
        look = turn * 0 + (0.0 if right > 0 else 0.0)
        after = min(max((t - 0.68) / 0.2, 0.0), 1.0)
        driver(V((there.x * f, there.y * f, max(z, 0.0) + 0.06 * f + 0.07 * math.sin(after * math.pi))), look, (f * 2.5) % 1.0 if f < 1 else None, 0.0, 1.0 - 0.3 * after, flat=-math.tau * 0.75 * f if False else (math.tau + math.pi / 2) * f)


death_pose.per_facing = True


stand_pose()
P.render(b, "gorewheel")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "gorewheel_walk", 8, walk_pose)
P.render_anim(b, "gorewheel_attack", 9, attack_pose)
P.render_anim(b, "gorewheel_death", 12, death_pose)
print("DONE")
