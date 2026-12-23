"""Gnawer: a dog-sized plague rat bred in the Warrens. A hunched, mangy body with a ridge of
bristles, bald pink patches, a long scabbed tail, a blunt head all incisors with burning red
eyes, a team-colour rag tied round its neck and a rusted iron ring through one ear.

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
HIT = 0.5


def build(arch=0.0, rear=0.0, reach=0.0, gape=0.0, tail=0.0, feet=None):
    """arch bows the back up, rear lifts the front, reach pushes the head forward, gape opens the
    jaws, tail swings the tail; feet: {(side, end): (x, z)} offsets of each paw."""
    with b.rebuild("all"):
        hz = 0.38
        back = Vector((-0.32, 0.0, hz + 0.05))
        mid = Vector((-0.05, 0.0, hz + 0.1 + 0.08 * arch))
        front = Vector((0.2 + 0.05 * reach, 0.0, hz + 0.05 + 0.18 * rear))
        b.blob(m.fur, back, (0.24, 0.2, 0.19))
        b.blob(m.fur, mid, (0.25, 0.19, 0.18))
        b.blob(m.fur, front, (0.18, 0.16, 0.16))
        b.blob(m.fur_mange, mid + Vector((0.02, 0.14, 0.03)), (0.1, 0.06, 0.07))       # bald patches
        b.blob(m.fur_mange, back + Vector((-0.05, -0.15, 0.04)), (0.08, 0.06, 0.06))
        for k in range(7):  # a ridge of bristles along the spine
            p = back.lerp(front, k / 6) + Vector((0, 0, 0.16 + 0.04 * math.sin(k / 6 * math.pi)))
            b.cone(m.fur, p - Vector((0, 0, 0.04)), p + Vector((-0.06, 0, 0.09)), 0.035, verts=5)
        # The head: blunt snout, big yellow incisors, red eyes, ragged ears.
        head = front + Vector((0.2 + 0.12 * reach, 0.0, 0.02 + 0.08 * rear - 0.05 * reach))
        b.blob(m.fur, head, (0.15, 0.12, 0.11))
        snout = head + Vector((0.15, 0, -0.02))
        b.blob(m.fur_mange, snout + Vector((0, 0, 0.02 * gape)), (0.09, 0.07, 0.055))
        b.blob(m.flesh, snout + Vector((0.07, 0, 0.0)), (0.025, 0.03, 0.02))           # nose
        b.blob(m.fur_mange, snout - Vector((0.02, 0, 0.06 + 0.07 * gape)), (0.07, 0.055, 0.03))  # lower jaw
        b.box(m.tooth, snout + Vector((0.06, 0, -0.06)), (0.02, 0.05, 0.07), bevel=0.005)
        b.box(m.tooth, snout + Vector((0.05, 0, -0.1 - 0.07 * gape)), (0.02, 0.04, 0.05), bevel=0.005)
        if gape > 0.3:
            b.blob(m.flesh, snout - Vector((0.0, 0, 0.05 + 0.03 * gape)), (0.05, 0.04, 0.02 * gape))
        for s in (-1, 1):
            b.blob(m.eye_red, head + Vector((0.09, 0.07 * s, 0.05)), (0.025, 0.022, 0.022))
            b.blob(m.fur_mange, head + Vector((-0.04, 0.1 * s, 0.11)), (0.03, 0.07, 0.08), rot=(0.4 * s, 0, 0))
        b.ring(m.rust, head + Vector((-0.04, 0.16, 0.12)), 0.035, 0.01, axis="Y")
        b.ring(m.team, front.lerp(head, 0.55), 0.13, 0.04, axis="X")                     # neck rag
        b.box(m.team, front.lerp(head, 0.55) + Vector((0.02, 0.0, -0.14)), (0.05, 0.1, 0.12), bevel=0.02)
        # The tail: long and scabbed, whipping.
        t0 = back - Vector((0.2, 0, 0.0))
        pts = [t0]
        for k in range(1, 6):
            pts.append(t0 + Vector((-0.17 * k, 0.12 * tail * math.sin(k * 0.8), 0.05 * k - 0.025 * k * k)))
        A_root = pts
        for k in range(5):
            b.rod(m.fur_mange, A_root[k], A_root[k + 1], 0.04 - 0.006 * k, verts=8)
        # Legs: thin, clawed.
        feet = feet or {}
        for s in (-1, 1):
            for end, base, top in (("front", front, Vector((0.12, 0.12, 0.0))), ("back", back, Vector((-0.02, 0.14, 0.0)))):
                fx, fz = feet.get((s, end), (0.0, 0.0))
                hip = base + Vector((0.0, 0.12 * s, -0.08))
                paw = Vector((base.x + top.x + fx, top.y * s * 1.1, 0.03 + fz))
                if end == "front" and rear > 0:
                    paw.z += 0.25 * rear
                    paw.x += 0.1 * rear
                knee = hip.lerp(paw, 0.5) + Vector((-0.06 if end == "front" else 0.08, 0, 0.0))
                b.rod(m.fur, hip, knee, 0.05, verts=8)
                b.rod(m.fur_mange, knee, paw, 0.03, verts=8)
                for j in (-1, 0, 1):
                    b.cone(m.tooth, paw, paw + Vector((0.06, 0.02 * j, -0.02)), 0.01, verts=4)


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
