extends RefCounted
## Tile-based terrain with three ground levels, StarCraft style. Forest and cliffs are solid
## cells that units path around; the only ways between levels are ramps.
##
## The layout is described once for the top-left quadrant and mirrored across both map axes,
## so the four corners are identical (the two players start in opposite corners).
##
## The layout is drawn on a coarse design grid (DESIGN-pixel cells, 80 per side) and sampled
## onto the finer play grid (CELL-pixel cells), so the map keeps its shape whatever the cell size.
##
## Each quadrant has (design cells, corner at 0,0, map centre at 40,40):
##   - a main base on high ground (level 2) in the corner, ringed by cliffs, with one narrow
##     ramp down to
##   - a natural expansion on a middle level (level 1) beside it, with one wide ramp down to
##   - the low ground (level 0): lanes, forest clumps, the centre plaza, and a third base
##     under the main's cliff.
## Units can't see up a level (main.gd's fog) and can't shoot up without vision there.

const CELL := 32.0
const SIZE := 100  # cells per side (100 * 32 = 3200, the map size)
const HALF := 50
const DESIGN := 40.0  # pixels per design cell
const DSIZE := 80     # design cells per side
const DHALF := 40

## Base sites in the top-left quadrant: [Command Center centre (design cell), direction of its
## minerals (toward that corner of the base), kind].
const QUAD_BASES := [
	[Vector2i(7, 7), Vector2i(-1, -1), "main"],
	[Vector2i(24, 7), Vector2i(1, -1), "natural"],
	[Vector2i(7, 25), Vector2i(-1, 1), "third"],
]
const MAIN_RAMP := [Vector2i(15, 8), Vector2i(15, 9)]                         # high -> middle
const NATURAL_RAMP := [Vector2i(22, 16), Vector2i(23, 16), Vector2i(24, 16)]  # middle -> low

var solid := PackedByteArray()   # blocks movement: forest or cliff
var forest := PackedByteArray()  # trees (also block shots)
var cliff := PackedByteArray()   # cliff faces between levels (shots fly over them)
var ramp := PackedByteArray()    # walkable slopes between levels
var level := PackedByteArray()   # ground level a unit stands on (ramps count as the lower one)
var path := PackedByteArray()    # walkable cells drawn as dirt paths (visual only)
var block := PackedByteArray()   # cells covered by buildings and mineral fields
var tall := PackedByteArray()    # tall grass, and the river (wilds.gd; both empty when they're switched off)
var wet := PackedByteArray()
var astar := AStarGrid2D.new()


func _init() -> void:
	var n := SIZE * SIZE
	for a in [solid, forest, cliff, ramp, level, path, block]:
		a.resize(n)
	var raw := PackedByteArray()
	raw.resize(n)
	for y in SIZE:
		for x in SIZE:
			var q := _quad(design_cell(Vector2i(x, y)))
			var i := y * SIZE + x
			raw[i] = _quad_level(q.x, q.y)
			ramp[i] = 1 if q in MAIN_RAMP or q in NATURAL_RAMP else 0
			forest[i] = 1 if raw[i] == 0 and _quad_forest(q.x, q.y) else 0
			path[i] = 1 if _quad_path(q.x, q.y) else 0
	# A cell on higher ground next to lower ground is a cliff, unless it's a ramp.
	for y in SIZE:
		for x in SIZE:
			var i := y * SIZE + x
			level[i] = raw[i]
			if ramp[i]:
				level[i] = raw[i] - 1
				continue
			if raw[i] == 0:
				continue
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					var nx := x + dx
					var ny := y + dy
					if nx >= 0 and ny >= 0 and nx < SIZE and ny < SIZE and raw[ny * SIZE + nx] < raw[i]:
						cliff[i] = 1
	for i in n:
		solid[i] = 1 if forest[i] or cliff[i] else 0
	_solid_or_block = solid.duplicate()
	near_solid = PackedByteArray()
	_update_near_solid(Rect2i(0, 0, SIZE, SIZE))

	astar.region = Rect2i(0, 0, SIZE, SIZE)
	astar.cell_size = Vector2(CELL, CELL)
	astar.offset = Vector2(CELL, CELL) * 0.5  # path points are cell centres
	astar.diagonal_mode = AStarGrid2D.DIAGONAL_MODE_ONLY_IF_NO_OBSTACLES
	astar.default_compute_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.default_estimate_heuristic = AStarGrid2D.HEURISTIC_OCTILE
	astar.update()
	for y in SIZE:
		for x in SIZE:
			if solid[y * SIZE + x]:
				astar.set_point_solid(Vector2i(x, y))


