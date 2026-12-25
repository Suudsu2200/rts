"""Salamander: a furnace with legs. A long, low, heavy beast in overlapping plates of cooled black-red
rock, the fire in it showing through every gap; a great sail along its back in the team colour; a wedge
of a head, all brow and jaw; a throat and belly that light up from inside when it draws breath.

Renders the standing sprite plus three animations:
  salamander_walk    10 frames: the lizard gait. Diagonal legs step together while the spine swings from
                     side to side, the tail whipping after the body.
  salamander_attack  10 frames: it rears and fills (1 to 3), belly and throat blazing, then throws its head
                     forward with its jaws wide (4) and pours fire, sweeping a little (5 to 7), shuts its
                     mouth on the last of it (8) and settles. unit_feel.gd times it.
  salamander_death   10 frames

With --upgraded (the Bestiary's Draconic Aspect) it has dragon wings, dark-ribbed and lit from behind at
the edges, and horns of gold; the sheets are named salamander_up*, and the walk becomes the flight.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/salamander.py [-- --upgraded]
"""
import math
import os
import random
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "salamander_up" if UPGRADED else "salamander"

C.reset_scene()
m = P.Mats()
rock = [C.material("sal_plate", (0.07, 0.026, 0.02), rough=0.75), C.material("sal_plate_red", (0.14, 0.03, 0.015), rough=0.7),
        C.material("sal_plate_dark", (0.036, 0.016, 0.014), rough=0.8)]
hide = C.material("sal_hide", (0.12, 0.022, 0.01), rough=0.8)
ridge = C.material("sal_ridge", (0.3, 0.085, 0.03), rough=0.7)
claw = C.material("sal_claw", (0.03, 0.026, 0.024), rough=0.35)
tooth = C.material("sal_tooth", (0.8, 0.72, 0.55), rough=0.4)
gum = C.material("sal_gum", (0.3, 0.02, 0.01), rough=0.5)
eye = C.material("sal_eye", (1.0, 0.8, 0.2), rough=0.2, emit=1.6)
horn = C.material("horn_gold", (1.0, 0.62, 0.16), metal=0.5, rough=0.3, emit=0.12) if UPGRADED else \
    C.material("horn", (0.16, 0.11, 0.075), rough=0.6)
wing_rib = C.material("wing_rib", (0.06, 0.018, 0.012), rough=0.6)
wing_web = C.material("wing_web", (0.17, 0.02, 0.01), rough=0.75, emit=0.04)
wing_edge = C.material("wing_edge", (1.0, 0.24, 0.02), rough=0.5, emit=0.75)
FIRE = {}


def fire(heat):
    """The fire inside it, from a dull ember (0) to white hot (1)."""
    q = round(max(0.0, min(heat, 1.0)) * 6) / 6
    if q not in FIRE:
        FIRE[q] = C.material("fire_%d" % round(q * 6), (0.75 + 0.25 * q, 0.07 + 0.42 * q, 0.005 + 0.12 * q), rough=0.4, emit=0.35 + 1.15 * q)
    return FIRE[q]


b = C.Builder("salamander")


def raw_mesh(mat, verts, faces):
    P.sheet(b, mat, verts, faces)


# --- The body, rebuilt for every pose --------------------------------------------------------
#
# The spine is a chain of points from the snout back to the tail tip; pose functions bend it
# (sway: sideways, in units of the body's width; lift: up) and place the feet.

SPINE = [  # (x, z, half-width, half-height) from the head back
    (0.99, 0.39, 0.12, 0.085),  # snout
    (0.77, 0.44, 0.17, 0.125),  # head
    (0.55, 0.42, 0.135, 0.13),  # neck
    (0.29, 0.38, 0.235, 0.195),  # chest
    (0.03, 0.37, 0.25, 0.215),  # belly
    (-0.24, 0.35, 0.235, 0.185),  # hips
    (-0.46, 0.30, 0.145, 0.13),  # tail root
    (-0.67, 0.24, 0.098, 0.095),
    (-0.86, 0.18, 0.068, 0.068),
    (-1.03, 0.14, 0.046, 0.046),
    (-1.18, 0.11, 0.035, 0.035),  # tail tip
]
SHOULDER_X, HIP_X = 0.29, -0.24


