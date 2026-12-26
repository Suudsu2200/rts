extends Node2D
## Draws the map: grass ground with winding dirt paths (a shader height-blending the ground
## tileset from art/terrain/make_ground.py), raised ground lit brighter with rock cliff faces
## between levels and their shadows on the ground below, trees filling every forest cell, and
## scattered rocks and bushes (and boulders along the cliffs). Props: art/blender/woods.py.

const GRASS := preload("res://assets/terrain/grass.png")
const GRASS_DRY := preload("res://assets/terrain/grass_dry.png")
const DIRT := preload("res://assets/terrain/dirt.png")
const FOREST_FLOOR := preload("res://assets/terrain/forest.png")
const ROCK := preload("res://assets/terrain/rock.png")
## Forest props rendered by art/blender/woods.py from the units' camera: one 256 px sprite each,
## spanning PROP_WORLD world px, with the prop's base at PROP_ANCHOR in the frame.
const TREES := [
	preload("res://assets/terrain/tree_1.png"), preload("res://assets/terrain/tree_2.png"),
	preload("res://assets/terrain/tree_3.png"), preload("res://assets/terrain/tree_4.png"),
	preload("res://assets/terrain/tree_5.png"), preload("res://assets/terrain/tree_6.png"),
]
const PINES := [preload("res://assets/terrain/pine_1.png"), preload("res://assets/terrain/pine_2.png")]
const AUTUMN := [preload("res://assets/terrain/autumn_1.png"), preload("res://assets/terrain/autumn_2.png")]
const CLUTTER := [
	preload("res://assets/terrain/rock_1.png"), preload("res://assets/terrain/rock_2.png"),
	preload("res://assets/terrain/rock_3.png"), preload("res://assets/terrain/bush_1.png"),
	preload("res://assets/terrain/bush_2.png"),
]
const PROP_WORLD := 5.2 * 18.0  # woods.py SPAN, Blender units at 18 px per unit (radius 9 = 0.5 units)
const PROP_ANCHOR := Vector2(0.5, 0.6765)
const PROP_PX := 256
const SHEET_COLS := 4  # props to a row of the shared sheet (see _make_sheet)
## Loose rocks and bushes on open ground: few, small and dimmed, so none is mistaken for a unit.
const CLUTTER_CHANCE := 0.018
const CLUTTER_TINT := Color(0.72, 0.74, 0.7)
## Trees are dimmed too, so the woods read as a wall at the edge of the fight, not the brightest thing in it.
const TREE_TINT := Color(0.74, 0.76, 0.74)
const SHADOW_OFFSET := Vector2(13, 16)  # the key light is up and to the left

