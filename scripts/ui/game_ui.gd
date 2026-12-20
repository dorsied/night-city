extends CanvasLayer
## In-world game UI: clock, interact prompt, toasts, journal (Tab),
## dialogue / menu box, ritual host and the ending screen.
## Built in code so it stays one small file; restyle with a Theme later.

const ACCENT := Color(0.886, 0.345, 0.718)   # #E258B7
const MINT := Color(0.561, 0.922, 0.863)     # #8FEBDC
const PANEL_BG := Color(0.06, 0.04, 0.12, 0.88)

var _clock: Label
var _clock_sub: Label
var _prompt: Label
var _toasts: VBoxContainer
var _journal: PanelContainer
var _journal_body: VBoxContainer
var _box: PanelContainer
var _speaker: Label
var _text: Label
var _options: VBoxContainer
var _ritual_host: Control
var _ending: PanelContainer
var _on_pick: Callable


func _ready() -> void:
	layer = 10
	_build()
	Game.clock.time_changed.connect(_on_time)
	Game.spot_changed.connect(func(_s): _refresh_prompt())
	Game.busy_changed.connect(func(_b): _refresh_prompt())
	Game.trust_changed.connect(_on_trust_changed)
	Game.register_ui(self)
	_on_time(Game.clock.minutes)
	_refresh_prompt()


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("journal") and not Game.busy:
		_journal.visible = not _journal.visible
		if _journal.visible:
			_fill_journal()
		get_viewport().set_input_as_handled()
	elif _box.visible and event is InputEventKey and event.pressed and not event.echo:
		var n: int = event.keycode - KEY_1
		if n >= 0 and n < _options.get_child_count():
			get_viewport().set_input_as_handled()
			_pick(n)


# --- API used by Game --------------------------------------------------------

## Shows a speaker line / menu with numbered options; on_pick gets the index.
func present(speaker: String, text: String, options: Array[String], on_pick: Callable) -> void:
	_journal.hide()
	_on_pick = on_pick
	_speaker.text = speaker
	_speaker.visible = speaker != ""
	_text.text = text
	for c in _options.get_children():
		_options.remove_child(c)
		c.queue_free()
	for i in options.size():
		var b := Button.new()
		b.text = "%d.  %s" % [i + 1, options[i]]
		b.alignment = HORIZONTAL_ALIGNMENT_LEFT
		b.add_theme_font_size_override("font_size", 24)
		b.pressed.connect(_pick.bind(i))
		_options.add_child(b)
	_box.show()
	_options.get_child(0).grab_focus.call_deferred()


func close_panels() -> void:
	_box.hide()


func host_ritual(ritual: Control) -> void:
	_box.hide()
	_journal.hide()
	_ritual_host.add_child(ritual)


func toast(text: String, color := Color.WHITE) -> void:
	var l := Label.new()
	l.text = text
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", 24)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color.BLACK)
	l.add_theme_constant_override("outline_size", 6)
	_toasts.add_child(l)
	var tw := l.create_tween()
	tw.tween_interval(3.0)
	tw.tween_property(l, "modulate:a", 0.0, 0.6)
	tw.tween_callback(l.queue_free)


func show_ending(ending: Dictionary) -> void:
	_box.hide()
	_journal.hide()
	for c in _ritual_host.get_children():
		c.queue_free()
	var v := _ending.get_child(0) as VBoxContainer
	(v.get_node("Title") as Label).text = ending.title
	(v.get_node("Text") as Label).text = ending.text
	var lines := PackedStringArray()
	for id in Game.communities:
		lines.append("%s: %s (%d)" % [Game.communities[id].display_name, Game.trust.get_level(id), Game.trust.get_value(id)])
	lines.append("Explored: %d%%" % roundi(Game.explored() * 100))
	(v.get_node("Summary") as Label).text = "\n".join(lines)
	_ending.show()
	(v.get_node("Back") as Button).grab_focus.call_deferred()


# --- Internals -------------------------------------------------------------

func _pick(i: int) -> void:
	var cb := _on_pick
	_on_pick = Callable()
	if cb.is_valid():
		cb.call(i)


func _on_time(minutes: int) -> void:
	_clock.text = NightClock.format_time(minutes)
	var left := NightClock.NIGHT_MINUTES - minutes
	_clock_sub.text = "sunrise in %dh %02dm" % [left / 60, left % 60]


func _on_trust_changed(community: StringName, _value: int, delta: int) -> void:
	var c: CommunityData = Game.communities.get(community)
	if c:
		toast("%s  %+d" % [c.display_name, delta], c.color)
	if _journal.visible:
		_fill_journal()


func _refresh_prompt() -> void:
	_prompt.text = Game.interact_prompt()


