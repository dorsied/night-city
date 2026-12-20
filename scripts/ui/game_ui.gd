extends CanvasLayer

const GameScript := preload("res://scripts/game/game.gd")
## In-world UI, styled after pear's references (see UITheme):
##   top left      status bar: night clock + trust badge per community
##   top right     journal button
##   top centre    ribbons: level changes, unlocks, saves, dawn warning
##   bottom left   location plaque
##   bottom centre "E" prompt / dialogue box
##   bottom right  minimap + district name, controls hint left of it (fades back)
##   M             full map (CityMapView)
## Game calls present / close_panels / host_ritual / toast / show_ending.

var _root: Control
var _clock: Label
var _clock_sub: Label
var _clock_shown := 0.0
var _clock_tween: Tween
var _badges: Dictionary[StringName, TrustBadge] = {}
var _location: PanelContainer
var _location_name: Label
var _location_sub: Label
var _prompt: PanelContainer
var _prompt_label: Label
var _ribbon_queue: Array[Dictionary] = []
var _ribbon_busy := false
var _journal: PanelContainer
var _journal_body: VBoxContainer
var _dialogue: DialogueBox
var _ritual_host: Control
var _hint: Label
var _minimap: Minimap
var _map_view: CityMapView
var _on_pick: Callable


func _ready() -> void:
	layer = 10
	_build()
	Game.clock.time_changed.connect(_on_time)
	Game.spot_changed.connect(_on_spot_changed)
	Game.busy_changed.connect(func(busy: bool):
		_refresh_prompt()
		_hint.visible = not busy)
	Game.trust_changed.connect(_on_trust_changed)
	Game.level_changed.connect(_on_level_changed)
	Game.unlocked.connect(_on_unlocked)
	Game.flag_set.connect(_on_flag_set)
	Game.register_ui(self)
	_clock_shown = Game.clock.minutes
	_set_clock_text(Game.clock.minutes)
	for id in _badges:
		_badges[id].sync(Game.has_flag("met_" + id))


func _unhandled_input(event: InputEvent) -> void:
	if event.is_action_pressed("journal") and not Game.busy:
		get_viewport().set_input_as_handled()
		_show_journal(not _journal.visible)


# --- API used by Game -----------------------------------------------------------

func present(speaker: String, text: String, options: Array[String], on_pick: Callable, effects: Array = []) -> void:
	_show_journal(false)
	_on_pick = on_pick
	_dialogue.present(speaker, text, options, effects)


func close_panels() -> void:
	_dialogue.close()


func host_ritual(ritual: Control) -> void:
	_dialogue.close()
	_show_journal(false)
	ritual.modulate.a = 0.0
	_ritual_host.add_child(ritual)
	ritual.create_tween().tween_property(ritual, "modulate:a", 1.0, UITheme.MEDIUM)


## Plays a full-screen cut-in (&"meet": a subculture's intro before the talk
## menu, &"ritual": the anime "domain" cut-in before a minigame), then `then`.
func play_cutin(kind: StringName, community: CommunityData, then: Callable) -> void:
	_dialogue.close()
	_show_journal(false)
	var cut: Control
	if kind == &"meet":
		cut = MeetCutIn.new()
	else:
		cut = RitualCutIn.new()
	_root.add_child(cut)
	cut.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	cut.finished.connect(func():
		cut.queue_free()
		then.call(), CONNECT_ONE_SHOT)
	cut.play(community)


func toast(text: String, icon := &"moon") -> void:
	_ribbon("", text, icon, UITheme.MINT)


func show_ending(ending: Dictionary) -> void:
	_dialogue.close()
	_show_journal(false)
	_slide(_prompt, false, Vector2.ZERO)
	for c in _ritual_host.get_children():
		c.queue_free()
	_build_ending(ending)


# --- Status bar -----------------------------------------------------------------

func _on_time(minutes: int) -> void:
	if _clock_tween:
		_clock_tween.kill()
	if absf(minutes - _clock_shown) <= 1.0:
		_clock_shown = minutes
		_set_clock_text(minutes)
		return
	# time jumped (a talk or a ritual): run the clock forward where you can see it
	_clock_tween = create_tween()
	_clock_tween.tween_method(func(m: float):
		_clock_shown = m
		_set_clock_text(roundi(m)), _clock_shown, float(minutes), 1.2).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN_OUT)
	var pop := _clock.create_tween()
	pop.tween_property(_clock, "modulate", UITheme.PINK.lightened(0.3), UITheme.FAST)
	pop.tween_property(_clock, "modulate", Color.WHITE, 1.2)


