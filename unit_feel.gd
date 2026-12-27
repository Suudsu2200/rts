extends RefCounted
## How a unit feels to watch and hear: timing, body motion, footsteps, blows and death, each type
## leaning into its own fantasy.
## (Every other type's death is in falls.gd.)
##   Swordsman    a wall of plate and steel: measured blows, every third one a hammer
##   Archer       a ranger: he glides, draws all the way back, holds a breath, and looses
##   Paragon      the Swordsman who has worn the crown: slower, wider, and he doesn't touch the ground
##   Centaur      a cavalry charge: hooves, dust, and a lance that arrives with all of it behind it
##   Souldrinker  a predator: it leaps the last stretch, rakes left and right, and swells as it feeds
##   Dire Wolf    a hunter: a long, floating bound, a spring, and jaws of light snapping shut
##   Baloth       a calamity: one claw drawn far back, then the other, and the air itself torn open
##   Mage         a storm in a bottle: he draws it in, holds it brimming, and is carried back as it goes
##   Grey Hawk    shut like a knife on its way in; feet through it; and up and out again
##   Gryphon      a bird of prey: up, a hang in the air, and down with both feet
##   Infernal Engine  a siege gun: it strains, bucks the whole frame, and is wound back a notch at a time
##   Salamander   a furnace: it fills, slowly, until you can see the fire through it; then it lets go
##   Dryad        the wood itself, throwing: a javelin with a whole step behind it, and flowers where she walked
##   Cleric       a saint: healing lifts her off her heels, and the light she gives takes its time getting there
##   Mycolid, Drudge  the same work with more heart than skill
##   Worker       a craftsman: every swing has his whole back in it, and the rock knows about it
##   Wildfire     a prisoner made of fire: it runs all of it down into one fist, and is dark for a moment after
##   Hellpriest   a very old goblin inside a very large religion: the staff goes up, back, over; what leaves it has teeth
##   Gnawer       a rat with nothing left to lose: scuttle, spring, bite, and again before you've noticed
##   Spiderling   the same, with too many legs
##   Broodmother  a slow, brimming horror: she rears, swells, and heaves it at you
##   Grove Tender  the oldest thing in the wood: nothing hurries him, and things grow where he's stood
##   Imp          a brat with matches: it can't hang still, and throws itself nearly after what it throws
##   Gorewheel    a runaway: the burners open, and then it's somebody else's problem
##   Fae          a spark: here, there, and a star let go in between
##   Wisp         a light in the trees, always just leaving
##   Tempest      a storm on its end (tempest_fx.gd): its eyes light up, and there's a cloud by its head
##   Bear         a wall that's fond of you: rolls along, clouts what's in front of him, and stands up when it matters
## (What the air and ground do round these is drawn by feats_fx.gd and bits_fx.gd.)
## A unit of one of these types owns one of these (unit.gd _feel). Everything here is seen and heard
## only: it reads the unit's state and never changes it, so it can't affect a match.
## (The Treefolk's weight is in unit.gd _heavy_motion and treefolk_fx.gd: its windup is a rule.)

const UnitTypes = preload("res://unit_types.gd")
const Hart = preload("res://hart.gd")
const Disc = preload("res://disc.gd")
const BalothFx = preload("res://baloth_fx.gd")
const WolfFx = preload("res://wolf_fx.gd")
const FeatsFx = preload("res://feats_fx.gd")
const TreefolkFx = preload("res://treefolk_fx.gd")
const BitsFx = preload("res://bits_fx.gd")
const ParagonFeats = preload("res://paragon_feats.gd")
const Seraph = preload("res://seraph.gd")

## foot: how far below the centre its feet are drawn, in radii. lead: seconds before a blow lands
## that it starts to draw back; run_lead: the same while it's still running in (0: it just runs).
## before: [part of the lead, attack frame]; after: [seconds since the blow, attack frame]. The
## frames are played by feel: drawn back and held, through in an instant, held where it hit.
const TYPES := {
	"swordsman": {"foot": 0.8, "lead": 0.4, "run_lead": 0.24,
		"before": [[0.18, 1], [0.38, 2], [0.86, 3], [1.0, 4]],
		"after": [[0.1, 5], [0.17, 6], [0.36, 7], [0.46, 8], [0.56, 9], [0.65, 10]]},
	"paragon_swordsman": {"foot": 1.62, "lead": 0.6, "run_lead": 0.42,
		"before": [[0.2, 1], [0.4, 2], [0.92, 3], [1.0, 4]],
		"after": [[0.2, 5], [0.3, 6], [0.48, 7], [0.6, 8], [0.72, 9], [0.84, 10]]},
	"paragon_archer": {"foot": 1.86, "lead": 0.66, "run_lead": 0.4,
		"before": [[0.2, 3], [0.38, 4], [0.62, 5], [1.0, 6]],
		"after": [[0.16, 0], [0.28, 1], [0.4, 2]]},
	"paragon_mage": {"foot": 1.94, "lead": 0.8, "run_lead": 0.0,
		"before": [[0.2, 1], [0.44, 2], [1.0, 3]],
		"after": [[0.16, 4], [0.27, 5], [0.39, 6], [0.52, 7], [0.66, 8], [0.82, 9]]},
	"paragon_cleric": {"foot": 1.94, "lead": 0.0, "run_lead": 0.0, "before": [[1.0, 0]], "after": [[0.0, 0]]},  # (nor does she)
	"centaur": {"foot": 1.95, "lead": 0.45, "run_lead": 0.0,
		"before": [[0.12, 0], [0.4, 1], [0.86, 2], [1.0, 3]],
		"after": [[0.13, 4], [0.22, 5], [0.34, 6], [0.46, 7], [0.55, 8]]},
	"souldrinker": {"foot": 1.6, "lead": 0.3, "run_lead": 0.3,
		"before": [[0.32, 1], [0.86, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.24, 5], [0.34, 6], [0.44, 7], [0.54, 8]]},
	## (Hauled back quickly, then held for the last 0.2 s. Running, he draws nothing; when he plants his feet there's only his
	## draw left, "draw" in unit_types.gd, which starts him off with the bow already up, at 0.41.)
	"archer": {"foot": 1.15, "lead": 0.5, "run_lead": 0.0,
		"before": [[0.17, 5], [0.37, 6], [0.47, 7], [0.57, 8], [0.67, 9], [0.87, 10], [1.0, 11]],
		"after": [[0.05, 0], [0.19, 1], [0.29, 2], [0.39, 3], [0.49, 4]]},
	"outrider": {"foot": 1.7, "lead": 0.42, "run_lead": 0.2,
		"before": [[0.35, 1], [0.7, 2], [1.0, 3]],
		"after": [[0.08, 4], [0.18, 5], [0.3, 6], [0.44, 7], [0.58, 8]]},
	"saint": {"foot": 1.4, "lead": 0.55, "run_lead": 0.0,
		"before": [[0.4, 1], [1.0, 2]],
		"after": [[0.12, 3], [0.26, 4], [0.42, 5], [0.56, 6]]},
	"lodestone": {"foot": 1.2, "lead": 0.8, "run_lead": 0.0,
		"before": [[0.5, 1], [1.0, 2]],
		"after": [[0.12, 3], [0.26, 4], [0.42, 5], [0.58, 6], [0.72, 7]]},
	"wolf": {"foot": 1.1, "lead": 0.26, "run_lead": 0.24,
		"before": [[0.4, 1], [0.7, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.18, 5], [0.27, 6], [0.36, 7]]},
	"baloth": {"foot": 1.45, "lead": 0.62, "run_lead": 0.62,
		"before": [[0.3, 1], [0.9, 2], [1.0, 3]],
		"after": [[0.13, 4], [0.34, 5], [0.48, 6], [0.58, 7], [0.68, 8]]},
	"mage": {"foot": 1.2, "lead": 0.6, "run_lead": 0.0,
		"before": [[0.22, 1], [0.5, 2], [1.0, 3]],
		"after": [[0.09, 4], [0.18, 5], [0.29, 6], [0.41, 7], [0.54, 8], [0.68, 9]]},
	"grey_hawk": {"foot": 1.11, "lead": 0.32, "run_lead": 0.2,
		"before": [[0.35, 1], [0.7, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.19, 5], [0.3, 6], [0.4, 7], [0.5, 8]]},
	"gryphon": {"foot": 1.7, "lead": 0.46, "run_lead": 0.46,
		"before": [[0.36, 1], [0.7, 2], [1.0, 3]],
		"after": [[0.11, 4], [0.21, 5], [0.36, 6], [0.48, 7], [0.58, 8]]},
	"seraphim": {"foot": 1.86, "lead": 0.5, "run_lead": 0.42,
		"before": [[0.26, 1], [0.5, 2], [0.9, 3], [1.0, 4]],
		"after": [[0.14, 5], [0.24, 6], [0.36, 7], [0.48, 8], [0.6, 9]]},
	"descended": {"foot": 1.86, "lead": 0.55, "run_lead": 0.0,
		"before": [[0.26, 1], [0.5, 2], [0.9, 3], [1.0, 4]],
		"after": [[0.16, 5], [0.27, 6], [0.4, 7], [0.52, 8], [0.66, 9]]},
	"engine": {"foot": 1.4, "lead": 0.7, "run_lead": 0.0,
		"before": [[0.4, 1], [0.91, 2], [1.0, 3]],
		"after": [[0.08, 4], [0.2, 5], [0.32, 6], [0.5, 7], [1.1, 8], [1.7, 9], [2.3, 10], [2.8, 11], [3.4, 12], [4.1, 13]]},
	"salamander": {"foot": 1.1, "lead": 0.62, "run_lead": 0.0,
		"before": [[0.28, 1], [0.6, 2], [1.0, 3]],
		"after": [[0.12, 4], [0.34, 5], [0.56, 6], [0.8, 7], [0.9, 8], [1.02, 9]]},
	"dryad": {"foot": 1.7, "lead": 0.42, "run_lead": 0.0,
		"before": [[0.4, 1], [0.86, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.24, 5], [0.4, 6], [0.56, 7], [0.7, 8]]},
	"wildfire": {"foot": 1.7, "lead": 0.46, "run_lead": 0.0,
		"before": [[0.3, 1], [0.84, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.2, 5], [0.32, 6], [0.46, 7], [0.6, 8]]},
	"hellpriest": {"foot": 1.5, "lead": 0.52, "run_lead": 0.0,
		"before": [[0.32, 1], [0.86, 2], [1.0, 3]],
		"after": [[0.13, 4], [0.26, 5], [0.4, 6], [0.54, 7], [0.66, 8]]},
	"gnawer": {"foot": 1.1, "lead": 0.22, "run_lead": 0.2,
		"before": [[0.4, 1], [1.0, 2]],
		"after": [[0.1, 3], [0.18, 4], [0.27, 5]]},
	"broodling": {"foot": 1.1, "lead": 0.24, "run_lead": 0.2,
		"before": [[0.3, 1], [0.6, 2], [1.0, 3]],
		"after": [[0.08, 5], [0.15, 6], [0.22, 7], [0.3, 8]]},
	"broodmother": {"foot": 1.2, "lead": 0.75, "run_lead": 0.0,
		"before": [[0.25, 1], [0.5, 2], [0.8, 3], [1.0, 4]],
		"after": [[0.12, 5], [0.26, 6], [0.4, 7], [0.54, 8], [0.7, 9]]},
	"tender": {"foot": 1.7, "lead": 0.6, "run_lead": 0.0,
		"before": [[0.35, 1], [0.86, 2], [1.0, 3]],
		"after": [[0.14, 4], [0.3, 5], [0.46, 6], [0.62, 7], [0.76, 8]]},
	"imp": {"foot": 1.1, "lead": 0.4, "run_lead": 0.0,
		"before": [[0.35, 1], [0.84, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.22, 5], [0.34, 6], [0.46, 7], [0.56, 8]]},
	"gorewheel": {"foot": 1.2, "lead": 0.5, "run_lead": 0.0,
		"before": [[0.4, 1], [0.88, 2], [1.0, 3]],
		"after": [[0.12, 4], [0.24, 5], [0.38, 6], [0.5, 7], [0.62, 8]]},
	"fae": {"foot": 1.1, "lead": 0.26, "run_lead": 0.0,
		"before": [[0.5, 1], [1.0, 2]],
		"after": [[0.09, 3], [0.19, 4], [0.28, 5]]},
	"wisp": {"foot": 1.1, "lead": 0.0, "run_lead": 0.0, "before": [[1.0, 0]], "after": [[0.0, 0]]},  # (it never strikes)
	"golem": {"foot": 1.15, "lead": 0.0, "run_lead": 0.0,
		"before": [[0.15, 1], [0.42, 2], [0.6, 3], [0.76, 4], [0.95, 5], [1.0, 6]],
		"after": [[0.12, 6], [0.28, 7], [0.55, 8], [0.75, 9], [0.95, 10], [1.1, 11]]},
	"hart": {"foot": 1.5, "lead": 0.42, "run_lead": 0.0,
		"before": [[0.4, 1], [1.0, 2]],
		"after": [[0.1, 3], [0.2, 4], [0.32, 5], [0.46, 6], [0.6, 7], [0.72, 8]]},
	"bear": {"foot": 1.25, "lead": 0.55, "run_lead": 0.0,
		"before": [[0.3, 1], [0.88, 2], [1.0, 3]],
		"after": [[0.1, 4], [0.24, 5], [0.38, 6], [0.5, 7], [0.62, 8]]},
	"cleric": {"foot": 1.7, "lead": 0.0, "run_lead": 0.0, "before": [[1.0, 0]], "after": [[0.0, 0]]},  # (she never strikes)
	"mycolid": {"foot": 1.4, "lead": 0.4, "run_lead": 0.0,
		"before": [[0.3, 1], [0.55, 2], [0.9, 3], [1.0, 4]],
		"after": [[0.12, 6], [0.24, 7], [0.36, 8], [0.46, 9], [0.56, 10]]},
	"drudge": {"foot": 1.4, "lead": 0.4, "run_lead": 0.0,
		"before": [[0.25, 1], [0.5, 2], [0.88, 3], [1.0, 4]],
		"after": [[0.08, 6], [0.2, 7], [0.32, 8], [0.42, 9], [0.52, 10]]},
	"worker": {"foot": 1.7, "lead": 0.42, "run_lead": 0.0,
		"before": [[0.2, 1], [0.45, 2], [0.86, 3], [1.0, 4]],
		"after": [[0.05, 5], [0.2, 6], [0.3, 8], [0.4, 9], [0.5, 10], [0.6, 11]]},
}
## The same swing at the rock face, by how far through it he is (it lands at 0.45): [until, frame].
const TOIL := [[0.06, 0], [0.13, 1], [0.2, 2], [0.37, 3], [0.445, 4], [0.49, 5], [0.63, 6], [0.71, 8], [0.8, 9], [0.9, 10], [1.0, 11]]
## ...and a Mycolid's fists or a Drudge's pick, which share one.
const DRUDGERY := [[0.08, 0], [0.15, 1], [0.24, 2], [0.38, 3], [0.445, 4], [0.52, 6], [0.62, 7], [0.72, 8], [0.82, 9], [0.92, 10], [1.0, 11]]
const LABOUR := ["worker", "mycolid", "drudge"]
const CHARGE_TIME := 0.8   # s of galloping to look like a charge (unit.gd is_charging decides one)
const STONE_TIME := 1.5    # s a Souldrinker takes to turn to stone and break
const FALL_TIME := 0.8     # s a drawn death takes
const WHOOSH_TIME := 0.2   # s before a thrust lands that its whoosh starts: the sound's own length
const SWIPE_TIME := 0.28   # the same for a Baloth's claws
## ...and for the others timed to the blow itself: [sound, s before it lands].
const BEFORE_BLOW := {"mage": ["mage_gather", 0.56], "paragon_swordsman": ["paragon_swing", 0.3], "paragon_archer": ["paragon_draw", 0.55], "seraphim": ["seraph_swing", 0.26], "descended": ["seraph_swing", 0.26], "paragon_mage": ["star_gather", 0.74], "gryphon": ["gryphon_stoop", 0.26], "engine": ["engine_strain", 0.6], "salamander": ["beast_inhale", 0.55], "wildfire": ["wildfire_gather", 0.44], "hellpriest": ["wildfire_gather", 0.46], "tender": ["seed_ripen", 0.5], "gorewheel": ["wheel_rev", 0.42]}
const FEATS := ["mage", "grey_hawk", "gryphon", "engine", "worker", "dryad", "wildfire", "hellpriest", "gnawer", "broodling", "broodmother", "tender", "imp", "gorewheel", "fae", "golem", "mycolid", "drudge", "bear", "hart"]  # what feats_fx.gd draws for
const KINDLE := 2.8        # s after an Engine fires that the next shot catches (its frame 12)
const WAKE := 1.25         # s his wake hangs in the air
const SILVERED := Color(0.86, 0.94, 1.0)   # moonlight, off the White Hart
const PLANTED := 0.44      # how far through anchoring an Engine's claws hit the ground
const BLOCK_GAP := 0.3     # s between the rings of a Swordsman's shield
const SOUL_FLIGHT := 0.52  # s a soul takes to reach the Souldrinker (main.gd's "soul" effect)
const TRAIL := 11          # ticks of light behind a running wolf's eyes
## Where a unit's eyes are in each frame of its sheets, in radii: ahead, to its right, up.
const EYES := {"baloth": {
	"": [Vector3(1.74, 0.0, 1.29)],
	"walk": [Vector3(1.99, -0.1, 1.21), Vector3(2.02, 0.4, 1.15), Vector3(1.94, 0.41, 1.12), Vector3(1.93, 0.17, 1.2),
			Vector3(1.99, -0.1, 1.21), Vector3(2.02, -0.4, 1.17), Vector3(1.93, -0.41, 1.1), Vector3(1.92, -0.17, 1.19)],
	"attack": [Vector3(1.75, 0.0, 1.28), Vector3(1.3, 0.62, 1.27), Vector3(0.84, 0.86, 1.29), Vector3(2.22, 0.2, 0.96), Vector3(2.39, -1.12, 0.82),
			Vector3(2.0, -1.66, 0.75), Vector3(1.78, -1.8, 0.8), Vector3(1.95, -0.92, 1.05), Vector3(1.89, -0.19, 1.22)],
	"attack2": [Vector3(1.75, 0.0, 1.28), Vector3(1.3, -0.62, 1.27), Vector3(0.84, -0.86, 1.29), Vector3(2.22, -0.2, 0.96), Vector3(2.39, 1.12, 0.82),
			Vector3(2.0, 1.66, 0.75), Vector3(1.78, 1.8, 0.8), Vector3(1.95, 0.92, 1.05), Vector3(1.89, 0.19, 1.22)],
}, "wolf": {
	"": [Vector3(1.48, 0.00, -0.05)],
	"walk": [Vector3(1.34, 0.00, -0.21), Vector3(1.49, 0.00, -0.15), Vector3(1.50, 0.00, -0.16), Vector3(1.63, 0.00, -0.02),
			Vector3(1.71, 0.00, 0.03), Vector3(1.83, 0.00, -0.22), Vector3(1.79, -0.16, -0.19), Vector3(1.69, -0.07, -0.20),
			Vector3(1.60, 0.00, -0.31), Vector3(1.48, 0.00, -0.32), Vector3(1.39, 0.00, -0.31), Vector3(1.37, -0.07, -0.23)],
	"attack": [Vector3(1.46, 0.00, -0.10), Vector3(1.28, 0.00, -0.57), Vector3(1.45, 0.00, 0.00), Vector3(1.82, 0.00, 0.04),
			Vector3(1.95, 0.00, -0.31), Vector3(1.68, -0.13, -0.46), Vector3(1.60, 0.19, -0.34), Vector3(1.50, 0.00, -0.25)],
}}
const GILT := Color(0.7, 0.83, 1.0)
const STEEL := Color(0.92, 0.96, 1.0)
const HOT := Color(1.0, 0.8, 0.45)
const DUST := Color(0.5, 0.42, 0.3)
const SOUL := Color(0.7, 0.9, 1.0)
## After a blow that another's to follow: [s after it landed, which of the next one's frames], until he draws back for it.
const COIL := [[0.3, 0], [0.46, 1]]
const UNCOIL := [[0.09, 8], [0.18, 9], [0.27, 10]]
const CLAW := Color(0.85, 0.2, 0.45)

