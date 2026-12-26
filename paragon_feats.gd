extends RefCounted
## What the crowned can do to you. (Taking the crown is paragon.gd's; this is what comes after.)
##
##   Swordsman   every cut lands on everyone in front of him (paragon.gd cleave), and throws them.
##   Archer      his arrows don't stop: everyone on the line, up to `pierce` px past the one he shot at, takes
##               `pierce_share` of it. Dawnshot: he draws for a second and a half, and one arrow goes through everything
##               there is, on the ground or off it, for `length` px.
##   Mage        his stars burst: `burst_share` on everyone within `burst_reach` px. Fallen Star: he takes hold of one
##               that's a long way off, and pulls it down on the spot.
##   Cleric      she mends the one she's tending and `tends` more. She never lifts a hand to anyone; the light does it for
##               her: every `smite_every` s it falls on the nearest foe within `smite_range` px, for `smite` to everyone within
##               `smite_reach` px of him. Hold the Vigil: a ring of the shrine's own fires where she stands; for `time` s
##               nobody of hers inside it can be brought below one health.
##
## Rules run on the logic step and are never random. Everything with a body in the world while it happens is an effect of
## kind "argent" in main.gd's _effects: step() is its rule, draw_ground() and draw() how it looks. None of it stays longer than it's needed.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")
const Seraph = preload("res://seraph.gd")
const FLAME := preload("res://assets/buildings/vigil_flame.png")
const IDS := ["dawnshot", "fallen_star", "hold_vigil"]
const CALLS := {"dawnshot": "dawnshot_draw", "fallen_star": "star_called"}   # what's heard as they start
const ARGENT := Color(0.62, 0.77, 1.0)
const PALE := Color(0.92, 0.96, 1.0)
const DEEP := Color(0.3, 0.45, 0.95)
const EARTH := Color(0.1, 0.09, 0.1)
const FLAT := 0.62           # how far a circle on the ground is squashed
const BOLT := 1500.0         # px/s, Dawnshot
const FALLING := 0.6         # s a Fallen Star can be seen coming
const SMITES := 0.26         # s from the light finding him to it falling
const FIRES := 14            # round a held Vigil


# --- Their strikes --------------------------------------------------------------------

## An arrow goes on through. Returns the kills.
static func pierce(o, struck) -> int:
	var game = o.game
	var dir: Vector2 = (struck.position - o.position).normalized()
	var far: float = o.position.distance_to(struck.position) + float(o._tdef.pierce)
	var kills := 0
	for f in game.units_near(o.position + dir * far * 0.5, far * 0.5 + 30.0):
		if f == struck or f.dead or f.player_id == o.player_id or _off_line(f.position, o.position, dir, far) > f.radius + 5.0:
			continue
		f.hitstop(dir * 12.0)
		f.take_damage(o.attack_damage(f) * float(o._tdef.pierce_share), o.player_id)
		if f.dead:
			kills += 1
	if not struck.is_building and not struck.dead:
		struck.hitstop(dir * 15.0)
	return kills


## A star bursts on whoever it hit. Returns the kills.
static func star_burst(o, struck, at: Vector2) -> int:
	var kills := 0
	var reach: float = o._tdef.burst_reach
	for f in o.game.units_near(at, reach + 24.0):
		if f == struck or f.dead or f.player_id == o.player_id or f.pick_point().distance_to(at) > reach + f.radius:
			continue
		f.hitstop((f.position - at).normalized() * 12.0)
		f.take_damage(o.attack_damage(f) * float(o._tdef.burst_share), o.player_id)
		if f.dead:
			kills += 1
	if o.game.is_valid_target(struck) and not struck.is_building:
		struck.hitstop((at - o.position).normalized() * 13.0)
	return kills


## The light looks for somebody. True if it found him.
static func smite(o) -> bool:
	var best = null
	var best_d: float = o._tdef.smite_range
	for f in o.game.units_near(o.position, best_d + 24.0):
		if f.player_id == o.player_id or f.dead:
			continue
		var d: float = o.gap_to(f)
		if d < best_d:
			best_d = d
			best = f
	if best == null:
		return false
	o.game._effects.append({"kind": "argent", "what": "smite", "pos": best.position, "on": best, "owner": o.player_id, "by": o,
			"damage": o._tdef.smite, "reach": o._tdef.smite_reach, "landed": false, "t": 0.0, "dur": SMITES + 0.55})
	return true


