extends SceneTree
## Her own hands and feet in the arena (martial_arts.gd), on a real keyboard and a real gamepad: the switch in the
## Arena menu, jab, cross and spinning heel kick in eight directions, reach, damage, dodging in and out, fire on her
## fists, spells beside them, and the conjured weapons again afterwards.
##   xvfb-run godot --path game --fixed-fps 60 --script res://tools/martial_arts_test.gd -- /tmp/martial
## Prints "MARTIAL ARTS TEST PASS" / "MARTIAL ARTS TEST FAIL: ...".
const DIRS := ["east", "south_east", "south", "south_west", "west", "north_west", "north", "north_east"]
const HOME := Vector2(240, 160)
const PICTURES := {"idle": 24, "ready": 16, "walk": 24, "run": 16, "sprint": 16, "start": 4, "run_start": 4, "turn": 5,
	"run_turn": 5, "stop": 5, "run_stop": 5, "dash": 20, "dash_end": 8, "jab": 28, "cross": 32, "spin_kick": 48, "hurt": 8,
	"death": 16, "respawn": 10, "self_shock": 8, "cast_forward": 12, "cast_area": 14, "cast_raise": 6, "cast_queue": 8,
	"cast_charge": 16, "cast_hold": 2}
var out_dir := ""
var pad := false
var hero: Node2D               ## kiana.gd (named classes that use the autoloads cannot be named in a test)
var arena: Node
var main: Node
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


func _shot(label: String) -> void:
	if out_dir == "" or DisplayServer.get_name() == "headless":
		return
	await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(out_dir.path_join(label + ".png"))


## Presses or releases what the keyboard or the gamepad has bound to an action.
func _send(action: StringName, down: bool) -> void:
	for bound in InputMap.action_get_events(action):
		var e: InputEvent = bound.duplicate()
		if not pad and e is InputEventKey:
			e.pressed = down
			if e.keycode == KEY_NONE:
				e.keycode = e.physical_keycode
		elif pad and e is InputEventJoypadButton and not String(action).begins_with("move_"):
			e.pressed = down
		elif pad and e is InputEventJoypadMotion:
			e.axis_value = signf(e.axis_value) if down else 0.0
		else:
			continue
		if e is not InputEventKey:
			e.device = 0
		Input.parse_input_event(e)
		return


func _tap(action: StringName) -> void:
	_send(action, true)
	await _frames(2)
	_send(action, false)


func _reset(facing := Vector2.RIGHT) -> void:
	await _frames(45)
	for foe in get_nodes_in_group(&"enemies"):
		foe.queue_free()
	call_group(&"mayhem_field", &"queue_free")
	await _frames(3)
	hero.global_position = HOME
	hero.facing = facing
	hero.velocity = Vector2.ZERO


func _foe(at: Vector2) -> Node2D:
	var foe: Node2D = arena.spawn_practice(0, arena.to_local(HOME + at), true)
	foe.remove_from_group(&"practice_dummy")
	foe.hp = 100
	return foe


func _until(test: Callable, limit := 90) -> int:
	for i in limit:
		if test.call():
			return i
		await physics_frame
	return -1


func _clip() -> String:
	return hero.arsenal._clip


func _run() -> void:
	change_scene_to_file("res://scenes/core/boot.tscn")
	await _until(func() -> bool:
		main = get_first_node_in_group(&"main")
		return main != null and main.player != null and not main._busy, 300)
	hero = main.player if main else null
	if hero == null:
		print("MARTIAL ARTS TEST FAIL: no arena")
		quit(1)
		return
	arena = get_first_node_in_group(&"combat_trials")
	await _switch()
	_art()
	for device in [false, true]:
		pad = device
		print("gamepad" if pad else "keyboard")
		await _combo()
		await _dodges()
		await _fire()
	pad = false
	await _caught()
	await _frames(60)
	await _tidy()
	await _directions()
	await _reach()
	await _lab()
	await _switching()
	await _back_to_weapons()
	if _fails.is_empty():
		print("MARTIAL ARTS TEST PASS")
		quit(0)
	else:
		print("MARTIAL ARTS TEST FAIL: ", ", ".join(_fails))
		quit(1)


func _menu() -> Node:
	return get_first_node_in_group(&"pause_menu")


