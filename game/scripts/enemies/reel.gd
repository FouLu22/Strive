extends Node
## What a fist or a foot does to an enemy: it is caught in a struck pose, unable to act until the next blow can land,
## and a finisher throws it through the air. When it falls, its body flies on for a moment before it bursts.
## The poses are drawn by the *_motion.py scripts of the Elemental Mayhem builder. Enemies without one are only held.
const HELD := 0.62           ## share of the time it stays in the struck pose before it starts to recover
const FALL := 0.42           ## seconds a thrown enemy is in the air
const CORPSE := 0.3
var foe: Enemy
var _pose := &""
var _after := &""
var _time := 0.0
var _whole := 0.0
var _high := 0.0
var _air := FALL             ## how long it has been in the air
var _ground := 0.0           ## where its sprite sits when it stands
var _way := Vector2.RIGHT
var _rest := Vector2.INF     ## a practice post: where its sprite stands


static func catch_on(enemy: Enemy, way: Vector2, seconds: float, high := 0.0) -> void:
	var reel: Node = enemy.get_node_or_null(^"Reel")
	if reel == null:
		reel = new()
		reel.name = "Reel"
		reel.foe = enemy
		enemy.add_child(reel)
	reel._begin(way, seconds, high)


## The struck pose of this enemy for a blow going this way, or nothing.
static func clip(enemy: Enemy, way: Vector2) -> StringName:
	var frames := enemy.sprite.sprite_frames
	var side := "east" if way.x > 0.4 else "west" if way.x < -0.4 else "south"
	var name := StringName("jelly_hit_" + side)
	if not frames.has_animation(name) and enemy is Beast:   # it takes the blow from the front, whichever way it looked
		name = StringName("hit_" + ("east" if way.x < 0.0 else "west") if absf(way.x) >= absf(way.y) else "hit_" + ("south" if way.y < 0.0 else "north"))
	elif not frames.has_animation(name):
		name = &"hit_south"
	return name if frames.has_animation(name) else &""


func _begin(way: Vector2, seconds: float, high: float) -> void:
	_way = way
	_time = 0.0
	_whole = seconds
	if high > 0.0:
		var lift := 0.0
		if _high > 0.0:   # kicked again before it landed: it goes on from where it is
			lift = clampf(_ground - foe.sprite.position.y, 0.0, high)
		else:
			_ground = _stands()
		_high = high
		_air = FALL * (1.0 - sqrt(1.0 - lift / high)) * 0.5
	if not foe.frozen:
		foe._stun = maxf(foe._stun, seconds)
	if foe.sprite.animation != _pose:
		_after = foe.sprite.animation
	_pose = clip(foe, way)
	if _pose != &"":
		if foe is Beast:
			(foe as Beast).face(-way)
		foe.sprite.play(_pose)
		foe.sprite.pause()
		if foe is not Beast:
			foe.sprite.flip_h = _pose == &"hit_south" and way.x > 0.0
	elif foe.knockback_resist >= 1.0 and _rest == Vector2.INF:
		_rest = foe.sprite.position
	set_physics_process(true)


## Some enemies hop, dive or duck. They know where they stand; the others never leave the ground by themselves.
func _stands() -> float:
	for own: StringName in [&"_base_y", &"_sprite_y"]:
		if own in foe:
			return foe.get(own)
	return foe.sprite.position.y


func _physics_process(delta: float) -> void:
	_time += delta
	var u := _time / _whole
	if _rest != Vector2.INF:
		_sway()
		return
	if _high > 0.0:
		_air += delta
		var t := minf(_air / FALL, 1.0)
		foe.sprite.position.y = _ground - 4.0 * _high * t * (1.0 - t)
		if t >= 1.0:
			_high = 0.0
			VFX.spawn(&"dust", foe.global_position)
	if foe.sprite.animation != _pose:   # something else moves it now
		if _high <= 0.0:
			set_physics_process(false)
		return
	foe.sprite.frame = 0 if u < HELD * 0.6 else 1 if u < HELD else 2 if u < HELD + (1.0 - HELD) * 0.6 else 3
	if u >= 1.0 or foe._stun <= 0.0:
		set_physics_process(_high > 0.0)
		if _after != &"" and foe.sprite.sprite_frames.has_animation(_after):
			foe.sprite.play(_after)


## A post in the ground gives way and swings back.
func _sway() -> void:
	var tilt := (_way.x * 0.24 + signf(_way.x + 0.01) * absf(_way.y) * 0.07) * exp(-6.5 * _time) * cos(_time * 24.0)
	var over := _time > 0.8
	foe.sprite.rotation = 0.0 if over else tilt
	foe.sprite.position = _rest if over else Vector2(_rest.x - sin(tilt) * _rest.y, cos(tilt) * _rest.y)
	if over:
		set_physics_process(false)


## The enemy is gone: its body flies on, then bursts where it comes down.
static func fling(enemy: Enemy, way: Vector2, speed: float) -> void:
	var pose := clip(enemy, way)
	var body := Sprite2D.new()
	body.texture = enemy.sprite.sprite_frames.get_frame_texture(pose, 0)
	body.scale = enemy.sprite.scale
	body.offset = enemy.sprite.offset
	body.flip_h = pose == &"hit_south" and enemy is not Beast and way.x > 0.0
	body.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var from := enemy.global_position
	var at := enemy.sprite.position.y
	var parent := enemy.get_parent()
	var to := from + way * speed * CORPSE * 0.6
	var space := PhysicsRayQueryParameters2D.create(from, to, 1 | 32)   # it does not fly through a wall
	var wall := enemy.get_world_2d().direct_space_state.intersect_ray(space)
	if not wall.is_empty():
		to = wall.position - way * 4.0
	parent.add_child(body)
	body.global_position = from + Vector2(0, at)
	VFX.flash_through_stops = true
	VFX.flash(body, Color.WHITE, 0.12)
	VFX.flash_through_stops = false
	# Particles are made now, because new ones take a number from the randomness of the fight: a flying body must not change what follows.
	var ending := enemy.death_effect
	var poof: Node2D = VfxParticles.make(ending) if VfxParticles.has_preset(ending) else null
	if poof:
		body.tree_exited.connect(func() -> void:
			if is_instance_valid(poof) and poof.get_parent() == null:   # the arena was reset in mid-flight
				poof.queue_free())
	var tw := body.create_tween()
	tw.tween_method(func(t: float) -> void:
		body.global_position = from.lerp(to, 1.0 - (1.0 - t) * (1.0 - t)) + Vector2(0, at - 4.0 * 9.0 * t * (1.0 - t)), 0.0, 1.0, CORPSE)
	tw.tween_callback(func() -> void:
		if poof:
			poof.add_to_group(&"vfx_effect")
			parent.add_child(poof)
			poof.global_position = to + Vector2(0, -6)
		else:
			VFX.spawn(ending, to + Vector2(0, -6), 0.0, parent)
		Audio.sfx(&"enemy_die")
		body.queue_free())
