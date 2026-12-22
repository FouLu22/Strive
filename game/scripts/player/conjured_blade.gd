extends Node2D
## A weapon that fights by itself. The mage only gestures: the weapon burns into shape beside her, swings
## along the same arc, hovers while the combo is open and comes apart into embers.
## All distances are world units, so neither her sprite size nor the screen density matters here.
## ConjuredArsenal owns the rules (damage, reach, timing). This node owns where the weapon is and what it touches.
const PAGES := {"F": "fire"}
const FORM := preload("res://assets/vfx/shaders/conjured_form.gdshader")
const TRAIL := preload("res://assets/vfx/shaders/conjured_trail.gdshader")
const TONES := {"F": ["a8233a", "ee4a22", "ff9430", "ffd85a", "fffbdc"]}
const LENGTH := {"F": 46.0}
const FLAT := Vector2(1, 0.9)        ## the ground is seen at a slight angle
const STEPS := 4                     ## trail samples per frame
const TAIL := 11.0                   ## frames of trail

## Each key: frame, turn from her aim (radians, + is her right), distance of the grip, height of the grip,
## and rise (1 points up, -1 points down, 0 lies along the turn).
const MOTION := {
	"strike1": [[0,-1.2,13,14,0], [3,-1.85,13,12,0], [5,-0.95,12,10,0], [6,-0.1,12,9,0], [8,1.05,12,9,0], [11,1.7,13,11,0], [19,2.0,16,15,0], [26,2.05,17,17,0]],
	"strike2": [[0,1.9,14,14,0], [4,2.3,13,12,0], [6.5,1.15,12,10,0], [8,0.0,12,9,0], [10,-1.35,12,10,0], [13,-2.6,14,11,0], [20,-3.6,17,15,0], [28,-3.85,17,17,0]],
	"strike3": [[0,-0.4,12,20,0.3], [6,-0.3,7,40,0.95], [10.5,-0.2,2,46,1.06], [12.7,-0.1,9,31,0.62], [14,0,13,10,0], [17,0,14,7,0], [25,0,14,7,0], [34,0.25,14,15,0]],
	"dash_strike": [[0,0,-12,15,0], [2,0,-18,14,0], [4,0,4,11,0], [5,0,14,10,0], [8,0,19,10,0], [14,0,18,11,0], [24,0.15,15,15,0]],
	"release": [[0,0,10,40,1], [8,0,8,50,1.05], [12.5,0,20,60,-0.4], [15,0,27,54,-1], [17.5,0,29,38,-1], [29,0,29,37,-1], [39,0,28,40,-1]],
	"charge": [[0,0.9,14,20,0.5], [12,0.5,11,37,1], [30,0.4,10,39,1], [60,0.4,10,39,1]],
	"summon": [[0,1.0,15,12,0.1], [9,1.35,18,17,0.55], [20,1.5,19,21,0.95], [32,1.5,19,22,1]],
}
## Frames in which it can hurt, and the frame from which it finishes the move without her.
const LIVE := {"strike1": [4,9,3], "strike2": [6,11,5], "strike3": [14,16,11], "dash_strike": [5,8,3], "release": [17,17,13]}

static var _books := {}
var rack: Node
var hero: Node2D
var key := ""
var move := ""
var frame := 0.0
var aim := Vector2.DOWN
var form := 0.0
var fade := 1.0
var tied := true             ## it goes where she goes
var swing := {}              ## the strike it is delivering: see ConjuredArsenal._swing
var _hover := 0.0
var _from: Array = []        ## the pose it was in when this move began
var _pose: Array = [0.0, 0.0, 10.0, 12.0, 0.0]
var _anchor := Vector2.ZERO
var _ribbon: Array = []      ## [age, tip, inner], and the way its wake opens for a thrust
var _embers: Array = []
var _clock := 0.0
var _dice := RandomNumberGenerator.new()   ## never the game's own randomness
var _steel := Node2D.new()
var _flame := Node2D.new()
var _sparks := Node2D.new()


