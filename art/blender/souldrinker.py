"""Souldrinker: something that starved to death and kept walking. A long horned skull thrust forward on a
neck like a rope; ash-pale hide shrunk onto its bones; a ribcage with nothing in it but the souls it's
swallowed, pale blue and moving; arms that reach its shins and end in sickles. A shroud in the team colour,
rotted to ribbons, drags behind it like smoke.

Renders the standing sprite plus four animations:
  souldrinker_walk    8 frames: a loping, hunched stalk, the long arms swinging low.
  souldrinker_attack  9 frames: it rakes its right arm over and across its foe (t = 0.44).
  souldrinker_attack2 9 frames: the same with its left. The game alternates them.
  souldrinker_leap    5 frames: a pounce: it gathers, springs with its legs trailing, hangs with
                      its arms flung up and comes down feet and talons first. (The game lifts it
                      off the ground: unit_feel.gd.)
  souldrinker_death   12 frames: the souls want out. It rears up, and as they leave it goes to stone, claws and feet
                      first; it stands there a moment, cracked and lit from inside; and it flies to pieces.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/souldrinker.py -- --frame 256 [--still]
"""
import math
import os
import sys

from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402
import people as P  # noqa: E402
import abyssal as A  # noqa: E402
import shards as S  # noqa: E402

C.reset_scene()
m = A.Mats()
ash = C.material("demon_ash", (0.27, 0.22, 0.25), rough=0.7)
ash_dark = C.material("demon_ash_dark", (0.11, 0.075, 0.1), rough=0.8)
skull = C.material("drinker_skull", (0.66, 0.6, 0.5), rough=0.65)
hollow = C.material("drinker_hollow", (0.012, 0.01, 0.018), rough=1.0)
soul = C.material("soul_glow", (0.45, 0.78, 1.0), rough=0.3, emit=1.25)
soul_dim = C.material("soul_glow_dim", (0.16, 0.42, 0.8), rough=0.4, emit=0.7)
talon = C.material("talon_black", (0.035, 0.03, 0.04), metal=0.4, rough=0.3)
b = C.Builder("souldrinker")
HIP_Z, KNEE_Z = 0.55, 0.3
body = b.pivot("body", (0.0, 0.0, 0.0))
HIT = 0.5
V = Vector


def thigh(y):
    s = 1 if y > 0 else -1
    P.strand(b, ash, [V((0.0, y * 0.8, HIP_Z + 0.02)), V((0.07, y * 1.05, 0.44)), V((0.07, y, KNEE_Z))], [0.07, 0.066, 0.042], tip=False)   # bent forward at the knee
    b.blob(m.bone_dark, (0.085, y, KNEE_Z + 0.005), (0.04, 0.036, 0.045))


def shin(y):
    s = 1 if y > 0 else -1
    P.strand(b, ash, [V((0.06, y, KNEE_Z)), V((-0.02, y, 0.19)), V((-0.055, y, 0.085))], [0.044, 0.037, 0.026], tip=False)                 # back-jointed shin
    b.cone(m.bone_dark, (-0.05, y, 0.1), (-0.12, y, 0.14), 0.022, verts=6)
    P.strand(b, ash_dark, [V((-0.055, y, 0.085)), V((0.02, y, 0.04)), V((0.07, y, 0.025))], [0.03, 0.03, 0.026], tip=False)
    for k in (-1, 0, 1):
        P.strand(b, talon, [V((0.06, y + 0.022 * k, 0.03)), V((0.125, y + 0.045 * k, 0.045)), V((0.185, y + 0.055 * k, 0.0))], [0.018, 0.014])


hips, knees = P.leg_rig(b, body, 0.11, HIP_Z, KNEE_Z, thigh, shin)
SHOULDER = {P.L: Vector((0.06, 0.24, 1.08)), P.R: Vector((0.06, -0.24, 1.08))}


