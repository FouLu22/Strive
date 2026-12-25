extends Control
## HUD: hearts (top-left), Glimmers and small keys (under the hearts), the element queue
## (element_hud.gd) and a small "Saved" toast. Everything comes from GameState / SaveManager signals.
## Health is in half hearts (STUDIO.md), so hp_per_heart = 2. 4 would draw quarter hearts.

const HEART_FULL := preload("res://assets/ui/heart_full.png")
const HEART_HALF := preload("res://assets/ui/heart_half.png")
const HEART_EMPTY := preload("res://assets/ui/heart_empty.png")
const HEART_Q1 := preload("res://assets/ui/heart_q1.png")
const HEART_Q3 := preload("res://assets/ui/heart_q3.png")
const GLIMMER := preload("res://assets/ui/glimmer.png")
const KEY := preload("res://assets/ui/key.png")
const BIG_KEY := preload("res://assets/ui/boss_key.png")
## Big Key item -> the flag that retires it (its dungeon's boss beaten).
const BIG_KEYS := {&"sunscar_big_key": &"sunscar_boss_defeated"}

const HEARTS_PER_ROW := 10
const BADGES := preload("res://scenes/ui/arena_badges.gd")
const MARGIN := Vector2(4, 4)

@export var hp_per_heart: int = 2

var _hearts_box: GridContainer
var _glimmer_label: Label
var _key_row: HBoxContainer
var _key_label: Label
var _big_key_icon: TextureRect
var _stats: PanelContainer
var _toast_box: PanelContainer
var _shown_glimmers: float = 0.0
var _target_glimmers: int = 0
var _hp: int = 6
var _max_hp: int = 6
var _toast: Label
var _toast_tween: Tween
## Element queue and cooldowns.
var _element_hud: Control


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS   # track modal screens even while paused
	add_to_group(&"hud")
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	set_anchors_preset(Control.PRESET_FULL_RECT)
	_build()
	GameState.health_changed.connect(set_health)
	GameState.glimmers_changed.connect(_on_glimmers_changed)
	GameState.keys_changed.connect(_on_keys_changed)
	GameState.items_changed.connect(_refresh_keys)
	GameState.flag_changed.connect(func(_f, _v): _refresh_keys())
	SaveManager.saved.connect(func(_slot): toast("Saved"))
	SaveManager.save_failed.connect(func(_slot, _reason): toast("Could not save. Try again from Pause."))
	_refresh_all()
	_hp = GameState.health
	set_health(GameState.health, GameState.max_health)


func _process(delta: float) -> void:
	# Dialogue, maps and menus own the screen while the world is paused.
	visible = not get_tree().paused
	if not visible:
		return
	_element_hud.visible = ElementMagic.world_active(get_tree())
	if _toast_box.modulate.a > 0.0:
		_place_toast()   # a boss may arrive or fall while it shows
	# Count the money up/down like a till.
	if int(_shown_glimmers) != _target_glimmers:
		var step := maxf(30.0 * delta, absf(_target_glimmers - _shown_glimmers) * 6.0 * delta)
		_shown_glimmers = move_toward(_shown_glimmers, _target_glimmers, step)
		_glimmer_label.text = str(int(round(_shown_glimmers)))


## current / max are in health points; hp_per_heart of them make one heart.
func set_health(current: int, maximum: int) -> void:
	var grew := maximum > _max_hp
	var hurt := current < _hp
	_hp = clampi(current, 0, maximum)
	_max_hp = maximum
	var heart_count := ceili(float(maximum) / hp_per_heart)
	while _hearts_box.get_child_count() < heart_count:
		var t := TextureRect.new()
		t.texture = HEART_EMPTY
		if GameMode.is_arena():
			t.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
			t.custom_minimum_size = Vector2(11, 10)
		t.pivot_offset = Vector2(5.5, 5)
		_hearts_box.add_child(t)
	while _hearts_box.get_child_count() > heart_count:
		var last := _hearts_box.get_child(_hearts_box.get_child_count() - 1)
		_hearts_box.remove_child(last)
		last.queue_free()
	for i in heart_count:
		var fill := clampi(_hp - i * hp_per_heart, 0, hp_per_heart)
		var heart: TextureRect = _hearts_box.get_child(i)
		heart.texture = _heart_texture(fill)
	if hurt:
		_shake(_hearts_box)
	if grew and heart_count > 0:
		_pop(_hearts_box.get_child(heart_count - 1))
	_pulse_low_health()


func _heart_texture(fill: int) -> Texture2D:
	if GameMode.is_arena():
		return BADGES.heart(roundi(4.0 * fill / hp_per_heart))
	if fill <= 0:
		return HEART_EMPTY
	if fill >= hp_per_heart:
		return HEART_FULL
	var ratio := float(fill) / hp_per_heart
	if ratio <= 0.25:
		return HEART_Q1
	if ratio < 0.75:
		return HEART_HALF
	return HEART_Q3


