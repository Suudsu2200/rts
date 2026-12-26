extends Node2D
## A building on the map grid. A worker constructs it (it only progresses while a worker
## is working on it), then it trains units from a queue. Training buildings keep a rally point.
## Faedrel buildings are grown instead: planted as a seed, they grow by themselves (faster while a
## Mycolid tends them), spread the Bloom round them and slowly regrow lost health.

const UnitTypes = preload("res://unit_types.gd")
const Midtier = preload("res://midtier.gd")
const Terrain = preload("res://terrain.gd")
const BaseLife = preload("res://base_life.gd")
const Blossom = preload("res://blossom.gd")
const Vigil = preload("res://vigil.gd")
const RuinFx = preload("res://ruin_fx.gd")
## Sprites rendered by art/blender/buildings.py: <type>.png (with its ground pad and shadow),
## <type>_team.png (roofs, banners: modulated by the team colour) and <type>_flash.png (white,
## for the hit flash), plus construction stages <type>_build0..2 with the same three layers.
const SpriteInfo = preload("res://assets/buildings/sprite_info.gd")
## World px per texture px: 18 px per Blender unit on the 40 px grid the art was made for,
## scaled with the cell size so a building always fits its footprint.
const SPRITE_SCALE := 18.0 / SpriteInfo.PX_PER_UNIT * Terrain.CELL / 40.0
const BUILD_STAGES := 3

static var _textures := {}  # sprite name -> [colour, team, flash]

const MAX_QUEUE := 5
const BUILDER_REACH := 14.0  # how close (edge to edge) the builder must be for work to progress

var is_building := true
var type_id := "hq"
var game  # main.gd
var player_id := 0
var color := Color.WHITE
var cell := Vector2i.ZERO  # top-left cell of the footprint
var size_cells := 3
var half := 60.0
var radius := 60.0  # rough size, for click tests
var max_hp := 1500.0
var hp := 1500.0
var armor := 1.0
var sight := 286.0
var dead := false

var constructing := false
var build_progress := 0.0  # 0..1
var builder = null         # the worker constructing it (set each frame by the worker)

var queue: Array = []      # unit type ids (or upgrade ids), front is in production
var train_progress := 0.0  # seconds into the front of the queue

var has_rally := false
var rally_point := Vector2.ZERO
var rally_mineral = null   # trained workers gather from this field
var _jolt := Vector2.ZERO  # rocked by a heavy blow: drawn only, shuddering to a stop
var _jolt_t := 0.0
var _vigil = null          # an Argent Vigil's fires, and who has its crown (vigil.gd)
var _life = null           # a main base at work: fire, a smith, lights (base_life.gd)
var _hit_flash := 0.0      # 1 right after taking damage, fades fast

# Defensive buildings (a "damage" in their stats): what they're shooting at.
var target = null
var kills := 0
var _cooldown := 0.0
var _retarget := 0.0
var _land := -1.0          # seconds until the arrow in flight lands (for its sound)
var _land_at := Vector2.ZERO
var grown := false         # a Faedrel building: it grows by itself (faster while tended)
var blossom := 0.0         # an Elder Ancient calling the White Hart: how far into flower it's come (blossom.gd)
var stirring := 0.0        # ... and how bright the light in it is; goes out once he's through
var heartbeat := 0.0       # ... and where in a beat its heart is, 0 to 1. (These two are only looks.)
var hart_called := false   # he has come out of this one, and won't again
var withering := false     # a growing one off the Bloom: it stops growing till the Bloom is back
var _aura_tick := 0.0      # a Moonwell's next healing pulse

var bar_y := -30.0   # where the foot of its health bar goes: just above whatever was last drawn (health_bars.gd)
var selected := false:
	set(value):
		selected = value
		queue_redraw()


## Call before adding to the tree.
func setup(id: String, top_left: Vector2i, complete: bool) -> void:
	var t := UnitTypes.get_building(id)
	type_id = id
	_life = BaseLife.make(id)
	_vigil = Vigil.make(id)
	cell = top_left
	size_cells = t.size
	half = size_cells * Terrain.CELL * 0.5
	radius = half
	position = (Vector2(cell) + Vector2.ONE * size_cells * 0.5) * Terrain.CELL
	max_hp = t.hp
	armor = t.armor
	sight = t.sight
	constructing = not complete
	build_progress = 1.0 if complete else 0.0
	hp = max_hp if complete else max_hp * 0.1
	grown = UnitTypes.is_grown(id)


