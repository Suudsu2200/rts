"""Wildfire: a flame elemental the Horde's priests call up out of the pit. A hunched figure of
living fire with no legs, its lower body a whirl of flame licking up from a burning knot of
embers. A white-hot core glows in its chest; tongues of flame stream up off its head and
shoulders, its long arms burn down to clawed hands of fire. An iron collar and wrist shackles
in team colour bind it to its masters.

Renders the standing sprite plus two animations:
  wildfire_walk    8 frames: it drifts, the flames flickering and streaming back.
  wildfire_attack  6 frames: it draws a fist back, gathering fire, and hurls it (t = HIT).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/wildfire.py [-- --still]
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
core = C.material("wf_core", (1.0, 0.9, 0.6), emit=1.6)
hot = C.material("wf_hot", (1.0, 0.55, 0.08), emit=0.7)
flame = C.material("wf_flame", (0.9, 0.22, 0.02), emit=0.45)
deep = C.material("wf_deep", (0.5, 0.05, 0.01), emit=0.3)
ember = C.material("wf_ember", (0.12, 0.04, 0.02), rough=0.9)
b = C.Builder("wildfire")
HIT = 0.5


def tongue(base, up, length, width, t, k, mat=flame):
    """A flame tongue from `base` streaming along `up`, flickering with t."""
    wob = Vector((0.04 * math.sin(t * math.tau * 2 + k * 1.7), 0.04 * math.cos(t * math.tau * 2 + k * 2.3), 0))
    mid = base + up * length * 0.5 + wob
    tip = base + up * length + wob * 2.0
    b.cone(mat, base, mid, width, verts=7, radius2=width * 0.6)
    b.cone(mat, mid, tip, width * 0.6, verts=6)


def build(t=0.0, lean=0.0, rise=0.0, l_hand=None, r_hand=None, glow=0.0):
    """t flickers the flames (0..1, a loop), lean tips it forward, rise lifts it; glow swells
    the fire gathering in the right hand."""
    with b.rebuild("all"):
        z0 = 0.35 + rise
        back = Vector((-0.45 - 0.4 * lean, 0, 1.0)).normalized()  # flames stream back as it moves
        # The whirl of flame it rides on, from a knot of embers.
        b.blob(ember, Vector((-0.02, 0, z0 - 0.18)), (0.12, 0.12, 0.06))
        for k in range(9):
            ang = k / 9 * math.tau + t * math.tau * 0.5
            base = Vector((math.cos(ang) * 0.12, math.sin(ang) * 0.12, z0 - 0.15))
            tongue(base, (Vector((math.cos(ang) * 0.3, math.sin(ang) * 0.3, 1.0)).normalized() + back * 0.4).normalized(),
                   0.42 + 0.08 * ((k * 5) % 3), 0.08, t, k, deep if k % 3 == 0 else flame)
        # The body: a tapering column of fire, a white-hot heart in the chest.
        chest = Vector((0.08 * lean, 0, z0 + 0.62))
        b.cone(flame, Vector((0.0, 0, z0 + 0.1)), chest, 0.12, verts=12, radius2=0.2, smooth=True)
        b.blob(hot, chest, (0.17, 0.21, 0.16))
        b.blob(core, chest + Vector((0.08, 0, 0.0)), (0.08, 0.08, 0.08))
        # Team iron collar.
        b.ring(m.team, chest + Vector((0.0, 0, 0.14)), 0.15, 0.03)
        # Head: a skull-like knot of flame with two white eyes, a crest of tongues streaming back.
        head = chest + Vector((0.1 + 0.08 * lean, 0, 0.3 - 0.05 * lean))
        b.blob(hot, head, (0.12, 0.1, 0.12))
        for s in (-1, 1):
            b.blob(core, head + Vector((0.1, 0.045 * s, 0.01)), (0.025, 0.022, 0.02))
        for k in range(6):
            off = Vector((-0.04, (k - 2.5) * 0.04, 0.06))
            tongue(head + off, (back + Vector((0, 0, 0.6))).normalized(), 0.3 + 0.05 * (k % 2), 0.05, t, k + 20)
        for s in (-1, 1):  # shoulder flames
            sh = chest + Vector((0.0, 0.19 * s, 0.08))
            tongue(sh, (back + Vector((0, 0.3 * s, 0.4))).normalized(), 0.28, 0.07, t, s + 30)
        # Arms of fire, clawed hands, team shackles.
        for s, hand in ((1, l_hand), (-1, r_hand)):
            shoulder = chest + Vector((0.0, 0.2 * s, 0.05))
            hand = Vector(hand if hand is not None else (0.22, 0.3 * s, z0 + 0.35))
            elbow = P.ik(shoulder, hand, 0.28, 0.28, (-0.5, 0.6 * s, -0.2))
            b.rod(flame, shoulder, elbow, 0.05, verts=8)
            b.rod(flame, elbow, hand, 0.04, verts=8)
            b.ring(m.team, elbow.lerp(hand, 0.7), 0.05, 0.015, axis="X")
            b.blob(hot, hand, (0.06, 0.06, 0.06))
            d = (hand - elbow).normalized()
            for j in (-1, 0, 1):
                b.cone(hot, hand, hand + d * 0.12 + Vector((0, 0.04 * j, 0.02)), 0.018, verts=5)
        if glow > 0.0:  # the fireball swelling in the right hand
            b.blob(core, Vector(r_hand), (0.06 + 0.1 * glow,) * 3)
            b.blob(flame, Vector(r_hand), (0.1 + 0.13 * glow,) * 3)


def stand_pose():
    build(t=0.1)


def walk_pose(t):
    a = t * math.tau
    build(t=t, lean=0.4, rise=0.05 * math.sin(a),
          l_hand=(0.0 + 0.08 * math.sin(a), 0.34, 0.6), r_hand=(0.0 - 0.08 * math.sin(a), -0.34, 0.6))


def attack_pose(t):
    draw, glow, lean = P.keyframes([
        (0.0, 0.0, 0.0, 0.1),
        (0.35, 1.0, 1.0, -0.1),
        (HIT, -0.8, 0.3, 0.5),
        (0.75, -0.4, 0.0, 0.3),
        (1.0, 0.0, 0.0, 0.1),
    ], t)
    rh = (0.2 - 0.3 * max(draw, 0) + 0.35 * max(-draw, 0), -0.32, 0.95 + 0.2 * max(draw, 0) - 0.1 * max(-draw, 0))
    build(t=t, lean=lean, l_hand=(0.25, 0.32, 0.65), r_hand=rh, glow=glow)


def death_pose(t, facing=0):
    """It burns itself up: throws its arms wide and blazes twice as high, then there's nothing left to
    burn, and it falls in on its knot of embers."""
    s, z, wide, lean = P.keyframes([(0.0, 1.0, 0.0, 0.0, 0.0), (0.14, 0.9, -0.08, -0.4, 0.5), (0.3, 1.28, 0.2, 1.0, -0.5), (0.42, 1.34, 0.24, 1.1, -0.6), (0.58, 0.85, 0.05, 0.6, 0.0), (0.74, 0.45, -0.05, 0.0, 0.2), (0.88, 0.24, -0.08, 0.0, 0.0), (1.0, 0.12, -0.1, 0.0, 0.0)], t)
    build(t=(t * 2) % 1.0, lean=lean, rise=z, l_hand=(0.12, 0.3 + 0.24 * wide, 0.75 + 0.5 * wide + z), r_hand=(0.12, -0.3 - 0.24 * wide, 0.75 + 0.5 * wide + z))
    P.shrink(b, "all", (0.0, 0.0, 0.12), s)


death_pose.per_facing = True


stand_pose()
P.render(b, "wildfire")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "wildfire_walk", 8, walk_pose)
P.render_anim(b, "wildfire_attack", 6, attack_pose)
P.render_anim(b, "wildfire_death", 9, death_pose)
print("DONE")
