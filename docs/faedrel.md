# The Faedrel

> Where the old forest is deepest, the trees have long memories and the mushrooms glow. The
> Faedrel are what lives there: fae and dryads, wolves the size of horses, slow and patient
> treefolk, and the mycolids, the little fungus-folk who tend it all. They do not build. They
> **grow**.

The Humans build with stone and timber and fight with steel and spells. The Faedrel are a
second playable race that plays differently:

- **Buildings are grown, not built.** A Mycolid plants a seed and goes straight back to work.
  The building grows by itself.
- **The Bloom.** Every Faedrel structure spreads a carpet of glowing moss around it. New
  structures can only be planted on the Bloom, and the Moonwell's blessings work on units in it.
- **Living things heal.** Faedrel buildings slowly regrow their health. Units heal on the Bloom once
  the Moonwell blesses it. The Faedrel win by wearing the enemy down, not by trading evenly.
- **Pack, swarm and root.** Dire Wolves get stronger in packs. Fae and Wisps fly from the start
  (Humans only fly after a late upgrade). Dryads root enemies in place. Treefolk root
  themselves and become fortresses.

Ids are listed in brackets. Building ids have no underscores. Numbers use the same scale as the
Humans in `unit_types.gd`.

---

## Economy

**Mycolids** [`mycolid`] are the workers. They mine the same blue crystals and carry them home
to a Heartgrove, five at a time, just as Human Workers do.

**Planting.** A Mycolid walks to the spot, plants a seed (the cost is paid then) and goes back
to whatever it was doing, usually mining. The building grows alone over its listed time. A
Mycolid can stay and **tend** it (right-click the growing building) to make it grow 50% faster.

- Humans lose a worker for the whole build.
- The Faedrel lose a few seconds of walking.
- In return, Faedrel buildings are a little softer, and they can only be planted on the Bloom.

**The Bloom.** Every Faedrel structure spreads glowing moss in a circle around it: 9 cells for
the Heartgrove, 6 for a Spore Lantern, 4 for anything else. A growing structure's Bloom spreads
as it grows.

- Every Faedrel structure except the Heartgrove must be planted with its centre on its owner's
  Bloom.
- A Heartgrove can be planted anywhere a base fits, so expanding works as it does for Humans.
  Teching and walling far from home does not.
- The Bloom does nothing for units by itself. The Moonwell's blessings (Verdant Embrace, Wild
  Fervor, Mossguard) work on Faedrel units standing on it, so a blessed Bloom is worth defending.

**Regrowth.** Finished Faedrel structures regrow 2 health a second, all the time.

## Supply

| Source | Supply |
|---|---|
| Heartgrove | 15 |
| Spore Lantern | 8 |

The **Spore Lantern** [`lantern`] is the Faedrel's supply structure, but it is more than a
depot. It spreads a wide Bloom (6 cells), so lanterns are how the Faedrel push their moss out to
make room for more buildings or reach a choke. Supply placement becomes territory.

The supply cap is 200, as for the Humans.

## Buildings and tech tree

```
Heartgrove ── Mycolid
 │            researches Moonlit Wings
Spore Lantern                (supply, spreads the Bloom)
Wildwood Hollow ── Dire Wolf, Dryad, Fae (Fae need a Moonwell)
 │                 researches Blood Moon, Briarthorn
 ├── Thorn Spire             (defence: thorns that slow)
 └── Moonwell ── Wisp
      │          researches Verdant Embrace, Wild Fervor, Mossguard, Swiftmoss
      └── Elder Ancient ── Gryphon
           │               researches Ironbark
           └── Treefolk    planted by Mycolids anywhere on the Bloom
```

### Revisions

- **Seeds need the Bloom to grow.** A growing Faedrel building (Treefolk seeds too) cut off from
  the Bloom of finished buildings and rooted Treefolk stops growing until the Bloom is back; its
  growth bar turns brown. A Grove, which can be planted anywhere to start a base, is exempt.
- **Treefolk redesign:** a slender walking tree with branch arms ending in twig claws and a
  forking crown; it attacks by raking its claws back and forth.
- **Treefolk are grown, not trained.** A Mycolid plants one (`treantseed`, key E in the plant
  menu) anywhere on its Bloom once there's an Elder Ancient. It grows like a building, the
  creature rising out of a ring of roots, then walks off as a Treefolk. Its 4 supply is held from
  planting; cutting the seed down gives it back.
- **Grove Tender: on hold** (not trainable; the type and art are kept). Rooted Treefolk spread
  the Bloom 110 px round them instead. Was: [`tender`] (Elder Ancient, 150, 2 supply, 30 s): a stooped antlered druid
  with a seed-staff. Moderate ranged damage (14, range 160), 130 health. It carries the Bloom
  110 px round it, so the Moonwell's blessings follow the army, and seeds (Treefolk too) can be
  planted at its feet, far from home.
