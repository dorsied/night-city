class_name DevToolbox
extends Control
## Developer toolbox (debug builds only). F1 slides a panel in from the right:
## fly / noclip, teleport to spots or coordinates, skip time, freeze the
## clock, nudge trust. F2 toggles fly even while the panel is closed.
## Buttons never take keyboard focus, so Space / E / WASD stay with the game.

const WIDTH := 500.0
const TOP := 110.0                 ## below the status bar and journal button
const FONT := 20
const ROW_H := 40.0

var _open := false
var _freeze := false               ## re-applied each frame (Game also pauses when busy)
var _panel: PanelContainer
var _tween: Tween
var _fly_btn: Button
var _noclip_btn: Button
var _freeze_btn: Button
var _speed: HSlider
var _speed_label: Label
var _spots_box: GridContainer
var _xyz: Array[SpinBox] = []
var _trust_labels: Dictionary[StringName, Label] = {}
var _readout: Label
var _compact: Dictionary = {}           ## shared compact button styles


func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	_build()
	_panel.hide()
	_place_panel(false)


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("dev_toolbox"):
		get_viewport().set_input_as_handled()
		toggle(not _open)
	elif event.is_action_pressed("dev_fly"):
		get_viewport().set_input_as_handled()
		_set_fly(not _player_flag(&"fly"))


func _process(_delta: float) -> void:
	if _freeze and not Game.busy and Game.clock:
		Game.clock.paused = true
	if not _open:
		return
	var p := _player()
	var pos := "—" if p == null else "%.1f, %.1f, %.1f" % [p.global_position.x, p.global_position.y, p.global_position.z]
	_readout.text = "pos %s   ·   %s   ·   %d fps" % [pos, NightClock.format_time(Game.clock.minutes), Engine.get_frames_per_second()]
	for id in _trust_labels:
		_trust_labels[id].text = str(Game.trust.get_value(id))


## Opens or closes the panel with a slide.
func toggle(open: bool) -> void:
	if open == _open:
		return
	_open = open
	if _tween:
		_tween.kill()
	_tween = create_tween().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	if open:
		_refresh()
		_panel.show()
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
		_tween.tween_property(_panel, "position:x", _panel_x(true), 0.25)
	else:
		_release_focus()
		_tween.tween_property(_panel, "position:x", _panel_x(false), 0.25)
		_tween.tween_callback(_panel.hide)
		if not Game.busy:
			Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func is_open() -> bool:
	return _open


# --- Actions --------------------------------------------------------------------

func _set_fly(on: bool) -> void:
	var p := _player()
	if p == null:
		return
	p.call(&"set_fly", on)
	_fly_btn.set_pressed_no_signal(on)
	_fly_btn.text = "Fly: on" if on else "Fly: off"
	if not _open and Game.ui:
		Game.ui.toast("Fly on  ·  Space up, Ctrl down, Shift fast" if on else "Fly off")


func _set_noclip(on: bool) -> void:
	var p := _player()
	if p:
		p.call(&"set_noclip", on)
	_noclip_btn.text = "Noclip: on" if on else "Noclip: off"


## Puts the player at `pos`, standing still.
func teleport(pos: Vector3) -> void:
	var p := _player() as CharacterBody3D
	if p == null:
		return
	p.global_position = pos
	p.velocity = Vector3.ZERO
	_fill_xyz()


## 2.5 m in front of the spot centre (along the spot's -Z), 0.6 m up.
func teleport_to_spot(spot: CommunitySpot) -> void:
	var fwd := -spot.global_basis.z
	fwd.y = 0.0
	fwd = fwd.normalized() if fwd.length() > 0.01 else Vector3.FORWARD
	teleport(spot.global_position + fwd * 2.5 + Vector3.UP * 0.6)


func _teleport_forward() -> void:
	var p := _player()
	if p == null:
		return
	var cam := get_viewport().get_camera_3d()
	var fwd := -cam.global_basis.z if cam else -p.global_basis.z
	teleport(p.global_position + fwd.normalized() * 50.0)


func _skip(minutes: int) -> void:
	if Game.clock.running:
		Game.clock.advance(minutes)


func _set_freeze(on: bool) -> void:
	_freeze = on
	if not on and not Game.busy:
		Game.clock.paused = false
	_freeze_btn.text = "Clock frozen" if on else "Freeze clock"


# --- Helpers --------------------------------------------------------------------

func _player() -> Node3D:
	return Game.get_player()


func _player_flag(prop: StringName) -> bool:
	var p := _player()
	return p != null and bool(p.get(prop))


