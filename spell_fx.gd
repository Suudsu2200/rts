extends RefCounted
## What some of the spells look like (main.gd draws the rest itself). Seen only: how long they last and whom they
## catch is decided in main.gd.
##   Entangle        thorned vines that burst up in a ring, arch over whoever they've got, and wither
##   Blood Offering  what was spilled, running out along the ground in lines to everyone it reaches
##   Battle Screech  the air itself, buckled into rings
##   orders          where you've just told somebody to go

const BitsFx = preload("res://bits_fx.gd")
const FLAT := 0.8
const BARK := Color(0.2, 0.14, 0.07)
const GREEN := Color(0.24, 0.42, 0.14)
const THORN := Color(0.72, 0.66, 0.42)
const BLOOD := Color(0.62, 0.02, 0.03)


## Something repeatable to scatter things by: 0..1 for i.
static func _r(i: int, salt := 0) -> float:
	return fposmod(sin(float(i) * 12.9898 + salt * 78.233) * 43758.5453, 1.0)


## Entangle, on the ground: the warning (seeds glowing where the vines will come up), then the mat of them.
static func entangle_ground(c: CanvasItem, e: Dictionary) -> void:
	var color: Color = e.color
	var r: float = e.radius
	c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
	if e.t < e.delay:
		var w: float = e.t / e.delay
		c.draw_circle(Vector2.ZERO, r, Color(color, 0.05 + 0.08 * w))
		c.draw_arc(Vector2.ZERO, r * (1.12 - 0.12 * w), 0.0, TAU, 48, Color(color, 0.25 + 0.55 * w), 1.6)
		for i in 9:  # roots feeling their way outward under the grass
			var a := i * TAU / 9.0 + _r(i)
			var last := Vector2.ZERO
			for k in range(1, 8):
				var f := k / 7.0
				if f > w:
					break
				var now := Vector2.from_angle(a + 0.35 * sin(f * 7.0 + i)) * r * 0.95 * f
				c.draw_line(last, now, Color(color.darkened(0.25), 0.7 * (1.0 - 0.6 * f)), 2.6 * (1.0 - 0.7 * f))
				last = now
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var age: float = e.t - e.delay
	var fade := clampf((float(e.hold) - age) / 0.5, 0.0, 1.0)
	var out := 1.0 - pow(1.0 - clampf(age / 0.18, 0.0, 1.0), 2.0)
	c.draw_circle(Vector2.ZERO, r * out, Color(0.07, 0.14, 0.04, 0.34 * fade))
	c.draw_arc(Vector2.ZERO, r * out, 0.0, TAU, 48, Color(color, 0.4 * fade), 1.5)
	for i in 13:  # vines lying across one another
		var from := Vector2.from_angle(_r(i, 1) * TAU) * r * (0.55 + 0.42 * _r(i, 2))
		var to := from.rotated(1.5 + 1.6 * _r(i, 3)) * (0.8 + 0.3 * _r(i, 4))
		var bow := (from + to) * 0.5 * (0.2 + 0.9 * _r(i, 5))
		_vine(c, from * out, bow * out, to * out, 2.5, fade, i, 1.0)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## ...and over everyone's heads: arches of thorn that whip up out of the ground and hold.