var u                     # the unit
var spec: Dictionary
var blows := 0            # struck so far
var heavy := false        # the last blow was a big one
var _covered := -9.0    # when a Bear last showed that he'd covered somebody
var run := 0.0            # s it has been running without a break
var fed := 0.0            # souls still warm in a Souldrinker, 0..3, cooling slowly
var _swell := 0.0         # 1 as a soul goes down, fading
var _souls := []          # s until each soul on its way arrives
var _block := 0.0
var _p := -1.0            # _drawn_back() as of this tick
var _coiled := false      # a Swordsman's blow has gone through and he's staying where it left him: the next comes out of that
var _uncoil := 9.0        # s since he gave that up
var _left := "attack"     # and the blow it was
var _high := false        # what it is attacking is in the air too
var _drift := 0.0         # 0 standing .. 1 on the move: how much of the White Hart's wake there is to see
var _wake := []           # where he's been, newest first: [where, how high, which way, the pose he was in, s ago]
var _landing := 9.0      # s since the White Hart came down
var risen := 1.0          # how far a Baloth has hauled itself up out of the pit, 0..1. Only looks
var _was := 0.0           # how far an Engine was from travelling to anchored, a tick ago
var _swung := false       # this blow's whoosh has been heard
var _wound_down := true   # an Engine's next shot has caught
var _trail := []          # where a running wolf's eyes have been, newest first


static func make(unit):
	for sheet in ["death", "dive", "leap", "attack2", "attack3", "free", "roar", "loose", "setup", "plant", "ride", "death2", "call", "cast"]:
		if unit._tdef.has(sheet):
			UnitTypes.sheet_textures(unit.type_id, sheet, "")  # loaded now, not in the middle of a fight
	if not TYPES.has(unit.type_id):
		return null
	var f = new()
	f.u = unit
	f.spec = TYPES[unit.type_id]
	return f


func _heard() -> bool:
	return u.player_id == u.game.HUMAN or u.game.is_visible_at(u.position)


func _seen() -> bool:
	return u.game.in_view(u.position) and _heard()


func _side() -> float:
	return clampf(u._facing.x * 1.6, -1.0, 1.0)  # facing us or away, it can't lean sideways


func _feet() -> Vector2:
	return u.position + Vector2(0.0, u.radius * spec.foot)


# --- Timing -----------------------------------------------------------------------

func tick(delta: float) -> void:
	_landing += delta
	risen = minf(risen + delta / 0.85, 1.0)
	if u._hart != null:
		_leave_wake(delta)
	if u.type_id == "engine":
		_dig_in()
	run = run + delta if u._moved else maxf(run - delta * 5.0, 0.0)
	_block = maxf(_block - delta, 0.0)
	_swell = maxf(_swell - delta * 2.2, 0.0)
	fed = maxf(fed - delta * 0.12, 0.0)
	for i in _souls.size():
		_souls[i] -= delta
	while not _souls.is_empty() and _souls[0] <= 0.0:
		_souls.pop_front()
		fed = minf(fed + 1.0, 3.0)
		_swell = 1.0
		if _heard():
			u.game.sfx.play("soul_feed", u.position, 1.0 - 0.06 * fed)  # deeper the fuller it is
	_p = _drawn_back()
	if u.type_id == "swordsman":
		_run_together(delta)
	if _p > 0.0 and is_instance_valid(u.target):
		_high = not u.target.is_building and u.target.flying
	if u.type_id == "wolf":
		_leave_trail()
	if u.type_id in ["centaur", "baloth"]:  # timed to the hit itself, coming in or standing
		var before := WHOOSH_TIME if u.type_id == "centaur" else SWIPE_TIME
		var wait := _until_blow()
		if wait > before * 1.5:
			_swung = false
		elif wait <= before and not _swung:
			_swung = true
			if _heard():
				if u.type_id == "centaur":
					u.game.sfx.play("lance_whoosh", u.position, 0.88 if u.is_charging() else 1.0)
				else:
					u.game.sfx.play("baloth_swipe", u.position)
	elif BEFORE_BLOW.has(u.type_id):
		var sound: Array = BEFORE_BLOW[u.type_id]
		var wait := _until_blow()
		if wait > sound[1] * 1.3:
			_swung = false
		elif wait <= sound[1] and not _swung:
			_swung = true
			if _heard():
				u.game.sfx.play(sound[0], u.position)
		if u.type_id == "engine" and not _wound_down and u._attack_age >= KINDLE:
			_wound_down = true
			if _heard():
				u.game.sfx.play("engine_kindle", u.position)
	elif _p < 0.0:
		_swung = false
	elif _p > 0.55 and not _swung:
		_swung = true
		if _heard():
			if u.type_id == "swordsman":
				u.game.sfx.play("blade_swing", u.position, 0.8 if blows % 3 == 2 else 1.0)
			elif u.type_id == "souldrinker" and u._moved:
				u.game.sfx.play("claw_leap", u.position)


## A Swordsman's blows run together: he doesn't come back to his guard after the cut, or the backhand, if there's still
## somebody in front of him, but winds up from where it left him. (After the chop he does.) Left alone for a moment, he starts again from the cut.
func _run_together(delta: float) -> void:
	if u._attack_age > 1.7:
		blows = 0
	var was := _coiled
	_coiled = blows % 3 != 0 and u._attack_age >= COIL[0][0] and not u._moved \
			and u.game.is_valid_target(u.target) and u.gap_to(u.target) <= u.reach()
	if _coiled:
		_left = "attack" if blows % 3 == 1 else "attack2"
	_uncoil = 0.0 if was and not _coiled and u._attack_age > COIL[0][0] and not u._moved else _uncoil + delta


## Seconds until its next blow could land: the rest of its cooldown, or the ground still to cover if
## that takes longer. INF if it isn't on its way to one.
func _until_blow() -> float:
	if not u.game.is_valid_target(u.target) or u.heal_rate > 0.0:
		return INF
	if u.ability == "anchor" and (not u.rooted or u._deploy > 0.0 or u.gap_to(u.target) < u.min_range):
		return INF  # an Engine can't shoot yet
	var gap: float = u.gap_to(u.target) - u.reach()
	if gap <= 0.0:
		return u._cooldown
	if not u._moved or u._facing.dot(u.target.position - u.position) <= 0.0:
		return INF
	return maxf(u._cooldown, gap / maxf(u._speed, 1.0))


## How far it has drawn back for the blow that's coming, 0..1, or -1 if none is.
func _drawn_back() -> float:
	var wait := _until_blow()
	if wait == INF:
		return -1.0
	var lead: float = spec.run_lead if u.gap_to(u.target) > u.reach() else spec.lead
	return 1.0 - wait / lead if wait < lead else -1.0


## The animation to show now and how far into it, [name, phase], or [] for whatever it would show
## anyway.
func anim() -> Array:
	if u.rush_left > 0.0 and u._tdef.has("free"):  # a Wildfire, loose
		return ["free", fposmod(u._cast_clock * 1.9, 1.0)]
	if u.type_id == "engine":
		if u._deploy > 0.0:
			return ["setup", clampf(anchored(), 0.0, 0.999)]
		if not u.rooted:
			return []  # folded up, on the road
		return ["attack", (maxi(pose(), 0) + 0.5) / float(u._tdef.attack_frames)]
	if u.type_id == "saint" and (u.rooted or u._deploy > 0.0) and pose() < 0:
		var ab: Dictionary = UnitTypes.ABILITIES.aegis
		return ["plant", clampf(1.0 - u._deploy / ab.deploy if u.rooted else u._deploy / ab.pack, 0.0, 0.999)]
	if u.type_id == "outrider" and u._moved:  # his arm goes, and the horse doesn't miss a step
		return ["ride", maxf(u._walk, 0.0)] if u._attack_age < 0.34 else []
	if u._seraph != null and u._seraph.busy():
		return ["dive", (u._seraph.frame() + 0.5) / float(u._tdef.dive_frames)]
	if u.type_id == "grey_hawk" and u._moved and u.is_charging() and u._attack_age > 0.5:
		return ["dive", fposmod(u._cast_clock * 2.2, 1.0)]
	if u._hart != null and u._hart.busy():
		var h = u._hart
		if h.leaping >= 0.0:  # (the crouch and the getting up are left to motion())
			return ["leap", clampf((2.0 + 4.0 * h.leaping / h.FLIGHT) / 8.0, 0.0, 0.74)]
		if h.calling > 0.0:
			var c: float = 1.0 - h.calling / h.CALL
			return ["call", clampf(c / h.STAMP * 0.7 if c < h.STAMP else 0.7 + 0.3 * (c - h.STAMP) / (1.0 - h.STAMP), 0.0, 0.999)]
		if h.out() < 1.0:
			return ["", 0.0]  # (hart.gd draws him walking out of the tree)
		var r: float = 1.0 - h.coming / h.REAR
		return ["call", clampf(r / 0.76 * 0.7 if r < 0.76 else 0.7 + 0.3 * (r - 0.76) / 0.24, 0.0, 0.999)]
	if u._hart != null and _landing < 0.26:
		return ["leap", 0.76 if _landing < 0.16 else 0.89]
	if u._bulwark != null and u._bulwark.roaring > 0.0:  # a Bear, up on his hind legs
		return ["roar", clampf(1.0 - u._bulwark.roaring / UnitTypes.ABILITIES.stand_fast.roar, 0.0, 0.999)]
	if u.type_id == "souldrinker" and u._moved and _p >= 0.0 and u._attack_age > spec.after[0][0]:
		return ["leap", clampf(_p, 0.0, 0.999)]
	if LABOUR.has(u.type_id) and u._working:
		var through := _toil()
		for step in (TOIL if u.type_id == "worker" else DRUDGERY):
			if through <= step[0]:
				return ["attack", (step[1] + 0.5) / float(u._tdef.attack_frames)]
	if _coiled:
		var at := 1
		if _p >= 0.0:
			at = 2 if _p <= 0.4 else (3 if _p <= 0.86 else 4)
		elif u._attack_age < COIL[1][0]:
			at = 0
		var after := "attack2" if blows % 3 == 1 else "attack3"
		return [after, (at + 0.5) / float(u._tdef[after + "_frames"])]
	if _uncoil < UNCOIL[-1][0] and not u._moved and _p < 0.0:
		for step in UNCOIL:
			if _uncoil < step[0]:
				return [_left, (step[1] + 0.5) / float(u._tdef[_left + "_frames"])]
	var frame := pose()
	if frame < 0:
		return []
	var sheet := "attack"
	if u._tdef.has("attack2"):  # one side, then the other
		var next: int = blows if _p >= 0.0 and u._attack_age > spec.after[-1][0] else blows - 1
		sheet = ["attack", "attack2", "attack3"][posmod(next, 3 if u._tdef.has("attack3") else 2)]
	return [sheet, (frame + 0.5) / float(u._tdef[sheet + "_frames"])]


