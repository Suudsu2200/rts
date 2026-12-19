extends RefCounted
## Tile-based terrain. Walls are solid cells that units path around.
##
## The layout is described once for one eighth of the map (one quadrant, above its
## diagonal) and mirrored across both map axes and the quadrant diagonal, so every
## base sees exactly the same terrain.

const CELL := 40.0
const SIZE := 80  # cells per side (80 * 40 = 3200, the map size)
const HALF := 40

var solid := PackedByteArray()
var path := PackedByteArray()  # walkable cells drawn as dirt paths (visual only)
var block := PackedByteArray()  # cells covered by buildings and mineral fields
var astar := AStarGrid2D.new()


func _init() -> void:
	solid.resize(SIZE * SIZE)
	path.resize(SIZE * SIZE)
	block.resize(SIZE * SIZE)
	for y in SIZE:
		for x in SIZE:
			var qx := x if x < HALF else SIZE - 1 - x
			var qy := y if y < HALF else SIZE - 1 - y
			solid[y * SIZE + x] = 1 if _eighth_solid(mini(qx, qy), maxi(qx, qy)) else 0
			path[y * SIZE + x] = 1 if _eighth_path(mini(qx, qy), maxi(qx, qy)) else 0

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


## Layout rules for the top-left quadrant, upper triangle only (r <= c).
## r = distance in cells from the nearer map edge, c = from the farther one.
## The base sits around cell (7, 7); the map centre is at (40, 40).
func _eighth_solid(r: int, c: int) -> bool:
	var to_center := Vector2(c + 0.5, r + 0.5).distance_to(Vector2(HALF, HALF))
	if to_center < 2.5:
		return true   # centre pillar: forces fights in the middle to flank around it
	if to_center < 10.0:
		return false  # open centre plaza
	if r < 14 and c < 14:
		return false  # open base area
	if r <= 5:
		return false  # wide outer lane along the map edge
	var diag := c - r
	if diag <= 3:
		return false  # wide middle lane, base to centre

	# Two short walls between the outer lane and the jungle, open in the middle.
	if r <= 7 and ((c >= 16 and c <= 21) or (c >= 29 and c <= 34)):
		return true
	# Two short walls along the middle lane, open in the middle.
	if (diag == 5 or diag == 6) and ((r >= 13 and r <= 17) or (r >= 24 and r <= 28)):
		return true
	# Jungle rocks.
	if r >= 12 and r <= 14 and c >= 22 and c <= 25:
		return true
	if r >= 19 and r <= 21 and c >= 31 and c <= 33:
		return true
	# Short ridge segments on the quadrant boundary between neighbouring jungles.
	if c >= 38 and ((r >= 12 and r <= 16) or (r >= 23 and r <= 26)):
		return true
	return false


## Where dirt paths are drawn: the middle of each lane, the base clearings and the centre.
func _eighth_path(r: int, c: int) -> bool:
	var p := Vector2(c + 0.5, r + 0.5)
	if p.distance_to(Vector2(HALF, HALF)) < 7.5:
		return true
	if p.distance_to(Vector2(7, 7)) < 5.0:
		return true
	if r >= 2 and r <= 3:
		return true
	return c - r <= 1


func is_path_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return false
	return path[c.y * SIZE + c.x] == 1 and solid[c.y * SIZE + c.x] == 0


func cell_of(p: Vector2) -> Vector2i:
	return Vector2i(floori(p.x / CELL), floori(p.y / CELL))


func cell_center(c: Vector2i) -> Vector2:
	return (Vector2(c) + Vector2(0.5, 0.5)) * CELL


## Forest only (the map's fixed walls).
func is_wall_cell(c: Vector2i) -> bool:
	if c.x < 0 or c.y < 0 or c.x >= SIZE or c.y >= SIZE:
		return true
	return solid[c.y * SIZE + c.x] == 1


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
	var side := d.orthogonal() / length * margin
	var steps := ceili(length / (CELL * 0.25))
	for i in steps + 1:
		var p := a + d * (float(i) / steps)
		if _blocked_at(p, walls_only):
			return false
		if margin > 0.0 and (_blocked_at(p + side, walls_only) or _blocked_at(p - side, walls_only)):
			return false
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


func to_ascii() -> String:
	var s := ""
	for y in SIZE:
		for x in SIZE:
			s += "#" if solid[y * SIZE + x] else "."
		s += "\n"
	return s
