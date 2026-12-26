extends SceneTree
var n := 0
var g
var seen := {}
func _initialize():
	g = load("res://main.tscn").instantiate()
	root.add_child(g)
	current_scene = g
func report(tag):
	for p in g.players:
		print(tag, " t=", int(g.match_time), " ", p.race, " trained=", seen.get(p.id, {}), " upgrades=", p.upgrades.keys(), " minerals=", p.minerals)
func _process(_d) -> bool:
	n += 1
	if n == 3:
		for p in g.players: p.minerals = 6000
	if n > 3 and n % 5 == 0:
		for b in g.buildings:
			for q in b.queue:
				var k = q + "@" + b.type_id
				if not seen.has(b.player_id): seen[b.player_id] = {}
				seen[b.player_id][k] = true
	if n % 1000 == 0: report("..")
	return false
