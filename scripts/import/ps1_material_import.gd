@tool
extends EditorScenePostImport
## Post-import step for the low-poly city models made in Blender
## (tools/blender/city). The file keeps its old name because every .glb.import
## points at this path.
##
## The Blender textures are tiny (8-128 px) hand-made pixel patterns. Sampled
## with nearest filtering they read as Minecraft blocks and shimmer in the
## distance; plain linear filtering turns them to mush. So each embedded image
## is first enlarged (TEXEL_SCALE x, capped at MAX_SIZE) with a mix of
## nearest and cubic scaling, so the drawn shapes (windows, glyphs, tile lines)
## stay readable with soft, anti-aliased edges, then gets mipmaps, and every
## material samples it with linear + mipmaps + anisotropic filtering: clean up
## close, smooth and shimmer-free at a distance.

## How much to enlarge each texture before filtering. Higher = sharper texel
## edges up close (more memory). 1 = plain linear filtering.
const TEXEL_SCALE := 8
## Texel edge hardness: the nearest-neighbour part of the enlargement
## (1 = fully smooth, TEXEL_SCALE = fully hard pixel edges).
const SHARPNESS := 2
## Largest side an enlarged texture may reach.
const MAX_SIZE := 512


func _post_import(scene: Node) -> Object:
	var done := {}
	_fix(scene, done)
	return scene


func _fix(node: Node, done: Dictionary) -> void:
	if node is MeshInstance3D:
		var mesh: Mesh = node.mesh
		if mesh:
			for i in mesh.get_surface_count():
				var mat := mesh.surface_get_material(i)
				if mat is BaseMaterial3D:
					_fix_material(mat, done)
	for child in node.get_children():
		_fix(child, done)


func _fix_material(mat: BaseMaterial3D, done: Dictionary) -> void:
	mat.texture_filter = BaseMaterial3D.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS_ANISOTROPIC
	for slot in BaseMaterial3D.TEXTURE_MAX:
		var tex := mat.get_texture(slot)
		if tex == null:
			continue
		if not done.has(tex):
			done[tex] = _refine(tex)
		mat.set_texture(slot, done[tex])


## Returns a nearest-enlarged copy of the texture with mipmaps.
func _refine(tex: Texture2D) -> Texture2D:
	var img := tex.get_image()
	if img == null:
		return tex
	img = img.duplicate()
	if img.is_compressed():
		img.decompress()
	img.clear_mipmaps()
	var longest := maxi(img.get_width(), img.get_height())
	var k := clampi(floori(float(MAX_SIZE) / maxi(longest, 1)), 1, TEXEL_SCALE)
	if k > 1:
		# Blocky 2x first, then a smooth (cubic) enlargement: each texel keeps a
		# flat centre but its edges blend over ~half a texel, so drawn shapes
		# stay readable without hard Minecraft squares.
		var w := img.get_width()
		var h := img.get_height()
		var hard := mini(SHARPNESS, k)
		img.resize(w * hard, h * hard, Image.INTERPOLATE_NEAREST)
		img.resize(w * k, h * k, Image.INTERPOLATE_CUBIC)
	img.generate_mipmaps()
	var out := ImageTexture.create_from_image(img)
	out.resource_name = tex.resource_name
	return out
