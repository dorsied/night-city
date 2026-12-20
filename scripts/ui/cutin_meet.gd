class_name MeetCutIn
extends Control
## Anime character-intro cut-in played before talking to a subculture.
## A skewed band sweeps in, the icon slams, the name slides the other way,
## then everything exits. Each community has its own look and motion.
## Everything is drawn in _draw from one clock (_t), so frames are reproducible.

signal finished

const LENGTH := 1.4
const OUT_AT := 1.08          ## exit starts here
const TAGLINES := {
	&"emo_punks": "loud · sad · loyal",
	&"opium": "dress code: all black",
	&"jpop_fans": "every call, every move",
	&"block_boys": "the courtyard decides",
}

## >= 0 freezes the clock at this time (for screenshots); never finishes then.
var debug_time := -1.0

var _c: CommunityData
var _style: StringName = &""
var _t := 0.0
var _done := false


func play(community: CommunityData) -> void:
	_c = community
	_style = community.id if TAGLINES.has(community.id) else &"jpop_fans"
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_t = 0.0
	set_process(true)
	queue_redraw()


func _process(delta: float) -> void:
	if _c == null:
		return
	if debug_time >= 0.0:
		_t = debug_time
	else:
		_t += delta
		if _t >= LENGTH:
			_finish()
			return
	queue_redraw()


func _input(event: InputEvent) -> void:
	if _c == null or _done or _t < 0.05:
		return
	var mb := event as InputEventMouseButton
	var click: bool = mb != null and mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT
	if click or event.is_action_pressed("interact") or event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		_finish()


func _finish() -> void:
	if _done:
		return
	_done = true
	set_process(false)
	hide()
	finished.emit()


# --- Easing (fast in, small hold, fast out) -----------------------------------

static func _seg(t: float, a: float, b: float) -> float:
	return clampf((t - a) / (b - a), 0.0, 1.0)

static func _out_expo(x: float) -> float:
	return 1.0 if x >= 1.0 else 1.0 - pow(2.0, -10.0 * x)

static func _in_expo(x: float) -> float:
	return 0.0 if x <= 0.0 else pow(2.0, 10.0 * x - 10.0)

static func _out_back(x: float) -> float:
	var c := 1.6
	return 1.0 + (c + 1.0) * pow(x - 1.0, 3.0) + c * pow(x - 1.0, 2.0)

static func _out_elastic(x: float) -> float:
	if x <= 0.0 or x >= 1.0:
		return clampf(x, 0.0, 1.0)
	return pow(2.0, -10.0 * x) * sin((x * 10.0 - 0.75) * TAU / 3.0) + 1.0

static func _rnd(i: float) -> float:
	var v := sin(i * 12.9898 + 78.233) * 43758.5453
	return v - floor(v)


# --- Drawing --------------------------------------------------------------------

func _draw() -> void:
	if _c == null or _done:
		return
	var t := _t
	var s := size
	var col := _c.color
	var exit := _in_expo(_seg(t, OUT_AT, LENGTH - 0.04))
	var fade := 1.0 - _seg(t, LENGTH - 0.22, LENGTH)
	var slow := _style == &"opium"
	var tin := 0.36 if slow else (0.11 if _style in [&"emo_punks", &"block_boys"] else 0.2)
	var enter := _seg(t, 0.0, tin)
	enter = sin(enter * PI * 0.5) if slow else _out_expo(enter)

	# Dim the game behind; harsh styles flash on impact.
	draw_rect(Rect2(Vector2.ZERO, s), Color(0.04, 0.02, 0.08, 0.5 * fade * minf(1.0, t * 8.0)))
	if _style in [&"block_boys", &"emo_punks"]:
		var fl := 1.0 - _seg(t, 0.1, 0.2)
		if t >= 0.1:
			draw_rect(Rect2(Vector2.ZERO, s), Color(1, 0.95, 0.9, 0.55 * fl))

	# Screen shake (block slams hard, emo twitches).
	var shake := Vector2.ZERO
	if _style == &"block_boys" and t > 0.1:
		var k := floorf(t * 40.0)
		shake = Vector2(_rnd(k) - 0.5, _rnd(k + 7.0) - 0.5) * 46.0 * (1.0 - _seg(t, 0.1, 0.45))
	elif _style == &"emo_punks":
		var k := floorf(t * 14.0)
		shake = Vector2(_rnd(k) - 0.5, _rnd(k + 3.0) - 0.5) * 10.0

	var angle := -0.07 if slow else (-0.16 if _style == &"block_boys" else -0.12)
	draw_set_transform(s * 0.5 + shake, angle, Vector2.ONE)
	var half := s.x * 0.75
	var h := 120.0 if slow else 150.0
	# Accent band lags slightly behind the main band, then leaves first.
	var acc_in := _out_expo(_seg(t, 0.03, tin + 0.05)) if not slow else enter
	_band(-half, lerpf(-half, half, acc_in), -half + 2.0 * half * _in_expo(_seg(t, OUT_AT - 0.04, LENGTH - 0.08)),
		h + 22.0, _accent(col), 0.95 * fade, 1.0)
	var xb := lerpf(-half, half, enter)
	var xa := -half + 2.0 * half * exit
	_band(-half, xb, xa, h, _band_color(col), fade, 0.0)
	_decor(t, maxf(xa, -half), xb, h, col, fade)

	# Icon from the left, name from the right.
	_icon(t, Vector2(-s.x * 0.2 - 900.0 * exit, 0.0), col, fade)
	var drift := -36.0 * _seg(t, 0.35, OUT_AT)
	_name(t, Vector2(-s.x * 0.2 + 175.0 + drift + 1500.0 * exit, 0.0), col, fade)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)