## How far p is off the line from `from` along dir, far px long. INF behind it or past its end.
static func _off_line(p: Vector2, from: Vector2, dir: Vector2, far: float) -> float:
	var along: float = (p - from).dot(dir)
	return absf((p - from).dot(dir.orthogonal())) if along > 0.0 and along < far else INF


# --- What they do when they're asked ------------------------------------------------------

## main.gd cast_ability.
static func cast(game, u, id: String, at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES[id]
	var heard: bool = u.player_id == game.HUMAN or game.is_visible_at(u.position)
	match id:
		"dawnshot":
			var dir: Vector2 = (at - u.position).normalized() if at.distance_to(u.position) > 1.0 else u._facing
			game._effects.append({"kind": "argent", "what": "dawn", "pos": u.position, "dir": dir, "far": ab.length, "wide": ab.radius,
					"damage": ab.damage, "stone": ab.buildings, "owner": u.player_id, "by": u, "hit": [], "lift": Vector2(0.0, -u.radius * 1.1), "t": 0.0, "dur": ab.length / BOLT + 1.1})
			if heard:
				game.sfx.play("dawnshot", u.position)
				game._effects.append(BitsFx.ring(u.position + dir * 14.0, 64.0, PALE, 0.5))
				game._effects.append(FeatsFx.gust(u.position + Vector2(0.0, u.radius * 1.5), 52.0, 18))
				game._shake_at(u.position, 0.55)
			u.jolt(dir * -13.0)
		"fallen_star":
			game._effects.append({"kind": "argent", "what": "star", "pos": at, "radius": ab.radius, "damage": ab.damage, "stone": ab.buildings,
					"delay": ab.delay, "owner": u.player_id, "by": u, "landed": false, "whistled": false, "seed": u.position.x + at.y, "t": 0.0, "dur": ab.delay + 2.6})
		"hold_vigil":
			game._effects.append({"kind": "argent", "what": "hold", "pos": u.position + Vector2(0.0, 8.0), "radius": ab.radius, "owner": u.player_id, "t": 0.0, "dur": ab.time, "saved": []})
			if heard:
				game.sfx.play("hold_vigil", u.position)
				game._effects.append(BitsFx.ring(u.position + Vector2(0.0, 12.0), ab.radius, PALE, 0.7))
				game._shake_at(u.position, 0.2)


## One logic step of an "argent" effect (e.t has moved on already).
static func step(game, e: Dictionary, delta: float) -> void:
	match e.what:
		"dawn":
			var front: float = minf(e.t * BOLT, e.far)
			if e.t - delta >= e.far / BOLT:
				return
			var kills := 0
			for f in game.units_near(e.pos + e.dir * front * 0.5, front * 0.5 + 40.0):
				if f.player_id == e.owner or f.dead or e.hit.has(f) or _off_line(f.position, e.pos, e.dir, front) > f.radius + e.wide:
					continue
				e.hit.append(f)
				f.hitstop(e.dir * 18.0)
				f.take_damage(e.damage, e.owner)
				if f.dead:
					kills += 1
			for b in game.buildings:
				if b.player_id == e.owner or b.dead or e.hit.has(b) or _off_line(b.position, e.pos, e.dir, front) > b.half + e.wide:
					continue
				e.hit.append(b)
				b.take_damage(e.damage * e.stone, e.owner)
			if kills > 0 and game.is_valid_target(e.by):
				e.by.kills += kills
		"star":
			var heard: bool = e.owner == game.HUMAN or game.is_visible_at(e.pos)
			if not e.whistled and e.t >= e.delay - FALLING:
				e.whistled = true
				if heard:
					game.sfx.play("star_falls", e.pos)
			if e.landed or e.t < e.delay:
				return
			e.landed = true
			var kills := 0
			for f in game.units_near(e.pos, e.radius + 24.0):
				if f.player_id == e.owner or f.dead or f.position.distance_to(e.pos) > e.radius + f.radius * 0.5:
					continue
				f.hitstop((f.position - e.pos).normalized() * 24.0)
				f.take_damage(e.damage, e.owner)
				if f.dead:
					kills += 1
			for b in game.buildings:
				if b.player_id != e.owner and not b.dead and b.edge_dist(e.pos) <= e.radius:
					b.take_damage(e.damage * e.stone, e.owner)
			if kills > 0 and game.is_valid_target(e.by):
				e.by.kills += kills
			if heard:
				game.sfx.play("star_lands", e.pos)
				game._shake_at(e.pos, 1.0)
				for i in 2:
					var wave := BitsFx.ring(e.pos, e.radius * (1.25 + 0.4 * i), PALE if i == 0 else ARGENT, 0.6 + 0.2 * i)
					wave.t = -0.09 * i
					game._effects.append(wave)
				game._effects.append(BitsFx.burst("dot", e.pos, Vector2.UP, 1.35, 40, 330.0, 1.9, 0.9, PALE, DEEP, 420.0, 16.0))
				game._effects.append(FeatsFx.gust(e.pos, e.radius * 1.2, 26))
				game._add_debris(e.pos, Color(0.4, 0.38, 0.4), 15.0)
		"smite":
			if e.landed:
				return
			if game.is_valid_target(e.on):
				e.pos = e.on.position
			if e.t < SMITES:
				return
			e.landed = true
			var kills := 0
			for f in game.units_near(e.pos, e.reach + 24.0):
				if f.player_id == e.owner or f.dead or f.position.distance_to(e.pos) > e.reach + f.radius * 0.5:
					continue
				f.hitstop((f.position - e.pos).normalized() * 9.0)
				f.take_damage(e.damage, e.owner)
				if f.dead:
					kills += 1
			if kills > 0 and game.is_valid_target(e.by):
				e.by.kills += kills
			if e.owner == game.HUMAN or game.is_visible_at(e.pos):
				game.sfx.play("smite", e.pos)
				game._shake_at(e.pos, 0.24)
				game._effects.append(BitsFx.ring(e.pos + Vector2(0.0, 7.0), e.reach * 1.5, PALE, 0.45))
				game._effects.append(BitsFx.burst("dot", e.pos, Vector2.UP, 1.3, 14, 170.0, 1.4, 0.6, PALE, ARGENT, 260.0))
		"hold":
			for o in game.units_near(e.pos, e.radius + 24.0):
				if o.player_id == e.owner and not o.dead and o.position.distance_to(e.pos) <= e.radius + o.radius * 0.5:
					o.held_on = 0.12


## Somebody of theirs should have died just now, and didn't (unit.gd).
static func spared(o) -> void:
	if o._spared > 0.0 or not (o.player_id == o.game.HUMAN or o.game.is_visible_at(o.position)):
		return
	o._spared = 0.5
	o.game._effects.append(BitsFx.burst("dot", o.position, Vector2.UP, 1.0, 9, 70.0, 1.4, 0.6, PALE, ARGENT, -50.0, 6.0))


# --- How a strike looks (unit_feel.gd struck and landed) ------------------------------------

static func strike(u, target, at: Vector2, dir: Vector2) -> void:
	var fx: Array = u.game._effects
	var feet: Vector2 = u.position + Vector2(0.0, u.radius * 1.2)
	match u.type_id:
		"paragon_swordsman":  # the cut goes on without the sword
			var reach: float = u.radius + u._tdef.cleave_reach
			fx.append({"kind": "argent", "what": "wave", "pos": u.position + Vector2(0.0, 2.0), "a": dir.angle(), "spin": 1.0 if u._feel.blows % 2 == 0 else -1.0, "reach": reach, "owner": u.player_id, "t": 0.0, "dur": 0.42})
			fx.append({"kind": "argent", "what": "scar", "pos": feet, "a": dir.angle(), "spin": 1.0 if u._feel.blows % 2 == 0 else -1.0, "reach": reach * 0.95, "owner": u.player_id, "t": 0.0, "dur": 1.3})
			fx.append(BitsFx.burst("dot", at, dir, 0.9, 16, 260.0, 1.5, 0.45, PALE, ARGENT, 240.0))
			fx.append(FeatsFx.gust(feet + dir * reach * 0.7, 34.0, 14))
			u.game._shake_at(u.position, 0.55)
			if target.is_building:
				target.jolt(dir * 5.0)
				u.game._add_debris(at, Color(0.5, 0.47, 0.42), 12.0)
			else:
				target.hitstop(dir * 18.0)
		"paragon_archer":
			var from: Vector2 = u.position + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing) - Vector2(0.0, 6.0)
			var hit: Vector2 = target.pick_point() if not target.is_building else at + dir * 6.0
			var end: Vector2 = hit + (hit - from).normalized() * float(u._tdef.pierce) * (0.12 if target.is_building else 1.0)
			fx.append({"kind": "argent", "what": "lance", "pos": from, "hit": hit, "to": end, "owner": u.player_id, "t": 0.0, "dur": 0.5})
			fx.append(BitsFx.burst("dot", hit, dir, 0.45, 16, 330.0, 1.5, 0.45, PALE, ARGENT, 160.0))
			fx.append(FeatsFx.gust(feet - dir * 4.0, 24.0, 8))
			u.game._shake_at(u.position, 0.25)
		"paragon_mage":
			var gem: Vector2 = u.position + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing) - Vector2(0.0, 8.0)
			fx.append({"kind": "argent", "what": "flash", "pos": gem, "size": 26.0, "owner": u.player_id, "t": 0.0, "dur": 0.3})
			fx.append(BitsFx.burst("star", gem, dir, 0.7, 9, 150.0, 3.0, 0.5, PALE, ARGENT, 0.0))
			fx.append(FeatsFx.gust(feet, 26.0, 9))
			u.game._shake_at(u.position, 0.14)


