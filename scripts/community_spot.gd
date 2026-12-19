class_name CommunitySpot
extends Area3D
## A place in the city where a subculture hangs out. Blockout version: it only
## reports when the player walks in or out. Later this is where meeting the
## community, rituals and trust changes hook in.

signal player_entered(spot: CommunitySpot)
signal player_exited(spot: CommunitySpot)

@export var community_id: StringName  ## e.g. &"emo_punks", &"opium", &"jpop_fans", &"block_boys"
@export var display_name := ""


func _ready() -> void:
	add_to_group(&"community_spots")
	body_entered.connect(_on_body_entered)
	body_exited.connect(_on_body_exited)


func _on_body_entered(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		player_entered.emit(self)


func _on_body_exited(body: Node3D) -> void:
	if body.is_in_group(&"player"):
		player_exited.emit(self)
