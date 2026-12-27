"""Archer: a slender, light-footed ranger in a deep hood and a long pleated cloak in the team
colour, a fitted leather jerkin with gold trim, silver bracers, a swept bow of pale wood, bigger than life so it shows, and a quiver
of white-fletched arrows slung across his back over the cloak, on a strap that crosses his chest.

Renders the standing sprite (at ease, bow lowered) plus three animations:
  archer_walk    12 frames: a gliding run on his toes with a slow, gentle rise and fall, the cloak
                 rippling out behind. Feet on the ground move back as fast as he goes (STRIDE).
  archer_attack  12 frames. After the shot: loosed (the string sprung forward past its rest), flung open, sinking, a hand
                 to the quiver, the arrow out. Before it: nocked low, lifting, heaving it back, nearly there, full
                 draw, and two of him holding it, straining: his hand behind his ear, his elbow out past his back
                 and the bow bent deep. The shot carries him onto his front foot. unit_feel.gd times them.
  archer_death   8 frames: the bow drops from the hand; down on the knees, then folding onto one side,
                 the cloak settling.

  archer_kneel   24 frames, 256 px, 6 to a row, from the front only: down on one knee behind his bow, at the Argent Vigil
                 (paragon.gd)

With --upgraded (the Armory's Deadly Shot) he carries a blackened bow bound in crimson, arrows
fletched in crimson with black heads, and a crimson sash across his chest; the sheets are named
archer_up*.

Render from the repo root (Blender 3.0+); --only draws one sheet: still, walk, attack, death or kneel:
    blender -b --python art/blender/archer.py [-- --upgraded] [--only attack]
"""
import math
import os
import sys

from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "archer_up" if UPGRADED else "archer"
C.reset_scene()
m = P.Mats()
crimson = C.material("crimson", (0.55, 0.02, 0.03), rough=0.6)
hose = C.material("archer_hose", (0.055, 0.06, 0.045), rough=0.9)
boot = C.material("archer_boot", (0.09, 0.045, 0.022), rough=0.6)
hair = C.material("archer_hair", (0.72, 0.5, 0.2), rough=0.6)
silver = C.material("archer_silver", (0.68, 0.71, 0.78), metal=0.75, rough=0.32)     # his bracers: bright, so his arms show against the leather
shade = C.material("archer_shade", (0.02, 0.018, 0.02), rough=1.0)
pale = C.material("archer_bow", (0.74, 0.5, 0.24), rough=0.55)
bow_wood, fletch, head_mat, wrap = pale, m.feather, m.steel, m.dark_leather
if UPGRADED:
    bow_wood = C.material("black_wood", (0.05, 0.04, 0.04), rough=0.5)
    fletch, head_mat, wrap = crimson, m.black, crimson
b = C.Builder("archer")
whole = b.pivot("whole", (0, 0, 0))

HIP = 0.86
REACH, GROUND = 0.36, 0.38              # how far a foot lands ahead, and how much of the stride it's down
STRIDE = 2 * REACH / GROUND
ARROW = 0.9
GRIP = Vector((0.52, 0.08, 1.27))       # bow hand at full draw
DRAW = Vector((0.07, -0.06, 1.36))      # string hand at full draw, by the cheek


def tube(mat, a, c, r0, r1):
    b.cone(mat, a, c, r0, verts=12, radius2=r1, smooth=True)
    b.blob(mat, c, (r1,) * 3)


