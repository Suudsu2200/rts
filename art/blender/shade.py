"""Shade: a wraith of living shadow bound to the Horde. A tall, hunched, hooded shape of
tattered black cloth with no legs, its robe trailing into wisps, a violet glow burning in the
hood's depths for eyes, long thin clawed arms of shadow, a team-colour mantle torn to strips and
chains of soul-binding hanging from its wrists.

It drifts, so the walk is a glide. Renders the standing sprite plus two animations:
  shade_walk    8 frames: it glides, the hem rippling and trailing, the claws drifting.
  shade_attack  6 frames: it rears up, then rakes both claws down through its foe (t = HIT).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/shade.py [-- --still]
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
b = C.Builder("shade")
HIT = 0.5


def build(t=0.0, lean=0.0, rise=0.0, l_hand=None, r_hand=None):
    """t ripples the hem (0..1, a loop), lean tips it forward, rise lifts it."""
    with b.rebuild("all"):
        z0 = 0.38 + rise
        a = t * math.tau
        # The robe: stacked, narrowing blobs, the hem trailing out behind in wisps.
        top = Vector((0.1 * lean, 0.0, z0 + 0.85))
        b.cone(m.shadow, Vector((-0.06, 0.0, z0 + 0.05)), top, 0.24, verts=16, radius2=0.12, smooth=True)
        # Tattered strips hanging round the hem, glowing violet at their frayed ends.
        for k in range(14):
            ang = k / 14 * math.tau
            r = 0.23
            p0 = Vector((math.cos(ang) * r - 0.06, math.sin(ang) * r, z0 + 0.15))
            p1 = p0 + Vector((math.cos(ang) * 0.07 - 0.08, math.sin(ang) * 0.07, -0.3 - 0.1 * ((k * 7) % 3) + 0.04 * math.sin(a + k)))
            b.cone(m.shadow, p0, p1, 0.05, verts=5)
            if k % 2 == 0:
                b.blob(m.shadow_edge, p1, (0.025,) * 3)
        b.blob(m.violet, Vector((-0.06, 0.0, z0 - 0.25)), (0.12, 0.12, 0.02))  # an eerie light beneath it
        for k in range(9):
            ang = k / 9 * math.tau
            r = 0.22
            base = Vector((math.cos(ang) * r - 0.04, math.sin(ang) * r, z0 + 0.12))
            trail = Vector((-0.2 - 0.1 * math.cos(ang), 0.0, -0.05)) + Vector((0, 0.05 * math.sin(a + k), -0.1 - 0.06 * math.sin(a * 1 + k * 1.3)))
            b.cone(m.shadow if k % 3 else m.shadow_edge, base, base + trail, 0.08, verts=6)
        # Team mantle torn to strips over the shoulders.
        sh = Vector((0.05 * lean, 0.0, z0 + 0.82))
        b.blob(m.team, sh, (0.18, 0.25, 0.07))
        for k in range(6):
            y = (k - 2.5) * 0.08
            b.box(m.team, sh + Vector((-0.08, y, -0.16 - 0.04 * (k % 2) + 0.02 * math.sin(a + k))), (0.025, 0.06, 0.28), bevel=0.01)
        # The hood, a hollow of darkness with two violet eyes.
        hood = sh + Vector((0.1 + 0.1 * lean, 0.0, 0.2 - 0.05 * lean))
        b.blob(m.shadow, hood, (0.17, 0.15, 0.17))
        b.cone(m.shadow, hood + Vector((-0.05, 0, 0.1)), hood + Vector((-0.22, 0, 0.25)), 0.09, verts=8)  # hood's point
        b.blob(m.soot, hood + Vector((0.1, 0, -0.02)), (0.08, 0.1, 0.1))
        for s in (-1, 1):
            b.blob(m.violet, hood + Vector((0.15, 0.05 * s, 0.0)), (0.035, 0.03, 0.022))
        # Long arms of shadow with three long claws, a broken chain from each wrist.
        for s, hand in ((1, l_hand), (-1, r_hand)):
            shoulder = sh + Vector((0.0, 0.2 * s, -0.02))
            hand = Vector(hand if hand is not None else (0.3, 0.32 * s, z0 + 0.35))
            elbow = P.ik(shoulder, hand, 0.33, 0.33, (-0.5, 0.6 * s, -0.2))
            b.rod(m.shadow, shoulder, elbow, 0.045, verts=8)
            b.rod(m.shadow, elbow, hand, 0.035, verts=8)
            d = (hand - elbow).normalized()
            for j in (-1, 0, 1):
                tip = hand + d * 0.2 + Vector((0, 0.05 * j, -0.03))
                b.cone(m.shadow_edge, hand, tip, 0.016, verts=5)
            for k in range(3):
                b.ring(m.iron, hand - d * (0.06 + 0.05 * k) - Vector((0, 0, 0.04 * k)), 0.022, 0.007, axis="X" if k % 2 else "Y")
        b.blob(m.violet, Vector((0.0, 0.0, z0 + 0.5)), (0.04, 0.04, 0.04))  # the bound soul glowing inside


def stand_pose():
    build(t=0.1)


def walk_pose(t):
    a = t * math.tau
    build(t=t, lean=0.35, rise=0.04 * math.sin(a),
          l_hand=(0.05 + 0.08 * math.sin(a), 0.36, 0.55), r_hand=(0.05 - 0.08 * math.sin(a), -0.36, 0.55))


def attack_pose(t):
    rise, lean, up = P.keyframes([
        (0.0, 0.0, 0.2, 0.0),
        (0.3, 0.12, -0.1, 1.0),
        (HIT, 0.0, 0.6, -0.6),
        (0.75, 0.0, 0.4, -0.3),
        (1.0, 0.0, 0.2, 0.0),
    ], t)
    hz = 0.65 + 0.7 * up
    hx = 0.35 + 0.2 * max(-up, 0.0) - 0.15 * max(up, 0.0)
    build(t=t, lean=lean, rise=rise, l_hand=(hx, 0.22, hz), r_hand=(hx, -0.22, hz + 0.05))


stand_pose()
P.render(b, "shade")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "shade_walk", 8, walk_pose)
P.render_anim(b, "shade_attack", 6, attack_pose)
print("DONE")
