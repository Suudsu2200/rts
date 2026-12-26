"""Buildings and mineral fields, rendered from the units' camera (ELEVATION degrees up, the same
key, fill and rim lights) so they sit in the same world as the units and the forest.

  hq        a stone keep: a hall with a timber upper floor, a square tower with a pyramid roof and
            flag behind, round corner towers in front, banners by the door, on a cobbled square
  depot     a timber granary on a stone base, sacks and barrels by the door, on packed dirt
  barracks  a long hall with shields on the wall, and a fenced training yard in front with
            practice dummies, an archery target, a weapon rack and a banner
  tower     the Wizard's Tower: a tall tapering stone tower under a team-coloured spire, violet
            light in its windows, an arcane orb floating over the tip, a stair turret at its
            side, and standing rune stones and a brazier of violet fire before the door
  armory    a forge hall under a team roof with a tall stone chimney, an open smithy shed with
            glowing coals and bellows, and a yard with an anvil, an armor stand, a team shield,
            a weapon rack and a quench trough
  watchtower  a defensive tower: a tapering stone shaft with arrow slits and a team banner, a
            wooden fighting platform with shooting slits on top under a team roof and flag,
            a door, a torch and a crate of arrows at its foot
  crystal   glowing blue crystal clusters on rock, CRYSTAL_VARIANTS layouts, each in three sizes
            (crystal_<v>_<s>, s = 0 full .. 2 nearly mined out)

One Blender unit is 18 world px (as for units and trees). A building's footprint (cells of 40 px)
is centred on the origin, and since the game draws the ground unsquashed, the footprint is
W wide and W / sin(ELEVATION) deep in Blender, so it covers its square of cells on screen.

Every building gets <name>.png (colour, with its ground pad and its shadow on the ground baked in),
<name>_team.png (the team-coloured parts: roofs, banners, flags, shields; the game modulates it by
the team colour) and <name>_flash.png (a white silhouette for the hit flash), plus three
construction stages <name>_build<k>.png (k = 0..2: walls rising inside scaffolding) with their
own _team and _flash layers. Crystals get only the colour sprite.

Shadows: the forest draws its shadows offset down and to the right (forest.gd SHADOW_OFFSET), so
the ground shadow here comes from a separate sun that throws them the same way. The model is
lit by the usual lights; the pad and the shadow are rendered in passes with the model as a holdout.

Sprites are cropped to what they show; assets/buildings/sprite_info.gd records, per sprite, the
texture pixel where the footprint centre lands, at PX_PER_UNIT texture px per Blender unit.

Render from the repo root (Blender 3.0+):
    blender -b --python art/blender/buildings.py
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common as C  # noqa: E402

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "assets", "buildings")
PREVIEW = os.path.join(ROOT, "art", "previews")
TMP = os.path.join(ROOT, "art", ".frames")
PX_PER_UNIT = 40          # texture px per Blender unit (the game draws 18 px per unit)
UNIT_PX = 18.0
CELL = 40.0 / UNIT_PX     # one map cell in Blender units
SIN_E = math.sin(math.radians(C.ELEVATION))
COS_E = math.cos(math.radians(C.ELEVATION))
SHADOW_ALPHA = 0.42
SHADOW_SUN_ELEVATION = 52.0
CRYSTAL_VARIANTS = 3
STAGE_CUTS = (0.1, 0.42, 0.72)  # construction stages: walls cut off at this fraction of the height


def footprint(cells):
    """(width, depth) of a footprint of cells x cells in Blender units."""
    w = cells * CELL
    footprint.last = (w, w / SIN_E)
    return footprint.last


def _noise(x, y, seed):
    """Smooth noise over the plane, about -1..1."""
    i, j = np.floor(x).astype(int), np.floor(y).astype(int)
    u, v = x - i, y - j
    u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)

    def at(a, b):
        h = np.sin(a * 127.1 + b * 311.7 + seed * 74.7) * 43758.5453
        return (h - np.floor(h)) * 2 - 1
    return (at(i, j) * (1 - u) + at(i + 1, j) * u) * (1 - v) + (at(i, j + 1) * (1 - u) + at(i + 1, j + 1) * u) * v


def wear_edges(pad, anchor):
    """The ground a building stands on, worn away unevenly toward the edges of its footprint, so it runs
    out into whatever terrain is under it instead of ending in a square."""
    w, d = footprint.last
    row, col = np.mgrid[0:pad.shape[0], 0:pad.shape[1]].astype(np.float32)
    x, y = (col + 0.5 - anchor[0]) / PX_PER_UNIT, (anchor[1] - row - 0.5) / PX_PER_UNIT / SIN_E
    r = 0.36 * w                                             # well rounded at the corners
    qx, qy = np.abs(x) - (w / 2 - r), (np.abs(y) - (d / 2 - r))
    inside = r - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    seed = round(w * 10)
    wander = 0.62 * _noise(x * 1.15, y * 1.15, seed) + 0.38 * _noise(x * 2.7, y * 2.7, seed + 1)
    ragged = 0.6 * _noise(x * 7.5, y * 7.5, seed + 2) + 0.4 * _noise(x * 17.0, y * 17.0, seed + 3)
    t = np.clip((inside - 0.4 + 0.3 * wander + 0.17 * ragged) / 0.4 + 0.5, 0, 1) * np.clip((inside - 0.03) / 0.28, 0, 1)
    out = pad.copy()
    out[..., 3] *= t * t * (3 - 2 * t)
    return out


# ---------------------------------------------------------------- materials

def _coords(nt, axes):
    """A 2D texture vector from object coordinates: axes 'x+y,z' (walls), 'x,z' (roofs along x)
    or 'x,y' (the ground)."""
    coord = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(coord.outputs["Object"], sep.inputs[0])
    comb = nt.nodes.new("ShaderNodeCombineXYZ")
    u, v = axes.split(",")
    if u == "x+y":
        add = nt.nodes.new("ShaderNodeMath")
        add.operation = "ADD"
        nt.links.new(sep.outputs["X"], add.inputs[0])
        nt.links.new(sep.outputs["Y"], add.inputs[1])
        nt.links.new(add.outputs[0], comb.inputs["X"])
    else:
        nt.links.new(sep.outputs[u.upper()], comb.inputs["X"])
    nt.links.new(sep.outputs[v.upper()], comb.inputs["Y"])
    return comb.outputs[0], coord.outputs["Object"]


def _weathered(nt, color_out, obj_coord, amount=0.3, scale=3.0):
    """Multiplies a colour by broad noise, so surfaces aren't flat."""
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = scale
    noise.inputs["Detail"].default_value = 6.0
    nt.links.new(obj_coord, noise.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (1 - amount, 1 - amount, 1 - amount, 1)
    ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
    nt.links.new(noise.outputs["Fac"], ramp.inputs["Fac"])
    mul = nt.nodes.new("ShaderNodeMixRGB")
    mul.blend_type = "MULTIPLY"
    mul.inputs["Fac"].default_value = 1.0
    nt.links.new(color_out, mul.inputs["Color1"])
    nt.links.new(ramp.outputs["Color"], mul.inputs["Color2"])
    return mul.outputs[0]


def bricks(name, c1, c2, mortar, brick_w, row_h, axes="x+y,z", mortar_size=0.02, bump=0.5,
           rough=0.85, team=False, weather=0.3):
    """Masonry, planks or roof tiles: a brick texture in world-sized bricks, with bump."""
    m = C.material(name, c1, rough=rough, team=team)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Specular"].default_value = 0.2
    vec, obj = _coords(nt, axes)
    br = nt.nodes.new("ShaderNodeTexBrick")
    br.inputs["Scale"].default_value = 1.0
    br.inputs["Brick Width"].default_value = brick_w
    br.inputs["Row Height"].default_value = row_h
    br.inputs["Mortar Size"].default_value = mortar_size
    br.inputs["Mortar Smooth"].default_value = 0.3
    br.inputs["Color1"].default_value = (*c1, 1)
    br.inputs["Color2"].default_value = (*c2, 1)
    br.inputs["Mortar"].default_value = (*mortar, 1)
    nt.links.new(vec, br.inputs["Vector"])
    nt.links.new(_weathered(nt, br.outputs["Color"], obj, weather), bsdf.inputs["Base Color"])
    b = nt.nodes.new("ShaderNodeBump")
    b.invert = True
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.03
    nt.links.new(br.outputs["Fac"], b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def rough_surface(name, dark, light, scale=8.0, bump=0.4, rough=0.85, voronoi=False, team=False):
    """Plaster, dirt, straw, rock: two colours mixed by noise (or Voronoi cells), with bump."""
    m = C.material(name, light, rough=rough, team=team)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Specular"].default_value = 0.2
    coord = nt.nodes.new("ShaderNodeTexCoord")
    if voronoi:
        tex = nt.nodes.new("ShaderNodeTexVoronoi")
        tex.inputs["Scale"].default_value = scale
        fac = tex.outputs["Distance"]
    else:
        tex = nt.nodes.new("ShaderNodeTexNoise")
        tex.inputs["Scale"].default_value = scale
        tex.inputs["Detail"].default_value = 8.0
        fac = tex.outputs["Fac"]
    nt.links.new(coord.outputs["Object"], tex.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*dark, 1)
    ramp.color_ramp.elements[1].color = (*light, 1)
    nt.links.new(fac, ramp.inputs["Fac"])
    nt.links.new(_weathered(nt, ramp.outputs["Color"], coord.outputs["Object"], 0.25, 1.5), bsdf.inputs["Base Color"])
    b = nt.nodes.new("ShaderNodeBump")
    b.inputs["Strength"].default_value = bump
    b.inputs["Distance"].default_value = 0.04
    nt.links.new(fac, b.inputs["Height"])
    nt.links.new(b.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def crystal_material():
    """Deep blue glassy crystal that glows brighter toward its edges."""
    m = C.material("crystal", (0.02, 0.18, 0.6), metal=0.0, rough=0.08)
    nt = m.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Specular"].default_value = 0.9
    lw = nt.nodes.new("ShaderNodeLayerWeight")
    lw.inputs["Blend"].default_value = 0.45
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.02, 0.16, 0.55, 1)
    ramp.color_ramp.elements[1].color = (0.35, 0.85, 1.0, 1)
    nt.links.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], bsdf.inputs["Emission"])
    bsdf.inputs["Emission Strength"].default_value = 1.1
    return m


class Mats:
    def __init__(self):
        self.stone = bricks("stone", (0.24, 0.22, 0.19), (0.16, 0.15, 0.13), (0.07, 0.065, 0.06), 0.42, 0.21)
        self.dark_stone = bricks("dark_stone", (0.15, 0.14, 0.13), (0.10, 0.095, 0.09), (0.05, 0.05, 0.045), 0.42, 0.21)
        self.cobble = bricks("cobble", (0.17, 0.16, 0.14), (0.11, 0.105, 0.095), (0.05, 0.045, 0.04), 0.32, 0.24,
                             axes="x,y", mortar_size=0.035, bump=0.8, weather=0.35)
        self.planks = bricks("planks", (0.22, 0.12, 0.05), (0.16, 0.085, 0.035), (0.05, 0.03, 0.015), 1.6, 0.14,
                             mortar_size=0.012, bump=0.4, weather=0.3)
        self.roof = bricks("roof", (0.42, 0.42, 0.42), (0.3, 0.3, 0.3), (0.1, 0.1, 0.1), 0.2, 0.1,
                           axes="x,z", mortar_size=0.018, bump=0.7, rough=0.7, team=True, weather=0.2)
        self.roof_y = bricks("roof_y", (0.42, 0.42, 0.42), (0.3, 0.3, 0.3), (0.1, 0.1, 0.1), 0.2, 0.1,
                             axes="y,z", mortar_size=0.018, bump=0.7, rough=0.7, team=True, weather=0.2)
        self.planks_floor = bricks("planks_floor", (0.12, 0.07, 0.03), (0.09, 0.05, 0.022), (0.03, 0.02, 0.01), 1.2, 0.18,
                                   axes="x,y", mortar_size=0.015, bump=0.4)
        self.plaster = rough_surface("plaster", (0.42, 0.37, 0.28), (0.56, 0.5, 0.39), scale=6.0, bump=0.25)
        self.dirt = rough_surface("dirt", (0.07, 0.045, 0.025), (0.15, 0.1, 0.055), scale=5.0, bump=0.6)
        self.straw = rough_surface("straw", (0.32, 0.22, 0.07), (0.6, 0.45, 0.17), scale=40.0, bump=0.5)
        self.rock = rough_surface("rock", (0.05, 0.05, 0.048), (0.17, 0.16, 0.145), scale=4.0, bump=0.9, voronoi=True)
        self.timber = C.material("timber", (0.07, 0.04, 0.02), rough=0.8)
        self.wood = C.material("wood", (0.3, 0.17, 0.07), rough=0.75)
        self.fresh_wood = C.material("fresh_wood", (0.45, 0.29, 0.13), rough=0.8)
        self.iron = C.material("iron", (0.2, 0.2, 0.21), metal=1.0, rough=0.5)
        self.gold = C.material("gold", (1.0, 0.74, 0.3), metal=1.0, rough=0.3)
        self.window = C.material("window", (0.012, 0.012, 0.015), rough=0.3)
        self.linen = C.material("linen", (0.55, 0.48, 0.36), rough=0.9)
        self.white = C.material("paint_white", (0.75, 0.72, 0.65), rough=0.8)
        self.red = C.material("paint_red", (0.55, 0.05, 0.03), rough=0.8)
        self.flame = C.material("flame", (1.0, 0.45, 0.08), emit=6.0)
        self.banner = C.material("banner", (1, 1, 1), rough=0.85, team=True)
        self.crystal = crystal_material()
        self.arcane = C.material("arcane", (0.28, 0.06, 1.0), emit=1.1)   # the mage's violet light
        self.arcane_dim = C.material("arcane_dim", (0.2, 0.05, 0.7), emit=0.55)
        self.coals = C.material("coals", (0.9, 0.22, 0.03), emit=0.9)
        self.water = C.material("water", (0.03, 0.06, 0.08), rough=0.1)
        self.steel = C.material("steel", (0.6, 0.62, 0.66), metal=1.0, rough=0.4)
        self.bone = C.material("bone", (0.72, 0.66, 0.52), rough=0.6)
        self.pale_stone = bricks("pale_stone", (0.4, 0.37, 0.31), (0.31, 0.285, 0.24), (0.15, 0.14, 0.12), 0.34, 0.17, mortar_size=0.012, bump=0.35)
        self.skin = C.material("skin", (0.62, 0.38, 0.26), rough=0.6)
        self.gateway = C.material("gateway", (0.03, 0.026, 0.024), rough=1.0)
        self.candle = C.material("candlelight", (1.0, 0.6, 0.2), emit=1.6)
        self.shake = bricks("shake", (0.17, 0.1, 0.055), (0.11, 0.062, 0.034), (0.03, 0.018, 0.01), 0.17, 0.1, axes="x,z", mortar_size=0.014, bump=0.8, weather=0.35)
        self.shake_y = bricks("shake_y", (0.17, 0.1, 0.055), (0.11, 0.062, 0.034), (0.03, 0.018, 0.01), 0.17, 0.1, axes="y,z", mortar_size=0.014, bump=0.8, weather=0.35)
        self.thatch = rough_surface("thatch", (0.2, 0.13, 0.045), (0.46, 0.33, 0.13), scale=26.0, bump=0.9)
        self.copper = rough_surface("copper", (0.07, 0.24, 0.19), (0.17, 0.43, 0.34), scale=5.0, bump=0.25)
        self.copper_rib = C.material("copper_rib", (0.05, 0.16, 0.13), rough=0.6)
        self.redbrick = bricks("redbrick", (0.27, 0.1, 0.06), (0.18, 0.065, 0.042), (0.12, 0.1, 0.085), 0.24, 0.11, mortar_size=0.012, bump=0.5, weather=0.3)
        self.turf = rough_surface("turf", (0.022, 0.05, 0.012), (0.075, 0.13, 0.035), scale=6.0, bump=0.6)
        self.sand = rough_surface("sand", (0.24, 0.17, 0.09), (0.4, 0.3, 0.17), scale=7.0, bump=0.4)
        self.soot = C.material("soot", (0.02, 0.018, 0.017), rough=0.95)
        self.hide = C.material("horsehide", (0.2, 0.09, 0.04), rough=0.7)
        self.mane = C.material("horsemane", (0.03, 0.018, 0.012), rough=0.85)
        self.scale_ = C.material("saurian", (0.42, 0.07, 0.03), rough=0.5)
        self.brass = C.material("brass", (0.85, 0.55, 0.2), metal=1.0, rough=0.35)
        self.leaves = rough_surface("leaves", (0.02, 0.05, 0.012), (0.07, 0.16, 0.035), scale=9.0, bump=1.2)
        self.leaves_light = rough_surface("leaves_light", (0.04, 0.09, 0.02), (0.12, 0.23, 0.05), scale=9.0, bump=1.2)


# ---------------------------------------------------------------- parts

def mesh(b, mat, verts, faces, loc=(0, 0, 0), rot=(0, 0, 0), bevel=0.0, smooth=False):
    """A part from raw vertices and faces (normals fixed outward), added through the Builder."""
    me = bpy.data.meshes.new("part")
    me.from_pydata([tuple(v) for v in verts], [], faces)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new("part", me)
    bpy.context.scene.collection.objects.link(o)
    o.location = loc
    o.rotation_euler = rot
    for s in bpy.context.selected_objects:
        s.select_set(False)
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    return b._finish(o, mat, bevel, smooth)


def prism(b, mat, center, length, depth, rise, axis="x"):
    """A triangular prism (a gable end or a whole roof block), base at center, ridge `rise` above."""
    cx, cy, cz = center
    if axis == "x":
        L, D = length / 2, depth / 2
        v = [(-L, -D, 0), (L, -D, 0), (L, D, 0), (-L, D, 0), (-L, 0, rise), (L, 0, rise)]
    else:
        L, D = length / 2, depth / 2
        v = [(-D, -L, 0), (-D, L, 0), (D, L, 0), (D, -L, 0), (0, -L, rise), (0, L, rise)]
    v = [(x + cx, y + cy, z + cz) for x, y, z in v]
    return mesh(b, mat, v, [[0, 3, 2, 1], [0, 1, 5, 4], [2, 3, 4, 5], [3, 0, 4], [1, 2, 5]])


def gable_roof(b, m, center, length, depth, rise, overhang=0.2, thick=0.12, gable_mat=None):
    """A pitched roof along x on walls `length` x `depth` whose tops are at center.z: gable
    triangles of `gable_mat` and two tiled slabs overhanging the walls, plus a ridge beam."""
    cx, cy, z0 = center
    if gable_mat is not None:
        prism(b, gable_mat, (cx, cy, z0), length - 0.04, depth - 0.04, rise)
    half = depth / 2
    a = math.atan2(rise, half)
    slope = math.hypot(rise, half) + overhang
    for s in (-1, 1):
        # Midpoint of the slab, half its length down the slope from the ridge, pushed out by half its thickness.
        my = cy + s * (slope / 2) * math.cos(a)
        mz = z0 + rise - (slope / 2) * math.sin(a)
        ny, nz = s * math.sin(a), math.cos(a)
        b.box(m.roof, (cx, my + ny * thick / 2, mz + nz * thick / 2), (length + 2 * overhang, slope, thick),
              bevel=0.02, rot=(s * -a, 0, 0))
    b.rod(m.timber, (cx - length / 2 - overhang - 0.02, cy, z0 + rise + thick * 0.9),
          (cx + length / 2 + overhang + 0.02, cy, z0 + rise + thick * 0.9), thick * 0.7, verts=8)


