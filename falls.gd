extends RefCounted
## How a unit goes down when it's killed, for every type that unit_feel.gd and treefolk_fx.gd don't
## already see to: its drawn death, what comes off it, and the sound. Seen and heard only.

const UnitTypes = preload("res://unit_types.gd")
const UnitFeel = preload("res://unit_feel.gd")

## time: s its death sheet takes. lands: s until it hits the ground (when the dust goes up, and what the
## sound is timed to). slide: px it's carried back by the blow (negative: on, the way it was going).
## dust: how much of it. motes: what comes off it, [count, s from the start, colour, up (px/s; negative
## falls), spread (px), size, s they last]. shake: how hard a big one lands. A flyer comes down as it dies.
const TYPES := {
	"worker": {"time": 0.76, "lands": 0.5, "slide": 6.0, "dust": 5, "sound": "man_fall"},
	"cleric": {"time": 0.85, "lands": 0.56, "slide": 5.0, "dust": 4, "sound": "robe_fall",
		"motes": [9, 0.1, Color(1.0, 0.9, 0.55), 46.0, 12.0, 1.7, 1.4]},
	"mage": {"time": 0.85, "lands": 0.56, "slide": 6.0, "dust": 4, "sound": "robe_fall",
		"motes": [14, 0.08, Color(0.72, 0.42, 1.0), 24.0, 22.0, 1.6, 1.1]},
	"horseman": {"time": 0.86, "lands": 0.52, "slide": -20.0, "dust": 11, "sound": "centaur_fall", "shake": 0.25},
	"salamander": {"time": 0.95, "lands": 0.6, "slide": 0.0, "dust": 9, "sound": "beast_fall", "shake": 0.35,
		"motes": [16, 0.12, Color(1.0, 0.5, 0.12), 34.0, 24.0, 1.8, 1.3]},
	"mycolid": {"time": 0.8, "lands": 0.5, "slide": 5.0, "dust": 3, "sound": "shroom_fall",
		"motes": [20, 0.5, Color(0.4, 1.0, 0.78), 17.0, 28.0, 1.7, 1.9]},
	## (She doesn't fall: the wood comes up and takes her back. lie: s it's left there afterwards.)
	"dryad": {"time": 1.6, "lands": 0.4, "slide": 0.0, "dust": 0, "sound": "bloom_fall", "leaves": 14, "lie": 2.6,
		"motes": [16, 0.8, Color(1.0, 0.9, 0.6), 22.0, 18.0, 1.4, 1.7]},
	"tender": {"time": 1.25, "lands": 0.9, "slide": 0.0, "dust": 3, "sound": "tender_fall", "leaves": 10,
		"motes": [14, 0.7, Color(0.35, 1.0, 0.8), 20.0, 20.0, 1.6, 1.8]},
	"fae": {"time": 1.0, "lands": 0.76, "slide": 0.0, "dust": 0, "sound": "fae_fall",
		"motes": [12, 0.1, Color(0.65, 1.0, 0.8), -10.0, 16.0, 1.3, 1.3]},
	"wisp": {"time": 0.75, "lands": 0.6, "slide": 0.0, "dust": 0, "sound": "wisp_out",
		"motes": [12, 0.08, Color(0.5, 0.85, 1.0), 40.0, 18.0, 1.6, 1.2]},
	"gryphon": {"time": 0.85, "lands": 0.56, "slide": -14.0, "dust": 10, "sound": "gryphon_fall", "shake": 0.35, "leaves": 12},
	"drudge": {"time": 0.72, "lands": 0.47, "slide": 9.0, "dust": 4, "sound": "goblin_fall"},
	"gnawer": {"time": 0.62, "lands": 0.31, "slide": 7.0, "dust": 2, "sound": "rat_fall"},
	"engine": {"time": 0.95, "lands": 0.59, "slide": 0.0, "dust": 13, "sound": "engine_wreck", "shake": 0.5,
		"motes": [24, 0.5, Color(1.0, 0.45, 0.1), 42.0, 28.0, 2.0, 1.7]},
	"wildfire": {"time": 0.6, "lands": 0.5, "slide": 0.0, "dust": 0, "sound": "wildfire_out",
		"motes": [22, 0.2, Color(1.0, 0.5, 0.12), 60.0, 22.0, 2.0, 1.3]},
	"broodmother": {"time": 1.05, "lands": 0.57, "slide": 0.0, "dust": 9, "sound": "brood_fall", "shake": 0.3,
		"motes": [14, 0.55, Color(0.5, 0.95, 0.15), -26.0, 26.0, 2.0, 0.8]},
	## (He doesn't fall either: he lies down.)
	"bear": {"time": 1.7, "lands": 0.5, "slide": 0.0, "dust": 7, "sound": "bear_fall", "lie": 2.0},
	"golem": {"time": 1.45, "lands": 0.62, "slide": 0.0, "dust": 15, "sound": "golem_fall", "shake": 0.5,
		"motes": [24, 0.2, Color(0.66, 0.4, 1.0), 52.0, 22.0, 2.0, 1.8]},
	"imp": {"time": 0.9, "lands": 0.58, "slide": 0.0, "dust": 2, "sound": "imp_fall",
		"motes": [10, 0.05, Color(1.0, 0.5, 0.12), 20.0, 12.0, 1.4, 1.0]},
	"gorewheel": {"time": 1.3, "lands": 0.6, "slide": 0.0, "dust": 11, "sound": "wheel_fall", "shake": 0.4,
		"motes": [22, 0.1, Color(1.0, 0.45, 0.1), 46.0, 24.0, 1.9, 1.5]},
	"broodling": {"time": 0.6, "lands": 0.32, "slide": 3.0, "dust": 0, "sound": "husk_fall"},
	"hellpriest": {"time": 1.15, "lands": 0.76, "slide": 0.0, "dust": 4, "sound": "pyre_fall",
		"motes": [20, 0.25, Color(1.0, 0.45, 0.1), 48.0, 16.0, 1.8, 1.5]},
}
const LIE := 1.4            # s it lies there afterwards, fading over the last of it


