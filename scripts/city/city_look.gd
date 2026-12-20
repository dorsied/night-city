extends Node3D
## Swaps the city's flat Blender ground materials (tiny 32 px pixel textures
## that read as Roblox baseplates) for assets/shaders/ground.gdshader: real
## tiling asphalt / paving / concrete / grass / roof detail in world space,
## tinted with the original material's colour so every district keeps its
## palette. Textures come from tools/textures/make_ground_textures.py.
## Rebuilding a district .glb needs no extra step: materials are matched by name.

@export var city: Node3D

const DIR := "res://assets/textures/ground/"
const SHADER := preload("res://assets/shaders/ground.gdshader")

## Blender material name -> [kind, tile metres, puddles]
const KINDS := {
	&"Asphalt": [&"asphalt", 4.0, 0.55], &"NO_Asphalt": [&"asphalt", 4.0, 0.55],
	&"ST_CrackedAsphalt": [&"asphalt", 4.0, 0.7], &"NA_Road": [&"asphalt", 4.0, 0.4],
	&"Paving": [&"paving", 4.0, 0.3], &"FU_Paving": [&"paving", 3.0, 0.3],
	&"KG_LanePaving": [&"paving", 2.5, 0.35], &"FU_Walk": [&"paving", 4.0, 0.25],
	&"WH_Stone": [&"paving", 5.0, 0.2],
	&"NO_SkateConcrete": [&"concrete", 6.0, 0.3], &"NO_RawConcrete": [&"concrete", 6.0, 0.35],
	&"BS_Concrete": [&"concrete", 6.0, 0.4], &"NO_Lot": [&"concrete", 6.0, 0.5],
	&"RB_Yard": [&"concrete", 6.0, 0.5], &"NO_Yard": [&"concrete", 6.0, 0.45],
	&"Embankment": [&"concrete", 5.0, 0.0],
	&"Grass": [&"grass", 3.0, 0.0], &"WH_Lawn": [&"grass", 3.0, 0.0],
	&"NA_ForestFloor": [&"grass", 3.0, 0.0], &"FU_RoofGarden": [&"grass", 3.0, 0.0],
	&"RoofFlat": [&"roof", 4.0, 0.15],
}

var _cache := {}   # original material -> ShaderMaterial


func _ready() -> void:
	var macro: Texture2D = load(DIR + "macro.png")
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
	var kind: StringName = spec[0]
	var sm := ShaderMaterial.new()
	sm.shader = SHADER
	sm.set_shader_parameter("detail_tex", load(DIR + "%s_albedo.png" % kind))
	sm.set_shader_parameter("normal_tex", load(DIR + "%s_normal.png" % kind))
	sm.set_shader_parameter("macro_tex", macro)
	sm.set_shader_parameter("tint", _tint(src))
	sm.set_shader_parameter("tile_m", spec[1])
	sm.set_shader_parameter("puddles", spec[2])
	# tile joints are drawn strongly in the texture; soften them on paving
	sm.set_shader_parameter("detail_contrast", 0.7 if kind == &"paving" else 1.0)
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
