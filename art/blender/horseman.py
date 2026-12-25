"""Horseman: a light cavalryman on a bay horse, raised at the Bestiary. The horse wears a
team-coloured caparison under a leather saddle; the rider has an open steel helm with a team
plume, a team tabard over mail, and a long curved sabre.

Renders the standing sprite plus two animations:
  horseman_walk    8 frames: the gallop. The legs strike in turn (back pair, then front pair),
                   the body rocks fore and aft, the neck pumps, the tail and plume stream back,
                   the rider rises in the stirrups.
  horseman_attack  6 frames: a rising backswing, then a fast downward cut across the horse's
                   shoulder (the blow lands at t = 0.4) and the recovery.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/horseman.py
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
coat = C.material("horse_coat", (0.16, 0.07, 0.03), rough=0.55)
coat_dark = C.material("horse_dark", (0.03, 0.02, 0.015), rough=0.6)
blaze = C.material("horse_blaze", (0.8, 0.78, 0.72), rough=0.6)
hoof = C.material("hoof", (0.05, 0.045, 0.04), rough=0.5)

b = C.Builder("horseman")
body = b.pivot("body", (0.0, 0.0, 0.0))
neck = b.pivot("neck", (0.5, 0.0, 1.0), parent=body)
tail = b.pivot("tail", (-0.62, 0.0, 1.0), parent=body)
rider = b.pivot("rider", (-0.05, 0.0, 1.08), parent=body)

RIDER_AT = rider.location.copy()  # pivots rest at their joint; poses move them from there
HIP_Z = 0.86
legs = {}  # (side, end) -> (hip pivot, knee pivot)
for end, x in (("front", 0.42), ("back", -0.45)):
    for s in (P.L, P.R):
        y = 0.15 * s
        hip = b.pivot(f"hip_{end}{s}", (x, y, HIP_Z), parent=body)
        knee = b.pivot(f"knee_{end}{s}", (x, y, 0.42), parent=hip)
        with b.under(hip):
            b.blob(coat, (x, y, 0.72), (0.13, 0.09, 0.2))                  # upper leg
            b.rod(coat, (x, y, 0.72), (x, y, 0.42), 0.065, verts=12)
        with b.under(knee):
            b.blob(coat, (x, y, 0.42), (0.065, 0.065, 0.065))
            b.rod(coat_dark if end == "back" else coat, (x, y, 0.42), (x, y, 0.08), 0.045, verts=12)
            b.blob(coat_dark, (x, y, 0.1), (0.05, 0.05, 0.05))             # fetlock
            b.cone(hoof, (x + 0.01, y, 0.0), (x + 0.01, y, 0.08), 0.06, verts=12, radius2=0.045)
        legs[(s, end)] = (hip, knee)

with b.under(body):
    # Barrel, chest and rump.
    b.blob(coat, (0.0, 0.0, 1.0), (0.55, 0.24, 0.24))
    b.blob(coat, (0.38, 0.0, 0.98), (0.24, 0.23, 0.26))
    b.blob(coat, (-0.4, 0.0, 1.02), (0.26, 0.25, 0.25))
    # Team caparison hanging either side, a leather saddle on top.
    b.box(m.team, (-0.02, 0.0, 0.92), (0.62, 0.52, 0.3), bevel=0.06)
    b.box(m.paint, (-0.02, 0.0, 0.77), (0.64, 0.54, 0.03), bevel=0.01)   # hem stripe
    b.box(m.dark_leather, (-0.05, 0.0, 1.24), (0.36, 0.3, 0.07), bevel=0.04)
    b.box(m.dark_leather, (-0.22, 0.0, 1.3), (0.06, 0.26, 0.12), bevel=0.02)  # cantle

with b.under(neck):
    b.cone(coat, (0.48, 0.0, 1.02), (0.78, 0.0, 1.42), 0.17, verts=16, radius2=0.1, smooth=True)
    b.box(coat_dark, (0.6, 0.0, 1.3), (0.38, 0.04, 0.12), bevel=0.02, rot=(0, -0.95, 0))  # mane
    b.blob(coat, (0.86, 0.0, 1.43), (0.13, 0.1, 0.1))                                   # poll
    b.cone(coat, (0.86, 0.0, 1.42), (1.12, 0.0, 1.26), 0.1, verts=16, radius2=0.065, smooth=True)  # face
    b.box(blaze, (1.0, 0.0, 1.36), (0.18, 0.03, 0.04), bevel=0.01, rot=(0, 0.55, 0))
    for s in (-1, 1):
        b.cone(coat, (0.84, s * 0.05, 1.5), (0.8, s * 0.07, 1.62), 0.03, verts=8)        # ears
        b.blob(coat_dark, (0.94, s * 0.075, 1.42), (0.02, 0.015, 0.02))                  # eyes
    b.rod(m.leather, (1.1, -0.07, 1.27), (0.15, -0.12, 1.28), 0.01, verts=6)             # reins
    b.rod(m.leather, (1.1, 0.07, 1.27), (0.15, 0.12, 1.28), 0.01, verts=6)

with b.under(tail):
    b.cone(coat_dark, (-0.62, 0.0, 1.06), (-0.85, 0.0, 0.55), 0.07, verts=12, radius2=0.03)

R_SHOULDER = Vector((-0.02, -0.17, 1.62))
L_SHOULDER = Vector((-0.02, 0.17, 1.62))

with b.under(rider):
    # Legs astride the saddle, boots in the stirrups.
    for s in (-1, 1):
        b.rod(m.wool, (-0.05, s * 0.12, 1.3), (0.12, s * 0.24, 1.05), 0.065, verts=12)
        b.rod(m.dark_leather, (0.12, s * 0.24, 1.05), (0.06, s * 0.26, 0.78), 0.055, verts=12)
        b.box(m.dark_leather, (0.1, s * 0.26, 0.76), (0.16, 0.07, 0.06), bevel=0.02)
    # Body: mail, team tabard with a gold edge, belt.
    b.blob(m.dark_steel, (-0.04, 0.0, 1.5), (0.14, 0.19, 0.22))
    b.box(m.team, (0.04, 0.0, 1.45), (0.12, 0.3, 0.38), bevel=0.04)
    b.box(m.gold, (0.1, 0.0, 1.27), (0.02, 0.3, 0.03), bevel=0.005)
    b.box(m.dark_leather, (-0.02, 0.0, 1.32), (0.26, 0.36, 0.05), bevel=0.01)
    # Head: face, open helm with a nasal bar and a team plume streaming back.
    b.blob(m.skin, (0.0, 0.0, 1.82), (0.085, 0.08, 0.095))
    b.blob(m.steel, (-0.01, 0.0, 1.87), (0.1, 0.1, 0.08))
    b.box(m.steel, (0.09, 0.0, 1.82), (0.015, 0.02, 0.09), bevel=0.003)
    b.cone(m.team, (-0.04, 0.0, 1.95), (-0.32, 0.0, 1.9), 0.04, verts=10)


def sabre(hand, d):
    b.box(m.gold, hand + d * 0.04, (0.04, 0.12, 0.025), rot=(0, 0, 0))   # guard
    tip = hand + d * 0.9
    side = d.cross(Vector((0, 0, 1)))
    side = side if side.length > 0.05 else Vector((0, 1, 0))
    curve = d.cross(side).normalized() * 0.07   # the sabre's curve
    mid = hand + d * 0.45 + curve
    b.rod(m.steel, hand + d * 0.05, mid, 0.018, verts=6)
    b.rod(m.steel, mid, tip, 0.014, verts=6)


def pose_arms(hand, blade_dir, rein=Vector((0.32, 0.16, 1.35)), dropped=None):
    """Sword arm reaching to `hand`, the sabre pointing along blade_dir; the other hand on the reins."""
    with b.rebuild("arms"), b.under(rider):
        elbow = P.ik(R_SHOULDER, hand, 0.25, 0.25, (-0.2, -1.0, -0.6))
        P.limb(b, m.dark_steel, m.dark_steel, R_SHOULDER, elbow, hand, r_up=0.05, r_fore=0.045,
               hand_mat=m.leather, hand_r=0.045)
        d = Vector(blade_dir).normalized()
        if dropped is None:
            sabre(hand, d)
        else:                                       # (where it is, which way it points)
            with b.under(b.ground):
                sabre(*dropped)
        elbow2 = P.ik(L_SHOULDER, rein, 0.25, 0.25, (-0.2, 1.0, -0.6))
        P.limb(b, m.dark_steel, m.dark_steel, L_SHOULDER, elbow2, rein, r_up=0.05, r_fore=0.045,
               hand_mat=m.leather, hand_r=0.045)


REST_HAND = Vector((0.18, -0.3, 1.38))
REST_BLADE = Vector((0.55, -0.1, 0.85))


def stand_pose():
    for hip, knee in legs.values():
        hip.rotation_euler = (0, 0, 0)
        knee.rotation_euler = (0, 0, 0)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    neck.rotation_euler = (0, 0, 0)
    tail.rotation_euler = (0, 0, 0)
    rider.location = RIDER_AT
    rider.rotation_euler = (0, 0, 0)


# Gallop footfall order (fraction of the cycle each leg strikes): back left, back right, front
# left, front right, then a moment of suspension.
STRIKE = {(P.L, "back"): 0.0, (P.R, "back"): 0.1, (P.L, "front"): 0.3, (P.R, "front"): 0.4}


def gallop_pose(t):
    stand_pose()
    a = t * math.tau
    for key, (hip, knee) in legs.items():
        ph = (t - STRIKE[key]) * math.tau
        swing = 0.55 * math.cos(ph)                 # forward when cos > 0
        fold = 0.9 * max(0.0, math.sin(ph)) ** 1.5  # the leg folds as it swings forward
        if key[1] == "back":
            hip.rotation_euler = (0, -swing, 0)
            knee.rotation_euler = (0, -fold * 0.8, 0)
        else:
            hip.rotation_euler = (0, -swing, 0)
            knee.rotation_euler = (0, fold, 0)
    body.location = (0, 0, 0.05 * math.sin(a * 1.0 + 1.2))
    body.rotation_euler = (0, 0.07 * math.sin(a + 0.4), 0)    # rocking horse
    neck.rotation_euler = (0, -0.12 * math.sin(a + 1.0), 0)   # the head pumps
    tail.rotation_euler = (0, -0.5 + 0.12 * math.sin(a), 0)  # streaming back
    rider.location = RIDER_AT + Vector((0, 0, 0.04 * math.sin(a * 2.0)))  # rising in the stirrups
    rider.rotation_euler = (0, 0.12, 0)                      # leaning into the ride
    pose_arms(REST_HAND + Vector((0.05, 0, 0.03 * math.sin(a * 2))), REST_BLADE + Vector((0.1, 0, -0.1)))


def attack_pose(t):
    """Backswing high over the shoulder, then a fast cut down and forward (lands at t = 0.4)."""
    stand_pose()
    swing, lean = P.keyframes([
        (0.0, 0.0, 0.0),
        (0.25, -1.0, -0.12),   # raised high behind
        (0.4, 1.0, 0.22),      # the cut lands
        (0.6, 0.8, 0.15),
        (1.0, 0.0, 0.0),
    ], t)
    rider.rotation_euler = (lean * 0.5, lean, 0)
    up = max(0.0, -swing)
    down = max(0.0, swing)
    hand = REST_HAND + Vector((-0.15 * up + 0.3 * down, -0.05 * up - 0.12 * down, 0.4 * up - 0.12 * down))
    blade = REST_BLADE.lerp(Vector((-0.3, -0.1, 0.9)), up).lerp(Vector((0.7, -0.45, -0.5)), down)
    neck.rotation_euler = (0, -0.1 * down, 0)
    pose_arms(hand, blade)


def death_pose(t, facing=0):
    """The horse goes over on its side and he is thrown clear of the saddle, his sabre
    spinning out of his hand; its legs
    gallop once more on nothing, and its head goes down last."""
    stand_pose()
    tip, rear, out, neck_y, run = P.keyframes([
        (0.00, 0.00, 0.00, 0.0, 0.0, 0.0), (0.12, 0.08, -0.34, 0.1, -0.35, 0.5), (0.25, 0.16, -0.40, 0.25, -0.45, 1.0), (0.38, 0.40, -0.12, 0.5, 0.15, 0.6),
        (0.50, 0.95, 0.04, 0.8, 0.35, -0.5), (0.60, 1.62, 0.00, 1.0, -0.35, 0.7), (0.70, 1.46, 0.00, 1.05, 0.1, -0.6), (0.82, 1.58, 0.00, 1.0, -0.12, 0.3), (1.00, 1.56, 0.00, 1.0, 0.05, 0.0)], t)
    for (s, end), (hip, knee) in legs.items():
        w = run * (1 if (s > 0) == (end == "front") else -1)
        hip.rotation_euler = (0.12 * s * out, (-0.9 if end == "front" and rear < -0.1 else 0.25 * (1 if end == "back" else -1)) * min(abs(rear) * 2 + out, 1.0) + 0.45 * w, 0)
        knee.rotation_euler = (0, (0.9 if end == "front" else -0.6) * (0.4 * out + 0.5 * max(w, 0.0) + max(-rear, 0.0)), 0)
    body.rotation_euler = (0, rear, 0)
    body.location = (0, 0, -0.45 * min(rear, 0.0) * 0.45)
    neck.rotation_euler = (0, neck_y, 0)
    tail.rotation_euler = (0, -0.6 * (1 - out) + 0.1 * run, 0.3 * run)
    rider.location = RIDER_AT + Vector((-0.12 * out, 0.0, 0.12 * out + 0.25 * math.sin(math.pi * min(out, 1.0))))
    rider.rotation_euler = (0.0, -1.25 * out, 0.0)
    pose_arms(REST_HAND.lerp(Vector((0.0, -0.5, 1.95)), out), REST_BLADE.lerp(Vector((0.1, -0.6, 0.8)), out), rein=Vector((0.32, 0.16, 1.35)).lerp(Vector((0.0, 0.52, 1.95)), out),
              dropped=P.let_go(t, facing, (0.13, -0.32, 1.42), REST_BLADE, 0.05, 0.9, when=0.1, down=0.42, out=1.15, along=0.35, thick=0.03) if t > 0.08 else None)
    P.roll_over(b, facing, tip, 0.25, axis_z=0.0, slide=0.7)


death_pose.per_facing = True


stand_pose()
pose_arms(REST_HAND, REST_BLADE)
P.render(b, "horseman")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "horseman_walk", 8, gallop_pose)
P.render_anim(b, "horseman_attack", 6, attack_pose)
P.render_anim(b, "horseman_death", 10, death_pose)
print("DONE")