## How far an Engine is from travelling (0) to anchored (1).
func anchored() -> float:
	if u._deploy <= 0.0:
		return 1.0 if u.rooted else 0.0
	var ab: Dictionary = UnitTypes.ABILITIES.anchor
	var left: float = u._deploy / float(ab.deploy if u.rooted else ab.pack)
	return clampf(1.0 - left if u.rooted else left, 0.0, 1.0)


## An Engine's claws go into the ground on their way to anchored, and come out of it on the way back.
func _dig_in() -> void:
	var now := anchored()
	if (now >= PLANTED) != (_was >= PLANTED) and _heard():
		for sx in [-1.0, 1.0]:
			for sy in [-1.0, 1.0]:
				var foot: Vector2 = u.position + FeatsFx.on_model(u, Vector3(sx * 0.95, sy * 0.78, 0.0)) + Vector2(0.0, u.radius * 0.75)
				u.game._effects.append(plume(foot, Vector2(sx, sy * 0.4), 3, 12.0, 0.6))
				u.game._effects.append(spray(foot, Vector2(sx * 0.3, -1.0), 5, Color(0.36, 0.26, 0.18), 90.0))
		u.game._shake_at(u.position, 0.28 if u.rooted else 0.12)
	if now >= 0.86 and _was < 0.86 and _heard():  # and it catches
		u.game._effects.append(FeatsFx.belch(u.position + FeatsFx.on_model(u, Vector3(-0.6, 0.0, 0.8)), Vector2.UP))
	_was = now


## The ground an anchored Engine stands on: scorched, split by cracks with fire in them, inside a slowly turning
## broken ring of it. It spreads as the thing sets itself up, and dies back as it packs.
func _draw_hearth() -> void:
	var k := smoothstep(PLANTED, 1.0, anchored())
	if k <= 0.0:
		return
	u.draw_set_transform(Vector2(0.0, u.radius * 0.75), 0.0, Vector2(1.0, 0.72))
	for i in 3:
		Disc.dot(u, Vector2.ZERO, u.radius * (2.5 - 0.45 * i) * (0.5 + 0.5 * k), Color(0.05, 0.025, 0.015, 0.17 * k))
	var beat := 0.75 + 0.25 * sin(u._cast_clock * 2.2)
	for i in 9:
		var a := i * TAU / 9.0 + 0.25 * sin(i * 5.1)
		var way := Vector2.from_angle(a)
		var out: float = u.radius * (1.9 + 0.45 * sin(i * 2.7)) * k
		var crack := PackedVector2Array([way * u.radius * 0.6, way.rotated(0.13) * lerpf(u.radius * 0.6, out, 0.4), way.rotated(-0.1) * lerpf(u.radius * 0.6, out, 0.72), way.rotated(0.05) * out])
		u.draw_polyline(crack, Color(0.75, 0.16, 0.02, 0.55 * k), 2.6)
		u.draw_polyline(crack, Color(1.0, 0.55, 0.14, 0.75 * k * beat), 1.0)
	for i in 6:
		var a: float = i * TAU / 6.0 + u._cast_clock * 0.22
		u.draw_arc(Vector2.ZERO, u.radius * 2.45, a, a + TAU / 6.0 * 0.62 * k, 10, Color(1.0, 0.36, 0.06, 0.6 * k * beat), 1.6)
	u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## How far through a swing of his pick a Worker is, 0..1.
func _toil() -> float:
	var time: float = u._tdef.attack_time
	return fposmod(u._work_clock / time, 1.0)


## The attack frame to show now, or -1 for none.
func pose() -> int:
	var age: float = u._attack_age
	for step in spec.after:
		if age < step[0]:
			return -1 if u._moved and age > spec.after[0][0] else step[1]
	if _p >= 0.0:
		for step in spec.before:
			if _p <= step[0]:
				return step[1]
	return -1


# --- Motion -----------------------------------------------------------------------

