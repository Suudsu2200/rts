extends RefCounted
## How a unit feels to watch and hear: timing, body motion, footsteps, blows and death, each type
## leaning into its own fantasy.
##   Swordsman    a wall of plate and steel: measured blows, every third one a hammer
##   Centaur      a cavalry charge: hooves, dust, and a lance that arrives with all of it behind it
##   Souldrinker  a predator: it leaps the last stretch, rakes left and right, and swells as it feeds
##   Baloth       a calamity: one claw drawn far back, then the other, and the air itself torn open
## A unit of one of these types owns one of these (unit.gd _feel). Everything here is seen and heard
## only: it reads the unit's state and never changes it, so it can't affect a match.
## (The Treefolk's weight is in unit.gd _heavy_motion and treefolk_fx.gd: its windup is a rule.)

const UnitTypes = preload("res://unit_types.gd")
const BalothFx = preload("res://baloth_fx.gd")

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
	"baloth": {"foot": 1.45, "lead": 0.62, "run_lead": 0.62,
		"before": [[0.3, 1], [0.9, 2], [1.0, 3]],
		"after": [[0.13, 4], [0.34, 5], [0.48, 6], [0.58, 7], [0.68, 8]]},
}
const CHARGE_TIME := 0.8   # s of galloping to look like a charge (unit.gd is_charging decides one)
const FALL_TIME := 0.8     # s a drawn death takes
const WHOOSH_TIME := 0.2   # s before a thrust lands that its whoosh starts: the sound's own length
const SWIPE_TIME := 0.28   # the same for a Baloth's claws
const BLOCK_GAP := 0.3     # s between the rings of a Swordsman's shield
const SOUL_FLIGHT := 0.52  # s a soul takes to reach the Souldrinker (main.gd's "soul" effect)
## Where a Baloth's eyes are in each frame of its sheets, in radii: ahead, to its left, up.
const EYES := {
	"": [Vector3(1.74, 0.0, 1.29)],
	"walk": [Vector3(1.99, -0.1, 1.21), Vector3(2.02, 0.4, 1.15), Vector3(1.94, 0.41, 1.12), Vector3(1.93, 0.17, 1.2),
			Vector3(1.99, -0.1, 1.21), Vector3(2.02, -0.4, 1.17), Vector3(1.93, -0.41, 1.1), Vector3(1.92, -0.17, 1.19)],
	"attack": [Vector3(1.75, 0.0, 1.28), Vector3(1.3, 0.62, 1.27), Vector3(0.84, 0.86, 1.29), Vector3(2.22, 0.2, 0.96), Vector3(2.39, -1.12, 0.82),
			Vector3(2.0, -1.66, 0.75), Vector3(1.78, -1.8, 0.8), Vector3(1.95, -0.92, 1.05), Vector3(1.89, -0.19, 1.22)],
	"attack2": [Vector3(1.75, 0.0, 1.28), Vector3(1.3, -0.62, 1.27), Vector3(0.84, -0.86, 1.29), Vector3(2.22, -0.2, 0.96), Vector3(2.39, 1.12, 0.82),
			Vector3(2.0, 1.66, 0.75), Vector3(1.78, 1.8, 0.8), Vector3(1.95, 0.92, 1.05), Vector3(1.89, 0.19, 1.22)],
}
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
	for sheet in ["death", "leap", "attack2"]:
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
	if u.type_id in ["centaur", "baloth"]:  # timed to the hit itself, coming in or standing
		var before := WHOOSH_TIME if u.type_id == "centaur" else SWIPE_TIME
		var wait := _until_blow()
		if wait > before * 1.5:
			_swung = false
		elif wait <= before and not _swung:
			_swung = true
			if _heard():
				if u.type_id == "centaur":
					u.game.sfx.play("lance_whoosh", u.position, 0.88 if u.is_charging() else 1.0)
				else:
					u.game.sfx.play("baloth_swipe", u.position)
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
	if frame < 0:
		return []
	var sheet := "attack"
	if u.type_id == "baloth":  # one claw, then the other
		var next: int = blows if _p >= 0.0 and u._attack_age > spec.after[-1][0] else blows - 1
		sheet = "attack" if posmod(next, 2) == 0 else "attack2"
	return [sheet, (frame + 0.5) / float(u._tdef[sheet + "_frames"])]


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
		"baloth":
			if back > 0.0:  # it coils away from the blow, then goes with it
				var go := smoothstep(0.9, 1.0, _p)
				off = fwd * (-7.0 * back + 14.0 * go)
				lean = (-0.07 * back + 0.12 * go) * side
				size = Vector2(1.0 - 0.02 * back, 1.0 + 0.03 * back * (1.0 - go))
			elif hit > 0.02:
				var slow := exp(-u._attack_age * 5.0)
				off = fwd * 14.0 * slow + fwd.orthogonal() * (-5.0 if blows % 2 == 0 else 5.0) * hit
				lean = 0.1 * slow * side
				size = Vector2(1.0 + 0.05 * hit, 1.0 - 0.05 * hit)
			elif u._walk >= 0.0:
				var sink := exp(-fposmod(u._walk * 2.0 + 0.5, 1.0) * 4.0)
				size = Vector2(1.0 + 0.015 * sink, 1.0 - 0.035 * sink)
			else:
				size.y = 1.0 + 0.018 * sin(u._cast_clock * 1.7 + u._hover_phase)  # breathing, slow and deep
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
	if u.type_id == "baloth":
		_draw_eyes(body)
	for i in ceili(fed):
		var strength := clampf(fed - i, 0.0, 1.0)
		for j in 4:
			var a: float = u._cast_clock * 2.6 + i * TAU / 3.0 - j * 0.16
			var p := body + Vector2(cos(a) * u.radius * 1.25, sin(a) * u.radius * 0.55 - u.radius * 0.5)
			u.draw_circle(p, 1.9 - 0.35 * j, Color(SOUL, 0.7 * strength * (1.0 - j * 0.22)))


