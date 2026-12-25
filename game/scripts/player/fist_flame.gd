extends Node2D
## What her fists and feet leave in the air: the path of a blow, the flash where it lands, and the fire she carries.
## Everything follows the drawn hand (martial_arts.gd limb). It only looks: damage and reach live in martial_arts.gd.
const TRAIL := preload("res://assets/vfx/shaders/fist_trail.gdshader")
const TONES := {
	"": ["5a3a9e", "8e4ee2", "ce8cff", "f4ceff", "fffaff"],     # the light of her dash
	"F": ["a8233a", "ee4a22", "ff9430", "ffd85a", "fffbdc"],
}
const LIFE := 8.0            ## ticks a trail lives
const WIDE := 3.4            ## half its width at the fist, in world units
const FLASH := 9.0           ## ticks a flash lives
const LICKS := 6             ## round spots in one flame
const APART := 2.4           ## the farthest two spots may drift: any more and a fast fist leaves beads across her face
const GRID := Vector2(0.5, 0.5)
const DARK := 13.0           ## ticks the floor stays dark under the greatest blow; the freeze of the hit comes on top
const NIGHT := Color("22123a")
var arts: Node
var hero: Node2D
var _path: Array = []        ## [age, place]
var _limb := ""
var _window := [0, 0]
var _bursts: Array = []      ## [age, place, size, turn]
var _sparks: Array = []      ## [place, speed, seconds left, seconds in all, in front]
var _flames := {}            ## limb -> {chain of places, size, front}
var _clock := 0.0
var _front := Node2D.new()
var _back := Node2D.new()
var _ribbon := Node2D.new()
var _floor := Node2D.new()   ## the dark: above the ground, below everything that stands on it
var _dark := DARK
var _dice := RandomNumberGenerator.new()   ## never the game's own randomness


func _ready() -> void:
	top_level = true
	z_index = 1
	_dice.seed = 11
	_back.z_index = -2
	var mat := ShaderMaterial.new()
	mat.shader = TRAIL
	_ribbon.material = mat
	for part: Node2D in [_back, _ribbon, _front]:
		add_child(part)
	_floor.z_as_relative = false
	_floor.z_index = -8
	add_child(_floor)
	_floor.draw.connect(_draw_dark)
	_back.draw.connect(_draw_sparks.bind(_back, false))
	_front.draw.connect(_draw_front)
	_ribbon.draw.connect(_draw_ribbon)


## A blow begins: from now on its fist or foot draws.
func strike(limb: String, window: Array, wide: bool) -> void:
	_limb = limb
	_window = [window[0] - (8 if wide else 3), window[1] + (1 if wide else 0)]
	_path.clear()


func burst(at: Vector2, size: float) -> void:
	_bursts.append([0.0, at, size, _dice.randf() * TAU])
	for i in int(size * 1.3):
		var way := Vector2.from_angle(_dice.randf() * TAU)
		_spark(at + way * 2.0, (way + arts.aim * 0.9) * _dice.randf_range(35.0, 120.0), _dice.randf_range(0.12, 0.3), true)


## The greatest blow: the ground goes dark, so that she, the enemy and the flash stand alone. Not for a player who has turned the shaking off.
func darken() -> void:
	var arena := get_tree().get_first_node_in_group(&"combat_trials")
	if not arena or arena.shake_scale > 0.0:
		_dark = 0.0
		_floor.queue_redraw()


func _draw_dark() -> void:
	if _dark < DARK:
		var view := get_canvas_transform().affine_inverse() * get_viewport_rect()
		_floor.draw_rect(view.grow(16.0), Color(NIGHT, 0.7 * (1.0 - (_dark / DARK) ** 2)))


func _spark(at: Vector2, speed: Vector2, life: float, front: bool) -> void:
	if _sparks.size() < 60:
		_sparks.append([at, speed, life, life, front])


