extends RefCounted
## The mage at full detail in the arena. The 128 px sheets stay the reference for frames, hands and timing; a clip with
## a page in ROOT is drawn from it at the same size. Clips without one (a weapon held in her hand) use the small sheet.
const ROOT := "res://assets/rebirth/hero_full/"
const BODY := preload("res://assets/vfx/shaders/hero_full.gdshader")
const GHOST := preload("res://assets/vfx/shaders/hero_ghost.gdshader")

static var _layout := {}
static var _ghosts := {}   # clip -> one shared material: a new one for each ghost breaks batching


## KIANA_HERO_FULL=0 draws the small sheets only, to compare or to rule this out.
static func enabled() -> bool:
	return OS.get_environment("KIANA_HERO_FULL") != "0"


static func mount(sprite: AnimatedSprite2D) -> void:
	if not enabled():
		return
	var material := surface()
	sprite.material = material
	var sync := func() -> void:
		var tex := sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
		dress(material, tex)
	sprite.animation_changed.connect(sync)
	sync.call()
	# Every page side by side, so that no first cast waits for one.
	var waiting: Array = _layout.keys().filter(func(action): return _layout[action] is Array)
	for action: String in waiting:
		ResourceLoader.load_threaded_request(ROOT + action + ".png")
	for action: String in waiting:
		_page(action)


static func surface(shader := BODY) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter(&"flash_amount", 0.0)   # VFX.flash drives this one instead of taking the slot
	return material


## Sets the material up for the clip that a frame belongs to.
static func dress(material: ShaderMaterial, frame: Texture2D) -> void:
	var page := _page(str(frame.get_meta(&"gear", ""))) if frame else {}
	material.set_shader_parameter(&"grid", page.get("grid", Vector2.ZERO))
	for key: String in ["page", "places", "palette"]:
		if page:
			material.set_shader_parameter(key, page[key])


## The material for a fading copy of this frame, or null when it has no page.
static func ghost(source: CanvasItem, frame: Texture2D) -> ShaderMaterial:
	var action := str(frame.get_meta(&"gear", "")) if frame else ""
	var material := source.material as ShaderMaterial
	if material == null or material.shader != BODY or not _layout.has(action):
		return null
	if not _ghosts.has(action):
		_ghosts[action] = surface(GHOST)
		dress(_ghosts[action], frame)
	return _ghosts[action]


static func _page(action: String) -> Dictionary:
	if _layout.is_empty():
		_layout = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "layout.json"))
	if not _layout.has(action):
		return {}
	if _layout[action] is Array:
		var rows: Array = _layout[action]
		var count: int = rows[0].size()
		var places := Image.create_empty(count * 2, rows.size(), false, Image.FORMAT_RGBAF)
		for row in rows.size():
			for i in count:
				var at: Array = rows[row][i]
				places.set_pixel(i * 2, row, Color(at[0], at[1], at[2], at[3]))
				places.set_pixel(i * 2 + 1, row, Color(at[4], at[5], 0.0))
		_layout[action] = {"grid": Vector2(count, rows.size()), "places": ImageTexture.create_from_image(places),
				"page": _load(ROOT + action + ".png"), "palette": load(ROOT + "palette.png")}
	return _layout[action]


static func _load(path: String) -> Texture2D:
	var waiting := ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE
	return ResourceLoader.load_threaded_get(path) if waiting else load(path)
