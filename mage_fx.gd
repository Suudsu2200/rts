extends RefCounted
## How the Mage's spells look. The rules are in main.gd (_starfall_lands, blink); nothing here changes them.
##
##   Starfall             the ground inside the circle opens onto a night sky, under everyone's feet, with a sigil round
##                        its edge and a bright hand going round that to count down to each wave. The stars come down
##                        out of the real sky into it; the last wave's are the biggest.
##   Dimensional Blink    a whirlpool of the same night opens under everyone who's going, and another where they'll land.
##                        They go up in threads of light, a streak crosses over, and they come down the other end.
##
## *_ground is drawn on main.gd's bloom_layer, under everyone; *_over on its overlay.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")
const Disc = preload("res://disc.gd")
const NIGHT := Color(0.06, 0.03, 0.19)
const VIOLET := Color(0.62, 0.42, 1.0)
const LILAC := Color(0.84, 0.74, 1.0)
const WHITE := Color(1.0, 0.97, 1.0)
const GOLD := Color(1.0, 0.87, 0.58)
const FLAT := Vector2(1.0, 0.8)     # the ground, seen from up here
const SKY := Vector2(-110.0, -390.0) # where a star comes from, from where it lands
const FALL := 0.42                  # s a star's in sight before it lands
const QUIET := 0.6                  # how strongly Starfall's drawn: there's a battle to see over it


static func _r(i: int, salt := 0) -> float:
	return fposmod(sin(i * 12.9898 + salt * 78.233) * 43758.5453, 1.0)


## Light with a soft edge.
static func _glow(c: CanvasItem, at: Vector2, r: float, color: Color, on: float) -> void:
	for i in 7:
		Disc.dot(c, at, r * (1.0 - i / 7.0), Color(color.lerp(WHITE, i / 7.0), on * (0.05 + 0.035 * i)))


## A long diamond of light, thickest near its head.
static func _streak(c: CanvasItem, head: Vector2, tail: Vector2, wide: float, color: Color) -> void:
	var way := head - tail
	if way.length() < 3.0 or wide < 0.15:
		return
	var side := way.normalized().orthogonal() * wide
	var neck := head.lerp(tail, minf(wide * 1.6 / way.length(), 0.45))
	c.draw_colored_polygon(PackedVector2Array([head, neck + side, tail, neck - side]), color)


## Light standing on the ground at `at`.
static func _pillar(c: CanvasItem, at: Vector2, wide: float, tall: float, on: float) -> void:
	if wide < 0.3 or on <= 0.01:
		return
	for i in 3:
		var w: float = wide * [1.0, 0.55, 0.22][i]
		c.draw_colored_polygon(PackedVector2Array([at + Vector2(-w, 0.0), at + Vector2(0.0, -tall), at + Vector2(w, 0.0), at + Vector2(0.0, w * 0.6)]), Color([VIOLET, LILAC, WHITE][i], [0.28, 0.45, 0.95][i] * on))


## The Mages' seal, r px across the middle, in whatever transform is set: rings, runes riding between them, and an
## eight-pointed star that turns the other way.
static func _seal(c: CanvasItem, r: float, turn: float, on: float) -> void:
	if r < 4.0 or on <= 0.01:
		return
	c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 56, Color(VIOLET, 0.35 * on), 6.0)
	c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 56, Color(LILAC, 0.95 * on), 1.8)
	c.draw_arc(Vector2.ZERO, r * 0.8, 0.0, TAU, 48, Color(LILAC, 0.6 * on), 1.1)
	for i in 12:  # runes: a stem, with something different on each
		var a := turn + i * TAU / 12.0
		var out := Vector2.from_angle(a)
		var side := out.orthogonal()
		var mid := out * r * 0.9
		var h := r * 0.055
		var ink := Color(WHITE, 0.85 * on)
		c.draw_line(mid - out * h, mid + out * h, ink, 1.3)
		match i % 4:
			0: c.draw_line(mid - side * h, mid + out * h, ink, 1.2)
			1: c.draw_line(mid - side * h, mid + side * h, ink, 1.2)
			2: c.draw_line(mid + side * h, mid - out * h, ink, 1.2)
			3: Disc.dot(c, mid + side * h, 1.4, ink)
	for q in 2:  # two squares make the star
		var pts := PackedVector2Array()
		for i in 5:
			pts.append(Vector2.from_angle(-turn * 0.7 + q * PI / 4.0 + i * PI / 2.0) * r * 0.8)
		c.draw_polyline(pts, Color(VIOLET.lerp(LILAC, 0.4), 0.6 * on), 1.3)
	for i in 8:
		Disc.dot(c, Vector2.from_angle(-turn * 0.7 + i * PI / 4.0) * r * 0.8, 2.3, Color(GOLD, 0.9 * on))


