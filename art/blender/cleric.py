"""Cleric: a priestess in long white robes with gold trim, a team stole and cape, long hair
under a gold circlet, a staff topped with a glowing sun, and holy light gathering in her raised
left hand (where the healing beam starts).

Renders the standing sprite plus two animations:
  cleric_walk  8 frames: her feet step out under the hem, the robe sways, the body bobs
  cleric_cast  6 frames, looping: her raised hand circles as the light in it swells and fades,
               played while she heals

With --upgraded (the Armory's Blessed Silver) her gold trim turns to polished silver, broad
sky-blue silver bands edge her robe, the light on her staff turns pale blue and a glowing halo
hangs behind her head; the sheets are named cleric_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/cleric.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "cleric_up" if UPGRADED else "cleric"
C.reset_scene()
m = P.Mats()
blessed = C.material("blessed", (0.3, 0.58, 1.0), rough=0.3, emit=0.9)   # sky-blue silver
halo = C.material("halo", (0.55, 0.78, 1.0), rough=0.2, emit=1.2)
if UPGRADED:  # every gold part becomes bright polished silver; the holy light turns pale blue
    m.gold = C.material("silver", (0.92, 0.94, 1.0), metal=1.0, rough=0.15)
    holy = C.material("holy_blue", (0.6, 0.82, 1.0), rough=0.2, emit=1.3)
if not UPGRADED:
    holy = C.material("holy", (1.0, 0.82, 0.35), rough=0.2, emit=1.3)
hair = C.material("hair", (0.28, 0.15, 0.07), metal=0.0, rough=0.55)
b = C.Builder("cleric")
body = b.pivot("body", (0.0, 0.0, 0.0))
robe = b.pivot("robe", (0.0, 0.0, 1.0), parent=body)   # the skirt sways from the waist
feet = {s: b.pivot(f"foot{s}", (0.08, 0.09 * s, 0.04), parent=body) for s in (P.L, P.R)}

# Soft shoes that peek out under the hem as she walks.
for s in (P.L, P.R):
    with b.under(feet[s]):
        b.blob(m.dark_leather, (0.08, 0.09 * s, 0.04), (0.09, 0.05, 0.04))

# Long flared robe down to the ground, gold hem and sash.
with b.under(robe):
    b.cone(m.linen, (0.0, 0.0, 0.02), (0.0, 0.0, 1.02), 0.33, verts=32, radius2=0.17, smooth=True)
    b.ring(m.gold, (0.0, 0.0, 0.05), 0.325, 0.022, axis="Z")
    if UPGRADED:  # broad blessed bands round the skirt
        b.ring(blessed, (0.0, 0.0, 0.14), 0.305, 0.05, axis="Z")
        b.ring(blessed, (0.0, 0.0, 0.45), 0.265, 0.04, axis="Z")

with b.under(body):
    b.ring(m.gold, (0.0, 0.0, 0.99), 0.175, 0.025, axis="Z")
    b.blob(blessed if UPGRADED else m.linen, (0.01, 0.0, 1.20), (0.15, 0.20, 0.22))  # bodice

    # Team stole: over the shoulders and hanging down the front; team cape down the back.
    b.blob(m.team, (0.0, 0.0, 1.36), (0.16, 0.23, 0.06))
    for s in (P.L, P.R):
        b.box(m.team, (0.17, 0.08 * s, 0.95), (0.03, 0.07, 0.72), bevel=0.01, rot=(0, -0.2, 0))
        b.box(m.gold, (0.24, 0.08 * s, 0.62), (0.03, 0.075, 0.03), bevel=0.0, rot=(0, -0.2, 0))
    b.box(m.team, (-0.20, 0.0, 0.80), (0.04, 0.40, 1.08), bevel=0.02, rot=(0, 0.1, 0))

    # Head: face, hair gathered at the back and falling down between the shoulders, gold circlet.
    b.blob(m.skin, (0.03, 0.0, 1.53), (0.095, 0.085, 0.11))
    b.blob(hair, (-0.02, 0.0, 1.57), (0.11, 0.105, 0.12))
    b.blob(hair, (0.04, 0.0, 1.63), (0.08, 0.10, 0.04))                        # hair over the brow
    for i in range(8):
        t = i / 7.0
        r = 0.075 - 0.02 * t
        b.blob(hair, (-0.08 - 0.07 * t, 0.0, 1.50 - 0.32 * t), (r, r * 1.2, r * 1.3))
    b.ring(m.gold, (0.02, 0.0, 1.60), 0.10, 0.012, axis="Z")
    b.blob(holy, (0.12, 0.0, 1.605), (0.018, 0.018, 0.018))                     # circlet gem
    if UPGRADED:  # a thin silver halo standing behind her head, and silver edging on the cape
        b.ring(halo, (-0.10, 0.0, 1.68), 0.15, 0.012, axis="X")
        b.box(m.gold, (-0.23, 0.0, 0.29), (0.03, 0.42, 0.04), bevel=0.0, rot=(0, 0.1, 0))

# --- Arms, staff and the light in her hand: rebuilt for every pose ------------------------

STAFF_HAND = Vector((0.33, -0.26, 1.12))
STAFF_UP = Vector((0.07, 0.0, 1.86)).normalized()


def staff_arm(hand, up=STAFF_UP):
    """Staff in the right hand, topped with a gold ring around a glowing sun."""
    up = Vector(up).normalized()
    with b.rebuild("staff"), b.under(body):
        foot, top = hand - up * 1.08, hand + up * 0.79
        b.rod(m.wood, foot, top, 0.025)
        sun = top + up * 0.06
        b.ring(m.gold, sun, 0.09, 0.016, axis="X")
        b.blob(holy, sun, (0.06, 0.06, 0.06))
        b.cone(m.gold, top - up * 0.04, top, 0.04, radius2=0.025)
        shoulder = Vector((0.0, -0.20, 1.34))
        elbow = P.ik(shoulder, hand, 0.27, 0.29, (-0.3, -1.0, -0.6))
        P.limb(b, m.linen, m.linen, shoulder, elbow, hand, r_up=0.06, r_fore=0.075,
               hand_mat=m.skin, hand_r=0.045)


def loose_staff(grip, up, hand):
    """The staff let go, and the empty hand that held it."""
    with b.rebuild("staff"):
        with b.under(b.ground):
            foot, top = grip - up * 1.08, grip + up * 0.79
            b.rod(m.wood, foot, top, 0.025)
            sun = top + up * 0.06
            b.ring(m.gold, sun, 0.09, 0.016, axis="X" if abs(up.z) > 0.6 else "Z")
            b.blob(holy, sun, (0.06, 0.06, 0.06))
            b.cone(m.gold, top - up * 0.04, top, 0.04, radius2=0.025)
        with b.under(body):
            shoulder = Vector((0.0, -0.20, 1.34))
            P.limb(b, m.linen, m.linen, shoulder, P.ik(shoulder, hand, 0.27, 0.29, (-0.3, -1.0, -0.6)), hand, r_up=0.06, r_fore=0.075,
                   hand_mat=m.skin, hand_r=0.045)


SHOULDER = Vector((0.0, 0.20, 1.34))
REST_HAND = Vector((0.38, 0.16, 1.25))


def light_arm(hand, glow):
    with b.rebuild("light"), b.under(body):
        elbow = P.ik(SHOULDER, hand, 0.24, 0.24, (0.1, 1.0, -0.5))
        P.limb(b, m.linen, m.linen, SHOULDER, elbow, hand, r_up=0.06, r_fore=0.075,
               hand_mat=m.skin, hand_r=0.045)
        b.blob(holy, hand + Vector((0.07, 0.0, 0.02)), (glow,) * 3)


def cast_pose(t):
    """Looping: she lifts her hand high as the light in it swells, then lowers it as it fades;
    she leans into it and raises the staff a little."""
    stand_pose()
    a = t * math.tau
    lift = 0.5 - 0.5 * math.cos(a)  # 0 at t = 0, 1 at t = 0.5
    body.rotation_euler = (0, 0.04 + 0.06 * lift, 0)
    hand = Vector((0.40 + 0.08 * lift, 0.15, 1.27 + 0.30 * lift))
    light_arm(hand, 0.045 + 0.065 * lift)
    staff_arm(STAFF_HAND + Vector((0.0, 0.0, 0.08 * lift)))


FOOT_REACH = 0.30


def walk_pose(t):
    a = t * math.tau
    for s, offset in ((P.L, 0.0), (P.R, math.pi)):
        p = a + offset
        feet[s].location = (0.08 + FOOT_REACH * math.sin(p), 0.09 * s, 0.04 + 0.07 * max(0.0, math.cos(p)))
    body.location = (0, 0, 0.03 * math.cos(2 * a) - 0.03)
    body.rotation_euler = (0, 0, 0.09 * math.sin(a))
    robe.rotation_euler = (0.07 * math.sin(a), -0.06 + 0.04 * math.cos(2 * a), 0)  # hem trails back
    light_arm(REST_HAND, 0.045)
    # The staff swings with her stride, planted ahead on one step and trailing on the other.
    swing = math.sin(a)
    staff_arm(STAFF_HAND + Vector((0.06 * swing, 0.0, 0.03 * abs(swing))),
              Vector((0.07 + 0.35 * swing, 0.0, 1.86)))


def stand_pose():
    for s in (P.L, P.R):
        feet[s].location = (0.08, 0.09 * s, 0.04)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    robe.rotation_euler = (0, 0, 0)


def death_pose(t, facing=0):
    """She sways and lets go of the staff, which stands a moment and tips over; the light goes up out of her hand and away, and she falls back after it, slowly
    and then all at once, her robe settling last."""
    tip, gone, fling = P.drop(t)
    stand_pose()
    body.location = (0, 0, -0.05 * gone)
    body.rotation_euler = (0.05 * math.sin(t * 9.0) * (1 - t), 0.1 * gone * (1 - tip / 1.6), 0)
    billow = P.keyframes([(0.0, 0.0), (0.2, 0.1), (0.5, 0.42), (0.66, 0.5), (0.78, -0.12), (0.9, 0.05), (1.0, 0.0)], t)[0]
    robe.rotation_euler = (0, -billow, 0)
    for s in (P.L, P.R):
        feet[s].location = (0.08 + 0.12 * gone + 0.3 * billow, 0.09 * s, 0.04)
    hand = REST_HAND.lerp(Vector((0.2, 0.42, 1.62)), min(fling, 1.0))
    light_arm(hand, 0.0001)
    if t < 0.72:                                             # the light, leaving
        with b.rebuild("soul"), b.under(body):
            b.blob(holy, hand + Vector((0.1 + 0.35 * t, 0.0, 0.05 + 0.9 * t)), (max(0.075 * (1 - t / 0.72), 0.005),) * 3)
    else:
        with b.rebuild("soul"):
            pass
    loose_staff(*P.let_go(t, facing, STAFF_HAND, STAFF_UP, 1.08, 0.88, down=0.62, stands=1.7, out=0.62, along=0.05),
                STAFF_HAND.lerp(Vector((0.12, -0.6, 1.42)), min(fling, 1.0)))
    P.topple(b, facing, tip, lift=0.22, slide=0.72)


death_pose.per_facing = True


stand_pose()
light_arm(REST_HAND, 0.045)
staff_arm(STAFF_HAND)
P.render(b, NAME)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_cast", 6, cast_pose)
P.render_anim(b, NAME + "_death", 9, death_pose)
print("DONE")
