class_name ArenaMode
extends RefCounted
## The rules of the arena, the only place in the game.
##
##   * The game starts in the training ground unarmed, with access to every element.
##   * Main.change_area always lands here, whatever asks for another place.
##   * There is no exit, the gate stays shut, the board opens the Arena menu.
##   * Falling or restarting reloads the arena and brings the last encounter back.
##   * Saves live in SAVE_DIR.

const AREA := "res://scenes/levels/training_ground.tscn"
const DISPLAY_SIZE := Vector2i(960, 540)
const ART_SCALE := Vector2(2, 2)
const SPAWN := &"start"
const SAVE_DIR := "user://saves_arena"
const SLOT := 0
const FLAG := &"arena_run"
## Eight hearts, counted in halves.
const MAX_HEALTH := 16
## Equipment older arena saves may still hold. She fights unarmed or with conjured weapons now.
const OLD_LOADOUT: Array[StringName] = [&"bow", &"sword", &"shield", &"hook", &"bomb", &"arrows",
		&"fire_rod", &"lantern", &"potion", &"big_quiver", &"big_wallet"]
const AMMO: Array[StringName] = [&"arrows", &"bomb", &"potion"]
## UI scenes Main plugs in.
const UI_SCENES := ["res://scenes/ui/hud.tscn", "res://scenes/ui/touch_controls.tscn",
		"res://scenes/ui/pause_menu.tscn"]
const FADE := 0.1          ## seconds, each way
## Effects of an ordinary exchange of blows. Read from disk on first use, each held up the first
## hit of a session for up to a quarter of a second. The boss-sized explosions (27 to 48 MB) are
## left out: they still load when a boss or bomber first needs them.
const FIRST_HITS: Array[StringName] = [&"hit-spark", &"crit-hit", &"blunt-hit", &"poof", &"parry", &"shield-block",
		&"collect-burst", &"bomb-explosion", &"dust", &"run-dust"]
const FIRST_SWINGS: Array[StringName] = [&"kiana-slash", &"spin-hit-kiana", &"sword-wave"]
const STEEL := preload("res://assets/vfx/shaders/sword_steel.gdshader")   ## the finish on the first two
const FIRST_SHADERS := ["res://assets/vfx/shaders/flash.gdshader",
		"res://assets/vfx/shaders/directional.gdshader", "res://assets/vfx/shaders/directional_light.gdshader"]
const DEATH_PAUSE := 0.7   ## long enough to read the fall, short enough to try again

## Developer tools that survive a restart (CombatTrials.TOOLS), and the encounter to bring
## back: {"trial": index} or {"foes": [[practice index, spot, dummy], ...]}.
static var tools := {}
static var encounter := {}
static var started := false
static var _warm := false


## CanvasLayer children anchor against the entire viewport before layer scale.
## Give the root a logical size so nested full-rect menus and buttons still fit.
static func fit_ui(panel: Control) -> void:
	panel.set_anchors_preset(Control.PRESET_TOP_LEFT)
	panel.size = Vector2(DISPLAY_SIZE) / ART_SCALE
	panel.position = Vector2.ZERO


## Called once by Main before the first area loads.
static func begin_session() -> void:
	if started:
		return
	started = true
	var loaded: bool = SaveManager.load_game_quietly(SLOT)
	var hearts: int = GameState.max_health
	if not loaded:
		SaveManager.new_game(SLOT)
		if SaveManager.is_slot_protected(SLOT):
			SaveManager.current_slot = -1   # a newer build's save: play without saving over it
	unlock_all()
	if loaded:   # the Arena menu's "Maximum hearts"
		GameState.max_health = hearts
		GameState.health = hearts


