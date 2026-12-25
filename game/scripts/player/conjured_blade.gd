extends Node2D
## A weapon that fights by itself. The mage only gestures: the weapon burns into shape beside her, swings
## along the same arc, hovers while the combo is open and comes apart into embers.
## All distances are world units, so neither her sprite size nor the screen density matters here.
## ConjuredArsenal owns the rules (damage, reach, timing). This node owns where the weapon is and what it touches.
const PAGES := {"F": "fire", "I": "ice", "L": "lightning", "E": "earth", "W": "water"}
const FORM := preload("res://assets/vfx/shaders/conjured_form.gdshader")
const TRAIL := preload("res://assets/vfx/shaders/conjured_trail.gdshader")
const TONES := {"F": ["a8233a", "ee4a22", "ff9430", "ffd85a", "fffbdc"], "I": ["26418c", "2f72c4", "6cc4fa", "c4f6ff", "ffffff"],
	"L": ["45208c", "7a3be0", "a56bff", "a8ecff", "ffffff"], "E": ["54332c", "a5652f", "e09a3e", "ffdf6e", "fffbc8"],
	"W": ["14408a", "1670cc", "1fa4f2", "7cf0fb", "ffffff"]}
## From the grip: where the cutting part starts and ends, how wide a thrust parts the air, and how its embers fall.
const LENGTH := {"F": 46.0, "I": 50.0, "L": 32.0, "E": 40.0, "W": 14.0}
const INNER := {"F": 20.0, "I": 26.0, "L": 9.0, "E": 15.0, "W": 0.0}
const WAKE := {"F": 15.0, "I": 11.0, "L": 5.0, "E": 20.0, "W": 0.0}
const FALL := {"F": -26.0, "I": 14.0, "L": 0.0, "E": 95.0, "W": 80.0}
const THRUSTS := {"F": ["dash_strike"], "I": ["strike1", "strike2", "dash_strike"], "L": ["strike4", "dash_strike", "release"], "E": ["dash_strike"], "W": []}
const FLAT := Vector2(1, 0.9)        ## the ground is seen at a slight angle
const STEPS := 4                     ## trail samples per frame
const TAIL := 11.0                   ## frames of trail

