"""Gnawer: a plague rat that died in the Warrens and was not allowed to stop. A starved, cringing
little thing, its hide rotted away from the ribs with something burning where its heart was;
vertebrae and the end of its tail picked bare, half its face down to the skull, two stubs of horn
coming through (one snapped), and eyes too big and too bright for it. It carries its head low.
A team-colour rag is tied round its neck, a rusted ring through what's left of one ear.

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
fur = C.material("gnawer_fur", (0.052, 0.043, 0.048), rough=0.95)
fur_wet = C.material("gnawer_fur_wet", (0.022, 0.016, 0.02), rough=0.6)
skin = C.material("gnawer_skin", (0.25, 0.13, 0.125), rough=0.7)
rot = C.material("gnawer_rot", (0.085, 0.006, 0.01), rough=0.35)
bone = C.material("gnawer_bone", (0.44, 0.35, 0.22), rough=0.55)
bone_old = C.material("gnawer_bone_old", (0.2, 0.12, 0.07), rough=0.7)
pit = C.material("gnawer_pit", (0.02, 0.002, 0.004), rough=1.0)
ember = C.material("gnawer_ember", (1.0, 0.045, 0.01), rough=0.4, emit=1.15)
ember_hot = C.material("gnawer_ember_hot", (1.0, 0.38, 0.06), rough=0.3, emit=1.6)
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
        # Haunches and shoulders still have their hide; it's sunk to nothing between them.
        b.blob(fur, back + Vector((-0.02, 0, 0)), (0.17, 0.165, 0.165))
        for s in (-1, 1):
            b.blob(fur, back + Vector((0.0, 0.11 * s, -0.04)), (0.13, 0.075, 0.13))
        b.blob(fur, front + Vector((0.03, 0, 0)), (0.125, 0.14, 0.145))
        b.blob(skin, back + Vector((-0.06, -0.14, 0.05)), (0.07, 0.04, 0.05))
        b.blob(rot, back + Vector((-0.02, 0.13, 0.08)), (0.055, 0.04, 0.045))
        # The open chest: a dark hollow, and what possesses it glowing inside.
        belly = back.lerp(front, 0.54)
        belly.z = mid.z - 0.035
        b.blob(pit, belly, (0.225, 0.118, 0.122))
        b.blob(rot, belly - Vector((0, 0, 0.09)), (0.2, 0.09, 0.05))
        for s in (-1, 1):
            b.blob(rot, belly + Vector((-0.06, 0.07 * s, 0.03)), (0.12, 0.055, 0.07))
            b.blob(ember, belly + Vector((0.045, 0.07 * s, 0.04)), (0.085, 0.06, 0.066))
            b.blob(ember_hot, belly + Vector((0.055, 0.092 * s, 0.05)), (0.035, 0.037, 0.032))
        # Ribs, sprung from the spine and curling under; one is snapped off short. (Few and thick,
        # with the dark showing between: in the game the whole rat is some 30 px long.)
        for k in range(4):
            f = 0.2 + 0.2 * k
            top = back.lerp(front, f)
            top.z = back.lerp(mid, f * 2).z if f < 0.5 else mid.lerp(front, f * 2 - 1).z
            swell = 1.0 - 0.1 * abs(k - 1.8)
            for s in (-1, 1):
                pts = []
                for j in range(6):
                    a = 0.12 + 2.35 * j / 5
                    pts.append(Vector((top.x - 0.035 * math.sin(a) - 0.012 * j, 0.168 * swell * math.sin(a) * s, top.z - 0.02 + 0.15 * swell * math.cos(a))))
                if k == 1 and s > 0:
                    pts = pts[:4]
                for j in range(len(pts) - 1):
                    r0 = 0.027 - 0.0025 * j
                    b.cone(bone if j < 3 else bone_old, pts[j], pts[j + 1], r0, verts=8, radius2=r0 - 0.0025, smooth=True)
                    b.blob(bone if j < 3 else bone_old, pts[j], (r0,) * 3)
        for k, s, z in ((0, -1, 0.05), (1, 1, 0.02), (2, -1, 0.09), (3, -1, -0.02), (3, 1, 0.08), (0, 1, 0.07)):  # sinew still strung between them
            p = back.lerp(front, 0.2 + 0.2 * k) + Vector((-0.02, 0.15 * s, z + 0.02))
            b.cone(rot, p, p + Vector((0.12, 0.004 * s, -0.045)), 0.021, verts=6, radius2=0.012, smooth=True)
        # The spine, bare along the hollow, and what's left of its bristles either end.
        for k in range(8):
            f = k / 7
            p = back.lerp(front, f)
            p.z = (back.lerp(mid, f * 2).z if f < 0.5 else mid.lerp(front, f * 2 - 1).z) + 0.135 + 0.02 * math.sin(f * math.pi)
            b.blob(bone_old, p, (0.03, 0.03, 0.028))
            b.cone(bone_old, p, p + Vector((-0.035, 0, 0.07)), 0.02, verts=6, smooth=True)
        for k in range(7):                                                              # hide hanging in tatters
            for s in (-1, 1):
                end = back + Vector((0.1, 0.13 * s, 0.09 - 0.05 * k * 0.6)) if k < 4 else front + Vector((-0.04, 0.125 * s, 0.09 - 0.07 * (k - 4)))
                away = Vector((0.11, 0.01 * s, -0.045)) if k < 4 else Vector((-0.1, 0.012 * s, -0.04))
                b.cone(fur_wet if k % 2 else fur, end, end + away * (0.7 + 0.3 * ((k * 5) % 3) / 2), 0.038, verts=6)
        for k in range(4):
            p = front + Vector((-0.03 + 0.05 * k, 0.03 * (-1) ** k, 0.12 - 0.015 * k))
            b.cone(fur_wet, p, p + Vector((-0.08, 0.02 * (-1) ** k, 0.09)), 0.03, verts=5)
            p = back + Vector((-0.1 + 0.05 * k, 0.035 * (-1) ** k, 0.13))
            b.cone(fur_wet, p, p + Vector((-0.08, 0.02 * (-1) ** k, 0.08)), 0.03, verts=5)
        # The head, hung low: one side furred, the other down to the skull.
        head = front + Vector((0.2 + 0.12 * reach, 0.0, -0.015 + 0.1 * rear - 0.03 * reach))
        b.blob(fur, head, (0.14, 0.115, 0.105))
        b.blob(bone, head + Vector((0.035, -0.04, 0.02)), (0.118, 0.085, 0.092))
        b.blob(fur, head + Vector((0.02, 0.05, 0.02)), (0.12, 0.072, 0.092))
        snout = head + Vector((0.15, 0, -0.03))
        b.blob(skin, snout + Vector((0, 0.012, 0.02 * gape)), (0.09, 0.055, 0.05))
        b.blob(bone, snout + Vector((-0.012, -0.022, 0.02 * gape + 0.004)), (0.088, 0.045, 0.048))
        b.blob(pit, snout + Vector((0.075, 0, 0.01)), (0.018, 0.026, 0.018))            # nose, long gone
        b.blob(bone_old, snout - Vector((0.02, 0, 0.055 + 0.07 * gape)), (0.075, 0.045, 0.022))
        for s in (-1, 1):
            b.cone(m.tooth, snout + Vector((0.065, 0.018 * s, -0.02)), snout + Vector((0.075, 0.022 * s, -0.12)), 0.018, verts=6)
            b.cone(m.tooth, snout + Vector((0.045, 0.014 * s, -0.06 - 0.07 * gape)), snout + Vector((0.055, 0.016 * s, 0.0 - 0.05 * gape)), 0.013, verts=6)
            for k in range(2):
                b.cone(m.tooth, snout + Vector((0.025 - 0.04 * k, 0.045 * s, -0.02)), snout + Vector((0.025 - 0.04 * k, 0.048 * s, -0.065)), 0.011, verts=5)
        if gape > 0.3:
            b.blob(ember, snout - Vector((0.01, 0, 0.035 + 0.03 * gape)), (0.06, 0.035, 0.022 * gape))
        for s in (-1, 1):
            big = 1.0 if s > 0 else 1.18                                               # the bare socket burns bigger
            at = head + Vector((0.09, 0.066 * s, 0.05))
            b.blob(pit, at - Vector((0.008, 0, 0)), (0.052 * big, 0.048 * big, 0.048 * big))
            b.blob(ember, at + Vector((0.01, 0.008 * s, 0.008)), (0.045 * big, 0.04 * big, 0.04 * big))
            b.blob(ember_hot, at + Vector((0.034, 0.018 * s, 0.024)), (0.021 * big,) * 3)
        # Ears laid back, one torn down to a stump; stubs of horn between them.
        b.blob(skin, head + Vector((-0.075, 0.1, 0.075)), (0.06, 0.03, 0.055), rot=(0.7, -0.6, 0.3))
        b.blob(fur, head + Vector((-0.085, 0.104, 0.082)), (0.065, 0.026, 0.06), rot=(0.7, -0.6, 0.3))
        b.cone(skin, head + Vector((-0.05, -0.08, 0.06)), head + Vector((-0.11, -0.13, 0.1)), 0.035, verts=5)
        b.ring(m.rust, head + Vector((-0.1, 0.13, 0.08)), 0.032, 0.01, axis="Y")
        h0 = head + Vector((-0.01, 0.055, 0.08))
        b.cone(horn, h0, h0 + Vector((-0.05, 0.05, 0.09)), 0.04, verts=8, radius2=0.03, smooth=True)
        b.blob(horn, h0 + Vector((-0.05, 0.05, 0.09)), (0.03,) * 3)
        b.cone(bone_old, h0 + Vector((-0.05, 0.05, 0.09)), h0 + Vector((-0.02, 0.07, 0.2)), 0.03, verts=8, smooth=True)
        h1 = head + Vector((-0.01, -0.06, 0.08))
        b.cone(horn, h1, h1 + Vector((-0.04, -0.04, 0.075)), 0.04, verts=8, radius2=0.032)
        b.blob(bone, h1 + Vector((-0.04, -0.04, 0.075)), (0.029, 0.029, 0.012))
        neck = front.lerp(head, 0.5)
        b.ring(m.team, neck, 0.125, 0.042, axis="X")                                    # neck rag
        b.box(m.team, neck + Vector((0.02, 0.0, -0.14)), (0.05, 0.1, 0.12), bevel=0.02)
        for s, long in ((1, 0.15), (-1, 0.1)):                                          # its ends trailing over the shoulder
            b.cone(m.team, neck + Vector((-0.02, 0.05 * s, 0.13)), neck + Vector((-0.03 - long, 0.09 * s, 0.12)), 0.042, verts=6)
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
                bare = end == "front" and s < 0
                b.cone(bone if bare else skin, knee, paw, 0.021 if bare else 0.026, verts=8, radius2=0.019, smooth=True)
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


stand_pose()
P.render(b, "gnawer")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "gnawer_walk", 8, walk_pose)
P.render_anim(b, "gnawer_attack", 6, attack_pose)
print("DONE")
