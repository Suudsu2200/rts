extends RefCounted
## What happened, kept as it happens, for the end (experiments.gd: "chronicle"; finale.gd hangs it under the board): how big each
## army was, every few seconds, and the handful of things worth telling.

const UnitTypes = preload("res://unit_types.gd")
const EVERY := 4.0
const GOLD := Color(1.0, 0.82, 0.42)
const INK := Color(0.92, 0.94, 0.9)
const DIM := Color(0.66, 0.68, 0.64)
const SIZE := Vector2(560, 236)

var game
var armies := []         # one row for each time looked: what each player's army is worth
var told := []           # [time, what, whose, how much it matters]
var _next := 0.0
var _first := false


func _init(g) -> void:
	game = g


func tick(delta: float) -> void:
	_next -= delta
	if _next > 0.0:
		return
	_next = EVERY
	var row := []
	row.resize(game.players.size())
	row.fill(0.0)
	for u in game.units:
		if not u.is_worker and not u.dead:
			row[u.player_id] += float(u._tdef.cost) / float(u._tdef.get("batch", 1))
	armies.append(row)


func tell(what: String, pid: int, matters: int) -> void:
	told.append([game.match_time, what, pid, matters])


func killed(u, killer_id: int) -> void:
	if not _first and killer_id >= 0 and killer_id != u.player_id:
		_first = true
		tell("First blood: %s, belonging to %s" % [game.a_an(UnitTypes.get_type(u.type_id).name), game.players[u.player_id].name], killer_id, 1)


func razed(b, killer_id: int) -> void:
	if killer_id >= 0:
		tell("%s lost %s" % [game.players[b.player_id].name, game.a_an(b.info().name)], killer_id, 3 if b.info().get("hq", false) else 1)


## The biggest thing that happened to an army in half a minute: [when it ended, whose, what it lost].
func worst() -> Array:
	var best := [0.0, -1, 0.0]
	var span := int(28.0 / EVERY)
	for i in range(span, armies.size()):
		for p in armies[i].size():
			var lost: float = armies[i - span][p] - armies[i][p]
			if lost > best[2]:
				best = [i * EVERY, p, lost]
	return best


## The few that matter most, in the order they happened.
func best(n: int) -> Array:
	var all := told.duplicate()
	var w := worst()
	if w[1] >= 0 and w[2] >= 400.0:
		all.append([w[0], "The great battle: %s lost %d minerals' worth in half a minute" % [game.players[w[1]].name, w[2]], 1 - w[1], 4])
	all.sort_custom(func(a, b): return a[3] > b[3] if a[3] != b[3] else a[0] < b[0])
	all = all.slice(0, n)
	all.sort_custom(func(a, b): return a[0] < b[0])
	return all


func draw(c: Control, font: Font, r: Rect2, t: float) -> void:
	var show := smoothstep(0.6, 1.2, t)
	var g := Rect2(r.position + Vector2(24.0, 34.0), Vector2(r.size.x - 48.0, 74.0))
	c.draw_string(font, r.position + Vector2(24.0, 24.0), "The armies, start to finish", HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(DIM, show))
	var top := 1.0
	for row in armies:
		for v in row:
			top = maxf(top, v)
	c.draw_line(Vector2(g.position.x, g.end.y), g.end, Color(DIM, 0.5 * show), 1.0)
	var upto := smoothstep(0.7, 2.4, t)
	if armies.size() > 1:
		for p in game.players.size():
			var line := PackedVector2Array()
			for i in armies.size():
				var f := float(i) / (armies.size() - 1)
				if f > upto:
					break
				line.append(Vector2(g.position.x + g.size.x * f, g.end.y - g.size.y * armies[i][p] / top))
			if line.size() > 1:
				for i in line.size() - 1:
					c.draw_line(Vector2(line[i].x, g.end.y), line[i], Color(game.players[p].color, 0.13), maxf(g.size.x / armies.size(), 1.0))
				c.draw_polyline(line, game.players[p].color.lightened(0.15), 2.0, true)
	var w := worst()
	if w[1] >= 0 and w[2] >= 400.0 and upto >= 1.0:
		var x: float = g.position.x + g.size.x * float(w[0]) / maxf((armies.size() - 1) * EVERY, 1.0)
		c.draw_dashed_line(Vector2(x, g.position.y), Vector2(x, g.end.y), Color(GOLD, 0.7), 1.2, 4.0)
	var y := g.end.y + 24.0
	var list := best(5)
	if list.is_empty():
		c.draw_string(font, Vector2(r.position.x + 24.0, y), "Nothing anyone will sing about.", HORIZONTAL_ALIGNMENT_LEFT, -1, 14, Color(DIM, show))
	for i in list.size():
		var e: Array = list[i]
		var on := smoothstep(1.6 + 0.22 * i, 1.95 + 0.22 * i, t)
		c.draw_string(font, Vector2(r.position.x + 24.0, y + 20.0 * i), "%d:%02d" % [int(e[0]) / 60, int(e[0]) % 60], HORIZONTAL_ALIGNMENT_LEFT, -1, 13, Color(DIM, on))
		c.draw_rect(Rect2(r.position.x + 66.0, y + 20.0 * i - 9.0, 8.0, 8.0), Color(game.players[e[2]].color, on))
		c.draw_string(font, Vector2(r.position.x + 82.0, y + 20.0 * i), e[1], HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 104.0, 13, Color(GOLD if e[3] >= 3 else INK, on))
