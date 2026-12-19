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
from common import PAL, mix, to_image, srgb_to_lin, reset, export_glb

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
def mat(name, img=None, color=(200, 200, 200), emit_img=None, emit_color=None, emit=0.0, rough=0.9, metal=0.0):
    if name in MATS:
        return MATS[name]
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metal
    if img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; t.interpolation = 'Closest'
        nt.links.new(t.outputs["Color"], bsdf.inputs["Base Color"])
    else:
        bsdf.inputs["Base Color"].default_value = lin(color)
    if emit_img is not None:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = emit_img; t.interpolation = 'Closest'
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

def plain(name, base, noise=20, lines=None, size=32, step=8, line_c=None, speck=None):
    a = np.zeros((size, size, 3)); a[:] = base
    a += (R.random((size, size, 1)) - 0.5) * noise
    if lines:
        lc = line_c if line_c is not None else mix(base, (0, 0, 0), 0.35)
        if "h" in lines: a[::step] = lc
        if "v" in lines: a[:, ::step] = lc
    if speck is not None:
        m = R.random((size, size)) < speck[1]; a[m] = speck[0]
    return to_image(name, u8(a))

def fac_mat(name, wall, glass, lits=None, arch=False, band=None, noise=16, cell=16, bays=4, floors=4, **_):
    """Plain facade: wall + a dim glass ribbon per floor (arched windows for the
    old town), no lit windows. Billboards carry the light instead."""
    h, w = floors * cell, bays * cell
    a = np.zeros((h, w, 3)); a[:] = wall
    a += (R.random((h, w, 1)) - 0.5) * noise
    g = np.array(mix(glass, wall, 0.35), float)
    for f in range(floors):
        y0 = f * cell
        if arch:
            for b_ in range(bays):
                x0 = b_ * cell
                a[y0 + 3:y0 + 13, x0 + 5:x0 + 11] = g
                a[y0 + 3, x0 + 5] = a[y0 + 3, x0 + 10] = wall
        else:
            a[y0 + 4:y0 + 11, :] = g
            a[y0 + 4:y0 + 11, ::cell] = wall
        if band is not None:
            a[y0 + cell - 2:y0 + cell] = band
    return mat(name, to_image(name, u8(a)))

# Softened stand-ins for the palette: zone code mixes these, so the whole city
# shifts to calm concrete / slate / teal with a dusty pink accent.
PINK = (214, 110, 160)      # dusty version of #E258B7
MINT = (120, 196, 190)      # muted teal instead of #8FEBDC
LAV = (178, 174, 184)       # light concrete with a hint of #AC9ACC
DEEP = (38, 40, 52)         # night slate instead of #3B2762
WARM = (255, 206, 140)
GRASS = (58, 82, 60)
ASPHALT = (44, 44, 50)

M_asphalt = mat("Asphalt", plain("tx_asphalt", ASPHALT, 18, speck=((70, 64, 86), 0.03)))
M_paving = mat("Paving", plain("tx_paving", mix(LAV, DEEP, 0.55), 16, "hv", step=8))
M_grass = mat("Grass", plain("tx_grass", GRASS, 26, speck=(mix(GRASS, MINT, 0.3), 0.08)))
M_water = mat("River", plain("tx_water", mix(DEEP, MINT, 0.18), 14, "h", step=5, line_c=mix(DEEP, MINT, 0.4)),
              emit_color=mix(DEEP, MINT, 0.3), emit=0.25, rough=0.15)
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
    """Flat screen whose -Y side faces outward at angle a (texture spans the face)."""
    b.box(x, y, z, w, depth, h, a, m, top=M_frame, us=w, vs=h)

