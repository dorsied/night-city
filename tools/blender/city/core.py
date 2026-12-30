"""Shared core for the Chiro Moon city map (bpy module or Blender).

Holds the map geometry (ZONES, river, bridges, W() map->metres), materials,
ad/hologram textures, the MB mesh builder and the street network
(split_blocks/lay_out/street_ad/...). Each district lives in
tools/blender/city/districts/<name>.py and only defines build().
Run districts through tools/blender/build_city.py.

Shared-core rules (pear 2026-12-19): calm realistic colours with the palette
only as accents; no per-window detail, light comes from billboards, screens,
blade signs and ad-holograms, and only on main streets (rank <= 1); unique
neighbours, non-grid streets; no trees in nature for now; no heavy PBR/light
pass. Ground layers keep separate heights so nothing flickers at distance:
zone ground 0, sidewalks 0.15, playground 0.25, river 0.3, plazas/parks/pools
0.35, paths 0.45, moat 0.55, outskirts backdrop -0.5.
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import bpy
import numpy as np
from common import PAL, mix, to_image, srgb_to_lin, reset, export_glb
from city import kit

reset()
R = np.random.default_rng(23)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
OUT = os.path.join(ROOT, "assets", "models", "city")
SRC = os.path.join(ROOT, "assets", "models", "source")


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

kit.MAT = mat

def u8(a):
    return np.clip(a, 0, 255).astype(np.uint8)

# Godot wall texture set for each facade, by material-name pattern (first match).
WALL_SETS = [("RB_Brick", "brick"), ("KG_", "brick"), ("BS_", "concrete_panels"), ("_Office", "concrete_panels"),
             ("RB_", "concrete_wall"), ("NO_", "concrete_wall"), ("ST_", "concrete_wall"), ("WH_Tower", "concrete_wall")]
RIBBON = ("_Office", "WH_Tower", "TVBase")

def kit_spec(name, wall, glass, arch=False, band=None, floors=4, bays=4, **_):
    ws = next((s for p, s in WALL_SETS if p in name), "plaster")
    ribbon = any(p in name for p in RIBBON)
    win = (0.3, 0.19, 0.7, 0.81) if arch else ((0.03, 0.3, 0.97, 0.78) if ribbon else (0.3, 0.3, 0.7, 0.8))
    return kit.Spec(wall=tuple(wall), glass=tuple(glass), win=win, ribbon=ribbon, arch=arch,
                    band=tuple(band) if band is not None else None, wall_set=ws, bays=bays, floors=floors,
                    lit=0.12 if ribbon else 0.3)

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
    return kit.register(mat(name, to_image(name, u8(a))), kit_spec(name, wall, glass, arch=arch, band=band, floors=floors, bays=bays))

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
        self.name = name; self.v = []; self.f = []; self.uv = []; self.mi = []; self.mats = []; self.col = []; self.smooth = []

    def face(self, pts, uvs, m, col=None):
        if m not in self.mats: self.mats.append(m)
        base = len(self.v); self.v.extend(pts)
        self.f.append(tuple(range(base, base + len(pts)))); self.uv.append(uvs)
        self.mi.append(self.mats.index(m))
        self.col.append(col or (1.0, 1.0, 1.0, 1.0))

    def box(self, x, y, z0, w, d, h, ang, side, top=None, inset=0.0, us=12.0, vs=12.0, u0=0.0, tile_top=4.0,
            bottom=None):
        """Rotated box (ang radians). inset>0 shrinks the top -> frustum / mansard.
        Side UVs: u = metres along wall / us, v = metres up / vs.
        bottom = material for a downward-facing underside (overhangs, floating
        bays, arcade ceilings); None = open, like before.
        Facade materials with a kit Spec become real walls (tools/blender/city/kit.py)."""
        ca, sa = math.cos(ang), math.sin(ang)
        loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
        def P(lx, ly, z): return (x + lx * ca - ly * sa, y + lx * sa + ly * ca, z)
        if bottom:
            self.face([P(a, b, z0) for a, b in loc[::-1]], [(a / tile_top, b / tile_top) for a, b in loc[::-1]], bottom)
        if side in kit.SPECS and not inset:
            return kit.box(self, x, y, z0, w, d, h, ang, side, top, us, vs, tile_top)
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

    def blob(self, x, y, z, r, m, rng, segs=8, rings=5, squash=0.85):
        """Lumpy smooth-shaded ball (foliage): shared vertices, jittered."""
        if m not in self.mats: self.mats.append(m)
        base = len(self.v); mi = self.mats.index(m)
        self.v.append((x, y, z - r * squash))
        for k in range(1, rings):
            la = -math.pi / 2 + math.pi * k / rings
            for i in range(segs):
                lo = 2 * math.pi * (i + 0.5 * (k % 2)) / segs; q = r * rng.uniform(0.82, 1.15)
                self.v.append((x + q * math.cos(la) * math.cos(lo), y + q * math.cos(la) * math.sin(lo),
                               z + q * squash * math.sin(la)))
        self.v.append((x, y, z + r * squash)); tip = len(self.v) - 1
        at = lambda k, i: base + 1 + (k - 1) * segs + i % segs
        for i in range(segs):
            tris = [(base, at(1, i + 1), at(1, i)), (tip, at(rings - 1, i), at(rings - 1, i + 1))]
            for k in range(1, rings - 1):
                o = k % 2   # rows are staggered by half a step
                tris += [(at(k, i), at(k, i + 1), at(k + 1, i + o)), (at(k + 1, i + o), at(k, i + 1), at(k + 1, i + 1 + o))] if o else \
                        [(at(k, i), at(k, i + 1), at(k + 1, i)), (at(k + 1, i), at(k, i + 1), at(k + 1, i + 1))]
            for t in tris:
                self.smooth.append(len(self.f)); self.f.append(t); self.uv.append([(0, 0), (1, 0), (0.5, 1)])
                self.mi.append(mi); self.col.append((1.0, 1.0, 1.0, 1.0))

    def crown(self, x, y, z, r, m):
        """Tree crown: a few lumps of leaves around a centre. Seeded by its
        place, so it never touches the district's random stream."""
        import zlib
        rng = np.random.default_rng(zlib.crc32(b"%.2f,%.2f,%.2f" % (x, y, z)))
        self.blob(x, y, z + r * 0.2, r * 0.78, m, rng)
        a0 = rng.uniform(0, 6.28)
        for k in range(4):
            a = a0 + k * math.pi / 2 + rng.uniform(-0.4, 0.4)
            q = r * rng.uniform(0.45, 0.62)
            self.blob(x + q * math.cos(a), y + q * math.sin(a), z + r * rng.uniform(-0.3, 0.25), r * rng.uniform(0.45, 0.6), m,
                      rng, segs=7, rings=4)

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
        for i in self.smooth: me.polygons[i].use_smooth = True
        if any(c != (1.0, 1.0, 1.0, 1.0) for c in self.col):
            ca = me.color_attributes.new("Col", 'BYTE_COLOR', 'CORNER')
            ca.data.foreach_set("color", [v for f, c in zip(self.f, self.col) for _ in f for v in c])
        me.validate(); me.update()
        ob = bpy.data.objects.new(self.name, me); coll.objects.link(ob)
        return ob

