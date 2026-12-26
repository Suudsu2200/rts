extends SceneTree
func _initialize():
	var a := OS.get_cmdline_user_args(); var im := Image.load_from_file(a[0]); var r := Rect2i(int(a[2]), int(a[3]), int(a[4]), int(a[5]))
	im = im.get_region(r); im.resize(r.size.x * int(a[6]), r.size.y * int(a[6]), Image.INTERPOLATE_NEAREST); im.save_png(a[1]); quit()
