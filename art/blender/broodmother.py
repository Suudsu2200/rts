"""The Broodmother: queen of the Brood Nest. A long black body of chitin low between eight great
jointed legs, knees higher than her back, every one a barbed hook; a crown of spines over a cluster of red
eyes and two scythe jaws; and behind, a great plated abdomen with light in its seams and her whole clutch
heaped on it, glowing, the young showing dark inside. She has lashed them down with silk in the team
colour, the way she winds what she catches.

  broodmother_walk    8 frames: legs in two sets of four, the sac swinging along a beat behind.
  broodmother_attack  10 frames: she rears, front legs flung up, the sac squeezing in; then the whole of
                      her snaps forward and spits (frame 5.5), and the sac wobbles as she settles.
  broodmother_death   12 frames: a shudder, the legs go from under her, she rolls on her back; the legs
                      twitch once and fold in, and the sac empties.

With --broodling, the Spiderling: hatched yesterday. All head, eyes and feet. Sheets broodling*.

Render from the repo root:
    blender -b --python art/blender/broodmother.py [-- --broodling] [-- --frame 256]
or  python3 art/soft/render.py broodmother.py --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import abyssal as A  # noqa: E402

YOUNG = "--broodling" in sys.argv
NAME = "broodling" if YOUNG else "broodmother"
C.reset_scene()
m = A.Mats()
b = C.Builder(NAME)
whole = b.pivot("whole", (0.0, 0.0, 0.0))
shell = C.material("brood_shell", (0.022, 0.016, 0.03), metal=0.25, rough=0.35)
plate = C.material("brood_plate", (0.075, 0.045, 0.1), metal=0.3, rough=0.4)
joint = C.material("brood_joint", (0.2, 0.09, 0.27), metal=0.2, rough=0.4)
skin = [C.material("brood_skin_%d" % k, c, rough=0.3, emit=e) for k, (c, e) in enumerate((
    ((0.03, 0.075, 0.01), 0.2), ((0.09, 0.25, 0.018), 0.42), ((0.27, 0.62, 0.05), 0.7)))]
young = C.material("brood_young", (0.03, 0.06, 0.012), rough=0.6)
HIT = 0.55
LEG_ANGLES = (0.42, 1.05, 1.85, 2.55)      # which way each leg goes from the body, from the front
REACH = (0.98, 0.8, 0.8, 1.02)
KNEE = (0.62, 0.56, 0.56, 0.66)


def leg(s, i, root, foot, knee, thick=1.0):
    """Hip to knee to foot, tapering, barbed along the shin, the foot a hook."""
    r = 0.078 * thick
    b.blob(shell, root, (r * 1.25,) * 3)
    b.cone(shell, root, knee, r, verts=10, radius2=r * 0.72, smooth=True)
    b.blob(joint, knee, (r * 0.95,) * 3)
    ankle = knee.lerp(foot, 0.68)
    out = Vector((knee.x - root.x, knee.y - root.y, 0.0))
    out = out.normalized() if out.length > 1e-3 else Vector((0, 1.0 * s, 0))
    ankle = ankle + out * 0.05
    b.cone(plate, knee, ankle, r * 0.8, verts=9, radius2=r * 0.42, smooth=True)
    b.blob(joint, ankle, (r * 0.5,) * 3)
    b.cone(shell, ankle, foot, r * 0.42, verts=8, radius2=0.006, smooth=True)
    if not YOUNG:
        for f in (0.22, 0.5, 0.78):                                    # barbs
            p = knee.lerp(ankle, f)
            b.cone(joint, p, p + (out + Vector((0, 0, 0.35))).normalized() * 0.085, 0.017, verts=5)
        q = root.lerp(knee, 0.62)
        b.cone(joint, q, q + Vector((out.x * 0.3, out.y * 0.3, 1.0)).normalized() * 0.1, 0.02, verts=5)


def sac(at, k, squeeze, empty):
    """Her back half: a great black abdomen plated in overlapping bands, light showing in the gaps, and
    her clutch riding on it in a heap, lashed down with team-coloured silk. empty (0..1) puts it out."""
    c = Vector(at)
    rx, ry, rz = 0.5 * k * (1.0 + 0.07 * squeeze), 0.41 * k * (1.0 - 0.1 * squeeze), 0.33 * k * (1.0 - 0.07 * squeeze)
    glow = 2 if empty < 0.35 else 1 if empty < 0.7 else 0
    b.blob(skin[max(glow - 1, 0)], c, (rx * 0.97, ry * 0.97, rz * 0.97))     # what shows between the plates
    for j in range(5):                                                       # the bands, back to front
        x = -0.78 + 0.39 * j
        w = math.sqrt(max(1.0 - x * x, 0.0))
        b.blob(shell if j % 2 else plate, c + Vector((x * rx, 0, -0.02)), (rx * 0.215, ry * w * 1.06 + 0.02, rz * w * 1.07 + 0.02), rot=(0, 0.35 * x, 0))
        for e in (-1, 1):                                                    # each with a hook at its edge
            q = c + Vector((x * rx, ry * w * 1.0 * e, rz * w * 0.2))
            b.cone(joint, q, q + Vector((-0.1, 0.1 * e, 0.07)), 0.03 * k, verts=6)
    b.cone(shell, c + Vector((-rx * 0.86, 0, 0.0)), c + Vector((-rx * 1.3, 0, 0.14)), 0.11 * k, verts=9, radius2=0.012)   # spinneret
    heap = ((0.02, 0.0, 0.17), (0.2, 0.13, 0.125), (0.19, -0.14, 0.12), (-0.17, 0.15, 0.135), (-0.18, -0.14, 0.13), (0.02, 0.24, 0.115), (0.03, -0.25, 0.12),
            (-0.32, 0.01, 0.12), (0.31, 0.0, 0.1), (0.18, 0.29, 0.075), (0.2, -0.29, 0.08), (-0.2, 0.3, 0.08), (-0.17, -0.31, 0.075), (-0.37, -0.17, 0.075), (-0.36, 0.18, 0.08))
    for j, (x, y, r) in enumerate(heap):
        r = r * k * (1.0 + 0.1 * squeeze * math.sin(j * 1.9)) * (1.0 - 0.3 * empty)
        top = math.sqrt(max(1.0 - (x * k / rx) ** 2 - (y * k / ry) ** 2, 0.05))
        p = c + Vector((x * k, y * k, rz * top * 1.02 + r * (0.42 - 0.5 * empty)))
        flat = 1.0 - 0.5 * empty
        b.blob(skin[0], p - Vector((0, 0, r * 0.3)), (r * 1.1, r * 1.1, r * 0.8 * flat))
        b.blob(skin[max(glow - 1, 0)], p, (r, r, r * 1.1 * flat))
        if glow:
            b.blob(skin[glow], p + Vector((0, 0, r * 0.4 * flat)), (r * 0.7, r * 0.7, r * 0.76 * flat))
        if j % 2 == 0 and empty < 0.6:                                       # something curled up in it
            b.blob(young, p + Vector((0.2 * r, 0.1 * r, r * 0.86)), (r * 0.36, r * 0.27, r * 0.3), rot=(0, 0, j * 1.1))
    for q, (x0, x1) in enumerate(((0.3, -0.12), (-0.1, 0.24), (-0.34, -0.3))):  # the silk over it, crossed
        ring = []
        for j in range(15):
            a = math.pi * (j / 14)
            x = (x0 + (x1 - x0) * j / 14) * k
            w = math.sqrt(max(1.0 - (x / rx) ** 2, 0.05))
            lift = 1.0 + 0.88 * math.sin(a) ** 2 * (1.0 - 0.55 * empty)
            ring.append(c + Vector((x, ry * 1.13 * w * math.cos(a), rz * 1.06 * w * lift * math.sin(a) - 0.05)))
        for i in range(14):
            b.rod(m.team, ring[i], ring[i + 1], 0.042 * k, verts=7)
        for i in (0, 14):
            b.blob(m.team, ring[i], (0.05 * k, 0.05 * k, 0.06 * k))
    for e in (-1, 1):                                                        # loose ends of it
        p = c + Vector((-0.3 * k, ry * 0.95 * e, -0.02))
        b.box(m.team, p + Vector((-0.05, 0.03 * e, -0.12)), (0.12 * k, 0.02, 0.24 * k), bevel=0.01, rot=(0.12 * e, 0.25, 0))


def head(at, tilt, gape):
    """The front of her: eyes, crown of spines, the two scythes. tilt lifts it."""
    c, s_ = math.cos(tilt), math.sin(tilt)

    def on(x, y, z):
        return at + Vector((x * c - z * s_, y, x * s_ + z * c))
    k = 1.25 if YOUNG else 1.18
    b.blob(shell, on(0, 0, 0), (0.17 * k, 0.18 * k, 0.13 * k))
    b.blob(plate, on(-0.03, 0, 0.06 * k), (0.14 * k, 0.15 * k, 0.085 * k))
    eyes = ((0.125, 0.062, 0.055, 0.047), (0.09, 0.132, 0.05, 0.028), (0.085, 0.04, 0.115, 0.026), (0.03, 0.115, 0.105, 0.02))
    for x, y, z, r in (eyes[:2] if YOUNG else eyes):
        for e in (-1, 1):
            r1 = r * (1.45 if YOUNG else 1.0)
            b.blob(m.eye_red, on(x * k, y * e * k, z * k), (r1, r1, r1))
    if not YOUNG:
        for j, (y, l) in enumerate(((0.0, 0.3), (-0.085, 0.25), (0.085, 0.25), (-0.16, 0.18), (0.16, 0.18))):   # the crown
            b.cone(joint if j else plate, on(-0.06, y, 0.1), on(-0.06 - l * 0.8, y * 1.9, 0.1 + l * 0.75), 0.032, verts=6)
    for e in (-1, 1):                                                    # jaws: a thick root, then a scythe
        root = on(0.11 * k, 0.075 * e * k, -0.05)
        elbow = on(0.2 * k, (0.1 + 0.11 * gape) * e * k, -0.055)
        tip = on((0.29 - 0.05 * gape) * k, (0.02 + 0.13 * gape) * e * k, -0.13 - 0.02 * gape)
        b.cone(plate, root, elbow, 0.045 * k, verts=8, radius2=0.034 * k, smooth=True)
        b.cone(m.bone, elbow, tip, 0.033 * k, verts=8, radius2=0.004, smooth=True)
        b.rod(joint, on(0.1, 0.11 * e, -0.06), on(0.24 + 0.03 * gape, (0.15 + 0.1 * gape) * e, -0.1 + 0.06 * gape), 0.018, verts=6)  # palps
    if gape > 0.15:
        b.blob(m.ichor, on(0.17 * k, 0, -0.05), (0.05, 0.05 + 0.03 * gape, 0.045 * gape + 0.02))


def build(phase=None, rear=0.0, squeeze=0.0, gape=0.0, sway=0.0, lunge=0.0, sink=0.0, curl=0.0, splay=0.0, empty=0.0, lag=0.0, twitch=0.0):
    """phase: the walk (radians). rear lifts her front (and flings up the front legs), lunge throws her
    forward, squeeze draws the sac in, sway and lag swing it, sink drops her to the ground, curl folds the
    legs in under her, splay lets them slide out, empty lets the sac down, twitch jerks the legs."""
    whole.location, whole.rotation_euler = (0, 0, 0), (0, 0, 0)
    with b.rebuild("all"), b.under(whole):
        hz = (0.46 if not YOUNG else 0.34) - 0.24 * sink
        fore = Vector((0.16 + 0.16 * lunge - 0.08 * rear, 0.0, hz + 0.24 * rear - 0.03 * lunge))
        tilt = 0.55 * rear - 0.12 * lunge
        waist = Vector((-0.1 + 0.08 * lunge, 0.02 * sway, hz + 0.07 * rear))
        if YOUNG:
            b.blob(shell, fore, (0.2, 0.17, 0.13))
            b.blob(m.team, fore + Vector((-0.03, 0, 0.07)), (0.15, 0.13, 0.08))
            hind = waist + Vector((-0.2, 0.06 * sway, 0.06 + 0.03 * lag))
            b.blob(plate, hind, (0.2, 0.18, 0.17 * (1 - 0.3 * empty)))
            b.blob(skin[2 if empty < 0.5 else 0], hind + Vector((-0.04, 0, 0.05)), (0.15, 0.135, 0.13 * (1 - 0.3 * empty)))
        else:
            b.blob(shell, fore, (0.3, 0.24, 0.17))
            b.blob(shell, waist, (0.17, 0.14, 0.12))
            for j, (x, w) in enumerate(((0.14, 0.2), (0.0, 0.225), (-0.14, 0.2))):       # plates down her back, spined
                p = fore + Vector((x * math.cos(tilt), 0, 0.09 + x * math.sin(tilt)))
                b.blob(plate, p, (0.115, w, 0.09), rot=(0, -tilt - 0.25, 0))
                for e in (-1, 1):
                    b.cone(joint, p + Vector((0, w * 0.55 * e, 0.05)), p + Vector((-0.09, w * 0.95 * e, 0.19)), 0.026, verts=6)
            sac(waist + Vector((-0.52 + 0.04 * lunge, 0.09 * sway, 0.24 - 0.14 * sink - 0.06 * rear + 0.035 * lag)), 1.0, squeeze, empty)
        head(fore + Vector(((0.29 if not YOUNG else 0.17) * math.cos(tilt), 0, 0.02 + 0.29 * math.sin(tilt))), tilt * 0.7, gape)
        size = 0.62 if YOUNG else 1.0
        for s in (-1, 1):
            for i, ang in enumerate(LEG_ANGLES):
                root = fore + Vector((0.13 - 0.1 * i, 0.15 * s, -0.02 - (0.1 * i - 0.13) * math.sin(tilt)))
                d = Vector((math.cos(ang), math.sin(ang) * s, 0.0))
                step, lift = 0.0, 0.0
                if phase is not None:
                    f = phase + (0.0 if (i % 2 == 0) == (s > 0) else math.pi)
                    step, lift = 0.17 * math.cos(f), 0.15 * max(0.0, math.sin(f))
                hip = Vector((0.16 + 0.13 - 0.1 * i, 0.15 * s, 0.0))    # feet stay put while the body moves
                foot = hip + d * REACH[i] * (size if YOUNG else 1.0) * (1.0 + 0.22 * splay) + Vector((step, 0, lift))
                if not YOUNG:
                    foot = foot + Vector((0, 0, 0.0))
                knee = root.lerp(foot, 0.36)
                knee.z = max(root.z, lift) + (KNEE[i] - 0.18 * i % 0.05) * size * 0.72 * (1.0 - 0.55 * splay) + 0.25 * lift
                if i == 0 and rear > 0.0:                               # the front pair go up like arms
                    up = root + Vector((0.42, 0.5 * s, 0.72)) * size
                    foot = foot.lerp(up + Vector((0.2, 0.06 * s, 0.1)) * size, min(rear, 1.0))
                    knee = knee.lerp(root + Vector((0.1, 0.42 * s, 0.38)) * size, min(rear, 1.0))
                if i == 0 and lunge > 0.0:                              # and come down reaching
                    foot = foot + Vector((0.2 * lunge, -0.05 * s * lunge, 0))
                if curl > 0.0:                                          # a dead spider's fist
                    j = 0.1 * twitch * math.sin(i * 2.4 + s)
                    fold_k = root + (d * 0.36 + Vector((0, 0, -0.2 + j))) * size
                    fold_f = root + (d * 0.1 + Vector((-0.02, 0, -0.52 + j))) * size
                    knee, foot = knee.lerp(fold_k, curl), foot.lerp(fold_f, curl)
                leg(s, i, root, foot, knee, 0.72 if YOUNG else 1.0)


def stand_pose():
    build()


def walk_pose(t):
    a = t * math.tau
    build(phase=a, sway=0.8 * math.sin(a - 0.9), lag=math.sin(2 * a - 1.2), squeeze=0.25 * math.sin(2 * a), rear=0.04 + 0.04 * math.sin(2 * a))


def attack_pose(t):
    rear, lunge, squeeze, gape, lag = P.keyframes([
        (0.0, 0.0, 0.0, 0.0, 0.0, 0.0),
        (0.15, 0.55, 0.0, 0.5, 0.1, -0.6),
        (0.3, 1.0, 0.0, 1.0, 0.25, -1.0),        # up, legs flung wide, everything drawn in
        (0.42, 1.06, 0.0, 1.15, 0.35, -1.1),     # held
        (HIT, 0.0, 1.0, -0.9, 1.0, 1.2),         # and out
        (0.68, 0.05, 0.7, -0.3, 0.6, -0.5),
        (0.82, 0.02, 0.3, 0.25, 0.2, 0.35),      # the sac still wobbling
        (1.0, 0.0, 0.0, 0.0, 0.0, 0.0),
    ], t)
    build(rear=rear, lunge=lunge, squeeze=squeeze, gape=gape, lag=lag)


def death_pose(t, facing=0):
    """She rolls onto her back, always the way that shows it: her feet come over toward the top of
    the picture and she ends belly up, sac to the ground."""
    rear, sink, splay, roll, curl, empty, twitch = P.keyframes([
        (0.00, 0.35, 0.00, 0.00, 0.00, 0.00, 0.0, 0.0),
        (0.09, 0.70, 0.00, 0.10, 0.08, 0.00, 0.0, 0.0),      # the blow lifts her
        (0.20, 0.10, 0.55, 0.60, 0.10, 0.00, 0.0, 0.0),      # her legs slide out
        (0.32, 0.00, 0.80, 0.80, 0.45, 0.10, 0.1, 0.0),
        (0.44, 0.00, 0.60, 0.50, 1.50, 0.30, 0.2, 0.0),      # over she goes
        (0.54, 0.00, 0.40, 0.30, 2.70, 0.35, 0.3, 0.3),      # onto her back, too far
        (0.63, 0.00, 0.40, 0.35, 2.42, 0.25, 0.5, 0.8),      # rocks back, the legs fall open
        (0.73, 0.00, 0.40, 0.15, 2.55, 0.70, 0.7, -0.6),     # and fold
        (0.83, 0.00, 0.40, 0.10, 2.50, 0.62, 0.85, 1.0),     # one last twitch
        (0.92, 0.00, 0.40, 0.00, 2.52, 1.00, 1.0, 0.0),
        (1.00, 0.00, 0.40, 0.00, 2.52, 1.00, 1.0, 0.0),
    ], t)
    build(rear=rear, sink=sink, splay=splay, curl=curl, empty=empty, twitch=twitch, gape=0.5 * rear + 0.4 * empty)
    turn = facing * math.tau / C.DIRECTIONS
    side = 1.0 if math.cos(turn) >= -0.01 else -1.0
    whole.rotation_euler = (side * roll, 0.0, 0.0)
    up = 0.5 * (1.0 - math.cos(roll))
    k = 0.62 if YOUNG else 1.0
    whole.location = (0.0, -side * math.sin(roll) * 0.25 * k, k * (0.66 * up + 0.16 * math.sin(min(roll, math.pi)) ** 2))


death_pose.per_facing = True

if __name__ == "__main__":
    stand_pose()
    P.render(b, NAME)
    if "--still" in sys.argv:
        sys.exit(0)
    P.render_anim(b, NAME + "_walk", 8, walk_pose)
    P.render_anim(b, NAME + "_attack", 10, attack_pose)
    P.render_anim(b, NAME + "_death", 12, death_pose)
    print("DONE")
