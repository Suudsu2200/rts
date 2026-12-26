extends RefCounted
## Health bars: over whoever's selected, and over everybody while Alt is held (main.gd draws them, on top of everything).
##
## Every unit's is the same size, a framed row of equal blocks: one for each 25 health, from 3 of them up to 10 (which is
## as much as to say "tough"). A block's either lit or it isn't, so there's never a sliver of one; the colour says the rest.
## They're laid out in whole pixels of the screen, whatever the zoom, so the lines are all as sharp as each other.

const UnitTypes = preload("res://unit_types.gd")

const FRAME := Color(0.03, 0.03, 0.04, 0.92)
const LINE := Color(0.03, 0.03, 0.04, 0.8)
const EMPTY := Color(0.24, 0.24, 0.27, 0.95)
const GOOD := Color(0.27, 0.86, 0.25)
const FAIR := Color(0.98, 0.80, 0.16)
const POOR := Color(0.95, 0.20, 0.14)
const BLOCK := 25.0          # health
const FEWEST := 3
const MOST := 10
const WIDE := 20.0          # px, and how tall
const TALL := 2.3
const GAP := 2.5            # px between a bar and the head below it

static var _heads := {}     # type -> how far above its middle the top of its head is drawn


static func held(window: Window) -> bool:
	return Input.is_key_pressed(KEY_ALT) and window.has_focus()


static func draw(c: CanvasItem, game, everybody: bool) -> void:
	var view: Viewport = c.get_viewport()
	var screen: Transform2D = view.get_final_transform() * view.get_canvas_transform()
	var scale: float = screen.x.x
	var part := Engine.get_physics_interpolation_fraction()
	c.draw_set_transform_matrix(screen.affine_inverse())
	for b in game.buildings:
		if b.dead or not (b.selected or (everybody and game.in_view(b.position) and game.is_visible_at(b.position))):
			continue
		_bar(c, screen * (b.position + Vector2(0.0, b.bar_y)), scale, b.hp, b.max_hp, WIDE * 2.2)
	for u in game.units:
		if u.dead or not u.visible or not (u.selected or everybody) or not game.in_view(u.position):
			continue
		var at: Vector2 = u.was_at.lerp(u.position, part) if u.was_at.distance_squared_to(u.position) < 1600.0 else u.position
		_bar(c, screen * (at - Vector2(0.0, _head(u) + GAP)), scale, u.hp, u.max_hp)
	c.draw_set_transform_matrix(Transform2D.IDENTITY)


## `foot`: the middle of its bottom edge, in pixels of the screen. wide: how long it is.
static func _bar(c: CanvasItem, foot: Vector2, scale: float, hp: float, full: float, wide := WIDE) -> void:
	var line := maxi(roundi(scale * 0.3), 1)
	var tall := maxi(roundi(TALL * scale), 3)
	var w := roundi(wide * scale)
	# (from far away there isn't room for so many: it has fewer blocks, never a longer bar)
	var n := clampi(mini(roundi(full / BLOCK), (w + line) / (line + 2)), FEWEST, MOST)
	var top := Vector2(roundf(foot.x - w * 0.5), roundf(foot.y) - tall - line)
	c.draw_rect(Rect2(top - Vector2(line, line), Vector2(w + line * 2, tall + line * 2)), FRAME)
	var k := clampf(hp / full, 0.0, 1.0)
	var lit := clampi(ceili(k * n - 0.001), 1, n)
	var tint := FAIR.lerp(GOOD, smoothstep(0.5, 0.75, k)) if k > 0.5 else POOR.lerp(FAIR, smoothstep(0.2, 0.5, k))
	var light := maxi(roundi(tall * 0.35), 1)
	var span := w + line      # the blocks, each with the line after it
	var upto := roundi(float(span) * lit / n) - line
	c.draw_rect(Rect2(top, Vector2(w, tall)), EMPTY)
	c.draw_rect(Rect2(top, Vector2(upto, tall)), tint)
	c.draw_rect(Rect2(top, Vector2(upto, light)), tint.lightened(0.3))  # lit from above
	for i in range(1, n):
		c.draw_rect(Rect2(top + Vector2(roundi(float(span) * i / n) - line, 0), Vector2(line, tall)), LINE)

## How far above its middle the top of a unit's head is: read off its picture (not counting a raised sword, or the tip of
## a hat), once for each type.
static func _head(u) -> float:
	var lift: float = u.FLY_LIFT if u.flying else 0.0
	if not _heads.has(u.type_id):
		_heads[u.type_id] = _measure(u)
	return _heads[u.type_id] + lift


static func _measure(u) -> float:
	var t: Dictionary = UnitTypes.get_type(u.type_id)
	var plain: float = u.radius + 8.0
	if t.has("storm"):
		return plain + 24.0  # over the top of the funnel
	if not t.has("sprite"):
		return plain
	var tex: Texture2D = UnitTypes.sheet_textures(u.type_id, "", "")[0]
	var img := tex.get_image() if tex != null else null
	if img == null or img.is_empty():
		return plain
	if img.is_compressed() and img.decompress() != OK:
		return plain
	var fp: int = t.get("frame_px", UnitTypes.SPRITE_FRAME)
	var tops := []
	for dir in [0, 4, 8, 12]:
		var x0: int = (dir % UnitTypes.SPRITE_COLS) * fp
		var y0: int = (dir / UnitTypes.SPRITE_COLS) * fp
		for y in fp:
			var solid := 0
			for x in range(0, fp, 2):
				if img.get_pixel(x0 + x, y0 + y).a > 0.5:
					solid += 2
			if solid >= fp * 0.08:
				tops.append(y)
				break
	if tops.is_empty():
		return plain
	tops.sort()
	var size: float = u.radius * float(t.get("sprite_scale", 1.0)) * 2.0 * UnitTypes.SPRITE_WORLD
	return maxf((0.5 - float(tops[tops.size() / 2]) / fp) * size, u.radius * 0.6)
