Runs the game's own scripts outside Godot and films them, for checking units when there's no Godot to hand.

- `gdc.py` turns GDScript into Python; `gdlib.py` and `gdview.py` stand in for the engine and its drawing.
- `stage.py` puts the real `main.gd` on a flat field; `units.py` walks each unit on, has it fight, and kills it.
- `names.py` finds names no script defines; `infer.py` finds `:=` whose type Godot can't work out.

It isn't Godot: terrain, interface, networking and speed aren't tested. Paths are those of the machine it was written on.
