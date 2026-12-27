extends Node2D
## A unit. Belongs to one player, follows RTS orders and automatically engages
## enemies when idle or attack-moving. Workers also gather minerals and construct buildings.

const UnitTypes = preload("res://unit_types.gd")
const Disc = preload("res://disc.gd")
const UnitFeel = preload("res://unit_feel.gd")
const FireBeast = preload("res://fire_beast.gd")
const Bulwark = preload("res://bulwark.gd")
const Hart = preload("res://hart.gd")
const Herd = preload("res://herd.gd")
const Midtier = preload("res://midtier.gd")
const Wilds = preload("res://wilds.gd")
const Veterans = preload("res://veterans.gd")
const Paragon = preload("res://paragon.gd")
const ParagonFeats = preload("res://paragon_feats.gd")
const Seraph = preload("res://seraph.gd")
const BoundFire = preload("res://bound_fire.gd")
const CHARGE_GOES := 0.35    # s the light takes to go out of an Arcane Tempest
const StormLash = preload("res://storm_lash.gd")
const WarWheel = preload("res://war_wheel.gd")
const Tempest = preload("res://tempest_fx.gd")

enum Order { IDLE, MOVE, ATTACK_MOVE, ATTACK, PROTECT, GATHER, RETURN, BUILD, CAST, PLACE, RITE, BLINK, CROWN }

const PROTECT_LEASH := 260.0  # protecting units won't chase targets further than this from their ward

const RADIUS := 10.0  # typical radius (click/spacing reference); each type sets its own
const ACCEL := 400.0  # the big ones: up to full speed in about a fifth of a second
const TURN := 15.0       # radians a second it turns at: about-face in a fifth of a second (TURN_BIG: something big)
const TURN_BIG := 10.0
## Men are drawn standing up, so one just below another on the screen covers him up. Hand to hand, distance up and down
## the screen counts for this much of what it does across it: they stand (and reach) that much further apart.
const TALL := 0.82
const GRIP := 4.0       # px (see _grip)
const QUICK := 1400.0 # everybody else: as good as at once, so a step taken between two blows is a whole step
const RETARGET_INTERVAL := 0.3

const MINE_TIME := 2.0     # seconds to mine one load (StarCraft II: ~2 s on Faster)
const CARRY := 5           # minerals per trip
const INTERACT := 10.0     # edge-to-edge distance at which a worker can mine, drop off or build

# Per-unit stats, set from unit_types.gd by set_type().
var type_id := "archer"
var is_worker := false
var max_hp := 45.0
var armor := 0.0
var damage := 6.0
var attack_cooldown := 0.61
var attack_range := 130.0
var speed := 82.0
var sight := 234.0
var supply := 1
var heal_rate := 0.0    # hp per second healed; > 0 for clerics, which heal instead of attacking
var heal_range := 0.0
var aggro_range := 220.0
# Armory upgrades (apply_upgrade).
var variant := ""          # "" or UnitTypes.UPGRADE_VARIANT: draws the upgraded sprites
var _tdef: Dictionary = {}  # this unit's type (UnitTypes), kept to hand for drawing
var _sheets := {}           # animation name -> its sprite sheet's textures (UnitTypes.sheet_textures)
var heal_targets := 1      # allies a cleric heals at once
var heal_factor := 1.0     # fraction of heal_rate each gets when healing several
var unarmored_bonus := 0.0 # extra damage (fraction) against units with no armor
var leash_range := 320.0

var is_building := false
var game  # main.gd
var player_id := 0
var color := Color.WHITE
var radius := RADIUS
var hp := 45.0
var dead := false
var kills := 0:
	set(v):
		var more: bool = v > kills
		kills = v
		if more and game != null and game.veterans:
			Veterans.grew(self)
var rank := 0            # and what that's made of it (veterans.gd)
var epithet := ""        # the name it's earned
var escort: Node2D = null  # the friendly unit we're protecting (Order.PROTECT)
var _escort_offset := Vector2.ZERO  # x: angle from the ward's back (radians), y: distance
var selected := false:
	set(value):
		selected = value
		queue_redraw()

var order: Order = Order.IDLE
## Orders given with Shift wait their turn here, each started once the one before is done:
## dictionaries {kind: "move" / "attack_move" / "attack" / "gather" / "return" / "build" /
## "protect", point or target}. See order_cmd.
var cmd_queue: Array = []
var goal := Vector2.ZERO
var target: Node2D = null

# Worker state.
var mineral = null       # the field we're gathering from (GATHER / RETURN)
var carrying := 0        # minerals in hand
var carries_essence := false   # or it's out of a pool
var build_site = null    # the building we're constructing (BUILD)
var _mine_time := 0.0    # > 0 while mining
var _resume_mineral = null  # field to go back to after finishing a building
## A building this worker is on its way to put down (Order.PLACE): {"kind": "place", type,
## cell (top-left), point (footprint centre), paid, resume (field to go back to)}. The building
## only appears once the worker gets there; its cost is set aside when ordered and handed
## back if the plan is dropped (another order, death, or the spot is blocked on arrival).
var plan := {}
var rite = null             # the Forbidden Rite this Mage is part of (main.gd start_rite), or null
var rite_spot := Vector2.ZERO
var blink_cd := 0.0          # Mages: seconds until Dimensional Blink can be used again
var blink_to := Vector2.ZERO # where the Blink being channelled lands
var _blink_t := 0.0          # seconds of channelling left

var _cooldown := 0.0
var _retarget := 0.0
var _shot_time := 0.0
var _shot_total := 0.08  # how long the current shot is drawn (arrows fly for longer)
var _shot_to := Vector2.ZERO
var _fire_anim := 0.0  # 1 right after firing, eases to 0 (recoil / lunge, muzzle flash)
var _hit_flash := 0.0  # 1 right after taking damage, fades fast
var _healing := false  # healing `target` this frame (draws the beam)
var _heal2 = null       # the second ally a Blessed Silver cleric heals
var _healing2 := false  # healing _heal2 this frame
var _heal2_scan := 0.0  # seconds until we look for a second ally again
var _front_wait := 0.0  # seconds spent touching our mineral field from the wrong side
var _work_anim := 0.0  # timer for the mining / hammering animation
var _working := false  # mining or constructing this frame (plays the work loop)
var _was_working := false
var _work_clock := 0.0  # seconds into the work loop
var _facing := Vector2.RIGHT
var _look := Vector2.RIGHT   # the way it's drawn facing: it comes round to _facing, quickly, never in one jump
var _stuck := 0.0
var _last_dist := INF

# Pathfinding state.
const NAV_INTERVAL := 0.2
var _path := PackedVector2Array()
var _path_idx := 0
var _path_dest := Vector2.INF
var _nav_timer := 0.0
var _direct := true
var accel := QUICK
var _had_target := false  # it was after somebody last tick
var _speed := 0.0
var _moved := false
var _bend := 0.0            # which side it's going round comrades in its way: 1, -1, or 0 for nobody in the way (_go_round)
var _wait := 0.0            # s left stood ready behind the line, there being no way through (_press)
var _press_t := 0.0
var _walk_at := Vector2.ZERO  # where it was when its legs last moved, and how fast it's really been getting along
var _pace := 0.0
var was_at := Vector2.ZERO   # where it was at the last tick (health_bars.gd follows it between the two)
var _press_from := Vector2.ZERO
var _finding := 0.0         # s it's spent stepping aside to find itself room, by a foe it's reached (_make_room)
var _swing_on := 0         # who the blow it has begun is meant for (instance id), 0 for none (see swinging)
var _set := false           # in reach of its foe and facing him: nobody moves it from there (planted)
var _walk := -1.0       # position in the walk cycle (0..1); negative while standing
var _walk_hold := 0.0   # keeps the walk going through brief pauses so it doesn't flicker
var lash := {}         # an Arcane Tempest's last strike (storm_lash.gd)
var cloud := {}        # and the small cloud that comes out of, or is about to
var charge := 0.0      # how worked up it is, for the next: 1 and it strikes
var _raising := false  # still at it this tick; if it isn't, and it isn't striking, that goes again
var _attack_age := 99.0 # seconds since the last attack (plays the attack animation)
var charge_bonus := 0.0    # extra damage (fraction) of a blow that ends a charge...
var charge_time := 0.0     # ...of at least this many seconds at a run
var _charge := 0.0         # seconds of running behind it now
var _charge_from := Vector2.ZERO  # where it was last tick
var _seraph = null       # a Seraphim's Descend (seraph.gd)
var _hart = null         # the White Hart, and what he's in the middle of (hart.gd)
var _crown = null        # a soldier taking the crown at the Argent Vigil, or wearing it (paragon.gd)
var crown_at = null      # the Vigil he's on his way to (Order.CROWN)
var surge := 0.0         # s left of being led in a charge by a Paragon
var held_on := 0.0       # s left of being kept from dying by one (paragon_feats.gd: Hold the Vigil)
var _spared := 0.0       # s until it's shown again that it was
var _bulwark = null      # a Bear, and whom he's guarding (bulwark.gd)
var guarded := 0.0       # s left of being looked after by a Bear, and which one
var guarded_by = null
var veiled := 0.0        # s left under the White Hart's veil (herd.gd)
var thin := 1.0          # how solid a White Hart is: he fades when somebody's behind him
var _thin_check := 0.0
var _thin_to := 1.0
var _fire = null         # a Wildfire's heat, and its irons (bound_fire.gd)
var _wheel = null        # a Gorewheel that has hit somebody at speed, and what happens next (war_wheel.gd)
var _beast = null        # a Salamander's breath and wake (fire_beast.gd)
var _feel = null         # how it looks and sounds in motion (unit_feel.gd), for the types that have one
var _wound := false      # wound up for a heavy blow (types with a windup): it's coming
var _winding := false    # still at it this tick; if it isn't (new order, target gone), it's called off
const HITSTOP := 0.09      # s a heavy blow and what it hits hang still at the moment of impact
var _freeze := 0.0         # s left hanging in a hitstop: drawn only, like the jolt that follows it
var _freeze_at := Vector2.ZERO
var _freeze_anim := []
var _freeze_facing := Vector2.RIGHT
var _freeze_jolt := Vector2.ZERO
var _thrown := Vector2.ZERO  # how much further it has to go, thrown back (throw_back)
const BIG := 200.0        # health its kind starts with, from which it's too big to be knocked about by a blow (jolt, hitstop)
var big := false
var _jolt := Vector2.ZERO  # knocked back by a heavy blow: drawn only, settles in a moment
var _cast_clock := 0.0  # runs the healing cast loop
var _heal_sound := 0.0  # seconds until the healing chime plays again

# Abilities (the Mage's Starfall).
var ability := ""         # id in UnitTypes.ABILITIES, or "" for none
var ability_cd := 0.0     # seconds until the ability can be used again
var cast_on = null         # a Blood Offering's chosen victim: the cast follows it if it moves
var _cast_t := -1.0       # seconds into the cast animation; negative while not casting
var _wall = null             # the dome (midtier.gd) that's in the way of the shot now in flight
var lurking := false         # in tall grass, and nobody's found it (wilds.gd)
var marked := 0.0            # s an Outrider's pennon is still in it
var marked_by := -1
var mark_share := 0.0
var dome := -1.0             # what a Stone Saint's dome can still take (-1: never raised, 0: broken)
var dome_hit := 99.0         # s since it was struck
var dome_since := 0.0        # when it goes up, by _cast_clock
var _orb_target: Node2D = null  # what the orb in flight will hit (shot_style "orb")
var by_hand := false      # this blow is the sword itself, not what it throws (the type's "by_hand")
var _hover_phase := 0.0   # offsets each floater's bob so a group doesn't bob in step

## Flying units (Salamanders with Draconic Aspect) fly straight over cliffs, forest, buildings
## and other units, see over cliff edges, and can only be hit by ranged attacks (not by melee
## units or workers, which can't reach up).
var flying := false
var phasing := false        # passes through other units (the Baloth)
var scout := false          # can't attack at all (the Wisp): attack orders become moves
var building_bonus := 0.0   # extra damage to structures, as a fraction
const FLY_LIFT := 22.0      # how high above its shadow a flyer is drawn
var _burn_time := 0.0      # seconds left burning
var _burn_dps := 0.0
var _burn_by := -1         # player who set it alight (gets the kill)

