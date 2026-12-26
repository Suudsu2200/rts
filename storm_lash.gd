extends RefCounted
## An Arcane Tempest's lightning: the rules of it, and how it's drawn.
##
## A small black cloud gathers just over its head (unit.gd: `charge`, taking `raise` s), and stays there while the lightning
## out of it whips
## across the ground from one side of its target to the other: a line `sweep` px long, square on to the way it's looking,
## over in sweep_time s. It's aimed at where the target's going, not where he was, and whoever it's aimed at doesn't get out of
## it. Every other ground foe within `reach` px of where it touches is hurt too, once each; an enemy's building as well (and
## building_bonus). The next one goes back the other way. So it's at its best against men side by side. The Tempest hangs still
## for it: told to move, stunned, or killed, it stops there.
##
## It's one of main.gd's _effects ("lash"), moved on the logic step; nothing here is random but the drawing, so every player's
## game does the same thing.

const UnitTypes = preload("res://unit_types.gd")
const FeatsFx = preload("res://feats_fx.gd")
const UnitFeel = preload("res://unit_feel.gd")
const Tempest = preload("res://tempest_fx.gd")
const BY := Vector2(36.0, -13.0)   # px from the top of the storm to its cloud: to the side it's aiming, so the lightning's clear of its eyes
const THINS := 0.45           # s the cloud takes to go
## What the cloud's made of: [where, how big], px
const LOBES := [[Vector2(-20, 3), 7.0], [Vector2(20, 2), 7.5], [Vector2(-12, -1), 9.5], [Vector2(13, -2), 10.0], [Vector2(-3, -5), 11.5], [Vector2(6, -6), 10.5], [Vector2(1, 3), 10.0]]
const BURNS := 1.0            # s a flame it leaves lasts, more or less
const HOLDS := 45.0           # px: as far as the one it's aimed at can be from the middle of it, and still be struck
const COOLS := 1.3            # s the mark on the ground takes to go out


## Where the next one starts and ends: [from, to, side].
static func line(u, target) -> Array:
	var way: Vector2 = target.position - u.position
	if not target.is_building and target._moved:  # where he'll be when it gets to him
		way += target._facing * float(target._speed) * float(u._tdef.sweep_time) * 0.5
	if target.is_building:
		way = way.limit_length(u.gap_to(target) + u.radius + 6.0)
	var dir: Vector2 = way.normalized() if way != Vector2.ZERO else Vector2(u._facing)
	var side: float = -float(u.lash.get("side", -1.0))
	var half: Vector2 = Vector2(-dir.y, dir.x) * side * float(u._tdef.sweep) * 0.5
	return [u.position + way + half, u.position + way - half, side]


static func loose(game, u, target) -> void:
	var t: Dictionary = u._tdef
	var l := line(u, target)
	u.lash = {"kind": "lash", "pos": (l[0] + l[1]) * 0.5, "from": l[0], "to": l[1], "side": l[2], "stood": u.position, "sweep": t.sweep_time,
			"owner": u.player_id, "shooter": u, "type": u.type_id, "hue": Color(u.color, 1.0).lightened(0.15), "hit": [], "mark": target.get_instance_id(), "mouth": u.position + Tempest.crown(u), "at": 0.0, "over": false,
			"t": 0.0, "dur": t.sweep_time + COOLS}
	game._effects.append(u.lash)
	if not u.cloud.is_empty():
		u.lash.mouth = u.cloud.pos + u.cloud.up + Vector2(0.0, 6.0)
		u.cloud.lash = u.lash
		u.cloud.dur = u.cloud.t + float(t.sweep_time) + THINS
	if u.player_id == game.HUMAN or game.is_visible_at(u.position):
		game.sfx.play(t.attack_sound, u.position)


## One logic step of its cloud gathering by its head. If it's called off, it thins out again.
static func gather(game, u) -> void:
	var e: Dictionary = u.cloud
	if e.is_empty() or not e.lash.is_empty() or e.t >= e.dur - THINS * 0.7:
		e = {"kind": "stormcloud", "pos": u.position, "up": Vector2.ZERO, "side": -1.0 if u._facing.x < 0.0 else 1.0, "owner": u.player_id, "hue": Color(u.color, 1.0).lightened(0.15), "lash": {},
				"forms": u._tdef.raise, "seed": u.get_instance_id() % 97, "t": 0.0, "dur": 1.0}
		u.cloud = e
		game._effects.append(e)
		e.up = _by(u, e.side)
	e.pos = u.position
	e.up = e.up.lerp(_by(u, e.side), 0.3)
	e.dur = e.t + THINS


static func _by(u, side: float) -> Vector2:
	return Tempest.crown(u) + Vector2(BY.x * side, BY.y)


## Where it's touching, t s in.
static func tip(e: Dictionary, t: float) -> Vector2:
	return e.from.lerp(e.to, clampf(t / e.sweep, 0.0, 1.0))


## It leaves off where it's got to.
static func stop(e: Dictionary) -> void:
	if e.over:
		return
	e.over = true
	e.to = tip(e, e.at)
	e.sweep = maxf(e.at, 0.01)
	e.dur = minf(e.dur, e.t + COOLS)