func _style(name: String) -> void:
	load("res://scripts/systems/arena_mode.gd").open_menu(self, "arena", 0)
	await process_frame
	var menu: Control = _menu().arena_menu
	var row: Control = menu.row("Fighting style")
	if not row.value_text().contains(name):
		row.step(1)
	await process_frame
	await process_frame
	_check(menu.row("Fighting style").value_text().contains(name), "the Arena menu says " + name)
	await _shot("menu_" + name.to_snake_case())
	_menu().close()
	await _frames(20)


func _switch() -> void:
	_check(hero.is_martial(), "martial arts are what the game starts with, whatever was picked before that")
	await _style("Conjured weapons")
	_check(not hero.is_martial(), "the menu switches to the weapons")
	await _style("Martial arts")
	_check(hero.is_martial(), "the menu switches to martial arts")
	_check(root.get_node("SaveManager").settings.get("fighting_style") == "martial" and load("res://scripts/systems/arena_mode.gd").martial(), "and the choice is kept")
	load("res://scripts/systems/arena_mode.gd").open_menu(self, "controls")
	await _frames(4)
	_check(_menu()._pages["controls"].size.y <= 266, "the controls page fits (%s)" % _menu()._pages["controls"].size)
	_check(_menu()._controls.get_child(0).get_children().any(func(l: Label) -> bool: return l.text == "Punch / Kick"), "and names her punch and kick")
	await _shot("controls")
	_menu().close()
	await _frames(20)


func _art() -> void:
	var frames: SpriteFrames = hero.sprite.sprite_frames
	for clip: String in PICTURES:
		for dir in DIRS:
			var name := StringName(clip + "_" + dir)
			if not frames.has_animation(name) or frames.get_frame_count(name) != PICTURES[clip]:
				_check(false, "%s has %d pictures" % [name, PICTURES[clip]])
			elif frames.get_frame_texture(name, 0).get_size().x != frames.get_frame_texture(name, 0).get_size().y:
				_check(false, "%s has square cells" % name)
	for clip: String in PICTURES:
		_check(hero.arsenal.joints[clip].left.size() == 8 and hero.arsenal.joints[clip].left[0].size() == PICTURES[clip], clip + " knows where her hands are")


func _combo() -> void:
	await _reset()
	var foe := _foe(Vector2(40, 0))
	await _frames(5)
	_tap(&"attack")
	var first := await _until(func() -> bool: return foe.hp < 100)
	_check(_clip() == "jab" and foe.hp == 99, "a punch is a jab for 1 (%s, %d)" % [_clip(), foe.hp])
	_check(first >= 0 and first <= 14, "and lands fast (%d ticks)" % first)
	_tap(&"attack")
	await _until(func() -> bool: return foe.hp < 99)
	_check(_clip() == "cross" and foe.hp == 97, "the next punch is a cross for 2 (%s, %d)" % [_clip(), foe.hp])
	_tap(&"kick")
	await _until(func() -> bool: return foe.hp < 97)
	_check(_clip() == "spin_kick" and foe.hp == 92, "a kick ends the punches for 5 (%s, %d)" % [_clip(), foe.hp])
	await _shot("kick_" + ("pad" if pad else "keys"))
	await _reset()
	foe = _foe(Vector2(40, 0))
	await _frames(5)
	_tap(&"kick")
	await _until(func() -> bool: return foe.hp < 100)
	_check(foe.hp == 97, "a kick alone deals 3 (%d)" % foe.hp)
	await _until(func() -> bool: return hero.state == hero.State.MOVE)
	await _frames(4)
	_check(String(hero.sprite.animation).begins_with("ready"), "near an enemy she keeps her guard up")