def build_body(hunch=0.0, jaw=0.0, glow=1.0, phase=0.0, wind=0.05):
    w = phase * math.tau
    with b.rebuild("body"), b.under(body):
        P.strand(b, ash, [V((-0.02, 0, 0.56)), V((-0.01, 0, 0.66)), V((-0.03, 0, 0.78)), V((-0.04, 0, 0.9))], [0.1, 0.066, 0.052, 0.075], tip=False)   # wasted waist
        for s in (-1, 1):
            b.blob(ash, (-0.01, 0.075 * s, 0.57), (0.075, 0.06, 0.065))
        chest = Vector((0.06 + 0.04 * hunch, 0.0, 0.98 - 0.02 * hunch))
        spine = [V((-0.05, 0, 0.74)), chest + V((-0.15, 0, -0.06)), chest + V((-0.155, 0, 0.06)), chest + V((-0.07, 0, 0.15)), chest + V((0.05, 0, 0.165))]
        P.strand(b, ash, spine, [0.055, 0.075, 0.085, 0.08, 0.055], tip=False)
        for k in range(6):                                                   # its spine, coming through
            q = spine[0].lerp(spine[1], k / 2) if k < 2 else spine[1].lerp(spine[2], (k - 2) / 2) if k < 4 else spine[2].lerp(spine[3], (k - 4) / 2)
            b.cone(m.bone_dark, q + V((-0.05, 0, 0.0)), q + V((-0.155 + 0.01 * abs(k - 3), 0, 0.05)), 0.032, verts=6)
        # Inside its ribs: souls, each a little face-sized flame, turning over one another.
        b.blob(hollow, chest + V((-0.03, 0, -0.02)), (0.1, 0.13, 0.14))
        for k in range(5):
            a = w + k * math.tau / 5
            q = chest + V((0.045 + 0.03 * math.cos(a), 0.07 * math.sin(a), -0.02 + 0.055 * math.sin(a * 2 + k)))
            b.blob(soul if k % 2 else soul_dim, q, (0.046 * glow, 0.046 * glow, 0.052 * glow))
            b.cone(soul_dim, q + V((0, 0, 0.02)), q + V((-0.03, 0.02 * math.cos(a), 0.12)), 0.032 * glow, verts=6)
        for k in range(5):                                                   # ribs, hooping round them
            z = chest.z + 0.105 - 0.055 * k
            r = (0.15, 0.175, 0.18, 0.165, 0.13)[k]
            for s in (-1, 1):
                P.strand(b, m.bone if k < 4 else m.bone_dark, [V((chest.x - 0.1, 0.05 * s, z + 0.045)), V((chest.x - 0.02, (r + 0.01) * s, z + 0.01)), V((chest.x + 0.085, r * 0.82 * s, z - 0.022)), V((chest.x + 0.145, 0.045 * s, z - 0.045 - 0.012 * k))],
                         [0.018, 0.019, 0.017, 0.011], tip=False)
        P.strand(b, m.bone, [chest + V((0.135, 0, 0.1)), chest + V((0.155, 0, 0.0)), chest + V((0.14, 0, -0.085))], [0.021, 0.018, 0.012], tip=False)
        for s in (-1, 1):                                                    # collar bones and shoulders, sharp under the skin
            P.strand(b, ash, [chest + V((0.06, 0.03 * s, 0.135)), chest + V((0.03, 0.14 * s, 0.145)), V((0.05, 0.235 * s, 1.09))], [0.034, 0.036, 0.06], tip=False)
            b.cone(m.bone_dark, V((0.03, 0.25 * s, 1.13)), V((-0.04, 0.32 * s, 1.24)), 0.034, verts=6)
        # The shroud: ribbons from its shoulders and hips, trailing.
        for k in range(9):
            y = (k - 4) / 4
            pts = []
            for r in range(6):
                f = r / 5
                rip = 0.05 * math.sin(w - f * 5 + k * 1.3) * f * (0.5 + wind)
                pts.append(V((chest.x - 0.16 - 0.03 * (1 - y * y) - (0.10 + 0.55 * wind) * f, y * (0.2 + 0.08 * f) + rip, 1.13 - 0.03 * y * y - (0.66 + 0.14 * ((k * 5) % 3) / 2) * f * (1 - 0.45 * wind))))
            P.strand(b, m.team, pts, [0.04, 0.043, 0.038, 0.031, 0.021])
        P.strand(b, m.team, [chest + V((-0.09, 0.2, 0.13)), chest + V((0.02, 0.13, 0.19)), chest + V((0.1, 0.0, 0.15)), chest + V((0.02, -0.13, 0.19)), chest + V((-0.09, -0.2, 0.13))], [0.042, 0.046, 0.04, 0.046, 0.042], tip=False)
        for k in range(6):
            a = (k - 2.5) * 0.42 + (0 if k < 3 else 0)
            fb = 1 if k % 2 == 0 else -1
            y = (k - 2.5) * 0.035
            P.strand(b, m.team, [V((0.075 * fb, y, 0.6)), V((0.115 * fb - 0.08 * wind, y * 1.2, 0.46)), V((0.12 * fb - 0.2 * wind, y * 1.3 + 0.02 * math.sin(w + k), 0.28 + 0.04 * (k % 3)))], [0.034, 0.033])
        # The head: a long horned skull on a neck like a rope.
        neck = chest + V((0.05, 0.0, 0.15))
        head = neck + V((0.17 + 0.05 * hunch, 0.0, 0.10 - 0.07 * hunch))
        P.strand(b, ash_dark, [neck, neck.lerp(head, 0.5) + V((0, 0, 0.025)), head], [0.05, 0.036, 0.04], tip=False)
        b.blob(skull, head + V((-0.01, 0, 0.02)), (0.088, 0.073, 0.074))
        P.strand(b, skull, [head + V((0.04, 0, 0.01)), head + V((0.13, 0, -0.03)), head + V((0.215, 0, -0.07))], [0.058, 0.043, 0.026], tip=False)       # its long muzzle
        for s in (-1, 1):
            P.strand(b, skull, [head + V((0.0, 0.062 * s, 0.025)), head + V((0.07, 0.058 * s, 0.012)), head + V((0.125, 0.034 * s, -0.022))], [0.024, 0.022, 0.012], tip=False)
            b.blob(hollow, head + V((0.055, 0.05 * s, 0.032)), (0.03, 0.02, 0.024))
            b.blob(soul, head + V((0.06, 0.056 * s, 0.032)), (0.017, 0.013, 0.014))
            b.cone(soul_dim, head + V((0.05, 0.06 * s, 0.035)), head + V((-0.06 - 0.12 * wind, 0.085 * s, 0.075)), 0.012, verts=5)           # light leaking back from them
            b.blob(hollow, head + V((0.2, 0.014 * s, -0.052)), (0.018, 0.008, 0.009))
            horn = [head + V((-0.02, 0.05 * s, 0.07)), head + V((-0.09, 0.105 * s, 0.135)), head + V((-0.19, 0.13 * s, 0.15)), head + V((-0.28, 0.115 * s, 0.11)), head + V((-0.33, 0.09 * s, 0.17))]
            P.strand(b, m.bone_dark, horn, [0.034, 0.03, 0.024, 0.016])
            for q in (0.35, 0.75):
                p0 = horn[0].lerp(horn[1], q)
                b.blob(m.bone, p0, (0.034 - 0.004 * q, 0.012, 0.034 - 0.004 * q))
            for k in range(4):
                x = 0.19 - 0.035 * k
                q = head + V((x, (0.017 + 0.008 * k) * s, -0.075 + 0.014 * k))
                b.cone(m.tooth, q, q + V((0.004, 0, -0.04 - 0.012 * (k == 0))), 0.008, verts=4)
        drop = 0.1 + 0.55 * jaw
        jd = V((math.cos(drop), 0, -math.sin(drop) - 0.25)).normalized()
        hinge = head + V((0.005, 0, -0.045))
        for s in (-1, 1):
            P.strand(b, skull, [hinge + V((0, 0.045 * s, 0)), hinge + jd * 0.1 + V((0, 0.033 * s, 0)), hinge + jd * 0.185 + V((0, 0.006 * s, 0))], [0.02, 0.018, 0.014], tip=False)
            for k in range(3):
                q = hinge + jd * (0.17 - 0.04 * k) + V((0, (0.012 + 0.009 * k) * s, 0.01))
                b.cone(m.tooth, q, q + V((0.01, 0, 0.035)), 0.007, verts=4)
        if jaw > 0.3:
            b.blob(soul_dim, hinge + jd * 0.07 + V((0, 0, 0.012)), (0.05, 0.026, 0.024 * jaw))


