extends Node3D
## Swaps the city's flat Blender ground materials (tiny 32 px pixel textures
## that read as Roblox baseplates) for assets/shaders/ground.gdshader with
## photo-scanned CC0 PBR sets from Poly Haven (assets/textures/pbr, fetched
## by tools/textures/fetch_polyhaven.py) at real-world scale, keeping a hint of
## each district's colour. Matched by Blender material name, so rebuilding a
## district .glb needs no extra step.

@export var city: Node3D

const PBR := "res://assets/textures/pbr/"
const MACRO := "res://assets/textures/ground/macro.png"
const SHADER := preload("res://assets/shaders/ground.gdshader")
const FACADE := preload("res://assets/shaders/facade.gdshader")
const WINDOW := preload("res://assets/shaders/window.gdshader")
const FOLIAGE := preload("res://assets/shaders/foliage.gdshader")
const SIGN_TEXT := preload("res://assets/shaders/sign_text.gdshader")
const SIGNS := "res://assets/textures/signs/shop_signs.png"

## Leaf materials (exact Blender names) -> [share of blossoms, blossom colour,
## outline cut]. Boxes (hedges, beds) keep their outline.
const LEAVES := {
	&"Leaves": [0.0, Color.WHITE, 0.6], &"LS_Crown": [0.0, Color.WHITE, 0.6],
	&"FU_LeafMint": [0.0, Color.WHITE, 0.6], &"FU_LeafBlossom": [0.6, Color(1.0, 0.74, 0.86), 0.6],
	&"WH_Hedge": [0.0, Color.WHITE, 0.0], &"LS_Flowers": [0.4, Color(0.72, 0.56, 0.82), 0.0],
}

## Facade materials, matched by name prefix/pattern -> wall texture set.
## Checked in order; the first match wins.
const FACADES := [
	["RB_Brick", &"brick"], ["KG_Tower_", &"brick"],
	["BS_Skin", &"concrete_panels"], ["_Office_", &"concrete_panels"],
	["RB_Concrete", &"concrete_wall"], ["BS_Concrete", &"concrete_wall"], ["NO_Concrete", &"concrete_wall"],
	["ST_Ruin_", &"concrete_wall"], ["ST_Slab", &"concrete_wall"], ["BS_Chimney", &"brick"],
	["_Facade", &"plaster"], ["_HallFacade", &"plaster"],
	["WH_Villa_", &"plaster"], ["WH_Wall", &"plaster"],
	["_Shop", &"plaster"],
]

## Blender material name -> [texture set, tile metres, puddles, tint amount]
const KINDS := {
	&"Asphalt": [&"asphalt", 3.0, 0.55, 0.1], &"NO_Asphalt": [&"asphalt", 3.0, 0.55, 0.1],
	&"ST_CrackedAsphalt": [&"asphalt", 3.0, 0.7, 0.15], &"NA_Road": [&"asphalt", 3.0, 0.4, 0.1],
	&"Paving": [&"paving", 2.5, 0.3, 0.15], &"FU_Paving": [&"plaza_tiles", 3.0, 0.3, 0.35],
	&"FU_Walk": [&"paving", 2.5, 0.25, 0.25],
	&"KG_LanePaving": [&"cobble", 2.0, 0.35, 0.2], &"WH_Stone": [&"cobble", 2.5, 0.2, 0.2],
	&"NO_SkateConcrete": [&"concrete", 3.0, 0.3, 0.2], &"NO_RawConcrete": [&"concrete", 3.0, 0.35, 0.1],
	&"BS_Concrete": [&"concrete", 3.0, 0.4, 0.1], &"NO_Lot": [&"concrete", 3.0, 0.5, 0.1],
	&"RB_Yard": [&"concrete", 3.0, 0.5, 0.1], &"NO_Yard": [&"concrete", 3.0, 0.45, 0.1],
	&"Embankment": [&"concrete", 3.0, 0.0, 0.1],
	&"Grass": [&"grass", 2.5, 0.0, 0.1], &"WH_Lawn": [&"grass", 2.5, 0.0, 0.1],
	&"NA_ForestFloor": [&"grass", 2.5, 0.0, 0.2], &"FU_RoofGarden": [&"grass", 2.5, 0.0, 0.1],
	&"RoofFlat": [&"roof_gravel", 3.0, 0.15, 0.1],
}

