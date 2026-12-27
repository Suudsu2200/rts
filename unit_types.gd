extends RefCounted
## Unit and building stats. Combat numbers follow StarCraft II (Faster speed), so fights
## take about as long: an Archer kills another Archer in 8 shots (about 4.3 s one-on-one).
##
## Distances: 1 StarCraft distance unit = 26 px (Archer range 5 = 130 px). speed is in px/s,
## range in px (edge to edge), cooldown in seconds between attacks, time in seconds to train or build.
## armor is subtracted from every hit (a hit always does at least 0.5).

const PX := 26.0

## What the game reads: live copies of the tables below, which the experiments switched on (experiments.gd) may change
## before a match starts. With none on they're exactly the same.
static var TYPES: Dictionary = TYPES_BASE.duplicate(true)
static var RACES: Dictionary = RACES_BASE.duplicate(true)
static var ABILITIES: Dictionary = ABILITIES_BASE.duplicate(true)
static var BUILDINGS: Dictionary = BUILDINGS_BASE.duplicate(true)
static var UPGRADES: Dictionary = UPGRADES_BASE.duplicate(true)


static func reset() -> void:
	TYPES = TYPES_BASE.duplicate(true)
	RACES = RACES_BASE.duplicate(true)
	ABILITIES = ABILITIES_BASE.duplicate(true)
	BUILDINGS = BUILDINGS_BASE.duplicate(true)
	UPGRADES = UPGRADES_BASE.duplicate(true)


