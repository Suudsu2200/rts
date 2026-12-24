"""Shared pieces for the fantasy infantry: materials and simple body parts.
Figures face +X with Z up and stand on Z = 0; +Y is the figure's left.
"""
import math
import os

from mathutils import Vector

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


def ik(shoulder, hand, upper, fore, pole):
    """Elbow position for an arm from `shoulder` to `hand` with these segment lengths, bending
    toward the `pole` direction. A hand out of reach just straightens the arm."""
    s, h, pole = Vector(shoulder), Vector(hand), Vector(pole)
    d = h - s
    dist = min(d.length, upper + fore - 1e-4)
    axis = d.normalized()
    along = (upper * upper - fore * fore + dist * dist) / (2.0 * dist)
    out = math.sqrt(max(upper * upper - along * along, 0.0))
    bend = (pole - axis * pole.dot(axis)).normalized()
    return s + axis * along + bend * out


def keyframes(keys, t):
    """Blends keyframes [(t, a, b, ...), ...] (t from 0 to 1, sorted) at t. Numbers and vectors are
    blended linearly; anything else is taken from the earlier key."""
    for k0, k1 in zip(keys, keys[1:]):
        if k0[0] <= t <= k1[0]:
            f = (t - k0[0]) / (k1[0] - k0[0])
            out = []
            for a, b in zip(k0[1:], k1[1:]):
                if isinstance(a, (int, float)):
                    out.append(a + (b - a) * f)
                elif isinstance(a, (tuple, Vector)):
                    out.append(Vector(a).lerp(Vector(b), f))
                else:
                    out.append(a)
            return out
    return list(keys[-1][1:])


def leg_rig(b, body, spread, hip_z, knee_z, thigh, shin):
    """Two legs hinged at hip and knee inside `body`. thigh(y) and shin(y) build each leg's parts
    in its standing position. Returns (hips, knees) keyed by side."""
    hips, knees = {}, {}
    for s in (L, R):
        y = spread * s
        hips[s] = b.pivot(f"hip{s}", (0.0, y, hip_z), parent=body)
        knees[s] = b.pivot(f"knee{s}", (0.0, y, knee_z), parent=hips[s])
        with b.under(hips[s]):
            thigh(y)
        with b.under(knees[s]):
            shin(y)
    return hips, knees


WALK_SWING, WALK_KNEE, WALK_TWIST = 0.42, 0.8, 0.06


def walk_stride(hip_z):
    """Ground covered by one walk cycle (two steps) for legs this long, in Blender units."""
    return 4.0 * hip_z * math.sin(WALK_SWING)


def walk_legs(body, hips, knees, hip_z, t):
    """Walk cycle pose at t: each leg swings either side of straight down, half a cycle apart; the
    swinging leg bends at the knee; the body drops so the planted foot stays on the ground and
    twists a little with the stride."""
    phase = t * math.tau
    for s, offset in ((L, 0.0), (R, math.pi)):
        a = phase + offset
        hips[s].rotation_euler = (0, -WALK_SWING * math.sin(a), 0)  # negative swings the foot forward
        knees[s].rotation_euler = (0, WALK_KNEE * max(0.0, math.cos(a)) ** 1.5, 0)
    body.location.z = -hip_z * (1.0 - math.cos(WALK_SWING * math.sin(phase)))
    body.rotation_euler = (0, 0, WALK_TWIST * math.sin(phase))


def stand(body, hips=None, knees=None):
    for joint in list((hips or {}).values()) + list((knees or {}).values()):
        joint.rotation_euler = (0, 0, 0)
    body.location = (0, 0, 0)
    body.rotation_euler = (0, 0, 0)


def render(b, name):
    C.setup_stage(look_at=(0.0, 0.0, 0.95), ortho_scale=3.2)
    C.render_unit(
        b, name,
        out_dir=os.path.join(ROOT, "assets", "units"),
        preview_dir=os.path.join(ROOT, "art", "previews"),
        tmp_dir=os.path.join(ROOT, "art", ".frames"),
    )


def render_anim(b, name, frames, pose, span=1.0):
    """span: how much of the pose's 0..1 the frames cover (below 1 to leave off a still ending)."""
    def spanned(t, *facing):
        pose(t * span, *facing)
    spanned.per_facing = getattr(pose, "per_facing", False)
    C.render_animation(
        b, name, frames, spanned,
        out_dir=os.path.join(ROOT, "assets", "units"),
        preview_dir=os.path.join(ROOT, "art", "previews"),
        tmp_dir=os.path.join(ROOT, "art", ".frames"),
    )