# The Faedrel (docs/faedrel.md).
var race := "human"
var slow := 0.0             # our attacks slow what they hit by this fraction...
var slow_time := 0.0        # ...for this long
var bounces := 0            # Fae: how many more foes our bolt leaps to
var _slowed := 0.0          # seconds left slowed, and by how much
var _slowed_by := 0.0
var _stunned := 0.0         # seconds left stunned (Battle Screech): can't move, attack or cast
var _held := 0.0            # seconds left held fast by Entangle's roots (can't move)
var rooted := false         # a Treefolk with its roots sunk in (Root): can't move, tougher
var life := 0.0            # Abyssal timed units: seconds left before it drops dead (0: no limit)
var life_max := 0.0
var _hits_air := false     # the type's hits_air (melee that can strike flyers), cached
var _no_air := false       # the type's no_air (a ranged unit that can't shoot flyers: the Infernal Engine)
var min_range := 0.0       # the type's min_range: it can't shoot anything nearer (gap) than this
var _deploy := 0.0         # Infernal Engine: seconds left driving its stakes in or pulling them up
var march_speed := 0.0     # AI waves: on an attack-move with nothing to fight, go no faster than this (0: no cap)
var rush_left := 0.0       # Wildfire: seconds left in its last flaming charge (> 0 while charging)
var _rushed := false       # it has had its charge (the next death is the real one)
var _spent := false        # dying on purpose (burst or burnt out): no charge
var _infested := 0.0       # seconds left festering with a Broodmother's ichor
var infest_by := -1        # the player whose Spiderlings burst out if it dies festering
var _bloodlust := 0.0      # seconds left in a Bloodlust (Blood Offering)
var _bloodlust_haste := 0.0
var _bloodlust_speed := 0.0
var bloom_aura := 0.0      # carries the Bloom this far round it (the Grove Tender, on hold)
var root_bloom := 0.0      # spreads the Bloom this far round it while rooted (Treefolk)
var _on_bloom := false      # standing on our own Bloom (faster, regrowing); checked every so often
var _bloom_check := 0.0


## Applies an Armory upgrade if it's for this unit's type (spawn_unit applies the ones already
## researched; on_research_done the new one to every unit out).
func apply_upgrade(id: String) -> void:
	var up: Dictionary = UnitTypes.UPGRADES[id]
	if up.unit != type_id and up.unit != _tdef.get("was", "-"):  # (a Paragon keeps what he was given before)
		return
	max_hp += up.get("hp", 0)
	hp += up.get("hp", 0)
	heal_targets = up.get("heal_targets", heal_targets)
	heal_factor = up.get("heal_factor", heal_factor)
	unarmored_bonus += up.get("unarmored_bonus", 0.0)
	attack_cooldown *= up.get("cooldown_mult", 1.0)
	damage += up.get("damage", 0)
	armor += up.get("armor", 0)
	attack_range += up.get("range", 0)
	slow = up.get("slow", slow)
	bounces += up.get("bounces", 0)
	if life_max > 0.0:
		life += up.get("life", 0.0)
		life_max += up.get("life", 0.0)
	if up.get("flying", false):
		flying = true
		z_index = 2  # drawn over everything on the ground
	if up.get("visual", true) and up.unit == type_id:
		variant = UnitTypes.UPGRADE_VARIANT
		_sheets.clear()
	queue_redraw()


## Damage one of our attacks does to t before armor (Deadly Shot hits unarmored units harder).
func attack_damage(t) -> float:
	var pack: float = UnitTypes.get_type(type_id).get("pack", 0.0)
	if pack > 0.0:
		return damage * (1.0 + pack_bonus(pack))
	if building_bonus > 0.0 and t.is_building:
		return damage * (1.0 + building_bonus)
	if unarmored_bonus > 0.0 and not t.is_building and t.armor <= 0.0:
		return damage * (1.0 + unarmored_bonus)
	var air: float = _tdef.get("air_bonus", 0.0)
	if air > 0.0 and not t.is_building and t.flying:
		return damage * (1.0 + air)
	var armored: float = UnitTypes.get_type(type_id).get("armored_bonus", 0.0)
	if armored > 0.0 and not t.is_building and t.armor >= 1.0:
		return damage * (1.0 + armored)
	return damage


## Running flat out for long enough that its next blow lands with the charge behind it.
func is_charging() -> bool:
	return charge_bonus > 0.0 and _charge >= charge_time


## Pack Hunt: the damage bonus (fraction) from other units of our type close by.
func pack_bonus(per := -1.0) -> float:
	var t := UnitTypes.get_type(type_id)
	if per < 0.0:
		per = t.get("pack", 0.0)
	if per <= 0.0 or game == null:
		return 0.0
	var n := 0
	for o in game.units_near(position, t.pack_range):
		if o != self and o.type_id == type_id and o.player_id == player_id:
			n += 1
	return minf(n * per, t.pack_max)


## Slows us by `amount` (a fraction of our speed) for `time` seconds; a stronger slow wins.
func apply_slow(amount: float, time: float) -> void:
	if dead or flying:
		return
	if amount >= _slowed_by or _slowed <= 0.0:
		_slowed_by = amount
	_slowed = maxf(_slowed, time)


## Entangle: roots hold us where we stand for `time` seconds (flyers are out of reach).
func entangle(time: float) -> void:
	if dead or flying:
		return
	_held = maxf(_held, time)


## Battle Screech: stunned for `time` s. A cast being wound up is lost.
func stun(time: float) -> void:
	if dead:
		return
	_stunned = maxf(_stunned, time)
	if order == Order.CAST or order == Order.BLINK:
		_cast_t = -1.0
		order = Order.IDLE


## How far round it this unit spreads its side's Bloom right now (0: none).
func bloom_reach() -> float:
	return root_bloom if rooted else bloom_aura


func is_held() -> bool:
	return _held > 0.0 or rooted or _deploy > 0.0


## Treefolk: sink the roots in (or pull them up). Infernal Engine: anchor (or pull the stakes up),
## which takes ABILITIES.anchor.deploy (or .pack) seconds, held in place meanwhile.
func set_rooted(on: bool) -> void:
	if not (ability in ["root", "anchor", "aegis"]) or on == rooted:
		return
	var ab: Dictionary = UnitTypes.ABILITIES[ability]
	rooted = on
	armor += ab.armor if on else -ab.armor
	if ability == "anchor":
		_deploy = ab.deploy if on else ab.pack
		if on:
			_cooldown = minf(_cooldown, ab.deploy + 0.15)  # loose the first ball as soon as it's dug in
	if ability == "aegis":
		_deploy = ab.deploy if on else ab.pack
		dome_since = _cast_clock + ab.deploy
		if on:
			Midtier.raise(self)
	if on:
		_speed = 0.0
		_path = PackedVector2Array()
	game.on_rooted(self, on)


## How fast we move now: slowed by thorns, quicker on our own Bloom.
func speed_now() -> float:
	var k := 1.0
	if not flying and game.terrain.is_wet(position) and not _tdef.get("hover", false):
		k *= Wilds.WADE
	if _slowed > 0.0:
		k *= 1.0 - _slowed_by
	if _on_bloom:
		k *= 1.0 + UnitTypes.BLOOM_SPEED + game.bloom_bonus(player_id, "bloom_speed")
	if _bloodlust > 0.0:
		k *= 1.0 + _bloodlust_speed
	if surge > 0.0:
		k *= 1.0 + UnitTypes.ABILITIES.lead.speed
	if _beast != null and _beast.wake > 0.0:
		k *= 1.0 + UnitTypes.ABILITIES.firewake.speed
	if rush_left > 0.0:
		k *= UnitTypes.get_type(type_id).rush_speed
	if march_speed > 0.0 and order == Order.ATTACK_MOVE and target == null:
		return minf(speed * k, march_speed)  # keeping pace with the slowest of its wave
	return speed * k


## Bloodlust (the Hellpriest's Blood Offering): attacks `haste` faster and moves
## `move` faster for `time` seconds. A stronger or longer one replaces a weaker one.
func bloodlust(time: float, haste: float, move: float) -> void:
	if dead:
		return
	_bloodlust = maxf(_bloodlust, time)
	_bloodlust_haste = maxf(_bloodlust_haste, haste)
	_bloodlust_speed = maxf(_bloodlust_speed, move)
	_cooldown = minf(_cooldown, attack_cooldown / (1.0 + _bloodlust_haste))


## Call before adding to the tree.
func set_type(id: String) -> void:
	var t := UnitTypes.get_type(id)
	type_id = id
	_tdef = t
	_feel = UnitFeel.make(self)
	_beast = FireBeast.make(self)
	_wheel = WarWheel.make(self)
	_fire = BoundFire.make(self)
	_bulwark = Bulwark.make(self)
	_hart = Hart.make(self)
	_seraph = Seraph.make(self)
	_crown = Paragon.make(self)
	_sheets.clear()
	is_worker = t.get("worker", false)
	race = t.get("race", "human")
	charge_bonus = t.get("charge_bonus", 0.0)
	charge_time = t.get("charge_time", 0.0)
	slow = t.get("slow", 0.0)
	slow_time = t.get("slow_time", 0.0)
	bounces = t.get("bounces", 0)
	if t.get("flies", false):
		flying = true
		z_index = 2
	max_hp = t.hp
	hp = max_hp
	armor = t.armor
	damage = t.damage
	attack_cooldown = t.cooldown
	attack_range = t.range
	speed = t.speed
	accel = ACCEL if float(t.hp) >= BIG or t.has("windup") else QUICK
	sight = t.sight
	supply = t.supply
	radius = t.radius
	heal_rate = t.get("heal", 0.0)
	heal_range = t.get("heal_range", 0.0)
	ability = t.get("ability", "")
	if rank > 0:
		Veterans.again(self)
	unarmored_bonus = t.get("unarmored_bonus", 0.0)
	building_bonus = t.get("building_bonus", 0.0)
	bloom_aura = t.get("bloom_aura", 0.0)
	root_bloom = t.get("root_bloom", 0.0)
	life = t.get("life", 0.0)
	life_max = life
	_hits_air = t.get("hits_air", false)
	_no_air = t.get("no_air", false)
	min_range = t.get("min_range", 0.0)
	phasing = t.get("phasing", false)
	big = float(t.hp) >= BIG
	scout = t.get("scout", false)
	aggro_range = maxf(220.0, attack_range + 60.0)
	leash_range = aggro_range + 100.0


## Only for a type with a charge to raise (an Arcane Tempest): it's quick, and has to be drawn every frame.
func _process(delta: float) -> void:
	if charge > 0.0:
		queue_redraw()
	if _look != _facing and _freeze <= 0.0:
		var before := UnitTypes.sprite_frame(_look)
		var off := _look.angle_to(_facing)
		var most := (TURN_BIG if max_hp >= BIG else TURN) * delta
		_look = _facing if absf(off) <= most else _look.rotated(signf(off) * most)
		if UnitTypes.sprite_frame(_look) != before:
			queue_redraw()


func _ready() -> void:
	_cooldown = randf() * attack_cooldown
	_hover_phase = randf() * TAU
	_retarget = randf() * RETARGET_INTERVAL
	_facing = (game.MAP_SIZE * 0.5 - position).normalized()
	_look = _facing


## Whether this unit's attacks can hit flyers: anything that shoots (not melee units or workers).
func can_hit_air() -> bool:
	return (attack_range >= 60.0 and not _no_air) or _hits_air


## Where the unit is drawn (a flyer floats above its position), for clicking on it.
func pick_point() -> Vector2:
	return position - Vector2(0.0, FLY_LIFT * 0.8) if flying else position


## Sets the unit alight: it loses dps health a second for `time` seconds, armor or not. A new
## burn replaces a weaker or shorter one.
func ignite(dps: float, time: float, by: int) -> void:
	if dead or _tdef.get("fireborn", false):
		return
	if dps >= _burn_dps or time > _burn_time:
		_burn_dps = maxf(dps, _burn_dps if _burn_time > 0.0 else 0.0)
		_burn_time = maxf(time, _burn_time)
		_burn_by = by


