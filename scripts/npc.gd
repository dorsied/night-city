class_name NPC
extends StaticBody3D
## Ambient NPC: plays a looping idle from its imported model and can turn to
## face the player when they come close. Dialogue and trust hook in later.

@export var display_name := ""
@export var community_id: StringName
@export var idle_animation := &"Idle"
@export var look_at_player_distance := 4.0
@export var turn_speed := 4.0

@onready var model: Node3D = $Model
var _anim: AnimationPlayer
var _rest_yaw := 0.0


func _ready() -> void:
	_rest_yaw = model.rotation.y
	var players := model.find_children("*", "AnimationPlayer", true, false)
	if players.size() > 0:
		_anim = players[0]
		if _anim.has_animation(idle_animation):
			_anim.get_animation(idle_animation).loop_mode = Animation.LOOP_LINEAR
			_anim.play(idle_animation)


func _physics_process(delta: float) -> void:
	var target_yaw := _rest_yaw
	var player := get_tree().get_first_node_in_group(&"player") as Node3D
	if player:
		var to_player := player.global_position - global_position
		to_player.y = 0.0
		if to_player.length() < look_at_player_distance:
			# the imported model faces +Z, so yaw toward the player is atan2(x, z)
			target_yaw = atan2(to_player.x, to_player.z) - global_rotation.y
	model.rotation.y = lerp_angle(model.rotation.y, target_yaw, 1.0 - exp(-turn_speed * delta))