## A hole in the ground with the night in it, r px across the middle.
static func _night(c: CanvasItem, r: float, clock: float, on: float, count: int) -> void:
	for i in 4:
		Disc.dot(c, Vector2.ZERO, r * (1.0 - 0.13 * i), Color(NIGHT, 0.27 * on))
	for i in 3:  # clouds of far-off light
		Disc.dot(c, Vector2.from_angle(clock * 0.2 + i * 2.1) * r * 0.42, r * (0.42 - 0.07 * i), Color([VIOLET, Color(0.35, 0.3, 1.0), Color(0.85, 0.35, 0.9)][i], 0.1 * on))
	var last := Vector2.ZERO
	for i in count:
		var at := Vector2.from_angle(_r(i) * TAU + clock * 0.13) * sqrt(_r(i, 1)) * r * 0.76
		var twinkle := 0.45 + 0.55 * sin(clock * (2.0 + 3.0 * _r(i, 2)) + i)
		if i % 6 == 0:
			BitsFx.star(c, at, (3.2 + 1.8 * twinkle) * minf(r / 60.0, 1.0), 0.0, Color(GOLD.lerp(WHITE, 0.4), on * (0.5 + 0.5 * twinkle)))
			if i > 0:  # constellations
				c.draw_line(last, at, Color(LILAC, 0.25 * on), 0.8)
			last = at
		else:
			Disc.dot(c, at, 0.7 + 0.8 * _r(i, 3), Color(WHITE, on * (0.3 + 0.7 * maxf(twinkle, 0.0))))


# --- Starfall -----------------------------------------------------------------------

