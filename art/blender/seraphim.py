"""The Seraphim: what the Reliquary's prayers are answered with. A tall, slight figure in silver plate with nobody's face
behind the visor, only light; six white wings, two up, two out and two down over its feet, the small feathers at their roots in
the player's colour; a broken ring of silver turning behind its head; and in both hands
a long straight silver sword that burns (seraph.gd draws the fire: seraph_blade.gd says where).

It can come down once (seraph.gd), and that's for good: its wings burn away where it lands, and it gets up and fights on foot.

  seraphim_walk    12 frames: flight. Slow, deep beats; the pairs follow one another
  seraphim_attack  10 frames: right across from one side to the other, in both hands (HIT)
  seraphim_attack2 10 frames: and back again
  seraphim_dive    22 frames: Descend (seraph.gd plays it by hand): 0-5 it goes up, wings back, the sword turned over; 6-8 down,
                   on a slant, behind the point of its sword; 9 on one knee, the sword in the ground, the wings flung wide; 10-16 they burn away; 17-21 it gets up without them
  seraphim_death   32 frames, 8 facings: the light goes out of it. It lets go of its sword, its wings burn away from the tips, and
                   the armour comes down with nobody in it, and apart: each piece falls from where it was being worn
  (The two deaths are long, so they've half the facings and more of the frames.)

And what gets up, the Descended: half its ring gone, and fire where its wings were.
  descended_walk    10 frames: slow, and straight at you
  descended_attack  10 frames, and _attack2: the same cuts, and the fire goes on from them
  descended_death   52 frames, 8 facings: down on its knees; and wings of nothing but light open from its back, and go up without it

    python art/soft/render.py seraphim.py --frame 256
"""
import math
import os
import sys

import numpy as np
import mathutils as V_
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

P.SPAN, P.LOOK = 4.7, 1.2
C.reset_scene()
import regalia as G  # noqa: E402

V = Vector
m = P.Mats()
plate = C.material("seraph_plate", (0.72, 0.77, 0.9), metal=0.4, rough=0.26)
dark = C.material("seraph_mail", (0.2, 0.22, 0.28), metal=0.5, rough=0.5)
white = C.material("seraph_feather", (0.5, 0.7, 1.0), rough=0.6, emit=0.42)
shade = C.material("seraph_feather2", (0.36, 0.56, 1.0), rough=0.6, emit=0.36)
glow = C.material("seraph_light", (0.62, 0.78, 1.0), rough=0.2, emit=1.0)
fire = C.material("seraph_fire", (0.42, 0.62, 1.0), rough=0.3, emit=0.75)
steel = C.material("seraph_blade", (0.84, 0.88, 0.97), metal=0.4, rough=0.2)
team_down = C.material("seraph_team_down", (1, 1, 1), rough=0.85, team=True)
light1 = C.material("seraph_ghost", (0.62, 0.78, 1.0), rough=0.2, emit=1.0)
light2 = C.material("seraph_ghost2", (0.42, 0.62, 1.0), rough=0.3, emit=0.75)
edge = C.material("seraph_edge", (0.7, 0.85, 1.0), metal=0.1, rough=0.25, emit=0.7)
for q in (white, shade, team_down, light1, light2, edge):       # its wings can be seen through (art/soft/render.py)
    q.thin = 0.58
light1.thin = light2.thin = 0.9
cloth_white = C.material("seraph_cloth", (0.8, 0.82, 0.88), rough=0.8)
silver = C.material("seraph_silver", (0.7, 0.74, 0.82), metal=0.75, rough=0.2)
groove = C.material("seraph_fuller", (0.4, 0.44, 0.52), metal=0.6, rough=0.35)
b = C.Builder("seraphim")
CLIP = [False]              # whether it's standing on the ground, which a sword can go into
BLADE = [None, None]        # where the guard and the point of it are, in this pose
WAIST = 1.0
body = b.pivot("body", (0, 0, 0))
torso = b.pivot("torso", (0, 0, WAIST), parent=body)
head = b.pivot("head", (0, 0, 1.47), parent=torso)
ghost = b.pivot("ghost", (0, 0, WAIST), parent=body)        # where its back was, once it's fallen from there
CLOTH = []                  # the skirts as they hang in this pose, for when nothing's holding them up

with b.under(torso):
    b.cone(dark, (0, 0, 0.95), (0, 0, 1.12), 0.115, verts=16, radius2=0.12, smooth=True)
    b.blob(plate, (0.015, 0, 1.26), (0.135, 0.17, 0.17))
    b.blob(plate, (-0.02, 0, 1.33), (0.115, 0.185, 0.11))
    b.cone(plate, (0.15, 0, 1.36), (0.125, 0, 1.08), 0.022, verts=8, radius2=0.012, smooth=True)
    for q in range(3):                                                        # plates down to the waist
        b.cone(plate, (0.005, 0, 1.13 - 0.05 * q), (0.005, 0, 1.08 - 0.05 * q), 0.135 - 0.006 * q, verts=18, radius2=0.122 - 0.004 * q)
    P.strand(b, G.lit, [V((0.155, 0, 1.33)), V((0.15, 0, 1.2))], [0.016, 0.008])
    for s in (-1, 1):
        P.strand(b, G.trim, [V((0.09, 0.13 * s, 1.36)), V((0.14, 0.07 * s, 1.24)), V((0.125, 0, 1.13))], [0.012] * 3, tip=False)
        for q, (y, z, rx, ry, rz) in enumerate(((0.255, 1.3, 0.085, 0.06, 0.07), (0.235, 1.375, 0.105, 0.085, 0.07))):     # shoulders, each with a small wing of steel
            b.blob(plate, (-0.005, y * s, z), (rx, ry, rz))
        for q in range(3):
            F.blade(b, plate, (-0.02, 0.25 * s, 1.41), (-0.5 - 0.25 * q, 0.75 * s, 0.75 - 0.35 * q), 0.27 - 0.04 * q, 0.07, face=(1, 0, 0.6), curl=-0.1)
    b.cone(plate, (0, 0, 1.4), (0.005, 0, 1.5), 0.09, verts=16, radius2=0.065, smooth=True)
