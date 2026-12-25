"""Imp: the smallest thing the pit bothers to give wings. All head, ears and grin on a body like a pot, with
bat's wings twice its size (their webs in the team colour), a tail with a mind of its own, and a handful of
fire that it can't wait to throw at somebody.

It flies from the day it's called up, so the game draws it lifted over a shadow and plays its walk sheet all
the time except while it attacks.

Renders the standing sprite plus three animations:
  imp_walk    8 frames: flight, one wingbeat, its feet and tail trailing
  imp_attack  9 frames: fire gathered over its shoulder, legs drawn up (1, 2), wings and arm coming over
              together (3), let go (4), tipped right over by it (5), and up again, pleased with itself (6 to 8)
  imp_death   10 frames: it folds up, tumbles and hits the ground

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/imp.py -- --frame 256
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
V = Vector
skin = C.material("imp_skin", (0.52, 0.045, 0.05), rough=0.6)
skin_dark = C.material("imp_skin_dark", (0.2, 0.012, 0.03), rough=0.7)
belly = C.material("imp_belly", (0.75, 0.24, 0.12), rough=0.65)
horn = C.material("imp_horn", (0.62, 0.5, 0.34), rough=0.5)
web_low = C.material("imp_web_low", (0.62, 0.62, 0.62), rough=0.75, team=True)
core = C.material("imp_fire_core", (1.0, 0.8, 0.35), rough=0.3, emit=1.7)
hollow = C.material("imp_mouth", (0.05, 0.004, 0.01), rough=1.0)
b = C.Builder("imp")
FLOAT = 0.42


def build(bob=0.0, tilt=0.2, wing=0.4, fold=0.0, r_hand=(0.26, -0.24, 0.62), l_hand=(0.22, 0.26, 0.6), legs=0.0, fire=1.0, jaw=0.25, tail=0.0, look=0.0):
    """wing: how far up they are (radians); fold: 0 spread, 1 shut; legs: 0 trailing, 1 drawn up; hands are in its
    own upright frame; look tips the head up."""
    with b.rebuild("all"):
        z0 = FLOAT + bob
        c, s = math.cos(tilt), math.sin(tilt)

        def at(x, y, z):
            x, z = x, z - 0.55
            return V((x * c + z * s, y, -x * s + z * c + 0.55 + z0))

        def line(mat, pts, radii, tip=True):
            P.strand(b, mat, [at(*p) for p in pts], radii, tip=tip)

        b.blob(skin, at(0.0, 0, 0.5), (0.125, 0.12, 0.14))                     # a pot of a body
        b.blob(belly, at(0.045, 0, 0.48), (0.1, 0.092, 0.108))
        line(m.leather, [(0.09 * math.cos(a), 0.125 * math.sin(a), 0.4) for a in [k / 10 * math.tau for k in range(11)]], [0.026] * 11, tip=False)
        for k in range(5):                                                     # a scrap of loincloth
            y = (k - 2) * 0.032
            line(m.team, [(0.085, y, 0.41), (0.11 - 0.02 * abs(k - 2), y * 1.2, 0.3), (0.08, y * 1.3, 0.21 + 0.02 * (k % 2))], [0.028, 0.026])
        # The head: more than half of it, and most of that is ears and teeth.
        hx, hz = 0.075, 0.82
        h = lambda x, y, z: at(hx + x * math.cos(look) - z * math.sin(look), y, hz + z * math.cos(look) + x * math.sin(look))
        def hline(mat, pts, radii, tip=True):
            P.strand(b, mat, [h(*p) for p in pts], radii, tip=tip)
        b.blob(skin, h(0, 0, 0), (0.18, 0.185, 0.16))
        b.blob(skin, h(0.075, 0, -0.065), (0.13, 0.145, 0.085))
        b.cone(skin, h(0.15, 0, 0.0), h(0.255, 0, -0.03), 0.042, verts=8)
        hline(hollow, [(0.13, 0.115, -0.045), (0.185, 0.055, -0.075 - 0.03 * jaw), (0.198, 0, -0.085 - 0.04 * jaw), (0.185, -0.055, -0.075 - 0.03 * jaw), (0.13, -0.115, -0.045)],
              [0.016, 0.022 + 0.03 * jaw, 0.026 + 0.036 * jaw, 0.022 + 0.03 * jaw, 0.016], tip=False)     # a grin from ear to ear
        for k in range(6):
            y = (k - 2.5) * 0.037
            top = h(0.215 - 0.35 * abs(y), y, -0.06 - 0.02 * jaw)
            b.cone(m.tooth, top, h(0.225 - 0.35 * abs(y), y, -0.1 - 0.04 * jaw), 0.013, verts=5)
        for q in (-1, 1):
            b.blob(m.eye, h(0.145, 0.073 * q, 0.035), (0.034, 0.042, 0.04))
            b.blob(hollow, h(0.176, 0.068 * q, 0.032), (0.012, 0.012, 0.024))
            hline(skin_dark, [(0.155, 0.025 * q, 0.058), (0.13, 0.12 * q, 0.105)], [0.028, 0.022], tip=False)    # brows, wickedly
            hline(skin, [(-0.02, 0.15 * q, 0.02), (-0.06, 0.3 * q, 0.075), (-0.12, 0.47 * q, 0.17)], [0.07, 0.064])    # ears
            hline(belly, [(0.012, 0.18 * q, 0.022), (-0.03, 0.3 * q, 0.075), (-0.085, 0.41 * q, 0.135)], [0.032, 0.036])
            hline(horn, [(0.04, 0.085 * q, 0.13), (0.045, 0.135 * q, 0.21), (0.0, 0.155 * q, 0.29), (-0.055, 0.125 * q, 0.34)], [0.042, 0.036, 0.026])
        # Arms, legs, tail.
        for q, hand in ((1, l_hand), (-1, r_hand)):
            sh, hand = V((0.03, 0.115 * q, 0.6)), V(hand)
            elbow = P.ik(sh, hand, 0.17, 0.17, (-0.4, 0.8 * q, -0.4))
            line(skin, [sh, elbow, hand], [0.036, 0.028, 0.025], tip=False)
            b.blob(skin_dark, at(*hand), (0.04, 0.038, 0.036))
            d = (hand - elbow).normalized()
            for j in (-1, 0, 1):
                line(skin_dark, [hand + V((0, 0.018 * j, 0.0)), hand + d * 0.045 + V((0, 0.032 * j, 0.01)), hand + d * 0.085 + V((0, 0.03 * j, -0.012))], [0.016, 0.013])
            kx = -0.03 + 0.15 * legs
            line(skin, [(0.0, 0.06 * q, 0.41), (kx, 0.085 * q, 0.3 + 0.07 * legs), (kx - 0.09 - 0.03 * q * (1 - legs), 0.08 * q, 0.19 + 0.05 * legs)], [0.05, 0.034, 0.025], tip=False)
            foot = V((kx - 0.09 - 0.03 * q * (1 - legs), 0.08 * q, 0.19 + 0.05 * legs))
            for j in (-1, 0, 1):
                line(skin_dark, [foot, foot + V((0.05, 0.028 * j, -0.035)), foot + V((0.085, 0.035 * j, -0.06))], [0.022, 0.016])
        sw = [math.sin(tail - 0.8 * k) for k in range(5)]
        tl = [(-0.1, 0, 0.42), (-0.24, 0.03 * sw[1], 0.32), (-0.38, 0.07 * sw[2], 0.3), (-0.48, 0.1 * sw[3], 0.4), (-0.5, 0.13 * sw[4], 0.52)]
        line(skin, tl, [0.036, 0.028, 0.022, 0.017, 0.014], tip=False)
        e = V(tl[-1])
        for w in ((0.0, 0.0, 0.15), (0.0, 0.07, 0.02), (0.0, -0.07, 0.02)):      # and the barb on the end of it
            line(skin_dark, [e, e + V(w)], [0.032 if w[1] == 0 else 0.02, 0.01])
        # The wings: an arm, three long fingers and the web hung between them.
        for q in (-1, 1):
            u = wing * (1 - fold) + 0.9 * fold
            reach = 1.0 - 0.62 * fold

            def fin(back, out, up):                                              # out along the wing, up off it
                o, w = out * reach, up
                return (-0.07 + back, q * (0.05 + o * math.cos(u) - w * math.sin(u)), 0.64 + o * math.sin(u) + w * math.cos(u))
            root, wrist = fin(0, 0, 0), fin(0.05, 0.27, 0.1)
            tips = [fin(0.02, 0.76, 0.02), fin(-0.22, 0.66, -0.08), fin(-0.38, 0.42, -0.1)]
            end = (-0.1, 0.05 * q, 0.44)
            line(skin_dark, [root, wrist], [0.034, 0.03], tip=False)
            line(horn, [wrist, V(wrist) + V((0.07, 0.0, 0.05))], [0.02, 0.012])
            mids = []
            for tp in tips:
                k = V(wrist).lerp(V(tp), 0.5) + V((0, 0, 0.035))
                mids.append(k)
                line(skin_dark, [wrist, k, tp], [0.024, 0.018])
            # each web: from the wrist out between two fingers, its edge drawn in between them
            hang = [(wrist, mids[0], tips[0]), (wrist, mids[1], tips[1]), (wrist, mids[2], tips[2]), (root, V(root).lerp(V(end), 0.5), end)]
            for n in range(3):
                (w0, k0, t0), (w1, k1, t1) = hang[n], hang[n + 1]
                edge = V(t0).lerp(V(t1), 0.5).lerp(V(wrist), 0.24) - V((0, 0, 0.02))
                vs = [at(*w0), at(*k0), at(*t0), at(*edge), at(*t1), at(*k1), at(*w1)]
                P.sheet(b, m.team if n != 1 else web_low, vs, [[0, 1, 3], [1, 2, 3], [0, 3, 5], [3, 4, 5], [0, 5, 6]])
        # The handful of fire.
        if fire > 0.03:
            p = at(*(V(r_hand) + V((0.03, 0, 0.05))))
            b.blob(core, p, (0.05 * fire,) * 3)
            for k in range(5):
                a = k / 5 * math.tau + tail
                o = V((math.cos(a), math.sin(a), 0)) * 0.04 * fire
                P.strand(b, m.fire if k % 2 else m.fire_dim, [p + o - V((0, 0, 0.02 * fire)), p + o * 1.3 + V((-0.02, 0, 0.09 * fire)), p + V((-0.07 * fire, 0, 0.24 * fire)) + o * 0.5], [0.04 * fire, 0.045 * fire])


def stand_pose():
    build(wing=0.45, tail=0.6)


def walk_pose(t):
    a = t * math.tau
    build(bob=-0.045 * math.sin(a), tilt=0.4, wing=0.3 + 0.75 * math.cos(a), tail=a, l_hand=(0.14, 0.27, 0.52), r_hand=(0.2, -0.27, 0.56 + 0.02 * math.sin(a)), look=0.2)


THROW = [   # bob, tilt, wings, right hand, left hand, legs, fire, jaw, tail, look
    (0.0, 0.2, 0.45, (0.26, -0.24, 0.62), (0.22, 0.26, 0.6), 0.0, 1.0, 0.25, 0.0, 0.0),
    (0.04, 0.0, 0.8, (0.1, -0.3, 0.78), (0.3, 0.2, 0.68), 0.5, 1.3, 0.4, 0.7, 0.05),
    (0.08, -0.25, 1.15, (-0.08, -0.28, 0.88), (0.34, 0.14, 0.76), 1.0, 1.75, 0.7, 1.5, 0.12),     # wound right up
    (0.07, 0.15, 0.7, (0.12, -0.28, 0.93), (0.24, 0.26, 0.66), 0.6, 1.8, 0.9, 2.2, 0.0),
    (0.0, 0.75, -0.35, (0.34, -0.1, 0.56), (-0.02, 0.32, 0.6), 0.1, 0.0, 1.0, 3.0, 0.3),          # gone
    (-0.02, 0.95, -0.5, (0.27, 0.02, 0.44), (-0.08, 0.32, 0.64), 0.5, 0.0, 0.9, 3.8, 0.45),       # and it nearly goes after it
    (0.02, 0.6, 0.35, (0.25, -0.1, 0.48), (0.02, 0.32, 0.62), 0.8, 0.0, 0.8, 4.5, 0.4),
    (0.05, 0.3, 0.9, (0.22, -0.2, 0.55), (0.14, 0.3, 0.62), 0.5, 0.35, 0.7, 5.2, 0.2),
    (0.02, 0.2, 0.5, (0.25, -0.24, 0.6), (0.2, 0.27, 0.6), 0.15, 0.7, 0.4, 5.9, 0.05)]


def attack_pose(t):
    bob, tilt, wing, r, l, legs, fire, jaw, tail, look = THROW[int(round(t * len(THROW)))]
    build(bob, tilt, wing, 0.0, r, l, legs, fire, jaw, tail, look)


def death_pose(t, facing=0):
    """Knocked out of the air: its wings go up over its head, it turns head over heels, and it's a small heap."""
    bob, tilt, wing, fold, legs, jaw, fire = P.keyframes([
        (0.00, 0.0, 0.2, 0.5, 0.0, 0.0, 0.3, 1.0), (0.12, 0.08, -0.4, 1.2, 0.0, 0.7, 1.0, 1.6), (0.3, 0.0, -1.5, 1.35, 0.35, 1.0, 1.0, 0.4),
        (0.48, -0.12, -3.0, 1.3, 0.5, 1.0, 0.8, 0.0), (0.64, -0.44, -4.6, 0.6, 0.35, 0.5, 0.6, 0.0), (0.76, -0.36, -4.85, 0.35, 0.25, 0.3, 0.4, 0.0),
        (0.88, -0.46, -4.72, 0.12, 0.15, 0.2, 0.3, 0.0), (1.00, -0.45, -4.72, 0.08, 0.15, 0.2, 0.3, 0.0)], t)
    out = min(t / 0.5, 1.0)
    build(bob, tilt, wing, fold, (0.2, -0.26 - 0.08 * out, 0.62 + 0.16 * out), (0.18, 0.28 + 0.08 * out, 0.6 + 0.2 * out), legs, fire, jaw, 2.0 + 3 * t, 0.0)
    turn = facing * math.tau / C.DIRECTIONS
    lie = 0.35 if math.cos(turn) > -0.01 else math.pi - 0.35
    b.tumble.rotation_euler = (0, 0, math.remainder(turn - lie, math.tau) * min(max((t - 0.1) / 0.55, 0.0), 1.0))


death_pose.per_facing = True


stand_pose()
P.render(b, "imp")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "imp_walk", 8, walk_pose)
P.render_anim(b, "imp_attack", 9, attack_pose)
P.render_anim(b, "imp_death", 10, death_pose)
print("DONE")