# --- lots -----------------------------------------------------------------------
def rot(x, y, a, du, dv):
    return (x + du * math.cos(a) - dv * math.sin(a), y + du * math.sin(a) + dv * math.cos(a))

def tree_round(b, x, y, z, s=1.0):
    b.cyl(x, y, z, 0.2 * s, 2.2 * s, M_bark, segs=4)
    b.crown(x, y, z + 3.4 * s, 1.8 * s, M_leaf)

def lamp(b, x, y, m=None, h=5.0):
    """Post-top street lamp: base, slim tapered post, glowing lantern under a cap."""
    b.cyl(x, y, 0, 0.17, 0.7, M_metal, segs=8, r_top=0.12)
    b.cyl(x, y, 0.7, 0.075, h - 0.7, M_metal, segs=6, r_top=0.05, cap=False)
    b.cyl(x, y, h, 0.13, 0.4, m or M_neon["warm"], segs=8, r_top=0.24, cap=False)
    b.cyl(x, y, h - 0.04, 0.16, 0.05, M_metal, segs=8)
    b.cyl(x, y, h + 0.4, 0.34, 0.16, M_metal, segs=8, r_top=0.06)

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

def lay_out(zone, st, excl):
    """Cut the zone into blocks and line every block edge with buildings.
    Returns blocks and frontage slots (x, y, a, w, d, rank) with a facing the street (-y)."""
    P = POLY[zone]
    if sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) < 0:
        P = P[::-1]
    blocks = split_blocks([(q, 0) for q in P], st["block"], st["widths"], st["jitter"])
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

