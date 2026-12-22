"""Shared pieces for the fantasy infantry: materials and simple body parts.
Figures face +X with Z up and stand on Z = 0; +Y is the figure's left.
"""
import os

import common as C

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
L, R = 1, -1


class Mats:
    def __init__(self):
        self.team = C.material("team_cloth", (1, 1, 1), metal=0.0, rough=0.85, team=True)
        self.paint = C.material("team_paint", (1, 1, 1), metal=0.2, rough=0.45, team=True)
        self.steel = C.material("steel", (0.6, 0.62, 0.66), metal=1.0, rough=0.42)
        self.dark_steel = C.material("dark_steel", (0.3, 0.31, 0.33), metal=0.9, rough=0.45)
        self.leather = C.material("leather", (0.36, 0.21, 0.1), metal=0.0, rough=0.75)
        self.dark_leather = C.material("dark_leather", (0.16, 0.1, 0.06), metal=0.0, rough=0.8)
        self.wood = C.material("wood", (0.42, 0.26, 0.11), metal=0.0, rough=0.7)
        self.skin = C.material("skin", (0.85, 0.62, 0.48), metal=0.0, rough=0.6)
        self.gold = C.material("gold", (1.0, 0.74, 0.3), metal=1.0, rough=0.25)
        self.linen = C.material("linen", (0.8, 0.78, 0.72), metal=0.0, rough=0.85)
        self.wool = C.material("wool", (0.3, 0.27, 0.22), metal=0.0, rough=0.85)
        self.feather = C.material("feather", (0.95, 0.95, 0.9), metal=0.0, rough=0.6)
        self.black = C.material("black", (0.02, 0.02, 0.02), metal=0.0, rough=0.9)


def limb(b, upper, fore, shoulder, elbow, hand, r_up=0.07, r_fore=0.065, joint=None, hand_mat=None,
         hand_r=0.055):
    """An arm (or anything jointed): upper part, elbow, forearm, round hand."""
    b.rod(upper, shoulder, elbow, r_up)
    b.blob(joint or upper, elbow, (r_up,) * 3)
    b.rod(fore, elbow, hand, r_fore)
    if hand_mat is not None:
        b.blob(hand_mat, hand, (hand_r,) * 3)


def render(b, name):
    C.setup_stage(look_at=(0.0, 0.0, 0.95), ortho_scale=3.2)
    C.render_unit(
        b, name,
        out_dir=os.path.join(ROOT, "assets", "units"),
        preview_dir=os.path.join(ROOT, "art", "previews"),
        tmp_dir=os.path.join(ROOT, "art", ".frames"),
    )
