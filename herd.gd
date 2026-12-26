extends RefCounted
## The White Hart's herd (experiments.gd: "hart"). He doesn't lay a hoof on anybody himself: he lowers his antlers, and
## three ghosts of him come out of the air beside him and run straight through whoever he's looking at, and on past them. Every foe on
## the ground in their way is hurt once and slowed. They aren't really there, so trees don't stop them.
##
## And the veil: moonlight on whoever he comes down among (Moonleap), under which they take less of whatever hurts them.

const UnitTypes = preload("res://unit_types.gd")
const Disc = preload("res://disc.gd")
const BitsFx = preload("res://bits_fx.gd")
const SILVER := Color(0.8, 0.92, 1.0)
const GOES := 0.35           # s they take to fade once they've run their length
## Each of them: [how far to the side, px; how far behind the first; how big; how plain to see].
const GHOSTS := [[0.0, 0.0, 0.8, 0.62], [15.0, 26.0, 0.66, 0.42], [-16.0, 40.0, 0.6, 0.36]]


static func loose(game, u, target) -> void:
	var h: Dictionary = u._tdef.herd
	var dir: Vector2 = (target.position - u.position).normalized()
	game._effects.append({"kind": "herd", "pos": u.position, "from": u.position + dir * 14.0, "dir": dir, "h": h, "owner": u.player_id, "shooter": u,
			"color": u.color, "damage": u.damage, "radius": u.radius * float(u._tdef.sprite_scale) / 1.8, "hit": {}, "ran": 0.0,
			"t": 0.0, "dur": float(h.length) / float(h.speed) + GOES})


## How far the first of them has got, t s in: they come up out of nothing, and are at a gallop at once.
static func _ran(e: Dictionary, t: float) -> float:
	return minf(t * float(e.h.speed), float(e.h.length))


static func step(game, e: Dictionary) -> void:
	var was: float = e.ran
	e.ran = _ran(e, e.t)
	e.pos = e.from + e.dir * e.ran
	if e.ran <= was:
		return
	var reach: float = e.h.reach
	var side: Vector2 = e.dir.orthogonal()
	var by = e.shooter if is_instance_valid(e.shooter) else null
	for o in game.units_near(e.pos, reach + (e.ran - was) + 30.0):
		if o.player_id == e.owner or o.dead or o.flying or e.hit.has(o.get_instance_id()):
			continue
		var off: Vector2 = o.position - e.from
		var along := off.dot(e.dir)
		if along < was - o.radius or along > e.ran + o.radius or absf(off.dot(side)) > reach + o.radius:
			continue
		e.hit[o.get_instance_id()] = true
		_through(game, e, o, by)
		if not o.dead:
			o.apply_slow(e.h.slow, e.h.slow_time)
	for b in game.buildings:
		if b.player_id != e.owner and not b.dead and not e.hit.has(b.get_instance_id()) and b.edge_dist(e.pos) < reach:
			e.hit[b.get_instance_id()] = true
			_through(game, e, b, by)


static func _through(game, e: Dictionary, o, by) -> void:
	o.take_damage(e.damage, e.owner)
	if o.dead and by != null and not o.is_building:
		by.kills += 1
	if e.owner == game.HUMAN or game.is_visible_at(o.position):
		o.jolt(e.dir * 9.0)
		game._effects.append(BitsFx.burst("dot", o.position - Vector2(0.0, 6.0), e.dir, 0.9, 6, 110.0, 1.6, 0.45, SILVER, Color(0.5, 0.75, 1.0)))
		game._effects.append(BitsFx.ring(o.position, 15.0, SILVER, 0.4))


static func draw(c: CanvasItem, e: Dictionary) -> void:
	var over: float = float(e.h.length) / float(e.h.speed)
	var fade := 1.0 - smoothstep(over, float(e.dur), e.t)
	var side: Vector2 = e.dir.orthogonal()
	for i in range(GHOSTS.size() - 1, -1, -1):
		var g: Array = GHOSTS[i]
		var ran := _ran(e, e.t) - float(g[1]) + maxf(e.t - over, 0.0) * 90.0
		if ran <= 0.0:
			continue
		var come := smoothstep(0.0, 36.0, ran)
		var on: float = float(g[3]) * come * fade
		var at: Vector2 = e.from + e.dir * ran + side * float(g[0]) * lerpf(0.3, 1.0, come)
		var bound := absf(sin(ran * 0.021 + i))
		for k in 7:  # what's left hanging in the air behind it
			var back := 11.0 * (k + 1)
			if back < ran:
				Disc.dot(c, at - e.dir * back + Vector2(0.0, 5.0 - 4.0 * absf(sin((ran - back) * 0.021 + i))), 6.5 * float(g[2]) * (1.0 - k * 0.12), Color(SILVER, 0.13 * on * (1.0 - k * 0.12)))
		UnitTypes.draw_body(c, "hart", at - Vector2(0.0, 9.0 + 9.0 * bound), e.radius * float(g[2]), e.dir, Color(e.color.lerp(SILVER, 0.35), on), 0.0, "walk", fposmod(ran / 95.0 + i * 0.37, 1.0))


## The ground they've crossed: hoofprints of light, going out.
static func draw_ground(c: CanvasItem, e: Dictionary) -> void:
	var side: Vector2 = e.dir.orthogonal()
	for g in GHOSTS:
		var ran := _ran(e, e.t) - float(g[1])
		var n := int(ran / 17.0)
		for k in n:
			var d := k * 17.0 + 8.0
			var old := (ran - d) / 170.0
			if old < 1.0:
				var fade: float = (1.0 - old) * clampf((e.dur - e.t) / GOES, 0.0, 1.0)
				Disc.dot(c, e.from + e.dir * d + side * (float(g[0]) + (3.5 if k % 2 == 0 else -3.5)) + Vector2(0.0, 9.0), 2.6, Color(SILVER, 0.5 * fade * float(g[3])))


# --- The veil --------------------------------------------------------------------------

## He's come down: his own, round him, are looked after for a while.
static func veil(game, u, ab: Dictionary) -> void:
	for o in game.units_near(u.position, ab.veil_radius):
		if o.player_id == u.player_id and not o.dead:
			o.veiled = ab.veil
	if u.player_id == game.HUMAN or game.is_visible_at(u.position):
		for i in 3:
			var wave: Dictionary = BitsFx.ring(u.position + Vector2(0.0, u.radius), float(ab.veil_radius) * (0.45 + 0.28 * i), SILVER, 0.9)
			wave.t = -0.09 * i
			game._effects.append(wave)


## Moonlight round one of them, thinning out as it goes.
static func draw_veil(u, body: Vector2) -> void:
	var on := clampf(u.veiled, 0.0, 1.0)
	var now: float = u._cast_clock + u._hover_phase
	var r: float = u.radius
	u.draw_set_transform(body + Vector2(0.0, r * 0.7), 0.0, Vector2(1.0, 0.45))
	for k in 3:
		var a := now * 1.5 + k * TAU / 3.0
		u.draw_arc(Vector2.ZERO, r * 1.35, a, a + 1.3, 9, Color(SILVER, 0.75 * on), 1.8)
	u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	Disc.dot(u, body, r * 1.35, Color(SILVER, 0.13 * on))
	for k in 3:
		var up := fposmod(now * 0.7 + k / 3.0, 1.0)
		Disc.dot(u, body + Vector2(sin(now * 1.3 + k * 2.1) * r, r * 0.7 - up * r * 2.0), 1.3, Color(1.0, 1.0, 1.0, on * sin(up * PI) * 0.8))