## Things a playtest found: enemies left hanging in the air, two bodies, a lunge that twitches back, blows after a menu.
func _tidy() -> void:
	for kind in [0, 1, 2, 3]:
		await _reset()
		var foe: Node2D = arena.spawn_practice(kind, arena.to_local(HOME + Vector2(40, 0)), false)
		foe.hp = 100
		await _frames(2)
		var stands: float = foe.sprite.position.y
		var name: String = foe.scene_file_path.get_file().get_basename()
		var body: GDScript = load("res://scripts/enemies/reel.gd")
		body.catch_on(foe, Vector2.RIGHT, 0.8, 11.0)
		await _frames(8)
		_check(foe.sprite.position.y < stands - 4.0, "%s: a kick lifts it" % name)
		body.catch_on(foe, Vector2.RIGHT, 0.8, 11.0 if kind % 2 else 0.0)
		await _frames(30)
		_check(is_equal_approx(foe.sprite.position.y, stands), "%s: hit again in the air, it still lands (%.1f)" % [name, foe.sprite.position.y - stands])
	await _reset()
	var folk := -1
	for i in arena.PRACTICE.size():
		if arena.PRACTICE[i][0] == "Cat Girl":
			folk = i
	var cat: Node2D = arena.spawn_practice(folk, arena.to_local(HOME + Vector2(40, 0)), false)
	await _frames(2)
	cat.global_position = HOME + Vector2(40, 0)
	cat.hp = 1
	var floor_node := cat.get_parent()
	await _tap(&"attack")
	await _frames(14)
	var bodies := floor_node.get_children().filter(func(n: Node) -> bool: return n is Sprite2D or n is AnimatedSprite2D)
	_check(bodies.size() == 1, "monster folk leave one body (%d)" % bodies.size())
	for blow: StringName in [&"attack", &"attack", &"kick"]:
		await _reset()
		_foe(Vector2(52, 0))
		await _frames(5)
		_tap(blow)
		var least := 0.0
		for i in 26:
			var x := hero.global_position.x
			await physics_frame
			least = minf(least, hero.global_position.x - x)
		_check(least > -0.05, "the lunge never twitches back (%.2f)" % least)
	await _reset()
	await _frames(60)
	await _tap(&"attack")
	await _frames(3)
	await _tap(&"attack")
	paused = true
	await _frames(5)
	paused = false
	await _until(func() -> bool: return hero.state == hero.State.MOVE)
	await _frames(20)
	_check(hero.arsenal.stage == 0 and hero.state == hero.State.MOVE, "a menu forgets the next blow")
	await _frames(60)
	await _tap(&"attack")
	await _tap(&"kick")
	paused = true
	await _frames(5)
	paused = false
	await _until(func() -> bool: return hero.state == hero.State.MOVE)
	await _frames(20)
	_check(hero.arsenal.stage == 0 and hero.state == hero.State.MOVE, "however early it was pressed")


## A whole combo pressed at once lands on one enemy that tries to live: it is caught from the first hit to the last.
func _caught() -> void:
	for kind in [0, 2, 3]:
		await _frames(60)   # the last combo is over
		await _reset()
		var foe: Node2D = arena.spawn_practice(kind, arena.to_local(HOME + Vector2(60, 0)), false)
		await _frames(2)
		foe.global_position = HOME + Vector2(60, 0)
		foe.hp = 100
		var name: String = foe.scene_file_path.get_file().get_basename()
		await _tap(&"attack")
		await _until(func() -> bool: return foe.hp == 99)
		_check(foe.hp == 99, "%s: a jab reaches it 60 away" % name)
		_check("hit_" in foe.sprite.animation or (foe.poise > 0 and foe.attacking()), "%s: it is drawn struck (%s)" % [name, foe.sprite.animation])
		await _tap(&"attack")
		await _tap(&"kick")
		var free := 0
		for i in 80:
			if foe.hp <= 92:
				break
			if foe._stun <= 0.0 and (foe.poise == 0 or foe.hp <= 97):   # an attacking boar shrugs off the jab alone
				free += 1
			await physics_frame
		_check(foe.hp == 92 and free == 0, "%s: caught until the kick lands (hp %d, free %d)" % [name, foe.hp, free])
		var from: float = foe.global_position.x
		await _frames(30)
		_check(foe.global_position.x - from > 25.0, "%s: the kick throws it back (%d)" % [name, foe.global_position.x - from])
		await _until(func() -> bool: return foe._stun <= 0.0, 60)
		await _frames(4)
		_check(not "hit_" in foe.sprite.animation and absf(foe.sprite.position.y) < 30.0, "%s: and it gets up again" % name)
		foe.hp = 1
		hero.global_position = foe.global_position - Vector2(40, 0)
		hero.facing = Vector2.RIGHT
		await _tap(&"attack")
		for i in 40:
			if not is_instance_valid(foe):
				break
			await physics_frame
		_check(not is_instance_valid(foe), "%s: the last blow ends it" % name)