func info() -> Dictionary:
	return UnitTypes.get_building(type_id)


func footprint() -> Rect2i:
	return Rect2i(cell, Vector2i.ONE * size_cells)


func rect() -> Rect2:
	return Rect2(position - Vector2.ONE * half, Vector2.ONE * half * 2.0)


## Distance from a point to this building's edge (0 inside).
func edge_dist(p: Vector2) -> float:
	var r := rect()
	return p.distance_to(p.clamp(r.position, r.end))


func supply_provided() -> int:
	return 0 if constructing else int(info().supply)


func is_dropoff() -> bool:
	return info().get("dropoff", false) and not constructing


## How far its Bloom reaches (px from its centre; 0 for non-Faedrel buildings). A seed's Bloom
## spreads as it grows.
func bloom_radius() -> float:
	var r: float = info().get("bloom", 0.0)
	return r * (0.35 + 0.65 * build_progress) if constructing else r


## True if it has a production queue (it trains units or researches upgrades) and is finished.
func can_train() -> bool:
	return not constructing and (not info().trains.is_empty() or not info().get("researches", []).is_empty())


func can_attack() -> bool:
	return not constructing and info().has("damage")


## Watchtowers: keep shooting the target while it's in range and visible, otherwise pick the
## nearest enemy in range (units before buildings), like an idle unit would.
func _defend(delta: float) -> void:
	var t := info()
	_cooldown -= delta
	_retarget -= delta
	if _land >= 0.0:
		_land -= delta
		if _land < 0.0:
			game.on_building_shot_landed(self, _land_at)
	if target != null and (not game.is_valid_target(target) or game.gap(self, target) > t.range \
			or not game.can_target(self, target) \
			or (_retarget <= 0.0 and game.target_tier(self, target) > 0)):
		target = null  # dropped now and then for a fresh look, unless it's a threat (main.gd target_tier)
	if target == null and _retarget <= 0.0:
		_retarget = 0.3
		target = game.find_enemy_target(self, t.range)
	if target == null or _cooldown > 0.0:
		return
	if not target.get("flying") and not game.terrain.has_los(position, target.position, 0.0, true):
		target = null
		return
	_cooldown = t.cooldown
	_land = t.shot_time
	var to: Vector2 = target.position - position
	_land_at = target.pick_point() if not target.is_building else position + to.limit_length(game.gap(self, target) + half)
	var wall = Midtier.screen(game, position, player_id, target.position)
	if wall != null:
		_land_at = Midtier.edge(wall, position, _land_at)
	game.on_building_fired(self, target, _land_at)
	if wall != null:
		Midtier.stop(wall, t.damage, _land_at)
		return
	target.take_damage(t.damage, player_id)
	if t.has("slow") and not target.is_building:
		target.apply_slow(t.slow, t.slow_time)
	if target.dead and not target.is_building:
		kills += 1


## Moonwell: four times a second, friendly units close by heal a little (shown by main.gd).
func _heal_aura(delta: float) -> void:
	_aura_tick -= delta
	if _aura_tick > 0.0:
		return
	_aura_tick = 0.25
	var t := info()
	for u in game.units_near(position, half + t.heal_range + 20.0):
		if u.player_id == player_id and u.hp < u.max_hp and edge_dist(u.position) <= t.heal_range:
			u.hp = minf(u.hp + t.heal_aura * 0.25, u.max_hp)
			game.on_aura_healed(self, u)


## A Treefolk's fists shake the whole building.
func jolt(by: Vector2) -> void:
	_jolt = by
	_jolt_t = 0.0


func take_damage(amount: float, attacker_id: int) -> void:
	if dead:
		return
	var before := hp
	hp -= UnitTypes.hit_damage(amount, armor)
	RuinFx.hurt(self, before)
	_hit_flash = 1.0
	if hp <= 0.0:
		hp = 0.0
		dead = true
		selected = false
		game.on_building_destroyed(self, attacker_id)
		queue_free()
	queue_redraw()


const WITHER_COLOR := Color(0.55, 0.45, 0.3)  # the growth bar of a seed off the Bloom


func _builder_working() -> bool:
	return builder != null and is_instance_valid(builder) and not builder.dead \
		and builder.build_site == self and builder.gap_to(self) <= BUILDER_REACH


