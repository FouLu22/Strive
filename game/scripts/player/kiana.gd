class_name Kiana
extends CharacterBody2D
## Kiana, the player. Top-down 8-way movement, a dash that turns her to light, input buffering,
## element magic (element_magic.gd) and martial arts (martial_arts.gd).
## Frame data and the combat contract: STUDIO.md "Combat".
##
## Animation contract (see STUDIO.md): $Sprite.sprite_frames has animations named
## "<action>_<direction>", e.g. "walk_east", "jab_north", with direction one of
## south, south_east, east, north_east, north, north_west, west, south_west (arena_hero.gd).
## Missing ones fall back to the nearest direction, then to "idle_<dir>".

signal attacked(kind: StringName)

enum State { MOVE, ATTACK, DASH, HURT, DEAD, LOCKED, CAST }

const DIRS := [&"east", &"south_east", &"south", &"south_west", &"west", &"north_west", &"north", &"north_east"]
const F := 1.0 / 60.0

@export var speed: float = 92.0
## Holding `run` (Shift / B after dodging / the touch run toggle) multiplies walking speed by this.
@export var run_multiplier: float = 1.6
@export var dash_speed: float = 250.0
@export var hurt_time: float = 0.3
@export var invuln_after_hit: float = 0.6

var state: State = State.MOVE:
	set(next):
		if next != State.MOVE and next != State.CAST:
			_pose_left = 0.0
		state = next
var facing: Vector2 = Vector2.DOWN        ## last 8-way movement direction (normalized)
var facing4: Vector2 = Vector2.DOWN       ## cardinal facing for the interact probe
var _t: float = 0.0
var _knock: Vector2 = Vector2.ZERO
var _anim_time: float = 0.0
var running := false                      ## true while Kiana is actually running (moving + run held)
var _dust_t: float = 0.0
var elements := ElementMagic.new()
var arts := MartialArts.new()

@onready var sprite: AnimatedSprite2D = $Sprite
@onready var hurtbox: Hurtbox = $Hurtbox
@onready var interact_probe: Area2D = $InteractProbe


func _ready() -> void:
	preload("res://scripts/player/arena_hero.gd").install(sprite, DIRS)
	add_child(arts)
	add_child(elements)
	sprite.frame_changed.connect(_show_light)
	add_to_group(&"player")
	hurtbox.hurt.connect(_on_hurt)
	hurtbox.evaded.connect(_on_evaded)
	GameState.player_died.connect(_on_died)
	_play(&"idle")


## Room transitions and dialogue lock the player.
func lock(locked: bool) -> void:
	elements.cancel()
	elements.stop_spray()
	if state == State.DEAD:
		return
	state = State.LOCKED if locked else State.MOVE
	velocity = Vector2.ZERO
	_play(&"idle")


func _physics_process(delta: float) -> void:
	_anim_time += delta
	_pose_left = maxf(_pose_left - delta, 0.0)
	_tick_combat(delta)
	arts.tick(delta)
	match state:
		State.MOVE: _state_move(delta)
		State.ATTACK: arts.step(delta)
		State.DASH: _state_dash(delta)
		State.HURT: _state_hurt(delta)
		State.CAST: _state_cast(delta)
		_: velocity = Vector2.ZERO
	_show_light()
	# i-frame flicker, but not while she is light, nor for the last of a dodge that became a blow, nor while she is thrown back: that pose tells of the hit
	var shown: bool = state in [State.DASH, State.ATTACK, State.HURT]
	sprite.visible = not (hurtbox.is_invulnerable() and not shown and fmod(_anim_time, 0.1) < 0.05)


func _input_dir() -> Vector2:
	return Input.get_vector(&"move_left", &"move_right", &"move_up", &"move_down")


