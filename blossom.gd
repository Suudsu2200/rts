extends RefCounted
## An Elder Ancient calling the White Hart comes into flower, in all colours: first in the grass at its foot, then here and
## there along its arms, then up through the crown. That's how anybody who sees the tree can tell what's coming, and about
## when. It all stays within the tree's own footprint. The blossom stays for as long as the tree stands, and
## a tree only does it once. If the call's cancelled part way, what has come out drops again.
##
## And there's something in there: a soft gold light in the hollow under its face, where he'll step out, that comes up and
## beats, slowly at first and quicker the nearer he is. Specks of light drift in to it out of the grass. By the end the
## whole tree shivers at each beat.
##
## building.blossom (0 to 1) is how far on it is; building.stirring is the same for the light, which goes out again once
## he's through. Only drawing.

const Boughs = preload("res://assets/buildings/ancient_boughs.gd")
const SpriteInfo = preload("res://assets/buildings/sprite_info.gd")
const SHEET := preload("res://assets/units/blossom.png")
const CELL := 64.0
const FADE := 0.07          # how much of it drops a second, if the call's cancelled
const HEART := Vector2(138.0, 254.0)   # where he'll be coming from, on the sprite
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
	var up := smoothstep(0.05, 0.9, on)
	for i in 16:  # what's in the hollow: no edge to it, only brighter toward the middle
		var f := i / 15.0
		var r := (15.0 + 12.0 * up + 2.0 * hot) * (1.0 - 0.9 * f)
		var glow := PackedVector2Array()
		for q in 20:
			var a := q * TAU / 20.0
			glow.append(heart + Vector2(cos(a) * r * 0.8, sin(a) * r))
		b.draw_colored_polygon(glow, Color(Color(0.95, 0.62, 0.28).lerp(PALE, f), (0.03 + 0.04 * f) * up * (0.6 + 0.6 * hot)))
	var many := int(4.0 + 14.0 * on)
	for i in many:  # specks of light, out of the grass and in to him
		var ph := fposmod(now * (0.11 + 0.1 * on) + i * 0.618, 1.0)
		var a := i * 2.4 + ph * 1.9
		var far := 50.0 * pow(1.0 - ph, 0.8)
		var at := heart + Vector2(cos(a) * far, sin(a) * far * 0.55 + 16.0 * (1.0 - ph) - 9.0 * sin(ph * PI))
		b.draw_circle(at, 0.5 + 0.5 * ph, Color(PALE, sin(ph * PI) * (0.3 + 0.45 * on)))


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
