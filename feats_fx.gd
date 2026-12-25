extends RefCounted
## What the air and the ground do round four units as they fight (unit_feel.gd says when):
##   Mage             power drawn out of the air into his crystal, a sigil that takes shape before him,
##                    and shatters as the orb goes through it
##   Horseman         the long bright path of a sabre
##   Gryphon          the four lines its talons leave, and the wind off its wings
##   Infernal Engine  fire, smoke and dust thrown out as it lets go; embers off its furnace
##   Cleric           the light she gives, winding its way over and coming up round whoever it's for
##   Worker           what comes off the rock
##   Dryad            leaves shaken loose, and the flowers she leaves behind her
## Seen only: nothing here touches the game.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const RuinFx = preload("res://ruin_fx.gd")

const ARCANE := Color(0.62, 0.36, 1.0)
const FROST := Color(0.62, 0.82, 1.0)
const STEEL := Color(0.93, 0.96, 1.0)
const BLOOD := Color(1.0, 0.42, 0.3)
const TALON := Color(1.0, 0.86, 0.5)
const EMBER := Color(1.0, 0.45, 0.1)
const DUST := Color(0.5, 0.42, 0.3)
const SMOKE := Color(0.1, 0.085, 0.085)
const GRACE := Color(1.0, 0.84, 0.42)
const SILVER := Color(0.6, 0.83, 1.0)     # with Blessed Silver
const CRYSTAL := Color(0.3, 0.75, 1.0)
const FLAT := 0.55   # how far a circle on the ground is squashed


## Where a point of a unit's model is drawn, from the middle of its body: ahead of it, to its right and
## up from its waist, in the units it was modelled in.
static func on_model(u, p: Vector3) -> Vector2:
	var fwd := Vector2.from_angle(UnitTypes.sprite_frame(u._facing) * TAU / UnitTypes.SPRITE_DIRS)
	var g := fwd * p.x - fwd.orthogonal() * p.y
	return Vector2(g.x, g.y * 0.82 - p.z * 0.57) * u.radius * 2.0 * u._tdef.get("sprite_scale", 1.0) * 3.2 / u._tdef.get("span", 3.2)


# --- Drawn on the unit, every frame ---------------------------------------------------------

## The Mage gathers: p (0..1) of the way to letting go. Light runs in from all round him to the
## crystal, and a sigil turns in the air where the orb will leave.
static func gather(u, body: Vector2, p: float) -> void:
	var gem := body + on_model(u, Vector3(0.35, 0.29, 1.08).lerp(Vector3(-0.62, 0.36, 0.95), smoothstep(0.0, 0.55, p)))
	var clock: float = u._cast_clock
	for i in 3:  # laid over one another: bright in the middle, no hard edge
		u.draw_circle(gem, (3.0 + 6.0 * p) * (1.0 - 0.28 * i), Color(ARCANE, 0.1 + 0.1 * p))
	for i in 12:
		var ph := fposmod(clock * 2.3 + i * 0.618, 1.0)
		var a := i * 2.4 + clock * 0.8 + ph * 2.2  # curling in
		var r := (1.0 - ph) * (1.0 - ph) * 30.0 + 2.0
		var here := gem + Vector2(cos(a) * r, sin(a) * r * 0.8)
		var a2 := a - 0.22
		var r2 := r + 3.5 * (1.0 - ph) + 0.6
		u.draw_line(gem + Vector2(cos(a2) * r2, sin(a2) * r2 * 0.8), here, Color(FROST if i % 3 == 0 else ARCANE.lightened(0.25), p * sin(ph * PI)), 1.1)
	var fwd: Vector2 = u._facing
	sigil(u, body + on_model(u, Vector3(1.25, 0.12, 0.62)), fwd, 9.5 * smoothstep(0.1, 0.75, p), clock * 2.0, 0.85 * smoothstep(0.1, 0.8, p))