const TYPES_BASE := {
	"worker": {"name": "Worker", "desc": "Gathers minerals and constructs buildings.", "worker": true,
		"hp": 45, "armor": 0, "damage": 5, "cooldown": 1.07, "range": 4, "speed": 102, "sight": 208,
		"radius": 9, "shape": "round", "barrel": [1.15, 0.45, 1],
		"sprite": "worker", "sprite_scale": 1.1,
		"death": "worker_death", "death_frames": 9,
		"walk": "worker_walk", "walk_frames": 8, "walk_stride": 1.305,
		## The pick swing doubles as the mining / building loop (one swing per attack_time).
		"attack": "worker_work", "attack_frames": 12, "attack_time": 1.07, "attack_hit": 0.45,
		"cost": 50, "time": 12.0, "supply": 1, "key": "W"},
	## shot_style "arrow" draws a flying arrow for shot_time seconds instead of an instant tracer.
	"archer": {"name": "Archer", "desc": "Ranged infantry. Looses arrows from afar.",
		"hp": 72, "armor": 0, "damage": 9, "cooldown": 0.99, "range": 130, "speed": 82, "sight": 234,
		"radius": 10, "shape": "hex", "barrel": [1.9, 0.28, 1],
		"sprite": "archer", "sprite_scale": 1.1, "rim": true, "muzzle": Vector3(0.76, -0.07, 0.33),
		"walk": "archer_walk", "walk_frames": 12, "walk_stride": 1.895,
		"attack": "archer_attack", "attack_frames": 12, "attack_time": 0.99,
		"hold_after": 0.2,  # s after each arrow that he stays where he is, letting it go, before he can run (unit.gd _loosing)
		"draw": 0.3,  # s he has to stand still, drawing, before each arrow: he can run between shots, but not all the way (unit.gd)
		"death": "archer_death", "death_frames": 8,
		"shot_style": "arrow", "shot_time": 0.07, "attack_sound": "bow", "impact_sound": "arrow_hit",
		"cost": 90, "time": 30.0, "supply": 1, "key": "A", "paragon": "paragon_archer"},
	"swordsman": {"name": "Swordsman", "desc": "A knight in plate with sword and shield. Tough and hits hard up close.",
		"hp": 135, "armor": 1, "damage": 17, "cooldown": 1.1, "range": 4, "speed": 96, "sight": 234,
		## Room for his shoulders: men in a line stand most of a body apart, so each can be made out (rim: with a dark edge
		## drawn round him, against whoever's behind).
		"radius": 13.5, "shape": "octagon", "barrel": [1.06, 0.37, 1], "sprite": "swordsman", "sprite_scale": 0.76, "rim": true,
		"walk": "swordsman_walk", "walk_frames": 12, "walk_stride": 2.2,  # (drawn for 1.91: his feet slip a little, sooner than patter)
		"death": "swordsman_death", "death_frames": 9,
		"attack": "swordsman_attack", "attack_frames": 12, "attack_time": 0.8, "attack_hit": 0.4167,
		"attack2": "swordsman_attack2", "attack2_frames": 12, "attack3": "swordsman_attack3", "attack3_frames": 12,  # one after another
		"attack_sound": "sword",
		"cost": 140, "time": 35.0, "supply": 2, "key": "S",
		"paragon": "paragon_swordsman"},  # what he gets up as if he takes the crown at an Argent Vigil (paragon.gd)
	## Never trained: a Swordsman who has been crowned. was: whose upgrades he still has. cleave: how much of a blow lands on
	## everyone else within cleave_reach px and cleave_angle radians either side of the way he's facing. cost: only for
	## weighing up armies.
	"paragon_swordsman": {"name": "Paragon Swordsman", "desc": "A Swordsman who took the crown at the Argent Vigil. Every cut lands on everyone in front of him, and throws them. Lead the Charge (F): he and every soldier near him go for the spot together, faster than they've ever moved. There's only ever one Paragon; when he falls, the Vigil starts lighting its fires again.",
		"crowned": true, "was": "swordsman", "look": 1.08,
		"hp": 680, "armor": 3, "damage": 46, "cooldown": 1.55, "range": 12, "speed": 90, "sight": 300,
		"cleave": 0.8, "cleave_reach": 38.0, "cleave_angle": 1.3, "building_bonus": 0.5,
		"radius": 14, "shape": "octagon", "barrel": [1.3, 0.45, 1],
		"sprite": "paragon_swordsman", "sprite_scale": 1.59, "span": 3.9, "frame_px": 256, "portrait_scale": 1.0,
		"walk": "paragon_swordsman_walk", "walk_frames": 12, "walk_stride": 3.0,
		"death": "paragon_swordsman_death", "death_frames": 18,
		"attack": "paragon_swordsman_attack", "attack_frames": 12, "attack_time": 0.95, "attack_hit": 0.4167,
		"cast": "paragon_swordsman_cast", "cast_frames": 12, "cast_time": 1.15, "cast_hit": 0.74,
		"attack_sound": "paragon_blow", "ability": "lead",
		"cost": 900, "time": 30.0, "supply": 7, "key": "P"},
	## (paragon_feats.gd has these three.) pierce: px his arrows go on past whoever they hit; pierce_share: how much of the
	## damage everyone else on the line takes.
	"paragon_archer": {"name": "Paragon Archer", "desc": "An Archer who took the crown at the Argent Vigil. His arrows are light, and don't stop at the first one they hit. Dawnshot (F): one long draw, and everything on the line is gone. There's only ever one Paragon; when he falls, the Vigil starts lighting its fires again.",
		"crowned": true, "was": "archer", "look": 1.08,
		"hp": 440, "armor": 1, "damage": 42, "cooldown": 1.4, "range": 185, "speed": 86, "sight": 330,
		"pierce": 110.0, "pierce_share": 0.75,
		"radius": 12, "shape": "octagon", "barrel": [1.9, 0.28, 1],
		"sprite": "paragon_archer", "sprite_scale": 1.83, "span": 3.9, "frame_px": 256, "portrait_scale": 1.0, "muzzle": Vector3(1.04, -0.1, 0.45),
		"walk": "paragon_archer_walk", "walk_frames": 12, "walk_stride": 3.4,
		"death": "paragon_archer_death", "death_frames": 16,
		"attack": "paragon_archer_attack", "attack_frames": 7, "attack_time": 1.0,
		"cast": "paragon_archer_cast", "cast_frames": 16, "cast_time": 2.2, "cast_hit": 0.72,
		"shot_style": "light", "shot_time": 0.05, "attack_sound": "paragon_shot", "impact_sound": "paragon_shot_hit", "ability": "dawnshot",
		"cost": 900, "time": 30.0, "supply": 6, "key": "P"},
	## burst_share of his damage goes to everyone within burst_reach px of whoever his star hit.
	"paragon_mage": {"name": "Paragon Mage", "desc": "A Mage who took the crown at the Argent Vigil. Worlds go round him, and what he throws are stars: they burst. Fallen Star (F): he takes hold of a real one, and pulls it down. There's only ever one Paragon; when he falls, the Vigil starts lighting its fires again.",
		"crowned": true, "was": "mage", "look": 1.16, "blinks": true,
		"hp": 400, "armor": 1, "damage": 56, "cooldown": 2.1, "range": 175, "speed": 78, "sight": 320,
		"burst_reach": 44.0, "burst_share": 0.7,
		"radius": 12, "shape": "round", "barrel": [1.2, 0.3, 1],
		"sprite": "paragon_mage", "sprite_scale": 1.78, "span": 3.9, "frame_px": 256, "portrait_scale": 1.0, "muzzle": Vector3(1.5, 0.26, 1.16),
		"walk": "paragon_mage_walk", "walk_frames": 12, "walk_stride": 5.0,
		"death": "paragon_mage_death", "death_frames": 16,
		"attack": "paragon_mage_attack", "attack_frames": 10, "attack_time": 0.9, "attack_hit": 0.4,
		"cast": "paragon_mage_cast", "cast_frames": 16, "cast_time": 2.0, "cast_hit": 0.62,
		"shot_style": "orb", "shot_look": "star", "shot_time": 0.42, "attack_sound": "star_thrown", "impact_sound": "star_bursts", "ability": "fallen_star",
		"cost": 900, "time": 30.0, "supply": 7, "key": "P"},
	## tends: how many she mends besides the one she's turned to. smite: what the light does for her.
	"paragon_cleric": {"name": "Paragon Cleric", "desc": "A Cleric who took the crown at the Argent Vigil. She mends four at once, and never lifts a hand to anyone; the light comes down on whoever gets near her. Hold the Vigil (F): for a few seconds nobody of hers can die. There's only ever one Paragon; when she falls, the Vigil starts lighting its fires again.",
		"crowned": true, "was": "cleric", "look": 1.16,
		"hp": 480, "armor": 2, "damage": 0, "cooldown": 1.0, "range": 4, "speed": 84, "sight": 320,
		"heal": 14.0, "heal_range": 100, "heal_color": Color(0.66, 0.8, 1.0), "tends": 3,
		"smite": 40.0, "smite_every": 2.2, "smite_range": 135.0, "smite_reach": 28.0,
		"radius": 12, "shape": "round", "barrel": [1.0, 0.3, 1],
		"sprite": "paragon_cleric", "sprite_scale": 1.91, "span": 4.2, "frame_px": 256, "portrait_scale": 1.0, "muzzle": Vector3(0.7, -0.2, 0.6),
		"walk": "paragon_cleric_walk", "walk_frames": 12, "walk_stride": 5.0,
		"death": "paragon_cleric_death", "death_frames": 18,
		"attack": "paragon_cleric_heal", "attack_frames": 12, "attack_time": 1.7,
		"cast": "paragon_cleric_cast", "cast_frames": 16, "cast_time": 2.4, "cast_hit": 0.28,
		"ability": "hold_vigil",
		"cost": 900, "time": 30.0, "supply": 6, "key": "P"},
	## heal is hp per second; heal_range is edge to edge, like range.
	"cleric": {"name": "Cleric", "desc": "Heals wounded allies nearby with holy light. Cannot attack.",
		"hp": 75, "armor": 1, "damage": 0, "cooldown": 1.0, "range": 4, "speed": 82, "sight": 260,
		"heal": 9.0, "heal_range": 60, "heal_color": Color(1.0, 0.85, 0.4),
		"radius": 10, "shape": "round", "barrel": [1.0, 0.3, 1],
		"sprite": "cleric", "sprite_scale": 1.1, "muzzle": Vector3(0.52, -0.15, 0.45),
		"death": "cleric_death", "death_frames": 12,
		"walk": "cleric_walk", "walk_frames": 8, "walk_stride": 1.2,
		"attack": "cleric_cast", "attack_frames": 10, "attack_time": 1.2,
		"cost": 105, "time": 29.0, "supply": 1, "key": "C", "paragon": "paragon_cleric"},
	## The glass cannon: slow and frail, but his orbs hit hard and Starfall wrecks clumps.
	## hover: floats above the ground (drawn lifted and bobbing over a shadow).
	## shot_style "orb": a slow homing orb; its damage lands when the orb does.
	## cast: the animation for his ability, cast_frames over cast_time seconds; the spell is
	## released cast_hit of the way in.
	"mage": {"name": "Mage", "desc": "A floating wizard. Slow and frail, but his arcane orbs hit hard. Starfall (F): three waves of stars rain on every foe in an area.",
		"hp": 52, "armor": 0, "damage": 16, "cooldown": 1.7, "range": 150, "speed": 70, "sight": 260,
		"radius": 10, "shape": "round", "barrel": [1.2, 0.3, 1],
		"sprite": "mage", "sprite_scale": 1.1, "muzzle": Vector3(1.1, 0.19, 0.85), "hover": true,
		"death": "mage_death", "death_frames": 12,
		"walk": "mage_walk", "walk_frames": 8, "walk_stride": 4.2,
		"attack": "mage_attack", "attack_frames": 10, "attack_time": 0.7, "attack_hit": 0.4,
		"cast": "mage_cast", "cast_frames": 10, "cast_time": 0.9, "cast_hit": 0.75,
		"shot_style": "orb", "shot_time": 0.38, "attack_sound": "arcane_bolt", "impact_sound": "arcane_hit",
		"ability": "starfall", "blinks": true, "paragon": "paragon_mage",
		"cost": 230, "time": 33.0, "supply": 2, "key": "A"},
	## The answer to a Cleric's prayers. seraph.gd has its Descend ("dive" is the sheet it plays by hand).
	"seraphim": {"name": "Seraphim", "desc": "Six wings, silver plate with only light inside it, and a sword that burns. Flies, and cuts down whatever it meets in the air or on the ground. Descend (D): from a long way off it comes down on a spot like a thrown spear, and stuns everyone there. It doesn't get its wings back: it fights on from the ground, and its sword throws silver fire.",
		"flies": true, "hits_air": true, "requires": "armory",
		"hp": 300, "armor": 2, "damage": 22, "cooldown": 1.4, "range": 14, "speed": 108, "sight": 300,
		"radius": 10, "shape": "round", "barrel": [1.3, 0.4, 1],
		"sprite": "seraphim", "sprite_scale": 2.0, "span": 4.7, "frame_px": 256, "portrait_scale": 0.8,
		"walk": "seraphim_walk", "walk_frames": 12, "walk_stride": 5.0,
		"death": "seraphim_death", "death_frames": 32, "death_dirs": 8,
		"attack": "seraphim_attack", "attack_frames": 10, "attack2": "seraphim_attack2", "attack2_frames": 10, "attack_time": 0.9, "attack_hit": 0.45,
		"dive": "seraphim_dive", "dive_frames": 22, "cast_time": 0.1, "cast_hit": 0.5,
		"attack_sound": "seraph_cut", "ability": "descend", "becomes": "descended",
		"cost": 300, "time": 48.0, "supply": 4, "key": "S"},
	## Never trained: what a Seraphim is once it's come down (seraph.gd). Its fire bursts on whoever it hits (burst_reach, burst_share:
	## paragon_feats.gd star_burst). by_hand: px within which it's the sword that does it, and there's no fire (not at flyers).
	"descended": {"name": "Descended", "desc": "A Seraphim that came down, and gave up its wings to do it. There's fire where they were. It fights on foot, and cuts down whatever it can reach. At anything further off, or in the air, its sword throws holy fire.",
		"hits_air": true,
		"hp": 300, "armor": 3, "damage": 24, "cooldown": 1.5, "range": 115, "speed": 78, "sight": 290,
		"burst_reach": 26.0, "burst_share": 0.5, "by_hand": 24.0, "by_hand_sound": "seraph_cut",
		"radius": 10, "shape": "round", "barrel": [1.3, 0.4, 1],
		"sprite": "descended", "sprite_scale": 2.0, "span": 4.7, "frame_px": 256, "portrait_scale": 1.1, "muzzle": Vector3(1.9, 0.0, 0.6),
		"walk": "descended_walk", "walk_frames": 10, "walk_stride": 1.9,
		"death": "descended_death", "death_frames": 52, "death_dirs": 8,
		"attack": "descended_attack", "attack_frames": 10, "attack2": "descended_attack2", "attack2_frames": 10, "attack_time": 0.9, "attack_hit": 0.45,
		"shot_style": "orb", "shot_look": "holyfire", "shot_time": 0.26, "attack_sound": "holy_fire", "impact_sound": "holy_fire_hit",
		"cost": 300, "time": 48.0, "supply": 4, "key": "S"},
	## The heavy: a great fire salamander out of the Abyssals' Warren. Slow, big and hard to kill, it breathes
	## fire. shot_style "breath": a stream that pours for breath_time s in breath_pulses pulses, adding
	## up to its damage, on its target and (at half) on foes in the way; all of them catch fire: burning
	## units take burn_dps for burn_time seconds (armor doesn't help; a new hit restarts the burn).
	## fireborn: it can't be set alight.
	## hellfire_dps: what the ground its Firewake leaves burning does (fire_beast.gd has the rules).
	## The Warren's Draconic Aspect gives it wings: it flies (see Unit.flying).
	"salamander": {"race": "abyssal", "name": "Salamander", "desc": "A furnace with legs. Slow, huge and hard to kill; breathes a stream of fire that burns everything in its way. Firewake (F): it surges forward and leaves the ground burning behind it.",
		"hp": 300, "armor": 2, "damage": 17, "cooldown": 1.6, "range": 110, "speed": 70, "sight": 250,
		"radius": 14, "shape": "round", "barrel": [1.2, 0.4, 1], "requires": "works",
		"sprite": "salamander", "sprite_scale": 1.0, "frame_px": 256, "muzzle": Vector3(0.95, 0.0, 0.42),
		"death": "salamander_death", "death_frames": 10,
		"walk": "salamander_walk", "walk_frames": 10, "walk_stride": 1.5,
		"attack": "salamander_attack", "attack_frames": 10, "attack_time": 1.0, "attack_hit": 0.0,
		"shot_style": "breath", "breath_time": 0.8, "breath_pulses": 4, "breath_width": 15.0, "burn_dps": 5.0, "burn_time": 4.0,
		"fireborn": true, "hellfire_dps": 10.0,
		"attack_sound": "fire_breath", "ability": "firewake",
		"cost": 250, "time": 40.0, "supply": 4, "key": "S"},
	## A hunting hawk the size of a man, from the Bestiary: the fastest thing the Humans have, and nothing to it but speed.
	## Its first strike after charge_time s of flying flat out does charge_bonus more (the stoop: "dive" is the sheet for it).
	"grey_hawk": {"name": "Grey Hawk", "desc": "A great grey hunting hawk with steel on its talons. Very fast, and frail. Fights in the air or down onto the ground; given a run at something, it stoops, and that first strike hits far harder.",
		"flies": true, "hits_air": true,
		"hp": 95, "armor": 0, "damage": 10, "cooldown": 0.9, "range": 10, "speed": 158, "sight": 300,
		"charge_bonus": 1.5, "charge_time": 0.8,
		"radius": 7.5, "shape": "round", "barrel": [1.3, 0.4, 1],
		"sprite": "grey_hawk", "sprite_scale": 1.18, "span": 3.7, "frame_px": 256, "portrait_scale": 0.85,
		"walk": "grey_hawk_walk", "walk_frames": 12, "walk_stride": 5.5,
		"death": "grey_hawk_death", "death_frames": 12,
		"attack": "grey_hawk_attack", "attack_frames": 9, "attack_time": 0.55, "attack_hit": 0.45,
		"dive": "grey_hawk_dive", "dive_frames": 4,
		"attack_sound": "hawk_rake",
		"cost": 110, "time": 22.0, "supply": 2, "key": "G"},
	## The most powerful thing on the field, and the only unit nobody trains: three Mages who
	## know the Forbidden Rite give their lives to call it up (main.gd start_rite). A towering
	## horned demon in black iron, fire in its eyes and the void behind its ribs. Slow, but its
	## claws tear the air itself open: every ground foe within smash px of the one it strikes takes
	## the full damage too. attack2: the same blow with its other claw. How it moves and sounds is
	## in unit_feel.gd, the rips it leaves in baloth_fx.gd.
	## aura: drawn with arcane energy swirling around it. building_bonus: extra damage to
	## structures, as a fraction (3.0 = +300%). phasing: walks through other units and they
	## through it (terrain and buildings still block it).
	"baloth": {"race": "abyssal", "name": "Baloth", "desc": "A towering demon, summoned when three Hellpriests sworn to the Infernal Pact give their lives. Slow, all but unstoppable; its claws rip open the void itself, rending every foe around the one it strikes.",
		"hp": 800, "armor": 3, "damage": 32, "cooldown": 2.0, "range": 26, "speed": 58, "sight": 300,
		"smash": 48.0, "aura": true, "building_bonus": 3.0, "phasing": true,
		"radius": 12, "shape": "round", "barrel": [1.3, 0.5, 1],
		"sprite": "baloth", "sprite_scale": 1.2, "frame_px": 256,
		"walk": "baloth_walk", "walk_frames": 8, "walk_stride": 1.15,
		"attack": "baloth_attack", "attack_frames": 9, "attack_time": 1.0, "attack_hit": 0.45,
		"attack2": "baloth_attack2", "attack2_frames": 9, "death": "baloth_death", "death_frames": 9,
		"attack_sound": "baloth_rend",
		"cost": 375, "time": 5.0, "supply": 6, "key": ""},

	# --- The Faedrel (docs/faedrel.md) ------------------------------------------------------
	## race: which race fields it (types without one are Human). worker: mines and plants.
	"mycolid": {"name": "Mycolid", "desc": "A fungus-folk worker. Gathers minerals and plants seeds that grow into buildings on their own.",
		"race": "faedrel", "worker": true,
		"hp": 40, "armor": 0, "damage": 4, "cooldown": 1.0, "range": 4, "speed": 100, "sight": 208,
		"radius": 9, "shape": "round", "barrel": [1.0, 0.45, 1],
		"sprite": "mycolid", "sprite_scale": 1.15, "frame_px": 256,
		"death": "mycolid_death", "death_frames": 9,
		"walk": "mycolid_walk", "walk_frames": 8, "walk_stride": 0.685,
		"attack": "mycolid_work", "attack_frames": 12, "attack_time": 1.0, "attack_hit": 0.45,
		"attack_sound": "squelch",
		"cost": 50, "time": 12.0, "supply": 1, "key": "C"},
	## pack: Pack Hunt, +pack damage (fraction) for each other unit of its type within pack_range
	## px, up to pack_max.
	"wolf": {"name": "Dire Wolf", "desc": "A fast, shaggy pack hunter. Pack Hunt: +15% damage for each other Dire Wolf close by (up to +45%).",
		"race": "faedrel",
		"hp": 75, "armor": 0, "damage": 8, "cooldown": 0.8, "range": 6, "speed": 140, "sight": 260,
		"pack": 0.15, "pack_range": 90.0, "pack_max": 0.45,
		"radius": 11, "shape": "round", "barrel": [1.3, 0.4, 1],
		"sprite": "wolf", "sprite_scale": 1.0,
		"walk": "wolf_walk", "walk_frames": 12, "walk_stride": 2.86,
		"attack": "wolf_attack", "attack_frames": 8, "attack_time": 0.55, "attack_hit": 0.45,
		"death": "wolf_death", "death_frames": 8,
		"attack_sound": "wolf_maul",
		"cost": 75, "time": 20.0, "supply": 1, "key": "D"},
	## slow / slow_time: each hit slows the target by this fraction for slow_time seconds.
	"dryad": {"name": "Dryad", "desc": "A willowy spirit of living wood. Her thorn spears slow what they hit. Entangle (D): roots burst up and hold every foe in an area.",
		"race": "faedrel",
		"hp": 80, "armor": 0, "damage": 10, "cooldown": 1.1, "range": 140, "speed": 86, "sight": 260,
		"slow": 0.3, "slow_time": 1.2,
		"radius": 9, "shape": "round", "barrel": [1.6, 0.25, 1],
		"sprite": "dryad", "sprite_scale": 1.1, "muzzle": Vector3(0.5, 0.1, 0.5),
		"death": "dryad_death", "death_frames": 12,
		"walk": "dryad_walk", "walk_frames": 8, "walk_stride": 1.467,
		"attack": "dryad_attack", "attack_frames": 9, "attack_time": 0.7, "attack_hit": 0.45,
		"cast": "dryad_cast", "cast_frames": 8, "cast_time": 0.8, "cast_hit": 0.6,
		"shot_style": "thorn", "shot_time": 0.16, "attack_sound": "thorn_throw", "impact_sound": "thorn_hit",
		"ability": "entangle",
		"cost": 90, "time": 24.0, "supply": 2, "key": "D"},
	## flies: in the air from birth (Unit.flying). bounce: after its bolt lands it leaps to the
	## nearest other foe within bounce_range px for this fraction of the damage, `bounces` times.
	"fae": {"name": "Fae", "desc": "A tiny fairy on dragonfly wings. Flies over everything; her bolts of light bounce to a second foe.",
		"race": "faedrel", "flies": true,
		"hp": 40, "armor": 0, "damage": 6, "cooldown": 0.7, "range": 110, "speed": 125, "sight": 260,
		"bounce": 0.5, "bounces": 1, "bounce_range": 70.0,
		"radius": 7, "shape": "round", "barrel": [1.2, 0.3, 1],
		"sprite": "fae", "sprite_scale": 1.45, "muzzle": Vector3(0.45, 0.08, 0.1),
		"death": "fae_death", "death_frames": 10,
		"walk": "fae_walk", "walk_frames": 8, "walk_stride": 1.0,
		"attack": "fae_attack", "attack_frames": 6, "attack_time": 0.5, "attack_hit": 0.5,
		"shot_style": "orb", "shot_look": "fae", "shot_time": 0.22, "shot_color": Color(0.55, 1.0, 0.7),
		"attack_sound": "fae_bolt", "impact_sound": "fae_hit",
		"cost": 75, "time": 20.0, "supply": 1, "key": "F"},
	## scout: it can't attack at all (an attack order just sends it there, and it never picks a
	## fight); it's for seeing.
	"wisp": {"name": "Wisp", "desc": "A will-o'-the-wisp. A scout: it can't attack, but it flies, it's the fastest thing on the field and it sees a long way.",
		"race": "faedrel", "flies": true, "scout": true,
		"hp": 30, "armor": 0, "damage": 0, "cooldown": 1.0, "range": 4, "speed": 170, "sight": 330,
		"radius": 7, "shape": "round", "barrel": [1.0, 0.4, 1],
		"sprite": "wisp", "sprite_scale": 1.35,
		"death": "wisp_death", "death_frames": 10,
		"walk": "wisp_walk", "walk_frames": 8, "walk_stride": 1.0,
		"cost": 25, "time": 12.0, "supply": 1, "key": "W"},
	## sweep: each blow sweeps an arc in front of it, hitting every ground foe within sweep px of
	## its edge and sweep_angle radians either side of its target (past its flanks), full damage.
	## windup: seconds it rears back before each blow lands. A type with one is heavy: it moves,
	## strikes, walks and falls with weight (unit.gd _heavy_motion, treefolk_fx.gd).
	"treant": {"name": "Treefolk", "desc": "A walking oak. Huge and hard to kill; tears buildings apart. It stamps, and the roots that burst up sweep a wide arc, hitting every foe in front of it and at its sides. Root (F): sinks its roots in to stand fast, +3 armor and regrowing 10 health a second, and spreads the Bloom 110 px round it.",
		"race": "faedrel", "root_bloom": 110.0,
		"hp": 420, "armor": 2, "damage": 34, "cooldown": 1.9, "range": 10, "speed": 66, "sight": 260,
		"sweep": 32.0, "sweep_angle": 1.95,
		"building_bonus": 1.0,
		"radius": 15, "shape": "round", "barrel": [1.3, 0.5, 1], "requires": "ancient",
		"sprite": "treant", "sprite_scale": 1.294, "span": 3.6, "frame_px": 256, "portrait_scale": 1.12,
		"walk": "treant_walk", "walk_frames": 8, "walk_stride": 1.244,
		"death": "treant_death", "death_frames": 10,
		"attack": "treant_attack", "attack_frames": 10, "attack_time": 1.1, "attack_hit": 0.55,
		"attack_sound": "treant_smash", "windup": 0.45, "ability": "root",
		"cost": 275, "time": 42.0, "supply": 4, "key": "T"},
	## A forest centaur with a long spear. armored_bonus: extra damage (fraction) to units with
	## armor 1 or more. impale / impale_max: each thrust also hits up to impale_max ground foes
	## in line behind its target, within impale px of it (main.gd impale).
	## charge_bonus: extra damage (fraction of its base damage) its first blow does to its target if
	## it has been running flat out for charge_time s (unit.gd is_charging).
	## death: a drawn fall, played once when it dies (unit_feel.gd).
	"centaur": {"name": "Centaur", "desc": "A wild forest centaur with a long leaf-bladed spear: the Faedrel's heavy line-breaker. Where Dire Wolves are a fast, frail pack that tears into the lightly armored, the Centaur is a slow-hitting wall of muscle that breaks armored lines. Its spear reaches past the front rank, does +50% damage to armored units, a blow struck at the end of a gallop does double damage, and each thrust Impales: it drives on through its target to strike up to two foes in line behind it.",
		"race": "faedrel",
		"hp": 240, "armor": 2, "damage": 16, "cooldown": 1.3, "range": 22, "speed": 110, "sight": 270,
		"armored_bonus": 0.5, "impale": 60.0, "impale_max": 2, "charge_bonus": 1.0, "charge_time": 0.8,
		"radius": 13, "shape": "round", "barrel": [1.4, 0.4, 1],
		"sprite": "centaur", "sprite_scale": 1.53, "frame_px": 256, "portrait_scale": 1.2,
		"walk": "centaur_walk", "walk_frames": 8, "walk_stride": 1.87,
		"death": "centaur_death", "death_frames": 9,
		"attack": "centaur_attack", "attack_frames": 9, "attack_time": 0.7, "attack_hit": 0.45,
		"attack_sound": "spear",
		"cost": 175, "time": 32.0, "supply": 3, "key": "C"},
	## bloom_aura: carries the Bloom with it, this many px round it (main.gd on_bloom): its
	## side's units heal and hasten there, and seeds can be planted at its feet.
	"tender": {"name": "Grove Tender", "desc": "An old druid who carries the Bloom with it: the moss spreads wherever it walks, so the Moonwell's blessings follow your army and seeds (Treefolk too) can be planted at its feet. Throws glowing seeds.",
		"race": "faedrel", "bloom_aura": 110.0,
		"hp": 130, "armor": 0, "damage": 14, "cooldown": 1.5, "range": 160, "speed": 78, "sight": 280,
		"radius": 10, "shape": "round", "barrel": [1.5, 0.3, 1],
		"sprite": "tender", "sprite_scale": 1.25, "frame_px": 256, "portrait_scale": 0.85, "muzzle": Vector3(1.0, 0.12, 1.2),
		"death": "tender_death", "death_frames": 11,
		"walk": "tender_walk", "walk_frames": 8, "walk_stride": 1.337,
		"attack": "tender_attack", "attack_frames": 9, "attack_time": 0.8, "attack_hit": 0.5,
		"shot_style": "orb", "shot_look": "seed", "shot_time": 0.26, "shot_color": Color(0.45, 1.0, 0.7),
		"attack_sound": "seed_throw", "impact_sound": "seed_burst",
		"cost": 150, "time": 30.0, "supply": 2, "key": "T"},
	## A great eagle-lion. Flies from birth, big and quick, rakes ground and air alike; Battle
	## Screech stuns every foe in a cone in front of it.
	"gryphon": {"name": "Gryphon", "desc": "An eagle-lion. Flies, fast on the wing, and rakes foes on the ground or in the air. Battle Screech (S): a deafening cry that stuns every foe in a cone in front of it.",
		"race": "faedrel", "flies": true, "hits_air": true,
		"hp": 280, "armor": 1, "damage": 16, "cooldown": 1.3, "range": 14, "speed": 126, "sight": 300,
		"radius": 8.5, "shape": "round", "barrel": [1.3, 0.5, 1],
		"sprite": "gryphon", "sprite_scale": 1.64, "frame_px": 256, "portrait_scale": 0.55,
		"death": "gryphon_death", "death_frames": 10,
		"walk": "gryphon_walk", "walk_frames": 12, "walk_stride": 0.76,
		"attack": "gryphon_attack", "attack_frames": 9, "attack_time": 0.6, "attack_hit": 0.45,
		"cast": "gryphon_cast", "cast_frames": 8, "cast_time": 0.7, "cast_hit": 0.45,
		"attack_sound": "gryphon_rake", "ability": "screech",
		"cost": 300, "time": 50.0, "supply": 4, "key": "G"},
	## The Faedrel's greatest: hart.gd has what he does, and blossom.gd the blossom that comes out on the Elder Ancient that's
	## calling him. once: a building only ever trains one. smash: his antlers catch every ground foe within that many px of
	## the one he's after. bloom_aura: the Bloom goes where he goes. He walks through the crowd (phasing).
	"hart": {"name": "White Hart", "desc": "The oldest thing in the wood. While he's on his way, the Elder Ancient that called him comes into blossom, for anyone to see; each Ancient can only ever call him once. He carries the Bloom with him, and his antlers clear a path. Moonleap (D): over anything, throwing back whoever he lands among and rooting your foes. Wildwood (F): a thicket springs up that only your side can pass.",
		"race": "faedrel", "once": true, "bloom_aura": 120.0, "no_air": true, "phasing": true,
		"hp": 540, "armor": 2, "damage": 34, "cooldown": 1.7, "range": 22, "speed": 84, "sight": 320,
		"smash": 40.0, "building_bonus": 0.5,
		"radius": 13, "shape": "round", "barrel": [1.4, 0.4, 1],
		"sprite": "hart", "sprite_scale": 2.100, "span": 6.0, "frame_px": 256, "portrait_scale": 0.75,
		"death": "hart_death", "death_frames": 16,
		"walk": "hart_walk", "walk_frames": 12, "walk_stride": 1.75,
		"attack": "hart_attack", "attack_frames": 9, "attack_time": 0.9, "attack_hit": 0.4,
		"leap": "hart_leap", "leap_frames": 8, "call": "hart_call", "call_frames": 10, "cast_time": 0.2, "cast_hit": 0.5,
		"attack_sound": "hart_rake", "ability": "moonleap",
		"cost": 600, "time": 110.0, "supply": 8, "key": "W"},
	# --- The Abyssal Horde (docs/abyssal.md): goblins, shades and vermin under demon overlords.
	"drudge": {"name": "Drudge Goblin", "desc": "A goblin slave. Gathers minerals, and is thrown into the pit to summon each new building.",
		"race": "abyssal", "worker": true,
		"hp": 40, "armor": 0, "damage": 5, "cooldown": 1.07, "range": 4, "speed": 104, "sight": 208,
		"radius": 8, "shape": "round", "barrel": [1.0, 0.45, 1],
		"sprite": "drudge", "sprite_scale": 1.3, "frame_px": 256,
		"death": "drudge_death", "death_frames": 9,
		"walk": "drudge_walk", "walk_frames": 8, "walk_stride": 0.587,
		"attack": "drudge_work", "attack_frames": 12, "attack_time": 1.07, "attack_hit": 0.45,
		"attack_sound": "clank",
		"cost": 40, "time": 10.0, "supply": 1, "key": "D"},
	## batch: how many come out per training. supply is each one's, so a litter takes supply * batch.
	"gnawer": {"name": "Gnawer", "desc": "A plague rat that died and wasn't allowed to stop. Come three to a litter, fast and frail. 1 supply each.",
		"race": "abyssal", "batch": 3,
		"hp": 35, "armor": 0, "damage": 6, "cooldown": 0.8, "range": 4, "speed": 125, "sight": 200,
		"radius": 7, "shape": "round", "barrel": [1.0, 0.4, 1],
		"sprite": "gnawer", "sprite_scale": 1.75,
		"death": "gnawer_death", "death_frames": 9,
		"walk": "gnawer_walk", "walk_frames": 8, "walk_stride": 1.0,
		"attack": "gnawer_attack", "attack_frames": 6, "attack_time": 0.5, "attack_hit": 0.5,
		"attack_sound": "gnaw",
		"cost": 75, "time": 20.0, "supply": 1, "key": "G"},
	## soul_drink: heals this much whenever any unit, friend or foe, dies within soul_range px of
	## it (main.gd _drink_souls).
	"souldrinker": {"name": "Souldrinker", "desc": "A gaunt, long-clawed demon that feeds on the dying. Whenever a unit falls near it, friend or foe, it drinks the soul and heals 14 health.",
		"race": "abyssal", "soul_drink": 14.0, "soul_range": 150.0,
		"hp": 230, "armor": 1, "damage": 15, "cooldown": 1.0, "range": 10, "speed": 90, "sight": 250,
		"radius": 11, "shape": "round", "barrel": [1.2, 0.4, 1],
		"sprite": "souldrinker", "sprite_scale": 1.25, "frame_px": 256,
		"walk": "souldrinker_walk", "walk_frames": 8, "walk_stride": 1.1,
		"leap": "souldrinker_leap", "leap_frames": 5,
		"death": "souldrinker_death", "death_frames": 12,
		"attack": "souldrinker_attack", "attack_frames": 9, "attack2": "souldrinker_attack2", "attack2_frames": 9, "attack_time": 0.6, "attack_hit": 0.5,
		"attack_sound": "soul_claw",
		"cost": 125, "time": 26.0, "supply": 2, "key": "S"},
	## Infernal Engine. ability "anchor": it can only shoot while anchored, and can't move then
	## (ABILITIES.anchor). shot_style "fireball": a slow, high-arcing fireball (shot_time s in the
	## air) that comes down where its target stood, blasting every ground foe within splash px
	## (full damage at the centre, half at the edge; buildings take building_bonus more) and
	## leaving hellfire there for hellfire_time s that burns foes in it for hellfire_dps.
	## no_air: it can't shoot at flyers.
	"engine": {"name": "Infernal Engine", "desc": "A demon-forged catapult on spiked wheels. Slow, clumsy and fragile, and it can only shoot once anchored (F), which pins it in place. Anchored, it hurls a huge fireball a long way that blasts everything where it lands and leaves the ground burning for 4 s. It can't shoot anything right up close, nor flyers.",
		"race": "abyssal", "ability": "anchor", "no_air": true,
		"hp": 230, "armor": 1, "damage": 60, "cooldown": 5.2, "range": 460, "min_range": 130, "speed": 46, "sight": 300,
		"building_bonus": 0.5,
		"radius": 16, "shape": "square", "barrel": [1.4, 0.5, 1],
		"sprite": "engine", "sprite_scale": 1.445, "span": 3.7, "frame_px": 256, "portrait_scale": 0.95, "muzzle": Vector3(-0.35, 0.0, 1.2),
		"death": "engine_death", "death_frames": 10, "death2": "engine_death2", "death2_frames": 10,
		"walk": "engine_walk", "walk_frames": 8, "walk_stride": 1.038,
		"setup": "engine_deploy", "setup_frames": 10,  # from travelling to anchored; backwards, the other way
		"attack": "engine_attack", "attack_frames": 14, "attack_time": 1.0, "attack_hit": 0.0,
		"shot_style": "fireball", "shot_time": 1.9, "splash": 55.0,
		"hellfire_radius": 42.0, "hellfire_time": 4.0, "hellfire_dps": 9.0,
		"attack_sound": "engine_launch", "impact_sound": "engine_impact",
		"cost": 300, "time": 45.0, "supply": 4, "key": "E"},
	## storm: it has no sprite sheet, and is drawn by tempest_fx.gd. (Its id is what it was before it was a storm: a golem.)
	## It strikes with lightning, dragged across `sweep` px of ground in sweep_time s, that hurts every ground foe within `reach`
	## of where it touches (storm_lash.gd). raise: s it takes to gather first.
	"golem": {"name": "Arcane Tempest", "desc": "A storm the wizards raised indoors and had to let out. A small black cloud gathers by its head, and the lightning out of that whips across the ground, through its target and everyone beside him. The wider they're standing the better. Flies, slowly, and stops to strike. Can't hit other flyers.",
		"race": "human", "flies": true, "no_air": true,
		"hp": 240, "armor": 3, "damage": 26, "cooldown": 2.6, "range": 220, "speed": 56, "sight": 270,
		"building_bonus": 0.5,
		"radius": 16, "shape": "square", "barrel": [1.2, 0.5, 1],
		"storm": true, "sprite": "golem", "sprite_scale": 1.3, "frame_px": 256, "portrait_scale": 0.66, "portrait_drop": 0.85, "muzzle": Vector3(0.85, 0.12, 1.4),
		"death": "golem_death", "death_frames": 18,
		"walk": "golem_walk", "walk_frames": 8, "walk_stride": 0.8,
		"attack": "golem_attack", "attack_frames": 12, "attack_time": 1.6, "attack_hit": 0.5,
		"shot_style": "lash", "sweep": 130.0, "sweep_time": 0.4, "raise": 0.35, "reach": 18.0,
		"attack_sound": "storm_lash",
		"cost": 275, "time": 44.0, "supply": 4, "key": "T"},
	## These three are only trained while they're switched on (experiments.gd); midtier.gd has what they do.
	## rides: he throws on the move. mark, mark_time: how much more whoever he hits is hurt by his side, and for how long.
	"outrider": {"name": "Outrider", "desc": "A javelin man on a fast horse. He throws at the gallop: tell him where to go, and he'll throw at whoever he passes without pulling up. Whoever he hits carries his pennon for a few seconds, and everyone on your side hurts them a fifth more.",
		"race": "human", "rides": true, "mark": 0.2, "mark_time": 5.0, "javelin": true,
		"hp": 95, "armor": 0, "damage": 13, "cooldown": 1.5, "range": 108, "speed": 132, "sight": 260,
		"radius": 12, "shape": "round", "barrel": [1.3, 0.4, 1],
		"sprite": "outrider", "sprite_scale": 1.05, "frame_px": 256, "muzzle": Vector3(0.6, -0.3, 1.5),
		"death": "outrider_death", "death_frames": 9,
		"walk": "outrider_walk", "walk_frames": 12, "walk_stride": 2.6,
		"ride": "outrider_ride", "ride_frames": 12,
		"attack": "outrider_attack", "attack_frames": 9, "attack_time": 0.6, "attack_hit": 0.4,
		"shot_style": "arrow", "shot_time": 0.16, "attack_sound": "thorn_throw", "impact_sound": "arrow_hit",
		"cost": 125, "time": 27.0, "supply": 2, "key": "R", "requires": "armory"},
	"saint": {"name": "Stone Saint", "desc": "A statue off the front of the Reliquary, got down and gone to war. Aegis (F): it kneels, and a dome of light goes up round it that no arrow, bolt or cannonball comes in through, until it's taken too many. It doesn't stop anybody walking in; nor lightning, nor breath, nor magic.",
		"race": "human",
		"hp": 240, "armor": 4, "damage": 16, "cooldown": 1.9, "range": 8, "speed": 58, "sight": 230,
		"radius": 14, "shape": "square", "barrel": [1.2, 0.5, 1],
		"sprite": "saint", "sprite_scale": 1.12, "frame_px": 256, "portrait_scale": 0.95,
		"death": "saint_death", "death_frames": 8,
		"walk": "saint_walk", "walk_frames": 8, "walk_stride": 1.5,
		"plant": "saint_plant", "plant_frames": 6,
		"attack": "saint_attack", "attack_frames": 7, "attack_time": 0.9, "attack_hit": 0.45,
		"attack_sound": "golem_step", "ability": "aegis",
		"cost": 200, "time": 36.0, "supply": 3, "key": "D"},
	## pull: everyone within radius px of the middle of them is dragged up to `by` px toward it, and hurt per_armor more for each point of armour.
	"lodestone": {"name": "Lodestone", "desc": "A standing stone the wizards woke up. It drags whoever's round its target into a heap, and the more iron they're wearing the more it hurts: there's nothing better against armour, and nothing better to do just before a Tempest's lightning comes across. It can't touch what flies, or shift what's very big.",
		"race": "human", "no_air": true, "pull": {"radius": 82.0, "by": 58.0, "per_armor": 6.0},
		"hp": 150, "armor": 2, "damage": 8, "cooldown": 4.2, "range": 185, "speed": 62, "sight": 250,
		"radius": 12, "shape": "square", "barrel": [1.2, 0.5, 1],
		"sprite": "lodestone", "sprite_scale": 1.2, "frame_px": 256, "portrait_scale": 0.95, "hover": true,
		"death": "lodestone_death", "death_frames": 8,
		"attack": "lodestone_attack", "attack_frames": 8, "attack_time": 1.3, "attack_hit": 0.5,
		"shot_style": "haul", "attack_sound": "storm_gather",
		"cost": 175, "time": 34.0, "supply": 2, "key": "D"},
	## guard, guard_radius: how much of what hurts his comrades within that many px he takes himself (bulwark.gd).
	"bear": {"name": "Bulwark Bear", "desc": "A great brown bear in a knight's plate, and a wall that's fond of you. Whoever fights beside him has a third of their hurt taken by him, on a hide much thicker than theirs. Stand Fast (F): he rears up and roars, and for 6 s it's half, for everyone round about. Slow, and not much of a killer; put him where it's worst. Can't hit flyers.",
		"race": "human",
		"hp": 380, "armor": 3, "damage": 18, "cooldown": 1.7, "range": 8, "speed": 76, "sight": 250,
		"guard": 0.33, "guard_radius": 46.0,
		"radius": 15, "shape": "round", "barrel": [1.2, 0.5, 1],
		"sprite": "bear", "sprite_scale": 1.15, "frame_px": 256, "portrait_scale": 1.0,
		"death": "bear_death", "death_frames": 11,
		"walk": "bear_walk", "walk_frames": 8, "walk_stride": 0.72,
		"roar": "bear_roar", "roar_frames": 10,
		"attack": "bear_attack", "attack_frames": 9, "attack_time": 0.8, "attack_hit": 0.45,
		"attack_sound": "bear_swipe", "ability": "stand_fast",
		"cost": 225, "time": 36.0, "supply": 4, "key": "B"},
	## air_bonus: extra damage (fraction) against flyers.
	"imp": {"name": "Drudge Imp", "desc": "A small, winged, delighted thing with a handful of fire. The Horde's only flyer, and what it sends up after other people's: it does half as much damage again to anything in the air. A good hit from anybody will swat it.",
		"race": "abyssal", "flies": true,
		"hp": 48, "armor": 0, "damage": 8, "cooldown": 1.0, "range": 115, "speed": 122, "sight": 260,
		"air_bonus": 0.5,
		"radius": 7, "shape": "round", "barrel": [1.2, 0.3, 1],
		"sprite": "imp", "sprite_scale": 1.6, "frame_px": 256, "portrait_scale": 0.9, "muzzle": Vector3(0.45, 0.1, 0.0),
		"death": "imp_death", "death_frames": 10,
		"walk": "imp_walk", "walk_frames": 8, "walk_stride": 1.0,
		"attack": "imp_attack", "attack_frames": 9, "attack_time": 0.6, "attack_hit": 0.5,
		"shot_style": "orb", "shot_look": "flame", "shot_time": 0.24, "shot_color": Color(1.0, 0.45, 0.1),
		"attack_sound": "imp_throw", "impact_sound": "wildfire_hit",
		"cost": 75, "time": 18.0, "supply": 1, "key": "D"},
	## overrun: a blow struck at a run (charge_bonus, charge_time) doesn't stop it. It rolls on over its target
	## for overrun_time s at overrun_speed times its pace, for `overrun` damage to every ground foe it crosses
	## (war_wheel.gd).
	"gorewheel": {"name": "Gorewheel", "desc": "A spiked iron roller with a fire in it and a goblin on top. Give it a run-up and it goes straight over whoever it hits and on through everyone behind them, then comes round again. It can't stop once it's going, and a wall will do it no good. Boxed in, it can only grind. Can't touch flyers.",
		"race": "abyssal",
		"hp": 220, "armor": 2, "damage": 20, "cooldown": 1.6, "range": 6, "speed": 128, "sight": 250,
		"charge_bonus": 0.75, "charge_time": 0.5, "overrun": 16.0, "overrun_time": 0.55, "overrun_speed": 1.45,
		"radius": 13, "shape": "round", "barrel": [1.2, 0.5, 1],
		"sprite": "gorewheel", "sprite_scale": 1.3, "frame_px": 256, "portrait_scale": 0.8,
		"death": "gorewheel_death", "death_frames": 12,
		"walk": "gorewheel_walk", "walk_frames": 8, "walk_stride": 1.1,
		"attack": "gorewheel_attack", "attack_frames": 9, "attack_time": 0.7, "attack_hit": 0.45,
		"attack_sound": "wheel_hit",
		"cost": 200, "time": 34.0, "supply": 3, "key": "G"},
	## stoke: attack speed (fraction) gained with each throw, up to bound_fire.gd HOTTEST. rush: when it would
	## die (or on Unchain) its irons burst instead, for `shrapnel` damage within shrapnel_radius, and it runs loose:
	## rush_hp health, rush_time seconds, rush_speed times as fast, at the nearest enemy unit. Reaching it, it goes
	## up for blast damage within blast_radius, and blast_stoke more for each step it was stoked; killed on the way,
	## it just gutters out.
	"wildfire": {"name": "Wildfire", "desc": "A fire elemental that the Works keeps to stoke its forges, lent out in its irons, padlocked, dragging a ball. Each handful of fire it throws makes it hotter, and faster. It won't die in chains: beaten down, or told to (D), it bursts them, and for 3 s it's loose, running at the nearest foe to go up with it. The hotter it was, the worse for them.",
		"race": "abyssal", "ability": "immolate",
		"hp": 130, "armor": 1, "damage": 12, "cooldown": 1.5, "range": 130, "speed": 76, "sight": 250,
		"stoke": 0.12, "shrapnel": 12.0, "shrapnel_radius": 38.0,
		"radius": 9, "shape": "round", "barrel": [1.0, 0.4, 1],
		"sprite": "wildfire", "sprite_scale": 1.55, "frame_px": 256, "portrait_scale": 0.8, "muzzle": Vector3(0.6, 0.1, 0.95), "hover": true,
		"death": "wildfire_death", "death_frames": 9,
		"walk": "wildfire_walk", "walk_frames": 8, "walk_stride": 0.0,
		"free": "wildfire_free", "free_frames": 8,
		"attack": "wildfire_attack", "attack_frames": 9, "attack_time": 0.7, "attack_hit": 0.5,
		"shot_style": "orb", "shot_look": "flame", "shot_time": 0.25, "shot_color": Color(1.0, 0.5, 0.1),
		"attack_sound": "wildfire_throw", "impact_sound": "wildfire_hit",
		"rush_hp": 60.0, "rush_time": 3.0, "rush_speed": 2.3, "blast": 32.0, "blast_stoke": 6.0, "blast_radius": 60.0,
		"cost": 150, "time": 28.0, "supply": 2, "key": "W"},
	## infest: its spit festers in what it hits for this many seconds; anything (but a minion)
	## that dies festering bursts into infest_count of infest_spawn for the Broodmother's side.
	"broodmother": {"name": "Broodmother", "desc": "A bloated spider-thing from the deep pits. Slow and tough; spits festering ichor. Anything that dies within 4 s of a hit (but a Spiderling) bursts open, and two Spiderlings crawl out.",
		"race": "abyssal", "infest": 4.0, "infest_spawn": "broodling", "infest_count": 2,
		"hp": 360, "armor": 1, "damage": 16, "cooldown": 2.0, "range": 140, "speed": 62, "sight": 280,
		"radius": 15, "shape": "round", "barrel": [1.5, 0.6, 1], "requires": "nest",
		"sprite": "broodmother", "sprite_scale": 0.8, "frame_px": 256, "muzzle": Vector3(0.75, 0.0, 0.5), "portrait_scale": 0.8,
		"death": "broodmother_death", "death_frames": 12,
		"walk": "broodmother_walk", "walk_frames": 8, "walk_stride": 1.0,
		"attack": "broodmother_attack", "attack_frames": 10, "attack_time": 0.9, "attack_hit": 0.55,
		"shot_style": "orb", "shot_look": "ichor", "shot_time": 0.45, "shot_color": Color(0.4, 0.95, 0.1),
		"attack_sound": "brood_spit", "impact_sound": "brood_hit",
		"cost": 225, "time": 45.0, "supply": 4, "key": "B"},
	## minion: a summoned thing, not a real unit (nothing bursts out of it; it lives 12 s).
	"broodling": {"name": "Spiderling", "desc": "A Broodmother's spawn: a skittering little biter that lives 12 s.",
		"race": "abyssal", "life": 12.0, "minion": true,
		"hp": 22, "armor": 0, "damage": 4, "cooldown": 0.7, "range": 4, "speed": 130, "sight": 180,
		"radius": 5, "shape": "round", "barrel": [1.0, 0.4, 1],
		"sprite": "broodling", "sprite_scale": 1.45,
		"walk": "broodling_walk", "walk_frames": 8, "walk_stride": 1.0,
		"attack": "broodling_attack", "attack_frames": 10,
		"death": "broodling_death", "death_frames": 12, "attack_time": 0.5, "attack_hit": 0.55,
		"attack_sound": "gnaw",
		"cost": 0, "time": 1.0, "supply": 0, "key": ""},
	## rite_upgrade: with this upgrade, three of them can perform the Rite and summon a Baloth.
	"hellpriest": {"name": "Hellpriest", "desc": "A goblin elder in the demons' service. Hurls hellfire. Blood Offering (F): sacrifice one of your units to drive the others round it into a Bloodlust. With the Infernal Pact, three together can summon a Baloth.",
		"race": "abyssal", "rite_upgrade": "infernal_pact",
		"hp": 65, "armor": 0, "damage": 11, "cooldown": 1.4, "range": 150, "speed": 72, "sight": 260,
		"radius": 9, "shape": "round", "barrel": [1.2, 0.3, 1],
		"sprite": "hellpriest", "sprite_scale": 1.2, "frame_px": 256, "portrait_scale": 0.9, "muzzle": Vector3(1.0, 0.2, 1.1),
		"death": "hellpriest_death", "death_frames": 11,
		"walk": "hellpriest_walk", "walk_frames": 8, "walk_stride": 0.783,
		"attack": "hellpriest_attack", "attack_frames": 9, "attack_time": 0.7, "attack_hit": 0.45,
		"cast": "hellpriest_cast", "cast_frames": 8, "cast_time": 0.8, "cast_hit": 0.6,
		"shot_style": "orb", "shot_look": "skull", "shot_time": 0.32, "shot_color": Color(1.0, 0.25, 0.05),
		"attack_sound": "hellbolt", "impact_sound": "hellbolt_hit", "ability": "offering",
		"cost": 125, "time": 30.0, "supply": 2, "key": "E"},
}

