extends CharacterBody3D
## Third-person player: WASD movement relative to the camera, mouse look,
## sprint. Uses Godot's built-in CharacterBody3D for now; the course-specific
## systems (own physics, pathfinding, AI) live in res://systems/.

@export var walk_speed := 4.0
@export var sprint_speed := 7.5
@export var acceleration := 12.0      ## higher = snappier start/stop
@export var turn_speed := 10.0        ## how fast the model faces the move direction
@export var mouse_sensitivity := 0.003
@export var min_pitch_deg := -60.0
@export var max_pitch_deg := 20.0
@export_group("Walk animation")
@export var stride_rate := 2.2        ## walk-cycle radians per metre travelled
@export var leg_swing_deg := 35.0
@export var arm_swing_deg := 30.0
@export var bob_height := 0.04

@onready var pivot: Node3D = $CameraPivot
@onready var spring_arm: SpringArm3D = $CameraPivot/SpringArm3D
@onready var model: Node3D = $Model
@onready var body: Node3D = $Model/Body
@onready var leg_l: Node3D = $Model/LegL
@onready var leg_r: Node3D = $Model/LegR
@onready var arm_l: Node3D = $Model/Body/ArmL
@onready var arm_r: Node3D = $Model/Body/ArmR

var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")
var _walk_phase := 0.0


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	spring_arm.add_excluded_object(get_rid())  # camera arm ignores the player itself


func _unhandled_input(event: InputEvent) -> void:
	if Game.busy:  # a menu, dialogue or ritual owns the mouse and keys
		return
	if event is InputEventMouseMotion and Input.mouse_mode == Input.MOUSE_MODE_CAPTURED:
		# screen_relative is unaffected by the low-res viewport scaling
		var motion: Vector2 = event.screen_relative
		pivot.rotation.y -= motion.x * mouse_sensitivity
		pivot.rotation.x = clamp(pivot.rotation.x - motion.y * mouse_sensitivity,
				deg_to_rad(min_pitch_deg), deg_to_rad(max_pitch_deg))
	elif event.is_action_pressed("ui_cancel"):
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	elif event is InputEventMouseButton and event.pressed \
			and Input.mouse_mode != Input.MOUSE_MODE_CAPTURED:
		Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _physics_process(delta: float) -> void:
	if not is_on_floor():
		velocity.y -= gravity * delta

	# Input relative to where the camera looks (yaw only)
	var input := Vector2.ZERO if Game.busy else Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var dir := Basis(Vector3.UP, pivot.rotation.y) * Vector3(input.x, 0.0, input.y)

	var speed := sprint_speed if Input.is_action_pressed("sprint") and not Game.busy else walk_speed
	var target := dir * speed
	var t := 1.0 - exp(-acceleration * delta)  # frame-rate independent smoothing
	velocity.x = lerp(velocity.x, target.x, t)
	velocity.z = lerp(velocity.z, target.z, t)

	if dir.length() > 0.01:
		var target_yaw := atan2(-dir.x, -dir.z)
		model.rotation.y = lerp_angle(model.rotation.y, target_yaw, 1.0 - exp(-turn_speed * delta))

	move_and_slide()
	_animate_walk(delta)


## Placeholder procedural walk cycle for the blockout model; swap for real
## animations (AnimationPlayer / AnimationTree) once the detailed model exists.
func _animate_walk(delta: float) -> void:
	var speed := Vector2(velocity.x, velocity.z).length()
	var amount := clampf(speed / walk_speed, 0.0, 1.5) if is_on_floor() else 0.0
	_walk_phase = fmod(_walk_phase + speed * stride_rate * delta, TAU)
	var swing := sin(_walk_phase) * amount
	var t := 1.0 - exp(-15.0 * delta)
	leg_l.rotation.x = lerp(leg_l.rotation.x, deg_to_rad(leg_swing_deg) * swing, t)
	leg_r.rotation.x = lerp(leg_r.rotation.x, -deg_to_rad(leg_swing_deg) * swing, t)
	arm_l.rotation.x = lerp(arm_l.rotation.x, -deg_to_rad(arm_swing_deg) * swing, t)
	arm_r.rotation.x = lerp(arm_r.rotation.x, deg_to_rad(arm_swing_deg) * swing, t)
	body.position.y = lerp(body.position.y, absf(sin(_walk_phase)) * bob_height * amount, t)