with b.under(head):
    b.blob(plate, (0.0, 0, 1.63), (0.115, 0.1, 0.13))
    b.cone(plate, (0.055, 0, 1.68), (0.105, 0, 1.49), 0.07, verts=12, radius2=0.026, smooth=True)
    b.blob(glow, (0.083, 0, 1.625), (0.042, 0.07, 0.017))                       # there's light in there, and that's all
    P.strand(b, glow, [V((0.122, 0, 1.6)), V((0.112, 0, 1.52))], [0.008, 0.006], tip=False)
    P.strand(b, G.trim, [V((0.1, 0, 1.68)), V((0.05, 0, 1.765)), V((-0.06, 0, 1.76)), V((-0.13, 0, 1.68))], [0.018, 0.022, 0.018, 0.008])
    for s in (-1, 1):
        for q in range(3):
            F.blade(b, cloth_white if q % 2 else plate, (0.01, 0.095 * s, 1.63), (-0.75, 0.28 * s, 0.85 - 0.5 * q), 0.25 - 0.035 * q, 0.06, face=(0, s, 0.2), curl=0.05)


def halo(turn=0.0, on=1.0):
    with b.rebuild("halo"), b.under(head):
        if on <= 0.02:
            return
        c, r = V((-0.1, 0, 1.74)), 0.36 * (0.6 + 0.4 * on)
        for k in range(8):                                                     # a ring in eight pieces, and a ray from each gap
            a0 = turn + k * math.tau / 8
            if on < 1 and (k * 3 % 8) / 8 > on:
                continue
            pts = [c + V((0, math.cos(a), math.sin(a))) * r for a in (a0 + 0.1 + q * 0.145 for q in range(5))]
            P.strand(b, G.lit, pts, [0.022] * 5, tip=False)
            d = V((0, math.cos(a0), math.sin(a0)))
            b.cone(G.trim, c + d * r * 0.98, c + d * r * (1.5 if k % 2 == 0 else 1.25), 0.024, verts=6)


#        root                    fan: from .. to      long  how many   out behind
WINGS = ((V((-0.1, 0.06, 1.4)), 1.38, 0.92, 1.08, 7, -0.35), (V((-0.12, 0.08, 1.3)), 0.42, -0.2, 1.36, 9, -0.4), (V((-0.1, 0.06, 1.12)), -0.85, -1.3, 1.0, 6, -0.2))


def wings(beat=(0.0, 0.0, 0.0), fold=0.0, back=0.0, burnt=0.0, size=1.0, light=False, up=0.0, on=None):
    """beat: how far each pair is raised (radians), top first. fold: 1 shut. back: streaming out behind. burnt: 0 whole .. 1 gone,
    from the tips in. light: only light, and up: how far it's got from its back."""
    with b.rebuild("wings"), b.under(on or torso):
        if burnt >= 1.0:
            return
        for w, (root, hi, lo, long, n, behind) in enumerate(WINGS):
            for s in (-1, 1):
                at = V((root.x, root.y * s, root.z + up))
                mid = (hi + lo) / 2
                shut = (1.25, -1.0, -1.4)[w]

                def way(a, more=0.0):
                    a = a + (shut - a) * fold * 0.85 + beat[w] * (1 - 0.6 * fold)
                    d = V((behind - 0.25 * fold - more, s * math.cos(a), math.sin(a)))
                    return (d.normalized() * (1 - back) + V((-1.0, 0.22 * s * math.cos(a), 0.24 * math.sin(a) + 0.12)) * back).normalized()
                left = 1.0 - burnt
                for row, (count, reach, wide, mat, lift) in enumerate(((n, 1.0, 0.1, None, 0.0), (n - 1, 0.56, 0.085, white, 0.02), (max(n - 2, 4), 0.3, 0.075, team_down, 0.035))):
                    if burnt > (0.95, 0.75, 0.6)[row]:
                        continue
                    for k in range(count):
                        f = k / (count - 1)
                        a = hi + (lo - hi) * f
                        d = way(a)
                        far = long * reach * size * (0.8 + 0.2 * math.sin(math.pi * (0.25 + 0.6 * f))) * (1.0 - 0.18 * f)
                        far *= min(1.0, left * 1.15 + 0.1 * math.sin(k * 2.4 + w))
                        if far < 0.08:
                            continue
                        q = at + V((-0.012 * k + lift, s * 0.03, 0.0)) + d * 0.05
                        F.blade(b, ((light1, light2)[k % 2] if row < 2 else light1) if light else mat or (white if k % 2 else shade), q, d, far, wide * size, face=(1, 0, 0.35), curl=-0.1)
                        if row == 0 and burnt <= 0:
                            F.blade(b, edge, q + d * far * 0.74, d, far * 0.28, 0.042, face=(1, 0, 0.35), curl=-0.02)
                        elif burnt > 0 and row < 2:                             # the edge of it's alight
                            b.blob(glow, q + d * far, (0.03, 0.03, 0.03))
                            b.cone(fire, q + d * far, q + d * (far + 0.16), 0.035, verts=6)
                bone = [at, at + way(mid + 0.5 * (hi - lo)) * long * 0.34 * size * min(1.0, 1.6 * left)]     # the leading edge
                P.strand(b, light1 if light else white, [bone[0], bone[1]], [0.036, 0.02])


