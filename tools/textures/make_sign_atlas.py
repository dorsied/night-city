"""Shop sign lettering for the facade kit: one greyscale atlas, white letters
on black, used as a glow mask by assets/shaders/sign_text.gdshader.

    pip install pillow
    python tools/textures/make_sign_atlas.py <font dir>

The font dir holds four free (SIL OFL) Google Fonts files: PlayfairDisplaySC-Bold,
DelaGothicOne-Regular, RussoOne-Regular and Baloo2[wght] (.ttf). They are only
needed to redraw the atlas, not to run the game.

Layout: 2 columns x 16 rows of 512 x 128 px cells; cell k is column k % 2, row
k // 2 from the top. kit.SIGNS lists which cells belong to which district.
"""
import glob, os, sys
from PIL import Image, ImageDraw, ImageFont

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "assets", "textures", "signs", "shop_signs.png")
SETS = [
    ("Playfair", ["CAFÉ LUNA", "APOTHEKE", "BÄCKEREI", "GRAND HOTEL", "UHRMACHER", "ANTIQUES", "OPERA BAR", "BOOKS & CO"]),
    ("Dela", ["ラーメン", "カラオケ", "居酒屋", "コンビニ 24", "喫茶 月", "本屋", "ゲーム", "薬局"]),
    ("Dela", ["火鍋", "茶館", "中藥房", "麵館", "東方夜市", "金龍酒家", "餃子", "雜貨店"]),
    ("Baloo", ["paws & co", "fluff café", "bubble tea", "soft club", "night vet", "tail studio", "cookie lab", "laundry"]),
]
W, H = 512, 128

def main(font_dir):
    img = Image.new("L", (W * 2, H * 16), 0); d = ImageDraw.Draw(img); k = 0
    for font, names in SETS:
        path = glob.glob(os.path.join(font_dir, font + "*"))[0]
        for text in names:
            size = 100
            while True:
                f = ImageFont.truetype(path, size); x0, y0, x1, y1 = d.textbbox((0, 0), text, font=f)
                if x1 - x0 <= W - 36 and y1 - y0 <= H - 34: break
                size -= 2
            cx, cy = (k % 2) * W + W / 2, (k // 2) * H + H / 2
            d.text((cx - (x0 + x1) / 2, cy - (y0 + y1) / 2), text, font=f, fill=255); k += 1
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    img.save(OUT, optimize=True)

if __name__ == "__main__":
    main(sys.argv[1])
