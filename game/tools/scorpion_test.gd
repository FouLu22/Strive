extends SceneTree
## The Sand Scorpion in the arena (sand_scorpion.gd), fought with Kiana's own hands and feet and real key presses:
## its armour, the finishing kick that throws it over while its stinger is stuck, and a whole fight won that way.
##   xvfb-run godot --path game --fixed-fps 60 --script res://tools/scorpion_test.gd -- /tmp/scorpion [spells]
## "spells" also casts every spell at it while it stands and while its stinger is stuck.
## Prints "SCORPION TEST PASS" / "SCORPION TEST FAIL: ...".
const HOME := Vector2(240, 150)
const LIMIT := 150 * 60        ## a whole fight, in ticks
var out_dir := ""
var hero: Node2D               ## kiana.gd (named classes that use the autoloads cannot be named in a test)
var arena: Node
var main: Node
var boss: Node2D
var _held := {}
var _fails: Array[String] = []


func _initialize() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out_dir = args[0]
		DirAccess.make_dir_recursive_absolute(out_dir)
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


func _frames(n: int) -> void:
	for i in n:
		await physics_frame


func _until(test: Callable, limit := 120) -> bool:
	for i in limit:
		if test.call():
			return true
		await physics_frame
	return false


func _shot(label: String) -> void:
	if out_dir == "" or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(label + ".png"))


## Presses or releases the key that is bound to an action.
func _send(action: StringName, down: bool) -> void:
	if _held.get(action, false) == down:
		return
	_held[action] = down
	for bound in InputMap.action_get_events(action):
		if bound is InputEventKey:
			var e: InputEventKey = bound.duplicate()
			e.pressed = down
			if e.keycode == KEY_NONE:
				e.keycode = e.physical_keycode
			Input.parse_input_event(e)
			return


func _tap(action: StringName) -> void:
	_send(action, true)
	await _frames(2)
	_send(action, false)


func _walk(way: Vector2) -> void:
	_send(&"move_right", way.x > 0.35)
	_send(&"move_left", way.x < -0.35)
	_send(&"move_down", way.y > 0.35)
	_send(&"move_up", way.y < -0.35)


## A fresh boss that stands still, with Kiana at its claws.
func _fresh() -> void:
	_walk(Vector2.ZERO)
	arena.clear_practice()
	await _frames(30)
	var index: int = arena.PRACTICE.find_custom(func(p: Array) -> bool: return p[0] == "Sand Scorpion (boss)")
	boss = arena.spawn_practice(index, HOME)
	load("res://scripts/enemies/enemy.gd").ai_frozen = true
	hero.global_position = boss.global_position + Vector2(-27, 14)
	hero.velocity = Vector2.ZERO
	hero.facing = Vector2.RIGHT
	await _frames(40)


## The tail comes down away from her, so the kick alone is judged.
func _stick() -> void:
	boss._start_sting()
	hero.hurtbox.set_deferred(&"monitoring", false)
	await _until(func() -> bool: return boss.state == boss.S.STUCK)


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	await _until(func() -> bool:
		main = get_first_node_in_group(&"main")
		return main != null and main.player != null and not main._busy, 300)
	hero = main.player if main else null
	if hero == null:
		print("SCORPION TEST FAIL: no arena")
		quit(1)
		return
	arena = get_first_node_in_group(&"combat_trials")
	hero.take_style(true)
	await _frames(5)
	await _armour()
	await _finisher()
	await _signs()
	if "spells" in OS.get_cmdline_user_args():
		await _spells()
	hero.hurtbox.set_deferred(&"monitoring", true)
	await _fight()
	if _fails.is_empty():
		print("SCORPION TEST PASS")
		quit(0)
	else:
		print("SCORPION TEST FAIL: ", "; ".join(_fails))
		quit(1)


func _combo() -> void:
	await _tap(&"attack")
	await _until(func() -> bool: return hero.arsenal._clip == "jab" and hero.arsenal._elapsed() >= 4.0, 20)
	await _tap(&"kick")
	await _until(func() -> bool: return hero.arsenal._clip == "spin_kick", 30)
	await _until(func() -> bool: return hero.arsenal._clip != "spin_kick" or boss.state == boss.S.FLIPPED, 60)


func _armour() -> void:
	await _fresh()
	hero.hurtbox.set_deferred(&"monitoring", false)
	var before: int = hero.arsenal.strikes
	await _combo()
	_check(hero.arsenal.strikes >= before + 2, "a punch and a kick are thrown")
	_check(boss.state == boss.S.CHASE and boss.hp == boss.max_hp, "on its feet its armour turns even a finishing kick")


