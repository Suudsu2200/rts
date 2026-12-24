"""Baloth: a towering demon called up by the Rite. Hunched and enormous, crimson muscle under black
iron: layered pauldrons bristling with bone spikes, a spiked gorget, a breastplate split by a
glowing rift with the void behind it, spiked bracers and greaves. A horned skull-like head with
fire pouring from its eyes and a furnace behind its teeth, a ridge of spines, a torn cape and
loincloth in the team colour, and huge hands with long hooked claws, their edges lit with void.

Renders the standing sprite plus four animations:
  baloth_walk     8 frames: a slow, prowling stalk, the great shoulders rolling, claws hanging low.
  baloth_attack   9 frames: it coils, right claw drawn far back, and rips across its front (frame
                  4), the whole body swinging through after it.
  baloth_attack2  9 frames: the same with the left claw. The game alternates them.
  baloth_death    9 frames: it staggers, drops to its knees and arches back roaring as the rift in
                  its chest bursts open. (The game then pulls it in: baloth_fx.gd.)

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/baloth.py -- --frame 256
"""
import math
import os
import sys

from mathutils import Euler, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402

C.reset_scene()
hide = C.material("baloth_hide", (0.15, 0.014, 0.016), rough=0.45)
hide_hi = C.material("baloth_hide_hi", (0.26, 0.035, 0.028), rough=0.4)
hide_dark = C.material("baloth_hide_dark", (0.045, 0.007, 0.011), rough=0.5)
iron = C.material("baloth_iron", (0.075, 0.068, 0.085), metal=0.85, rough=0.36)
iron_edge = C.material("baloth_iron_edge", (0.34, 0.31, 0.37), metal=0.95, rough=0.3)
bone = C.material("baloth_bone", (0.52, 0.43, 0.31), rough=0.45)
bone_dark = C.material("baloth_bone_dark", (0.2, 0.15, 0.1), rough=0.5)
tip = C.material("baloth_tip", (0.03, 0.024, 0.022), rough=0.3)
skull = C.material("baloth_skull", (0.36, 0.27, 0.2), rough=0.5)
maw = C.material("baloth_maw", (1.0, 0.16, 0.02), rough=0.4, emit=1.3)
fire = C.material("baloth_fire", (1.0, 0.13, 0.008), rough=0.3, emit=1.25)
fire_hot = C.material("baloth_fire_hot", (1.0, 0.55, 0.1), rough=0.3, emit=1.7)
void = C.material("baloth_void", (0.42, 0.07, 1.0), rough=0.2, emit=1.3)
void_hot = C.material("baloth_void_hot", (0.6, 0.24, 1.0), rough=0.1, emit=1.25)
pit = C.material("baloth_pit", (0.004, 0.0, 0.01), rough=1.0)
team = C.material("baloth_cloth", (1, 1, 1), rough=0.9, team=True)

b = C.Builder("baloth")
HIPS = Vector((-0.06, 0.0, 0.95))
torso = b.pivot("torso", tuple(HIPS))
NECK = Vector((0.33, 0.0, 1.74))
head = b.pivot("head", tuple(NECK), parent=torso)
jaw = b.pivot("jaw", (0.44, 0.0, 1.72), parent=head)


def tube(mat, pts, radii):
    """Flesh over bone: a tapering limb through points, rounded at both ends and every joint."""
    b.blob(mat, pts[0], (radii[0],) * 3)
    for k in range(len(pts) - 1):
        b.cone(mat, pts[k], pts[k + 1], radii[k], verts=14, radius2=radii[k + 1], smooth=True)
        b.blob(mat, pts[k + 1], (radii[k + 1],) * 3)


def spike(base, out, length, r, curl=(0.0, 0.0, 0.0), mats=None):
    """A curved horn or spike in four pieces, dark at the point."""
    base, d, curl = Vector(base), Vector(out).normalized(), Vector(curl)
    mats = mats or (bone_dark, bone, bone, tip)
    prev = base - d * r * 0.4
    for k in range(4):
        f = (k + 1) / 4
        p = base + d * length * f + curl * length * f * f
        r0, r1 = r * (1.0 - 0.8 * k / 4), r * (1.0 - 0.8 * f) if k < 3 else 0.004
        b.cone(mats[k], prev, p, r0, verts=10, radius2=r1, smooth=True)
        prev = p