func _physics_process(delta: float) -> void:
	if not is_instance_valid(hero) or not is_instance_valid(arts):
		queue_free()
		return
	_clock += delta
	var ticks := delta * 60.0
	if _dark < DARK:
		_dark += ticks
		_floor.queue_redraw()
	for p in _path:
		p[0] += ticks
	while not _path.is_empty() and _path[0][0] > LIFE:
		_path.pop_front()
	for b in _bursts:
		b[0] += ticks
	_bursts = _bursts.filter(func(b: Array) -> bool: return b[0] < FLASH)
	for s in _sparks:
		s[0] += s[1] * delta
		s[1] *= maxf(0.0, 1.0 - 4.0 * delta)
		s[2] -= delta
	_sparks = _sparks.filter(func(s: Array) -> bool: return s[2] > 0.0)
	if arts.phase == "attack" and _limb != "":
		var now: float = arts._elapsed()
		if now >= _window[0] and now <= _window[1]:
			var at: Vector3 = arts.limb(_limb)
			_path.append([0.0, Vector2(at.x, at.y)])
	if arts.element != "" and hero.sprite.visible and not _only_light():
		_burn()
	else:
		_flames.clear()
	var tones: Array = TONES[arts.element]
	(_ribbon.material as ShaderMaterial).set_shader_parameter(&"tones", PackedColorArray(tones.map(func(c: String) -> Color: return Color(c))))
	(_ribbon.material as ShaderMaterial).set_shader_parameter(&"beat", _clock * 9.0)
	for part: Node2D in [_back, _ribbon, _front]:
		part.queue_redraw()


func _only_light() -> bool:
	return hero.state == hero.State.DEAD or (hero.state == hero.State.DASH and hero.sprite.frame in hero.PHASE_LIGHT)


## Fire on both fists, and on the foot while it kicks. A flame is a chain of round spots: the first sits on the fist,
## and each one after it trails behind and climbs, so it licks upward when she stands and streams back when she strikes.
func _burn() -> void:
	var limbs: Array = ["left", "right", "foot"] if arts._clip == "spin_kick" else ["left", "right"]
	for limb: String in limbs:
		var at: Vector3 = arts.limb(limb)
		var fist := Vector2(at.x, at.y)
		var chain: Array = _flames.get(limb, {}).get("chain", [])
		if chain.is_empty() or fist.distance_squared_to(chain[0]) > 900.0:
			chain = []
			for i in LICKS:
				chain.append(fist)
		chain[0] = fist
		for i in range(1, LICKS):
			var sway := sin(_clock * (17.0 + i) + i * 1.3 + (2.0 if limb == "right" else 0.0)) * 0.35 * i
			chain[i] = (chain[i] as Vector2).lerp(chain[i - 1] + Vector2(sway, -1.75), 0.55)
			chain[i] = chain[i - 1] + ((chain[i] as Vector2) - chain[i - 1]).limit_length(APART)
		var strong: bool = arts.phase == "attack" and limb == _limb
		_flames[limb] = {"chain": chain, "size": 3.1 if strong else 2.4, "front": at.z > 0.5}
		if _dice.randf() < (0.5 if strong else 0.13):
			_spark(chain[2], Vector2(_dice.randf_range(-12, 12), _dice.randf_range(-45, -20)), _dice.randf_range(0.2, 0.45), at.z > 0.5)
	for limb: String in _flames.keys():
		if limb not in limbs:
			_flames.erase(limb)


