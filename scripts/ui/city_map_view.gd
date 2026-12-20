class_name CityMapView
extends Control
## The full map (M): the stylised city in a carved frame with district names,
## every spot as an icon chip with its label, you with your facing, and a
## legend. Wheel zooms around the cursor, drag pans, Space centres on you.
## M or Esc closes. Opening pauses the night (Game._set_busy) like a dialogue.

signal opened
signal closed

const ZOOM_MAX := 5.0              ## times the "whole city" zoom
const LEGEND_W := 400.0
const CHIP_R := 19.0
## Long names break onto two lines on the map.
const MAP_NAMES := {&"what_in_the_hell_is_this": "What in the hell\nis this"}

var is_open := false

var _dim: ColorRect
var _panel: PanelContainer
var _area: Control
var _map: ColorRect
var _overlay: Control
var _mat: ShaderMaterial
var _legend: VBoxContainer
var _tween: Tween

var _zoom := 1.0                   ## px per metre (shown)
var _zoom_target := 1.0
var _center := Vector2.ZERO        ## world XZ at the middle of the area (shown)
var _center_target := Vector2.ZERO
var _dragging := false
var _hover_zone := &""
var _time := 0.0


func _ready() -> void:
	set_anchors_preset(PRESET_FULL_RECT)
	mouse_filter = MOUSE_FILTER_STOP
	_build()
	hide()


# --- open / close -------------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if event.is_action_pressed("map") and not event.is_echo():
		if is_open:
			get_viewport().set_input_as_handled()
			close()
		elif not Game.busy and not Game.ended and Game.get_player() != null:
			get_viewport().set_input_as_handled()
			open()
	elif is_open and event.is_action_pressed("ui_cancel"):
		get_viewport().set_input_as_handled()
		close()
	elif is_open and event is InputEventKey and event.pressed and not event.echo \
			and event.physical_keycode == KEY_SPACE:
		get_viewport().set_input_as_handled()
		center_on_player()


func open() -> void:
	if is_open:
		return
	is_open = true
	Game._set_busy(true)
	_fill_legend()
	show()
	size = get_parent_control().size if get_parent_control() else get_viewport_rect().size
	_layout()
	opened.emit()
	_animate(true)


func close() -> void:
	if not is_open:
		return
	is_open = false
	_dragging = false
	_animate(false)
	Game._set_busy(false)
	closed.emit()


func _animate(on: bool) -> void:
	if _tween:
		_tween.kill()
	_panel.pivot_offset = _panel.size / 2
	if on:
		_dim.color.a = 0.0
		_panel.modulate.a = 0.0
		_panel.scale = Vector2(0.94, 0.94)
	_tween = create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC)
	_tween.set_ease(Tween.EASE_OUT if on else Tween.EASE_IN)
	_tween.tween_property(_dim, "color:a", 0.72 if on else 0.0, UITheme.MEDIUM)
	_tween.tween_property(_panel, "modulate:a", 1.0 if on else 0.0, UITheme.MEDIUM)
	_tween.tween_property(_panel, "scale", Vector2.ONE if on else Vector2(0.96, 0.96), UITheme.MEDIUM) \
		.set_trans(Tween.TRANS_BACK if on else Tween.TRANS_CUBIC)
	if not on:
		_tween.chain().tween_callback(hide)


# --- view ----------------------------------------------------------------------------

func center_on_player() -> void:
	_center_target = _player_xz()
	_clamp_view()


func _player_xz() -> Vector2:
	var p := Game.get_player()
	return Vector2(p.global_position.x, p.global_position.z) if p else CityMapData.RECT.get_center()


func _fit_zoom() -> float:
	var r := CityMapData.RECT
	return minf(_area.size.x / r.size.x, _area.size.y / r.size.y)


## Starts a bit closer than the whole city so the streets read; wheel out for all.
func _fit(start := false) -> void:
	_zoom_target = _fit_zoom() * (1.6 if start else 1.0)


