extends RefCounted
## How the Rite looks (the Infernal Pact: three Hellpriests give their lives, and a Baloth comes). The rules are in
## main.gd (start_rite, _run_rites, _complete_rite); nothing here changes them.
##
##   Gathering     the ring they're to stand in smoulders on the ground, with a mark for each of them.
##   Channelling   the seal burns itself in, a stroke at a time. Fire comes up round it, their souls are drawn out of them
##                 into the middle, and the ground there falls in. Towards the end something down there opens its eyes.
##   The Baloth    three souls go in, the pit throws up fire and rock, and it hauls itself out (unit_feel.gd rises):
##                 only how it's drawn, it's there and will obey from the first moment. The pit closes after it.
##
## *_ground is drawn on main.gd's bloom_layer, under everyone; *_over on its overlay.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")
const Disc = preload("res://disc.gd")
const FIRE := Color(1.0, 0.4, 0.08)
const HOT := Color(1.0, 0.85, 0.5)
const BLOOD := Color(0.75, 0.05, 0.04)
const PURPLE := Color(0.75, 0.2, 1.0)
const PALE := Color(0.95, 0.75, 1.0)
const DARK := Color(0.03, 0.0, 0.05)
const FLAT := Vector2(1.0, 0.8)
const DOWN := Vector2(0.0, 12.0)   # from where they are to the ground under their feet
const RING := 48.0
const PIT := 24.0
const QUIET := 0.5                 # how strongly the circle's drawn: there's a battle to see over it
const ARRIVES := 3.2               # s the arrival takes to die away


static func _r(i: int, salt := 0) -> float:
	return fposmod(sin(i * 12.9898 + salt * 78.233) * 43758.5453, 1.0)


static func _quad(c: CanvasItem, a: Vector2, b: Vector2, d: Vector2, e: Vector2, color: Color) -> void:
	c.draw_primitive(PackedVector2Array([a, b, d, e]), PackedColorArray([color, color, color, color]), PackedVector2Array())


static func _glow(c: CanvasItem, at: Vector2, r: float, color: Color, on: float) -> void:
	for i in 6:
		Disc.dot(c, at, r * (1.0 - i / 6.5), Color(color, on * 0.09))


## A lick of flame standing at `at`.
static func _lick(c: CanvasItem, at: Vector2, tall: float, wide: float, sway: float, on: float, cool := false) -> void:
	if tall < 4.0 or wide < 1.0:
		return
	for i in 3:
		var h: float = tall * [1.0, 0.72, 0.42][i]
		var w: float = wide * [1.0, 0.66, 0.36][i]
		var right := PackedVector2Array()
		var left := PackedVector2Array()
		for q in 6:  # round at the foot, hollowing in to a tip that leans over
			var f := q / 5.0
			var mid := at + Vector2(sway * f * f + sin(f * 5.0 + sway) * w * 0.22 * f, w * 0.4 - h * f)
			var out: float = w * [0.45, 1.0, 0.92, 0.6, 0.28, 0.0][q]
			right.append(mid + Vector2(out, 0.0))
			if q < 5:
				left.append(mid - Vector2(out, 0.0))
		left.reverse()
		right.append_array(left)
		c.draw_colored_polygon(right, Color([PURPLE if cool else BLOOD, PALE.lerp(PURPLE, 0.4) if cool else FIRE, Color.WHITE if cool else HOT][i], [0.5, 0.75, 0.95][i] * on))


static func _stroke(c: CanvasItem, a: Vector2, b: Vector2, f: float, color: Color, on: float) -> void:
	if f <= 0.0:
		return
	var to := a.lerp(b, minf(f, 1.0))
	c.draw_line(a, to, Color(color, 0.3 * on), 6.0)
	c.draw_line(a, to, Color(HOT, 0.95 * on), 1.7)
	if f < 1.0:  # where it's burning in
		Disc.dot(c, to, 5.0, Color(FIRE, 0.5 * on))
		Disc.dot(c, to, 2.4, Color(1.0, 1.0, 0.9, on))


static func _point(i: int, r: float) -> Vector2:
	return Vector2.from_angle(-PI / 2.0 + i * TAU / 5.0) * r


