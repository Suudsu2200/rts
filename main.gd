extends Node2D
## 1v1 real-time strategy prototype. Each player starts with a Command Center, 12 Workers and
## 50 minerals. Workers mine minerals and construct Supply Depots and Barracks; Barracks train
## Archers, Swordsmen and Clerics. Destroy every enemy building to win. Combat stats follow StarCraft II (unit_types.gd).

const Unit = preload("res://unit.gd")
const HealthBars = preload("res://health_bars.gd")
const Building = preload("res://building.gd")
const Mineral = preload("res://mineral.gd")
const Pool = preload("res://pool.gd")
const Terrain = preload("res://terrain.gd")
const Forest = preload("res://forest.gd")
const SelectionBar = preload("res://selection_bar.gd")
const CommandCard = preload("res://command_card.gd")
const UiSkin = preload("res://ui_skin.gd")
const UnitTypes = preload("res://unit_types.gd")
const Disc = preload("res://disc.gd")
const MageFx = preload("res://mage_fx.gd")
const RiteFx = preload("res://rite_fx.gd")
const Sfx = preload("res://sfx.gd")
const TreefolkFx = preload("res://treefolk_fx.gd")
const UnitFeel = preload("res://unit_feel.gd")
const BalothFx = preload("res://baloth_fx.gd")
const Falls = preload("res://falls.gd")
const RuinFx = preload("res://ruin_fx.gd")
const Finale = preload("res://finale.gd")
const WolfFx = preload("res://wolf_fx.gd")
const StormLash = preload("res://storm_lash.gd")
const Hart = preload("res://hart.gd")
const Paragon = preload("res://paragon.gd")
const ParagonFeats = preload("res://paragon_feats.gd")
const FeatsFx = preload("res://feats_fx.gd")
const SpellFx = preload("res://spell_fx.gd")
const BitsFx = preload("res://bits_fx.gd")
const FireBeast = preload("res://fire_beast.gd")
const HellShot = preload("res://hell_shot.gd")
const Herd = preload("res://herd.gd")
const Midtier = preload("res://midtier.gd")
const Wilds = preload("res://wilds.gd")
const Veterans = preload("res://veterans.gd")
const Chronicle = preload("res://chronicle.gd")
const Experiments = preload("res://experiments.gd")

const MAP_SIZE := Vector2(3200, 3200)
const CELL := 64.0  # spatial-hash cell for unit lookups (not the terrain grid)
const HUMAN := 0
const START_WORKERS := 6
const START_MINERALS := 50
const PLAYER_COLORS := [Color(0.25, 0.55, 1.0), Color(0.95, 0.3, 0.3)]
const PLAYER_NAMES := ["Blue (You)", "Red"]
# Command Center centre cells: the two players start in the high-ground mains of opposite
# corners. Every other base site (terrain.gd base_sites(): the other mains, the naturals and
# the thirds) is a free expansion with its own minerals.
const START_CELLS := [Vector2i(9, 90), Vector2i(90, 9)]  # Terrain.play_cell of design cells (7,72), (72,7)

const CAM_SPEED := 1100.0  # arrow-key panning, in screen pixels per second
const EDGE_SPEED := 1500.0  # edge panning speed with the mouse right at the window edge
const EDGE_MARGIN := 70.0  # edge panning starts this close to the window edge (slow) and speeds up toward it
const EDGE_MARGIN_HUD := 12.0  # ...but only this close while pointing at the bottom bar (none over minimap/command card)
const ZOOM_DEFAULT := 1.5
const ZOOM_MIN := 0.75
const ZOOM_MAX := 2.2
const FOG_INTERVAL := 0.1
const DRAG_THRESHOLD := 6.0


class Player:
	var id: int
	var name: String
	var color: Color
	var start_cell: Vector2i
	var minerals := START_MINERALS
	var essence := 0        # out of the pools (pool.gd), if that's switched on
	var mined := 0          # total minerals gathered (stats)
	var supply_used := 0    # living units plus units in production
	var supply_cap := 0
	var kills := 0
	var alive := true
	var ai_timer := 0.0
	var waves_sent := 0
	var upgrades := {}      # Armory upgrades researched (id -> true)
	var race := "human"     # a key of UnitTypes.RACES: what this player builds and fields


var terrain = Terrain.new()
var players: Array[Player] = []
var units: Array = []
var buildings: Array = []
var minerals: Array = []
var pools: Array = []
var selection: Array = []
var selected_building = null      # the building whose card and panel show (the first selected)
var selected_buildings: Array = []
var rites: Array = []  # Forbidden Rites under way: {owner, members, center, t}  # every selected building (double-click selects all of a type)
var control_groups := {}
var target_mode := ""  # "", "move", "attack", "protect", "gather" or "place:<building>": what the next left-click does
var card_page := ""    # "", "build" or "advanced" (the two pages of a worker's build menu)
var game_over := false
var match_time := 0.0
var hud_timer: Label
var hud_announce: Label
var command_card: Control
var help_label: Label
var console_input: LineEdit
var console_log: Label
var _console_lines: Array = []
var _console_log_time := 0.0
var _announce_time := 0.0

## Spatial hash for unit lookups: a flat array of cells (GRID_W per side, CELL px each), each
## an Array of the units in it, rebuilt every tick. _grid_used lists the cells holding any.
const GRID_W := int(MAP_SIZE.x / CELL) + 1
var _grid: Array = []
var _grid_used := PackedInt32Array()
var _effects: Array = []
var _dragging := false
var _select_kind := false  # this click is a double-click / Ctrl+click: select all of a type
var _drag_start_world := Vector2.ZERO
var _drag_start_screen := Vector2.ZERO
var _panning := false

var _autotest_time := 0.0  # >0 when run with `-- --autotest=SECONDS`
var _autotest_shot := ""
## Each player's race at the start, from `-- --race=faedrel,human` (the human player's first).
var start_races := ["human", "human"]
var veterans := false    # soldiers earn ranks and names (veterans.gd)
var names_given := {}
var story = null         # chronicle.gd, if one's being kept
var domes := []          # Stone Saints that have ever knelt (midtier.gd)
var thickets := []       # the White Hart's, standing now (hart.gd; they're in _effects too)
var bloom_layer: Node2D  # the Faedrel's Bloom, drawn on the ground under everything

var camera: Camera2D
var unit_layer: Node2D
var building_layer: Node2D
var overlay: Node2D
var hud_status: Label
var hud_resources: RichTextLabel
var sfx  # sfx.gd
var hud_center: Label
var minimap: Control
var selection_bar: Control
const BAR_HEIGHT := 150.0
var _minimap_dragging := false
var _borderless_full := false  # windowed-fullscreen state (see toggle_fullscreen)
var _windowed_rect := Rect2i(Vector2i(100, 100), Vector2i(1280, 720))
var _minimap_terrain: ImageTexture

# Fog of war (for the human player), one cell per terrain tile.
var fog_enabled := true
var invincible := false  # cheat "power overwhelming": the human's units take no damage
var fog_tex: ImageTexture
var _fog_layer: Node2D
var _fog_img: Image
var _fog_visible := PackedByteArray()
var _fog_seen := PackedByteArray()
var _fog_timer := 0.0
var _view_rect := Rect2(Vector2.ZERO, MAP_SIZE)  # the world on screen, plus a margin (_process)
var _shake := 0.0  # screen shake, 0..1, dying away (_shake_at)
var _fog_turn := 0  # the player whose vision is refreshed next

const MINIMAP_SIZE := 220.0


func _ready() -> void:
	randomize()
	Experiments.apply()
	# The human player's race as picked in the main menu (GameSettings.race, game_settings.gd);
	# --race= below overrides it. Looked up by path so this runs without the menu too.
	if ResourceLoader.exists("res://game_settings.gd"):
		var picked = load("res://game_settings.gd").get("race")
		if picked is String and UnitTypes.RACES.has(picked):
			start_races[HUMAN] = picked
	for i in range(1, start_races.size()):  # the computer plays any of them (--race= picks it, for testing)
		start_races[i] = UnitTypes.RACES.keys().pick_random()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--autotest="):
			_autotest_time = float(arg.get_slice("=", 1))
		elif arg.begins_with("--shot="):
			_autotest_shot = arg.get_slice("=", 1)
		elif arg.begins_with("--race="):
			var names := arg.get_slice("=", 1).split(",")
			for i in mini(names.size(), start_races.size()):
				if UnitTypes.RACES.has(names[i]):
					start_races[i] = names[i]
	if _autotest_time > 0.0:
		set_game_speed(4.0)

	sfx = Sfx.new()
	add_child(sfx)

	if Experiments.on("grass") or Experiments.on("river"):
		Wilds.lay(terrain, Experiments.on("grass"), Experiments.on("river"))
	var forest := Forest.new()
	forest.setup(terrain, MAP_SIZE)
	add_child(forest)
	bloom_layer = Node2D.new()
	add_child(bloom_layer)
	bloom_layer.draw.connect(_draw_bloom)
	# Buildings, mineral fields and units share one layer drawn sorted top to bottom, so a
	# building hides what stands behind it and units in front of it overlap its base.
	# Only the units and buildings are interpolated between logic steps: the camera, overlay and
	# HUD move every frame on their own.
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	building_layer = Node2D.new()
	building_layer.y_sort_enabled = true
	building_layer.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_ON
	add_child(building_layer)
	unit_layer = building_layer
	Wilds.dress(self, forest, building_layer)
	overlay = Node2D.new()
	overlay.z_index = 100
	add_child(overlay)
	overlay.draw.connect(_draw_overlay)
	camera = Camera2D.new()
	add_child(camera)
	camera.make_current()
	camera.zoom = Vector2.ONE * ZOOM_DEFAULT
	_init_fog()
	veterans = Experiments.on("veterans")
	if Experiments.on("chronicle"):
		story = Chronicle.new(self)

	_build_hud()
	_create_players()
	_center_on_base()
	_update_fog()
	for arg in OS.get_cmdline_user_args():
		if arg.begins_with("--console="):  # debug: run a console command at startup
			_on_console_submitted(arg.get_slice("=", 1))
	if "--overview" in OS.get_cmdline_user_args():  # debug: whole-map view for screenshots
		camera.position = MAP_SIZE * 0.5
		camera.zoom = Vector2.ONE * 0.22
	if "--nofog" in OS.get_cmdline_user_args():
		fog_enabled = false


func _create_players() -> void:
	for site in Terrain.base_sites():
		_place_minerals(site.center, site.dir)
		if Experiments.on("essence"):
			_place_pool(site)
	for i in PLAYER_NAMES.size():
		var p := Player.new()
		p.id = i
		p.name = PLAYER_NAMES[i]
		p.color = PLAYER_COLORS[i]
		p.start_cell = START_CELLS[i]
		p.ai_timer = 1.0
		p.race = start_races[i]
		players.append(p)
		_spawn_base(p)
	_update_supply()


## A player's starting base for their race: its town hall at their start and START_WORKERS workers mining.
func _spawn_base(p: Player) -> void:
	var r := race_info(p.id)
	var hq = place_building(p, r.hq, p.start_cell - Vector2i.ONE, true)
	# Starting workers in a ring on the side facing the map centre, each sent to mine.
	var out: Vector2 = (MAP_SIZE * 0.5 - hq.position).normalized()
	for k in START_WORKERS:
		var ang := (float(k) / (START_WORKERS - 1) - 0.5) * PI * 1.1
		var pos: Vector2 = hq.position + out.rotated(ang) * (hq.half + 22.0 + (k % 2) * 20.0)
		var u = spawn_unit(p, r.worker, terrain.nearest_open(pos))
		var m = find_mineral_near(hq.position, 400.0, u)
		if m != null:
			u.command_gather(m)


## The race a player plays: UnitTypes.RACES[their race] (hq, worker, supply, build menu...).
func race_info(pid: int) -> Dictionary:
	return UnitTypes.RACES[players[pid].race]


## Puts a player on another race mid-game (the "race" cheat): everything they have is cleared
## away and a fresh base of the new race starts at their start position.
func set_race(pid: int, race: String) -> void:
	var p := players[pid]
	for u in units.duplicate():
		if u.player_id == pid:
			units.erase(u)
			selection.erase(u)
			u.dead = true
			u.queue_free()
	for b in buildings.duplicate():
		if b.player_id == pid:
			buildings.erase(b)
			selected_buildings.erase(b)
			if selected_building == b:
				selected_building = null
			terrain.set_blocked(b.footprint(), false)
			b.dead = true
			b.queue_free()
	p.race = race
	p.upgrades = {}
	p.supply_used = 0
	p.alive = true
	p.waves_sent = 0
	card_page = ""
	target_mode = ""
	_spawn_base(p)
	_update_supply()
	if pid == HUMAN:
		help_label.text = _help_text()
		_center_on_base()


## True if pos is on the player's Bloom: within the bloom reach of one of their Faedrel buildings.
func on_bloom(pid: int, pos: Vector2) -> bool:
	for b in buildings:
		if b.player_id == pid and b.grown:
			var r: float = b.bloom_radius()
			if b.position.distance_squared_to(pos) <= r * r:
				return true
	for u in units:  # rooted Treefolk spread it round them
		var reach: float = u.bloom_reach()
		if reach > 0.0 and u.player_id == pid and not u.dead and u.position.distance_squared_to(pos) <= reach * reach:
			return true
	return false


## Whether a growing Faedrel building has the Bloom under it from something else: another Faedrel
## building (one still growing counts too: its young Bloom is Bloom) or a rooted Treefolk. Its own
## Bloom doesn't count. Off it, a seed stops growing till the Bloom is back.
func bloom_feeds(site) -> bool:
	var pos: Vector2 = site.position
	for b in buildings:
		if b != site and b.player_id == site.player_id and b.grown and not b.dead:
			var r: float = b.bloom_radius()
			if b.position.distance_squared_to(pos) <= r * r:
				return true
	for u in units:
		var reach: float = u.bloom_reach()
		if reach > 0.0 and u.player_id == site.player_id and not u.dead and u.position.distance_squared_to(pos) <= reach * reach:
			return true
	return false


## The sum of a key (bloom_regen, bloom_haste, bloom_armor, bloom_speed) over the player's Moonwell blessings.
func bloom_bonus(pid: int, key: String) -> float:
	var total := 0.0
	for id in players[pid].upgrades:
		total += float(UnitTypes.UPGRADES[id].get(key, 0.0))
	return total


## A grown Treefolk seed (a building that "becomes" a unit) pulls up its roots: the building
## goes and the unit walks off in its place, with the supply held since it was planted.
func _hatch(b) -> void:
	var p := players[b.player_id]
	var was_selected: bool = selected_buildings.has(b)
	buildings.erase(b)
	terrain.set_blocked(b.footprint(), false)
	if was_selected:
		selected_buildings.erase(b)
		if selected_building == b:
			selected_building = selected_buildings[0] if not selected_buildings.is_empty() else null
	b.dead = true
	b.queue_free()
	var u = spawn_unit(p, b.info().becomes, b.position, true)
	if b.has_rally:
		u.command_move(b.rally_point)
	if p.id == HUMAN or is_visible_at(b.position):
		_add_sparks(b.position, UnitTypes.BLOOM_COLOR, 16, 0.8, 60.0)
		_add_debris(b.position, Color(0.2, 0.14, 0.07), 8.0)
		_play_ready("ready_" + u.type_id, p.id, b.position)
	if p.id == HUMAN:
		announce("%s has grown." % UnitTypes.get_type(u.type_id).name, Color(0.7, 1.0, 0.7))
		if was_selected and selected_buildings.is_empty() and selection.is_empty():
			_set_selection([u])
	_update_supply()


## Supply held by seeds that will become units: planted and growing, or on their way.
func _seed_supply(pid: int, planned := true) -> int:
	var total := 0
	if planned:
		for c in planned_builds(pid):
			var info := UnitTypes.get_building(c.type)
			if info.has("becomes"):
				total += int(UnitTypes.get_type(info.becomes).supply)
	return total


## Whether an effect is a body on the ground, to be drawn under the living. (One shot out of the air, or a Treefolk
## coming down, is over them till it lands.)
func _body_down(e: Dictionary) -> bool:
	if e.kind == "timber":
		return e.t >= TreefolkFx.FALL_TIME
	return e.kind == "fallen" and (e.get("lift", 0.0) <= 0.0 or e.t >= e.lands)


