# The Abyssal Horde

> Under the mountains there is a pit with no bottom, and things climb out of it. Goblins come
> first, by the thousand, whipped on by the demons who rule them. Behind them come plague
> rats the size of dogs, spirits of living fire and bloated broodmothers. Their priests
> know the old pacts, and when three of them give their lives, a Baloth answers.

The third playable race. The Humans build, the Faedrel grow, and the Horde **summons**. It
plays as a swarm: cheap units, units that fester and rot, and units given up for power.

- **Summoned, not built.** A Drudge walks to the spot and is thrown into the pit. The building
  claws its way up out of a hellfire rift by itself, and the Drudge is gone.
- **Swarm and spawn.** Gnawers come three to a litter, 1 supply each. Broodmothers' ichor makes
  the dead burst into Spiderlings, which live 12 s and use no supply.
- **Souldrinkers.** Gaunt demons that heal whenever anything dies near them, friend or foe.
- **Infernal Engines.** Catapults that anchor in place and shell the enemy from far off (but
  not up close) with
  fireballs that blast an area and leave the ground burning.
- **Sacrificial bloodlust.** Hellpriests sacrifice their own units to drive the rest into a
  Bloodlust.
- **Demon overlords.** Three Hellpriests sworn to the Infernal Pact channel for 5 s and give
  their lives to summon a Baloth. This is the Rite the Humans' Mages used to know.

Ids are in brackets. Building ids have no underscores. Numbers use the same scale as the other
races in `unit_types.gd`.

---

## Economy

**Drudge Goblins** [`drudge`] are the workers. They mine the blue crystals and carry them home
to a Hellmaw, just as Human Workers do (40 minerals, 10 s, 40 health).

**Summoning.** A Drudge walks to the spot and is sacrificed there (the cost is paid then). The
building rises over its listed time with no one tending it.

- Humans lose a worker for the whole build.
- The Faedrel lose a few seconds of walking.
- The Horde loses the Drudge for good, so it keeps a few spare and rebuilds them. In return,
  nothing has to stand guard over a building site.

## Structures

| Building | Id | Size | Cost | Time | Health | Notes |
|---|---|---|---|---|---|---|
| Hellmaw | `hellmaw` | 3 | 400 | 71 | 1400 | HQ. Trains Drudges, drop-off, 15 supply. Its lake burns up while it trains and erupts as each Drudge comes out |
| Skull Totem | `totem` | 1 | 100 | 20 | 300 | 8 supply |
| Goblin Warren | `warren` | 2 | 150 | 40 | 900 | Gnawers, Broodmothers once there's a Brood Nest, and Salamanders once there's a Blasted Works; Rabid Fangs, Draconic Aspect |
| Bone Spire | `bonespire` | 1 | 125 | 32 | 380 | Defense: 11 damage, range 175. Needs a Warren |
| Blood Altar | `altar` | 2 | 150 | 45 | 750 | Souldrinkers, Hellpriests, Drudge Imps; Infernal Pact. Needs a Warren |
| Brood Nest | `nest` | 2 | 200 | 50 | 900 | Trains nothing: opens up Broodmothers at the Warren. Needs an Altar |
| Blasted Works | `works` | 3 | 200 | 60 | 1000 | Infernal Engines, Gorewheels; opens up Salamanders at the Warren. Needs an Altar |

```
Hellmaw ── Drudge Goblin
Skull Totem                  (supply)
Goblin Warren ── Gnawer ×3, Broodmother (needs a Brood Nest), Salamander (needs a Blasted Works)
 │               researches Rabid Fangs, Draconic Aspect
 ├── Bone Spire               (defense)
 └── Blood Altar ── Souldrinker, Hellpriest, Drudge Imp
      │             researches Infernal Pact
      ├── Brood Nest               (opens up Broodmothers at the Warren)
      └── Blasted Works ── Infernal Engine, Gorewheel
```

## Units

