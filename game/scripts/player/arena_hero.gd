extends RefCounted
## What Kiana looks like: one sheet per action, drawn by characters/fighter/draw.py in the Elemental Mayhem builder.
## Heading rows start at east and advance clockwise. Physics stays in 480 × 270 world units.
const SHEETS := "res://assets/rebirth/fighter/"
## Pictures a second. Run and sprint rates are for the previews and the walk's is for strafing with a spray; else their frames follow the ground covered,
## and the blows and the dash follow their own clocks (martial_arts.gd, kiana.gd).
const RATES := {"idle": 12, "ready": 24, "walk": 19, "run": 40, "sprint": 40, "dash": 60, "dash_end": 48,
	"start": 42, "run_start": 42, "turn": 50, "run_turn": 50, "stop": 42, "run_stop": 42,
	"jab": 60, "cross": 60, "spin_kick": 60,
	"cast_area": 30, "cast_forward": 36, "cast_raise": 30, "cast_queue": 36, "cast_charge": 16, "cast_hold": 12,
	"self_shock": 24, "hurt": 27, "death": 26, "respawn": 30}
const LOOPS := ["idle", "ready", "walk", "run", "sprint", "cast_charge", "cast_hold"]


## Her feet are 44 pixels under the middle of every cell, whatever its size.
static func install(sprite: AnimatedSprite2D, directions: Array) -> void:
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	for action: String in RATES:
		var page: Texture2D = load(SHEETS + action + ".png")
		var cell := page.get_height() / 8
		for row in 8:
			var clip := StringName(action + "_" + directions[row])
			frames.add_animation(clip)
			frames.set_animation_loop(clip, action in LOOPS)
			frames.set_animation_speed(clip, RATES[action])
			for col in page.get_width() / cell:
				var tex := AtlasTexture.new()
				tex.atlas = page
				tex.region = Rect2(col * cell, row * cell, cell, cell)
				tex.filter_clip = true
				tex.set_meta(&"clip", action)
				tex.set_meta(&"row", row)
				tex.set_meta(&"column", col)
				frames.add_frame(clip, tex)
	sprite.sprite_frames = frames
	sprite.scale = Vector2.ONE * 0.5
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
