"""The Seraphim: what the Reliquary's prayers are answered with. A tall, slight figure in silver plate with nobody's face
behind the visor, only light; six white wings, two up, two out and two down over its feet, the small feathers at their roots in
the player's colour; a broken ring of silver turning behind its head; and in both hands
a long straight silver sword that burns (seraph.gd draws the fire: seraph_blade.gd says where).

It can come down once (seraph.gd), and that's for good: its wings burn away where it lands, and it gets up and fights on foot.

  seraphim_walk    12 frames: flight. Slow, deep beats; the pairs follow one another
  seraphim_attack  10 frames: right across from one side to the other, in both hands (HIT)
  seraphim_attack2 10 frames: and back again
  seraphim_dive    16 frames: Descend (seraph.gd plays it by hand): 0-3 it goes up, wings back, the sword turned over; 4-6 down,
                   on a slant, behind the point of its sword; 7 on one knee, the sword in the ground, the wings flung wide; 8-12 they burn away; 13-15 it gets up without them
  seraphim_death   16 frames: the light goes out of it. Its wings burn away from the tips, and the armour comes down with
                   nobody in it; the sword stands where it fell a while, still alight

And what gets up, the Descended: half its ring gone, and fire where its wings were.
  descended_walk    10 frames: slow, and straight at you
  descended_attack  10 frames, and _attack2: the same cuts, and the fire goes on from them
  descended_death   14 frames: down on its knees; and wings of nothing but light open from its back, and go up without it

    python art/soft/render.py seraphim.py --frame 256
"""
import math
import os
import sys

import numpy as np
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


def wings(beat=(0.0, 0.0, 0.0), fold=0.0, back=0.0, burnt=0.0, size=1.0, light=False, up=0.0):
    """beat: how far each pair is raised (radians), top first. fold: 1 shut. back: streaming out behind. burnt: 0 whole .. 1 gone,
    from the tips in. light: only light, and up: how far it's got from its back."""
    with b.rebuild("wings"), b.under(torso):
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


def dive_pose(t):
    """Not in even time: seraph.gd says which frame."""
    reset()
    k = round(t * 16)
    if k <= 3:                                                                  # up, and the sword turned point down
        f = k / 3
        body.location, body.rotation_euler = (0, 0, 0.12 * f), (0, -0.2 * f, 0)
        wings((0.35 * f, 0.75 * f, 0.4 * f), 0.0, 0.0)
        skirts(0.1 * k, 0.22, 0.0)
        armed(READY.lerp(V((0.2, -0.03, 1.72)), f), READY_WAY.lerp(V((0.12, 0.0, -1.0)), min(f * 1.5, 1)) if f < 0.99 else V((0.12, 0, -1.0)), 1.0 + 0.4 * f, t)
    elif k <= 6:                                                                # head first, wings streaming, everything behind the point of the sword
        body.location, body.rotation_euler = (-0.62, 0, 0.12), (0, 0.85, 0)
        head.rotation_euler = (0, -0.5, 0)
        wings((0.25, 0.55 + 0.05 * (k - 5), 0.3), 0.0, 0.62)
        skirts(0.1 * k, 0.55, -0.2)
        armed(V((0.52, -0.03, 1.36)), V((1.0, 0.0, 0.08)), 1.5, t * 3)
    elif k <= 12:                                                               # down on one knee, and there go its wings
        f = (k - 7) / 5
        CLIP[0] = True
        body.location, body.rotation_euler = (0, 0, -0.46), (0, 0.3 - 0.12 * min(f * 2, 1), 0)
        torso.rotation_euler, head.rotation_euler = (0, 0.18 - 0.1 * f, 0), (0, 0.25 - 0.1 * f, 0)
        if k < 12:
            wings((0.1 - 0.3 * f, 0.1 - 0.35 * f, 0.55 - 0.3 * f), 0.0, 0.0, (0.0, 0.22, 0.45, 0.66, 0.86)[k - 7], 1.1 - 0.1 * f)
        else:
            stumps(t * 3, 1.4)
        skirts(0.1 * k, 0.1, 0.6, 0.46)
        armed(V((0.46, -0.03, 1.3)), V((0.12, 0.0, -1.0)), 1.7 - 0.7 * f, t * 3)
        halo(0.3 * t, 1.0 - 0.45 * f)
        return
    else:                                                                       # and up, on its feet
        f = (k - 12) / 3
        CLIP[0] = True
        body.location, body.rotation_euler = (0, 0, -0.46 * (1 - f)), (0, 0.18 * (1 - f) + 0.03 * f, 0)
        stumps(t * 3, 1.4 - 0.4 * f)
        skirts(0.1 * k, 0.05, 0.4 * (1 - f), 0.46 * (1 - f))
        armed(V((0.42, -0.04, 1.3)).lerp(READY, f), V((0.12, 0, -1.0)).lerp(V((0.9, -0.2, 0.1)), min(f * 2, 1)).lerp(READY_WAY, max(f * 2 - 1, 0)), 1.0, t * 2)
        halo(0.3 * t, 0.55)
        return
    halo(0.3 * t, 1.0)