func _dodges() -> void:
	await _reset()
	_tap(&"kick")
	await _frames(6)
	_tap(&"dash")
	await _until(func() -> bool: return hero.state == hero.State.DASH, 8)
	_check(hero.state == hero.State.DASH, "she can dodge out of a kick")
	_tap(&"attack")
	await _until(func() -> bool: return hero.state == hero.State.ATTACK, 30)
	_check(_clip() == "cross", "a punch during the dodge comes out of it as a cross")
	await _reset()
	_tap(&"dash")
	await _frames(4)
	_tap(&"kick")
	await _until(func() -> bool: return hero.state == hero.State.ATTACK, 30)
	_check(_clip() == "spin_kick", "a kick during the dodge comes out of it as a kick")
	await _reset()
	await _tap(&"attack")
	await _frames(3)
	await _tap(&"attack")
	hero.hurtbox.set_invulnerable(0.0)
	hero._on_hurt(_blow())
	_check(hero.state == hero.State.HURT, "a hit interrupts her punch")
	await _frames(60)
	await _plain_dodge("a punch from before a hit is forgotten")
	await _tap(&"attack")
	await _frames(3)
	await _tap(&"attack")
	await _plain_dodge("so is one from before a dodge")
	await _tap(&"dash")
	await _tap(&"attack")
	_send(&"element_hold", true)
	await _frames(40)
	_send(&"element_hold", false)
	await _frames(20)
	await _plain_dodge("and one that the element pad cut short")


func _blow() -> Hitbox:
	var box := Hitbox.new()
	box.damage = 1
	box.knockback = 40.0
	box.position = hero.global_position + Vector2(10, 0)
	box.free.call_deferred()
	return box


## A dodge without any other press ends without a blow.
func _plain_dodge(what: String) -> void:
	var before: int = hero.arsenal.strikes
	_tap(&"dash")
	await _until(func() -> bool: return hero.state == hero.State.DASH, 8)
	var dodged: bool = hero.state == hero.State.DASH
	var struck := await _until(func() -> bool: return hero.state == hero.State.ATTACK, 50)
	_check(dodged and struck < 0 and hero.arsenal.strikes == before, what)
	await _frames(20)


## Holds the element button, adds elements and lets go.
func _cast(elements: Array, how := &"") -> void:
	_send(&"element_hold", true)
	await _frames(3)
	for e: StringName in elements:
		await _tap(e)
		await _frames(2)
	if how != &"":
		await _tap(how)
		await _frames(2)
	_send(&"element_hold", false)
	await _frames(4)


func _fire() -> void:
	await _reset()
	var before: int = hero.arsenal.strikes
	await _cast([&"element_fire"], &"element_imbue")
	_check(hero.arsenal.weapon == "F", "Imbue sets her fists alight")
	await _frames(20)
	_check(hero.arsenal.strikes == before and hero.state == hero.State.MOVE, "and the buttons of the element pad throw no blow")
	_check(not hero.arsenal.flame._flames.is_empty(), "the flames are drawn")
	var foe := _foe(Vector2(40, 0))
	await _frames(5)
	_tap(&"attack")
	await _until(func() -> bool: return foe.hp < 100)
	_check(load("res://scripts/enemies/element_status.gd").of(foe).burning > 0.0, "a burning fist sets an enemy alight")
	await _shot("fire_" + ("pad" if pad else "keys"))
	await _reset()
	await _cast([&"element_ice"], &"element_imbue")
	_check(hero.arsenal.weapon == "F", "the other elements wait for their turn")
	await _cast([&"element_clear"])
	await _reset()
	foe = _foe(Vector2(60, 0))
	await _cast([&"element_fire"])
	await _until(func() -> bool: return foe.hp < 100, 120)
	_check(foe.hp < 100, "spells still work beside her fists")
	hero.elements.cancel()
	await _reset()
	await _cast([], &"element_imbue")
	_check(hero.arsenal.weapon == "", "an empty Imbue puts the fire out")


