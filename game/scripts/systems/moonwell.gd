extends Node2D
## The arena drawn by code (tools/vfx/elemental_mayhem/source/arenas/moonwell.py) and lit while you play.
## The picture is painted without light. stage.gdshader adds shade, sun, water, wind and up to LIGHTS lamps to it in a
## viewport of the art's own size, STEP times a second, so it costs the same on every screen and stays pixel art.
## Presentation only: the TileMapLayer keeps the collision, and nothing here touches the game's randomness.
const ROOT := "res://assets/rebirth/moonwell/"
const SIZE := Vector2i(960, 540)
const STEP := 1.0 / 30.0
const LIGHTS := 8      ## the mage and the spells; lamps that never move are in lamplight.png
const CASTERS := 8
const SHADE := Vector3(0.60, 0.67, 0.96)
const SUN := Vector3(0.80, 0.54, 0.10)
const RAYS := [Vector2(-50, 130), Vector2(270, 440), Vector2(620, 780)]   ## as in moonwell.py: x - 0.75 y
## Where front.png holds blossom and leaves. Drawing only these is much cheaper than the whole empty screen.
const CORNERS := [Rect2(0, 0, 184, 84), Rect2(774, 0, 186, 84), Rect2(0, 444, 124, 96), Rect2(838, 437, 122, 103)]
const REST := Color(0.35, 0.9, 1.0)
const GLOW := {"F": Color(1.0, 0.46, 0.10), "I": Color(0.30, 0.82, 1.0), "L": Color(0.72, 0.50, 1.0),
	"E": Color(1.0, 0.70, 0.28), "W": Color(0.16, 0.58, 1.0)}
## Reactions light the floor in the colours of the elements that made them.
const REACTIONS := {"burn_loop": "F", "combustion": "F", "molten_ground": "FE", "thermal_shock": "FI", "charged_water": "LW",
	"conductive_chain": "L", "electric_shatter": "LI", "shock_loop": "L", "crystal_shatter": "I", "freeze_loop": "I", "rapid_freeze": "I"}
## Parts of a fight that shine, by what lights them. "charge_F2" and so on carry their own letter.
const COMBAT := {"flare": "F", "ember_rock": "F", "frost": "I", "shard": "I", "zap": "L", "splash": "W", "block": "I"}
const DARK := ["smoke", "scorch", "residue", "crater", "cloud", "mark"]   ## parts of a spell that give no light

var clock := 0.0
var _due := 0.0
var _skip := 0        ## frames to leave the scenery as it is, whatever the clock says
var _last := 0        ## real time of the last frame, and the running average between frames, in ms
var _pace := 16.0
var _rest := 1.0      ## how much longer than STEP a picture stays: 3 without a graphics card, 2 on one that cannot keep up
var _card := 1.0
var _view := SubViewport.new()
var _stage := Sprite2D.new()
var _leaves := ShaderMaterial.new()
var _sun_map: Image
var _lamp_map: Image
var _rune := REST
var _power := 0.35
var _tinted := {}     ## instance id of a sprite -> the tint given last. Never the sprite itself: a freed key hangs a loop
var _rays: Array[Polygon2D] = []