def stumps(t=0.0, k=1.0):
    """Where its wings were: fire, blowing back."""
    with b.rebuild("wings"), b.under(torso):
        for w, (root, hi, lo, _, _, _) in enumerate(WINGS):
            for s in (-1, 1):
                at = V((root.x, root.y * s, root.z))
                b.cone(plate, at, at + V((-0.05, 0.04 * s, 0.02)), 0.05, verts=8, radius2=0.035, smooth=True)
                for q in range(3):
                    lick = 0.5 + 0.5 * math.sin(t * math.tau * 2 + w * 2.1 + q * 2.4 + s)
                    a = hi + (lo - hi) * (q + 0.5) / 3
                    d = V((-0.75, s * math.cos(a) * 0.8, math.sin(a) * 0.7 + 0.45)).normalized()
                    long = (0.2 + 0.17 * lick) * k * (1.0, 0.85, 0.6)[w]
                    mid = at + d * long * 0.55
                    b.cone(fire if q % 2 else glow, at, mid, 0.05 * k, verts=8, radius2=0.034 * k, smooth=True)
                    b.cone(fire if q % 2 else glow, mid, mid + (d + V((-0.2, 0, 0.6))).normalized() * long * 0.6, 0.034 * k, verts=8, smooth=True)


def boots(step=0.0, down=0.0):
    """Its feet, under the hem. step: -1 .. 1, which is ahead."""
    with b.rebuild("boots"), b.under(body):
        for s in (-1, 1):
            x, up = 0.2 * step * s, max(0.0, -step * s) * 0.05
            z = down + up
            if down > 0.2:
                x = 0.16 if s > 0 else -0.42
            b.blob(plate, (x + 0.05, 0.085 * s, 0.05 + z), (0.12, 0.055, 0.05))
            b.cone(plate, (x, 0.085 * s, 0.05 + z), (x * 0.6, 0.085 * s, 0.4 + z), 0.055, verts=10, radius2=0.06, smooth=True)


def skirts(phase=0.0, trail=0.3, spread=0.0, down=0.0):
    """What it wears below the belt: long panels of cloth between plates. trail: 0 hanging, 1 straight out behind."""
    w = phase * math.tau
    with b.rebuild("skirts"), b.under(body):
        n = 18
        CLOTH.clear()
        for k in range(n):
            a = (k + 0.5) * math.tau / n
            pts = []
            for q in range(7):
                f = q / 6
                r = 0.105 + (0.13 + 0.16 * spread) * f + 0.02 * math.sin(f * 5 - w + k)
                p = V((r * math.cos(a), r * 0.95 * math.sin(a), 0.99 - (1.02 - 0.24 * trail) * f))
                p.x -= trail * 0.85 * f ** 1.5 + 0.035 * math.sin(f * 5 - w + 0.7 * k) * f
                p.z += 0.06 * trail * math.sin(f * 4 - w) * f
                pts.append(P.grounded(p, down) if down else p)
            CLOTH.append(pts)
            P.strand(b, cloth_white if k % 9 in (0, 8) else m.team, pts, [0.03, 0.036, 0.042, 0.046, 0.048, 0.046, 0.04], tip=False)
            b.cone(G.trim, pts[-1], pts[-1] + (pts[-1] - pts[-2]) * (0.9 if k % 2 else 0.6), 0.041, verts=8, radius2=0.004)
        for s in (-1, 1):
            for q in range(3):
                F.blade(b, plate, (0.04 - 0.07 * q, 0.115 * s, 1.0), (0.12 - 0.12 * q - 0.4 * trail, 0.4 * s, -1.0), 0.32, 0.1, face=(0.3, s, 0.1), curl=-0.06)
        b.cone(G.trim, (0, 0, 0.985), (0, 0, 1.015), 0.128, verts=18, radius2=0.126)


