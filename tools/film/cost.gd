extends SceneTree
var g; var n := 0; var O := Vector2(2496, 960); var t0 := 0; var cpu := 0.0; var gpu := 0.0; var k := 0
func _initialize():
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func _process(_d) -> bool:
	n += 1
	if n == 5:
		g.game_over = true; g.fog_enabled = false; seed(3)
		for u in g.units: u.dead = true; u.queue_free()
		g.units.clear(); g._rebuild_grid()
		for i in 240:
			var u = g.spawn_unit(g.players[0], ["swordsman", "centaur", "archer", "gnawer"][i % 4], O + Vector2((i % 24 - 11.5) * 34, (i / 24 - 4.5) * 40)); u.command_stop(); u.hp = u.max_hp * 0.6
	if n > 5:
		g.camera.position = O; g.camera.zoom = Vector2.ONE * 1.5
	if n == 60: DisplayServer.window_set_vsync_mode(DisplayServer.VSYNC_DISABLED); Engine.max_fps = 0
	if n == 60:
		if OS.get_environment("ALT") == "1":
			var e := InputEventKey.new(); e.keycode = KEY_ALT; e.physical_keycode = KEY_ALT; e.pressed = true; Input.parse_input_event(e)
		RenderingServer.viewport_set_measure_render_time(root.get_viewport_rid(), true)
		RenderingServer.frame_pre_draw.connect(func():
			if n > 100: cpu += Time.get_ticks_usec() - t0; k += 1)
	if n > 100: gpu += RenderingServer.viewport_get_measured_render_time_gpu(root.get_viewport_rid()) + RenderingServer.viewport_get_measured_render_time_cpu(root.get_viewport_rid())
	if n == 400: print("held ", load("res://health_bars.gd").held(root), " focus ", root.has_focus(), " "); print("COST scripts %.2f ms, rendering %.2f ms a frame" % [cpu / k / 1000.0, gpu / k]); quit()
	t0 = Time.get_ticks_usec()
	return false
