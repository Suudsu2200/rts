"""Gnawer: a plague rat that died in the Warrens and was not allowed to stop. A small, cringing
thing: furred and whole on its left side, and on its right the hide has worn away from the ribs,
with only dark behind them. Two stubs of horn (one snapped) between big ragged ears, red dots for
eyes, and the end of its tail down to the bones. It means to look dreadful, and doesn't quite
manage it. A team-colour rag is tied round its neck, a rusted ring through one ear.

Renders the standing sprite plus two animations:
  gnawer_walk    8 frames: a skittering bound, the back arching and the tail whipping.
  gnawer_attack  6 frames: it rears, then lunges and bites (t = HIT).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/gnawer.py [-- --still]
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
b = C.Builder("gnawer")
fur = C.material("gnawer_fur", (0.15, 0.118, 0.108), rough=0.95)
fur_wet = C.material("gnawer_fur_wet", (0.075, 0.056, 0.054), rough=0.6)
skin = C.material("gnawer_skin", (0.25, 0.13, 0.125), rough=0.7)
bone = C.material("gnawer_bone", (0.44, 0.35, 0.22), rough=0.55)
bone_old = C.material("gnawer_bone_old", (0.2, 0.12, 0.07), rough=0.7)
pit = C.material("gnawer_pit", (0.02, 0.002, 0.004), rough=1.0)
horn = C.material("gnawer_horn", (0.1, 0.06, 0.05), rough=0.4)
HIT = 0.5


def build(arch=0.0, rear=0.0, reach=0.0, gape=0.0, tail=0.0, feet=None):
    """arch bows the back up, rear lifts the front, reach pushes the head forward, gape opens the
    jaws, tail swings the tail; feet: {(side, end): (x, z)} offsets of each paw."""
    with b.rebuild("all"):
        hz = 0.38
        back = Vector((-0.32, 0.0, hz + 0.04))
        mid = Vector((-0.05, 0.0, hz + 0.1 + 0.08 * arch))
        front = Vector((0.2 + 0.05 * reach, 0.0, hz + 0.05 + 0.18 * rear))
        # Haunches and shoulders, and between them hide on its left, bare ribs on its right.
        b.blob(fur, back + Vector((-0.02, 0, 0)), (0.18, 0.175, 0.17))
        for s in (-1, 1):
            b.blob(fur, back + Vector((0.0, 0.1 * s, -0.04)), (0.13, 0.08, 0.13))
        b.blob(fur, front + Vector((0.03, 0, 0)), (0.135, 0.145, 0.148))
        b.blob(skin, back + Vector((-0.06, -0.145, 0.05)), (0.07, 0.04, 0.05))
        b.blob(skin, back + Vector((0.02, 0.13, 0.1)), (0.05, 0.035, 0.035))
        belly = back.lerp(front, 0.54)
        belly.z = mid.z - 0.02
        b.blob(fur, belly + Vector((0.0, 0.055, 0.0)), (0.25, 0.125, 0.155))
        b.blob(pit, belly + Vector((0.0, -0.02, -0.005)), (0.22, 0.118, 0.125))
        for k in range(4):  # few and thick, with the dark showing between: the whole rat is some 30 px long
            f = 0.2 + 0.2 * k
            top = back.lerp(front, f)
            top.z = back.lerp(mid, f * 2).z if f < 0.5 else mid.lerp(front, f * 2 - 1).z
            swell = 1.0 - 0.1 * abs(k - 1.8)
            pts = []
            for j in range(6):
                a = 0.12 + 2.35 * j / 5
                pts.append(Vector((top.x - 0.035 * math.sin(a) - 0.012 * j, -0.168 * swell * math.sin(a), top.z - 0.02 + 0.15 * swell * math.cos(a))))
            for j in range(5):
                r0 = 0.027 - 0.0025 * j
                b.cone(bone, pts[j], pts[j + 1], r0, verts=8, radius2=r0 - 0.0025, smooth=True)
                b.blob(bone, pts[j], (r0,) * 3)
        # The spine, bare along the hollow, and what's left of its bristles either end.
        for k in range(8):
            f = k / 7
            p = back.lerp(front, f)
            p.z = (back.lerp(mid, f * 2).z if f < 0.5 else mid.lerp(front, f * 2 - 1).z) + 0.135 + 0.02 * math.sin(f * math.pi)
            b.blob(bone_old, p, (0.03, 0.03, 0.028))
            b.cone(bone_old, p, p + Vector((-0.035, 0, 0.07)), 0.02, verts=6, smooth=True)
        for k in range(4):                                                              # the hide's worn edge
            end = back + Vector((0.1, -0.13, 0.08 - 0.06 * k)) if k < 2 else front + Vector((-0.04, -0.125, 0.08 - 0.07 * (k - 2)))
            b.cone(fur, end, end + Vector((0.09 if k < 2 else -0.08, -0.01, -0.03)), 0.04, verts=6)
        for k in range(5):                                                              # and tufts along the whole side
            p = back.lerp(front, 0.1 + 0.2 * k) + Vector((0, 0.13, 0.09))
            b.cone(fur_wet, p, p + Vector((-0.1, 0.035, 0.015)), 0.035, verts=5)
        for k in range(4):
            p = front + Vector((-0.03 + 0.05 * k, 0.03 * (-1) ** k, 0.12 - 0.015 * k))
            b.cone(fur_wet, p, p + Vector((-0.08, 0.02 * (-1) ** k, 0.09)), 0.03, verts=5)
            p = back + Vector((-0.1 + 0.05 * k, 0.035 * (-1) ** k, 0.13))
            b.cone(fur_wet, p, p + Vector((-0.08, 0.02 * (-1) ** k, 0.08)), 0.03, verts=5)
        # The head: a round, soft one, with big ragged ears, dot eyes and two front teeth.
        head = front + Vector((0.2 + 0.12 * reach, 0.0, 0.0 + 0.09 * rear - 0.04 * reach))
        b.blob(fur, head, (0.155, 0.132, 0.12))
        snout = head + Vector((0.155, 0, -0.025))
        b.blob(skin, snout + Vector((0, 0, 0.02 * gape)), (0.09, 0.068, 0.056))
        b.blob(horn, snout + Vector((0.082, 0, 0.018)), (0.024, 0.03, 0.022))            # nose
        b.blob(skin, snout - Vector((0.02, 0, 0.055 + 0.07 * gape)), (0.07, 0.05, 0.028))
        b.box(m.tooth, snout + Vector((0.062, 0, -0.06)), (0.02, 0.052, 0.07), bevel=0.005)
        b.box(m.tooth, snout + Vector((0.05, 0, -0.095 - 0.07 * gape)), (0.02, 0.04, 0.04), bevel=0.005)
        if gape > 0.3:
            b.blob(m.flesh, snout - Vector((0.0, 0, 0.05 + 0.03 * gape)), (0.05, 0.04, 0.02 * gape))
        for s in (-1, 1):
            b.blob(m.eye_red, head + Vector((0.095, 0.078 * s, 0.055)), (0.028, 0.025, 0.025))
            ear = head + Vector((-0.055, 0.112 * s, 0.1))
            b.blob(fur, ear - Vector((0.012, 0, 0)), (0.035, 0.078, 0.09), rot=(0.55 * s, -0.25, 0))
            b.blob(skin, ear + Vector((0.026, 0, 0.012)), (0.026, 0.062, 0.074), rot=(0.55 * s, -0.25, 0))
        b.cone(fur, head + Vector((-0.06, -0.15, 0.13)), head + Vector((-0.09, -0.2, 0.2)), 0.04, verts=5)    # one is ragged
        b.ring(m.rust, head + Vector((-0.05, 0.17, 0.12)), 0.035, 0.011, axis="Y")
        h0 = head + Vector((0.0, 0.05, 0.095))
        b.cone(horn, h0, h0 + Vector((-0.03, 0.022, 0.07)), 0.034, verts=8, radius2=0.026, smooth=True)
        b.blob(horn, h0 + Vector((-0.03, 0.022, 0.07)), (0.026,) * 3)
        b.cone(bone_old, h0 + Vector((-0.03, 0.022, 0.07)), h0 + Vector((-0.015, 0.03, 0.145)), 0.026, verts=8, smooth=True)
        h1 = head + Vector((0.0, -0.05, 0.095))
        b.cone(horn, h1, h1 + Vector((-0.025, -0.02, 0.055)), 0.034, verts=8, radius2=0.028)
        b.blob(bone, h1 + Vector((-0.025, -0.02, 0.055)), (0.025, 0.025, 0.011))
        neck = front.lerp(head, 0.5)
        b.ring(m.team, neck, 0.135, 0.06, axis="X")                                    # neck rag
        b.box(m.team, neck + Vector((0.02, 0.0, -0.14)), (0.07, 0.15, 0.15), bevel=0.02)
        for s, long in ((1, 0.15), (-1, 0.1)):                                          # its ends trailing over the shoulder
            b.cone(m.team, neck + Vector((-0.02, 0.05 * s, 0.13)), neck + Vector((-0.03 - long, 0.09 * s, 0.12)), 0.065, verts=6)
        # The tail: scabbed skin at the root, bare little bones after that.
        t0 = back - Vector((0.16, 0, -0.02))
        pts = [t0]
        for k in range(1, 8):
            pts.append(t0 + Vector((-0.125 * k, 0.12 * tail * math.sin(k * 0.6), 0.036 * k - 0.0125 * k * k)))
        for k in range(7):
            if k < 3:
                b.cone(skin, pts[k], pts[k + 1], 0.04 - 0.006 * k, verts=8, radius2=0.034 - 0.006 * k, smooth=True)
                b.blob(skin, pts[k + 1], (0.034 - 0.006 * k,) * 3)
            else:
                b.rod(bone_old, pts[k], pts[k + 1], 0.009, verts=6)
                for j in (0.25, 0.75):
                    w = 0.024 - 0.0025 * (k - 3)
                    b.blob(bone, pts[k].lerp(pts[k + 1], j), (0.02, w, w))
        # Legs: skin and knuckle, clawed.
        feet = feet or {}
        for s in (-1, 1):
            for end, base, top in (("front", front, Vector((0.12, 0.12, 0.0))), ("back", back, Vector((-0.02, 0.14, 0.0)))):
                fx, fz = feet.get((s, end), (0.0, 0.0))
                hip = base + Vector((0.0, 0.12 * s, -0.08))
                paw = Vector((base.x + top.x + fx, top.y * s * 1.1, 0.03 + fz))
                if end == "front" and rear > 0:
                    paw.z += 0.25 * rear
                    paw.x += 0.1 * rear
                knee = hip.lerp(paw, 0.5) + Vector((-0.07 if end == "front" else 0.09, 0.02 * s, 0.015))
                b.cone(fur, hip, knee, 0.05, verts=8, radius2=0.03, smooth=True)
                b.blob(skin, knee, (0.034,) * 3)
                b.cone(skin, knee, paw, 0.026, verts=8, radius2=0.019, smooth=True)
                b.blob(skin, paw, (0.036, 0.03, 0.02))
                for j in (-1, 0, 1):
                    b.cone(horn, paw + Vector((0.015, 0.018 * j, 0.0)), paw + Vector((0.085, 0.032 * j, -0.02)), 0.013, verts=5)


def stand_pose():
    build(arch=0.3, tail=0.4)


def walk_pose(t):
    """A bounding skitter: front pair, then back pair."""
    a = t * math.tau
    feet = {}
    for s in (-1, 1):
        f = a + (0.3 if s > 0 else 0.0)
        feet[(s, "front")] = (0.12 * math.cos(f), 0.08 * max(0.0, math.sin(f)))
        g = f + math.pi
        feet[(s, "back")] = (0.14 * math.cos(g), 0.08 * max(0.0, math.sin(g)))
    build(arch=0.3 + 0.3 * math.sin(a), rear=0.08 * math.sin(a), tail=math.sin(a - 1.0), feet=feet)


def attack_pose(t):
    rear, reach, gape = P.keyframes([
        (0.0, 0.0, 0.0, 0.0),
        (0.3, 0.6, -0.2, 0.9),
        (HIT, 0.0, 1.0, 0.1),
        (0.7, 0.0, 0.6, 0.2),
        (1.0, 0.0, 0.0, 0.0),
    ], t)
    build(arch=0.3 + 0.3 * rear, rear=rear, reach=reach, gape=gape, tail=0.6 * rear)


def death_pose(t, facing=0):
    """A squeak, a hop, and it rolls over on its back with its paws in the air. One foot kicks."""
    roll, arch, gape, tail, kick = P.keyframes([
        (0.00, 0.00, 0.3, 0.0, 0.4, 0.0), (0.10, 0.00, 1.0, 1.0, -1.0, 0.0), (0.24, 0.55, 0.8, 0.8, 1.0, 0.0), (0.38, 1.60, 0.6, 0.6, 1.4, 0.3),
        (0.50, 2.95, 0.3, 0.5, 0.6, 1.0), (0.62, 2.45, 0.2, 0.4, -0.8, -0.6), (0.74, 2.75, 0.2, 0.4, 0.4, 0.8), (0.88, 2.62, 0.2, 0.4, 0.0, -0.2), (1.00, 2.65, 0.2, 0.4, 0.0, 0.0)], t)
    curl = min(roll / 2.6, 1.0)
    feet = {(s, e): (0.05 * curl * (1 if e == "back" else -1) + 0.07 * kick * (e == "back" and s > 0), 0.1 * curl) for s in (-1, 1) for e in ("front", "back")}
    build(arch=arch, gape=gape, tail=tail, feet=feet)
    P.roll_over(b, facing, roll, 0.27, hop=0.2 * math.sin(math.pi * min(t / 0.45, 1.0)))


death_pose.per_facing = True


stand_pose()
P.render(b, "gnawer")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "gnawer_walk", 8, walk_pose)
P.render_anim(b, "gnawer_attack", 6, attack_pose)
P.render_anim(b, "gnawer_death", 9, death_pose)
print("DONE")