def sword(hand, way, alight=1.0, t=0.0):
    """A greatsword: a long straight blade of silver with a groove down it, a plain cross, a grip for two hands. The fire on it isn't
    here: seraph.gd draws that, along BLADE."""
    way = V(way).normalized()
    side = way.cross(V((0, 0, 1)))
    side = side.normalized() if side.length > 0.1 else V((0, 1, 0))
    flat = side.cross(way).normalized()
    root, long, point = hand + way * 0.12, 1.5, 0.16
    w = b._parent.world()

    def out(p):                                                                # where that is once the body's been moved
        return V(w[:3, :3] @ (np.array(tuple(p)) - np.array(tuple(V(b._parent["at"])))) + w[:3, 3])
    if CLIP[0]:                                                                # what's under the ground isn't seen
        z0, z1 = out(root).z, out(root + way * long).z
        if z1 < 0.0 and z0 > z1:
            long, point = max(long * z0 / (z0 - z1), 0.1), 0.0
    BLADE[0], BLADE[1] = out(root + way * 0.1), out(root + way * long)
    b.rod(m.dark_leather, hand - way * 0.3, hand + way * 0.07, 0.024)           # the grip, wired
    for k in range(5):
        b.rod(silver, hand - way * (0.27 - 0.075 * k), hand - way * (0.258 - 0.075 * k), 0.027)
    b.blob(silver, hand - way * 0.335, (0.047, 0.047, 0.047))
    b.rod(silver, hand + way * 0.09 - side * 0.27, hand + way * 0.09 + side * 0.27, 0.024)
    for e in (-1, 1):
        b.blob(silver, hand + way * 0.09 + side * 0.28 * e, (0.036,) * 3)
    b.blob(silver, hand + way * 0.09, (0.05, 0.05, 0.05))
    half, thick = 0.066, 0.026
    neck, tip = root + way * (long - point), root + way * long
    end = half if point == 0.0 else half * 0.92
    for f in (-1, 1):
        ridge0, ridge1 = root + flat * thick * f, neck + flat * thick * 0.8 * f
        for e in (-1, 1):
            P.sheet(b, steel if e * f > 0 else silver, [root + side * half * e, neck + side * end * e, ridge1, ridge0], [[0, 1, 2, 3]])
            if point > 0.0:
                P.sheet(b, steel if e * f > 0 else silver, [neck + side * end * e, tip, ridge1], [[0, 1, 2]])
        far = root.lerp(neck, 0.62)
        P.sheet(b, groove, [root + side * 0.014 + flat * (thick + 0.004) * f, far + side * 0.009 + flat * (thick + 0.002) * f, far - side * 0.009 + flat * (thick + 0.002) * f, root - side * 0.014 + flat * (thick + 0.004) * f], [[0, 1, 2, 3]])


def armed(hand, way, alight=1.0, t=0.0, off=None):
    """Both hands on it. off: where the left is, if it's let go."""
    hand, way = V(hand), V(way).normalized()
    with b.rebuild("arms"), b.under(torso):
        sword(hand, way, alight, t)
        for s, at in ((-1, hand), (1, hand - way * 0.21 if off is None else V(off))):
            shoulder = V((0.0, 0.225 * s, 1.36))
            elbow = P.ik(shoulder, at, 0.29, 0.29, (-0.35, 1.0 * s, -0.6))
            b.cone(dark, shoulder, elbow, 0.052, verts=12, radius2=0.045, smooth=True)
            b.cone(plate, shoulder.lerp(elbow, 0.3), shoulder.lerp(elbow, 0.85), 0.058, verts=12, radius2=0.05, smooth=True)
            b.blob(plate, elbow, (0.054,) * 3)
            b.cone(plate, elbow, at, 0.055, verts=12, radius2=0.04, smooth=True)
            d = (at - elbow).normalized()
            F.blade(b, plate, elbow, -d + V((0, 0.3 * s, 0.1)), 0.17, 0.07, face=(0, s, 0.5), curl=0)
            b.blob(plate, at, (0.045,) * 3)


READY, READY_WAY = V((0.36, -0.14, 1.04)), V((0.5, -0.32, 0.8))


def reset():
    P.whole(b)
    CLIP[0] = False
    torso.parent, head.parent = body, torso
    torso.location, head.location = V((0, 0, WAIST)), V((0, 0, 1.47 - WAIST))
    for part in ("boots", "loose"):
        with b.rebuild(part):
            pass
    body.location, body.rotation_euler = (0, 0, 0), (0, 0, 0)
    torso.rotation_euler, head.rotation_euler = (0, 0, 0), (0, 0, 0)


def beats(t, deep=0.42):
    """Down hard, up slowly; each pair a moment behind the last."""
    out = []
    for lag, much in ((0.0, 0.75), (0.07, 1.0), (0.16, 0.5)):
        q = (t - lag) % 1.0
        out.append(deep * much * (math.cos(q / 0.42 * math.pi) if q < 0.42 else -math.cos((q - 0.42) / 0.58 * math.pi)))
    return out


def hover(t=0.0):
    reset()
    a = t * math.tau
    body.location = (0, 0, 0.03 * math.sin(a))
    body.rotation_euler = (0, 0.06, 0)
    wings(beats(t, 0.22))
    skirts(t, 0.22)
    halo(t * math.tau / 8)
    armed(READY + V((0, 0, 0.012 * math.sin(a))), READY_WAY, 1.0, t)


def walk_pose(t):
    reset()
    a = t * math.tau
    body.location = (0, 0, 0.05 * math.sin(a - 0.9))
    body.rotation_euler = (0, 0.5, 0)
    torso.rotation_euler = (0, -0.08, 0)
    head.rotation_euler = (0, -0.32, 0)
    wings(beats(t, 0.5), 0.0, 0.16)
    skirts(t, 0.75)
    halo(t * math.tau / 8)
    armed(V((0.16, -0.34, 1.02 + 0.012 * math.sin(a))), V((-0.8, -0.4, 0.1)), 1.0, t)


