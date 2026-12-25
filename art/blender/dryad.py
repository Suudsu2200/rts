"""Dryad: a tall, willowy woman of living wood. Smooth bark skin with glowing teal veins, a long
mane of team-coloured leaves falling down her back, a skirt of overlapping moss-green leaves and
hanging vines, and a long thorn spear of pale living wood with a glowing tip.

Renders the standing sprite plus three animations:
  dryad_walk    8 frames: a light, gliding walk, the leaf skirt swaying, the spear held upright.
  dryad_attack  6 frames: she draws the spear back over her shoulder and hurls it (it leaves her
                hand at t = HIT); a new spear grows back into her hand from a twist of vine.
  dryad_cast    8 frames: Entangle. She sweeps both arms up, then drives them down, glowing
                roots bursting up round her feet as the spell is released (t = 0.6).

With --upgraded (the Hollow's Briarthorn) red briar roses bloom in her hair, the spear is wound
with thorny red briar and tipped with a rose; the sheets are named dryad_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/dryad.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "dryad_up" if UPGRADED else "dryad"
C.reset_scene()
m = F.Mats()
spear_wood = C.material("spear_wood", (0.5, 0.42, 0.28), rough=0.6)
b = C.Builder("dryad")
HIP_Z, KNEE_Z = 0.9, 0.5
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.45


def thigh(y):
    b.rod(m.skin_wood, (0.0, y, HIP_Z), (0.0, y, KNEE_Z), 0.065, verts=12)


def shin(y):
    b.blob(m.skin_wood, (0.0, y, KNEE_Z), (0.06,) * 3)
    b.rod(m.skin_wood, (0.0, y, KNEE_Z), (0.0, y, 0.08), 0.05, verts=12)
    b.blob(m.bark, (0.05, y, 0.04), (0.11, 0.05, 0.04))  # root-like feet
    b.cone(m.bark, (0.1, y, 0.03), (0.2, y + 0.02, 0.0), 0.02, verts=5)


hips, knees = P.leg_rig(b, body, 0.09, HIP_Z, KNEE_Z, thigh, shin)

with b.under(body):
    # Slender torso of smooth bark with glowing veins.
    b.blob(m.skin_wood, (0.0, 0.0, 1.05), (0.13, 0.17, 0.15))
    b.blob(m.skin_wood, (0.01, 0.0, 1.27), (0.14, 0.2, 0.16))
    b.blob(m.skin_wood, (0.0, 0.0, 1.42), (0.11, 0.22, 0.07))   # shoulders
    for s in (-1, 1):
        b.rod(m.glow, (0.12, 0.06 * s, 0.98), (0.14, 0.1 * s, 1.3), 0.008, verts=5)
    b.blob(m.leaf, (0.1, 0.0, 1.27), (0.06, 0.18, 0.08))         # leaf bodice
    # Leaf skirt: overlapping leaves round the hips, vines trailing.
    for k in range(12):
        a = k / 12 * math.tau
        p = Vector((math.cos(a) * 0.16, math.sin(a) * 0.16, 0.8))
        b.blob(m.leaf if k % 3 else m.moss_light, p, (0.09, 0.07, 0.2), rot=(math.sin(a) * 0.4, -math.cos(a) * 0.4, a))
    for k in range(4):
        a = k / 4 * math.tau + 0.4
        b.rod(m.leaf, (math.cos(a) * 0.15, math.sin(a) * 0.15, 0.85), (math.cos(a) * 0.19, math.sin(a) * 0.19, 0.45), 0.012, verts=5)
    # Neck, face, the long leaf mane (team) and a few roses with Briarthorn.
    b.rod(m.skin_wood, (0.0, 0.0, 1.44), (0.01, 0.0, 1.55), 0.045, verts=10)
    b.blob(m.skin_wood, (0.03, 0.0, 1.64), (0.1, 0.085, 0.11))
    for s in (-1, 1):
        b.blob(m.glow, (0.115, 0.035 * s, 1.66), (0.015, 0.014, 0.01))
    b.blob(m.team, (-0.02, 0.0, 1.71), (0.11, 0.11, 0.07))     # crown of leaves
    for k in range(9):  # the mane falling down her back and over her shoulders
        y = (k - 4) * 0.045
        top = Vector((-0.04, y, 1.72))
        low = Vector((-0.16 - 0.01 * abs(k - 4), y * 1.15, 0.95 + 0.05 * abs(k - 4)))
        F.root(b, m.team, F.curve(top, low, (-0.1, 0, 0.0), n=3), 0.055, 0.03)
    for k in range(6):  # leaf points sticking up from the crown
        a = k / 6 * math.tau
        p = Vector((-0.02 + math.cos(a) * 0.08, math.sin(a) * 0.09, 1.73))
        b.cone(m.team, p, p + Vector((math.cos(a) * 0.06 - 0.05, math.sin(a) * 0.06, 0.1)), 0.03, verts=5)
    if UPGRADED:
        for p in ((0.02, 0.1, 1.76), (-0.06, -0.09, 1.74), (-0.12, 0.05, 1.6), (-0.18, -0.12, 1.3)):
            b.blob(m.rose, p, (0.04, 0.04, 0.035))
            b.blob(m.rose, Vector(p) + Vector((0, 0, 0.02)), (0.025, 0.025, 0.025))

L_SHOULDER, R_SHOULDER = Vector((0.0, 0.2, 1.42)), Vector((0.0, -0.2, 1.42))
ARM = 0.27


def spear(grip, direction, grow=1.0):
    """The thorn spear held at `grip`, pointing along `direction` (shaft 1.3 long). grow < 1 is
    a new spear still growing out of her hand."""
    d = Vector(direction).normalized()
    length = 1.3 * grow
    tail, head = grip - d * 0.45 * grow, grip + d * (length - 0.45 * grow)
    b.rod(spear_wood, tail, head, 0.018, verts=8)
    b.cone(m.glow, head, head + d * 0.16 * grow, 0.035 * grow, verts=6)
    for k in range(4):  # thorns along the shaft
        p = tail.lerp(head, 0.2 + 0.2 * k)
        side = d.cross(Vector((0, 0, 1))).normalized() * (1 if k % 2 else -1)
        b.cone(spear_wood, p, p + side * 0.05 + d * 0.03, 0.01, verts=4)
    if UPGRADED:
        for k in range(6):  # red briar wound round it, roses near the head
            a = k * 1.2
            side = d.cross(Vector((0, 0, 1))).normalized()
            up = d.cross(side).normalized()
            p = tail.lerp(head, 0.15 + 0.13 * k) + (side * math.cos(a) + up * math.sin(a)) * 0.025
            b.blob(m.rose if k % 2 else m.leaf, p, (0.02, 0.02, 0.02))
        b.blob(m.rose, head - d * 0.05, (0.045, 0.045, 0.045))


def arms(l_hand, r_hand, spear_dir=None, grow=1.0, glow_hands=0.0):
    with b.rebuild("arms"), b.under(body):
        for s, sh, hand, pole in ((P.L, L_SHOULDER, l_hand, (0.0, 1.0, -0.5)), (P.R, R_SHOULDER, r_hand, (-0.4, -1.0, -0.3))):
            hand = Vector(hand)
            elbow = P.ik(sh, hand, ARM, ARM, pole)
            b.rod(m.skin_wood, sh, elbow, 0.04, verts=10)
            b.blob(m.skin_wood, elbow, (0.04,) * 3)
            b.rod(m.skin_wood, elbow, hand, 0.035, verts=10)
            b.blob(m.skin_wood, hand, (0.04,) * 3)
            b.rod(m.glow, sh.lerp(elbow, 0.3), elbow.lerp(hand, 0.7), 0.007, verts=5)
            if glow_hands > 0.0:
                b.blob(m.glow, hand, (0.07 * glow_hands,) * 3)
        if spear_dir is not None and grow > 0.0:
            spear(Vector(r_hand), spear_dir, grow)


REST_L = Vector((0.12, 0.27, 1.0))
REST_R = Vector((0.18, -0.24, 1.05))
UPRIGHT = Vector((0.15, 0.0, 1.0))


def stand_pose():
    P.stand(body, hips, knees)
    arms(REST_L, REST_R, UPRIGHT)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    sw = math.sin(t * math.tau)
    arms(REST_L + Vector((0.12 * sw, 0, 0.02)), REST_R + Vector((-0.04 * sw, 0, 0)), UPRIGHT)


def attack_pose(t):
    """Draw back over the shoulder, hurl (the spear leaves at HIT), a new one grows back."""
    P.stand(body, hips, knees)
    hand, aim_up, lean, grow = P.keyframes([
        (0.0, Vector((0.3, -0.18, 1.2)), 0.1, 0.0, 0.0),
        (0.3, Vector((-0.25, -0.26, 1.6)), 0.25, -0.15, 1.0),   # drawn back
        (HIT, Vector((0.48, -0.1, 1.45)), 0.0, 0.2, 1.0),       # hurled
        (HIT + 0.01, Vector((0.5, -0.1, 1.42)), 0.0, 0.2, 0.0),
        (0.8, Vector((0.3, -0.2, 1.2)), 0.1, 0.05, 0.4),        # a new one growing
        (1.0, REST_R, 0.0, 0.0, 1.0),
    ], t)
    body.rotation_euler = (0, lean, 0.25 * math.sin(min(t / HIT, 1.0) * math.pi))
    l_hand = Vector((0.4, 0.2, 1.35)) if t < HIT + 0.1 else REST_L  # the off hand points the aim
    direction = Vector((1.0, 0.0, aim_up)) if t < 0.8 else UPRIGHT
    arms(l_hand, hand, direction, grow)


def cast_pose(t):
    """Entangle: both arms sweep up glowing, then drive down; roots burst at her feet."""
    P.stand(body, hips, knees)
    up, glow, roots = P.keyframes([
        (0.0, 0.0, 0.0, 0.0),
        (0.4, 1.0, 1.0, 0.0),
        (0.6, -0.6, 1.4, 1.0),
        (0.85, -0.4, 0.6, 0.7),
        (1.0, 0.0, 0.0, 0.0),
    ], t)
    u, d = max(up, 0.0), max(-up, 0.0)
    hi_l, hi_r = Vector((0.2, 0.3, 2.0)), Vector((0.2, -0.3, 2.0))
    lo_l, lo_r = Vector((0.45, 0.25, 0.7)), Vector((0.45, -0.25, 0.7))
    l = REST_L.lerp(hi_l, u).lerp(lo_l, d)
    r = REST_R.lerp(hi_r, u).lerp(lo_r, d)
    body.rotation_euler = (0, 0.25 * d - 0.1 * u, 0)
    knees[P.L].rotation_euler = (0, 0.3 * d, 0)
    knees[P.R].rotation_euler = (0, 0.3 * d, 0)
    arms(l, r, None, 0.0, glow_hands=glow)
    with b.rebuild("roots"):
        if roots > 0.0:
            for k in range(7):
                a = k / 7 * math.tau + 0.3
                base = Vector((math.cos(a) * 0.35, math.sin(a) * 0.35, -0.05))
                tip = base + Vector((math.cos(a) * 0.15, math.sin(a) * 0.15, 0.45 * roots))
                F.root(b, m.bark, F.curve(base, tip, (math.cos(a + 1) * 0.08, math.sin(a + 1) * 0.08, 0), n=3), 0.05, 0.01)
                b.blob(m.glow, tip, (0.025,) * 3)


def death_pose(t, facing=0):
    """She goes down on her knees, head back, the spear gone from her hand, and folds over sideways like something cut."""
    down, tip, fling = P.keyframes([
        (0.00, 0.0, 0.00, 0.0), (0.10, 0.15, -0.1, 0.8), (0.24, 1.0, -0.02, 0.5), (0.38, 1.0, 0.08, 0.7),
        (0.50, 0.95, 0.50, 1.0), (0.62, 0.8, 1.60, 1.2), (0.72, 0.8, 1.44, 0.85), (0.84, 0.75, 1.57, 1.0), (1.00, 0.75, 1.55, 1.0)], t)
    P.kneel(hips, knees, body, KNEE_Z, down)
    body.rotation_euler = (0, -0.14 * down * (1 - tip / 1.6), 0.25 * tip)
    arms(REST_L.lerp(Vector((0.1, 0.5, 1.6)), fling), REST_R.lerp(Vector((0.05, -0.55, 1.45)), fling))
    with b.rebuild("loose"), b.under(b.ground):              # the spear stands a moment without her
        spear(*P.let_go(t, facing, REST_R, UPRIGHT, 0.45, 1.01, down=0.5, stands=1.5, out=0.55, along=0.0))
    P.topple(b, facing, tip, back=False, lift=0.17, slide=0.5)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 6, attack_pose)
P.render_anim(b, NAME + "_cast", 8, cast_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
