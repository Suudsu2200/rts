extends SceneTree
## After rendering boulder_roll with art/blender/golem.py: takes the purple light out of its cracks and puts it, white, on
## boulder_roll_team.png, so the game can draw it in its owner's colour. Run once on a fresh render:
##   godot --headless --path . -s res://art/split_boulder.gd -- <the render> <boulder_roll.png> <boulder_roll_team.png>


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	var stone := Image.load_from_file(args[0])
	stone.convert(Image.FORMAT_RGBA8)
	var light := Image.create(stone.get_width(), stone.get_height(), false, Image.FORMAT_RGBA8)
	var lit := 0
	for y in stone.get_height():
		for x in stone.get_width():
			var p := stone.get_pixel(x, y)
			if p.a <= 0.0:
				continue
			var k := smoothstep(0.2, 0.36, p.s) if p.h > 0.67 and p.h < 0.9 else 0.0
			var grey := p.get_luminance()
			stone.set_pixel(x, y, Color(lerpf(p.r, grey, 0.75), lerpf(p.g, grey, 0.75), lerpf(p.b, grey, 0.75), p.a).lerp(Color(p.v * 0.6, p.v * 0.6, p.v * 0.6, p.a), k))
			if k > 0.0:
				light.set_pixel(x, y, Color(1.0, 1.0, 1.0, p.a * k * clampf(p.v * 1.2, 0.0, 1.0)))
				lit += 1
	print("SPLIT ", stone.save_png(args[1]), " ", light.save_png(args[2]), " lit ", lit)
	quit()
