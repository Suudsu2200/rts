extends RefCounted
## How an Arcane Tempest looks: there's no body to it, only the wizards' own power gone to weather, with a pair of eyes burning
## somewhere inside. It hangs in the air, and its tail doesn't reach the ground. When it strikes
## they blaze up, and a small cloud gathers just over its head for it to come out of (storm_lash.gd: that's all in there). Killed, the eyes
## go out and it comes apart.
##
## The storm itself is grey. Whatever colour there is in it (some of the wind, and all of the light) is its owner's.
##
## The wind is worked out once and kept (_wind), so a row of these costs next to nothing.

const Disc = preload("res://disc.gd")
const STONES = preload("res://assets/units/boulder_roll.png")   # the ones it throws: 8 frames across, a row a facing
const CELL := 128.0
const NIGHT := Color(0.07, 0.07, 0.08)
const SLATE := Color(0.27, 0.27, 0.29)
const ASH := Color(0.6, 0.6, 0.62)
const PALE := Color(0.9, 0.9, 0.91)
const GRIT := Color(0.34, 0.31, 0.29)
const FLAT := 0.5                         # how round its rings look from up here
const TALL := 2.8                         # its height, for a radius of 1
const HIGHER := 12.0                      # px it hangs above where other flyers do: its tail comes down a long way
const EYES := 0.62                         # how far up its eyes are
const SHAPE := [[0.0, 0.03], [0.22, 0.24], [0.45, 0.7], [0.75, 1.25], [1.0, 1.5]]   # [how far up, how wide]
const BANDS := 25
const KINDS := 5
const LOOP := 2.0            # s, and LOOP_STEPS pictures to it
const LOOP_STEPS := 48
const STEPS := 8
## The stones it's carried up with it, going round its tail: [how high up, how far out, where it starts, how fast it goes round, how big]
const ROCKS := [[0.3, 2.3, 0.6, 2.6, 0.15], [0.42, 1.75, 2.7, 2.2, 0.19], [0.24, 2.7, 4.6, 2.9, 0.12]]
const DROPS := [0.3, 0.55, 0.42]   # how far through its death each one comes down

static var _puffs: GradientTexture2D
static var _winds := {}      # Vector2i(colour, step) -> [ArrayMesh, ArrayMesh]


## The light in one of `color`'s.
static func _glow(color: Color) -> Color:
	return Color(color, 1.0).lightened(0.22)


static func _r(i: int, salt := 0) -> float:
	return fposmod(sin(i * 12.9898 + salt * 78.233) * 43758.5453, 1.0)


static func _wide(f: float) -> float:
	for i in SHAPE.size() - 1:
		if f <= SHAPE[i + 1][0]:
			return lerpf(SHAPE[i][1], SHAPE[i + 1][1], smoothstep(SHAPE[i][0], SHAPE[i + 1][0], f))
	return SHAPE[-1][1]


## Which way it's leaning, f of the way up: it sways, and trails behind when it moves.
static func _bend(f: float, clock: float, drag: Vector2) -> Vector2:
	return Vector2(sin(clock * 1.7) * 0.12 - drag.x * 0.5, 0.0) * f


## A soft round of light (or dark), w across and h high from its middle.
static func _puff(c: CanvasItem, at: Vector2, w: float, h: float, color: Color) -> void:
	if _puffs == null:
		_puffs = GradientTexture2D.new()
		_puffs.width = 64
		_puffs.height = 64
		_puffs.fill = GradientTexture2D.FILL_RADIAL
		_puffs.fill_from = Vector2(0.5, 0.5)
		_puffs.fill_to = Vector2(1.0, 0.5)
		var g := Gradient.new()
		g.offsets = PackedFloat32Array([0.0, 0.45, 1.0])
		g.colors = PackedColorArray([Color.WHITE, Color(1.0, 1.0, 1.0, 0.62), Color(1.0, 1.0, 1.0, 0.0)])
		_puffs.gradient = g
	c.draw_texture_rect(_puffs, Rect2(at - Vector2(w, h), Vector2(w, h) * 2.0), false, color)


