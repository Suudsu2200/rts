extends RefCounted
## Ground with something to say about the fight (experiments.gd: "grass" and "river").
##
##   Tall grass  Whoever's on foot in it can't be seen from outside. They're found by anybody on the other side who comes
##               within a few steps on the ground (not from the air), and they give themselves away for a moment when they strike.
##   The river   Shallow, and in the way: wading it is slow, except at the fords where the roads go over. Nothing's built in it.
##
## Where they are is laid out here, on the same quarter of the map terrain.gd uses, and mirrored the same way.

const Terrain = preload("res://terrain.gd")
const SHEET := "res://assets/terrain/tallgrass.png"
const WADE := 0.62           # how fast anyone goes in the river
const FOUND := 92.0          # px from a foe on the ground at which there's no hiding
const FOUND_BY_WALLS := 150.0
const SHOWS := 1.6           # s after a blow that whoever struck it can be seen

const WATER_SHADER := """
shader_type canvas_item;
uniform sampler2D mask : filter_linear, repeat_disable;
uniform sampler2D noise_tex : repeat_enable, filter_linear_mipmap;
uniform float map_px;
varying vec2 world;
void vertex() { world = VERTEX; }
void fragment() {
	float edge = texture(noise_tex, world / 330.0).r - 0.5;
	float edge2 = texture(noise_tex, world / 330.0 + 0.37).r - 0.5;
	float deep = texture(mask, world / map_px + vec2(edge, edge2) * 0.02).r;
	float a = texture(noise_tex, world / 210.0 + vec2(TIME * 0.011, TIME * 0.017)).r;
	float b = texture(noise_tex, world / 140.0 - vec2(TIME * 0.015, TIME * 0.007)).r;
	float in_it = smoothstep(0.3, 0.46, deep);
	float glint = smoothstep(0.03, 0.0, abs(a - b)) * smoothstep(0.42, 0.75, deep) * smoothstep(0.42, 0.62, a);
	vec3 col = mix(vec3(0.24, 0.25, 0.18), vec3(0.13, 0.27, 0.29), smoothstep(0.38, 0.95, deep + (a - 0.5) * 0.25));
	col += vec3(0.05, 0.08, 0.08) * (a + b - 1.0);
	col += vec3(0.42, 0.5, 0.5) * glint * 0.5;
	float lip = smoothstep(0.3, 0.38, deep) * smoothstep(0.52, 0.42, deep + (b - 0.5) * 0.2);
	col = mix(col, vec3(0.5, 0.52, 0.44), lip * 0.3);
	COLOR = vec4(col, in_it * mix(0.55, 0.8, smoothstep(0.38, 0.95, deep)));
}

"""
const GRASS_SHADER := """
shader_type canvas_item;
void vertex() {
	float up = VERTEX.y < 0.0 ? 1.0 : 0.0;
	VERTEX.x += up * (2.6 * sin(TIME * 1.35 + VERTEX.x * 0.021 + VERTEX.y * 0.017) + 0.9 * sin(TIME * 3.1 + VERTEX.x * 0.07));
}
"""


## Lays them out (before anything's drawn or built). x, y: a cell of the top-left quarter, as terrain.gd's _quad_* have it.
static func lay(terrain, grass: bool, river: bool) -> void:
	var n: int = Terrain.SIZE
	for a in [terrain.tall, terrain.wet]:
		a.resize(n * n)
	for y in n:
		for x in n:
			var i := y * n + x
			if terrain.solid[i] or terrain.ramp[i] or terrain.level[i] != 0:
				continue
			var q := Terrain._quad(Terrain.design_cell(Vector2i(x, y)))
			var at := (Vector2(x, y) + Vector2(0.5, 0.5)) * Terrain.CELL / Terrain.DESIGN
			at = Vector2(minf(at.x, 80.0 - at.x), minf(at.y, 80.0 - at.y))
			if river and _river(at.x, at.y):
				if _ford(at.x, at.y):
					terrain.path[i] = 1
				elif not terrain.path[i]:
					terrain.wet[i] = 1
					terrain.astar.set_point_weight_scale(Vector2i(x, y), 1.0 / WADE)
			elif grass and not terrain.path[i] and _grass(q.x, q.y):
				terrain.tall[i] = 1


## Two arms of it, down the middle of the map each way, wider and narrower as they go, and coming to nothing at the ends.
static func _river(x: float, y: float) -> bool:
	return 40.0 - x < _wide(y, 14.6, 32.0) or 40.0 - y < _wide(x, 10.0, 32.0)


static func _wide(along: float, from: float, to: float) -> float:
	var in_from := minf(along - from, to - along)
	return 0.0 if in_from <= 0.0 else (1.95 + 0.55 * sin(along * 0.95) + 0.3 * sin(along * 2.3)) * minf(sqrt(in_from / 2.2), 1.0)


static func _ford(x: float, y: float) -> bool:
	return absf(y - 23.0) < 1.1 or absf(x - 16.0) < 1.1


static func _grass(x: int, y: int) -> bool:
	return Vector2(x + 0.5, y + 0.5).distance_to(Vector2(35.0, 28.5)) < 2.9 or Vector2(x + 0.5, y + 0.5).distance_to(Vector2(14.5, 33.0)) < 2.7 \
			or Vector2(x + 0.5, y + 0.5).distance_to(Vector2(19.5, 21.0)) < 2.3 or Vector2(x + 0.5, y + 0.5).distance_to(Vector2(29.0, 19.0)) < 2.1


