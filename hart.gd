extends RefCounted
## The White Hart: what he does. (How he looks and sounds is in unit_feel.gd; the blossom that brings him is blossom.gd.)
##
##   Coming in    he walks out of the trunk of the tree that called him, and rears. Till that's done (COME s)
##                he takes no orders.
##   Moonleap     (UnitTypes.ABILITIES.moonleap) up and over anything, walls and cliffs and all, to a spot within range.
##                Where he lands, ground foes within `radius` are hurt, and held for `hold` s by the roots that come up.
##   Wildwood     (ABILITIES.wildwood) he rears and stamps, and a thicket springs up across the way he's facing: a line
##                `length` px long that no ground foe can cross for `time` s. His own side goes straight through.
##
## It all runs on the logic step and nothing here is random but the drawing.

const UnitTypes = preload("res://unit_types.gd")

const COME := 4.0            # s from the tree opening to his being anybody's
const WALK := 0.62           # how much of that he spends walking out; then he rears
const FLIGHT := 0.72         # s a Moonleap is in the air
const LIFT := 74.0           # px up, at the top of a long one
const FLOAT := 15.0          # px up, in the middle of an ordinary bound
const CALL := 1.0            # s a Wildwood takes him
const STAMP := 0.68          # how far through that his feet come down
const THICK := 11.0          # px from the middle of a thicket to its edge
const CLUMP := 16.0          # px between the clumps of it
const DOOR := Vector2(0.0, 18.0)   # the foot of the way out of an Elder Ancient, px from its middle
const SILVER := Color(0.8, 0.92, 1.0)
const EMERGE := preload("res://assets/units/hart_emerge.png")   # him walking out (art/blender/hart.py): 24 frames, 6 to a row
const EMERGE_TEAM := preload("res://assets/units/hart_emerge_team.png")
const EMERGE_PX := 320.0
const EMERGE_FRAMES := 24
const EMERGE_WIDE := 6.4 / 6.0    # how much more of the world one of its frames takes in than one of his others
const BLOSSOM := preload("res://assets/units/blossom.png")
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
		if u._walk < 0.0 or coming > 0.0:
			return 0.0
		return FLOAT * pow(sin(clampf((u._walk - 0.26) / 0.74, 0.0, 1.0) * PI), 0.8)  # a bound: up, and in no hurry down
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


## Where he died: flowers open in rings, going outward from the spot, and they stay. They're bright only as they come; then
## they settle back into the grass, dim enough not to be mistaken for anything.
static func rest(u) -> Dictionary:
	var feet: Vector2 = u.position + Vector2(0.0, 24.0)
	var flowers := []  # [where, which, how big, when, mirrored]
	for ring in 3:  # (far enough apart, and close enough along, to be seen as rings)
		var far := 13.0 + ring * 23.0
		var n := 6 + ring * 10
		for i in n:
			var a: float = i * TAU / n + ring * 0.7 + randf_range(-0.05, 0.05)
			var at := feet + Vector2(cos(a), sin(a) * 0.78) * (far + randf_range(-2.0, 2.0))
			if not u.game.terrain.is_solid_at(at):
				flowers.append([at, randi() % 8, randf_range(8.0, 11.5), 0.75 + ring * 0.42 + randf_range(0.0, 0.12), 1.0 if randf() < 0.5 else -1.0])
	flowers.sort_custom(func(p, q): return p[0].y < q[0].y)
	return {"kind": "rest", "pos": feet, "flowers": flowers, "t": 0.0, "dur": INF}


static func draw_rest(c: CanvasItem, e: Dictionary) -> void:
	for p in e.flowers:
		var k: float = (e.t - p[3]) / 0.45
		if k <= 0.0:
			continue
		var j := minf(k, 1.0) - 1.0
		var size: float = p[2] * (1.0 + 2.2 * j * j * j + 1.2 * j * j)
		var settled := smoothstep(0.6, 4.2, e.t - p[3])
		var hue := Color(1.0, 1.0, 1.0, 0.95).lerp(Color(0.66, 0.68, 0.6, 0.55), settled)
		c.draw_texture_rect_region(BLOSSOM, Rect2(p[0] - Vector2(size * 0.5 * p[4], size * 0.5), Vector2(size * p[4], size)), Rect2(p[1] * 64.0, 0.0, 64.0, 64.0), hue)


## What leaves him when he dies: he himself, only light, in one last bound that doesn't come down.
static func spirit(u) -> Dictionary:
	return {"kind": "spirit", "pos": u.position, "type": u.type_id, "r": u.radius, "facing": u._facing, "color": u.color, "variant": u.variant, "t": -0.7, "dur": 1.7}


