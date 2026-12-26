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


SPAN = 3.2   # how many units across a frame is; a model that needs more room sets it (and its sprite_scale, to match)
LOOK = 0.95  # and how high up the camera looks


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


def genuflect(body, torso, hips, knees, k, bow, breath=0.0):
    """k: 0 on his feet, 1 down on his right knee. bow: how far his head and back are bent."""
    torso.rotation_euler = (0, 0.34 * bow + 0.08 * k, 0)
    body.rotation_euler = (0, 0.04 * k, 0)
    body.location = (0, 0, -0.012 - 0.43 * k + 0.004 * breath)
    hips[L].rotation_euler = (0.05, -0.22 - 1.22 * k, 0)
    knees[L].rotation_euler = (0, 0.2 + 1.24 * k, 0)
    hips[R].rotation_euler = (-0.05, 0.12 + 0.12 * k, 0)
    knees[R].rotation_euler = (0, 0.14 + 1.36 * k, 0)


def planted(waist, k, bow, grip=(0.52, -0.1, 1.24)):
    """For someone kneeling like that with his sword's point on the ground in front of him: where his hand is and which
    way the blade goes, as his torso sees it. grip: how far in front, to his left and up from the ground the hilt is."""
    lean = 0.34 * bow + 0.12 * k
    x, z = grip[0], grip[2] - (waist - 0.43 * k)
    c, s = math.cos(lean), math.sin(lean)
    return Vector((x * c - z * s, grip[1], x * s + z * c + waist)), Vector((s, 0.0, -c))


def grounded(p, down, spread=0.75):
    """Cloth on someone who's `down` lower than when it was cut: what would go through the ground lies out along it."""
    under = down + 0.04 - p.z
    if down <= 0.0 or under <= 0.0:
        return p
    r = max(math.hypot(p.x, p.y), 0.05)
    return Vector((p.x * (1 + spread * under / r), p.y * (1 + spread * under / r), down + 0.04 + 0.03 * math.sin(r * 23.0) * min(under * 4, 1)))


def strand(b, mat, pts, radii, tip=True):
    """A lock of hair, a pleat or a run of plate through pts, tapering through radii."""
    for i in range(len(pts) - 1):
        last = tip and i == len(pts) - 2
        if (pts[i + 1] - pts[i]).length < 1e-4:
            continue
        b.cone(mat, pts[i], pts[i + 1], radii[i], verts=8, radius2=0.004 if last else radii[i + 1], smooth=True)
        if not last:
            b.blob(mat, pts[i + 1], (radii[i + 1],) * 3)


def sheet(b, mat, verts, faces):
    """A thin surface from raw vertices and faces."""
    if hasattr(b, "sheet"):                              # art/soft/render.py, which needs no Blender
        return b.sheet(mat, verts, faces)
    import bpy
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    for sel in bpy.context.selected_objects:
        sel.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    o.modifiers.new("thick", "SOLIDIFY").thickness = 0.02
    return b._finish(o, mat, smooth=False)


# --- Falling over ---------------------------------------------------------------------------

def topple(b, facing, tip, back=True, lift=0.0, slide=0.4, aim=0.2, spin=0.0):
    """Tips the whole figure over about its feet by `tip` radians, in a direction fixed on the screen: to
    the side it faces, or (back) the other way, onto its back; and a little toward us by `aim`, so its
    feet end up pointing away and it reads as lying down. lift raises it once it's down (half as thick
    as it is); slide draws it back so a long body stays in the picture; spin turns it as it goes."""
    turn = facing * math.tau / C.DIRECTIONS
    right = math.cos(turn) > -0.01
    fall = turn + (-aim if right != back else math.pi + aim)
    c, s, cp, sp = math.cos(fall), math.sin(fall), math.cos(tip), math.sin(tip)
    m00, m10 = c * c * cp + s * s, c * s * (cp - 1.0)
    m20, m21, m22 = -sp * c, -sp * s, cp
    b.tumble.rotation_euler = (math.atan2(m21, m22), math.asin(max(-1.0, min(1.0, -m20))), math.atan2(m10, m00) + spin)
    down = min(abs(tip) / (math.pi / 2), 1.0)
    b.tumble.location = (-c * slide * sp, -s * slide * sp, lift * down * down)


def upright(b):
    b.tumble.location, b.tumble.rotation_euler = (0, 0, 0), (0, 0, 0)


# How a body goes down over a death: struck, its legs give, it hangs a moment on the way over, drops,
# bounces once and is still. (t, tip, how far the knees have gone)
DROP = [(0.0, 0.0, 0.0), (0.1, 0.12, 0.1), (0.24, 0.07, 0.75), (0.36, 0.22, 1.0), (0.48, 0.62, 0.9), (0.58, 1.18, 0.55),
        (0.66, 1.6, 0.3), (0.76, 1.43, 0.42), (0.86, 1.56, 0.3), (1.0, 1.55, 0.3)]