static func landed(u, at: Vector2) -> void:
	var fx: Array = u.game._effects
	var reach: float = u._tdef.burst_reach
	fx.append({"kind": "argent", "what": "flash", "pos": at, "size": reach * 1.15, "owner": u.player_id, "t": 0.0, "dur": 0.45})
	fx.append({"kind": "argent", "what": "cracks", "pos": at + Vector2(0.0, 8.0), "size": reach, "seed": at.x + at.y, "owner": u.player_id, "t": 0.0, "dur": 1.4})
	fx.append(BitsFx.ring(at + Vector2(0.0, 8.0), reach * 1.2, PALE, 0.5))
	fx.append(BitsFx.burst("dot", at, Vector2.UP, 1.4, 18, 230.0, 1.6, 0.6, PALE, DEEP, 330.0))
	fx.append(FeatsFx.gust(at + Vector2(0.0, 8.0), reach * 0.9, 12))
	u.game._shake_at(at, 0.36)


## The Mage's star fills up: p (0..1) of the way to going. Light runs in to it from all round.
static func gather(u, body: Vector2, p: float) -> void:
	var gem: Vector2 = body + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing) * Vector2(0.75, 0.75) - Vector2(0.0, 10.0)
	for i in 4:
		u.draw_circle(gem, (15.0 - 3.4 * i) * p * (1.0 + 0.06 * sin(u._cast_clock * 41.0)), Color(ARGENT, 0.07 * p))
	for i in 12:
		var ph := fposmod(u._cast_clock * 1.9 + i / 12.0, 1.0)
		var from := Vector2.from_angle(i * 2.4 + ph * 1.6) * 34.0 * (1.0 - ph)
		u.draw_line(gem + from, gem + from * 0.78, Color(PALE, 0.8 * p * ph), 1.3, true)


