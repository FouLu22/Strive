extends Node2D
## Arena combat uses the hero's existing states and buffer. The sprite, contact
## test, cancel window and gear all read this same normalized attack clock.
const FIELD := preload("res://scripts/items/mayhem_field.gd")
const FX := preload("res://scripts/vfx/mayhem_fx.gd")
const PART := preload("res://scripts/vfx/directional_part.gd")
const NAMES := {"F":"fire","I":"ice","L":"lightning","E":"earth","W":"water"}
# Per-strike frames, damage, world reach, cone dot threshold, lunge.
const MOVES := {
	"F":[[26,3,48,0.28,56],[28,3,50,0.16,42],[34,5,52,0.65,76]],
	"I":[[20,2,59,0.93,58],[22,2,62,0.93,68],[28,3,54,0.16,34]],
	"L":[[15,1,34,0.42,88],[15,1,34,0.42,88],[17,2,37,0.25,74],[22,2,38,0.36,134]],
	"E":[[33,3,46,0.22,40],[34,3,46,0.54,44],[39,4,48,0.35,55]],
	"W":[[22,2,230,1.0,0],[22,2,230,1.0,0],[27,3,230,1.0,0]],
}
const SPECIAL := {
	"F":[39,7,112,0.75,0], "I":[31,5,158,0.88,166], "L":[25,5,86,0.6,0],
	"E":[45,6,78,-1.0,0], "W":[35,5,230,1.0,0],
}
const CHARGE := {"F":0.55,"I":0.45,"L":0.32,"E":0.62,"W":0.46}
const BLADE := preload("res://scripts/player/conjured_blade.gd")
## All five weapons fight on their own. In frames: when the blow lands, when the next
## attack or a step away may follow, and how far she glides (world units). Hits arrive sooner than the held weapons'
## 45% contact, but the time from one attack to the next is the same, so damage per second is unchanged.
const FLOW := {
	"F":{"strike1":[6,19,8.0],"strike2":[8,20,8.0],"strike3":[14,30,13.0],"dash_strike":[5,17,6.0],"release":[17,34,5.0]},
	"I":{"strike1":[5,15,7.0],"strike2":[6,16,8.0],"strike3":[10,28,6.0],"dash_strike":[5,14,8.0],"release":[13,27,16.0]},
	"L":{"strike1":[3,11,10.0],"strike2":[3,11,10.0],"strike3":[4,12,9.0],"strike4":[8,22,18.0],"dash_strike":[3,10,10.0],"release":[6,22,0.0]},
	"E":{"strike1":[11,24,8.0],"strike2":[12,25,8.0],"strike3":[17,39,12.0],"dash_strike":[8,22,8.0],"release":[20,40,3.0]},
	"W":{"strike1":[7,16,0.0],"strike2":[7,16,0.0],"strike3":[9,27,0.0],"dash_strike":[5,15,0.0],"release":[14,31,0.0]},
}
## A press during a dodge: the first strike's damage, thrown straight ahead. The hammer's is one less, because
## otherwise dodging and thrusting in turn would beat its own slow combo.
const DASH_STRIKE := {"F":[24,3,56,0.80,0],"I":[19,2,64,0.93,0],"L":[14,1,44,0.60,0],"E":[31,2,52,0.60,0],"W":[20,2,230,1.0,0]}
const GLIDE := {"F":14.0,"I":8.0,"L":18.0,"E":12.0,"W":0.0}     ## extra step toward an enemy just out of reach
const SPACING := {"F":20.0,"I":32.0,"L":15.0,"E":20.0,"W":0.0}  ## and never closer than this
## Which way a blade sweeps past her enemies, so it cuts each as it passes. Anything else strikes all at once.
const SWEEPS := {"Fstrike1":1.0,"Fstrike2":-1.0,"Istrike3":1.0,"Lstrike1":-1.0,"Lstrike2":1.0,"Estrike1":-1.0}
const WEIGHT := {"F":1.0,"I":0.8,"L":0.5,"E":1.3,"W":0.8}       ## of each hit-stop
const PITCH := {"F":1.0,"I":1.13,"L":1.44,"E":0.8,"W":1.0}
const ASSIST := [0.75, 0.75, 1.05]   ## how far (radians) each strike may turn toward an enemy
const OPEN := 0.4            ## seconds the combo stays open
const STOP := [0.035, 0.045, 0.080]   ## hit-stop per strike, at a tenth of normal speed
const SUMMON := 0.18
const TURN := 0.1             ## seconds the drawn turn lasts
var weapon := ""
var previous := ""
var phase := "idle"
var progress := 0.0
var stage := 0
var aim := Vector2.DOWN
var duration := 0.0
var perfect_left := 0.0
var switches := 0
var strikes := 0
var last_attack_seconds := 0.0
var last_switch_seconds := 0.0
var _switch_wait := 0.0
var _timing := 0.0
var _perfect_lock := 0.0
var _combo_left := 0.0
var _last_heading := Vector2.ZERO
var _turned_from := Vector2.ZERO
var _travel := 0.0
var _charge_travel := 0.0
var _transition := ""
var _settle := 0.0             ## how long her last strike pose stays before she stands
var _transition_left := 0.0
var _motion := 0.0
var _ran := false              ## she was running, so she has more to brake
var _bonus := 0
var _move: Array
var _held := false
var _pending := ""
var _pending_release := false
var _queued := false          ## one press during a swing is always remembered
var _dash_queued := false
var _carry := Vector2.ZERO    ## the speed she came in with
var _step := 0.0
var _clip := ""
var _stop_wait := 0.0
var blade: Node2D
@onready var hero := get_parent() as CharacterBody2D