func _clamp_view() -> void:
	var fit := _fit_zoom()
	if fit <= 0.0:
		return
	_zoom_target = clampf(_zoom_target, fit, fit * ZOOM_MAX)
	var r := CityMapData.RECT
	var half := _area.size / _zoom_target / 2.0
	for i in 2:
		var lo := r.position[i] + half[i]
		var hi := r.end[i] - half[i]
		_center_target[i] = r.get_center()[i] if lo > hi else clampf(_center_target[i], lo, hi)


func _process(delta: float) -> void:
	if not visible or _area.size.x < 10.0:
		return
	_time += delta
	var k := 1.0 - exp(-14.0 * delta)
	_zoom = lerpf(_zoom, _zoom_target, k)
	_center = _center.lerp(_center_target, k)
	_mat.set_shader_parameter("center_m", _center)
	_mat.set_shader_parameter("view_m", _area.size / _zoom)
	_mat.set_shader_parameter("px_per_m", _zoom)
	var hz := _hover_zone if _hover_zone != &"" else CityMapData.zone_at(_player_xz())
	_mat.set_shader_parameter("highlight_zone", CityMapData.ZONE_IDS.find(hz) + 1)
	_overlay.queue_redraw()


func _to_screen(w: Vector2) -> Vector2:
	return _area.size / 2 + (w - _center) * _zoom


func _to_world(s: Vector2, zoom := _zoom, center := _center) -> Vector2:
	return center + (s - _area.size / 2) / zoom


func _on_area_input(event: InputEvent) -> void:
	if event is InputEventMouseButton:
		var mb := event as InputEventMouseButton
		if mb.pressed and (mb.button_index == MOUSE_BUTTON_WHEEL_UP or mb.button_index == MOUSE_BUTTON_WHEEL_DOWN):
			# zoom around the cursor: keep the world point under it in place
			var before := _to_world(mb.position, _zoom_target, _center_target)
			_zoom_target *= 1.2 if mb.button_index == MOUSE_BUTTON_WHEEL_UP else 1.0 / 1.2
			var fit := _fit_zoom()
			_zoom_target = clampf(_zoom_target, fit, fit * ZOOM_MAX)
			_center_target = before - (mb.position - _area.size / 2) / _zoom_target
			_clamp_view()
		elif mb.button_index in [MOUSE_BUTTON_LEFT, MOUSE_BUTTON_RIGHT, MOUSE_BUTTON_MIDDLE]:
			_dragging = mb.pressed
			_area.mouse_default_cursor_shape = CURSOR_DRAG if _dragging else CURSOR_ARROW
	elif event is InputEventMouseMotion:
		var mm := event as InputEventMouseMotion
		if _dragging:
			_center_target -= mm.relative / _zoom_target
			_center = _center_target if (_center - _center_target).length() > 200 else _center
			_clamp_view()
		_hover_zone = CityMapData.zone_at(_to_world(mm.position))


# --- drawing ----------------------------------------------------------------------