LANDS = 0.45


def pile(f, t, alight):
    """The armour, with nobody in it. f: 0 as it lands .. 1."""
    CLIP[0] = True
    drop = max(1 - f * 6, 0.0)                                                 # the last of the bounce
    with b.rebuild("loose"), b.under(b.ground):
        sword(V((0.1, -0.62, 1.24)), V((0.05, -0.04, -1.0)), alight, t * 2)
        for k in range(26):                                                    # cloth, with nothing under it
            a = k * 2.39996
            r = 0.2 + 0.2 * (0.5 + 0.5 * math.sin(k * 1.7 + 1))
            c_ = V((-0.08, 0.04, 0.0))
            P.strand(b, cloth_white if k % 9 == 0 else m.team, [c_ + V((0.08 * math.cos(a + 1.2), 0.08 * math.sin(a + 1.2), 0.1)), c_ + V((0.62 * r * math.cos(a), 0.62 * r * math.sin(a), 0.085)), c_ + V((r * 1.25 * math.cos(a + 0.25), r * 1.25 * math.sin(a + 0.25), 0.035))], [0.055, 0.06, 0.045], tip=False)
        lift = 0.12 * drop
        b.blob(plate, (0.0, 0.05, 0.17 + lift), (0.19, 0.17, 0.125), rot=(0.3, 0.2, 0.5))           # the breastplate, on its back
        b.blob(dark, (0.0, 0.05, 0.24 + lift), (0.09, 0.1, 0.07), rot=(0.3, 0.2, 0.5))
        roll = 0.35 * min(f * 3, 1.0)                                          # the helm rolls off a little way
        h = V((0.2 + roll, 0.22 + 0.4 * roll, 0.12 + 0.6 * lift))
        b.blob(plate, h, (0.125, 0.105, 0.115))
        b.cone(plate, h + V((0.05, 0.02, 0.02)), h + V((0.12, 0.05, -0.05)), 0.07, verts=12, radius2=0.03, smooth=True)
        b.blob(m.black, h + V((0.085, 0.035, 0.035)), (0.045, 0.06, 0.02))       # it's dark in there now
        for q in range(3):
            F.blade(b, cloth_white if q % 2 else plate, h + V((-0.03, 0.09, 0.02)), (-0.7, 0.35, 0.5 - 0.3 * q), 0.22, 0.055, face=(0, 1, 0.2), curl=0.05)
        for x, y, a in ((-0.22, 0.4, 0.6), (0.28, -0.24, 2.0), (-0.36, -0.16, 2.9)):
            d = V((math.cos(a), math.sin(a), 0)) * 0.12
            b.cone(plate, V((x, y, 0.06 + lift)) - d, V((x, y, 0.06 + lift)) + d, 0.06, verts=12, radius2=0.042, smooth=True)
        b.blob(plate, (-0.2, -0.24, 0.08 + lift), (0.1, 0.085, 0.065))
        for k in range(5):                                                     # one or two feathers that didn't burn
            a = k * 2.4
            F.blade(b, cloth_white, (0.55 * math.cos(a), 0.6 * math.sin(a), 0.03), (math.cos(a + 1), math.sin(a + 1), 0.05), 0.24, 0.06, face=(0, 0, 1), curl=0.1)



def death_pose(t, facing=0):
    reset()
    turn = facing * math.tau / C.DIRECTIONS
    if t < LANDS:
        f = t / LANDS
        body.location = (0, 0, 0.0)
        body.rotation_euler = (0.2 * f, -0.28 * f, 0.4 * f)
        torso.rotation_euler, head.rotation_euler = (0, -0.25 * f, 0), (0, -0.5 * f, 0.2 * f)
        wings((0.35 * f, 0.6 * f, 0.9 * f), 0.0, 0.0, f)
        skirts(f, -0.25 * f, 0.1)
        halo(0.5 * f, 1.0 - f)
        with b.rebuild("arms"), b.under(torso):
            for s in (-1, 1):                                                 # nobody's holding them up
                shoulder, elbow, at = V((0, 0.225 * s, 1.36)), V((0.02, 0.4 * s, 1.36 + 0.12 * f)), V((0.1, 0.5 * s, 1.32 + 0.3 * f))
                b.cone(plate, shoulder, elbow, 0.055, verts=12, radius2=0.05, smooth=True)
                b.cone(plate, elbow, at, 0.055, verts=12, radius2=0.04, smooth=True)
                b.blob(plate, at, (0.045,) * 3)
        with b.rebuild("loose"), b.under(b.ground):
            CLIP[0] = True
            sword(V((0.1, -0.62, 1.6 - 0.36 * f)), V((0.05, -0.04, -1.0)), 1.0 - 0.2 * f, t)
        return
    f = (t - LANDS) / (1 - LANDS)
    for part in ("wings", "skirts", "halo", "arms"):
        with b.rebuild(part):
            pass
    b._whole = b.parts
    b.parts = []
    pile(f, t, 0.8 * max(1 - f * 1.25, 0))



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


