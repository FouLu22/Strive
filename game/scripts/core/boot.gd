extends Node
## First scene: straight into the arena. The web check looks for the line it prints.

const GAME := "res://scenes/core/main.tscn"


func _ready() -> void:
	print("Strive mode: ", GameMode.current())
	get_tree().change_scene_to_file.call_deferred(GAME)
