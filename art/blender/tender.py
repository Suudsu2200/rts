"""Grove Tender: an old, stooped druid of the Faedrel who carries the Bloom with it. A heavy robe
of moss falling to the shins, a mantle of team-coloured leaves over the shoulders, a deep hood
with a pair of branching antlers growing through it and two teal eyes glowing inside, a long
grey beard of hanging lichen, bare root-feet, and a tall gnarled staff crowned with a glowing
seed held in a cage of twisting twigs. Spores drift round the hem.

Renders the standing sprite plus two animations:
  tender_walk    8 frames: a slow, steady stride, leaning on the staff, which swings with it.
  tender_attack  6 frames: it lifts the staff and thrusts the seed forward; a glowing seed-bolt
                 leaves it at t = HIT.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/tender.py [-- --still]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

NAME = "tender"
C.reset_scene()
m = F.Mats()
leafy = F.LeafTones()
robe = C.material("tender_robe", (0.025, 0.06, 0.02), rough=0.95)
robe_dark = C.material("tender_robe_dark", (0.012, 0.03, 0.01), rough=0.95)
lichen = C.material("lichen", (0.32, 0.36, 0.28), rough=0.95)
antler = C.material("antler", (0.42, 0.34, 0.22), rough=0.6)
staff_wood = C.material("staff_wood", (0.09, 0.055, 0.025), rough=0.8)
b = C.Builder("tender")
HIP_Z, KNEE_Z = 0.82, 0.45
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.5


def thigh(y):
    b.rod(robe_dark, (0.0, y, HIP_Z), (0.0, y, KNEE_Z), 0.07, verts=10)


def shin(y):
    b.rod(m.bark, (0.0, y, KNEE_Z), (0.0, y, 0.07), 0.05, verts=10)
    b.blob(m.bark, (0.05, y, 0.04), (0.12, 0.06, 0.04))           # root feet
    for k in (-1, 0, 1):
        b.cone(m.bark, (0.12, y + 0.03 * k, 0.03), (0.22, y + 0.06 * k, 0.0), 0.018, verts=4)


hips, knees = P.leg_rig(b, body, 0.1, HIP_Z, KNEE_Z, thigh, shin)

with b.under(body):
    # The robe: a flared bell of moss from the chest to the shins, hem ragged and glowing.
    b.cone(robe, (-0.04, 0.0, 0.42), (0.02, 0.0, 1.32), 0.34, verts=24, radius2=0.17, smooth=True)
    for k in range(10):
        a = k / 10 * math.tau
        p = Vector((-0.04 + math.cos(a) * 0.32, math.sin(a) * 0.32, 0.44))
        b.cone(robe_dark, p, p + Vector((math.cos(a) * 0.05, math.sin(a) * 0.05, -0.1)), 0.07, verts=5)
    b.ring(m.glow_dim, (-0.04, 0.0, 0.47), 0.33, 0.012, axis="Z")
    # Stooped back and a mantle of team leaves over the shoulders.
    b.blob(robe, (-0.06, 0.0, 1.28), (0.2, 0.24, 0.2))
    F.leaves(b, leafy.team, (-0.05, 0.0, 1.37), (0.24, 0.29, 0.13), seed=4, count=40, size=0.13)
    # Belt of braided root with a hanging seed pouch.
    b.ring(m.bark_light, (-0.01, 0.0, 0.98), 0.22, 0.025, axis="Z")
    b.blob(m.bark_light, (0.16, 0.15, 0.9), (0.06, 0.05, 0.08))
    b.blob(m.glow, (0.2, 0.16, 0.93), (0.02,) * 3)
    # The hood, leaning forward: dark inside, two glowing eyes, a long lichen beard.
    hood = Vector((0.1, 0.0, 1.55))
    b.blob(robe, hood, (0.17, 0.16, 0.17))
    b.blob(robe, hood + Vector((-0.08, 0.0, 0.08)), (0.13, 0.13, 0.13))
    b.blob(robe_dark, hood + Vector((0.09, 0.0, -0.02)), (0.1, 0.11, 0.12))
    for s in (-1, 1):
        b.blob(m.glow, hood + Vector((0.17, 0.045 * s, 0.0)), (0.018, 0.02, 0.014))
    for k in range(5):
        y = (k - 2) * 0.035
        F.root(b, lichen, F.curve(hood + Vector((0.16, y, -0.08)), hood + Vector((0.2 + 0.02 * abs(k - 2), y * 1.3, -0.42 + 0.04 * abs(k - 2))), (0.06, 0, 0), n=3), 0.03, 0.008)
    # Antlers branching up out of the hood.
    for s in (-1, 1):
        base = hood + Vector((-0.04, 0.1 * s, 0.12))
        mid = base + Vector((-0.04, 0.14 * s, 0.22))
        tip = mid + Vector((-0.08, 0.1 * s, 0.22))
        b.rod(antler, base, mid, 0.028, verts=8)
        b.rod(antler, mid, tip, 0.02, verts=8)
        b.cone(antler, base.lerp(mid, 0.6), base.lerp(mid, 0.6) + Vector((0.12, 0.05 * s, 0.1)), 0.016, verts=5)
        b.cone(antler, mid.lerp(tip, 0.5), mid.lerp(tip, 0.5) + Vector((0.1, 0.08 * s, 0.08)), 0.013, verts=5)
        for k in range(3):  # little leaves sprouting from the tines
            p = mid.lerp(tip, 0.3 * k + 0.2)
            b.blob(m.leaf if k else m.team, p + Vector((0.0, 0.03 * s, 0.02)), (0.04, 0.025, 0.015))
    # Spores drifting round the hem.
    for k in range(7):
        a = k * 2.3
        b.blob(m.glow, (math.cos(a) * 0.42, math.sin(a) * 0.42, 0.2 + 0.12 * (k % 3)), (0.022,) * 3)

L_SHOULDER, R_SHOULDER = Vector((0.0, 0.22, 1.32)), Vector((0.0, -0.22, 1.32))
ARM = 0.3


def staff(grip, direction, glow=1.0):
    """The gnarled staff through `grip` along `direction` (1.75 long), the seed-cage on top."""
    d = Vector(direction).normalized()
    foot = grip - d * 1.15
    top = grip + d * 0.6
    side = d.cross(Vector((0, 0, 1)))
    side = side.normalized() if side.length > 1e-4 else Vector((0, 1, 0))
    knot = foot.lerp(top, 0.55) + side * 0.03
    b.rod(staff_wood, foot, knot, 0.026, verts=8)
    b.rod(staff_wood, knot, top, 0.024, verts=8)
    b.blob(staff_wood, knot, (0.035,) * 3)
    seed = top + d * 0.12
    for k in range(4):  # a cage of twigs curling round the seed
        a = k / 4 * math.tau
        up = d.cross(side).normalized()
        off = (side * math.cos(a) + up * math.sin(a)) * 0.08
        F.root(b, staff_wood, [top, top + d * 0.08 + off, seed + d * 0.1 + off * 0.3], 0.012, 0.006, verts=5)
    b.blob(m.glow, seed, (0.06 * glow + 0.02,) * 3)
    b.blob(m.team_glow, seed, (0.035,) * 3)
    b.blob(m.leaf, top - d * 0.15 + side * 0.04, (0.05, 0.03, 0.02))


def arms(l_hand, r_hand, staff_dir, glow=1.0, dropped=None):
    with b.rebuild("arms"), b.under(body):
        for sh, hand, pole in ((L_SHOULDER, l_hand, (0.0, 1.0, -0.6)), (R_SHOULDER, r_hand, (-0.3, -1.0, -0.4))):
            hand = Vector(hand)
            elbow = P.ik(sh, hand, ARM, ARM, pole)
            b.rod(robe, sh, elbow, 0.07, verts=10)                  # wide sleeve
            b.cone(robe_dark, elbow, elbow.lerp(hand, 0.55), 0.08, verts=10, radius2=0.06)
            b.rod(m.skin_wood, elbow.lerp(hand, 0.5), hand, 0.03, verts=8)
            b.blob(m.skin_wood, hand, (0.04,) * 3)
        if dropped is None:
            staff(Vector(r_hand), staff_dir, glow)
        else:                                                    # (where it is, which way it points)
            with b.under(b.ground):
                staff(*dropped, glow)


REST_L = Vector((0.2, 0.26, 0.95))
REST_R = Vector((0.3, -0.25, 1.12))
UPRIGHT = Vector((0.12, 0.0, 1.0))


def stand_pose():
    P.stand(body, hips, knees)
    body.rotation_euler = (0, 0.12, 0)
    arms(REST_L, REST_R, UPRIGHT)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    body.rotation_euler = (0, 0.14, 0)
    sw = math.sin(t * math.tau)
    arms(REST_L + Vector((0.06 * sw, 0, 0)), REST_R + Vector((0.1 * sw, 0, 0.03 * abs(sw))),
         UPRIGHT + Vector((0.25 * sw, 0, 0)))


def attack_pose(t):
    """Lift the staff high, then thrust the seed forward; the bolt leaves at HIT."""
    P.stand(body, hips, knees)
    hand, tilt, lean, glow = P.keyframes([
        (0.0, REST_R, 0.12, 0.12, 1.0),
        (0.3, Vector((0.15, -0.22, 1.45)), -0.2, 0.0, 1.8),     # raised, the seed blazing
        (HIT, Vector((0.5, -0.12, 1.3)), 1.4, 0.3, 2.2),        # thrust: staff pointing forward
        (0.75, Vector((0.42, -0.16, 1.22)), 1.0, 0.22, 0.8),
        (1.0, REST_R, 0.12, 0.12, 1.0),
    ], t)
    body.rotation_euler = (0, lean, 0)
    direction = Vector((math.sin(tilt), 0.0, math.cos(tilt)))
    arms(REST_L + Vector((0.15 * min(t / HIT, 1.0), 0, 0.15)), hand, direction, glow)


def death_pose(t, facing=0):
    """He leans on his staff, sinks down it to his knees, his head goes forward, and he lies down in the
    moss: it isn't a fall so much as going to seed."""
    down, tip, bow, glow = P.keyframes([
        (0.00, 0.0, 0.00, 0.12, 1.0), (0.12, 0.25, -0.05, -0.05, 1.6), (0.30, 1.0, 0.00, 0.22, 1.3), (0.48, 1.0, 0.10, 0.34, 0.9),
        (0.60, 1.0, 0.55, 0.30, 0.6), (0.72, 0.9, 1.52, 0.10, 0.3), (0.82, 0.9, 1.42, 0.12, 0.1), (0.92, 0.9, 1.52, 0.08, 0.0), (1.00, 0.9, 1.52, 0.08, 0.0)], t)
    P.kneel(hips, knees, body, KNEE_Z, down)
    body.rotation_euler = (0, bow, 0)
    low = min(tip / 1.5, 1.0)
    grip = REST_R.lerp(Vector((0.36, -0.2, 1.3)), down).lerp(Vector((0.1, -0.5, 1.2)), low)
    dropped = None
    if t >= 0.5:                                             # it slides out of his hands as he lies down
        dropped = P.let_go(t, facing, (0.5, -0.12, 1.12), (0.12, -0.02, 1.0), 1.15, 0.8, when=0.48, down=0.34, out=0.6, along=0.1, thick=0.05)
    arms(REST_L.lerp(Vector((0.34, -0.06, 1.12)), down).lerp(Vector((0.15, 0.45, 1.35)), low), grip.lerp(Vector((0.12, -0.5, 1.4)), low), UPRIGHT, glow, dropped)
    P.topple(b, facing, tip, back=False, lift=0.27, slide=0.5)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 6, attack_pose)
P.render_anim(b, NAME + "_death", 11, death_pose)
print("DONE")
