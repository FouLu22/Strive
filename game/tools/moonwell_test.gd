extends SceneTree
## The arena drawn by code (scripts/systems/moonwell.gd): it is the one that loads, spells light its floor and let go of
## it, the walls stay where they were, and the first courtyard still loads and leaves no tint behind.
##   KIANA_MODE=arena godot --headless --path game --fixed-fps 60 --script res://tools/moonwell_test.gd
## Prints "MOONWELL TEST PASS" / "MOONWELL TEST FAIL: ...".

var _fails: Array[String] = []
var main: Node


func _initialize() -> void:
	_run.call_deferred()


func _check(ok: bool, what: String) -> void:
	print(("  ok   " if ok else "  FAIL ") + what)
	if not ok:
		_fails.append(what)


func _frames(count: int) -> void:
	for i in count:
		await process_frame


func _settle(old: Node) -> void:
	for i in 300:
		main = get_first_node_in_group(&"main")
		if main and main.player and main.player != old and not main._busy:
			break
		await physics_frame
	for i in 20:
		await process_frame


func _look() -> Node:
	for title in ["Moonwell", "Courtyard"]:
		var found: Node = main.area.find_child(title, true, false)
		if found:
			return found
	return null


func _lamps(stage: Node) -> int:
	return stage._stage.material.get_shader_parameter(&"light_count")


## Walks into the left wall and returns where she stops.
func _wall() -> float:
	main.player.global_position = Vector2(60, 150)
	Input.action_press("move_left")
	for i in 60:
		await physics_frame
	Input.action_release("move_left")
	return snappedf(main.player.global_position.x, 0.01)


func _dummies_match(trials: Node) -> bool:
	var dummy: Node = trials.spawn_practice(0, Vector2(120, 120), true)
	var post: Sprite2D = main.area.entities().get_node("PracticePost0/Sprite")
	return dummy.sprite.sprite_frames.get_frame_texture(&"idle", 0) == post.texture


func _run() -> void:
	OS.set_environment("KIANA_ARENA", "moonwell")
	change_scene_to_file("res://scenes/core/boot.tscn")
	await _settle(null)
	var stage := _look()
	_check(stage != null and stage.name == "Moonwell", "the Moonwell loads")
	var rest := _lamps(stage)
	_check(rest == 1, "at rest only the mage brings a light (%d)" % rest)
	var most := 0
	var warm := false
	main.player.elements.queue.assign([0, 0, 0])
	main.player.elements.release(0)
	for i in 60:
		await process_frame
		most = maxi(most, _lamps(stage))
		warm = warm or (stage._rune.r > 0.7 and stage._rune.b < 0.5)
	_check(most > rest and most <= stage.LIGHTS, "triple fire lights the floor (%d lamps)" % most)
	_check(warm, "the dial takes the colour of fire")
	await _frames(600)
	_check(_lamps(stage) == rest, "the light ends with the spell")
	var wall := await _wall()

	# Enemies that came and went must not stop the arena from closing: it once froze the game on restart.
	var trials: Node = get_first_node_in_group(&"combat_trials")
	for wave in 4:
		for i in 6:
			trials.spawn_practice(0, Vector2(120 + 40 * i, 120))
		await _frames(8)
		trials.clear_practice()
		await _frames(8)
	_check(stage._tinted.size() <= 65, "enemies that are gone are forgotten (%d)" % stage._tinted.size())

	_check(_dummies_match(trials), "a dummy from the menu looks like the ones of the Moonwell")
	trials.clear_practice()

	var hero: Node = main.player
	main.restart_arena()
	await _settle(hero)
	_check(_look() != null and _look() != stage, "the arena restarts after a crowd")

	hero = main.player
	OS.set_environment("KIANA_ARENA", "courtyard")
	main.restart_arena()
	await _settle(hero)
	stage = _look()
	_check(stage != null and stage.name == "Courtyard", "the first courtyard still loads")
	_check(_dummies_match(get_first_node_in_group(&"combat_trials")), "and like the ones of the courtyard")
	_check(main.player.sprite.self_modulate == Color.WHITE, "no tint is left on the mage")
	_check(await _wall() == wall, "both arenas have the same wall")
	if _fails.is_empty():
		print("MOONWELL TEST PASS")
	else:
		print("MOONWELL TEST FAIL: " + "; ".join(_fails))
	quit(0 if _fails.is_empty() else 1)
