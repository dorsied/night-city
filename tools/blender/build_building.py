import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, numpy as np
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont
from common import *

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models")
SRC = os.path.join(OUT, "source")

reset()
R = np.random.default_rng(11)
FONT = os.environ.get("SIGN_FONT", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if os.name != "nt" else "C:/Windows/Fonts/arialbd.ttf")

def grime(arr, amount=30, streaks=True):
    h, w = arr.shape[:2]
    n = (R.random((h, w)) - 0.5) * amount
    if streaks:
        cols = R.random(w) < 0.25
        drip = np.zeros((h, w)); drip[:, cols] = np.linspace(-amount * 0.8, 0, h)[:, None] * R.random(cols.sum())
        n += drip
    return np.clip(arr + n[..., None], 0, 255).astype(np.uint8)

def solid(w, h, c):
    a = np.zeros((h, w, 3), float); a[:] = c; return a

# --- textures (PS1 scale: 32-64 px) ---------------------------------------
wall_c = mix(PAL["lav"], PAL["deep"], 0.55)
t = solid(64, 64, wall_c)
t[::16, :] -= 18; t[:, ::32] -= 18            # panel seams (2 m tile = 4 panels)
T_wall = to_image("tx_wall", grime(t, 34))

gt = solid(32, 32, mix(PAL["deep"], (20, 15, 30), 0.3))
gt[::4, :] += 22; gt[:, ::4] += 22            # small ceramic tiles
T_ground = to_image("tx_tiles", grime(gt, 20, False))

trim = solid(16, 16, mix(PAL["lav"], (90, 90, 95), 0.5))
T_trim = to_image("tx_trim", grime(trim, 26, False))

roof = solid(32, 32, (38, 34, 44)); T_roof = to_image("tx_roof", grime(roof, 22, False))

met = solid(16, 16, (58, 54, 70)); met[::4] += 12
T_metal = to_image("tx_metal", grime(met, 18, False))

ac = solid(32, 32, (150, 148, 160)); ac[4:28:3, 4:28] -= 60; ac[:2] -= 30; ac[-2:] -= 30
T_ac = to_image("tx_ac", grime(ac, 25, False))

sh = solid(32, 32, (96, 92, 110)); sh[::3] -= 30
T_shutter = to_image("tx_shutter", grime(sh, 30))

def window_tex(name, glass, lit):
    a = solid(32, 32, glass)
    if lit:  # curtains / silhouettes
        a[4:28, 2:9] = mix(glass, (30, 20, 40), 0.5)
        a[18:28, 18:26] = mix(glass, (20, 10, 30), 0.65)
        a += (R.random((32, 32)) * 30)[..., None]
    a[:, 15:17] = (25, 20, 35); a[13:15, :] = (25, 20, 35)       # mullions
    a[:1] = a[-1:] = a[:, :1] = a[:, -1:] = (25, 20, 35)
    return to_image(name, np.clip(a, 0, 255).astype(np.uint8))
T_win_dark = window_tex("tx_win_dark", (24, 22, 40), False)
T_win_pink = window_tex("tx_win_pink", mix(PAL["pink"], (255, 210, 170), 0.25), True)
T_win_mint = window_tex("tx_win_mint", PAL["mint"], True)
T_win_lav = window_tex("tx_win_lav", PAL["lav"], True)

# Shop window: glowing interior with arcade cabinet silhouettes
s = solid(96, 32, mix(PAL["mint"], (255, 255, 255), 0.1))
for i in range(6):
    x = 6 + i * 15
    s[10:32, x:x + 9] = PAL["deep"]; s[12:18, x + 1:x + 8] = PAL["pink"]
s[:, ::32] = (25, 20, 35); s[:2] = (25, 20, 35)
T_shop = to_image("tx_shopwindow", grime(s, 20, False))

aw = solid(32, 16, PAL["pink"]); aw[:, ::8] = (240, 230, 240); aw[:, 1::8] = (240, 230, 240)
T_awning = to_image("tx_awning", grime(aw, 18, False))