func _draw_overlay() -> void:
	# Nothing to draw until the map has a real size and zoom (first frame / hidden):
	# a 0 or NaN zoom would turn every font size into 0 and spam font-cache errors.
	var fit := _fit_zoom()
	if not is_visible_in_tree() or fit <= 0.0 or _zoom <= 0.0 or _area.size.x < 10.0:
		return
	var zf := _zoom / fit   # 1 = whole city

	# district names: spaced small caps along the district's grid
	var font := UITheme.FONT_LABEL
	var fs := int(round(clampf(19.0 * pow(zf, 0.45), 19.0, 32.0)))
	var spacing := fs * 0.32
	for id in CityMapData.ZONE_IDS:
		var pos := _to_screen(CityMapData.label_pos(id))
		if not Rect2(Vector2.ZERO, _area.size).grow(200).has_point(pos):
			continue
		var text: String = MAP_NAMES.get(id, CityMapData.NAMES[id])
		var lines := text.to_upper().split("\n")
		var hot := id == _hover_zone
		var col := Color(UITheme.CREAM, 0.92) if hot else Color(UITheme.LAVENDER.lightened(0.25), 0.78)
		_overlay.draw_set_transform(pos, CityMapData.label_angle(id), Vector2.ONE)
		var lh := font.get_height(fs) * 0.95
		for li in lines.size():
			var y := (li - (lines.size() - 1) / 2.0) * lh
			_draw_spaced(lines[li], font, fs, spacing, Vector2(0, y), col)
		_overlay.draw_set_transform_matrix(Transform2D.IDENTITY)

	# spots: chips + labels
	var r := CHIP_R * clampf(pow(zf, 0.25), 1.0, 1.35)
	var mouse := _overlay.get_local_mouse_position()
	for spot in Game._spots:
		if not is_instance_valid(spot):
			continue
		var info := MapMarkers.spot_info(spot)
		var p := _to_screen(Vector2(spot.global_position.x, spot.global_position.z))
		var hover := p.distance_to(mouse) < r + 4
		var rr := r * (1.15 if hover else 1.0)
		MapMarkers.draw_chip(_overlay, p, rr, info)
		var title: String = info.title
		var tcol: Color = UITheme.CREAM_TEXT if info.known else UITheme.MUTED
		_draw_centered(title, UITheme.FONT_TITLE, 20, p + Vector2(0, rr + 22), tcol)
		if hover or zf > 1.9:
			_draw_centered(info.sub, UITheme.FONT_ITALIC, 16, p + Vector2(0, rr + 42), UITheme.MUTED)

	# you
	var pl := Game.get_player()
	if pl:
		var pp := _to_screen(_player_xz())
		var pulse := fmod(_time, 1.6) / 1.6
		_overlay.draw_arc(pp, 14.0 + pulse * 26.0, 0, TAU, 40, Color(UITheme.PINK, 0.55 * (1.0 - pulse)), 2.5, true)
		var dir := Vector2.UP
		if pl.has_node("Model"):
			var my: float = (pl.get_node("Model") as Node3D).rotation.y
			dir = Vector2(-sin(my), -cos(my))
		MapMarkers.draw_player(_overlay, pp, dir, 15.0)
		_draw_centered("You", UITheme.FONT_TITLE, 20, pp + Vector2(0, -30), UITheme.PINK.lightened(0.25))

	# compass rose, bottom-right of the map
	_draw_compass(Vector2(_area.size.x - 52, _area.size.y - 58))
	# scale bar, bottom-left
	_draw_scale(Vector2(28, _area.size.y - 30))
	# inner rim of the map well
	_overlay.draw_rect(Rect2(Vector2(1.5, 1.5), _area.size - Vector2(3, 3)), Color(UITheme.LAVENDER, 0.35), false, 2.0)


func _draw_spaced(text: String, font: Font, fs: int, spacing: float, center: Vector2, col: Color) -> void:
	if fs <= 0:
		return
	var widths: Array[float] = []
	var total := 0.0
	for ch in text:
		var w := font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		widths.append(w)
		total += w + spacing
	total -= spacing
	var x := center.x - total / 2
	var y := center.y + font.get_ascent(fs) / 2 - 2
	for i in text.length():
		var at := Vector2(x, y)
		_overlay.draw_string_outline(font, at, text[i], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 7, Color(UITheme.INK, 0.85))
		_overlay.draw_string(font, at, text[i], HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)
		x += widths[i] + spacing


func _draw_centered(text: String, font: Font, fs: int, at: Vector2, col: Color) -> void:
	if fs <= 0:
		return
	var w := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
	var p := Vector2(at.x - w / 2, at.y)
	_overlay.draw_string_outline(font, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 6, UITheme.INK)
	_overlay.draw_string(font, p, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, col)