static func starfall_ground(c: CanvasItem, e: Dictionary) -> void:
	var last: float = e.delay + (e.waves - 1) * e.wave_gap
	var w: float = clampf(e.t / e.delay, 0.0, 1.0)
	var open := 1.0 - pow(1.0 - minf(w * 1.6, 1.0), 3.0)
	var on: float = open * (1.0 - smoothstep(last + 0.2, e.dur, e.t))
	var r: float = e.radius
	c.draw_set_transform(e.pos, 0.0, FLAT)
	_night(c, r * open, e.t + e.pos.x, on * 0.65, 18)
	_seal(c, r * open, e.t * 0.6, on * QUIET * (0.55 + 0.45 * w))
	var next := 1.0 if e.t >= last else (w if e.t < e.delay else fposmod((e.t - e.delay) / e.wave_gap, 1.0))
	if e.t < last:  # how long until the next wave
		c.draw_arc(Vector2.ZERO, r * 1.06, -PI / 2.0, -PI / 2.0 + TAU * next, 48, Color(GOLD, 0.6 * on), 1.8)
		BitsFx.star(c, Vector2.from_angle(-PI / 2.0 + TAU * next) * r * 1.06, 4.5, 0.0, Color(WHITE, 0.75 * on))
	for i in e.stars.size():  # what each one did to the ground
		var st: Array = e.stars[i]
		var age: float = e.t - e.delay - st[2] * e.wave_gap
		if age < 0.0:
			continue
		var hot := exp(-age * 2.6)
		var at: Vector2 = st[0] / FLAT
		Disc.dot(c, at, 7.5, Color(0.02, 0.0, 0.07, 0.4 * on))
		Disc.dot(c, at, 5.5 + 3.5 * hot, Color(VIOLET, 0.4 * hot * on))
		for q in 5:
			var a := q * TAU / 5.0 + _r(i, q) * 0.9
			var elbow := at + Vector2.from_angle(a) * 6.0
			var tip := elbow + Vector2.from_angle(a + _r(i, q + 7) - 0.5) * (5.0 + 6.0 * _r(i, q + 3))
			var glow := Color(LILAC, (0.18 + 0.45 * hot) * on)
			c.draw_line(at, elbow, glow, 1.8)
			c.draw_line(elbow, tip, glow, 1.0)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func starfall_over(c: CanvasItem, e: Dictionary) -> void:
	if e.t < 0.55 and e.has("from"):  # it goes up from his staff first
		var k: float = e.t / 0.55
		var foot: Vector2 = e.from + Vector2(0.0, -14.0)
		for i in 3:
			_streak(c, foot + Vector2(0.0, -420.0 * sqrt(k)), foot + Vector2(0.0, -420.0 * k * k), [5.0, 3.0, 1.2][i] * (1.0 - k), Color([VIOLET, LILAC, WHITE][i], [0.28, 0.45, 0.7][i] * (1.0 - k)))
		BitsFx.star(c, foot, 15.0 * (1.0 - k), k * 1.5, Color(WHITE, 0.6 * (1.0 - k)))
	for i in e.stars.size():
		var st: Array = e.stars[i]
		var big := 1.3 if st[2] == e.waves - 1 else 1.0
		var land: Vector2 = e.pos + st[0]
		var age: float = e.t - e.delay - st[2] * e.wave_gap
		if age < 0.0:
			var f: float = 1.0 + age / (FALL + st[1] * 0.5)
			if f <= 0.0:
				continue
			f *= f
			var at := land + SKY * (1.0 - f)
			var up := SKY.normalized()
			var wide := (3.6 + 2.2 * f) * big
			var long := (55.0 + 50.0 * f) * big
			_glow(c, at, wide * 3.2, VIOLET, 0.45)
			for q in 3:
				_streak(c, at - up * wide, at + up * long * [1.0, 0.72, 0.42][q], wide * [1.0, 0.62, 0.3][q], Color([VIOLET, LILAC, WHITE][q], [0.32, 0.5, 0.8][q]))
			for q in 6:  # it comes to bits as it falls
				var back := (q + _r(i, q)) / 6.0
				Disc.dot(c, at + up * long * back * 1.2 + up.orthogonal() * (_r(i, q + 9) - 0.5) * 16.0 * back, 1.5 * (1.0 - back) + 0.3, Color(GOLD, 0.65 * (1.0 - back)))
			for q in 2:  # a glint, longer up and down than across
				var ray := Vector2(0.0, wide * 3.2) if q == 0 else Vector2(wide * 2.0, 0.0)
				var thin := ray.orthogonal().normalized() * wide * 0.28
				c.draw_colored_polygon(PackedVector2Array([at - ray, at + thin, at + ray, at - thin]), Color(WHITE, 0.7))
			Disc.dot(c, at, wide * 0.75, WHITE)
		elif age < 0.5:
			var k := age / 0.5
			var on := (1.0 - k) * (1.0 - k)
			_pillar(c, land, 6.0 * big * (1.0 - k), (75.0 + 30.0 * k) * big, on * QUIET)
			BitsFx.star(c, land, 17.0 * big * (0.6 + 0.4 * sqrt(k)) * (1.0 - k * 0.5), 0.0, Color(WHITE, 0.7 * on))
			c.draw_set_transform(land, 0.0, FLAT)
			c.draw_arc(Vector2.ZERO, 17.0 * big * sqrt(k) + 2.0, 0.0, TAU, 24, Color(LILAC, 0.6 * on), 1.7 * (1.0 - k) + 0.4)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for wave in e.waves:  # and all of them together
		var k: float = (e.t - e.delay - wave * e.wave_gap) / 0.6
		if k < 0.0 or k >= 1.0:
			continue
		var on := (1.0 - k) * (1.0 - k) * (1.0 if wave == e.waves - 1 else 0.7)
		c.draw_set_transform(e.pos, 0.0, FLAT)
		for q in 4:
			Disc.dot(c, Vector2.ZERO, e.radius * (1.0 - 0.2 * q), Color(VIOLET.lerp(WHITE, q * 0.25), 0.065 * on))
		c.draw_arc(Vector2.ZERO, e.radius * (0.55 + 0.55 * sqrt(k)), 0.0, TAU, 56, Color(LILAC, 0.45 * on), 3.0 * (1.0 - k) + 0.5)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## What a wave throws up (main.gd _starfall_lands).