func _directions() -> void:
	for i in 8:
		var way := Vector2.from_angle(i * PI / 4.0)
		for blow in [&"attack", &"kick"]:
			await _reset(way)
			var foe := _foe(way * 44.0)
			var other := _foe(-way * 52.0)
			await _frames(5)
			_tap(blow)
			await _until(func() -> bool: return foe.hp < 100)
			_check(foe.hp < 100 and other.hp == 100, "%s %s hits in front only" % [DIRS[i], blow])
			_check(String(hero.sprite.animation).ends_with(DIRS[i]), "and is drawn that way (%s)" % hero.sprite.animation)


func _reach() -> void:
	await _reset()
	var foe := _foe(Vector2(90, 0))
	await _frames(5)
	_tap(&"attack")
	await _frames(40)
	_check(foe.hp == 100, "a jab does not cross the arena")
	await _reset()
	foe = _foe(Vector2(-34, 0))
	await _frames(5)
	_tap(&"attack")
	await _until(func() -> bool: return foe.hp < 100)
	_check(foe.hp < 100 and hero.facing.x < 0.0, "with no direction held she turns to an enemy beside her")
	await _reset()
	var crowd: Array[Node2D] = [_foe(Vector2(36, -16)), _foe(Vector2(38, 14))]
	await _frames(5)
	_tap(&"kick")
	await _frames(45)
	_check(crowd.all(func(f: Node2D) -> bool: return f.hp < 100), "the spinning kick hits everyone in front")
	await _reset()
	foe = _foe(Vector2(29, 0))
	await _frames(5)
	for i in 3:
		await _tap(&"attack")
		await _frames(14)
	_check(foe.global_position.distance_to(hero.global_position) > 18.0, "she never stands inside an enemy")
	await _reset()
	_send(&"element_hold", true)
	await _frames(3)
	await _tap(&"element_fire")
	_send(&"element_hold", false)
	hero.hurtbox.set_invulnerable(0.0)
	await _frames(40)


## The Combat Lab runs her blows, and says so when her fists cannot carry the element.
func _lab() -> void:
	await _reset()
	var lab: Node = arena.lab
	_check(lab.arsenal_modes()[6] == "Heel kick", "the lab lists her blows")
	var elements: Array = lab.keys
	for run in [["F", 4, "jab"], ["F", 5, "cross"], ["F", 6, "spin_kick"], ["I", 4, ""]]:
		lab.spell = elements.find(run[0])
		lab.mode = run[1]
		lab._remaining = 1
		lab._wait = 0.0
		var began := await _until(func() -> bool:
			lab._arsenal_step(hero)
			lab._wait = maxf(0.0, lab._wait - 1.0 / 60.0)
			return hero.state == hero.State.ATTACK, 60)
		if run[2] == "":
			_check(began < 0 and lab._remaining == 0 and lab._last == "Pick Fire", "the lab stops at an element they refuse")
		else:
			_check(_clip() == run[2], "the lab runs a " + run[2])
		await _frames(60)
	lab.mode = 0
	lab._remaining = 0
	hero.arsenal.conjure("")


## Both ways in the middle of a step, a blow and a dodge.
func _switching() -> void:
	for action: StringName in [&"move_right", &"attack", &"dash"]:
		for to_fists in [false, true]:
			await _reset()
			if not hero.is_martial():
				hero.arsenal.conjure("F")
				await _frames(30)
			_send(action, true)
			await _frames(6)
			_send(action, false)
			hero.take_style(to_fists)
			await _frames(2)
			_check(hero.is_martial() == to_fists and hero.state == hero.State.MOVE, "switches during %s" % action)


func _back_to_weapons() -> void:
	await _reset()
	await _tap(&"kick")
	await _style("Conjured weapons")
	_check(not hero.is_martial() and hero.state == hero.State.MOVE, "switching in the middle of a kick is safe")
	hero.arsenal.conjure("F")
	await _frames(30)
	var foe := _foe(Vector2(40, 0))
	await _frames(5)
	_tap(&"attack")
	await _until(func() -> bool: return foe.hp < 100)
	_check(foe.hp < 100 and String(hero.sprite.animation).begins_with("arsenal_fire"), "the greatsword is back")
	await _reset()
	_tap(&"kick")
	await _frames(10)
	_check(hero.state == hero.State.MOVE, "the kick button does nothing with weapons")