def decorate(b, x, y, a, w, d, h, screens=1, blade=0.5, roof=0.3, stack=0.0, z_min=4.0):
    """Hang Shibuya-style ads on a w x d x h box at (x, y) rotated by a."""
    faces = [(0, -d / 2, a, w), (w / 2, 0, a + math.pi / 2, d), (-w / 2, 0, a - math.pi / 2, d), (0, d / 2, a + math.pi, w)]
    for _ in range(screens):
        du, dv, fa, fw = faces[0] if R.random() < 0.6 else faces[R.integers(1, 4)]
        kind = R.choice(["wide", "wide", "square"])
        sw = min(fw * R.uniform(0.5, 0.85), 24); sh = sw * (0.5 if kind == "wide" else 1.0)
        if h - sh - 1 < z_min: continue
        z = R.uniform(z_min, h - sh - 1)
        off = R.uniform(-(fw - sw) / 2, (fw - sw) / 2)
        px, py = rot(x, y, a, du, dv); px, py = rot(px, py, fa, off, -0.2)
        panel(b, px, py, z, fa, sw, sh, pick(kind))
    if R.random() < blade:     # vertical blade sign sticking out at a front corner
        side = R.choice([-1, 1]); bh = min(h - 4, R.uniform(8, 18))
        if bh > 4:
            bx, by = rot(x, y, a, side * (w / 2 - 0.8), -d / 2 - 1.0)
            panel(b, bx, by, R.uniform(3.5, max(3.6, h - bh - 1)), a + math.pi / 2, 2.0, bh, pick("tall"), depth=0.4)
    if R.random() < roof:      # rooftop billboard on legs
        bw = min(w * 0.9, 20); bh = bw * 0.5
        rx, ry = rot(x, y, a, 0, -d / 2 + 1.5)
        for k in (-1, 1):
            lx, ly = rot(rx, ry, a, k * bw * 0.35, 0.6); b.box(lx, ly, h, 0.4, 0.4, 2.0, a, M_frame)
        panel(b, rx, ry, h + 2.0, a, bw, bh, pick("wide"))
    if R.random() < stack:     # Shibuya corner stack of screens
        cx, cy = rot(x, y, a, -w / 2 - 0.3, -d / 2 - 0.3)
        z = z_min
        for k in range(int(R.integers(3, 6))):
            kind = R.choice(["wide", "square"]); sw = R.uniform(7, 14); sh = sw * (0.5 if kind == "wide" else 1.0)
            if z + sh > h + 6: break
            panel(b, cx + 0.0, cy, z, a - math.pi / 4, sw, sh, pick(kind), depth=0.5)
            z += sh + 0.6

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

    def cyl(self, x, y, z0, r, h, m, segs=8, r_top=None, cap=True, us=None, vs=None, top_m=None):
        r_top = r if r_top is None else r_top
        us = us or 2 * math.pi * r; vs = vs or h
        ring = lambda rr, z: [(x + rr * math.cos(2 * math.pi * i / segs), y + rr * math.sin(2 * math.pi * i / segs), z) for i in range(segs)]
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
def lots(poly, ang_deg, lw, ld, street, inset=5.0, excl=(), jitter=0.0, river_clear=RIVER_W / 2 + 6):
    a = math.radians(ang_deg); ca, sa = math.cos(a), math.sin(a)
    cx, cy = centroid(poly)
    loc = [((x - cx) * ca + (y - cy) * sa, -(x - cx) * sa + (y - cy) * ca) for x, y in poly]
    u0, u1 = min(p[0] for p in loc), max(p[0] for p in loc)
    v0, v1 = min(p[1] for p in loc), max(p[1] for p in loc)
    out = []
    su, sv = lw + street, ld + street
    for u in np.arange(u0 + su / 2, u1, su):
        for v in np.arange(v0 + sv / 2, v1, sv):
            uu, vv = u + (R.random() - 0.5) * jitter, v + (R.random() - 0.5) * jitter
            x, y = cx + uu * ca - vv * sa, cy + uu * sa + vv * ca
            cs = [(x + du * ca - dv * sa, y + du * sa + dv * ca) for du in (-lw / 2, lw / 2) for dv in (-ld / 2, ld / 2)]
            if not all(pip(c, poly) and dedge(c, poly) > inset for c in cs + [(x, y)]):
                continue
            if min(river_d(c) for c in cs + [(x, y)]) < river_clear:
                continue
            if any(math.hypot(x - ex, y - ey) < er + math.hypot(lw, ld) / 2 for ex, ey, er in excl):
                continue
            out.append((x, y, a))
    return out

def rot(x, y, a, du, dv):
    return (x + du * math.cos(a) - dv * math.sin(a), y + du * math.sin(a) + dv * math.cos(a))

def tree_pine(b, x, y, z, s=1.0):
    b.cyl(x, y, z, 0.25 * s, 1.5 * s, M_bark, segs=4)
    b.cyl(x, y, z + 1.2 * s, 2.0 * s, 4.0 * s, M_pine, segs=5, r_top=0, us=4, vs=4)
    b.cyl(x, y, z + 3.4 * s, 1.4 * s, 3.4 * s, M_pine, segs=5, r_top=0, us=4, vs=4)

def tree_round(b, x, y, z, s=1.0):
    b.cyl(x, y, z, 0.2 * s, 2.2 * s, M_bark, segs=4)
    b.sphere(x, y, z + 3.4 * s, 1.8 * s, M_leaf, segs=6, rings=3, scale=(1, 1, 0.85))

def lamp(b, x, y, m=None, h=5.0):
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

