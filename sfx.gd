extends Node2D
## Sound effects, synthesized at startup (no audio files needed).
## play(name, pos) plays a sound at a world position; the camera is the listener, so
## off-screen fights are quieter. Each sound has a voice cap so big battles don't clip.

const RATE := 22050

# name -> max simultaneous voices
const VOICES := {"shot": 8, "heavy": 5, "snipe": 3, "hit": 6, "death": 6, "ready": 2}
const VOLUME_DB := {"shot": -15.0, "heavy": -11.0, "snipe": -9.0, "hit": -18.0, "death": -7.0, "ready": -4.0}

var _streams := {}
var _pools := {}  # name -> Array[AudioStreamPlayer2D]
var _last_play := {}  # name -> msec, to thin out bursts of the same sound in one frame


func _ready() -> void:
	_streams["shot"] = _make(0.11, _shot)
	_streams["heavy"] = _make(0.16, _heavy)
	_streams["snipe"] = _make(0.30, _snipe)
	_streams["hit"] = _make(0.06, _hit)
	_streams["death"] = _make(0.42, _death)
	_streams["ready"] = _make(0.55, _ready_chime)
	for name in _streams:
		var pool: Array = []
		for i in VOICES[name]:
			var p := AudioStreamPlayer2D.new()
			p.stream = _streams[name]
			p.volume_db = VOLUME_DB[name]
			p.max_distance = 1500.0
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
			p.pitch_scale = pitch * randf_range(0.92, 1.08)
			p.play()
			return


# --- Synthesis ---------------------------------------------------------------

func _make(seconds: float, gen: Callable) -> AudioStreamWAV:
	var n := int(seconds * RATE)
	var data := PackedByteArray()
	data.resize(n * 2)
	var rng := RandomNumberGenerator.new()
	rng.seed = 1234
	var state := {"phase": 0.0, "rng": rng, "lp": 0.0}
	for i in n:
		var t := float(i) / RATE
		var v: float = clampf(gen.call(t, t / seconds, state), -1.0, 1.0)
		data.encode_s16(i * 2, int(v * 32000.0))
	var w := AudioStreamWAV.new()
	w.format = AudioStreamWAV.FORMAT_16_BITS
	w.mix_rate = RATE
	w.stereo = false
	w.data = data
	return w


static func _tone(state: Dictionary, freq: float) -> float:
	state.phase = fmod(state.phase + freq / RATE, 1.0)
	return sin(state.phase * TAU)


static func _noise(state: Dictionary, smooth: float) -> float:
	# Low-passed white noise: smooth near 1 = darker.
	state.lp = lerpf(state.rng.randf_range(-1.0, 1.0), state.lp, smooth)
	return state.lp


## Snappy blaster: falling square-ish tone plus a click of noise.
func _shot(t: float, k: float, s: Dictionary) -> float:
	var env := exp(-k * 7.0)
	var tone := signf(_tone(s, lerpf(1400.0, 380.0, sqrt(k)))) * 0.35
	return (tone + _noise(s, 0.3) * 0.5 * exp(-t * 90.0)) * env


## Melee thud: low punchy sine plus a crunchy noise burst.
func _heavy(t: float, k: float, s: Dictionary) -> float:
	var env := exp(-k * 6.0)
	return (_tone(s, lerpf(220.0, 60.0, k)) * 0.8 + _noise(s, 0.6) * 0.7 * exp(-t * 40.0)) * env


## Sniper crack: bright noise snap with a long dark tail.
func _snipe(t: float, k: float, s: Dictionary) -> float:
	var snap := _noise(s, 0.05) * exp(-t * 60.0)
	var tail := _tone(s, lerpf(900.0, 120.0, sqrt(k))) * 0.4 * exp(-k * 5.0)
	return snap * 0.9 + tail


## Impact tick.
func _hit(t: float, _k: float, s: Dictionary) -> float:
	return _noise(s, 0.45) * exp(-t * 70.0)


## Death: noisy pop with a falling boom underneath.
func _death(t: float, k: float, s: Dictionary) -> float:
	var boom := _tone(s, lerpf(170.0, 35.0, sqrt(k))) * exp(-k * 4.0)
	var crack := _noise(s, 0.75) * exp(-t * 14.0)
	return boom * 0.75 + crack * 0.8


## Production finished: bright rising arpeggio with a shimmer.
func _ready_chime(t: float, _k: float, s: Dictionary) -> float:
	var notes := [1046.5, 1318.5, 1568.0, 2093.0]  # C6 E6 G6 C7
	var step := 0.07
	var v := 0.0
	for i in notes.size():
		var nt := t - i * step
		if nt >= 0.0:
			var env := exp(-nt * 7.0) * minf(nt * 400.0, 1.0)
			v += (sin(nt * notes[i] * TAU) + 0.3 * sin(nt * notes[i] * 2.0 * TAU)) * env * 0.3
	return v