## Everything else with a pixel texture (cornices, roofs, metal, wood props)
## gets a recoloured scan by keyword, first match; "" = keep the original.
const GENERIC := [
	["Ad_", ""], ["Holo", ""], ["Neon", ""], ["Graffiti", ""], ["Poster", ""], ["Clock", ""],
	["Leaf", ""], ["Leaves", ""], ["Pine", ""], ["Flower", ""], ["Blossom", ""], ["River", ""], ["Water", ""],
	["Pool", ""], ["Mascot", ""], ["Laundry", ""], ["Hedge", ""], ["Fire", ""], ["Tarp", ""],
	["Slate", "roof_tiles"], ["RoofSheet", "corrugated"], ["Corr", "corrugated"], ["Roof", "roof_tiles"],
	["Copper", "metal"], ["Patina", "metal"], ["Metal", "metal"], ["Container", "corrugated"],
	["Tank", "metal"], ["Silo", "metal"], ["Rail", "metal"], ["Crane", "metal"], ["Chrome", "metal"],
	["Shutter", "corrugated"], ["Garage", "corrugated"], ["Stack", "brick"], ["Chimney", "brick"],
	["Plank", "wood"], ["Wood", "wood"], ["Bench", "wood"], ["Deck", "wood"], ["Bark", "wood"],
	["Lacquer", "wood"], ["Awn", "plaster"], ["Canvas", "plaster"], ["Tent", "plaster"],
	["Brick", "brick"], ["Rock", "concrete_wall"], ["Stone", "concrete_wall"],
	# thin trim bands: a plain stone scan, the slab-wall scan shows off-centre seams on them
	["Cornice", "plaster"], ["Lintel", "plaster"], ["Trim", "plaster"],
]

## District lighting mood: weak warm street glow added to every PBR surface
## of that district (ground.gdshader warm_fill). pear: the trade center
## should sit in weak warm light.
const WARM := {
	&"trade_center": Color(1.0, 0.62, 0.32) * 0.3,
}

var _cache := {}   # original material -> ShaderMaterial
var _means := {}   # texture set -> mean linear luminance of its albedo
var _white: Texture2D


func _ready() -> void:
	var macro: Texture2D = load(MACRO)
	for mi in (city if city else self).find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		for i in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(i)
			if src == null:
				continue
			if not _cache.has(src):
				var n := StringName(src.resource_name)
				if KINDS.has(n):
					_cache[src] = _make(src, KINDS[n], macro)
				elif LEAVES.has(n):
					_cache[src] = _make_leaves(src, LEAVES[n])
				elif String(n).begins_with("K_"):
					_cache[src] = _make_kit(src as BaseMaterial3D, String(n), macro)
				else:
					var wall := _facade_set(src)
					if wall != &"":
						_cache[src] = _make_facade(src as BaseMaterial3D, wall)
					else:
						_cache[src] = _make_generic(src, macro)
			if _cache[src]:
				var sm := _cache[src] as ShaderMaterial
				if sm and sm.shader == SHADER:
					var d := _district(m)
					if WARM.has(d):
						sm.set_shader_parameter("warm_fill", WARM[d])
				m.set_surface_override_material(i, _cache[src])
			elif src is BaseMaterial3D:
				# single-sided Blender faces (awnings, arcades, roof overhangs)
				# vanish from below with back-face culling
				(src as BaseMaterial3D).cull_mode = BaseMaterial3D.CULL_DISABLED


## Name of the district .glb instance a mesh belongs to (a child of `city`).
func _district(n: Node) -> StringName:
	var root: Node = city if city else self
	while n and n.get_parent() and n.get_parent() != root:
		n = n.get_parent()
	return StringName(n.name) if n else &""


func _make(src: Material, spec: Array, macro: Texture2D) -> ShaderMaterial:
	var dir: String = PBR + String(spec[0]) + "/"
	var sm := ShaderMaterial.new()
	sm.shader = SHADER
	sm.set_shader_parameter("albedo_tex", load(dir + "albedo.jpg"))
	sm.set_shader_parameter("normal_tex", load(dir + "normal.jpg"))
	sm.set_shader_parameter("arm_tex", load(dir + "arm.jpg"))
	sm.set_shader_parameter("macro_tex", macro)
	sm.set_shader_parameter("tint", _tint(src))
	sm.set_shader_parameter("tile_m", spec[1])
	sm.set_shader_parameter("puddles", spec[2])
	sm.set_shader_parameter("tint_amount", spec[3])
	return sm


