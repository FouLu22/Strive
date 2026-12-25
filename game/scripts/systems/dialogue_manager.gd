extends Node
## DialogueManager (autoload). The arena has no dialogue box, so a dialogue ends as soon as it
## starts: it never pauses the game, and nobody who awaits dialogue_ended is left waiting.

signal dialogue_ended(dialogue_id: String)


func is_active() -> bool:
	return false


func start(dialogue_id: String, _speaker: Node = null) -> void:
	dialogue_ended.emit.call_deferred(dialogue_id)


## A one-off line from code.
func say(_lines: Array, _speaker_name: String = "") -> void:
	start("__say")
