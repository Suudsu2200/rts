extends RefCounted
## An Arcane Tempest's boulder: the rules of it, and how it's drawn.
##
## It's thrown at where its target stands, not at the target, and takes a moment to get there. Coming down it
## hurts every ground foe within `splash`; then it rolls on the way it was going for `roll` px, slowing all
## the while, and everyone hostile it goes over is hurt once: the full damage at first, down to ROLL_END of it
## by the end. So a crowd is much the best thing to throw it at, and a line of men one behind another better
## still. A wall, a cliff or a building stops it (an enemy's building takes the damage, and building_bonus).
##
## It's one of main.gd's _effects ("boulder"), moved on the logic step; nothing here is random but the
## drawing, so every player's game does the same thing.

const UnitTypes = preload("res://unit_types.gd")
const FeatsFx = preload("res://feats_fx.gd")
const BitsFx = preload("res://bits_fx.gd")
const UnitFeel = preload("res://unit_feel.gd")
const CRACKS = preload("res://assets/units/boulder_roll_team.png")   # the light in its cracks, to be its owner's colour
const SHEET = preload("res://assets/units/boulder_roll.png")

const FRAME := 128.0          # px of one frame of the sheet, FRAMES across and one row a facing
const FRAMES := 8
const SIZE := 11.0            # its radius on the ground, px
const ROLL_END := 0.5         # how much of the damage is left when it stops
const SLOWEST := 0.25         # how much of its pace is left when it stops
const HALF := SIZE * 0.8      # how far to either side of its path it reaches, rolling
const APEX := 40.0            # how high it's thrown, at its full range: flat and hard
const ROCK := Color(0.42, 0.42, 0.43)


static func throw(game, u, target) -> void:
	var t: Dictionary = u._tdef
	var from: Vector2 = u.position + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing)
	var to: Vector2 = target.position
	if target.is_building:
		to = u.position + (target.position - u.position).limit_length(u.gap_to(target) + u.radius + 14.0)
	var dir: Vector2 = (to - u.position).normalized()
	var way := dir if dir != Vector2.ZERO else Vector2(u._facing)
	game._effects.append({"kind": "boulder", "run": _run(game, to, way, t.roll), "pos": u.position + dir * u.radius, "lift": u.position.y + dir.y * u.radius - from.y, "to": to, "at": u.position, "dir": way,
			"flight": t.shot_time, "owner": u.player_id, "rune": Color(u.color, 1.0).lightened(0.12), "shooter": u, "type": u.type_id, "state": 0, "rolled": 0.0, "hit": [],
			"apex": APEX * clampf(u.position.distance_to(to) / t.range, 0.35, 1.0), "turn": 0.0, "t": 0.0, "dur": t.shot_time + 4.0})
	if u.player_id == game.HUMAN or game.is_visible_at(u.position):
		game.sfx.play(t.attack_sound, u.position)


## How far it'll roll from `from` before something stops it (as step() has it). Only for drawing where it's going.
static func _run(game, from: Vector2, dir: Vector2, roll: float) -> float:
	if game.terrain.is_solid_at(from):
		return 0.0
	var far := 0.0
	while far < roll and not game.terrain.is_solid_at(from + dir * (far + SIZE * 0.6)):
		far += 4.0
	return minf(far, roll)


## One logic step of it.
static func step(game, e: Dictionary, delta: float) -> void:
	var t: Dictionary = UnitTypes.get_type(e.type)
	if e.state == 0:
		var f := minf(e.t / e.flight, 1.0)
		e.at = e.pos.lerp(e.to, f)
		e.turn += delta * 2.6
		if f >= 1.0:
			e.state = 1
			_hurt(game, e, t.splash, t.damage)
			_seen(game, e, "boulder_land")
			if game.terrain.is_solid_at(e.at):
				_breaks(game, e)
		return
	if e.state != 1:
		return
	var k: float = e.rolled / t.roll
	var ahead: float = t.roll_speed * lerpf(1.0, SLOWEST, k) * delta
	var next: Vector2 = e.at + e.dir * ahead
	if k >= 1.0 or game.terrain.is_solid_at(next + e.dir * SIZE * 0.6):
		if k < 1.0:
			e.at = next + e.dir * SIZE
		_breaks(game, e)
		return
	e.at = next
	e.rolled += ahead
	e.turn += ahead / (TAU * SIZE)
	_hurt(game, e, HALF, t.damage * lerpf(1.0, ROLL_END, k))