func _physics_process(delta: float) -> void:
	if dead:
		return
	_hit_flash = maxf(_hit_flash - delta / 0.12, 0.0)
	_jolt_t += delta
	if _life != null:
		_life.tick(self, delta)
	if constructing:
		var tended := _builder_working()
		# (A Grove can go up anywhere, to start a new base: it grows off the Bloom too.)
		withering = grown and game.needs_bloom(type_id) and not game.bloom_feeds(self)
		if withering:
			pass  # cut off from the Bloom: it waits, neither growing nor dying
		elif tended or grown:
			# A seed grows on its own; a Mycolid tending it makes it grow faster.
			var t: float = info().time / ((1.0 + UnitTypes.TEND_BONUS) if grown and tended else 1.0)
			build_progress = minf(build_progress + delta / t, 1.0)
			hp = minf(hp + max_hp * 0.9 * delta / t, max_hp)
			if build_progress >= 1.0:
				constructing = false
				builder = null
				game.on_building_complete(self)
		else:
			builder = null
	else:
		if grown and hp < max_hp and info().get("race", "") == "faedrel":
			hp = minf(hp + UnitTypes.REGROWTH * delta, max_hp)  # bark knits itself back
		if info().has("heal_aura"):
			_heal_aura(delta)
		if _vigil != null:
			_vigil.tick(self, delta)
		if blossom > 0.0 and not hart_called and not queue.has("hart"):
			blossom = maxf(blossom - Blossom.FADE * delta, 0.0)
		if blossom > 0.0 or stirring > 0.0:
			stirring = move_toward(stirring, blossom if queue.has("hart") else 0.0, delta * 0.3)
			heartbeat = fposmod(heartbeat + delta * Blossom.pace(self), 1.0)
		if can_attack():
			_defend(delta)
		elif not queue.is_empty():
			train_progress += delta
			if queue[0] == "hart":
				blossom = maxf(blossom, minf(train_progress / float(UnitTypes.item("hart").time), 1.0))
			if train_progress >= UnitTypes.item(queue[0]).time:
				var id: String = queue.pop_front()
				train_progress = 0.0
				if UnitTypes.is_upgrade(id):
					game.on_research_done(self, id)
					if _life != null and type_id == "armory":
						_life.born(self)
				else:
					game.on_unit_trained(self, id)
					if _life != null:
						_life.born(self)
	queue_redraw()


func _draw() -> void:
	var h := half
	var full := Rect2(-Vector2.ONE * h, Vector2.ONE * h * 2.0)
	if selected:  # on the ground around the footprint, under the building
		draw_rect(full.grow(5), Color(0.4, 1.0, 0.4), false, 2.0)
		if has_rally and player_id == game.HUMAN:
			var r := rally_point - position
			draw_dashed_line(Vector2.ZERO, r, Color(0.4, 1.0, 0.4, 0.8), 2.0, 8.0)
			draw_circle(r, 6.0, Color(0.4, 1.0, 0.4, 0.8))

	if info().has("becomes"):
		_draw_seedling(h)
		return
	# Walls rising inside scaffolding while under construction, then the finished building.
	var sprite := type_id
	if constructing:
		sprite += "_build%d" % mini(int(build_progress * BUILD_STAGES), BUILD_STAGES - 1)
	draw_set_transform(_jolt * cos(_jolt_t * 60.0) * exp(-_jolt_t * 9.0) + Vector2(Blossom.shiver(self), 0.0), 0.0, Vector2.ONE)
	var top := _draw_sprite(sprite)
	if _life != null:
		_life.draw(self, SPRITE_SCALE)
	if blossom > 0.0:
		Blossom.draw(self, SPRITE_SCALE)
	if _vigil != null and not constructing:
		_vigil.draw(self, SPRITE_SCALE)
	if not constructing and hp < max_hp:
		RuinFx.burn(self, self, hp / max_hp, SPRITE_SCALE)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if constructing:
		_draw_bar(Vector2(0, h + 8), build_progress, WITHER_COLOR if withering else Color(0.95, 0.8, 0.3))
	elif not queue.is_empty():
		_draw_bar(Vector2(0, h + 8), train_progress / UnitTypes.item(queue[0]).time, Color(0.6, 0.85, 1.0))

	bar_y = minf(top, -h) - 4.0


