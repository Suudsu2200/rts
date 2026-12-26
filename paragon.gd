extends RefCounted
## A soldier taking the crown at the Argent Vigil, and what he can do once he's wearing it.
##
##   Taking it    he walks up to the front of the courtyard, and then it's out of his hands: out over the stones to the flat
##                one in the pool, down on one knee, the fires go out one by one and their light runs into him as the crown
##                comes to him, and he gets up a Paragon and leaves over the water without touching it. From the first step in he does nothing else, and can't be ordered (orders he's
##                given are kept, and he does them after). He can be shot at. Killed before the crown starts down, the
##                Vigil keeps it; after that it's spent, and the fires start again.
##   Paragon      the same unit still, with the same kills, as another type ("paragon" in unit_types.gd says which).
##                He goes a few inches off the ground from then on. That's only how he looks: he's on foot, for every rule.
##   Cleave       (paragon_feats.gd has the Archer's, the Mage's and the Cleric's.) A Paragon Swordsman's blow lands on everyone in front of him: all of it on whoever he was striking, and
##                `cleave` of it on the rest.
##   Lead the Charge  (UnitTypes.ABILITIES.lead) he and all your soldiers near him make for the spot, fighting whatever
##                they meet; for `time` s they run `speed` faster and strike `haste` faster.
##
## Rules on the logic step; nothing random but the drawing.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const Vigil = preload("res://vigil.gd")
const Feats = preload("res://paragon_feats.gd")
const Disc = preload("res://disc.gd")

enum { NONE, IN, KNEEL, CROWNING, RISE, OUT }
const PACE := 40.0           # px/s, going in
const PACE_OUT := 44.0       # and coming out
const KNEELS := 1.5          # s
const CROWNS := 2.7
const RISES := 3.4
## When each fire goes out, s into the crowning.
const CATCH := [0.2, 0.5, 0.8, 1.1, 1.4, 1.7]
const FLIES := 0.8           # s its light takes to reach him
const SHEET := 256.0         # px to a frame of the kneeling and rising sheets, 6 to a row
const KNEEL_FRAMES := 24
const RISE_FRAMES := 54
const ARGENT := Color(0.62, 0.77, 1.0)
const PALE := Color(0.92, 0.96, 1.0)
const LILAC := Color(0.76, 0.7, 1.0)
const LIFT := 6.0            # px he is off the ground
const CROWNED_AT := {"paragon_swordsman": 0.56, "paragon_archer": 0.5, "paragon_mage": 0.45, "paragon_cleric": 0.41}   # how far up from his middle the crown is, in units of his model
const WAKE := 0.8            # s what he leaves behind him lasts

var u
var vigil = null             # where he's getting it
var phase := NONE
var t := 0.0                 # s into this phase
var _from := Vector2.ZERO
var _wake := []              # where he's been, newest first: [where, s ago]
var _low := 0.0              # px from his middle down to his feet, before
var _small := 1.0            # how big he was, against how big he'll be
var _smite := 1.0            # s until the light next falls for a Cleric
var _tended := []            # and who she's mending, besides the one she's turned to
var _tend_look := 0.0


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
	o.z_index = 1  # (he's further back than the middle of it, and mustn't be drawn behind it)


## One logic step. True while he's taking the crown, when he does nothing else.
func tick(delta: float) -> bool:
	if u._tdef.has("crowned"):
		_leave_wake(delta)
	if phase == NONE:
		if u._tdef.has("smite"):
			_smite -= delta
			if _smite <= 0.0:
				_smite = u._tdef.smite_every if Feats.smite(u) else 0.2
			if not u._healing:
				_tended.clear()
		return false
	if phase in [IN, KNEEL] and not u.game.is_valid_target(vigil):
		u.z_index = 0
		u._crown = null  # it's been knocked down round him: he never got it
		return false
	t += delta
	u._moved = false
	match phase:
		IN:
			var to: Vector2 = vigil.position + Vigil.DAIS
			_walk(_from, to, PACE)
			if int(t * 2.2) != int((t - delta) * 2.2):  # each stone he comes down on rocks a little
				_touch(u.position + Vector2(0.0, 8.0), 9.0)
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
			var to: Vector2 = _from + Vector2(0.0, 60.0 + u.radius)
			_walk(_from, to, PACE_OUT)
			if int(t * 3.0) != int((t - delta) * 3.0):
				_touch(u.position + Vector2(0.0, 16.0), 11.0)
			if t * PACE_OUT >= _from.distance_to(to):
				phase = NONE
				u.z_index = 0
				u.position = u.game.terrain.nearest_open(u.position)
	return phase != NONE