## The seal: `made` (0..1) of it burnt in.
static func _seal(c: CanvasItem, r: float, made: float, clock: float, on: float) -> void:
	var beat := 0.8 + 0.2 * sin(clock * 5.0)
	var round_ := clampf(made * 2.0, 0.0, 1.0) * TAU
	if round_ > 0.05:
		c.draw_arc(Vector2.ZERO, r, -PI / 2.0, -PI / 2.0 + round_, 56, Color(FIRE, 0.35 * on), 7.0)
		c.draw_arc(Vector2.ZERO, r, -PI / 2.0, -PI / 2.0 + round_, 56, Color(HOT, 0.95 * on * beat), 2.0)
		c.draw_arc(Vector2.ZERO, r * 0.84, -PI / 2.0, -PI / 2.0 - round_, 48, Color(PURPLE, 0.8 * on * beat), 1.4)
	for i in 5:
		_stroke(c, _point(i * 2, r * 0.84), _point(i * 2 + 2, r * 0.84), (made - 0.35) / 0.6 * 5.0 - i, FIRE, on * beat)
	for i in 15:  # and the words round the edge, creeping along it
		if made * 15.0 < i:
			break
		var way := Vector2.from_angle(clock * 0.25 + i * TAU / 15.0)
		var side := way.orthogonal()
		var mid := way * r * 0.92
		var h := r * 0.05
		c.draw_line(mid - way * h + side * h * (_r(i) - 0.5), mid + way * h, Color(PALE, 0.9 * on), 1.3)
		c.draw_line(mid + side * h * (_r(i, 1) * 2.0 - 1.0), mid + way * h * (_r(i, 2) - 0.5), Color(PALE, 0.9 * on), 1.2)


## Splits in the ground with fire down them, from `from` px out to about `to`.
static func _cracks(c: CanvasItem, from: float, to: float, count: int, on: float, beat: float) -> void:
	if to <= from + 1.0 or on <= 0.01:
		return
	for i in count:
		var a := i * TAU / count + _r(i, 4) * 0.5
		var far := lerpf(from, to, 0.55 + 0.45 * _r(i, 5))
		var pts := PackedVector2Array()
		for q in 8:
			pts.append(Vector2.from_angle(a + (_r(i, q + 6) - 0.5) * 0.17 * minf(q, 1.0)) * lerpf(from, far, q / 7.0))
		for q in 7:  # wide by the pit, a hair at the end
			var w := 1.0 - q / 7.0
			c.draw_line(pts[q], pts[q + 1], Color(DARK, 0.75 * on), 6.0 * w + 1.5)
			c.draw_line(pts[q], pts[q + 1], Color(FIRE, 0.9 * on * beat), 3.2 * w + 0.6)
			c.draw_line(pts[q], pts[q + 1], Color(HOT, 0.8 * on * beat), 1.2 * w + 0.2)


## The hole, r px across the middle.
static func _pit(c: CanvasItem, r: float, clock: float, on: float) -> void:
	if r < 1.5:
		return
	for i in 14:  # its lip, broken
		var way := Vector2.from_angle(i * TAU / 14.0 + 0.3 * _r(i))
		Disc.dot(c, way * r * (0.98 + 0.1 * _r(i, 1)), r * (0.2 + 0.1 * _r(i, 2)), Color(0.13, 0.07, 0.07, on))
	Disc.dot(c, Vector2.ZERO, r * 1.05, Color(BLOOD, on))
	Disc.dot(c, Vector2.ZERO, r * 0.98, Color(FIRE, on * (0.85 + 0.15 * sin(clock * 7.0))))
	for i in 5:  # and down
		Disc.dot(c, Vector2(0.0, r * 0.03 * i), r * (0.9 - 0.08 * i), Color(DARK.lerp(BLOOD, 0.28 - 0.07 * i), on * 0.75))
	for i in 9:  # embers coming up out of the dark
		var ph := fposmod(clock * (0.5 + 0.4 * _r(i, 3)) + _r(i), 1.0)
		Disc.dot(c, Vector2.from_angle(_r(i, 1) * TAU + ph) * r * 0.7 * ph, 0.7 + 1.1 * ph, Color(HOT.lerp(FIRE, ph), on * sin(ph * PI)))


# --- The circle -----------------------------------------------------------------------

