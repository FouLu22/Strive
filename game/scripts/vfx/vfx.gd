extends Node
## VFX autoload ("VFX"). One place to spawn every visual effect in the game.
##
##   VFX.spawn(&"hit-spark", global_pos, away.angle())        # one-shot, frees itself
##   VFX.spawn_dir(&"spin-slash", global_pos, facing)         # same, takes a vector
##   VFX.accent(&"dirt-scuff", global_pos)                    # same, left out when the arena is crowded
##   VFX.attach(&"stunned", enemy, Vector2(0, -14))           # follows a node; call .queue_free() to stop loops
##   VFX.spawn(&"dust", feet_pos)                             # particle presets live in the same namespace
##   VFX.flash(sprite)  VFX.shake(3.0)  VFX.hitstop(0.06)  VFX.afterimage(sprite)
##
## Drawn effects are parts made with the Elemental Mayhem builder (tools/vfx/elemental_mayhem,
## spells/combat.py), packed into the "combat" catalog. A direction picks one of eight drawings:
## never scale, turn, tint or speed up the DirectionalPart that comes back.

const PART := preload("res://scripts/vfx/directional_part.gd")
## Effect name -> part of the "combat" catalog.
const PARTS := {
	&"hit-spark": "hit",             # the direction is the way the sparks fly
	&"tick": "tick",                 # a spell brushes one more foe
	&"crit-hit": "crit",
	&"blunt-hit": "clang",
	&"parry": "parry",
	&"shield-block": "block",
	&"spin-slash": "reap",
	&"zap-hit": "zap",
	&"poof": "poof",                 # floor point, like all of these:
	&"dirt-explosion": "slam",
	&"dirt-scuff": "scuff",
	&"smoke-bomb": "smoke",
	&"fire-ring": "flare",
	&"frost-nova": "frost",
	&"splash": "splash",
	&"heart-pickup": "heart",        # loop
	&"heal": "mend",
	&"collect-burst": "collect",
	&"exclamation": "alert",
	&"stunned": "stun",              # loop
	&"boulder": "rock",              # loops the caller moves
	&"ember-boulder": "ember_rock",
	&"ice-lance": "shard",
	&"foxfire": "foxfire",
	&"feather": "feather",
	&"thorn": "thorn",
	&"heart-bolt": "heart_bolt",
}
## Effect name -> part of the "reactions" catalog, where the magic already has the right drawing.
const REACTIONS := {
	&"small-explosion": "combustion/burst",
	&"bomb-explosion": "combustion/burst",
	&"burning": "burn_loop/loop",
}
## Accents stop above this many magic nodes; hits and warnings never do.
const CROWDED := 144
const PARTICLE_DIR := "res://assets/vfx/particles/"
const HERO_FULL := preload("res://scripts/player/hero_full.gd")
const FLASH_SHADER := preload("res://assets/vfx/shaders/flash.gdshader")

var _light_texture: Texture2D
var _shake_tween: Tween
var _hitstop_active := false
var _normal_speed := 1.0
var _slowmo := 1.0
var _slowmo_id := 0


func spell_focus(on: bool) -> void:
	# A hit may start or finish while the spell wheel is open.
	_normal_speed = 0.18 if on else 1.0
	if not _hitstop_active:
		Engine.time_scale = _speed()


func _speed() -> float:
	return minf(_normal_speed, _slowmo)


## Slow motion for `time` real seconds (Kiana's perfect dodge). Hitstop still works inside it.
func slowmo(scale := 0.4, time := 0.5) -> void:
	_slowmo_id += 1
	var id := _slowmo_id
	_slowmo = scale
	if not _hitstop_active:
		Engine.time_scale = _speed()
	await get_tree().create_timer(time, true, false, true).timeout
	if id != _slowmo_id:
		return
	_slowmo = 1.0
	if not _hitstop_active:
		Engine.time_scale = _speed()


# ---------------------------------------------------------------- spawning

## Spawns an effect at a global position. Returns the effect node (a DirectionalPart, or
## CPUParticles2D for particle presets). One-shot effects free themselves; loops stay until freed.
func spawn(effect: StringName, pos: Vector2, rotation := 0.0, parent: Node = null) -> Node2D:
	if parent == null:
		parent = _default_parent()
	var node: Node2D
	if VfxParticles.has_preset(effect):
		node = VfxParticles.make(effect)
		parent.add_child(node)
		node.global_position = pos
		node.global_rotation = rotation
	else:
		node = _part(effect, parent, pos, rotation)
	if node:
		node.add_to_group(&"vfx_effect")   # the arena's live effect count
	return node