func _ready() -> void:
	blade = BLADE.new()
	blade.rack = self
	blade.hero = hero
	hero.add_child.call_deferred(blade)


func _elapsed() -> float:
	return progress * duration * 60.0


## May she leave this swing for a spell or another weapon yet?
func _loose_now() -> bool:
	return _elapsed() >= FLOW[weapon][_clip][0] + 2 if _clip != "" else true


## The tick on which the current attack lands.
func contact_tick() -> int:
	return FLOW[weapon][_clip][0] if _clip != "" else 0


## The drawn frame of a weapon clip on which it lands, or -1. `name` is like "arsenal_fire_strike1".
static func contact_frame(name: String, count: int) -> int:
	for id in FLOW:
		var clip := name.trim_prefix("arsenal_%s_" % NAMES[id])
		if FLOW[id].has(clip):
			var move: Array = SPECIAL[id] if clip == "release" else DASH_STRIKE[id] if clip == "dash_strike" else MOVES[id][int(clip.right(1)) - 1]
			return roundi((count - 1) * float(FLOW[id][clip][0]) / float(move[0]))
	return -1


## Her leading palm in world space. Sockets are stored in cell pixels; arena_gear.gd converts them.
func hand_at(other := false) -> Vector2:
	const GEAR := preload("res://scripts/player/arena_gear.gd")
	var tex: Texture2D = hero.sprite.sprite_frames.get_frame_texture(hero.sprite.animation, hero.sprite.frame)
	var action: String = tex.get_meta(&"gear", "") if tex else ""
	if other:
		action += "_off"
	if GEAR.sockets.has(action):
		return hero.global_position + GEAR.grip(action, tex.get_meta(&"row"), tex.get_meta(&"column"))
	return hero.global_position + Vector2(0, -20)


func pose(action: StringName) -> StringName:
	if weapon != "":
		var clip := StringName("arsenal_%s_%s" % [NAMES[weapon], action])
		if hero._has_action(clip):
			return clip
	return action


func _notification(what: int) -> void:
	if what in [NOTIFICATION_PAUSED, NOTIFICATION_APPLICATION_FOCUS_OUT]:
		_held = false
		_pending_release = false


