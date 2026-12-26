extends SceneTree
# Two films side by side, one quarter of the frames each run. args: old-dir new-dir out-dir part(0..3). Frames: battle_0001.jpg...
func _initialize():
	var a := OS.get_cmdline_user_args(); var part := int(a[3])
	var n := [DirAccess.get_files_at(a[0]).size(), DirAccess.get_files_at(a[1]).size()]
	for k in range(1 + part, maxi(n[0], n[1]) + 1, 4):
		var im: Image
		for v in 2:
			var f := Image.load_from_file("%s/battle_%04d.jpg" % [a[v], mini(k, n[v])]); f.convert(Image.FORMAT_RGB8)
			if v == 0: im = Image.create(f.get_width() * 2 + 8, f.get_height(), false, Image.FORMAT_RGB8)
			im.blit_rect(f, Rect2i(Vector2i.ZERO, f.get_size()), Vector2i(v * (f.get_width() + 8), 0))
		im.save_jpg("%s/battle_%04d.jpg" % [a[2], k], 0.93)
	quit()