## Distance from a point to this unit's edge.
func edge_dist(p: Vector2) -> float:
	return p.distance_to(position) - radius


## Edge-to-edge distance to a unit, building or mineral field.
func gap_to(t) -> float:
	if attack_range < 60.0 and heal_rate <= 0.0 and not flying and t.get_script() == get_script() and not t.flying:
		return ((t.position - position) * Vector2(1.0, TALL)).length() - t.radius - radius
	return t.edge_dist(position) - radius


## True while this unit is actually travelling (used by guards to keep out of its way).
func is_walking() -> bool:
	return _speed > 5.0


## True for a worker busy with the mineral line (gatherers pass through one another).
func is_gathering() -> bool:
	return order == Order.GATHER or order == Order.RETURN


## A guard is in the way when it's close in front of its ward's direction of travel.
func _in_ward_way() -> bool:
	var rel := position - escort.position
	var ahead: float = rel.dot(escort._facing)
	return ahead > 0.0 and ahead < 70.0 and absf(rel.dot(escort._facing.orthogonal())) < radius + escort.radius + 6.0


func is_idle() -> bool:
	return order == Order.IDLE and target == null


## A player's order. Without `queued` it replaces whatever the unit was doing (and any queued
## orders); with it (Shift held) it goes to the back of the queue, or starts now if the unit
## has nothing to do.
func order_cmd(cmd: Dictionary, queued := false) -> void:
	# Mining never finishes, so a worker on the mineral line counts as free: the first Shift
	# order starts at once (and queued buildings send it back to its field afterwards).
	var busy := not is_idle() and not (is_worker and order in [Order.GATHER, Order.RETURN])
	if queued and (busy or not cmd_queue.is_empty()):
		cmd_queue.append(cmd)
		return
	clear_queue()
	_run_cmd(cmd)


## Drops the queued orders, handing back what queued buildings had set aside.
func clear_queue() -> void:
	_wait = 0.0
	for cmd in cmd_queue:
		if cmd.kind == "place":
			game.refund_plan(player_id, cmd)
	cmd_queue.clear()


func _run_cmd(cmd: Dictionary) -> void:
	var t = cmd.get("target")
	match cmd.kind:
		"move":
			command_move(cmd.point)
		"attack_move":
			command_attack_move(cmd.point)
		"attack":
			if game.is_valid_target(t):
				command_attack(t)
		"gather":
			if game.is_valid_target(t):
				command_gather(t)
		"return":
			command_return()
		"build":
			if game.is_valid_target(t) and t.constructing:
				command_build(t)
		"protect":
			if game.is_valid_target(t):
				command_protect(t)
		"crown":
			if game.is_valid_target(t):
				command_crown(t)
		"place":
			command_place(cmd)


## Where a queued order leads, for drawing the waypoint line (INF if it has no place).
static func cmd_point(cmd: Dictionary) -> Vector2:
	if cmd.has("point"):
		return cmd.point
	var t = cmd.get("target")
	if t != null and is_instance_valid(t):
		return t.position
	return Vector2.INF


func command_move(point: Vector2) -> void:
	set_rooted(false)
	_stop_work()
	order = Order.MOVE
	goal = game.terrain.nearest_open(point)
	target = null
	march_speed = 0.0
	_reset_progress()
	_look_to(goal)


func command_attack_move(point: Vector2) -> void:
	set_rooted(false)
	_stop_work()
	order = Order.ATTACK_MOVE
	goal = game.terrain.nearest_open(point)
	target = null
	march_speed = 0.0
	_retarget = randf() * 0.04  # at once, but not the whole army on the same tick
	_reset_progress()
	_look_to(goal)


## Turns the way it's been sent as the click lands, without waiting for the next tick: only when it can walk straight
## there, or it'd look one way and set off another.
## An Archer who's only just let go: he sees his arrow off before he runs. An order given meanwhile waits for it.
func _loosing() -> bool:
	return _tdef.has("hold_after") and _attack_age < float(_tdef.hold_after) - 0.005


func _look_to(point: Vector2) -> void:
	if _stunned > 0.0 or is_held() or _loosing() or position.distance_to(point) < 6.0:
		return
	if flying or game.terrain.has_los(position, point, radius):
		_facing = (point - position).normalized()
		queue_redraw()


func command_attack(t: Node2D) -> void:
	if (heal_rate > 0.0 or scout) and t.player_id != player_id:
		command_move(t.position)  # clerics and scouts can't attack: go there instead
		return
	_stop_work()
	order = Order.ATTACK
	target = t
	_reset_progress()


## It has got to its foe and stands fighting him, between blows as well: from then on it's as fixed as a rock, and
## everyone else goes round it (main.gd _sep_share).
func planted() -> bool:
	return _set and not _moved and (target != null or _attack_age < attack_cooldown)


func command_stop() -> void:
	clear_queue()
	_stop_work()
	order = Order.IDLE
	target = null


## Follow `ward` around, fighting anything that comes into aggro range near it.
func command_protect(ward: Node2D) -> void:
	set_rooted(false)
	_stop_work()
	order = Order.PROTECT
	escort = ward
	target = null
	_retarget = randf() * 0.1
	_escort_offset = Vector2(randf_range(-1.9, 1.9), randf_range(30.0, 58.0))
	_reset_progress()


## Workers: mine from `m` and carry the minerals home, over and over.
func command_gather(m) -> void:
	if not is_worker:
		command_move(m.position)
		return
	_stop_work()
	mineral = m
	target = null
	order = Order.RETURN if carrying > 0 else Order.GATHER
	_reset_progress()


## Workers: take the minerals in hand to the nearest Command Center.
func command_return() -> void:
	if not is_worker or carrying <= 0:
		return
	var m = mineral
	_stop_work()
	mineral = m
	target = null
	order = Order.RETURN
	_reset_progress()


## Workers: go and construct (or resume constructing) a building.
## Join a Forbidden Rite: go to our place in its ring and channel there (main.gd runs it).
func command_rite(r, spot: Vector2) -> void:
	clear_queue()
	_stop_work()
	rite = r
	rite_spot = spot
	target = null
	order = Order.RITE
	_reset_progress()


## Dimensional Blink: stand and channel, then main.gd's blink() carries us (and our friends
## nearby) to `to`. Any other order, or a stun, breaks the channel.
func command_blink(to: Vector2) -> void:
	clear_queue()
	_stop_work()
	target = null
	blink_to = to
	_blink_t = UnitTypes.ABILITIES.blink.channel
	order = Order.BLINK
	_reset_progress()


func blink_ready() -> bool:
	return _tdef.get("blinks", false) and blink_cd <= 0.0 and order != Order.BLINK \
			and game.players[player_id].upgrades.has("blink")


func in_rite_place() -> bool:
	return order == Order.RITE and position.distance_to(rite_spot) <= 8.0


## Walk to a planned building's spot and put it down there (see `plan`).
func command_place(cmd: Dictionary) -> void:
	if not is_worker:
		game.refund_plan(player_id, cmd)
		return
	var resume = mineral if is_gathering() else cmd.get("resume")
	_stop_work()
	cmd.resume = resume
	plan = cmd
	target = null
	order = Order.PLACE
	_reset_progress()


func command_build(site) -> void:
	if not is_worker:
		return
	var resume = mineral if is_gathering() else null
	_stop_work()
	_resume_mineral = resume
	build_site = site
	target = null
	order = Order.BUILD
	_reset_progress()


## True if this unit has an ability that's off cooldown and isn't already casting it.
func ability_ready() -> bool:
	return ability != "" and ability_cd <= 0.0 and order != Order.CAST


## Walk into range of `point` and cast our ability there.
func command_cast(point: Vector2) -> void:
	if ability == "":
		return
	_stop_work()
	order = Order.CAST
	goal = point
	cast_on = game.offering_victim(self, point) if ability == "offering" else null
	target = null
	_reset_progress()


## The White Hart's second ability: he stamps where he stands, and a thicket comes up toward `point`.
func command_wildwood(point: Vector2) -> void:
	if _hart == null or not _hart.wild_ready():
		return
	clear_queue()
	_stop_work()
	target = null
	order = Order.IDLE
	_hart.wildwood(point)
	_reset_progress()


## To an Argent Vigil whose fires are all lit, to take the crown.
func command_crown(b) -> void:
	_stop_work()
	order = Order.CROWN
	crown_at = b
	target = null
	_reset_progress()


## Leaves any mineral line / construction job (frees the field we were mining) and drops a
## cast that hasn't released its spell yet.
func _stop_work() -> void:
	_cast_t = -1.0
	if mineral != null and is_instance_valid(mineral):
		mineral.release(self)
	_mine_time = 0.0
	mineral = null
	build_site = null
	_resume_mineral = null
	if not plan.is_empty():
		game.refund_plan(player_id, plan)
		plan = {}


func take_damage(amount: float, attacker_id: int) -> void:
	if dead:
		return
	if game.invincible and player_id == game.HUMAN:
		_hit_flash = 1.0  # still flashes, so you can see it shrug the hit off
		return
	if veiled > 0.0:
		amount *= 1.0 - float(UnitTypes.ABILITIES.moonleap.get("veil_share", 0.0))
	if marked > 0.0 and attacker_id == marked_by:
		amount *= 1.0 + mark_share
	if guarded > 0.0:
		amount = Bulwark.share(self, amount, attacker_id)
	var a: float = armor + (game.bloom_bonus(player_id, "bloom_armor") if _on_bloom else 0.0)
	hp -= UnitTypes.hit_damage(amount, a)
	_hit_flash = 1.0
	_retarget = minf(_retarget, 0.05)  # hit: look round for who's doing it straight away
	if _feel != null:
		_feel.hurt()
	_hold_on()
	if hp <= 0.0:
		die(attacker_id)


## Inside a held Vigil nothing takes the last of it.
func _hold_on() -> void:
	if held_on > 0.0 and hp < 1.0:
		hp = 1.0
		ParagonFeats.spared(self)


## A Broodmother's ichor: festering for `time` s; dying meanwhile, it bursts into her Spiderlings.
func infest(time: float, by: int) -> void:
	if dead:
		return
	_infested = maxf(_infested, time)
	infest_by = by


## Wildfire: flare up and charge the nearest foe (on Immolate, or when it would have died).
func start_rush() -> void:
	if dead or _rushed or not UnitTypes.get_type(type_id).has("rush_hp"):
		return
	var t := UnitTypes.get_type(type_id)
	_rushed = true
	rush_left = t.rush_time
	hp = t.rush_hp
	_stunned = 0.0
	clear_queue()
	order = Order.IDLE
	target = game.nearest_enemy_unit(self, 700.0)
	if _fire != null:
		_fire.burst_irons()
	game.on_rush_started(self)


## The charge, every tick: run at the target and burst on contact; burn out when time's up.
func _rush_tick(delta: float) -> void:
	rush_left -= delta
	if rush_left <= 0.0:
		_spent = true
		game.on_rush_fizzled(self)
		die(-1)
		return
	if not game.is_valid_target(target) or target.is_building:
		target = game.nearest_enemy_unit(self, 700.0)
	if target == null:
		return
	if position.distance_to(target.position) <= radius + target.radius + 6.0:
		_spent = true
		game.wildfire_burst(self)
		die(-1)
		return
	_navigate(target.position, delta)


func die(killer_id: int) -> void:
	if dead:
		return
	if not _rushed and not _spent and UnitTypes.get_type(type_id).has("rush_hp"):
		start_rush()  # a Wildfire doesn't go out: it flares up and charges
		return
	clear_queue()
	_stop_work()
	dead = true
	game.on_unit_killed(self, killer_id)
	queue_free()


