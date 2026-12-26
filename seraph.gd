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
## And the fire on its sword, on the ground or off it: draw_fire().
##
## On the logic step; nothing random. How it looks is the "seraphim_dive" sheet (art/blender/seraphim.py), played by frame() here.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")
const Blade = preload("res://assets/units/seraph_blade.gd")

const UP := 0.5              # s
const PACE := 780.0          # px/s, coming down
const LEAST := 0.2           # s that takes, at least
const KNEELS := 0.55         # s its wings take to burn
const RISES := 0.3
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
		return mini(int(t / UP * 6.0), 5)
	if not landed():
		return 6 + int((t - UP) * 14.0) % 3
	var s := t - UP - fall
	if s < KNEELS:
		return 9 if s < 0.12 else 10 + mini(int((s - 0.12) / (KNEELS - 0.12) * 7.0), 6)
	return 17 + mini(int((s - KNEELS) / RISES * 5.0), 4)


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
		ash.t = -0.12 - 0.15 * i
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


# --- The fire on its sword --------------------------------------------------------------

## Where the sword is in a frame of one of its sheets, px from the middle of the picture: [guard, point]. fwd is the way the
## picture faces.
static func blade(type: String, r: float, facing: Vector2, sheet: String, phase: float) -> Array:
	var t: Dictionary = UnitTypes.TYPES[type]
	var frames: Array = Blade.AT[type].get(sheet, Blade.AT[type][""])
	var at: Array = frames[clampi(int(phase * frames.size()), 0, frames.size() - 1)]
	var dirs: int = t.get(sheet + "_dirs", UnitTypes.SPRITE_DIRS)
	var fwd := Vector2.from_angle(UnitTypes.sprite_frame(facing, dirs) * TAU / dirs)
	var px: float = r * 6.4 * float(t.sprite_scale) / float(t.span)
	var out := []
	for p in at:
		var g: Vector2 = fwd * p.x + fwd.orthogonal() * p.y
		out.append(Vector2(g.x, g.y * 0.82 - p.z * 0.57) * px)
	return out


## Flames coming off it, from `a` (the guard) to `b` (the point): they start along its edges, let go, and go up. drift: which way the
## air's going past, px/s. power: 1 as it carries it, more as it swings.
static func draw_fire(c: CanvasItem, a: Vector2, b: Vector2, clock: float, power: float, drift := Vector2.ZERO) -> void:
	var long := a.distance_to(b)
	if power <= 0.02 or long < 2.0:
		return
	var way := (b - a) / long
	var side := way.orthogonal()
	var n := clampi(int(long * 0.7), 8, 28)
	var seen := 1.0 - 0.5 * pow(absf(way.y), 3.0)  # held upright, it'd hide the blade
	for i in n:
		var rate := 1.5 + 0.4 * (i % 3)
		var turn := clock * rate + i * 0.618
		var age := fposmod(turn, 1.0)
		var along := fposmod(i * 0.381966 + floorf(turn) * 0.27, 1.0)      # somewhere else each time
		var edge := 1.0 if (i + int(floorf(turn))) % 2 == 0 else -1.0
		var from: Vector2 = a.lerp(b, 0.04 + 0.96 * along) + side * edge * 0.9
		var at: Vector2 = from + side * edge * 1.8 * age + Vector2(0.0, -9.0 * age * age * power) + drift * age / rate
		var hue := Color.WHITE.lerp(ARGENT, minf(age * 2.0, 1.0)).lerp(Color(0.28, 0.45, 1.0), maxf(age * 1.8 - 0.8, 0.0))
		var tall := (5.0 + 5.0 * sin(minf(age * 1.6, 1.0) * PI * 0.5)) * power * (1.0 - 0.55 * age)
		var lean: Vector2 = Vector2(2.2 * sin(turn * 6.0 + i * 2.4), -tall) + drift.limit_length(60.0) * 0.07 + way * 1.5
		_tongue(c, at, lean, 1.35 * power * (1.0 - age * age), 1.6 * sin(turn * 7.0 + i), Color(hue, 0.78 * seen * minf(age * 9.0 + 0.3, 1.0) * (1.0 - age * age)))
	for i in 5:  # and a few sparks that get further
		var turn := clock * 0.8 + i * 0.618
		var age := fposmod(turn, 1.0)
		var from: Vector2 = a.lerp(b, fposmod(i * 0.73 + floorf(turn) * 0.41, 1.0))
		c.draw_circle(from + Vector2(5.0 * sin(turn * 4.0 + i * 2.0), -27.0 * age * power) + drift * age, 0.9 * (1.0 - age) + 0.2, Color(PALE, 0.9 * sin(age * PI)))


## One lick of flame: from a point, wider, and drawn out to a point again that's blown to one side.
static func _tongue(c: CanvasItem, at: Vector2, up: Vector2, wide: float, sway: float, color: Color) -> void:
	if wide < 0.2 or up.length_squared() < 1.0:
		return
	var side := up.orthogonal().normalized()
	var left := PackedVector2Array([at])
	var right := PackedVector2Array()
	for q in [[0.18, 0.85], [0.36, 1.0], [0.56, 0.66], [0.78, 0.3]]:
		var mid: Vector2 = at + up * q[0] + side * sway * sin(q[0] * 5.0) * q[0]
		left.append(mid + side * wide * q[1])
		right.append(mid - side * wide * q[1])
	left.append(at + up + side * sway * sin(5.0))
	right.reverse()
	left.append_array(right)
	c.draw_colored_polygon(left, color)


## On a Seraphim, or a Descended (unit_feel.gd draw_over). body: where the middle of its picture is, before motion has leaned it.
static func draw_on(u, body: Vector2, motion: Array, foot: float) -> void:
	var anim: Array = u._anim_state() if u._freeze <= 0.0 else u._freeze_anim
	var ends := blade(u.type_id, u.radius, u._facing if u._freeze <= 0.0 else u._freeze_facing, anim[0], anim[1])
	var feet := Vector2(0.0, foot)
	for i in 2:
		ends[i] = body + feet + ((ends[i] - feet) * motion[2]).rotated(motion[1])
	var power := 1.0 + 0.7 * exp(-u._attack_age * 4.0)
	var drift := Vector2.ZERO
	if u._seraph != null and u._seraph.busy():
		power = 1.5
		if u._seraph.t > u._seraph.UP and not u._seraph.landed():
			drift = (u._seraph._from - u._seraph._to).normalized() * 90.0 + Vector2(0.0, -40.0)
	elif u._moved:
		drift = u._facing * -26.0
	draw_fire(u, ends[0], ends[1], u._cast_clock + u._hover_phase, power, drift)


## The same for one that's been killed (falls.gd): it burns on a while where it's stuck in the ground, and goes out.
static func dying(u, f: Dictionary, lift: float) -> Dictionary:
	return {"kind": "argent", "what": "blade", "pos": u.position, "owner": u.player_id, "type": u.type_id, "r": u.radius, "facing": u._facing,
			"time": f.time, "lands": f.lands, "lift": lift, "t": 0.0, "dur": f.burns}


static func draw_dying(c: CanvasItem, e: Dictionary) -> void:
	var up: float = e.lift * (1.0 - pow(minf(e.t / e.lands, 1.0), 2.0))
	var ends := blade(e.type, e.r, e.facing, "death", minf(e.t / e.time, 0.999))
	var at: Vector2 = e.pos - Vector2(0.0, up)
	draw_fire(c, at + ends[0], at + ends[1], e.t + 3.0, 1.0 - smoothstep(e.lands, e.dur, e.t))