func tick(delta: float) -> void:
	if hero.state != hero.State.DASH:   # a dodge never costs her the combo
		_combo_left = maxf(0, _combo_left - delta)
	_stop_wait = maxf(0, _stop_wait - delta)
	if hero.state != hero.State.DASH:
		_dash_queued = false
	_timing = maxf(0, _timing - delta)
	_perfect_lock = maxf(0, _perfect_lock - delta)
	perfect_left = maxf(0, perfect_left - delta)
	if _pending_release or phase in ["summon","dismiss"]:
		_switch_wait += delta
	if hero.state in [hero.State.ATTACK, hero.State.CHARGE_SPIN]:
		return
	if phase in ["attack","special","charge"]:
		_finish()
	if hero.state != hero.State.MOVE:
		if hero.state in [hero.State.HURT, hero.State.DEAD, hero.State.LOCKED]:
			if ElementMagic.holding:
				hero.elements.cancel()
			perfect_left = 0.0
			_combo_left = 0.0
		_travel = 0
		_transition_left = 0
		_timing = 0.0
	if phase in ["summon","dismiss"]:
		progress = minf(1, progress + delta / SUMMON)
		if progress >= 1.0 or hero.state != hero.State.MOVE:
			last_switch_seconds = _switch_wait
			_switch_wait = 0.0
			phase = "idle"
			previous = ""
	aim = hero.facing


## Ground covered by one cycle of the drawn stride.
func walk_length() -> float:
	return 36.0


## Her walking speed against the usual one.
func walk_pace() -> float:
	return 1.0


func run_length() -> float:
	return 48.0


func braced() -> bool:
	return weapon == "E" and phase in ["attack", "special"] and progress >= 0.15 and progress <= 0.46


func locomotion(delta: float, dir: Vector2) -> void:
	var moving := dir.length() > 0.1
	var clip: StringName = hero._stand_action()
	if moving:
		var moved: bool = _travel > 0 or (_transition_left > 0 and _transition.ends_with("stop"))   # still braking counts: a stick flicked across lets go for a moment
		if moved and absf(_last_heading.angle_to(hero.facing)) > PI * 0.42:
			_transition = "run_turn" if hero.running else "turn"
			_transition_left = TURN
			_turned_from = _last_heading
			_motion = 0.0  # the stride picks up where the drawn turn or start leaves it
		elif _travel == 0:
			_transition = "run_start" if hero.running else "start"
			_transition_left = 0.085
			_motion = 0.0
		_last_heading = hero.facing
		_travel += delta
		_motion += hero.get_position_delta().length()
		clip = &"run" if hero.running else &"walk"
		_ran = hero.running
		if hero.running and _travel > 0.28 and hero._has_action(&"sprint"):
			clip = &"sprint"
	elif _travel > 0:
		_transition = "run_stop" if _ran else "stop"
		_transition_left = 0.12
		_travel = 0.0
	_transition_left = maxf(0, _transition_left - delta)
	if phase == "summon" and not moving:
		hero._play(pose(&"summon"))
		_frame(progress * 0.6)   # up to the call; her hand comes down after the switch, while she stands
		return
	if _transition_left > 0 and hero._has_action(_transition) and (moving or clip == &"idle"):
		clip = _transition
	# Standing still after a dodge she rides out the slide and rises before she idles.
	var shown: String = hero.sprite.animation
	if clip in [&"idle", &"stop", &"run_stop"] and shown.begins_with("dash_") and (not shown.begins_with("dash_end_") or hero.sprite.is_playing()):
		clip = &"dash_end"
		_transition_left = 0.0
	hero.sprite.speed_scale = 1.0
	_settle = maxf(0, _settle - delta)
	if clip == &"idle" and _settle > 0 and shown.contains("_strike") and aim == hero.facing:
		return   # the next hit may start any moment: no flicker of standing still in between
	if clip == &"idle" and weapon != "" and shown.contains("_summon_") and aim == hero.facing and hero.sprite.frame < hero.sprite.sprite_frames.get_frame_count(shown) - 1:
		hero.sprite.play()
		return
	if clip in [&"turn", &"run_turn"]:
		_turn_through(clip)
		return
	hero._play(clip)
	if clip in [&"walk",&"run",&"sprint"]:
		_frame(fposmod(_motion / (run_length() if hero.running else walk_length()), 1.0))
	aim = hero.facing