## A circle of runes standing in the air, facing along `dir`.
static func sigil(c: CanvasItem, at: Vector2, dir: Vector2, r: float, turn: float, alpha: float) -> void:
	if r < 0.5 or alpha <= 0.01:
		return
	c.draw_set_transform(at, dir.angle(), Vector2(0.42 + 0.3 * absf(dir.y), 1.0))
	c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 28, Color(ARCANE, 0.3 * alpha), 3.0)
	c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 28, Color(ARCANE.lightened(0.5), alpha), 1.0)
	c.draw_arc(Vector2.ZERO, r * 0.7, 0.0, TAU, 24, Color(FROST, 0.6 * alpha), 0.7)
	for square in 2:
		var pts := PackedVector2Array()
		for k in 5:
			pts.append(Vector2.from_angle(turn + square * PI / 4.0 + k * TAU / 4.0) * r * 0.7)
		c.draw_polyline(pts, Color(ARCANE.lightened(0.4), 0.75 * alpha), 0.8)
	for k in 8:
		var way := Vector2.from_angle(-turn * 0.7 + k * TAU / 8.0)
		c.draw_line(way * r * 0.78, way * r * 0.93, Color(FROST, alpha), 1.2)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## A Cleric's light: three threads of it wound round one another from her hand to an ally, motes drifting
## along them; a ring of it on the ground round the ally, and more rising off them.
static func blessing(c: CanvasItem, from: Vector2, to: Vector2, r: float, clock: float, color: Color) -> void:
	var way := to - from
	var side := way.orthogonal().normalized()
	var arch := Vector2(0.0, -minf(way.length() * 0.16, 14.0))
	var steps := 14
	for thread in 3:
		var last := from
		for i in range(1, steps + 1):
			var f := float(i) / steps
			var spread := sin(f * PI)
			var now := from + way * f + arch * spread + side * sin(f * 7.0 - clock * 5.0 + thread * TAU / 3.0) * 3.6 * spread
			var pulse := 0.55 + 0.45 * sin(f * 9.0 - clock * 7.0 + thread)
			c.draw_line(last, now, Color(color, 0.2 * pulse), 3.4)
			c.draw_line(last, now, Color(color.lightened(0.55), 0.75 * pulse), 1.0)
			last = now
	for i in 5:
		var f := fposmod(clock * 0.75 + i / 5.0, 1.0)
		c.draw_circle(from + way * f + arch * sin(f * PI) + side * sin(f * 11.0 + i * 2.0) * 4.0, 1.5, Color(color.lightened(0.6), sin(f * PI)))
	for i in 3:  # her hand: bright in the middle, no hard edge
		c.draw_circle(from, 5.0 * (1.0 - 0.28 * i), Color(color.lightened(0.3), 0.22))
	var ground := to + Vector2(0.0, r * 0.9)
	c.draw_set_transform(ground, 0.0, Vector2(1.0, FLAT))
	for i in 2:
		var f := fposmod(clock * 0.8 + i * 0.5, 1.0)
		c.draw_arc(Vector2.ZERO, r * (0.7 + 1.0 * f), 0.0, TAU, 28, Color(color, 0.5 * sin(f * PI)), 1.6)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in 8:
		var f := fposmod(clock * 0.9 + i * 0.618, 1.0)
		var a := i * 2.4 + f * 2.5
		var at := ground + Vector2(cos(a) * r * 0.95, sin(a) * r * 0.45 - f * r * 2.6)
		c.draw_circle(at, 1.7 * (1.0 - 0.5 * f), Color(color.lightened(0.4), 0.85 * sin(f * PI)))


## Embers off an Engine's furnace, thicker as it strains to fire (p 0..1).
static func embers(u, body: Vector2, p: float) -> void:
	var from := body + on_model(u, Vector3(-0.55, 0.0, 0.0))
	for i in 5 + int(6.0 * p):
		var ph := fposmod(u._cast_clock * (0.7 + 0.5 * p) + i * 0.618, 1.0)
		var at := from + Vector2(sin(i * 2.1 + ph * 5.0) * (4.0 + 4.0 * ph), -4.0 - 22.0 * ph)
		u.draw_circle(at, 1.2 * (1.0 - ph) + 0.3, Color(EMBER.lightened(0.35 * (1.0 - ph)), 0.8 * sin(ph * PI)))


