"""Where each building burns: five points well inside its picture and well apart, written out for ruin_fx.gd as
assets/buildings/burn_points.gd. Run it again when a building's art changes: python3 art/soft/burn_points.py"""
import os
import re

import numpy as np
from PIL import Image

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "buildings")
info = open(os.path.join(DIR, "sprite_info.gd")).read()
out = ["extends RefCounted", "## Written by art/soft/burn_points.py: where each building catches fire, in texture px from its anchor.", "", "const POINTS := {"]
for name, ax, ay in re.findall(r'"([a-z]+)": Vector2\(([\d.]+), ([\d.]+)\)', info):
    path = os.path.join(DIR, name + ".png")
    if not os.path.exists(path):
        continue
    a = np.array(Image.open(path))[..., 3] > 200
    solid = a.copy()
    for d in (4, 8, 12):                                 # eaten in from its edge
        for dy, dx in ((d, 0), (-d, 0), (0, d), (0, -d)):
            solid &= np.roll(a, (dy, dx), (0, 1))
    ys, xs = np.nonzero(solid)
    ax, ay = float(ax), float(ay)
    pts = np.stack([xs - ax, ys - ay], 1)[::37]
    top, low = pts[:, 1].min(), pts[:, 1].max()
    pts = pts[pts[:, 1] < top + 0.7 * (low - top)]       # its upper parts
    got = [pts[np.argmin(np.abs(pts[:, 0]) + np.abs(pts[:, 1] - (top + 0.3 * (low - top))))]]
    while len(got) < 5:
        got.append(pts[np.argmax(np.min([np.linalg.norm(pts - g, axis=1) for g in got], axis=0) - 0.35 * np.linalg.norm(pts - got[0], axis=1))])
    out.append('\t"%s": [%s],' % (name, ", ".join("Vector2(%d, %d)" % tuple(g) for g in got)))
out += ["}", ""]
open(os.path.join(DIR, "burn_points.gd"), "w").write("\n".join(out))
