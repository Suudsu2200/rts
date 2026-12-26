extends Control
## Command card (bottom right): a 4x3 grid of icon buttons with hotkeys. Its contents depend
## on the selection (main.gd's card_buttons()): unit commands, a worker's build menu, or a
## building's production. Hovering shows the command's name and cost.

const UnitTypes = preload("res://unit_types.gd")
const UiSkin = preload("res://ui_skin.gd")

const BTN := 40.0
const GAP := 5.0
const PAD := 8.0
const COLS := 4
const ROWS := 3

const GREEN := Color(0.45, 1.0, 0.45)
const RED := Color(1.0, 0.35, 0.3)
const BLUE := Color(0.45, 0.7, 1.0)
const WHITE := Color(0.92, 0.95, 0.9)
const MINERAL := Color(0.45, 0.85, 1.0)

var game  # main.gd
var _hover := -1
var _buttons: Array = []


static func card_size() -> Vector2:
	return Vector2(PAD * 2 + COLS * BTN + (COLS - 1) * GAP, PAD * 2 + ROWS * BTN + (ROWS - 1) * GAP)


func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_STOP


func _process(_delta: float) -> void:
	_buttons = game.card_buttons()
	queue_redraw()


func _button_rect(i: int) -> Rect2:
	return Rect2(Vector2(PAD + (i % COLS) * (BTN + GAP), PAD + floori(float(i) / COLS) * (BTN + GAP)), Vector2(BTN, BTN))


func _draw() -> void:
	var me = game.players[game.HUMAN]
	UiSkin.panel(self, Rect2(Vector2.ZERO, size), me.race, me.color)
	var font := ThemeDB.fallback_font
	for i in _buttons.size():
		var b = _buttons[i]
		if b == null:
			continue
		var r := _button_rect(i)
		var on: bool = b.enabled
		var active: bool = b.mode != "" and game.target_mode == b.mode
		UiSkin.slot(self, r, me.race, me.color)
		if i == _hover and on:
			draw_rect(r.grow(-3.0), Color(1, 1, 1, 0.12))
		picture(self, b.id, r, me.color)
		if not on:
			draw_rect(r, Color(0.03, 0.03, 0.03, 0.62))
		if active:
			draw_rect(r.grow(1.0), Color(1, 0.85, 0.3), false, 2.5)
		if b.get("cool", 0.0) > 0.0:
			# Recharging: a shade over the button that drains away as the cooldown runs out.
			var h: float = r.size.y * clampf(b.cool, 0.0, 1.0)
			draw_rect(Rect2(r.position + Vector2(0, r.size.y - h), Vector2(r.size.x, h)), Color(0, 0, 0, 0.55))
		draw_string_outline(font, r.position + Vector2(3, 11), b.key, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, 3, Color(0, 0, 0, 0.8 if on else 0.3))
		draw_string(font, r.position + Vector2(3, 11), b.key, HORIZONTAL_ALIGNMENT_LEFT, -1, 10, Color(1, 1, 1, 0.7 if on else 0.25))
	if _hover >= 0 and _hover < _buttons.size() and _buttons[_hover] != null:
		_draw_tooltip(_buttons[_hover])


const TIP_W := 300.0
const TIP_PAD := 9.0

## The hover box for a button, above the card and kept on screen: title and hotkey; cost, build
## time and supply; what's missing to build it; the unit's numbers; and the full description,
## word-wrapped in a smaller font.
func _draw_tooltip(b: Dictionary) -> void:
	var font := ThemeDB.fallback_font
	var w := TIP_W - TIP_PAD * 2
	var title: String = b.get("title", b.name)
	var desc: String = b.get("desc", "")
	if not b.has("title") and title.contains(": "):  # "Starfall: what it does"
		desc = title.substr(title.find(": ") + 2)
		title = title.substr(0, title.find(": "))
	var cost: int = b.get("tooltip_cost", b.cost)
	var facts := []
	if cost > 0:
		facts.append("%d minerals" % cost)
	if b.get("time", 0.0) > 0.0:
		facts.append("%d s" % roundi(b.time))
	if b.get("supply", 0) > 0:
		facts.append("%d supply" % (b.supply * b.get("batch", 1)))
	# Lines to draw: [text, size, colour, gap before]
	var lines := [[title, 15, WHITE, 0.0]]
	if not facts.is_empty():
		lines.append(["   ".join(facts), 12, MINERAL, 3.0])
	if b.has("need"):
		lines.append(["Requires %s" % game.a_an(b.need), 12, RED, 3.0])
	if b.get("stats", "") != "":
		lines.append([b.stats, 11, Color(0.8, 0.85, 0.75), 5.0])
	if desc != "":
		lines.append([desc, 12, Color(0.88, 0.9, 0.85), 5.0])
	var h := TIP_PAD * 2
	var heights := []
	for l in lines:
		var lh: float = font.get_multiline_string_size(l[0], HORIZONTAL_ALIGNMENT_LEFT, w, l[1]).y
		heights.append(lh)
		h += lh + l[3]
	var view := get_viewport_rect().size
	var screen_pos := get_global_rect().position
	# Right-aligned with the card, just above it, clamped inside the window.
	var box := Rect2(Vector2(size.x - TIP_W, -h - 6.0), Vector2(TIP_W, h))
	box.position.x = maxf(box.position.x, -screen_pos.x + 4.0)
	box.position.y = maxf(box.position.y, -screen_pos.y + 4.0)
	box.size.x = minf(box.size.x, view.x - 8.0)
	var me = game.players[game.HUMAN]
	draw_rect(box, Color(0.04, 0.045, 0.045, 0.7))
	UiSkin.slot(self, box, me.race, me.color)
	if b.key != "":
		var kw := font.get_string_size("[%s]" % b.key, HORIZONTAL_ALIGNMENT_LEFT, -1, 12).x
		draw_string(font, box.position + Vector2(box.size.x - TIP_PAD - kw, TIP_PAD + 12), "[%s]" % b.key, HORIZONTAL_ALIGNMENT_LEFT, -1, 12, Color(1, 0.85, 0.4))
	var y := box.position.y + TIP_PAD
	for i in lines.size():
		var l = lines[i]
		y += l[3]
		draw_multiline_string(font, Vector2(box.position.x + TIP_PAD, y + l[1]), l[0], HORIZONTAL_ALIGNMENT_LEFT, w, l[1], -1, l[2])
		y += heights[i]


