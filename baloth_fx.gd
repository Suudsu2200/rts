extends RefCounted
## The Baloth's void, drawn: the rips its claws leave hanging in the air, and the one that takes it
## when it's killed. Each maker returns an effect for main.gd's _effects; draw() draws them. Seen
## only: the damage is main.gd smash().

const UnitTypes = preload("res://unit_types.gd")
const RIM := Color(0.72, 0.3, 1.0)
const HOT := Color(0.95, 0.84, 1.0)
const DEEP := Color(0.035, 0.0, 0.075)
const NEBULA := Color(0.3, 0.06, 0.55)
const STEPS := 14            # pieces along a rip
const SHUT := 0.6            # s after the claws pass that the rips snap shut (baloth_rend ends on it)
const DEATH_TIME := 0.95     # s its death is drawn for before the rift takes it
const DEVOUR := 0.24         # s that takes


## Three claws rake across dir (spin: which way), `reach` px to either side of `at`: three rips in
## the air, side by side, that gape on the void a moment and then snap shut.
static func tears(at: Vector2, dir: Vector2, spin: float, reach: float) -> Dictionary:
	var rips := []
	for i in 3:
		var long: float = reach * [0.82, 1.0, 0.74][i]
		var mid: Vector2 = dir * (i - 1) * 13.0 + Vector2(0.0, -7.0)
		var across := dir.orthogonal() * -spin  # the way the claw is going
		var tilt := dir * 9.0 * (1.0 if i != 1 else 1.3)
		var line := PackedVector2Array()   # the way the claw went: a shallow arc, falling as it goes
		var left := PackedFloat32Array()   # how wide the rip gapes on either side of it
		var right := PackedFloat32Array()
		for k in STEPS + 1:
			var f := float(k) / STEPS
			var x := f * 2.0 - 1.0
			line.append(mid + across * x * long + tilt * (1.0 - x * x) + Vector2(0.0, 5.0 * x))
			var gape: float = pow(sin(f * PI), 0.7) * [3.5, 5.0, 3.2][i]
			left.append(gape * randf_range(0.55, 1.25))
			right.append(gape * randf_range(0.55, 1.25))
		var stars := []
		for k in 7:
			stars.append([randf_range(0.18, 0.82), randf_range(-0.6, 0.6), randf() * TAU, randf_range(0.5, 1.1)])
		rips.append({"line": line, "left": left, "right": right, "stars": stars, "start": i * 0.022, "shut": SHUT + i * 0.035})
	var motes := []
	for i in 16:
		motes.append([randi() % 3, randf_range(0.15, 0.85), randf() * TAU, randf_range(16.0, 38.0), randf_range(0.05, 0.4)])
	return {"kind": "tears", "pos": at, "rips": rips, "motes": motes, "t": 0.0, "dur": SHUT + 0.3}


## Its death: it's drawn dying, then folds into the rift that has burst open in its chest.
static func devoured(u, foot: float) -> Dictionary:
	var motes := []
	for i in 22:
		motes.append([randf() * TAU, randf_range(30.0, 75.0), randf_range(0.0, 0.5)])
	return {"kind": "devoured", "pos": u.position, "type": u.type_id, "r": u.radius, "facing": u._facing, "color": u.color,
			"variant": u.variant, "foot": foot, "motes": motes, "t": 0.0, "dur": DEATH_TIME + DEVOUR + 0.55}


static func draw(c: CanvasItem, e: Dictionary) -> void:
	if e.t < 0.0:
		return  # not yet
	match e.kind:
		"tears":
			_draw_tears(c, e, e.t)
		"devoured":
			_draw_devoured(c, e, e.t)


static func _draw_tears(c: CanvasItem, e: Dictionary, t: float) -> void:
	var at: Vector2 = e.pos
	for rip in e.rips:
		var age: float = t - rip.start
		if age <= 0.0:
			continue
		var torn := clampf(age / 0.07, 0.0, 1.0)                          # how far along the claw has got
		var open := smoothstep(0.02, 0.13, age) * (1.0 + 0.1 * sin(age * 23.0) * exp(-age * 5.0))
		var closing := smoothstep(rip.shut - 0.1, rip.shut, age)
		open *= 1.0 - closing
		if age < rip.shut:
			_draw_rip(c, at, rip, torn, open, age)
		else:                                                             # shut: a line of light, gone at once
			var k: float = (age - rip.shut) / 0.16
			if k < 1.0:
				var line: PackedVector2Array = rip.line
				var from := lerpf(0.0, 0.5, k)
				for i in STEPS:
					var f := (i + 0.5) / STEPS
					if f > from and f < 1.0 - from:
						c.draw_line(at + line[i], at + line[i + 1], Color(HOT, 1.0 - k), 2.4 * (1.0 - k) + 0.4)
	for m in e.motes:                                                     # the air (and the light) going in
		var rip: Dictionary = e.rips[m[0]]
		var k: float = (t - m[4]) / 0.3
		if k <= 0.0 or k >= 1.0:
			continue
		var goal: Vector2 = at + rip.line[int(m[1] * STEPS)]
		var away: Vector2 = Vector2.from_angle(m[2]) * m[3]
		var p := goal + away * (1.0 - k * k)
		c.draw_line(p, p + away * 0.16 * (0.3 + k), Color(RIM.lightened(0.35), 0.8 * k), 1.3)


