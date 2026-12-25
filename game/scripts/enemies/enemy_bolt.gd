class_name EnemyBolt
extends Node2D
## A slow enemy projectile (foxfire, the imp's heart, harpy feathers, dryad thorns).
## White: the shield blocks it and a perfect parry sends it back at the enemies for
## `reflect_damage`. Breaks on walls or after `life` seconds. Optional homing
## (`turn` rad/s towards Kiana for the first `home_time` s).

var velocity := Vector2.ZERO
var life := 3.0
var damage := 2
var reflect_damage := 4
var turn := 0.0
var home_time := 0.0
var art: StringName    ## a looping VFX effect, drawn for eight headings
var hitbox: Hitbox
var _drawn: Node2D
var _heading := -1
var _age := 0.0
var _reflected := false


static func create(pos: Vector2, vel: Vector2, effect: StringName, dmg := 2) -> EnemyBolt:
	var b := EnemyBolt.new()
	b.position = pos
	b.velocity = vel
	b.art = effect
	b.damage = dmg
	return b


func _ready() -> void:
	add_to_group(&"room_entity")
	add_to_group(&"enemy_projectile")
	_draw_heading()
	hitbox = Hitbox.new()
	hitbox.collision_layer = 16      # enemy_attack
	hitbox.collision_mask = 0
	hitbox.damage = damage
	hitbox.knockback = 120.0
	hitbox.hit_once = true
	hitbox.source = self
	hitbox.position = Vector2(0, -8)
	var cs := CollisionShape2D.new()
	var circle := CircleShape2D.new()
	circle.radius = 4.0
	cs.shape = circle
	hitbox.add_child(cs)
	add_child(hitbox)
	hitbox.landed.connect(func(_h): _maybe_break.call_deferred())


func _physics_process(delta: float) -> void:
	_age += delta
	life -= delta
	if not _reflected and turn > 0.0 and _age < home_time:
		var p := get_tree().get_first_node_in_group(&"player") as Node2D
		if p:
			var want := (p.global_position - global_position).angle()
			var a := velocity.angle()
			velocity = Vector2.from_angle(a + clampf(angle_difference(a, want), -turn * delta, turn * delta)) * velocity.length()
	position += velocity * delta
	_draw_heading()
	if life <= 0.0 or _hits_wall():
		_break()


## Swaps the drawing when a homing or reflected bolt turns.
func _draw_heading() -> void:
	var heading := posmod(roundi(velocity.angle() * 4.0 / PI), 8)
	if heading == _heading:
		return
	_heading = heading
	if is_instance_valid(_drawn):
		_drawn.hide()
		_drawn.queue_free()
	_drawn = VFX.attach(art, self, Vector2(0, -10), velocity.angle())


## Kiana's perfect parry: flies back faster and hurts enemies instead.
func reflect(by: Node, _facing: Vector2) -> void:
	_reflected = true
	_just_reflected = true
	velocity = -velocity * 1.5
	life = 1.4
	hitbox.collision_layer = 8          # player_attack
	hitbox.damage = reflect_damage
	hitbox._hit.clear()
	hitbox.source = by as Node2D
	modulate = Color(1.6, 1.6, 1.2)


## A plain block: the bolt fizzles on the shield.
func blocked(_by: Node) -> void:
	_break()


var _just_reflected := false


func _maybe_break() -> void:
	if _just_reflected:   # the parry that sent it back also reported the hit
		_just_reflected = false
		return
	_break()


func _hits_wall() -> bool:
	var q := PhysicsPointQueryParameters2D.new()
	q.position = global_position + Vector2(0, -4)
	q.collision_mask = 1
	return not get_world_2d().direct_space_state.intersect_point(q, 1).is_empty()


func _break() -> void:
	if is_queued_for_deletion():
		return
	var vfx := get_node_or_null(^"/root/VFX")
	if vfx:
		vfx.spawn(&"tick", global_position + Vector2(0, -10))
	queue_free()