HIT = 0.45
# Two-handed, from one side right across to the other; and then back again, from where that left it (LEFT is RIGHT in a mirror).
#         hand                      blade                     turn lean up    trail rise
RIGHT = [(0.0, V((0.2, -0.3, 1.08)), V((-0.35, -0.85, 0.35)), -0.5, 0.06, 0.0, 0.1, 0.0), (0.2, V((-0.02, -0.36, 1.32)), V((-0.72, -0.62, 0.35)), -0.85, -0.05, 0.4, 0.0, 0.06),
         (0.32, V((-0.08, -0.36, 1.34)), V((-0.85, -0.45, 0.3)), -0.95, -0.08, 0.6, 0.0, 0.09), (0.4, V((0.34, -0.34, 1.24)), V((0.35, -0.93, 0.1)), -0.45, 0.12, -0.1, 0.25, 0.0),
         (HIT, V((0.56, -0.02, 1.14)), V((1.0, 0.0, -0.04)), 0.1, 0.3, -0.5, 0.5, -0.06), (0.5, V((0.46, 0.2, 1.1)), V((0.55, 0.84, -0.08)), 0.5, 0.28, -0.55, 0.5, -0.06),
         (0.6, V((0.24, 0.34, 1.08)), V((-0.2, 0.97, 0.0)), 0.8, 0.2, -0.3, 0.4, -0.04), (0.8, V((0.16, 0.34, 1.08)), V((-0.42, 0.88, 0.2)), 0.7, 0.1, 0.0, 0.25, 0.0), (1.0, V((0.2, 0.3, 1.08)), V((-0.35, 0.85, 0.35)), 0.5, 0.06, 0.0, 0.1, 0.0)]
LEFT = [(t, V((h.x, -h.y, h.z)), V((w.x, -w.y, w.z)), -turn, *rest) for t, h, w, turn, *rest in RIGHT]


def attack_pose(t, keys=RIGHT):
    reset()
    hand, way, turn, lean, up, trail, rise = P.keyframes(keys, t)
    body.location = (0, 0, rise)
    body.rotation_euler = (0, lean, turn * 0.35)
    torso.rotation_euler = (0, lean * 0.3, turn * 0.65)
    head.rotation_euler = (0, -lean * 0.6, -turn * 0.5)
    wings((0.8 * up, up, 0.5 * up), 0.0, 0.12 * max(lean, 0))
    skirts(t, 0.22 + trail)
    halo(0.4 * t)
    armed(hand, way, 1.0 + 0.5 * max(1 - abs(t - HIT) * 6, 0), t)


DIVE = 22


def dive_pose(t):
    """Not in even time: seraph.gd says which frame."""
    reset()
    k = round(t * DIVE)
    if k <= 5:                                                                  # up, and the sword turned point down
        f = k / 5
        body.location, body.rotation_euler = (0, 0, 0.12 * f), (0, -0.2 * f, 0)
        wings((0.35 * f, 0.75 * f, 0.4 * f), 0.0, 0.0)
        skirts(0.07 * k, 0.22, 0.0)
        armed(READY.lerp(V((0.2, -0.03, 1.72)), f), READY_WAY.lerp(V((0.12, 0.0, -1.0)), min(f * 1.5, 1)) if f < 0.99 else V((0.12, 0, -1.0)), 1.0 + 0.4 * f, t)
    elif k <= 8:                                                                # head first, wings streaming, everything behind the point of the sword
        body.location, body.rotation_euler = (-0.62, 0, 0.12), (0, 0.85, 0)
        head.rotation_euler = (0, -0.5, 0)
        wings((0.25, 0.55 + 0.05 * (k - 7), 0.3), 0.0, 0.62)
        skirts(0.1 * k, 0.55, -0.2)
        armed(V((0.52, -0.03, 1.36)), V((1.0, 0.0, 0.08)), 1.5, t * 3)
    elif k <= 16:                                                               # down on one knee, and there go its wings
        f = (k - 9) / 7
        CLIP[0] = True
        body.location, body.rotation_euler = (0, 0, -0.46), (0, 0.3 - 0.12 * min(f * 2, 1), 0)
        torso.rotation_euler, head.rotation_euler = (0, 0.18 - 0.1 * f, 0), (0, 0.25 - 0.1 * f, 0)
        if k < 16:
            wings((0.1 - 0.3 * f, 0.1 - 0.35 * f, 0.55 - 0.3 * f), 0.0, 0.0, 0.95 * f, 1.1 - 0.1 * f)
        else:
            stumps(t * 3, 1.4)
        skirts(0.1 * k, 0.1, 0.6, 0.46)
        armed(V((0.46, -0.03, 1.3)), V((0.12, 0.0, -1.0)), 1.7 - 0.7 * f, t * 3)
        halo(0.3 * t, 1.0 - 0.45 * f)
        return
    else:                                                                       # and up, on its feet
        f = (k - 16) / 5
        CLIP[0] = True
        body.location, body.rotation_euler = (0, 0, -0.46 * (1 - f)), (0, 0.18 * (1 - f) + 0.03 * f, 0)
        stumps(t * 3, 1.4 - 0.4 * f)
        skirts(0.1 * k, 0.05, 0.4 * (1 - f), 0.46 * (1 - f))
        armed(V((0.42, -0.04, 1.3)).lerp(READY, f), V((0.12, 0, -1.0)).lerp(V((0.9, -0.2, 0.1)), min(f * 2, 1)).lerp(READY_WAY, max(f * 2 - 1, 0)), 1.0, t * 2)
        halo(0.3 * t, 0.55)
        return
    halo(0.3 * t, 1.0)


def smooth(f):
    return f * f * (3 - 2 * f)


def seen_from_ground(pivot):
    """Where a pivot is, however the whole thing's been turned to face."""
    return np.linalg.inv(b.root.world()) @ pivot.world()


def turned(m0, m1, f):
    """From one way up to another, the short way round."""
    d = m1 @ m0.T
    a = math.acos(max(-1.0, min(1.0, (np.trace(d) - 1) / 2)))
    if a < 1e-4:
        return m1
    x = np.array([d[2, 1] - d[1, 2], d[0, 2] - d[2, 0], d[1, 0] - d[0, 1]]) / (2 * math.sin(a))
    c, s_, x = math.cos(a * f), math.sin(a * f), x / np.linalg.norm(x)
    k = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]])
    return (np.eye(3) + s_ * k + (1 - c) * k @ k) @ m0


