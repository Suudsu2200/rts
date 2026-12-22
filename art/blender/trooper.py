"""The power-armoured body all the infantry share. Unit scripts add their own back pack,
weapon and arms. The body faces +X; +Y is the soldier's left.
"""
import os

import common as C

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
L, R = 1, -1
SHOULDER = {L: (0.0, 0.45, 1.44), R: (0.0, -0.45, 1.44)}


class Mats:
    def __init__(self, visor=(1.0, 0.45, 0.05), glow=(0.15, 0.75, 1.0), glow_emit=1.5):
        self.armor = C.material("armor", (1, 1, 1), metal=0.35, rough=0.35, team=True)
        self.under = C.material("undersuit", (0.08, 0.085, 0.1), metal=0.2, rough=0.7)
        self.plate = C.material("plate", (0.28, 0.3, 0.33), metal=0.85, rough=0.3)
        self.gunmetal = C.material("gunmetal", (0.12, 0.13, 0.15), metal=0.9, rough=0.25)
        self.bright = C.material("bright", (0.55, 0.58, 0.62), metal=1.0, rough=0.15)
        self.visor = C.material("visor", visor, rough=0.1, emit=1.6)
        self.glow = C.material("glow", glow, rough=0.2, emit=glow_emit)


def body(b, m):
    """Legs, torso, pauldrons and helmet."""
    for s in (L, R):
        y = 0.21 * s
        b.box(m.plate, (0.06, y, 0.09), (0.40, 0.22, 0.18), bevel=0.04)          # boot
        b.box(m.armor, (0.0, y, 0.36), (0.27, 0.22, 0.38), bevel=0.05)           # shin guard
        b.box(m.plate, (0.11, y, 0.57), (0.14, 0.20, 0.17), bevel=0.04)          # knee plate
        b.box(m.under, (-0.02, y, 0.76), (0.26, 0.21, 0.32), bevel=0.05)         # thigh
        b.box(m.armor, (0.0, y * 1.25, 0.80), (0.22, 0.08, 0.26), bevel=0.03)    # outer thigh plate

    b.box(m.plate, (0.0, 0.0, 0.96), (0.40, 0.58, 0.16), bevel=0.04)             # belt
    b.box(m.under, (0.02, 0.0, 1.08), (0.36, 0.46, 0.18), bevel=0.05)            # abdomen
    b.box(m.armor, (0.0, 0.0, 1.32), (0.56, 0.72, 0.42), bevel=0.10)             # chest
    b.box(m.armor, (0.17, 0.0, 1.36), (0.28, 0.50, 0.30), bevel=0.08)            # chest plate
    b.box(m.plate, (0.31, 0.0, 1.30), (0.04, 0.30, 0.10), bevel=0.015)           # chest vent

    # Pauldrons: broad angled plates that slope down and out, with a metal ridge and trim.
    for s in (L, R):
        tilt = (-0.35 * s, 0, 0)
        b.box(m.armor, (-0.02, 0.46 * s, 1.53), (0.44, 0.27, 0.17), bevel=0.07, rot=tilt)
        b.box(m.plate, (-0.02, 0.47 * s, 1.44), (0.46, 0.28, 0.04), bevel=0.015, rot=tilt)
        b.box(m.plate, (-0.02, 0.42 * s, 1.63), (0.40, 0.05, 0.03), bevel=0.01, rot=tilt)

    # Head: collar, rounded helmet, jaw guard, wide visor slit.
    b.box(m.under, (0.0, 0.0, 1.58), (0.30, 0.38, 0.10), bevel=0.04)
    b.blob(m.armor, (0.03, 0.0, 1.73), (0.21, 0.19, 0.19))
    b.box(m.plate, (0.17, 0.0, 1.66), (0.12, 0.22, 0.10), bevel=0.04)
    b.box(m.visor, (0.205, 0.0, 1.76), (0.06, 0.28, 0.08), bevel=0.02)


def power_pack(b, m):
    """The standard back pack: twin exhausts and a glowing core strip."""
    b.box(m.plate, (-0.40, 0.0, 1.36), (0.30, 0.56, 0.48), bevel=0.06)
    b.box(m.glow, (-0.56, 0.0, 1.34), (0.02, 0.30, 0.06), bevel=0.0)
    for s in (L, R):
        b.rod(m.gunmetal, (-0.50, 0.18 * s, 1.40), (-0.50, 0.18 * s, 1.78), 0.075)
        b.rod(m.under, (-0.50, 0.18 * s, 1.77), (-0.50, 0.18 * s, 1.80), 0.055)


def arm(b, m, side, elbow, hand, gauntlet=(0.15, 0.13, 0.12), shoulder=None, size=1.0,
        fore=None, joint=None, glove=None):
    """Upper arm from the shoulder to the elbow, armoured forearm to the hand.
    size scales the arm's thickness; fore / joint / glove override the forearm, elbow and hand materials."""
    b.rod(m.under, shoulder or SHOULDER[side], elbow, 0.11 * size)
    b.rod(fore or m.armor, elbow, hand, 0.12 * size, bevel=0.02)
    b.blob(joint or m.plate, elbow, (0.11 * size,) * 3)
    b.box(glove or m.plate, hand, gauntlet, bevel=0.04)


def render(b, name):
    C.setup_stage(look_at=(0.0, 0.0, 0.95), ortho_scale=3.2)
    C.render_unit(
        b, name,
        out_dir=os.path.join(ROOT, "assets", "units"),
        preview_dir=os.path.join(ROOT, "art", "previews"),
        tmp_dir=os.path.join(ROOT, "art", ".frames"),
    )
