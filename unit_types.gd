extends RefCounted
## Unit and building stats. Combat numbers follow StarCraft II (Faster speed), so fights
## take about as long: an Archer kills another Archer in 8 shots (about 4.3 s one-on-one).
##
## Distances: 1 StarCraft distance unit = 26 px (Archer range 5 = 130 px). speed is in px/s,
## range in px (edge to edge), cooldown in seconds between attacks, time in seconds to train or build.
## armor is subtracted from every hit (a hit always does at least 0.5).

const PX := 26.0

const TYPES := {
	"worker": {"name": "Worker", "desc": "Gathers minerals and constructs buildings.",
		"hp": 45, "armor": 0, "damage": 5, "cooldown": 1.07, "range": 4, "speed": 102, "sight": 208,
		"radius": 9, "shape": "round", "barrel": [1.15, 0.45, 1],
		"sprite": "worker", "sprite_scale": 1.1,
		"walk": "worker_walk", "walk_frames": 8, "walk_stride": 1.305,
		## The pick swing doubles as the mining / building loop (one swing per attack_time).
		"attack": "worker_work", "attack_frames": 8, "attack_time": 1.07, "attack_hit": 0.45,
		"cost": 50, "time": 12.0, "supply": 1, "key": "S"},
	## shot_style "arrow" draws a flying arrow for shot_time seconds instead of an instant tracer.
	"archer": {"name": "Archer", "desc": "Ranged infantry. Looses arrows from afar.",
		"hp": 45, "armor": 0, "damage": 6, "cooldown": 0.61, "range": 130, "speed": 82, "sight": 234,
		"radius": 9, "shape": "hex", "barrel": [1.9, 0.28, 1],
		"sprite": "archer", "sprite_scale": 1.1, "muzzle": Vector3(0.76, -0.07, 0.33),
		"walk": "archer_walk", "walk_frames": 8, "walk_stride": 1.386,
		"attack": "archer_attack", "attack_frames": 6, "attack_time": 0.61,
		"shot_style": "arrow", "shot_time": 0.07, "attack_sound": "bow", "impact_sound": "arrow_hit",
		"cost": 50, "time": 18.0, "supply": 1, "key": "A"},
	"swordsman": {"name": "Swordsman", "desc": "A knight in plate with sword and shield. Tough and hits hard up close.",
		"hp": 110, "armor": 1, "damage": 14, "cooldown": 1.1, "range": 4, "speed": 96, "sight": 234,
		"radius": 10, "shape": "octagon", "barrel": [1.3, 0.45, 1], "sprite": "swordsman",
		"walk": "swordsman_walk", "walk_frames": 8, "walk_stride": 1.468,
		"attack": "swordsman_attack", "attack_frames": 12, "attack_time": 0.8, "attack_hit": 0.4167,
		"attack_sound": "sword",
		"cost": 100, "time": 24.0, "supply": 2, "key": "S"},
	## heal is hp per second; heal_range is edge to edge, like range.
	"cleric": {"name": "Cleric", "desc": "Heals wounded allies nearby with holy light. Cannot attack.",
		"hp": 60, "armor": 1, "damage": 0, "cooldown": 1.0, "range": 4, "speed": 82, "sight": 260,
		"heal": 9.0, "heal_range": 60, "heal_color": Color(1.0, 0.85, 0.4),
		"radius": 9, "shape": "round", "barrel": [1.0, 0.3, 1],
		"sprite": "cleric", "sprite_scale": 1.1, "muzzle": Vector3(0.52, -0.15, 0.45),
		"walk": "cleric_walk", "walk_frames": 8, "walk_stride": 1.2,
		"attack": "cleric_cast", "attack_frames": 6, "attack_time": 1.2,
		"cost": 75, "time": 20.0, "supply": 1, "key": "C"},
	## The glass cannon: slow and frail, but his orbs hit hard and Starfall wrecks clumps.
	## hover: floats above the ground (drawn lifted and bobbing over a shadow).
	## shot_style "orb": a slow homing orb; its damage lands when the orb does.
	## cast: the animation for his ability, cast_frames over cast_time seconds; the spell is
	## released cast_hit of the way in.
	"mage": {"name": "Mage", "desc": "A floating wizard. Slow and frail, but his arcane orbs hit hard. Starfall (F): three waves of stars rain on every foe in an area.",
		"hp": 40, "armor": 0, "damage": 16, "cooldown": 1.7, "range": 150, "speed": 70, "sight": 260,
		"radius": 9, "shape": "round", "barrel": [1.2, 0.3, 1],
		"requires": "tower",
		"sprite": "mage", "sprite_scale": 1.1, "muzzle": Vector3(1.1, 0.19, 0.85), "hover": true,
		"walk": "mage_walk", "walk_frames": 8, "walk_stride": 4.2,
		"attack": "mage_attack", "attack_frames": 6, "attack_time": 0.7, "attack_hit": 0.4,
		"cast": "mage_cast", "cast_frames": 8, "cast_time": 0.9, "cast_hit": 0.75,
		"shot_style": "orb", "shot_time": 0.38, "attack_sound": "arcane_bolt", "impact_sound": "arcane_hit",
		"ability": "starfall",
		"cost": 125, "time": 28.0, "supply": 2, "key": "M"},
	## The heavy: a great fire salamander from the Bestiary. Slow, big and hard to kill, it spits
	## gobs of fire. shot_style "fire": the gob arcs to the target and lands after shot_time,
	## doing damage to it and setting it and any foe within splash px of it alight: burning units
	## take burn_dps for burn_time seconds (armor doesn't help; a new hit restarts the burn).
	## The Bestiary's Draconic Aspect gives it wings: it flies (see Unit.flying).
	"salamander": {"name": "Salamander", "desc": "A great fire lizard. Slow, huge and hard to kill; spits fire that sets foes alight.",
		"hp": 300, "armor": 2, "damage": 17, "cooldown": 1.6, "range": 110, "speed": 70, "sight": 250,
		"radius": 14, "shape": "round", "barrel": [1.2, 0.4, 1], "requires": "tower",
		"sprite": "salamander", "sprite_scale": 1.0, "muzzle": Vector3(0.95, 0.0, 0.42),
		"walk": "salamander_walk", "walk_frames": 8, "walk_stride": 1.5,
		"attack": "salamander_attack", "attack_frames": 6, "attack_time": 0.75, "attack_hit": 0.5,
		"shot_style": "fire", "shot_time": 0.32, "splash": 28.0, "burn_dps": 5.0, "burn_time": 4.0,
		"attack_sound": "fire_spit", "impact_sound": "fire_hit",
		"cost": 250, "time": 40.0, "supply": 4, "key": "S"},
	## Light cavalry from the Bestiary: the fastest unit, a sabre that cuts deep into anything
	## without armor (unarmored_bonus: extra damage, as a fraction, against units with 0 armor:
	## Archers, Mages, Workers), but no tougher than a Swordsman.
	"horseman": {"name": "Horseman", "desc": "Fast light cavalry. Its sabre does double damage to unarmored units.",
		"hp": 120, "armor": 1, "damage": 10, "cooldown": 1.0, "range": 6, "speed": 150, "sight": 260,
		"unarmored_bonus": 1.0,
		"radius": 12, "shape": "round", "barrel": [1.3, 0.4, 1],
		"sprite": "horseman", "sprite_scale": 1.05,
		"walk": "horseman_walk", "walk_frames": 8, "walk_stride": 2.6,
		"attack": "horseman_attack", "attack_frames": 6, "attack_time": 0.6, "attack_hit": 0.4,
		"attack_sound": "sword",
		"cost": 125, "time": 26.0, "supply": 2, "key": "H"},
	## The most powerful thing on the field, and the only unit nobody trains: three Mages who
	## know the Forbidden Rite give their lives to call it up (main.gd start_rite). A towering
	## cloaked demon wreathed in arcane fire. Slow, but each blow is a smash: the strike lands
	## on its target and every ground foe within smash px of it takes the full damage too.
	## aura: drawn with arcane energy swirling around it. building_bonus: extra damage to
	## structures, as a fraction (3.0 = +300%). phasing: walks through other units and they
	## through it (terrain and buildings still block it).
	"baloth": {"name": "Baloth", "desc": "A towering demon summoned by the Forbidden Rite. Slow, all but unstoppable; every blow smashes the ground around its foe.",
		"hp": 800, "armor": 3, "damage": 32, "cooldown": 2.0, "range": 26, "speed": 50, "sight": 300,
		"smash": 48.0, "aura": true, "building_bonus": 3.0, "phasing": true,
		"radius": 12, "shape": "round", "barrel": [1.3, 0.5, 1],
		"sprite": "baloth", "sprite_scale": 1.2,
		"walk": "baloth_walk", "walk_frames": 8, "walk_stride": 1.15,
		"attack": "baloth_attack", "attack_frames": 8, "attack_time": 1.1, "attack_hit": 0.55,
		"attack_sound": "baloth_smash",
		"cost": 375, "time": 5.0, "supply": 6, "key": ""},
}