## Races: the ids their games are built from. hq: the town hall (start base, drop-off,
## expansions); worker; supply: the supply building; build: every building the worker can raise;
## basic / advanced: the two pages of the worker's build menu, in order: the town hall, then what trains units, then
## supply and defense, then what only researches (or crowns). Each has 7 slots at most.
## Every unit, building and upgrade has a `key` on the left of the keyboard, out of its name, that nothing else on
## the same card has (F is Back on the build pages, X cancels in a building);
## ready: the race's call, for finished research (units and buildings have their own: sfx.gd VOICES). A player's race is Player.race in main.gd.
const RACES_BASE := {
	"human": {"name": "Human", "hq": "hq", "worker": "worker", "supply": "depot", "ready": "horn",
		"build": ["depot", "barracks", "hq", "tower", "armory", "watchtower", "bestiary", "reliquary", "vigil"],
		"basic": ["hq", "barracks", "depot", "watchtower"], "advanced": ["tower", "bestiary", "reliquary", "armory", "vigil"]},
	"faedrel": {"name": "Faedrel", "hq": "grove", "worker": "mycolid", "supply": "lantern", "ready": "call",
		"build": ["lantern", "hollow", "grove", "enchanted", "moonwell", "thornspire", "ancient", "treantseed"],
		"basic": ["grove", "hollow", "lantern", "thornspire"], "advanced": ["enchanted", "ancient", "treantseed", "moonwell"]},
	"abyssal": {"name": "Abyssal", "hq": "hellmaw", "worker": "drudge", "supply": "totem", "ready": "cackle",
		"build": ["totem", "warren", "hellmaw", "altar", "bonespire", "nest", "works"],
		"basic": ["hellmaw", "warren", "totem", "bonespire"], "advanced": ["altar", "nest", "works"]},
}

