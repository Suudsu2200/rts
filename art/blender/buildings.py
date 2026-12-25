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
    return w, w / SIN_E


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
    a, c = Vector(a), Vector(c)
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
    W, D = footprint(1)
    g.box(m.dirt, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    cy, w, d = 0.28, 1.7, 1.25
    front = cy - d / 2
    b.box(m.stone, (0, cy, 0.2), (w + 0.1, d + 0.1, 0.4), bevel=0.03)
    b.box(m.planks, (0, cy, 0.95), (w, d, 1.1), bevel=0.02)
    for x in (-w / 2, w / 2):
        for y in (cy - d / 2, cy + d / 2):
            b.box(m.timber, (x, y, 0.95), (0.12, 0.12, 1.1), bevel=0.01)
    b.box(m.timber, (0, front - 0.02, 1.47), (w + 0.05, 0.08, 0.1), bevel=0.01)
    gable_roof(b, m, (0, cy, 1.5), w, d, 0.62, overhang=0.16, thick=0.1, gable_mat=m.planks)
    # Double door with iron bands; a hoist beam over it.
    for x in (-0.18, 0.18):
        b.box(m.wood, (x, front - 0.03, 0.78), (0.34, 0.05, 0.76), bevel=0.01)
    for z in (0.6, 0.98):
        b.box(m.iron, (0, front - 0.06, z), (0.7, 0.02, 0.04), bevel=0.0)
    # Sacks, a barrel and a crate out front.
    sack(b, m, -0.6, front - 0.4, r=0.17)
    sack(b, m, -0.35, front - 0.5, r=0.16)
    sack(b, m, -0.5, front - 0.42, z=0.22, r=0.14)
    barrel(b, m, 0.55, front - 0.38, r=0.16, h=0.42)
    crate(b, m, 0.85, front - 0.2, s=0.3, rot=0.4)
    return [(0, cy, w, d)], [(0, cy, w, d)]


def build_barracks(b, g, m):
    W, D = footprint(2)
    g.box(m.dirt, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    hy, hw, hd = 1.25, 4.0, 2.3
    front = hy - hd / 2
    g.box(m.cobble, (0, hy, 0.05), (hw + 0.3, hd + 0.4, 0.06), bevel=0.02)
    b.box(m.stone, (0, hy, 0.7), (hw, hd, 1.4), bevel=0.03)
    b.box(m.dark_stone, (0, hy, 0.13), (hw + 0.1, hd + 0.1, 0.26), bevel=0.03)
    b.box(m.plaster, (0, hy, 1.85), (hw + 0.08, hd + 0.08, 0.9), bevel=0.02)
    xs = [-hw / 2, -1.0, 0.0, 1.0, hw / 2]
    timber_frame(b, m, -hw / 2 - 0.04, hw / 2 + 0.04, front - 0.05, 1.4, 2.3, xs)
    timber_frame(b, m, -hw / 2 - 0.04, hw / 2 + 0.04, hy + hd / 2 + 0.05, 1.4, 2.3, xs)
    gable_roof(b, m, (0, hy, 2.3), hw + 0.08, hd + 0.08, 1.0, overhang=0.22, gable_mat=m.plaster)
    # Shields on the upper wall, windows between.
    for x in (-1.5, -0.5, 0.5, 1.5):
        b.rod(m.banner, (x, front - 0.06, 1.85), (x, front - 0.12, 1.85), 0.22, verts=20, bevel=0.02)
        b.rod(m.iron, (x, front - 0.12, 1.85), (x, front - 0.15, 1.85), 0.06, verts=12)
    for x in (-1.5, 1.5):
        window(b, m, x, front - 0.02, 0.85, w=0.3, h=0.45)
    # Big double door.
    b.box(m.dark_stone, (0, front - 0.05, 0.65), (1.15, 0.12, 1.3), bevel=0.03)
    for x in (-0.24, 0.24):
        b.box(m.wood, (x, front - 0.1, 0.58), (0.46, 0.05, 1.1), bevel=0.01)
    for z in (0.35, 0.85):
        b.box(m.iron, (0, front - 0.13, z), (0.9, 0.02, 0.05), bevel=0.0)
    for x in (-0.75, 0.75):
        banner(b, m, x, front, 1.3, w=0.32, h=0.8)
    # The training yard: fence with a gate gap, dummies, target, rack, banner pole.
    fy = -D / 2 + 0.2
    fx = W / 2 - 0.2
    fence_line(b, m, (-fx, fy), (-0.55, fy))
    fence_line(b, m, (0.55, fy), (fx, fy))
    fence_line(b, m, (-fx, fy), (-fx, front - 0.25))
    fence_line(b, m, (fx, fy), (fx, front - 0.25))
    dummy(b, m, -1.25, -1.0)
    dummy(b, m, -0.45, -1.7, lean=0.06)
    archery_target(b, m, 1.2, -0.9)
    weapon_rack(b, m, 1.15, front - 0.45)
    flag(b, m, (-fx, fy, 0.0), 2.4, w=0.6, h=0.4)
    barrel(b, m, -1.6, front - 0.4, r=0.17, h=0.45)
    return [(0, hy, hw, hd)], [(0, hy, hw, hd)]


def arched_window(b, m, x, y, z, w=0.2, h=0.5, mat=None):
    """A tall arched window glowing from inside, set in a stone surround, facing -y."""
    b.box(m.dark_stone, (x, y, z), (w + 0.12, 0.08, h + 0.08), bevel=0.02)
    b.box(mat or m.arcane, (x, y - 0.03, z - 0.03), (w, 0.06, h - 0.06), bevel=0.0)
    b.rod(mat or m.arcane, (x, y - 0.03, z + h / 2 - 0.06), (x, y - 0.06, z + h / 2 - 0.06), w / 2, verts=12)


def build_tower(b, g, m):
    W, D = footprint(2)
    g.box(m.dirt, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    ty, r0, r1, top = 0.55, 1.05, 0.82, 4.6
    g.rod(m.cobble, (0, ty, 0.0), (0, ty, 0.07), r0 + 0.55, verts=32)

    def radius(z):
        return r0 + (r1 - r0) * z / top

    # The tower: plinth, tapering stone shaft with dark bands, a corbelled gallery, the spire.
    b.rod(m.dark_stone, (0, ty, 0.0), (0, ty, 0.5), r0 + 0.12, verts=28)
    b.cone(m.stone, (0, ty, 0.0), (0, ty, top), r0, verts=28, radius2=r1)
    for z in (1.75, 3.25):
        b.rod(m.dark_stone, (0, ty, z - 0.06), (0, ty, z + 0.06), radius(z) + 0.05, verts=28)
    b.cone(m.stone, (0, ty, top - 0.05), (0, ty, top + 0.3), r1 + 0.02, verts=28, radius2=r1 + 0.22)
    b.rod(m.stone, (0, ty, top + 0.3), (0, ty, top + 0.42), r1 + 0.24, verts=28)
    for i in range(10):
        a = i / 10 * 2 * math.pi
        b.box(m.stone, ((r1 + 0.16) * math.cos(a), ty + (r1 + 0.16) * math.sin(a), top + 0.56),
              (0.2, 0.16, 0.28), bevel=0.02, rot=(0, 0, a))
    b.cone(m.roof_y, (0, ty, top + 0.4), (0, ty, top + 3.0), r1 + 0.2, verts=28, smooth=True)
    b.rod(m.gold, (0, ty, top + 2.95), (0, ty, top + 3.35), 0.03, verts=8)
    # The arcane orb floating over the tip, in a gold ring.
    oz = top + 3.75
    b.blob(m.arcane, (0, ty, oz), (0.22, 0.22, 0.22))
    b.rod(m.gold, (0, ty, oz - 0.015), (0, ty, oz + 0.015), 0.34, verts=24)
    b.rod(m.arcane_dim, (0, ty, oz - 0.02), (0, ty, oz + 0.02), 0.31, verts=24)
    # Glowing windows spiralling up the front, a round one under the gallery.
    for x, z in ((-0.42, 1.25), (0.38, 2.45), (-0.3, 3.7)):
        rz = radius(z)
        yy = ty - math.sqrt(max(rz * rz - x * x, 0.01)) - 0.01
        arched_window(b, m, x, yy, z, h=0.55)
    b.rod(m.dark_stone, (0, ty - r1 - 0.02, top - 0.15), (0, ty - r1 - 0.09, top - 0.15), 0.19, verts=16)
    b.rod(m.arcane, (0, ty - r1 - 0.06, top - 0.15), (0, ty - r1 - 0.11, top - 0.15), 0.13, verts=16)
    # Door: an arch with a studded wooden door, a step, a banner beside it.
    fy = ty - r0 - 0.02
    b.box(m.dark_stone, (0.3, fy, 0.6), (0.62, 0.16, 1.2), bevel=0.03)
    b.rod(m.dark_stone, (0.3, fy, 1.2), (0.3, fy - 0.0, 1.2), 0.31, verts=16)
    b.box(m.wood, (0.3, fy - 0.07, 0.52), (0.44, 0.05, 0.98), bevel=0.01)
    b.rod(m.wood, (0.3, fy - 0.07, 1.0), (0.3, fy - 0.12, 1.0), 0.22, verts=16)
    for z in (0.3, 0.75):
        b.box(m.iron, (0.3, fy - 0.11, z), (0.44, 0.02, 0.04), bevel=0.0)
    b.box(m.dark_stone, (0.3, fy - 0.3, 0.06), (0.8, 0.4, 0.12), bevel=0.02)
    banner(b, m, -0.45, fy + 0.08, 2.1, w=0.36, h=0.85)
    # Stair turret on the right side, with its own little spire.
    sx, sy, sr = 0.98, ty + 0.1, 0.36
    b.rod(m.stone, (sx, sy, 0.0), (sx, sy, 3.0), sr, verts=18)
    b.rod(m.dark_stone, (sx, sy, 0.0), (sx, sy, 0.4), sr + 0.05, verts=18)
    b.rod(m.stone, (sx, sy, 2.95), (sx, sy, 3.08), sr + 0.08, verts=18)
    b.cone(m.roof_y, (sx, sy, 3.05), (sx, sy, 4.05), sr + 0.12, verts=18, smooth=True)
    b.blob(m.gold, (sx, sy, 4.08), (0.05, 0.05, 0.05))
    for z in (1.0, 2.1):
        b.box(m.arcane_dim, (sx, sy - sr + 0.01, z), (0.08, 0.06, 0.28), bevel=0.0)
    # Standing rune stones in an arc before the door, and a brazier of violet fire.
    for k, (x, y, lean) in enumerate(((-1.45, -0.55, 0.1), (-0.85, -1.45, -0.06), (0.6, -1.65, 0.08), (1.45, -0.95, -0.1))):
        b.box(m.dark_stone, (x, y, 0.32), (0.26, 0.17, 0.66), bevel=0.04, rot=(0, lean, 0.3 * (k - 1.5)))
        b.box(m.arcane, (x, y - 0.09, 0.42), (0.08, 0.02, 0.2), bevel=0.0, rot=(0, lean, 0.3 * (k - 1.5)))
    bx, by = -0.55, -0.45
    b.cone(m.iron, (bx, by, 0.0), (bx, by, 0.55), 0.14, verts=10, radius2=0.05)
    b.cone(m.iron, (bx, by, 0.5), (bx, by, 0.66), 0.08, verts=14, radius2=0.2)
    b.blob(m.arcane, (bx, by, 0.74), (0.13, 0.13, 0.17))
    rects = [(0, ty, 2 * r0, 2 * r0)]
    return rects, rects + [(sx, sy, 2 * sr, 2 * sr)]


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
    W, D = footprint(1)
    g.box(m.dirt, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    ty, top = 0.15, 3.3
    b.box(m.dark_stone, (0, ty, 0.25), (1.35, 1.35, 0.5), bevel=0.03)                # plinth
    frustum(b, m.stone, 0, ty, 0.45, top, 1.22, 0.98)                                 # shaft
    b.box(m.dark_stone, (0, ty, top + 0.06), (1.12, 1.12, 0.14), bevel=0.02)          # corbel band
    front = ty - 0.49
    # The fighting platform: a timber-framed plank gallery overhanging the shaft, with slits.
    pz, pw, ph = top + 0.42, 1.5, 0.6
    b.box(m.planks_floor, (0, ty, top + 0.15), (pw + 0.08, pw + 0.08, 0.08), bevel=0.01)
    b.box(m.planks, (0, ty, pz), (pw, pw, ph), bevel=0.02)
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.box(m.timber, (sx * pw / 2, ty + sy * pw / 2, pz), (0.1, 0.1, ph + 0.04), bevel=0.01)
            b.rod(m.timber, (sx * 0.5, ty + sy * 0.5, top - 0.25), (sx * pw / 2, ty + sy * pw / 2, top + 0.12), 0.035, verts=6)  # braces
    for x in (-0.38, 0.0, 0.38):  # shooting slits on the front and sides
        b.box(m.window, (x, ty - pw / 2 - 0.01, pz + 0.04), (0.08, 0.04, 0.3), bevel=0.0)
        b.box(m.window, (-pw / 2 - 0.01, ty + x, pz + 0.04), (0.04, 0.08, 0.3), bevel=0.0)
        b.box(m.window, (pw / 2 + 0.01, ty + x, pz + 0.04), (0.04, 0.08, 0.3), bevel=0.0)
    b.box(m.timber, (0, ty - pw / 2 - 0.03, pz + ph / 2 - 0.04), (pw + 0.06, 0.06, 0.08), bevel=0.01)
    # Roof on short posts over the gallery, a flag on top.
    rz = pz + ph / 2
    for sx in (-1, 1):
        for sy in (-1, 1):
            b.rod(m.timber, (sx * 0.62, ty + sy * 0.62, rz), (sx * 0.62, ty + sy * 0.62, rz + 0.5), 0.04, verts=6)
    pyramid(b, m.roof_y, (0, ty, rz + 0.48), pw / 2 + 0.04, 0.8)
    flag(b, m, (0, ty, rz + 1.25), 0.7, w=0.5, h=0.3)
    # Arrow slits and a banner on the shaft, a door at the foot.
    for z in (1.55, 2.55):
        w = 1.22 + (0.98 - 1.22) * (z - 0.45) / (top - 0.45)
        b.box(m.window, (0.28, ty - w / 2 - 0.01, z), (0.07, 0.05, 0.32), bevel=0.0)
    banner(b, m, -0.22, ty - 0.56, 2.65, w=0.3, h=0.75)
    b.box(m.dark_stone, (0.22, front - 0.04, 0.5), (0.5, 0.1, 0.9), bevel=0.02)
    b.box(m.wood, (0.22, front - 0.08, 0.45), (0.36, 0.05, 0.8), bevel=0.01)
    b.box(m.iron, (0.22, front - 0.11, 0.6), (0.36, 0.02, 0.04), bevel=0.0)
    torch(b, m, -0.25, front - 0.04, 0.95)
    # A crate of arrows and a barrel at the foot.
    crate(b, m, -0.62, front - 0.35, s=0.3, rot=0.3)
    for k in range(5):
        x = -0.68 + k * 0.03
        b.rod(m.wood, (x, front - 0.36, 0.3), (x + 0.02, front - 0.38, 0.62), 0.01, verts=5)
        b.box(m.white, (x + 0.02, front - 0.38, 0.6), (0.012, 0.04, 0.06), bevel=0.0)
    barrel(b, m, 0.7, front - 0.3, r=0.14, h=0.38)
    rects = [(0, ty, 1.22, 1.22)]
    return rects, rects + [(0, ty, pw, pw)]


def build_armory(b, g, m):
    W, D = footprint(2)
    g.box(m.dirt, (0, 0, 0.02), (W - 0.1, D - 0.1, 0.04), bevel=0.02)
    hy, hw, hd = 1.2, 3.3, 2.2
    front = hy - hd / 2
    g.box(m.cobble, (0, hy - 0.2, 0.05), (hw + 0.6, hd + 0.8, 0.06), bevel=0.02)
    # The hall: stone walls, a dark timber upper storey, team roof.
    b.box(m.stone, (-0.2, hy, 0.75), (hw, hd, 1.5), bevel=0.03)
    b.box(m.dark_stone, (-0.2, hy, 0.13), (hw + 0.1, hd + 0.1, 0.26), bevel=0.03)
    b.box(m.planks, (-0.2, hy, 1.85), (hw + 0.06, hd + 0.06, 0.7), bevel=0.02)
    timber_frame(b, m, -0.2 - hw / 2 - 0.03, -0.2 + hw / 2 + 0.03, front - 0.04, 1.5, 2.2, [-0.2 - hw / 2, -0.75, 0.35, -0.2 + hw / 2])
    gable_roof(b, m, (-0.2, hy, 2.2), hw + 0.06, hd + 0.06, 0.95, overhang=0.2, gable_mat=m.planks)
    # Big double door with iron straps and a glow from the forge inside.
    b.box(m.dark_stone, (0.35, front - 0.05, 0.68), (1.0, 0.12, 1.36), bevel=0.03)
    b.box(m.coals, (0.35, front - 0.08, 0.6), (0.72, 0.04, 1.12), bevel=0.0)
    for x in (0.08, 0.62):  # doors swung open
        b.box(m.wood, (x + (-0.22 if x < 0.35 else 0.22), front - 0.3, 0.58), (0.05, 0.4, 1.1), bevel=0.01)
    window(b, m, -1.2, front - 0.02, 0.85, w=0.3, h=0.4)
    banner(b, m, -0.55, front, 1.35, w=0.32, h=0.8)
    # Tall stone chimney at the right end, glowing at the top.
    cx, cy = 1.45, hy + 0.3
    b.box(m.stone, (cx, cy, 1.9), (0.62, 0.62, 3.8), bevel=0.03)
    b.box(m.dark_stone, (cx, cy, 3.85), (0.74, 0.74, 0.18), bevel=0.02)
    b.box(m.coals, (cx, cy, 3.95), (0.4, 0.4, 0.04), bevel=0.0)
    # The open smithy shed on the left front: posts, a sloping plank roof, a stone hearth of
    # glowing coals, a bellows.
    sx, sy = -1.05, front - 0.75
    for px, py in ((sx - 0.6, sy - 0.45), (sx + 0.6, sy - 0.45)):
        b.rod(m.timber, (px, py, 0.0), (px, py, 1.25), 0.05, verts=8)
    b.box(m.roof, (sx, sy + 0.05, 1.42), (1.5, 1.25, 0.08), bevel=0.02, rot=(-0.35, 0, 0))
    b.box(m.dark_stone, (sx - 0.1, sy + 0.15, 0.3), (0.8, 0.6, 0.6), bevel=0.03)
    b.box(m.coals, (sx - 0.1, sy + 0.15, 0.61), (0.6, 0.42, 0.04), bevel=0.0)
    b.blob(m.flame, (sx - 0.1, sy + 0.15, 0.66), (0.14, 0.1, 0.06))
    b.blob(m.leather if hasattr(m, "leather") else m.wood, (sx + 0.42, sy + 0.2, 0.45), (0.16, 0.12, 0.08))  # bellows
    # The yard: anvil, armor stand, a team shield, weapon rack, quench trough, barrels.
    anvil(b, m, 0.15, -1.0)
    armor_stand(b, m, 1.25, -0.85)
    b.rod(m.banner, (1.55, -1.55, 0.3), (1.6, -1.62, 0.3), 0.26, verts=20, bevel=0.02)  # shield on the ground, leaning
    b.box(m.wood, (-1.2, -1.75, 0.18), (0.8, 0.36, 0.36), bevel=0.02)
    b.box(m.water, (-1.2, -1.75, 0.34), (0.68, 0.26, 0.04), bevel=0.0)
    weapon_rack(b, m, 0.6, front - 0.45, w=0.7)
    barrel(b, m, 1.75, front - 0.35, r=0.16, h=0.42)
    crate(b, m, -0.35, -1.75, s=0.3, rot=0.3)
    return [(-0.2, hy, hw, hd)], [(-0.2, hy, hw, hd), (cx, cy, 0.62, 0.62)]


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


def build_bestiary(b, g, m):
    W, D = footprint(3)
    g.box(m.dirt, (0, 0, 0.02), (W - 0.15, D - 0.15, 0.04), bevel=0.02)
    hy, hw, hd = 1.55, 5.0, 2.6
    front = hy - hd / 2
    g.box(m.cobble, (0, hy, 0.05), (hw + 0.4, hd + 0.5, 0.06), bevel=0.02)
    # The beast house: heavy dark stone below, black timber above, a steep team roof with a
    # smoke vent on the ridge.
    b.box(m.dark_stone, (0, hy, 0.9), (hw, hd, 1.8), bevel=0.03)
    b.box(m.stone, (0, hy, 0.15), (hw + 0.12, hd + 0.12, 0.3), bevel=0.03)
    b.box(m.planks, (0, hy, 2.15), (hw + 0.06, hd + 0.06, 0.7), bevel=0.02)
    timber_frame(b, m, -hw / 2 - 0.03, hw / 2 + 0.03, front - 0.04, 1.8, 2.5, [-hw / 2, -1.5, 1.5, hw / 2])
    gable_roof(b, m, (0, hy, 2.5), hw + 0.06, hd + 0.06, 1.35, overhang=0.25, gable_mat=m.planks)
    b.box(m.dark_stone, (1.2, hy, 3.75), (0.5, 0.5, 0.8), bevel=0.03)
    b.box(m.coals, (1.2, hy, 4.16), (0.32, 0.32, 0.04), bevel=0.0)
    # The great gate: a tall stone arch, its iron portcullis half raised over a fire-lit pen.
    gx = -0.2
    b.box(m.stone, (gx, front - 0.08, 1.05), (1.9, 0.2, 2.1), bevel=0.04)
    b.box(m.coals, (gx, front - 0.12, 0.8), (1.35, 0.04, 1.55), bevel=0.0)
    b.rod(m.stone, (gx, front - 0.12, 1.6), (gx, front - 0.2, 1.6), 0.68, verts=24)   # arch head
    b.rod(m.coals, (gx, front - 0.15, 1.6), (gx, front - 0.21, 1.6), 0.55, verts=24)
    for k in range(7):  # portcullis bars
        x = gx - 0.6 + k * 0.2
        b.box(m.iron, (x, front - 0.24, 1.45), (0.05, 0.05, 1.1), bevel=0.0)
    for z in (1.05, 1.5, 1.95):
        b.box(m.iron, (gx, front - 0.26, z), (1.3, 0.05, 0.05), bevel=0.0)
    beast_skull(b, m, gx, front - 0.2, 2.45, s=1.1)
    for x in (gx - 1.25, gx + 1.25):
        torch(b, m, x, front - 0.06, 1.4)
    banner(b, m, 1.7, front, 1.7, w=0.4, h=1.0)
    banner(b, m, -2.0, front, 1.7, w=0.4, h=1.0)
    # The pen out front: a ring of heavy stakes round a scorched sand floor and a fire pit, a
    # chained post, a trough, hay, bones.
    py, pr = -1.55, 1.35
    g.box(m.dirt, (0, py, 0.045), (2 * pr, 2 * pr * 0.9, 0.02), bevel=0.3)
    for k in range(16):
        a = k / 16 * math.tau
        if -0.5 < math.sin(a) < 0.5 and math.cos(a) > 0.8:
            continue  # the pen gate gap on the right
        x, y = math.cos(a) * pr * 1.2, py + math.sin(a) * pr
        b.rod(m.timber, (x, y, 0.0), (x * 1.03, y, 0.75 + 0.08 * (k % 2)), 0.07, verts=8)
        b.cone(m.timber, (x * 1.03, y, 0.75 + 0.08 * (k % 2)), (x * 1.04, y, 0.9 + 0.08 * (k % 2)), 0.07, verts=8)
    for z in (0.3, 0.6):
        for k in range(16):
            a0, a1 = k / 16 * math.tau, (k + 1) / 16 * math.tau
            if (-0.5 < math.sin(a0) < 0.5 and math.cos(a0) > 0.8) or (-0.5 < math.sin(a1) < 0.5 and math.cos(a1) > 0.8):
                continue
            b.rod(m.wood, (math.cos(a0) * pr * 1.2, py + math.sin(a0) * pr, z), (math.cos(a1) * pr * 1.2, py + math.sin(a1) * pr, z), 0.035, verts=6)
    # Fire pit: a ring of stones round glowing coals and a low flame.
    for k in range(9):
        a = k / 9 * math.tau
        b.blob(m.rock, (-0.3 + math.cos(a) * 0.42, py + 0.1 + math.sin(a) * 0.36, 0.08), (0.13, 0.11, 0.09))
    b.blob(m.coals, (-0.3, py + 0.1, 0.06), (0.36, 0.3, 0.05))
    b.blob(m.flame, (-0.3, py + 0.1, 0.16), (0.16, 0.12, 0.12))
    # Chain post with a heavy iron ring.
    b.rod(m.timber, (0.65, py - 0.35, 0.0), (0.65, py - 0.35, 1.1), 0.09, verts=10)
    b.ring(m.iron, (0.65, py - 0.43, 0.75), 0.13, 0.03, axis="Y")
    for k in range(4):
        b.ring(m.iron, (0.65 + 0.06 * k, py - 0.48 - 0.1 * k, 0.6 - 0.15 * k), 0.06, 0.018, axis="X" if k % 2 else "Y")
    # Trough, hay, a pile of bones.
    b.box(m.wood, (-1.0, py - 0.75, 0.15), (0.8, 0.32, 0.3), bevel=0.02, rot=(0, 0, 0.25))
    b.box(m.water, (-1.0, py - 0.75, 0.29), (0.68, 0.22, 0.04), bevel=0.0, rot=(0, 0, 0.25))
    hay_bale(b, m, 2.6, front - 0.45, rot=0.2)
    hay_bale(b, m, 2.6, front - 0.45, z=0.34, rot=-0.1)
    hay_bale(b, m, -2.7, front - 0.6, rot=-0.3)
    for k in range(5):
        a = k * 1.3
        b.rod(m.bone, (0.4 + 0.25 * math.cos(a), py + 0.75 + 0.2 * math.sin(a), 0.06),
              (0.4 - 0.2 * math.cos(a), py + 0.75 - 0.15 * math.sin(a), 0.08), 0.035, verts=8)
    barrel(b, m, 2.9, front + 0.1, r=0.18, h=0.48)
    crate(b, m, -2.75, front + 0.15, s=0.34, rot=0.3)
    return [(0, hy, hw, hd)], [(0, hy, hw, hd)]


BUILDINGS = {"hq": build_hq, "depot": build_depot, "barracks": build_barracks, "tower": build_tower,
             "armory": build_armory, "watchtower": build_watchtower, "bestiary": build_bestiary}


def build_crystals(b, m, rng, count_frac, scale):
    """A crystal cluster on a bed of rock. Crystals are made biggest first, so keeping fewer of
    them (count_frac) leaves the main spires, as if the small ones were mined away."""
    W, D = footprint(1)
    for _ in range(3):
        p = (rng.uniform(-0.45, 0.45), rng.uniform(-0.5, 0.5), 0.02)
        rock(b, m, p, rng.uniform(0.35, 0.5), rng)
    crystals = []
    n = rng.randint(8, 10)
    for i in range(n):
        t = i / (n - 1)
        a = rng.uniform(0, math.tau)
        d = 0.0 if i == 0 else rng.uniform(0.2, 0.7) * (0.6 + 0.4 * t)
        size = (1.0 - 0.6 * t) * rng.uniform(0.85, 1.1)
        crystals.append(((math.cos(a) * d * 0.85, math.sin(a) * d * 1.05), size, a, d))
    keep = max(1, math.ceil(n * count_frac))
    for (x, y), size, a, d in crystals[:keep]:
        size *= scale
        h = 1.3 * size
        r = 0.17 * size + 0.04
        tilt = 0.15 + d * 0.6
        rot = (math.sin(a) * -tilt, math.cos(a) * tilt, rng.uniform(0, math.tau))
        spire(b, m.crystal, (x, y, 0.0), r, h, rot)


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
            pad = self._pass("ground")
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
            W, D = footprint({"hq": 3, "depot": 1, "barracks": 2, "tower": 2, "armory": 2, "watchtower": 1, "bestiary": 3}[name])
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
    sizes = {"hq": (15.0, 1.6), "depot": (5.5, 0.6), "barracks": (10.0, 1.0), "tower": (12.5, 3.2), "armory": (10.0, 1.2), "watchtower": (8.5, 2.6), "bestiary": (15.0, 1.6)}
    for name, build in BUILDINGS.items():
        if only and name not in only:
            continue
        tiles = []
        render_building(name, build, *sizes[name], info, tiles)
        save_preview(tiles, os.path.join(PREVIEW, f"{name}_building_preview.png"))
    if not only or "crystal" in only:
        tiles = []
        render_crystals(info, tiles)
        save_preview(tiles, os.path.join(PREVIEW, "crystal_preview.png"))
    write_info(info)
    print("DONE")


if __name__ == "__main__":  # (art/blender/faedrel_buildings.py imports this file for its parts)
    main()
