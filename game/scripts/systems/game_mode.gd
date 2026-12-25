class_name GameMode
extends RefCounted
## The game is the arena (scripts/systems/arena_mode.gd). FuryFoe and the Animation Inspector still
## ask is_arena(). The answer is always yes: don't ask it in new code.


static func is_arena() -> bool:
	return true
