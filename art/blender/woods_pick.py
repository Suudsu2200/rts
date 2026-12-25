"""Cuts the views of woods.py's models that forest.gd uses out of their sheets: woods_pick.py <dir>"""
import os
import sys

from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "terrain")
VIEWS = {"tree_1": ("oak", 0), "tree_2": ("ash", 0), "tree_3": ("elm", 0), "tree_4": ("oak", 7), "tree_5": ("ash", 6), "tree_6": ("elm", 9),
         "pine_1": ("fir", 0), "pine_2": ("fir2", 5), "autumn_1": ("rust", 0), "autumn_2": ("gold", 3),
         "rock_1": ("rock1", 0), "rock_2": ("rock2", 6), "rock_3": ("rock3", 2), "bush_1": ("bush", 0), "bush_2": ("fern", 0)}
for name, (model, view) in VIEWS.items():
    sheet = Image.open(os.path.join(sys.argv[1], "w_%s.png" % model))
    px = sheet.width // 4
    sheet.crop((view % 4 * px, view // 4 * px, view % 4 * px + px, view // 4 * px + px)).save(os.path.join(OUT, name + ".png"))
