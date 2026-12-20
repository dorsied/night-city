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

var _cache := {}   # original material -> ShaderMaterial


func _ready() -> void:
	var macro: Texture2D = load(MACRO)
	for mi in (city if city else self).find_children("*", "MeshInstance3D", true, false):
		var m := mi as MeshInstance3D
		if m.mesh == null:
			continue
		for i in m.mesh.get_surface_count():
			var src := m.mesh.surface_get_material(i)
			if src == null or not KINDS.has(StringName(src.resource_name)):
				continue
			if not _cache.has(src):
				_cache[src] = _make(src, KINDS[StringName(src.resource_name)], macro)
			m.set_surface_override_material(i, _cache[src])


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
					img.resize(maxi(img.get_width() / 2, 1), maxi(img.get_height() / 2, 1), Image.INTERPOLATE_BILINEAR)
				c *= img.get_pixel(0, 0)
	c.s *= 0.8
	return c