func _ready() -> void:
	name = "Moonwell"
	var area := get_parent() as GameArea
	area.ambient = Color.WHITE
	area.get_node("Ground").self_modulate = Color.TRANSPARENT   # it still blocks, and rays still hit it
	# Without a graphics card the processor draws everything. KIANA_SCENERY=full keeps all of it, for films and pictures.
	var full := OS.get_environment("KIANA_SCENERY") == "full"
	var card := RenderingServer.get_video_adapter_name().to_lower()
	if not full and ["llvmpipe", "swiftshader", "softpipe", "basic render"].any(func(soft: String) -> bool: return card.contains(soft)):
		_card = 3.0
	elif full:
		_card = 0.0
	_view.size = SIZE
	_view.disable_3d = true
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(_view)
	var paint := ShaderMaterial.new()
	paint.shader = load(ROOT + "stage.gdshader")
	for map in ["painting", "relief", "masks", "light", "lamplight"]:
		paint.set_shader_parameter(map, load(ROOT + map + ".png"))
	paint.set_shader_parameter(&"grain", _grain())
	paint.set_shader_parameter(&"shade", SHADE)
	paint.set_shader_parameter(&"sun", SUN)
	_stage.texture = load(ROOT + "painting.png")
	_stage.centered = false
	_stage.material = paint
	_view.add_child(_stage)
	_sun_map = (load(ROOT + "light.png") as Texture2D).get_image()
	_lamp_map = (load(ROOT + "lamplight.png") as Texture2D).get_image()
	var ground := Sprite2D.new()
	ground.name = "Stage"
	ground.texture = _view.get_texture()
	_place(ground, -20)      # under the ground layers of the spells, which start at -10
	_leaves.shader = load(ROOT + "front.gdshader")
	_leaves.set_shader_parameter(&"sway", load(ROOT + "front_sway.png"))
	for corner: Rect2 in CORNERS:
		var front := Sprite2D.new()
		front.texture = load(ROOT + "front.png")
		front.material = _leaves
		front.region_enabled = true
		front.region_rect = corner
		_place(front, 6)
		front.position += corner.position * 0.5
	_shafts()
	var drift := preload("res://scripts/systems/moonwell_drift.gd").new()
	drift.z_index = 7
	add_child(drift)
	BossTelegraph.bed = Color(0.16, 0.02, 0.14, 0.5)     # red on sunlit pink stone needs a dark ground
	_dress(area.entities())
	_paint()


func _place(sprite: Sprite2D, z: int) -> void:
	sprite.centered = false
	sprite.scale = Vector2.ONE * 0.5
	sprite.position.y = 1.0
	sprite.z_index = z
	sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	add_child(sprite)


func _dress(entities: Node2D) -> void:
	entities.get_node("Gate/Sprite").hide()
	for prop in ["PracticePost0", "PracticePost1", "TrialBoard", "Tablet"]:
		var actor := entities.get_node(prop) as Node2D
		var sprite := actor.get_node("Sprite") as Sprite2D
		var post: bool = prop.begins_with("Practice")
		sprite.texture = load(ROOT + ("post.png" if post else "sign_foes.png" if prop == "TrialBoard" else "sign.png"))
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		sprite.scale = Vector2.ONE * 0.5
		sprite.offset = Vector2(0, -sprite.texture.get_height() / 2.0 + 5)


## Two smooth noises that tile, for water, wind and clouds, and one fixed value per pixel.
func _grain() -> ImageTexture:
	var smooth: Array[Image] = []
	for i in 2:
		var source := FastNoiseLite.new()
		source.seed = 31 + i
		source.frequency = 0.034
		source.fractal_octaves = 2
		smooth.append(source.get_seamless_image(128, 128))
	var dice := RandomNumberGenerator.new()
	dice.seed = 5
	var image := Image.create_empty(128, 128, false, Image.FORMAT_RGB8)
	for y in 128:
		for x in 128:
			image.set_pixel(x, y, Color(smooth[0].get_pixel(x, y).r, smooth[1].get_pixel(x, y).r, dice.randf()))
	return ImageTexture.create_from_image(image)


## Light falling through the gaps in the blossom, over the same pools of sun as on the floor.
func _shafts() -> void:
	var add := CanvasItemMaterial.new()
	add.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	for band: Vector2 in RAYS:
		for part: Vector2 in [Vector2(0.05, 0.95), Vector2(0.3, 0.6)]:
			var a: float = lerpf(band.x, band.y, part.x) * 0.5
			var b: float = lerpf(band.x, band.y, part.y) * 0.5
			var shaft := Polygon2D.new()
			shaft.polygon = PackedVector2Array([Vector2(a, 1), Vector2(b, 1), Vector2(b + 150, 201), Vector2(a + 150, 201)])
			var top := Color(1.0, 0.80, 0.50, 0.13)
			shaft.vertex_colors = PackedColorArray([top, top, Color(top, 0.0), Color(top, 0.0)])
			shaft.material = add
			shaft.z_index = 5
			add_child(shaft)
			_rays.append(shaft)


