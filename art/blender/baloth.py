"""Baloth: a towering demon called up by the Forbidden Rite. Hunched under a vast ragged hooded
cloak of black-violet with a team-coloured mantle and trim, great curling horns thrusting out of
the hood over glowing violet eyes, huge bare arms of dark crimson hide ending in long claws, cloven
hooves under the hem, and bands of arcane fire wheeling round it with motes orbiting.

Renders the standing sprite plus two animations:
  baloth_walk    8 frames: a slow, heavy lumber. It rolls from side to side, the hem swinging,
                 the arms swaying low, the arcane bands turning.
  baloth_attack  8 frames: it rears up with both fists high, the arcane fire gathering round
                 them, and hammers them into the ground in front (at t = 0.55).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/baloth.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
cloak = C.material("baloth_cloak", (0.018, 0.008, 0.03), rough=0.85)
cloak_in = C.material("baloth_cloak_in", (0.006, 0.002, 0.01), rough=0.9)
hide = C.material("baloth_hide", (0.12, 0.012, 0.018), rough=0.5)
hide_dark = C.material("baloth_hide_dark", (0.03, 0.006, 0.01), rough=0.55)
horn = C.material("baloth_horn", (0.5, 0.42, 0.32), rough=0.45)
horn_tip = C.material("baloth_horn_tip", (0.03, 0.025, 0.02), rough=0.4)
eye = C.material("baloth_eye", (0.85, 0.4, 1.0), rough=0.2, emit=1.5)
arcane = C.material("arcane", (0.45, 0.08, 1.0), rough=0.2, emit=1.2)
arcane_hot = C.material("arcane_hot", (0.85, 0.6, 1.0), rough=0.1, emit=1.4)
claw = C.material("baloth_claw", (0.06, 0.05, 0.05), rough=0.35)

b = C.Builder("baloth")
body = b.pivot("body", (0.0, 0.0, 0.0))
TOP = 2.05  # the hood's crown


def build(lean=0.0, roll=0.0, hem_swing=0.0, l_hand=None, r_hand=None, feet=(0.0, 0.0), spin=0.0,
          glow=1.0, fist_glow=0.0):
    """The whole demon, rebuilt for each pose. lean tips it forward (radians), roll sways it
    side to side; hands are where the fists are; feet are each hoof's forward offset; spin
    turns the arcane bands; fist_glow lights fire round the fists."""
    with b.rebuild("all"), b.under(body):
        def at(x, y, z):  # a point on the body, leaned forward and rolled about the hips
            p = Vector((x, y, z - 0.9))
            p.rotate(Vector((roll, lean, 0.0)).to_track_quat("Z", "Y") if False else _rot(lean, roll))
            return p + Vector((0.0, 0.0, 0.9))

        # Hooves and shaggy shins under the hem.
        for s, f in ((1, feet[0]), (-1, feet[1])):
            y = 0.2 * s
            b.cone(hide_dark, (f, y, 0.0), (f + 0.02, y, 0.3), 0.11, verts=12, radius2=0.08)
            b.box(horn_tip, (f + 0.06, y + 0.035, 0.04), (0.14, 0.06, 0.08), bevel=0.02)
            b.box(horn_tip, (f + 0.06, y - 0.035, 0.04), (0.14, 0.06, 0.08), bevel=0.02)
        # The cloak: a great flared bell from the shoulders to the ground, its hem swinging.
        hem = Vector((-0.06 + hem_swing * 0.1, hem_swing * 0.06, 0.12))
        b.cone(cloak, hem, at(0.0, 0.0, 1.62), 0.5, verts=32, radius2=0.36, smooth=True)
        b.ring(m.team, hem + Vector((0, 0, 0.02)), 0.485, 0.035, axis="Z")         # team hem
        for k in range(10):  # ragged points along the hem
            a = k / 10 * math.tau
            p = hem + Vector((math.cos(a) * 0.43, math.sin(a) * 0.43, 0.0))
            b.cone(cloak, p, p + Vector((math.cos(a) * 0.08, math.sin(a) * 0.08, -0.12)), 0.09, verts=6)
        b.box(cloak_in, at(0.48, 0.0, 0.8), (0.04, 0.28, 1.1), bevel=0.02, rot=(0, -0.28 - lean, 0))  # opening
        # Hunched shoulders, a team mantle, the chest showing between.
        b.blob(cloak, at(0.0, 0.0, 1.62), (0.42, 0.58, 0.32))
        b.blob(m.team, at(-0.02, 0.0, 1.72), (0.4, 0.6, 0.16))
        b.blob(hide, at(0.3, 0.0, 1.42), (0.16, 0.24, 0.2))
        for k in range(3):  # glowing rune scars on the chest
            b.box(arcane, at(0.45, -0.1 + 0.1 * k, 1.42), (0.02, 0.025, 0.14), bevel=0.0, rot=(0, -0.3, 0))
        # Hood thrust forward, darkness inside, two burning eyes, great curling horns.
        hood = at(0.22, 0.0, 1.86)
        b.blob(cloak, hood, (0.3, 0.3, 0.3))
        b.blob(cloak, hood + Vector((-0.12, 0.0, 0.16)), (0.2, 0.22, 0.22))        # peak
        b.blob(cloak_in, hood + Vector((0.16, 0.0, -0.04)), (0.18, 0.22, 0.2))
        for s in (-1, 1):
            b.blob(eye, hood + Vector((0.32, 0.08 * s, -0.01)), (0.03, 0.035, 0.02))
            prev = hood + Vector((0.0, 0.2 * s, 0.14))
            for k in range(1, 8):  # out, up, then forward: a ram's sweep
                a = k / 7
                p = hood + Vector((0.05 + 0.35 * math.sin(a * 2.4) - 0.1 * a, s * (0.2 + 0.4 * a), 0.14 + 0.38 * math.sin(a * 1.9)))
                b.rod(horn if k < 6 else horn_tip, prev, p, (0.085 - 0.01 * k), verts=10)
                prev = p
        # Arms: huge bare hide, elbows out, clawed hands.
        for s, hand in ((1, l_hand), (-1, r_hand)):
            sh = at(0.06, 0.52 * s, 1.6)
            hand = Vector(hand)
            elbow = P.ik(sh, hand, 0.55, 0.55, (-0.6, 0.9 * s, -0.2))
            b.blob(hide, sh, (0.2, 0.2, 0.2))
            b.rod(hide, sh, elbow, 0.14, verts=16)
            b.blob(hide, elbow, (0.14, 0.14, 0.14))
            b.rod(hide, elbow, hand, 0.13, verts=16)
            b.box(cloak, (sh + elbow) / 2 + Vector((0, 0.03 * s, 0.05)), (0.36, 0.2, 0.14), bevel=0.06)  # torn sleeve
            b.blob(hide_dark, hand, (0.16, 0.15, 0.13))
            d = (hand - elbow).normalized()
            for k in (-1, 0, 1):
                side = d.cross(Vector((0, 0, 1))).normalized()
                tip = hand + d * 0.22 + side * 0.08 * k
                b.cone(claw, hand + d * 0.08 + side * 0.07 * k, tip, 0.035, verts=6)
            if fist_glow > 0.0:
                b.blob(arcane_hot, hand, (0.2 * fist_glow, 0.2 * fist_glow, 0.2 * fist_glow))
        # Arcane bands: three tilted broken rings of fire wheeling round it, with motes.
        for k in range(3):
            z = 0.55 + 0.5 * k
            r = 0.78 - 0.08 * k
            tilt = (0.25 if k % 2 else -0.2) * glow
            turn = spin * math.tau * (1 if k % 2 == 0 else -1) + k * 2.0
            for j in range(9):  # an arc of beads makes a broken band
                a = turn + j * 0.22
                p = Vector((math.cos(a) * r, math.sin(a) * r, z + math.sin(a) * tilt * r))
                size = 0.04 * (1.0 - j / 11) * glow
                b.blob(arcane if j > 1 else arcane_hot, p, (size * 1.6, size * 1.6, size))
        for j in range(5):
            a = spin * math.tau * 1.5 + j * math.tau / 5
            b.blob(arcane_hot, (math.cos(a) * 0.9, math.sin(a) * 0.9, 1.0 + 0.6 * math.sin(a * 2 + j)), (0.024,) * 3)


def _rot(lean, roll):
    from mathutils import Euler
    return Euler((roll, lean, 0.0)).to_quaternion()


L_REST = Vector((0.35, 0.68, 0.75))
R_REST = Vector((0.35, -0.68, 0.75))


def stand_pose():
    build(lean=0.25, l_hand=L_REST, r_hand=R_REST)


def walk_pose(t):
    """The lumber: weight rolls onto each leg in turn, the free hoof steps, the arms swing low
    in counterpoint and the hem swings after."""
    a = t * math.tau
    roll = 0.07 * math.sin(a)
    feet = (0.22 * math.sin(a), -0.22 * math.sin(a))
    swing = 0.25 * math.sin(a)
    build(lean=0.3 + 0.03 * math.sin(2 * a), roll=roll, hem_swing=math.sin(a - 0.8),
          l_hand=L_REST + Vector((-swing, 0, 0.05 * math.cos(a))),
          r_hand=R_REST + Vector((swing, 0, -0.05 * math.cos(a))),
          feet=feet, spin=t)


def attack_pose(t):
    """Rear up with both fists high and burning, then hammer them down (lands at t = 0.55)."""
    lift, lean, glow = P.keyframes([
        (0.0, 0.0, 0.25, 0.0),
        (0.35, 1.0, -0.12, 0.8),   # reared back, fists high
        (0.55, -1.0, 0.55, 1.3),   # slammed into the ground in front
        (0.75, -0.8, 0.5, 0.6),
        (1.0, 0.0, 0.25, 0.0),
    ], t)
    up = max(lift, 0.0)
    down = max(-lift, 0.0)
    hi = Vector((0.1, 0.0, 2.55))
    low = Vector((1.05, 0.0, 0.12))
    for_l = L_REST.lerp(hi + Vector((0, 0.22, 0)), up).lerp(low + Vector((0, 0.2, 0)), down)
    for_r = R_REST.lerp(hi + Vector((0, -0.22, 0)), up).lerp(low + Vector((0, -0.2, 0)), down)
    build(lean=lean, l_hand=for_l, r_hand=for_r, spin=t * 0.5, fist_glow=glow, glow=1.0 + 0.3 * glow)


stand_pose()
P.render(b, "baloth")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "baloth_walk", 8, walk_pose)
P.render_anim(b, "baloth_attack", 8, attack_pose)
print("DONE")
