extends Node
## Global run state (autoload "GameState").
##
## Health is counted in HALF hearts: max_health = 6 means 3 hearts on the HUD.
## Anything that changes the run (hearts, flags) goes through here so the
## HUD and the save system only have to listen to these signals.

signal health_changed(health: int, max_health: int)
signal flag_changed(flag: StringName, value: Variant)
signal player_died

const ROOM_SIZE := Vector2i(480, 272)   ## one screen = 30 x 17 tiles of 16 px
const TILE := 16
var max_health: int = 6
var health: int = 6
var flags: Dictionary = {}             ## kept with the save: trials won, the gate, ...

## Where to put the player when an area loads (set by Main and the save system).
const START_AREA := "res://scenes/levels/training_ground.tscn"
var spawn_area: String = START_AREA
var spawn_point: StringName = &"start"

## Seconds played.
var play_time: float = 0.0
## Gameplay actions on menu buttons (A, B, Enter). Held when a menu closes, they stay
## ignored until released, so closing a menu never swings, dodges or sprints.
const MENU_GUARDED: Array[StringName] = [&"attack", &"dash", &"run", &"interact"]
var _menu_held: Dictionary = {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_setup_input()


func _process(delta: float) -> void:
	for a: StringName in _menu_held.keys():
		if not Input.is_action_pressed(a) and not Input.is_action_just_pressed(a):
			_menu_held.erase(a)
	if not get_tree().paused:
		play_time += delta


## Kiana reports each spell and blow here (kiana.gd). Nothing depends on it since mana was removed.
func mark_combat() -> void:
	pass


func reset_run() -> void:
	flags.clear()
	max_health = 6
	health = max_health
	spawn_area = START_AREA
	spawn_point = &"start"
	play_time = 0.0
	health_changed.emit(health, max_health)


func damage(amount: int) -> void:
	var arena := get_tree().get_first_node_in_group(&"element_arena")
	if arena and arena.infinite_player:
		return
	if health <= 0:
		return
	if arena and arena.damage_taken != 1.0:
		amount = maxi(1, roundi(amount * arena.damage_taken))
	health = maxi(health - amount, 0)
	health_changed.emit(health, max_health)
	if health == 0:
		player_died.emit()


func heal(amount: int) -> void:
	health = mini(health + amount, max_health)
	health_changed.emit(health, max_health)


func set_flag(flag: StringName, value: Variant = true) -> void:
	flags[flag] = value
	flag_changed.emit(flag, value)


func get_flag(flag: StringName, default: Variant = false) -> Variant:
	return flags.get(flag, default)


## Serialisable snapshot for the save system.
func to_dict() -> Dictionary:
	return {
		"max_health": max_health, "health": health, "flags": flags,
		"spawn_area": spawn_area, "spawn_point": String(spawn_point), "play_time": play_time,
	}


## Saves from before 25 December 2026 also hold keys, Glimmers, items, quests and mana: those are ignored.
func from_dict(d: Dictionary) -> void:
	flags = d.get("flags", {})
	max_health = int(d.get("max_health", 6))
	health = int(d.get("health", max_health))
	spawn_area = d.get("spawn_area", spawn_area)
	spawn_point = StringName(d.get("spawn_point", "start"))
	play_time = float(d.get("play_time", 0.0))
	health_changed.emit(health, max_health)


# --- Input --------------------------------------------------------------------
# Actions are registered in code so they exist on every platform without editing
# project.godot by hand. Touch controls fire the same actions (Input.action_press).

func _setup_input() -> void:
	_bind(&"move_up", [KEY_W, KEY_UP], [JOY_BUTTON_DPAD_UP], [[JOY_AXIS_LEFT_Y, -1.0]])
	_bind(&"move_down", [KEY_S, KEY_DOWN], [JOY_BUTTON_DPAD_DOWN], [[JOY_AXIS_LEFT_Y, 1.0]])
	_bind(&"move_left", [KEY_A, KEY_LEFT], [JOY_BUTTON_DPAD_LEFT], [[JOY_AXIS_LEFT_X, -1.0]])
	_bind(&"move_right", [KEY_D, KEY_RIGHT], [JOY_BUTTON_DPAD_RIGHT], [[JOY_AXIS_LEFT_X, 1.0]])
	_bind(&"attack", [KEY_J, KEY_SPACE, KEY_Z], [JOY_BUTTON_A], [])
	_bind(&"dash", [KEY_K, KEY_X], [JOY_BUTTON_B], [])
	_bind(&"run", [KEY_SHIFT], [JOY_BUTTON_B], [])
	_bind(&"interact", [KEY_E, KEY_ENTER, KEY_C], [JOY_BUTTON_Y], [])
	_bind(&"pause", [KEY_ESCAPE, KEY_P], [JOY_BUTTON_START], [])
	_bind(&"debug_hitboxes", [KEY_F3], [], [])
	_bind(&"kick", [KEY_L, KEY_Q], [JOY_BUTTON_X], [])
	_bind(&"spell_left", [], [], [[JOY_AXIS_RIGHT_X, -1.0]])
	_bind(&"spell_right", [], [], [[JOY_AXIS_RIGHT_X, 1.0]])
	_bind(&"spell_up", [], [], [[JOY_AXIS_RIGHT_Y, -1.0]])
	_bind(&"spell_down", [], [], [[JOY_AXIS_RIGHT_Y, 1.0]])
	# Element magic (scripts/player/element_magic.gd): hold Space / F / RT and
	# tap elements. These keys and buttons only mean elements while the hold is down.
	_bind(&"element_hold", [KEY_SPACE, KEY_F], [], [[JOY_AXIS_TRIGGER_RIGHT, 1.0]])
	_bind(&"element_earth", [KEY_K], [JOY_BUTTON_A], [])
	_bind(&"element_fire", [KEY_L], [JOY_BUTTON_B], [])
	_bind(&"element_water", [KEY_J], [JOY_BUTTON_X], [])
	_bind(&"element_lightning", [KEY_I], [JOY_BUTTON_Y], [])
	_bind(&"element_ice", [KEY_O], [JOY_BUTTON_RIGHT_SHOULDER], [])
	_bind(&"element_area", [KEY_U], [JOY_BUTTON_LEFT_SHOULDER], [])
	_bind(&"element_imbue", [KEY_H], [], [[JOY_AXIS_TRIGGER_LEFT, 1.0]])
	_bind(&"element_clear", [KEY_N], [JOY_BUTTON_RIGHT_STICK], [])
	# The Arena menu: M or Select/Back/View.
	_bind(&"world_map", [KEY_M], [JOY_BUTTON_BACK], [])
	# Menus: A confirms and B goes back (Godot's defaults only map keys).
	_add_joy_button(&"ui_accept", JOY_BUTTON_A)
	_add_joy_button(&"ui_cancel", JOY_BUTTON_B)


func _add_joy_button(action: StringName, button: JoyButton) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action)
	for e in InputMap.action_get_events(action):
		if e is InputEventJoypadButton and e.button_index == button:
			return
	var ev := InputEventJoypadButton.new()
	ev.button_index = button
	InputMap.action_add_event(action, ev)