def spine_points(sway, lift=0.0, rear=0.0, tail_lift=0.0):
    """The spine with a travelling sideways wave (sway(i) gives each point's offset) and the
    front end raised by rear (head up) and the tail by tail_lift."""
    pts = []
    for i, (x, z, w, h) in enumerate(SPINE):
        front = max(0.0, (x - 0.1) / 0.8)   # 0 behind the chest, 1 at the snout
        back = max(0.0, (-x - 0.4) / 0.8)   # 0 ahead of the tail, 1 at the tip
        pts.append((Vector((x - rear * 0.12 * front, sway(i), z + lift + rear * 0.32 * front ** 1.3 + tail_lift * back)), w, h))
    return pts


def along(pts, f):
    """The spine at f (0 at the snout, len - 1 at the tail tip): where, how wide, how high."""
    i = min(int(f), len(pts) - 2)
    k = f - i
    (p, w, h), (q, w2, h2) = pts[i], pts[i + 1]
    k = k * k * (3 - 2 * k) if False else k
    return p.lerp(q, k), w + (w2 - w) * k, h + (h2 - h) * k


def build_body(pts, feet, mouth=0.0, glow=1.0, breath=0.0, flare=0.0):
    """Builds the beast along the spine `pts`; feet maps (side, 'front'/'back') to foot points; mouth (0..1)
    opens the jaw; glow is how hot it is inside (1 at rest); breath (0..1) swells its belly and throat; flare (0..1)
    throws open the frill round its neck."""
    rng = random.Random(5)
    heat = 0.42 * glow
    n = len(pts)
    # Inside: the fire, and dark hide over the flanks. Plates go on top, and don't quite meet.
    for i in range(1, n - 1):
        p, w, h = pts[i]
        q, w2, h2 = pts[i + 1]
        swell = 1.0 + 0.2 * breath * (1.0 if i in (2, 3, 4) else 0.0)
        hot = fire(heat + (0.42 * breath if i <= 5 else 0.0) - 0.05 * max(i - 5, 0))
        b.blob(hot, p, (max(w, 0.06) * 1.15, w * 0.95 * swell, h * 0.95 * swell))
        b.blob(hot, (p + q) / 2, ((p - q).length * 0.72, (w + w2) / 2 * 0.95 * swell, (h + h2) / 2 * 0.95 * swell))
    for f in [1.6 + 0.5 * k for k in range(17)]:           # rows of plates from the neck to the tail tip
        p, w, h = along(pts, f)
        ahead, _, _ = along(pts, max(f - 0.5, 0.0))
        fwd = (ahead - p).normalized()
        side = Vector((0, 0, 1)).cross(fwd).normalized()
        up = fwd.cross(side).normalized()
        row = int(round((f - 1.6) / 0.5))
        count = 7 if w > 0.14 else (5 if w > 0.07 else 3)
        swell = 1.0 + 0.2 * breath * (1.0 if 1.8 <= f <= 4.6 else 0.0)
        for k in range(count):
            a = (k - (count - 1) / 2) / count * 4.1 + (0.29 if row % 2 else 0.0) * 4.1 / count
            if abs(a) > 1.95:
                continue
            out = up * math.cos(a) + side * math.sin(a)
            at = p + side * math.sin(a) * w * 0.94 * swell + up * math.cos(a) * h * 0.94 * swell
            size = (0.022 + 0.27 * w) * rng.uniform(0.86, 1.12)
            tip = at - fwd * size * 1.25 + out * size * 0.5
            tone = rock[rng.choice((0, 0, 1, 2, 2))]
            b.cone(tone, at + fwd * size * 0.7 - out * size * 0.3, tip, size * 0.8, verts=6, radius2=size * 0.34)
            if abs(a) < 1.2 and w > 0.1 and k % 2 == row % 2:
                b.cone(ridge, at - fwd * size * 0.5 + out * size * 0.32, tip + out * size * 0.28 - fwd * size * 0.25, size * 0.26, verts=5)
    for i in range(2, 7):                                    # its belly, banded, the light in it coming and going
        p, w, h = pts[i]
        q, w2, h2 = pts[i + 1]
        for k in (0.0, 0.5):
            c = p.lerp(q, k)
            b.blob(fire(heat + 0.12 + 0.5 * breath * (1.0 if i < 6 else 0.4)), c - Vector((0, 0, (h + (h2 - h) * k) * 0.5)), (0.085, (w + (w2 - w) * k) * 0.84 * (1 + 0.2 * breath), (h + (h2 - h) * k) * 0.6))
    # The sail: spines standing off its back, and a skin between them in the team colour.
    crest = []
    for k in range(13):
        f = 2.0 + 0.52 * k
        p, w, h = along(pts, f)
        tall = 0.4 * math.sin(math.pi * min((k + 1.2) / 13.5, 1.0)) ** 0.8 * (0.72 if UPGRADED else 1.0)
        foot = p + Vector((0, 0, h * 0.8))
        tip = foot + Vector((-0.10 - 0.06 * tall, 0.5 * (p.y - pts[min(int(f) + 1, n - 1)][0].y), tall))
        crest.append((foot, tip))
        b.cone(ridge, foot, tip + (tip - foot) * 0.14, 0.024, verts=6, radius2=0.006)
    for (f0, t0), (f1, t1) in zip(crest, crest[1:]):
        dip = ((t0 + t1) / 2).lerp((f0 + f1) / 2, 0.2)
        for off in (-0.012, 0.012):
            o = Vector((0, off, 0))
            raw_mesh(m.paint, [f0 + o, t0 + o, dip + o, t1 + o, f1 + o], [[0, 1, 2], [0, 2, 4], [4, 2, 3]])
    # The frill: laid back along its neck, or thrown wide open round its head.
    c, cw, ch = along(pts, 1.75)
    fw = (pts[1][0] - pts[2][0]).normalized()
    fs = Vector((0, 0, 1)).cross(fw).normalized()
    fu = fw.cross(fs).normalized()
    lay = 0.42 + 1.05 * flare
    ribs = []
    for k in range(11):
        a = (k - 5) / 5 * 2.0
        out = fu * math.cos(a) + fs * math.sin(a)
        base = c + fs * math.sin(a) * cw * 0.95 + fu * math.cos(a) * ch * 0.95
        long = (0.34 + 0.08 * flare) * (1.0 - 0.18 * (abs(a) / 2.0) ** 2) * (1.0 if k % 2 == 0 else 0.93)
        end = base + (out * math.sin(lay) - fw * math.cos(lay)) * long
        ribs.append((base, end))
        b.cone(ridge, base, end + (end - base) * 0.12, 0.02, verts=6, radius2=0.005)
    for (b0, e0), (b1, e1) in zip(ribs, ribs[1:]):
        dip = ((e0 + e1) / 2).lerp((b0 + b1) / 2, 0.14)
        for off in (0.0, 0.014):
            o = fw * off
            raw_mesh(m.paint, [b0 + o, e0 + o, dip + o, e1 + o, b1 + o], [[0, 1, 2], [0, 2, 4], [4, 2, 3]])
        b.cone(fire(heat + 0.4 * flare), b0.lerp(b1, 0.5) + fw * 0.02, dip.lerp((b0 + b1) / 2, 0.35) + fw * 0.02, 0.012, verts=5)      # veins, alight
    # The head.
    head, hw, hh = pts[1]
    snout, sw, sh = pts[0]
    fwd = (snout - head).normalized()
    side = Vector((0, 0, 1)).cross(fwd).normalized()
    up = fwd.cross(side).normalized()

    def on(x, y, z):
        return head + fwd * x + side * y + up * z
    b.blob(hide, on(0.0, 0, 0.015), (0.17, 0.165, 0.11))
    b.cone(hide, on(0.05, 0, 0.02), on(0.33, 0, -0.005), 0.13, verts=14, radius2=0.075, smooth=True)
    b.blob(hide, on(0.33, 0, -0.005), (0.075, 0.085, 0.058))
    for s in (-1, 1):
        P.strand(b, rock[0], [on(-0.1, 0.12 * s, 0.09), on(0.06, 0.115 * s, 0.115), on(0.2, 0.07 * s, 0.075)], [0.05, 0.052, 0.03])           # a heavy brow
        b.blob(eye, on(0.115, 0.112 * s, 0.062), (0.036, 0.026, 0.026))
        b.blob(rock[2], on(0.37, 0.035 * s, 0.04), (0.02, 0.018, 0.014))
        b.cone(rock[1], on(-0.02, 0.13 * s, 0.0), on(-0.17, 0.23 * s, 0.03), 0.055, verts=6)                  # spikes at the jaw
        b.cone(rock[1], on(-0.05, 0.12 * s, -0.05), on(-0.17, 0.2 * s, -0.06), 0.045, verts=6)
        P.strand(b, horn, [on(-0.06, 0.085 * s, 0.1), on(-0.2, 0.13 * s, 0.18), on(-0.33, 0.15 * s, 0.2), on(-0.45, 0.12 * s, 0.27)], [0.046, 0.039, 0.027])
        for k in range(4):                                   # upper teeth
            x = 0.33 - 0.065 * k
            b.cone(tooth, on(x, (0.062 + 0.016 * k) * s, -0.045), on(x + 0.008, (0.064 + 0.016 * k) * s, -0.045 - (0.075 if k == 0 else 0.048)), 0.016, verts=5)
    for k in range(3):
        b.cone(rock[k % 3], on(0.24 - 0.1 * k, 0, 0.06 + 0.02 * k), on(0.13 - 0.1 * k, 0, 0.12 + 0.022 * k), 0.05, verts=6)
    drop = 0.62 * mouth
    jd = (fwd * math.cos(drop) - up * math.sin(drop)).normalized()
    ju = (up * math.cos(drop) + fwd * math.sin(drop)).normalized()
    hinge = on(-0.02, 0, -0.06)
    b.cone(hide, hinge, hinge + jd * 0.33, 0.115, verts=14, radius2=0.062, smooth=True)
    b.cone(fire(heat + 0.15 + 0.5 * breath), hinge - ju * 0.035, hinge + jd * 0.24 - ju * 0.03, 0.1, verts=12, radius2=0.05, smooth=True)     # its throat lights the underside
    for s in (-1, 1):
        for k in range(3):
            q = hinge + jd * (0.31 - 0.07 * k) + side * s * (0.05 + 0.014 * k) + ju * 0.03
            b.cone(tooth, q, q + ju * (0.065 if k == 0 else 0.042), 0.014, verts=5)
    if mouth > 0.25:
        b.blob(fire(0.6 + 0.4 * mouth), hinge + jd * 0.14 + ju * (0.05 + 0.05 * mouth), (0.13, 0.075, 0.05 * mouth + 0.015))
    # The throat, which swells.
    neck, nw, nh = pts[2]
    b.blob(fire(heat + 0.15 + 0.55 * breath), neck.lerp(head, 0.35) - Vector((0, 0, nh * 0.55)), (0.13 + 0.05 * breath, 0.1 + 0.07 * breath, 0.075 + 0.06 * breath))
    # Legs: thick, splayed from the shoulders and hips, elbows high, clawed feet flat on the ground.
    for (s, end), foot in feet.items():
        p, w, h = pts[3 if end == "front" else 5]
        root = p + Vector((0, s * w * 0.75, -h * 0.05))
        foot = Vector(foot)
        knee = (root + foot) / 2 + Vector((-0.05 if end == "back" else 0.03, s * 0.11, 0.135))
        b.cone(hide, root, knee, 0.115, verts=12, radius2=0.09, smooth=True)
        b.blob(fire(heat), knee - Vector((0, 0, 0.03)), (0.088, 0.088, 0.075))
        b.cone(hide, knee, foot + Vector((0, 0, 0.055)), 0.085, verts=12, radius2=0.062, smooth=True)
        for k in range(3):                                   # plates down the outside
            q = root.lerp(knee, 0.3 + 0.35 * k) if k < 2 else knee.lerp(foot, 0.35)
            out = Vector((0, s * 0.6, 0.75)).normalized()
            d = (knee - root).normalized() if k < 2 else (foot - knee).normalized()
            b.cone(rock[k % 2], q - d * 0.05 + out * 0.055, q + d * 0.1 + out * 0.095, 0.075 - 0.01 * k, verts=6, radius2=0.02)
        b.cone(rock[2], knee, knee + Vector((-0.07, s * 0.09, 0.08)), 0.045, verts=6)
        b.blob(hide, foot + Vector((0.02, 0, 0.04)), (0.1, 0.08, 0.045))
        for t in (-0.75, -0.25, 0.25, 0.75):
            d = Vector((math.cos(t), math.sin(t) * 0.9, 0))
            q = foot + d * 0.085 + Vector((0.01, 0, 0.035))
            b.blob(hide, q, (0.04, 0.032, 0.03))
            b.cone(claw, q + d * 0.02, q + d * 0.115 + Vector((0, 0, -0.03)), 0.024, verts=6)


