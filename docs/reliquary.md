# The Reliquary and the Seraphim  (branch `reliquary`, made from `argent-vigil`)

`docs/pictures/reliquary.png`

**The Reliquary.** The Humans' cathedral: pale stone and silver, twin spires, a rose window, flying buttresses, two stone seraphs on the
steps, and a steeple in the shape of a crown with a star hung in it. While it trains, the star and the windows breathe; when
somebody comes out, the doors open on its light. 175 minerals, 50 s, 3 x 3, 1000 health. Needs a Barracks. Advanced menu, R.

**Rule change: Clerics come from here now, not the Barracks.** Their price and numbers are the same. Blessed Silver is still at the Armory.

**The Seraphim.** Six wings, silver plate with only light inside, a sword that burns silver. A flyer that fights hand to hand, in the air
or against the ground. Needs an Armory as well. 300 minerals, 48 s, 4 supply; 300 health, 2 armor, 22 damage every 1.4 s, speed 108.
One against one it's even with a Gryphon.

**Descend (D)** (my idea, easy to drop): up, and straight down on a spot within 240 px. 40 damage and a 1 s stun to every foe on the
ground within 52 px. Then it's on the ground among them for about a second, where swords can reach it. 20 s cooldown.

When it dies its wings burn away from the tips, and it's empty armour that comes down.

The AI builds a Reliquary once it has two Barracks and eight soldiers, keeps a Cleric for every five fighters and, with an Armory, a
Seraphim for every nine; it uses Descend on groups of three or more.

**Where it is.** `seraph.gd` (Descend), entries in `unit_types.gd`, `unit_feel.gd`, `falls.gd`, `base_life.gd`, `sfx.gd`, `command_card.gd`; the AI and
the button in `main.gd`. Models `art/blender/reliquary.py`, `art/blender/seraphim.py`; the light `art/soft/life.py reliquary`. Nothing random in the rules.

**Checked** in the preview stage (`tools/stage/reliquary.py`, `reliquary_cases.py`). **Not checked:** Godot itself, whole matches, the AI using it, balance.