def arms(l_hand, r_hand, spread=0.0):
    """Long arms down to the hands, three sickles and a thumb on each."""
    with b.rebuild("arms"), b.under(body):
        for s, hand in ((P.L, l_hand), (P.R, r_hand)):
            hand = Vector(hand)
            sh = SHOULDER[s]
            elbow = P.ik(sh, hand, 0.36, 0.36, (-0.6, 0.6 * s, 0.0))
            P.strand(b, ash, [sh, sh.lerp(elbow, 0.45), elbow], [0.056, 0.05, 0.032], tip=False)
            out = (elbow - (sh + hand) / 2)
            out = out.normalized() if out.length > 0.02 else V((-1, 0, 0))
            b.cone(m.bone_dark, elbow, elbow + out * 0.13, 0.034, verts=6)
            P.strand(b, ash, [elbow, elbow.lerp(hand, 0.35), hand], [0.034, 0.043, 0.027], tip=False)
            b.blob(ash_dark, hand, (0.044, 0.04, 0.034))
            d = (hand - elbow).normalized()
            side = Vector((0, s, 0))
            for k in (-1, 0, 1):
                r0 = hand + d * 0.02 + side * (0.026 * k)
                mid = r0 + d * 0.105 + side * (0.026 * k + 0.035 * spread * k)
                bend = V((0.03, 0, -0.05)) if d.z < 0.3 else V((0.09, 0, -0.01))
                P.strand(b, talon, [r0, mid, mid + d * 0.07 + bend + side * 0.01 * k, mid + d * 0.09 + bend * 2.3], [0.018, 0.017, 0.012])
            P.strand(b, talon, [hand - side * 0.03, hand - side * 0.07 + d * 0.05, hand - side * 0.05 + d * 0.12], [0.015, 0.012])