## One logic step of it.
static func step(game, e: Dictionary) -> void:
	if e.over:
		return
	if not is_instance_valid(e.shooter) or e.shooter.dead or e.shooter._stunned > 0.0 or e.shooter.position.distance_to(e.stood) > 60.0:
		stop(e)
		return
	var t: Dictionary = UnitTypes.get_type(e.type)
	var a := tip(e, e.at)
	var b := tip(e, e.t)
	var crossing: bool = e.at < e.sweep * 0.5 and e.t >= e.sweep * 0.5
	e.at = minf(e.t, e.sweep)
	for o in game.units_near((a + b) * 0.5, a.distance_to(b) * 0.5 + t.reach + HOLDS):
		if o.player_id == e.owner or o.dead or o.flying or e.hit.has(o.get_instance_id()):
			continue
		var marked: bool = crossing and o.get_instance_id() == e.mark and o.position.distance_to(e.pos) <= HOLDS
		if not marked and Geometry2D.get_closest_point_to_segment(o.position, a, b).distance_to(o.position) > t.reach + o.radius * 0.85:
			continue
		e.hit.append(o.get_instance_id())
		o.take_damage(t.damage, e.owner)
		if o.dead:
			e.shooter.kills += 1
		else:
			o.jolt((e.to - e.from).normalized() * 6.0)
		if _visible(game, o.position):
			game.sfx.play("storm_hit", o.position)
			game._effects.append(UnitFeel.spray(o.position, (e.to - e.from).normalized(), 5, e.hue.lightened(0.5), 100.0))
	for o in game.buildings.duplicate():
		if o.player_id == e.owner or o.dead or e.hit.has(o.get_instance_id()):
			continue
		var near := b.clamp(o.position - Vector2.ONE * o.half, o.position + Vector2.ONE * o.half)
		if near.distance_to(b) <= t.reach:
			e.hit.append(o.get_instance_id())
			o.take_damage(t.damage * (1.0 + t.get("building_bonus", 0.0)), e.owner)
	if e.t >= e.sweep:
		e.over = true


static func _visible(game, at: Vector2) -> bool:
	return game.in_view(at) and game.is_visible_at(at)


static func _r(i: int, salt: int) -> float:
	return fposmod(sin(i * 12.9898 + salt * 78.233) * 43758.5453, 1.0)


## The line it's burnt into the ground so far: white-hot behind the tip, then its owner's colour, then only black.
static func draw_ground(c: CanvasItem, e: Dictionary) -> void:
	var done := clampf(e.t / e.sweep, 0.0, 1.0)
	var pts := PackedVector2Array()
	var black := PackedColorArray()
	var glow := PackedColorArray()
	var hot := PackedColorArray()
	var across: Vector2 = (e.to - e.from).orthogonal().normalized()
	for i in 21:
		var f := minf(i / 20.0, done)
		var age: float = e.t - f * e.sweep
		pts.append(e.from.lerp(e.to, f) + across * (_r(i, 3) - 0.5) * 6.0)
		var left := 1.0 - smoothstep(COOLS * 0.35, COOLS, age)
		black.append(Color(0.03, 0.03, 0.03, 0.55 * left))
		glow.append(Color(e.hue, 0.75 * (1.0 - smoothstep(0.1, COOLS * 0.75, age))))
		hot.append(Color(1.0, 1.0, 1.0, 1.0 - smoothstep(0.0, 0.28, age)))
		if f >= done:
			break
	if pts.size() > 1:
		c.draw_polyline_colors(pts, black, 11.0)
		c.draw_polyline_colors(pts, glow, 5.0)
		c.draw_polyline_colors(pts, hot, 2.4)
	_flames(c, e)
	if e.t < e.sweep:
		var at := tip(e, e.t)
		c.draw_set_transform(at, 0.0, Vector2(1.0, 0.55))
		for i in 4:
			c.draw_circle(Vector2.ZERO, 34.0 - 7.0 * i, Color(e.hue.lightened(0.15 * i), 0.13))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## The bolt, down out of the cloud: only the one, and it jumps about.
static func draw(c: CanvasItem, e: Dictionary) -> void:
	if e.t >= e.sweep:
		return
	var from: Vector2 = e.mouth
	var to := tip(e, e.t)
	var beat := floori(e.t * 24.0)
	_bolt(c, from, to, beat, e.hue)
	for i in 3:
		c.draw_circle(to, 9.0 - 3.0 * i, Color(e.hue.lightened(0.4 * i), 0.35 + 0.2 * i))


## How much there is of it (0 to 1), and how lit up it is.
static func _state(e: Dictionary) -> Array:
	var there := smoothstep(0.0, float(e.forms) * 0.8, e.t) * clampf((e.dur - e.t) / THINS, 0.0, 1.0)
	var s: Dictionary = e.lash
	if s.is_empty():
		return [there, 0.45 * smoothstep(float(e.forms) * 0.4, float(e.forms), e.t)]
	return [there, 1.0 if s.t < s.sweep else maxf(1.0 - (s.t - s.sweep) * 5.0, 0.0)]


