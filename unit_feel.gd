extends RefCounted
## How a unit feels to watch and hear: timing, body motion, footsteps, blows and death, each type
## leaning into its own fantasy.
##   Swordsman    a wall of plate and steel: measured blows, every third one a hammer
##   Centaur      a cavalry charge: hooves, dust, and a lance that arrives with all of it behind it
##   Souldrinker  a predator: it leaps the last stretch, rakes left and right, and swells as it feeds
## A unit of one of these types owns one of these (unit.gd _feel). Everything here is seen and heard
## only: it reads the unit's state and never changes it, so it can't affect a match.
## (The Treefolk's weight is in unit.gd _heavy_motion and treefolk_fx.gd: its windup is a rule.)

const UnitTypes = preload("res://unit_types.gd")

## foot: how far below the centre its feet are drawn, in radii. lead: seconds before a blow lands
## that it starts to draw back; run_lead: the same while it's still running in (0: it just runs).
## before: [part of the lead, attack frame]; after: [seconds since the blow, attack frame]. The
## frames are played by feel: drawn back and held, through in an instant, held where it hit.
const TYPES := {
	"swordsman": {"foot": 1.3, "lead": 0.34, "run_lead": 0.2,
		"before": [[0.25, 1], [0.5, 2], [0.86, 3], [1.0, 4]],
		"after": [[0.13, 5], [0.2, 6], [0.34, 7], [0.42, 8], [0.5, 9], [0.58, 10]]},
	"centaur": {"foot": 1.95, "lead": 0.45, "run_lead": 0.0,
		"before": [[0.2, 0], [0.9, 1], [1.0, 2]],
		"after": [[0.22, 3], [0.34, 4], [0.46, 5]]},
	"souldrinker": {"foot": 1.6, "lead": 0.3, "run_lead": 0.3,
		"before": [[0.3, 1], [1.0, 2]],
		"after": [[0.14, 3], [0.24, 4], [0.34, 5]]},
}
const CHARGE_TIME := 0.8   # s of galloping to look like a charge (unit.gd is_charging decides one)
const FALL_TIME := 0.8     # s a drawn death takes
const WHOOSH_TIME := 0.2   # s before a thrust lands that its whoosh starts: the sound's own length
const BLOCK_GAP := 0.3     # s between the rings of a Swordsman's shield
const SOUL_FLIGHT := 0.52  # s a soul takes to reach the Souldrinker (main.gd's "soul" effect)
const STEEL := Color(0.92, 0.96, 1.0)
const HOT := Color(1.0, 0.8, 0.45)
const DUST := Color(0.5, 0.42, 0.3)
const SOUL := Color(0.7, 0.9, 1.0)
const CLAW := Color(0.85, 0.2, 0.45)

var u                     # the unit
var spec: Dictionary
var blows := 0            # struck so far
var heavy := false        # the last blow was a big one
var run := 0.0            # s it has been running without a break
var fed := 0.0            # souls still warm in a Souldrinker, 0..3, cooling slowly
var _swell := 0.0         # 1 as a soul goes down, fading
var _souls := []          # s until each soul on its way arrives
var _block := 0.0
var _p := -1.0            # _drawn_back() as of this tick
var _swung := false       # this blow's whoosh has been heard


static func make(unit):
	if not TYPES.has(unit.type_id):
		return null
	var f = new()
	f.u = unit
	f.spec = TYPES[unit.type_id]
	for sheet in ["death", "leap"]:
		if unit._tdef.has(sheet):
			UnitTypes.sheet_textures(unit.type_id, sheet, "")  # loaded now, not in the middle of a fight
	return f


func _heard() -> bool:
	return u.player_id == u.game.HUMAN or u.game.is_visible_at(u.position)


func _seen() -> bool:
	return u.game.in_view(u.position) and _heard()


func _side() -> float:
	return clampf(u._facing.x * 1.6, -1.0, 1.0)  # facing us or away, it can't lean sideways


func _feet() -> Vector2:
	return u.position + Vector2(0.0, u.radius * spec.foot)


# --- Timing -----------------------------------------------------------------------