func _physics_process(delta: float) -> void:
	if dead:
		return
	_cooldown = maxf(_cooldown - delta, 0.0)
	if _tdef.has("draw") and (_moved or (target == null and _attack_age > attack_cooldown)):
		# An Archer draws standing still: walking, or with nobody to shoot at, he never gets nearer his next arrow than
		# the whole draw. Standing, it's part of his reload, and a new target when one falls doesn't start it again.
		_cooldown = maxf(_cooldown, float(_tdef.draw) - 0.005)  # (a hair under, so that it's a whole number of ticks)
	ability_cd = maxf(ability_cd - delta, 0.0)
	blink_cd = maxf(blink_cd - delta, 0.0)
	if _shot_time > 0.0 and _shot_time <= delta:
		_land_orb()
		game.on_shot_landed(self, _shot_to)  # the arrow (or orb) arrives
	_shot_time = maxf(_shot_time - delta, 0.0)
	_fire_anim = maxf(_fire_anim - delta / 0.18, 0.0)
	_hit_flash = maxf(_hit_flash - delta / 0.12, 0.0)
	if _freeze > 0.0:
		_freeze -= delta
		if _freeze <= 0.0:
			_jolt = _freeze_jolt  # let go: now it's thrown
	else:
		_jolt *= maxf(1.0 - delta * 12.0, 0.0)
	_attack_age += delta
	_cast_clock += delta
	if charge_bonus > 0.0:
		# Ground really covered counts, not effort: slowed, or stuck in a crowd, it can't build a
		# charge. Pulled up, it keeps one for a moment, long enough to strike.
		if position.distance_to(_charge_from) >= speed * 0.7 * delta:
			_charge = minf(_charge + delta, charge_time + 0.5)
		else:
			_charge = maxf(_charge - delta * 2.0, 0.0)
		_charge_from = position
	if _feel != null:
		_feel.tick(delta)
	_slowed = maxf(_slowed - delta, 0.0)
	_held = maxf(_held - delta, 0.0)
	if _thrown != Vector2.ZERO:
		_fly_back(delta)
	if race == "faedrel" or rooted:
		_bloom_check -= delta
		if _bloom_check <= 0.0:
			_bloom_check = 0.25
			_on_bloom = race == "faedrel" and game.on_bloom(player_id, position)
		var regen: float = (UnitTypes.BLOOM_REGEN + game.bloom_bonus(player_id, "bloom_regen") if _on_bloom else 0.0) + (UnitTypes.ABILITIES[ability].get("regen", 0.0) if rooted else 0.0)
		if regen > 0.0 and hp < max_hp:
			hp = minf(hp + regen * delta, max_hp)
	if _burn_time > 0.0:
		_burn_time = maxf(_burn_time - delta, 0.0)
		if not (game.invincible and player_id == game.HUMAN):
			hp -= _burn_dps * delta
			_hold_on()
			if hp <= 0.0:
				die(_burn_by)
				return
	if life_max > 0.0:
		life -= delta
		if life <= 0.0:
			game.on_unit_expired(self)
			die(-1)  # its time is up: it crumbles away
			return
	_infested = maxf(_infested - delta, 0.0)
	_deploy = maxf(_deploy - delta, 0.0)
	if _bloodlust > 0.0:
		_bloodlust = maxf(_bloodlust - delta, 0.0)
		if _bloodlust <= 0.0:
			_bloodlust_haste = 0.0
			_bloodlust_speed = 0.0
	if rush_left > 0.0:
		_rush_tick(delta)
		queue_redraw()
		return  # charging: nothing else matters
	guarded = maxf(guarded - delta, 0.0)
	veiled = maxf(veiled - delta, 0.0)
	marked = maxf(marked - delta, 0.0)
	if ability == "aegis":
		Midtier.tick(self, delta)
	if _tdef.has("herd"):
		_fade(delta)
	surge = maxf(surge - delta, 0.0)
	held_on = maxf(held_on - delta, 0.0)
	_spared = maxf(_spared - delta, 0.0)
	if _crown != null and _crown.tick(delta):
		_advance_walk(delta)
		queue_redraw()
		return  # taking the crown
	if _hart != null and _hart.tick(delta):
		_moved = _hart.coming > 0.0 and _hart.out() < 1.0
		_advance_walk(delta)
		queue_redraw()
		return  # coming in, in the air, or raising a thicket
	if _seraph != null and _seraph.tick(delta):
		_moved = false
		_advance_walk(delta)
		queue_redraw()
		return  # coming down on somebody
	if _bulwark != null and _bulwark.tick(delta):
		_moved = false
		queue_redraw()
		return  # roaring
	if _wheel != null and _wheel.tick(delta):
		_advance_walk(delta)
		queue_redraw()
		return  # rolling on over somebody: it can't stop
	if _stunned > 0.0:
		_stunned = maxf(_stunned - delta, 0.0)
		queue_redraw()
		return  # reeling: no moving, attacking or casting
	_moved = false
	_winding = false
	if charge > 0.0 and not lash.is_empty() and not lash.over:
		if order == Order.MOVE:
			StormLash.stop(lash)
		else:  # it hangs there while it goes across
			_facing = (StormLash.tip(lash, lash.t) - position).normalized()
			_advance_walk(delta)
			queue_redraw()
			return
	if not _raising:
		charge = maxf(charge - delta / CHARGE_GOES, 0.0)
	_raising = false
	_healing = false
	_healing2 = false
	_was_working = _working
	_working = false

	# No `target != null` guard: a freed target compares equal to null, so it would slip past.
	if not game.is_valid_target(target):
		if _had_target:
			_retarget = 0.0  # it's down: on to the next, with no standing about
		target = null
		if order == Order.ATTACK:
			order = Order.IDLE

	_had_target = target != null
	match order:
		Order.MOVE:
			if _arrive(goal, delta):
				order = Order.IDLE
			elif _tdef.has("rides"):
				Midtier.ride(self, delta)
		Order.ATTACK:
			_engage(delta)
		Order.GATHER:
			_do_gather(delta)
		Order.RETURN:
			_do_return(delta)
		Order.BUILD:
			_do_build(delta)
		Order.CAST:
			_do_cast(delta)
		Order.PLACE:
			_do_place(delta)
		Order.CROWN:
			Paragon.approach(self, delta)
		Order.BLINK:
			_facing = (blink_to - position).normalized() if blink_to.distance_to(position) > 1.0 else _facing
			_blink_t -= delta
			if _blink_t <= 0.0:
				order = Order.IDLE
				game.blink(self, blink_to)
		Order.RITE:
			if not in_rite_place():
				_navigate(rite_spot, delta)
			elif rite != null:
				_facing = (rite.center - position).normalized()
		_:
			if order == Order.PROTECT and not game.is_valid_target(escort):
				order = Order.IDLE  # ward died
				escort = null
			# Workers don't pick fights on their own while idle (as in StarCraft).
			if not (is_worker and order == Order.IDLE):
				_retarget -= delta
				if _retarget <= 0.0:
					_retarget = RETARGET_INTERVAL * randf_range(0.8, 1.2)  # jittered, so an army drifts out of step
					_acquire_target()
			if target != null and order == Order.PROTECT \
					and target.position.distance_to(escort.position) > PROTECT_LEASH:
				target = null  # don't get pulled away from the unit we're guarding
			if target != null:
				_engage(delta)
			elif order == Order.ATTACK_MOVE and _arrive(goal, delta):
				order = Order.IDLE
			elif order == Order.PROTECT:
				# Trail behind/beside the ward (relative to where it's heading) so we're not in its way.
				var back: Vector2 = -escort._facing
				var spot: Vector2 = escort.position + back.rotated(_escort_offset.x) * _escort_offset.y
				if escort.is_walking() and _in_ward_way():
					# We're in front of a moving ward: step out sideways instead of walking into it.
					var side: Vector2 = escort._facing.orthogonal()
					if side.dot(position - escort.position) < 0.0:
						side = -side
					spot = position + side * 40.0 + back * 10.0
				if position.distance_to(spot) > 20.0:
					_navigate(spot, delta)

	# Done with this order and nothing else to fight: start the next queued one.
	if not cmd_queue.is_empty() and order == Order.IDLE and target == null:
		_run_cmd(cmd_queue.pop_front())

	if not _moved:
		_speed = 0.0  # stopped: the next move starts from rest
	if not _healing:
		_heal_sound = 0.0  # chime straight away when healing starts again
	_advance_walk(delta)
	if _beast != null:
		_beast.tick(delta)
	if _fire != null:
		_fire.tick(delta)
	if game.in_view(position):
		queue_redraw()  # (off screen, the drawing can wait till it's back in view)  # (crowds are pushed apart for every unit at once: main.gd's _separate_all)


# --- Worker jobs ----------------------------------------------------------------

func _do_gather(delta: float) -> void:
	if carrying > 0:
		order = Order.RETURN
		return
	if not game.is_valid_target(mineral):
		mineral = game.find_mineral_near(position, 600.0, self)  # field ran out: try the next one
		if mineral == null:
			order = Order.IDLE
			return
	if _mine_time > 0.0:
		_mine_time -= delta
		_work(delta, mineral.position)
		if _mine_time <= 0.0:
			mineral.release(self)
			carrying = mineral.take(CARRY)
			carries_essence = mineral.is_pool
			order = Order.RETURN
			_reset_progress()
		return
	# Mine from the side facing the Command Center, so the trip home is short; walk round to it
	# (giving up after a moment if others are crowding that side).
	var spot: Vector2 = game.mining_spot(mineral, self)
	if gap_to(mineral) > INTERACT:
		_front_wait = 0.0
		_navigate(spot, delta)
		return
	if position.distance_to(spot) > 14.0 and _front_wait < 1.0:
		_front_wait += delta
		_navigate(spot, delta)
		return
	_front_wait = 0.0
	if mineral.is_free_for(self):
		mineral.claim(self)
		_mine_time = MINE_TIME
	elif not mineral.is_pool:  # (at a pool he waits for it to fill)
		# Someone else is mining this one: hop to the nearest field close by that's free (and
		# that no other worker will reach first), or wait our turn.
		var alt = game.find_open_mineral_near(mineral.position, 160.0, self)
		if alt != null:
			mineral = alt
			_reset_progress()


func _do_return(delta: float) -> void:
	var hq = game.nearest_dropoff(self)
	if hq == null or carrying <= 0:
		order = Order.GATHER if mineral != null and carrying <= 0 else Order.IDLE
		return
	if gap_to(hq) > INTERACT:
		_navigate(hq.position, delta)
		return
	game.deposit(player_id, carrying, carries_essence)
	carrying = 0
	order = Order.GATHER if mineral != null else Order.IDLE
	_reset_progress()


## On the way to put a building down: once at the edge of its footprint, lay it out and start
## building (or, if the spot got blocked meanwhile, give the cost back and move on).
func _do_place(delta: float) -> void:
	var s: float = UnitTypes.get_building(plan.type).size * game.Terrain.CELL * 0.5
	var c: Vector2 = plan.point
	var edge := position.distance_to(position.clamp(c - Vector2(s, s), c + Vector2(s, s))) - radius
	if edge > INTERACT:
		_navigate(c, delta)
		return
	var p := plan
	plan = {}
	var b = game.found_building(self, p)
	if dead:
		return  # a Drudge: thrown into the pit to summon it
	if b == null:
		order = Order.IDLE
		for cmd in cmd_queue:
			if cmd.kind == "place" and cmd.get("resume") == null:
				cmd.resume = p.resume
		if cmd_queue.is_empty() and p.resume != null and game.is_valid_target(p.resume):
			command_gather(p.resume)
		return
	if UnitTypes.is_grown(p.type):
		# A seed: it grows by itself, so the Mycolid goes straight back to what it was doing.
		_finish_place(p.resume)
		return
	command_build(b)
	_resume_mineral = p.resume


## After planting a seed: the next queued order, else back to the mineral field, else home.
func _finish_place(resume) -> void:
	order = Order.IDLE
	if not cmd_queue.is_empty():
		for cmd in cmd_queue:
			if cmd.kind == "place" and cmd.get("resume") == null:
				cmd.resume = resume
		return
	if resume != null and game.is_valid_target(resume):
		command_gather(resume)
	elif carrying > 0:
		command_return()


func _do_build(delta: float) -> void:
	if not game.is_valid_target(build_site) or not build_site.constructing:
		_finish_build()
		return
	if gap_to(build_site) > INTERACT:
		_navigate(build_site.position, delta)
		return
	build_site.builder = self
	_work(delta, build_site.position)


