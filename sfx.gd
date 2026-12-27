extends Node2D
## Sound effects: WAVs in assets/sfx, made by art/audio/make_sfx.py and make_voices.py.
## play(name, pos) plays a sound at a world position; the camera is the listener, so off-screen
## fights are quieter.
##
## What makes them satisfying: each hit is short and starts on its first sample (no dead air, so
## it lands with the animation's hit frame), layered as a sharp transient for snap, a body and a
## low thump for weight, with little noise bed or long tail to pile up into hiss in a big fight.
## Every sound is a pool of variants (up to 8) played without immediate repeats, each with its
## own pitch and volume wobble, so no two hits in a row sound the same; a voice cap per sound
## keeps battles from turning to mush.

const UnitTypes = preload("res://unit_types.gd")
const DIR := "res://assets/sfx/"

## name: [voices, volume dB, hearing distance px, pitch wobble (1 = none, 1.08 = about +-8%)]
const SOUNDS := {
	"bow": [6, -18.0, 1500.0, 1.06],        # archer looses
	"archer_fall": [3, -10.0, 1500.0, 1.05],  # he goes down
	"arrow_hit": [6, -12.2, 1300.0, 1.08],  # arrow lands
	"sword": [6, -6.0, 1500.0, 1.07],       # swordsman's blow: recorded steel, layered
	"pick": [6, -15.0, 1100.0, 1.08],       # a worker's pick bites into a mineral crystal
	"clank": [4, -14.0, 1200.0, 1.08],      # worker strikes a foe
	"heal": [3, -13.0, 1400.0, 1.02],       # cleric's blessing
	"death": [6, -9.0, 1600.0, 1.08],       # a soldier falls
	"victory_human": [1, -7.0, 4000.0, 1.0],    # the end of a match (finale.gd)
	"victory_faedrel": [1, -7.0, 4000.0, 1.0],
	"victory_abyssal": [1, -6.0, 4000.0, 1.0],
	"defeat": [1, -8.0, 4000.0, 1.0],
	"collapse_grove": [3, -6.0, 2600.0, 1.04],  # a Faedrel one: leaves, and wood going down
	"collapse_pit": [3, -4.0, 2600.0, 1.04],    # an Abyssal one: the ground takes it
	"building_burns": [3, -11.0, 1800.0, 1.05], # a badly hurt building catches fire
	"collapse": [3, -2.0, 2600.0, 1.04],    # a building comes down: heard from far off
	"horn": [2, -9.0, 99999.0, 1.0],        # a unit or building is ready (always heard)
	"arcane_bolt": [5, -11.0, 1500.0, 1.06],     # a Mage looses an orb
	"arcane_hit": [5, -12.0, 1300.0, 1.08],      # the orb bursts
	"starfall_charge": [3, -12.0, 1500.0, 1.03], # a Mage gathers Starfall
	"starfall": [3, -5.0, 2000.0, 1.05],         # the stars strike
	"fire_spit": [5, -9.0, 1500.0, 1.06],        # a Salamander spits fire
	"fire_hit": [5, -11.0, 1300.0, 1.08],        # the fire gob bursts on its target
	"screech": [3, -9.0, 2600.0, 1.05],
	"blink": [3, -9.0, 2400.0, 1.04],             # a Dimensional Blink lands          # a Gryphon's Battle Screech
	"baloth_swipe": [3, -10.0, 1500.0, 1.05],    # the air before a Baloth's claws
	"baloth_rend": [3, -5.0, 1900.0, 1.05],      # they tear through, and the rips they leave snap shut
	"baloth_step": [4, -16.0, 1200.0, 1.06],     # its tread
	"baloth_fall": [2, -4.0, 2400.0, 1.02],      # it dies: a roar, dragged into the rift in its chest
	"rite_summon": [2, -4.0, 2400.0, 1.0],       # a Baloth rises from the Forbidden Rite
	# The Faedrel
	"squelch": [5, -15.0, 1100.0, 1.08],         # a Mycolid's cap-butt (mining or fighting)
	"wolf_bite": [6, -10.0, 1500.0, 1.08],
	"wolf_maul": [6, -9.0, 1500.0, 1.08],        # a Dire Wolf's jaws snap shut, and it snarls as it shakes
	"wolf_run": [4, -21.0, 900.0, 1.08],         # one bound of its gallop
	"wolf_fall": [3, -9.0, 1500.0, 1.05],        # it goes down
	"spear": [6, -6.0, 1400.0, 1.07],           # a Centaur's spear thrust
	"impale": [5, -7.5, 1500.0, 1.08],           # a Centaur's spear runs on through
	"thorn_throw": [5, -11.0, 1400.0, 1.07],     # a Dryad flings a thorn spear
	"thorn_hit": [5, -13.0, 1300.0, 1.08],       # the thorn lands
	"fae_bolt": [6, -16.0, 1400.0, 1.07],        # a Fae looses a bolt of light
	"fae_hit": [6, -14.0, 1300.0, 1.08],         # it strikes (or leaps on)
	"wisp_burst": [4, -8.0, 1700.0, 1.07],       # a Wisp bursts
	"treant_smash": [3, -4.0, 1900.0, 1.05],     # a Treefolk's blow: roots, earth and a falling trunk
	"treant_windup": [3, -11.0, 1300.0, 1.06],   # it rears back, creaking
	"treant_crush": [2, -6.0, 1900.0, 1.06],     # and brings it down on a building
	"treant_step": [4, -17.0, 1000.0, 1.08],     # its footfall
	"treant_fall": [2, -4.0, 2200.0, 1.03],      # it's felled: a long creak, then the crash
	# The Swordsman, the Centaur and the Souldrinker in motion (unit_feel.gd)
	"blade_swing": [4, -18.0, 1100.0, 1.08],     # a Swordsman's sword coming round
	"sword_heavy": [4, -7.0, 1600.0, 1.05],      # his third blow, laid under the clash
	"plate_step": [4, -23.0, 800.0, 1.1],        # his armoured tread
	"shield_block": [4, -14.0, 1200.0, 1.08],    # a blow caught on his shield
	"knight_fall": [4, -8.0, 1600.0, 1.05],      # he goes down, plate and all
	"fire_breath": [4, -8.0, 1600.0, 1.05],      # a Salamander's fire pours out
	"beast_inhale": [4, -16.0, 1300.0, 1.05],    # it fills first
	"firewake": [3, -9.0, 1800.0, 1.04],         # and sets off, leaving the ground alight
	"mage_gather": [4, -17.0, 1200.0, 1.06],     # a Mage draws his power in
	"gryphon_stoop": [3, -12.0, 1400.0, 1.06],   # a Gryphon drops on something
	"gryphon_rake": [4, -9.0, 1500.0, 1.06],     # its talons, and the wingbeat that lifts it off
	"engine_strain": [3, -19.0, 1500.0, 1.03],   # an Infernal Engine's fire draws breath before a shot
	"engine_kindle": [3, -17.0, 1200.0, 1.05],   # the next shot catches in its claw
	"engine_roll": [3, -21.0, 900.0, 1.08],      # its iron drums on the ground
	"gallop": [4, -14.0, 1300.0, 1.06],          # one stride of a Centaur's hooves
	"lance_whoosh": [4, -9.0, 1400.0, 1.05],     # the air before a Centaur's thrust
	"lance_charge": [3, -5.0, 1900.0, 1.05],     # a charge going home
	"centaur_fall": [3, -7.0, 1700.0, 1.05],
	"claw_leap": [4, -14.0, 1200.0, 1.08],       # a Souldrinker springs
	"soul_feed": [3, -9.0, 1400.0, 1.03],        # a soul goes down
	"soul_fall": [3, -8.0, 1700.0, 1.04],        # it comes undone, and they get away
	"entangle": [3, -7.0, 1800.0, 1.05],         # Entangle's roots burst up
	"root": [2, -9.0, 1500.0, 1.03],             # a Treefolk roots or uproots
	"call": [2, -9.0, 99999.0, 1.0],             # a Faedrel unit or building is ready (always heard)
	"seed": [3, -11.0, 1500.0, 1.04],            # a seed is planted; a Dryad gathers Entangle
	# The Abyssal Horde
	"cackle": [2, -9.0, 99999.0, 1.0],           # an Abyssal unit or building is ready (always heard)
	"gnaw": [6, -14.0, 1200.0, 1.1],             # a Gnawer or Broodling bites
	"brood_spit": [4, -11.0, 1400.0, 1.07],      # a Broodmother spits
	"brood_hit": [4, -13.0, 1300.0, 1.08],       # the ichor splats
	"hellbolt": [5, -11.0, 1500.0, 1.06],        # a Hellpriest hurls hellfire
	"seed_ripen": [3, -19.0, 1200.0, 1.05],      # a Grove Tender's seed fills with light
	"seed_throw": [4, -13.0, 1400.0, 1.06],      # and goes: a big branch let go
	"seed_burst": [4, -14.0, 1300.0, 1.08],      # and bursts into leaf
	"bear_swipe": [4, -11.0, 1500.0, 1.06],     # a Bulwark Bear's paw comes round and lands
	"bear_roar": [3, -8.0, 2200.0, 1.03],       # Stand Fast
	"bear_step": [4, -20.0, 1100.0, 1.05],
	"bear_fall": [3, -11.0, 1700.0, 1.04],      # he lies down
	"vigil_ready": [1, -10.0, 3200.0, 1.0],     # the last of the Argent Vigil's fires is lit
	"crowning": [1, -8.0, 3600.0, 1.0],         # a soldier kneels, and gets up a Paragon
	"paragon_glide": [3, -23.0, 900.0, 1.06],   # he goes by, not touching the ground
	"lead_call": [2, -14.0, 1500.0, 1.03],      # his sword goes up
	"lead_charge": [2, -8.0, 3000.0, 1.02],     # and that way
	"hawk_beat": [4, -23.0, 900.0, 1.08],       # a Grey Hawk's wings
	"hawk_rake": [5, -12.0, 1400.0, 1.08],      # its feet
	"hawk_strike": [4, -9.0, 1700.0, 1.05],     # and at the end of a stoop
	"hawk_fall": [3, -12.0, 1500.0, 1.05],
	"seraph_beat": [4, -21.0, 1000.0, 1.06],    # a Seraphim's wings come down
	"seraph_swing": [4, -15.0, 1500.0, 1.05],
	"seraph_cut": [5, -9.0, 1800.0, 1.06],
	"seraph_rise": [2, -10.0, 2000.0, 1.03],    # Descend
	"seraph_dives": [2, -8.0, 2400.0, 1.03],
	"holy_fire": [5, -10.0, 1800.0, 1.06],      # a Descended's sword throws fire
	"holy_fire_hit": [5, -12.0, 1600.0, 1.07],
	"descended_fall": [2, -9.0, 2400.0, 1.0],   # its wings come back for it
	"seraph_lands": [3, -6.0, 2600.0, 1.03],
	"seraph_fall": [2, -9.0, 2200.0, 1.02],     # nobody in it
	"reliquary_opens": [2, -12.0, 1900.0, 1.02], # the Reliquary's doors
	"paragon_swing": [4, -13.0, 1700.0, 1.04],  # a Paragon Swordsman's cut on its way
	"paragon_blow": [4, -6.0, 2400.0, 1.04],    # and home
	"paragon_draw": [3, -17.0, 1300.0, 1.03],   # a Paragon Archer draws
	"paragon_shot": [4, -8.0, 2300.0, 1.04],
	"paragon_shot_hit": [4, -10.0, 1900.0, 1.05],
	"star_gather": [3, -15.0, 1500.0, 1.03],    # a Paragon Mage's star fills
	"star_thrown": [4, -11.0, 1800.0, 1.04],
	"star_bursts": [4, -7.0, 2400.0, 1.04],
	"dawnshot_draw": [1, -10.0, 2600.0, 1.0],   # Dawnshot
	"dawnshot": [2, -4.0, 4000.0, 1.0],
	"star_called": [1, -10.0, 2800.0, 1.0],     # Fallen Star: he takes hold of it
	"star_falls": [2, -8.0, 3200.0, 1.0],
	"star_lands": [2, -3.0, 4500.0, 1.0],
	"smite": [4, -9.0, 2000.0, 1.04],           # the light comes down on whoever's near a Paragon Cleric
	"hold_vigil": [1, -7.0, 3200.0, 1.0],
	"paragon_gone": [2, -8.0, 2800.0, 1.0],     # the Archer's end
	"stars_out": [2, -8.0, 2800.0, 1.0],        # the Mage's
	"wings_close": [2, -8.0, 2800.0, 1.0],      # the Cleric's
	"paragon_fall": [2, -8.0, 2800.0, 1.0],     # he kneels, and the crown goes out
	"hart_comes": [1, -9.0, 4000.0, 1.0],       # an Elder Ancient opens, and there's light in it
	"hart_call": [3, -8.0, 4200.0, 1.02],       # the White Hart throws his head back
	"hart_step": [4, -23.0, 900.0, 1.06],
	"hart_float": [4, -21.0, 1000.0, 1.08],     # and leaves the ground again
	"hart_rake": [4, -8.0, 1800.0, 1.05],       # his antlers go through something
	"hart_leap": [3, -11.0, 1700.0, 1.04],
	"hart_land": [3, -7.0, 2200.0, 1.04],
	"wildwood": [3, -7.0, 2400.0, 1.04],        # a thicket coming up all at once
	"hart_fall": [2, -9.0, 2600.0, 1.0],
	"storm_gather": [3, -14.0, 1500.0, 1.05],   # an Arcane Tempest's cloud gathers
	"storm_lash": [4, -8.0, 2200.0, 1.05],      # the lightning cracks across (art/audio/storm_sfx.gd made these four)
	"storm_hit": [5, -14.0, 1300.0, 1.08],      # it goes through somebody
	"storm_gone": [3, -10.0, 2000.0, 1.04],     # and the storm blows itself out
	"imp_throw": [5, -15.0, 1300.0, 1.09],       # an Imp hurls its handful
	"imp_fall": [3, -13.0, 1300.0, 1.07],
	"wheel_roll": [4, -19.0, 1000.0, 1.06],      # a Gorewheel turns over
	"wheel_rev": [3, -14.0, 1400.0, 1.05],       # its burners open up
	"wheel_hit": [5, -11.0, 1500.0, 1.07],       # it grinds at somebody
	"wheel_charge": [3, -6.0, 2200.0, 1.04],     # or goes straight over them
	"wheel_fall": [3, -8.0, 1900.0, 1.04],       # and rolls down like a dropped coin
	"irons_burst": [3, -10.0, 1800.0, 1.05],     # and its chains go
	"petrify": [3, -10.0, 1800.0, 1.04],         # a Souldrinker goes to stone, and to pieces
	"cleric_rise": [3, -14.0, 1500.0, 1.03],     # the light takes a Cleric
	"mage_gone": [3, -12.0, 1600.0, 1.04],       # a Mage goes into his own magic; his hat comes down
	"fae_scatter": [3, -13.0, 1300.0, 1.06],     # a Fae, and then butterflies
	"bloom_fall": [3, -12.0, 1600.0, 1.04],      # a Dryad goes back to the wood
	"wildfire_gather": [3, -18.0, 1200.0, 1.06], # the fire runs down into its fist
	"wildfire_throw": [5, -13.0, 1500.0, 1.07],  # a Wildfire hurls flame
	"wildfire_hit": [5, -15.0, 1300.0, 1.08],    # the flame splashes
	"wildfire_flare": [3, -8.0, 2200.0, 1.05],   # a Wildfire flares up for its last charge
	"wildfire_burst": [3, -6.0, 2600.0, 1.05],   # and bursts on its foe
	"hellbolt_hit": [5, -12.0, 1300.0, 1.08],    # the hellfire bursts
	"offering_charge": [3, -11.0, 1500.0, 1.03], # a Hellpriest raises the knife
	"offering": [3, -5.0, 2000.0, 1.04],         # the Blood Offering
	"gate_opens": [2, -15.0, 1500.0, 1.03],      # a Command Center's portcullis goes up, and drops again
	"grove_blooms": [2, -14.0, 1500.0, 1.03],    # light climbs a Heartgrove as something comes out
	"hall_opens": [3, -14.0, 1400.0, 1.04],      # a Barracks' doors are flung open
	"bolt_lands": [3, -14.0, 1400.0, 1.03],      # a Mage arrives at a Wizard's Tower
	"furnace_roars": [3, -13.0, 1400.0, 1.04],   # an Armory finishes an upgrade
	"grate_lifts": [3, -13.0, 1500.0, 1.03],     # a Bestiary's grate goes up
	"den_calls": [3, -14.0, 1400.0, 1.04],       # something bounds out of a Wildwood Hollow
	"well_leaps": [3, -14.0, 1400.0, 1.04],      # a Moonwell's water stands up
	"gate_flares": [3, -14.0, 1400.0, 1.03],     # the great flower of an Enchanted Grove opens
	"oak_wakes": [2, -13.0, 1600.0, 1.03],       # an Elder Ancient opens its eyes
	"maw_birth": [2, -11.0, 1700.0, 1.05],       # a Hellmaw's lake erupts and something climbs out
	"man_fall": [4, -11.0, 1500.0, 1.05],  # units going down (falls.gd): a Worker
	"robe_fall": [3, -11.0, 1500.0, 1.05],  # a Cleric or a Mage
	"goblin_fall": [4, -12.0, 1400.0, 1.06],
	"rat_fall": [4, -15.0, 1100.0, 1.08],
	"shroom_fall": [3, -12.0, 1400.0, 1.05],
	"leaf_fall": [3, -11.0, 1500.0, 1.05],
	"tender_fall": [2, -11.0, 1500.0, 1.04],
	"fae_fall": [3, -13.0, 1300.0, 1.06],
	"wisp_out": [3, -13.0, 1300.0, 1.06],
	"gryphon_fall": [3, -9.0, 1700.0, 1.04],
	"beast_fall": [3, -8.0, 1800.0, 1.04],  # a Salamander
	"engine_wreck": [3, -8.0, 1900.0, 1.04],
	"wildfire_out": [3, -12.0, 1500.0, 1.05],  # (its blast has a sound of its own)
	"pyre_fall": [3, -11.0, 1500.0, 1.04],
	"brood_fall": [3, -9.0, 1700.0, 1.04],
	"husk_fall": [4, -17.0, 1000.0, 1.08],  # a Spiderling
	"litter_out": [3, -15.0, 1300.0, 1.06],      # Gnawers scrabble up out of a Warren
	"golem_pull": [3, -9.0, 1600.0, 1.05],       # a Lodestone drags them in
	"golem_step": [4, -10.0, 1300.0, 1.06],      # a Stone Saint's shield comes down
	"golem_fall": [3, -7.0, 1700.0, 1.04],       # and stone falling to bits
	"boulder_break": [3, -7.0, 1700.0, 1.05],    # a dome gives
	"egg_bursts": [3, -14.0, 1300.0, 1.05],      # a Nest's great egg splits
	"blood_rises": [3, -14.0, 1400.0, 1.04],     # a Blood Altar's bowl goes up in a column
	"forge_roars": [3, -13.0, 1500.0, 1.04],     # the Blasted Works' furnace opens
	"pit_summon": [3, -8.0, 1800.0, 1.04],       # a Drudge is thrown into the pit
	"soul_claw": [6, -10.0, 1300.0, 1.08],       # a Souldrinker rakes its claws
	"soul_sip": [4, -12.0, 1300.0, 1.06],        # and swallows a soul
	"engine_launch": [3, -6.0, 2200.0, 1.04],    # an Infernal Engine lets fly
	"engine_fall": [4, -9.0, 2400.0, 1.05],      # the fireball howls down
	"engine_impact": [4, -3.0, 3200.0, 1.05],    # and crashes
	"engine_setup": [3, -6.0, 1600.0, 1.03],     # it cranks down and drives its stakes in
	"engine_pack": [3, -7.0, 1500.0, 1.03],      # and wrenches them out, chains rattling
}

