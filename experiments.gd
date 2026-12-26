extends RefCounted
## Things being tried out. Each can be switched on or off by itself in the main menu (menu.gd), and is remembered
## between games (user://experiments.cfg). With one off, the game's exactly as it would be if it had never been written.
##
## Most of what an experiment does to the rules is a change to the live tables in unit_types.gd, made here just before a
## match starts (apply()). What needs code of its own asks `Experiments.on("...")`.
##
## To test: `-- --exp=none`, `-- --exp=all`, or `-- --exp=hart,essence`: only those, and nothing's remembered.

const UnitTypes = preload("res://unit_types.gd")
const FILE := "user://experiments.cfg"

## In the order the menu shows them.
const LIST := [
	{"id": "hart", "name": "The Hart's Herd", "desc": "The White Hart walks with your army, sends ghosts of himself charging through the enemy, and shelters whoever he leaps to. He fades when he'd hide somebody."},
	{"id": "essence", "name": "Essence", "desc": "A second resource, drawn by workers from a pool at every base. It refills at its own pace. Stronger units and upgrades cost some, and fewer minerals."},
	{"id": "grass", "name": "Tall Grass", "desc": "Anyone on foot in it is hidden until a foe on the ground comes close, or until they strike. A shut eye shows over yours while they're hidden."},
	{"id": "river", "name": "The River", "desc": "A shallow river between the corners of the map. Wading it is slow; the fords, where the roads cross, aren't. Floaters and flyers don't care."},
	{"id": "veterans", "name": "Veterans", "desc": "Three kills: Blooded. Seven: a name of their own. Fifteen: a Legend. Each step they hit harder and last longer, and you'll hear when they fall."},
	{"id": "chronicle", "name": "The Chronicle", "desc": "At the end of a match, how it went: both armies from start to finish, the great battle, and the names worth remembering."},
]

## Put away for now: not in the menu, and never on, except by name to test (`-- --exp=outrider`). To bring one
## back, move its line up into LIST. (midtier.gd has what they do.)
const SHELF := [
	{"id": "outrider", "name": "Outrider", "desc": "Human, from the Barracks once there's an Armory. A rider who throws javelins without pulling up. Whoever he hits takes a fifth more from your side."},
	{"id": "saint", "name": "Stone Saint", "desc": "Human, from the Reliquary. A walking statue. It kneels and raises a dome that arrows, bolts and cannonballs can't come in through, until it's taken too many."},
	{"id": "lodestone", "name": "Lodestone", "desc": "Human, from the Wizard's Tower. A floating stone that drags a crowd into a heap and hurts armour worst. Follow it with a Tempest."},
]


## What costs Essence, and how much. Half as much comes off its price in minerals.
const ESSENCE := {
	"TYPES": {"mage": 50, "golem": 100, "seraphim": 100, "bear": 50, "saint": 50, "lodestone": 50,
		"centaur": 25, "tender": 50, "gryphon": 100, "hart": 200, "treant": 75,
		"souldrinker": 25, "gorewheel": 50, "engine": 75, "salamander": 75, "broodmother": 75, "hellpriest": 50, "wildfire": 25},
	"BUILDINGS": {"vigil": 150, "treantseed": 75},
	"UPGRADES": {"tower_shield": 25, "deadly_shot": 50, "blessed_silver": 50, "blink": 75, "forbidden_rite": 100, "draconic_aspect": 75,
		"bloodmoon": 50, "briarthorn": 50, "moonwings": 50, "verdant": 50, "wildfervor": 75, "mossguard": 50, "swiftmoss": 50,
		"ironbark": 75, "rabidfangs": 25, "infernal_pact": 100},
}


static var _off := {}
static var _only = null     # from the command line: just these
static var _read := false


static func on(id: String) -> bool:
	_load()
	if _only != null:
		return _only.has(id)
	return not _off.has(id) and LIST.any(func(e): return e.id == id)


static func turn(id: String, to: bool) -> void:
	_load()
	if to:
		_off.erase(id)
	else:
		_off[id] = true
	var c := ConfigFile.new()
	for e in LIST:
		c.set_value("on", e.id, not _off.has(e.id))
	c.save(FILE)


static func _load() -> void:
	if _read:
		return
	_read = true
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--exp="):
			var what := arg.get_slice("=", 1)
			_only = LIST.map(func(e): return e.id) if what == "all" else Array(what.split(",", false))
	var c := ConfigFile.new()
	if c.load(FILE) == OK:
		for e in LIST:
			if not c.get_value("on", e.id, true):
				_off[e.id] = true


## Before a match: the tables as they are, changed by whatever's switched on.
static func apply() -> void:
	UnitTypes.reset()
	if on("hart"):
		_hart()
	for new in [["outrider", "barracks"], ["saint", "reliquary"], ["lodestone", "tower"]]:
		if on(new[0]):
			UnitTypes.BUILDINGS[new[1]].trains.append(new[0])
	if on("essence"):
		_essence()


static func _hart() -> void:
	var t: Dictionary = UnitTypes.TYPES.hart
	t.erase("smash")
	t.merge({"herd": {"length": 300.0, "speed": 430.0, "reach": 17.0, "slow": 0.35, "slow_time": 1.6}, "shot_style": "herd",
			"damage": 24, "cooldown": 2.4, "range": 230, "building_bonus": 0.0, "sprite_scale": 1.8,
			"desc": "The oldest thing in the wood. He doesn't fight: he stands with those who do, and ghosts of him come out of the dark and run the enemy down, hurting and slowing everyone in their path, trees or no trees. Moonleap (D): over anything, to where he's needed; your own near where he lands are veiled in moonlight and take half damage, and foes are thrown back. Wildwood (F): a thicket springs up that only your side can pass."}, true)
	UnitTypes.ABILITIES.moonleap.merge({"damage": 0.0, "hold": 0.7, "veil": 5.0, "veil_radius": 125.0, "veil_share": 0.5}, true)


static func _essence() -> void:
	for table in [[UnitTypes.TYPES, ESSENCE.TYPES], [UnitTypes.BUILDINGS, ESSENCE.BUILDINGS], [UnitTypes.UPGRADES, ESSENCE.UPGRADES]]:
		for id in table[1]:
			if table[0].has(id):
				table[0][id].essence = table[1][id]
				table[0][id].cost -= table[1][id] / 2