func _band_color(col: Color) -> Color:
	match _style:
		&"emo_punks": return Color("150a10")
		&"opium": return Color("07060a")
		&"block_boys": return col
	return col.lightened(0.05)


func _accent(col: Color) -> Color:
	match _style:
		&"emo_punks": return col.darkened(0.1)
		&"opium": return UITheme.LAVENDER
		&"block_boys": return UITheme.INK
	return UITheme.MINT


## Draws the band from x0..x1 (clipped on the left at clip). jag > 0 tears edges.
func _band(x0: float, x1: float, clip: float, h: float, col: Color, alpha: float, _layer: float) -> void:
	var a := maxf(x0, clip)
	if x1 - a < 2.0 or alpha <= 0.0:
		return
	var pts := PackedVector2Array()
	if _style == &"emo_punks":
		# Torn zig-zag edges, stable per x so they don't crawl.
		var step := 34.0
		var x := a
		while x < x1:
			pts.append(Vector2(x, -h - _rnd(floorf(x / step) + h) * 26.0))
			x += step
		pts.append(Vector2(x1, -h))
		x = x1
		while x > a:
			pts.append(Vector2(x, h + _rnd(floorf(x / step) * 3.1 + h) * 26.0))
			x -= step
		pts.append(Vector2(a, h))
	else:
		var sk := 0.0 if _style == &"opium" else 60.0   # skewed leading edge
		pts = PackedVector2Array([Vector2(a + sk, -h), Vector2(x1 + sk, -h), Vector2(x1 - sk, h), Vector2(a - sk, h)])
	draw_colored_polygon(pts, Color(col, alpha))


