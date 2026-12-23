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
		"desc": "Steel, faith and fire. Humans hold the line with Swordsmen and Archers, heal with Clerics, call down Starfall with their Mages, and raise beasts in the Bestiary. Their darkest secret is the Forbidden Rite, three Mages given up to summon a Baloth.",
		"traits": ["Sturdy infantry and strong upgrades from the Armory",
				"Mages, Salamanders and Horsemen for every kind of fight",
				"The Forbidden Rite: trade three Mages for a Baloth"],
		"roster": ["worker", "swordsman", "archer", "cleric", "mage", "horseman", "salamander", "baloth"],
		"crest": [Color(0.18, 0.32, 0.7), Color(0.95, 0.8, 0.4)],
	},
	"faedrel": {
		"name": "Faedrel",
		"tagline": "The Wild Courts",
		"desc": "Magic entwined with nature. The Faedrel plant seeds that grow into buildings on their own, spread the glowing Bloom (their units heal and run faster on it), and field dire wolf packs, thorn-throwing Dryads, Fae and Wisps on the wing, and Treefolk that root themselves in.",
		"traits": ["Grown, not built: Mycolids plant a seed and go back to mining",
				"The Bloom heals and hastens your army at home",
				"Packs, fliers, Entangle and Treefolk that root in place"],
		"roster": ["mycolid", "wolf", "dryad", "fae", "wisp", "treant"],
		"crest": [Color(0.12, 0.42, 0.24), Color(0.35, 1.0, 0.75)],
	},
}