## Every ground foe within reach of it that it hasn't been over already.
static func _hurt(game, e: Dictionary, reach: float, damage: float) -> void:
	for o in game.units_near(e.at, reach + 24.0):
		if o.player_id == e.owner or o.dead or o.flying or e.hit.has(o.get_instance_id()):
			continue
		if o.position.distance_to(e.at) > reach + o.radius * 0.85:
			continue
		e.hit.append(o.get_instance_id())
		o.take_damage(damage, e.owner)
		var shooter = e.shooter if is_instance_valid(e.shooter) and not e.shooter.dead else null
		if o.dead:
			if shooter != null:
				shooter.kills += 1
		else:  # knocked aside, to whichever side it was already on
			var side: Vector2 = e.dir.orthogonal()
			o.jolt(side * (8.0 if side.dot(o.position - e.at) >= 0.0 else -8.0) + e.dir * 9.0)
		if _visible(game, e):
			game.sfx.play("boulder_hit", o.position)
			game._effects.append(UnitFeel.spray(o.position, e.dir, 5, e.rune.lightened(0.4), 90.0))


## It hits something it can't roll over, or runs out of way to go, and goes to pieces.
static func _breaks(game, e: Dictionary) -> void:
	e.state = 2
	var t: Dictionary = UnitTypes.get_type(e.type)
	for b in game.buildings.duplicate():
		if b.player_id == e.owner or b.dead:
			continue
		if absf(e.at.x - b.position.x) <= b.half + SIZE and absf(e.at.y - b.position.y) <= b.half + SIZE:
			b.take_damage(t.damage * (1.0 + t.get("building_bonus", 0.0)), e.owner)
	_seen(game, e, "boulder_break")
	e.dur = e.t


static func _visible(game, e: Dictionary) -> bool:
	return e.owner == game.HUMAN or game.is_visible_at(e.at)


static func _seen(game, e: Dictionary, sound: String) -> void:
	if not _visible(game, e):
		return
	game.sfx.play(sound, e.at)
	if not game.in_view(e.at):
		return
	var ground: Vector2 = e.at + Vector2(0.0, SIZE * 0.6)
	game._effects.append(FeatsFx.chips(ground, e.dir if sound == "boulder_land" else -e.dir, 9, ROCK))
	game._effects.append(BitsFx.burst("dot", ground, Vector2.ZERO, 0.0, 9, 110.0, 1.4, 0.55, e.rune.lightened(0.5), e.rune, -30.0))
	game._effects.append(FeatsFx.gust(ground, 40.0 if sound == "boulder_land" else 26.0, 14))
	if sound == "boulder_land":
		game._effects.append(BitsFx.ring(ground, 30.0, e.rune, 0.45))
		game._shake_at(e.at, 0.45)
	else:
		game._effects.append(FeatsFx.chips(ground, e.dir, 9, ROCK.lightened(0.15)))


## Its shadow and the mark it leaves, on the ground under everyone's feet.
static func draw_ground(c: CanvasItem, e: Dictionary) -> void:
	if e.state == 2 or e.t < 0.0:
		return
	var up := _height(e)
	c.draw_set_transform(e.at + Vector2(0.0, SIZE * 0.6), 0.0, Vector2(1.0, 0.5))
	c.draw_circle(Vector2.ZERO, SIZE * (1.0 + up / 90.0), Color(0.0, 0.0, 0.0, 0.32 / (1.0 + up / 40.0)))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_draw_path(c, e)


