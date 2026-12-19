extends RefCounted
## Unit and building stats. Combat numbers follow StarCraft II (Faster speed), so fights
## take about as long: a Marine kills another Marine in 8 shots (about 4.3 s one-on-one).
##
## Distances: 1 StarCraft distance unit = 26 px (Marine range 5 = 130 px). speed is in px/s,
## range in px (edge to edge), cooldown in seconds between attacks, time in seconds to train or build.
## armor is subtracted from every hit (a hit always does at least 0.5).

const PX := 26.0

const TYPES := {
	"worker": {"name": "Worker", "desc": "Gathers minerals and constructs buildings.",
		"hp": 45, "armor": 0, "damage": 5, "cooldown": 1.07, "range": 4, "speed": 102, "sight": 208,
		"radius": 9, "shape": "round", "barrel": [1.15, 0.45, 1],
		"cost": 50, "time": 12.0, "supply": 1, "key": "S"},
	"marine": {"name": "Marine", "desc": "Basic ranged infantry.",
		"hp": 45, "armor": 0, "damage": 6, "cooldown": 0.61, "range": 130, "speed": 82, "sight": 234,
		"radius": 9, "shape": "hex", "barrel": [1.9, 0.28, 1],
		"cost": 50, "time": 18.0, "supply": 1, "key": "A"},
}

## size is the footprint in map cells (40 px). supply is what the finished building provides.
const BUILDINGS := {
	"hq": {"name": "Command Center", "desc": "Trains Workers. Workers drop off minerals here.",
		"hp": 1500, "armor": 1, "size": 3, "cost": 400, "time": 71.0, "supply": 15, "sight": 286,
		"trains": ["worker"], "key": "C"},
	"depot": {"name": "Supply Depot", "desc": "Provides 8 supply.",
		"hp": 400, "armor": 1, "size": 1, "cost": 100, "time": 21.0, "supply": 8, "sight": 234,
		"trains": [], "key": "S"},
	"barracks": {"name": "Barracks", "desc": "Trains Marines.",
		"hp": 1000, "armor": 1, "size": 2, "cost": 150, "time": 46.0, "supply": 0, "sight": 234,
		"trains": ["marine"], "key": "B"},
}

const BUILD_ORDER := ["depot", "barracks", "hq"]  # order of the worker's build menu
const SUPPLY_MAX := 200


static func get_type(id: String) -> Dictionary:
	return TYPES[id]


static func get_building(id: String) -> Dictionary:
	return BUILDINGS[id]


static func dps(id: String) -> float:
	return TYPES[id].damage / TYPES[id].cooldown


## Damage one hit actually does after armor.
static func hit_damage(damage: float, armor: float) -> float:
	return maxf(damage - armor, 0.5)


## Draws a unit's body: dark rim, team-coloured shape, barrel(s) along `facing`.
## Shared by units on the map, the selection bar and the evolve panel.
static func draw_body(c: CanvasItem, id: String, at: Vector2, r: float, facing: Vector2, color: Color) -> void:
	var t: Dictionary = TYPES[id]
	var ang := facing.angle()
	var outer := _shape_points(t.shape, r, ang, at)
	var inner := _shape_points(t.shape, r - maxf(1.5, r * 0.25), ang, at)
	if outer.is_empty():
		c.draw_circle(at, r, color.darkened(0.55))
		c.draw_circle(at, r * 0.75, color)
	else:
		c.draw_colored_polygon(outer, color.darkened(0.55))
		c.draw_colored_polygon(inner, color)
	var b: Array = t.barrel  # [length (x r), width (x r), count]
	var w := maxf(2.0, r * b[1])
	var side := facing.orthogonal()
	for i in b[2]:
		var off: Vector2 = side * (0.0 if b[2] == 1 else (i - 0.5) * r * 0.7)
		c.draw_line(at + off + facing * r * 0.2, at + off + facing * r * b[0], color.lightened(0.6), w)


static func _shape_points(shape: String, r: float, ang: float, at: Vector2) -> PackedVector2Array:
	var pts := PackedVector2Array()
	match shape:
		"square":
			for k in 4:
				pts.append(Vector2.RIGHT.rotated(PI / 4.0 + k * TAU / 4.0) * r * 1.15)
		"diamond":
			pts = PackedVector2Array([Vector2(r * 1.25, 0), Vector2(0, r * 0.9), Vector2(-r * 1.1, 0), Vector2(0, -r * 0.9)])
		"arrow":
			pts = PackedVector2Array([Vector2(r * 1.3, 0), Vector2(-r * 0.9, r * 0.95), Vector2(-r * 0.45, 0), Vector2(-r * 0.9, -r * 0.95)])
		"octagon":
			for k in 8:
				pts.append(Vector2.RIGHT.rotated(PI / 8.0 + k * TAU / 8.0) * r * 1.05)
		"hex":
			for k in 6:
				pts.append(Vector2.RIGHT.rotated(k * TAU / 6.0) * r * 1.08)
		"spiky":
			for k in 12:
				pts.append(Vector2.RIGHT.rotated(k * TAU / 12.0) * r * (1.25 if k % 2 == 0 else 0.85))
		"kite":
			pts = PackedVector2Array([Vector2(r * 1.4, 0), Vector2(-r * 0.2, r * 0.85), Vector2(-r * 0.9, 0), Vector2(-r * 0.2, -r * 0.85)])
		_:
			return pts  # round
	for i in pts.size():
		pts[i] = at + pts[i].rotated(ang)
	return pts