static func book(id: String) -> Dictionary:
	if not _books.has(id):
		var path := "res://assets/rebirth/floating_%s" % PAGES[id]
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path + ".json"))
		data.page = load(path + ".png")
		_books[id] = data
	return _books[id]


static func floats(id: String) -> bool:
	return PAGES.has(id)


func _ready() -> void:
	top_level = true
	_dice.seed = 7
	for part in [_flame, _steel, _sparks]:
		part.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(part)
	var mat := ShaderMaterial.new()
	mat.shader = FORM
	_steel.material = mat
	mat = ShaderMaterial.new()
	mat.shader = TRAIL
	_flame.material = mat
	_steel.draw.connect(_draw_steel)
	_flame.draw.connect(_draw_flame)
	_sparks.draw.connect(_draw_sparks)
	hide()


func visible_now() -> bool:
	return fade < 1.0


## Begin a move. A weapon that is still there flows into it from wherever it is.
func begin(id: String, clip: String, toward: Vector2, strike := {}) -> void:
	if swing and frame <= LIVE.get(move, [0,0,0])[1] and frame >= LIVE.get(move, [0,0,99])[0]:
		rack.sweep(self, true)
	var present := key == id and fade < 0.6 and tied
	if present:
		var kept := _pose.duplicate()
		kept[1] = wrapf(kept[1] + aim.angle() - toward.angle(), -PI, PI)
		_from = kept
	else:
		_from = []
		form = 0.0
		_ribbon.clear()
	key = id
	move = clip
	aim = toward
	frame = 0.0
	fade = 0.0
	tied = true
	_hover = 0.0
	swing = strike
	_anchor = hero.global_position
	_pose = _at(0.0)
	_flame.material.set_shader_parameter(&"tones", PackedColorArray(TONES[id].map(func(c): return Color(c))))
	show()


## She stopped directing it: a launched weapon completes its strike where it is, any other comes apart.
func let_go() -> void:
	if not visible_now():
		return
	if swing and frame >= LIVE[move][2]:
		tied = false
	else:
		dissolve()


func dissolve() -> void:
	swing = {}
	if visible_now() and _hover >= 0.0:
		_hover = -1.0


## Stay beside her while the combo is still open.
func rest(seconds: float) -> void:
	if visible_now() and _hover == 0.0:
		_hover = maxf(seconds, 0.001)


func launched() -> bool:
	return LIVE.has(move) and frame >= LIVE[move][2]


## Turn of the weapon relative to her aim, for the strike that sweeps past each enemy in order.
func turn() -> float:
	return _pose[1]


func _at(f: float) -> Array:
	return pose_of(move, f, _from, aim)


static func pose_of(clip: String, f: float, from := [], toward := Vector2.ZERO) -> Array:
	var keys: Array = MOTION[clip]
	if clip == "summon" and ((toward.x > 0.1 and toward.y > -0.5) or (toward.x < -0.1 and toward.y < -0.1)):   # else it would rise across her face
		keys = keys.map(func(k): return [k[0], -k[1], k[2], k[3], k[4]])
	var first: Array = keys[0]
	if not from.is_empty():
		first = [0.0, from[1], from[2], from[3], from[4]]
		# come round the short way, unless that would swing it through her target
		var gap: float = keys[1][1] - first[1]
		first[1] += roundf(gap / TAU) * TAU
	if f >= keys[-1][0]:
		return [f, keys[-1][1], keys[-1][2], keys[-1][3], keys[-1][4]]
	var i := 1
	while i < keys.size() - 1 and f > keys[i][0]:
		i += 1
	var a: Array = first if i == 1 else keys[i-1]
	var b: Array = keys[i]
	var before: Array = a if i == 1 else (first if i == 2 else keys[i-2])
	var after: Array = keys[mini(i+1, keys.size()-1)]
	var span: float = b[0] - a[0]
	var u := clampf((f - a[0]) / span, 0, 1)
	var out := [f]
	for k in range(1, 5):
		# Slopes from the neighbours, flattened at every turning point, so it never overshoots or stops dead between keys.
		var s: float = (b[k] - a[k]) / span
		var s0: float = (a[k] - before[k]) / maxf(a[0] - before[0], 0.001) if a != before else 0.0
		var s1: float = (after[k] - b[k]) / maxf(after[0] - b[0], 0.001) if after != b else 0.0
		var m0 := 2.0*s*s0/(s+s0) if s*s0 > 0 else 0.0
		var m1 := 2.0*s*s1/(s+s1) if s*s1 > 0 else 0.0
		var u2 := u*u
		var u3 := u2*u
		out.append((2*u3-3*u2+1)*a[k] + (u3-2*u2+u)*span*m0 + (-2*u3+3*u2)*b[k] + (u3-u2)*span*m1)
	return out