func _state_move(delta: float) -> void:
	var dir := _input_dir()
	if elements.spraying() and _buffered(&"dash"):
		elements.stop_spray()   # a dodge cuts the spray short
		_take(&"dash")
		_start_dash(dir)
		return
	if elements.spraying():
		# A spray is held in front of her: strafe slowly, facing locked.
		velocity = dir.normalized() * speed * SPRAY_SPEED if dir.length() > 0.1 else Vector2.ZERO
		move_and_slide()
		# Keep the spray locked and move the legs while strafing.
		_play(&"walk" if get_position_delta().length() > 0.01 else _stand_action())
		elements.handle_input()
		return
	if dir.length() > 0.1:
		# Keep a small margin around the previous sector at analog boundaries.
		if absf(facing.angle_to(dir)) > PI / 8.0 + 0.045:
			facing = _snap8(dir)
		if absf(dir.x) > absf(dir.y) + 0.05:
			facing4 = Vector2(signf(dir.x), 0)
		elif absf(dir.y) > 0.0:
			facing4 = Vector2(0, signf(dir.y))
	var casting_elements := elements.handle_input()
	if ElementMagic.holding and not _was_charging:
		cast_pose(&"cast_raise")
	_was_charging = ElementMagic.holding
	if state != State.MOVE:
		return   # Water + Lightning just zapped her: the stagger owns the sprite
	if dir.length() > 0.1:
		_pose_left = 0.0   # walking drops a casting pose instead of finishing it late
		# B starts a dodge on press. Only use its held state after the dodge.
		running = GameState.action_pressed(&"run") and not GameState.action_just_pressed(&"dash") \
				and dir.length() > 0.5 and not ElementMagic.holding   # B is Fire while queuing
		var mult := (run_multiplier if running else arts.WALK_PACE) * elements.support.speed_scale()
		velocity = dir.normalized() * speed * mult * minf(dir.length() * 1.2, 1.0)
		arts.locomotion(delta, dir)
		if running:
			_run_dust(delta)
	else:
		running = false
		velocity = Vector2.ZERO
		arts.locomotion(delta, dir)
	move_and_slide()
	if state != State.MOVE or get_real_velocity().length() < 10.0:
		running = false
	interact_probe.position = facing4 * 14.0 + Vector2(0, -8)
	if casting_elements:
		_buffer.clear()
		return

	if _buffered(&"attack"):
		_take(&"attack")
		arts.punch()
	elif _buffered(&"kick"):
		_take(&"kick")
		arts.kick()
	elif _buffered(&"dash"):
		_take(&"dash")
		_start_dash(dir)
	elif GameState.action_just_pressed(&"interact"):
		_interact()


## Small dust puffs behind her feet, one per step while running.
func _run_dust(delta: float) -> void:
	_dust_t -= delta
	if _dust_t > 0.0:
		return
	_dust_t = 0.16
	var side := Vector2(-velocity.y, velocity.x).normalized() * (3.0 if fmod(_anim_time, 0.32) < 0.16 else -3.0)
	_fx(&"run-dust", global_position - velocity.normalized() * 4.0 + side, 0.0)


# --- dodge -----------------------------------------------------------------------
# 2 frames of startup, 10 of invulnerability, 8 of recovery (slow, still vulnerable).
# An attack that would have hit in the first 5 invulnerable frames is a perfect dodge.

const DODGE := {start = 2, iframes = 10, rec = 8}
const PERFECT_DODGE_FRAMES := 5
const PHASE_LIGHT := [4, 5, 6, 7, 8, 9]   ## the pictures of her dash that are only light
const StreakPart := preload("res://scripts/vfx/directional_part.gd")

## Counters for tests and the arena's readout: perfect dodges, and the dodge frame of the last evaded hit.
var perfect_dodges := 0
var last_evade_frame := 0

var _phase_from := Vector2.INF     ## where the dash began, until its streak has been left there
var _phase_way := Vector2.RIGHT    ## and which way it went


func _start_dash(dir: Vector2) -> void:
	running = false
	_pose_left = 0.0
	state = State.DASH
	_t = 0.0
	var d := dir.normalized() if dir.length() > 0.1 else facing
	facing = _snap8(d)
	if absf(d.x) > absf(d.y) + 0.05:
		facing4 = Vector2(signf(d.x), 0)
	elif absf(d.y) > 0.0:
		facing4 = Vector2(0, signf(d.y))
	velocity = d * dash_speed
	_phase_from = global_position
	_phase_way = d
	_play(&"dash", true)
	Audio.sfx(&"dash")
	attacked.emit(&"dash")


