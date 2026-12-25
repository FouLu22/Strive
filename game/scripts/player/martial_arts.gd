extends "res://scripts/player/conjured_arsenal.gd"
## Arena combat with her own hands and feet (kiana/arena_style="martial", docs/arena-mode.md "Martial arts").
## Punch: jab, then cross. Kick: a spinning heel kick, stronger when it ends the punches. Imbue sets her fists alight.
## The attack clock, buffer, dodge and spells are those of the conjured weapons, and one drawn picture is one tick.
const TRAIL_NODE := preload("res://scripts/player/fist_flame.gd")
const LIMB := {"jab": "left", "cross": "right", "spin_kick": "foot"}
## pictures: whole blow in ticks | hits: first and last tick that can hurt | next: when another blow or a step may follow
## reach: from her feet to the enemy's | cone: how far aside it still hits (dot product) | step: how far she moves by herself
## stop: how near she comes | leap: how much farther she goes to reach an enemy | push: knockback | sound: pitch
const BLOWS := {
	"jab": {"pictures": 20, "hits": [5, 8], "next": 10, "damage": 1, "reach": 33.0, "cone": 0.70, "step": 7.0, "stop": 27.0, "leap": 20.0, "push": 45.0, "sound": 1.35},
	"cross": {"pictures": 24, "hits": [6, 9], "next": 13, "damage": 2, "reach": 35.0, "cone": 0.62, "step": 8.0, "stop": 28.0, "leap": 22.0, "push": 80.0, "sound": 1.12},
	"spin_kick": {"pictures": 38, "hits": [14, 18], "next": 29, "damage": 3, "reach": 39.0, "cone": 0.25, "step": 9.0, "stop": 31.0, "leap": 26.0, "push": 250.0, "sound": 0.8},
}
const PUNCHES := ["jab", "cross"]
const FINISH := 2            ## extra damage of a kick that ends the punches
const ARC := 1.05            ## how far (radians) a blow may turn toward an enemy
const BESIDE := 46.0         ## without a direction held she turns to any enemy this near, even behind her
const BACK := 7.0            ## and she gives this much ground when one stands too close for the blow
const ELEMENTS := ["", "F"]  ## what her fists can carry so far
const WARY := 120.0          ## she keeps her guard up while an enemy is this near
const CALM := 1.6            ## and for so many seconds after a blow
const HANDS := "res://assets/rebirth/fighter/joints.json"
static var joints := {}
var flame: Node2D
var _next := ""              ## the blow that was pressed during this one
var _seen := {}
var _landed := false
var _power := 0
var _alert := 0.0


func _ready() -> void:
	if joints.is_empty():
		joints = JSON.parse_string(FileAccess.get_file_as_string(HANDS))
	flame = TRAIL_NODE.new()
	flame.arts = self
	flame.hero = hero
	hero.add_child.call_deferred(flame)


func _exit_tree() -> void:
	if is_instance_valid(flame):
		flame.queue_free()


func walk_length() -> float:
	return 34.5


func run_length() -> float:
	return 75.0


func pose(action: StringName) -> StringName:
	return &"ready" if action == &"idle" and _alert > 0.0 else action


func braced() -> bool:
	return false


func contact_tick() -> int:
	return BLOWS[_clip].hits[0] if _clip != "" else 0


func _loose_now() -> bool:
	return _clip == "" or _elapsed() >= BLOWS[_clip].hits[0] + 2


func tick(delta: float) -> void:
	super(delta)
	if hero.state not in [hero.State.ATTACK, hero.State.DASH]:   # a hit or a spell came between
		_next = ""
	_alert = maxf(_alert - delta, 0.0)
	if Engine.get_physics_frames() % 10 == 0:
		for foe in ElementCaster.foes(get_tree()):
			if foe.global_position.distance_squared_to(global_position) < WARY * WARY:
				_alert = maxf(_alert, 0.5)


## Where a fist, palm or foot is drawn right now: x and y in the world, z is 1 when it is nearer to the viewer than her body.
func limb(name: String) -> Vector3:
	var tex: Texture2D = hero.sprite.sprite_frames.get_frame_texture(hero.sprite.animation, hero.sprite.frame)
	var clip: String = tex.get_meta(&"clip", "") if tex else ""
	if not joints.has(clip):
		return Vector3(hero.global_position.x, hero.global_position.y - 20.0, 1.0)
	var at: Array = joints[clip][name][tex.get_meta(&"row")][tex.get_meta(&"column")]
	return Vector3(hero.global_position.x + at[0] * 0.5, hero.global_position.y + at[1] * 0.5, at[2])