## The Forbidden Rite: three Mages stand in a ring RITE_RING px around its centre, channel for
## RITE_TIME seconds, and die; a Baloth rises where they stood.
const RITE_TIME := 5.0
const RITE_RING := 30.0
const RITE_COLOR := Color(0.75, 0.2, 1.0)

## Activated abilities. range is how far from the caster's centre the spell can be aimed;
## radius is the area hit. damage is the total, split over `waves` strikes wave_gap seconds
## apart; the first lands on enemy units (not buildings) delay seconds after the rune circle
## appears, so a quick player can pull units out, and units that get out between waves take
## less. cooldown is per caster.
const ABILITIES := {
	"starfall": {"name": "Starfall", "key": "F", "range": 190.0, "radius": 70.0, "damage": 33.75,
		"waves": 3, "wave_gap": 1.2, "delay": 1.0, "cooldown": 18.0, "color": Color(0.62, 0.42, 1.0)},
}

## size is the footprint in map cells (Terrain.CELL px). supply is what the finished building provides.
## requires (here and on unit types) names a building that must be finished first.
const BUILDINGS := {
	"hq": {"name": "Command Center", "desc": "Trains Workers. Workers drop off minerals here.",
		"hp": 1500, "armor": 1, "size": 3, "cost": 400, "time": 71.0, "supply": 15, "sight": 286,
		"trains": ["worker"], "key": "C"},
	"depot": {"name": "Supply Depot", "desc": "Provides 8 supply.",
		"hp": 400, "armor": 1, "size": 1, "cost": 100, "time": 21.0, "supply": 8, "sight": 234,
		"trains": [], "key": "S"},
	"barracks": {"name": "Barracks", "desc": "Trains Archers, Swordsmen, Clerics and Mages.",
		"hp": 1000, "armor": 1, "size": 2, "cost": 150, "time": 46.0, "supply": 0, "sight": 234,
		"trains": ["archer", "swordsman", "cleric", "mage"], "key": "B"},
	"armory": {"name": "Armory", "desc": "Smiths and armorers. Researches upgrades for Swordsmen, Clerics and Archers.",
		"hp": 750, "armor": 1, "size": 2, "cost": 150, "time": 46.0, "supply": 0, "sight": 234,
		"trains": [], "researches": ["tower_shield", "blessed_silver", "deadly_shot"], "key": "A", "requires": "barracks"},
	## A building with damage / cooldown / range shoots at enemies like a unit (building.gd
	## _defend); its arrows leave muzzle_height px above the footprint centre, shot_time to fly.
	"watchtower": {"name": "Watchtower", "desc": "Base defense. Archers on its platform shoot at enemies in range.",
		"hp": 400, "armor": 1, "size": 1, "cost": 125, "time": 35.0, "supply": 0, "sight": 300,
		"trains": [], "key": "T", "requires": "barracks",
		"damage": 12, "cooldown": 1.0, "range": 180, "shot_time": 0.12, "muzzle_height": 40.0},
	"tower": {"name": "Wizard's Tower", "desc": "Where the arcane is studied. Barracks can train Mages once one stands.",
		"hp": 750, "armor": 1, "size": 2, "cost": 150, "time": 50.0, "supply": 0, "sight": 260,
		"trains": [], "researches": ["forbidden_rite"], "key": "W", "requires": "barracks"},
	"bestiary": {"name": "Bestiary", "desc": "Stables, pens and a fire pit. Trains Horsemen, and Salamanders once there's a Wizard's Tower; researches Draconic Aspect.",
		"hp": 1000, "armor": 1, "size": 3, "cost": 200, "time": 55.0, "supply": 0, "sight": 260,
		"trains": ["horseman", "salamander"], "researches": ["draconic_aspect"], "key": "E", "requires": "barracks"},
}