const GROUND_SHADER := """
shader_type canvas_item;
// The ground tileset (art/terrain/make_ground.py): RGB colour, alpha = surface height.
uniform sampler2D grass_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D dry_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D dirt_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D forest_tex : repeat_enable, filter_linear_mipmap;
uniform sampler2D rock_tex : repeat_enable, filter_linear_mipmap;
// mask is per-cell: R = dirt path, G = forest floor (under trees), B = ground level / 2,
// A = 1 on cliff cells (0.5 on ramps).
uniform sampler2D mask : filter_linear, repeat_disable;
uniform sampler2D noise_tex : repeat_enable, filter_linear;  // seamless value noise, 0..1
uniform vec2 map_size;
uniform vec2 mask_texel;
uniform float tile_px = 320.0;  // world px one texture repeat covers

float noise(vec2 world, float scale) { return texture(noise_tex, world / scale).r; }

// Two lookups at different angles and scales, crossfaded by noise, so the repeat never lines up.
vec4 tex2(sampler2D t, vec2 world, float n) {
	vec2 a = world / tile_px;
	vec2 b = mat2(vec2(0.8, 0.6), vec2(-0.6, 0.8)) * world / (tile_px * 1.37) + vec2(0.31, 0.57);
	return mix(texture(t, a), texture(t, b), smoothstep(0.3, 0.7, n));
}

// Height blend: as t rises, b shows first where its surface is higher than a's (dirt between
// grass clumps, moss over soil) instead of a flat crossfade.
vec4 hblend(vec4 a, vec4 b, float t) {
	float ha = a.a + (1.0 - t) * 1.2;
	float hb = b.a + t * 1.2;
	float top = max(ha, hb) - 0.45;  // wide enough that edges are soft, not speckled
	float wa = max(ha - top, 0.0);
	float wb = max(hb - top, 0.0);
	return (a * wa + b * wb) / (wa + wb);
}

void fragment() {
	vec2 world = UV * map_size;
	float swap = noise(world, 700.0);
	vec4 grass = tex2(grass_tex, world, swap);
	vec4 dry = tex2(dry_tex, world, 1.0 - swap);
	vec4 dirt = tex2(dirt_tex, world, swap);
	vec4 floor_ = tex2(forest_tex, world, 1.0 - swap);
	// Blur the per-cell mask so paths and forest floor have rounded, organic edges.
	vec4 m = vec4(0.0);
	for (int y = -2; y <= 2; y++) {
		for (int x = -2; x <= 2; x++) {
			m += texture(mask, UV + vec2(float(x), float(y)) * mask_texel * 0.5);
		}
	}
	m /= 25.0;
	float n = noise(world, 1200.0) * 0.6 + noise(world, 300.0) * 0.4;
	// Lush grass with drier patches; forest floor under the trees; dirt along the paths.
	float dry_amt = smoothstep(0.5, 0.85, noise(world, 2600.0) * 0.75 + noise(world, 500.0) * 0.35);
	vec4 g = hblend(grass, dry, dry_amt);
	g = hblend(g, floor_, smoothstep(0.15, 0.75, m.g + (n - 0.5) * 0.4));
	vec4 col = hblend(g, dirt, smoothstep(0.28, 0.62, m.r + (n - 0.5) * 0.3));
	// Broad light and shade so the field isn't one flat colour; darker in the trees' shadow.
	float shade = (0.95 + 0.1 * noise(world, 1800.0)) * mix(1.0, 0.62, smoothstep(0.1, 0.9, m.g));

	// Levels: higher ground catches more light.
	float lv = m.b;
	shade *= 0.80 + 0.30 * lv;
	// Shadow cast by a cliff onto the ground below it (the key light is up and to the left).
	float lv_here = texture(mask, UV).b;
	float lv_ul = texture(mask, UV - vec2(0.55, 0.7) * mask_texel).b;
	float drop = clamp((lv_ul - lv_here) * 2.2, 0.0, 1.0);

	// Cliffs: where the cliff mask is set, rock faces. The level gradient says which way the
	// face looks; faces turned toward the camera show tall, vertically streaked rock.
	vec2 e = mask_texel * 0.8;
	vec2 grad = vec2(texture(mask, UV + vec2(e.x, 0.0)).b - texture(mask, UV - vec2(e.x, 0.0)).b,
			texture(mask, UV + vec2(0.0, e.y)).b - texture(mask, UV - vec2(0.0, e.y)).b);
	vec2 down = -grad / max(length(grad), 1e-4);
	// The cliff band covers its whole cell (read exactly, not filtered), with a ragged edge:
	// each lookup is nudged by noise, and five of them smooth it.
	vec2 cellf = UV / mask_texel;
	vec2 jit = vec2(noise(world, 55.0), noise(world.yx + vec2(91.0, 37.0), 55.0)) - 0.5;
	float c_raw = 0.0;
	for (int k = 0; k < 5; k++) {
		vec2 o = k == 0 ? vec2(0.0) : vec2(k == 1 ? 0.12 : (k == 2 ? -0.12 : 0.0), k == 3 ? 0.12 : (k == 4 ? -0.12 : 0.0));
		c_raw += clamp(texelFetch(mask, ivec2(floor(cellf + jit * 0.75 + o)), 0).a * 2.0 - 1.0, 0.0, 1.0);
	}
	float cl = smoothstep(0.1, 0.9, c_raw / 5.0);
	// A face turned toward the camera is tall: it hangs down over the top of the cell below.
	float c_up = 0.0;
	for (int k = 0; k < 3; k++) {
		vec2 o = vec2(float(k - 1) * 0.12, -0.45);
		c_up += clamp(texelFetch(mask, ivec2(floor(cellf + jit * 0.6 + o)), 0).a * 2.0 - 1.0, 0.0, 1.0);
	}
	float hang = smoothstep(0.1, 0.9, c_up / 3.0) * smoothstep(0.35, 0.85, -grad.y / max(length(grad), 1e-4));
	cl = max(cl, hang);
	// Faces turned toward the camera (lower ground to the south) show tall, bright, vertically
	// streaked rock, darkening toward their foot; faces turned away are seen from above as a
	// shadowed drop; side faces sit in between, lit from the left.
	float facing = max(down.y, 0.0);
	float away = max(-down.y, 0.0);
	vec2 ruv = vec2(world.x / 230.0, world.y / (230.0 * mix(1.0, 0.55, facing)));
	vec3 rk = texture(rock_tex, ruv).rgb * vec3(1.08, 1.0, 0.88);  // earthy, warmer than grey
	float lit = 0.6 + 0.3 * facing + 0.25 * max(-down.x, 0.0) - 0.28 * away;
	// How far down a camera-facing face we are: 0 at its top edge, 1 at its foot (the face runs
	// from the top of the cliff cell to HANG into the cell below).
	bool in_cliff = texelFetch(mask, ivec2(floor(cellf)), 0).a > 0.75;
	float face_t = clamp((fract(cellf.y) + (in_cliff ? 0.0 : 1.0)) / 1.45, 0.0, 1.0);
	float face_shade = mix(1.1, 0.5, face_t) * (1.0 - 0.5 * smoothstep(0.82, 1.0, face_t));
	vec3 cliff_col = rk * lit * mix(1.0, face_shade, facing);
	// A light lip along the top edge of every cliff.
	float above = clamp(texture(mask, UV - down * mask_texel * 0.55).a * 2.0 - 1.0, 0.0, 1.0);
	float lip = smoothstep(0.1, 0.4, cl) * (1.0 - smoothstep(0.4, 0.85, cl)) * (1.0 - above);
	// Low ground under a cliff lies in its shade: darker the closer it is.
	float low_side = clamp((lv - lv_here) * 5.0, 0.0, 1.0);
	float near_cliff = smoothstep(0.0, 0.35, m.a);
	vec3 ground_col = col.rgb * shade * (1.0 - 0.4 * drop * (1.0 - cl)) * (1.0 - 0.3 * near_cliff * low_side * (1.0 - cl));
	vec3 out_col = mix(ground_col, cliff_col, cl) * (1.0 + 0.35 * lip * (1.0 - away));
	COLOR = vec4(out_col, 1.0);
}
"""

