class_name TrustBadge
extends Control
## One community in the status bar: its icon with a trust chip, like the
## stat badges in pear's reference. Animates every change: the number counts,
## the badge pops, the chip flashes green / red and the delta floats up.

const SIZE := Vector2(64, 64)

var community: CommunityData
var _icon: TextureRect
var _chip: PanelContainer
var _chip_style: StyleBoxFlat
var _number: Label
var _shown := 0
var _met := false
var _tween: Tween


func setup(c: CommunityData) -> void:
	community = c
	custom_minimum_size = SIZE
	pivot_offset = SIZE / 2
	tooltip_text = c.display_name
	_icon = UITheme.icon_rect(c.id, 40, c.color)
	_icon.position = Vector2(4, 2)
	_icon.size = Vector2(40, 40)
	add_child(_icon)

	_chip_style = StyleBoxFlat.new()
	_chip_style.set_corner_radius_all(14)
	_chip_style.border_color = UITheme.INK
	_chip_style.set_border_width_all(2)
	_chip_style.content_margin_left = 8
	_chip_style.content_margin_right = 8
	_chip = PanelContainer.new()
	_chip.add_theme_stylebox_override("panel", _chip_style)
	_chip.position = Vector2(26, 34)
	_number = UITheme.label("0", UITheme.SIZE_SMALL, UITheme.INK, UITheme.FONT_LABEL)
	_number.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_number.custom_minimum_size.x = 18
	_chip.add_child(_number)
	add_child(_chip)
	sync(false)


## Updates without animation (load, reset).
func sync(met: bool) -> void:
	_met = met
	_shown = Game.trust.get_value(community.id)
	_redraw(_shown)


func _redraw(value: int) -> void:
	_number.text = str(value) if _met else "?"
	_icon.modulate = community.color if _met else Color(UITheme.MUTED, 0.55)
	_chip_style.bg_color = _chip_color(value)


func _chip_color(value: int) -> Color:
	if not _met:
		return UITheme.MUTED
	if value >= Trust.LEVELS[1][1]:    # friend or better
		return UITheme.GAIN
	if value < 0:
		return UITheme.LOSS
	return UITheme.CREAM


## Animated change.
func change(value: int, delta: int, met: bool) -> void:
	_met = met
	var from := _shown
	_shown = value
	if _tween:
		_tween.kill()
	_tween = create_tween().set_parallel()
	_tween.tween_method(func(v: float): _number.text = str(roundi(v)) if _met else "?",
		float(from), float(value), UITheme.SLOW).set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	scale = Vector2.ONE
	_tween.tween_property(self, "scale", Vector2.ONE * 1.25, UITheme.FAST).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	_tween.chain().tween_property(self, "scale", Vector2.ONE, UITheme.MEDIUM).set_trans(Tween.TRANS_ELASTIC).set_ease(Tween.EASE_OUT)
	var flash := UITheme.GAIN if delta > 0 else UITheme.LOSS
	_chip_style.bg_color = flash.lightened(0.35)
	var t2 := create_tween()
	t2.tween_property(_chip_style, "bg_color", _chip_color(value), UITheme.SLOW).set_delay(UITheme.FAST)
	_icon.modulate = community.color
	_float_delta(delta, flash)


func _float_delta(delta: int, color: Color) -> void:
	var l := UITheme.label("%+d" % delta, UITheme.SIZE_LABEL, color, UITheme.FONT_TITLE)
	l.add_theme_color_override("font_outline_color", UITheme.INK)
	l.add_theme_constant_override("outline_size", 8)
	l.position = Vector2(14, 58)
	l.z_index = 5
	add_child(l)
	var t := l.create_tween().set_parallel()
	t.tween_property(l, "position:y", 86.0, 1.2).set_trans(Tween.TRANS_QUAD).set_ease(Tween.EASE_OUT)
	t.tween_property(l, "modulate:a", 0.0, 0.5).set_delay(0.9)
	t.chain().tween_callback(l.queue_free)