def courses(b, mat, center, length, depth, rise, axis="x", over=0.18, rows=7, gable=None, ridge=None, trim=None, finial=None):
    """A pitched roof laid in lapped courses, so each row of tiles casts its own shadow. The ridge runs
    along `axis`; gable fills the ends, ridge caps the top, trim edges the ends."""
    cx, cy, z0 = center
    ax = Vector((1, 0, 0)) if axis == "x" else Vector((0, 1, 0))
    out = Vector((0, 1, 0)) if axis == "x" else Vector((1, 0, 0))
    c = Vector((cx, cy, 0))
    if gable is not None:
        prism(b, gable, (cx, cy, z0), length - 0.03, depth - 0.03, rise, axis)
    half = depth / 2
    a = math.atan2(rise, half)
    reach = half + over * math.cos(a)
    step = reach / rows / math.cos(a)
    for s in (-1, 1):
        for q in range(rows):
            d = reach * (1 - (q + 0.5) / rows)
            at = c + out * (s * d) + Vector((0, 0, z0 + rise * (1 - d / half) + 0.045))
            tilt = a - 0.1
            dims = (length + 2 * over + (0.03 if q % 2 else 0.0), step * 1.3, 0.06) if axis == "x" else (step * 1.3, length + 2 * over + (0.03 if q % 2 else 0.0), 0.06)
            b.box(mat, at, dims, bevel=0.012, rot=(-s * tilt, 0, 0) if axis == "x" else (0, s * tilt, 0))
        if trim is not None:                                                 # bargeboards
            for e in (-1, 1):
                end = c + ax * (e * (length / 2 + over + 0.02))
                b.rod(trim, end + out * (s * reach) + Vector((0, 0, z0 + rise * (1 - reach / half) + 0.03)), end + Vector((0, 0, z0 + rise + 0.07)), 0.05, verts=8)
    top = z0 + rise + 0.08
    if ridge is not None:
        n = max(3, round((length + 2 * over) / 0.24))
        for q in range(n):
            f = (q + 0.5) / n - 0.5
            p = c + ax * (f * (length + 2 * over)) + Vector((0, 0, top))
            b.rod(ridge, p - ax * 0.125, p + ax * 0.115, 0.075 if q % 2 else 0.066, verts=10)
    if finial is not None:
        for e in (-1, 1):
            p = c + ax * (e * (length / 2 + over)) + Vector((0, 0, top))
            b.cone(finial, p, p + Vector((0, 0, 0.3)), 0.045, verts=8)
            b.blob(finial, p + Vector((0, 0, 0.12)), (0.06, 0.06, 0.06))


def thatched(b, m, center, length, depth, rise, over=0.22):
    """A deep roof of thatch along x, ragged at the eaves, tied down along the ridge."""
    cx, cy, z0 = center
    prism(b, m.planks, (cx, cy, z0), length - 0.05, depth - 0.05, rise)
    half = depth / 2
    a = math.atan2(rise, half)
    rng = random.Random(int(cx * 10) + 5)
    for s in (-1, 1):
        for q in range(5):
            d = (half + over) * (1 - (q + 0.5) / 5)
            b.box(m.thatch, (cx, cy + s * d, z0 + rise * (1 - d / half) + 0.09), (length + 2 * over, (half + over) / 5 / math.cos(a) * 1.35, 0.17), bevel=0.06, rot=(-s * (a - 0.12), 0, 0))
        n = round((length + 2 * over) / 0.11)
        for q in range(n):                                                   # the eaves, straw by straw
            x = cx - length / 2 - over + (length + 2 * over) * (q + 0.5) / n
            d = half + over
            p = Vector((x, cy + s * d * 0.97, z0 + rise * (1 - d / half) + 0.08))
            b.cone(m.thatch, p, p + Vector((rng.uniform(-0.04, 0.04), s * 0.1, -rng.uniform(0.12, 0.2))), 0.06, verts=6)
    b.rod(m.thatch, (cx - length / 2 - over, cy, z0 + rise + 0.12), (cx + length / 2 + over, cy, z0 + rise + 0.12), 0.14, verts=12)
    for q in range(round(length / 0.35)):
        x = cx - length / 2 + 0.17 + q * 0.35
        for s in (-1, 1):
            b.rod(m.wood, (x, cy, z0 + rise + 0.27), (x + 0.17 * s, cy + 0.28 * s, z0 + rise + 0.1), 0.018, verts=5)


def quoins(b, mat, x, y, z0, z1, w=0.2):
    """Dressed stones up a corner, long and short."""
    n = max(2, round((z1 - z0) / 0.19))
    for k in range(n):
        d = (w * 1.35, w * 0.8) if k % 2 else (w * 0.8, w * 1.35)
        b.box(mat, (x, y, z0 + (k + 0.5) * (z1 - z0) / n), (*d, (z1 - z0) / n * 0.93), bevel=0.015)


def half_timber(b, m, x0, x1, y, z0, z1, bays):
    """A plastered storey's oak frame, braced corner to corner, on a wall facing us."""
    timber_frame(b, m, x0, x1, y, z0, z1, [x0 + (x1 - x0) * k / bays for k in range(bays + 1)])
    for k in range(bays):
        u, v = x0 + (x1 - x0) * k / bays, x0 + (x1 - x0) * (k + 1) / bays
        if k % 2 == 0:
            u, v = v, u
        b.rod(m.timber, (u, y, z0 + 0.08), ((u + v) / 2, y, z1 - 0.08), 0.034, verts=6)


def dormer(b, m, x, y, z, w=0.55, tiles=None):
    """A window standing up out of a roof, with a little roof of its own."""
    b.box(m.plaster, (x, y + 0.25, z), (w, 0.6, 0.52), bevel=0.01)
    b.box(m.timber, (x, y - 0.06, z - 0.24), (w + 0.08, 0.06, 0.06), bevel=0.01)
    for e in (-1, 1):
        b.box(m.timber, (x + e * w / 2, y - 0.05, z), (0.07, 0.06, 0.52), bevel=0.01)
    lit_window(b, m, x, y - 0.07, z - 0.02, w=0.17, h=0.24)
    courses(b, tiles or m.roof_y, (x, y + 0.22, z + 0.26), 0.62, w + 0.02, 0.3, axis="y", over=0.09, rows=3, gable=m.plaster, ridge=m.timber)


def chimney(b, m, x, y, z0, z1, w=0.36, mat=None):
    b.box(mat or m.redbrick, (x, y, (z0 + z1) / 2), (w, w, z1 - z0), bevel=0.02)
    b.box(m.dark_stone, (x, y, z1), (w + 0.12, w + 0.12, 0.1), bevel=0.02)
    for e in (-1, 1):
        b.rod(m.redbrick, (x + e * w * 0.22, y, z1), (x + e * w * 0.22, y, z1 + 0.2), w * 0.17, verts=10)
        b.rod(m.soot, (x + e * w * 0.22, y, z1 + 0.19), (x + e * w * 0.22, y, z1 + 0.21), w * 0.12, verts=10)


def tuft(b, m, x, y, seed=0, size=0.16):
    rng = random.Random(seed)
    for q in range(6):
        a = q * 1.05 + rng.uniform(-0.3, 0.3)
        b.cone(m.leaves_light if q % 2 else m.leaves, (x, y, 0.03), (x + size * 0.7 * math.cos(a), y + size * 0.6 * math.sin(a), size * rng.uniform(0.8, 1.4)), 0.035, verts=5)


def yard(b, m, W, D, seed, clear, tufts=26, stones=16):
    """What gathers round a working building: grass at the edges, pebbles, a few flowers."""
    rng = random.Random(seed)
    n = 0
    for k in range(500):
        x, y = rng.uniform(-0.47, 0.47) * W, rng.uniform(-0.47, 0.47) * D
        if clear(x, y):
            continue
        edge = max(abs(x) / (0.47 * W), abs(y) / (0.47 * D))
        if n < tufts:
            if edge > 0.62:
                tuft(b, m, x, y, seed + k, rng.uniform(0.12, 0.22))
                if n % 5 == 0:
                    b.blob(m.white if n % 2 else m.gold, (x + 0.05, y - 0.04, 0.17), (0.035, 0.035, 0.028))
                n += 1
        elif n < tufts + stones:
            q = rng.uniform(0.04, 0.1)
            b.blob(m.rock, (x, y, 0.05), (q, q * 0.8, q * 0.6), rot=(0, 0, k))
            n += 1
        else:
            break


def standard(b, m, x, y, h=2.6, w=0.5, long=1.15, tilt=0.0):
    """A war banner on a tall pole: a crossbar, a long swallow-tailed cloth in the team colour."""
    top = Vector((x + tilt * h, y, h))
    b.rod(m.wood, (x, y, 0), top, 0.04, verts=8)
    b.cone(m.gold, top, top + Vector((0, 0, 0.26)), 0.055, verts=8)
    b.rod(m.wood, top + Vector((-w / 2 - 0.06, -0.05, -0.12)), top + Vector((w / 2 + 0.06, -0.05, -0.12)), 0.026, verts=8)
    for q in range(5):                                                       # it hangs in folds
        z = h - 0.14 - long * (q + 0.5) / 5
        b.box(m.banner, (top.x, y - 0.07 - 0.035 * math.sin(q * 1.7), z), (w * (1 - 0.03 * q), 0.035, long / 5 * 1.08), bevel=0.01, rot=(0.16 * math.cos(q * 1.7), 0, 0))
    for e in (-1, 1):
        b.cone(m.banner, (top.x + e * w * 0.24, y - 0.08, h - 0.12 - long), (top.x + e * w * 0.36, y - 0.09, h - 0.12 - long - 0.28), w * 0.23, verts=4)
    b.blob(m.gold, (top.x, y - 0.125, h - 0.12 - long * 0.42), (w * 0.2, 0.025, w * 0.2))


def soldier(b, m, x, y, look, k, strike=0.0, guard=0.0, lean=0.0, mat=None):
    """One of the garrison, about a unit high when k is 1. look is the way he faces; strike 0 has the sword
    back over his shoulder, 1 has it home; guard brings the shield up."""
    c, s = math.cos(look), math.sin(look)

    def on(f, l, z):                                                         # ahead, to his left, up
        return Vector((x + (f * c - l * s) * k, y + (f * s + l * c) * k, z * k))
    cloth = mat or m.banner
    for e in (-1, 1):
        step = 0.1 * e
        b.rod(m.timber, on(step, 0.075 * e, 0.03), on(0.0, 0.065 * e, 0.42), 0.055 * k, verts=9)
        b.blob(m.timber, on(step + 0.05, 0.075 * e, 0.035), (0.085 * k, 0.06 * k, 0.045 * k), rot=(0, 0, look))
    b.cone(cloth, on(0, 0, 0.3), on(lean, 0, 0.74), 0.17 * k, verts=14, radius2=0.135 * k, smooth=True)
    b.blob(m.steel, on(lean, 0, 0.74), (0.13 * k, 0.17 * k, 0.09 * k), rot=(0, 0, look))
    b.blob(m.skin, on(lean * 1.35 + 0.015, 0, 0.92), (0.085 * k,) * 3)
    b.blob(m.steel, on(lean * 1.35 - 0.005, 0, 0.965), (0.1 * k, 0.1 * k, 0.085 * k))
    b.blob(cloth, on(lean * 1.35 - 0.05, 0, 1.06), (0.09 * k, 0.03 * k, 0.045 * k), rot=(0, 0, look))
    # The shield, on his left arm.
    sh = on(lean + 0.17 + 0.09 * guard, 0.17 - 0.1 * guard, 0.6 + 0.14 * guard)
    b.rod(m.timber, on(lean, 0.16, 0.73), sh, 0.04 * k, verts=8)
    d = Vector((c, s, 0.12)).normalized()
    b.rod(cloth, sh, sh + d * 0.045 * k, 0.17 * k, verts=18)
    b.blob(m.steel, sh + d * 0.05 * k, (0.05 * k,) * 3)
    # The sword arm.
    q = strike
    hand = on(lean - 0.12 + 0.42 * q, -0.2 + 0.14 * q, 1.0 - 0.36 * q)
    b.rod(m.steel, on(lean, -0.17, 0.74), hand, 0.042 * k, verts=8)
    b.blob(m.skin, hand, (0.045 * k,) * 3)
    f, z = -0.75 + 1.65 * q, 0.75 - 0.95 * q * q
    blade = Vector((f * c - 0.25 * q * -s, f * s + 0.25 * q * c, z)).normalized()
    b.rod(m.steel, hand, hand + blade * 0.5 * k, 0.02 * k, verts=6)
    b.rod(m.gold, hand + blade * 0.05 * k - Vector((-s, c, 0)) * 0.06 * k, hand + blade * 0.05 * k + Vector((-s, c, 0)) * 0.06 * k, 0.015 * k, verts=6)


