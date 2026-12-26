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
- **Pack, swarm and root.** Dire Wolves get stronger in packs. Fae fly from the start (Humans
  only fly after a late upgrade), and Wisps scout from the air. Dryads root enemies in place,
  Centaurs break armored lines, and Treefolk root themselves and become fortresses.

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
- While a Heartgrove trains, light breathes through its lanterns and its five rune stones light one
  by one: how many are lit is how far along the unit is (`base_life.gd`).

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
Spore Lantern                (supply, spreads the Bloom)
Wildwood Hollow ── Dire Wolf, Fae
 │                 researches Blood Moon, Moonlit Wings
 ├── Thorn Spire             (defence: thorns that slow)
 ├── Enchanted Grove ── Dryad, Centaur, Gryphon
 │                      researches Briarthorn
 └── Moonwell ── Wisp (a scout)
      │          researches Verdant Embrace, Wild Fervor, Mossguard, Swiftmoss
      └── Elder Ancient ── White Hart
           │               researches Ironbark
           └── Treefolk    planted by Mycolids anywhere on the Bloom
```

### Revisions

- **Balance pass: Dryads and the AI.** The Dryad costs 90 (was 100), with 80 health (was 70)
  and 10 damage (was 9): it lost every even trade with Archers. The AI now saves for a new
  Heartgrove once 6 fighters are out (10 for a third), but only while its army is worth at
  least 90% of its strongest foe's, and skips spires and research while it saves. Every AI race
  now marches a wave at the pace of its slowest unit and attacks only once its army is worth
  15% more than the strongest foe's (or its supply is nearly full).
- **The Enchanted Grove, the Centaur, and a scouting Wisp.** A new tier-2 building, the
  Enchanted Grove (`enchanted`, key N, 2x2, 175, 45 s, 810 health, needs a Hollow): a ring of
  silver-barked trees arching over a fairy ring. Dryads are trained there now, with the new
  Centaur, and Briarthorn moved there with them. The Hollow keeps Dire Wolves and Fae (Fae no
  longer need a Moonwell) and Blood Moon. The Wisp no longer bursts: it's a scout that can't
  attack (an attack order just sends it there), cheaper (25, 12 s), a little faster (170) and
  far-sighted (sight 330). The AI doesn't train Wisps.
- **Treefolk sweep.** Each blow sweeps a wide arc (32 px past its edge, about 110 degrees either
  side of its target), hitting every ground foe in front of it and at its sides for full damage;
  damage 26 -> 34. A crescent of torn earth and leaves rakes across the arc.
- **The Centaur, reworked: a line-breaker, not a second wolf.** Trample is gone. Dire Wolves
  are the fast, frail, cheap pack that shreds the lightly armored; the Centaur is now the slow,
  heavy answer to armored lines. Health 220 -> 240, armor 1 -> 2, speed 120 -> 110, cooldown
  1.2 -> 1.3, reach 14 -> 22 (it strikes past the front rank). Its spear does **+50% to armored
  units** (armor 1 or more), and every thrust **Impales**: it runs on through its target and hits
  up to 2 more ground foes standing in line within 60 px behind it, for full damage.
- **Moonlit Wings** moved from the Heartgrove to the Wildwood Hollow, beside the Fae it's for.
- **Hotkeys since then:** units, buildings and upgrades now have a left-hand letter out of their name instead of
  their slot's (`key` in `unit_types.gd`), and X cancels. Build menus go town hall, production, supply and defense,
  then upgrade-only buildings. Units' orders are still on the grid below.
- **Hotkeys and the build menu.** Every command card now uses SC2-style grid hotkeys: each slot
  has a fixed left-hand key, Q W E R over A S D F. Units: Q move, W stop, E protect, A attack,
  S / D / F abilities (Battle Screech S, Entangle D, Root F). A building trains on Q W E R and
  researches on A S D, with F cancelling. The worker's build menu is split in two: D basic
  (Lantern, Hollow, Heartgrove, Thorn Spire) and F advanced (Enchanted Grove, Moonwell, Elder
  Ancient, Treefolk), which brings the Treefolk back on the card (it had dropped off the end).
- **A growing building's Bloom counts again.** A seed grows on the Bloom of any of your Faedrel
  buildings, finished or still growing (as far as that young Bloom has spread), or of a rooted
  Treefolk. Its own Bloom still doesn't count.

- **Seeds need the Bloom to grow.** A growing Faedrel building (Treefolk seeds too) cut off from
  the Bloom of other buildings and rooted Treefolk stops growing until the Bloom is back; its
  growth bar turns brown. A Grove, which can be planted anywhere to start a base, is exempt.
- **Treefolk feel.** It should feel like an oak walking to war. It rears back for 0.45 s with both
  arms over its crown (so the first blow of a fight lands that much later, but one already wound up
  still lands if its target steps up to 30 px out of reach), then brings its whole body down. It and
  everything it hits hang still for 0.09 s, then they're thrown back, dust rings out and roots punch
  up across the arc it sweeps. Its steps thud, buildings shudder under it, and it dies like a felled
  tree. `windup` in its unit type turns this on (`unit.gd` `_heavy_motion` and `hitstop`,
  `treefolk_fx.gd`). The freeze and the knockback are only drawn: damage, cooldown, sweep and where
  units stand are unchanged.
- **Centaur feel.** A cavalry charge: hooves and dust build as it gallops, and a blow after 0.8 s of
  running arrives with a crash (`unit_feel.gd`). That first blow also does double base damage to its
  target: 32 instead of 16, or 40 instead of 24 against armor (`charge_bonus`). A slowed or jammed
  Centaur can't build a charge. Killed, he goes down in a drawn fall (`centaur_death`).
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
- **Gryphon** [`gryphon`] (Enchanted Grove, 300, 4 supply, 50 s): a great eagle-lion. Flies,
  280 health, armor 1, speed 126, rakes ground and air for 16. **Battle Screech** (C, 24 s cooldown):
  every foe in a 170 px cone in front of it is stunned for 1.6 s and takes 8.
- **Moonlit Wings** moved to the Heartgrove. The **Moonwell** now researches the Bloom's
  blessings, each working on every Faedrel unit standing on the Bloom:
  Verdant Embrace (+3 regen, green motes), Wild Fervor (+20% attack speed, gold sparks),
  Mossguard (+2 armor, a ring of glowing moss at the feet), Swiftmoss (+20% move speed, pale
  streaks of wind at the feet).

| Building | Size | Cost | Time | Health | Notes |
|---|---|---|---|---|---|
| **Heartgrove** [`grove`] | 3x3 | 400 | 63.9 s | 1400 | The heart of a base: a vast hollow mother tree with a glowing doorway between its roots. Trains Mycolids, takes their crystals, 15 supply, Bloom 9. Needs no Bloom. |
| **Spore Lantern** [`lantern`] | 1x1 | 100 | 16.2 s | 300 | A cluster of tall glowcaps under a lantern-shaped bulb of spores. 8 supply, Bloom 6. |
| **Wildwood Hollow** [`hollow`] | 2x2 | 150 | 36 s | 900 | A den under a great twisted root arch. Trains Dire Wolves and Fae. Researches Blood Moon. |
| **Enchanted Grove** [`enchanted`] | 2x2 | 175 | 45 s | 810 | A ring of slender silver-barked trees arching over a fairy ring of glowing flowers round a rune stone, lights hanging from their boughs, a twisted gateway and a rack of leaf-bladed spears. Trains Dryads and Centaurs. Researches Briarthorn. Needs a Hollow. |
| **Thorn Spire** [`thornspire`] | 1x1 | 125 | 27 s | 350 | A spiral of thorny vines around a glowing pod. Shoots thorns: 10 damage, range 170, and the target is slowed by 30% for 1.2 s. Needs a Hollow. |
| **Moonwell** [`moonwell`] | 2x2 | 150 | 40.5 s | 700 | A ring of standing stones round a pool of moonlight. Trains Wisps. (Its passive heal was removed.) Researches Moonlit Wings. Needs a Hollow. |
| **Elder Ancient** [`ancient`] | 3x3 | 225 | 49.5 s | 1100 | An ancient, half-awake oak with a face in its bark. Trains Treefolk. Researches Ironbark. Needs a Moonwell. |

All Faedrel buildings have 0 or 1 armor, regrow health, and grow in three visible stages:

1. A seed pod splitting in a ring of roots.
2. A sapling form rising out of the moss.
3. The structure nearly grown, still wrapped in roots and glowing spores.

## Roster

| Unit | Cost | Supply | Time | Health | Armor | Damage | Cooldown | Range | Speed | From |
|---|---|---|---|---|---|---|---|---|---|---|
| Mycolid | 50 | 1 | 12 s | 40 | 0 | 4 | 1.0 | melee | 100 | Heartgrove |
| Dire Wolf | 75 | 1 | 20 s | 75 | 0 | 8 | 0.8 | melee | 140 | Hollow |
| Fae | 75 | 1 | 20 s | 40 | 0 | 6 | 0.7 | 110 | 125 | Hollow |
| Dryad | 90 | 2 | 24 s | 80 | 0 | 10 | 1.1 | 140 | 86 | Enchanted Grove |
| Centaur | 175 | 3 | 32 s | 240 | 2 | 16 | 1.3 | 22 | 110 | Enchanted Grove |
| Wisp | 25 | 1 | 12 s | 30 | 0 | — | — | — | 170 | Moonwell |
| Treefolk | 275 | 4 | 42 s | 420 | 2 | 34 sweep | 1.9 | melee | 66 | planted (needs Elder Ancient) |

### Mycolid [`mycolid`]: worker

A squat fungus-person with a broad, glowing, team-coloured cap, stubby legs and big soft hands.
It plants seeds instead of hammering, and goes back to mining at once. It is a little frailer
than a Human Worker.

### Dire Wolf [`wolf`]: pack skirmisher

Fast, cheap melee. A great silver-black wolf in a bristling coat, with a team-coloured mane and
braided collar and a rune burning on each flank. It runs in long, floating bounds, light streaming
from its eyes. Its bite leaves glowing fang marks in the air for half a second. Eyes, rune and bite
are teal, and blood-red with Blood Moon.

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

### Centaur [`centaur`]: line-breaker

A wild forest centaur: a dappled moss-grey horse body girded with team leaves, a weathered torso
with a bark pauldron and a sash of team leaves, a mane of leaves, short antlers, and a long ash
spear with a silver leaf blade held in both hands. Gallops; thrusts the spear down and forward.

- Slower and much tougher than a Dire Wolf (240 health, 2 armor), with a spear that reaches
  past the front rank (22).
- **+50% damage to armored units** (armor 1 or more): Swordsmen, Clerics, Horsemen, Souldrinkers.
  Wolves are the answer to the lightly armored; Centaurs to the heavy.
- **Charge**: after 0.8 s at a full gallop, its next blow does +100% base damage to its target.
- **Impale**: every thrust drives on through its target and strikes up to 2 more ground foes in
  line within 60 px behind it, for full damage. A bright thrust line shows the spear running on,
  with a tearing knock for each foe it goes through. Best into a packed line or a choke.

### Wisp [`wisp`]: scout

A will-o'-the-wisp: a floating knot of pale fire with a team-coloured core and a trailing tail.

- Flies, is the fastest thing on the field and sees a long way (330).
- **Can't attack.** It never picks a fight, and an attack order just sends it there.
- Cheap (25). Park one over the enemy's expansions, or scout ahead of the army.

### Treefolk [`treant`]: the wall

A walking oak: bark body, mossy shoulders, a crown of team-coloured leaves, and great root-fists.
Slow and huge.

- Its blows do **+100% damage to structures**: it tears buildings apart.
- **Sweep**: each blow sweeps a wide arc, hitting every ground foe within 32 px of its edge in
  front of it and round to its sides (about 110 degrees either side of its target) for full
  damage. Only what's behind it is safe.
- **Root** (R, toggle): it sinks its roots into the ground. While rooted it can't move, gains +3
  armor and regrows 10 health a second. A move order pulls it up again.
- Together with the Bloom and the Moonwell, rooted Treefolk make a Faedrel base very hard to
  crack.

## Upgrades

Each upgrade gives the unit a visible colour cue, as the Human upgrades do.

| Upgrade | Where | Cost | Time | Effect | Look |
|---|---|---|---|---|---|
| **Blood Moon** [`bloodmoon`] | Hollow | 125 | 60 s | Dire Wolves attack 25% faster. | Eyes and pelt markings burn blood-red. |
| **Briarthorn** [`briarthorn`] | Enchanted Grove | 125 | 60 s | Dryads' spears do +3 damage and slow by 50%. | Red briar roses bloom in her hair and along her spear. |
| **Moonlit Wings** [`moonwings`] | Wildwood Hollow | 150 | 70 s | Fae bolts bounce to two more foes; +20 range. | Wings turn from leaf-green to shining moon-silver. |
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
- Centaur: a horse body under a man's torso, antlers and a long spear.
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
- a spear's whoosh and thunk for Centaurs, and a tearing knock when the spear Impales the
  foe behind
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

---

## The White Hart  [`hart`]  (branch `white-hart`)

The Faedrel's greatest unit, and the Baloth's opposite: light, quick and quiet. He isn't summoned; he answers.

- **Calling him.** 600 minerals, 8 supply, 110 s at an Elder Ancient. While he's on his way the tree comes into flower,
  in all colours: in the grass at its foot, then its arms, then its crown. Anyone who can see it can tell how far on it
  is. Then the trunk splits, and he walks out of it. **Each Elder Ancient can only do this once**; the flowers stay.
- **The wait.** Besides the flowers, a soft gold light comes up in the hollow under the tree's face, where he'll step out, and beats
  like a heart: slowly at first, quicker as he nears. At the end the tree shivers.
- **His step out** takes 7.2 s, up from 4 (`hart.gd` SPLIT, STEP_OUT, REAR). He can't be ordered until it's over, so this is a
  small **rules change**: he's yours 3.2 s later. The tree stands open 1.1 s, he walks out over 4.6 s, stopping with one
  hoof in the grass to look, then rears. `docs/pictures/white-hart-steps.png`
- **His death** (looks only). He looks up, starts to kneel, and comes apart into light from the tail forward, while a faint
  ghost of him bounds up and away. Flowers open in three rings, outward from the spot, then dim within about four seconds,
  and have faded away completely by 22 s. They're on the ground under everyone, and don't block or do anything.
  `docs/pictures/white-hart-death.png`
  Cancelled part way, they drop. It all stays inside the tree's footprint, and its Bloom doesn't change.
- **Looks.** Pure light: solid white, with a glow round him. He moves in long floating bounds. Only his wake is ghostly,
  and it's only there while he's on the move.
- **Numbers.** 540 health, 2 armor, 34 damage every 1.7 s to every ground foe within 40 px of the one he hits, speed 84.
  The ground his antlers catch lights up, with three gashes of moonlight across it.
  He can't hit flyers. He walks through crowds, as the Baloth does, and carries the Bloom 120 px round him.
- **Moonleap (D).** Over anything, up to 290 px. Foes within 62 px of where he lands take 30 and are rooted 1.4 s, and
  everyone on the ground there, either side, is thrown clear of him. 20 s.
- **Wildwood (F).** A thicket 190 px long, across the way he's facing, for 7 s. No foe on foot can cross it; his own side
  can. It doesn't stop shots. 34 s. Path-finding doesn't know about it: whoever walks into it goes along to the nearer end.
- The computer player calls him once it has 12 fighters and 800 minerals, and uses both abilities.

Rules in `hart.gd`, the blossom in `blossom.gd`, art in `art/blender/hart.py` and `art/soft/blossom.py`.
