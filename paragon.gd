extends RefCounted
## A soldier taking the crown at the Argent Vigil, and what he can do once he's wearing it.
##
##   Taking it    he walks up to the front of the courtyard, and then it's out of his hands: in to the dais, down on one
##                knee, the fires go out one by one and their light runs into him as the crown comes down, and he gets up
##                a Paragon and walks out. From the first step in he does nothing else, and can't be ordered (orders he's
##                given are kept, and he does them after). He can be shot at. Killed before the crown starts down, the
##                Vigil keeps it; after that it's spent, and the fires start again.
##   Paragon      the same unit still, with the same kills, as another type ("paragon" in unit_types.gd says which).
##   Cleave       a Paragon Swordsman's blow lands on everyone in front of him: all of it on whoever he was striking, and
##                `cleave` of it on the rest.
##   Lead the Charge  (UnitTypes.ABILITIES.lead) he and all your soldiers near him make for the spot, fighting whatever
##                they meet; for `time` s they run `speed` faster and strike `haste` faster.
##
## Rules on the logic step; nothing random but the drawing.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const Vigil = preload("res://vigil.gd")

enum { NONE, IN, KNEEL, CROWNING, RISE, OUT }
const PACE := 40.0           # px/s, going in
const PACE_OUT := 44.0       # and coming out
const KNEELS := 1.5          # s
const CROWNS := 2.7
const RISES := 3.4
## When each fire goes out, s into the crowning.
const CATCH := [0.25, 0.45, 0.65, 0.85, 1.05, 1.25, 1.45, 1.65]
const FLIES := 0.7           # s its light takes to reach him
const SHEET := 256.0         # px to a frame of the kneeling and rising sheets, 6 to a row
const KNEEL_FRAMES := 24
const RISE_FRAMES := 54
const GOLD := Color(1.0, 0.8, 0.42)
const PALE := Color(1.0, 0.95, 0.8)

var u
var vigil = null             # where he's getting it
var phase := NONE
var t := 0.0                 # s into this phase
var _from := Vector2.ZERO
var _low := 0.0              # px from his middle down to his feet, before
var _small := 1.0            # how big he was, against how big he'll be


static func make(unit):
	if not unit._tdef.has("crowned"):
		return null
	var w = new()
	w.u = unit
	return w


## A group's been told to go to a Vigil: the nearest who can wear the crown goes for it. False if none of them could ever.
static func send(game, group: Array, b, queued := false) -> bool:
	var best = null
	for o in group:
		if game.is_valid_target(o) and o._tdef.has("paragon") and not staged(o) \
				and (best == null or o.position.distance_squared_to(b.position) < best.position.distance_squared_to(b.position)):
			best = o
	if best == null:
		return false
	var why := refusal(game, best, b)
	if why != "":
		game._refuse(game.players[b.player_id], why)
		return true
	best.order_cmd({"kind": "crown", "target": b}, queued)
	return true


static func refusal(game, o, b) -> String:
	if b.constructing or b._vigil == null:
		return "The Argent Vigil isn't finished."
	var why: String = b._vigil.refusal()
	if why == "":
		var p = game.players[o.player_id]
		if p.supply_used + int(UnitTypes.get_type(o._tdef.paragon).supply) - o.supply > p.supply_cap:
			why = "Not enough supply for a Paragon."
	return why


## In the middle of it.
static func staged(o) -> bool:
	return o._crown != null and o._crown.phase != NONE


## On his way there (Unit.Order.CROWN), one logic step.
static func approach(o, delta: float) -> void:
	var b = o.crown_at
	var why := "x"
	if o.game.is_valid_target(b):
		why = refusal(o.game, o, b)
	if why != "":
		if why != "x":
			o.game._refuse(o.game.players[o.player_id], why)
		o.command_stop()
		return
	var step: Vector2 = b.position + Vector2(0.0, b.half + o.radius + 3.0)
	if o.position.distance_to(step) > 14.0:
		o._navigate(step, delta)
		return
	var w = new()
	w.u = o
	w.vigil = b
	w.phase = IN
	w._from = o.position
	b._vigil.claim = o
	o.order = 0  # (IDLE: what he's told from here on, he does afterwards)
	o._crown = w


## One logic step. True while he's taking the crown, when he does nothing else.
func tick(delta: float) -> bool:
	if phase == NONE:
		return false
	if phase in [IN, KNEEL] and not u.game.is_valid_target(vigil):
		u._crown = null  # it's been knocked down round him: he never got it
		return false
	t += delta
	u._moved = false
	match phase:
		IN:
			var to: Vector2 = vigil.position + Vigil.DAIS
			_walk(_from, to, PACE)
			if t * PACE >= _from.distance_to(to):
				u._facing = Vector2(0.0, 1.0)
				if t * PACE >= _from.distance_to(to) + 0.35 * PACE:  # (a moment, turned to face out)
					_next(KNEEL)
					if _heard():
						u.game.sfx.play("crowning", u.position)
		KNEEL:
			u._facing = Vector2(0.0, 1.0)
			if t >= KNEELS:
				_next(CROWNING)
				vigil._vigil.take(CATCH)
		CROWNING:
			if t >= CROWNS:
				_ascend()
				_next(RISE)
		RISE:
			u._facing = Vector2(0.0, 1.0)
			if t >= RISES:
				_next(OUT)
				_from = u.position
		OUT:
			var to: Vector2 = _from + Vector2(0.0, 48.0 + u.radius)
			_walk(_from, to, PACE_OUT)
			if t * PACE_OUT >= _from.distance_to(to):
				phase = NONE
				u.position = u.game.terrain.nearest_open(u.position)
	return phase != NONE


