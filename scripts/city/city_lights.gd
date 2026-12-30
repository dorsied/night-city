extends Node3D
## Real light for the city's fake lights. The district .glb files only carry
## glowing materials (street lamp heads, lanterns, sodium lamps, neon, shop
## windows and signs), which glow but light nothing around them. This finds the
## glowing pieces once at start (by Blender material name, then by connected
## mesh piece, since each district is merged into a few big meshes), and keeps a
## small pool of shadowless OmniLights on the ones nearest the camera.
##
## Cost: Forward+ bins lights into screen clusters, so unshadowed omni lights
## are cheap (a few ALU per lit pixel per light in its cluster); the pool size
## per Graphics preset ("lights") keeps it bounded. Lights fade out with
## distance (Light3D distance fade), so lights that move to a new spot when the
## camera walks on are never seen popping.

@export var city: Node3D

## Material name pattern -> [kind, light energy, range m, max piece size m].
## Checked in order; first match wins. Pieces bigger than the max size (long
## neon tubes, whole lit facades) are skipped.
const SOURCES := [
	["TC_Lantern", &"lamp", 6.0, 12.0, 2.5],
	["NeonWarm", &"lamp", 6.0, 12.0, 2.5],
	["NeonPink", &"neon", 2.5, 8.0, 3.0],
	["NeonMint", &"neon", 2.5, 8.0, 3.0],
	["NeonLav", &"neon", 2.5, 8.0, 3.0],
	["Lantern", &"lamp", 3.0, 9.0, 2.0],
	["NA_Lamp", &"lamp", 5.0, 12.0, 2.5],
	["Sodium", &"lamp", 5.5, 13.0, 3.0],
	["WH_Cold", &"lamp", 4.0, 11.0, 2.5],
	["NO_Fire", &"lamp", 4.0, 9.0, 3.0],
	["K_ShopGlass_", &"shop", 1.4, 8.0, 14.0],
	["K_SignText_", &"shop", 1.3, 7.0, 8.0],
]

## Pieces of the same kind closer than this are one light (lantern strings,
## sign + window of the same shop, a row of shop windows).
const MERGE_M := {&"lamp": 2.5, &"neon": 3.5, &"shop": 6.0}
const FADE_LENGTH := 18.0

var sources: Array[Dictionary] = []   # {pos, color, energy, range}
var _pool: Array[OmniLight3D] = []
var _assigned := {}                    # source index -> OmniLight3D
var _timer := 0.0
var _fade_begin := 70.0
var _last_at := Vector3.INF


func _ready() -> void:
	sources = find_sources(city if city else get_parent())
	var g := get_node_or_null(^"/root/Graphics")
	if g:
		g.changed.connect(func(_l: int) -> void: _apply_preset())
	_apply_preset()


func _apply_preset() -> void:
	var cap := 120
	_fade_begin = 70.0
	var g := get_node_or_null(^"/root/Graphics")
	if g:
		var p: Dictionary = g.preset()
		cap = int(p.get("lights", cap))
		_fade_begin = float(p.get("light_fade", _fade_begin))
	if RenderingServer.get_current_rendering_method() == "gl_compatibility":
		# Compatibility drops lights past this limit in no useful order;
		# keep room for the scene's own lights
		cap = mini(cap, int(ProjectSettings.get_setting("rendering/limits/opengl/max_renderable_lights", 32)) - 8)
	cap = mini(cap, sources.size())
	while _pool.size() > cap:
		var l: OmniLight3D = _pool.pop_back()
		l.queue_free()
	while _pool.size() < cap:
		var l := OmniLight3D.new()
		l.shadow_enabled = false
		l.light_specular = 0.6
		l.omni_attenuation = 1.2   # a bit flatter than inverse-square: wider pools
		l.distance_fade_enabled = true
		l.distance_fade_length = FADE_LENGTH
		l.light_bake_mode = Light3D.BAKE_DISABLED
		l.visible = false
		add_child(l)
		_pool.append(l)
	_assigned.clear()
	for l in _pool:
		l.visible = false
	_update()


func _process(delta: float) -> void:
	_timer += delta
	var cam := get_viewport().get_camera_3d()
	# re-pick every 0.75 s, or at once after a teleport
	if _timer >= 0.75 or (cam and cam.global_position.distance_squared_to(_last_at) > 900.0):
		_timer = 0.0
		_update()


func _update() -> void:
	if _pool.is_empty():
		return
	var cam := get_viewport().get_camera_3d()
	if cam == null:
		return
	var at := cam.global_position
	_last_at = at
	# only sources that can be seen lit are sorted (keeps this well under 1 ms)
	var reach := _fade_begin + FADE_LENGTH + 30.0
	reach *= reach
	var order: Array[int] = []
	var d2 := {}
	for i in sources.size():
		var d := at.distance_squared_to(sources[i].pos)
		if d < reach:
			order.append(i)
			d2[i] = d
	order.sort_custom(func(a: int, b: int) -> bool: return d2[a] < d2[b])
	var count := mini(_pool.size(), order.size())
	var want := {}
	for k in count:
		want[order[k]] = true
	# Lights whose source fell out of the nearest set are freed first...
	var free: Array[OmniLight3D] = []
	for si in _assigned.keys():
		if not want.has(si):
			free.append(_assigned[si])
			_assigned.erase(si)
	for l in _pool:
		if not l.visible:
			free.append(l)
	# ...and moved to the newly near ones.
	for si in want:
		if _assigned.has(si) or free.is_empty():
			continue
		var l: OmniLight3D = free.pop_back()
		var s: Dictionary = sources[si]
		l.global_position = s.pos
		l.light_color = s.color
		l.light_energy = s.energy
		l.omni_range = s.range
		l.visible = true
		_assigned[si] = l
	for l in free:
		l.visible = false
	# When the pool is full, lights are fully faded before the farthest one
	# in use, so a light that moves to a new source is never seen popping.
	var begin := _fade_begin
	if order.size() > count and count > 0:
		begin = clampf(sqrt(d2[order[count - 1]]) - FADE_LENGTH, 15.0, _fade_begin)
	for l in _pool:
		l.distance_fade_begin = begin