def bow(grip, up, aim, pull=0.0, string=None, twang=0.0):
    """The bow: its limbs sweep back from the grip toward the archer (aim points away, at the foe)
    and flick forward a little at the tips. The string is always behind them: tip to tip, or drawn
    to `string`. pull bends it (below 0: sprung forward past its rest); twang is how far the loosed string has sprung forward."""
    def limb(f, s):
        return grip + up * s * (0.74 - 0.1 * max(pull, 0.0)) * f + aim * (-0.27 * f ** 1.6 + 0.05 * f ** 6 - 0.27 * pull * f * f)

    for s in (-1, 1):
        pts = [limb(k / 7, s) for k in range(8)]
        for k in range(7):
            b.cone(bow_wood, pts[k], pts[k + 1], 0.038 - 0.0025 * k, verts=8, radius2=0.0355 - 0.0025 * k, smooth=True)
        b.blob(crimson if UPGRADED else m.gold, pts[7], (0.022,) * 3)
        b.rod(crimson if UPGRADED else m.gold, pts[3], pts[3].lerp(pts[4], 0.5), 0.029, verts=8)
    b.rod(wrap, grip - up * 0.065, grip + up * 0.065, 0.034, verts=10)
    tips = [limb(1.0, s) for s in (-1, 1)]
    if string is None:
        string = (tips[0] + tips[1]) / 2 + aim * twang
    for q in tips:
        b.rod(m.linen, q, string, 0.007, verts=5)


