"""Gryphon: a great eagle-lion the Faedrel ride to war. A tawny lion's body and hind legs, the
chest, neck and head of a white eagle with a hooked gold beak and glowing teal eyes, scaled gold
eagle forelegs with black talons, vast wings of brown feathers banded in cream, a lion's tail
with a dark tuft. A team-coloured saddle cloth and neck band, its harness wound with living vine
and glowing leaves.

It flies from birth, so the walk is its flight. Renders the standing sprite plus three
animations:
  gryphon_walk    8 frames: flight. The wings beat (a hard downstroke, a slower recovery), the
                  body bobs on each stroke, legs tucked, tail streaming.
  gryphon_attack  6 frames: it rears, then lunges and rakes with its talons and beak (t = HIT).
  gryphon_cast    8 frames: the Battle Screech. It rears back with wings flung up, then drives
                  its head forward, beak gaping (released at t = 0.45).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/gryphon.py [-- --still]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

NAME = "gryphon"
C.reset_scene()
m = F.Mats()
fur = C.material("lion_fur", (0.42, 0.25, 0.09), rough=0.85)
fur_dark = C.material("lion_fur_dark", (0.2, 0.11, 0.04), rough=0.9)
white = C.material("eagle_white", (0.8, 0.78, 0.72), rough=0.75)
beak = C.material("beak_gold", (0.85, 0.55, 0.08), rough=0.35)
scale = C.material("leg_scale", (0.7, 0.48, 0.1), rough=0.5)
talon = C.material("talon", (0.03, 0.025, 0.02), rough=0.3)
feather = C.material("feather_brown", (0.16, 0.08, 0.03), rough=0.8)
feather_band = C.material("feather_band", (0.62, 0.55, 0.42), rough=0.8)
mouth = C.material("gryphon_mouth", (0.25, 0.03, 0.03), rough=0.6)
b = C.Builder("gryphon")
HIT = 0.45


def raw_mesh(mat, verts, faces):
    """A part from raw vertices and faces (an open sheet: the wing's inner surface)."""
    if hasattr(b, "sheet"):                              # art/soft/render.py, which needs no Blender
        return b.sheet(mat, verts, faces)
    import bmesh
    import bpy
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    for sel in bpy.context.selected_objects:
        sel.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = 0.02
    return b._finish(o, mat, smooth=False)


def wings(root_z, beat, spread=1.0):
    """Both wings from the shoulders. beat -1 (down) .. 1 (up); the primaries lag and whip."""
    for s in (-1, 1):
        root = Vector((0.12, s * 0.22, root_z))
        ang = 0.6 * beat + 0.15
        tip_ang = 0.85 * beat + 0.05

        def out(length, a, back):
            return Vector((-back, s * length * math.cos(a) * spread, length * math.sin(a) * spread))

        wrist = root + out(0.45, ang, 0.05)
        tip = wrist + out(0.5, tip_ang, 0.22)
        b.rod(fur_dark, root, wrist, 0.07, verts=10)
        b.rod(feather, wrist, tip, 0.04, verts=8)
        b.blob(fur_dark, root.lerp(wrist, 0.5) + Vector((0.0, 0, 0.02)), (0.12, 0.16, 0.05))  # coverts
        trail_root = root + Vector((-0.5, s * 0.03, -0.02))
        verts = [root, wrist, tip, trail_root]
        feathers = []
        for k in range(14):  # the flight feathers fanning back from the arm, overlapping
            f = k / 13
            base = root.lerp(wrist, min(f * 1.7, 1.0)) if f < 0.6 else wrist.lerp(tip, (f - 0.6) / 0.4)
            length = 0.3 + 0.16 * math.sin(f * math.pi)
            sweep = Vector((-length, s * 0.06 * f, -0.03 - 0.08 * (1 - f) * abs(beat)))
            end = base + sweep.lerp(tip - wrist, 0.35 * f)
            b.rod(feather, base, end, 0.06, verts=6)
            b.cone(feather_band, end, end + (end - base).normalized() * 0.07, 0.055, verts=6)
            if k % 3 == 0:
                feathers.append(end)
        verts += feathers
        n = len(feathers)
        faces = [[0, 3, 4], [1, 2, 4 + n - 1]] + [[0 if k < n // 2 else 1, 4 + k, 5 + k] for k in range(n - 1)]
        raw_mesh(feather, verts, faces)


def build(lift=0.0, pitch=0.0, beat=0.5, spread=1.0, head_back=0.0, gape=0.0, fore=None, hind=None, tail_sw=0.0):
    """The whole gryphon for one pose. lift raises it, pitch tilts the front up (+) or down; fore
    and hind are the forefoot and hind-foot offsets (None: tucked in flight)."""
    with b.rebuild("all"):
        def at(x, y, z):  # a point on the body, pitched about its middle and lifted
            c, s_ = math.cos(pitch), math.sin(pitch)
            return Vector((x * c - (z - 0.75) * s_, y, 0.75 + x * s_ + (z - 0.75) * c + lift))

        # Lion's body and haunches, the feathered eagle chest in front.
        b.blob(fur, at(-0.15, 0, 0.75), (0.5, 0.27, 0.26))
        b.blob(fur, at(-0.5, 0, 0.75), (0.24, 0.3, 0.27))
        b.blob(white, at(0.3, 0, 0.82), (0.26, 0.26, 0.3))
        # Saddle cloth in team colour, a harness of vine with glowing leaves.
        b.blob(m.team, at(-0.12, 0, 0.98), (0.3, 0.29, 0.06))
        for s in (-1, 1):
            b.box(m.team, at(-0.12, 0.27 * s, 0.82), (0.32, 0.03, 0.22), bevel=0.02)
        b.ring(m.bark_light, at(0.05, 0, 0.78), 0.27, 0.02, axis="X")
        for k in range(4):
            a = k * 1.6
            b.blob(m.glow if k % 2 else m.leaf, at(0.05, math.cos(a) * 0.27, 0.78 + math.sin(a) * 0.27), (0.035, 0.025, 0.02))
        # Neck and head, pulled back for the screech, beak gaping.
        neck = at(0.48, 0, 1.0)
        head = at(0.68 - 0.18 * head_back, 0, 1.22 + 0.06 * head_back)
        b.rod(white, neck, head, 0.15, verts=14)
        b.ring(m.team, neck.lerp(head, 0.35), 0.15, 0.03, axis="X")
        b.blob(white, head, (0.16, 0.13, 0.14))
        fwd = (head - neck).normalized()
        fwd = Vector((fwd.x, 0, fwd.z * 0.4)).normalized()
        tip = head + fwd * 0.3 + Vector((0, 0, -0.05))
        b.cone(beak, head + fwd * 0.08 + Vector((0, 0, 0.02 + 0.04 * gape)), tip + Vector((0, 0, 0.04 * gape)), 0.07, verts=10)
        b.cone(beak, head + fwd * 0.08 - Vector((0, 0, 0.03 + 0.06 * gape)), tip - Vector((0, 0, 0.06 + 0.12 * gape)) - fwd * 0.08, 0.045, verts=8)
        if gape > 0.2:
            b.blob(mouth, head + fwd * 0.14 - Vector((0, 0, 0.02 + 0.04 * gape)), (0.06, 0.05, 0.03 * gape))
        for s in (-1, 1):
            b.blob(m.glow, head + fwd * 0.07 + Vector((0, 0.09 * s, 0.05)), (0.025, 0.02, 0.018))
            b.cone(white, head + Vector((-0.05, 0.08 * s, 0.1)), head + Vector((-0.22, 0.13 * s, 0.26)), 0.04, verts=5)  # ear tufts
        # Tail: a lion's, with a dark tuft.
        t0 = at(-0.72, 0, 0.8)
        t1 = at(-1.0, 0.15 * tail_sw, 0.7 - 0.1 * lift)
        t2 = at(-1.25, 0.3 * tail_sw, 0.8 - 0.15 * lift)
        b.rod(fur, t0, t1, 0.04, verts=8)
        b.rod(fur, t1, t2, 0.035, verts=8)
        b.blob(fur_dark, t2, (0.09, 0.07, 0.07))
        # Legs: eagle forelegs with talons, lion hind legs with paws.
        for s in (-1, 1):
            hip = at(0.28, 0.16 * s, 0.68)
            ff = Vector(fore[s]) if fore is not None else hip + Vector((-0.2, 0, -0.25))
            knee = hip.lerp(ff, 0.5) + Vector((0.08, 0, 0.02))
            b.rod(white, hip, knee, 0.07, verts=10)
            b.rod(scale, knee, ff, 0.045, verts=8)
            for k in (-1, 0, 1):
                b.cone(talon, ff, ff + Vector((0.12, 0.05 * k, -0.04)), 0.02, verts=5)
            haunch = at(-0.52, 0.18 * s, 0.68)
            hf = Vector(hind[s]) if hind is not None else haunch + Vector((-0.35, 0, -0.18))
            hk = haunch.lerp(hf, 0.45) + Vector((-0.1, 0, 0.05))
            b.rod(fur, haunch, hk, 0.1, verts=10)
            b.rod(fur, hk, hf, 0.06, verts=8)
            b.blob(fur_dark, hf + Vector((0.04, 0, 0.02)), (0.08, 0.06, 0.04))
        wings(at(0.1, 0, 0.98).z, beat, spread)


STAND_FORE = {1: (0.45, 0.17, 0.02), -1: (0.45, -0.17, 0.02)}
STAND_HIND = {1: (-0.55, 0.2, 0.02), -1: (-0.55, -0.2, 0.02)}


def stand_pose():
    """The portrait: hovering, wings raised."""
    build(lift=0.25, beat=0.7, tail_sw=0.2)


def fly_pose(t):
    a = t * math.tau
    beat = math.cos(a) ** 3 * 0.85 + 0.1 * math.cos(a)  # snaps down, glides up
    build(lift=0.28 + 0.06 * math.sin(a + 1.0), pitch=0.04 * math.sin(a), beat=beat,
          tail_sw=0.4 * math.sin(a - 1.5))


def attack_pose(t):
    """Rear, then lunge and rake (talons forward, beak down) at HIT."""
    rear, reach, beat = P.keyframes([
        (0.0, 0.0, 0.0, 0.3),
        (0.3, 1.0, 0.0, 0.9),
        (HIT, -0.6, 1.0, -0.7),
        (0.75, -0.3, 0.5, -0.2),
        (1.0, 0.0, 0.0, 0.3),
    ], t)
    fore = {s: (0.5 + 0.35 * reach, 0.18 * s, 0.45 + 0.2 * rear - 0.3 * reach) for s in (-1, 1)}
    build(lift=0.25, pitch=0.25 * rear, beat=beat, fore=fore, head_back=-0.4 * reach, gape=0.4 * reach)


def cast_pose(t):
    """The screech: rear back, wings flung up, then drive the head forward with the beak wide."""
    rear, gape, beat = P.keyframes([
        (0.0, 0.0, 0.0, 0.3),
        (0.3, 1.0, 0.3, 1.0),
        (0.45, -0.3, 1.0, -0.4),
        (0.8, -0.2, 0.9, -0.2),
        (1.0, 0.0, 0.0, 0.3),
    ], t)
    build(lift=0.25, pitch=0.3 * rear, beat=beat, spread=1.0 + 0.1 * max(rear, 0),
          head_back=max(rear, 0.0) - 0.5 * max(-rear, 0.0), gape=gape, tail_sw=0.3 * rear)


def death_pose(t, facing=0):
    """Its wings are beaten up over its back by its own fall; it hits on its side, bounces, and one wing
    comes down after the rest of it."""
    drop, pitch, roll, beat, spread, gape, tail = P.keyframes([
        (0.00, 0.25, 0.00, 0.00, 0.3, 1.00, 0.0, 0.0), (0.10, 0.36, 0.30, 0.10, -0.6, 1.05, 1.0, 1.0), (0.25, 0.24, -0.15, 0.35, 0.9, 0.95, 0.8, -1.0), (0.42, 0.08, -0.35, 0.8, 1.45, 0.8, 0.6, 1.0),
        (0.56, -0.12, -0.10, 1.35, 1.5, 0.75, 0.5, 0.6), (0.66, -0.2, 0.05, 1.62, 0.6, 0.85, 0.9, -0.6), (0.76, -0.12, 0.0, 1.38, 0.9, 0.8, 0.4, 0.3), (0.88, -0.2, 0.0, 1.52, 0.35, 0.85, 0.3, 0.0), (1.00, -0.2, 0.0, 1.5, 0.3, 0.85, 0.3, 0.0)], t)
    build(lift=drop, pitch=pitch, beat=beat, spread=spread, head_back=0.8 * max(pitch, 0.0) - 0.5 * min(roll, 1.0), gape=gape, tail_sw=tail)
    P.roll_over(b, facing, roll, 0.3, axis_z=0.75 + drop)


death_pose.per_facing = True


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, fly_pose)
P.render_anim(b, NAME + "_attack", 6, attack_pose)
P.render_anim(b, NAME + "_cast", 8, cast_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
