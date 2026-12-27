extends SceneTree
# An Archer shoots standing still; shoots, runs and shoots again; and shoots cold. How long between arrows, how far he gets,
# how long he stood, and whether his draw was drawn. args: type
var g; var n := 0; var O := Vector2(2496, 960); var ty := "archer"; var a; var b; var mode := 0; var t := 0; var shots := []; var ran := 0.0; var was := Vector2.ZERO; var stood := 0; var stands := []; var drawn := 0; var bare := 0; var blows := 0; var first := -1; var killed := false; var walk_drawn := 0; var seen := []
const MODES := ["standing", "stutter", "cold", "next foe"]
func _initialize():
	for x in OS.get_cmdline_user_args(): if not x.begins_with("--"): ty = x
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func foe(at: Vector2):
	var u = g.spawn_unit(g.players[1], "swordsman", at); u.max_hp = 90000; u.hp = 90000; u._stunned = 999.0; return u
func fresh():
	for u in g.units: u.dead = true; u.queue_free()
	g.units.clear(); g._rebuild_grid()
	a = g.spawn_unit(g.players[0], ty, O); a.max_hp = 90000; a.hp = 90000; a._cooldown = 0.0
	b = foe(O + Vector2(110, 0))
	if mode == 3: foe(O + Vector2(100, 40))
	if mode != 2: a.command_attack(b) if mode != 3 else a.command_attack_move(O)
	t = 0; shots = []; stands = []; ran = 0.0; stood = 0; drawn = 0; bare = 0; walk_drawn = 0; blows = a._feel.blows; was = a.position; killed = false
func _physics_process(_d) -> bool:
	n += 1
	if n == 5: g.game_over = true; g.fog_enabled = false; seed(1); fresh()
	if n < 6: return false
	t += 1
	var step: float = a.position.distance_to(was); was = a.position; ran += step
	var fired: bool = a._feel.blows != blows; blows = a._feel.blows
	var p: int = a._feel.pose()
	if shots.size() in [2, 3] and seen.size() < 24: seen.append("run" if a._moved and p < 0 else str(p))
	if a._moved and a._feel._p >= 0.0 and a._attack_age > 0.1: walk_drawn += 1
	if fired:
		shots.append(t); stands.append(stood); stood = 0
		if drawn < 3: bare += 1
		drawn = 0
		if mode == 1: a.command_move(a.position + Vector2(0, -300 if shots.size() % 2 else 300))
		if mode == 3 and shots.size() == 4: b.dead = true; g.units.erase(b); b.queue_free(); g._rebuild_grid()
	else:
		stood = 0 if step > 0.5 else stood + 1
		if p >= 5: drawn += 1
		if mode == 1 and a.order == a.Order.MOVE and a._attack_age >= float(OS.get_environment("RUN") if OS.has_environment("RUN") else "0.65"): a.command_attack(b)
	if t >= 240:
		var gaps := []
		for i in range(1, shots.size()): gaps.append(shots[i] - shots[i - 1])
		print("%-9s %d arrows in 12 s, ticks (0.05 s) between: %s | px run a shot %.0f | first after %d ticks | least stood %s ticks | no draw shown: %d | drawing while running: %d ticks" % [MODES[mode], shots.size(), gaps.slice(0, 8), ran / maxf(shots.size(), 1.0), shots[0] if shots else -1, stands.slice(1).min() if stands.size() > 1 else -1, bare, walk_drawn])
		print("          pictures, a tick each: ", " ".join(seen)); seen = []
		mode += 1
		if mode >= 4: quit()
		else: fresh()
	return false
