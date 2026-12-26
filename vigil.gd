extends RefCounted
## The Argent Vigil: a still pool, six silver fires and a crown.
##
##   Its fires light one at a time, FIRE_TIME s apart. When all six burn the crown comes up out of the water, and one
##   soldier can be sent in to take it (paragon.gd has what happens then). They go out as he takes it, and stay out for as
##   long as he's alive; when he dies they start again from the first. So: one Paragon to a player at a time, and anyone
##   who can see the courtyard can count how long it'll be until the next.
##   A player has one Vigil ("unique" in unit_types.gd). If it's lost its Paragon keeps his crown, but there's no other
##   until it's been built again and he has died.
##
## A building of this type owns one of these (building.gd _vigil). `lit` is the rule; _burn is only how the fires look.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FLAME := preload("res://assets/buildings/vigil_flame.png")   # 24 frames, 8 to a row (art/soft/vigil.py)
const CROWN := preload("res://assets/units/crown.png")             # 24 frames, 6 to a row: once round (art/blender/paragon_swordsman.py)
const FIRES := 6
const FIRE_TIME := 20.0
const LOOK := 0.5            # s between looks for whoever has the crown
## Where the bowls are, px from its middle, in the order they light (art/blender/vigil.py BOWLS): the tallest last.
const BRAZIERS := [Vector2(-39.2, -18.3), Vector2(28.5, -34.7), Vector2(-10.4, -40.2), Vector2(39.2, -29.6), Vector2(-28.5, -42.4), Vector2(4.3, -54.8)]
## And where each one's light is seen in the water.
const MIRRORED := [Vector2(-20.1, -17.5), Vector2(14.7, -16.1), Vector2(-5.3, -14.6), Vector2(20.1, -10.7), Vector2(-14.7, -9.9), Vector2(2.2, -5.3)]
const DAIS := Vector2(0.0, -9.0)     # the flat stone in the pool, where he kneels
const CROWN_AT := Vector2(3.0, -33.0) # where the crown hangs, over the open water before the lady's hands
const WATER := Vector2(3.0, -11.0)   # and what it's over
const CROWN_WIDE := 23.0             # how wide its frame is drawn there
const RISES := 1.8                   # s it takes to come up
const ARGENT := Color(0.62, 0.77, 1.0)
const PALE := Color(0.92, 0.96, 1.0)

var lit := 0.0               # how many of its fires are lit; the fraction is how far off the next one is
var bearer = null            # the player's Paragon, wherever he is
var claim = null             # a soldier who's gone in for the crown and hasn't got it yet
var _look := 0.0
var _risen := 0.0            # the crown: 0 under the water, 1 up. Only looks
var _rings := []             # ripples: [where, s old, how wide they'll get]
var _drip := 2.0             # s to the next one that nobody made
var _burn := []              # each fire, 0 out to 1 burning
var _out := []               # s until each goes out, once they've been told to
var _time := randf() * 10.0


static func make(id: String):
	if id != "vigil":
		return null
	for who in ["swordsman", "archer", "mage", "cleric"]:
		for sheet in [who + "_kneel", "paragon_" + who + "_rise"] + ([who + "_up_kneel"] if who != "mage" else []):
			UnitTypes.side_sheet(sheet)  # loaded now, not in the middle of a match
	var w = new()
	for i in FIRES:
		w._burn.append(0.0)
		w._out.append(0.0)
	return w


static func _here(u) -> bool:
	return u != null and is_instance_valid(u) and not u.dead


## All alight, with the crown there to be had.
func charged() -> bool:
	return lit >= FIRES and not _here(claim) and not _here(bearer)


## Whether the crown's over the water: until he's knelt to it (then paragon.gd draws it).
func _hanging() -> bool:
	return charged() or (lit >= FIRES and _here(claim) and claim._crown != null and claim._crown.phase == 1)


## Why nobody can take the crown just now, or "".
func refusal() -> String:
	if _here(bearer):
		return "The crown is being worn. The fires won't light again while your Paragon lives."
	if _here(claim):
		return "Somebody is already taking the crown."
	if lit < FIRES:
		return "The Argent Vigil isn't ready: %d of its %d fires are lit." % [floori(lit), FIRES]
	return ""


