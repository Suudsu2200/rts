extends SceneTree
# How many blows land without a wind-up having been drawn. args: type, how many a side
var g; var n := 0; var O := Vector2(2496, 960); var a := []; var last := {}; var seen := {}; var hits := 0; var bare := 0; var far := 0
func _initialize():
	for x in OS.get_cmdline_user_args(): if not x.begins_with("--"): a.append(x)
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func _physics_process(_d) -> bool:
	n += 1
	if n % 400 == 5:
		g.game_over = true; g.fog_enabled = false; seed(n)
		for u in g.units: u.dead = true; u.queue_free()
		g.units.clear(); g._rebuild_grid(); last.clear(); seen.clear()
		for side in 2:
			for i in int(a[1]):
				var u = g.spawn_unit(g.players[side], a[0], O + Vector2((-1 if side == 0 else 1) * (70 + (i % 2) * 34 + randf() * 14), (i - int(a[1]) * 0.5) * 28 + randf() * 8)); u.command_attack_move(O)
	for u in g.units:
		if u.dead or u._feel == null: continue
		if last.has(u) and u._feel.blows != last[u] and u._feel.blows != 0:
			hits += 1
			if seen.get(u, 0) < 3: bare += 1
			if is_instance_valid(u.target) and u.gap_to(u.target) > u.attack_range: far += 1
			seen[u] = 0
		elif u._feel._p >= 0.0: seen[u] = seen.get(u, 0) + 1
		last[u] = u._feel.blows
	if n >= 1600: print("%s %d a side: %d blows, %d with no wind-up drawn (%d landed past plain reach)" % [a[0], int(a[1]), hits, bare, far]); quit()
	return false