var terrain
var map_size: Vector2
var _sheet: ImageTexture  # every prop in one picture
var _cells := {}          # prop texture -> where it is in the sheet


func setup(t, size: Vector2) -> void:
	terrain = t
	map_size = size


func _ready() -> void:
	var n: int = terrain.SIZE
	var mask := Image.create(n, n, false, Image.FORMAT_RGBA8)
	for y in n:
		for x in n:
			var c := Vector2i(x, y)
			var edge := 1.0 if terrain.is_cliff_cell(c) else (0.5 if terrain.is_ramp_cell(c) else 0.0)
			mask.set_pixel(x, y, Color(1.0 if terrain.is_path_cell(c) else 0.0, 1.0 if terrain.is_wall_cell(c) else 0.0,
					terrain.level_of(c) * 0.5, edge))
	var ground := Node2D.new()
	ground.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	var mat := ShaderMaterial.new()
	mat.shader = Shader.new()
	mat.shader.code = GROUND_SHADER
	mat.set_shader_parameter("grass_tex", GRASS)
	mat.set_shader_parameter("dry_tex", GRASS_DRY)
	mat.set_shader_parameter("dirt_tex", DIRT)
	mat.set_shader_parameter("forest_tex", FOREST_FLOOR)
	mat.set_shader_parameter("rock_tex", ROCK)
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

	_make_sheet()
	var trees := Node2D.new()
	trees.draw.connect(_draw_trees.bind(trees))
	add_child(trees)


