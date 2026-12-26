extends RefCounted
## Filled circles and thin rings, stamped from one shared picture. CanvasItem.draw_circle and draw_arc
## make a graphics buffer of their own every time they're called: with a few hundred a frame (motes,
## spores, shadows) that's what the frame goes on. Stamps of the same picture are drawn together.

const PX := 512
const RING_INNER := 0.84  # the hole of the ring, as a fraction of its outer radius

static var _disc: ImageTexture
static var _ring: ImageTexture


## The same as c.draw_circle(at, r, color).
static func dot(c: CanvasItem, at: Vector2, r: float, color: Color) -> void:
	if r <= 0.0:
		return
	if _disc == null:
		_disc = _make(0.0)
	c.draw_texture_rect(_disc, Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0), false, color)


## A whole ring, r px out to its outer edge.
static func ring(c: CanvasItem, at: Vector2, r: float, color: Color) -> void:
	if r <= 0.0:
		return
	if _ring == null:
		_ring = _make(RING_INNER)
	c.draw_texture_rect(_ring, Rect2(at - Vector2(r, r), Vector2(r, r) * 2.0), false, color)


static func _make(inner: float) -> ImageTexture:
	var img := Image.create(PX, PX, false, Image.FORMAT_RGBA8)
	var mid := Vector2(PX, PX) * 0.5
	var out := PX * 0.5 - 1.0
	for y in PX:
		for x in PX:
			var d := (Vector2(x, y) + Vector2(0.5, 0.5)).distance_to(mid)
			var a := clampf(out - d + 0.5, 0.0, 1.0)
			if inner > 0.0:
				a *= clampf(d - out * inner + 0.5, 0.0, 1.0)
			img.set_pixel(x, y, Color(1.0, 1.0, 1.0, a))
	img.generate_mipmaps()
	return ImageTexture.create_from_image(img)