## Every unit and building has its own voice (recipes in art/audio/make_voices.py):
## ready_<unit> when it's trained, done_<building> when it's finished, order_<unit> when it takes
## an order other than a plain move. They answer the player, so they're heard wherever they are.
## kind: [voices, volume dB, hearing distance px, pitch wobble]
const VOICES := {
	"ready": [2, -8.0, 99999.0, 1.0],
	"done": [2, -7.0, 99999.0, 1.0],
	"order": [2, -11.0, 99999.0, 1.03],
}
const ORDER_GAP := 350  # msec between order voices: rapid clicking gets one answer, not a stutter

var _last_order := -1000  # msec
var _pools := {}  # name -> Array[AudioStreamPlayer2D]
var _last_play := {}  # name -> msec, to thin out bursts of the same sound in one frame


func _ready() -> void:
	for name in SOUNDS:
		_add_pool(name, SOUNDS[name])
	for id in UnitTypes.TYPES:
		_add_pool("ready_" + id, VOICES.ready)
		_add_pool("order_" + id, VOICES.order)
	for id in UnitTypes.BUILDINGS:
		_add_pool("done_" + id, VOICES.done)


## Loads a sound's variants and its players. One with no files (a unit that has no voice yet) is
## left out: see has().
func _add_pool(name: String, spec: Array) -> void:
	if ResourceLoader.exists("%s%s_1.wav" % [DIR, name]):
		var random := AudioStreamRandomizer.new()
		random.playback_mode = AudioStreamRandomizer.PLAYBACK_RANDOM_NO_REPEATS
		random.random_pitch = spec[3]
		random.random_volume_offset_db = 2.0 if spec[3] > 1.0 else 0.0
		var v := 1
		while ResourceLoader.exists("%s%s_%d.wav" % [DIR, name, v]):
			random.add_stream(-1, load("%s%s_%d.wav" % [DIR, name, v]))
			v += 1
		var pool: Array = []
		for i in spec[0]:
			var p := AudioStreamPlayer2D.new()
			p.stream = random
			p.volume_db = spec[1]
			p.max_distance = spec[2]
			p.attenuation = 1.6
			add_child(p)
			pool.append(p)
		_pools[name] = pool


func has(name: String) -> bool:
	return _pools.has(name)


## A unit answers an order.
func play_order(type_id: String, pos: Vector2) -> void:
	var now := Time.get_ticks_msec()
	if now - _last_order < ORDER_GAP or not has("order_" + type_id):
		return
	_last_order = now
	play("order_" + type_id, pos)


func play(name: String, pos: Vector2, pitch := 1.0) -> void:
	if not has(name):
		return
	var now := Time.get_ticks_msec()
	if now - int(_last_play.get(name, -1000)) < 25:
		return  # same sound fired within 25 ms: one is enough
	for p in _pools[name]:
		if not p.playing:
			_last_play[name] = now
			p.position = pos
			p.pitch_scale = pitch
			p.play()
			return


func _exit_tree() -> void:
	# Release the streams so nothing is left playing (or leaked) when the game quits.
	for name in _pools:
		for p in _pools[name]:
			p.stop()
			p.stream = null
