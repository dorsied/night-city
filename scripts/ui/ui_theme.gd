class_name UITheme
extends RefCounted
## One place for the UI look: palette, type scale, spacing, frames, motion.
## Frames are pixel-art 9-slices from tools/ui/make_ui_textures.py (drawn at
## 1x, saved at FRAME_SCALE), so margins below are 1x margins * FRAME_SCALE.

# --- Palette (night palette + warm neutrals) ---------------------------------
const INK := Color("1c1328")          ## darkest outline / text on cream
const PLUM := Color("3b2762")
const PLUM_DARK := Color("241838")
const LAVENDER := Color("ac9acc")
const PINK := Color("e258b7")
const MINT := Color("8febdc")
const CREAM := Color("f3e7d8")
const CREAM_TEXT := Color("efe2d0")   ## light text on dark frames
const MUTED := Color("b7a8c9")        ## secondary text on dark frames
const GAIN := Color("9fd8a8")         ## trust up
const LOSS := Color("ef7f8f")         ## trust down

# --- Type scale (1080p) ------------------------------------------------------
const FONT_BODY := preload("res://assets/ui/fonts/Alegreya-Variable.ttf")
const FONT_ITALIC := preload("res://assets/ui/fonts/Alegreya-Italic-Variable.ttf")
const FONT_TITLE := preload("res://assets/ui/fonts/AlegreyaSC-Bold.ttf")
const FONT_LABEL := preload("res://assets/ui/fonts/AlegreyaSC-Medium.ttf")
const SIZE_SMALL := 20
const SIZE_BODY := 28
const SIZE_LABEL := 26
const SIZE_HEADING := 34
const SIZE_DISPLAY := 72

# --- Spacing (8 px grid) -----------------------------------------------------
const GAP_XS := 4
const GAP_S := 8
const GAP_M := 16
const GAP_L := 24
const GAP_XL := 40
const SCREEN_MARGIN := 32

# --- Motion ------------------------------------------------------------------
const FAST := 0.15
const MEDIUM := 0.3
const SLOW := 0.6
const TYPE_CHARS_PER_SEC := 55.0

const FRAME_SCALE := 3
const FRAMES := "res://assets/ui/frames/"

const ICONS := {
	&"emo_punks": preload("res://assets/ui/icons/guitar.svg"),
	&"opium": preload("res://assets/ui/icons/flame.svg"),
	&"jpop_fans": preload("res://assets/ui/icons/mic-vocal.svg"),
	&"block_boys": preload("res://assets/ui/icons/car.svg"),
	&"moon": preload("res://assets/ui/icons/moon.svg"),
	&"journal": preload("res://assets/ui/icons/book-open.svg"),
	&"location": preload("res://assets/ui/icons/map-pin.svg"),
	&"save": preload("res://assets/ui/icons/bookmark.svg"),
	&"unlock": preload("res://assets/ui/icons/sparkles.svg"),
	&"home": preload("res://assets/ui/icons/house.svg"),
	&"plaza": preload("res://assets/ui/icons/landmark.svg"),
	&"locate": preload("res://assets/ui/icons/locate-fixed.svg"),
}

static var _theme: Theme


static func icon(id: StringName) -> Texture2D:
	return ICONS.get(id, ICONS[&"unlock"])


## Pixel-art 9-slice. Margins are given in 1x pixels; content_pad in screen px.
static func frame(file: String, l: int, t: int, r: int, b: int, pad := Vector4(-1, -1, -1, -1), tile := false) -> StyleBoxTexture:
	var sb := StyleBoxTexture.new()
	sb.texture = load(FRAMES + file + ".png")
	sb.texture_margin_left = l * FRAME_SCALE
	sb.texture_margin_top = t * FRAME_SCALE
	sb.texture_margin_right = r * FRAME_SCALE
	sb.texture_margin_bottom = b * FRAME_SCALE
	if tile:
		sb.axis_stretch_vertical = StyleBoxTexture.AXIS_STRETCH_MODE_TILE
		sb.axis_stretch_horizontal = StyleBoxTexture.AXIS_STRETCH_MODE_TILE
	if pad.x >= 0:
		sb.content_margin_left = pad.x
		sb.content_margin_top = pad.y
		sb.content_margin_right = pad.z
		sb.content_margin_bottom = pad.w
	return sb


static func textbox_style() -> StyleBoxTexture:
	return frame("textbox", 15, 6, 15, 6, Vector4(15 * 3 + GAP_L, GAP_XL, 15 * 3 + GAP_L, GAP_L), true)


static func dark_style(pad := GAP_L) -> StyleBoxTexture:
	return frame("frame_dark", 8, 8, 8, 8, Vector4(pad, pad, pad, pad), true)


static func plaque_style() -> StyleBoxTexture:
	return frame("plaque", 5, 5, 5, 5, Vector4(GAP_M, GAP_S, GAP_M, GAP_S))


static func nameplate_style() -> StyleBoxTexture:
	return frame("nameplate", 4, 4, 4, 4, Vector4(GAP_L, GAP_XS, GAP_L, GAP_S))


static func keycap_style() -> StyleBoxTexture:
	return frame("keycap", 4, 4, 4, 5, Vector4(GAP_S + 2, 0, GAP_S + 2, GAP_XS))


## The shared Theme: fonts, buttons as notched banners, labels, bars.
static func get_theme() -> Theme:
	if _theme:
		return _theme
	var t := Theme.new()
	t.default_font = FONT_BODY
	t.default_font_size = SIZE_BODY

	t.set_color("font_color", "Label", CREAM_TEXT)

	var pad := Vector4(9 * 3, GAP_S + 2, 9 * 3, GAP_S + 2)
	t.set_stylebox("normal", "Button", frame("banner", 6, 4, 6, 4, pad))
	t.set_stylebox("hover", "Button", frame("banner_hover", 6, 4, 6, 4, pad))
	t.set_stylebox("pressed", "Button", frame("banner_pressed", 6, 4, 6, 4, pad))
	t.set_stylebox("focus", "Button", frame("banner_hover", 6, 4, 6, 4, pad))
	t.set_stylebox("disabled", "Button", frame("banner_disabled", 6, 4, 6, 4, pad))
	t.set_font("font", "Button", FONT_BODY)
	t.set_font_size("font_size", "Button", SIZE_BODY - 2)
	for state in ["font_color", "font_hover_color", "font_pressed_color", "font_focus_color", "font_hover_pressed_color"]:
		t.set_color(state, "Button", INK)
	t.set_color("font_disabled_color", "Button", Color(INK, 0.6))

	t.set_stylebox("background", "ProgressBar", frame("bar_bg", 2, 2, 2, 2))
	t.set_stylebox("fill", "ProgressBar", frame("bar_fill", 2, 2, 2, 2))
	t.set_stylebox("panel", "PanelContainer", dark_style())
	_theme = t
	return t


static func label(text: String, size := SIZE_BODY, color := CREAM_TEXT, font: Font = null) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	if font:
		l.add_theme_font_override("font", font)
	return l


static func icon_rect(id: StringName, size: int, color: Color) -> TextureRect:
	var r := TextureRect.new()
	r.texture = icon(id)
	r.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	r.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
	r.custom_minimum_size = Vector2(size, size)
	r.modulate = color
	r.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR
	return r