## Each key: frame, turn from her aim (radians, + is her right), distance of the grip, height of the grip,
## and rise (1 points up, -1 points down, 0 lies along the turn). Two more may follow: how far it keeps clear of her
## (above her when she is seen from the side, beside her otherwise) and a shift toward her right.
const MOTION := {
	"F": {
		"strike1": [[0,-1.2,13,14,0], [3,-1.85,13,12,0], [5,-0.95,12,10,0], [6,-0.1,12,9,0], [8,1.05,12,9,0], [11,1.7,13,11,0], [19,2.0,16,15,0], [26,2.05,17,17,0]],
		"strike2": [[0,1.9,14,14,0], [4,2.3,13,12,0], [6.5,1.15,12,10,0], [8,0.0,12,9,0], [10,-1.35,12,10,0], [13,-2.6,14,11,0], [20,-3.6,17,15,0], [28,-3.85,17,17,0]],
		"strike3": [[0,-0.4,12,20,0.3], [6,-0.3,7,40,0.95], [10.5,-0.2,2,46,1.06], [12.7,-0.1,9,31,0.62], [14,0,13,10,0], [17,0,14,7,0], [25,0,14,7,0], [34,0.25,14,15,0]],
		"dash_strike": [[0,0,-12,13,0,12], [2,0,-18,10,0,13], [4,0,4,10,0,1], [5,0,14,10,0], [8,0,19,10,0], [14,0,18,11,0], [24,0.15,15,15,0]],
		"release": [[0,0,10,40,1], [8,0,8,50,1.05], [12.5,0,20,60,-0.4], [15,0,27,54,-1], [17.5,0,29,38,-1], [29,0,29,37,-1], [39,0,28,40,-1]],
		"charge": [[0,0.9,14,20,0.5], [12,0.5,11,37,1], [30,0.4,10,39,1], [60,0.4,10,39,1]],
		"summon": [[0,1.0,15,12,0.1], [9,1.35,18,17,0.55], [20,1.5,19,21,0.95], [32,1.5,19,22,1]],
	},
	# straight lines: back, a held breath, and out
	"I": {
		"strike1": [[0,0.35,6,17,0,9], [2.5,0.08,-14,16,0,12], [4,0,2,13,0,9], [5,0,13,12,0,7], [8,0,20,12,0,7], [12,0,16,13,0,9], [20,0.3,13,7,0,12]],
		"strike2": [[0,-0.3,4,23,0,-9], [3.3,-0.08,-17,25,0,-12], [4.8,0,0,20,0,-9], [6,0,14,18,0,-7], [9,0,23,18,0,-7], [14,0,18,20,0,-9], [22,-0.3,13,24,0,-13]],
		"strike3": [[0,-0.7,12,16,0], [4,-2.7,9,15,0], [7.5,-1.9,9,13,0], [10,0,10,12,0], [13,2.3,10,12,0], [16.5,4.7,11,14,0], [21,6.0,13,16,0,4], [28,6.6,13,9,0,12]],
		"dash_strike": [[0,0,-14,9,0,12], [2.3,0,-20,8,0,13], [4,0,4,7,0,10], [5,0,15,7,0,8], [8,0,25,7,0,8], [12,0,20,7,0,9], [19,0.3,13,7,0,12]],
		"release": [[0,0,6,40,1,6], [6,0,4,50,1.05,8], [9,0,14,62,-0.3,12], [11,0,22,58,-1,15], [13,0,24,43,-1,15], [22,0,24,42,-1,15], [31,0,24,45,-1,15]],
		"charge": [[0,0.3,8,20,0,4], [10,0,-4,30,0,18], [27,0,-9,34,0,20], [60,0,-9,34,0,20]],
		"summon": [[0,0.8,15,8,0.1], [9,1.2,18,18,0.6], [20,1.45,19,27,1], [32,1.45,19,28,1]],
	},
	# hers: the right-hand dagger. TWIN gives the left one where it is not simply the mirror image.
	"L": {
		"strike1": [[0,1.1,9,14,0], [1.4,1.75,8,13,0], [3,0.15,10,11,0], [4.6,-1.3,9,11,0], [7,-2.1,10,13,0], [11,-3.6,13,15,0], [15,-4.9,14,17,0]],
		"strike2": [[0,1.35,14,17,0], [6,1.45,14,17,0], [15,1.3,14,17,0]],
		"strike3": [[0,-0.3,7,14,0], [2,-1.4,5,13,0], [4,0.1,10,11,0], [6,1.6,12,11,0], [9,2.2,13,13,0,0,3], [17,1.5,14,17,0,0,8]],
		"strike4": [[0,1.5,14,15,0,0,0], [2.5,3.4,15,14,0,0,0], [5,5.4,10,13,0,0,5], [6.6,6.2,-2,12,0,0,9], [8,6.28,12,11,0,0,9], [11,6.28,20,11,0,0,9], [16,6.28,17,12,0,0,8], [22,6.9,13,16,0,0,3]],
		"dash_strike": [[0,0.1,-4,14,0,0,7], [1.6,0.05,-10,13,0,0,7], [3,0,13,11,0,0,6], [6,0,23,11,0,0,5], [9,0,18,12,0,0,6], [14,0.7,13,16,0,0,2]],
		"release": [[0,0.5,10,16,0,0,5], [3,0.9,4,15,0,0,6], [6,0.1,17,13,0,0,6], [16,0.05,19,12,0,0,5], [19,1.3,14,13,0,0,6], [25,1.5,14,16,0,0,8]],
		"charge": [[0,1.0,13,16,0], [10,2.0,15,18,0], [20,2.35,16,20,0], [60,2.35,16,20,0]],
		"summon": [[0,0.3,12,14,0], [8,1.9,16,18,0], [16,4.6,17,20,0], [23,7.3,16,20,0], [32,7.6,16,20,0]],
	},
	# slow to start, impossible to stop
	"E": {
		"strike1": [[0,1.0,13,16,0], [6.5,2.0,14,14,0], [9,1.45,13,12,0], [11,0.1,12,11,0], [13.5,-1.3,13,11,0], [17,-1.95,14,13,0], [25,-2.2,16,16,0], [33,-2.2,16,18,0]],
		"strike2": [[0,-1.3,14,12,0], [7,-2.0,13,8,0], [10,-1.3,12,8,0], [12,-0.1,12,12,0], [14.5,0.5,10,28,0.55], [18,0.6,8,40,1], [26,0.6,9,38,1], [34,0.6,12,26,0.6]],
		"strike3": [[0,-0.3,12,20,0.3], [8,-0.3,6,42,1], [13.5,-0.2,0,52,1.1], [15.6,-0.1,8,34,0.66], [17,0,13,8,0], [18.4,0,13,11,0], [20,0,13,8,0], [30,0,13,8,0], [39,0.3,14,17,0]],
		"dash_strike": [[0,0,-8,12,0,13], [4.5,0,-18,10,0,14], [6.6,0,-2,11,0,3], [8,0,11,12,0], [11,0,17,12,0], [18,0,15,13,0], [31,0.3,14,17,0]],
		"release": [[0,0,8,44,1], [9,0,4,56,1.1], [14,0,1,62,1.15], [17,0,14,50,0.55,8], [18.7,0,23,40,-0.6,14], [20,0,24,37,-1,17], [22,0,24,40,-1,17], [24,0,24,37,-1,17], [36,0,24,37,-1,17], [45,0,24,40,-1,17]],
		"charge": [[0,0.7,14,20,0.4], [14,0.3,8,42,1], [37,0.2,5,47,1], [60,0.2,5,47,1]],
		"summon": [[0,1.0,15,4,0], [10,1.2,17,8,0.2], [21,1.4,19,20,0.95], [32,1.4,19,21,1]],
	},
	# it hangs in the air before her and looks where she looks
	"W": {
		"strike1": [[0,0.6,13,21,0], [3,0,17,21,0], [6.5,0,14,21,0], [7.6,0,20,21,0], [11,0,17,21,0], [22,0.2,15,22,0]],
		"strike2": [[0,-0.6,13,15,0], [3,0,17,13,0], [6.5,0,14,13,0], [7.6,0,20,13,0], [11,0,17,14,0], [22,-0.2,15,18,0]],
		"strike3": [[0,-0.9,15,20,0], [4,-0.25,17,22,0.12], [8,0,16,18,0], [9.6,0,23,20,0], [13,0,17,23,0], [27,0.2,15,22,0]],
		"dash_strike": [[0,0.3,10,15,0], [2,0,16,14,0], [4.5,0,13,14,0], [5.6,0,21,14,0], [10,0,17,16,0], [20,0.2,15,20,0]],
		"release": [[0,0,14,19,0], [13,0,13,18,0], [14.6,0,25,20,0], [20,0,19,20,0], [35,0.2,15,22,0]],
		"charge": [[0,0.5,13,18,0], [8,0,17,21,0], [27,0,14,19,0], [60,0,14,19,0]],
		"summon": [[0,-1.6,12,12,0], [12,-0.5,16,18,0], [24,0,17,21,0], [32,0,17,21,0]],
	},
}
const TWIN := {"L": {
	"strike1": [[0,-1.35,14,17,0], [6,-1.45,14,17,0], [15,-1.3,14,17,0]],
	"strike2": [[0,-1.1,9,14,0], [1.4,-1.75,8,13,0], [3,-0.15,10,11,0], [4.6,1.3,9,11,0], [7,2.1,10,13,0], [11,3.6,13,15,0], [15,4.9,14,17,0]],
}}
## Frames in which it can hurt, and the frame from which it finishes the move without her.
const LIVE := {
	"F": {"strike1": [4,9,3], "strike2": [6,11,5], "strike3": [14,16,11], "dash_strike": [5,8,3], "release": [17,17,13]},
	"I": {"strike1": [5,8,3], "strike2": [6,9,4], "strike3": [8,14,6], "dash_strike": [5,8,3], "release": [13,13,10]},
	"L": {"strike1": [2,5,2], "strike2": [2,5,2], "strike3": [3,6,2], "strike4": [8,11,6], "dash_strike": [3,6,2], "release": [6,6,4]},
	"E": {"strike1": [9,14,7], "strike2": [11,15,8], "strike3": [17,19,14], "dash_strike": [8,11,5], "release": [20,20,16]},
	"W": {"strike1": [7,7,5], "strike2": [7,7,5], "strike3": [9,9,7], "dash_strike": [5,5,3], "release": [14,14,11]},
}
const CHEST := 16.0            ## height above her feet
## The bow string: it starts to give, is fully drawn, and lets go.
const PULL := {"strike1": [1,6,7], "strike2": [1,6,7], "strike3": [2,8,9], "dash_strike": [0,4,5], "release": [-2,-1,14]}