# --- Looks ----------------------------------------------------------------------------

static func _shown(game, e: Dictionary) -> bool:
	return e.owner == game.HUMAN or game.is_visible_at(e.pos)


## Under everyone (main.gd _draw_ground_fire).
static func draw_ground(game, c: CanvasItem, e: Dictionary) -> void:
	if not _shown(game, e) or e.t < 0.0:
		return
	match e.what:
		"star":
			_draw_star_ground(c, e)
		"hold":
			_draw_hold_ground(c, e)
		"scar":
			var k: float = e.t / e.dur
			var pts := PackedVector2Array()
			for i in 17:
				pts.append(e.pos + Vector2.from_angle(e.a + (i / 8.0 - 1.0) * 1.2) * e.reach * Vector2(1.0, 0.82))
			var wide := 4.5 * minf(k * 12.0, 1.0)
			for i in 16:  # deep in the middle, nothing at the ends
				var w := wide * sin((i + 0.5) / 16.0 * PI)
				c.draw_line(pts[i], pts[i + 1], Color(EARTH, 0.5 * (1.0 - k)), w)
				c.draw_line(pts[i], pts[i + 1], Color(ARGENT, 0.9 * pow(1.0 - k, 2.5)), w * 0.45)
		"cracks":
			_cracks(c, e.pos, e.size * 0.85, 9, e.seed, e.t / e.dur, 1.0)


