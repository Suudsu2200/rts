extends RefCounted
## Small things in the air and on the ground, shared by the units redone in one go (docs/overnight.md): a
## handful of flames, drops, leaves, stars or smoke thrown out by a blow; a puddle; a ring; and what a bolt
## of magic looks like as it flies. Seen only: nothing here touches the game.
## (feats_fx.gd draws these: every one is a "feat" in main.gd's _effects.)

const FLAT := 0.55
const HOT := Color(1.0, 0.86, 0.42)
const FLAME := Color(1.0, 0.45, 0.08)
const COAL := Color(0.75, 0.1, 0.02)
const ICHOR := Color(0.5, 0.92, 0.12)
const ICHOR_DARK := Color(0.16, 0.4, 0.04)
const BLOOM := Color(0.45, 1.0, 0.72)
const FAE := Color(0.62, 1.0, 0.8)
const PINK := Color(1.0, 0.62, 0.88)
const GOLD := Color(1.0, 0.8, 0.35)
const ARGENT := Color(0.62, 0.77, 1.0)
const SPORE := Color(0.45, 1.0, 0.8)


# --- Effects (main.gd's _effects) ---------------------------------------------------------------

## A handful of `shape` ("flame", "dot", "drop", "leaf", "star" or "smoke") thrown out from `at` along dir, up
## to `spread` radians to either side of it (all round, if dir is zero). Each goes from one colour to the
## other as it dies; `fall` pulls it down (px/s², negative: it rises).
static func burst(shape: String, at: Vector2, dir: Vector2, spread: float, count: int, speed: float, size: float, dur: float, from: Color, to: Color, fall := 0.0, scatter := 4.0) -> Dictionary:
	var parts := []
	for i in count:
		var way := dir.rotated(randf_range(-spread, spread)) if dir != Vector2.ZERO else Vector2.from_angle(randf() * TAU) * Vector2(1.0, 0.7)
		parts.append([Vector2(randf_range(-scatter, scatter), randf_range(-scatter, scatter) * 0.7), way * speed * randf_range(0.35, 1.0),
				size * randf_range(0.65, 1.25), randf_range(0.0, 0.22), randf() * TAU])
	return {"kind": "feat", "what": "bits", "shape": shape, "pos": at, "parts": parts, "from": from, "to": to, "fall": fall, "t": 0.0, "dur": dur}


## Something spilled: it spreads, lies there, and soaks away.
static func puddle(at: Vector2, size: float, color: Color, dur: float) -> Dictionary:
	var blobs := []
	for i in 6:
		blobs.append([Vector2.from_angle(i * TAU / 6.0 + randf_range(-0.4, 0.4)) * size * randf_range(0.45, 0.95), size * randf_range(0.25, 0.5)])
	return {"kind": "feat", "what": "puddle", "low": true, "pos": at, "size": size, "blobs": blobs, "color": color, "t": 0.0, "dur": dur}


## A ring of light opening along the ground.
static func ring(at: Vector2, reach: float, color: Color, dur: float) -> Dictionary:
	return {"kind": "feat", "what": "ring", "low": true, "pos": at, "size": reach, "color": color, "t": 0.0, "dur": dur}


## Ground that a Bear is holding: a ring that goes where he does.
static func ward(unit, reach: float, dur: float) -> Dictionary:
	return {"kind": "feat", "what": "ward", "low": true, "pos": unit.position, "unit": unit, "size": reach, "t": 0.0, "dur": dur}


## A blow that a Bear took for somebody: a shield, there and gone, and a thread of light back to him.
static func shield(at: Vector2, bear: Vector2) -> Dictionary:
	return {"kind": "feat", "what": "shield", "pos": at, "from": bear, "t": 0.0, "dur": 0.4}


