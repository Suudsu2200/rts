extends SceneTree
# A target steps back as the swing at it begins: how often is it hit? And: does an order still break a swing off? args: type
var g; var n := 0; var O := Vector2(2496, 960); var a; var b; var hp := 0.0; var phase := 0; var t := 0; var hits := {}; var tries := {}; var backs := [0.0, 0.35, 0.55, 0.7]; var j := 0; var ty := "swordsman"; var kept := 0
func _initialize():
	for x in OS.get_cmdline_user_args(): if not x.begins_with("--"): ty = x
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func fresh():
	for u in g.units: u.dead = true; u.queue_free()
	g.units.clear(); g._rebuild_grid()
	a = g.spawn_unit(g.players[0], ty, O); b = g.spawn_unit(g.players[1], "swordsman", O + Vector2(30, 0)); b.max_hp = 9000; b.hp = 9000; a.max_hp = 9000; a.hp = 9000
	a.command_attack(b); phase = 0; t = 0
func _physics_process(_d) -> bool:
	n += 1
	if n == 5: g.game_over = true; g.fog_enabled = false; seed(1); fresh()
	if n < 6: return false
	t += 1
	if OS.get_environment("OLD") == "1": a._swing_on = 0  # as it was without the rule
	var wait: float = backs[j % 4]
	if phase == 0 and a._feel.blows >= 1 and a._cooldown <= a._feel.spec.lead * (1.0 - wait) + 0.001 and a._cooldown > 0.0:
		phase = 1; t = 0; hp = b.hp
		if j < 24: b.command_move(b.position + Vector2(200, 0))
		else: a.command_move(a.position + Vector2(-200, 0))
	elif phase == 1 and t >= 10:
		if j < 24: tries[wait] = tries.get(wait, 0) + 1; hits[wait] = hits.get(wait, 0) + (1 if b.hp < hp else 0)
		elif b.hp < hp: kept += 1
		j += 1
		if j >= 32: print("%s: target walks off this far (0..1) into the wind-up -> hit: %s of %s | ordered away mid-swing, still struck: %d of 8" % [ty, hits, tries, kept]); quit()
		else: fresh()
	return false