## The Bloom (Faedrel): glowing moss around every Faedrel building (its "bloom" radius in px,
## spreading as it grows). Faedrel buildings other than the Heartgrove are planted only on their
## owner's Bloom. On its own the Bloom does nothing for units (BLOOM_REGEN and BLOOM_SPEED are 0):
## the Moonwell's blessings are what work on units standing in it. Finished Faedrel buildings regrow REGROWTH health a second; growing ones grow
## TEND_BONUS faster while a Mycolid tends them.
const BLOOM_REGEN := 0.0
const BLOOM_SPEED := 0.0
const REGROWTH := 2.0
const TEND_BONUS := 0.5
const BLOOM_COLOR := Color(0.25, 1.0, 0.7)


static func race_of(id: String) -> String:
	if TYPES.has(id):
		return TYPES[id].get("race", "human")
	if BUILDINGS.has(id):
		return BUILDINGS[id].get("race", "human")
	return UPGRADES[id].get("race", "human") if UPGRADES.has(id) else "human"


## Faedrel buildings grow by themselves (no worker needs to stay) and spread the Bloom; Abyssal
## ones are summoned and also rise by themselves (see is_summoned).
static func is_grown(building_id: String) -> bool:
	return BUILDINGS[building_id].get("race", "human") in ["faedrel", "abyssal"]


