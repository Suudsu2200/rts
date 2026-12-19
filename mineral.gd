extends Node2D
## A mineral field: one map cell of crystals that workers mine 5 at a time.
## Only one worker can mine a field at once (others wait or move to a free field).

const Terrain = preload("res://terrain.gd")
const COLOR := Color(0.35, 0.8, 1.0)
const START_AMOUNT := 1500

var is_building := false
var game  # main.gd
var cell := Vector2i.ZERO
var radius := 20.0
var amount := START_AMOUNT
var dead := false
var miner = null  # the worker currently mining it
var _shards: Array = []  # [offset, size, rotation]


func setup(c: Vector2i) -> void:
	cell = c
	position = Terrain.CELL * (Vector2(c) + Vector2(0.5, 0.5))
	var rng := RandomNumberGenerator.new()
	rng.seed = c.x * 1000 + c.y
	for i in 5:
		_shards.append([Vector2(rng.randf_range(-10, 10), rng.randf_range(-10, 10)), rng.randf_range(6.0, 10.0), rng.randf_range(-0.5, 0.5)])


func footprint() -> Rect2i:
	return Rect2i(cell, Vector2i.ONE)


## Distance from a point to the field's edge.
func edge_dist(p: Vector2) -> float:
	var h := Terrain.CELL * 0.5
	return p.distance_to(p.clamp(position - Vector2(h, h), position + Vector2(h, h)))


func is_free_for(worker) -> bool:
	return miner == null or miner == worker or not is_instance_valid(miner) or miner.dead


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
	var frac := float(amount) / START_AMOUNT
	var shown := clampi(ceili(frac * _shards.size()), 1, _shards.size())  # fewer crystals as it runs down
	draw_circle(Vector2(3, 5), 17.0, Color(0, 0, 0, 0.25))
	for i in shown:
		var s: Array = _shards[i]
		var at: Vector2 = s[0]
		var sz: float = s[1]
		var pts := PackedVector2Array([Vector2(0, -sz * 1.4), Vector2(sz * 0.6, 0), Vector2(0, sz * 0.5), Vector2(-sz * 0.6, 0)])
		for k in pts.size():
			pts[k] = at + pts[k].rotated(s[2])
		draw_colored_polygon(pts, COLOR.darkened(0.15))
		draw_colored_polygon(PackedVector2Array([pts[0], pts[1], pts[2]]), COLOR.lightened(0.35))
		draw_polyline(PackedVector2Array([pts[0], pts[1], pts[2], pts[3], pts[0]]), COLOR.darkened(0.6), 1.0)
