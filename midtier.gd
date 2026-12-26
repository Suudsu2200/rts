extends RefCounted
## Three new hands for the Humans, one for each of their middle buildings (experiments.gd: "outrider", "saint", "lodestone").
##
##   Outrider    (Barracks)   throws his javelins without pulling up. Whoever he hits carries his pennon a while, and
##                            everything on his side hurts them more.
##   Stone Saint (Reliquary)  raises the Aegis: a dome no arrow, bolt or cannonball comes in through, till it's had enough.
##   Lodestone   (Tower)      drags whoever's round its target into a heap. The more iron on them, the more it hurts.

const UnitTypes = preload("res://unit_types.gd")
const Disc = preload("res://disc.gd")
const BitsFx = preload("res://bits_fx.gd")

const GILT := Color(1.0, 0.87, 0.55)
const PALE := Color(1.0, 0.97, 0.86)
const PULL := Color(0.45, 0.78, 1.0)
const IRON := Color(0.62, 0.64, 0.7)
const WAIT := 3.0        # s after it's last struck that a dome starts to mend
const RIPPLE := 0.45     # s the light runs round where it's struck
const HAUL_TIME := 0.7
const THROWING := 0.34   # s an Outrider's arm is out after a throw at the gallop


# --- The Outrider -------------------------------------------------------------------

## On his way somewhere: he looks round, and throws at whoever's near enough, without pulling up.
static func ride(u, delta: float) -> void:
	u._retarget -= delta
	if u._cooldown > 0.0 or u._retarget > 0.0:
		return
	u._retarget = 0.15
	var game = u.game
	var t = game.find_enemy_target(u, u.attack_range)
	if t == null or u.gap_to(t) > u.attack_range or not game.can_target(u, t) or (not t.is_building and t.flying and not u.can_hit_air()) \
			or not (game.terrain.has_los(u.position, t.position, 0.0, true) or (not t.is_building and t.flying)):
		return
	var way: Vector2 = u._facing
	u.target = t
	u._engage(delta)
	u.target = null
	u._facing = way


static func mark(u, t) -> void:
	if t.is_building:
		return
	t.marked = u._tdef.mark_time
	t.marked_by = u.player_id
	t.mark_share = u._tdef.mark


static func draw_mark(u, body: Vector2) -> void:
	var a := clampf(u.marked / 0.5, 0.0, 1.0)
	var foot := body + Vector2(-u.radius * 0.35, -u.radius * 0.5)
	var top := foot + Vector2(-7.0, -21.0)
	var wave := sin(Time.get_ticks_msec() * 0.009 + u.position.x) * 1.8
	var c: Color = u.game.players[u.marked_by].color
	u.draw_line(foot, top, Color(0.3, 0.19, 0.1, a), 1.8)
	u.draw_colored_polygon(PackedVector2Array([top, top + Vector2(8.0, 1.0 + wave * 0.5), top + Vector2(15.0, 4.5 + wave), top + Vector2(2.4, 7.5)]), Color(c.lightened(0.15), a))


## His javelin, on its way (called by main.gd _draw_arrow once it has drawn the streak).
static func draw_javelin(c: CanvasItem, e: Dictionary, at: Vector2, dir: Vector2) -> void:
	c.draw_line(at - dir * 24.0, at, Color(0.42, 0.27, 0.13), 2.2)
	c.draw_line(at - dir * 1.0, at + dir * 6.0, Color(0.82, 0.85, 0.9), 2.6)
	var side := dir.orthogonal() * sin(e.t * 60.0) * 2.0
	c.draw_colored_polygon(PackedVector2Array([at - dir * 5.0, at - dir * 12.0 + dir.orthogonal() * 5.0 + side, at - dir * 21.0 + dir.orthogonal() * 3.0 + side, at - dir * 11.0]), e.javelin)


# --- The Stone Saint's dome ---------------------------------------------------------

static func raise(u) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.aegis
	if not u.game.domes.has(u):
		u.game.domes.append(u)
	if u.dome < 0.0:
		u.dome = ab.strength


static func up(u) -> bool:
	return not u.dead and u.rooted and u._deploy <= 0.0 and u.dome > 0.0


static func tick(u, delta: float) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.aegis
	u.dome_hit += delta
	if u.dome == 0.0:
		if u.dome_hit >= ab.broken:
			u.dome = ab.strength * 0.5
	elif u.dome > 0.0 and u.dome_hit > WAIT:
		u.dome = minf(u.dome + ab.mends * delta, ab.strength)