## Abyssal buildings are summoned: the Drudge that founds one is sacrificed to the pit.
static func is_summoned(building_id: String) -> bool:
	return BUILDINGS[building_id].get("race", "human") == "abyssal"


static func is_hq(building_id: String) -> bool:
	return BUILDINGS[building_id].get("hq", false)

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
const ABILITIES_BASE := {
	## The White Hart (hart.gd). Moonleap: to a spot up to `range` px off, over anything; ground foes within `radius` of it are
	## hurt, and held for `hold` s; everyone on the ground there, friend or foe, is thrown clear, to `throw` px off. Wildwood: a thicket `length` px long, across the way he's facing, up to `range` px off.
	"moonleap": {"name": "Moonleap", "key": "D", "range": 290.0, "radius": 62.0, "damage": 30.0, "hold": 1.4, "throw": 74.0,
		"cooldown": 20.0, "color": Color(0.72, 0.9, 1.0)},
	"wildwood": {"name": "Wildwood", "key": "F", "range": 210.0, "length": 190.0, "time": 7.0, "radius": 95.0,
		"cooldown": 34.0, "color": Color(0.45, 1.0, 0.6)},
	"starfall": {"name": "Starfall", "key": "F", "range": 190.0, "radius": 70.0, "damage": 45.0,
		"waves": 3, "wave_gap": 1.2, "delay": 1.0, "cooldown": 18.0, "color": Color(0.62, 0.42, 1.0)},
	## A Paragon Swordsman's Lead the Charge (paragon.gd): all your soldiers on foot, hoof or paw within `radius` px of him go
	## with him to the spot, fighting what they meet; for `time` s they run `speed` faster and strike `haste` faster.
	"lead": {"name": "Lead the Charge", "key": "F", "range": 420.0, "radius": 130.0, "time": 5.0, "speed": 0.5, "haste": 0.3,
		"cooldown": 30.0, "color": Color(0.66, 0.8, 1.0)},
	"descend": {"name": "Descend", "key": "D", "range": 340.0, "radius": 56.0, "damage": 55.0, "stun": 1.2,
		"cooldown": 1.0, "color": Color(0.66, 0.8, 1.0)},
	## The other Paragons' (paragon_feats.gd). radius: half the width of Dawnshot's line. buildings: how much of the damage they take.
	"dawnshot": {"name": "Dawnshot", "key": "F", "range": 2000.0, "radius": 13.0, "length": 540.0, "damage": 130.0, "buildings": 0.5,
		"cooldown": 28.0, "color": Color(0.66, 0.8, 1.0)},
	"fallen_star": {"name": "Fallen Star", "key": "F", "range": 260.0, "radius": 92.0, "damage": 150.0, "buildings": 0.5, "delay": 1.9,
		"cooldown": 40.0, "color": Color(0.66, 0.8, 1.0)},
	"hold_vigil": {"name": "Hold the Vigil", "key": "F", "range": 99999.0, "radius": 115.0, "time": 4.0,
		"cooldown": 45.0, "color": Color(0.66, 0.8, 1.0)},
	## The Dryad's Entangle: roots burst up in the circle `delay` seconds after the cast and hold
	## every enemy ground unit in it for root_time seconds (they can still fight), doing damage.
	"entangle": {"name": "Entangle", "key": "D", "range": 180.0, "radius": 60.0, "damage": 10.0,
		"root_time": 2.5, "delay": 0.45, "cooldown": 22.0, "color": Color(0.35, 1.0, 0.55)},
	## The Treefolk's Root: no target (instant: "self"). It toggles; rooted, the Treefolk can't move
	## but gains `armor` and regrows `regen` health a second. Any move order pulls it up.
	## The Gryphon's Battle Screech: aimed at a point, a cone `length` px long and `angle` radians
	## either side, from the Gryphon toward it. Every foe inside (ground or air) is stunned for
	## `stun` seconds (can't move, attack or cast) and takes `damage`.
	"screech": {"name": "Battle Screech", "key": "S", "range": 120.0, "radius": 40.0, "length": 170.0, "angle": 0.62,
		"stun": 1.6, "damage": 8.0, "cooldown": 24.0, "color": Color(1.0, 0.85, 0.45)},
	## Dimensional Blink (Mages, after the upgrade): a second ability beside Starfall with its own
	## cooldown (Unit.blink_cd). Channel `channel` s, then the Mage and every friendly unit within
	## `radius` px jump to the point picked, at most `range` px away.
	"blink": {"name": "Dimensional Blink", "key": "S", "range": 320.0, "radius": 110.0, "channel": 2.0,
		"cooldown": 45.0, "color": Color(0.55, 0.45, 1.0)},
	## The Salamander's Firewake: no target. For `time` s it moves `speed` faster and leaves patches of
	## burning ground behind it, `radius` px across the middle (dropped from the air: air_radius), each
	## burning `burn` s (fire_beast.gd).
	"firewake": {"name": "Firewake", "key": "F", "time": 4.0, "speed": 0.35, "radius": 20.0, "air_radius": 25.0, "burn": 5.0,
		"cooldown": 20.0, "color": Color(1.0, 0.45, 0.1)},
	"root": {"name": "Root", "key": "F", "self": true, "armor": 3.0, "regen": 10.0, "cooldown": 0.0,
		"color": Color(0.55, 0.8, 0.3)},
	## The Hellpriest's Blood Offering: aimed at one of your own units (within pick px of the
	## point). It dies, and every one of your units within radius px of it flies into a Bloodlust
	## for `time` seconds: haste faster attacks, speed faster movement.
	## The Wildfire's Immolate: it flares up and charges at once (see "rush" on the Wildfire).
	## The Bulwark Bear's Stand Fast: at once, where he stands. He roars for `roar` s, and for `time` s guards everyone
	## within `radius` px, taking `guard` of what hurts them (bulwark.gd).
	"stand_fast": {"name": "Stand Fast", "key": "F", "time": 6.0, "radius": 100.0, "guard": 0.5, "roar": 1.1, "cooldown": 28.0,
		"color": Color(1.0, 0.8, 0.35)},
	"immolate": {"name": "Unchain", "key": "D", "cooldown": 0.0, "color": Color(1.0, 0.5, 0.1)},
	## The Infernal Engine's Anchor: stakes driven in (deploy s before it can shoot; pack s to pull
	## them up again before it can move), +armor while anchored.
	"anchor": {"name": "Anchor", "key": "F", "self": true, "armor": 2.0, "regen": 0.0, "deploy": 1.5, "pack": 1.2,
		"cooldown": 0.0, "color": Color(1.0, 0.4, 0.1)},
	## The Stone Saint's dome (midtier.gd): it stops `strength` damage before it breaks, mends that much a second once it's
	## been let alone, and is back at half `broken` s after it's broken.
	"aegis": {"name": "Aegis", "key": "F", "self": true, "armor": 2.0, "regen": 0.0, "deploy": 0.9, "pack": 0.6, "radius": 92.0,
		"strength": 170.0, "mends": 14.0, "broken": 9.0, "cooldown": 0.0, "color": Color(1.0, 0.87, 0.55)},
	"offering": {"name": "Blood Offering", "key": "F", "range": 170.0, "radius": 130.0, "pick": 40.0,
		"time": 10.0, "haste": 0.5, "speed": 0.3, "cooldown": 15.0, "color": Color(1.0, 0.12, 0.08)},
}