def build(grip, hand, mode, bow_up=(-0.05, 0.0, 1.0), feet=None, lift=0.0, lean=0.0, twist=0.0, nod=0.0,
          wind=0.0, phase=0.0, hem=0.0, pull=0.0, dropped=None, shift=0.0, twang=0.0, elbow=(-1.0, -0.6, 0.1)):
    """grip and hand are the bow hand and the string hand. mode: 'rest' (no arrow), 'carry' (an arrow
    in the string hand), 'nocked' (on the string, the string drawn to the hand). feet: (left, right)
    as (x, z, how far up on its toes). wind lifts the cloak out behind him and phase runs ripples
    down it; hem swings it sideways; pull bends the bow; dropped = (grip, up, aim) is where the bow is once
    it has left the hand; shift moves his hips forward over his feet; elbow is which way his
    drawing elbow points."""
    turn = Euler((0.0, lean, twist)).to_quaternion()

    def at(x, y, z):
        """A point on his body: leant and turned about the hips, lifted."""
        p = Vector((x, y, z - HIP))
        p.rotate(turn)
        return p + Vector((shift, 0.0, HIP + lift))

    grip, hand = Vector(grip) + Vector((0, 0, lift)), Vector(hand) + Vector((0, 0, lift))
    with b.under(whole), b.rebuild("all"):
        # Legs: slim, in tall soft boots.
        for s, (fx, fz, toe) in zip((1, -1), feet or ((0.1, 0.0, 0.0), (-0.1, 0.0, 0.0))):
            hip = Vector((shift, 0.085 * s, HIP + lift - 0.02))
            ankle = Vector((fx - 0.05 - 0.05 * toe, 0.1 * s, 0.1 + fz + 0.09 * toe))
            knee = P.ik(hip, ankle, 0.41, 0.41, (1.0, 0.1 * s, 0.0))
            tube(hose, hip, knee, 0.088, 0.062)
            tube(boot, knee.lerp(ankle, 0.12), ankle, 0.07, 0.046)
            b.cone(m.gold, knee.lerp(ankle, 0.1), knee.lerp(ankle, 0.16), 0.075, verts=12, radius2=0.075)
            b.cone(boot, ankle, Vector((fx + 0.13, 0.1 * s, 0.035 + fz)), 0.05, verts=10, radius2=0.028, smooth=True)
        # Jerkin: narrow waist, a short skirt of leather leaves.
        b.cone(m.leather, at(0, 0, 0.86), at(0, 0, 1.06), 0.165, verts=16, radius2=0.125, smooth=True)
        b.cone(m.leather, at(0, 0, 1.05), at(0.01, 0, 1.3), 0.125, verts=16, radius2=0.165, smooth=True)
        b.blob(m.leather, at(0.0, 0, 1.29), (0.14, 0.2, 0.09))
        for k in range(9):
            a = k / 9 * math.tau
            top = at(0.13 * math.cos(a), 0.15 * math.sin(a), 0.95)
            b.cone(m.leather if k % 2 else m.dark_leather, top, top + Vector((0.07 * math.cos(a) - 0.04 * wind, 0.07 * math.sin(a), -0.25)), 0.068, verts=6)
        b.cone(m.dark_leather, at(0, 0, 0.965), at(0, 0, 1.015), 0.155, verts=16, radius2=0.148)
        b.blob(m.gold, at(0.15, 0, 0.99), (0.022, 0.035, 0.03))
        # The strap of the quiver, from the right shoulder down to the left hip.
        for k in range(6):
            f0, f1 = k / 6, (k + 1) / 6
            q = [at(0.13 + 0.05 * math.sin(f * math.pi), -0.16 + 0.29 * f, 1.35 - 0.36 * f) for f in (f0, f1)]
            b.rod(crimson if UPGRADED else m.dark_leather, q[0], q[1], 0.034 if UPGRADED else 0.026, verts=8)
        b.blob(m.gold, at(0.185, -0.03, 1.19), (0.018, 0.028, 0.028))
        # The cloak: a mantle over the shoulders, and pleats falling from it that the wind runs down.
        b.blob(m.team, at(-0.035, 0, 1.345), (0.15, 0.205, 0.075))
        for s in (-1, 1):
            b.blob(m.team, at(-0.03, 0.155 * s, 1.31), (0.1, 0.085, 0.07))
        n, rows = 13, 8
        for k in range(n):
            y = (k / (n - 1) - 0.5) * 2.0
            pts = []
            for j in range(rows + 1):
                f = j / rows
                wave = math.sin(f * 7.0 - phase * math.tau + y * 1.1) * (0.02 + 0.105 * wind) * f
                side = math.sin(f * 5.0 - phase * math.tau + 0.8) * 0.05 * wind * f + hem * f * f
                out = 0.1 + 0.05 * (1 - y * y) + 0.1 * f + wind * 0.52 * f ** 1.35 + (0.022 if k % 2 else -0.012) * f
                p = at(0, 0, 1.36) + Vector((-out - wave - lean * 0.3 * (1 - f), y * (0.185 + 0.13 * f) + side, -(1.08 - 0.34 * wind - 0.09 * (k % 2) - 0.05 * (k % 3)) * f + 0.06 * wave / 0.09 * f * wind))
                p.z = max(p.z, 0.05)
                pts.append(p)
            for j in range(rows):
                last = j == rows - 1                                                            # each ends in a point
                b.cone(m.team, pts[j], pts[j + 1], 0.034 + 0.0015 * j, verts=8, radius2=0.008 if last else 0.0355 + 0.0015 * j, smooth=True)
                if not last:
                    b.blob(m.team, pts[j + 1], (0.0355 + 0.0015 * j,) * 3)
        # The quiver, slung over the cloak from his left hip to behind his right shoulder.
        low, high = at(-0.265, 0.15, 0.98), at(-0.275, -0.125, 1.46)
        axis = (high - low).normalized()
        b.cone(m.dark_leather, low, high, 0.056, verts=14, radius2=0.08, smooth=True)
        b.blob(m.dark_leather, low, (0.056,) * 3)
        for f in (0.1, 0.55, 0.97):
            p = low + (high - low) * f
            b.cone(m.gold, p - axis * 0.016, p + axis * 0.016, 0.068 + 0.02 * f, verts=14, radius2=0.068 + 0.02 * f)
        b.blob(shade, high, (0.07, 0.07, 0.04))
        for dx, dy, long in ((0.035, 0.0, 0.2), (-0.03, 0.03, 0.17), (-0.025, -0.035, 0.22), (0.01, 0.045, 0.24), (0.02, -0.045, 0.16)):
            base = high + Vector((dx, dy, 0))
            end = base + axis * long + Vector((dx, dy, 0)) * 0.5
            b.rod(m.wood, base - axis * 0.05, end, 0.009, verts=6)
            b.cone(fletch, end - axis * 0.1, end + axis * 0.015, 0.012, verts=4, radius2=0.034)
        # The head: a hood drawn deep round a pale face, its point falling back; a lock of fair hair.
        hd = at(0.02, 0, 1.56)
        tilt = Euler((0.0, lean * 0.4 + nod, twist * 0.3)).to_quaternion()

        def on(x, y, z):
            p = Vector((x, y, z))
            p.rotate(tilt)
            return hd + p

        b.cone(m.skin, at(0.0, 0, 1.36), hd, 0.052, verts=10, radius2=0.052)
        b.blob(m.team, on(-0.035, 0, 0.025), (0.125, 0.12, 0.14))
        b.cone(m.team, on(-0.07, 0, 0.07), on(-0.25 - 0.06 * wind, 0.02 * math.sin(phase * math.tau), -0.07 + 0.09 * wind), 0.1, verts=12, smooth=True)
        b.blob(shade, on(0.03, 0, 0.0), (0.078, 0.093, 0.115))
        b.blob(m.skin, on(0.062, 0, -0.005), (0.074, 0.076, 0.095))
        rim = [on(0.07 - 0.03 * abs(math.cos(a)), 0.108 * math.cos(a), 0.015 + 0.128 * math.sin(a)) for a in (math.pi * (-0.22 + 1.44 * k / 10) for k in range(11))]
        for p, q in zip(rim, rim[1:]):                                                          # the hood's edge, open round his face
            b.cone(m.team, p, q, 0.024, verts=8, radius2=0.024, smooth=True)
            b.blob(m.team, q, (0.024,) * 3)
        for s in (-1, 1):
            b.cone(hair, on(0.1, 0.02 * s, 0.092), on(0.085, 0.088 * s, -0.01), 0.026, verts=6, radius2=0.017, smooth=True)
            b.cone(hair, on(0.085, 0.088 * s, -0.01), on(0.07, 0.1 * s, -0.17), 0.018, verts=6, smooth=True)
            b.blob(shade, on(0.132, 0.031 * s, 0.01), (0.009, 0.013, 0.013))
        b.blob(m.gold, at(0.135, 0, 1.36), (0.022, 0.03, 0.03))                                 # the cloak's clasp
        up = Vector(bow_up).normalized()
        aim = Vector((1, 0, 0)) - up * up.x if mode == "nocked" or abs(up.z) > 0.8 else Vector((up.z, 0, -up.x))
        if dropped is None:
            bow(grip, up, aim.normalized(), pull, hand if mode == "nocked" else None, twang)
        if mode != "rest":
            fly = (grip + up * 0.03 - hand).normalized() if mode == "nocked" else Vector((0.75, 0.25, -0.35)).normalized()
            tail = hand if mode == "nocked" else hand - fly * 0.12
            tip = tail + fly * ARROW
            b.rod(m.wood, tail, tip, 0.012, verts=6)
            b.cone(head_mat, tip, tip + fly * 0.075, 0.026, verts=6)
            b.cone(fletch, tail + fly * 0.11, tail + fly * 0.01, 0.012, verts=4, radius2=0.036)
        # Arms: long sleeves, bracers, bare hands.
        for s, h in ((1, grip), (-1, hand)):
            sh = at(0.0, 0.185 * s, 1.31)
            far = 0.33 if s < 0 and mode == "nocked" else 0.28                              # his drawing arm's longer than life, to show
            bend = P.ik(sh, h, far, far, (-0.5, 0.7, -0.6) if s > 0 else elbow if mode == "nocked" else (-1.0, -0.6, -0.4))
            reach = bend + (h - bend).normalized() * min((h - bend).length, 0.34)
            tube(m.leather, sh, bend, 0.066, 0.052)
            b.cone(silver, bend.lerp(reach, 0.06), bend.lerp(reach, 0.86), 0.061, verts=14, radius2=0.045, smooth=True)
            b.blob(silver, bend, (0.059,) * 3)                                                    # and a cop at the elbow
            for f, wide in ((0.1, 0.066), (0.84, 0.051)):
                b.cone(m.gold, bend.lerp(reach, f - 0.03), bend.lerp(reach, f + 0.03), wide, verts=14, radius2=wide - 0.002)
            b.blob(m.skin, h, (0.04, 0.038, 0.04))
    with b.rebuild("dropped"), b.under(b.ground):                      # not part of the body: it falls its own way
        if dropped is not None:
            bow(*dropped)


