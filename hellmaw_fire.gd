extends RefCounted
## The Hellmaw at work: while it is making something its lake burns up in tongues of flame, fire
## pours from the skull's throat and its eyes flare, hotter as the birth comes near; then the lake
## erupts and whatever it made climbs out. A Hellmaw owns one of these (building.gd _fire). Seen
## and heard only: it reads the queue and never touches it.

const UnitTypes = preload("res://unit_types.gd")
## Sheets from art/soft/fire.py, on the same scale as the building sprites.
const FIRE := "res://assets/buildings/hellmaw_fire.png"    # a loop of 24
const BIRTH := "res://assets/buildings/hellmaw_birth.png"  # 18, played once
const FRAME := Vector2(280.0, 300.0)
const ANCHOR := Vector2(140.0, 196.0)  # where the middle of the footprint is in a frame
const COLS := 6
const LOOP_TIME := 1.15
const BIRTH_TIME := 0.85

var _fire: Texture2D = load(FIRE)
var _eruption: Texture2D = load(BIRTH)
var heat := 0.0      # 0 cold .. 1 at the moment of birth
var _clock := 0.0    # how far round the loop, in loops
var _birth := -1.0   # s since the last one came out, or -1


func tick(b, delta: float) -> void:
	var want := 0.0
	if not b.queue.is_empty() and not b.constructing:
		var t: float = UnitTypes.item(b.queue[0]).time
		var done := clampf(b.train_progress / t, 0.0, 1.0)
		want = 0.6 + 0.2 * done + 0.2 * smoothstep(t - 1.5, t, b.train_progress)  # it knows what's coming
	heat = move_toward(heat, want, delta * (1.6 if want > heat else 0.8))
	_clock = fposmod(_clock + delta / LOOP_TIME * (0.75 + 0.45 * heat), 1.0)
	if _birth >= 0.0:
		_birth += delta
		if _birth > BIRTH_TIME:
			_birth = -1.0


func born(b) -> void:
	_birth = 0.0
	if b.player_id == b.game.HUMAN or b.game.is_visible_at(b.position):
		b.game.sfx.play("maw_birth", b.position)


## Drawn over its sprite; scale: world px per texture px.
func draw(b, scale: float) -> void:
	if heat > 0.01:  # each frame melts into the next
		var at := _clock * 24.0
		var next := fposmod(at, 1.0)
		var strong := smoothstep(0.0, 0.85, heat)
		_frame(b, _fire, int(at) % 24, scale, strong)
		_frame(b, _fire, (int(at) + 1) % 24, scale, strong * next * 0.7)
	if _birth >= 0.0:
		_frame(b, _eruption, mini(int(_birth / BIRTH_TIME * 18.0), 17), scale, 1.0)


func _frame(b, sheet: Texture2D, k: int, scale: float, alpha: float) -> void:
	b.draw_texture_rect_region(sheet, Rect2(-ANCHOR * scale, FRAME * scale), Rect2(Vector2(k % COLS, k / COLS) * FRAME, FRAME), Color(1.0, 1.0, 1.0, alpha))