## Over everyone (main.gd _draw_overlay_now).
static func draw(game, c: CanvasItem, e: Dictionary) -> void:
	if e.t < 0.0 or (e.what != "dawn" and not _shown(game, e)):
		return
	var k: float = e.t / e.dur
	match e.what:
		"wave":
			_draw_wave(c, e, k)
		"lance":
			var way: Vector2 = (e.to - e.pos).normalized()
			var tail: Vector2 = e.pos.lerp(e.to, smoothstep(0.1, 1.0, k) * 0.85)
			var left := (1.0 - k) * (1.0 - k)
			_blade(c, tail, e.to, 9.0 * left, Color(DEEP, 0.3))
			_blade(c, tail, e.to, 5.0 * left, Color(ARGENT, 0.8))
			_blade(c, tail, e.to, 2.2 * left + 0.3, Color(PALE, 1.0 - k))
			for i in 3:  # the air opens round it where it left, and where it went in
				var at: Vector2 = [e.pos + way * 9.0, e.hit - way * 4.0, e.hit + way * 9.0][i]
				_hoop(c, at, way, lerpf(4.0, [17.0, 21.0, 13.0][i], sqrt(k)), Color(PALE, 0.75 * left), 1.6)
		"flash":
			var r: float = e.size * (0.5 + 0.5 * sqrt(k))
			var on := (1.0 - k) * (1.0 - k)
			for i in 4:
				c.draw_circle(e.pos, r * (0.75 - 0.15 * i), Color(ARGENT, 0.16 * on))
			_rays(c, e.pos, r, 8, 0.3, on)
		"dawn":
			_draw_dawn(c, e)
		"star":
			_draw_star(c, e)
		"smite":
			_draw_smite(c, e)
		"blade":  # a dead Seraphim's sword
			Seraph.draw_dying(c, e)
		"hold":
			for i in FIRES:
				var a: float = i * TAU / FIRES
				var at: Vector2 = e.pos + Vector2(cos(a), sin(a) * FLAT) * e.radius
				var on := clampf(e.t * 5.0 - i * 0.08, 0.0, 1.0) * clampf((e.dur - e.t) * 2.5 - i * 0.05, 0.0, 1.0)
				if on > 0.0:
					var f := int(e.t * 11.0 + i * 5) % 24
					var size := Vector2(14.0, 22.0) * (0.5 + 0.5 * on)
					c.draw_circle(at, 6.0, Color(ARGENT, 0.1 * on))
					c.draw_texture_rect_region(FLAME, Rect2(at - Vector2(size.x * 0.5, size.y * 0.84), size), Rect2((f % 8) * 56.0, (f / 8) * 88.0, 56.0, 88.0), Color(1.0, 1.0, 1.0, on))


## A long diamond, thickest a third of the way from its head.
static func _blade(c: CanvasItem, tail: Vector2, head: Vector2, wide: float, color: Color) -> void:
	if tail.distance_squared_to(head) < 4.0 or wide < 0.15:
		return
	var side: Vector2 = (head - tail).normalized().orthogonal() * wide * 0.5
	var mid: Vector2 = tail.lerp(head, 0.72)
	c.draw_colored_polygon(PackedVector2Array([tail, mid + side, head, mid - side]), color)


## A ring seen from the side: what something leaves as it goes through the air along `way`.
static func _hoop(c: CanvasItem, at: Vector2, way: Vector2, r: float, color: Color, wide: float) -> void:
	c.draw_set_transform(at, way.angle(), Vector2(0.36, 1.0))
	c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 28, color, wide, true)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func _rays(c: CanvasItem, at: Vector2, r: float, n: int, turn: float, on: float) -> void:
	for i in n:
		var way := Vector2.from_angle(turn + i * TAU / n)
		var out := r * (1.0 if i % 2 == 0 else 0.55)
		var side := way.orthogonal() * r * 0.07
		c.draw_colored_polygon(PackedVector2Array([at - side, at + way * out, at + side]), Color(PALE, 0.9 * on))
	c.draw_circle(at, r * 0.2, Color(1.0, 1.0, 1.0, on))


## The ground, broken: n cracks from `at`, with the light still in them.
static func _cracks(c: CanvasItem, at: Vector2, r: float, n: int, key: float, k: float, wide: float) -> void:
	var out := 1.0 - pow(1.0 - minf(k * 7.0, 1.0), 3.0)
	var dark := 1.0 - smoothstep(0.55, 1.0, k)
	var light := pow(1.0 - k, 3.0)
	for i in n:
		var a := i * TAU / n + 0.35 * sin(key + i * 7.3)
		var far := r * out * (0.75 + 0.25 * sin(key * 1.7 + i * 4.1))
		var last := at
		for q in 4:
			var f := (q + 1) / 4.0
			var next: Vector2 = at + Vector2.from_angle(a + 0.16 * sin(key + i * 3.1 + q * 2.7)) * far * f * Vector2(1.0, FLAT)
			c.draw_line(last, next, Color(EARTH, 0.6 * dark), 3.6 * wide * (1.05 - f))
			c.draw_line(last, next, Color(ARGENT, 0.95 * light), 1.9 * wide * (1.05 - f))
			last = next


