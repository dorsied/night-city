extends Node
## Free-camera screenshots (not a test), best with Vulkan so they match the real renderer:
## godot --path . --rendering-driver vulkan res://tests/_scout.tscn -- <points.json> <outdir> [part parts]
## points.json: [[name, x, z, angle, (height), (pitch)], ...]
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var pts: Array = JSON.parse_string(FileAccess.get_file_as_string(a[0]))
	var out: String = a[1]
	var part := int(a[2]) if a.size() > 2 else 0
	var parts := int(a[3]) if a.size() > 3 else 1
	DirAccess.make_dir_recursive_absolute(out)
	get_tree().current_scene = null
	Game.new_game()
	for i in 6: await get_tree().process_frame
	var p := Game.get_player()
	p.process_mode = Node.PROCESS_MODE_DISABLED
	p.visible = true
	(p.get_node("Model") as Node3D).visible = false
	var cam := p.find_children("*", "Camera3D", true, false)[0] as Camera3D
	cam.top_level = true
	for n in get_tree().root.find_children("*", "CanvasLayer", true, false): (n as CanvasLayer).visible = false
	for n in range(part, pts.size(), parts):
		var s: Array = pts[n]
		var y := 1.7 + 0.35
		if s.size() > 4: y = s[4]
		var pitch := 0.12
		if s.size() > 5: pitch = s[5]
		var d := Vector3(cos(s[3]) * cos(pitch), sin(pitch), sin(s[3]) * cos(pitch))
		var pos := Vector3(s[1], y, s[2])
		p.global_position = pos
		cam.global_transform = Transform3D(Basis.looking_at(d), pos)
		for i in 4: await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_jpg(out + "/" + s[0] + ".jpg", 0.88)
	get_tree().quit()