## feats_fx.gd's draw, for these.
static func draw(c: CanvasItem, e: Dictionary) -> void:
	var k: float = e.t / e.dur
	match e.what:
		"ward":
			if is_instance_valid(e.unit) and not e.unit.dead:
				e.pos = e.unit.position
			var here := minf(k * 9.0, 1.0) * (1.0 - smoothstep(0.88, 1.0, k))
			var r: float = e.size * (0.7 + 0.3 * minf(k * 7.0, 1.0))
			c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
			c.draw_circle(Vector2.ZERO, r, Color(GOLD, 0.06 * here))
			c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 56, Color(GOLD, 0.55 * here), 1.8)
			for i in 16:  # battlements, going slowly round
				var a: float = i * TAU / 16.0 + e.t * 0.25
				c.draw_arc(Vector2.ZERO, r - 5.0, a, a + 0.2, 5, Color(GOLD, 0.5 * here), 5.0)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		"shield":
			var gone := 1.0 - k
			c.draw_line(e.pos.lerp(e.from, k * 0.8), e.from, Color(GOLD, 0.45 * gone), 1.4)
			var big := 7.0 * (1.0 + 0.35 * sin(minf(k * 3.0, 1.0) * PI))
			var pts := PackedVector2Array()
			for q in [[-0.8, -0.85], [0.0, -1.0], [0.8, -0.85], [0.75, 0.1], [0.42, 0.72], [0.0, 1.1], [-0.42, 0.72], [-0.75, 0.1]]:
				pts.append(e.pos + Vector2(q[0], q[1]) * big)
			c.draw_colored_polygon(pts, Color(GOLD, 0.35 * gone))
			pts.append(pts[0])
			c.draw_polyline(pts, Color(GOLD.lightened(0.5), gone), 1.3)
		"bits":
			for p in e.parts:
				var life: float = (k - p[3]) / (1.0 - p[3])
				if life <= 0.0 or life >= 1.0:
					continue
				var s: float = life * e.dur * (1.0 - p[3])
				var at: Vector2 = e.pos + p[0] + p[1] * (1.0 - exp(-3.0 * s)) / 3.0 + Vector2(0.0, 0.5 * e.fall * s * s)
				_bit(c, e.shape, at, p[1], p[2], p[4] + s * 9.0, life, Color(e.from.lerp(e.to, life), minf(life * 9.0, 1.0) * (1.0 - life * life)))
		"puddle":
			var wide := 1.0 - pow(1.0 - minf(k * 6.0, 1.0), 2.0)
			var color := Color(e.color, e.color.a * (1.0 - smoothstep(0.55, 1.0, k)))
			c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
			c.draw_circle(Vector2.ZERO, e.size * 0.72 * wide, color)
			for b in e.blobs:
				c.draw_circle(b[0] * wide, b[1] * wide, color)
			c.draw_circle(Vector2(-e.size * 0.2, -e.size * 0.25), e.size * 0.2 * wide, Color(e.color.lightened(0.5), 0.5 * color.a))
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		"ring":
			var out := 1.0 - (1.0 - k) * (1.0 - k)
			c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
			c.draw_arc(Vector2.ZERO, e.size * out, 0.0, TAU, 32, Color(e.color, 0.25 * (1.0 - k)), 6.0 * (1.0 - k) + 1.0)
			c.draw_arc(Vector2.ZERO, e.size * out, 0.0, TAU, 32, Color(e.color.lightened(0.4), 0.8 * (1.0 - k)), 1.4)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func _bit(c: CanvasItem, shape: String, at: Vector2, vel: Vector2, size: float, turn: float, life: float, color: Color) -> void:
	match shape:
		"flame":
			var up := Vector2(sin(turn) * 0.35 - vel.x * 0.006, -1.0).normalized()
			tear(c, at, up * size * 2.6 * (1.0 - 0.6 * life), size * (1.0 - 0.6 * life), color)
		"dot":
			c.draw_circle(at, size * 2.2 * (1.0 - 0.4 * life), Color(color, 0.16 * color.a))
			c.draw_circle(at, size * (1.0 - 0.5 * life), color)
		"drop":
			tear(c, at, -vel.normalized() * size * 2.4 * (1.0 - life), size * (1.0 - 0.35 * life), color)
		"leaf":
			var way := Vector2.from_angle(cos(turn * 0.6) * 0.8 + turn * 0.2) * size
			var side := way.orthogonal() * (0.2 + 0.25 * absf(sin(turn * 0.7)))
			c.draw_colored_polygon(PackedVector2Array([at - way, at - way * 0.1 + side, at + way * 1.25, at - way * 0.1 - side]), color)
		"star":
			star(c, at, size * (1.0 - 0.6 * life) * (0.75 + 0.35 * sin(turn * 2.0)), turn * 0.15, color)
		"smoke":
			c.draw_circle(at, size * (0.6 + 1.3 * life), Color(color, 0.3 * color.a))


## A flame, or a drop: round at the foot, drawn to a point along `way`.
static func tear(c: CanvasItem, at: Vector2, way: Vector2, wide: float, color: Color) -> void:
	if wide < 0.15 or way.length_squared() < 0.05:
		return
	var side := way.orthogonal().normalized() * wide
	var back := way.normalized() * wide
	var pts := PackedVector2Array()
	for i in 7:  # round the foot...
		var a := PI * i / 6.0
		pts.append(at + side * cos(a) - back * sin(a))
	for q in [[0.3, -0.8], [0.55, -0.46], [0.78, -0.2], [1.0, 0.0], [0.78, 0.2], [0.55, 0.46], [0.3, 0.8]]:  # ...and drawn in to the tip
		pts.append(at + way * q[0] + side * q[1])
	c.draw_colored_polygon(pts, color)