static var _paths := {}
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
## One entry per body (the daggers are two): its pose, the pose it was in when this move began, and its trail, a list of
## [age, tip, inner] with the way its wake opens added for a thrust.
var _bodies: Array = []
var _anchor := Vector2.ZERO
var _embers: Array = []
var _clock := 0.0
var _dice := RandomNumberGenerator.new()   ## never the game's own randomness
var _steel: Array[Node2D] = [Node2D.new(), Node2D.new()]   ## a node each, because each dissolves along its own length
var _flame := Node2D.new()
var _wake := Node2D.new()      ## the part of the trail that passes behind her
var _sparks := Node2D.new()


static func book(id: String) -> Dictionary:
	if not _books.has(id):
		var path := "res://assets/rebirth/floating_%s" % PAGES[id]
		var data: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(path + ".json"))
		data.page = load(path + ".png")
		_books[id] = data
	return _books[id]


## Every body's keys for a move, filled out to full length.
static func paths(id: String, clip: String) -> Array:
	var name := id + clip
	if not _paths.has(name):
		var fill := func(k: Array) -> Array: return k + [0.0, 0.0].slice(k.size() - 5)
		var own: Array = MOTION[id][clip].map(fill)
		_paths[name] = [own]
		if TWIN.has(id):
			_paths[name].append(TWIN[id][clip].map(fill) if TWIN[id].has(clip) else own.map(
				func(k: Array) -> Array: return [k[0], -k[1], k[2], k[3], k[4], k[5], -k[6]]))
	return _paths[name]


