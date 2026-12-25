class_name Pickup
extends Area2D
## A heart lying on the ground (fallen enemies leave them): walk over it to heal one heart.

const EFFECT := &"heart-pickup"   ## looping VFX part it is drawn with

var _taken := false


func _ready() -> void:
	add_to_group(&"pickup")
	collision_layer = 64
	collision_mask = 2
	body_entered.connect(_on_body)
	VFX.attach(EFFECT, self)


func _on_body(b: Node) -> void:
	if _taken or not b.is_in_group(&"player"):
		return
	_taken = true
	set_deferred(&"monitoring", false)
	GameState.heal(2)
	VFX.spawn(&"collect-burst", global_position, 0.0)
	queue_free()