## How the whole body moves: [offset (px), lean (radians), stretch].
func motion() -> Array:
	if _hidden():
		return [Vector2.ZERO, 0.0, Vector2(0.001, 0.001)]
	var side := _side()
	var fwd: Vector2 = u._facing
	var hit := exp(-u._attack_age * 9.0)
	var back := smoothstep(0.0, 0.6, _p) if _p > 0.0 else 0.0
	var off := Vector2.ZERO
	var lean := 0.0
	var size := Vector2.ONE
	match u.type_id:
		"paragon_swordsman":  # he never quite touches the ground; and he leans into where he's going
			off = Vector2(0.0, -u._crown.lift())
			if back > 0.0:
				off += fwd * -7.0 * back + Vector2(0.0, -4.0 * back)
				lean = -0.08 * back * side
			elif u._attack_age < 0.9:  # and all of him goes in behind it
				var slow := exp(-u._attack_age * 5.0)
				off += fwd * 17.0 * slow + Vector2(0.0, 5.0 * hit)
				lean = 0.11 * slow * side
				size = Vector2(1.0 + 0.05 * hit, 1.0 - 0.05 * hit)
			if _block > 0.0:
				off -= fwd * 2.0 * pow(_block / BLOCK_GAP, 2.0)
		"paragon_archer", "paragon_mage", "paragon_cleric":
			off = Vector2(0.0, -u._crown.lift())
			var blown := exp(-u._attack_age * 5.0) if u._tdef.damage > 0 else 0.0
			if back > 0.0:  # up, and holding it, just
				off += fwd * -3.5 * back + Vector2(0.0, -5.0 * back)
				if _p > 0.6:
					off += Vector2(sin(u._cast_clock * 71.0), cos(u._cast_clock * 83.0)) * 1.3 * (_p - 0.6)
			elif blown > 0.02:  # the kick of it
				off += fwd * -12.0 * blown * smoothstep(0.0, 0.05, u._attack_age) + Vector2(0.0, -4.0 * hit)
				lean = -0.07 * blown * side
			elif u._healing:
				off.y -= 2.0 + 1.5 * sin(u._cast_clock * 2.6)
		"swordsman":
			if back > 0.0:
				off = fwd * -3.0 * back
				lean = -0.06 * back * side
				size = Vector2(1.0 - 0.02 * back, 1.0 + 0.03 * back)
			elif hit > 0.02:
				var big := hit * (1.6 if heavy else 1.0)
				off = fwd * 1.5 * big  # (the lunge is in the drawing)
				lean = 0.04 * big * side
				size = Vector2(1.0 + 0.04 * big, 1.0 - 0.06 * big)
			elif u._walk >= 0.0:
				var sink := exp(-fposmod(u._walk * 2.0 + 0.5, 1.0) * 5.0)
				size = Vector2(1.0 + 0.01 * sink, 1.0 - 0.03 * sink)
			if _block > 0.0:  # rocked back on its heels behind the shield
				off -= fwd * 3.0 * pow(_block / BLOCK_GAP, 2.0)
		"centaur":
			if back > 0.0:  # up on its haunches
				off = fwd * -5.0 * back + Vector2(0.0, -3.0 * back)
				lean = -0.17 * back * side
			elif hit > 0.02:
				off = fwd * (18.0 if heavy else 12.0) * hit
				lean = 0.07 * hit * side
				size = Vector2(1.0 + 0.07 * hit, 1.0 - 0.05 * hit)
			elif u._walk >= 0.0:  # the rock of a gallop
				var beat: float = u._walk * TAU
				var full := clampf(run / CHARGE_TIME, 0.0, 1.0)
				off = Vector2(0.0, -2.5 * full * absf(sin(beat * 0.5)))
				lean = (0.045 * sin(beat) + 0.03) * full * side
		"souldrinker":
			if back > 0.0:
				if u._moved:  # the leap
					off = Vector2(0.0, -11.0 * sin(clampf(_p, 0.0, 1.0) * PI))
					lean = 0.16 * back * side
				else:
					size = Vector2(1.0 + 0.05 * back, 1.0 - 0.08 * back)
			elif hit > 0.02:
				off = fwd * 8.0 * hit + fwd.orthogonal() * (3.0 if blows % 2 == 0 else -3.0) * hit
				lean = 0.17 * hit * side
			elif u._walk >= 0.0:  # a low, swaying lope
				lean = 0.05 * side + 0.035 * sin(u._walk * TAU)
			else:
				size.y = 1.0 + 0.015 * sin(u._cast_clock * 2.4 + u._hover_phase)  # breathing
			size *= 1.0 + 0.13 * sin(_swell * PI * 0.5) * _swell + 0.015 * fed
		"archer":
			if _p > 0.0:  # hauled back behind the bow, and held there, shaking with it
				off = fwd * -2.6 * back
				size = Vector2(1.0 - 0.015 * back, 1.0 + 0.025 * back)
				if _p > 0.6:
					off += Vector2(sin(u._cast_clock * 71.0), cos(u._cast_clock * 83.0)) * 0.45
			elif hit > 0.02:  # let go: thrown forward out of it, and back onto his heels
				off = fwd * 4.0 * exp(-u._attack_age * 11.0) * cos(u._attack_age * 13.0)
				lean = 0.05 * hit * side
			elif u._walk >= 0.0:  # a slow float to each step
				off = Vector2(0.0, -1.3 * (0.5 - 0.5 * cos(u._walk * 2.0 * TAU)))
				lean = 0.018 * sin(u._walk * TAU)
			else:
				size.y = 1.0 + 0.012 * sin(u._cast_clock * 2.0 + u._hover_phase)  # breathing
		"wolf":
			if back > 0.0:  # it sinks back, then springs
				var go := smoothstep(0.4, 1.0, _p)
				off = fwd * (-4.0 * back * (1.0 - go) + 9.0 * go) + Vector2(0.0, -7.0 * sin(go * PI))
				lean = (-0.05 * back * (1.0 - go) + 0.09 * go) * side
			elif hit > 0.02:
				off = fwd * 9.0 * hit
				lean = 0.07 * hit * side
				size = Vector2(1.0 + 0.05 * hit, 1.0 - 0.05 * hit)
			elif u._walk < 0.0:
				size.y = 1.0 + 0.018 * sin(u._cast_clock * 2.6 + u._hover_phase)  # breathing
		"baloth":
			if back > 0.0:  # it coils away from the blow, then goes with it
				var go := smoothstep(0.9, 1.0, _p)
				off = fwd * (-7.0 * back + 14.0 * go)
				lean = (-0.07 * back + 0.12 * go) * side
				size = Vector2(1.0 - 0.02 * back, 1.0 + 0.03 * back * (1.0 - go))
			elif hit > 0.02:
				var slow := exp(-u._attack_age * 5.0)
				off = fwd * 14.0 * slow + fwd.orthogonal() * (-5.0 if blows % 2 == 0 else 5.0) * hit
				lean = 0.1 * slow * side
				size = Vector2(1.0 + 0.05 * hit, 1.0 - 0.05 * hit)
			elif u._walk >= 0.0:
				var sink := exp(-fposmod(u._walk * 2.0 + 0.5, 1.0) * 4.0)
				size = Vector2(1.0 + 0.015 * sink, 1.0 - 0.035 * sink)
			else:
				size.y = 1.0 + 0.018 * sin(u._cast_clock * 1.7 + u._hover_phase)  # breathing, slow and deep
		"mage":
			var blown := exp(-u._attack_age * 5.5)
			if back > 0.0:  # it lifts him as it fills
				off = fwd * -2.5 * back + Vector2(0.0, -4.0 * back)
				if _p > 0.5:
					off += Vector2(sin(u._cast_clock * 71.0), cos(u._cast_clock * 83.0)) * 0.7 * (_p - 0.5)
			elif blown > 0.02:  # and going, throws him back; he drifts to a stop
				off = fwd * -9.0 * blown * smoothstep(0.0, 0.07, u._attack_age) + Vector2(0.0, -4.0 * hit)
				lean = -0.05 * blown * side
		"salamander":
			if back > 0.0:  # it swells
				off = fwd * -5.0 * back
				lean = -0.04 * back * side
				size = Vector2(1.0 + 0.03 * back, 1.0 + 0.05 * back)
			elif u._attack_age < 0.95:  # and the fire shoves it backwards the whole time it pours
				var pour := clampf((0.85 - u._attack_age) / 0.2, 0.0, 1.0)
				off = fwd * (6.0 * exp(-u._attack_age * 10.0) - 2.5 * pour) + Vector2(sin(u._cast_clock * 67.0), cos(u._cast_clock * 79.0)) * 0.7 * pour
				size = Vector2(1.0 + 0.03 * hit, 1.0 - 0.04 * hit)
			elif u._walk >= 0.0 and not u.flying:
				var sink := exp(-fposmod(u._walk * 2.0 + 0.25, 1.0) * 5.0)
				size = Vector2(1.0 + 0.01 * sink, 1.0 - 0.025 * sink)
			elif not u.flying:
				size.y = 1.0 + 0.022 * sin(u._cast_clock * 1.6 + u._hover_phase)  # breathing, slow and deep
		"dryad":
			if back > 0.0:  # drawn back like a bough
				off = fwd * -3.5 * back
				lean = -0.06 * back * side
			elif hit > 0.02:
				off = fwd * 7.0 * hit
				lean = 0.07 * hit * side
			elif u._walk >= 0.0:  # she glides
				off = Vector2(0.0, -1.0 * (0.5 - 0.5 * cos(u._walk * 2.0 * TAU)))
				lean = 0.02 * sin(u._walk * TAU)
			else:  # a birch in a light wind
				lean = 0.014 * sin(u._cast_clock * 1.3 + u._hover_phase)
		"wildfire":
			var bob := Vector2(0.0, -1.5 - 1.5 * sin(u._cast_clock * 3.1 + u._hover_phase))
			if u.rush_left > 0.0:  # flat out
				return [bob * 2.0, 0.14 * side, Vector2(1.0, 1.0 + 0.05 * sin(u._cast_clock * 31.0))]
			if back > 0.0:  # it rears up over what it's holding
				off = bob + fwd * -4.0 * back + Vector2(0.0, -4.0 * back)
				lean = -0.09 * back * side
				size = Vector2(1.0 - 0.03 * back, 1.0 + 0.07 * back)
			elif hit > 0.02:  # and flares after it
				off = bob + fwd * 9.0 * hit
				lean = 0.13 * hit * side
				size = Vector2(1.0 + 0.06 * hit, 1.0 - 0.07 * hit)
			else:
				off = bob
				lean = 0.07 * side if u._moved else 0.0
				size.y = 1.0 + 0.02 * sin(u._cast_clock * 7.0 + u._hover_phase)  # it's never still
		"hellpriest":
			if back > 0.0:  # up on his toes under all that bone
				off = fwd * -3.0 * back + Vector2(0.0, -2.5 * back)
				lean = -0.08 * back * side
				size = Vector2(1.0 - 0.02 * back, 1.0 + 0.04 * back)
			elif hit > 0.02:  # and it nearly pulls him over
				off = fwd * 7.0 * hit
				lean = 0.1 * hit * side
				size = Vector2(1.0 + 0.04 * hit, 1.0 - 0.06 * hit)
			elif u._walk >= 0.0:  # he hobbles: one good leg
				off = Vector2(0.0, -1.6 * maxf(sin(u._walk * TAU), 0.0))
				lean = 0.055 * sin(u._walk * TAU)
			else:  # muttering, rocking
				lean = 0.022 * sin(u._cast_clock * 1.7 + u._hover_phase)
		"gnawer", "broodling":
			if back > 0.0:  # down on its haunches, and off
				var go := smoothstep(0.45, 1.0, _p)
				off = fwd * (-3.0 * back * (1.0 - go) + 7.0 * go) + Vector2(0.0, -8.0 * sin(go * PI))
				lean = (-0.06 * back * (1.0 - go) + 0.12 * go) * side
			elif hit > 0.02:  # it hangs on and worries at you
				off = fwd * 7.0 * hit + fwd.orthogonal() * sin(u._attack_age * 55.0) * 1.6 * hit
				lean = 0.09 * hit * side
				size = Vector2(1.0 + 0.06 * hit, 1.0 - 0.07 * hit)
			elif u._walk >= 0.0:  # never quite in a straight line
				off = fwd.orthogonal() * 1.3 * sin(u._cast_clock * 5.0 + u._hover_phase) + Vector2(0.0, -1.2 * absf(sin(u._walk * TAU)))
				lean = 0.03 * sin(u._walk * TAU)
			else:  # sniffing: still, then a twitch
				off = fwd * 0.9 * pow(maxf(sin(u._cast_clock * 2.3 + u._hover_phase), 0.0), 12.0)
		"broodmother":
			if back > 0.0:  # she rears, filling
				off = fwd * -8.0 * back + Vector2(0.0, -3.0 * back)
				lean = -0.05 * back * side
				size = Vector2(1.0 + 0.03 * back, 1.0 + 0.04 * back) * (1.0 + 0.008 * sin(u._cast_clock * 40.0) * _p)
			elif u._attack_age < 0.7:  # and it goes, and all that weight comes down after it
				var slow := exp(-u._attack_age * 6.0)
				off = fwd * 10.0 * slow
				lean = 0.05 * hit * side
				size = Vector2(1.0 + 0.05 * slow * cos(u._attack_age * 22.0), 1.0 - 0.06 * slow * cos(u._attack_age * 22.0))
			else:  # brimming: she never stops shifting
				size = Vector2(1.0 + 0.012 * sin(u._cast_clock * 2.1 + u._hover_phase), 1.0 - 0.012 * sin(u._cast_clock * 2.1 + u._hover_phase))
		"tender":
			if back > 0.0:  # like a branch being drawn down
				off = fwd * -3.0 * back
				lean = -0.05 * back * side
				size = Vector2(1.0 - 0.015 * back, 1.0 + 0.03 * back)
			elif hit > 0.02:
				off = fwd * 5.0 * hit
				lean = 0.06 * hit * side
				size = Vector2(1.0 + 0.03 * hit, 1.0 - 0.04 * hit)
			elif u._walk >= 0.0:  # he goes from one foot to the other, and thinks about it
				lean = 0.04 * sin(u._walk * TAU)
				off = Vector2(0.0, -1.1 * absf(sin(u._walk * TAU)))
			else:
				lean = 0.012 * sin(u._cast_clock * 0.9 + u._hover_phase)
				size.y = 1.0 + 0.012 * sin(u._cast_clock * 1.3 + u._hover_phase)
		"imp", "fae":
			var clock: float = u._cast_clock + u._hover_phase * 3.0
			var flit := Vector2(sin(clock * 1.9) * 2.6 + sin(clock * 5.3) * 0.9, sin(clock * 2.7) * 2.2)  # never in one place
			off = flit * (0.4 if u._moved else 1.0)
			if back > 0.0:
				off += fwd * -4.0 * back + Vector2(0.0, -4.0 * back)
				lean = -0.1 * back * side
			elif hit > 0.02:
				off += fwd * (8.0 if u.type_id == "imp" else 4.0) * hit
				lean = 0.14 * hit * side
			elif u._moved:
				lean = 0.09 * side + 0.05 * sin(clock * 3.1)
		"wisp":
			var clock: float = u._cast_clock + u._hover_phase * 3.0
			off = Vector2(sin(clock * 1.1) * 4.0, sin(clock * 1.7) * 3.0 + sin(clock * 0.6) * 1.5)
			size *= 1.0 + 0.06 * sin(clock * 3.3)
		"gorewheel":
			var rattle := Vector2(sin(u._cast_clock * 71.0), cos(u._cast_clock * 83.0))
			if u._wheel != null and u._wheel.rolling():  # over them all: every one a bump
				off = Vector2(0.0, -4.0 * absf(sin(u._cast_clock * 21.0))) + rattle * 0.8
				lean = 0.05 * side + 0.05 * sin(u._cast_clock * 21.0)
			elif back > 0.0:  # held back against its own burners
				off = fwd * -5.0 * back + rattle * 1.2 * _p
			elif hit > 0.02:
				off = fwd * 8.0 * hit + rattle * hit
				size = Vector2(1.0 + 0.05 * hit, 1.0 - 0.06 * hit)
			elif u._walk >= 0.0:
				off = Vector2(0.0, -1.1 * absf(sin(u._walk * 2.0 * TAU))) + rattle * (0.7 if u.is_charging() else 0.25)
				lean = 0.04 * side * clampf(run, 0.0, 1.0)
			else:  # ticking over
				off = rattle * 0.3
		"hart":
			var h = u._hart
			if h.coming > 0.0 and h.out() < 1.0:
				size = Vector2(0.001, 0.001)  # not here yet: see draw_over()
			elif h.leaping >= 0.0:
				off = Vector2(0.0, -h.height())
			elif _landing < 0.3:
				var sunk := exp(-_landing * 11.0)
				size = Vector2(1.0 + 0.06 * sunk, 1.0 - 0.08 * sunk)
			elif back > 0.0:
				off = fwd * -4.0 * back
			elif hit > 0.02:
				off = fwd * 9.0 * hit
			elif u._walk >= 0.0:
				off = Vector2(0.0, -h.height())
			else:  # he's never quite standing on it
				off = Vector2(0.0, -2.0 - 1.6 * sin(u._cast_clock * 1.3 + u._hover_phase))
		"bear":
			if u._bulwark.roaring > 0.0:
				var through: float = 1.0 - u._bulwark.roaring / UnitTypes.ABILITIES.stand_fast.roar
				if through > 0.35 and through < 0.78:
					off = Vector2(sin(u._cast_clock * 63.0), cos(u._cast_clock * 71.0)) * 1.3
				elif through > 0.84:  # and down
					size = Vector2(1.0 + 0.06 * (1.0 - through) * 6.0, 1.0 - 0.07 * (1.0 - through) * 6.0)
			elif back > 0.0:
				off = fwd * -4.0 * back
				lean = -0.05 * back * side
			elif hit > 0.02:
				off = fwd * 9.0 * hit + fwd.orthogonal() * 3.0 * hit
				lean = 0.07 * hit * side
				size = Vector2(1.0 + 0.04 * hit, 1.0 - 0.05 * hit)
			elif u._walk >= 0.0:  # he rolls, from one side to the other
				lean = 0.045 * sin(u._walk * TAU - 0.6)
			else:
				size = Vector2(1.0, 1.0 + 0.014 * sin(u._cast_clock * 1.5 + u._hover_phase))
		"cleric":
			if u._healing:  # it lifts her
				off = Vector2(0.0, -2.2 - 1.2 * sin(u._cast_clock * 2.6 + u._hover_phase))
			elif u._walk >= 0.0:
				off = Vector2(0.0, -0.9 * absf(sin(u._walk * TAU)))
				lean = 0.02 * sin(u._walk * TAU)
			else:
				size.y = 1.0 + 0.012 * sin(u._cast_clock * 2.0 + u._hover_phase)  # breathing
		"worker", "mycolid", "drudge":
			var struck := hit
			if u._working:
				var since: float = (_toil() - 0.45) * float(u._tdef.attack_time)
				struck = exp(-since * 9.0) if since >= 0.0 else 0.0
				back = smoothstep(0.08, 0.3, _toil()) if since < 0.0 else 0.0
			if back > 0.0:  # up on his toes behind it
				off = fwd * -1.5 * back + Vector2(0.0, -1.5 * back)
				lean = -0.05 * back * side
				size = Vector2(1.0 - 0.02 * back, 1.0 + 0.03 * back)
			elif struck > 0.02:
				off = fwd * 3.0 * struck
				lean = 0.07 * struck * side
				size = Vector2(1.0 + 0.04 * struck, 1.0 - 0.06 * struck)
			elif u._walk >= 0.0:  # he rolls as he goes
				lean = 0.045 * sin(u._walk * TAU)
				off = Vector2(0.0, -1.2 * absf(sin(u._walk * TAU)))
			else:
				size.y = 1.0 + 0.016 * sin(u._cast_clock * 1.8 + u._hover_phase)  # breathing
		"grey_hawk":
			if u._moved and u.is_charging():  # it drops as it comes
				off = Vector2(0.0, 5.0 * smoothstep(0.0, 0.5, u._charge - u.charge_time))
			elif _p > 0.0:  # checks, and down on it
				var up := smoothstep(0.0, 0.5, _p)
				var go := smoothstep(0.7, 1.0, _p)
				off = fwd * (-5.0 * up + 15.0 * go) + Vector2(0.0, (-8.0 if not _high else -4.0) * up + (17.0 if not _high else 4.0) * go * go)
				lean = (-0.07 * up + 0.13 * go) * side
			elif u._attack_age < 0.6:  # through, and up out of it
				var slow := exp(-u._attack_age * 6.0)
				off = fwd * (18.0 if heavy else 11.0) * slow + Vector2(0.0, (9.0 if not _high else 0.0) * slow - 7.0 * sin(clampf((u._attack_age - 0.12) / 0.46, 0.0, 1.0) * PI))
				lean = 0.08 * hit * side
			elif u._moved:
				lean = 0.04 * side
		"seraphim":
			if u._seraph.busy():
				off = Vector2(0.0, -u._seraph.height())
				if u._seraph.landed():  # it lands like something thrown
					var hard := exp(-(u._seraph.t - u._seraph.UP - u._seraph.fall) * 12.0)
					size = Vector2(1.0 + 0.1 * hard, 1.0 - 0.13 * hard)
				elif u._seraph.t > u._seraph.UP:
					lean = 0.3 * side
					size = Vector2(1.0 + 0.1 * absf(side), 1.1 - 0.12 * absf(side))
			elif back > 0.0:  # up, and over
				var go := smoothstep(0.85, 1.0, _p)
				off = fwd * (-7.0 * back + 14.0 * go) + Vector2(0.0, (-9.0 if not _high else -3.0) * back + 8.0 * go)
				lean = (-0.07 * back + 0.12 * go) * side
			elif u._attack_age < 0.8:
				var slow := exp(-u._attack_age * 5.5)
				off = fwd * 14.0 * slow + Vector2(0.0, 6.0 * slow if not _high else 0.0)
				lean = 0.1 * slow * side
		"descended":
			if back > 0.0:
				off = fwd * -4.0 * back + Vector2(0.0, -2.0 * back)
				lean = -0.06 * back * side
			elif u._attack_age < 0.8:
				var slow := exp(-u._attack_age * 5.5)
				off = fwd * 11.0 * slow
				lean = 0.1 * slow * side
				size = Vector2(1.0 + 0.03 * hit, 1.0 - 0.04 * hit)
			elif u._walk < 0.0:
				size.y = 1.0 + 0.012 * sin(u._cast_clock * 1.9 + u._hover_phase)
		"gryphon":
			if _high and _p > 0.0:  # at another flyer: it rears back, and goes in level, talons first
				var up := smoothstep(0.0, 0.5, _p)
				var go := smoothstep(0.7, 1.0, _p)
				off = fwd * (-10.0 * up + 21.0 * go) + Vector2(0.0, -9.0 * up + 9.0 * go * go)
				lean = (-0.08 * up + 0.11 * go) * side
			elif _high and u._attack_age < 0.7:  # and beats its way back out
				off = fwd * 11.0 * exp(-u._attack_age * 5.0) + Vector2(0.0, -5.0 * sin(clampf(u._attack_age / 0.6, 0.0, 1.0) * PI))
				lean = 0.05 * hit * side
			elif _p > 0.0:  # up, a hang, and down
				var up := smoothstep(0.0, 0.5, _p)
				var go := smoothstep(0.7, 1.0, _p)
				off = fwd * (-5.0 * up + 19.0 * go) + Vector2(0.0, -11.0 * up + 23.0 * go * go)
				lean = (-0.05 * up + 0.14 * go) * side
			elif u._attack_age < 0.7:
				var slow := exp(-u._attack_age * 6.0)
				off = fwd * 14.0 * slow + Vector2(0.0, 12.0 * slow - 5.0 * sin(clampf((u._attack_age - 0.2) / 0.5, 0.0, 1.0) * PI))
				lean = 0.09 * hit * side
			elif u._moved:
				lean = 0.05 * side
		"engine":
			if back > 0.0:  # everything in it pulling
				off = fwd * -2.5 * back + Vector2(sin(u._cast_clock * 77.0), cos(u._cast_clock * 91.0)) * 0.9 * _p
				size = Vector2(1.0 + 0.02 * back, 1.0 - 0.035 * back)
			elif u._attack_age < 0.9:  # it's kicked back on its claws, which hold
				off = fwd * -4.5 * exp(-u._attack_age * 7.0) + Vector2(0.0, -2.0 * exp(-u._attack_age * 11.0))
				var bounce := exp(-maxf(u._attack_age - 0.2, 0.0) * 8.0) if u._attack_age > 0.2 else 0.0
				size = Vector2(1.0 + 0.05 * bounce, 1.0 - 0.06 * bounce)
			elif u._walk >= 0.0:  # it finds every stone
				off = Vector2(0.0, -1.2 * absf(sin(u._walk * 2.0 * TAU)))
				lean = 0.012 * sin(u._walk * TAU)
	if risen < 1.0:  # drawn up thin out of the ground, then a bit too tall, then itself
		var up := smoothstep(0.12, 0.72, risen)
		var over := sin(clampf((risen - 0.55) / 0.45, 0.0, 1.0) * PI)
		size *= Vector2(lerpf(0.55, 1.0, up) - 0.05 * over, maxf(up, 0.02) + 0.14 * over)
		off.x += 2.0 * sin(risen * 60.0) * (1.0 - risen)
	return [off, lean, size]


