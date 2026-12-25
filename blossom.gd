extends RefCounted
## An Elder Ancient calling the White Hart comes into flower, in all colours: first in the grass at its foot, then here and
## there along its arms, then up through the crown. That's how anybody who sees the tree can tell what's coming, and about
## when. It all stays within the tree's own footprint. The blossom stays for as long as the tree stands, and
## a tree only does it once. If the call's cancelled part way, what has come out drops again.
##
## And there's something in there. Light comes up in the cracks of its bark, from its fingers and its roots in toward where
## he'll step out, and beats: slowly at first, and quicker the nearer he is. Specks of light drift in to it out of the
## grass. By the end the bark's just parting, and the whole tree shivers at each beat.
##
## building.blossom (0 to 1) is how far on it is; building.stirring is the same for the light, which goes out again once
## he's through. Only drawing.

const Boughs = preload("res://assets/buildings/ancient_boughs.gd")
const SpriteInfo = preload("res://assets/buildings/sprite_info.gd")
const SHEET := preload("res://assets/units/blossom.png")
const CELL := 64.0
const FADE := 0.07          # how much of it drops a second, if the call's cancelled
## The cracks the light comes up in, in px on the tree's sprite: each from its far end in toward the way out, and none of
## them over its eyes or its leaves.
## [when it starts (0 to 1), when it's come all the way, how wide, its points]
const CRACKS := [
	[0.02, 0.5, 1, [Vector2(37.0, 284.0), Vector2(36.5, 278.4), Vector2(35.9, 272.8), Vector2(35.1, 267.3), Vector2(33.0, 262.0), Vector2(36.3, 257.2), Vector2(37.2, 251.6), Vector2(38.0, 246.0), Vector2(38.6, 241.2), Vector2(34.3, 237.4), Vector2(34.9, 232.5), Vector2(34.0, 228.0), Vector2(37.5, 224.5), Vector2(38.5, 219.7), Vector2(41.4, 215.9), Vector2(42.0, 211.0), Vector2(45.2, 207.0), Vector2(49.9, 205.4), Vector2(53.5, 202.0), Vector2(58.0, 200.0), Vector2(61.9, 201.8), Vector2(65.9, 203.6), Vector2(70.0, 205.0), Vector2(74.8, 208.6), Vector2(77.5, 213.7), Vector2(80.0, 219.0), Vector2(83.7, 223.6), Vector2(84.6, 229.8), Vector2(89.0, 234.0), Vector2(90.8, 239.2), Vector2(95.5, 242.7), Vector2(97.0, 248.0), Vector2(100.7, 251.9), Vector2(106.4, 252.9), Vector2(110.0, 257.0), Vector2(114.6, 255.9), Vector2(119.0, 254.0)]],
	[0.08, 0.55, 1, [Vector2(229.0, 286.0), Vector2(228.3, 280.8), Vector2(228.6, 275.7), Vector2(232.6, 271.2), Vector2(232.0, 266.0), Vector2(229.5, 261.8), Vector2(228.0, 257.3), Vector2(229.2, 251.9), Vector2(226.0, 248.0), Vector2(228.4, 243.8), Vector2(227.2, 238.8), Vector2(230.7, 234.9), Vector2(230.0, 230.0), Vector2(228.1, 225.2), Vector2(226.6, 220.2), Vector2(223.0, 216.2), Vector2(222.0, 211.0), Vector2(219.4, 206.3), Vector2(215.0, 203.5), Vector2(212.0, 199.2), Vector2(207.0, 197.0), Vector2(202.4, 197.3), Vector2(199.3, 201.0), Vector2(195.0, 202.0), Vector2(191.2, 204.5), Vector2(187.0, 206.0), Vector2(185.8, 211.2), Vector2(183.5, 215.9), Vector2(180.0, 220.0), Vector2(178.4, 225.6), Vector2(174.6, 229.7), Vector2(171.0, 234.0), Vector2(168.6, 238.2), Vector2(168.7, 243.5), Vector2(165.0, 247.0)]],
	[0.2, 0.62, 1.2, [Vector2(116.0, 296.0), Vector2(117.7, 291.1), Vector2(117.4, 285.9), Vector2(119.0, 281.0), Vector2(116.7, 276.9), Vector2(116.8, 271.9), Vector2(114.0, 268.0), Vector2(115.9, 264.0), Vector2(117.4, 259.7), Vector2(120.0, 256.0), Vector2(119.6, 251.7), Vector2(120.1, 247.3), Vector2(119.0, 243.0), Vector2(120.4, 238.6), Vector2(125.7, 237.5), Vector2(127.0, 233.0), Vector2(126.8, 227.9), Vector2(130.0, 224.0)]],
	[0.3, 0.68, 1, [Vector2(191.0, 276.0), Vector2(189.1, 271.5), Vector2(186.8, 267.3), Vector2(183.0, 264.0), Vector2(179.7, 258.4), Vector2(180.0, 252.0), Vector2(176.1, 248.1), Vector2(171.0, 246.0), Vector2(165.6, 247.5), Vector2(160.0, 248.0)]],
	[0.42, 0.75, 0.8, [Vector2(72.0, 238.0), Vector2(75.8, 240.8), Vector2(80.0, 243.0), Vector2(82.2, 239.8), Vector2(86.0, 240.0), Vector2(89.8, 241.9), Vector2(91.0, 246.0), Vector2(95.5, 246.9), Vector2(99.0, 250.0)]],
	[0.5, 0.8, 0.7, [Vector2(24.0, 240.0), Vector2(27.8, 238.1), Vector2(29.0, 234.0), Vector2(30.6, 230.3), Vector2(34.0, 228.0)]],
	[0.55, 0.8, 0.7, [Vector2(241.0, 222.0), Vector2(237.4, 223.8), Vector2(235.0, 227.0), Vector2(231.7, 227.1), Vector2(230.0, 230.0)]],
	[0.6, 0.88, 0.8, [Vector2(131.0, 164.0), Vector2(127.5, 167.8), Vector2(127.0, 173.0), Vector2(130.5, 177.2), Vector2(133.0, 182.0), Vector2(131.5, 187.2), Vector2(129.0, 192.0)]],
	[0.66, 0.9, 0.7, [Vector2(188.0, 232.0), Vector2(184.5, 230.4), Vector2(181.0, 229.0), Vector2(181.5, 224.4), Vector2(180.0, 220.0)]],
]
const HEART := Vector2(131.0, 246.0)   # where he'll be coming from, on the sprite
const WARM := Color(1.0, 0.86, 0.55)
const PALE := Color(1.0, 0.98, 0.92)
const OPEN := 0.09          # how much of the whole a spray takes to open


