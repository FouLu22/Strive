extends SceneTree
## godot --headless --path game --script res://tools/save_test.gd
## A fresh OS temp directory holds all fixtures, independent of user:// and APPDATA.

var saves: Node
var state: Node
var failures: Array[String] = []
var saved_count := 0
var failed_count := 0
var restored_value := 0


func _initialize() -> void:
	_run.call_deferred()


func _check(condition: bool, label: String) -> void:
	if not condition:
		failures.append(label)
		print("FAIL ", label)


func _write(path: String, contents: String) -> void:
	var file := FileAccess.open(path, FileAccess.WRITE)
	_check(file != null and file.store_string(contents), "write fixture " + path)
	if file:
		file.close()


func _run() -> void:
	var temp := DirAccess.create_temp("kiana-save-test-")
	if temp == null:
		print("SAVE TEST FAIL: cannot create isolated directory")
		quit(1)
		return
	saves = root.get_node("SaveManager")
	state = root.get_node("GameState")
	saves._save_dir = temp.get_current_dir()
	if saves.slot_path(0).get_base_dir() != temp.get_current_dir():
		print("SAVE TEST FAIL: save path is not isolated")
		quit(1)
		return
	saves.saved.connect(func(_slot): saved_count += 1)
	saves.save_failed.connect(func(_slot, _why): failed_count += 1)
	saves.autosave_enabled = true
	_check(not saves.has_any_save(), "empty slots")
	_test_writes()
	_test_recovery()
	_test_legacy()
	_test_old_fields()
	_test_delete()
	if failures.is_empty():
		print("SAVE TEST PASS")
	else:
		print("SAVE TEST FAIL: ", failures)
	quit(0 if failures.is_empty() else 1)


func _test_writes() -> void:
	saves.new_game(0)
	_check(state.max_health == 16 and state.health == 16, "new run has full hearts")
	state.max_health = 12
	state.health = 5
	state.spawn_area = "res://scenes/levels/training_ground.tscn"
	state.spawn_point = &"well"
	state.play_time = 13
	state.set_flag(&"trial_1_won")
	saves.register_provider("test", func(): return {"value": 7},
			func(data): restored_value = int(data.value))
	saves.autosave()
	var path: String = saves.slot_path(0)
	_check(saved_count == 1 and saves.has_save(0), "initial autosave")
	var original := FileAccess.get_file_as_string(path)
	_check(saves.read_slot(0).get("version") == 1, "existing JSON format")
	state.play_time = 32
	# A directory in place of each file forces deterministic failures even as admin.
	for suffix in [".tmp", ".bak"]:
		var blocked: String = path + suffix
		_check(DirAccess.make_dir_absolute(blocked) == OK, "block write")
		var count := failed_count
		_check(not saves.save_game(), "reject blocked " + suffix)
		_check(failed_count == count + 1 and saved_count == 1, "failure signal only")
		_check(DirAccess.remove_absolute(blocked) == OK, "unblock write")
		_check(FileAccess.get_file_as_string(path) == original, "preserve previous checkpoint")
		_check(not FileAccess.file_exists(path + ".tmp"), "failed write cleaned up")
	_check(saves.save_game(), "retry")
	_check(FileAccess.get_file_as_string(path + ".bak") == original, "backup exact bytes")
	_check(saves.slot_summary(0).get("play_time") == 32, "primary preferred")
	var latest := FileAccess.get_file_as_string(path)
	state.spawn_area = "res://scenes/levels/missing.tscn"
	_check(not saves.save_game(), "invalid new checkpoint fails verification")
	_check(not FileAccess.file_exists(path + ".tmp"), "discard rejected temporary data")
	_check(FileAccess.get_file_as_string(path) == latest, "verification protects primary")
	_check(FileAccess.get_file_as_string(path + ".bak") == original, "verification protects backup")
	_check(saves.load_game(0) and state.play_time == 32, "reload after verification failure")
	_check(not saves.save_game(-1) and not saves.save_game(3), "reject invalid slots")
	_check(saves.current_slot == 0, "failed writes retain active slot")


func _test_recovery() -> void:
	var path: String = saves.slot_path(0)
	state.reset_run()
	_write(path, '{"state":')
	_check(saves.slot_summary(0).get("recovered", false), "show recovery in picker")
	_check(saves.latest_slot() == 0 and saves.load_game(0), "recover truncated JSON")
	_check(state.max_health == 12 and state.health == 5, "recover hearts")
	_check(state.spawn_area.ends_with("training_ground.tscn") and state.spawn_point == &"well", "checkpoint")
	_check(state.get_flag(&"trial_1_won"), "flags")
	_check(restored_value == 7 and state.play_time == 13, "provider and play time")
	state.play_time = 20
	saves.autosave()
	_check(saves.slot_summary(0).get("play_time") == 20, "immediate autosave after load")
	_check(DirAccess.remove_absolute(path) == OK, "simulate interrupted rename")
	_write(path + ".tmp", '{"state":{"health":2}}')
	_check(saves.load_game(0) and state.play_time == 13, "backup beats uncommitted temp")
	saves.new_game(1)
	_check(state.max_health == 16 and state.play_time == 0.0 and not state.get_flag(&"trial_1_won"), "reset between slots")
	state.play_time = 77
	saves.autosave()
	_check(saves.slot_summary(1).get("play_time") == 77, "new run can immediately autosave")
	_check(saves.slot_summary(0).get("play_time") == 13, "slots isolated")