## Sprite sheets rendered by art/blender (see art/blender/common.py): SPRITE_DIRS facings in a
## SPRITE_COLS-wide grid of SPRITE_FRAME px frames, seen from SPRITE_ELEVATION degrees up.
## One frame spans SPRITE_WORLD Blender units; a unit's radius r draws as 0.5 Blender units, so a
## frame is drawn r * 2 * SPRITE_WORLD px wide (times the type's sprite_scale, if any). muzzle is the gun tip in Blender units:
## Vector3(forward, to the right, height above the frame centre).
const SPRITE_DIRS := 16
const SPRITE_COLS := 4
const SPRITE_FRAME := 128
const SPRITE_WORLD := 3.2
const SPRITE_ELEVATION := 55.0
const _SQUASH := 0.8191520  # sin(SPRITE_ELEVATION): ground distances toward the camera look shorter
const _LIFT := 0.5735764    # cos(SPRITE_ELEVATION): heights look shorter

## Animations (art/blender render_animation) are sheets with one row per facing and one column
## per frame: "walk" (walk_frames; walk_stride is the ground one cycle covers, in Blender units,
## so it plays by distance walked and the feet don't slide) and "attack" (attack_frames played
## over attack_time seconds; for healers it loops while healing). attack_hit is how far into the
## attack the blow lands (default 0): the part before it, the wind-up, plays as the cooldown
## runs out, so the blade connects on the hit frame.
static var _sheets := {}  # sprite name -> [colour, team, flash] textures