## The water under him moves.
func _touch(at: Vector2, wide: float) -> void:
	if u.game.is_valid_target(vigil) and at.y - vigil.position.y < 25.0:
		vigil._vigil.ripple(at - vigil.position, wide)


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
	_small = _size()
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
		var wave := BitsFx.ring(at, 46.0 + 22.0 * i, ARGENT, 1.0)
		wave.t = -0.18 * i
		game._effects.append(wave)
	game._effects.append(BitsFx.burst("dot", u.position, Vector2.UP, 1.2, 26, 90.0, 1.4, 1.5, PALE, ARGENT, -40.0, 9.0))
	if u.player_id == game.HUMAN:
		game.announce("A Paragon rises.", Color(0.82, 0.9, 1.0), 4.0)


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
		f.hitstop((d.normalized() + dir).normalized() * 15.0)
		f.take_damage(o.attack_damage(f) * info.cleave, o.player_id)
		if f.dead:
			kills += 1
	return kills


## A Cleric's: whoever else near her is hurt gets it too, up to `tends` of them (unit.gd _heal).
func tend(delta: float) -> void:
	_tend_look -= delta
	if _tend_look <= 0.0:
		_tend_look = 0.25
		_tended.clear()
		var hurt: Array = u.game.units_near(u.position, u.heal_range * 1.42 + 20.0).filter(func(o): return o != u and o != u.target and o.player_id == u.player_id \
				and not o.dead and o.hp < o.max_hp and u.gap_to(o) <= u.heal_range)
		while _tended.size() < int(u._tdef.tends) + u.heal_targets - 1 and not hurt.is_empty():
			var worst = hurt[0]
			for o in hurt:
				if o.hp / o.max_hp < worst.hp / worst.max_hp:
					worst = o
			_tended.append(worst)
			hurt.erase(worst)
	_tended = _tended.filter(func(o): return u.game.is_valid_target(o) and o.hp < o.max_hp)
	for o in _tended:
		o.hp = minf(o.hp + u.heal_rate * delta, o.max_hp)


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
	game._effects.append(BitsFx.ring(feet, ab.radius, ARGENT, 0.8))
	game._effects.append(BitsFx.burst("dot", u.position, (at - u.position).normalized(), 0.35, 18, 190.0, 1.5, 0.8, PALE, ARGENT, 0.0, 9.0))


# --- Looks ---------------------------------------------------------------------------

## Drawn from the sheets for this, and not as himself.
func hidden() -> bool:
	return phase in [KNEEL, CROWNING, RISE]


## How far off the ground he is just now.
func lift() -> float:
	return LIFT + 1.5 * sin(u._cast_clock * 1.7)


## px to a unit of his model.
func _size() -> float:
	return u.radius * float(u._tdef.get("sprite_scale", 1.0)) * 6.4 / float(u._tdef.get("span", 3.2))


func _leave_wake(delta: float) -> void:
	for w in _wake:
		w[1] += delta
	while not _wake.is_empty() and _wake[-1][1] > WAKE:
		_wake.pop_back()
	if u._moved and not hidden() and (_wake.is_empty() or _wake[0][0].distance_squared_to(u.position) > 20.0):
		_wake.push_front([u.position, 0.0])


