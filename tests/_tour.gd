extends Node
## Screenshot tour (not a test): godot --path . --rendering-driver opengl3 res://tests/_tour.tscn -- <outdir>
const SHOTS := [
	["dorm", Vector3(-286.66, 0.6, -15.0), 0.0],
	["plaza", Vector3(107.0, 0.6, 34.0), 0.0],
	["jpop", Vector3(-211.4, 0.6, 47.0), 0.0],
	["emo", Vector3(-14.3, 0.6, -234.0), 0.0],
	["opium", Vector3(223.75, 0.6, -78.0), 0.0],
	["street", Vector3(-150.0, 0.6, -40.0), 1.2],
]

func _ready() -> void:
	var out: String = OS.get_cmdline_user_args()[0] if OS.get_cmdline_user_args().size() > 0 else "/tmp/tour"
	DirAccess.make_dir_recursive_absolute(out)
	get_tree().current_scene = null
	Game.new_game()
	for i in 30: await get_tree().process_frame
	for s in SHOTS:
		var p := Game.get_player()
		p.global_position = s[1]
		p.velocity = Vector3.ZERO
		(p.get_node("CameraPivot") as Node3D).rotation.y = s[2]
		for i in 25: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg(out + "/" + s[0] + ".jpg", 0.85)
		print("shot ", s[0])
	get_tree().quit()