func _make_leaves(src: Material, spec: Array) -> ShaderMaterial:
	var sm := ShaderMaterial.new()
	sm.shader = FOLIAGE
	# the old crowns were teal blocks; pull them to a natural leaf green
	var leaf := _tint(src).lerp(Color(0.24, 0.36, 0.2), 0.6)
	sm.set_shader_parameter("leaf", leaf * (0.8 if spec[0] > 0.5 else 1.35))
	sm.set_shader_parameter("flowers", spec[0])
	sm.set_shader_parameter("flower", spec[1])
	sm.set_shader_parameter("ragged", spec[2])
	if src.resource_name == "LS_Flowers":
		sm.set_shader_parameter("cell_m", 0.09)
	return sm


## Facade-kit materials (tools/blender/city/kit.py): K_Wall_<set>_<hex>,
## K_Trim_<hex>, K_Glass, K_ShopGlass_<hex>, K_Door, K_Sign_<hex> (board),
## K_SignText_<hex> (glowing letters).
func _make_kit(src: BaseMaterial3D, n: String, macro: Texture2D) -> Material:
	var col := src.albedo_color
	if n.begins_with("K_Wall_") or n.begins_with("K_Trim_"):
		var wall_set := "concrete_wall"
		if n.begins_with("K_Wall_"):
			wall_set = n.trim_prefix("K_Wall_").rsplit("_", true, 1)[0]
		var dir := PBR + wall_set + "/"
		var sm := ShaderMaterial.new()
		sm.shader = SHADER
		sm.set_shader_parameter("albedo_tex", load(dir + "albedo.jpg"))
		sm.set_shader_parameter("normal_tex", load(dir + "normal.jpg"))
		sm.set_shader_parameter("arm_tex", load(dir + "arm.jpg"))
		sm.set_shader_parameter("macro_tex", macro)
		sm.set_shader_parameter("tint", col * 0.78)   # the Blender colours are daylight-bright
		sm.set_shader_parameter("recolor", 1.0)
		sm.set_shader_parameter("albedo_mean", _mean_lum(StringName(wall_set), dir + "albedo.jpg"))
		sm.set_shader_parameter("tile_m", 2.5 if wall_set == "brick" else 3.0)
		sm.set_shader_parameter("puddles", 0.0)
		sm.set_shader_parameter("macro_strength", 0.2)
		return sm
	if n.begins_with("K_Glass") or n.begins_with("K_ShopGlass"):
		var wm := ShaderMaterial.new()
		wm.shader = WINDOW
		if n.begins_with("K_ShopGlass"):
			wm.set_shader_parameter("shop", true)
			wm.set_shader_parameter("shop_light", col)
		return wm
	if n.begins_with("K_SignText_"):
		var tm := ShaderMaterial.new()
		tm.shader = SIGN_TEXT
		tm.set_shader_parameter("atlas", load(SIGNS))
		tm.set_shader_parameter("glow", col)
		return tm
	src.cull_mode = BaseMaterial3D.CULL_DISABLED
	return null


## Recoloured PBR scan for a leftover pixel-textured material (or null).
func _make_generic(src: Material, macro: Texture2D) -> Material:
	if not (src is BaseMaterial3D):
		return null
	var bm := src as BaseMaterial3D
	if bm.emission_enabled or bm.transparency != BaseMaterial3D.TRANSPARENCY_DISABLED:
		return null
	# textured materials fall back to concrete; plain-colour ones (props,
	# signs, trims) only get a PBR set when their name says what they are
	var pick := "concrete_wall" if bm.albedo_texture else ""
	for g in GENERIC:
		if src.resource_name.contains(g[0]):
			pick = g[1]
			break
	if pick == "":
		return null
	var dir := PBR + pick + "/"
	var sm := ShaderMaterial.new()
	sm.shader = SHADER
	sm.set_shader_parameter("albedo_tex", load(dir + "albedo.jpg"))
	sm.set_shader_parameter("normal_tex", load(dir + "normal.jpg"))
	sm.set_shader_parameter("arm_tex", load(dir + "arm.jpg"))
	sm.set_shader_parameter("macro_tex", macro)
	var tint := _tint(src)
	if bm.albedo_texture == null:
		tint *= 0.78   # plain Blender colours are daylight-bright, like the kit walls
	sm.set_shader_parameter("tint", tint)
	sm.set_shader_parameter("recolor", 1.0)
	sm.set_shader_parameter("albedo_mean", _mean_lum(StringName(pick), dir + "albedo.jpg"))
	sm.set_shader_parameter("tile_m", 2.0)
	sm.set_shader_parameter("puddles", 0.0)
	sm.set_shader_parameter("macro_strength", 0.15)
	return sm


