extends RefCounted
## What the interface is made of (art/soft/ui.py renders it): for each race a frame for its panels and a
## plate for its buttons, with parts in the player's colour, and an icon for every order and upgrade.
##   Humans    dressed stone and gold
##   Faedrel   living wood, wound round itself, in leaf
##   Abyssal   ribs clenched on black iron, fire in the gap
## Drawing only: command_card.gd and selection_bar.gd decide what goes where.

const DIR := "res://assets/ui/"
const PX := 3.0        # the art's pixels to one of the interface's
const OUT := 11.0      # how far a frame's picture reaches beyond the panel it's round
const CORNER := 26.0   # a frame's corners, in the interface's pixels; what's between them repeats
const RIM := 9.0       # the same for a button's plate
const LOOK := Vector2(0.83, 0.55)  # the way a unit faces in its picture: three-quarters on

static var _boxes := {}
static var _icons := {}


static func _box(name: String, margin: float) -> StyleBoxTexture:
	if not _boxes.has(name):
		var b := StyleBoxTexture.new()
		b.texture = load(DIR + name + ".png")
		b.set_texture_margin_all(margin * PX)
		b.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		b.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE_FIT
		_boxes[name] = b
	return _boxes[name]


static func _lay(c: CanvasItem, name: String, margin: float, r: Rect2, tint := Color.WHITE) -> void:
	var b := _box(name, margin)
	b.modulate_color = tint
	c.draw_set_transform(r.position, 0.0, Vector2.ONE / PX)
	c.draw_style_box(b, Rect2(Vector2.ZERO, r.size * PX))
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


static func _bright(team: Color) -> Color:
	return Color(team.r * 1.3, team.g * 1.3, team.b * 1.3)  # (as units' colour layers are: unit_types.gd)


## A panel: the race's ground, and its frame round the edge.
static func panel(c: CanvasItem, r: Rect2, race: String, team: Color) -> void:
	_lay(c, "ground_" + race, 0.0, r)
	frame(c, r, race, team)


## Just the frame.
static func frame(c: CanvasItem, r: Rect2, race: String, team: Color) -> void:
	_lay(c, "frame_" + race, CORNER, r.grow(OUT))
	_lay(c, "frame_%s_team" % race, CORNER, r.grow(OUT), _bright(team))


## The plate a button or a portrait sits on.
static func slot(c: CanvasItem, r: Rect2, race: String, team: Color) -> void:
	_lay(c, "slot_" + race, RIM, r)
	_lay(c, "slot_%s_team" % race, RIM, r, _bright(team))


## The picture for an order, an ability or an upgrade. False if there isn't one.
static func icon(c: CanvasItem, id: String, r: Rect2, alpha := 1.0) -> bool:
	if not _icons.has(id):
		var path := DIR + "icon_" + id + ".png"
		_icons[id] = load(path) if ResourceLoader.exists(path) else null
	if _icons[id] == null:
		return false
	c.draw_texture_rect(_icons[id], r, false, Color(1, 1, 1, alpha))
	return true