func _ready() -> void:
	top_level = true
	_dice.seed = 7
	for part: Node2D in [_wake, _flame, _steel[0], _steel[1], _sparks]:
		part.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		add_child(part)
	for i in 2:
		var form_mat := ShaderMaterial.new()
		form_mat.shader = FORM
		_steel[i].material = form_mat
		_steel[i].draw.connect(_draw_steel.bind(i))
	var mat := ShaderMaterial.new()
	mat.shader = TRAIL
	_flame.material = mat
	_flame.draw.connect(_draw_flame.bind(_flame))
	_wake.material = mat
	_wake.draw.connect(_draw_flame.bind(_wake))
	_wake.z_index = -2
	_sparks.draw.connect(_draw_sparks)
	z_index = 1
	hide()


func visible_now() -> bool:
	return fade < 1.0


## Begin a move. A weapon that is still there flows into it from wherever it is.
func begin(id: String, clip: String, toward: Vector2, strike := {}) -> void:
	var live: Array = LIVE.get(key, {}).get(move, [99,0,99])
	if swing and frame >= live[0] and frame <= live[1]:
		rack.sweep(self, true)
	var present := key == id and fade < 0.6 and tied
	if present:
		for b in _bodies:
			b.from = b.pose.duplicate()
			b.from[1] = wrapf(b.from[1] + aim.angle() - toward.angle(), -PI, PI)
	else:
		if visible_now() and key != "":
			_burst()
		form = 0.0
		_bodies = paths(id, clip).map(func(_k: Array) -> Dictionary: return {"from": [], "pose": [], "ribbon": []})
	key = id
	move = clip
	aim = toward
	frame = 0.0
	fade = 0.0
	tied = true
	_hover = 0.0
	swing = strike
	_anchor = hero.global_position
	_settle(0.0)
	var tones := PackedColorArray(TONES[id].map(func(c): return Color(c)))
	_flame.material.set_shader_parameter(&"tones", tones)
	for i in 3:
		for part in _steel:
			part.material.set_shader_parameter([&"flame", &"gold", &"hot"][i], tones[i + (1 if i == 0 else 2)])
	show()