def falling(s, late, high, low):
    """How far down something's got, s seconds after it was let go of (it was `late` going), 0 .. 1, and how high it's bounced."""
    takes = 0.44 * math.sqrt(max(high - low, 0.02) / 2.0)
    q = max(s - late, 0.0) / takes
    if q <= 1.0:
        return q * q, 0.0
    q = (q - 1.0) * takes / 0.13
    return 1.0, 0.055 * math.sqrt(max(high - low, 0.0)) * math.sin(q * math.pi) if q < 1.0 else 0.0


def comes_apart(s, arms, blade, burn):
    """s seconds since there was anybody in it. The armour goes down a piece at a time from where it was being worn (the pose as
    it's been set up to now); arms: [shoulder, elbow, hand] of each, and blade: (hand, way) of the sword, as seen from the ground."""
    CLIP[0] = True
    was_body, was_torso, was_head = (seen_from_ground(p) for p in (body, torso, head))
    hung = [[V(was_body[:3, :3] @ np.array(tuple(q)) + was_body[:3, 3]) for q in pts] for pts in CLOTH]
    with b.rebuild("skirts"), b.under(torso):                                  # (the plates at its hips stay with the rest)
        for e in (-1, 1):
            for q in range(3):
                F.blade(b, plate, (0.04 - 0.07 * q, 0.115 * e, 1.0), (0.12 - 0.12 * q, 0.4 * e, -1.0), 0.32, 0.1, face=(0.3, e, 0.1), curl=-0.06)
        b.cone(G.trim, (0, 0, 0.985), (0, 0, 1.015), 0.128, verts=18, radius2=0.126)
    for piece, was, middle, to, way_up, late, roll in ((torso, was_torso, V((0.0, 0, 0.26)), V((-0.12, 0.05, 0.2)), (0.12, -1.45, 0.35), 0.03, V((0, 0, 0))),
                                                       (head, was_head, V((0.0, 0, 0.16)), V((0.1, 0.34, 0.125)), (1.2, 0.35, 0.7), 0.0, V((0.3, 0.16, 0)))):
        at0 = V(was[:3, :3] @ np.array(tuple(middle)) + was[:3, 3])
        f, bounce = falling(s, late, at0.z, to.z)
        on = smooth(min(max(s - late - 0.24, 0.0) / 0.3, 1.0)) if roll.length > 0 else 0.0           # the helm rolls off a little way
        end = np.asarray(_euler((way_up[0] + 1.5 * on, way_up[1], way_up[2])))
        r_ = turned(was[:3, :3], end, min(f * 0.8 + 0.2 * smooth(min(s / 0.4, 1.0)), 1.0))
        at = V((at0.x + (to.x - at0.x) * min(s / 0.3, 1.0), at0.y + (to.y - at0.y) * min(s / 0.3, 1.0), at0.z + (to.z - at0.z) * f + bounce)) + roll * on
        piece.parent = b.ground
        piece.rotation_euler = _turn(r_)
        piece.location = at - V(r_ @ np.array(tuple(middle)))
    with b.rebuild("arms"), b.under(b.ground):
        sword(blade[0], blade[1], burn, s)
    with b.rebuild("loose"), b.under(b.ground):
        k = 0
        for shoulder, elbow, hand in arms:
            for p0, p1, r0, r1 in ((shoulder, elbow, 0.058, 0.05), (elbow, hand, 0.055, 0.042)):
                x, y, a = ((0.3, -0.3, 2.0), (-0.42, -0.2, 2.9), (0.02, 0.5, 0.5), (-0.4, 0.38, 1.4))[k]
                mid0, half = (p0 + p1) / 2, (p1 - p0) / 2
                f, bounce = falling(s, 0.015 * k, mid0.z, 0.06)
                mid = V((mid0.x + (x - mid0.x) * f, mid0.y + (y - mid0.y) * f, mid0.z + (0.06 - mid0.z) * f + bounce))
                d = half.lerp(V((math.cos(a), math.sin(a), 0)) * half.length, f)
                b.cone(plate, mid - d, mid + d, r0, verts=12, radius2=r1, smooth=True)
                b.blob(plate, mid + d, (r1 * 1.05,) * 3)
                k += 1
        for k, pts in enumerate(hung):                                         # and the cloth over where it stood
            a = (k + 0.5) * math.tau / len(hung)
            far = 0.5 + 0.28 * (0.5 + 0.5 * math.sin(k * 1.7 + 1))
            out = []
            for q, p in enumerate(pts):
                r, z = 0.06 + far * q / 6, 0.1 - 0.065 * q / 6
                f, _ = falling(s, 0.02 + 0.006 * (k % 3), p.z, z)
                g = smooth(min(s / 0.3, 1.0))
                bend = a + 0.5 * q / 6 * math.sin(k * 2.3)
                out.append(V((p.x + (r * math.cos(bend) - 0.05 - p.x) * g, p.y + (r * math.sin(bend) - p.y) * g, max(p.z + (z - p.z) * f, 0.035))))
            P.strand(b, cloth_white if k % 9 in (0, 8) else m.team, out, [0.05, 0.058, 0.066, 0.07, 0.068, 0.058, 0.045], tip=False)
            b.cone(G.trim, out[-1], out[-1] + (out[-1] - out[-2]).normalized() * 0.11, 0.041, verts=8, radius2=0.004)
    ring = {id(q) for q in b._groups["halo"]}
    b._whole = b.parts
    b.parts = [(q[0], m.black, *q[2:]) if (q[5] is head or q[5] is torso) and q[1] in (glow, G.lit) and id(q) not in ring else q for q in b.parts]     # it's dark in there now


