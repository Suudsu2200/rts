extends RefCounted
## The Seraphim's Descend (UnitTypes.ABILITIES.descend). It goes once, and it doesn't come back from it.
##
##   Up       it climbs where it is, and turns its sword on the spot it's been sent to
##   Down     straight at it, on a slant, however far off it is (within range)
##   Lands    everyone on the ground within `radius` is hurt and stunned
##   Kneels   its wings burn away
##   Rises    as a Descended ("becomes" in unit_types.gd): on foot from then on, with what health it has left, its kills and its
##            supply. Its sword throws fire.
## From the climb till it's up again it takes no orders; what it's told meanwhile it does afterwards. In the air it can only be hit
## by what can hit flyers; once it's landed, by anybody.
##
## On the logic step; nothing random. How it looks is the "seraphim_dive" sheet (art/blender/seraphim.py), played by frame() here.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")

const UP := 0.5              # s
const PACE := 780.0          # px/s, coming down
const LEAST := 0.2           # s that takes, at least
const KNEELS := 1.5          # s its wings take to burn
const RISES := 0.5
const HIGH := 54.0           # px it climbs, over where it flies
const ARGENT := Color(0.62, 0.77, 1.0)
const PALE := Color(0.92, 0.96, 1.0)

var u
var t := -1.0                # s into it, or -1
var fall := 0.4              # s this one takes to come down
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


func landed() -> bool:
	return t >= UP + fall


func descend(at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.descend
	_from = u.position
	_to = u.game.terrain.nearest_open(u.position + (at - u.position).limit_length(ab.range))
	u._cast_t = -1.0
	u.order = u.Order.IDLE  # (whatever it's told from here on, it does when it's up again)
	u.target = null
	fall = maxf(_to.distance_to(_from) / PACE, LEAST)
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
		return true
	if before < UP and _heard():
		u.game.sfx.play("seraph_dives", u.position)
	if t < UP + fall:
		u.position = _from.lerp(_to, (t - UP) / fall)
		if u.game.in_view(u.position) and _heard():  # what it leaves on the air
			u.game._effects.append(BitsFx.burst("dot", u.position - Vector2(0.0, u.FLY_LIFT + height()), (_from - _to).normalized(), 0.5, 3, 60.0, 1.8, 0.5, PALE, ARGENT, -20.0, 6.0))
		return true
	u.position = _to
	if before < UP + fall:
		u.flying = false
		u.z_index = 0
		_land()
	if t >= UP + fall + KNEELS + RISES:
		_become()
		return false
	return true


## How much higher than it flies it's drawn, px (less than none: lower).
func height() -> float:
	if t < 0.0 or landed():
		return 0.0
	if t < UP:
		return HIGH * smoothstep(0.0, 1.0, t / UP)
	return lerpf(HIGH, -u.FLY_LIFT, (t - UP) / fall)


## Which frame of the sheet.
func frame() -> int:
	if t < UP:
		return mini(int(t / UP * 4.0), 3)
	if not landed():
		return 4 + int((t - UP) * 14.0) % 3
	var s := t - UP - fall
	if s < KNEELS:
		return 7 if s < 0.35 else 8 + mini(int((s - 0.35) / (KNEELS - 0.35) * 5.0), 4)
	return 13 + mini(int((s - KNEELS) / RISES * 3.0), 2)


func _heard() -> bool:
	return u.player_id == u.game.HUMAN or u.game.is_visible_at(u.position)


func _land() -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.descend
	var game = u.game
	var way: Vector2 = (_to - _from).normalized()
	for o in game.units_near(_to, ab.radius + 24.0):
		if o.player_id == u.player_id or o.dead or o.flying or o.position.distance_to(_to) > ab.radius + o.radius * 0.5:
			continue
		o.hitstop(((o.position - _to).normalized() + way * 0.6).normalized() * 20.0)
		o.take_damage(ab.damage, u.player_id)
		if o.dead:
			u.kills += 1
		else:
			o.stun(ab.stun)
	if not _heard():
		return
	var feet: Vector2 = _to + Vector2(0.0, 12.0)
	game.sfx.play("seraph_lands", _to)
	game._shake_at(_to, 0.85)
	game._effects.append({"kind": "argent", "what": "flash", "pos": _to, "size": ab.radius * 1.1, "owner": u.player_id, "t": 0.0, "dur": 0.4})
	game._effects.append({"kind": "argent", "what": "cracks", "pos": feet, "size": ab.radius * 1.05, "seed": _to.x + _to.y, "owner": u.player_id, "t": 0.0, "dur": 2.2})
	game._effects.append(BitsFx.ring(feet, ab.radius * 1.25, PALE, 0.55))
	game._effects.append(BitsFx.burst("dot", _to, (way + Vector2.UP).normalized(), 0.9, 30, 300.0, 1.7, 0.7, PALE, ARGENT, 340.0))
	game._effects.append(FeatsFx.gust(feet, ab.radius * 1.1, 20))
	for i in 3:  # its wings, going
		var ash := BitsFx.burst("dot", _to - Vector2(0.0, 22.0), Vector2.UP, 1.1, 14, 60.0, 1.7, 1.3, PALE, ARGENT, -46.0, 20.0)
		ash.t = -0.4 - 0.35 * i
		game._effects.append(ash)


func _become() -> void:
	var left: float = u.hp / u.max_hp
	var kept: int = u.supply
	u.set_type(u._tdef.becomes)
	u.supply = kept
	u.variant = ""
	u.hp = u.max_hp * left
	for id in u.game.players[u.player_id].upgrades:
		u.apply_upgrade(id)
