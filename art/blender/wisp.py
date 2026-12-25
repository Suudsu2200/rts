"""Wisp: a will-o'-the-wisp, a floating teardrop of pale teal fire round a team-coloured core,
its flame licking back into a long, curling tail of fading violet motes, with two dark hollow
eyes in the flame. It drifts a little above the ground (the game draws flyers lifted over a
shadow, and always plays their walk sheet except while attacking).

Renders the standing sprite plus two animations:
  wisp_walk    8 frames: the flame flickers and its tail curls and sways behind it.
  wisp_attack  6 frames: it swells, its core blazing white-hot, and bursts (at t = 0.5).

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/wisp.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

C.reset_scene()
m = F.Mats()
flame = C.material("wisp_flame", (0.25, 0.95, 0.85), rough=0.2, emit=1.1)
flame_outer = C.material("wisp_flame_outer", (0.1, 0.5, 0.55), rough=0.3, emit=0.6)
tail_mat = C.material("wisp_tail", (0.45, 0.25, 1.0), rough=0.3, emit=0.9)
hot = C.material("wisp_hot", (1.0, 1.0, 0.95), rough=0.2, emit=2.5)
b = C.Builder("wisp")
Z = 0.75  # the core's height


def build(t=0.0, swell=0.0, z=Z):
    """t (0..1) runs the flicker and the tail's curl; swell (0..1) puffs it up for the burst."""
    with b.rebuild("all"):
        a = t * math.tau
        k = 1.0 + 0.8 * swell
        core = Vector((0.0, 0.0, z + 0.03 * math.sin(a * 2)))
        b.blob(m.team, core, (0.2 * k, 0.2 * k, 0.2 * k))
        if swell > 0.3:
            b.blob(hot, core + Vector((0.06, 0, 0.03)), (0.16 * k, 0.16 * k, 0.16 * k))
        # A halo of flame round the core and a crown of tongues licking up and back from it.
        b.ring(flame, core, 0.2 * k, 0.03 * k, axis="Z")
        for j in range(7):
            ph = a * 2 + j * 1.7
            ang = j / 7 * math.tau
            base = core + Vector((math.cos(ang) * 0.14 * k - 0.04 * min(k, 1.0), math.sin(ang) * 0.14 * k, 0.06 * min(k, 1.0)))
            tip = base + Vector((-0.2 - 0.06 * math.sin(ph) + 0.05 * math.cos(ang), 0.07 * math.sin(ang) + 0.04 * math.sin(ph),
                                 0.2 + 0.07 * math.cos(ph))) * k
            b.cone(flame if j % 2 else flame_outer, base, tip, 0.065 * k, verts=10, smooth=True)
        for s in (-1, 1):  # two dark hollow eyes
            b.blob(m.bark, core + Vector((0.18 * k, 0.07 * s * min(k, 1.0), 0.05 * min(k, 1.0))), (0.03 * min(k, 1.0), 0.035 * min(k, 1.0), 0.045 * min(k, 1.0)))
        # The tail: motes curling away behind and below, smaller and dimmer as they go.
        prev = core + Vector((-0.2, 0, -0.05)) * min(k, 1.0)
        for j in range(9):
            f = (j + 1) / 9
            p = core + min(k, 1.0) * Vector((-0.2 - 0.85 * f, 0.22 * math.sin(a + f * 4.0) * f, -0.1 - 0.35 * f + 0.1 * math.sin(a * 2 + f * 5)))
            r = (0.1 * (1.0 - f) + 0.015) * min(k, 1.0)
            b.rod(tail_mat, prev, p, r * 0.8, verts=8)
            b.blob(tail_mat if j % 3 else flame, p, (r, r, r))
            prev = p


def walk_pose(t):
    build(t)


def attack_pose(t):
    swell = P.keyframes([(0.0, 0.0), (0.45, 1.0), (0.5, 1.3), (0.7, 0.2), (1.0, 0.0)], t)[0]
    build(t, swell)


build(0.0)
def death_pose(t, facing=0):
    """Snuffed: it flares up bright, chokes, catches once more, smaller, and goes out."""
    k, z = P.keyframes([(0.0, 1.0, Z), (0.12, 1.75, Z + 0.1), (0.3, 0.6, Z - 0.02), (0.45, 0.85, Z - 0.1), (0.62, 0.42, Z - 0.3), (0.75, 0.55, Z - 0.42), (0.9, 0.22, Z - 0.62), (1.0, 0.06, Z - 0.68)], t)
    build((t * 2.0) % 1.0, (k - 1.0) / 0.8, z)


death_pose.per_facing = True


P.render(b, "wisp")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "wisp_walk", 8, walk_pose)
P.render_anim(b, "wisp_attack", 6, attack_pose)
P.render_anim(b, "wisp_death", 10, death_pose)
print("DONE")