class Larger:
    """Builds parts `k` times life size about a point: the head is modelled small, then made to fit
    the shoulders."""

    def __init__(self, about, k):
        self.o, self.k = Vector(about), k

    def __call__(self, v):
        return self.o + (Vector(v) - self.o) * self.k

    def blob(self, mat, center, radii, rot=(0, 0, 0)):
        b.blob(mat, self(center), tuple(r * self.k for r in radii), rot=rot)

    def cone(self, mat, base, end, radius, verts=12, radius2=0.0, smooth=False):
        b.cone(mat, self(base), self(end), radius * self.k, verts=verts, radius2=radius2 * self.k, smooth=smooth)


def plate(center, radii, rot, rim=0.02):
    """An iron plate: a flattened dome with a bright worn edge showing round it."""
    c = Vector(center)
    b.blob(iron_edge, c - Vector((0.0, 0.0, 0.012)), (radii[0] + rim, radii[1] + rim, radii[2] * 0.6), rot=rot)
    b.blob(iron, c, radii, rot=rot)


# --- Torso ------------------------------------------------------------------------------------------

with b.under(torso):
    b.blob(hide_dark, (-0.06, 0, 0.98), (0.24, 0.3, 0.2))                       # pelvis
    b.blob(hide, (0.02, 0, 1.2), (0.25, 0.29, 0.24))                            # belly
    for k in range(3):                                                          # the muscles of it
        for s in (-1, 1):
            b.blob(hide_hi, (0.225 - 0.012 * k, 0.085 * s, 1.08 + 0.105 * k), (0.055, 0.082, 0.05))
    b.blob(hide, (0.07, 0, 1.52), (0.33, 0.46, 0.29))                           # ribcage
    b.blob(hide, (-0.08, 0, 1.66), (0.3, 0.44, 0.22))                           # hump of the back
    for s in (-1, 1):
        b.blob(hide_hi, (-0.02, 0.3 * s, 1.36), (0.17, 0.15, 0.27), rot=(0.25 * s, 0, 0))   # flanks
        tube(hide_hi, [Vector((0.0, 0.2 * s, 1.83)), Vector((-0.02, 0.42 * s, 1.75))], [0.12, 0.13])  # neck to shoulder
    # The breastplate, split down the middle by a rift with the void behind it.
    for s in (-1, 1):
        b.blob(iron_edge, (0.265, 0.19 * s, 1.55), (0.135, 0.2, 0.2), rot=(0, 0.25, 0.35 * s))
        b.blob(iron, (0.285, 0.2 * s, 1.555), (0.135, 0.185, 0.185), rot=(0, 0.25, 0.35 * s))
        for k in range(3):                                                      # riveted bands
            b.blob(iron_edge, (0.4 - 0.03 * k, (0.12 + 0.09 * k) * s, 1.46), (0.018, 0.018, 0.018))
        b.blob(iron, (0.2, 0.17 * s, 1.31), (0.12, 0.15, 0.07), rot=(0, 0.2, 0.3 * s))
    b.blob(pit, (0.33, 0, 1.52), (0.08, 0.045, 0.17))
    for k in range(5):                                                          # a crooked crack of light
        z = 1.66 - 0.065 * k
        y = (0.018, -0.02, 0.014, -0.016, 0.006)[k]
        y2 = (-0.02, 0.014, -0.016, 0.006, 0.0)[k]
        b.rod(void_hot if k in (1, 2) else void, (0.405 - 0.006 * k, y, z), (0.4 - 0.006 * k, y2, z - 0.065), 0.017 - 0.002 * abs(k - 2), verts=6)
    # Gorget: an iron collar ringed with spikes.
    for k in range(9):
        a = -1.9 + 3.8 * k / 8
        p = Vector((0.12 + 0.26 * math.cos(a), 0.33 * math.sin(a), 1.76 + 0.05 * math.cos(a + math.pi)))
        b.blob(iron, p, (0.08, 0.08, 0.075))
        if k % 2 == 0:
            spike(p + Vector((0, 0, 0.04)), (math.cos(a) * 0.8, math.sin(a) * 0.9, 0.55), 0.17, 0.034)
    # A team-coloured scarf of torn cloth under it, over the breastbone and back.
    for k in range(7):
        a = -1.2 + 2.4 * k / 6
        b.blob(team, (0.12 + 0.29 * math.cos(a), 0.36 * math.sin(a), 1.68), (0.075, 0.09, 0.05), rot=(0, 0.4, a))
    # Pauldrons: three overlapping plates a side, stepping down the arm, crowned with spikes.
    for s in (-1, 1):
        for k in range(3):
            plate((-0.02 + 0.01 * k, (0.5 + 0.115 * k) * s, 1.86 - 0.1 * k - 0.02 * k * k), (0.29 - 0.035 * k, 0.2 - 0.015 * k, 0.12), (-(0.4 + 0.3 * k) * s, 0.0, 0.0))
        b.rod(void_hot, (0.21, 0.46 * s, 1.945), (0.1, 0.57 * s, 1.955), 0.012, verts=5)       # a rune burning in the top plate
        b.rod(void_hot, (0.1, 0.57 * s, 1.955), (0.1, 0.42 * s, 1.985), 0.012, verts=5)
        spike((-0.02, 0.5 * s, 1.95), (-0.12, 0.42 * s, 1.0), 0.46, 0.075, (-0.1, 0.05 * s, 0.0))    # the great one
        spike((0.15, 0.55 * s, 1.9), (0.42, 0.6 * s, 0.8), 0.3, 0.055, (0.0, 0.0, 0.18))
        spike((-0.19, 0.55 * s, 1.88), (-0.6, 0.6 * s, 0.7), 0.32, 0.055, (0.0, 0.0, 0.15))
        spike((0.04, 0.69 * s, 1.78), (0.1, 1.0 * s, 0.42), 0.27, 0.05, (0.0, 0.0, 0.25))
        spike((-0.12, 0.72 * s, 1.7), (-0.35, 1.0 * s, 0.15), 0.19, 0.038, (0.0, 0.0, 0.2))
    # The back: slabs of muscle either side of a spine that has split, the void showing through it,
    # and spines standing out of the split.
    ridge = [Vector((-0.05, 0, 1.9)), Vector((-0.24, 0, 1.83)), Vector((-0.36, 0, 1.7)), Vector((-0.385, 0, 1.55)), Vector((-0.33, 0, 1.4)), Vector((-0.25, 0, 1.27))]
    for s in (-1, 1):
        b.blob(hide_hi, (-0.17, 0.21 * s, 1.76), (0.2, 0.17, 0.13), rot=(0.35 * s, -0.5, 0.2 * s))
        b.blob(hide_hi, (-0.27, 0.19 * s, 1.58), (0.13, 0.17, 0.16), rot=(0, -0.2, -0.3 * s))
        b.blob(hide_hi, (-0.22, 0.13 * s, 1.36), (0.12, 0.11, 0.17))
    for k in range(5):
        y0, y1 = 0.018 * (-1) ** k, -0.018 * (-1) ** k
        out = Vector((-0.02, 0, 0.012))
        b.rod(void if k in (0, 4) else void_hot, ridge[k] + out + Vector((0, y0, 0)), ridge[k + 1] + out + Vector((0, y1, 0)), 0.026 - 0.003 * abs(k - 2), verts=6)
    for k in range(5):
        p = ridge[k].lerp(ridge[k + 1], 0.5)
        spike(p, (-0.75 - 0.05 * k, 0, 0.95 - 0.28 * k), 0.27 - 0.03 * k, 0.05, (0, 0, 0.15))
    # Belt of iron with a skull at the buckle.
    for k in range(12):
        a = k / 12 * math.tau
        b.blob(iron if k % 2 else iron_edge, (-0.03 + 0.27 * math.cos(a), 0.32 * math.sin(a), 1.02), (0.07, 0.07, 0.055))
    b.blob(skull, (0.27, 0, 1.03), (0.05, 0.075, 0.08))
    for s in (-1, 1):
        b.blob(fire, (0.315, 0.03 * s, 1.045), (0.014, 0.018, 0.018))

