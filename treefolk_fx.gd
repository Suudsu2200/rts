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


## The foot comes down: roots burst up across the arc in front (angle either side of dir), the near
## ones first, running outward, the earth cracks under them and clods fly.
static func quake(at: Vector2, dir: Vector2, angle: float, inner: float, outer: float) -> Dictionary:
	var roots := []
	var n := maxi(5, roundi(angle * 5.0))
	for i in n:
		var f := (i + 0.5) / n
		var a := dir.angle() + lerpf(angle, -angle, f) + randf_range(-0.08, 0.08)
		var r := lerpf(inner, outer, randf_range(0.6, 1.0))
		# [foot, lean, height, start, the crack it breaks open]
		var foot := _ground(a, r)
		roots.append([foot, cos(a) * randf_range(3.0, 7.0), randf_range(11.0, 19.0), 0.13 * (r - inner) / maxf(outer - inner, 1.0),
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
			"variant": u.variant, "side": 1.0 if cos(UnitTypes.sprite_frame(u._facing) * TAU / UnitTypes.SPRITE_DIRS) > -0.01 else -1.0,
			"landed": false, "t": 0.0, "dur": 2.3}


static func _ground(a: float, r: float) -> Vector2:
	return Vector2(cos(a) * r, sin(a) * r * SQUASH)


static func draw(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	if t < 0.0:
		return  # not yet
	var k: float = t / e.dur
	match e.kind:
		"quake":
			_draw_quake(c, e, t, false)
		"leaves":
			for p in e.parts:
				var f: float = clampf(k / p[3], 0.0, 1.0)
				var pos: Vector2 = e.pos + p[0] + Vector2(sin(t * 5.0 + p[2]) * 5.0, -p[1] * (1.0 - f * f))
				var turn := Vector2.from_angle(sin(t * 6.0 + p[2]) * 1.2 + p[2])
				var side := turn.orthogonal() * (0.9 + 0.7 * absf(sin(t * 7.0 + p[2])))  # a leaf, turning over as it comes
				var hue: Color = p[4]
				hue.a = 0.95 * (1.0 - maxf(k - 0.7, 0.0) / 0.3)
				c.draw_colored_polygon(PackedVector2Array([pos - turn * 2.6, pos - turn * 0.9 + side, pos + turn * 0.6 + side * 0.8, pos + turn * 3.6, pos + turn * 0.6 - side * 0.8, pos - turn * 0.9 - side]), hue)
		"footfall":
			for s in [-1.0, 1.0]:
				c.draw_circle(e.pos + Vector2(s * (4.0 + 9.0 * sqrt(k)), -2.0 * k), 3.0 + 3.0 * k, Color(0.5, 0.42, 0.3, 0.22 * (1.0 - k)))
		"timber":
			_draw_timber(c, e, t)


## What a quake does to the ground, drawn beneath everybody: the crater, the cracks, and the roots that
## come up behind whoever made it. (The near ones are drawn over, with the clods.)
static func draw_ground(c: CanvasItem, e: Dictionary) -> void:
	if e.t >= 0.0:
		_draw_quake(c, e, e.t, true)


static func _draw_quake(c: CanvasItem, e: Dictionary, t: float, under: bool) -> void:
	var at: Vector2 = e.pos
	if under and e.has("slam"):  # where the foot came down: a crater, and a ring of dust thrown out flat
		var hole: Vector2 = at + e.slam
		c.draw_set_transform(hole, 0.0, Vector2(1.0, SQUASH * 0.8))
		c.draw_circle(Vector2.ZERO, 15.0, Color(0.05, 0.035, 0.02, 0.4 * (1.0 - clampf((t - 0.7) / 0.8, 0.0, 1.0))))
		var ring := clampf(t / 0.4, 0.0, 1.0)
		if ring < 1.0:
			c.draw_arc(Vector2.ZERO, 12.0 + 44.0 * sqrt(ring), 0.0, TAU, 40, Color(0.72, 0.62, 0.45, 0.4 * (1.0 - ring)), 2.2 * (1.0 - ring) + 0.4)
			for i in 20:  # dust, rolling out ahead of it
				var way := Vector2.from_angle(i * TAU / 20.0 + 0.2 * sin(i * 3.7))
				var puff := (4.0 + 6.0 * ring) * (0.8 + 0.35 * sin(i * 2.3))
				for soft in 3:
					c.draw_circle(way * (13.0 + (40.0 + 9.0 * sin(i * 1.9)) * sqrt(ring)), puff * (1.0 - 0.25 * soft), Color(0.6, 0.51, 0.38, 0.17 * (1.0 - ring)))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var scar := 1.0 - clampf((t - 0.5) / 1.0, 0.0, 1.0)
	for root in e.roots:
		var since: float = t - root[3]
		if since <= 0.0:
			continue
		var crack := PackedVector2Array()
		for p in root[4]:
			crack.append(at + p)
		if under:
			c.draw_polyline(crack, Color(0.07, 0.05, 0.03, 0.55 * scar), 2.0)
			c.draw_circle(at + root[0], 5.0, Color(SOIL, 0.5 * scar))
		if (root[0].y < 0.0) != under:
			continue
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
	if t < 0.6 and not under:
		for d in e.clods:
			var up: float = maxf(d[2] * t - 260.0 * t * t, 0.0)
			c.draw_circle(at + d[0] + d[1] * t + Vector2(0.0, -up), d[3], Color(SOIL.lightened(0.1), 1.0 - t / 0.6))


## The drawn fall (treant_death): when each frame gives way to the next, and how far over the tree is
## in each (radians). It hangs, then goes: the frames come faster and faster until it's down.
const FALL_UNTIL := [0.1, 0.22, 0.36, 0.48, 0.58, 0.66, FALL_TIME, 0.85, 0.97, INF]
const FALL_LEAN := [0.0, 0.04, 0.1, 0.22, 0.46, 0.82, 1.22, 1.54, 1.44, 1.53]


static func _draw_timber(c: CanvasItem, e: Dictionary, t: float) -> void:
	var frame := 0
	while t >= FALL_UNTIL[frame]:
		frame += 1
	var r: float = e.r
	# The frames are drawn with the falling tree kept in the middle of the picture; put most of that
	# back, so its foot stays about where it stood and its crown lands well out to the side.
	var at: Vector2 = e.pos + Vector2(e.side * r * 1.95 * sin(FALL_LEAN[frame]), 0.0)
	var fade := 1.0 - clampf((t - 1.7) / 0.6, 0.0, 1.0)
	var gone := smoothstep(FALL_TIME * 0.5, FALL_TIME, t)  # its side's colour goes out of it (as unit_feel.gd's ASH, GLOOM)
	UnitTypes.draw_body(c, e.type, at, r, e.facing, Color(e.color.lerp(Color(0.36, 0.36, 0.38), gone), fade), -0.45 * gone, "death", (frame + 0.5) / FALL_UNTIL.size(), e.variant)
