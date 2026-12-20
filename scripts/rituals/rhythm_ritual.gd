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


func _on_begin() -> void:
	title.text = "%s · %s" % [community.display_name, community.ritual_name] if community else "Ritual"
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
	info.text = "Press E when the line is in the zone   %d / %d" % [_hits, beats]


func _on_bar_draw() -> void:
	var size := bar.size
	var accent := community.color if community else Color(0.89, 0.35, 0.72)
	bar.draw_rect(Rect2(Vector2.ZERO, size), Color(0, 0, 0, 0.6))
	bar.draw_rect(Rect2(size.x * _zone_start, 0, size.x * zone_width, size.y), accent * Color(1, 1, 1, 0.7))
	bar.draw_rect(Rect2(size.x * clampf(_t, 0, 1) - 3, -8, 6, size.y + 16), Color.WHITE)
