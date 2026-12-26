extends SceneTree
var V := OS.get_environment("DIR") == "v"
func R(v: Vector2) -> Vector2: return Vector2(-v.y, v.x) if V else v
# the whole of a 14 v 14 Swordsman battle. args: outdir label [oldart dir]
var g; var n := 0; var a := []; var keep := []; var O := Vector2(2496, 960); var over := 0
func _initialize():
	for x in OS.get_cmdline_user_args(): if not x.begins_with("--"): a.append(x)
	if a.size() > 2:
		for f in DirAccess.get_files_at(a[2]):
			if f.ends_with(".png") and not "preview" in f and not "directions" in f:
				var im := Image.load_from_file(a[2] + "/" + f); im.generate_mipmaps()
				var t := ImageTexture.create_from_image(im); t.take_over_path("res://assets/units/" + f); keep.append(t)
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func _process(_d) -> bool:
	n += 1
	if root.size != Vector2i(800, 640): root.mode = Window.MODE_WINDOWED; root.size = Vector2i(800, 640)
	if n == 5:
		g.game_over = true; g.fog_enabled = false; seed(9)
		for c in g.find_children("*", "CanvasLayer", true, false): c.visible = false
		for u in g.units: u.dead = true; u.queue_free()
		g.units.clear(); g._rebuild_grid()
		for side in 2:
			for i in 14:
				g.spawn_unit(g.players[side], "swordsman", O + R(Vector2((-95 - (i / 7) * 32) * (1 - 2 * side), (i % 7 - 3) * 30)))
		var cl := CanvasLayer.new(); var l := Label.new(); l.text = a[1]; l.position = Vector2(18, 10)
		l.add_theme_font_size_override("font_size", 34); l.add_theme_constant_override("outline_size", 8); l.add_theme_color_override("font_outline_color", Color.BLACK)
		cl.add_child(l); root.add_child(cl)
	if n > 5: g.camera.position = O; g.camera.zoom = Vector2.ONE * 3.0; g.camera.reset_smoothing()
	var k := n - 40
	if k < 0: return false
	var left := [0, 0]
	for u in g.units:
		if u.dead: continue
		var s: int = u.player_id
		left[s] += 1
		if k == 15: u.command_attack_move(Vector2(u.position.x, O.y + (170 if s == 0 else -170)) if V else Vector2(O.x + (170 if s == 0 else -170), u.position.y))
		elif k > 15 and k % 45 == 0 and u.target == null: u.command_attack_move(O)
	if root.get_texture().get_size() != Vector2(800, 640): print("BADSIZE ", k)
	root.get_texture().get_image().save_jpg("%s/battle_%04d.jpg" % [a[0], k + 1], 0.92)
	if k in [150, 260]:
		for u in g.units: u.selected = u.player_id == 0 and k == 150; u.queue_redraw()
	if k % 100 == 0: print("AT %d left %s" % [k, left])
	if left.min() == 0: over += 1
	if over > 45 or k >= int(OS.get_environment("K") if OS.has_environment("K") else "1000"): print("END %d left %s" % [k, left]); quit()
	return false
