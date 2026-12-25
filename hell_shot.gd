extends RefCounted
## An Infernal Engine's shot, drawn: the burning skull-sized coal it throws, where it comes down, and the
## ground it leaves alight. Seen only: where it goes and what it burns is main.gd.

const BitsFx = preload("res://bits_fx.gd")
const FLAT := 0.9  # (nearly round: what burns is a circle)
const SMOKE := Color(0.09, 0.07, 0.07)


## Where it's coming down, from the moment it's thrown. The inner circle is exactly what the blast will reach (round,
## not flattened: that's how the damage is measured), and it doesn't move. The outer one closes on it at a steady
## rate, and they meet as it lands. Lines only, and faint ones, so
## nobody standing there is hidden.
static func warning(c: CanvasItem, at: Vector2, r: float, k: float) -> void:
	var seen := minf(k * 14.0, 1.0)
	c.draw_arc(at, r, 0.0, TAU, 64, Color(0.12, 0.02, 0.0, 0.14 * seen), 4.0)  # (a dark edge, to read on any ground)
	c.draw_arc(at, r, 0.0, TAU, 64, Color(BitsFx.FLAME.lerp(BitsFx.COAL, 0.35), 0.4 * seen), 2.0)
	var wide := r * lerpf(2.3, 1.0, k)
	var heat := BitsFx.FLAME.lerp(BitsFx.HOT, k)
	c.draw_arc(at, wide, 0.0, TAU, 72, Color(heat, (0.14 + 0.28 * k) * seen), 1.4 + 1.6 * k)
	for i in 4:  # four teeth on the closing one, pointing in
		var way := Vector2.from_angle(i * TAU / 4.0 + PI * 0.25)
		var side := way.orthogonal() * 3.2
		c.draw_colored_polygon(PackedVector2Array([at + way * wide + side, at + way * wide - side, at + way * (wide - 6.5)]), Color(heat, (0.16 + 0.28 * k) * seen))


## In flight. path: where it is, and where it has been, newest first; low: 0 at the top of its arc, 1 at the ground.
static func ball(c: CanvasItem, path: PackedVector2Array, now: float, low: float, hang: float) -> void:
	if path.size() < 2:
		return
	var n := path.size()
	for i in range(n - 1, 0, -1):  # smoke, then the fire coming off it
		var f := float(i) / n
		var drift := Vector2(sin(now * 3.0 + i) * 2.0, -5.0 * f)
		for ring in 3:
			c.draw_circle(path[i] + drift, (3.5 + 8.0 * f) * (1.0 - 0.25 * ring), Color(SMOKE, 0.13 * (1.0 - f)))
	for i in range(n - 1, 0, -1):
		var f := float(i) / n
		var back := path[i] - path[i - 1]
		if back.length_squared() < 0.01:
			continue
		var side := back.orthogonal().normalized() * sin(now * 21.0 + i * 2.3) * 3.6 * (0.4 + f)
		var heat := BitsFx.HOT.lerp(BitsFx.FLAME, minf(f * 2.6, 1.0)).lerp(BitsFx.COAL, maxf(f * 1.7 - 0.7, 0.0))
		BitsFx.tear(c, path[i] + side, back.normalized() * (15.0 - 7.0 * f), 4.6 * (1.0 - f) + 0.4, Color(heat, 0.75 * (1.0 - f)))
	var at := path[0]
	var way := (path[1] - at).normalized()
	var big := 8.0 + 2.5 * hang + 0.7 * sin(now * 23.0)
	for ring in 4:
		c.draw_circle(at, big * (2.7 - 0.45 * ring), Color(BitsFx.FLAME, 0.07))
	for i in 5:  # tongues streaming back off it, longer as it plunges
		var a := (i - 2) * 0.38 + 0.14 * sin(now * 17.0 + i * 1.9)
		var long := big * (1.9 + 0.5 * sin(now * 19.0 + i * 2.1) + 1.7 * low) * (1.0 - 0.16 * absf(i - 2.0))
		BitsFx.tear(c, at, way.rotated(a) * long, big * 0.62, Color(BitsFx.COAL.lerp(BitsFx.FLAME, 0.4), 0.8))
	BitsFx.tear(c, at, way * big * (2.1 + 1.2 * low), big * 0.95, Color(BitsFx.FLAME, 0.95))
	BitsFx.tear(c, at, way * big * (1.2 + 0.7 * low), big * 0.66, BitsFx.HOT)
	c.draw_circle(at - way * big * 0.12, big * 0.36, Color(1.0, 0.98, 0.88))