## Call when a menu closes (and the game resumes): menu buttons still held are ignored
## by gameplay until released. Use action_pressed / action_just_pressed in gameplay code.
func guard_menu_input() -> void:
	for a in MENU_GUARDED:
		if InputMap.has_action(a) and (Input.is_action_pressed(a) or Input.is_action_just_pressed(a)):
			_menu_held[a] = true


## Ignores these actions in gameplay until each is released (element buttons that are
## still down when the element hold ends).
func guard_actions(actions: Array[StringName]) -> void:
	for a in actions:
		if InputMap.has_action(a) and Input.is_action_pressed(a):
			_menu_held[a] = true


func is_menu_held(action: StringName) -> bool:
	return _menu_held.has(action)


func action_pressed(action: StringName) -> bool:
	return Input.is_action_pressed(action) and not _menu_held.has(action)


func action_just_pressed(action: StringName) -> bool:
	return Input.is_action_just_pressed(action) and not _menu_held.has(action)


func _bind(action: StringName, keys_: Array, buttons: Array, axes: Array) -> void:
	if not InputMap.has_action(action):
		InputMap.add_action(action, 0.3)
	for k in keys_:
		var e := InputEventKey.new()
		e.physical_keycode = k
		InputMap.action_add_event(action, e)
	for b in buttons:
		var e := InputEventJoypadButton.new()
		e.button_index = b
		InputMap.action_add_event(action, e)
	for a in axes:
		var e := InputEventJoypadMotion.new()
		e.axis = a[0]
		e.axis_value = a[1]
		InputMap.action_add_event(action, e)