def stand_pose():
    P.stand(body, hips, knees)
    body.rotation_euler = (0, 0.12, 0)
    build_body(hunch=0.3, phase=0.1)
    arms((0.22, 0.3, 0.42), (0.24, -0.3, 0.44))


def walk_pose(t):
    P.walk_legs(body, hips, knees, HIP_Z, t)
    a = t * math.tau
    body.rotation_euler = (0, 0.22, 0.08 * math.sin(a))
    build_body(hunch=0.6, phase=t, wind=0.55)
    arms((0.25 - 0.18 * math.sin(a), 0.3, 0.4 + 0.05 * math.cos(a)),
         (0.25 + 0.18 * math.sin(a), -0.3, 0.4 - 0.05 * math.cos(a)))


def attack_pose(t, side=-1):
    """One long arm at a time (side -1: its right; 1: its left): it winds itself round behind the claw, throws it
    over and across, and hangs there at the end of it, the other arm flung out behind."""
    P.stand(body, hips, knees)
    pitch, twist, hunch, jaw, wind, spread, claw, other = P.keyframes([
        (0.000, 0.12, 0.00, 0.30, 0.0, 0.10, 0.0, V((0.24, 0.30, 0.43)), V((0.24, 0.30, 0.43))),
        (0.125, 0.00, 0.40, 0.15, 0.4, 0.15, 0.6, V((-0.12, 0.52, 1.02)), V((0.36, 0.26, 0.62))),    # gathering it up
        (0.250, -0.12, 0.66, 0.00, 0.8, 0.10, 1.0, V((-0.30, 0.42, 1.52)), V((0.46, 0.20, 0.80))),   # right back
        (0.375, 0.12, 0.22, 0.30, 1.0, 0.45, 1.0, V((0.34, 0.52, 1.36)), V((0.22, 0.40, 0.70))),     # over
        (0.500, 0.44, -0.44, 0.60, 1.0, 0.75, 1.0, V((0.68, 0.02, 0.72)), V((-0.16, 0.52, 0.78))),   # through
        (0.625, 0.50, -0.68, 0.62, 0.8, 0.60, 0.7, V((0.40, -0.34, 0.42)), V((-0.32, 0.50, 0.92))),  # and past
        (0.750, 0.42, -0.56, 0.52, 0.4, 0.35, 0.4, V((0.36, -0.28, 0.36)), V((-0.22, 0.48, 0.80))),
        (0.875, 0.26, -0.22, 0.40, 0.1, 0.20, 0.2, V((0.32, 0.08, 0.38)), V((0.06, 0.40, 0.56))),
        (1.000, 0.12, 0.00, 0.30, 0.0, 0.10, 0.0, V((0.24, 0.30, 0.43)), V((0.24, 0.30, 0.43)))], t)
    body.rotation_euler = (0, pitch, twist * side)
    for s in (P.L, P.R):                                      # its feet stay about where they were
        lead = 0.32 * max(pitch, 0.0) * (1 if s != side else -1)
        hips[s].rotation_euler = (0, -pitch - lead, -twist * side)
        knees[s].rotation_euler = (0, 0.8 * abs(lead), 0)
    build_body(hunch=hunch, jaw=jaw, glow=1.0 + 0.2 * jaw, phase=t, wind=wind)
    near, far = V((claw.x, claw.y * side, claw.z)), V((other.x, -other.y * side, other.z))
    arms(near if side > 0 else far, far if side > 0 else near, spread=spread)


