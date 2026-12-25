extends RefCounted
## A Wildfire's two rules: how hot it is, and what happens when its irons go. (How it looks is in unit_feel.gd.)
##
##   Stoked      every throw makes it hotter, up to HOTTEST steps, and every step makes it throw `stoke`
##               faster. Left alone it cools a step at a time.
##   Unchained   when it would die, or when it's told to (UnitTypes.ABILITIES.immolate), its irons burst
##               instead: the pieces hurt every foe within shrapnel_radius, and for rush_time s it's loose. It runs
##               for the nearest foe and goes up with it (unit.gd _rush_tick, main.gd wildfire_burst), and the
##               hotter it was the bigger the blast. Killed while it's loose, it only gutters out.
##
## It runs on the logic step and nothing here is random but the drawing.

const HOTTEST := 5
const COOLS := 2.5      # s without a throw before it starts to cool
const STEP := 0.8       # s for each step after that

var u              # the unit
var heat := 0
var _since := 0.0


static func make(unit):
	if not unit._tdef.has("stoke"):
		return null
	var f = new()
	f.u = unit
	return f


func tick(delta: float) -> void:
	_since += delta
	if heat > 0 and _since >= COOLS + STEP:
		_since = COOLS
		heat -= 1


func thrown() -> void:
	heat = mini(heat + 1, HOTTEST)
	_since = 0.0


## How many times as fast it attacks.
func haste() -> float:
	return 1.0 + float(u._tdef.stoke) * heat


func blast() -> float:
	return float(u._tdef.blast) + float(u._tdef.blast_stoke) * heat


## The irons go: whoever is close gets the pieces.
func burst_irons() -> void:
	var reach: float = u._tdef.shrapnel_radius
	for o in u.game.units_near(u.position, reach + 24.0):
		if o.player_id == u.player_id or o.dead or o.position.distance_to(u.position) > reach + o.radius:
			continue
		o.take_damage(u._tdef.shrapnel, u.player_id)
		if o.dead:
			u.kills += 1
		else:
			o.jolt((o.position - u.position).normalized() * 9.0)
