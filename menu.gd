extends Control
## Main menu: the title, a card per race to pick from (GameSettings.RACES),
## the chosen race's units marching past on a torch-lit field with what it's
## about, and Play / Quit. Keys: Left/Right pick a race, Enter plays, Esc quits.
## Runs started for testing (`-- --autotest=…` or `--shot=…`) skip straight into the game.

const UnitTypes = preload("res://unit_types.gd")
const Experiments = preload("res://experiments.gd")

const GOLD := Color(0.95, 0.8, 0.42)
const INK := Color(0.9, 0.92, 0.86)
const DIM := Color(0.62, 0.66, 0.6)
const TEAM := Color(0.25, 0.55, 1.0)  # the human player's colour in game

var _races: Array = GameSettings.RACES.keys()
var _pick := 0
var _hover := ""           # "race:N", "play", "quit" or ""
var _clock := 0.0
var _rects := {}           # hit areas, rebuilt each draw
var _embers := []          # [pos, vel, life]
var _bench := false        # the list of experiments is up


func _ready() -> void:
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--autotest=") or arg.begins_with("--shot="):
			_play.call_deferred()
			return
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_pick = maxi(0, _races.find(GameSettings.race))
	for i in 40:
		_embers.append(_new_ember(true))


func _process(delta: float) -> void:
	_clock += delta
	for e in _embers:
		e[0] += e[1] * delta
		e[2] -= delta
	for i in _embers.size():
		if _embers[i][2] <= 0.0:
			_embers[i] = _new_ember(false)
	queue_redraw()


func _new_ember(anywhere: bool) -> Array:
	var s := get_viewport_rect().size
	var pos := Vector2(randf() * s.x, (randf() if anywhere else 1.02) * s.y)
	return [pos, Vector2(randf_range(-8, 8), randf_range(-38, -14)), randf_range(4.0, 11.0)]


func _play() -> void:
	GameSettings.race = _races[_pick]
	get_tree().change_scene_to_file("res://main.tscn")


func _input(event: InputEvent) -> void:
	if event is InputEventKey and event.pressed and not event.echo:
		if event.keycode == KEY_E or (_bench and event.keycode == KEY_ESCAPE):
			_bench = not _bench
			return
		match event.keycode:
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE:
				_play()
			KEY_ESCAPE:
				get_tree().quit()
			KEY_LEFT:
				_pick = maxi(0, _pick - 1)
			KEY_RIGHT:
				_pick = mini(_races.size() - 1, _pick + 1)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = ""
		for k in _rects:
			if _rects[k].has_point(event.position):
				_hover = k
	elif event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		for k in _rects:
			if _rects[k].has_point(event.position):
				if k == "bench":
					_bench = not _bench
				elif k == "all":
					var all_on := Experiments.LIST.all(func(e): return Experiments.on(e.id))
					for e in Experiments.LIST:
						Experiments.turn(e.id, not all_on)
				elif k.begins_with("exp:"):
					var id: String = k.get_slice(":", 1)
					Experiments.turn(id, not Experiments.on(id))
				elif k == "play":
					_play()
				elif k == "quit":
					get_tree().quit()
				elif k.begins_with("race:"):
					_pick = int(k.get_slice(":", 1))
				return


# --- Drawing -------------------------------------------------------------------------