## She stopped directing it: a launched weapon completes its strike where it is, any other comes apart.
func let_go() -> void:
	if not visible_now():
		return
	if launched():
		tied = false
	else:
		dissolve()


## Another takes its place: it goes to pieces at once.
func _burst() -> void:
	for b in _bodies:
		var spot := place(b.pose, aim)
		var axis := Vector2.from_angle(spot[1] + (PI/2 if key == "W" else 0.0))
		for i in 26:
			var along := _dice.randf_range(-27, 27) if key == "W" else _dice.randf_range(-6, LENGTH[key])
			_embers.append([_dice.randi() % 3, _anchor + spot[0] + axis*along,
				Vector2.from_angle(_dice.randf()*TAU) * _dice.randf_range(8, 45), _dice.randf_range(0.2, 0.45), key])


func dissolve() -> void:
	swing = {}
	if visible_now() and _hover >= 0.0:
		_hover = -1.0


## Stay beside her while the combo is still open.
func rest(seconds: float) -> void:
	if visible_now() and _hover == 0.0:
		_hover = maxf(seconds, 0.001)


func launched() -> bool:
	return swing.size() > 0 and frame >= LIVE[key][move][2]


## Turn of the weapon relative to her aim, for the strike that sweeps past each enemy in order.
func turn() -> float:
	return _bodies[0].pose[1]


func _settle(f: float) -> void:
	var tracks := paths(key, move)
	for i in _bodies.size():
		_bodies[i].pose = pose_of(tracks[i], move, f, _bodies[i].from, aim)


static func pose_of(keys: Array, clip: String, f: float, from := [], toward := Vector2.ZERO) -> Array:
	if clip == "summon" and ((toward.x > 0.1 and toward.y > -0.5) or (toward.x < -0.1 and toward.y < -0.1)):   # else it would rise across her face
		keys = keys.map(func(k): return [k[0], -k[1], k[2], k[3], k[4], k[5], -k[6]])
	var first: Array = keys[0]
	if not from.is_empty():
		first = from.duplicate()
		first[0] = 0.0
		# come round the short way, unless that would swing it through her target
		var gap: float = keys[1][1] - first[1]
		first[1] += roundf(gap / TAU) * TAU
	if f >= keys[-1][0]:
		return [f] + keys[-1].slice(1)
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
	for k in range(1, 7):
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
	var grip: Vector2 = Vector2.from_angle(base + p[1] - 0.2*sin(p[1])) * p[2] * FLAT + Vector2.UP * p[3]
	var right := Vector2(-toward.y, toward.x)
	var aside: float = p[5] * absf(toward.y)
	if absf(toward.x) > 0.35 and absf(toward.y) > 0.35:   # on a diagonal, always the side nearer to us
		aside = absf(p[5]) * signf(right.y)
	elif absf(toward.x) > 0.35:
		grip.y -= p[5] * 1.3 * (1.0 - minf(absf(p[4]), 1.0))
	grip += right * (p[6] + aside) * FLAT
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
	if not visible_now() and _embers.is_empty() and _bodies.all(func(b: Dictionary) -> bool: return b.ribbon.is_empty()):
		hide()
		return
	_clock += delta
	var step := delta * 60.0
	if visible_now():
		_advance(delta, step)
	for b in _bodies:
		for r in b.ribbon:
			r[0] += step
		while not b.ribbon.is_empty() and b.ribbon[0][0] > TAIL:
			b.ribbon.pop_front()
	for e in _embers:
		e[1] += e[2] * delta
		e[2] = e[2] * maxf(0, 1.0 - 3.0*delta) + Vector2.DOWN * FALL.get(key, 0.0) * delta
		e[3] -= delta
	_embers = _embers.filter(func(e): return e[3] > 0.0)
	_flame.queue_redraw()
	_wake.queue_redraw()
	_steel[0].queue_redraw()
	_steel[1].queue_redraw()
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
	var thrust: bool = move in THRUSTS[key]
	for i in STEPS:
		frame = last + step * (i+1) / STEPS
		_settle(frame)
		if not fast or key == "W" or frame < LIVE[key][move][0] - (2.0 if thrust else 1.0) or frame > LIVE[key][move][1] + 3.0:
			continue
		for b in _bodies:
			if _bodies.size() > 1 and move in ["strike1", "strike2"] and (b == _bodies[0]) != (move == "strike1"):
				continue                              # only the dagger that strikes leaves a trail
			var spot := place(b.pose, aim)
			var axis := Vector2.from_angle(spot[1])
			var at: Vector2 = _anchor + spot[0]
			var mark := [step*(STEPS-1-i)/STEPS - step, at + axis*(LENGTH[key] + (3.0 if thrust else 1.0)), at + axis*INNER[key]]
			if thrust:
				mark.append(axis.orthogonal())
			b.ribbon.append(mark)
	if move == "charge":
		for i in _bodies.size():
			_bodies[i].pose[1] += sin(_clock*3.1 + i*2.0) * (0.10 if key != "W" else 0.03)
			_bodies[i].pose[3] += sin(_clock*4.3 + i*2.0) * 1.3
	if fast:
		rack.sweep(self, false)
	if _hover > 0.0:
		_hover -= delta
		if _hover <= 0.0:
			_hover = -1.0
	elif _hover == 0.0 and (not tied or move == "summon") and frame >= (LIVE[key][move][1] + 5 if fast else 22):
		dissolve()
	if _hover < 0.0:
		fade = minf(1.0, fade + delta / 0.26)
	_shed(step)


