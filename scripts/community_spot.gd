class_name CommunitySpot
extends Area3D
## A place in the city where a subculture hangs out. Reports when the player
## walks in or out; the Game autoload turns that into the interact menu
## (talk, ritual), exploration progress and music. community_id &"dorm" is the
## save point.

signal player_entered(spot: CommunitySpot)
signal player_exited(spot: CommunitySpot)

@export var community_id: StringName  ## e.g. &"emo_punks", &"opium", &"jpop_fans", &"block_boys", &"dorm"
@export var display_name := ""


func _ready() -> void:
	add_to_group(&"community_spots")
	Game.register_spot(self)
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		player_entered.emit(self)


func _on_body_exited(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		player_exited.emit(self)