## Drawn on the ground under it, before its body.
func draw_under() -> void:
	if u._crown != null:
		u._crown.draw_under()
	if u._hart != null:
		if u._hart.coming > 0.0:
			u.draw_set_transform(-u.position, 0.0, Vector2.ONE)
			u._hart.draw_door(u)
			u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		var up: float = u._hart.height()
		if up > 0.0 and u._hart.out() >= 1.0:  # his shadow stays on the ground
			u.draw_set_transform(_feet() - u.position, 0.0, Vector2(1.0, 0.45))
			Disc.dot(u, Vector2.ZERO, u.radius * (1.5 - up * 0.006), Color(0.05, 0.1, 0.16, 0.2))
			u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		_draw_wake()
	if u.type_id == "engine":
		_draw_hearth()
	if fed > 0.05:
		var f := minf(fed, 1.0)
		u.draw_set_transform(Vector2(0.0, u.radius * spec.foot * 0.8), 0.0, Vector2(1.0, 0.5))
		for i in 4:  # rings of light laid over one another: bright in the middle, no hard edge
			Disc.dot(u, Vector2.ZERO, u.radius * (1.3 + 0.1 * fed) * (1.0 - 0.22 * i), Color(SOUL, 0.03 * f + 0.07 * _swell))
		u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## (See draw_over: he's drawn from other sheets while he takes the crown.)
func _hidden() -> bool:
	return u._crown != null and u._crown.hidden()


## Drawn over its body: the air streaming off a charge that's ready to land; the souls a
## Souldrinker has drunk, still circling.
func draw_over(body: Vector2) -> void:
	if u._crown != null and u._crown.draw_over(body):
		return
	if u._hart != null and u._hart.coming > 0.0 and u._hart.out() < 1.0:
		u.draw_set_transform(-u.position, 0.0, Vector2.ONE)
		u._hart.draw_emerging(u)
		u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	if u.type_id in ["centaur", "grey_hawk"] and u.is_charging() and u._moved:
		for i in 5:
			var ph := fposmod(u._cast_clock * 3.2 + i * 0.37, 1.0)
			var across: Vector2 = u._facing.orthogonal() * (i - 2) * 7.0 + Vector2(0.0, -4.0)
			var from: Vector2 = body + across + u._facing * (18.0 - 52.0 * ph)
			u.draw_line(from, from - u._facing * (10.0 + 8.0 * ph), Color(STEEL, 0.5 * sin(ph * PI)), 1.2)
	if u.type_id in ["seraphim", "descended"]:
		var m := motion()
		Seraph.draw_on(u, body, m, u.radius * spec.foot)
	if u.type_id == "baloth":
		_draw_eyes(body)
	elif u.type_id == "salamander":
		u._beast.draw_over(body)
	elif u.type_id == "mage":
		if _p > 0.0 and u._cast_t < 0.0:
			FeatsFx.gather(u, body, _p)
	elif u.type_id == "paragon_mage":
		if _p > 0.0 and u._cast_t < 0.0:
			ParagonFeats.gather(u, body, _p)
	elif u.type_id == "wildfire":
		_draw_embers(body)
	elif u.type_id == "gorewheel":
		_draw_burners(body)
	elif u.type_id in ["fae", "wisp", "imp"]:
		_draw_sparkle(body)
	elif u.type_id == "tender":
		if _p > 0.0:  # the seed ripens
			var seed_at: Vector2 = body + FeatsFx.on_model(u, Vector3(0.38, 0.25, 0.75).lerp(Vector3(-0.25, 0.3, 1.05), smoothstep(0.0, 0.6, _p)))
			_glow(seed_at, 8.0 * _p, Color(BitsFx.BLOOM, 0.16))
			for i in 6:
				var ph := fposmod(u._cast_clock * 1.6 + i / 6.0, 1.0)
				var way := Vector2.from_angle(i * 2.4 + ph * 3.0) * 17.0 * (1.0 - ph)
				Disc.dot(u, seed_at + way, 1.3 * ph, Color(BitsFx.BLOOM.lightened(0.4), _p * ph))
	elif u.type_id == "broodmother":
		if _p > 0.3 or u._attack_age < 0.5:  # it runs out of the corners of her mouth
			var maw: Vector2 = body + FeatsFx.on_model(u, Vector3(0.95, 0.0, -0.25))
			for i in 4:
				var ph := fposmod(u._cast_clock * 1.7 + i / 4.0, 1.0)
				BitsFx.tear(u, maw + Vector2((i - 1.5) * 3.0, 13.0 * ph * ph), Vector2(0.0, -4.0), 1.4 * (1.0 - ph * 0.6), Color(BitsFx.ICHOR, 1.0 - ph))
	elif u.type_id == "hellpriest":
		if _p > 0.0 and u._cast_t < 0.0:
			var cage: Vector2 = body + FeatsFx.on_model(u, Vector3(0.22, 0.32, 0.45).lerp(Vector3(-0.32, 0.36, 0.65), smoothstep(0.0, 0.5, _p)))
			_glow(cage, 11.0 * _p * (1.0 + 0.12 * sin(u._cast_clock * 43.0)), Color(BitsFx.FLAME, 0.15))
			for i in 5:
				var ph := fposmod(u._cast_clock * 1.8 + i / 5.0, 1.0)
				BitsFx.tear(u, cage + Vector2(sin(i * 2.4 + ph * 4.0) * 5.0, -4.0 - 13.0 * ph), Vector2(0.0, -6.0 * (1.0 - ph)), 2.3 * (1.0 - ph) * _p, Color(BitsFx.HOT.lerp(BitsFx.COAL, ph), 0.8))
	elif u.type_id in ["cleric", "paragon_cleric"]:
		if u._healing and u.target != null:
			_bless(body, u.target, 0.0)
		if u._healing2 and u.game.is_valid_target(u._heal2):
			_bless(body, u._heal2, 1.7)  # out of step with the first
		if u._healing and u._crown != null:
			for i in u._crown._tended.size():
				_bless(body, u._crown._tended[i], 1.7 * (i + 1))
	elif u.type_id == "engine":
		if anchored() > 0.8:  # (on the road its fires are banked)
			FeatsFx.embers(u, body, maxf(_p, 0.0))
	elif u.type_id == "wolf":
		if _trail.size() > 1:
			WolfFx.streak(u, _trail, u.position, WolfFx.light(u.variant), clampf(run * 3.0, 0.0, 1.0))
		_draw_wolf_eyes(body)
	for i in ceili(fed):
		var strength := clampf(fed - i, 0.0, 1.0)
		for j in 4:
			var a: float = u._cast_clock * 2.6 + i * TAU / 3.0 - j * 0.16
			var p := body + Vector2(cos(a) * u.radius * 1.25, sin(a) * u.radius * 0.55 - u.radius * 0.5)
			Disc.dot(u, p, 1.9 - 0.35 * j, Color(SOUL, 0.7 * strength * (1.0 - j * 0.22)))


func _bless(body: Vector2, ally, phase: float) -> void:
	var to: Vector2 = ally.pick_point() - u.position
	FeatsFx.blessing(u, body + FeatsFx.on_model(u, Vector3(0.58, -0.15, 0.46)), to, ally.radius, u._cast_clock + phase, FeatsFx.SILVER if u.heal_targets > 1 or u._crown != null else FeatsFx.GRACE)


## Sparks going up off a Wildfire, or streaming out behind it on the move; and the light of what it's
## about to throw.
func _draw_embers(body: Vector2) -> void:
	var heat: float = 0.0 if u._fire == null else u._fire.heat / 5.0
	if u.rush_left > 0.0:
		heat = 1.0
	if heat > 0.0:  # stoked: light off its irons, and a shimmer over it
		_glow(body - Vector2(0.0, u.radius * 0.6), u.radius * (1.3 + 0.7 * heat) * (1.0 + 0.05 * sin(u._cast_clock * 23.0)), Color(1.0, 0.35, 0.05, 0.07 * heat))
		for i in int(8.0 * heat):
			var ph := fposmod(u._cast_clock * 1.5 + i * 0.618, 1.0)
			var lick: Vector2 = body + Vector2(sin(i * 2.4) * u.radius * 1.1, 4.0 - 24.0 * ph) - u._facing * 18.0 * ph * clampf(run * 4.0, 0.0, 1.0)
			BitsFx.tear(u, lick, Vector2(sin(u._cast_clock * 9.0 + i) * 2.0, -7.0) * (1.0 - ph), 2.6 * (1.0 - ph), Color(BitsFx.HOT.lerp(BitsFx.COAL, ph), 0.7 * (1.0 - ph)))
	var drift: Vector2 = u._facing * -26.0 * clampf(run * 4.0, 0.0, 1.0)
	for i in 7:
		var ph := fposmod(u._cast_clock * (0.9 + 0.13 * (i % 3)) + i * 0.618, 1.0)
		var at: Vector2 = body + Vector2(sin(i * 2.4) * u.radius * 0.9 + sin(ph * 6.0 + i) * 3.0, 5.0 - ph * (34.0 - drift.length() * 0.5)) + drift * ph
		Disc.dot(u, at, 1.5 * (1.0 - ph) + 0.3, Color(BitsFx.HOT.lerp(BitsFx.COAL, ph), 0.9 * sin(ph * PI)))
	if _p > 0.0:
		var fist: Vector2 = body + FeatsFx.on_model(u, Vector3(-0.1, 0.36, 0.3))
		_glow(fist, 9.0 * _p * (1.0 + 0.12 * sin(u._cast_clock * 47.0)), Color(BitsFx.FLAME, 0.16))
		for i in 6:  # fire running down to it
			var ph := fposmod(u._cast_clock * 2.6 + i / 6.0, 1.0)
			var from := Vector2.from_angle(i * 2.4 + 1.0) * (20.0 * (1.0 - ph))
			BitsFx.tear(u, fist + from, from * 0.4, 1.7 * ph * _p, Color(BitsFx.HOT, ph * _p))


## What comes off a small flyer: embers from an Imp, stars from a Fae, light from a Wisp; hanging in the air
## behind them when they're on the move.
func _draw_sparkle(body: Vector2) -> void:
	var moving := clampf(run * 4.0, 0.0, 1.0)
	var count := 9 if u.type_id == "wisp" else 6
	for i in count:
		var ph := fposmod(u._cast_clock * 0.8 + i / float(count), 1.0)
		var key := i * 2.4 + floorf(u._cast_clock * 0.8 + i / float(count)) * 1.7
		var at: Vector2 = body - u._facing * 46.0 * ph * moving + Vector2(sin(key) * 8.0, cos(key * 1.3) * 6.0 + 9.0 * ph)
		var a := sin(ph * PI) * (0.35 + 0.65 * moving)
		match u.type_id:
			"imp":
				Disc.dot(u, at, 1.2 * (1.0 - ph) + 0.3, Color(BitsFx.HOT.lerp(BitsFx.COAL, ph), a))
			"fae":
				BitsFx.star(u, at, 2.6 * (1.0 - 0.5 * ph), key + ph * 2.0, Color(BitsFx.PINK if i % 2 == 0 else BitsFx.FAE.lightened(0.4), a))
			"wisp":
				Disc.dot(u, at, 3.4 * (1.0 - ph), Color(0.5, 0.85, 1.0, 0.16 * a))
				Disc.dot(u, at, 1.3 * (1.0 - ph) + 0.3, Color(0.8, 0.95, 1.0, 0.8 * a))


## A Gorewheel's pipes: they roar once it has its run-up, and go on till it stops.
func _draw_burners(body: Vector2) -> void:
	var rolling: bool = u._wheel != null and u._wheel.rolling()
	var roar := 1.0 if rolling or (u.is_charging() and u._moved) else maxf(_p, 0.0) * 0.7
	if roar <= 0.02:
		return
	for side in [-0.18, 0.18]:
		var pipe: Vector2 = body + FeatsFx.on_model(u, Vector3(-0.8, side, -0.17))
		for i in 5:
			var ph := fposmod(u._cast_clock * 3.4 + i / 5.0 + side, 1.0)
			var way: Vector2 = -u._facing * 24.0 * roar + Vector2(sin(i * 2.4) * 3.0, -7.0)
			BitsFx.tear(u, pipe + way * ph, way * 0.45 * (1.0 - ph), 4.2 * roar * (1.0 - ph), Color(BitsFx.HOT.lerp(BitsFx.COAL, ph), 0.75 * (1.0 - ph)))


## The fire in a Baloth's eyes: a glow over its face, and tongues of it streaming up and away, held
## to the eyes in its sprite through every pose (EYES).
func _draw_eyes(body: Vector2) -> void:
	var way := UnitTypes.sprite_frame(u._facing) * TAU / UnitTypes.SPRITE_DIRS
	var fwd := Vector2(cos(way), sin(way) * 0.82)
	var across := Vector2(-sin(way), cos(way) * 0.82)
	var face := body + _face(motion())
	var toward := clampf(sin(way) + 0.8, 0.0, 1.0)  # from behind there's only the light of it
	var rage := 1.0 + 0.7 * exp(-u._attack_age * 3.0) + (0.5 * _p if _p > 0.0 else 0.0)
	var flicker := 1.0 + 0.14 * sin(u._cast_clock * 19.0 + u._hover_phase) + 0.1 * sin(u._cast_clock * 31.0)
	_glow(face, 6.0 * flicker * rage, Color(1.0, 0.32, 0.04, 0.03 + 0.06 * toward))
	for i in 8:
		var ph := fposmod(u._cast_clock * 1.9 + i / 8.0, 1.0)
		var p: Vector2 = face + across * (2.6 if i % 2 == 0 else -2.6) - fwd * ph * 7.0 + Vector2(sin(ph * 7.0 + i * 2.0) * 1.3, -2.0 - ph * 11.0 * rage)
		var heat := Color(1.0, 0.75, 0.25).lerp(Color(1.0, 0.18, 0.02), ph)
		Disc.dot(u, p, 1.25 * (1.0 - ph) + 0.25, Color(heat, 0.8 * (1.0 - ph) * (0.25 + 0.75 * toward)))


## Between its eyes, from the middle of its body (which `move` has shifted, leant and stretched).
func _face(move: Array) -> Vector2:
	var tracks: Dictionary = EYES[u.type_id]
	var shown: Array = u._anim_state()
	var track: Array = tracks[shown[0]] if tracks.has(shown[0]) else tracks[""]
	var eye: Vector3 = track[clampi(int(shown[1] * track.size()), 0, track.size() - 1)]
	var way := UnitTypes.sprite_frame(u._facing) * TAU / UnitTypes.SPRITE_DIRS
	var fwd := Vector2(cos(way), sin(way) * 0.82)
	var across := Vector2(-sin(way), cos(way) * 0.82)
	var foot := Vector2(0.0, u.radius * spec.foot)
	return foot + ((fwd * eye.x + across * eye.y - Vector2(0.0, eye.z)) * u.radius - foot).rotated(move[1]) * move[2]


## A Dire Wolf's eyes shine: a soft light over its face, brighter as it bites. Its colour is that of
## its eyes and rune, so Blood Moon turns it red.
func _draw_wolf_eyes(body: Vector2) -> void:
	var keen := 1.0 + 0.8 * exp(-u._attack_age * 6.0) + (0.5 * _p if _p > 0.0 else 0.0)
	var breath := 1.0 + 0.15 * sin(u._cast_clock * 3.1 + u._hover_phase)
	_glow(body + _face(motion()), 2.8 * keen * breath, Color(WolfFx.light(u.variant), 0.09))


## Remembers where a running wolf's eyes have been, for the light that streams from them.
func _leave_trail() -> void:
	if run < 0.15 or not u._moved or not _seen():
		if not _trail.is_empty():
			_trail.pop_back()
		return
	var move := motion()
	_trail.push_front(u.position + move[0] + _face(move))
	if _trail.size() > TRAIL:
		_trail.pop_back()