## Syncs the controls with the game: buttons, spot list, coordinates.
func _refresh() -> void:
	_fly_btn.set_pressed_no_signal(_player_flag(&"fly"))
	_fly_btn.text = "Fly: on" if _fly_btn.button_pressed else "Fly: off"
	_noclip_btn.set_pressed_no_signal(_player_flag(&"noclip"))
	_noclip_btn.text = "Noclip: on" if _noclip_btn.button_pressed else "Noclip: off"
	var p := _player()
	if p:
		_speed.set_value_no_signal(float(p.get(&"fly_speed")))
	_speed_label.text = "Fly speed  %d" % int(_speed.value)
	# spots register when the world loads, so rebuild the list each time
	for c in _spots_box.get_children():
		c.queue_free()
	for s in Game._spots:
		if is_instance_valid(s):
			var spot: CommunitySpot = s
			_spots_box.add_child(_button(spot.display_name if spot.display_name != "" else String(spot.community_id),
					func(): teleport_to_spot(spot)))
	_fill_xyz()


func _fill_xyz() -> void:
	var p := _player()
	if p == null:
		return
	for i in 3:
		_xyz[i].set_value_no_signal(snappedf(p.global_position[i], 0.1))


func _release_focus() -> void:
	var f := get_viewport().gui_get_focus_owner()
	if f and is_ancestor_of(f):
		f.release_focus()


## Panel x when shown / hidden, relative to the right edge.
func _panel_x(shown: bool) -> float:
	return size.x - _panel.size.x - UITheme.SCREEN_MARGIN if shown else size.x + 20.0


func _place_panel(shown: bool) -> void:
	_panel.position = Vector2(_panel_x(shown), TOP)


# --- Build ----------------------------------------------------------------------

func _build() -> void:
	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", UITheme.dark_style(UITheme.GAP_M + 4))
	_panel.custom_minimum_size = Vector2(WIDTH, 0)
	_panel.size = Vector2(WIDTH, size.y - TOP - UITheme.SCREEN_MARGIN)
	add_child(_panel)
	resized.connect(func():
		_panel.size.y = size.y - TOP - UITheme.SCREEN_MARGIN
		_place_panel(_open))

	var outer := VBoxContainer.new()
	outer.add_theme_constant_override("separation", UITheme.GAP_XS)
	_panel.add_child(outer)

	var title_row := HBoxContainer.new()
	var title := UITheme.label("Dev tools", UITheme.SIZE_HEADING, UITheme.PINK, UITheme.FONT_TITLE)
	title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	title_row.add_child(title)
	var hint := UITheme.label("F1 close  ·  F2 fly", UITheme.SIZE_SMALL - 2, UITheme.MUTED, UITheme.FONT_ITALIC)
	hint.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	title_row.add_child(hint)
	outer.add_child(title_row)

	_readout = UITheme.label("", UITheme.SIZE_SMALL - 2, UITheme.MINT)
	outer.add_child(_readout)

	# everything below scrolls if the window is short
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = false
	outer.add_child(scroll)
	var body := VBoxContainer.new()
	body.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	body.add_theme_constant_override("separation", UITheme.GAP_S)
	scroll.add_child(body)

	# Movement
	body.add_child(_heading("Movement"))
	var mv := _row(body)
	_fly_btn = _button("Fly: off", Callable(), true)
	_fly_btn.toggled.connect(_set_fly)
	mv.add_child(_fly_btn)
	_noclip_btn = _button("Noclip: off", Callable(), true)
	_noclip_btn.toggled.connect(_set_noclip)
	mv.add_child(_noclip_btn)
	var sp := _row(body)
	_speed_label = UITheme.label("Fly speed  14", FONT, UITheme.CREAM_TEXT)
	_speed_label.custom_minimum_size.x = 140
	sp.add_child(_speed_label)
	_speed = HSlider.new()
	_speed.min_value = 4
	_speed.max_value = 60
	_speed.step = 1
	_speed.value = 14
	_speed.focus_mode = Control.FOCUS_NONE
	_speed.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_speed.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_speed.value_changed.connect(func(v: float):
		_speed_label.text = "Fly speed  %d" % int(v)
		var p := _player()
		if p:
			p.set(&"fly_speed", v))
	sp.add_child(_speed)

	# Teleport
	body.add_child(_heading("Teleport"))
	_spots_box = GridContainer.new()
	_spots_box.columns = 2
	_spots_box.add_theme_constant_override("h_separation", UITheme.GAP_S)
	_spots_box.add_theme_constant_override("v_separation", UITheme.GAP_S)
	body.add_child(_spots_box)
	var xyz := _row(body)
	for axis in ["X", "Y", "Z"]:
		var l := UITheme.label(axis, FONT, UITheme.MUTED, UITheme.FONT_LABEL)
		l.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		xyz.add_child(l)
		var s := SpinBox.new()
		s.min_value = -10000
		s.max_value = 10000
		s.step = 0.1
		s.custom_minimum_size = Vector2(0, ROW_H)
		s.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		s.get_line_edit().add_theme_font_size_override("font_size", FONT)
		s.get_line_edit().text_submitted.connect(func(_t: String): _release_focus())
		_xyz.append(s)
		xyz.add_child(s)
	xyz.add_child(_button("Go", func(): teleport(Vector3(_xyz[0].value, _xyz[1].value, _xyz[2].value)), false, false))
	var fw := _row(body)
	fw.add_child(_button("Teleport 50 m forward", _teleport_forward))

	# Graphics
	body.add_child(_heading("Graphics"))
	var gq := _row(body)
	var gq_btns: Array[Button] = []
	for i in Graphics.NAMES.size():
		var b := _button(Graphics.NAMES[i], func(): Graphics.set_level(i), true)
		b.button_pressed = i == Graphics.level
		gq_btns.append(b)
		gq.add_child(b)
	Graphics.changed.connect(func(l: int):
		for i in gq_btns.size():
			gq_btns[i].set_pressed_no_signal(i == l))

	# Time
	body.add_child(_heading("Time"))
	var t1 := _row(body)
	t1.add_child(_button("+30 min", func(): _skip(30)))
	t1.add_child(_button("+1 h", func(): _skip(60)))
	var t2 := _row(body)
	t2.add_child(_button("Jump to 05:50", func(): _skip(NightClock.NIGHT_MINUTES - 10 - Game.clock.minutes)))
	_freeze_btn = _button("Freeze clock", Callable(), true)
	_freeze_btn.toggled.connect(_set_freeze)
	t2.add_child(_freeze_btn)

	# Trust
	body.add_child(_heading("Trust"))
	for id in Game.communities:
		var c: CommunityData = Game.communities[id]
		var r := _row(body)
		r.add_child(UITheme.icon_rect(id, 24, c.color))
		var cname := UITheme.label(c.display_name, FONT, UITheme.CREAM_TEXT)
		cname.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		cname.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		r.add_child(cname)
		var v := UITheme.label("0", FONT, UITheme.MINT, UITheme.FONT_LABEL)
		v.custom_minimum_size.x = 44
		v.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		v.size_flags_vertical = Control.SIZE_SHRINK_CENTER
		_trust_labels[id] = v
		r.add_child(v)
		var minus := _button("−10", func(): Game.change_trust(id, -10), false, false)
		minus.custom_minimum_size.x = 72
		r.add_child(minus)
		var plus := _button("+10", func(): Game.change_trust(id, 10), false, false)
		plus.custom_minimum_size.x = 72
		r.add_child(plus)


