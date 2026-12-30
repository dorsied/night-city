class_name RitualCutIn
extends Control
## Anime "Ritual Expansion" cut-in before a ritual minigame (~2.6 s).
## Mixes three references: JJK domain expansion (black void, red perspective
## grid, electric tendrils, kanji subtitle), One Piece SFX ("ドン!!" in black
## blocks with white outline, speed lines) and JoJo key art (gold diamond
## pattern, star sparkles, ゴゴゴ).
##   0.00 white flash -> black void, red grid tunnel rushes at the camera
##   0.35 "ドン!!" slams in (impact frame, shake, lightning from the centre)
##   0.90 gold diamond band wipes in, stars burst, title slams in per glyph
##   2.18 punch-in zoom -> cut to white -> fade out, emit finished
## Everything is drawn in _draw() from one time value, so `time_override`
## (>= 0) freezes the animation at that time for screenshots / tests.
## Skip: E / Space / Enter / left click (jumps to the punch-out).
##
## Japanese glyphs come from a SUBSET of Dela Gothic One. Any new Japanese text
## here must be added to CHARS in tools/ui/subset_jp_font.py and the script
## re-run, otherwise the new glyphs render as boxes.

signal finished

const FONT_JP := preload("res://assets/ui/fonts/DelaGothicOne-cutin.ttf")
const LENGTH := 2.6
const T_DON := 0.35
const T_TITLE := 0.9
const T_PUNCH := 2.18
const T_WHITE := 2.32
## Domain name per community (JJK-style "儀式展開『...』").
const DOMAIN := {
	&"emo_punks": "絶叫舞踏場",
	&"opium": "漆黒の門",
	&"jpop_fans": "推し光の舞台",
	&"block_boys": "団地の掟",
}
const VOID := Color("07040c")
const RED := Color("ff2638")
const GOLD := Color("f2c14a")
const GOLD_DARK := Color("b8801c")

## Debug / tests: >= 0 freezes the cut-in at this time (never finishes).
@export var time_override := -1.0

var _t := 0.0
var _done := false
var _community: CommunityData
var _accent := Color.WHITE
var _title := ""
var _sub := ""
var _inv := false              # impact frame: colours inverted
var _k := 1.0                  # px scale vs 1080p
var _base := Transform2D.IDENTITY
var _rng := RandomNumberGenerator.new()
var _sub_font := FontVariation.new()


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	mouse_filter = Control.MOUSE_FILTER_STOP
	_sub_font.base_font = UITheme.FONT_TITLE
	_sub_font.spacing_glyph = 4
	set_process(_community != null)


func play(community: CommunityData) -> void:
	_community = community
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_accent = community.color if community else Color.WHITE
	var id: StringName = community.id if community else &""
	_title = "儀式展開『%s』" % DOMAIN[id] if DOMAIN.has(id) else "儀式展開"
	_sub = "Ritual Expansion  ·  %s" % (community.ritual_name if community else "")
	_t = 0.0
	set_process(true)
	queue_redraw()


func _process(delta: float) -> void:
	if _done:
		return
	if time_override >= 0.0:
		_t = time_override
	else:
		_t += delta
		if _t >= LENGTH:
			_done = true
			finished.emit()
			return
	queue_redraw()


func _input(event: InputEvent) -> void:
	if _done or _community == null:
		return
	var mb := event as InputEventMouseButton
	var click: bool = mb != null and mb.pressed and mb.button_index == MOUSE_BUTTON_LEFT
	if click or event.is_action_pressed("interact") or event.is_action_pressed("ui_accept"):
		get_viewport().set_input_as_handled()
		if time_override < 0.0:
			_t = maxf(_t, T_PUNCH)


# --- Helpers -----------------------------------------------------------------

