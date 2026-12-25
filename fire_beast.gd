extends RefCounted
## A Salamander's fire: the rules of it, and how it's drawn.
##
## Its breath (shot_style "breath") is a stream, not a shot. It pours for breath_time s from the moment
## it "fires", in breath_pulses pulses that add up to its damage, and follows its target. Anything hostile
## standing in the stream on the way there, or just behind, is burned too: half the damage, and alight.
## Moving, or being stunned, cuts it off.
##
## Its ability is Firewake (UnitTypes.ABILITIES.firewake): for `time` s it goes `speed` faster and leaves
## the ground burning behind it. Where the fire goes is up to whoever is steering.
##   On foot  the fire is laid under it. It's fireborn: it can't be set alight, and standing in burning
##            ground, anyone's, mends it. So it holds a gap by lying down in it.
##   Winged   the fire is dropped, lands a moment later and spreads wider: a bombing run. It's no use to
##            the Salamander itself up there.
##
## Everything runs on the logic step and nothing here is random except the drawing, so every player's
## game does the same thing.
##
## The fire is drawn on the ground, under everyone's feet (main.gd bloom_layer): only a thin bright core
## of the breath, and sparks, are ever drawn over a unit.

const UnitTypes = preload("res://unit_types.gd")
const FeatsFx = preload("res://feats_fx.gd")

const MOUTH := Vector3(1.24, 0.0, -0.56)  # where its mouth is as it breathes (feats_fx.gd on_model)
const PATCH_GAP := 17.0                   # px of travel from one patch of a wake to the next
const DROP_TIME := 0.35                   # s fire from the air takes to land
const FLAT := 0.55
const HOT := Color(1.0, 0.92, 0.62)
const MID := Color(1.0, 0.5, 0.1)
const COOL := Color(0.78, 0.13, 0.02)

var u                    # the unit
var wake := 0.0          # s of Firewake left
var _prey = null         # what it's breathing on
var _left := 0.0         # s of breath left
var _pulse := 0          # pulses done
var _last := Vector2.ZERO   # where the last patch was laid
var _reach := 0.0        # how far the stream has got, px (drawing only)
var _aim := Vector2.ZERO    # where it's pointed, following its prey


static func make(unit):
	if not unit._tdef.has("breath_time"):
		return null
	var b = new()
	b.u = unit
	return b


func breathing() -> bool:
	return _left > 0.0 and u._stunned <= 0.0


## It opens its mouth at `target`.
func breathe(target) -> void:
	_prey = target
	_left = u._tdef.breath_time
	_pulse = 0
	_reach = 0.0
	_aim = _point_on(target)


func _point_on(target) -> Vector2:
	if target.is_building:
		return u.position + (target.position - u.position).limit_length(u.gap_to(target) + u.radius + 8.0)
	return target.position


## Its breath, its wake and its hide, every logic step (after it has moved).
func tick(delta: float) -> void:
	_breath_tick(delta)
	if wake > 0.0:
		wake = maxf(wake - delta, 0.0)
		if u.position.distance_to(_last) >= PATCH_GAP:
			_lay(u.position)
	if not u.flying and u.hp < u.max_hp and in_fire():
		u.hp = minf(u.hp + float(u._tdef.fire_mend) * delta, u.max_hp)


func _breath_tick(delta: float) -> void:
	if _left <= 0.0:
		return
	if u._moved or u._attack_age > float(u._tdef.breath_time) + 0.1 or not u.game.is_valid_target(_prey):  # (its age runs on while it's stunned)
		_left = 0.0
		return
	var t: Dictionary = u._tdef
	_left = maxf(_left - delta, 0.0)
	_aim = _point_on(_prey)
	if _aim != u.position:
		u._facing = (_aim - u.position).normalized()
	_reach = minf(_reach + delta * 620.0, u.position.distance_to(_aim) + 14.0)
	var done: float = 1.0 - _left / float(t.breath_time)
	while _pulse < int(t.breath_pulses) and done >= (_pulse + 0.5) / float(t.breath_pulses):
		_pulse += 1
		_burn_along()
		if not u.game.is_valid_target(_prey):
			return


## One pulse: the prey takes its share of the damage in full; other foes in the stream, half.
func _burn_along() -> void:
	var t: Dictionary = u._tdef
	var from: Vector2 = u.position
	var way: Vector2 = _aim - from
	var long: float = way.length() + 14.0
	way = way.normalized()
	var high: bool = not _prey.is_building and _prey.flying
	for o in u.game.units_near(from + way * long * 0.5, long * 0.5 + 30.0):
		if o == _prey or o.player_id == u.player_id or o.dead or o.flying != high:
			continue
		var ahead: float = (o.position - from).dot(way)
		if ahead < 0.0 or ahead > long:
			continue
		var wide: float = lerpf(4.0, float(t.breath_width), ahead / long)
		if absf((o.position - from).dot(way.orthogonal())) <= wide + o.radius * 0.6:
			_scorch(o, 0.5)
	_scorch(_prey, 1.0)