func _glow(at: Vector2, r: float, color: Color) -> void:
	for i in 3:  # laid over one another: bright in the middle, no hard edge
		Disc.dot(u, at, r * (1.0 - 0.28 * i), color)


# --- What happens to it --------------------------------------------------------------

## The walk cycle moved on from `before` to `after` (cycles).
func stepped(before: float, after: float) -> void:
	if not _seen():
		return
	match u.type_id:
		"swordsman":
			if floori(before * 2.0 + 0.5) != floori(after * 2.0 + 0.5):
				u.game.sfx.play("plate_step", u.position)
		"paragon_swordsman", "paragon_archer", "paragon_mage", "paragon_cleric":  # no footsteps
			if floori(before) != floori(after):
				u.game.sfx.play("paragon_glide", u.position)
		"descended":
			if floori(before * 2.0 + 0.5) != floori(after * 2.0 + 0.5):
				u.game.sfx.play("plate_step", u.position, 0.8)
		"grey_hawk":
			if floori(before) != floori(after) and not u.is_charging():
				u.game.sfx.play("hawk_beat", u.position)
		"seraphim":
			if floori(before) != floori(after):
				u.game.sfx.play("seraph_beat", u.position)
		"centaur":
			if floori(before) != floori(after):  # one three-beat fall of hooves a stride
				u.game.sfx.play("gallop", u.position, 1.0 if run > CHARGE_TIME else 0.9)
			if run > CHARGE_TIME * 0.5 and floori(before * 3.0) != floori(after * 3.0):
				u.game._effects.append(plume(_feet() - u._facing * 14.0, -u._facing, 3, 16.0, 0.55))
		"dryad":
			if floori(before * 2.0) != floori(after * 2.0):  # something flowers in each footprint
				u.game._effects.append(FeatsFx.blossom(_feet() + u._facing.orthogonal() * (4.0 if before < 0.5 else -4.0) - u._facing * 3.0, u.variant != ""))
		"hart":  # he touches down once a bound, as if on water; and goes, with a sigh
			if floori(before) != floori(after):
				u.game.sfx.play("hart_step", u.position)
				var touch: Vector2 = _feet() + u._facing * 12.0
				u.game._effects.append(BitsFx.ring(touch, 17.0, SILVERED, 0.9))
				u.game._effects.append(FeatsFx.blossom(touch + u._facing.orthogonal() * randf_range(-6.0, 6.0), false))
			elif floori(before + 0.7) != floori(after + 0.7):
				u.game.sfx.play("hart_float", u.position)
		"bear":
			if floori(before * 2.0) != floori(after * 2.0):
				u.game.sfx.play("bear_step", u.position)
				u.game._effects.append(plume(_feet() - u._facing * 8.0, -u._facing, 2, 9.0, 0.5))
		"gorewheel":
			if floori(before * 1.0) != floori(after * 1.0):
				u.game.sfx.play("wheel_roll", u.position, 1.15 if u.is_charging() else 1.0)
				u.game._effects.append(plume(_feet() - u._facing * 14.0, -u._facing, 3, 15.0, 0.55))
				if u.is_charging():
					u.game._effects.append(BitsFx.burst("flame", _feet() - u._facing * 10.0, -u._facing, 0.8, 4, 20.0, 2.6, 0.5, BitsFx.HOT, BitsFx.COAL, -20.0, 9.0))
		"tender":
			if floori(before * 2.0) != floori(after * 2.0):  # a whole patch comes up behind him
				for i in 3:
					u.game._effects.append(FeatsFx.blossom(_feet() - u._facing * randf_range(2.0, 12.0) + u._facing.orthogonal() * randf_range(-12.0, 12.0), false))
				u.game._effects.append(BitsFx.ring(_feet(), 17.0, BitsFx.BLOOM, 0.8))
		"engine":
			if floori(before * 2.0) != floori(after * 2.0):
				u.game.sfx.play("engine_roll", u.position)
				u.game._effects.append(plume(_feet() - u._facing * 14.0 + u._facing.orthogonal() * randf_range(-11.0, 11.0), -u._facing, 2, 9.0, 0.7))
		"wolf":  # two soft beats a bound: back feet, then front
			if floori(before) != floori(after):
				u.game.sfx.play("wolf_run", u.position)
				u.game._effects.append(plume(_feet() - u._facing * 10.0, -u._facing, 2, 12.0, 0.45))
		"baloth":
			if floori(before * 2.0 + 0.5) != floori(after * 2.0 + 0.5):
				u.game.sfx.play("baloth_step", u.position)
				var side: Vector2 = u._facing.orthogonal() * (5.0 if before < 0.5 else -5.0)
				u.game._effects.append(plume(_feet() + side, -u._facing, 3, 9.0, 0.5))


## A Worker's pick goes in at `at`, into crystal or a building going up.
func toiled(at: Vector2) -> void:
	if not LABOUR.has(u.type_id) or not _seen():
		return
	var way: Vector2 = (at - u.position).normalized()
	var point: Vector2 = u.position + way * (u.radius + 9.0) + Vector2(0.0, 3.0)
	var crystal: bool = u.order == u.Order.GATHER
	if u.type_id == "mycolid":  # it pounds: spores, and a ring in the grass
		u.game._effects.append(BitsFx.burst("dot", point, Vector2.ZERO, 0.0, 7, 55.0, 1.3, 0.8, BitsFx.SPORE.lightened(0.4), BitsFx.SPORE, -40.0))
		u.game._effects.append(BitsFx.ring(point, 13.0, BitsFx.SPORE, 0.35))
	u.game._effects.append(FeatsFx.chips(point, -way, 6, FeatsFx.CRYSTAL if crystal else DUST.lightened(0.15)))
	u.game._effects.append(spray(point, -way, 4, FeatsFx.CRYSTAL.lightened(0.5) if crystal else HOT, 75.0))
	if not crystal:
		u.game._effects.append(plume(point, -way, 2, 8.0, 0.45))


## Its blow lands on `target`, or its shot leaves for it (called before the damage, so the target is
## still there).
func struck(target) -> void:
	blows += 1
	_coiled = false
	heavy = u.is_charging() if u.type_id in ["centaur", "grey_hawk"] else blows % 3 == 0
	_wound_down = false
	var dir: Vector2 = (target.position - u.position).normalized()
	var armoured: bool = target.is_building or target.armor >= 1.0
	var at: Vector2 = u.position + dir * (u.radius + 7.0) + Vector2(0.0, -3.0)
	if not _heard():
		return
	var game = u.game
	if FEATS.has(u.type_id) and not game.in_view(u.position):
		return  # (their sounds are played elsewhere; there's nothing here to see)
	match u.type_id:
		"swordsman":
			if heavy:
				game.sfx.play("sword_heavy", u.position)
			var arc := slash(u.position + Vector2(0.0, -2.0), dir, 1.0 if blows % 3 == 2 else -1.0, 1, 27.0 if heavy else 24.0, 3.4 if heavy else 2.4, STEEL)
			if heavy:
				arc.span = 0.5  # straight down, this one
			game._effects.append(arc)
			game._effects.append(spray(at, dir, (10 if heavy else 6) if armoured else 3, HOT if armoured else STEEL, 95.0))
			if not target.is_building:
				target.jolt(dir * (8.0 if heavy else 4.0))
		"paragon_swordsman":  # one long flat cut, with the vigil's light in it
			ParagonFeats.strike(u, target, at, dir)
			game._effects.append(spray(at, dir, 12 if armoured else 5, HOT if armoured else STEEL, 150.0))
		"paragon_archer", "paragon_mage":
			ParagonFeats.strike(u, target, at, dir)
		"descended":  # the cut stops, and the fire goes on (or there's somebody in the way of it)
			var hand: Vector2 = u.position + Vector2(0.0, -2.0)
			for i in 2:
				game._effects.append(slash(hand, dir, 1.0 if blows % 2 == 0 else -1.0, 1, 38.0 - 6.0 * i, 8.0 - 4.0 * i, GILT if i == 0 else STEEL))
			if u.by_hand:
				var struck_at: Vector2 = target.pick_point() if not target.is_building else at
				game._effects.append(BitsFx.burst("dot", struck_at, dir, 0.8, 12, 200.0, 1.5, 0.5, STEEL, GILT, 200.0))
				game._effects.append(spray(struck_at, dir, 8 if armoured else 3, HOT if armoured else STEEL, 130.0))
				game._shake_at(u.position, 0.22)
				if not target.is_building:
					target.jolt(dir * 11.0)
				return
			game._effects.append(BitsFx.burst("flame", hand + dir * 26.0, dir, 0.7, 12, 190.0, 3.4, 0.45, Color(0.95, 0.98, 1.0), GILT, -60.0))
			game._effects.append(plume(_feet() - dir * 4.0, -dir, 3, 12.0, 0.5))
			game._shake_at(u.position, 0.16)
		"seraphim":
			var hand: Vector2 = u.position - Vector2(0.0, u.FLY_LIFT * 0.55)
			for i in 2:
				game._effects.append(slash(hand, dir, 1.0 if blows % 2 == 0 else -1.0, 1, 37.0 - 6.0 * i, 7.0 - 3.5 * i, GILT if i == 0 else STEEL))
			var struck_at: Vector2 = target.pick_point() if not target.is_building else at
			game._effects.append(BitsFx.burst("dot", struck_at, dir, 0.8, 12, 200.0, 1.5, 0.5, STEEL, GILT, 200.0))
			game._effects.append(spray(struck_at, dir, 7 if armoured else 3, HOT if armoured else STEEL, 120.0))
			game._effects.append(FeatsFx.feathers(hand, 1 + blows % 2, u.FLY_LIFT, u.color))
			game._shake_at(u.position, 0.2)
			if not target.is_building:
				target.jolt(dir * 11.0)
		"centaur":
			if heavy:  # the whole charge arrives at once
				game.sfx.play("lance_charge", u.position)
				game._effects.append(spray(at + dir * 8.0, dir, 14, HOT if armoured else DUST.lightened(0.3), 150.0))
				game._effects.append(plume(_feet() + dir * 10.0, dir, 9, 42.0, 0.7))
				game._shake_at(u.position, 0.5)
			else:
				game._effects.append(spray(at + dir * 8.0, dir, 5, HOT if armoured else STEEL, 90.0))
				game._effects.append(plume(_feet(), -dir, 3, 14.0, 0.4))
			if not target.is_building:
				target.jolt(dir * (17.0 if heavy else 7.0))
			run = 0.0
		"souldrinker":
			game._effects.append(slash(u.position + Vector2(0.0, -4.0), dir, 1.0 if blows % 2 == 0 else -1.0, 3, 24.0, 1.7, CLAW))
			if not target.is_building:
				target.jolt((dir + dir.orthogonal() * (0.6 if blows % 2 == 0 else -0.6)) * 5.0)
		"wolf":
			game._effects.append(WolfFx.bite(target.position + Vector2(0.0, -5.0) - dir * (minf(target.radius, 40.0) * 0.4), dir, WolfFx.light(u.variant)))
			if not target.is_building:
				target.jolt((dir + dir.orthogonal() * (0.7 if blows % 2 == 0 else -0.7)) * 5.0)
		"baloth":  # (whoever is caught in it hangs there a moment: main.gd smash)
			var spin := 1.0 if blows % 2 == 0 else -1.0
			game._effects.append(BalothFx.tears(target.position, dir, spin, u._tdef.smash))
			game._effects.append(slash(u.position + Vector2(0.0, -4.0), dir, spin, 3, 34.0, 2.6, BalothFx.HOT))
			game._effects.append(spray(at, (dir - dir.orthogonal() * spin * 0.8).normalized(), 12, BalothFx.RIM.lightened(0.3), 130.0))
			game._shake_at(u.position, 0.35)
			if target.is_building:
				target.jolt(dir * 4.0)
				game._add_debris(at, Color(0.5, 0.47, 0.42), 11.0)
		"gnawer", "broodling":
			var bitten: Vector2 = target.position + Vector2(0.0, -5.0) - dir * (minf(target.radius, 40.0) * 0.6)
			game._effects.append(slash(bitten - dir * 6.0, dir, 1.0 if blows % 2 == 0 else -1.0, 2, 13.0, 1.1, Color(0.9, 0.85, 0.7) if u.type_id == "gnawer" else BitsFx.ICHOR))
			game._effects.append(BitsFx.burst("drop", bitten, -dir, 1.2, 4, 80.0, 1.0, 0.35, Color(0.5, 0.05, 0.06) if u.type_id == "gnawer" else BitsFx.ICHOR, Color(0.2, 0.02, 0.03) if u.type_id == "gnawer" else BitsFx.ICHOR_DARK, 260.0))
			if not target.is_building:
				target.jolt((dir + dir.orthogonal() * (0.8 if blows % 2 == 0 else -0.8)) * 2.0)
		"broodmother":
			var maw: Vector2 = u.position + FeatsFx.on_model(u, Vector3(0.95, 0.0, -0.25))
			game._effects.append(BitsFx.burst("drop", maw, dir, 0.55, 14, 170.0, 2.0, 0.5, BitsFx.ICHOR, BitsFx.ICHOR_DARK, 300.0))
			game._effects.append(plume(_feet() + dir * 10.0, dir, 5, 18.0, 0.6))
			game._shake_at(u.position, 0.12)
		"wildfire":
			var hand: Vector2 = u.position + FeatsFx.on_model(u, Vector3(0.6, 0.1, 0.05))
			game._effects.append(BitsFx.burst("flame", hand, dir, 0.5, 9, 120.0, 3.2, 0.4, BitsFx.HOT, BitsFx.COAL, -60.0))
			game._effects.append(BitsFx.burst("dot", hand, dir, 0.8, 7, 150.0, 1.1, 0.55, BitsFx.HOT, BitsFx.COAL, 160.0))
		"hart":  # his antlers come right across, and whoever was there goes with them
			if u._tdef.has("herd"):  # (unless he sends others: herd.gd)
				game.sfx.play("hart_float", u.position, 0.8)
				game._effects.append(BitsFx.ring(_feet() + dir * 12.0, 30.0, SILVERED, 0.6))
				game._effects.append(BitsFx.burst("leaf", u.position + dir * 16.0 - Vector2(0.0, 18.0), dir, 0.7, 7, 110.0, 2.8, 0.7, u.color.lightened(0.15), u.color.darkened(0.3), 60.0))
				return
			game._effects.append(Hart.gore(target.position, dir, u._tdef.smash, u.color))  # (on just the ground main.gd smash() catches)
			game._effects.append(BitsFx.burst("leaf", target.position, dir.orthogonal(), 1.1, 12, 120.0, 3.2, 0.7, u.color.lightened(0.15), u.color.darkened(0.3), 70.0))
			game._effects.append(spray(at + dir * 10.0, dir, 8, HOT if armoured else SILVERED, 110.0))
			game._effects.append(plume(_feet() + dir * 12.0, dir, 5, 24.0, 0.6))
			game._shake_at(u.position, 0.18)
			if not target.is_building:
				target.jolt((dir * 0.6 - dir.orthogonal()) * 16.0)
		"bear":
			game._effects.append(slash(u.position + dir * 14.0 + Vector2(0.0, -4.0), dir, 1.0, 4, 28.0, 1.9, Color(0.95, 0.92, 0.85)))
			game._effects.append(spray(at, dir, 6, HOT if armoured else DUST.lightened(0.3), 100.0))
			game._effects.append(plume(_feet() + dir * 8.0, dir, 4, 16.0, 0.55))
			game._shake_at(u.position, 0.12)
			if not target.is_building:
				target.jolt((dir + dir.orthogonal() * -0.7) * 12.0)
		"imp":
			var fist: Vector2 = u.pick_point() + FeatsFx.on_model(u, Vector3(0.4, 0.1, 0.1))
			game._effects.append(BitsFx.burst("flame", fist, dir, 0.5, 5, 80.0, 2.0, 0.3, BitsFx.HOT, BitsFx.COAL, -40.0, 2.0))
		"fae":
			var palm: Vector2 = u.pick_point() + FeatsFx.on_model(u, Vector3(0.4, 0.08, 0.1))
			game._effects.append(BitsFx.burst("star", palm, dir, 0.9, 6, 80.0, 2.6, 0.4, Color.WHITE, BitsFx.PINK, 20.0, 2.0))
		"gorewheel":
			game._effects.append(spray(at + dir * 8.0, dir, 16 if heavy else 8, HOT, 150.0 if heavy else 100.0))
			game._effects.append(plume(_feet() + dir * 10.0, dir, 9 if heavy else 4, 40.0 if heavy else 16.0, 0.7))
			if heavy:
				game.sfx.play("wheel_charge", u.position)
				game._effects.append(BitsFx.burst("flame", at + dir * 6.0, dir, 1.1, 12, 150.0, 4.0, 0.5, BitsFx.HOT, BitsFx.COAL, -60.0, 8.0))
				game._shake_at(u.position, 0.5)
			if not target.is_building:
				target.jolt(dir * (18.0 if heavy else 6.0) + Vector2(0.0, -4.0))
		"tender":
			var crook: Vector2 = u.position + FeatsFx.on_model(u, Vector3(1.0, 0.12, 0.3))
			game._effects.append(BitsFx.burst("dot", crook, dir, 0.9, 8, 90.0, 1.2, 0.6, BitsFx.BLOOM.lightened(0.4), BitsFx.BLOOM, 40.0))
			game._effects.append(FeatsFx.loose_leaves(u.position - Vector2(0.0, u.radius), 3, u.radius * 1.4, Color(0.3, 0.5, 0.15)))
		"hellpriest":
			var cage: Vector2 = u.position + FeatsFx.on_model(u, Vector3(1.0, 0.2, 0.15))
			game._effects.append(BitsFx.burst("flame", cage, dir, 0.6, 8, 90.0, 3.0, 0.4, BitsFx.HOT, BitsFx.COAL, -60.0))
			game._effects.append(BitsFx.burst("smoke", cage, dir, 0.7, 5, 50.0, 4.5, 0.7, FeatsFx.SMOKE, FeatsFx.SMOKE, -50.0))
			game._effects.append(plume(_feet() + dir * 6.0, dir, 3, 10.0, 0.45))
		"worker", "mycolid", "drudge":
			game._effects.append(spray(at, dir, 5, HOT if armoured else STEEL, 80.0))
			if not target.is_building:
				target.jolt(dir * 3.0)
		"dryad":
			game._effects.append(FeatsFx.loose_leaves(u.position - Vector2(0.0, u.radius), 3, u.radius, u.color))
			if u.variant != "":  # and rose petals, with Briarthorn
				game._effects.append(FeatsFx.loose_leaves(u.position - Vector2(0.0, u.radius) + dir * 8.0, 3, u.radius, Color(0.8, 0.08, 0.14)))
		"mage":
			game._effects.append(FeatsFx.shatter(u.position + Vector2(0.0, -4.0) + FeatsFx.on_model(u, Vector3(1.25, 0.12, 0.62)), dir))
		"grey_hawk":
			var flesh: Vector2 = target.pick_point() if not target.is_building else at + dir * 5.0
			game._effects.append(FeatsFx.talons(flesh, dir, 1.0 if blows % 2 == 0 else -1.0, 1.0))
			game._effects.append(spray(flesh, dir, 9 if heavy else 4, HOT if armoured else STEEL, 130.0 if heavy else 90.0))
			if heavy:  # the whole stoop arrives at once
				game.sfx.play("hawk_strike", u.position)
				game._effects.append(FeatsFx.feathers(flesh, 4, u.FLY_LIFT, Color(0.42, 0.46, 0.53)))
				game._effects.append(FeatsFx.gust(target.position + Vector2(0.0, 6.0), 26.0, 9))
				game._shake_at(u.position, 0.22)
			if not target.is_building:
				target.jolt(dir * (14.0 if heavy else 5.0))
		"gryphon":
			var struck_at: Vector2 = target.pick_point() if not target.is_building else at + dir * 6.0
			game._effects.append(FeatsFx.talons(struck_at, dir, 1.0 if blows % 2 == 0 else -1.0, 1.0))
			game._effects.append(FeatsFx.feathers(u.position - Vector2(0.0, u.FLY_LIFT), 2 + randi() % 2, u.FLY_LIFT, u.color))
			if not target.is_building and target.flying:  # up there it's a brawl: no ground to beat the wind off
				if target.type_id == "gryphon":
					game._effects.append(FeatsFx.feathers(struck_at, 3, target.FLY_LIFT, target.color))
				game._effects.append(spray(struck_at, dir, 8, HOT, 110.0))
				target.jolt(dir * 11.0 + Vector2(0.0, -2.0))
				return
			var wind := FeatsFx.gust(u.position + dir * 6.0 + Vector2(0.0, u.radius * 0.5), 34.0, 12)
			wind.t = -0.2  # off the beat that lifts it clear
			game._effects.append(wind)
			game._shake_at(u.position, 0.12)
			if not target.is_building:
				target.jolt(dir * 9.0 + Vector2(0.0, 3.0))
		"engine":
			game._effects.append(FeatsFx.belch(u.position + FeatsFx.on_model(u, Vector3(-0.2, 0.0, 0.7)), dir))
			game._effects.append(FeatsFx.gust(_feet() - Vector2(0.0, 8.0), 46.0, 18))
			game._effects.append(spray(u.position + FeatsFx.on_model(u, Vector3(-0.1, 0.0, 0.8)), dir, 14, HOT, 150.0))
			var down := plume(_feet() + dir * 8.0, dir, 6, 18.0, 0.7)  # its front wheels come back to earth
			down.t = -0.22
			game._effects.append(down)
			game._shake_at(u.position, 0.55)


