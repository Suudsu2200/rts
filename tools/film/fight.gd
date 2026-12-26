extends SceneTree
# fights between basic units. args: list of a:na:b:nb[:mode[:site]] ; mode: none|kite (side a stutter-steps)|up (upgrades both)
# site: open|choke. Each is fought 3 times.
var g; var jobs := []; var J = null; var n := 0; var t0 := 0; var A := []; var B := []; var up := 0.0; var ups := 0; var res := []; var O; var CH = null
func _initialize():
	for a in OS.get_cmdline_user_args():
		if a.contains(":"): for k in 3: jobs.append([a, k])
	load("res://game_settings.gd").race = "human"; g = load("res://main.tscn").instantiate(); root.add_child(g); current_scene = g
func find_choke():
	# two solid cells rows a gap of 3-4 cells apart, level ground: a wall we make ourselves out of blocked cells
	return O
func site() -> Vector2:
	# the widest open level ground on the map
	var T = load("res://terrain.gd"); var best := Vector2.ZERO; var most := 0; var C: float = T.CELL
	for y in range(12, T.SIZE - 12, 2):
		for x in range(12, T.SIZE - 12, 2):
			var free := 0
			for r in range(1, 12):
				if not g.terrain.is_area_free(Rect2i(x - r, y - mini(r, 9), r * 2, mini(r, 9) * 2)): break
				free = r
			if free > most: most = free; best = Vector2(x, y) * C
	print("site ", best, " free cells ", most, " cell ", C)
	return best
func start():
	var p = J[0].split(":"); seed(100 + J[1] * 7)
	for u in g.units:
		u.dead = true; u.queue_free()
	g.units.clear(); g._rebuild_grid()
	var mode = p[4] if p.size() > 4 else "none"
	A = army(0, p[0], p[1], -170); B = army(1, p[2], p[3], 170)
	if mode.contains("hold"): B = gap(p[2], p[3])
	if mode.contains("up"):
		for u in A + B:
			for id in load("res://unit_types.gd").UPGRADES:
				if load("res://unit_types.gd").UPGRADES[id].get("unit", "") == u.type_id: u.apply_upgrade(id); g.players[u.player_id].upgrades[id] = true
	for u in A: u.command_attack_move(O + Vector2(170, u.position.y - O.y))
	for u in B:
		if mode.contains("hold"): u._facing = Vector2.LEFT; u.command_hold()
		else: u.command_attack_move(O + Vector2(-170, u.position.y - O.y))
	t0 = n; up = 0.0; ups = 0
func army(pid, ids, counts, x) -> Array:
	var out := []; var i := 0; var cs = counts.split("+")
	for id in ids.split("+"):
		out += line(pid, id, int(cs[i]), x + signf(x) * i * 45.0); i += 1
	return out
# standing in the mouth of the gap, five to a row
func gap(ids, counts) -> Array:
	var out := []; var i := 0; var k := 0; var cs = counts.split("+")
	for id in ids.split("+"):
		for c in int(cs[i]):
			out.append(g.spawn_unit(g.players[1], id, O + Vector2(70 + (k / 5) * 24, (k % 5 - 2) * 24 + 8))); k += 1
		i += 1; k = ceili(k / 5.0) * 5
	return out
func line(pid, id, count, x) -> Array:
	var out := []; var rng = load("res://unit_types.gd").get_type(id).range >= 60; var per := maxi(ceili(sqrt(count) * 1.6), 1)
	for i in count:
		var row: int = i / per; var c: int = i % per
		out.append(g.spawn_unit(g.players[pid], id, O + Vector2(x + signf(x) * row * 22.0 + randf_range(-3, 3), (c - (per - 1) * 0.5) * 24.0 + randf_range(-3, 3))))
	return out
func alive(l): return l.filter(func(u): return is_instance_valid(u) and not u.dead)
func wall(on):
	var c = g.terrain.cell_of(O); var C = load("res://terrain.gd").CELL
	for s in [-1, 1]:
		g.terrain.set_blocked(Rect2i(c.x - 1, c.x * 0 + c.y + 2 if s > 0 else c.y - 10, 3, 9), on)
func _process(_d) -> bool:
	n += 1
	if n == 4:
		O = site(); g.game_over = true; g.fog_enabled = false; g.camera.position = O
	if n < 6: return false
	if J == null:
		if jobs.is_empty(): report(); quit(); return true
		J = jobs.pop_front(); wall(J[0].ends_with("choke")); start(); return false
	A = alive(A); B = alive(B)
	var p = J[0].split(":"); var mode = p[4] if p.size() > 4 else "none"
	if mode.contains("kite"):
		g._rebuild_grid()
		for u in A:
			var f = g.nearest_enemy_unit(u, 260.0)
			if f == null: continue
			var d = u.gap_to(f)
			if u._cooldown > 0.12 and d < u.attack_range * 0.8: if u.order != 1 or n % 6 == 0: u.command_move(u.position + (u.position - f.position).normalized() * 60.0)
			elif u.order == 1 and u._cooldown <= 0.12: u.command_attack_move(f.position)
	for l in [A, B]:
		if l.size() > 0 and l[0].attack_range < 60 and n - t0 > 90:
			up += float(l.filter(func(u): return u.target != null and u.gap_to(u.target) <= u.attack_range + 3.0).size()) / l.size(); ups += 1
	if A.is_empty() or B.is_empty() or n - t0 > 60 * 60:
		var w = A if B.is_empty() else B; var tot := 0.0
		for u in w: tot += u.hp / u.max_hp
		res.append([J[0], "A" if B.is_empty() and not A.is_empty() else ("B" if A.is_empty() else "-"), tot / total(p[1] if B.is_empty() else p[3]), (n - t0) / 60.0, up / maxf(ups, 1)]); J = null
	return false
func total(s) -> float:
	var t := 0.0
	for c in s.split("+"): t += float(c)
	return t
func report():
	var by := {}
	for r in res:
		if not by.has(r[0]): by[r[0]] = []
		by[r[0]].append(r)
	for k in by:
		var l = by[k]; var s := 0.0; var t := 0.0; var m := 0.0
		for r in l: s += (r[2] if r[1] == "A" else -r[2]) / l.size(); t += r[3] / l.size(); m += r[4] / l.size()
		print("%-44s %s  left %+4d%%  %5.1fs  melee busy %d%%" % [k, "".join(l.map(func(r): return r[1])), s * 100, t, m * 100])