## Armor counts once against the whole breath, not against every pulse of it.
func _scorch(o, share: float) -> void:
	var t: Dictionary = u._tdef
	var armor: float = o.armor
	var pulse: float = maxf(u.attack_damage(o) - armor, 1.0) / float(t.breath_pulses) * share
	if not o.is_building:
		o.ignite(t.burn_dps, t.burn_time, u.player_id)
	o.take_damage(pulse + armor, u.player_id)
	if o.dead and not o.is_building:
		u.kills += 1


# --- Firewake -----------------------------------------------------------------------------------

func start_wake() -> void:
	if not u.ability_ready():
		return
	var ab: Dictionary = UnitTypes.ABILITIES.firewake
	u.ability_cd = ab.cooldown
	wake = ab.time
	_lay(u.position)
	if u.player_id == u.game.HUMAN or u.game.is_visible_at(u.position):
		u.game.sfx.play("firewake", u.position)


func _lay(at: Vector2) -> void:
	_last = at
	var ab: Dictionary = UnitTypes.ABILITIES.firewake
	u.game._effects.append({"kind": "hellfire", "pos": at, "radius": ab.air_radius if u.flying else ab.radius, "owner": u.player_id, "type": u.type_id,
			"tick": 0.0, "seed": fposmod(at.x * 0.37 + at.y * 0.73, 100.0), "low": true, "dropped": u.flying,
			"t": -DROP_TIME if u.flying else 0.0, "dur": ab.burn})


## Whether it's standing in burning ground, whoever lit it.
func in_fire() -> bool:
	for e in u.game._effects:
		if e.kind == "hellfire" and e.t >= 0.0 and u.position.distance_to(e.pos) <= e.radius + u.radius * 0.5:
			return true
	return false


# --- Drawing --------------------------------------------------------------------------------------

## The stream as it lies along the ground, drawn under everyone (c: main.gd's bloom_layer).
func draw_ground(c: CanvasItem) -> void:
	if wake > 0.0 and not u.flying:
		var glow := minf(wake, 1.0)
		for i in 3:
			_disc(c, u.position + Vector2(0.0, u.radius * 0.5), u.radius * 2.1 * (1.0 - 0.28 * i), Color(MID, 0.09 * glow))
	if not breathing():
		return
	var from: Vector2 = u.position + FeatsFx.on_model(u, MOUTH)  # (on foot its jaws are all but on the ground)
	var way: Vector2 = _aim + Vector2(0.0, 5.0) - from
	var long: float = clampf(_reach - u.radius * 1.8, 0.0, way.length() + 14.0)
	if long < 4.0:
		return
	way = way.normalized()
	var fade := _strength()
	var clock: float = u._cast_clock
	for i in 7:  # the ground lit up by it
		var f := (i + 0.5) / 7.0
		_disc(c, from + way * long * f, 7.0 + 11.0 * f, Color(MID, 0.10 * fade))
	if not u.flying:  # (from the air it's drawn coming down: draw_over)
		_tongues(c, from, way * long, 40, clock, fade, 1.0)
	_disc(c, from + way * long, 17.0, Color(HOT, 0.12 * fade))


## Its body's own share: the root of the flame at its lips, a thin bright core, and sparks. body: where
## its body is drawn, from its position.
func draw_over(body: Vector2) -> void:
	if wake > 0.0:
		var glow := minf(wake, 1.0)
		for i in 9:
			var ph := fposmod(u._cast_clock * 1.5 + i * 0.618, 1.0)
			var a := i * 2.4
			var at := body + Vector2(cos(a) * u.radius * 1.2, sin(a) * u.radius * 0.6 - 2.0 - 16.0 * ph) - u._facing * 12.0 * ph
			u.draw_circle(at, 1.9 * (1.0 - ph) + 0.4, Color(HOT.lerp(COOL, ph), 0.75 * glow * sin(ph * PI)))
	if not breathing():
		return
	var lips := body + FeatsFx.on_model(u, MOUTH)
	var to: Vector2 = _aim + Vector2(0.0, 5.0) - u.position
	if not _prey_low():
		to.y -= u.FLY_LIFT * 0.8
	var way := to - lips
	var long := clampf(_reach - u.radius * 1.8, 0.0, way.length() + 6.0)
	way = way.normalized()
	var fade := _strength()
	for i in 3:
		u.draw_circle(lips, 5.5 * (1.0 - 0.28 * i), Color(HOT, 0.3 * fade))
	if u.flying or not _prey_low():
		_tongues(u, lips, way * long, 26, u._cast_clock, fade * 0.7, 0.75)
	for i in 9:  # the core: brightest at the lips and gone before it gets there
		var f0 := i / 9.0
		var f1 := (i + 1) / 9.0
		var sway: Vector2 = way.orthogonal() * sin(f1 * 9.0 - u._cast_clock * 34.0) * 1.6 * f1
		u.draw_line(lips + way * long * 0.7 * f0, lips + way * long * 0.7 * f1 + sway, Color(HOT, 0.75 * fade * (1.0 - f1)), 3.2 * (1.0 - 0.6 * f1))
	for i in 7:
		var ph := fposmod(u._cast_clock * 2.7 + i * 0.618, 1.0)
		var at := lips + way * long * ph + way.orthogonal() * sin(i * 2.7) * 13.0 * ph - Vector2(0.0, 12.0 * ph * ph)
		u.draw_circle(at, 0.9, Color(HOT, 0.9 * fade * (1.0 - ph)))