def give(hips, knees, body, hip_z, amount, split=0.35):
    """The knees going: both fold, one more than the other, and the body sinks onto them."""
    for s in hips:
        k = amount * (1.0 if s == L else 1.0 - split)
        hips[s].rotation_euler = (0, -0.75 * k, 0)
        knees[s].rotation_euler = (0, 1.45 * k, 0)
    body.location.z = -hip_z * 0.24 * amount


def drop(t):
    """(tip, how far its knees have gone, how far its arms are flung) for someone knocked down dead."""
    tip, gone = keyframes(DROP, t)
    fling = keyframes([(0.0, 0.0), (0.1, 0.55), (0.26, 0.3), (0.5, 0.9), (0.66, 1.2), (0.78, 0.85), (0.9, 1.0), (1.0, 1.0)], t)[0]
    return tip, gone, fling


def let_go(t, facing, grip, d, butt, tip, when=0.06, down=0.4, stands=1.0, out=0.6, along=0.0, thick=0.035, skew=0.3):
    """Something dropped, at t: (where its grip is, which way it points), in the unit's space but free of
    its body (build it under b.ground). It leaves the hand at `when` from `grip` pointing along d, and
    falls: pulled down faster and faster, tipping over about its foot, landing with one small bounce,
    lying flat beside the body. butt and tip are its length below and above the grip; stands above 1
    keeps it on end longer before it goes; out is how far to one side it lies and along how far toward
    the way it faced, on the screen; skew turns it so it never lies square to the body."""
    turn = facing * math.tau / C.DIRECTIONS
    c, s = math.cos(turn), math.sin(turn)

    def here(x, y):                                      # from the screen (right, away) to the unit's own space
        return Vector((x * c - y * s, x * s + y * c, 0.0))
    grip, d = Vector(grip), Vector(d).normalized()
    k = min(max((t - when) / down, 0.0), 1.0)
    away = grip.y * c - grip.x * s                       # is that hand on the far side of it?
    side = 1.0 if away > 0.15 else -1.0
    way = 1.0 if c > -0.01 else -1.0                     # it points the way the unit was facing, clear of its head
    rest = here(along * way, out * side * (1.2 if side > 0 else 1.05))
    flat = here(way * math.cos(skew), side * math.sin(skew) * -0.8)
    tilt = math.pi / 2 * min(k * 1.02, 1.0) ** (1.5 * stands)
    side_on = (flat - d * d.dot(flat)).normalized()
    after = min(max((t - when - down) / 0.22, 0.0), 1.0)
    if k >= 1.0:                                         # one bounce: the head comes up a little and drops
        now = (flat + Vector((0, 0, 0.13 * math.sin(math.pi * after)))).normalized()
    else:
        now = (d * math.cos(tilt) + side_on * math.sin(tilt)).lerp(flat, k ** 3).normalized()
    at = grip.lerp(rest, k * (2.0 - k) if stands <= 1.0 else k)
    z = grip.z + (thick - grip.z) * k * k + (0.05 * math.sin(math.pi * after) if k >= 1.0 else 0.0)
    if now.z > 0.0:
        z = max(z, thick + butt * now.z)                 # its foot is on the ground
    else:
        z = max(z, thick - tip * now.z)
    return Vector((at.x, at.y, z)), now


def whole(b):
    """Undoes warp and dissolve: call it before posing the next frame."""
    if getattr(b, "_whole", None) is not None:
        b.parts, b._whole = b._whole, None


def warp(b, about, wide, tall, turn, keep=()):
    """(art/soft/render.py only) Squeezes the finished figure about a point, and turns it: into a streak, or
    down to nothing. What hangs from the pivots in keep, or lies on b.ground, is left as it is."""
    import numpy as np
    b._whole = b.parts
    c, s = math.cos(turn), math.sin(turn)
    k = np.array([[c * wide, -s * wide, 0], [s * wide, c * wide, 0], [0, 0, tall]])
    at = np.array(tuple(about))
    m = np.eye(4)
    m[:3, :3], m[:3, 3] = k, at - k @ at
    b.root.rotation_euler = (0, 0, 0)
    out = []
    for part in b.parts:
        kind, mat, local, r0, r1, parent = part
        if parent is b.ground or any(parent is q for q in keep):
            out.append(part)
            continue
        w = m @ parent.world()
        out.append((kind, mat, np.stack([w[:3, :3] @ local[0] + w[:3, 3], w[:3, :3] @ local[1], w[:3, :3] @ local[2]]) if kind == 3 else w @ local, r0, r1, b.ground))
    b.parts = out