## Called when our building is finished (or gone): go back to mining if we were.
func _finish_build() -> void:
	var resume = _resume_mineral
	build_site = null
	_resume_mineral = null
	order = Order.IDLE
	if not cmd_queue.is_empty():
		# Shift-queued orders come next instead; queued buildings carry the field to go back to.
		for cmd in cmd_queue:
			if cmd.kind == "place" and cmd.get("resume") == null:
				cmd.resume = resume
		return
	if resume != null and game.is_valid_target(resume):
		command_gather(resume)
	elif carrying > 0:
		command_return()


## Mining / hammering animation: a lunge at the work every half second.
func _work(delta: float, at: Vector2) -> void:
	_facing = (at - position).normalized()
	var t := UnitTypes.get_type(type_id)
	if t.has("attack"):
		# Drawn swing: loop it, and make a sound each time the pick lands.
		if not _was_working:
			_work_clock = 0.0
		var time: float = t.attack_time
		var hit: float = t.get("attack_hit", 0.0) * time
		var before := fposmod(_work_clock, time)
		_work_clock += delta
		_working = true
		if before < hit and before + delta >= hit:
			game.on_unit_working(self, at)
		return
	_work_anim -= delta
	if _work_anim <= 0.0:
		_work_anim = 0.5
		_fire_anim = 1.0


# --- Combat -----------------------------------------------------------------------

## Casting: get within range of the spot, then play the cast; the spell is released cast_hit of
## the way through (that's when the cooldown starts), and the caster stands still until it ends.
func _do_cast(delta: float) -> void:
	var ab: Dictionary = UnitTypes.ABILITIES[ability]
	var t := UnitTypes.get_type(type_id)
	if cast_on != null and game.is_valid_target(cast_on) and _cast_t < 0.0:
		goal = cast_on.position  # follow the chosen victim until the knife comes down
	if _cast_t < 0.0:
		if position.distance_to(goal) > ab.range:
			_navigate(goal, delta)
			return
		_cast_t = 0.0
		game.on_cast_started(self, goal)
	_facing = (goal - position).normalized() if position.distance_to(goal) > 1.0 else _facing
	var time: float = t.get("cast_time", 0.5)
	var hit: float = t.get("cast_hit", 0.5) * time
	var before := _cast_t
	_cast_t += delta
	if before < hit and _cast_t >= hit:
		ability_cd = ab.cooldown
		game.cast_ability(self, ability, goal)
	if _cast_t >= time:
		_cast_t = -1.0
		order = Order.IDLE


func _acquire_target() -> void:
	if scout:
		target = null  # a scout never picks a fight
		return
	if heal_rate > 0.0:
		# Clerics: stay on a wounded ally in reach; otherwise find the most hurt one nearby.
		if target != null and target.hp < target.max_hp and gap_to(target) <= heal_range:
			return
		target = game.find_heal_target(self, aggro_range)
		return
	# Keep hitting a unit that's already in range, unless something more urgent is about
	# (main.gd target_tier): a worker or a harmless unit is dropped for one that can hit back.
	if target != null and not target.is_building and gap_to(target) <= reach():
		var tier: int = game.target_tier(self, target)
		if tier == 0:
			return
		var better = game.find_enemy_target(self, _seek_range())
		if better != null and game.target_tier(self, better) < tier:
			target = better
		return
	var found = game.find_enemy_target(self, _seek_range())
	if found != null:
		target = found
	elif target != null and position.distance_to(target.position) > leash_range:
		target = null


## How far round it a unit looks for foes: an anchored Infernal Engine only as far as it can shoot.
func _seek_range() -> float:
	return attack_range if ability == "anchor" and (rooted or _deploy > 0.0) else aggro_range


## The gap inside which this unit can't shoot (main.gd's target search skips foes that near): an
## anchored Infernal Engine's min_range. Unanchored it still picks them out, to back off from them.
func min_reach() -> float:
	return min_range if ability == "anchor" and (rooted or _deploy > 0.0) else 0.0


## Once it's trading blows hand to hand, a foe who shifts a step hasn't got away: it swings where it stands, and doesn't
## shuffle after him.
func _grip() -> float:
	return GRIP if attack_range < 60.0 and (_set or _attack_age < attack_cooldown + 0.25) else 0.0


## How far off a foe can be and still be hit. (Its wind-up goes by this too, or it would strike without one.)
func reach() -> float:
	return attack_range + (WOUND_REACH if swinging() else _grip())


## Hand to hand, a blow once begun is seen through: he stays where he is and it lands, though the one it's meant for has
## stepped back meanwhile (WOUND_REACH). Walking off, or going for somebody else, ends it.
func swinging() -> bool:
	return _swing_on != 0 and _set and is_instance_valid(target) and target.get_instance_id() == _swing_on and _cooldown <= _swing_time()


## How long before it lands a blow is begun: as long as its wind-up's drawn.
func _swing_time() -> float:
	return minf(_feel.spec.get("lead", 0.3), 0.4) if _feel != null else 0.3


## After a foe that's out of reach. Hand to hand, with comrades fighting in the way and no headway made, it stands ready
## for a moment and then tries again, the other way round, sooner than run on the spot.
func _press(delta: float) -> void:
	if _wait > 0.0:
		_wait -= delta
		_facing = (target.position - position).normalized()
		return
	_navigate(target.position, delta)
	if flying or attack_range >= 60.0 or _bend == 0.0:
		_press_t = 0.0
		_press_from = position
		return
	_press_t += delta
	if _press_t >= 0.4:
		if position.distance_to(_press_from) < speed * _press_t * 0.4:
			_wait = randf_range(0.35, 0.6)
			_bend = -_bend
		_press_t = 0.0
		_press_from = position


## It has reached its foe, but among comrades with no room to stand: before it plants its feet it steps round him to
## where there is some. (Not for long: in a real crush it makes do.)
func _make_room(delta: float) -> bool:
	if flying or attack_range >= 60.0 or max_hp >= BIG or _finding > 0.6 or is_held() or (not target.is_building and target.is_walking()):
		return false
	var away: Vector2 = game.elbow_room(self)
	if away == Vector2.ZERO:
		return false
	var to_t := target.position - position
	var side := to_t.orthogonal().normalized()
	if absf(away.dot(side)) > 0.1 * away.length():
		away = side * signf(away.dot(side)) + to_t.normalized() * 0.15
	_finding += delta
	_move(position + away.normalized() * 20.0, delta)
	return true


func _engage(delta: float) -> void:
	_last_dist = INF
	if heal_rate > 0.0:
		_heal(delta)
		return
	if not target.is_building and target.lurking and target.player_id != player_id:
		var last: Vector2 = target.position  # gone, into the grass: go and look, if it was told to kill it
		target = null
		if order == Order.ATTACK:
			command_attack_move(last)
		return
	if not target.is_building and target.flying and not can_hit_air():
		target = null  # can't reach a flyer: give up on it
		if order == Order.ATTACK:
			order = Order.IDLE
		return
	if ability == "anchor":
		# The Infernal Engine shoots only anchored. Unanchored, it rolls into reach and digs in
		# (unless it's been told to move). Anchored, it lets a foe out of reach go, unless it was
		# ordered onto it: then it pulls up its stakes, and goes after it.
		var g := gap_to(target)
		var in_range := g <= attack_range and g >= min_range
		if rooted and (not in_range or not game.can_target(self, target)):
			if order == Order.ATTACK:
				set_rooted(false)
				_reset_progress()
			else:
				target = null  # out of reach, too close, or up where it can't be seen: let it go
			return
		if not rooted:
			if g < min_range:
				# Too close to shoot: back off till it's far enough to dig in.
				var away := (position - target.position).normalized()
				if away == Vector2.ZERO:
					away = -_facing
				_navigate(target.position + away * (min_range + target.radius + radius + 40.0), delta)
			elif not in_range or not game.can_target(self, target):
				_navigate(target.position, delta)
			elif _deploy <= 0.0 and order != Order.MOVE:
				_facing = (target.position - position).normalized()
				set_rooted(true)
			return
		if _deploy > 0.0:
			_facing = (target.position - position).normalized()
			return  # still driving the stakes in
	if not game.can_target(self, target):
		_navigate(target.position, delta)  # it's up on higher ground we can't see: go up after it
		return
	if gap_to(target) > (attack_range + WOUND_REACH if _wound else reach()):
		_wound = false
		_set = false
		_press(delta)
		return
	if _cooldown <= 0.0 and not flying and (target.is_building or not target.flying) and not _tdef.get("shot_style", "") in ["fireball", "lash", "herd", "haul"] \
			and not game.terrain.has_los(position, target.position, 0.0, true):
		_navigate(target.position, delta)  # in range but a wall is in the way
		return
	if not _set and _make_room(delta):
		return
	_set = true
	_finding = 0.0
	var to_t := target.position - position
	_facing = to_t.normalized()
	var windup: float = _tdef.get("windup", 0.0)
	if windup > 0.0 and not _wound and _cooldown <= windup:
		# A heavy blow is always wound up first: the last part of the cooldown between blows, or a
		# moment's wait for the first blow of a fight.
		_wound = true
		if _attack_age > attack_cooldown + windup:
			_cooldown = windup
		game.on_windup(self)
	_winding = _wound
	if attack_range < 60.0 and heal_rate <= 0.0 and windup <= 0.0:
		_swing_on = target.get_instance_id() if _cooldown <= _swing_time() else 0
	if _tdef.has("raise") and _cooldown <= float(_tdef.raise):
		if charge <= 0.0:
			if player_id == game.HUMAN or game.is_visible_at(position):
				game.sfx.play("storm_gather", position)
		_raising = true
		charge = minf(charge + delta / float(_tdef.raise), 1.0)
		StormLash.gather(game, self)
		if charge < 1.0:
			return
	if _cooldown <= 0.0:
		_wound = false
		_swing_on = 0
		_cooldown = attack_cooldown * (1.0 - (game.bloom_bonus(player_id, "bloom_haste") if _on_bloom else 0.0)) / (1.0 + _bloodlust_haste + (UnitTypes.ABILITIES.lead.haste if surge > 0.0 else 0.0))
		if _fire != null:
			_cooldown /= _fire.haste()
			_fire.thrown()
		_attack_age = 0.0
		_shot_total = UnitTypes.get_type(type_id).get("shot_time", 0.08)
		_shot_time = _shot_total
		_shot_to = target.pick_point() if not target.is_building else position + to_t.limit_length(gap_to(target) + radius + 6.0)
		_fire_anim = 1.0
		by_hand = _tdef.has("by_hand") and gap_to(target) <= _tdef.by_hand and (target.is_building or not target.flying)
		if by_hand:
			_shot_time = 0.0
		if _feel != null:
			_feel.struck(target)
		_wall = Midtier.screen(game, position, player_id, target.position) if attack_range >= 60.0 else null
		if _wall != null:
			_shot_to = Midtier.edge(_wall, position, _shot_to)
		if _tdef.has("pull"):
			_shot_time = 0.0
			Midtier.haul(game, self, target)
			return
		if _tdef.has("herd"):
			_shot_time = 0.0
			Herd.loose(game, self, target)
			return
		if _tdef.get("shot_style", "") == "lash":
			_shot_time = 0.0
			StormLash.loose(game, self, target)  # it's dragged across where the target stood
			return
		if _tdef.get("shot_style", "") == "fireball":
			_shot_time = 0.0  # no tracer, no generic landing: main.gd flies and lands the fireball
			game.launch_fireball(self, target)  # lobbed high; it comes down where the target stood
			return
		if _beast != null:
			_shot_time = 0.0  # no tracer: the breath lands its own damage
			_beast.breathe(target)
			game.on_unit_fired(self, target)
			return
		if UnitTypes.get_type(type_id).get("shot_style", "") in ["orb", "fire"] and not by_hand:
			_orb_target = target  # the damage lands with the orb or fire gob (_land_orb)
			game.on_unit_fired(self, target)
			return
		game.on_unit_fired(self, target)
		if _wall != null:
			Midtier.stop(_wall, attack_damage(target), _shot_to)
			return
		if _tdef.has("mark"):
			Midtier.mark(self, target)
		if UnitTypes.get_type(type_id).has("burst"):
			game.burst(self, target)  # a Wisp: it bursts on its target, and is gone
			return
		var smash_at: Vector2 = target.position
		var dealt: float = attack_damage(target)
		if is_charging():
			dealt += damage * charge_bonus
			_charge = 0.0  # spent: it has to pull back and run in again
			if _wheel != null and not target.is_building:
				_wheel.roll_on(target)
		target.take_damage(dealt, player_id)
		if slow > 0.0 and not target.is_building:
			target.apply_slow(slow, slow_time)
		if target.dead and not target.is_building:
			kills += 1
		if UnitTypes.get_type(type_id).has("smash"):
			kills += game.smash(self, smash_at, target)
		if UnitTypes.get_type(type_id).has("sweep"):
			kills += game.sweep(self, target)
		if _tdef.has("cleave"):
			kills += Paragon.cleave(self, target)
		if _tdef.has("pierce"):
			kills += ParagonFeats.pierce(self, target)
		if UnitTypes.get_type(type_id).has("impale"):
			kills += game.impale(self, target)