func _draw() -> void:
	_rects.clear()
	var s := size
	var font := ThemeDB.fallback_font
	var race: Dictionary = GameSettings.RACES[_races[_pick]]

	# Night sky to dark earth, a band of field the army marches along, embers rising.
	draw_rect(Rect2(Vector2.ZERO, s), Color(0.035, 0.05, 0.045))
	for i in 24:
		var k := i / 24.0
		draw_rect(Rect2(0, s.y * k, s.x, s.y / 24.0 + 1), Color(0.05, 0.075, 0.065).lerp(Color(0.09, 0.075, 0.05), k * k))
	var field := Rect2(0, s.y * 0.6, s.x, s.y * 0.26)
	draw_rect(field, Color(0.1, 0.12, 0.07))
	draw_rect(Rect2(field.position, Vector2(s.x, 2)), Color(0.25, 0.28, 0.16, 0.6))
	for e in _embers:
		var a: float = clampf(e[2] / 3.0, 0.0, 1.0)
		draw_circle(e[0], 1.6, Color(1.0, 0.6, 0.25, 0.55 * a))

	# Title.
	var title := "SPAWN WARS"
	var tw := font.get_string_size(title, HORIZONTAL_ALIGNMENT_LEFT, -1, 64).x
	var tpos := Vector2((s.x - tw) * 0.5, 92)
	draw_string_outline(font, tpos + Vector2(0, 3), title, HORIZONTAL_ALIGNMENT_LEFT, -1, 64, 10, Color(0, 0, 0, 0.6))
	draw_string(font, tpos, title, HORIZONTAL_ALIGNMENT_LEFT, -1, 64, GOLD)
	_centered(font, "Choose your people", Vector2(s.x * 0.5, 124), 16, DIM)

	# Race cards along the top.
	var cw := 190.0
	var ch := 64.0
	var n := _races.size()
	var x0 := (s.x - (n * cw + (n - 1) * 16.0)) * 0.5
	for i in n:
		var r := Rect2(x0 + i * (cw + 16.0), 146, cw, ch)
		if i < _races.size():
			_rects["race:%d" % i] = r
			_draw_race_card(font, r, GameSettings.RACES[_races[i]], i == _pick, _hover == "race:%d" % i)
		else:
			draw_rect(r, Color(0.06, 0.07, 0.065, 0.8))
			draw_rect(r, Color(0.3, 0.32, 0.28, 0.6), false, 1.5)
			_centered(font, "? ? ?", r.get_center() + Vector2(0, -2), 20, Color(0.45, 0.48, 0.42))
			_centered(font, "More peoples stir", r.get_center() + Vector2(0, 20), 12, Color(0.4, 0.42, 0.38))

	if _bench:
		_rects.clear()
		_draw_bench(font, s)
		return

	# The chosen race's army marching left to right across the field.
	_draw_parade(race, field)

	# About the race, centred under the cards.
	var w := minf(760.0, s.x - 80.0)
	var y := 248.0
	_centered(font, race.name, Vector2(s.x * 0.5, y), 30, INK)
	_centered(font, race.tagline, Vector2(s.x * 0.5, y + 24), 15, GOLD)
	var dw := w
	var dpos := Vector2((s.x - dw) * 0.5, y + 52)
	draw_multiline_string(font, dpos, race.desc, HORIZONTAL_ALIGNMENT_CENTER, dw, 14, -1, Color(INK, 0.85))
	var dh := font.get_multiline_string_size(race.desc, HORIZONTAL_ALIGNMENT_CENTER, dw, 14).y
	var ty := dpos.y + dh + 10
	for t in race.traits:
		_centered(font, "•  " + t, Vector2(s.x * 0.5, ty), 13, DIM)
		ty += 18

	# Buttons under the field.
	var by := field.end.y + 22
	var play := Rect2(s.x * 0.5 - 320, by, 200, 48)
	var bench := Rect2(s.x * 0.5 - 100, by, 200, 48)
	var quit := Rect2(s.x * 0.5 + 120, by, 200, 48)
	_rects["bench"] = bench
	var tried := Experiments.LIST.filter(func(e): return Experiments.on(e.id)).size()
	_draw_button(font, bench, "Experiments  %d/%d" % [tried, Experiments.LIST.size()], "E", false, _hover == "bench")
	_rects["play"] = play
	_rects["quit"] = quit
	_draw_button(font, play, "Play as %s" % race.name, "Enter", true, _hover == "play")
	_draw_button(font, quit, "Quit", "Esc", false, _hover == "quit")


## The things being tried out (experiments.gd), each with its own switch.
func _draw_bench(font: Font, s: Vector2) -> void:
	_centered(font, "Things being tried out. Click one to switch it off or on; it counts from the next match.", Vector2(s.x * 0.5, 238), 15, DIM)
	var list: Array = Experiments.LIST
	var w := minf(560.0, (s.x - 60.0) * 0.5)
	var rows := ceili(list.size() / 2.0)
	var h := minf(92.0, (s.y - 340.0) / rows - 8.0)
	for i in list.size():
		var e: Dictionary = list[i]
		var on := Experiments.on(e.id)
		var r := Rect2(s.x * 0.5 - w - 6.0 + (i % 2) * (w + 12.0), 256.0 + (i / 2) * (h + 8.0), w, h)
		_rects["exp:" + e.id] = r
		var hot: bool = _hover == "exp:" + e.id
		draw_rect(r, (Color(0.12, 0.16, 0.12) if on else Color(0.08, 0.09, 0.085)).lightened(0.04 if hot else 0.0))
		draw_rect(r, GOLD if on else Color(0.35, 0.38, 0.33), false, 1.5)
		var at := r.position + Vector2(14, 13)  # the switch itself
		draw_rect(Rect2(at, Vector2(36, 18)), Color(0.35, 0.5, 0.2) if on else Color(0.2, 0.21, 0.2))
		draw_rect(Rect2(at + Vector2(20 if on else 2, 2), Vector2(14, 14)), INK if on else DIM)
		draw_string(font, r.position + Vector2(62, 28), e.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 17, INK if on else DIM)
		draw_multiline_string(font, r.position + Vector2(62, 46), e.desc, HORIZONTAL_ALIGNMENT_LEFT, w - 74.0, 12, int((h - 34.0) / 16.0), Color(INK if on else DIM, 0.8))
	var y := 256.0 + rows * (h + 8.0) + 10.0
	var all := Rect2(s.x * 0.5 - 210, y, 200, 42)
	var back := Rect2(s.x * 0.5 + 10, y, 200, 42)
	_rects["all"] = all
	_rects["bench"] = back
	_draw_button(font, all, "All off" if list.all(func(e): return Experiments.on(e.id)) else "All on", "", false, _hover == "all")
	_draw_button(font, back, "Done", "E", true, _hover == "bench")


