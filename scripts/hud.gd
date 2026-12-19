extends CanvasLayer
## Shows the name of the community spot the player is standing in.

@onready var area_label: Label = $AreaLabel


func _ready() -> void:
	area_label.text = ""
	for spot in get_tree().get_nodes_in_group(&"community_spots"):
		spot.player_entered.connect(func(s: CommunitySpot): area_label.text = s.display_name)
		spot.player_exited.connect(func(s: CommunitySpot):
			if area_label.text == s.display_name:
				area_label.text = "")