def _euler(r):
    return V_.Euler(r).to_quaternion().m


_turn = type(V_.Euler((0, 0, 0)).to_quaternion())

FALLS, LANDS = 1.44, 0.94       # s it all takes, and when it hits the ground (falls.gd)


def death_pose(t, facing=0):
    s = t * FALLS
    reset()
    f = min(s / LANDS, 1.0)
    e = smooth(f)
    jolt = math.sin(math.pi * min(f * 3.2, 1.0))
    body.location = (0, 0, 0.0)
    body.rotation_euler = (0.2 * e, -0.28 * e - 0.1 * jolt, 0.4 * e)
    torso.rotation_euler, head.rotation_euler = (0, -0.25 * e - 0.1 * jolt, 0), (0, -0.5 * e - 0.15 * jolt, 0.2 * e)
    wings((0.35 * e + 0.25 * jolt, 0.6 * e + 0.3 * jolt, 0.9 * e + 0.2 * jolt), 0.0, 0.0, f)
    skirts(1.6 * f, 0.22 - 0.45 * e, 0.1 * e)
    halo(0.5 * f, 1.0 - f)
    w = seen_from_ground(torso)
    arms = []
    for e_ in (-1, 1):                                                         # nobody's holding them up
        let = smooth(min(f * 1.8, 1.0))
        shoulder = V((0, 0.225 * e_, 1.36))
        at = (READY - READY_WAY.normalized() * (0.0 if e_ < 0 else 0.21)).lerp(V((0.1, 0.5 * e_, 1.32 + 0.3 * f)), let)
        elbow = P.ik(shoulder, at, 0.29, 0.29, (-0.35, 1.0 * e_, -0.6))
        arms.append([V(w[:3, :3] @ (np.array(tuple(q)) - np.array((0, 0, WAIST))) + w[:3, 3]) for q in (shoulder, elbow, at)])
    hand, way = P.keyframes([(0.0, READY, READY_WAY.normalized()), (0.12, READY + V((0.02, -0.05, 0.1)), V((0.75, -0.5, 0.45))), (0.3, V((0.3, -0.5, 1.4)), V((0.8, -0.35, -0.5))),
                             (0.5, V((0.14, -0.62, 1.42)), V((0.15, -0.08, -1.0))), (1.0, V((0.1, -0.62, 1.24)), V((0.05, -0.04, -1.0)))], f)
    CLIP[0] = f > 0.3
    if s >= LANDS:
        comes_apart(s - LANDS, arms, (hand, way), 0.8)
        return
    with b.rebuild("arms"), b.under(b.ground):
        sword(hand, way, 1.0, t)
        for shoulder, elbow, at in arms:
            b.cone(plate, shoulder, elbow, 0.058, verts=12, radius2=0.05, smooth=True)
            b.blob(plate, elbow, (0.054,) * 3)
            b.cone(plate, elbow, at, 0.055, verts=12, radius2=0.042, smooth=True)
            b.blob(plate, at, (0.045,) * 3)


# --- The Descended --------------------------------------------------------------------------

def ground_pose(t, step=0.0, lean=0.03):
    reset()
    CLIP[0] = True
    body.rotation_euler = (0, lean, 0)
    stumps(t)
    boots(step)


def descended_stand(t=0.0):
    ground_pose(t)
    skirts(t, 0.05)
    halo(0.2, 0.55)
    armed(READY, READY_WAY, 1.2, t)


def descended_walk(t):
    a = t * math.tau
    ground_pose(t, math.sin(a), 0.1)
    body.location = (0, 0, 0.022 * math.cos(2 * a))
    torso.rotation_euler = (0, 0.02, -0.09 * math.sin(a))
    head.rotation_euler = (0, -0.08, 0.06 * math.sin(a))
    skirts(t, 0.32)
    halo(0.2, 0.55)
    armed(V((0.26, -0.3, 0.98 + 0.012 * math.cos(2 * a))), V((0.1, -0.7, -0.42 + 0.05 * math.sin(a))), 1.2, t, V((0.16, 0.36, 1.02)))


def descended_attack(t, keys=RIGHT):
    hand, way, turn, lean, up, trail, rise = P.keyframes(keys, t)
    ground_pose(t, 0.75 if keys is RIGHT else -0.75, lean * 0.5)
    body.rotation_euler = (0, lean * 0.45, turn * 0.35)
    torso.rotation_euler = (0, lean * 0.45, turn * 0.65)
    head.rotation_euler = (0, -lean * 0.5, -turn * 0.5)
    skirts(t, 0.05 + 0.6 * trail)
    halo(0.2 + 0.3 * t, 0.55)
    armed(hand, way, 1.3 + 1.1 * max(1 - abs(t - 0.36) * 4, 0), t)


KNEELS, GIVES = 2.6, 1.45      # s it all takes, and when there's nobody in it any more