func _striking() -> bool:
	return swing.size() > 0 and frame >= LIVE[key][move][0] and frame <= LIVE[key][move][1] + 1


func _shed(step: float) -> void:
	var live := _striking()
	var reach := 24.0 if key == "W" else float(LENGTH[key])
	for b in _bodies:
		var spot := place(b.pose, aim)
		var at: Vector2 = _anchor + spot[0]
		var axis := Vector2.from_angle(spot[1])
		var across := axis.orthogonal()
		var rate := 0.35
		if form < 1.0 or live:
			rate = 2.6
		elif _hover < 0.0:
			rate = 3.2
		rate *= step / _bodies.size()
		while rate > 0.0 and _embers.size() < 70:
			if _dice.randf() < rate:
				var along := _dice.randf_range(reach*0.13, reach) if not live else _dice.randf_range(reach*0.6, reach)
				var spray := across * _dice.randf_range(-3, 3)
				if key == "W":   # along the limbs rather than along the aim
					spray = across * _dice.randf_range(-27, 27)
					along = _dice.randf_range(-5, 3)
				var push := across * _dice.randf_range(-14, 14)
				if live and key == "W":
					push += axis * 70.0
				elif live and not move in THRUSTS[key]:
					push += across * signf(b.pose[1]) * 60.0
				elif _hover < 0.0:
					push += (_anchor + Vector2(0,-16) - at - axis*along) * 0.9     # it returns to her
				_embers.append([_dice.randi() % 3, at + axis*along + spray, push, _dice.randf_range(0.2,0.5), key])
			rate -= 1.0


## Behind her when it is on her far side.
func _far(pose: Array, spot: Array) -> bool:
	var foot: float = (spot[0] as Vector2).y
	if pose[4] < -0.5:   # standing in the ground: is that spot behind her?
		return foot + float(pose[3]) < -3.0
	return foot + 11.0 < -2.0 and Vector2.from_angle(spot[1]).y < 0.25 and absf(pose[4]) < 0.5


