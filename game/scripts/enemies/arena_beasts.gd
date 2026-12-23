extends RefCounted
## Dress the Arena sparring partners without mutating their original
## shared frames, playback clocks, movement or physical squash animations.
const ROOT := "res://assets/rebirth/beasts/"
## How long each drawing of a clip stays up, against the others. The wolf hangs in the air at full stretch and
## comes down before its lunge ends (lunge_time in wolf.gd), instead of rushing through and sliding in its last pose.
const LUNGE := [1.0, 0.8, 2.8, 2.4, 1.8, 1.0]
const HOLDS := {"wolf": {"attack_east": LUNGE, "attack_west": LUNGE, "attack_south": LUNGE, "attack_north": LUNGE}}
## Clips drawn for the Arena that the original frames never had: a lunge seen from behind.
## The attack also goes on after its last original frame: weight settling, then a breath, while the wolf recovers.
const SETTLE := [2.5, 3.0, 4.0]
const ADDED := {"wolf": {"attack_north": ["attack_south", "res://assets/characters/enemies/wolf/animations/attack/north/frame_%03d.png"]}}
## Added clips that go round, and how fast.
const LOOPS := {&"jelly_idle": 7.0, &"kick_south": 12.0}
static var pages := {}


static func install(sprite: AnimatedSprite2D) -> void:
	var source := sprite.sprite_frames
	if not source:
		return
	var key := source.resource_path.get_file().trim_suffix("_frames.tres")
	if key not in ["slime", "wolf", "boar", "bat", "scarab"]:
		return
	# Honour replacements of the original art, including visual replay checks.
	var first := source.get_animation_names()[0]
	if source.get_frame_texture(first, 0).resource_path.is_empty():
		return
	if not pages.has(key):
		if not ResourceLoader.exists(ROOT + key + ".png"):
			return
		var library := source.duplicate() as SpriteFrames
		var page := load(ROOT + key + ".png") as Texture2D
		var slots: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(ROOT + key + ".json"))
		for clip in source.get_animation_names():
			for column in source.get_frame_count(clip):
				var frame := source.get_frame_texture(clip, column)
				if not slots.has(frame.resource_path):
					return # The visual-swap test supplies flat, in-memory stand-ins.
				var tex := _cut(page, slots[frame.resource_path])
				var holds: Array = HOLDS.get(key, {}).get(String(clip), [])
				var slot: Array = slots[frame.resource_path]
				var stay: float = slot[4] if slot.size() > 4 else source.get_frame_duration(clip, column)   # a redrawn frame brings its own
				library.set_frame(clip, column, tex, holds[column] if holds else stay)
		for clip in ADDED.get(key, {}):
			var like := StringName(ADDED[key][clip][0])
			library.add_animation(clip)
			library.set_animation_loop(clip, source.get_animation_loop(like))
			library.set_animation_speed(clip, source.get_animation_speed(like))
			for column in source.get_frame_count(like):
				library.add_frame(clip, _cut(page, slots[ADDED[key][clip][1] % column]), HOLDS[key][clip][column])
		for clip in library.get_animation_names():
			var path := "res://assets/characters/enemies/%s/animations/%s/frame_%%03d.png" % [key, String(clip).replace("_", "/")]
			var first_extra := library.get_frame_count(clip)
			if clip.begins_with("attack") and slots.has(path % first_extra):
				for i in SETTLE.size():
					library.add_frame(clip, _cut(page, slots[path % (first_extra + i)]), SETTLE[i])
		# Clips drawn for the arena alone, with how long each frame stays as a fifth number:
		# .../jelly/<clip>/ is the slime's jelly, .../added/<clip>/ what the others need for their attacks.
		for slot: String in slots:
			var jelly := slot.contains("/jelly/")
			if not jelly and not slot.contains("/added/"):
				continue
			var folder := slot.get_base_dir().get_file()
			var clip := StringName("jelly_" + folder if jelly else folder)
			if not library.has_animation(clip):
				library.add_animation(clip)
				library.set_animation_loop(clip, clip in LOOPS)
				library.set_animation_speed(clip, LOOPS.get(clip, 20.0))
			library.add_frame(clip, _cut(page, slots[slot]), slots[slot][4])
		library.set_meta(&"arena_beast", true)
		pages[key] = library
	# Keep the size independent of material overrides such as damage flashes.
	sprite.material = null
	sprite.scale *= 0.5
	if key == "slime":
		sprite.position.y += 3.0
	elif key == "wolf":
		sprite.position.y += 3.0   # its paws stand in its shadow, not behind it
	elif key == "boar":
		sprite.position.y += 2.0
	sprite.sprite_frames = pages[key]


static func _cut(page: Texture2D, rect: Array) -> AtlasTexture:
	var tex := AtlasTexture.new()
	tex.atlas = page
	tex.region = Rect2(rect[0], rect[1], rect[2], rect[3])
	tex.filter_clip = true
	return tex