func _heading(text: String) -> Control:
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 0)
	var l := UITheme.label(text, UITheme.SIZE_SMALL + 2, UITheme.LAVENDER, UITheme.FONT_LABEL)
	box.add_child(l)
	var line := ColorRect.new()
	line.color = Color(UITheme.LAVENDER, 0.3)
	line.custom_minimum_size = Vector2(0, 2)
	box.add_child(line)
	return box


func _row(parent: Control) -> HBoxContainer:
	var r := HBoxContainer.new()
	r.add_theme_constant_override("separation", UITheme.GAP_S)
	parent.add_child(r)
	return r


## Compact banner button that never grabs keyboard focus.
func _button(text: String, on_press: Callable, toggleable := false, expand := true) -> Button:
	var b := Button.new()
	b.text = text
	b.toggle_mode = toggleable
	b.focus_mode = Control.FOCUS_NONE
	b.add_theme_font_size_override("font_size", FONT)
	b.custom_minimum_size = Vector2(0, ROW_H)
	for state in _compact_styles():
		b.add_theme_stylebox_override(state, _compact_styles()[state])
	if expand:
		b.clip_text = true  # long spot names shrink instead of widening the panel
		b.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	if on_press.is_valid():
		b.pressed.connect(on_press)
	return b


## The theme's banner styles with less vertical padding, so rows stay compact.
func _compact_styles() -> Dictionary:
	if _compact.is_empty():
		for state in ["normal", "hover", "pressed", "focus", "disabled"]:
			var sb := UITheme.get_theme().get_stylebox(state, "Button").duplicate() as StyleBox
			sb.content_margin_top = 4
			sb.content_margin_bottom = 6
			sb.content_margin_left = 20
			sb.content_margin_right = 20
			_compact[state] = sb
	return _compact
