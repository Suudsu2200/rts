extends RefCounted
## A Bulwark Bear's two rules: whom he's looking after, and Stand Fast. (How he looks is in unit_feel.gd.)
##
##   Guard        any of his player's other units within guard_radius of him has `guard` of whatever hurts it taken by
##                him instead, through his own armor. Bears don't guard bears, and two of them don't guard you twice.
##   Stand Fast   (UnitTypes.ABILITIES.stand_fast) he rears up and roars, standing where he is while he does; then
##                for `time` s he guards everyone within `radius`, and takes `guard` of it.
##
## He finds out who's beside him every LOOK s and marks them; a mark lasts a little longer than that (Unit.guarded),
## so being hit costs no search. It runs on the logic step and nothing here is random but the drawing.

const UnitTypes = preload("res://unit_types.gd")

const LOOK := 0.2
const MARK := 0.3

var u                    # the bear
var fast := 0.0          # s of Stand Fast left
var roaring := 0.0       # s of the roar left
var _look := 0.0


static func make(unit):
	if not unit._tdef.has("guard"):
		return null
	var w = new()
	w.u = unit
	return w


func reach() -> float:
	return UnitTypes.ABILITIES.stand_fast.radius if fast > 0.0 else u._tdef.guard_radius


func cover() -> float:
	return UnitTypes.ABILITIES.stand_fast.guard if fast > 0.0 else u._tdef.guard


## One logic step. True while he's roaring, when he does nothing else.
func tick(delta: float) -> bool:
	fast = maxf(fast - delta, 0.0)
	_look -= delta
	if _look <= 0.0:
		_look = LOOK
		for o in u.game.units_near(u.position, reach()):
			if o == u or o.player_id != u.player_id or o.dead or o._bulwark != null or o.position.distance_to(u.position) > reach():
				continue
			if o.guarded > MARK - LOOK and o.guarded_by != u and is_instance_valid(o.guarded_by) and not o.guarded_by.dead:
				continue  # somebody has him already
			o.guarded_by = u
			o.guarded = MARK
	if roaring <= 0.0:
		return false
	roaring -= delta
	return u._stunned <= 0.0


func stand_fast() -> void:
	if not u.ability_ready():
		return
	var ab: Dictionary = UnitTypes.ABILITIES.stand_fast
	u.ability_cd = ab.cooldown
	fast = ab.time
	roaring = ab.roar
	_look = 0.0
	if u._feel != null:
		u._feel.roared()


## `victim`, whom a bear is guarding, is about to be hurt: the bear takes his share, and what's left comes back.
static func share(victim, amount: float, attacker_id: int) -> float:
	var bear = victim.guarded_by
	if not is_instance_valid(bear) or bear.dead or bear._bulwark == null:
		return amount
	var part: float = amount * bear._bulwark.cover()
	if bear._feel != null:
		bear._feel.covered(victim)
	bear.take_damage(part, attacker_id)
	return amount - part