## Drawn over the tree, by the tree. scale: world px to one of its sprite's.
static func draw(b, scale: float) -> void:
	var on: float = b.blossom
	if on <= 0.0:
		return
	var now := Time.get_ticks_msec() * 0.001
	var middle: Vector2 = SpriteInfo.ANCHORS.ancient
	if b.stirring > 0.0:
		_draw_stirring(b, middle, scale)
	_some(b, Boughs.FOOT, 0.0, 0.3, 12.0, on, now, middle, scale)
	_some(b, Boughs.BARK, 0.25, 0.5, 11.0, on, now, middle, scale)
	_some(b, Boughs.CROWN, 0.45, 1.0 - OPEN, 15.0, on, now, middle, scale)
	for i in int(5.0 * on):  # petals coming down, and gone by the time they reach the grass
		var ph := fposmod(now * (0.16 + 0.03 * sin(i * 1.7)) + i * 0.618, 1.0)
		var from: Vector2 = (Boughs.CROWN[(i * 23) % Boughs.CROWN.size()] - middle) * scale
		var at := from + Vector2(sin(now * 1.1 + i * 2.0) * 6.0 + 5.0 * ph, 46.0 * ph)
		var turn := Vector2.from_angle(now * 1.6 + i) * 1.9
		var side := turn.orthogonal() * (0.35 + 0.25 * sin(now * 3.0 + i))
		b.draw_colored_polygon(PackedVector2Array([at - turn, at + side, at + turn, at - side]), Color(1.0, 0.88, 0.94, 0.85 * sin(ph * PI)))
	if on > 0.9:  # any moment now
		for i in 10:
			var tw := maxf(sin(now * 2.3 + i * 2.4), 0.0)
			var at: Vector2 = (Boughs.CROWN[(i * 17 + 5) % Boughs.CROWN.size()] - middle) * scale
			b.draw_circle(at, 1.5 * tw, Color(0.9, 0.98, 1.0, 0.9 * tw * (on - 0.9) * 10.0))


## How hard its heart is beating at this moment, 0 to 1: a double beat, quicker as he comes. late: s behind.
static func beat(b, late: float = 0.0) -> float:
	var ph := fposmod(b.heartbeat - late, 1.0)
	return exp(-pow((ph - 0.12) / 0.07, 2.0)) + 0.6 * exp(-pow((ph - 0.36) / 0.09, 2.0))


## How many times a second.
static func pace(b) -> float:
	return lerpf(0.42, 1.25, b.stirring * b.stirring)


## How far the tree's shaken to the side by it, world px. Nothing until he's nearly here.
static func shiver(b) -> float:
	var near := smoothstep(0.78, 1.0, b.stirring)
	return 0.0 if near <= 0.0 else 0.9 * near * beat(b) * sin(Time.get_ticks_msec() * 0.075)