# --- Head ------------------------------------------------------------------------------------------

with b.under(head):
    tube(hide, [Vector((0.16, 0, 1.72)), Vector((0.4, 0, 1.85))], [0.22, 0.17])   # neck
    big = Larger((0.36, 0, 1.86), 1.32)
    big.blob(hide_dark, (0.45, 0, 1.9), (0.17, 0.15, 0.15))                        # skull under the hide
    big.blob(skull, (0.52, 0, 1.92), (0.15, 0.125, 0.115))                         # bare bone of the face
    big.blob(skull, (0.65, 0, 1.845), (0.105, 0.075, 0.062), rot=(0, 0.3, 0))      # muzzle
    big.blob(pit, (0.735, 0, 1.875), (0.02, 0.028, 0.02))                          # the nose's hollow
    for s in (-1, 1):
        big.blob(skull, (0.55, 0.085 * s, 1.85), (0.07, 0.04, 0.045))              # cheekbones
        big.blob(bone_dark, (0.585, 0.065 * s, 1.985), (0.09, 0.05, 0.026), rot=(0.35 * s, 0.42, -0.35 * s))  # scowling brow
        big.blob(pit, (0.6, 0.068 * s, 1.932), (0.05, 0.04, 0.034))                # sockets
        big.blob(fire, (0.622, 0.068 * s, 1.934), (0.05, 0.044, 0.036))            # and the fire in them
        big.blob(fire_hot, (0.655, 0.066 * s, 1.936), (0.027, 0.026, 0.021))
        # ...which streams back off the eyes in tongues of flame.
        for (x, y, z), w in (((0.40, 0.21, 2.10), 0.04), ((0.44, 0.14, 2.15), 0.03), ((0.47, 0.22, 2.0), 0.026)):
            big.cone(fire, (0.6, 0.085 * s, 1.945), (x, y * s, z), w, verts=8, smooth=True)
        big.cone(fire_hot, (0.62, 0.082 * s, 1.95), (0.5, 0.15 * s, 2.05), 0.024, verts=8, smooth=True)
        for k in range(4):                                                       # upper teeth
            big.cone(bone, (0.72 - 0.045 * k, (0.034 + 0.012 * k) * s, 1.812), (0.725 - 0.045 * k, (0.036 + 0.012 * k) * s, 1.75 + 0.012 * (k % 2)), 0.014, verts=6)
        # Great horns: out, back and up, then hooking forward, ridged all the way.
        pts = [Vector((0.42, 0.1 * s, 2.0))]
        for k in range(1, 10):
            a = k / 9
            pts.append(Vector((0.42 - 0.3 * math.sin(a * 2.6) + 0.34 * a * a, s * (0.1 + 0.34 * math.sin(a * 1.9)), 2.0 + 0.46 * a)))
        for k in range(9):
            r0, r1 = 0.078 * (1 - k / 9.6), 0.078 * (1 - (k + 1) / 9.6)
            big.cone(bone if k < 7 else tip, pts[k], pts[k + 1], r0, verts=12, radius2=r1, smooth=True)
            if 0 < k < 7:
                big.blob(bone_dark, pts[k], (r0 * 1.12,) * 3)
        spike(big((0.5, 0.13 * s, 1.83)), (0.1, 1.0 * s, -0.25), 0.15, 0.028)         # jaw spurs
    spike(big((0.5, 0, 2.02)), (0.1, 0, 1.0), 0.15, 0.03)                             # a crest
    spike(big((0.4, 0, 2.03)), (-0.3, 0, 1.0), 0.17, 0.034)