func tick(delta: float) -> void:
	run = run + delta if u._moved else maxf(run - delta * 5.0, 0.0)
	_block = maxf(_block - delta, 0.0)
	_swell = maxf(_swell - delta * 2.2, 0.0)
	fed = maxf(fed - delta * 0.12, 0.0)
	for i in _souls.size():
		_souls[i] -= delta
	while not _souls.is_empty() and _souls[0] <= 0.0:
		_souls.pop_front()
		fed = minf(fed + 1.0, 3.0)
		_swell = 1.0
		if _heard():
			u.game.sfx.play("soul_feed", u.position, 1.0 - 0.06 * fed)  # deeper the fuller it is
	_p = _drawn_back()
	if u.type_id == "centaur":  # timed to the hit itself, galloping in or standing
		var wait := _until_blow()
		if wait > WHOOSH_TIME * 1.5:
			_swung = false
		elif wait <= WHOOSH_TIME and not _swung:
			_swung = true
			if _heard():
				u.game.sfx.play("lance_whoosh", u.position, 0.88 if u.is_charging() else 1.0)
	elif _p < 0.0:
		_swung = false
	elif _p > 0.55 and not _swung:
		_swung = true
		if _heard():
			if u.type_id == "swordsman":
				u.game.sfx.play("blade_swing", u.position, 0.8 if blows % 3 == 2 else 1.0)
			elif u.type_id == "souldrinker" and u._moved:
				u.game.sfx.play("claw_leap", u.position)


## Seconds until its next blow could land: the rest of its cooldown, or the ground still to cover if
## that takes longer. INF if it isn't on its way to one.
func _until_blow() -> float:
	if not u.game.is_valid_target(u.target):
		return INF
	var gap: float = u.gap_to(u.target) - u.attack_range
	if gap <= 0.0:
		return u._cooldown
	if not u._moved or u._facing.dot(u.target.position - u.position) <= 0.0:
		return INF
	return maxf(u._cooldown, gap / maxf(u._speed, 1.0))


## How far it has drawn back for the blow that's coming, 0..1, or -1 if none is.
func _drawn_back() -> float:
	var wait := _until_blow()
	if wait == INF:
		return -1.0
	var lead: float = spec.run_lead if u.gap_to(u.target) > u.attack_range else spec.lead
	return 1.0 - wait / lead if wait < lead else -1.0


## The animation to show now and how far into it, [name, phase], or [] for whatever it would show
## anyway.
func anim() -> Array:
	if u.type_id == "souldrinker" and u._moved and _p >= 0.0 and u._attack_age > spec.after[0][0]:
		return ["leap", clampf(_p, 0.0, 0.999)]
	var frame := pose()
	return [] if frame < 0 else ["attack", (frame + 0.5) / float(u._tdef.attack_frames)]


## The attack frame to show now, or -1 for none.
func pose() -> int:
	var age: float = u._attack_age
	for step in spec.after:
		if age < step[0]:
			return -1 if u._moved and age > spec.after[0][0] else step[1]
	if _p >= 0.0:
		for step in spec.before:
			if _p <= step[0]:
				return step[1]
	return -1


# --- Motion -----------------------------------------------------------------------

## How the whole body moves: [offset (px), lean (radians), stretch].
func motion() -> Array:
	var side := _side()
	var fwd: Vector2 = u._facing
	var hit := exp(-u._attack_age * 9.0)
	var back := smoothstep(0.0, 0.6, _p) if _p > 0.0 else 0.0
	var off := Vector2.ZERO
	var lean := 0.0
	var size := Vector2.ONE
	match u.type_id:
		"swordsman":
			if back > 0.0:
				off = fwd * -3.0 * back
				lean = -0.06 * back * side
				size = Vector2(1.0 - 0.02 * back, 1.0 + 0.03 * back)
			elif hit > 0.02:
				var big := hit * (1.6 if heavy else 1.0)
				off = fwd * 6.0 * big
				lean = 0.09 * big * side
				size = Vector2(1.0 + 0.04 * big, 1.0 - 0.06 * big)
			elif u._walk >= 0.0:
				var sink := exp(-fposmod(u._walk * 2.0 + 0.5, 1.0) * 5.0)
				size = Vector2(1.0 + 0.01 * sink, 1.0 - 0.03 * sink)
			if _block > 0.0:  # rocked back on its heels behind the shield
				off -= fwd * 3.0 * pow(_block / BLOCK_GAP, 2.0)
		"centaur":
			if back > 0.0:  # up on its haunches
				off = fwd * -5.0 * back + Vector2(0.0, -3.0 * back)
				lean = -0.17 * back * side
			elif hit > 0.02:
				off = fwd * (18.0 if heavy else 12.0) * hit
				lean = 0.07 * hit * side
				size = Vector2(1.0 + 0.07 * hit, 1.0 - 0.05 * hit)
			elif u._walk >= 0.0:  # the rock of a gallop
				var beat: float = u._walk * TAU
				var full := clampf(run / CHARGE_TIME, 0.0, 1.0)
				off = Vector2(0.0, -2.5 * full * absf(sin(beat * 0.5)))
				lean = (0.045 * sin(beat) + 0.03) * full * side
		"souldrinker":
			if back > 0.0:
				if u._moved:  # the leap
					off = Vector2(0.0, -11.0 * sin(clampf(_p, 0.0, 1.0) * PI))
					lean = 0.16 * back * side
				else:
					size = Vector2(1.0 + 0.05 * back, 1.0 - 0.08 * back)
			elif hit > 0.02:
				off = fwd * 8.0 * hit + fwd.orthogonal() * (3.0 if blows % 2 == 0 else -3.0) * hit
				lean = 0.17 * hit * side
			elif u._walk >= 0.0:  # a low, swaying lope
				lean = 0.05 * side + 0.035 * sin(u._walk * TAU)
			else:
				size.y = 1.0 + 0.015 * sin(u._cast_clock * 2.4 + u._hover_phase)  # breathing
			size *= 1.0 + 0.13 * sin(_swell * PI * 0.5) * _swell + 0.015 * fed
	return [off, lean, size]


