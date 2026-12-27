# Handover: picking this up on another computer

For whoever (or whichever Claude session) carries on. Written 26 December 2026, branch `salamander-to-abyssals`.

## Setting up

1. Install Git, Godot 4.8 (standard build) and Blender 5.3.
2. Clone the repository and check out `salamander-to-abyssals`.
3. Open the project in Godot once and let it import; the first time takes several minutes. Then press F5.

Not in the repository: the before/after videos and two comparison pages (95 MB). They stayed on the first computer.

## What's being worked on

Making the basic units feel good: smooth, responsive, clear to use. **No new mechanics, abilities, upgrades or stat
changes for them** unless asked for. The Swordsman is the one being perfected; the others come after.

Decided, and not to be undone without asking:

- **Swordsman**: strong white flash when hit (0.7); plain steel shoulders, no team colour on them; a cape of one tone; a
  bigger-than-life shield with a slim silver trim (gold for the Tower Shield), carried at his side and opening as he
  swings; bodies drain to grey (not the White Hart's). Three blows in turn, each starting where the last one ended: a cut, a
  backhand, an overhead chop; only after the chop does he come back to his guard.
- **Archer**: can stutter step, but only part of the way. He stands and draws for 0.3 s before every arrow (`draw` in
  `unit_types.gd`, the rule in `unit.gd`), and stays put for 0.2 s after it (`hold_after`),
  so that the arrow leaving is the cue to move: he covers about 40 px between shots.
  An arrow a second for 9 damage (it was one every 0.65 s for 6). He has the Swordsman's dark outline (`rim`). He hauls the
  string back past his ear, elbow behind his back, and holds it there 0.2 s. Silver bracers, so his arms show; a paler bow, bigger than life.
- **Health bars** (`health_bars.gd`): only over what's selected, or everybody while Alt is held. All one size, slim,
  whole blocks only, laid out in whole pixels of the screen.
- **Crowds**: a fighter who has planted himself is never shoved; the back rank stays as it is; vertical distance counts
  for a little more than it looks (`TALL` in `unit.gd`), so men above and below each other don't overlap.
- A hand-to-hand blow once begun is finished, and lands even if the target has stepped back up to 30 px (`swinging` in `unit.gd`);
  an order from the player still breaks it off at once.
- Units turn at a limited speed (`TURN`), and legs follow the speed they're really going.
- Ground effects small and low in contrast. The Tempest keeps its side-to-side sweep and has no arm.
- StarCraft II's Zealots and Warcraft III's Footman are yardsticks for clarity, not things to copy.

Waiting for a decision: what to do with the Bestiary;
the Slaver's design; verdicts on the six experiments in `docs/experiments.md`. The Outrider, Stone Saint and Lodestone
are shelved (`SHELF` in `experiments.gd`).

## Where things are

- `unit_types.gd`: every unit's numbers and pictures. `unit.gd`: moving and fighting. `main.gd`: the match itself.
- `unit_feel.gd`: how each unit looks and sounds as it fights: which frame when (`before`, `after`), and for the
  Swordsman how his blows run together (`_run_together`, `COIL`).
- `art/blender/swordsman.py`: draws him. His blows are tables of poses (`CUT`, `BACKHAND`, `CHOP`).

## Drawing

    blender -b --python-exit-code 1 --python art/blender/swordsman.py -- --only attack2 [--upgraded]

`--only` takes still, walk, attack, attack2, attack3, death or kneel. On a 4 GB graphics card three at once was the most
that paid (about 4 minutes each); a bigger card should take more. Then import, or the game shows the old pictures:

    godot --headless --audio-driver Dummy --path . --import

A new sheet's `.import` file should have the same `[params]` as `swordsman_attack.png.import` (compressed, mipmaps).

## Testing and filming

Always with the sound off (`--audio-driver Dummy`). The scripts are in `tools/film`; its README says what each does.
After any change to the code, run at least two matches and look for `SCRIPT ERROR`.