static func _ease_out(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return 1.0 - pow(1.0 - x, 3.0)


static func _back(x: float, s := 2.4) -> float:
	x = clampf(x, 0.0, 1.0) - 1.0
	return 1.0 + (s + 1.0) * x * x * x + s * x * x


static func _decay(t: float, start: float, rate: float) -> float:
	return exp(-(t - start) * rate) if t >= start else 0.0


## Colour through the impact-frame inversion.
func _c(col: Color) -> Color:
	return Color(1.0 - col.r, 1.0 - col.g, 1.0 - col.b, col.a) if _inv else col


## Sets the canvas transform to camera (shake/zoom) * local.
func _xf(local := Transform2D.IDENTITY) -> void:
	draw_set_transform_matrix(_base * local)


## Draws text centred on the origin of the current transform, with outlines.
func _text(font: Font, text: String, fs: int, fill: Color, outlines: Array = [], at := Vector2.ZERO) -> void:
	var sz := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs)
	var pos := at + Vector2(-sz.x * 0.5, -sz.y * 0.5 + font.get_ascent(fs))
	for o in outlines:
		draw_string_outline(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, int(o[0]), _c(o[1]))
	draw_string(font, pos, text, HORIZONTAL_ALIGNMENT_LEFT, -1, fs, _c(fill))


func _star(center: Vector2, r: float, rot: float, col: Color) -> void:
	var pts := PackedVector2Array()
	for i in 8:
		var a := rot + i * TAU / 8.0
		pts.append(center + Vector2.from_angle(a) * (r if i % 2 == 0 else r * 0.2))
	draw_polygon(pts, [_c(col)])


# --- Drawing -----------------------------------------------------------------

func _draw() -> void:
	if _community == null:
		return
	var t := _t
	var s := size if size.y >= 2.0 else get_viewport_rect().size
	var c := s * 0.5
	_k = s.y / 1080.0
	draw_set_transform_matrix(Transform2D.IDENTITY)
	if t >= T_WHITE:   # cut to white, then fade back to the world
		draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, 1.0 - _ease_out((t - T_WHITE - 0.06) / 0.22)))
		return
	_inv = (t >= T_DON and t < T_DON + 0.034) or (t >= T_TITLE and t < T_TITLE + 0.034)
	draw_rect(Rect2(Vector2.ZERO, s), _c(VOID))

	# Camera: decaying shake on each hit + zoom kick + final punch-in.
	var hit := _decay(t, T_DON, 7.0) * 30.0 + _decay(t, T_TITLE, 9.0) * 18.0 + _decay(t, 1.0, 3.0) * 3.0
	var shake := Vector2(sin(t * 97.0), cos(t * 83.0 + 1.3)) * hit * _k
	var zoom := 1.0 + _decay(t, T_DON, 10.0) * 0.07 + _decay(t, T_TITLE, 12.0) * 0.04
	var punch := clampf((t - T_PUNCH) / (T_WHITE - T_PUNCH), 0.0, 1.0)
	zoom += punch * punch * punch * 0.9
	var rot := sin(t * 61.0) * hit * 0.0006
	_base = Transform2D(rot, Vector2(zoom, zoom), 0.0, c + shake) * Transform2D(0.0, -c)
	_xf()

	_draw_grid(t, s, c)
	_draw_speed_lines(t, s, c)
	if t >= T_DON:
		_draw_core_glow(t, c)
		_draw_lightning(t, c)
	if t >= T_TITLE:
		_draw_band(t, s, c)
	if t >= T_DON:
		_draw_don(t, s, c)
	if t >= T_TITLE:
		_draw_stars(t, s, c)
		_draw_gogogo(t, s)
		_draw_title(t, c)

	draw_set_transform_matrix(Transform2D.IDENTITY)
	# Opening flash and the final white-out.
	var flash := 1.0 - clampf((t - 0.04) / 0.1, 0.0, 1.0)
	flash = maxf(flash, clampf((t - T_PUNCH - 0.05) / (T_WHITE - T_PUNCH - 0.05), 0.0, 1.0))
	if flash > 0.0:
		draw_rect(Rect2(Vector2.ZERO, s), Color(1, 1, 1, flash))