## Like spawn(), but takes a facing vector.
func spawn_dir(effect: StringName, pos: Vector2, dir: Vector2, parent: Node = null) -> Node2D:
	return spawn(effect, pos, dir.angle(), parent)


## Decoration of a spell: the first thing a crowded fight goes without. May return null.
func accent(effect: StringName, pos: Vector2, rotation := 0.0, parent: Node = null) -> Node2D:
	if get_tree().get_node_count_in_group(&"mayhem_effect") >= CROWDED:
		return null
	return spawn(effect, pos, rotation, parent)


## Spawns an effect as a child of `target` so it follows it (stars, shields, projectiles...).
func attach(effect: StringName, target: Node2D, offset := Vector2.ZERO, rotation := 0.0) -> Node2D:
	var node: Node2D
	if VfxParticles.has_preset(effect):
		node = VfxParticles.make(effect)
		target.add_child(node)
	else:
		node = _part(effect, target, target.global_position, rotation)
	if node:
		node.position = offset
		node.global_rotation = 0.0   # the drawing already has its direction
		node.add_to_group(&"vfx_effect")
	return node


func _part(effect: StringName, parent: Node, pos: Vector2, rotation: float) -> Node2D:
	var node: Node2D
	if REACTIONS.has(effect):
		node = PART.play(parent, pos, "reactions", "", REACTIONS[effect])
	elif PARTS.has(effect):
		node = PART.play(parent, pos, "combat", "", PART.resolve("combat", "", Vector2.from_angle(rotation), PARTS[effect]))
	if node == null:
		push_warning("VFX: unknown effect '%s'" % effect)
	return node


## Names of every available effect (drawn parts + particle presets).
func list_effects() -> PackedStringArray:
	var out := PackedStringArray(PARTS.keys() + REACTIONS.keys())
	out.append_array(VfxParticles.preset_names())
	return out


func has_effect(effect: StringName) -> bool:
	return VfxParticles.has_preset(effect) or PARTS.has(effect) or REACTIONS.has(effect)


# ---------------------------------------------------------------- game feel

## While true, a flash fades in real time: a hit that freezes the game then shows the struck pose instead of a white shape.
var flash_through_stops := false
var _dice := RandomNumberGenerator.new()   ## what is only seen never uses the randomness of the fight

## White (or any colour) flash on a sprite, e.g. when something takes damage.
func flash(target: CanvasItem, color := Color.WHITE, time := 0.12) -> void:
	if not is_instance_valid(target):
		return
	var mat := target.material as ShaderMaterial
	var own := mat != null and mat.shader != FLASH_SHADER and mat.get_shader_parameter(&"flash_amount") != null
	if not own and (mat == null or mat.shader != FLASH_SHADER):   # a material with its own flash keeps its slot
		if target.material != null and not target.has_meta(&"vfx_prev_material"):
			target.set_meta(&"vfx_prev_material", target.material)
		mat = ShaderMaterial.new()
		mat.shader = FLASH_SHADER
		target.material = mat
	mat.set_shader_parameter(&"flash_color", color)
	mat.set_shader_parameter(&"flash_amount", 1.0)
	if own and target.has_meta(&"vfx_flash"):
		(target.get_meta(&"vfx_flash") as Tween).kill()   # the newest flash wins, or two fades would flicker
	var tw := target.create_tween()
	if own:
		target.set_meta(&"vfx_flash", tw)
	tw.set_ignore_time_scale(flash_through_stops)
	tw.tween_method(func(v: float): mat.set_shader_parameter(&"flash_amount", v), 1.0, 0.0, time)
	tw.tween_callback(func():
		if not own and is_instance_valid(target) and target.material == mat:
			target.material = target.get_meta(&"vfx_prev_material") if target.has_meta(&"vfx_prev_material") else null
			if target.has_meta(&"vfx_prev_material"):
				target.remove_meta(&"vfx_prev_material"))


## Shakes the active Camera2D. strength in pixels. Uses RoomCamera.shake() when available.
func shake(strength := 3.0, time := 0.2) -> void:
	var arena := get_tree().get_first_node_in_group(&"combat_trials")
	if arena:
		strength *= arena.shake_scale
		if strength <= 0.0:
			return
	var cam := get_viewport().get_camera_2d()
	if cam == null:
		return
	if cam.has_method(&"shake"):
		cam.shake(strength, time)
		return
	if _shake_tween and _shake_tween.is_valid():
		_shake_tween.kill()
	_shake_tween = cam.create_tween()
	var steps := maxi(2, int(time / 0.03))
	for i in steps:
		var falloff := 1.0 - float(i) / steps
		var off := Vector2(_dice.randf_range(-1, 1), _dice.randf_range(-1, 1)).round() * strength * falloff
		_shake_tween.tween_property(cam, "offset", off.round(), time / steps)
	_shake_tween.tween_property(cam, "offset", Vector2.ZERO, 0.03)


