extends Control
## Bottom bar showing the current selection.
##  - Several units: one icon per unit, tinted green-to-red by remaining health.
##    Click an icon to select just that unit; Shift-click removes it from the selection.
##  - One unit: a large portrait plus its stats.
##  - A building: a portrait, its stats, and its construction progress or production queue
##    (click a queued unit to cancel it and get the minerals back).
##  - Several buildings: one icon per building with what it's making and its queue length.
##    Click one to select just it; Shift-click takes it out of the selection.

const Building = preload("res://building.gd")
const Unit = preload("res://unit.gd")
const UnitTypes = preload("res://unit_types.gd")
const Veterans = preload("res://veterans.gd")
const CommandCard = preload("res://command_card.gd")
const UiSkin = preload("res://ui_skin.gd")

const ICON := 40.0
const ICON_GAP := 4.0
const PAD := 12.0
const PORTRAIT := 104.0
const ORDER_NAMES := ["Idle", "Moving", "Attack-moving", "Attacking", "Protecting", "Gathering", "Returning minerals", "Constructing", "Casting", "Going to build", "Performing the Forbidden Rite", "Channelling Blink", "Going to take the crown"]

var game  # main.gd
var _icon_rects: Array = []   # [Rect2, unit] for click hit-testing
var _queue_rects: Array = []  # [Rect2, queue index]
var _building_rects: Array = []  # [Rect2, building]


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	queue_redraw()


func _me():
	return game.players[game.HUMAN]


static func health_color(frac: float) -> Color:
	return Color.from_hsv(clampf(frac, 0.0, 1.0) * 0.33, 0.85, 0.95)  # red -> yellow -> green


func _draw() -> void:
	_icon_rects.clear()
	_queue_rects.clear()
	_building_rects.clear()
	var r := Rect2(Vector2.ZERO, size)
	UiSkin.panel(self, r, _me().race, _me().color)

	var units: Array = game.selection.filter(func(u): return is_instance_valid(u) and not u.dead)
	if units.size() == 1:
		_draw_single_unit(units[0])
	elif units.size() > 1:
		_draw_unit_grid(units)
	elif game.selected_buildings.filter(func(b): return is_instance_valid(b) and not b.dead).size() > 1:
		_draw_building_grid(game.selected_buildings.filter(func(b): return is_instance_valid(b) and not b.dead))
	elif game.selected_building != null and is_instance_valid(game.selected_building) and not game.selected_building.dead:
		_draw_building(game.selected_building)
	else:
		_text(Vector2(PAD, size.y * 0.5 + 6), "Nothing selected", 15, Color(1, 1, 1, 0.35))


func _draw_unit_grid(units: Array) -> void:
	_text(Vector2(PAD, PAD + 12), "%d units selected" % units.size(), 14, Color(1, 1, 1, 0.75))
	var per_row := maxi(1, floori((size.x - PAD * 2 + ICON_GAP) / (ICON + ICON_GAP)))
	var top := PAD + 22.0
	for i in units.size():
		var u = units[i]
		var pos := Vector2(PAD + (i % per_row) * (ICON + ICON_GAP), top + floori(float(i) / per_row) * (ICON + ICON_GAP))
		if pos.y + ICON > size.y - 4:
			break
		var rect := Rect2(pos, Vector2(ICON, ICON))
		_icon_rects.append([rect, u])
		var hc := health_color(u.hp / u.max_hp)
		UiSkin.slot(self, rect, _me().race, _me().color)
		draw_rect(rect.grow(-3.0), Color(hc, 0.22))
		CommandCard.picture(self, "train_" + u.type_id, rect, u.color)
		_draw_health_bar(Rect2(rect.position + Vector2(3.0, ICON - 6.0), Vector2(ICON - 6.0, 4.0)), u.hp / u.max_hp)