func _set_clock_text(m: int) -> void:
	_clock.text = NightClock.format_time(m)
	var left := NightClock.NIGHT_MINUTES - m
	_clock_sub.text = ("sunrise in %dh %02dm" % [floori(left / 60.0), left % 60]) if left >= 60 else ("sunrise in %d min" % left)
	_clock_sub.add_theme_color_override("font_color", UITheme.PINK if left <= 60 else UITheme.MUTED)


func _on_trust_changed(community: StringName, value: int, delta: int) -> void:
	if _badges.has(community):
		_badges[community].change(value, delta, true)
	if _journal.visible:
		_fill_journal()


func _on_flag_set(flag: String) -> void:
	if flag.begins_with("met_"):
		var id := StringName(flag.trim_prefix("met_"))
		if _badges.has(id):
			_badges[id].sync(true)


func _on_level_changed(community: StringName, level: StringName, old_level: StringName) -> void:
	var c: CommunityData = Game.communities.get(community)
	if c == null:
		return
	var up := GameScript._level_rank(level) > GameScript._level_rank(old_level)
	_ribbon(c.display_name, "They now see you as %s%s" % [level, "" if up else "…"], community, c.color)


func _on_unlocked(unlock_id: String) -> void:
	var parts := GameScript.pretty_unlock(unlock_id).split(" · ", true, 1)
	if parts.size() == 2:
		_ribbon("New " + parts[0].to_lower(), parts[1], &"unlock", UITheme.PINK)
	else:
		_ribbon("Unlocked", unlock_id, &"unlock", UITheme.PINK)


# --- Location + prompt --------------------------------------------------------------

func _on_spot_changed(spot: CommunitySpot) -> void:
	if spot:
		_location_name.text = spot.display_name
		var c: CommunityData = Game.communities.get(spot.community_id)
		if spot.community_id == Game.DORM:
			_location_sub.text = "Save point"
		elif c:
			_location_sub.text = "%s hang out here" % c.display_name
		else:
			_location_sub.text = "Somewhere in the city"
		_slide(_location, true, Vector2(-40, 0))
	else:
		_slide(_location, false, Vector2(-40, 0))
	_refresh_prompt()


func _refresh_prompt() -> void:
	var text := Game.interact_prompt().trim_prefix("E  ")
	if text != "":
		_prompt_label.text = text
		_prompt.reset_size()
		_prompt.set_meta("rest", Vector2((_root.size.x - _prompt.size.x) / 2, _root.size.y - 150))
	_slide(_prompt, text != "", Vector2(0, 20))


## Fades a control in / out with a small slide. Remembers its rest position.
func _slide(c: Control, on: bool, shift: Vector2) -> void:
	if not c.has_meta("rest"):
		c.set_meta("rest", c.position)
	var rest: Vector2 = c.get_meta("rest")
	if c.has_meta("tween"):
		(c.get_meta("tween") as Tween).kill()
	if on and not c.visible:
		c.position = rest + shift
		c.modulate.a = 0.0
		c.show()
	elif not on and not c.visible:
		return
	var t := c.create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(c, "position", rest if on else rest + shift, UITheme.MEDIUM)
	t.tween_property(c, "modulate:a", 1.0 if on else 0.0, UITheme.MEDIUM)
	if not on:
		t.chain().tween_callback(c.hide)
	c.set_meta("tween", t)


# --- Ribbons (notifications), shown one after another -------------------------------

func _ribbon(title: String, body: String, icon: StringName, color: Color) -> void:
	_ribbon_queue.append({title = title, body = body, icon = icon, color = color})
	if not _ribbon_busy:
		_next_ribbon()


func _next_ribbon() -> void:
	if _ribbon_queue.is_empty():
		_ribbon_busy = false
		return
	_ribbon_busy = true
	var r: Dictionary = _ribbon_queue.pop_front()
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", UITheme.dark_style(UITheme.GAP_M + 4))
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", UITheme.GAP_M)
	h.add_child(UITheme.icon_rect(r.icon, 40, r.color))
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", -2)
	v.alignment = BoxContainer.ALIGNMENT_CENTER
	if r.title != "":
		v.add_child(UITheme.label(r.title, UITheme.SIZE_LABEL, r.color, UITheme.FONT_TITLE))
	v.add_child(UITheme.label(r.body, UITheme.SIZE_BODY - 4, UITheme.CREAM_TEXT))
	h.add_child(v)
	p.add_child(h)
	_root.add_child(p)
	p.reset_size()
	p.position = Vector2((_root.size.x - p.size.x) / 2, -p.size.y)
	var t := p.create_tween()
	t.tween_property(p, "position:y", float(UITheme.SCREEN_MARGIN), UITheme.MEDIUM).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	t.tween_interval(2.4)
	t.tween_property(p, "position:y", -p.size.y, UITheme.MEDIUM).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_IN)
	t.tween_callback(p.queue_free)
	t.tween_callback(_next_ribbon)


