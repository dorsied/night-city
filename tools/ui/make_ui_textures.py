"""Generates the pixel-art UI frames in assets/ui/frames/.

Run:  python3 tools/ui/make_ui_textures.py
Every texture is drawn at 1x pixel size and saved upscaled by SCALE with
nearest-neighbour, so 9-slice margins in game_theme.gd are (1x margin * SCALE).
Palette = the game's night palette (pear's colour PDF) plus warm neutrals.
"""
from pathlib import Path
from PIL import Image, ImageDraw

SCALE = 3
OUT = Path(__file__).resolve().parents[2] / "assets" / "ui" / "frames"

INK = (28, 19, 40, 255)
PLUM_D = (45, 31, 70, 255)
PLUM = (59, 39, 98, 255)       # #3B2762
PLUM_L = (88, 64, 132, 255)
LAV = (172, 154, 204, 255)     # #AC9ACC
PINK = (226, 88, 183, 255)     # #E258B7
PINK_D = (158, 62, 132, 255)
MINT = (143, 235, 220, 255)    # #8FEBDC
CREAM = (243, 231, 216, 255)
CREAM_D = (226, 209, 192, 255)
ROSE = (204, 168, 178, 255)
ROSE_D = (170, 132, 146, 255)
SAGE = (164, 214, 190, 255)
SAGE_D = (118, 176, 152, 255)
CLEAR = (0, 0, 0, 0)


def save(img: Image.Image, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    img.resize((img.width * SCALE, img.height * SCALE), Image.NEAREST).save(OUT / f"{name}.png")


def px(d, x, y, c):
    d.point((x, y), fill=c)


def pattern_tile(d, ox, oy, w=10, h=12):
    """Diamond lattice like the side strips of the reference text box."""
    d.rectangle((ox, oy, ox + w - 1, oy + h - 1), fill=PLUM)
    cx, cy = ox + w // 2, oy + h // 2
    for r, c in ((4, PINK_D), (3, PINK), (1, CREAM)):
        for y in range(-r, r + 1):
            span = r - abs(y)
            d.line((cx - span - 1, cy + y, cx + span - 1 + 1 - 1, cy + y), fill=c)
    for x, y in ((ox, oy), (ox + w - 1, oy), (ox, oy + h - 1), (ox + w - 1, oy + h - 1)):
        px(d, x, y, MINT)
    px(d, ox + w // 2 - 1, oy, LAV)
    px(d, ox + w // 2 - 1, oy + h - 1, LAV)


def textbox():
    """Cream text panel with patterned side strips. 9-slice: L/R 14, T/B 6."""
    W, H = 60, 6 + 24 + 6
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W - 1, H - 1), fill=INK)
    d.rectangle((1, 1, W - 2, H - 2), fill=PLUM_D)
    d.rectangle((2, 2, W - 3, H - 3), fill=LAV)
    d.rectangle((3, 3, W - 4, H - 4), fill=INK)
    # side strips: pattern tiles, two per 24px of middle height
    for side_x in (4, W - 14):
        for ty in range(0, H, 12):
            pattern_tile(d, side_x, ty, 10, 12)
        d.line((side_x - 1, 0, side_x - 1, H), fill=INK)
        d.line((side_x + 10, 0, side_x + 10, H), fill=INK)
    # redraw top/bottom frame over strips
    for y0 in (0, H - 4):
        d.rectangle((0, y0, W - 1, y0 + 3), fill=INK)
        d.line((1, y0 + 1, W - 2, y0 + 1), fill=PLUM_D)
        d.line((1, y0 + 2, W - 2, y0 + 2), fill=LAV if y0 == 0 else PLUM_L)
    d.rectangle((15, 4, W - 16, H - 5), fill=CREAM)
    d.line((15, 4, W - 16, 4), fill=CREAM_D)
    # rivets
    for x in (4, 9, W - 10, W - 5):
        for y in (1, H - 3):
            px(d, x, y, PINK)
    save(img, "textbox")


def frame_dark():
    """Carved dark frame for choices / journal. 9-slice: 8 on every side."""
    S = 8
    W = H = S * 2 + 12
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=3, fill=INK)
    d.rounded_rectangle((1, 1, W - 2, H - 2), radius=2, fill=PLUM)
    d.rectangle((3, 3, W - 4, H - 4), fill=PLUM_L)
    d.rectangle((4, 4, W - 5, H - 5), fill=PLUM_D)
    d.rectangle((6, 6, W - 7, H - 7), fill=INK)
    d.rectangle((7, 7, W - 8, H - 8), fill=(36, 25, 56, 240))
    # dotted inlay along the edges (period 4 so tiling stays seamless)
    for i in range(8, W - 8, 4):
        for x, y in ((i, 2), (i, H - 3), (2, i), (W - 3, i)):
            px(d, x, y, PINK_D)
    # corner rosettes
    for cx, cy in ((3, 3), (W - 4, 3), (3, H - 4), (W - 4, H - 4)):
        d.rectangle((cx - 1, cy - 1, cx + 1, cy + 1), fill=PINK)
        px(d, cx, cy, CREAM)
    save(img, "frame_dark")