## JJK domain: red wireframe tunnel whose rings rush at the camera.
func _draw_grid(t: float, s: Vector2, c: Vector2) -> void:
	if t < 0.08:
		return
	var a := clampf((t - 0.08) / 0.15, 0.0, 1.0) * (1.0 - 0.35 * clampf((t - T_TITLE) / 0.3, 0.0, 1.0))
	var tt := t - 0.08
	var phase := 7.0 * (1.0 - exp(-4.0 * tt)) + 0.9 * tt
	var e := s * 0.5
	const N := 14
	const DZ := 0.75
	var far := 1.0 + N * DZ
	var col := _c(RED)
	var dim := _c(Color(RED, 0.0))
	# Longitudinal lines: from the far ring out past the screen edge.
	var edge := PackedVector2Array()
	for j in 9:
		var f := lerpf(-1.0, 1.0, j / 8.0)
		edge.append(Vector2(f * e.x, e.y))
		edge.append(Vector2(f * e.x, -e.y))
		if j > 0 and j < 8:
			edge.append(Vector2(e.x, f * e.y))
			edge.append(Vector2(-e.x, f * e.y))
	for p in edge:
		draw_polyline_colors(PackedVector2Array([c + p / far, c + p * 1.6]),
			PackedColorArray([dim, Color(col, a)]), 2.0 * _k, true)
	# Rings.
	for i in N:
		var z := 1.0 + fposmod(i * DZ - phase, N * DZ)
		var ra := a * pow(clampf(1.15 - z / far, 0.0, 1.0), 1.4)
		if ra <= 0.01:
			continue
		var h := e / z
		var ring := PackedVector2Array([c + Vector2(-h.x, -h.y), c + Vector2(h.x, -h.y),
			c + Vector2(h.x, h.y), c + Vector2(-h.x, h.y), c + Vector2(-h.x, -h.y)])
		var w := maxf(1.0, 5.0 * _k / sqrt(z))
		draw_polyline(ring, Color(col, ra * 0.18), w * 4.0)
		draw_polyline(ring, Color(col, ra), w)


## Manga speed lines: thin wedges from the screen edges toward the centre.
func _draw_speed_lines(t: float, s: Vector2, c: Vector2) -> void:
	if t < 0.1:
		return
	var diag := s.length() * 0.55
	var amount := 0.45 + 0.55 * maxf(_decay(t, T_DON, 3.0), _decay(t, T_TITLE, 3.0))
	_rng.seed = hash(int(t * 24.0))
	for i in 70:
		var ang := _rng.randf() * TAU
		var half := _rng.randf_range(0.003, 0.014)
		var r_in := diag * _rng.randf_range(0.42, 0.85) * (1.15 - 0.3 * amount)
		var col := _accent if i % 3 == 0 else Color.WHITE
		col.a = _rng.randf_range(0.35, 0.9) * amount
		draw_polygon(PackedVector2Array([c + Vector2.from_angle(ang) * r_in,
			c + Vector2.from_angle(ang - half) * diag * 1.2, c + Vector2.from_angle(ang + half) * diag * 1.2]),
			[_c(col)])


## Pulsing energy orb behind the SFX.
func _draw_core_glow(t: float, c: Vector2) -> void:
	var pulse := 1.0 + 0.08 * sin(t * 40.0)
	var r := 260.0 * _k * pulse * (0.6 + 0.4 * _back((t - T_DON) / 0.2))
	for i in 5:
		draw_circle(c, r * (1.0 - i * 0.17), _c(Color(_accent, 0.08 + i * 0.03)))
	draw_circle(c, r * 0.18, _c(Color(1, 1, 1, 0.5)))


## Electric tendrils in the community colour, re-rolled ~15 times a second.
func _draw_lightning(t: float, c: Vector2) -> void:
	_rng.seed = hash(int(t * 15.0) + 7)
	var grow := _ease_out((t - T_DON) / 0.15)
	for b in 7:
		var ang := b * TAU / 7.0 + _rng.randf_range(-0.4, 0.4)
		var p := c + Vector2.from_angle(ang) * 50.0 * _k
		var pts := PackedVector2Array([p])
		var branch := PackedVector2Array()
		for i in 10:
			ang += _rng.randf_range(-0.55, 0.55)
			p += Vector2.from_angle(ang) * _rng.randf_range(40.0, 85.0) * _k * grow
			pts.append(p)
			if i == 4:
				var q := p
				var ba := ang + _rng.randf_range(0.5, 0.9) * (1.0 if _rng.randf() < 0.5 else -1.0)
				branch.append(q)
				for j in 4:
					ba += _rng.randf_range(-0.6, 0.6)
					q += Vector2.from_angle(ba) * _rng.randf_range(30.0, 55.0) * _k * grow
					branch.append(q)
		for line in [pts, branch]:
			draw_polyline(line, _c(Color(_accent, 0.22)), 16.0 * _k)
			draw_polyline(line, _c(_accent.lightened(0.2)), 5.0 * _k)
			draw_polyline(line, _c(Color(1, 1, 1, 0.95)), 2.0 * _k)