## An orb arrives: it hits whatever it was chasing, wherever that has got to.
func _land_orb() -> void:
	var t = _orb_target
	_orb_target = null
	if _wall != null and t != null:
		if is_instance_valid(_wall) and Midtier.up(_wall):
			Midtier.stop(_wall, damage, _shot_to)
		_wall = null
		return
	if not game.is_valid_target(t):
		return
	_shot_to = t.pick_point() if not t.is_building else _shot_to
	var info := UnitTypes.get_type(type_id)
	if info.get("shot_style", "") == "fire":
		# The gob bursts: the target and foes right around it catch fire.
		for o in game.units_near(_shot_to, info.splash + 20.0):
			if o.player_id != player_id and not o.dead and o.position.distance_to(_shot_to) <= info.splash + o.radius:
				o.ignite(info.burn_dps, info.burn_time, player_id)
	if info.has("infest") and not t.is_building:
		t.infest(info.infest, player_id)  # before the hit, so a killing blow bursts it
	t.take_damage(attack_damage(t), player_id)
	if t.dead and not t.is_building:
		kills += 1
	if info.has("bounce") and bounces > 0:
		kills += game.bounce(self, t, _shot_to, bounces)
	if info.has("burst_reach"):
		kills += ParagonFeats.star_burst(self, t, _shot_to)


## Clerics: walk into reach of `target` and heal it until it's full.
func _heal(delta: float) -> void:
	if target.is_building or target.player_id != player_id or target.hp >= target.max_hp:
		target = null
		if order == Order.ATTACK:
			order = Order.IDLE
		return
	if gap_to(target) > heal_range:
		_navigate(target.position, delta)
		return
	_facing = (target.position - position).normalized()
	var rate := heal_rate * (heal_factor if heal_targets > 1 and not _tdef.has("tends") else 1.0)
	target.hp = minf(target.hp + rate * delta, target.max_hp)
	_healing = true
	if _tdef.has("tends"):
		_crown.tend(delta)
	elif heal_targets > 1:  # Blessed Silver: a second wounded ally in reach gets healed too
		var ok: bool = game.is_valid_target(_heal2) and _heal2 != target and _heal2.player_id == player_id \
				and _heal2.hp < _heal2.max_hp and gap_to(_heal2) <= heal_range
		if not ok:
			_heal2 = null
			_heal2_scan -= delta
			if _heal2_scan <= 0.0:
				_heal2_scan = 0.25
				_heal2 = game.find_heal_target(self, heal_range, target)
		if _heal2 != null:
			_heal2.hp = minf(_heal2.hp + rate * delta, _heal2.max_hp)
			_healing2 = true
	_heal_sound -= delta
	if _heal_sound <= 0.0:
		game.on_unit_healing(self)
		_heal_sound = 2.4


## Plays the walk cycle by distance covered, so the feet keep pace with the ground.
func _advance_walk(delta: float) -> void:
	if not _winding:
		_wound = false
	var stride := UnitTypes.walk_stride_px(type_id, radius)
	if stride <= 0.0:
		return
	if _moved:
		_walk_hold = 0.12
		var before := maxf(_walk, 0.0)
		# His legs go as fast as he's getting along: held up in a crowd, he doesn't run on the spot.
		var went := position.distance_to(_walk_at)
		_pace = lerpf(_pace, minf(went / delta, _speed), minf(delta * 8.0, 1.0)) if _walk >= 0.0 else _speed
		var after := before + maxf(_pace, _speed * 0.25) * delta / stride
		_walk = fposmod(after, 1.0)
		if _tdef.has("windup") and floori(before * 2.0 + 0.5) != floori(after * 2.0 + 0.5):
			game.on_footfall(self, 1.0 if before < 0.5 else -1.0)  # feet land at 0.25 and 0.75
		if _feel != null:
			_feel.stepped(before, after)
	else:
		_walk_hold -= delta
		if _walk_hold <= 0.0:
			_walk = -1.0
	_walk_at = position


## The animation to draw and how far into it: [name, phase]. Walking wins, then attacking (or a
## healer's casting loop), otherwise the standing pose ["", 0].
func _anim_state() -> Array:
	var t := UnitTypes.get_type(type_id)
	if _cast_t >= 0.0 and t.has("cast"):
		return ["cast", clampf(_cast_t / float(t.cast_time), 0.0, 0.999)]
	if (order == Order.BLINK or (order == Order.RITE and rite != null and rite.t > 0.0)) and t.has("cast"):
		return ["cast", 0.3 + 0.35 * fposmod(_cast_clock * 0.8, 1.0)]  # staff raised, crystal blazing
	if _feel != null:
		var shown: Array = _feel.anim()
		if not shown.is_empty():
			return shown
	if flying and not (_feel == null and t.has("attack") and _attack_age < float(t.attack_time) * (1.0 - float(t.get("attack_hit", 0.0)))):
		# Flyers beat their wings all the time, a little faster on the move.
		return ["walk", fposmod(_cast_clock * (1.6 if _moved else 1.2) + _hover_phase, 1.0)]
	if t.has("windup"):
		var pose := _heavy_pose()
		if pose >= 0:
			return ["attack", (pose + 0.5) / float(t.attack_frames)]
		if _walk < 0.0:
			return ["", 0.0]
	if _walk >= 0.0:
		return ["walk", _walk]
	if t.has("attack"):
		var time: float = t.attack_time
		if _working:
			return ["attack", fposmod(_work_clock / time, 1.0)]
		if heal_rate > 0.0:
			if _healing:
				return ["attack", fposmod(_cast_clock / time, 1.0)]
		else:
			var hit: float = t.get("attack_hit", 0.0)
			if _attack_age < time * (1.0 - hit):
				return ["attack", hit + _attack_age / time]
			# Wind up for the next blow while it's due and the target is still in reach.
			if hit > 0.0 and _cooldown < hit * time and is_instance_valid(target) and gap_to(target) <= reach():
				return ["attack", hit - _cooldown / time]
	return ["", 0.0]


const WOUND_REACH := 30.0  # px past its reach a blow already wound up still lands
const HEAVY_FOOT := 1.6    # a heavy unit's feet are this many radii below its centre as drawn


## The attack frame a heavy unit (a type with a windup) shows, or -1 for none. The drawn swing is
## played by feel, not evenly: the claw goes back and hangs there, comes down in an instant, stays
## buried where it hit, then drags free.
func _heavy_pose() -> int:
	if _wound:
		var p: float = 1.0 - _cooldown / float(_tdef.windup)
		return 0 if p < 0.12 else (1 if p < 0.28 else (2 if p < 0.46 else (3 if p < 0.88 else 4)))
	if _attack_age < HITSTOP:
		return 5
	if _attack_age < 0.34:
		return 6
	if _walk < 0.0 and _attack_age < 0.68:
		return 7 if _attack_age < 0.46 else (8 if _attack_age < 0.58 else 9)
	return -1


## How a heavy unit's whole body moves with its blows and its steps, on top of its drawn poses:
## [push along its facing (px), lean (radians), stretch]. It draws itself up as it winds up, squashes
## as the blow lands, hangs there for the hitstop, then eases off; and it sinks onto each foot.
func _heavy_motion() -> Array:
	var side := clampf(_facing.x * 1.6, -1.0, 1.0)  # seen from in front or behind, it can't lean sideways
	if _wound:
		var p: float = 1.0 - _cooldown / float(_tdef.windup)
		var back := smoothstep(0.0, 0.6, p) * (1.0 - smoothstep(0.86, 1.0, p))
		return [-3.0 * back, -0.03 * back * side, Vector2(1.0 - 0.03 * back, 1.0 + 0.05 * back)]
	var hit := exp(-maxf(_attack_age - HITSTOP, 0.0) * 9.0)
	if hit > 0.02:
		return [4.0 * hit, 0.0, Vector2(1.0 + 0.08 * hit, 1.0 - 0.11 * hit)]
	if _walk >= 0.0:
		var sink := exp(-fposmod(_walk * 2.0 + 0.5, 1.0) * 5.0)
		return [0.0, 0.0, Vector2(1.0 + 0.015 * sink, 1.0 - 0.035 * sink)]
	return [0.0, 0.0, Vector2.ONE]


## Caught by a heavy blow: it hangs shuddering where it was hit for a moment, then is thrown back by
## `by` px. Only the drawing: where it really is and what it's doing carry on underneath.
func hitstop(by: Vector2) -> void:
	if big:
		return  # (it flashes, and stands there)
	_freeze_anim = _anim_state()
	_freeze_facing = _look
	_freeze_at = position
	_freeze_jolt = by
	_freeze = HITSTOP


## He's tall, and stands among his own: whoever's behind him shows through.
func _fade(delta: float) -> void:
	_thin_check -= delta
	if _thin_check <= 0.0:
		_thin_check = 0.15
		_thin_to = 1.0
		for o in game.units_near(position - Vector2(0.0, 26.0), 46.0):
			if o != self and not o.dead and o.visible and absf(o.position.x - position.x) < 34.0 and o.position.y < position.y + 4.0:
				_thin_to = 0.5
				break
	thin = move_toward(thin, _thin_to, delta * 3.0)


## Hit by something heavy: knocked back `by` px on screen, for a moment. Where it really stands
## doesn't change.
func jolt(by: Vector2) -> void:
	if not big:
		_jolt = by


## Thrown `by` px across the ground, really: over about a fifth of a second, and no further than the first wall. What's
## rooted or staked down stays where it is.
func throw_back(by: Vector2) -> void:
	if flying or rooted or _deploy > 0.0 or (ability == "anchor" and is_held()):
		return
	_thrown = by


func _fly_back(delta: float) -> void:
	var step := _thrown.limit_length(maxf(_thrown.length() * 12.0, 60.0) * delta)
	_thrown -= step
	if _thrown.length() < 0.5:
		_thrown = Vector2.ZERO
	if game.terrain.is_solid_at(position + step):
		_thrown = Vector2.ZERO
		return
	position += step


# --- Movement ---------------------------------------------------------------------

## Closing on a foe, with a comrade stood fighting in the way: it bears off round him before it gets there, and keeps to
## the side it chose. (Otherwise it walks into his back and is squeezed past, sideways.)
func _go_round(way: Vector2, dist: float) -> Vector2:
	var block = null
	var nearest := INF
	for v in game.units_near(position, radius * 2.0 + 26.0):
		if v == self or v.flying or v.player_id != player_id or not v.planted():
			continue
		var to: Vector2 = v.position - position
		var ahead := to.dot(way)
		var wide: float = radius + v.radius + 1.0
		if ahead > 0.0 and ahead < dist and absf(to.dot(way.orthogonal())) < wide and to.length() < wide + 12.0 and to.length() < nearest:
			nearest = to.length()
			block = v
	if block == null:
		_bend = 0.0
		return way
	var to: Vector2 = block.position - position
	if _bend == 0.0:
		var off := to.dot(way.orthogonal())
		_bend = -signf(off) if absf(off) > 1.0 else (1.0 if get_index() % 2 == 0 else -1.0)
	var past := to.normalized().orthogonal()   # along his edge
	if past.dot(way.orthogonal()) * _bend < 0.0:
		past = -past
	var close := clampf((radius + block.radius + 12.0 - to.length()) / 12.0, 0.0, 1.0)
	return way.lerp(past, 0.35 + 0.65 * close).normalized()


