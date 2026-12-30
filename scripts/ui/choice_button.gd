class_name ChoiceButton
extends Button
## A dialogue choice: notched banner, number key on the left, and pills on
## the right for every community whose trust this choice changes.

var index := 0
var _key: Label
var _flower: TextureRect
var _pills: HBoxContainer


func _ready() -> void:
	# keep the centred label clear of the key number and the pills (both sides
	# get the same padding so the text stays centred)
	var pad := maxf(9 * UITheme.FRAME_SCALE + _pills.get_combined_minimum_size().x + UITheme.GAP_S, 9 * UITheme.FRAME_SCALE + 48)
	for state in ["normal", "hover", "pressed", "focus", "disabled"]:
		var sb := get_theme_stylebox(state).duplicate() as StyleBox
		sb.content_margin_left = pad
		sb.content_margin_right = pad
		add_theme_stylebox_override(state, sb)


func setup(i: int, label_text: String, trust: Dictionary) -> void:
	index = i
	text = label_text
	autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	custom_minimum_size = Vector2(0, 58)
	focus_mode = Control.FOCUS_ALL
	mouse_filter = Control.MOUSE_FILTER_STOP

	_key = UITheme.label(str(i + 1), UITheme.SIZE_SMALL, Color(UITheme.INK, 0.55), UITheme.FONT_TITLE)
	_key.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	_key.position.x = 9 * UITheme.FRAME_SCALE - 6
	_key.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_key)

	_flower = UITheme.icon_rect(&"unlock", 26, UITheme.PINK)
	_flower.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	_flower.position.x = 9 * UITheme.FRAME_SCALE + 14
	_flower.modulate.a = 0.0
	_flower.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_flower)

	var pills := HBoxContainer.new()
	pills.add_theme_constant_override("separation", UITheme.GAP_XS)
	pills.mouse_filter = Control.MOUSE_FILTER_IGNORE
	for id in trust:
		var delta := int(trust[id])
		if delta != 0:
			pills.add_child(_pill(StringName(id), delta))
	add_child(pills)
	pills.set_anchors_and_offsets_preset(Control.PRESET_CENTER_RIGHT)
	pills.position.x -= 9 * UITheme.FRAME_SCALE
	_pills = pills
	_flower.pivot_offset = Vector2(13, 13)
	pivot_offset = size / 2
	resized.connect(func(): pivot_offset = size / 2)
	mouse_entered.connect(grab_focus)
	focus_entered.connect(_highlight.bind(true))
	focus_exited.connect(_highlight.bind(false))


func _pill(id: StringName, delta: int) -> Control:
	var sb := StyleBoxFlat.new()
	sb.bg_color = UITheme.GAIN if delta > 0 else UITheme.LOSS
	sb.border_color = UITheme.INK
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(16)
	sb.content_margin_left = 6
	sb.content_margin_right = 10
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", sb)
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", 2)
	h.add_child(UITheme.icon_rect(id, 22, UITheme.INK))
	var c: CommunityData = Game.communities.get(id)
	if c:
		p.tooltip_text = c.display_name
	h.add_child(UITheme.label("%+d" % delta, UITheme.SIZE_SMALL, UITheme.INK, UITheme.FONT_TITLE))
	p.add_child(h)
	return p


func _highlight(on: bool) -> void:
	var t := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(self, "scale", Vector2.ONE * (1.03 if on else 1.0), UITheme.FAST)
	t.tween_property(_flower, "modulate:a", 1.0 if on else 0.0, UITheme.FAST)
	t.tween_property(_flower, "rotation", 0.6 if on else 0.0, UITheme.MEDIUM)
	t.tween_property(_key, "modulate:a", 0.0 if on else 1.0, UITheme.FAST)
