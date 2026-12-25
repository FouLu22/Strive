extends RefCounted
## Arena-only presentation. Every sheet is an independent action. Heading rows
## start at east and advance clockwise. Physics stays in 480 × 270 world units.
const ROOT := "res://assets/rebirth/hero/"
const CELL := 128
const HERO_FULL := preload("res://scripts/player/hero_full.gd")
const EXTRA := {"charge_walk": 10, "cast_area": 30, "cast_forward": 36, "cast_raise": 30, "cast_queue": 36, "cast_charge": 16, "death": 26, "hurt": 27, "respawn": 30, "shield_hit": 24, "parry": 24, "shield_lower": 24}
## Walk, run and sprint rates are for the previews; in play the frames follow the ground covered (conjured_arsenal.gd).
const BODY_RATES := {"idle": 12, "walk": 30, "run": 40, "sprint": 40, "dash": 60, "dash_end": 48,
	"start": 42, "run_start": 42, "turn": 50, "run_turn": 50, "stop": 42, "run_stop": 42}
const ARMED_RATES := {"dash_strike": 35, "charge": 15,
	"charge_walk": 19, "strike1": 32, "strike2": 32, "strike3": 32, "release": 25, "summon": 30}
const LOOPS := ["idle", "walk", "run", "sprint", "charge_walk", "cast_charge"]
const READY := [1, 1, 2, 2, 2, 1]
## The martial artist (martial_arts.gd): her own sheets, drawn by characters/fighter/draw.py in the Elemental Mayhem builder.
const FIGHTER := "res://assets/rebirth/fighter/"
const FIGHTER_RATES := {"ready": 24, "jab": 60, "cross": 60, "spin_kick": 60}
const FIGHTER_LOOPS := ["idle", "ready", "walk", "run", "sprint", "cast_charge", "cast_hold"]


static func install(sprite: AnimatedSprite2D, timing: SpriteFrames, directions: Array, short: Array) -> void:
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	var actions := {}
	for name in timing.get_animation_names():
		if name.ends_with("_south") or name.ends_with("_S"):
			actions[name.trim_suffix("_south").trim_suffix("_S")] = name
	var rates := EXTRA.duplicate()
	rates.merge(BODY_RATES, true)
	for element in ["fire", "ice", "lightning", "earth", "water"]:
		for pose in ARMED_RATES:
			rates["arsenal_" + element + "_" + pose] = ARMED_RATES[pose]
	rates["arsenal_lightning_strike4"] = 36
	for action in rates:
		actions[action] = ""
	for action: String in actions:
		var file := ROOT + action + ".png"
		if action == "imbue_bow" or not ResourceLoader.exists(file):
			continue
		var page: Texture2D = HERO_FULL.atlas(action)
		var count := page.get_width() / CELL
		var base: StringName = actions[action]
		for row in 8:
			var heading: String = short[row] if action.begins_with("magic_") else directions[row]
			var clip := StringName(action + "_" + heading)
			var original := clip if timing.has_animation(clip) else base
			frames.add_animation(clip)
			var pose: String = action.split("_", true, 2)[2] if action.begins_with("arsenal_") else action
			frames.set_animation_loop(clip, pose in LOOPS if rates.has(action) else timing.get_animation_loop(original))
			frames.set_animation_speed(clip, rates[action] if rates.has(action) else timing.get_animation_speed(original))
			for col in count:
				var tex := AtlasTexture.new()
				tex.atlas = page
				tex.region = Rect2(col * CELL, row * CELL, CELL, CELL)
				tex.filter_clip = true
				tex.set_meta(&"gear", action)
				tex.set_meta(&"row", row)
				tex.set_meta(&"column", col)
				if action == "charge_walk":
					tex.set_meta(&"stance", preload("res://scripts/player/weapon_poses.gd").source_clip(
						StringName("magic_spin_" + short[row]), 0))
				var duration := 1.0
				if not rates.has(action) and timing.get_frame_count(original) == count:
					duration = timing.get_frame_duration(original, col)
				frames.add_frame(clip, tex, duration)
	for row in 8:
		var bow := StringName("magic_bow_" + short[row])
		if frames.has_animation(bow):
			var clip := StringName("imbue_bow_" + directions[row])
			frames.add_animation(clip)
			frames.set_animation_speed(clip, 16)
			frames.set_animation_loop(clip, false)
			for i in READY:
				frames.add_frame(clip, frames.get_frame_texture(bow, i))
	sprite.sprite_frames = frames
	sprite.scale = Vector2.ONE * 0.5
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	preload("res://scripts/player/arena_gear.gd").mount(sprite)
	HERO_FULL.mount(sprite)


## Her feet are 44 pixels under the middle of every cell, whatever its size.
static func install_fighter(sprite: AnimatedSprite2D, directions: Array) -> void:
	var rates := EXTRA.duplicate()
	rates.merge(BODY_RATES, true)
	rates.merge(FIGHTER_RATES, true)
	rates.merge({"cast_hold": 12, "self_shock": 24})
	var frames := SpriteFrames.new()
	frames.remove_animation(&"default")
	for action: String in rates:
		if not ResourceLoader.exists(FIGHTER + action + ".png"):
			continue
		var page: Texture2D = load(FIGHTER + action + ".png")
		var cell := page.get_height() / 8
		for row in 8:
			var clip := StringName(action + "_" + directions[row])
			frames.add_animation(clip)
			frames.set_animation_loop(clip, action in FIGHTER_LOOPS)
			frames.set_animation_speed(clip, rates[action])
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
