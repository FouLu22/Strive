extends Node2D
## Petals falling from the trees and motes rising from the pool. Whole art pixels, own randomness, no gameplay.
const PETALS := 22
const MOTES := 18
const PINK: Array[Color] = [Color("ffe9d6"), Color("ffb9b9"), Color("f985a5"), Color("dd5594")]
const SPARK: Array[Color] = [Color("aef6f7"), Color("fff0a6"), Color("58d3f5")]

var _dice := RandomNumberGenerator.new()
var _petals: Array[PackedFloat32Array] = []   # x, y, speed, phase, tone
var _motes: Array[PackedFloat32Array] = []
var _time := 0.0
var _wait := 0.0


func _ready() -> void:
	_dice.seed = 77
	for i in PETALS:
		_petals.append(PackedFloat32Array([_dice.randf_range(-20, 480), _dice.randf_range(0, 270), _dice.randf_range(11, 22), _dice.randf() * TAU, i % 4]))
	for i in MOTES:
		_motes.append(PackedFloat32Array([0, 0, _dice.randf_range(3, 8), _dice.randf() * TAU, i % 3, _dice.randf() * 5.0]))
		_rise(_motes[i])


func _rise(mote: PackedFloat32Array) -> void:
	var side := _dice.randi_range(0, 3)      # over the water: west, east, north or south
	mote[0] = [_dice.randf_range(2, 34), _dice.randf_range(446, 478), _dice.randf_range(90, 390), _dice.randf_range(40, 440)][side]
	mote[1] = [_dice.randf_range(60, 230), _dice.randf_range(60, 230), _dice.randf_range(30, 52), _dice.randf_range(236, 268)][side]


func _process(delta: float) -> void:
	_time += delta
	for i in _petals.size():
		var p := _petals[i]
		p[1] += p[2] * delta
		p[0] += (9.0 + 13.0 * sin(_time * 1.3 + p[3])) * delta
		if p[1] > 274.0 or p[0] > 486.0:
			p[0] = _dice.randf_range(-30, 460)
			p[1] = -4.0
		_petals[i] = p
	for i in _motes.size():
		var m := _motes[i]
		m[1] -= m[2] * delta
		m[5] += delta
		if m[5] > 5.0:
			m[5] = 0.0
			_rise(m)
		_motes[i] = m
	_wait -= delta
	if _wait <= 0.0:
		_wait = 1.0 / 30.0
		queue_redraw()


func _draw() -> void:
	for p in _petals:
		var at := (Vector2(p[0], p[1]) * 2.0).round() * 0.5
		var turn := sin(_time * 3.1 + p[3] * 2.0)      # it tumbles: wide, slim, wide
		var tone := PINK[int(p[4])]
		draw_rect(Rect2(at, Vector2(1.5 if turn > -0.3 else 0.5, 0.5 if turn > 0.4 else 1.0)), tone)
		if turn > -0.3:
			draw_rect(Rect2(at + Vector2(0.5, 0.5), Vector2(1.0, 0.5)), PINK[mini(3, int(p[4]) + 1)])
	for m in _motes:
		var life := sin(m[5] / 5.0 * PI)
		if life < 0.25:
			continue
		var at := (Vector2(m[0] + 3.0 * sin(_time + m[3]), m[1]) * 2.0).round() * 0.5
		var tone := SPARK[int(m[4])]
		draw_rect(Rect2(at, Vector2.ONE * 0.5), tone)
		if life > 0.7:
			for side: Vector2 in [Vector2(0.5, 0), Vector2(-0.5, 0), Vector2(0, 0.5), Vector2(0, -0.5)]:
				draw_rect(Rect2(at + side, Vector2.ONE * 0.5), Color(tone, 0.45))
