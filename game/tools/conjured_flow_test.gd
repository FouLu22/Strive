extends SceneTree
## Arena-only, real key input. A floating weapon: she is empty-handed between attacks, the blow lands early, she can
## dodge out at any time while a launched weapon finishes, one early press is kept, and the combo survives a dodge.
const HOME := Vector2(240, 170)
var hero: Node2D
var rack: Node
var arena: Node
var failures: Array[String] = []


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, label: String) -> void:
	if not ok:
		print("FAIL ", label)
		failures.append(label)


func _frames(count: int) -> void:
	for i in count:
		await physics_frame


func _key(action: StringName, down: bool) -> void:
	for binding in InputMap.action_get_events(action):
		if binding is InputEventKey:
			var ev: InputEventKey = binding.duplicate()
			ev.pressed = down
			if ev.keycode == KEY_NONE:
				ev.keycode = ev.physical_keycode
			Input.parse_input_event(ev)
			return


func _tap(action: StringName) -> void:
	_key(action, true)
	await _frames(2)
	_key(action, false)


func _foe(at: Vector2) -> Node2D:
	var foe: Node2D = arena.spawn_practice(0, arena.to_local(HOME + at), true)
	foe.remove_from_group(&"practice_dummy")
	foe.hp = 100
	return foe


func _reset(facing := Vector2.RIGHT) -> void:
	await _frames(70)
	for foe in get_nodes_in_group(&"enemies"):
		foe.queue_free()
	call_group(&"mayhem_field", &"queue_free")
	await _frames(3)
	hero.global_position = HOME
	hero.facing = facing