func _fill_journal() -> void:
	for c in _journal_body.get_children():
		c.queue_free()
	_journal_body.add_child(_label("Journal", 30, ACCENT))
	for id in Game.communities:
		var c: CommunityData = Game.communities[id]
		var v := Game.trust.get_value(id)
		var row := VBoxContainer.new()
		var met := Game.has_flag("met_" + id)
		row.add_child(_label("%s   %s (%d)" % [c.display_name, Game.trust.get_level(id) if met else "not met yet", v], 22, c.color))
		var bar := ProgressBar.new()
		bar.min_value = Trust.MIN
		bar.max_value = Trust.MAX
		bar.value = v
		bar.show_percentage = false
		bar.custom_minimum_size = Vector2(420, 10)
		bar.self_modulate = c.color
		row.add_child(bar)
		_journal_body.add_child(row)
	_journal_body.add_child(_label("Explored: %d%%" % roundi(Game.explored() * 100), 22, MINT))
	if not Game.unlocks.is_empty():
		_journal_body.add_child(_label("Unlocked:", 22, MINT))
		for u in Game.unlocks:
			_journal_body.add_child(_label("  " + Game.pretty_unlock(u), 20))


func _label(text: String, size: int, color := Color.WHITE) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


func _panel() -> PanelContainer:
	var p := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = PANEL_BG
	sb.border_color = ACCENT
	sb.set_border_width_all(2)
	sb.set_content_margin_all(20)
	p.add_theme_stylebox_override("panel", sb)
	return p


func _build() -> void:
	# Clock, top right
	var clock_box := VBoxContainer.new()
	clock_box.set_anchors_and_offsets_preset(Control.PRESET_TOP_RIGHT)
	clock_box.offset_left = -320
	clock_box.offset_right = -24
	clock_box.offset_top = 16
	clock_box.alignment = BoxContainer.ALIGNMENT_BEGIN
	_clock = _label("22:00", 40, MINT)
	_clock.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	_clock_sub = _label("", 20, Color(1, 1, 1, 0.7))
	_clock_sub.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	var hint := _label("Tab  journal", 18, Color(1, 1, 1, 0.5))
	hint.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	clock_box.add_child(_clock)
	clock_box.add_child(_clock_sub)
	clock_box.add_child(hint)
	add_child(clock_box)

	# Interact prompt, above the area label
	_prompt = _label("", 28, ACCENT)
	_prompt.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_prompt.offset_left = -400
	_prompt.offset_right = 400
	_prompt.offset_top = -170
	_prompt.offset_bottom = -120
	_prompt.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt.add_theme_color_override("font_outline_color", Color.BLACK)
	_prompt.add_theme_constant_override("outline_size", 6)
	add_child(_prompt)

	# Toasts, top centre
	_toasts = VBoxContainer.new()
	_toasts.set_anchors_and_offsets_preset(Control.PRESET_CENTER_TOP)
	_toasts.offset_left = -500
	_toasts.offset_right = 500
	_toasts.offset_top = 64
	_toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_toasts)

	# Journal, left
	_journal = _panel()
	_journal.set_anchors_and_offsets_preset(Control.PRESET_CENTER_LEFT)
	_journal.offset_left = 24
	_journal.offset_top = -260
	_journal.offset_right = 520
	_journal_body = VBoxContainer.new()
	_journal_body.add_theme_constant_override("separation", 12)
	_journal.add_child(_journal_body)
	_journal.hide()
	add_child(_journal)

	# Ritual host, full screen (below the dialogue box)
	_ritual_host = Control.new()
	_ritual_host.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_ritual_host.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_ritual_host)

	# Dialogue / menu box, bottom
	_box = _panel()
	_box.set_anchors_and_offsets_preset(Control.PRESET_CENTER_BOTTOM)
	_box.offset_left = -560
	_box.offset_right = 560
	_box.offset_top = -470
	_box.offset_bottom = -130  # stays clear of the HUD area label
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 12)
	_speaker = _label("", 28, ACCENT)
	_text = _label("", 26)
	_text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_text.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_options = VBoxContainer.new()
	v.add_child(_speaker)
	v.add_child(_text)
	v.add_child(_options)
	_box.add_child(v)
	_box.hide()
	add_child(_box)

	# Ending screen
	_ending = _panel()
	_ending.set_anchors_and_offsets_preset(Control.PRESET_CENTER)
	_ending.offset_left = -520
	_ending.offset_right = 520
	_ending.offset_top = -300
	_ending.offset_bottom = 300
	var ev := VBoxContainer.new()
	ev.add_theme_constant_override("separation", 24)
	var sunrise := _label("06:00 · Sunrise", 22, MINT)
	var title := _label("", 52, ACCENT)
	title.name = "Title"
	var text := _label("", 26)
	text.name = "Text"
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	var summary := _label("", 22, Color(1, 1, 1, 0.75))
	summary.name = "Summary"
	var back := Button.new()
	back.name = "Back"
	back.text = "Back to title"
	back.add_theme_font_size_override("font_size", 26)
	back.pressed.connect(Game.back_to_title)
	for n in [sunrise, title, text, summary, back]:
		ev.add_child(n)
	_ending.add_child(ev)
	_ending.hide()
	add_child(_ending)
