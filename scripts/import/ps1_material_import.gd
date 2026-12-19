@tool
extends EditorScenePostImport
## Post-import step for the PS1-style models made in Blender:
## nearest-neighbour texture filtering so the small hand-made textures stay
## crisp texels instead of being blurred. Applied to every imported material.


func _post_import(scene: Node) -> Object:
	_fix(scene)
	return scene


func _fix(node: Node) -> void:
	if node is MeshInstance3D:
		var mesh: Mesh = node.mesh
		if mesh:
			for i in mesh.get_surface_count():
				var mat := mesh.surface_get_material(i)
				if mat is BaseMaterial3D:
					mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_NEAREST
	for child in node.get_children():
		_fix(child)