func _state_dash(delta: float) -> void:
	_t += delta
	var frame := snappedf(_t / F, 0.00001)
	if arts.dash_link(frame):
		return
	if frame < DODGE.start + DODGE.iframes:
		if frame >= DODGE.start:
			# Hurtbox subtracts delta before polling overlaps later this tick.
			hurtbox.set_invulnerable(delta + 0.00001)
			if _phase_from.is_finite():
				_leave_streak()
	else:
		velocity = velocity.move_toward(Vector2.ZERO, 1400.0 * delta)
	move_and_slide()
	if frame >= DODGE.start + DODGE.iframes + DODGE.rec:
		velocity = Vector2.ZERO
		state = State.MOVE


## She turns to light. The ribbon stays where she started and ends before the place she comes back,
## or at a wall.
func _leave_streak() -> void:
	var heading := posmod(roundi(_phase_way.angle() * 8.0 / PI), 16)
	var streak = StreakPart.play(get_parent(), _phase_from, "phase_dash", "", "streak_%02d" % heading)
	if streak:
		streak.clip_from(_phase_from)
	_phase_from = Vector2.INF


## While she is only light she has no shadow, and the light follows an analog stick exactly.
func _show_light() -> void:
	var light: bool = state == State.DASH and sprite.animation.begins_with("dash") and sprite.frame in PHASE_LIGHT
	$Shadow.visible = not light
	sprite.rotation = facing.angle_to(_phase_way) if light else 0.0


## An enemy attack passed through Kiana during her roll's invulnerability.
func _on_evaded(_hb: Hitbox) -> void:
	if state != State.DASH:
		return
	var frame := floori(snappedf(_t / F, 0.00001))
	if frame < DODGE.start or frame >= DODGE.start + DODGE.iframes:
		return
	last_evade_frame = frame + 1
	if frame >= DODGE.start + PERFECT_DODGE_FRAMES:
		attacked.emit(&"evade")
		return
	perfect_dodges += 1
	hurtbox.set_invulnerable(0.25)
	VFX.slowmo(0.4, 0.5)
	VFX.flash(sprite, Color(0.6, 0.9, 1.0), 0.3)
	VFX.afterimage(sprite, Color(0.5, 0.8, 1.0, 0.9), 0.5)
	Audio.sfx(&"perfect_dodge")
	attacked.emit(&"perfect_dodge")


func _on_hurt(hb: Hitbox) -> void:
	if state == State.DEAD or state == State.LOCKED:
		return
	GameState.mark_combat()
	if elements.support.absorb(hb):
		return
	elements.stop_spray()
	sprite.speed_scale = 1.0
	GameState.damage(hb.damage)
	if state == State.DEAD:
		return
	hurtbox.set_invulnerable(invuln_after_hit)
	_stagger(hb)
	Audio.sfx(&"kiana_hurt")
	Audio.sfx(&"hit_heavy" if hb.damage >= 3 else &"hit", 0.9)
	_fx(&"hit-spark", global_position + Vector2(0, -14), (global_position - hb.global_position).angle())   # the way the sparks fly
	VFX.flash_through_stops = true   # the freeze shows her, not a red shape
	VFX.flash(sprite, Color(1.0, 0.35, 0.3), 0.1)
	VFX.flash_through_stops = false
	VFX.hitstop(0.08)
	VFX.shake(3.0, 0.2)


## Knocked back and unable to act for a moment.
func _stagger(hb: Hitbox) -> void:
	_knock = (global_position - hb.global_position).normalized() * hb.knockback * 1.3
	if _knock == Vector2.ZERO:
		_knock = -facing * hb.knockback
	state = State.HURT
	_t = hurt_time
	sprite.modulate = Color.WHITE
	_play(&"hurt", true)


func _state_hurt(delta: float) -> void:
	_t -= delta
	velocity = _knock
	_knock = _knock.move_toward(Vector2.ZERO, 900.0 * delta)
	move_and_slide()
	if _t <= 0.0:
		state = State.MOVE


func _on_died() -> void:
	elements.cancel()
	elements.stop_spray()
	state = State.DEAD
	velocity = Vector2.ZERO
	_play(&"death", true)


func _interact() -> void:
	var found: Array[Node] = []
	found.append_array(interact_probe.get_overlapping_bodies())
	found.append_array(interact_probe.get_overlapping_areas())
	for n in found:
		var target: Node = n
		while target and not target.has_method(&"interact"):
			target = target.get_parent() if target.get_parent() is Node2D else null
		if target:
			target.interact(self)
			return


# --- animation ----------------------------------------------------------------