func _draw_steel(i: int) -> void:
	if not visible_now() or i >= _bodies.size():
		return
	var pose: Array = _bodies[i].pose
	var spot := place(pose, aim)
	_steel[i].z_index = -2 if _far(pose, spot) else 0
	if key == "W":
		_sparks.z_index = _steel[i].z_index   # the string and its arrow go with the bow
	else:
		_sparks.z_index = 0
	var data := book(key)
	var cell := _cell(data, spot[1], int(_clock*12) + i*3)
	var mat := _steel[i].material as ShaderMaterial
	mat.set_shader_parameter(&"grip", Vector2(cell[0]-cell[4], cell[1]-cell[5]))
	mat.set_shader_parameter(&"axis", Vector2.from_angle(spot[1] + (PI/2 if key == "W" else 0.0)))
	var glow := 1.0 if _striking() else 0.0
	if move == "charge" and hero._charged:
		glow = 0.6 + 0.6*sin(_clock*16.0)
	mat.set_shader_parameter(&"density", data.density)
	mat.set_shader_parameter(&"reach", 28.0 if key == "W" else float(LENGTH[key]))
	mat.set_shader_parameter(&"across", key == "W")
	mat.set_shader_parameter(&"form", form)
	mat.set_shader_parameter(&"fade", fade)
	mat.set_shader_parameter(&"heat", glow)
	_stamp(_steel[i], data, cell, _anchor + spot[0])


## How far the bow string is drawn, 0 to 1. Below 0 the arrow is gone.
static func pull(clip: String, f: float) -> float:
	if clip == "charge":
		return clampf(f/27.0, 0, 1)
	if not PULL.has(clip):
		return -1.0
	return smoothstep(PULL[clip][0], PULL[clip][1], f) if f < PULL[clip][2] else -1.0


static func _string(c: CanvasItem, grip: Vector2, heading: float, drawn: float) -> void:
	var axis := Vector2.from_angle(heading)
	var flat := Vector2(1, 1.0 - 0.10*absf(axis.y))
	var cross := axis.orthogonal()
	var nock := grip + axis * (-6.0 - 14.0*maxf(drawn, 0.0)) * flat
	c.draw_polyline(PackedVector2Array([grip + (-5.5*axis + 27.5*cross)*flat, nock, grip + (-5.5*axis - 27.5*cross)*flat]), Color("a6fbff"), 0.5)
	if drawn > 0.05:
		var tip := nock + axis*32.0*flat
		c.draw_line(nock, tip, Color("0b1640"), 2.5)
		c.draw_line(nock, tip, Color("45dcf8"), 1.5)
		c.draw_line(nock, tip, Color("ffffff"), 0.5)
		c.draw_colored_polygon(PackedVector2Array([tip + axis*6, tip + cross*3.2 - axis, tip - cross*3.2 - axis]), Color("0b1640"))
		c.draw_colored_polygon(PackedVector2Array([tip + axis*4.5, tip + cross*2, tip - cross*2]), Color("e8ffff"))
		for i in [-1, 1]:
			c.draw_line(nock + axis*2, nock - axis*3 + cross*3*i, Color("1fa4f2"), 1)


static func _cell(data: Dictionary, heading: float, tick: int) -> Array:
	return data.cells[(tick % int(data.beats)) * int(data.turns) + posmod(roundi(heading * data.turns / TAU), int(data.turns))]


static func _stamp(c: CanvasItem, data: Dictionary, cell: Array, at: Vector2) -> void:
	var unit := 1.0 / float(data.density)
	var size := Vector2(cell[2], cell[3])
	var origin := at.snapped(Vector2.ONE * unit) + Vector2(cell[4], cell[5]) * unit
	c.draw_texture_rect_region(data.page, Rect2(origin, size*unit), Rect2(Vector2(cell[0], cell[1]), size))


## A still of the weapon beside her, for the inspector and the pose tools. `f` counts her drawn frames.
static func sketch(c: CanvasItem, id: String, clip: String, row: int, f: int, frames: int, seconds: float, feet := Vector2.ZERO) -> void:
	if not MOTION[id].has(clip):
		return
	var data := book(id)
	var now := seconds*60.0*f/maxi(frames-1, 1)
	var toward := Vector2.from_angle(row*PI/4)
	for keys in paths(id, clip):
		var spot := place(pose_of(keys, clip, now, [], toward), toward)
		_stamp(c, data, _cell(data, spot[1], f), feet + spot[0])
		if id == "W":
			_string(c, feet + spot[0], spot[1], pull(clip, now))


