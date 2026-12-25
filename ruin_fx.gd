extends RefCounted
## What becomes of a building: it smokes when it's badly hurt and burns when it's nearly gone, so you can
## see from across the field how an attack is going; and when it goes, it goes the way its people would.
##   Human    the walls give and it all comes down in a heap, in a rolling cloud of dust
##   Faedrel  every leaf on it lets go, it settles into the ground, and flowers come up through what's left
##   Abyssal  the ground opens and takes it back
## The wreck lies on the ground, under everyone. Seen and heard only: nothing here touches the game.

const BitsFx = preload("res://bits_fx.gd")
const SpriteInfo = preload("res://assets/buildings/sprite_info.gd")
const BurnPoints = preload("res://assets/buildings/burn_points.gd")

const SMOKES := 0.66   # below this much of its health it smokes
const BURNS := 0.45    # and below this it's on fire: one more blaze for every tenth it loses
const FLAT := 0.55
const SHUDDER := 0.3   # s it stands and shakes before it goes
const DUST := Color(0.5, 0.44, 0.36)
const SMOKE := Color(0.1, 0.085, 0.085)
## The Abyssal pit from its lip down: [how far in, colour].
const PIT := [[1.0, Color(0.55, 0.12, 0.02)], [0.965, Color(1.0, 0.55, 0.14)], [0.935, Color(0.72, 0.17, 0.03)], [0.88, Color(0.42, 0.06, 0.015)], [0.8, Color(0.24, 0.025, 0.012)], [0.7, Color(0.12, 0.012, 0.012)], [0.58, Color(0.045, 0.004, 0.008)]]
const GRID := Vector2i(6, 6)  # how many pieces it breaks into


static func race_of(b) -> String:
	return b.info().get("race", "human")


# --- Hurt ---------------------------------------------------------------------------------------

## b has just been hit, and had `before` hp until then: does it catch fire?
static func hurt(b, before: float) -> void:
	if b.constructing or b.dead or b.hp <= 0.0:
		return
	var line: float = b.max_hp * BURNS
	if before > line and b.hp <= line and (b.player_id == b.game.HUMAN or b.game.is_visible_at(b.position)):
		b.game.sfx.play("building_burns", b.position)
		var points: Array = BurnPoints.POINTS.get(b.type_id, [])
		if not points.is_empty():
			var at: Vector2 = b.position + points[0] * b.SPRITE_SCALE
			b.game._effects.append(BitsFx.burst("flame", at, Vector2.ZERO, PI, 14, 60.0, 5.0, 0.6, BitsFx.HOT, BitsFx.COAL, -60.0, 8.0))


## The smoke and fire on a hurt building, drawn on it from building.gd: `whole` is how much of it is left (0..1).
static func burn(c: CanvasItem, b, whole: float, scale: float) -> void:
	if whole >= SMOKES:
		return
	var points: Array = BurnPoints.POINTS.get(b.type_id, [])
	var now: float = Time.get_ticks_msec() * 0.001 + b.position.x * 0.37
	var fires := 0 if whole > BURNS else clampi(1 + int((BURNS - whole) * 10.0), 1, points.size())
	for i in points.size():
		if i > maxi(fires, 1 if whole > 0.55 else 2) - 1:
			break
		var at: Vector2 = points[i] * scale
		var lit := i < fires
		for j in 4:  # smoke, leaning off to the right as it climbs
			var f := fposmod(now * 0.42 + j * 0.25 + i * 0.37, 1.0)
			var puff := at + Vector2(9.0 * f * f + 2.5 * sin(now * 1.3 + j * 2.0 + i), -34.0 * f - 4.0)
			_soft(c, puff, 3.0 + 6.5 * f, Color(SMOKE, (0.62 if lit else 0.38) * minf(f * 6.0, 1.0) * (1.0 - f)))
		if not lit:
			continue
		var big := (0.75 + 0.25 * sin(i * 2.6 + 1.0)) * lerpf(1.25, 0.85, whole / BURNS)
		c.draw_circle(at, 9.0 * big, Color(BitsFx.FLAME, 0.16 + 0.04 * sin(now * 13.0 + i)))
		for j in 5:  # tongues of it, each on its own beat
			var f := fposmod(now * (1.5 + 0.23 * j) + j * 0.61 + i * 0.27, 1.0)
			var from := at + Vector2((j - 2) * 2.6 * big, 1.5 - 5.0 * f)
			var up := Vector2(0.3 * sin(now * 7.0 + j * 1.9 + i), -1.0) * (11.0 - 1.8 * absf(j - 2.0)) * big * (1.0 - 0.65 * f)
			BitsFx.tear(c, from, up, 3.1 * big * (1.0 - 0.7 * f), Color(BitsFx.FLAME.lerp(BitsFx.COAL, f), 0.9 * (1.0 - f * f)))
		for j in 2:
			var beat := 0.85 + 0.15 * sin(now * (17.0 + 4.0 * j) + i * 1.7)
			BitsFx.tear(c, at + Vector2((j - 0.5) * 3.0 * big, 1.0), Vector2(0.12 * sin(now * 9.0 + j), -1.0) * 7.0 * big * beat, 2.1 * big, Color(BitsFx.HOT, 0.95))