def build_wings(pts, beat, fold=0.0):
    """Dragon wings from the shoulders: an arm up to a clawed wrist, long fingers fanning back from it, and
    skin between them that glows where it's thinnest. beat (-1 down .. 1 up) swings them about the body's
    axis; the fingertips lag behind the arm, so they curl through the stroke."""
    chest, w, h = pts[3]
    for s in (-1, 1):
        root = chest + Vector((-0.04, s * w * 0.6, h * 0.7))
        ang = 0.6 * beat + 0.12
        tip_ang = 0.8 * beat + 0.04
        span = 1.0 - 0.45 * fold

        def out(length, a, back):
            return Vector((-back, s * length * math.cos(a) * span, length * math.sin(a) * span))

        elbow = root + out(0.28, ang + 0.25, 0.12)
        wrist = root + out(0.6, ang, -0.06)
        P.strand(b, hide, [root, elbow, wrist], [0.075, 0.055, 0.045], tip=False)
        b.cone(horn, wrist, wrist + Vector((0.13, s * 0.04, 0.05)), 0.028, verts=6)
        tips, mids = [], []
        for k, (length, back) in enumerate(((0.62, 0.02), (0.68, 0.32), (0.58, 0.6), (0.4, 0.82))):
            tip = wrist + out(length, tip_ang - 0.13 * k, back)
            mid_ = wrist.lerp(tip, 0.5) + Vector((0.05, 0, 0.05 * (1 - k * 0.2)))
            P.strand(b, wing_rib, [wrist, mid_, tip], [0.028, 0.021, 0.013], tip=False)
            b.cone(horn, tip, tip + (tip - mid_).normalized() * 0.08, 0.02, verts=6)
            tips.append(tip)
            mids.append(mid_)
        trail = root + Vector((-0.62, s * 0.03, -0.02))
        sag = [((tips[k] + tips[k + 1]) / 2).lerp(wrist, 0.24) for k in range(3)] + [((tips[3] + trail) / 2).lerp(wrist, 0.2)]
        ends = tips + [trail]
        inner = mids + [(wrist + trail) / 2]
        for k in range(4):                                   # each panel: dark by the arm, alight along the edge
            raw_mesh(wing_web, [wrist, inner[k], inner[k + 1], ends[k], sag[k], ends[k + 1]], [[0, 1, 2], [1, 3, 4], [1, 4, 2], [2, 4, 5]])
            P.strand(b, wing_edge, [ends[k], sag[k], ends[k + 1]], [0.009, 0.014, 0.009], tip=False)
        raw_mesh(wing_web, [root, elbow, wrist, trail], [[0, 1, 3], [1, 2, 3]])