# --- Journal ---------------------------------------------------------------------

func _show_journal(on: bool) -> void:
	if on:
		_fill_journal()
	_slide(_journal, on, Vector2(-60, 0))
	# the journal covers the bottom-left corner, so the plaque steps aside
	_slide(_location, not on and Game.current_spot != null, Vector2(-40, 0))


func _fill_journal() -> void:
	for c in _journal_body.get_children():
		_journal_body.remove_child(c)
		c.queue_free()
	var head := HBoxContainer.new()
	head.add_theme_constant_override("separation", UITheme.GAP_S)
	head.add_child(UITheme.icon_rect(&"journal", 34, UITheme.PINK))
	head.add_child(UITheme.label("Journal", UITheme.SIZE_HEADING, UITheme.PINK, UITheme.FONT_TITLE))
	_journal_body.add_child(head)
	for id in Game.communities:
		_journal_body.add_child(_journal_row(Game.communities[id]))
	var foot := HBoxContainer.new()
	foot.add_theme_constant_override("separation", UITheme.GAP_S)
	foot.add_child(UITheme.icon_rect(&"location", 24, UITheme.MINT))
	foot.add_child(UITheme.label("Explored %d%% of the scenes" % roundi(Game.explored() * 100), UITheme.SIZE_SMALL + 2, UITheme.MINT))
	_journal_body.add_child(foot)
	for u in Game.unlocks:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", UITheme.GAP_S)
		row.add_child(UITheme.icon_rect(&"unlock", 22, UITheme.PINK))
		row.add_child(UITheme.label(GameScript.pretty_unlock(u), UITheme.SIZE_SMALL, UITheme.CREAM_TEXT))
		_journal_body.add_child(row)


func _journal_row(c: CommunityData) -> Control:
	var met := Game.has_flag("met_" + c.id)
	var color := c.color if met else UITheme.MUTED
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", UITheme.GAP_XS)
	var h := HBoxContainer.new()
	h.add_theme_constant_override("separation", UITheme.GAP_S)
	h.add_child(UITheme.icon_rect(c.id, 28, color))
	h.add_child(UITheme.label(c.display_name, UITheme.SIZE_LABEL, color, UITheme.FONT_TITLE))
	var spacer := Control.new()
	spacer.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	h.add_child(spacer)
	var lvl := "%s · %d" % [Game.trust.get_level(c.id), Game.trust.get_value(c.id)] if met else "not met yet"
	h.add_child(UITheme.label(lvl, UITheme.SIZE_SMALL + 2, UITheme.CREAM_TEXT, UITheme.FONT_ITALIC))
	v.add_child(h)
	var bar := ProgressBar.new()
	bar.min_value = Trust.MIN
	bar.max_value = Trust.MAX
	bar.value = Game.trust.get_value(c.id)
	bar.show_percentage = false
	bar.custom_minimum_size = Vector2(0, 18)
	var fill := UITheme.frame("bar_fill", 2, 2, 2, 2)
	fill.modulate_color = color
	bar.add_theme_stylebox_override("fill", fill)
	v.add_child(bar)
	if met:
		var d := UITheme.label(c.description, UITheme.SIZE_SMALL, UITheme.MUTED, UITheme.FONT_ITALIC)
		d.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		d.custom_minimum_size.x = 520
		v.add_child(d)
	return v


# --- Ending ------------------------------------------------------------------------