with b.under(jaw):
    big.blob(maw, (0.6, 0, 1.79), (0.1, 0.06, 0.045))                              # the furnace behind its teeth
    big.blob(skull, (0.58, 0, 1.755), (0.13, 0.068, 0.028))
    for s in (-1, 1):
        for k in range(3):
            big.cone(bone, (0.69 - 0.05 * k, (0.032 + 0.012 * k) * s, 1.765), (0.695 - 0.05 * k, (0.034 + 0.012 * k) * s, 1.82 - 0.01 * k), 0.013, verts=6)

# --- Limbs, cape and claws: rebuilt for every pose ---------------------------------------------------


def build(hips=HIPS, lean=0.1, twist=0.0, roll=0.0, nod=0.0, look=0.0, gape=0.2, l_hand=None, r_hand=None, spread=0.35,
          l_foot=(0.12, 0.0), r_foot=(-0.14, 0.0), sway=0.0, rift=0.0, lit=0.0):
    """lean tips the torso forward, twist turns it (positive: its right shoulder comes round to the
    front), nod and look turn the head; hands are where the palms are; feet are (forward, lift);
    rift tears its chest open; lit makes the claws blaze."""
    hips = Vector(hips)
    torso.location = hips
    torso.rotation_euler = (roll, lean, twist)
    head.rotation_euler = (0, nod - lean * 0.6, look - twist * 0.6)
    jaw.rotation_euler = (0, gape, 0)
    turn = Euler((roll, lean, twist)).to_quaternion()

    def at(x, y, z):
        p = Vector((x, y, z)) - HIPS
        p.rotate(turn)
        return p + hips

    with b.rebuild("limbs"):
        # Legs: thick thighs, a beast's hock, iron greaves, cloven hooves.
        for s, (fx, lift) in ((1, l_foot), (-1, r_foot)):
            hip = at(-0.05, 0.19 * s, 0.93)
            ankle = Vector((fx - 0.13, 0.27 * s, 0.3 + lift))
            hoof = Vector((fx, 0.28 * s, 0.05 + lift))
            knee = P.ik(hip, ankle, 0.42, 0.4, (1.0, 0.25 * s, 0.1))
            tube(hide, [hip, hip.lerp(knee, 0.45), knee], [0.19, 0.185, 0.115])
            b.blob(hide_hi, hip.lerp(knee, 0.5) + Vector((0.05, 0.03 * s, 0.0)), (0.13, 0.11, 0.15))
            tube(hide_dark, [knee, knee.lerp(ankle, 0.4), ankle], [0.11, 0.115, 0.075])
            b.blob(iron_edge, knee + Vector((0.055, 0, 0.0)), (0.1, 0.115, 0.125))
            b.blob(iron, knee + Vector((0.075, 0, 0.005)), (0.095, 0.1, 0.11))
            spike(knee + Vector((0.14, 0, 0.02)), (1.0, 0.0, 0.5), 0.16, 0.036)
            tube(iron, [knee.lerp(ankle, 0.35) + Vector((0.035, 0, 0)), ankle + Vector((0.03, 0, 0.03))], [0.12, 0.09])
            tube(hide_dark, [ankle, hoof + Vector((0, 0, 0.05))], [0.078, 0.085])
            for t in (-1, 1):
                b.cone(tip, hoof + Vector((0.03, 0.045 * t, -0.05)), hoof + Vector((0.0, 0.04 * t, 0.09)), 0.07, verts=10, radius2=0.045)
                b.blob(tip, hoof + Vector((0.09, 0.045 * t, -0.02)), (0.06, 0.036, 0.034))
        # Loincloth and tassets.
        for k in range(3):
            y = (k - 1) * 0.105
            top, low = at(0.2, y, 1.0), at(0.2, y, 1.0) + Vector((0.1 - 0.05 * sway, 0.05 * sway, -0.5 + 0.06 * abs(k - 1)))
            strip(team, top, low, 0.085)
        for s in (-1, 1):
            for k in range(2):
                p = at(0.06 - 0.17 * k, 0.33 * s, 0.93)
                b.blob(iron_edge, p, (0.11, 0.045, 0.15), rot=(0.25 * s, 0, 0))
                b.blob(iron, p + Vector((0.0, 0.012 * s, 0.008)), (0.1, 0.045, 0.14), rot=(0.25 * s, 0, 0))
        # The cape: torn strips from behind the pauldrons, dragging and swinging.
        for k in range(7):
            y = (k - 3) * 0.135
            top = at(-0.29, y, 1.7 - 0.02 * abs(k - 3))
            drop = 1.32 - (0.0, 0.2, 0.06, 0.26, 0.04, 0.16, 0.1)[k]
            low = Vector((min(top.x, hips.x - 0.2) - 0.2 - 0.05 * math.sin(k * 2.1 + sway * 3), top.y * 1.12 + 0.12 * sway, max(top.z - drop, 0.06)))
            strip(team, top, low, 0.15, bow=(-0.13, 0.03 * sway, 0.0))
        # Arms: slabs of muscle, spiked bracers, and the claws.
        for s, hand in ((1, l_hand), (-1, r_hand)):
            hand = Vector(hand)
            sh = at(0.02, 0.52 * s, 1.68)
            elbow = P.ik(sh, hand, 0.52, 0.52, (-0.7, 0.8 * s, -0.1))
            hand = elbow + (hand - elbow).normalized() * min((hand - elbow).length, 0.54)
            b.blob(hide_hi, sh, (0.19, 0.19, 0.19))
            tube(hide, [sh, sh.lerp(elbow, 0.5), elbow], [0.15, 0.158, 0.105])
            b.blob(hide_hi, sh.lerp(elbow, 0.45) + Vector((0.05, 0.0, 0.02)), (0.12, 0.11, 0.12))
            spike(elbow, elbow - sh.lerp(hand, 0.5), 0.2, 0.045)
            tube(hide, [elbow, elbow.lerp(hand, 0.3), hand], [0.105, 0.128, 0.075])
            tube(iron_edge, [elbow.lerp(hand, 0.3), elbow.lerp(hand, 0.35)], [0.145, 0.14])
            tube(iron, [elbow.lerp(hand, 0.36), elbow.lerp(hand, 0.84)], [0.14, 0.1])
            tube(iron_edge, [elbow.lerp(hand, 0.82), elbow.lerp(hand, 0.86)], [0.108, 0.105])
            d = (hand - elbow).normalized()
            out = d.cross(Vector((0, 0, 1)))
            out = out.normalized() if out.length > 0.15 else Vector((0, s, 0))
            back = out.cross(d).normalized()
            if back.z < 0:
                back = -back
            for k in range(3):                                                    # a fin of blades down the bracer
                spike(elbow.lerp(hand, 0.42 + 0.17 * k) + back * 0.1, back * 0.9 - d * 0.6, 0.17 - 0.025 * k, 0.034)
            b.blob(hide_dark, hand + d * 0.03, (0.11, 0.11, 0.085))
            for k in range(4):                                                    # four hooked claws
                f = k - 1.5
                root = hand + d * 0.07 + out * 0.055 * f
                knuckle = root + d * 0.1 + out * (0.03 + 0.06 * spread) * f + back * 0.02
                b.cone(hide_dark, root, knuckle, 0.036, verts=8, radius2=0.03, smooth=True)
                b.blob(hide_dark, knuckle, (0.033,) * 3)
                mid = knuckle + d * 0.13 + out * 0.05 * spread * f - back * 0.02
                end = mid + d * 0.13 - back * 0.1 + out * 0.03 * spread * f
                b.cone(tip, knuckle, mid, 0.03, verts=8, radius2=0.023, smooth=True)
                b.cone(tip, mid, end, 0.023, verts=8, smooth=True)
                edge = 0.013 + 0.012 * lit
                b.rod(void_hot if lit > 0.5 else void, knuckle.lerp(mid, 0.4) - back * 0.018, mid - back * 0.016, edge, verts=5)
                b.cone(void_hot if lit > 0.5 else void, mid - back * 0.016, end - back * 0.012, edge, verts=5)
            thumb = hand + d * 0.02 - out * 0.1 * s
            spike(thumb, d * 0.8 - out * 0.5 * s - back * 0.3, 0.17, 0.032, mats=(hide_dark, tip, tip, tip))
        if rift > 0.0:                                                            # the void bursting out of it
            heart = at(0.34, 0.0, 1.52)
            b.blob(void, heart, (0.1 + 0.12 * rift, 0.07 + 0.17 * rift, 0.13 + 0.2 * rift))
            b.blob(void_hot, heart + Vector((0.06, 0, 0.02)), (0.07 + 0.12 * rift, 0.05 + 0.13 * rift, 0.1 + 0.15 * rift))
            for k in range(7):
                a = k * 0.9 + 0.3
                p = at(0.34, math.cos(a) * 0.5 * rift, 1.52 + math.sin(a) * 0.5 * rift)
                b.cone(void_hot, heart, p + Vector((0.16 * rift, 0, 0)), 0.04, verts=6)