## What it's going to go over, drawn to the size the damage is measured at: a circle where it comes down, with the
## way it'll roll running out of it. In the air, a wider ring closes on the circle and meets it as it lands, and
## arrowheads light up along the way one after another. Rolling, it's only what's left ahead of it.
static func _draw_path(c: CanvasItem, e: Dictionary) -> void:
	var t: Dictionary = UnitTypes.get_type(e.type)
	var hue: Color = e.rune.lightened(0.25)
	var dir: Vector2 = e.dir
	var flying: bool = e.state == 0
	var k: float = clampf(e.t / e.flight, 0.0, 1.0) if flying else 1.0
	var seen: float = minf(k * 8.0, 1.0) if flying else 1.0
	var from: Vector2 = e.to if flying else e.at
	var left: float = e.run if flying else e.run - e.rolled
	var r: float = t.splash if flying else HALF
	var a := dir.angle()
	var neck := asin(HALF / r) if flying else PI * 0.5       # where the way out leaves the circle
	var line := PackedVector2Array()
	for i in 25:  # round the back of the circle, from one side of the way out to the other...
		line.append(from + Vector2.from_angle(a + neck + (TAU - 2.0 * neck) * i / 24.0) * r)
	if left > r:
		for i in 11:  # ...and round the end of it
			line.append(from + dir * left + Vector2.from_angle(a - PI * 0.5 + PI * i / 10.0) * HALF)
	elif not flying:
		return  # nearly done
	c.draw_colored_polygon(line, Color(hue, 0.07 * seen))
	line.append(line[0])
	c.draw_polyline(line, Color(hue, 0.36 * seen), 1.6)
	if flying:
		c.draw_arc(from, r * lerpf(2.3, 1.0, k), 0.0, TAU, 40, Color(hue, (0.12 + 0.24 * k) * seen), 1.4)
	var side := dir.orthogonal() * HALF * 0.55
	for i in 6:  # fainter the further it's gone, as the blow is
		var far: float = t.splash + 12.0 + i * 22.0
		if far > e.run or (not flying and far < e.rolled + SIZE):
			continue
		var lit: float = clampf(k * 7.0 - i, 0.0, 1.0)
		var tip: Vector2 = e.to + dir * far
		c.draw_polyline(PackedVector2Array([tip - dir * 5.0 + side, tip, tip - dir * 5.0 - side]), Color(hue, (0.1 + 0.36 * lit) * (1.0 - 0.09 * i) * seen), 1.6)


static func _height(e: Dictionary) -> float:
	if e.state == 0:
		var f := minf(e.t / e.flight, 1.0)
		return e.lift * (1.0 - f) + 4.0 * e.apex * f * (1.0 - f)
	return 3.5 * absf(sin(e.rolled * 0.16)) * (1.0 - e.rolled / UnitTypes.get_type(e.type).roll)  # it bounces as it goes


static func draw(c: CanvasItem, e: Dictionary) -> void:
	if e.state == 2:
		return
	var at: Vector2 = e.at - Vector2(0.0, _height(e))
	if e.state == 0:  # the air it tears through
		var gone: float = minf(e.t / e.flight, 1.0)
		for i in 3:
			var then: Dictionary = e.duplicate()
			then.t = maxf(e.t - e.flight * [0.3, 0.2, 0.1][i], 0.0)
			var tail: Vector2 = e.pos.lerp(e.to, then.t / e.flight) - Vector2(0.0, _height(then))
			var side: Vector2 = (at - tail).orthogonal().normalized() * SIZE * [0.95, 0.65, 0.3][i]
			if at.distance_to(tail) > 2.0:
				c.draw_primitive(PackedVector2Array([at + side, tail, at - side]), PackedColorArray([Color(e.rune.lightened(0.2 + 0.3 * i), 0.34), Color(e.rune, 0.0), Color(e.rune.lightened(0.2 + 0.3 * i), 0.34)]), PackedVector2Array())
		if gone < 0.35:  # torn loose
			c.draw_arc(e.pos - Vector2(0.0, e.lift), 8.0 + 60.0 * gone, 0.0, TAU, 28, Color(e.rune.lightened(0.5), 0.8 * (1.0 - gone / 0.35)), 2.2 * (1.0 - gone / 0.35) + 0.4)
	for i in 7:  # light coming off it
		var f := fposmod(e.t * 2.6 + i / 7.0, 1.0)
		var off := Vector2(sin(i * 2.4) * SIZE * 0.8, cos(i * 3.1) * SIZE * 0.6 - 5.0 * f)
		c.draw_circle(at - e.dir * 30.0 * f + off * (1.0 + 0.4 * f), 2.0 * (1.0 - f), Color(e.rune.lightened(0.4 * (1.0 - f)), 0.75 * (1.0 - f)))
	for i in 3:
		c.draw_circle(at, SIZE * (1.7 - 0.25 * i), Color(e.rune, 0.07))
	var cell := Rect2(floorf(fposmod(e.turn, 1.0) * FRAMES) * FRAME, UnitTypes.sprite_frame(e.dir) * FRAME, FRAME, FRAME)
	var wide := SIZE * 2.0 * 3.2 / 1.9  # (the sheet's frame is 3.2 units across, and it's 1.9 of them)
	c.draw_texture_rect_region(SHEET, Rect2(at - Vector2(wide, wide) * 0.5, Vector2(wide, wide)), cell)
	c.draw_texture_rect_region(CRACKS, Rect2(at - Vector2(wide, wide) * 0.5, Vector2(wide, wide)), cell, e.rune.lightened(0.15))