func _process(delta: float) -> void:
	clock += delta
	_due -= delta
	var now := Time.get_ticks_msec()
	_pace = lerpf(_pace, minf(now - _last, 200.0), 0.05)
	_last = now
	_skip -= 1
	if _due <= 0.0 and _skip <= 0:
		# Back to full only well below the limit, so that the shafts of light never blink.
		_rest = 1.0 if _card == 0.0 else maxf(_card, 2.0 if _pace > (22.0 if _rest > 1.0 else 30.0) else 1.0)
		_due = maxf(_due + STEP * _rest, 0.0)
		# Below 30 frames a second the clock alone would ask for a new picture every frame.
		_skip = 1 if _rest == 1.0 else 6 if _pace > 60.0 else 3
		for shaft in _rays:
			shaft.visible = _rest == 1.0
		_paint()


## World to art pixels.
func _art(at: Vector2) -> Vector2:
	return (to_local(at) - Vector2(0, 1)) * 2.0


func _paint() -> void:
	var lamps := PackedVector4Array()
	var tints := PackedVector4Array()
	_spells(lamps, tints)
	# A little light of her own, so dark blue hair never sinks into blue shade.
	var hero := get_tree().get_first_node_in_group(&"player") as Node2D
	if hero and lamps.size() < LIGHTS:
		var at := _art(hero.global_position)
		lamps.append(Vector4(at.x, at.y - 10.0, 60.0, 130.0))
		tints.append(Vector4(1.0, 0.86, 0.62, 0.38))
	_actors(lamps, tints)
	var count := lamps.size()
	lamps.resize(LIGHTS)
	tints.resize(LIGHTS)
	var paint := _stage.material as ShaderMaterial
	paint.set_shader_parameter(&"clock", clock)
	paint.set_shader_parameter(&"light_count", count)
	paint.set_shader_parameter(&"lamps", lamps)
	paint.set_shader_parameter(&"tints", tints)
	paint.set_shader_parameter(&"runes", Vector3(_rune.r, _rune.g, _rune.b))
	paint.set_shader_parameter(&"rune_power", _power)
	_leaves.set_shader_parameter(&"clock", clock)
	for i in _rays.size():
		_rays[i].modulate.a = 0.75 + 0.25 * sin(clock * 0.5 + i * 1.9)
	_view.render_target_update_mode = SubViewport.UPDATE_ONCE


## Every spell part on screen lights the floor from where it is drawn, as wide as it is drawn. The brightest seven count.
func _spells(lamps: PackedVector4Array, tints: PackedVector4Array) -> void:
	var found := []
	var loudest := 0.0
	for part: Node2D in get_tree().get_nodes_in_group(&"directional_part"):
		if not part.is_visible_in_tree() or part.is_queued_for_deletion():
			continue
		var key: String = part.key
		var phase: String = part.path.get_file()
		if key == "reactions":
			key = REACTIONS.get(part.path.get_slice("/", 0), "")
		elif key == "combat":
			key = phase.substr(7, 1) if phase.begins_with("charge_") else COMBAT.get(phase, "")
		if key == "" or DARK.any(func(word: String) -> bool: return phase.contains(word)):
			continue
		var box := Rect2()
		var bright := false
		for i: int in part.sprites.size():
			var sprite: Sprite2D = part.sprites[i]
			var layer: Dictionary = part.data.layers[i]
			if not sprite.visible or layer.id == "shadow" or layer.depth == "residue":
				continue
			var rect := Rect2(sprite.position + sprite.offset, sprite.region_rect.size)
			box = rect if not box.has_area() else box.merge(rect)
			bright = bright or layer.blend == "additive"
		if box.has_area():
			var wide := clampf(maxf(box.size.x, box.size.y) * 0.55 + 38.0, 46.0, 150.0) * 2.0
			var force := (1.25 if bright else 0.7) * (0.55 if key.count("E") * 2 > key.length() else 1.0)
			found.append([force * wide, _art(part.to_global(box.get_center() + Vector2(0, box.size.y * 0.2))), wide, mixed(key), force])
	for blade: Node2D in [_blade()]:
		if blade:
			found.append([170.0, _art(blade.global_position), 170.0, mixed(blade.key), 0.75])
	found.sort_custom(func(a: Array, b: Array) -> bool: return a[0] > b[0])
	found = found.slice(0, LIGHTS - 1)
	# Many small parts of one spell, such as the links of a bolt, share the light of one.
	var share := {}
	for light: Array in found:
		share[light[3]] = share.get(light[3], 0) + 1
	for light: Array in found:
		var tone: Color = light[3]
		light[4] /= pow(share[tone], 0.6)
		lamps.append(Vector4(light[1].x, light[1].y, 16.0, light[2]))
		tints.append(Vector4(tone.r, tone.g, tone.b, light[4]))
		loudest = maxf(loudest, light[4])
	# The dial in the floor answers magic: it takes the colour and lets go of it slowly.
	if loudest > 0.0:
		_rune = _rune.lerp(found[0][3], 0.2)
		_power = move_toward(_power, 1.0, 0.09)
	else:
		_rune = _rune.lerp(REST, 0.03)
		_power = move_toward(_power, 0.35, 0.02)


