class_name DialogueBox
extends Control
## Conversation + menu UI modelled on pear's references: a cream text panel
## with patterned side strips and a speaker nameplate, choices as banners in a
## carved frame above it, each with the trust it will change.
##
## Flow: panel slides in -> text types out -> choices slide in one by one.
## E / Space / Enter / click: finish typing, or continue when there are no
## choices. 1-4 pick a choice directly.

signal picked(index: int)

const WIDTH := 1120.0
const BOTTOM := 40.0

var _panel: PanelContainer
var _nameplate: PanelContainer
var _speaker: Label
var _text: Label
var _advance: Label
var _choices_frame: PanelContainer
var _choices: VBoxContainer
var _typing: Tween
var _options: Array[String] = []
var _effects: Array = []
var _open := false


func _ready() -> void:
	set_anchors_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE

	_panel = PanelContainer.new()
	_panel.add_theme_stylebox_override("panel", UITheme.textbox_style())
	_panel.custom_minimum_size = Vector2(WIDTH, 230)
	_panel.mouse_filter = Control.MOUSE_FILTER_STOP
	_panel.gui_input.connect(_on_panel_input)
	add_child(_panel)
	_text = UITheme.label("", UITheme.SIZE_BODY + 2, UITheme.INK)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.vertical_alignment = VERTICAL_ALIGNMENT_TOP
	_text.add_theme_constant_override("line_spacing", 4)
	_panel.add_child(_text)

	_nameplate = PanelContainer.new()
	_nameplate.add_theme_stylebox_override("panel", UITheme.nameplate_style())
	_speaker = UITheme.label("", UITheme.SIZE_HEADING, UITheme.PLUM, UITheme.FONT_TITLE)
	_nameplate.add_child(_speaker)
	add_child(_nameplate)

	_advance = UITheme.label("›››", UITheme.SIZE_HEADING, UITheme.PINK, UITheme.FONT_TITLE)
	add_child(_advance)

	_choices_frame = PanelContainer.new()
	_choices_frame.add_theme_stylebox_override("panel", UITheme.dark_style(UITheme.GAP_L))
	_choices = VBoxContainer.new()
	_choices.add_theme_constant_override("separation", UITheme.GAP_S + 2)
	_choices_frame.add_child(_choices)
	add_child(_choices_frame)

	var bob := _advance.create_tween().set_loops()
	bob.tween_property(_advance, "modulate:a", 0.35, 0.5).set_trans(Tween.TRANS_SINE)
	bob.tween_property(_advance, "modulate:a", 1.0, 0.5).set_trans(Tween.TRANS_SINE)
	hide()
	get_viewport().size_changed.connect(_layout)


func is_open() -> bool:
	return _open


func present(speaker: String, text: String, options: Array[String], effects: Array) -> void:
	var was_open := _open
	_open = true
	_options = options
	_effects = effects
	_speaker.text = speaker
	_nameplate.visible = speaker != ""
	_text.text = text
	_text.visible_characters = 0
	_advance.hide()
	_choices_frame.hide()
	for c in _choices.get_children():
		_choices.remove_child(c)
		c.queue_free()
	show()
	_layout()
	if not was_open:
		_slide_in()
	_type_out()


func close() -> void:
	if not _open:
		return
	_open = false
	if _typing:
		_typing.kill()
	var t := create_tween().set_parallel()
	t.tween_property(self, "modulate:a", 0.0, UITheme.FAST)
	t.tween_property(_panel, "position:y", _panel.position.y + 30, UITheme.FAST)
	t.chain().tween_callback(func(): if not _open: hide())


func _slide_in() -> void:
	modulate.a = 0.0
	var target := _panel.position.y
	_panel.position.y += 40
	_nameplate.position.y += 40
	var t := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(self, "modulate:a", 1.0, UITheme.MEDIUM)
	t.tween_property(_panel, "position:y", target, UITheme.MEDIUM)
	t.tween_property(_nameplate, "position:y", target - _nameplate.size.y + 10, UITheme.MEDIUM)


func _type_out() -> void:
	if _typing:
		_typing.kill()
	var n := _text.get_total_character_count()
	_typing = create_tween()
	_typing.tween_property(_text, "visible_characters", n, n / UITheme.TYPE_CHARS_PER_SEC)
	_typing.tween_callback(_on_typed)


func _on_typed() -> void:
	_text.visible_characters = -1
	if _options.is_empty():
		_advance.show()
	else:
		_show_choices()


func _is_typing() -> bool:
	return _typing != null and _typing.is_running()


func _show_choices() -> void:
	for i in _options.size():
		var b := ChoiceButton.new()
		b.setup(i, _options[i], _effects[i] if i < _effects.size() else {})
		b.pressed.connect(_pick.bind(i))
		_choices.add_child(b)
	_choices_frame.show()
	_choices_frame.reset_size()
	_layout()
	for i in _choices.get_child_count():
		var b := _choices.get_child(i) as Control
		b.modulate.a = 0.0
		var t := b.create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
		t.tween_property(b, "modulate:a", 1.0, UITheme.MEDIUM).set_delay(i * 0.06)
	(_choices.get_child(0) as Control).grab_focus.call_deferred()


func _layout() -> void:
	if not is_inside_tree():
		return
	var vp := get_viewport_rect().size
	_panel.reset_size()
	_panel.size.x = WIDTH
	_panel.position = Vector2((vp.x - WIDTH) / 2, vp.y - BOTTOM - _panel.size.y)
	_nameplate.reset_size()
	_nameplate.position = Vector2(_panel.position.x + 15 * UITheme.FRAME_SCALE + UITheme.GAP_M, _panel.position.y - _nameplate.size.y + 10)
	_advance.reset_size()
	_advance.position = _panel.position + _panel.size - _advance.size - Vector2(15 * UITheme.FRAME_SCALE + UITheme.GAP_M, UITheme.GAP_S)
	if _choices_frame.visible:
		var w := WIDTH - 220
		_choices_frame.size = Vector2(w, 0)
		_choices_frame.reset_size()
		_choices_frame.size.x = w
		_choices_frame.position = Vector2((vp.x - w) / 2, _nameplate.position.y - _choices_frame.size.y - UITheme.GAP_M)


func _pick(i: int) -> void:
	if not _open or _is_typing():
		return
	picked.emit(i)


func _advance_or_skip() -> void:
	if _is_typing():
		_typing.kill()
		_on_typed()
	elif _options.is_empty():
		_pick(0)


func _on_panel_input(event: InputEvent) -> void:
	if event is InputEventMouseButton and event.pressed and event.button_index == MOUSE_BUTTON_LEFT:
		_advance_or_skip()


func _unhandled_input(event: InputEvent) -> void:
	if not _open:
		return
	if event is InputEventKey and event.pressed and not event.echo:
		var n: int = event.keycode - KEY_1
		if n >= 0 and n < _options.size() and _choices_frame.visible:
			get_viewport().set_input_as_handled()
			_pick(n)
			return
	if event.is_action_pressed("interact") or event.is_action_pressed("ui_accept"):
		if _is_typing() or _options.is_empty():
			get_viewport().set_input_as_handled()
			_advance_or_skip()
		elif event.is_action_pressed("interact"):
			var f := get_viewport().gui_get_focus_owner()
			if f is ChoiceButton:
				get_viewport().set_input_as_handled()
				_pick(f.index)