# =====================================================================================
# TRADE CENTER: old money, Victorian blocks, pedestrian streets, central square
# =====================================================================================
def build_trade_center():
    name = "trade_center"; c = zone_coll(name); ground(name, c, M_paving)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    stone = [fac_mat("TC_FacadeCream", mix((236, 224, 205), LAV, 0.25), (40, 34, 58), [WARM, mix(WARM, PINK, 0.3)],
                     p_lit=0.45, win=(5, 2, 11, 13), arch=True, band=mix((236, 224, 205), DEEP, 0.3), cell=16),
             fac_mat("TC_FacadeLav", mix(LAV, (240, 230, 235), 0.35), (40, 34, 58), [WARM, MINT],
                     p_lit=0.4, win=(5, 2, 11, 13), arch=True, band=mix(LAV, DEEP, 0.4))]
    shop_c, shop_e = facade("TC_Shopfront", (60, 50, 72), (30, 26, 44), [WARM, mix(WARM, (255, 255, 255), 0.3)],
                            p_lit=0.85, win=(2, 3, 14, 15), floors=1, noise=10)
    shop = mat("TC_Shopfront", shop_c, emit_img=shop_e, emit=1.8)
    slate = mat("TC_Slate", plain("tx_slate", mix(DEEP, (50, 60, 70), 0.5), 16, "h", step=4))
    patina = mat("TC_Patina", plain("tx_patina", mix(MINT, (90, 120, 110), 0.45), 22))
    cornice = mat("TC_Cornice", plain("tx_cornice", mix((236, 224, 205), LAV, 0.45), 12, "v", step=4))
    sq = W(*TC_SQUARE); lm = W(*LANDMARK)
    FH = 3.6
    for (x, y, a) in lots(POLY[name], -36.6, 30, 22, 7, inset=4, excl=[(sq[0], sq[1], 34), (lm[0], lm[1], 26)]):
        fl = int(R.integers(4, 6)); m = stone[R.integers(2)]
        for half in (-1, 1):   # two narrow houses per lot so the street wall varies
            hx, hy = rot(x, y, a, half * 7.5, 0)
            f = fl - (R.random() < 0.3)
            b.box(hx, hy, 0, 15, 22, 4.5, a, shop, top=False, us=12, vs=4.5)
            b.box(hx, hy, 4.5, 15, 22, f * FH, a, m, top=False, us=12, vs=4 * FH, u0=R.integers(4) / 4)
            zt = 4.5 + f * FH
            b.box(hx, hy, zt, 15.8, 22.8, 0.6, a, cornice, us=2, vs=0.6)
            b.box(hx, hy, zt + 0.6, 15, 22, 3.6, a, slate, inset=2.6, us=4, vs=4)
            if R.random() < 0.15:   # corner dome
                dx, dy = rot(hx, hy, a, half * 5.5, -8)
                b.cyl(dx, dy, zt + 0.6, 2.6, 3.0, cornice, segs=8)
                b.sphere(dx, dy, zt + 3.6, 2.8, patina, segs=8, rings=3, hemi=True, scale=(1, 1, 1.3))
            if R.random() < 0.5:   # chimneys
                cx_, cy_ = rot(hx, hy, a, R.uniform(-4, 4), R.uniform(-6, 6))
                b.box(cx_, cy_, zt + 2, 0.8, 1.2, 3.4, a, cornice, us=2, vs=2)
        decorate(b, x, y, a, 30, 22, 4.5 + fl * FH, screens=int(R.random() < 0.3), blade=0.35, roof=0.0, z_min=5.0)
        for k in (-1, 1):
            lx, ly = rot(x, y, a, k * 12, -15.5); lamp(p, lx, ly)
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
    hall = fac_mat("TC_HallFacade", mix((236, 224, 205), LAV, 0.15), (40, 34, 58), [WARM], p_lit=0.7,
                   win=(5, 1, 11, 14), arch=True, floors=2, band=mix(LAV, DEEP, 0.3))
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
    b.box(px_, py_, 12.2, 30, 4, 2.0, a, cornice, inset=0, us=2, vs=2)
    b.finish(c); p.finish(c)