func _blade() -> Node2D:
	var hero := get_tree().get_first_node_in_group(&"player")
	var rack: Node = hero.get(&"arsenal") if hero else null
	var blade: Node2D = rack.blade if rack else null
	return blade if blade and blade.is_inside_tree() and blade.visible_now() else null


static func mixed(key: String) -> Color:
	var sum := Color.BLACK
	for letter in key:
		sum += GLOW.get(letter, Color.WHITE)
	return sum / maxf(1.0, sum.v)


## Figures throw shadows on the floor, and the light they stand in tints them a little.
func _actors(lamps: PackedVector4Array, tints: PackedVector4Array) -> void:
	var bodies := PackedVector4Array()
	for actor: Node2D in get_tree().get_nodes_in_group(&"player") + get_tree().get_nodes_in_group(&"enemies"):
		var shadow := actor.get_node_or_null(^"Shadow") as Polygon2D
		if not actor.is_visible_in_tree() or shadow == null or shadow.polygon.is_empty():
			continue
		var at := _art(actor.global_position)
		_tint(actor, at, lamps, tints)
		if shadow.visible and bodies.size() < CASTERS:
			var half := absf(shadow.polygon[0].x) * shadow.scale.x * 2.0
			bodies.append(Vector4(at.x, at.y, half * 0.8, 88.0 if actor.is_in_group(&"player") else half * 2.6))
	var count := bodies.size()
	bodies.resize(CASTERS)
	var paint := _stage.material as ShaderMaterial
	paint.set_shader_parameter(&"caster_count", count)
	paint.set_shader_parameter(&"casters", bodies)


func _tint(actor: Node2D, at: Vector2, lamps: PackedVector4Array, tints: PackedVector4Array) -> void:
	var sprite := actor.get(&"sprite") as CanvasItem
	# Someone else's colour, such as the blue of a frozen enemy, stays.
	if sprite == null or (sprite.self_modulate != Color.WHITE and sprite.self_modulate != _tinted.get(sprite.get_instance_id())):
		return
	var spot := Vector2i(at).clamp(Vector2i.ZERO, SIZE - Vector2i.ONE)
	var lamp := _lamp_map.get_pixelv(spot)
	var sum := SHADE + SUN * _sun_map.get_pixelv(spot).r + Vector3(1.0, 0.62, 0.22) * lamp.r + Vector3(0.12, 0.28, 0.33) * lamp.g
	for i in lamps.size():
		var gap := Vector2(lamps[i].x - at.x, (lamps[i].y - at.y) * 1.35).length() / lamps[i].w
		if gap < 1.0:
			sum += Vector3(tints[i].x, tints[i].y, tints[i].z) * tints[i].w * (1.0 - gap) * (1.0 - gap)
	var tone := Vector3.ONE.lerp(sum, 0.35).clampf(0.9, 1.4)
	sprite.self_modulate = Color(tone.x, tone.y, tone.z)
	_tinted[sprite.get_instance_id()] = sprite.self_modulate
	if _tinted.size() > 64:      # forget those who are gone
		for id: int in _tinted.keys():
			if not is_instance_id_valid(id):
				_tinted.erase(id)


func _exit_tree() -> void:
	BossTelegraph.bed = Color.TRANSPARENT
	for id: int in _tinted.keys():
		var sprite := instance_from_id(id) as CanvasItem
		if sprite and sprite.self_modulate == _tinted[id]:
			sprite.self_modulate = Color.WHITE