## size is the footprint in map cells (Terrain.CELL px). supply is what the finished building provides.
## requires (here and on unit types) names a building that must be finished first. (Several: any one of them will do.)
const BUILDINGS_BASE := {
	"hq": {"name": "Command Center", "desc": "Trains Workers. Workers drop off minerals here.", "hq": true, "dropoff": true,
		"hp": 1350, "armor": 1, "size": 3, "cost": 400, "time": 63.9, "supply": 15, "sight": 286,
		"trains": ["worker"], "key": "C"},
	"depot": {"name": "Supply Depot", "desc": "Provides 8 supply.",
		"hp": 360, "armor": 1, "size": 1, "cost": 100, "time": 18.9, "supply": 8, "sight": 234,
		"trains": [], "key": "S"},
	"barracks": {"name": "Barracks", "desc": "Trains Archers and Swordsmen.",
		"hp": 900, "armor": 1, "size": 2, "cost": 150, "time": 41.4, "supply": 0, "sight": 234,
		"trains": ["archer", "swordsman"], "key": "B"},
	"armory": {"name": "Armory", "desc": "Smiths and armorers. Researches upgrades for Swordsmen, Clerics and Archers.",
		"hp": 675, "armor": 1, "size": 2, "cost": 150, "time": 41.4, "supply": 0, "sight": 234,
		"trains": [], "researches": ["tower_shield", "blessed_silver", "deadly_shot"], "key": "A", "requires": "barracks"},
	## A building with damage / cooldown / range shoots at enemies like a unit (building.gd
	## _defend); its arrows leave muzzle_height px above the footprint centre, shot_time to fly.
	"watchtower": {"name": "Watchtower", "desc": "Base defense. Archers on its platform shoot at enemies in range.",
		"hp": 360, "armor": 1, "size": 1, "cost": 125, "time": 31.5, "supply": 0, "sight": 300,
		"trains": [], "key": "W", "requires": "barracks",
		"damage": 12, "cooldown": 1.0, "range": 180, "shot_time": 0.12, "muzzle_height": 34.0},
	"tower": {"name": "Wizard's Tower", "desc": "Where the arcane is studied. Trains Mages and raises Arcane Tempests; researches Dimensional Blink.",
		"hp": 675, "armor": 1, "size": 2, "cost": 150, "time": 45.0, "supply": 0, "sight": 260,
		"trains": ["mage", "golem"], "researches": ["blink"], "key": "W", "requires": "barracks"},
	"bestiary": {"name": "Bestiary", "desc": "A mews, pens and a fire pit. Trains Grey Hawks and Bulwark Bears.",
		"hp": 900, "armor": 1, "size": 3, "cost": 200, "time": 49.5, "supply": 0, "sight": 260,
		"trains": ["grey_hawk", "bear"], "key": "B", "requires": "barracks"},

	"reliquary": {"name": "Reliquary", "desc": "The Humans' cathedral, with a star kept in its steeple. Trains Clerics; and Seraphim, once there's an Armory.",
		"hp": 1000, "armor": 1, "size": 3, "cost": 175, "time": 45.0, "supply": 0, "sight": 280,
		"trains": ["cleric", "seraphim"], "key": "R", "requires": "barracks"},
	## unique: a player can only have one. (vigil.gd has its fires.)
	"vigil": {"name": "Argent Vigil", "desc": "A forgotten shrine round a silver pool, where six fires are kept. They light one at a time; when all six burn, a crown rises from the water, and a Swordsman, Archer, Mage or Cleric sent out to kneel there gets up a Paragon. The fires go out as the crown's taken, and don't light again until the Paragon's dead. You can have only one.",
		"hp": 900, "armor": 1, "size": 3, "cost": 350, "time": 63.0, "supply": 0, "sight": 260, "unique": true,
		"trains": [], "key": "V", "requires": ["tower", "reliquary"]},

	# --- The Faedrel: grown, not built (UnitTypes.is_grown). bloom: the Bloom's radius in px.
	"grove": {"name": "Heartgrove", "desc": "The heart of a Faedrel base: a great tree. Trains Mycolids, who bring it their minerals. Spreads a wide Bloom and needs none to be planted.",
		"race": "faedrel", "hq": true, "dropoff": true, "bloom": 288.0,
		"hp": 1260, "armor": 1, "size": 3, "cost": 400, "time": 63.9, "supply": 15, "sight": 286,
		"trains": ["mycolid"], "key": "E"},
	"lantern": {"name": "Spore Lantern", "desc": "Provides 8 supply and spreads a wide Bloom: plant Lanterns to make room for more buildings.",
		"race": "faedrel", "bloom": 200.0,
		"hp": 270, "armor": 0, "size": 1, "cost": 100, "time": 16.2, "supply": 8, "sight": 234,
		"trains": [], "key": "S"},
	"hollow": {"name": "Wildwood Hollow", "desc": "A den under a root arch. Trains Dire Wolves and Fae; researches Blood Moon and Moonlit Wings.",
		"race": "faedrel", "bloom": 128.0,
		"hp": 810, "armor": 1, "size": 2, "cost": 150, "time": 36.0, "supply": 0, "sight": 234,
		"trains": ["wolf", "fae"], "researches": ["bloodmoon", "moonwings"], "key": "W"},
	"enchanted": {"name": "Enchanted Grove", "desc": "Birches strung with pennants round a flower taller than a man. Trains Dryads, Centaurs and Gryphons; researches Briarthorn. Needs a Wildwood Hollow.",
		"race": "faedrel", "bloom": 128.0, "requires": "hollow",
		"hp": 810, "armor": 1, "size": 2, "cost": 175, "time": 45.0, "supply": 0, "sight": 260,
		"trains": ["dryad", "centaur", "gryphon"], "researches": ["briarthorn"], "key": "E"},
	"thornspire": {"name": "Thorn Spire", "desc": "Base defense. Shoots thorns at enemies in range, slowing them.",
		"race": "faedrel", "bloom": 128.0, "requires": "hollow",
		"hp": 315, "armor": 1, "size": 1, "cost": 125, "time": 27.0, "supply": 0, "sight": 300,
		"trains": [], "key": "T",
		"damage": 10, "cooldown": 1.0, "range": 170, "shot_time": 0.16, "muzzle_height": 41.0,
		"slow": 0.3, "slow_time": 1.2},
	## heal_aura: friendly units within heal_range px of its edge regrow heal_aura health a second.
	"moonwell": {"name": "Moonwell", "desc": "A pool of moonlight. Trains Wisps; researches the Bloom's blessings: Verdant Embrace, Wild Fervor, Mossguard and Swiftmoss.",
		"race": "faedrel", "bloom": 128.0, "requires": "hollow",
		"hp": 630, "armor": 1, "size": 2, "cost": 150, "time": 40.5, "supply": 0, "sight": 260,
		"trains": ["wisp"], "researches": ["verdant", "wildfervor", "mossguard", "swiftmoss"], "key": "W"},
	"ancient": {"name": "Elder Ancient", "desc": "A vast old oak, half awake. Researches Ironbark and, once in its life, calls the White Hart. Once one stands, Mycolids can plant Treefolk anywhere on the Bloom.",
		"race": "faedrel", "bloom": 128.0, "requires": "moonwell",
		"hp": 990, "armor": 1, "size": 3, "cost": 225, "time": 49.5, "supply": 0, "sight": 260,
		"trains": ["hart"], "researches": ["ironbark"], "key": "A"},
	## becomes: not a building for long. A Mycolid plants it anywhere on the Bloom; it grows like
	## any Faedrel building, then pulls up its roots and walks off as this unit (main.gd _hatch).
	## Its supply is held from planting.
	"treantseed": {"name": "Treefolk", "desc": "Plant a Treefolk anywhere on your Bloom. It grows where it's planted, like a building, and walks off as a Treefolk once it's grown. Needs an Elder Ancient.",
		"race": "faedrel", "becomes": "treant", "bloom": 0.0, "requires": "ancient",
		"hp": 225, "armor": 1, "size": 1, "cost": 275, "time": 42.0, "supply": 0, "sight": 200,
		"trains": [], "key": "T"},

	# --- The Abyssal Horde: summoned, not built (UnitTypes.is_summoned). A Drudge is thrown into
	# the pit: the building claws its way up out of a hellfire rift by itself, and the Drudge is gone.
	"hellmaw": {"name": "Hellmaw", "desc": "The heart of an Abyssal base: a demon's skull roaring over a lake of fire. Trains Drudge Goblins, who bring it their minerals.",
		"race": "abyssal", "hq": true, "dropoff": true,
		"hp": 1400, "armor": 1, "size": 3, "cost": 400, "time": 63.9, "supply": 15, "sight": 286,
		"trains": ["drudge"], "key": "E"},
	"totem": {"name": "Skull Totem", "desc": "Provides 8 supply.",
		"race": "abyssal",
		"hp": 300, "armor": 0, "size": 1, "cost": 100, "time": 18.0, "supply": 8, "sight": 234,
		"trains": [], "key": "T"},
	"warren": {"name": "Goblin Warren", "desc": "A burrowed mound. Trains Gnawers (three to a litter), Broodmothers once there's a Brood Nest, and Salamanders once there's a Blasted Works; researches Rabid Fangs and Draconic Aspect.",
		"race": "abyssal",
		"hp": 900, "armor": 1, "size": 2, "cost": 150, "time": 36.0, "supply": 0, "sight": 234,
		"trains": ["gnawer", "broodmother", "salamander"], "researches": ["rabidfangs", "draconic_aspect"], "key": "W"},
	"bonespire": {"name": "Bone Spire", "desc": "Base defense. Hurls bone shards at enemies in range.",
		"race": "abyssal", "requires": "warren",
		"hp": 380, "armor": 1, "size": 1, "cost": 125, "time": 28.8, "supply": 0, "sight": 300,
		"trains": [], "key": "B",
		"damage": 11, "cooldown": 1.0, "range": 175, "shot_time": 0.14, "muzzle_height": 35.0},
	"altar": {"name": "Blood Altar", "desc": "A stepped dais running with blood. Calls up Souldrinkers and Drudge Imps and trains Hellpriests; researches the Infernal Pact.",
		"race": "abyssal", "requires": "warren",
		"hp": 750, "armor": 1, "size": 2, "cost": 150, "time": 40.5, "supply": 0, "sight": 260,
		"trains": ["souldrinker", "hellpriest", "imp"], "researches": ["infernal_pact"], "key": "A"},
	"works": {"name": "Blasted Works", "desc": "A foundry gouged out of the scorched earth, its forges stoked with screaming souls. Builds Infernal Engines and Gorewheels, and lets the Warrens raise Salamanders.",
		"race": "abyssal", "requires": "altar",
		"hp": 1000, "armor": 1, "size": 3, "cost": 200, "time": 54.0, "supply": 0, "sight": 260,
		"trains": ["engine", "gorewheel"], "researches": [], "key": "W"},
	"nest": {"name": "Brood Nest", "desc": "A heap of webbed rubble full of glowing eggs. While it stands, the Warrens can raise Broodmothers.",
		"race": "abyssal", "requires": "altar",
		"hp": 900, "armor": 1, "size": 2, "cost": 200, "time": 45.0, "supply": 0, "sight": 260,
		"trains": [], "key": "B"},
}