def strip(mat, top, low, width, bow=(0.0, 0.0, 0.0)):
    """A torn strip of heavy cloth: flat overlapping scales narrowing to a ragged point."""
    top, low, bow = Vector(top), Vector(low), Vector(bow)
    pts = [top.lerp(low, k / 5) + bow * math.sin(math.pi * k / 5 * 0.8) for k in range(6)]
    for k in range(5):
        d = pts[k + 1] - pts[k]
        w = width * (1.0 - 0.14 * k)
        b.blob(mat, pts[k].lerp(pts[k + 1], 0.5), (0.03, w, d.length * 0.95), rot=(0.0, math.atan2(d.x, d.z), 0.0))
    b.cone(mat, pts[5] - (pts[5] - pts[4]) * 0.2, pts[5] + (pts[5] - pts[4]) * 0.45, width * 0.36, verts=6)


L_REST, R_REST = Vector((0.46, 0.72, 0.86)), Vector((0.4, -0.72, 0.82))


def stand_pose():
    build(lean=0.16, l_hand=L_REST, r_hand=R_REST, gape=0.22)


def walk_pose(t):
    """A stalk: each shoulder rolls forward over the planted leg, the claws swing low."""
    a = t * math.tau
    sw = math.sin(a)
    build(hips=HIPS + Vector((0.0, 0.03 * sw, 0.035 * math.cos(2 * a) - 0.03)), lean=0.3 + 0.03 * math.sin(2 * a), twist=-0.16 * sw, roll=0.05 * sw,
          l_hand=L_REST + Vector((-0.24 * sw, 0.02, 0.05 * math.cos(a) - 0.05)), r_hand=R_REST + Vector((0.24 * sw, -0.02, -0.05 * math.cos(a) - 0.05)),
          l_foot=(0.34 * sw, 0.16 * max(0.0, math.cos(a))), r_foot=(-0.34 * sw, 0.16 * max(0.0, -math.cos(a))), sway=math.sin(a - 0.7), gape=0.15)


