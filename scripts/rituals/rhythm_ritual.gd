extends Ritual
## Placeholder ritual used by every community until its real minigame exists:
## a marker sweeps across a bar, press E / Space when it is inside the zone.
## Replace per community by pointing CommunityData.ritual_scene at a new scene.

@export var beats := 6
@export var sweep_seconds := 1.1           ## one pass across the bar
@export var zone_width := 0.18             ## fraction of the bar

var _beat := 0
var _hits := 0
var _t := 0.0
var _zone_start := 0.4
var _active := false

@onready var title: Label = %Title
@onready var info: Label = %Info
@onready var bar: Control = %Bar


func _ready() -> void:
	%Frame.add_theme_stylebox_override("panel", UITheme.dark_style(UITheme.GAP_XL))
	title.add_theme_font_override("font", UITheme.FONT_TITLE)
	title.add_theme_font_size_override("font_size", UITheme.SIZE_HEADING + 6)
	info.add_theme_font_override("font", UITheme.FONT_ITALIC)
	info.add_theme_font_size_override("font_size", UITheme.SIZE_BODY - 2)
	info.add_theme_color_override("font_color", UITheme.MUTED)


func _on_begin() -> void:
	title.text = "%s · %s" % [community.display_name, community.ritual_name] if community else "Ritual"
	title.add_theme_color_override("font_color", community.color if community else UITheme.PINK)
	_next_beat()
	_active = true


func _process(delta: float) -> void:
	if not _active:
		return
	_t += delta / sweep_seconds
	if _t >= 1.0:  # missed the whole pass
		_resolve(false)
	bar.queue_redraw()


func _unhandled_input(event: InputEvent) -> void:
	if _active and (event.is_action_pressed("interact") or event.is_action_pressed("ui_accept")):
		get_viewport().set_input_as_handled()
		_resolve(_t >= _zone_start and _t <= _zone_start + zone_width)
	else:
		super(event)


func _resolve(hit: bool) -> void:
	if hit:
		_hits += 1
	_beat += 1
	if _beat >= beats:
		_active = false
		info.text = "%d / %d" % [_hits, beats]
		await get_tree().create_timer(0.8).timeout
		finish(float(_hits) / beats)
	else:
		_next_beat()


func _next_beat() -> void:
	_t = 0.0
	_zone_start = randf_range(0.3, 0.95 - zone_width)
	info.text = "Press E when the light is inside the glow   ·   %d / %d" % [_hits, beats]


func _on_bar_draw() -> void:
	var size := bar.size
	var accent := community.color if community else UITheme.PINK
	var track := Rect2(0, size.y * 0.3, size.x, size.y * 0.4)
	bar.draw_rect(track.grow(3), UITheme.INK)
	bar.draw_rect(track, UITheme.PLUM_DARK)
	var zone := Rect2(size.x * _zone_start, track.position.y, size.x * zone_width, track.size.y)
	bar.draw_rect(zone.grow(6), Color(accent, 0.25))
	bar.draw_rect(zone, Color(accent, 0.85))
	# beat pips
	for i in beats:
		var c := UITheme.GAIN if i < _hits else (UITheme.CREAM_TEXT if i == _beat else Color(UITheme.MUTED, 0.4))
		bar.draw_circle(Vector2(size.x / 2 + (i - (beats - 1) / 2.0) * 22, size.y + 2), 6, c)
	var x := size.x * clampf(_t, 0, 1)
	bar.draw_rect(Rect2(x - 4, 0, 8, size.y * 0.9), UITheme.INK)
	bar.draw_rect(Rect2(x - 2, 2, 4, size.y * 0.9 - 4), UITheme.CREAM)