func _next(to: int) -> void:
	phase = to
	t = 0.0


func _walk(from: Vector2, to: Vector2, pace: float) -> void:
	var far := from.distance_to(to)
	u.position = from.lerp(to, minf(t * pace / maxf(far, 1.0), 1.0))
	if t * pace < far:
		u._facing = (to - from).normalized()
		u._speed = pace
		u._moved = true


## He's a Paragon.
func _ascend() -> void:
	var game = u.game
	var p = game.players[u.player_id]
	var was: Dictionary = u._tdef
	var to: String = was.paragon
	_small = u.radius * float(was.get("sprite_scale", 1.0)) * 6.4 / float(was.get("span", 3.2))   # px to a unit of the model
	_low = 0.95 * 0.5736 * _small
	p.supply_used += int(UnitTypes.get_type(to).supply) - u.supply
	u.set_type(to)
	u.variant = ""
	u._crown = self
	for id in p.upgrades:
		u.apply_upgrade(id)
	u.hp = u.max_hp
	if game.is_valid_target(vigil):
		vigil._vigil.bearer = u
		vigil._vigil.claim = null
	if not _heard():
		return
	var at: Vector2 = u.position + Vector2(0.0, 8.0)
	for i in 2:
		var wave := BitsFx.ring(at, 46.0 + 22.0 * i, GOLD, 1.0)
		wave.t = -0.18 * i
		game._effects.append(wave)
	game._effects.append(BitsFx.burst("dot", u.position, Vector2.UP, 1.2, 26, 90.0, 1.4, 1.5, PALE, GOLD, -40.0, 9.0))
	if u.player_id == game.HUMAN:
		game.announce("A Paragon rises.", Color(1.0, 0.86, 0.5), 4.0)


func _heard() -> bool:
	return u.player_id == u.game.HUMAN or u.game.is_visible_at(u.position)


# --- What he can do -----------------------------------------------------------------

## His blow, on everyone in front of him but `struck`, who has had his already. Returns the kills.
static func cleave(o, struck) -> int:
	var info: Dictionary = o._tdef
	var dir: Vector2 = o._facing
	var kills := 0
	for f in o.game.units_near(o.position, o.radius + info.cleave_reach + 24.0):
		if f == struck or f.player_id == o.player_id or f.dead or f.flying:
			continue
		var d: Vector2 = f.position - o.position
		if d.length() - f.radius - o.radius > info.cleave_reach or absf(dir.angle_to(d)) > info.cleave_angle:
			continue
		f.jolt(d.normalized() * 7.0)
		f.take_damage(o.attack_damage(f) * info.cleave, o.player_id)
		if f.dead:
			kills += 1
	return kills