## The fire in a Baloth's eyes: a glow over its face, and tongues of it streaming up and away, held
## to the eyes in its sprite through every pose (EYES).
func _draw_eyes(body: Vector2) -> void:
	var shown: Array = u._anim_state()
	var track: Array = EYES[shown[0]] if EYES.has(shown[0]) else EYES[""]
	var eye: Vector3 = track[clampi(int(shown[1] * track.size()), 0, track.size() - 1)]
	var way := UnitTypes.sprite_frame(u._facing) * TAU / UnitTypes.SPRITE_DIRS
	var fwd := Vector2(cos(way), sin(way) * 0.82)
	var across := Vector2(-sin(way), cos(way) * 0.82)
	var move := motion()
	var foot := Vector2(0.0, u.radius * spec.foot)
	var face: Vector2 = body + foot + ((fwd * eye.x + across * eye.y - Vector2(0.0, eye.z)) * u.radius - foot).rotated(move[1]) * move[2]
	var toward := clampf(sin(way) + 0.8, 0.0, 1.0)  # from behind there's only the light of it
	var rage := 1.0 + 0.7 * exp(-u._attack_age * 3.0) + (0.5 * _p if _p > 0.0 else 0.0)
	var flicker := 1.0 + 0.14 * sin(u._cast_clock * 19.0 + u._hover_phase) + 0.1 * sin(u._cast_clock * 31.0)
	_glow(face, 6.0 * flicker * rage, Color(1.0, 0.32, 0.04, 0.03 + 0.06 * toward))
	for i in 8:
		var ph := fposmod(u._cast_clock * 1.9 + i / 8.0, 1.0)
		var p: Vector2 = face + across * (2.6 if i % 2 == 0 else -2.6) - fwd * ph * 7.0 + Vector2(sin(ph * 7.0 + i * 2.0) * 1.3, -2.0 - ph * 11.0 * rage)
		var heat := Color(1.0, 0.75, 0.25).lerp(Color(1.0, 0.18, 0.02), ph)
		u.draw_circle(p, 1.25 * (1.0 - ph) + 0.25, Color(heat, 0.8 * (1.0 - ph) * (0.25 + 0.75 * toward)))


func _glow(at: Vector2, r: float, color: Color) -> void:
	for i in 3:  # laid over one another: bright in the middle, no hard edge
		u.draw_circle(at, r * (1.0 - 0.28 * i), color)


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
		"baloth":
			if floori(before * 2.0 + 0.5) != floori(after * 2.0 + 0.5):
				u.game.sfx.play("baloth_step", u.position)
				var side: Vector2 = u._facing.orthogonal() * (5.0 if before < 0.5 else -5.0)
				u.game._effects.append(plume(_feet() + side, -u._facing, 3, 9.0, 0.5))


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
		"baloth":  # (whoever is caught in it hangs there a moment: main.gd smash)
			var spin := 1.0 if blows % 2 == 0 else -1.0
			game._effects.append(BalothFx.tears(target.position, dir, spin, u._tdef.smash))
			game._effects.append(slash(u.position + Vector2(0.0, -4.0), dir, spin, 3, 34.0, 2.6, BalothFx.HOT))
			game._effects.append(spray(at, (dir - dir.orthogonal() * spin * 0.8).normalized(), 12, BalothFx.RIM.lightened(0.3), 130.0))
			game._shake_at(u.position, 0.35)
			if target.is_building:
				target.jolt(dir * 4.0)
				game._add_debris(at, Color(0.5, 0.47, 0.42), 11.0)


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
		"baloth":
			game.sfx.play("baloth_fall", u.position)
			game._effects.append(BalothFx.devoured(u, spec.foot))
			game.get_tree().create_timer(BalothFx.DEATH_TIME + BalothFx.DEVOUR, false).timeout.connect(game._shake_at.bind(u.position, 0.7))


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