static func circle_ground(c: CanvasItem, r: Dictionary, clock: float) -> void:
	var at: Vector2 = r.center + DOWN
	if r.t <= 0.0:
		var on := 0.55 + 0.2 * sin(clock * 3.0)
		c.draw_set_transform(at, 0.0, FLAT)
		Disc.dot(c, Vector2.ZERO, RING, Color(DARK, 0.2))
		for i in 12:
			c.draw_arc(Vector2.ZERO, RING, i * TAU / 12.0 + clock * 0.2, i * TAU / 12.0 + clock * 0.2 + 0.34, 5, Color(FIRE, on), 1.8)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		for u in r.members:
			if is_instance_valid(u):
				c.draw_set_transform(u.rite_spot + DOWN, 0.0, FLAT)
				c.draw_arc(Vector2.ZERO, 11.0, 0.0, TAU, 20, Color(PURPLE, on), 1.6)
				Disc.dot(c, Vector2.ZERO, 7.0, Color(PURPLE, 0.25 if not u.in_rite_place() else 0.7))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var k: float = clampf(r.t / UnitTypes.RITE_TIME, 0.0, 1.0)
	var beat := 0.8 + 0.2 * sin(r.t * lerpf(4.0, 14.0, k))
	c.draw_set_transform(at, 0.0, FLAT)
	for i in 4:
		Disc.dot(c, Vector2.ZERO, RING * (1.12 - 0.14 * i), Color(DARK, 0.13 * minf(k * 4.0, 1.0)))
	_glow(c, Vector2.ZERO, RING * (0.8 + 0.3 * k), BLOOD, k * beat * QUIET)
	_cracks(c, RING, RING + 30.0 * smoothstep(0.35, 1.0, k), 9, smoothstep(0.35, 0.6, k) * QUIET, beat)
	_seal(c, RING, minf(k / 0.45, 1.0), r.t, QUIET)
	var deep := PIT * smoothstep(0.4, 0.97, k)
	_cracks(c, deep * 0.8, deep * 1.5, 9, QUIET, beat)
	_pit(c, deep, r.t, 0.75)
	var woken := smoothstep(0.72, 0.85, k)
	if woken > 0.0 and fposmod(r.t, 1.1) > 0.09:  # it's looking up
		for s in [-1.0, 1.0]:
			var eye := Vector2(s * 9.0, 2.0)
			var lid := 3.0 * woken
			Disc.dot(c, eye, 7.0 * woken, Color(PURPLE, 0.35))
			_quad(c, eye + Vector2(-6.0 * s, -2.5), eye + Vector2(0.0, -lid), eye + Vector2(6.0 * s, 0.0), eye + Vector2(0.0, lid), Color(PALE, woken))
			Disc.dot(c, eye, 1.5 * woken, Color(1.0, 1.0, 1.0, woken))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for u in r.members:  # what each of them is standing in
		if is_instance_valid(u):
			c.draw_set_transform(u.position + DOWN, 0.0, FLAT)
			Disc.dot(c, Vector2.ZERO, 12.0, Color(PURPLE, 0.16 * beat))
			c.draw_arc(Vector2.ZERO, 12.0, 0.0, TAU, 24, Color(PALE, 0.42 * minf(k * 5.0, 1.0)), 1.3)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func circle_over(c: CanvasItem, r: Dictionary) -> void:
	if r.t <= 0.0:
		return
	var k: float = clampf(r.t / UnitTypes.RITE_TIME, 0.0, 1.0)
	var at: Vector2 = r.center + DOWN
	for i in 20:  # fire round the edge; low in front, so as not to hide them
		var a := i * TAU / 20.0
		var lit := smoothstep(i / 40.0, i / 40.0 + 0.12, k)
		var flick := 0.65 + 0.35 * sin(r.t * (9.0 + 4.0 * _r(i)) + i * 2.0)
		var tall := (7.0 + 11.0 * k) * flick * lit * (0.55 if sin(a) > 0.2 else 1.0)
		_lick(c, at + Vector2.from_angle(a) * FLAT * RING, tall, 2.8 + 1.0 * k, 3.0 * sin(r.t * 3.0 + i), 0.55, i % 4 == 0)
	var heart: Vector2 = at - Vector2(0.0, 6.0 + 16.0 * k)
	for u in r.members:  # what's being drawn out of them
		if not is_instance_valid(u) or u.dead:
			continue
		var from: Vector2 = u.position - Vector2(0.0, 8.0)
		var side := (heart - from).normalized().orthogonal()
		for s in 2:
			var pts := PackedVector2Array()
			for q in 13:
				var f := q / 12.0
				pts.append(from.lerp(heart, f) + side * sin(f * 7.0 - r.t * 11.0 + s * 2.1) * 5.0 * sin(f * PI) - Vector2(0.0, 12.0 * sin(f * PI)))
			c.draw_polyline(pts, Color(PURPLE, 0.16 + 0.12 * k), 2.8)
			c.draw_polyline(pts, Color(PALE, 0.28 + 0.24 * k), 0.9)
		var ph := fposmod(r.t * 1.4 + u.position.x, 1.0)
		var soul := from.lerp(heart, ph) - Vector2(0.0, 12.0 * sin(ph * PI))
		_glow(c, soul, 8.0, PALE, sin(ph * PI) * 1.4)
		Disc.dot(c, soul, 2.4, Color(1.0, 1.0, 1.0, sin(ph * PI)))
	var swell := (4.0 + 6.0 * k * k) * (1.0 + 0.12 * sin(r.t * lerpf(6.0, 20.0, k)))
	_glow(c, heart, swell * 2.2, PURPLE, 0.6)
	Disc.dot(c, heart, swell, Color(0.12, 0.0, 0.16, 0.92))
	for i in 7:  # a black sun, with fire coming off it
		var a: float = r.t * 2.4 + i * TAU / 7.0
		var way := Vector2.from_angle(a)
		var wing := way.orthogonal() * swell * 0.24
		_quad(c, heart + way * swell * 0.85 + wing, heart + (way + way.orthogonal() * -0.45) * swell * (1.45 + 0.25 * sin(r.t * 9.0 + i)), heart + way * swell * 0.85 - wing, heart + way * swell * 0.7, Color(FIRE if i % 2 == 0 else PURPLE, 0.6))
	c.draw_arc(heart, swell, 0.0, TAU, 28, Color(PALE, 0.6), 1.2)
	for i in 9:  # everything loose goes up
		var ph := fposmod(r.t * (0.35 + 0.4 * _r(i)) + _r(i, 1), 1.0)
		var p := at + Vector2.from_angle(_r(i, 2) * TAU + ph * 1.2) * FLAT * RING * (1.0 - 0.6 * ph) - Vector2(0.0, 60.0 * ph * (0.3 + 0.7 * k))
		Disc.dot(c, p, 1.5 * (1.0 - ph) + 0.4, Color(HOT if i % 3 else PALE, k * sin(ph * PI)))