static func star(c: CanvasItem, at: Vector2, r: float, turn: float, color: Color) -> void:
	if r < 0.2:
		return
	var tint := PackedColorArray([color, color, color, color])
	for i in 2:  # two diamonds, crossed (as one polygon, the tiniest can't be triangulated)
		var ray := Vector2.from_angle(turn + i * PI / 2.0) * r
		var side := ray.orthogonal() * 0.25
		c.draw_primitive(PackedVector2Array([at + ray, at + side, at - ray, at - side]), tint, PackedVector2Array())


# --- Bolts (main.gd's _draw_orb) ------------------------------------------------------------------

## A bolt on its way, by its unit's "shot_look": at `at`, having come through e.trail, [where, when] points.
static func shot(c: CanvasItem, e: Dictionary, at: Vector2, fade: float) -> void:
	var flying: bool = e.t < e.flight
	var going: Vector2 = e.to - e.pos
	if e.trail.size() > 1 and e.trail[-1][0].distance_squared_to(e.trail[-2][0]) > 0.01:
		going = e.trail[-1][0] - e.trail[-2][0]
	going = going.normalized()
	var n := 0
	for pt in e.trail:
		n += 1
		var a: float = 1.0 - (e.t - pt[1]) / fade
		if a <= 0.0:
			continue
		var sway := going.orthogonal() * sin(n * 2.4) * 2.6 * (1.0 - a)
		match e.look:
			"flame", "skull":
				var heat := COAL.lerp(FLAME, minf(a * 1.6, 1.0)).lerp(HOT, maxf(a * 2.0 - 1.0, 0.0))
				tear(c, pt[0] + sway - Vector2(0.0, 5.0 * (1.0 - a)), -going * 15.0 * a + Vector2(0.0, -3.0), 3.4 * a, Color(heat, 0.45 * a))
			"holyfire":  # off a Descended's sword
				var cool := Color.WHITE.lerp(ARGENT, minf((1.0 - a) * 1.8, 1.0)).lerp(Color(0.25, 0.4, 0.95), maxf(1.0 - a * 2.2, 0.0))
				for s in [-1.0, 0.0, 1.0]:
					tear(c, pt[0] + sway * 0.6 + going.orthogonal() * 7.0 * s - going * 3.0 * absf(s) - Vector2(0.0, 6.0 * (1.0 - a)), -going * 17.0 * a + Vector2(0.0, -4.0), (4.4 - 1.2 * absf(s)) * a, Color(cool, 0.45 * a))
			"star":  # a Paragon Mage's
				tear(c, pt[0], -going * 20.0 * a, 7.5 * a, Color(ARGENT, 0.28 * a))
				if n % 2 == 0:
					star(c, pt[0] + sway * 2.6, 3.4 * a, n, Color(ARGENT.lightened(0.6), a))
			"ichor":
				if n % 2 == 0:
					c.draw_circle(pt[0] + sway + Vector2(0.0, 9.0 * (1.0 - a) * (1.0 - a)), 2.3 * a, Color(ICHOR, 0.85 * a))
			"seed":
				if n % 2 == 0:
					c.draw_circle(pt[0] + sway * 1.4, 1.5 * a, Color(BLOOM.lightened(0.3), 0.8 * a))
				c.draw_circle(pt[0], 3.0 * a, Color(BLOOM, 0.22 * a))
			"fae":
				c.draw_circle(pt[0], 1.7 * a, Color(FAE, 0.5 * a))
				if n % 3 == 0:
					star(c, pt[0] + sway * 1.6, 2.6 * a, n, Color(PINK if n % 2 == 0 else FAE.lightened(0.5), a))
	if not flying:
		return
	match e.look:
		"holyfire":  # a crescent of it, points back
			var lick := 1.0 + 0.16 * sin(e.t * 71.0)
			var across := going.orthogonal()
			for layer in 3:
				var w: float = [17.0, 13.0, 8.0][layer] * lick
				var d: float = [15.0, 10.0, 5.5][layer]
				c.draw_colored_polygon(PackedVector2Array([at + going * d, at + across * w * 0.62 + going * d * 0.25, at + across * w - going * d * 1.1, at + across * w * 0.4 - going * d * 0.35,
						at - going * d * 0.6, at - across * w * 0.4 - going * d * 0.35, at - across * w - going * d * 1.1, at - across * w * 0.62 + going * d * 0.25]),
						[Color(ARGENT, 0.45), Color(0.8, 0.89, 1.0, 0.8), Color.WHITE][layer])
		"star":
			for i in 4:
				c.draw_circle(at, 15.0 - 3.2 * i, Color(ARGENT, 0.13))
			tear(c, at, -going * 34.0, 9.0, Color(ARGENT, 0.6))
			tear(c, at, -going * 22.0, 5.5, Color(1.0, 1.0, 1.0, 0.9))
			star(c, at, 14.0, e.t * 14.0, ARGENT.lightened(0.5))
			star(c, at, 10.0, 0.6 - e.t * 14.0, Color.WHITE)
		"flame", "skull":
			var lick := 1.0 + 0.2 * sin(e.t * 61.0)
			if e.get("small", false):  # an Imp's
				tear(c, at, -going * 12.0 * lick, 4.2, Color(FLAME, 0.95))
				tear(c, at, -going * 7.0 * lick, 2.4, HOT)
				return
			tear(c, at, -going * 17.0 * lick, 6.2, Color(COAL, 0.6))
			tear(c, at, -going * 13.0 * lick, 4.9, Color(FLAME, 0.95))
			if e.look == "flame":
				tear(c, at, -going * 8.0 * lick, 3.1, HOT)
				c.draw_circle(at, 1.8, Color(1.0, 1.0, 0.9))
			else:  # the Hellpriest's have somebody in them
				var up := going.orthogonal()
				if up.y > 0.0:
					up = -up  # (it never flies upside down)
				c.draw_circle(at, 3.5, Color(0.95, 0.88, 0.7))
				c.draw_circle(at - up * 2.4 + going * 1.0, 2.1, Color(0.95, 0.88, 0.7))
				for s in [-1.0, 1.0]:
					c.draw_circle(at + going * (0.9 + 1.3 * s) + up * 0.4, 1.05, Color(0.3, 0.02, 0.0))
		"ichor":
			for i in 3:  # it wobbles as it goes
				var a: float = e.t * 21.0 + i * TAU / 3.0
				c.draw_circle(at + Vector2(cos(a), sin(a)) * 1.7, 4.0, ICHOR_DARK)
			for i in 3:
				var a: float = e.t * 21.0 + i * TAU / 3.0
				c.draw_circle(at + Vector2(cos(a), sin(a)) * 1.7, 3.1, ICHOR)
			c.draw_circle(at + Vector2(-1.4, -1.8), 1.2, ICHOR.lightened(0.7))
		"seed":
			c.draw_circle(at, 7.0, Color(BLOOM, 0.2))
			for i in 3:  # three little leaves, spinning it along
				var way := Vector2.from_angle(e.t * 26.0 + i * TAU / 3.0) * 6.5
				var side := way.orthogonal() * 0.24
				c.draw_colored_polygon(PackedVector2Array([at, at + way * 0.5 + side, at + way, at + way * 0.5 - side]), Color(0.35, 0.8, 0.35))
			c.draw_circle(at, 2.7, BLOOM.lightened(0.55))
		"fae":
			c.draw_circle(at, 4.6, Color(FAE, 0.25))
			star(c, at, 6.0, e.t * 14.0, Color(FAE, 0.9))
			star(c, at, 3.4, e.t * 14.0 + PI / 4.0, Color(1.0, 1.0, 1.0, 0.95))