## Sprite sheets rendered by art/blender (see art/blender/common.py): SPRITE_DIRS facings in a
## SPRITE_COLS-wide grid of SPRITE_FRAME px frames, seen from SPRITE_ELEVATION degrees up.
## One frame spans SPRITE_WORLD Blender units; a unit's radius r draws as 0.5 Blender units, so a
## frame is drawn r * 2 * SPRITE_WORLD px wide (times the type's sprite_scale, if any). muzzle is the gun tip in Blender units:
## Vector3(forward, to the right, height above the frame centre).
## (A long animation can have fewer facings and more frames: "death_dirs": 8.)
const Tempest = preload("res://tempest_fx.gd")
const SPRITE_DIRS := 16
const SPRITE_COLS := 4
const SPRITE_FRAME := 128  # (a type's frame_px overrides it: big units are rendered at 256)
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


## Research (Armory, Warren and the rest): each improves one unit type, once per player, for its units
## already out and all to come. Units with an upgrade are drawn from their <sprite>_up sheets
## (art/blender <unit>.py --upgraded): a tower shield, silver trim and a halo, a crimson-bound
## bow, dragon wings.
##   hp: added health. heal_targets / heal_factor: heals this many allies at once, each at this
##   fraction of the rate. unarmored_bonus: extra damage (fraction) against units with 0 armor.
##   flying: the unit takes to the air (Unit.flying). requires: a building needed first, as for units.
const UPGRADES_BASE := {
	"tower_shield": {"name": "Tower Shield", "effect": "Swordsmen carry great tower shields: +30 health.",
		"unit": "swordsman", "hp": 30, "cost": 100, "time": 60.0, "key": "T"},
	"blessed_silver": {"name": "Blessed Silver", "effect": "Clerics heal two allies at once, each at 75% of the rate.",
		"unit": "cleric", "heal_targets": 2, "heal_factor": 0.75, "cost": 150, "time": 70.0, "key": "B"},
	"deadly_shot": {"name": "Deadly Shot", "effect": "Archers' arrows do 25% more damage to unarmored units.",
		"unit": "archer", "unarmored_bonus": 0.25, "cost": 125, "time": 60.0, "key": "D"},
	## visual false: no new look for the unit (the Mage stays as he is).
	"forbidden_rite": {"name": "Forbidden Rite", "effect": "Three Mages together can perform the Rite (D): they channel for 5 s and give their lives to summon a Baloth.",
		"unit": "mage", "visual": false, "cost": 250, "time": 90.0, "key": "R"},
	## Dimensional Blink: a Mage channels for BLINK channel s, then it and every friendly unit
	## within its radius jump by the same offset to the spot picked (at most `range` px away).
	## The Mage's motes of violet light orbiting it are the upgrade's look.
	"blink": {"name": "Dimensional Blink", "effect": "Mages can Blink (S): channel for 2 s, then the Mage and every friendly unit near it vanish and reappear a short way off.",
		"unit": "mage", "visual": false, "cost": 175, "time": 75.0, "key": "D"},
	"draconic_aspect": {"name": "Draconic Aspect", "effect": "Salamanders grow wings and fly: over cliffs, forest and armies, out of reach of swords.",
		"race": "abyssal", "unit": "salamander", "flying": true, "requires": "works", "cost": 200, "time": 80.0, "key": "D"},
	## The Faedrel's. cooldown_mult: attack cooldown times this. damage / armor / range: added.
	## slow: replaces the unit's slow. bounces: added bounces.
	"bloodmoon": {"name": "Blood Moon", "effect": "Dire Wolves attack 25% faster. Their eyes and markings burn blood-red.",
		"race": "faedrel", "unit": "wolf", "cooldown_mult": 0.8, "cost": 125, "time": 60.0, "key": "B"},
	"briarthorn": {"name": "Briarthorn", "effect": "Dryads' thorn spears do 3 more damage and slow by 50%.",
		"race": "faedrel", "unit": "dryad", "damage": 3, "slow": 0.5, "cost": 125, "time": 60.0, "key": "B"},
	"moonwings": {"name": "Moonlit Wings", "effect": "Fae bolts bounce to two more foes, and Fae reach 20 further.",
		"race": "faedrel", "unit": "fae", "bounces": 2, "range": 20, "cost": 150, "time": 70.0, "key": "W"},
	## The Moonwell's blessings of the Bloom: whole-army auras that work on every unit of yours
	## standing on your Bloom (bloom_regen: health a second; bloom_haste: attack this much faster;
	## bloom_armor: added armor; bloom_speed: move this much faster). unit "": no one unit's stats change; they're read in unit.gd.
	"verdant": {"name": "Verdant Embrace", "effect": "Your units on the Bloom regrow 3 health a second. Motes of green light rise round them.",
		"race": "faedrel", "unit": "", "visual": false, "bloom_regen": 3.0, "cost": 150, "time": 60.0, "key": "V"},
	"wildfervor": {"name": "Wild Fervor", "effect": "Your units on the Bloom attack 20% faster. Gold sparks rise round them.",
		"race": "faedrel", "unit": "", "visual": false, "bloom_haste": 0.2, "cost": 175, "time": 70.0, "key": "F"},
	"mossguard": {"name": "Mossguard", "effect": "Your units on the Bloom gain +2 armor. A ring of moss glows round their feet.",
		"race": "faedrel", "unit": "", "visual": false, "bloom_armor": 2, "cost": 150, "time": 65.0, "key": "G"},
	"swiftmoss": {"name": "Swiftmoss", "effect": "Your units on the Bloom move 20% faster. Pale streaks of wind trail at their feet.",
		"race": "faedrel", "unit": "", "visual": false, "bloom_speed": 0.2, "cost": 125, "time": 55.0, "key": "S"},
	"ironbark": {"name": "Ironbark", "effect": "Treefolk are plated in iron-hard bark: +2 armor and +60 health.",
		"race": "faedrel", "unit": "treant", "armor": 2, "hp": 60, "cost": 175, "time": 75.0, "key": "R"},
	## The Abyssal Horde's. life: seconds added to a timed unit's life.
	"rabidfangs": {"name": "Rabid Fangs", "effect": "Gnawers froth with rabies: +2 damage and +10 health. Their eyes burn brighter.",
		"race": "abyssal", "unit": "gnawer", "visual": false, "damage": 2, "hp": 10, "cost": 100, "time": 50.0, "key": "R"},
	"infernal_pact": {"name": "Infernal Pact", "effect": "Three Hellpriests together can perform the Rite (D): they channel for 5 s and give their lives to summon a Baloth.",
		"race": "abyssal", "unit": "hellpriest", "visual": false, "cost": 250, "time": 90.0, "key": "R"},
}
const UPGRADE_VARIANT := "_up"
const SUPPLY_MAX := 200