## She comes round through the directions in between, a few ticks each, instead of flipping over.
## A full about-turn passes her face, not her back,
## and from up to down the side where her scarf stays put. Only the drawing turns late: she already moves and aims the new way.
func _turn_through(clip: StringName) -> void:
	var t := 1.0 - _transition_left / TURN
	var facing: Vector2 = hero.facing
	var swing := _turned_from.angle_to(facing)
	if absf(swing) > PI * 0.8:
		var halfway := _turned_from.rotated(swing * 0.5)
		if halfway.y < -0.1 or (absf(halfway.y) < 0.1 and halfway.x < 0.0):
			swing -= signf(swing) * TAU
	if t < 0.4:
		var early := t < 0.2 or absf(swing) < PI * 0.6
		var wide := absf(swing) > PI * 0.8
		hero.facing = _turned_from.rotated(swing * ((0.5 if wide else 0.4) if early else 0.72))
	hero._play(clip)
	hero.facing = facing
	_frame(t)
	aim = facing


func _frame(t: float) -> void:
	var sprite: AnimatedSprite2D = hero.sprite
	sprite.pause()
	var n := sprite.sprite_frames.get_frame_count(sprite.animation)
	sprite.frame = mini(n - 1, floori(n * t))


func conjure(key: String) -> bool:
	if key != "" and not NAMES.has(key):
		hero._toast("Conjure with one element")
		Audio.sfx(&"ui_error")
		return false
	if key == weapon:
		if key != "":
			hero._toast("Already conjured")
		return true
	if hero.state not in [hero.State.MOVE,hero.State.CHARGE_SPIN,hero.State.ATTACK]:
		return false
	if phase in ["attack","special"] and not _loose_now():
		_pending = key
		_pending_release = true
		return true
	var walked := _travel if hero.state == hero.State.MOVE and phase in ["idle", "summon", "dismiss"] else 0.0
	_finish()
	_travel = walked   # her stride goes on; she doesn't set off anew
	if key == "":
		blade.let_go()
	hero.state = hero.State.MOVE
	hero.elements.stop_spray()
	hero._pose_left = 0.0
	hero._buffer.clear()
	previous = weapon
	weapon = key
	switches += 1
	phase = "dismiss" if key == "" else "summon"
	progress = 0
	stage = 0
	_combo_left = 0
	perfect_left = 0
	if previous != "" and weapon != "" and _timing > 0 and _perfect_lock <= 0:
		perfect_left = 1.25
		_perfect_lock = 1.5
		Audio.sfx(&"perfect_dodge")
		hero._toast("Perfect switch")
	_timing = 0
	aim = hero.facing
	if weapon != "":
		hero._play(pose(&"summon"), true)
		blade.begin(weapon, "summon", aim)
		Audio.sfx(FX.CAST[ElementSpells.dominant(weapon)], 1.18, -6.0)
	else:
		hero._play(&"idle", true)
		Audio.sfx(&"ui_move", 0.78)
	return true


func _finish() -> void:
	phase = "idle"
	_settle = 0.05
	progress = 0
	_held = false
	_pending_release = false
	hero.sprite.speed_scale = 1
	hero.combo = 0
	hero._spinning = false
	hero.velocity = Vector2.ZERO
	_travel = 0
	_transition_left = 0
	_queued = false
	_clip = ""
	if blade and blade.move != "summon":
		blade.let_go()


## A press during the dodge becomes a thrust the moment her protection ends.
func dash_link(frame: float) -> bool:
	if weapon == "" or Input.is_action_pressed(&"element_hold"):
		return false
	_dash_queued = _dash_queued or hero._buffered(&"attack")
	if not _dash_queued or frame < hero.DODGE.start + hero.DODGE.iframes:
		return false
	_dash_queued = false
	hero._take(&"attack")
	attack(false, -1, true)
	return true