def descended_death(t, facing=0):
    """Its wings come back for it."""
    reset()
    CLIP[0] = True
    k = min(t / 0.22, 1.0)
    k = k * k * (3 - 2 * k)
    open_, up, gone = P.keyframes([(0.0, 0.0, 0.0, 0.0), (0.2, 0.0, 0.0, 0.0), (0.42, 1.0, 0.0, 0.0), (0.5, 1.12, 0.05, 0.0), (0.72, 1.1, 0.55, 0.3), (0.9, 1.0, 0.95, 0.75), (1.0, 1.0, 1.1, 1.0)], t)
    if t < 0.5:
        body.location, body.rotation_euler = (0, 0, -0.46 * k), (0, 0.15 * k, 0)
        torso.rotation_euler, head.rotation_euler = (0, 0.12 * k - 0.2 * open_, 0), (0, 0.35 * k - 0.6 * open_, 0)
        skirts(t, 0.05, 0.5 * k, 0.46 * k)
        boots(0.0, 0.46 * k)
        halo(0.2, 0.55 + 0.45 * open_)
        armed(READY.lerp(V((0.44, -0.03, 1.3)), k), READY_WAY.lerp(V((0.9, -0.2, 0.1)), min(k * 2, 1)).lerp(V((0.12, 0, -1.0)), max(k * 2 - 1, 0)), 1.2 - 0.5 * k, t * 2)
        if open_ > 0.05:
            wings((0.2 * open_, 0.3 * open_, 0.1), 0.6 * (1 - open_), 0.0, 0.0, open_, True)
        else:
            stumps(t * 2, 1.0)
        return
    for part in ("skirts", "halo", "arms", "boots"):
        with b.rebuild(part):
            pass
    body.location = (0, 0, -0.46)
    wings((0.2 + 0.5 * gone, 0.3 - 0.7 * math.sin(min((t - 0.5) * 6, math.pi)), 0.1), 0.0, 0.0, gone, 1.1, True, up)
    b._whole = b.parts
    mine = {id(q) for q in b._groups["wings"]}
    b.parts = [q for q in b.parts if id(q) in mine]
    pile((t - 0.5) / 0.5, t, 0.7 * max(1 - (t - 0.5) * 3, 0))


hover(0.1)
P.render(b, "seraphim")
if "--still" in sys.argv:
    descended_stand(0.1)
    P.render(b, "descended")
    sys.exit(0)
P.render_anim(b, "seraphim_walk", 12, walk_pose)
P.render_anim(b, "seraphim_attack", 10, attack_pose)
P.render_anim(b, "seraphim_attack2", 10, lambda t: attack_pose(t, LEFT))
P.render_anim(b, "seraphim_dive", 16, dive_pose)
P.render_anim(b, "seraphim_death", 16, death_pose)
descended_stand(0.1)
P.render(b, "descended")
P.render_anim(b, "descended_walk", 10, descended_walk)
P.render_anim(b, "descended_attack", 10, descended_attack)
P.render_anim(b, "descended_attack2", 10, lambda t: descended_attack(t, LEFT))
P.render_anim(b, "descended_death", 14, descended_death)


def table():
    """assets/units/seraph_blade.gd: where the sword is in every frame of every sheet, for the fire on it."""
    def ends():
        w = b.root.world()
        assert abs(w[0, 0] - 1) < 1e-6
        return "[Vector3(%.2f, %.2f, %.2f), Vector3(%.2f, %.2f, %.2f)]" % (BLADE[0].x, BLADE[0].y, BLADE[0].z - P.LOOK, BLADE[1].x, BLADE[1].y, BLADE[1].z - P.LOOK)
    rows = ["extends RefCounted", "## Written by art/blender/seraphim.py: where the Seraphim's sword is in each frame of each of its sheets, from the guard to the point:",
            "## ahead, to its left, and up, in units of the model from the middle of the frame.", "", "const AT := {"]
    for who, still, anims in (("seraphim", lambda: hover(0.1), (("walk", 12, walk_pose), ("attack", 10, attack_pose), ("attack2", 10, lambda t: attack_pose(t, LEFT)), ("dive", 16, dive_pose), ("death", 16, death_pose))),
                              ("descended", lambda: descended_stand(0.1), (("walk", 10, descended_walk), ("attack", 10, descended_attack), ("attack2", 10, lambda t: descended_attack(t, LEFT)), ("death", 14, descended_death)))):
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