## A planted Treefolk: a ring of roots and moss with the creature growing up out of it, small and
## dim at first, full size and nearly awake when it's about to walk.
func _draw_seedling(h: float) -> void:
	var k := build_progress if constructing else 1.0
	var unit_id: String = info().becomes
	var now := Time.get_ticks_msec() * 0.001
	draw_set_transform(Vector2(0, h * 0.4), 0.0, Vector2(1.0, 0.45))
	draw_circle(Vector2.ZERO, h * 1.3, Color(0.06, 0.12, 0.05, 0.8))
	for i in 7:
		var a := i * TAU / 7.0 + 0.3
		draw_line(Vector2.from_angle(a) * h * 0.4, Vector2.from_angle(a + 0.25) * h * (1.1 + 0.3 * k), Color(0.22, 0.15, 0.07), 3.0)
	draw_arc(Vector2.ZERO, h * 1.3, 0.0, TAU, 24, Color(UnitTypes.BLOOM_COLOR, 0.35 + 0.15 * sin(now * 2.0)), 2.0)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var r: float = UnitTypes.get_type(unit_id).radius * lerpf(0.35, 1.0, k)
	var tint := color.lerp(Color(0.35, 0.5, 0.3), 0.6 * (1.0 - k))
	UnitTypes.draw_body(self, unit_id, Vector2(0, h * 0.2 - r * 0.2), r, Vector2(1, 1).normalized(), tint, _hit_flash)
	if constructing:
		_draw_bar(Vector2(0, h + 8), build_progress, WITHER_COLOR if withering else Color(0.45, 1.0, 0.6))
	bar_y = -r * 2.6 - 4.0


## This building's sprite as it looks now (scaffolding while it goes up).
func sprite_name() -> String:
	if constructing:
		return type_id + "_build%d" % mini(int(build_progress * BUILD_STAGES), BUILD_STAGES - 1)
	return type_id


## [colour, team, flash] of its picture as it is now (ruin_fx.gd breaks it up).
func sprite_textures() -> Array:
	var sprite := sprite_name()
	if not _textures.has(sprite):
		var base := "res://assets/buildings/" + sprite
		_textures[sprite] = [load(base + ".png"), load(base + "_team.png"), load(base + "_flash.png")]
	return _textures[sprite]


## Draws a building sprite fitted inside `rect` on another canvas (the selection panel),
## team-coloured.
static func draw_portrait(c: CanvasItem, sprite: String, rect: Rect2, color: Color) -> void:
	var info: Dictionary = UnitTypes.BUILDINGS.get(sprite.get_slice("_", 0), {})
	if info.has("becomes"):  # a growing Treefolk: draw the creature
		UnitTypes.draw_body(c, info.becomes, rect.get_center() + Vector2(0, rect.size.y * 0.1), rect.size.y * 0.3, Vector2(1, 1).normalized(), color)
		return
	if not _textures.has(sprite):
		var base := "res://assets/buildings/" + sprite
		_textures[sprite] = [load(base + ".png"), load(base + "_team.png"), load(base + "_flash.png")]
	var tex: Array = _textures[sprite]
	var ts: Vector2 = tex[0].get_size()
	var k := minf(rect.size.x / ts.x, rect.size.y / ts.y)
	var dst := Rect2(rect.get_center() - ts * k * 0.5, ts * k)
	c.draw_texture_rect(tex[0], dst, false)
	c.draw_texture_rect(tex[1], dst, false, Color(color.r * 1.3, color.g * 1.3, color.b * 1.3))


## Draws a sprite anchored on the footprint centre, team-coloured and flashing white when hit.
## Returns the y of its top edge.
func _draw_sprite(sprite: String) -> float:
	if not _textures.has(sprite):
		var base := "res://assets/buildings/" + sprite
		_textures[sprite] = [load(base + ".png"), load(base + "_team.png"), load(base + "_flash.png")]
	var tex: Array = _textures[sprite]
	var size: Vector2 = tex[0].get_size() * SPRITE_SCALE
	var dst := Rect2(-SpriteInfo.ANCHORS[sprite] * SPRITE_SCALE, size)
	draw_texture_rect(tex[0], dst, false)
	draw_texture_rect(tex[1], dst, false, Color(color.r * 1.3, color.g * 1.3, color.b * 1.3))
	if _hit_flash > 0.0:
		draw_texture_rect(tex[2], dst, false, Color(1, 1, 1, _hit_flash * 0.6))
	return dst.position.y


func _draw_bar(center: Vector2, frac: float, col: Color) -> void:
	var w := maxf(half * 1.6, 30.0)
	var top := center - Vector2(w * 0.5, 2.5)
	draw_rect(Rect2(top, Vector2(w, 5)), Color(0, 0, 0, 0.7))
	draw_rect(Rect2(top, Vector2(w * clampf(frac, 0.0, 1.0), 5)), col)