## The design cell a play cell's centre falls in.
static func design_cell(c: Vector2i) -> Vector2i:
	return Vector2i(floori((c.x + 0.5) * CELL / DESIGN), floori((c.y + 0.5) * CELL / DESIGN))


## The play cell holding a design cell's centre.
static func play_cell(d: Vector2i) -> Vector2i:
	return Vector2i(floori((d.x + 0.5) * DESIGN / CELL), floori((d.y + 0.5) * DESIGN / CELL))


## The same design cell in the top-left quadrant (the map is mirrored across both axes).
static func _quad(c: Vector2i) -> Vector2i:
	return Vector2i(c.x if c.x < DHALF else DSIZE - 1 - c.x, c.y if c.y < DHALF else DSIZE - 1 - c.y)


## Every base site on the map: [{center, dir, kind}], the quadrant's sites mirrored into all four.
static func base_sites() -> Array:
	var out := []
	for flip in [Vector2i(1, 1), Vector2i(-1, 1), Vector2i(1, -1), Vector2i(-1, -1)]:
		for b in QUAD_BASES:
			var c: Vector2i = b[0]
			var d: Vector2i = b[1]
			if flip.x < 0:
				c.x = DSIZE - 1 - c.x
			if flip.y < 0:
				c.y = DSIZE - 1 - c.y
			out.append({"center": play_cell(c), "dir": Vector2i(d.x * flip.x, d.y * flip.y), "kind": b[2]})
	return out


## Ground level of a quadrant cell before cliffs are cut.
func _quad_level(x: int, y: int) -> int:
	if x <= 15 and y <= 15 and x + y <= 26:
		return 2  # the main's plateau
	if x >= 16 and x <= 31 and y <= 16:
		return 1  # the natural's shelf
	return 0


## Forest on the low ground (quadrant cells).
func _quad_forest(x: int, y: int) -> bool:
	var to_center := Vector2(x + 0.5, y + 0.5).distance_to(Vector2(DHALF, DHALF))
	if to_center < 2.5:
		return true   # centre pillar: fights in the middle flank around it
	if x >= 32 and y <= 11:
		return true   # woods between neighbouring naturals
	if x <= 9 and y >= 35:
		return true   # woods between neighbouring thirds
	if x >= 12 and x <= 15 and y >= 12 and y <= 16:
		return true   # the nook between the main's and the natural's cliffs
	if x >= 26 and x <= 29 and y >= 23 and y <= 26:
		return true   # jungle clumps to fight around
	if x >= 17 and x <= 20 and y >= 31 and y <= 34:
		return true
	if x >= 33 and x <= 35 and y >= 20 and y <= 23:
		return true
	if x >= 21 and x <= 23 and y >= 37:
		return true   # a stand of trees splitting the lanes along the map edges
	return false