func _draw_ribbon() -> void:
	if _path.size() < 3:
		return
	var points: Array[Vector2] = []
	var ages: Array[float] = []
	for i in _path.size() - 1:   # a round line through the places the fist was in
		var a: Vector2 = _path[maxi(i - 1, 0)][1]
		var b: Vector2 = _path[i][1]
		var c: Vector2 = _path[i + 1][1]
		var d: Vector2 = _path[mini(i + 2, _path.size() - 1)][1]
		for k in 4:
			points.append(b.cubic_interpolate(c, a, d, k / 4.0))
			ages.append(lerpf(_path[i][0], _path[i + 1][0], k / 4.0) / LIFE)
	points.append(_path[-1][1])
	ages.append(_path[-1][0] / LIFE)
	var white := PackedColorArray([Color.WHITE, Color.WHITE, Color.WHITE, Color.WHITE])
	var edge := func(i: int) -> Vector2:
		var way: Vector2 = points[mini(i + 1, points.size() - 1)] - points[maxi(i - 1, 0)]
		return way.normalized().orthogonal() * WIDE * (1.5 if _limb == "foot" else 1.0) * (0.12 + 0.88 * i / points.size())
	for i in points.size() - 1:
		if points[i].distance_squared_to(points[i + 1]) > 400.0:
			continue
		for side in [-1.0, 1.0]:
			_ribbon.draw_primitive(PackedVector2Array([points[i], points[i + 1], points[i + 1] + edge.call(i + 1) * side, points[i] + edge.call(i) * side]), white,
				PackedVector2Array([Vector2(ages[i], 0), Vector2(ages[i + 1], 0), Vector2(ages[i + 1], 1), Vector2(ages[i], 1)]))


func _draw_front() -> void:
	_draw_sparks(_front, true)
	for b in _bursts:
		_draw_burst(b)


## Big and dark first, small and bright last, so that the spots melt into one flame.
func _draw_sparks(layer: Node2D, front: bool) -> void:
	var tones: Array = TONES[arts.element] if is_instance_valid(arts) else TONES[""]
	for ring in 5:
		for flame: Dictionary in _flames.values():
			if flame.front != front:
				continue
			for i in LICKS:
				var size: float = flame.size * (1.0 - i / float(LICKS)) ** 0.8 - ring * (0.52 + 0.04 * i)
				if size > 0.2:
					_dot(layer, flame.chain[i], size, Color(tones[ring]))
	for s in _sparks:
		if s[4] == front:
			var left: float = s[2] / s[3]
			layer.draw_rect(Rect2((s[0] as Vector2).snapped(GRID), Vector2.ONE * (1.0 if left > 0.4 else 0.5)), Color(tones[clampi(int(left * 4.0) + 1, 1, 4)]))


## A round spot on the pixel grid of her sprite.
func _dot(layer: Node2D, at: Vector2, r: float, color: Color) -> void:
	var middle := at.snapped(GRID)
	var rows := int(r * 2.0)
	for y in range(-rows, rows + 1):
		var half := snappedf(sqrt(maxf(0.0, r * r - y * y * 0.25)), 0.5)
		if half > 0.0:
			layer.draw_rect(Rect2(middle + Vector2(-half, y * 0.5), Vector2(half * 2.0, 0.5)), color)


## A spiky flash with a coloured rim that opens into a ring of shards.
func _draw_burst(b: Array) -> void:
	var tones: Array = TONES[arts.element]
	var t: float = b[0] / FLASH
	var at: Vector2 = (b[1] as Vector2).snapped(GRID)
	if t < 0.34:
		for layer: Array in [[1.0, tones[1]], [0.86, tones[3]], [0.66, tones[4]]]:
			var spikes := PackedVector2Array()
			for i in 16:
				var far: float = b[2] * layer[0] * ((1.0 if i % 4 == 0 else 0.74) if i % 2 == 0 else 0.42)
				spikes.append(at + (Vector2.from_angle(b[3] + i * TAU / 16.0) * far * Vector2(1.0, 0.9)).snapped(GRID))
			_front.draw_colored_polygon(spikes, Color(layer[1]))
		return
	var out: float = b[2] * (0.75 + 0.75 * t)
	for i in 9:
		var way := Vector2.from_angle(b[3] + i * TAU / 9.0)
		var long: float = b[2] * 0.42 * (1.0 - t) * (1.0 if i % 2 == 0 else 0.6)
		_front.draw_line(at + way * out, at + way * (out + long), Color(tones[3 if t < 0.6 else 2]), 1.0)