func _draw_building_grid(list: Array) -> void:
	_text(Vector2(PAD, PAD + 12), "%d %s selected   (training is split between them)" % [list.size(), list[0].info().name], 14, Color(1, 1, 1, 0.75))
	var s := 68.0
	var per_row := maxi(1, floori((size.x - PAD * 2 + ICON_GAP) / (s + ICON_GAP)))
	for i in list.size():
		var b = list[i]
		var pos := Vector2(PAD + (i % per_row) * (s + ICON_GAP), PAD + 22.0 + floori(float(i) / per_row) * (s + ICON_GAP))
		if pos.y + s > size.y - 4:
			break
		var rect := Rect2(pos, Vector2(s, s))
		_building_rects.append([rect, b])
		var hc := health_color(b.hp / b.max_hp)
		UiSkin.slot(self, rect, _me().race, _me().color)
		draw_rect(rect.grow(-4.0), Color(hc, 0.2))
		# The building itself, then its queue: a block per item along the top (the front one
		# filling as it trains), and a progress bar along the bottom.
		Building.draw_portrait(self, b.sprite_name(), rect.grow(-4), b.color)
		if b.constructing:
			_draw_progress(Rect2(rect.position + Vector2(4, s - 9), Vector2(s - 8, 5)), b.build_progress, Color(0.95, 0.8, 0.3))
		elif not b.queue.is_empty():
			var front: String = b.queue[0]
			var frac: float = b.train_progress / UnitTypes.item(front).time
			var bw := (s - 8.0 - 2.0 * 4) / 5.0
			for k in mini(b.queue.size(), 5):
				var br := Rect2(rect.position + Vector2(4 + k * (bw + 2.0), 4), Vector2(bw, 9))
				draw_rect(br, Color(0, 0, 0, 0.75))
				if k == 0:
					draw_rect(Rect2(br.position, Vector2(bw * clampf(frac, 0.0, 1.0), 9)), Color(0.6, 0.85, 1.0))
				else:
					draw_rect(br.grow(-1), Color(0.85, 0.9, 1.0, 0.85))
				draw_rect(br, Color(1, 1, 1, 0.5), false, 1.0)
			_draw_progress(Rect2(rect.position + Vector2(4, s - 9), Vector2(s - 8, 5)), frac, Color(0.6, 0.85, 1.0))


func _draw_single_unit(u) -> void:
	var p := Rect2(Vector2(PAD, PAD), Vector2(PORTRAIT, PORTRAIT))
	_draw_portrait_frame(p, u.color)
	var fit: float = UnitTypes.get_type(u.type_id).get("portrait_scale", 1.0)  # wide ones (wings) shrink to fit
	UnitTypes.draw_body(self, u.type_id, p.get_center() + Vector2(0.0, PORTRAIT * 0.3 * fit * float(UnitTypes.get_type(u.type_id).get("portrait_drop", 0.0))), PORTRAIT * 0.3 * fit, UiSkin.LOOK, u.color, 0.0, "", 0.0, u.variant)
	_draw_health_bar(Rect2(p.position + Vector2(0, PORTRAIT + 4), Vector2(PORTRAIT, 8)), u.hp / u.max_hp)

	var x := p.end.x + 18
	_text(Vector2(x, PAD + 16), UnitTypes.get_type(u.type_id).name if u.epithet == "" else u.epithet, 18, Color.WHITE if u.rank < 2 else Veterans.GOLD)
	_text(Vector2(x, PAD + 36), game.players[u.player_id].name + ("" if u.rank == 0 else "     %s %s: +%d%% damage and health" % [Veterans.RANKS[u.rank - 1][1], UnitTypes.get_type(u.type_id).name, roundi(Veterans.RANKS[u.rank - 1][2] * 100.0)]), 13, u.color)
	var order_text: String = ORDER_NAMES[u.order]
	if u.carrying > 0:
		order_text += "  (carrying %d)" % u.carrying
	var stats := [
		["Health", "%d / %d" % [ceili(u.hp), u.max_hp]],
		["Damage", ("%d  (armor %d)" % [u.damage, u.armor]) + ("  +%d%% vs unarmored" % roundi(u.unarmored_bonus * 100.0) if u.unarmored_bonus > 0.0 else "")],
		["Cooldown", "%.2f s  (%.1f dps)" % [u.attack_cooldown, u.damage / u.attack_cooldown]],
		["Range", "melee" if u.attack_range < 60.0 else "%d" % u.attack_range],
	]
	if u.heal_rate > 0.0:  # clerics heal instead of attacking
		stats = [
			["Health", "%d / %d" % [ceili(u.hp), u.max_hp]],
			["Healing", ("%.1f hp/s  (armor %d)" % [u.heal_rate, u.armor]) if u.heal_targets <= 1 else ("%.2f hp/s on 2 allies  (armor %d)" % [u.heal_rate * u.heal_factor, u.armor])],
			["Range", "%d" % u.heal_range],
			["", ""],
		]
	stats += [
		["Speed", "%d" % u.speed],
		["Kills", "%d" % u.kills],
		["Order", order_text],
	]
	var info := UnitTypes.get_type(u.type_id)
	if info.has("burn_dps"):
		stats.append(["Burns", "%d dps for %d s" % [info.burn_dps, info.burn_time]])
	if u.flying:
		stats.append(["Flying", "only ranged attacks hit it"])
	if u._burn_time > 0.0:
		stats.append(["On fire", "%.1f s" % u._burn_time])
	if u.ability != "":
		var ab: Dictionary = UnitTypes.ABILITIES[u.ability]
		stats.append([ab.name, "ready  (%s)" % ab.key if u.ability_cd <= 0.0 else "%d s" % ceili(u.ability_cd)])
	if u._tdef.get("blinks", false) and game.players[u.player_id].upgrades.has("blink"):
		stats.append(["Blink", "ready  (D)" if u.blink_cd <= 0.0 else "%d s" % ceili(u.blink_cd)])
	var col_w := 200.0
	for i in stats.size():
		var cx := x + floori(float(i) / 4) * col_w
		var cy := PAD + 60 + (i % 4) * 18
		_text(Vector2(cx, cy), stats[i][0], 13, Color(1, 1, 1, 0.5))
		var lw := ThemeDB.fallback_font.get_string_size(stats[i][0], HORIZONTAL_ALIGNMENT_LEFT, -1, 13).x
		_text(Vector2(cx + maxf(70.0, lw + 10.0), cy), stats[i][1], 13, Color.WHITE)  # long labels push their value along