- **Gryphon** [`gryphon`] (Elder Ancient, 300, 4 supply, 50 s): a great eagle-lion. Flies,
  400 health, armor 2, rakes ground and air for 16. **Battle Screech** (C, 24 s cooldown):
  every foe in a 170 px cone in front of it is stunned for 1.6 s and takes 8.
- **Moonlit Wings** moved to the Heartgrove. The **Moonwell** now researches the Bloom's
  blessings, each working on every Faedrel unit standing on the Bloom:
  Verdant Embrace (+3 regen, green motes), Wild Fervor (+20% attack speed, gold sparks),
  Mossguard (+2 armor, a ring of glowing moss at the feet), Swiftmoss (+20% move speed, pale
  streaks of wind at the feet).

| Building | Size | Cost | Time | Health | Notes |
|---|---|---|---|---|---|
| **Heartgrove** [`grove`] | 3x3 | 400 | 71 s | 1400 | The heart of a base: a vast hollow mother tree with a glowing doorway between its roots. Trains Mycolids, takes their crystals, 15 supply, Bloom 9. Needs no Bloom. |
| **Spore Lantern** [`lantern`] | 1x1 | 100 | 18 s | 300 | A cluster of tall glowcaps under a lantern-shaped bulb of spores. 8 supply, Bloom 6. |
| **Wildwood Hollow** [`hollow`] | 2x2 | 150 | 40 s | 900 | A den under a great twisted root arch. Trains Dire Wolves, Dryads and Fae. Researches Blood Moon and Briarthorn. |
| **Thorn Spire** [`thornspire`] | 1x1 | 125 | 30 s | 350 | A spiral of thorny vines around a glowing pod. Shoots thorns: 10 damage, range 170, and the target is slowed by 30% for 1.2 s. Needs a Hollow. |
| **Moonwell** [`moonwell`] | 2x2 | 150 | 45 s | 700 | A ring of standing stones round a pool of moonlight. Trains Wisps. (Its passive heal was removed.) Researches Moonlit Wings. Needs a Hollow. |
| **Elder Ancient** [`ancient`] | 3x3 | 225 | 55 s | 1100 | An ancient, half-awake oak with a face in its bark. Trains Treefolk. Researches Ironbark. Needs a Moonwell. |

All Faedrel buildings have 0 or 1 armor, regrow health, and grow in three visible stages:

1. A seed pod splitting in a ring of roots.
2. A sapling form rising out of the moss.
3. The structure nearly grown, still wrapped in roots and glowing spores.

## Roster

| Unit | Cost | Supply | Time | Health | Armor | Damage | Cooldown | Range | Speed | From |
|---|---|---|---|---|---|---|---|---|---|---|
| Mycolid | 50 | 1 | 12 s | 40 | 0 | 4 | 1.0 | melee | 100 | Heartgrove |
| Dire Wolf | 75 | 1 | 20 s | 75 | 0 | 8 | 0.8 | melee | 140 | Hollow |
| Dryad | 100 | 2 | 24 s | 70 | 0 | 9 | 1.1 | 140 | 86 | Hollow |
| Fae | 75 | 1 | 20 s | 40 | 0 | 6 | 0.7 | 110 | 125 | Hollow (needs Moonwell) |
| Wisp | 50 | 1 | 15 s | 25 | 0 | 30 burst | — | contact | 165 | Moonwell |
| Treefolk | 275 | 4 | 42 s | 420 | 2 | 26 | 1.9 | melee | 66 | Elder Ancient |

### Mycolid [`mycolid`]: worker

A squat fungus-person with a broad, glowing, team-coloured cap, stubby legs and big soft hands.
It plants seeds instead of hammering, and goes back to mining at once. It is a little frailer
than a Human Worker.

### Dire Wolf [`wolf`]: pack skirmisher

Fast, cheap melee. A shaggy grey-black wolf the size of a pony, with a team-coloured braided
collar and glowing teal eyes.

- **Pack Hunt** (passive): +15% damage for each other Dire Wolf within 90 px, up to +45%.
  Alone a wolf is weak. In a pack of four it out-damages a Swordsman for its cost.
- Its speed lets it run down Archers and Mages, but it has no armor and melts to Horsemen and
  splash damage.

### Dryad [`dryad`]: ranged control

A willowy woman of living wood, with team-coloured leaves for hair. She hurls thorn spears.

- **Thorn spears**: each hit slows the target by 30% for 1.2 s.
- **Entangle** (E, targeted, 22 s cooldown): roots burst from the ground in a 60 px circle up to
  180 px away. Every enemy ground unit inside is rooted for 2.5 s (it can't move but can still
  fight back) and takes 10 damage. Use it to pin a charge in front of Treefolk, or to stop a
  retreat.