## Where dirt paths are drawn: the base clearings, the ramps and the roads between them.
func _quad_path(x: int, y: int) -> bool:
	var p := Vector2(x + 0.5, y + 0.5)
	if p.distance_to(Vector2(DHALF, DHALF)) < 7.5:
		return true
	for b in QUAD_BASES:
		if p.distance_to(Vector2(b[0]) + Vector2(0.5, 0.5)) < 4.5:
			return true
	var roads := [
		[Vector2(8.5, 8.5), Vector2(17.5, 9.0)], [Vector2(17.5, 9.0), Vector2(23.5, 9.5)],  # main to natural
		[Vector2(23.5, 9.5), Vector2(23.5, 18.0)], [Vector2(23.5, 18.0), Vector2(31.0, 31.0)],
		[Vector2(31.0, 31.0), Vector2(40.0, 40.0)],                                         # natural to centre
		[Vector2(9.0, 25.5), Vector2(22.0, 28.5)], [Vector2(22.0, 28.5), Vector2(31.0, 31.0)],  # third
		[Vector2(7.5, 27.0), Vector2(7.5, 40.0)], [Vector2(36.0, 13.0), Vector2(40.0, 13.0)],
	]
	for r in roads:
		if Geometry2D.get_closest_point_to_segment(p, r[0], r[1]).distance_to(p) < 1.2:
			return true
	return false


func is_path_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return false
	return path[c.y * SIZE + c.x] == 1 and solid[c.y * SIZE + c.x] == 0


func is_tall(p: Vector2) -> bool:
	return not tall.is_empty() and tall[clampi(int(p.y / CELL), 0, SIZE - 1) * SIZE + clampi(int(p.x / CELL), 0, SIZE - 1)] == 1


func is_wet(p: Vector2) -> bool:
	return not wet.is_empty() and wet[clampi(int(p.y / CELL), 0, SIZE - 1) * SIZE + clampi(int(p.x / CELL), 0, SIZE - 1)] == 1


func cell_of(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / CELL), floori(p.y / CELL))


func cell_center(c: Vector2i) -> Vector2:
	return (Vector2(c) + Vector2(0.5, 0.5)) * CELL


## Forest only: trees, which block shots (cliffs don't).
func is_wall_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return true
	return forest[c.y * SIZE + c.x] == 1


func is_cliff_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return false
	return cliff[c.y * SIZE + c.x] == 1


func is_ramp_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return false
	return ramp[c.y * SIZE + c.x] == 1


## Ground level of a cell: 0 low, 1 middle, 2 high (a ramp counts as its lower end).
func level_of(c: Vector2i) -> int:
	c = c.clamp(Vector2i.ZERO, Vector2i.ONE * (SIZE - 1))
	return level[c.y * SIZE + c.x]


func level_at(p: Vector2) -> int:
	return level_of(cell_of(p))


## Blocks movement: forest, buildings or minerals.
func is_solid_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return true
	return solid[c.y * SIZE + c.x] == 1 or block[c.y * SIZE + c.x] == 1


func is_solid_at(p: Vector2) -> bool:
	return is_solid_cell(cell_of(p))


## Marks a rectangle of cells as covered (a building or mineral field) or clears it again.
func set_blocked(rect: Rect2i, on: bool) -> void:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			if x < 0 or y < 0 or x >= SIZE or y >= SIZE:
				continue
			block[y * SIZE + x] = 1 if on else 0
			astar.set_point_solid(Vector2i(x, y), on or solid[y * SIZE + x] == 1)
			_solid_or_block[y * SIZE + x] = 1 if on or solid[y * SIZE + x] == 1 else 0
	_update_near_solid(rect.grow(1))


## near_solid[i] is 1 where the cell or any of its eight neighbours is solid (forest, cliff,
## building, mineral): only units in those cells can need pushing out of a wall.
var near_solid := PackedByteArray()
var _solid_or_block := PackedByteArray()  # solid or block: what has_los can't see through


func _update_near_solid(rect: Rect2i) -> void:
	if near_solid.size() != SIZE * SIZE:
		near_solid.resize(SIZE * SIZE)
		rect = Rect2i(0, 0, SIZE, SIZE)
	for y in range(maxi(rect.position.y, 0), mini(rect.end.y, SIZE)):
		for x in range(maxi(rect.position.x, 0), mini(rect.end.x, SIZE)):
			var near := 0
			for dy in range(-1, 2):
				for dx in range(-1, 2):
					if is_solid_cell(Vector2i(x + dx, y + dy)):
						near = 1
			near_solid[y * SIZE + x] = near


