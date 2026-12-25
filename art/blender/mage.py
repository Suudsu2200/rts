"""Mage: an old wizard who never touches the ground, and to whom power comes when it's called. Layered
indigo robes that trail away into points and never hang still, a mantle and split cape in the team
colour, a tall crooked hat, a beard to the waist and eyes alight under the brim. His staff ends in a
silver crescent with a great violet crystal floating in it; an open book of glowing pages hangs in the
air at his left hand and turns to whatever he needs.

He floats: the robe ends above the ground (the game draws his shadow and a faint glow under him and
bobs him gently), so he glides where the others walk. How he moves and what the air does round him as
he casts is in unit_feel.gd and mage_fx.gd.

Renders the standing sprite plus five animations:
  mage_walk    8 frames: the glide. He leans into it and everything he wears streams back.
  mage_attack  10 frames: the staff is drawn back low as the crystal fills (1, 2), held there, brimming
               (3), thrust out (4: the orb leaves), and he's carried back by it and settles (5 to 9).
  mage_cast    10 frames: Starfall. Both hands raise the staff high, the crystal blazes, then he
               sweeps it down toward the target as the stars fall.
  mage_death   10 frames.
  mage_kneel   24 frames, 256 px, 6 to a row, from the front only: he comes down out of the air, onto his knees, and leans
               on his staff, at the Argent Vigil (paragon.gd)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/mage.py
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
m = P.Mats()
# Blender colours are linear: these read as deep indigo, silver and a bright violet.
robe_mat = C.material("robe", (0.03, 0.018, 0.10), metal=0.0, rough=0.8)
robe_dark = C.material("robe_dark", (0.018, 0.01, 0.06), metal=0.0, rough=0.85)
silver = C.material("silver", (0.72, 0.75, 0.85), metal=1.0, rough=0.3)
beard = C.material("beard", (0.78, 0.78, 0.8), metal=0.0, rough=0.7)
gnarl = C.material("gnarl", (0.09, 0.05, 0.03), metal=0.0, rough=0.8)
rune = C.material("rune", (0.2, 0.45, 1.0), rough=0.3, emit=1.1)
arcane = C.material("arcane", (0.28, 0.06, 1.0), rough=0.15, emit=1.1)
page = C.material("page", (0.75, 0.68, 0.5), rough=0.7, emit=0.25)
cover = C.material("cover", (0.10, 0.02, 0.03), rough=0.6)
lining = C.material("lining", (0.12, 0.05, 0.3), rough=0.8)
face_dark = C.material("face_dark", (0.05, 0.03, 0.03), rough=1.0)
core = C.material("core", (0.7, 0.6, 1.0), rough=0.1, emit=1.4)

b = C.Builder("mage")
body = b.pivot("body", (0.0, 0.0, 0.0))
robe = b.pivot("robe", (0.0, 0.0, 1.0), parent=body)   # the skirt swings from the waist
book_at = b.pivot("book", (0.0, 0.0, 0.0), parent=body)
hat = b.pivot("hat", (0.0, 0.0, 1.62), parent=body)

DOWN = [0.0]  # how much lower he's come than that (kneel_pose): his robes lie out along the ground
HEM_Z = 0.2  # the robe ends about this far above the ground: he floats


def strand(mat, pts, radii, tip=True):
    """A lock, pleat or tail of cloth through pts, tapering through radii."""
    for i in range(len(pts) - 1):
        last = tip and i == len(pts) - 2
        b.cone(mat, pts[i], pts[i + 1], radii[i], verts=8, radius2=0.004 if last else radii[i + 1], smooth=True)
        if not last:
            b.blob(mat, pts[i + 1], (radii[i + 1],) * 3)


def cloth(phase=0.0, wind=0.0, flare=0.0):
    """Everything on him that moves: the skirts, the cape and the beard. wind streams it all back;
    flare throws the hem out all round him; phase runs the ripples along it."""
    w = phase * math.tau
    with b.rebuild("skirt"), b.under(robe):
        n = 18
        for k in range(n):
            a = (k + 0.5) / n * math.tau
            c, s = math.cos(a), math.sin(a)
            long = 0.86 + (0.13 if k % 3 == 0 else 0.0) + 0.05 * (k % 2)
            pts = []
            for j in range(6):
                f = j / 5
                r = 0.15 + (0.15 + 0.14 * flare) * f ** 1.2 + (0.02 if k % 2 else -0.012) * f
                back = -0.3 * wind * f ** 1.6
                rip = 0.05 * math.sin(f * 4.5 - w + a * 2) * f * (0.45 + wind)
                pts.append(Vector((c * (r + rip) + back, s * (r + rip), 1.04 - long * f + 0.2 * flare * f * f + 0.10 * wind * f * f)))
            pts = [P.grounded(q, DOWN[0]) for q in pts]
            strand(robe_mat if k % 2 else robe_dark, pts, [0.05, 0.058, 0.066, 0.072, 0.066, 0.02])
            hem = pts[4]                                              # a silver hem, a rune over every third pleat
            b.blob(silver, hem + Vector((c * 0.035, s * 0.035, 0.0)), (0.045, 0.045, 0.018))
            if k % 3 == 1:
                b.blob(rune, pts[3].lerp(pts[4], 0.35) + Vector((c * 0.065, s * 0.065, 0.0)), (0.022, 0.022, 0.036))
        for s in (-1, 1):                                             # the robe parts in front over a paler lining
            strand(silver, [Vector((0.17, 0.035 * s, 1.0)), Vector((0.25 + 0.08 * flare, 0.075 * s, 0.68)), Vector((0.33 + 0.12 * flare - 0.2 * wind, 0.12 * s, 0.34 + 0.1 * flare + max(DOWN[0] - 0.3, 0)))], [0.016, 0.017, 0.018], tip=False)
        strand(lining, [Vector((0.15, 0, 1.0)), Vector((0.225 + 0.08 * flare, 0, 0.66)), Vector((0.29 + 0.12 * flare - 0.22 * wind, 0, 0.26 + 0.1 * flare + max(DOWN[0] - 0.22, 0)))], [0.05, 0.075, 0.09], tip=False)
    with b.rebuild("cape"), b.under(body):
        for k in range(9):                                            # a cape in the team colour, split into tails
            y = (k - 4) / 4
            pts = []
            for j in range(6):
                f = j / 5
                rip = math.sin(f * 5.5 - w + y * 1.6) * (0.025 + 0.1 * wind) * f
                pts.append(Vector((-0.13 - 0.05 * (1 - y * y) - 0.16 * f - 0.42 * wind * f ** 1.4 - 0.16 * flare * f - rip,
                                   y * (0.19 + 0.13 * f + 0.06 * flare * f), 1.38 - (0.88 + 0.1 * (k % 2)) * f * (1 - 0.28 * wind) + 0.12 * flare * f * f)))
            pts = [P.grounded(q, DOWN[0]) for q in pts]
            strand(m.team, pts, [0.04, 0.043, 0.046, 0.046, 0.042])
        for k in range(5):                                            # his beard
            y = (k - 2) * 0.03
            sway = 0.03 * math.sin(w - 1.0 + k) * (0.4 + wind)
            strand(beard, [Vector((0.1, y, 1.45)), Vector((0.165 - 0.04 * wind, y * 1.3 + sway * 0.4, 1.27)), Vector((0.19 - 0.1 * wind, y * 1.0 + sway, 1.1)),
                           Vector((0.2 - 0.18 * wind, y * 0.4 + sway * 1.4, 0.93 - 0.05 * (k == 2)))], [0.045, 0.043, 0.032, 0.012])
    with b.rebuild("hat"), b.under(hat):                              # its crown bends more the faster he goes
        pts = [Vector((0, 0, 1.64)), Vector((-0.02, 0, 1.82)), Vector((-0.06 - 0.04 * wind, 0, 1.99)), Vector((-0.15 - 0.08 * wind, 0.01, 2.1 - 0.02 * wind)),
               Vector((-0.28 - 0.08 * wind, 0.02 * math.sin(w), 2.1 - 0.03 * wind)), Vector((-0.38 - 0.08 * wind, 0.05 * math.sin(w - 0.6), 2.02))]
        b.cone(robe_mat, (0.0, 0.0, 1.615), (0.0, 0.0, 1.675), 0.285, verts=32, radius2=0.17, smooth=True)
        b.ring(silver, (0.0, 0.0, 1.618), 0.283, 0.014, axis="Z")
        strand(robe_mat, pts, [0.15, 0.118, 0.088, 0.062, 0.036])
        b.cone(m.team, (0, 0, 1.67), (-0.008, 0, 1.745), 0.153, verts=24, radius2=0.137)
        b.blob(silver, (0.15, 0.0, 1.712), (0.018, 0.045, 0.045))
        b.blob(rune, (0.163, 0.0, 1.712), (0.014, 0.024, 0.024))
        b.blob(silver, pts[-1], (0.022,) * 3)
        for x, y, z in ((0.08, 0.08, 1.83), (0.09, -0.05, 1.89), (-0.06, 0.12, 1.8), (-0.06, -0.12, 1.86)):
            b.blob(silver, (x, y, z), (0.013,) * 3)                   # stars stitched on it


with b.under(body):
    b.blob(robe_mat, (0.0, 0.0, 1.2), (0.15, 0.18, 0.23))
    b.ring(silver, (0.0, 0.0, 1.0), 0.165, 0.022, axis="Z")
    b.blob(silver, (0.175, 0.0, 1.0), (0.02, 0.045, 0.04))
    # The mantle: shoulders squared in the team colour, edged in silver, clasped with a rune.
    b.blob(m.team, (-0.02, 0.0, 1.365), (0.165, 0.245, 0.085))
    for s in (-1, 1):
        b.cone(m.team, (-0.01, 0.13 * s, 1.41), (-0.01, 0.31 * s, 1.36), 0.09, verts=12, radius2=0.035, smooth=True)
        b.rod(silver, (0.1, 0.11 * s, 1.345), (-0.0, 0.3 * s, 1.31), 0.014, verts=6)
    b.blob(silver, (0.15, 0.0, 1.36), (0.024, 0.036, 0.036))
    b.blob(rune, (0.168, 0.0, 1.36), (0.014, 0.022, 0.022))
    # His face: deep in the shadow of the brim, the eyes alight.
    b.blob(m.skin, (0.03, 0.0, 1.53), (0.088, 0.085, 0.1))
    b.blob(face_dark, (0.055, 0.0, 1.565), (0.07, 0.078, 0.035))
    b.cone(m.skin, (0.1, 0.0, 1.55), (0.15, 0.0, 1.5), 0.02, verts=8, radius2=0.02, smooth=True)
    for s in (-1, 1):
        b.blob(rune, (0.118, 0.036 * s, 1.56), (0.014, 0.018, 0.013))
        b.cone(beard, (0.115, 0.012 * s, 1.585), (0.09, 0.105 * s, 1.61), 0.02, verts=6)                 # brows
        b.cone(beard, (0.13, 0.008 * s, 1.482), (0.13, 0.125 * s, 1.40), 0.024, verts=6)                 # moustache
    b.blob(beard, (0.085, 0.0, 1.455), (0.07, 0.08, 0.06))
    b.blob(beard, (-0.04, 0.0, 1.49), (0.08, 0.105, 0.1))

# --- Staff, book and arms: rebuilt for every pose -------------------------------------------

STAFF_HAND = Vector((0.3, -0.29, 1.12))
STAFF_UP = Vector((0.1, 0.0, 1.86)).normalized()
R_SHOULDER = Vector((0.0, -0.21, 1.34))
L_SHOULDER = Vector((0.0, 0.21, 1.34))
REST_HAND = Vector((0.2, 0.33, 1.08))
BOOK = Vector((0.4, 0.4, 1.2))


def staff(hand, up, glow=1.0, spin=0.0):
    """The staff held at `hand` pointing `up`: a gnarled, twisting shaft, a silver crescent, the
    crystal floating in its horns (larger and brighter with glow), shards of it circling."""
    up = Vector(up).normalized()
    side = up.cross(Vector((0, 1, 0)))
    if side.length < 1e-3:
        side = Vector((1, 0, 0))
    side.normalize()
    width = side.cross(up)
    foot, top = hand - up * 0.95, hand + up * 0.72
    pts = [foot.lerp(top, k / 8) + (side * math.sin(k * 1.7) + width * math.cos(k * 2.1)) * 0.013 for k in range(9)]
    strand(gnarl, pts, [0.018, 0.022, 0.025, 0.027, 0.026, 0.028, 0.03, 0.034, 0.036], tip=False)
    b.cone(silver, foot, foot + up * 0.09, 0.012, verts=8, radius2=0.03)
    b.cone(silver, top - up * 0.03, top + up * 0.02, 0.04, verts=10, radius2=0.045)
    gem = top + up * 0.19
    for s in (-1, 1):                                    # the crescent's horns, closing over the crystal
        arc = [gem + (-up * math.cos(q) + width * s * math.sin(q)) * 0.165 for q in (k / 6 * 2.45 for k in range(7))]
        strand(silver, arc, [0.027, 0.027, 0.025, 0.021, 0.016, 0.01])
    g = 1.12 * glow
    b.cone(arcane, gem - up * 0.02 * g, gem + up * 0.135 * g, 0.068 * g, verts=6)
    b.cone(arcane, gem - up * 0.02 * g, gem - up * 0.105 * g, 0.068 * g, verts=6)
    b.blob(core, gem + side * 0.03 * g, (0.032 * g, 0.032 * g, 0.052 * g))
    for k in range(3):
        a = spin * math.tau + k * math.tau / 3
        at = gem + (side * math.cos(a) + width * math.sin(a)) * (0.2 + 0.05 * (glow - 1.0)) + up * 0.05 * math.sin(2 * a)
        b.cone(rune, at - up * 0.03, at + up * 0.035, 0.018, verts=5)
    return gem


def book(at, look=(0.0, 0.0, 0.0), flutter=0.0):
    """The open book, hanging in the air tipped toward him, a page or two in the middle of turning."""
    with b.under(book_at):
        c = Vector(at)
        tilt = Vector((0.55, 0.0, 0.83))                  # up the page, away from him
        n = Vector((-0.83, 0.0, 0.55))                    # off the page, at his face
        for s in (-1, 1):
            out = Vector((0, s, 0)) * 0.93 + n * 0.36
            q = [c - tilt * 0.095, c + tilt * 0.095, c + tilt * 0.095 + out * 0.17, c - tilt * 0.095 + out * 0.17]
            for i, j in ((0, 1), (1, 2), (2, 3), (3, 0)):
                b.rod(cover, q[i] - n * 0.02, q[j] - n * 0.02, 0.014, verts=6)
            for k in range(5):                             # the lines of light on its pages
                f = (k + 0.5) / 5
                b.rod(page, c - tilt * 0.08 + tilt * 0.16 * f + out * 0.01, c - tilt * 0.08 + tilt * 0.16 * f + out * 0.155, 0.021, verts=6)
            for k in range(2):
                f = 0.3 + 0.4 * k
                b.rod(rune, c - tilt * 0.08 + tilt * 0.16 * f + out * 0.04 + n * 0.022, c - tilt * 0.08 + tilt * 0.16 * f + out * 0.13 + n * 0.022, 0.007, verts=5)
        if flutter:
            out = (Vector((0, math.cos(flutter * math.pi), 0)) + n * math.sin(flutter * math.pi)).normalized()
            for k in range(4):
                b.rod(page, c - tilt * 0.07 + tilt * 0.047 * k, c - tilt * 0.07 + tilt * 0.047 * k + out * 0.15, 0.012, verts=5)


def arm(shoulder, hand, pole, wisp=0.0):
    elbow = P.ik(shoulder, hand, 0.27, 0.28, pole)
    b.cone(robe_mat, shoulder, elbow, 0.07, verts=12, radius2=0.066, smooth=True)
    b.blob(robe_mat, elbow, (0.068,) * 3)
    d = (hand - elbow).normalized()
    cuff = hand - d * 0.035
    b.cone(robe_mat, elbow, cuff, 0.066, verts=16, radius2=0.105, smooth=True)              # a wide bell sleeve
    b.cone(silver, cuff - d * 0.025, cuff, 0.105, verts=16, radius2=0.109)
    strand(robe_dark, [cuff - d * 0.04, cuff - d * 0.08 + Vector((0, 0, -0.13)), cuff - d * 0.16 + Vector((0, 0, -0.25))], [0.07, 0.05])
    b.blob(m.skin, hand, (0.042,) * 3)
    if wisp > 0.0:
        b.blob(arcane, hand + Vector((0.05, 0.0, 0.05)), (wisp,) * 3)


def pose_arms(staff_hand, staff_up, free_hand, glow=1.0, spin=0.0, wisp=0.0, both=False, tome=BOOK, flutter=0.0):
    with b.rebuild("arms"):
        with b.under(body):
            staff(Vector(staff_hand), staff_up, glow, spin)
            arm(R_SHOULDER, Vector(staff_hand), (-0.3, -1.0, -0.6))
            arm(L_SHOULDER, Vector(free_hand), (-0.3, 1.0, -0.6) if both else (-0.2, 1.0, -0.5), 0.0 if both else wisp)
        book(tome, flutter=flutter)


def loose_staff(grip, up, right, left, glow, spin, tome):
    """The staff let go, both hands empty, the book falling."""
    with b.rebuild("arms"):
        with b.under(b.ground):
            staff(grip, up, glow, spin)
        with b.under(body):
            arm(R_SHOULDER, right, (-0.3, -1.0, -0.6))
            arm(L_SHOULDER, left, (0.1, 1.0, -0.5))
        if tome is not None:
            book(tome, flutter=0.4)


def stand_pose():
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)
    robe.rotation_euler = (0, 0, 0)
    hat.location = (0.0, 0.0, 1.62)
    hat.rotation_euler = (0, 0, 0)


def bob(t):
    return Vector((0, 0, 0.03 * math.sin(t * math.tau)))


def glide_pose(t):
    """Gliding: he leans on the air, and all of it streams out behind him."""
    a = t * math.tau
    stand_pose()
    body.location = (0, 0, 0.03 * math.sin(a))
    body.rotation_euler = (0.03 * math.sin(a), 0.17, 0)
    hat.rotation_euler = (0, -0.08 - 0.04 * math.sin(a + 1.2), 0)
    cloth(t, wind=0.75)
    pose_arms(STAFF_HAND + Vector((0.08, -0.02, 0.0)), (0.62, 0.0, 1.7), REST_HAND + Vector((-0.12, 0.04, 0.02 * math.sin(a))),
              spin=t, tome=BOOK + Vector((-0.1, 0.02, 0.0)) + bob(t + 0.4), flutter=0.25 + 0.5 * t)


def attack_pose(t):
    """Frame by frame (unit_feel.gd plays them by feel): gather, brim over, let go, drift back."""
    push, low, glow, lean, wind, flare, out = P.keyframes([
        (0.0, 0.00, 0.0, 1.00, 0.00, 0.00, 0.0, 0.0),
        (0.1, -0.45, 0.4, 1.25, -0.08, -0.05, 0.1, 0.3),
        (0.2, -0.90, 0.9, 1.55, -0.17, -0.12, 0.25, 0.7),
        (0.3, -1.00, 1.0, 1.85, -0.21, -0.15, 0.4, 1.0),      # brimming
        (0.4, 1.00, 0.0, 2.10, 0.30, 0.55, 0.1, -0.6),        # let go
        (0.5, 0.90, 0.0, 1.25, 0.20, 0.10, 0.75, -0.5),       # the push of it catches up with his robes
        (0.6, 0.60, 0.0, 0.85, 0.02, -0.45, 0.55, -0.2),
        (0.7, 0.35, 0.0, 0.80, -0.06, -0.35, 0.3, 0.0),
        (0.8, 0.15, 0.0, 0.88, -0.04, -0.15, 0.12, 0.0),
        (0.9, 0.05, 0.0, 0.95, -0.01, -0.05, 0.04, 0.0),
        (1.0, 0.00, 0.0, 1.00, 0.00, 0.00, 0.0, 0.0),
    ], t)
    stand_pose()
    body.location = (-0.12 * max(push, 0.0), 0, 0)
    body.rotation_euler = (0, lean, 0)
    hat.rotation_euler = (0, -0.35 * lean, 0)
    fwd, back = max(push, 0.0), max(-push, 0.0)
    cloth(t * 1.6, wind=max(wind, 0.0), flare=flare)
    robe.rotation_euler = (0, 0.35 * min(wind, 0.0) - 0.4 * lean, 0)
    hand = STAFF_HAND + Vector((0.17 * fwd - 0.2 * back, 0.1 * fwd - 0.08 * back, 0.02 * fwd + 0.02 * back))
    up = STAFF_UP + Vector((0.85 * fwd - 0.5 * back, 0.0, -0.2 * fwd))
    # His free hand draws the power in toward the crystal, then is flung wide.
    free = REST_HAND + Vector((0.2, -0.24, 0.28)) * max(out, 0.0) + Vector((-0.28, 0.2, 0.12)) * max(-out, 0.0)
    pose_arms(hand, up, free, glow=glow, spin=t * 2, wisp=0.05 * max(out, 0.0), tome=BOOK + Vector((0.02, 0.1, 0.12)) * max(out, 0) + Vector((0.0, 0.08, 0.05)) * max(-out, 0), flutter=(t * 3.0) % 1.0)


def cast_pose(t):
    """Starfall: raise the staff high in both hands as the crystal blazes, then sweep it down."""
    stand_pose()
    lift, glow, lean, flare, wind = P.keyframes([
        (0.0, 0.0, 1.0, 0.0, 0.0, 0.0),
        (0.3, 1.0, 1.9, -0.14, 0.6, 0.0),
        (0.6, 1.08, 2.4, -0.18, 1.0, 0.0),    # held high, blazing, everything on him blown outward
        (0.8, -0.2, 1.8, 0.2, 0.2, 0.5),      # swept down toward the target
        (1.0, 0.0, 1.0, 0.0, 0.0, 0.0),
    ], t)
    up_ = min(max(lift, 0.0), 1.0)
    body.location = (-0.8 * max(-lift, 0.0), 0, 0.05 * up_)
    body.rotation_euler = (0, lean, 0)
    hat.rotation_euler = (0, 0.05 * lift, 0)
    cloth(t * 2, wind=wind, flare=flare)
    hand = STAFF_HAND.lerp(Vector((0.16, -0.1, 1.47)), up_)
    if lift < 0:
        hand = STAFF_HAND + Vector((-lift, 0.0, 0.0))
    up = Vector((0.1, 0.0, 1.86)).lerp(Vector((0.1, 0.0, 1.9)), up_)
    if lift < 0:
        up = Vector((0.1 + 4.0 * -lift, 0.0, 1.86 - 4.0 * -lift))
    free = hand + Vector((0.0, 0.14, -0.14)) if lift > 0.15 else REST_HAND + Vector((0.1, 0, 0.1))
    pose_arms(hand, up, free, glow=glow, spin=t * 2, both=lift > 0.15, tome=BOOK + Vector((0.05, 0.1, 0.2)) * up_, flutter=(t * 4) % 1.0)


def lowered(k, bow, phase=0.15, wind=0.08, glow=1.0, spin=0.0):
    """k: 0 in the air, 1 down on his knees; bow: bent over his staff, both hands on it."""
    stand_pose()
    DOWN[0] = 0.46 * k
    body.location = (0, 0, -DOWN[0])
    body.rotation_euler = (0, 0.22 * bow, 0)
    hat.rotation_euler = (0, 0.12 * bow, 0)
    cloth(phase, wind=wind)
    hand = STAFF_HAND.lerp(Vector((0.36, -0.05, 0.99 + DOWN[0])), k)
    tip = 0.22 * bow
    pose_arms(hand, STAFF_UP.lerp(Vector((-math.sin(tip), 0.0, math.cos(tip))), k), REST_HAND.lerp(hand + Vector((0.0, 0.07, -0.13)), k), glow=glow, spin=spin, both=k > 0.5, tome=BOOK + Vector((-0.02, 0.1, 0.06)) * k, flutter=0.35)
    DOWN[0] = 0.0


def kneel_pose(t):
    k, bow = P.keyframes([(0.0, 0.0, 0.0), (0.12, 0.0, 0.0), (0.7, 1.0, 0.4), (1.0, 1.0, 1.0)], t)
    lowered(k * k * (3 - 2 * k), bow, 0.15 + 0.6 * t, 0.08, 1.0, t)


def death_pose(t, facing=0):
    """His magic takes him with it. The crystal flares, he's drawn up thin and round and round into a point of
    light, and that goes out. His hat hadn't been told: it hangs there a moment. Then it comes down, and the
    book, and the staff."""
    P.whole(b)
    stand_pose()
    book_at.location, book_at.rotation_euler = (0, 0, 0), (0, 0, 0)
    up, flare, glow, wide, tall, turn = P.keyframes([
        (0.00, 0.00, 0.0, 1.0, 1.0, 1.0, 0.0), (0.09, 0.10, 0.9, 2.2, 1.0, 1.0, 0.0), (0.17, 0.12, 0.7, 2.6, 0.72, 1.12, 0.9), (0.25, 0.12, 0.3, 2.4, 0.42, 1.22, 2.2),
        (0.34, 0.12, 0.0, 1.8, 0.16, 1.0, 4.0), (0.42, 0.12, 0.0, 1.3, 0.05, 0.3, 6.0), (1.00, 0.12, 0.0, 0.35, 0.05, 0.3, 6.0)], t)
    body.location = (0, 0, up)
    cloth(t * 2, flare=flare)
    f = min(max((t - 0.42) / 0.34, 0.0), 1.0)                 # the hat
    lift, lean = P.keyframes([(0.0, 0.0, 0.0), (0.09, 0.05, -0.1), (0.25, 0.22, 0.1), (0.42, 0.26, -0.12), (0.52, 0.22, 0.2), (0.76, 0.0, -0.32), (0.84, 0.0, 0.2), (0.92, 0.0, -0.08), (1.0, 0.0, 0.0)], t)
    hat.location = (0.05 * f, 0.0, (1.62 + lift) * (1 - f * f) + (0.05 - up) * f * f + 0.12 * abs(lean) * (f >= 1.0))
    hat.rotation_euler = (0.6 * lean, lean, 0.0)
    g = min(max((t - 0.3) / 0.3, 0.0), 1.0)                   # and the book, which lands on its back, open
    tome = BOOK.lerp(Vector((0.42, 0.62, 0.06 - up)), g * g)
    book_at.location, book_at.rotation_euler = tome, (0.0, 0.985 * g, 0.5 * g)
    pull = min(t / 0.25, 1.0)
    loose_staff(*P.let_go(t, facing, STAFF_HAND, STAFF_UP, 0.95, 0.95, when=0.3, down=0.36, stands=1.4, out=0.55, along=0.05, thick=0.05),
                STAFF_HAND.lerp(Vector((0.3, -0.12, 1.55)), pull), REST_HAND.lerp(Vector((0.3, 0.14, 1.5)), pull), glow, t * 3, Vector((0, 0, 0)))
    if 0.2 < t < 0.6:                                         # the point he goes into
        k = P.keyframes([(0.2, 0.2), (0.34, 0.8), (0.42, 1.25), (0.5, 0.7), (0.6, 0.0)], t)[0]
        at = Vector((0.0, 0.0, 1.3))
        with b.rebuild("star"), b.under(b.ground):
            b.blob(core, at, (0.13 * k,) * 3)
            for j in range(14):
                q, h = j * 2.39996, 1 - 2 * (j + 0.5) / 14
                r = math.sqrt(1 - h * h)
                d = Vector((r * math.cos(q), r * math.sin(q), h))
                b.cone(arcane if j % 2 else core, at + d * 0.06 * k, at + d * (0.62 if j % 3 == 0 else 0.36) * k, 0.05 * k, verts=6)
    else:
        with b.rebuild("star"):
            pass
    if t >= 0.42:
        P.warp(b, (0, 0, -50), 0.001, 0.001, 0.0, keep=(hat, book_at))
    elif t > 0.1:
        P.warp(b, (0, 0, 1.3), wide, tall, turn, keep=(hat, book_at))


death_pose.per_facing = True


stand_pose()
cloth(0.15, wind=0.08)
pose_arms(STAFF_HAND, STAFF_UP, REST_HAND, flutter=0.35)
P.render(b, "mage")
if "--still" in sys.argv:  # just the standing sprite, for checking the model
    sys.exit(0)
P.render_anim(b, "mage_walk", 8, glide_pose)
P.render_anim(b, "mage_attack", 10, attack_pose)
P.render_anim(b, "mage_cast", 10, cast_pose)
P.render_anim(b, "mage_death", 12, death_pose)
if hasattr(C, "shoot_sheet"):
    P.whole(b)
    book_at.location, book_at.rotation_euler = (0, 0, 0), (0, 0, 0)
    with b.rebuild("star"):
        pass
    C.shoot_sheet(b, "mage_kneel", 24, kneel_pose, 256, 6, P.SPAN, P.LOOK, 4, os.path.join(P.ROOT, "assets", "units"))
print("DONE")
