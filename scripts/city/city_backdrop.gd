extends Node3D
## What lies beyond the ten districts: dark ground and a ring of simple
## buildings with lit windows, so streets end in more city instead of an empty
## horizon. Everything is one MultiMesh (one draw call). Invisible walls at the
## map edge keep the player out of it.

const SHADER := preload("res://assets/shaders/backdrop.gdshader")
const GRID := 36.0      # metres between building lots
const DEPTH := 330.0    # how far the ring reaches out
const GAP := 26.0       # clear strip next to the playable city
const WALL := 5.0       # playable margin outside the map rectangle

## The playable city (map outline in CityMapData.ZONE_PTS), world x/z.
const CITY := Rect2(-434.5, -285.5, 871.0, 570.5)


func _ready() -> void:
	_ground()
	_skyline()
	_walls()


func _ground() -> void:
	var mi := MeshInstance3D.new()
	var plane := PlaneMesh.new()
	plane.size = CITY.size + Vector2.ONE * 1600.0
	mi.mesh = plane
	mi.position = Vector3(CITY.get_center().x, -0.6, CITY.get_center().y)
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(0.13, 0.13, 0.14)
	m.roughness = 1.0
	m.metallic_specular = 0.1
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _skyline() -> void:
	var rng := RandomNumberGenerator.new()
	rng.seed = 41
	var near := CITY.grow(GAP)
	var far := near.grow(DEPTH)
	var xf: Array[Transform3D] = []
	var x := far.position.x
	while x < far.end.x:
		var z := far.position.y
		while z < far.end.y:
			var p := Vector2(x + rng.randf_range(-8.0, 8.0), z + rng.randf_range(-8.0, 8.0))
			z += GRID
			var out := _distance_outside(near, p)
			# low houses behind the nature strip (south-west), towers in the east
			var green := p.x < -300.0 and p.y > -60.0
			if out < 12.0 or rng.randf() < (0.55 if green else 0.16):
				continue
			var h := rng.randf_range(10.0, 24.0) + out * rng.randf_range(0.0, 0.1)
			if green:
				h = rng.randf_range(6.0, 12.0)
			elif rng.randf() < 0.14:
				h += rng.randf_range(20.0, 50.0)
			var size := Vector3(rng.randf_range(12.0, 26.0), h, rng.randf_range(12.0, 22.0))
			var b := Basis(Vector3.UP, rng.randf_range(-0.5, 0.5)) * Basis.from_scale(size)
			xf.append(Transform3D(b, Vector3(p.x, h * 0.5 - 0.6, p.y)))
		x += GRID
	var mm := MultiMesh.new()
	mm.transform_format = MultiMesh.TRANSFORM_3D
	mm.use_custom_data = true
	mm.mesh = BoxMesh.new()
	mm.instance_count = xf.size()
	for i in xf.size():
		mm.set_instance_transform(i, xf[i])
		mm.set_instance_custom_data(i, Color(rng.randf(), rng.randf(), 0.0, 0.0))
	var mi := MultiMeshInstance3D.new()
	mi.multimesh = mm
	var m := ShaderMaterial.new()
	m.shader = SHADER
	mi.material_override = m
	mi.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(mi)


func _distance_outside(r: Rect2, p: Vector2) -> float:
	var d := Vector2(maxf(r.position.x - p.x, p.x - r.end.x), maxf(r.position.y - p.y, p.y - r.end.y))
	return maxf(d.x, d.y)


func _walls() -> void:
	var r := CITY.grow(WALL)
	var body := StaticBody3D.new()
	add_child(body)
	for w: Array in [[Vector3.RIGHT, -r.position.x], [Vector3.LEFT, r.end.x],
			[Vector3.BACK, -r.position.y], [Vector3.FORWARD, r.end.y]]:
		var shape := WorldBoundaryShape3D.new()
		shape.plane = Plane(w[0], -float(w[1]))
		var c := CollisionShape3D.new()
		c.shape = shape
		body.add_child(c)