# --- The Baloth ------------------------------------------------------------------------

static func arrival(center: Vector2, souls: Array) -> Dictionary:
	return {"kind": "summon", "pos": center + DOWN, "souls": souls, "color": PURPLE, "t": 0.0, "dur": ARRIVES}


static func arrives(game, center: Vector2) -> void:
	var at := center + DOWN
	var fx: Array = game._effects
	fx.append(BitsFx.burst("flame", at, Vector2.UP, 1.0, 26, 260.0, 6.0, 0.8, HOT, BLOOD, 120.0, 16.0))
	fx.append(BitsFx.burst("flame", at, Vector2.UP, 1.3, 12, 180.0, 5.0, 0.9, PALE, PURPLE, 60.0, 18.0))
	fx.append(BitsFx.burst("dot", at, Vector2.UP, 1.1, 22, 330.0, 3.2, 1.0, Color(0.3, 0.2, 0.17), Color(0.12, 0.08, 0.08), 620.0, 20.0))
	fx.append(BitsFx.burst("smoke", at, Vector2.ZERO, 0.0, 14, 95.0, 10.0, 1.6, Color(0.12, 0.06, 0.1, 0.6), Color(0.05, 0.02, 0.05, 0.0), -25.0, 24.0))
	fx.append(FeatsFx.gust(at, 120.0, 22))
	game._shake_at(center, 1.0)


## It was broken off: what they'd raised falls in on itself.
static func gutters(game, center: Vector2) -> void:
	game._effects.append(BitsFx.burst("smoke", center + DOWN, Vector2.ZERO, 0.0, 14, 60.0, 9.0, 1.3, Color(0.2, 0.1, 0.24, 0.55), Color(0.08, 0.04, 0.1, 0.0), -30.0, 34.0))
	game._effects.append(BitsFx.burst("dot", center, Vector2.ZERO, 0.0, 18, 110.0, 1.6, 0.7, PALE, PURPLE, 160.0, 10.0))