func _draw_compass(c: Vector2) -> void:
	_overlay.draw_circle(c + Vector2(0, 3), 30, Color(UITheme.INK, 0.5))
	_overlay.draw_circle(c, 30, UITheme.INK)
	_overlay.draw_circle(c, 28, UITheme.PLUM_DARK)
	_overlay.draw_arc(c, 24, 0, TAU, 40, Color(UITheme.LAVENDER, 0.5), 1.5, true)
	for i in 4:
		var a := i * PI / 2
		var tip := Vector2.UP.rotated(a) * 22
		var side := Vector2.RIGHT.rotated(a) * 5
		var col := UITheme.PINK if i == 0 else UITheme.LAVENDER
		_overlay.draw_colored_polygon(PackedVector2Array([c + tip, c + side, c - side]), col)
	_overlay.draw_circle(c, 3, UITheme.CREAM)
	_draw_centered("N", UITheme.FONT_TITLE, 20, c + Vector2(0, -36), UITheme.CREAM)


func _draw_scale(at: Vector2) -> void:
	var metres := 10.0
	for m in [10.0, 20.0, 50.0, 100.0, 200.0]:
		if m * _zoom <= 190.0:
			metres = m
	var w := metres * _zoom
	var bar := Rect2(at + Vector2(0, -6), Vector2(w, 6))
	_overlay.draw_rect(bar.grow(2), UITheme.INK)
	_overlay.draw_rect(Rect2(bar.position, Vector2(w / 2, 6)), UITheme.CREAM)
	_overlay.draw_rect(Rect2(bar.position + Vector2(w / 2, 0), Vector2(w / 2, 6)), UITheme.PLUM)
	var f := UITheme.FONT_ITALIC
	var t := "%d m" % metres
	_overlay.draw_string_outline(f, at + Vector2(w + 12, 2), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, 5, UITheme.INK)
	_overlay.draw_string(f, at + Vector2(w + 12, 2), t, HORIZONTAL_ALIGNMENT_LEFT, -1, 18, UITheme.CREAM_TEXT)


# --- legend ----------------------------------------------------------------------

func _fill_legend() -> void:
	for c in _legend.get_children():
		_legend.remove_child(c)
		c.queue_free()
	_legend.add_child(_legend_heading("Legend"))
	_legend.add_child(_legend_row(func(ci: Control):
		MapMarkers.draw_player(ci, ci.size / 2, Vector2.UP, 12.0, 0.6), "You", "the arrow shows where you face", UITheme.PINK.lightened(0.2)))
	for spot in _sorted_spots():
		var info := MapMarkers.spot_info(spot)
		var sub: String = info.sub
		var id := spot.community_id
		if Game.communities.has(id):
			sub = "%s · trust %d" % [Game.trust.get_level(id), Game.trust.get_value(id)] if info.known else "not met yet"
		var col: Color = (info.color as Color).lightened(0.1) if info.known else UITheme.MUTED
		_legend.add_child(_legend_row(func(ci: Control): MapMarkers.draw_chip(ci, ci.size / 2, 15.0, info), info.title, sub, col))
	_legend.add_child(_divider())
	var demo := {icon = &"location", color = UITheme.LAVENDER, known = true}
	_legend.add_child(_legend_row(func(ci: Control):
		MapMarkers.draw_chip(ci, ci.size / 2, 15.0, demo.merged({visited = true})), "Visited", "solid ring", UITheme.CREAM_TEXT, true))
	_legend.add_child(_legend_row(func(ci: Control):
		MapMarkers.draw_chip(ci, ci.size / 2, 15.0, demo.merged({visited = false})), "Not visited yet", "dashed ring", UITheme.CREAM_TEXT, true))
	_legend.add_child(_legend_row(func(ci: Control):
		ci.draw_rect(Rect2(4, ci.size.y / 2 - 9, ci.size.x - 8, 18), UITheme.PLUM)
		ci.draw_line(Vector2(ci.size.x / 2, ci.size.y / 2 - 9), Vector2(ci.size.x / 2, ci.size.y / 2 + 9), Color(UITheme.CREAM, 0.8), 2.0), "District border", "", UITheme.CREAM_TEXT, true))
	var spacer := Control.new()
	spacer.size_flags_vertical = SIZE_EXPAND_FILL
	_legend.add_child(spacer)
	var here := CityMapData.zone_at(_player_xz())
	if here != &"":
		var where := HBoxContainer.new()
		where.add_theme_constant_override("separation", UITheme.GAP_S)
		where.add_child(UITheme.icon_rect(&"location", 22, UITheme.PINK))
		where.add_child(UITheme.label("You are in " + CityMapData.NAMES[here], UITheme.SIZE_SMALL, UITheme.CREAM_TEXT, UITheme.FONT_ITALIC))
		_legend.add_child(where)
	var btn := Button.new()
	btn.text = "Centre on me"
	btn.icon = UITheme.icon(&"locate")
	btn.expand_icon = false
	btn.add_theme_constant_override("icon_max_width", 26)
	btn.add_theme_color_override("icon_normal_color", UITheme.INK)
	btn.add_theme_color_override("icon_hover_color", UITheme.INK)
	btn.add_theme_color_override("icon_pressed_color", UITheme.INK)
	btn.focus_mode = FOCUS_NONE
	btn.custom_minimum_size = Vector2(0, 56)
	btn.pressed.connect(center_on_player)
	_legend.add_child(btn)