## The dome in the way of a shot of `owner`'s from `from` at `at`, or null. Only what's coming in from outside is stopped.
static func screen(game, from: Vector2, owner: int, at: Vector2):
	if game.domes.is_empty():
		return null
	var r: float = UnitTypes.ABILITIES.aegis.radius
	for s in game.domes:
		if is_instance_valid(s) and s.player_id != owner and up(s) and s.position.distance_to(at) <= r and s.position.distance_to(from) > r:
			return s
	return null


## Where on it the shot lands.
static func edge(s, from: Vector2, at: Vector2) -> Vector2:
	var r: float = UnitTypes.ABILITIES.aegis.radius
	var hit := Geometry2D.segment_intersects_circle(from, at, s.position, r)
	return from.lerp(at, hit) if hit >= 0.0 else at


## It takes the blow. The one that breaks it is stopped as well.
static func stop(s, amount: float, at: Vector2) -> void:
	var game = s.game
	s.dome = maxf(s.dome - amount, 0.0)
	s.dome_hit = 0.0
	var seen: bool = s.player_id == game.HUMAN or game.is_visible_at(s.position)
	if s.dome <= 0.0:
		if seen:
			game.sfx.play("boulder_break", s.position)
			game._effects.append(BitsFx.ring(s.position, UnitTypes.ABILITIES.aegis.radius * 1.25, GILT, 0.6))
			for i in 5:
				var a := TAU * i / 5.0
				game._effects.append(BitsFx.burst("dot", s.position + Vector2.from_angle(a) * 70.0, Vector2.from_angle(a), 1.4, 6, 120.0, 1.8, 0.7, PALE, GILT, 160.0))
		return
	if seen:
		game._effects.append({"kind": "aegis", "pos": s.position, "at": (at - s.position).angle(), "dome": s, "t": 0.0, "dur": RIPPLE, "color": GILT})


static func draw_ground(c: CanvasItem, game) -> void:
	var r: float = UnitTypes.ABILITIES.aegis.radius
	for s in game.domes:
		if not is_instance_valid(s) or not up(s) or not (s.player_id == game.HUMAN or game.is_visible_at(s.position)):
			continue
		var full: float = s.dome / UnitTypes.ABILITIES.aegis.strength
		c.draw_circle(s.position, r, Color(GILT, 0.055))
		c.draw_arc(s.position, r, 0.0, TAU, 56, Color(s.color.lerp(GILT, 0.35), 0.22 + 0.2 * full), 1.6)


## Leaded glass, and mostly not there: twelve ribs up to the crown of it, and light down the side that's lit.
static func draw_domes(c: CanvasItem, game) -> void:
	var r: float = UnitTypes.ABILITIES.aegis.radius
	var now := Time.get_ticks_msec() * 0.001
	for s in game.domes:
		if not is_instance_valid(s) or not up(s) or not (s.player_id == game.HUMAN or game.is_visible_at(s.position)):
			continue
		var full: float = s.dome / UnitTypes.ABILITIES.aegis.strength
		var born := clampf(s._cast_clock - s.dome_since, 0.0, 0.5) * 2.0
		var on := (0.35 + 0.65 * full) * born
		var crown: Vector2 = s.position - Vector2(0.0, r * 0.52)
		for k in 12:
			var a := TAU * k / 12.0 + 0.13
			var foot: Vector2 = s.position + Vector2.from_angle(a) * r
			var pts := PackedVector2Array()
			for i in 7:
				var f := i / 6.0 * born
				pts.append(foot.lerp(crown, 1.0 - cos(f * PI * 0.5)) - Vector2(0.0, sin(f * PI * 0.5) * r * 0.16 * (1.0 - f)))
			c.draw_polyline(pts, Color(GILT, (0.10 + 0.05 * sin(now * 1.3 + k * 1.7)) * on), 1.3)
		var mid := PackedVector2Array()
		for i in 37:
			mid.append(s.position.lerp(crown, 0.55) + Vector2.from_angle(TAU * i / 36.0) * r * 0.72)
		c.draw_polyline(mid, Color(GILT, 0.12 * on), 1.2)
		c.draw_arc(s.position + Vector2(0.0, -2.0), r - 2.0, PI * 1.12, PI * 1.62, 20, Color(PALE, 0.3 * on), 2.4)