def leap_pose(t):
    P.stand(body, hips, knees)
    z, pitch, l_hip, l_knee, r_hip, r_knee, jaw, spread, l_hand, r_hand = P.keyframes([
        (0.0, -0.14, 0.48, -0.75, 1.10, -0.45, 0.95, 0.2, 0.0, Vector((-0.12, 0.40, 0.62)), Vector((-0.12, -0.40, 0.62))),   # gathered
        (0.2, 0.00, 0.62, 0.35, 0.25, 0.75, 0.30, 0.6, 0.4, Vector((0.25, 0.52, 0.95)), Vector((0.25, -0.52, 0.95))),        # sprung
        (0.4, 0.05, 0.42, -0.15, 0.90, 0.95, 0.60, 1.0, 1.0, Vector((0.22, 0.52, 1.50)), Vector((0.18, -0.50, 1.55))),       # arms flung up
        (0.6, 0.05, 0.18, -0.90, 1.10, 0.20, 1.00, 1.0, 1.0, Vector((0.30, 0.44, 1.60)), Vector((0.26, -0.42, 1.62))),       # hanging, legs coming through
        (0.8, 0.00, 0.12, -0.95, 0.45, -0.55, 0.55, 1.0, 0.8, Vector((0.52, 0.32, 1.35)), Vector((0.50, -0.30, 1.40))),      # down on it
        (1.0, 0.00, 0.40, -0.50, 0.40, -0.10, 0.30, 1.0, 0.4, Vector((0.62, 0.22, 0.80)), Vector((0.62, -0.22, 0.80))),
    ], t)
    body.rotation_euler = (0, pitch, 0)
    body.location = (-HIP_Z * math.sin(pitch) * 0.6, 0, z)
    for s, hip, knee in ((P.L, l_hip, l_knee), (P.R, r_hip, r_knee)):
        hips[s].rotation_euler = (0, hip, 0)
        knees[s].rotation_euler = (0, knee, 0)
    build_body(hunch=0.3, jaw=jaw, phase=t, wind=0.6)
    arms(l_hand, r_hand, spread=spread)


grey = S.materials("drinker")
cracked = C.material("drinker_crack", (0.4, 0.75, 1.0), rough=0.3, emit=1.6)


def petrify(limbs, trunk):
    """What it's made of from here on: flesh and rag, or stone."""
    g = globals()
    keep = petrify.__dict__.setdefault("was", {k: g[k] for k in ("ash", "ash_dark", "skull", "talon", "hollow", "soul", "soul_dim")} | {k: getattr(m, k) for k in ("bone", "bone_dark", "team", "tooth")})
    turn = {"ash": grey[1], "ash_dark": grey[0], "skull": grey[2], "talon": grey[3], "hollow": grey[3], "soul": cracked, "soul_dim": cracked, "bone": grey[2], "bone_dark": grey[0], "team": grey[1], "tooth": grey[2]}

    def use(stone):
        for k in keep:
            v = turn[k] if stone else keep[k]
            if k in ("bone", "bone_dark", "team", "tooth"):
                setattr(m, k, v)
            else:
                g[k] = v
    return (lambda: use(limbs)), (lambda: use(trunk))