func _finisher() -> void:
	await _fresh()
	await _stick()
	await _tap(&"attack")
	await _frames(30)
	_check(boss.state == boss.S.STUCK and boss.hp == boss.max_hp, "a punch glances off while the stinger is stuck")
	await _fresh()
	await _stick()
	await _tap(&"kick")
	await _frames(45)
	_check(boss.state == boss.S.STUCK and boss.hp == boss.max_hp, "and so does a kick on its own")
	await _fresh()
	await _stick()
	await _shot("stuck")
	await _combo()
	_check(boss.state == boss.S.FLIPPED, "a kick that ends the punches throws it on its back")
	_check(boss.hp == boss.max_hp, "the kick that turns it over does not hurt it yet")
	await _frames(20)
	await _shot("flipped")
	await _tap(&"attack")
	await _frames(20)
	_check(boss.hp < boss.max_hp, "on its back every blow hurts")


func _box(c: Control) -> Rect2:
	return c.get_global_transform_with_canvas() * Rect2(Vector2.ZERO, c.size)


## Its name has a plate behind it, and messages stay clear of the name and the health bar, in a bigger font too.
func _signs() -> void:
	var hud := get_first_node_in_group(&"hud")
	await _fresh()
	var bar: Node = arena._bar
	for font_size in [12, 18]:
		bar._name.add_theme_font_size_override(&"font_size", font_size)
		hud._toast.add_theme_font_size_override(&"font_size", font_size)
		for text in ["Saved", "Stinger stuck! Punch, then kick!", "Could not save. Try again from Pause."]:
			hud.toast(text)
			await _frames(12)
			var message := _box(hud._toast_box)
			_check(not message.intersects(_box(bar._bar)) and not message.intersects(_box(bar._plate)), "\"%s\" is clear of the boss bar at size %d" % [text, font_size])
			_check(root.get_visible_rect().encloses(message), "and on the screen")
		_check(_box(bar._plate).encloses(_box(bar._name)) and not _box(bar._plate).intersects(_box(bar._bar)), "the plate holds the name above the health bar")
		await _shot("signs_%d" % font_size)
	hud._toast.remove_theme_font_size_override(&"font_size")
	arena.clear_practice()
	await _frames(30)
	hud.toast("Saved")
	await _frames(12)
	_check(_box(hud._toast_box).end.y > root.get_visible_rect().end.y - 24.0, "without a boss they are back in the corner")
	await _shot("corner")


func _spells() -> void:
	var magic: Node = hero.elements
	var book: Script = load("res://scripts/items/element_spells.gd")
	var keys: Array = Array(book.all_keys())
	var hurt := []
	for stuck in [false, true]:
		for area in [0, 1]:
			for key in keys:
				if not is_instance_valid(boss) or boss.hp < boss.max_hp or boss.state not in [boss.S.CHASE, boss.S.STUCK]:
					await _fresh()
				if stuck:
					boss.state = boss.S.STUCK
					boss._t = 3.0
				magic.reset_cooldowns()
				hero.state = hero.State.MOVE
				hero.global_position = boss.global_position + Vector2(-34, 6)
				hero.facing = Vector2.RIGHT
				magic.queue.assign(book.elements_of(key))
				magic.release(area)
				await _frames(100)
				if boss.hp < boss.max_hp or boss.state == boss.S.FLIPPED:
					hurt.append([key, "area" if area else "forward", "stuck" if stuck else "standing", boss.max_hp - boss.hp])
	print("  spells that hurt or turn it: ", hurt)


## She waits near it, leaves the red circle, and comes in when the stinger is stuck. Never dies: she is not a player.
func _fight() -> void:
	await _fresh()
	load("res://scripts/enemies/enemy.gd").ai_frozen = false
	var gs := root.get_node("GameState")
	var flips := 0
	var last := -1
	var beaten := [false]
	var angry := false
	boss.defeated.connect(func() -> void: beaten[0] = true)
	var t := 0
	while t < LIMIT and not beaten[0]:
		t += 1
		gs.heal(1)
		if boss.state != last:
			last = boss.state
			flips += int(last == boss.S.FLIPPED)
			angry = angry or boss.phase == 2
		var gap: Vector2 = boss.global_position - hero.global_position
		_send(&"attack", false)
		_send(&"kick", false)
		_send(&"dash", false)
		if boss.state in [boss.S.STUCK, boss.S.FLIPPED]:
			_walk(gap if gap.length() > 34.0 else Vector2.ZERO)
			if gap.length() < 48.0 and t % 4 == 0:
				var arts: Node = hero.arsenal
				_send(&"kick" if arts._clip in ["jab", "cross"] and arts._elapsed() >= 4.0 else &"attack", true)
		elif boss.state in [boss.S.STING, boss.S.SNAP, boss.S.UNDER, boss.S.ERUPT] and gap.length() < 64.0:
			_walk(Vector2(-gap.x, -absf(gap.y) if hero.global_position.y > 190.0 else -gap.y))
			if t % 40 == 0:
				_send(&"dash", true)
		else:
			_walk(gap if gap.length() > 60.0 else Vector2.ZERO)
		await physics_frame
	_walk(Vector2.ZERO)
	print("  fight: %.1f s, turned over %d times, hp left %s" % [t / 60.0, flips, boss.hp if is_instance_valid(boss) else 0])
	_check(angry, "it gets angry at half health")
	_check(beaten[0], "she can beat it with punches and kicks alone")
