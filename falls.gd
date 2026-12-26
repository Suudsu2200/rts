extends RefCounted
## How a unit goes down when it's killed, for every type that unit_feel.gd and treefolk_fx.gd don't
## already see to: its drawn death, what comes off it, and the sound. Seen and heard only.

const UnitTypes = preload("res://unit_types.gd")
const UnitFeel = preload("res://unit_feel.gd")
const BitsFx = preload("res://bits_fx.gd")
const Hart = preload("res://hart.gd")
const Seraph = preload("res://seraph.gd")

## time: s its death sheet takes. lands: s until it hits the ground (when the dust goes up, and what the
## sound is timed to). slide: px it's carried back by the blow (negative: on, the way it was going).
## burns: s the fire on a Seraphim's sword goes on. dust: how much of it. motes: what comes off it, [count, s from the start, colour, up (px/s; negative
## falls), spread (px), size, s they last]. shake: how hard a big one lands. A flyer comes down as it dies.
const TYPES := {
	"worker": {"time": 0.76, "lands": 0.5, "slide": 6.0, "dust": 5, "sound": "man_fall"},
	## (She doesn't fall. The light takes her, and leaves the staff.)
	"cleric": {"time": 1.75, "lands": 1.5, "slide": 0.0, "dust": 0, "sound": "cleric_rise", "feathers": [9, 0.95, Color(1.0, 0.95, 0.78)],
		"motes": [24, 0.6, Color(1.0, 0.88, 0.5), 52.0, 17.0, 1.7, 1.7]},
	## (Nor he: he goes into his own magic, and his hat comes down after.)
	"mage": {"time": 1.35, "lands": 1.02, "slide": 0.0, "dust": 2, "sound": "mage_gone",
		"motes": [20, 0.56, Color(0.72, 0.42, 1.0), 24.0, 26.0, 1.6, 1.3]},
	## (The rider. bolts: his horse gets away: see bolt().)
	"horseman": {"time": 0.86, "lands": 0.47, "slide": 7.0, "dust": 7, "sound": "horse_bolts", "shake": 0.12, "lie": 1.9, "bolts": true},
	"salamander": {"time": 0.95, "lands": 0.6, "slide": 0.0, "dust": 9, "sound": "beast_fall", "shake": 0.35,
		"motes": [16, 0.12, Color(1.0, 0.5, 0.12), 34.0, 24.0, 1.8, 1.3]},
	"mycolid": {"time": 0.8, "lands": 0.5, "slide": 5.0, "dust": 3, "sound": "shroom_fall",
		"motes": [20, 0.5, Color(0.4, 1.0, 0.78), 17.0, 28.0, 1.7, 1.9]},
	## (She doesn't fall: the wood comes up and takes her back. lie: s it's left there afterwards.)
	"dryad": {"time": 1.6, "lands": 0.4, "slide": 0.0, "dust": 0, "sound": "bloom_fall", "leaves": 14, "lie": 2.6,
		"motes": [16, 0.8, Color(1.0, 0.9, 0.6), 22.0, 18.0, 1.4, 1.7]},
	"tender": {"time": 1.25, "lands": 0.9, "slide": 0.0, "dust": 3, "sound": "tender_fall", "leaves": 10,
		"motes": [14, 0.7, Color(0.35, 1.0, 0.8), 20.0, 20.0, 1.6, 1.8]},
	## (There one moment, and then only butterflies. lie, below zero: she's gone before her death sheet is through.)
	"fae": {"time": 1.0, "lands": 0.9, "slide": 0.0, "dust": 0, "sound": "fae_scatter", "lie": -0.68, "flutter": 8,
		"motes": [12, 0.16, Color(0.65, 1.0, 0.8), 14.0, 14.0, 1.3, 1.1]},
	"wisp": {"time": 0.75, "lands": 0.6, "slide": 0.0, "dust": 0, "sound": "wisp_out",
		"motes": [12, 0.08, Color(0.5, 0.85, 1.0), 40.0, 18.0, 1.6, 1.2]},
	## (On its knees; and wings that are nothing but light open from its back, and go up without it.)
	"descended": {"time": 2.6, "lands": 1.45, "burns": 2.6, "slide": 0.0, "dust": 5, "sound": "descended_fall", "shake": 0.2, "lie": 1.9,
		"motes": [40, 1.3, Color(0.82, 0.91, 1.0), 52.0, 24.0, 1.6, 1.9]},
	## (The light goes out of it, its wings burn away, and it's only armour that comes down.)
	"seraphim": {"time": 1.44, "lands": 0.94, "burns": 2.1, "slide": 0.0, "dust": 7, "sound": "seraph_fall", "shake": 0.3, "lie": 2.2,
		"feathers": [10, 0.2, Color(0.92, 0.95, 1.0)], "motes": [34, 0.15, Color(0.75, 0.86, 1.0), 34.0, 26.0, 1.6, 1.4]},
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
	## (He goes up in light; hart.gd has the ghost of him, and the flowers that stay. passes: they're wanted.)
	"hart": {"time": 1.9, "lands": 1.0, "slide": 0.0, "dust": 0, "sound": "hart_fall", "leaves": 16, "lie": 0.1, "passes": true,
		"motes": [26, 0.5, Color(0.86, 0.95, 1.0), 40.0, 46.0, 1.8, 2.0]},
	"bear": {"time": 1.7, "lands": 0.5, "slide": 0.0, "dust": 7, "sound": "bear_fall", "lie": 2.0},
	## (His light goes out, then he comes down a stone at a time. patter: s at which one lands, and which way from him, in radii.)
	"golem": {"time": 1.75, "lands": 1.25, "slide": 0.0, "dust": 0, "sound": "golem_fall", "shake": 0.3,
		"patter": [[0.71, Vector2(0.4, 1.5)], [0.76, Vector2(0.4, -1.5)], [0.87, Vector2(0.4, 1.5)], [0.97, Vector2(0.0, -1.5)], [1.13, Vector2(0.0, 1.4)], [1.18, Vector2(0.0, -1.4)],
			[1.29, Vector2(1.3, 0.0)], [1.36, Vector2(-1.2, 0.0)], [1.42, Vector2(0.3, 0.8)], [1.47, Vector2(0.0, -0.8)]],
		"motes": [14, 0.32, Color(0.66, 0.4, 1.0), 34.0, 22.0, 1.7, 1.5]},
	## (He won't go down in front of them: he sets his sword in the ground and kneels behind it, and the crown goes out.)
	"paragon_swordsman": {"time": 2.5, "lands": 1.05, "slide": 0.0, "dust": 4, "sound": "paragon_fall", "lie": 2.4, "lift": 6.0,
		"motes": [22, 1.45, Color(0.72, 0.84, 1.0), 26.0, 13.0, 1.4, 1.7]},
	## (He lets it go, and it's only light that was holding the cloak up.)
	"paragon_archer": {"time": 2.4, "lands": 1.9, "slide": 0.0, "dust": 2, "sound": "paragon_gone", "lie": 2.2, "lift": 6.0,
		"motes": [30, 0.7, Color(0.8, 0.9, 1.0), 44.0, 16.0, 1.5, 1.8]},
	## (He's left drawn in stars, and they go out.)
	"paragon_mage": {"time": 3.0, "lands": 3.0, "slide": 0.0, "dust": 0, "sound": "stars_out", "lie": 0.2, "lift": 6.0,
		"motes": [14, 1.0, Color(0.72, 0.84, 1.0), 20.0, 26.0, 1.3, 2.0]},
	## (Her wings close round her, and open on nobody.)
	"paragon_cleric": {"time": 3.2, "lands": 3.2, "slide": 0.0, "dust": 0, "sound": "wings_close", "lie": 1.6, "lift": 6.0,
		"feathers": [12, 1.9, Color(0.8, 0.9, 1.0)], "motes": [26, 1.7, Color(0.85, 0.92, 1.0), 40.0, 14.0, 1.5, 1.8]},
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
	if u.rooted and u._tdef.has("death2"):  # an Engine killed standing on its claws
		body.sheet = "death2"
	body.lift = u.FLY_LIFT if u.flying else f.get("lift", 0.0)
	body.lands = f.lands
	if f.has("bolts"):  # (under him: he's thrown clear of it)
		game._effects.append(bolt(u))
	game._effects.append(body)
	if u.type_id in ["seraphim", "descended"]:
		game._effects.append(Seraph.dying(u, f, body.lift))
	if f.dust > 0:
		var dust := UnitFeel.plume(feet + back * 0.7 - Vector2(0.0, 5.0), Vector2.RIGHT.rotated(randf() * TAU), f.dust, u.radius * 1.5, 0.75)
		for p in dust.parts:  # it goes out all round, not off to one side
			p[0] = p[0].rotated(randf() * TAU) * Vector2(1.0, 0.6)
		dust.t = -f.lands
		game._effects.append(dust)
	if f.has("passes"):
		game._effects.append(Hart.rest(u))
		game._effects.append(Hart.spirit(u))
		for i in 2:
			var wave := BitsFx.ring(feet, 52.0 + 30.0 * i, UnitFeel.SILVERED, 1.1)
			wave.t = -0.6 - 0.22 * i
			game._effects.append(wave)
	if f.has("patter"):  # a puff where each piece of him lands
		for p in f.patter:
			var where: Vector2 = (u._facing * p[1].x + u._facing.orthogonal() * p[1].y) * u.radius
			var puff := UnitFeel.plume(feet + where * Vector2(1.0, 0.7), Vector2.RIGHT.rotated(randf() * TAU), 3, 9.0, 0.5)
			puff.t = -p[0]
			game._effects.append(puff)
	if f.has("motes"):
		var m: Array = f.motes
		game._effects.append(motes(u.position + back * 0.5, m[0], m[1], m[2], m[3], m[4], m[5], m[6]))
	if f.has("leaves"):  # a Gryphon's are feathers
		var hue: Color = Color(0.93, 0.9, 0.84) if u.type_id == "gryphon" else u.color
		game._effects.append(shed(u.position - Vector2(0.0, u.radius + body.lift), f.leaves, u.radius * 1.6, body.lift, hue))
	if f.has("feathers"):  # [how many, s from the start, colour]
		var down := shed(u.position - Vector2(0.0, u.radius * 2.4), f.feathers[0], u.radius * 1.9, u.radius * 1.6, f.feathers[2])
		down.t = -f.feathers[1]
		game._effects.append(down)
	if f.has("flutter"):
		game._effects.append(flutter(u.position - Vector2(0.0, body.lift), f.flutter, u.color))
	if f.has("bolts"):
		for i in 3:  # and is heard going
			game.get_tree().create_timer(0.55 + 0.4 * i, false).timeout.connect(game.sfx.play.bind("gallop", u.position))
	if f.has("shake"):
		game.get_tree().create_timer(f.lands, false).timeout.connect(game._shake_at.bind(u.position, f.shake))


const BOLT_REAR := 0.32     # s a riderless horse is up on its hind legs first
const BOLT_TIME := 2.1      # s until it's out of sight


## The horse of a Horseman who's been killed: up on its hind legs, then round and away from whatever did it, flat out.
## It's only a picture: nothing can hit it, and it gets in nobody's way.
static func bolt(u) -> Dictionary:
	var way: Vector2 = u._facing
	var round_: float = 2.5 if (way.x < 0.0) == (way.y > 0.0) else -2.5  # wheeling the way that keeps it side-on
	var path := []  # [where it is, which way it's going] every 1/30 s
	var at := Vector2.ZERO
	for i in int(BOLT_TIME * 30.0) + 2:
		var s := i / 30.0 - BOLT_REAR
		var heading := way.rotated(round_ * smoothstep(0.0, 0.7, s))
		path.append([at, heading])
		at += heading * lerpf(0.0, 175.0, smoothstep(0.0, 0.8, s)) / 30.0
	return {"kind": "bolt", "pos": u.position, "type": u.type_id, "r": u.radius, "color": u.color, "path": path, "t": 0.0, "dur": BOLT_TIME}


## What a Fae leaves: butterflies, each off its own way.
static func flutter(at: Vector2, count: int, color: Color) -> Dictionary:
	var parts := []
	for i in count:
		var hue: Color = color.lightened(0.25) if i % 2 == 0 else (Color(1.0, 0.62, 0.88) if i % 4 == 1 else Color(0.7, 1.0, 0.82))
		parts.append([i * TAU / count + randf_range(-0.3, 0.3), randf_range(26.0, 48.0), randf_range(16.0, 40.0), randf() * TAU, randf_range(3.4, 4.8), hue])
	return {"kind": "flutter", "pos": at, "parts": parts, "color": color, "t": -0.2, "dur": 2.0}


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
	if e.kind == "bolt":
		var i := mini(int(e.t * 30.0), e.path.size() - 2)
		var step: Array = e.path[i]
		var next: Array = e.path[i + 1]
		var from: Vector2 = step[0]
		var here: Vector2 = e.pos + from.lerp(next[0], clampf(e.t * 30.0 - i, 0.0, 1.0))
		var gone := 1.0 - smoothstep(0.62, 1.0, k)
		var frame: int = mini(int(e.t / BOLT_REAR * 3.0), 2) if e.t < BOLT_REAR else 3 + int((e.t - BOLT_REAR) / 0.05) % 8
		c.draw_set_transform(here + Vector2(0.0, e.r * 0.7), 0.0, Vector2(1.0, 0.5))
		c.draw_circle(Vector2.ZERO, e.r * 1.25, Color(0.0, 0.0, 0.0, 0.22 * gone))
		c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		UnitTypes.draw_body(c, e.type, here, e.r, step[1], Color(e.color, gone), 0.0, "loose", (frame + 0.5) / 11.0)
		return
	if e.kind == "flutter":
		for p in e.parts:
			var out: float = 1.0 - pow(1.0 - k, 2.0)
			var turn: float = p[0] + 1.7 * k + 0.35 * sin(e.t * 5.0 + p[3])
			var at: Vector2 = e.pos + Vector2(cos(turn), sin(turn) * 0.6) * p[1] * out + Vector2(0.0, -p[2] * k + 2.5 * sin(e.t * 11.0 + p[3]))
			var beat: float = 0.2 + 0.8 * absf(sin(e.t * 17.0 + p[3]))  # its wings, opening and closing
			var ahead: Vector2 = Vector2.from_angle(turn + 1.1) * p[4]
			var side := ahead.orthogonal() * beat
			var shown := minf(k * 9.0, 1.0) * (1.0 - smoothstep(0.65, 1.0, k))
			var hue: Color = p[5]
			for s in [-1.0, 1.0]:
				var w: Vector2 = side * s
				c.draw_colored_polygon(PackedVector2Array([at, at + ahead * 0.75 + w * 0.75, at + ahead * 0.45 + w * 1.15, at + w * 0.5]), Color(hue, 0.95 * shown))
				c.draw_colored_polygon(PackedVector2Array([at, at + w * 0.8, at - ahead * 0.6 + w * 0.7, at - ahead * 0.35 + w * 0.15]), Color(hue.darkened(0.22), 0.95 * shown))
			c.draw_line(at - ahead * 0.4, at + ahead * 0.5, Color(0.15, 0.08, 0.15, shown), 1.0)
		return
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