## The top of one, from where it is on the ground.
static func crown(u) -> Vector2:
	return Vector2(0.0, u.radius * float(u._tdef.sprite_scale) * (0.8 - TALL * 0.95) - u.FLY_LIFT - HIGHER)


## A unit of it. body: where it's drawn, from the unit.
static func draw_unit(u, body: Vector2) -> void:
	var drag: Vector2 = u._facing * Vector2(0.7, 0.35) if u._moved else Vector2.ZERO
	draw(u, body, u.radius * float(u._tdef.sprite_scale), u._facing, u.color, u._cast_clock + u._hover_phase, u.charge, u._hit_flash * 0.7, drag, u.FLY_LIFT + HIGHER)


## For a picture of one (UnitTypes.draw_body): at rest, or dying, `phase` of the way.
static func draw_still(c: CanvasItem, at: Vector2, r: float, facing: Vector2, color: Color, flash: float, anim: String, phase: float) -> void:
	if anim == "death":
		_draw_death(c, at, r, facing, color, phase)
		return
	draw(c, at, r, facing, color, Time.get_ticks_msec() * 0.001, 0.0, flash, facing * 0.5 if anim == "walk" else Vector2.ZERO)


## light: how worked up it is, 0 to 1. high: how far below it the ground is (0: there isn't any, in a portrait).
static func draw(c: CanvasItem, at: Vector2, r: float, facing: Vector2, color: Color, clock: float, light := 0.0, flash := 0.0, drag := Vector2.ZERO, high := 0.0) -> void:
	var foot := at + Vector2(0.0, r * 0.8)
	var on := color.a
	var girth := r
	var tall := r * TALL
	var fwd := Vector2(facing.x, facing.y * FLAT)
	var glow := _glow(color)
	var rage := light
	if high > 0.0:
		_ground(c, at + Vector2(0.0, high), r, clock, on, rage)
	var stands := Transform2D(Vector2(girth, 0.0), Vector2(-_bend(1.0, clock, drag).x * r, tall) / TALL, foot)
	var wind := _wind(color, clock)
	var lit := 1.0 + 1.5 * flash + 0.25 * light
	var blown := Color(lit, lit, lit, on)

	var back := []
	var front := []
	for i in ROCKS.size():
		var k: Array = ROCKS[i]
		var a: float = k[2] + clock * k[3]
		var p: Vector2 = foot + Vector2(cos(a), sin(a) * FLAT) * girth * k[1] * _wide(k[0]) + Vector2(0.0, -tall * k[0] + sin(clock * 2.3 + i * 2.0) * r * 0.07)
		(back if sin(a) < 0.0 else front).append([p, r * k[4], i, clock * (1.1 + 0.3 * i)])
	c.draw_mesh(wind[0], null, stands, blown)
	for k in back:
		_stone(c, k, on, 0.82, flash)
	_core(c, foot, girth, tall, clock, on, drag, flash, light, glow)
	var eyes := foot + Vector2(0.0, -tall * EYES) + _bend(EYES, clock, drag) * r + fwd * girth * Vector2(0.42, 0.5)
	_dark(c, eyes, r, facing, on)
	_eyes(c, eyes, r, facing, clock, on, rage, glow)
	c.draw_mesh(wind[1], null, stands, blown)
	_eyes(c, eyes, r, facing, clock, on * 0.75, rage, glow)            # and through the wind in front of them
	for k in front:
		_stone(c, k, on, 1.0, flash)


static func _lump() -> Array:
	return [PackedVector2Array(), PackedColorArray(), PackedInt32Array()]


static func _put(c: CanvasItem, m: Array) -> void:
	if not m[2].is_empty():
		RenderingServer.canvas_item_add_triangle_array(c.get_canvas_item(), m[2], m[0], m[1])


