class_name Sign
extends StaticBody2D
## The tablet by the gate: opens the Controls page.


func interact(_by: Node) -> void:
	ArenaMode.open_menu(get_tree(), "controls")