| Unit | Id | Cost | Supply | Health | Damage | Notes |
|---|---|---|---|---|---|---|
| Drudge Goblin | `drudge` | 40 | 1 | 40 | 5 melee | Worker. Sacrificed to summon each building |
| Gnawer | `gnawer` | 75 for 3 | 1 each | 35 | 6 / 0.8 s melee | Three per training, speed 125 |
| Souldrinker | `souldrinker` | 125 | 2 | 230 | 15 / 1.0 s melee | Armor 1. Heals 14 whenever any unit dies within 150 px of it |
| Hellpriest | `hellpriest` | 125 | 2 | 65 | 11 / 1.4 s, range 150 | Blood Offering; the Rite with the Infernal Pact |
| Drudge Imp | `imp` | 75 | 1 | 48 | 8 / 1.0 s, range 115 | Flies, speed 122. +50% damage to flyers: the Horde's cheap answer to them |
| Gorewheel | `gorewheel` | 200 | 3 | 220 | 20 / 1.6 s, melee | Armor 2, speed 128. After half a second's run its blow does +75%, and it doesn't stop: it rolls on over its target for 0.55 s at 1.45 times its pace, for 16 damage to every ground foe it crosses, then comes round again. It can't be steered while it rolls; walls, cliffs, buildings, stuns and roots stop it. Can't hit flyers (`war_wheel.gd`) |
| Salamander | `salamander` | 250 | 4 | 300 | 17 / 1.6 s, range 110 | Armor 2, speed 70. From the Warren, once there's a Blasted Works. Breathes a stream of fire that sets everything in its way alight (5 a second for 4 s). Firewake (F): 35% faster for 4 s, leaving the ground burning behind it. Draconic Aspect gives it wings (`fire_beast.gd`) |
| Wildfire | `wildfire` | 150 | 2 | 130 | 12 / 1.5 s, range 130 | Not trained anywhere at the moment. Armor 1, speed 76. Stoked: +12% attack speed with each throw, up to five; it cools if left alone. Rather than die (or told to, D) it bursts its irons, 12 damage within 38 px, and runs loose for 3 s with 60 health at 2.3 times its pace at the nearest foe, to go up for 32 damage (+6 a step stoked) across 60 px (`bound_fire.gd`) |
| Infernal Engine | `engine` | 300 | 4 | 230 | 60 / 5.2 s, range 130 to 460 | Armor 1, speed 46. Can't shoot anything nearer than 130: unanchored and ordered onto a foe that close, it backs off first (a faint ember ring shows the dead zone when selected). Shoots only anchored (E: 1.5 s to dig in, +2 armor, can't move; 1.2 s to pack up). Its fireball flies 1.9 s and comes down where the target stood: 60 to 30 damage across 55 px, +50% to buildings, then hellfire for 4 s (radius 42) that burns foes 9 a second. Can't hit flyers; needs sight of a target up a cliff |
| Broodmother | `broodmother` | 225 | 4 | 360 | 16 / 2.0 s, range 140 | Armor 1, slow. Its spit festers 4 s: anything dying festering (but a Spiderling) bursts into two Spiderlings |
| Spiderling | `broodling` | n/a | 0 | 22 | 4 / 0.7 s melee | Lives 12 s |
| Baloth | `baloth` | n/a | 6 | 800 | 32 AoE | From the Rite: three Hellpriests channel 5 s and die. Rakes with one claw, then the other, leaving rips in the air that gape on the void for half a second; every ground foe within 48 px of its target takes the full 32. (The rips are only drawn: the damage is all in the blow.) Killed, it is dragged into the rift in its own chest |

**Timed life** (Spiderlings) shows as a violet ring at the unit's feet that drains away and flickers in its
last 3 s. A unit festering with ichor wears a pulsing green web. When it runs out, the unit crumbles to dust. That doesn't count as a kill.

## Abilities and upgrades

- **Blood Offering** (Hellpriest, F, range 170, 15 s cooldown). Click one of your own units
  (not a Drudge). The Hellpriest follows it if it moves, then brings the knife down. The unit
  dies, and every one of your units within 130 px goes into a **Bloodlust** for 10 s: +50%
  attack speed and +30% speed, shown as a red haze and rising drops of blood. With no one
  there the spell fizzles and its cooldown comes straight back. A Gnawer is
  the cheapest offering.
- **Rabid Fangs** (Warren, 100, 50 s). Gnawers get +2 damage and +10 health. Their eyes
  burn red.
- **Draconic Aspect** (Warren, 200, 80 s; needs a Blasted Works). Salamanders grow wings and fly.
- **Infernal Pact** (Altar, 250, 90 s). Three Hellpriests selected together can perform the Rite
  (R) and summon a Baloth.

## Look and sound

Goblin green hide, soot, rusted iron, bone and dried blood, lit by an angry red hellfire with
cold violet for shadow magic. Team colour is on rags, hoods, banners and war paint. The models
are in `art/blender/` (`abyssal.py` holds the shared palette and the goblin head;
`abyssal_buildings.py` the buildings and their rift stages). The sounds are in
`art/audio/make_sfx.py`: `cackle` (ready), `gnaw`, `soul_claw`, `soul_sip`, `engine_launch`, `engine_fall`, `engine_impact`, `engine_setup`, `engine_pack`,
`brood_spit`, `brood_hit`, `hellbolt`, `hellbolt_hit`, `offering_charge`, `offering` and
`pit_summon`.

## AI

The AI summons Totems ahead of supply, Warrens and Blood Altars (three per Hellmaw), a Nest and a
Bone Spire at each base, and a Blasted Works once it has three Warrens and Altars. It keeps a couple of spare Drudges, since every building costs one.

- **Army mix:** Souldrinkers at the core, Gnawers swarming round them (two for each Souldrinker
  and a few more), a Hellpriest for every five fighters, a Broodmother for every seven and an
  Infernal Engine for every six. The Horde
  waits for a wave 4 units bigger than the others.
- **Engines:** an Engine digs in by itself when a foe comes into reach, holds while it has
  something to shoot, and packs up to move on when nothing is left in reach.
  Ordered onto a target out of its reach (or too close), a dug-in Engine packs up, moves into range and digs in again.
- **Blood Offering:** Hellpriests offer up units that are nearly spent (badly hurt)
  in the thick of a fight, where the Bloodlust catches five or more of their comrades.
- **The Rite:** with the Pact, three Hellpriests out of the fight become a Baloth.

It sends up a Drudge Imp for every enemy flyer, and one besides for every five fighters; builds a Gorewheel for
every five and, once it has a Blasted Works, trains a Salamander for every eight.
