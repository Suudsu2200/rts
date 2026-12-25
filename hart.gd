extends RefCounted
## The White Hart: what he does. (How he looks and sounds is in unit_feel.gd; the blossom that brings him is blossom.gd.)
##
##   Coming in    he walks out from between the roots of the tree that called him, and rears. Till that's done (COME s)
##                he takes no orders.
##   Moonleap     (UnitTypes.ABILITIES.moonleap) up and over anything, walls and cliffs and all, to a spot within range.
##                Where he lands, ground foes within `radius` are hurt, and held for `hold` s by the roots that come up.
##   Wildwood     (ABILITIES.wildwood) he rears and stamps, and a thicket springs up across the way he's facing: a line
##                `length` px long that no ground foe can cross for `time` s. His own side goes straight through.
##
## It all runs on the logic step and nothing here is random but the drawing.

const UnitTypes = preload("res://unit_types.gd")

const COME := 3.4            # s from the tree opening to his being anybody's
const WALK := 0.56           # how much of that he spends walking out; then he rears
const FLIGHT := 0.72         # s a Moonleap is in the air
const LIFT := 74.0           # px up, at the top of a long one
const FLOAT := 15.0          # px up, in the middle of an ordinary bound
const STEPS := 2.0           # bounds it takes him to come in
const CALL := 1.0            # s a Wildwood takes him
const STAMP := 0.68          # how far through that his feet come down
const THICK := 11.0          # px from the middle of a thicket to its edge
const CLUMP := 16.0          # px between the clumps of it
const DOOR := Vector2(0.0, 13.0)   # where the way out of an Elder Ancient is, px from its middle
const SILVER := Color(0.8, 0.92, 1.0)
const SHEET := preload("res://assets/units/thicket.png")
const TEAM := preload("res://assets/units/thicket_team.png")

var u                    # him
var coming := 0.0        # s left of his entrance
var from_tree = null     # the tree
var leaping := -1.0      # s into a Moonleap, or -1
var leap_from := Vector2.ZERO
var leap_to := Vector2.ZERO
var calling := 0.0       # s left of a Wildwood
var wild_to := Vector2.ZERO
var wild_cd := 0.0
var _then = null         # where he goes once he's in: the tree's rally point


static func make(unit):
	if unit.type_id != "hart":
		return null
	var w = new()
	w.u = unit
	return w


## One logic step. True while he's busy, when he does nothing else.
func tick(delta: float) -> bool:
	wild_cd = maxf(wild_cd - delta, 0.0)
	if coming > 0.0:
		var before := coming
		coming -= delta
		u._facing = Vector2(0.0, 1.0)
		var reared: float = COME * (1.0 - WALK)
		if before > reared * 0.75 and coming <= reared * 0.75 and u._feel != null:
			u._feel.bellowed()
		if before > reared * 0.24 and coming <= reared * 0.24 and u._feel != null:
			u._feel.stamped(false)
		if coming <= 0.0 and _then != null:
			u.command_move(_then)
		return true
	if leaping >= 0.0:
		leaping += delta
		var k := minf(leaping / FLIGHT, 1.0)
		u.position = leap_from.lerp(leap_to, k)
		if k >= 1.0:
			leaping = -1.0
			_land()
		return true
	if calling > 0.0:
		var before := calling
		calling -= delta
		var at := CALL * (1.0 - STAMP)
		if before > at and calling <= at:
			_spring()
		return calling > 0.0
	return false


func busy() -> bool:
	return coming > 0.0 or leaping >= 0.0 or calling > 0.0


# --- Coming in ----------------------------------------------------------------------

func enter(tree) -> void:
	coming = COME
	from_tree = tree
	if tree.has_rally:
		_then = tree.rally_point
	u._facing = Vector2(0.0, 1.0)


## How far through walking out he is, 0 to 1 (1 once he's out).
func out() -> float:
	return clampf((COME - coming) / (COME * WALK), 0.0, 1.0) if coming > 0.0 else 1.0


# --- Moonleap -----------------------------------------------------------------------