## Ticks until `test` holds, or -1.
func _until(test: Callable, limit := 60) -> int:
	for i in limit:
		if test.call():
			return i
		await physics_frame
	return -1


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	for i in 240:
		var main := get_first_node_in_group(&"main")
		if main and main.player and not main._busy:
			hero = main.player
			break
		await physics_frame
	if not hero or not hero.arsenal:
		print("CONJURED FLOW TEST FAIL: Arena required")
		quit(1)
		return
	await _frames(20)
	rack = hero.arsenal
	arena = get_first_node_in_group(&"element_arena")
	rack.conjure("F")
	_check(rack.blade.visible_now(), "shows itself when chosen")
	await _reset()
	_check(not rack.blade.visible_now() and hero.sprite.animation.begins_with("idle_"), "empty-handed at rest")

	var foe := _foe(Vector2(34, 0))
	await _frames(2)
	_tap(&"attack")
	var ticks := await _until(func(): return foe.hp < 100)
	_check(ticks > 0 and ticks <= 9, "first blow lands within 9 ticks (%d)" % ticks)
	_check(foe.hp <= 97, "greatsword damage")
	await _reset()
	_check(not rack.blade.visible_now(), "dissolves after the attack")

	# The phase dash: she leaves her streak where she started, is only light for a moment, and is whole again when she may attack.
	await _reset()
	_key(&"dash", true)
	await _until(func(): return hero.state == hero.State.DASH, 6)
	_key(&"dash", false)
	var began: Vector2 = hero.global_position
	await _until(func(): return hero.sprite.frame == 7)
	var streaks := get_nodes_in_group(&"directional_part").filter(func(part): return part.path.begins_with("streak_"))
	_check(streaks.size() == 1 and streaks[0].path == "streak_00" and streaks[0].global_position.distance_to(began) < 6.0, "one streak stays where the dash began")
	_check(not hero.get_node("Shadow").visible, "no shadow while she is light")
	await _until(func(): return hero.state != hero.State.DASH)
	_check(hero.get_node("Shadow").visible and hero.global_position.x - HOME.x > 60.0, "whole again at the end of the dash")
	await _until(func(): return hero.sprite.animation == &"dash_end_east", 4)
	_check(hero.sprite.animation == &"dash_end_east", "she slides out of the dash")
	await _until(func(): return hero.sprite.animation == &"idle_east", 20)
	_check(hero.sprite.animation == &"idle_east", "and then stands")

	# Dodge before the weapon is launched: nothing lands. After: it finishes without her.
	foe = _foe(Vector2(34, 0))
	_tap(&"attack")
	await _until(func(): return hero.state == hero.State.ATTACK)
	await _tap(&"dash")
	_check(hero.state == hero.State.DASH, "dodge cancels the wind-up")
	await _frames(20)
	_check(foe.hp == 100, "a cancelled wind-up does no harm")
	await _reset()
	foe = _foe(Vector2(34, 0))
	_tap(&"attack")
	await _until(func(): return rack.blade.launched() and rack.phase == "attack")
	_key(&"dash", true)
	await _until(func(): return hero.state == hero.State.DASH, 6)
	_key(&"dash", false)
	_check(hero.state == hero.State.DASH, "dodge leaves the swing at once")
	await _frames(12)
	_check(foe.hp <= 97, "a launched weapon still lands")

	# The combo continues out of that dodge, through a thrust thrown during it.
	await _reset()
	_tap(&"attack")
	await _until(func(): return rack.progress > 0.45 and rack.phase == "attack")
	await _tap(&"dash")
	await _frames(3)
	await _tap(&"attack")
	ticks = await _until(func(): return rack._clip == "dash_strike")
	_check(ticks >= 0 and hero.sprite.animation.begins_with("arsenal_fire_dash_strike_"), "attack during a dodge thrusts")
	await _frames(6)
	await _tap(&"attack")
	ticks = await _until(func(): return rack._clip.begins_with("strike"))
	_check(rack._clip == "strike2", "the combo goes on after the thrust (%s)" % rack._clip)

	# One early press is kept, and never two.
	await _reset()
	var before: int = rack.strikes
	await _tap(&"attack")
	await _frames(3)
	await _tap(&"attack")
	await _frames(90)
	_check(rack.strikes == before + 2, "an early press is remembered once (%d)" % (rack.strikes - before))

	# The rhythm between strikes is that of the held weapon: 19 and 20 frames.
	await _reset()
	_key(&"attack", true)
	await _until(func(): return rack._clip == "strike1")
	_key(&"attack", false)
	await _frames(5)
	_tap(&"attack")
	ticks = 7 + await _until(func(): return rack._clip == "strike2")
	_check(ticks >= 16 and ticks <= 21, "second strike follows in time (%d)" % ticks)

	# Aim help turns her toward an enemy near her aim only, and never against the right stick.
	for sample in [[deg_to_rad(28), true], [deg_to_rad(100), false]]:
		await _reset()
		foe = _foe(Vector2.RIGHT.rotated(sample[0]) * 40)
		await _frames(2)
		rack.attack()
		_check((absf(rack.aim.angle_to(foe.global_position - HOME)) < 0.05) == sample[1], "aim help at %d degrees" % rad_to_deg(sample[0]))
	await _reset()
	foe = _foe(Vector2.RIGHT.rotated(0.5) * 40)
	_key(&"spell_right", true)
	await _frames(2)
	if not hero.elements.explicit_aim().is_zero_approx():
		rack.attack()
		_check(rack.aim.is_equal_approx(Vector2.RIGHT), "her own aim is kept")
	_key(&"spell_right", false)

	# The finisher stops the game once. Its burn and burst do not stop it again.
	await _reset()
	foe = _foe(Vector2(34, 0))
	await _frames(2)
	rack.attack(false, 2)
	var stops := 0
	var slow := false
	for i in 200:
		await physics_frame
		if Engine.time_scale < 0.5 and not slow:
			stops += 1
		slow = Engine.time_scale < 0.5
	_check(foe.hp <= 95 and stops == 1, "one stop per finisher (%d)" % stops)
	load("res://scripts/items/element_hit.gd").new("L").strike(foe, 1, hero)
	_check(Engine.time_scale < 0.5, "a spell on a burning enemy still stops")

	await _others()

	# A hit taken mid wind-up dissolves the weapon.
	await _reset()
	rack.attack()
	await _frames(1)
	var hb := Hitbox.new()
	hb.damage = 1
	hb.position = HOME + Vector2(-10, 0)
	hero._on_hurt(hb)
	hb.free()
	await _frames(24)
	_check(not rack.blade.visible_now(), "hurt lets the weapon go")
	_check(is_equal_approx(Engine.time_scale, 1.0), "normal speed afterwards")
	await _frames(60)
	print("CONJURED FLOW TEST PASS" if failures.is_empty() else "CONJURED FLOW TEST FAIL: %d" % failures.size())
	quit(0 if failures.is_empty() else 1)


