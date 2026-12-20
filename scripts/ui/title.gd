extends Control
## Title screen: Continue (if there is a save), New night, Quit.
## Same look as the in-game UI (UITheme): night sky, carved frame, banners.

var _stars: Array[Vector3] = []   # x, y, phase
var _t := 0.0


func _ready() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	theme = UITheme.get_theme()
	set_anchors_preset(Control.PRESET_FULL_RECT)
	var rng := RandomNumberGenerator.new()
	rng.seed = 7
	for i in 90:
		_stars.append(Vector3(rng.randf(), rng.randf() * 0.75, rng.randf() * TAU))

	var sky := TextureRect.new()
	var grad := GradientTexture2D.new()
	grad.gradient = Gradient.new()
	grad.gradient.set_color(0, Color("120c1e"))
	grad.gradient.set_color(1, Color("3b2762"))
	grad.fill_from = Vector2(0.5, 0)
	grad.fill_to = Vector2(0.5, 1)
	sky.texture = grad
	sky.set_anchors_preset(Control.PRESET_FULL_RECT)
	sky.stretch_mode = TextureRect.STRETCH_SCALE
	sky.show_behind_parent = true
	add_child(sky)

	var moon := UITheme.icon_rect(&"moon", 220, Color(UITheme.MINT, 0.85))
	moon.position = Vector2(1460, 120)
	add_child(moon)

	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", UITheme.dark_style(UITheme.GAP_XL))
	frame.custom_minimum_size = Vector2(720, 0)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", UITheme.GAP_M)
	v.add_child(UITheme.label("Chiro Moon", UITheme.SIZE_DISPLAY + 24, UITheme.PINK, UITheme.FONT_TITLE))
	var tag := UITheme.label("One night. A new city. Find your people before sunrise.", UITheme.SIZE_BODY, UITheme.MUTED, UITheme.FONT_ITALIC)
	tag.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	tag.custom_minimum_size.x = 640
	v.add_child(tag)
	var gap := Control.new()
	gap.custom_minimum_size.y = UITheme.GAP_L
	v.add_child(gap)
	var buttons: Array[Button] = []
	if SaveGame.exists():
		buttons.append(_button("Continue the night", _on_continue))
	buttons.append(_button("A new night", Game.new_game))
	var gfx := _button("Graphics: %s" % Graphics.level_name(), Callable())
	gfx.pressed.connect(func():
		Graphics.cycle()
		gfx.text = "Graphics: %s" % Graphics.level_name())
	gfx.tooltip_text = "Low / Medium / High. Medium caps at 60 fps and renders a bit below full resolution."
	buttons.append(gfx)
	buttons.append(_button("Leave", get_tree().quit))
	for b in buttons:
		v.add_child(b)
	frame.add_child(v)
	add_child(frame)
	frame.reset_size()
	var rest := Vector2(160, (get_viewport_rect().size.y - frame.size.y) / 2)
	frame.position = rest + Vector2(0, 30)
	frame.modulate.a = 0.0
	var t := create_tween().set_parallel().set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	t.tween_property(frame, "modulate:a", 1.0, UITheme.SLOW)
	t.tween_property(frame, "position", rest, UITheme.SLOW)
	buttons[0].grab_focus.call_deferred()


func _button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0, 62)
	b.pressed.connect(action)
	b.mouse_entered.connect(b.grab_focus)
	return b


func _on_continue() -> void:
	Game.continue_game()


func _process(delta: float) -> void:
	_t += delta
	queue_redraw()


func _draw() -> void:
	var s := get_viewport_rect().size
	for st in _stars:
		var a := 0.35 + 0.35 * sin(_t * 1.3 + st.z)
		draw_rect(Rect2(st.x * s.x, st.y * s.y, 3, 3), Color(UITheme.CREAM, a))