## Drawn on the ground under it, before its body.
func draw_under() -> void:
	if fed > 0.05:
		var f := minf(fed, 1.0)
		u.draw_set_transform(Vector2(0.0, u.radius * spec.foot * 0.8), 0.0, Vector2(1.0, 0.5))
		for i in 4:  # rings of light laid over one another: bright in the middle, no hard edge
			u.draw_circle(Vector2.ZERO, u.radius * (1.3 + 0.1 * fed) * (1.0 - 0.22 * i), Color(SOUL, 0.03 * f + 0.07 * _swell))
		u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Drawn over its body: the air streaming off a charge that's ready to land; the souls a
## Souldrinker has drunk, still circling.
func draw_over(body: Vector2) -> void:
	if u.is_charging() and u._moved:
		for i in 5:
			var ph := fposmod(u._cast_clock * 3.2 + i * 0.37, 1.0)
			var across: Vector2 = u._facing.orthogonal() * (i - 2) * 7.0 + Vector2(0.0, -4.0)
			var from: Vector2 = body + across + u._facing * (18.0 - 52.0 * ph)
			u.draw_line(from, from - u._facing * (10.0 + 8.0 * ph), Color(STEEL, 0.5 * sin(ph * PI)), 1.2)
	for i in ceili(fed):
		var strength := clampf(fed - i, 0.0, 1.0)
		for j in 4:
			var a: float = u._cast_clock * 2.6 + i * TAU / 3.0 - j * 0.16
			var p := body + Vector2(cos(a) * u.radius * 1.25, sin(a) * u.radius * 0.55 - u.radius * 0.5)
			u.draw_circle(p, 1.9 - 0.35 * j, Color(SOUL, 0.7 * strength * (1.0 - j * 0.22)))


# --- What happens to it --------------------------------------------------------------

## The walk cycle moved on from `before` to `after` (cycles).
func stepped(before: float, after: float) -> void:
	if not _seen():
		return
	match u.type_id:
		"swordsman":
			if floori(before * 2.0 + 0.5) != floori(after * 2.0 + 0.5):
				u.game.sfx.play("plate_step", u.position)
		"centaur":
			if floori(before) != floori(after):  # one three-beat fall of hooves a stride
				u.game.sfx.play("gallop", u.position, 1.0 if run > CHARGE_TIME else 0.9)
			if run > CHARGE_TIME * 0.5 and floori(before * 3.0) != floori(after * 3.0):
				u.game._effects.append(plume(_feet() - u._facing * 14.0, -u._facing, 3, 16.0, 0.55))


## Its blow lands on `target` (called before the damage, so the target is still there).
func struck(target) -> void:
	blows += 1
	heavy = u.is_charging() if u.type_id == "centaur" else blows % 3 == 0
	var dir: Vector2 = (target.position - u.position).normalized()
	var armoured: bool = target.is_building or target.armor >= 1.0
	var at: Vector2 = u.position + dir * (u.radius + 7.0) + Vector2(0.0, -3.0)
	if not _heard():
		return
	var game = u.game
	match u.type_id:
		"swordsman":
			if heavy:
				game.sfx.play("sword_heavy", u.position)
			game._effects.append(slash(u.position + Vector2(0.0, -2.0), dir, 1.0 if blows % 2 == 0 else -1.0, 1, 27.0 if heavy else 23.0, 3.4 if heavy else 2.4, STEEL))
			game._effects.append(spray(at, dir, (10 if heavy else 6) if armoured else 3, HOT if armoured else STEEL, 95.0))
			if not target.is_building:
				target.jolt(dir * (8.0 if heavy else 4.0))
		"centaur":
			if heavy:  # the whole charge arrives at once
				game.sfx.play("lance_charge", u.position)
				game._effects.append(spray(at + dir * 8.0, dir, 14, HOT if armoured else DUST.lightened(0.3), 150.0))
				game._effects.append(plume(_feet() + dir * 10.0, dir, 9, 42.0, 0.7))
				game._shake_at(u.position, 0.5)
			else:
				game._effects.append(spray(at + dir * 8.0, dir, 5, HOT if armoured else STEEL, 90.0))
				game._effects.append(plume(_feet(), -dir, 3, 14.0, 0.4))
			if not target.is_building:
				target.jolt(dir * (17.0 if heavy else 7.0))
			run = 0.0
		"souldrinker":
			game._effects.append(slash(u.position + Vector2(0.0, -4.0), dir, 1.0 if blows % 2 == 0 else -1.0, 3, 24.0, 1.7, CLAW))
			if not target.is_building:
				target.jolt((dir + dir.orthogonal() * (0.6 if blows % 2 == 0 else -0.6)) * 5.0)


