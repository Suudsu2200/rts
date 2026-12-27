extends SceneTree
# Films the Archer: his shot close up (then at half speed), stutter stepping away from a Swordsman, and a fight at the
# match's own zoom. args: outdir. With MOVIE=1 it saves no frames: run it with --write-movie out.avi, which has the sound
# in it (and still plays nothing aloud with --audio-driver Dummy); movie.py makes that an mp4.
var g; var n := 0; var a := []; var O := Vector2(2496, 960); var shot := 0; var scene := -1; var k := 0; var l: Label
var movie := OS.get_environment("MOVIE") == "1"; var man; var foe; var away := Vector2(-1, 0)
const LENGTH := [90, 90, 240, 240]
const SAYS := ["The shot", "The shot, half speed", "Stutter step: run, plant, draw, loose", "At the match's own zoom"]
func _initialize():
	for x in OS.get_cmdline_user_args(): if not x.begins_with("--"): a.append(x)
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func clear():
	for u in g.units: u.dead = true; u.queue_free()
	g.units.clear(); g._rebuild_grid()
func dummy(at: Vector2):
	var u = g.spawn_unit(g.players[1], "swordsman", at); u.max_hp = 90000; u.hp = 90000; u._stunned = 999.0; return u
func begin():
	scene += 1; k = 0
	if scene >= LENGTH.size(): quit(); return
	l.text = SAYS[scene]
	Engine.time_scale = 0.5 if movie and scene == 1 else 1.0
	if scene == 1: return  # the same men, slower
	clear()
	if scene == 0:
		for i in 2:
			var at := O + Vector2(-60, -45 + 80 * i)
			var u = g.spawn_unit(g.players[0], "archer", at)
			u.command_attack(dummy(at + (Vector2(120, 0) if i == 0 else Vector2(95, 60))))
	elif scene == 2:
		man = g.spawn_unit(g.players[0], "archer", O + Vector2(60, 0)); foe = g.spawn_unit(g.players[1], "swordsman", O + Vector2(185, 0))
		foe.max_hp = 900; foe.hp = 900; man.command_attack(foe); foe.command_attack(man)
	else:
		for i in 9: g.spawn_unit(g.players[0], "archer", O + Vector2(-95 - 32 * (i % 2), (i - 4) * 24)).command_attack_move(O)
		for i in 6: g.spawn_unit(g.players[1], "swordsman", O + Vector2(150 + 30 * (i % 2), (i - 2.5) * 32)).command_attack_move(O + Vector2(-95, 0))
func _process(_d) -> bool:
	n += 1
	if root.size != Vector2i(1280, 720): root.mode = Window.MODE_WINDOWED; root.size = Vector2i(1280, 720)
	if n == 5:
		g.game_over = true; g.fog_enabled = false; seed(9)
		for c in g.find_children("*", "CanvasLayer", true, false): c.visible = false
		var cl := CanvasLayer.new(); l = Label.new(); l.position = Vector2(18, 10)
		l.add_theme_font_size_override("font_size", 34); l.add_theme_constant_override("outline_size", 8); l.add_theme_color_override("font_outline_color", Color.BLACK)
		cl.add_child(l); root.add_child(cl)
	if n == 30: begin()
	if n < 30: return false
	if scene >= LENGTH.size(): return false
	g.camera.zoom = Vector2.ONE * (4.0 if scene < 2 else (3.0 if scene == 2 else 1.5))
	g.camera.position = O if scene != 2 or not is_instance_valid(man) else Vector2(man.position.x + 45, O.y)
	g.camera.reset_smoothing()
	if scene == 2 and is_instance_valid(man) and not man.dead and is_instance_valid(foe) and not foe.dead:
		if man.order != man.Order.MOVE and man._attack_age < 0.1: man.command_move(man.position + away * 300)
		elif man.order == man.Order.MOVE and man._attack_age >= 0.65: man.command_attack(foe)
	k += 1
	if k > 8 and not movie:  # (the camera and the first blow settle)
		for i in (2 if scene == 1 else 1):
			shot += 1
			root.get_texture().get_image().save_jpg("%s/battle_%04d.jpg" % [a[0], shot], 0.92)
	if k >= LENGTH[scene] * (2 if movie and scene == 1 else 1): begin()
	return false