func _draw_race_card(font: Font, r: Rect2, race: Dictionary, picked: bool, hot: bool) -> void:
	draw_rect(r, Color(0.1, 0.13, 0.11) if not hot else Color(0.13, 0.17, 0.14))
	draw_rect(r, GOLD if picked else Color(0.4, 0.45, 0.38), false, 3.0 if picked else 1.5)
	# A little banner in the race's colours.
	var b := Rect2(r.position + Vector2(12, 10), Vector2(28, 40))
	draw_rect(b, race.crest[0])
	draw_colored_polygon(PackedVector2Array([b.position + Vector2(0, b.size.y), b.end, b.position + Vector2(b.size.x * 0.5, b.size.y - 9)]), Color(0.1, 0.13, 0.11))
	draw_rect(Rect2(b.position, Vector2(b.size.x, 4)), race.crest[1])
	draw_circle(b.position + Vector2(b.size.x * 0.5, 18), 6, race.crest[1])
	draw_string(font, r.position + Vector2(52, 30), race.name, HORIZONTAL_ALIGNMENT_LEFT, -1, 20, INK if picked else DIM)
	draw_string(font, r.position + Vector2(52, 50), race.tagline, HORIZONTAL_ALIGNMENT_LEFT, r.size.x - 58, 11, Color(GOLD, 0.8 if picked else 0.5))


## The roster marches across the field in a loop, in walk animation, bigger units further back.
func _draw_parade(race: Dictionary, field: Rect2) -> void:
	var roster: Array = race.roster
	var speed := 34.0
	# Each unit gets room by its drawn size; the column loops round once it's off the right.
	var widths := []
	var total := 0.0
	for id in roster:
		var tt: Dictionary = UnitTypes.TYPES[id]
		widths.append(float(tt.radius) * tt.get("sprite_scale", 1.0) * 5.0 + 46.0)
		total += widths[-1]
	var loop := maxf(total, field.size.x + 160.0)
	var offset := 0.0
	for i in roster.size():
		var id: String = roster[i]
		var t: Dictionary = UnitTypes.TYPES[id]
		offset += widths[i] * 0.5
		var x := fposmod(_clock * speed + (total - offset), loop) - 80.0
		offset += widths[i] * 0.5
		var big: float = t.radius
		var at := Vector2(x, field.position.y + field.size.y * (0.62 - 0.012 * (big - 9.0)))
		var phase := fposmod(_clock * speed / (t.get("walk_stride", 1.0) * 30.0), 1.0)
		draw_set_transform(at + Vector2(0, 4), 0.0, Vector2(1, 0.35))
		draw_circle(Vector2.ZERO, big * 1.7, Color(0, 0, 0, 0.35))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		var anim := "walk" if t.has("walk") else ""
		UnitTypes.draw_body(self, id, at, big * 2.3, Vector2.RIGHT, TEAM, 0.0, anim, phase)


func _draw_button(font: Font, r: Rect2, text: String, key: String, main: bool, hot: bool) -> void:
	var bg := Color(0.22, 0.3, 0.16) if main else Color(0.14, 0.16, 0.14)
	if hot:
		bg = bg.lightened(0.15)
	draw_rect(r, bg)
	draw_rect(r, GOLD if main else Color(0.45, 0.5, 0.42), false, 2.0)
	_centered(font, text, r.get_center() + Vector2(0, 6), 18, INK)
	draw_string(font, r.position + Vector2(6, 13), key, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1, 1, 1, 0.45))


func _centered(font: Font, text: String, at: Vector2, font_size: int, color: Color) -> void:
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size).x
	draw_string(font, Vector2(at.x - w * 0.5, at.y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)
