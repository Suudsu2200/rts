# The Abyssal Horde

> Under the mountains there is a pit with no bottom, and things climb out of it. Goblins come
> first, by the thousand, whipped on by the demons who rule them. Behind them come plague
> rats the size of dogs, spirits of living fire and bloated broodmothers. Their priests
> know the old pacts, and when three of them give their lives, a Baloth answers.

The third playable race. The Humans build, the Faedrel grow, and the Horde **summons**. It
plays as a swarm: cheap units, units that fester and rot, and units given up for power.

- **Summoned, not built.** A Drudge walks to the spot and is thrown into the pit. The building
  claws its way up out of a hellfire rift by itself, and the Drudge is gone.
- **Rot and spawn.** Gnawers come three to a litter; once wounded, the wound festers and they
  rot away at 2 health a second. Broodmothers' ichor makes the dead burst into Spiderlings,
  which live 12 s. Neither uses supply, so the Horde can field far more bodies than its supply shows.
- **Wildfires.** Fire spirits that, when they fall, flare up and charge the nearest foe to burst on it.
- **Sacrificial bloodlust.** Hellpriests sacrifice their own units to drive the rest into a
  Bloodlust. With Death Frenzy, every death in battle does the same on a smaller scale.
- **Demon overlords.** Three Hellpriests sworn to the Infernal Pact channel for 5 s and give
  their lives to summon a Baloth. This is the Rite the Humans' Mages used to know.

Ids are in brackets. Building ids have no underscores. Numbers use the same scale as the other
races in `unit_types.gd`.

---

## Economy

**Goblin Drudges** [`drudge`] are the workers. They mine the blue crystals and carry them home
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
| Hellmaw | `hellmaw` | 3 | 400 | 71 | 1400 | HQ. Trains Drudges, drop-off, 15 supply |
| Skull Totem | `totem` | 1 | 100 | 20 | 300 | 8 supply |
| Goblin Warren | `warren` | 2 | 150 | 40 | 900 | Gnawers; Rabid Fangs |
| Bone Spire | `bonespire` | 1 | 125 | 32 | 380 | Defense: 11 damage, range 175. Needs a Warren |
| Blood Altar | `altar` | 2 | 150 | 45 | 750 | Wildfires, Hellpriests; Death Frenzy, Infernal Pact. Needs a Warren |
| Brood Nest | `nest` | 2 | 200 | 50 | 900 | Broodmothers. Needs an Altar |

```
Hellmaw ── Goblin Drudge
Skull Totem                  (supply)
Goblin Warren ── Gnawer ×3
 │               researches Rabid Fangs
 ├── Bone Spire               (defense)
 └── Blood Altar ── Wildfire, Hellpriest
      │             researches Death Frenzy, Infernal Pact
      └── Brood Nest ── Broodmother (the dead she has spat on burst into Spiderlings)
```

## Units

| Unit | Id | Cost | Supply | Health | Damage | Notes |
|---|---|---|---|---|---|---|
| Goblin Drudge | `drudge` | 40 | 1 | 40 | 5 melee | Worker. Sacrificed to summon each building |
| Gnawer | `gnawer` | 75 for 3 | 0 | 35 | 6 / 0.8 s melee | Three per training, speed 125. Once hurt, rots at 2 health a second |
| Wildfire | `wildfire` | 125 | 2 | 140 | 12 / 1.3 s, range 130 | Falling (or on Immolate, E) it flares to 60 health and charges the nearest foe for 2 s: reaching it, it bursts for 45 within 60 px; shot down first, nothing |
| Hellpriest | `hellpriest` | 125 | 2 | 65 | 11 / 1.4 s, range 150 | Blood Offering; the Rite with the Infernal Pact |
| Broodmother | `broodmother` | 225 | 4 | 360 | 16 / 2.0 s, range 140 | Armor 1, slow. Its spit festers 4 s: anything dying festering (but a Spiderling) bursts into two Spiderlings |
| Spiderling | `broodling` | n/a | 0 | 22 | 4 / 0.7 s melee | Lives 12 s |
| Baloth | `baloth` | n/a | 6 | 800 | 32 AoE | From the Rite: three Hellpriests channel 5 s and die |

**Timed life** (Spiderlings) shows as a violet ring at the unit's feet that drains away and flickers in its
last 3 s. A rotting Gnawer drips sickly green; a unit festering with ichor wears a pulsing green web; a charging Wildfire blazes, a fuse ring burning down at its feet. When it runs out, the unit crumbles to dust. That doesn't count as a kill.

## Abilities and upgrades

- **Blood Offering** (Hellpriest, F, range 170, 15 s cooldown). Click one of your own units
  (not a Drudge). The Hellpriest follows it if it moves, then brings the knife down. The unit
  dies, and every one of your units within 130 px goes into a **Bloodlust** for 10 s: +50%
  attack speed and +30% speed, shown as a red haze and rising drops of blood. With no one
  there the spell fizzles and its cooldown comes straight back. A rotting Gnawer is
  the ideal offering.
- **Rabid Fangs** (Warren, 100, 50 s). Gnawers get +2 damage and +10 health. Their eyes
  burn red.
- **Death Frenzy** (Altar, 150, 60 s). Whenever one of your units is killed by a foe, your units
  within 100 px go into a Bloodlust for 3 s.
- **Infernal Pact** (Altar, 250, 90 s). Three Hellpriests selected together can perform the Rite
  (R) and summon a Baloth. A Hellpriest who knows it has a burning sigil turning at its feet.

## Look and sound

Goblin green hide, soot, rusted iron, bone and dried blood, lit by an angry red hellfire with
cold violet for shadow magic. Team colour is on rags, hoods, banners and war paint. The models
are in `art/blender/` (`abyssal.py` holds the shared palette and the goblin head;
`abyssal_buildings.py` the buildings and their rift stages). The sounds are in
`art/audio/make_sfx.py`: `cackle` (ready), `gnaw`, `wildfire_throw`, `wildfire_hit`, `wildfire_flare`, `wildfire_burst`,
`brood_spit`, `brood_hit`, `hellbolt`, `hellbolt_hit`, `offering_charge`, `offering` and
`pit_summon`.

## AI

The AI summons Totems ahead of supply, Warrens and Blood Altars (three per Hellmaw), a Nest and a
Bone Spire at each base. It keeps a couple of spare Drudges, since every building costs one.

- **Army mix:** Wildfires at the core, Gnawers swarming round them (two for each Wildfire and a
  few more), a Hellpriest for every five fighters and a Broodmother for every seven. The Horde
  waits for a wave 4 units bigger than the others.
- **Immolate:** a badly hurt Wildfire with foes close goes up at once.
- **Blood Offering:** Hellpriests offer up units that are nearly spent (badly hurt)
  in the thick of a fight, where the Bloodlust catches five or more of their comrades.
- **The Rite:** with the Pact, three Hellpriests out of the fight become a Baloth.