def upright():
    whole.location = (0, 0, 0)
    whole.rotation_euler = (0, 0, 0)


EASE_GRIP, EASE_HAND = Vector((0.26, 0.3, 0.98)), Vector((0.12, -0.26, 0.86))


def stand_pose():
    upright()
    build(EASE_GRIP, EASE_HAND, "rest", bow_up=(-0.3, 0.08, 1.0), feet=((0.1, 0, 0), (-0.09, 0, 0)), wind=0.12, phase=0.2, lean=0.02)


def walk_pose(t):
    """He hardly seems to touch the ground: long low steps on his toes, and one slow rise and fall
    to each of them."""
    upright()
    feet = []
    for lands in (0.0, 0.5):
        k = (t - lands) % 1.0
        if k < GROUND:
            f = k / GROUND
            feet.append((REACH * (1 - 2 * f), 0.0, 0.25 + 0.75 * f * f))
        else:
            f = (k - GROUND) / (1 - GROUND)
            feet.append((-REACH * math.cos(f * math.pi), 0.2 * math.sin(f * math.pi) * (1 - 0.35 * f), 1.0 - 0.75 * f))
    rise = 0.5 - 0.5 * math.cos(2 * (t - 0.06) * math.tau)
    sway = math.sin(t * math.tau)
    build(EASE_GRIP + Vector((0.02 - 0.05 * sway, 0.02, 0.08)), EASE_HAND + Vector((-0.08 + 0.16 * sway, 0.0, 0.12 + 0.03 * sway)), "rest", bow_up=(-0.75, 0.12, 0.85),
          feet=feet, lift=-0.035 + 0.05 * rise, lean=0.2, twist=0.07 * sway, wind=0.8, phase=t, hem=0.03 * sway)