func _build_ending(ending: Dictionary) -> void:
	var layer_root := Control.new()
	layer_root.set_anchors_preset(Control.PRESET_FULL_RECT)
	_root.add_child(layer_root)
	var dim := ColorRect.new()
	dim.color = Color(UITheme.PLUM_DARK, 0.0)
	dim.set_anchors_preset(Control.PRESET_FULL_RECT)
	layer_root.add_child(dim)

	var card := PanelContainer.new()
	card.add_theme_stylebox_override("panel", UITheme.textbox_style())
	card.custom_minimum_size = Vector2(1000, 0)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", UITheme.GAP_M)
	v.add_child(UITheme.label("06:00  ·  sunrise", UITheme.SIZE_LABEL, UITheme.PINK.darkened(0.15), UITheme.FONT_LABEL))
	v.add_child(UITheme.label(ending.title, UITheme.SIZE_DISPLAY, UITheme.PLUM, UITheme.FONT_TITLE))
	var text := UITheme.label(ending.text, UITheme.SIZE_BODY + 2, UITheme.INK)
	text.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	text.custom_minimum_size.x = 860  # autowrap labels need a width to measure height
	v.add_child(text)
	var grid := GridContainer.new()
	grid.columns = 2
	grid.add_theme_constant_override("h_separation", UITheme.GAP_XL)
	grid.add_theme_constant_override("v_separation", UITheme.GAP_S)
	for id in Game.communities:
		var c: CommunityData = Game.communities[id]
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", UITheme.GAP_S)
		row.add_child(UITheme.icon_rect(id, 26, c.color.darkened(0.3)))
		row.add_child(UITheme.label("%s · %s" % [c.display_name, Game.trust.get_level(id)], UITheme.SIZE_SMALL + 2, UITheme.INK))
		grid.add_child(row)
	v.add_child(grid)
	var gap := Control.new()
	gap.custom_minimum_size.y = UITheme.GAP_S
	v.add_child(gap)
	var back := Button.new()
	back.text = "Back to the title"
	back.custom_minimum_size = Vector2(440, 58)
	back.size_flags_horizontal = Control.SIZE_SHRINK_CENTER
	back.pressed.connect(Game.back_to_title)
	v.add_child(back)
	card.add_child(v)
	layer_root.add_child(card)
	card.reset_size()
	var rest := (_root.size - card.size) / 2
	card.position = rest + Vector2(0, 40)
	card.modulate.a = 0.0

	var t := create_tween()
	t.tween_property(dim, "color:a", 0.85, 1.2)
	t.tween_property(card, "modulate:a", 1.0, UITheme.SLOW)
	t.parallel().tween_property(card, "position:y", rest.y, UITheme.SLOW).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_callback(back.grab_focus)


# --- Building ----------------------------------------------------------------------

func _pick(i: int) -> void:
	var cb := _on_pick
	_on_pick = Callable()
	if cb.is_valid():
		cb.call(i)