## Puts every prop in one picture. Drawn from their own textures, neighbours nearly always differ and
## each of the couple of thousand props is a draw call of its own; from one sheet they all go together.
func _make_sheet() -> void:
	var props: Array = TREES + PINES + AUTUMN + CLUTTER
	var side := PROP_PX * SHEET_COLS  # (a power of two, so the mipmaps of neighbours don't mix)
	assert(props.size() <= SHEET_COLS * SHEET_COLS)
	var sheet := Image.create(side, side, false, Image.FORMAT_RGBA8)
	for i in props.size():
		var img: Image = props[i].get_image()
		if img.is_compressed():
			img.decompress()
		img.clear_mipmaps()
		img.convert(Image.FORMAT_RGBA8)
		var at := Vector2i(i % SHEET_COLS, i / SHEET_COLS) * PROP_PX
		sheet.blit_rect(img, Rect2i(0, 0, PROP_PX, PROP_PX), at)
		_cells[props[i]] = Rect2(at, Vector2(PROP_PX, PROP_PX))
	sheet.generate_mipmaps()
	_sheet = ImageTexture.create_from_image(sheet)


func _draw_trees(canvas: Node2D) -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 20261208  # same forest every game
	var placed := []  # [texture, base position, scale, tint (white if left out)]

	for y in terrain.SIZE:
		for x in terrain.SIZE:
			var c := Vector2i(x, y)
			var center: Vector2 = terrain.cell_center(c)
			if terrain.is_wall_cell(c):
				var roll := rng.randf()
				var kinds: Array = AUTUMN if roll < 0.06 else (PINES if roll < 0.26 else TREES)
				# The canopy sits above the base, so the base goes a little below the cell centre.
				var size: float = rng.randf_range(1.2, 1.5) * terrain.CELL / 40.0  # canopies overlap their neighbours: dense forest
				var base := center + Vector2(rng.randf_range(-6, 6), 24.0 * size + rng.randf_range(-5, 5))
				placed.append([kinds[rng.randi() % kinds.size()], base, size, TREE_TINT])
			elif terrain.is_cliff_cell(c):
				if rng.randf() < 0.3:  # boulders tumbled along the cliffs
					var tex: Texture2D = CLUTTER[rng.randi() % 3]
					var base := center + Vector2(rng.randf_range(-12, 12), rng.randf_range(-8, 14))
					placed.append([tex, base, rng.randf_range(0.55, 0.9)])
			elif terrain.is_ramp_cell(c) or terrain.is_wet(center) or terrain.is_tall(center):
				pass
			elif not terrain.is_path_cell(c) and rng.randf() < CLUTTER_CHANCE * pow(terrain.CELL / 40.0, 2.0):
				var tex: Texture2D = CLUTTER[rng.randi() % CLUTTER.size()]
				var base := center + Vector2(rng.randf_range(-14, 14), rng.randf_range(-14, 14))
				placed.append([tex, base, rng.randf_range(0.4, 0.55), CLUTTER_TINT])

	# Shadows on the ground first, then the props from the top of the map down, so nearer ones
	# overlap those behind.
	for t in placed:
		_draw_prop(canvas, t[0], t[1] + SHADOW_OFFSET * t[2], t[2], Color(0, 0.02, 0, 0.32))
	placed.sort_custom(func(a, b): return a[1].y < b[1].y)
	for t in placed:
		_draw_prop(canvas, t[0], t[1], t[2], t[3] if t.size() > 3 else Color.WHITE)
	canvas.draw_rect(Rect2(Vector2.ZERO, map_size), Color(0.05, 0.1, 0.05), false, 6.0)


func _draw_prop(canvas: Node2D, tex: Texture2D, base: Vector2, scale: float, modulate: Color) -> void:
	var size := Vector2.ONE * PROP_WORLD * scale
	canvas.draw_texture_rect_region(_sheet, Rect2(base - size * PROP_ANCHOR, size), _cells[tex], modulate)