FEET = ((0.27, 0, 0), (-0.27, 0, 0.1))
PUSH = ((0.27, 0, 0), (-0.25, 0, 0.75))      # up on the ball of his back foot
SIT = ((0.27, 0, 0.12), (-0.27, 0, 0))       # weight on the back foot
BACK = (-1.0, -0.25, 0.42)                   # his elbow, up and out behind him
SHOTS = [
    # after: loosed, flung open, sinking, to the quiver, arrow out
    dict(grip=Vector((0.68, 0.1, 1.35)), hand=Vector((-0.5, -0.2, 1.5)), mode="rest", bow_up=(0.1, 0, 1), lean=0.02, twist=-1.0, shift=0.04, wind=0.5, phase=0.1, hem=-0.05, pull=-0.45, twang=0.17, feet=FEET),
    dict(grip=Vector((0.76, 0.16, 1.26)), hand=Vector((-0.62, -0.36, 1.36)), mode="rest", bow_up=(0.5, 0.05, 1), lean=0.13, twist=-0.9, shift=0.11, wind=0.7, phase=0.3, hem=-0.07, pull=0.12, twang=-0.08, feet=PUSH),
    dict(grip=Vector((0.62, 0.24, 1.06)), hand=Vector((-0.4, -0.44, 1.26)), mode="rest", bow_up=(0.55, 0.15, 1), lean=0.14, twist=-0.4, shift=0.09, wind=0.42, phase=0.5, lift=-0.04, feet=PUSH),
    dict(grip=Vector((0.46, 0.3, 0.98)), hand=Vector((-0.2, -0.24, 1.66)), mode="rest", bow_up=(0.35, 0.3, 1), lean=0.06, twist=0.1, nod=0.1, shift=0.04, wind=0.2, phase=0.65, lift=-0.05, feet=FEET),
    dict(grip=Vector((0.42, 0.24, 0.98)), hand=Vector((0.06, -0.3, 1.72)), mode="carry", bow_up=(0.2, 0.35, 1), lean=0.08, twist=0.3, nod=0.16, shift=0.03, wind=0.14, phase=0.8, lift=-0.07, feet=FEET),
    # before: nocked low, lifting, heaving it back, nearly there, full draw, and held there, straining
    dict(grip=Vector((0.46, 0.12, 0.98)), hand=Vector((0.24, -0.04, 1.1)), mode="nocked", bow_up=(0.42, 0.25, 0.95), lean=0.12, twist=0.12, nod=0.18, shift=0.05, wind=0.1, phase=0.9, lift=-0.09, feet=FEET),
    dict(grip=Vector((0.58, 0.1, 1.5)), hand=Vector((0.3, -0.05, 1.42)), mode="nocked", bow_up=(-0.25, 0.1, 1), lean=0.03, twist=-0.2, shift=0.04, wind=0.12, phase=1.0, lift=-0.03, pull=0.15, elbow=(-0.6, -1.0, 0.3), feet=FEET),
    dict(grip=Vector((0.61, 0.08, 1.52)), hand=Vector((0.06, -0.1, 1.48)), mode="nocked", bow_up=(-0.2, 0, 1), lean=-0.06, twist=-0.65, nod=-0.05, shift=-0.03, wind=0.16, phase=1.1, pull=0.55, elbow=(-0.8, -0.9, 0.5), feet=SIT),
    dict(grip=Vector((0.62, 0.07, 1.42)), hand=Vector((-0.12, -0.13, 1.47)), mode="nocked", bow_up=(-0.04, 0, 1), lean=-0.12, twist=-0.95, shift=-0.08, wind=0.16, phase=1.2, pull=0.8, elbow=BACK, feet=SIT),
    dict(grip=Vector((0.6, 0.06, 1.37)), hand=Vector((-0.2, -0.15, 1.47)), mode="nocked", lean=-0.17, twist=-1.12, shift=-0.13, wind=0.14, phase=1.3, pull=0.94, lift=-0.03, elbow=BACK, feet=SIT),
    dict(grip=Vector((0.6, 0.06, 1.37)), hand=Vector((-0.23, -0.16, 1.47)), mode="nocked", lean=-0.2, twist=-1.18, shift=-0.15, wind=0.14, phase=1.36, pull=1.0, lift=-0.04, elbow=BACK, feet=SIT),
    dict(grip=Vector((0.6, 0.06, 1.375)), hand=Vector((-0.245, -0.16, 1.467)), mode="nocked", lean=-0.215, twist=-1.2, shift=-0.16, wind=0.15, phase=1.42, pull=1.03, lift=-0.045, elbow=BACK, feet=SIT),
]


