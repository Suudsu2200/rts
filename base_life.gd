extends RefCounted
## A race's main base at work. While it trains, it's busy; when a unit comes out, it shows:
##   Hellmaw         its lake burns up, fire pours from the skull's throat, its eyes flare, hotter
##                   as the birth comes near; then the lake erupts
##   Command Center  a smith hammers at the forge in the yard, chimneys smoke, windows flicker;
##                   then the portcullis goes up on a lit gateway. Its flag always flies
##   Heartgrove      light breathes through its lanterns, motes spiral up out of the pool and the
##                   rune stones light one by one; then light wells from its door and climbs the tree
## Each of these buildings owns one (building.gd _life). Seen and heard only: it reads the queue
## and never touches it.

const UnitTypes = preload("res://unit_types.gd")
## Sprite sheets laid over the building's sprite, on its scale (art/soft/fire.py and life.py).
## early: s before the unit's done that it starts: the Reliquary's doors are open by the time there's anybody to come out of them.
## frame: one frame's size; anchor: where the middle of the footprint is in it. work: [sheet,
## frames, s a loop takes, whether each frame melts into the next]. ready: [sheet, frames, s, sound].
const TYPES := {
	"hellmaw": {"frame": Vector2(280, 300), "anchor": Vector2(140.0, 196.0),
		"work": ["hellmaw_fire", 24, 1.15, true], "ready": ["hellmaw_birth", 18, 0.85, "maw_birth"]},
	"hq": {"frame": Vector2(280, 345), "anchor": Vector2(140.0, 250.7),
		"work": ["hq_work", 24, 1.5, false], "ready": ["hq_ready", 24, 1.7, "gate_opens"]},
	"grove": {"frame": Vector2(300, 450), "anchor": Vector2(150.0, 315.1),
		"work": ["grove_work", 40, 3.0, true], "ready": ["grove_ready", 20, 1.3, "grove_blooms"]},
	# Human: two men sparring; the orrery turning; the armourer at his anvil; horses and something hotter.
	"barracks": {"frame": Vector2(192, 290), "anchor": Vector2(96.0, 190.0),
		"work": ["barracks_work", 40, 2.6, false], "ready": ["barracks_ready", 22, 1.5, "hall_opens"]},
	"tower": {"frame": Vector2(192, 315), "anchor": Vector2(96.0, 215.0),
		"work": ["tower_work", 48, 6.0, false], "ready": ["tower_ready", 22, 1.3, "bolt_lands"]},
	"armory": {"frame": Vector2(192, 305), "anchor": Vector2(96.0, 205.3),
		"work": ["armory_work", 32, 2.0, false], "ready": ["armory_ready", 20, 1.0, "furnace_roars"]},
	"reliquary": {"frame": Vector2(300, 400), "anchor": Vector2(150.0, 262.8),
		"work": ["reliquary_work", 48, 4.6, true], "ready": ["reliquary_ready", 30, 2.1, "reliquary_opens"], "early": 0.8},
	"bestiary": {"frame": Vector2(284, 350), "anchor": Vector2(142.0, 205.0),
		"work": ["bestiary_work", 40, 4.0, false], "ready": ["bestiary_ready", 22, 1.4, "grate_lifts"]},
	# Faedrel: a wolf looking out of the den; the moon dripping into its well; the great bud
	# stirring in its fairy ring; an old tree dozing.
	"hollow": {"frame": Vector2(184, 285), "anchor": Vector2(92.0, 170.9),
		"work": ["hollow_work", 36, 3.6, false], "ready": ["hollow_ready", 20, 1.2, "den_calls"]},
	"moonwell": {"frame": Vector2(184, 311), "anchor": Vector2(92.0, 196.9),
		"work": ["moonwell_work", 32, 2.7, true], "ready": ["moonwell_ready", 20, 1.2, "well_leaps"]},
	"enchanted": {"frame": Vector2(208, 312), "anchor": Vector2(104.0, 196.5),
		"work": ["enchanted_work", 36, 3.4, false], "ready": ["enchanted_ready", 20, 1.2, "gate_flares"]},
	"ancient": {"frame": Vector2(300, 475), "anchor": Vector2(150.0, 330.1),
		"work": ["ancient_work", 40, 4.4, false], "ready": ["ancient_ready", 20, 1.5, "oak_wakes"]},
	# Abyssal: rats in and out of the burrows; the great egg's double heartbeat; the bowl boiling up
	# to the eye; the ram hauled up slowly and dropped.
	"warren": {"frame": Vector2(184, 232), "anchor": Vector2(92.0, 118.9),
		"work": ["warren_work", 36, 2.6, false], "ready": ["warren_ready", 20, 0.95, "litter_out"]},
	"nest": {"frame": Vector2(184, 262), "anchor": Vector2(92.0, 146.9),
		"work": ["nest_work", 28, 1.6, false], "ready": ["nest_ready", 20, 1.0, "egg_bursts"]},
	"altar": {"frame": Vector2(184, 262), "anchor": Vector2(92.0, 150.5),
		"work": ["altar_work", 30, 2.6, true], "ready": ["altar_ready", 20, 1.1, "blood_rises"]},
	"works": {"frame": Vector2(280, 376), "anchor": Vector2(140.0, 214.9),
		"work": ["works_work", 30, 1.7, false], "ready": ["works_ready", 20, 1.0, "forge_roars"]},
}
const COLS := 6                       # frames to a row in every sheet
const UNIT_PX := 40.0                 # texture px per unit of the building models
const TILT := Vector2(0.819, 0.574)   # how far up the screen a unit of depth and of height go
## The faces of the Heartgrove's rune stones, [across, away, up] in model units, in the order they light.
const RUNES := [Vector3(-2.79, -2.97, 0.55), Vector3(-2.9, -1.55, 0.65), Vector3(2.8, -1.32, 0.62), Vector3(2.59, -3.1, 0.52), Vector3(0.78, -3.63, 0.39)]
const RUNE_LIGHT := Color(0.35, 1.0, 0.85)
const FLAG := Vector3(0.0, 2.0, 7.62)  # the head of the Command Center's flag, on its pole
const FLAG_SIZE := Vector2(1.75, 0.82)

