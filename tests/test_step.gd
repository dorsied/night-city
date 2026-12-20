extends Node3D
## Headless check: the player walks onto ledges below 1/3 of its height and is
## stopped by higher ones.  godot --headless --path . res://tests/test_step.tscn

var _fails := 0


func _ready() -> void:
	Game.busy = false
	var player_h := 0.0
	for ledge in [0.3, 0.55, 0.6, 0.7, 0.9]:
		var r: Dictionary = await _try(ledge)
		player_h = r.h as float
		var should: bool = ledge < player_h / 3.0
		var ok: bool = r.climbed == should
		if not ok:
			_fails += 1
		print("  %s   ledge %.2f m (limit %.2f): %s" % ["ok  " if ok else "FAIL", ledge, player_h / 3.0, "climbed" if r.climbed else "blocked"])
	print("ALL PASSED" if _fails == 0 else "%d FAILED" % _fails)
	get_tree().quit(_fails)


func _try(ledge: float) -> Dictionary:
	var world := Node3D.new()
	add_child(world)
	world.add_child(_box(Vector3(0, -0.5, 0), Vector3(40, 1, 40)))
	world.add_child(_box(Vector3(0, ledge / 2.0, -12.0), Vector3(40, ledge, 20)))
	var p: CharacterBody3D = load("res://scenes/player/player.tscn").instantiate()
	world.add_child(p)
	p.global_position = Vector3(0, 0.95, 0)
	for i in 150:
		p.velocity.x = 0.0
		p.velocity.z = -4.0
		await get_tree().physics_frame
	var res := {"climbed": p.global_position.z < -2.5 and p.global_position.y > ledge - 0.05, "h": p.character_height()}
	world.queue_free()
	await get_tree().process_frame
	return res


func _box(pos: Vector3, size: Vector3) -> StaticBody3D:
	var b := StaticBody3D.new()
	var c := CollisionShape3D.new()
	var s := BoxShape3D.new()
	s.size = size
	c.shape = s
	b.add_child(c)
	b.position = pos
	return b
