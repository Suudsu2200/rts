"""Fae: a tiny fairy hovering on four dragonfly wings. A slim glowing pale body, a dress of
team-coloured petals flaring round her, long glowing violet hair streaming back, pointed ears and
a glowing teal mote held in her hand. She trails sparkles of light.

She flies from birth, so the game draws her lifted over a shadow and always plays her walk sheet
(the hover, wings a blur of beats) except while attacking.

Renders the standing sprite plus two animations:
  fae_walk    8 frames: flight. The fore and hind wing pairs beat out of step, the body bobs and
              tilts forward, the hair and petal hem stream back.
  fae_attack  6 frames: she draws her hand back, the mote in it swelling, and flings a bolt of
              light forward (at t = 0.5), wings beating hard.

With --upgraded (the Moonwell's Moonlit Wings) her wings shine moon-silver instead of leaf-green
and a silver circlet sits on her brow; the sheets are named fae_up*.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/fae.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "fae_up" if UPGRADED else "fae"
C.reset_scene()
m = F.Mats()
wing_mat = m.silver if UPGRADED else m.wing
hair = C.material("fae_hair", (0.35, 0.12, 0.85), rough=0.4, emit=0.45)
vein = C.material("wing_vein", (0.9, 1.0, 1.0) if UPGRADED else (0.5, 1.0, 0.6), emit=1.5)
b = C.Builder("fae")
FLOAT = 0.35  # how far her feet hang above the ground


def build(bob=0.0, tilt=0.15, beat=0.0, hand=None, mote=1.0, stream=0.0):
    """The whole fairy. bob lifts her, tilt leans her forward, beat (-1..1) is the wing stroke
    (the hind pair lags), hand is where her right hand is, mote sizes the light in it, stream
    blows the hair and hem back."""
    with b.rebuild("all"):
        z0 = FLOAT + bob

        def at(x, y, z):  # a point on her, tilted forward about the waist
            p = Vector((x, y, z - 0.5))
            c, s = math.cos(tilt), math.sin(tilt)
            p = Vector((p.x * c + p.z * s, p.y, -p.x * s + p.z * c))
            return p + Vector((0.0, 0.0, 0.5 + z0))

        # Legs, dangling, pointed toes.
        for s in (-1, 1):
            b.rod(m.fae_skin, at(0.0, 0.05 * s, 0.42), at(-0.06 - 0.03 * s, 0.05 * s, 0.05), 0.03, verts=8)
            b.cone(m.fae_skin, at(-0.06 - 0.03 * s, 0.05 * s, 0.05), at(-0.04 - 0.03 * s, 0.05 * s, -0.05), 0.025, verts=6)
        # The petal dress: petals flaring down and out from the waist, streaming back.
        for k in range(10):
            a = k / 10 * math.tau
            top = at(0.0, 0.0, 0.55)
            tip = at(math.cos(a) * 0.2 - 0.1 * stream, math.sin(a) * 0.2, 0.22 + 0.05 * math.cos(a))
            mid = (top + tip) / 2
            b.blob(m.team, mid, (0.1, 0.06, 0.035), rot=(0, -math.atan2(0.3, 0.2), a))
        # Body, head, ears, hair.
        b.blob(m.fae_skin, at(0.0, 0.0, 0.66), (0.07, 0.08, 0.13))
        b.blob(m.team, at(0.01, 0.0, 0.64), (0.075, 0.085, 0.07))   # bodice
        b.blob(m.fae_skin, at(0.02, 0.0, 0.88), (0.085, 0.075, 0.09))
        for s in (-1, 1):
            b.cone(m.fae_skin, at(0.0, 0.07 * s, 0.9), at(-0.05, 0.15 * s, 0.97), 0.02, verts=5)
            b.blob(m.glow, at(0.095, 0.03 * s, 0.9), (0.012, 0.012, 0.01))
        for k in range(5):  # long hair streaming back
            y = (k - 2) * 0.035
            F.root(b, hair, F.curve(at(-0.02, y, 0.96), at(-0.3 - 0.15 * stream - 0.03 * abs(k - 2), y * 1.6, 0.66),
                                        (-0.05, 0, 0.06), n=3), 0.035, 0.012)
        if UPGRADED:
            b.ring(m.silver, at(0.02, 0.0, 0.95), 0.08, 0.012, axis="Z")
        # Arms: the left out for balance, the right holding the mote.
        hand = Vector(hand) if hand is not None else at(0.16, -0.14, 0.62)
        sh_r, sh_l = at(0.0, -0.08, 0.76), at(0.0, 0.08, 0.76)
        b.rod(m.fae_skin, sh_r, hand, 0.022, verts=8)
        b.rod(m.fae_skin, sh_l, at(0.05, 0.22, 0.6), 0.022, verts=8)
        b.blob(m.glow, hand + Vector((0.03, 0, 0)), (0.04 * mote,) * 3)
        # Four dragonfly wings from her shoulder blades: fore pair larger, hind pair lags.
        for s in (-1, 1):
            for pair, (length, width, lag, back) in enumerate(((0.62, 0.17, 0.0, 0.25), (0.5, 0.14, 0.6, 0.75))):
                stroke = beat * math.cos(lag) + (math.sin(lag) * 0.6 if pair else 0.0)
                ang = 0.25 + 0.65 * stroke
                root = at(-0.05, 0.035 * s, 0.8 - 0.05 * pair)
                out = Vector((-back, s * math.cos(ang), math.sin(ang)))
                F.wing(b, wing_mat, root, out, length, width, vein=vein)


def stand_pose():
    build(beat=0.6)


def walk_pose(t):
    a = t * math.tau
    build(bob=0.04 * math.sin(a * 2), tilt=0.3, beat=math.cos(a * 2), stream=0.6)


def attack_pose(t):
    back, mote, lean = P.keyframes([
        (0.0, 0.0, 1.0, 0.2),
        (0.35, 1.0, 1.8, 0.0),   # drawn back, the mote swelling
        (0.5, -0.6, 0.4, 0.35),  # flung
        (0.75, -0.3, 0.6, 0.3),
        (1.0, 0.0, 1.0, 0.2),
    ], t)
    a = t * math.tau
    h = Vector((0.16 - 0.25 * back, -0.14 + 0.06 * back, 0.62 + FLOAT + 0.1 * back))
    if back < 0:
        h = Vector((0.16 - 0.3 * back, -0.08, 0.7 + FLOAT))
    build(bob=0.03 * math.sin(a * 2), tilt=lean, beat=math.cos(a * 3), hand=h, mote=mote, stream=0.3)


def death_pose(t, facing=0):
    """Her light goes out and she falls the way a leaf does: a swing one way, a swing the other, down."""
    bob, tilt, beat, mote, stream, swing = P.keyframes([
        (0.00, 0.0, 0.15, 0.6, 1.0, 0.0, 0.0), (0.12, 0.10, -0.35, 1.2, 1.9, 0.4, 0.0), (0.28, 0.02, 0.10, 0.9, 0.9, 0.8, 0.55), (0.46, -0.10, 0.55, 1.2, 0.5, 1.0, -0.6),
        (0.62, -0.24, 1.10, 0.9, 0.25, 0.9, 0.35), (0.76, -0.50, 1.50, -0.2, 0.05, 0.3, 0.0), (0.86, -0.46, 1.42, 0.15, 0.001, 0.1, 0.0), (1.00, -0.50, 1.48, -0.25, 0.001, 0.0, 0.0)], t)
    build(bob=bob - 0.22 * max(t - 0.6, 0) / 0.4, tilt=tilt, beat=beat, mote=mote, stream=stream, hand=None)
    turn = facing * math.tau / C.DIRECTIONS                       # she comes round as she falls, to lie across the picture
    lie = 0.3 if math.cos(turn) > -0.01 else math.pi - 0.3
    round_ = math.remainder(turn - lie, math.tau) * min(max((t - 0.15) / 0.6, 0.0), 1.0)
    b.tumble.rotation_euler = (swing * 0.55, 0, swing * 0.5 + round_)
    b.tumble.location = (0, -0.28 * swing, 0.1 * abs(swing))


death_pose.per_facing = True


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 6, attack_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