# ------------------------------------------------------------------ build
func _build() -> void:
	# Stats card, top-left: hearts, Glimmers and keys on one flat panel.
	_stats = PanelContainer.new()
	_stats.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 4))
	if GameMode.is_arena():
		BADGES.trim(_stats)
	_stats.position = MARGIN
	_stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_stats)
	var left := VBoxContainer.new()
	left.add_theme_constant_override("separation", 3)
	left.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_stats.add_child(left)

	_hearts_box = GridContainer.new()
	_hearts_box.columns = HEARTS_PER_ROW
	_hearts_box.add_theme_constant_override("h_separation", 2)
	_hearts_box.add_theme_constant_override("v_separation", 1)
	left.add_child(_hearts_box)

	var money := HBoxContainer.new()
	money.add_theme_constant_override("separation", 3)
	left.add_child(money)
	money.add_child(_icon(GLIMMER))
	_glimmer_label = _label("0")
	money.add_child(_glimmer_label)

	_key_row = HBoxContainer.new()
	_key_row.add_theme_constant_override("separation", 2)
	_key_row.add_child(_icon(KEY))
	_key_label = _label("0")
	_key_row.add_child(_key_label)
	# a dungeon's Big Key shows next to the small keys until its boss is beaten
	_big_key_icon = _icon(BIG_KEY)
	_key_row.add_child(_big_key_icon)
	money.add_child(_spacer(4))
	money.add_child(_key_row)

	money.visible = not GameMode.is_arena()   # no shops, no locked doors
	_element_hud = preload("res://scenes/ui/element_hud.gd").new()
	_element_hud.visible = false
	add_child(_element_hud)
	_stats.resized.connect(func(): _element_hud.position = MARGIN + Vector2(_stats.size.x + 3, 0))

	# Toast: a small panel bottom-right.
	_toast_box = PanelContainer.new()
	_toast_box.add_theme_stylebox_override(&"panel", UIStyle.panel_box(5, 1))
	_toast_box.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_toast_box.grow_horizontal = Control.GROW_DIRECTION_BEGIN   # long toasts grow left, not off screen
	_toast_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_toast_box.position = Vector2(-MARGIN.x, -MARGIN.y)
	_toast_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_toast_box.modulate.a = 0.0
	add_child(_toast_box)
	_toast = _label("")
	_toast.add_theme_color_override("font_color", UIStyle.TEAL)
	_toast_box.add_child(_toast)


## Short message bottom-right that fades away ("Saved", "Got 5 bombs" ...).
func toast(text: String) -> void:
	if _toast_tween and _toast_tween.is_valid():
		_toast_tween.kill()
	_toast.text = text
	_toast_box.reset_size()
	_place_toast()
	_toast_tween = create_tween().set_pause_mode(Tween.TWEEN_PAUSE_STOP)
	_toast_tween.tween_property(_toast_box, "modulate:a", 1.0, 0.15)
	_toast_tween.tween_interval(1.2)
	_toast_tween.tween_property(_toast_box, "modulate:a", 0.0, 0.4)


## Bottom-right, or above the boss's name and health while a boss is there.
func _place_toast() -> void:
	var corner := size - MARGIN
	for bar: BossBar in get_tree().get_nodes_in_group(&"boss_bar"):
		corner.y = minf(corner.y, (get_global_transform_with_canvas().affine_inverse() * bar.top()).y - 2.0)
	_toast_box.position = (corner - _toast_box.size).floor()


func _icon(tex: Texture2D) -> TextureRect:
	var t := TextureRect.new()
	t.texture = tex
	t.stretch_mode = TextureRect.STRETCH_KEEP_CENTERED
	t.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	t.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return t


func _label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _spacer(w: int) -> Control:
	var c := Control.new()
	c.custom_minimum_size = Vector2(w, 0)
	return c


# ------------------------------------------------------------------ refresh
func _refresh_all() -> void:
	_target_glimmers = GameState.glimmers
	_shown_glimmers = GameState.glimmers
	_glimmer_label.text = str(GameState.glimmers)
	_refresh_keys()


func _on_glimmers_changed(amount: int) -> void:
	_target_glimmers = amount


func _on_keys_changed(_keys: int) -> void:
	_refresh_keys()
	_pop(_key_row)


func _refresh_keys() -> void:
	var big := false
	for item in BIG_KEYS:
		if GameState.has_item(item) and not GameState.get_flag(BIG_KEYS[item]):
			big = true
	if _big_key_icon:
		_big_key_icon.visible = big
	_key_label.visible = GameState.keys > 0
	_key_row.get_child(0).visible = GameState.keys > 0
	_key_row.visible = GameState.keys > 0 or big
	_key_label.text = str(GameState.keys)


# ------------------------------------------------------------------ juice
func _shake(node: Control) -> void:
	var base := node.position
	var tw := create_tween()
	for i in 4:
		tw.tween_property(node, "position", base + Vector2(randf_range(-2, 2), randf_range(-1, 1)), 0.03)
	tw.tween_property(node, "position", base, 0.03)


func _pop(node: Control) -> void:
	node.pivot_offset = node.size / 2
	var tw := create_tween()
	tw.tween_property(node, "scale", Vector2(1.3, 1.3), 0.08)
	tw.tween_property(node, "scale", Vector2.ONE, 0.12)


var _low_tween: Tween
func _pulse_low_health() -> void:
	var low := _hp > 0 and _hp <= hp_per_heart
	if low and _low_tween == null:
		_low_tween = create_tween().set_loops()
		_low_tween.tween_property(_hearts_box, "modulate", Color(1.6, 1.2, 1.2), 0.35)
		_low_tween.tween_property(_hearts_box, "modulate", Color.WHITE, 0.35)
	elif not low and _low_tween != null:
		_low_tween.kill()
		_low_tween = null
		_hearts_box.modulate = Color.WHITE