def attack_pose(t):
    upright()
    build(**{"lift": -0.02, **SHOTS[min(int(t * 12 + 0.5), 11)]})


HALF = 0.72     # half his bow


def knelt(k, bow_down, nod, wind=0.1, phase=0.2, **more):
    """k: 0 on his feet, 1 on his right knee. bow_down: his bow stood on the ground in front of him, his hand on it."""
    front, rear = Vector((0.1, 0, 0)).lerp(Vector((0.34, 0, 0)), k), Vector((-0.09, 0, 0)).lerp(Vector((-0.34, 0, 1.2)), k)
    drop = -0.4 * k
    build(EASE_GRIP.lerp(Vector((0.46, 0.13, HALF - 0.02 - drop)), bow_down), EASE_HAND.lerp(Vector((0.3, -0.13, 0.62 - drop * 0.9)), k), "rest",
          bow_up=Vector((-0.3, 0.08, 1.0)).lerp(Vector((0.0, 0.0, 1.0)), bow_down), feet=(tuple(front), tuple(rear)), lift=drop, lean=0.02 + 0.2 * nod, nod=0.3 * nod, wind=wind, phase=phase, **more)


def kneel_pose(t):
    upright()
    k, bow_down, nod = P.keyframes([(0.0, 0.0, 0.0, 0.0), (0.3, 0.05, 1.0, 0.1), (0.72, 1.0, 1.0, 0.5), (1.0, 1.0, 1.0, 1.0)], t)
    knelt(k, bow_down, nod, phase=0.2 + 0.5 * t)