func hand_at(other := false) -> Vector2:
	var at := limb("right" if other else "left")
	return Vector2(at.x, at.y)


## Imbue puts an element on her fists and feet. An empty Imbue lets it go.
func conjure(key: String) -> bool:
	if key not in ELEMENTS:
		hero._toast("For now only Fire answers to her fists")
		Audio.sfx(&"ui_error")
		return false
	if key == weapon:
		if key != "":
			hero._toast("Her fists already burn")
		return true
	previous = weapon
	weapon = key
	switches += 1
	if key == "":
		Audio.sfx(&"ui_move", 0.78)
	else:
		Audio.sfx(FX.CAST[ElementSpells.dominant(key)], 1.18, -6.0)
		VFX.flash(hero.sprite, ElementSpells.COLORS[ElementSpells.dominant(key)], 0.2)
		if hero.state == hero.State.MOVE:
			hero.cast_pose(&"cast_queue")
	return true


func charge() -> void:   # the charged blow comes later: holding the button does nothing
	pass


func dash_link(frame: float) -> bool:
	if Input.is_action_pressed(&"element_hold"):
		_next = ""
		return false
	_queue()
	if _next == "" or frame < hero.DODGE.start + hero.DODGE.iframes:
		return false
	var blow := _next
	_next = ""
	# Out of a dodge the straight right comes first: it reaches farther.
	begin("cross" if blow == "punch" else "spin_kick", true)
	return true


func attack(special := false, forced_stage := -1, _from_dash := false) -> void:
	var follows := _combo_left > 0.0 and stage == 0
	begin("spin_kick" if special else PUNCHES[clampi(forced_stage, 0, 1)] if forced_stage >= 0 else "cross" if follows else "jab")


func kick() -> void:
	begin("spin_kick")


func begin(blow: String, leaping := false) -> void:
	var move: Dictionary = BLOWS[blow]
	var ends_combo: bool = blow == "spin_kick" and _combo_left > 0.0
	stage = 0 if blow == "jab" else 1 if blow == "cross" else 2
	_power = move.damage + (FINISH if ends_combo else 0)
	_combo_left = 0.0
	_clip = blow
	_next = ""
	_seen = {}
	_landed = false
	_carry = hero.velocity
	duration = move.pictures / 60.0
	last_attack_seconds = duration
	progress = 0.0
	phase = "attack"
	_alert = CALM
	var stick: Vector2 = hero._input_dir()
	var heading: Vector2 = hero.elements._aim()
	if stick.length() > 0.1 and hero.elements.explicit_aim().is_zero_approx() and not hero.elements.has_meta(&"lab_aim"):
		heading = stick
	aim = hero._snap8(heading)
	hero.facing = aim
	# Holding a direction steps in. Standing still she mostly keeps her ground, unless an enemy is just out of reach.
	var pressing := stick.length() > 0.1 or leaping
	_step = move.step * (1.0 if pressing else 0.4) + (6.0 if leaping else 0.0)
	var target := _mark(move, stick.length() > 0.1)
	if target:
		var gap := target.global_position - global_position
		aim = gap.normalized()
		hero.facing = hero._snap8(aim)
		_step = clampf(gap.length() - move.stop, -BACK, move.leap + (10.0 if leaping else 0.0))
	hero.running = false
	hero.state = hero.State.ATTACK
	hero.combo = stage + 1
	hero._spinning = false
	hero._t = 0.0
	hero.velocity = Vector2.ZERO
	hero._play(StringName(blow), true)
	_frame(0.0)
	flame.strike(LIMB[blow], move.hits, blow == "spin_kick")
	Audio.sfx(&"sword_swing_heavy" if blow == "spin_kick" else &"sword_swing", move.sound)


## No wall in between. A slime can sit with its middle inside the foot of a post, so at arm's length nothing hides it.
func _open(foe: Node2D) -> bool:
	return foe.global_position.distance_to(global_position) < 24.0 or FIELD.clear_path(hero, global_position, foe.global_position)


## The enemy she means: near, the way she is steered or looks, and not behind a wall.
func _mark(move: Dictionary, steered: bool) -> Node2D:
	if hero.elements.has_meta(&"lab_aim") or not hero.elements.explicit_aim().is_zero_approx():
		return null
	var best: Node2D = null
	var least := INF
	for foe in ElementCaster.foes(get_tree()):
		var gap: Vector2 = foe.global_position - global_position
		var off := absf(aim.angle_to(gap)) if gap.length() > 1.0 else 0.0
		if gap.length() > move.reach + move.leap or (off > ARC and (steered or gap.length() > BESIDE)):
			continue
		var cost := gap.length() + off * 24.0
		if cost < least and _open(foe):
			least = cost
			best = foe
	return best