func _prey_low() -> bool:
	return not u.game.is_valid_target(_prey) or _prey.is_building or not _prey.flying


## It comes on at once and gutters out at the end.
func _strength() -> float:
	return clampf(_left / 0.18, 0.0, 1.0)


## Fire pouring from `from` along `way`: small tongues, each born white, widening and reddening as it
## goes, none of them solid.
static func _tongues(c: CanvasItem, from: Vector2, way: Vector2, count: int, clock: float, alpha: float, size: float) -> void:
	var along := way.normalized()
	var side := along.orthogonal()
	for i in count:
		var ph := fposmod(clock * 3.4 + i * 0.618034, 1.0)
		var off := sin(i * 12.9898) * (0.6 + 8.5 * ph) * size + sin(clock * 11.0 + i) * 2.0 * ph
		var at := from + way * ph + side * off
		var color := HOT.lerp(MID, minf(ph * 2.2, 1.0)).lerp(COOL, maxf(ph - 0.45, 0.0) * 1.6)
		var r := (1.8 + 6.4 * ph) * size
		var a := 0.3 * alpha * (1.0 - ph * ph)
		var back := along * r  # drawn out along the stream, thinner behind
		c.draw_circle(at, r, Color(color, a))
		c.draw_circle(at - back, r * 0.72, Color(color, a))
		c.draw_circle(at - back * 1.9, r * 0.42, Color(color.lightened(0.3), a * 1.3))


static func _disc(c: CanvasItem, at: Vector2, r: float, color: Color) -> void:
	c.draw_set_transform(at, 0.0, Vector2(1.0, FLAT))
	c.draw_circle(Vector2.ZERO, r, color)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## A patch of a wake (one of main.gd's "hellfire" effects marked "low"): scorched earth, embers, and
## flames that come no higher than a knee, all under everyone's feet.
static func draw_patch(c: CanvasItem, e: Dictionary) -> void:
	var now := Time.get_ticks_msec() * 0.001 + float(e.seed)
	if e.t < 0.0:  # still falling
		var f: float = 1.0 + e.t / DROP_TIME
		var at: Vector2 = e.pos - Vector2(0.0, 26.0 * (1.0 - f * f))
		c.draw_circle(at, 4.0, Color(MID, 0.5))
		c.draw_circle(at, 2.2, Color(HOT, 0.9))
		_disc(c, e.pos, float(e.radius) * f, Color(COOL, 0.12 * f))
		return
	var a := clampf(e.t / 0.15, 0.0, 1.0) * clampf((e.dur - e.t) / 1.0, 0.0, 1.0)
	var r: float = e.radius
	_disc(c, e.pos, r * 1.05, Color(0.05, 0.03, 0.025, 0.1 * a))
	_disc(c, e.pos, r * 0.85, Color(0.05, 0.03, 0.025, 0.14 * a))
	_disc(c, e.pos, r * 0.8, Color(COOL, (0.17 + 0.05 * sin(now * 5.0)) * a))
	_disc(c, e.pos, r * 0.45, Color(MID, 0.16 * a))
	for i in 7:
		var ang := float(e.seed) + i * 2.4
		var rr := r * 0.85 * sqrt(fposmod(i * 0.618 + 0.13, 1.0))
		var foot: Vector2 = e.pos + Vector2(cos(ang), sin(ang) * FLAT) * rr
		var life := fposmod(now * (1.3 + 0.3 * (i % 3)) + i * 0.37, 1.0)
		var tall := (4.0 + 3.0 * fposmod(i * 0.37, 1.0) + 6.0 * sin(life * PI)) * a
		var w := (2.2 + 1.0 * fposmod(i * 0.71, 1.0)) * a
		if tall < 1.5 or w < 0.6:
			continue
		var sway := sin(now * 6.0 + i)
		_lick(c, foot, w * 1.5, tall * 1.12, sway * 2.2, Color(COOL, 0.35))
		_lick(c, foot, w, tall, sway * 2.0, Color(MID, 0.62))
		_lick(c, foot, w * 0.5, tall * 0.58, sway * 1.2, Color(HOT, 0.75))


## One lick of flame: round at the foot, bending over to a point.
static func _lick(c: CanvasItem, foot: Vector2, w: float, tall: float, lean: float, color: Color) -> void:
	c.draw_colored_polygon(PackedVector2Array([foot + Vector2(-w * 0.55, 0.9), foot + Vector2(-w, -tall * 0.2), foot + Vector2(-w * 0.55 + lean * 0.25, -tall * 0.55), foot + Vector2(lean, -tall),
			foot + Vector2(w * 0.6 + lean * 0.2, -tall * 0.5), foot + Vector2(w, -tall * 0.18), foot + Vector2(w * 0.55, 0.9)]), color)