func _decor(t: float, xa: float, xb: float, h: float, col: Color, fade: float) -> void:
	if xb - xa < 4.0:
		return
	match _style:
		&"emo_punks":
			# Scratchy ink strokes cut in on a choppy 12 fps clock.
			var tq := floorf(t * 12.0) / 12.0
			for i in 9:
				var appear := 0.08 + i * 0.05
				if tq < appear:
					continue
				var x0 := lerpf(-700.0, 700.0, _rnd(i * 5.0))
				var streak := 220.0 + 260.0 * _rnd(i * 2.0 + 1.0)
				var p := PackedVector2Array()
				for j in 5:
					var u := j / 4.0
					p.append(Vector2(x0 + u * streak, lerpf(-h * 1.25, h * 1.25, u) + (_rnd(i * 9.0 + j + tq) - 0.5) * 18.0))
				var c := col if i % 3 == 0 else Color(0.95, 0.88, 0.85)
				draw_polyline(p, Color(c, (0.35 + 0.4 * _rnd(i + 0.5)) * fade), 2.0 + 3.0 * _rnd(i * 3.0), false)
			draw_line(Vector2(xa, h - 22.0), Vector2(xb, h - 22.0), Color(col, 0.9 * fade), 6.0)
		&"opium":
			# Thin white rules growing out from the centre, drifting smoke.
			var r := 700.0 * sin(_seg(t, 0.12, 0.6) * PI * 0.5)
			for y in [-h + 16.0, h - 16.0]:
				draw_line(Vector2(maxf(-r, xa), y), Vector2(minf(r, xb), y), Color(1, 1, 1, 0.85 * fade), 1.5, true)
			draw_line(Vector2(maxf(-r * 0.4, xa), h - 26.0), Vector2(minf(r * 0.4, xb), h - 26.0), Color(UITheme.LAVENDER, 0.7 * fade), 1.0, true)
			for i in 16:
				var bx := lerpf(-820.0, 820.0, _rnd(i * 1.7)) + t * (30.0 + 40.0 * _rnd(i))
				var by := lerpf(-h - 40.0, h + 30.0, _rnd(i * 4.3)) - t * 26.0
				var rad := 40.0 + 70.0 * _rnd(i * 2.9) + t * 30.0
				var a := 0.022 * fade * _seg(t, 0.05 + 0.03 * i * 0.3, 0.5)
				for k in 8:
					draw_circle(Vector2(bx, by), rad * (1.0 - k * 0.11), Color(0.85, 0.82, 0.95, a))
		&"jpop_fans":
			# Polka dots, a rainbow light swipe, then sparkles and hearts.
			var gap := 52.0
			for gy in range(-2, 3):
				for gx in range(-16, 17):
					var p := Vector2(gx * gap + (gy % 2) * gap * 0.5 + t * 40.0, gy * gap)
					if p.x > xa + 40.0 and p.x < xb - 40.0:
						draw_circle(p, 9.0, Color(1, 1, 1, 0.16 * fade))
			var sw := lerpf(-1100.0, 1100.0, _seg(t, 0.2, 0.7))
			if t > 0.2 and t < 0.7:
				for k in 6:
					var hue := Color.from_hsv(k / 6.0, 0.45, 1.0, 0.32 * fade)
					var x := sw + k * 22.0
					draw_colored_polygon(PackedVector2Array([Vector2(x + 50, -h), Vector2(x + 72, -h), Vector2(x - 28, h), Vector2(x - 50, h)]), hue)
			var org := Vector2(-size.x * 0.2, 0.0)
			var age := _seg(t, 0.16, 0.9)
			if age > 0.0:
				for i in 20:
					var ang := TAU * i / 20.0 + _rnd(i) * 0.3
					var dist := (170.0 + 230.0 * _rnd(i * 3.3)) * _out_expo(age)
					var p := org + Vector2(cos(ang) * 1.6, sin(ang)) * dist
					var sz := (10.0 + 12.0 * _rnd(i * 7.0)) * (1.0 - age * 0.6)
					var c: Color = [Color.WHITE, UITheme.MINT, Color("fff1a8"), Color("ffc6ea")][i % 4]
					c.a = fade * (1.0 - _seg(age, 0.7, 1.0))
					if i % 3 == 0:
						_heart(p, sz, c)
					else:
						_star(p, sz * 1.3, t * 4.0 + i, c)
		&"block_boys":
			# Three tracksuit stripes along the band and a black hem.
			for k in 3:
				var y := h - 30.0 - k * 26.0
				draw_line(Vector2(xa, y), Vector2(xb, y), Color(1, 1, 1, 0.95 * fade), 14.0)
			draw_line(Vector2(xa, -h + 12.0), Vector2(xb, -h + 12.0), Color(UITheme.INK, 0.9 * fade), 18.0)
			# Speed streaks.
			for i in 8:
				var y := lerpf(-h + 40.0, h - 110.0, _rnd(i * 2.0))
				var x := lerpf(900.0, -900.0, fmod(t * 2.4 + _rnd(i), 1.0))
				draw_line(Vector2(maxf(x, xa), y), Vector2(minf(x + 160.0, xb), y), Color(1, 1, 1, 0.3 * fade), 3.0)


func _icon(t: float, pos: Vector2, col: Color, fade: float) -> void:
	var tex := UITheme.icon(_c.id)
	var k := 0.0
	var scl := 1.0
	var alpha := fade
	match _style:
		&"emo_punks":
			k = _seg(t, 0.06, 0.16)
			scl = lerpf(2.6, 1.0, _out_expo(k))
			pos += Vector2(_rnd(floorf(t * 12.0)) - 0.5, _rnd(floorf(t * 12.0) + 1.0) - 0.5) * 12.0
		&"opium":
			k = _seg(t, 0.15, 0.6)
			pos.y += 30.0 * (1.0 - sin(k * PI * 0.5))
			alpha *= k
		&"jpop_fans":
			k = _seg(t, 0.08, 0.6)
			scl = _out_elastic(k)
		&"block_boys":
			k = _seg(t, 0.02, 0.1)
			scl = lerpf(3.4, 1.0, k * k)
	if k <= 0.0:
		return
	var r := 112.0 * scl
	# Medallion behind the icon.
	var disc := Color("07060a") if _style == &"opium" else UITheme.INK
	draw_circle(pos + Vector2(8, 10), r, Color(0, 0, 0, 0.4 * alpha))
	draw_circle(pos, r, Color(disc, alpha))
	var ring := Color.WHITE if _style == &"opium" else col
	draw_arc(pos, r - 10.0 * scl, 0.0, TAU, 64, Color(ring, alpha), 2.0 if _style == &"opium" else 6.0 * scl, true)
	var is_ := 150.0 * scl
	draw_texture_rect(tex, Rect2(pos - Vector2(is_, is_) * 0.5, Vector2(is_, is_)), false, Color(1, 1, 1, alpha))


