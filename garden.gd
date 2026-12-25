extends RefCounted
## The garden that comes up round an Elder Ancient while the White Hart is on his way. Moss creeps out from the roots with
## flowers opening behind it, further and further, till the whole ground's in bloom; then he comes out of the tree. It's
## there for anybody to see, which is the point: a scout who finds one knows what's coming, and about when.
##
## The ground it covers is Bloom like any other (building.gd bloom_radius). It stays for as long as the tree stands. Each
## tree can only do it once; if the call's cancelled part way, what has grown dies back.
##
## building.garden (0 to 1) is how far it's got. Everything here is drawing: where each flower goes is worked out once,
## from where the tree is, so it's the same garden on everybody's screen.

const REACH := 224.0        # px from the tree to the edge of it, full grown (its own Bloom reaches 128)
const FADE := 0.07          # how much of it dies back a second, if the call's cancelled
const COUNT := 460
const EDGE := 0.09          # how much of its growth a flower takes to open
const SHEET := preload("res://assets/units/garden.png")
const TEAM := preload("res://assets/units/garden_team.png")
const CELL := 64.0
const FLOWERS := 10         # how many of the sheet's 16 are flowers; the rest are ferns and moss


## [where, which, how big, when it opens, mirrored, sway], furthest up the screen first.
static func plan(b) -> Array:
	var rng := RandomNumberGenerator.new()
	rng.seed = int(b.position.x) * 7919 + int(b.position.y) * 104729
	var out := []
	for i in COUNT:
		var d: float = sqrt(rng.randf_range(0.05, 1.0))
		var a: float = i * 2.39996 + rng.randf_range(-0.4, 0.4)
		var at := Vector2(cos(a), sin(a)) * d * REACH * 0.97
		var flower: bool = rng.randf() < 0.68
		var which: int = rng.randi_range(0, FLOWERS - 1) if flower else rng.randi_range(FLOWERS, 15)
		var size: float = rng.randf_range(14.0, 25.0) if flower else rng.randf_range(20.0, 34.0)
		var later: float = rng.randf_range(0.0, 0.06) + (0.03 if flower else 0.0)
		if absf(at.x) < b.half * 0.8 and absf(at.y) < b.half * 0.8:
			continue  # (under the tree)
		if absf(at.x) < 11.0 and at.y > 0.0 and at.y < b.half + 40.0:
			continue  # the way out of it is left clear
		if b.game.terrain.is_solid_at(b.position + at):
			continue
		out.append([at, which, size, clampf(d * (1.0 - EDGE - 0.07) + later, 0.0, 1.0 - EDGE), 1.0 if rng.randf() < 0.5 else -1.0, rng.randf() * TAU])
	out.sort_custom(func(p, q): return p[0].y < q[0].y)
	return out


## On the ground, beneath everybody.
static func draw(c: CanvasItem, b, now: float) -> void:
	var grown: float = b.garden
	if grown <= 0.0:
		return
	if b.garden_plan.is_empty():
		b.garden_plan = plan(b)
	var here: Vector2 = b.position
	for i in 5:  # moss, thicker toward the tree
		c.draw_circle(here, REACH * grown * (1.0 - 0.13 * i), Color(0.1, 0.32, 0.12, 0.09))
	for p in b.garden_plan:
		var k: float = (grown - p[3]) / EDGE
		if k <= 0.0:
			continue
		k = minf(k, 1.0)
		var pop: float = 1.0 + 2.2 * pow(k - 1.0, 3.0) + 1.2 * pow(k - 1.0, 2.0)  # a little past its size, and back
		var size: float = p[2] * pop
		var at: Vector2 = here + p[0] + Vector2(sin(now * 1.3 + p[5]) * 0.7, 0.0)
		var where := Rect2(at - Vector2(size * 0.5 * p[4], size * 0.62), Vector2(size * p[4], size))
		var cell := Rect2(Vector2(int(p[1]) % 8, int(p[1]) / 8) * CELL, Vector2(CELL, CELL))
		c.draw_texture_rect_region(SHEET, where, cell)
		c.draw_texture_rect_region(TEAM, where, cell, b.color)
	if grown < 1.0:  # where it's got to: a line of light, creeping out
		for i in 40:
			var a := i * TAU / 40.0 + 0.3 * sin(i * 3.7)
			var r := REACH * grown * (0.97 + 0.04 * sin(i * 5.3 + now * 1.7))
			var tw := 0.5 + 0.5 * sin(now * 3.0 + i * 2.1)
			c.draw_circle(here + Vector2(cos(a), sin(a)) * r, 1.0 + 1.1 * tw, Color(0.75, 1.0, 0.85, 0.25 + 0.4 * tw))
	for i in int(18.0 * grown):  # pollen, adrift over it
		var ph := fposmod(now * (0.05 + 0.02 * sin(i * 1.7)) + i * 0.618, 1.0)
		var r := REACH * grown * sqrt(fposmod(i * 0.381, 1.0))
		var at := here + Vector2(cos(i * 2.4), sin(i * 2.4)) * r + Vector2(sin(now * 0.8 + i) * 7.0, -26.0 * ph)
		c.draw_circle(at, 1.3, Color(0.95, 0.97, 0.8, 0.6 * sin(ph * PI)))
