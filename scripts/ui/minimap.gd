class_name Minimap
extends Control
## Bottom-right minimap: the stylised city (map_view.gdshader) turning with
## the camera, so up is where you look. Player arrow in the centre, spot chips,
## out-of-range spots as chevrons on the rim, a compass "N" riding the frame,
## and the current district's name on a plaque underneath.

const SIZE := 300.0
const INSET := 18.0               ## inner well of frame_dark (6 px * FRAME_SCALE)
const VIEW_RADIUS_M := 120.0      ## metres from the centre to the map's edge
const CHIP_R := 15.0

var _map: ColorRect
var _overlay: Control
var _district: PanelContainer
var _district_label: Label
var _district_id := &"?"
var _mat: ShaderMaterial
var _yaw := 0.0
var _center := Vector2.ZERO
var _facing := Vector2.UP
var _since_draw := 1.0


func _ready() -> void:
	mouse_filter = MOUSE_FILTER_IGNORE
	custom_minimum_size = Vector2(SIZE, SIZE)
	size = Vector2(SIZE, SIZE)

	var frame := Panel.new()
	frame.add_theme_stylebox_override("panel", UITheme.dark_style(0))
	frame.size = size
	frame.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(frame)

	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://scripts/ui/map_view.gdshader")
	_mat.set_shader_parameter("albedo_tex", load(CityMapData.ALBEDO))
	_mat.set_shader_parameter("height_tex", load(CityMapData.HEIGHT))
	_mat.set_shader_parameter("zone_tex", load(CityMapData.ZONE_TEX))
	var r := CityMapData.RECT
	_mat.set_shader_parameter("map_rect", Vector4(r.position.x, r.position.y, r.size.x, r.size.y))
	_mat.set_shader_parameter("corner", 0.04)
	_mat.set_shader_parameter("rim_shade", 0.55)
	_map = ColorRect.new()
	_map.material = _mat
	_map.position = Vector2(INSET, INSET)
	_map.size = size - Vector2(INSET, INSET) * 2
	_map.mouse_filter = MOUSE_FILTER_IGNORE
	add_child(_map)
	var view := VIEW_RADIUS_M * 2.0
	_mat.set_shader_parameter("view_m", Vector2(view, view))
	_mat.set_shader_parameter("px_per_m", _map.size.x / view)

	_overlay = Control.new()
	_overlay.size = size
	_overlay.mouse_filter = MOUSE_FILTER_IGNORE
	_overlay.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_overlay.draw.connect(_draw_overlay)
	add_child(_overlay)

	# district plaque, centred under the map
	_district = PanelContainer.new()
	_district.add_theme_stylebox_override("panel", UITheme.plaque_style())
	_district.mouse_filter = MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", UITheme.GAP_S)
	var pin := UITheme.icon_rect(&"location", 18, UITheme.PINK)
	pin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	h.add_child(pin)
	_district_label = UITheme.label("", UITheme.SIZE_SMALL, UITheme.CREAM_TEXT, UITheme.FONT_LABEL)
	h.add_child(_district_label)
	_district.add_child(h)
	add_child(_district)
	_district.hide()


## Height of the whole widget (map + district plaque), for the HUD layout.
static func total_height() -> float:
	return SIZE + UITheme.GAP_S + 44.0


func _process(delta: float) -> void:
	# The map moves slowly on screen: 30 updates a second are plenty, and none
	# while it is hidden (dialogue, rituals, full map open).
	_since_draw += delta
	if not is_visible_in_tree() or _since_draw < 1.0 / 30.0:
		return
	_since_draw = 0.0
	var p := Game.get_player()
	if p == null:
		return
	_center = Vector2(p.global_position.x, p.global_position.z)
	if p.has_node("CameraPivot"):
		_yaw = (p.get_node("CameraPivot") as Node3D).rotation.y
	if p.has_node("Model"):
		var my: float = (p.get_node("Model") as Node3D).rotation.y
		_facing = Vector2(-sin(my), -cos(my)).rotated(_yaw)
	_mat.set_shader_parameter("center_m", _center)
	_mat.set_shader_parameter("rotation", -_yaw)
	_overlay.queue_redraw()
	_update_district()