func _sorted_spots() -> Array[CommunitySpot]:
	var order := {Game.DORM: 0, &"plaza": 99}
	var list: Array[CommunitySpot] = []
	for s in Game._spots:
		if is_instance_valid(s):
			list.append(s)
	list.sort_custom(func(a, b): return order.get(a.community_id, 10) < order.get(b.community_id, 10))
	return list


func _legend_heading(text: String) -> Control:
	var l := UITheme.label(text, UITheme.SIZE_LABEL, UITheme.LAVENDER, UITheme.FONT_TITLE)
	return l


func _divider() -> Control:
	var d := ColorRect.new()
	d.color = Color(UITheme.LAVENDER, 0.25)
	d.custom_minimum_size = Vector2(0, 2)
	return d


func _legend_row(painter: Callable, title: String, sub: String, color: Color, compact := false) -> Control:
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", UITheme.GAP_M)
	var icon := Control.new()
	icon.custom_minimum_size = Vector2(40, 36 if compact else 42)
	icon.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	icon.draw.connect(func(): painter.call(icon))
	icon.size_flags_vertical = SIZE_SHRINK_CENTER
	h.add_child(icon)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -6)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	if compact:
		var line := UITheme.label(title, UITheme.SIZE_SMALL, color, UITheme.FONT_BODY)
		if sub != "":
			line.text = title + "  ·  " + sub
		v.add_child(line)
	else:
		v.add_child(UITheme.label(title, UITheme.SIZE_SMALL + 2, color, UITheme.FONT_TITLE))
		if sub != "":
			v.add_child(UITheme.label(sub, UITheme.SIZE_SMALL - 3, UITheme.MUTED, UITheme.FONT_ITALIC))
	h.add_child(v)
	return h


# --- building ------------------------------------------------------------------------

