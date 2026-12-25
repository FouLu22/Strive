class_name ElementHit
extends RefCounted
## What an element spell, or a blow with an element on her fists, does to a foe it hits.
## Enemies call on_hit() after their armour checks (Enemy._spell_damage),
## so every enemy and boss resolves it the same way.
## Reactions: wet doubles lightning damage, chill on a wet foe freezes it, fire thaws ice and
## dries the wet, water and ice put out burning. STUDIO.md "Element magic".
const E := ElementSpells.E

var key: String
var counts: Array[int]
## Carried by her fists (false for the spell itself).
var imbue := false
var secondary := false
var heavy := false
const FIELD := preload("res://scripts/items/mayhem_field.gd")
## Extra chill stacks (Ice x2 shards freeze in one hit).
var chill := 0
var knockback := 0.0
var stun := 0.0


func _init(combo: String, imbued := false) -> void:
	key = combo
	counts = ElementSpells.counts(combo)
	imbue = imbued
	chill = counts[E.ICE]
	if counts[E.EARTH] > 0:
		knockback = 200.0 + 60.0 * counts[E.EARTH]
		stun = [0.0, 0.0, 0.5, 1.0][counts[E.EARTH]]


## Hitbox carrying this payload, for damage dealt directly by a spell.
func hitbox(damage: int, source: Node2D, at: Vector2) -> Hitbox:
	var hb := Hitbox.new()
	hb.damage = damage
	hb.knockback = knockback if knockback > 0.0 else 60.0
	hb.source = source
	hb.position = at
	hb.infusion = self
	return hb


## Deals `damage` to `foe` through its normal hurt path (armour, flinch, death, boss bar).
func strike(foe: Enemy, damage: int, source: Node2D) -> void:
	if not is_instance_valid(foe) or foe.hp <= 0 or foe.is_queued_for_deletion():
		return
	if not foe.hurtbox.monitoring:
		return
	var hb := hitbox(damage, source, source.global_position if is_instance_valid(source) else foe.global_position)
	foe._on_hurt(hb)
	hb.free()


## Called by the enemy after armour and invulnerability. Returns extra damage.
## Only one primary reaction per contact. A burst can prime another foe but
## cannot itself emit a burst or inherit the blow's on-hit bonuses.
func on_hit(foe: Enemy, weapon: Hitbox, _crystal_scale: float) -> int:
	var st := ElementStatus.of(foe)
	st.credit(weapon.source)
	if secondary:
		st.can_spread = false
	st.last_element = ElementSpells.dominant(key)
	var fire := counts[E.FIRE]
	var ice := counts[E.ICE]
	var spark := counts[E.LIGHTNING]
	var earth := counts[E.EARTH]
	var water := counts[E.WATER]
	var wet := st.wet > 0
	var lit := st.burning > 0
	var charged := heavy or earth >= 2 or (not imbue and weapon.damage >= 6)
	var bonus := 0
	var label := ""
	var ready := not secondary and (st.reaction_left <= 0 or foe.frozen or (lit and water and st.reaction != "Steam Burst"))
	if ready:
		if foe.frozen and spark and not (fire or earth):
			FIELD.shatter(foe, false, true)
			label = "Arc Fracture"
			bonus = 3
		elif foe.frozen and (fire or earth):
			FIELD.shatter(foe, fire > 0)
			label = "Thermal Shock" if fire else "Shatter"
			bonus = 3 if fire else 4
		elif wet and spark:
			st.dry()
			FIELD.conduct(foe)
			label = "Electrocution"
			bonus = weapon.damage
		elif wet and ice and st.immune <= 0:
			label = "Flash Freeze"
		elif wet and earth:
			label = "Mud"
			st.dry()
			st.bogged = 2.4
			st.show_mud()
			st.stagger_for(0.75)
			weapon.knockback = 0
		elif (lit and water) or (wet and fire):
			label = "Steam Burst"
			FIELD.steam(foe)
			bonus = 2
			st.stagger_for(0.35)
		elif lit and spark:
			label = "Plasma Burst"
			bonus = 2 + st.heat
			st.put_out()
			FIELD._burst(foe, "F")
			st.jump_from(weapon.source, 1)
		elif lit and fire and (st.heat >= 2 or heavy):
			label = "Combustion"
			bonus = 3
			st.put_out()
			FIELD._burst(foe, "F")
		elif st.shocked > 0 and water:
			label = "Conductive Surge"
			st.shocked = 0.0
			st.jump_from(weapon.source, 2)
			bonus = 2
			preload("res://scripts/vfx/directional_reactions.gd").play(foe, foe.global_position, "charged_water", "zap")
		elif st.armor > 0 and earth and charged:
			label = "Armor Break"
			st.armor = 0
			st.fractured = 4.0
			bonus = 2
			VFX.spawn(&"dirt-explosion", foe.global_position)
	if label != "":
		st.trigger(label, bonus)
		Audio.sfx(&"shield_block" if earth else &"explosion_small", 0.85 + 0.12 * st.last_element)
	if fire and not water:
		if wet:
			st.dry()
		elif not foe.frozen:
			st.ignite(1.0 + 2.0 * fire)
			if not secondary:
				st.heat = mini(3, st.heat + fire)
				# Ignite a nearby foe on death, but secondary burns cannot spread.
				st.can_spread = label != "Combustion"
				if st.can_spread:
					FIELD.arm(foe)
	if water:
		st.soak(6.0)
		if imbue and not secondary:
			var buffs := st.support()
			if buffs:
				buffs.siphon(foe)
	if ice:
		st.put_out()
		st.chill(chill + (1 if heavy else 0))
	if spark:
		st.shock()
		if not secondary and imbue and label not in ["Electrocution", "Plasma Burst", "Arc Fracture"]:
			st.jump_from(weapon.source, 2 if heavy else 1)
	if earth and not secondary:
		st.stagger_for(maxf(stun, 0.6 if charged else 0.28))
	# Fragments, chains and field pulses use their own damage budgets. Only
	# the initiating hit earns the conductive target's lightning bonus.
	if st.profile == "conductive" and spark and not secondary:
		bonus += 1
	if st.armor > 0 and earth == 0:
		weapon.knockback *= 0.55
		bonus -= mini(1, maxi(0, weapon.damage - 1))
	elif st.fractured > 0 and label != "Armor Break" and not secondary:
		bonus += 1
	if imbue and not secondary:
		preload("res://scripts/vfx/mayhem_fx.gd").impact(foe.get_parent(), key, foe.global_position, weapon.knock_dir(foe.global_position), heavy)
	return bonus