static func entangle_over(c: CanvasItem, e: Dictionary) -> void:
	var age: float = e.t - e.delay
	if age < 0.0:
		for i in 12:  # seeds, drifting down
			var f: float = clampf(e.t / e.delay * 1.25 - 0.25 * _r(i, 6), 0.0, 1.0)
			var land: Vector2 = Vector2.from_angle(i * 2.39996) * e.radius * sqrt((i + 0.5) / 12.0) * 0.92 * Vector2(1.0, FLAT)
			var at: Vector2 = e.pos + land + Vector2(sin(f * 7.0 + i) * 7.0 * (1.0 - f), -58.0 * (1.0 - f))
			c.draw_circle(at, 3.6, Color(e.color, 0.22))
			c.draw_circle(at, 1.7, Color(Color(e.color).lightened(0.5), 0.95))
		return
	var hold: float = e.hold
	var fade := clampf((hold - age) / 0.5, 0.0, 1.0)
	for i in 9:  # round the edge, so they don't hide who's in there
		var h := _r(i, 7)
		var spring := clampf((age - 0.1 * h) / 0.16, 0.0, 1.0)
		if spring <= 0.0:
			continue
		var up := (1.0 + 0.35 * sin(spring * PI)) * spring * (0.35 + 0.65 * fade)
		var base: Vector2 = e.pos + Vector2.from_angle(i * TAU / 9.0 + 0.5 * h) * e.radius * (0.72 + 0.2 * _r(i, 13)) * Vector2(1.0, FLAT)
		var reach := (18.0 + 10.0 * h) * (-1.0 if base.x > e.pos.x else 1.0)  # leaning in
		var squeeze := 1.0 - 0.08 * sin(age * 9.0 + i)  # they tighten
		var top := base + Vector2(reach * 0.5, -(24.0 + 16.0 * h) * up * squeeze)
		_vine(c, base, top + Vector2(0.0, -9.0 * up), base + Vector2(reach, 3.0 - 12.0 * (1.0 - spring)), 2.7, fade, i, up)
		if i % 3 == 0 and fade > 0.5:  # and one or two are in flower
			var bloom := clampf((age - 0.35) / 0.3, 0.0, 1.0)
			var crest := base * 0.25 + (top + Vector2(0.0, -9.0 * up)) * 0.5 + (base + Vector2(reach, 3.0)) * 0.25
			for k in 5:
				var way := Vector2.from_angle(k * TAU / 5.0 + i) * 3.4 * bloom
				c.draw_circle(crest + way, 1.9 * bloom, Color(1.0, 0.75, 0.88, fade))
			c.draw_circle(crest, 1.5 * bloom, Color(1.0, 0.85, 0.3, fade))
	if age < 0.45:  # the earth it throws up
		for i in 18:
			var f := age / 0.45
			var a := i * 2.39996
			var at: Vector2 = e.pos + Vector2(cos(a), sin(a) * FLAT) * e.radius * (0.25 + 0.7 * _r(i, 9)) + Vector2(cos(a) * 9.0 * f, -34.0 * f * (1.0 - f) * (0.6 + _r(i, 10)) * 2.0)
			c.draw_circle(at, 2.2 * (1.0 - 0.5 * f), Color(0.3, 0.22, 0.13, 1.0 - f))


## A vine through three points: thick where it starts, thorns all along it and a leaf here and there.
static func _vine(c: CanvasItem, a: Vector2, mid: Vector2, b: Vector2, wide: float, alpha: float, salt: int, grown: float) -> void:
	var steps := 10
	var pts := PackedVector2Array([a])
	for k in range(1, steps + 1):
		var f := float(k) / steps * minf(grown, 1.0)
		pts.append(a.lerp(mid, f).lerp(mid.lerp(b, f), f))
	for coat in 2:  # its dark edge first, then the green of it
		for k in range(1, steps + 1):
			var w := wide * (1.0 - 0.75 * float(k) / steps) + 0.5
			c.draw_line(pts[k - 1], pts[k], Color(BARK if coat == 0 else GREEN.lerp(BARK, 0.3 * _r(salt, k)), alpha), w + 1.2 if coat == 0 else w)
			c.draw_circle(pts[k], (w + 1.2 if coat == 0 else w) * 0.5, Color(BARK if coat == 0 else GREEN.lerp(BARK, 0.3 * _r(salt, k)), alpha))
	for k in range(1, steps):
		if pts[k].distance_squared_to(pts[k - 1]) < 0.04:
			continue  # hardly out of the ground yet
		var way: Vector2 = (pts[k] - pts[k - 1]).normalized()
		var side := way.orthogonal() * (1.0 if k % 2 == 0 else -1.0)
		if k % 3 == 0:  # a leaf
			var leaf := (side + way * 0.6).normalized() * 6.0
			var across := leaf.orthogonal() * 0.28
			c.draw_colored_polygon(PackedVector2Array([pts[k], pts[k] + leaf * 0.45 + across, pts[k] + leaf, pts[k] + leaf * 0.45 - across]), Color(GREEN.lightened(0.25), alpha))
		else:  # a thorn
			c.draw_colored_polygon(PackedVector2Array([pts[k] - way * 1.2, pts[k] + side * 3.6 + way * 1.2, pts[k] + way * 1.2]), Color(THORN, alpha))


