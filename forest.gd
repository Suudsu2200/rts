extends Node2D
## Draws the map as a forest: grass ground with winding dirt paths (a shader
## blending Kenney grass and sand tiles), trees filling every wall cell, and
## scattered twigs and leaves on open ground. Art: Kenney "Top-down Tanks" (CC0).

const GRASS_1 := preload("res://assets/kenney/tileGrass1.png")
const GRASS_2 := preload("res://assets/kenney/tileGrass2.png")
const SAND := preload("res://assets/kenney/tileSand1.png")
const TREES_GREEN := [preload("res://assets/kenney/treeGreen_large.png"), preload("res://assets/kenney/treeGreen_small.png")]
const TREES_BROWN := [preload("res://assets/kenney/treeBrown_large.png"), preload("res://assets/kenney/treeBrown_small.png")]
const CLUTTER := [
	preload("res://assets/kenney/treeGreen_twigs.png"),
	preload("res://assets/kenney/treeBrown_twigs.png"),
	preload("res://assets/kenney/treeGreen_leaf.png"),
	preload("res://assets/kenney/treeBrown_leaf.png"),
]

const GROUND_SHADER := """
shader_type canvas_item;
// mask is per-cell: R = dirt path, G = forest floor (under trees).
uniform sampler2D grass_a : repeat_enable, filter_linear_mipmap;
uniform sampler2D grass_b : repeat_enable, filter_linear_mipmap;
uniform sampler2D sand : repeat_enable, filter_linear_mipmap;
uniform vec2 map_size;
uniform vec2 mask_texel;
uniform sampler2D mask : filter_linear, repeat_disable;
uniform float tile_px = 64.0;

uniform sampler2D noise_tex : repeat_enable, filter_linear;  // seamless value noise, 0..1
float noise(vec2 world, float scale) { return texture(noise_tex, world / scale).r; }

void fragment() {
	vec2 world = UV * map_size;
	vec2 tuv = world / tile_px;
	vec3 grass = mix(texture(grass_a, tuv).rgb, texture(grass_b, tuv).rgb, smoothstep(0.3, 0.7, noise(world, 4000.0)));
	// Blur the per-cell mask so paths and forest floor have rounded, organic edges.
	vec4 m = vec4(0.0);
	for (int y = -2; y <= 2; y++) {
		for (int x = -2; x <= 2; x++) {
			m += texture(mask, UV + vec2(float(x), float(y)) * mask_texel * 0.5);
		}
	}
	m /= 25.0;
	float n = noise(world, 1200.0) * 0.6 + noise(world, 300.0) * 0.4;
	float dirt = smoothstep(0.40, 0.50, m.r + (n - 0.5) * 0.3);
	// Deeper, patchy forest green rather than the tile's bright green.
	grass *= mix(0.72, 0.45, m.g) * (0.85 + 0.3 * noise(world, 2500.0));
	vec3 col = mix(grass, texture(sand, tuv).rgb * 0.82, dirt);
	COLOR = vec4(col, 1.0);
}
"""

var terrain
var map_size: Vector2


func setup(t, size: Vector2) -> void:
	terrain = t
	map_size = size


func _ready() -> void:
	var n: int = terrain.SIZE
	var mask := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var c := Vector2i(x, y)
			mask.set_pixel(x, y, Color(1.0 if terrain.is_path_cell(c) else 0.0, 1.0 if terrain.is_wall_cell(c) else 0.0, 0, 1))
	var ground := Node2D.new()
	ground.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = GROUND_SHADER
	mat.set_shader_parameter("grass_a", GRASS_1)
	mat.set_shader_parameter("grass_b", GRASS_2)
	mat.set_shader_parameter("sand", SAND)
	mat.set_shader_parameter("map_size", map_size)
	var noise := NoiseTexture2D.new()
	noise.width = 256
	noise.height = 256
	noise.seamless = true
	noise.noise = FastNoiseLite.new()
	noise.noise.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
	noise.noise.frequency = 0.03
	mat.set_shader_parameter("noise_tex", noise)
	mat.set_shader_parameter("mask_texel", Vector2.ONE / n)
	ground.material = mat
	var mask_tex := ImageTexture.create_from_image(mask)
	mat.set_shader_parameter("mask", mask_tex)
	ground.draw.connect(func(): ground.draw_texture_rect(mask_tex, Rect2(Vector2.ZERO, map_size), false))
	add_child(ground)

	var trees := Node2D.new()
	trees.draw.connect(_draw_trees.bind(trees))
	add_child(trees)


func _draw_trees(canvas: Node2D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261208  # same forest every game
	var cell: float = terrain.CELL
	var placed := []  # [texture, position, rotation, scale]

	for y in terrain.SIZE:
		for x in terrain.SIZE:
			var c := Vector2i(x, y)
			var center: Vector2 = terrain.cell_center(c)
			if terrain.is_wall_cell(c):
				var kind: Array = TREES_BROWN if rng.randf() < 0.08 else TREES_GREEN
				var jitter := Vector2(rng.randf_range(-6, 6), rng.randf_range(-6, 6))
				placed.append([kind[0], center + jitter, rng.randf() * TAU, rng.randf_range(0.85, 1.05)])
				if rng.randf() < 0.6:  # extra small canopy for a fuller, uneven edge
					var off := Vector2(rng.randf_range(-14, 14), rng.randf_range(-14, 14))
					placed.append([kind[1], center + off, rng.randf() * TAU, rng.randf_range(0.9, 1.2)])
			elif not terrain.is_path_cell(c) and rng.randf() < 0.07:
				var tex: Texture2D = CLUTTER[rng.randi() % CLUTTER.size()]
				var pos := center + Vector2(rng.randf_range(-15, 15), rng.randf_range(-15, 15))
				canvas.draw_set_transform(pos, rng.randf() * TAU, Vector2.ONE)
				canvas.draw_texture(tex, -tex.get_size() * 0.5, Color(1, 1, 1, 0.8))

	# Soft shadows first, then canopies on top (sorted top-to-bottom).
	for t in placed:
		canvas.draw_set_transform(t[1] + Vector2(5, 7), t[2], Vector2.ONE * t[3])
		canvas.draw_texture(t[0], -t[0].get_size() * 0.5, Color(0, 0, 0, 0.35))
	placed.sort_custom(func(a, b): return a[1].y < b[1].y)
	for t in placed:
		canvas.draw_set_transform(t[1], t[2], Vector2.ONE * t[3])
		canvas.draw_texture(t[0], -t[0].get_size() * 0.5, Color(0.8, 0.85, 0.8))  # a touch darker to sit in the scene
	canvas.draw_set_transform(Vector2.ZERO)

	canvas.draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.05, 0.1, 0.05), false, 6.0)