def plaque():
    """Small dark plaque (clock, location, badges row). 9-slice: 5."""
    W, H = 20, 16
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=3, fill=INK)
    d.rounded_rectangle((1, 1, W - 2, H - 2), radius=2, fill=PLUM)
    d.line((3, 2, W - 4, 2), fill=LAV)
    d.rectangle((3, 3, W - 4, H - 4), fill=(40, 28, 62, 235))
    d.line((3, H - 3, W - 4, H - 3), fill=PINK_D)
    save(img, "plaque")


def nameplate():
    """Speaker name tab. 9-slice: 4."""
    W, H = 16, 12
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W - 1, H - 1), fill=INK)
    d.rectangle((1, 1, W - 2, H - 1), fill=CREAM)
    d.line((1, 1, W - 2, 1), fill=(255, 248, 238, 255))
    d.line((2, H - 2, W - 3, H - 2), fill=PINK)
    save(img, "nameplate")


def banner(name, fill, shade, outline, accent):
    """Choice banner with notched ends. 9-slice: L/R 6, T/B 4."""
    W, H = 24, 14
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    pts = [(0, 0), (W - 1, 0), (W - 5, H // 2 - 1), (W - 5, H // 2), (W - 1, H - 1), (0, H - 1), (4, H // 2), (4, H // 2 - 1)]
    d.polygon(pts, fill=outline)
    inner = [(2, 1), (W - 3, 1), (W - 6, H // 2 - 1), (W - 6, H // 2), (W - 3, H - 2), (2, H - 2), (5, H // 2), (5, H // 2 - 1)]
    d.polygon(inner, fill=fill)
    d.line((3, 2, W - 4, 2), fill=tuple(min(255, c + 22) for c in fill[:3]) + (255,))
    d.line((3, H - 3, W - 4, H - 3), fill=shade)
    if accent:
        for x in (1, W - 2):
            px(d, x, 0, accent)
            px(d, x, H - 1, accent)
    save(img, name)


def keycap():
    """Key hint cap ("E"). 9-slice: 4 sides, 5 bottom."""
    W, H = 14, 15
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((0, 0, W - 1, H - 1), radius=3, fill=INK)
    d.rounded_rectangle((1, 1, W - 2, H - 2), radius=2, fill=CREAM_D)
    d.rounded_rectangle((1, 1, W - 2, H - 4), radius=2, fill=CREAM)
    save(img, "keycap")


def bar(name, fill):
    W, H = 8, 6
    img = Image.new("RGBA", (W, H), CLEAR)
    d = ImageDraw.Draw(img)
    d.rectangle((0, 0, W - 1, H - 1), fill=INK)
    d.rectangle((1, 1, W - 2, H - 2), fill=fill)
    d.line((1, 1, W - 2, 1), fill=tuple(min(255, c + 40) for c in fill[:3]) + (255,))
    save(img, name)


if __name__ == "__main__":
    textbox()
    frame_dark()
    plaque()
    nameplate()
    banner("banner", ROSE, ROSE_D, INK, None)
    banner("banner_hover", SAGE, SAGE_D, INK, PINK)
    banner("banner_pressed", SAGE_D, SAGE_D, INK, PINK)
    banner("banner_disabled", (120, 104, 120, 255), (100, 86, 100, 255), INK, None)
    keycap()
    bar("bar_bg", PLUM_D)
    bar("bar_fill", (255, 255, 255, 255))
    print("wrote", sorted(p.name for p in OUT.glob("*.png")))
