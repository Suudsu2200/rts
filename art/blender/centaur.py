"""Centaur: a wild forest centaur of the Faedrel, trained at the Enchanted Grove. A dappled
moss-grey horse body girded with a band of team leaves, a weathered man's torso with a bark
pauldron and a sash of team leaves, a mane of team leaves down his back, short branching antlers,
and a long ash-wood spear with a silver leaf blade, held in both hands.

Renders the standing sprite plus two animations:
  centaur_walk    8 frames: the gallop (the horse legs strike in turn, the body rocks), the man's
                  torso riding steady over it, the spear held low and forward, mane streaming.
  centaur_attack  6 frames: he rears a little and draws the spear back, then drives it down and
                  forward in a hard two-handed thrust (it lands at t = 0.45) and recovers.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/centaur.py -- --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

C.reset_scene()
m = F.Mats()
coat = C.material("centaur_coat", (0.17, 0.17, 0.14), rough=0.6)
dapple = C.material("centaur_dapple", (0.24, 0.24, 0.2), rough=0.6)
coat_dark = C.material("centaur_dark", (0.04, 0.04, 0.03), rough=0.6)
hoof = C.material("centaur_hoof", (0.06, 0.05, 0.04), rough=0.5)
skin = C.material("centaur_skin", (0.4, 0.24, 0.14), rough=0.6)
ash = C.material("ash_wood", (0.45, 0.36, 0.22), rough=0.6)

b = C.Builder("centaur")
body = b.pivot("body", (0.0, 0.0, 0.0))
torso = b.pivot("torso", (0.42, 0.0, 1.12), parent=body)
tail = b.pivot("tail", (-0.62, 0.0, 1.0), parent=body)
TORSO_AT = torso.location.copy()

HIP_Z = 0.86
legs = {}
for end, x in (("front", 0.36), ("back", -0.45)):
    for s in (P.L, P.R):
        y = 0.15 * s
        hip = b.pivot(f"hip_{end}{s}", (x, y, HIP_Z), parent=body)
        knee = b.pivot(f"knee_{end}{s}", (x, y, 0.42), parent=hip)
        with b.under(hip):
            b.blob(coat, (x, y, 0.72), (0.13, 0.09, 0.2))
            b.rod(coat, (x, y, 0.72), (x, y, 0.42), 0.065, verts=12)
        with b.under(knee):
            b.blob(coat, (x, y, 0.42), (0.065, 0.065, 0.065))
            b.rod(coat_dark, (x, y, 0.42), (x, y, 0.1), 0.045, verts=12)
            b.blob(m.moss_light, (x, y, 0.13), (0.065, 0.065, 0.05))       # shaggy feathering
            b.cone(hoof, (x + 0.01, y, 0.0), (x + 0.01, y, 0.08), 0.06, verts=12, radius2=0.045)
        legs[(s, end)] = (hip, knee)

with b.under(body):
    # The horse: barrel, chest and rump, dappled.
    b.blob(coat, (-0.05, 0.0, 1.0), (0.52, 0.24, 0.24))
    b.blob(coat, (0.3, 0.0, 0.98), (0.25, 0.23, 0.26))
    b.blob(coat, (-0.42, 0.0, 1.02), (0.26, 0.25, 0.25))
    for k, (x, z) in enumerate([(-0.5, 1.12), (-0.3, 1.18), (-0.1, 1.08), (0.1, 1.16), (-0.38, 0.9), (0.0, 0.92)]):
        for s in (-1, 1):
            b.blob(dapple, (x, s * (0.215 + 0.015 * (k % 2)), z), (0.07, 0.02, 0.05))
    # A girdle of team leaves round the barrel, a strap and a pouch of moss.
    for k in range(14):
        a = k / 14 * math.tau
        b.blob(m.team, (-0.05, math.cos(a) * 0.255, 1.0 + math.sin(a) * 0.245), (0.09, 0.03, 0.06), rot=(a, 0, 0))
    b.box(m.bark, (-0.05, 0.0, 1.0), (0.05, 0.53, 0.51), bevel=0.02)
    b.blob(m.moss, (-0.3, -0.26, 0.92), (0.1, 0.05, 0.09))

with b.under(tail):
    b.cone(coat_dark, (-0.62, 0.0, 1.08), (-0.88, 0.0, 0.5), 0.08, verts=12, radius2=0.03)
    b.blob(m.leaf, (-0.82, 0.0, 0.6), (0.05, 0.05, 0.08))

R_SHOULDER = Vector((0.45, -0.19, 1.68))
L_SHOULDER = Vector((0.45, 0.19, 1.68))

with b.under(torso):
    # The man: waist rising out of the horse's chest, torso, shoulders.
    b.blob(skin, (0.42, 0.0, 1.22), (0.17, 0.2, 0.16))
    b.blob(skin, (0.44, 0.0, 1.42), (0.15, 0.21, 0.17))
    b.blob(skin, (0.44, 0.0, 1.62), (0.13, 0.24, 0.1))
    b.blob(skin, (0.52, 0.0, 1.5), (0.05, 0.16, 0.1))                  # chest
    # A sash of team leaves over the right shoulder, a bark pauldron on the left.
    for k in range(9):
        f = k / 8
        p = Vector((0.55, -0.17, 1.64)).lerp(Vector((0.56, 0.17, 1.2)), f)
        b.blob(m.team, p, (0.05, 0.08, 0.05), rot=(0.9, 0, 0))
    b.blob(m.bark_light, (0.44, 0.22, 1.66), (0.12, 0.1, 0.07), rot=(0.4, 0, 0))
    for k in range(3):
        b.blob(m.bark, (0.44 + 0.07 * (k - 1), 0.25, 1.62), (0.04, 0.05, 0.07))
    b.rod(m.glow, (0.5, 0.25, 1.68), (0.38, 0.25, 1.68), 0.008, verts=5)  # a glowing rune in it
    # Neck and head: a strong face, beard of moss, glowing eyes.
    b.rod(skin, (0.45, 0.0, 1.66), (0.46, 0.0, 1.78), 0.06, verts=10)
    b.blob(skin, (0.48, 0.0, 1.88), (0.1, 0.09, 0.11))
    b.blob(m.moss, (0.54, 0.0, 1.8), (0.06, 0.07, 0.06))                # beard
    for s in (-1, 1):
        b.blob(m.glow, (0.57, 0.035 * s, 1.9), (0.014, 0.013, 0.01))
    # Short branching antlers.
    for s in (-1, 1):
        base = Vector((0.45, 0.06 * s, 1.97))
        tip = base + Vector((-0.08, 0.16 * s, 0.2))
        b.rod(m.bark_light, base, tip, 0.018, verts=6)
        b.rod(m.bark_light, base.lerp(tip, 0.5), base.lerp(tip, 0.5) + Vector((0.08, 0.05 * s, 0.1)), 0.013, verts=6)
        b.rod(m.bark_light, tip, tip + Vector((-0.06, 0.05 * s, 0.07)), 0.011, verts=6)
    # A mane of team leaves from his crown down his back.
    b.blob(m.team, (0.44, 0.0, 1.95), (0.1, 0.1, 0.05))
    for k in range(7):
        y = (k - 3) * 0.05
        top = Vector((0.42, y, 1.95))
        low = Vector((0.26 - 0.01 * abs(k - 3), y * 1.2, 1.4 + 0.05 * abs(k - 3)))
        F.root(b, m.team, F.curve(top, low, (-0.08, 0, 0.0), n=3), 0.045, 0.025)


def pose_arms(grip, spear_dir, lean=0.0):
    """Both hands on the spear: the back hand at `grip`, the front a little further along it;
    the spear points along spear_dir."""
    d = Vector(spear_dir).normalized()
    front = grip + d * 0.32
    with b.rebuild("arms"), b.under(torso):
        e1 = P.ik(R_SHOULDER, grip, 0.27, 0.26, (-0.6, -1.0, -0.4))
        P.limb(b, skin, skin, R_SHOULDER, e1, grip, r_up=0.055, r_fore=0.048, hand_mat=skin, hand_r=0.045)
        b.rod(m.bark, e1.lerp(grip, 0.4), e1.lerp(grip, 0.85), 0.055, verts=10)   # bracer
        e2 = P.ik(L_SHOULDER, front, 0.27, 0.26, (-0.4, 1.0, -0.6))
        P.limb(b, skin, skin, L_SHOULDER, e2, front, r_up=0.055, r_fore=0.048, hand_mat=skin, hand_r=0.045)
        butt = grip - d * 0.3
        head = grip + d * 0.95
        b.rod(ash, butt, head, 0.022, verts=8)
        b.blob(m.silver, head + d * 0.13, (0.05, 0.05, 0.17), rot=d.to_track_quat("Z", "Y").to_euler())
        b.blob(m.team, head - d * 0.04, (0.04, 0.04, 0.04))                # a tuft of leaves tied on
        b.rod(m.leaf, head - d * 0.04, head - d * 0.04 + Vector((0, 0, -0.18)), 0.008, verts=5)


REST_GRIP = Vector((0.6, -0.2, 1.42))
REST_DIR = Vector((0.9, 0.05, -0.35))


def stand_pose():
    for hip, knee in legs.values():
        hip.rotation_euler = (0, 0, 0)
        knee.rotation_euler = (0, 0, 0)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    tail.rotation_euler = (0, 0, 0)
    torso.location = TORSO_AT
    torso.rotation_euler = (0, 0, 0)


STRIKE = {(P.L, "back"): 0.0, (P.R, "back"): 0.1, (P.L, "front"): 0.3, (P.R, "front"): 0.4}


def gallop_pose(t):
    stand_pose()
    a = t * math.tau
    for key, (hip, knee) in legs.items():
        ph = (t - STRIKE[key]) * math.tau
        swing = 0.55 * math.cos(ph)
        fold = 0.9 * max(0.0, math.sin(ph)) ** 1.5
        hip.rotation_euler = (0, -swing, 0)
        knee.rotation_euler = (0, -fold * 0.8 if key[1] == "back" else fold, 0)
    body.location = (0, 0, 0.05 * math.sin(a + 1.2))
    body.rotation_euler = (0, 0.07 * math.sin(a + 0.4), 0)
    torso.rotation_euler = (0, 0.1 - 0.07 * math.sin(a + 0.4), 0)   # leaning in, held steady
    tail.rotation_euler = (0, -0.55 + 0.12 * math.sin(a), 0)
    pose_arms(REST_GRIP + Vector((0.04, 0, 0.02 * math.sin(a * 2))), REST_DIR + Vector((0.1, 0, -0.05)))


def attack_pose(t):
    """A little rear and a draw back, then a hard thrust down and forward (lands at t = 0.45)."""
    stand_pose()
    draw, thrust, rear = P.keyframes([
        (0.0, 0.0, 0.0, 0.0),
        (0.28, 1.0, 0.0, 1.0),    # drawn back, forehand lifting
        (0.45, 0.0, 1.0, 0.0),    # the thrust lands
        (0.65, 0.0, 0.8, 0.0),
        (1.0, 0.0, 0.0, 0.0),
    ], t)
    body.rotation_euler = (0, -0.12 * rear, 0)
    body.location = (0, 0, 0.06 * rear)
    for (s, end), (hip, knee) in legs.items():
        if end == "front":
            hip.rotation_euler = (0, -0.5 * rear, 0)
            knee.rotation_euler = (0, 1.0 * rear, 0)
    torso.rotation_euler = (0, 0.15 * thrust - 0.12 * draw, -0.15 * draw + 0.1 * thrust)
    grip = REST_GRIP + Vector((-0.3 * draw + 0.35 * thrust, -0.05 * draw, 0.15 * draw - 0.12 * thrust))
    sdir = REST_DIR.lerp(Vector((0.85, 0.1, -0.15)), draw).lerp(Vector((0.85, 0.0, -0.55)), thrust)
    tail.rotation_euler = (0, -0.3 * rear, 0)
    pose_arms(grip, sdir)


stand_pose()
pose_arms(REST_GRIP, REST_DIR)
P.render(b, "centaur")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "centaur_walk", 8, gallop_pose)
P.render_anim(b, "centaur_attack", 6, attack_pose)
print("DONE")