const BUILD_ORDER := ["depot", "barracks", "hq", "tower", "armory", "watchtower", "bestiary"]

## Research (Armory, Bestiary): each improves one unit type, once per player, for its units
## already out and all to come. Units with an upgrade are drawn from their <sprite>_up sheets
## (art/blender <unit>.py --upgraded): a tower shield, silver trim and a halo, a crimson-bound
## bow, dragon wings.
##   hp: added health. heal_targets / heal_factor: heals this many allies at once, each at this
##   fraction of the rate. unarmored_bonus: extra damage (fraction) against units with 0 armor.
##   flying: the unit takes to the air (Unit.flying).
const UPGRADES := {
	"tower_shield": {"name": "Tower Shield", "effect": "Swordsmen carry great tower shields: +30 health.",
		"unit": "swordsman", "hp": 30, "cost": 100, "time": 60.0, "key": "T"},
	"blessed_silver": {"name": "Blessed Silver", "effect": "Clerics heal two allies at once, each at 75% of the rate.",
		"unit": "cleric", "heal_targets": 2, "heal_factor": 0.75, "cost": 150, "time": 70.0, "key": "B"},
	"deadly_shot": {"name": "Deadly Shot", "effect": "Archers' arrows do 25% more damage to unarmored units.",
		"unit": "archer", "unarmored_bonus": 0.25, "cost": 125, "time": 60.0, "key": "D"},
	## visual false: no new look for the unit (the Mage stays as he is).
	"forbidden_rite": {"name": "Forbidden Rite", "effect": "Three Mages together can perform the Rite (R): they channel for 5 s and give their lives to summon a Baloth.",
		"unit": "mage", "visual": false, "cost": 250, "time": 90.0, "key": "R"},
	"draconic_aspect": {"name": "Draconic Aspect", "effect": "Salamanders grow wings and fly: over cliffs, forest and armies, out of reach of swords.",
		"unit": "salamander", "flying": true, "cost": 200, "time": 80.0, "key": "D"},
}
const UPGRADE_VARIANT := "_up"  # order of the worker's build menu
const SUPPLY_MAX := 200


static func get_type(id: String) -> Dictionary:
	return TYPES[id]


static func get_building(id: String) -> Dictionary:
	return BUILDINGS[id]


static func is_upgrade(id: String) -> bool:
	return UPGRADES.has(id)


## A building's queue holds unit types and upgrades: their name, cost and time.
static func item(id: String) -> Dictionary:
	return UPGRADES[id] if UPGRADES.has(id) else TYPES[id]


static func dps(id: String) -> float:
	return TYPES[id].damage / TYPES[id].cooldown


static func is_healer(id: String) -> bool:
	return TYPES[id].get("heal", 0.0) > 0.0


