extends Control
## HUD: hearts (top-left), the element queue
## (element_hud.gd) and a small "Saved" toast. Everything comes from GameState / SaveManager signals.
## Health is in half hearts (STUDIO.md), so hp_per_heart = 2.

const HEARTS_PER_ROW := 10
const BADGES := preload("res://scenes/ui/arena_badges.gd")
const MARGIN := Vector2(4, 4)

@export var hp_per_heart: int = 2

var _hearts_box: GridContainer
var _stats: PanelContainer
var _toast_box: PanelContainer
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
	SaveManager.saved.connect(func(_slot): toast("Saved"))
	SaveManager.save_failed.connect(func(_slot, _reason): toast("Could not save. Try again from Pause."))
	_hp = GameState.health
	set_health(GameState.health, GameState.max_health)


func _process(delta: float) -> void:
	# Menus own the screen while the world is paused.
	visible = not get_tree().paused
	if not visible:
		return
	_element_hud.visible = ElementMagic.world_active(get_tree())
	if _toast_box.modulate.a > 0.0:
		_place_toast()   # a boss may arrive or fall while it shows


## current / max are in health points; hp_per_heart of them make one heart.
func set_health(current: int, maximum: int) -> void:
	var grew := maximum > _max_hp
	var hurt := current < _hp
	_hp = clampi(current, 0, maximum)
	_max_hp = maximum
	var heart_count := ceili(float(maximum) / hp_per_heart)
	while _hearts_box.get_child_count() < heart_count:
		var t := TextureRect.new()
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
		heart.texture = BADGES.heart(roundi(4.0 * fill / hp_per_heart))
	if hurt:
		_shake(_hearts_box)
	if grew and heart_count > 0:
		_pop(_hearts_box.get_child(heart_count - 1))
	_pulse_low_health()


# ------------------------------------------------------------------ build
func _build() -> void:
	# Stats card, top-left: the hearts on a flat panel.
	_stats = PanelContainer.new()
	_stats.add_theme_stylebox_override(&"panel", UIStyle.panel_box(4, 4))
	BADGES.trim(_stats)
	_stats.position = MARGIN
	_stats.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_stats)
	_hearts_box = GridContainer.new()
	_hearts_box.columns = HEARTS_PER_ROW
	_hearts_box.add_theme_constant_override("h_separation", 2)
	_hearts_box.add_theme_constant_override("v_separation", 1)
	_stats.add_child(_hearts_box)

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


## Short message bottom-right that fades away ("Saved", "Wave 2" ...).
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


func _label(text: String) -> Label:
	var l := Label.new()
	l.text = text
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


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
