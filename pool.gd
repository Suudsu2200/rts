extends Node2D
## A pool of Essence, the second thing workers gather (experiments.gd: "essence"). It wells up from below at its own pace
## and no faster: draw it down and the workers stand and wait for it, leave it a while and it's brim-full. Three can draw
## from it at once. A third base's pool is a deep one, and fills twice as fast.
##
## To a worker it's a mineral field like any other (mineral.gd): the same names do the same things.

const Terrain = preload("res://terrain.gd")
const Disc = preload("res://disc.gd")
const COLOR := Color(0.8, 0.42, 1.0)
const DEEP := Color(0.27, 0.07, 0.4)
const HOLDS := 160.0
const WELLS := 1.5       # Essence a second that comes up into it
const HANDS := 3         # workers who can draw from it at once
const LIP := 0.36        # the picture of the lip, scaled to two cells

static var _lip: Texture2D

var is_building := false
var is_pool := true
var game
var cell := Vector2i.ZERO        # its top left cell; it covers two by two
var radius := float(Terrain.CELL)
var dead := false
var rich := false
var holds := HOLDS
var level := HOLDS
var _at := {}                    # who's drawing from it now
var _clock := randf() * 9.0
var _rings := []                 # [where, how old]


func setup(c: Vector2i, deep: bool) -> void:
	cell = c
	rich = deep
	holds = HOLDS * (1.75 if deep else 1.0)
	level = holds
	position = Terrain.CELL * (Vector2(c) + Vector2.ONE)


func footprint() -> Rect2i:
	return Rect2i(cell, Vector2i.ONE * 2)


func edge_dist(p: Vector2) -> float:
	var h := float(Terrain.CELL)
	return p.distance_to(p.clamp(position - Vector2(h, h), position + Vector2(h, h)))


func is_free_for(worker) -> bool:
	for w in _at.keys():
		if not is_instance_valid(w) or w.dead or w.mineral != self:
			_at.erase(w)
	return _at.has(worker) or (_at.size() < HANDS and level >= worker.CARRY * (_at.size() + 1))


func claim(worker) -> void:
	_at[worker] = true


func release(worker) -> void:
	_at.erase(worker)


func take(n: int) -> int:
	var got := mini(n, int(level))
	level -= got
	_rings.append([Vector2(randf_range(-14, 14), randf_range(-8, 8)), 0.0])
	return got


func _physics_process(delta: float) -> void:
	level = minf(level + WELLS * (2.0 if rich else 1.0) * delta, holds)


func _process(delta: float) -> void:
	if not game.in_view(position):
		return
	_clock += delta
	for r in _rings:
		r[1] += delta
	_rings = _rings.filter(func(r): return r[1] < 1.4)
	queue_redraw()


func _draw() -> void:
	if _lip == null:
		_lip = load("res://assets/buildings/pool.png")
	var big := 1.12 if rich else 1.0
	var full := sqrt(level / holds)
	var on := 0.55 + 0.45 * full
	# The light of it on the ground, the bed, and what's in it.
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(big, big * 0.8))
	Disc.dot(self, Vector2.ZERO, 58.0, Color(COLOR, 0.05 * on))
	Disc.dot(self, Vector2.ZERO, 46.0, Color(COLOR, 0.07 * on))
	Disc.dot(self, Vector2.ZERO, 33.0, Color(0.09, 0.075, 0.11))
	var r := 6.0 + 26.0 * full
	Disc.dot(self, Vector2.ZERO, r, DEEP.lightened(0.05 + 0.03 * sin(_clock * 1.3)))
	for i in 3:
		var a := _clock * (0.35 + 0.12 * i) + i * 2.1
		Disc.dot(self, Vector2(cos(a), sin(a * 1.3)) * r * 0.32, r * (0.62 - 0.13 * i), Color(COLOR, 0.13 + 0.05 * i))
	Disc.dot(self, Vector2.ZERO, r * (0.22 + 0.04 * sin(_clock * 2.0)), Color(1.0, 0.82, 1.0, 0.4))
	draw_arc(Vector2.ZERO, r, 0.0, TAU, 36, Color(COLOR.lightened(0.35), 0.5), 1.4)
	for k in 2:  # it wells up from the middle
		var f := fposmod(_clock * 0.35 + k * 0.5, 1.0)
		draw_arc(Vector2.ZERO, r * f, 0.0, TAU, 28, Color(1.0, 0.85, 1.0, 0.28 * (1.0 - f)), 1.2)
	for d in _rings:
		var f: float = d[1] / 1.4
		draw_arc(d[0] * full, 3.0 + 15.0 * f, 0.0, TAU, 20, Color(1, 1, 1, 0.5 * (1.0 - f)), 1.3)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var s := _lip.get_size() * LIP * big
	draw_texture_rect(_lip, Rect2(-s * 0.5, s), false)
	for i in 5:  # and goes up off the top in motes
		var age := fposmod(_clock * 0.3 + i * 0.2, 1.0)
		var x := sin(i * 2.4 + floorf(_clock * 0.3 + i * 0.2) * 1.9) * 20.0 * full
		Disc.dot(self, Vector2(x + 3.0 * sin(age * 6.0 + i), 5.0 - age * 40.0), 1.7 * (1.0 - age) + 0.5, Color(COLOR.lightened(0.4), 0.75 * sin(age * PI) * on))