# --- Effects (main.gd's _effects) ---------------------------------------------------------------

## The sigil bursts forward off the orb.
static func shatter(at: Vector2, dir: Vector2) -> Dictionary:
	var parts := []
	for i in 12:
		parts.append([dir.rotated(randf_range(-1.0, 1.0)) * randf_range(12.0, 40.0), randf_range(0.6, 1.4)])
	return {"kind": "feat", "what": "shatter", "pos": at, "dir": dir, "parts": parts, "t": 0.0, "dur": 0.36}


## The path of a sabre: from behind one shoulder right round to the other side. deadly: it found
## somebody with no armour on.
static func sabre(at: Vector2, dir: Vector2, spin: float, deadly: bool) -> Dictionary:
	return {"kind": "feat", "what": "sabre", "pos": at, "a": dir.angle(), "spin": spin, "deadly": deadly, "t": 0.0, "dur": 0.3}


## Talons drawn down through `at`: four lines, curving in toward one another.
static func talons(at: Vector2, dir: Vector2, spin: float, deadly: float) -> Dictionary:
	return {"kind": "feat", "what": "talons", "pos": at, "dir": dir, "spin": spin, "size": deadly, "t": 0.0, "dur": 0.42}


## Splinters knocked off whatever a pick went into, bouncing once before they lie still.
static func chips(at: Vector2, dir: Vector2, count: int, color: Color) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([dir.rotated(randf_range(-1.3, 1.3)) * randf_range(8.0, 24.0), randf_range(10.0, 24.0), randf_range(1.0, 2.2), randf() * TAU, color.lightened(randf_range(0.0, 0.4))])
	return {"kind": "feat", "what": "chips", "pos": at, "parts": parts, "t": 0.0, "dur": 0.75}


## Wind beaten down onto the ground at `at`, rolling out all round.
static func gust(at: Vector2, reach: float, count: int) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([(i + randf()) * TAU / count, randf_range(0.75, 1.1), randf_range(3.0, 6.0)])
	return {"kind": "feat", "what": "gust", "pos": at, "reach": reach, "parts": parts, "t": 0.0, "dur": 0.6}


## A few feathers knocked loose (drawn by falls.gd).
static func feathers(at: Vector2, count: int, drop: float, team: Color) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([Vector2(randf_range(-12.0, 12.0), randf_range(-6.0, 6.0)), randf_range(14.0, 26.0) + drop, randf() * TAU, randf_range(0.7, 1.2),
				team if i % 3 == 2 else Color(0.93, 0.9, 0.84).darkened(randf_range(0.0, 0.35))])
	return {"kind": "shed", "pos": at, "parts": parts, "color": Color.WHITE, "t": 0.0, "dur": 1.6}


## Leaves (or petals) shaken off somebody (drawn by falls.gd).
static func loose_leaves(at: Vector2, count: int, drop: float, color: Color) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([Vector2(randf_range(-9.0, 9.0), randf_range(-5.0, 5.0)), randf_range(10.0, 18.0) + drop, randf() * TAU, randf_range(0.7, 1.15),
				color.lightened(randf_range(0.0, 0.3)).darkened(randf_range(0.0, 0.25))])
	return {"kind": "shed", "pos": at, "parts": parts, "color": Color.WHITE, "t": 0.0, "dur": 1.5}


## A flower opening in a footprint, and closing again. ("low": drawn on the ground, under everyone.)
static func blossom(at: Vector2, rose: bool) -> Dictionary:
	return {"kind": "feat", "what": "blossom", "low": true, "pos": at, "turn": randf() * TAU, "size": randf_range(0.8, 1.2),
			"color": Color(0.9, 0.2, 0.28) if rose else [Color(0.96, 0.97, 0.9), Color(1.0, 0.86, 0.5), Color(0.75, 0.9, 1.0)][randi() % 3], "t": 0.0, "dur": 3.2}