## The mark that goes with him over the ground: whose he is, and that there's only one of him. A ring in his side's colour
## with six flames round it for the Vigil's, a star turning inside, and a ripple of light going out from it on every beat.
func _draw_insignia(feet: Vector2, big: float) -> void:
	var now: float = u._cast_clock
	var beat := 0.5 + 0.5 * sin(now * 3.0)
	var r := 25.0 * big * (0.98 + 0.03 * beat)
	var on := 0.34 + 0.16 * beat  # (quiet: there's a battle to see over it)
	var team: Color = u.color.lerp(PALE, 0.2)
	u.draw_set_transform(feet, 0.0, Vector2(1.0, 0.55))
	for i in 3:
		Disc.dot(u, Vector2.ZERO, r * (1.3 - 0.2 * i), Color(team, 0.08 * on))
	var out := fposmod(now * 3.0 / TAU, 1.0)
	u.draw_arc(Vector2.ZERO, r * (0.95 + 0.35 * out), 0.0, TAU, 48, Color(PALE, 0.26 * (1.0 - out) * (1.0 - out)), 1.6)
	u.draw_arc(Vector2.ZERO, r, 0.0, TAU, 48, Color(team, 0.3 * on), 4.5)
	u.draw_arc(Vector2.ZERO, r, 0.0, TAU, 48, Color(team, 0.5 + 0.18 * beat), 1.8)
	u.draw_arc(Vector2.ZERO, r * 0.88, 0.0, TAU, 44, Color(PALE, 0.8 * on), 1.1)
	u.draw_arc(Vector2.ZERO, r * 0.52, 0.0, TAU, 32, Color(PALE, 0.5 * on), 1.0)
	var star := PackedVector2Array()
	for i in 17:
		star.append(Vector2.from_angle(-now * 0.35 + i * TAU / 16.0) * r * (0.88 if i % 2 == 0 else 0.6))
	u.draw_polyline(star, Color(PALE, 0.75 * on), 1.3)
	for i in 6:
		var a := now * 0.35 + i * TAU / 6.0
		var way := Vector2.from_angle(a)
		var side := way.orthogonal() * r * 0.1
		u.draw_colored_polygon(PackedVector2Array([way * r * 1.05, way * r * 1.13 + side, way * r * (1.3 + 0.06 * beat), way * r * 1.13 - side]), Color(PALE.lerp(team, 0.4), 0.42 + 0.18 * beat))
		Disc.dot(u, Vector2.from_angle(a + TAU / 12.0) * r * 1.12, 1.9, Color(team, on))
	for i in 2:  # and a gleam that runs round it
		u.draw_arc(Vector2.ZERO, r, now * 1.5 + i * PI, now * 1.5 + i * PI + 0.9, 12, Color(1.0, 1.0, 1.0, 0.42), 1.8)
	u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Under him (unit_feel.gd draw_under): his insignia, his shadow, the light he gives, and two threads of it that hang in the air where
## he's been.
func draw_under() -> void:
	if hidden() or not u._tdef.has("crowned"):
		return
	var big: float = _size() / 30.0
	var feet := Vector2(0.0, u._tdef.look * 0.5736 * _size())
	_draw_insignia(feet, big)
	u.draw_set_transform(feet, 0.0, Vector2(1.0, 0.5))
	for i in 3:
		u.draw_circle(Vector2.ZERO, (13.0 - 2.5 * i) * big, Color(0.03, 0.05, 0.1, 0.09))
	var breath := 0.9 + 0.1 * sin(u._cast_clock * 1.7)
	for i in 6:  # on the ground round him
		u.draw_circle(Vector2.ZERO, (33.0 - 4.4 * i) * big * breath, Color(ARGENT, 0.026))
	u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in 5:  # and round himself
		u.draw_circle(Vector2(0.0, -4.0 - LIFT), (28.0 - 4.0 * i) * big, Color(ARGENT, 0.032 * breath))
	var n := _wake.size()
	for i in n - 1:
		var a: Array = _wake[i]
		var b: Array = _wake[i + 1]
		var way: Vector2 = (a[0] - b[0]).normalized().orthogonal()
		for s in 2:
			var from: Vector2 = a[0] - u.position + feet - Vector2(0.0, 9.0) + way * 6.0 * sin(a[0].length() * 0.09 + s * PI)
			var to: Vector2 = b[0] - u.position + feet - Vector2(0.0, 9.0) + way * 6.0 * sin(b[0].length() * 0.09 + s * PI)
			var left: float = 1.0 - b[1] / WAKE
			u.draw_line(from, to, Color(PALE if s == 0 else LILAC, 0.42 * left * left), 0.6 + 1.1 * left, true)