## Grip position (from her feet) and heading of the weapon for a pose.
static func place(p: Array, toward: Vector2) -> Array:
	var base := toward.angle()
	var grip: Vector2 = Vector2.from_angle(base + p[1]*0.8) * p[2] * FLAT + Vector2.UP * p[3]
	var heading: float = base + p[1]
	var lift: float = p[4]
	if absf(lift) > 0.001:
		var side := -1.0 if toward.x < -0.1 else 1.0
		var pole := (-PI/2 - side*0.22) if lift > 0 else PI/2 - side*0.05
		heading += angle_difference(heading, pole) * absf(lift)
		if lift > 0:   # raised beside her, never across her face: her right when she looks at us, ahead of her otherwise
			var beside := -1.0 if toward.x < 0.1 and toward.y > -0.9 else 1.0
			grip.x += beside * 15.0 * minf(lift, 1.0) * (1.0 if absf(toward.x) < 0.8 else 0.6)
	if toward.y > 0.5 and absf(toward.x) < 0.5 and lift < 1.0:   # coming down toward us, it stays clear of her until it is below her chest
		grip.x -= 15.0 * maxf(0.0, clampf((float(p[3])-38.0)/12.0, 0, 1) - maxf(lift, 0.0))
	return [grip, heading]


func _physics_process(delta: float) -> void:
	if not visible_now() and _embers.is_empty() and _ribbon.is_empty():
		hide()
		return
	_clock += delta
	var step := delta * 60.0
	if visible_now():
		_advance(delta, step)
	for r in _ribbon:
		r[0] += step
	while not _ribbon.is_empty() and _ribbon[0][0] > TAIL:
		_ribbon.pop_front()
	for e in _embers:
		e[1] += e[2] * delta
		e[2] = e[2] * maxf(0, 1.0 - 3.0*delta) + Vector2.UP * 26.0 * delta
		e[3] -= delta
	_embers = _embers.filter(func(e): return e[3] > 0.0)
	_flame.queue_redraw()
	_steel.queue_redraw()
	_sparks.queue_redraw()