## Blood Offering: lines of it racing out along the ground from the one who paid.
static func offering(c: CanvasItem, e: Dictionary, k: float) -> void:
	var r: float = e.radius
	var out := 1.0 - pow(1.0 - minf(k / 0.45, 1.0), 2.0)
	var fade := 1.0 - smoothstep(0.45, 1.0, k)
	c.draw_set_transform(e.pos, 0.0, Vector2(1.0, FLAT))
	c.draw_circle(Vector2.ZERO, 13.0 * out, Color(BLOOD.darkened(0.35), 0.85 * fade))
	for i in 11:
		var a := i * TAU / 11.0 + 0.25 * sin(i * 3.1)
		var last := Vector2.from_angle(a) * 7.0
		for j in range(1, 11):
			var f := j / 10.0
			if f > out:
				break
			var now := Vector2.from_angle(a + 0.22 * sin(f * 8.0 + i * 1.7)) * r * f * (0.82 + 0.18 * sin(i * 2.3))
			c.draw_line(last, now, Color(BLOOD, 0.75 * fade), 4.6 * (1.0 - 0.75 * f))
			c.draw_line(last, now, Color(1.0, 0.25, 0.12, 0.7 * fade), 1.5 * (1.0 - 0.6 * f))
			last = now
	c.draw_arc(Vector2.ZERO, r * out, 0.0, TAU, 48, Color(1.0, 0.2, 0.12, 0.7 * fade * (1.0 - out * 0.4)), 2.2)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in 14:  # and what rises off it
		var f := clampf(k * 1.5 - 0.5 * _r(i, 11), 0.0, 1.0)
		if f > 0.0 and f < 1.0:
			var at: Vector2 = e.pos + Vector2.from_angle(i * 2.4) * Vector2(16.0, 9.0) * _r(i, 12) - Vector2(0.0, 36.0 * f)
			BitsFx.tear(c, at, Vector2(sin(i + k * 9.0) * 3.0, -9.0) * (1.0 - f), 2.6 * (1.0 - f), Color(1.0, 0.2, 0.1, 0.85 * (1.0 - f)))


## Battle Screech: bands of buckled air going down the cone, one behind another.
static func screech(c: CanvasItem, e: Dictionary, k: float) -> void:
	var middle: float = e.dir.angle()
	for w in 5:
		var f := clampf(k * 1.5 - w * 0.12, 0.0, 1.0)
		if f <= 0.0 or f >= 1.0:
			continue
		var r: float = e.length * (0.06 + 0.94 * f)
		var steps := 18
		var inner := PackedVector2Array()
		var outer := PackedVector2Array()
		for i in steps + 1:
			var s := float(i) / steps * 2.0 - 1.0
			var a: float = middle + s * float(e.angle)
			var shiver := 2.2 * sin(s * 17.0 + e.t * 60.0 + w)
			var thick := (5.0 + 7.0 * f) * (1.0 - s * s * 0.85)
			outer.append(e.pos + Vector2.from_angle(a) * (r + shiver))
			inner.append(e.pos + Vector2.from_angle(a) * (r + shiver - thick))
		for i in steps:
			c.draw_primitive(PackedVector2Array([inner[i], outer[i], outer[i + 1], inner[i + 1]]),
					PackedColorArray([Color(e.color, 0.0), Color(e.color, 0.42 * (1.0 - f)), Color(e.color, 0.42 * (1.0 - f)), Color(e.color, 0.0)]), PackedVector2Array())
		c.draw_polyline(outer, Color(Color(e.color).lightened(0.6), 0.85 * (1.0 - f)), 1.5)


## An order given: four darts closing on the spot, and a ring that lands with them.
static func order(c: CanvasItem, at: Vector2, color: Color, k: float, attack: bool) -> void:
	var shut := 1.0 - pow(1.0 - minf(k / 0.45, 1.0), 3.0)
	var fade := 1.0 - smoothstep(0.5, 1.0, k)
	c.draw_set_transform(at, 0.0, Vector2(1.0, 0.62))
	c.draw_arc(Vector2.ZERO, lerpf(20.0, 9.0, shut), 0.0, TAU, 28, Color(color, 0.8 * fade), 1.6)
	if k > 0.35:
		var f := (k - 0.35) / 0.65
		c.draw_arc(Vector2.ZERO, 9.0 + 9.0 * f, 0.0, TAU, 28, Color(color, 0.45 * (1.0 - f)), 1.2)
	for i in 4:
		var way := Vector2.from_angle(PI * 0.25 + i * PI * 0.5 if attack else i * PI * 0.5)
		var tip := way * lerpf(17.0, 5.0, shut)
		var side := way.orthogonal() * 3.4
		c.draw_colored_polygon(PackedVector2Array([tip, tip + way * 8.0 + side, tip + way * 5.6, tip + way * 8.0 - side]), Color(color.lightened(0.25), fade))
	c.draw_circle(Vector2.ZERO, 2.0 * shut, Color(color.lightened(0.4), fade))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