## Over his body (unit_feel.gd draw_over). True if there's no more to draw.
func draw_over(body: Vector2) -> bool:
	if not hidden():
		if u._tdef.has("crowned"):
			var at: Vector2 = body + Vector2(0.0, -_size() * CROWNED_AT.get(u.type_id, 0.5))
			for i in 4:  # the crown's light, on him
				u.draw_circle(at, 8.5 - 1.9 * i, Color(ARGENT, 0.05 + 0.012 * sin(u._cast_clock * 2.3 + i)))
			for i in 7:  # specks of it, going round him and up
				var ph := fposmod(u._cast_clock * 0.24 + i * 0.618, 1.0)
				var a: float = i * 2.4 + u._cast_clock * 0.9
				u.draw_circle(body + Vector2(cos(a) * (18.0 - 5.0 * ph), 16.0 - 40.0 * ph + sin(a) * 5.0), 0.55 + 0.55 * sin(ph * PI), Color(LILAC if i % 3 == 0 else PALE, 0.7 * sin(ph * PI)))
		return false
	if phase == RISE:
		_draw_rise()
		return true
	var pace := _size()
	var k := clampf(t / KNEELS, 0.0, 0.999) if phase == KNEEL else 0.999
	var wide := pace * 3.2
	var from: Vector2 = vigil.position + Vigil.CROWN_AT - u.position if is_instance_valid(vigil) else Vector2(0.0, -26.0)
	if phase == KNEEL:  # it's still where it was, behind him
		Vigil.draw_crown(u, from, Vigil.CROWN_WIDE, t, 1.0)
	_sheet(u._tdef.sprite + u.variant + "_kneel", int(k * KNEEL_FRAMES), Vector2.ZERO, wide)
	if phase == CROWNING:
		_draw_light(Vector2(0.0, -2.0))
		var down := smoothstep(0.7, CROWNS, t)
		var over: Vector2 = from.lerp(Vector2(0.0, -pace * 0.3), down) - Vector2(0.0, 9.0 * sin(down * PI))
		Vigil.draw_crown(u, over, lerpf(Vigil.CROWN_WIDE, pace * 0.8, down), t * (1.0 + 1.4 * down), 1.0)
	return true


## Up off his knee, and up to the size he is now, his feet staying where they were.
func _draw_rise() -> void:
	var k := clampf(t / RISES, 0.0, 0.999)
	var span: float = u._tdef.span
	var full: float = u.radius * float(u._tdef.sprite_scale) * 6.4 / span
	var pace := lerpf(_small, full, smoothstep(0.06, 0.6, k))
	var look: float = u._tdef.look * 0.5736
	var foot: float = lerpf(_low, look * full, smoothstep(0.5, 1.0, k))
	var at := Vector2(0.0, foot - look * pace - lift() * smoothstep(0.58, 0.95, k))
	var light := (1.0 - smoothstep(0.0, 0.55, k)) + 0.7 * smoothstep(0.62, 0.74, k) * (1.0 - smoothstep(0.8, 1.0, k))
	for i in 7:
		u.draw_circle(at, (34.0 - 4.2 * i) * (0.75 + 0.25 * light), Color(ARGENT, 0.05 * light))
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
		var from: Vector2 = vigil.position + Vigil.BRAZIERS[i] - Vector2(0.0, 5.0) - u.position
		got += smoothstep(0.0, 0.3, t - CATCH[i] - FLIES)
		for q in 16:
			var k: float = (t - CATCH[i] - q * 0.018) / FLIES
			if k <= 0.0 or k >= 1.0:
				continue
			var e := k * k * (3.0 - 2.0 * k)
			var bend: Vector2 = (to - from).orthogonal() * (0.28 if i % 2 == 0 else -0.28) * sin(e * PI) + Vector2(0.0, -10.0 * sin(e * PI))
			var at: Vector2 = from.lerp(to, e) + bend
			u.draw_circle(at, 2.8 - 0.15 * q, Color(ARGENT, 0.13))
			u.draw_circle(at, 1.15 - 0.055 * q, Color(PALE, 0.85 - 0.05 * q))
	for i in 6:  # filling up with it
		u.draw_circle(to, 27.0 - 4.0 * i, Color(ARGENT, 0.005 * got))


func _sheet(name: String, f: int, at: Vector2, wide: float) -> void:
	var tex: Array = UnitTypes.side_sheet(name)
	var from := Rect2(Vector2(f % 6, f / 6) * SHEET, Vector2(SHEET, SHEET))
	var where := Rect2(at - Vector2(wide, wide) * 0.5, Vector2(wide, wide))
	u.draw_texture_rect_region(tex[0], where, from)
	u.draw_texture_rect_region(tex[1], where, from, Color(u.color.r * 1.3, u.color.g * 1.3, u.color.b * 1.3))


## Anybody he's leading, on the run: three streaks of silver at his heels.
static func draw_surge(o) -> void:
	if not o._moved:
		return
	var fade := minf(o.surge, 0.6) / 0.6
	var back: Vector2 = -o._facing
	for i in 3:
		var ph := fposmod(o._cast_clock * 2.6 + i * 0.37, 1.0)
		var from: Vector2 = o._facing.orthogonal() * (i - 1) * o.radius * 0.7 + Vector2(0.0, o.radius * 0.9) + back * (o.radius * 0.4 + 9.0 * ph)
		o.draw_line(from, from + back * (13.0 - 5.0 * ph), Color(PALE, 0.5 * fade * sin(ph * PI)), 1.4, true)