## Lead the Charge.
func lead(at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.lead
	var game = u.game
	for o in game.units_near(u.position, ab.radius):
		if o == u or o.player_id != u.player_id or o.dead or o.is_worker or o.flying or staged(o) or o._cast_t >= 0.0 \
				or o.position.distance_to(u.position) > ab.radius:
			continue
		o.surge = ab.time
		o.clear_queue()
		o.command_attack_move(at + (o.position - u.position).limit_length(56.0))  # each where he stood, about him
	u.surge = ab.time
	u.clear_queue()
	u.cmd_queue.append({"kind": "attack_move", "point": at})  # (as soon as he's lowered his sword)
	if not _heard():
		return
	game.sfx.play("lead_charge", u.position)
	var feet: Vector2 = u.position + Vector2(0.0, 16.0)
	game._effects.append(BitsFx.ring(feet, ab.radius, GOLD, 0.8))
	game._effects.append(BitsFx.burst("dot", u.position, (at - u.position).normalized(), 0.35, 18, 190.0, 1.5, 0.8, PALE, GOLD, 0.0, 9.0))


# --- Looks ---------------------------------------------------------------------------

## Drawn from the sheets for this, and not as himself.
func hidden() -> bool:
	return phase in [KNEEL, CROWNING, RISE]


## Over his body (unit_feel.gd draw_over). True if there's no more to draw.
func draw_over(body: Vector2) -> bool:
	if not hidden():
		if u._tdef.has("crowned"):  # its light, on him
			var at := body + Vector2(0.0, -u.radius * 1.28)
			for i in 4:
				u.draw_circle(at, 8.5 - 1.9 * i, Color(GOLD, 0.05 + 0.012 * sin(u._cast_clock * 2.3 + i)))
		return false
	if phase == RISE:
		_draw_rise()
		return true
	var pace: float = u.radius * float(u._tdef.get("sprite_scale", 1.0)) * 6.4 / float(u._tdef.get("span", 3.2))
	var k := clampf(t / KNEELS, 0.0, 0.999) if phase == KNEEL else 0.999
	var wide := pace * 3.2
	_sheet(u._tdef.sprite + u.variant + "_kneel", int(k * KNEEL_FRAMES), Vector2.ZERO, wide)
	if phase == CROWNING:
		_draw_light(Vector2(0.0, -2.0))
		var down := smoothstep(0.7, CROWNS, t)
		var from: Vector2 = vigil.position + Vigil.DAIS - Vector2(0.0, Vigil.HANGS) - u.position if is_instance_valid(vigil) else Vector2(0.0, -26.0)
		Vigil.draw_crown(u, from.lerp(Vector2(0.0, -pace * 0.3), down), lerpf(Vigil.CROWN_WIDE, pace * 0.8, down), t * (1.0 + 2.0 * down), 1.0)
	elif is_instance_valid(vigil):  # it's still up there
		Vigil.draw_crown(u, vigil.position + Vigil.DAIS - Vector2(0.0, Vigil.HANGS) - u.position, Vigil.CROWN_WIDE, t, 1.0)
	return true


## Up off his knee, and up to the size he is now, his feet staying where they were.
func _draw_rise() -> void:
	var k := clampf(t / RISES, 0.0, 0.999)
	var span: float = u._tdef.span
	var full: float = u.radius * float(u._tdef.sprite_scale) * 6.4 / span
	var pace := lerpf(_small, full, smoothstep(0.06, 0.6, k))
	var foot: float = lerpf(_low, 1.08 * 0.5736 * full, smoothstep(0.5, 1.0, k))
	var at := Vector2(0.0, foot - 1.08 * 0.5736 * pace)
	var light := (1.0 - smoothstep(0.0, 0.55, k)) + 0.7 * smoothstep(0.62, 0.74, k) * (1.0 - smoothstep(0.8, 1.0, k))
	for i in 7:
		u.draw_circle(at, (34.0 - 4.2 * i) * (0.75 + 0.25 * light), Color(GOLD, 0.05 * light))
	_sheet(u._tdef.sprite + "_rise", int(k * RISE_FRAMES), at, pace * span)
	for i in 14:  # it goes on coming up off him
		var ph := fposmod(t * 0.7 + i * 0.618, 1.0)
		u.draw_circle(at + Vector2(sin(i * 2.4) * 17.0, 16.0 - 46.0 * ph), 1.1 * (1.0 - ph) + 0.3, Color(PALE, 0.8 * sin(ph * PI) * minf(light + 0.15, 1.0)))


## Each fire's light, leaving it and coming in to him.
func _draw_light(to: Vector2) -> void:
	if not is_instance_valid(vigil):
		return
	var got := 0.0
	for i in CATCH.size():
		var from: Vector2 = vigil.position + Vigil.BRAZIERS[i] - Vector2(0.0, 7.0) - u.position
		got += smoothstep(0.0, 0.3, t - CATCH[i] - FLIES)
		for q in 9:
			var k: float = (t - CATCH[i] - q * 0.035) / FLIES
			if k <= 0.0 or k >= 1.0:
				continue
			var e := k * k * (3.0 - 2.0 * k)
			var bend: Vector2 = (to - from).orthogonal() * (0.28 if i % 2 == 0 else -0.28) * sin(e * PI) + Vector2(0.0, -10.0 * sin(e * PI))
			var at: Vector2 = from.lerp(to, e) + bend
			u.draw_circle(at, 3.4 - 0.3 * q, Color(GOLD, 0.2))
			u.draw_circle(at, 1.7 - 0.14 * q, Color(PALE, 0.9 - 0.08 * q))
	for i in 6:  # filling up with it
		u.draw_circle(to, 27.0 - 4.0 * i, Color(GOLD, 0.005 * got))


func _sheet(name: String, f: int, at: Vector2, wide: float) -> void:
	var tex: Array = UnitTypes.side_sheet(name)
	var from := Rect2(Vector2(f % 6, f / 6) * SHEET, Vector2(SHEET, SHEET))
	var where := Rect2(at - Vector2(wide, wide) * 0.5, Vector2(wide, wide))
	u.draw_texture_rect_region(tex[0], where, from)
	u.draw_texture_rect_region(tex[1], where, from, Color(u.color.r * 1.3, u.color.g * 1.3, u.color.b * 1.3))


## Anybody he's leading, on the run: three streaks of gold at his heels.
static func draw_surge(o) -> void:
	if not o._moved:
		return
	var fade := minf(o.surge, 0.6) / 0.6
	var back: Vector2 = -o._facing
	for i in 3:
		var ph := fposmod(o._cast_clock * 2.6 + i * 0.37, 1.0)
		var from: Vector2 = o._facing.orthogonal() * (i - 1) * o.radius * 0.7 + Vector2(0.0, o.radius * 0.9) + back * (o.radius * 0.4 + 9.0 * ph)
		o.draw_line(from, from + back * (13.0 - 5.0 * ph), Color(GOLD, 0.55 * fade * sin(ph * PI)), 1.5, true)