func leap(at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.moonleap
	leap_from = u.position
	leap_to = u.game.terrain.nearest_open(u.position + (at - u.position).limit_length(ab.range))
	leaping = 0.0
	if leap_to.distance_to(leap_from) > 1.0:
		u._facing = (leap_to - leap_from).normalized()
	if u._feel != null:
		u._feel.leapt()


## How high he is off the ground, px.
func height() -> float:
	if leaping < 0.0:
		if u._walk < 0.0 and not (coming > 0.0 and out() < 1.0):
			return 0.0
		var stride: float = fposmod(out() * STEPS, 1.0) if coming > 0.0 else u._walk
		return FLOAT * pow(sin(clampf((stride - 0.26) / 0.74, 0.0, 1.0) * PI), 0.8)  # a bound: up, and in no hurry down
	var k := minf(leaping / FLIGHT, 1.0)
	return 4.0 * k * (1.0 - k) * LIFT * clampf(leap_from.distance_to(leap_to) / 220.0, 0.45, 1.0)


func _land() -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.moonleap
	for o in u.game.units_near(u.position, ab.radius + 24.0):
		if o.player_id == u.player_id or o.dead or o.flying or o.position.distance_to(u.position) > ab.radius + o.radius * 0.5:
			continue
		o.take_damage(ab.damage, u.player_id)
		if o.dead:
			u.kills += 1
		else:
			o.entangle(ab.hold)
	if u._feel != null:
		u._feel.stamped(true)


# --- Wildwood -----------------------------------------------------------------------

func wild_ready() -> bool:
	return wild_cd <= 0.0 and not busy()


func wildwood(at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.wildwood
	wild_to = u.position + (at - u.position).limit_length(ab.range)
	wild_cd = ab.cooldown
	calling = CALL
	if wild_to.distance_to(u.position) > 1.0:
		u._facing = (wild_to - u.position).normalized()
	if u._feel != null:
		u._feel.reared()


## The two ends of the thicket he'd raise by stamping at `from`, aimed at `at`: it lies across the way he's looking.
static func ends(from: Vector2, at: Vector2) -> Array:
	var ab: Dictionary = UnitTypes.ABILITIES.wildwood
	var mid: Vector2 = from + (at - from).limit_length(ab.range)
	var way: Vector2 = (mid - from).normalized() if mid.distance_to(from) > 1.0 else Vector2(0.0, 1.0)
	var half: Vector2 = way.orthogonal() * float(ab.length) * 0.5
	return [mid - half, mid + half]


func _spring() -> void:
	var game = u.game
	var ab: Dictionary = UnitTypes.ABILITIES.wildwood
	var e2 := ends(u.position, wild_to)
	var a: Vector2 = e2[0]
	var b: Vector2 = e2[1]
	var clumps := []
	var n := int(a.distance_to(b) / CLUMP) + 1
	for i in n:
		var at := a.lerp(b, (i + 0.5) / n)
		if not game.terrain.is_solid_at(at):  # [where, which, how much later it's up than the middle, mirrored]
			clumps.append([at + Vector2(sin(i * 5.3) * 3.0, cos(i * 3.9) * 3.0), i * 3 % 4, absf((i + 0.5) / n - 0.5) * 0.5, 1.0 if i % 2 == 0 else -1.0])
	clumps.sort_custom(func(p, q): return p[0].y < q[0].y)
	var e := {"kind": "thicket", "pos": a.lerp(b, 0.5), "a": a, "b": b, "owner": u.player_id, "color": u.color, "clumps": clumps,
			"until": float(ab.time), "t": 0.0, "dur": float(ab.time) + 0.9}
	game._effects.append(e)
	game.thickets.append(e)
	for o in game.units_near(e.pos, float(ab.length) * 0.5 + 40.0):  # whoever it comes up under is put to one side of it
		if o.player_id != u.player_id and not o.dead and not o.flying:
			o.position = hold_back(game, o, o.position, o.position)
	if u._feel != null:
		u._feel.stamped(false)
		u._feel.sprung(clumps)


## An enemy on foot, `o`, means to go from `was` to `now`: where he can really get to. He goes along a thicket to the
## nearer end of it.
static func hold_back(game, o, was: Vector2, now: Vector2) -> Vector2:
	for e in game.thickets:
		if e.owner == o.player_id or e.t >= e.until:
			continue
		var a: Vector2 = e.a
		var along: Vector2 = e.b - a
		var long := along.length()
		along /= long
		var x := (now - a).dot(along)
		var thick: float = THICK + o.radius * 0.6
		if x < -thick or x > long + thick:
			continue
		if x < 0.0 or x > long:  # round the end of it
			var tip: Vector2 = a if x < 0.0 else e.b
			var off := now - tip
			if off.length() < thick and off.length() > 0.01:
				now = tip + off.normalized() * thick + along * was.distance_to(now) * (-0.8 if x < 0.0 else 0.8)  # (and on past it)
			continue
		var side: Vector2 = along.orthogonal()
		var y0 := (was - a).dot(side)
		var y1 := (now - a).dot(side)
		var keep := 1.0 if y0 >= 0.0 else -1.0
		if y1 * keep >= thick:
			continue
		var step := was.distance_to(now)
		x += step if x > long * 0.5 else -step
		now = a + along * x + side * keep * thick
	return now


# --- Drawing -------------------------------------------------------------------------

## A thicket, on the ground under everybody.
static func draw_thicket(c: CanvasItem, e: Dictionary) -> void:
	for p in e.clumps:
		var t: float = e.t - p[2]
		if t <= 0.0:
			continue
		var stage := 5
		if t < 0.36:
			stage = int(t / 0.36 * 5.0)
		elif e.t > e.until:  # and it goes back the way it came
			stage = maxi(int(4.0 - (e.t - e.until) / 0.8 * 5.0), 0)
		var fade := 1.0 - clampf((e.t - e.until - 0.5) / 0.4, 0.0, 1.0)
		var sway: float = sin(e.t * 2.2 + p[0].x * 0.1) * 0.8
		var wide := 56.0
		var where := Rect2(p[0] + Vector2(-wide * 0.5 * p[3] + sway, -wide * 0.6), Vector2(wide * p[3], wide))
		var cell := Rect2(stage * 128.0, p[1] * 128.0, 128.0, 128.0)
		c.draw_circle(p[0], 13.0, Color(0.04, 0.05, 0.02, 0.3 * fade))
		c.draw_texture_rect_region(SHEET, where, cell, Color(1.0, 1.0, 1.0, fade))
		c.draw_texture_rect_region(TEAM, where, cell, Color(e.color, fade))


## The tree opening for him: light between its roots, spilling out down the path. Drawn over the tree.
func draw_door(c: CanvasItem) -> void:
	if from_tree == null or not is_instance_valid(from_tree) or coming <= 0.0:
		return
	var t := COME - coming
	var open := smoothstep(0.0, 0.5, t) * (1.0 - smoothstep(COME * WALK, COME * WALK + 0.8, t))
	if open <= 0.0:
		return
	var at: Vector2 = from_tree.position + DOOR
	var flicker := 0.92 + 0.08 * sin(t * 17.0)
	for i in 4:  # a pointed doorway, widening, brightest in the middle
		var w := (11.0 - 2.3 * i) * open
		var h := (21.0 - 3.2 * i) * (0.5 + 0.5 * open)
		var arch := PackedVector2Array([at + Vector2(-w, 5.0), at + Vector2(-w, -h * 0.45), at + Vector2(-w * 0.5, -h * 0.82), at + Vector2(0.0, -h), at + Vector2(w * 0.5, -h * 0.82), at + Vector2(w, -h * 0.45), at + Vector2(w, 5.0)])
		c.draw_colored_polygon(arch, Color(SILVER.lerp(Color.WHITE, i / 3.0), (0.22 + 0.2 * i) * open * flicker))
	for i in 7:  # and what falls out of it across the grass
		var a := PI * 0.5 + (i - 3) * 0.2 + 0.03 * sin(t * 1.3 + i)
		var long := (70.0 + 16.0 * sin(i * 2.3)) * open
		var foot := at + Vector2((i - 3) * 2.6, 8.0)
		var way := Vector2(cos(a), sin(a) * 0.8)
		var side := way.orthogonal()
		c.draw_colored_polygon(PackedVector2Array([foot - side * 1.5, foot + way * long - side * 7.0, foot + way * long + side * 7.0, foot + side * 1.5]), Color(SILVER, 0.07 * open * flicker))
	for i in 16:  # motes going up the trunk
		var ph := fposmod(t * 0.7 + i * 0.618, 1.0)
		c.draw_circle(at + Vector2(sin(i * 2.4 + ph * 3.0) * (10.0 + 16.0 * ph), 6.0 - 74.0 * ph), 1.7 * (1.0 - ph) + 0.4, Color(SILVER, 0.8 * open * sin(ph * PI)))
