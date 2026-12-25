@tool
class_name VillageProp
extends StaticBody2D
## A static decoration (practice posts, the trial board): a sprite standing on its origin
## (bottom-centre of the art = node position, so Entities' y-sort works) and an optional
## solid footprint at its base. `footprint` = 0 makes it walk-through.

@export var texture: Texture2D:
	set(v):
		texture = v
		_refresh()
@export var footprint := Vector2(16, 8):
	set(v):
		footprint = v
		_refresh()
@export var footprint_offset := Vector2.ZERO:
	set(v):
		footprint_offset = v
		_refresh()
@export var flip := false:
	set(v):
		flip = v
		_refresh()


func _ready() -> void:
	_refresh()


func _refresh() -> void:
	if not is_inside_tree():
		return
	var spr := get_node_or_null(^"Sprite") as Sprite2D
	if spr == null:
		spr = Sprite2D.new()
		spr.name = "Sprite"
		add_child(spr)
	spr.texture = texture
	spr.flip_h = flip
	spr.centered = true
	spr.offset = Vector2(0, -texture.get_height() / 2.0) if texture else Vector2.ZERO
	var shape := get_node_or_null(^"Shape") as CollisionShape2D
	if shape == null:
		shape = CollisionShape2D.new()
		shape.name = "Shape"
		add_child(shape)
	var r := RectangleShape2D.new()
	r.size = footprint
	shape.shape = r
	shape.position = Vector2(0, -footprint.y / 2.0) + footprint_offset
	shape.disabled = footprint.x <= 0.0 or footprint.y <= 0.0