static func arrival_ground(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	var on := 1.0 - smoothstep(1.9, e.dur, t)
	var beat := 0.8 + 0.2 * sin(t * 6.0)
	c.draw_set_transform(e.pos, 0.0, FLAT)
	for i in 4:
		Disc.dot(c, Vector2.ZERO, 85.0 * (1.0 - 0.2 * i) * smoothstep(0.0, 0.15, t), Color(DARK, 0.12 * on))
	_seal(c, RING * (1.0 + 0.25 * smoothstep(0.0, 0.3, t)), 1.0, t, QUIET * (1.0 - smoothstep(0.1, 0.9, t)))
	_cracks(c, 20.0, 20.0 + 65.0 * smoothstep(0.0, 0.18, t), 12, on * 0.65, beat * (1.0 - 0.75 * smoothstep(0.6, 2.6, t)))
	var wide := PIT * (1.0 + 0.4 * smoothstep(0.0, 0.18, t)) * (1.0 - smoothstep(0.9, 1.9, t))
	_pit(c, wide, t, 1.0)
	for i in 2:
		var k := clampf((t - i * 0.14) / 0.65, 0.0, 1.0)
		if k > 0.0 and k < 1.0:
			c.draw_arc(Vector2.ZERO, 25.0 + (100.0 - 28.0 * i) * sqrt(k), 0.0, TAU, 60, Color([HOT, PURPLE][i], 0.6 * (1.0 - k) * (1.0 - k)), 5.0 * (1.0 - k) + 0.6)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func arrival_over(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	for s in e.souls:  # the three of them, going in
		var k := t / 0.3
		if k < 1.0:
			var from: Vector2 = s
			var head: Vector2 = from.lerp(e.pos, k * k) - Vector2(0.0, 40.0 * sin(k * PI))
			var tail: Vector2 = from.lerp(e.pos, k * k * 0.4)
			var side := (head - tail).orthogonal().normalized() * 5.0 * (1.0 - k * 0.5)
			_quad(c, head, head.lerp(tail, 0.25) + side, tail, head.lerp(tail, 0.25) - side, Color(PURPLE, 0.6))
			_quad(c, head, head.lerp(tail, 0.25) + side * 0.4, tail, head.lerp(tail, 0.25) - side * 0.4, Color(PALE, 0.95))
			_glow(c, head, 13.0, PALE, 1.2)
	var up := t / 0.75
	if up < 1.0:  # what comes up ahead of it
		var on := 1.0 - up * up
		var tall := 230.0 * smoothstep(0.0, 0.25, up)
		for i in 12:  # many thin ones over each other: no edges to it
			var f := i / 11.0
			var w := lerpf(32.0, 3.0, f) * (1.0 - 0.7 * up)
			var core := PURPLE.lerp(FIRE, minf(f * 1.6, 1.0)).lerp(HOT, maxf(f * 2.0 - 1.0, 0.0))
			var strong := Color(core, 0.11 * on)
			var none := Color(core, 0.0)
			var last := e.pos as Vector2
			var last_w := w
			for q in 6:  # and it writhes
				var g := (q + 1) / 6.0
				var next: Vector2 = e.pos + Vector2(sin(g * 7.0 - t * 16.0 + f * 1.5) * 9.0 * g, -tall * g)
				var next_w := w * (1.0 - 0.75 * g)
				var low := strong.lerp(none, q / 6.0)
				var high := strong.lerp(none, g)
				c.draw_primitive(PackedVector2Array([last - Vector2(last_w, 0.0), last + Vector2(last_w, 0.0), next + Vector2(next_w, 0.0), next - Vector2(next_w, 0.0)]), PackedColorArray([low, low, high, high]), PackedVector2Array())
				last = next
				last_w = next_w
	var burn := (1.0 - smoothstep(0.9, 1.8, t)) * smoothstep(0.0, 0.1, t)
	if burn > 0.0:
		for i in 18:  # and round the lip after it
			var a := i * TAU / 18.0
			var flick := 0.65 + 0.35 * sin(t * (11.0 + 5.0 * _r(i)) + i * 2.0)
			_lick(c, e.pos + Vector2.from_angle(a) * FLAT * (PIT * 1.35), (27.0 if sin(a) < 0.2 else 13.0) * flick * burn, 4.0 * burn, 4.0 * sin(t * 4.0 + i), 0.65 * burn, i % 3 == 0)