func _update_district() -> void:
	var id := CityMapData.zone_at(_center)
	if id == _district_id:
		return
	_district_id = id
	if _district.has_meta("tween"):
		(_district.get_meta("tween") as Tween).kill()
	var t := _district.create_tween()
	_district.set_meta("tween", t)
	if _district.visible:
		t.tween_property(_district, "modulate:a", 0.0, UITheme.FAST)
	t.tween_callback(func():
		if id == &"":
			_district.hide()
			return
		_district_label.text = CityMapData.NAMES[id]
		_district.reset_size()
		_district.position = Vector2((SIZE - _district.size.x) / 2, SIZE + UITheme.GAP_S + 6)
		_district.modulate.a = 0.0
		_district.show())
	if id != &"":
		t.tween_property(_district, "modulate:a", 1.0, UITheme.MEDIUM)
		t.parallel().tween_property(_district, "position:y", SIZE + UITheme.GAP_S, UITheme.MEDIUM) \
			.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)


## World XZ -> overlay position (may be outside the map).
func _to_local(w: Vector2) -> Vector2:
	var px_per_m := _map.size.x / (VIEW_RADIUS_M * 2.0)
	return _map.position + _map.size / 2 + (w - _center).rotated(_yaw) * px_per_m


func _draw_overlay() -> void:
	var c := _map.position + _map.size / 2
	var half := _map.size.x / 2

	# view cone: always up, since the map turns with the camera
	var cone := PackedVector2Array([c])
	for i in 9:
		cone.append(c + Vector2.UP.rotated(lerpf(-0.55, 0.55, i / 8.0)) * 78.0)
	_overlay.draw_colored_polygon(cone, Color(UITheme.CREAM, 0.07))

	var inner := half - CHIP_R - 6.0
	var placed: Array[Vector2] = []
	for spot in Game._spots:
		if not is_instance_valid(spot):
			continue
		var info := MapMarkers.spot_info(spot)
		var w := Vector2(spot.global_position.x, spot.global_position.z)
		var d := _to_local(w) - c
		var m := maxf(absf(d.x), absf(d.y))
		if m <= inner:
			MapMarkers.draw_chip(_overlay, c + d, CHIP_R, info)
		else:
			var edge := d * ((half - 16.0) / m)
			# slide along the rim so stacked arrows don't cover each other
			var along := Vector2(0, 1) if absf(d.x) > absf(d.y) else Vector2(1, 0)
			for tries in 4:
				var hit := false
				for q in placed:
					if q.distance_to(edge) < 26.0:
						hit = true
				if not hit:
					break
				edge += along * 26.0 * signf(along.dot(d) if along.dot(d) != 0.0 else 1.0)
				edge = edge.clamp(-Vector2(half - 16, half - 16), Vector2(half - 16, half - 16))
			placed.append(edge)
			MapMarkers.draw_edge_arrow(_overlay, c + edge, d.normalized(), info)

	MapMarkers.draw_player(_overlay, c, _facing, 12.0)

	# compass: "N" on the frame, where north is
	var north := Vector2(0, -1).rotated(_yaw)
	var nm := maxf(absf(north.x), absf(north.y))
	var npos := c + north * ((half + INSET * 0.5) / nm)
	_overlay.draw_circle(npos + Vector2(0, 2), 15.0, Color(UITheme.INK, 0.6))
	_overlay.draw_circle(npos, 15.0, UITheme.INK)
	_overlay.draw_circle(npos, 13.0, UITheme.CREAM)
	_overlay.draw_arc(npos, 13.0, 0, TAU, 24, UITheme.PINK, 2.0, true)
	var f := UITheme.FONT_TITLE
	var fs := 20
	var ts := f.get_string_size("N", HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	_overlay.draw_string(f, npos + Vector2(-ts.x / 2, f.get_ascent(fs) / 2 - 2), "N", HORIZONTAL_ALIGNMENT_LEFT, -1, fs, UITheme.PLUM)