## It takes a hit: a Swordsman catches it on the shield.
func hurt() -> void:
	if u.type_id != "swordsman" or _block > 0.0 or u._attack_age < 0.2:
		return
	_block = BLOCK_GAP
	if _seen():
		u.game.sfx.play("shield_block", u.position)
		u.game._effects.append(spray(u.position + u._facing * 10.0 + Vector2(0.0, -4.0), u._facing, 3, HOT, 55.0))


## A soul is on its way to it.
func soul_coming() -> void:
	_souls.append(SOUL_FLIGHT)


## It dies.
func fall() -> void:
	if not _heard():
		return
	var game = u.game
	match u.type_id:
		"swordsman":
			game.sfx.play("knight_fall", u.position)
			game._effects.append(fallen(u, spec.foot, FALL_TIME, -u._facing * 6.0, 2.2))
			game._effects.append(spray(u.position, -u._facing, 5, STEEL, 60.0))
			var thud := plume(_feet() - Vector2(0.0, 5.0), -u._facing, 7, 20.0, 0.7)  # as his back hits
			thud.t = -0.53
			game._effects.append(thud)
		"centaur":
			game.sfx.play("centaur_fall", u.position)
			var slide: Vector2 = u._facing * (34.0 if run > 0.4 else 10.0)  # it goes down with all its speed on
			game._effects.append(fallen(u, spec.foot, FALL_TIME, slide, 2.4))
			for crash in [[0.27, 6, 24.0], [0.53, 11, 38.0]]:  # his chest hits, then all of him
				var dust := plume(_feet() + slide * 0.8 - Vector2(0.0, 10.0), u._facing, crash[1], crash[2], 0.9)
				dust.t = -crash[0]
				game._effects.append(dust)
			game.get_tree().create_timer(0.53, false).timeout.connect(game._shake_at.bind(u.position, 0.4))
		"souldrinker":
			game.sfx.play("soul_fall", u.position)
			game._effects.append(unbound(u, 2 + ceili(fed)))


# --- Effects (main.gd's _effects; drawn by draw_fx) -------------------------------------

## A blade or claws passing: `lines` crescents side by side, sweeping round dir (spin: which way).
static func slash(at: Vector2, dir: Vector2, spin: float, lines: int, reach: float, width: float, color: Color) -> Dictionary:
	return {"kind": "slash", "pos": at, "a": dir.angle(), "spin": spin, "lines": lines, "reach": reach,
			"width": width, "color": color, "t": 0.0, "dur": 0.22}


## Sparks (or grit) thrown forward off a hit, falling as they go.
static func spray(at: Vector2, dir: Vector2, count: int, color: Color, speed: float) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([dir.rotated(randf_range(-0.9, 0.9)) * randf_range(0.35, 1.0) * speed + Vector2(0.0, randf_range(-60.0, -10.0)), randf_range(0.5, 1.0)])
	return {"kind": "spray", "pos": at, "parts": parts, "color": color, "t": 0.0, "dur": 0.38}


## Dust kicked up along dir.
static func plume(at: Vector2, dir: Vector2, count: int, reach: float, dur: float) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([dir.rotated(randf_range(-0.8, 0.8)) * randf_range(0.2, 1.0) * reach, randf_range(3.0, 6.0), randf_range(3.0, 10.0)])
	return {"kind": "plume", "pos": at, "parts": parts, "t": 0.0, "dur": dur}


## A body going down: its drawn death, played over `time` s and sliding by `slide`; then it lies
## there and fades.
static func fallen(unit, foot: float, time: float, slide: Vector2, dur: float) -> Dictionary:
	return {"kind": "fallen", "pos": unit.position, "type": unit.type_id, "r": unit.radius, "facing": unit._facing,
			"color": unit.color, "variant": unit.variant, "foot": foot, "time": time, "slide": slide,
			"t": 0.0, "dur": dur}