var spec: Dictionary
var heat := 0.0       # 0 idle .. 1 as the unit comes out
var done := 0.0       # how far along that unit is, 0..1
var _work: Texture2D
var _ready: Texture2D
var _clock := 0.0     # how far round the loop, in loops
var _since := -1.0    # s since the last unit came out, or -1
var _time := randf() * 10.0


static func make(id: String):
	if not TYPES.has(id):
		return null
	var life = new()
	life.spec = TYPES[id]
	life._work = load("res://assets/buildings/%s.png" % life.spec.work[0])
	life._ready = load("res://assets/buildings/%s.png" % life.spec.ready[0])
	return life


func tick(b, delta: float) -> void:
	_time += delta
	var want := 0.0
	if not b.queue.is_empty() and not b.constructing:
		var t: float = UnitTypes.item(b.queue[0]).time
		done = clampf(b.train_progress / t, 0.0, 1.0)
		if spec.has("early") and _since < 0.0 and b.train_progress >= t - spec.early:
			_open(b)
		want = 0.6 + 0.2 * done + 0.2 * smoothstep(t - 1.5, t, b.train_progress)
	heat = move_toward(heat, want, delta * (1.6 if want > heat else 0.8))
	var pace := 0.75 + 0.45 * heat if b.type_id == "hellmaw" else 1.0
	_clock = fposmod(_clock + delta / spec.work[2] * pace, 1.0) if heat > 0.0 else 0.0
	if _since >= 0.0:
		_since += delta
		if _since > spec.ready[2]:
			_since = -1.0


## A unit has just come out.
func born(b) -> void:
	if not spec.has("early") or _since < 0.0 or _since > spec.early + 0.3:
		_open(b)


func _open(b) -> void:
	_since = 0.0
	if b.player_id == b.game.HUMAN or b.game.is_visible_at(b.position):
		b.game.sfx.play(spec.ready[3], b.position)


## Drawn over its sprite; scale: world px per texture px.
func draw(b, scale: float) -> void:
	if b.constructing:
		return
	if heat > 0.01:
		var frames: int = spec.work[1]
		var at := _clock * frames
		var strong := smoothstep(0.0, 0.85 if b.type_id == "hellmaw" else 0.5, heat)
		_frame(b, _work, int(at) % frames, scale, strong)
		if spec.work[3]:
			_frame(b, _work, (int(at) + 1) % frames, scale, strong * fposmod(at, 1.0) * 0.7)
	if b.type_id == "grove" and heat > 0.01:
		_draw_runes(b, scale)
	if _since >= 0.0:
		var frames: int = spec.ready[1]
		_frame(b, _ready, mini(int(_since / spec.ready[2] * frames), frames - 1), scale, 1.0)
	if b.type_id == "hq":
		_draw_flag(b, scale)


func _frame(b, sheet: Texture2D, k: int, scale: float, alpha: float) -> void:
	var size: Vector2 = spec.frame
	b.draw_texture_rect_region(sheet, Rect2(-spec.anchor * scale, size * scale), Rect2(Vector2(k % COLS, k / COLS) * size, size), Color(1.0, 1.0, 1.0, alpha))


## Where a point of the building's model is on screen, from the middle of its footprint.
func _at(p: Vector3, scale: float) -> Vector2:
	return Vector2(p.x, -(p.y * TILT.x + p.z * TILT.y)) * UNIT_PX * scale


## Each rune stone takes light in its turn: how many are lit is how far along the unit is.
func _draw_runes(b, scale: float) -> void:
	for i in RUNES.size():
		var lit := clampf(done * RUNES.size() - i, 0.0, 1.0) * clampf(heat * 2.0, 0.0, 1.0)
		if lit > 0.0:
			var at := _at(RUNES[i], scale)
			var r := UNIT_PX * scale * (0.42 + 0.05 * sin(_time * 2.4 + i))
			for k in 4:
				b.draw_circle(at, r * (1.0 - 0.22 * k), Color(RUNE_LIGHT, 0.17 * lit))


## The Command Center's flag, in the team colour, waving from its pole.
func _draw_flag(b, scale: float) -> void:
	var px := UNIT_PX * scale
	var from := _at(FLAG, scale)
	var steps := 9
	var above := from
	var below := from + Vector2(0.0, FLAG_SIZE.y * TILT.y * 1.35 * px)
	for i in range(1, steps + 1):
		var f := float(i) / steps
		var swell := sin(f * 6.0 - _time * 5.2) * 0.13 * f + sin(f * 2.6 - _time * 2.1) * 0.07 * f
		var next := from + Vector2(FLAG_SIZE.x * f, swell + 0.12 * f) * px
		var foot := next + Vector2(-0.05 * swell, FLAG_SIZE.y * TILT.y * 1.35 * (1.0 - 0.12 * f)) * px
		var lean := cos(f * 6.0 - _time * 5.2) * (0.3 + 0.7 * f)  # the folds catch the light and lose it
		var tone: Color = b.color.lightened(maxf(lean, 0.0) * 0.28).darkened(maxf(-lean, 0.0) * 0.34)
		b.draw_primitive(PackedVector2Array([above, next, foot, below]), PackedColorArray([tone, tone, tone, tone]), PackedVector2Array())
		above = next
		below = foot