# --- Poses ---------------------------------------------------------------------------------

STAND_FEET = {
    (1, "front"): (0.37, 0.4, 0.0), (-1, "front"): (0.37, -0.4, 0.0),
    (1, "back"): (-0.22, 0.39, 0.0), (-1, "back"): (-0.22, -0.39, 0.0),
}


def tucked(pts):
    return {(s, end): (pts[3 if end == "front" else 5][0].x - 0.2, pts[3 if end == "front" else 5][0].y + s * 0.3, pts[3 if end == "front" else 5][0].z - 0.22)
            for s in (-1, 1) for end in ("front", "back")}


def pose(pts, feet, mouth=0.0, glow=1.0, beat=None, breath=0.0, flare=0.0, fold=0.0):
    with b.rebuild("all"):
        build_body(pts, feet, mouth, glow, breath, flare)
        if UPGRADED:
            build_wings(pts, 0.55 if beat is None else beat, fold)


def stand_pose():
    curve = lambda i: 0.035 * math.sin(i * 0.8 - 0.6) * (0.4 + 0.12 * i)  # noqa: E731  (never quite straight)
    if UPGRADED:  # the portrait: up off the ground, wings raised
        pts = spine_points(curve, lift=0.12, tail_lift=-0.05)
        return pose(pts, tucked(pts))
    pose(spine_points(curve, tail_lift=0.03), STAND_FEET)


