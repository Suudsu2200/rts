extends RefCounted
## The Seraphim's Descend (UnitTypes.ABILITIES.descend): it goes up over the spot it's sent to, turns its sword over, and comes
## straight down on it. Everyone on the ground within `radius` is hurt and stunned. Then it's on one knee among them for DOWN s:
## on the ground, for every rule, so anybody can get at it; and it goes up again.
##
## On the logic step; nothing random. How it looks is the "seraphim_dive" sheet (art/blender/seraphim.py), played by frame() here.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")

const UP := 0.6              # s going over there, and up
const FALL := 0.16           # s coming down
const DOWN := 0.95           # s on the ground
const RISE := 0.45           # s getting up off it
const HIGH := 58.0           # px it goes up, over where it flies
const ARGENT := Color(0.62, 0.77, 1.0)
const PALE := Color(0.92, 0.96, 1.0)

var u
var t := -1.0                # s into it, or -1
var _from := Vector2.ZERO
var _to := Vector2.ZERO


static func make(unit):
	if unit.type_id != "seraphim":
		return null
	var s = new()
	s.u = unit
	return s


func busy() -> bool:
	return t >= 0.0


func descend(at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.descend
	_from = u.position
	_to = u.game.terrain.nearest_open(u.position + (at - u.position).limit_length(ab.range))
	t = 0.0
	if _to.distance_to(_from) > 1.0:
		u._facing = (_to - _from).normalized()
	if _heard():
		u.game.sfx.play("seraph_rise", u.position)


## One logic step. True while it's at it.
func tick(delta: float) -> bool:
	if t < 0.0:
		return false
	var before := t
	t += delta
	if t < UP:
		var k := t / UP
		u.position = _from.lerp(_to, k * k * (3.0 - 2.0 * k))
	else:
		u.position = _to
	if before < UP + FALL and t >= UP + FALL:
		u.flying = false
		_land()
	if t >= UP + FALL + DOWN + RISE:
		t = -1.0
		u.flying = true
		return false
	return true


## How much higher than it flies it's drawn, px (less than none: lower).
func height() -> float:
	if t < 0.0:
		return 0.0
	if t < UP:
		return HIGH * smoothstep(0.0, 0.8, t / UP)
	if t < UP + FALL:
		var k := (t - UP) / FALL
		return lerpf(HIGH, -u.FLY_LIFT, k * k)
	if t < UP + FALL + DOWN:
		return 0.0  # (it isn't flying)
	return u.FLY_LIFT * smoothstep(0.0, 1.0, (t - UP - FALL - DOWN) / RISE)


## Which frame of the sheet.
func frame() -> int:
	if t < UP:
		return mini(int(t / UP * 5.0), 3)
	if t < UP + FALL:
		return 4 + mini(int((t - UP) / FALL * 3.0), 2)
	if t < UP + FALL + DOWN:
		var s := t - UP - FALL
		return 7 if s < 0.1 else (8 if s < 0.2 else (9 if s < 0.32 else 10))
	return 11 + mini(int((t - UP - FALL - DOWN) / RISE * 5.0), 4)


func _heard() -> bool:
	return u.player_id == u.game.HUMAN or u.game.is_visible_at(u.position)


func _land() -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.descend
	var game = u.game
	for o in game.units_near(_to, ab.radius + 24.0):
		if o.player_id == u.player_id or o.dead or o.flying or o.position.distance_to(_to) > ab.radius + o.radius * 0.5:
			continue
		o.hitstop((o.position - _to).normalized() * 16.0)
		o.take_damage(ab.damage, u.player_id)
		if o.dead:
			u.kills += 1
		else:
			o.stun(ab.stun)
	if not _heard():
		return
	var feet: Vector2 = _to + Vector2(0.0, 12.0)
	game.sfx.play("seraph_lands", _to)
	game._shake_at(_to, 0.6)
	game._effects.append({"kind": "argent", "what": "flash", "pos": _to, "size": ab.radius * 1.1, "owner": u.player_id, "t": 0.0, "dur": 0.4})
	game._effects.append({"kind": "argent", "what": "cracks", "pos": feet, "size": ab.radius * 1.05, "seed": _to.x + _to.y, "owner": u.player_id, "t": 0.0, "dur": 1.6})
	game._effects.append(BitsFx.ring(feet, ab.radius * 1.2, PALE, 0.55))
	game._effects.append(BitsFx.burst("dot", _to, Vector2.UP, 1.4, 22, 240.0, 1.6, 0.7, PALE, ARGENT, 340.0))
	game._effects.append(FeatsFx.gust(feet, ab.radius, 18))
	game._effects.append(FeatsFx.feathers(_to - Vector2(0.0, 24.0), 7, 30.0, u.color))