static func draw_struck(c: CanvasItem, e: Dictionary) -> void:
	var r: float = UnitTypes.ABILITIES.aegis.radius
	var f: float = e.t / e.dur
	var wide := 0.1 + 0.55 * f
	c.draw_arc(e.pos, r, e.at - wide, e.at + wide, 18, Color(PALE, 0.8 * (1.0 - f)), 3.4 * (1.0 - f) + 0.6)
	Disc.dot(c, e.pos + Vector2.from_angle(e.at) * r, 5.0 + 7.0 * f, Color(GILT, 0.6 * (1.0 - f)))


# --- The Lodestone ------------------------------------------------------------------

## The middle of whoever's round `target`: that's where they're dragged to.
static func heart(game, u, target) -> Vector2:
	var p: Dictionary = u._tdef.pull
	var sum := Vector2.ZERO
	var n := 0
	for o in game.units_near(target.position, p.radius):
		if o.player_id != u.player_id and not o.dead and not o.flying:
			sum += o.position
			n += 1
	return sum / n if n > 0 else target.position


static func haul(game, u, target) -> void:
	var p: Dictionary = u._tdef.pull
	var at: Vector2 = target.position if target.is_building else heart(game, u, target)
	var lines := []
	for o in game.units_near(at, p.radius + 24.0):
		if o.player_id == u.player_id or o.dead or o.flying:
			continue
		var off: Vector2 = at - o.position
		if off.length() > p.radius + o.radius:
			continue
		lines.append(o.position)
		if off.length() > 4.0 and not o.big:
			o.throw_back(off.limit_length(minf(p.by, off.length() * 0.85)))
		o.take_damage(u.damage + p.per_armor * o.armor, u.player_id)
		if o.dead:
			u.kills += 1
	if target.is_building:
		target.take_damage(u.damage, u.player_id)
	if u.player_id == game.HUMAN or game.is_visible_at(at):
		game.sfx.play("golem_pull", at)
		game._effects.append({"kind": "haul", "pos": at, "from": u.position - Vector2(0.0, u.radius * 1.3), "lines": lines, "radius": p.radius,
				"seed": randf() * 9.0, "color": PULL, "t": 0.0, "dur": HAUL_TIME})


## On the ground: lines of force, like filings round a magnet, closing.
static func draw_haul(c: CanvasItem, e: Dictionary) -> void:
	var f: float = e.t / e.dur
	var on := sin(minf(f * 1.6, 1.0) * PI * 0.5) * (1.0 - smoothstep(0.55, 1.0, f))
	var r: float = e.radius
	for i in 3:
		var k := 1.0 - fposmod(f * 1.3 + i / 3.0, 1.0)
		c.draw_arc(e.pos, r * k, 0.0, TAU, 40, Color(PULL, 0.4 * on * sin(k * PI)), 2.0)
	for i in 34:
		var a: float = TAU * i / 34.0 + e.seed
		var out := r * (0.35 + 0.65 * fposmod(sin(i * 12.99) * 43758.5, 1.0)) * (1.0 - 0.8 * f * f)
		var dir := Vector2.from_angle(a + 0.5 * f)
		c.draw_line(e.pos + dir * out, e.pos + dir * (out + 5.0 + 9.0 * f), Color(IRON.lerp(PULL, 0.3), 0.75 * on), 1.4)


## Above everyone: the thread from it to them.
static func draw_thread(c: CanvasItem, e: Dictionary) -> void:
	var f: float = e.t / e.dur
	if f > 0.5:
		return
	var a := 1.0 - f * 2.0
	var from: Vector2 = e.from
	var to: Vector2 = e.pos
	for k in 3:
		var pts := PackedVector2Array()
		for i in 13:
			var s := i / 12.0
			pts.append(from.lerp(to, s) + (to - from).orthogonal() * sin(s * PI) * (k - 1) * 0.11 * (1.0 - f))
		c.draw_polyline(pts, Color(PULL, 0.45 * a), 1.6 if k == 1 else 1.0)
	for at in e.lines:
		c.draw_line(at, at.lerp(to, 0.5 + f), Color(PULL.lightened(0.4), 0.55 * a), 1.3)


# --- The computer player ------------------------------------------------------------

## A Saint kneels when there's shooting to be done near it and friends to keep safe, and gets up when it's quiet.
static func ai(game, u) -> void:
	var about: Array = game.units_near(u.position, 300.0)
	var foes := about.filter(func(o): return o.player_id != u.player_id and not o.dead)
	if not u.rooted:
		var near := foes.filter(func(o): return o.position.distance_to(u.position) < 230.0).size()
		if near >= 3 and foes.any(func(o): return o.attack_range >= 60.0) and about.size() - foes.size() >= 3:
			u.command_stop()
			u.set_rooted(true)
	elif foes.is_empty():
		u.set_rooted(false)