## The spear, daggers, hammer and bow keep the same promises, each at its own pace.
func _others() -> void:
	for id: String in ["I", "L", "E", "W"]:
		var flow: Dictionary = rack.FLOW[id]
		var move: Array = rack.MOVES[id][0]
		var travel := 12 if id == "W" else 0
		await _reset()                 # first, so the switch does not count as a perfect one
		rack.conjure(id)
		await _frames(60)
		_check(rack.weapon == id and not rack.blade.visible_now() and hero.sprite.animation.begins_with("idle_"), id + ": empty-handed at rest")

		var foe := _foe(Vector2(32, 0))
		await _frames(2)
		_tap(&"attack")
		await _until(func(): return rack._clip == "strike1")
		# This enemy conducts: lightning does one more to it.
		var ticks := await _until(func(): return foe.hp < 100)
		_check(ticks >= flow.strike1[0] - 2 and ticks <= flow.strike1[0] + 2 + travel, "%s: first blow on time (%d)" % [id, ticks])
		_check(100 - foe.hp == move[1] + (1 if id == "L" else 0), "%s: damage %d" % [id, 100 - foe.hp])
		await _reset()
		_check(not rack.blade.visible_now(), id + ": dissolves after the attack")

		# Out of a launched attack, through a thrust, and on with the combo.
		foe = _foe(Vector2(32, 0))
		_tap(&"attack")
		await _until(func(): return rack.blade.launched() and rack.phase == "attack")
		await _tap(&"dash")
		_check(hero.state == hero.State.DASH, id + ": dodge leaves the attack at once")
		await _frames(4)
		await _tap(&"attack")
		_check(foe.hp < 100, id + ": a launched weapon still lands")
		ticks = await _until(func(): return rack._clip == "dash_strike")
		_check(ticks >= 0, id + ": attack during a dodge")
		await _frames(6)
		await _tap(&"attack")
		await _until(func(): return rack._clip.begins_with("strike"))
		_check(rack._clip == "strike2", "%s: the combo goes on (%s)" % [id, rack._clip])

		# A whole combo from held rhythm: every stage in turn, each when the last allows it, the weapon never jumping.
		await _reset()
		var seen: Array[String] = []
		var since := 0
		var last := ""
		var spots: Array[Vector2] = []
		var leap := 0.0
		for i in 150:
			if rack._clip != last:
				if last != "" and rack._clip != "":
					var full := roundi(rack.MOVES[id][seen.size() - 1][0])
					_check(since >= flow[last][1] - 1 and since <= full + 2, "%s: %s to %s after %d" % [id, last, rack._clip, since])
				last = rack._clip
				since = 0
				if last != "" and not last in seen:
					seen.append(last)
			since += 1
			if i % 6 == 0:
				_key(&"attack", i % 12 == 0)
			var now: Array[Vector2] = []
			for b in rack.blade._bodies:
				if rack.blade.visible_now() and seen.size() > 0 and rack.blade.move == last:
					now.append(rack.blade.place(b.pose, rack.blade.aim)[0])
			if now.size() == spots.size():
				for k in now.size():
					leap = maxf(leap, now[k].distance_to(spots[k]))
			spots = now
			await physics_frame
			if seen.size() == rack.MOVES[id].size() and rack._clip != last:
				break
		_key(&"attack", false)
		_check(seen.size() == rack.MOVES[id].size(), "%s: every stage in turn %s" % [id, seen])
		_check(leap > 0.0 and leap < 26.0, "%s: the weapon moves without jumping (%.1f)" % [id, leap])
		if id == "L":
			_check(rack.blade._bodies.size() == 2, "two daggers")
		if id == "I":   # another weapon called up during the circle does not cut it short
			await _reset()
			var ring: Array[Node2D] = []
			for turn: float in [-0.9, 0.0, 0.9]:
				ring.append(_foe(Vector2.RIGHT.rotated(turn) * 36))
			await _frames(2)
			rack.attack(false, 2)
			await _frames(4)
			rack.conjure("E")
			await _frames(30)
			_check(rack.weapon == "E" and ring.all(func(f: Node2D) -> bool: return f.hp < 100), "a switch does not cost the circle a hit")