static func dress(game, forest: Node2D, layer: Node2D) -> void:
	var terrain = game.terrain
	if terrain.wet.has(1):
		var node := _water(terrain)
		forest.add_child(node)
		forest.move_child(node, 1)  # over the ground, under the trees
	if terrain.tall.has(1):
		_plant(terrain, layer)


static func _water(terrain) -> Node2D:
	var n: int = Terrain.SIZE
	var mask := Image.create(n, n, false, Image.FORMAT_L8)
	for i in n * n:
		mask.set_pixel(i % n, i / n, Color.WHITE if terrain.wet[i] else Color.BLACK)
	var noise := NoiseTexture2D.new()
	noise.width = 256
	noise.height = 256
	noise.seamless = true
	noise.generate_mipmaps = true
	noise.noise = FastNoiseLite.new()
	noise.noise.frequency = 0.022
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = WATER_SHADER
	mat.set_shader_parameter("mask", ImageTexture.create_from_image(mask))
	mat.set_shader_parameter("noise_tex", noise)
	mat.set_shader_parameter("map_px", float(n) * Terrain.CELL)
	var rects := []  # only where there's water, and a cell round it
	for y in n:
		var from := -1
		for x in n + 1:
			var near := false
			if x < n:
				for o in [[0, 0], [1, 0], [-1, 0], [0, 1], [0, -1], [1, 1], [-1, -1], [1, -1], [-1, 1]]:
					var c := Vector2i(x + o[0], y + o[1])
					if c.x >= 0 and c.y >= 0 and c.x < n and c.y < n and terrain.wet[c.y * n + c.x]:
						near = true
						break
			if near and from < 0:
				from = x
			elif not near and from >= 0:
				rects.append(Rect2(from * Terrain.CELL, y * Terrain.CELL, (x - from) * Terrain.CELL, Terrain.CELL))
				from = -1
	var node := Node2D.new()
	node.material = mat
	node.draw.connect(func():
		for r in rects:
			node.draw_rect(r, Color.WHITE))
	return node


## The grass stands among the units, sorted with them: two rows of clumps to a cell, each run of them a node.
static func _plant(terrain, layer: Node2D) -> void:
	var tex: Texture2D = load(SHEET)
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = GRASS_SHADER
	var rng := RandomNumberGenerator.new()
	rng.seed = 77
	var n: int = Terrain.SIZE
	for y in n:
		for half in 2:
			var from := -1
			for x in n + 1:
				var here: bool = x < n and terrain.tall[y * n + mini(x, n - 1)] == 1
				if here and from < 0:
					from = x
				elif not here and from >= 0:
					var node := Node2D.new()
					node.position = Vector2(from * Terrain.CELL, (y + 0.3 + 0.5 * half) * Terrain.CELL)
					node.material = mat
					node.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
					var clumps := []
					var wide: float = (x - from) * Terrain.CELL
					var at := rng.randf_range(4.0, 14.0)
					while at < wide:
						var s := rng.randf_range(36.0, 46.0)
						var v := rng.randi() % 4
						var shade := rng.randf_range(0.82, 1.05)
						clumps.append([Rect2(at - s * 0.5, -s * 0.74 + rng.randf_range(-3.0, 3.0), s, s), Rect2((v % 2) * 256.0, (v / 2) * 256.0, 256.0, 256.0), Color(shade, shade, shade * 0.95)])
						at += rng.randf_range(13.0, 18.0)
					node.draw.connect(func():
						for c in clumps:
							node.draw_texture_rect_region(tex, c[0], c[1], c[2]))
					layer.add_child(node)
					from = -1


## Who's hidden in the grass now (a few times a second).
static func look(game) -> void:
	var terrain = game.terrain
	for u in game.units:
		var was: bool = u.lurking
		u.lurking = not u.flying and terrain.is_tall(u.position) and u._attack_age > SHOWS and not _found(game, u)
		if u.lurking != was:
			if u.player_id != game.HUMAN:
				u.visible = not u.lurking and game.is_visible_at(u.position)


static func _found(game, u) -> bool:
	for o in game.units_near(u.position, FOUND):
		if o.player_id != u.player_id and not o.dead and not o.flying:
			return true
	for b in game.buildings:
		if b.player_id != u.player_id and not b.dead and b.edge_dist(u.position) < FOUND_BY_WALLS:
			return true
	return false


## Rings round the feet of somebody wading.
static func draw_wading(u) -> void:
	var now: float = Time.get_ticks_msec() * 0.001 + u.position.x * 0.13
	u.draw_set_transform(Vector2(0.0, u.radius * 0.7), 0.0, Vector2(1.0, 0.45))
	for k in 2:
		var f := fposmod(now * (1.1 if u._moved else 0.45) + k * 0.5, 1.0)
		u.draw_arc(Vector2.ZERO, u.radius * (0.8 + 1.0 * f), 0.0, TAU, 22, Color(0.7, 0.82, 0.84, 0.4 * (1.0 - f)), 1.6)
	u.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


## Over one of your own that nobody can see: a shut eye.
static func draw_hidden(u) -> void:
	var at := Vector2(0.0, -u.radius * 2.6 - 8.0)
	var c := Color(0.93, 0.98, 0.72, 0.85)
	u.draw_arc(at, 5.0, 0.25, PI - 0.25, 10, Color(0, 0, 0, 0.55), 3.4)
	u.draw_arc(at, 5.0, 0.25, PI - 0.25, 10, c, 1.6)
	for k in 3:
		var way := Vector2.from_angle(PI * (0.25 + 0.25 * k))
		u.draw_line(at + way * 5.5, at + way * 8.2, c, 1.3)
