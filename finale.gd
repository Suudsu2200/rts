extends Control
## The end of a match: a moment to watch the last of it come down, and then the winner's people hang
## up a board with how it went. It only draws: the battlefield stays there behind it to look over, and
## R plays again (main.gd).

const UnitTypes = preload("res://unit_types.gd")
const UiSkin = preload("res://ui_skin.gd")
const Chronicle = preload("res://chronicle.gd")

const WAIT := 1.7       # s before anything's said
const DROP := 0.55      # s the board takes to come down
const SIZE := Vector2(560, 318)
const GOLD := Color(1.0, 0.82, 0.42)
const ASH := Color(0.78, 0.74, 0.72)
const INK := Color(0.92, 0.94, 0.9)
const DIM := Color(0.66, 0.68, 0.64)
const WORDS := {
	"human": ["The field is yours, and the bells are ringing.", "The banners are down. The story will be told by someone else."],
	"faedrel": ["The wood is quiet again, and it remembers you.", "The leaves have fallen. Somewhere, a seed has not."],
	"abyssal": ["Everything that was theirs is under the ground now.", "The pit has taken you back. It's in no hurry."],
}

var _game
var _title := ""
var _won := false
var _race := "human"
var _team := Color.WHITE
var _rows := []         # [name, colour, race, minerals mined, kills]
var _army := []         # [unit type, how many are left], the most of them first
var _length := ""
var _t := 0.0
var _told := false
var _bits := []         # what's coming down past the board: [place, speed, size, turn, colour]


func start(game, title: String) -> void:
	_game = game
	_title = title
	_won = title == "VICTORY"
	var me = game.players[game.HUMAN]
	_race = me.race
	_team = me.color
	for p in game.players:
		_rows.append([p.name, p.color, p.race, p.mined, p.kills])
	var left := {}
	for u in game.units:
		if u.player_id == game.HUMAN and not u.dead and not u.is_worker:
			left[u.type_id] = left.get(u.type_id, 0) + 1
	for id in left:
		_army.append([id, left[id]])
	_army.sort_custom(func(a, b): return a[1] > b[1])
	_length = "%d:%02d" % [int(game.match_time) / 60, int(game.match_time) % 60]
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _process(delta: float) -> void:
	_t += delta
	if _t < WAIT:
		return
	if not _told:
		_told = true
		_game.sfx.play(("victory_" + _race) if _won else "defeat", _game.camera.get_screen_center_position())
		for i in 46:
			_bits.append([Vector2(randf(), randf_range(-1.1, 0.0)), randf_range(0.1, 0.2), randf_range(3.0, 6.0), randf() * TAU,
					[_team, _team.lightened(0.35), GOLD][randi() % 3] if _won else ASH.darkened(randf_range(0.1, 0.5))])
	for b in _bits:
		b[0].y += b[1] * delta
		b[3] += delta * 2.2
	queue_redraw()


func _draw() -> void:
	var t := _t - WAIT
	if t < 0.0:
		return
	var here := smoothstep(0.0, 0.5, t)
	var deep := Vector2(150.0, 120.0)
	var out := [Vector2.ZERO, Vector2(size.x, 0.0), size, Vector2(0.0, size.y)]
	var in_ := [deep, Vector2(size.x - deep.x, deep.y), size - deep, Vector2(deep.x, size.y - deep.y)]
	var dark := Color(0.0, 0.0, 0.0, 0.55 * here)
	for i in 4:  # the light goes from the edges of the field
		var j := (i + 1) % 4
		draw_polygon(PackedVector2Array([out[i], out[j], in_[j], in_[i]]), PackedColorArray([dark, dark, Color(0, 0, 0, 0), Color(0, 0, 0, 0)]))
	for b in _bits:
		var at := Vector2(b[0].x * size.x + sin(b[3]) * 14.0, b[0].y * size.y)
		var way: Vector2 = Vector2.from_angle(b[3] * 0.7) * b[2]
		var side: Vector2 = way.orthogonal() * (0.25 + 0.3 * absf(sin(b[3])))
		draw_colored_polygon(PackedVector2Array([at - way, at - way * 0.1 + side, at + way * 1.2, at - way * 0.1 - side]), Color(b[4], 0.85 * (1.0 - smoothstep(0.75, 1.0, b[0].y))))
	# The board swings down, past where it stops, and back.
	var k := clampf(t / DROP, 0.0, 1.0)
	var fall := 1.0 - pow(1.0 - k, 3.0) + 0.05 * sin(clampf((t - DROP * 0.55) / 0.6, 0.0, 1.0) * PI)
	var top := lerpf(-SIZE.y - 40.0, size.y * 0.17, fall)
	var r := Rect2(Vector2((size.x - SIZE.x) * 0.5, top), SIZE)
	if _game.story != null:  # the board hangs a little higher, and the tale of it under that
		r.position.y = lerpf(-SIZE.y - 40.0, size.y * 0.045, fall)
		var under := Rect2(Vector2(r.position.x, r.end.y + 10.0), Chronicle.SIZE)
		under.position.y = lerpf(-under.size.y - 40.0, under.position.y, smoothstep(DROP * 0.7, DROP * 1.5, t))
		UiSkin.panel(self, under, _race, _team)
		draw_rect(under, Color(0.03, 0.03, 0.04, 0.62))
		_game.story.draw(self, get_theme_default_font(), under, t - DROP)
	UiSkin.panel(self, r, _race, _team)
	draw_rect(r, Color(0.03, 0.03, 0.04, 0.5))
	var font := get_theme_default_font()
	var mid := r.position.x
	var big := 58 if _title.length() < 9 else 40
	var hue := GOLD if _won else ASH
	var shine := smoothstep(DROP, DROP + 0.5, t)
	draw_string_outline(font, Vector2(mid, r.position.y + 66.0), _title, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, big, 12, Color(0.05, 0.03, 0.02))
	draw_string(font, Vector2(mid, r.position.y + 66.0), _title, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, big, hue)
	draw_string(font, Vector2(mid, r.position.y + 92.0), WORDS.get(_race, WORDS.human)[0 if _won else 1], HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 15, Color(INK, shine))
	_draw_rows(font, r, t)
	_draw_army(font, r, t)
	draw_string(font, Vector2(mid, r.end.y - 10.0), "%s on the field      R  play again" % _length, HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 14, Color(DIM, smoothstep(1.6, 2.2, t)))