RIVER_PAD = RIVER_W / 2 + 3   # keep lamps and trees out of the water

def street_lamps(p, blocks, m=None, every=24, max_rank=1):
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B)
            for t in np.arange(6, L - 4, every):
                ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
                x, y = A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2
                if river_d((x, y)) < RIVER_PAD: continue   # blocks can span the river
                lamp(p, x, y, m)

def street_trees(p, blocks, every=11, max_rank=2):
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B)
            for t in np.arange(5, L - 4, every):
                ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
                x, y, s = A[0] + ux * t - uy * 1.6, A[1] + uy * t + ux * 1.6, R.uniform(0.8, 1.1)
                if river_d((x, y)) < RIVER_PAD: continue
                tree_round(p, x, y, 0.15, s)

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

SHOP_WALLS = [(150, 142, 130), (124, 118, 120), (166, 152, 132), (132, 138, 144)]   # ground-floor stone

def shop_pool(prefix, cols, n=3, walls=SHOP_WALLS, signs="old"):
    """Shop ground floors. walls = ground-floor stone colours, signs = which
    shop names go on the sign boards (kit.SIGNS)."""
    out = []
    for i in range(n):
        c_, e_ = facade(f"{prefix}_Shop{i}", (46, 42, 50), (30, 28, 36), cols, p_lit=0.8, win=(2, 3, 14, 15), floors=1, noise=10)
        m = mat(f"{prefix}_Shop{i}", c_, emit_img=e_, emit=1.4)
        out.append(kit.register(m, kit.Spec(wall=walls[i % len(walls)], shop=True, signs=signs,
                                          shop_light=tuple(cols[i % len(cols)]))))
    return out

STONE_COLS = [(228, 214, 188), (214, 186, 140), (222, 170, 150), (196, 204, 188), (236, 232, 224), (186, 194, 206), (206, 190, 170), (216, 196, 200)]

def zone_coll_named(n):
    c = bpy.data.collections.new(n); ROOT_COLL.children.link(c); return c

def seed(name):
    """Give every district its own random stream, so editing one district
    never reshuffles another."""
    import zlib
    R.bit_generator.state = np.random.default_rng(zlib.crc32(name.encode())).bit_generator.state

def backdrop():
    """Dark ground under the whole map so the edge doesn't float."""
    bg = MB("Ground_Outskirts")
    x0, y0 = W(-200, -150); x1, y1 = W(2200, 1500)
    bg.face([(x0, y1, -0.5), (x1, y1, -0.5), (x1, y0, -0.5), (x0, y0, -0.5)],
            [(x0 / 8, y1 / 8), (x1 / 8, y1 / 8), (x1 / 8, y0 / 8), (x0 / 8, y0 / 8)], M_grass)
    bg.finish(ROOT_COLL)

def night_world():
    """Night sky + moon light for Blender previews (Godot uses its own environment)."""
    world = bpy.data.worlds.new("Night"); world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = lin(mix(DEEP, (10, 8, 20), 0.5))
    world.node_tree.nodes["Background"].inputs[1].default_value = 1.0
    bpy.context.scene.world = world
    sun = bpy.data.lights.new("Moon", "SUN"); sun.energy = 2.5; sun.color = lin(mix(LAV, (255, 255, 255), 0.4))[:3]
    so = bpy.data.objects.new("Moon", sun); so.rotation_euler = (math.radians(50), 0, math.radians(30))
    bpy.context.scene.collection.objects.link(so)