# --- Gone ---------------------------------------------------------------------------------------

## b has just been destroyed, where the local player can see it.
static func fall(b) -> void:
	var game = b.game
	var race := race_of(b)
	var h: float = b.half
	var at: Vector2 = b.position
	if b.info().has("becomes"):  # only a seed
		game._add_debris(at, b.color, h * 0.6)
		game.sfx.play("collapse_grove", at)
		return
	var ruin := {"kind": "feat", "what": "ruin", "low": true, "pos": at, "tex": b.sprite_textures(), "race": race, "half": h, "scale": b.SPRITE_SCALE,
			"color": b.color, "t": 0.0, "dur": 3.0 if race == "abyssal" else 6.5}
	ruin.pieces = _break(b, race)
	game._effects.append(ruin)
	game.sfx.play({"human": "collapse", "faedrel": "collapse_grove", "abyssal": "collapse_pit"}[race], at)
	game.get_tree().create_timer(SHUDDER, false).timeout.connect(game._shake_at.bind(at, clampf(h / 48.0, 0.3, 1.0) * 0.8))
	match race:
		"human":
			for wait in [0.05, SHUDDER + 0.28]:
				game._effects.append(_dust(at, h, 16 if wait < 0.1 else 38, wait))
			var sparks := BitsFx.burst("dot", at - Vector2(0.0, h * 0.3), Vector2.UP, 1.1, 22, h * 2.4, 1.5, 1.3, BitsFx.HOT, BitsFx.COAL, 70.0, h * 0.5)
			sparks.t = -SHUDDER
			game._effects.append(sparks)
		"faedrel":
			for wait in [0.05, 0.3, 0.6]:
				var leaves := BitsFx.burst("leaf", at - Vector2(0.0, h * 0.45), Vector2.UP, 1.5, 20, h * 1.9, 4.2, 2.2, b.color.lightened(0.15), b.color.darkened(0.35), 42.0, h * 0.7)
				leaves.t = -wait
				game._effects.append(leaves)
			game._effects.append(_dust(at, h, 12, SHUDDER + 0.5))
		"abyssal":
			for wait in [SHUDDER, SHUDDER + 0.45, SHUDDER + 0.9]:
				var fire := BitsFx.burst("flame", at + Vector2(0.0, h * 0.2), Vector2.UP, 0.8, 26, h * 2.2, 2.9, 0.8, BitsFx.FLAME, BitsFx.COAL, -40.0, h * 0.75)
				fire.t = -wait
				game._effects.append(fire)
			var shut := BitsFx.ring(at, h * 1.7, BitsFx.FLAME, 0.6)
			shut.t = -1.75
			game._effects.append(shut)


