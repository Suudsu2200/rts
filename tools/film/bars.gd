extends SceneTree
var g; var n := 0; var O := Vector2(2496, 960); var S := OS.get_environment("S") + "/"
var W := Vector2i(int(OS.get_environment("W")), int(OS.get_environment("H")))
func _initialize():
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func _process(_d) -> bool:
	n += 1
	if root.size != W: root.mode = Window.MODE_WINDOWED; root.size = W
	if n == 5:
		g.game_over = true; g.fog_enabled = false; seed(3)
		for c in g.find_children("*", "CanvasLayer", true, false): c.visible = false
		for u in g.units: u.dead = true; u.queue_free()
		g.units.clear(); g._rebuild_grid()
		var ids: Array = Array(OS.get_environment("IDS").split(","))
		for i in ids.size():
			for q in 3:
				var u = g.spawn_unit(g.players[0], ids[i], O + Vector2((i - (ids.size() - 1) * 0.5) * 44 + q * 0.37, (q - 1) * 62)); u.command_stop(); u.hp = u.max_hp * [1.0, 0.55, 0.2][q]; u.selected = true; u.process_mode = Node.PROCESS_MODE_DISABLED
	if n > 5: g.camera.position = O; g.camera.zoom = Vector2.ONE * 1.5; g.camera.reset_smoothing()
	if n == 40: root.get_texture().get_image().save_png(S + OS.get_environment("OUT"))
	if n > 41: quit()
	return false
