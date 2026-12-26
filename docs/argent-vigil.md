# The Argent Vigil and the Paragon  (branch `argent-vigil`, made from `white-hart`)

The Humans' pinnacle: not a creature they call, but one of their own soldiers, crowned. `docs/pictures/argent-vigil.png`

**The look.** A forgotten shrine: a still silver pool edged in cobbles and moss, a broken wall curving behind it with one arch left standing,
six silver bowls along it at six different heights, and a veiled stone lady with her hands held out over the water. The fires, the
crown and the Paragon's own light are all argent. The crown comes up out of the pool. The Paragon hovers and glides, with a faint
aura and two threads of light behind him; that's only how he looks: he's a ground unit for every rule.

**New rules.** All the numbers are in `unit_types.gd` ("vigil", "paragon_swordsman", ABILITIES "lead") and at the top of `vigil.gd`.

| | |
|---|---|
| Argent Vigil | 350 minerals, 63 s, 3 x 3, 900 health, needs a Wizard's Tower or a Reliquary. One to a player. |
| The fires | Six, one every 20 s, so 2 minutes for them all. Then the crown rises from the water. |
| Taking it | Right-click the Vigil with Swordsmen, Archers, Mages or Clerics selected (the nearest one goes), or press R with one selected. |
| The ceremony | About 11 s from his first step in to walking out. He can't be ordered (orders wait until he's out) but he can be shot. Killed before the crown starts down, the Vigil keeps it; after that the fires start again. |
| When he dies | He just dies. The fires start again from the first, and a new crown is there when all six are lit. |
| If the Vigil's lost | He keeps his crown. A new Vigil won't light while he lives. |

## The four Paragons  `docs/pictures/paragons.png`

As big on the field as the Baloth and the White Hart, and in the same fights. Whatever they hit hangs in the air a moment and is thrown.
They keep their kills and whatever the Armory gave them.

| | Health / armor | Strike | Ability (F) |
|---|---|---|---|
| Swordsman (7 supply) | 680 / 3 | 46 every 1.55 s; 80% to everyone else in front of him, half as much again to buildings | **Lead the Charge**: as before. 30 s |
| Archer (6) | 440 / 1 | 42 every 1.4 s, range 185; goes on through everyone on the line for 110 px past, at 75% | **Dawnshot**: 1.6 s to draw, then 130 to everything on a 540 px line, air and ground, half to buildings. 28 s |
| Mage (7) | 400 / 1 | 56 every 2.1 s, range 175; bursts for 70% over 44 px. Still has Blink | **Fallen Star**: 150 over 92 px, half to buildings, with 1.9 s of warning on the ground. 40 s |
| Cleric (6) | 480 / 2 | Heals four at once, 14 a second each. The light smites the nearest foe within 135 px for 40 every 2.2 s, and whoever's beside him | **Hold the Vigil**: for 4 s nobody of yours in the ring can go below 1 health. 45 s |

One against one in the preview stage: the Swordsman and the Archer just beat a Baloth, the Mage and the Cleric just lose to it.

**My choices, easy to change:** the smiting (a Cleric that never hurts anybody isn't much to be afraid of), that Dawnshot and Fallen Star
don't hurt your own side, and every number here.

The AI builds a Vigil after its Bestiary, sends whichever idle soldier is nearest when it's alight, and uses all four abilities.

**Where it is.** `vigil.gd` (fires, crown), `paragon.gd` (ceremony, cleave, Lead the Charge), `paragon_feats.gd` (the other three, and how every strike looks). Hooks, each a few lines: `main.gd`,
`unit.gd` (Order.CROWN, `surge`), `building.gd`, `unit_feel.gd`, `falls.gd`, `selection_bar.gd`, `command_card.gd`, `sfx.gd`.
Models: `art/blender/vigil.py`, `art/blender/paragon_*.py` (what they share is in `regalia.py`), the kneels in `swordsman.py`, `archer.py`, `mage.py`, `cleric.py`, the flame and the water in `art/soft/vigil.py`
(run it once after each time the building's rendered).
Nothing in the rules is random, so they're safe for the multiplayer branch.

**Checked** in the preview stage with the game's own scripts (`tools/stage/vigil.py`, `vigil_cases.py`): the whole cycle; killed at each
stage; the Vigil destroyed round him; upgrades; no supply; two sent at once; a second Vigil. And the Paragons (`paragons.py`, `paragon_cases.py`): every ability, by hand and by the AI; duels. **Not checked:** Godot itself, real maps, the AI
using it, whole matches, balance.