static func has(u) -> bool:
	return TYPES.has(u.type_id) and UnitTypes.get_type(u.type_id).has("death")


## u has just been killed, where the local player can see it.
static func fall(u) -> void:
	var f: Dictionary = TYPES[u.type_id]
	var game = u.game
	var back: Vector2 = -u._facing * float(f.slide)
	var feet: Vector2 = u.position + Vector2(0.0, u.radius * 1.1)
	game.sfx.play(f.sound, u.position)
	var body := UnitFeel.fallen(u, 1.2, f.time, back, f.time + f.get("lie", LIE))
	body.lift = u.FLY_LIFT if u.flying else 0.0
	body.lands = f.lands
	game._effects.append(body)
	if f.dust > 0:
		var dust := UnitFeel.plume(feet + back * 0.7 - Vector2(0.0, 5.0), Vector2.RIGHT.rotated(randf() * TAU), f.dust, u.radius * 1.5, 0.75)
		for p in dust.parts:  # it goes out all round, not off to one side
			p[0] = p[0].rotated(randf() * TAU) * Vector2(1.0, 0.6)
		dust.t = -f.lands
		game._effects.append(dust)
	if f.has("motes"):
		var m: Array = f.motes
		game._effects.append(motes(u.position + back * 0.5, m[0], m[1], m[2], m[3], m[4], m[5], m[6]))
	if f.has("leaves"):  # a Gryphon's are feathers
		var hue: Color = Color(0.93, 0.9, 0.84) if u.type_id == "gryphon" else u.color
		game._effects.append(shed(u.position - Vector2(0.0, u.radius + body.lift), f.leaves, u.radius * 1.6, body.lift, hue))
	if f.has("shake"):
		game.get_tree().create_timer(f.lands, false).timeout.connect(game._shake_at.bind(u.position, f.shake))


## Specks of light coming off something, drifting as they rise (or fall) and going out one by one.
static func motes(at: Vector2, count: int, wait: float, color: Color, up: float, spread: float, size: float, life: float) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([Vector2(randf_range(-1.0, 1.0) * spread, randf_range(-0.8, 0.5) * spread * 0.7), randf_range(0.5, 1.3) * up,
				randf() * TAU, size * randf_range(0.6, 1.2), randf_range(0.0, 0.35)])
	return {"kind": "motes", "pos": at, "parts": parts, "color": color, "t": -wait, "dur": life}


## Leaves (or feathers) shaken loose, rocking down to the ground, where they lie a moment.
static func shed(at: Vector2, count: int, spread: float, drop: float, color: Color) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([Vector2(randf_range(-1.0, 1.0) * spread, randf_range(-0.3, 0.3) * spread), randf_range(16.0, 34.0) + drop,
				randf() * TAU, randf_range(0.7, 1.3), color.lightened(randf_range(0.0, 0.3)).darkened(randf_range(0.0, 0.3))])
	return {"kind": "shed", "pos": at, "parts": parts, "color": color, "t": 0.0, "dur": 2.0}


static func draw(c: CanvasItem, e: Dictionary) -> void:
	if e.t < 0.0:
		return  # not yet
	var k: float = e.t / e.dur
	if e.kind == "motes":
		for p in e.parts:
			var life: float = clampf((k - p[4]) / (1.0 - p[4]), 0.0, 1.0)
			if life <= 0.0 or life >= 1.0:
				continue
			var at: Vector2 = e.pos + p[0] * (0.5 + 0.5 * sqrt(life)) + Vector2(sin(p[2] + life * 5.0) * 4.0, -p[1] * life * e.dur * (1.0 - 0.3 * life))
			var glow := sin(life * PI) * (0.8 + 0.2 * sin(e.t * 21.0 + p[2]))
			c.draw_circle(at, p[3] * 2.6, Color(e.color, 0.16 * glow))
			c.draw_circle(at, p[3] * (1.0 - 0.4 * life), Color(e.color.lightened(0.35), 0.9 * glow))
		return
	for p in e.parts:
		var down: float = clampf(k * 1.7 * p[3], 0.0, 1.0)
		var sway: float = p[2] + down * 9.0
		var at: Vector2 = e.pos + p[0] * (0.6 + 0.4 * down) + Vector2(sin(sway) * 6.0 * (1.0 - 0.5 * down), p[1] * down)
		var way: Vector2 = Vector2.from_angle(cos(sway) * 0.7 + p[2]) * 2.6 * p[3]
		var side := way.orthogonal() * (0.2 + 0.25 * absf(sin(sway)))
		c.draw_colored_polygon(PackedVector2Array([at - way, at + side, at + way, at - side]), Color(p[4], 1.0 - smoothstep(0.7, 1.0, k)))