## Salamanders' fire, on the ground where it can't hide anyone standing in it (and a Dryad's flowers).
func _draw_ground_fire() -> void:
	for e in _effects:  # the dead first: everything else, and everyone living, goes over them
		if _body_down(e) and _view_rect.grow(60.0).has_point(e.pos):
			if e.kind == "timber":
				TreefolkFx.draw(bloom_layer, e)
			else:
				UnitFeel.draw_fx(bloom_layer, e)
	for e in _effects:
		if e.kind == "feat" and e.has("low"):
			if in_view(e.pos):
				FeatsFx.draw(bloom_layer, e)
			continue
		if e.kind == "argent":
			if _view_rect.grow(120.0).has_point(e.pos):
				ParagonFeats.draw_ground(self, bloom_layer, e)
		elif e.kind == "entangle" and in_view(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
			SpellFx.entangle_ground(bloom_layer, e)
		elif e.kind == "lash" and in_view(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
			StormLash.draw_ground(bloom_layer, e)
		elif e.kind == "herd" and _view_rect.grow(300.0).has_point(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
			Herd.draw_ground(bloom_layer, e)
		elif e.kind == "haul" and in_view(e.pos):
			Midtier.draw_haul(bloom_layer, e)
		elif e.kind == "hellfire" and e.has("low") and in_view(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
			FireBeast.draw_patch(bloom_layer, e)
		elif e.kind == "hellfire" and not e.has("low") and in_view(e.pos):
			_draw_hellfire(e)
		elif e.kind == "thicket" and in_view(e.pos):
			Hart.draw_thicket(bloom_layer, e)
		elif e.kind == "rest" and _view_rect.grow(90.0).has_point(e.pos):
			Hart.draw_rest(bloom_layer, e)
		elif e.kind == "gore" and in_view(e.pos):
			Hart.draw_gore_ground(bloom_layer, e)
		elif e.kind == "quake" and in_view(e.pos):
			TreefolkFx.draw_ground(bloom_layer, e)
		elif e.kind == "pentagram" and _view_rect.grow(e.radius).has_point(e.pos):
			_draw_pentagram(e)
		elif e.kind == "starfall" and _view_rect.grow(100.0).has_point(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
			MageFx.starfall_ground(bloom_layer, e)
		elif e.kind == "summon" and _view_rect.grow(160.0).has_point(e.pos):
			RiteFx.arrival_ground(bloom_layer, e)
		elif e.kind == "blink" and (_view_rect.grow(130.0).has_point(e.pos) or _view_rect.grow(130.0).has_point(e.to)):
			MageFx.blink_ground(bloom_layer, e)
	_draw_blinks(bloom_layer, true)
	_draw_rites(bloom_layer, true)
	for u in units:
		if u._beast != null and in_view(u.position) and (u.player_id == HUMAN or is_visible_at(u.position)):
			u._beast.draw_ground(bloom_layer)


## The mark a Drudge leaves in the ground when it's given to the pit: a purple pentagram, struck a line at a time under
## the foundation it paid for, that burns a moment and fades.
func _draw_pentagram(e: Dictionary) -> void:
	var drawn := clampf(e.t / 0.4, 0.0, 1.0)
	var fade := 1.0 - smoothstep(0.45, 1.0, e.t / e.dur)
	var r: float = e.radius
	Disc.dot(bloom_layer, e.pos, r, Color(0.4, 0.05, 0.65, 0.22 * drawn * fade))
	for pass_ in 2:  # a wide glow, and the bright line in it
		var c := Color(0.62, 0.15, 1.0, 0.35 * fade) if pass_ == 0 else Color(0.88, 0.6, 1.0, 0.95 * fade)
		var w := 7.0 if pass_ == 0 else 2.0
		bloom_layer.draw_arc(e.pos, r, -PI / 2, -PI / 2 + TAU * drawn, 48, c, w)
		for k in 5:
			var f := clampf(drawn * 5.0 - k, 0.0, 1.0)
			if f <= 0.0:
				break
			var a: Vector2 = e.pos + Vector2.from_angle(-PI / 2 + k * TAU * 0.4) * r
			var b: Vector2 = e.pos + Vector2.from_angle(-PI / 2 + (k + 1) * TAU * 0.4) * r
			bloom_layer.draw_line(a, a.lerp(b, f), c, w)


## The Bloom: a glow of moss and spores round each Faedrel building, fading out at its edge (only
## where the local player can see the building).
func _draw_bloom() -> void:
	if not domes.is_empty():
		Midtier.draw_ground(bloom_layer, self)
	var now := Time.get_ticks_msec() * 0.001
	var c := UnitTypes.BLOOM_COLOR
	for b in buildings:
		if not b.grown or not b.visible:
			continue
		var r: float = b.bloom_radius()
		if r <= 0.0 or not _view_rect.grow(r).has_point(b.position):
			continue
		for k in 4:
			Disc.dot(bloom_layer, b.position, r * (1.0 - k * 0.18), Color(0.1, 0.42, 0.22, 0.07 + 0.02 * k))
		bloom_layer.draw_arc(b.position, r, 0.0, TAU, 64, Color(c, 0.18), 2.0)
		var seed := int(b.position.x * 7.0 + b.position.y * 13.0)
		var n := int(r / 6.0)
		for i in n:  # spores twinkling in the moss
			var h := float((seed + i * 7919) % 1000) / 1000.0
			var h2 := float((seed * 3 + i * 104729) % 1000) / 1000.0
			var p: Vector2 = b.position + Vector2.from_angle(h * TAU) * sqrt(h2) * r * 0.97
			var tw := 0.5 + 0.5 * sin(now * (1.2 + h2) + i)
			Disc.dot(bloom_layer, p, 1.1 + 0.6 * tw, Color(c, 0.12 + 0.3 * tw))
	for u in units:  # the Bloom round a rooted Treefolk, spores swirling round it
		var r: float = u.bloom_reach()
		if r <= 0.0 or not u.visible or u.dead or not _view_rect.grow(r).has_point(u.position):
			continue
		for k in 4:
			Disc.dot(bloom_layer, u.position, r * (1.0 - k * 0.18), Color(0.1, 0.42, 0.22, 0.06 + 0.02 * k))
		bloom_layer.draw_arc(u.position, r, now * 0.4, now * 0.4 + TAU, 64, Color(c, 0.2), 2.0)
		for i in 14:
			var a := now * 0.5 + i * TAU / 14.0
			var d := r * (0.35 + 0.6 * fposmod(i * 0.37 + now * 0.05, 1.0))
			var tw := 0.5 + 0.5 * sin(now * 2.0 + i)
			Disc.dot(bloom_layer, u.position + Vector2.from_angle(a) * d, 1.2 + 0.6 * tw, Color(c, 0.15 + 0.3 * tw))
	_draw_ground_fire()


## Eight mineral fields in an L around the d-ward corner of a base site (centre cell c),
## two cells out from the Command Center's edge.
## A pool of Essence beside a base site, across from the minerals: as near as they are, on the first side with room for it.
func _place_pool(site: Dictionary) -> void:
	var d: Vector2i = site.dir
	for o in [Vector2i(-4, 2), Vector2i(2, -4), Vector2i(-4, 0), Vector2i(0, -4), Vector2i(-4, -2), Vector2i(-2, -4), Vector2i(-5, 2), Vector2i(2, -5)]:
		var c: Vector2i = site.center + Vector2i(o.x * d.x, o.y * d.y) - Vector2i(1 if o.x * d.x < 0 else 0, 1 if o.y * d.y < 0 else 0)
		var r := Rect2i(c, Vector2i.ONE * 2)
		if not terrain.is_area_free(r) or terrain.level_of(c) != terrain.level_of(site.center) or terrain.level_of(c + Vector2i.ONE) != terrain.level_of(site.center):
			continue
		var m := Pool.new()
		m.game = self
		m.setup(c, site.kind == "third")
		building_layer.add_child(m)
		terrain.set_blocked(m.footprint(), true)
		pools.append(m)
		return
	push_warning("no room for a pool at ", site.center)


## What the player is short of to pay for this ("minerals", "Essence"), or "".
func short_of(p: Player, info: Dictionary) -> String:
	return "minerals" if p.minerals < info.cost else ("Essence" if p.essence < info.get("essence", 0) else "")


func pay(p: Player, info: Dictionary, back := false) -> void:
	p.minerals += info.cost if back else -int(info.cost)
	p.essence += info.get("essence", 0) * (1 if back else -1)


func _place_minerals(c: Vector2i, d: Vector2i) -> void:
	var offsets := [Vector2i(4, 0), Vector2i(4, 1), Vector2i(4, 2), Vector2i(4, 3),
		Vector2i(3, 4), Vector2i(2, 4), Vector2i(1, 4), Vector2i(0, 4)]
	for o in offsets:
		var m := Mineral.new()
		m.game = self
		m.setup(c + Vector2i(o.x * d.x, o.y * d.y))
		building_layer.add_child(m)
		terrain.set_blocked(m.footprint(), true)
		minerals.append(m)


# --- Simulation ---------------------------------------------------------------

func _physics_process(delta: float) -> void:
	for u in units:
		u.was_at = u.position
	_rebuild_grid()
	_separate_all()
	# Vision is refreshed one player at a time, each FOG_INTERVAL, spread evenly over the
	# interval: a big army's sight is a lot of cells, and doing every side at once made a hitch.
	_fog_timer -= delta
	if not terrain.tall.is_empty() and Engine.get_physics_frames() % 4 == 0:
		Wilds.look(self)
	if _fog_timer <= 0.0:
		_fog_timer = FOG_INTERVAL / _vision.size()
		_fog_turn = (_fog_turn + 1) % _vision.size()
		_update_fog(_fog_turn)
	if not game_over:
		match_time += delta
		if story != null:
			story.tick(delta)
		_run_ai(delta)
	_run_rites(delta)
	var landed := []
	var felled := []
	var lashes := []
	var herds := []
	for e in _effects:
		e.t += delta
		if e.kind == "fireball":
			if not e.whistled and e.t >= e.flight - FIREBALL_WHISTLE:
				e.whistled = true  # the howl as it starts to come down
				if e.owner == HUMAN or is_visible_at(e.to):
					sfx.play("engine_fall", e.to)
			if not e.landed and e.t >= e.flight:
				e.landed = true
				landed.append(e)
		elif e.kind == "argent":
			ParagonFeats.step(self, e, delta)
		elif e.kind == "lash":
			lashes.append(e)
		elif e.kind == "herd":
			herds.append(e)
		elif e.kind == "hellfire" and e.t >= 0.0:  # (before that it's still falling: fire_beast.gd)
			e.tick -= delta
			if e.tick <= 0.0:
				e.tick = 0.25
				_hellfire_burns(e)
		elif e.kind == "starfall" and e.hits < e.waves and e.t >= e.delay + e.hits * e.wave_gap:
			_starfall_lands(e)
			e.hits += 1
		elif e.kind == "entangle" and not e.sprung and e.t >= e.delay:
			e.sprung = true
			_entangle_lands(e)
		elif e.kind == "timber" and not e.landed and e.t >= TreefolkFx.FALL_TIME:
			e.landed = true
			felled.append(e)
	_effects = _effects.filter(func(e): return e.t < e.dur)
	if not thickets.is_empty():
		thickets = thickets.filter(func(e): return e.t < e.until)
	for e in lashes:
		StormLash.step(self, e)
	for e in herds:
		Herd.step(self, e)
	for e in landed:
		_fireball_lands(e)
	for e in felled:
		_tree_lands(e)

	if _autotest_time > 0.0:
		_autotest_time -= delta
		if _autotest_time <= 0.0:
			_finish_autotest()


## reserved: its supply was already taken when it was queued for training.
func spawn_unit(p: Player, type_id: String, pos: Vector2, reserved := false):
	var u := Unit.new()
	u.set_type(type_id)
	for id in p.upgrades:
		u.apply_upgrade(id)
	u.game = self
	u.player_id = p.id
	u.color = p.color
	u.position = pos
	unit_layer.add_child(u)
	if p.id != HUMAN:
		u.visible = is_visible_at(u.position)
	units.append(u)
	if not reserved:
		p.supply_used += u.supply
	return u



func place_building(p: Player, type_id: String, top_left: Vector2i, complete := false):
	var b := Building.new()
	b.setup(type_id, top_left, complete)
	b.game = self
	b.player_id = p.id
	b.color = p.color
	building_layer.add_child(b)
	buildings.append(b)
	terrain.set_blocked(b.footprint(), true)
	_push_units_out(b.rect())
	if p.id != HUMAN:
		b.visible = _fog_visible.size() > 0 and is_visible_at(b.position)
	return b


## Units standing where a building goes up step out of the way.
func _push_units_out(r: Rect2) -> void:
	for u in units:
		if not u.flying and r.grow(u.radius).has_point(u.position):
			u.position = terrain.nearest_open(u.position)
			u.reset_physics_interpolation()


func _is_ai(player_id: int) -> bool:
	return player_id != HUMAN or _autotest_time > 0.0


func is_valid_target(t) -> bool:
	return t != null and is_instance_valid(t) and not t.dead


# --- Economy --------------------------------------------------------------------

func _update_supply() -> void:
	for p in players:
		var cap := 0
		for b in buildings:
			if b.player_id == p.id:
				cap += b.supply_provided()
		p.supply_cap = mini(cap, UnitTypes.SUPPLY_MAX)


func deposit(player_id: int, amount: int, essence := false) -> void:
	if essence:
		players[player_id].essence += amount
		return
	players[player_id].minerals += amount
	players[player_id].mined += amount


## Nearest finished Command Center of the unit's owner.
func nearest_dropoff(u):
	var best = null
	var best_d := INF
	for b in buildings:
		if b.player_id == u.player_id and b.is_dropoff():
			var d: float = b.edge_dist(u.position)
			if d < best_d:
				best_d = d
				best = b
	return best


## Nearest mineral field to pos within r (a free one if there is one close by).
func find_mineral_near(pos: Vector2, r: float, worker):
	var free = find_free_mineral_near(pos, r, worker)
	if free != null:
		return free
	var best = null
	var best_d := r
	for m in minerals:
		var d: float = m.position.distance_to(pos)
		if d < best_d:
			best_d = d
			best = m
	return best


## Where a worker should stand to mine m: just outside the side of the field that faces its
## nearest Command Center (or the next open side round from it, if another field is there).
func mining_spot(m, worker) -> Vector2:
	var hq = nearest_dropoff(worker)
	var toward: Vector2 = ((hq.position if hq != null else worker.position) - m.position).normalized()
	var reach: float = Terrain.CELL * 0.5 + worker.radius + 2.0
	if m.is_pool:  # three can stand at it, side by side
		reach = Terrain.CELL + worker.radius + 6.0
		toward = toward.rotated([0.0, 0.6, -0.6][worker.get_instance_id() / 64 % 3])
	for a in [0.0, 0.5, -0.5, 1.0, -1.0, 1.6, -1.6]:
		var p: Vector2 = m.position + toward.rotated(a) * reach
		if not terrain.is_solid_at(p):
			return p
	return m.position + toward * reach


## For a worker that found its field taken: the nearest field within r of pos that nobody is
## mining and that no other worker heading for it is nearer to.
func find_open_mineral_near(pos: Vector2, r: float, worker):
	var best = null
	var best_d := r
	for m in minerals:
		if not m.is_free_for(worker):
			continue
		var d: float = m.position.distance_to(pos)
		if d >= best_d:
			continue
		var mine: float = worker.position.distance_to(m.position)
		var beaten := units.any(func(u): return u != worker and u.is_worker and u.player_id == worker.player_id \
				and u.order == Unit.Order.GATHER and u.mineral == m and u.position.distance_to(m.position) < mine)
		if beaten:
			continue
		best_d = d
		best = m
	return best


## Nearest field within r of pos that no other worker is mining or heading to.
func find_free_mineral_near(pos: Vector2, r: float, worker):
	var taken := {}
	for u in units:
		if u != worker and u.is_worker and u.order == Unit.Order.GATHER and u.mineral != null and u.player_id == worker.player_id:
			taken[u.mineral] = true
	var best = null
	var best_d := r
	for m in minerals:
		if taken.has(m) or not m.is_free_for(worker):
			continue
		var d: float = m.position.distance_to(pos)
		if d < best_d:
			best_d = d
			best = m
	return best


func on_mineral_depleted(m) -> void:
	minerals.erase(m)
	terrain.set_blocked(m.footprint(), false)


## True once the player has a finished building of this type.
func has_building(pid: int, type_id: String) -> bool:
	return buildings.any(func(b): return b.player_id == pid and b.type_id == type_id and not b.constructing)


## The name of the building the player still needs before making this unit or building
## (its "requires"), or "" if nothing is missing. If any one of several would do, it names them all.
func missing_tech(pid: int, info: Dictionary) -> String:
	var req = info.get("requires", "")
	if req is String:
		return "" if req == "" or has_building(pid, req) else str(UnitTypes.get_building(req).name)
	if req.any(func(id): return has_building(pid, id)):  # any one of these will do
		return ""
	return " or ".join(req.map(func(id): return UnitTypes.get_building(id).name))


## Starts training a unit at a building. Returns false (and tells the human why) if it can't.
func queue_unit(b, type_id: String) -> bool:
	if not is_valid_target(b) or not b.can_train() or not b.info().trains.has(type_id):
		return false
	var p := players[b.player_id]
	var t := UnitTypes.get_type(type_id)
	var need := missing_tech(p.id, t)
	if need != "":
		_refuse(p, "Requires %s." % a_an(need))
		return false
	if t.get("once", false) and (b.hart_called or b.queue.has(type_id)):
		_refuse(p, "This %s has already called the %s." % [b.info().name, t.name])
		return false
	if b.queue.size() >= Building.MAX_QUEUE:
		_refuse(p, "The queue is full.")
		return false
	if short_of(p, t) != "":
		_refuse(p, "Not enough %s." % short_of(p, t))
		return false
	if p.supply_used + UnitTypes.train_supply(type_id) > p.supply_cap:
		var more: String = UnitTypes.get_building(race_info(p.id).supply).name
		_refuse(p, ("Not enough supply. Build more %ss." % more) if p.supply_cap < UnitTypes.SUPPLY_MAX else "Supply limit reached.")
		return false
	pay(p, t)
	p.supply_used += UnitTypes.train_supply(type_id)
	b.queue.append(type_id)
	return true


## Starts researching an Armory upgrade. Returns false (and tells the human why) if it can't.
func start_research(b, id: String) -> bool:
	if not is_valid_target(b) or b.constructing or not b.info().get("researches", []).has(id):
		return false
	var p := players[b.player_id]
	var up: Dictionary = UnitTypes.UPGRADES[id]
	if p.upgrades.has(id):
		_refuse(p, "%s is already researched." % up.name)
		return false
	if is_researching(p.id, id):
		_refuse(p, "%s is already being researched." % up.name)
		return false
	var need := missing_tech(p.id, up)
	if need != "":
		_refuse(p, "Requires %s." % a_an(need))
		return false
	if b.queue.size() >= Building.MAX_QUEUE:
		_refuse(p, "The queue is full.")
		return false
	if short_of(p, up) != "":
		_refuse(p, "Not enough %s." % short_of(p, up))
		return false
	pay(p, up)
	b.queue.append(id)
	return true


func is_researching(pid: int, id: String) -> bool:
	return buildings.any(func(b): return b.player_id == pid and b.queue.has(id))


func on_research_done(b, id: String) -> void:
	var p := players[b.player_id]
	p.upgrades[id] = true
	for u in units:
		if u.player_id == p.id:
			u.apply_upgrade(id)
	if p.id == HUMAN:
		sfx.play(race_info(p.id).ready, b.position, 0.9)
		var up: Dictionary = UnitTypes.UPGRADES[id]
		announce("Research complete: %s\n%s" % [up.name, up.effect], Color(1.0, 0.88, 0.45), 6.0)


func cancel_training(b, index: int) -> void:
	if not is_valid_target(b) or index < 0 or index >= b.queue.size():
		return
	var p := players[b.player_id]
	if UnitTypes.is_upgrade(b.queue[index]):
		pay(p, UnitTypes.UPGRADES[b.queue[index]], true)
		b.queue.remove_at(index)
		if index == 0:
			b.train_progress = 0.0
		return
	var t := UnitTypes.get_type(b.queue[index])
	pay(p, t, true)
	p.supply_used -= UnitTypes.train_supply(b.queue[index])
	b.queue.remove_at(index)
	if index == 0:
		b.train_progress = 0.0


## "a Barracks", "an Elder Ancient".
static func a_an(noun: String) -> String:
	return ("an " if noun.substr(0, 1).to_lower() in ["a", "e", "i", "o", "u"] else "a ") + noun


func _refuse(p: Player, text: String) -> void:
	if p.id == HUMAN and not _is_ai(p.id):
		announce(text, Color(1.0, 0.75, 0.4))


func on_unit_trained(b, type_id: String) -> void:
	var p := players[b.player_id]
	var toward: Vector2 = b.rally_point if b.has_rally else MAP_SIZE * 0.5
	var dir: Vector2 = (toward - b.position).normalized()
	var once: bool = UnitTypes.get_type(type_id).get("once", false)
	if once:
		dir = Vector2.DOWN  # he comes out of the door
	var pos: Vector2 = terrain.nearest_open(b.position + dir * (b.half + 14.0))
	var u = spawn_unit(p, type_id, pos, true)
	if once:
		b.hart_called = true
		b.blossom = 1.0
		u._hart.enter(b)
		if u.player_id == HUMAN or is_visible_at(b.position):
			sfx.play("hart_comes", b.position)
		return
	for k in range(1, int(UnitTypes.get_type(type_id).get("batch", 1))):
		# The rest of a litter (Gnawers): their supply was reserved with the first's.
		var side := dir.orthogonal() * (k - 1.5) * 14.0
		var o = spawn_unit(p, type_id, terrain.nearest_open(pos + side - dir * 6.0), true)
		if b.has_rally:
			o.command_move(b.rally_point + side)
	if u.is_worker and is_valid_target(b.rally_mineral):
		u.command_gather(b.rally_mineral)
	elif b.has_rally:
		u.command_move(b.rally_point)
	elif u.is_worker:
		var m = find_mineral_near(b.position, 500.0, u)  # no rally: new workers go mining
		if m != null:
			u.command_gather(m)
	if p.id == HUMAN:
		_play_ready("ready_" + type_id, p.id, b.position)


## A finished unit's or building's own sound, or its race's call if it has none.
func _play_ready(sound: String, pid: int, at: Vector2) -> void:
	sfx.play(sound if sfx.has(sound) else race_info(pid).ready, at)


# --- Construction -------------------------------------------------------------------

## Top-left cell of a building footprint centred under a world point.
func placement_cell(world: Vector2, type_id: String) -> Vector2i:
	var s: int = UnitTypes.get_building(type_id).size
	return Vector2i(roundi(world.x / Terrain.CELL - s * 0.5), roundi(world.y / Terrain.CELL - s * 0.5))


## pid >= 0: also checks that player may put it there (Faedrel seeds go on their own Bloom).
func can_place(type_id: String, top_left: Vector2i, margin := 0, pid := -1) -> bool:
	var s: int = UnitTypes.get_building(type_id).size
	var r := Rect2i(top_left, Vector2i.ONE * s)
	if r.position.x < 1 or r.position.y < 1 or r.end.x > Terrain.SIZE - 1 or r.end.y > Terrain.SIZE - 1:
		return false
	if not terrain.wet.is_empty():
		for y in range(r.position.y, r.end.y):
			for x in range(r.position.x, r.end.x):
				if terrain.wet[y * Terrain.SIZE + x]:
					return false
	for y in range(r.position.y - 1, r.end.y + 1):
		for x in range(r.position.x - 1, r.end.x + 1):
			if terrain.is_ramp_cell(Vector2i(x, y)):
				return false  # never on (or right against) a ramp: it would seal the base off
	if UnitTypes.is_hq(type_id) and too_close_to_minerals(r):
		return false
	if pid >= 0 and needs_bloom(type_id) and not on_bloom(pid, (Vector2(r.position) + Vector2(r.size) * 0.5) * Terrain.CELL):
		return false
	return terrain.is_area_free(r.grow(margin))


## Faedrel buildings other than the Heartgrove are planted only on the Bloom.
func needs_bloom(type_id: String) -> bool:
	return UnitTypes.race_of(type_id) == "faedrel" and UnitTypes.is_grown(type_id) and not UnitTypes.is_hq(type_id)


## Why a building can't go at top_left, for the human: "" if it can.
func place_problem(type_id: String, top_left: Vector2i) -> String:
	var s: int = UnitTypes.get_building(type_id).size
	var r := Rect2i(top_left, Vector2i.ONE * s)
	if UnitTypes.is_hq(type_id) and too_close_to_minerals(r):
		return "Too close to the minerals."
	if needs_bloom(type_id) and not on_bloom(HUMAN, (Vector2(r.position) + Vector2(r.size) * 0.5) * Terrain.CELL):
		return "Seeds must be planted on the Bloom."
	return "Can't build there."


## Command Centers keep HQ_MINERAL_GAP empty cells between them and any mineral field, the
## spacing every base site has, so a base can't be crammed against its minerals.
const HQ_MINERAL_GAP := 2

func too_close_to_minerals(r: Rect2i) -> bool:
	for m in minerals:
		var dx := maxi(maxi(r.position.x - m.cell.x, m.cell.x - (r.end.x - 1)), 0)
		var dy := maxi(maxi(r.position.y - m.cell.y, m.cell.y - (r.end.y - 1)), 0)
		if maxi(dx, dy) <= HQ_MINERAL_GAP:
			return true
	return false


## Lays a building's foundation (paying for it) and sends the worker to construct it.
## Sends a worker to put a building down at top_left (queued: after its other orders). The
## cost is set aside now; the building itself appears only when the worker gets there.
func order_build(worker, type_id: String, top_left: Vector2i, queued := false) -> bool:
	var p := players[worker.player_id]
	var info := UnitTypes.get_building(type_id)
	var need := missing_tech(p.id, info)
	if need != "":
		_refuse(p, "Requires %s." % a_an(need))
		return false
	if info.get("unique", false) and _has_one(p.id, type_id):
		_refuse(p, "You can have only one %s." % info.name)
		return false
	if short_of(p, info) != "":
		_refuse(p, "Not enough %s." % short_of(p, info))
		return false
	if not can_place(type_id, top_left, 0, p.id) or _overlaps_plan(p.id, Rect2i(top_left, Vector2i.ONE * int(info.size))):
		_refuse(p, place_problem(type_id, top_left))
		return false
	if info.has("becomes") and p.supply_used + _seed_supply(p.id) + int(UnitTypes.get_type(info.becomes).supply) > p.supply_cap:
		_refuse(p, "Not enough supply. Build more %ss." % UnitTypes.get_building(race_info(p.id).supply).name)
		return false
	if _is_ai(p.id) and not planned_builds(p.id).filter(func(c): return c.type == type_id).is_empty():
		return false  # the AI already has a worker on its way to put one of these down
	pay(p, info)
	var center: Vector2 = (Vector2(top_left) + Vector2.ONE * info.size * 0.5) * Terrain.CELL
	worker.order_cmd({"kind": "place", "type": type_id, "cell": top_left, "point": center,
			"paid": info.cost, "paid_essence": info.get("essence", 0), "resume": null}, queued)
	return true


## Whether a player has one of these already, finished or not, or a worker on the way to start one.
func _has_one(pid: int, type_id: String) -> bool:
	return buildings.any(func(b): return b.player_id == pid and b.type_id == type_id) or planned_builds(pid).any(func(c): return c.type == type_id)


## Every building a player's workers are on their way to put down (or have queued).
func planned_builds(pid: int) -> Array:
	var out := []
	for u in units:
		if u.player_id != pid or not u.is_worker:
			continue
		if not u.plan.is_empty():
			out.append(u.plan)
		for cmd in u.cmd_queue:
			if cmd.kind == "place":
				out.append(cmd)
	return out


func _overlaps_plan(pid: int, r: Rect2i) -> bool:
	for c in planned_builds(pid):
		var s := int(UnitTypes.get_building(c.type).size)
		if Rect2i(c.cell, Vector2i.ONE * s).intersects(r):
			return true
	return false


## Gives back the minerals set aside for a building that won't be put down after all.
func refund_plan(pid: int, cmd: Dictionary) -> void:
	if cmd.get("paid", 0) > 0:
		players[pid].minerals += cmd.paid
		players[pid].essence += cmd.get("paid_essence", 0)
		cmd.paid = 0


## A worker has reached its planned building's spot: lay the building out, already paid for.
## Returns null (and refunds) if the spot is blocked now.
func found_building(worker, cmd: Dictionary):
	var p := players[worker.player_id]
	if not can_place(cmd.type, cmd.cell, 0, p.id):
		refund_plan(p.id, cmd)
		if p.id == HUMAN:
			announce(place_problem(cmd.type, cmd.cell), Color(1.0, 0.75, 0.4))
		return null
	var becomes: String = UnitTypes.get_building(cmd.type).get("becomes", "")
	if becomes != "" and p.supply_used + int(UnitTypes.get_type(becomes).supply) > p.supply_cap:
		refund_plan(p.id, cmd)
		_refuse(p, "Not enough supply. Build more %ss." % UnitTypes.get_building(race_info(p.id).supply).name)
		return null
	cmd.paid = 0
	var b = place_building(p, cmd.type, cmd.cell)
	if becomes != "":
		p.supply_used += int(UnitTypes.get_type(becomes).supply)  # held until it walks off
	if UnitTypes.is_summoned(cmd.type):
		# The Drudge is thrown into the pit, and the building starts clawing its way up.
		if p.id == HUMAN or is_visible_at(b.position):
			sfx.play("pit_summon", b.position)
			_add_sparks(b.position, ABYSS_FIRE, 16, 0.8, b.half * 1.4)
			_effects.append({"kind": "offering", "pos": worker.position, "radius": 24.0, "color": ABYSS_FIRE, "t": 0.0, "dur": 0.6})
			_effects.append({"kind": "pentagram", "pos": b.position, "radius": b.half * 1.75, "t": 0.0, "dur": 2.6})
		worker.die(-1)
	elif b.grown and (p.id == HUMAN or is_visible_at(b.position)):
		sfx.play("seed", b.position)
		_add_sparks(b.position, UnitTypes.BLOOM_COLOR, 10, 0.7, b.half * 1.6)
	return b


func on_building_complete(b) -> void:
	if b.info().has("becomes"):
		_hatch(b)
		return
	_update_supply()
	if b.player_id == HUMAN:
		_play_ready("done_" + b.type_id, b.player_id, b.position)
		announce("%s complete." % b.info().name, Color(0.7, 1.0, 0.7))


func on_building_destroyed(b, killer_id: int) -> void:
	buildings.erase(b)
	terrain.set_blocked(b.footprint(), false)
	if selected_buildings.has(b):
		selected_buildings.erase(b)
		if selected_building == b:
			selected_building = selected_buildings[0] if not selected_buildings.is_empty() else null
	var p := players[b.player_id]
	if b.constructing and b.info().has("becomes"):  # a seed cut down before it walked
		p.supply_used -= int(UnitTypes.get_type(b.info().becomes).supply)
	for id in b.queue:  # refund supply held by units that will never come out
		if not UnitTypes.is_upgrade(id):
			p.supply_used -= UnitTypes.train_supply(id)
	_update_supply()
	if b.player_id == HUMAN or is_visible_at(b.position):
		RuinFx.fall(b)
	if story != null:
		story.razed(b, killer_id)
	if killer_id >= 0:
		players[killer_id].kills += 1
	if not buildings.any(func(o): return o.player_id == p.id):
		_eliminate(p)


func _eliminate(p: Player) -> void:
	p.alive = false
	for u in units.duplicate():
		if u.player_id == p.id:
			u.die(-1)
	announce("%s has been eliminated." % p.name, p.color)
	_check_victory()


func _check_victory() -> void:
	var alive := players.filter(func(p): return p.alive)
	if not players[HUMAN].alive and _autotest_time <= 0.0:
		_end_game("DEFEAT")
	elif alive.size() == 1:
		_end_game("VICTORY" if alive[0].id == HUMAN else "%s WINS" % alive[0].name.to_upper())


# --- AI -----------------------------------------------------------------------------

const AI_WORKER_TARGET := 20     # workers per finished Command Center (up to AI_WORKER_MAX)
const AI_WORKER_MAX := 50
const AI_EXPAND_WORKERS := 17    # expand once each base has about this many workers
const AI_MAX_BASES := 3
const AI_BARRACKS_PER_BASE := 3  # up to AI_MAX_BARRACKS
const AI_MAX_BARRACKS := 8
const AI_FIRST_WAVE := 8
const AI_WAVE := 12


func _run_ai(delta: float) -> void:
	for p in players:
		if not p.alive or not _is_ai(p.id):
			continue
		p.ai_timer -= delta
		if p.ai_timer > 0.0:
			continue
		p.ai_timer = 1.0
		_ai_tick(p)


## A simple macro AI: constant workers, depots before getting supply blocked, up to four
## Barracks, constant infantry, and attack waves once enough of it is standing around.
func _ai_tick(p: Player) -> void:
	if p.race == "faedrel":
		_ai_tick_faedrel(p)
		return
	if p.race == "abyssal":
		_ai_tick_abyssal(p)
		return
	var mine := units.filter(func(u): return u.player_id == p.id)
	var workers := mine.filter(func(u): return u.is_worker)
	var army := mine.filter(func(u): return not u.is_worker)
	var mine_b := buildings.filter(func(b): return b.player_id == p.id)
	var hqs := mine_b.filter(func(b): return b.type_id == "hq" and not b.constructing)
	var rax := mine_b.filter(func(b): return b.type_id == "barracks")
	var building_now := mine_b.filter(func(b): return b.constructing)

	_ai_pools(p, workers, hqs)
	# Idle workers go back to mining, at whichever base is shortest of miners.
	for w in workers:
		if w.is_idle() and not hqs.is_empty():
			var hq = _ai_mining_base(hqs, workers)
			var m = find_mineral_near(hq.position, 600.0, w)
			if m != null:
				w.command_gather(m)
	# Unfinished buildings whose builder died get a new one.
	for b in building_now:
		if not b._builder_working() and not workers.any(func(w): return w.build_site == b):
			var w = _ai_pick_builder(workers, b.position)
			if w != null:
				w.command_build(b)

	# Workers.
	var queued_workers := 0
	for hq in hqs:
		queued_workers += hq.queue.count("worker")
	var worker_target := mini(AI_WORKER_TARGET * hqs.size(), AI_WORKER_MAX)
	for hq in hqs:
		if hq.queue.is_empty() and workers.size() + queued_workers < worker_target:
			if queue_unit(hq, "worker"):
				queued_workers += 1

	# Expand: a new Command Center at the nearest free base once the ones we have are busy.
	var all_hqs := mine_b.filter(func(b): return b.type_id == "hq")
	if all_hqs.size() < AI_MAX_BASES and workers.size() >= AI_EXPAND_WORKERS * all_hqs.size() \
			and rax.size() >= 2 and all_hqs.size() == hqs.size():
		var site = _ai_expansion_site(p)
		if site != null and p.minerals >= UnitTypes.get_building("hq").cost:
			var w = _ai_pick_builder(workers, terrain.cell_center(site))
			if w != null:
				order_build(w, "hq", site - Vector2i.ONE)

	# Supply: build a depot when close to the cap (earlier once several Barracks are producing).
	var pending := 0
	for b in building_now:
		pending += int(b.info().supply)
	var spare := p.supply_cap + pending - p.supply_used
	if p.supply_cap + pending < UnitTypes.SUPPLY_MAX and spare <= 3 + 2 * rax.size() \
			and building_now.filter(func(b): return b.type_id == "depot").size() < 1 + floori(rax.size() / 3.0):
		_ai_build(p, "depot", workers)
	elif rax.size() < mini(AI_BARRACKS_PER_BASE * hqs.size(), AI_MAX_BARRACKS) and p.supply_cap >= 23 and workers.size() >= 14 \
			and not building_now.any(func(b): return b.type_id == "barracks"):
		_ai_build(p, "barracks", workers)
	elif rax.size() >= 2 and not mine_b.any(func(b): return b.type_id == "tower") and has_building(p.id, "barracks"):
		_ai_build(p, "tower", workers)  # opens up Mages
	elif rax.size() >= 3 and has_building(p.id, "tower") and not mine_b.any(func(b): return b.type_id == "armory"):
		_ai_build(p, "armory", workers)
	elif rax.size() >= 2 and has_building(p.id, "barracks") and army.size() >= 8 and not mine_b.any(func(b): return b.type_id == "reliquary"):
		_ai_build(p, "reliquary", workers)  # for Clerics; and Seraphim, later
	elif rax.size() >= 4 and has_building(p.id, "armory") and not mine_b.any(func(b): return b.type_id == "bestiary"):
		_ai_build(p, "bestiary", workers)

	elif rax.size() >= 4 and missing_tech(p.id, UnitTypes.get_building("vigil")) == "" and not mine_b.any(func(b): return b.type_id == "vigil") and p.minerals >= 450:
		_ai_build(p, "vigil", workers)
	# The crown goes to whichever idle Swordsman, Archer, Mage or Cleric is nearest it.
	for v in mine_b.filter(func(b): return b._vigil != null and not b.constructing and b._vigil.charged()):
		if not army.any(func(u): return u.order == Unit.Order.CROWN):
			Paragon.send(self, army.filter(func(u): return u.is_idle()), v)

	# A Watchtower at each base, on the side facing the middle of the map.
	if rax.size() >= 2 and not building_now.any(func(b): return b.type_id == "watchtower"):
		for hq in hqs:
			if mine_b.any(func(b): return b.type_id == "watchtower" and b.position.distance_to(hq.position) < 360.0):
				continue
			if p.minerals < UnitTypes.get_building("watchtower").cost + 50:
				break
			var spot = _ai_tower_spot(hq)
			if spot != null:
				var w = _ai_pick_builder(workers, terrain.cell_center(spot))
				if w != null and order_build(w, "watchtower", spot):
					break

	# Armory upgrades, for whichever unit it fields most of first.
	for arm in mine_b.filter(func(b): return b.type_id == "armory" and b.can_train() and b.queue.is_empty()):
		var counts := {"deadly_shot": 0, "tower_shield": 0, "blessed_silver": 0}
		for u in army:
			for id in counts:
				if UnitTypes.UPGRADES[id].unit == u.type_id:
					counts[id] += 1
		var ids: Array = counts.keys().filter(func(id): return not p.upgrades.has(id) and not is_researching(p.id, id))
		ids.sort_custom(func(x, y): return counts[x] > counts[y])
		if not ids.is_empty() and p.minerals >= UnitTypes.UPGRADES[ids[0]].cost + 100:
			start_research(arm, ids[0])

	for tw in mine_b.filter(func(b): return b.type_id == "tower" and b.can_train() and b.queue.is_empty()):
		if not p.upgrades.has("blink") and not is_researching(p.id, "blink") \
				and army.filter(func(u): return u.type_id == "mage").size() >= 3 \
				and p.minerals >= UnitTypes.UPGRADES.blink.cost + 100:
			start_research(tw, "blink")
	# Bestiary: a Grey Hawk for every five or so other fighters, and a Bear for every nine.
	var hawks := army.filter(func(u): return u.type_id == "grey_hawk").size()
	var bears := army.filter(func(u): return u.type_id == "bear").size()
	for best in mine_b.filter(func(b): return b.type_id == "bestiary" and b.can_train()):
		hawks += best.queue.count("grey_hawk")
		bears += best.queue.count("bear")
		if not best.queue.is_empty():
			continue
		if bears * 9 < army.size() - hawks - bears and p.minerals >= 275:
			if queue_unit(best, "bear"):
				bears += 1
		elif hawks * 5 < army.size() - hawks and p.minerals >= 160:
			if queue_unit(best, "grey_hawk"):
				hawks += 1

	# Infantry: mostly Archers, with Swordsmen up front (about one per three Archers), and from the
	# Reliquary a Cleric for every five fighters and a Seraphim for every nine; a Mage for every six. Queued units count toward the mix.
	var mix := {"archer": 0, "swordsman": 0, "cleric": 0, "mage": 0, "golem": 0, "seraphim": 0, "outrider": 0, "saint": 0, "lodestone": 0}
	for u in army:
		mix[u.type_id] = mix.get(u.type_id, 0) + 1
	var wizard_towers := mine_b.filter(func(b): return b.type_id == "tower")
	var reliquaries := mine_b.filter(func(b): return b.type_id == "reliquary")
	for b in rax + wizard_towers + reliquaries:
		for q in b.queue:
			mix[q] = mix.get(q, 0) + 1
	for b in reliquaries:
		if b.can_train() and b.queue.is_empty():
			if Experiments.on("saint") and mix.cleric > mix.saint and mix.saint * 8 < mix.archer + mix.swordsman - 4:
				if queue_unit(b, "saint"):
					mix.saint += 1
			elif mix.cleric * 5 < mix.archer + mix.swordsman - 2:
				if queue_unit(b, "cleric"):
					mix.cleric += 1
			elif has_building(p.id, "armory") and mix.seraphim * 9 < mix.archer + mix.swordsman - 3 and p.minerals >= 350:
				if queue_unit(b, "seraphim"):
					mix.seraphim += 1
	for b in wizard_towers:  # Mages come from the Wizard's Tower
		if b.can_train() and b.queue.is_empty() and mix.mage * 6 < mix.archer + mix.swordsman - 3:
			if queue_unit(b, "mage"):
				mix.mage += 1
		elif Experiments.on("lodestone") and b.can_train() and b.queue.is_empty() and mix.lodestone <= mix.golem and mix.lodestone * 9 < mix.archer + mix.swordsman - 3:
			if queue_unit(b, "lodestone"):
				mix.lodestone += 1
		elif b.can_train() and b.queue.is_empty() and mix.golem * 7 < mix.archer + mix.swordsman - 2 and p.minerals >= 350:
			if queue_unit(b, "golem"):  # and Golems, one behind every seven men
				mix.golem += 1
	for b in rax:
		if b.can_train() and b.queue.size() < 2:
			var pick := "archer"
			if mix.swordsman * 3 < mix.archer - 1:
				pick = "swordsman"
			elif Experiments.on("outrider") and has_building(p.id, "armory") and mix.outrider * 4 < mix.archer:
				pick = "outrider"
			if queue_unit(b, pick):
				mix[pick] += 1

	_ai_army(p, army, mine_b, 0, [], true)


## Army: defend the base if it's attacked, otherwise attack in waves. Casters cast, Mages
## perform the Rite, Treefolk root themselves in a fight.
## wave_extra: more units to wait for before a wave marches. escort: units that march with a
## wave but don't count toward it (the Horde's short-lived Gnawers and Broodlings).
## `cautious` (every AI race): a wave marches at its slowest unit's pace, so fast Wolves and Fae
## don't arrive alone, and goes only once the army outweighs the strongest foe's (by mineral
## value) or supply is nearly full.
func _ai_army(p: Player, army: Array, mine_b: Array, wave_extra := 0, escort := [], cautious := false) -> void:
	var threat = null
	for b in mine_b:
		var e = find_enemy_target(b, 500.0)
		if e != null and not e.is_building:
			threat = e
			break
	_ai_cast(army)
	_ai_blink(p, army)
	_ai_rite(p, army, threat)
	_ai_root(army)
	if threat != null:
		for u in army:
			if u.order in [Unit.Order.CAST, Unit.Order.RITE, Unit.Order.BLINK, Unit.Order.CROWN]:
				continue  # let the spell go off
			if u.ability == "anchor" and u.rooted and is_valid_target(u.target):
				continue  # an Engine dug in and shooting stays put
			if u.order != Unit.Order.ATTACK_MOVE or u.goal.distance_to(threat.position) > 300.0:
				u.command_attack_move(threat.position)
		return
	var idle := army.filter(func(u): return u.is_idle())
	var wave := (AI_FIRST_WAVE if p.waves_sent == 0 else AI_WAVE) + wave_extra
	if idle.size() >= wave and (not cautious or _ai_outweighs(p, army)):
		var goal = _ai_attack_goal(p, idle[0].position)
		if goal != null:
			p.waves_sent += 1
			idle.append_array(escort.filter(func(u): return is_instance_valid(u) and not u.dead and u.is_idle()))
			var pace := INF
			for u in idle:
				pace = minf(pace, u.speed)
			for u in idle:
				u.command_attack_move(goal + Vector2(randf_range(-50, 50), randf_range(-50, 50)))
				if cautious:
					u.march_speed = pace


const AI_OUTWEIGH := 1.15  # a cautious AI attacks with this much more army (by cost) than its foe

## Whether p's fighters are worth AI_OUTWEIGH times the strongest opponent's, or p is near max supply.
func _ai_outweighs(p: Player, army: Array) -> bool:
	return p.supply_used >= UnitTypes.SUPPLY_MAX - 20 or _ai_army_ratio(p, army) >= AI_OUTWEIGH


## p's fighters' worth (by cost) over the strongest opponent's (INF when they have none).
func _ai_army_ratio(p: Player, army: Array) -> float:
	var ours := 0.0
	for u in army:
		ours += UnitTypes.get_type(u.type_id).cost
	var theirs := {}
	for u in units:
		if u.player_id != p.id and not u.is_worker:
			theirs[u.player_id] = theirs.get(u.player_id, 0.0) + UnitTypes.get_type(u.type_id).cost
	var most := 0.0
	for v in theirs.values():
		most = maxf(most, v)
	return INF if most == 0.0 else ours / most


## With Dimensional Blink, an AI Mage marching with five or more friends jumps them all onto
## the enemy it's heading for once that's a little out of reach (over cliffs, past chokes).
func _ai_blink(p: Player, army: Array) -> void:
	if not p.upgrades.has("blink"):
		return
	var ab: Dictionary = UnitTypes.ABILITIES.blink
	for u in army:
		if not u.blink_ready() or u.order != Unit.Order.ATTACK_MOVE:
			continue
		var d: float = u.position.distance_to(u.goal)
		if d < 300.0 or d > 700.0:
			continue
		var friends := units_near(u.position, ab.radius).filter(func(o): return o.player_id == p.id and not o.is_worker)
		if friends.size() >= 6:
			u.command_blink(u.position + (u.goal - u.position).normalized() * ab.range)
			for f in friends:
				if f != u:
					f.command_stop()  # wait in the circle for the jump
			return  # one Blink at a time


## With the Forbidden Rite known, the AI turns its Mages into a Baloth whenever three of them
## are close together and out of a fight (keeping its Rites to one at a time).
func _ai_rite(p: Player, army: Array, threat) -> void:
	if rites.any(func(r): return r.owner == p.id):
		return
	var calm := army.filter(func(u): return can_rite(u) and u.order != Unit.Order.CAST \
			and (u.target == null or not is_valid_target(u.target)) \
			and (threat == null or u.position.distance_to(threat.position) > 400.0))
	for a in calm:
		var near := calm.filter(func(o): return o.position.distance_to(a.position) < 220.0)
		if near.size() >= 3:
			start_rite(near)
			return


## AI Mages cast Starfall, and Dryads Entangle, on the thickest clump of enemies in reach (at
## least three in the circle; Entangle only holds ground units).
func _ai_cast(army: Array) -> void:
	for u in army:
		if u.ability == "immolate":
			# A badly hurt Wildfire with foes close goes up now, while it can still reach them.
			if u.rush_left <= 0.0 and u.hp < u.max_hp * 0.35 and nearest_enemy_unit(u, 120.0) != null:
				u.start_rush()
			continue
		if u.ability == "firewake":
			# A Salamander lights its wake as it closes on three or more foes on the ground.
			if u.ability_ready() and units_near(u.position, 120.0).filter(func(o): return o.player_id != u.player_id and not o.dead and not o.flying).size() >= 3:
				u._beast.start_wake()
			continue
		if u.ability == "stand_fast":
			# A Bear roars when there are three or more foes close by and as many friends to look after.
			if u.ability_ready():
				var about := units_near(u.position, UnitTypes.ABILITIES.stand_fast.radius).filter(func(o): return not o.dead and o != u)
				var foes := about.filter(func(o): return o.player_id != u.player_id).size()
				if foes >= 3 and about.size() - foes >= 3:
					u._bulwark.stand_fast()
			continue
		if u.ability == "offering" and u.ability_ready() and u.order != Unit.Order.CAST:
			# Offer up a unit that's nearly spent (a timed one close to the end, or badly hurt) in
			# the thick of a fight, where the Bloodlust catches five or more of its comrades.
			var oab: Dictionary = UnitTypes.ABILITIES.offering
			var best_v = null
			var best_n := 4
			for v in units_near(u.position, oab.range + 40.0):
				if v == u or v.player_id != u.player_id or v.dead or v.is_worker or v.type_id == "baloth":
					continue
				var spent: bool = (v.life_max > 0.0 and v.life < 10.0) or v.hp < v.max_hp * 0.3
				if not spent or find_enemy_target(v, 200.0) == null:
					continue
				var n := units_near(v.position, oab.radius).filter(func(o): return o.player_id == u.player_id and not o.dead and not o.is_worker).size() - 1
				if n > best_n:
					best_n = n
					best_v = v
			if best_v != null:
				u.command_cast(best_v.position)
			continue
		if u.ability == "lead":
			# With four or more round him, and as many foes ahead but not on top of him, he takes them in.
			if u.ability_ready() and not Paragon.staged(u):
				var ab: Dictionary = UnitTypes.ABILITIES.lead
				var foes := units_near(u.position, 300.0).filter(func(o): return o.player_id != u.player_id and not o.dead)
				if foes.size() >= 4 and units_near(u.position, ab.radius).filter(func(o): return o.player_id == u.player_id and not o.is_worker and not o.dead).size() >= 5:
					var mid := Vector2.ZERO
					for f in foes:
						mid += f.position / foes.size()
					if mid.distance_to(u.position) > 80.0:
						u.command_cast(mid)
			continue
		if ParagonFeats.ai(self, u):
			continue
		if u._seraph != null:
			# It only gets to do this once: on four or more, or on two if it's badly hurt and might not get another chance.
			if u.ability_ready() and not u._seraph.busy() and u.order != Unit.Order.CAST:
				var ab: Dictionary = UnitTypes.ABILITIES.descend
				var foes := units_near(u.position, ab.range).filter(func(o): return o.player_id != u.player_id and not o.dead and not o.flying)
				var most := 1 if u.hp < u.max_hp * 0.45 else 3
				var spot = null
				for f in foes:
					var n := foes.filter(func(o): return o.position.distance_to(f.position) <= ab.radius).size()
					if n > most:
						most = n
						spot = f.position
				if spot != null:
					u.command_cast(spot)
			continue
		if u._hart != null:
			# He leaps on a crowd of four or more; and raises a thicket behind three or more who are close, to keep them there.
			if u._hart.busy() or u.order == Unit.Order.CAST:
				continue
			var lp: Dictionary = UnitTypes.ABILITIES.moonleap
			var foes := units_near(u.position, lp.range).filter(func(o): return o.player_id != u.player_id and not o.dead and not o.flying)
			if u.ability_ready() and lp.has("veil"):  # (with his herd: to where three or more of his own are hurt, and foes are on them)
				var most := 2
				var spot = null
				for f in units_near(u.position, lp.range):
					if f.player_id != u.player_id or f.dead or not foes.any(func(o): return o.position.distance_to(f.position) < 90.0):
						continue
					var n := units_near(f.position, lp.veil_radius).filter(func(o): return o.player_id == u.player_id and not o.dead and o.hp < o.max_hp * 0.8).size()
					if n > most:
						most = n
						spot = f.position
				if spot != null:
					u.command_cast(spot)
					continue
			elif u.ability_ready():
				var most := 3
				var spot = null
				for f in foes:
					var n := foes.filter(func(o): return o.position.distance_to(f.position) <= lp.radius).size()
					if n > most and f.position.distance_to(u.position) > 90.0:
						most = n
						spot = f.position
				if spot != null:
					u.command_cast(spot)
					continue
			if u._hart.wild_ready():
				var near := foes.filter(func(o): return o.position.distance_to(u.position) < 110.0)
				if near.size() >= 3:
					u.command_wildwood(u.position + (near[0].position - u.position).normalized() * 150.0)
			continue
		if u.ability == "screech" and u.ability_ready() and u.order != Unit.Order.CAST:
			# Screech where the cone catches the most foes (three or more).
			var sab: Dictionary = UnitTypes.ABILITIES.screech
			var near := units_near(u.position, sab.length).filter(func(o): return o.player_id != u.player_id and not o.dead)
			var best_n := 2
			var best_at = null
			for f in near:
				var dir: Vector2 = (f.position - u.position).normalized()
				var n := near.filter(func(o): return absf(dir.angle_to(o.position - u.position)) <= sab.angle).size()
				if n > best_n:
					best_n = n
					best_at = u.position + dir * 60.0
			if best_at != null:
				u.command_cast(best_at)
			continue
		if not u.ability_ready() or not u.ability in ["starfall", "entangle"] or u.order == Unit.Order.RITE:
			continue
		var ab: Dictionary = UnitTypes.ABILITIES[u.ability]
		var ground: bool = u.ability == "entangle"
		var foes := units_near(u.position, ab.range + ab.radius).filter(
				func(o): return o.player_id != u.player_id and not o.dead and not (ground and o.flying) \
				and u.position.distance_to(o.position) <= ab.range + ab.radius * 0.5)
		var best_n := 2
		var best_at = null
		for f in foes:
			var near := foes.filter(func(o): return o.position.distance_to(f.position) <= ab.radius * 0.8)
			if near.size() > best_n:
				var mid := Vector2.ZERO
				for o in near:
					mid += o.position
				best_n = near.size()
				best_at = mid / near.size()
		if best_at != null:
			u.command_cast(best_at)


## Treefolk root themselves when a fight comes to them (several foes close), and pull up again
## once it's over.
func _ai_root(army: Array) -> void:
	for u in army:
		if u.ability == "anchor":
			# An Infernal Engine with nothing left in reach pulls its stakes up to move on.
			if u.rooted and u._deploy <= 0.0 and not is_valid_target(u.target) and find_enemy_target(u, u.attack_range) == null:
				u.set_rooted(false)
			continue
		if u.ability == "aegis":
			Midtier.ai(self, u)
		if u.ability != "root":
			continue
		var near := units_near(u.position, 160.0).filter(func(o): return o.player_id != u.player_id and not o.flying)
		if not u.rooted and near.size() >= 3 and is_valid_target(u.target) and gap(u, u.target) <= u.attack_range + 4.0:
			u.set_rooted(true)
		elif u.rooted and units_near(u.position, 260.0).filter(func(o): return o.player_id != u.player_id).is_empty():
			u.set_rooted(false)


## The Faedrel AI: Mycolids all game, Spore Lanterns ahead of supply, Wildwood Hollows turning
## out wolves and Fae, an Enchanted Grove (two later) for Dryads, Centaurs and Gryphons, a Moonwell for its
## blessings and an Elder Ancient for Treefolk, Thorn
## Spires at each grove, research once a unit type is out in numbers, and the same attack waves.
const AI_HOLLOWS_PER_BASE := 3  # like the Humans' Barracks
const AI_MAX_HOLLOWS := 8

## The Abyssal Horde: Drudges summon Totems, Warrens (thrown into the pit, so it makes them
## steadily), an Altar and a Nest. It fields a swarm: Slingers, litters of Gnawers bred just
## before a fight and spent at once (they rot away), Shades, Hellpriests and Broodmothers; offers up its spent
## units for a Bloodlust, and with the Infernal Pact turns Hellpriests into Baloths.
const AI_MAX_WARRENS := 8  # Warrens and Blood Altars together, like the Humans' Barracks
const AI_ABYSS_WAVE_EXTRA := 4  # the Horde waits for a bigger wave (its units are smaller)

func _ai_tick_abyssal(p: Player) -> void:
	var r := race_info(p.id)
	var mine := units.filter(func(u): return u.player_id == p.id)
	var workers := mine.filter(func(u): return u.is_worker)
	var army := mine.filter(func(u): return not u.is_worker)
	var mine_b := buildings.filter(func(b): return b.player_id == p.id)
	var maws := mine_b.filter(func(b): return b.type_id == r.hq and not b.constructing)
	var warrens := mine_b.filter(func(b): return b.type_id == "warren")
	var altars := mine_b.filter(func(b): return b.type_id == "altar")
	var rising := mine_b.filter(func(b): return b.constructing)
	var has := func(id: String) -> bool: return mine_b.any(func(b): return b.type_id == id) \
			or planned_builds(p.id).any(func(c): return c.type == id)

	_ai_pools(p, workers, maws)
	for w in workers:
		if w.is_idle() and not maws.is_empty():
			var g = _ai_mining_base(maws, workers)
			var m = find_mineral_near(g.position, 600.0, w)
			if m != null:
				w.command_gather(m)

	# Drudges (a few spare, since each building costs one).
	var queued := 0
	for g in maws:
		queued += g.queue.count(r.worker)
	var target := mini(AI_WORKER_TARGET * maws.size() + 2, AI_WORKER_MAX)
	for g in maws:
		if g.queue.size() < 2 and workers.size() + queued < target:
			if queue_unit(g, r.worker):
				queued += 1

	# Expand once a base is busy, saving up for the Hellmaw (the swarm would spend every mineral).
	var all_maws := mine_b.filter(func(b): return b.type_id == r.hq)
	var saving := false
	if all_maws.size() < AI_MAX_BASES and workers.size() >= AI_EXPAND_WORKERS * all_maws.size() \
			and warrens.size() + altars.size() >= 2 and all_maws.size() == maws.size() \
			and not planned_builds(p.id).any(func(c): return c.type == r.hq):
		var site = _ai_expansion_site(p)
		saving = site != null and p.minerals < UnitTypes.get_building(r.hq).cost
		if site != null and not saving:
			var w = _ai_pick_builder(workers, terrain.cell_center(site))
			if w != null:
				order_build(w, r.hq, site - Vector2i.ONE)

	var pending := 0
	for b in rising:
		pending += int(b.info().supply)
	var spare := p.supply_cap + pending - p.supply_used
	if p.supply_cap + pending < UnitTypes.SUPPLY_MAX and spare <= 4 + 2 * (warrens.size() + altars.size()) \
			and rising.filter(func(b): return b.type_id == r.supply).size() < 1 + floori((warrens.size() + altars.size()) / 3.0):
		_ai_build(p, r.supply, workers)
	elif saving:
		pass  # nothing else until the new Hellmaw is paid for
	elif warrens.size() + altars.size() < mini(AI_BARRACKS_PER_BASE * maws.size(), AI_MAX_WARRENS) and p.supply_cap >= 23 \
			and workers.size() >= 13 and not rising.any(func(b): return b.type_id in ["warren", "altar"]):
		# Warrens for Gnawers, then Blood Altars (Souldrinkers and Hellpriests), about two to one.
		_ai_build(p, "altar" if has_building(p.id, "warren") and altars.size() < warrens.size() + 1 else "warren", workers)
	elif warrens.size() + altars.size() >= 4 and has_building(p.id, "altar") and not has.call("nest"):
		_ai_build(p, "nest", workers)
	elif warrens.size() + altars.size() >= 3 and has_building(p.id, "altar") and not has.call("works"):
		_ai_build(p, "works", workers)

	if warrens.size() + altars.size() >= 2 and not saving and not rising.any(func(b): return b.type_id == "bonespire"):
		for g in maws:
			if mine_b.any(func(b): return b.type_id == "bonespire" and b.position.distance_to(g.position) < 360.0):
				continue
			if p.minerals < UnitTypes.get_building("bonespire").cost + 50:
				break
			var spot = _ai_tower_spot(g, "bonespire")
			if spot != null:
				var w = _ai_pick_builder(workers, terrain.cell_center(spot))
				if w != null and order_build(w, "bonespire", spot):
					break

	var count := {}
	for u in army:
		count[u.type_id] = count.get(u.type_id, 0) + 1
	var wants := {"rabidfangs": count.get("gnawer", 0) >= 6,
			"infernal_pact": count.get("hellpriest", 0) >= 3,
			"draconic_aspect": count.get("salamander", 0) >= 2}
	for b in mine_b:
		if not b.can_train() or not b.queue.is_empty():
			continue
		for id in b.info().get("researches", []):
			if wants.get(id, false) and not p.upgrades.has(id) and not is_researching(p.id, id) \
					and p.minerals >= UnitTypes.UPGRADES[id].cost + 100:
				start_research(b, id)
				break

	# The mix: Souldrinkers at the core, Gnawers swarming round them (two for every Souldrinker
	# and a few more), a Hellpriest for every five fighters, a Broodmother for every seven, an
	# Infernal Engine for every six and (with a Blasted Works) a Salamander for every eight. Queued units count.
	var mix := {"gnawer": 0, "souldrinker": 0, "hellpriest": 0, "broodmother": 0, "engine": 0, "imp": 0, "gorewheel": 0, "salamander": 0}
	for u in army:
		if mix.has(u.type_id):
			mix[u.type_id] += 1
	for b in mine_b:
		for q in b.queue:
			if mix.has(q):
				mix[q] += 3 if q == "gnawer" else 1
	var total: int = mix.souldrinker + mix.hellpriest + mix.broodmother + mix.engine + mix.gorewheel + mix.salamander
	var flyers := units.filter(func(u): return u.player_id != p.id and u.flying and not u.scout).size()
	for b in mine_b:
		if saving or not b.can_train() or b.queue.size() >= 2:
			continue
		var pick := ""
		match b.type_id:
			"warren":
				if has_building(p.id, "works") and mix.salamander * 8 < total - 3 and p.minerals >= 300 and b.queue.is_empty():
					pick = "salamander"
				elif has_building(p.id, "nest") and mix.broodmother * 7 < total - 4 and p.minerals >= 275 and b.queue.is_empty():
					pick = "broodmother"
				elif mix.gnawer < mix.souldrinker * 2 + 6:
					pick = "gnawer"
			"altar":
				pick = "souldrinker"
				if mix.hellpriest * 5 < total - 3:
					pick = "hellpriest"
				elif mix.imp < flyers + floori(total / 5.0):  # one for every flyer out there, and a few besides
					pick = "imp"
			"works":
				if mix.engine * 6 < total - 2 and p.minerals >= 300 and b.queue.is_empty():
					pick = "engine"
				elif mix.gorewheel * 5 < total and p.minerals >= 250 and b.queue.is_empty():
					pick = "gorewheel"
		if pick != "" and queue_unit(b, pick):
			mix[pick] += 3 if pick == "gnawer" else 1
			if pick != "gnawer" and pick != "imp":
				total += 1

	_ai_army(p, army, mine_b, AI_ABYSS_WAVE_EXTRA, [], true)


func _ai_tick_faedrel(p: Player) -> void:
	var r := race_info(p.id)
	var mine := units.filter(func(u): return u.player_id == p.id)
	var workers := mine.filter(func(u): return u.is_worker)
	var army := mine.filter(func(u): return not u.is_worker)
	var mine_b := buildings.filter(func(b): return b.player_id == p.id)
	var groves := mine_b.filter(func(b): return b.type_id == r.hq and not b.constructing)
	var hollows := mine_b.filter(func(b): return b.type_id == "hollow")
	var growing := mine_b.filter(func(b): return b.constructing)
	var has := func(id: String) -> bool: return mine_b.any(func(b): return b.type_id == id) \
			or planned_builds(p.id).any(func(c): return c.type == id)

	_ai_pools(p, workers, groves)
	for w in workers:
		if w.is_idle() and not groves.is_empty():
			var g = _ai_mining_base(groves, workers)
			var m = find_mineral_near(g.position, 600.0, w)
			if m != null:
				w.command_gather(m)

	# Mycolids.
	var queued := 0
	for g in groves:
		queued += g.queue.count(r.worker)
	var target := mini(AI_WORKER_TARGET * groves.size(), AI_WORKER_MAX)
	for g in groves:
		if g.queue.is_empty() and workers.size() + queued < target:
			if queue_unit(g, r.worker):
				queued += 1

	# Expand once the groves we have are busy.
	# Faedrel fighters cost more than Human ones, so the bank seldom reaches a Heartgrove's price
	# by itself: once an army is out to cover it (6 for the second base, 10 for a third) the AI
	# holds back on fighters, towers and research until the grove is paid for.
	var all_groves := mine_b.filter(func(b): return b.type_id == r.hq)
	var saving := false
	if all_groves.size() < AI_MAX_BASES and workers.size() >= AI_EXPAND_WORKERS * all_groves.size() \
			and hollows.size() >= 2 and all_groves.size() == groves.size() \
			and not planned_builds(p.id).any(func(c): return c.type == r.hq):
		var site = _ai_expansion_site(p)
		if site != null and p.minerals >= UnitTypes.get_building(r.hq).cost:
			var w = _ai_pick_builder(workers, terrain.cell_center(site))
			if w != null:
				order_build(w, r.hq, site - Vector2i.ONE)
		elif site != null and army.size() >= (6 if all_groves.size() == 1 else 10) \
				and _ai_army_ratio(p, army) >= 0.9:
			saving = true  # only while our army can hold off theirs

	# Lanterns ahead of supply, then Hollows, then the tech.
	var pending := 0
	for b in growing:
		pending += int(b.info().supply)
	var spare := p.supply_cap + pending - p.supply_used
	if p.supply_cap + pending < UnitTypes.SUPPLY_MAX and spare <= 3 + 2 * hollows.size() \
			and growing.filter(func(b): return b.type_id == r.supply).size() < 1 + floori(hollows.size() / 3.0):
		_ai_build(p, r.supply, workers)
	elif hollows.size() < mini(AI_HOLLOWS_PER_BASE * groves.size(), AI_MAX_HOLLOWS) and p.supply_cap >= 23 \
			and workers.size() >= 14 and not growing.any(func(b): return b.type_id == "hollow"):
		_ai_build(p, "hollow", workers)
	elif has_building(p.id, "hollow") and mine_b.filter(func(b): return b.type_id == "enchanted").size() < (1 if hollows.size() < 3 else 2) \
			and not growing.any(func(b): return b.type_id == "enchanted"):
		_ai_build(p, "enchanted", workers)
	elif has_building(p.id, "enchanted") and not has.call("moonwell"):
		_ai_build(p, "moonwell", workers)
	elif hollows.size() >= 2 and has_building(p.id, "moonwell") and not has.call("ancient"):
		_ai_build(p, "ancient", workers)

	# A Thorn Spire at each grove, toward the middle of the map.
	if hollows.size() >= 2 and not saving and has_building(p.id, "hollow") and not growing.any(func(b): return b.type_id == "thornspire"):
		for g in groves:
			if mine_b.any(func(b): return b.type_id == "thornspire" and b.position.distance_to(g.position) < 360.0):
				continue
			if p.minerals < UnitTypes.get_building("thornspire").cost + 50:
				break
			var spot = _ai_tower_spot(g, "thornspire")
			if spot != null:
				var w = _ai_pick_builder(workers, terrain.cell_center(spot))
				if w != null and order_build(w, "thornspire", spot):
					break

	# Research, once there are enough of the unit it's for.
	var count := {}
	for u in army:
		count[u.type_id] = count.get(u.type_id, 0) + 1
	var wants := {"bloodmoon": count.get("wolf", 0) >= 4, "briarthorn": count.get("dryad", 0) >= 3,
			"moonwings": count.get("fae", 0) >= 4, "ironbark": count.get("treant", 0) >= 2,
			"verdant": army.size() >= 6, "mossguard": army.size() >= 10, "wildfervor": army.size() >= 14,
			"swiftmoss": army.size() >= 18}
	for b in mine_b:
		if saving or not b.can_train() or not b.queue.is_empty():
			continue
		for id in b.info().get("researches", []):
			if wants.get(id, false) and not p.upgrades.has(id) and not is_researching(p.id, id) \
					and p.minerals >= UnitTypes.UPGRADES[id].cost + 100:
				start_research(b, id)
				break

	# Units: wolves and Fae from the Hollows, Dryads, Centaurs and Gryphons from the Enchanted
	# Grove (about two wolves to each Dryad, a Centaur to every two Dryads), Treefolk from the Ancient. Queued ones count. (Wisps only scout: the AI doesn't train them.)
	var mix := {"wolf": 0, "dryad": 0, "fae": 0, "centaur": 0, "treant": 0, "tender": 0, "gryphon": 0, "hart": 0}
	for u in army:
		mix[u.type_id] = mix.get(u.type_id, 0) + 1
	for b in mine_b:
		for q in b.queue:
			if mix.has(q):
				mix[q] += 1
		if b.type_id == "treantseed":
			mix.treant += 1
	for c in planned_builds(p.id):
		if c.type == "treantseed":
			mix.treant += 1
	var total: int = mix.wolf + mix.dryad + mix.fae + mix.centaur + mix.treant + mix.tender + mix.gryphon
	# Treefolk are planted on the Bloom by a Mycolid, one at a time, about one in five.
	if not saving and has_building(p.id, "ancient") and mix.treant * 5 < total and p.minerals >= 275 + 50 \
			and p.supply_used + _seed_supply(p.id) + 4 <= p.supply_cap:
		_ai_build(p, "treantseed", workers)
	for b in mine_b:
		if not b.can_train() or b.queue.size() >= 2 or saving:
			continue
		var pick := ""
		match b.type_id:
			"hollow":
				pick = "wolf"
				if mix.fae * 4 < total - 2:
					pick = "fae"
			"enchanted":
				if mix.gryphon * 6 < total - 4 and p.minerals >= 350 and b.queue.is_empty():
					pick = "gryphon"
				elif mix.dryad * 2 < mix.wolf:
					pick = "dryad"
				elif mix.centaur * 2 < mix.dryad and p.minerals >= 175:
					pick = "centaur"
			"ancient":
				if not b.hart_called and total >= 12 and p.minerals >= 800 and b.queue.is_empty():
					pick = "hart"
		if pick != "" and queue_unit(b, pick):
			mix[pick] += 1
			total += 1

	_ai_army(p, army, mine_b, 0, [], true)


## Nearest enemy building to `from` (the AI knows where its opponents are, like an SC map preview).
func _ai_attack_goal(p: Player, from: Vector2):
	var best = null
	var best_d := INF
	for b in buildings:
		if b.player_id != p.id:
			var d := from.distance_to(b.position)
			if d < best_d:
				best_d = d
				best = b.position
	return best


func _ai_build(p: Player, type_id: String, workers: Array) -> void:
	if short_of(p, UnitTypes.get_building(type_id)) != "":
		return
	var spot = _ai_find_spot(p, type_id)
	if spot == null:
		return
	var center: Vector2 = (Vector2(spot) + Vector2.ONE * UnitTypes.get_building(type_id).size * 0.5) * Terrain.CELL
	var w = _ai_pick_builder(workers, center)
	if w != null:
		order_build(w, type_id, spot)


## Nearest mining worker that isn't carrying minerals (or any worker not already building).
func _ai_pick_builder(workers: Array, near: Vector2):
	var best = null
	var best_d := INF
	for w in workers:
		if w.order in [Unit.Order.BUILD, Unit.Order.PLACE] or not w.cmd_queue.is_empty():
			continue
		var d: float = w.position.distance_to(near) + (0.0 if w.carrying == 0 else 400.0)
		if d < best_d:
			best_d = d
			best = w
	return best


## Pools: once a base is going and there's something to make soldiers in, two workers draw from the pool beside it (three
## when it's short of Essence, and none when it has more than it can use). One is moved at a time.
func _ai_pools(p: Player, workers: Array, hqs: Array) -> void:
	if pools.is_empty() or workers.size() < 9 or not buildings.any(func(b): return b.player_id == p.id and not b.is_dropoff() and not b.info().trains.is_empty()):
		return
	var want := 3 if p.essence < 120 else (2 if p.essence < 350 else 0)
	for m in pools:
		if not hqs.any(func(b): return b.position.distance_to(m.position) < 300.0):
			continue
		var there := workers.filter(func(w): return is_instance_valid(w.mineral) and w.mineral == m)
		if there.size() < want:
			var w = _ai_pick_builder(workers.filter(func(o): return not there.has(o) and (o.mineral == null or not o.mineral.is_pool)), m.position)
			if w != null and w.position.distance_to(m.position) < 700.0:
				w.command_gather(m)
				return
		elif there.size() > want:
			var spare = there.filter(func(o): return o.carrying == 0)
			if not spare.is_empty():
				var field = find_mineral_near(m.position, 500.0, spare[0])
				if field != null:
					spare[0].command_gather(field)
			return


## The Command Center whose minerals have the fewest workers on them for their size.
func _ai_mining_base(hqs: Array, workers: Array):
	var best = hqs[0]
	var best_load := INF
	for hq in hqs:
		var fields := minerals.filter(func(m): return is_valid_target(m) and m.position.distance_to(hq.position) < 400.0).size()
		if fields == 0:
			continue
		var miners := workers.filter(func(w): return w.mineral != null and is_valid_target(w.mineral) \
				and w.mineral.position.distance_to(hq.position) < 400.0).size()
		var load := float(miners) / fields
		if load < best_load:
			best_load = load
			best = hq
	return best


## Centre cell of the free base site (minerals left, nobody's buildings there) nearest p's main.
func _ai_expansion_site(p: Player):
	var best = null
	var best_d := INF
	for site in Terrain.base_sites():
		var c: Vector2i = site.center
		var pos := terrain.cell_center(c)
		if not can_place(race_info(p.id).hq, c - Vector2i.ONE):
			continue
		if buildings.any(func(b): return b.position.distance_to(pos) < 320.0):
			continue
		if not minerals.any(func(m): return is_valid_target(m) and m.position.distance_to(pos) < 300.0):
			continue
		var d := Vector2(c).distance_to(Vector2(p.start_cell))
		if d < best_d:
			best_d = d
			best = c
	return best


## A free cell 3-5 cells out from a Command Center toward the middle of the map, on its level.
func _ai_tower_spot(hq, type_id := "watchtower"):
	var c: Vector2i = terrain.cell_of(hq.position)
	var toward: Vector2 = (MAP_SIZE * 0.5 - hq.position).normalized()
	var level := terrain.level_of(c)
	var best = null
	var best_score := -INF
	for dy in range(-5, 6):
		for dx in range(-5, 6):
			var off := Vector2(dx, dy)
			var r := off.length()
			if r < 3.0 or r > 5.5:
				continue
			var cell := c + Vector2i(dx, dy)
			if terrain.level_of(cell) != level or not can_place(type_id, cell, 1, hq.player_id):
				continue
			var score := off.normalized().dot(toward) - absf(r - 4.0) * 0.1
			if score > best_score:
				best_score = score
				best = cell
	return best


## A free spot near the main base, on the side away from the minerals, with a one-cell gap
## around it so units can always walk between buildings. Up on the main's plateau if there's
## room, anywhere nearby otherwise.
func _ai_find_spot(p: Player, type_id: String):
	var spot = _ai_find_spot_on(p, type_id, true)
	return spot if spot != null else _ai_find_spot_on(p, type_id, false)


func _ai_find_spot_on(p: Player, type_id: String, same_level: bool):
	var c := p.start_cell
	var corner := Vector2(-1 if c.x < Terrain.HALF else 1, -1 if c.y < Terrain.HALF else 1).normalized()
	var s: int = UnitTypes.get_building(type_id).size
	var home := terrain.level_of(c)
	for ring in range(3, 20):
		var options := []
		for dy in range(-ring, ring + 1):
			for dx in range(-ring, ring + 1):
				if maxi(absi(dx), absi(dy)) != ring:
					continue
				var center := Vector2(dx, dy)
				if center.normalized().dot(corner) > -0.2:
					continue  # keep the mineral line (and the corner behind it) clear
				var top_left := c + Vector2i(dx, dy) - Vector2i.ONE * floori(s / 2.0)
				if same_level and terrain.level_of(top_left) != home:
					continue
				if can_place(type_id, top_left, 1, p.id):
					options.append(top_left)
		if not options.is_empty():
			return options.pick_random()
	return null


# --- Units: lookups, targeting, separation ---------------------------------------

func _rebuild_grid() -> void:
	if _grid.is_empty():
		_grid.resize(GRID_W * GRID_W)
		for i in _grid.size():
			_grid[i] = []
	for i in _grid_used:
		_grid[i].clear()
	_grid_used.clear()
	for u in units:
		var x := clampi(int(u.position.x / CELL), 0, GRID_W - 1)
		var y := clampi(int(u.position.y / CELL), 0, GRID_W - 1)
		var i := y * GRID_W + x
		var cell: Array = _grid[i]
		if cell.is_empty():
			_grid_used.append(i)
		cell.append(u)


func units_near(pos: Vector2, r: float) -> Array:
	var out := []
	var r2 := r * r
	var x0 := clampi(int((pos.x - r) / CELL), 0, GRID_W - 1)
	var x1 := clampi(int((pos.x + r) / CELL), 0, GRID_W - 1)
	var y0 := clampi(int((pos.y - r) / CELL), 0, GRID_W - 1)
	var y1 := clampi(int((pos.y + r) / CELL), 0, GRID_W - 1)
	for y in range(y0, y1 + 1):
		var row := y * GRID_W
		for x in range(x0, x1 + 1):
			for u in _grid[row + x]:
				if not u.dead and u.position.distance_squared_to(pos) <= r2:
					out.append(u)
	return out


## Edge-to-edge distance between two units / buildings (building to building is approximate).
func gap(a, b) -> float:
	if not a.is_building:
		return b.edge_dist(a.position) - a.radius
	if not b.is_building:
		return a.edge_dist(b.position) - b.radius
	return b.edge_dist(a.position) - a.half


## Best enemy for `u` (a unit or building) to attack within r of its edge: armed units first,
## then workers, then buildings.
## The enemy u (a unit or a defensive building) should attack within r of its edge, by priority:
## first whatever can hurt it back (see target_tier), then other fighters, then workers, then
## buildings; within a tier, one already attacking u first, then the nearest.
func find_enemy_target(u, r: float):
	var best = null
	var best_score := INF
	# A unit's reach is a circle (its edge plus r plus the biggest foe's radius); a building's
	# square footprint reaches further at its corners.
	var reach: float = (u.half * 1.42 + r + 20.0) if u.is_building else (u.radius + r + 24.0)
	if not u.is_building:
		# A unit looking for a foe (most calls, and in a big fight each one weighs up a crowd): the
		# same rules as gap / can_target / target_tier, worked out inline.
		var upos: Vector2 = u.position
		var urad: float = u.radius
		var tall := Unit.TALL if u.attack_range < 60.0 and not u.flying else 1.0  # (as far as his arm's concerned: see gap_to)
		var pid: int = u.player_id
		var u_fly: bool = u.flying
		var u_lv := terrain.level_at(upos)
		var u_air: bool = u.can_hit_air()
		var vision: PackedByteArray = _vision[pid]
		var mn: float = u.min_reach()
		for o in units_near(upos, reach):
			if o.player_id == pid or o.lurking:
				continue
			var opos: Vector2 = o.position
			var d: float = Vector2(opos.x - upos.x, (opos.y - upos.y) * tall).length() - o.radius - urad
			if d > r or d < mn:
				continue
			if o.flying:
				if not u_air or not air_visible(pid, opos):
					continue
			elif not u_fly and terrain.level_at(opos) > u_lv and vision[_fog_index(opos)] != 1:
				continue  # up on higher ground we can't see
			var tier := 2 if o.is_worker else (0 if o.damage > 0.0 and o.heal_rate <= 0.0 and (not u_fly or o.can_hit_air()) else 1)
			var score := TIER_SPAN * tier + d - (TARGETING_ME_BONUS if o.target == u else 0.0)
			if score < best_score:
				best_score = score
				best = o
		return _best_building_target(u, r, reach, best, best_score)
	for o in units_near(u.position, reach):
		if o.player_id == u.player_id:
			continue
		var d := gap(u, o)
		if d > r or not can_target(u, o):
			continue
		var score := TIER_SPAN * target_tier(u, o) + d - (TARGETING_ME_BONUS if o.target == u else 0.0)
		if score < best_score:
			best_score = score
			best = o
	return _best_building_target(u, r, reach, best, best_score)


## find_enemy_target's buildings: whether one beats the best unit found so far.
func _best_building_target(u, r: float, reach: float, best, best_score: float):
	var mn: float = 0.0 if u.is_building else u.min_reach()
	for b in buildings:
		if b.player_id != u.player_id:
			if absf(b.position.x - u.position.x) > reach + b.half or absf(b.position.y - u.position.y) > reach + b.half:
				continue  # nowhere near
			var d := gap(u, b)
			if d > r or d < mn or not can_target(u, b):
				continue
			var score := TIER_SPAN * target_tier(u, b) + d - (TARGETING_ME_BONUS if b.target == u else 0.0)
			if score < best_score:
				best_score = score
				best = b
	return best


const TIER_SPAN := 10000.0         # any target in a better tier beats every one in a worse tier
const TARGETING_ME_BONUS := 60.0   # px: one already attacking us counts as this much nearer


## How urgently u should fight o (lower first):
##   0  a threat: a fighting unit that can hit u (a flyer is only threatened by units that hit
##      air), or a defensive building with u in its range
##   1  any other fighting unit (melee under a flyer, a healer, a unit that can't reach u)
##   2  a worker
##   3  any other building
func target_tier(u, o) -> int:
	if o.is_building:
		if o.can_attack() and gap(o, u) <= float(o.info().range):
			return 0
		return 3
	if o.is_worker:
		return 2
	return 0 if can_hurt(o, u) else 1


## Whether unit o can hurt u at all: it has an attack (healers don't), and can reach u in the air.
func can_hurt(o, u) -> bool:
	if o.damage <= 0.0 or o.heal_rate > 0.0:
		return false
	if not u.is_building and u.flying and not o.can_hit_air():
		return false
	return true


## Whether u may attack t: anything on its own level or below, but higher ground only while
## u's side has vision there (someone up there, as in StarCraft). Units without it walk up.
func can_target(u, t) -> bool:
	if not t.is_building and t.lurking and t.player_id != u.player_id:
		return false
	if not t.is_building and t.flying:
		return (u.is_building or u.can_hit_air()) and air_visible(u.player_id, t.position)
	if (not u.is_building and u.flying) or terrain.level_at(t.position) <= terrain.level_at(u.position):
		return true
	return _vision[u.player_id][_fog_index(t.position)] == 1


## Whether a player can see a flyer at pos: up in the air it's seen from any level, by any of
## their units or buildings with it in sight range (or the fog's usual vision of that spot).
func air_visible(pid: int, pos: Vector2) -> bool:
	if _vision[pid][_fog_index(pos)] == 1:
		return true
	for o in units_near(pos, 320.0):
		if o.player_id == pid and o.position.distance_to(pos) <= o.sight:
			return true
	for b in buildings:
		if b.player_id == pid and not b.constructing and b.position.distance_to(pos) <= b.sight:
			return true
	return false


## The wounded ally (not a building) a cleric should heal within r of its edge: the most hurt
## first, nearer ones breaking ties. null if everyone nearby is at full health.
func find_heal_target(u, r: float, exclude = null):
	var best = null
	var best_score := INF
	for o in units_near(u.position, r * 1.42 + 20.0):
		if o == u or o == exclude or o.player_id != u.player_id or o.hp >= o.max_hp:
			continue
		var d := gap(u, o)
		if d > r:
			continue
		var score: float = o.hp / o.max_hp * 300.0 + d
		if score < best_score:
			best_score = score
			best = o
	return best


## Pushes overlapping units apart, every unit at once (one pass over plain arrays, not each
## unit looking up its own neighbours). The rules:
##   - flyers only drift apart from other flyers, gently;
##   - phasing units (Baloth) walk through the crowd and nothing walks into them;
##   - the White Hart does too on the move, but standing or fighting he keeps his ground: everyone else makes room;
##   - workers busy on the mineral line pass through one another, and barely budge for others;
##   - nobody shoves an enemy who's standing his ground: whoever's walking gives way, and slips round him;
##   - otherwise the bigger of the two gives way less;
##   - a guard never shoves its ward: it yields the whole overlap, stepping aside if the ward
##     is on the move.
## Each unit moves by its share of every overlap it is in, measured from where everyone stood
## at the start of the pass.
const SEP_CELL := 48.0  # px: at least the widest two units' radii together, so overlaps are in adjacent cells
const SEP_W := int(MAP_SIZE.x / SEP_CELL) + 1
var _sep_head := PackedInt32Array()  # per cell: the first unit index in it (-1: none)
var _sep_next := PackedInt32Array()  # per unit: the next unit index in the same cell
var _sep_pos := PackedVector2Array()
var _sep_rad := PackedFloat32Array()
var _sep_kind := PackedByteArray()   # 0 on foot, 1 flying, 2 phasing, 3 a worker on the mineral line, 4 keeping his ground
var _sep_guard := PackedByteArray()  # 1: guarding another unit
var _sep_walk := PackedByteArray()   # 1: it walked this step
var _sep_side := PackedInt32Array()  # whose it is
var _sep_move := PackedVector2Array()


func _separate_all() -> void:
	var n := units.size()
	if n == 0:
		return
	if _sep_head.size() != SEP_W * SEP_W:
		_sep_head.resize(SEP_W * SEP_W)
	_sep_head.fill(-1)
	for a in [_sep_next, _sep_pos, _sep_rad, _sep_kind, _sep_guard, _sep_walk, _sep_side, _sep_move]:
		a.resize(n)
	_sep_move.fill(Vector2.ZERO)
	for i in n:
		var u = units[i]
		var p: Vector2 = u.position
		_sep_pos[i] = p
		_sep_rad[i] = u.radius
		_sep_kind[i] = 1 if u.flying or Paragon.staged(u) else (2 if u.phasing else (3 if u.is_worker and u.is_gathering() else 0))
		if u._hart != null and not u._moved and not u._hart.busy():
			_sep_kind[i] = 4
		_sep_guard[i] = 1 if u.order == Unit.Order.PROTECT else 0
		_sep_walk[i] = 1 if u._moved else (2 if u.planted() else 0)
		_sep_side[i] = u.player_id
		var c := clampi(int(p.y / SEP_CELL), 0, SEP_W - 1) * SEP_W + clampi(int(p.x / SEP_CELL), 0, SEP_W - 1)
		_sep_next[i] = _sep_head[c]
		_sep_head[c] = i
	# Every pair once: each unit with those after it in its own cell, and with everyone in four of
	# its cell's neighbours (right, and the three below), so no pair of cells is visited twice.
	for i in n:
		var p := _sep_pos[i]
		var r := _sep_rad[i]
		var cx := clampi(int(p.x / SEP_CELL), 0, SEP_W - 1)
		var cy := clampi(int(p.y / SEP_CELL), 0, SEP_W - 1)
		var j := _sep_next[i]
		while j != -1:
			var d := p - _sep_pos[j]
			var md := r + _sep_rad[j]
			if absf(d.x) < md and absf(d.y) * Unit.TALL < md:
				_sep_pair(i, j)
			j = _sep_next[j]
		for c in [cy * SEP_W + cx + 1 if cx + 1 < SEP_W else -1,
				(cy + 1) * SEP_W + cx - 1 if cy + 1 < SEP_W and cx > 0 else -1,
				(cy + 1) * SEP_W + cx if cy + 1 < SEP_W else -1,
				(cy + 1) * SEP_W + cx + 1 if cy + 1 < SEP_W and cx + 1 < SEP_W else -1]:
			if c < 0:
				continue
			j = _sep_head[c]
			while j != -1:
				var d := p - _sep_pos[j]
				var md := r + _sep_rad[j]
				if absf(d.x) < md and absf(d.y) * Unit.TALL < md:
					_sep_pair(i, j)
				j = _sep_next[j]
	for i in n:
		var k := _sep_kind[i]
		var p := _sep_pos[i]
		var r := _sep_rad[i]
		var by := _sep_move[i]
		if k != 1:  # it's shouldered aside, however many it's in among: it doesn't leap
			by = by.limit_length(maxf(units[i].speed * 1.6 / PHYSICS_HZ, 4.0))
		var np := (p + by).clamp(Vector2(r, r), MAP_SIZE - Vector2(r, r))
		if k != 1:
			np = terrain.push_out(np, r)
		if np != p:
			units[i].position = np


## One pair's overlap, shared out between them by the rules above.
func _sep_pair(i: int, j: int) -> void:
	var d := _sep_pos[i] - _sep_pos[j]
	var min_d := _sep_rad[i] + _sep_rad[j]
	if absf(d.x) >= min_d or absf(d.y) * Unit.TALL >= min_d:
		return
	var seen := (d * Vector2(1.0, Unit.TALL)).length()
	if seen >= min_d:
		return
	var dist := d.length()
	if seen > 0.01:
		min_d *= dist / seen  # how far apart they ought to be, in this direction
	var ki := _sep_kind[i]
	var kj := _sep_kind[j]
	var dir := Vector2.RIGHT.rotated(randf() * TAU) if dist < 0.01 else d / dist
	var over := min_d - dist
	if ki == 1 or kj == 1:
		if ki == 1 and kj == 1:  # a flock drifts apart
			_sep_move[i] += dir * over * (4.8 / PHYSICS_HZ)
			_sep_move[j] -= dir * over * (4.8 / PHYSICS_HZ)
		return
	if ki == 2 or kj == 2 or (ki == 3 and kj == 3):
		return
	if ki == 4 or kj == 4:
		if kj != 4:
			_sep_move[j] -= dir * over
		elif ki != 4:
			_sep_move[i] += dir * over
		return
	_sep_move[i] += _sep_share(i, j, dir, d) * over
	_sep_move[j] += _sep_share(j, i, -dir, -d) * over


## Which way unit u has to go to get clear of comrades it's standing too much on top of (ZERO: it has room enough).
func elbow_room(u) -> Vector2:
	var away := Vector2.ZERO
	for v in units_near(u.position, u.radius + 26.0):
		if v == u or v.player_id != u.player_id or v.flying or v.dead or v.phasing:
			continue
		var d: Vector2 = u.position - v.position
		var min_d: float = u.radius + v.radius
		if absf(d.x) < min_d and absf(d.y) * Unit.TALL < min_d:
			var over := min_d - (d * Vector2(1.0, Unit.TALL)).length()
			if over > min_d * 0.15 and (v.planted() or v.get_index() < u.get_index()):  # (of two both looking, one stays)
				away += (d.normalized() if d.length() > 0.01 else Vector2.RIGHT.rotated(randf() * TAU)) * over
	return away


## How far (as a fraction of the overlap, along its direction) unit a moves off unit b.
func _sep_share(a: int, b: int, dir: Vector2, d: Vector2) -> Vector2:
	if _sep_guard[a] == 1 or _sep_guard[b] == 1:
		var ua = units[a]
		var ub = units[b]
		if _sep_guard[b] == 1 and ub.escort == ua:
			return Vector2.ZERO  # its guard yields instead
		if _sep_guard[a] == 1 and ua.escort == ub:
			if ub.is_walking():  # step aside out of the moving ward's way
				return (dir + ub._facing.orthogonal() * signf(ub._facing.orthogonal().dot(d) + 0.001)).normalized()
			return dir
	# Nobody shifts somebody who's fighting where he stands. (Two such, badly overlapped, creep apart: too slowly to see.)
	if _sep_walk[a] == 2:
		var min_d := _sep_rad[a] + _sep_rad[b]
		var over := min_d - (d * Vector2(1.0, Unit.TALL)).length()
		return dir * minf(0.1 / maxf(over, 0.1), 0.5) if _sep_walk[b] == 2 and over > min_d * 0.3 else Vector2.ZERO
	if _sep_walk[a] == 0 and _sep_walk[b] == 2 and _sep_kind[a] != 3:
		return dir
	# Somebody walking gives way to whoever's standing: to any foe, and to a comrade who's fighting where he stands.
	if (_sep_walk[a] == 1) != (_sep_walk[b] == 1) and (_sep_side[a] != _sep_side[b] or _sep_walk[a] == 2 or _sep_walk[b] == 2):
		if _sep_walk[a] != 1:
			return Vector2.ZERO  # it stands its ground
		if _sep_kind[a] != 3:
			var to: Vector2 = units[a]._facing
			if to.dot(dir) > -0.2:
				return dir
			var round_ := dir.orthogonal()  # walking right into him: round whichever side is nearer the way it's going
			var turn := to.dot(round_)
			return dir + round_ * (0.9 if turn > 0.02 or (turn > -0.02 and a % 2 == 0) else -0.9)
	if _sep_kind[a] == 3:
		return dir * 0.15
	if _sep_kind[b] == 3:
		return dir * 0.5
	var wa := _sep_rad[a] * _sep_rad[a]
	var wb := _sep_rad[b] * _sep_rad[b]
	return dir * (wb / (wa + wb))


func on_unit_killed(u, killer_id: int) -> void:
	units.erase(u)
	selection.erase(u)
	players[u.player_id].supply_used -= u.supply
	if u._infested > 0.0:
		_burst_spiderlings(u)
	_drink_souls(u)
	if story != null:
		story.killed(u, killer_id)
	if veterans:
		Veterans.fell(u)
	if killer_id >= 0 and killer_id != u.player_id:
		players[killer_id].kills += 1
	if UnitTypes.get_type(u.type_id).has("windup"):
		if u.player_id == HUMAN or is_visible_at(u.position):
			_effects.append(TreefolkFx.timber(u))
			sfx.play("treant_fall", u.position)
	elif u._feel != null and not Falls.has(u):
		u._feel.fall()
	elif u.player_id == HUMAN or is_visible_at(u.position):
		if Falls.has(u):
			Falls.fall(u)
			return
		_add_effect("death", u.position, u.color, 0.4)
		_add_debris(u.position, u.color, u.radius)
		sfx.play("death", u.position, 10.0 / u.radius)


## Sound for a unit's attack, if the local player can see it. Melee sounds include the impact;
## a missile's impact plays when it lands (on_shot_landed).
func on_unit_fired(u, _target) -> void:
	if u.player_id != HUMAN and not is_visible_at(u.position):
		return
	var t: Dictionary = UnitTypes.get_type(u.type_id)
	if not u.is_charging():  # (a charge going home has its own sound: unit_feel.gd)
		sfx.play(t.by_hand_sound if u.by_hand else t.get("attack_sound", "clank"), u.position)
	if u.by_hand:
		return  # (nothing leaves its hand)
	if t.get("shot_style", "") in ["arrow", "thorn"]:
		var from: Vector2 = u.position + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing)
		var flight: float = t.get("shot_time", 0.08)
		_effects.append({"kind": "arrow", "pos": from, "to": u._shot_to, "flight": flight, "javelin": u.color if t.has("javelin") else null,
				"deadly": u.unarmored_bonus > 0.0, "thorn": t.shot_style == "thorn", "briar": u.slow >= 0.45,
				"color": Color.WHITE, "t": 0.0, "dur": flight + ARROW_TRAIL_FADE})
	elif t.get("shot_style", "") == "fire":
		var from: Vector2 = u.pick_point() + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing) + (Vector2(0, -0.2 * Unit.FLY_LIFT) if u.flying else Vector2.ZERO)
		var flight: float = t.get("shot_time", 0.3)
		_effects.append({"kind": "fire", "pos": from, "target": _target if u._wall == null else null, "to": u._shot_to,
				"flight": flight, "trail": [], "color": Color.WHITE, "t": 0.0, "dur": flight + FIRE_TRAIL_FADE})
	elif t.get("shot_style", "") == "orb":
		var from: Vector2 = (u.pick_point() if u.flying else u.position) + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing) + Vector2(0, -4)
		var flight: float = t.get("shot_time", 0.3)
		_effects.append({"kind": "orb", "pos": from, "target": _target if u._wall == null else null, "to": _target.position if u._wall == null else u._shot_to,
				"flight": flight, "bend": 0.0 if t.get("shot_look", "") == "holyfire" else randf_range(-1.0, 1.0), "trail": [],
				"color": t.get("shot_color", UnitTypes.ABILITIES.starfall.color), "small": u.flying, "look": t.get("shot_look", ""),
				"t": 0.0, "dur": flight + ORB_TRAIL_FADE})


## A Baloth's claws tear through `at`: every other ground foe within its smash radius takes the
## full damage too. (unit_feel.gd draws the rips they leave in the air.) Returns the kills.
func smash(u, at: Vector2, struck) -> int:
	var info: Dictionary = UnitTypes.get_type(u.type_id)
	var kills := 0
	for o in units_near(at, info.smash + 24.0):
		if o == struck or o.player_id == u.player_id or o.dead or o.flying:
			continue
		if o.position.distance_to(at) <= info.smash + o.radius:
			o.hitstop((o.position - u.position).normalized() * 11.0)
			o.take_damage(u.attack_damage(o), u.player_id)
			if o.dead:
				kills += 1
	if is_instance_valid(struck) and not struck.is_building:
		struck.hitstop((at - u.position).normalized() * 13.0)
	return kills


## A Fae's bolt leaps on from the foe it hit (`from`, at `at`) to the nearest other foe within
## bounce_range, `n` times, each leap doing `bounce` of the damage. Returns the kills.
func bounce(u, from, at: Vector2, n: int) -> int:
	var info: Dictionary = UnitTypes.get_type(u.type_id)
	var hit := [from]
	var kills := 0
	var pos := at
	var path := PackedVector2Array([at])
	for i in n:
		var best = null
		var best_d: float = info.bounce_range
		for o in units_near(pos, info.bounce_range + 20.0):
			if o.player_id == u.player_id or o.dead or hit.has(o) or not can_target(u, o):
				continue
			var d: float = o.pick_point().distance_to(pos)
			if d < best_d:
				best_d = d
				best = o
		if best == null:
			break
		hit.append(best)
		pos = best.pick_point()
		path.append(pos)
		best.take_damage(u.damage * info.bounce, u.player_id)
		if best.dead:
			kills += 1
	if path.size() > 1 and (u.player_id == HUMAN or is_visible_at(at)):
		_effects.append({"kind": "zap", "pts": path, "pos": at, "color": info.get("shot_color", Color.WHITE), "t": 0.0, "dur": 0.3})
		sfx.play("fae_hit", path[path.size() - 1], 1.25)
	return kills


## A Wisp reaches its target and bursts: every foe (ground or air) within burst_radius takes the
## burst damage, the target too even if it's a building, and the Wisp is gone.
func burst(u, target) -> void:
	var info: Dictionary = UnitTypes.get_type(u.type_id)
	var at: Vector2 = target.pick_point() if not target.is_building else u.position
	if target.is_building:
		target.take_damage(info.burst, u.player_id)
	for o in units_near(at, info.burst_radius + 20.0):
		if o.player_id == u.player_id or o.dead or o.pick_point().distance_to(at) > info.burst_radius + o.radius:
			continue
		o.take_damage(info.burst, u.player_id)
	if u.player_id == HUMAN or is_visible_at(at):
		_effects.append({"kind": "burst", "pos": at, "radius": info.burst_radius, "color": UnitTypes.BLOOM_COLOR, "t": 0.0, "dur": 0.45})
		_add_sparks(at, UnitTypes.BLOOM_COLOR.lerp(Color(0.8, 0.6, 1.0), 0.4), 14, 0.55, info.burst_radius * 1.3)
	u.die(-1)


## Entangle's roots burst up: every enemy ground unit in the circle is held fast and hurt.
func _entangle_lands(e: Dictionary) -> void:
	var caster = e.caster if is_valid_target(e.caster) else null
	for o in units_near(e.pos, e.radius + 20.0):
		if o.player_id == e.owner or o.dead or o.flying or o.position.distance_to(e.pos) > e.radius + o.radius * 0.5:
			continue
		o.entangle(e.hold)
		o.take_damage(e.damage, e.owner)
		if o.dead and caster != null:
			caster.kills += 1
	if e.owner == HUMAN or is_visible_at(e.pos):
		sfx.play("entangle", e.pos)
		_add_debris(e.pos, Color(0.3, 0.22, 0.12), 6.0)


## A Treefolk sinks its roots in or pulls them up.
func on_rooted(u, on: bool) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		if u.ability == "aegis":
			sfx.play("holy_fire_hit" if on else "golem_step", u.position)
			return
		if u.ability == "anchor":  # an Infernal Engine drives its stakes in (or wrenches them out)
			sfx.play("engine_setup" if on else "engine_pack", u.position)
			if on:
				_add_debris(u.position + Vector2(0, u.radius * 0.5), Color(0.25, 0.15, 0.08), 8.0)
			return
		sfx.play("root", u.position, 1.0 if on else 1.3)
		_effects.append(TreefolkFx.quake(u.position + Vector2(0, u.radius), u._facing, PI, u.radius * 0.5, u.radius * 1.7))
		_effects.append(TreefolkFx.leaves(u.position, 6, 24.0, 62.0, u.color))
		_shake_at(u.position, 0.4)


## A Moonwell's light mends a unit: now and then a mote of silver rises off it.
func on_aura_healed(_b, u) -> void:
	if randf() < 0.35 and (u.player_id == HUMAN or is_visible_at(u.position)):
		_effects.append({"kind": "mend", "pos": u.position + Vector2(randf_range(-6, 6), -4), "color": Color(0.7, 0.85, 1.0), "t": 0.0, "dur": 0.7})


# --- The Infernal Engine ------------------------------------------------------------

const FIREBALL_WHISTLE := 0.75  # s before landing that the fireball's howl starts


## An Infernal Engine lets fly: a fireball lobbed high that comes down, shot_time s later, where
## the target stood when it fired (a unit that moves off can dodge it).
func launch_fireball(u, target) -> void:
	var t: Dictionary = UnitTypes.get_type(u.type_id)
	var from: Vector2 = u.position + UnitTypes.muzzle_offset(u.type_id, u.radius, u._facing)
	var to: Vector2 = target.position
	_effects.append({"kind": "fireball", "pos": from, "to": to, "flight": t.shot_time, "radius": t.splash,
			"apex": clampf(110.0 + from.distance_to(to) * 0.3, 140.0, 260.0), "owner": u.player_id,
			"shooter": u, "type": u.type_id, "seed": randf() * 100.0, "whistled": false, "landed": false,
			"t": 0.0, "dur": t.shot_time + 0.02})
	if u.player_id == HUMAN or is_visible_at(u.position):
		sfx.play(t.attack_sound, u.position)


## Where a fireball is k (0..1) through its flight: [the ground under it, its height]. It shoots
## up fast, hangs near the top of its arc a moment, then plunges, faster and faster.
func _fireball_at(e, k: float) -> Array:
	var h: float
	var x: float
	if k < 0.35:
		var f := k / 0.35
		h = 1.0 - (1.0 - f) * (1.0 - f)
		x = 0.38 * (1.3 * f - 0.3 * f * f)
	elif k < 0.62:
		var f := (k - 0.35) / 0.27
		h = 1.0 + 0.05 * sin(f * PI)
		x = 0.38 + 0.17 * f
	else:
		var f := (k - 0.62) / 0.38
		h = 1.0 - pow(f, 2.4)
		x = 0.55 + 0.45 * (0.6 * f + 0.4 * f * f)
	var pos: Vector2 = e.pos
	return [pos.lerp(e.to, x), h * float(e.apex)]


## It crashes down: every ground foe within its splash takes its damage (full at the centre, half
## at the edge; buildings take the Engine's building_bonus more), and hellfire takes hold there.
func _fireball_lands(e) -> void:
	var t: Dictionary = UnitTypes.get_type(e.type)
	var at: Vector2 = e.to
	var pid: int = e.owner
	var wall = Midtier.screen(self, e.pos, pid, at)
	if wall != null:  # it goes off on a Saint's dome, and nobody under it is burnt
		Midtier.stop(wall, t.damage * 1.5, Midtier.edge(wall, e.pos, at))
		_shake_at(at, 0.5)
		if is_visible_at(at):
			sfx.play(t.impact_sound, at)
		return
	var splash: float = t.splash
	var shooter = e.shooter if is_instance_valid(e.shooter) and not e.shooter.dead else null
	for o in units_near(at, splash + 30.0):
		if o.player_id == pid or o.dead or o.flying:
			continue
		var d := maxf(o.position.distance_to(at) - o.radius, 0.0)
		if d > splash:
			continue
		o.take_damage(t.damage * lerpf(1.0, 0.5, d / splash), pid)
		if o.dead and shooter != null:
			shooter.kills += 1
	for b in buildings.duplicate():
		if b.player_id == pid or b.dead:
			continue
		var near := Vector2(clampf(at.x, b.position.x - b.half, b.position.x + b.half), clampf(at.y, b.position.y - b.half, b.position.y + b.half))
		var d := near.distance_to(at)
		if d <= splash:
			b.take_damage(t.damage * (1.0 + t.get("building_bonus", 0.0)) * lerpf(1.0, 0.5, d / splash), pid)
	_effects.append({"kind": "hellfire", "pos": at, "radius": t.hellfire_radius, "owner": pid, "type": e.type,
			"tick": 0.0, "seed": randf() * 100.0, "t": 0.0, "dur": t.hellfire_time})
	if pid == HUMAN or is_visible_at(at):
		sfx.play(t.impact_sound, at)
		_effects.append({"kind": "fireball_impact", "pos": at, "radius": splash, "seed": randf() * 100.0, "t": 0.0, "dur": 0.9})
		_add_sparks(at, Color(1.0, 0.45, 0.08), 18, 0.8, 110.0)
		_add_debris(at, Color(0.25, 0.15, 0.08), 14.0)
		_shake_at(at, 1.0)


## Hellfire left where a fireball landed: foes standing in it catch fire (and keep burning a
## moment after they get out).
func _hellfire_burns(e) -> void:
	var t: Dictionary = UnitTypes.get_type(e.type)
	for o in units_near(e.pos, e.radius + 20.0):
		if o.player_id != e.owner and not o.dead and not o.flying and o.position.distance_to(e.pos) <= e.radius + o.radius * 0.5:
			o.ignite(t.hellfire_dps, 0.6, e.owner)


## Shakes the view, the harder the nearer `at` is to the middle of the screen.
func _shake_at(at: Vector2, strength: float) -> void:
	var near := clampf(1.0 - at.distance_to(camera.get_screen_center_position()) / 900.0, 0.0, 1.0)
	_shake = maxf(_shake, strength * near)


## The fireball in the air: a churning ball of hellfire trailing embers and black smoke, its
## shadow swelling on the ground under it, and a ring of fire closing in where it will land.
func _draw_fireball(e) -> void:
	var k: float = clampf(e.t / e.flight, 0.0, 1.0)
	if k >= 1.0:
		return
	var warn_seen: bool = e.owner == HUMAN or is_visible_at(e.to)
	var p: Array = _fireball_at(e, k)
	var ground: Vector2 = p[0]
	var h: float = p[1]
	if not (warn_seen or e.owner == HUMAN or is_visible_at(ground)):
		return
	var now := Time.get_ticks_msec() * 0.001 + float(e.seed)
	var low := 1.0 - clampf(h / float(e.apex), 0.0, 1.0)  # 0 high up, 1 at the ground
	var r: float = e.radius
	if warn_seen:
		HellShot.warning(overlay, e.to, r, k)
	# Its shadow on the ground.
	overlay.draw_set_transform(ground, 0.0, Vector2(1.0, 0.5))
	overlay.draw_circle(Vector2.ZERO, 6.0 + 12.0 * low, Color(0, 0, 0, 0.1 + 0.35 * low))
	overlay.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var at := ground - Vector2(0.0, h)
	var path := PackedVector2Array([at])  # where it is, and where it was a moment ago
	for j in range(1, 15):
		var kj := k - j * 0.013
		if kj <= 0.0:
			break
		var pj: Array = _fireball_at(e, kj)
		path.append(pj[0] - Vector2(0.0, pj[1]))
	HellShot.ball(overlay, path, now, low, clampf(1.0 - absf(k - 0.48) / 0.14, 0.0, 1.0))


## licking up out of it, dying down at the end.
func _draw_hellfire(e) -> void:
	if not (e.owner == HUMAN or is_visible_at(e.pos)):
		return
	var a := clampf(e.t / 0.2, 0.0, 1.0) * clampf((e.dur - e.t) / 0.8, 0.0, 1.0)
	HellShot.ground(bloom_layer, e.pos, e.radius, a, Time.get_ticks_msec() * 0.001 + float(e.seed), float(e.seed))


## The fireball hits: a white flash, a shockwave ring racing out, a column of fire climbing and a
## blast of flame and black smoke rolling up.
func _draw_fireball_impact(e) -> void:
	HellShot.impact(overlay, e.pos, e.radius, e.t / e.dur, float(e.seed))


# --- The Souldrinker -----------------------------------------------------------------

## A unit falls, friend or foe: every Souldrinker close by drinks its soul and heals.
func _drink_souls(dead_u) -> void:
	for o in units_near(dead_u.position, 220.0):
		if o == dead_u or o.dead:
			continue
		var heal: float = o._tdef.get("soul_drink", 0.0)
		if heal <= 0.0 or o.position.distance_to(dead_u.position) > o._tdef.soul_range:
			continue
		o.hp = minf(o.hp + heal, o.max_hp)
		if o._feel != null:
			o._feel.soul_coming()
		if o.player_id == HUMAN or is_visible_at(o.position):
			_effects.append({"kind": "soul", "pos": dead_u.position, "target": o, "to": o.position,
					"bend": randf_range(-1.0, 1.0), "t": 0.0, "dur": 0.65})
			sfx.play("soul_sip", o.position)


## A soul drawn out of the dead into a Souldrinker: a pale wisp arcing over, its trail fading,
## a flare of pale light where it's swallowed.
func _draw_soul(e) -> void:
	var k: float = e.t / e.dur
	var to: Vector2 = e.target.position - Vector2(0, 8) if is_instance_valid(e.target) and not e.target.dead else e.to
	var c := Color(0.7, 0.9, 1.0)
	for j in range(8, -1, -1):
		var kj := clampf(k * 1.25 - j * 0.035, 0.0, 1.0)
		var p: Vector2 = Vector2(e.pos).lerp(to, kj * kj * (3.0 - 2.0 * kj))
		var arc: Vector2 = Vector2(float(e.bend) * 18.0, -30.0) * sin(kj * PI)
		var fade := 1.0 - j / 9.0
		overlay.draw_circle(p + arc, (2.8 - j * 0.22) * (1.0 if k < 0.8 else (1.0 - k) * 5.0), Color(c, 0.75 * fade))
	if k > 0.75:
		var f := (k - 0.75) / 0.25
		overlay.draw_circle(to, 6.0 + 10.0 * f, Color(c, 0.4 * (1.0 - f)))


# --- Dimensional Blink ---------------------------------------------------------------

## A Mage's Blink goes off: it and every friendly unit within the radius (fliers too, not
## workers busy mining) jump by the same offset, at most `range`; ground units land on the
## nearest open ground. They arrive standing still.
func blink(u, to: Vector2) -> void:
	if u.dead:
		return
	var ab: Dictionary = UnitTypes.ABILITIES.blink
	var off: Vector2 = (to - u.position).limit_length(ab.range)
	var from: Vector2 = u.position
	u.blink_cd = ab.cooldown
	var group := units_near(from, ab.radius).filter(func(o): return o.player_id == u.player_id and not o.dead \
			and not (o.is_worker and o.order in [Unit.Order.GATHER, Unit.Order.RETURN, Unit.Order.BUILD]))
	if not group.has(u):
		group.append(u)
	var who := []  # (for mage_fx.gd)
	for o in group:
		var was: Vector2 = o.position
		var p: Vector2 = o.position + off
		o.position = p.clamp(Vector2.ONE * 8.0, Vector2.ONE * (Terrain.SIZE * Terrain.CELL - 8.0)) if o.flying else terrain.nearest_open(p)
		o.reset_physics_interpolation()  # a jump, not a glide
		who.append([was, o.position, o.radius])
		if o.order in [Unit.Order.MOVE, Unit.Order.ATTACK_MOVE, Unit.Order.IDLE, Unit.Order.PROTECT]:
			o.command_stop()
	if u.player_id == HUMAN or is_visible_at(from) or is_visible_at(from + off):
		sfx.play("blink", from + off)
		_effects.append({"kind": "blink", "pos": from, "to": from + off, "radius": ab.radius, "who": who, "t": 0.0, "dur": 0.95})
		MageFx.blink_hits(self, from, from + off)


## While a Mage channels Blink: a whirlpool opening under the group, and another (only its owner sees it) where
## they'll land. ground: the part that's under everyone.
func _draw_blinks(c: CanvasItem, ground: bool) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES.blink
	for u in units:
		if u.order != Unit.Order.BLINK or (u.player_id != HUMAN and not is_visible_at(u.position)):
			continue
		var k: float = 1.0 - u._blink_t / ab.channel
		var dest: Vector2 = u.position + (u.blink_to - u.position).limit_length(ab.range)
		var clock: float = ab.channel - u._blink_t
		if ground:
			MageFx.gate_ground(c, u.position, ab.radius, k, clock)
			if u.player_id == HUMAN:
				MageFx.gate_ground(c, dest, ab.radius, k * 0.8, -clock, 0.7)
		else:
			MageFx.gate_over(c, u.position, ab.radius, k, clock)
			if u.player_id == HUMAN:
				MageFx.thread(c, u.position, dest, k, clock)


# --- The Forbidden Rite -------------------------------------------------------------

## Starts a Rite with three of these Mages (the three closest together). They walk into a ring
## round the middle of them, and once all three are in place they channel for RITE_TIME seconds.
## Returns false (and says why, for the human) if it can't.
func start_rite(mages: Array) -> bool:
	var pid: int = mages[0].player_id if not mages.is_empty() else HUMAN
	var free := mages.filter(func(u): return is_valid_target(u) and can_rite(u) and u.order != Unit.Order.RITE)
	if free.size() < 3:
		_refuse(players[pid], "The %s needs three casters." % rite_name(pid))
		return false
	# The tightest trio: the Mage with the two nearest others.
	var best := []
	var best_spread := INF
	for a in free:
		var others := free.filter(func(o): return o != a)
		others.sort_custom(func(x, y): return x.position.distance_to(a.position) < y.position.distance_to(a.position))
		var spread: float = others[0].position.distance_to(a.position) + others[1].position.distance_to(a.position)
		if spread < best_spread:
			best_spread = spread
			best = [a, others[0], others[1]]
	var mid := Vector2.ZERO
	for u in best:
		mid += u.position
	var center := terrain.nearest_open(mid / 3.0)
	var r := {"owner": pid, "members": best, "center": center, "t": 0.0}
	rites.append(r)
	var spots := []
	for i in 3:
		spots.append(terrain.nearest_open(center + Vector2.from_angle(-PI / 2.0 + i * TAU / 3.0) * Vector2(1.0, 0.8) * UnitTypes.RITE_RING))
	# Who stands where: whichever way is the least walking. (Sent across each other's way, two of them can meet head-on
	# and never get by.)
	var who := []
	var least := INF
	for way in [[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]]:
		var walk := 0.0
		for i in 3:
			walk += best[i].position.distance_squared_to(spots[way[i]])
		if walk < least:
			least = walk
			who = way
	for i in 3:
		best[i].command_rite(r, spots[who[i]])
	return true


## Whether this unit may join a Rite: its type names the upgrade that teaches it
## (rite_upgrade: the Hellpriest's Infernal Pact; the Human Mage no longer has one), and its owner has it.
func can_rite(u) -> bool:
	var up: String = UnitTypes.get_type(u.type_id).get("rite_upgrade", "")
	return up != "" and players[u.player_id].upgrades.has(up)


## What the player's race calls the Rite.
func rite_name(pid: int) -> String:
	return "Infernal Pact" if players[pid].race == "abyssal" else "Forbidden Rite"


func _run_rites(delta: float) -> void:
	for r in rites.duplicate():
		var broken: bool = r.members.any(func(u): return not is_valid_target(u) or u.order != Unit.Order.RITE or u.rite != r)
		if broken:
			for u in r.members:
				if is_valid_target(u) and u.rite == r:
					u.rite = null
					if u.order == Unit.Order.RITE:
						u.order = Unit.Order.IDLE
			rites.erase(r)
			if r.t > 0.0 and (r.owner == HUMAN or is_visible_at(r.center)):
				RiteFx.gutters(self, r.center)
			if r.t > 0.0 and r.owner == HUMAN:
				announce("The %s was broken." % rite_name(r.owner), Color(0.8, 0.5, 1.0))
			continue
		if r.t <= 0.0 and not r.members.all(func(u): return u.in_rite_place()):
			continue  # still gathering
		if r.t <= 0.0 and (r.owner == HUMAN or is_visible_at(r.center)):
			sfx.play("starfall_charge", r.center, 0.7)
			sfx.play("starfall_charge", r.center, 0.55)
		r.t += delta
		if r.t >= UnitTypes.RITE_TIME:
			_complete_rite(r)


func _complete_rite(r: Dictionary) -> void:
	rites.erase(r)
	var p := players[r.owner]
	var souls: Array = r.members.map(func(u): return u.position)
	for u in r.members:
		u.rite = null
		u.die(-1)
	var b = spawn_unit(p, "baloth", r.center)
	b._facing = (MAP_SIZE * 0.5 - b.position).normalized()
	if r.owner == HUMAN or is_visible_at(r.center):
		sfx.play("rite_summon", r.center)
		_effects.append(RiteFx.arrival(r.center, souls))
		RiteFx.arrives(self, r.center)
		if b._feel != null:
			b._feel.risen = 0.0
	if r.owner == HUMAN:
		announce("A Baloth answers the %s." % rite_name(r.owner), Color(0.85, 0.55, 1.0), 4.0)


## Draws each Rite (rite_fx.gd). ground: the part that's under everyone.
func _draw_rites(c: CanvasItem, ground: bool) -> void:
	for r in rites:
		if (r.owner != HUMAN and not is_visible_at(r.center)) or not _view_rect.grow(160.0).has_point(r.center):
			continue
		if ground:
			RiteFx.circle_ground(c, r, Time.get_ticks_msec() * 0.001)
		else:
			RiteFx.circle_over(c, r)


## A worker's pick lands while mining or building.
func on_unit_working(u, at: Vector2) -> void:
	if u.player_id != HUMAN and not is_visible_at(u.position):
		return
	sfx.play(UnitTypes.get_type(u.type_id).get("attack_sound", "pick"), u.position.lerp(at, 0.5))
	if u._feel != null:
		u._feel.toiled(at)


## A watchtower looses an arrow from its platform at `at`.
func on_building_fired(b, _target, at: Vector2) -> void:
	if b.player_id != HUMAN and not is_visible_at(b.position) and not is_visible_at(at):
		return
	sfx.play("bow", b.position)
	var info: Dictionary = b.info()
	var flight: float = info.shot_time
	_effects.append({"kind": "arrow", "pos": b.position + Vector2(0, -info.muzzle_height * Terrain.CELL / 40.0), "to": at,
			"flight": flight, "color": Color.WHITE, "t": 0.0, "dur": flight + ARROW_TRAIL_FADE})


func on_building_shot_landed(b, at: Vector2) -> void:
	if b.player_id == HUMAN or is_visible_at(at):
		sfx.play("arrow_hit", at)


func on_shot_landed(u, at: Vector2) -> void:
	var t: Dictionary = UnitTypes.get_type(u.type_id)
	var sound: String = t.get("impact_sound", "")
	if sound != "" and (u.player_id == HUMAN or is_visible_at(at)):
		sfx.play(sound, at)
		if u._feel != null:
			u._feel.landed(at)
		if t.get("shot_style", "") == "orb":
			_add_sparks(at, t.get("shot_color", UnitTypes.ABILITIES.starfall.color), 7, 0.45, 40.0)
		elif t.get("shot_style", "") == "fire":
			_add_sparks(at, Color(1.0, 0.5, 0.1), 10, 0.5, 55.0)
			_effects.append({"kind": "fire_burst", "pos": at, "radius": t.splash, "color": Color.WHITE, "t": 0.0, "dur": 0.45})


## The Blood Offering: the caster's own unit nearest `at` (within ab.pick px, not the caster)
## dies, and every one of its comrades within ab.radius flies into a Bloodlust. With no one there
## the spell fizzles and its cooldown comes straight back.
func _offering(u, at: Vector2, ab: Dictionary) -> void:
	var victim = u.cast_on if u.cast_on != null and is_valid_target(u.cast_on) and not u.cast_on.dead \
			and u.cast_on.position.distance_to(at) <= ab.pick + 30.0 else offering_victim(u, at)
	u.cast_on = null
	if victim == null:
		u.ability_cd = 0.0
		if u.player_id == HUMAN:
			announce("There is no one there to offer.", Color(1.0, 0.75, 0.4))
		return
	var pos: Vector2 = victim.position
	victim.die(-1)
	for o in units_near(pos, ab.radius):
		if o.player_id == u.player_id and not o.dead and not o.is_worker:
			o.bloodlust(ab.time, ab.haste, ab.speed)
	if u.player_id == HUMAN or is_visible_at(pos):
		sfx.play("offering", pos)
		_effects.append({"kind": "offering", "pos": pos, "radius": ab.radius, "color": ab.color, "t": 0.0, "dur": 0.7})
		_add_sparks(pos, ab.color, 22, 0.8, 70.0)


## Whom a Blood Offering aimed at `at` would take: the nearest of the caster's own units (not
## buildings, workers or the caster), within the ability's pick distance.
func offering_victim(u, at: Vector2):
	var best = null
	var best_d: float = UnitTypes.ABILITIES.offering.pick
	for o in units_near(at, best_d + 20.0):
		if o == u or o.player_id != u.player_id or o.dead or o.is_worker:
			continue
		var d: float = o.position.distance_to(at) - o.radius
		if d < best_d:
			best_d = d
			best = o
	return best


## Something festering with a Broodmother's ichor has died: Spiderlings burst out of it for the
## Broodmother's side (not out of a minion, so they can't chain).
func _burst_spiderlings(u) -> void:
	if UnitTypes.get_type(u.type_id).get("minion", false) or u.infest_by < 0 or u.infest_by >= players.size():
		return
	var mt: Dictionary = UnitTypes.TYPES.broodmother
	var p := players[u.infest_by]
	if not p.alive:
		return
	for i in int(mt.infest_count):
		var at: Vector2 = terrain.nearest_open(u.position + Vector2.from_angle(randf() * TAU) * 8.0)
		var s = spawn_unit(p, mt.infest_spawn, at, true)
		s.command_attack_move(u.position)  # into whoever is near
	if u.infest_by == HUMAN or is_visible_at(u.position):
		_add_sparks(u.position, Color(0.45, 1.0, 0.1), 14, 0.6, 40.0)
		sfx.play("brood_hit", u.position)


## The nearest enemy unit (not a building) within r of u, or null.
func nearest_enemy_unit(u, r: float):
	var best = null
	var best_d := r
	for o in units_near(u.position, r):
		if o.player_id == u.player_id or o.dead:
			continue
		var d: float = u.position.distance_to(o.position)
		if d < best_d:
			best_d = d
			best = o
	return best


## A Wildfire flares up for its last charge.
func on_rush_started(u) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		sfx.play("wildfire_flare", u.position)
		sfx.play("irons_burst", u.position)
		if u._feel != null:
			u._feel.unchained()


## Its charge ran out of time before it reached anyone: it gutters out in a puff of smoke.
func on_rush_fizzled(u) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		_add_sparks(u.position, Color(0.35, 0.3, 0.28), 10, 0.7, 25.0)


## A charging Wildfire reaches its foe: a blast of fire hits every enemy unit round it.
func wildfire_burst(u) -> void:
	var t := UnitTypes.get_type(u.type_id)
	var r: float = t.blast_radius
	for o in units_near(u.position, r + 20.0):
		if o.player_id != u.player_id and not o.dead and o.position.distance_to(u.position) <= r + o.radius:
			o.take_damage(u._fire.blast() if u._fire != null else t.blast, u.player_id)
	if u.player_id == HUMAN or is_visible_at(u.position):
		sfx.play("wildfire_burst", u.position)
		_effects.append({"kind": "fire_burst", "pos": u.position, "radius": r, "color": Color.WHITE, "t": 0.0, "dur": 0.5})
		_add_sparks(u.position, Color(1.0, 0.55, 0.1), 24, 0.7, r * 1.3)


## A timed unit's time is up: it crumbles to dust (no corpse, no death cry).
func on_unit_expired(u) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		_add_sparks(u.position, Color(0.5, 0.2, 0.7), 6, 0.6, u.radius * 2.0)


## Impale: a Centaur's thrust drives on through `struck` and hits up to impale_max more ground
## foes standing in line behind it (within impale px), for the same damage.
func impale(u, struck) -> int:
	if not is_instance_valid(struck) or struck.is_building:
		return 0
	var info: Dictionary = UnitTypes.get_type(u.type_id)
	var dir: Vector2 = (struck.position - u.position).normalized() if struck.position.distance_to(u.position) > 1.0 else u._facing
	var from: Vector2 = struck.position
	var to: Vector2 = from + dir * (struck.radius + info.impale)
	var hit := []
	for o in units_near(from, info.impale + 40.0):
		if o == struck or o.player_id == u.player_id or o.dead or o.flying or o.is_building:
			continue
		var along: float = (o.position - from).dot(dir)
		if along <= 0.0:
			continue  # beside or in front of the target: the spear doesn't reach back
		var seg := Geometry2D.get_closest_point_to_segment(o.position, from, to)
		if seg.distance_to(o.position) <= o.radius + 6.0:
			hit.append(o)
	hit.sort_custom(func(a, b): return (a.position - from).dot(dir) < (b.position - from).dot(dir))
	var kills := 0
	var seen: bool = u.player_id == HUMAN or is_visible_at(from)
	for o in hit.slice(0, info.impale_max):
		o.take_damage(u.attack_damage(o), u.player_id)
		if seen:
			_add_sparks(o.position, Color(0.85, 0.9, 1.0), 5, 0.3, 20.0)
		if o.dead:
			kills += 1
	if seen:
		_effects.append({"kind": "impale", "pos": u.position + dir * u.radius, "to": to, "color": Color(0.85, 0.65, 0.3), "t": 0.0, "dur": 0.3})
		if not hit.is_empty():
			sfx.play("impale", hit[0].position)
	return kills


## A Treefolk's blow sweeps an arc in front of it: every other ground foe within its sweep of its
## edge and sweep_angle either side of the way to its target (round to its flanks) takes the full
## damage too. Returns the kills.
func sweep(u, struck) -> int:
	var info: Dictionary = UnitTypes.get_type(u.type_id)
	var dir: Vector2 = (struck.position - u.position).normalized() if is_instance_valid(struck) and struck.position.distance_to(u.position) > 1.0 else u._facing
	var reach: float = info.sweep
	var kills := 0
	for o in units_near(u.position, u.radius + reach + 24.0):
		if o == struck or o.player_id == u.player_id or o.dead or o.flying:
			continue
		var d: Vector2 = o.position - u.position
		if d.length() - o.radius - u.radius > reach:
			continue
		if d.length() > u.radius + o.radius + 2.0 and absf(dir.angle_to(d)) > info.sweep_angle:
			continue  # behind it (anyone pressed right up against it is caught regardless)
		o.hitstop(d.normalized() * 13.0)
		o.take_damage(u.attack_damage(o), u.player_id)
		if o.dead:
			kills += 1
	if is_instance_valid(struck) and not struck.is_building:
		struck.hitstop(dir * 13.0)
	if u.player_id == HUMAN or is_visible_at(u.position):
		var burst: Dictionary = TreefolkFx.quake(u.position + Vector2(0.0, u.radius * 0.9), dir, info.sweep_angle, u.radius * 0.8, u.radius + reach)
		burst.slam = Vector2(dir.x, dir.y * 0.8) * u.radius * 0.95  # where its foot comes down
		burst.t = -0.05  # the ground answers a beat after the foot, out of the hitstop
		_effects.append(burst)
		_effects.append(TreefolkFx.leaves(u.position + dir * 6.0, 7, 26.0, 62.0, u.color))
		_shake_at(u.position, 0.6)
		if is_instance_valid(struck) and struck.is_building:  # it tears a wall down: timber and stone fly
			var at: Vector2 = u.position + dir * (u.radius + 10.0)
			struck.jolt(dir * 5.0)
			sfx.play("treant_crush", at)
			_add_debris(at, Color(0.5, 0.47, 0.42), 13.0)
			_add_debris(at, Color(0.4, 0.28, 0.16), 11.0)
			_shake_at(at, 0.65)
	return kills


## A Treefolk lifts a foot to stamp: the weight of it going over, just before it lands.
func on_windup(u) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		sfx.play("treant_windup", u.position)


## A Treefolk's foot comes down (side: 1 its left, -1 its right).
func on_footfall(u, side: float) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		var foot: Vector2 = u.position + Vector2(0.0, u.radius * 1.4) + u._facing.orthogonal() * side * 6.0
		_effects.append(TreefolkFx.footfall(foot))
		sfx.play("treant_step", u.position)


## A felled Treefolk crashes down: its crown bursts where it hits the ground.
func _tree_lands(e: Dictionary) -> void:
	var crown: Vector2 = e.pos + Vector2(e.side * 66.0, e.r * 1.3)
	_effects.append(TreefolkFx.leaves(crown, 22, 34.0, 26.0, e.color))
	_add_debris(crown, TreefolkFx.BARK_LIGHT, 11.0)
	for k in 4:
		_effects.append(TreefolkFx.footfall(e.pos + Vector2(e.side * (10.0 + 16.0 * k), e.r * 1.5)))
	_shake_at(e.pos, 0.7)


## Battle Screech: every foe (ground or air) in the cone from the Gryphon toward `at` is stunned
## and hurt, and a wave of sound rolls out across it.
func _screech(u, at: Vector2, ab: Dictionary) -> void:
	var dir: Vector2 = (at - u.position).normalized() if at.distance_to(u.position) > 1.0 else u._facing
	for o in units_near(u.position, ab.length + 20.0):
		if o.player_id == u.player_id or o.dead:
			continue
		var d: Vector2 = o.position - u.position
		if d.length() <= ab.length + o.radius and absf(dir.angle_to(d)) <= ab.angle:
			o.stun(ab.stun)
			o.take_damage(ab.damage, u.player_id)
	if u.player_id == HUMAN or is_visible_at(u.position):
		sfx.play("screech", u.position)
		_effects.append({"kind": "screech", "pos": u.position, "dir": dir, "length": ab.length, "angle": ab.angle,
				"color": ab.color, "t": 0.0, "dur": 0.6})


## A caster begins its cast at `at` (the windup: a hum as power gathers).
func on_cast_started(u, at: Vector2) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position) or is_visible_at(at):
		if u.ability == "offering":
			sfx.play("offering_charge", u.position)
		elif u.ability == "lead":
			sfx.play("lead_call", u.position)
		elif u.ability in ParagonFeats.IDS:
			if ParagonFeats.CALLS.has(u.ability):
				sfx.play(ParagonFeats.CALLS[u.ability], u.position)
		elif not u.ability in ["screech", "moonleap", "descend"]:
			sfx.play("starfall_charge" if u.ability == "starfall" else "seed", u.position)


## The spell leaves the caster: for Starfall, a circle of night sky at `at` (mage_fx.gd) that the stars strike
## once its delay runs out (_starfall_lands).
func cast_ability(u, id: String, at: Vector2) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES[id]
	if id == "moonleap":
		u._hart.leap(at)
		return
	if id == "lead":
		u._crown.lead(at)
		return
	if id == "descend":
		u._seraph.descend(at)
		return
	if id in ParagonFeats.IDS:
		ParagonFeats.cast(self, u, id, at)
		return
	if id == "screech":
		_screech(u, at, ab)
		return
	if id == "offering":
		_offering(u, at, ab)
		return
	if id == "entangle":
		# A ring of glowing seeds lands where it's aimed; delay seconds later the roots burst up.
		_effects.append({"kind": "entangle", "pos": at, "owner": u.player_id, "caster": u,
				"radius": ab.radius, "damage": ab.damage, "hold": ab.root_time, "delay": ab.delay,
				"sprung": false, "color": ab.color, "t": 0.0, "dur": ab.delay + ab.root_time})
		return
	var stars := []  # [offset, fall delay, wave]
	for wave in ab.waves:
		for i in 5:
			var d: float = sqrt(randf()) * ab.radius * 0.85
			stars.append([Vector2.from_angle(randf() * TAU) * Vector2(d, d * 0.8), randf_range(0.0, 0.2), wave])
	_effects.append({"kind": "starfall", "pos": at, "from": u.position, "owner": u.player_id, "caster": u,
			"radius": ab.radius, "damage": ab.damage / ab.waves, "delay": ab.delay,
			"waves": ab.waves, "wave_gap": ab.wave_gap, "hits": 0, "stars": stars, "color": ab.color,
			"t": 0.0, "dur": ab.delay + (ab.waves - 1) * ab.wave_gap + STARFALL_AFTER})


## A wave of stars strikes: every enemy unit in the circle takes the wave's damage (buildings
## are spared).
func _starfall_lands(e: Dictionary) -> void:
	var caster = e.caster if is_valid_target(e.caster) else null
	for o in units_near(e.pos, e.radius + 20.0):
		if o.player_id == e.owner or o.dead or o.position.distance_to(e.pos) > e.radius + o.radius * 0.5:
			continue
		o.take_damage(e.damage, e.owner)
		if o.dead and caster != null:
			caster.kills += 1
	if e.owner == HUMAN or is_visible_at(e.pos):
		sfx.play("starfall", e.pos, 1.0 + 0.06 * e.hits)  # each wave a touch higher
		MageFx.starfall_hits(self, e)


## Bright motes bursting out from `pos` and fading (orb impacts, Starfall).
func _add_sparks(pos: Vector2, color: Color, count: int, dur: float, reach: float) -> void:
	var parts := []
	for i in count:
		parts.append([Vector2.from_angle(randf() * TAU) * randf_range(0.3, 1.0) * reach, randf_range(0.8, 2.0)])
	_effects.append({"kind": "sparks", "pos": pos, "color": color, "t": 0.0, "dur": dur, "parts": parts})


func on_unit_healing(u) -> void:
	if u.player_id == HUMAN or is_visible_at(u.position):
		sfx.play("heal", u.position)


## Burst of fragments flying out from a dead unit.
func _add_debris(pos: Vector2, color: Color, size: float) -> void:
	var parts := []
	for i in 9:
		var dir := Vector2.RIGHT.rotated(randf() * TAU)
		parts.append([dir * randf_range(50.0, 140.0), randf_range(1.5, 3.5) * size / 10.0, randf() * TAU])
	_effects.append({"kind": "debris", "pos": pos, "color": color, "t": 0.0, "dur": 0.6, "parts": parts})


# --- Console --------------------------------------------------------------------

## Every console command, one line each, shown by "cheats" (and "help").
const CONSOLE_COMMANDS := [
	"money  -  +1000 minerals",
	"supply  -  +50 supply",
	"fast  -  toggle 4x game speed",
	"speed X  -  game speed X (1 = normal, 0.5 = half, up to 16); speed alone shows it",
	"power overwhelming  -  your units can't be hurt (again to turn off)",
	"sw 1 / sw 2  -  a Swordsman at the cursor for you / the enemy",
	"mage 1 / mage 2  -  a Mage at the cursor for you / the enemy",
	"unit ID 1 / unit ID 2  -  any unit at the cursor for you / the enemy (unit wolf 2, unit treant 1...)",
	"race 1 faedrel / race 2 human  -  start that player over as another race (human, faedrel)",
	"cheats  -  this list (also help or ?)",
]
const CONSOLE_LOG_LINES := 10


func open_console() -> void:
	console_input.visible = true
	console_input.clear()
	console_input.grab_focus()
	_console_log_time = INF  # keep the log up while typing


func close_console() -> void:
	console_input.visible = false
	console_input.release_focus()
	_console_log_time = 4.0


func console_print(line: String) -> void:
	_console_lines.append(line)
	if _console_lines.size() > CONSOLE_LOG_LINES:
		_console_lines.pop_front()
	console_log.text = "\n".join(_console_lines)


func _on_console_submitted(text: String) -> void:
	var cmd := text.strip_edges().to_lower()
	close_console()
	if cmd.is_empty():
		return
	console_print("> " + cmd)
	if cmd == "speed" or cmd.begins_with("speed "):
		_console_speed(cmd.substr(5).strip_edges())
		return
	if cmd == "sw" or cmd.begins_with("sw "):
		_console_swordsman(cmd.substr(2).strip_edges())
		return
	if cmd == "mage" or cmd.begins_with("mage "):
		_console_swordsman(cmd.substr(4).strip_edges(), "mage", "mage")
		return
	if cmd.begins_with("unit "):
		var parts := cmd.substr(5).strip_edges().split(" ", false)
		if parts.is_empty() or not UnitTypes.TYPES.has(parts[0]):
			console_print("Usage: unit ID 1 or unit ID 2. Units: %s." % ", ".join(UnitTypes.TYPES.keys()))
			return
		_console_swordsman(parts[1] if parts.size() > 1 else "", parts[0], "unit " + parts[0])
		return
	if cmd == "race" or cmd.begins_with("race "):
		var parts := cmd.substr(4).strip_edges().split(" ", false)
		var who := parts[0].to_int() if parts.size() == 2 and parts[0].is_valid_int() else 0
		if who < 1 or who > players.size() or not UnitTypes.RACES.has(parts[1] if parts.size() == 2 else ""):
			console_print("Usage: race 1 faedrel (you) or race 2 human (the enemy). Races: %s." % ", ".join(UnitTypes.RACES.keys()))
			return
		set_race(who - 1, parts[1])
		console_print("%s start over as the %s." % ["You" if who - 1 == HUMAN else players[who - 1].name, UnitTypes.RACES[parts[1]].name])
		return
	match cmd:
		"money":
			players[HUMAN].minerals += 1000
			players[HUMAN].essence += 500 if not pools.is_empty() else 0
			console_print("+1000 minerals%s." % ("" if pools.is_empty() else ", +500 Essence"))
		"supply":
			players[HUMAN].supply_cap = mini(players[HUMAN].supply_cap + 50, UnitTypes.SUPPLY_MAX)
			console_print("+50 supply (until the next building finishes or dies).")
		"fast":
			set_game_speed(1.0 if Engine.time_scale > 1.0 else 4.0)
			console_print("Game speed x%s." % _speed_text(Engine.time_scale))
		"power overwhelming":
			invincible = not invincible
			console_print("Your units are indestructible." if invincible else "Your units can be hurt again.")
		"cheats", "help", "?":
			console_print("All commands:")
			for line in CONSOLE_COMMANDS:
				console_print("   " + line)
			_console_log_time = 12.0  # a longer list: give it time to be read
		_:
			console_print("Unknown command '%s'. Type cheats for a list." % cmd)


func _console_swordsman(arg: String, type_id := "swordsman", cmd := "sw") -> void:
	var who := 1 if arg.is_empty() else (arg.to_int() if arg.is_valid_int() else 0)
	if who < 1 or who > players.size():
		console_print("Usage: %s 1 (for you) or %s 2 (for the enemy)." % [cmd, cmd])
		return
	var p: Player = players[who - 1]
	spawn_unit(p, type_id, terrain.nearest_open(get_global_mouse_position()))
	var unit_name: String = UnitTypes.get_type(type_id).name
	console_print(("A %s joins you." % unit_name) if who - 1 == HUMAN else "A %s joins %s." % [unit_name, p.name])


const SPEED_MIN := 0.1
## Game logic steps a second. Like most RTS games, the simulation runs at a modest fixed rate
## (a big battle is a lot of work per step) and the engine's physics interpolation glides units
## smoothly between steps on screen, at whatever frame rate the machine draws.
const PHYSICS_HZ := 20
const SPEED_MAX := 16.0  # 16x already means ~960 simulation steps a second


func _console_speed(arg: String) -> void:
	if arg.is_empty():
		console_print("Game speed x%s. Usage: speed X (1 = normal)." % _speed_text(Engine.time_scale))
		return
	if not arg.is_valid_float() or arg.to_float() <= 0.0:
		console_print("Speed must be a number above 0, like speed 2 or speed 0.5.")
		return
	var x := clampf(arg.to_float(), SPEED_MIN, SPEED_MAX)
	set_game_speed(x)
	var note := "" if is_equal_approx(x, arg.to_float()) else " (limit is %s to %s)" % [_speed_text(SPEED_MIN), _speed_text(SPEED_MAX)]
	console_print("Game speed x%s%s." % [_speed_text(x), note])


## Sets how fast game time runs. The physics tick rate scales with it, so every simulation step
## still covers 1/PHYSICS_HZ s of game time: units behave exactly as at normal speed, only more steps run
## per frame (if the computer can't keep up, the game runs a little slower than asked).
func set_game_speed(x: float) -> void:
	Engine.time_scale = x
	Engine.physics_ticks_per_second = int(ceil(PHYSICS_HZ * maxf(x, 1.0)))
	Engine.max_physics_steps_per_frame = int(ceil(8 * maxf(x, 1.0)))


func _speed_text(x: float) -> String:
	return str(snappedf(x, 0.01)).trim_suffix(".0")


func _update_console(delta: float) -> void:
	if _console_log_time != INF:
		_console_log_time = maxf(_console_log_time - delta / maxf(Engine.time_scale, 0.001), 0.0)
	console_log.modulate.a = clampf(_console_log_time, 0.0, 1.0)


# --- Commands (hotkeys and the command card both come through here) -----------------

func _btn(id: String, key: String, name: String, mode := "", enabled := true, cost := 0) -> Dictionary:
	return {"id": id, "key": key, "name": name, "mode": mode, "enabled": enabled, "cost": cost}


## A build or train button: greyed out while unaffordable or while its required building is
## missing (it says which; pressing it anyway explains).
func _tech_btn(id: String, info: Dictionary, name: String, mode: String) -> Dictionary:
	var need := missing_tech(HUMAN, info)
	var b := _btn(id, info.key, name, mode, need == "" and short_of(players[HUMAN], info) == "", info.cost)
	b.essence = info.get("essence", 0)
	# Tooltip details (command_card.gd draws them in the hover box).
	b.title = name
	b.desc = info.get("desc", "")
	b.time = info.get("time", 0.0)
	b.supply = info.get("supply", 0)
	if info.has("becomes"):
		b.supply = UnitTypes.get_type(info.becomes).supply
		b.stats = _unit_stats_text(UnitTypes.get_type(info.becomes))
	elif id.begins_with("train_"):
		b.stats = _unit_stats_text(info)
	elif info.has("size"):
		b.stats = "Health %d   Armor %d   Size %d x %d" % [info.hp, info.get("armor", 0), info.size, info.size]
	if need != "":
		b.name += "   (requires %s)" % need
		b.need = need
	return b


## One line of a unit type's numbers, for its tooltip.
func _unit_stats_text(t: Dictionary) -> String:
	var parts := ["Health %d" % t.hp, "Armor %d" % t.get("armor", 0)]
	if t.get("heal", 0.0) > 0.0:
		parts.append("Heals %d/s" % t.heal)
	elif t.get("damage", 0) > 0:
		parts.append("Damage %d" % t.damage)
		parts.append("Range %s" % ("melee" if t.range < 60 else str(int(t.range))))
	parts.append("Speed %d" % t.speed)
	var s := "   ".join(parts)
	var extra := []
	if t.get("unarmored_bonus", 0.0) > 0.0:
		extra.append("+%d%% vs unarmored" % roundi(t.unarmored_bonus * 100.0))
	if t.get("building_bonus", 0.0) > 0.0:
		extra.append("+%d%% vs structures" % roundi(t.building_bonus * 100.0))
	if t.get("once", false):
		extra.append("one to an Elder Ancient")
	if t.has("smash"):
		extra.append("rends all foes within %d" % int(t.smash))
	if t.get("armored_bonus", 0.0) > 0.0:
		extra.append("+%d%% vs armored" % roundi(t.armored_bonus * 100.0))
	if t.has("guard"):
		extra.append("takes %d%% of the damage meant for anyone beside him" % roundi(t.guard * 100.0))
	if t.has("sweep"):
		extra.append("hits everyone along a line %d wide" % t.sweep)
	if t.has("stoke"):
		extra.append("+%d%% attack speed with every throw, up to five" % roundi(t.stoke * 100.0))
	if t.has("air_bonus"):
		extra.append("+%d%% vs flyers" % roundi(t.air_bonus * 100.0))
	if t.has("overrun"):
		extra.append("a charge rolls on over its target: %d to every foe it crosses" % t.overrun)
	if t.has("charge_bonus"):
		extra.append("+%d%% on the first blow of a charge" % roundi(t.charge_bonus * 100.0))
	if t.has("impale"):
		extra.append("each thrust runs on through %d foes behind its target" % t.impale_max)
	if t.has("sweep"):
		extra.append("each blow sweeps every foe in front and to its sides")
	if t.get("scout", false):
		extra.append("can't attack")
	if t.has("breath_time"):
		extra.append("its breath burns all foes in its way")
	if t.has("burn_dps"):
		extra.append("burns %d/s for %d s" % [t.burn_dps, t.burn_time])
	if not extra.is_empty():
		s += "\n" + ",  ".join(extra)
	return s


## An Armory research button: its effect in the hover text; greyed out once researched, while
## being researched, or while unaffordable.
func _research_btn(id: String) -> Dictionary:
	var up: Dictionary = UnitTypes.UPGRADES[id]
	var me := players[HUMAN]
	var b: Dictionary
	var need := ""
	if me.upgrades.has(id):
		b = _btn("research_" + id, up.key, "%s (researched)" % up.name, "", false)
	elif is_researching(HUMAN, id):
		b = _btn("research_" + id, up.key, "%s (researching)" % up.name, "", false)
	else:
		need = missing_tech(HUMAN, up)
		b = _btn("research_" + id, up.key, "Research %s" % up.name, "", need == "" and short_of(me, up) == "", up.cost)
	b.title = b.name
	if need != "":
		b.name += "   (requires %s)" % need
		b.need = need
	b.desc = up.effect
	b.essence = up.get("essence", 0)
	b.tooltip_cost = up.cost  # shown even once researched
	b.time = up.time
	return b


const GRID_KEYS := ["Q", "W", "E", "R", "A", "S", "D", "F"]

## The command card's 12 slots (null = empty) for the current selection.
## Row 1: unit commands, row 2: worker / building actions, row 3: always there.
func card_buttons() -> Array:
	var b := []
	b.resize(12)
	var me := players[HUMAN]
	var by_name := false  # what's on the card has keys out of its name, not its slot's
	var has_worker := selection.any(func(u): return is_instance_valid(u) and u.is_worker)
	if not selection.is_empty():
		if card_page in ["build", "advanced"] and has_worker:
			by_name = true
			var menu: Array = race_info(HUMAN).basic if card_page == "build" else race_info(HUMAN).advanced
			var verb: String = {"faedrel": "Plant ", "abyssal": "Summon "}.get(me.race, "Build ")
			for i in menu.size():
				var id: String = menu[i]
				var info := UnitTypes.get_building(id)
				b[i] = _tech_btn("build_" + id, info, verb + info.name, "place:" + id)
			b[7] = _btn("back", "F", "Back")
		else:
			b[0] = _btn("move", "Q", "Move", "move")
			b[1] = _btn("stop", "W", "Stop")
			b[2] = _btn("protect", "E", "Protect", "protect")
			b[4] = _btn("attack", "A", "Attack-move", "attack")
			var casters := selection.filter(func(u): return is_instance_valid(u) and u.ability == "starfall")
			if not casters.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.starfall
				var ready := casters.filter(func(u): return u.ability_ready())
				var sf := _btn("starfall", ab.key, "Starfall: %d waves of stars rain on every foe in the circle (%d damage each, %d s cooldown)" % [ab.waves, ab.damage / ab.waves, ab.cooldown], "starfall", not ready.is_empty())
				if ready.is_empty():
					sf.cool = casters.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[7] = sf
			var priests := selection.filter(func(u): return is_instance_valid(u) and u.ability == "offering")
			if not priests.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.offering
				var ready := priests.filter(func(u): return u.ability_ready())
				var bo := _btn("offering", ab.key, "Blood Offering: sacrifice one of your units; your units round it fly into a Bloodlust for %d s (+%d%% attack speed, +%d%% speed). %d s cooldown" % [ab.time, ab.haste * 100, ab.speed * 100, ab.cooldown], "offering", not ready.is_empty())
				if ready.is_empty():
					bo.cool = priests.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[7] = bo
			var flames := selection.filter(func(u): return is_instance_valid(u) and u.ability == "immolate" and u.rush_left <= 0.0)
			if not flames.is_empty():
				var t: Dictionary = UnitTypes.TYPES.wildfire
				b[6] = _btn("immolate", UnitTypes.ABILITIES.immolate.key, "Unchain: its irons burst (%d damage to foes close by) and it runs loose for %d s with %d health, straight at the nearest foe, to go up with it: %d damage round it, and %d more for each step it's stoked. Killed first, it gutters out. It breaks loose by itself rather than die" % [t.shrapnel, t.rush_time, t.rush_hp, t.blast, t.blast_stoke], "")
			var beasts := selection.filter(func(u): return is_instance_valid(u) and u.ability == "firewake")
			if not beasts.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.firewake
				var ready := beasts.filter(func(u): return u.ability_ready())
				var fw := _btn("firewake", ab.key, "Firewake: for %d s the Salamander moves %d%% faster and leaves the ground burning behind it (%d s, %d damage a second). Winged, the fire falls wider. %d s cooldown" % [ab.time, ab.speed * 100, ab.burn, UnitTypes.TYPES.salamander.hellfire_dps, ab.cooldown], "", not ready.is_empty())
				if ready.is_empty():
					fw.cool = beasts.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[7] = fw
			var bears := selection.filter(func(u): return is_instance_valid(u) and u.ability == "stand_fast")
			if not bears.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.stand_fast
				var ready := bears.filter(func(u): return u.ability_ready())
				var sf := _btn("stand_fast", ab.key, "Stand Fast: the Bear rears up and roars, and for %d s takes %d%% of whatever hurts anyone near him (it's %d%% the rest of the time, and only right beside him). %d s cooldown" % [ab.time, roundi(ab.guard * 100.0), roundi(UnitTypes.TYPES.bear.guard * 100.0), ab.cooldown], "", not ready.is_empty())
				if ready.is_empty():
					sf.cool = bears.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[7] = sf
			var dryads := selection.filter(func(u): return is_instance_valid(u) and u.ability == "entangle")
			if not dryads.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.entangle
				var ready := dryads.filter(func(u): return u.ability_ready())
				var en := _btn("entangle", ab.key, "Entangle: roots burst up and hold every enemy ground unit in the circle for %s s (%d damage, %d s cooldown)" % [_speed_text(ab.root_time), ab.damage, ab.cooldown], "entangle", not ready.is_empty())
				if ready.is_empty():
					en.cool = dryads.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[6] = en
			var seraphs := selection.filter(func(u): return is_instance_valid(u) and u._seraph != null)
			if not seraphs.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.descend
				var can := seraphs.filter(func(u): return u.ability_ready() and not u._seraph.busy())
				var de := _btn("descend", ab.key, "Descend: from up to %d px away it comes down on the spot you click. Foes on the ground there take %d damage and are stunned for %s s. It loses its wings, for good: from then on it fights on foot, throwing silver fire from its sword" % [ab.range, ab.damage, _speed_text(ab.stun)], "descend", not can.is_empty())
				if can.is_empty():
					de.cool = seraphs.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[6] = de
			var harts := selection.filter(func(u): return is_instance_valid(u) and u._hart != null)
			if not harts.is_empty():
				var lp: Dictionary = UnitTypes.ABILITIES.moonleap
				var can := harts.filter(func(u): return u.ability_ready())
				var ml := _btn("moonleap", lp.key, ("Moonleap: the Hart bounds over anything to the spot you click; your own near where he lands take half damage for %d s, and foes are thrown back (%d s cooldown)" % [lp.veil, lp.cooldown]) if lp.has("veil") else "Moonleap: the Hart bounds over anything to the spot you click; foes he lands among take %d damage and are rooted for %s s (%d s cooldown)" % [lp.damage, _speed_text(lp.hold), lp.cooldown], "moonleap", not can.is_empty())
				if can.is_empty():
					ml.cool = harts.map(func(u): return u.ability_cd).min() / lp.cooldown
				b[6] = ml
				var ab: Dictionary = UnitTypes.ABILITIES.wildwood
				var ready := harts.filter(func(u): return u._hart.wild_ready())
				var ww := _btn("wildwood", ab.key, "Wildwood: a thicket springs up for %d s across the way he's facing. No foe on foot can cross it; your own side runs straight through (%d s cooldown)" % [ab.time, ab.cooldown], "wildwood", not ready.is_empty())
				if ready.is_empty():
					ww.cool = harts.map(func(u): return u._hart.wild_cd).min() / ab.cooldown
				b[7] = ww
			var paragons := selection.filter(func(u): return is_instance_valid(u) and u.ability == "lead")
			if not paragons.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.lead
				var ready := paragons.filter(func(u): return u.ability_ready())
				var lc := _btn("lead", ab.key, "Lead the Charge: he and every soldier of yours near him go for the spot you click, fighting what they meet; for %d s they move %d%% faster and strike %d%% faster (%d s cooldown)" % [ab.time, roundi(ab.speed * 100.0), roundi(ab.haste * 100.0), ab.cooldown], "lead", not ready.is_empty())
				if ready.is_empty():
					lc.cool = paragons.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[7] = lc
			for id in ParagonFeats.IDS:
				var able := selection.filter(func(u): return is_instance_valid(u) and u.ability == id)
				if not able.is_empty():
					var ab: Dictionary = UnitTypes.ABILITIES[id]
					var ready := able.filter(func(u): return u.ability_ready())
					b[7] = _btn(id, ab.key, ParagonFeats.text(id), "" if id == "hold_vigil" else id, not ready.is_empty())
					if ready.is_empty():
						b[7].cool = able.map(func(u): return u.ability_cd).min() / ab.cooldown
			if not has_worker and selection.any(func(u): return is_instance_valid(u) and u._tdef.has("paragon")) and _ready_vigil() != null:
				b[3] = _btn("crown", "R", "Take the crown: the nearest Swordsman, Archer, Mage or Cleric you have selected goes to the Argent Vigil, and comes out a Paragon", "")
			var gryphons := selection.filter(func(u): return is_instance_valid(u) and u.ability == "screech")
			if not gryphons.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.screech
				var ready := gryphons.filter(func(u): return u.ability_ready())
				var sc := _btn("screech", ab.key, "Battle Screech: stuns every foe in a cone in front of the Gryphon for %s s (%d damage, %d s cooldown)" % [_speed_text(ab.stun), ab.damage, ab.cooldown], "screech", not ready.is_empty())
				if ready.is_empty():
					sc.cool = gryphons.map(func(u): return u.ability_cd).min() / ab.cooldown
				b[5] = sc
			var trees := selection.filter(func(u): return is_instance_valid(u) and u.ability == "root")
			if not trees.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.root
				var all_rooted := trees.all(func(u): return u.rooted)
				b[7] = _btn("root", ab.key, ("Uproot: pull the roots up and walk again" if all_rooted else \
						"Root: sink the roots in. Can't move; +%d armor and regrows %d health a second" % [ab.armor, ab.regen]), "")
			var engines := selection.filter(func(u): return is_instance_valid(u) and u.ability == "anchor")
			if not engines.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.anchor
				var all_anchored := engines.all(func(u): return u.rooted)
				b[7] = _btn("anchor", ab.key, ("Pull up the stakes (%s s) to move again" % _speed_text(ab.pack) if all_anchored else \
						"Anchor: dig its claws in (%s s). It can only shoot anchored, and can't move; +%d armor" % [_speed_text(ab.deploy), ab.armor]), "")
			var saints := selection.filter(func(u): return is_instance_valid(u) and u.ability == "aegis")
			if not saints.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.aegis
				b[7] = _btn("aegis", ab.key, "Get up: the dome goes out, and it can walk again" if saints.all(func(u): return u.rooted) else \
						"Aegis: it kneels, and a dome goes up that no arrow, bolt or cannonball comes in through. It stops %d damage before it breaks, and is back %d s after. It can't move meanwhile" % [ab.strength, ab.broken], "")
			var blinkers := selection.filter(func(u): return is_instance_valid(u) and u._tdef.get("blinks", false))
			if me.upgrades.has("blink") and not blinkers.is_empty():
				var ab: Dictionary = UnitTypes.ABILITIES.blink
				var ready := blinkers.filter(func(u): return u.blink_ready())
				var bb := _btn("blink", ab.key, "Dimensional Blink: the Mage channels for %d s, then it and every friendly unit near it jump up to %d px to the spot you click (%d s cooldown)" % [ab.channel, ab.range, ab.cooldown], "blink", not ready.is_empty())
				if ready.is_empty():
					bb.cool = blinkers.map(func(u): return u.blink_cd).min() / ab.cooldown
				b[5] = bb
			var ritual := selection.filter(func(u): return is_instance_valid(u) and can_rite(u))
			if not ritual.is_empty():
				var kind: String = UnitTypes.get_type(ritual[0].type_id).name
				var mages := ritual.filter(func(u): return u.order != Unit.Order.RITE)
				var rb := _btn("rite", "R", "%s: three %ss channel for %d s and give their lives to summon a Baloth" % [rite_name(HUMAN), kind, UnitTypes.RITE_TIME], "", mages.size() >= 3)
				if mages.size() < 3:
					rb.need = "needs 3 %ss selected" % kind
				b[6] = rb
			if has_worker:
				b[3] = _btn("return", "R", "Return cargo", "", selection.any(func(u): return is_instance_valid(u) and u.carrying > 0))
				b[5] = _btn("gather", "S", "Gather", "gather")
				var verb: String = {"faedrel": "Plant", "abyssal": "Summon"}.get(me.race, "Build")
				b[6] = _btn("build", "D", verb + " basic structure")
				b[7] = _btn("advanced", "F", verb + " advanced structure")
	elif is_valid_target(selected_building) and selected_building.player_id == HUMAN:
		var sb = card_building()
		by_name = true
		if not sb.constructing:
			var trains: Array = sb.info().trains
			var res: Array = sb.info().get("researches", [])
			# What it trains takes the top row and researches the middle row, slot 7 staying free
			# for Cancel; four researches follow straight after the units.
			for i in trains.size():
				var t := UnitTypes.get_type(trains[i])
				b[i] = _tech_btn("train_" + trains[i], t, ("Call the " if t.get("once", false) else "Train ") + t.name, "")
				if t.get("once", false) and (sb.hart_called or sb.queue.has(trains[i])):
					b[i].enabled = false
					b[i].name += "   (%s)" % ("already called" if sb.hart_called else "on his way")
			var rfirst := trains.size() if res.size() > 3 else 4
			for i in res.size():
				b[rfirst + i] = _research_btn(res[i])
			if not sb.queue.is_empty():
				b[7] = _btn("cancel", "X", "Cancel last in queue")
	# Units' orders have SC2-style grid hotkeys: every button takes the key of its slot, under the left hand (Q W E R
	# over A S D F). What's built, trained or researched has its own key instead (unit_types.gd), out of its name.
	for i in GRID_KEYS.size():
		if b[i] != null and not by_name:
			b[i].key = GRID_KEYS[i]
	b[8] = _btn("army", "F2", "Select army")
	var b_taken := b.slice(0, 8).any(func(o): return o != null and o.key == "B")
	b[9] = _btn("base", "Bksp" if b_taken else "B", "Select " + UnitTypes.get_building(race_info(HUMAN).hq).name)
	b[10] = _btn("fullscreen", "F11", "Fullscreen")
	b[11] = _btn("help", "F1", "Controls")
	return b


## The units the player just gave an order other than a plain move answer it, with one voice: the
## type there are most of.
func _acknowledge(group: Array) -> void:
	var count := {}
	var speaker = null
	for u in group:
		if is_valid_target(u):
			count[u.type_id] = int(count.get(u.type_id, 0)) + 1
			if speaker == null or count[u.type_id] > count[speaker.type_id]:
				speaker = u
	if speaker != null:
		sfx.play_order(speaker.type_id, speaker.position)


func run_card_command(id: String) -> void:
	if id.begins_with("build_"):
		var type_id := id.trim_prefix("build_")
		var need := missing_tech(HUMAN, UnitTypes.get_building(type_id))
		if need != "":
			announce("Requires %s." % a_an(need), Color(1.0, 0.75, 0.4))
		elif short_of(players[HUMAN], UnitTypes.get_building(type_id)) != "":
			announce("Not enough %s." % short_of(players[HUMAN], UnitTypes.get_building(type_id)), Color(1.0, 0.75, 0.4))
		else:
			target_mode = "place:" + type_id
		return
	if id.begins_with("train_"):
		queue_unit(_least_busy(id.trim_prefix("train_")), id.trim_prefix("train_"))
		return
	if id.begins_with("research_"):
		start_research(card_building(), id.trim_prefix("research_"))
		return
	match id:
		"move", "attack", "protect", "gather":
			if not selection.is_empty():
				target_mode = "" if target_mode == id else id  # pressing again cancels
		"wildwood":
			if selection.any(func(u): return is_instance_valid(u) and u._hart != null and u._hart.wild_ready()):
				target_mode = "" if target_mode == id else id
			else:
				announce("%s is recharging." % UnitTypes.ABILITIES[id].name, Color(0.75, 0.95, 0.8))
		"crown":
			_call_to_crown()
		"starfall", "entangle", "screech", "offering", "moonleap", "lead", "dawnshot", "fallen_star", "descend":
			if selection.any(func(u): return is_instance_valid(u) and u.ability == id and u.ability_ready()):
				target_mode = "" if target_mode == id else id
			else:
				announce("%s is recharging." % UnitTypes.ABILITIES[id].name, Color(0.75, 0.6, 1.0))
		"hold_vigil":  # (no aiming it: it's where she stands)
			for u in selection:
				if is_valid_target(u) and u.ability == id and u.ability_ready():
					u.command_cast(u.position)
					_acknowledge([u])
					break
		"immolate":
			var flames := selection.filter(func(u): return is_valid_target(u) and u.ability == "immolate")
			_acknowledge(flames)
			for u in flames:
				u.start_rush()
		"firewake":
			var beasts := selection.filter(func(u): return is_valid_target(u) and u.ability == "firewake" and u.ability_ready())
			if beasts.is_empty():
				announce("Firewake is recharging.", Color(1.0, 0.7, 0.4))
			_acknowledge(beasts)
			for u in beasts:
				u._beast.start_wake()
		"stand_fast":
			var bears := selection.filter(func(u): return is_valid_target(u) and u.ability == "stand_fast" and u.ability_ready())
			if bears.is_empty():
				announce("Stand Fast is recharging.", Color(1.0, 0.85, 0.5))
			_acknowledge(bears)
			for u in bears:
				u._bulwark.stand_fast()
		"anchor":
			var engines := selection.filter(func(u): return is_valid_target(u) and u.ability == "anchor")
			var on := not engines.all(func(u): return u.rooted)
			_acknowledge(engines)
			for u in engines:
				if on:
					u.command_stop()
				u.set_rooted(on)
		"aegis":
			var saints := selection.filter(func(u): return is_valid_target(u) and u.ability == "aegis")
			var on := not saints.all(func(u): return u.rooted)
			_acknowledge(saints)
			for u in saints:
				if on:
					u.command_stop()
				u.set_rooted(on)
		"root":
			var trees := selection.filter(func(u): return is_valid_target(u) and u.ability == "root")
			var on := not trees.all(func(u): return u.rooted)
			_acknowledge(trees)
			for u in trees:
				if on:
					u.command_stop()
				u.set_rooted(on)
		"blink":
			if selection.any(func(u): return is_instance_valid(u) and u.blink_ready()):
				target_mode = "" if target_mode == "blink" else "blink"
			else:
				announce("Dimensional Blink is recharging.", Color(0.75, 0.6, 1.0))
		"rite":
			var casters := selection.filter(func(u): return is_instance_valid(u) and can_rite(u))
			if start_rite(casters):
				_acknowledge(casters)
		"stop":
			for u in selection:
				u.command_stop()
		"return":
			_acknowledge(selection)
			for u in selection:
				u.command_return()
		"build", "advanced":
			card_page = id
		"back":
			card_page = ""
			target_mode = ""
		"cancel":
			# Cancels the last unit in the longest queue among the selected buildings.
			var busiest = null
			for sb in selected_buildings:
				if is_valid_target(sb) and not sb.queue.is_empty() and (busiest == null or sb.queue.size() > busiest.queue.size()):
					busiest = sb
			if busiest != null:
				cancel_training(busiest, busiest.queue.size() - 1)
		"army":
			_set_selection(units.filter(func(u): return u.player_id == HUMAN and not u.is_worker))
		"base":
			var hqs := _own_buildings().filter(func(o): return UnitTypes.is_hq(o.type_id))
			if not hqs.is_empty():
				_set_selection([], hqs[0])
				_center_on(hqs[0].position)
		"fullscreen":
			toggle_fullscreen()
		"help":
			help_label.visible = not help_label.visible


## Of the selected buildings that can train this unit, the one with the shortest queue (the
## least time left on it, on a tie): training several spreads them evenly.
func _least_busy(type_id: String):
	var best = null
	var best_score := INF
	for b in selected_buildings:
		if not is_valid_target(b) or not b.can_train() or not b.info().trains.has(type_id):
			continue
		var score: float = b.queue.size() * 1000.0 - b.train_progress
		if score < best_score:
			best_score = score
			best = b
	return best if best != null else card_building()


## The building the command card speaks for: the first selected one that's finished, so a
## selection where one is still going up can still train in the others.
func card_building():
	for b in selected_buildings:
		if is_valid_target(b) and not b.constructing:
			return b
	return selected_building


func _own_buildings() -> Array:
	return buildings.filter(func(b): return b.player_id == HUMAN)


## Carries out the pending targeting command at a map position.
func _apply_target_mode(world: Vector2, shift := false) -> void:
	var mode := target_mode
	target_mode = ""
	if mode.begins_with("place:"):
		var type_id := mode.trim_prefix("place:")
		var top_left := placement_cell(world, type_id)
		var workers := selection.filter(func(u): return is_instance_valid(u) and u.is_worker)
		if workers.is_empty():
			return
		var s: int = UnitTypes.get_building(type_id).size
		if not can_place(type_id, top_left, 0, HUMAN) or _overlaps_plan(HUMAN, Rect2i(top_left, Vector2i.ONE * s)):
			announce(place_problem(type_id, top_left), Color(1.0, 0.75, 0.4))
			target_mode = mode
			return
		var center: Vector2 = (Vector2(top_left) + Vector2.ONE * s * 0.5) * Terrain.CELL
		var builder = null
		if shift:
			# Shift: the worker already lining up buildings takes this one too, after the others.
			for w in workers:
				if w.order in [Unit.Order.PLACE, Unit.Order.BUILD] or w.cmd_queue.any(func(c): return c.kind == "place"):
					builder = w
					break
		if builder == null:
			# The nearest selected worker that isn't already busy building goes.
			var cost := func(w) -> float: return w.position.distance_to(center) \
					+ (10000.0 if w.order in [Unit.Order.BUILD, Unit.Order.PLACE] else 0.0)
			workers.sort_custom(func(a, b): return cost.call(a) < cost.call(b))
			builder = workers[0]
		if order_build(builder, type_id, top_left, shift):
			_acknowledge([builder])
			_add_effect("move", center, Color(0.4, 1.0, 0.4), 0.4)
			if shift and short_of(players[HUMAN], UnitTypes.get_building(type_id)) == "":
				target_mode = mode  # Shift: keep placing
			else:
				card_page = ""
		return
	match mode:
		"move":
			_command_at(world, false, shift)
		"attack":
			_command_at(world, true, shift)
		"gather":
			var m = _mineral_at(world)
			var own = _own_building_at(world)
			for u in selection:
				if m != null:
					u.order_cmd({"kind": "gather", "target": m}, shift)
				elif own != null and own.is_dropoff():
					u.order_cmd({"kind": "return"}, shift)
			if m != null or (own != null and own.is_dropoff()):
				_acknowledge(selection)
			if m != null:
				_mark(m, CommandCard.MINERAL)
			elif own != null and own.is_dropoff():
				_mark(own, Color(0.4, 1.0, 0.4))
		"blink":
			var mage = _pick_blinker(world)
			if mage != null:
				mage.command_blink(world)
				_acknowledge([mage])
				_add_effect("move", mage.position + (world - mage.position).limit_length(UnitTypes.ABILITIES.blink.range), UnitTypes.ABILITIES.blink.color, 0.4)
			if shift and _pick_blinker(world) != null:
				target_mode = mode
		"wildwood":
			var hart = _pick_hart(world)
			if hart != null:
				hart.command_wildwood(world)
				_acknowledge([hart])
			if shift and _pick_hart(world) != null:
				target_mode = mode
		"starfall", "entangle", "screech", "offering", "moonleap", "lead", "dawnshot", "fallen_star", "descend":
			var caster = _pick_caster(world, mode)
			if caster != null:
				caster.command_cast(world)
				_acknowledge([caster])
				_add_effect("move", world, UnitTypes.ABILITIES[mode].color, 0.4)
			if shift and _pick_caster(world, mode) != null:
				target_mode = mode  # Shift: line up more casts from the other casters
		"protect":
			var ward = _own_unit_at(world)
			if ward == null:
				return
			for u in selection:
				if u != ward:
					u.order_cmd({"kind": "protect", "target": ward}, shift)
			_acknowledge(selection.filter(func(u): return u != ward))
			_mark(ward, CommandCard.BLUE)


## The player's Argent Vigil, if the crown's there for the taking.
func _ready_vigil():
	for b in buildings:
		if b.player_id == HUMAN and b._vigil != null and not b.constructing and b._vigil.charged():
			return b
	return null


func _call_to_crown() -> void:
	var b = _ready_vigil()
	if b != null and Paragon.send(self, selection, b):
		_acknowledge(selection.filter(func(u): return u.crown_at == b))
		_mark(b, Color(0.66, 0.8, 1.0))


## The selected unit that should cast `ability` at `world`: of those with it ready, the nearest.
## The selected Mage ready to Blink that's nearest the spot.
func _pick_blinker(world: Vector2):
	var best = null
	for u in selection:
		if is_instance_valid(u) and u.blink_ready() and (best == null or u.position.distance_to(world) < best.position.distance_to(world)):
			best = u
	return best


## The selected White Hart ready to raise a thicket that's nearest the spot.
func _pick_hart(world: Vector2):
	var best = null
	for u in selection:
		if is_instance_valid(u) and u._hart != null and u._hart.wild_ready() and (best == null or u.position.distance_to(world) < best.position.distance_to(world)):
			best = u
	return best


func _pick_caster(world: Vector2, ability := "starfall"):
	var best = null
	var best_d := INF
	for u in selection:
		if is_instance_valid(u) and u.ability == ability and u.ability_ready():
			var d: float = u.position.distance_to(world)
			if d < best_d:
				best_d = d
				best = u
	return best


func _own_unit_at(world: Vector2):
	var best = null
	var best_d := INF
	for u in units_near(world, Unit.FLY_LIFT + 24.0):
		if u.player_id == HUMAN:
			var d: float = u.pick_point().distance_to(world)
			if d < best_d and d <= u.radius + 6.0:
				best_d = d
				best = u
	return best


func _own_building_at(world: Vector2):
	for b in buildings:
		if b.player_id == HUMAN and b.rect().has_point(world):
			return b
	return null


func _mineral_at(world: Vector2):
	for m in minerals + pools:
		if m.edge_dist(world) <= 4.0:
			return m
	return null


## Windowed fullscreen: a borderless window covering the current screen (no exclusive
## video-mode switch, so alt-tabbing and other windows behave normally).
func toggle_fullscreen() -> void:
	var win := get_window()
	if _borderless_full:
		win.borderless = false
		win.mode = Window.MODE_WINDOWED
		win.size = _windowed_rect.size
		win.position = _windowed_rect.position
	else:
		if win.mode != Window.MODE_WINDOWED:
			win.mode = Window.MODE_WINDOWED  # e.g. un-maximise first
		_windowed_rect = Rect2i(win.position, win.size)
		var screen := win.current_screen
		win.borderless = true
		win.position = DisplayServer.screen_get_position(screen)
		win.size = DisplayServer.screen_get_size(screen)
	_borderless_full = not _borderless_full


## Something worth telling at the end (chronicle.gd). matters: 1 a little, 4 the most.
func chronicle(what: String, pid: int, matters: int) -> void:
	if story != null:
		story.tell(what, pid, matters)


func announce(text: String, color: Color, duration := 3.0) -> void:
	print("[%d:%02d] %s" % [int(match_time) / 60, int(match_time) % 60, text.replace("\n", " - ")])
	hud_announce.text = text
	hud_announce.add_theme_color_override("font_color", color)
	_announce_time = duration


func _update_timer_hud(delta: float) -> void:
	var t := int(match_time)
	hud_timer.text = "%d:%02d" % [t / 60, t % 60]
	_announce_time = maxf(_announce_time - delta / maxf(Engine.time_scale, 0.001), 0.0)
	hud_announce.modulate.a = clampf(_announce_time, 0.0, 1.0)  # fade over the last second


func _end_game(title: String) -> void:
	if game_over:
		return
	game_over = true
	fog_enabled = false  # reveal the map
	target_mode = ""
	var finale := Finale.new()
	finale.start(self, title)
	hud_center.get_parent().add_child(finale)


# --- Fog of war ----------------------------------------------------------------

const FOG_EXPLORED := 0.55  # fog over ground out of sight (the whole map starts explored)
const FOG_SOFT := 1.6       # cells over which sight fades out at its edge

## Soft fog: the per-cell fog is blurred into rounded, feathered edges, and slow drifting mist
## stirs it so the dark isn't a flat sheet.
const FOG_SHADER := """
shader_type canvas_item;
uniform sampler2D noise_tex : repeat_enable, filter_linear;
uniform vec2 map_size;
uniform vec2 texel;
void fragment() {
	float a = 0.0;
	float wsum = 0.0;
	for (int y = -2; y <= 2; y++) {
		for (int x = -2; x <= 2; x++) {
			float w = exp(-float(x * x + y * y) / 3.0);
			a += texture(TEXTURE, UV + vec2(float(x), float(y)) * texel * 0.55).a * w;
			wsum += w;
		}
	}
	a /= wsum;
	vec2 world = UV * map_size;
	float n1 = texture(noise_tex, world / 1100.0 + vec2(TIME * 0.006, TIME * 0.004)).r;
	float n2 = texture(noise_tex, world / 420.0 - vec2(TIME * 0.009, -TIME * 0.005)).r;
	float mist = 0.78 + 0.42 * (n1 * 0.6 + n2 * 0.4);
	vec3 col = mix(vec3(0.02, 0.03, 0.05), vec3(0.17, 0.19, 0.25), n2 * 0.55);
	COLOR = vec4(col, clamp(a * mist, 0.0, 0.86));
}
"""

var _vision := []  # per player: PackedByteArray, 1 where that player can see right now
## The fog texture's bytes (RGBA8, only alpha used): written by the human's reveals each update
## (the lowest alpha wins), then handed to the texture in one go.
var _fog_bytes := PackedByteArray()
var _fog_full := PackedByteArray()   # every cell fogged (alpha FOG_EXPLORED)
var _fog_clear := PackedByteArray()  # every cell clear
var _sight_disks := {}  # sight px -> PackedInt32Array of [dx, dy, alpha] for cells in range


func _init_fog() -> void:
	var n := Terrain.SIZE * Terrain.SIZE
	_fog_visible.resize(n)
	_fog_seen.resize(n)
	_fog_seen.fill(1)  # the terrain is known from the start; only what's on it is hidden
	_fog_full.resize(n * 4)
	var fogged := int(round(255.0 * FOG_EXPLORED))
	for i in n:
		_fog_full[i * 4 + 3] = fogged
	_fog_clear.resize(n * 4)
	_fog_bytes = _fog_full.duplicate()
	for i in PLAYER_NAMES.size():
		var v := PackedByteArray()
		v.resize(n)
		_vision.append(v)
	_fog_img = Image.create(Terrain.SIZE, Terrain.SIZE, false, Image.FORMAT_RGBA8)
	fog_tex = ImageTexture.create_from_image(_fog_img)
	_fog_layer = Node2D.new()
	_fog_layer.z_index = 50  # above units and walls, below selection/markers
	_fog_layer.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR  # soft edges
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = FOG_SHADER
	var noise := NoiseTexture2D.new()
	noise.width = 256
	noise.height = 256
	noise.seamless = true
	noise.noise = FastNoiseLite.new()
	noise.noise.frequency = 0.02
	mat.set_shader_parameter("noise_tex", noise)
	mat.set_shader_parameter("map_size", MAP_SIZE)
	mat.set_shader_parameter("texel", Vector2.ONE / Terrain.SIZE)
	_fog_layer.material = mat
	add_child(_fog_layer)
	_fog_layer.draw.connect(func(): _fog_layer.draw_texture_rect(fog_tex, Rect2(Vector2.ZERO, MAP_SIZE), false))


## Marks what a unit or building of player pid at pos sees: cells within `sight` on its own
## level or below (you can't see up a cliff). For the human, also the soft edge for display.
## The cells within `sight` px of a cell's centre, as [dx, dy, fog alpha] triples (the alpha
## thins toward the edge of sight, so the fog's edge is soft). Cached per sight.
func _sight_disk(sight: int) -> PackedInt32Array:
	if _sight_disks.has(sight):
		return _sight_disks[sight]
	var out := PackedInt32Array()
	var reach := ceili(sight / Terrain.CELL)
	var fade := Terrain.CELL * FOG_SOFT
	for dy in range(-reach, reach + 1):
		for dx in range(-reach, reach + 1):
			var d := Vector2(dx, dy).length() * Terrain.CELL
			if d > sight:
				continue
			var clear := clampf((sight - d) / fade + 0.25, 0.0, 1.0)
			out.append_array([dx, dy, int(round(255.0 * FOG_EXPLORED * (1.0 - clear)))])
	_sight_disks[sight] = out
	return out


## What a player sees from the centre of cell (cx, cy) on level lv (99: from the air, seeing down
## onto every level), out to `sight` px.
func _reveal_cell(pid: int, cx: int, cy: int, lv: int, sight: int) -> void:
	var vis: PackedByteArray = _vision[pid]
	var soft := pid == HUMAN and fog_enabled
	var disk := _sight_disk(sight)
	var levels: PackedByteArray = terrain.level
	for k in range(0, disk.size(), 3):
		var x := cx + disk[k]
		var y := cy + disk[k + 1]
		if x < 0 or y < 0 or x >= Terrain.SIZE or y >= Terrain.SIZE:
			continue
		var i := y * Terrain.SIZE + x
		if levels[i] > lv:
			continue
		vis[i] = 1
		if soft and disk[k + 2] < _fog_bytes[i * 4 + 3]:
			_fog_bytes[i * 4 + 3] = disk[k + 2]


func _reveal(pid: int, pos: Vector2, sight: float, from_air := false) -> void:
	var c := terrain.cell_of(pos)
	_reveal_cell(pid, c.x, c.y, 99 if from_air else terrain.level_at(pos), int(sight))


## Recomputes what player `only` sees (every player when -1); the human's view also redraws
## the fog and shows or hides enemy units.
func _update_fog(only := -1) -> void:
	for p in _vision.size():
		if only == -1 or only == p:
			_vision[p].fill(0)
	var human := only == -1 or only == HUMAN
	if human:
		_fog_bytes = (_fog_full if fog_enabled else _fog_clear).duplicate()
	for b in buildings:
		if only == -1 or b.player_id == only:
			_reveal(b.player_id, b.position, b.sight if not b.constructing else b.sight * 0.5)
	# Units: one reveal per player per occupied cell, with the longest sight there (an army packs
	# several units into each cell, and they'd all reveal the same ground).
	var best := {}
	for u in units:
		if only != -1 and u.player_id != only:
			continue
		var c := terrain.cell_of(u.position)
		var key: int = ((u.player_id * 2 + (1 if u.flying else 0)) * Terrain.SIZE + c.y) * Terrain.SIZE + c.x
		if best.get(key, 0) < u.sight:
			best[key] = int(u.sight)
	for key in best:
		var x: int = key % Terrain.SIZE
		var y: int = (key / Terrain.SIZE) % Terrain.SIZE
		var pf: int = key / (Terrain.SIZE * Terrain.SIZE)
		var air := pf % 2 == 1
		_reveal_cell(pf / 2, x, y, 99 if air else terrain.level[y * Terrain.SIZE + x], best[key])
	if not human:
		return
	if fog_enabled:
		_fog_visible = _vision[HUMAN].duplicate()
	else:
		_fog_visible.fill(1)
	_fog_img.set_data(Terrain.SIZE, Terrain.SIZE, false, Image.FORMAT_RGBA8, _fog_bytes)
	fog_tex.update(_fog_img)
	for u in units:
		if u.player_id != HUMAN:
			u.visible = air_visible(HUMAN, u.position) if u.flying and fog_enabled else is_visible_at(u.position) and not u.lurking
	for b in buildings:
		if b.player_id != HUMAN and not b.visible:
			# An enemy building appears once actually spotted, then stays on the map.
			b.visible = not fog_enabled or is_visible_at(b.position) or _building_in_sight(b)


## True if any cell of the building's footprint is in the human's sight.
func _building_in_sight(b) -> bool:
	var r: Rect2i = b.footprint()
	for y in range(r.position.y, r.end.y):
		for x in range(r.position.x, r.end.x):
			if x >= 0 and y >= 0 and x < Terrain.SIZE and y < Terrain.SIZE and _fog_visible[y * Terrain.SIZE + x] == 1:
				return true
	return false


func _fog_index(pos: Vector2) -> int:
	var c := terrain.cell_of(pos)
	return clampi(c.y, 0, Terrain.SIZE - 1) * Terrain.SIZE + clampi(c.x, 0, Terrain.SIZE - 1)


## True if pos is on screen (or near it).
func in_view(pos: Vector2) -> bool:
	return _view_rect.has_point(pos)


func is_visible_at(pos: Vector2) -> bool:
	return _fog_visible[_fog_index(pos)] == 1


# --- Input --------------------------------------------------------------------

func _unhandled_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		_handle_mouse_button(event)
	elif event is InputEventMouseMotion and _panning:
		camera.position -= event.relative / camera.zoom
	elif event is InputEventKey and event.pressed and not event.echo:
		_handle_key(event)


## Completes a left-button drag or click selection at the current mouse position.
## Also called by HUD panels when the button is released over them.
func finish_drag(additive: bool) -> void:
	_dragging = false
	var world := get_global_mouse_position()
	if get_viewport().get_mouse_position().distance_to(_drag_start_screen) > DRAG_THRESHOLD:
		_box_select(Rect2(_drag_start_world, world - _drag_start_world).abs(), additive)
	elif _select_kind:
		_select_kind_on_screen(world, additive)
	else:
		_click_select(world, additive)


func _handle_mouse_button(event: InputEventMouseButton) -> void:
	var world := get_global_mouse_position()
	match event.button_index:
		MOUSE_BUTTON_LEFT:
			if event.pressed:
				if target_mode != "":
					_apply_target_mode(world, event.shift_pressed)
					return
				_dragging = true
				_drag_start_world = world
				_drag_start_screen = event.position
				_select_kind = event.double_click or event.ctrl_pressed  # all of that type on screen
			elif _dragging:
				finish_drag(event.shift_pressed)
		MOUSE_BUTTON_RIGHT:
			if event.pressed:
				if target_mode != "":
					target_mode = ""  # right-click cancels targeting
				elif not selection.is_empty():
					_command_at(world, false, event.shift_pressed)
				elif is_valid_target(selected_building) and selected_building.player_id == HUMAN:
					for sb in selected_buildings:
						_set_rally(sb, world)
		MOUSE_BUTTON_MIDDLE:
			_panning = event.pressed
		MOUSE_BUTTON_WHEEL_UP:
			if event.pressed:
				camera.zoom = Vector2.ONE * clampf(camera.zoom.x * 1.1, ZOOM_MIN, ZOOM_MAX)
		MOUSE_BUTTON_WHEEL_DOWN:
			if event.pressed:
				camera.zoom = Vector2.ONE * clampf(camera.zoom.x / 1.1, ZOOM_MIN, ZOOM_MAX)


func _set_rally(b, world: Vector2) -> void:
	if b.info().trains.is_empty() and not b.info().has("becomes"):  # (a Treefolk seed: where he goes once he's grown)
		return
	b.has_rally = true
	b.rally_point = world
	b.rally_mineral = _mineral_at(world) if b.info().get("dropoff", false) else null
	if b.rally_mineral != null:
		b.rally_point = b.rally_mineral.position
	_add_effect("move", b.rally_point, Color(0.4, 1.0, 0.4), 0.4)


func _handle_key(event: InputEventKey) -> void:
	var key := event.keycode
	if key >= KEY_1 and key <= KEY_9:
		var slot := key - KEY_0
		if event.ctrl_pressed:
			control_groups[slot] = {"units": selection.duplicate(),
					"buildings": selected_buildings.duplicate() if selection.is_empty() else []}
		elif control_groups.has(slot):
			var g: Dictionary = control_groups[slot]
			var alive: Array = g.units.filter(func(u): return is_valid_target(u))
			var alive_b: Array = g.buildings.filter(func(b): return is_valid_target(b))
			if not alive.is_empty():
				_set_selection(alive)
			elif not alive_b.is_empty():
				_set_building_selection(alive_b)
		return
	# Contextual buttons on the command card take their hotkeys first.
	if not event.ctrl_pressed and not event.alt_pressed and not (game_over and key == KEY_R):
		for b in card_buttons():
			if b != null and b.key.length() == 1 and OS.find_keycode_from_string(b.key) == key:
				if b.enabled or UnitTypes.ABILITIES.has(b.id) or b.has("need"):
					run_card_command(b.id)  # (a recharging Starfall, or a missing building, says so)
				elif b.cost > 0:
					announce("Not enough %s." % ("minerals" if players[HUMAN].minerals < b.cost else "Essence"), Color(1.0, 0.75, 0.4))
				return
	match key:
		KEY_F2:
			run_card_command("army")
		KEY_F1:
			run_card_command("help")
		KEY_BACKSPACE, KEY_B:
			run_card_command("base")
		KEY_SPACE:
			_center_on_base()
		KEY_ESCAPE:
			if target_mode != "":
				target_mode = ""
			elif card_page != "":
				card_page = ""
			elif selection.is_empty() and selected_buildings.any(func(b): return is_valid_target(b) and not b.queue.is_empty()):
				run_card_command("cancel")
			else:
				_set_selection([])
		KEY_R:
			if game_over:
				get_tree().reload_current_scene()
		KEY_F11:
			toggle_fullscreen()
		KEY_ENTER, KEY_KP_ENTER:
			if event.alt_pressed:
				toggle_fullscreen()
			else:
				open_console()


func _set_selection(new_units: Array, building = null) -> void:
	for u in selection:
		if is_instance_valid(u):
			u.selected = false
	for b in selected_buildings:
		if is_instance_valid(b):
			b.selected = false
	selection = new_units
	for u in selection:
		u.selected = true
	selected_building = building
	selected_buildings = [building] if building != null else []
	if building != null:
		building.selected = true
	card_page = ""
	if target_mode.begins_with("place:") or (selection.is_empty() and target_mode != ""):
		target_mode = ""


## Selects several buildings at once (all of one type): the card shows the first one's buttons,
## and training is spread across them.
func _set_building_selection(list: Array) -> void:
	if list.is_empty():
		_set_selection([])
		return
	_set_selection([], list[0])
	selected_buildings = list.duplicate()
	for b in selected_buildings:
		b.selected = true


func _box_select(rect: Rect2, additive: bool) -> void:
	var picked := units.filter(func(u): return u.player_id == HUMAN and rect.grow(u.radius).has_point(u.pick_point()))
	# Like StarCraft: a box with soldiers in it ignores workers.
	if picked.any(func(u): return not u.is_worker):
		picked = picked.filter(func(u): return not u.is_worker)
	if additive:
		for u in selection:
			if not picked.has(u):
				picked.append(u)
	if picked.is_empty() and not additive:
		_click_select(rect.get_center(), false)  # a box over just a building selects it
		return
	_set_selection(picked)


## Double-click (or Ctrl+click) one of your units: selects every unit of its type on screen.
## The same on one of your buildings selects every building of its type on screen.
func _select_kind_on_screen(world: Vector2, additive: bool) -> void:
	var picked = _own_unit_at(world)
	var view := Rect2(camera.get_screen_center_position() - get_viewport_rect().size * 0.5 / camera.zoom,
			get_viewport_rect().size / camera.zoom)
	if picked == null:
		var pb = _own_building_at(world)
		if pb == null:
			_click_select(world, additive)
			return
		var same_b := buildings.filter(func(b): return b.player_id == HUMAN and b.type_id == pb.type_id and view.intersects(b.rect()))
		same_b.erase(pb)
		same_b.push_front(pb)
		if additive and selection.is_empty():
			for b in selected_buildings:
				if is_valid_target(b) and b.type_id == pb.type_id and not same_b.has(b):
					same_b.append(b)
		_set_building_selection(same_b)
		return
	var same := units.filter(func(u): return u.player_id == HUMAN and u.type_id == picked.type_id and view.has_point(u.position))
	if additive:
		for u in selection:
			if not same.has(u):
				same.append(u)
	_set_selection(same)


func _click_select(world: Vector2, additive: bool) -> void:
	var best = _own_unit_at(world)
	if best != null:
		if additive:
			var s := selection.duplicate()
			if s.has(best):
				s.erase(best)
				best.selected = false
			else:
				s.append(best)
			_set_selection(s)
		else:
			_set_selection([best])
		return
	var b = _own_building_at(world)
	if b != null and additive and selection.is_empty() and is_valid_target(selected_building) \
			and b.type_id == selected_building.type_id:
		# Shift-click another building of the same type: add it to (or take it out of) the selection.
		var list := selected_buildings.filter(func(x): return is_valid_target(x))
		if list.has(b):
			list.erase(b)
		else:
			list.append(b)
		_set_building_selection(list)
	elif b != null and not additive:
		_set_selection([], b)
	elif not additive:
		_set_selection([])


## Right-click (attack=false) or A+left-click (attack=true) on the map. queued (Shift held):
## the order waits until each unit has finished the ones before it.
func _command_at(world: Vector2, attack: bool, queued := false) -> void:
	if selection.is_empty():
		return
	# Right-click attacks enemies; A-click attacks whatever is under the cursor, even your own.
	var victim = _enemy_at(world)
	if victim == null and attack:
		victim = _thing_at(world)
	if victim != null:
		var attackers := selection.filter(func(u): return u != victim)
		if attackers.is_empty():
			return
		for u in attackers:
			u.order_cmd({"kind": "attack", "target": victim}, queued)
		_acknowledge(attackers)
		var heal: bool = victim.player_id == HUMAN and attackers.all(func(u): return u.heal_rate > 0.0)
		_mark(victim, CommandCard.BLUE if heal else Color(1, 0.3, 0.3))
		return
	if not attack:
		# Smart right-click: workers mine minerals, return cargo to a Command Center, or help construct.
		var m = _mineral_at(world)
		var own = _own_building_at(world)
		var handled := false
		if own != null and own._vigil != null and not own.constructing and Paragon.send(self, selection, own, queued):
			_acknowledge(selection.filter(func(u): return u._tdef.has("paragon")))
			_mark(own, Color(0.66, 0.8, 1.0))
			return
		for u in selection:
			if not u.is_worker:
				continue
			if m != null:
				u.order_cmd({"kind": "gather", "target": m}, queued)
				handled = true
			elif own != null and own.constructing:
				u.order_cmd({"kind": "build", "target": own}, queued)
				handled = true
			elif own != null and own.is_dropoff() and u.carrying > 0:
				u.order_cmd({"kind": "return"}, queued)
				handled = true
		if handled:
			_acknowledge(selection.filter(func(u): return u.is_worker))
			if m != null:
				_mark(m, CommandCard.MINERAL)
			else:
				_mark(own, Color(0.4, 1.0, 0.4))
			var rest := selection.filter(func(u): return not u.is_worker)
			if rest.is_empty():
				return
			_formation_order(rest, world, false, queued)
			return
	_formation_order(selection, world, attack, queued)
	if attack:
		_acknowledge(selection)
	_add_effect("attack" if attack else "move", world, Color(1, 0.3, 0.3) if attack else Color(0.4, 1.0, 0.4), 0.4)


func _formation_order(group: Array, world: Vector2, attack: bool, queued := false) -> void:
	var kind := "attack_move" if attack else "move"
	var n := group.size()
	if n == 0:
		return
	# Sent somewhere well away, an army keeps the shape it's in, so a line you've drawn up stays a line; one that's
	# strung out closes up on the way. Sent to a spot in the middle of itself, it gathers there.
	var mid := Vector2.ZERO
	for u in group:
		mid += u.position / n
	var wide := 0.0
	for u in group:
		wide = maxf(wide, u.position.distance_to(mid))
	var room := 30.0 + 19.0 * sqrt(n)  # how far out from its middle a crowd of n has any need to be
	if world.distance_to(mid) > wide * 0.7 + 20.0 and wide <= room * 2.2:
		var k := minf(1.0, room * 1.5 / maxf(wide, 1.0))
		for u in group:
			# His place, or as near it as he'd still be on the same side of any wall or cliff as the spot clicked.
			var place: Vector2 = (u.position - mid) * k
			for part in [1.0, 0.66, 0.33, 0.0]:
				if u.flying or part == 0.0 or terrain.has_los(world, world + place * part, u.radius):
					place *= part
					break
			u.order_cmd({"kind": kind, "point": (world + place).clamp(Vector2.ZERO, MAP_SIZE)}, queued)
		return
	var cols := ceili(sqrt(n))
	var rows := ceili(float(n) / cols)
	var spacing := Unit.RADIUS * 2.4
	for u in group:
		if not u.flying:
			spacing = maxf(spacing, minf(u.radius, 16.0) * 2.0 + 2.0)
	# Rows from the top, and left to right along each, so nobody has to cross anybody to get to his place.
	var order := group.duplicate()
	order.sort_custom(func(a, b): return a.position.y < b.position.y)
	for row in rows:
		var line := order.slice(row * cols, (row + 1) * cols)
		line.sort_custom(func(a, b): return a.position.x < b.position.x)
		for col in line.size():
			var offset := Vector2((col - (line.size() - 1) * 0.5) * spacing, (row - (rows - 1) * 0.5) * spacing / Unit.TALL)
			line[col].order_cmd({"kind": kind, "point": (world + offset).clamp(Vector2.ZERO, MAP_SIZE)}, queued)


## Selected units with Shift-queued orders: a faint line through each waypoint, green for moves,
## red for attacks, with a dot at each.
func _draw_waypoints() -> void:
	# Buildings your workers are on their way to put down: a faint outline of each footprint.
	for c in planned_builds(HUMAN):
		var s := int(UnitTypes.get_building(c.type).size)
		var r := Rect2(Vector2(c.cell) * Terrain.CELL, Vector2.ONE * s * Terrain.CELL)
		overlay.draw_rect(r, Color(0.4, 1.0, 0.4, 0.08))
		overlay.draw_rect(r, Color(0.4, 1.0, 0.4, 0.5), false, 1.5)
	for u in selection:
		if not is_instance_valid(u) or u.cmd_queue.is_empty():
			continue
		var from: Vector2 = u.position
		if u.order in [Unit.Order.MOVE, Unit.Order.ATTACK_MOVE]:
			overlay.draw_line(from, u.goal, Color(0.4, 1.0, 0.4, 0.35), 1.5)
			from = u.goal
		elif u.order == Unit.Order.ATTACK and is_valid_target(u.target):
			from = u.target.position
		elif u.order == Unit.Order.PLACE:
			from = u.plan.point
		elif u.order == Unit.Order.BUILD and is_valid_target(u.build_site):
			from = u.build_site.position
		for cmd in u.cmd_queue:
			var p := Unit.cmd_point(cmd)
			if p == Vector2.INF:
				continue
			var col := Color(1.0, 0.35, 0.3) if cmd.kind in ["attack", "attack_move"] else Color(0.4, 1.0, 0.4)
			overlay.draw_line(from, p, Color(col, 0.35), 1.5)
			overlay.draw_circle(p, 3.0, Color(col, 0.7))
			from = p


## Any visible unit (closest first) or building under the cursor, whoever owns it.
func _thing_at(world: Vector2):
	var best = null
	var best_d := INF
	for u in units_near(world, Unit.FLY_LIFT + 24.0):
		if u.visible:
			var d: float = u.pick_point().distance_to(world)
			if d < best_d and d <= u.radius + 8.0:
				best_d = d
				best = u
	if best != null:
		return best
	for b in buildings:
		if b.visible and b.rect().has_point(world):
			return b
	return null


func _enemy_at(world: Vector2):
	var best = null
	var best_d := INF
	for u in units_near(world, Unit.FLY_LIFT + 24.0):
		if u.player_id != HUMAN and u.visible:
			var d: float = u.pick_point().distance_to(world)
			if d < best_d and d <= u.radius + 8.0:
				best_d = d
				best = u
	if best != null:
		return best
	for b in buildings:
		if b.player_id != HUMAN and b.visible and b.rect().has_point(world):
			return b
	return null


# --- Camera, HUD & drawing ------------------------------------------------------

func _process(delta: float) -> void:
	_update_camera(delta)
	if _shake > 0.0:  # a fireball crashing down shakes the view
		_shake = maxf(_shake - delta / maxf(Engine.time_scale, 0.001) * 2.2, 0.0)
		camera.offset = Vector2(randf_range(-1.0, 1.0), randf_range(-1.0, 1.0)) * 8.0 * _shake * _shake
	elif camera.offset != Vector2.ZERO:
		camera.offset = Vector2.ZERO
	# What's on screen, with a margin (units and their effects reach out past their centre).
	_view_rect = (get_viewport().get_canvas_transform().affine_inverse() * get_viewport_rect()).grow(160.0)
	_update_hud()
	_update_timer_hud(delta)
	_update_console(delta)
	overlay.queue_redraw()
	bloom_layer.queue_redraw()
	minimap.queue_redraw()


func _update_camera(delta: float) -> void:
	var move := Vector2.ZERO
	if console_input.visible:
		pass  # typing in the console: arrow keys move the text cursor, not the camera
	elif Input.is_key_pressed(KEY_LEFT): move.x -= 1
	if Input.is_key_pressed(KEY_RIGHT): move.x += 1
	if Input.is_key_pressed(KEY_UP): move.y -= 1
	if Input.is_key_pressed(KEY_DOWN): move.y += 1
	var real_delta := delta / maxf(Engine.time_scale, 0.001)
	camera.position += move.normalized() * CAM_SPEED * real_delta / camera.zoom.x
	# Edge panning: starts gently EDGE_MARGIN px from the edge and ramps up to EDGE_SPEED at it.
	var vs := get_viewport_rect().size
	var mp := get_viewport().get_mouse_position()
	if move == Vector2.ZERO and get_window().has_focus() and Rect2(Vector2.ZERO, vs).has_point(mp) \
			and not _dragging and not _minimap_dragging and _autotest_time <= 0.0:
		# Deadzones: no edge panning over the minimap or command card; over the bottom bar, only the
		# outermost few pixels pan (so pointing at icons doesn't drift the camera).
		var margin := EDGE_MARGIN
		if minimap.get_global_rect().grow(8.0).has_point(mp) or command_card.get_global_rect().grow(8.0).has_point(mp):
			margin = 0.0
		elif selection_bar.get_global_rect().has_point(mp):
			margin = EDGE_MARGIN_HUD
		var edge := Vector2(
			_edge_push(vs.x - mp.x, margin) - _edge_push(mp.x, margin),
			_edge_push(vs.y - mp.y, margin) - _edge_push(mp.y, margin))
		if edge.length() > 1.0:
			edge = edge.normalized()
		camera.position += edge * EDGE_SPEED * real_delta / camera.zoom.x
	camera.position = camera.position.clamp(Vector2.ZERO, MAP_SIZE)


## 0 when `dist_to_edge` >= margin, rising to 1 at the edge (eased, so it starts slow).
func _edge_push(dist_to_edge: float, margin: float) -> float:
	if margin <= 0.0:
		return 0.0
	var t := clampf(1.0 - dist_to_edge / margin, 0.0, 1.0)
	return t * t * 0.85 + t * 0.15


func _center_on_base() -> void:
	var hqs := _own_buildings().filter(func(o): return UnitTypes.is_hq(o.type_id))
	if not hqs.is_empty():
		_center_on(hqs[0].position)


## Looks a little toward the map corner (where a base's minerals are), nudged down so the
## bottom bar doesn't cover the spot.
func _center_on(pos: Vector2) -> void:
	camera.position = pos + (pos - MAP_SIZE * 0.5).normalized() * 60.0 \
		+ Vector2(0, BAR_HEIGHT * 0.5 / camera.zoom.y)


func _add_effect(kind: String, pos: Vector2, color: Color, dur: float) -> void:
	_effects.append({"kind": kind, "pos": pos, "color": color, "t": 0.0, "dur": dur})


## Flashes an outline around the unit, building or mineral field a command was aimed at,
## following it as it moves, so you can see exactly what you clicked.
func _mark(thing, color: Color) -> void:
	_effects = _effects.filter(func(e): return e.kind != "mark")  # only the latest order's mark
	_effects.append({"kind": "mark", "pos": thing.position, "target": thing, "color": color, "t": 0.0, "dur": MARK_TIME})


const ABYSS_FIRE := Color(1.0, 0.3, 0.05)  # the Abyssal Horde's hellfire
const ARROW_TRAIL_FADE := 0.3  # how long an arrow's streak lingers after the arrow passes
const ARROW_TRAIL_SEGMENTS := 14


## A fast arrow streaking ahead of a fading trail of light: each bit of the trail fades out
## ARROW_TRAIL_FADE seconds after the arrow passed it, so the shot reads as quick and powerful
## but stays easy to follow.
func _draw_arrow(e: Dictionary) -> void:
	var from: Vector2 = e.pos
	var to: Vector2 = e.to
	var flight: float = e.flight
	var reach: float = clampf(e.t / flight, 0.0, 1.0)  # how far along its path the arrow has got
	var z := 1.0 / camera.zoom.x
	# Deadly Shot arrows leave a crimson trail and are fletched in crimson.
	var deadly: bool = e.get("deadly", false)
	var thorn: bool = e.get("thorn", false)
	var glow := Color(1.0, 0.18, 0.12) if deadly else Color(1.0, 0.82, 0.45)
	var core := Color(1.0, 0.72, 0.66) if deadly else Color(1.0, 0.98, 0.88)
	if thorn:  # a Dryad's thorn spear: a green streak (blood-red with Briarthorn)
		glow = Color(0.95, 0.2, 0.3) if e.get("briar", false) else Color(0.35, 1.0, 0.55)
		core = Color(0.9, 1.0, 0.85)
	for i in ARROW_TRAIL_SEGMENTS:
		var s0 := reach * i / ARROW_TRAIL_SEGMENTS
		var s1 := reach * (i + 1) / ARROW_TRAIL_SEGMENTS
		var passed: float = e.t - (s0 + s1) * 0.5 * flight
		var a := clampf(1.0 - passed / ARROW_TRAIL_FADE, 0.0, 1.0)
		if a <= 0.0:
			continue
		var p0 := from.lerp(to, s0)
		var p1 := from.lerp(to, s1)
		overlay.draw_line(p0, p1, Color(glow, 0.45 * a), 1.0 + 3.5 * a + z)   # warm glow
		overlay.draw_line(p0, p1, Color(core, 0.95 * a * a), 0.5 + 1.3 * a)   # bright core
	if e.t < flight:
		# The arrow itself: dark shaft, steel head, white fletching.
		var at := from.lerp(to, reach)
		var dir := (to - from).normalized()
		if e.get("javelin") != null:
			Midtier.draw_javelin(overlay, e, at, dir)
			return
		overlay.draw_line(at - dir * 10.0, at, Color(0.35, 0.22, 0.1), 1.6)
		if thorn:
			overlay.draw_line(at - dir * 1.0, at + dir * 3.0, Color(glow.lightened(0.3)), 2.4)
			return
		overlay.draw_line(at - dir * 1.0, at + dir * 2.5, Color(0.85, 0.87, 0.9), 2.2)
		overlay.draw_line(at - dir * 10.0, at - dir * 7.0, Color(0.85, 0.1, 0.08, 0.95) if deadly else Color(1, 1, 1, 0.9), 2.4)


const ORB_TRAIL_FADE := 0.35  # how long the sparkle trail behind an orb lingers
const FIRE_TRAIL_FADE := 0.4  # how long the embers behind a Salamander's fire gob linger
const STARFALL_AFTER := 0.9   # how long Starfall's blast and scorch last after the stars hit


## The Mage's orb: a violet ball with a white-hot core, wobbling a little off the straight line
## as it homes in on its target, shedding a trail of fading sparkles.
## The Salamander's fire gob: a flaring ball of flame arcing to its target, shedding a trail of
## smoke-darkening embers.
func _draw_fire(e: Dictionary) -> void:
	if is_valid_target(e.target):
		e.to = e.target.pick_point() if not e.target.is_building else e.to
	var f: float = clampf(e.t / e.flight, 0.0, 1.0)
	var at: Vector2 = (e.pos as Vector2).lerp(e.to, f) - Vector2(0, sin(f * PI) * 22.0)
	var now: float = e.t
	if e.t < e.flight:
		e.trail.append([at, now])
	for pt in e.trail:
		var a: float = 1.0 - (now - pt[1]) / FIRE_TRAIL_FADE
		if a > 0.0:
			var drift: Vector2 = pt[0] - Vector2(0, (1.0 - a) * 8.0)
			overlay.draw_circle(drift, 1.5 + 3.5 * a, Color(Color(0.25, 0.2, 0.18).lerp(Color(1.0, 0.45, 0.08), a * a), 0.5 * a))
	if e.t < e.flight:
		var pulse := 1.0 + 0.2 * sin(e.t * 60.0)
		overlay.draw_circle(at, 8.0 * pulse, Color(1.0, 0.35, 0.05, 0.35))
		overlay.draw_circle(at, 5.0 * pulse, Color(1.0, 0.6, 0.12, 0.9))
		overlay.draw_circle(at, 2.5, Color(1.0, 0.95, 0.6, 1.0))


func _draw_orb(e: Dictionary) -> void:
	if is_valid_target(e.target):
		e.to = e.target.pick_point() if not e.target.is_building else e.target.position
	var f: float = clampf(e.t / e.flight, 0.0, 1.0)
	var from: Vector2 = e.pos
	var to: Vector2 = e.to
	var side: Vector2 = (to - from).orthogonal().normalized()
	var at: Vector2 = from.lerp(to, f * f * (3.0 - 2.0 * f) * 0.4 + f * 0.6) + side * sin(f * PI) * 14.0 * e.bend \
			- Vector2(0, sin(f * PI) * 10.0)
	var now: float = e.t
	if e.t < e.flight:
		e.trail.append([at, now])
	if e.look != "":  # a bolt with a look of its own (unit_types.gd "shot_look")
		BitsFx.shot(overlay, e, at, ORB_TRAIL_FADE)
		return
	var c: Color = e.color
	var k := 0.65 if e.get("small", false) else 1.0  # a Fae's bolt is a small bright mote
	for pt in e.trail:
		var a: float = 1.0 - (now - pt[1]) / ORB_TRAIL_FADE
		if a > 0.0:
			overlay.draw_circle(pt[0], (1.0 + 2.6 * a) * k, Color(c, 0.35 * a))
	if e.t < e.flight:
		var pulse := 1.0 + 0.15 * sin(e.t * 50.0)
		overlay.draw_circle(at, 6.5 * pulse * k, Color(c, 0.3))
		overlay.draw_circle(at, 4.0 * pulse * k, Color(c.lightened(0.25), 0.85))
		overlay.draw_circle(at, 2.0 * k, Color(1, 1, 1, 0.95))


const MARK_TIME := 0.9
const MARK_FLASHES := 3


func _draw_mark(e: Dictionary, k: float) -> void:
	var t = e.target
	if not is_instance_valid(t) or t.dead:
		return
	if int(k * MARK_FLASHES * 2) % 2 == 1:
		return  # off half of a blink
	var w := 2.5 / camera.zoom.x
	var c := Color(e.color, 1.0 - 0.5 * k)
	if t.is_building:
		var r: Rect2 = t.rect().grow(5.0)
		overlay.draw_rect(r, c, false, w)
		overlay.draw_rect(r.grow(-4.0 - 3.0 * k), Color(c, c.a * 0.5), false, w * 0.6)
	else:
		var rad: float = t.radius + 5.0
		overlay.draw_arc(t.position, rad, 0.0, TAU, 28, c, w)
		overlay.draw_arc(t.position, rad + 6.0 * (1.0 - k), 0.0, TAU, 28, Color(c, c.a * 0.5), w * 0.6)


func _draw_overlay() -> void:
	if not domes.is_empty():
		Midtier.draw_domes(overlay, self)
	# Effects are timed in logic steps; draw them as far on as the frame is between steps, so
	# they animate at the full frame rate.
	var lead := Engine.get_physics_interpolation_fraction() / PHYSICS_HZ
	var was := PackedFloat32Array()
	for e in _effects:
		was.append(e.t)
		e.t = minf(e.t + lead, e.dur)
	_draw_overlay_now()
	for i in _effects.size():
		_effects[i].t = was[i]
	HealthBars.draw(overlay, self, HealthBars.held(get_window()))


func _draw_overlay_now() -> void:
	_draw_waypoints()
	_draw_rites(overlay, false)
	_draw_blinks(overlay, false)
	for e in _effects:
		var k: float = e.t / e.dur
		match e.kind:
			"move", "attack":
				SpellFx.order(overlay, e.pos, e.color, k, e.kind == "attack")
			"mark":
				_draw_mark(e, k)
			"arrow":
				_draw_arrow(e)
			"fireball":
				_draw_fireball(e)
			"hellfire":
				pass  # (drawn under everyone: _draw_bloom)
			"fireball_impact":
				_draw_fireball_impact(e)
			"lash":
				if in_view(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
					StormLash.draw(overlay, e)
			"herd":
				if _view_rect.grow(120.0).has_point(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
					Herd.draw(overlay, e)
			"haul":
				if in_view(e.pos):
					Midtier.draw_thread(overlay, e)
			"aegis":
				Midtier.draw_struck(overlay, e)
			"stormcloud":
				if in_view(e.pos) and (e.owner == HUMAN or is_visible_at(e.pos)):
					StormLash.draw_cloud(overlay, e)
			"soul":
				_draw_soul(e)
			"orb":
				_draw_orb(e)
			"fire":
				_draw_fire(e)
			"impale":  # the spear drives on through: a bright thrust line fading out past the target
				var tip: Vector2 = e.pos.lerp(e.to, minf(k / 0.35, 1.0))
				var tail: Vector2 = e.pos.lerp(e.to, maxf((k - 0.3) / 0.7, 0.0))
				overlay.draw_line(tail, tip, Color(e.color, 0.35 * (1.0 - k)), 7.0)
				overlay.draw_line(tail, tip, Color(0.92, 0.95, 1.0, 0.85 * (1.0 - k)), 2.0)
			"argent":
				ParagonFeats.draw(self, overlay, e)
			"spirit":
				Hart.draw_spirit(overlay, e)
			"gore":
				Hart.draw_gore(overlay, e)
			"quake", "leaves", "footfall", "timber":
				if not _body_down(e):
					TreefolkFx.draw(overlay, e)
			"feat":
				if not e.has("low"):
					FeatsFx.draw(overlay, e)
			"slash", "spray", "plume", "fallen", "unbound":
				if not _body_down(e):
					UnitFeel.draw_fx(overlay, e)
			"tears", "devoured":
				BalothFx.draw(overlay, e)
			"motes", "shed", "flutter":
				Falls.draw(overlay, e)
			"bite":
				WolfFx.draw(overlay, e)
			"summon":
				RiteFx.arrival_over(overlay, e)
			"fire_burst":
				BitsFx.blaze(overlay, e.pos, e.radius, k)
			"starfall":
				if e.owner == HUMAN or is_visible_at(e.pos):
					MageFx.starfall_over(overlay, e)
			"entangle":
				if e.owner == HUMAN or is_visible_at(e.pos):
					SpellFx.entangle_over(overlay, e)
			"blink":
				MageFx.blink_over(overlay, e)
			"offering":
				SpellFx.offering(overlay, e, k)
			"screech":
				SpellFx.screech(overlay, e, k)
			"zap":  # a Fae's bolt leaping from foe to foe
				var pts: PackedVector2Array = e.pts
				for i in pts.size() - 1:
					var a: Vector2 = pts[i] - Vector2(0, 4)
					var b: Vector2 = pts[i + 1] - Vector2(0, 4)
					var mid := a.lerp(b, 0.5) + (b - a).orthogonal().normalized() * 6.0 * sin(i + 1.0)
					var line := PackedVector2Array([a, mid, b])
					overlay.draw_polyline(line, Color(e.color, 0.45 * (1.0 - k)), 4.0)
					overlay.draw_polyline(line, Color(1, 1, 1, 0.9 * (1.0 - k)), 1.2)
					overlay.draw_circle(b, 3.0 * (1.0 - k) + 1.0, Color(e.color.lightened(0.4), 1.0 - k))
			"burst":  # a Wisp bursts: a ring of ghostlight and a white flash
				var r: float = e.radius * lerpf(0.4, 1.1, sqrt(k))
				overlay.draw_set_transform(e.pos, 0.0, Vector2(1.0, 0.8))
				overlay.draw_circle(Vector2.ZERO, r, Color(e.color, 0.3 * (1.0 - k)))
				overlay.draw_circle(Vector2.ZERO, r * 0.45 * (1.0 - k), Color(1, 1, 1, 0.8 * (1.0 - k)))
				overlay.draw_arc(Vector2.ZERO, r, 0.0, TAU, 32, Color(e.color.lightened(0.3), 0.9 * (1.0 - k)), 2.5)
				overlay.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			"mend":  # a mote of moonlight rising off a unit the Moonwell heals
				var p: Vector2 = e.pos - Vector2(0, 22.0 * k)
				overlay.draw_circle(p, 2.6 * (1.0 - k) + 0.6, Color(e.color, 0.85 * sin(k * PI)))
				overlay.draw_line(p - Vector2(3, 0), p + Vector2(3, 0), Color(1, 1, 1, 0.6 * sin(k * PI)), 1.0)
				overlay.draw_line(p - Vector2(0, 3), p + Vector2(0, 3), Color(1, 1, 1, 0.6 * sin(k * PI)), 1.0)
			"sparks":
				var ease_k := 1.0 - (1.0 - k) * (1.0 - k)
				for part in e.parts:
					var p: Vector2 = e.pos + part[0] * ease_k * Vector2(1.0, 0.8) - Vector2(0, 10.0 * k)
					overlay.draw_circle(p, part[1] * (1.0 - k * 0.6), Color(e.color.lightened(0.35), 1.0 - k))
			"death":
				overlay.draw_circle(e.pos, lerpf(8.0, 26.0, k), Color(1.0, 0.85, 0.5, 0.5 * (1.0 - k) * (1.0 - k)))
				overlay.draw_arc(e.pos, lerpf(6.0, 28.0, k), 0.0, TAU, 20, Color(e.color.lightened(0.3), 1.0 - k), 2.5)
			"debris":
				var ease_k := 1.0 - (1.0 - k) * (1.0 - k)  # fly out fast, then slow down
				for part in e.parts:
					var p: Vector2 = e.pos + part[0] * ease_k * 0.5
					var s: float = part[1] * (1.0 - k * 0.5)
					var a: float = part[2] + k * 8.0
					var pts := PackedVector2Array([p + Vector2(s, 0).rotated(a), p + Vector2(-s, s).rotated(a), p + Vector2(-s, -s).rotated(a)])
					overlay.draw_colored_polygon(pts, Color(e.color.darkened(0.2), 1.0 - k))
			"explosion":
				overlay.draw_circle(e.pos, lerpf(20.0, 120.0, k), Color(1.0, 0.6, 0.2, 0.6 * (1.0 - k)))
	var mouse := get_global_mouse_position()
	if _dragging and get_viewport().get_mouse_position().distance_to(_drag_start_screen) > DRAG_THRESHOLD:
		var r := Rect2(_drag_start_world, mouse - _drag_start_world).abs()
		overlay.draw_rect(r, Color(0.4, 1.0, 0.4, 0.12))
		overlay.draw_rect(r, Color(0.4, 1.0, 0.4, 0.8), false, 1.5 / camera.zoom.x)
	# Protect links: a dotted line from each of your guards to the unit it protects
	# (brighter, with a ring on the ward, for guards you have selected).
	var z := 1.0 / camera.zoom.x
	for u in units:
		if u.player_id == HUMAN and u.order == Unit.Order.PROTECT and is_valid_target(u.escort):
			var sel: bool = u.selected
			var line := PackedVector2Array([u.position, u.escort.position])
			_draw_dotted(overlay, line, Color(CommandCard.BLUE, 0.85 if sel else 0.55), 9.0, 2.0)
			if sel:
				overlay.draw_arc(u.escort.position, u.escort.radius + 8.0, 0.0, TAU, 24, Color(CommandCard.BLUE, 0.8), 2.0 * z)
	if target_mode != "":
		if target_mode.begins_with("place:"):
			# Building ghost on the grid: green where it fits, red where it doesn't.
			var type_id := target_mode.trim_prefix("place:")
			var s: int = UnitTypes.get_building(type_id).size
			var top_left := placement_cell(mouse, type_id)
			var ok := can_place(type_id, top_left, 0, HUMAN)
			if needs_bloom(type_id):
				_draw_bloom_edges()
			for dy in s:
				for dx in s:
					var c := top_left + Vector2i(dx, dy)
					var free: bool = not terrain.is_solid_cell(c)
					overlay.draw_rect(Rect2(Vector2(c) * Terrain.CELL, Vector2.ONE * Terrain.CELL).grow(-1),
						Color(0.3, 1.0, 0.4, 0.3) if free else Color(1.0, 0.25, 0.2, 0.45))
			overlay.draw_rect(Rect2(Vector2(top_left) * Terrain.CELL, Vector2.ONE * s * Terrain.CELL),
				Color(0.4, 1.0, 0.4, 0.9) if ok else Color(1.0, 0.35, 0.3, 0.9), false, 2.0 * z)
			return
		if target_mode == "blink":
			# The group that would go (round the Mage) and where it would land.
			var ab: Dictionary = UnitTypes.ABILITIES.blink
			var mage = _pick_blinker(mouse)
			if mage != null:
				var dest: Vector2 = mage.position + (mouse - mage.position).limit_length(ab.range)
				_draw_dotted(overlay, _circle_points(mage.position, ab.range, 64), Color(ab.color, 0.45), 8.0, 1.5)
				overlay.draw_arc(mage.position, ab.radius, 0.0, TAU, 40, Color(ab.color, 0.8), 2.0 * z)
				overlay.draw_circle(dest, ab.radius, Color(ab.color, 0.14))
				overlay.draw_arc(dest, ab.radius, 0.0, TAU, 40, Color(ab.color, 0.85), 2.0 * z)
		elif target_mode == "wildwood":
			# Where the thicket would come up.
			var ab: Dictionary = UnitTypes.ABILITIES.wildwood
			var hart = _pick_hart(mouse)
			if hart != null:
				var line: Array = Hart.ends(hart.position, mouse)
				overlay.draw_line(line[0], line[1], Color(ab.color, 0.2), Hart.THICK * 2.0)
				_draw_dotted(overlay, PackedVector2Array(line), Color(ab.color, 0.85), 8.0, 2.0)
				_draw_dotted(overlay, _circle_points(hart.position, ab.range, 64), Color(ab.color, 0.4), 8.0, 1.5)
		elif target_mode == "screech":
			# The cone from the Gryphon that would screech, toward the mouse.
			var ab: Dictionary = UnitTypes.ABILITIES.screech
			var caster = _pick_caster(mouse, "screech")
			if caster != null:
				var from: Vector2 = caster.position
				var dir: Vector2 = (mouse - from).normalized()
				if mouse.distance_to(from) > ab.range:
					from = mouse - dir * ab.range  # it closes in until the point is this near
				var cone := PackedVector2Array([from])
				for i in 13:
					cone.append(from + Vector2.from_angle(dir.angle() - ab.angle + i * ab.angle * 2.0 / 12.0) * ab.length)
				overlay.draw_colored_polygon(cone, Color(ab.color, 0.14))
				cone.append(from)
				overlay.draw_polyline(cone, Color(ab.color, 0.85), 2.0 * z)
		elif target_mode == "dawnshot":
			var caster = _pick_caster(mouse, "dawnshot")
			if caster != null:
				ParagonFeats.draw_aim(overlay, caster.position, mouse, z)
		elif UnitTypes.ABILITIES.has(target_mode):
			# The area it will hit, and the range ring of the caster that would cast it.
			var ab: Dictionary = UnitTypes.ABILITIES[target_mode]
			overlay.draw_set_transform(mouse, 0.0, Vector2(1.0, 0.8))
			overlay.draw_circle(Vector2.ZERO, ab.radius, Color(ab.color, 0.12))
			overlay.draw_arc(Vector2.ZERO, ab.radius, 0.0, TAU, 48, Color(ab.color, 0.85), 2.0 * z)
			overlay.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			var caster = _pick_caster(mouse, target_mode)
			if caster != null:
				_draw_dotted(overlay, _circle_points(caster.position, ab.range, 64), Color(ab.color, 0.5), 8.0, 1.5)
				if target_mode == "offering":  # ring the one who would be offered
					var v = offering_victim(caster, mouse)
					if v != null:
						overlay.draw_arc(v.position, v.radius + 5.0, 0.0, TAU, 24, Color(1.0, 0.1, 0.05, 0.95), 2.5 * z)
		if target_mode == "protect":
			var ward = _own_unit_at(mouse)
			if ward != null:
				overlay.draw_arc(ward.position, ward.radius + 8.0, 0.0, TAU, 24, CommandCard.BLUE, 3.0 * z)
		# Command icon riding next to the mouse pointer.
		CommandCard.draw_icon(overlay, target_mode, mouse + Vector2(18, 18) * z, 10.0 * z, 1.0, 2.5 * z)


## While a seed is being placed: the edge of the Bloom it must go on, brightly.
func _draw_bloom_edges() -> void:
	var z := 1.0 / camera.zoom.x
	for b in buildings:
		if b.player_id == HUMAN and b.grown:
			_draw_dotted(overlay, _circle_points(b.position, b.bloom_radius(), 72), Color(UnitTypes.BLOOM_COLOR, 0.7), 10.0, 1.6 * z)


func _circle_points(center: Vector2, r: float, n: int) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n + 1:
		pts.append(center + Vector2.from_angle(i * TAU / n) * r)
	return pts


## The F1 controls text, for the human player's race.
func _help_text() -> String:
	var r: Dictionary = race_info(HUMAN) if players.size() > HUMAN else UnitTypes.RACES[GameSettings.race]
	var worker: String = UnitTypes.get_type(r.worker).name
	var verb: String = {"faedrel": "plant", "abyssal": "summon"}.get(players[HUMAN].race if players.size() > HUMAN else "human", "build")
	var common := "Left-drag: select   Double-click / Ctrl+click: all of that type on screen (units or buildings)   Shift+order: queue it   Right-click: move / attack / mine / help build\n" \
		+ "Hotkeys sit under your left hand. Units, buildings and upgrades have a letter from their name.   Units: Q move   W stop   E protect a unit   A attack-move (A, then click any unit or building to attack it, even your own)   S / D / F abilities\n"
	var tail := "Screen edge / arrows / middle-drag: pan   Wheel: zoom   Space: jump to base   F11: fullscreen   Enter: console\nHealth bars show on whatever's selected; hold Alt to see everybody's"
	var builds := "%ss: R return cargo   S gather   D %s basic: %s   F %s advanced: %s   F / Esc back" % [worker, verb, _keys_text(r.basic), verb, _keys_text(r.advanced)]
	var shops := []
	for id in r.build:
		var info := UnitTypes.get_building(id)
		var trains: Array = info.get("trains", [])
		var res: Array = info.get("researches", [])
		if trains.is_empty() and res.is_empty():
			continue
		var parts := []
		for i in trains.size():
			parts.append("%s %s" % [UnitTypes.get_type(trains[i]).key, UnitTypes.get_type(trains[i]).name.to_lower()])
		for i in res.size():
			parts.append("%s %s" % [UnitTypes.UPGRADES[res[i]].key, UnitTypes.UPGRADES[res[i]].name.to_lower()])
		shops.append("%s (%s)" % ["  ".join(parts), info.name])
	var abilities := {
		"human": "Mages: F Starfall, then click where the stars should fall (Shift-click: one per Mage)   S Dimensional Blink, then click where to land\n",
		"faedrel": "Dryads: D Entangle, then click where the roots should burst up   Gryphons: S Battle Screech, then click the way to screech   Treefolk: F Root / Uproot   Moonwell blessings work on Faedrel units standing on the Bloom (Grove Tenders carry it with them); buildings regrow. Seeds grow by themselves on the Bloom; right-click a growing seed to tend it (50% faster)\n",
		"abyssal": "Hellpriests: F Blood Offering, then click one of your units to sacrifice (its comrades nearby go into a Bloodlust)   D the Infernal Pact's Rite (three Hellpriests summon a Baloth)   Infernal Engines: F Anchor (it can only shoot anchored; F again pulls the stakes up). The Drudge is thrown into the pit and the building rises by itself\n",
	}
	return common + builds + "\n" \
		+ abilities.get(players[HUMAN].race if players.size() > HUMAN else "human", "") \
		+ "Buildings: " + "   ".join(shops) + "   Esc / X cancel last   right-click sets rally\n" \
		+ "F2: select army   B / Backspace: select %s (Backspace where B is something else)   Ctrl+1-9: set group   1-9: recall\n" % UnitTypes.get_building(r.hq).name + tail


## "S supply depot, B barracks, ..." for one page of the build menu.
func _keys_text(menu: Array) -> String:
	var parts := []
	for i in menu.size():
		parts.append("%s %s" % [UnitTypes.get_building(menu[i]).key, UnitTypes.get_building(menu[i]).name.to_lower()])
	return ", ".join(parts)


func _build_hud() -> void:
	var layer := CanvasLayer.new()
	add_child(layer)

	hud_status = Label.new()
	hud_status.position = Vector2(12, 8)
	hud_status.add_theme_constant_override("outline_size", 4)
	hud_status.add_theme_color_override("font_outline_color", Color.BLACK)
	layer.add_child(hud_status)

	var panel := PanelContainer.new()
	layer.add_child(panel)
	hud_resources = RichTextLabel.new()
	hud_resources.bbcode_enabled = true
	hud_resources.fit_content = true
	hud_resources.scroll_active = false
	hud_resources.autowrap_mode = TextServer.AUTOWRAP_OFF
	hud_resources.custom_minimum_size = Vector2(250, 0)
	hud_resources.add_theme_font_size_override("normal_font_size", 18)
	panel.add_child(hud_resources)
	var room := StyleBoxEmpty.new()
	room.set_content_margin_all(12.0)
	panel.add_theme_stylebox_override("panel", room)
	panel.draw.connect(func(): UiSkin.panel(panel, Rect2(Vector2.ZERO, panel.size), players[HUMAN].race, players[HUMAN].color))
	panel.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT, Control.PRESET_MODE_MINSIZE, 10)

	help_label = Label.new()
	help_label.text = _help_text()
	help_label.add_theme_font_size_override("font_size", 13)
	help_label.add_theme_color_override("font_color", Color(1, 1, 1, 0.8))
	help_label.add_theme_constant_override("outline_size", 4)
	help_label.add_theme_color_override("font_outline_color", Color.BLACK)
	help_label.visible = false  # F1 or the ? button on the command card
	layer.add_child(help_label)
	help_label.position = Vector2(12, 34)  # under the status line

	command_card = CommandCard.new()
	command_card.game = self
	layer.add_child(command_card)
	var card := CommandCard.card_size()
	command_card.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	command_card.offset_left = -12 - card.x
	command_card.offset_right = -12
	command_card.offset_bottom = -12
	command_card.offset_top = -12 - BAR_HEIGHT

	selection_bar = SelectionBar.new()
	selection_bar.game = self
	layer.add_child(selection_bar)
	selection_bar.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	selection_bar.offset_left = MINIMAP_SIZE + 24
	selection_bar.offset_right = -24 - CommandCard.card_size().x  # leave room for the command card
	selection_bar.offset_top = -12 - BAR_HEIGHT
	selection_bar.offset_bottom = -12

	minimap = Control.new()
	minimap.custom_minimum_size = Vector2(MINIMAP_SIZE, MINIMAP_SIZE)
	minimap.mouse_filter = Control.MOUSE_FILTER_STOP
	var img := Image.create(Terrain.SIZE, Terrain.SIZE, false, Image.FORMAT_RGBA8)
	for y in Terrain.SIZE:
		for x in Terrain.SIZE:
			var c := Vector2i(x, y)
			var lift := 1.0 + 0.22 * terrain.level_of(c)  # higher ground is drawn lighter
			if terrain.is_wall_cell(c):
				img.set_pixel(x, y, Color(0.09, 0.27, 0.14))   # forest
			elif terrain.is_cliff_cell(c):
				img.set_pixel(x, y, Color(0.16, 0.15, 0.14))   # cliff
			elif terrain.is_ramp_cell(c):
				img.set_pixel(x, y, Color(0.72, 0.66, 0.50))   # ramp
			elif terrain.is_wet(terrain.cell_center(c)):
				img.set_pixel(x, y, Color(0.16, 0.33, 0.42))   # the river
			elif terrain.is_tall(terrain.cell_center(c)):
				img.set_pixel(x, y, Color(0.34, 0.42, 0.18))   # tall grass
			elif terrain.is_path_cell(c):
				img.set_pixel(x, y, Color(0.55, 0.48, 0.35) * lift)   # dirt path
			else:
				img.set_pixel(x, y, Color(0.17, 0.35, 0.21) * lift)   # grass
	_minimap_terrain = ImageTexture.create_from_image(img)
	minimap.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	minimap.draw.connect(_draw_minimap)
	minimap.gui_input.connect(_on_minimap_input)
	layer.add_child(minimap)
	minimap.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	minimap.offset_left = 12
	minimap.offset_top = -MINIMAP_SIZE - 12
	minimap.offset_right = MINIMAP_SIZE + 12
	minimap.offset_bottom = -12
	var map_frame := Control.new()  # (its own node: the map is drawn unsmoothed, its frame isn't)
	map_frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	map_frame.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	map_frame.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	map_frame.draw.connect(func(): UiSkin.frame(map_frame, Rect2(Vector2.ZERO, map_frame.size).grow(4.0), players[HUMAN].race, players[HUMAN].color))
	minimap.add_child(map_frame)

	hud_timer = Label.new()
	hud_timer.add_theme_font_size_override("font_size", 18)
	hud_timer.add_theme_constant_override("outline_size", 5)
	hud_timer.add_theme_color_override("font_outline_color", Color.BLACK)
	layer.add_child(hud_timer)
	hud_timer.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	hud_timer.offset_left = 14
	hud_timer.offset_top = -MINIMAP_SIZE - 54  # just above the minimap
	hud_timer.offset_bottom = -MINIMAP_SIZE - 26

	console_log = Label.new()
	console_log.add_theme_font_size_override("font_size", 14)
	console_log.add_theme_constant_override("outline_size", 4)
	console_log.add_theme_color_override("font_outline_color", Color.BLACK)
	console_log.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	layer.add_child(console_log)
	console_log.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	console_log.offset_left = MINIMAP_SIZE + 26
	console_log.offset_right = -12
	console_log.offset_bottom = -12 - BAR_HEIGHT - 40
	console_log.offset_top = console_log.offset_bottom - 200  # room for CONSOLE_LOG_LINES

	console_input = LineEdit.new()
	console_input.placeholder_text = "Type a command (help for a list), Enter to run, Esc to close"
	console_input.visible = false
	console_input.text_submitted.connect(_on_console_submitted)
	console_input.gui_input.connect(func(e):
		if e is InputEventKey and e.pressed and e.keycode == KEY_ESCAPE:
			close_console()
			console_input.accept_event())
	layer.add_child(console_input)
	console_input.set_anchors_preset(Control.PRESET_BOTTOM_WIDE)
	console_input.offset_left = MINIMAP_SIZE + 24
	console_input.offset_right = -12
	console_input.offset_bottom = -12 - BAR_HEIGHT - 6
	console_input.offset_top = console_input.offset_bottom - 30

	hud_announce = Label.new()
	hud_announce.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hud_announce.add_theme_font_size_override("font_size", 24)
	hud_announce.add_theme_constant_override("outline_size", 7)
	hud_announce.add_theme_color_override("font_outline_color", Color.BLACK)
	hud_announce.modulate.a = 0.0
	hud_announce.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(hud_announce)
	hud_announce.set_anchors_and_offsets_preset(Control.PRESET_BOTTOM_WIDE)
	hud_announce.offset_top = -BAR_HEIGHT - 60
	hud_announce.offset_bottom = -BAR_HEIGHT - 26

	hud_center = Label.new()
	hud_center.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	hud_center.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	hud_center.add_theme_font_size_override("font_size", 42)
	hud_center.add_theme_constant_override("outline_size", 8)
	hud_center.add_theme_color_override("font_outline_color", Color.BLACK)
	hud_center.visible = false
	hud_center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	layer.add_child(hud_center)
	hud_center.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)


func _minimap_to_world(local: Vector2) -> Vector2:
	return (local / MINIMAP_SIZE * MAP_SIZE).clamp(Vector2.ZERO, MAP_SIZE)


func _on_minimap_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var world := _minimap_to_world(event.position)
		if event.button_index == MOUSE_BUTTON_LEFT:
			if _dragging and not event.pressed:
				finish_drag(event.shift_pressed)  # box selection released over the minimap
				return
			if not event.pressed:
				_minimap_dragging = false
			elif target_mode == "move" or target_mode == "attack":
				_command_at(world, target_mode == "attack")  # M / A, then click the minimap
				target_mode = ""
			else:
				target_mode = ""  # (protect needs a unit, placing needs the main view)
				_minimap_dragging = true  # left-click / drag: move the camera, immediately
				camera.position = world
		elif event.button_index == MOUSE_BUTTON_RIGHT and event.pressed:
			# Right-click: send selected units there (or set the selected building's rally point).
			if target_mode != "":
				target_mode = ""
			elif not selection.is_empty():
				_command_at(world, false, event.shift_pressed)
			elif is_valid_target(selected_building) and selected_building.player_id == HUMAN:
				for sb in selected_buildings:
					_set_rally(sb, world)
		minimap.accept_event()
	elif event is InputEventMouseMotion and _minimap_dragging:
		camera.position = _minimap_to_world(event.position)
		minimap.accept_event()


func _draw_minimap() -> void:
	var k := MINIMAP_SIZE / MAP_SIZE.x
	var full := Rect2(Vector2.ZERO, Vector2(MINIMAP_SIZE, MINIMAP_SIZE))
	minimap.draw_rect(full.grow(3), Color(0, 0, 0, 0.85))
	minimap.draw_rect(full, Color(0.12, 0.15, 0.13))
	minimap.draw_texture_rect(_minimap_terrain, full, false)
	for m in minerals:
		minimap.draw_rect(Rect2(m.position * k - Vector2(1.5, 1.5), Vector2(3, 3)), CommandCard.MINERAL)
	for m in pools:
		minimap.draw_circle(m.position * k, 2.6, Pool.COLOR)
	minimap.draw_texture_rect(fog_tex, full, false)
	for b in buildings:
		if not b.visible:
			continue
		var r: Rect2 = b.rect()
		var c: Color = Color(0.6, 1.0, 0.6) if b.selected else b.color
		minimap.draw_rect(Rect2(r.position * k, (r.size * k).max(Vector2(4, 4))), c if not b.constructing else Color(c, 0.55))
		if b.player_id == HUMAN and b.selected and b.has_rally:
			minimap.draw_circle(b.rally_point * k, 2.0, Color(0.4, 1.0, 0.4))
	for u in units:
		if not u.visible:
			continue
		var c: Color = Color(0.6, 1.0, 0.6) if u.selected else u.color
		minimap.draw_rect(Rect2(u.position * k - Vector2(1.5, 1.5), Vector2(3, 3)), c)

	# Camera view.
	var view := get_viewport_rect().size / camera.zoom
	var cam_rect := Rect2((camera.position - view * 0.5) * k, view * k).intersection(full)
	minimap.draw_rect(cam_rect, Color.WHITE, false, 1.0)
	minimap.draw_rect(full, Color(0.6, 0.6, 0.6), false, 1.0)


## Evenly spaced dots along a polyline (spacing carries over between segments).
func _draw_dotted(canvas: CanvasItem, pts: PackedVector2Array, color: Color, spacing: float, dot_radius: float) -> void:
	var carry := spacing * 0.5
	for i in range(pts.size() - 1):
		var a := pts[i]
		var b := pts[i + 1]
		var seg := a.distance_to(b)
		var t := carry
		while t <= seg:
			canvas.draw_circle(a.lerp(b, t / seg), dot_radius, color)
			t += spacing
		carry = t - seg


func _update_hud() -> void:
	var me := players[HUMAN]
	var idle_workers := units.filter(func(u): return u.player_id == HUMAN and u.is_worker and u.is_idle()).size()
	var status := "Selected: %d" % selection.size()
	if idle_workers > 0:
		status += "    Idle workers: %d" % idle_workers
	hud_status.text = status

	var supply_col := "ff6655" if me.supply_used >= me.supply_cap and me.supply_cap < UnitTypes.SUPPLY_MAX else "ffffff"
	var drawn := "" if pools.is_empty() else "[color=#%s]●[/color] %d      " % [Pool.COLOR.to_html(false), me.essence]
	hud_resources.text = "[color=#%s]◆[/color] %d      %s[color=#%s]Supply  %d / %d[/color]" % [
		CommandCard.MINERAL.to_html(false), me.minerals, drawn, supply_col, me.supply_used, me.supply_cap]


func _finish_autotest() -> void:
	var line := "AUTOTEST t=%d:%02d" % [int(match_time) / 60, int(match_time) % 60]
	for p in players:
		var mine := units.filter(func(u): return u.player_id == p.id)
		var bs := buildings.filter(func(b): return b.player_id == p.id)
		var counts := {}
		for b in bs:
			counts[b.type_id] = counts.get(b.type_id, 0) + 1
		var army := {}
		for u in mine:
			if not u.is_worker:
				army[u.type_id] = army.get(u.type_id, 0) + 1
		line += " | %s minerals=%d essence=%d mined=%d supply=%d/%d workers=%d army=%s kills=%d buildings=%s alive=%s" % [
			p.name, p.minerals, p.essence, p.mined, p.supply_used, p.supply_cap,
			mine.filter(func(u): return u.is_worker).size(), army,
			p.kills, counts, p.alive]
		line += " upgrades=%s" % [p.upgrades.keys()]
	print(line)
	for arg in OS.get_cmdline_user_args():
		if arg == "--follow-fight":  # debug: centre the screenshot on a fight
			var fighters := units.filter(func(u): return u.target != null and not u.target.is_building and u._fire_anim > 0.0)
			if fighters.is_empty():
				fighters = units.filter(func(u): return u.target != null)
			if not fighters.is_empty():
				camera.position = fighters[0].position
				camera.zoom = Vector2.ONE * 2.2
				fog_enabled = false
		if arg == "--follow-heal":  # debug: centre the screenshot on a cleric healing
			var healers := units.filter(func(u): return u._healing)
			if not healers.is_empty():
				camera.position = healers[0].position
				camera.zoom = Vector2.ONE * 2.2
				fog_enabled = false
		if arg == "--select-base":  # debug: show a building in the selection bar
			_set_selection([], _own_buildings()[0])
		if arg == "--select-workers":
			_set_selection(units.filter(func(u): return u.player_id == HUMAN and u.is_worker).slice(0, 5))
			if "--build-menu" in OS.get_cmdline_user_args():
				card_page = "build"
		if arg.begins_with("--mode="):  # debug: show a targeting mode in screenshots
			target_mode = arg.get_slice("=", 1)
	if _autotest_shot != "":
		for i in 3:
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png(_autotest_shot)
	get_tree().quit()