## Its shot lands at `at`.
func landed(at: Vector2) -> void:
	if not (_heard() and u.game.in_view(at)):
		return
	var way: Vector2 = (at - u.position).normalized()
	match u.type_id:
		"paragon_mage":
			ParagonFeats.landed(u, at)
		"descended":
			u.game._effects.append(BitsFx.burst("flame", at, Vector2.ZERO, 0.0, 14, 95.0, 3.8, 0.55, Color(0.95, 0.98, 1.0), GILT, -80.0))
			u.game._effects.append(BitsFx.burst("dot", at, way, 1.2, 9, 160.0, 1.3, 0.5, STEEL, GILT, 220.0))
			u.game._effects.append(BitsFx.ring(at + Vector2(0.0, 7.0), u._tdef.burst_reach * 1.2, STEEL, 0.4))
		"imp":
			u.game._effects.append(BitsFx.burst("flame", at, Vector2.ZERO, 0.0, 6, 60.0, 2.5, 0.4, BitsFx.HOT, BitsFx.COAL, -70.0))
		"fae":
			u.game._effects.append(BitsFx.burst("star", at, Vector2.ZERO, 0.0, 7, 80.0, 3.2, 0.45, Color.WHITE, BitsFx.FAE, 0.0))
		"tender":  # it bursts, and comes straight up as flowers
			u.game._effects.append(BitsFx.ring(at + Vector2(0.0, 8.0), 24.0, BitsFx.BLOOM, 0.5))
			u.game._effects.append(BitsFx.burst("leaf", at, Vector2.ZERO, 0.0, 10, 90.0, 3.2, 0.7, Color(0.45, 0.85, 0.35), Color(0.2, 0.45, 0.12), 60.0))
			for i in 4:
				u.game._effects.append(FeatsFx.blossom(at + Vector2(randf_range(-14.0, 14.0), 9.0 + randf_range(-6.0, 6.0)), false))
		"broodmother":
			u.game._effects.append(BitsFx.puddle(at + Vector2(0.0, 9.0), 15.0, Color(BitsFx.ICHOR_DARK, 0.75), 3.6))
			u.game._effects.append(BitsFx.puddle(at + Vector2(0.0, 9.0), 11.0, Color(BitsFx.ICHOR, 0.6), 3.2))
			u.game._effects.append(BitsFx.burst("drop", at, Vector2.ZERO, 0.0, 14, 130.0, 2.1, 0.55, BitsFx.ICHOR, BitsFx.ICHOR_DARK, 320.0))
		"hellpriest":
			u.game._effects.append(BitsFx.burst("flame", at, way, 1.4, 11, 85.0, 3.6, 0.5, BitsFx.HOT, BitsFx.COAL, -80.0))
			u.game._effects.append(FeatsFx.chips(at, way, 5, Color(0.8, 0.72, 0.55)))  # bits of skull
		"wildfire":
			u.game._effects.append(BitsFx.burst("flame", at, Vector2.ZERO, 0.0, 10, 70.0, 3.4, 0.5, BitsFx.HOT, BitsFx.COAL, -90.0))
			u.game._effects.append(BitsFx.burst("dot", at, way, 1.2, 8, 130.0, 1.1, 0.5, BitsFx.HOT, BitsFx.COAL, 220.0))


## Where he's just been, while he's on the move.
func _leave_wake(delta: float) -> void:
	for w in _wake:
		w[4] += delta
	while not _wake.is_empty() and _wake[-1][4] > WAKE:
		_wake.pop_back()
	var h = u._hart
	var going: bool = u._moved or h.leaping >= 0.0
	_drift = move_toward(_drift, 1.0 if going else 0.0, delta * (5.0 if going else 4.0))
	if h.coming > 0.0:
		return
	if _wake.is_empty() or _wake[0][0].distance_squared_to(u.position) > 9.0:
		_wake.push_front([u.position, h.height(), u._facing, u._anim_state(), 0.0])


## Moonlight, left hanging in the air behind him: three ribbons of it winding round each other along the line of his
## bounds, breaking up into sparks as they go; and he himself, twice over, fainter and fainter. All of it's behind him, and
## thin enough to see through. Only while he's going somewhere: standing, or fighting, he's just himself.
func _draw_wake() -> void:
	var glow := 0.85 + 0.15 * sin(u._cast_clock * 1.9)
	var middle := Vector2(0.0, 3.0 - u._hart.height())
	if u._hart.coming <= 0.0 or u._hart.out() >= 1.0:
		for i in (9 if _drift > 0.0 else 0):  # beams, turning slowly
			var a: float = i * TAU / 9.0 + u._cast_clock * 0.16
			var beam: Vector2 = Vector2(cos(a), sin(a) * 0.8) * u.radius * (4.0 + 0.7 * sin(u._cast_clock * 1.3 + i * 2.1))
			var wide := beam.orthogonal().normalized() * 5.5
			u.draw_colored_polygon(PackedVector2Array([middle - wide, middle + beam, middle + wide]), Color(1.0, 0.99, 0.93, 0.075 * glow * _drift))
		for i in 14:  # the light he gives off
			Disc.dot(u, middle, u.radius * (3.2 - 0.19 * i), Color(1.0, 1.0, 0.96, 0.034 * glow * u.thin))
	var n := _wake.size()
	if n < 3 or _drift <= 0.0:
		return
	var foot: float = u.radius * float(spec.foot)
	for ghost in [0.34, 0.17]:
		for w in _wake:
			if w[4] >= ghost:
				var at: Vector2 = w[0] - u.position - Vector2(0.0, w[1])
				if at.length() > 10.0:
					UnitTypes.draw_body(u, u.type_id, at, u.radius, w[2], Color(u.color.lerp(SILVERED, 0.5), (0.2 if ghost < 0.2 else 0.11) * _drift), 0.0, w[3][0], w[3][1], u.variant)
				break
	for strand in 3:
		var hue: Color = [SILVERED, Color(0.55, 0.95, 0.95), Color(0.72, 0.7, 1.0)][strand]
		var last := Vector2.ZERO
		for i in n:
			var w: Array = _wake[i]
			var old: float = w[4] / WAKE
			var wave := sin(w[4] * 5.0 + strand * TAU / 3.0 + w[0].x * 0.02) * (4.0 + 9.0 * old)
			var at: Vector2 = w[0] - u.position - w[2] * 14.0 + Vector2(0.0, foot * 0.35 - w[1] - 8.0) + Vector2(0.0, wave)
			if i > 0:
				u.draw_line(last, at, Color(hue, 0.42 * (1.0 - old) * minf(i * 0.25, 1.0) * _drift), (4.2 if strand == 0 else 2.6) * (1.0 - old) + 0.6)
			last = at
	for i in range(1, n, 2):  # sparks, sinking
		var w: Array = _wake[i]
		var old: float = w[4] / WAKE
		var seed_: float = w[0].x * 0.37 + w[0].y * 0.21
		var at: Vector2 = w[0] - u.position + Vector2(sin(seed_) * 9.0, foot * 0.4 - w[1] - 10.0 + cos(seed_ * 1.7) * 13.0 + 12.0 * old)
		var size := (1.0 - old) * (1.4 + 1.6 * absf(sin(w[4] * 9.0 + seed_)))
		u.draw_line(at - Vector2(size * 1.6, 0.0), at + Vector2(size * 1.6, 0.0), Color(SILVERED, 0.8 * (1.0 - old) * _drift), 0.9)
		u.draw_line(at - Vector2(0.0, size * 1.6), at + Vector2(0.0, size * 1.6), Color(SILVERED, 0.8 * (1.0 - old) * _drift), 0.9)


## The White Hart throws his head back on the way in, and the tree answers.
func bellowed() -> void:
	if not _heard():
		return
	u.game.sfx.play("hart_call", u.position)
	for i in 2:
		var wave := BitsFx.ring(_feet(), 46.0 + 26.0 * i, SILVERED if i % 2 == 0 else BitsFx.BLOOM, 0.9)
		wave.t = -0.16 * i
		u.game._effects.append(wave)
	u.game._effects.append(BitsFx.burst("leaf", u.position - Vector2(0.0, 60.0), Vector2.ZERO, 0.0, 26, 130.0, 3.4, 1.5, u.color.lightened(0.2), u.color.darkened(0.2), 40.0, 26.0))


## He gathers himself, and goes.
func leapt() -> void:
	if not _heard():
		return
	u.game.sfx.play("hart_leap", u.position)
	u.game._effects.append(BitsFx.ring(_feet(), 34.0, SILVERED, 0.5))
	u.game._effects.append(plume(_feet() - u._facing * 8.0, -u._facing, 8, 30.0, 0.6))
	u.game._effects.append(BitsFx.burst("leaf", _feet() - Vector2(0.0, 16.0), -u._facing, 0.9, 12, 90.0, 3.0, 0.9, u.color.lightened(0.15), u.color.darkened(0.3), 60.0))