func _snap8(v: Vector2) -> Vector2:
	return Vector2.from_angle(snappedf(v.angle(), PI / 4.0))


func _has_action(action: StringName) -> bool:
	return sprite.sprite_frames.has_animation(StringName(String(action) + "_south"))


func _play(action: StringName, restart := false) -> void:
	action = arts.pose(action)
	var heading := wrapi(roundi(facing.angle() / (PI / 4.0)), 0, 8)
	var name := _pick(action, heading)
	if name == &"":
		name = _pick(&"idle", heading)
	if name == &"" or (sprite.animation == name and not restart):
		return
	if name.begins_with("cast_"):
		sprite.speed_scale = 1.0
		sprite.stop()
	sprite.play(name)


func _pick(action: StringName, heading: int) -> StringName:
	# exact, then neighbours outward (so a clip with fewer directions still works)
	for off in [0, 1, -1, 2, -2, 3, -3, 4]:
		var n := StringName(String(action) + "_" + String(DIRS[wrapi(heading + off, 0, 8)]))
		if sprite.sprite_frames.has_animation(n):
			return n
	return &""


func _fx(effect: StringName, pos: Vector2, rot: float) -> void:
	VFX.spawn(effect, pos, rot)


# --- input buffer --------------------------------------------------------------

const BUFFER_TIME := 0.15          ## 9 frames: inputs pressed this early still count
const BUFFERED: Array[StringName] = [&"attack", &"dash", &"kick"]

var _buffer: Dictionary = {}


func _tick_combat(delta: float) -> void:
	# While the element hold is down its buttons mean elements, not blows or dodges.
	var element_hold := elements.active() and Input.is_action_pressed(&"element_hold")
	for a in BUFFERED:
		if GameState.action_just_pressed(a) and not element_hold:
			_buffer[a] = BUFFER_TIME
		elif _buffer.has(a):
			_buffer[a] -= delta
			if _buffer[a] <= 0.0:
				_buffer.erase(a)


func _buffered(action: StringName) -> bool:
	return _buffer.has(action)


func _take(action: StringName) -> void:
	_buffer.erase(action)


# --- casting (element_magic.gd) --------------------------------------------------
# Poses never lock Kiana: they show while she stands still, walking plays her walk
# cycle over them, and a dodge ends them. While the hold is down she shows the charge
# loop; a spray holds the thrust. Frame rates: arena_hero.gd.

const SPRAY_SPEED := 0.45          ## of normal speed while a spray is held

var _cast_frames := 0
var _pose := &""
var _pose_left := 0.0
var _was_charging := false


## A big spell: `frames` standing still, open to hits.
func begin_cast(frames: int) -> void:
	state = State.CAST
	_cast_frames = frames
	_t = 0.0
	velocity = Vector2.ZERO
	_play(_stand_action())


func _state_cast(delta: float) -> void:
	_t += delta
	velocity = Vector2.ZERO
	_play(_stand_action())
	if _t >= _cast_frames * F:
		state = State.MOVE


## Plays a casting pose (cast_raise, cast_queue, cast_forward, cast_area, self_shock)
## for its own length. Missing animations are skipped.
func cast_pose(action: StringName) -> void:
	if not _has_action(action):
		return
	var frames := sprite.sprite_frames
	var anim := StringName(String(action) + "_south")
	_pose = action
	_pose_left = frames.get_frame_count(anim) / frames.get_animation_speed(anim)
	# A stagger shows at once (the knockback slides her); other poses wait until she stands.
	if state == State.HURT or (state in [State.MOVE, State.CAST] and get_real_velocity().length() < 10.0):
		_play(action, true)


## What she shows standing still: a pose still playing, the spray hold, the charge
## loop while the element hold is down, or idle.
func _stand_action() -> StringName:
	if _pose_left > 0.0 and not (_pose == &"cast_forward" and _pose_left < 0.13 and elements.spraying()):
		return _pose   # a spray holds the thrust instead of letting her draw the hand back
	if elements.spraying() and _has_action(&"cast_hold"):
		return &"cast_hold"
	if ElementMagic.holding and elements.active() and _has_action(&"cast_charge"):
		return &"cast_charge"
	return &"idle"


func _toast(text: String) -> void:
	var hud := get_tree().get_first_node_in_group(&"hud")
	if hud and hud.has_method(&"toast"):
		hud.toast(text)