## Who gathered what and killed how many, the numbers running up as you look.
func _draw_rows(font: Font, r: Rect2, t: float) -> void:
	var y := r.position.y + 122.0
	var x := r.position.x + 46.0
	var count := smoothstep(0.7, 1.7, t)
	draw_string(font, Vector2(x + 240.0, y), "Minerals", HORIZONTAL_ALIGNMENT_RIGHT, 100.0, 13, Color(DIM, count))
	draw_string(font, Vector2(x + 360.0, y), "Kills", HORIZONTAL_ALIGNMENT_RIGHT, 100.0, 13, Color(DIM, count))
	for i in _rows.size():
		var row: Array = _rows[i]
		var line := y + 22.0 * (i + 1)
		draw_rect(Rect2(x, line - 11.0, 11.0, 11.0), Color(row[1], count))
		draw_string(font, Vector2(x + 20.0, line), "%s, %s" % [row[0], UnitTypes.RACES[row[2]].name], HORIZONTAL_ALIGNMENT_LEFT, 240.0, 16, Color(INK, count))
		draw_string(font, Vector2(x + 240.0, line), str(int(row[3] * count)), HORIZONTAL_ALIGNMENT_RIGHT, 100.0, 16, Color(INK, count))
		draw_string(font, Vector2(x + 360.0, line), str(int(row[4] * count)), HORIZONTAL_ALIGNMENT_RIGHT, 100.0, 16, Color(INK, count))


## Whoever's still standing, one after another, with how many there are.
func _draw_army(font: Font, r: Rect2, t: float) -> void:
	var n := mini(_army.size(), 8)
	var y := r.end.y - 62.0
	if n == 0:
		draw_string(font, Vector2(r.position.x, y + 14.0), "Nobody was left standing.", HORIZONTAL_ALIGNMENT_CENTER, r.size.x, 15, Color(DIM, smoothstep(1.2, 1.8, t)))
		return
	var gap := minf(62.0, (r.size.x - 60.0) / n)
	for i in n:
		var shown := smoothstep(1.1 + 0.09 * i, 1.35 + 0.09 * i, t)
		if shown <= 0.0:
			continue
		var id: String = _army[i][0]
		var info := UnitTypes.get_type(id)
		var at := Vector2(r.get_center().x + (i - (n - 1) * 0.5) * gap, y)
		var fit: float = info.get("portrait_scale", 1.0)
		var body: float = 17.0 * (fit + (1.0 - fit) * 0.25) / (info.get("sprite_scale", 1.0) * 0.7 + 0.3)
		UnitTypes.draw_body(self, id, at + Vector2(0.0, 7.0 * (1.0 - shown)), body, UiSkin.LOOK, Color(_team, shown))
		draw_string_outline(font, at + Vector2(-26.0, 36.0), "%d" % _army[i][1], HORIZONTAL_ALIGNMENT_CENTER, 52.0, 14, 5, Color(0, 0, 0, shown))
		draw_string(font, at + Vector2(-26.0, 36.0), "%d" % _army[i][1], HORIZONTAL_ALIGNMENT_CENTER, 52.0, 14, Color(INK, shown))
