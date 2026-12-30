extends Node3D
## Gives every mesh of the city a static trimesh collider at load, so the
## player can walk the city (the .glb files come from Blender without
## collision). ~70k triangles over ~30 meshes: cheap for static bodies.
## Rebuilding a district .glb needs no extra step.

@export var city: Node3D


func _ready() -> void:
	for mi in (city if city else self).find_children("*", "MeshInstance3D", true, false):
		(mi as MeshInstance3D).create_trimesh_collision()
