extends Node2D
## A mineral field: one map cell of crystals that workers mine 5 at a time.
## Only one worker can mine a field at once (others wait or move to a free field).

const Terrain = preload("res://terrain.gd")
## Crystal clusters rendered by art/blender/buildings.py: crystal_<variant>_<stage>.png, stage 0
## full to 2 nearly mined out, each with its shadow, anchored on the cell centre.
const SpriteInfo = preload("res://assets/buildings/sprite_info.gd")
const SPRITE_SCALE := 18.0 / SpriteInfo.PX_PER_UNIT * Terrain.CELL / 40.0
const VARIANTS := 3
const STAGES := 3
const COLOR := Color(0.35, 0.8, 1.0)
const START_AMOUNT := 1500

static var _textures := {}
static var _glow: Texture2D

var is_building := false
var is_pool := false
var game  # main.gd
var cell := Vector2i.ZERO
var radius := Terrain.CELL * 0.5
var amount := START_AMOUNT
var dead := false
var miner = null  # the worker currently mining it
var _variant := 1


func setup(c: Vector2i) -> void:
	cell = c
	position = Terrain.CELL * (Vector2(c) + Vector2(0.5, 0.5))
	_variant = 1 + posmod(c.x * 7 + c.y * 13, VARIANTS)


func footprint() -> Rect2i:
	return Rect2i(cell, Vector2i.ONE)


## Distance from a point to the field's edge.
func edge_dist(p: Vector2) -> float:
	var h := Terrain.CELL * 0.5
	return p.distance_to(p.clamp(position - Vector2(h, h), position + Vector2(h, h)))


func is_free_for(worker) -> bool:
	return miner == null or miner == worker or not is_instance_valid(miner) or miner.dead


func claim(worker) -> void:
	miner = worker


func release(worker) -> void:
	if miner == worker:
		miner = null


## Removes up to n minerals; returns how many were taken. The field disappears when empty.
func take(n: int) -> int:
	var got := mini(n, amount)
	amount -= got
	queue_redraw()
	if amount <= 0 and not dead:
		dead = true
		game.on_mineral_depleted(self)
		queue_free()
	return got


func _draw() -> void:
	# Fewer, smaller crystals as the field runs down.
	var frac := float(amount) / START_AMOUNT
	var stage := clampi(int((1.0 - frac) * STAGES), 0, STAGES - 1)
	var sprite := "crystal_%d_%d" % [_variant, stage]
	if not _textures.has(sprite):
		_textures[sprite] = load("res://assets/buildings/" + sprite + ".png")
	if _glow == null:
		var g := GradientTexture2D.new()
		g.fill = GradientTexture2D.FILL_RADIAL
		g.fill_from = Vector2(0.5, 0.5)
		g.fill_to = Vector2(1.0, 0.5)
		g.gradient = Gradient.new()
		g.gradient.set_color(0, Color(1, 1, 1, 1))
		g.gradient.set_color(1, Color(1, 1, 1, 0))
		_glow = g
	# A soft blue glow on the ground around the crystals.
	var glow := (52.0 - 8.0 * stage) * Terrain.CELL / 40.0
	draw_texture_rect(_glow, Rect2(Vector2(-glow * 0.5, -glow * 0.38), Vector2(glow, glow * 0.76)), false, Color(COLOR, 0.28))
	var tex: Texture2D = _textures[sprite]
	draw_texture_rect(tex, Rect2(-SpriteInfo.ANCHORS[sprite] * SPRITE_SCALE, tex.get_size() * SPRITE_SCALE), false)