static func draw_spirit(c: CanvasItem, e: Dictionary) -> void:
	if e.t < 0.0:
		return
	var side: Vector2 = e.facing
	for i in 3:  # him, and what he leaves behind him
		var k: float = (e.t - i * 0.11) / e.dur
		if k <= 0.0:
			continue
		var at: Vector2 = e.pos + side * Vector2(1.0, 0.7) * 92.0 * k - Vector2(0.0, 26.0 * k + 74.0 * k * k)
		var fade := sin(minf(k * 1.25, 1.0) * PI) * (0.34 - 0.11 * i)
		UnitTypes.draw_body(c, e.type, at, e.r, e.facing, Color(e.color.lerp(SILVER, 0.75), fade), 0.0, "leap", clampf(0.26 + 0.42 * k, 0.0, 0.74), e.variant)
	for i in 22:  # light going up after him
		var born := i * 0.045
		var k: float = (e.t - born) / 1.0
		if k <= 0.0 or k >= 1.0:
			continue
		var turn: float = i * 2.4 + e.t * 1.6
		var at: Vector2 = e.pos + Vector2(cos(turn) * (20.0 - 9.0 * k) + side.x * 34.0 * k, sin(turn) * 7.0 + 10.0 - 78.0 * k)
		c.draw_circle(at, 1.9 * (1.0 - k) + 0.4, Color(SILVER, 0.75 * sin(k * PI)))


## How far open the tree is, 0 to 1.
func open() -> float:
	if from_tree == null or not is_instance_valid(from_tree) or coming <= 0.0:
		return 0.0
	var t := COME - coming
	return smoothstep(0.0, 0.45, t) * (1.0 - smoothstep(COME * WALK * 0.8, COME * WALK * 0.8 + 0.7, t))


## The trunk splitting from the ground up, with nothing in there but light. Drawn over the tree, and under him; at is
## where the middle of the tree is.
func draw_door(c: CanvasItem) -> void:
	var gap := open()
	if gap <= 0.0:
		return
	var at: Vector2 = from_tree.position + DOOR
	var t := COME - coming
	var shake := 0.95 + 0.05 * sin(t * 17.0)
	for i in 5:  # a ragged cleft, brightest in the middle
		var w := (18.0 - 2.6 * i) * gap
		var h := (52.0 - 4.0 * i) * (0.35 + 0.65 * gap)
		var cleft := PackedVector2Array([at + Vector2(-w * 0.8, 3.0), at + Vector2(-w, -h * 0.3), at + Vector2(-w * 0.72, -h * 0.5), at + Vector2(-w * 0.66, -h * 0.76), at + Vector2(-w * 0.1, -h),
				at + Vector2(w * 0.5, -h * 0.78), at + Vector2(w * 0.8, -h * 0.54), at + Vector2(w * 0.94, -h * 0.26), at + Vector2(w * 0.8, 3.0)])
		c.draw_colored_polygon(cleft, Color(Color(1.0, 0.9, 0.66).lerp(Color.WHITE, minf(i / 2.0, 1.0)), (0.25 + 0.18 * i) * gap * shake))
	for i in 7:  # and what falls out of it across the grass
		var a := PI * 0.5 + (i - 3) * 0.2 + 0.03 * sin(t * 1.3 + i)
		var long := (58.0 + 12.0 * sin(i * 2.3)) * gap
		var foot := at + Vector2((i - 3) * 3.4, 2.0)
		var way := Vector2(cos(a), sin(a) * 0.8)
		var side := way.orthogonal()
		c.draw_colored_polygon(PackedVector2Array([foot - side * 2.0, foot + way * long - side * 6.0, foot + way * long + side * 6.0, foot + side * 2.0]), Color(1.0, 0.98, 0.9, 0.09 * gap * shake))


## Him, walking out of it, and the light still on what's nearest to the door.
func draw_emerging(c: CanvasItem) -> void:
	var k := out()
	var pace: float = u.radius * 2.0 * float(u._tdef.sprite_scale) * 3.2 / float(u._tdef.span)   # px to a unit of the model
	var last: Vector2 = u.position
	if is_instance_valid(from_tree):  # (the door's where it is, wherever there was room for him to stand)
		last = (from_tree.position + Vector2(0.0, from_tree.half + 14.0)).lerp(u.position, smoothstep(0.55, 1.0, k))
	var middle := last + Vector2(0.0, (1.66 - 2.45) * 0.574 * pace)
	var wide := pace * 6.0 * EMERGE_WIDE
	var f := mini(int(k * EMERGE_FRAMES), EMERGE_FRAMES - 1)
	var cell := Rect2(Vector2(f % 6, f / 6) * EMERGE_PX, Vector2(EMERGE_PX, EMERGE_PX))
	var where := Rect2(middle - Vector2(wide, wide) * 0.5, Vector2(wide, wide))
	c.draw_texture_rect_region(EMERGE, where, cell)
	c.draw_texture_rect_region(EMERGE_TEAM, where, cell, u.color)
	var gap := open()
	if gap > 0.0 and is_instance_valid(from_tree):
		var at: Vector2 = from_tree.position + DOOR - Vector2(0.0, 24.0)
		for i in 5:
			c.draw_circle(at, 27.0 - 4.6 * i, Color(1.0, 1.0, 0.97, 0.11 * gap))
