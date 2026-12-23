extends RefCounted
## Dress the Arena sparring partners without mutating their original shared
## frames, playback clocks, movement or physical squash animations.
## Two sets: the look test's creatures, four texels per game unit
## (elemental_mayhem/source/creatures), and the approved two-texel beasts.
const ROOT := "res://assets/rebirth/beasts/"
const NEW_ROOT := "res://assets/rebirth/creatures/"
const KEYS := ["slime", "wolf", "boar", "scarab"]
## Which set an enemy wears when it is dressed.
static var new_look := true
static var pages := {}


static func install(sprite: AnimatedSprite2D) -> void:
	var source := sprite.sprite_frames
	if not source:
		return
	var key := source.resource_path.get_file().trim_suffix("_frames.tres")
	if key not in KEYS:
		return
	# Honour replacements of the original art, including visual replay checks.
	var first := source.get_animation_names()[0]
	if source.get_frame_texture(first, 0).resource_path.is_empty():
		return
	var library := _library(source, key, new_look)
	if not library:
		return
	# Keep the size independent of material overrides such as damage flashes.
	sprite.material = null
	sprite.scale *= library.get_meta(&"arena_beast")
	if key == "slime" and not new_look:
		sprite.position.y += 3.0
	sprite.sprite_frames = library


## A copy of the enemy's own clips with the same frame counts and durations,
## showing the set's pictures. Its "arena_beast" meta is the size of a texel.
static func _library(source: SpriteFrames, key: String, fresh: bool) -> SpriteFrames:
	var base := (NEW_ROOT if fresh else ROOT) + key
	if pages.has(base):
		return pages[base]
	if not ResourceLoader.exists(base + ".png"):
		return null
	var library := source.duplicate() as SpriteFrames
	var page := load(base + ".png") as Texture2D
	var slots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(base + ".json"))
	for clip in source.get_animation_names():
		for column in source.get_frame_count(clip):
			var frame := source.get_frame_texture(clip, column)
			if not slots.has(frame.resource_path):
				return null # The visual-swap test supplies flat, in-memory stand-ins.
			var rect: Array = slots[frame.resource_path]
			var tex := AtlasTexture.new()
			tex.atlas = page
			tex.region = Rect2(rect[0], rect[1], rect[2], rect[3])
			tex.filter_clip = true
			if rect.size() > 4: # trimmed: the margin restores the full canvas
				tex.margin = Rect2(rect[4], rect[5], rect[6] - rect[2], rect[7] - rect[3])
			library.set_frame(clip, column, tex, source.get_frame_duration(clip, column))
	library.set_meta(&"arena_beast", 0.25 if fresh else 0.5)
	pages[base] = library
	return library