## A press counts from the third tick of a blow, so one hasty extra tap is not kept for later.
func _queue() -> void:
	for action: StringName in [&"attack", &"kick"]:
		if hero._buffered(action):
			hero._take(action)
			_next = "punch" if action == &"attack" else "kick"


func _flow(delta: float) -> void:
	var move: Dictionary = BLOWS[_clip]
	hero._t += delta
	progress = minf(1.0, hero._t / duration)
	_frame(progress)
	_drive(move, delta)
	hero.move_and_slide()
	var now := _elapsed()
	if now >= move.hits[0] and now <= move.hits[1] + 1.0:
		_strike(move)
	_alert = CALM
	if hero._buffered(&"dash"):
		hero._take(&"dash")
		_leave()
		hero._start_dash(hero._input_dir())
		return
	if now >= 3.0:
		_queue()
	if now < move.next:
		return
	if _next != "":
		var blow := _next
		_combo_left = OPEN if _clip != "spin_kick" else 0.0
		if blow == "kick":
			kick()
		else:
			attack()
	elif progress >= 1.0 or hero._input_dir().length() > 0.1:
		_leave()
		hero.state = hero.State.MOVE


func _leave() -> void:
	_next = ""
	_combo_left = OPEN if _clip in PUNCHES else 0.0
	_finish()


## She keeps the speed she had, and is where she wants to be when the blow lands.
func _drive(move: Dictionary, delta: float) -> void:
	_carry *= exp(-16.0 * delta)
	var ends: float = move.hits[0]
	var u := (_elapsed() - 0.5) / ends
	hero.velocity = _carry
	if u > 0.0 and u < 1.0:
		hero.velocity = aim * _step * 6.0 * u * (1.0 - u) / (ends / 60.0)


func _strike(move: Dictionary) -> void:
	if _seen.is_empty():
		_seen[0] = true   # the blow is thrown, whether it meets anything or not
		strikes += 1
		hero.attacked.emit(&"martial")
		ElementCaster.zone(hero, global_position, move.reach, aim, move.cone)
		if weapon != "":
			ElementCaster.posts(hero, weapon, global_position, move.reach, {}, aim, move.cone)
	for foe in ElementCaster.foes(get_tree()):
		var gap: Vector2 = foe.global_position - global_position
		if _seen.has(foe.get_instance_id()) or gap.length() > move.reach + 5.0:
			continue
		if gap.length() > 10.0 and gap.normalized().dot(aim) < move.cone:
			continue
		if not _open(foe):
			continue
		_seen[foe.get_instance_id()] = true
		_land(foe, move)


func _land(foe: Enemy, move: Dictionary) -> void:
	if foe.hp <= 0 or foe.is_queued_for_deletion() or not foe.hurtbox.monitoring:
		return
	var hp := foe.hp
	var heavy: bool = _clip == "spin_kick"
	var hit := ElementHit.new(weapon, true) if weapon != "" else null
	var box := Hitbox.new()
	box.damage = _power
	box.knockback = move.push
	box.source = hero
	box.position = global_position
	box.set_meta(&"own_flash", true)   # fist_flame.gd draws it where the fist lands
	if hit:
		hit.heavy = heavy
		box.infusion = hit
	VFX.stops_muted = true   # this blow sets its own short stop, and a crowd shares one
	foe._on_hurt(box)
	VFX.stops_muted = false
	box.free()
	if not (foe.hp < hp or foe.is_in_group(&"practice_dummy")):
		return
	foe.settle_until = Engine.get_physics_frames() + 240
	var fell := foe.hp <= 0
	if not _landed:
		_landed = true
		var at := limb(LIMB[_clip])
		# between the fist and the middle of the enemy, so that it also sits right on a low one
		flame.burst((Vector2(at.x, at.y) + aim * 3.0).lerp(foe.global_position + Vector2(0, -11), 0.35), 11.0 if heavy else 7.5 if _clip == "cross" else 5.5)
		VFX.hitstop([0.04, 0.055, 0.095][stage] + (0.03 if fell else 0.0), 0.08)
		if heavy:
			VFX.shake(1.6, 0.12)
	if not fell:
		VFX.jolt(foe.sprite, 1.8 if heavy else 1.1)


func step(delta: float) -> void:
	var down := Input.is_action_pressed(&"element_hold")
	if down or ElementMagic.holding:
		hero._buffer.clear()
		_next = ""
		if _loose_now():
			_leave()
			hero.state = hero.State.MOVE
			hero.elements.handle_input()
			return
		if down:
			hero.elements.handle_input()
			if hero.state != hero.State.ATTACK:
				return
	_flow(delta)