## One logic step, while the building's finished.
func tick(b, delta: float) -> void:
	_time += delta
	_look -= delta
	if _look <= 0.0:  # (a new Vigil has to find a Paragon crowned at the last one)
		_look = LOOK
		if not _here(bearer):
			bearer = null
			for u in b.game.units:
				if u.player_id == b.player_id and not u.dead and u._tdef.has("crowned"):
					bearer = u
	if not _here(claim) and not _here(bearer) and lit < FIRES:
		var before := floori(lit)
		lit = minf(lit + delta / FIRE_TIME, FIRES)
		if lit > FIRES - 0.0001:
			lit = FIRES
		if floori(lit) > before:
			_catches(b, before)
	for i in FIRES:
		if _out[i] > 0.0:
			_out[i] -= delta
			if _out[i] <= 0.0 and _seen(b):  # a thread of smoke where it was
				b.game._effects.append(BitsFx.burst("dot", b.position + BRAZIERS[i], Vector2.UP, 0.3, 5, 22.0, 1.9, 1.5, Color(0.55, 0.6, 0.68, 0.45), Color(0.35, 0.38, 0.44, 0.0), -14.0, 2.0))
		var on: bool = lit >= i + 1 or _out[i] > 0.0
		_burn[i] = move_toward(_burn[i], 1.0 if on else 0.0, delta * (0.8 if on else 2.4))
	if charged():
		if _risen <= 0.0:
			ripple(WATER, 17.0)
		elif _risen < 0.6 and _risen + delta / RISES >= 0.6:
			ripple(WATER, 13.0)
		_risen = minf(_risen + delta / RISES, 1.0)
	elif not _here(claim):
		_risen = 0.0
	for ring in _rings:
		ring[1] += delta
	_rings = _rings.filter(func(ring): return ring[1] < 2.2)
	_drip -= delta
	if _drip <= 0.0:
		_drip = randf_range(2.5, 5.0)
		ripple([Vector2(-19.0, -3.0), Vector2(19.0, 6.0), Vector2(-15.0, 12.0), Vector2(17.0, -7.0)][randi() % 4], randf_range(5.0, 8.0))


## Something's touched the water, `at` px from its middle.
func ripple(at: Vector2, wide: float) -> void:
	_rings.append([at, 0.0, wide])


func _seen(b) -> bool:
	return b.game.in_view(b.position) and (b.player_id == b.game.HUMAN or b.game.is_visible_at(b.position))


func _catches(b, i: int) -> void:
	var game = b.game
	if b.player_id == game.HUMAN or game.is_visible_at(b.position):
		game._effects.append(BitsFx.burst("dot", b.position + BRAZIERS[i], Vector2.UP, 0.8, 5, 24.0, 0.9, 1.3, PALE, ARGENT, -20.0, 2.0))
	if lit >= FIRES:
		if b.player_id == game.HUMAN or game.is_visible_at(b.position):
			game.sfx.play("vigil_ready", b.position)
		if b.player_id == game.HUMAN:
			game.announce("The Argent Vigil is alight. The crown is waiting.", Color(0.82, 0.9, 1.0), 5.0)


## The crown's taken. The fires go out one after another, as he's given their light (paragon.gd CATCH says when).
func take(times: Array) -> void:
	lit = 0.0
	for i in FIRES:
		_out[i] = times[i]