static func starfall_hits(game, e: Dictionary) -> void:
	var final: bool = e.hits == e.waves - 1
	for st in e.stars:
		if st[2] == e.hits:
			var at: Vector2 = e.pos + st[0]
			game._effects.append(BitsFx.burst("star", at, Vector2.UP, 1.3, 4 if final else 2, 130.0, 2.6, 0.5, WHITE, VIOLET, 210.0))
			game._effects.append(BitsFx.burst("dot", at, Vector2.UP, 1.4, 4, 160.0, 1.2, 0.5, GOLD, VIOLET, 300.0))
	game._effects.append(FeatsFx.gust(e.pos, e.radius, 10))
	game._shake_at(e.pos, 0.32 if final else 0.16)


# --- Dimensional Blink ----------------------------------------------------------------

## The whirlpool, k (0..1) of the way open.
static func gate_ground(c: CanvasItem, at: Vector2, radius: float, k: float, clock: float, on := 1.0) -> void:
	if k <= 0.0 or on <= 0.0:
		return
	var r := radius * (1.0 - pow(1.0 - minf(k * 1.5, 1.0), 3.0))
	c.draw_set_transform(at, 0.0, FLAT)
	_night(c, r, clock, 0.85 * on, 24)
	for i in 6:  # everything in it is going round and in
		var pts := PackedVector2Array()
		for q in 12:
			var f := q / 11.0
			pts.append(Vector2.from_angle(i * TAU / 6.0 + clock * (1.6 + 2.4 * k) + f * 2.6) * r * lerpf(0.78, 0.08, f))
		c.draw_polyline(pts, Color(VIOLET, 0.28 * on), 5.0)
		c.draw_polyline(pts, Color(LILAC, (0.3 + 0.4 * k) * on), 1.4)
	_glow(c, Vector2.ZERO, r * 0.3 * (0.4 + k), VIOLET, on * k)
	_seal(c, r, clock * 0.9, on * (0.45 + 0.55 * k))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Light coming up off the whirlpool's edge and going round, faster as it fills.
static func gate_over(c: CanvasItem, at: Vector2, radius: float, k: float, clock: float) -> void:
	for i in 22:
		var ph := fposmod(clock * (0.45 + 0.35 * _r(i)) + _r(i, 1), 1.0)
		var a := _r(i, 2) * TAU + clock * 1.3 + ph * 1.5
		var p := at + Vector2.from_angle(a) * FLAT * radius * (0.96 - 0.35 * ph) - Vector2(0.0, 75.0 * ph * (0.35 + 0.65 * k))
		var on := sin(ph * PI) * k
		c.draw_line(p, p + Vector2(0.0, 11.0 * (0.4 + k)), Color(VIOLET, 0.7 * on), 2.2)
		Disc.dot(c, p, 1.6, Color(WHITE, on))


## The thread between the two ends, for whoever's casting it.
static func thread(c: CanvasItem, from: Vector2, to: Vector2, k: float, clock: float) -> void:
	c.draw_line(from, to, Color(VIOLET, 0.12 + 0.2 * k), 2.0)
	for i in 6:
		var f := fposmod(clock * 0.8 + i / 6.0, 1.0)
		BitsFx.star(c, from.lerp(to, f), 2.0 + 2.5 * k * sin(f * PI), clock * 3.0, Color(LILAC, sin(f * PI) * (0.35 + 0.65 * k)))