func _build() -> void:
	_dim = ColorRect.new()
	_dim.color = Color(UITheme.INK, 0.0)
	_dim.set_anchors_preset(PRESET_FULL_RECT)
	_dim.mouse_filter = MOUSE_FILTER_STOP
	add_child(_dim)

	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", UITheme.dark_style(UITheme.GAP_L + 4))
	add_child(_panel)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", UITheme.GAP_M)
	_panel.add_child(v)

	# header: icon + title, hint on the right
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", UITheme.GAP_S + 4)
	var ic := UITheme.icon_rect(&"location", 36, UITheme.PINK)
	ic.size_flags_vertical = SIZE_SHRINK_CENTER
	head.add_child(ic)
	head.add_child(UITheme.label("Map of the city", UITheme.SIZE_HEADING + 4, UITheme.PINK, UITheme.FONT_TITLE))
	var sp := Control.new()
	sp.size_flags_horizontal = SIZE_EXPAND_FILL
	head.add_child(sp)
	head.add_child(_keycap("M"))
	var hint := UITheme.label("close  ·  drag to pan  ·  wheel to zoom  ·  ", UITheme.SIZE_SMALL, UITheme.MUTED, UITheme.FONT_ITALIC)
	hint.size_flags_vertical = SIZE_SHRINK_CENTER
	head.add_child(hint)
	head.add_child(_keycap("Space"))
	var hint2 := UITheme.label("find me", UITheme.SIZE_SMALL, UITheme.MUTED, UITheme.FONT_ITALIC)
	hint2.size_flags_vertical = SIZE_SHRINK_CENTER
	head.add_child(hint2)
	v.add_child(head)

	var body := HBoxContainer.new()
	body.add_theme_constant_override("separation", UITheme.GAP_L)
	body.size_flags_vertical = SIZE_EXPAND_FILL
	v.add_child(body)

	# map well: ink border around the clipped map
	var well := PanelContainer.new()
	var ws := StyleBoxFlat.new()
	ws.bg_color = UITheme.PLUM_DARK
	ws.border_color = UITheme.INK
	ws.set_border_width_all(4)
	ws.set_content_margin_all(4)
	well.add_theme_stylebox_override("panel", ws)
	well.size_flags_horizontal = SIZE_EXPAND_FILL
	well.size_flags_vertical = SIZE_EXPAND_FILL
	body.add_child(well)
	_area = Control.new()
	_area.clip_contents = true
	_area.mouse_filter = MOUSE_FILTER_STOP
	_area.gui_input.connect(_on_area_input)
	_area.mouse_exited.connect(func(): _hover_zone = &"")
	well.add_child(_area)

	_mat = ShaderMaterial.new()
	_mat.shader = preload("res://scripts/ui/map_view.gdshader")
	_mat.set_shader_parameter("albedo_tex", load(CityMapData.ALBEDO))
	_mat.set_shader_parameter("height_tex", load(CityMapData.HEIGHT))
	_mat.set_shader_parameter("zone_tex", load(CityMapData.ZONE_TEX))
	var r := CityMapData.RECT
	_mat.set_shader_parameter("map_rect", Vector4(r.position.x, r.position.y, r.size.x, r.size.y))
	_mat.set_shader_parameter("rim_shade", 0.35)
	_map = ColorRect.new()
	_map.material = _mat
	_map.set_anchors_preset(PRESET_FULL_RECT)
	_map.mouse_filter = MOUSE_FILTER_IGNORE
	_area.add_child(_map)
	_overlay = Control.new()
	_overlay.set_anchors_preset(PRESET_FULL_RECT)
	_overlay.mouse_filter = MOUSE_FILTER_IGNORE
	_overlay.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR_WITH_MIPMAPS
	_overlay.draw.connect(_draw_overlay)
	_area.add_child(_overlay)

	# legend column
	var lp := PanelContainer.new()
	lp.add_theme_stylebox_override("panel", UITheme.plaque_style())
	lp.custom_minimum_size.x = LEGEND_W
	body.add_child(lp)
	var lm := MarginContainer.new()
	for side in ["left", "right", "top", "bottom"]:
		lm.add_theme_constant_override("margin_" + side, UITheme.GAP_S)
	lp.add_child(lm)
	_legend = VBoxContainer.new()
	_legend.add_theme_constant_override("separation", UITheme.GAP_S + 2)
	lm.add_child(_legend)


func _layout() -> void:
	var s := size
	var want := (s * Vector2(0.86, 0.86)).floor()
	_panel.custom_minimum_size = want
	_panel.size = want
	_panel.position = ((s - want) / 2).floor()
	_panel.pivot_offset = want / 2
	# containers settle sizes on the next sort; force it now so the zoom fits
	_panel.reset_size()
	_panel.size = want
	_area.get_parent_control().queue_sort()
	await get_tree().process_frame
	_fit(true)
	_center_target = _player_xz()
	_clamp_view()
	_center = _center_target
	_zoom = _zoom_target


func _keycap(key: String) -> PanelContainer:
	var k := PanelContainer.new()
	k.add_theme_stylebox_override("panel", UITheme.keycap_style())
	k.size_flags_vertical = SIZE_SHRINK_CENTER
	var l := UITheme.label(key, UITheme.SIZE_LABEL - 6, UITheme.PLUM, UITheme.FONT_TITLE)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.custom_minimum_size.x = 18
	k.add_child(l)
	return k