## Called by Main while the screen is still black. The first time, it loads the common combat
## effects and draws each for a moment, so their textures and shaders are ready before the first
## hit. Beside Kiana, because the arena's lights need their own version of every shader.
static func warm_up(kiana: Node2D) -> void:
	if _warm:
		return
	_warm = true
	# Create the shared enemy shader before the encounter RNG is seeded.
	Enemy.arena_material()
	var stage := Node2D.new()
	kiana.add_sibling(stage)
	stage.global_position = kiana.global_position
	for effect in FIRST_HITS:
		stage.add_child(VFX.make(effect, false))
	for effect in FIRST_SWINGS:
		EffectHitbox.prepare(effect, "res://assets/vfx/kiana/")
		var swing := AnimatedSprite2D.new()
		swing.sprite_frames = SheetFrames.get_frames(effect)
		swing.play(&"default")
		if effect != &"sword-wave":
			swing.material = ShaderMaterial.new()
			swing.material.shader = STEEL
		stage.add_child(swing)
	for path: String in FIRST_SHADERS:
		var patch := Sprite2D.new()
		patch.texture = preload("res://assets/vfx/particles/puff.png")
		patch.material = ShaderMaterial.new()
		patch.material.shader = load(path)
		stage.add_child(patch)
	for i in 3:   # the camera arrives, then everything is drawn
		await kiana.get_tree().process_frame
	stage.queue_free()


## New Game in arena mode (SaveManager.new_game).
static func unlock_all() -> void:
	GameState.set_flag(FLAG)
	GameState.set_flag(&"arena_gate_open", false)
	GameState.spawn_area = AREA
	GameState.spawn_point = SPAWN
	# Retire old Arena loadouts on reload.
	for id in OLD_LOADOUT:
		GameState.owned_items.erase(id)
		GameState.item_counts.erase(String(id))
	GameState.equipped_item = &""
	GameState.max_health = MAX_HEALTH
	GameState.restore_mana()
	GameState.heal(GameState.max_health)


## Full hearts, mana, arrows, bombs and potions.
static func refill() -> void:
	refill_ammo()
	GameState.restore_mana()
	GameState.heal(GameState.max_health)


static func refill_ammo() -> void:
	for id in AMMO:
		if GameState.has_item(id):
			GameState.item_counts[String(id)] = GameState.max_count(id)
	GameState.items_changed.emit()


## Which arena is drawn: "moonwell" (by code) or "courtyard" (the first one). KIANA_ARENA wins for one run.
static func look() -> String:
	var wanted := OS.get_environment("KIANA_ARENA")
	if wanted == "":
		wanted = str(ProjectSettings.get_setting("kiana/arena", "moonwell"))
	return wanted if wanted in ["moonwell", "courtyard"] else "moonwell"


## How she fights: with her own hands and feet, or with conjured weapons. The Arena menu's choice is kept on this
## device. KIANA_STYLE=martial|weapons wins for one run, and kiana/arena_style is the start.
## (The older setting "arena_style" is ignored: since 2026-12-25 everybody starts with martial arts.)
static func martial() -> bool:
	var wanted := OS.get_environment("KIANA_STYLE")
	if wanted == "":
		wanted = str(SaveManager.settings.get("fighting_style", ProjectSettings.get_setting("kiana/arena_style", "martial")))
	return wanted == "martial"


## The player's own choice in the Arena menu. It also wins over KIANA_STYLE for the rest of the run.
static func choose_style(fists: bool) -> void:
	OS.unset_environment("KIANA_STYLE")
	SaveManager.set_setting("fighting_style", "martial" if fists else "weapons")


## The target dummy that belongs to that arena.
static func post() -> String:
	return "res://assets/rebirth/%s.png" % ("moonwell/post" if look() == "moonwell" else "arena_post")


## Called by Main on the arena before it enters the tree.
static func prepare_area(area: Node) -> void:
	area.add_child(load("res://scripts/systems/%s.gd" % look()).new())
	var trials := area.get_node_or_null(^"Trials") as CombatTrials
	if trials:
		trials.gate = NodePath()   # nothing opens it, so it stays shut


## Opens the pause menu on one page ("arena", "controls", ...), from the board or a button.
static func open_menu(tree: SceneTree, page: String, tab := -1) -> void:
	var menu := tree.get_first_node_in_group(&"pause_menu")
	if menu == null:
		return
	menu.open()
	if menu.is_open():
		if tab >= 0:
			menu.arena_menu.tab = tab
		menu._show_page(page)
