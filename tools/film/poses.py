# contact sheet: pose x frames for some facings. args after --: out pose[,pose] facings
import sys, os
sys.path.insert(0, "art/blender")
args = sys.argv[sys.argv.index("--") + 1:]
sys.argv = ["x"] + (["--upgraded"] if len(args) > 3 else [])
src = open("art/blender/swordsman.py").read().split('print("WALK_STRIDE"')[0].replace("__file__", '"art/blender/swordsman.py"')
exec(compile(src, "swordsman", "exec"))
import math
np = C.np
C.setup_stage(look_at=(0.0, 0.0, P.LOOK), ortho_scale=P.SPAN * 0.92)
b.scene = None
px = 170
poses, facings = args[1].split(","), [int(x) for x in args[2].split(",")]
frames = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10] if "walk" not in args[1] else range(12)
frames = list(frames)
P.upright(b)
sheet = np.zeros((len(poses) * len(facings) * px, len(frames) * px, 4), dtype=np.float32)
tmp = args[0] + "_tmp.png"
for pi, p in enumerate(poses):
    for k, f in enumerate(frames):
        globals()[p](f / 12)
        for fi, d in enumerate(facings):
            b.root.rotation_euler = (0, 0, -d * math.tau / 16)
            C._render(tmp, px)
            y = (pi * len(facings) + fi) * px
            sheet[y:y + px, k * px:(k + 1) * px] = C._load(tmp)
bg = np.array([0.2, 0.26, 0.17, 1.0], dtype=np.float32)
a = sheet[..., 3:4]
sheet = sheet * a + bg * (1 - a); sheet[..., 3] = 1
C._save(sheet, args[0])
print("SHEET", sheet.shape)
