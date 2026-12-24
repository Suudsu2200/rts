extends RefCounted
## The Treefolk's weight, drawn: roots punching up out of the ground where its blow lands, leaves
## shaken from its crown, dust under its feet, and its fall when it's killed. Each maker returns an
## effect for main.gd's _effects; draw() draws them. Visual only: nothing here touches the game.

const UnitTypes = preload("res://unit_types.gd")
const SQUASH := 0.75                         # the ground is seen at a slant
const BARK := Color(0.27, 0.19, 0.12)
const BARK_LIGHT := Color(0.42, 0.31, 0.2)
const SOIL := Color(0.24, 0.17, 0.1)
const LEAF := Color(0.36, 0.55, 0.24)
const FALL_TIME := 0.75                      # s from its death to its crash (main.gd's _tree_lands)
const FOOT := 1.6                            # its feet are this many radii below its centre as drawn


## The blow lands: roots burst up across the arc in front (angle either side of dir), one after
## another in the direction of the swing, the earth cracks under them and clods fly.
static func quake(at: Vector2, dir: Vector2, angle: float, inner: float, outer: float) -> Dictionary:
	var roots := []
	var n := maxi(5, roundi(angle * 5.0))
	for i in n:
		var f := (i + 0.5) / n
		var a := dir.angle() + lerpf(angle, -angle, f) + randf_range(-0.08, 0.08)
		var r := lerpf(inner, outer, randf_range(0.6, 1.0))
		# [foot, lean, height, start, the crack it breaks open]
		var foot := _ground(a, r)
		roots.append([foot, cos(a) * randf_range(3.0, 7.0), randf_range(11.0, 19.0), f * 0.11,
				PackedVector2Array([_ground(a + randf_range(-0.25, 0.25), r * 0.78), foot, _ground(a + randf_range(-0.2, 0.2), r * 1.25)])])
	var clods := []
	for i in 14:
		var a := dir.angle() + randf_range(-angle, angle)
		clods.append([_ground(a, randf_range(inner, outer)), _ground(a, randf_range(20.0, 60.0)), randf_range(50.0, 120.0), randf_range(1.2, 2.8)])
	return {"kind": "quake", "pos": at, "roots": roots, "clods": clods, "t": 0.0, "dur": 1.5}


## Leaves shaken loose, drifting down from `height` above the ground.
static func leaves(at: Vector2, count: int, spread: float, height: float, tint: Color) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([Vector2(randf_range(-spread, spread), randf_range(-spread, spread) * 0.4), height * randf_range(0.6, 1.1),
				randf() * TAU, randf_range(0.75, 1.0), LEAF.lerp(tint, 0.75) if i % 3 == 0 else LEAF.lightened(randf_range(-0.1, 0.2))])
	return {"kind": "leaves", "pos": at, "parts": parts, "t": 0.0, "dur": 1.3}


static func footfall(at: Vector2) -> Dictionary:
	return {"kind": "footfall", "pos": at, "t": 0.0, "dur": 0.45}


## It dies the way a tree does: a creak, a slow lean, then all of it at once.
static func timber(u) -> Dictionary:
	return {"kind": "timber", "pos": u.position, "type": u.type_id, "r": u.radius, "facing": u._facing, "color": u.color,
			"variant": u.variant, "side": 1.0 if u._facing.x >= 0.0 else -1.0, "landed": false, "t": 0.0, "dur": 2.0}


static func _ground(a: float, r: float) -> Vector2:
	return Vector2(cos(a) * r, sin(a) * r * SQUASH)