## The picture for a button's id, filling r: the unit or the building itself, or its rendered icon.
static func picture(c: CanvasItem, id: String, r: Rect2, team: Color) -> void:
	if id.begins_with("train_"):
		var kind := id.trim_prefix("train_")
		var fit: float = UnitTypes.get_type(kind).get("portrait_scale", 1.0)
		var scale: float = UnitTypes.get_type(kind).get("sprite_scale", 1.0)
		UnitTypes.draw_body(c, kind, r.get_center() + Vector2(0.0, r.size.y * 0.03), r.size.x * 0.24 * lerpf(fit, 1.0, 0.25) / lerpf(scale, 1.0, 0.3), UiSkin.LOOK, team)
	elif id.begins_with("build_"):
		load("res://building.gd").draw_portrait(c, id.trim_prefix("build_"), r.grow(r.size.x * 0.02), team)
	elif not UiSkin.icon(c, id, r.grow(-r.size.x * 0.07)):
		draw_icon(c, id, r.get_center() + Vector2(1, 3), r.size.x * 0.26)


## Drawn icons: the targeting cursor on the map, and anything with no picture yet.
static func draw_icon(c: CanvasItem, id: String, at: Vector2, s: float, alpha := 1.0, width := 3.0) -> void:
	if id.begins_with("train_"):
		UnitTypes.draw_body(c, id.trim_prefix("train_"), at, s * 0.8, Vector2.RIGHT, Color(WHITE, alpha))
		return
	if id.begins_with("research_"):
		_draw_research_icon(c, id.trim_prefix("research_"), at, s, alpha)
		return
	if id.begins_with("build_") or id.begins_with("place:"):
		_draw_building_icon(c, id.get_slice("_", 1) if id.begins_with("build_") else id.get_slice(":", 1), at, s, alpha)
		return
	match id:
		"move":  # arrow
			var col := Color(GREEN, alpha)
			c.draw_line(at + Vector2(-s, s), at + Vector2(s * 0.7, -s * 0.7), col, width)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(s, -s), at + Vector2(s * 0.05, -s * 0.85), at + Vector2(s * 0.85, -s * 0.05)]), col)
		"attack":  # crosshair
			var col := Color(RED, alpha)
			c.draw_arc(at, s * 0.65, 0.0, TAU, 24, col, width)
			for d in [Vector2.UP, Vector2.DOWN, Vector2.LEFT, Vector2.RIGHT]:
				c.draw_line(at + d * s * 0.3, at + d * s * 1.05, col, width)
		"stop":  # octagon
			var pts := PackedVector2Array()
			for k in 8:
				pts.append(at + Vector2.RIGHT.rotated(PI / 8.0 + k * TAU / 8.0) * s)
			c.draw_colored_polygon(pts, Color(RED, alpha * 0.85))
			c.draw_rect(Rect2(at - Vector2(s * 0.5, s * 0.14), Vector2(s, s * 0.28)), Color(WHITE, alpha))
		"protect":  # shield
			var col := Color(BLUE, alpha)
			var shield := PackedVector2Array([
				at + Vector2(0, -s), at + Vector2(s * 0.85, -s * 0.65), at + Vector2(s * 0.75, s * 0.2),
				at + Vector2(0, s), at + Vector2(-s * 0.75, s * 0.2), at + Vector2(-s * 0.85, -s * 0.65),
			])
			c.draw_colored_polygon(shield, Color(col, alpha * 0.35))
			var outline := shield.duplicate()
			outline.append(shield[0])
			c.draw_polyline(outline, col, width)
		"gather":  # mineral crystal
			var col := Color(MINERAL, alpha)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s), at + Vector2(s * 0.6, 0), at + Vector2(0, s * 0.8), at + Vector2(-s * 0.6, 0)]), col)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s), at + Vector2(s * 0.6, 0), at + Vector2(0, s * 0.8)]), Color(col.lightened(0.4), alpha))
		"return":  # crystal with an arrow home
			var col := Color(MINERAL, alpha)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.3, -s * 0.9), at + Vector2(s * 0.2, -s * 0.2), at + Vector2(-s * 0.3, s * 0.4), at + Vector2(-s * 0.8, -s * 0.2)]), col)
			c.draw_line(at + Vector2(-s * 0.2, s * 0.8), at + Vector2(s * 0.9, s * 0.8), Color(WHITE, alpha), width)
			c.draw_line(at + Vector2(s * 0.9, s * 0.8), at + Vector2(s * 0.5, s * 0.45), Color(WHITE, alpha), width)
		"build":  # hammer
			var col := Color(WHITE, alpha)
			c.draw_line(at + Vector2(-s * 0.7, s * 0.9), at + Vector2(s * 0.3, -s * 0.2), Color(0.75, 0.55, 0.3, alpha), width * 1.2)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.1, -s * 0.6), at + Vector2(s * 0.5, -s * 1.0), at + Vector2(s * 1.0, -s * 0.4), at + Vector2(s * 0.5, -s * 0.1)]), col)
		"advanced":  # hammer with a gold star: the advanced structures
			var col := Color(WHITE, alpha)
			c.draw_line(at + Vector2(-s * 0.7, s * 0.9), at + Vector2(s * 0.3, -s * 0.2), Color(0.75, 0.55, 0.3, alpha), width * 1.2)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.1, -s * 0.6), at + Vector2(s * 0.5, -s * 1.0), at + Vector2(s * 1.0, -s * 0.4), at + Vector2(s * 0.5, -s * 0.1)]), col)
			var star := PackedVector2Array()
			var sc := at + Vector2(-s * 0.55, -s * 0.5)
			for i in 10:
				var r := s * (0.5 if i % 2 == 0 else 0.22)
				var ang := -PI / 2 + i * PI / 5
				star.append(sc + Vector2(cos(ang), sin(ang)) * r)
			c.draw_colored_polygon(star, Color(1.0, 0.82, 0.3, alpha))
		"back", "cancel":  # X
			var col := Color(RED, alpha)
			c.draw_line(at + Vector2(-s, -s) * 0.7, at + Vector2(s, s) * 0.7, col, width)
			c.draw_line(at + Vector2(s, -s) * 0.7, at + Vector2(-s, s) * 0.7, col, width)
		"army":  # three units
			for off in [Vector2(-s * 0.55, s * 0.3), Vector2(s * 0.55, s * 0.3), Vector2(0, -s * 0.45)]:
				c.draw_circle(at + off, s * 0.38, Color(GREEN, alpha))
				c.draw_arc(at + off, s * 0.38, 0.0, TAU, 16, Color(0, 0, 0, alpha * 0.6), 1.5)
		"base":  # house
			var col := Color(WHITE, alpha)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s), at + Vector2(s, -s * 0.1), at + Vector2(-s, -s * 0.1)]), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.7, -s * 0.1), Vector2(s * 1.4, s * 1.0)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.2, s * 0.35), Vector2(s * 0.4, s * 0.55)), Color(0.1, 0.12, 0.11, alpha))
		"fullscreen":  # four corners
			var col := Color(WHITE, alpha)
			for sx in [-1.0, 1.0]:
				for sy in [-1.0, 1.0]:
					var corner := at + Vector2(sx, sy) * s
					c.draw_line(corner, corner - Vector2(sx * s * 0.6, 0), col, width)
					c.draw_line(corner, corner - Vector2(0, sy * s * 0.6), col, width)
		"blink":  # a faded ring where the Mage was, an arc of sparks, a bright ring where it lands
			var col := Color(0.62, 0.52, 1.0, alpha)
			var a := at + Vector2(-s * 0.5, s * 0.45)
			var d := at + Vector2(s * 0.5, -s * 0.35)
			c.draw_set_transform(a, 0.0, Vector2(1.0, 0.55))
			c.draw_arc(Vector2.ZERO, s * 0.42, 0.0, TAU, 20, Color(col, alpha * 0.4), width * 0.7)
			c.draw_set_transform(d, 0.0, Vector2(1.0, 0.55))
			c.draw_circle(Vector2.ZERO, s * 0.42, Color(col, alpha * 0.3))
			c.draw_arc(Vector2.ZERO, s * 0.42, 0.0, TAU, 20, col, width)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			for k in 5:
				var f := (k + 0.5) / 5.0
				var p := a.lerp(d, f) + Vector2(0, -sin(f * PI) * s * 0.55)
				c.draw_circle(p, s * (0.05 + 0.05 * f), Color(0.85, 0.8, 1.0, alpha))
			c.draw_circle(d + Vector2(0, -s * 0.2), s * 0.14, Color(1, 1, 1, alpha))
		"rite":  # three violet points round a ring, beams to a horned eye in the middle
			_draw_rite_icon(c, at, s, alpha)
		"starfall":  # a violet star with stars streaking down behind it
			var col := Color(0.72, 0.55, 1.0, alpha)
			for k in 3:
				var o := Vector2(-s * 0.15 + k * s * 0.45, -s * 0.15 - k * s * 0.1)
				c.draw_line(at + o + Vector2(-s * 0.7, -s * 0.9), at + o, Color(col, alpha * 0.45), width * 0.6)
			var star := PackedVector2Array()
			for k in 10:
				star.append(at + Vector2(s * 0.15, s * 0.2) + Vector2.from_angle(-PI / 2.0 + k * PI / 5.0) * s * (0.75 if k % 2 == 0 else 0.32))
			c.draw_colored_polygon(star, col)
			c.draw_circle(at + Vector2(s * 0.15, s * 0.2), s * 0.15, Color(1, 1, 1, alpha))
		"screech":  # a cone of sound arcs fanning out from a beak
			var col := Color(1.0, 0.85, 0.45, alpha)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.9, 0), at + Vector2(-s * 0.35, -s * 0.22), at + Vector2(-s * 0.35, s * 0.22)]), Color(0.9, 0.6, 0.1, alpha))
			for k in 3:
				c.draw_arc(at + Vector2(-s * 0.4, 0), s * (0.45 + 0.35 * k), -0.6, 0.6, 8, col, 2.0)
		"immolate":  # a flame rushing forward, a burst star ahead of it
			for k in 3:
				var f := 1.0 - k * 0.28
				c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.9 * f, -s * 0.55 * f), at + Vector2(s * 0.35, 0), at + Vector2(-s * 0.9 * f, s * 0.55 * f), at + Vector2(-s * 0.45 * f, 0)]),
						[Color(0.85, 0.15, 0.02, alpha), Color(1.0, 0.5, 0.05, alpha), Color(1.0, 0.9, 0.5, alpha)][k])
			for k in 6:
				var d := Vector2.from_angle(k * TAU / 6.0)
				c.draw_line(at + Vector2(s * 0.55, 0) + d * s * 0.12, at + Vector2(s * 0.55, 0) + d * s * 0.42, Color(1.0, 0.8, 0.3, alpha), 2.0)
		"offering":  # a curved knife over a drop of blood
			c.draw_circle(at + Vector2(0, s * 0.45), s * 0.35, Color(0.9, 0.05, 0.05, alpha))
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, s * 0.0), at + Vector2(-s * 0.32, s * 0.35), at + Vector2(s * 0.32, s * 0.35)]), Color(0.9, 0.05, 0.05, alpha))
			c.draw_line(at + Vector2(-s * 0.8, -s * 0.9), at + Vector2(s * 0.5, -s * 0.15), Color(0.85, 0.85, 0.9, alpha), 3.0)
			c.draw_line(at + Vector2(-s * 0.9, -s * 1.0), at + Vector2(-s * 0.55, -s * 0.65), Color(0.4, 0.25, 0.15, alpha), 4.0)
		"entangle":  # roots curling up out of a green ring
			var g := Color(0.35, 1.0, 0.55, alpha)
			c.draw_arc(at + Vector2(0, s * 0.55), s * 0.85, PI * 0.05, PI * 0.95, 16, Color(g, alpha * 0.7), 2.0)
			c.draw_arc(at + Vector2(0, s * 0.55), s * 0.85, PI * 1.05, PI * 1.95, 16, Color(g, alpha * 0.7), 2.0)
			for k in 3:
				var x := (k - 1) * s * 0.55
				var pts := PackedVector2Array([at + Vector2(x, s * 0.6), at + Vector2(x + s * 0.25, 0.0), at + Vector2(x - s * 0.1, -s * 0.5), at + Vector2(x + s * 0.15, -s * 0.85)])
				c.draw_polyline(pts, Color(0.62, 0.45, 0.25, alpha), width)
				c.draw_circle(pts[3], s * 0.12, g)
		"anchor":  # two iron stakes hammered into the ground, a burning ember between
			var iron := Color(0.62, 0.58, 0.55, alpha)
			c.draw_line(at + Vector2(-s, s * 0.45), at + Vector2(s, s * 0.45), Color(0.6, 0.35, 0.15, alpha), 2.0)
			for k in [-1.0, 1.0]:
				c.draw_line(at + Vector2(k * s * 0.45, -s * 0.8), at + Vector2(k * s * 0.6, s * 0.75), iron, width * 1.4)
				c.draw_rect(Rect2(at + Vector2(k * s * 0.45 - s * 0.2, -s * 0.95), Vector2(s * 0.4, s * 0.2)), iron)
			c.draw_circle(at + Vector2(0, -s * 0.05), s * 0.22, Color(1.0, 0.45, 0.1, alpha))
			c.draw_circle(at + Vector2(0, -s * 0.05), s * 0.1, Color(1.0, 0.9, 0.5, alpha))
		"root":  # a trunk sinking roots into the ground
			var bark := Color(0.62, 0.45, 0.25, alpha)
			c.draw_rect(Rect2(at + Vector2(-s * 0.25, -s * 1.0), Vector2(s * 0.5, s * 1.2)), bark)
			c.draw_line(at + Vector2(-s, s * 0.2), at + Vector2(s, s * 0.2), Color(0.4, 0.8, 0.35, alpha), 2.0)
			for k in [-1.0, -0.4, 0.4, 1.0]:
				c.draw_polyline(PackedVector2Array([at + Vector2(k * s * 0.2, s * 0.15), at + Vector2(k * s * 0.6, s * 0.55), at + Vector2(k * s * 0.85, s * 0.95)]), bark, width * 0.8)
			c.draw_circle(at + Vector2(0, -s * 0.2), s * 0.12, Color(0.35, 1.0, 0.55, alpha))
		"help":  # question mark in a circle
			var col := Color(WHITE, alpha)
			c.draw_arc(at, s, 0.0, TAU, 24, col, width * 0.7)
			var font := ThemeDB.fallback_font
			var w := font.get_string_size("?", HORIZONTAL_ALIGNMENT_LEFT, -1, int(s * 1.5)).x
			c.draw_string(font, at + Vector2(-w * 0.5, s * 0.5), "?", HORIZONTAL_ALIGNMENT_LEFT, -1, int(s * 1.5), col)


