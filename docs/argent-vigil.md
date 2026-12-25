# The Argent Vigil and the Paragon  (branch `argent-vigil`, made from `white-hart`)

The Humans' pinnacle: not a creature they call, but one of their own soldiers, crowned. `docs/pictures/argent-vigil.png`

**New rules.** All the numbers are in `unit_types.gd` ("vigil", "paragon_swordsman", ABILITIES "lead") and at the top of `vigil.gd`.

| | |
|---|---|
| Argent Vigil | 350 minerals, 70 s, 3 x 3, 900 health, needs an Armory. One to a player. |
| The fires | Eight, one every 15 s, so 2 minutes for them all. Then the crown hangs over the dais. |
| Taking it | Right-click the Vigil with Swordsmen selected (the nearest one goes), or press R with one selected. |
| The ceremony | About 11 s from his first step in to walking out. He can't be ordered (orders wait until he's out) but he can be shot. Killed before the crown starts down, the Vigil keeps it; after that the fires start again. |
| The Paragon | 520 health, 3 armor, 28 damage every 1.25 s, 6 supply (4 more than a Swordsman; there must be room). He keeps his kills and the Tower Shield's health. |
| Cleave | 70% of each blow lands on everyone else in front of him. |
| Lead the Charge (F) | He and all your soldiers on the ground within 130 px go for the spot, fighting what they meet. For 5 s: 50% faster on their feet, 30% faster to strike. 30 s cooldown. |
| When he dies | He just dies. The fires start again from the first, and a new crown is there when all eight are lit. |
| If the Vigil's lost | He keeps his crown. A new Vigil won't light while he lives. |

The AI builds one after its Bestiary, sends an idle Swordsman when it's alight, and leads charges.

**Where it is.** `vigil.gd` (fires, crown), `paragon.gd` (ceremony, cleave, Lead the Charge). Hooks, each a few lines: `main.gd`,
`unit.gd` (Order.CROWN, `surge`), `building.gd`, `unit_feel.gd`, `falls.gd`, `selection_bar.gd`, `command_card.gd`, `sfx.gd`.
Models: `art/blender/vigil.py`, `art/blender/paragon_swordsman.py`, the kneel in `swordsman.py`, the flame in `art/soft/vigil.py`.
Nothing in the rules is random, so they're safe for the multiplayer branch.

**Checked** in the preview stage with the game's own scripts (`tools/stage/vigil.py`, `vigil_cases.py`): the whole cycle; killed at each
stage; the Vigil destroyed round him; upgrades; no supply; two sent at once; a second Vigil. **Not checked:** Godot itself, real maps, the AI
using it, whole matches, balance.

**To come:** the Archer, Mage and Cleric. Each needs a model, a "paragon" entry on its type and its own ability.
