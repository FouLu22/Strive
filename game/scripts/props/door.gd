class_name Door
extends StaticBody2D
## The arena's gate: a shutter in a wall gap that a script opens and closes.
## Once opened it stays open via `flag` (auto-named if empty).

@export var flag: StringName = &""

var is_open := false
var _opening: Tween
@onready var sprite: Node2D = get_node_or_null(^"Sprite")
@onready var _closed_y: float = sprite.position.y if sprite else 0.0
@onready var shape: CollisionShape2D = $Shape


func _ready() -> void:
	collision_layer = 1
	if flag == &"":
		flag = StringName("door_" + str(get_path()).md5_text().left(8))
	if GameState.get_flag(flag):
		open(true)


func open(silent := false) -> void:
	if is_open:
		return
	is_open = true
	GameState.set_flag(flag)
	shape.set_deferred(&"disabled", true)
	if silent:
		if sprite:
			sprite.visible = false
		return
	Audio.sfx(&"door_open")
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"poof", global_position, 0.0)
	if sprite:
		_opening = create_tween()
		_opening.tween_property(sprite, "modulate:a", 0.0, 0.35)
		_opening.parallel().tween_property(sprite, "position:y", _closed_y - 10.0, 0.35)
		_opening.tween_callback(func(): sprite.visible = false)


func close() -> void:
	if not is_open:
		return
	is_open = false
	GameState.set_flag(flag, false)
	Audio.sfx(&"door_slam")
	shape.set_deferred(&"disabled", false)
	if _opening:
		_opening.kill()
	if sprite:
		sprite.visible = true
		sprite.position.y = _closed_y
		sprite.modulate.a = 1.0