## The pieces its picture comes apart into: [corners in the texture, middle, where that starts out from the
## footprint's middle, where it ends up, s before it goes, s it takes, how far it turns].
static func _break(b, race: String) -> Array:
	var tex: Texture2D = b.sprite_textures()[0]
	var size: Vector2 = tex.get_size()
	var anchor: Vector2 = SpriteInfo.ANCHORS[b.sprite_name()]
	var k: float = b.SPRITE_SCALE
	var h: float = b.half
	var top: float = -anchor.y * k
	var low: float = (size.y - anchor.y) * k
	var net := []  # a grid with its corners knocked about, so the breaks look like breaks
	for y in GRID.y + 1:
		for x in GRID.x + 1:
			var p := Vector2(float(x) / GRID.x, float(y) / GRID.y)
			if x > 0 and x < GRID.x:
				p.x += randf_range(-0.36, 0.36) / GRID.x
			if y > 0 and y < GRID.y:
				p.y += randf_range(-0.36, 0.36) / GRID.y
			net.append(p * size)
	var out := []
	for y in GRID.y:
		for x in GRID.x:
			var i := y * (GRID.x + 1) + x
			var corners := PackedVector2Array([net[i], net[i + 1], net[i + GRID.x + 2], net[i + GRID.x + 1]])
			var mid := (corners[0] + corners[1] + corners[2] + corners[3]) * 0.25
			var from := (mid - anchor) * k
			var up := clampf(inverse_lerp(low, top, from.y), 0.0, 1.0)
			var to := Vector2(from.x * randf_range(0.95, 1.3), lerpf(h * 0.75, -h * 0.4, up)) + Vector2(randf_range(-4.0, 4.0), randf_range(-3.0, 3.0))
			var wait := randf_range(0.0, 0.16) + 0.18 * up
			var takes := lerpf(0.3, 0.55, up)
			if race == "faedrel":
				wait = randf_range(0.0, 0.5) + 0.2 * (1.0 - up)
				takes = lerpf(0.7, 1.1, up)
			elif race == "abyssal":
				to = Vector2(from.x * 0.12, h * 0.1)
				wait = randf_range(0.1, 0.4) + 0.35 * up
				takes = randf_range(0.45, 0.6)
			out.append([corners, mid, from, to, wait, takes, randf_range(-1.0, 1.0) * (0.35 if race == "faedrel" else 0.9)])
	return out


## Dust rolling out along the ground from round its foot, all of it low and none of it for long.
static func _dust(at: Vector2, h: float, count: int, wait: float) -> Dictionary:
	var parts := []
	for i in count:
		var a := i * TAU / count + randf_range(-0.2, 0.2)
		parts.append([a, h * randf_range(0.45, 0.95), h * randf_range(0.4, 0.9), randf_range(5.0, 8.0)])
	return {"kind": "feat", "what": "rolling", "pos": at + Vector2(0.0, h * 0.25), "parts": parts, "t": -wait, "dur": 1.25}


## A puff with no edge to it.
static func _soft(c: CanvasItem, at: Vector2, r: float, color: Color) -> void:
	for i in 4:
		c.draw_circle(at, r * (1.0 - 0.2 * i), Color(color, color.a * 0.24))