## A Souldrinker comes undone: it's drawn up thin into nothing and the souls in it get away.
static func unbound(unit, souls: int) -> Dictionary:
	var parts := []
	for i in souls:
		parts.append([randf() * TAU, randf_range(-1.0, 1.0) * 26.0, randf_range(55.0, 95.0), i * 0.07])
	return {"kind": "unbound", "pos": unit.position, "type": unit.type_id, "r": unit.radius, "facing": unit._facing,
			"color": unit.color, "variant": unit.variant, "souls": parts, "t": 0.0, "dur": 1.5}


static func draw_fx(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	if t < 0.0:
		return  # not yet
	var k: float = t / e.dur
	match e.kind:
		"slash":
			_draw_slash(c, e, k)
		"spray":
			for p in e.parts:
				var life: float = k / p[1]
				if life < 1.0:
					var v: Vector2 = p[0]
					var now: Vector2 = e.pos + v * t + Vector2(0.0, 170.0 * t * t)
					var then: Vector2 = e.pos + v * maxf(t - 0.03, 0.0) + Vector2(0.0, 170.0 * pow(maxf(t - 0.03, 0.0), 2.0))
					c.draw_line(then, now, Color(e.color, 1.0 - life), 1.4)
		"plume":
			var out := 1.0 - (1.0 - k) * (1.0 - k)
			for p in e.parts:
				c.draw_circle(e.pos + p[0] * out + Vector2(0.0, -p[2] * k), p[1] * (0.6 + 1.1 * k), Color(DUST, 0.26 * (1.0 - k)))
		"fallen":
			var f := clampf(t / e.time, 0.0, 1.0)
			var slid: float = 1.0 - pow(1.0 - clampf(t / (e.time * 1.5), 0.0, 1.0), 2.0)
			var foot := Vector2(0.0, e.r * e.foot)
			c.draw_set_transform(e.pos + foot + e.slide * slid, 0.0, Vector2.ONE)
			UnitTypes.draw_body(c, e.type, -foot, e.r, e.facing, Color(e.color, 1.0 - clampf((k - 0.7) / 0.3, 0.0, 1.0)), 0.0,
					"death", minf(f, 0.999), e.variant)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		"unbound":
			_draw_unbound(c, e, t)


static func _draw_slash(c: CanvasItem, e: Dictionary, k: float) -> void:
	var span := 1.25
	var head := lerpf(-span, span, minf(k / 0.45, 1.0))
	var tail := lerpf(-span, span, clampf((k - 0.2) / 0.8, 0.0, 1.0))
	var steps := 12
	for line in e.lines:
		var r: float = e.reach - line * 5.5
		var last := Vector2.ZERO
		for i in steps + 1:
			var f := float(i) / steps
			var a: float = e.a + e.spin * lerpf(tail, head, f)
			var p: Vector2 = e.pos + Vector2(cos(a) * r, sin(a) * r * 0.8)
			if i > 0:  # widest near its leading edge, trailing off to nothing
				var body := sin(f * PI * 0.85 + 0.15)
				c.draw_line(last, p, Color(e.color, 0.45 * f * (1.0 - k)), e.width * 2.4 * body)
				c.draw_line(last, p, Color(e.color.lightened(0.5), 0.95 * f * (1.0 - k)), e.width * 0.8 * body)
			last = p


static func _draw_unbound(c: CanvasItem, e: Dictionary, t: float) -> void:
	var gone := clampf(t / 0.5, 0.0, 1.0)
	if gone < 1.0:
		var foot := Vector2(0.0, e.r * 1.6)
		c.draw_set_transform(e.pos + foot, 0.0, Vector2(1.0 - 0.75 * gone * gone, 1.0 + 0.7 * gone * gone))
		UnitTypes.draw_body(c, e.type, -foot, e.r, e.facing, Color(e.color, 1.0 - gone), 0.9 * gone, "", 0.0, e.variant)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for s in e.souls:
		for j in 9:
			var f: float = (t - s[3] - j * 0.022) / 1.3
			if f <= 0.0 or f >= 1.0:
				continue
			var p: Vector2 = e.pos + Vector2(s[1] * f + sin(s[0] + f * 9.0) * 9.0 * f, -s[2] * f * f - 8.0 * f)
			c.draw_circle(p, 3.0 - 0.28 * j, Color(SOUL, 0.7 * (1.0 - f) * (1.0 - j / 9.0)))