static func _draw_rite_icon(c: CanvasItem, at: Vector2, s: float, alpha: float) -> void:
	var col := Color(0.8, 0.35, 1.0, alpha)
	c.draw_arc(at, s * 0.95, 0.0, TAU, 28, Color(col, alpha * 0.7), 1.5)
	for i in 3:
		var p := at + Vector2.from_angle(-PI / 2.0 + i * TAU / 3.0) * s * 0.95
		c.draw_line(p, at, Color(col, alpha * 0.6), 2.0)
		c.draw_circle(p, s * 0.17, Color(1.0, 0.85, 1.0, alpha))
	c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.45, -s * 0.15), at + Vector2(-s * 0.2, -s * 0.05), at + Vector2(-s * 0.3, -s * 0.5)]), col)  # horns
	c.draw_colored_polygon(PackedVector2Array([at + Vector2(s * 0.45, -s * 0.15), at + Vector2(s * 0.2, -s * 0.05), at + Vector2(s * 0.3, -s * 0.5)]), col)
	c.draw_circle(at, s * 0.28, Color(0.25, 0.0, 0.3, alpha))
	c.draw_circle(at, s * 0.12, Color(1.0, 0.75, 1.0, alpha))


static func _draw_research_icon(c: CanvasItem, kind: String, at: Vector2, s: float, alpha: float) -> void:
	match kind:
		"tower_shield":  # a tall shield with a gold cross
			var r := Rect2(at - Vector2(s * 0.6, s), Vector2(s * 1.2, s * 2.0))
			c.draw_rect(r, Color(0.75, 0.78, 0.82, alpha))
			c.draw_rect(r.grow(-s * 0.15), Color(0.45, 0.7, 1.0, alpha))
			c.draw_rect(Rect2(at + Vector2(-s * 0.08, -s * 0.7), Vector2(s * 0.16, s * 1.3)), Color(1.0, 0.8, 0.35, alpha))
			c.draw_rect(Rect2(at + Vector2(-s * 0.45, -s * 0.35), Vector2(s * 0.9, s * 0.16)), Color(1.0, 0.8, 0.35, alpha))
		"blessed_silver":  # a silver halo over two plus signs
			c.draw_arc(at + Vector2(0, -s * 0.45), s * 0.55, 0.0, TAU, 24, Color(0.85, 0.9, 1.0, alpha), 2.5)
			for dx in [-0.45, 0.45]:
				var p := at + Vector2(s * dx, s * 0.45)
				c.draw_rect(Rect2(p - Vector2(s * 0.1, s * 0.35), Vector2(s * 0.2, s * 0.7)), Color(1.0, 0.9, 0.5, alpha))
				c.draw_rect(Rect2(p - Vector2(s * 0.35, s * 0.1), Vector2(s * 0.7, s * 0.2)), Color(1.0, 0.9, 0.5, alpha))
		"forbidden_rite":
			_draw_rite_icon(c, at, s, alpha)
		"draconic_aspect":  # a red dragon's wing, its ribs fanning out from the shoulder
			var root := at + Vector2(-s * 0.85, s * 0.7)
			var tips := [at + Vector2(-s * 0.3, -s * 1.0), at + Vector2(s * 0.45, -s * 0.75), at + Vector2(s * 0.95, -s * 0.1), at + Vector2(s * 0.9, s * 0.6)]
			var web := PackedVector2Array([root])
			for k in tips.size():
				web.append(tips[k])
				if k < tips.size() - 1:
					web.append((tips[k] as Vector2).lerp(tips[k + 1], 0.5).lerp(root, 0.28))  # scalloped edge
			c.draw_colored_polygon(web, Color(0.85, 0.25, 0.1, alpha))
			for tip in tips:
				c.draw_line(root, tip, Color(1.0, 0.75, 0.35, alpha), 2.0)
			c.draw_circle(root, s * 0.18, Color(1.0, 0.75, 0.35, alpha))
		"bloodmoon":  # a blood-red moon over a wolf's eye
			c.draw_circle(at + Vector2(0, -s * 0.25), s * 0.75, Color(0.75, 0.08, 0.1, alpha))
			c.draw_circle(at + Vector2(s * 0.3, -s * 0.45), s * 0.6, Color(0.1, 0.12, 0.11, alpha))
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.8, s * 0.7), at + Vector2(0, s * 0.35), at + Vector2(s * 0.8, s * 0.7), at + Vector2(0, s * 1.0)]), Color(1.0, 0.85, 0.3, alpha))
			c.draw_circle(at + Vector2(0, s * 0.68), s * 0.14, Color(0.6, 0.0, 0.0, alpha))
		"briarthorn":  # a thorned spear with a red rose
			c.draw_line(at + Vector2(-s, s), at + Vector2(s * 0.8, -s * 0.8), Color(0.62, 0.45, 0.25, alpha), 2.5)
			for k in 3:
				var p := at + Vector2(-s * 0.6 + k * s * 0.5, s * 0.6 - k * s * 0.5)
				c.draw_line(p, p + Vector2(-s * 0.25, -s * 0.15), Color(0.4, 0.8, 0.35, alpha), 1.5)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(s, -s), at + Vector2(s * 0.55, -s * 0.85), at + Vector2(s * 0.85, -s * 0.55)]), Color(0.45, 1.0, 0.6, alpha))
			c.draw_circle(at + Vector2(-s * 0.3, -s * 0.3), s * 0.38, Color(0.85, 0.1, 0.2, alpha))
			c.draw_circle(at + Vector2(-s * 0.3, -s * 0.3), s * 0.16, Color(0.5, 0.0, 0.08, alpha))
		"verdant":  # a green leaf with motes rising off it
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, s), at + Vector2(-s * 0.7, 0), at + Vector2(0, -s), at + Vector2(s * 0.7, 0)]), Color(0.3, 0.85, 0.4, alpha))
			c.draw_line(at + Vector2(0, s), at + Vector2(0, -s * 0.7), Color(0.1, 0.35, 0.12, alpha), 1.5)
			for k in 3:
				c.draw_circle(at + Vector2(-s * 0.7 + k * s * 0.7, -s * 0.6 - k % 2 * s * 0.3), s * 0.12, Color(0.6, 1.0, 0.7, alpha))
		"wildfervor":  # a claw mark of gold on the Bloom
			c.draw_circle(at, s * 0.95, Color(0.12, 0.35, 0.2, alpha))
			for k in 3:
				var x := (k - 1) * s * 0.4
				c.draw_line(at + Vector2(x - s * 0.25, -s * 0.7), at + Vector2(x + s * 0.2, s * 0.7), Color(1.0, 0.82, 0.35, alpha), 2.5)
		"swiftmoss":  # streaks of wind blowing over a tuft of moss
			c.draw_circle(at + Vector2(0, s * 0.45), s * 0.5, Color(0.25, 0.6, 0.3, alpha))
			for k in 3:
				var y := (k - 1) * s * 0.4 - s * 0.15
				c.draw_line(at + Vector2(-s * 0.9 + k * s * 0.15, y), at + Vector2(s * 0.8, y - s * 0.1), Color(0.85, 1.0, 0.95, alpha), 2.0)
		"mossguard":  # a round shield of moss ringed with light
			c.draw_circle(at, s * 0.9, Color(0.18, 0.4, 0.15, alpha))
			c.draw_arc(at, s * 0.9, 0.0, TAU, 20, Color(0.35, 1.0, 0.6, alpha), 2.0)
			c.draw_circle(at, s * 0.3, Color(0.35, 1.0, 0.7, alpha))
		"moonwings":  # silver dragonfly wings under a crescent
			for sx in [-1.0, 1.0]:
				for k in 2:
					var tip := at + Vector2(sx * s * 1.0, -s * 0.3 + k * s * 0.75)
					c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, s * 0.1), tip + Vector2(0, -s * 0.2), tip + Vector2(0, s * 0.2)]), Color(0.75, 0.85, 1.0, alpha * 0.8))
			c.draw_line(at + Vector2(0, -s * 0.3), at + Vector2(0, s * 0.9), Color(0.45, 1.0, 0.6, alpha), 2.0)
			c.draw_arc(at + Vector2(0, -s * 0.75), s * 0.3, PI * 0.6, PI * 2.1, 12, Color(0.9, 0.95, 1.0, alpha), 2.0)
		"rabidfangs":  # two yellow fangs dripping froth, red eyes above
			for k in [-1.0, 1.0]:
				c.draw_colored_polygon(PackedVector2Array([at + Vector2(k * s * 0.5, -s * 0.2), at + Vector2(k * s * 0.15, -s * 0.2), at + Vector2(k * s * 0.3, s * 0.9)]), Color(0.95, 0.85, 0.45, alpha))
				c.draw_circle(at + Vector2(k * s * 0.4, -s * 0.7), s * 0.15, Color(1.0, 0.15, 0.05, alpha))
			c.draw_circle(at + Vector2(s * 0.3, s * 0.95), s * 0.09, Color(0.9, 0.95, 0.8, alpha))
		"deathfrenzy":  # a skull with a red burst behind it
			for k in 8:
				var d := Vector2.from_angle(k * TAU / 8.0)
				c.draw_line(at + d * s * 0.5, at + d * s * 1.05, Color(1.0, 0.15, 0.05, alpha), 2.5)
			c.draw_circle(at + Vector2(0, -s * 0.1), s * 0.5, Color(0.9, 0.85, 0.7, alpha))
			c.draw_rect(Rect2(at + Vector2(-s * 0.25, s * 0.25), Vector2(s * 0.5, s * 0.35)), Color(0.9, 0.85, 0.7, alpha))
			c.draw_circle(at + Vector2(-s * 0.18, -s * 0.15), s * 0.13, Color(0.6, 0.0, 0.0, alpha))
			c.draw_circle(at + Vector2(s * 0.18, -s * 0.15), s * 0.13, Color(0.6, 0.0, 0.0, alpha))
		"infernal_pact":  # a burning pentagram in a ring
			var pc := Color(1.0, 0.3, 0.05, alpha)
			c.draw_arc(at, s * 0.95, 0.0, TAU, 28, pc, 2.0)
			for k in 5:
				var a0 := -PI / 2 + k * TAU / 5.0
				c.draw_line(at + Vector2.from_angle(a0) * s * 0.95, at + Vector2.from_angle(a0 + TAU * 2.0 / 5.0) * s * 0.95, pc, 2.0)
		"ironbark":  # a bark shield banded with iron and a blue rune
			c.draw_rect(Rect2(at - Vector2(s * 0.7, s * 0.9), Vector2(s * 1.4, s * 1.8)), Color(0.45, 0.32, 0.18, alpha))
			for y in [-0.55, 0.45]:
				c.draw_rect(Rect2(at + Vector2(-s * 0.75, s * y), Vector2(s * 1.5, s * 0.22)), Color(0.6, 0.63, 0.68, alpha))
			c.draw_line(at + Vector2(0, -s * 0.25), at + Vector2(0, s * 0.3), Color(0.4, 0.75, 1.0, alpha), 2.5)
			c.draw_line(at + Vector2(-s * 0.22, -s * 0.05), at + Vector2(s * 0.22, s * 0.1), Color(0.4, 0.75, 1.0, alpha), 2.0)
		"deadly_shot":  # a crimson-fletched arrow with a red streak
			var a := at + Vector2(-s, s)
			var tip := at + Vector2(s, -s)
			c.draw_line(a, tip, Color(1.0, 0.2, 0.15, alpha * 0.5), 5.0)
			c.draw_line(a, tip, Color(0.85, 0.75, 0.6, alpha), 2.0)
			c.draw_colored_polygon(PackedVector2Array([tip, tip + Vector2(-s * 0.55, s * 0.15), tip + Vector2(-s * 0.15, s * 0.55)]), Color(0.9, 0.92, 0.95, alpha))
			c.draw_line(a + Vector2(-s * 0.05, -s * 0.35), a + Vector2(s * 0.35, -s * 0.35), Color(0.9, 0.12, 0.1, alpha), 3.0)
			c.draw_line(a + Vector2(s * 0.35, s * 0.05), a + Vector2(s * 0.35, -s * 0.35), Color(0.9, 0.12, 0.1, alpha), 3.0)