static func _draw_rip(c: CanvasItem, at: Vector2, rip: Dictionary, torn: float, open: float, age: float) -> void:
	var line: PackedVector2Array = rip.line
	var last := maxi(1, int(torn * STEPS))
	var one := PackedVector2Array()
	var two := PackedVector2Array()
	for k in last + 1:
		var along := (line[mini(k + 1, STEPS)] - line[maxi(k - 1, 0)]).normalized()
		var out := along.orthogonal()
		var ripple := 1.0 + 0.16 * sin(age * 17.0 + k * 1.7)
		one.append(at + line[k] + out * rip.left[k] * open * ripple)
		two.append(at + line[k] - out * rip.right[k] * open * ripple)
	for k in last:  # light spilling out of it
		var f := sin((k + 0.5) / STEPS * PI)
		c.draw_line(at + line[k], at + line[k + 1], Color(RIM, 0.13 * f), 20.0 * (0.3 + 0.7 * open))
		c.draw_line(at + line[k], at + line[k + 1], Color(RIM, 0.2 * f), 11.0 * (0.3 + 0.7 * open))
	if open > 0.05:
		for k in last:  # the void: black at the lips, a violet deep further in
			var deep := 0.5 + 0.5 * sin(k * 0.9 - age * 5.0)
			var mid0 := at + line[k]
			var mid1 := at + line[k + 1]
			var inner0 := NEBULA.lerp(DEEP, deep)
			var inner1 := NEBULA.lerp(DEEP, 0.5 + 0.5 * sin((k + 1) * 0.9 - age * 5.0))
			c.draw_primitive(PackedVector2Array([one[k], one[k + 1], mid1, mid0]), PackedColorArray([DEEP, DEEP, inner1, inner0]), PackedVector2Array())
			c.draw_primitive(PackedVector2Array([mid0, mid1, two[k + 1], two[k]]), PackedColorArray([inner0, inner1, DEEP, DEEP]), PackedVector2Array())
		for s in rip.stars:
			if s[0] < torn:
				var i := int(s[0] * STEPS)
				var wide: float = (rip.left[i] if s[1] > 0.0 else rip.right[i]) * open
				var out := (line[i + 1] - line[i]).normalized().orthogonal()
				c.draw_circle(at + line[i] + out * wide * s[1], s[3] * open, Color(1.0, 0.95, 1.0, 0.55 + 0.45 * sin(age * 14.0 + s[2])))
	var hot := exp(-age * 9.0)
	c.draw_polyline(one, Color(RIM.lerp(HOT, hot), 0.95), 1.1 + 1.8 * hot, true)
	c.draw_polyline(two, Color(RIM.lerp(HOT, 0.35 + 0.65 * hot), 0.95), 0.9 + 1.8 * hot, true)
	if torn < 1.0:
		c.draw_circle(at + line[last], 3.5, HOT)


static func _draw_devoured(c: CanvasItem, e: Dictionary, t: float) -> void:
	var foot := Vector2(0.0, e.r * e.foot)
	var heart: Vector2 = e.pos + Vector2(0.0, -e.r * 0.55) + e.facing * e.r * 0.5
	var going := clampf((t - DEATH_TIME) / DEVOUR, 0.0, 1.0)
	var glow := smoothstep(0.35, DEATH_TIME, t) * (1.0 - going)
	if glow > 0.0:
		for k in 3:
			c.draw_circle(heart, e.r * (2.6 - 0.7 * k) * glow, Color(RIM, 0.1 + 0.05 * k))
	if going < 1.0:  # dying, shuddering harder and harder, then gone into it
		var shake := Vector2(sin(t * 83.0), sin(t * 71.0)) * 1.6 * smoothstep(0.4, DEATH_TIME, t)
		var pull := going * going
		c.draw_set_transform(heart + shake, 2.2 * pull * (1.0 if e.facing.x >= 0.0 else -1.0), Vector2.ONE * (1.0 - 0.97 * pull))
		UnitTypes.draw_body(c, e.type, e.pos - heart, e.r, e.facing, e.color, 0.75 * going, "death", minf(t / DEATH_TIME, 0.999), e.variant)
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for m in e.motes:
		var k: float = (t - 0.35 - m[2]) / (DEATH_TIME + DEVOUR - 0.35 - m[2])
		if k > 0.0 and k < 1.0:
			var turn := Vector2.from_angle(m[0] + k * k * 2.5)
			var p: Vector2 = heart + turn * m[1] * (1.0 - k * k)
			c.draw_line(p, p + turn * (3.0 + 7.0 * k), Color(RIM.lightened(0.35), 0.85 * k), 1.4)
	var after := t - DEATH_TIME - DEVOUR
	if after > 0.0:  # it shuts, and the air claps in after it
		var k := clampf(after / 0.55, 0.0, 1.0)
		var out := 1.0 - (1.0 - k) * (1.0 - k)
		c.draw_set_transform(e.pos + foot * 0.6, 0.0, Vector2(1.0, 0.6))
		c.draw_arc(Vector2.ZERO, lerpf(6.0, 74.0, out), 0.0, TAU, 40, Color(RIM, 0.9 * (1.0 - k)), 4.0 * (1.0 - k) + 0.5, true)
		c.draw_circle(Vector2.ZERO, lerpf(20.0, 52.0, out), Color(DEEP, 0.4 * (1.0 - k)))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		var flash := maxf(1.0 - after / 0.14, 0.0)
		c.draw_line(heart - Vector2(26.0 * flash, 0.0), heart + Vector2(26.0 * flash, 0.0), Color(HOT, flash), 2.5)
		c.draw_line(heart - Vector2(0.0, 44.0 * flash), heart + Vector2(0.0, 44.0 * flash), Color(HOT, flash), 3.0)
		c.draw_circle(heart, 12.0 * flash, Color(HOT, flash))
