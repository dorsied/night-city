extends Node
## Screenshots at given spots (not a test):
## godot --path . --rendering-driver opengl3 res://tests/_shots.tscn -- <outdir> name:x,y,z,yaw,pitch ...
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	get_tree().current_scene = null
	Game.new_game()
	for i in 30: await get_tree().process_frame
	var p := Game.get_player()
	p.call("set_fly", true)
	for a in args.slice(1):
		var parts: PackedStringArray = a.split(":")
		var v := parts[1].split_floats(",")
		p.global_position = Vector3(v[0], v[1], v[2])
		p.velocity = Vector3.ZERO
		(p.get_node("CameraPivot") as Node3D).rotation = Vector3(deg_to_rad(v[4]) if v.size() > 4 else 0.0, deg_to_rad(v[3]), 0)
		for i in 20: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg(out + "/" + parts[0] + ".jpg", 0.85)
		print("shot ", parts[0])
	get_tree().quit()