def rake(t, side):
    """side -1: the right claw; 1: the left."""
    hips, lean, twist, nod, gape, strike, other, lit, spread, front, rear, sway = P.keyframes([
        (0.0, HIPS, 0.16, 0.00, 0.0, 0.25, Vector((0.40, 0.72, 0.82)), Vector((0.46, 0.72, 0.86)), 0.0, 0.35, 0.12, -0.14, 0.0),
        (0.11, HIPS + Vector((-0.06, 0, -0.04)), 0.10, 0.45, -0.1, 0.35, Vector((-0.10, 1.02, 1.45)), Vector((0.62, 0.45, 1.10)), 0.4, 0.6, 0.15, -0.18, -0.4),
        (0.22, HIPS + Vector((-0.10, 0, -0.07)), 0.02, 0.80, -0.2, 0.60, Vector((-0.50, 0.88, 1.95)), Vector((0.72, 0.30, 1.15)), 1.0, 1.0, 0.20, -0.20, -0.8),   # coiled
        (0.33, HIPS + Vector((0.06, 0, -0.10)), 0.34, 0.10, 0.0, 0.70, Vector((0.55, 1.15, 1.50)), Vector((0.30, 0.62, 1.05)), 1.0, 1.0, 0.38, -0.24, 0.6),         # whipping round
        (0.44, HIPS + Vector((0.14, 0, -0.13)), 0.50, -0.60, 0.1, 0.65, Vector((1.16, -0.05, 1.12)), Vector((-0.10, 0.80, 0.95)), 1.0, 0.9, 0.44, -0.26, 1.0),      # tears through
        (0.55, HIPS + Vector((0.14, 0, -0.14)), 0.52, -0.92, 0.1, 0.55, Vector((0.72, -0.78, 0.86)), Vector((-0.28, 0.82, 0.95)), 0.8, 0.7, 0.44, -0.26, 0.5),      # and past
        (0.66, HIPS + Vector((0.12, 0, -0.12)), 0.48, -0.96, 0.1, 0.45, Vector((0.55, -0.88, 0.80)), Vector((-0.28, 0.84, 0.92)), 0.5, 0.5, 0.42, -0.25, -0.3),
        (0.77, HIPS + Vector((0.06, 0, -0.06)), 0.32, -0.50, 0.0, 0.35, Vector((0.62, -0.20, 0.85)), Vector((0.05, 0.80, 0.88)), 0.2, 0.4, 0.30, -0.20, -0.2),
        (0.88, HIPS + Vector((0.02, 0, -0.02)), 0.22, -0.15, 0.0, 0.28, Vector((0.50, 0.45, 0.82)), Vector((0.35, 0.76, 0.86)), 0.0, 0.35, 0.18, -0.16, 0.0),
        (1.0, HIPS, 0.16, 0.00, 0.0, 0.25, Vector((0.40, 0.72, 0.82)), Vector((0.46, 0.72, 0.86)), 0.0, 0.35, 0.12, -0.14, 0.0),
    ], t)
    s = Vector((strike.x, strike.y * side, strike.z))
    o = Vector((other.x, -other.y * side, other.z))
    # The leg opposite the striking claw leads.
    feet = {"l_foot": (front, 0.0), "r_foot": (rear, 0.0)} if side < 0 else {"l_foot": (rear, 0.0), "r_foot": (front, 0.0)}
    build(hips=hips, lean=lean, twist=twist * side, nod=nod, gape=gape, l_hand=o if side < 0 else s, r_hand=s if side < 0 else o,
          lit=lit, spread=spread, sway=sway * side, **feet)