def dissolve(b, glow, line, band=0.22):
    """(art/soft/render.py only) Eats the finished figure away from the ground up: what's below `line` is gone,
    and what's just above it burns with glow. What lies on b.ground is left."""
    b._whole = b.parts
    b.root.rotation_euler = (0, 0, 0)
    out = []
    for i, part in enumerate(b.parts):
        kind, mat, local, r0, r1, parent = part
        if parent is not b.ground:
            w = parent.world()
            z = float(w[2, :3] @ (local[0] if kind == 3 else local[:3, 3]) + w[2, 3]) + 0.16 * math.sin(i * 12.9898)
            if z < line:
                continue
            if z < line + band:
                part = (kind, glow, local, r0, r1, parent)
        out.append(part)
    b.parts = out


def kneel(hips, knees, body, knee_z, amount):
    """Down onto the knees: the shins fold back under it."""
    stand(body, hips, knees)
    for s in hips:
        hips[s].rotation_euler = (0, -0.12 * amount * s, 0)
        knees[s].rotation_euler = (0, 1.5 * amount, 0)
    body.location.z = -(knee_z - 0.07) * amount


def roll_over(b, facing, angle, thick, axis_z=0.0, hop=0.0, slide=0.0):
    """Rolls a four-footed thing over sideways, about its own length, its feet going over toward the
    top of the picture. thick is half its thickness (what it rests on); axis_z is how high the line it
    turns about runs, if it isn't the ground."""
    side = 1.0 if math.cos(facing * math.tau / C.DIRECTIONS) > -0.01 else -1.0
    s, c = math.sin(angle), math.cos(angle)
    b.tumble.rotation_euler = (side * angle, 0, 0)
    if axis_z:                                     # turning about itself in the air
        y, z = side * s * axis_z, axis_z * (1.0 - c)
        z -= max(axis_z - thick, 0.0) * min(angle / 1.5, 1.0)
    else:
        y, z = side * s * (0.35 + slide), thick * s if angle < math.pi / 2 else thick * (1.0 - 1.35 * c)
    b.tumble.location = (0, y, z + hop)


def shrink(b, key, about, k):
    """Scales the parts just rebuilt under `key` about a point."""
    b.scale_group(key, about, k)


def render(b, name):
    upright(b)
    C.setup_stage(look_at=(0.0, 0.0, LOOK), ortho_scale=SPAN)
    C.render_unit(
        b, name,
        out_dir=os.path.join(ROOT, "assets", "units"),
        preview_dir=os.path.join(ROOT, "art", "previews"),
        tmp_dir=os.path.join(ROOT, "art", ".frames"),
    )


def render_anim(b, name, frames, pose, span=1.0, dirs=None):
    """span: how much of the pose's 0..1 the frames cover (below 1 to leave off a still ending). dirs: how many
    facings, if it isn't all of them (the type says so too: "death_dirs" in unit_types.gd)."""
    upright(b)

    def spanned(t, *facing):
        pose(t * span, *facing)
    spanned.per_facing = getattr(pose, "per_facing", False)
    C.render_animation(
        b, name, frames, spanned,
        out_dir=os.path.join(ROOT, "assets", "units"),
        preview_dir=os.path.join(ROOT, "art", "previews"),
        tmp_dir=os.path.join(ROOT, "art", ".frames"),
        **({"dirs": dirs} if dirs else {}))


def render_sheet(b, name, frames, pose, px, cols, facing):
    """An animation seen from one facing only, `cols` pictures to a row, px across, its last frame the pose's end (what
    art/soft/render.py calls shoot_sheet). Blender only."""
    np = C.np
    out, tmp = os.path.join(ROOT, "assets", "units"), os.path.join(ROOT, "art", ".frames", name + "_sheet.png")
    upright(b)
    sheets, saved = {}, {}
    for mode in ("color", "mask"):
        C._mask_mode(b, mode == "mask", saved)
        sheet = np.zeros(((frames + cols - 1) // cols * px, cols * px, 4), dtype=np.float32)
        for f in range(frames):
            pose(f / (frames - 1))
            b.root.rotation_euler = (0, 0, -facing * math.tau / C.DIRECTIONS)
            C._render(tmp, px)
            y, x = f // cols * px, f % cols * px
            sheet[y:y + px, x:x + px] = C._load(tmp)
        if mode == "mask":
            C._mask_mode(b, False, saved)
        sheets[mode] = sheet
    pose(0.0)
    team = sheets["color"].copy()
    team[..., 3] *= sheets["mask"][..., 0]
    C._save(sheets["color"], os.path.join(out, name + ".png"))
    C._save(team, os.path.join(out, name + "_team.png"))