func _test_legacy() -> void:
	var path: String = saves.slot_path(2)
	state.play_time = 50.0
	state.spawn_area = "res://scenes/levels/training_ground.tscn"
	_write(path, '{"state":{"health":3,"keys":2}}')
	_check(saves.load_game(2) and state.health == 3 and state.max_health == 6, "legacy checkpoint")
	_check(state.spawn_area == state.START_AREA, "legacy spawn defaults to start")
	_check(state.flags.is_empty() and state.play_time == 0.0, "legacy defaults")
	_write(path, '{"state":{"health":3,"spawn_area":"res://scenes/levels/training_ground.tscn","spawn_point":"from_dunegate"}}')
	_check(saves.load_game(2) and state.spawn_area == "res://scenes/levels/training_ground.tscn"
			and state.spawn_point == &"from_dunegate", "an old spawn point is kept")
	for malformed in ['{}', '[]', '{"state":null}', '{"state":{"health":[]}}',
			'{"state":{"health":-1}}', '{"state":{"health":5,"max_health":0}}',
			'{"state":{"spawn_area":"res://scenes/levels/missing.tscn"}}',
			'{"state":{"spawn_area":"res://scenes/ui/hud.tscn"}}',
			'{"state":{"health":1,"flags":[]}}', '{"state":{"health":1,"play_time":-4}}', '{"state":{"health":1},"nodes":42}']:
		_write(path, malformed)
		_check(saves.has_slot_data(2) and not saves.has_save(2), "occupied and unreadable")
		_check(not saves.load_game(2) and state.health == 3, "invalid state cannot mutate run")
	var future := '{"version":99,"state":{"health":5}}'
	_write(path, future)
	_check(saves.is_slot_protected(2) and not saves.load_game(2) and not saves.save_game(2), "protect newer format")
	_check(FileAccess.get_file_as_string(path) == future, "future save unchanged")
	_write(path + ".bak", future)
	_write(path, '{"state":{"health":4},"saved_at":"2999-01-01 00:00:00"}')
	_check(saves.is_slot_protected(2) and not saves.save_game(2), "protect newer backup")
	_check(saves.latest_slot() != 2, "Continue skips a protected slot")
	_check(FileAccess.get_file_as_string(path + ".bak") == future, "future backup unchanged")


## A full save from before 25 December 2026 (keys, Glimmers, items, quests, mana): it loads with her
## hearts, wins and play time, and the next save simply leaves the rest out.
func _test_old_fields() -> void:
	var path: String = saves.slot_path(1)
	var old := {"version": 1, "saved_at": "2026-12-24 20:15:00", "providers": {}, "nodes": {}, "state": {
		"mana": 47.25, "equipped_spell": 3, "max_health": 14, "health": 9, "keys": 2,
		"flags": {"trial_2_won": true, "heart_piece_old_well": true, "secret_frost_isle": true},
		"spawn_area": state.START_AREA, "spawn_point": "start", "glimmers": 32, "max_glimmers": 99,
		"owned_items": ["bow", "potion"], "item_counts": {"arrows": 6}, "equipped_item": "bow",
		"quests": {"lost_satchel": {"stage": 1, "completed": false}}, "play_time": 1234.5, "heart_pieces": 5,
		"clock_hour": 21.5, "visited_rooms": {state.START_AREA: ["0,0"]}}}
	_write(path, JSON.stringify(old, "\t"))
	state.reset_run()
	_check(saves.has_save(1) and saves.load_game(1), "an old save loads")
	_check(state.max_health == 14 and state.health == 9 and state.play_time == 1234.5, "old hearts and play time")
	_check(state.get_flag(&"trial_2_won") and state.flags.size() == 3, "old wins and flags")
	_check(saves.save_game(1), "an old save can be written again")
	var now: Dictionary = saves.read_slot(1).state
	_check(now.keys().size() == 6 and now.max_health == 14 and now.flags == old.state.flags and now.play_time == 1234.5,
			"the new save keeps what the arena uses")
	# Even a damaged leftover must not cost her the save.
	old.state.quests = {"bad": false}
	old.state.glimmers = "lots"
	_write(path, JSON.stringify(old))
	_check(saves.load_game(1) and state.max_health == 14, "a damaged leftover field is ignored")


func _test_delete() -> void:
	for slot in saves.SLOT_COUNT:
		saves.delete_save(slot)
		for suffix in ["", ".bak", ".tmp"]:
			_check(not FileAccess.file_exists(saves.slot_path(slot) + suffix), "delete all copies")
	saves.autosave()
	_check(not saves.has_any_save() and saves.current_slot == -1, "deleted slots stay empty")
