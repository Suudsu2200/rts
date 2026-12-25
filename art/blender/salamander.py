"""Salamander: a great fire lizard raised in the Bestiary. Low, long and heavy: a broad flat head
with glowing eyes and an ember-lit throat, a thick body in deep red scales over a yellow belly,
black mottling and glowing ember spots along the back, a crest of team-coloured spines from
head to tail, four splayed clawed legs and a long tapering tail.

Renders the standing sprite plus two animations:
  salamander_walk    8 frames: the lizard gait. Diagonal legs step together while the spine
                     swings side to side, the tail whipping after the body.
  salamander_attack  6 frames: it rears back, throat glowing brighter, then lunges and spits a
                     gob of fire (at t = 0.5) and settles.

With --upgraded (the Bestiary's Draconic Aspect) it has great dragon wings, membranes in a
glowing ember orange on dark ribs, and golden horns, and the sheets are named salamander_up*:
the walk becomes the flight, with the wings beating, legs tucked under and tail streaming.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/salamander.py [-- --upgraded]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

UPGRADED = "--upgraded" in sys.argv
NAME = "salamander_up" if UPGRADED else "salamander"

C.reset_scene()
m = P.Mats()
# Blender colours are linear: these read as deep scarlet, warm yellow and glowing ember.
skin = C.material("salamander_skin", (0.2, 0.012, 0.004), rough=0.4)
skin_dark = C.material("salamander_dark", (0.025, 0.006, 0.004), rough=0.5)
belly = C.material("salamander_belly", (0.9, 0.42, 0.03), rough=0.55)
ember = C.material("ember", (1.0, 0.32, 0.04), rough=0.3, emit=1.3)
eye = C.material("eye", (1.0, 0.85, 0.2), rough=0.2, emit=1.4)
claw = C.material("claw", (0.08, 0.07, 0.06), rough=0.4)
horn = C.material("horn_gold", (1.0, 0.72, 0.28), metal=1.0, rough=0.25) if UPGRADED else \
    C.material("horn", (0.2, 0.15, 0.1), rough=0.5)
wing_rib = C.material("wing_rib", (0.08, 0.02, 0.01), rough=0.5)
wing_web = C.material("wing_web", (0.55, 0.07, 0.01), rough=0.6, emit=0.18)

b = C.Builder("salamander")


def raw_mesh(mat, verts, faces):
    """A part from raw vertices and faces (both sides lit: the wing membranes are open sheets)."""
    if hasattr(b, "sheet"):                              # art/soft/render.py, which needs no Blender
        return b.sheet(mat, verts, faces)
    import bmesh
    import bpy
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    mod = o.modifiers.new("thick", "SOLIDIFY")
    mod.thickness = 0.02
    return b._finish(o, mat, smooth=False)


# --- The body, rebuilt for every pose --------------------------------------------------------
#
# The spine is a chain of points from the snout back to the tail tip; pose functions bend it
# (sway: sideways, in units of the body's width; lift: up) and place the feet.

SPINE = [  # (x, z, half-width, half-height) from the head back
    (0.86, 0.36, 0.15, 0.1),   # snout
    (0.68, 0.4, 0.19, 0.13),   # head
    (0.48, 0.38, 0.17, 0.14),  # neck
    (0.25, 0.36, 0.25, 0.19),  # chest
    (0.0, 0.35, 0.27, 0.2),    # belly
    (-0.25, 0.33, 0.24, 0.18), # hips
    (-0.48, 0.28, 0.17, 0.13), # tail root
    (-0.7, 0.22, 0.12, 0.1),
    (-0.9, 0.16, 0.085, 0.075),
    (-1.08, 0.12, 0.055, 0.05),
    (-1.22, 0.09, 0.03, 0.03), # tail tip
]
SHOULDER_X, HIP_X = 0.25, -0.25


def spine_points(sway, lift=0.0, rear=0.0, tail_lift=0.0):
    """The spine with a travelling sideways wave (sway(i) gives each point's offset) and the
    front end raised by rear (head up) and the tail by tail_lift."""
    pts = []
    for i, (x, z, w, h) in enumerate(SPINE):
        front = max(0.0, (x - 0.1) / 0.8)   # 0 behind the chest, 1 at the snout
        back = max(0.0, (-x - 0.4) / 0.8)   # 0 ahead of the tail, 1 at the tip
        pts.append((Vector((x - rear * 0.12 * front, sway(i), z + lift + rear * 0.32 * front ** 1.3 + tail_lift * back)), w, h))
    return pts


def build_body(pts, feet, mouth=0.0, glow=1.0):
    """Builds the beast along the spine `pts`; feet maps (side, 'front'/'back') to foot points;
    mouth (0..1) opens the jaw; glow brightens the throat and back embers."""
    for i, (p, w, h) in enumerate(pts):
        if i == 0:
            continue  # the snout is built with the head
        mat = skin
        b.blob(mat, p, (max(w, 0.06) * 1.25, w, h))
        if 2 <= i <= 7:  # yellow belly under the body
            b.blob(belly, p + Vector((0, 0, -h * 0.45)), (w * 1.15, w * 0.8, h * 0.6))
        if i < len(pts) - 1:  # fill the gap to the next segment
            q, w2, h2 = pts[i + 1]
            b.blob(mat, (p + q) / 2, ((p - q).length * 0.75, (w + w2) / 2, (h + h2) / 2))
    # Mottling and glowing ember spots along the back, crest spines in team colour.
    for i in range(2, 9):
        p, w, h = pts[i]
        for s in (-1, 1):
            b.blob(skin_dark, p + Vector((0.03 * s, s * w * 0.7, h * 0.5)), (w * 0.3, w * 0.12, h * 0.22))
        if 3 <= i <= 7:
            for s in (-1, 1):  # glowing ember spots either side of the crest
                b.blob(ember, p + Vector((-0.02, s * w * 0.38, h * 0.82)), (w * 0.2 * glow ** 0.5, w * 0.14 * glow ** 0.5, 0.035))
        spine_h = (0.15 if i <= 5 else 0.11 - 0.012 * (i - 6)) * (1.0 if i > 2 else 0.8)
        top = p + Vector((0, 0, h * 0.85))
        b.cone(m.paint, top, top + Vector((-0.1, 0, spine_h)), w * 0.24, verts=8)
    # Head: broad flat skull, snout, glowing eyes, horns, an ember throat, the lower jaw.
    head, hw, hh = pts[1]
    snout, sw, sh = pts[0]
    fwd = (snout - head).normalized()
    side = Vector((0, 0, 1)).cross(fwd).normalized()
    up = fwd.cross(side).normalized()
    b.blob(skin, head + up * 0.01, (0.21, hw * 1.12, hh * 0.85))  # broad, flat skull
    b.blob(skin, snout + fwd * 0.04, (0.16, sw, sh * 0.85))
    for s in (-1, 1):
        b.blob(eye, head + fwd * 0.07 + side * s * hw * 0.78 + up * hh * 0.45, (0.04, 0.035, 0.035))
        b.blob(skin_dark, head + fwd * 0.07 + side * s * hw * 0.8 + up * hh * 0.75, (0.06, 0.04, 0.02))  # brow
        base = head - fwd * 0.08 + side * s * hw * 0.55 + up * hh * 0.7
        prev = base
        for k in range(1, 4):  # swept-back horns
            a = k / 3
            at = base - fwd * 0.16 * a + side * s * 0.05 * a + up * (0.1 * a - 0.04 * a * a)
            b.rod(horn, prev, at, 0.035 - 0.009 * k, verts=8)
            prev = at
    jaw_open = 0.35 * mouth
    jaw_dir = (fwd * math.cos(jaw_open) - up * math.sin(jaw_open)).normalized()
    b.blob(belly, head - up * hh * 0.55 + jaw_dir * 0.14, (0.19, hw * 0.8, 0.05))
    b.blob(ember, head - up * hh * 0.4 + fwd * 0.05, (0.12 * glow, hw * 0.55, 0.05 * glow))  # throat
    if mouth > 0.4:  # fire welling in the open mouth
        b.blob(ember, snout + fwd * 0.1 - up * 0.05, (0.08 * mouth, 0.06 * mouth, 0.05 * mouth))
    # Legs: splayed out from the shoulders and hips, elbows high, clawed feet flat on the ground.
    for (s, end), foot in feet.items():
        i = 3 if end == "front" else 5
        p, w, h = pts[i]
        root = p + Vector((0, s * w * 0.8, -h * 0.2))
        foot = Vector(foot)
        knee = (root + foot) / 2 + Vector((0, s * 0.1, 0.1))
        b.rod(skin, root, knee, 0.09, verts=12)
        b.blob(skin, knee, (0.09, 0.09, 0.09))
        b.rod(skin, knee, foot + Vector((0, 0, 0.04)), 0.075, verts=12)
        b.blob(skin_dark, foot + Vector((0.02, 0, 0.03)), (0.09, 0.07, 0.035))
        for t in (-0.6, 0.0, 0.6):  # claws
            d = Vector((math.cos(t), s * math.sin(t) * 0.8, 0))
            b.cone(claw, foot + d * 0.07 + Vector((0, 0, 0.02)), foot + d * 0.15, 0.02, verts=6)


def build_wings(pts, beat, fold=0.0):
    """Dragon wings from the shoulders: an arm bone up to the wrist, four finger bones fanning out
    and an ember membrane between them. beat (-1 down .. 1 up) swings them about the body's
    axis; the finger tips lag behind the arm, so they curl through the stroke."""
    chest, w, h = pts[3]
    for s in (-1, 1):
        root = chest + Vector((-0.04, s * w * 0.55, h * 0.75))
        ang = 0.55 * beat + 0.1           # the arm's lift above level
        tip_ang = 0.75 * beat + 0.05      # the fingers swing further (they lag and whip)
        span = 1.0 - 0.45 * fold

        def out(length, a, back):
            return Vector((-back, s * length * math.cos(a) * span, length * math.sin(a) * span))

        wrist = root + out(0.62, ang, 0.08)
        b.rod(wing_rib, root, wrist, 0.035, verts=8)
        b.blob(wing_rib, wrist, (0.045, 0.045, 0.045))
        tips = []
        for k, (length, back) in enumerate(((0.62, -0.1), (0.66, 0.22), (0.56, 0.5), (0.4, 0.72))):
            tip = wrist + out(length, tip_ang - 0.12 * k, back)
            b.rod(wing_rib, wrist, tip, 0.022 - 0.003 * k, verts=6)
            b.cone(horn, tip, tip + (tip - wrist).normalized() * 0.07, 0.022, verts=6)  # tip claws
            tips.append(tip)
        trail = root + Vector((-0.62, s * 0.08, 0.02))  # the membrane's back edge meets the body
        verts = [root, wrist] + tips + [trail]
        faces = [[0, 1, 2]] + [[1, 2 + k, 3 + k] for k in range(3)] + [[0, 1, 5], [0, 5, 6]]
        # Scalloped trailing edge: the membrane sags a little between finger tips.
        sag = []
        for k in range(3):
            mid = (tips[k] + tips[k + 1]) / 2
            sag.append(mid.lerp(wrist, 0.18))
        verts += sag
        faces = [[0, 1, 2], [1, 2, 7], [1, 7, 3], [1, 3, 8], [1, 8, 4], [1, 4, 9], [1, 9, 5], [0, 1, 5], [0, 5, 6]]
        raw_mesh(wing_web, verts, faces)


# --- Poses ---------------------------------------------------------------------------------

STAND_FEET = {
    (1, "front"): (0.33, 0.37, 0.0), (-1, "front"): (0.33, -0.37, 0.0),
    (1, "back"): (-0.22, 0.36, 0.0), (-1, "back"): (-0.22, -0.36, 0.0),
}


def pose(pts, feet, mouth=0.0, glow=1.0, beat=None):
    with b.rebuild("all"):
        build_body(pts, feet, mouth, glow)
        if UPGRADED:
            build_wings(pts, 0.55 if beat is None else beat, fold=0.0)


def stand_pose():
    pts = spine_points(lambda i: 0.0, tail_lift=0.0)
    if UPGRADED:  # the portrait: up off the ground, wings raised
        pts = spine_points(lambda i: 0.0, lift=0.12, tail_lift=-0.05)
    pose(pts, STAND_FEET)


def walk_pose(t):
    """The gait: front-left and back-right step together, then the other pair. The spine bends
    away from the stepping front foot, the wave running down into a whipping tail."""
    a = t * math.tau
    sway = lambda i: 0.09 * math.sin(a - i * 0.55) * (0.4 + 0.12 * i)  # noqa: E731
    pts = spine_points(sway)
    feet = {}
    stride = 0.25
    for (s, end), base in STAND_FEET.items():
        phase = a + (0.0 if (s == 1) == (end == "front") else math.pi)
        x = base[0] + stride * math.cos(phase)                 # forward while swinging
        z = 0.09 * max(0.0, math.sin(phase))                   # lifted during the swing
        feet[(s, end)] = (x, base[1], z)
    pose(pts, feet)


def fly_pose(t):
    """Flight: the wings beat (down fast, up slower), the body rises on each downstroke, legs
    tucked back under the belly and the tail streaming and swaying."""
    a = t * math.tau
    beat = math.cos(a) ** 3 * 0.8 + 0.1 * math.cos(a)  # snaps down, glides up
    rise = 0.12 + 0.05 * math.sin(a + 1.0)
    sway = lambda i: 0.05 * math.sin(a * 1.0 - i * 0.5) * (0.3 + 0.1 * i)  # noqa: E731
    pts = spine_points(sway, lift=rise, tail_lift=-0.05 + 0.04 * math.sin(a - 1.5))
    feet = {}
    for (s, end), base in STAND_FEET.items():
        p = pts[3 if end == "front" else 5][0]
        feet[(s, end)] = (p.x - 0.18, p.y + s * 0.3, p.z - 0.2)
    with b.rebuild("all"):
        build_body(pts, feet)
        build_wings(pts, beat)


def attack_pose(t):
    """Rear back with the throat flaring, lunge and spit at t = 0.5, settle."""
    rear, mouth, glow, lunge = P.keyframes([
        (0.0, 0.0, 0.0, 1.0, 0.0),
        (0.35, 1.0, 0.3, 2.0, -0.1),   # reared, throat blazing
        (0.5, 0.15, 1.0, 2.4, 0.22),   # lunge: the gob leaves
        (0.7, 0.05, 0.6, 1.4, 0.12),
        (1.0, 0.0, 0.0, 1.0, 0.0),
    ], t)
    lift = 0.12 if UPGRADED else 0.0
    pts = spine_points(lambda i: 0.0, lift=lift, rear=rear)
    pts = [(p + Vector((lunge * max(0.0, (p.x + 0.3) / 1.2), 0, 0)), w, h) for p, w, h in pts]
    feet = STAND_FEET
    if UPGRADED:
        feet = {k: (pts[3 if k[1] == "front" else 5][0].x - 0.18, pts[3 if k[1] == "front" else 5][0].y + k[0] * 0.3,
                    pts[3 if k[1] == "front" else 5][0].z - 0.2) for k in STAND_FEET}
    with b.rebuild("all"):
        build_body(pts, feet, mouth, glow)
        if UPGRADED:  # a strong back-beat to hang in the air for the shot
            build_wings(pts, 0.7 - 1.0 * rear * 0.5 + 0.3 * math.sin(t * math.tau))


def death_pose(t, facing=0):
    """It rears and coughs up the last of its fire, comes down on its chin, and heels over on its side,
    the embers along its back going out. (Winged, it drops out of the sky and lies under its wings.)"""
    rear, sink, roll, mouth, glow, wave = P.keyframes([
        (0.00, 0.0, 0.00, 0.00, 0.0, 1.0, 0.0), (0.14, 0.9, 0.00, 0.06, 1.0, 1.7, 0.5), (0.26, 1.05, 0.0, 0.10, 1.0, 1.9, 1.0), (0.40, 0.1, 0.10, 0.15, 0.7, 1.1, -0.6),
        (0.52, -0.25, 0.20, 0.45, 0.5, 0.8, 0.8), (0.66, 0.0, 0.14, 1.75, 0.35, 0.5, -0.8), (0.76, 0.0, 0.14, 1.42, 0.5, 0.35, 0.4), (0.88, 0.0, 0.14, 1.62, 0.4, 0.15, 0.1), (1.00, 0.0, 0.14, 1.60, 0.4, 0.05, 0.1)], t)
    pts = spine_points(lambda i: 0.1 * wave * math.sin(i * 0.7), rear=rear, lift=-sink, tail_lift=0.12 * abs(wave) * (t < 0.6))
    limp = min(roll / 1.5, 1.0)
    feet = {k: Vector(v).lerp(Vector((v[0] + (0.12 if k[1] == "front" else -0.12), v[1] * 0.8, -0.1)), limp) for k, v in STAND_FEET.items()}
    if UPGRADED:
        pts = spine_points(lambda i: 0.12 * wave * math.sin(i * 0.7), rear=0.4 * rear, lift=-0.12 * min(t / 0.5, 1), tail_lift=0.0)
        beat = P.keyframes([(0.0, 0.5), (0.15, 1.1), (0.5, 1.25), (0.62, -0.5), (0.72, 0.05), (0.85, -0.3), (1.0, -0.28)], t)[0]
        flat = {k: (v[0], v[1] * (1 + 0.35 * min(t / 0.6, 1)), 0.0) for k, v in STAND_FEET.items()}
        pose(pts, flat, mouth, glow, beat)
        P.upright(b)
    else:
        pose(pts, feet, mouth, glow)
        P.roll_over(b, facing, roll, 0.24)


death_pose.per_facing = True


stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, fly_pose if UPGRADED else walk_pose)
P.render_anim(b, NAME + "_attack", 6, attack_pose)
P.render_anim(b, NAME + "_death", 10, death_pose)
print("DONE")