## JoJo title card: slanted band of gold diamonds with black/colour edges.
func _draw_band(t: float, s: Vector2, c: Vector2) -> void:
	var w := 68.0 * _k
	var h := 88.0 * _k
	var hh := h * 2.0
	var length := s.x * 0.75
	var reveal := lerpf(-length, length, _ease_out((t - T_TITLE) / 0.16))
	var open := _back((t - T_TITLE) / 0.2, 1.6)
	_xf(Transform2D(-0.06, Vector2(1.0, open), 0.0, c))
	draw_rect(Rect2(-length, -hh - 22.0 * _k, reveal + length, 2.0 * hh + 44.0 * _k), _c(Color.BLACK))
	draw_rect(Rect2(-length, -hh - 12.0 * _k, reveal + length, 2.0 * hh + 24.0 * _k), _c(_accent))
	draw_rect(Rect2(-length, -hh, reveal + length, 2.0 * hh), _c(GOLD_DARK))
	var drift := fmod(t * 30.0 * _k, w)
	for j in range(-4, 5, 2):
		var y := j * h * 0.5
		for i in range(-int(length / w) - 1, int(length / w) + 2):
			var x := i * w - drift
			if x + w * 0.5 > reveal:
				continue
			var lit := 0.12 * sin(x * 0.01 + t * 6.0)
			var pts := PackedVector2Array([Vector2(x, maxf(y - h * 0.5, -hh)), Vector2(x + w * 0.5, y),
				Vector2(x, minf(y + h * 0.5, hh)), Vector2(x - w * 0.5, y)])
			draw_polygon(pts, [_c(GOLD.lightened(lit))])
	# Sheen sweeping across.
	var sx := lerpf(-length, length, clampf((t - 0.98) / 0.5, 0.0, 1.0))
	draw_polygon(PackedVector2Array([Vector2(sx - 60 * _k, -hh), Vector2(sx + 30 * _k, -hh),
		Vector2(sx - 30 * _k, hh), Vector2(sx - 120 * _k, hh)]), [_c(Color(1, 1, 1, 0.35))])
	# Wipe edge.
	if reveal < length:
		draw_rect(Rect2(reveal - 10.0 * _k, -hh - 22.0 * _k, 20.0 * _k, 2.0 * hh + 44.0 * _k), _c(Color.WHITE))
	# Black ribbon for the English line.
	var rib := clampf((t - 1.2) / 0.15, 0.0, 1.0)
	if rib > 0.0:
		var rw := 2.0 * length * _ease_out(rib)
		draw_rect(Rect2(-length, 68.0 * _k, rw, 58.0 * _k), _c(Color(0, 0, 0, 0.9)))
		draw_rect(Rect2(-length, 72.0 * _k, rw, 3.0 * _k), _c(Color(_accent, 0.9)))
		draw_rect(Rect2(-length, 119.0 * _k, rw, 3.0 * _k), _c(Color(_accent, 0.9)))
	_xf()


## One Piece SFX: "ドン!!" in black blocks, white outline, on a white burst.
func _draw_don(t: float, s: Vector2, c: Vector2) -> void:
	var slam := (t - T_DON) / 0.14
	var sc := lerpf(2.6, 1.0, _back(slam, 1.8))
	var move := _back((t - T_TITLE) / 0.22, 1.4)
	var pos := c.lerp(Vector2(s.x * 0.2, s.y * 0.17), move)
	sc *= lerpf(1.0, 0.5, move)
	var ang := lerpf(-0.14, -0.2, move) + sin(t * 30.0) * 0.01
	_xf(Transform2D(ang, Vector2(sc, sc), 0.0, pos))
	# Jagged burst behind the glyphs.
	_rng.seed = 4242
	var burst := PackedVector2Array()
	for i in 36:
		var a := i * TAU / 36.0
		var r := _rng.randf_range(1.0, 1.35) if i % 2 == 0 else 0.78
		burst.append(Vector2(cos(a) * 520.0, sin(a) * 250.0) * r * _k)
	var outline := burst.duplicate()
	outline.append(burst[0])
	draw_polygon(burst, [_c(Color.WHITE)])
	draw_polyline(outline, _c(Color.BLACK), 8.0 * _k)
	var fs := int(250.0 * _k)
	_text(FONT_JP, "ドン!!", fs, Color.BLACK,
		[[int(56 * _k), Color.BLACK], [int(32 * _k), Color.WHITE]], Vector2(0, -6.0 * _k))
	_xf()