def text_tex(name, text, w, h, fg, bg, vertical=False, size=14):
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im)
    f = ImageFont.truetype(FONT, size)
    if vertical:
        y = 3
        for ch in text:
            bb = d.textbbox((0, 0), ch, font=f); d.text(((w - (bb[2] - bb[0])) // 2 - bb[0], y), ch, font=f, fill=fg); y += size + 2
    else:
        bb = d.textbbox((0, 0), text, font=f)
        d.text(((w - (bb[2] - bb[0])) // 2 - bb[0], (h - (bb[3] - bb[1])) // 2 - bb[1]), text, font=f, fill=fg)
    d.rectangle([0, 0, w - 1, h - 1], outline=fg)
    return to_image(name, np.array(im))
T_sign = text_tex("tx_sign_arcade", "ARCADE", 128, 32, PAL["pink"], (30, 18, 40), size=22)
T_blade = text_tex("tx_sign_karaoke", "KARAOKE", 24, 160, PAL["mint"], (30, 18, 40), vertical=True, size=16)
T_door = to_image("tx_door", grime(np.dstack([solid(16, 32, (40, 34, 52))[..., i] for i in range(3)]), 20, False))
poster = Image.new("RGB", (32, 48), PAL["lav"]); pd = ImageDraw.Draw(poster)
pd.ellipse([6, 6, 26, 26], fill=PAL["pink"]); pd.rectangle([4, 32, 28, 36], fill=PAL["deep"]); pd.rectangle([4, 40, 20, 43], fill=PAL["deep"])
T_poster = to_image("tx_poster", grime(np.array(poster).astype(float), 25, False))

M = dict(
    wall=make_mat("Wall", T_wall), tiles=make_mat("GroundTiles", T_ground), trim=make_mat("Trim", T_trim),
    roof=make_mat("Roof", T_roof), metal=make_mat("Metal", T_metal, rough=0.6, metal=0.3), ac=make_mat("ACUnit", T_ac),
    shutter=make_mat("Shutter", T_shutter, rough=0.5, metal=0.4),
    win_dark=make_mat("WindowDark", T_win_dark, rough=0.2),
    win_pink=make_mat("WindowLitPink", T_win_pink, emit=1.2, emit_img=True),
    win_mint=make_mat("WindowLitMint", T_win_mint, emit=1.0, emit_img=True),
    win_lav=make_mat("WindowLitLavender", T_win_lav, emit=0.8, emit_img=True),
    shop=make_mat("ShopWindow", T_shop, emit=0.6, emit_img=True),
    awning=make_mat("Awning", T_awning), door=make_mat("Door", T_door), poster=make_mat("Poster", T_poster),
    sign=make_mat("SignArcade", T_sign, emit=3.0, emit_img=True),
    blade=make_mat("SignKaraoke", T_blade, emit=2.5, emit_img=True),
    neon_pink=make_mat("NeonPink", None, PAL["pink"], emit=4.0), neon_mint=make_mat("NeonMint", None, PAL["mint"], emit=4.0),
)

# --- geometry -----------------------------------------------------------------
W, D = 12.0, 14.0           # footprint x, y ; front faces -Y
G = 4.0                     # ground floor height
FL = 3.2                    # upper floor height
NF = 3
TOP = G + NF * FL           # 13.6
b = Builder("ArcadeBuilding")
hw, hd = W / 2, D / 2

# main mass: ground floor (tiles) + upper floors (panels)
b.box((0, 0, G / 2), (W, D, G), M["tiles"], tile=1.0)
b.box((0, 0, G + NF * FL / 2), (W, D, NF * FL), M["wall"], tile=2.0)
# parapet + roof slab
b.box((0, 0, TOP + 0.05), (W - 0.6, D - 0.6, 0.1), M["roof"], tile=2.0)
for (cx, cy, sx, sy) in [(0, -hd + 0.15, W, 0.3), (0, hd - 0.15, W, 0.3), (-hw + 0.15, 0, 0.3, D), (hw - 0.15, 0, 0.3, D)]:
    b.box((cx, cy, TOP + 0.45), (sx, sy, 0.9), M["trim"], tile=1.0)
b.box((0, 0, TOP + 0.92), (W + 0.1, D + 0.1, 0.06), M["trim"], tile=1.0)   # cap is hidden inside; reads as rim
# floor bands / cornices
for k in range(NF + 1):
    z = G + k * FL
    b.box((0, 0, z), (W + 0.24, D + 0.24, 0.22 if k else 0.4), M["trim"], tile=1.0)

def window(cx, cy, z, face, w=1.3, h=1.5, mat=None, sill=True, ac_unit=False):
    """Recessed window on face '-y','+y','-x','+x' with frame and sill."""
    mat = mat or R.choice([M["win_dark"], M["win_dark"], M["win_pink"], M["win_mint"], M["win_lav"]])
    nx, ny = {"-y": (0, -1), "+y": (0, 1), "-x": (-1, 0), "+x": (1, 0)}[face]
    along_x = ny != 0
    depth = 0.04
    # glass sits just outside the wall (the 'recess' is faked by a frame that sticks out)
    gx, gy = cx + nx * depth, cy + ny * depth
    size = (w, 0.02, h) if along_x else (0.02, w, h)
    b.box((gx, gy, z), size, mat, uvmode="fit")
    fr = 0.12
    for s in (-1, 1):   # side frames
        off = s * (w / 2 + fr / 2)
        p = (gx + (off if along_x else 0) + nx * 0.06, gy + (0 if along_x else off) + ny * 0.06, z)
        b.box(p, (fr, 0.16, h + 2 * fr) if along_x else (0.16, fr, h + 2 * fr), M["trim"], tile=1.0)
    p = (gx + nx * 0.06, gy + ny * 0.06, z + h / 2 + fr / 2)
    b.box(p, (w, 0.16, fr) if along_x else (0.16, w, fr), M["trim"], tile=1.0)
    if sill:
        p = (gx + nx * 0.12, gy + ny * 0.12, z - h / 2 - 0.06)
        b.box(p, (w + 0.35, 0.3, 0.1) if along_x else (0.3, w + 0.35, 0.1), M["trim"], tile=1.0)
    if ac_unit:
        p = (gx + nx * 0.3, gy + ny * 0.3, z - h / 2 - 0.55)
        b.box(p, (0.9, 0.5, 0.6) if along_x else (0.5, 0.9, 0.6), M["ac"], uvmode="fit")
        # drip pipe
        b.box((p[0] + (0.35 if along_x else 0), p[1] + (0 if along_x else 0.35), p[2] - 0.8), (0.05, 0.05, 1.0), M["metal"])

# upper floor windows
for k in range(NF):
    z = G + k * FL + FL * 0.52
    for i, x in enumerate([-4.2, -1.4, 1.4, 4.2]):
        window(x, -hd, z, "-y", ac_unit=(k + i) % 3 == 0)
        window(x, hd, z, "+y", mat=M["win_dark"] if R.random() < 0.6 else None)
    for i, y in enumerate([-4.8, -1.6, 1.6, 4.8]):
        window(-hw, y, z, "-x", ac_unit=(k * 2 + i) % 4 == 1)
        if not (k < NF and abs(y - 1.6) < 0.1):   # leave room for the fire escape door column
            window(hw, y, z, "+x")

# balconies on the front, floors 2 and 3
for k in (1, 2):
    z = G + k * FL
    for x in (-2.8, 2.8):
        b.box((x, -hd - 0.6, z + 0.08), (2.6, 1.2, 0.16), M["trim"], tile=1.0)
        b.box((x, -hd - 1.18, z + 0.6), (2.6, 0.04, 0.06), M["metal"])          # top rail
        b.box((x - 1.28, -hd - 0.6, z + 0.6), (0.04, 1.2, 0.06), M["metal"])
        b.box((x + 1.28, -hd - 0.6, z + 0.6), (0.04, 1.2, 0.06), M["metal"])
        for j in range(9):
            b.box((x - 1.2 + j * 0.3, -hd - 1.18, z + 0.36), (0.03, 0.03, 0.5), M["metal"])
        # potted plant / laundry line
        if (k + int(x > 0)) % 2:
            b.cyl((x - 0.9, -hd - 0.5, z + 0.16), 0.18, 0.35, M["trim"], segs=6)
            b.sphere((x - 0.9, -hd - 0.5, z + 0.75), 0.3, make_mat("Plant", None, mix(PAL["mint"], (20, 60, 40), 0.6)), segs=6, rings=4)
        else:
            b.box((x, -hd - 0.95, z + 1.9), (2.4, 0.02, 0.02), M["metal"])
            for j, c in enumerate(["pink", "lav", "mint"]):
                b.box((x - 0.8 + j * 0.7, -hd - 0.95, z + 1.6), (0.45, 0.03, 0.55), make_mat(f"Cloth_{c}", None, PAL[c]))

# --- ground floor storefront (front -Y) -----------------------------------------
b.box((-1.2, -hd - 0.03, 1.55), (6.0, 0.06, 2.3), M["shop"], uvmode="fit")         # glowing shop window
b.box((-1.2, -hd - 0.08, 0.2), (6.2, 0.16, 0.4), M["trim"], tile=1.0)              # plinth
b.box((3.2, -hd - 0.03, 1.25), (1.4, 0.06, 2.5), M["door"], uvmode="fit")          # entrance
b.box((3.2, -hd - 0.1, 2.6), (1.7, 0.2, 0.15), M["trim"], tile=1.0)
b.box((5.1, -hd - 0.05, 1.6), (1.4, 0.1, 3.2), M["shutter"], uvmode="fit")         # half-down shutter (side unit)
b.box((5.1, -hd - 0.12, 3.35), (1.6, 0.24, 0.3), M["metal"])
b.box((-5.2, -hd - 0.02, 1.5), (0.9, 0.04, 1.35), M["poster"], uvmode="fit")       # poster on pier
# slanted awning
import bmesh as _bm
from mathutils import Matrix as _M
faces = b.box((0.2, -hd - 0.8, 3.1), (9.0, 1.6, 0.08), M["awning"], uvmode="fit")
verts = {v for f in faces for v in f.verts}
for v in verts:   # tilt: outer edge lower
    v.co.z -= (-(v.co.y + hd)) * 0.25
# neon sign above awning
b.box((-1.2, -hd - 0.12, 3.7), (4.8, 0.12, 1.1), M["sign"], uvmode="fit",
      faces_mat=None)
b.box((-1.2, -hd - 0.2, 3.13), (5.0, 0.05, 0.05), M["neon_pink"])
b.box((-1.2, -hd - 0.2, 4.27), (5.0, 0.05, 0.05), M["neon_pink"])
# vertical karaoke blade sign on the corner
b.box((-hw + 0.5, -hd - 0.6, 7.4), (0.2, 1.0, 6.0), M["blade"], uvmode="fit")
b.box((-hw + 0.5, -hd - 0.2, 7.4), (0.1, 0.25, 0.1), M["metal"])
b.box((-hw + 0.5, -hd - 1.12, 7.4), (0.06, 0.04, 6.0), M["neon_mint"])
# side neon strip along the ground floor
b.box((-hw - 0.05, 0, 3.6), (0.05, D - 1, 0.05), M["neon_mint"])

# drain pipe on the front-right corner
b.cyl((hw - 0.2, -hd - 0.2, 0), 0.07, TOP + 0.8, M["metal"], segs=6)
for k in range(NF + 1):
    b.box((hw - 0.2, -hd - 0.12, G + k * FL - 0.5), (0.12, 0.16, 0.06), M["metal"])

# --- fire escape on +X ---------------------------------------------------------
fx = hw + 0.75
for k in range(NF):
    z = G + k * FL
    b.box((fx, 1.6, z), (1.5, 3.6, 0.08), M["metal"])                                # platform
    b.box((fx + 0.72, 1.6, z + 0.95), (0.05, 3.6, 0.05), M["metal"])                 # rail
    b.box((fx, 1.6 - 1.78, z + 0.95), (1.5, 0.05, 0.05), M["metal"])
    b.box((fx, 1.6 + 1.78, z + 0.95), (1.5, 0.05, 0.05), M["metal"])
    for j in range(7):
        b.box((fx + 0.72, 0.1 + j * 0.5, z + 0.5), (0.03, 0.03, 0.9), M["metal"])
    b.box((hw + 0.01, 1.6, z + 1.05), (0.04, 0.95, 2.0), M["door"], uvmode="fit")   # exit door
    # stair to the next platform down (stringers + treads)
    if k > 0:
        z0, z1 = z - FL, z
        for s in range(10):
            t_ = s / 9
            b.box((fx - 0.3, 3.0 - t_ * 2.6, z0 + 0.1 + t_ * (z1 - z0 - 0.1)), (0.7, 0.28, 0.04), M["metal"])
        L = math.hypot(2.6, FL)
        ang = math.atan2(FL, 2.6)
        for sx in (-0.65, 0.05):
            f2 = b.box((fx + sx, 1.7, (z0 + z1) / 2), (0.05, L, 0.08), M["metal"])
            vs = {v for f in f2 for v in f.verts}
            c = Vector((fx + sx, 1.7, (z0 + z1) / 2))
            bmesh_rot = _M.Rotation(-ang, 3, 'X')
            for v in vs:
                v.co = c + bmesh_rot @ (v.co - c)
# drop ladder to the street
for sx in (-0.2, 0.2):
    b.box((fx + sx, 0.2, G / 2 + 0.6), (0.04, 0.04, G - 1.2), M["metal"])
for j in range(8):
    b.box((fx, 0.2, 1.2 + j * 0.35), (0.42, 0.03, 0.03), M["metal"])

# --- roof clutter ------------------------------------------------------------------
# water tank on legs
for (lx, ly) in [(-3.6, 3.4), (-2.0, 3.4), (-3.6, 5.0), (-2.0, 5.0)]:
    b.box((lx, ly, TOP + 0.7), (0.1, 0.1, 1.4), M["metal"])
b.cyl((-2.8, 4.2, TOP + 1.4), 1.0, 1.8, M["metal"], segs=8)
b.cyl((-2.8, 4.2, TOP + 3.2), 1.05, 0.5, M["roof"], segs=8, r_top=0.1)
# stair housing + door
b.box((3.0, 3.8, TOP + 1.2), (3.0, 3.0, 2.4), M["wall"], tile=2.0)
b.box((3.0, 2.28, TOP + 1.05), (0.9, 0.04, 2.0), M["door"], uvmode="fit")
b.box((3.0, 3.8, TOP + 2.45), (3.2, 3.2, 0.1), M["trim"], tile=1.0)
# AC condensers + vents
for i, (x, y) in enumerate([(-3.5, -3.5), (-1.8, -3.5), (1.0, -4.5)]):
    b.box((x, y, TOP + 0.45), (1.2, 0.8, 0.8), M["ac"], uvmode="fit")
for (x, y) in [(4.2, -1.0), (0.5, 1.0), (-4.5, 0.5)]:
    b.cyl((x, y, TOP), 0.15, 1.0, M["metal"], segs=6)
    b.cyl((x, y, TOP + 1.0), 0.25, 0.15, M["metal"], segs=6, r_top=0.05)
# antenna + satellite dish
b.box((4.6, 5.6, TOP + 2.5), (0.06, 0.06, 5.0), M["metal"])
for j in range(3):
    b.box((4.6, 5.6, TOP + 3.2 + j * 0.6), (1.2 - j * 0.3, 0.04, 0.04), M["metal"])
b.box((4.6, 5.6, TOP + 5.05), (0.12, 0.12, 0.12), M["neon_pink"])                  # aviation light
dish = b.cyl((1.0, 5.2, TOP + 1.2), 0.05, 0.6, M["ac"], segs=8, r_top=0.6, cap=True,
             rot=_M.Rotation(math.radians(-55), 4, 'X'))
b.box((1.0, 5.4, TOP + 0.6), (0.08, 0.08, 1.2), M["metal"])
# hanging cable from roof to blade sign
b.box((-hw + 0.5, -hd - 0.3, TOP + 0.1), (0.03, 0.6, 0.03), M["metal"])

ob = b.finish()
# flat-shaded, PS1 style; origin at the ground, centered on the footprint
ob.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "arcade_building.blend"))
export_glb(os.path.join(OUT, "buildings", "arcade_building.glb"))
print("tris:", sum(len(p.vertices) - 2 for p in ob.data.polygons), "mats:", len(ob.data.materials))