def perched_hawk(b, m, x, y, z, nod=0.0, k=1.0):
    """A Grey Hawk on a block perch, looking out at us over the half-door. nod dips its head (or, below 0, lifts its wings)."""
    grey, dark = C.material("mews_grey", (0.27, 0.3, 0.36), rough=0.8), C.material("mews_dark", (0.09, 0.1, 0.13), rough=0.8)
    pale, bill = C.material("mews_pale", (0.62, 0.65, 0.69), rough=0.85), C.material("mews_bill", (0.85, 0.55, 0.06), rough=0.5)

    def on(u, v, w):
        return Vector((x + u * k, y + v * k, z + w * k))
    dip, up = max(nod, 0.0), max(-nod, 0.0)
    b.rod(m.wood, on(-0.26, 0.0, -0.2), on(0.26, 0.0, -0.2), 0.04 * k, verts=8)
    b.blob(grey, on(0, 0.05, 0.06), (0.15 * k, 0.15 * k, 0.24 * k))
    for q in range(12):                                                     # its barred breast
        u, w = 0.075 * ((q % 3) - 1) + 0.035 * (q // 3 % 2), 0.2 - 0.09 * (q // 3)
        b.cone(pale if (q // 3) % 2 else grey, on(u, -0.09, w), on(u, -0.1, w - 0.1), 0.045 * k, verts=5, radius2=0.004)
    for e in (-1, 1):
        for q in range(4):
            b.cone(dark if q % 2 else grey, on(0.12 * e, 0.0 + 0.03 * q, 0.22), on((0.14 + 0.5 * up) * e, 0.1 + 0.03 * q, -0.17 - 0.03 * q + 0.55 * up), 0.06 * k, verts=6, radius2=0.012)
        b.rod(bill, on(0.05 * e, -0.02, -0.12), on(0.055 * e, -0.05, -0.17), 0.022 * k, verts=6)
        b.cone(m.banner, on(0.06 * e, -0.06, -0.17), on(0.075 * e, -0.08, -0.36), 0.02 * k, verts=4, radius2=0.014)
    h = on(0.04 * dip, -0.05 - 0.08 * dip, 0.36 - 0.13 * dip)
    b.blob(grey, h, (0.095 * k, 0.1 * k, 0.095 * k))
    b.blob(m.steel, h + Vector((0, 0.01, 0.025)) * k, (0.088 * k, 0.09 * k, 0.082 * k))
    b.cone(m.banner, h + Vector((0, 0.02, 0.09)) * k, h + Vector((0, 0.1, 0.2)) * k, 0.03 * k, verts=5)
    b.cone(bill, h + Vector((0, -0.08, -0.005)) * k, h + Vector((0, -0.17, -0.06)) * k, 0.036 * k, verts=7)
    for e in (-1, 1):
        b.blob(m.window, h + Vector((0.055 * e, -0.078, 0.0)) * k, (0.018 * k, 0.018 * k, 0.02 * k))


def grindstone(b, m, x, y, k=1.0):
    for e in (-1, 1):
        b.rod(m.wood, (x + 0.12 * e * k, y - 0.2 * k, 0), (x + 0.12 * e * k, y, 0.45 * k), 0.03 * k, verts=7)
        b.rod(m.wood, (x + 0.12 * e * k, y + 0.2 * k, 0), (x + 0.12 * e * k, y, 0.45 * k), 0.03 * k, verts=7)
    b.rod(m.pale_stone, (x - 0.06 * k, y, 0.45 * k), (x + 0.06 * k, y, 0.45 * k), 0.24 * k, verts=20)
    b.rod(m.iron, (x - 0.2 * k, y, 0.45 * k), (x + 0.2 * k, y, 0.45 * k), 0.022 * k, verts=8)


def hoop(b, mat, c, r, thick, tilt=0.0, turn=0.0, n=26):
    """A ring turned any way: tilted from flat, then turned about the upright."""
    c = Vector(c)
    pts = []
    for q in range(n):
        a = q / n * math.tau
        u, v = r * math.cos(a), r * math.sin(a)
        p = Vector((u, v * math.cos(tilt), v * math.sin(tilt)))
        pts.append(c + Vector((p.x * math.cos(turn) - p.y * math.sin(turn), p.x * math.sin(turn) + p.y * math.cos(turn), p.z)))
    for q in range(n):
        b.rod(mat, pts[q], pts[(q + 1) % n], thick, verts=7)


def pyramid(b, mat, center, half_w, rise):
    cx, cy, cz = center
    v = [(cx - half_w, cy - half_w, cz), (cx + half_w, cy - half_w, cz), (cx + half_w, cy + half_w, cz),
         (cx - half_w, cy + half_w, cz), (cx, cy, cz + rise)]
    return mesh(b, mat, v, [[0, 3, 2, 1], [0, 1, 4], [1, 2, 4], [2, 3, 4], [3, 0, 4]])


def timber_frame(b, m, x0, x1, y, z0, z1, posts):
    """Dark beams across the face of a plastered wall at depth y (facing -y)."""
    for z in (z0 + 0.05, z1 - 0.05):
        b.box(m.timber, ((x0 + x1) / 2, y, z), (x1 - x0 + 0.04, 0.08, 0.1), bevel=0.01)
    for x in posts:
        b.box(m.timber, (x, y, (z0 + z1) / 2), (0.1, 0.08, z1 - z0), bevel=0.01)


def window(b, m, x, y, z, w=0.3, h=0.42, side=-1):
    b.box(m.timber, (x, y, z), (w + 0.1, 0.06, h + 0.1), bevel=0.01)
    b.box(m.window, (x, y + side * 0.02, z), (w, 0.06, h), bevel=0.0)
    b.box(m.timber, (x, y + side * 0.04, z), (0.035, 0.04, h), bevel=0.0)  # mullion


def banner(b, m, x, y, z_top, w=0.42, h=0.9, side=-1):
    """A team banner hanging from a pole against a wall facing `side` in y."""
    b.rod(m.wood, (x - w / 2 - 0.08, y + side * 0.06, z_top), (x + w / 2 + 0.08, y + side * 0.06, z_top), 0.03, verts=8)
    b.box(m.banner, (x, y + side * 0.05, z_top - h / 2), (w, 0.03, h), bevel=0.01)
    # Swallowtail: a dark notch at the bottom, and a gold emblem.
    b.box(m.gold, (x, y + side * 0.075, z_top - h * 0.38), (w * 0.35, 0.02, w * 0.35), bevel=0.01, rot=(0, math.pi / 4, 0))


def flag(b, m, base, height, w=0.8, h=0.45):
    x, y, z = base
    b.rod(m.wood, (x, y, z), (x, y, z + height), 0.035, verts=8)
    b.blob(m.gold, (x, y, z + height + 0.04), (0.06, 0.06, 0.06))
    b.box(m.banner, (x + w / 2 + 0.02, y, z + height - h / 2 - 0.05), (w, 0.03, h), bevel=0.01, rot=(0, 0, -0.25))


def barrel(b, m, x, y, z=0.0, r=0.2, h=0.5):
    b.rod(m.wood, (x, y, z), (x, y, z + h), r, verts=14, bevel=0.02)
    for t in (0.18, 0.82):
        b.rod(m.iron, (x, y, z + h * t - 0.02), (x, y, z + h * t + 0.02), r + 0.012, verts=14)


def crate(b, m, x, y, s=0.38, z=0.0, rot=0.0):
    b.box(m.wood, (x, y, z + s / 2), (s, s, s), bevel=0.02, rot=(0, 0, rot))
    b.box(m.timber, (x, y, z + s / 2), (s + 0.02, s * 0.2, s + 0.02), bevel=0.01, rot=(0, 0, rot))


def sack(b, m, x, y, z=0.0, r=0.2):
    b.blob(m.linen, (x, y, z + r * 0.75), (r, r * 0.85, r * 0.8))
    b.blob(m.linen, (x, y, z + r * 1.45), (r * 0.35, r * 0.35, r * 0.3))


def torch(b, m, x, y, z):
    b.rod(m.iron, (x, y, z - 0.25), (x, y - 0.12, z), 0.025, verts=6)
    b.blob(m.flame, (x, y - 0.12, z + 0.08), (0.05, 0.05, 0.1))


def fence_line(b, m, a, c, height=0.55, step=0.55):
    a, c = Vector((a[0], a[1], 0.0)), Vector((c[0], c[1], 0.0))
    n = max(1, round((c - a).length / step))
    for i in range(n + 1):
        p = a.lerp(c, i / n)
        b.rod(m.wood, (p.x, p.y, 0.0), (p.x, p.y, height), 0.045, verts=8)
    for z in (height * 0.45, height * 0.85):
        b.rod(m.wood, (a.x, a.y, z), (c.x, c.y, z), 0.03, verts=6)


def dummy(b, m, x, y, lean=0.0):
    b.rod(m.wood, (x, y, 0.0), (x + lean, y, 1.25), 0.04, verts=8)
    b.rod(m.wood, (x - 0.32, y, 0.95), (x + 0.32, y, 0.95), 0.03, verts=8)      # arms
    b.blob(m.straw, (x + lean * 0.7, y, 0.82), (0.17, 0.13, 0.28))               # straw body
    b.blob(m.linen, (x + lean, y, 1.25), (0.11, 0.11, 0.12))                     # sack head
    b.box(m.wood, (x, y, 0.03), (0.4, 0.08, 0.06), bevel=0.01)                   # feet
    b.box(m.wood, (x, y, 0.03), (0.08, 0.4, 0.06), bevel=0.01)


def archery_target(b, m, x, y):
    for dx in (-0.25, 0.25):
        b.rod(m.wood, (x + dx, y - 0.15, 0.0), (x + dx * 0.4, y + 0.02, 1.05), 0.03, verts=6)
    b.rod(m.wood, (x, y + 0.35, 0.0), (x, y + 0.05, 1.0), 0.03, verts=6)
    tilt = Vector((0, -0.12, 0.03))
    c = Vector((x, y - 0.04, 0.75))
    b.rod(m.straw, c, c + tilt, 0.42, verts=24)
    for k, (r, mat) in enumerate(((0.32, m.white), (0.22, m.red), (0.12, m.white), (0.05, m.red))):
        f = c + tilt * (1.0 + 0.02 * (k + 1))
        b.rod(mat, f - tilt * 0.02, f, r, verts=24)


def weapon_rack(b, m, x, y, w=0.9):
    for dx in (-w / 2, w / 2):
        b.rod(m.wood, (x + dx, y, 0.0), (x + dx, y, 0.7), 0.035, verts=6)
    b.rod(m.wood, (x - w / 2, y, 0.62), (x + w / 2, y, 0.62), 0.03, verts=6)
    for i in range(4):
        sx = x - w * 0.36 + i * w * 0.24
        b.rod(m.wood, (sx, y + 0.12, 0.0), (sx + 0.05, y - 0.05, 1.25), 0.02, verts=6)  # spear shafts
        b.cone(m.iron, (sx + 0.05, y - 0.05, 1.25), (sx + 0.055, y - 0.06, 1.42), 0.035, verts=4)


def scaffold(b, m, rects, top):
    """Scaffolding around rectangles (cx, cy, w, d): poles at the corners and along the sides,
    plank walkways every so often up to `top`, and a ladder."""
    h = max(top + 0.4, 0.9)
    for cx, cy, w, d in rects:
        x0, x1, y0, y1 = cx - w / 2 - 0.22, cx + w / 2 + 0.22, cy - d / 2 - 0.22, cy + d / 2 + 0.22
        nx = max(1, round((x1 - x0) / 1.1))
        ny = max(1, round((y1 - y0) / 1.1))
        poles = set()
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx
            poles.add((round(x, 3), y0))
            poles.add((round(x, 3), y1))
        for j in range(ny + 1):
            y = y0 + (y1 - y0) * j / ny
            poles.add((x0, round(y, 3)))
            poles.add((x1, round(y, 3)))
        for x, y in poles:
            b.rod(m.fresh_wood, (x, y, 0.0), (x, y, h), 0.035, verts=6)
        z = 0.85
        while z < top + 0.1:
            for yy in (y0, y1):
                b.box(m.fresh_wood, (cx, yy, z), (x1 - x0 + 0.1, 0.22, 0.04), bevel=0.0)
            for xx in (x0, x1):
                b.box(m.fresh_wood, (xx, cy, z), (0.22, y1 - y0 + 0.1, 0.04), bevel=0.0)
            z += 0.85
        # Cross braces on the front face.
        for i in range(nx):
            xa, xb = x0 + (x1 - x0) * i / nx, x0 + (x1 - x0) * (i + 1) / nx
            b.rod(m.fresh_wood, (xa, y0 - 0.02, 0.1), (xb, y0 - 0.02, min(h, 1.6)), 0.02, verts=6)
        # Ladder up the front.
        lx = x0 + (x1 - x0) * 0.3
        for dx in (-0.12, 0.12):
            b.rod(m.fresh_wood, (lx + dx, y0 - 0.25, 0.0), (lx + dx, y0 - 0.05, h), 0.02, verts=6)
        z = 0.2
        while z < h:
            t = z / h
            b.rod(m.fresh_wood, (lx - 0.12, y0 - 0.25 + 0.2 * t, z), (lx + 0.12, y0 - 0.25 + 0.2 * t, z), 0.015, verts=6)
            z += 0.25


# ---------------------------------------------------------------- the models
# Each builds the model into b and its ground pad into g, and returns two lists of rectangles
# (cx, cy, w, d): where scaffolding goes, and the parts that rise during construction (parts
# elsewhere, like props and fences, only appear once it is finished).

def merlons(b, mat, a, c, z, step=0.36, size=(0.2, 0.2, 0.26)):
    """Battlements along the top of a wall from a to c (x, y)."""
    n = max(2, round(math.hypot(c[0] - a[0], c[1] - a[1]) / step))
    for k in range(n + 1):
        f = k / n
        b.box(mat, (a[0] + (c[0] - a[0]) * f, a[1] + (c[1] - a[1]) * f, z), size, bevel=0.015)


def lit_window(b, m, x, y, z, w=0.13, h=0.36):
    """A tall arched window with candlelight behind it, on a wall facing the camera."""
    b.box(m.dark_stone, (x, y, z), (w + 0.12, 0.07, h + 0.12), bevel=0.02)
    b.box(m.candle, (x, y - 0.03, z), (w, 0.05, h), bevel=0.0)
    b.rod(m.candle, (x, y - 0.055, z + h / 2), (x, y - 0.005, z + h / 2), w / 2, verts=12)
    b.box(m.timber, (x, y - 0.05, z), (0.02, 0.04, h + w * 0.8), bevel=0.0)


def round_tower(b, m, x, y, r, h, roof, seed=0, flagged=False, slits=(0.45, 0.75)):
    """A round tower: battered foot, a corbelled crown of battlements, a tiled cone of a roof."""
    b.cone(m.dark_stone, (x, y, 0.0), (x, y, 0.6), r + 0.16, verts=24, radius2=r + 0.02)
    b.rod(m.stone, (x, y, 0.0), (x, y, h), r, verts=24)
    b.rod(m.pale_stone, (x, y, h * 0.6), (x, y, h * 0.6 + 0.08), r + 0.035, verts=24)
    b.cone(m.pale_stone, (x, y, h - 0.26), (x, y, h - 0.04), r, verts=24, radius2=r + 0.13)
    b.rod(m.stone, (x, y, h - 0.05), (x, y, h + 0.12), r + 0.13, verts=24)
    n = max(8, round(r * 15))
    for k in range(n):
        a = k / n * math.tau
        b.box(m.pale_stone, (x + (r + 0.07) * math.cos(a), y + (r + 0.07) * math.sin(a), h + 0.21), (0.13, 0.17, 0.2), bevel=0.015, rot=(0, 0, a))
    b.cone(m.roof_y, (x, y, h + 0.1), (x, y, h + 0.1 + roof * 0.3), r + 0.02, verts=24, radius2=r * 0.72, smooth=True)
    b.cone(m.roof_y, (x, y, h + 0.1 + roof * 0.3), (x, y, h + 0.1 + roof), r * 0.72, verts=24, smooth=True)
    b.blob(m.gold, (x, y, h + 0.12 + roof), (0.055, 0.055, 0.08))
    for k, z in enumerate(slits):
        b.box(m.window, (x + (0.12 if k % 2 else -0.12), y - r * 0.99, h * z), (0.08, 0.06, 0.32), bevel=0.0)
    if flagged:
        flag(b, m, (x, y, h + 0.1 + roof), 0.6, w=0.55, h=0.3)


def tree(b, m, x, y, s=1.0, seed=1):
    rng = random.Random(seed)
    b.rod(m.timber, (x, y, 0.0), (x, y, 0.45 * s), 0.05 * s, verts=8)
    for k in range(9):
        a, d = k * 2.4, 0.16 * s * (0.3 + 0.7 * rng.random())
        r = 0.17 * s * rng.uniform(0.75, 1.15)
        b.blob(m.leaves if k % 3 else m.leaves_light, (x + d * math.cos(a), y + d * math.sin(a), (0.5 + 0.06 * k) * s), (r, r, r * 0.85))


FORGE = (0.02, -0.5, 1.75)   # where the smith works in the castle's yard, and how big


class Bigger:
    """Builds parts `k` times life size about a point on the ground."""

    def __init__(self, b, x, y, k):
        self.b, self.o, self.k = b, Vector((x, y, 0)), k

    def __call__(self, p):
        return self.o + (Vector(p) - self.o) * self.k

    def box(self, mat, center, dims, bevel=0.03, rot=(0, 0, 0)):
        self.b.box(mat, self(center), tuple(d * self.k for d in dims), bevel=bevel * self.k, rot=rot)

    def blob(self, mat, center, radii, rot=(0, 0, 0)):
        self.b.blob(mat, self(center), tuple(q * self.k for q in radii), rot=rot)

    def rod(self, mat, a, c, radius, verts=16):
        self.b.rod(mat, self(a), self(c), radius * self.k, verts=verts)

    def cone(self, mat, a, c, radius, verts=12, radius2=0.0, smooth=False):
        self.b.cone(mat, self(a), self(c), radius * self.k, verts=verts, radius2=radius2 * self.k, smooth=smooth)


def forge(b, m, x, y, k):
    """An open smithy: a brick hearth with a hood and chimney, an anvil on its block, a trough."""
    b = Bigger(b, x, y, k)
    b.box(m.dark_stone, (x - 0.42, y + 0.12, 0.2), (0.5, 0.42, 0.4), bevel=0.02)
    b.blob(m.coals, (x - 0.4, y + 0.08, 0.41), (0.18, 0.14, 0.05))
    b.box(m.dark_stone, (x - 0.42, y + 0.3, 0.6), (0.5, 0.1, 0.8), bevel=0.015)
    b.cone(m.iron, (x - 0.42, y + 0.18, 0.78), (x - 0.42, y + 0.24, 1.12), 0.27, verts=4, radius2=0.12)
    b.box(m.stone, (x - 0.42, y + 0.27, 1.3), (0.2, 0.18, 0.5), bevel=0.015)
    b.rod(m.timber, (x, y - 0.02, 0), (x, y - 0.02, 0.2), 0.11, verts=12)
    b.box(m.steel, (x, y - 0.02, 0.25), (0.15, 0.09, 0.08), bevel=0.01)
    b.box(m.steel, (x, y - 0.02, 0.32), (0.27, 0.11, 0.06), bevel=0.015)
    b.cone(m.steel, (x + 0.12, y - 0.02, 0.32), (x + 0.24, y - 0.02, 0.335), 0.035, verts=8)
    b.rod(m.wood, (x + 0.52, y + 0.22, 0), (x + 0.52, y + 0.22, 0.2), 0.12, verts=12)
    b.rod(m.water, (x + 0.52, y + 0.22, 0.17), (x + 0.52, y + 0.22, 0.205), 0.1, verts=12)


def smith(b, m, x, y, k, swing):
    """The smith at his anvil, seen working while the castle trains someone: swing 0 is the hammer
    on the iron, 1 is it raised over his shoulder."""
    b = Bigger(b, x, y, k)
    x, y = x + 0.27, y + 0.1
    lean = 0.12 * (1 - swing)
    for s in (-1, 1):
        b.rod(m.timber, (x + 0.03, y + 0.07 * s, 0.05), (x, y + 0.055 * s, 0.4), 0.05, verts=10)
    b.cone(m.linen, (x, y, 0.38), (x - lean, y, 0.74), 0.11, verts=14, radius2=0.14, smooth=True)
    b.box(m.wood, (x - 0.09 - lean * 0.5, y, 0.5), (0.05, 0.2, 0.36), bevel=0.015, rot=(0, -lean, 0))     # apron
    b.blob(m.linen, (x - lean, y, 0.74), (0.12, 0.16, 0.08))
    head = Vector((x - lean * 1.5 - 0.02, y, 0.9))
    b.blob(m.skin, head, (0.085, 0.08, 0.095))
    b.blob(m.timber, head + Vector((0.025, 0, 0.035)), (0.08, 0.082, 0.075))                              # hair
    b.blob(m.timber, head + Vector((-0.055, 0, -0.06)), (0.045, 0.06, 0.055))                             # beard
    tong = Vector((x - 0.23, y - 0.1, 0.38))                                                             # the work, held in tongs
    b.rod(m.skin, (x - lean, y - 0.14, 0.72), (x - 0.12, y - 0.17, 0.5), 0.042, verts=10)
    b.rod(m.skin, (x - 0.12, y - 0.17, 0.5), tong + Vector((0.05, 0, 0.03)), 0.036, verts=10)
    b.rod(m.iron, tong + Vector((0.05, 0, 0.03)), (x - 0.3, y - 0.12, 0.365), 0.013, verts=6)
    b.box(m.coals, (x - 0.33, y - 0.12, 0.365), (0.13, 0.04, 0.025), bevel=0.0)
    sh = Vector((x - lean, y + 0.14, 0.74))                                                              # and the hammer arm
    k, q = swing, 1 - swing
    hand = Vector((x - 0.13, y - 0.03, 0.47)) * (q * q) + Vector((x - 0.27, y + 0.1, 0.98)) * (2 * q * k) + Vector((x + 0.03, y + 0.17, 1.07)) * (k * k)
    elbow = sh.lerp(hand, 0.5) + Vector((0.05, 0.05, -0.05 + 0.03 * k))
    b.rod(m.skin, sh, elbow, 0.046, verts=10)
    b.rod(m.skin, elbow, hand, 0.038, verts=10)
    b.blob(m.skin, hand, (0.042,) * 3)
    d = (Vector((-0.86, -0.42, -0.22)) * q + Vector((0.3, 0.0, 1.0)) * k).normalized()
    b.rod(m.wood, hand - d * 0.05, hand + d * 0.17, 0.016, verts=8)
    side = d.cross(Vector((0, 1, 0))).normalized()
    b.rod(m.steel, hand + d * 0.17 - side * 0.07, hand + d * 0.17 + side * 0.07, 0.045, verts=10)


def build_hq(b, g, m, gate=0.0, swing=None):
    """A castle: a great keep with four turrets behind a walled court, the lord's hall on one side
    and the chapel on the other, a twin-towered gatehouse, and a yard in the middle with a well and
    a forge. gate raises the portcullis (0..1) and swing puts the smith at his anvil: for the
    animations over it (art/soft/life.py)."""
    W, D = footprint(3)
    g.box(m.cobble, (0, 0, 0.04), (W - 0.15, D - 0.15, 0.08), bevel=0.03)
    fx, fy, by, wall = 2.7, -2.75, 3.1, 1.25
    # The curtain wall, a walk along its top behind battlements.
    for a, c in (((-fx, fy), (-1.3, fy)), ((1.3, fy), (fx, fy)), ((-fx, fy), (-fx, by)), ((fx, fy), (fx, by)), ((-fx, by), (fx, by))):
        along = abs(c[0] - a[0]) > 0.1
        mid = ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2)
        long = abs(c[0] - a[0]) + abs(c[1] - a[1])
        dims = (long, 0.42) if along else (0.42, long)
        b.box(m.stone, (*mid, wall / 2), (*dims, wall), bevel=0.02)
        b.box(m.dark_stone, (*mid, 0.16), (dims[0] + 0.1, dims[1] + 0.1, 0.32), bevel=0.02)
        b.box(m.pale_stone, (*mid, wall - 0.05), (dims[0] + 0.08, dims[1] + 0.08, 0.08), bevel=0.01)
        out = 0.15 * (-1 if (a[1] < 0 if along else a[0] < 0) else 1)
        merlons(b, m.pale_stone, (a[0] + (0 if along else out), a[1] + (out if along else 0)), (c[0] + (0 if along else out), c[1] + (out if along else 0)), wall + 0.11)
    for s in (-1, 1):                                                                       # shields hung along the front wall
        for k in range(2):
            x = s * (1.66 + 0.27 * k)
            b.blob(m.gold, (x, fy - 0.235, 0.78), (0.135, 0.03, 0.155))
            b.blob(m.banner, (x, fy - 0.25, 0.78), (0.11, 0.035, 0.13))
    # Towers at its corners.
    for s in (-1, 1):
        round_tower(b, m, s * fx, fy, 0.56, 2.35, 1.45, flagged=False)
        round_tower(b, m, s * (fx - 0.05), by, 0.5, 2.7, 1.35)
        banner(b, m, s * fx, fy - 0.57, 1.72, w=0.34, h=0.8)
    # The gatehouse: one great gate.
    gr, gz = 0.6, 1.02                                                                      # the arch: its radius, and where it springs from
    for s in (-1, 1):
        x = s * 1.08
        b.cone(m.dark_stone, (x, fy - 0.2, 0), (x, fy - 0.2, 0.45), 0.52, verts=20, radius2=0.42)
        b.rod(m.stone, (x, fy - 0.2, 0), (x, fy - 0.2, 2.15), 0.42, verts=20)
        b.cone(m.pale_stone, (x, fy - 0.2, 1.93), (x, fy - 0.2, 2.11), 0.42, verts=20, radius2=0.53)
        b.rod(m.stone, (x, fy - 0.2, 2.1), (x, fy - 0.2, 2.23), 0.53, verts=20)
        for k in range(9):
            a = k / 9 * math.tau
            b.box(m.pale_stone, (x + 0.47 * math.cos(a), fy - 0.2 + 0.47 * math.sin(a), 2.33), (0.13, 0.18, 0.22), bevel=0.015, rot=(0, 0, a))
        torch(b, m, x - s * 0.3, fy - 0.56, 1.12)
    b.box(m.stone, (0, fy, 1.0), (1.8, 0.75, 2.0), bevel=0.02)
    merlons(b, m.pale_stone, (-0.52, fy - 0.32), (0.52, fy - 0.32), 2.1, step=0.35)
    b.box(m.gateway, (0, fy - 0.36, gz / 2), (gr * 2, 0.08, gz), bevel=0.0)
    b.rod(m.gateway, (0, fy - 0.4, gz), (0, fy - 0.3, gz), gr, verts=28)
    for k in range(11):                                                                     # voussoirs round the arch
        a = math.pi * k / 10
        b.box(m.pale_stone, ((gr + 0.07) * math.cos(a), fy - 0.42, gz + (gr + 0.07) * math.sin(a)), (0.16, 0.12, 0.19), bevel=0.012, rot=(0, -a, 0))
    up = 1.45 * gate
    for k in range(6):                                                                      # the portcullis
        x = (k - 2.5) * 0.205
        roof = gz + math.sqrt((gr - 0.02) ** 2 - x * x)
        low = 0.14 + up
        if roof > low + 0.02:
            b.rod(m.steel, (x, fy - 0.44, low), (x, fy - 0.44, roof), 0.032, verts=8)
        if low < roof:
            b.cone(m.steel, (x, fy - 0.44, low + 0.02), (x, fy - 0.44, low - 0.13), 0.045, verts=6)
    for k in range(6):
        z = 0.34 + 0.25 * k + up
        if z < gz + gr - 0.03:
            half = math.sqrt((gr - 0.02) ** 2 - max(z - gz, 0) ** 2)
            b.rod(m.steel, (-half, fy - 0.44, z), (half, fy - 0.44, z), 0.026, verts=8)
    b.box(m.banner, (0, fy - 0.41, 1.83), (0.5, 0.03, 0.26), bevel=0.01)
    b.box(m.gold, (0, fy - 0.43, 1.84), (0.13, 0.03, 0.13), bevel=0.01, rot=(0, math.pi / 4, 0))
    for k in range(3):                                                                      # the way up to it
        b.box(m.planks_floor, (0, fy - 0.62 - 0.22 * k, 0.085), (1.32, 0.2, 0.07), bevel=0.01)

    # The keep.
    ky, kw, kh = 2.0, 2.4, 3.7
    b.box(m.dark_stone, (0, ky, 0.35), (kw + 0.2, kw + 0.2, 0.7), bevel=0.04)
    b.box(m.stone, (0, ky, kh / 2), (kw, kw, kh), bevel=0.03)
    for z in (1.55, 2.75):
        b.box(m.pale_stone, (0, ky, z), (kw + 0.08, kw + 0.08, 0.09), bevel=0.015)
    b.box(m.pale_stone, (0, ky, kh - 0.08), (kw + 0.24, kw + 0.24, 0.16), bevel=0.02)
    e = kw / 2 + 0.06
    for a, c in (((-e, ky - e), (e, ky - e)), ((-e, ky + e), (e, ky + e)), ((-e, ky - e), (-e, ky + e)), ((e, ky - e), (e, ky + e))):
        merlons(b, m.pale_stone, a, c, kh + 0.12, step=0.38, size=(0.22, 0.22, 0.28))
    for x in (-0.75, 0.75):                                                                 # buttresses
        b.box(m.pale_stone, (x, ky - kw / 2 - 0.07, 1.2), (0.17, 0.2, 2.4), bevel=0.02)
    pyramid(b, m.roof_y, (0, ky, kh + 0.02), kw / 2 - 0.2, 0.55)
    b.box(m.stone, (0, ky, kh + 0.6), (1.2, 1.2, 1.3), bevel=0.02)                          # the lantern tower on top of it
    b.box(m.pale_stone, (0, ky, kh + 1.24), (1.34, 1.34, 0.1), bevel=0.015)
    pyramid(b, m.roof_y, (0, ky, kh + 1.28), 0.74, 1.5)
    b.blob(m.gold, (0, ky, kh + 2.8), (0.07, 0.07, 0.1))
    b.rod(m.wood, (0, ky, kh + 2.7), (0, ky, kh + 4.05), 0.045, verts=8)                    # the flag on it waves: base_life.gd
    b.blob(m.gold, (0, ky, kh + 4.1), (0.08, 0.08, 0.08))
    for x in (-0.3, 0.3):
        lit_window(b, m, x, ky - 0.61, kh + 0.82, w=0.15, h=0.36)
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = sx * (kw / 2), ky + sy * (kw / 2)
            b.cone(m.pale_stone, (x, y, 2.6), (x, y, 3.05), 0.08, verts=16, radius2=0.33)
            b.rod(m.stone, (x, y, 3.0), (x, y, 4.75), 0.33, verts=16)
            b.rod(m.pale_stone, (x, y, 4.68), (x, y, 4.8), 0.39, verts=16)
            b.cone(m.roof_y, (x, y, 4.8), (x, y, 5.85), 0.43, verts=20, smooth=True)
            b.blob(m.gold, (x, y, 5.88), (0.05, 0.05, 0.07))
            b.box(m.window, (x, y - 0.33, 4.15), (0.07, 0.04, 0.3), bevel=0.0)
    for x in (-0.42, 0.42):
        lit_window(b, m, x, ky - kw / 2 - 0.03, 3.2)
    banner(b, m, 0, ky - kw / 2 - 0.02, 3.62, w=0.42, h=1.55)
    # Its door, up a flight of steps.
    b.box(m.pale_stone, (0, ky - kw / 2 - 0.05, 1.0), (0.86, 0.16, 1.1), bevel=0.03)
    b.box(m.wood, (0, ky - kw / 2 - 0.12, 0.92), (0.56, 0.08, 0.86), bevel=0.02)
    b.box(m.iron, (0, ky - kw / 2 - 0.17, 0.95), (0.54, 0.02, 0.05), bevel=0.0)
    b.box(m.pale_stone, (0, ky - kw / 2 - 0.2, 0.12), (1.0, 0.3, 0.24), bevel=0.015)

    # The hall, on the left: stone below, timber and plaster above.
    hx, hy, hw, hd = -1.98, 0.35, 1.12, 1.7
    b.box(m.stone, (hx, hy, 0.5), (hw, hd, 1.0), bevel=0.02)
    b.box(m.plaster, (hx, hy, 1.3), (hw + 0.08, hd + 0.08, 0.64), bevel=0.02)
    timber_frame(b, m, hx - hw / 2 - 0.04, hx + hw / 2 + 0.04, hy - hd / 2 - 0.05, 1.0, 1.62, [hx - hw / 2, hx - 0.18, hx + 0.18, hx + hw / 2])
    gable_roof(b, m, (hx, hy, 1.62), hw + 0.08, hd + 0.08, 0.85, overhang=0.14, thick=0.09, gable_mat=m.plaster)
    for x in (-0.36, 0.0, 0.36):
        b.box(m.candle, (hx + x, hy - hd / 2 - 0.06, 1.3), (0.2, 0.04, 0.26), bevel=0.0)
        b.box(m.timber, (hx + x, hy - hd / 2 - 0.08, 1.3), (0.025, 0.04, 0.26), bevel=0.0)
    b.box(m.wood, (hx + 0.1, hy - hd / 2 - 0.03, 0.38), (0.36, 0.06, 0.72), bevel=0.015)
    b.box(m.stone, (hx - 0.3, hy + 0.35, 2.25), (0.26, 0.26, 1.2), bevel=0.015)              # chimney
    b.box(m.pale_stone, (hx - 0.3, hy + 0.35, 2.85), (0.34, 0.34, 0.09), bevel=0.015)
    # The chapel, on the right: a round window and a bell.
    cx, cy, cw, cd = 2.0, 0.4, 1.08, 1.5
    b.box(m.pale_stone, (cx, cy, 0.7), (cw, cd, 1.4), bevel=0.02)
    gable_roof(b, m, (cx, cy, 1.4), cw, cd, 0.95, overhang=0.13, thick=0.09, gable_mat=m.pale_stone)
    for x in (-0.33, 0.33):
        lit_window(b, m, cx + x, cy - cd / 2 - 0.02, 0.72, w=0.15, h=0.5)
    b.box(m.wood, (cx, cy - cd / 2 - 0.03, 0.4), (0.3, 0.05, 0.62), bevel=0.015)
    b.box(m.stone, (cx + 0.3, cy + 0.1, 2.25), (0.42, 0.42, 1.0), bevel=0.02)
    b.box(m.window, (cx + 0.3, cy - 0.12, 2.42), (0.22, 0.04, 0.34), bevel=0.0)
    b.blob(m.gold, (cx + 0.3, cy - 0.14, 2.38), (0.08, 0.05, 0.1))
    pyramid(b, m.roof_y, (cx + 0.3, cy + 0.1, 2.74), 0.29, 0.62)

    # The yard: the smithy in the middle of it, a heap of cut crystal waiting to be stored, crates.
    rng = random.Random(5)
    for k in range(13):
        x, y = 2.05 + rng.uniform(-0.3, 0.3), -1.35 + rng.uniform(-0.2, 0.25)
        b.cone(m.crystal, (x, y, 0), (x + rng.uniform(-0.14, 0.14), y + rng.uniform(-0.05, 0.12), rng.uniform(0.35, 0.8)), rng.uniform(0.1, 0.16), verts=6)
    crate(b, m, -2.1, -1.35, s=0.46, rot=0.3)
    crate(b, m, -1.62, -1.5, s=0.36, rot=-0.2)
    crate(b, m, -2.08, -1.33, s=0.3, z=0.46, rot=0.8)
    forge(b, m, *FORGE)
    if swing is not None:
        smith(b, m, *FORGE, swing)
    tree(b, m, -2.35, 1.35, 1.35, seed=3)
    tree(b, m, 2.3, 1.25, 1.25, seed=4)
    tree(b, m, -2.1, 2.2, 1.1, seed=5)
    tree(b, m, 2.05, 2.25, 1.2, seed=6)
    for s in (-1, 1):                                                                       # outside the gate
        tree(b, m, s * 2.1, -3.4, 0.85, seed=8 + s)
        for k in range(4):
            b.blob(m.leaves if k % 2 else m.leaves_light, (s * (1.62 + 0.3 * k), -3.22, 0.1), (0.16, 0.12, 0.13))
    rects = [(0, ky, kw, kw)]
    return rects, rects + [(0, 0, 6.6, 6.6)]


def build_depot(b, g, m):
    """A quartermaster's store: stone below, timber above, a tiled roof, goods spilling out under a lean-to
    of thatch, and a crane swinging a net of sacks up to the loft."""
    W, D = footprint(1)
    g.box(m.turf, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    g.box(m.cobble, (0.0, -0.45, 0.035), (W - 0.35, D - 1.35, 0.05), bevel=0.03)
    cx, cy, w, d = -0.2, 0.62, 1.35, 1.05
    front = cy - d / 2
    b.box(m.dark_stone, (cx, cy, 0.1), (w + 0.12, d + 0.12, 0.2), bevel=0.03)
    b.box(m.stone, (cx, cy, 0.42), (w, d, 0.84), bevel=0.02)
    for sx in (-1, 1):
        quoins(b, m.pale_stone, cx + sx * w / 2, front, 0.16, 0.84, 0.14)
    b.box(m.planks, (cx, cy, 1.12), (w + 0.12, d + 0.12, 0.6), bevel=0.02)
    timber_frame(b, m, cx - w / 2 - 0.06, cx + w / 2 + 0.06, front - 0.07, 0.84, 1.42, [cx - w / 2 - 0.06, cx - 0.24, cx + 0.24, cx + w / 2 + 0.06])
    b.box(m.window, (cx, front - 0.08, 1.12), (0.38, 0.04, 0.46), bevel=0.0)                # the loft door, open
    courses(b, m.roof_y, (cx, cy, 1.42), d + 0.12, w + 0.12, 0.78, axis="y", over=0.17, rows=5, gable=m.plaster, ridge=m.timber, trim=m.timber, finial=m.gold)
    b.rod(m.banner, (cx, front - 0.09, 1.72), (cx, front - 0.13, 1.72), 0.15, verts=18)
    b.blob(m.gold, (cx, front - 0.14, 1.72), (0.06, 0.03, 0.06))
    for x in (-0.17, 0.17):
        b.box(m.wood, (cx + x, front - 0.03, 0.42), (0.32, 0.05, 0.68), bevel=0.01)
        b.box(m.iron, (cx + x, front - 0.06, 0.6), (0.3, 0.02, 0.04), bevel=0.0)
    # The lean-to on the right, sacks and barrels dry under it.
    lx = cx + w / 2 + 0.36
    for y in (front + 0.05, cy + d / 2 - 0.05):
        b.rod(m.timber, (lx + 0.3, y, 0), (lx + 0.3, y, 0.78), 0.045, verts=8)
    b.box(m.thatch, (lx + 0.02, cy, 0.95), (0.86, d + 0.25, 0.14), bevel=0.06, rot=(0, 0.42, 0))
    for k, (x, y, z) in enumerate(((lx, cy + 0.2, 0), (lx + 0.05, cy - 0.12, 0), (lx, cy - 0.42, 0), (lx + 0.02, cy + 0.02, 0.24))):
        sack(b, m, x, y, z, 0.17)
    # The crane.
    px, py = -0.92, front - 0.32
    b.box(m.timber, (px, py, 0.05), (0.42, 0.42, 0.1), bevel=0.02)
    b.rod(m.timber, (px, py, 0), (px, py, 1.75), 0.06, verts=10)
    b.rod(m.timber, (px - 0.2, py + 0.02, 1.55), (px + 0.98, py - 0.1, 1.98), 0.05, verts=8)
    b.rod(m.timber, (px, py, 1.15), (px + 0.5, py - 0.05, 1.8), 0.034, verts=8)
    b.rod(m.linen, (px + 0.94, py - 0.1, 1.95), (px + 0.94, py - 0.1, 1.05), 0.014, verts=5)
    n = Vector((px + 0.94, py - 0.1, 0.84))
    for k in range(5):
        a = k * 1.26
        b.blob(m.linen, n + Vector((0.11 * math.cos(a), 0.09 * math.sin(a), 0.03 * (k % 2))), (0.13, 0.12, 0.12))
    for k in range(6):
        a = k * math.tau / 6
        b.rod(m.timber, n + Vector((0, 0, 0.24)), n + Vector((0.22 * math.cos(a), 0.2 * math.sin(a), 0.0)), 0.009, verts=4)
        b.rod(m.timber, n + Vector((0.22 * math.cos(a), 0.2 * math.sin(a), 0.0)), n - Vector((0, 0, 0.15)), 0.009, verts=4)
    # Goods stacked in front.
    crate(b, m, 0.62, -0.62, s=0.4, rot=0.15)
    crate(b, m, 0.86, -0.98, s=0.3, rot=-0.3)
    crate(b, m, 0.6, -0.66, s=0.28, z=0.4, rot=0.5)
    barrel(b, m, 0.22, -0.86, r=0.17, h=0.44)
    barrel(b, m, -0.12, -0.98, r=0.15, h=0.4)
    b.rod(m.wood, (-0.72, -1.05, 0.17), (-0.34, -1.1, 0.17), 0.16, verts=14)                  # one on its side
    for t in (0.2, 0.8):
        q = Vector((-0.72, -1.05, 0.17)).lerp(Vector((-0.34, -1.1, 0.17)), t)
        b.rod(m.iron, q - Vector((0.015, 0, 0)), q + Vector((0.015, 0, 0)), 0.17, verts=14)
    b.rod(m.gold, (0.6, -0.68, 0.7), (0.6, -0.68, 0.76), 0.13, verts=16)                       # a cheese
    yard(b, m, W, D, 3, lambda x, y: abs(x) < 0.85 and y < 0.2 or math.hypot(x - cx, y - cy) < 0.95, tufts=12, stones=5)
    return [(cx, cy, w, d)], [(cx, cy, w + 0.1, d + 0.1)]


def build_barracks(b, g, m, spar=None, door=0.0):
    """The garrison: a half-timbered hall under a cross-gable with the great shield over its door, a brick
    drum tower at one end, and a walled drill yard of raked sand. spar (0..1 round one exchange) puts two
    men in the ring; door swings the hall's doors open."""
    W, D = footprint(2)
    g.box(m.turf, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    g.box(m.cobble, (0.1, -0.2, 0.035), (W - 0.5, D - 0.7, 0.05), bevel=0.04)
    hx, hy, hw, hd = 0.42, 1.42, 2.95, 1.75
    front = hy - hd / 2
    # The hall.
    b.box(m.dark_stone, (hx, hy, 0.13), (hw + 0.14, hd + 0.14, 0.26), bevel=0.03)
    b.box(m.redbrick, (hx, hy, 0.62), (hw, hd, 1.24), bevel=0.02)
    quoins(b, m.pale_stone, hx + hw / 2, front, 0.2, 1.24, 0.17)
    b.box(m.plaster, (hx, hy, 1.64), (hw + 0.14, hd + 0.14, 0.8), bevel=0.02)
    half_timber(b, m, hx - hw / 2 - 0.07, hx + hw / 2 + 0.07, front - 0.09, 1.24, 2.04, 8)
    courses(b, m.roof, (hx, hy, 2.04), hw + 0.12, hd + 0.14, 0.92, over=0.17, rows=7, gable=m.plaster, ridge=m.timber, trim=m.timber)
    chimney(b, m, hx + 0.95, hy + 0.45, 1.6, 3.35, 0.32)
    dormer(b, m, hx + 1.02, front + 0.02, 2.22, 0.5)
    # The cross-gable over the door: the shield, two swords behind it.
    gx, gf = hx - 0.2, front - 0.42
    b.box(m.redbrick, (gx, gf + 0.35, 0.72), (1.32, 0.7, 1.44), bevel=0.02)
    for e in (-1, 1):
        quoins(b, m.pale_stone, gx + e * 0.66, gf, 0.1, 1.44, 0.16)
    b.box(m.plaster, (gx, gf + 0.35, 1.78), (1.42, 0.76, 0.72), bevel=0.02)
    half_timber(b, m, gx - 0.71, gx + 0.71, gf - 0.05, 1.42, 2.14, 4)
    courses(b, m.roof_y, (gx, gf + 0.75, 2.14), 1.6, 1.44, 0.98, axis="y", over=0.15, rows=6, gable=m.plaster, ridge=m.timber, trim=m.timber, finial=m.gold)
    for e in (-1, 1):
        u, v = Vector((gx - 0.5 * e, gf - 0.1, 1.34)), Vector((gx + 0.46 * e, gf - 0.12, 2.42))
        b.rod(m.steel, u.lerp(v, 0.24), v, 0.05, verts=4)
        b.cone(m.steel, v, v + (v - u).normalized() * 0.16, 0.05, verts=4)
        c = u.lerp(v, 0.22)
        w = Vector(((v - u).z, 0, -(v - u).x)).normalized() * 0.15
        b.rod(m.gold, c - w, c + w, 0.032, verts=8)
        b.rod(m.timber, u, c, 0.034, verts=8)
    b.blob(m.gold, (gx, gf - 0.14, 1.93), (0.42, 0.05, 0.47))
    b.blob(m.banner, (gx, gf - 0.17, 1.94), (0.35, 0.06, 0.4))
    b.blob(m.gold, (gx, gf - 0.23, 1.95), (0.11, 0.03, 0.12))
    b.box(m.gateway, (gx, gf - 0.02, 0.52), (0.76, 0.06, 1.0), bevel=0.0)
    b.rod(m.gateway, (gx, gf - 0.05, 1.0), (gx, gf + 0.0, 1.0), 0.38, verts=20)
    if door > 0.02:
        b.box(m.candle, (gx, gf - 0.045, 0.45), (0.62 * door, 0.03, 0.86), bevel=0.0)
    for k in range(9):
        a = math.pi * k / 8
        b.box(m.pale_stone, (gx + 0.45 * math.cos(a), gf - 0.06, 1.0 + 0.45 * math.sin(a)), (0.13, 0.1, 0.15), bevel=0.012, rot=(0, -a, 0))
    for e in (-1, 1):                                                        # the doors
        a = 1.35 * door
        c = Vector((gx + e * (0.38 - 0.19 * math.cos(a)), gf - 0.08 - 0.19 * math.sin(a), 0.55))
        b.box(m.wood, c, (0.37, 0.05, 1.05), bevel=0.012, rot=(0, 0, e * a))
        for z in (0.3, 0.8):
            b.box(m.iron, c + Vector((0, 0, z - 0.55)), (0.38, 0.065, 0.045), bevel=0.0, rot=(0, 0, e * a))
        torch(b, m, gx + e * 0.86, front - 0.05 if e > 0 else gf + 0.1, 1.05)
    for x in (hx + 0.82, hx + 1.24):
        lit_window(b, m, x, front - 0.02, 0.72, w=0.13, h=0.3)
    # The drum tower.
    round_tower(b, m, -1.56, 1.3, 0.56, 2.35, 1.35, flagged=True)
    banner(b, m, -1.56, 0.73, 1.9, w=0.36, h=0.95)
    # The drill yard: a wall round it, the ring, everything they hit.
    yy = -2.3
    for a, c in (((-1.95, yy), (-0.62, yy)), ((0.62, yy), (1.95, yy)), ((-1.95, yy), (-1.95, 0.55)), ((1.95, yy), (1.95, 0.35))):
        along = abs(c[0] - a[0]) > 0.1
        dims = (abs(c[0] - a[0]), 0.24) if along else (0.24, abs(c[1] - a[1]))
        b.box(m.stone, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0.24), (*dims, 0.48), bevel=0.02)
        b.box(m.pale_stone, ((a[0] + c[0]) / 2, (a[1] + c[1]) / 2, 0.5), (dims[0] + 0.08, dims[1] + 0.08, 0.08), bevel=0.02)
    for x in (-1.95, -0.62, 0.62, 1.95):
        b.box(m.stone, (x, yy, 0.36), (0.34, 0.34, 0.72), bevel=0.02)
        b.box(m.pale_stone, (x, yy, 0.75), (0.42, 0.42, 0.09), bevel=0.02)
        b.blob(m.pale_stone, (x, yy, 0.88), (0.12, 0.12, 0.12))
    rx, ry = 0.0, -1.12
    b.rod(m.sand, (rx, ry, 0.03), (rx, ry, 0.075), 0.98, verts=36)
    for k in range(26):
        a = k / 26 * math.tau
        b.box(m.timber, (rx + 1.0 * math.cos(a), ry + 1.0 * math.sin(a), 0.07), (0.1, 0.22, 0.11), bevel=0.02, rot=(0, 0, a))
    dummy(b, m, -1.5, -0.45)
    dummy(b, m, -1.45, -1.55, lean=0.07)
    archery_target(b, m, 1.5, -0.35)
    for k in range(3):                                                       # arrows in it
        u = Vector((1.42 + 0.09 * k, -0.53, 0.82 - 0.06 * k))
        b.rod(m.wood, u, u + Vector((0.03, -0.26, 0.1)), 0.012, verts=5)
        b.box(m.white, u + Vector((0.03, -0.26, 0.1)), (0.05, 0.05, 0.03), bevel=0.0)
    weapon_rack(b, m, 1.45, -1.5, w=0.7)
    barrel(b, m, 1.55, 0.22, r=0.16, h=0.42)
    for k in range(3):                                                       # swords stood in it
        b.rod(m.steel, (1.5 + 0.05 * k, 0.22, 0.4), (1.46 + 0.1 * k, 0.17, 0.82), 0.02, verts=5)
    standard(b, m, -0.95, yy + 0.02, 2.0, 0.42, 0.95)
    standard(b, m, 0.95, yy + 0.02, 2.0, 0.42, 0.95)
    if spar is not None:                                                     # one strikes as the other guards, and back
        q = spar % 1.0
        def blow(t):
            t = t % 1.0
            return 0.0 if t < 0.1 else ((t - 0.1) / 0.12) ** 2 if t < 0.22 else 1.0 if t < 0.32 else max(1.0 - (t - 0.32) / 0.3, 0.0)
        u, v = blow(q * 2 if q < 0.5 else 0.9), blow(q * 2 - 1 if q >= 0.5 else 0.9)
        turn = 0.35 * math.sin(q * math.tau)
        d = Vector((math.cos(turn), 0.75 * math.sin(turn), 0))
        gap = 0.47 - 0.05 * (u + v)
        p1, p2 = Vector((rx, ry, 0)) - d * gap + d * 0.1 * (u - v), Vector((rx, ry, 0)) + d * gap + d * 0.1 * (u - v)
        soldier(b, m, p1.x, p1.y, turn, 1.22, strike=u, guard=max(v, 0.25), lean=0.06 * u - 0.05 * v, mat=m.straw)
        soldier(b, m, p2.x, p2.y, turn + math.pi, 1.22, strike=v, guard=max(u, 0.25), lean=0.06 * v - 0.05 * u, mat=m.linen)
    yard(b, m, W, D, 7, lambda x, y: -2.15 < y < 2.4 and abs(x) < 2.05, tufts=22, stones=8)
    return [(hx, hy, hw, hd)], [(hx, hy, hw, hd), (gx, gf + 0.4, 1.4, 0.8), (-1.56, 1.3, 1.2, 1.2)]


def arched_window(b, m, x, y, z, w=0.2, h=0.5, mat=None):
    """A tall arched window glowing from inside, set in a stone surround, facing -y."""
    b.box(m.dark_stone, (x, y, z), (w + 0.12, 0.08, h + 0.08), bevel=0.02)
    b.box(mat or m.arcane, (x, y - 0.03, z - 0.03), (w, 0.06, h - 0.06), bevel=0.0)
    b.rod(mat or m.arcane, (x, y - 0.03, z + h / 2 - 0.06), (x, y - 0.06, z + h / 2 - 0.06), w / 2, verts=12)


def build_tower(b, g, m, spin=0.0):
    """A wizard's tower that has been added to more often than it's been measured: a leaning stone shaft, a
    timbered study jutting out over it, an observatory under a copper dome with its telescope out, and
    over that an orrery turning round a captive light. Rocks that have forgotten to fall go round it.
    spin (0..1) is one turn of all that turns."""
    W, D = footprint(2)
    g.box(m.turf, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    ty = 0.85
    g.rod(m.cobble, (0, -0.1, 0.0), (0, -0.1, 0.06), 1.95, verts=40)

    def mid(z):                                                              # where its middle has got to at this height
        return Vector((0.17 * math.sin(z * 0.85), ty + 0.07 * math.sin(z * 1.3), z))
    # The shaft.
    b.cone(m.dark_stone, (0, ty, 0), (0, ty, 0.6), 1.22, verts=28, radius2=0.98)
    for k in range(7):
        z0, z1 = 0.35 + 0.39 * k, 0.77 + 0.39 * k
        b.cone(m.stone, mid(z0), mid(z1), 0.94 - 0.045 * k, verts=26, radius2=0.9 - 0.045 * k)
    b.rod(m.pale_stone, mid(1.85), mid(1.95), 0.83, verts=26)
    for x, z in ((-0.3, 2.25), (0.36, 1.72)):
        p = mid(z)
        lit_window(b, m, p.x + x, p.y - 0.72, z, w=0.13, h=0.3)
    for k in range(4):                                                       # buttresses
        a = -2.7 + k * 1.35
        d = Vector((math.cos(a), math.sin(a), 0))
        b.box(m.pale_stone, Vector((0, ty, 0.45)) + d * 1.08, (0.42, 0.28, 0.9), bevel=0.03, rot=(0, 0, a))
        b.box(m.pale_stone, Vector((0, ty, 1.0)) + d * 0.98, (0.26, 0.22, 0.5), bevel=0.03, rot=(0, 0.35, a))
    # The study: plaster and oak on brackets, a lamp in every window.
    c = mid(3.45)
    zs, ze, rr = 3.05, 3.85, 0.94
    b.cone(m.timber, mid(2.8), Vector((c.x, c.y, zs)), 0.68, verts=26, radius2=rr)
    b.rod(m.plaster, (c.x, c.y, zs), (c.x, c.y, ze), rr, verts=30)
    for z in (zs + 0.04, ze - 0.04):
        b.rod(m.timber, (c.x, c.y, z - 0.05), (c.x, c.y, z + 0.05), rr + 0.05, verts=30)
    n = 12
    for k in range(n):
        a = k / n * math.tau + 0.13
        d = Vector((math.cos(a), math.sin(a), 0))
        b.box(m.timber, Vector((c.x, c.y, 3.45)) + d * (rr + 0.02), (0.07, 0.1, 0.8), bevel=0.01, rot=(0, 0, a))
        b.rod(m.timber, Vector((c.x, c.y, 2.62)) + d * 0.64, Vector((c.x, c.y, zs)) + d * (rr - 0.03), 0.04, verts=6)
        w = a + math.pi / n
        if math.sin(w) < 0.25:
            e = Vector((math.cos(w), math.sin(w), 0))
            b.box(m.arcane if k % 2 else m.candle, Vector((c.x, c.y, 3.47)) + e * (rr + 0.0), (0.05, 0.2, 0.42), bevel=0.0, rot=(0, 0, w))
            b.box(m.timber, Vector((c.x, c.y, 3.47)) + e * (rr + 0.03), (0.03, 0.03, 0.42), bevel=0.0, rot=(0, 0, w))
    for k in range(6):                                                       # its skirt of tiles, in the team colour
        z, q = ze + 0.02 + 0.085 * k, rr + 0.17 - 0.095 * k
        b.cone(m.roof_y, (c.x, c.y, z), (c.x, c.y, z + 0.13), q, verts=30, radius2=q - 0.15)
    # The observatory.
    o = mid(4.4)
    b.rod(m.pale_stone, (o.x, o.y, 4.2), (o.x, o.y, 4.66), 0.56, verts=26)
    b.rod(m.brass, (o.x, o.y, 4.63), (o.x, o.y, 4.7), 0.62, verts=26)
    b.blob(m.copper, (o.x, o.y, 4.68), (0.59, 0.59, 0.56))
    for k in range(10):                                                      # seams in the copper
        a = k / 10 * math.tau
        pts = [Vector((o.x + 0.6 * math.cos(e) * math.cos(a), o.y + 0.6 * math.cos(e) * math.sin(a), 4.68 + 0.57 * math.sin(e))) for e in (0.0, 0.4, 0.8, 1.2, 1.5)]
        for u, v in zip(pts, pts[1:]):
            b.rod(m.copper_rib, u, v, 0.02, verts=5)
    d = Vector((0.5, -0.72, 0.62)).normalized()                              # the slit and the telescope through it
    t0 = Vector((o.x, o.y, 4.74))
    b.box(m.window, t0 + d * 0.48, (0.28, 0.4, 0.32), bevel=0.02, rot=(0.7, 0, 0.6))
    for a0, a1, q0, q1 in ((0.35, 0.72, 0.15, 0.15), (0.72, 1.02, 0.125, 0.125), (1.0, 1.24, 0.1, 0.11)):
        b.cone(m.brass, t0 + d * a0, t0 + d * a1, q0, verts=16, radius2=q1)
    b.rod(m.arcane_dim, t0 + d * 1.23, t0 + d * 1.26, 0.09, verts=14)
    # The orrery.
    oc = Vector((o.x, o.y, 5.9))
    b.rod(m.brass, (o.x, o.y, 5.2), (o.x, o.y, 5.5), 0.045, verts=8)
    b.cone(m.brass, (o.x, o.y, 5.48), (o.x, o.y, 5.6), 0.05, verts=12, radius2=0.15)
    b.blob(m.arcane, oc, (0.21, 0.21, 0.24))
    turn = spin * math.tau
    for k, (rad, tilt) in enumerate(((0.4, 0.35), (0.54, -0.6), (0.68, 0.15))):
        a = turn * (1 if k % 2 == 0 else -1) + k
        hoop(b, m.brass, oc, rad, 0.024, tilt, a)
        q = turn * (2 if k == 0 else -1 if k == 1 else 1) + k * 2.1
        p = Vector((rad * math.cos(q), rad * math.sin(q) * math.cos(tilt), rad * math.sin(q) * math.sin(tilt)))
        p = oc + Vector((p.x * math.cos(a) - p.y * math.sin(a), p.x * math.sin(a) + p.y * math.cos(a), p.z))
        b.blob((m.brass, m.banner, m.crystal)[k], p, ((0.07, 0.07, 0.07), (0.095, 0.095, 0.095), (0.06, 0.06, 0.06))[k])
    # A turret hung off its shoulder, under a tall crooked hat.
    tx, ty2 = c.x - 1.0, c.y - 0.5
    b.cone(m.pale_stone, (tx + 0.3, ty2 + 0.15, 1.72), (tx, ty2, 2.3), 0.05, verts=16, radius2=0.36)
    b.rod(m.stone, (tx, ty2, 2.28), (tx, ty2, 3.15), 0.36, verts=18)
    b.rod(m.pale_stone, (tx, ty2, 3.1), (tx, ty2, 3.18), 0.41, verts=18)
    lit_window(b, m, tx, ty2 - 0.36, 2.78, w=0.12, h=0.28)
    hat = [Vector((tx, ty2, 3.15)), Vector((tx - 0.02, ty2, 3.55)), Vector((tx - 0.07, ty2, 3.95)), Vector((tx - 0.17, ty2, 4.28)), Vector((tx - 0.34, ty2 - 0.02, 4.44))]
    for (u, v), (q0, q1) in zip(zip(hat, hat[1:]), ((0.5, 0.34), (0.35, 0.2), (0.21, 0.1), (0.1, 0.03))):
        b.cone(m.roof_y, u, v, q0, verts=20, radius2=q1, smooth=True)
    b.blob(m.gold, hat[-1], (0.05, 0.05, 0.05))
    for k in range(3):
        b.blob(m.gold, (tx + 0.2 * math.sin(k * 2.0) - 0.05, ty2 - 0.36 + 0.09 * k, 3.4 + 0.2 * k), (0.035, 0.02, 0.035))
    # The door, and steps up to it.
    fy = ty - 1.0
    for k in range(4):
        b.rod(m.pale_stone, (0.1, fy + 0.12, 0.0), (0.1, fy + 0.12, 0.34 - 0.085 * k), 0.42 + 0.15 * k, verts=24)
    b.box(m.dark_stone, (0.1, fy + 0.02, 0.86), (0.82, 0.24, 1.1), bevel=0.04)
    b.rod(m.dark_stone, (0.1, fy - 0.09, 1.38), (0.1, fy + 0.14, 1.38), 0.41, verts=20)
    b.box(m.wood, (0.1, fy - 0.09, 0.82), (0.54, 0.06, 0.94), bevel=0.01)
    b.rod(m.wood, (0.1, fy - 0.12, 1.28), (0.1, fy - 0.06, 1.28), 0.27, verts=18)
    b.blob(m.arcane, (0.1, fy - 0.14, 1.3), (0.09, 0.03, 0.09))
    for z in (0.6, 1.0):
        b.box(m.brass, (0.1, fy - 0.125, z), (0.54, 0.02, 0.045), bevel=0.0)
    banner(b, m, 0.78, fy + 0.27, 2.3, w=0.36, h=1.1)
    banner(b, m, -0.52, fy + 0.17, 2.2, w=0.34, h=1.0)
    # What goes round it.
    for k in range(5):
        a = turn + k / 5 * math.tau + 0.5
        z = 1.7 + 0.5 * k + 0.12 * math.sin(turn * 2 + k)
        q = 1.62 - 0.05 * k
        p = Vector((c.x + q * math.cos(a), c.y - 0.1 + q * 0.92 * math.sin(a), z))
        w = (0.17, 0.12, 0.19, 0.13, 0.15)[k]
        b.blob(m.rock, p, (w, w * 0.85, w * 0.75), rot=(k, a, 0.5))
        b.blob(m.leaves, p + Vector((0, 0, w * 0.5)), (w * 0.75, w * 0.65, w * 0.35))
        b.cone(m.arcane_dim, p - Vector((0, 0, w * 0.45)), p - Vector((0, 0, w * 1.7)), w * 0.45, verts=7)
    # The sign cut in the floor before the door, and his odds and ends.
    sx, sy = 0.1, -1.62
    hoop(b, m.arcane_dim, (sx, sy, 0.075), 0.72, 0.022)
    hoop(b, m.arcane_dim, (sx, sy, 0.075), 0.56, 0.014)
    for k in range(8):                                                       # two squares, the eight winds
        a0, a1 = k * math.pi / 4, (k + 2) * math.pi / 4
        b.rod(m.arcane_dim, (sx + 0.56 * math.cos(a0), sy + 0.56 * math.sin(a0), 0.075), (sx + 0.56 * math.cos(a1), sy + 0.56 * math.sin(a1), 0.075), 0.013, verts=5)
    b.blob(m.arcane_dim, (sx, sy, 0.075), (0.12, 0.12, 0.015))
    kx, ky = -1.38, -0.75                                                    # a cauldron
    for k in range(3):
        a = k * 2.1
        b.rod(m.timber, (kx + 0.3 * math.cos(a), ky + 0.26 * math.sin(a), 0), (kx, ky, 0.98), 0.026, verts=6)
    b.blob(m.iron, (kx, ky, 0.36), (0.25, 0.25, 0.22))
    b.rod(m.arcane, (kx, ky, 0.47), (kx, ky, 0.51), 0.19, verts=18)
    hoop(b, m.iron, (kx, ky, 0.51), 0.21, 0.03)
    for k in range(4):
        b.rod(m.timber, (kx + 0.16 * math.cos(k * 1.6), ky + 0.16 * math.sin(k * 1.6), 0.06), (kx, ky, 0.13), 0.03, verts=6)
    for k, (x, y, h, mat) in enumerate(((1.42, -0.62, 0.09, m.red), (1.44, -0.6, 0.18, m.banner), (1.4, -0.63, 0.26, m.wood), (1.45, -0.6, 0.33, m.banner))):    # books
        b.box(mat, (x, y, h), (0.36, 0.26, 0.075), bevel=0.012, rot=(0, 0, 0.3 * k - 0.4))
        b.box(m.linen, (x, y, h), (0.345, 0.27, 0.05), bevel=0.0, rot=(0, 0, 0.3 * k - 0.4))
    b.blob(m.arcane_dim, (1.44, -0.6, 0.47), (0.1, 0.1, 0.1))
    for x, y, w, l in ((-1.55, -1.75, 0.2, 0.42), (1.6, -1.6, 0.22, 0.5), (1.72, 0.35, 0.18, 0.36), (-1.75, 0.55, 0.2, 0.45)):          # crystals growing out of the ground
        for k in range(4):
            a = k * 1.7 + x
            b.cone(m.crystal if k % 2 else m.arcane_dim, (x, y, 0), (x + w * math.cos(a), y + w * 0.8 * math.sin(a), l * (1 - 0.16 * k)), 0.075, verts=5)
    yard(b, m, W, D, 13, lambda x, y: math.hypot(x, y + 0.1) < 1.9, tufts=26, stones=8)
    rects = [(0, ty, 2.1, 2.1)]
    return rects, rects + [(0, ty, 2.7, 2.7)]


def anvil(b, m, x, y):
    b.rod(m.wood, (x, y, 0.0), (x, y, 0.34), 0.17, verts=12)                     # stump
    b.box(m.iron, (x, y, 0.42), (0.18, 0.14, 0.16), bevel=0.02)                   # waist
    b.box(m.iron, (x, y, 0.53), (0.44, 0.17, 0.08), bevel=0.02)                   # face
    b.cone(m.iron, (x + 0.22, y, 0.53), (x + 0.4, y, 0.55), 0.06, verts=8)        # horn
    b.rod(m.wood, (x - 0.05, y + 0.02, 0.6), (x - 0.25, y + 0.12, 0.64), 0.018, verts=6)  # hammer
    b.box(m.iron, (x - 0.04, y + 0.015, 0.61), (0.1, 0.06, 0.06), bevel=0.01)


def armor_stand(b, m, x, y):
    b.rod(m.wood, (x, y, 0.0), (x, y, 1.25), 0.03, verts=8)
    b.box(m.wood, (x, y, 0.02), (0.36, 0.08, 0.05), bevel=0.01)
    b.box(m.wood, (x, y, 0.02), (0.08, 0.36, 0.05), bevel=0.01)
    b.rod(m.wood, (x, y - 0.24, 1.08), (x, y + 0.24, 1.08), 0.022, verts=6)       # shoulders
    b.blob(m.steel, (x - 0.03, y, 0.92), (0.15, 0.2, 0.24))                       # breastplate
    b.box(m.banner, (x - 0.06, y, 0.62), (0.18, 0.3, 0.2), bevel=0.02)            # team tabard
    for s in (-1, 1):
        b.blob(m.steel, (x - 0.03, y + s * 0.22, 1.06), (0.1, 0.1, 0.07))         # pauldrons
    b.rod(m.steel, (x, y, 1.2), (x, y, 1.42), 0.11, verts=14)                     # helm
    b.blob(m.steel, (x, y, 1.42), (0.11, 0.11, 0.05))


def frustum(b, mat, cx, cy, z0, z1, w0, w1):
    """A square tower shaft from width w0 at z0 tapering to w1 at z1."""
    h0, h1 = w0 / 2, w1 / 2
    v = [(cx - h0, cy - h0, z0), (cx + h0, cy - h0, z0), (cx + h0, cy + h0, z0), (cx - h0, cy + h0, z0),
         (cx - h1, cy - h1, z1), (cx + h1, cy - h1, z1), (cx + h1, cy + h1, z1), (cx - h1, cy + h1, z1)]
    return mesh(b, mat, v, [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])


def build_watchtower(b, g, m):
    """A tower to shoot from: a battered stone foot in a ring of stakes, a fighting deck jutting out on
    brackets with two archers at its battlements, a beacon burning, and a steep little roof behind them."""
    W, D = footprint(1)
    g.box(m.turf, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    ty, top = 0.28, 2.75
    b.box(m.dark_stone, (0, ty, 0.2), (1.42, 1.42, 0.4), bevel=0.04)
    frustum(b, m.dark_stone, 0, ty, 0.38, 0.95, 1.34, 1.06)
    frustum(b, m.stone, 0, ty, 0.9, top, 1.06, 0.96)
    for sx in (-1, 1):
        quoins(b, m.pale_stone, sx * 0.5, ty - 0.49, 0.95, top, 0.14)
    front = ty - 0.52
    b.rod(m.pale_stone, (0, ty, 1.78), (0, ty, 1.86), 0.74, verts=4)
    for z, x in ((1.35, 0.24), (2.2, -0.24)):
        b.box(m.pale_stone, (x, front - 0.0, z), (0.2, 0.06, 0.42), bevel=0.015)
        b.box(m.window, (x, front - 0.03, z), (0.075, 0.05, 0.32), bevel=0.0)
    # The deck.
    pw, pz = 1.72, top + 0.12
    for sx in (-1, 0, 1):
        for sy in (-1, 1):
            b.rod(m.timber, (sx * 0.42, ty + sy * 0.46, top - 0.42), (sx * 0.72, ty + sy * pw / 2, top + 0.06), 0.045, verts=7)
    b.box(m.timber, (0, ty, top + 0.04), (pw + 0.02, pw + 0.02, 0.1), bevel=0.02)
    b.box(m.planks_floor, (0, ty, pz), (pw, pw, 0.06), bevel=0.01)
    h = pw / 2 - 0.06
    for a, c in (((-h, -h), (h, -h)), ((-h, -h), (-h, h)), ((h, -h), (h, h)), ((-h, h), (h, h))):
        along = abs(c[0] - a[0]) > 0.1
        at = ((a[0] + c[0]) / 2, ty + (a[1] + c[1]) / 2, pz + 0.16)
        b.box(m.planks, at, (2 * h + 0.12, 0.09, 0.3) if along else (0.09, 2 * h + 0.12, 0.3), bevel=0.01)
        for k in range(4):                                                   # merlons of plank
            f = k / 3
            b.box(m.wood, (a[0] + (c[0] - a[0]) * f, ty + a[1] + (c[1] - a[1]) * f, pz + 0.38), (0.26, 0.1, 0.24) if along else (0.1, 0.26, 0.24), bevel=0.015)
    for x in (-0.42, 0.42):                                                  # shields hung on the front of it
        b.blob(m.gold, (x, ty - h - 0.07, pz + 0.16), (0.15, 0.03, 0.16))
        b.blob(m.banner, (x, ty - h - 0.09, pz + 0.16), (0.12, 0.035, 0.13))
    banner(b, m, 0.0, front - 0.0, 2.45, w=0.36, h=1.05)
    # The roof, over the back half of it.
    rz, ry = pz + 0.98, ty + 0.42
    for sx in (-1, 1):
        for y in (ry - 0.38, ry + 0.38):
            b.rod(m.timber, (sx * 0.66, y, pz), (sx * 0.66, y, rz + 0.02), 0.045, verts=8)
    courses(b, m.roof, (0, ry, rz), 1.32, 0.86, 0.6, over=0.13, rows=5, gable=m.planks, ridge=m.timber, trim=m.timber, finial=m.gold)
    b.rod(m.brass, (0.0, ry - 0.36, rz - 0.06), (0.0, ry - 0.36, rz - 0.2), 0.03, verts=8)              # the alarm bell
    b.cone(m.brass, (0.0, ry - 0.36, rz - 0.36), (0.0, ry - 0.36, rz - 0.16), 0.11, verts=14, radius2=0.05)
    flag(b, m, (-0.72, ty + 0.72, rz + 0.1), 0.95, w=0.5, h=0.3)
    # The archers.
    for x, look in ((-0.36, -1.85), (0.3, -1.25)):
        y, z, c, s_ = ty - 0.42, pz + 0.03, math.cos(look), math.sin(look)

        def on(f, l, w):
            return Vector((x + f * c - l * s_, y + f * s_ + l * c, z + w))
        b.cone(m.banner, on(0, 0, 0.0), on(0, 0, 0.5), 0.15, verts=12, radius2=0.115, smooth=True)
        b.blob(m.wood, on(0, 0, 0.5), (0.115, 0.14, 0.07))
        b.blob(m.skin, on(0.02, 0, 0.66), (0.075,) * 3)
        b.blob(m.banner, on(-0.02, 0, 0.7), (0.095, 0.095, 0.09))
        grip = on(0.32, 0.05, 0.52)
        b.rod(m.wood, on(0, 0.12, 0.5), grip, 0.035, verts=7)
        b.rod(m.wood, on(0, -0.13, 0.5), on(0.08, -0.05, 0.53), 0.035, verts=7)
        last = None
        for q in range(9):                                                   # a drawn bow
            a = -1.15 + 2.3 * q / 8
            p = grip + Vector((c * 0.12 * (math.cos(a) - 1), s_ * 0.12 * (math.cos(a) - 1), 0.3 * math.sin(a)))
            if last is not None:
                b.rod(m.timber, last, p, 0.017, verts=5)
            last = p
        b.rod(m.wood, on(0.05, -0.02, 0.53), on(0.46, 0.03, 0.53), 0.01, verts=5)
    # The beacon.
    bx, by = 0.68, ty - 0.68
    b.cone(m.iron, (bx, by, pz + 0.42), (bx, by, pz + 0.62), 0.07, verts=10, radius2=0.17)
    b.blob(m.coals, (bx, by, pz + 0.63), (0.14, 0.14, 0.06))
    for k in range(5):
        a = k * 1.3
        b.cone(m.flame, (bx + 0.06 * math.cos(a), by + 0.06 * math.sin(a), pz + 0.62), (bx + 0.03 * math.cos(a), by, pz + 0.84 + 0.05 * (k % 3)), 0.055, verts=7)
    # Its foot: door, stakes, spare arrows.
    b.box(m.pale_stone, (0.02, ty - 0.73, 0.46), (0.52, 0.1, 0.84), bevel=0.02)
    b.box(m.wood, (0.02, ty - 0.79, 0.43), (0.36, 0.05, 0.74), bevel=0.01)
    for z in (0.25, 0.6):
        b.box(m.iron, (0.02, ty - 0.82, z), (0.36, 0.02, 0.045), bevel=0.0)
    for k in range(13):
        a = -math.pi * 0.98 + k * math.pi * 0.98 * 2 / 12
        if abs(a + math.pi / 2) < 0.42:
            continue
        x, y = 0.93 * math.cos(a), ty - 0.12 + 1.02 * math.sin(a)
        d = Vector((math.cos(a), math.sin(a), 0))
        u = Vector((x, y, 0)) - d * 0.12
        b.cone(m.timber, u, u + d * 0.26 + Vector((0, 0, 0.56)), 0.055, verts=7, radius2=0.045)
        b.cone(m.fresh_wood, u + d * 0.26 + Vector((0, 0, 0.56)), u + d * 0.33 + Vector((0, 0, 0.72)), 0.045, verts=7)
    barrel(b, m, 0.42, -0.92, r=0.13, h=0.34)
    for k in range(6):
        a = k * 1.05
        p = Vector((0.42 + 0.06 * math.cos(a), -0.92 + 0.06 * math.sin(a), 0.3))
        b.rod(m.wood, p, p + Vector((0.05 * math.cos(a), 0.04 * math.sin(a), 0.34)), 0.01, verts=5)
        b.box(m.white, p + Vector((0.05 * math.cos(a), 0.04 * math.sin(a), 0.32)), (0.035, 0.035, 0.07), bevel=0.0)
    yard(b, m, W, D, 17, lambda x, y: math.hypot(x, y - ty) < 0.95 or abs(x) < 0.3, tufts=12, stones=5)
    rects = [(0, ty, 1.3, 1.3)]
    return rects, rects + [(0, ty, pw, pw)]


ANVIL = (0.42, -1.02, 1.55)      # where the armourer works, and how big


def build_armory(b, g, m, swing=None):
    """The armoury: a great brick furnace with its mouth open on the yard and a stack above it, a smithy
    roofed in oak shakes on one side and the finishing shop under team tiles on the other, a sword as
    long as a man for a sign. swing puts the armourer at his anvil."""
    W, D = footprint(2)
    g.box(m.turf, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    g.box(m.cobble, (0, -0.35, 0.035), (W - 0.4, D - 1.0, 0.05), bevel=0.04)
    # The furnace, in the middle of everything.
    fx, fy = -0.12, 0.72
    b.box(m.dark_stone, (fx, fy + 0.35, 0.16), (1.62, 1.5, 0.32), bevel=0.04)
    frustum(b, m.redbrick, fx, fy + 0.35, 0.25, 1.75, 1.5, 1.22)
    frustum(b, m.redbrick, fx, fy + 0.42, 1.7, 2.35, 1.22, 0.74)
    frustum(b, m.redbrick, fx, fy + 0.42, 2.3, 4.0, 0.72, 0.56)
    for z, w in ((1.72, 1.32), (2.36, 0.84), (3.2, 0.74), (4.0, 0.72)):
        b.box(m.dark_stone, (fx, fy + (0.35 if z < 2 else 0.42), z), (w, w, 0.1), bevel=0.02)
    b.box(m.soot, (fx, fy + 0.42, 4.06), (0.44, 0.44, 0.04), bevel=0.0)
    b.box(m.coals, (fx, fy + 0.42, 4.08), (0.34, 0.34, 0.03), bevel=0.0)
    ff = fy - 0.4
    for e in (-1, 1):                                                        # iron straps
        b.box(m.iron, (fx + e * 0.6, ff + 0.0, 0.95), (0.08, 0.07, 1.4), bevel=0.01, rot=(-0.09, 0, 0))
    b.box(m.iron, (fx, ff + 0.03, 1.5), (1.32, 0.06, 0.09), bevel=0.01)
    b.box(m.gateway, (fx, ff - 0.02, 0.62), (0.86, 0.1, 0.7), bevel=0.0)
    b.rod(m.gateway, (fx, ff - 0.07, 0.96), (fx, ff + 0.04, 0.96), 0.43, verts=22)
    b.blob(m.coals, (fx, ff - 0.05, 0.52), (0.37, 0.12, 0.26))
    b.blob(m.flame, (fx, ff - 0.08, 0.5), (0.24, 0.09, 0.2))
    for k in range(6):
        x = fx - 0.3 + 0.12 * k
        b.cone(m.flame if k % 2 else m.coals, (x, ff - 0.09, 0.55), (x + 0.03, ff - 0.09, 0.92 + 0.12 * math.sin(k * 2.0)), 0.075, verts=7)
    for k in range(9):
        a = math.pi * k / 8
        b.box(m.pale_stone, (fx + 0.5 * math.cos(a), ff - 0.06, 0.96 + 0.5 * math.sin(a)), (0.14, 0.12, 0.17), bevel=0.012, rot=(0, -a, 0))
    b.box(m.dark_stone, (fx, ff - 0.24, 0.17), (1.15, 0.42, 0.3), bevel=0.03)
    for k in range(7):                                                       # a horn and hot iron lying on the hearthstone
        b.blob(m.coals, (fx - 0.42 + 0.14 * k, ff - 0.24 + 0.05 * math.sin(k * 2.2), 0.33), (0.07, 0.06, 0.04))
    b.box(m.coals, (fx + 0.12, ff - 0.36, 0.35), (0.07, 0.42, 0.04), bevel=0.0, rot=(0, 0, 0.35))
    # The smithy, left: shakes, open to the yard.
    sx, sy = -1.38, 0.95
    b.box(m.stone, (sx, sy + 0.72, 0.65), (1.3, 0.24, 1.3), bevel=0.02)
    b.box(m.stone, (sx - 0.6, sy + 0.1, 0.45), (0.2, 1.3, 0.9), bevel=0.02)
    for y in (sy - 0.55, sy + 0.1):
        b.rod(m.timber, (sx - 0.58, y, 0), (sx - 0.58, y, 1.38), 0.06, verts=8)
    b.rod(m.timber, (sx + 0.5, sy - 0.55, 0), (sx + 0.5, sy - 0.55, 1.38), 0.06, verts=8)
    b.box(m.timber, (sx, sy - 0.56, 1.36), (1.4, 0.12, 0.12), bevel=0.01)
    courses(b, m.shake, (sx, sy + 0.08, 1.4), 1.28, 1.45, 0.78, over=0.14, rows=7, gable=m.planks, ridge=m.timber, trim=m.timber)
    # its bellows, breathing into the furnace
    b.box(m.wood, (sx + 0.32, sy - 0.12, 0.5), (0.5, 0.42, 0.06), bevel=0.02, rot=(0, 0.2, 0))
    b.box(m.hide, (sx + 0.32, sy - 0.12, 0.42), (0.46, 0.38, 0.14), bevel=0.05, rot=(0, 0.1, 0))
    b.box(m.wood, (sx + 0.32, sy - 0.12, 0.33), (0.5, 0.42, 0.05), bevel=0.02)
    # The shop, right: timbered, under the team's tiles, finished work hung out along the front.
    hx, hy, hw, hd = 1.24, 1.2, 1.35, 1.6
    hf = hy - hd / 2
    b.box(m.dark_stone, (hx, hy, 0.12), (hw + 0.1, hd + 0.1, 0.24), bevel=0.03)
    b.box(m.stone, (hx, hy, 0.55), (hw, hd, 1.1), bevel=0.02)
    quoins(b, m.pale_stone, hx + hw / 2, hf, 0.2, 1.1, 0.16)
    b.box(m.plaster, (hx, hy, 1.42), (hw + 0.12, hd + 0.12, 0.66), bevel=0.02)
    half_timber(b, m, hx - hw / 2 - 0.06, hx + hw / 2 + 0.06, hf - 0.08, 1.1, 1.75, 4)
    courses(b, m.roof_y, (hx, hy, 1.75), hd + 0.12, hw + 0.12, 0.95, axis="y", over=0.17, rows=6, gable=m.plaster, ridge=m.timber, trim=m.timber, finial=m.gold)
    lit_window(b, m, hx, hf - 0.08, 2.02, w=0.17, h=0.26)
    b.box(m.wood, (hx - 0.3, hf - 0.03, 0.5), (0.42, 0.06, 0.84), bevel=0.01)
    for z in (0.3, 0.68):
        b.box(m.iron, (hx - 0.3, hf - 0.07, z), (0.42, 0.02, 0.05), bevel=0.0)
    for k in range(5):                                                       # a striped awning over the counter
        b.box(m.banner if k % 2 == 0 else m.white, (hx + 0.06 + 0.155 * k, hf - 0.24, 1.03), (0.155, 0.5, 0.04), bevel=0.0, rot=(0.45, 0, 0))
    b.box(m.wood, (hx + 0.36, hf - 0.24, 0.42), (0.76, 0.3, 0.07), bevel=0.01)
    b.box(m.planks, (hx + 0.36, hf - 0.2, 0.2), (0.7, 0.2, 0.4), bevel=0.01)
    for k in range(3):
        b.blob(m.steel, (hx + 0.12 + 0.24 * k, hf - 0.26, 0.55), (0.09, 0.09, 0.1))            # helms in a row
        b.blob(m.banner, (hx + 0.12 + 0.24 * k, hf - 0.24, 0.65), (0.03, 0.07, 0.05))
    # The sign, a sword the length of a man hung from its post, and everything standing about the yard.
    b.rod(m.timber, (1.72, -1.05, 0), (1.72, -1.05, 1.95), 0.06, verts=8)
    b.rod(m.timber, (1.78, -1.05, 1.86), (0.92, -1.05, 1.86), 0.05, verts=8)
    b.rod(m.timber, (1.72, -1.05, 1.45), (1.4, -1.05, 1.84), 0.03, verts=6)
    b.box(m.steel, (1.24, -1.07, 1.2), (0.2, 0.05, 1.0), bevel=0.02)
    b.cone(m.steel, (1.24, -1.07, 0.71), (1.24, -1.07, 0.45), 0.1, verts=4)
    b.box(m.pale_stone, (1.24, -1.1, 1.2), (0.05, 0.03, 0.86), bevel=0.0)
    b.box(m.gold, (1.24, -1.07, 1.7), (0.5, 0.09, 0.1), bevel=0.03)
    b.rod(m.banner, (1.24, -1.07, 1.72), (1.24, -1.07, 1.98), 0.045, verts=8)
    b.blob(m.gold, (1.24, -1.07, 2.02), (0.075, 0.075, 0.075))
    ax, ay, k = ANVIL
    q = Bigger(b, ax, ay, k)
    q.rod(m.timber, (ax, ay, 0), (ax, ay, 0.2), 0.12, verts=12)
    q.box(m.steel, (ax, ay, 0.25), (0.15, 0.09, 0.08), bevel=0.01)
    q.box(m.steel, (ax, ay, 0.32), (0.28, 0.11, 0.06), bevel=0.015)
    q.cone(m.steel, (ax + 0.12, ay, 0.32), (ax + 0.25, ay, 0.335), 0.035, verts=8)
    if swing is not None:
        smith(b, m, ax - 0.03, ay + 0.02, k, swing)
    b.box(m.wood, (-0.95, -1.05, 0.2), (0.92, 0.42, 0.4), bevel=0.03, rot=(0, 0, 0.1))          # the quench
    b.box(m.water, (-0.95, -1.05, 0.38), (0.8, 0.3, 0.05), bevel=0.0, rot=(0, 0, 0.1))
    grindstone(b, m, -1.55, -0.45, 1.15)
    armor_stand(b, m, -1.72, -1.5)
    armor_stand(b, m, -1.25, -1.85)
    weapon_rack(b, m, 0.0, -2.05, w=0.9)
    for j in range(3):                                                       # shields leaning in a row
        x = 1.0 + 0.36 * j
        d = Vector((0.0, -0.1, 0.05))
        b.rod(m.gold, (x, -1.95, 0.24), Vector((x, -1.95, 0.24)) + d * 0.5, 0.2, verts=20)
        b.rod(m.banner, Vector((x, -1.95, 0.24)) + d * 0.3, Vector((x, -1.95, 0.24)) + d * 0.8, 0.165, verts=20)
        b.blob(m.steel, Vector((x, -1.95, 0.24)) + d * 0.85, (0.055,) * 3)
    for x, y, r_ in ((-1.9, 0.02, 0.17), (-1.78, -0.1, 0.12), (-1.66, 0.05, 0.15), (-1.86, -0.2, 0.1)):   # a heap of coal
        b.blob(m.soot, (x, y, r_ * 0.6), (r_, r_ * 0.9, r_ * 0.75))
    yard(b, m, W, D, 23, lambda x, y: abs(x) < 2.0 and -2.2 < y < 2.2, tufts=22, stones=6)
    return [(fx, fy + 0.35, 1.5, 1.5), (hx, hy, hw, hd)], [(fx, fy + 0.35, 1.5, 1.5), (hx, hy, hw, hd), (sx, sy, 1.3, 1.5)]


def beast_skull(b, m, x, y, z, s=1.0):
    """A great horned skull mounted on a wall facing -y: brow, long snout, dark eye holes, two
    curling horns."""
    bone = m.bone
    b.blob(bone, (x, y - 0.12 * s, z), (0.3 * s, 0.2 * s, 0.24 * s))
    b.box(bone, (x, y - 0.32 * s, z - 0.12 * s), (0.26 * s, 0.4 * s, 0.16 * s), bevel=0.05 * s)
    for sx in (-1, 1):
        b.blob(m.window, (x + sx * 0.12 * s, y - 0.28 * s, z + 0.04 * s), (0.06 * s, 0.04 * s, 0.05 * s))
        prev = (x + sx * 0.22 * s, y - 0.1 * s, z + 0.12 * s)
        for k in range(1, 6):  # each horn sweeps out, up and curls forward
            a = k / 5
            at = (x + sx * (0.22 + 0.32 * a) * s, y - (0.1 + 0.18 * a * a) * s, z + (0.12 + 0.42 * math.sin(a * 2.2)) * s)
            b.rod(bone, prev, at, (0.07 - 0.011 * k) * s, verts=10)
            prev = at


def hay_bale(b, m, x, y, z=0.0, rot=0.0):
    b.box(m.straw, (x, y, z + 0.17), (0.6, 0.36, 0.34), bevel=0.05, rot=(0, 0, rot))


def build_bestiary(b, g, m, nod=(0.0, 0.0, 0.0), gate=0.0, breath=0.0):
    """A mews on one side, something else on the other. A long thatched shed with Grey Hawks looking out
    over their half-doors; a gatehouse in the team colour; and a domed den of black stone with claw
    marks round its grate, scorched sand in front of it, a clutch of eggs on the coals. nod dips each
    hawk's head, gate lifts the grate and breath is how hot it burns behind it."""
    W, D = footprint(3)
    g.box(m.turf, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.02)
    g.box(m.cobble, (0.0, 0.55, 0.035), (W - 0.8, 1.4, 0.05), bevel=0.04)
    # The stable.
    hx, hy, hw, hd = -1.5, 1.95, 3.2, 1.9
    front = hy - hd / 2
    b.box(m.dark_stone, (hx, hy, 0.14), (hw + 0.12, hd + 0.12, 0.28), bevel=0.03)
    b.box(m.stone, (hx, hy, 0.5), (hw, hd, 1.0), bevel=0.02)
    quoins(b, m.pale_stone, hx - hw / 2, front, 0.2, 1.0, 0.18)
    b.box(m.planks, (hx, hy, 1.32), (hw + 0.08, hd + 0.08, 0.66), bevel=0.02)
    thatched(b, m, (hx, hy, 1.64), hw + 0.1, hd + 0.02, 1.1, over=0.12)
    for k in range(3):                                                       # the stalls
        x = hx - 1.02 + 1.02 * k
        b.box(m.timber, (x, front - 0.03, 0.86), (0.8, 0.09, 1.5), bevel=0.02)
        b.box(m.gateway, (x, front - 0.06, 0.88), (0.64, 0.07, 1.36), bevel=0.0)
        b.box(m.wood, (x, front - 0.13, 0.42), (0.66, 0.07, 0.72), bevel=0.015)
        for e in (-1, 1):
            b.rod(m.timber, (x - 0.28 * e, front - 0.175, 0.12), (x + 0.28 * e, front - 0.175, 0.72), 0.026, verts=5)
        perched_hawk(b, m, x + 0.03 * (k - 1), front - 0.3, 1.05, nod[k], 1.0 if k != 1 else 0.94)
        b.ring(m.iron, (x + 0.46, front - 0.07, 1.2), 0.075, 0.018, axis="Y")
    for x in (hx - 0.52, hx + 0.52):                                         # lamps between them
        torch(b, m, x, front - 0.04, 1.3)
    # The gatehouse between the two.
    gx, gy = 0.55, 1.85
    b.box(m.stone, (gx, gy, 0.95), (1.05, 1.7, 1.9), bevel=0.02)
    for e in (-1, 1):
        quoins(b, m.pale_stone, gx + e * 0.52, gy - 0.85, 0.1, 1.9, 0.18)
    b.box(m.plaster, (gx, gy, 2.25), (1.18, 1.82, 0.72), bevel=0.02)
    half_timber(b, m, gx - 0.59, gx + 0.59, gy - 0.95, 1.9, 2.6, 4)
    courses(b, m.roof_y, (gx, gy, 2.6), 1.9, 1.24, 1.05, axis="y", over=0.18, rows=6, gable=m.plaster, ridge=m.timber, trim=m.timber, finial=m.gold)
    lit_window(b, m, gx, gy - 0.94, 2.24, w=0.17, h=0.3)
    b.box(m.wood, (gx, gy - 0.88, 0.62), (0.62, 0.07, 1.1), bevel=0.02)
    b.rod(m.wood, (gx, gy - 0.92, 1.15), (gx, gy - 0.85, 1.15), 0.31, verts=18)
    for z in (0.35, 0.85):
        b.box(m.iron, (gx, gy - 0.93, z), (0.62, 0.02, 0.05), bevel=0.0)
    for k in range(7):
        a = math.pi * k / 6
        b.box(m.pale_stone, (gx + 0.38 * math.cos(a), gy - 0.89, 1.15 + 0.38 * math.sin(a)), (0.13, 0.11, 0.15), bevel=0.012, rot=(0, -a, 0))
    hoof = [Vector((gx + 0.16 * math.sin(a), gy - 1.0, 2.98 - 0.18 * math.cos(a) * -1)) for a in (-2.5, -1.9, -1.2, -0.5, 0.0, 0.5, 1.2, 1.9, 2.5)]
    for u, v in zip(hoof, hoof[1:]):                                         # a horseshoe in the gable
        b.rod(m.gold, u, v, 0.045, verts=8)
    # The den.
    dx, dy, dr = 2.02, 1.72, 1.12
    b.rod(m.dark_stone, (dx, dy, 0), (dx, dy, 1.0), dr + 0.08, verts=28)
    b.rod(m.stone, (dx, dy, 0.95), (dx, dy, 1.1), dr + 0.14, verts=28)
    b.blob(m.dark_stone, (dx, dy, 1.02), (dr, dr, 1.22))
    for k in range(9):                                                       # ribs of iron over the dome
        a = k / 9 * math.tau
        pts = [Vector((dx + (dr + 0.02) * math.cos(e) * math.cos(a), dy + (dr + 0.02) * math.cos(e) * math.sin(a), 1.02 + 1.24 * math.sin(e))) for e in (0.0, 0.35, 0.7, 1.05, 1.35)]
        for u, v in zip(pts, pts[1:]):
            b.rod(m.iron, u, v, 0.035, verts=6)
    b.cone(m.dark_stone, (dx, dy + 0.05, 2.05), (dx, dy + 0.05, 2.75), 0.44, verts=18, radius2=0.3)
    b.rod(m.iron, (dx, dy + 0.05, 2.7), (dx, dy + 0.05, 2.79), 0.35, verts=18)
    b.rod(m.coals, (dx, dy + 0.05, 2.78), (dx, dy + 0.05, 2.81), 0.24, verts=16)
    for k in range(3):                                                       # spines set round the chimney
        a = -2.6 + k * 1.03
        b.cone(m.bone, (dx + 0.72 * math.cos(a), dy + 0.72 * math.sin(a), 1.95), (dx + 1.0 * math.cos(a), dy + 0.98 * math.sin(a), 2.55), 0.085, verts=9)
    df = dy - dr - 0.12
    b.box(m.stone, (dx, df + 0.12, 0.72), (1.5, 0.42, 1.44), bevel=0.04)
    b.box(m.gateway, (dx, df - 0.1, 0.56), (1.0, 0.06, 0.96), bevel=0.0)
    b.rod(m.gateway, (dx, df - 0.13, 1.02), (dx, df - 0.06, 1.02), 0.5, verts=24)
    b.blob(m.coals, (dx, df - 0.1, 0.28), (0.44, 0.07, 0.2 + 0.24 * breath))
    if breath > 0.3:
        b.blob(m.flame, (dx, df - 0.12, 0.3), (0.3 * breath, 0.06, 0.3 * breath))
    for e in (-1, 1):                                                        # eyes in there
        b.blob(m.candle, (dx + 0.13 * e, df - 0.15, 0.86), (0.05, 0.02, 0.035))
    for k in range(11):
        a = math.pi * k / 10
        b.box(m.pale_stone, (dx + 0.58 * math.cos(a), df - 0.12, 1.02 + 0.58 * math.sin(a)), (0.15, 0.13, 0.18), bevel=0.012, rot=(0, -a, 0))
    up = 1.15 * gate
    for k in range(6):                                                       # the grate, going up into the wall
        x = dx - 0.42 + 0.168 * k
        head = min(1.02 + math.sqrt(max(0.25 - (x - dx) ** 2, 0.0)), 1.5)
        if head - (0.08 + up) > 0.05:
            b.box(m.iron, (x, df - 0.18, (head + 0.08 + up) / 2), (0.055, 0.05, head - 0.08 - up), bevel=0.0)
            b.cone(m.iron, (x, df - 0.18, 0.1 + up), (x, df - 0.18, up - 0.02), 0.04, verts=6)
    for z in (0.42, 0.85, 1.22):
        if z + up < 1.42:
            half = 0.47 if z + up < 1.02 else math.sqrt(max(0.25 - (z + up - 1.02) ** 2, 0.01))
            b.box(m.iron, (dx, df - 0.2, z + up), (2 * half, 0.04, 0.055), bevel=0.0)
    beast_skull(b, m, dx, df - 0.05, 1.86, s=0.95)
    for k in range(3):                                                       # claw marks scored in the stone
        b.box(m.soot, (dx + 0.63 + 0.06 * k, df - 0.1, 0.78 - 0.05 * k), (0.022, 0.03, 0.44), bevel=0.0, rot=(0, 0.3, 0))
    for x in (dx - 0.98, dx + 0.95):                                         # fire bowls either side
        b.cone(m.iron, (x, df - 0.32, 0), (x, df - 0.32, 0.62), 0.1, verts=9, radius2=0.05)
        b.cone(m.iron, (x, df - 0.32, 0.58), (x, df - 0.32, 0.76), 0.07, verts=12, radius2=0.2)
        b.blob(m.coals, (x, df - 0.32, 0.76), (0.17, 0.17, 0.06))
        for k in range(4):
            a = k * 1.57
            b.cone(m.flame, (x + 0.07 * math.cos(a), df - 0.32 + 0.07 * math.sin(a), 0.75), (x + 0.02 * math.cos(a), df - 0.32, 1.02 + 0.06 * (k % 2)), 0.07, verts=7)
    # The scorched yard before the den, ringed with stakes and chain: the clutch on its bed of coals.
    px, py = 1.72, -1.72
    b.blob(m.sand, (px, py, 0.05), (1.36, 1.38, 0.05))
    b.blob(m.soot, (px + 0.1, py + 0.35, 0.075), (0.8, 0.7, 0.03))
    n = 15
    ring = []
    for k in range(n):
        a = k / n * math.tau + 0.1
        x, y = px + 1.38 * math.cos(a), py + 1.42 * math.sin(a)
        if math.sin(a) > 0.86:                                               # the way in from the den
            ring.append(None)
            continue
        h = 0.62 + 0.1 * (k % 2)
        b.rod(m.timber, (x, y, 0), (x, y, h), 0.075, verts=9)
        b.cone(m.iron, (x, y, h - 0.02), (x, y, h + 0.24), 0.07, verts=8)
        ring.append(Vector((x, y, h - 0.12)))
    for u, v in zip(ring, ring[1:] + ring[:1]):
        if u is None or v is None:
            continue
        for q in range(6):
            f0, f1 = q / 6, (q + 1) / 6
            p0, p1 = (u.lerp(v, f) - Vector((0, 0, 0.13 * math.sin(math.pi * f))) for f in (f0, f1))
            b.rod(m.iron, p0, p1, 0.024 if q % 2 else 0.034, verts=6)
    for k in range(9):
        a = k / 9 * math.tau
        b.blob(m.rock, (px - 0.1 + 0.52 * math.cos(a), py - 0.18 + 0.46 * math.sin(a), 0.1), (0.15, 0.13, 0.11), rot=(0, 0, a))
    b.blob(m.coals, (px - 0.1, py - 0.18, 0.09), (0.45, 0.4, 0.07))
    for x, y, h in ((-0.26, -0.12, 0.2), (0.05, -0.3, 0.21), (0.0, 0.0, 0.18)):
        b.blob(m.scale_, (px + x, py + y, 0.1 + h), (0.145, 0.145, h))
        for k in range(5):
            b.blob(m.gold, (px + x + 0.12 * math.cos(k * 2.4), py + y - 0.09, 0.1 + h + 0.1 * math.sin(k * 2.4)), (0.026, 0.02, 0.026))
    for k in range(4):
        a = k * 1.4 + 0.4
        u = Vector((px + 0.72, py - 0.75 + 0.1 * k, 0.09))
        d = Vector((math.cos(a), 0.7 * math.sin(a), 0)) * 0.24
        b.rod(m.bone, u - d, u + d, 0.034, verts=8)
        for e in (-1, 1):
            b.blob(m.bone, u + d * e, (0.06, 0.055, 0.05))
    # The paddock: rails, a jump, hay, a trough.
    x0, x1, y0, y1 = -3.05, -0.1, -3.25, 0.05
    g.box(m.dirt, ((x0 + x1) / 2, (y0 + y1) / 2, 0.045), (x1 - x0, y1 - y0, 0.03), bevel=0.05)
    for a, c in (((x0, y0), (x1, y0)), ((x0, y0), (x0, y1)), ((x1, y0), (x1, -1.15)), ((x0, y1), (-2.1, y1)), ((-1.1, y1), (x1, y1))):
        fence_line(b, m, a, c, height=0.62, step=0.6)
    for x in (-2.3, -1.25):                                                  # the jump, its bars striped
        b.box(m.white, (x, -1.75, 0.35), (0.12, 0.5, 0.7), bevel=0.02)
        b.blob(m.banner, (x, -1.75, 0.76), (0.1, 0.1, 0.1))
    for z in (0.25, 0.5):
        for k in range(6):
            u = -2.24 + 0.93 * k / 6
            b.rod(m.banner if (k + (z > 0.3)) % 2 else m.white, (u, -1.75, z), (u + 0.155, -1.75, z), 0.045, verts=9)
    b.box(m.wood, (-0.62, -2.8, 0.17), (0.9, 0.36, 0.34), bevel=0.03, rot=(0, 0, -0.1))
    b.box(m.water, (-0.62, -2.8, 0.32), (0.78, 0.25, 0.05), bevel=0.0, rot=(0, 0, -0.1))
    for x, y, z, a in ((-2.72, -0.32, 0, 0.1), (-2.7, -0.72, 0, -0.1), (-2.7, -0.5, 0.33, 0.35)):
        hay_bale(b, m, x, y, z, a)
        for e in (-1, 1):
            b.box(m.timber, (x + 0.15 * e * math.cos(a), y + 0.15 * e * math.sin(a), z + 0.17), (0.03, 0.375, 0.35), bevel=0.0, rot=(0, 0, a))
    barrel(b, m, -0.4, -0.25, r=0.17, h=0.44)
    for k in range(3):                                                       # saddles on the rail
        x = -1.9 + 0.5 * k
        b.blob(m.banner if k != 1 else m.wood, (x, y0, 0.66), (0.19, 0.22, 0.09))
        b.blob(m.timber, (x, y0 + 0.02, 0.74), (0.13, 0.16, 0.07))
    standard(b, m, 0.12, -3.2, 2.5, 0.55, 1.2)
    standard(b, m, -3.1, 0.35, 2.3, 0.5, 1.1)
    yard(b, m, W, D, 31, lambda x, y: (x0 < x < x1 and y0 < y < y1) or math.hypot(x - px, y - py) < 1.55 or (abs(x) < 3.15 and 0.1 < y < 2.95), tufts=34, stones=14)
    return [(hx, hy, hw, hd), (gx, gy, 1.05, 1.7)], [(hx, hy, hw, hd), (gx, gy, 1.2, 1.9), (dx, dy, 2.4, 2.6)]


BUILDINGS = {"hq": build_hq, "depot": build_depot, "barracks": build_barracks, "tower": build_tower,
             "armory": build_armory, "watchtower": build_watchtower, "bestiary": build_bestiary}


def build_crystals(b, m, rng, count_frac, scale):
    """A vein of crystal broken up through cracked rock: one great spire, a few leaning away from it, a
    skirt of small ones and shards lying about. Mined down (count_frac), the big ones go first to stumps,
    snapped off short and raw at the top, and the litter round them grows."""
    footprint(1)
    tones = [C.material("crystal_deep", (0.006, 0.075, 0.42), rough=0.15, emit=0.45), C.material("crystal_mid", (0.012, 0.22, 0.72), rough=0.15, emit=0.5),
             C.material("crystal_light", (0.06, 0.42, 0.85), rough=0.15, emit=0.5)]
    edge = C.material("crystal_edge", (0.35, 0.75, 1.0), rough=0.2, emit=0.62)
    stone = [C.material("vein_rock", (0.085, 0.085, 0.1), rough=0.95), C.material("vein_rock_pale", (0.15, 0.15, 0.165), rough=0.95)]

    def crag(x, y, r, tall):                              # an angular lump, broken rather than worn
        n = 7
        rings = []
        for f, w in ((0.0, 1.0), (0.5, 0.86), (0.88, 0.5)):
            rings.append([(x + math.cos(a) * r * w * q, y + math.sin(a) * r * w * q * 0.92, tall * f * rng.uniform(0.85, 1.1) - 0.04)
                          for a, q in ((k * math.tau / n + rng.uniform(-0.2, 0.2), rng.uniform(0.82, 1.12)) for k in range(n))])
        top = (x + rng.uniform(-0.15, 0.15) * r, y + rng.uniform(-0.15, 0.15) * r, tall)
        verts = [q for ring in rings for q in ring] + [top]
        for shade in (0, 1):
            faces = []
            for ring in range(2):
                for k in range(n):
                    if (k * 3 + ring) % 3 == shade or (shade == 0 and (k * 3 + ring) % 3 == 2):
                        faces.append([ring * n + k, ring * n + (k + 1) % n, (ring + 1) * n + (k + 1) % n, (ring + 1) * n + k])
            faces += [[2 * n + k, 2 * n + (k + 1) % n, 3 * n] for k in range(n) if (k % 2 == 0) == (shade == 1)]
            mesh(b, stone[shade], verts, faces)

    def shaft(x, y, r, h, lean, way, snapped=False):
        """A six-sided crystal standing in the rock, each face its own shade, its edges catching the light."""
        up = Vector((math.cos(way) * math.sin(lean), math.sin(way) * math.sin(lean), math.cos(lean)))
        side = up.cross(Vector((0, 1, 0)) if abs(up.y) < 0.9 else Vector((1, 0, 0))).normalized()
        across = up.cross(side)
        spin = rng.uniform(0, math.tau)
        at = Vector((x, y, -0.05))

        def rim(f, w):
            return [at + up * h * f + (side * math.cos(spin + k * math.tau / 6) + across * math.sin(spin + k * math.tau / 6)) * r * w * (1.0 if k % 2 else 0.86) for k in range(6)]
        low, mid_ = rim(0.0, 0.74), rim(0.68, 1.0)
        if snapped:                                       # a slanting break, raw and bright
            high = [q + up * r * 0.7 * math.cos(k * math.tau / 6) for k, q in enumerate(rim(0.68, 0.98))]
            verts, tip = low + high, None
        else:
            tip = at + up * h + side * r * 0.22
            verts = low + mid_ + [tip]
        light = Vector((-0.45, -0.5, 0.75))
        for tone in range(3):
            faces = []
            for k in range(6):
                n = (side * math.cos(spin + (k + 0.5) * math.tau / 6) + across * math.sin(spin + (k + 0.5) * math.tau / 6))
                lit = n.dot(light)
                if (2 if lit > 0.45 else (1 if lit > -0.1 else 0)) == tone:
                    faces.append([k, (k + 1) % 6, 6 + (k + 1) % 6, 6 + k])
                if tip is not None and (2 if lit > 0.1 else 1) == tone:
                    faces.append([6 + k, 6 + (k + 1) % 6, 12])
            if faces:
                mesh(b, tones[tone], verts, faces)
        if snapped:
            mesh(b, edge, high, [[0, 1, 2, 3, 4, 5]])
        for k in range(6):
            out = side * math.cos(spin + k * math.tau / 6) + across * math.sin(spin + k * math.tau / 6)
            if out.dot(light) > 0.1:
                b.rod(edge, low[k].lerp(verts[6 + k], 0.25), verts[6 + k], 0.011, verts=5)
                if tip is not None:
                    b.rod(edge, verts[6 + k], tip, 0.011, verts=5)

    spent = 1.0 - scale                                   # 0 when full, up to 0.3
    stage = 0 if count_frac > 0.9 else (1 if count_frac > 0.4 else 2)
    for k in range(6):
        a = k * math.tau / 6 + rng.uniform(-0.3, 0.3)
        d = rng.uniform(0.42, 0.6)
        crag(math.cos(a) * d, math.sin(a) * d * 1.05, rng.uniform(0.22, 0.33), rng.uniform(0.14, 0.28))
    crag(0.0, 0.05, 0.42, 0.34)
    great = rng.uniform(0, math.tau)
    shaft(0.0, 0.08, 0.25, (2.0, 1.3, 0.62)[stage], 0.1, great, snapped=stage > 0)
    for k in range(4):
        a = great + 0.7 + k * math.tau / 4 + rng.uniform(-0.25, 0.25)
        big = rng.uniform(0.85, 1.2) * (1.0 - 0.09 * k)
        gone = stage == 2 or (stage == 1 and k % 2 == 0)
        shaft(math.cos(a) * 0.27, 0.05 + math.sin(a) * 0.29, 0.165 + 0.025 * (k % 2), 1.12 * big * (0.45 if gone else 1.0), rng.uniform(0.38, 0.6), a, snapped=gone)
    for k in range(9):
        a = k * 2.4 + rng.uniform(-0.2, 0.2)
        d = rng.uniform(0.42, 0.68)
        if k % 3 >= 3 - stage:
            continue
        shaft(math.cos(a) * d, math.sin(a) * d, rng.uniform(0.075, 0.11), rng.uniform(0.36, 0.62), rng.uniform(0.3, 0.7), a)
    for k in range(5 + 3 * stage):                        # shards and gravel
        a = rng.uniform(0, math.tau)
        d = rng.uniform(0.75, 1.02)
        x, y = math.cos(a) * d, math.sin(a) * d
        if k % 2:
            crag(x, y, rng.uniform(0.05, 0.1), 0.07)
        else:
            c = rng.uniform(0, math.tau)
            w = Vector((math.cos(c), math.sin(c), 0.12)) * rng.uniform(0.07, 0.12)
            p = Vector((x, y, 0.05))
            b.cone(tones[2], p, p + w, 0.035, verts=5)
            b.cone(tones[1], p, p - w * 0.8, 0.035, verts=5)


def spire(b, mat, loc, r, h, rot, sides=6):
    v = []
    for k in range(sides):
        a = k * math.tau / sides
        v.append((math.cos(a) * r, math.sin(a) * r, -0.3))
    for k in range(sides):
        a = k * math.tau / sides
        v.append((math.cos(a) * r * 0.92, math.sin(a) * r * 0.92, h))
    v.append((0, 0, h + r * 1.8))
    faces = [list(range(sides))[::-1]]
    for k in range(sides):
        k2 = (k + 1) % sides
        faces.append([k, k2, sides + k2, sides + k])
        faces.append([sides + k, sides + k2, 2 * sides])
    mesh(b, mat, v, faces, loc=loc, rot=rot)


_lumps = None


def rock(b, m, at, radius, rng):
    global _lumps
    if _lumps is None:
        _lumps = bpy.data.textures.new("rock_lumps", "CLOUDS")
        _lumps.noise_scale = 0.35
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=radius, location=at)
    o = bpy.context.active_object
    o.scale = (1.0, 1.0, rng.uniform(0.45, 0.6))
    d = o.modifiers.new("lumps", "DISPLACE")
    d.texture = _lumps
    d.strength = radius * 0.5
    d.texture_coords = "GLOBAL"
    b._finish(o, m.rock, smooth=False)


# ---------------------------------------------------------------- passes

def _set_materials(parts, mat, saved):
    for o in parts:
        saved[o.name] = list(o.data.materials)
        for i in range(len(o.data.materials)):
            o.data.materials[i] = mat


def _restore(parts, saved):
    for o in parts:
        for i, mt in enumerate(saved.get(o.name, [])):
            o.data.materials[i] = mt
    saved.clear()


def _holdout():
    mt = bpy.data.materials.get("holdout")
    if mt is None:
        mt = bpy.data.materials.new("holdout")
        mt.use_nodes = True
        nt = mt.node_tree
        nt.nodes.clear()
        h = nt.nodes.new("ShaderNodeHoldout")
        out = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(h.outputs[0], out.inputs[0])
    return mt


def _show(objs, on):
    for o in objs:
        o.hide_render = not on


def _over(top, bottom):
    at, ab = top[..., 3:4], bottom[..., 3:4]
    a = at + ab * (1 - at)
    rgb = (top[..., :3] * at + bottom[..., :3] * ab * (1 - at)) / np.maximum(a, 1e-6)
    return np.concatenate([rgb, a], axis=-1)


class Stage:
    """Lights, the shadow sun and the shadow-catching plane; renders the passes of one sprite."""

    def __init__(self, ortho, look_z):
        C.setup_stage(look_at=(0, 0, look_z), ortho_scale=ortho)
        self.ortho, self.look_z = ortho, look_z
        scene = bpy.context.scene
        ev = scene.eevee
        ev.shadow_cascade_size = "4096"
        ev.gtao_distance = 0.6
        self.size = int(round(ortho * PX_PER_UNIT))
        self.lights = {n: bpy.data.objects[n] for n in ("key", "fill", "rim")}
        for o in self.lights.values():
            o.data.shadow_cascade_max_distance = 40.0
        # Shadows thrown down and to the right on screen, like forest.gd's offset shadows.
        el = math.radians(SHADOW_SUN_ELEVATION)
        ground = Vector((13.0, -16.0 / SIN_E, 0.0)).normalized()
        d = Vector((ground.x * math.cos(el), ground.y * math.cos(el), -math.sin(el)))
        data = bpy.data.lights.new("shadow_sun", "SUN")
        data.energy = 3.5
        data.angle = math.radians(6)
        data.shadow_cascade_max_distance = 40.0
        self.sun = bpy.data.objects.new("shadow_sun", data)
        self.sun.rotation_mode = "QUATERNION"
        self.sun.rotation_quaternion = d.to_track_quat("-Z", "Y")
        scene.collection.objects.link(self.sun)
        bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 0, 0.0))
        self.plane = bpy.context.active_object
        pm = bpy.data.materials.new("catcher")
        pm.use_nodes = True
        bsdf = pm.node_tree.nodes["Principled BSDF"]
        bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
        bsdf.inputs["Roughness"].default_value = 1.0
        bsdf.inputs["Specular"].default_value = 0.0
        self.plane.data.materials.append(pm)
        self.world_color = tuple(scene.world.color)

    def _lights(self, key=True, sun=False, fill_shadow=True):
        for n in ("key", "fill", "rim"):
            self.lights[n].hide_render = not key
        self.lights["fill"].data.use_shadow = fill_shadow
        self.sun.hide_render = not sun

    def _pass(self, tag):
        path = os.path.join(TMP, f"pass_{tag}.png")
        C._render(path, self.size)
        return C._load(path)

    def render(self, b, g, team=True):
        """Renders a sprite's layers: returns (colour, team, flash) as float arrays."""
        scene = bpy.context.scene
        building, ground = b.parts, (g.parts if g else [])
        saved = {}
        # 1. The model, normally lit; the ground pad and plane hidden.
        _show(ground, False)
        _show([self.plane], False)
        self._lights(key=True)
        color = self._pass("color")
        # 2. Team mask.
        mask = None
        if team:
            C._mask_mode(b, True, saved)
            mask = self._pass("mask")
            C._mask_mode(b, False, saved)
        # 3. The ground pad lit by the shadow sun (and the soft fill), with the model's shadow on it.
        _set_materials(building, _holdout(), saved)
        pad = None
        if ground:
            _show(ground, True)
            self._lights(key=False, sun=True)
            self.lights["fill"].hide_render = False
            self.lights["fill"].data.use_shadow = False
            pad = wear_edges(self._pass("ground"), self.anchor())
            _show(ground, False)
        # 4. The shadow on open ground: a white plane lit only by the shadow sun.
        _show([self.plane], True)
        self._lights(key=False, sun=True)
        scene.world.color = (0, 0, 0)
        catch = self._pass("shadow")
        scene.world.color = self.world_color
        _show([self.plane], False)
        _restore(building, saved)
        self._lights(key=True)
        self.lights["fill"].data.use_shadow = True
        _show(ground, True)

        lum = catch[..., :3].mean(axis=-1)
        lit = np.percentile(lum[catch[..., 3] > 0.5], 99) if (catch[..., 3] > 0.5).any() else 1.0
        shade = np.clip(1.0 - lum / max(lit, 1e-6), 0.0, 1.0) * catch[..., 3] * SHADOW_ALPHA
        shadow = np.zeros_like(catch)
        shadow[..., 1] = 0.02
        shadow[..., 3] = shade
        base = shadow if pad is None else _over(pad, shadow)
        out = _over(color, base)
        team_layer = None
        if mask is not None:
            team_layer = color.copy()
            team_layer[..., 3] *= mask[..., 0]
        flash = color.copy()
        flash[..., :3] = 1.0
        return out, team_layer, flash

    def anchor(self):
        """Texture pixel (x, y) of the world origin in an uncropped frame."""
        return self.size / 2, self.size / 2 + self.look_z * COS_E * PX_PER_UNIT


def crop_save(name, layers, anchor, info):
    """Crops all layers to the colour layer's visible pixels, saves them, records the anchor."""
    color = layers[0]
    ys, xs = np.nonzero(color[..., 3] > 0.004)
    y0, y1 = max(ys.min() - 2, 0), min(ys.max() + 3, color.shape[0])
    x0, x1 = max(xs.min() - 2, 0), min(xs.max() + 3, color.shape[1])
    for suffix, layer in zip(("", "_team", "_flash"), layers):
        if layer is not None:
            C._save(layer[y0:y1, x0:x1], os.path.join(OUT, name + suffix + ".png"))
    info[name] = (anchor[0] - x0, anchor[1] - y0)
    print("rendered", name, (x1 - x0, y1 - y0))
    return color[y0:y1, x0:x1], (layers[1][y0:y1, x0:x1] if layers[1] is not None else None)


def preview_tile(color, team, tint=(0.25, 0.55, 1.0)):
    out = color.copy()
    if team is not None:
        m = team[..., 3:4] / np.maximum(color[..., 3:4], 1e-6)
        out[..., :3] = color[..., :3] * (1 - m) + np.clip(color[..., :3] * np.array(tint) * 1.3, 0, 1) * m
    bg = np.array([0.16, 0.2, 0.14, 1.0], dtype=np.float32)
    a = out[..., 3:4]
    out = out * a + bg * (1 - a)
    out[..., 3] = 1.0
    return out


def save_preview(tiles, path):
    h = max(t.shape[0] for t in tiles)
    padded = []
    for t in tiles:
        p = np.zeros((h, t.shape[1] + 8, 4), dtype=np.float32)
        p[...] = (0.16, 0.2, 0.14, 1.0)
        p[h - t.shape[0]:, 4:4 + t.shape[1]] = t
        padded.append(p)
    C._save(np.concatenate(padded, axis=1), path)


def clear_all():
    C.reset_scene()
    global _lumps
    _lumps = None


def stage_cut(b, frac, rising):
    """Cuts off every part above frac of the model's height, and hides parts outside the
    `rising` rectangles. Returns the cut height and an undo function."""
    tops = []
    for o in b.parts:
        pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
        zs = [p.z for p in pts]
        mid = sum(pts, Vector()) / len(pts)
        inside = any(abs(mid.x - cx) <= w / 2 + 0.3 and abs(mid.y - cy) <= d / 2 + 0.3 for cx, cy, w, d in rising)
        tops.append((o, min(zs) if inside else -1e9, max(zs) if inside else -1e9))
    height = max(t[2] for t in tops)
    tops = [(o, 1e9, 1e9) if lo == -1e9 else (o, lo, hi) for o, lo, hi in tops]
    cut = height * frac
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, 0, cut + 50))
    cutter = bpy.context.active_object
    cutter.scale = (100, 100, 100)
    cutter.hide_render = True
    changed = []
    for o, lo, hi in tops:
        if lo >= cut:
            o.hide_render = True
            changed.append((o, None))
        elif hi > cut:
            mod = o.modifiers.new("cut", "BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.object = cutter
            changed.append((o, mod))

    def undo():
        for o, mod in changed:
            if mod is None:
                o.hide_render = False
            else:
                o.modifiers.remove(mod)
        bpy.data.objects.remove(cutter, do_unlink=True)
    return cut, undo


CELLS = {"hq": 3, "depot": 1, "barracks": 2, "tower": 2, "armory": 2, "watchtower": 1, "bestiary": 3}
SIZES = {"hq": (15.0, 1.6), "depot": (6.5, 1.0), "barracks": (11.0, 1.4), "tower": (14.0, 3.2), "armory": (11.5, 1.8), "watchtower": (9.5, 2.8), "bestiary": (15.0, 1.6)}


def render_building(name, build, ortho, look_z, info, tiles):
    clear_all()
    stage = Stage(ortho, look_z)
    m = Mats()
    b = C.Builder(name)
    g = C.Builder(name + "_ground")
    rects, rising = build(b, g, m)
    layers = stage.render(b, g)
    tiles.append(preview_tile(*crop_save(name, layers, stage.anchor(), info)))
    for k, frac in enumerate(STAGE_CUTS):
        cut, undo = stage_cut(b, frac, rising)
        with b.rebuild("scaffold"):
            scaffold(b, m, rects, cut)
            for cx, cy, w, d in rects:  # the floor inside the rising walls
                b.box(m.planks_floor, (cx, cy, cut + 0.005), (w - 0.3, d - 0.3, 0.02), bevel=0.0)
            # Building materials stacked on the site.
            W, D = footprint(CELLS[name])
            px, py = W / 2 - 0.45, -D / 2 + 0.45
            for i in range(3):
                b.box(m.fresh_wood, (px - 0.05 * i, py + 0.02 * i, 0.06 + i * 0.1), (0.7, 0.3, 0.09), bevel=0.01, rot=(0, 0, 0.2))
            if name != "depot":
                b.box(m.stone, (-px, py, 0.18), (0.5, 0.36, 0.36), bevel=0.03)
                b.box(m.stone, (-px + 0.32, py + 0.1, 0.13), (0.3, 0.3, 0.26), bevel=0.03)
        layers = stage.render(b, g)
        tiles.append(preview_tile(*crop_save(f"{name}_build{k}", layers, stage.anchor(), info)))
        with b.rebuild("scaffold"):
            pass
        undo()


def render_crystals(info, tiles):
    for v in range(CRYSTAL_VARIANTS):
        for s, (frac, scale) in enumerate(((1.0, 1.0), (0.55, 0.85), (0.25, 0.7))):
            clear_all()
            stage = Stage(4.0, 0.5)
            m = Mats()
            b = C.Builder("crystal")
            build_crystals(b, m, random.Random(900 + v), frac, scale)
            layers = stage.render(b, None, team=False)
            name = f"crystal_{v + 1}_{s}"
            color, _ = crop_save(name, (layers[0], None, None), stage.anchor(), info)
            tiles.append(preview_tile(color, None))


def write_info(info):
    lines = [
        "## Generated by art/blender/buildings.py and faedrel_buildings.py: for each building and crystal",
        "## sprite in this folder,",
        "## the texture pixel where the footprint centre (on the ground) lands. Textures hold",
        "## PX_PER_UNIT px per Blender unit; the game draws one Blender unit as 18 world px.",
        f"const PX_PER_UNIT := {PX_PER_UNIT}.0",
        "const ANCHORS := {",
    ]
    for k in sorted(info):
        x, y = info[k]
        lines.append(f'\t"{k}": Vector2({x:.1f}, {y:.1f}),')
    lines.append("}")
    with open(os.path.join(OUT, "sprite_info.gd"), "w", newline="\n") as f:
        f.write("\n".join(lines) + "\n")


def main():
    for d in (OUT, PREVIEW, TMP):
        os.makedirs(d, exist_ok=True)
    only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    info = {}
    path = os.path.join(OUT, "sprite_info.gd")
    if only and os.path.exists(path):  # partial render: keep the other anchors
        for line in open(path):
            if line.strip().startswith('"'):
                k = line.split('"')[1]
                nums = line.split("(")[1].split(")")[0].split(",")
                info[k] = (float(nums[0]), float(nums[1]))
    for name, build in BUILDINGS.items():
        if only and name not in only:
            continue
        tiles = []
        render_building(name, build, *SIZES[name], info, tiles)
        save_preview(tiles, os.path.join(PREVIEW, f"{name}_building_preview.png"))
    if not only or "crystal" in only:
        tiles = []
        render_crystals(info, tiles)
        save_preview(tiles, os.path.join(PREVIEW, "crystal_preview.png"))
    write_info(info)
    print("DONE")


if __name__ == "__main__":  # (art/blender/faedrel_buildings.py imports this file for its parts)
    main()
