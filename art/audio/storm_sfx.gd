extends SceneTree
## Makes the Arcane Tempest's sounds, storm_*.wav, out of noise:  godot --headless --path . -s res://art/audio/storm_sfx.gd

const RATE := 44100
var rng := RandomNumberGenerator.new()


func _initialize() -> void:
	for v in 3:
		rng.seed = 100 + v
		_save("storm_gather_%d" % (v + 1), _make(0.42, func(t): return pow(t / 0.36, 1.6) * (1.0 - smoothstep(0.36, 0.42, t)), 0.35, 0.5, 90.0 + 6.0 * v, 0.35))
		_save("storm_lash_%d" % (v + 1), _make(1.3, func(t): return exp(-t * 14.0) + 0.6 * smoothstep(0.0, 0.03, t) * (1.0 - smoothstep(0.36, 0.5, t)) + 0.2 * exp(-t * 2.6), 1.0, 0.8, 62.0 + 5.0 * v, 0.6))
		_save("storm_hit_%d" % (v + 1), _make(0.28, func(t): return exp(-t * 17.0), 1.0, 0.7, 150.0 + 20.0 * v, 0.15))
		_save("storm_gone_%d" % (v + 1), _make(1.6, func(t): return smoothstep(0.0, 0.12, t) * exp(-t * 2.6), 0.4, 0.95, 48.0 + 4.0 * v, 0.9))
	quit()


## shape: how loud, t s in. arc: how much crackle; wind: how much breath under it; hum: Hz; low: how much rumble.
func _make(long: float, shape: Callable, arc: float, wind: float, hum: float, low: float) -> PackedFloat32Array:
	var out := PackedFloat32Array()
	var n := int(long * RATE)
	out.resize(n)
	var snap := 0.0          # a crackle, dying away
	var hiss := 0.0
	var breath := 0.0
	var rumble := 0.0
	var top := 0.001
	for i in n:
		var t := i / float(RATE)
		var white := rng.randf_range(-1.0, 1.0)
		if rng.randf() < 190.0 / RATE:
			snap = rng.randf_range(0.4, 1.0)
		snap *= 0.9965
		hiss += 0.55 * (white - hiss)
		breath += 0.06 * (white - breath)
		rumble += 0.008 * (white - rumble)
		var buzz := signf(sin(t * TAU * hum)) * 0.5 + sin(t * TAU * hum * 2.01) * 0.5
		out[i] = (arc * snap * (hiss * 0.9 + buzz * 0.35) + wind * breath * 1.4 + low * rumble * 7.0) * float(shape.call(t))
		top = maxf(top, absf(out[i]))
	for i in n:
		out[i] = out[i] / top * 0.85 * minf(1.0, (n - i) / 400.0)
	return out


func _save(name: String, wave: PackedFloat32Array) -> void:
	var bytes := PackedByteArray()
	bytes.resize(wave.size() * 2)
	for i in wave.size():
		bytes.encode_s16(i * 2, int(wave[i] * 32767.0))
	var s := AudioStreamWAV.new()
	s.format = AudioStreamWAV.FORMAT_16_BITS
	s.mix_rate = RATE
	s.data = bytes
	print("SAVED ", name, " ", s.save_to_wav(ProjectSettings.globalize_path("res://assets/sfx/%s.wav" % name)), " ", wave.size() / float(RATE), " s")