## The Swordsman's: the cut itself, still going when the sword has stopped.
static func _draw_wave(c: CanvasItem, e: Dictionary, k: float) -> void:
	var out: float = e.reach * lerpf(0.86, 1.75, 1.0 - pow(1.0 - k, 2.2))
	var on := pow(1.0 - k, 1.5)
	var swept := clampf(k * 6.0, 0.25, 1.0)
	for layer in 3:
		var thick: float = [21.0, 13.0, 5.0][layer] * (0.35 + 0.65 * on)
		var outer := PackedVector2Array()
		var inner := PackedVector2Array()
		for i in 19:
			var f := i / 18.0
			var a: float = e.a + e.spin * (lerpf(-1.3, -1.3 + 2.6 * swept, f))
			var way := Vector2(cos(a), sin(a) * 0.86)
			outer.append(e.pos + way * out)
			inner.append(e.pos + way * (out - thick * sin(f * PI) - 0.2))
		inner.reverse()
		outer.append_array(inner)
		c.draw_colored_polygon(outer, [Color(DEEP, 0.4 * on), Color(ARGENT, 0.8 * on), Color(1.0, 1.0, 1.0, on)][layer])


static func _draw_dawn(c: CanvasItem, e: Dictionary) -> void:
	var front: float = minf(e.t * BOLT, e.far)
	var way: Vector2 = e.dir
	var from: Vector2 = e.pos + e.lift + way * 16.0
	var head: Vector2 = from + way * front
	var over: float = maxf(e.t - e.far / BOLT, 0.0)         # s since it got there
	var gone: float = clampf(over / 0.9, 0.0, 1.0)
	var on := (1.0 - gone) * (1.0 - gone)
	var tail: Vector2 = from.lerp(head, gone * 0.6)
	_blade(c, tail, head, 34.0 * on, Color(DEEP, 0.13))
	_blade(c, tail, head, 19.0 * on, Color(ARGENT, 0.42))
	_blade(c, tail, head, 8.0 * on + 0.5, Color(PALE, 0.95 * (1.0 - gone)))
	for i in int(e.far / 62.0):  # the rings it left
		var at := 34.0 + i * 62.0
		var since: float = e.t - at / BOLT
		if at < front and since < 0.65:
			var q := since / 0.65
			_hoop(c, from + way * at, way, lerpf(7.0, 30.0 - 9.0 * at / e.far, sqrt(q)), Color(PALE, 0.7 * (1.0 - q) * (1.0 - q)), 1.7)
	if over <= 0.0:  # the arrow
		for s in [-1.0, 1.0]:
			c.draw_colored_polygon(PackedVector2Array([head + way * 26.0, head - way * 20.0 + way.orthogonal() * 8.5 * s, head - way * 6.0]), Color(1.0, 1.0, 1.0, 0.95))
	for i in 34:  # and light coming down off it, all along
		var f := (i + 0.5) / 34.0
		var since: float = e.t - f * e.far / BOLT - 0.05
		if since > 0.0 and since < 1.0:
			var at: Vector2 = from + way * f * e.far + way.orthogonal() * sin(i * 2.4) * (4.0 + 11.0 * since) + Vector2(0.0, 24.0 * since * since)
			c.draw_circle(at, 1.7 * (1.0 - since) + 0.3, Color(PALE, 0.9 * (1.0 - since)))