def death_pose(t, facing=0):
    P.stand(body, hips, knees)
    up, pitch = P.keyframes([(0.0, 0.0, 0.12), (0.1, 0.5, -0.05), (0.2, 1.0, -0.22), (0.3, 1.08, -0.26), (1.0, 1.08, -0.26)], t)
    body.rotation_euler = (0, pitch, 0)
    limbs, trunk = petrify(t >= 0.24, t >= 0.32)
    whole = t < 0.55
    for s in (P.L, P.R):
        hips[s].location = (0, 0, -60)                        # (its own legs can't change; these can)
    if whole:
        shake = 0.012 * math.sin(t * 97) if t > 0.42 else 0.0
        body.location = (shake, -shake, 0)
        trunk()
        build_body(hunch=0.2 - 0.5 * up, jaw=1.0, glow=1.0 + 0.5 * up if t < 0.32 else 0.9, phase=t * 1.5, wind=0.2 + 0.3 * up)
        limbs()
        arms(V((0.24, 0.32, 0.43)).lerp(V((0.12, 0.62, 1.5)), up), V((0.24, -0.32, 0.43)).lerp(V((0.2, -0.56, 1.62)), up), spread=up)
        with b.rebuild("legs"), b.under(body):
            for s in (P.L, P.R):
                thigh(0.11 * s)
                shin(0.11 * s)
        with b.rebuild("cracks"), b.under(body):
            rng = __import__("random").Random(9)
            for k in range(int(15 * min(max((t - 0.34) / 0.18, 0.0), 1.0))):    # light, finding its way out
                at = V((rng.uniform(-0.05, 0.2), rng.uniform(-0.22, 0.22), rng.uniform(0.8, 1.22)))
                way = V((0.03, rng.uniform(-1, 1), rng.uniform(-1, 1))).normalized()
                at.x = 0.17 - 0.5 * at.y * at.y
                P.strand(b, cracked, [at, at + way * 0.06 + V((0, 0.02, 0)), at + way * 0.12 - V((0, 0.02, 0))], [0.007, 0.013, 0.007])
    else:
        body.location = (0, 0, -60)
        with b.rebuild("cracks"):
            pass
        with b.rebuild("bits"), b.under(b.ground):
            q = lambda x, y, z: V((x * math.cos(pitch) + z * math.sin(pitch), y, -x * math.sin(pitch) + z * math.cos(pitch)))
            pieces = [(q(0.05, 0.1, 1.05), (0.12, 0.1, 0.13), (0, 0.3, 1)), (q(0.05, -0.1, 1.0), (0.11, 0.12, 0.12), (0, -0.4, 1)), (q(0.0, 0.0, 0.85), (0.1, 0.12, 0.1), (0.2, 0, 1)), (q(-0.02, 0.02, 0.66), (0.09, 0.1, 0.09), (0, 0, 1)),
                      (q(0.18, 0.0, 1.27), (0.075, 0.08, 0.12), (1, 0, -0.3)), (q(0.33, 0.0, 1.22), (0.035, 0.045, 0.1), (1, 0, -0.3)), (q(-0.05, 0.12, 1.36), (0.03, 0.03, 0.11), (-1, 0.4, 0.5)), (q(-0.05, -0.12, 1.36), (0.03, 0.03, 0.11), (-1, -0.4, 0.5))]
            for s in (-1, 1):
                pieces += [(q(0.06, 0.3 * s, 1.15), (0.065, 0.065, 0.1), (0, s, 0.6)), (q(0.05, 0.46 * s, 1.24), (0.045, 0.045, 0.12), (0, s, 0.9)), (q(0.1, 0.56 * s, 1.4), (0.04, 0.045, 0.1), (0, 0.2 * s, 1)), (q(0.14, 0.6 * s, 1.55), (0.05, 0.05, 0.05), (0, 0, 1)),
                           (q(0.16, 0.56 * s, 1.68), (0.018, 0.018, 0.07), (0, 0.2, 1)), (q(0.16, 0.64 * s, 1.68), (0.018, 0.018, 0.07), (0, -0.2, 1)),
                           (V((0.04, 0.11 * s, 0.42)), (0.065, 0.065, 0.11), (0.3, 0, 1)), (V((0.0, 0.11 * s, 0.2)), (0.045, 0.045, 0.1), (-0.3, 0, 1)), (V((0.05, 0.11 * s, 0.04)), (0.04, 0.05, 0.09), (1, 0, 0.1))]
            for k in range(14):
                a = k * 2.4
                pieces.append((q(-0.13 + 0.05 * math.cos(a), 0.2 * math.sin(a), 0.5 + 0.055 * k), (0.045 + 0.014 * (k % 3), 0.06, 0.08), (0, math.sin(a), 1)))
            S.burst(b, grey, pieces, (t - 0.55) / 0.45, seed=3, throw=1.0)


death_pose.per_facing = True


stand_pose()
P.render(b, "souldrinker")
if "--still" in sys.argv:
    sys.exit(0)
print("WALK_STRIDE", P.walk_stride(HIP_Z))
P.render_anim(b, "souldrinker_walk", 8, walk_pose)
P.render_anim(b, "souldrinker_attack", 9, attack_pose)
P.render_anim(b, "souldrinker_attack2", 9, lambda t: attack_pose(t, 1))
P.render_anim(b, "souldrinker_leap", 5, leap_pose)
P.render_anim(b, "souldrinker_death", 12, death_pose)
print("DONE")
