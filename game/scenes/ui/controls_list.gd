class_name ControlsList
extends RefCounted
## The control bindings as shown to the player: action, keyboard, gamepad.
## Used by the pause menu.

const ROWS := [
	["Move", "WASD / Arrows", "Left stick / D-pad"],
	["Run (hold)", "Shift", "B"],
	["Punch / Kick", "J / L", "A / X"],
	["Dash", "K / X", "B"],
	["Hold to queue, release to cast", "F / Space", "RT"],
	["Fire / Ice / Bolt / Earth / Water", "L O I K J", "B RB Y A X"],
	["Area / twice for self", "U", "LB"],
	["Fire on her fists / empty to let go", "H", "LT"],
	["Pause", "Esc / P", "Start"],
	["Restart encounter", "R", "Pause menu"],
	["Arena menu", "M", "Back / Select"],
	["Menus: confirm / back", "Enter / Esc", "A / B"],
]


static func fill(parent: Control) -> void:
	var grid := GridContainer.new()
	grid.columns = 3
	grid.add_theme_constant_override("h_separation", 16)
	grid.add_theme_constant_override("v_separation", 1)
	parent.add_child(grid)
	for row in [["", "Keyboard", "Gamepad"]] + ROWS:
		for i in 3:
			var l := Label.new()
			l.text = row[i]
			if row[0] == "":
				l.add_theme_color_override("font_color", UIStyle.GOLD)
			elif i == 0:
				l.add_theme_color_override("font_color", UIStyle.MUTED)
			grid.add_child(l)
	parent.add_child(UIStyle.divider())
	var touch := UIStyle.label("Hold F, RT or touch M. Queue Fire and tap H or LT to light her fists. Release to cast. Clear with N or R3.", UIStyle.MUTED)
	touch.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	touch.custom_minimum_size = Vector2(360, 0)
	parent.add_child(touch)
