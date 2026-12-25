"""Grove Tender: the oldest thing in the wood that still gets up in the morning. He's stooped under a cloak of
moss and leaves so long he's mostly cloak, with a mantle of broad leaves in the team colour, shelf fungus on
his back and a beard of lichen to his belt. His antlers are as wide as he is; a small bird has nested in
them, and he hasn't the heart to say anything. His staff has a seed the size of an apple growing in its crook.

Renders the standing sprite plus three animations:
  tender_walk    8 frames
  tender_attack  9 frames: the staff raised, the seed filling with light (1, 2), swung over (3), the seed gone from
                 it (4), and another one budding as it comes home (5 to 8)
  tender_death   11 frames

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/tender.py -- --frame 256
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import faedrel as F  # noqa: E402

NAME = "tender"
C.reset_scene()
m = F.Mats()
leafy = F.LeafTones()
robe = C.material("tender_robe", (0.025, 0.06, 0.02), rough=0.95)
robe_dark = C.material("tender_robe_dark", (0.012, 0.03, 0.01), rough=0.95)
lichen = C.material("lichen", (0.32, 0.36, 0.28), rough=0.95)
antler = C.material("antler", (0.42, 0.34, 0.22), rough=0.6)
staff_wood = C.material("staff_wood", (0.09, 0.055, 0.025), rough=0.8)
b = C.Builder("tender")
HIP_Z, KNEE_Z = 0.82, 0.45
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.5


def thigh(y):
    b.rod(robe_dark, (0.0, y, HIP_Z), (0.0, y, KNEE_Z), 0.07, verts=10)


def shin(y):
    b.rod(m.bark, (0.0, y, KNEE_Z), (0.0, y, 0.07), 0.05, verts=10)
    b.blob(m.bark, (0.05, y, 0.04), (0.12, 0.06, 0.04))           # root feet
    for k in (-1, 0, 1):
        b.cone(m.bark, (0.12, y + 0.03 * k, 0.03), (0.22, y + 0.06 * k, 0.0), 0.018, verts=4)


hips, knees = P.leg_rig(b, body, 0.1, HIP_Z, KNEE_Z, thigh, shin)

V = Vector
MOSS = [C.material("cloak_%d" % i, c, rough=0.95) for i, c in enumerate(((0.022, 0.055, 0.016), (0.045, 0.11, 0.025), (0.085, 0.18, 0.035), (0.15, 0.27, 0.05)))]
TEAM = [m.team, m.team, C.material("team_leaf_low", (0.72, 0.72, 0.72), rough=0.75, team=True)]
bark_face = C.material("tender_face", (0.3, 0.2, 0.11), rough=0.85)
bark_deep = C.material("tender_face_deep", (0.1, 0.06, 0.03), rough=0.95)
beard = C.material("tender_beard", (0.56, 0.6, 0.47), rough=0.95)
beard_low = C.material("tender_beard_low", (0.36, 0.41, 0.3), rough=0.95)
shelf = C.material("shelf_fungus", (0.72, 0.42, 0.16), rough=0.7)
shelf_edge = C.material("shelf_fungus_edge", (0.85, 0.72, 0.5), rough=0.7)
twig = C.material("nest", (0.24, 0.16, 0.08), rough=0.95)
bird = C.material("nest_bird", (0.75, 0.2, 0.08), rough=0.7)
bird_belly = C.material("nest_bird_belly", (0.85, 0.72, 0.5), rough=0.7)
rng = __import__("random").Random(11)

with b.under(body):
    # The cloak: a bell of moss, feathered all over with hanging leaves, darker underneath and frayed below.
    b.cone(MOSS[0], (-0.05, 0.0, 0.16), (0.0, 0.0, 1.3), 0.35, verts=24, radius2=0.16, smooth=True)
    for row, (z, r, n, long) in enumerate(((0.36, 0.345, 17, 0.3), (0.56, 0.315, 16, 0.3), (0.76, 0.28, 15, 0.29), (0.96, 0.245, 13, 0.28), (1.14, 0.215, 11, 0.26))):
        for k in range(n):
            a = (k + 0.5 * (row % 2) + rng.uniform(-0.2, 0.2)) / n * math.tau
            c, s = math.cos(a), math.sin(a)
            tone = MOSS[min(max(1 + (rng.random() > 0.45) + (rng.random() > 0.8), 0), 3)]
            F.blade(b, tone, (-0.05 + 0.04 * z + c * r, s * r, z + rng.uniform(-0.03, 0.03)), (c * 0.28, s * 0.28, -1.0), long * rng.uniform(0.85, 1.2), 0.07 * rng.uniform(0.85, 1.15), face=(c, s, 0.4), curl=0.16)
    for k in range(5):                                                     # what's flowering in it
        a = 0.5 + k * 1.31
        z = 0.42 + 0.14 * (k % 4)
        r = 0.36 - 0.1 * z
        c, s = math.cos(a), math.sin(a)
        b.blob(m.glow if k % 2 else m.amber, (-0.03 + c * r, s * r, z), (0.026, 0.026, 0.026))
    b.blob(MOSS[1], (-0.08, 0.0, 1.27), (0.21, 0.25, 0.19))                # his stoop
    for row, (z, r, n, long, tilt) in enumerate(((1.2, 0.27, 13, 0.27, -0.75), (1.31, 0.225, 11, 0.25, -0.4), (1.41, 0.14, 8, 0.22, 0.05))):   # the mantle
        for k in range(n):
            a = (k + 0.5 * (row % 2)) / n * math.tau + 0.1
            c, s = math.cos(a), math.sin(a)
            F.blade(b, TEAM[(k + row) % 3], (-0.07 + c * r * 0.72, s * r * 0.85, z), (c, s, tilt), long * rng.uniform(0.9, 1.15), 0.075, face=(c * 0.4, s * 0.4, 1.0), curl=0.18)
    for k, (y, z, r) in enumerate(((0.07, 1.0, 0.115), (-0.09, 0.86, 0.095), (0.03, 0.7, 0.08))):   # shelf fungus up his back
        x = -0.27 - 0.03 * (1.0 - z)
        b.blob(shelf, (x, y, z), (r, r * 1.15, 0.03))
        b.blob(shelf_edge, (x - 0.004, y, z - 0.014), (r * 1.06, r * 1.2, 0.018))
    # His face: a mask of bark with a long nose, eyes like lamps a good way in.
    head = V((0.15, 0.0, 1.5))
    b.blob(MOSS[1], head + V((-0.09, 0, 0.03)), (0.15, 0.15, 0.15))
    b.blob(bark_face, head, (0.105, 0.11, 0.13))
    P.strand(b, bark_face, [head + V((0.08, 0, 0.05)), head + V((0.14, 0, -0.01)), head + V((0.155, 0, -0.06))], [0.03, 0.034, 0.03], tip=False)
    for s in (-1, 1):
        b.blob(bark_deep, head + V((0.082, 0.052 * s, 0.022)), (0.034, 0.034, 0.03))
        b.blob(m.glow, head + V((0.105, 0.053 * s, 0.02)), (0.018, 0.02, 0.018))
        P.strand(b, beard, [head + V((0.1, 0.015 * s, 0.065)), head + V((0.1, 0.075 * s, 0.075)), head + V((0.06, 0.135 * s, 0.035))], [0.022, 0.026])   # eyebrows
        P.strand(b, beard, [head + V((0.12, 0.012 * s, -0.075)), head + V((0.12, 0.08 * s, -0.12)), head + V((0.1, 0.12 * s, -0.24))], [0.026, 0.03])     # moustaches
    for k in range(9):
        y = (k - 4) / 4
        long = 0.62 - 0.26 * abs(y)
        P.strand(b, beard if k % 2 == 0 else beard_low, [head + V((0.07, 0.085 * y, -0.09)), head + V((0.13, 0.085 * y, -0.09 - long * 0.4)), head + V((0.12 + 0.015 * (k % 3), 0.06 * y, -0.09 - long * 0.75)), head + V((0.15, 0.05 * y + 0.02 * (-1) ** k, -0.09 - long))], [0.036, 0.04, 0.03])
    # Antlers, right out to either side, moss hanging off them.
    for s in (-1, 1):
        beam = [head + V((-0.05, 0.07 * s, 0.1)), head + V((-0.1, 0.2 * s, 0.2)), head + V((-0.12, 0.36 * s, 0.26)), head + V((-0.07, 0.48 * s, 0.38)), head + V((0.0, 0.52 * s, 0.53))]
        P.strand(b, antler, beam, [0.038, 0.034, 0.03, 0.025])
        for f, up, out in ((1, 0.2, 0.03), (2, 0.25, 0.07), (3, 0.16, 0.13)):
            P.strand(b, antler, [beam[f], beam[f] + V((0.05, out * 0.5 * s, up * 0.55)), beam[f] + V((0.04, out * s, up))], [0.024, 0.019])
        P.strand(b, antler, [beam[1], beam[1] + V((0.11, 0.04 * s, 0.03)), beam[1] + V((0.17, 0.05 * s, 0.1))], [0.022, 0.017])
        for f in (1.4, 2.5, 3.2):
            q = beam[int(f)].lerp(beam[int(f) + 1], f % 1)
            P.strand(b, beard_low, [q, q + V((-0.01, 0, -0.08)), q + V((0.0, 0.01, -0.17 + 0.03 * f))], [0.014, 0.017])
            F.blade(b, m.team if f > 3 else MOSS[3], q, (0.2, 0.5 * s, 0.7), 0.12, 0.034, face=(1, 0, 0.5))
    # The nest, and its owner.
    nest = head + V((-0.1, 0.235, 0.27))
    for k in range(12):
        a = k / 12 * math.tau
        b.rod(twig, nest + V((0.068 * math.cos(a), 0.068 * math.sin(a), 0.01 * (k % 3))), nest + V((0.068 * math.cos(a + 1.2), 0.068 * math.sin(a + 1.2), 0.015 * ((k + 1) % 3))), 0.014, verts=5)
    b.blob(twig, nest - V((0, 0, 0.02)), (0.065, 0.065, 0.03))
    b.blob(bird, nest + V((0, 0, 0.055)), (0.05, 0.04, 0.045))
    b.blob(bird_belly, nest + V((0.03, 0, 0.045)), (0.028, 0.03, 0.032))
    b.blob(bird, nest + V((0.03, 0, 0.105)), (0.032, 0.03, 0.03))
    b.cone(m.amber, nest + V((0.055, 0, 0.105)), nest + V((0.09, 0, 0.1)), 0.012, verts=5)
    P.strand(b, bird, [nest + V((-0.035, 0, 0.06)), nest + V((-0.11, 0, 0.09))], [0.022, 0.02])

L_SHOULDER, R_SHOULDER = Vector((0.0, 0.22, 1.32)), Vector((0.0, -0.22, 1.32))
ARM = 0.3


def staff(grip, direction, glow=1.0):
    """The staff through `grip` along `direction` (1.75 long): a living branch, crooked over at the top, with a
    seed ripening in the crook. glow: how ripe (0: it's just been thrown)."""
    d = Vector(direction).normalized()
    side = d.cross(Vector((0, 1, 0)))
    side = side.normalized() if side.length > 1e-4 else Vector((1, 0, 0))
    foot, top = grip - d * 1.15, grip + d * 0.5
    P.strand(b, staff_wood, [foot, grip - d * 0.7 + side * 0.025, grip - d * 0.2 - side * 0.02, grip + d * 0.2 + side * 0.02, top], [0.022, 0.03, 0.028, 0.03, 0.034], tip=False)
    crook = [top, top + d * 0.13 - side * 0.09, top + d * 0.27 - side * 0.05, top + d * 0.3 + side * 0.07, top + d * 0.2 + side * 0.13]
    P.strand(b, staff_wood, crook, [0.034, 0.03, 0.026, 0.021])
    for q, sg in ((crook[1], -1), (crook[2], -1), (top - d * 0.16, 1)):
        F.blade(b, MOSS[3], q, side * sg + d * 0.5, 0.13, 0.036, face=(0, 1, 0.3))
    P.strand(b, beard_low, [top - d * 0.02, top - d * 0.02 + V((0, 0.03, -0.1)), top - d * 0.02 + V((0, 0.04, -0.2))], [0.016, 0.02])
    seed = top + d * 0.13 + side * 0.03
    if glow > 0.05:
        r = 0.034 + 0.034 * min(glow, 2.0)
        b.blob(m.glow, seed, (r, r, r * 1.1))
        b.blob(m.glow_dim, seed - d * r * 0.7, (r * 0.75, r * 0.75, r * 0.45))
        for k in range(3):                                                  # its husk, opening
            a = k / 3 * math.tau
            out = side * math.cos(a) + d.cross(side) * math.sin(a)
            F.blade(b, MOSS[2], seed - d * r * 0.9, d * 0.8 + out * (0.45 + 0.4 * glow), r * 2.0, r * 0.55, face=out)


def arms(l_hand, r_hand, staff_dir, glow=1.0, dropped=None):
    with b.rebuild("arms"), b.under(body):
        for sg, sh, hand, pole in ((1, L_SHOULDER, l_hand, (0.0, 1.0, -0.6)), (-1, R_SHOULDER, r_hand, (-0.3, -1.0, -0.4))):
            hand = Vector(hand)
            elbow = P.ik(sh, hand, ARM, ARM, pole)
            P.strand(b, MOSS[0], [sh, elbow, elbow.lerp(hand, 0.5)], [0.07, 0.072, 0.06], tip=False)
            for k in range(7):                                              # a sleeve of hanging leaves
                f = k / 6
                q = sh.lerp(elbow, f * 1.6) if f < 0.62 else elbow.lerp(hand, (f - 0.62) * 1.3)
                F.blade(b, MOSS[1 + k % 3], q + V((0, 0.045 * sg, 0.02)), (0.1 * (k % 3 - 1), 0.25 * sg, -1.0), 0.22, 0.055, face=(0.3, sg, 0.3))
            P.strand(b, bark_face, [elbow.lerp(hand, 0.45), hand], [0.032, 0.03], tip=False)
            b.blob(bark_face, hand, (0.044, 0.042, 0.044))
            for j in (-1, 0, 1):
                P.strand(b, bark_deep, [hand + V((0.015, 0.02 * j, 0.015)), hand + V((0.06, 0.022 * j, -0.01))], [0.018, 0.012])
        if dropped is None:
            staff(Vector(r_hand), staff_dir, glow)
        else:                                                    # (where it is, which way it points)
            with b.under(b.ground):
                staff(*dropped, glow)


REST_L = Vector((0.2, 0.26, 0.95))
REST_R = Vector((0.3, -0.25, 1.12))
UPRIGHT = Vector((0.12, 0.0, 1.0))


def stand_pose():
    P.stand(body, hips, knees)
    body.rotation_euler = (0, 0.12, 0)
    arms(REST_L, REST_R, UPRIGHT)


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    body.rotation_euler = (0, 0.14, 0)
    sw = math.sin(t * math.tau)
    arms(REST_L + Vector((0.06 * sw, 0, 0)), REST_R + Vector((0.1 * sw, 0, 0.03 * abs(sw))),
         UPRIGHT + Vector((0.25 * sw, 0, 0)))


SOW = [   # staff hand, its tilt from upright, lean, how ripe the seed is, off hand
    (REST_R, 0.12, 0.12, 1.0, REST_L),
    (V((0.2, -0.28, 1.3)), -0.15, 0.03, 1.5, V((0.32, 0.2, 1.08))),
    (V((0.04, -0.3, 1.46)), -0.5, -0.07, 2.0, V((0.4, 0.14, 1.24))),        # right up and back, brimming
    (V((0.28, -0.24, 1.5)), 0.35, 0.16, 2.0, V((0.3, 0.26, 1.0))),
    (V((0.4, -0.12, 1.24)), 1.1, 0.28, 0.0, V((-0.02, 0.36, 0.98))),        # away
    (V((0.38, -0.13, 1.18)), 1.02, 0.26, 0.0, V((0.0, 0.35, 0.96))),
    (V((0.37, -0.18, 1.16)), 0.75, 0.22, 0.12, V((0.08, 0.31, 0.95))),       # and another one buds
    (V((0.36, -0.22, 1.14)), 0.4, 0.18, 0.4, V((0.14, 0.28, 0.95))),
    (V((0.32, -0.24, 1.13)), 0.18, 0.14, 0.7, REST_L)]


def attack_pose(t):
    """Lift the staff high, then swing the seed forward; it leaves at HIT."""
    P.stand(body, hips, knees)
    hand, tilt, lean, glow, off = SOW[int(round(t * len(SOW)))]
    body.rotation_euler = (0, lean, 0)
    arms(off, hand, Vector((math.sin(tilt), 0.0, math.cos(tilt))), glow)


def death_pose(t, facing=0):
    """He leans on his staff, sinks down it to his knees, his head goes forward, and he lies down in the
    moss: it isn't a fall so much as going to seed."""
    down, tip, bow, glow = P.keyframes([
        (0.00, 0.0, 0.00, 0.12, 1.0), (0.12, 0.25, -0.05, -0.05, 1.6), (0.30, 1.0, 0.00, 0.22, 1.3), (0.48, 1.0, 0.10, 0.34, 0.9),
        (0.60, 1.0, 0.55, 0.30, 0.6), (0.72, 0.9, 1.52, 0.10, 0.3), (0.82, 0.9, 1.42, 0.12, 0.1), (0.92, 0.9, 1.52, 0.08, 0.0), (1.00, 0.9, 1.52, 0.08, 0.0)], t)
    P.kneel(hips, knees, body, KNEE_Z, down)
    body.rotation_euler = (0, bow, 0)
    low = min(tip / 1.5, 1.0)
    grip = REST_R.lerp(Vector((0.36, -0.2, 1.3)), down).lerp(Vector((0.1, -0.5, 1.2)), low)
    dropped = None
    if t >= 0.5:                                             # it slides out of his hands as he lies down
        dropped = P.let_go(t, facing, (0.5, -0.12, 1.12), (0.12, -0.02, 1.0), 1.15, 0.8, when=0.48, down=0.34, out=0.6, along=0.1, thick=0.05)
    arms(REST_L.lerp(Vector((0.34, -0.06, 1.12)), down).lerp(Vector((0.15, 0.45, 1.35)), low), grip.lerp(Vector((0.12, -0.5, 1.4)), low), UPRIGHT, glow, dropped)
    P.topple(b, facing, tip, back=False, lift=0.27, slide=0.5)


death_pose.per_facing = True


print("WALK_STRIDE", P.walk_stride(HIP_Z))
stand_pose()
P.render(b, NAME)
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, NAME + "_walk", 8, walk_pose)
P.render_anim(b, NAME + "_attack", 9, attack_pose)
P.render_anim(b, NAME + "_death", 11, death_pose)
print("DONE")
