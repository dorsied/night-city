extends Node
## Bakes the art for the minimap and the full map (M) from the real city.
##
## Re-bake whenever the city .glb files change (needs a GPU or xvfb):
##   xvfb-run -s "-screen 0 1920x1080x24" godot --path . --rendering-driver opengl3 \
##       res://tools/map/bake_city_map.tscn
##   godot --headless --path . --import      # pick up the new PNGs
## (On a desktop just open this scene in the editor and press F6.)
##
## Writes three top-down images over CityMapData.RECT (north = up):
##   assets/ui/map/city_albedo.png  unlit colour of the city (orthographic)
##   assets/ui/map/city_height.png  height of the top surface, 0..HEIGHT_RANGE m
##   assets/ui/map/city_zones.png   district index (i + 1) * 20, 0 outside
## scripts/ui/map_view.gdshader stylises them into the night map at runtime.

const WIDTH := 3072
const HEIGHT_RANGE := 64.0
const OUT := "res://assets/ui/map/"
const CITY := "res://scenes/city/city_districts.tscn"
const HEIGHT_SHADER := """
shader_type spatial;
render_mode unshaded, cull_disabled;
uniform float range_m = 64.0;
varying float world_y;
void vertex() { world_y = (MODEL_MATRIX * vec4(VERTEX, 1.0)).y; }
void fragment() { ALBEDO = vec3(clamp((world_y + 1.0) / range_m, 0.0, 1.0)); }
"""


func _ready() -> void:
	var rect := CityMapData.RECT
	var size := Vector2i(WIDTH, roundi(WIDTH * rect.size.y / rect.size.x))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))

	# --- 3D: albedo + height ---------------------------------------------------
	var vp := SubViewport.new()
	vp.size = size
	vp.own_world_3d = true
	vp.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	vp.msaa_3d = Viewport.MSAA_4X
	add_child(vp)
	var env := WorldEnvironment.new()
	env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR
	env.environment.background_color = Color(0.05, 0.04, 0.08)
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.environment.ambient_light_color = Color.WHITE
	vp.add_child(env)
	var city: Node3D = load(CITY).instantiate()
	vp.add_child(city)
	var cam := Camera3D.new()
	cam.projection = Camera3D.PROJECTION_ORTHOGONAL
	cam.keep_aspect = Camera3D.KEEP_WIDTH
	cam.size = rect.size.x
	cam.near = 1.0
	cam.far = 800.0
	cam.position = Vector3(rect.get_center().x, 400.0, rect.get_center().y)
	cam.rotation_degrees = Vector3(-90, 0, 0)   # look down, -Z (north) is up
	vp.add_child(cam)
	cam.current = true

	vp.debug_draw = Viewport.DEBUG_DRAW_UNSHADED
	await _frames(8)
	_save(vp.get_texture().get_image(), "city_albedo.png")

	vp.debug_draw = Viewport.DEBUG_DRAW_DISABLED
	vp.msaa_3d = Viewport.MSAA_DISABLED
	var sh := Shader.new()
	sh.code = HEIGHT_SHADER
	var hm := ShaderMaterial.new()
	hm.shader = sh
	hm.set_shader_parameter("range_m", HEIGHT_RANGE)
	for g in city.find_children("*", "GeometryInstance3D", true, false):
		(g as GeometryInstance3D).material_override = hm
	await _frames(8)
	var himg := vp.get_texture().get_image()
	himg.convert(Image.FORMAT_L8)
	_save(himg, "city_height.png")
	vp.queue_free()

	# --- 2D: district index -------------------------------------------------------
	var zv := SubViewport.new()
	zv.size = size
	zv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	zv.transparent_bg = false
	add_child(zv)
	var bg := ColorRect.new()
	bg.color = Color.BLACK
	bg.size = size
	zv.add_child(bg)
	var zones := CityMapData.zones()
	var scale := float(size.x) / rect.size.x
	for i in CityMapData.ZONE_IDS.size():
		var poly := Polygon2D.new()
		var pts := PackedVector2Array()
		for p in zones[CityMapData.ZONE_IDS[i]]:
			pts.append((p - rect.position) * scale)
		poly.polygon = pts
		poly.color = Color8((i + 1) * 20, (i + 1) * 20, (i + 1) * 20)
		zv.add_child(poly)
	await _frames(4)
	var zimg := zv.get_texture().get_image()
	zimg.convert(Image.FORMAT_L8)
	_save(zimg, "city_zones.png")
	print("bake_city_map: done ", size)
	get_tree().quit()


func _frames(n: int) -> void:
	for i in n:
		await RenderingServer.frame_post_draw


func _save(img: Image, file: String) -> void:
	var err := img.save_png(OUT + file)
	print("bake_city_map: ", file, " ", img.get_size(), " err=", err)
