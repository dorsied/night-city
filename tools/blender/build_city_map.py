"""Whole-city map for Chiro Moon, built from references/city/.

Layout follows references/city/map-export.png (10 districts, the river with
its 5 bridges and the landmark square in the trade center). Each district's
look follows its reference photo and references/city/City description.txt.

Output: assets/models/city/city_map.glb + assets/models/source/city_map.blend
Run:    blender --background --python tools/blender/build_city_map.py

Everything is low-poly with tiny nearest-filtered textures. Buildings use
calm, realistic colours with plain facades (no per-window detail); the light
and colour come from Shibuya-style billboards, screens, blade signs and
ad-holograms. pear's palette (#E258B7 #8FEBDC #AC9ACC #3B2762) is kept only as
accents (pear 2026-12-19: the strict palette was too harsh on the eyes).
Per district there is one Ground_*, one Buildings_* and one Props_* mesh plus a
Zone_* empty at its centre (custom property "zone") for gameplay hooks.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
import numpy as np
from common import mix, to_image, srgb_to_lin, reset

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "city")
SRC = os.path.join(ROOT, "assets", "models", "source")

reset()
R = np.random.default_rng(23)

# ---------------------------------------------------------------------------
# Map space. Coordinates below are pixels of map-export.png shown 2000 px wide
# (x right, y down). K metres per pixel -> the city is about 870 x 570 m.
K = 0.45
def W(x, y):
    return ((x - 1000.0) * K, (662.0 - y) * K)

def Wpoly(pts):
    return [W(*p) for p in pts]

ZONES = {  # name: (display polygon, grid angle in degrees)
    "strange": ([(35, 28), (730, 28), (730, 112), (545, 252), (380, 172), (220, 108), (35, 68)], 0),
    "bullshit": ([(35, 68), (220, 108), (380, 172), (545, 252), (362, 436), (157, 624), (35, 519)], -36.6),
    "trade_center": ([(730, 112), (1507, 680), (1148, 1020), (362, 436), (545, 252)], -36.6),
    "lil_sapporo": ([(362, 436), (1148, 1020), (882, 1268), (157, 624)], -36.6),
    "nature": ([(35, 519), (157, 624), (882, 1268), (48, 1268)], -36.6),
    "new_otso": ([(730, 28), (1507, 28), (1507, 680), (730, 112)], 0),
    "what_in_the_hell_is_this": ([(1507, 28), (1970, 28), (1970, 462), (1507, 275)], 0),
    "kitaygorod": ([(1507, 275), (1970, 462), (1970, 575), (1605, 575), (1507, 680)], 0),
    "furry_type_shi": ([(1605, 575), (1970, 575), (1970, 1295), (1330, 848), (1507, 680)], -34.9),
    "rabotyagi": ([(1148, 1020), (1330, 848), (1970, 1295), (882, 1268)], -34.9),
}
RIVER_PTS = [(35, 68), (130, 88), (220, 108), (380, 172), (545, 252), (640, 318), (715, 375),
             (800, 440), (895, 518), (970, 598), (1043, 688), (1090, 770), (1120, 860),
             (1150, 960), (1180, 1043), (1230, 1105), (1300, 1165), (1400, 1212),
             (1550, 1248), (1700, 1267), (1935, 1283)]
BRIDGES = [(545, 252), (715, 375), (895, 518), (1043, 688), (1180, 1043)]
RIVER_W = 12.0
LANDMARK = (635, 370)   # dark square on the map, in the trade center
TC_SQUARE = (1220, 720)  # main square, east of the river

# --- 2D helpers ---------------------------------------------------------------
def pip(p, poly):
    x, y = p; inside = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
    return inside

def dseg(p, a, b):
    ax, ay = a; bx, by = b; px, py = p
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / max(dx * dx + dy * dy, 1e-9)))
    return math.hypot(px - ax - t * dx, py - ay - t * dy)

def dedge(p, poly):
    return min(dseg(p, poly[i], poly[(i + 1) % len(poly)]) for i in range(len(poly)))

def centroid(poly):
    a = cx = cy = 0.0
    for i in range(len(poly)):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % len(poly)]
        c = x1 * y2 - x2 * y1; a += c; cx += (x1 + x2) * c; cy += (y1 + y2) * c
    return (cx / (3 * a), cy / (3 * a))

def catmull(pts, n=8):
    out = []
    P = [pts[0]] + pts + [pts[-1]]
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = map(np.array, P[i - 1:i + 3])
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(tuple(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                                    + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3)))
    out.append(tuple(pts[-1]))
    return out

RIVER = catmull(Wpoly(RIVER_PTS), 8)
def river_d(p):
    return min(dseg(p, RIVER[i], RIVER[i + 1]) for i in range(len(RIVER) - 1))

# --- materials & textures ----------------------------------------------------------
def lin(c):
    return (*[float(x) for x in srgb_to_lin(np.array(c, float))], 1.0)

MATS = {}
MAPS = {}   # image name -> (height 0..1, roughness or None), registered by the texture makers

def data_image(name, arr):
    img = to_image(name, arr); img.colorspace_settings.name = 'Non-Color'; return img

def normal_from_height(hgt, strength=3.0):
    """Tangent-space (OpenGL, +Y up) normal map from a height field, top row first."""
    dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * strength
    dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * strength
    n = np.dstack([-dx, dy, np.ones_like(hgt)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    return u8((n * 0.5 + 0.5) * 255)

def puddles(h, w, amount):
    """Soft blobs of standing water (0 = dry, 1 = puddle)."""
    yy, xx = np.mgrid[0:h, 0:w]; m = np.zeros((h, w))
    for _ in range(int(amount)):
        cx, cy, r = R.uniform(0, w), R.uniform(0, h), R.uniform(w * 0.06, w * 0.2)
        dx_ = np.minimum(abs(xx - cx), w - abs(xx - cx)); dy_ = np.minimum(abs(yy - cy), h - abs(yy - cy))
        m = np.maximum(m, np.clip(1.4 - np.hypot(dx_, dy_ * 1.6) / r, 0, 1))
    return m

def mat(name, img=None, color=(200, 200, 200), emit_img=None, emit_color=None, emit=0.0, rough=0.9, metal=0.0,
        wet=0.0, bump=3.0):
    """Principled material. Textures registered in MAPS also get a normal map and a
    roughness/metal (glTF ORM) map; wet > 0 adds glossy puddles that mirror the neon."""
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.interpolation = 'Linear'
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
        if img.name in MAPS:
            hgt, rmap = MAPS[img.name]
            hh, ww = hgt.shape
            if rmap is None:
                rmap = np.clip(rough + (R.random((hh, ww)) - 0.5) * 0.12 + (hgt - 0.5) * 0.15, 0.03, 1)
            if wet:
                pd = puddles(hh, ww, wet); rmap = rmap * (1 - pd) + 0.04 * pd; hgt = hgt * (1 - pd) + 0.3 * pd
            orm = np.dstack([np.ones((hh, ww)), rmap, np.full((hh, ww), metal)]) * 255
            to = nt.nodes.new("ShaderNodeTexImage"); to.image = data_image(name + "_orm", u8(orm))
            sep = nt.nodes.new("ShaderNodeSeparateColor")
            nt.links.new(to.outputs["Color"], sep.inputs["Color"])
            nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
            nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
            tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = data_image(name + "_n", normal_from_height(hgt, bump))
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nt.links.new(tn.outputs["Color"], nm.inputs["Color"]); nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    else:
        bsdf.inputs["Base Color"].default_value = lin(color)
    if emit_img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = emit_img; t.interpolation = 'Linear'
        nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
        bsdf.inputs["Emission Strength"].default_value = emit
    elif emit_color is not None:
        bsdf.inputs["Emission Color"].default_value = lin(emit_color)
        bsdf.inputs["Emission Strength"].default_value = emit
    MATS[name] = m
    return m

def u8(a):
    return np.clip(a, 0, 255).astype(np.uint8)

def facade(name, wall, glass, lits, p_lit=0.35, win=(4, 3, 12, 12), cell=16, bays=4, floors=4,
           band=None, balcony=None, arch=False, noise=16, emit=1.5):
    """bays x floors tile (u spans bays*BAY m, v spans floors*floor height)."""
    h, w = floors * cell, bays * cell
    a = np.zeros((h, w, 3)); a[:] = wall
    a += (R.random((h, w, 1)) - 0.5) * noise
    e = np.zeros((h, w, 3))
    x0w, y0w, x1w, y1w = win
    for f in range(floors):
        for b in range(bays):
            y0, x0 = f * cell, b * cell
            lit = R.random() < p_lit
            c = np.array(lits[R.integers(len(lits))], float) if lit else np.array(glass, float)
            a[y0 + y0w:y0 + y1w, x0 + x0w:x0 + x1w] = c * (0.85 + 0.15 * R.random())
            if lit:
                e[y0 + y0w:y0 + y1w, x0 + x0w:x0 + x1w] = c
                if R.random() < 0.5:  # curtain
                    a[y0 + y0w:y0 + y1w, x0 + x0w:x0 + x0w + 3] *= 0.6
                    e[y0 + y0w:y0 + y1w, x0 + x0w:x0 + x0w + 3] *= 0.4
            if arch:
                for k in range(2):
                    a[y0 + y0w + k, x0 + x0w:x0 + x0w + 2 - k] = wall
                    a[y0 + y0w + k, x0 + x1w - 2 + k:x0 + x1w] = wall
                    e[y0 + y0w + k, x0 + x0w:x0 + x0w + 2 - k] = 0
                    e[y0 + y0w + k, x0 + x1w - 2 + k:x0 + x1w] = 0
        if band is not None:
            a[f * cell + cell - 2:f * cell + cell] = band
        if balcony is not None:
            a[f * cell + cell - 5:f * cell + cell - 1, :] = balcony
            a[f * cell + cell - 5:f * cell + cell - 1, ::cell] = wall
    return to_image(name, u8(a)), to_image(name + "_e", u8(e))

def blur(x, k=2):
    for _ in range(k):
        x = (x + np.roll(x, 1, 0) + np.roll(x, -1, 0) + np.roll(x, 1, 1) + np.roll(x, -1, 1)) / 5
    return x

def plain(name, base, noise=20, lines=None, size=32, step=8, line_c=None, speck=None):
    """Tiling surface at 2x the old resolution: two-scale noise (blotches + grain),
    grooves along the lines that also go into the height map."""
    S = size * 2; st = step * 2
    a = np.zeros((S, S, 3)); a[:] = base
    blot = blur(R.random((S, S)), 6) - 0.5
    grain = R.random((S, S)) - 0.5
    a += (blot * 2.2 * noise + grain * 0.6 * noise)[..., None]
    hgt = 0.6 + blot * 0.8 + grain * 0.15
    if lines:
        lc = line_c if line_c is not None else mix(base, (0, 0, 0), 0.35)
        if "h" in lines: a[::st] = lc; hgt[::st] = 0.0
        if "v" in lines: a[:, ::st] = lc; hgt[:, ::st] = 0.0
    if speck is not None:
        m = R.random((S, S)) < speck[1]; a[m] = speck[0]; hgt[m] += 0.3
    MAPS[name] = (np.clip(blur(hgt, 1), 0, 1), None)
    return to_image(name, u8(a))

def fac_mat(name, wall, glass, lits=None, arch=False, band=None, noise=16, cell=32, bays=4, floors=4, **_):
    """Facade tile (bays x floors): wall with blotchy weathering and rain streaks,
    recessed glossy glass with frames and sills, no lit windows (billboards carry
    the light). Height + roughness go to MAPS for the normal / ORM maps."""
    h, w = floors * cell, bays * cell
    a = np.zeros((h, w, 3)); a[:] = wall
    blot = blur(R.random((h, w)), 6) - 0.5
    a += (blot * 2.5 * noise + (R.random((h, w)) - 0.5) * 0.7 * noise)[..., None]
    streak = blur(np.repeat(R.random((1, w)) ** 3, h, 0) * np.linspace(0.3, 1.0, h)[:, None], 1)
    a *= (1 - 0.25 * streak)[..., None]                              # rain streaks under sills
    hgt = np.full((h, w), 0.8) + blot * 0.2; rough = np.full((h, w), 0.85)
    g = np.array(mix(glass, wall, 0.25), float)
    frame = np.array(mix(wall, (30, 30, 34), 0.55), float)
    q = cell / 16.0
    def window(y0, y1, x0, x1):
        a[y0:y1, x0:x1] = frame; hgt[y0:y1, x0:x1] = 0.45
        a[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = g * (0.8 + 0.4 * R.random())
        a[y0 + 1:y1 - 1, x0 + 1:x1 - 1] += np.linspace(18, -10, y1 - y0 - 2)[:, None, None]   # sky reflection
        hgt[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = 0.2; rough[y0 + 1:y1 - 1, x0 + 1:x1 - 1] = 0.08
        a[y1:y1 + 1, x0 - 1:x1 + 1] = mix(wall, (255, 255, 255), 0.25); hgt[y1:y1 + 1, x0 - 1:x1 + 1] = 1.0   # sill
    for f in range(floors):
        y0 = f * cell
        if arch:
            for b_ in range(bays):
                x0 = b_ * cell; window(y0 + int(3 * q), y0 + int(13 * q), x0 + int(5 * q), x0 + int(11 * q))
                for k in range(int(q) + 1):   # round the top
                    a[y0 + int(3 * q) + k, x0 + int(5 * q):x0 + int(5 * q) + int(q) + 1 - k] = wall
                    a[y0 + int(3 * q) + k, x0 + int(11 * q) - int(q) - 1 + k:x0 + int(11 * q)] = wall
        else:
            for b_ in range(bays):
                x0 = b_ * cell; window(y0 + int(4 * q), y0 + int(11 * q), x0 + 1, x0 + cell - 1)
        if band is not None:
            a[y0 + cell - int(2 * q):y0 + cell] = band; hgt[y0 + cell - int(2 * q):y0 + cell] = 1.0
    MAPS[name] = (np.clip(hgt, 0, 1), np.clip(rough + blot * 0.1, 0.04, 1))
    return mat(name, to_image(name, u8(a)), bump=4.0)

# Softened stand-ins for the palette: zone code mixes these, so the whole city
# shifts to calm concrete / slate / teal with a dusty pink accent.
PINK = (214, 110, 160)      # dusty version of #E258B7
MINT = (120, 196, 190)      # muted teal instead of #8FEBDC
LAV = (178, 174, 184)       # light concrete with a hint of #AC9ACC
DEEP = (38, 40, 52)         # night slate instead of #3B2762
WARM = (255, 206, 140)
GRASS = (58, 82, 60)
ASPHALT = (78, 78, 84)        # real asphalt albedo (~0.1), so lamp pools read

M_asphalt = mat("Asphalt", plain("tx_asphalt", ASPHALT, 18, speck=((70, 64, 86), 0.03)), rough=0.7, wet=7)
M_paving = mat("Paving", plain("tx_paving", mix(LAV, DEEP, 0.55), 16, "hv", step=8), rough=0.6, wet=4)
M_grass = mat("Grass", plain("tx_grass", GRASS, 26, speck=(mix(GRASS, MINT, 0.3), 0.08)))
M_water = mat("River", plain("tx_water", mix(DEEP, MINT, 0.18), 14, "h", step=5, line_c=mix(DEEP, MINT, 0.4)),
              emit_color=mix(DEEP, MINT, 0.3), emit=0.1, rough=0.04)
M_stone = mat("Embankment", plain("tx_embank", mix(LAV, (90, 88, 100), 0.6), 18, "hv", step=8))
M_roof = mat("RoofFlat", plain("tx_roof", (44, 38, 56), 18, "h", step=16))
M_metal = mat("Metal", plain("tx_metal", (70, 66, 86), 14, "h", step=4), rough=0.5, metal=0.4)
M_bark = mat("Bark", None, mix(DEEP, (60, 40, 30), 0.5))
M_pine = mat("Pine", plain("tx_pine", mix(MINT, DEEP, 0.7), 24, "h", step=6))
M_leaf = mat("Leaves", plain("tx_leaf", mix(MINT, DEEP, 0.55), 30))
M_neon = {k: mat("Neon" + k.title(), color=c, emit_color=c, emit=2.0)
          for k, c in (("pink", (255, 90, 170)), ("mint", (90, 230, 220)), ("lav", (190, 170, 255)), ("warm", WARM))}

# --- Shibuya-style ads: billboard screens, blade signs, holograms -------------------
AD_COLS = [(255, 60, 80), (255, 200, 40), (60, 200, 255), (255, 90, 190), (120, 255, 140), (255, 140, 40),
           (250, 250, 250), (110, 120, 255), (226, 88, 183), (143, 235, 220)]

def glyph(a, x, y, s, c):
    """Fake kana / kanji: a random 3x3 stroke pattern scaled by s."""
    m = R.random((3, 3)) < 0.55; m[1, 1] = True
    for i in range(3):
        for j in range(3):
            if m[i, j]: a[y + i * s:y + (i + 1) * s, x + j * s:x + (j + 1) * s] = c

def ad_texture(name, w, h, kind):
    bg, fg, ac = [np.array(AD_COLS[i], float) for i in R.choice(len(AD_COLS), 3, replace=False)]
    a = np.zeros((h, w, 3)); a[:] = bg * 0.35
    t = np.linspace(0, 1, h)[:, None, None]; a += (bg * 0.5) * t          # vertical gradient
    if kind == "face":       # anime idol ad
        cx, cy, r = w * 0.32, h * 0.5, min(w, h) * 0.32
        yy, xx = np.mgrid[0:h, 0:w]
        hair = (xx - cx) ** 2 + (yy - cy + r * 0.15) ** 2 < (r * 1.25) ** 2
        a[hair] = ac * 0.8
        face = (xx - cx) ** 2 + (yy - cy - r * 0.15) ** 2 < r ** 2
        a[face] = (250, 222, 205)
        a[(yy > cy - r * 0.95) & (yy < cy - r * 0.35) & face] = ac * 0.8   # fringe
        for ex in (-0.38, 0.38):
            ey, exx = int(cy + r * 0.05), int(cx + ex * r)
            a[ey - 2:ey + 2, exx - 1:exx + 2] = fg * 0.6
        for k in range(4):
            glyph(a, int(w * 0.62), 3 + k * max(5, h // 5), max(1, h // 22), fg)
    elif kind == "product":  # can / bottle + logo
        bx = int(w * 0.18); a[int(h * 0.2):int(h * 0.9), bx:bx + max(4, w // 6)] = fg
        a[int(h * 0.3):int(h * 0.45), bx:bx + max(4, w // 6)] = ac
        for k in range(3):
            glyph(a, int(w * 0.45) + k * max(5, w // 7), int(h * 0.3), max(1, h // 14), (255, 255, 255))
        a[int(h * 0.75):int(h * 0.8), int(w * 0.45):int(w * 0.9)] = ac
    elif kind == "vertical":  # tall kana sign
        s = max(1, w // 6)
        for k in range(h // (s * 4)):
            glyph(a, (w - 3 * s) // 2, 2 + k * s * 4, s, fg if k % 3 else ac)
    else:                     # logo / sale board
        yy, xx = np.mgrid[0:h, 0:w]
        a[(xx - w * 0.25) ** 2 + (yy - h * 0.5) ** 2 < (h * 0.3) ** 2] = ac
        for k in range(int(R.integers(3, 6))):
            glyph(a, int(w * 0.5) + k * max(4, h // 6) - (w // 10), int(h * 0.25), max(1, h // 14), fg)
        a[-max(2, h // 10):] = fg * 0.7
    a[0, :] = a[-1, :] = a[:, 0] = a[:, -1] = (20, 20, 26)
    a += (R.random((h, w, 1)) - 0.5) * 10
    img = to_image(name, u8(a))
    return mat(name, img, emit_img=img, emit=1.6, rough=0.3)

ADS = {
    "wide": [ad_texture(f"Ad_Wide_{i}", 64, 32, R.choice(["face", "product", "logo"])) for i in range(10)],
    "square": [ad_texture(f"Ad_Square_{i}", 32, 32, R.choice(["face", "product", "logo"])) for i in range(8)],
    "tall": [ad_texture(f"Ad_Tall_{i}", 12, 64, "vertical") for i in range(10)],
}
M_frame = mat("BillboardFrame", color=(30, 30, 36), rough=0.6, metal=0.4)

def pick(kind):
    return ADS[kind][R.integers(len(ADS[kind]))]

def panel(b, x, y, z, a, w, h, m, depth=0.25):
    """Flat screen whose -Y side faces outward at angle a (texture spans the face).
    Big screens also get a coloured glow light that spills onto the street."""
    b.box(x, y, z, w, depth, h, a, m, top=M_frame, us=w, vs=h)
    if w * h >= 8:
        img = m.node_tree.nodes["Image Texture"].image if "Image Texture" in m.node_tree.nodes else None
        col = tuple(int(c * 255) for c in np.array(img.pixels[:]).reshape(-1, 4)[:, :3].mean(0) ** (1 / 2.2)) if img else (255, 255, 255)
        gx, gy = rot(x, y, a, 0, -3.0)
        LIGHTS.append(("AdGlow", (gx, gy, z + h * 0.4), col, 2))

def holo_texture(name, kind, col):
    S = 64; yy, xx = np.mgrid[0:S, 0:S]
    m = np.zeros((S, S), bool)
    if kind == "idol":
        m |= (xx - 32) ** 2 + (yy - 18) ** 2 < 11 ** 2                     # head
        m |= ((yy > 8) & (yy < 40) & (abs(xx - 32) < 15) & ((xx - 32) ** 2 + (yy - 22) ** 2 < 17 ** 2))  # hair
        m |= (yy > 30) & (abs(xx - 32) < 6 + (yy - 30) * 0.5)               # body
    elif kind == "fox":
        m |= (xx - 32) ** 2 + (yy - 38) ** 2 < 18 ** 2
        for s_ in (-1, 1):
            m |= (yy > 6) & (yy < 28) & (abs(xx - (32 + s_ * 14)) < (yy - 6) * 0.45)
    else:  # koi
        m |= ((xx - 28) / 20.0) ** 2 + ((yy - 32) / 9.0) ** 2 < 1
        m |= (xx > 44) & (abs(yy - 32) < (xx - 44) * 0.9)
    a = np.zeros((S, S, 4)); a[..., :3] = col; a[..., 3] = m * 0.75
    a[::3, :, 3] *= 0.35                                               # scanlines
    edge = m & ~np.roll(m, 1, 0) | m & ~np.roll(m, 1, 1)
    a[edge, :3] = 255; a[edge, 3] = 1.0
    img = bpy.data.images.new(name, S, S, alpha=True)
    img.pixels.foreach_set((a[::-1] / [255, 255, 255, 1]).astype(np.float32).ravel()); img.pack()
    m_ = bpy.data.materials.new(name); m_.use_nodes = True
    nt = m_.node_tree; bsdf = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.interpolation = 'Closest'
    nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    nt.links.new(t.outputs["Color"], bsdf.inputs["Emission Color"])
    nt.links.new(t.outputs["Alpha"], bsdf.inputs["Alpha"])
    bsdf.inputs["Emission Strength"].default_value = 2.5
    m_.use_backface_culling = False
    try: m_.surface_render_method = 'BLENDED'
    except Exception: m_.blend_method = 'BLEND'
    MATS[name] = m_
    return m_

HOLO = {k: holo_texture("Holo_" + k, k, c) for k, c in (("idol", (120, 230, 255)), ("fox", (255, 150, 220)), ("koi", (255, 170, 80)))}

def hologram(b, x, y, z, size, kind, a=0.0):
    """Two crossed see-through planes, readable from every side."""
    m = HOLO[kind]
    for k in (0, math.pi / 2):
        ca, sa = math.cos(a + k) * size / 2, math.sin(a + k) * size / 2
        b.face([(x - ca, y - sa, z), (x + ca, y + sa, z), (x + ca, y + sa, z + size), (x - ca, y - sa, z + size)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], m)
    b.cyl(x, y, z - 1.0, size * 0.12, 0.6, M_neon["mint"], segs=8)    # projector ring

# --- mesh builder ------------------------------------------------------------------
class MB:
    def __init__(self, name):
        self.name = name; self.v = []; self.f = []; self.uv = []; self.mi = []; self.mats = []

    def face(self, pts, uvs, m):
        if m not in self.mats: self.mats.append(m)
        base = len(self.v); self.v.extend(pts)
        self.f.append(tuple(range(base, base + len(pts)))); self.uv.append(uvs)
        self.mi.append(self.mats.index(m))

    def box(self, x, y, z0, w, d, h, ang, side, top=None, inset=0.0, us=12.0, vs=12.0, u0=0.0, tile_top=4.0):
        """Rotated box (ang radians). inset>0 shrinks the top -> frustum / mansard.
        Side UVs: u = metres along wall / us, v = metres up / vs."""
        ca, sa = math.cos(ang), math.sin(ang)
        loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        def P(lx, ly, z): return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z)
        tw, td = max(w / 2 - inset, 0.01), max(d / 2 - inset, 0.01)
        tl = [(-tw, -td), (tw, -td), (tw, td), (-tw, td)]
        B = [P(a, b, z0) for a, b in loc]; T = [P(a, b, z0 + h) for a, b in tl]
        for i in range(4):
            j = (i + 1) % 4
            L = math.dist(B[i][:2], B[j][:2]); s = math.hypot(math.dist(B[i][:2], T[i][:2]), h) if inset else h
            self.face([B[i], B[j], T[j], T[i]],
                      [(u0, 0), (u0 + L / us, 0), (u0 + L / us - inset / us, s / vs), (u0 + inset / us, s / vs)], side)
        if top is not False:
            self.face(T, [(a / tile_top, b / tile_top) for a, b in tl], top or side)

    def cyl(self, x, y, z0, r, h, m, segs=8, r_top=None, cap=True, us=None, vs=None, top_m=None, phase=0.0):
        r_top = r if r_top is None else r_top
        us = us or 2 * math.pi * r; vs = vs or h
        ring = lambda rr, z: [(x + rr * math.cos(2 * math.pi * i / segs + phase), y + rr * math.sin(2 * math.pi * i / segs + phase), z) for i in range(segs)]
        B, T = ring(r, z0), ring(r_top, z0 + h)
        circ = 2 * math.pi * r
        for i in range(segs):
            j = (i + 1) % segs
            u1, u2 = circ * i / segs / us, circ * (i + 1) / segs / us
            if r_top < 1e-4:
                self.face([B[i], B[j], T[i]], [(u1, 0), (u2, 0), ((u1 + u2) / 2, h / vs)], m)
            else:
                self.face([B[i], B[j], T[j], T[i]], [(u1, 0), (u2, 0), (u2, h / vs), (u1, h / vs)], m)
        if cap and r_top > 1e-4:
            self.face(T, [(0.5 + math.cos(2 * math.pi * i / segs) / 2, 0.5 + math.sin(2 * math.pi * i / segs) / 2) for i in range(segs)], top_m or m)

    def tube(self, p0, p1, r, m, segs=6):
        p0, p1 = np.array(p0, float), np.array(p1, float)
        ax = p1 - p0; L = np.linalg.norm(ax); ax /= L
        ref = np.array([0, 0, 1.0]) if abs(ax[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(ax, ref); u /= np.linalg.norm(u); v = np.cross(ax, u)
        ring = lambda c: [tuple(c + r * (math.cos(2 * math.pi * i / segs) * u + math.sin(2 * math.pi * i / segs) * v)) for i in range(segs)]
        A, B = ring(p0), ring(p1)
        for i in range(segs):
            j = (i + 1) % segs
            self.face([A[i], A[j], B[j], B[i]], [(i / segs, 0), ((i + 1) / segs, 0), ((i + 1) / segs, L), (i / segs, L)], m)

    def sphere(self, x, y, z, r, m, segs=8, rings=5, scale=(1, 1, 1), hemi=False):
        lat0 = 0.0 if hemi else -math.pi / 2
        lats = [lat0 + (math.pi / 2 - lat0) * k / rings for k in range(rings + 1)]
        def P(i, k):
            lo = 2 * math.pi * i / segs; la = lats[k]
            return (x + r * scale[0] * math.cos(la) * math.cos(lo), y + r * scale[1] * math.cos(la) * math.sin(lo),
                    z + r * scale[2] * math.sin(la))
        for k in range(rings):
            for i in range(segs):
                j = (i + 1) % segs
                uv = [(i / segs, k / rings), ((i + 1) / segs, k / rings), ((i + 1) / segs, (k + 1) / rings), (i / segs, (k + 1) / rings)]
                if k == rings - 1:
                    self.face([P(i, k), P(j, k), P(i, k + 1)], uv[:3], m)
                elif k == 0 and not hemi:
                    self.face([P(i, k), P(j, k + 1), P(i, k + 1)], [uv[0], uv[2], uv[3]], m)
                else:
                    self.face([P(i, k), P(j, k), P(j, k + 1), P(i, k + 1)], uv, m)

    def poly(self, pts2, z, m, tile=8.0):
        area = sum(pts2[i][0] * pts2[(i + 1) % len(pts2)][1] - pts2[(i + 1) % len(pts2)][0] * pts2[i][1] for i in range(len(pts2)))
        if area < 0: pts2 = pts2[::-1]   # keep normals up
        self.face([(x, y, z) for x, y in pts2], [(x / tile, y / tile) for x, y in pts2], m)

    def finish(self, coll):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        uvl = me.uv_layers.new(name="UVMap")
        uvs = [c for f in self.uv for c in f]
        uvl.data.foreach_set("uv", [c for p in uvs for c in p])
        for m in self.mats: me.materials.append(m)
        me.polygons.foreach_set("material_index", self.mi)
        me.validate(); me.update()
        ob = bpy.data.objects.new(self.name, me); coll.objects.link(ob)
        return ob

# --- lots -----------------------------------------------------------------------
def rot(x, y, a, du, dv):
    return (x + du * math.cos(a) - dv * math.sin(a), y + du * math.sin(a) + dv * math.cos(a))

def tree_round(b, x, y, z, s=1.0):
    b.cyl(x, y, z, 0.2 * s, 2.2 * s, M_bark, segs=4)
    b.sphere(x, y, z + 3.4 * s, 1.8 * s, M_leaf, segs=6, rings=3, scale=(1, 1, 0.85))

LIGHTS = []   # (kind, (x, y, z), rgb 0..255, priority) -> real point lights, see add_lights()

def lamp(b, x, y, m=None, h=5.0, light=False):
    if light: LIGHTS.append(("Lamp", (x, y, h - 0.4), (255, 196, 130), 1))
    b.box(x, y, 0, 0.18, 0.18, h, 0, M_metal, us=1, vs=1)
    b.box(x, y, h, 0.5, 0.5, 0.35, 0, m or M_neon["warm"])

ROOT_COLL = bpy.data.collections.new("CityMap"); bpy.context.scene.collection.children.link(ROOT_COLL)
POLY = {k: Wpoly(v[0]) for k, v in ZONES.items()}

def zone_coll(name):
    c = bpy.data.collections.new(name); ROOT_COLL.children.link(c)
    e = bpy.data.objects.new("Zone_" + name, None); e.empty_display_type = 'CUBE'; e.empty_display_size = 6
    cx, cy = centroid(POLY[name]); e.location = (cx, cy, 0); e["zone"] = name; c.objects.link(e)
    return c

def ground(name, coll, m=M_asphalt):
    g = MB("Ground_" + name); g.poly(POLY[name], 0.0, m); g.finish(coll)

# --- street network: recursive block splitting --------------------------------------
# Each district is cut again and again by streets at slightly random angles, so
# streets are rarely parallel. Edge labels remember the street rank:
# 0 = district boundary / avenue, 1 = main street, 2+ = side streets and lanes.
def parea(poly):
    return 0.5 * sum(poly[i][0][0] * poly[(i + 1) % len(poly)][0][1] - poly[(i + 1) % len(poly)][0][0] * poly[i][0][1]
                     for i in range(len(poly)))

def clip_half(poly, n, c, off, lab):
    """Keep the part of a labelled polygon where n.(p-c) >= off; the cut edge gets `lab`."""
    out = []; m = len(poly)
    d = lambda q: n[0] * (q[0] - c[0]) + n[1] * (q[1] - c[1]) - off
    for i in range(m):
        (P, lp), (Q, _) = poly[i], poly[(i + 1) % m]
        dp, dq = d(P), d(Q)
        if dp >= 0:
            out.append((P, lp))
        if (dp >= 0) != (dq >= 0):
            t = dp / (dp - dq); I = (P[0] + (Q[0] - P[0]) * t, P[1] + (Q[1] - P[1]) * t)
            out.append((I, lab if dp >= 0 else lp))
    return out if len(out) >= 3 else None

def split_blocks(poly, target, widths, jitter, depth=0):
    A = parea(poly)
    if depth >= len(widths) + 4 or A < target * R.uniform(0.7, 1.4):
        return [poly]
    m = len(poly)
    L, i = max((math.dist(poly[k][0], poly[(k + 1) % m][0]), k) for k in range(m))
    P, Q = poly[i][0], poly[(i + 1) % m][0]
    ux, uy = (Q[0] - P[0]) / L, (Q[1] - P[1]) / L
    cx = sum(q[0][0] for q in poly) / m; cy = sum(q[0][1] for q in poly) / m
    t = R.uniform(-0.18, 0.18) * L
    c = (cx + ux * t, cy + uy * t)
    ang = math.atan2(uy, ux) + R.uniform(-jitter, jitter)   # cut normal ~ along the longest edge
    n = (math.cos(ang), math.sin(ang))
    w = widths[min(depth, len(widths) - 1)]
    rank = min(depth + 1, 3)
    out = []
    for sgn in (1, -1):
        half = clip_half(poly, (n[0] * sgn, n[1] * sgn), c, w / 2, rank)
        if half and abs(parea(half)) > 60:
            out += split_blocks(half, target, widths, jitter, depth + 1)
    return out

def obb(x, y, a, w, d):
    ca, sa = math.cos(a), math.sin(a)
    return [(x + u * ca - v * sa, y + u * sa + v * ca) for u, v in ((-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2))]

def overlap(A, B):
    for poly in (A, B):
        for i in range(4):
            ex, ey = poly[(i + 1) % 4][0] - poly[i][0], poly[(i + 1) % 4][1] - poly[i][1]
            nx, ny = -ey, ex
            pa = [nx * p_[0] + ny * p_[1] for p_ in A]; pb = [nx * p_[0] + ny * p_[1] for p_ in B]
            if max(pa) < min(pb) or max(pb) < min(pa):
                return False
    return True

class Excl:
    """Places that stay free of buildings: circles and capsules (x0, y0, x1, y1, r)."""
    def __init__(self, circles=(), capsules=()):
        self.c, self.k = list(circles), list(capsules)
    def hit(self, q, pad=0.0):
        return any(math.hypot(q[0] - x, q[1] - y) < r + pad for x, y, r in self.c) or \
               any(dseg(q, (x0, y0), (x1, y1)) < r + pad for x0, y0, x1, y1, r in self.k)

VIEWS = {}   # zone -> ((x, y), heading): street-level camera / spawn points

def lay_out(zone, st, excl):
    """Cut the zone into blocks and line every block edge with buildings.
    Returns blocks and frontage slots (x, y, a, w, d, rank) with a facing the street (-y)."""
    P = POLY[zone]
    if sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) < 0:
        P = P[::-1]
    blocks = split_blocks([(q, 0) for q in P], st["block"], st["widths"], st["jitter"])
    main = [(math.dist(b_[i][0], b_[(i + 1) % len(b_)][0]), b_[i][0], b_[(i + 1) % len(b_)][0])
            for b_ in blocks for i in range(len(b_)) if b_[i][1] == 1]
    if main:   # street-level viewpoint in the middle of the longest main street
        L, A, B = max(main); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; off = st["widths"][0] / 2
        VIEWS[zone] = ((A[0] + ux * L * 0.15 + uy * off, A[1] + uy * L * 0.15 - ux * off), math.atan2(uy, ux))
    slots, placed = [], []
    clear = RIVER_W / 2 + 4
    for blk in blocks:
        pts = [q for q, _ in blk]; m = len(blk)
        for i in range(m):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % m]
            L = math.dist(A, B)
            if L < 8: continue
            ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux   # inward normal (CCW)
            a = math.atan2(uy, ux)
            t = R.uniform(0, 2)
            while t < L - 6:
                w = min(R.uniform(*st["width"]), L - t)
                d = R.uniform(*st["depth"])
                if w < 6: break
                for _ in range(2):
                    sb = st["setback"]
                    x = A[0] + ux * (t + w / 2) + nx * (sb + d / 2); y = A[1] + uy * (t + w / 2) + ny * (sb + d / 2)
                    fp = obb(x, y, a, w, d)
                    ok = all(pip(q, pts) for q in fp) and all(dedge(q, P) > 6 for q in fp) \
                        and all(river_d(q) > clear for q in fp + [(x, y)]) and not any(excl.hit(q, 2) for q in fp + [(x, y)]) \
                        and not any(overlap(fp, o) for o in placed)
                    if ok: break
                    d *= 0.6
                if ok:
                    placed.append(fp); slots.append((x, y, a, w, d, rank))
                t += w + R.uniform(*st["gap"])
    return blocks, slots

def sidewalks(p, blocks, m):
    for blk in blocks:
        p.poly([q for q, _ in blk], 0.15, m)

def street_lamps(p, blocks, m=None, every=24, max_rank=1):
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B)
            for t in np.arange(6, L - 4, every):
                ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
                lamp(p, A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2, light=rank <= 1)

def street_trees(p, blocks, every=11, max_rank=2):
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B)
            for t in np.arange(5, L - 4, every):
                ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
                tree_round(p, A[0] + ux * t - uy * 1.6, A[1] + uy * t + ux * 1.6, 0.15, R.uniform(0.8, 1.1))

def street_ad(b, x, y, a, w, d, h, rate, z_max=18.0):
    """One ad on a main-street front, low enough to be read from the pavement."""
    if R.random() > rate or h < 7: return
    if R.random() < 0.55:
        kind = R.choice(["wide", "square"]); sw = min(w * R.uniform(0.45, 0.75), 14); sh = sw * (0.5 if kind == "wide" else 1.0)
        z = R.uniform(4.0, max(4.1, min(z_max, h - 1) - sh))
        if z + sh > h: return
        px, py = rot(x, y, a, R.uniform(-(w - sw) / 2, (w - sw) / 2), -d / 2 - 0.2)
        panel(b, px, py, z, a, sw, sh, pick(kind))
    else:   # blade sign sticking out over the pavement
        bh = min(h - 4, R.uniform(6, 12))
        bx, by = rot(x, y, a, R.choice([-1, 1]) * (w / 2 - 0.8), -d / 2 - 1.0)
        panel(b, bx, by, 3.5, a + math.pi / 2, 1.8, bh, pick("tall"), depth=0.4)

def pool(prefix, specs):
    """Several facade materials per district so neighbours never share one."""
    return [fac_mat(f"{prefix}_{i}", *s[:2], **(s[2] if len(s) > 2 else {})) for i, s in enumerate(specs)]

class Picker:
    """Picks a facade different from the previous one along the street."""
    def __init__(self, mats): self.m, self.last = mats, None
    def __call__(self):
        k = self.last
        while k == self.last: k = int(R.integers(len(self.m)))
        self.last = k; return self.m[k]

def roof_clutter(b, x, y, a, w, d, z, m):
    for _ in range(int(R.integers(0, 4))):
        cx, cy = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(-d / 3, d / 3))
        s = R.uniform(1.2, 3.5); b.box(cx, cy, z, s, s * R.uniform(0.6, 1.4), R.uniform(0.8, 2.6), a, m, top=M_roof)
    if R.random() < 0.3:
        cx, cy = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(-d / 3, d / 3))
        b.cyl(cx, cy, z + 1.2, 1.2, 2.2, M_metal, segs=8)
        for k in range(4):
            lx, ly = rot(cx, cy, a, (k % 2 - 0.5) * 1.6, (k // 2 - 0.5) * 1.6); b.box(lx, ly, z, 0.15, 0.15, 1.2, a, M_metal)

# --- shared building pieces -------------------------------------------------------------
def gable(b, x, y, a, w, d, z, h, m):
    """Pitched roof, ridge along the street (local x)."""
    P = lambda u, v, zz: (*rot(x, y, a, u, v), zz)
    hw, hd = w / 2, d / 2; s = math.hypot(hd, h)
    b.face([P(-hw, -hd, z), P(hw, -hd, z), P(hw, 0, z + h), P(-hw, 0, z + h)], [(0, 0), (w / 4, 0), (w / 4, s / 4), (0, s / 4)], m)
    b.face([P(hw, hd, z), P(-hw, hd, z), P(-hw, 0, z + h), P(hw, 0, z + h)], [(0, 0), (w / 4, 0), (w / 4, s / 4), (0, s / 4)], m)
    b.face([P(-hw, hd, z), P(-hw, -hd, z), P(-hw, 0, z + h)], [(0, 0), (d / 4, 0), (d / 8, h / 4)], m)
    b.face([P(hw, -hd, z), P(hw, hd, z), P(hw, 0, z + h)], [(0, 0), (d / 4, 0), (d / 8, h / 4)], m)

def shop_pool(prefix, cols, n=3):
    out = []
    for i in range(n):
        c_, e_ = facade(f"{prefix}_Shop{i}", (46, 42, 50), (30, 28, 36), cols, p_lit=0.8, win=(2, 3, 14, 15), floors=1, noise=10)
        out.append(mat(f"{prefix}_Shop{i}", c_, emit_img=e_, emit=1.4))
    return out

STONE_COLS = [(228, 214, 188), (214, 186, 140), (222, 170, 150), (196, 204, 188), (236, 232, 224), (186, 194, 206), (206, 190, 170), (216, 196, 200)]

# =====================================================================================
# TRADE CENTER: old money, Victorian row houses on winding streets, central square
# =====================================================================================
def build_trade_center():
    name = "trade_center"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    stone = Picker(pool("TC_Facade", [(col, mix(col, DEEP, 0.75), dict(arch=i % 2 == 0, band=mix(col, DEEP, 0.25)))
                                      for i, col in enumerate(STONE_COLS)]))
    shops = shop_pool("TC", [WARM, (255, 236, 200), (255, 190, 120)])
    slate = mat("TC_Slate", plain("tx_slate", (58, 64, 74), 16, "h", step=4))
    copper = mat("TC_Copper", plain("tx_copper", (150, 92, 70), 16, "h", step=4))
    patina = mat("TC_Patina", plain("tx_patina", (112, 160, 140), 22))
    cornice = mat("TC_Cornice", plain("tx_cornice", (232, 226, 214), 12, "v", step=4))
    sq = W(*TC_SQUARE); lm = W(*LANDMARK)
    blocks, slots = lay_out(name, dict(block=4200, widths=[13, 9, 7, 6], jitter=0.35, width=(9, 18), depth=(12, 18),
                                       gap=(0, 0.5), setback=0.5), Excl([(sq[0], sq[1], 34), (lm[0], lm[1], 27)]))
    sidewalks(p, blocks, M_paving)
    FH = 3.6
    for (x, y, a, w, d, rank) in slots:
        f = int(R.integers(3, 6)); m = stone()
        b.box(x, y, 0, w, d, 4.5, a, shops[R.integers(len(shops))], top=False, us=12, vs=4.5)
        b.box(x, y, 4.5, w, d, f * FH, a, m, top=False, us=12, vs=4 * FH, u0=R.integers(4) / 4)
        zt = 4.5 + f * FH
        b.box(x, y, zt, w + 0.6, d + 0.6, 0.6, a, cornice, us=2, vs=0.6)
        roof = R.choice(["mansard", "mansard", "gable", "hip", "flat"])
        if roof == "mansard": b.box(x, y, zt + 0.6, w, d, 3.6, a, slate, inset=2.2, us=4, vs=4)
        elif roof == "gable": gable(b, x, y, a, w, d, zt + 0.6, R.uniform(3, 5), [slate, copper][R.integers(2)])
        elif roof == "hip": b.box(x, y, zt + 0.6, w, d, R.uniform(3, 5), a, copper, inset=min(w, d) / 2 - 0.3, us=4, vs=4)
        else:
            b.box(x, y, zt + 0.6, w, d, 1.0, a, cornice, top=M_roof, us=2, vs=1)   # balustrade
        if R.random() < 0.35 and w > 11:   # oriel bay on the street front
            ox, oy = rot(x, y, a, R.uniform(-w / 4, w / 4), -d / 2 - 0.6)
            b.box(ox, oy, 7.5, 3.6, 1.2, (f - 1) * FH, a, m, top=slate, us=12, vs=4 * FH)
        if R.random() < 0.12:   # corner dome
            dx, dy = rot(x, y, a, -w / 2 + 2.6, -d / 2 + 2.6)
            b.cyl(dx, dy, zt + 0.6, 2.6, 3.0, cornice, segs=8)
            b.sphere(dx, dy, zt + 3.6, 2.8, patina, segs=8, rings=3, hemi=True, scale=(1, 1, 1.3))
        if R.random() < 0.5:
            cx_, cy_ = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(0, d / 3))
            b.box(cx_, cy_, zt + 2, 0.8, 1.2, 3.4, a, cornice, us=2, vs=2)
        if rank <= 1: street_ad(b, x, y, a, w, d, zt, 0.08, z_max=10)
    street_lamps(p, blocks, every=20, max_rank=3)
    # central square: plague column + fountain + statue (trade_center.jpg)
    x, y = sq
    p.cyl(x, y, 0.0, 34, 0.12, M_paving, segs=24, us=8, vs=8)
    p.cyl(x, y, 0.12, 6.0, 1.2, cornice, segs=12); p.cyl(x, y, 0.12, 5.4, 0.9, M_water, segs=12)
    p.box(x, y, 1.3, 2.6, 2.6, 3.0, 0, cornice, us=2, vs=3)
    for i, (r1, r2, h) in enumerate([(1.1, 0.9, 6), (0.9, 0.5, 5), (0.6, 0.2, 4)]):
        p.cyl(x, y, 4.3 + i * 5.2, r1, h, cornice if i < 2 else patina, segs=6, r_top=r2)
    p.sphere(x, y, 19.2, 0.9, M_neon["warm"], segs=6, rings=3)
    sx, sy = x + 14, y - 10
    p.box(sx, sy, 0, 3, 3, 3.5, 0.3, cornice, us=2, vs=2)
    p.cyl(sx, sy, 3.5, 0.6, 2.6, mat("Bronze", color=(52, 50, 62), rough=0.4, metal=0.6), segs=6, r_top=0.35)
    p.sphere(sx, sy, 6.4, 0.38, MATS["Bronze"], segs=6, rings=3)
    for i in range(10):
        lx, ly = x + 30 * math.cos(i * 0.628), y + 30 * math.sin(i * 0.628); lamp(p, lx, ly)
    # landmark (the dark square on the map): domed trade hall
    x, y = lm; a = math.radians(-33)
    hall = fac_mat("TC_HallFacade", (236, 228, 210), (60, 56, 70), arch=True, floors=2, band=(200, 190, 176))
    b.box(x, y, 0, 40, 30, 1.2, a, cornice, us=4, vs=1.2)
    b.box(x, y, 1.2, 38, 28, 14, a, hall, top=M_roof, us=12, vs=14)
    b.box(x, y, 15.2, 39, 29, 1.0, a, cornice, us=2, vs=1)
    b.cyl(x, y, 16.2, 8, 4, cornice, segs=12)
    b.sphere(x, y, 20.2, 8.5, patina, segs=12, rings=4, hemi=True, scale=(1, 1, 1.2))
    b.cyl(x, y, 30.2, 1.2, 3, M_neon["warm"], segs=6); b.cyl(x, y, 33.2, 1.4, 2, patina, segs=6, r_top=0)
    for i in range(6):   # portico columns facing the river
        cx_, cy_ = rot(x, y, a, -12.5 + i * 5, -17.5)
        b.cyl(cx_, cy_, 1.2, 0.7, 11, cornice, segs=6)
    px_, py_ = rot(x, y, a, 0, -17.5)
    b.box(px_, py_, 12.2, 30, 4, 2.0, a, cornice, us=2, vs=2)
    b.finish(c); p.finish(c)

# =====================================================================================
# LIL SAPPORO: calm middle class, ~5 floors, Odori-style park boulevard + TV tower
# =====================================================================================
def build_lil_sapporo():
    name = "lil_sapporo"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    facs = Picker(pool("LS_Facade", [((226, 226, 230), (70, 80, 96)), ((214, 204, 186), (70, 64, 60)), ((186, 188, 192), (60, 66, 80)),
                                     ((160, 96, 80), (50, 44, 48), dict(band=(190, 180, 170))), ((120, 140, 160), (40, 50, 66)),
                                     ((236, 226, 206), (90, 70, 60), dict(band=(120, 90, 70))), ((150, 160, 150), (50, 60, 60)),
                                     ((200, 190, 200), (66, 60, 80))]))
    shops = shop_pool("LS", [WARM, (220, 240, 255), (255, 210, 220)])
    balc = mat("LS_Balcony", plain("tx_lsbalc", (200, 200, 204), 10, "v", step=4))
    P = POLY[name]
    s0 = ((P[0][0] + P[3][0]) / 2, (P[0][1] + P[3][1]) / 2); s1 = ((P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2)
    ang = math.atan2(s1[1] - s0[1], s1[0] - s0[0]); L = math.dist(s0, s1)
    blocks, slots = lay_out(name, dict(block=4500, widths=[14, 10, 7], jitter=0.3, width=(12, 26), depth=(12, 20),
                                       gap=(0, 5), setback=2), Excl(capsules=[(*s0, *s1, 16)]))
    sidewalks(p, blocks, M_paving)
    for (x, y, a, w, d, rank) in slots:
        f = int(R.choice([3, 4, 5, 5, 6, 7])); m = facs(); h = f * 3
        kind = R.choice(["box", "box", "setback", "balcony", "lshape"])
        b.box(x, y, 0, w, d, 3.5, a, shops[R.integers(len(shops))] if rank <= 2 and R.random() < 0.6 else m, top=False, us=12, vs=3.5)
        if kind == "setback":
            b.box(x, y, 3.5, w, d, h - 6, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
            sx, sy = rot(x, y, a, 0, 1.5); b.box(sx, sy, h - 2.5, w - 3, d - 3, 6, a, m, top=M_roof, us=12, vs=12); top = h + 3.5
        elif kind == "lshape":
            b.box(x, y, 3.5, w, d, h - 3.5, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
            sx, sy = rot(x, y, a, -w / 4, 0); b.box(sx, sy, h, w / 2, d, 6, a, m, top=M_roof, us=12, vs=12); top = h
        else:
            b.box(x, y, 3.5, w, d, h - 3.5, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4); top = h
        if kind == "balcony":
            for k in range(1, f):
                bx, by = rot(x, y, a, 0, -d / 2 - 0.6); b.box(bx, by, 3 * k + 0.5, w - 2, 1.2, 1.0, a, balc, us=4, vs=1)
        roof_clutter(b, x, y, a, w, d, top, m)
        if rank <= 1: street_ad(b, x, y, a, w, d, h, 0.12, z_max=12)
    street_lamps(p, blocks, every=26, max_rank=1)
    street_trees(p, blocks, every=13, max_rank=1)
    # Odori park: grass strip, two rows of trees, fountains, lamps
    cx, cy = (s0[0] + s1[0]) / 2, (s0[1] + s1[1]) / 2
    p.box(cx, cy, 0, L - 10, 26, 0.15, ang, M_grass, top=M_grass, us=8, vs=8, tile_top=8)
    p.box(cx, cy, 0, L - 10, 4, 0.2, ang, M_paving, top=M_paving, us=8, vs=8, tile_top=8)
    for t in np.arange(30, L - 30, 9):
        for side in (-1, 1):
            tx, ty = rot(s0[0], s0[1], ang, t, side * 9); tree_round(p, tx, ty, 0.15, R.uniform(0.9, 1.2))
    for t in np.arange(60, L - 40, 70):
        fx, fy = rot(s0[0], s0[1], ang, t, 0)
        p.cyl(fx, fy, 0.15, 4, 0.6, M_stone, segs=10); p.cyl(fx, fy, 0.15, 3.6, 0.5, M_water, segs=10)
        p.cyl(fx, fy, 0.6, 0.3, 2.0, M_neon["mint"], segs=5)
        for side in (-1, 1):
            lx, ly = rot(fx, fy, ang, 6, side * 4); lamp(p, lx, ly, h=4)
    # TV tower (red/white lattice) at the west end of the park
    tx, ty = rot(s0[0], s0[1], ang, 14, 0)
    rw = np.zeros((32, 8, 3)); rw[:] = (230, 230, 240); rw[:16] = (200, 50, 60)
    rw[:, ::4] = (40, 34, 50); rw[::4] = (40, 34, 50)
    M_tv = mat("LS_TVTower", to_image("tx_tvtower", u8(rw)))
    for i, (r1, r2, h) in enumerate([(7, 4.5, 30), (4.5, 3.0, 30), (3.0, 1.6, 25)]):
        b.cyl(tx, ty, sum([30, 30, 25][:i]), r1, h, M_tv, segs=4, r_top=r2, us=8, vs=10)
    b.box(tx, ty, 55, 9, 9, 4, ang + 0.785, shops[0], top=M_roof, us=6, vs=4)
    b.cyl(tx, ty, 85, 0.5, 18, M_metal, segs=4, r_top=0.1)
    b.box(tx, ty, 103, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    b.finish(c); p.finish(c)

# =====================================================================================
# BULLSHIT: ghetto, 9-floor grey panel slabs (same type, but each one weathered
# differently: stains, glazed balconies, satellite dishes) + power plant chimneys
# =====================================================================================
def build_bullshit():
    name = "bullshit"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    greys = Picker(pool("BS_Panel", [((g, g, g + 6), (40, 42, 50), dict(band=(g - 18, g - 18, g - 12), noise=30))
                                     for g in (112, 122, 132, 140, 104, 128)]))
    glaze = [mat(f"BS_Glazing{i}", plain(f"tx_bsglaze{i}", col, 14, "v", step=4)) for i, col in
             enumerate([(170, 170, 160), (150, 120, 100), (120, 140, 150), (180, 160, 120), (100, 100, 110)])]
    chim = np.zeros((32, 8, 3)); chim[:] = (120, 118, 128); chim[::8] = (90, 88, 100)
    M_chim = mat("BS_Chimney", to_image("tx_bs_chimney", u8(chim + (R.random((32, 8, 1)) - 0.5) * 20)))
    ch = [W(95, 300), W(150, 340)]
    blocks, slots = lay_out(name, dict(block=9000, widths=[16, 12, 10], jitter=0.4, width=(24, 60), depth=(11, 13),
                                       gap=(8, 18), setback=6), Excl([(cx, cy, 14) for cx, cy in ch]))
    for (x, y, a, w, d, rank) in slots:
        H = 9 * 2.8; m = greys()
        b.box(x, y, 0, w, d, H, a, m, top=M_roof, us=12, vs=4 * 2.8, u0=R.integers(4) / 4)
        for k in range(max(1, int(w // 12))):   # stair/elevator heads, one per section
            ex, ey = rot(x, y, a, -w / 2 + 6 + k * 12, 0); b.box(ex, ey, H, 3, 4, 2.2, a, m, top=M_roof)
            dx, dy = rot(x, y, a, -w / 2 + 6 + k * 12, -d / 2 - 0.4); b.box(dx, dy, 0, 2, 0.8, 2.6, a, M_neon["warm"])
        for _ in range(int(R.integers(3, 12))):   # residents glazed their balconies, each differently
            gx, gy = rot(x, y, a, R.uniform(-w / 2 + 2, w / 2 - 2), -d / 2 - 0.5)
            b.box(gx, gy, 2.8 * int(R.integers(1, 9)) + 0.3, R.uniform(2.5, 5.5), 1.0, 2.2, a, glaze[R.integers(len(glaze))], us=2, vs=2)
        for _ in range(int(R.integers(0, 5))):
            sx, sy = rot(x, y, a, R.uniform(-w / 2 + 1, w / 2 - 1), -d / 2 - 0.3)
            b.cyl(sx, sy, 2.8 * int(R.integers(2, 9)) + 1.4, 0.45, 0.15, M_metal, segs=6)
        if rank <= 1: street_ad(b, x, y, a, w, d, H, 0.05, z_max=10)
    street_lamps(p, blocks, every=34, max_rank=1)
    for (x, y) in ch:
        b.cyl(x, y, 0, 5.5, 85, M_chim, segs=8, r_top=3.4, us=8, vs=20)
        b.box(x, y, 85, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    b.finish(c); p.finish(c)

# =====================================================================================
# STRANGE: nobody lives here, ruined blocks + broken playground
# =====================================================================================
def build_strange():
    name = "strange"; c = zone_coll(name); ground(name, c, M_grass)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    ruins = Picker(pool("ST_Ruin", [((104, 98, 104), (18, 16, 24), dict(noise=40)), ((120, 104, 92), (18, 16, 24), dict(noise=44)),
                                    ((92, 96, 100), (18, 16, 24), dict(noise=40))]))
    rubble = mat("ST_Rubble", plain("tx_rubble", (110, 104, 108), 50))
    asph = mat("ST_CrackedAsphalt", plain("tx_cracked", ASPHALT, 30, "hv", step=11, line_c=GRASS))
    rust = mat("ST_RustRed", plain("tx_rustred", (190, 52, 48), 50, speck=((90, 80, 90), 0.15)))
    glass = mat("ST_Glass", color=MINT, emit_color=MINT, emit=0.4, rough=0.1)
    P = POLY[name]
    pg = W(420, 70)
    blocks, slots = lay_out(name, dict(block=7000, widths=[10, 8], jitter=0.5, width=(18, 42), depth=(11, 14),
                                       gap=(12, 30), setback=4), Excl([(pg[0], pg[1], 26)]))
    for (x, y, a, w, d, rank) in slots:
        m = ruins(); nb = int(w // 3)
        for k in range(nb):   # broken slab: bays of random height
            bx, by = rot(x, y, a, -w / 2 + 1.5 + k * 3, 0)
            fl = int(R.choice([0, 2, 3, 4, 5, 5, 5])) if 0 < k < nb - 1 else 5
            if fl:
                b.box(bx, by, 0, 3.0, d, fl * 3, a, m, top=rubble, us=12, vs=12, u0=k / 4)
        for _ in range(10):
            rx, ry = rot(x, y, a, R.uniform(-w / 2 - 4, w / 2 + 4), R.uniform(-d - 2, d + 2))
            s = R.uniform(0.5, 2.2); p.box(rx, ry, 0, s, s * 0.8, s * 0.5, R.uniform(0, 3), rubble)
    x, y = pg
    p.cyl(x, y, 0, 26, 0.08, asph, segs=12, us=8, vs=8)
    for i in range(4):   # red climbing frame (starnge.jpg)
        x0 = x - 6 + i * 2
        p.tube((x0, y - 2, 0), (x0, y - 2, 2.4), 0.12, rust); p.tube((x0, y - 2, 2.4), (x0, y + 1, 2.4), 0.12, rust)
        p.tube((x0, y + 1, 2.4), (x0, y + 1, 0.4 if i == 2 else 0), 0.12, rust)
    p.tube((x - 6, y - 2, 1.2), (x, y - 2, 1.2), 0.08, rust); p.tube((x - 6, y + 1, 1.6), (x - 2, y + 1, 1.0), 0.08, rust)
    tx, ty = x + 6, y + 5   # play tower with roof + slide (strange_2.jpg)
    for dx in (-1.5, 1.5):
        for dy in (-1.5, 1.5):
            p.box(tx + dx, ty + dy, 0, 0.25, 0.25, 4.0, 0, rust)
    p.box(tx, ty, 1.8, 3.4, 3.4, 0.2, 0, M_metal)
    p.box(tx, ty, 4.0, 4.4, 4.4, 1.4, 0, mat("ST_RoofTeal", color=(70, 110, 110)), inset=2.1)
    p.face([(tx + 1.7, ty - 0.6, 1.9), (tx + 1.7, ty + 0.6, 1.9), (tx + 6.5, ty + 0.6, 0.2), (tx + 6.5, ty - 0.6, 0.2)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], M_metal)
    p.tube((x - 4, y + 8, 0), (x - 4, y + 8, 3.2), 0.1, rust); p.tube((x + 1, y + 8, 0), (x + 1, y + 8, 3.2), 0.1, rust)
    p.tube((x - 4, y + 8, 3.2), (x + 1, y + 8, 3.2), 0.1, rust); p.tube((x - 2, y + 8, 3.2), (x - 2.2, y + 8.3, 0.6), 0.03, M_metal)
    p.box(x - 2.2, y + 8.6, 0.05, 1.2, 0.5, 0.1, 0.4, M_metal)
    for _ in range(40):   # broken glass
        gx, gy = x + R.uniform(-14, 14), y + R.uniform(-12, 12)
        p.box(gx, gy, 0.08, R.uniform(0.2, 0.6), R.uniform(0.2, 0.5), 0.02, R.uniform(0, 3), glass)
    for _ in range(25):
        tx_, ty_ = x + R.uniform(-30, 30), y + R.uniform(-25, 25)
        if pip((tx_, ty_), P) and math.hypot(tx_ - x, ty_ - y) > 15:
            tree_round(p, tx_, ty_, 0, R.uniform(0.8, 1.4))
    b.finish(c); p.finish(c)

# =====================================================================================
# NEW OTSO: the battleground where every subculture meets. Low, gritty and
# improvised around the arena: warehouses, graffiti, unfinished concrete frames,
# container stacks, cranes. No skyscrapers, so it reads differently from the
# towers of Kitaygorod and Furry type shi.
# =====================================================================================
def graffiti_mat(name, base):
    a = np.zeros((64, 64, 3)); a[:] = base; a += (R.random((64, 64, 1)) - 0.5) * 30
    a[::16] -= 20
    for _ in range(14):   # tags and throw-ups on the lower half
        col = np.array(AD_COLS[R.integers(len(AD_COLS))], float) * 0.85
        cx, cy, rx, ry = R.integers(4, 60), R.integers(34, 62), R.integers(3, 9), R.integers(2, 5)
        yy, xx = np.mgrid[0:64, 0:64]
        a[((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1] = col
        a[(abs(yy - cy) < 1) & (abs(xx - cx) < rx + 3)] = (20, 20, 24)
    return mat(name, to_image(name, u8(a)))

def build_new_otso():
    name = "new_otso"; c = zone_coll(name); ground(name, c, M_paving)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    ax, ay = W(1140, 300)
    walls = Picker([graffiti_mat("NO_Graffiti0", (120, 116, 110)), graffiti_mat("NO_Graffiti1", (140, 96, 80)),
                    graffiti_mat("NO_Graffiti2", (96, 104, 110)), mat("NO_Corrugated", plain("tx_nocorr", (100, 110, 116), 14, "v", step=2)),
                    mat("NO_RustSheet", plain("tx_norust", (132, 84, 60), 30, "v", step=3)),
                    fac_mat("NO_Concrete", (130, 128, 122), (50, 50, 56), noise=36)])
    concrete = mat("NO_RawConcrete", plain("tx_noraw", (140, 138, 132), 30))
    dome = mat("NO_Dome", plain("tx_nodome", (40, 42, 54), 12, "hv", step=6, line_c=(120, 60, 100)), rough=0.3, metal=0.3)
    cont = [mat(f"NO_Container{i}", plain(f"tx_nocont{i}", col, 16, "v", step=2)) for i, col in
            enumerate([(170, 60, 50), (50, 90, 140), (60, 120, 80), (190, 140, 50), (120, 120, 126)])]
    crane_m = mat("NO_CraneYellow", plain("tx_nocrane", (220, 170, 40), 10, "hv", step=4, line_c=(60, 50, 20)))
    blocks, slots = lay_out(name, dict(block=6000, widths=[16, 11, 8], jitter=0.45, width=(14, 36), depth=(12, 28),
                                       gap=(3, 12), setback=2), Excl([(ax, ay, 95)]))
    sidewalks(p, blocks, mat("NO_Asphalt", plain("tx_noasph", (52, 52, 56), 24, speck=((90, 90, 90), 0.05)), rough=0.75, wet=8))
    for (x, y, a, w, d, rank) in slots:
        kind = R.choice(["warehouse", "warehouse", "frame", "block", "containers"])
        if kind == "warehouse":
            h = R.uniform(6, 11); b.box(x, y, 0, w, d, h, a, walls(), top=False, us=8, vs=8)
            gable(b, x, y, a, w, d, h, R.uniform(1.5, 3), M_metal)
            dx, dy = rot(x, y, a, R.uniform(-w / 4, w / 4), -d / 2 - 0.1)
            b.box(dx, dy, 0, 5, 0.3, 4.5, a, cont[4], us=2, vs=2)   # roller door
            top = h
        elif kind == "frame":   # unfinished concrete skeleton
            fl = int(R.integers(3, 9)); nx_, ny_ = max(2, int(w // 6)), max(2, int(d // 6))
            for i in range(nx_):
                for j in range(ny_):
                    cx_, cy_ = rot(x, y, a, -w / 2 + 0.3 + i * (w - 0.6) / (nx_ - 1), -d / 2 + 0.3 + j * (d - 0.6) / (ny_ - 1))
                    b.box(cx_, cy_, 0, 0.5, 0.5, fl * 3.2, a, concrete, us=2, vs=4)
            for k in range(1, fl + 1):
                b.box(x, y, k * 3.2 - 0.3, w, d, 0.3, a, concrete, top=concrete, us=4, vs=1)
            b.box(x, y, 0, w, d, 3.2, a, walls(), top=False, us=8, vs=8)   # graffiti hoarding
            top = 0
        elif kind == "block":
            h = R.uniform(9, 20); b.box(x, y, 0, w, d, h, a, walls(), top=M_roof, us=12, vs=12); top = h
            roof_clutter(b, x, y, a, w, d, h, concrete)
        else:
            for k in range(int(R.integers(4, 10))):
                cx_, cy_ = rot(x, y, a, R.uniform(-w / 2 + 3, w / 2 - 3), R.uniform(-d / 2 + 1.5, d / 2 - 1.5))
                b.box(cx_, cy_, 2.6 * int(R.integers(0, 3)), 6.1, 2.4, 2.6, a + R.choice([0, math.pi / 2]), cont[R.integers(len(cont))], us=2, vs=2.6)
            top = 0
        if rank <= 1 and top > 6: street_ad(b, x, y, a, w, d, top + 6, 0.35, z_max=14)
    street_lamps(p, blocks, every=30, max_rank=1)
    for (cxp, cyp) in [W(860, 70), W(1400, 560)]:   # tower cranes over the building sites
        H = 55; b.box(cxp, cyp, 0, 2, 2, H, 0, crane_m, us=2, vs=2)
        b.box(cxp + 14, cyp, H, 40, 1.6, 1.6, 0, crane_m, us=2, vs=2); b.box(cxp - 9, cyp, H - 2, 6, 3, 3, 0, concrete)
        b.box(cxp + 1.5, cyp, H + 1.6, 3, 3, 2.5, 0, M_neon["warm"])
        p.tube((cxp + 24, cyp, H), (cxp + 24, cyp, H - 22), 0.05, M_metal)
    # arena: moat ring, dome, glowing band, four causeways, banners for the communities
    p.cyl(ax, ay, 0, 92, 0.1, M_paving, segs=32, us=8, vs=8)
    p.cyl(ax, ay, 0, 80, 0.2, M_water, segs=32, us=10, vs=10)
    p.cyl(ax, ay, 0, 66, 1.2, M_stone, segs=32, us=8, vs=8, top_m=M_paving)
    b.cyl(ax, ay, 1.2, 55, 6, dome, segs=24, us=8, vs=6)
    b.cyl(ax, ay, 7.2, 55.5, 1.0, M_neon["pink"], segs=24, cap=False)
    b.sphere(ax, ay, 8.2, 55, dome, segs=24, rings=6, hemi=True, scale=(1, 1, 0.62))
    b.cyl(ax, ay, 42, 6, 2, M_neon["mint"], segs=12)
    hologram(p, ax, ay, 46, 42, "idol", a=0.3)      # giant idol projected above the arena
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        bx, by = ax + 73 * math.cos(a), ay + 73 * math.sin(a)
        p.box(bx, by, 0, 18, 10, 1.3, a, M_stone, top=M_paving, us=4, vs=2)
        gx, gy = ax + 55.5 * math.cos(a), ay + 55.5 * math.sin(a)
        b.box(gx, gy, 1.2, 3, 10, 6, a, M_neon["warm"])   # glowing gate
        sx, sy = ax + 63 * math.cos(a + 0.4), ay + 63 * math.sin(a + 0.4)   # big screens facing the plaza
        panel(b, sx, sy, 2.0, a + 0.4 + math.pi / 2, 14, 7, pick("wide"), depth=0.6)
    for i in range(16):   # banner poles: one colour per community
        a = 2 * math.pi * i / 16; bx, by = ax + 88 * math.cos(a), ay + 88 * math.sin(a)
        p.box(bx, by, 0, 0.3, 0.3, 12, 0, M_metal)
        p.box(bx, by, 7, 0.1, 2.2, 5, a, M_neon[["pink", "mint", "lav", "warm"][i % 4]])
    b.finish(c); p.finish(c)

# =====================================================================================
# WHAT IN THE HELL IS THIS: gated luxury, villas behind walls, two dark towers
# =====================================================================================
def build_what_hell():
    name = "what_in_the_hell_is_this"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    P = POLY[name]
    GOLD = (226, 180, 110)
    villas = Picker(pool("WH_Villa", [((226, 222, 214), (30, 34, 44)), ((60, 58, 62), (24, 26, 34)), ((196, 180, 160), (30, 30, 40)),
                                      ((240, 240, 240), (40, 44, 56))]))
    glass = fac_mat("WH_TowerGlass", (30, 30, 38), (20, 22, 30), band=(110, 90, 60), noise=6)
    wallm = mat("WH_Wall", plain("tx_whwall", (52, 50, 56), 10, "h", step=8, line_c=(120, 100, 70)))
    pool_m = mat("WH_Pool", color=MINT, emit_color=MINT, emit=1.2, rough=0.1)
    gold = mat("WH_Gold", color=GOLD, emit_color=GOLD, emit=0.5, rough=0.3, metal=0.8)
    timber = mat("WH_Timber", plain("tx_whtimber", (120, 84, 56), 12, "v", step=3))
    blocks, slots = lay_out(name, dict(block=7000, widths=[14, 10], jitter=0.35, width=(20, 30), depth=(18, 26),
                                       gap=(10, 18), setback=6), Excl())
    sidewalks(p, blocks, M_grass)
    big = sorted(range(len(slots)), key=lambda i: -slots[i][3] * slots[i][4])[:2]
    for i, (x, y, a, w, d, rank) in enumerate(slots):
        if i in big:
            h = R.uniform(110, 140)
            b.box(x, y, 0, w * 0.8, d * 0.8, h, a, glass, top=M_roof, us=12, vs=12)
            b.box(x, y, h, w * 0.6, d * 0.6, 14, a, glass, top=gold, inset=5, us=12, vs=12)
            b.cyl(x, y, h + 14, 0.4, 16, gold, segs=4, r_top=0.05)
            continue
        m = villas(); h1 = R.uniform(3.6, 4.4)
        b.box(x, y, 0, w * 0.7, d * 0.6, h1, a, m, top=M_roof, us=12, vs=12)
        ux, uy = rot(x, y, a, R.uniform(-3, 3), R.uniform(-2, 2))
        b.box(ux, uy, h1, w * R.uniform(0.5, 0.8), d * 0.55, 3.4, a + R.uniform(-0.15, 0.15), m, top=M_roof, us=12, vs=12)
        b.box(ux, uy, h1 + 3.4, w * 0.85, d * 0.65, 0.3, a, [gold, timber][R.integers(2)])
        px_, py_ = rot(x, y, a, R.uniform(-4, 4), d * 0.38); p.box(px_, py_, 0, w * 0.45, 4, 0.12, a, pool_m)
        for (du, dv, ww, dd) in [(0, d / 2 + 2, w + 4, 0.5), (-w / 2 - 2, 0, 0.5, d + 4), (w / 2 + 2, 0, 0.5, d + 4)]:
            wx, wy = rot(x, y, a, du, dv); p.box(wx, wy, 0, ww, dd, 2.4, a, wallm, us=8, vs=8)
        for s in (-1, 1):
            wx, wy = rot(x, y, a, s * (w / 4 + 2), -d / 2 - 2); p.box(wx, wy, 0, w / 2 - 2, 0.5, 2.4, a, wallm, us=8, vs=8)
    street_lamps(p, blocks, every=22, max_rank=3)
    gate = W(1507, 160)   # district wall with one gate facing new otso
    for i in range(len(P)):
        a0, a1 = P[i], P[(i + 1) % len(P)]
        L_ = math.dist(a0, a1); ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
        segs = max(1, int(L_ / 12))
        for k in range(segs):
            t = (k + 0.5) / segs; x, y = a0[0] + (a1[0] - a0[0]) * t, a0[1] + (a1[1] - a0[1]) * t
            if math.hypot(x - gate[0], y - gate[1]) < 9: continue
            p.box(x, y, 0, L_ / segs, 0.8, 5, ang, wallm, top=gold, us=8, vs=8)
    for s in (-1, 1):
        p.box(gate[0], gate[1] + s * 8, 0, 2, 2, 7, 0, wallm, top=gold)
        p.box(gate[0], gate[1] + s * 8, 7, 1.2, 1.2, 0.8, 0, M_neon["warm"])
    b.finish(c); p.finish(c)

# =====================================================================================
# KITAYGOROD: alt chinatown. Expensive tech towers on narrow plots, pagoda caps,
# red/gold accents, a paifang gate, lantern-strung lanes, screens on the main street
# =====================================================================================
def build_kitaygorod():
    name = "kitaygorod"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    towers = Picker(pool("KG_Tower", [((30, 32, 40), (20, 22, 30), dict(band=(150, 40, 40))), ((60, 62, 70), (30, 40, 50)),
                                      ((140, 40, 40), (40, 30, 30), dict(band=(200, 160, 80))), ((30, 50, 60), (20, 40, 50)),
                                      ((90, 86, 80), (30, 30, 36), dict(band=(170, 60, 50))), ((44, 40, 40), (24, 26, 30), dict(band=(200, 160, 80)))]))
    shops = shop_pool("KG", [(255, 80, 80), (255, 200, 60), (90, 220, 255), (255, 120, 200)], n=4)
    red = mat("KG_Lacquer", plain("tx_kgred", (170, 36, 36), 16, "v", step=8, line_c=(120, 20, 20)))
    tile = mat("KG_GreenTile", plain("tx_kgtile", (50, 110, 90), 14, "h", step=3, line_c=(30, 70, 60)))
    gold = mat("KG_Gold", color=(220, 170, 80), emit_color=(220, 170, 80), emit=0.6, metal=0.8, rough=0.3)
    lantern = mat("KG_Lantern", color=(255, 70, 50), emit_color=(255, 70, 50), emit=2.5)
    led = mat("KG_LED", color=(90, 220, 255), emit_color=(90, 220, 255), emit=2.5)
    blocks, slots = lay_out(name, dict(block=2200, widths=[12, 7, 5, 4], jitter=0.5, width=(9, 17), depth=(10, 16),
                                       gap=(0, 1.5), setback=0.5), Excl())
    sidewalks(p, blocks, M_paving)
    for (x, y, a, w, d, rank) in slots:
        pod = 5.0 + 3.5 * int(R.integers(0, 2)); h = R.uniform(20, 95) if R.random() < 0.7 else R.uniform(10, 18)
        b.box(x, y, 0, w, d, pod, a, shops[R.integers(len(shops))], top=M_roof, us=12, vs=5)
        sb = R.uniform(0, 2.5); tx, ty = rot(x, y, a, 0, sb / 2)
        tw, td = w - sb, d - sb; m = towers()
        b.box(tx, ty, pod, tw, td, h, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
        top = pod + h; cap = R.random()
        if cap < 0.25:   # pagoda tiers
            r0 = max(tw, td) * 0.75
            for k in range(int(R.integers(2, 4))):
                b.cyl(tx, ty, top, r0 * (1 - 0.22 * k), 2.2, tile, segs=4, r_top=r0 * (1 - 0.22 * k) * 0.55, phase=a + math.pi / 4)
                b.box(tx, ty, top + 2.2, tw * (0.7 - 0.15 * k), td * (0.7 - 0.15 * k), 2.6, a, red, top=M_roof, us=4, vs=4)
                top += 4.8
            b.cyl(tx, ty, top, 0.3, 4, gold, segs=4, r_top=0.05)
        elif cap < 0.55:   # tech crown: LED band + mast
            b.box(tx, ty, top - 1.2, tw + 0.2, td + 0.2, 0.5, a, led, top=False)
            b.cyl(tx, ty, top, 0.3, R.uniform(6, 16), M_metal, segs=4, r_top=0.05)
        else:
            roof_clutter(b, tx, ty, a, tw, td, top, M_metal)
        if rank <= 1: street_ad(b, x, y, a, w, d, pod + h, 0.55, z_max=24)
    # lantern strings across the narrow lanes (only lanes, not every street)
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank < 3 or math.dist(A, B) < 12 or R.random() < 0.5: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            for t in np.arange(4, L - 3, 2.5):
                p.sphere(A[0] + ux * t - uy * 2.2, A[1] + uy * t + ux * 2.2, 6.0 + 0.4 * math.sin(t), 0.35, lantern, segs=6, rings=3)
    street_lamps(p, blocks, every=22, max_rank=1)
    # holograms over three main-street corners
    corners = [q for blk in blocks for (q, r_) in blk if r_ <= 1]
    for k in R.choice(len(corners), min(3, len(corners)), replace=False):
        hx, hy = corners[k]
        hologram(p, hx, hy, 18, R.uniform(10, 15), ["idol", "fox", "koi"][int(k) % 3], a=R.uniform(0, 3))
    # paifang gate on the west entrance, facing the trade center
    gx, gy = W(1512, 470); ga = math.pi / 2
    for s in (-1, 0, 1):
        cx_, cy_ = rot(gx, gy, ga, s * 5, 0); b.box(cx_, cy_, 0, 0.9, 0.9, 7 if s else 9, ga, red, us=2, vs=4)
    b.box(gx, gy, 7, 13, 1.2, 0.9, ga, red, us=4, vs=1)
    b.box(gx, gy, 9, 15, 3.0, 1.6, ga, tile, inset=0.9, us=4, vs=2)
    b.box(gx, gy, 7.6, 3, 0.4, 1.2, ga, gold)
    b.finish(c); p.finish(c)

# =====================================================================================
# FURRY TYPE SHI: bright, moderately expensive. Rounded pastel towers with green
# terraces spread out along tree-lined boulevards, convention park with the bean
# =====================================================================================
def build_furry():
    name = "furry_type_shi"; c = zone_coll(name); ground(name, c, M_paving)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    facs = Picker(pool("FU_Facade", [((246, 214, 200), (90, 110, 130), dict(band=(255, 240, 230))), ((250, 240, 220), (80, 110, 140)),
                                     ((200, 226, 240), (70, 100, 130), dict(band=(240, 250, 255))), ((206, 236, 220), (70, 110, 110)),
                                     ((226, 210, 240), (90, 90, 130), dict(band=(245, 240, 255))), ((255, 226, 230), (100, 100, 130)),
                                     ((240, 240, 236), (80, 120, 150))]))
    shops = shop_pool("FU", [(255, 240, 220), (220, 255, 240), (255, 220, 240)])
    pk = W(1720, 920)
    blocks, slots = lay_out(name, dict(block=6000, widths=[18, 13, 10], jitter=0.25, width=(18, 30), depth=(16, 26),
                                       gap=(6, 12), setback=3), Excl([(pk[0], pk[1], 52)]))
    sidewalks(p, blocks, M_paving)
    for (x, y, a, w, d, rank) in slots:
        m = facs(); h = R.uniform(28, 72); kind = R.choice(["round", "capsule", "terraced", "terraced"])
        if kind == "round":
            r = min(w, d) / 2; b.cyl(x, y, 0, r, h, m, segs=14, us=12, vs=12, top_m=M_grass)
            b.cyl(x, y, h, r + 0.4, 0.5, M_neon["lav"], segs=14, cap=False)
        elif kind == "capsule":
            r = d / 2; b.box(x, y, 0, w - d, d, h, a, m, top=M_grass, us=12, vs=12)
            for s in (-1, 1):
                ex, ey = rot(x, y, a, s * (w - d) / 2, 0); b.cyl(ex, ey, 0, r, h, m, segs=10, us=12, vs=12, top_m=M_grass)
        else:   # stepped terraces with roof gardens
            z, ww, dd = 0.0, w, d
            for k in range(int(R.integers(2, 4))):
                hh = h * R.uniform(0.3, 0.5) if k == 0 else R.uniform(8, 20)
                b.box(x, y, z, ww, dd, hh, a, m, top=M_grass, us=12, vs=12)
                for _ in range(2):
                    tx_, ty_ = rot(x, y, a, R.uniform(-ww / 2 + 1.5, ww / 2 - 1.5), -dd / 2 + 1.2)
                    tree_round(p, tx_, ty_, z + hh, 0.6)
                z += hh; ww *= 0.72; dd *= 0.72
            h = z
        if kind != "round":   # glazed shop front at street level
            fx, fy = rot(x, y, a, 0, -d / 2 - 0.15); b.box(fx, fy, 0, w - d if kind == "capsule" else w, 0.3, 4, a, shops[R.integers(len(shops))], us=12, vs=4)
        if rank <= 1: street_ad(b, x, y, a, w, d, h, 0.15, z_max=14)
    street_trees(p, blocks, every=10, max_rank=2)
    street_lamps(p, blocks, every=24, max_rank=1)
    x, y = pk   # convention park: lawn, path ring, the bean, stage, tents (furry_type_shi.jpg)
    p.cyl(x, y, 0, 50, 0.15, M_grass, segs=24, us=8, vs=8)
    p.cyl(x, y, 0.15, 30, 0.05, M_paving, segs=24, us=8, vs=8)
    chrome = mat("FU_Chrome", color=(200, 200, 210), rough=0.05, metal=1.0)
    p.sphere(x, y, 3.0, 7.0, chrome, segs=16, rings=6, scale=(1.5, 1.0, 0.65))
    hologram(p, x - 22, y + 18, 3, 22, "fox", a=0.8)   # convention mascot hologram
    sx, sy = x + 20, y - 22
    p.box(sx, sy, 0, 16, 9, 1.4, 0.6, M_paving)
    bx, by = rot(sx, sy, 0.6, 0, 4.2); panel(p, bx, by, 1.4, 0.6 + math.pi, 16, 7, pick("wide"), depth=0.3)
    tents = [mat("FU_TentPink", plain("tx_tentp", (240, 150, 190), 10, "v", step=4, line_c=(255, 240, 245))),
             mat("FU_TentMint", plain("tx_tentm", (150, 220, 210), 10, "v", step=4, line_c=(240, 255, 250)))]
    for i in range(7):
        a = 2.4 + i * 0.42; tx, ty = x + 40 * math.cos(a), y + 40 * math.sin(a)
        p.cyl(tx, ty, 0, 3.2, 2.4, tents[i % 2], segs=6, us=4, vs=2)
        p.cyl(tx, ty, 2.4, 3.6, 2.4, tents[i % 2], segs=6, r_top=0, us=4, vs=2)
    for i in range(22):
        a = R.uniform(0, 2 * math.pi); r = R.uniform(33, 48)
        tree_round(p, x + r * math.cos(a), y + r * math.sin(a), 0.15, R.uniform(0.9, 1.3))
    for i in range(12):
        a = 2 * math.pi * i / 12; lamp(p, x + 31 * math.cos(a), y + 31 * math.sin(a), M_neon[["pink", "mint", "lav"][i % 3]], h=4)
    b.finish(c); p.finish(c)

# =====================================================================================
# RABOTYAGI: factory area, halls with sawtooth roofs, tanks, stacks, pipe racks
# =====================================================================================
def build_rabotyagi():
    name = "rabotyagi"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    halls = Picker(pool("RB_Hall", [((96, 92, 104), (40, 42, 50), dict(band=(76, 72, 86))), ((140, 90, 70), (40, 36, 40)),
                                    ((120, 124, 120), (44, 50, 56)), ((150, 140, 120), (50, 50, 54), dict(band=(110, 100, 90)))]))
    corr = mat("RB_Corrugated", plain("tx_corr", (110, 108, 120), 14, "v", step=2))
    tank = mat("RB_Tank", plain("tx_tank", (170, 168, 180), 14, "h", step=8))
    st = np.zeros((32, 8, 3)); st[:] = (232, 232, 238); st[0:4] = st[8:12] = (200, 50, 60)
    stack = mat("RB_Stack", to_image("tx_rb_stack", u8(st)))
    SOD = (255, 176, 90); sod = mat("RB_Sodium", color=SOD, emit_color=SOD, emit=3.0)
    blocks, slots = lay_out(name, dict(block=10000, widths=[16, 12, 10], jitter=0.3, width=(26, 48), depth=(18, 34),
                                       gap=(6, 14), setback=4), Excl())
    for (x, y, a, w, d, rank) in slots:
        kind = R.choice(["hall", "hall", "tanks", "stack"])
        if kind == "hall":
            hh = R.uniform(8, 14); b.box(x, y, 0, w, d, hh, a, halls(), top=False, us=12, vs=hh)
            n = max(2, int(w // 8)); sw = w / n
            for k in range(n):   # sawtooth roof with lit clerestory
                ux, uy = rot(x, y, a, -w / 2 + sw / 2 + k * sw, 0)
                b.box(ux, uy, hh, sw, d, 3.5, a, corr, us=4, vs=4, top=M_roof)
                b.face([(*rot(ux, uy, a, sw / 2, -d / 2), hh), (*rot(ux, uy, a, sw / 2, d / 2), hh),
                        (*rot(ux, uy, a, sw / 2, d / 2), hh + 3.5), (*rot(ux, uy, a, sw / 2, -d / 2), hh + 3.5)],
                       [(0, 0), (1, 0), (1, 1), (0, 1)], M_neon["warm"])
        elif kind == "tanks":
            for du in (-w / 4, w / 4):
                for dv in (-d / 4, d / 4):
                    if R.random() < 0.8:
                        tx, ty = rot(x, y, a, du, dv); r = min(w, d) / 4 * R.uniform(0.7, 0.95)
                        b.cyl(tx, ty, 0, r, R.uniform(8, 16), tank, segs=10, us=8, vs=8)
            p.tube((*rot(x, y, a, -w / 2, -d / 2), 5), (*rot(x, y, a, w / 2, -d / 2), 5), 0.6, M_metal)
        else:
            b.box(x, y, 0, w * 0.6, d * 0.6, 18, a, halls(), top=M_roof, us=12, vs=18)
            for k in (-1, 1):
                sx, sy = rot(x, y, a, k * w / 4, d / 3)
                b.cyl(sx, sy, 0, 2.6, R.uniform(45, 70), stack, segs=8, r_top=1.8, us=6, vs=18)
            for i in range(6):   # refinery lights (rabotyagi.jpg)
                lx, ly = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(-d / 3, d / 3))
                p.box(lx, ly, 18 + R.uniform(0, 8), 0.4, 0.4, 0.4, 0, sod)
        r0 = rot(x, y, a, -w / 2, -d / 2 - 2); r1 = rot(x, y, a, w / 2, -d / 2 - 2)   # pipe rack along the street
        for t in (0.0, 0.5, 1.0):
            px_, py_ = r0[0] + (r1[0] - r0[0]) * t, r0[1] + (r1[1] - r0[1]) * t
            p.box(px_, py_, 0, 0.4, 0.4, 6, a, M_metal, us=1, vs=1)
        p.tube((*r0, 6), (*r1, 6), 0.5, M_metal); p.tube((*rot(*r0, a, 0, 0.9), 6), (*rot(*r1, a, 0, 0.9), 6), 0.35, tank)
    street_lamps(p, blocks, every=30, max_rank=2)
    b.finish(c); p.finish(c)

# =====================================================================================
# NATURE: forest floor rising into a mountain (bottom-left), deck on the peak.
# No trees for now (pear 2026-12-19).
# =====================================================================================
def build_nature():
    name = "nature"; c = zone_coll(name)
    p = MB("Props_" + name); g = MB("Ground_" + name)
    P = POLY[name]
    # band lines (map): forest edge | dense forest | mountain
    A0, A1 = W(35, 725), W(594, 1268); B0, B1 = W(48, 969), W(362, 1268)
    dx, dy = A1[0] - A0[0], A1[1] - A0[1]; L = math.hypot(dx, dy); n = (dy / L, -dx / L)
    corner = W(48, 1268)
    if (corner[0] - A0[0]) * n[0] + (corner[1] - A0[1]) * n[1] < 0: n = (-n[0], -n[1])
    sd = lambda q, o: (q[0] - o[0]) * n[0] + (q[1] - o[1]) * n[1]
    S1 = sd(B0, A0); Smax = sd(corner, A0)
    def height(x, y):
        s = sd((x, y), A0)
        if s <= 0:
            return max(0.0, s * 0.02 + 0.0)
        h = s / S1 * 14.0 if s < S1 else 14.0 + ((s - S1) / (Smax - S1)) ** 1.25 * 150.0
        wob = math.sin(x * 0.05) * math.cos(y * 0.043) * 6 + math.sin(x * 0.11 + y * 0.07) * 3
        return max(0.0, h + wob * min(1.0, s / S1))
    rock = mat("NA_Rock", plain("tx_rock", mix(LAV, (70, 66, 80), 0.6), 30, "h", step=5))
    snow = mat("NA_Snow", plain("tx_snow", mix(LAV, (245, 245, 255), 0.6), 16))
    forest_floor = mat("NA_ForestFloor", plain("tx_forestfloor", mix(GRASS, DEEP, 0.35), 26))
    xs = [q[0] for q in P]; ys = [q[1] for q in P]
    step = 8.0
    gx = np.arange(min(xs), max(xs) + step, step); gy = np.arange(min(ys), max(ys) + step, step)
    Hs = {(i, j): height(x, y) for i, x in enumerate(gx) for j, y in enumerate(gy)}
    best = (0, None)
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            cx, cy = gx[i] + step / 2, gy[j] + step / 2
            if not pip((cx, cy), P): continue
            q = [(gx[i], gy[j], Hs[i, j]), (gx[i + 1], gy[j], Hs[i + 1, j]),
                 (gx[i + 1], gy[j + 1], Hs[i + 1, j + 1]), (gx[i], gy[j + 1], Hs[i, j + 1])]
            hz = sum(v[2] for v in q) / 4
            m = snow if hz > 110 else rock if hz > 26 else forest_floor if hz > 0.5 else M_grass
            g.face(q, [(v[0] / 8, v[1] / 8) for v in q], m)
            if hz > best[0] and dedge((cx, cy), P) > 30: best = (hz, (cx, cy))
    g.finish(c)
    # observation deck + light sculpture on the peak (jp_building_top.jpg)
    hz, (x, y) = best
    deck = mat("NA_Deck", plain("tx_deck", (60, 56, 72), 14, "hv", step=8))
    p.cyl(x, y, hz - 4, 16, 5.0, deck, segs=10)
    for i in range(20):
        a = 2 * math.pi * i / 20
        p.box(x + 15.5 * math.cos(a), y + 15.5 * math.sin(a), hz + 1, 0.12, 0.12, 1.1, 0, M_metal)
        p.box(x + 15.5 * math.cos(a), y + 15.5 * math.sin(a), hz + 0.1, 0.2, 0.2, 0.15, 0, M_neon["warm"])
    p.cyl(x, y, hz + 1, 15.5, 0.08, M_metal, segs=20, r_top=15.5, cap=False)
    for k in range(4):   # stepped plinth
        p.cyl(x, y, hz + 1 + k * 0.35, 5 - k, 0.35, deck, segs=6)
    for i in range(6):   # wire diamond
        a0 = 2 * math.pi * i / 6; a1 = 2 * math.pi * (i + 1) / 6
        mid = lambda a: (x + 1.8 * math.cos(a), y + 1.8 * math.sin(a), hz + 5.0)
        p.tube((x, y, hz + 2.4), mid(a0), 0.08, M_neon["pink"], segs=4)
        p.tube(mid(a0), (x, y, hz + 11.0), 0.08, M_neon["pink"], segs=4)
        p.tube(mid(a0), mid(a1), 0.08, M_neon["lav"], segs=4)
    p.finish(c)
    return height

# =====================================================================================
# RIVER, embankments, bridges
# =====================================================================================
def build_river(height_fn):
    c = zone_coll_named("river")
    r = MB("River"); e = MB("Embankment"); br = MB("Bridges")
    hw = RIVER_W / 2
    bridges = []
    for bx, by in BRIDGES:
        q = W(bx, by)
        i = min(range(len(RIVER) - 1), key=lambda k: dseg(q, RIVER[k], RIVER[k + 1]))
        bridges.append((RIVER[i], RIVER[i + 1]))
    bpts = [((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2) for a, b_ in bridges]
    def normal(i):
        a = RIVER[max(i - 1, 0)]; b_ = RIVER[min(i + 1, len(RIVER) - 1)]
        dx, dy = b_[0] - a[0], b_[1] - a[1]; L = math.hypot(dx, dy); return (-dy / L, dx / L)
    left, right = [], []
    for i, (x, y) in enumerate(RIVER):
        nx, ny = normal(i); left.append((x + nx * hw, y + ny * hw)); right.append((x - nx * hw, y - ny * hw))
    for i in range(len(RIVER) - 1):
        z = 0.2   # above the 0.15 m pavements so blocks never cover the water
        quad = [(*right[i], z), (*right[i + 1], z), (*left[i + 1], z), (*left[i], z)]
        r.face(quad, [(v[0] / 10, v[1] / 10) for v in quad], M_water)
        for side in (left, right):
            mx, my = (side[i][0] + side[i + 1][0]) / 2, (side[i][1] + side[i + 1][1]) / 2
            if min(math.hypot(mx - bx, my - by) for bx, by in bpts) < 6:
                continue
            L = math.dist(side[i], side[i + 1]); ang = math.atan2(side[i + 1][1] - side[i][1], side[i + 1][0] - side[i][0])
            e.box(mx, my, 0, L + 0.3, 0.5, 0.9, ang, M_stone, us=4, vs=4)
    for (a, b_) in bridges:
        x, y = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
        ang = math.atan2(b_[1] - a[1], b_[0] - a[0]) + math.pi / 2
        span = RIVER_W + 10
        br.box(x, y, 0.0, span, 8, 0.6, ang, M_stone, top=M_paving, us=4, vs=4)
        for s in (-1, 1):
            rx, ry = rot(x, y, ang, 0, s * 3.8)
            br.box(rx, ry, 0.6, span, 0.3, 1.0, ang, M_stone, us=4, vs=4)
            for k in (-1, 1):
                lx, ly = rot(x, y, ang, k * span / 2, s * 3.8); lamp(br, lx, ly, h=4.5)
    r.finish(c); e.finish(c); br.finish(c)

def zone_coll_named(n):
    c = bpy.data.collections.new(n); ROOT_COLL.children.link(c); return c

# --- build everything ------------------------------------------------------------
build_trade_center()
build_lil_sapporo()
build_bullshit()
build_strange()
hfn = build_nature()
build_new_otso()
build_what_hell()
build_kitaygorod()
build_furry()
build_rabotyagi()
build_river(None)

def add_lights(max_lamps=260, max_glow=140, spacing=(26.0, 18.0)):
    """Turn a spread-out subset of lamp heads and big screens into point lights
    (exported as KHR_lights_punctual; scenes/city/city_map.tscn tunes them for Godot)."""
    coll = zone_coll_named("lights"); kept = {"Lamp": [], "AdGlow": []}
    for kind, pos, col, _ in sorted(LIGHTS, key=lambda l: R.random()):
        lim, sp = (max_lamps, spacing[0]) if kind == "Lamp" else (max_glow, spacing[1])
        if len(kept[kind]) >= lim or any(math.dist(pos, q) < sp for q in kept[kind]): continue
        kept[kind].append(pos)
        ld = bpy.data.lights.new(f"{kind}_{len(kept[kind]):03d}", 'POINT')
        ld.color = [c / 255 for c in col]; ld.energy = 2500 if kind == "Lamp" else 3000; ld.shadow_soft_size = 0.4
        ld.use_custom_distance = True; ld.cutoff_distance = 28
        try: ld.use_shadow = kind == "Lamp"
        except Exception: pass
        o = bpy.data.objects.new(ld.name, ld); o.location = pos; coll.objects.link(o)
    print("lights:", {k: len(v) for k, v in kept.items()})

add_lights()
for zone, ((vx, vy), hd) in VIEWS.items():   # empties a camera or the player can start from
    e = bpy.data.objects.new("View_" + zone, None); e.empty_display_type = 'SINGLE_ARROW'
    e.location = (vx, vy, 1.7); e.rotation_euler = (math.radians(90), 0, hd - math.pi / 2)
    bpy.data.collections["lights"].objects.link(e)

# dark backdrop ground so the map edge doesn't float
bg = MB("Ground_Outskirts")
x0, y0 = W(-200, -150); x1, y1 = W(2200, 1500)
bg.face([(x0, y1, -0.05), (x1, y1, -0.05), (x1, y0, -0.05), (x0, y0, -0.05)],
        [(x0 / 8, y1 / 8), (x1 / 8, y1 / 8), (x1 / 8, y0 / 8), (x0 / 8, y0 / 8)], M_grass)
bg.finish(ROOT_COLL)

# night world + moon light for previews (Godot uses its own environment)
world = bpy.data.worlds.new("Night"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = lin(mix(DEEP, (10, 8, 20), 0.5))
world.node_tree.nodes["Background"].inputs[1].default_value = 1.2
ee = bpy.context.scene.eevee
for attr, val in (("use_raytracing", True), ("use_shadows", True), ("volumetric_end", 400.0)):
    try: setattr(ee, attr, val)
    except Exception: pass
bpy.context.scene.world = world
sun = bpy.data.lights.new("Moon", "SUN"); sun.energy = 0.6; sun.color = lin(mix(LAV, (255, 255, 255), 0.4))[:3]
so = bpy.data.objects.new("Moon", sun); so.rotation_euler = (math.radians(50), 0, math.radians(30))
bpy.context.scene.collection.objects.link(so)

if __name__ == "__main__" and not os.environ.get("CITY_NO_SAVE"):
    os.makedirs(OUT, exist_ok=True); os.makedirs(SRC, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "city_map.blend"))
    bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "city_map.glb"), export_format='GLB', export_apply=True,
                              export_lights=True, export_image_format='AUTO', export_yup=True)
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print("objects:", len([o for o in bpy.data.objects if o.type == 'MESH']), "tris:", tris, "materials:", len(bpy.data.materials))