def walk_pose(t):
    """The gait: front-left and back-right step together, then the other pair. The spine bends
    away from the stepping front foot, the wave running down into a whipping tail."""
    a = t * math.tau
    sway = lambda i: 0.1 * math.sin(a - i * 0.55) * (0.4 + 0.12 * i)  # noqa: E731
    pts = spine_points(sway, lift=0.012 * math.cos(2 * a), rear=0.06 * math.cos(2 * a + 0.6), tail_lift=0.05)
    feet = {}
    stride = 0.25
    for (s, end), base in STAND_FEET.items():
        phase = a + (0.0 if (s == 1) == (end == "front") else math.pi)
        x = base[0] + stride * math.cos(phase)                 # forward while swinging
        z = 0.11 * max(0.0, math.sin(phase))                   # lifted during the swing
        feet[(s, end)] = (x, base[1], z)
    pose(pts, feet, glow=1.0 + 0.12 * math.sin(a))


def fly_pose(t):
    """Flight: the wings drive down fast and lift slowly, the body rising on each stroke, legs tucked back
    under the belly and the tail streaming and swaying."""
    a = t * math.tau
    beat = P.keyframes([(0.0, 0.95), (0.12, 0.75), (0.28, -0.35), (0.38, -0.7), (0.5, -0.45), (0.7, 0.2), (0.86, 0.75), (1.0, 0.95)], t)[0]
    rise = 0.10 - 0.06 * math.cos(a - 2.0)
    sway = lambda i: 0.055 * math.sin(a * 1.0 - i * 0.5) * (0.3 + 0.12 * i)  # noqa: E731
    pts = spine_points(sway, lift=rise, tail_lift=-0.05 + 0.05 * math.sin(a - 1.5))
    pose(pts, tucked(pts), beat=beat, glow=1.0 + 0.12 * math.sin(a))