static func draw(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	if t < 0.0:
		return
	var k: float = t / e.dur
	if e.what == "rolling":
		var out := 1.0 - pow(1.0 - k, 3.0)
		for p in e.parts:
			var way := Vector2(cos(p[0]), sin(p[0]) * FLAT)
			_soft(c, e.pos + way * (p[1] + p[2] * out) - Vector2(0.0, 5.0 * k), p[3] * (0.8 + 1.3 * out), Color(DUST.lightened(0.15 * k), 0.5 * (1.0 - k) * minf(k * 12.0, 1.0)))
		return
	var h: float = e.half
	var gone := 1.0 - smoothstep(0.72, 1.0, k)
	if e.race == "abyssal":
		_pit(c, e, t)
	else:  # the ground it stood on, scorched or bared
		var bare := smoothstep(0.2, 0.9, t) * gone
		c.draw_set_transform(e.pos + Vector2(0.0, h * 0.15), 0.0, Vector2(1.0, 0.72))
		for i in 9:
			c.draw_circle(Vector2.ZERO, h * (1.3 - 0.1 * i), Color(0.07, 0.055, 0.04, 0.065 * bare))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var tex: Array = e.tex
	var size: Vector2 = tex[0].get_size()
	var shake := Vector2(sin(t * 71.0), 0.4 * sin(t * 53.0)) * 1.6 * minf(t / 0.1, 1.0) if t < SHUDDER else Vector2.ZERO
	for p in e.pieces:  # (from the back of it to the front, as the grid runs)
		var corners: PackedVector2Array = p[0]
		var f := clampf((t - SHUDDER - p[4]) / p[5], 0.0, 1.0)
		var drop := f * f if e.race != "faedrel" else f * f * (3.0 - 2.0 * f)
		var here: Vector2 = p[2]
		here = here.lerp(p[3], drop)
		var after: float = t - SHUDDER - p[4] - p[5]
		if after > 0.0 and after < 0.22 and e.race == "human":  # it bounces, once
			here.y -= 5.0 * sin(PI * after / 0.22)
		var big := 1.0
		var shade := 1.0
		var seen := gone
		if e.race == "abyssal":
			if f >= 1.0:
				continue  # swallowed
			big = 1.0 - 0.72 * drop
			shade = 1.0 - 0.8 * drop
			seen = 1.0 - smoothstep(0.75, 1.0, f)
		else:
			shade = 1.0 - (0.45 if e.race == "human" else 0.5) * drop
		var turn := Transform2D(p[6] * drop, Vector2(e.scale, e.scale * lerpf(1.0, 0.72, drop)) * big, 0.0, e.pos + here + shake)
		var pts := PackedVector2Array()
		var uvs := PackedVector2Array()
		for q in corners:
			pts.append(turn * (q - p[1]))
			uvs.append(q / size)
		c.draw_colored_polygon(pts, Color(shade, shade * (0.96 if e.race == "faedrel" else 1.0), shade * (0.86 if e.race == "faedrel" else 1.0), seen), uvs, tex[0])
		c.draw_colored_polygon(pts, Color(e.color.r * 1.3 * shade, e.color.g * 1.3 * shade, e.color.b * 1.3 * shade, seen), uvs, tex[1])
	if e.race == "faedrel":
		_flowers(c, e, t, gone)


## The ground opening under an Abyssal building, and closing over it.
static func _pit(c: CanvasItem, e: Dictionary, t: float) -> void:
	var open := smoothstep(0.05, SHUDDER + 0.25, t) * (1.0 - smoothstep(1.45, 1.85, t))
	var r: float = e.half * 1.02
	var scar := smoothstep(0.1, 0.5, t) * (1.0 - smoothstep(2.2, 3.0, t))
	c.draw_set_transform(e.pos + Vector2(0.0, e.half * 0.12), 0.0, Vector2(1.0, 0.68))
	for i in 9:
		c.draw_circle(Vector2.ZERO, r * (1.3 - 0.09 * i), Color(0.05, 0.02, 0.02, 0.08 * scar))
	if open > 0.1:
		for i in 9:  # cracks running out from it
			var a := i * TAU / 9.0 + 0.4 * sin(i * 4.1)
			var from := Vector2.from_angle(a) * r * 0.9 * open
			var to := Vector2.from_angle(a + 0.05 * sin(i * 2.3)) * r * (1.1 + 0.2 * absf(sin(i * 1.7))) * open
			var side := (to - from).orthogonal().normalized() * 2.2
			c.draw_colored_polygon(PackedVector2Array([from - side, from + side, to]), Color(BitsFx.FLAME.lerp(BitsFx.COAL, 0.5), 0.85))
		for layer in PIT:
			var pts := PackedVector2Array()
			for i in 44:  # a torn edge, not a hole punched in the ground
				var a := i * TAU / 44.0
				pts.append(Vector2.from_angle(a) * r * open * layer[0] * (0.93 + 0.035 * sin(a * 5.0 + 1.0) + 0.03 * sin(i * 2.1) + 0.012 * sin(t * 9.0 + i * 1.9)))
			c.draw_colored_polygon(pts, layer[1])
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## What comes up through a dead grove: a ring of small flowers, opening one after another.
static func _flowers(c: CanvasItem, e: Dictionary, t: float, gone: float) -> void:
	var n := 7 + int(e.half / 8.0)
	for i in n:
		var open := smoothstep(0.0, 0.45, t - 1.7 - i * 0.09)
		if open <= 0.0:
			continue
		var a := i * 2.39996
		var at: Vector2 = e.pos + Vector2(cos(a), sin(a) * 0.65) * e.half * (0.25 + 0.75 * sqrt((i + 0.5) / n)) + Vector2(0.0, e.half * 0.15)
		var r := (2.6 + 0.8 * sin(i * 3.1)) * open
		var hue: Color = [Color(0.96, 0.97, 0.9), BitsFx.PINK, e.color.lightened(0.35)][i % 3]
		c.draw_line(at + Vector2(0.0, 3.0 * open), at, Color(0.3, 0.6, 0.2, gone), 1.3)
		for j in 5:
			var way := Vector2.from_angle(a + j * TAU / 5.0) * Vector2(1.0, 0.75)
			var side := way.orthogonal() * 0.42
			c.draw_colored_polygon(PackedVector2Array([at, at + (way * 0.6 + side) * r, at + way * r * 1.15, at + (way * 0.6 - side) * r]), Color(hue, 0.95 * gone))
		c.draw_circle(at, 0.9 * open, Color(1.0, 0.75, 0.2, gone))
