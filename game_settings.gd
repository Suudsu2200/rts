class_name GameSettings
## Choices made in the main menu (menu.gd) that the game reads when it starts (main.gd).

## The human player's race: a key of RACES.
static var race := "human"

## The playable races, in the order the menu lists them. roster: unit type ids paraded on the
## menu, in order. crest: the colours of its banner.
const RACES := {
	"human": {
		"name": "Human",
		"tagline": "The Kingdoms of Men",
		"desc": "Steel, faith and fire. Humans hold the line with Swordsmen and Archers, heal with Clerics, call down Starfall with their Mages, raise Arcane Tempests whose lightning rakes across whole companies, and raise beasts in the Bestiary. Their Mages can fold space itself, blinking a whole company across the field.",
		"traits": ["Sturdy infantry and strong upgrades from the Armory",
				"Mages, Tempests and Grey Hawks for every kind of fight",
				"Dimensional Blink: Mages carry the army across the field"],
		"roster": ["worker", "swordsman", "archer", "cleric", "mage", "golem", "seraphim", "descended", "grey_hawk", "bear", "paragon_swordsman", "paragon_archer", "paragon_mage", "paragon_cleric"],
		"crest": [Color(0.18, 0.32, 0.7), Color(0.95, 0.8, 0.4)],
	},
	"faedrel": {
		"name": "Faedrel",
		"tagline": "The Wild Courts",
		"desc": "Magic entwined with nature. The Faedrel plant seeds that grow into buildings on their own, spread the glowing Bloom (the Moonwell's blessings work on units standing in it), and field dire wolf packs, Fae on the wing, thorn-throwing Dryads and line-breaking Centaurs from the Enchanted Grove, Wisps to scout, and Treefolk that root themselves in.",
		"traits": ["Grown, not built: Mycolids plant a seed and go back to mining",
				"Moonwell blessings empower your army on the Bloom",
				"Packs, fliers, Entangle, armor-breaking Centaurs and Treefolk that root in place"],
		"roster": ["mycolid", "wolf", "fae", "dryad", "centaur", "wisp", "treant", "gryphon", "hart"],
		"crest": [Color(0.12, 0.42, 0.24), Color(0.35, 1.0, 0.75)],
	},
	"abyssal": {
		"name": "Abyssal",
		"tagline": "The Horde Below",
		"desc": "Goblins, demons and monstrous vermin, whipped on by their overlords. The Horde throws a Drudge into the pit for every building it summons, floods the field with litters of plague rats, sends in Souldrinkers that feed on the dying, sends up Drudge Imps after anything that flies, shells the enemy with its Infernal Engines, drives Gorewheels through whatever is left, looses Salamanders that burn everything in their way, and its Hellpriests offer up their own for a Bloodlust. Three Hellpriests sworn to the Infernal Pact can summon a Baloth.",
		"traits": ["Summoned, not built: each building costs a Drudge's life",
				"Rat swarms, Spiderlings bursting from the dead, Souldrinkers that feed on the fallen",
				"Blood Offering, and the Baloth of the Pact"],
		"roster": ["drudge", "gnawer", "souldrinker", "hellpriest", "imp", "broodmother", "engine", "gorewheel", "salamander", "baloth"],
		"crest": [Color(0.32, 0.05, 0.04), Color(1.0, 0.4, 0.1)],
	},
}