func _build() -> void:
	_root = Control.new()
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.theme = UITheme.get_theme()
	add_child(_root)
	_root.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	var m := float(UITheme.SCREEN_MARGIN)

	# Status bar, top left: clock | trust badges
	var status := PanelContainer.new()
	status.add_theme_stylebox_override("panel", UITheme.plaque_style())
	status.position = Vector2(m, m)
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", UITheme.GAP_M)
	var moon := UITheme.icon_rect(&"moon", 36, UITheme.MINT)
	moon.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	sh.add_child(moon)
	var cv := VBoxContainer.new()
	cv.add_theme_constant_override("separation", -6)
	cv.alignment = BoxContainer.ALIGNMENT_CENTER
	cv.custom_minimum_size.x = 150
	_clock = UITheme.label("22:00", UITheme.SIZE_HEADING + 4, UITheme.CREAM_TEXT, UITheme.FONT_TITLE)
	_clock_sub = UITheme.label("", UITheme.SIZE_SMALL - 2, UITheme.MUTED, UITheme.FONT_ITALIC)
	cv.add_child(_clock)
	cv.add_child(_clock_sub)
	sh.add_child(cv)
	var sep := ColorRect.new()
	sep.color = Color(UITheme.LAVENDER, 0.35)
	sep.custom_minimum_size = Vector2(2, 0)
	sh.add_child(sep)
	for id in Game.communities:
		var b := TrustBadge.new()
		b.setup(Game.communities[id])
		_badges[id] = b
		sh.add_child(b)
	status.add_child(sh)
	_root.add_child(status)

	# Journal button, top right
	var jb := PanelContainer.new()
	jb.add_theme_stylebox_override("panel", UITheme.plaque_style())
	var jh := HBoxContainer.new()
	jh.add_theme_constant_override("separation", UITheme.GAP_S)
	jh.add_child(UITheme.icon_rect(&"journal", 34, UITheme.PINK))
	jh.add_child(_keycap("Tab"))
	jb.add_child(jh)
	jb.gui_input.connect(func(e: InputEvent):
		if e is InputEventMouseButton and e.pressed and not Game.busy:
			_show_journal(not _journal.visible))
	_root.add_child(jb)
	jb.reset_size()
	jb.position = Vector2(_root.size.x - jb.size.x - m, m)

	# Journal panel, left, under the status bar
	_journal = PanelContainer.new()
	_journal.custom_minimum_size = Vector2(580, 0)
	_journal.position = Vector2(m, 150)
	_journal_body = VBoxContainer.new()
	_journal_body.add_theme_constant_override("separation", UITheme.GAP_M)
	_journal.add_child(_journal_body)
	_journal.hide()
	_root.add_child(_journal)

	# Location plaque, bottom left
	_location = PanelContainer.new()
	_location.add_theme_stylebox_override("panel", UITheme.plaque_style())
	var lh := HBoxContainer.new()
	lh.add_theme_constant_override("separation", UITheme.GAP_S + 4)
	var pin := UITheme.icon_rect(&"location", 32, UITheme.PINK)
	pin.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	lh.add_child(pin)
	var lv := VBoxContainer.new()
	lv.add_theme_constant_override("separation", -4)
	_location_name = UITheme.label("", UITheme.SIZE_LABEL + 2, UITheme.CREAM_TEXT, UITheme.FONT_TITLE)
	_location_sub = UITheme.label("", UITheme.SIZE_SMALL - 2, UITheme.MUTED, UITheme.FONT_ITALIC)
	lv.add_child(_location_name)
	lv.add_child(_location_sub)
	lh.add_child(lv)
	_location.add_child(lh)
	_location.hide()
	_root.add_child(_location)
	_location.set_meta("rest", Vector2(m, _root.size.y - m - 84))
	_location.position = _location.get_meta("rest")

	# Interact prompt, bottom centre
	_prompt = PanelContainer.new()
	_prompt.add_theme_stylebox_override("panel", UITheme.plaque_style())
	var ph := HBoxContainer.new()
	ph.add_theme_constant_override("separation", UITheme.GAP_M)
	ph.add_child(_keycap("E"))
	_prompt_label = UITheme.label("", UITheme.SIZE_BODY, UITheme.CREAM_TEXT)
	ph.add_child(_prompt_label)
	_prompt.add_child(ph)
	_prompt.hide()
	_root.add_child(_prompt)

	# Minimap, bottom right
	_minimap = Minimap.new()
	_root.add_child(_minimap)
	_minimap.position = _root.size - Vector2(Minimap.SIZE + m, Minimap.total_height() + m)

	# Controls hint, left of the minimap; fades back after a few seconds
	_hint = UITheme.label("WASD walk  ·  Shift run  ·  E talk  ·  Tab journal  ·  M map  ·  Esc mouse", UITheme.SIZE_SMALL - 2, UITheme.CREAM_TEXT, UITheme.FONT_ITALIC)
	_hint.add_theme_color_override("font_outline_color", UITheme.INK)
	_hint.add_theme_constant_override("outline_size", 6)
	_root.add_child(_hint)
	_hint.reset_size()
	_hint.position = Vector2(_minimap.position.x - _hint.size.x - UITheme.GAP_L, _root.size.y - _hint.size.y - m)
	_hint.create_tween().tween_property(_hint, "modulate:a", 0.45, 1.5).set_delay(8.0)

	# Ritual host + dialogue box on top
	_ritual_host = Control.new()
	_ritual_host.set_anchors_preset(Control.PRESET_FULL_RECT)
	_ritual_host.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_ritual_host)
	_dialogue = DialogueBox.new()
	_root.add_child(_dialogue)
	_dialogue.picked.connect(_pick)

	# Full map (M), over everything but the dev toolbox
	_map_view = CityMapView.new()
	_root.add_child(_map_view)
	_map_view.opened.connect(_show_journal.bind(false))

	# Developer toolbox (F1), debug builds only
	if OS.is_debug_build():
		var dev := DevToolbox.new()
		_root.add_child(dev)


func _keycap(key: String) -> PanelContainer:
	var k := PanelContainer.new()
	k.add_theme_stylebox_override("panel", UITheme.keycap_style())
	k.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	var l := UITheme.label(key, UITheme.SIZE_LABEL - 4, UITheme.PLUM, UITheme.FONT_TITLE)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.custom_minimum_size.x = 18
	k.add_child(l)
	return k