func attack(special := false, forced_stage := -1, from_dash := false) -> void:
	if weapon.is_empty():
		hero._toast("Queue one element and use Imbue")
		return
	var steps: Array = MOVES[weapon]
	stage = (stage + 1) % steps.size() if _combo_left > 0 and not special else 0
	if forced_stage >= 0:
		stage = clampi(forced_stage, 0, steps.size() - 1)
	if from_dash:
		stage = maxi(0, stage - 1) if _combo_left > 0 and stage > 0 else 0   # the thrust takes the opener's place, not the combo's
	_combo_left = 0
	_move = SPECIAL[weapon] if special else DASH_STRIKE[weapon] if from_dash else steps[stage]
	_queued = false
	_carry = hero.velocity
	duration = float(_move[0]) / 60.0
	last_attack_seconds = duration
	if phase == "summon":
		last_switch_seconds = _switch_wait
		_switch_wait = 0.0
	progress = 0
	_held = GameState.action_pressed(&"attack") and not special
	_bonus = 1 if perfect_left > 0 else 0
	perfect_left = 0
	if phase != "charge":
		var stick: Vector2 = hero._input_dir()
		var heading: Vector2 = hero.elements._aim()
		if stick.length() > 0.1 and hero.elements.explicit_aim().is_zero_approx() and not hero.elements.has_meta(&"lab_aim"):
			heading = stick
		aim = hero._snap8(heading)
	hero.facing = aim
	_direct("release" if special else "dash_strike" if from_dash else "strike%d" % (stage + 1), special)
	hero.running = false
	hero.state = hero.State.ATTACK
	hero.combo = stage + 1
	hero._spinning = special
	hero._t = 0.0
	hero.velocity = Vector2.ZERO
	phase = "special" if special else "attack"
	hero._play(pose(StringName(_clip)), true)
	_frame(0.0)
	if weapon == "W":
		Audio.sfx(&"bow_draw", 1.25)


## Turn a little toward the enemy she means, decide how far she steps, and send the weapon.
func _direct(clip: String, special: bool) -> void:
	_clip = clip
	# Holding a direction steps in. Standing still she mostly keeps her ground.
	var pressing: bool = hero._input_dir().length() > 0.1 or clip == "dash_strike"
	_step = FLOW[weapon][clip][2] * (1.0 if pressing else 0.5)
	var target: Node2D = null
	if not hero.elements.has_meta(&"lab_aim") and hero.elements.explicit_aim().is_zero_approx():
		target = _seek(ASSIST[2] if clip == "dash_strike" else 0.4 if special or weapon == "W" else ASSIST[mini(stage, 2)])
	if target:
		var gap := target.global_position - global_position
		aim = gap.normalized()
		hero.facing = hero._snap8(aim)
		_step = clampf(gap.length() - SPACING[weapon], 0.0, _step + (GLIDE[weapon] if pressing else 0.0))
	var heavy: bool = special or (clip != "dash_strike" and stage == MOVES[weapon].size() - 1)
	blade.begin(weapon, clip, aim, {
		"clip":clip, "special":special, "heavy":heavy, "power":int(_move[1]) + _bonus, "reach":float(_move[2]),
		"cone":float(_move[3]), "seen":{}, "sent":false, "landed":false,
	})


## The nearest enemy within this strike's arc and a step's reach.
func _seek(arc: float) -> Node2D:
	var best: Node2D = null
	var least := INF
	for foe in ElementCaster.foes(get_tree()):
		var gap := foe.global_position - global_position
		var off := absf(aim.angle_to(gap)) if gap.length() > 1 else 0.0
		if gap.length() > float(_move[2]) + GLIDE[weapon] + 6.0 or off > arc:
			continue
		var cost := gap.length() + off * 24.0
		if cost < least and FIELD.clear_path(hero, global_position, foe.global_position):
			least = cost
			best = foe
	return best


