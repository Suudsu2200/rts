# The Argent Vigil and the Paragon  (branch `argent-vigil`, made from `white-hart`)

The Humans' pinnacle: not a creature they call, but one of their own soldiers, crowned. `docs/pictures/argent-vigil.png`

**The look.** A forgotten shrine: a still silver pool edged in cobbles and moss, a broken wall curving behind it with one arch left standing,
six silver bowls along it at six different heights, and a veiled stone lady with her hands held out over the water. The fires, the
crown and the Paragon's own light are all argent. The crown comes up out of the pool. The Paragon hovers and glides, with a faint
aura and two threads of light behind him; that's only how he looks: he's a ground unit for every rule.

**New rules.** All the numbers are in `unit_types.gd` ("vigil", "paragon_swordsman", ABILITIES "lead") and at the top of `vigil.gd`.

| | |
|---|---|
| Argent Vigil | 350 minerals, 70 s, 3 x 3, 900 health, needs an Armory. One to a player. |
| The fires | Six, one every 20 s, so 2 minutes for them all. Then the crown rises from the water. |
| Taking it | Right-click the Vigil with Swordsmen selected (the nearest one goes), or press R with one selected. |
| The ceremony | About 11 s from his first step in to walking out. He can't be ordered (orders wait until he's out) but he can be shot. Killed before the crown starts down, the Vigil keeps it; after that the fires start again. |
| The Paragon | 520 health, 3 armor, 28 damage every 1.25 s, 6 supply (4 more than a Swordsman; there must be room). He keeps his kills and the Tower Shield's health. |
| Cleave | 70% of each blow lands on everyone else in front of him. |
| Lead the Charge (F) | He and all your soldiers on the ground within 130 px go for the spot, fighting what they meet. For 5 s: 50% faster on their feet, 30% faster to strike. 30 s cooldown. |
| When he dies | He just dies. The fires start again from the first, and a new crown is there when all six are lit. |
| If the Vigil's lost | He keeps his crown. A new Vigil won't light while he lives. |

The AI builds one after its Bestiary, sends an idle Swordsman when it's alight, and leads charges.

**Where it is.** `vigil.gd` (fires, crown), `paragon.gd` (ceremony, cleave, Lead the Charge). Hooks, each a few lines: `main.gd`,
`unit.gd` (Order.CROWN, `surge`), `building.gd`, `unit_feel.gd`, `falls.gd`, `selection_bar.gd`, `command_card.gd`, `sfx.gd`.
Models: `art/blender/vigil.py`, `art/blender/paragon_swordsman.py`, the kneel in `swordsman.py`, the flame and the water in `art/soft/vigil.py`
(run it once after each time the building's rendered).
Nothing in the rules is random, so they're safe for the multiplayer branch.

**Checked** in the preview stage with the game's own scripts (`tools/stage/vigil.py`, `vigil_cases.py`): the whole cycle; killed at each
stage; the Vigil destroyed round him; upgrades; no supply; two sent at once; a second Vigil. **Not checked:** Godot itself, real maps, the AI
using it, whole matches, balance.

**To come:** the Archer, Mage and Cleric. Each needs a model, a "paragon" entry on its type and its own ability.