## From one cut across a strip to the next, each [middle, from there to its edge, colour]; its second edge is `low` as bright.
static func _quad(m: Array, a: Array, b: Array, low: float) -> void:
	var n: int = m[0].size()
	m[0].append_array(PackedVector2Array([a[0] - a[1], a[0] + a[1], b[0] - b[1], b[0] + b[1]]))
	m[1].append_array(PackedColorArray([a[2], Color(a[2], a[2].a * low), b[2], Color(b[2], b[2].a * low)]))
	m[2].append_array(PackedInt32Array([n, n + 1, n + 2, n + 1, n + 3, n + 2]))


## The wind goes round in a loop, and each step of the loop is only ever worked out once for each colour, for a storm of radius
## 1: after that it's a mesh, put where it's wanted. [what's round the back of it, what's in front]
static func _wind(color: Color, clock: float) -> Array:
	var step := posmod(floori(clock / LOOP * LOOP_STEPS), LOOP_STEPS)
	var key := Vector2i(Color(color, 1.0).to_rgba32(), step)
	if not _winds.has(key):
		var behind := _lump()
		var before := _lump()
		for i in BANDS:
			_band(behind, before, i, step / float(LOOP_STEPS), Color(color, 1.0))
		_winds[key] = [_mesh(behind), _mesh(before)]
	return _winds[key]


static func _mesh(m: Array) -> ArrayMesh:
	var a := []
	a.resize(Mesh.ARRAY_MAX)
	a[Mesh.ARRAY_VERTEX] = m[0]
	a[Mesh.ARRAY_COLOR] = m[1]
	a[Mesh.ARRAY_INDEX] = m[2]
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, a)
	return mesh


## A strip of wind: brightest at its head, nothing at its tail. The part of it that's round the back goes in `behind`. There
## are BANDS / KINDS of each kind, one behind another, which is what lets it loop: each comes to where the one ahead was.
static func _band(behind: Array, before: Array, i: int, step: float, team: Color) -> void:
	var up := fposmod((i + step * KINDS) / float(BANDS), 1.0)           # they climb as they go round
	var kind := i % KINDS
	var f := up * 0.96
	var shown := smoothstep(0.0, 0.08, up) * (1.0 - smoothstep(0.8, 1.0, up))
	if shown <= 0.01:
		return
	var hue: Color = [team, ASH, team.lightened(0.15), PALE, team][kind]
	var head := kind * 2.4 + up * (54.0 - 13.0 * up)
	var long := 2.0 + 1.5 * _r(kind)
	var thick := (0.06 + 0.13 * _r(kind, 1)) * (0.7 + 0.6 * up)
	var out := _wide(f) * (0.95 + 0.14 * _r(kind, 2))
	var was := []
	for q in STEPS + 1:
		var s := q / float(STEPS)                                     # 0 at the tail, 1 at the head
		var a := head - long * (1.0 - s)
		var g := f + 0.06 * (s - 0.5)
		var p := Vector2(cos(a), sin(a) * FLAT) * out * (1.0 + (0.34 * _r(kind, 4) - 0.06) * s * s) + Vector2(0.0, -TALL * g)
		var w := thick * sin(pow(s, 1.6) * PI * 0.93 + 0.07)
		var now := [p, Vector2(0.0, w), Color(hue.lerp(Color.WHITE, 0.3 * s * s), minf(1.15 * shown * s, 1.0) * (0.65 + 0.35 * sin(a)))]
		if q > 0:
			_quad(before if sin(a) >= 0.0 else behind, was, now, 0.2)
		was = now


static func _stone(c: CanvasItem, k: Array, on: float, light: float, flash := 0.0) -> void:
	var wide: float = k[1] * 2.0 * 3.2 / 1.9     # (the sheet's frame is 3.2 units across, and it's 1.9 of them)
	var cell := Rect2(floorf(fposmod(k[3], 1.0) * 8.0) * CELL, (k[2] * 3 + 1) % 16 * CELL, CELL, CELL)
	light += flash
	var spot := Rect2(k[0] - Vector2(wide, wide) * 0.5, Vector2(wide, wide))
	c.draw_texture_rect_region(STONES, spot, cell, Color(light, light, light, on))