static func _draw_stirring(b, middle: Vector2, scale: float) -> void:
	var on: float = b.stirring
	var now := Time.get_ticks_msec() * 0.001
	var heart := (HEART - middle) * scale
	var hot := beat(b)
	for i in 5:  # what's behind the bark
		b.draw_circle(heart, (13.0 + 13.0 * on + 2.5 * hot) * (1.0 - 0.18 * i), Color(WARM.lerp(PALE, i / 4.0), (0.03 + 0.05 * on) * (0.55 + 0.6 * hot) * smoothstep(0.05, 0.3, on)))
	for crack in CRACKS:
		var come := clampf((on - crack[0]) / (crack[1] - crack[0]), 0.0, 1.0)
		if come > 0.0:
			_draw_crack(b, crack[3], come, crack[2], middle, scale)
	var parting := smoothstep(0.82, 1.0, on)  # the way out, a hair's breadth open
	if parting > 0.0:
		var tall := 32.0 * parting
		var foot := heart + Vector2(0.0, 16.0)
		for i in 3:
			var w := (2.6 - 0.8 * i) * parting * (0.7 + 0.5 * hot)
			b.draw_colored_polygon(PackedVector2Array([foot + Vector2(-w * 0.5, 0.0), foot + Vector2(-w, -tall * 0.4), foot + Vector2(-w * 0.3 + 0.8, -tall * 0.72), foot + Vector2(0.4, -tall),
					foot + Vector2(w * 0.6 + 0.8, -tall * 0.66), foot + Vector2(w, -tall * 0.34), foot + Vector2(w * 0.5, 0.0)]), Color(WARM.lerp(Color.WHITE, i / 2.0), 0.35 + 0.25 * i))
	var many := int(4.0 + 14.0 * on)
	for i in many:  # specks of light, out of the grass and in to him
		var ph := fposmod(now * (0.11 + 0.1 * on) + i * 0.618, 1.0)
		var a := i * 2.4 + ph * 1.9
		var far := 50.0 * pow(1.0 - ph, 0.8)
		var at := heart + Vector2(cos(a) * far, sin(a) * far * 0.55 + 16.0 * (1.0 - ph) - 9.0 * sin(ph * PI))
		b.draw_circle(at, 0.5 + 0.5 * ph, Color(PALE, sin(ph * PI) * (0.3 + 0.45 * on)))


## One crack, as far in as the light has come, each beat running along it inward.
static func _draw_crack(b, points: Array, come: float, wide: float, middle: Vector2, scale: float) -> void:
	var n := points.size() - 1
	var upto := come * n
	var line := PackedVector2Array()
	for i in n + 1:
		if i > upto:
			line.append((points[i - 1].lerp(points[i], upto - (i - 1)) - middle) * scale)
			break
		line.append((points[i] - middle) * scale)
	if line.size() < 2:
		return
	var rise := minf(come * 3.0, 1.0)
	var whole := (0.4 + 0.6 * beat(b, -0.15)) * rise
	b.draw_polyline(line, Color(WARM, 0.13 * whole), wide * 4.5, true)
	b.draw_polyline(line, Color(WARM, 0.3 * whole), wide * 1.9, true)
	for i in line.size() - 1:
		var along := float(i) / n
		var hot := beat(b, -0.3 * (1.0 - along))
		var w: float = wide * (0.4 + 0.6 * along) * (0.6 + 0.4 * absf(sin(i * 1.7)))   # (no two stretches of bark alike)
		b.draw_line(line[i], line[i + 1], Color(WARM.lerp(PALE, hot), (0.35 + 0.6 * hot) * rise), w * 0.8, true)


static func _some(b, places: Array, from: float, to: float, big: float, on: float, now: float, middle: Vector2, scale: float) -> void:
	var n := places.size()
	for i in n:
		var k: float = (on - lerpf(from, to, float(i) / n)) / OPEN
		if k <= 0.0:
			return  # they come out in order
		k = minf(k, 1.0) - 1.0
		var pop: float = 1.0 + 2.2 * k * k * k + 1.2 * k * k  # a little past its size, and back
		var size: float = big * pop * (0.82 + 0.36 * fposmod(i * 0.618, 1.0))
		var at: Vector2 = (places[i] - middle) * scale + Vector2(sin(now * 1.2 + i * 1.9) * 0.4, 0.0)
		var flip := 1.0 if i % 2 == 0 else -1.0
		b.draw_texture_rect_region(SHEET, Rect2(at - Vector2(size * 0.5 * flip, size * 0.5), Vector2(size * flip, size)), Rect2((i * 5 % 8) * CELL, 0.0, CELL, CELL))