## An Engine lets go: a tongue of fire after the shot, smoke rolling back off it.
static func belch(at: Vector2, dir: Vector2) -> Dictionary:
	var fire := []
	for i in 9:
		fire.append([dir * randf_range(4.0, 30.0) + Vector2(randf_range(-7.0, 7.0), randf_range(-34.0, -6.0)), randf_range(3.0, 7.0), randf_range(0.0, 0.12)])
	var smoke := []
	for i in 11:
		smoke.append([-dir * randf_range(-6.0, 26.0) + Vector2(randf_range(-14.0, 14.0), randf_range(-34.0, -8.0)), randf_range(5.0, 10.0), randf_range(0.05, 0.3)])
	return {"kind": "feat", "what": "belch", "pos": at, "fire": fire, "smoke": smoke, "t": 0.0, "dur": 1.5}


static func draw(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	if t < 0.0:
		return  # not yet
	var k: float = t / e.dur
	var out := 1.0 - (1.0 - k) * (1.0 - k)
	match e.what:
		"bits", "puddle", "ring", "ward", "shield":
			BitsFx.draw(c, e)
		"ruin", "rolling":
			RuinFx.draw(c, e)
		"shatter":
			sigil(c, e.pos + e.dir * 10.0 * out, e.dir, 9.5 + 7.0 * out, t * 9.0, (1.0 - k) * (1.0 - k))
			for i in 3:
				c.draw_circle(e.pos, 11.0 * (1.0 - k) * (1.0 - 0.28 * i), Color(ARCANE.lightened(0.4), 0.22 * (1.0 - k)))
			for p in e.parts:
				var at: Vector2 = e.pos + p[0] * out
				c.draw_line(at - p[0] * 0.12 * (1.0 - k), at, Color(FROST, 1.0 - k), p[1])
		"sabre":
			_draw_sabre(c, e, k)
		"talons":
			_draw_talons(c, e, t)
		"blossom":
			var open := smoothstep(0.0, 0.09, k) * (1.0 - smoothstep(0.7, 1.0, k))
			var r: float = 3.3 * e.size * open
			if r > 0.3:
				for i in 3:  # its own leaves first
					var a: float = e.turn + 0.5 + i * TAU / 3.0
					c.draw_line(e.pos, e.pos + Vector2(cos(a), sin(a) * FLAT) * r * 1.6, Color(0.3, 0.6, 0.2, 0.8 * open), 1.4)
				for i in 5:
					var a: float = e.turn + i * TAU / 5.0
					var out_ := Vector2(cos(a), sin(a) * 0.7)
					var side := out_.orthogonal() * 0.42
					c.draw_colored_polygon(PackedVector2Array([e.pos, e.pos + (out_ * 0.6 + side) * r, e.pos + out_ * r * 1.15, e.pos + (out_ * 0.6 - side) * r]), Color(e.color, 0.95 * open))
				c.draw_circle(e.pos, 0.9 * e.size * open, Color(1.0, 0.75, 0.2, open))
		"chips":
			for p in e.parts:
				var f := minf(t / 0.34, 1.0)
				var hop := clampf((t - 0.34) / 0.18, 0.0, 1.0)
				var up: float = p[1] * 4.0 * f * (1.0 - f) + p[1] * 0.8 * hop * (1.0 - hop)
				var here: Vector2 = e.pos + p[0] * (f + 0.25 * hop) * Vector2(1.0, 0.7) - Vector2(0.0, up)
				var way: Vector2 = Vector2.from_angle(p[3] + 14.0 * minf(t, 0.5)) * p[2]
				c.draw_colored_polygon(PackedVector2Array([here - way * 1.4, here + way.orthogonal() * 0.7, here + way * 1.4, here - way.orthogonal() * 0.7]), Color(p[4], 1.0 - smoothstep(0.7, 1.0, k)))
		"gust":
			for p in e.parts:
				var way := Vector2(cos(p[0]), sin(p[0]) * FLAT)
				c.draw_circle(e.pos + way * e.reach * out * p[1], p[2] * (0.7 + 0.9 * k), Color(DUST, 0.24 * (1.0 - k)))
			c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
			c.draw_arc(Vector2.ZERO, e.reach * out * 0.95, 0.0, TAU, 32, Color(1.0, 0.98, 0.9, 0.2 * (1.0 - k)), 2.0)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		"belch":
			for p in e.smoke:
				var f := clampf((t - p[2]) / 1.15, 0.0, 1.0)
				if f > 0.0 and f < 1.0:
					var s := 1.0 - (1.0 - f) * (1.0 - f)
					c.draw_circle(e.pos + p[0] * s + Vector2(-6.0 * f, -14.0 * f), p[1] * (0.6 + 1.2 * s), Color(SMOKE, 0.3 * (1.0 - f) * minf(f * 8.0, 1.0)))
			for p in e.fire:
				var f := clampf((t - p[2]) / 0.36, 0.0, 1.0)
				if f > 0.0 and f < 1.0:
					var heat := Color(1.0, 0.85, 0.45).lerp(Color(0.95, 0.2, 0.03), f)
					c.draw_circle(e.pos + p[0] * sqrt(f), p[1] * (1.0 - f) + 0.5, Color(heat, 0.85 * (1.0 - f)))


static func _draw_sabre(c: CanvasItem, e: Dictionary, k: float) -> void:
	var from := -1.7
	var to := 1.9
	var head := lerpf(from, to, 1.0 - pow(1.0 - minf(k / 0.42, 1.0), 2.0))
	var tail := lerpf(from, to, clampf((k - 0.12) / 0.88, 0.0, 1.0))
	var color: Color = BLOOD if e.deadly else STEEL
	var reach := 34.0 if e.deadly else 29.0
	var steps := 16
	var edge := PackedVector2Array()
	var back := PackedVector2Array()
	for i in steps + 1:
		var f := float(i) / steps
		var a: float = e.a + e.spin * lerpf(tail, head, f)
		var way := Vector2(cos(a), sin(a) * 0.72)
		edge.append(e.pos + way * reach)
		back.append(e.pos + way * (reach - (9.0 if e.deadly else 7.0) * sin(f * PI * 0.8 + 0.1) * (1.0 - 0.6 * k)))
	for i in steps:  # a crescent, thin at the tail, brightest where the blade is
		var f := float(i + 1) / steps
		var shade := Color(color, 0.5 * f * (1.0 - k))
		c.draw_primitive(PackedVector2Array([edge[i], edge[i + 1], back[i + 1], back[i]]), PackedColorArray([shade, shade, Color(color, 0.0), Color(color, 0.0)]), PackedVector2Array())
		c.draw_line(edge[i], edge[i + 1], Color(color.lightened(0.6), f * (1.0 - k)), 1.6 * f)


static func _draw_talons(c: CanvasItem, e: Dictionary, t: float) -> void:
	var dir: Vector2 = e.dir
	var side: Vector2 = dir.orthogonal() * e.spin
	var cut := clampf(t / 0.09, 0.0, 1.0)
	var left := 1.0 - clampf((t - 0.09) / (e.dur - 0.09), 0.0, 1.0)
	for i in 4:
		var x: float = (i - 1.5) * 6.5
		var a: Vector2 = e.pos + side * x * 1.25 - dir * 15.0 * e.size + Vector2(0.0, -7.0)
		var b: Vector2 = e.pos + side * x * 0.7 + dir * (15.0 + 3.0 * (i % 2)) * e.size + Vector2(0.0, 5.0)
		var bow: Vector2 = side * (5.0 + absf(x) * 0.2)
		var last := a
		for j in range(1, 11):
			var f := j / 10.0
			if f > cut + 0.001:
				break
			var now := a.lerp(b, f) + bow * sin(f * PI)
			var wide := sin(f * PI) * 1.6 * left + 0.3
			c.draw_line(last, now, Color(TALON, 0.3 * left), wide * 2.4)
			c.draw_line(last, now, Color(TALON.lightened(0.55), left), wide)
			last = now