## What it stands on: its shadow, light on the ground, and grit going round its foot.
static func _ground(c: CanvasItem, below: Vector2, r: float, clock: float, on: float, hard: float) -> void:
	for i in 12:  # it stirs up what's lying about
		var a := i * 2.4 + clock * (2.2 + 1.2 * _r(i))
		var out := r * (0.65 + 0.7 * _r(i, 1) + 0.2 * hard)
		var p := below + Vector2(cos(a), sin(a) * FLAT) * out - Vector2(0.0, r * 0.25 * _r(i, 2))
		Disc.dot(c, p, r * (0.025 + 0.035 * _r(i, 3)), Color(GRIT, 0.55 * on))


## The dark in the middle of it, so that there's something there, with light up the inside.
static func _core(c: CanvasItem, foot: Vector2, girth: float, tall: float, clock: float, on: float, drag: Vector2, flash: float, tight: float, glow: Color) -> void:
	var r := tall / TALL
	for i in 10:
		var f := i / 9.0 * 0.92
		var w := _wide(f) * girth * 1.05
		_puff(c, foot + Vector2(0.0, -tall * f) + _bend(f, clock, drag) * r, w, maxf(w * 0.6, r * 0.36), Color(NIGHT.lerp(SLATE, 0.6 * (1.0 - f)).lerp(Color.WHITE, flash), (0.6 - 0.3 * f) * on))
	for i in 6:
		var f := i / 5.0 * 0.55
		_puff(c, foot + Vector2(sin(clock * 5.0 - i * 0.9) * girth * 0.1, -tall * f) + _bend(f, clock, drag) * r, girth * (0.2 + 0.2 * f), r * 0.4, Color(glow, (0.3 + 0.25 * tight) * on))


## The storm's blackest round its eyes, so that they show.
static func _dark(c: CanvasItem, at: Vector2, r: float, facing: Vector2, on: float) -> void:
	var seen := smoothstep(-0.6, -0.1, facing.y) * on
	for i in 2:
		_puff(c, at, r * (1.0 - 0.15 * i), r * (0.62 - 0.1 * i), Color(NIGHT.darkened(0.45), 0.85 * seen))


## Two eyes, a long way in, with fire coming off them. From behind there's only the light of them.
static func _eyes(c: CanvasItem, at: Vector2, r: float, facing: Vector2, clock: float, on: float, rage: float, glow: Color) -> void:
	var seen := smoothstep(-0.6, -0.1, facing.y) * on
	_puff(c, at, r * (0.75 + 0.25 * rage), r * (0.5 + 0.2 * rage), Color(glow, lerpf(0.3, 0.08 + 0.25 * rage, seen) * on))
	if seen <= 0.01:
		return
	var apart := Vector2(-facing.y, facing.x * 0.22) * r * 0.45
	var slim := lerpf(0.85, 1.0, absf(facing.y))
	for s in [-1.0, 1.0]:
		var eye: Vector2 = at + apart * s
		var lit := seen * (smoothstep(0.1, 0.4, absf(facing.y)) if apart.y * s < 0.0 else 1.0)   # (side on, the far one's hidden)
		if lit <= 0.01:
			continue
		var way := signf(apart.x * s) if absf(apart.x) > r * 0.05 else signf(facing.x)
		var big := r * (0.33 + 0.08 * rage) * (1.0 + 0.05 * sin(clock * 17.0 + s))
		_puff(c, eye, big * 1.7, big * 1.1, Color(glow, 0.6 * lit))
		for i in 3:  # it's blown back off the corners
			var root := eye + Vector2(way * big * (0.35 + 0.3 * i) * slim, -big * (0.25 + 0.12 * i))
			var tip := root + Vector2(way * 0.55, -1.0) * big * (0.75 + 0.25 * sin(clock * 11.0 + i * 2.1 + s))
			c.draw_primitive(PackedVector2Array([root - Vector2(big * 0.2, 0.0), tip, root + Vector2(big * 0.2, 0.0)]), PackedColorArray([Color(PALE, 0.8 * lit), Color(glow, 0.0), Color(PALE, 0.8 * lit)]), PackedVector2Array())
		c.draw_primitive(PackedVector2Array([eye + Vector2(-way * big * slim, big * 0.36), eye + Vector2(-way * big * 0.1, -big * 0.3), eye + Vector2(way * big * 1.15 * slim, -big * 0.62), eye + Vector2(way * big * 0.3, big * 0.45)]),
				PackedColorArray([Color(1.0, 1.0, 1.0, lit), Color(1.0, 1.0, 1.0, lit), Color(PALE, lit), Color(1.0, 1.0, 1.0, lit)]), PackedVector2Array())