static func draw_cloud(c: CanvasItem, e: Dictionary) -> void:
	var s := _state(e)
	var on: float = s[0]
	var lit: float = s[1]
	if on <= 0.01:
		return
	var at: Vector2 = e.pos + e.up
	var wide := lerpf(0.45, 1.0, on)
	lit *= 0.75 + 0.25 * sin(e.t * 61.0 + e.seed)
	Tempest._puff(c, at, 40.0 * wide, 21.0 * wide, Color(Tempest.NIGHT, 0.7 * on))
	for pass_ in 3:  # the dark of it; the smoke it's made of, always rolling; and what light there is on top
		for i in LOBES.size():
			var k: Array = LOBES[i]
			var r: float = k[1] * wide * (1.0 + 0.1 * sin(e.t * 6.0 + i * 1.9))
			var p: Vector2 = at + k[0] * wide + Vector2(cos(e.t * 4.0 + i * 2.3), sin(e.t * 4.0 + i * 2.3) * 0.6) * 1.8
			if pass_ == 0:
				Tempest._puff(c, p, r * 1.55, r * 1.35, Color(Tempest.NIGHT.darkened(0.3), 0.9 * on))
			elif pass_ == 1:
				Tempest._puff(c, p + Vector2(0.0, -0.15 * r), r * 1.15, r * 0.95, Color(Tempest.SLATE.darkened(0.35).lerp(e.hue, 0.22 * lit), 0.85 * on))
			else:
				Tempest._puff(c, p + Vector2(-0.15, -0.5) * r, r * 1.15, r * 0.7, Color(Tempest.ASH.darkened(0.15).lerp(e.hue.lightened(0.4), 0.5 * lit), (0.24 + 0.16 * lit) * on))
	Tempest._puff(c, at + Vector2(0.0, 6.0), 25.0 * wide, 11.0 * wide, Color(e.hue, 0.95 * lit * on))        # lit from below, where it comes out
	Tempest._puff(c, at + Vector2(0.0, 7.0), 11.0 * wide, 6.0 * wide, Color(1.0, 1.0, 1.0, lit * lit * on))


static func _bolt(c: CanvasItem, from: Vector2, to: Vector2, beat: int, hue: Color) -> void:
	var long := from.distance_to(to)
	var n := clampi(int(long / 15.0), 3, 16)
	var side := (to - from).orthogonal().normalized()
	var pts := PackedVector2Array([from])
	for i in range(1, n):
		var f := i / float(n)
		pts.append(from.lerp(to, f) + side * (_r(beat * 17 + i, 5) - 0.5) * minf(long * 0.12, 15.0))
	pts.append(to)
	c.draw_polyline(pts, Color(hue, 0.22), 11.0)
	c.draw_polyline(pts, Color(hue, 0.85), 5.0)
	c.draw_polyline(pts, Color(1.0, 1.0, 1.0, 1.0), 2.4)


## What it leaves alight behind it: small flames, that lean and lick, and are out in BURNS s. They don't hurt anybody.
static func _flames(c: CanvasItem, e: Dictionary) -> void:
	var pts := PackedVector2Array()
	var hues := PackedColorArray()
	var long: float = e.from.distance_to(e.to)
	var n := int(long / 6.0)
	for i in n + 1:
		var f := i / float(maxi(n, 1))
		var age: float = e.t - f * e.sweep
		var lasts := BURNS * (0.7 + 0.5 * _r(i, 31))
		if age < 0.0 or age > lasts:
			continue
		var k := age / lasts
		var high := (7.0 + 9.0 * _r(i, 32)) * minf(age * 14.0, 1.0) * (1.0 - k * k) * (0.8 + 0.2 * sin(e.t * 23.0 + i * 2.3))
		var foot: Vector2 = e.from.lerp(e.to, f) + Vector2(_r(i, 33) - 0.5, _r(i, 34) - 0.5) * 11.0
		var lean := sin(e.t * 9.0 + i * 1.7) * 2.6
		for j in 3:  # red outside, then orange, then nearly white
			var s: float = [1.0, 0.7, 0.38][j]
			var hue: Color = [Color(0.95, 0.26, 0.05, 0.75), Color(1.0, 0.6, 0.12, 0.9), Color(1.0, 0.94, 0.68, 0.95)][j]
			hue.a *= 1.0 - k * k * k
			var w := high * 0.36 * s
			var top := foot + Vector2(lean * s, -high * s)
			var dim := Color(hue, hue.a * 0.35)
			pts.append_array(PackedVector2Array([foot + Vector2(-w, -w * 0.5), top, foot + Vector2(w, -w * 0.5), foot + Vector2(-w, -w * 0.5), foot + Vector2(w, -w * 0.5), foot + Vector2(0.0, w * 0.6)]))
			hues.append_array(PackedColorArray([hue, dim, hue, hue, hue, hue]))
	if not pts.is_empty():
		var order := PackedInt32Array()
		order.resize(pts.size())
		for i in pts.size():
			order[i] = i
		RenderingServer.canvas_item_add_triangle_array(c.get_canvas_item(), order, pts, hues)
