extends VillageProp
## The arena's trial board: opens the Arena menu on its Enemies tab.


func interact(_by: Node) -> void:
	ArenaMode.open_menu(get_tree(), "arena", 1)   # the Enemies tab