## Damage one hit actually does after armor.
static func hit_damage(damage: float, armor: float) -> float:
	return maxf(damage - armor, 0.5)


## Draws a unit's body facing `facing`: its rendered sprite if it has one, otherwise a dark rim,
## team-coloured shape and barrel(s). flash (0..1) whitens it, for the hit flash. anim names an
## animation ("walk", "attack") to draw at `phase` (0..1); empty draws the standing pose.
## variant ("" or UPGRADE_VARIANT) picks the upgraded sheets: "archer_walk" -> "archer_up_walk".
## Shared by units on the map, the selection bar and the command card.
static func draw_body(c: CanvasItem, id: String, at: Vector2, r: float, facing: Vector2, color: Color, flash := 0.0, anim := "", phase := 0.0, variant := "") -> void:
	var t: Dictionary = TYPES[id]
	if t.has("sprite"):
		var size: float = r * t.get("sprite_scale", 1.0)
		var sprite: String = t.sprite
		if anim != "" and t.has(anim):
			var frames: int = t[anim + "_frames"]
			var f := clampi(int(phase * frames), 0, frames - 1)
			var dir := sprite_frame(facing)
			var src := Rect2(f * SPRITE_FRAME, dir * SPRITE_FRAME, SPRITE_FRAME, SPRITE_FRAME)
			var sheet: String = t[anim]
			_draw_sprite(c, sheet if variant == "" else sprite + variant + sheet.substr(sprite.length()), at, size, src, color, flash)
		else:
			var i := sprite_frame(facing)
			var src := Rect2((i % SPRITE_COLS) * SPRITE_FRAME, (i / SPRITE_COLS) * SPRITE_FRAME, SPRITE_FRAME, SPRITE_FRAME)
			_draw_sprite(c, sprite + variant, at, size, src, color, flash)
		return
	color = color.lerp(Color(Color.WHITE, color.a), flash)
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


static func _draw_sprite(c: CanvasItem, sprite: String, at: Vector2, r: float, src: Rect2, color: Color, flash: float) -> void:
	if not _sheets.has(sprite):
		var base := "res://assets/units/" + sprite
		_sheets[sprite] = [load(base + ".png"), load(base + "_team.png"), load(base + "_flash.png")]
	var tex: Array = _sheets[sprite]
	var size := r * 2.0 * SPRITE_WORLD
	var dst := Rect2(at - Vector2.ONE * size * 0.5, Vector2.ONE * size)
	c.draw_texture_rect_region(tex[0], dst, src, Color(1, 1, 1, color.a))
	# The armour is rendered grey; the team layer laid over it carries the team colour.
	c.draw_texture_rect_region(tex[1], dst, src, Color(color.r * 1.3, color.g * 1.3, color.b * 1.3, color.a))
	if flash > 0.0:
		c.draw_texture_rect_region(tex[2], dst, src, Color(1, 1, 1, flash * color.a))


## Pixels of ground a unit of this type covers in one walk cycle at radius r (0 if it has none).
static func walk_stride_px(id: String, r: float) -> float:
	var t: Dictionary = TYPES[id]
	if not t.has("walk"):
		return 0.0
	return float(t.walk_stride) * r * 2.0 * t.get("sprite_scale", 1.0)


## The sheet frame for a facing on screen. Frames are evenly spaced around the ground, which the
## tilted camera squashes vertically, so undo the squash before picking.
static func sprite_frame(facing: Vector2) -> int:
	var ground := atan2(facing.y / _SQUASH, facing.x)
	return wrapi(roundi(ground / TAU * SPRITE_DIRS), 0, SPRITE_DIRS)


## Where shots leave a unit drawn at radius r facing `facing`, relative to its centre.
static func muzzle_offset(id: String, r: float, facing: Vector2) -> Vector2:
	var t: Dictionary = TYPES[id]
	if not t.has("muzzle"):
		return facing * r * float(t.barrel[0])
	var ang := sprite_frame(facing) * TAU / SPRITE_DIRS  # match the gun in the frame drawn
	var fwd := Vector2.from_angle(ang)
	var right := fwd.orthogonal() * -1.0
	var m: Vector3 = t.muzzle
	var g := fwd * m.x + right * m.y
	return Vector2(g.x, g.y * _SQUASH - m.z * _LIFT) * r * 2.0 * t.get("sprite_scale", 1.0)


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