func _draw_flame(layer: Node2D) -> void:
	(_flame.material as ShaderMaterial).set_shader_parameter(&"beat", _clock*9.0)
	for b in _bodies:
		_draw_trail(b.ribbon, layer)


## A swing goes round her: what is higher than her chest is on her far side, so it never covers her head.
func _draw_trail(ribbon: Array, layer: Node2D) -> void:
	var white := PackedColorArray([Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE])
	for i in range(1, ribbon.size()):
		var a: Array = ribbon[i-1]
		var b: Array = ribbon[i]
		var u := clampf(a[0]/TAIL, 0, 1)
		var v := clampf(b[0]/TAIL, 0, 1)
		if a.size() != b.size() or (a[1] as Vector2).distance_squared_to(b[1]) > 1600.0:
			continue
		var middle: Vector2 = (a[1] + b[1]) * 0.5 if a.size() > 3 else (a[1] + b[1] + a[2] + b[2]) * 0.25
		if (middle.y < _anchor.y - CHEST) != (layer == _wake):
			continue
		if a.size() > 3:   # a thrust parts the air: a wake opens on both sides of the blade
			for side in [-1.0, 1.0]:
				var wide: Vector2 = a[3] * side * (3.0 + WAKE[key]*sqrt(u))
				var tight: Vector2 = b[3] * side * (3.0 + WAKE[key]*sqrt(v))
				layer.draw_primitive(PackedVector2Array([a[1] + wide, b[1] + tight, b[1] + tight*0.35, a[1] + wide*0.35]), white,
					PackedVector2Array([Vector2(u,0), Vector2(v,0), Vector2(v,1), Vector2(u,1)]))
			continue
		layer.draw_primitive(PackedVector2Array([a[1], b[1], b[2], a[2]]), white,
			PackedVector2Array([Vector2(u,0), Vector2(v,0), Vector2(v,1), Vector2(u,1)]))


func _draw_sparks() -> void:
	var tones: Array = TONES.get(key, TONES.F)
	for e in _embers:
		var hot: float = e[3]
		var size := 1.5 if hot > 0.3 else 1.0 if hot > 0.12 else 0.5
		_sparks.draw_rect(Rect2((e[1] as Vector2).snapped(Vector2.ONE*0.5), Vector2.ONE*size), Color(TONES[e[4]][clampi(int(hot*8)+e[0], 1, 4)]))
	if not visible_now() or not is_instance_valid(hero):
		return
	if key == "W" and form > 0.7 and fade < 0.3:
		var spot := place(_bodies[0].pose, aim)
		_string(_sparks, _anchor + spot[0], spot[1], rack.progress if move == "charge" else pull(move, frame))
	if not tied or _hover < 0.0:
		return
	# A few sparks run from her palm to the grip: this is hers. Each dagger answers to its own hand.
	for k in _bodies.size():
		var palm: Vector2 = rack.hand_at(k == 1)
		var spot := place(_bodies[k].pose, aim)
		var grip: Vector2 = _anchor + spot[0] - Vector2.from_angle(spot[1])*(0 if key == "W" else 9)
		var bow := (grip - palm).orthogonal() * 0.22
		for i in 5:
			var t := fposmod(_clock*2.6 + i/5.0, 1.0)
			var at := palm.lerp(grip, t) + bow * sin(PI*t)
			_sparks.draw_rect(Rect2(at.snapped(Vector2.ONE*0.5), Vector2.ONE*(1.0 if i % 2 else 0.5)), Color(tones[4 if t < 0.4 else 3]))
		_sparks.draw_rect(Rect2(palm.snapped(Vector2.ONE*0.5)-Vector2.ONE*0.5, Vector2.ONE*1.5), Color(tones[3]))
		_sparks.draw_rect(Rect2(palm.snapped(Vector2.ONE*0.5), Vector2.ONE*0.5), Color(tones[4]))


## Where the arrow leaves from.
func muzzle() -> Vector2:
	var spot := place(_bodies[0].pose, aim)
	return _anchor + spot[0] + Vector2.from_angle(spot[1])*14.0
