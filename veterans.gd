extends RefCounted
## Soldiers who live long enough to be somebody (experiments.gd: "veterans"). Three kills and one's Blooded; seven, and they've
## a name; fifteen, and they're a Legend. Each step they hit harder and stand longer, and it does them good on the spot.
## Everybody hears when one of yours is named, and when one of them falls.

const UnitTypes = preload("res://unit_types.gd")
const BitsFx = preload("res://bits_fx.gd")
const GOLD := Color(1.0, 0.84, 0.42)
const PALE := Color(0.86, 0.88, 0.92)

## [kills, what they're called, how much more damage and health than a new one, all told]
const RANKS := [[3, "Blooded", 0.1], [7, "Named", 0.2], [15, "Legend", 0.35]]

const NAMES := {
	"human": [["Aldric", "Maud", "Osric", "Wynn", "Bertram", "Isolde", "Gareth", "Hild", "Corwin", "Edith", "Tobias", "Rosamund", "Leofric", "Agnes", "Ranulf", "Merrick"],
			["the Unbowed", "of the Ford", "Twice-Buried", "Oathkeeper", "the Lamplighter", "Halfhelm", "of Saint Bree", "the Patient", "Ironmonger", "Who Stayed", "the Younger", "Crowbane", "of No House", "the Last"]],
	"faedrel": [["Sylthe", "Orren", "Vael", "Mirrow", "Thessaly", "Ashwen", "Liriel", "Bracken", "Nimue", "Hollin", "Ysolde", "Fenn", "Rowan", "Cairn", "Elowen", "Tamsin"],
			["Under-Leaf", "Moonfed", "the First Frost", "Who Remembers", "Thornhand", "of the Ninth Ring", "Rain-on-Stone", "the Uncounted", "Softfoot", "Dusk-Singer", "Rootless", "of the Long Green"]],
	"abyssal": [["Gnash", "Vrox", "Skarn", "Molgra", "Thuzzik", "Azgath", "Pusk", "Drezz", "Krell", "Ormuz", "Zhul", "Grikk", "Uthra", "Bael", "Snagga", "Vorm"],
			["the Unfed", "Eight-Teeth", "Bellringer", "Who Ate Its Name", "the Louder", "Cinderspit", "of the Third Pit", "Marrow-Thief", "Still Burning", "the Overseer's Pet", "Lidless", "the Regret"]],
}


static func counts(u) -> bool:
	return not u.is_worker and u.life_max <= 0.0


static func rank_for(kills: int) -> int:
	var r := 0
	for k in RANKS:
		r += 1 if kills >= k[0] else 0
	return r


## Its kills have gone up.
static func grew(u) -> void:
	var r := rank_for(u.kills)
	if u.dead or r <= u.rank or not counts(u):
		return
	var was: int = u.rank
	u.rank = r
	_better(u, was, r)
	u.hp = minf(u.hp + u.max_hp * 0.3, u.max_hp)
	var game = u.game
	if r >= 2 and u.epithet == "":
		var n: Array = NAMES.get(u.race, NAMES.human)
		for i in 12:
			u.epithet = "%s %s" % [n[0].pick_random(), n[1].pick_random()]
			if not game.names_given.has(u.epithet):
				break
		game.names_given[u.epithet] = true
	var kind: String = UnitTypes.get_type(u.type_id).name
	if r >= 2:
		game.chronicle(("%s, %s, earned that name with %d kills" if r == 2 else "%s, %s, became a legend with %d kills") % [u.epithet, kind, u.kills], u.player_id, r)
	if u.player_id == game.HUMAN or game.is_visible_at(u.position):
		game._effects.append(BitsFx.ring(u.position, 26.0 + 9.0 * r, GOLD if r > 1 else PALE, 0.6))
		game._effects.append(BitsFx.burst("dot", u.position - Vector2(0.0, u.radius), Vector2.UP, 0.9, 5 + 5 * r, 95.0, 1.8, 0.8, GOLD, PALE, 90.0))
	if u.player_id == game.HUMAN:
		game.sfx.play("heal", u.position)
		if r >= 2:
			game.announce("Your %s has earned a name: %s" % [kind, u.epithet] if r == 2 else "%s is a legend." % u.epithet, GOLD, 4.0)


static func _better(u, from: int, to: int) -> void:
	var k: float = (1.0 + RANKS[to - 1][2]) / (1.0 + (RANKS[from - 1][2] if from > 0 else 0.0))
	u.damage *= k
	u.max_hp *= k
	u.hp *= k


## Turned into something else (a Paragon): it's still who it was.
static func again(u) -> void:
	_better(u, 0, u.rank)


static func fell(u) -> void:
	if u.epithet == "":
		return
	var game = u.game
	var kind: String = UnitTypes.get_type(u.type_id).name
	game.chronicle("%s, %s, fell with %d kills" % [u.epithet, kind, u.kills], u.player_id, u.rank)
	if u.player_id == game.HUMAN:
		game.announce("%s has fallen." % u.epithet, Color(0.86, 0.74, 0.7), 4.0)


## Its chevrons, beside its health.
static func draw(u) -> void:
	var lift: float = u.FLY_LIFT if u.flying else 0.0
	var c := GOLD if u.rank > 1 else PALE
	for i in u.rank:
		var at := Vector2(-15.0, -u.radius - 3.5 - lift - 4.0 * i)
		var pts := PackedVector2Array([at + Vector2(-4.0, 0.0), at + Vector2(0.0, -3.4), at + Vector2(4.0, 0.0)])
		u.draw_polyline(pts, Color(0, 0, 0, 0.75), 3.6)
		u.draw_polyline(pts, c, 1.7)