func _advance(delta: float, step: float) -> void:
	if not is_instance_valid(hero):
		queue_free()
		return
	if tied:
		_anchor = hero.global_position if _hover == 0.0 else _anchor.lerp(hero.global_position, 1.0 - exp(-14.0*delta))
	var last := frame
	var fast: bool = swing.size() > 0
	form = minf(1.0, form + delta / (0.055 if fast else 0.16))
	for i in STEPS:
		frame = last + step * (i+1) / STEPS
		_pose = _at(frame)
		if fast and frame >= LIVE[move][0] - (2.0 if move == "dash_strike" else 1.0) and frame <= LIVE[move][1] + 3.0:
			var spot := place(_pose, aim)
			var axis := Vector2.from_angle(spot[1])
			var at: Vector2 = _anchor + spot[0]
			if move == "dash_strike":
				_ribbon.append([step*(STEPS-1-i)/STEPS - step, at + axis*(LENGTH[key]+3), at + axis*20, axis.orthogonal()])
			else:
				_ribbon.append([step*(STEPS-1-i)/STEPS - step, at + axis*(LENGTH[key]+1), at + axis*20])
	if move == "charge":
		_pose[1] += sin(_clock*3.1) * 0.10
		_pose[3] += sin(_clock*4.3) * 1.3
	if fast:
		rack.sweep(self, false)
	if _hover > 0.0:
		_hover -= delta
		if _hover <= 0.0:
			_hover = -1.0
	elif _hover == 0.0 and (not tied or move == "summon") and frame >= (LIVE[move][1] + 5 if fast else 22):
		dissolve()
	if _hover < 0.0:
		fade = minf(1.0, fade + delta / 0.26)
	_shed(step)


func _shed(step: float) -> void:
	var spot := place(_pose, aim)
	var at: Vector2 = _anchor + spot[0]
	var axis := Vector2.from_angle(spot[1])
	var live: bool = swing.size() > 0 and frame >= LIVE[move][0] and frame <= LIVE[move][1] + 1
	var rate := 0.35
	if form < 1.0 or live:
		rate = 2.6
	elif _hover < 0.0:
		rate = 3.2
	rate *= step
	while rate > 0.0 and _embers.size() < 70:
		if _dice.randf() < rate:
			var along := _dice.randf_range(6, LENGTH[key]) if not live else _dice.randf_range(28, LENGTH[key])
			var push := axis.orthogonal() * _dice.randf_range(-14, 14)
			if live and move != "dash_strike":
				push += axis.orthogonal() * signf(_pose[1]) * 60.0
			elif _hover < 0.0:
				push += (_anchor + Vector2(0,-16) - at - axis*along) * 0.9     # it returns to her
			_embers.append([_dice.randi() % 3, at + axis*along + axis.orthogonal()*_dice.randf_range(-3,3), push, _dice.randf_range(0.2,0.5)])
		rate -= 1.0


## Where the hand that directs it is, in world space.
func _hand() -> Vector2:
	return rack.hand_at()


func _draw_steel() -> void:
	if not visible_now():
		return
	var spot := place(_pose, aim)
	var away: bool = (spot[0] as Vector2).y + 11.0 < -2.0 and Vector2.from_angle(spot[1]).y < 0.25 and absf(_pose[4]) < 0.5
	if _pose[4] < -0.5:   # standing in the ground: is that spot behind her?
		away = (spot[0] as Vector2).y + float(_pose[3]) < -3.0
	z_index = -1 if away else 1
	var data := book(key)
	var mat := _steel.material as ShaderMaterial
	var cell := _cell(data, spot[1], int(_clock*12))
	mat.set_shader_parameter(&"grip", Vector2(cell[0]-cell[4], cell[1]-cell[5]))
	mat.set_shader_parameter(&"axis", Vector2.from_angle(spot[1]))
	mat.set_shader_parameter(&"density", data.density)
	mat.set_shader_parameter(&"form", form)
	mat.set_shader_parameter(&"fade", fade)
	var glow := 1.0 if swing and frame >= LIVE[move][0] and frame <= LIVE[move][1] else 0.0
	if move == "charge" and hero._charged:
		glow = 0.6 + 0.6*sin(_clock*16.0)
	mat.set_shader_parameter(&"heat", glow)
	_stamp(_steel, data, cell, _anchor + spot[0])


static func _cell(data: Dictionary, heading: float, tick: int) -> Array:
	return data.cells[(tick % int(data.beats)) * int(data.turns) + posmod(roundi(heading * data.turns / TAU), int(data.turns))]