## It hits: a flash, fire thrown out along the ground and up, embers, and smoke that doesn't linger.
static func impact(c: CanvasItem, at: Vector2, r: float, k: float, turn: float) -> void:
	var out := 1.0 - pow(1.0 - k, 3.0)
	c.draw_set_transform(at, 0.0, Vector2(1.0, FLAT))
	c.draw_arc(Vector2.ZERO, r * lerpf(0.5, 2.0, out), 0.0, TAU, 56, Color(1.0, 0.72, 0.38, 0.6 * pow(1.0 - k, 2.0)), 3.0 * (1.0 - k) + 0.5)
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in 7:  # smoke
		var a := turn + i * TAU / 7.0
		var up := Vector2(cos(a) * r * 0.7 * out, sin(a) * r * 0.35 * out - 34.0 * k)
		for ring in 3:
			c.draw_circle(at + up, (6.0 + 13.0 * k) * (1.0 - 0.25 * ring), Color(SMOKE, 0.13 * (1.0 - k)))
	for i in 7:  # the fire that goes straight up
		var tall := (50.0 - 11.0 * absf(i - 3.0)) * sin(minf(k * 1.7, 1.0) * PI)
		if tall > 1.0:
			var foot := at + Vector2((i - 3) * r * 0.17, 3.0 - absf(i - 3.0))
			BitsFx.tear(c, foot, Vector2((i - 3) * 2.4 + 4.0 * sin(turn + i * 2.0), -tall), r * 0.14, Color(BitsFx.FLAME.lerp(BitsFx.COAL, clampf(k * 2.0, 0.0, 1.0)), 0.85))
			BitsFx.tear(c, foot, Vector2((i - 3) * 1.4, -tall * 0.6), r * 0.08, Color(BitsFx.HOT, 0.8))
	BitsFx.blaze(c, at, r * 0.95, 0.16 + 0.84 * k)
	for i in 14:  # embers
		var a := turn * 1.7 + i * 2.39996
		var far := r * (0.7 + 1.1 * absf(sin(i * 3.3))) * out
		var hop := 44.0 * absf(cos(i * 1.7)) * 4.0 * k * (1.0 - k)
		c.draw_circle(at + Vector2(cos(a) * far, sin(a) * far * FLAT - hop), 1.5 * (1.0 - k) + 0.3, Color(BitsFx.HOT.lerp(BitsFx.FLAME, k), 1.0 - k))


## The ground it leaves burning. alight: 0..1, coming up and dying down.
static func ground(c: CanvasItem, at: Vector2, r: float, alight: float, now: float, turn: float) -> void:
	c.draw_set_transform(at, 0.0, Vector2(1.0, FLAT))
	for i in 7:  # scorched, with no edge to it
		c.draw_circle(Vector2.ZERO, r * (1.22 - 0.1 * i), Color(0.05, 0.02, 0.01, 0.12 * alight))
	for i in 9:  # patches of it still glowing
		var a := turn + i * 2.39996
		var here := Vector2.from_angle(a) * r * 0.85 * sqrt((i + 0.5) / 9.0)
		var beat := 0.7 + 0.3 * sin(now * 3.1 + i * 1.7)
		for ring in 2:
			c.draw_circle(here, r * (0.3 - 0.11 * ring), Color(BitsFx.FLAME, 0.09 * alight * beat))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for i in 17:  # flames, those at the back first
		var y := (i + 0.5) / 17.0 * 2.0 - 1.0
		var x := sqrt(1.0 - y * y) * sin(i * 2.7 + turn) * 0.95
		var beat := fposmod(now * (1.1 + 0.25 * (i % 4)) + i * 0.37, 1.0)
		var foot := at + Vector2(x * r, y * r * FLAT)
		var tall := (6.0 + 8.0 * sin(beat * PI)) * alight * (0.75 + 0.35 * sin(i * 4.1))
		var lean := Vector2(2.6 * sin(now * 5.0 + i * 1.3), -1.0 * tall)
		BitsFx.tear(c, foot, lean, 2.9 * alight, Color(BitsFx.COAL.lerp(BitsFx.FLAME, 0.45), 0.7 * alight))
		BitsFx.tear(c, foot, lean * 0.75, 2.0 * alight, Color(BitsFx.FLAME, 0.85 * alight))
		BitsFx.tear(c, foot, lean * 0.42, 1.2 * alight, Color(BitsFx.HOT, 0.9 * alight))
		if beat > 0.6:
			c.draw_circle(foot + lean - Vector2(0.0, (beat - 0.6) * 38.0), 0.9, Color(1.0, 0.65, 0.25, (1.0 - beat) * 2.2 * alight))
