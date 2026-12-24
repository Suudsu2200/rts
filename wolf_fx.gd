extends RefCounted
## The Dire Wolf's magic, drawn: the marks its bite leaves hanging in the air, and the light that
## streams off its eyes as it runs. Seen only: nothing here touches the game.

const MOON := Color(0.25, 1.0, 0.85)          # its light, to match its eyes and rune...
const BLOOD := Color(1.0, 0.16, 0.08)         # ...and with Blood Moon (its "_up" sprites)
const SNAP := 0.04       # s the jaws take to close
const FADE := 0.5        # s until the marks are gone
## The teeth of one jaw: [where along it (-1..1), how long, how wide].
const TEETH := [[-1.0, 4.0, 1.1], [-0.6, 10.0, 1.9], [0.0, 3.5, 1.2], [0.6, 10.0, 1.9], [1.0, 4.0, 1.1]]


static func light(variant: String) -> Color:
	return BLOOD if variant != "" else MOON


## Jaws of light snap shut on `at`; the marks of the teeth hang there a moment.
static func bite(at: Vector2, dir: Vector2, color: Color) -> Dictionary:
	var motes := []
	for i in 6:
		motes.append([dir.rotated(randf_range(-1.1, 1.1)) * randf_range(14.0, 34.0) + Vector2(0.0, randf_range(-14.0, 2.0)), randf_range(0.6, 1.3)])
	return {"kind": "bite", "pos": at, "tilt": clampf(dir.y * 0.35, -0.35, 0.35) * (1.0 if dir.x >= 0.0 else -1.0) + randf_range(-0.22, 0.22),
			"color": color, "motes": motes, "t": 0.0, "dur": SNAP + FADE}


static func draw(c: CanvasItem, e: Dictionary) -> void:
	if e.t < 0.0:
		return  # not yet
	var shut := clampf(e.t / SNAP, 0.0, 1.0)
	shut *= shut
	var left: float = 1.0 - clampf((e.t - SNAP) / FADE, 0.0, 1.0)
	var fade := left * left * (3.0 - 2.0 * left)
	var hot := exp(-maxf(e.t - SNAP, 0.0) * 16.0)
	var glow: Color = e.color
	var core := glow.lerp(Color.WHITE, 0.45 + 0.5 * hot)
	c.draw_set_transform(e.pos, e.tilt, Vector2.ONE)
	for jaw in [-1.0, 1.0]:
		var gap := lerpf(19.0, 10.5, shut) + (1.0 - left) * 2.5  # drifting apart again as they go
		for tooth in TEETH:
			var x: float = tooth[0]
			var root := Vector2(x * 11.0, jaw * (gap - 5.0 * x * x))
			var tip := root + Vector2(-x * 1.6, -jaw * tooth[1] * (0.8 if jaw > 0.0 else 1.0))
			var wide := Vector2(tooth[2] * (0.35 + 0.65 * fade), 0.0)
			c.draw_line(root, tip, Color(glow, 0.2 * fade), 4.2)
			c.draw_primitive(PackedVector2Array([root - wide, root + wide, tip]), PackedColorArray([Color(glow, 0.8 * fade), Color(glow, 0.8 * fade), Color(core, fade)]), PackedVector2Array())
	c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for m in e.motes:
		var k: float = 1.0 - left
		c.draw_circle(e.pos + m[0] * (1.0 - (1.0 - k) * (1.0 - k)), m[1] * left + 0.2, Color(core, 0.85 * left))


## The eyes' light drawn out behind them: `points`, newest first, are where they have been.
static func streak(c: CanvasItem, points: Array, from: Vector2, color: Color, strength: float) -> void:
	for i in points.size() - 1:
		var k := 1.0 - float(i) / points.size()
		c.draw_line(points[i] - from, points[i + 1] - from, Color(color, 0.16 * k * strength), 3.2 * k)
		c.draw_line(points[i] - from, points[i + 1] - from, Color(color.lightened(0.25), 0.75 * k * k * strength), 1.15 * k)
