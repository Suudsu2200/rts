extends Node2D
## Sound effects: WAVs in assets/sfx, synthesized by art/audio/make_sfx.py.
## play(name, pos) plays a sound at a world position; the camera is the listener, so off-screen
## fights are quieter. Each sound has a few recorded variants picked at random (with a little
## pitch and volume wobble) and a voice cap so big battles don't turn to mush.

const DIR := "res://assets/sfx/"

## name: [voices, volume dB, hearing distance px]
const SOUNDS := {
	"bow": [6, -10.0, 1500.0],        # archer looses
	"arrow_hit": [6, -13.0, 1300.0],  # arrow lands
	"sword": [5, -6.0, 1500.0],       # swordsman's blow: recorded steel, layered
	"clank": [4, -14.0, 1200.0],      # worker strikes
	"heal": [3, -13.0, 1400.0],       # cleric's blessing
	"death": [6, -9.0, 1600.0],       # a soldier falls
	"collapse": [3, -2.0, 2600.0],    # a building comes down: heard from far off
	"horn": [2, -9.0, 99999.0],       # a unit or building is ready (always heard)
}

var _pools := {}  # name -> Array[AudioStreamPlayer2D]
var _last_play := {}  # name -> msec, to thin out bursts of the same sound in one frame


func _ready() -> void:
	for name in SOUNDS:
		var random := AudioStreamRandomizer.new()
		random.random_pitch = 1.05
		random.random_volume_offset_db = 1.5
		var v := 1
		while ResourceLoader.exists("%s%s_%d.wav" % [DIR, name, v]):
			random.add_stream(-1, load("%s%s_%d.wav" % [DIR, name, v]))
			v += 1
		var spec: Array = SOUNDS[name]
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


func play(name: String, pos: Vector2, pitch := 1.0) -> void:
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