func _draw_building(b) -> void:
	var p := Rect2(Vector2(PAD, PAD), Vector2(PORTRAIT, PORTRAIT))
	_draw_portrait_frame(p, b.color)
	Building.draw_portrait(self, b.sprite_name(), p.grow(-7.0), b.color)
	_draw_health_bar(Rect2(p.position + Vector2(0, PORTRAIT + 4), Vector2(PORTRAIT, 8)), b.hp / b.max_hp)

	var x := p.end.x + 18
	var info: Dictionary = b.info()
	_text(Vector2(x, PAD + 16), info.name, 18, Color.WHITE)
	_text(Vector2(x, PAD + 36), game.players[b.player_id].name, 13, b.color)
	_text(Vector2(x, PAD + 60), "Health", 13, Color(1, 1, 1, 0.5))
	_text(Vector2(x + 70, PAD + 60), "%d / %d  (armor %d)" % [ceili(b.hp), b.max_hp, b.armor], 13, Color.WHITE)

	if info.has("damage"):
		_text(Vector2(x + 260, PAD + 60), "Damage", 13, Color(1, 1, 1, 0.5))
		_text(Vector2(x + 330, PAD + 60), "%d every %.1f s   range %d   kills %d" % [info.damage, info.cooldown, info.range, b.kills], 13, Color.WHITE)

	if b.constructing:
		var bc: Color = b.WITHER_COLOR if b.withering else Color(0.95, 0.8, 0.3)
		_text(Vector2(x, PAD + 82), "%s  %d%%" % ["Growing" if b.grown else "Under construction", floori(b.build_progress * 100.0)], 13, bc)
		_draw_progress(Rect2(x, PAD + 90, 220, 8), b.build_progress, bc)
		if info.has("becomes"):
			_text(Vector2(x + 240, PAD + 98), "Rally: " + ("set (right-click to move)" if b.has_rally else "none (right-click to set)"), 12, Color(1, 1, 1, 0.5))
		if b.withering:
			_text(Vector2(x, PAD + 116), "Paused: off the Bloom (it grows again once the Bloom is back)", 12, Color(1, 0.5, 0.4))
		elif not b.grown and not b._builder_working():
			_text(Vector2(x, PAD + 116), "Paused: no worker (right-click it with a worker)", 12, Color(1, 0.5, 0.4))
		return

	if b.queue.is_empty():
		# The description wraps to the panel's width; the notes go under it.
		var font := ThemeDB.fallback_font
		var wrap := maxf(size.x - x - PAD, 120.0)
		draw_multiline_string(font, Vector2(x, PAD + 82), info.desc, HORIZONTAL_ALIGNMENT_LEFT, wrap, 12, -1, Color(1, 1, 1, 0.7))
		var y: float = PAD + 82 + font.get_multiline_string_size(info.desc, HORIZONTAL_ALIGNMENT_LEFT, wrap, 12).y + 2
		var notes := []
		if info.has("researches"):
			var done: Array = info.researches.filter(func(id): return game.players[b.player_id].upgrades.has(id)).map(func(id): return UnitTypes.UPGRADES[id].name)
			notes.append("Researched: " + (", ".join(done) if not done.is_empty() else "nothing yet"))
		if b._vigil != null:
			notes.append("Your Paragon wears the crown" if b._vigil.bearer != null and is_instance_valid(b._vigil.bearer) else "Fires lit: %d of %d%s" % [floori(b._vigil.lit), b._vigil.FIRES, "     Right-click it with a Swordsman, Archer, Mage or Cleric" if b._vigil.charged() else ""])
		if info.trains.size() > 0:
			notes.append("Rally: " + ("set (right-click to move)" if b.has_rally else "none (right-click to set)"))
		_text(Vector2(x, y), "     ".join(notes), 12, Color(1, 1, 1, 0.5))
		return
	# Production queue: the front item with its progress bar, then the waiting ones.
	var qx := x
	var qy := PAD + 70.0
	for i in b.queue.size():
		var s := 44.0 if i == 0 else 32.0
		var rect := Rect2(Vector2(qx, qy + (0.0 if i == 0 else 12.0)), Vector2(s, s))
		_queue_rects.append([rect, i])
		UiSkin.slot(self, rect, _me().race, _me().color)
		CommandCard.picture(self, ("research_" if UnitTypes.is_upgrade(b.queue[i]) else "train_") + b.queue[i], rect, b.color)
		qx += s + 6.0
	var t: float = UnitTypes.item(b.queue[0]).time
	_draw_progress(Rect2(x, qy + 50, 44, 6), b.train_progress / t, Color(0.6, 0.85, 1.0))
	_text(Vector2(qx + 8.0, qy + 20.0), "%s  %ds" % [UnitTypes.item(b.queue[0]).name, ceili(t - b.train_progress)], 13, Color(1, 1, 1, 0.75))
	_text(Vector2(qx + 8.0, qy + 38.0), "click to cancel", 11, Color(1, 1, 1, 0.4))