# =====================================================================================
# LIL SAPPORO: calm middle class, ~5 floors, Odori-style park boulevard + TV tower
# =====================================================================================
def build_lil_sapporo():
    name = "lil_sapporo"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    facs = [fac_mat("LS_FacadeWhite", (226, 226, 236), (44, 46, 66), [WARM, (240, 240, 255)], p_lit=0.4, band=(190, 190, 205)),
            fac_mat("LS_FacadeMint", mix(MINT, (230, 240, 240), 0.5), (40, 50, 70), [WARM, MINT], p_lit=0.35, win=(2, 4, 14, 12)),
            fac_mat("LS_FacadeLav", mix(LAV, (235, 230, 240), 0.45), (44, 40, 66), [WARM, PINK], p_lit=0.35),
            fac_mat("LS_FacadeBrick", mix((170, 110, 110), DEEP, 0.25), (40, 34, 50), [WARM], p_lit=0.4, win=(4, 3, 12, 11))]
    signm = [M_neon["pink"], M_neon["mint"], M_neon["warm"]]
    P = POLY[name]
    s0 = ((P[0][0] + P[3][0]) / 2, (P[0][1] + P[3][1]) / 2); s1 = ((P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2)
    ang = math.atan2(s1[1] - s0[1], s1[0] - s0[0]); L = math.dist(s0, s1)
    park = [(s0[0] + (s1[0] - s0[0]) * t, s0[1] + (s1[1] - s0[1]) * t, 2) for t in np.linspace(0, 1, 60)]
    for (x, y, a) in lots(P, -36.6, 24, 20, 7, inset=4, excl=park):
        fl = int(R.choice([4, 5, 5, 5, 6])); m = facs[R.integers(len(facs))]
        b.box(x, y, 0, 22, 18, fl * 3, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
        if R.random() < 0.6:
            rx, ry = rot(x, y, a, R.uniform(-6, 6), R.uniform(-4, 4))
            b.box(rx, ry, fl * 3, 4, 3, 2.4, a, m, top=M_roof, us=12, vs=12)
        if R.random() < 0.35:   # shop sign on the street side
            sx, sy = rot(x, y, a, R.uniform(-6, 6), -9.2)
            b.box(sx, sy, 3.2, 5, 0.3, 1.0, a, signm[R.integers(3)])
        decorate(b, x, y, a, 22, 18, fl * 3, screens=int(R.random() < 0.45), blade=0.4, roof=0.15)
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
    rw = np.zeros((32, 8, 3)); rw[:] = (230, 230, 240); rw[:16] = mix(PINK, (220, 40, 60), 0.6)
    rw[:, ::4] = (40, 34, 50); rw[::4] = (40, 34, 50)
    M_tv = mat("LS_TVTower", to_image("tx_tvtower", u8(rw)))
    for i, (r1, r2, h) in enumerate([(7, 4.5, 30), (4.5, 3.0, 30), (3.0, 1.6, 25)]):
        b.cyl(tx, ty, sum([30, 30, 25][:i]), r1, h, M_tv, segs=4, r_top=r2, us=8, vs=10)
    b.box(tx, ty, 55, 9, 9, 4, ang + 0.785, fac_mat("LS_TVDeck", (60, 56, 80), (30, 30, 50), [WARM, MINT], p_lit=0.9, floors=1, bays=2), top=M_roof, us=6, vs=4)
    b.cyl(tx, ty, 85, 0.5, 18, M_metal, segs=4, r_top=0.1)
    b.box(tx, ty, 103, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    b.finish(c); p.finish(c)

# =====================================================================================
# BULLSHIT: ghetto, identical 9-floor grey panel slabs + power plant chimneys
# =====================================================================================
def build_bullshit():
    name = "bullshit"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    panel = fac_mat("BS_Panel", (128, 128, 138), (30, 30, 42), [WARM, mix(WARM, MINT, 0.3), (240, 240, 230)],
                    p_lit=0.3, win=(4, 4, 12, 11), balcony=(104, 104, 116), band=(110, 110, 120), noise=24, emit=1.2)
    chim = np.zeros((32, 8, 3)); chim[:] = (120, 118, 128); chim[::8] = (90, 88, 100)
    M_chim = mat("BS_Chimney", to_image("tx_bs_chimney", u8(chim + (R.random((32, 8, 1)) - 0.5) * 20)))
    ch = [W(95, 300), W(150, 340)]
    for (x, y, a) in lots(POLY[name], -36.6, 38, 13, 10, inset=4, excl=[(cx, cy, 14) for cx, cy in ch]):
        b.box(x, y, 0, 36, 12, 9 * 2.8, a, panel, top=M_roof, us=12, vs=4 * 2.8, u0=R.integers(4) / 4)
        for k in (-1, 1):
            ex, ey = rot(x, y, a, k * 9, 0); b.box(ex, ey, 25.2, 3, 4, 2.2, a, panel, top=M_roof)
        dx, dy = rot(x, y, a, R.uniform(-12, 12), -6.6)
        b.box(dx, dy, 0, 2, 1.2, 2.6, a, M_neon["warm"])   # lit entrance
        decorate(b, x, y, a, 36, 12, 25.2, screens=0, blade=0.0, roof=0.12)
    for (x, y) in ch:
        b.cyl(x, y, 0, 5.5, 85, M_chim, segs=8, r_top=3.4, us=8, vs=20)
        b.box(x, y, 85, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    b.finish(c); p.finish(c)

# =====================================================================================
# STRANGE: nobody lives here, ruined block + broken playground
# =====================================================================================
def build_strange():
    name = "strange"; c = zone_coll(name); ground(name, c, M_grass)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    ruin = fac_mat("ST_Ruin", (104, 98, 104), (18, 16, 24), [(60, 56, 70)], p_lit=0.0, win=(3, 3, 13, 12), balcony=(84, 80, 88), noise=40)
    rubble = mat("ST_Rubble", plain("tx_rubble", (110, 104, 108), 50))
    asph = mat("ST_CrackedAsphalt", plain("tx_cracked", ASPHALT, 30, "hv", step=11, line_c=GRASS))
    rust = mat("ST_RustRed", plain("tx_rustred", mix(PINK, (200, 40, 40), 0.7), 50, speck=((90, 80, 90), 0.15)))
    glass = mat("ST_Glass", color=MINT, emit_color=MINT, emit=0.4, rough=0.1)
    P = POLY[name]
    pg = W(420, 70)
    for (x, y, a) in lots(P, 0, 42, 14, 16, inset=4, excl=[(pg[0], pg[1], 24)]):
        for k in range(14):   # broken slab: bays of random height
            bx, by = rot(x, y, a, -19.5 + k * 3, 0)
            fl = int(R.choice([0, 2, 3, 4, 5, 5, 5])) if 0 < k < 13 else 5
            if fl:
                b.box(bx, by, 0, 3.0, 12, fl * 3, a, ruin, top=rubble, us=12, vs=12, u0=k / 4)
        for _ in range(12):
            rx, ry = rot(x, y, a, R.uniform(-22, 22), R.uniform(-14, 14))
            s = R.uniform(0.5, 2.2); p.box(rx, ry, 0, s, s * 0.8, s * 0.5, R.uniform(0, 3), rubble)
    x, y = pg
    p.cyl(x, y, 0, 26, 0.08, asph, segs=12, us=8, vs=8)
    # red climbing frame (starnge.jpg)
    for i in range(4):
        x0 = x - 6 + i * 2
        p.tube((x0, y - 2, 0), (x0, y - 2, 2.4), 0.12, rust); p.tube((x0, y - 2, 2.4), (x0, y + 1, 2.4), 0.12, rust)
        p.tube((x0, y + 1, 2.4), (x0, y + 1, 0.4 if i == 2 else 0), 0.12, rust)
    p.tube((x - 6, y - 2, 1.2), (x, y - 2, 1.2), 0.08, rust); p.tube((x - 6, y + 1, 1.6), (x - 2, y + 1, 1.0), 0.08, rust)
    # play tower with roof + slide (strange_2.jpg)
    tx, ty = x + 6, y + 5
    for dx in (-1.5, 1.5):
        for dy in (-1.5, 1.5):
            p.box(tx + dx, ty + dy, 0, 0.25, 0.25, 4.0, 0, rust)
    p.box(tx, ty, 1.8, 3.4, 3.4, 0.2, 0, M_metal)
    p.box(tx, ty, 4.0, 4.4, 4.4, 1.4, 0, mat("ST_RoofTeal", color=mix(MINT, DEEP, 0.5)), inset=2.1)
    p.face([(tx + 1.7, ty - 0.6, 1.9), (tx + 1.7, ty + 0.6, 1.9), (tx + 6.5, ty + 0.6, 0.2), (tx + 6.5, ty - 0.6, 0.2)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], M_metal)
    # broken swing: one chain left, seat on the ground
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
# NATURE: forest bands rising into a mountain (bottom-left), deck on the peak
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
    # trees: light forest band sparse, dense band thick, mountain thinning out
    for _ in range(4200):
        x, y = R.uniform(min(xs), max(xs)), R.uniform(min(ys), max(ys))
        if not pip((x, y), P) or dedge((x, y), P) < 3: continue
        s = sd((x, y), A0); h = height(x, y)
        keep = 0.35 if s < 0 else 0.9 if s < S1 else max(0.0, 0.8 - h / 120)
        if R.random() > keep or river_d((x, y)) < 10: continue
        tree_pine(p, x, y, h - 0.3, R.uniform(0.8, 1.6))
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
# NEW OTSO: huge arena where every subculture meets (new_otso.jpg)
# =====================================================================================
def build_new_otso():
    name = "new_otso"; c = zone_coll(name); ground(name, c, M_paving)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    P = POLY[name]
    ax, ay = W(1140, 300)
    tower = fac_mat("NO_Tower", (54, 48, 70), (24, 22, 36), [WARM, PINK, mix(WARM, LAV, 0.4)], p_lit=0.3, win=(3, 2, 13, 14), noise=14)
    dome = mat("NO_Dome", plain("tx_nodome", (40, 36, 54), 12, "hv", step=6, line_c=mix(DEEP, PINK, 0.35)), rough=0.3, metal=0.3)
    crown = [M_neon["pink"], M_neon["mint"], M_neon["lav"], M_neon["warm"]]
    for (x, y, a) in lots(P, 0, 24, 24, 10, excl=[(ax, ay, 82)], inset=5):
        fl = int(R.integers(12, 40)); h = fl * 3.2
        b.box(x, y, 0, 22, 22, h, a, tower, top=M_roof, us=12, vs=12.8, u0=R.integers(4) / 4)
        if R.random() < 0.6:
            b.box(x, y, h, 16, 16, R.uniform(6, 20), a, tower, top=M_roof, inset=R.choice([0, 3, 7]), us=12, vs=12.8)
        b.box(x, y, h, 22.4, 22.4, 0.4, a, crown[R.integers(4)], top=False)
        decorate(b, x, y, a, 22, 22, h, screens=int(R.integers(1, 4)), blade=0.6, roof=0.35, stack=0.3)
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
    cols = [PINK, MINT, LAV, mix(PINK, DEEP, 0.4)]
    for i in range(16):   # banner poles around the plaza: one colour per community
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
    GOLD = mix(PINK, (255, 200, 120), 0.65)
    villa = fac_mat("WH_Villa", (220, 214, 222), (20, 20, 32), [GOLD, WARM], p_lit=0.6, win=(1, 3, 15, 14), noise=8)
    glass = fac_mat("WH_TowerGlass", (24, 20, 34), (18, 16, 28), [GOLD], p_lit=0.25, win=(1, 1, 15, 15), noise=6, band=mix(GOLD, DEEP, 0.5))
    wallm = mat("WH_Wall", plain("tx_whwall", (46, 40, 56), 10, "h", step=8, line_c=mix(GOLD, DEEP, 0.4)))
    pool = mat("WH_Pool", color=MINT, emit_color=MINT, emit=1.2, rough=0.1)
    gold = mat("WH_Gold", color=GOLD, emit_color=GOLD, emit=0.6, rough=0.3, metal=0.8)
    L = lots(P, 0, 34, 34, 10, inset=8)
    towers = set(R.choice(len(L), 2, replace=False)) if len(L) > 2 else set()
    for i, (x, y, a) in enumerate(L):
        if i in towers:
            h = R.uniform(110, 140)
            b.box(x, y, 0, 24, 24, h, a, glass, top=M_roof, us=12, vs=12)
            b.box(x, y, h, 18, 18, 14, a, glass, top=gold, inset=6, us=12, vs=12)
            b.cyl(x, y, h + 14, 0.4, 16, gold, segs=4, r_top=0.05)
            decorate(b, x, y, a, 24, 24, h, screens=1, blade=0.0, roof=0.0, z_min=60)
            continue
        b.box(x, y, 0, 18, 14, 4, a, villa, top=M_roof, us=12, vs=12)
        ux, uy = rot(x, y, a, 3, 2); b.box(ux, uy, 4, 14, 12, 3.6, a, villa, top=M_roof, us=12, vs=12)
        b.box(ux, uy, 7.6, 16, 14, 0.3, a, gold)
        px_, py_ = rot(x, y, a, -6, -11); p.box(px_, py_, 0, 12, 5, 0.12, a, pool)
        for (du, dv, w, d) in [(0, -16.5, 34, 0.5), (0, 16.5, 34, 0.5), (-16.5, 0, 0.5, 34), (16.5, 0, 0.5, 34)]:
            if du == 0 and dv < 0:   # gate gap
                for s in (-1, 1):
                    wx, wy = rot(x, y, a, s * 10.5, dv); p.box(wx, wy, 0, 13, d, 2.4, a, wallm, us=8, vs=8)
                continue
            wx, wy = rot(x, y, a, du, dv); p.box(wx, wy, 0, w, d, 2.4, a, wallm, us=8, vs=8)
    # district wall with one gate facing new otso
    gate = W(1507, 160)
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
# KITAYGOROD: alt chinatown, tall dense tech towers, life on neon streets
# =====================================================================================
def build_kitaygorod():
    name = "kitaygorod"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    facs = [fac_mat("KG_TowerDark", (36, 32, 48), (20, 18, 30), [MINT, PINK, LAV, WARM], p_lit=0.45, win=(1, 3, 15, 13), noise=10),
            fac_mat("KG_TowerConcrete", (86, 82, 96), (24, 22, 34), [WARM, MINT], p_lit=0.4, win=(3, 3, 13, 12), noise=20),
            fac_mat("KG_TowerGlass", mix(DEEP, MINT, 0.25), (20, 30, 40), [MINT, (230, 250, 250)], p_lit=0.35, win=(0, 1, 16, 15), noise=6)]
    neon = [M_neon["pink"], M_neon["mint"], M_neon["lav"], M_neon["warm"]]
    shop_c, shop_e = facade("KG_Street", (40, 34, 50), (24, 20, 34), [PINK, MINT, LAV, WARM], p_lit=0.9, win=(1, 3, 15, 15), floors=1, noise=10)
    street = mat("KG_Street", shop_c, emit_img=shop_e, emit=2.2)
    for (x, y, a) in lots(POLY[name], 0, 17, 17, 6, inset=4, jitter=2):
        h = R.uniform(30, 105)
        b.box(x, y, 0, 15, 15, 5, a, street, top=False, us=12, vs=5)
        b.box(x, y, 5, 15, 15, h, a, facs[R.integers(3)], top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
        if R.random() < 0.5:
            b.box(x, y, h + 5, 9, 9, R.uniform(4, 14), a, facs[R.integers(3)], top=M_roof, us=12, vs=12)
        decorate(b, x, y, a, 15, 15, h + 5, screens=int(R.integers(2, 5)), blade=0.9, roof=0.4, stack=0.5, z_min=5.5)
        if R.random() < 0.12:   # ad-hologram floating over the crossing
            hx, hy = rot(x, y, a, 11.5, -11.5)
            hologram(p, hx, hy, 16, R.uniform(10, 16), ["idol", "fox", "koi"][R.integers(3)], a=R.uniform(0, 3))
        for k in range(3):   # lantern strings across the street
            lx, ly = rot(x, y, a, -6 + k * 6, -11)
            p.sphere(lx, ly, 6.5, 0.4, M_neon["pink"] if k % 2 else M_neon["warm"], segs=6, rings=3)
    zebra = mat("ZebraWhite", color=(225, 225, 225))
    for (x, y, a) in lots(POLY[name], 0, 17, 17, 6, inset=4)[::5]:   # crossings at some street corners
        cx, cy = x + 11.5, y - 11.5
        for k in range(-2, 3):
            p.box(cx + k * 1.2, cy - 6.5, 0.02, 0.6, 3.0, 0.02, 0, zebra)
            p.box(cx - 6.5, cy + k * 1.2, 0.02, 3.0, 0.6, 0.02, 0, zebra)
        for k in range(-4, 5):   # diagonal scramble
            p.box(cx + k * 0.9, cy + k * 0.9, 0.02, 0.5, 2.4, 0.02, math.pi / 4, zebra)
    b.finish(c); p.finish(c)

# =====================================================================================
# FURRY TYPE SHI: bright, tall, moderately expensive, convention park with the bean
# =====================================================================================
def build_furry():
    name = "furry_type_shi"; c = zone_coll(name); ground(name, c, M_paving)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    facs = [fac_mat("FU_Pink", mix(PINK, (255, 235, 245), 0.55), (60, 40, 80), [WARM, (255, 255, 255)], p_lit=0.55, win=(2, 3, 14, 13), band=mix(PINK, (255, 255, 255), 0.3)),
            fac_mat("FU_Mint", mix(MINT, (240, 255, 250), 0.4), (40, 60, 80), [WARM, PINK], p_lit=0.55, win=(2, 2, 14, 14)),
            fac_mat("FU_Lav", mix(LAV, (250, 245, 255), 0.4), (50, 40, 80), [MINT, WARM], p_lit=0.5, win=(3, 2, 13, 14), band=mix(LAV, DEEP, 0.3)),
            fac_mat("FU_Glass", mix(LAV, MINT, 0.5), (60, 80, 100), [(255, 255, 255), MINT], p_lit=0.4, win=(0, 1, 16, 15), noise=8)]
    pk = W(1720, 920)
    for (x, y, a) in lots(POLY[name], -34.9, 26, 26, 9, inset=4, excl=[(pk[0], pk[1], 52)]):
        fl = int(R.integers(12, 30)); h = fl * 3.2; m = facs[R.integers(len(facs))]
        b.box(x, y, 0, 22, 22, h, a, m, top=M_roof, us=12, vs=12.8, u0=R.integers(4) / 4)
        top = R.integers(3)
        if top == 0: b.box(x, y, h, 14, 14, R.uniform(8, 20), a, m, top=M_roof, us=12, vs=12.8)
        elif top == 1: b.cyl(x, y, h, 9, R.uniform(4, 10), m, segs=10, us=12, vs=12.8, top_m=M_roof)
        b.box(x, y, h + 0.1, 3, 3, 3, a, M_neon[["pink", "mint", "lav"][R.integers(3)]])
        decorate(b, x, y, a, 22, 22, h, screens=int(R.integers(1, 3)), blade=0.3, roof=0.3, stack=0.2)
    # convention park: lawn, path ring, the bean, a stage and tents (furry_type_shi.jpg)
    x, y = pk
    p.cyl(x, y, 0, 50, 0.15, M_grass, segs=24, us=8, vs=8)
    p.cyl(x, y, 0.15, 30, 0.05, M_paving, segs=24, us=8, vs=8)
    chrome = mat("FU_Chrome", color=(200, 196, 220), rough=0.05, metal=1.0)
    p.sphere(x, y, 3.0, 7.0, chrome, segs=16, rings=6, scale=(1.5, 1.0, 0.65))
    hologram(p, x - 22, y + 18, 3, 22, "fox", a=0.8)   # convention mascot hologram
    sx, sy = x + 20, y - 22
    p.box(sx, sy, 0, 16, 9, 1.4, 0.6, M_paving)
    bx, by = rot(sx, sy, 0.6, 0, 4.2); p.box(bx, by, 1.4, 16, 0.3, 7, 0.6, M_neon["pink"])
    tents = [mat("FU_TentPink", plain("tx_tentp", PINK, 10, "v", step=4, line_c=(255, 230, 245))),
             mat("FU_TentMint", plain("tx_tentm", MINT, 10, "v", step=4, line_c=(240, 255, 250)))]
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
    hall = fac_mat("RB_Hall", (96, 92, 104), (30, 28, 40), [WARM, mix(WARM, MINT, 0.5)], p_lit=0.5, win=(1, 3, 15, 8), noise=18, band=(76, 72, 86))
    corr = mat("RB_Corrugated", plain("tx_corr", (110, 108, 120), 14, "v", step=2))
    tank = mat("RB_Tank", plain("tx_tank", (170, 168, 180), 14, "h", step=8))
    st = np.zeros((32, 8, 3)); st[:] = (232, 232, 238); st[0:4] = st[8:12] = mix(PINK, (220, 40, 60), 0.6)
    stack = mat("RB_Stack", to_image("tx_rb_stack", u8(st)))
    SOD = mix(WARM, (255, 170, 80), 0.5); sod = mat("RB_Sodium", color=SOD, emit_color=SOD, emit=4.0)
    for (x, y, a) in lots(POLY[name], -34.9, 44, 32, 10, inset=4):
        kind = R.choice(["hall", "hall", "tanks", "stack"])
        if kind == "hall":
            hh = R.uniform(8, 14)
            b.box(x, y, 0, 40, 28, hh, a, hall, top=False, us=12, vs=hh)
            decorate(b, x, y, a, 40, 28, hh + 3.5, screens=0, blade=0.0, roof=0.2)
            for k in range(5):   # sawtooth roof
                ux, uy = rot(x, y, a, -16 + k * 8, 0)
                b.box(ux, uy, hh, 8, 28, 3.5, a, corr, inset=0, us=4, vs=4, top=M_roof)
                b.face([rot(ux, uy, a, 4, -14) + (hh,), rot(ux, uy, a, 4, 14) + (hh,), rot(ux, uy, a, 4, 14) + (hh + 3.5,), rot(ux, uy, a, 4, -14) + (hh + 3.5,)],
                       [(0, 0), (1, 0), (1, 1), (0, 1)], M_neon["warm"])
        elif kind == "tanks":
            for du in (-11, 11):
                for dv in (-7, 7):
                    if R.random() < 0.8:
                        tx, ty = rot(x, y, a, du, dv); r = R.uniform(4, 6.5)
                        b.cyl(tx, ty, 0, r, R.uniform(8, 16), tank, segs=10, us=8, vs=8)
            p.tube((*rot(x, y, a, -20, -14), 5), (*rot(x, y, a, 20, -14), 5), 0.6, M_metal)
        else:
            b.box(x, y, 0, 24, 18, 18, a, hall, top=M_roof, us=12, vs=18)
            for k in (-1, 1):
                sx, sy = rot(x, y, a, k * 8, 12)
                b.cyl(sx, sy, 0, 2.6, R.uniform(45, 70), stack, segs=8, r_top=1.8, us=6, vs=18)
            for i in range(6):   # refinery lattice of lights (rabotyagi.jpg)
                lx, ly = rot(x, y, a, R.uniform(-12, 12), R.uniform(-9, 9))
                p.box(lx, ly, 18 + R.uniform(0, 8), 0.4, 0.4, 0.4, 0, sod)
        # pipe rack along the street + sodium lamps
        r0 = rot(x, y, a, -22, -20); r1 = rot(x, y, a, 22, -20)
        for t in (0.0, 0.5, 1.0):
            px_, py_ = r0[0] + (r1[0] - r0[0]) * t, r0[1] + (r1[1] - r0[1]) * t
            p.box(px_, py_, 0, 0.4, 0.4, 6, a, M_metal, us=1, vs=1)
        p.tube((*r0, 6), (*r1, 6), 0.5, M_metal); p.tube((*rot(*r0, a, 0, 0.9), 6), (*rot(*r1, a, 0, 0.9), 6), 0.35, tank)
        lamp(p, *rot(x, y, a, 0, -18.5), sod, h=7)
    b.finish(c); p.finish(c)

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
        z = 0.04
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

# dark backdrop ground so the map edge doesn't float
bg = MB("Ground_Outskirts")
x0, y0 = W(-200, -150); x1, y1 = W(2200, 1500)
bg.face([(x0, y1, -0.05), (x1, y1, -0.05), (x1, y0, -0.05), (x0, y0, -0.05)],
        [(x0 / 8, y1 / 8), (x1 / 8, y1 / 8), (x1 / 8, y0 / 8), (x0 / 8, y0 / 8)], M_grass)
bg.finish(ROOT_COLL)

# night world + moon light for previews (Godot uses its own environment)
world = bpy.data.worlds.new("Night"); world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = lin(mix(DEEP, (10, 8, 20), 0.5))
world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
bpy.context.scene.world = world
sun = bpy.data.lights.new("Moon", "SUN"); sun.energy = 2.5; sun.color = lin(mix(LAV, (255, 255, 255), 0.4))[:3]
so = bpy.data.objects.new("Moon", sun); so.rotation_euler = (math.radians(50), 0, math.radians(30))
bpy.context.scene.collection.objects.link(so)

if __name__ == "__main__" and not os.environ.get("CITY_NO_SAVE"):
    os.makedirs(OUT, exist_ok=True); os.makedirs(SRC, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "city_map.blend"))
    export_glb(os.path.join(OUT, "city_map.glb"))
tris = sum(sum(len(p.vertices) - 2 for p in o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
print("objects:", len([o for o in bpy.data.objects if o.type == 'MESH']), "tris:", tris, "materials:", len(bpy.data.materials))