FLARE = (0.0, 0.25, 0.8, 1.0, 1.0, 1.0, 1.0, 0.9, 0.5, 0.15)
BREATH = [   # rear, mouth, glow, breath held, lunge, head swung to one side, wings
    (0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.5),
    (0.35, 0.1, 1.2, 0.35, -0.05, 0.0, 0.75),
    (0.8, 0.15, 1.5, 0.8, -0.11, 0.0, 1.0),
    (1.0, 0.1, 1.8, 1.0, -0.13, 0.0, 1.1),       # full
    (0.05, 1.0, 1.9, 0.85, 0.2, 0.0, -0.2),      # out it comes
    (0.1, 0.92, 1.7, 0.6, 0.17, 0.07, -0.45),
    (0.06, 0.96, 1.5, 0.4, 0.18, -0.07, -0.1),
    (0.08, 0.85, 1.3, 0.2, 0.15, 0.03, 0.3),
    (0.02, 0.25, 1.1, 0.0, 0.08, 0.0, 0.55),     # and shuts its mouth on the last of it
    (0.0, 0.05, 1.0, 0.0, 0.03, 0.0, 0.55)]


def attack_pose(t):
    rear, mouth, glow, breath, lunge, swing, beat = BREATH[int(round(t * len(BREATH)))]
    pts = spine_points(lambda i: swing * max(0.0, (4 - i) / 4.0) ** 1.4, lift=0.12 if UPGRADED else -0.03 * max(lunge, 0.0) / 0.2, rear=rear, tail_lift=0.05 + 0.12 * breath)
    pts = [(p + Vector((lunge * max(0.0, (p.x + 0.3) / 1.2), 0, 0)), w, h) for p, w, h in pts]
    pose(pts, tucked(pts) if UPGRADED else STAND_FEET, mouth, glow, beat, breath, FLARE[int(round(t * len(BREATH)))])


