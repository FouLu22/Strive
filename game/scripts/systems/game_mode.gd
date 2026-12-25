class_name GameMode
extends RefCounted
## The game is the arena (scripts/systems/arena_mode.gd). The original world and the combat
## sandbox were removed on 2026-12-25 (DECISIONS.md); both are in the git history.
## Code that was shared with them still asks is_arena(). The answer is always yes.

const ARENA := &"arena"


static func current() -> StringName:
	return ARENA


static func is_arena() -> bool:
	return true