func _facade_set(src: Material) -> StringName:
	if not (src is BaseMaterial3D) or (src as BaseMaterial3D).albedo_texture == null:
		return &""
	for f in FACADES:
		if src.resource_name.contains(f[0]):
			return f[1]
	return &""


func _make_facade(src: BaseMaterial3D, wall: StringName) -> ShaderMaterial:
	var dir: String = PBR + String(wall) + "/"
	var sm := ShaderMaterial.new()
	sm.shader = FACADE
	sm.set_shader_parameter("layout_tex", src.albedo_texture)
	sm.set_shader_parameter("albedo_tex", load(dir + "albedo.jpg"))
	sm.set_shader_parameter("normal_tex", load(dir + "normal.jpg"))
	sm.set_shader_parameter("arm_tex", load(dir + "arm.jpg"))
	sm.set_shader_parameter("albedo_mean", _mean_lum(wall, dir + "albedo.jpg"))
	sm.set_shader_parameter("wall_color", _wall_color(src.albedo_texture) * src.albedo_color)
	sm.set_shader_parameter("tile_m", 2.5 if wall == &"brick" else 3.0)
	if src.emission_enabled:
		if _white == null:
			var img := Image.create(1, 1, false, Image.FORMAT_RGB8)
			img.fill(Color.WHITE)
			_white = ImageTexture.create_from_image(img)
		sm.set_shader_parameter("emission_tex", src.emission_texture if src.emission_texture else _white)
		sm.set_shader_parameter("emission_color", src.emission)
		sm.set_shader_parameter("emission_energy", src.emission_energy_multiplier)
	return sm


## The wall colour of a facade texture: its most common colour (windows,
## bands and trims are smaller areas).
func _wall_color(tex: Texture2D) -> Color:
	var img := _plain_image(tex)
	if img == null:
		return Color(0.6, 0.6, 0.6)
	img.resize(48, 48, Image.INTERPOLATE_NEAREST)
	var counts := {}
	var sums := {}
	for y in img.get_height():
		for x in img.get_width():
			var c := img.get_pixel(x, y)
			var key := Vector3i(int(c.r * 15.0), int(c.g * 15.0), int(c.b * 15.0))
			counts[key] = counts.get(key, 0) + 1
			sums[key] = sums.get(key, Color(0, 0, 0, 0)) + c
	var best: Vector3i = counts.keys()[0]
	for k in counts:
		if counts[k] > counts[best]:
			best = k
	var avg: Color = sums[best] / float(counts[best])
	avg.a = 1.0
	return avg


func _mean_lum(tex_set: StringName, path: String) -> float:
	if not _means.has(tex_set):
		var img := _plain_image(load(path))
		var c := Color(0.35, 0.35, 0.35)
		if img:
			while img.get_width() > 1 or img.get_height() > 1:
				img.resize(maxi(img.get_width() >> 1, 1), maxi(img.get_height() >> 1, 1), Image.INTERPOLATE_BILINEAR)
			c = img.get_pixel(0, 0).srgb_to_linear()
		_means[tex_set] = maxf(c.get_luminance(), 0.02)
	return _means[tex_set]


func _plain_image(tex: Texture2D) -> Image:
	var img := tex.get_image() if tex else null
	if img == null:
		return null
	img = img.duplicate()
	if img.is_compressed():
		img.decompress()
	img.clear_mipmaps()
	return img


## Average colour of the original material (texture x albedo colour), a bit
## calmer: the old plates were very saturated.
func _tint(src: Material) -> Color:
	var c := Color(0.4, 0.4, 0.42)
	if src is BaseMaterial3D:
		var bm := src as BaseMaterial3D
		c = bm.albedo_color
		var tex := bm.albedo_texture
		if tex:
			var img := tex.get_image()
			if img:
				img = img.duplicate()
				if img.is_compressed():
					img.decompress()
				img.clear_mipmaps()
				# halve step by step: a single 512 -> 1 resize only samples the
				# centre texels (often a dark joint line), not the true average
				while img.get_width() > 1 or img.get_height() > 1:
					img.resize(maxi(img.get_width() >> 1, 1), maxi(img.get_height() >> 1, 1), Image.INTERPOLATE_BILINEAR)
				c *= img.get_pixel(0, 0)
	c.s *= 0.8
	return c
