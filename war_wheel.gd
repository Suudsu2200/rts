extends RefCounted
## A Gorewheel at speed: the rules of it. (How it looks and sounds is in unit_feel.gd.)
##
## Like a Centaur it does extra damage with a blow struck at the end of a run (charge_bonus, charge_time).
## Unlike a Centaur it doesn't stop. It goes over whoever it hit and rolls on in a straight line for
## overrun_time s, straight through anyone standing there, and every ground foe it crosses takes `overrun`
## damage, once. Nothing the player says will turn it until it's done. A wall, a cliff or a building stops it
## dead; so does being stunned or held by roots. That leaves it well past its target and still moving, so
## left to itself it comes round for another pass.
##
## It all runs on the logic step, and nothing here is random but the drawing, so every player's game does the
## same thing.

var u                          # the unit
var left := 0.0                # s of rolling on left
var _dir := Vector2.RIGHT
var _crossed := []             # who it has hit this time, by instance id


static func make(unit):
	if not unit._tdef.has("overrun"):
		return null
	var w = new()
	w.u = unit
	return w


func rolling() -> bool:
	return left > 0.0


## Its charge has just landed on `target`: over it goes.
func roll_on(target) -> void:
	left = u._tdef.overrun_time
	_dir = (target.position - u.position).normalized() if target.position != u.position else u._facing
	_crossed = [target.get_instance_id()]
	u.phasing = true  # through the crowd, and nobody shoves it (main.gd's _separate_all)


## One logic step. True while it's rolling on, when it does nothing else.
func tick(delta: float) -> bool:
	if left <= 0.0:
		return false
	left -= delta
	var pace: float = u.speed * float(u._tdef.overrun_speed)
	var next: Vector2 = u.position + _dir * pace * delta
	if left <= 0.0 or u._stunned > 0.0 or u._held > 0.0 or u.game.terrain.is_solid_at(next + _dir * u.radius):
		if left > 0.0 and u._feel != null and u._stunned <= 0.0:
			u._feel.crashed(_dir)
		left = 0.0
		u.phasing = u._tdef.get("phasing", false)
		return false
	u.position = next
	u._facing = _dir
	u._moved = true
	u._speed = pace
	for o in u.game.units_near(u.position, u.radius + 24.0):
		if o.player_id == u.player_id or o.dead or o.flying or _crossed.has(o.get_instance_id()):
			continue
		if o.position.distance_to(u.position) > u.radius + o.radius * 0.7:
			continue
		_crossed.append(o.get_instance_id())
		o.take_damage(u._tdef.overrun, u.player_id)
		if o.dead:
			u.kills += 1
		elif u._feel != null:  # knocked to whichever side it was already on
			o.jolt(_dir.orthogonal() * (9.0 if _dir.orthogonal().dot(o.position - u.position) >= 0.0 else -9.0) + _dir * 6.0)
		if u._feel != null:
			u._feel.crossed(o)
	return true
