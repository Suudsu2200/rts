# The Grey Hawk, and no more Horsemen  (branch `grey-hawk`, made from `reliquary`)

`docs/pictures/grey-hawk.png`

**The Grey Hawk** comes from the Bestiary in the Horseman's place: a storm-grey hunting hawk with a steel hood and steel on its talons. A
flyer that fights hand to hand, in the air or down onto the ground, a bit over half as wide as a Gryphon. 110 minerals, 22 s,
2 supply; 95 health, no armor, 10 damage every 0.9 s, speed 158 (the fastest thing the Humans have).

**The stoop** (my idea): after 0.8 s of flying flat out it shuts its wings, and that first strike does 2.5 times the damage. It's the Centaur's
charge rule, with other numbers.

**The Horseman is gone** from the game: his type, sprites, sounds, model, and what the AI did with him (it trains a Hawk for every five
fighters now). He's in the history if he's wanted: `git show reliquary:art/blender/horseman.py`. The Bestiary has hawks on perches where
the horses were.

**Changed with him:** nothing of the Humans' does double damage to unarmored units now, except Archers with Deadly Shot (25%).

**Checked** in the preview stage (`tools/stage/grey_hawk.py`): the stoop, the fight, being shot down, training. **Not checked:** Godot itself, balance.