## Called by the weapon as it moves. It cuts each enemy as it passes them, and everything still in reach at the end.
func sweep(weapon_node: Node2D, last: bool) -> void:
	var s: Dictionary = weapon_node.swing
	var live: Array = BLADE.LIVE[weapon_node.key][s.clip]
	var at: float = weapon_node.frame
	if at < live[0]:
		return
	var element: String = weapon_node.key
	var from: Vector2 = weapon_node._anchor
	var toward: Vector2 = weapon_node.aim
	if not s.sent:
		s.sent = true
		strikes += 1
		hero.attacked.emit(&"conjured")
		if element == "W":
			s.done = true
			_loose(s, from, toward, weapon_node.muzzle())
			return
		Audio.sfx(&"sword_swing_heavy" if s.heavy or element == "E" else &"sword_swing",
			PITCH[element] * {"strike1":1.0,"strike2":1.1,"strike3":0.88,"strike4":0.88}.get(s.clip, 1.2))
		if s.special:
			preload("res://scripts/player/conjured_wave.gd").launch(hero, from, toward, element, s.power)
			weapon_node.swing = s
			return
		ElementCaster.zone(hero, from, s.reach, toward, s.cone)
		ElementCaster.posts(hero, element, from, s.reach, {}, toward, s.cone)
	if s.special or s.get("done", false):
		return
	var over: bool = last or at >= live[1]
	var side: float = SWEEPS.get(element + s.clip, 0.0)
	var hit := ElementHit.new(element, true)
	hit.heavy = s.heavy
	if s.heavy and element == "F":
		hit.knockback = 150.0
	for foe in ElementCaster.foes(get_tree()):
		var id := foe.get_instance_id()
		var gap := foe.global_position - from
		if s.seen.has(id) or gap.length() > s.reach + 5.0 or gap.dot(toward) < -2:
			continue
		if gap.length() > 12 and gap.normalized().dot(toward) < s.cone:
			continue
		if not over and side != 0.0 and side * (wrapf(weapon_node.turn(), -PI, PI) - toward.angle_to(gap)) < 0.0:
			continue
		if not FIELD.clear_path(hero, from, foe.global_position):
			continue
		s.seen[id] = true
		_cut(hit, foe, s)
	if over:
		s.done = true
		if s.landed and s.heavy:
			VFX.shake(1.35, 0.11)
			var point: Vector2 = from + toward * float(s.reach) * 0.65
			if FIELD.clear_path(hero, from, point):
				PART.play(hero.get_parent(), point, element, "sword", PART.resolve(element, "sword", toward, "finisher"))
				if element == "F":
					FIELD.place(hero, point, "fire", 18.0)


func _cut(hit: ElementHit, foe: Enemy, s: Dictionary) -> void:
	var hp := foe.hp
	# This strike sets its own short stop. A crowd shares one, so sweeping through a group does not stutter.
	VFX.stops_muted = true
	hit.strike(foe, s.power, hero)
	VFX.stops_muted = false
	if not (foe.hp < hp or foe.is_in_group(&"practice_dummy")):
		return
	s.landed = true
	_timing = 0.38
	foe.settle_until = Engine.get_physics_frames() + 240   # as long as its burn can last
	var fell := foe.hp <= 0
	if _stop_wait <= 0.0 or fell:
		_stop_wait = 0.2
		VFX.hitstop(STOP[2 if s.heavy else mini(stage, 1)] * WEIGHT[hit.key] + (0.03 if fell else 0.0), 0.1)
	if not fell:
		VFX.jolt(foe.sprite, 1.5 if s.heavy else 1.0)


## She keeps the speed she had, eases into one step and comes to rest.
func _glide(delta: float) -> void:
	_carry *= exp(-13.0 * delta)
	var ends := float(FLOW[weapon][_clip][0]) + 4.0
	var u := (_elapsed() - 1.0) / (ends - 1.0)
	hero.velocity = _carry
	if u > 0.0 and u < 1.0:
		hero.velocity += aim * _step * 6.0*u*(1.0-u) / ((ends - 1.0) / 60.0)


## One step of an attack whose weapon fights on its own. She may dodge out at any time: a launched weapon still lands.
func _flow(delta: float) -> void:
	hero._t += delta
	progress = minf(1, hero._t / duration)
	_frame(progress)
	_glide(delta)
	if weapon == "L" and phase == "special" and progress >= 0.23 and progress <= 0.69:
		hero.velocity = aim * 430.0      # Thunderstep: she goes with them
	hero.move_and_slide()
	if hero._buffered(&"dash"):
		hero._take(&"dash")
		_combo_left = OPEN
		_finish()
		hero._start_dash(hero._input_dir())
		return
	if _elapsed() >= 3.0 and hero._buffered(&"attack"):
		hero._take(&"attack")
		_queued = true
	if _loose_now() and _pending_release:
		conjure(_pending)
		return
	var free: bool = _elapsed() >= FLOW[weapon][_clip][1]
	if phase == "attack" and _queued and (progress >= 1 or (free and stage < MOVES[weapon].size() - 1)):
		_combo_left = OPEN
		attack()
	elif progress >= 1 and _held:
		charge()
	elif progress >= 1 or (free and not _held and hero._input_dir().length() > 0.1):
		_combo_left = OPEN if phase == "attack" else 0.0
		blade.rest(0.22 if phase == "attack" else 0.0)
		_finish()
		hero.state = hero.State.MOVE