## They've gone. e.who: [where from, where to, how big] for each of them.
static func blink_ground(c: CanvasItem, e: Dictionary) -> void:
	var k: float = e.t / e.dur
	gate_ground(c, e.pos, e.radius * (1.0 - 0.6 * k), 1.0, e.t * 5.0, 1.0 - smoothstep(0.1, 0.55, k))
	gate_ground(c, e.to, e.radius, 1.0, e.t * -3.0, 1.0 - smoothstep(0.35, 1.0, k))


static func blink_over(c: CanvasItem, e: Dictionary) -> void:
	var k: float = e.t / e.dur
	var head: Vector2 = e.pos.lerp(e.to, smoothstep(0.0, 0.3, k))
	var tail: Vector2 = e.pos.lerp(e.to, smoothstep(0.08, 0.55, k))
	for i in 3:
		_streak(c, head, tail, [15.0, 8.0, 3.0][i] * (1.0 - smoothstep(0.25, 0.6, k)), Color([VIOLET, LILAC, WHITE][i], [0.35, 0.6, 1.0][i]))
	for who in e.who:
		var up := clampf(k / 0.35, 0.0, 1.0)
		if up < 1.0:  # drawn out thin, and gone
			_pillar(c, who[0] + Vector2(0.0, who[2]), who[2] * 1.3 * (1.0 - up), 40.0 + 190.0 * up, 1.0 - up * up)
		var down := clampf((k - 0.12) / 0.6, 0.0, 1.0)
		if down > 0.0 and down < 1.0:
			_pillar(c, who[1] + Vector2(0.0, who[2]), who[2] * 1.5 * (1.0 - down), 230.0 - 170.0 * down, (1.0 - down) * (1.0 - down))
	if k < 0.4:  # what's left falls in after them
		c.draw_set_transform(e.pos, 0.0, FLAT)
		c.draw_arc(Vector2.ZERO, e.radius * (1.0 - k / 0.4) + 1.0, 0.0, TAU, 48, Color(LILAC, 0.9), 3.0)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var out := clampf((k - 0.12) / 0.7, 0.0, 1.0)
	if out > 0.0 and out < 1.0:
		var on := (1.0 - out) * (1.0 - out)
		c.draw_set_transform(e.to, 0.0, FLAT)
		for q in 5:
			Disc.dot(c, Vector2.ZERO, e.radius * (0.95 - 0.17 * q), Color(VIOLET.lerp(WHITE, q * 0.2), 0.14 * on))
		c.draw_arc(Vector2.ZERO, e.radius * (0.35 + 0.85 * sqrt(out)), 0.0, TAU, 56, Color(LILAC, 0.95 * on), 5.0 * (1.0 - out) + 0.5)
		for i in 12:
			var way := Vector2.from_angle(i * TAU / 12.0 + 0.2)
			_streak(c, way * e.radius * (0.4 + 0.85 * sqrt(out)), way * e.radius * 0.25, 3.5 * (1.0 - out), Color(WHITE, 0.7 * on))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func blink_hits(game, from: Vector2, to: Vector2) -> void:
	game._effects.append(BitsFx.burst("star", from, Vector2.ZERO, 0.0, 14, 130.0, 3.2, 0.7, LILAC, VIOLET, -60.0, 40.0))
	game._effects.append(BitsFx.burst("star", to, Vector2.ZERO, 0.0, 22, 230.0, 4.0, 0.8, WHITE, VIOLET, 0.0, 30.0))
	game._effects.append(BitsFx.burst("dot", to, Vector2.UP, 1.5, 20, 220.0, 1.6, 0.8, GOLD, VIOLET, 260.0, 40.0))
	game._shake_at(to, 0.35)
