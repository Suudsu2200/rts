# The Reliquary and the Seraphim  (branch `reliquary`, made from `argent-vigil`)

`docs/pictures/reliquary.png`

**The Reliquary.** The Humans' cathedral: pale stone and silver, twin spires, a rose window, flying buttresses, two stone seraphs on the
steps, and a steeple in the shape of a crown with a star hung in it. While it trains, the star and the windows breathe; just
before somebody comes out, the doors open on its light. 175 minerals, 45 s, 3 x 3, 1000 health. Needs a Barracks. Advanced menu, R.

**Rule change: Clerics come from here now, not the Barracks.** Their price and numbers are the same. Blessed Silver is still at the Armory.

**The Seraphim.** Six slim wings you can see through, silver plate with only light inside, and a long straight two-handed sword of silver,
burning. It swings it across and back again, a side at a time. A flyer that fights hand to hand, in the air
or against the ground. Needs an Armory as well. 300 minerals, 48 s, 4 supply; 300 health, 2 armor, 22 damage every 1.4 s, speed 108.
One against one it's even with a Gryphon.

**Descend (D).** From up to 340 px away it climbs, then comes down on a slant at the spot like a thrown spear: 55 damage and a 1.2 s stun to
every foe on the ground within 56 px. **It only does it once.** On one knee where it landed, its wings burn away (0.85 s, and anybody
can get at it; whoever it stunned is still stunned when it's up), and it gets up as a **Descended**: on foot for good, with the health, kills and supply it had. 3 armor, 24 damage every
1.5 s, speed 78; anybody within 24 px it just cuts down with its sword, for the same damage. At anything further off (up to 115), or in the
air, the sword throws holy silver fire, that bursts for half damage on whoever's within 26 px.

When a Seraphim's killed in the air its wings burn away from the tips, and it's empty armour that comes down. When a Descended dies, wings of
light open from its back and go up without it.

The AI builds a Reliquary once it has two Barracks and eight soldiers, keeps a Cleric for every five fighters and, with an Armory, a
Seraphim for every nine; it uses Descend on groups of four or more, or two if it's badly hurt.

**Where it is.** `seraph.gd` (Descend), entries in `unit_types.gd`, `unit_feel.gd`, `falls.gd`, `base_life.gd`, `sfx.gd`, `command_card.gd`; the AI and
the button in `main.gd`. The fire on the sword is drawn in the game (`seraph.gd`
draw_fire), along the blade in `assets/units/seraph_blade.gd`, which `seraphim.py` writes. Models `art/blender/reliquary.py`, `art/blender/seraphim.py` (both); the light `art/soft/life.py reliquary`. Nothing random in the rules.

**Checked** in the preview stage (`tools/stage/reliquary.py`, `reliquary_cases.py`). **Not checked:** Godot itself, whole matches, the AI using it, balance.