def descended_death(t, facing=0):
    """Its wings come back for it."""
    s = t * KNEELS
    reset()
    CLIP[0] = True
    k = smooth(min(s / 0.62, 1.0))
    open_ = smooth(min(max(s - 0.55, 0.0) / 0.65, 1.0)) + 0.12 * smooth(min(max(s - 1.15, 0.0) / 0.3, 1.0))
    body.location, body.rotation_euler = (0, 0, -0.46 * k), (0, 0.15 * k, 0)
    torso.rotation_euler, head.rotation_euler = (0, 0.12 * k - 0.2 * open_, 0), (0, 0.35 * k - 0.6 * open_, 0)
    skirts(0.35 * s, 0.05, 0.5 * k, 0.46 * k)
    boots(0.0, 0.46 * k)
    hand, way = READY.lerp(V((0.44, -0.03, 1.3)), k), READY_WAY.lerp(V((0.9, -0.2, 0.1)), min(k * 2, 1)).lerp(V((0.12, 0, -1.0)), max(k * 2 - 1, 0)).normalized()
    if s < GIVES:
        halo(0.2, 0.55 + 0.45 * open_)
        armed(hand, way, 1.2 - 0.5 * k, s)
        if open_ > 0.03:
            wings((0.2 * open_, 0.3 * open_, 0.1), 0.6 * (1 - open_), 0.0, 0.0, max(open_, 0.12), True)
        else:
            stumps(s, 1.0)
        return
    c = s - GIVES
    f = c / (KNEELS - GIVES)
    ghost.location, ghost.rotation_euler = torso.location, torso.rotation_euler
    beat = math.sin(min(c / 0.42, 1.0) * math.pi) - 0.45 * math.sin(min(max(c - 0.42, 0.0) / 0.5, 1.0) * math.pi)       # one great stroke down, and up they go
    halo(0.2, max(1.0 - c * 6.0, 0.0))
    w = seen_from_ground(torso)

    def worn(q):
        return V(w[:3, :3] @ (np.array(tuple(q)) - np.array((0, 0, WAIST))) + w[:3, 3])
    arms = []
    for e_, at in ((-1, hand), (1, hand - way * 0.21)):
        shoulder = V((0, 0.225 * e_, 1.36))
        arms.append([worn(shoulder), worn(P.ik(shoulder, at, 0.29, 0.29, (-0.35, 1.0 * e_, -0.6))), worn(at)])
    gone = f ** 1.6
    wings((0.22 + 0.4 * gone - 0.45 * beat, 0.34 - 0.75 * beat, 0.1 - 0.3 * beat), 0.0, 0.0, 0.97 * gone, 1.12, True, 0.12 * f + 1.0 * f * f, ghost)
    comes_apart(c, arms, (worn(hand), V(w[:3, :3] @ np.array(tuple(way)))), 0.7)


hover(0.1)
P.render(b, "seraphim")
if "--still" in sys.argv:
    descended_stand(0.1)
    P.render(b, "descended")
    sys.exit(0)
P.render_anim(b, "seraphim_walk", 12, walk_pose)
P.render_anim(b, "seraphim_attack", 10, attack_pose)
P.render_anim(b, "seraphim_attack2", 10, lambda t: attack_pose(t, LEFT))
P.render_anim(b, "seraphim_dive", DIVE, dive_pose)
P.render_anim(b, "seraphim_death", 32, death_pose, dirs=8)
descended_stand(0.1)
P.render(b, "descended")
P.render_anim(b, "descended_walk", 10, descended_walk)
P.render_anim(b, "descended_attack", 10, descended_attack)
P.render_anim(b, "descended_attack2", 10, lambda t: descended_attack(t, LEFT))
P.render_anim(b, "descended_death", 52, descended_death, dirs=8)


def table():
    """assets/units/seraph_blade.gd: where the sword is in every frame of every sheet, for the fire on it."""
    def ends():
        w = b.root.world()
        assert abs(w[0, 0] - 1) < 1e-6
        return "[Vector3(%.2f, %.2f, %.2f), Vector3(%.2f, %.2f, %.2f)]" % (BLADE[0].x, BLADE[0].y, BLADE[0].z - P.LOOK, BLADE[1].x, BLADE[1].y, BLADE[1].z - P.LOOK)
    rows = ["extends RefCounted", "## Written by art/blender/seraphim.py: where the Seraphim's sword is in each frame of each of its sheets, from the guard to the point:",
            "## ahead, to its left, and up, in units of the model from the middle of the frame.", "", "const AT := {"]
    for who, still, anims in (("seraphim", lambda: hover(0.1), (("walk", 12, walk_pose), ("attack", 10, attack_pose), ("attack2", 10, lambda t: attack_pose(t, LEFT)), ("dive", DIVE, dive_pose), ("death", 32, death_pose))),
                              ("descended", lambda: descended_stand(0.1), (("walk", 10, descended_walk), ("attack", 10, descended_attack), ("attack2", 10, lambda t: descended_attack(t, LEFT)), ("death", 52, descended_death)))):
        rows.append('\t"%s": {' % who)
        P.upright(b)
        b.root.rotation_euler = (0, 0, 0)
        still()
        rows.append('\t\t"": [%s],' % ends())
        for name, n, pose in anims:
            got = []
            for k in range(n):
                pose(k / n)
                b.root.rotation_euler = (0, 0, 0)
                got.append(ends())
            rows.append('\t\t"%s": [%s],' % (name, ", ".join(got)))
        rows.append("\t},")
    rows.append("}")
    with open(os.path.join(P.ROOT, "assets", "units", "seraph_blade.gd"), "w") as f:
        f.write("\n".join(rows) + "\n")


table()
print("DONE")
