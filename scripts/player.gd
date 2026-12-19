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

@onready var pivot: Node3D = $CameraPivot
@onready var spring_arm: SpringArm3D = $CameraPivot/SpringArm3D
@onready var model: Node3D = $Model

var gravity: float = ProjectSettings.get_setting("physics/3d/default_gravity")


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	spring_arm.add_excluded_object(get_rid())  # camera arm ignores the player itself


func _unhandled_input(event: InputEvent) -> void:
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
	var input := Input.get_vector("move_left", "move_right", "move_forward", "move_back")
	var dir := Basis(Vector3.UP, pivot.rotation.y) * Vector3(input.x, 0.0, input.y)

	var speed := sprint_speed if Input.is_action_pressed("sprint") else walk_speed
	var target := dir * speed
	var t := 1.0 - exp(-acceleration * delta)  # frame-rate independent smoothing
	velocity.x = lerp(velocity.x, target.x, t)
	velocity.z = lerp(velocity.z, target.z, t)

	if dir.length() > 0.01:
		var target_yaw := atan2(-dir.x, -dir.z)
		model.rotation.y = lerp_angle(model.rotation.y, target_yaw, 1.0 - exp(-turn_speed * delta))

	move_and_slide()