static func _draw_star_ground(c: CanvasItem, e: Dictionary) -> void:
	var r: float = e.radius
	if e.t < e.delay:  # where it's going to be
		var w: float = e.t / e.delay
		var here := minf(e.t * 4.0, 1.0)
		c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
		c.draw_circle(Vector2.ZERO, r, Color(DEEP, 0.05 + 0.1 * w))
		c.draw_circle(Vector2.ZERO, r * w * w, Color(ARGENT, 0.12 * w))
		c.draw_arc(Vector2.ZERO, r, 0.0, TAU, 64, Color(PALE, (0.45 + 0.5 * w) * here), 2.0, true)
		c.draw_arc(Vector2.ZERO, r * lerpf(1.45, 1.0, w), 0.0, TAU, 64, Color(ARGENT, 0.6 * w), 1.4, true)
		for i in 8:  # an eight-pointed star, laid out in light
			var a: float = i * TAU / 8.0 + 0.2 * e.t
			var out := r * (0.93 if i % 2 == 0 else 0.55) * smoothstep(0.0, 0.7, w)
			var side := Vector2.from_angle(a + TAU / 16.0) * r * 0.2 * smoothstep(0.0, 0.7, w)
			var side2 := Vector2.from_angle(a - TAU / 16.0) * r * 0.2 * smoothstep(0.0, 0.7, w)
			c.draw_polyline(PackedVector2Array([side2, Vector2.from_angle(a) * out, side]), Color(PALE, 0.25 + 0.5 * w), 1.3, true)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var k: float = (e.t - e.delay) / (e.dur - e.delay)
	var gone := 1.0 - smoothstep(0.45, 1.0, k)
	c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
	for i in 5:
		c.draw_circle(Vector2.ZERO, r * (0.72 - 0.12 * i), Color(EARTH, 0.13 * gone))
	c.draw_circle(Vector2.ZERO, r * 0.5, Color(ARGENT, 0.35 * pow(1.0 - k, 4.0)))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_cracks(c, e.pos, r * 1.02, 15, e.seed, k, 1.7)


static func _draw_star(c: CanvasItem, e: Dictionary) -> void:
	var left: float = e.delay - e.t
	if left > FALLING:
		return
	if left > 0.0:
		var f := 1.0 - left / FALLING
		f = f * f
		var high := Vector2(190.0, -520.0)
		var at: Vector2 = e.pos + high * (1.0 - f)
		var up := high.normalized()
		var wide := 15.0 + 15.0 * f
		var side := up.orthogonal()
		for layer in 3:  # what it drags behind it
			var w: float = wide * [1.0, 0.68, 0.36][layer]
			var long: float = (150.0 + 90.0 * f) * [1.0, 0.8, 0.55][layer]
			c.draw_colored_polygon(PackedVector2Array([at - side * w, at - up * w * 0.9, at + side * w, at + up * long]), [Color(DEEP, 0.35), Color(ARGENT, 0.65), Color(PALE, 0.95)][layer])
		_rays(c, at, wide * 2.1, 8, e.t * 3.0, 0.9)
		return
	var k: float = minf(-left / 0.55, 1.0)
	if k >= 1.0:
		return
	var on := (1.0 - k) * (1.0 - k)
	for i in 10:  # it's very bright, and then it isn't
		c.draw_circle(e.pos, e.radius * (1.0 - 0.09 * i) * (0.55 + 0.45 * sqrt(k)), Color(ARGENT.lerp(Color.WHITE, i / 9.0), 0.15 * on))
	_rays(c, e.pos, e.radius * (0.9 + 0.5 * k), 12, 0.2, on)
	var tall := 300.0 * (1.0 - 0.3 * k)
	for layer in 3:
		var w: float = [24.0, 14.0, 6.0][layer] * on + 0.5
		c.draw_colored_polygon(PackedVector2Array([e.pos + Vector2(-w, 0.0), e.pos + Vector2(0.0, -tall), e.pos + Vector2(w, 0.0)]), Color(PALE, [0.2, 0.4, 0.9][layer] * on))


## It finds him; and it comes down.
static func _draw_smite(c: CanvasItem, e: Dictionary) -> void:
	if e.t < SMITES:
		var w: float = e.t / SMITES
		c.draw_line(e.pos + Vector2(0.0, -230.0), e.pos, Color(PALE, 0.45 * w), 0.8 + 1.2 * w, true)
		c.draw_set_transform(e.pos + Vector2(0.0, 7.0), 0.0, Vector2(1.0, FLAT))
		c.draw_arc(Vector2.ZERO, e.reach * lerpf(1.7, 0.9, w), 0.0, TAU, 32, Color(ARGENT, 0.8 * w), 1.5, true)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var k: float = (e.t - SMITES) / (e.dur - SMITES)
	var on := (1.0 - k) * (1.0 - k)
	var foot: Vector2 = e.pos + Vector2(0.0, 9.0)
	for layer in 3:
		var w: float = e.reach * [0.85, 0.5, 0.2][layer] * (0.25 + 0.75 * on)
		var tall: float = [210.0, 250.0, 290.0][layer]
		c.draw_colored_polygon(PackedVector2Array([foot + Vector2(-w, 0.0), foot + Vector2(-w * 0.25, -tall), foot + Vector2(w * 0.25, -tall), foot + Vector2(w, 0.0), foot + Vector2(w * 0.6, w * 0.4), foot + Vector2(-w * 0.6, w * 0.4)]),
				[Color(DEEP, 0.16 * on), Color(ARGENT, 0.42 * on), Color(1.0, 1.0, 1.0, 0.95 * on)][layer])
	_rays(c, foot, e.reach * (0.9 + 0.5 * k), 8, 0.2, on)