## Finds every light source piece under root (global positions).
static func find_sources(root: Node) -> Array[Dictionary]:
	var raw := {}   # kind -> Array of dicts
	for mi in root.find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		var xf := m.global_transform
		for i in m.mesh.get_surface_count():
			var mat := m.mesh.surface_get_material(i) as BaseMaterial3D
			if mat == null or not mat.emission_enabled:
				continue
			var spec: Array = []
			for s in SOURCES:
				if mat.resource_name.contains(s[0]):
					spec = s
					break
			if spec.is_empty():
				continue
			var col := mat.emission
			# lit glass is coloured by its albedo/shop colour; keep it warm and
			# not too saturated so pools read as light, not paint
			col = col.lerp(Color(1.0, 0.78, 0.55), 0.35 if spec[1] == &"shop" else 0.15)
			for piece in _pieces(m.mesh.surface_get_arrays(i), spec[4]):
				var c: Vector3 = xf * piece[0]
				var n: Vector3 = (xf.basis * piece[1]).normalized() if piece[1] != Vector3.ZERO else Vector3.ZERO
				if spec[1] == &"shop":
					# out in front of the window, low over the pavement
					var fwd := Vector3(n.x, 0.0, n.z)
					if fwd.length() < 0.3:
						continue
					c += fwd.normalized() * 2.2
					c.y = maxf(c.y - 0.6, 0.8)   # low: light the pavement, not the wall above
				elif spec[1] == &"lamp":
					c.y -= 0.45   # just under the lamp head, so it lights the ground
				var arr: Array = raw.get_or_add(spec[1], [])
				arr.append({pos = c, color = col, energy = spec[2], range = spec[3], w = 1.0})
	var out: Array[Dictionary] = []
	for kind in raw:
		out.append_array(_merge(raw[kind], MERGE_M[kind]))
	return out


## Connected pieces of a surface: [centre, summed normal] for each piece no
## bigger than max_size in any axis.
static func _pieces(arrays: Array, max_size: float) -> Array:
	var verts: PackedVector3Array = arrays[Mesh.ARRAY_VERTEX]
	var normals: PackedVector3Array = arrays[Mesh.ARRAY_NORMAL] if arrays[Mesh.ARRAY_NORMAL] != null else PackedVector3Array()
	var idx: PackedInt32Array = arrays[Mesh.ARRAY_INDEX] if arrays[Mesh.ARRAY_INDEX] != null else PackedInt32Array()
	var n := verts.size()
	var parent := PackedInt32Array()
	parent.resize(n)
	for v in n:
		parent[v] = v
	var find := func(a: int) -> int:
		while parent[a] != a:
			parent[a] = parent[parent[a]]
			a = parent[a]
		return a
	# split vertices at the same spot belong together
	var at := {}
	for v in n:
		var key := Vector3i((verts[v] * 50.0).round())
		if at.has(key):
			var ra: int = find.call(v)
			var rb: int = find.call(at[key])
			if ra != rb:
				parent[ra] = rb
		else:
			at[key] = v
	if idx.is_empty():
		idx.resize(n)
		for v in n:
			idx[v] = v
	for t in range(0, idx.size() - 2, 3):
		var r0: int = find.call(idx[t])
		for k in [1, 2]:
			var r: int = find.call(idx[t + k])
			if r != r0:
				parent[r] = r0
	var boxes := {}
	var nsum := {}
	for v in n:
		var r: int = find.call(v)
		if boxes.has(r):
			boxes[r] = (boxes[r] as AABB).expand(verts[v])
			nsum[r] += normals[v] if v < normals.size() else Vector3.ZERO
		else:
			boxes[r] = AABB(verts[v], Vector3.ZERO)
			nsum[r] = normals[v] if v < normals.size() else Vector3.ZERO
	var res := []
	for r in boxes:
		var b: AABB = boxes[r]
		if b.size[b.get_longest_axis_index()] <= max_size:
			res.append([b.get_center(), nsum[r]])
	return res


static func _merge(list: Array, dist: float) -> Array[Dictionary]:
	var cells := {}
	var out: Array[Dictionary] = []
	for s in list:
		var key := Vector3i((s.pos / dist).floor())
		var hit: Dictionary = {}
		for dx in [-1, 0, 1]:
			for dy in [-1, 0, 1]:
				for dz in [-1, 0, 1]:
					for o in cells.get(key + Vector3i(dx, dy, dz), []):
						if (o.pos as Vector3).distance_to(s.pos) < dist:
							hit = o
		if hit.is_empty():
			var d: Dictionary = s.duplicate()
			out.append(d)
			(cells.get_or_add(key, []) as Array).append(d)
		else:
			var w: float = hit.w
			hit.pos = (hit.pos * w + s.pos) / (w + 1.0)
			hit.color = (hit.color as Color).lerp(s.color, 1.0 / (w + 1.0))
			hit.energy = minf(maxf(hit.energy, s.energy) * 1.15, s.energy * 1.6)
			hit.w = w + 1.0
	for d in out:
		d.erase("w")
	return out
