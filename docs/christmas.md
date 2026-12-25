# Christmas Day

Everything below is on the branch **`christmas`** (it starts from `overnight`; `master` hasn't been touched), one commit
for each change. **None of it has been run in Godot**: there's no Godot on the machine I work on. The code has been
through a syntax check and read over by hand, and the films are drawn from the game's own art and timings by a script of
mine that copies its effects.

**To try it all at once: branch `try-me`.** That's `christmas` with `texture-memory` and `calm-terrain` merged in.

## Changes to the rules

There's one, and it's the one you asked for.

| Change | Commit | What it does |
|---|---|---|
| **Bulwark Bear** (Bestiary, 225, 4 supply) | `29b8fa5` | 380 health, 3 armor, 18 damage. Takes a third of whatever is meant for a friend standing right beside it. **Stand Fast** (F): for 6 s it takes half, for everyone close by, then rests for 28 s |

The numbers are guesses to start from. The computer players build one Bear for every nine fighters and use Stand Fast.
**To take it out:** delete `"bear"` from the Bestiary's `trains` list in `unit_types.gd` and the lines that name it in
`main.gd`. The Salamander is still in the Bestiary: moving it is yours to decide.

![Bear](pictures/bear.jpg)

## Changes you only see and hear

| Change | Commit |
|---|---|
| **Centaur** rebuilt | `e7903b5` |
| **The forest** regrown: real leaves, needled firs, ferns, berry bushes, split rock. The same trees in the same places | `3f14a62` |
| **Four more unique deaths**: the Cleric is lifted on wings of light, the Mage goes into his own magic and leaves his hat, the Horseman is thrown and his horse bolts, the Fae scatters into butterflies | `5c75590` |
| **Buildings burn and fall**: they smoke below two thirds of their health and burn below 45%. Destroyed, a Human one collapses, a Faedrel one sheds its leaves and flowers come up through it, an Abyssal one is swallowed by the ground. This was an orange circle | `6627e71` |
| **The end of a match**: a board in your race's frame with both sides' numbers and your surviving army. This was a line of text. The Centaur's charge is also a little quieter | `0fdac5a` |
| **Gryphon** rebuilt: flat layered feathers, bigger wings, a mantle of leaves | `c6b6853` |
| **Gryphon in the air**: against another flyer it goes in level, talons first. It used to dive under it, as if it were on the ground. Same damage, same timing | the commit after `d6e0569` |

![Centaur](pictures/centaur.jpg)
![The forest](pictures/forest.jpg)
![Four deaths](pictures/unique-deaths-2.jpg)
![Razing a building](pictures/razing.jpg)
![The end of a match](pictures/match-end.jpg)
![Gryphon](pictures/gryphon.jpg)

## Later the same day

| Change | Commit |
|---|---|
| **Bug: the game wouldn't have loaded.** One line in the Fae's sparkle (`unit_feel.gd`, from the overnight branch) used a built-in function's name for a variable. Fixed here, on `overnight` and on `try-me` | `203c561` |
| **Treefolk** in real, pointed leaves; leaf-shaped leaves and softer dust when it slams. **Infernal Engine**: a proper fireball, blast and burning ground, drawn under whoever stands in it | the commit after |
| **Souldrinker** rakes with one arm and then the other (it still leaps in with both). Same damage and timing | `b9003a3` |
| **Infernal Engine**'s warning: a fixed circle that's exactly what the blast reaches, for the whole flight, and a wide one that closes on it and meets it as the shot lands. (The old one was drawn flattened, half as deep as the real blast) | `b9003a3` |
| **Infernal Engine**, travelling and anchored, are two different shapes: a covered wagon with its fires out, or up on four burning claws with its ribs raised. There's a drawn change between them (backwards when it packs), new sounds for both, and it dies differently in each. The stakes and chains are gone | `359d297` |
| **Treefolk** stomps instead of slamming its fists. Same damage, reach and timing. The crater and the roots behind it are now drawn under the units. Its wind-up lost its creak | `359d297` |
| **Runestone Golem**: no banners; your colour is painted on its shoulders, back, brow and forearms. It throws one-handed | `359d297` |
| **Runestone Golem**'s boulder shows its whole path from the moment it's thrown: where it lands, and the way it'll roll, stopping short at walls and buildings. The marks are the size the damage is measured at | `20915af` |
| The **Engine**'s rings are less than half as strong | `20915af` |
| **Runestone Golem** rebuilt out of cut blocks, pale beside dark, each with a dark outline. No cracks: the glow is only in the gaps between stones. The boulder is split the same way (looks only) | `1532719` |
| **Runestone Golem** again, to match the rest of the game: no outlines, weathered stone, worn paint. Pale and heavy up top, dark and plain below (looks only; the outlined one is `1532719`) | `21529fc` |
| **Runestone Golem**: the glow is brightest in the gaps and spills onto the stone round them; his eyes are two slits in the dark under a heavy brow (looks only) | `21dbe05` |
| **Runestone Golem**: no brow. His light stutters out from the hands inward, he stands there dead a moment, then he drops a stone at a time and each one rolls a little. New sound to match (looks and sound only) | `51aade0` |

Every unit has now been run through the game's own scripts outside Godot (`tools/stage`), with no script errors. That
covers walking, attacking and dying, not abilities, terrain, the interface or a whole match.

## Undoing things

- **All of it:** stay on `overnight`, or go back to it.
- **Everything after a certain point:** `git checkout <commit>`. In order: `e7903b5`, `29b8fa5`, `3f14a62`, `5c75590`,
  `6627e71`, `0fdac5a`, `c6b6853`.
- **One change:** I tried `git revert` on each by itself. It works straight off for `3f14a62` (the forest), `0fdac5a`
  (the board) and `c6b6853` (the Gryphon). For `6627e71` (buildings), revert `0fdac5a` first; for `5c75590` (the four deaths), those two first. The Centaur and the Bear
  share files with what came after them, so git will ask you to sort out the clash; ask me and I'll do it.

## When you're home

1. Open `try-me` in the editor and let it import the new pictures and sounds.
2. Things I'd check first: a Bear beside a Swordsman who's being hit, a building burning and falling (one of each
   race), and the board at the end of a match.
3. For multiplayer: the Bear's rule is in `bulwark.gd` with small hooks in `unit.gd`, and has nothing random in it.
   Everything else here is only drawn. `finale.gd` replaces two lines of `_end_game` and `ruin_fx.gd` three lines of
   `on_building_destroyed`, both in `main.gd`. The board shows whoever `HUMAN` is, and R still restarts the
   match: your home branch will want to change both.