static func _bolt(c: CanvasItem, from: Vector2, to: Vector2, r: float, clock: float, on: float, salt: int, glow: Color) -> void:
	var beat := floori(clock * 16.0) % 211
	var side := (to - from).orthogonal().normalized()
	var pts := PackedVector2Array()
	for q in 7:
		var f := q / 6.0
		pts.append(from.lerp(to, f) + side * (_r(beat + q * 3, salt) - 0.5) * r * 0.75 * sin(f * PI))
	c.draw_polyline(pts, Color(glow, 0.4 * on), r * 0.13)
	c.draw_polyline(pts, Color(1.0, 1.0, 1.0, 0.9 * on), r * 0.045)


## It lets go: the eyes go out, the storm opens out and thins to nothing, and what stones there were come down.
static func _draw_death(c: CanvasItem, at: Vector2, r: float, facing: Vector2, color: Color, phase: float) -> void:
	var foot := at + Vector2(0.0, r * 0.8)
	var left := 1.0 - smoothstep(0.08, 0.6, phase)
	var clock := phase * 1.9 + 1.0
	var glow := _glow(color)
	if left > 0.0:
		var girth := r * (1.0 + 0.8 * smoothstep(0.0, 0.6, phase))
		var tall := r * TALL * (1.0 - 0.3 * smoothstep(0.1, 0.6, phase))
		var on := left * color.a
		var wind := _wind(color, clock * 1.3)
		var stands := Transform2D(Vector2(girth, 0.0), Vector2(0.0, tall / TALL), foot)
		c.draw_mesh(wind[0], null, stands, Color(1.0, 1.0, 1.0, on))
		_core(c, foot, girth, tall, clock, on * left, Vector2.ZERO, 0.0, left, glow)
		c.draw_mesh(wind[1], null, stands, Color(1.0, 1.0, 1.0, on))
		_eyes(c, foot + Vector2(0.0, -tall * EYES) + Vector2(facing.x, facing.y * FLAT) * r * 0.42, r, facing, clock, color.a * (1.0 - smoothstep(0.12, 0.3, phase)), 1.0 - smoothstep(0.0, 0.2, phase), glow)
		_bolt(c, foot, foot + Vector2(-0.7 * girth, -tall * 0.9), r, clock, on, 1, glow)
		_bolt(c, foot, foot + Vector2(0.8 * girth, -tall * 0.8), r, clock, on, 9, glow)
	var down := []
	for i in DROPS.size():
		var k: Array = ROCKS[i]
		var lands: float = DROPS[i]
		var go := lands - 0.24                                        # it's still going round until then
		var a: float = k[2] + minf(phase, go + 0.12) * 5.0
		var f := clampf((phase - go) / 0.24, 0.0, 1.0)
		var after := clampf((phase - lands) / 0.14, 0.0, 1.0)
		var out: float = r * (k[1] * _wide(k[0]) + 0.4 * f + 0.18 * after)
		var high: float = r * TALL * k[0] * (1.0 - f * f) + r * 0.22 * sin(after * PI)
		var floor_at := foot + Vector2(cos(a), sin(a) * FLAT) * out
		down.append([floor_at - Vector2(0.0, high + r * k[4] * 0.5), r * k[4], i, 0.1 * i + minf(phase, lands + 0.1) * 1.4, a, f, floor_at])
	down.sort_custom(func(x, y): return x[6].y < y[6].y)
	for k in down:
		_puff(c, k[6], k[1] * 1.5, k[1] * 0.7, Color(0.0, 0.0, 0.0, 0.6 * k[5] * color.a))
		_stone(c, k, color.a, 1.0 - 0.22 * k[5])