func _move(point: Vector2, delta: float) -> void:
	if is_held():
		return  # held by roots (Entangle), or rooted on purpose (Root)
	if _loosing():
		return
	var v := point - position
	var dist := v.length()
	if dist < 0.5:
		return
	_facing = v / dist
	if target != null and not flying and _finding == 0.0:
		_facing = _go_round(_facing, dist)
	_speed = minf(_speed + accel * delta, speed_now())
	_moved = true
	_set = false
	var was := position
	# (Turning right round, it's slow off the mark till its body has come about: it doesn't glide backwards.)
	position += _facing * minf(_speed * delta * (1.0 if _look.dot(_facing) > -0.1 else 0.5), dist)
	if not flying and not game.thickets.is_empty():
		position = Hart.hold_back(game, self, was, position)


## Moves toward point; returns true once arrived (or jammed in a crowd near the goal).
func _arrive(point: Vector2, delta: float) -> bool:
	var dist := position.distance_to(point)
	if dist <= 6.0:
		return true
	if dist < 48.0:
		if _last_dist - dist < speed * delta * 0.3:
			_stuck += delta
			if _stuck > 0.35:
				return true
		else:
			_stuck = 0.0
	_last_dist = dist
	_navigate(point, delta)
	return false


func _reset_progress() -> void:
	_stuck = 0.0
	_last_dist = INF
	_path = PackedVector2Array()
	_nav_timer = 0.0


## Moves toward point, walking around walls and buildings via the terrain's A* paths.
## Checks are throttled: line-of-sight and path updates run every NAV_INTERVAL.
func _navigate(point: Vector2, delta: float) -> void:
	if flying:
		_move(point, delta)  # straight there, over whatever's below
		return
	var terrain = game.terrain
	_nav_timer -= delta
	if _nav_timer <= 0.0:
		_nav_timer = NAV_INTERVAL + randf() * 0.05
		_direct = terrain.has_los(position, point, radius)
		if _direct:
			_path = PackedVector2Array()
		else:
			if _path.is_empty() or _path_dest.distance_to(point) > 40.0:
				_path = terrain.find_path(position, point)
				_path_idx = 0
				_path_dest = point
			# Skip waypoints we can already walk straight to.
			while _path_idx < _path.size() - 1 and terrain.has_los(position, _path[_path_idx + 1], radius):
				_path_idx += 1
	if _direct or _path.is_empty():
		_move(point, delta)
		return
	if _path_idx < _path.size() - 1 and position.distance_to(_path[_path_idx]) < 12.0:
		_path_idx += 1
	if _path_idx >= _path.size() - 1 and position.distance_to(_path[_path_idx]) < 16.0:
		_move(point, delta)  # end of the path (next to a building or mineral): step right up to it
		return
	_move(_path[_path_idx], delta)


## Floaters: a soft shadow and a faint arcane glow on the ground, a few motes drifting up
## around them, and the figure lifted off the ground with a slow bob. Returns the lift.
func _draw_hover() -> Vector2:
	var now := Time.get_ticks_msec() * 0.001
	var lift := 4.0 + 1.6 * sin(now * 2.4 + _hover_phase)
	var ground := Vector2(0.0, radius * 0.55)
	draw_set_transform(ground, 0.0, Vector2(1.0, 0.42))
	Disc.dot(self, Vector2.ZERO, radius * (1.05 - lift * 0.02), Color(0, 0, 0, 0.32))
	Disc.dot(self, Vector2.ZERO, radius * 1.25, Color(0.55, 0.35, 1.0, 0.1 + 0.04 * sin(now * 3.1 + _hover_phase)))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for k in 3:
		var age := fposmod(now * 0.55 + k / 3.0 + _hover_phase, 1.0)
		var ang := _hover_phase * 3.0 + k * 2.1 + floorf(now * 0.55 + k / 3.0) * 1.7
		var p := ground + Vector2(cos(ang) * radius * 0.9, sin(ang) * radius * 0.35) - Vector2(0.0, age * radius * 2.6)
		Disc.dot(self, p, 1.1 * (1.0 - age) + 0.4, Color(0.75, 0.6, 1.0, 0.7 * sin(age * PI)))
	return Vector2(0.0, -lift)


## Flyers: a shadow on the ground below and the beast high above it, rising and falling a
## little with its wingbeats. Returns the lift.
func _draw_flight() -> Vector2:
	var now := Time.get_ticks_msec() * 0.001
	var lift := FLY_LIFT + (2.5 * sin(now * 7.5 + _hover_phase) if not _tdef.has("storm") else Tempest.HIGHER + 2.0 * sin(now * 1.5 + _hover_phase))  # (a storm has no wings to beat)
	draw_set_transform(Vector2(0.0, radius * 0.45), 0.0, Vector2(1.0, 0.42))
	Disc.dot(self, Vector2.ZERO, radius * 1.25, Color(0, 0, 0, 0.22))
	Disc.dot(self, Vector2.ZERO, radius * 0.8, Color(0, 0, 0, 0.18))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	return Vector2(0.0, -lift)


## Dimensional Blink known: two violet motes circle the Mage, blinking from side to side
## (brighter and faster while it channels).
func _draw_blink_motes(body: Vector2) -> void:
	var now := Time.get_ticks_msec() * 0.001
	var fast := order == Order.BLINK
	for k in 2:
		var a := now * (6.0 if fast else 2.2) + k * PI + _hover_phase * TAU
		var p := body + Vector2(cos(a) * radius * 1.3, -radius * 0.6 + sin(a) * radius * 0.45)
		var c := Color(0.7, 0.6, 1.0, 0.9 if fast else 0.65)
		Disc.dot(self, p, 2.6 if fast else 1.9, c)
		Disc.dot(self, p, 4.5 if fast else 3.2, Color(c, 0.2))


## The Horde's marks: a Bloodlust's red haze and rising blood drops, a timed unit's life
## running out (a dark ring at its feet that drains away, flickering in the last seconds),
## and Rabid Fangs' burning eyes.
func _draw_abyssal(body: Vector2) -> void:
	var now := Time.get_ticks_msec() * 0.001
	if _bloodlust > 0.0:
		var f := clampf(_bloodlust / 2.0, 0.3, 1.0)
		draw_set_transform(Vector2(0, radius * 0.2), 0.0, Vector2(1.0, 0.6))
		Disc.dot(self, Vector2.ZERO, radius * 1.35, Color(1.0, 0.05, 0.02, 0.22 * f))
		draw_arc(Vector2.ZERO, radius * 1.35, 0.0, TAU, 20, Color(1.0, 0.15, 0.05, 0.7 * f), 1.5)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		for k in 3:
			var ph := fposmod(now * 1.3 + k / 3.0 + _hover_phase, 1.0)
			var p := body + Vector2(sin(k * 2.1 + _hover_phase) * radius * 0.8, radius * 0.3 - ph * radius * 2.0)
			Disc.dot(self, p, 1.6 * (1.0 - ph) + 0.5, Color(1.0, 0.1, 0.05, 0.9 * (1.0 - ph)))
	if _infested > 0.0:  # webbed with green ichor: a pulsing ring and threads
		var a := 0.45 + 0.25 * sin(now * 7.0 + _hover_phase)
		draw_set_transform(Vector2(0, radius * 0.3), 0.0, Vector2(1.0, 0.6))
		draw_arc(Vector2.ZERO, radius * 1.2, 0.0, TAU, 18, Color(0.45, 1.0, 0.1, a), 1.5)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		for k in 4:
			var ang := k * TAU / 4.0 + _hover_phase
			draw_line(body, body + Vector2(cos(ang), sin(ang) * 0.6) * radius * 1.2, Color(0.6, 1.0, 0.3, a * 0.6), 1.0)
	if rush_left > 0.0:  # flaring: a roaring blaze round it and a fuse ring burning down
		var frac := clampf(rush_left / UnitTypes.get_type(type_id).rush_time, 0.0, 1.0)
		draw_set_transform(Vector2(0, radius * 0.35), 0.0, Vector2(1.0, 0.55))
		draw_arc(Vector2.ZERO, radius + 4.0, -PI / 2, -PI / 2 + TAU * frac, 20, Color(1.0, 0.9, 0.3, 0.9), 2.5)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if life_max > 0.0:
		var frac := clampf(life / life_max, 0.0, 1.0)
		var a := 0.55 if life > 3.0 else 0.55 * (0.5 + 0.5 * sin(now * 18.0))
		draw_set_transform(Vector2(0, radius * 0.35), 0.0, Vector2(1.0, 0.55))
		draw_arc(Vector2.ZERO, radius + 2.0, -PI / 2, -PI / 2 + TAU * frac, 20, Color(0.55, 0.15, 0.85, a), 2.0)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	if type_id == "gnawer" and game.players[player_id].upgrades.has("rabidfangs"):
		var e := Color(1.0, 0.2, 0.05, 0.6 + 0.3 * sin(now * 9.0 + _hover_phase))
		var head := body + _facing * radius * 0.9 + Vector2(0, -radius * 0.5)
		Disc.dot(self, head, 2.6, Color(e, 0.35))
		Disc.dot(self, head, 1.2, e)


## Stunned: little stars wheeling round the head.
func _draw_stun(body: Vector2) -> void:
	var now := Time.get_ticks_msec() * 0.001
	var head := body + Vector2(0, -radius * 1.6)
	for k in 3:
		var a := now * 5.0 + k * TAU / 3.0
		var p := head + Vector2(cos(a) * radius * 0.8, sin(a) * radius * 0.3)
		var c := Color(1.0, 0.9, 0.4, 0.95)
		draw_line(p + Vector2(-2.5, 0), p + Vector2(2.5, 0), c, 1.5)
		draw_line(p + Vector2(0, -2.5), p + Vector2(0, 2.5), c, 1.5)


## The Moonwell's blessings show on units standing on the Bloom: green motes rising (Verdant
## Embrace), gold sparks (Wild Fervor), a ring of glowing moss at the feet (Mossguard), pale
## streaks of wind sweeping back past the feet (Swiftmoss).
func _draw_blessings(body: Vector2) -> void:
	var ups: Dictionary = game.players[player_id].upgrades
	if not (ups.has("verdant") or ups.has("wildfervor") or ups.has("mossguard") or ups.has("swiftmoss")):
		return
	var now := Time.get_ticks_msec() * 0.001
	if ups.has("swiftmoss"):
		var back := -_facing
		for k in 3:
			var age := fposmod(now * 1.6 + k / 3.0 + _hover_phase, 1.0)
			var side := _facing.orthogonal() * (k - 1) * radius * 0.45
			var p := Vector2(0, radius * 0.45) + side + back * (radius * 0.3 + age * radius * 1.2) * Vector2(1.0, 0.5)
			draw_line(p, p + back * radius * 0.6 * Vector2(1.0, 0.5), Color(0.85, 1.0, 0.95, 0.55 * sin(age * PI)), 1.3)
	if ups.has("mossguard"):
		draw_set_transform(Vector2(0, radius * 0.35), 0.0, Vector2(1.0, 0.4))
		Disc.ring(self, Vector2.ZERO, radius * 1.15 + 1.0, Color(0.3, 1.0, 0.55, 0.55))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for kind in [["verdant", Color(0.45, 1.0, 0.6)], ["wildfervor", Color(1.0, 0.82, 0.35)]]:
		if not ups.has(kind[0]):
			continue
		for k in 3:
			var age := fposmod(now * 0.7 + k / 3.0 + _hover_phase + (0.5 if kind[0] == "wildfervor" else 0.0), 1.0)
			var x := sin(k * 2.4 + _hover_phase * 3.0 + (1.3 if kind[0] == "wildfervor" else 0.0)) * radius * 0.8
			Disc.dot(self, body + Vector2(x, radius * 0.4 - age * radius * 2.4), 1.4 * (1.0 - age) + 0.5, Color(kind[1], 0.85 * sin(age * PI)))


