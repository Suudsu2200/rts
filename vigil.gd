extends RefCounted
## The Argent Vigil: eight fires and a crown.
##
##   Its fires light one at a time, FIRE_TIME s apart. While all eight burn there's a crown over the dais, and one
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
const FIRES := 8
const FIRE_TIME := 15.0
const LOOK := 0.5            # s between looks for whoever has the crown
## Where the bowls are, px from its middle, in the order they light (art/blender/vigil.py braziers()).
const BRAZIERS := [Vector2(12.7, -32.5), Vector2(-12.7, -32.5), Vector2(30.6, -15.8), Vector2(-30.6, -15.8),
		Vector2(30.6, 7.9), Vector2(-30.6, 7.9), Vector2(12.7, 24.6), Vector2(-12.7, 24.6)]
const DAIS := Vector2(0.0, 2.8)
const HANGS := 26.0          # how high over the dais the crown is, px
const CROWN_WIDE := 25.0     # how wide its frame is drawn there
const GOLD := Color(1.0, 0.8, 0.42)
const PALE := Color(1.0, 0.95, 0.8)

var lit := 0.0               # how many of its fires are lit; the fraction is how far off the next one is
var bearer = null            # the player's Paragon, wherever he is
var claim = null             # a soldier who's gone in for the crown and hasn't got it yet
var _look := 0.0
var _burn := []              # each fire, 0 out to 1 burning
var _out := []               # s until each goes out, once they've been told to
var _time := randf() * 10.0


static func make(id: String):
	if id != "vigil":
		return null
	for sheet in ["swordsman_kneel", "swordsman_up_kneel", "paragon_swordsman_rise"]:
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
				b.game._effects.append(BitsFx.burst("dot", b.position + BRAZIERS[i], Vector2.UP, 0.3, 5, 22.0, 1.9, 1.5, Color(0.5, 0.48, 0.46, 0.5), Color(0.3, 0.3, 0.32, 0.0), -14.0, 2.0))
		var on: bool = lit >= i + 1 or _out[i] > 0.0
		_burn[i] = move_toward(_burn[i], 1.0 if on else 0.0, delta * (1.4 if on else 3.2))


func _seen(b) -> bool:
	return b.game.in_view(b.position) and (b.player_id == b.game.HUMAN or b.game.is_visible_at(b.position))


func _catches(b, i: int) -> void:
	var game = b.game
	if b.player_id == game.HUMAN or game.is_visible_at(b.position):
		game.sfx.play("vigil_fire", b.position, 1.0 + 0.03 * i)
		game._effects.append(BitsFx.burst("dot", b.position + BRAZIERS[i], Vector2.UP, 0.8, 8, 40.0, 1.2, 0.9, PALE, GOLD, -30.0, 2.0))
	if lit >= FIRES:
		if b.player_id == game.HUMAN or game.is_visible_at(b.position):
			game.sfx.play("vigil_ready", b.position)
			game._effects.append(BitsFx.ring(b.position + DAIS, 44.0, GOLD, 1.3))
		if b.player_id == game.HUMAN:
			game.announce("The Argent Vigil is alight. The crown is waiting.", Color(1.0, 0.86, 0.5), 5.0)


## The crown's taken. The fires go out one after another, as he's given their light (paragon.gd CATCH says when).
func take(times: Array) -> void:
	lit = 0.0
	for i in FIRES:
		_out[i] = times[i]


## Drawn over the building, by the building. scale: world px to one of its sprite's.
func draw(b, scale: float) -> void:
	var glow := 0.0
	for i in FIRES:
		glow += _burn[i] / FIRES
	if glow > 0.0:  # firelight on the flagstones
		b.draw_set_transform(DAIS, 0.0, Vector2(1.0, 0.86))
		for i in 6:
			b.draw_circle(Vector2.ZERO, 40.0 - 5.5 * i, Color(1.0, 0.66, 0.28, 0.022 * glow * (0.92 + 0.08 * sin(_time * 5.0 + i))))
		b.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if charged():
		draw_crown(b, DAIS - Vector2(0.0, HANGS + 1.6 * sin(_time * 1.5)), CROWN_WIDE, _time, _burn[FIRES - 1])
	for i in FIRES:
		var k: float = _burn[i]
		if k <= 0.0:
			if i == floori(lit) and lit > 0.0 and lit - i > 0.35:  # the next to catch, smouldering
				b.draw_circle(BRAZIERS[i], 2.4, Color(1.0, 0.45, 0.12, 0.35 * (lit - i) * (0.7 + 0.3 * sin(_time * 7.0))))
			continue
		var f := int(_time * 17.0 + i * 5) % 24
		var size := Vector2(56.0, 88.0) * scale * (1.05 + 0.1 * sin(i * 2.7)) * Vector2(0.5 + 0.5 * k, k)
		var flip := 1.0 if i % 2 == 0 else -1.0
		b.draw_texture_rect_region(FLAME, Rect2(BRAZIERS[i] - Vector2(size.x * 0.5 * flip, size.y * 0.84), Vector2(size.x * flip, size.y)), Rect2((f % 8) * 56.0, (f / 8) * 88.0, 56.0, 88.0), Color(1.0, 1.0, 1.0, minf(k * 1.6, 1.0)))


## The crown by itself, turning, with its own light round it. on: 0 not there to 1.
static func draw_crown(c: CanvasItem, at: Vector2, wide: float, time: float, on: float) -> void:
	if on <= 0.0:
		return
	for i in 7:
		c.draw_circle(at, wide * (0.95 - 0.12 * i), Color(GOLD, 0.045 * on * (0.9 + 0.1 * sin(time * 2.2))))
	var f := int(time * 7.0) % 24
	c.draw_texture_rect_region(CROWN, Rect2(at - Vector2(wide, wide) * 0.5, Vector2(wide, wide)), Rect2((f % 6) * 96.0, (f / 6) * 96.0, 96.0, 96.0), Color(1.0, 1.0, 1.0, on))
	for i in 5:  # specks of it, going up
		var ph := fposmod(time * 0.32 + i * 0.618, 1.0)
		c.draw_circle(at + Vector2(sin(i * 2.4 + ph * 3.0) * wide * 0.42, -wide * (0.1 + 0.75 * ph)), 0.8 * (1.0 - ph) + 0.2, Color(PALE, 0.8 * on * sin(ph * PI)))