static func _stamp(c: CanvasItem, data: Dictionary, cell: Array, at: Vector2) -> void:
	var unit := 1.0 / float(data.density)
	var size := Vector2(cell[2], cell[3])
	var origin := at.snapped(Vector2.ONE * unit) + Vector2(cell[4], cell[5]) * unit
	c.draw_texture_rect_region(data.page, Rect2(origin, size*unit), Rect2(Vector2(cell[0], cell[1]), size))


## A still of the weapon beside her, for the inspector and the pose tools. `f` counts her drawn frames.
static func sketch(c: CanvasItem, id: String, clip: String, row: int, f: int, frames: int, seconds: float, feet := Vector2.ZERO) -> void:
	if not MOTION.has(clip):
		return
	var data := book(id)
	var spot := place(pose_of(clip, seconds*60.0*f/maxi(frames-1, 1), [], Vector2.from_angle(row*PI/4)), Vector2.from_angle(row*PI/4))
	_stamp(c, data, _cell(data, spot[1], f), feet + spot[0])


func _draw_flame() -> void:
	if _ribbon.size() < 2:
		return
	(_flame.material as ShaderMaterial).set_shader_parameter(&"beat", _clock*9.0)
	var white := PackedColorArray([Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE])
	for i in range(1, _ribbon.size()):
		var a: Array = _ribbon[i-1]
		var b: Array = _ribbon[i]
		var u := clampf(a[0]/TAIL, 0, 1)
		var v := clampf(b[0]/TAIL, 0, 1)
		if (a[1] as Vector2).distance_squared_to(b[1]) > 1600.0:
			continue
		if a.size() != b.size():
			continue
		if a.size() > 3:   # a thrust parts the air: a wake opens on both sides of the blade
			for side in [-1.0, 1.0]:
				var wide: Vector2 = a[3] * side * (3.0 + 15.0*sqrt(u))
				var tight: Vector2 = b[3] * side * (3.0 + 15.0*sqrt(v))
				_flame.draw_primitive(PackedVector2Array([a[1] + wide, b[1] + tight, b[1] + tight*0.35, a[1] + wide*0.35]), white,
					PackedVector2Array([Vector2(u,0), Vector2(v,0), Vector2(v,1), Vector2(u,1)]))
			continue
		_flame.draw_primitive(PackedVector2Array([a[1], b[1], b[2], a[2]]), white,
			PackedVector2Array([Vector2(u,0), Vector2(v,0), Vector2(v,1), Vector2(u,1)]))


func _draw_sparks() -> void:
	var tones: Array = TONES.get(key, TONES.F)
	for e in _embers:
		var hot: float = e[3]
		var size := 1.5 if hot > 0.3 else 1.0 if hot > 0.12 else 0.5
		_sparks.draw_rect(Rect2((e[1] as Vector2).snapped(Vector2.ONE*0.5), Vector2.ONE*size), Color(tones[clampi(int(hot*8)+e[0], 1, 4)]))
	if not visible_now() or not tied or _hover < 0.0 or not is_instance_valid(hero):
		return
	# A few sparks run from her palm to the grip: this is hers.
	var palm := _hand()
	var spot := place(_pose, aim)
	var grip: Vector2 = _anchor + spot[0] - Vector2.from_angle(spot[1])*9
	var bow := (grip - palm).orthogonal() * 0.22
	for i in 5:
		var t := fposmod(_clock*2.6 + i/5.0, 1.0)
		var at := palm.lerp(grip, t) + bow * sin(PI*t)
		_sparks.draw_rect(Rect2(at.snapped(Vector2.ONE*0.5), Vector2.ONE*(1.0 if i % 2 else 0.5)), Color(tones[4 if t < 0.4 else 3]))
	_sparks.draw_rect(Rect2(palm.snapped(Vector2.ONE*0.5)-Vector2.ONE*0.5, Vector2.ONE*1.5), Color(tones[3]))
	_sparks.draw_rect(Rect2(palm.snapped(Vector2.ONE*0.5), Vector2.ONE*0.5), Color(tones[4]))