func reared() -> void:
	if _heard():
		u.game.sfx.play("hart_call", u.position, 1.12)


## His feet come down: hard, if he's come down on somebody (landing).
func stamped(landing: bool) -> void:
	if landing:
		_landing = 0.0
	if not _heard():
		return
	var game = u.game
	game.sfx.play("hart_land", u.position)
	game._shake_at(u.position, 0.5 if landing else 0.3)
	game._effects.append(FeatsFx.gust(_feet(), 58.0 if landing else 40.0, 18))
	if landing:
		var reach: float = UnitTypes.ABILITIES.moonleap.radius
		game._effects.append(TreefolkFx.quake(u.position + Vector2(0.0, u.radius * 0.6), u._facing, PI, 20.0, reach))
		game._effects.append(BitsFx.ring(_feet(), reach * 1.1, SILVERED, 0.7))
		for i in 12:
			var a := i * TAU / 12.0
			game._effects.append(FeatsFx.blossom(_feet() + Vector2(cos(a), sin(a) * 0.8) * reach * randf_range(0.5, 1.0), i % 4 == 0))


## A thicket's up.
func sprung(clumps: Array) -> void:
	if not _heard():
		return
	u.game.sfx.play("wildwood", u.game.thickets[-1].pos)
	for p in clumps:
		var puff := plume(p[0], Vector2.UP, 3, 15.0, 0.6)
		puff.t = -p[2]
		u.game._effects.append(puff)
		var leaves := BitsFx.burst("leaf", p[0] - Vector2(0.0, 10.0), Vector2.UP, 1.2, 4, 80.0, 2.8, 0.8, u.color.lightened(0.15), Color(0.2, 0.45, 0.12), 90.0)
		leaves.t = -p[2] - 0.12
		u.game._effects.append(leaves)


## A Bear roars: it goes out over the ground, and what he's guarding stays marked.
func roared() -> void:
	if not _heard():
		return
	u.game.sfx.play("bear_roar", u.position)
	var ab: Dictionary = UnitTypes.ABILITIES.stand_fast
	u.game._effects.append(BitsFx.ward(u, ab.radius, ab.time))
	for i in 3:
		var wave := BitsFx.ring(_feet(), ab.radius * (0.8 + 0.2 * i), BitsFx.GOLD, 0.6)
		wave.t = -0.35 - 0.13 * i
		u.game._effects.append(wave)
	var thump := FeatsFx.gust(_feet(), 40.0, 16)
	thump.t = -float(ab.roar) * 0.86
	u.game._effects.append(thump)


## He takes a share of something meant for `o`. (Now and then: under fire it would never stop.)
func covered(o) -> void:
	var now: float = u._cast_clock
	if absf(now - _covered) < 0.22 or not u.game.in_view(u.position) or not _heard():
		return
	_covered = now
	u.game._effects.append(BitsFx.shield(o.position - Vector2(0.0, o.radius), u.position - Vector2(0.0, u.radius)))


## A Wildfire's irons go.
func unchained() -> void:
	if not u.game.in_view(u.position):
		return
	var iron := Color(0.5, 0.48, 0.5)
	for way in [Vector2.RIGHT, Vector2.UP, Vector2.LEFT, Vector2.DOWN]:
		u.game._effects.append(FeatsFx.chips(u.position - Vector2(0.0, 10.0), way, 6, iron))
	u.game._effects.append(BitsFx.burst("flame", u.position - Vector2(0.0, 6.0), Vector2.ZERO, 0.0, 18, 150.0, 4.6, 0.55, BitsFx.HOT, BitsFx.COAL, -70.0, 8.0))
	u.game._effects.append(BitsFx.ring(_feet(), u._tdef.shrapnel_radius, BitsFx.FLAME, 0.35))
	u.game._shake_at(u.position, 0.3)


## A Gorewheel goes over somebody on its way through.
func crossed(o) -> void:
	if not _heard():
		return
	u.game.sfx.play("wheel_hit", o.position)
	if u.game.in_view(o.position):
		u.game._effects.append(spray(o.position, u._facing, 6, HOT, 110.0))
		u.game._effects.append(plume(o.position + Vector2(0.0, 8.0), u._facing, 4, 22.0, 0.55))


## And into something it can't go over.
func crashed(dir: Vector2) -> void:
	if not _heard():
		return
	u.game.sfx.play("wheel_charge", u.position)
	if u.game.in_view(u.position):
		var nose: Vector2 = u.position + dir * (u.radius + 8.0)
		u.game._effects.append(spray(nose, -dir, 14, HOT, 130.0))
		u.game._effects.append(FeatsFx.chips(nose, -dir, 7, Color(0.45, 0.42, 0.4)))
		u.game._effects.append(FeatsFx.gust(_feet(), 34.0, 12))
		u.game._shake_at(u.position, 0.4)


## It takes a hit: a Swordsman catches it on the shield.
func hurt() -> void:
	if not u.type_id in ["swordsman", "paragon_swordsman"] or _block > 0.0 or u._attack_age < 0.2:
		return
	_block = BLOCK_GAP
	if _seen():
		u.game.sfx.play("shield_block", u.position)
		u.game._effects.append(spray(u.position + u._facing * 10.0 + Vector2(0.0, -4.0), u._facing, 3, HOT, 55.0))


## A soul is on its way to it.
func soul_coming() -> void:
	_souls.append(SOUL_FLIGHT)


## It dies.
func fall() -> void:
	if not _heard():
		return
	var game = u.game
	match u.type_id:
		"swordsman":
			game.sfx.play("knight_fall", u.position)
			game._effects.append(fallen(u, spec.foot, FALL_TIME, -u._facing * 6.0, 2.2))
			game._effects.append(spray(u.position, -u._facing, 5, STEEL, 60.0))
			var thud := plume(_feet() - Vector2(0.0, 5.0), -u._facing, 7, 20.0, 0.7)  # as his back hits
			thud.t = -0.53
			game._effects.append(thud)
		"centaur":
			game.sfx.play("centaur_fall", u.position)
			var slide: Vector2 = u._facing * (34.0 if run > 0.4 else 10.0)  # it goes down with all its speed on
			game._effects.append(fallen(u, spec.foot, FALL_TIME, slide, 2.4))
			for crash in [[0.27, 6, 24.0], [0.53, 11, 38.0]]:  # his chest hits, then all of him
				var dust := plume(_feet() + slide * 0.8 - Vector2(0.0, 10.0), u._facing, crash[1], crash[2], 0.9)
				dust.t = -crash[0]
				game._effects.append(dust)
			game.get_tree().create_timer(0.53, false).timeout.connect(game._shake_at.bind(u.position, 0.4))
		"souldrinker":
			# What it drank gets away, and leaves it stone; and then not even that.
			game.sfx.play("petrify", u.position)
			game._effects.append(fallen(u, spec.foot, STONE_TIME, Vector2.ZERO, STONE_TIME + 1.6))
			var souls := unbound(u, 3 + ceili(fed))
			souls.t = -0.3
			game._effects.append(souls)
			var breaks: float = STONE_TIME * 0.56
			for way in [Vector2.LEFT, Vector2.RIGHT]:
				var grit := FeatsFx.chips(u.position - Vector2(0.0, 6.0), way, 9, Color(0.5, 0.5, 0.5))
				grit.t = -breaks
				game._effects.append(grit)
			var puff := FeatsFx.gust(_feet(), 36.0, 14)
			puff.t = -breaks
			game._effects.append(puff)
			var light := BitsFx.burst("dot", u.position - Vector2(0.0, 10.0), Vector2.ZERO, 0.0, 12, 120.0, 1.7, 0.7, Color.WHITE, SOUL, -60.0)
			light.t = -breaks
			game._effects.append(light)
		"archer":
			game.sfx.play("archer_fall", u.position)
			game._effects.append(fallen(u, spec.foot, 0.85, -u._facing * 5.0, 2.2))
			var settle := plume(_feet(), -u._facing, 4, 14.0, 0.6)
			settle.t = -0.62
			game._effects.append(settle)
		"wolf":
			game.sfx.play("wolf_fall", u.position)
			game._effects.append(fallen(u, spec.foot, 0.6, u._facing * (22.0 if run > 0.3 else 5.0), 2.0))
			var thud := plume(_feet(), u._facing, 5, 18.0, 0.6)
			thud.t = -0.38
			game._effects.append(thud)
		"baloth":
			game.sfx.play("baloth_fall", u.position)
			game._effects.append(BalothFx.devoured(u, spec.foot))
			game.get_tree().create_timer(BalothFx.DEATH_TIME + BalothFx.DEVOUR, false).timeout.connect(game._shake_at.bind(u.position, 0.7))


# --- Effects (main.gd's _effects; drawn by draw_fx) -------------------------------------

## A blade or claws passing: `lines` crescents side by side, sweeping round dir (spin: which way).
static func slash(at: Vector2, dir: Vector2, spin: float, lines: int, reach: float, width: float, color: Color) -> Dictionary:
	return {"kind": "slash", "pos": at, "a": dir.angle(), "spin": spin, "lines": lines, "reach": reach,
			"width": width, "color": color, "t": 0.0, "dur": 0.22}


## Sparks (or grit) thrown forward off a hit, falling as they go.
static func spray(at: Vector2, dir: Vector2, count: int, color: Color, speed: float) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([dir.rotated(randf_range(-0.9, 0.9)) * randf_range(0.35, 1.0) * speed + Vector2(0.0, randf_range(-60.0, -10.0)), randf_range(0.5, 1.0)])
	return {"kind": "spray", "pos": at, "parts": parts, "color": color, "t": 0.0, "dur": 0.38}


## Dust kicked up along dir.
static func plume(at: Vector2, dir: Vector2, count: int, reach: float, dur: float) -> Dictionary:
	var parts := []
	for i in count:
		parts.append([dir.rotated(randf_range(-0.8, 0.8)) * randf_range(0.2, 1.0) * reach, randf_range(3.0, 6.0), randf_range(3.0, 10.0)])
	return {"kind": "plume", "pos": at, "parts": parts, "t": 0.0, "dur": dur}


const LIES := 0.9    # s an ordinary soldier lies there, at most
const ASH := Color(0.36, 0.36, 0.38)   # what its side's colour goes to as it falls: a red or a blue is somebody alive
const GLOOM := 0.45  # and how much the whole of it darkens
const SPENT := 0.55  # how solid a body still looks once it's down, so the eye stays on the living

## A body going down: its drawn death, played over `time` s and sliding by `slide`; then it lies
## there and fades.
static func fallen(unit, foot: float, time: float, slide: Vector2, dur: float) -> Dictionary:
	if unit.supply <= 2:
		dur = minf(dur, time + LIES)  # the rank and file don't litter the field
	return {"kind": "fallen", "pos": unit.position, "type": unit.type_id, "r": unit.radius, "facing": unit._look,
			"color": unit.color, "variant": unit.variant, "foot": foot, "time": time, "slide": slide,
			"t": 0.0, "dur": dur}


## The souls a Souldrinker had in it, getting away.
static func unbound(unit, souls: int) -> Dictionary:
	var parts := []
	for i in souls:
		parts.append([randf() * TAU, randf_range(-1.0, 1.0) * 26.0, randf_range(55.0, 95.0), i * 0.07])
	return {"kind": "unbound", "pos": unit.position, "type": unit.type_id, "r": unit.radius, "facing": unit._look,
			"color": unit.color, "variant": unit.variant, "souls": parts, "t": 0.0, "dur": 1.5}


static func draw_fx(c: CanvasItem, e: Dictionary) -> void:
	var t: float = e.t
	if t < 0.0:
		return  # not yet
	var k: float = t / e.dur
	match e.kind:
		"slash":
			_draw_slash(c, e, k)
		"spray":
			for p in e.parts:
				var life: float = k / p[1]
				if life < 1.0:
					var v: Vector2 = p[0]
					var now: Vector2 = e.pos + v * t + Vector2(0.0, 170.0 * t * t)
					var then: Vector2 = e.pos + v * maxf(t - 0.03, 0.0) + Vector2(0.0, 170.0 * pow(maxf(t - 0.03, 0.0), 2.0))
					c.draw_line(then, now, Color(e.color, 1.0 - life), 1.4)
		"plume":
			var out := 1.0 - (1.0 - k) * (1.0 - k)
			for p in e.parts:
				Disc.dot(c, e.pos + p[0] * out + Vector2(0.0, -p[2] * k), p[1] * (0.6 + 1.1 * k), Color(DUST, 0.26 * (1.0 - k)))
		"fallen":
			var f := clampf(t / e.time, 0.0, 1.0)
			var slid: float = 1.0 - pow(1.0 - clampf(t / (e.time * 1.5), 0.0, 1.0), 2.0)
			var foot := Vector2(0.0, e.r * e.foot)
			var up := 0.0
			if e.get("lift", 0.0) > 0.0:  # shot out of the air (falls.gd)
				up = e.lift * (1.0 - pow(minf(t / e.lands, 1.0), 2.0))
			c.draw_set_transform(e.pos + foot + e.slide * slid - Vector2(0.0, up), 0.0, Vector2.ONE)
			var gone := 0.0 if e.type == "hart" else smoothstep(e.time * 0.35, e.time, t)  # (the White Hart is light: it goes out white)
			UnitTypes.draw_body(c, e.type, -foot, e.r, e.facing, Color(e.color.lerp(ASH, gone), lerpf(1.0, SPENT, smoothstep(e.time * 0.7, e.time + 0.2, t)) * (1.0 - clampf((k - 0.7) / 0.3, 0.0, 1.0))), -GLOOM * gone,
					e.get("sheet", "death"), minf(f, 0.999), e.variant)
			c.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		"unbound":
			_draw_unbound(c, e, t)


static func _draw_slash(c: CanvasItem, e: Dictionary, k: float) -> void:
	var span: float = e.get("span", 1.25)
	var head := lerpf(-span, span, minf(k / 0.45, 1.0))
	var tail := lerpf(-span, span, clampf((k - 0.2) / 0.8, 0.0, 1.0))
	var steps := 12
	for line in e.lines:
		var r: float = e.reach - line * 5.5
		var last := Vector2.ZERO
		for i in steps + 1:
			var f := float(i) / steps
			var a: float = e.a + e.spin * lerpf(tail, head, f)
			var p: Vector2 = e.pos + Vector2(cos(a) * r, sin(a) * r * 0.8)
			if i > 0:  # widest near its leading edge, trailing off to nothing
				var body := sin(f * PI * 0.85 + 0.15)
				c.draw_line(last, p, Color(e.color, 0.45 * f * (1.0 - k)), e.width * 2.4 * body)
				c.draw_line(last, p, Color(e.color.lightened(0.5), 0.95 * f * (1.0 - k)), e.width * 0.8 * body)
			last = p


static func _draw_unbound(c: CanvasItem, e: Dictionary, t: float) -> void:
	for s in e.souls:
		for j in 9:
			var f: float = (t - s[3] - j * 0.022) / 1.3
			if f <= 0.0 or f >= 1.0:
				continue
			var p: Vector2 = e.pos + Vector2(s[1] * f + sin(s[0] + f * 9.0) * 9.0 * f, -s[2] * f * f - 8.0 * f)
			Disc.dot(c, p, 3.0 - 0.28 * j, Color(SOUL, 0.7 * (1.0 - f) * (1.0 - j / 9.0)))