def death_pose(t, facing=0):
    """It rears and coughs up the last of its fire, comes down on its chin, and heels over on its side,
    the embers along its back going out. (Winged, it drops out of the sky and lies under its wings.)"""
    rear, sink, roll, mouth, glow, wave = P.keyframes([
        (0.00, 0.0, 0.00, 0.00, 0.0, 1.0, 0.0), (0.14, 0.9, 0.00, 0.06, 1.0, 1.7, 0.5), (0.26, 1.05, 0.0, 0.10, 1.0, 1.9, 1.0), (0.40, 0.1, 0.10, 0.15, 0.7, 1.1, -0.6),
        (0.52, -0.25, 0.20, 0.45, 0.5, 0.8, 0.8), (0.66, 0.0, 0.14, 1.75, 0.35, 0.5, -0.8), (0.76, 0.0, 0.14, 1.42, 0.5, 0.35, 0.4), (0.88, 0.0, 0.14, 1.62, 0.4, 0.15, 0.1), (1.00, 0.0, 0.14, 1.60, 0.4, 0.05, 0.1)], t)
    pts = spine_points(lambda i: 0.1 * wave * math.sin(i * 0.7), rear=rear, lift=-sink, tail_lift=0.12 * abs(wave) * (t < 0.6))
    limp = min(roll / 1.5, 1.0)
    feet = {k: Vector(v).lerp(Vector((v[0] + (0.12 if k[1] == "front" else -0.12), v[1] * 0.8, -0.1)), limp) for k, v in STAND_FEET.items()}
    if UPGRADED:
        pts = spine_points(lambda i: 0.12 * wave * math.sin(i * 0.7), rear=0.4 * rear, lift=-0.12 * min(t / 0.5, 1), tail_lift=0.0)
        beat = P.keyframes([(0.0, 0.5), (0.15, 1.1), (0.5, 1.25), (0.62, -0.5), (0.72, 0.05), (0.85, -0.3), (1.0, -0.28)], t)[0]
        flat = {k: (v[0], v[1] * (1 + 0.35 * min(t / 0.6, 1)), 0.0) for k, v in STAND_FEET.items()}
        down = min(max((t - 0.45) / 0.3, 0.0), 1.0)
        pose(pts, flat, mouth, glow, beat, fold=0.75 * down)
        P.roll_over(b, facing, 1.05 * down + 0.12 * math.sin(math.pi * min(max((t - 0.62) / 0.3, 0.0), 1.0)), 0.24)
    else:
        pose(pts, feet, mouth, glow)
        P.roll_over(b, facing, roll, 0.24)


death_pose.per_facing = True


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 10, fly_pose if UPGRADED else walk_pose)
P.render_anim(b, NAME + "_attack", 10, attack_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