## Drawn over the building, by the building. scale: world px to one of its sprite's.
func draw(b, scale: float) -> void:
	for ring in _rings:
		var k: float = ring[1] / 2.2
		b.draw_set_transform(ring[0], 0.0, Vector2(1.0, 0.72))
		b.draw_arc(Vector2.ZERO, ring[2] * (0.15 + 0.85 * sqrt(k)), 0.0, TAU, 28, Color(PALE, 0.5 * (1.0 - k) * (1.0 - k)), 1.0, true)
		if k > 0.12:
			b.draw_arc(Vector2.ZERO, ring[2] * (0.15 + 0.85 * sqrt(k - 0.12)) * 0.72, 0.0, TAU, 24, Color(0.25, 0.32, 0.4, 0.3 * (1.0 - k)), 0.8, true)
		b.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in FIRES:  # the fires, in the water: upside down, and never quite still
		var k: float = _burn[i]
		if k > 0.0:
			var f := int(_time * 11.0 + i * 5) % 24
			var wide := 56.0 * scale * (0.8 + 0.08 * sin(_time * 1.9 + i))
			b.draw_set_transform(MIRRORED[i] + Vector2(0.8 * sin(_time * 1.3 + i * 2.0), 0.0), 0.0, Vector2(1.0, -0.62))
			b.draw_texture_rect_region(FLAME, Rect2(Vector2(-wide * 0.5, -74.0 * scale), Vector2(wide, 88.0 * scale)), Rect2((f % 8) * 56.0, (f / 8) * 88.0, 56.0, 88.0), Color(0.8, 0.88, 1.0, 0.34 * k))
	b.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in 3:  # a little mist, going nowhere much
		var ph := _time * 0.09 + i * 2.1
		b.draw_set_transform(Vector2(18.0 * sin(ph), -3.0 + 7.0 * sin(ph * 0.7 + i)), 0.0, Vector2(1.0, 0.3))
		for q in 4:
			b.draw_circle(Vector2.ZERO, 17.0 - 3.6 * q, Color(0.8, 0.88, 0.96, 0.02 + 0.008 * sin(_time * 0.6 + i)))
	b.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in FIRES:
		var k: float = _burn[i]
		if k <= 0.0:
			if i == floori(lit) and lit > 0.0 and lit - i > 0.35:  # the next to light: a glimmer in the bowl
				b.draw_circle(BRAZIERS[i], 1.7, Color(ARGENT, 0.45 * (lit - i) * (0.7 + 0.3 * sin(_time * 3.0))))
			continue
		var f := int(_time * 11.0 + i * 5) % 24
		var size := Vector2(56.0, 88.0) * scale * (0.86 + 0.1 * sin(i * 2.7)) * Vector2(0.4 + 0.6 * k, k)
		var flip := 1.0 if i % 2 == 0 else -1.0  # (a negative width turns the picture over where it is: its corner doesn't move)
		for q in 4:
			b.draw_circle(BRAZIERS[i] - Vector2(0.0, 5.0), 11.0 - 2.4 * q, Color(ARGENT, 0.035 * k * (0.9 + 0.1 * sin(_time * 2.0 + i))))
		b.draw_texture_rect_region(FLAME, Rect2(BRAZIERS[i] - Vector2(size.x * 0.5, size.y * 0.84), Vector2(size.x * flip, size.y)), Rect2((f % 8) * 56.0, (f / 8) * 88.0, 56.0, 88.0), Color(1.0, 1.0, 1.0, minf(k * 1.6, 1.0)))
	if _risen > 0.0 and _hanging():
		var up := _risen * _risen * (3.0 - 2.0 * _risen)
		b.draw_set_transform(WATER + Vector2(0.0, 2.0), 0.0, Vector2(1.0, 0.45))
		for q in 5:  # what the water has of it
			b.draw_circle(Vector2(0.7 * sin(_time * 1.6 + q), 0.0), 9.0 - 1.6 * q, Color(PALE, 0.05 * up))
		b.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		draw_crown(b, WATER.lerp(CROWN_AT, up) - Vector2(0.0, 1.4 * up * sin(_time * 1.2)), CROWN_WIDE, _time, minf(_risen * 2.0, 1.0))


## The crown by itself, turning, with its own light round it. on: 0 not there to 1.
static func draw_crown(c: CanvasItem, at: Vector2, wide: float, time: float, on: float) -> void:
	if on <= 0.0:
		return
	for i in 7:
		c.draw_circle(at, wide * (0.95 - 0.12 * i), Color(ARGENT, 0.045 * on * (0.9 + 0.1 * sin(time * 2.2))))
	var f := int(time * 5.0) % 24
	c.draw_texture_rect_region(CROWN, Rect2(at - Vector2(wide, wide) * 0.5, Vector2(wide, wide)), Rect2((f % 6) * 96.0, (f / 6) * 96.0, 96.0, 96.0), Color(1.0, 1.0, 1.0, on))
	for i in 5:  # specks of it, going up
		var ph := fposmod(time * 0.32 + i * 0.618, 1.0)
		c.draw_circle(at + Vector2(sin(i * 2.4 + ph * 3.0) * wide * 0.42, -wide * (0.1 + 0.75 * ph)), 0.8 * (1.0 - ph) + 0.2, Color(PALE, 0.8 * on * sin(ph * PI)))
