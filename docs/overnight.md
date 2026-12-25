# The night of 25 December

Everything below is on the branch **`overnight`** (it starts from `dryad`; `master` hasn't been touched), one commit
for each change. **None of it has been run in Godot**: there's no Godot on the machine I work on. The code has
been through a syntax check and read over by hand, every sound and sprite it asks for exists, and the films are
drawn from the game's own art and timings by a script of mine that copies its effects.

**To try it all at once: branch `try-me`.** That's `overnight` with `texture-memory` and `calm-terrain` merged in.

![Everybody](pictures/everybody.jpg)

## Changes to the rules

These are the ones to look at first, because they change how the game plays. The numbers are guesses to start from.

| Change | Commit | What it does |
|---|---|---|
| **Imp** (Blood Altar, 75) | `b5532fe` | The Horde's first flyer. 8 damage at range, half as much again to flyers |
| **Gorewheel** (Blasted Works, 200) | `b5532fe` | Melee. With a run-up it does +75% and rolls on over everyone behind its target, 16 damage each, then comes round again. Can't be steered while it rolls. Can't hit flyers |
| **Wildfire** (Blasted Works, 150) | `b5532fe`, `8b83274` | Back, and rewritten. Each throw makes it 12% faster, up to five. It bursts its irons rather than die, and runs loose for 3 s to blow up on the nearest foe: 32 damage, and 6 more for every step it was stoked |
| **Runestone Golem** (Wizard's Tower, 275) | `3655760` | Hurls a boulder that lands where its target stood and rolls 150 px on: 26 damage, falling to 13. Can't hit flyers |

The computer players build all four. **To take one out:** delete its name from its building's `trains` list in
`unit_types.gd`, and the `pick = "..."` (for the Golem, `queue_unit(b, "golem")`) lines that name it in `main.gd`.

On your question: the Abyssals *could* shoot up before, but only with Hellpriests, Broodmothers and Bone Spires.

![Imp](pictures/imp.jpg)
![Gorewheel](pictures/gorewheel.jpg)
![Wildfire](pictures/wildfire-loose.jpg)
![Golem](pictures/golem.jpg)

## Changes you only see and hear

| Change | Commit |
|---|---|
| **Souldrinker** rebuilt: a starved, horned thing in a rotted shroud | `5c7d056` |
| **Wildfire** rebuilt, then put in chains with a ball to drag | `9c1bcb3`, `8b83274` |
| **Hellpriest** rebuilt: a bent goblin under a horned skull, throwing burning skulls. Drawn a little bigger | `fe9e4c8` |
| **Gnawer, Spiderling, Broodmother**: how they move and bite. Their looks haven't changed | `62418b5` |
| **Grove Tender** rebuilt: a walking hillock of leaves with a bird in his antlers. Sounds of his own. Drawn a little bigger. The Dryad's throw lost its creak here | `33e0080` |
| **Fae and Wisp**: they flit, and leave stars and light behind them. A Fae's shot now leaves from her hand | `b5532fe` |
| **Two deaths**: the Dryad goes into bloom, the Souldrinker turns to stone and shatters | `dfb6636` |
| **Heartgrove**: the Z runes are gone | `8208337` |
| **Mycolid and Goblin Drudge** rebuilt, with a proper swing to their work. The Drudge is drawn a little bigger | `ff14def` |
| **Explosions**: a rolling wall of fire where there was a flat orange disc | `8b83274` |
| **Entangle, Blood Offering, Battle Screech, order markers** redrawn | `aec8124`, `2a0c75a` |

![Two deaths](pictures/unique-deaths.jpg)
![Souldrinker](pictures/souldrinker.jpg)
![Hellpriest](pictures/hellpriest.jpg)
![Grove Tender](pictures/tender.jpg)
![Wildfire before and after](pictures/wildfire.jpg)
![The brood](pictures/brood.jpg)
![Workers](pictures/workers.jpg)
![Entangle](pictures/entangle.jpg)

## Only an idea so far

**A Human beast, if the Salamander goes to the Abyssals:** [bestiary.md](bestiary.md), three candidates with pictures
(`217d31b`). I'd pick the Dawnlion. Nothing in the game has changed for this.

## Undoing things

- **All of it:** stay on `dryad`, or go back to it.
- **Everything after a certain point:** `git checkout <commit>` to try it as it was then. The commits are in the order they
  were made: `5c7d056`, `9c1bcb3`, `fe9e4c8`, `62418b5`, `33e0080`, `b5532fe`, `3655760`, `8b83274`, `dfb6636`, `217d31b`,
  `8208337`, `ff14def`, `aec8124`, `2a0c75a`.
- **One change:** I tried `git revert` on each by itself. It works straight off for `ff14def` (the workers), `8208337`
  (Heartgrove), `dfb6636` (the two deaths) and `217d31b` (the pictures of beasts). For `aec8124` (spells), revert
  `2a0c75a` first. The others share files with what came after them, so git will ask you to sort out the clash; ask me
  and I'll do it.
- **Just how a unit moves:** delete its line from `TYPES` in `unit_feel.gd`. It goes back to the plain attack animation.

## When you're home

1. Open `try-me` in the editor and let it import the new pictures and sounds. That will take a while the first time.
2. Things I'd check first, since they're new rules and never ran: a Gorewheel charging into a crowd, and into a wall; a
   Golem's boulder against a building; a Wildfire dying.
3. For multiplayer: every new rule runs on the logic step with nothing random in it. They live in `war_wheel.gd`,
   `golem_stone.gd` and `bound_fire.gd`, with small hooks in `unit.gd` and `main.gd`, which is where a merge with
   your home branch will clash if it clashes anywhere.
