extends Node
## The mage at full detail in the arena. The 128 px sheets stay the reference for frames, hands and timing; a clip with
## a page in ROOT is drawn from it at the same size. Clips without one (a weapon held in her hand) use the small sheet.
## Her frames hold a stand-in of a few pixels, and her material brings the picture, so only the art on show is in memory.
const ROOT := "res://assets/rebirth/hero_full/"
const SMALL := "res://assets/rebirth/hero/"
const CELL := 128
const BLANK := Vector2i(3, 5)   ## the stand-in's true size, which is how the shader knows it
const BODY := preload("res://assets/vfx/shaders/hero_full.gdshader")
const GHOST := preload("res://assets/vfx/shaders/hero_ghost.gdshader")
const KEPT := 2   ## weapons whose pages stay loaded: the one in use and the one before it

static var _layout := {}    # clip -> its places as an array, or a dictionary once its page is loaded
static var _weapons := []   # weapons with pages loaded or on their way, latest last
static var _sheets := {}    # clip -> its small sheet, for the few shown last
static var _hands := {}     # sockets.json, which lists the frames of the clips without a page
static var _ghosts := {}    # clip -> one shared material: a new one for each ghost breaks batching

var sprite: AnimatedSprite2D
var live := false
var _playing := ""   # the clip on screen
var _coming := ""    # the page on its way


## KIANA_HERO_FULL=0 draws the small sheets only, to compare or to rule this out.
static func enabled() -> bool:
	return OS.get_environment("KIANA_HERO_FULL") != "0"


static func mount(target: AnimatedSprite2D) -> void:
	if not enabled():
		return
	var loader := new()
	loader.name = "FullDetail"
	loader.sprite = target
	loader.live = target.get_parent() is Kiana
	target.material = surface()
	target.add_child(loader)
	target.animation_changed.connect(loader.sync)
	loader.sync()
	# Her own clips side by side now, so that no first cast waits for one. Weapons load when conjured.
	var waiting: Array = _layout.keys().filter(func(action): return _layout[action] is Array and weapon(action) == "")
	for action: String in waiting:
		ResourceLoader.load_threaded_request(ROOT + action + ".png")
	for action: String in waiting:
		_page(action)


## Dresses the sprite for its clip. In play a weapon's pages arrive one by one in the background, and the small sheet
## stands in until then. Previews wait for the page instead.
func sync() -> void:
	var tex := sprite.sprite_frames.get_frame_texture(sprite.animation, sprite.frame)
	var action := str(tex.get_meta(&"gear", "")) if tex else ""
	_playing = action
	if live and weapon(action) != "":
		hold(weapon(action))
	dress(sprite.material, tex, not live)


func _process(_delta: float) -> void:
	if not live or _weapons.is_empty():
		return
	if _coming != "":
		if ResourceLoader.load_threaded_get_status(ROOT + _coming + ".png") == ResourceLoader.THREAD_LOAD_IN_PROGRESS:
			return
		_claim()
		sync()
	for action: String in [_playing] + _layout.keys():   # the clip on screen first
		if _layout.get(action) is Array and weapon(action) == _weapons[-1]:
			_coming = action
			ResourceLoader.load_threaded_request(ROOT + action + ".png")
			return


func _exit_tree() -> void:
	if _coming != "":
		_claim()   # an unclaimed page would leak


## Takes the page that was on its way. Its weapon may have been let go meanwhile.
func _claim() -> void:
	if weapon(_coming) in _weapons:
		_page(_coming)
	else:
		_load(ROOT + _coming + ".png")
	_coming = ""


## The weapon that a clip belongs to, such as "fire", or "" for her own clips.
static func weapon(action: String) -> String:
	return action.get_slice("_", 1) if action.begins_with("arsenal_") else ""


## Marks a weapon as the latest in use, and lets go of the pages of the one used longest ago.
static func hold(id: String) -> void:
	if not _weapons.is_empty() and _weapons[-1] == id:
		return
	_weapons.erase(id)
	_weapons.append(id)
	while _weapons.size() > KEPT:
		var old: String = _weapons.pop_front()
		for action: String in _layout:
			if weapon(action) == old and _layout[action] is Dictionary:
				_layout[action] = _layout[action].rows
				_ghosts.erase(action)


static func surface(shader := BODY) -> ShaderMaterial:
	var material := ShaderMaterial.new()
	material.shader = shader
	material.set_shader_parameter(&"flash_amount", 0.0)   # VFX.flash drives this one instead of taking the slot
	return material


## What the frames of a clip hold: a stand-in with the size of the small sheet, or the sheet itself when this is off.
static func atlas(action: String) -> Texture2D:
	if not enabled():
		return load(SMALL + action + ".png")
	var blank := ImageTexture.create_from_image(Image.create_empty(BLANK.x, BLANK.y, false, Image.FORMAT_RGBA8))
	blank.set_size_override(Vector2i(_frames(action), 8) * CELL)
	return blank


## The small sheet of a clip.
static func sheet(action: String) -> Texture2D:
	var found: Texture2D = _sheets.get(action)
	_sheets.erase(action)
	_sheets[action] = found if found else load(SMALL + action + ".png")
	if _sheets.size() > 6:
		_sheets.erase(_sheets.keys()[0])
	return _sheets[action]


## Sets the material up for the clip that a frame belongs to. Without `wait`, a weapon's page that is still on its way
## is not waited for.
static func dress(material: ShaderMaterial, frame: Texture2D, wait := true) -> void:
	var action := str(frame.get_meta(&"gear", "")) if frame else ""
	var page := _page(action) if wait or weapon(action) == "" or _layout.get(action) is Dictionary else {}
	if wait and page and weapon(action) != "":
		hold(weapon(action))
	material.set_shader_parameter(&"grid", page.get("grid", Vector2.ZERO))
	for key: String in ["page", "places", "palette"]:
		if page:
			material.set_shader_parameter(key, page[key])
	material.set_shader_parameter(&"small", sheet(action) if action != "" and not page else null)


## The material for a fading copy of this frame, or null when her sprite is drawn from the sheets themselves.
static func ghost(source: CanvasItem, frame: Texture2D) -> ShaderMaterial:
	var action := str(frame.get_meta(&"gear", "")) if frame else ""
	var material := source.material as ShaderMaterial
	if material == null or material.shader != BODY:
		return null
	if _ghosts.has(action):
		return _ghosts[action]
	var copy := surface(GHOST)
	dress(copy, frame, false)
	if _layout.get(action) is Dictionary:
		_ghosts[action] = copy
	return copy


static func _frames(action: String) -> int:
	if _places().has(action):
		return (_layout[action].rows if _layout[action] is Dictionary else _layout[action])[0].size()
	if _hands.is_empty():
		_hands = JSON.parse_string(FileAccess.get_file_as_string(SMALL + "sockets.json"))
	return _hands[action][0].size()


static func _places() -> Dictionary:
	if _layout.is_empty():
		_layout = JSON.parse_string(FileAccess.get_file_as_string(ROOT + "layout.json"))
	return _layout


static func _page(action: String) -> Dictionary:
	if not _places().has(action):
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
		_layout[action] = {"rows": rows, "grid": Vector2(count, rows.size()), "places": ImageTexture.create_from_image(places),
				"page": _load(ROOT + action + ".png"), "palette": load(ROOT + "palette.png")}
	return _layout[action]


static func _load(path: String) -> Texture2D:
	var waiting := ResourceLoader.load_threaded_get_status(path) != ResourceLoader.THREAD_LOAD_INVALID_RESOURCE
	return ResourceLoader.load_threaded_get(path) if waiting else load(path)
