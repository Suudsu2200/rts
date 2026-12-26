extends SceneTree
# contact sheet of film frames: dir out first step count cols x y w h
func _initialize():
	var a := OS.get_cmdline_user_args(); var c := int(a[5]); var n := int(a[4]); var r := Rect2i(int(a[6]), int(a[7]), int(a[8]), int(a[9]))
	var out := Image.create(c * r.size.x, ceili(float(n) / c) * r.size.y, false, Image.FORMAT_RGB8)
	for i in n:
		var im := Image.load_from_file("%s/battle_%04d.jpg" % [a[0], int(a[2]) + i * int(a[3])]); im.convert(Image.FORMAT_RGB8)
		out.blit_rect(im, r, Vector2i(i % c * r.size.x, i / c * r.size.y))
	out.save_png(a[1]); quit()