## The Baloth's aura: a band of arcane fire wheeling round its feet, sparks streaming up off it,
## and a dark glow on the ground beneath.
func _draw_aura(body: Vector2) -> void:
	var now := Time.get_ticks_msec() * 0.001
	var c := UnitTypes.RITE_COLOR
	draw_set_transform(Vector2(0.0, radius * 0.4), 0.0, Vector2(1.0, 0.42))
	Disc.dot(self, Vector2.ZERO, radius * 1.6, Color(0.25, 0.0, 0.35, 0.22))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	draw_set_transform(body + Vector2(0.0, radius * 0.9), 0.0, Vector2(1.0, 0.42))
	for k in 2:
		var spin := now * 1.3 + k * PI
		draw_arc(Vector2.ZERO, radius * 1.9, spin, spin + 1.7, 18, Color(c, 0.55), 1.8)
		draw_arc(Vector2.ZERO, radius * 1.55, -spin, -spin + 1.0, 12, Color(c.lightened(0.4), 0.35), 1.2)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	for k in 6:
		var age := fposmod(now * 0.6 + k / 6.0 + _hover_phase, 1.0)
		var ang := k * 1.9 + _hover_phase + now * 0.8
		var p := body + Vector2(cos(ang) * radius * 1.1, sin(ang) * radius * 0.4 - age * radius * 3.0)
		Disc.dot(self, p, 1.8 * (1.0 - age) + 0.5, Color(c.lightened(0.5), 0.8 * sin(age * PI)))


## Burning units: little flames licking up off them and embers drifting away.
func _draw_burn(body: Vector2) -> void:
	var now := Time.get_ticks_msec() * 0.001
	var fade := clampf(_burn_time / 0.6, 0.0, 1.0)
	for k in 5:
		var age := fposmod(now * 1.8 + k * 0.37 + _hover_phase, 1.0)
		var ang := k * 2.4 + _hover_phase
		var p := body + Vector2(cos(ang) * radius * 0.55, sin(ang) * radius * 0.3) - Vector2(0.0, age * radius * 1.4)
		var s := radius * 0.28 * (1.0 - age) + 1.0
		Disc.dot(self, p, s * 1.6, Color(1.0, 0.35, 0.05, 0.35 * fade * (1.0 - age)))
		Disc.dot(self, p, s, Color(1.0, 0.75 - age * 0.4, 0.2, 0.85 * fade * (1.0 - age)))


## Roots holding the unit: tendrils curling up round its feet (a rooted Treefolk's sink into
## the ground, glowing; Entangle's wrap tight and fade as they let go).
func _draw_roots() -> void:
	var now := Time.get_ticks_msec() * 0.001
	var fade := 1.0 if rooted else clampf(_held / 0.5, 0.0, 1.0)
	var c := Color(0.32, 0.22, 0.1, 0.95 * fade)
	var glow := Color(UnitTypes.BLOOM_COLOR, 0.7 * fade)
	var feet := Vector2(0.0, radius * 0.5)
	draw_set_transform(feet, 0.0, Vector2(1.0, 0.42))
	Disc.dot(self, Vector2.ZERO, radius * 1.3, Color(0.1, 0.35, 0.15, 0.25 * fade))
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	var n := 7 if rooted else 5
	for k in n:
		var a := k * TAU / n + _hover_phase
		var base := feet + Vector2(cos(a) * radius * 1.1, sin(a) * radius * 0.45)
		var sway := sin(now * 2.0 + k) * 2.0
		var h := radius * (0.5 if rooted else 1.1)
		var tip := feet + Vector2(cos(a) * radius * 0.4 + sway, sin(a) * radius * 0.2 - h)
		var mid := base.lerp(tip, 0.5) + Vector2(cos(a) * 3.0, -2.0)
		draw_polyline(PackedVector2Array([base, mid, tip]), c, 2.2)
		Disc.dot(self, tip, 1.2, glow)


## Slowed by thorns: a few barbs pricking about it (red ones from Briarthorn's harder slow).
func _draw_thorns(body: Vector2) -> void:
	var fade := clampf(_slowed / 0.4, 0.0, 1.0)
	var c := Color(0.45, 0.9, 0.35, 0.8 * fade) if _slowed_by < 0.45 else Color(0.95, 0.25, 0.3, 0.85 * fade)
	for k in 4:
		var a := k * TAU / 4.0 + _hover_phase
		var p := body + Vector2(cos(a) * radius * 0.8, sin(a) * radius * 0.5 - radius * 0.3)
		draw_line(p, p + Vector2.from_angle(a - 0.8) * 4.0, c, 1.4)


## Healing beam: a pulsing line of light with a glow where it lands. Blessed Silver beams are
## whiter, with a silver sheen.
func _draw_heal_beam(muzzle: Vector2, to: Vector2, phase: float) -> void:
	var hc: Color = UnitTypes.get_type(type_id).get("heal_color", Color(0.4, 1.0, 0.5))
	if heal_targets > 1:
		hc = Color(0.6, 0.82, 1.0)  # pale blue, like her blessed light
	var pulse := 0.6 + 0.4 * sin(Time.get_ticks_msec() * 0.02 + phase)
	draw_line(muzzle, to, Color(hc, 0.35 * pulse), 5.0)
	draw_line(muzzle, to, Color(hc.lerp(Color.WHITE, 0.6), 0.9 * pulse), 1.5)
	Disc.dot(self, to, 4.0 + 2.0 * pulse, Color(hc, 0.35 * pulse))
	Disc.dot(self, muzzle, 2.5 + pulse, Color(hc.lerp(Color.WHITE, 0.5), 0.8))


func _draw() -> void:
	if selected:
		# Flat on the ground round its feet, with the body standing in front of it.
		draw_set_transform(Vector2(0.0, radius * 0.45), 0.0, Vector2(1.0, 0.6))
		draw_arc(Vector2.ZERO, radius + (4.0 if radius >= 10.0 else 2.5), 0.0, TAU, 24, Color(0.4, 1.0, 0.4, 0.85), 1.5)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# Attack feedback: ranged units kick back from the recoil, melee units lunge at the target.
	# Units with a drawn attack animation (the archer's draw) skip the recoil kick.
	var melee := attack_range < 60.0
	var kick := _fire_anim * _fire_anim
	if not melee and _tdef.has("attack"):
		kick = 0.0
	var heavy: bool = _tdef.has("windup")
	if heavy or _feel != null:
		kick = 0.0  # _heavy_motion or unit_feel.gd moves it instead
	var body := _facing * (kick * 6.0 if melee else -kick * 3.5) + _jolt
	if _freeze > 0.0:
		body += (_freeze_at - position).limit_length(12.0) \
				+ _freeze_jolt.normalized() * 1.8 * sin(_freeze * 190.0)
	var r := radius * (1.0 + kick * 0.08)
	if not flying and game.terrain.is_wet(position) and not _tdef.get("hover", false):
		Wilds.draw_wading(self)
	if _tdef.get("hover", false):
		body += _draw_hover()
	if flying:
		body += _draw_flight()
	var anim: Array = _anim_state() if _freeze <= 0.0 else _freeze_anim
	var look := _look if _freeze <= 0.0 else _freeze_facing
	var tex: Array = []
	if _tdef.has("sprite"):  # the sheet's textures, looked up once per animation, not every draw
		tex = _sheets.get(anim[0], [])
		if tex.is_empty():
			tex = UnitTypes.sheet_textures(type_id, anim[0], variant)
			_sheets[anim[0]] = tex
	if heavy:
		var motion := _heavy_motion()
		var foot := Vector2(0.0, r * HEAVY_FOOT)
		draw_set_transform(body + foot + _facing * motion[0], motion[1], motion[2])
		UnitTypes.draw_body(self, type_id, -foot, r, look, color, _hit_flash * 0.7, anim[0], anim[1], variant, tex)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	elif _feel != null:
		var motion: Array = _feel.motion()
		var foot := Vector2(0.0, r * _feel.spec.foot)
		_feel.draw_under()
		draw_set_transform(body + foot + motion[0], motion[1], motion[2])
		if _tdef.has("storm"):
			Tempest.draw_unit(self, -foot)
		else:
			UnitTypes.draw_body(self, type_id, -foot, r, look, Color(color, thin), _hit_flash * 0.7, anim[0], anim[1], variant, tex)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		_feel.draw_over(body + motion[0])
	else:
		UnitTypes.draw_body(self, type_id, body, r, look, color, _hit_flash * 0.7, anim[0], anim[1], variant, tex)  # flashes white when hit
	if surge > 0.0:
		Paragon.draw_surge(self)
	if veiled > 0.0:
		Herd.draw_veil(self, body)
	if rank > 0:
		Veterans.draw(self)
	if lurking and player_id == game.HUMAN:
		Wilds.draw_hidden(self)
	if marked > 0.0:
		Midtier.draw_mark(self, body)
	if _tdef.get("aura", false):
		_draw_aura(body)
	if _on_bloom and race == "faedrel":
		_draw_blessings(body)
	if _tdef.get("blinks", false) and game.players[player_id].upgrades.has("blink"):
		_draw_blink_motes(body)
	if race == "abyssal":
		_draw_abyssal(body)
	if _burn_time > 0.0:
		_draw_burn(body)
	if _stunned > 0.0:
		_draw_stun(body)
	if ability == "anchor":
		if selected and min_range > 0.0:
			# The ground it can't shoot: a faint, broken ring of embers at its minimum range.
			var mr := min_range + radius
			for k in 24:
				var a := k * TAU / 24.0
				draw_arc(Vector2.ZERO, mr, a, a + TAU / 48.0, 4, Color(1.0, 0.45, 0.15, 0.35), 1.5)
	elif is_held() and (ability != "aegis" or _held > 0.0):
		_draw_roots()
	elif _slowed > 0.0:
		_draw_thorns(body)
	if carrying > 0:
		# A mineral chunk held in front.
		var at := body + _facing * (radius + 3.0)
		var s := 4.0
		draw_colored_polygon(PackedVector2Array([at + Vector2(0, -s), at + Vector2(s * 0.8, 0), at + Vector2(0, s), at + Vector2(-s * 0.8, 0)]), Color(0.45, 0.85, 1.0) if not carries_essence else Color(0.85, 0.5, 1.0))
	var muzzle := body + UnitTypes.muzzle_offset(type_id, r, _facing)
	if _healing and target != null and _feel == null:
		_draw_heal_beam(muzzle, target.position - position, 0.0)
	if _healing2 and game.is_valid_target(_heal2) and _feel == null:
		_draw_heal_beam(muzzle, _heal2.position - position, 1.7)  # out of step with the first
	var arrow: bool = _tdef.get("shot_style", "") in ["arrow", "thorn"]
	if _shot_time > 0.0 and not melee:
		var to: Vector2 = _shot_to - position
		if arrow or _tdef.get("shot_style", "") in ["orb", "fire", "light"]:
			pass  # arrows and orbs fly in world space: main.gd's "arrow" and "orb" effects
		else:
			var shot: Color = _tdef.get("shot_color", Color(1.0, 0.95, 0.6))
			draw_line(muzzle, to, Color(shot, 0.9), 2.0)
			draw_line(muzzle, to, Color(1.0, 1.0, 1.0, 0.6), 0.8)
	if _fire_anim > 0.4:
		var f := (_fire_anim - 0.4) / 0.6
		if heavy or _feel != null:
			pass  # treefolk_fx.gd and unit_feel.gd draw their own blows
		elif melee:  # swipe arc in front
			var c := Color(0.6, 0.9, 1.0, f) if order == Order.GATHER else Color(1, 1, 0.85, f)
			draw_arc(body, radius + 6.0, _facing.angle() - 0.9, _facing.angle() + 0.9, 10, c, 3.0)
		elif not arrow and not _tdef.has("ability"):  # muzzle flash
			Disc.dot(self, muzzle, 2.0 + 4.0 * f, Color(_tdef.get("shot_color", Color(1.0, 0.9, 0.5)), f))
			Disc.dot(self, muzzle, 1.0 + 2.0 * f, Color(1, 1, 1, f))