func _draw_portrait_frame(r: Rect2, team: Color) -> void:
	UiSkin.slot(self, r, _me().race, _me().color)
	for i in 4:  # a soft light behind it, in its owner's colour
		draw_circle(r.get_center(), r.size.x * 0.42 * (1.0 - 0.22 * i), Color(team, 0.05))


func _draw_health_bar(r: Rect2, frac: float) -> void:
	draw_rect(r, Color(0, 0, 0, 0.7))
	draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(frac, 0.0, 1.0), r.size.y)), health_color(frac))


func _draw_progress(r: Rect2, frac: float, col: Color) -> void:
	draw_rect(r, Color(0, 0, 0, 0.7))
	draw_rect(Rect2(r.position, Vector2(r.size.x * clampf(frac, 0.0, 1.0), r.size.y)), col)


func _text(pos: Vector2, s: String, font_size: int, color: Color) -> void:
	draw_string(ThemeDB.fallback_font, pos, s, HORIZONTAL_ALIGNMENT_LEFT, -1, font_size, color)


func _gui_input(event: InputEvent) -> void:
	if not (event is InputEventMouseButton):
		return
	accept_event()
	if event.button_index != MOUSE_BUTTON_LEFT:
		return
	if game._dragging and not event.pressed:
		game.finish_drag(event.shift_pressed)  # box selection released over the bar
		return
	if not event.pressed:
		return
	for entry in _queue_rects:
		if entry[0].has_point(event.position):
			game.cancel_training(game.selected_building, entry[1])
			return
	for entry in _building_rects:
		if entry[0].has_point(event.position) and is_instance_valid(entry[1]):
			if event.shift_pressed:
				game._set_building_selection(game.selected_buildings.filter(func(b): return b != entry[1] and is_instance_valid(b)))
			else:
				game._set_selection([], entry[1])
			return
	for entry in _icon_rects:
		if entry[0].has_point(event.position) and is_instance_valid(entry[1]):
			if event.shift_pressed:
				var rest: Array = game.selection.filter(func(u): return u != entry[1])
				entry[1].selected = false
				game._set_selection(rest)
			else:
				game._set_selection([entry[1]])
			return