## JoJo "menacing" ゴゴゴ, top right, wobbling.
func _draw_gogogo(t: float, s: Vector2) -> void:
	var spots := [Vector2(0.74, 0.11), Vector2(0.83, 0.2), Vector2(0.92, 0.12)]
	for i in spots.size():
		var a := _back((t - 1.05 - i * 0.07) / 0.18)
		if a <= 0.0:
			continue
		var p: Vector2 = spots[i] * s + Vector2(sin(t * 47.0 + i), cos(t * 39.0 + i * 2.0)) * 3.0 * _k
		_xf(Transform2D(0.12 - i * 0.05, Vector2(a, a), 0.0, p))
		_text(FONT_JP, "ゴ", int(110 * _k), _accent.lightened(0.15),
			[[int(30 * _k), Color.BLACK], [int(14 * _k), Color.WHITE]])
	_xf()


## Four-point sparkles bursting out of the title card.
func _draw_stars(t: float, s: Vector2, c: Vector2) -> void:
	_rng.seed = 99
	for i in 16:
		var side := -1.0 if i % 2 == 0 else 1.0
		var off := Vector2(_rng.randf_range(-0.46, 0.46) * s.x, side * _rng.randf_range(0.2, 0.44) * s.y)
		var start := T_TITLE + 0.05 + i * 0.025
		var size_k := _rng.randf_range(0.5, 1.2)
		var life := t - start
		if life < 0.0:
			continue
		var p := c + off * (0.6 + 0.4 * _ease_out(life / 0.4))
		var r := 46.0 * _k * size_k * _back(life / 0.25) * (0.8 + 0.2 * sin(t * 18.0 + i))
		draw_circle(p, r * 0.7, _c(Color(1, 0.95, 0.7, 0.18)))
		_star(p, r, life * 2.0, Color.WHITE)
		_star(p, r * 0.55, life * 2.0 + PI / 8.0, Color(GOLD, 0.9))


## Title: per-glyph slam with chromatic split, then the English line.
func _draw_title(t: float, c: Vector2) -> void:
	var fs := int(136 * _k)
	var widths: Array[float] = []
	var total := 0.0
	for ch in _title:
		var wch := FONT_JP.get_string_size(ch, HORIZONTAL_ALIGNMENT_LEFT, -1, fs).x
		widths.append(wch)
		total += wch
	var band := Transform2D(-0.06, c)
	var x := -total * 0.5
	for i in _title.length():
		var start := T_TITLE + 0.06 + i * 0.04
		var p := (t - start) / 0.16
		x += widths[i] * 0.5
		if p > 0.0:
			var sc := lerpf(1.7, 1.0, _back(p, 2.0))
			var at := Vector2(x, -42.0 * _k)
			var split := (14.0 * _decay(t, start, 8.0) + 3.0) * _k
			var named := i >= 4
			_xf(band * Transform2D(0.0, Vector2(sc, sc), 0.0, at))
			var a := clampf(p * 3.0, 0.0, 1.0)
			_text(FONT_JP, _title[i], fs, Color(1.0, 0.1, 0.25, 0.75 * a), [], Vector2(-split, 0))
			_text(FONT_JP, _title[i], fs, Color(0.1, 0.9, 1.0, 0.75 * a), [], Vector2(split, 0))
			# Ink extrusion (hard drop shadow), then the glyph.
			_text(FONT_JP, _title[i], fs, Color(0, 0, 0, a), [[int(30 * _k), Color(0, 0, 0, a)]], Vector2(7, 9) * _k)
			var fill := Color.WHITE if not named or _title[i] in "『』" else Color("fff4d6")
			_text(FONT_JP, _title[i], fs, Color(fill, a),
				[[int(30 * _k), Color(0, 0, 0, a)], [int(12 * _k), Color(_accent.darkened(0.3), a)]])
		x += widths[i] * 0.5
	var e := _ease_out((t - 1.28) / 0.25)
	if e > 0.0:
		_xf(band * Transform2D(0.0, Vector2(0, 97.0 * _k + (1.0 - e) * 20.0 * _k)))
		_text(_sub_font, _sub, int(36 * _k), Color(UITheme.CREAM, e))
	_xf()
