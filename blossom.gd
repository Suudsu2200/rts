extends RefCounted
## An Elder Ancient calling the White Hart comes into blossom: along its roots and arms first, then up through the crown
## until there's hardly a leaf to be seen. That's how anybody who sees the tree can tell what's coming, and about when.
## It's all on the tree itself; nothing's put on the ground round it. The blossom stays for as long as the tree stands, and
## a tree only does it once. If the call's cancelled part way, what has come out drops again.
##
## building.blossom (0 to 1) is how far on it is. Only drawing.

const Boughs = preload("res://assets/buildings/ancient_boughs.gd")
const SpriteInfo = preload("res://assets/buildings/sprite_info.gd")
const SHEET := preload("res://assets/units/blossom.png")
const CELL := 64.0
const FADE := 0.07          # how much of it drops a second, if the call's cancelled
const LOW := 0.3            # by when the roots and arms are out
const OPEN := 0.07          # how much of the whole a spray takes to open


## Drawn over the tree, by the tree. scale: world px to one of its sprite's.
static func draw(b, scale: float) -> void:
	var on: float = b.blossom
	if on <= 0.0:
		return
	var now := Time.get_ticks_msec() * 0.001
	var middle: Vector2 = SpriteInfo.ANCHORS.ancient
	_some(b, Boughs.BARK, 0.0, LOW - OPEN, 11.0, on, now, middle, scale)
	_some(b, Boughs.CROWN, LOW - 0.05, 1.0 - OPEN, 12.5, on, now, middle, scale)
	for i in int(9.0 * on):  # petals coming down, and gone by the time they reach the grass
		var ph := fposmod(now * (0.16 + 0.03 * sin(i * 1.7)) + i * 0.618, 1.0)
		var from: Vector2 = (Boughs.CROWN[(i * 23) % Boughs.CROWN.size()] - middle) * scale
		var at := from + Vector2(sin(now * 1.1 + i * 2.0) * 6.0 + 5.0 * ph, 46.0 * ph)
		var turn := Vector2.from_angle(now * 1.6 + i) * 1.9
		var side := turn.orthogonal() * (0.35 + 0.25 * sin(now * 3.0 + i))
		b.draw_colored_polygon(PackedVector2Array([at - turn, at + side, at + turn, at - side]), Color(1.0, 0.88, 0.94, 0.85 * sin(ph * PI)))
	if on > 0.9:  # any moment now
		for i in 14:
			var tw := maxf(sin(now * 2.3 + i * 2.4), 0.0)
			var at: Vector2 = (Boughs.CROWN[(i * 17 + 5) % Boughs.CROWN.size()] - middle) * scale
			b.draw_circle(at, 1.5 * tw, Color(0.9, 0.98, 1.0, 0.9 * tw * (on - 0.9) * 10.0))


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
