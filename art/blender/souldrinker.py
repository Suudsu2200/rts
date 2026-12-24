"""Souldrinker: a gaunt demon that feeds on the dying. Tall, hunched and starved-looking, with
ash-grey hide stretched over a jutting ribcage, a lantern of trapped souls glowing pale blue
through the ribs, long arms ending in hooked black talons, back-swept horns, a lipless jaw full
of needle teeth, pale soul-fire eyes, and a tattered team-colour loincloth and shoulder rag.

Renders the standing sprite plus three animations:
  souldrinker_walk    8 frames: a loping, hunched stalk, the long arms swinging low.
  souldrinker_attack  6 frames: it rears and rakes both talons down across its foe (t = HIT).
  souldrinker_leap    5 frames: a pounce: it gathers, springs with its legs trailing, hangs with
                      its arms flung up and comes down feet and talons first. (The game lifts it
                      off the ground: unit_feel.gd.)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/souldrinker.py -- --frame 256 [--still]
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
ash = C.material("demon_ash", (0.14, 0.07, 0.07), rough=0.55)
ash_dark = C.material("demon_ash_dark", (0.04, 0.02, 0.025), rough=0.7)
soul = C.material("soul_glow", (0.55, 0.85, 1.0), rough=0.3, emit=3.0)
soul_dim = C.material("soul_glow_dim", (0.35, 0.6, 0.9), rough=0.4, emit=1.2)
talon = C.material("talon_black", (0.02, 0.015, 0.015), metal=0.3, rough=0.25)
b = C.Builder("souldrinker")
HIP_Z, KNEE_Z = 0.55, 0.3
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.5


def thigh(y):
    b.rod(ash, (0.0, y, HIP_Z), (0.06, y, KNEE_Z), 0.065, verts=10)          # bent forward at the knee
    b.blob(ash_dark, (0.03, y, KNEE_Z + 0.01), (0.06, 0.06, 0.06))


def shin(y):
    b.rod(ash, (0.06, y, KNEE_Z), (-0.03, y, 0.06), 0.05, verts=10)          # back-jointed shin
    b.cone(ash_dark, (-0.03, y, 0.06), (0.1, y, 0.02), 0.045, verts=8, radius2=0.02)  # long clawed foot
    for k in (-1, 0, 1):
        b.cone(talon, (0.1, y + 0.025 * k, 0.025), (0.16, y + 0.03 * k, 0.0), 0.012, verts=5)


hips, knees = P.leg_rig(b, body, 0.11, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.06, 0.24, 1.08)), P.R: Vector((0.06, -0.24, 1.08))}


def build_body(hunch=0.0, jaw=0.0, glow=1.0):
    with b.rebuild("body"), b.under(body):
        b.blob(ash, (0.0, 0.0, 0.6), (0.11, 0.14, 0.09))                    # pelvis
        b.rod(ash_dark, (0.0, 0.0, 0.62), (0.04, 0.0, 0.82), 0.06, verts=8)  # wasp waist, the spine showing
        chest = Vector((0.06 + 0.04 * hunch, 0.0, 0.98 - 0.02 * hunch))
        b.blob(ash, chest + Vector((-0.05, 0.0, 0.0)), (0.13, 0.2, 0.17))    # starved chest, hollowed out in front
        b.blob(soul_dim, chest + Vector((0.07, 0.0, -0.02)), (0.1, 0.13, 0.12))
        b.blob(soul, chest + Vector((0.11, 0.0, -0.02)), (0.07 * glow, 0.09 * glow, 0.09 * glow))  # the souls inside
        for k in range(4):                                                   # ribs jutting over the glow
            z = chest.z + 0.08 - 0.055 * k
            for s in (-1, 1):
                b.rod(m.bone, (chest.x + 0.19, 0.015 * s, z), (chest.x + 0.02, 0.19 * s, z - 0.05), 0.016, verts=5)
        b.blob(ash_dark, chest + Vector((-0.04, 0.0, 0.1)), (0.14, 0.26, 0.08))   # bony shoulders
        A.spikes(b, m.bone_dark, chest + Vector((-0.1, 0.0, 0.05)), 0.06, 4, 0.12, seed=7, tilt=1.0)  # spine spikes
        b.box(m.team, (0.05, 0.19, 1.07), (0.12, 0.08, 0.06), bevel=0.01, rot=(0.4, 0, 0))
        b.cone(m.team, (0.11, 0.0, 0.62), (0.15, 0.0, 0.36), 0.08, verts=4)
        b.cone(m.team, (-0.08, 0.0, 0.62), (-0.11, 0.0, 0.38), 0.07, verts=4)
        b.ring(m.rust, (0.0, 0.0, 0.63), 0.12, 0.014, axis="Z")
        # The head: long and narrow, thrust forward on a thin neck.
        neck = chest + Vector((0.08, 0.0, 0.14))
        head = neck + Vector((0.12 + 0.05 * hunch, 0.0, 0.06 - 0.06 * hunch))
        b.rod(ash_dark, neck, head, 0.04, verts=8)
        b.blob(ash, head, (0.1, 0.075, 0.08))
        b.blob(ash, head + Vector((0.09, 0.0, -0.03)), (0.07, 0.05, 0.035))  # snout
        jaw_at = head + Vector((0.07, 0.0, -0.07 - 0.04 * jaw))
        b.blob(ash_dark, jaw_at, (0.07, 0.045, 0.02))                        # lower jaw
        for k in range(5):                                                   # needle teeth
            y = (k - 2) * 0.018
            b.cone(m.tooth, head + Vector((0.12 - abs(k - 2) * 0.012, y, -0.05)), head + Vector((0.12 - abs(k - 2) * 0.012, y, -0.08 - 0.02 * jaw)), 0.006, verts=4)
        if jaw > 0.3:
            b.blob(soul_dim, head + Vector((0.11, 0.0, -0.08 - 0.02 * jaw)), (0.03, 0.03, 0.02 + 0.02 * jaw))
        for s in (-1, 1):
            b.blob(soul, head + Vector((0.07, 0.04 * s, 0.02)), (0.018, 0.012, 0.012))   # pale soul-fire eyes
            c0 = head + Vector((-0.02, 0.05 * s, 0.06))
            pts = [c0]
            for k in range(1, 5):                                            # horns sweeping back
                pts.append(c0 + Vector((-0.07 * k, (0.02 + 0.01 * k) * s, 0.06 * k - 0.012 * k * k)))
            for k in range(4):
                b.rod(m.bone_dark, pts[k], pts[k + 1], 0.03 - 0.006 * k, verts=7)


def arms(l_hand, r_hand, spread=0.0):
    """Long arms down to the hands, three hooked talons on each."""
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            elbow = P.ik(SHOULDER[s], hand, 0.36, 0.36, (-0.6, 0.6 * s, 0.0))
            b.rod(ash, SHOULDER[s], elbow, 0.045, verts=8)
            b.blob(m.bone_dark, elbow, (0.04, 0.04, 0.04))
            b.rod(ash, elbow, hand, 0.038, verts=8)
            b.blob(ash_dark, hand, (0.05, 0.04, 0.035))
            d = (hand - elbow).normalized()
            side = Vector((0, s, 0))
            for k in (-1, 0, 1):
                root = hand + d * 0.03 + side * (0.025 * k)
                mid = root + d * 0.1 + side * (0.02 * k + 0.02 * spread * k)
                tip = mid + d * 0.04 + Vector((0, 0, -0.05)) + side * (0.01 * k)
                b.rod(talon, root, mid, 0.012, verts=5)
                b.cone(talon, mid, tip, 0.012, verts=5)


def stand_pose():
    P.stand(body, hips, knees)
    body.rotation_euler = (0, 0.12, 0)
    build_body(hunch=0.3)
    arms((0.22, 0.3, 0.42), (0.24, -0.3, 0.44))


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.rotation_euler = (0, 0.22, 0.08 * math.sin(a))
    build_body(hunch=0.6)
    arms((0.25 - 0.18 * math.sin(a), 0.3, 0.4 + 0.05 * math.cos(a)),
         (0.25 + 0.18 * math.sin(a), -0.3, 0.4 - 0.05 * math.cos(a)))


def attack_pose(t):
    """Rears up with both arms raised high and wide, then rakes them down and across."""
    P.stand(body, hips, knees)
    up, rake, jaw = P.keyframes([
        (0.0, 0.0, 0.0, 0.0),
        (0.3, 1.0, 0.0, 0.8),
        (HIT, 0.2, 1.0, 1.0),
        (0.7, 0.0, 1.0, 0.4),
        (1.0, 0.0, 0.0, 0.0),
    ], t)
    body.rotation_euler = (0, 0.12 - 0.25 * up + 0.35 * rake, 0)
    build_body(hunch=0.3 - 0.3 * up + 0.3 * rake, jaw=jaw)
    high = Vector((0.1, 0.0, 1.55))
    low = Vector((0.55, 0.0, 0.35))
    rest = Vector((0.24, 0.0, 0.43))
    def hand(s):
        p = rest.lerp(high, up)
        p = p.lerp(low, rake * (1.0 - 0.5 * (1.0 - up)))
        return p + Vector((0, (0.34 + 0.1 * up - 0.2 * rake) * s, 0))
    arms(hand(P.L), hand(P.R), spread=up)


def leap_pose(t):
    P.stand(body, hips, knees)
    z, pitch, l_hip, l_knee, r_hip, r_knee, jaw, spread, l_hand, r_hand = P.keyframes([
        (0.0, -0.14, 0.48, -0.75, 1.10, -0.45, 0.95, 0.2, 0.0, Vector((-0.12, 0.40, 0.62)), Vector((-0.12, -0.40, 0.62))),   # gathered
        (0.2, 0.00, 0.62, 0.35, 0.25, 0.75, 0.30, 0.6, 0.4, Vector((0.25, 0.52, 0.95)), Vector((0.25, -0.52, 0.95))),        # sprung
        (0.4, 0.05, 0.42, -0.15, 0.90, 0.95, 0.60, 1.0, 1.0, Vector((0.22, 0.52, 1.50)), Vector((0.18, -0.50, 1.55))),       # arms flung up
        (0.6, 0.05, 0.18, -0.90, 1.10, 0.20, 1.00, 1.0, 1.0, Vector((0.30, 0.44, 1.60)), Vector((0.26, -0.42, 1.62))),       # hanging, legs coming through
        (0.8, 0.00, 0.12, -0.95, 0.45, -0.55, 0.55, 1.0, 0.8, Vector((0.52, 0.32, 1.35)), Vector((0.50, -0.30, 1.40))),      # down on it
        (1.0, 0.00, 0.40, -0.50, 0.40, -0.10, 0.30, 1.0, 0.4, Vector((0.62, 0.22, 0.80)), Vector((0.62, -0.22, 0.80))),
    ], t)
    body.rotation_euler = (0, pitch, 0)
    body.location = (-HIP_Z * math.sin(pitch) * 0.6, 0, z)
    for s, hip, knee in ((P.L, l_hip, l_knee), (P.R, r_hip, r_knee)):
        hips[s].rotation_euler = (0, hip, 0)
        knees[s].rotation_euler = (0, knee, 0)
    build_body(hunch=0.3, jaw=jaw)
    arms(l_hand, r_hand, spread=spread)


stand_pose()
P.render(b, "souldrinker")
if "--still" in sys.argv:
    sys.exit(0)
print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.render_anim(b, "souldrinker_walk", 8, walk_pose)
P.render_anim(b, "souldrinker_attack", 6, attack_pose)
P.render_anim(b, "souldrinker_leap", 5, leap_pose)
print("DONE")