## Something going up in flames across `r` px: a flash, a wall of fire rolling outward, and smoke off the top of it.
static func blaze(c: CanvasItem, at: Vector2, r: float, k: float) -> void:
	var out := 1.0 - pow(1.0 - k, 3.0)
	c.draw_set_transform(at, 0.0, Vector2(1.0, 0.7))
	for i in 3:
		c.draw_circle(Vector2.ZERO, r * (0.35 + 0.75 * out) * (1.0 - 0.24 * i), Color(FLAME, 0.13 * (1.0 - k)))
	c.draw_circle(Vector2.ZERO, r * 0.6 * (1.0 - k), Color(1.0, 0.95, 0.75, 0.8 * maxf(1.0 - k * 3.0, 0.0)))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for row in 2:
		var n := 15 if row == 0 else 9
		for i in n:
			var a := (i + 0.5 * row) * TAU / n + 0.35 * sin(i * 5.1)
			var far := r * out * (1.0 if row == 0 else 0.55) * (0.85 + 0.2 * sin(i * 3.7))
			var way := Vector2(cos(a), sin(a) * 0.7)
			var life := clampf(k * (1.0 + 0.25 * sin(i * 2.3)), 0.0, 1.0)
			var heat := HOT.lerp(FLAME, minf(life * 2.2, 1.0)).lerp(COAL, maxf(life * 2.0 - 1.0, 0.0))
			var tall := r * (0.42 if row == 0 else 0.55) * (1.0 - life)
			tear(c, at + way * far, (way * 0.7 + Vector2(0.0, -1.0)) * tall, r * 0.14 * (1.0 - life * 0.7), Color(heat, 0.9 * (1.0 - life * life)))
	for i in 6:
		var f := clampf(k * 1.4 - 0.3, 0.0, 1.0)
		if f > 0.0:
			c.draw_circle(at + Vector2(cos(i * 1.05) * r * 0.6 * out, sin(i * 1.05) * r * 0.35 * out - 26.0 * f), r * (0.14 + 0.16 * f), Color(0.1, 0.085, 0.085, 0.22 * (1.0 - f)))