static func get_type(id: String) -> Dictionary:
	return TYPES[id]


## Supply one training takes: a litter (batch) takes every one of its units' supply.
static func train_supply(id: String) -> int:
	var t: Dictionary = TYPES[id]
	return int(t.supply) * int(t.get("batch", 1))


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
## tex: the sheet's textures (sheet_textures) if the caller has them already.
## flash whitens it (0..1, struck); below 0 it's darkened by as much (a body).
static func draw_body(c: CanvasItem, id: String, at: Vector2, r: float, facing: Vector2, color: Color, flash := 0.0, anim := "", phase := 0.0, variant := "", tex: Array = []) -> void:
	var t: Dictionary = TYPES[id]
	if t.has("storm"):  # there's no picture of it: it's drawn as it goes
		Tempest.draw_still(c, at, r * float(t.sprite_scale), facing, color, flash, anim, phase)
		return
	if t.has("sprite"):
		var size: float = r * t.get("sprite_scale", 1.0)
		var sprite: String = t.sprite
		var fp: int = t.get("frame_px", SPRITE_FRAME)  # big units' sheets are rendered finer
		if not tex.is_empty():
			var dir := sprite_frame(facing)
			var src: Rect2
			if anim != "" and t.has(anim):
				var frames: int = t[anim + "_frames"]
				dir = sprite_frame(facing, t.get(anim + "_dirs", SPRITE_DIRS))
				src = Rect2(clampi(int(phase * frames), 0, frames - 1) * fp, dir * fp, fp, fp)
			else:
				src = Rect2((dir % SPRITE_COLS) * fp, (dir / SPRITE_COLS) * fp, fp, fp)
			_draw_textures(c, tex, at, size, src, color, flash, t.has("rim"))
			return
		if anim != "" and t.has(anim):
			var frames: int = t[anim + "_frames"]
			var f := clampi(int(phase * frames), 0, frames - 1)
			var dir := sprite_frame(facing, t.get(anim + "_dirs", SPRITE_DIRS))
			var src := Rect2(f * fp, dir * fp, fp, fp)
			var sheet: String = t[anim]
			_draw_sprite(c, sheet if variant == "" else sprite + variant + sheet.substr(sprite.length()), at, size, src, color, flash)
		else:
			var i := sprite_frame(facing)
			var src := Rect2((i % SPRITE_COLS) * fp, (i / SPRITE_COLS) * fp, fp, fp)
			_draw_sprite(c, sprite + variant, at, size, src, color, flash)
		return
	color = color.lerp(Color(Color.WHITE, color.a), flash) if flash >= 0.0 else color.darkened(-flash)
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


## The textures [body, team colour layer, hit flash] of a type's sheet: its standing sheet (anim
## "") or an animation's, plain or upgraded (variant).
static func sheet_textures(id: String, anim: String, variant: String) -> Array:
	var t: Dictionary = TYPES[id]
	if t.has("storm"):
		return []
	var sprite: String = t.sprite
	var name := sprite + variant
	if anim != "" and t.has(anim):
		var sheet: String = t[anim]
		name = sheet if variant == "" else sprite + variant + sheet.substr(sprite.length())
	return _sheet(name)


## [colour, team] of a sheet that's seen from one side only, and never flashes.
static func side_sheet(sprite: String) -> Array:
	if not _sheets.has(sprite):
		var base := "res://assets/units/" + sprite
		_sheets[sprite] = [load(base + ".png"), load(base + "_team.png")]
	return _sheets[sprite]


static func _sheet(sprite: String) -> Array:
	if not _sheets.has(sprite):
		var base := "res://assets/units/" + sprite
		_sheets[sprite] = [load(base + ".png"), load(base + "_team.png"), load(base + "_flash.png")]
	return _sheets[sprite]


static func _draw_sprite(c: CanvasItem, sprite: String, at: Vector2, r: float, src: Rect2, color: Color, flash: float) -> void:
	_draw_textures(c, _sheet(sprite), at, r, src, color, flash)


static func _draw_textures(c: CanvasItem, tex: Array, at: Vector2, r: float, src: Rect2, color: Color, flash: float, rim := false) -> void:
	var size := r * 2.0 * SPRITE_WORLD
	var dst := Rect2(at - Vector2.ONE * size * 0.5, Vector2.ONE * size)
	if rim:
		for off in [Vector2(-1.1, -0.5), Vector2(1.1, -0.5)]:
			c.draw_texture_rect_region(tex[0], Rect2(dst.position + off, dst.size), src, Color(0.03, 0.03, 0.05, 0.8 * color.a))
	c.draw_texture_rect_region(tex[0], dst, src, Color(1, 1, 1, color.a))
	# The armour is rendered grey; the team layer laid over it carries the team colour.
	c.draw_texture_rect_region(tex[1], dst, src, Color(color.r * 1.3, color.g * 1.3, color.b * 1.3, color.a))
	if flash > 0.0:
		c.draw_texture_rect_region(tex[2], dst, src, Color(1, 1, 1, flash * color.a))
	elif flash < 0.0:
		c.draw_texture_rect_region(tex[2], dst, src, Color(0.05, 0.05, 0.06, -flash * color.a))


## Pixels of ground a unit of this type covers in one walk cycle at radius r (0 if it has none).
static func walk_stride_px(id: String, r: float) -> float:
	var t: Dictionary = TYPES[id]
	if not t.has("walk"):
		return 0.0
	return float(t.walk_stride) * r * 2.0 * t.get("sprite_scale", 1.0)


## The sheet frame for a facing on screen. Frames are evenly spaced around the ground, which the
## tilted camera squashes vertically, so undo the squash before picking.
static func sprite_frame(facing: Vector2, dirs := 16) -> int:
	var ground := atan2(facing.y / _SQUASH, facing.x)
	return wrapi(roundi(ground / TAU * dirs), 0, dirs)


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
	return Vector2(g.x, g.y * _SQUASH - m.z * _LIFT) * r * 2.0 * t.get("sprite_scale", 1.0) * 3.2 / t.get("span", 3.2)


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