def death_pose(t):
    drop, back, lean, nod, gape, l_hand, r_hand, rift, spread, knees = P.keyframes([
        (0.0, 0.00, -0.06, -0.12, -0.3, 0.6, Vector((0.35, 0.95, 1.35)), Vector((0.30, -0.95, 1.40)), 0.05, 0.8, 0.0),   # struck
        (0.15, 0.10, -0.10, 0.35, 0.3, 0.3, Vector((0.62, 0.25, 1.20)), Vector((0.62, -0.30, 1.15)), 0.12, 0.5, 0.2),    # clutching at the rift
        (0.3, 0.30, -0.05, 0.50, 0.4, 0.3, Vector((0.70, 0.20, 1.00)), Vector((0.70, -0.25, 0.95)), 0.20, 0.5, 0.6),
        (0.45, 0.50, 0.00, 0.40, 0.3, 0.3, Vector((0.62, 0.45, 0.62)), Vector((0.62, -0.50, 0.60)), 0.28, 0.6, 1.0),     # on its knees
        (0.6, 0.50, -0.04, 0.05, -0.2, 0.7, Vector((0.25, 0.92, 0.95)), Vector((0.20, -0.92, 0.95)), 0.50, 0.9, 1.0),
        (0.75, 0.48, -0.10, -0.32, -0.7, 1.0, Vector((-0.10, 1.10, 1.35)), Vector((-0.15, -1.10, 1.35)), 0.80, 1.0, 1.0),  # thrown back, roaring
        (0.9, 0.48, -0.12, -0.42, -0.8, 1.1, Vector((-0.20, 1.12, 1.45)), Vector((-0.25, -1.12, 1.45)), 1.05, 1.0, 1.0),
        (1.0, 0.48, -0.12, -0.42, -0.8, 1.1, Vector((-0.20, 1.12, 1.45)), Vector((-0.25, -1.12, 1.45)), 1.05, 1.0, 1.0),
    ], t)
    build(hips=HIPS + Vector((back, 0, -drop)), lean=lean, nod=nod, gape=gape, l_hand=l_hand, r_hand=r_hand, rift=rift, spread=spread,
          lit=rift, l_foot=(0.12 - 0.5 * knees, 0.0), r_foot=(-0.14 - 0.3 * knees, 0.0))


stand_pose()
P.render(b, "baloth")
if "--still" in sys.argv:
    sys.exit(0)
P.render_anim(b, "baloth_walk", 8, walk_pose)
P.render_anim(b, "baloth_attack", 9, lambda t: rake(t, -1), span=0.99)
P.render_anim(b, "baloth_attack2", 9, lambda t: rake(t, 1), span=0.99)
P.render_anim(b, "baloth_death", 9, death_pose, span=0.99)
print("DONE")