def death_pose(t, facing=0):
    """The shot goes out of him: the bow slips from his hand, his knees go, and he falls back full length
    with his arms thrown wide and the cloak spread under him. The bow lies beside him."""
    whole.location, whole.rotation_euler = (0, 0, 0), (0, 0, 0)
    tip, gone, fling = P.drop(t)
    wind = P.keyframes([(0.0, 0.2), (0.12, 0.05), (0.35, 0.35), (0.55, 0.55), (0.66, 0.0), (0.76, 0.16), (0.88, 0.02), (1.0, 0.04)], t)[0]
    spread = min(tip / 1.5, 1.0)
    f = min(fling, 1.15)
    build(Vector((0.4, 0.3, 1.1)).lerp(Vector((0.02, 0.72, 1.52)), f), Vector((0.24, -0.12, 1.15)).lerp(Vector((0.04, -0.72, 1.3)), f), "rest",
          feet=((0.1 - 0.42 * gone * (1 - spread) + 0.12 * spread, 0.02 + 0.2 * spread, 0.6 * gone * (1 - spread)),
                (-0.1 - 0.3 * gone * (1 - spread) + 0.1 * spread, 0.02, 0.5 * gone * (1 - spread))),
          lift=-0.24 * gone * (1 - 0.75 * spread), lean=0.12 * gone * (1 - spread) - 0.06 * spread, nod=-0.2 * fling, wind=wind, phase=t * 0.8, hem=0.12 * spread,
          dropped=loose_bow(t, facing) if t > 0.05 else None)
    P.topple(b, facing, tip, lift=0.2, slide=0.72)


def loose_bow(t, facing):
    grip, up = P.let_go(t, facing, (0.4, 0.3, 1.1), (-0.3, 0.1, 1.0), 0.65, 0.65, when=0.05, down=0.42, out=0.6, along=0.3)
    flat = Vector((0, 0, 1)).cross(up)
    aim = flat.normalized() if flat.length > 0.35 else Vector((1, 0, 0)) - up * up.x
    return grip, up, aim.normalized()


death_pose.per_facing = True

print("WALK_STRIDE", STRIDE)
ONLY = sys.argv[sys.argv.index("--only") + 1] if "--only" in sys.argv else ""
if ONLY not in ("", "still"):
    C.setup_stage(look_at=(0.0, 0.0, P.LOOK), ortho_scale=P.SPAN)       # (P.render does this for the still)
if ONLY in ("", "still"):
    stand_pose()
    P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
if ONLY in ("", "walk"):
    P.render_anim(b, NAME + "_walk", 12, walk_pose)
if ONLY in ("", "attack"):
    P.render_anim(b, NAME + "_attack", 12, attack_pose)
if ONLY in ("", "death"):
    P.render_anim(b, NAME + "_death", 8, death_pose)
if ONLY in ("", "kneel"):
    if hasattr(C, "shoot_sheet"):
        C.shoot_sheet(b, NAME + "_kneel", 24, kneel_pose, 256, 6, P.SPAN, P.LOOK, 4, os.path.join(P.ROOT, "assets", "units"))
    else:
        P.render_sheet(b, NAME + "_kneel", 24, kneel_pose, 256, 6, 4)
print("DONE")
