@tool
extends EditorScenePostImport
## Post-import step for painted characters: gives every surface the painterly shader with its
## painted atlas. A material named "holly_skin" in "holly.glb" uses "holly/holly_skin.png".

const SHADER: Shader = preload("res://assets/shaders/painterly_character.gdshader")


func _post_import(scene: Node) -> Object:
	var folder := get_source_file().get_basename()
	for node: MeshInstance3D in scene.find_children("*", "MeshInstance3D"):
		for i in node.mesh.get_surface_count():
			var texture_name := node.mesh.surface_get_material(i).resource_name
			var material := ShaderMaterial.new()
			material.resource_name = texture_name
			material.shader = SHADER
			material.set_shader_parameter("painted", load("%s/%s.png" % [folder, texture_name]))
			if texture_name.ends_with("_eye"):
				material.set_shader_parameter("self_light", 0.3)
				material.set_shader_parameter("stroke_breakup", 0.0)
				material.set_shader_parameter("rim_strength", 0.0)
			node.mesh.surface_set_material(i, material)
	return scene