static func _draw_hold_ground(c: CanvasItem, e: Dictionary) -> void:
	var on: float = clampf(e.t * 3.0, 0.0, 1.0) * clampf((e.dur - e.t) * 2.0, 0.0, 1.0)
	c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
	for i in 3:
		c.draw_circle(Vector2.ZERO, e.radius * (1.0 - 0.22 * i), Color(ARGENT, 0.035 * on))
	c.draw_arc(Vector2.ZERO, e.radius, 0.0, TAU, 64, Color(PALE, 0.6 * on), 1.6, true)
	c.draw_arc(Vector2.ZERO, e.radius * 0.94, 0.0, TAU, 64, Color(ARGENT, 0.3 * on), 1.0, true)
	for i in 3:  # it goes out from her, over and over
		var ph := fposmod(e.t * 0.7 + i / 3.0, 1.0)
		c.draw_arc(Vector2.ZERO, e.radius * ph, 0.0, TAU, 48, Color(PALE, 0.28 * on * (1.0 - ph)), 1.6, true)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


# --- Being asked ----------------------------------------------------------------------

## What its button says.
static func text(id: String) -> String:
	var ab: Dictionary = UnitTypes.ABILITIES[id]
	match id:
		"dawnshot":
			return "Dawnshot: one arrow, drawn slowly, that goes through everything on its way, in the air or on the ground: %d damage, %d px (%d s cooldown)" % [ab.damage, ab.length, ab.cooldown]
		"fallen_star":
			return "Fallen Star: he pulls one down on the circle. %d damage to every foe there, half to buildings; they'll have %s s to see it coming (%d s cooldown)" % [ab.damage, str(ab.delay), ab.cooldown]
	return "Hold the Vigil: for %d s nobody of yours in the ring round her can be brought below one health (%d s cooldown)" % [ab.time, ab.cooldown]


## Dawnshot's aim: the whole line it'll take.
static func draw_aim(c: CanvasItem, from: Vector2, at: Vector2, z: float) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.dawnshot
	var way: Vector2 = (at - from).normalized()
	var end: Vector2 = from + way * ab.length
	c.draw_line(from, end, Color(ab.color, 0.16), ab.radius * 2.0)
	for s in [-1.0, 1.0]:
		var side: Vector2 = way.orthogonal() * ab.radius * s
		c.draw_line(from + side, end + side, Color(ab.color, 0.7), 1.3 * z, true)


# --- The computer's (main.gd _ai_cast) ---------------------------------------------------

## True if it was one of these, whether or not it was worth doing.
static func ai(game, u) -> bool:
	if not u.ability in IDS:
		return false
	if not u.ability_ready() or u._crown.phase != 0:
		return true
	var ab: Dictionary = UnitTypes.ABILITIES[u.ability]
	var foe := func(o): return o.player_id != u.player_id and not o.dead
	match u.ability:
		"dawnshot":  # down whichever line has the most on it, three or more
			var foes: Array = game.units_near(u.position, ab.length * 0.8).filter(foe)
			var most := 2
			var best = null
			for f in foes:
				var dir: Vector2 = (f.position - u.position).normalized()
				var n: int = foes.filter(func(o): return _off_line(o.position, u.position, dir, ab.length) < o.radius + ab.radius).size()
				if n > most:
					most = n
					best = f
			if best != null:
				u.command_cast(best.position)
		"fallen_star":  # on a crowd of four or more
			var foes: Array = game.units_near(u.position, ab.range + ab.radius).filter(foe)
			var most := 3
			var best = null
			for f in foes:
				var n: int = foes.filter(func(o): return o.position.distance_to(f.position) < ab.radius * 0.8).size()
				if n > most and f.position.distance_to(u.position) <= ab.range:
					most = n
					best = f
			if best != null:
				u.command_cast(best.position)
		"hold_vigil":  # when two or more round her are nearly gone, with somebody there to finish them
			var near: Array = game.units_near(u.position, ab.radius)
			if near.filter(func(o): return o.player_id == u.player_id and not o.dead and o.hp < o.max_hp * 0.35).size() >= 2 and near.any(foe):
				u.command_cast(u.position)
	return true