func _name(t: float, pos: Vector2, col: Color, fade: float) -> void:
	var title := _c.display_name
	var tag: String = TAGLINES.get(_style, "")
	var font: Font = UITheme.FONT_TITLE
	var fs := 104
	var k := _out_expo(_seg(t, 0.1, 0.34))
	var tk := _out_expo(_seg(t, 0.2, 0.44))
	var off := 700.0 * (1.0 - k)
	var name_col := UITheme.CREAM
	var outline := UITheme.INK
	match _style:
		&"emo_punks":
			var j := floorf(t * 12.0)
			pos += Vector2(_rnd(j * 1.3) - 0.5, _rnd(j * 2.1) - 0.5) * 9.0
			# Chromatic split shadow.
			draw_string(font, pos + Vector2(off + 7, -6), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(col, 0.8 * fade * k))
		&"opium":
			k = _seg(t, 0.2, 0.7)
			off = 0.0
			tk = _seg(t, 0.4, 0.85)
			name_col = Color.WHITE
			_spaced(title.to_upper(), pos + Vector2(0, -6), UITheme.FONT_LABEL, 64, lerpf(34.0, 20.0, sin(k * PI * 0.5)), Color(1, 1, 1, fade * k))
			_spaced(tag, pos + Vector2(4, 58), UITheme.FONT_ITALIC, 30, 6.0 * (1.0 - tk) + 2.0, Color(UITheme.LAVENDER, fade * tk))
			return
		&"jpop_fans":
			k = _seg(t, 0.12, 0.5)
			off = 380.0 * (1.0 - _out_back(k)) if k < 1.0 else 0.0
			outline = col.darkened(0.55)
			draw_string(font, pos + Vector2(off + 8, 8), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(UITheme.MINT, fade * minf(k * 3.0, 1.0)))
		&"block_boys":
			title = title.to_upper()
			fs = 92
			name_col = Color.WHITE
			draw_string(font, pos + Vector2(off + 10, 10), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(UITheme.INK, fade * k))
	if k <= 0.0:
		return
	var a := fade * minf(k * 3.0, 1.0)
	draw_string_outline(font, pos + Vector2(off, 0), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, 14, Color(outline, a))
	draw_string(font, pos + Vector2(off, 0), title, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, Color(name_col, a))
	# Tagline slides in a beat later on a small plaque.
	if tk <= 0.0:
		return
	var tfont: Font = UITheme.FONT_ITALIC if _style == &"jpop_fans" else UITheme.FONT_LABEL
	var tfs := 34
	var tp := pos + Vector2(6.0 + 500.0 * (1.0 - tk), 64)
	var w := tfont.get_string_size(tag, HORIZONTAL_ALIGNMENT_LEFT, -1, tfs).x
	var plate := UITheme.INK if _style != &"emo_punks" else col
	draw_rect(Rect2(tp + Vector2(-14, -32), Vector2(w + 28, 46)), Color(plate, 0.85 * fade * tk))
	draw_string(tfont, tp, tag, HORIZONTAL_ALIGNMENT_LEFT, -1, tfs, Color(UITheme.CREAM_TEXT, fade * tk))


## Letter-spaced text (opium's wide, quiet title).
func _spaced(text: String, pos: Vector2, font: Font, fs: int, spacing: float, c: Color) -> void:
	var x := pos.x
	for ch in text:
		draw_string(font, Vector2(x, pos.y), ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, c)
		x += font.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x + spacing


func _star(p: Vector2, r: float, rot: float, c: Color) -> void:
	var pts := PackedVector2Array()
	for i in 8:
		var rr := r if i % 2 == 0 else r * 0.3
		var a := rot * 0.3 + i * TAU / 8.0
		pts.append(p + Vector2(cos(a), sin(a)) * rr)
	draw_colored_polygon(pts, c)


func _heart(p: Vector2, r: float, c: Color) -> void:
	draw_circle(p + Vector2(-r * 0.5, -r * 0.2), r * 0.55, c)
	draw_circle(p + Vector2(r * 0.5, -r * 0.2), r * 0.55, c)
	draw_colored_polygon(PackedVector2Array([p + Vector2(-r * 1.02, 0), p + Vector2(r * 1.02, 0), p + Vector2(0, r * 1.15)]), c)