### Fae [`fae`]: flying harrier

A tiny glowing fairy on four dragonfly wings, in a team-coloured petal dress, trailing light.

- **Flies from birth**: over cliffs, forest and armies. Melee can't touch her.
- **Fae bolt**: a mote of light that **bounces** to a second foe within 70 px for half damage.
- She is fragile. Archers, Mages and Watchtowers eat her.

### Wisp [`wisp`]: living bomb

A will-o'-the-wisp: a floating knot of pale fire with a team-coloured core and a trailing tail.

- Flies, and is the fastest thing on the field.
- **Burst**: when it reaches its target it bursts, doing 30 damage to every enemy, ground or
  air, within 45 px, and dies.
- It is cheap. Throw them into clumped Archers, or at Salamanders that think they're safe in
  the air.

### Treefolk [`treant`]: the wall

A walking oak: bark body, mossy shoulders, a crown of team-coloured leaves, and great root-fists.
Slow and huge.

- Its blows do **+100% damage to structures**: it tears buildings apart.
- **Root** (R, toggle): it sinks its roots into the ground. While rooted it can't move, gains +3
  armor and regrows 10 health a second. A move order pulls it up again.
- Together with the Bloom and the Moonwell, rooted Treefolk make a Faedrel base very hard to
  crack.

## Upgrades

Each upgrade gives the unit a visible colour cue, as the Human upgrades do.

| Upgrade | Where | Cost | Time | Effect | Look |
|---|---|---|---|---|---|
| **Blood Moon** [`bloodmoon`] | Hollow | 125 | 60 s | Dire Wolves attack 25% faster. | Eyes and pelt markings burn blood-red. |
| **Briarthorn** [`briarthorn`] | Hollow | 125 | 60 s | Dryads' spears do +3 damage and slow by 50%. | Red briar roses bloom in her hair and along her spear. |
| **Moonlit Wings** [`moonwings`] | Moonwell | 150 | 70 s | Fae bolts bounce to two more foes; +20 range. | Wings turn from leaf-green to shining moon-silver. |
| **Ironbark** [`ironbark`] | Elder Ancient | 175 | 75 s | Treefolk gain +2 armor and +60 health. | Bark is plated in silvery iron-grey, with glowing blue runes. |

## Look

**Palette** (linear Blender colours, roughly):

| Colour | Used for |
|---|---|
| Deep moss green (0.03, 0.08, 0.02) | moss and leaves |
| Dark wet bark (0.05, 0.03, 0.015) | bark and wood |
| Fungal cream (0.75, 0.62, 0.42) | mushroom stems and gills |
| Bioluminescent teal (0.1, 1.0, 0.75), emissive | the race's signature glow: eyes, spores, runes, the Moonwell |
| Soft violet (0.55, 0.3, 1.0), emissive | fae light and wisp tails |
| Amber (1.0, 0.6, 0.15), emissive | small warm accents: lantern bulbs, the Heartgrove door |

**Team colour** goes on the biggest soft shapes, so it reads from far off:

- the Mycolid's cap, the Dryad's leaf-hair, the Treefolk's leaf crown
- the Wolf's collar braids, the Fae's petal dress, the Wisp's core
- on buildings: banners of leaves and canopies

**Silhouettes:**

- Mycolid: round cap, stubby body.
- Wolf: long, low and four-legged.
- Dryad: tall and thin, with a spear.
- Fae: tiny, with four wings, up in the air.
- Wisp: a teardrop of flame.
- Treefolk: massive and top-heavy.

No two share a shape, and none looks like a Human unit.

Buildings are organic and asymmetric: roots, trunks, caps and stones, with no straight walls.
They sit on Bloom pads of glowing moss.

**Sound:** wood, breath and glass instead of steel. The sounds are:

- a creak and thud for Treefolk
- a snap and snarl for wolves
- a whistling thorn for Dryads
- a chime for Fae
- a whoomph for Wisps
- a soft squelch-thump for Mycolids at work
- a wooden flute call when something is ready

## Implementation notes

The race code is kept small so it merges cleanly with the menu work:

- **Data.** `unit_types.gd` keeps one flat `TYPES` and one flat `BUILDINGS` dictionary. Each
  Faedrel entry carries `"race": "faedrel"`; an entry without one is Human. `RACES` maps a race
  id to its key ids: Heartgrove, worker, supply building, build menu, and so on.
- **Players.** `Player.race` defaults to `"human"`.
- **Choosing races.** `main.gd` reads `start_races` (one race id per player) when it creates the
  players. A main menu can set it.
- **Testing.** `--race=faedrel,human` sets both sides from the command line, for `--autotest`.
  The `race <player> <race>` cheat swaps a side mid-game, giving it a fresh start base.