func charge() -> void:
	if weapon == "":
		return
	_clip = ""
	blade.begin(weapon, "charge", aim)
	phase = "charge"
	progress = 0
	hero.state = hero.State.CHARGE_SPIN
	hero._charge = 0
	hero._charged = false
	hero._play(pose(&"charge"), true)
	Audio.sfx(&"bow_draw" if weapon == "W" else &"sword_charge")


func _charge_step(delta: float) -> void:
	var dir: Vector2 = hero._input_dir()
	if hero._buffered(&"dash"):
		hero._take(&"dash")
		_finish()
		hero._start_dash(dir)
		return
	if not GameState.action_pressed(&"attack"):
		if progress >= 1:
			attack(true)
		else:
			_finish()
			hero.state = hero.State.MOVE
		return
	hero._charge += delta
	progress = minf(1, hero._charge / CHARGE[weapon])
	if dir.length() > 0.1 and hero.elements.explicit_aim().is_zero_approx():
		blade.aim = aim
	if progress >= 1 and not hero._charged:
		hero._charged = true
		Audio.sfx(&"charge_ready")
	hero.velocity = hero._strafe_velocity(dir) * hero.elements.support.speed_scale()
	hero.move_and_slide()
	var dist := hero.get_position_delta()
	if dist.is_zero_approx():
		hero._play(pose(&"charge"))
		_frame(progress)
	else:
		_charge_travel += dist.length() * (-1 if dist.dot(aim) < 0 else 1)
		hero._play(pose(&"charge_walk"))
		_frame(fposmod(_charge_travel / 36.0, 1.0))


func step(delta: float) -> void:
	var down := Input.is_action_pressed(&"element_hold")
	if down or ElementMagic.holding:
		_held = false
		hero._buffer.clear()
		if phase == "charge" or _loose_now():
			_finish()
			hero.state = hero.State.MOVE
			hero.elements.handle_input()
			return
		if down:
			hero.elements.handle_input()
			if hero.state != hero.State.ATTACK:
				return
	if phase == "charge":
		_charge_step(delta)
		return
	if not GameState.action_pressed(&"attack"):
		_held = false
	_flow(delta)


func _loose(s: Dictionary, from: Vector2, toward: Vector2, tip: Vector2) -> void:
	var hit := ElementHit.new("W", true)
	hit.heavy = s.heavy
	var arrow := Arrow.new()
	arrow.shooter = hero
	arrow.direction = toward
	arrow.damage = s.power
	arrow.position = hero.get_parent().to_local(from) + Vector2.UP * 8
	arrow.collision_mask = 1 | 32
	arrow.pierce_left = 2 if s.clip == "strike3" else 0
	arrow.infusion = hit
	hero.get_parent().add_child(arrow)
	arrow.source = hero
	# Start at the drawn arrow tip, preserving the underlying short-range sweep.
	var row := wrapi(roundi(toward.angle() * 4.0 / PI), 0, 8)
	arrow.align_release(tip - Arrow.RELEASE[row])
	arrow.landed.connect(_splash.bind(arrow, s.special))
	preload("res://scripts/items/mayhem_weapon.gd").loose(arrow)
	Audio.sfx(&"arrow_shoot")


func _splash(target: Area2D, arrow: Arrow, special: bool) -> void:
	_timing = 0.38
	preload("res://scripts/vfx/weapon_aura.gd").arrow_hit(arrow, arrow.global_position, false)
	if special:
		preload("res://scripts/player/conjured_wave.gd").launch(hero, arrow.global_position,
			arrow.direction, "W", 3, target.get_parent().get_instance_id())
