# Test and film scripts

Run them from the project's folder. `godot` is the console build of Godot 4.8; keep the sound off. Frames are saved as
`battle_0001.jpg` and so on, into a folder that must already exist.

| Script | What it does |
| --- | --- |
| `match.gd` | Two computer players. `godot --headless --audio-driver Dummy --fixed-fps 20 --path . -s tools/film/match.gd -- --autotest=240 --race=human,abyssal` |
| `fight.gd` | Who wins, three times each. `godot --headless --audio-driver Dummy --fixed-fps 60 --path . -s tools/film/fight.gd -- --exp=none archer:10:swordsman:8` |
| `one.gd` | Films one Swordsman against another. Set `GO=30 TAIL=60 K=420`; `LOG=1` prints which picture is up on every frame. `godot --audio-driver Dummy --fixed-fps 30 --disable-vsync --resolution 1280x720 --path . -s tools/film/one.gd -- --exp=none OUTDIR "label"` |
| `battle.gd` | Films 14 against 14, `--resolution 800x640`; `DIR=v` for up and down. A third argument, a folder of old pictures, films it with those |
| `join.gd` | Two films side by side. Run it four times, with 0, 1, 2 and 3: `godot --headless --path . -s tools/film/join.gd -- OLD NEW OUT 0` |
| `encode.py` | Frames to video. `blender -b --python tools/film/encode.py -- FRAMES out.mp4 30` |
| `bars.gd` | A picture of health bars. Set `S` (folder), `OUT`, `W`, `H`, `IDS=worker,archer,...` |
| `windups.gd` | How many blows land with no wind-up drawn: `--headless ... --fixed-fps 60 -s tools/film/windups.gd -- --exp=none swordsman 14` |
| `follow.gd` | A target steps back mid-swing: is it still hit? `OLD=1` turns the rule off: `--headless ... --fixed-fps 60 -s tools/film/follow.gd -- --exp=none swordsman` |
| `stutter.gd` | An Archer standing, stutter stepping, shooting cold, and changing targets: time between arrows, how far he runs, how long he stands: `--headless ... --fixed-fps 60 -s tools/film/stutter.gd -- --exp=none`. `RUN=0.65` is how long after a shot he's told to attack again |
| `archer.gd` | Films the Archer: his shot, at half speed, stutter stepping, and a fight at the match's zoom: `... --fixed-fps 30 --disable-vsync --resolution 1280x720 --path . -s tools/film/archer.gd -- --exp=none OUTDIR` |
| `movie.py` | A film with the game's sound in it: run `archer.gd` with `MOVIE=1` and `--write-movie out.avi`, then `blender -b --python tools/film/movie.py -- out.avi out.mp4 32` |
| `cost.gd` | Milliseconds a frame with 240 wounded units; `ALT=1` holds Alt down |
| `poses.py` | A sheet of poses without drawing everything. `blender -b --python tools/film/poses.py -- out.png attack_pose,chop_pose 0,3,6 [up]` |
| `sheet.gd` | Lays frames of a film out in one picture: `-- DIR out.png first step count columns x y w h` |
| `crop.gd` | Enlarges part of a picture: `-- in.png out.png x y w h times` |

To compare with an older version, copy the project elsewhere, put the old `.gd` files in the copy, and film both.