static func _draw_building_icon(c: CanvasItem, kind: String, at: Vector2, s: float, alpha: float) -> void:
	var col := Color(WHITE, alpha)
	var dark := Color(0.1, 0.12, 0.11, alpha)
	match kind:
		"hq":
			c.draw_rect(Rect2(at - Vector2(s, s), Vector2(s, s) * 2.0), col)
			c.draw_rect(Rect2(at - Vector2(s, s) * 0.45, Vector2(s, s) * 0.9), dark)
		"barracks":
			c.draw_rect(Rect2(at - Vector2(s, s * 0.8), Vector2(s * 2.0, s * 1.6)), col)
			for i in 3:
				c.draw_rect(Rect2(at + Vector2(-s * 0.75 + i * s * 0.55, 0.0), Vector2(s * 0.35, s * 0.6)), dark)
		"watchtower":  # a narrow tower with a crenellated top
			c.draw_rect(Rect2(at + Vector2(-s * 0.35, -s * 0.45), Vector2(s * 0.7, s * 1.45)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.65, -s * 0.85), Vector2(s * 1.3, s * 0.45)), col)
			for k in 3:
				c.draw_rect(Rect2(at + Vector2(-s * 0.65 + k * s * 0.5, -s * 1.1), Vector2(s * 0.3, s * 0.3)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.08, -s * 0.15), Vector2(s * 0.16, s * 0.4)), dark)
		"armory":  # an anvil
			c.draw_rect(Rect2(at + Vector2(-s, -s * 0.5), Vector2(s * 2.0, s * 0.45)), col)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s, -s * 0.5), at + Vector2(-s * 1.35, -s * 0.5), at + Vector2(-s, -s * 0.05)]), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.3, -s * 0.05), Vector2(s * 0.6, s * 0.6)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.75, s * 0.55), Vector2(s * 1.5, s * 0.35)), col)
		"reliquary":  # two spires, and a rose window between them
			for k in [-1.0, 1.0]:
				c.draw_rect(Rect2(at + Vector2(k * s * 0.7 - s * 0.24, -s * 0.2), Vector2(s * 0.48, s * 1.15)), col)
				c.draw_colored_polygon(PackedVector2Array([at + Vector2(k * s * 0.7, -s * 1.2), at + Vector2(k * s * 0.7 + s * 0.3, -s * 0.2), at + Vector2(k * s * 0.7 - s * 0.3, -s * 0.2)]), col)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.48, s * 0.95), at + Vector2(-s * 0.48, -s * 0.1), at + Vector2(0, -s * 0.6), at + Vector2(s * 0.48, -s * 0.1), at + Vector2(s * 0.48, s * 0.95)]), col)
			c.draw_circle(at + Vector2(0, s * 0.05), s * 0.24, Color(0.45, 0.65, 1.0, alpha))
			c.draw_rect(Rect2(at + Vector2(-s * 0.18, s * 0.45), Vector2(s * 0.36, s * 0.5)), dark)
		"vigil":  # a crown over a ring of fires
			for k in 6:
				c.draw_circle(at + Vector2(cos(k * TAU / 6.0) * s, sin(k * TAU / 6.0) * s * 0.7 + s * 0.2), s * 0.15, Color(0.66, 0.8, 1.0, alpha))
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.5, s * 0.25), at + Vector2(-s * 0.6, -s * 0.4), at + Vector2(-s * 0.25, -s * 0.1), at + Vector2(0, -s * 0.6), at + Vector2(s * 0.25, -s * 0.1), at + Vector2(s * 0.6, -s * 0.4), at + Vector2(s * 0.5, s * 0.25)]), Color(0.92, 0.96, 1.0, alpha))
		"bestiary":  # a barred pen gate under a peaked roof, a fire glowing inside
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 1.1, -s * 0.2), at + Vector2(0, -s * 1.0), at + Vector2(s * 1.1, -s * 0.2)]), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.85, -s * 0.2), Vector2(s * 1.7, s * 1.1)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.55, s * 0.05), Vector2(s * 1.1, s * 0.85)), Color(1.0, 0.45, 0.1, alpha))
			for k in 4:
				c.draw_rect(Rect2(at + Vector2(-s * 0.5 + k * s * 0.3, s * 0.05), Vector2(s * 0.1, s * 0.85)), dark)
		"tower":  # a round tower under a pointed roof, a violet window
			c.draw_rect(Rect2(at + Vector2(-s * 0.45, -s * 0.3), Vector2(s * 0.9, s * 1.3)), col)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s * 1.15), at + Vector2(s * 0.7, -s * 0.25), at + Vector2(-s * 0.7, -s * 0.25)]), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.13, s * 0.05), Vector2(s * 0.26, s * 0.45)), Color(0.62, 0.42, 1.0, alpha))
		"grove":  # a great tree with a team-green crown and glowing roots
			c.draw_rect(Rect2(at + Vector2(-s * 0.2, -s * 0.1), Vector2(s * 0.4, s * 0.9)), Color(0.55, 0.4, 0.25, alpha))
			for k in [-1.0, 1.0]:
				c.draw_line(at + Vector2(0, s * 0.6), at + Vector2(k * s * 0.9, s * 0.95), Color(0.55, 0.4, 0.25, alpha), 2.5)
			c.draw_circle(at + Vector2(0, -s * 0.45), s * 0.65, col)
			c.draw_circle(at + Vector2(-s * 0.55, -s * 0.15), s * 0.4, col)
			c.draw_circle(at + Vector2(s * 0.55, -s * 0.15), s * 0.4, col)
			c.draw_circle(at + Vector2(0, s * 0.3), s * 0.12, Color(0.35, 1.0, 0.75, alpha))
		"lantern":  # a glowing spore cap on a stalk
			c.draw_rect(Rect2(at + Vector2(-s * 0.12, -s * 0.1), Vector2(s * 0.24, s * 1.0)), col)
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s * 0.8, -s * 0.05), at + Vector2(0, -s * 0.9), at + Vector2(s * 0.8, -s * 0.05)]), col)
			c.draw_circle(at + Vector2(0, -s * 0.2), s * 0.22, Color(0.35, 1.0, 0.75, alpha))
		"hollow":  # a mossy mound with a dark den mouth under a root arch
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s, s * 0.8), at + Vector2(-s * 0.8, -s * 0.2), at + Vector2(0, -s * 0.8), at + Vector2(s * 0.8, -s * 0.2), at + Vector2(s, s * 0.8)]), col)
			c.draw_circle(at + Vector2(0, s * 0.45), s * 0.42, dark)
			c.draw_rect(Rect2(at + Vector2(-s * 0.42, s * 0.45), Vector2(s * 0.84, s * 0.35)), dark)
			c.draw_arc(at + Vector2(0, s * 0.45), s * 0.55, PI, TAU, 12, Color(0.55, 0.4, 0.25, alpha), 2.5)
		"thornspire":  # a thorned spike
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s * 1.1), at + Vector2(s * 0.4, s * 0.9), at + Vector2(-s * 0.4, s * 0.9)]), col)
			for k in 3:
				var y := -s * 0.4 + k * s * 0.45
				c.draw_line(at + Vector2(s * 0.12, y), at + Vector2(s * 0.6, y - s * 0.2), col, 2.0)
				c.draw_line(at + Vector2(-s * 0.12, y + s * 0.2), at + Vector2(-s * 0.6, y), col, 2.0)
		"moonwell":  # a ring of stones round a moonlit pool
			c.draw_circle(at, s * 0.9, col)
			c.draw_circle(at, s * 0.62, Color(0.45, 0.75, 1.0, alpha))
			c.draw_circle(at + Vector2(-s * 0.15, -s * 0.15), s * 0.2, Color(0.9, 0.95, 1.0, alpha))
		"treantseed":  # the Treefolk itself, rising from a ring of roots
			c.draw_arc(at + Vector2(0, s * 0.7), s * 0.9, 0.0, PI, 12, Color(0.35, 1.0, 0.7, alpha), 2.0)
			UnitTypes.draw_body(c, "treant", at, s * 0.95, Vector2(1, 1).normalized(), Color(0.92, 0.95, 0.9, alpha))
		"ancient":  # an old oak with a face and heavy roots
			c.draw_rect(Rect2(at + Vector2(-s * 0.5, -s * 0.4), Vector2(s * 1.0, s * 1.2)), col)
			c.draw_circle(at + Vector2(0, -s * 0.6), s * 0.75, col)
			c.draw_circle(at + Vector2(-s * 0.2, s * 0.0), s * 0.09, Color(0.35, 1.0, 0.75, alpha))
			c.draw_circle(at + Vector2(s * 0.2, s * 0.0), s * 0.09, Color(0.35, 1.0, 0.75, alpha))
			c.draw_line(at + Vector2(-s * 0.25, s * 0.35), at + Vector2(s * 0.25, s * 0.35), dark, 2.0)
			for k in [-1.0, 1.0]:
				c.draw_line(at + Vector2(k * s * 0.45, s * 0.6), at + Vector2(k * s * 1.0, s * 0.95), col, 3.0)
		"hellmaw":  # a fiery pit under a demon's ribs
			c.draw_circle(at + Vector2(0, s * 0.45), s * 0.75, dark)
			c.draw_circle(at + Vector2(0, s * 0.45), s * 0.5, Color(1.0, 0.35, 0.05, alpha))
			for k in 4:
				var x := -s * 0.75 + k * s * 0.5
				c.draw_arc(at + Vector2(0, s * 0.2), absf(x) + s * 0.2, PI * 1.05, PI * 1.95, 10, col, 2.5)
			c.draw_circle(at + Vector2(0, -s * 0.9), s * 0.25, col)
		"totem":  # a pole stacked with skulls, a fire on top
			c.draw_rect(Rect2(at + Vector2(-s * 0.1, -s * 0.6), Vector2(s * 0.2, s * 1.6)), Color(0.5, 0.35, 0.22, alpha))
			for k in 3:
				c.draw_circle(at + Vector2(0, -s * 0.3 + k * s * 0.45), s * 0.26, col)
				c.draw_circle(at + Vector2(-s * 0.08, -s * 0.32 + k * s * 0.45), s * 0.06, dark)
				c.draw_circle(at + Vector2(s * 0.08, -s * 0.32 + k * s * 0.45), s * 0.06, dark)
			c.draw_circle(at + Vector2(0, -s * 0.85), s * 0.22, Color(1.0, 0.35, 0.05, alpha))
		"warren":  # a dirt mound full of burrow holes
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s, s * 0.85), at + Vector2(-s * 0.75, -s * 0.1), at + Vector2(-s * 0.2, -s * 0.7), at + Vector2(s * 0.45, -s * 0.6), at + Vector2(s * 0.9, 0), at + Vector2(s, s * 0.85)]), col)
			c.draw_circle(at + Vector2(0, s * 0.55), s * 0.3, dark)
			c.draw_circle(at + Vector2(-s * 0.45, 0), s * 0.13, dark)
			c.draw_circle(at + Vector2(s * 0.4, -s * 0.15), s * 0.12, dark)
		"altar":  # a stepped dais with a bloody slab and horned obelisks
			c.draw_rect(Rect2(at + Vector2(-s, s * 0.45), Vector2(s * 2.0, s * 0.45)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.6, s * 0.05), Vector2(s * 1.2, s * 0.42)), col)
			c.draw_rect(Rect2(at + Vector2(-s * 0.45, -s * 0.05), Vector2(s * 0.9, s * 0.12)), Color(0.85, 0.05, 0.05, alpha))
			for k in [-1.0, 1.0]:
				c.draw_colored_polygon(PackedVector2Array([at + Vector2(k * s * 0.85, -s * 1.0), at + Vector2(k * s * 1.0, s * 0.45), at + Vector2(k * s * 0.7, s * 0.45)]), col)
		"nest":  # a heap with glowing eggs
			c.draw_colored_polygon(PackedVector2Array([at + Vector2(-s, s * 0.8), at + Vector2(-s * 0.6, -s * 0.2), at + Vector2(0, -s * 0.5), at + Vector2(s * 0.6, -s * 0.2), at + Vector2(s, s * 0.8)]), col)
			for p in [Vector2(-0.4, 0.3), Vector2(0.1, 0.0), Vector2(0.45, 0.4), Vector2(-0.05, 0.55)]:
				c.draw_circle(at + p * s, s * 0.2, Color(0.5, 1.0, 0.15, alpha))
		"bonespire":  # a spire of vertebrae with a fire at its crest
			for k in 5:
				var w := s * (0.55 - 0.08 * k)
				c.draw_rect(Rect2(at + Vector2(-w * 0.5, s * 0.75 - k * s * 0.35), Vector2(w, s * 0.25)), col)
			c.draw_circle(at + Vector2(0, -s * 1.0), s * 0.22, Color(1.0, 0.35, 0.05, alpha))
		_:  # depot
			c.draw_rect(Rect2(at - Vector2(s, s) * 0.7, Vector2(s, s) * 1.4), col)
			c.draw_line(at + Vector2(-s * 0.5, 0), at + Vector2(s * 0.5, 0), dark, 2.5)
			c.draw_line(at + Vector2(0, -s * 0.5), at + Vector2(0, s * 0.5), dark, 2.5)


func _gui_input(event: InputEvent) -> void:
	if event is InputEventMouseMotion:
		_hover = -1
		for i in _buttons.size():
			if _buttons[i] != null and _button_rect(i).has_point(event.position):
				_hover = i
	elif event is InputEventMouseButton:
		accept_event()
		if event.button_index != MOUSE_BUTTON_LEFT:
			return
		if game._dragging and not event.pressed:
			game.finish_drag(event.shift_pressed)
			return
		if not event.pressed:
			return
		for i in _buttons.size():
			var b = _buttons[i]
			if b != null and (b.enabled or b.has("need")) and _button_rect(i).has_point(event.position):
				game.run_card_command(b.id)
				return


func _notification(what: int) -> void:
	if what == NOTIFICATION_MOUSE_EXIT:
		_hover = -1
