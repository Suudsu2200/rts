"""Hellpriest: a goblin elder risen high in the demons' service. Tall for a goblin and gaunt, in
long tattered robes of soot black and dried-blood crimson with a team-colour stole, a mitre-like
headdress of bone with curling ram horns, a necklace of finger bones, a sacrificial knife at its
belt, and a staff topped with a horned skull cradling a burning hellfire coal.

Renders the standing sprite plus three animations:
  hellpriest_walk    8 frames: a stooped, deliberate stride, the staff planted with each step.
  hellpriest_attack  6 frames: it thrusts the staff forward and a bolt of hellfire leaps from
                     the skull (t = HIT).
  hellpriest_cast    8 frames: both arms raised, staff high, the coal blazing, the knife drawn,
                     then thrust down (t = 0.6): the Blood Offering and the Rite's channel.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/hellpriest.py [-- --still]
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
b = C.Builder("hellpriest")
HIP_Z, KNEE_Z = 0.48, 0.25
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.45


def thigh(y):
    b.rod(m.crimson, (0.0, y, HIP_Z), (0.02, y, KNEE_Z), 0.07, verts=10)


def shin(y):
    b.cone(m.crimson, (0.02, y, KNEE_Z + 0.04), (0.0, y, 0.04), 0.09, verts=12, radius2=0.12)  # robe hem
    b.blob(m.hide_dark, (0.08, y, 0.03), (0.09, 0.05, 0.035))


hips, knees = P.leg_rig(b, body, 0.09, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.0, 0.2, 0.98)), P.R: Vector((0.0, -0.2, 0.98))}


def build_body(lean=0.0, glow=1.0, knife=False):
    with b.rebuild("body"), b.under(body):
        b.cone(m.crimson, (0.0, 0.0, 0.3), (0.0, 0.0, 1.0), 0.25, verts=16, radius2=0.14, smooth=True)   # robe
        b.cone(m.soot, (-0.02, 0.0, 0.32), (-0.02, 0.0, 1.0), 0.245, verts=16, radius2=0.15, smooth=True)
        b.ring(m.bone_dark, (0.0, 0.0, 0.33), 0.25, 0.015, axis="Z")
        b.blob(m.soot, (0.0, 0.0, 0.98), (0.17, 0.22, 0.1))                 # shoulders
        for s in (-1, 1):                                                   # team stole hanging down the front
            b.box(m.team, (0.17, 0.08 * s, 0.68), (0.03, 0.1, 0.62), bevel=0.01)
            b.cone(m.team, (0.2, 0.08 * s, 0.37), (0.21, 0.08 * s, 0.26), 0.06, verts=4)
        for k in range(7):                                                  # finger-bone necklace
            a = (k - 3) * 0.32
            b.rod(m.bone, (0.15 * math.cos(a), 0.15 * math.sin(a), 0.98), (0.17 * math.cos(a), 0.17 * math.sin(a), 0.92), 0.012, verts=5)
        if not knife:
            b.rod(m.iron, (0.1, -0.16, 0.6), (0.18, -0.18, 0.48), 0.012, verts=5)  # the knife at the belt
        b.blob(m.rag, (0.0, 0.0, 0.62), (0.2, 0.2, 0.04))                   # rope belt
        head = Vector((0.1 + 0.08 * lean, 0.0, 1.17 - 0.03 * lean))
        A.goblin_head(b, m, head, scale=1.0, grin=0.2)
        # Bone mitre and ram horns.
        b.cone(m.bone, head + Vector((-0.04, 0, 0.1)), head + Vector((-0.08, 0, 0.42)), 0.12, verts=8, radius2=0.04)
        b.blob(m.fire, head + Vector((0.03, 0, 0.24)), (0.02, 0.04, 0.04))   # a burning sigil on it
        for s in (-1, 1):
            c0 = head + Vector((-0.02, 0.1 * s, 0.1))
            pts = [c0]
            for k in range(1, 6):
                a = k * 0.9
                pts.append(c0 + Vector((-0.1 * math.sin(a) - 0.02 * k, (0.05 + 0.02 * k) * s, 0.1 * math.cos(a) - 0.02 * k)))
            for k in range(5):
                b.rod(m.bone_dark, pts[k], pts[k + 1], 0.035 - 0.005 * k, verts=8)
        if glow > 0.0:
            b.blob(m.fire_dim, (0.12, 0.0, 0.8), (0.02, 0.02, 0.02))


def pyre(size, up):
    """Hellfire climbing over him from the hem."""
    with b.rebuild("pyre"), b.under(body):
        for k in range(12 if size > 0.02 else 0):
            a, z = k * 2.4, 0.1 + 0.8 * up * ((k * 5) % 12) / 12
            p = Vector((0.2 * math.cos(a), 0.2 * math.sin(a), z))
            b.cone(m.fire if k % 2 else m.fire_dim, p, p + Vector((0.09 * math.cos(a), 0.09 * math.sin(a), 0.34)) * size, 0.085 * size, verts=8, smooth=True)


def staff(hand, top_dir=(0.1, 0.0, 1.0), glow=1.0, loose=False):
    """The staff through the hand: down to the ground-ish, up to a horned skull with a coal. loose:
    it has been dropped."""
    with b.rebuild("staff"), b.under(b.ground if loose else body):
        hand = Vector(hand)
        d = Vector(top_dir).normalized()
        top = hand + d * 0.55
        b.rod(m.wood, hand - d * 0.6, top, 0.022, verts=8)
        skull = top + d * 0.08
        b.blob(m.bone, skull, (0.07, 0.065, 0.075))
        for s in (-1, 1):
            b.cone(m.bone_dark, skull + Vector((0, 0.05 * s, 0.04)), skull + Vector((-0.03, 0.14 * s, 0.14)), 0.025, verts=6)
        b.blob(m.fire, skull + d * 0.1, (0.05 * glow + 0.02,) * 3)
        if glow > 1.2:
            b.blob(m.fire_dim, skull + d * 0.1, (0.1 * glow,) * 3)


def knife_in(hand):
    with b.rebuild("knife"), b.under(body):
        hand = Vector(hand)
        b.rod(m.iron, hand, hand + Vector((0.03, 0.0, -0.22)), 0.014, verts=5)
        b.cone(m.crimson, hand + Vector((0.03, 0.0, -0.22)), hand + Vector((0.04, 0.0, -0.3)), 0.014, verts=5)


def no_knife():
    with b.rebuild("knife"):
        pass


def arms(l_hand, r_hand):
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            elbow = P.ik(SHOULDER[s], hand, 0.26, 0.26, (-0.4, 0.5 * s, -0.5))
            b.rod(m.soot, SHOULDER[s], elbow, 0.06, verts=10)
            b.cone(m.soot, elbow, hand, 0.075, verts=10, radius2=0.05)        # wide sleeve
            b.blob(m.hide_dark, hand, (0.045, 0.04, 0.045))


def stand_pose():
    P.stand(body, hips, knees)
    build_body()
    arms((0.15, 0.25, 0.7), (0.22, -0.28, 0.72))
    staff((0.22, -0.28, 0.72))
    no_knife()


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.rotation_euler = (0, 0.12, 0.06 * math.sin(a))
    build_body(lean=0.3)
    hand = (0.22 + 0.08 * math.sin(a), -0.28, 0.75)
    arms((0.1 - 0.1 * math.sin(a), 0.25, 0.68), hand)
    staff(hand, (0.15 + 0.1 * math.sin(a), 0.0, 1.0))
    no_knife()


def attack_pose(t):
    P.stand(body, hips, knees)
    thrust, glow = P.keyframes([
        (0.0, 0.0, 1.0),
        (0.3, -0.3, 1.6),
        (HIT, 1.0, 2.4),
        (0.7, 0.6, 1.2),
        (1.0, 0.0, 1.0),
    ], t)
    body.rotation_euler = (0, 0.15 * thrust, 0)
    build_body(lean=0.3 * thrust)
    hand = (0.25 + 0.2 * thrust, -0.2, 0.8 + 0.08 * thrust)
    arms((0.15, 0.25, 0.7), hand)
    staff(hand, (0.2 + 1.2 * max(thrust, 0.0), 0.0, 1.0), glow=glow)
    no_knife()


def cast_pose(t):
    """Both arms up, staff high, coal blazing, knife raised in the left; thrust down at 0.6."""
    P.stand(body, hips, knees)
    up, glow, stab = P.keyframes([
        (0.0, 0.0, 1.0, 0.0),
        (0.35, 1.0, 2.6, 0.0),
        (0.6, 0.6, 2.2, 1.0),
        (0.85, 0.3, 1.6, 0.6),
        (1.0, 0.0, 1.0, 0.0),
    ], t)
    body.rotation_euler = (0, -0.1 * up + 0.3 * stab, 0)
    build_body(lean=-0.2 * up + 0.4 * stab, knife=True)
    r = Vector((0.15, -0.3, 0.72 + 0.55 * up))
    l = Vector((0.15 + 0.25 * stab, 0.22 - 0.1 * stab, 0.7 + 0.7 * up - 0.6 * stab))
    arms(l, r)
    staff(r, (0.05, -0.1, 1.0), glow=glow)
    knife_in(l)


def death_pose(t, facing=0):
    """The pact is called in: he drops to his knees with the staff thrown up, his own fire climbs him,
    and he pitches onto his face and burns down to a glow."""
    down, reach, tip, fire, up = P.keyframes([
        (0.00, 0.0, 0.0, 0.00, 0.0, 0.0),
        (0.10, 0.2, 0.4, -0.12, 0.5, 0.2),
        (0.22, 1.0, 1.0, -0.05, 0.8, 0.4),     # on his knees
        (0.42, 1.0, 1.1, 0.06, 1.25, 1.0),     # held there, alight
        (0.54, 1.0, 0.7, 0.55, 1.3, 1.0),
        (0.66, 0.9, 0.3, 1.58, 1.1, 1.0),      # on his face
        (0.76, 0.9, 0.4, 1.44, 0.8, 1.0),
        (0.88, 0.9, 0.3, 1.55, 0.45, 0.9),
        (1.00, 0.9, 0.3, 1.55, 0.2, 0.8),
    ], t)
    P.kneel(hips, knees, body, KNEE_Z, down)
    build_body(lean=0.5 * tip)
    r = Vector((0.22, -0.28, 0.72)).lerp(Vector((0.18, -0.34, 1.32)), reach)
    arms(Vector((0.15, 0.25, 0.7)).lerp(Vector((0.18, 0.4, 1.36)), reach), r)
    glow = 0.15 + 0.95 * min(fire, 1.0) if t > 0.1 else 1.0
    held, up_ = r, Vector((0.1, 0.0, 1.0)).lerp(Vector((0.35, -0.3, 1.0)), min(reach, 1.0))
    if t < 0.44:
        staff(held, up_, glow=glow)
    else:                                                    # it goes out of his hand as he goes over
        staff(*P.let_go(t, facing, (0.18, -0.34, 1.14), (0.35, -0.3, 1.0), 0.6, 0.62, when=0.44, down=0.3, out=0.55, along=0.1, thick=0.06), glow=glow, loose=True)
    no_knife()
    pyre(fire, up)
    P.topple(b, facing, tip, back=False, lift=0.24, slide=0.36)


death_pose.per_facing = True


stand_pose()
P.render(b, "hellpriest")
if "--still" in sys.argv:
    sys.exit(0)
print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.render_anim(b, "hellpriest_walk", 8, walk_pose)
P.render_anim(b, "hellpriest_attack", 6, attack_pose)
P.render_anim(b, "hellpriest_cast", 8, cast_pose)
P.render_anim(b, "hellpriest_death", 11, death_pose)
print("DONE")