## True if every cell of the rectangle is open ground (no forest, building or mineral).
func is_area_free(rect: Rect2i) -> bool:
	for y in range(rect.position.y, rect.end.y):
		for x in range(rect.position.x, rect.end.x):
			if is_solid_cell(Vector2i(x, y)):
				return false
	return true


## True if the straight segment a->b stays clear of walls, widened by margin on each side.
## walls_only: ignore buildings and minerals (shots fly over them; walking doesn't).
func has_los(a: Vector2, b: Vector2, margin := 0.0, walls_only := false) -> bool:
	var d := b - a
	var length := d.length()
	if length < 1.0:
		return not _blocked_at(b, walls_only)
	# Samples every quarter cell along the line (and along both edges of a `margin`-wide band),
	# reading the map arrays directly: this runs a lot (every unit finding its way or taking a shot).
	var grid: PackedByteArray = forest if walls_only else _solid_or_block
	var side := d.orthogonal() / length * margin
	var steps := ceili(length / (CELL * 0.25))
	var step := d / steps
	var lanes: Array = [Vector2.ZERO] if margin <= 0.0 else [Vector2.ZERO, side, -side]
	for off in lanes:
		var p: Vector2 = a + off
		for i in steps + 1:
			var cx := floori(p.x / CELL)
			var cy := floori(p.y / CELL)
			if cx < 0 or cy < 0 or cx >= SIZE or cy >= SIZE or grid[cy * SIZE + cx] == 1:
				return false
			p += step
	return true


func _blocked_at(p: Vector2, walls_only: bool) -> bool:
	return is_wall_cell(cell_of(p)) if walls_only else is_solid_at(p)


## Closest walkable point to p (p itself if it's already walkable).
func nearest_open(p: Vector2) -> Vector2:
	p = p.clamp(Vector2.ONE, Vector2.ONE * (SIZE * CELL - 1))  # off-map targets (e.g. a guard's spot by the edge)
	if not is_solid_at(p):
		return p
	var c := cell_of(p)
	for ring in range(1, 12):
		var best := Vector2.INF
		for dy in range(-ring, ring + 1):
			for dx in range(-ring, ring + 1):
				if maxi(absi(dx), absi(dy)) != ring:
					continue
				var cc := c + Vector2i(dx, dy)
				if not is_solid_cell(cc):
					var center := cell_center(cc)
					if best == Vector2.INF or center.distance_squared_to(p) < best.distance_squared_to(p):
						best = center
		if best != Vector2.INF:
			return best
	return p


## Waypoints from one point to another around walls (ends as close as it can get).
func find_path(from: Vector2, to: Vector2) -> PackedVector2Array:
	var dest := nearest_open(to)
	var path := astar.get_point_path(cell_of(nearest_open(from)), cell_of(dest), true)
	if path.size() > 0:
		path[path.size() - 1] = dest
	return path


## Pushes a circle out of any wall cells it overlaps.
func push_out(pos: Vector2, radius: float) -> Vector2:
	var c := cell_of(pos)
	if c.x > 0 and c.y > 0 and c.x < SIZE - 1 and c.y < SIZE - 1 and near_solid[c.y * SIZE + c.x] == 0:
		return pos  # no wall in this cell or round it: nothing to push out of
	if is_solid_cell(c):
		return nearest_open(pos)
	for dy in range(-1, 2):
		for dx in range(-1, 2):
			var cc := c + Vector2i(dx, dy)
			if not is_solid_cell(cc):
				continue
			var lo := Vector2(cc) * CELL
			var closest := pos.clamp(lo, lo + Vector2(CELL, CELL))
			var d := pos - closest
			var dist := d.length()
			if dist < radius and dist > 0.001:
				pos += d / dist * (radius - dist)
	return pos


## The map as text: T forest, # cliff, / ramp, otherwise the level (0, 1, 2).
func to_ascii() -> String:
	var s := ""
	for y in SIZE:
		for x in SIZE:
			var i := y * SIZE + x
			s += "T" if forest[i] else ("#" if cliff[i] else ("/" if ramp[i] else str(level[i])))
		s += "\n"
	return s