static func draw(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	var k: float = t / e.dur
	match e.kind:
		"quake":
			_draw_quake(c, e, t)
		"leaves":
			for p in e.parts:
				var f: float = clampf(k / p[3], 0.0, 1.0)
				var pos: Vector2 = e.pos + p[0] + Vector2(sin(t * 5.0 + p[2]) * 5.0, -p[1] * (1.0 - f * f))
				var turn := Vector2.from_angle(sin(t * 6.0 + p[2]) * 1.2)
				c.draw_line(pos - turn * 2.0, pos + turn * 2.0, Color(p[4], 0.9 * (1.0 - maxf(k - 0.7, 0.0) / 0.3)), 2.0)
		"footfall":
			for s in [-1.0, 1.0]:
				c.draw_circle(e.pos + Vector2(s * (4.0 + 9.0 * sqrt(k)), -2.0 * k), 3.0 + 3.0 * k, Color(0.5, 0.42, 0.3, 0.22 * (1.0 - k)))
		"timber":
			_draw_timber(c, e, t)


static func _draw_quake(c: CanvasItem, e: Dictionary, t: float) -> void:
	var at: Vector2 = e.pos
	var scar := 1.0 - clampf((t - 0.5) / 1.0, 0.0, 1.0)
	for root in e.roots:
		var since: float = t - root[3]
		if since <= 0.0:
			continue
		var crack := PackedVector2Array()
		for p in root[4]:
			crack.append(at + p)
		c.draw_polyline(crack, Color(0.07, 0.05, 0.03, 0.55 * scar), 2.0)
		c.draw_circle(at + root[0], 5.0, Color(SOIL, 0.5 * scar))
		# Up in 60 ms, a little past its height, a beat standing, then drawn back down.
		var h: float
		if since < 0.06:
			h = since / 0.06 * 1.15
		elif since < 0.14:
			h = lerpf(1.15, 1.0, (since - 0.06) / 0.08)
		elif since < 0.42:
			h = 1.0
		else:
			h = 1.0 - clampf((since - 0.42) / 0.3, 0.0, 1.0)
		if h > 0.02:
			var foot: Vector2 = at + root[0]
			var tip := foot + Vector2(root[1], -root[2]) * h
			var mid := foot.lerp(tip, 0.5) + Vector2(-root[1] * 0.35, 0.0) * h
			c.draw_colored_polygon(PackedVector2Array([foot + Vector2(-3.2, 0.0), mid + Vector2(-1.8, 0.0), tip, mid + Vector2(1.8, 0.0), foot + Vector2(3.2, 0.0)]), BARK)
			c.draw_line(foot + Vector2(-1.2, 0.0), tip, BARK_LIGHT, 1.0)
			c.draw_circle(tip, 1.1, Color(UnitTypes.BLOOM_COLOR, 0.8 * h))
		var puff := clampf(since / 0.5, 0.0, 1.0)
		c.draw_circle(at + root[0] + Vector2(0.0, -5.0 * puff), 4.0 + 8.0 * puff, Color(0.48, 0.4, 0.28, 0.2 * (1.0 - puff)))
	if t < 0.6:
		for d in e.clods:
			var up: float = maxf(d[2] * t - 260.0 * t * t, 0.0)
			c.draw_circle(at + d[0] + d[1] * t + Vector2(0.0, -up), d[3], Color(SOIL.lightened(0.1), 1.0 - t / 0.6))


static func _draw_timber(c: CanvasItem, e: Dictionary, t: float) -> void:
	var r: float = e.r
	var f := clampf(t / FALL_TIME, 0.0, 1.0)
	var lean := 0.12 * f + 1.38 * pow(f, 3.2)         # it hangs, then goes
	if t > FALL_TIME:                                  # and rocks once where it lies
		lean -= 0.07 * absf(sin((t - FALL_TIME) * 14.0)) * exp(-(t - FALL_TIME) * 7.0)
	var fade := 1.0 - clampf((t - 1.4) / 0.6, 0.0, 1.0)
	var foot := Vector2(0.0, r * FOOT)
	c.draw_set_transform(e.pos + foot, lean * e.side, Vector2.ONE)
	UnitTypes.draw_body(c, e.type, -foot, r, e.facing, Color(e.color, fade), 0.0, "", 0.0, e.variant)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