## Rattles a sprite sideways after a blow. Its body and hurtbox stay put.
func jolt(sprite: Node2D, strength := 1.0, time := 0.13, real_time := false) -> void:
	if not is_instance_valid(sprite) or not "offset" in sprite:
		return
	if not sprite.has_meta(&"jolt_rest"):
		sprite.set_meta(&"jolt_rest", sprite.offset)
	var rest: Vector2 = sprite.get_meta(&"jolt_rest")
	var reach := strength / maxf(absf(sprite.global_scale.x), 0.01)
	var tw := sprite.create_tween().set_ignore_time_scale(real_time)
	tw.tween_method(func(t: float): sprite.offset = rest + Vector2(roundf(cos(t*TAU*2.5)*(1.0-t)*reach*2.0)*0.5, 0), 0.0, 1.0, time)
	tw.tween_callback(func(): sprite.offset = rest)


## While a strike that times its own stop resolves, the usual one per hit is skipped.
var stops_muted := false

## Freezes the game for a few frames on big hits. Real time, unaffected by time_scale.
func hitstop(time := 0.06, slow := 0.02) -> void:
	if _hitstop_active or stops_muted:
		return
	_hitstop_active = true
	Engine.time_scale = slow
	await get_tree().create_timer(time, true, false, true).timeout
	Engine.time_scale = _speed()
	_hitstop_active = false


var _ghost_material: CanvasItemMaterial

## Leaves a fading ghost copy of a sprite (dash trail). Call every ~0.03 s while dashing.
func afterimage(source: Node2D, color := Color(0.55, 0.85, 1.0, 0.7), fade := 0.25) -> void:
	var tex: Texture2D
	var ghost := Sprite2D.new()
	if source is AnimatedSprite2D:
		var a := source as AnimatedSprite2D
		tex = a.sprite_frames.get_frame_texture(a.animation, a.frame)
		ghost.centered = a.centered
		ghost.offset = a.offset
		ghost.flip_h = a.flip_h
		ghost.flip_v = a.flip_v
	elif source is Sprite2D:
		var s := source as Sprite2D
		tex = s.texture
		ghost.centered = s.centered
		ghost.offset = s.offset
		ghost.flip_h = s.flip_h
		ghost.flip_v = s.flip_v
		ghost.hframes = s.hframes
		ghost.vframes = s.vframes
		ghost.frame = s.frame
		ghost.region_enabled = s.region_enabled
		ghost.region_rect = s.region_rect
	if tex == null:
		ghost.free()
		return
	ghost.texture = tex
	ghost.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ghost.modulate = color
	# One shared additive material for every ghost: a new material per ghost broke 2D
	# batching and caused frame spikes on dash in the web build.
	if _ghost_material == null:
		_ghost_material = CanvasItemMaterial.new()
		_ghost_material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	var fine := HERO_FULL.ghost(source, tex)
	ghost.material = fine if fine else _ghost_material
	ghost.z_index = source.z_index - 1
	_default_parent().add_child(ghost)
	ghost.global_transform = source.global_transform
	var tw := ghost.create_tween()
	tw.tween_property(ghost, "modulate:a", 0.0, fade)
	tw.tween_callback(ghost.queue_free)


## A soft PointLight2D in group "vfx_lights". DayNight scales its energy with darkness.
func make_light(color: Color, radius_px := 64.0) -> PointLight2D:
	if _light_texture == null:
		var g := Gradient.new()
		g.set_color(0, Color(1, 1, 1, 1))
		g.set_color(1, Color(1, 1, 1, 0))
		var gt := GradientTexture2D.new()
		gt.gradient = g
		gt.fill = GradientTexture2D.FILL_RADIAL
		gt.fill_from = Vector2(0.5, 0.5)
		gt.fill_to = Vector2(1.0, 0.5)
		gt.width = 128
		gt.height = 128
		_light_texture = gt
	var light := PointLight2D.new()
	light.texture = _light_texture
	light.texture_scale = radius_px * 2.0 / 128.0
	light.color = color
	light.energy = 0.0
	light.set_meta(&"base_energy", 0.9)
	light.add_to_group(&"vfx_lights")
	var dn := get_tree().get_first_node_in_group(&"day_night") if is_inside_tree() else null
	if dn and dn.has_method(&"darkness"):
		light.energy = 0.9 * dn.darkness()
	return light


func _default_parent() -> Node:
	var tree := get_tree()
	return tree.current_scene if tree.current_scene else tree.root
