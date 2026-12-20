"""Holly: cosplayer from Kitaygorod. Cowboy hat, plaid poncho, revolver, guitar.

Detailed version (anime proportions, ~30k tris), built from code:
lofted body/clothes with edge loops at the joints, sculpted anime head with
a painted face, hair from layered strand clumps, five-finger hands.

Proportions are measured from references/Characters/Holly/Holly_front.jpeg
(see PROPORTIONS below); the build happens in a base layout and `remap()`
moves it to the measured proportions (head size, leg length).

blender --background --python tools/blender/build_holly.py [-- --turnaround]
Writes assets/models/source/holly.blend, assets/models/characters/holly.glb
(rigged with Mika's bone names, A-pose rest, `Idle` animation),
holly_guitar.glb (prop) and, with --turnaround, docs/renders/holly-*.png
(turnaround, face, 3/4 bust, overlay on the front reference).
"""
import os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector, Matrix
from common import reset, to_image, make_mat, mix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "assets", "models")
SRC = os.path.join(OUT, "source")
REF = os.path.join(ROOT, "references", "Characters", "Holly")
TURNAROUND = "--turnaround" in sys.argv

reset()
R = np.random.default_rng(11)
V = Vector
TAU = 2 * math.pi

# Measured on Holly_front.jpeg (756x1344 px; head = skull top to chin = 126 px):
#   height (legs straightened)  1210 px = 9.6 heads      shoulder width   180 px = 1.43 heads
#   hip width                    160 px = 1.27 heads      crotch height    655 px = 0.54 of height
#   neck (chin -> collar)         60 px = 0.48 heads      neck width        45 px = 0.36 heads
#   shoulder -> elbow            182 px = 1.44 heads      elbow -> wrist   166 px = 1.32 heads
#   hand                          60 px = 0.48 heads      boot length     ~105 px = 0.83 heads (foreshortened)
#   hat brim width               277 px = 2.2 heads       hat crown        150 px wide, 85 px tall
PROPORTIONS = dict(height=1.71, head=0.18, heads_tall=9.5)
HEAD_SCALE, HEAD_PIVOT = 0.86, 1.47       # base head 0.21 m -> 0.18 m
LEG_SPLIT, LEG_K = 0.9, 1.06              # legs stretched 6 %, everything above lifted

def remap(p, head=False):
    p = V(p)
    if head: p = V((0, 0, HEAD_PIVOT)) + (p - V((0, 0, HEAD_PIVOT))) * HEAD_SCALE
    p.z = p.z * LEG_K if p.z < LEG_SPLIT else p.z + LEG_SPLIT * (LEG_K - 1)
    return p
REMAP = True

def smooth(a, b, x):
    t = min(max((x - a) / (b - a), 0.0), 1.0)
    return t * t * (3 - 2 * t)

# =============================================================================
# textures (numpy, painted procedurally; row 0 = top of the image)
# =============================================================================
def canvas(w, h, c):
    a = np.zeros((h, w, 3), float); a[:] = c; return a

def blur(a, k):
    if k < 1: return a
    for ax in (0, 1):
        pad = [(k + 1, k) if i == ax else (0, 0) for i in range(a.ndim)]
        c = np.cumsum(np.pad(a, pad, mode='edge'), axis=ax)
        n = a.shape[ax]
        a = (np.take(c, range(2 * k + 1, n + 2 * k + 1), axis=ax) - np.take(c, range(0, n), axis=ax)) / (2 * k + 1)
    return a

def cloud(w, h, s, amt):
    n = R.random((h // s + 2, w // s + 2))
    n = np.kron(n, np.ones((s, s)))[:h, :w]
    return (blur(n[..., None], max(1, s // 2))[..., 0] - 0.5) * amt

def grain(a, amt):
    return a + ((R.random(a.shape[:2]) - 0.5) * amt)[..., None]

def paint(a, mask, c, alpha=1.0):
    m = np.clip(mask * alpha, 0, 1)[..., None]
    a[:] = a * (1 - m) + np.array(c, float) * m

def ell(w, h, cx, cy, rx, ry, soft=1.0):
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2)
    return np.clip((1 - d) * min(rx, ry) / soft, 0, 1)

def tx(name, a): return to_image(name, np.clip(a, 0, 255).astype(np.uint8))

def flat(w, h, c, n=10, s=16, cl=14):
    a = canvas(w, h, c); a += cloud(w, h, s, cl)[..., None]; return grain(a, n)

SKIN = (243, 212, 196); SKIN_SH = (222, 168, 156)
HAIR = (24, 22, 40); HAIR_DK = (12, 10, 22); HAIR_HI = (92, 112, 190)
EYE_D, EYE_L = (34, 78, 40), (156, 212, 112)
LASH = (24, 16, 26)
HAT = (116, 80, 58); BAND = (190, 150, 98)
SHIRT = (44, 112, 76)
PONCHO = (208, 162, 88)
FUR = (244, 238, 224)
PANTS = (64, 44, 36)
BOOT = (128, 80, 48)
LEATHER = (112, 70, 42)
WOOD = (96, 58, 36)

# --- face: planar front projection, x in [-0.08, 0.08], z in [1.465, 1.705] (base layout) ---
FW, FH = 512, 768
FX0, FZ1, FS = -0.08, 1.705, 3200.0
def fpx(x, z): return (x - FX0) * FS, (FZ1 - z) * FS
face = canvas(FW, FH, SKIN)
face += cloud(FW, FH, 64, 8)[..., None]
yy, xx = np.mgrid[0:FH, 0:FW]
for sx in (-1, 1):
    cx, cy = fpx(0.042 * sx, 1.579)
    ex = (xx - cx) / 68.0 * sx           # -1 inner corner .. +1 outer corner
    ey = (cy - yy) / 36.0                # up positive
    inx = np.abs(ex) < 1
    base = np.sqrt(np.clip(1 - ex ** 2, 0, 1))
    up = 0.56 * base ** 0.45 - 0.16 * ex - 0.06      # heavy, half-lidded upper lid
    lo = -0.62 * base ** 0.8 + 0.16 * ex - 0.05
    eye = inx & (ey < up) & (ey > lo)
    paint(face, eye.astype(float), (246, 243, 242))
    # tall iris, cut by the lid
    ix, iy = ex + 0.06, ey + 0.1
    ir = np.sqrt((ix / 0.4) ** 2 + (iy / 0.92) ** 2)
    iris = eye & (ir < 1)
    g = np.clip((iy + 0.9) / 1.6, 0, 1)[..., None]
    col = np.array(EYE_D) * g + np.array(EYE_L) * (1 - g)
    col = col * (0.9 + 0.1 * np.sin(np.arctan2(iy, ix) * 14))[..., None]       # radial streaks
    face[iris] = col[iris]
    paint(face, (eye & (ir > 0.82) & (ir < 1)).astype(float), (22, 50, 28), 0.85)   # limbal ring
    paint(face, (eye & (np.sqrt((ix / 0.15) ** 2 + (iy / 0.42) ** 2) < 1)).astype(float), (14, 26, 18))   # pupil
    shade = eye & (ey > up - 0.32)
    paint(face, shade.astype(float), (40, 50, 70), 0.45)                       # lid shadow
    hx, hy = cx + (0.12 * sx) * 68, cy - 0.05 * 36
    paint(face, ell(FW, FH, hx, hy, 6, 8, 1.5), (255, 255, 255))               # highlight
    paint(face, ell(FW, FH, cx - 0.2 * sx * 68, cy + 0.45 * 36, 3, 2.5, 1), (230, 255, 220), 0.9)
    # upper lash line: thick, thicker outward, with a flick at the outer corner
    th = 0.22 + 0.22 * np.clip(ex + 0.2, 0, 1)
    lash = inx & (ey >= up - 0.04) & (ey < up + th)
    wx = (ex - 0.92) / 0.45
    wing = (wx > 0) & (wx < 1) & (np.abs(ey - (up + 0.12 + wx * 0.42)) < 0.2 * (1 - wx) + 0.03)
    paint(face, (lash | wing).astype(float), LASH)
    lowl = inx & (ex > -0.45) & (ey <= lo + 0.03) & (ey > lo - 0.09 - 0.06 * np.clip(ex, 0, 1))
    paint(face, lowl.astype(float), (90, 56, 60), 0.85)                         # lower lash
    for k in (0.35, 0.6, 0.82):                                                  # lower lash ticks
        tx_, ty_ = cx + k * 68 * sx, cy - (-0.62 * math.sqrt(1 - k * k) ** 0.8 + 0.16 * k - 0.05) * 36
        paint(face, ell(FW, FH, tx_ + 2 * sx, ty_ + 4, 1.2, 4, 1), (90, 56, 60), 0.7)
    crease = inx & (ex > -0.55) & (np.abs(ey - (up + 0.62)) < 0.05)
    paint(face, crease.astype(float), (176, 120, 116), 0.7)
    # brow: thin, angled, raised a little on her left (smirk)
    bx = (xx - cx) / 66.0 * sx
    bcurve = 1.7 + (0.16 if sx > 0 else 0) + 0.22 * (1 - (bx - 0.1) ** 2) - 0.12 * bx
    brow = (bx > -0.85) & (bx < 1.0) & (np.abs((cy - yy) / 36.0 - bcurve) < 0.09 * (1.25 - np.abs(bx)))
    paint(face, brow.astype(float), (34, 28, 44))
    bcx, bcy = fpx(0.054 * sx, 1.548)
    paint(face, ell(FW, FH, bcx, bcy, 40, 14, 20), (236, 150, 150), 0.32)     # blush
    paint(face, ell(FW, FH, *fpx(0.068 * sx, 1.535), 20, 40, 20), SKIN_SH, 0.25)  # cheek plane
nx, ny = fpx(0.0, 1.5455)
paint(face, ell(FW, FH, nx + 3, ny + 4, 8, 3, 2), SKIN_SH, 0.85)            # under the nose tip
nshade = (np.abs((xx - (nx + 9)) - (ny - yy) * 0.12) < 4) & (yy > ny - 40) & (yy < ny + 2)
paint(face, nshade.astype(float), SKIN_SH, 0.22)                             # nose bridge shadow plane
mx, my = fpx(0.0, 1.521)
mxs = (xx - mx) / 42.0
mline = (np.abs(mxs) < 1) & (np.abs(yy - (my - 6 * np.clip(mxs, 0, 1) ** 2 + 1.5 * mxs)) < 1.4)   # smirk
paint(face, mline.astype(float), (140, 70, 78))
paint(face, ell(FW, FH, mx + 2, my + 7, 17, 4.5, 3), (224, 146, 146), 0.6)   # lower lip
paint(face, ell(FW, FH, mx + 2, my + 14, 12, 3, 3), SKIN_SH, 0.35)          # under the lip
jaw = np.clip(1 - np.abs(np.sqrt(((xx - mx) / 120.0) ** 2 + ((yy - (my - 30)) / 110.0) ** 2) - 1) * 12, 0, 1) * (yy > my)
paint(face, jaw, SKIN_SH, 0.3)                                               # jawline shade
face = grain(face, 3)

skin = canvas(64, 64, mix(SKIN, SKIN_SH, 0.06)) + cloud(64, 64, 16, 8)[..., None]
nail = flat(16, 16, (246, 206, 200), 3, 4, 4)
# hair: u around a clump (0-0.5 outer side, 0.5-1 underside), v root (bottom) -> tip (top)
hair = flat(128, 256, HAIR, 5, 8, 6)
u = np.linspace(0, 1, 128)
under = np.clip(np.sin(u * TAU) * -1.4, 0, 1)                    # underside darker
hair = hair * (1 - 0.55 * under)[None, :, None] + np.array(HAIR_DK) * (0.55 * under)[None, :, None]
outer = np.clip(np.sin(u * TAU) * 1.3, 0, 1)
for r in range(256):
    t = 1 - r / 255.0
    s = math.exp(-((t - 0.3) / 0.06) ** 2) * outer
    hair[r] = hair[r] * (1 - 0.75 * s[:, None]) + np.array(HAIR_HI) * (0.75 * s[:, None])
    hair[r] *= 0.7 + 0.3 * min(1, t * 4)
for x in range(0, 128, 7): hair[:, x] *= 0.85                    # strand lines
hat = flat(256, 256, HAT, 8, 32, 16)
hat[-10:] = mix(HAT, (70, 46, 32), 0.6)
for i in range(4, 256, 9): hat[-14, i:i + 4] = mix(HAT, (200, 170, 130), 0.6)
band = flat(128, 32, BAND, 6, 8, 10); band[:3] = band[-3:] = mix(BAND, (90, 60, 40), 0.5)
shirt = flat(256, 256, SHIRT, 8, 16, 14)
shirt_cuff = flat(64, 64, mix(SHIRT, (255, 255, 255), 0.08), 6, 16, 10)
shirt_cuff[::16] = mix(SHIRT, (20, 50, 30), 0.5)
def sett(n):
    pattern = [(18, 0), (3, 2), (8, 0), (14, 1), (2, 3), (14, 1), (8, 0), (3, 2), (18, 0)]
    total = sum(w for w, _ in pattern)
    lut = [c for w, c in pattern for _ in range(w)]
    return np.array([lut[(x * total // n) % total] for x in range(n)])
PL = np.array([PONCHO, mix(PONCHO, (150, 100, 52), 0.55), (120, 72, 38), (238, 214, 160)], float)
sv = sett(512)
H_ = PL[sv][None, :, :].repeat(512, 0); V_ = PL[sv][:, None, :].repeat(512, 1)
yy2, xx2 = np.mgrid[0:512, 0:512]
twill = (((xx2 + yy2) // 2) % 4 < 2)[..., None]
poncho = 0.5 * (H_ + V_) + np.where(twill, 4, -4)
poncho += cloud(512, 512, 64, 14)[..., None]
poncho = grain(poncho, 6)
fur = flat(128, 128, FUR, 8, 8, 16)
fur = fur * (0.9 + 0.1 * np.linspace(0, 1, 128))[:, None, None]
pants = flat(256, 256, PANTS, 8, 16, 12)
pants[:, 124:128] = mix(PANTS, (30, 18, 14), 0.5); pants[:, 126] = mix(PANTS, (150, 110, 80), 0.35)
pants[:, 0:3] = mix(PANTS, (30, 18, 14), 0.4)
boot = flat(256, 128, BOOT, 8, 16, 18)
for i in range(0, 256, 8):
    boot[60, i:i + 4] = mix(BOOT, (220, 190, 140), 0.7); boot[20, i:i + 4] = mix(BOOT, (220, 190, 140), 0.6)
sole = flat(64, 32, (52, 36, 28), 6, 8, 8)
leather = flat(128, 128, LEATHER, 10, 16, 18)
for i in range(0, 128, 8): leather[6, i:i + 4] = leather[-7, i:i + 4] = mix(LEATHER, (220, 190, 140), 0.6)
steel = flat(32, 32, (168, 170, 178), 18, 4, 20)
brass = flat(16, 16, (200, 160, 80), 14, 4, 10)
wood = flat(64, 64, WOOD, 10, 4, 18)

M = dict(
    skin=make_mat("Skin", tx("tx_skin", skin), rough=0.7),
    face=make_mat("Face", tx("tx_face", face), rough=0.7),
    nail=make_mat("Nails", tx("tx_nails", nail), rough=0.4),
    hair=make_mat("Hair", tx("tx_hair", hair), rough=0.5),
    hat=make_mat("Hat", tx("tx_hat", hat)),
    band=make_mat("HatBand", tx("tx_band", band)),
    shirt=make_mat("Shirt", tx("tx_shirt", shirt)),
    cuff=make_mat("ShirtCuff", tx("tx_shirt_cuff", shirt_cuff)),
    poncho=make_mat("Poncho", tx("tx_poncho", poncho)),
    fur=make_mat("Fur", tx("tx_fur", fur), rough=1.0),
    pants=make_mat("Pants", tx("tx_pants", pants)),
    boot=make_mat("Boots", tx("tx_boots", boot), rough=0.6),
    sole=make_mat("Sole", tx("tx_sole", sole)),
    leather=make_mat("Leather", tx("tx_leather", leather), rough=0.6),
    steel=make_mat("Steel", tx("tx_steel", steel), rough=0.35, metal=0.8),
    brass=make_mat("Brass", tx("tx_brass", brass), rough=0.35, metal=0.8),
    wood=make_mat("GripWood", tx("tx_wood", wood), rough=0.5),
)

# =============================================================================
# skeleton, base layout (Blender: Z up, faces -Y, her left = +X), A-pose.
# Mika's bone names. JB = base layout (for building), JV = remapped (rig, weights).
# =============================================================================
A = math.radians(45)
SHX = 0.115                               # shoulder joint (measured: narrow shoulders)
J = {"hips": ((0, 0, 0.95), (0, 0, 1.07)), "spine": ((0, 0, 1.07), (0, 0, 1.22)),
     "chest": ((0, 0, 1.22), (0, 0, 1.42)), "neck": ((0, 0, 1.42), (0, 0.005, 1.5)),
     "head": ((0, 0.005, 1.5), (0, 0.005, 1.72))}
ARM = {}
for s, x in (("L", 1), ("R", -1)):
    d = V((math.sin(A) * x, 0, -math.cos(A)))
    sh = V((SHX * x, 0.0, 1.39)); el = sh + d * 0.26; wr = el + d * 0.235; ht = wr + d * 0.08
    J[f"upper_arm.{s}"] = (tuple(sh), tuple(el)); J[f"forearm.{s}"] = (tuple(el), tuple(wr))
    J[f"hand.{s}"] = (tuple(wr), tuple(ht))
    J[f"thigh.{s}"] = ((0.07 * x, 0, 0.92), (0.072 * x, -0.005, 0.5))
    J[f"shin.{s}"] = ((0.072 * x, -0.005, 0.5), (0.076 * x, 0.01, 0.085))
    J[f"foot.{s}"] = ((0.076 * x, 0.01, 0.085), (0.076 * x, -0.105, 0.02))
    pn = d.cross(V((0, 1, 0))) * (-x)            # palm normal (down / towards the body)
    ARM[s] = dict(x=x, d=d, sh=sh, el=el, wr=wr, pn=pn.normalized())
PARENT = {"spine": "hips", "chest": "spine", "neck": "chest", "head": "neck"}
for s in "LR":
    PARENT.update({f"upper_arm.{s}": "chest", f"forearm.{s}": f"upper_arm.{s}", f"hand.{s}": f"forearm.{s}",
                   f"thigh.{s}": "hips", f"shin.{s}": f"thigh.{s}", f"foot.{s}": f"shin.{s}"})
JB = {k: (V(a), V(b)) for k, (a, b) in J.items()}
JV = {k: (remap(a, k in ("head",)), remap(b, k in ("head", "neck"))) for k, (a, b) in J.items()}

# =============================================================================
# geometry helpers
# =============================================================================
def frame(dirv):
    d = dirv.normalized()
    ref = V((0, 1, 0)) if abs(d.y) < 0.9 else V((1, 0, 0))
    ax = ref.cross(d).normalized(); ay = d.cross(ax).normalized()
    return ax, ay

def ring(c, ax, ay, rx, ry, n, ex=2.0, fn=None, t0=0.0):
    pts = []
    for i in range(n):
        t = t0 + TAU * i / n
        cs, sn = math.cos(t), math.sin(t)
        k = fn(t) if fn else 1.0
        px = math.copysign(abs(cs) ** (2 / ex), cs) * rx * k
        py = math.copysign(abs(sn) ** (2 / ex), sn) * ry * k
        pts.append(V(c) + ax * px + ay * py)
    return pts

def catmull(pts, n, closed=True):
    out = []; m = len(pts)
    for i in (range(m) if closed else range(m - 1)):
        if closed: p0, p1, p2, p3 = (V(pts[(i + k) % m]) for k in (-1, 0, 1, 2))
        else: p0, p1, p2, p3 = (V(pts[min(max(i + k, 0), m - 1)]) for k in (-1, 0, 1, 2))
        for s in range(n):
            t = s / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t
                              + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed: out.append(V(pts[-1]))
    return out

PARTS = []

class Part:
    """One material, one bmesh; becomes an object with its own vertex weights."""
    def __init__(self, name, mat, head=False):
        self.name, self.mat, self.head = name, mat, head
        self.bm = bmesh.new(); self.uv = self.bm.loops.layers.uv.new("UVMap")

    def loft(self, rings, cap0=None, cap1=None, u_tile=1.0, v_tile=1.0, closed=True, v_len=False):
        bm, uv = self.bm, self.uv
        vs = [[bm.verts.new(p) for p in r] for r in rings]
        self.last = vs
        n = len(rings[0])
        cen = [sum(r, V()) / n for r in rings]
        acc = [0.0]
        for i in range(1, len(rings)): acc.append(acc[-1] + (cen[i] - cen[i - 1]).length)
        tot = acc[-1] or 1.0
        vv = [(a if v_len else a / tot) * v_tile for a in acc]
        faces = []
        m = n if closed else n - 1
        div = n if closed else max(n - 1, 1)
        for k in range(len(rings) - 1):
            for j in range(m):
                j2 = (j + 1) % n
                f = bm.faces.new((vs[k][j], vs[k][j2], vs[k + 1][j2], vs[k + 1][j]))
                u0 = j / div * u_tile; u1 = (j + 1) / div * u_tile
                for l, (u_, v) in zip(f.loops, ((u0, vv[k]), (u1, vv[k]), (u1, vv[k + 1]), (u0, vv[k + 1]))):
                    l[uv].uv = (u_, v)
                faces.append(f)
        for cap, r, v in ((cap0, vs[0], vv[0]), (cap1, vs[-1], vv[-1])):
            if cap is None: continue
            tip = bm.verts.new(sum((x.co for x in r), V()) / n if isinstance(cap, str) else cap)
            for j in range(n):
                f = bm.faces.new((r[j], r[(j + 1) % n], tip))
                for l in f.loops: l[uv].uv = (0.5 * u_tile, v)
                faces.append(f)
        return faces

    def blob(self, c, ax, ay, az, rx, ry, rz, n=8, rings=4):
        """Ellipsoid (rounded tuft, knuckle, nail)."""
        rs = []
        for k in range(1, rings + 1):
            la = -math.pi / 2 + math.pi * k / (rings + 1)
            rs.append(ring(V(c) + az * rz * math.sin(la), ax, ay, rx * math.cos(la), ry * math.cos(la), n))
        self.loft(rs, cap0=tuple(V(c) - az * rz), cap1=tuple(V(c) + az * rz))

    def finish(self, weights=None, smooth_angle=180, recalc=True, subdiv=0):
        bm = self.bm
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
        if REMAP:
            for v in bm.verts: v.co = remap(v.co, self.head)
        if recalc: bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        me = bpy.data.meshes.new(self.name)
        bm.to_mesh(me); bm.free()
        me.materials.append(self.mat)
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.scene.collection.objects.link(ob)
        if subdiv:
            m = ob.modifiers.new("Sub", "SUBSURF"); m.levels = m.render_levels = subdiv
            apply_mods(ob)
        set_smooth(ob, smooth_angle)
        if os.environ.get("HOLLY_DEBUG"): print("PART", self.name, sum(len(p.vertices) - 2 for p in ob.data.polygons))
        if weights: weight(ob, **weights)
        PARTS.append(ob)
        return ob

def set_smooth(ob, angle):
    me = ob.data
    for p in me.polygons: p.use_smooth = True
    bm = bmesh.new(); bm.from_mesh(me)
    lim = math.radians(angle)
    for e in bm.edges:
        e.smooth = not (len(e.link_faces) == 2 and e.calc_face_angle(0) > lim)
    bm.to_mesh(me); bm.free()

def apply_mods(ob):
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg))
    ob.modifiers.clear(); old = ob.data; ob.data = me; bpy.data.meshes.remove(old)

def solidify(ob, t, offset=-1.0, smooth_angle=60):
    m = ob.modifiers.new("S", 'SOLIDIFY'); m.thickness = t; m.offset = offset; m.use_even_offset = True
    apply_mods(ob); set_smooth(ob, smooth_angle)

def seg_dist(p, a, b):
    ab = b - a
    t = max(0.0, min(1.0, (p - a).dot(ab) / ab.length_squared))
    return (p - (a + ab * t)).length

def weight(ob, bones=None, rigid=None, power=4.0, sided=True):
    """Inverse-distance skin weights to the bone segments (best 3), or rigid."""
    groups = {}
    def g(n):
        if n not in groups: groups[n] = ob.vertex_groups.get(n) or ob.vertex_groups.new(name=n)
        return groups[n]
    for v in ob.data.vertices:
        p = v.co
        if rigid:
            g(rigid).add([v.index], 1.0, 'REPLACE'); continue
        ws = []
        for bn in bones:
            if sided and bn.endswith(".L") and p.x < -0.02: continue
            if sided and bn.endswith(".R") and p.x > 0.02: continue
            ws.append((1.0 / (seg_dist(p, *JV[bn]) + 0.008) ** power, bn))
        ws.sort(reverse=True); ws = ws[:3]; tot = sum(w for w, _ in ws)
        for w, bn in ws:
            if w / tot > 0.01: g(bn).add([v.index], w / tot, 'REPLACE')

WY = V((0, 1, 0))

# =============================================================================
# body: torso + neck, arms, hands (skin)
# =============================================================================
def bust(t, amt):
    lobes = sum(math.exp(-((math.atan2(math.sin(t - c), math.cos(t - c))) / 0.38) ** 2) for c in (-1.15, -1.99))
    return 1 + amt * lobes

TORSO = [  # z, rx, ry, y offset, bust, superellipse exponent  (slim, narrow shoulders)
    (0.98, 0.104, 0.076, 0.004, 0.0, 2.4), (1.04, 0.094, 0.07, 0.004, 0.0, 2.4),
    (1.10, 0.089, 0.068, 0.002, 0.0, 2.4), (1.17, 0.095, 0.074, 0.0, 0.05, 2.4),
    (1.23, 0.102, 0.08, -0.002, 0.17, 2.5), (1.28, 0.105, 0.082, -0.002, 0.18, 2.5),
    (1.33, 0.108, 0.077, 0.0, 0.06, 2.6), (1.37, 0.114, 0.07, 0.004, 0.0, 2.8),
    (1.395, 0.102, 0.062, 0.006, 0.0, 2.6), (1.415, 0.06, 0.047, 0.008, 0.0, 2.2),
    (1.435, 0.036, 0.033, 0.008, 0.0, 2.0), (1.47, 0.031, 0.03, 0.01, 0.0, 2.0),
    (1.53, 0.03, 0.029, 0.012, 0.0, 2.0)]
TN = 24
def torso_rings(grow=0.0, zmin=0.0, zmax=9.0):
    out = []
    for z, rx, ry, yo, b, e in TORSO:
        if zmin <= z <= zmax:
            out.append(ring((0, yo, z), V((1, 0, 0)), WY, rx + grow, ry + grow, TN, e,
                            fn=(lambda t, b=b: bust(t, b)) if b else None, t0=-math.pi / 2))
    return out

ALL_UPPER = ["hips", "spine", "chest", "neck", "head", "upper_arm.L", "upper_arm.R"]
bodyp = Part("Body", M["skin"])
bodyp.loft(torso_rings(), cap0="c", cap1="c", u_tile=2, v_tile=2)
bodyp.finish(dict(bones=ALL_UPPER), subdiv=1)

# arm radii (rx along the palm normal, ry front/back): deltoid, biceps, elbow, forearm muscle, wrist
UPPER = [(0.0, 0.046, 0.046), (0.1, 0.05, 0.048), (0.3, 0.042, 0.045), (0.5, 0.04, 0.044),
         (0.75, 0.035, 0.037), (0.93, 0.031, 0.033), (1.0, 0.03, 0.032)]
FORE = [(0.06, 0.032, 0.033), (0.2, 0.036, 0.034), (0.45, 0.031, 0.029), (0.75, 0.024, 0.023), (1.0, 0.017, 0.024)]
AN = 12
HSC = 0.85                                   # hand scale (measured: small hands)
for s, a in ARM.items():
    pn, d, wr = a["pn"], a["d"], a["wr"]
    sh0 = a["sh"] - d * 0.03
    rs = [ring(sh0.lerp(a["el"], t), pn, WY, rx, ry, AN) for t, rx, ry in UPPER]
    rs += [ring(a["el"].lerp(wr, t), pn, WY, rx, ry, AN) for t, rx, ry in FORE]
    arm = Part(f"Arm.{s}", M["skin"])
    arm.loft(rs, cap0="c", cap1="c")
    arm.finish(dict(bones=["chest", f"upper_arm.{s}", f"forearm.{s}", f"hand.{s}"]), subdiv=1)
    hand = Part(f"Hand.{s}", M["skin"])
    nails = Part(f"Nails.{s}", M["nail"])
    palm = [(0.0, 0.015, 0.022), (0.03, 0.016, 0.031), (0.06, 0.015, 0.034), (0.085, 0.012, 0.033), (0.092, 0.009, 0.028)]
    hand.loft([ring(wr + d * t * HSC + pn * 0.002, pn, WY, rx, ry, 10, 3.0) for t, rx, ry in palm], cap0="c", cap1="c")
    for off, ln, r in ((-0.024, 0.07, 0.0076), (-0.008, 0.078, 0.008), (0.008, 0.074, 0.0077), (0.023, 0.058, 0.0069)):
        p = wr + d * 0.084 * HSC + WY * off * 0.95 - pn * 0.001
        hand.blob(p - pn * 0.009, WY, d, -pn, 0.0062, 0.0065, 0.004, n=6, rings=2)      # knuckle
        dirv = (d - pn * 0.12).normalized()
        rs = [ring(p - dirv * 0.008, pn, WY, r * 1.05, r * 1.1, 6)]
        for i, (sl, bend) in enumerate(zip((0.42, 0.33, 0.25), (22, 30, 20))):     # relaxed curl
            rs.append(ring(p, pn, WY, r * (1 - 0.1 * i), r * (1.05 - 0.1 * i), 6))
            p = p + dirv * ln * HSC * sl
            dirv = (dirv * math.cos(math.radians(bend)) + pn * math.sin(math.radians(bend))).normalized()
        rs.append(ring(p, pn, WY, r * 0.72, r * 0.78, 6))
        hand.loft(rs, cap0="c", cap1=tuple(p + dirv * r * 0.8))
        bdir = (dirv * math.cos(math.radians(-20)) + pn * math.sin(math.radians(-20))).normalized()
        nails.blob(p - bdir * 0.002 - pn * r * 0.62, WY, bdir, -pn, r * 0.62, 0.007, 0.0016, n=6, rings=2)
    p = wr + d * 0.02 - WY * 0.02 + pn * 0.006
    tdir = (d * 0.55 - WY * 0.6 + pn * 0.45).normalized()
    rs = []
    for ln, r in ((0.0, 0.012), (0.026, 0.0102), (0.022, 0.0088), (0.018, 0.0075)):
        p = p + tdir * ln; rs.append(ring(p, *frame(tdir), r, r * 0.9, 6))
        tdir = (tdir + pn * 0.32).normalized()
    hand.loft(rs, cap0="c", cap1=tuple(p + tdir * 0.007))
    hand.finish(dict(rigid=f"hand.{s}"), subdiv=1)
    nails.finish(dict(rigid=f"hand.{s}"), smooth_angle=40)

# =============================================================================
# head: built from the measured side profile (Holly_side.png) and front widths
# (Holly_front.jpeg). Units are reference pixels (head = 126 px, chin bottom = 0);
# xr = forward position in the side view, X = half width in the front view.
#   side profile, up from the chin:  chin front 3.5 px, lower lip 20, mouth 23.5,
#   upper lip 28, nose tip 40 (7.5 px proud of the face, slightly upturned),
#   eyes 58, brow 72; jaw angle 52 px behind the chin at 17 px up; ear centre
#   67 px behind the chin at 50 px up; skull back 120 px behind the brow.
#   front widths: chin 6 px, jaw 38 px at 10 up, cheeks 96 px at the eyes,
#   eye centres 50 px apart, eyes 26 px wide.
# =============================================================================
U_ = 0.21 / 126.0                    # base metres per reference pixel
CHIN_Z, MID_X, Y_OFF = 1.482, 420.0, -0.005
def tab(rows):
    hs = np.array([r[0] for r in rows], float); vs = np.array([r[1] for r in rows], float)
    fine = np.linspace(hs[0], hs[-1], 400)
    # smooth (monotone-ish) interpolation: linear then a light box blur
    lin = np.interp(fine, hs, vs)
    k = 9; sm = np.convolve(np.pad(lin, k, mode='edge'), np.ones(2 * k + 1) / (2 * k + 1), mode='same')[k:-k]
    return lambda h: float(np.interp(h, fine, sm))
FRONT = tab([(0, 459), (3.5, 465.5), (8, 469.5), (13.5, 472), (20, 474.5), (28, 476.5), (34, 478),
             (45, 478.5), (60, 479), (72, 479.5), (86, 478), (100, 474), (112, 465), (120, 450), (126, 428)])
BACK = tab([(0, 456), (4, 447), (10, 432), (17, 413), (25, 398), (35, 374), (45, 364), (60, 359),
            (80, 360), (100, 369), (112, 384), (120, 401), (126, 428)])
WIDTH = tab([(0, 5), (4, 12), (10, 19), (17, 28), (25, 36), (35, 42.5), (45, 46), (57, 48), (75, 49),
             (95, 47.5), (110, 41), (120, 29), (126, 4)])
SMAX = tab([(0, -0.75), (17, -0.6), (30, -0.25), (45, -0.1), (80, -0.1), (126, 0.0)])   # widest point
EXF = tab([(0, 1.5), (12, 1.5), (25, 1.7), (40, 2.4), (80, 2.4), (126, 2.0)])          # front: V chin -> flat face
EXB = tab([(0, 3.2), (17, 3.2), (35, 2.2), (60, 2.0), (126, 2.0)])                      # back: square jaw -> round skull

def sect(h):
    f, b = FRONT(h), BACK(h)
    return f, b, WIDTH(h), SMAX(h), EXF(h), EXB(h)

def s_of(xr, f, b): return (xr - (f + b) / 2) / max((f - b) / 2, 1e-6)

def half_width(xr, h):
    f, b, w, sm, ef, eb = sect(h)
    s = s_of(xr, f, b)
    if abs(s) >= 1: return -1.0
    q = (s - sm) / (1 - sm) if s >= sm else (sm - s) / (1 + sm)
    e = ef if s >= sm else eb
    return w * max(0.0, 1 - q ** e) ** (1 / e)

def inside(X, xr, h):
    if h <= 0 or h >= 126: return False
    return abs(X) < half_width(xr, h)

def gss(v, c, s): return math.exp(-((v - c) / s) ** 2)
NOSE_A = tab([(31, 0), (34.5, 2.6), (37.5, 6.4), (40, 7.6), (43, 6.6), (48, 3.0), (55, 1.0), (63, 0.2), (68, 0)])
NOSE_W = tab([(31, 5.5), (40, 6.5), (48, 5.0), (68, 4.0)])
P0 = (0.0, 418.0, 58.0)
def head_px(lat, lon):
    d = (math.cos(lat) * math.sin(lon), math.cos(lat) * math.cos(lon), math.sin(lat))
    lo, hi = 0.0, 130.0
    for _ in range(26):
        m = (lo + hi) / 2
        if inside(P0[0] + d[0] * m, P0[1] + d[1] * m, P0[2] + d[2] * m): lo = m
        else: hi = m
    X, xr, h = (P0[i] + d[i] * lo for i in range(3))
    f, b, w, sm, ef, eb = sect(min(max(h, 0.01), 125.99))
    s = s_of(xr, f, b)
    fw = smooth(0.25, 0.85, s)                              # front of the face
    ax = abs(X)
    bump = NOSE_A(h) * math.exp(-(X / NOSE_W(h)) ** 2)      # small, upturned nose
    bump += 1.1 * gss(h, 27.0, 2.6) * gss(X, 0, 8.5)        # upper lip
    bump += 1.0 * gss(h, 20.5, 2.4) * gss(X, 0, 8.0)        # lower lip
    bump -= 0.9 * gss(h, 16.5, 2.0) * gss(X, 0, 9.0)        # dip under the lip
    bump += 0.8 * gss(h, 8.0, 3.5) * gss(X, 0, 6.5)         # chin pad
    bump -= 2.0 * gss(h, 57.0, 6.5) * gss(ax, 25.0, 10.0)   # eye sockets
    bump += 0.9 * gss(h, 70.0, 3.5) * gss(ax, 20.0, 14.0)   # brow ridge
    xr += bump * fw
    side = 1.6 * gss(h, 47.0, 7.0) * gss(s, 0.35, 0.25) - 1.0 * gss(h, 76.0, 8.0) * gss(s, 0.4, 0.25)
    X = math.copysign(ax + side, X) if ax > 1e-6 else X     # cheekbones out, temples in
    return X, xr, h

def px_to_base(X, xr, h): return V((X * U_, -(xr - MID_X) * U_ + Y_OFF, CHIN_Z + h * U_))

# head centre / radii for the hair shell and hat (fit around the new skull)
HC = V((0, -0.004, 1.585)); HR = V((0.082, 0.1, 0.107))

NLAT, NLON = 58, 76
def lon_at(j):                                    # denser around the face
    t = 2 * j / NLON - 1
    return math.pi * (0.5 * t + 0.5 * t ** 3)
head = Part("Head", M["face"], head=True)
rings_h = [[px_to_base(*head_px(-math.pi / 2 + math.pi * (k + 1) / (NLAT + 1), lon_at(j))) for j in range(NLON)]
           for k in range(NLAT)]
hf = head.loft(rings_h, cap0=tuple(px_to_base(*head_px(-math.pi / 2, 0))),
               cap1=tuple(px_to_base(*head_px(math.pi / 2, 0))))
for f in hf:   # planar projection on the front of the face, plain skin elsewhere
    c = f.calc_center_median()
    for l in f.loops:
        p = l.vert.co
        if c.y < -0.045: l[head.uv].uv = ((p.x - FX0) * FS / FW, 1 - (FZ1 - p.z) * FS / FH)
        else: l[head.uv].uv = (0.04, 0.96)
head.finish(dict(rigid="head"), smooth_angle=180)

ear = Part("Ears", M["skin"], head=True)
EAR_XR, EAR_H = 395.0, 50.0                       # measured: 67 px behind the chin, 50 px up
for sx in (-1, 1):
    X0 = half_width(EAR_XR, EAR_H)
    c = px_to_base(X0 * sx, EAR_XR, EAR_H)
    out = V((sx, 0, 0))
    tilt = Matrix.Rotation(math.radians(-14 * sx), 3, 'X')        # top leans back
    ay_, az_ = tilt @ V((0, 1, 0)), tilt @ V((0, 0, 1))
    rs = []
    for t, k, o in ((0.0, 0.85, -0.004), (0.35, 1.0, 0.002), (0.7, 0.96, 0.0045), (1.0, 0.7, 0.0055)):
        rs.append(ring(c + out * o + ay_ * 0.002 * t, ay_, az_, 0.0085 * k, 0.0155 * k, 14, 2.2))
    ear.loft(rs, cap0="c", cap1=tuple(c + out * 0.0035 + ay_ * 0.002))   # cupped: centre sunk in
ear.finish(dict(rigid="head"), smooth_angle=180)

# =============================================================================
# hair: scalp cap + fewer, thicker layered clumps with sharp tips
# =============================================================================
SH = V((1.07, 1.07, 1.06))
def shell(lon, lat, out=0.0):
    p = V((math.cos(lat) * math.sin(lon) * HR.x * SH.x, -math.cos(lat) * math.cos(lon) * HR.y * SH.y,
           math.sin(lat) * HR.z * SH.z))
    return HC + p + p.normalized() * out

def push_out(p, k=1.05):
    q = p - HC
    e = math.sqrt((q.x / (HR.x * k)) ** 2 + (q.y / (HR.y * k)) ** 2 + (q.z / (HR.z * k)) ** 2)
    return HC + q / e if e < 1 else p

hairm = Part("Hair", M["hair"], head=True)
cap_rings = [[shell(TAU * j / 32 - math.pi, math.radians(-35 + k * 12.5), -0.004) for j in range(32)] for k in range(10)]
capf = hairm.loft(cap_rings, cap1=tuple(HC + V((0, 0, HR.z * 1.05))), u_tile=4)
kill = []
for f in capf:
    c = f.calc_center_median() - HC
    lon = math.atan2(c.x, -c.y)
    if c.z < -0.07 + 0.11 * max(0.0, math.cos(lon)) ** 1.5: kill.append(f)
bmesh.ops.delete(hairm.bm, geom=kill, context='FACES')

def clump(lon0, lat0, lon1, lat1, w, out=0.012, bulge=0.025, n=8, segs=7, twist=0.0, thick=0.5):
    a = shell(math.radians(lon0), math.radians(lat0), -0.006)
    b = shell(math.radians(lon1), math.radians(lat1), out)
    mid = a.lerp(b, 0.4)
    c = mid + (mid - HC).normalized() * bulge + (a - HC).normalized() * 0.005
    pts = [a * (1 - t) ** 2 + c * 2 * (1 - t) * t + b * t * t for t in [i / segs for i in range(segs + 1)]]
    pts = [push_out(p, 1.03 + 0.06 * min(1, i / 2)) if i < segs else p for i, p in enumerate(pts)]
    rs = []
    for i, p in enumerate(pts[:-1]):
        t = i / segs
        dirv = (pts[i + 1] - p).normalized()
        wa = dirv.cross((p - HC).normalized()).normalized(); ta = wa.cross(dirv).normalized()
        wa = (wa * math.cos(twist * t) + ta * math.sin(twist * t)).normalized()
        ta = wa.cross(dirv).normalized()
        wv = w * (1 - t) ** 0.85 * (1 + 0.25 * math.sin(math.pi * min(1, t * 2))) + 0.0015
        rs.append(ring(p, wa, ta, wv, wv * thick, n))
    hairm.loft(rs, cap0="c", cap1=tuple(pts[-1]))

for lon0, lon1, lat1, w in ((-4, -20, 4, 0.04), (12, 6, -3, 0.036), (26, 38, 2, 0.034), (-20, -42, 0, 0.034),
                            (38, 56, -12, 0.03), (-36, -58, -10, 0.03), (2, 18, 9, 0.028), (-12, -4, -6, 0.026)):
    clump(lon0, 62, lon1, lat1, w, out=0.014, bulge=0.035, twist=0.35)      # bangs, gaps between them
for sx in (-1, 1):
    for lon0, lon1, lat1, w in ((58, 74, -42, 0.042), (74, 92, -56, 0.044), (90, 104, -46, 0.04)):
        clump(lon0 * sx, 45, lon1 * sx, lat1, w, out=0.024, bulge=0.028, twist=0.45 * sx)   # sides
for i, lon in enumerate(range(110, 255, 18)):
    clump(lon, 42, lon + (9 if i % 2 else -9), -62 - 8 * (i % 3 == 0), 0.048, out=0.034, bulge=0.03, twist=0.5)  # nape
for lon in range(125, 245, 30):
    clump(lon, 64, lon + 10, -34, 0.05, out=0.04, bulge=0.035, twist=-0.35)    # back, upper layer
for i, lon in enumerate(range(0, 360, 45)):
    clump(lon, 84, lon + 18, -8 + 6 * (i % 2), 0.045, out=0.012, bulge=0.004, twist=0.4)   # puff under the hat
hairm.finish(dict(rigid="head"), subdiv=1)

# =============================================================================
# cowboy hat (measured: brim ~2.2 heads wide, crown 1.2 heads): dented crown,
# curled brim, band with buckle. Seated low so the brim shades the eyes.
# =============================================================================
HB = V((0, 0.008, 1.642))
HAT_TILT = (Matrix.Translation(HB) @ Matrix.Rotation(math.radians(4), 4, "X") @
            Matrix.Rotation(math.radians(-5), 4, 'Y') @ Matrix.Translation(-HB))
HN = 48
CR = 0.112
def crown_pt(r, z, t):
    x, y = math.cos(t) * r * 0.95, math.sin(t) * r * 1.12
    if z > 0.08: z -= 0.03 * math.exp(-(x / 0.03) ** 2) * smooth(0.08, 0.12, z)
    if y < 0 and z > 0.05: x *= 1 - 0.22 * smooth(0.05, 0.12, z) * smooth(0.0, 0.11, -y)
    return HAT_TILT @ (HB + V((x, y, z)))
hatm = Part("Hat", M["hat"], head=True)
prof = [(CR, 0.0), (CR, 0.03), (CR * 0.97, 0.06), (CR * 0.915, 0.09), (CR * 0.83, 0.108), (CR * 0.64, 0.118), (CR * 0.34, 0.123)]
hatm.loft([[crown_pt(r, z, TAU * j / HN) for j in range(HN)] for r, z in prof],
          cap1=tuple(HAT_TILT @ (HB + V((0, 0, 0.096)))), u_tile=3)
hatm.finish(dict(rigid="head"), smooth_angle=75)
brim = Part("HatBrim", M["hat"], head=True)
brim_rings = []
for k in range(7):
    t = k / 6; r = CR - 0.004 + 0.12 * t
    rr = []
    for j in range(HN):
        a = TAU * j / HN
        c2, s2 = math.cos(a) ** 2, math.sin(a) ** 2
        z = 0.004 + 0.085 * c2 * t ** 2.2 - 0.014 * s2 * t - 0.006 * (math.sin(a) < 0) * t
        rr.append(HAT_TILT @ (HB + V((math.cos(a) * r, math.sin(a) * r * 1.05, z))))
    brim_rings.append(rr)
brim.loft(brim_rings, u_tile=3)
bo = brim.finish(recalc=False); solidify(bo, 0.006, smooth_angle=50); weight(bo, rigid="head")
bandm = Part("HatBand", M["band"], head=True)
bandm.loft([[crown_pt(CR + 0.003, z, TAU * j / HN) for j in range(HN)] for z in (0.004, 0.03)], u_tile=4)
bandm.finish(dict(rigid="head"), recalc=False)
buckle = Part("HatBuckle", M["steel"], head=True)
bc = crown_pt(CR + 0.006, 0.017, 0.15)
bout = (bc - HAT_TILT @ HB); bout.z = 0; bout.normalize()
buckle.loft([ring(bc + bout * 0.003 * i, *frame(bout), 0.012, 0.014, 8, 4) for i in (0, 1)], cap0="c", cap1="c")
buckle.finish(dict(rigid="head"), smooth_angle=30)

# =============================================================================
# shirt: open green collar shirt, slipping off her left shoulder; rolled sleeves
# =============================================================================
shirtm = Part("Shirt", M["shirt"])
sf = shirtm.loft(torso_rings(0.007, 0.97, 1.415), u_tile=2, v_tile=2)
kill = []
for f in sf:
    c = f.calc_center_median()
    vneck = c.y < 0 and c.z > 1.2 and abs(c.x - 0.012) < 0.012 + (c.z - 1.2) * 0.55
    bare = c.x > 0.02 and c.z > 1.345 - 0.1 * max(0.0, -c.y) * 0     # off her left shoulder
    if vneck or bare or c.z > 1.41: kill.append(f)
bmesh.ops.delete(shirtm.bm, geom=kill, context='FACES')
so_ = shirtm.finish(recalc=False); solidify(so_, 0.003); weight(so_, bones=ALL_UPPER)
collar = Part("Collar", M["shirt"])
for sx in (-1, 1):
    if sx < 0:
        a0 = V((-0.022, -0.03, 1.455)); a1 = V((-0.04, -0.05, 1.44))
        p0 = V((0.004, -0.075, 1.33)); p1 = V((-0.065, -0.07, 1.36))
    else:            # her left: the collar slides down onto the upper arm
        a0 = V((0.03, -0.06, 1.35)); a1 = V((0.07, -0.055, 1.352))
        p0 = V((0.022, -0.077, 1.3)); p1 = V((0.11, -0.05, 1.318))
    collar.loft([[a0, a1], [p0.lerp(a0, 0.5) + V((0, -0.012, 0)), p1.lerp(a1, 0.5) + V((0, -0.01, 0))], [p0, p1]],
                closed=False)
co_ = collar.finish(recalc=False); solidify(co_, 0.003, smooth_angle=40); weight(co_, bones=["chest", "neck", "upper_arm.L"])
roll = Part("ShirtOffShoulder", M["shirt"])           # the slipped neckline rolled around her left arm
path = catmull([V((0.03, -0.072, 1.34)), V((0.09, -0.062, 1.35)), V((0.135, -0.03, 1.36)), V((0.15, 0.02, 1.37)),
                V((0.11, 0.055, 1.385)), V((0.05, 0.065, 1.39))], 4, closed=False)
rr = []
for i, p in enumerate(path):
    tg = (path[min(i + 1, len(path) - 1)] - path[max(i - 1, 0)]).normalized()
    rr.append(ring(p, *frame(tg), 0.011, 0.009, 8, fn=lambda q, i=i: 1 + 0.12 * math.sin(2 * q + i)))
roll.loft(rr, cap0="c", cap1="c", u_tile=1, v_tile=3)
roll.finish(dict(bones=["chest", "upper_arm.L"]))
for s, a in ARM.items():
    sl = Part(f"Sleeve.{s}", M["shirt"])
    sh0 = a["sh"] - a["d"] * 0.03
    sl.loft([ring(sh0.lerp(a["el"], t), a["pn"], WY, rx + 0.008 + 0.003 * t, ry + 0.008 + 0.003 * t, AN,
                  fn=lambda q, t=t: 1 + 0.06 * math.sin(3 * q + 5 * t) * t) for t, rx, ry in UPPER[:5]], cap0="c")
    sl.finish(dict(bones=["chest", f"upper_arm.{s}"]))
    cf = Part(f"Cuff.{s}", M["cuff"])
    cc = a["sh"].lerp(a["el"], 0.8)
    cf.loft([ring(cc + a["d"] * (dz - 0.018), a["pn"], WY, 0.051, 0.053, AN) for dz in (0, 0.018, 0.03)], u_tile=2)
    c_ = cf.finish(recalc=False); solidify(c_, 0.004); weight(c_, bones=[f"upper_arm.{s}", f"forearm.{s}"])

# =============================================================================
# poncho: soft folds falling from the shoulders, drape over the bust,
# asymmetric pointed hem, wider opening over her bare left shoulder
# =============================================================================
PN_, PM = 64, 14
def poncho_pt(t, k):
    c, s = math.cos(t), math.sin(t)
    front = max(0.0, -s)
    left = max(0.0, c) ** 2 * (1 - abs(s))            # her left shoulder: opening slides off
    z0 = 1.445 - 0.085 * front ** 5 - 0.04 * left
    r0 = V((c * (0.075 + 0.02 * front ** 4 + 0.075 * left), s * (0.07 + 0.02 * front ** 4), z0))
    sup = V((c * (0.18 + 0.012 * c * c + 0.01 * left), s * 0.13, 1.425 - 0.065 * front ** 5 - 0.03 * left))
    c2 = c * c
    hem_r = V((c * (0.25 + 0.2 * c2), s * (0.21 + 0.04 * c2), 0))
    hem_z = (1.16 + 0.02 * c) * c2 ** 1.5 + (0.9 - 0.035 * (s > 0) + 0.03 * c) * (1 - c2 ** 1.5) + 0.03 * math.sin(t + 0.6)
    u = k / (PM - 1)
    if u < 0.2:
        q = u / 0.2
        p = r0.lerp(sup, q); p.z += 0.01 * math.sin(math.pi * q)
    else:
        q = (u - 0.2) / 0.8
        e = q ** (1.0 + 0.4 * (1 - c2))
        p = V((sup.x + (hem_r.x - sup.x) * e, sup.y + (hem_r.y - sup.y) * e, sup.z + (hem_z - sup.z) * q))
        amp = q ** 0.75 * (1 + 0.35 * c)                 # folds start at the shoulders, deeper on her left
        fold = 1 + amp * (0.035 * math.sin(7 * t + 0.7) + 0.022 * math.sin(11 * t + 2.3) + 0.012 * math.sin(17 * t))
        drape = 1 + 0.07 * front ** 2 * math.exp(-((q - 0.22) / 0.14) ** 2)   # over the bust
        p.x *= fold * drape; p.y *= fold * drape
        p.z += 0.014 * q * math.sin(7 * t + 2.0)
    return p
ponch = Part("Poncho", M["poncho"])
ponch.loft([[poncho_pt(TAU * j / PN_ - math.pi / 2, k) for j in range(PN_)] for k in range(PM)],
           u_tile=5, v_tile=3.2, v_len=True)
po = ponch.finish()
solidify(po, 0.007, smooth_angle=55)
weight(po, bones=["spine", "chest", "neck", "upper_arm.L", "upper_arm.R"], power=3)
# fur collar: soft chunky rounded tufts on a lumpy roll, open at the front, off her left shoulder
furm = Part("FurCollar", M["fur"])
FN = 44
lo_, hi_ = -math.pi / 2 + 0.55, -math.pi / 2 + TAU - 0.55
fpath = []
for i in range(FN):
    t = lo_ + (hi_ - lo_) * i / (FN - 1)
    c, s = math.cos(t), math.sin(t)
    front = max(0.0, -s); left = max(0.0, c) ** 2 * (1 - abs(s))
    fpath.append(V((c * (0.112 + 0.028 * front + 0.07 * left), s * (0.1 + 0.02 * front),
                    1.458 - 0.085 * front ** 3 - 0.045 * left)))
rs = []
for i, p in enumerate(fpath):
    tng = (fpath[min(i + 1, FN - 1)] - fpath[max(i - 1, 0)]).normalized()
    out_ = V((p.x, p.y, 0)).normalized()
    upv = tng.cross(out_).normalized()
    if upv.z < 0: upv = -upv
    out_ = upv.cross(tng).normalized()
    if out_.dot(V((p.x, p.y, 0))) < 0: out_ = -out_
    endk = min(1.0, min(i, FN - 1 - i) / 3 + 0.3)
    rs.append(ring(p, out_, upv, 0.04 * endk, 0.033 * endk, 12,
                   fn=lambda q, i=i: 1 + 0.07 * math.sin(3 * q + i * 1.7) + 0.04 * math.sin(5 * q + i * 0.9)))
furm.loft(rs, cap0="c", cap1="c", u_tile=3, v_tile=6)
for i in range(56):                       # rounded tufts
    j = int(R.integers(1, FN - 1)); q = R.uniform(-0.4, math.pi + 0.4)
    p = fpath[j]
    tng = (fpath[min(j + 1, FN - 1)] - fpath[j - 1]).normalized()
    out_ = V((p.x, p.y, 0)).normalized()
    n_ = (out_ * math.cos(q) + V((0, 0, 1)) * math.sin(q)).normalized()
    rr_ = 0.021 + 0.007 * R.random()
    c = p + n_ * (0.017 + 0.004 * R.random())
    az = n_; ax = tng; ay = az.cross(ax).normalized()
    furm.blob(c, ax, ay, az, rr_ * 1.2, rr_, rr_ * 0.6, n=10, rings=4)
furm.finish(dict(bones=["chest", "neck", "upper_arm.L", "upper_arm.R"], power=3))

# =============================================================================
# pants (bootcut, seams, knee + ankle folds), boots, belt, holster + revolver
# =============================================================================
PELVIS = [(1.065, 0.1, 0.08), (1.02, 0.108, 0.088), (0.97, 0.117, 0.094), (0.92, 0.12, 0.094), (0.875, 0.108, 0.088)]
pel = Part("PantsHips", M["pants"])
pel.loft([ring((0, 0.004, z), V((1, 0, 0)), WY, rx, ry, 28, 2.3, t0=-math.pi / 2) for z, rx, ry in PELVIS],
         cap1="c", u_tile=2)
pel.finish(dict(bones=["hips", "spine", "thigh.L", "thigh.R"]))
LEG = [(0.0, 0.066, 0.068), (0.08, 0.064, 0.066), (0.25, 0.057, 0.06), (0.5, 0.05, 0.053), (0.75, 0.045, 0.048),
       (0.86, 0.043, 0.047), (0.94, 0.043, 0.047), (1.0, 0.043, 0.047)]
SHIN = [(0.06, 0.043, 0.047), (0.14, 0.043, 0.046), (0.35, 0.045, 0.048), (0.55, 0.05, 0.052), (0.7, 0.057, 0.059),
        (0.8, 0.064, 0.066), (0.88, 0.07, 0.072), (0.95, 0.075, 0.077), (1.02, 0.079, 0.081)]
def knee_fn(t, w):
    return lambda q: 1 + w * (0.05 * max(0.0, math.sin(q)) * math.sin(6 * q + t * 40) + 0.025 * math.sin(3 * q + t * 23))
for s, x in (("L", 1), ("R", -1)):
    t0_, t1_ = JB[f"thigh.{s}"]; s0_, s1_ = JB[f"shin.{s}"]
    top = t0_ + V((0.004 * x, 0, 0.04))
    rs = [ring(top.lerp(t1_, t), V((x, 0, 0)), WY, rx, ry, 18, fn=knee_fn(t, smooth(0.8, 0.95, t)))
          for t, rx, ry in LEG]
    for t, rx, ry in SHIN:
        c = s0_.lerp(s1_, t) if t <= 1 else s1_ + (s1_ - s0_).normalized() * (t - 1) * (s1_ - s0_).length
        c = V((c.x, c.y, max(c.z, 0.045)))
        kn = smooth(0.2, 0.05, t)
        rs.append(ring(c, V((x, 0, 0)), WY, rx, ry, 18,
                       fn=lambda q, t=t, kn=kn: knee_fn(t, kn)(q) + 0.09 * smooth(0.55, 1.0, t) * math.sin(5 * q + 9 * t)))
    leg = Part(f"PantsLeg.{s}", M["pants"])
    leg.loft(rs, u_tile=1, v_tile=4)
    lg = leg.finish(); solidify(lg, 0.004); weight(lg, bones=["hips", f"thigh.{s}", f"shin.{s}"])
    f0 = JB[f"foot.{s}"][0]
    bt = Part(f"Boot.{s}", M["boot"])
    bt.loft([ring((f0.x, f0.y, z), V((1, 0, 0)), WY, r, r * 1.05, 14) for z, r in
             ((0.22, 0.044), (0.15, 0.044), (0.1, 0.042), (0.085, 0.041))])
    FK = 0.87                                       # boot length (measured: smaller feet)
    def zb(y): return 0.014 + 0.032 * smooth(-0.04, 0.025, y - f0.y)
    secs = [(0.05, 0.028, 0.105), (0.03, 0.032, 0.1), (0.0, 0.035, 0.095), (-0.04, 0.037, 0.078), (-0.08, 0.038, 0.06),
            (-0.115, 0.034, 0.048), (-0.145, 0.025, 0.038), (-0.165, 0.014, 0.03)]
    rs = []
    for dy, hw, top_ in secs:
        y = f0.y + dy * FK; b_ = zb(y); h = (top_ - b_) / 2
        rs.append(ring((f0.x, y, b_ + h), V((1, 0, 0)), V((0, 0, 1)), hw, h, 12, 3.0))
    bt.loft(rs, cap0="c", cap1=(f0.x, f0.y - 0.18 * FK, 0.024))
    bt.finish(dict(bones=[f"shin.{s}", f"foot.{s}"]), smooth_angle=70)
    so = Part(f"Sole.{s}", M["sole"])
    so.loft([ring((f0.x, f0.y + dy * FK, zb(f0.y + dy * FK) - 0.004), V((1, 0, 0)), V((0, 0, 1)), hw + 0.004, 0.006, 8, 4)
             for dy, hw, _ in secs[1:]], cap0="c", cap1=(f0.x, f0.y - 0.184 * FK, 0.02))
    so.loft([ring((f0.x, f0.y + 0.028, z), V((1, 0, 0)), WY, w, w * 0.95, 8, 3) for z, w in ((0.04, 0.027), (0.0, 0.022))],
            cap0="c", cap1="c")
    so.finish(dict(rigid=f"foot.{s}"), smooth_angle=40)

def belt_z(x): return 1.0 + 0.16 * x      # gun belt slung low on her right hip
beltm = Part("Belt", M["leather"])
brs = []
for dz in (-0.018, 0.018):
    rr = ring((0, 0.004, 0), V((1, 0, 0)), WY, 0.126, 0.1, 40, 2.3, t0=-math.pi / 2)
    brs.append([V((p.x, p.y, belt_z(p.x) + dz)) for p in rr])
beltm.loft(brs, u_tile=6)
bl = beltm.finish(recalc=False); solidify(bl, 0.005); weight(bl, bones=["hips", "spine"])
bk = Part("BeltBuckle", M["steel"])
bkc = V((0, -0.105, belt_z(0)))
bk.loft([ring(bkc + V((0, -0.004 * i, 0)), V((1, 0, 0)), V((0, 0, 1)), 0.026 - 0.004 * i, 0.02 - 0.004 * i, 8, 4)
         for i in (0, 1, 2)], cap0="c", cap1="c")
bk.finish(dict(rigid="hips"), smooth_angle=30)
bul = Part("BeltBullets", M["brass"])
for i in range(12):
    a = math.radians(20 + i * 9)
    p = V((math.cos(a) * 0.131, math.sin(a) * 0.105 + 0.004, 0)); p.z = belt_z(p.x) - 0.014
    bul.loft([ring(p + V((0, 0, h)), V((1, 0, 0)), WY, 0.005, 0.005, 6) for h in (0, 0.03)],
             cap0="c", cap1=tuple(p + V((0, 0, 0.036))))
bul.finish(dict(rigid="hips"), smooth_angle=40)
hol = Part("Holster", M["leather"])
hc_top = V((-0.142, 0.012, belt_z(-0.142) - 0.01))
hdir = V((-0.1, -0.15, -1)).normalized()
hax, hay = frame(hdir)
hol.loft([ring(hc_top + hdir * L_, hax, hay, 0.016 * k, 0.034 * k, 10)
          for L_, k in ((0.0, 1.0), (0.05, 1.0), (0.12, 0.8), (0.18, 0.55), (0.2, 0.3))], cap0="c", cap1="c")
hol.finish(dict(rigid="hips"), smooth_angle=50)
strap = Part("ThighStrap", M["leather"])
tc = JB["thigh.R"][0].lerp(JB["thigh.R"][1], 0.32)
strap.loft([ring(tc + V((0, 0, dz)), V((1, 0, 0)), WY, 0.06, 0.062, 18) for dz in (-0.009, 0.009)], u_tile=3)
st = strap.finish(recalc=False); solidify(st, 0.004); weight(st, rigid="thigh.R")
gun = Part("Revolver", M["steel"])
cy = hc_top + V((0, -0.004, 0.012))
gun.loft([ring(cy - hdir * h, hax, hay, 0.016, 0.016, 12, fn=lambda q: 1 - 0.12 * (math.cos(6 * q) > 0.5))
          for h in (-0.012, 0.03)], cap0="c", cap1="c")
gun.loft([ring(cy + V((0, 0.012, 0.03 + d_)), V((1, 0, 0)), WY, 0.009, 0.02, 8, 4) for d_ in (0, 0.012)], cap0="c", cap1="c")
gun.loft([ring(cy + V((0, 0.03 + 0.006 * i, 0.045 + 0.006 * i)), V((1, 0, 0)), WY, 0.003, 0.006, 6) for i in (0, 1)],
         cap0="c", cap1="c")
gun.finish(dict(rigid="hips"), smooth_angle=35)
grip = Part("RevolverGrip", M["wood"])
g0 = cy + V((0, 0.016, 0.04)); g1 = g0 + V((0, 0.045, 0.06)); gd = (g1 - g0).normalized()
grip.loft([ring(g0.lerp(g1, t) + V((0, 0.006 * math.sin(math.pi * t), 0)), V((1, 0, 0)), gd.cross(V((1, 0, 0))),
                0.0115, 0.017 + 0.004 * t, 8) for t in (0, 0.5, 1)], cap0="c", cap1=tuple(g1 + gd * 0.008))
grip.finish(dict(rigid="hips"), smooth_angle=50)

# =============================================================================
# join, armature, idle
# =============================================================================
def join(objs, name):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = bpy.context.view_layer.objects.active
    ob.name = ob.data.name = name
    return ob
body = join(PARTS, "Holly")
PARTS.clear()

arm_data = bpy.data.armatures.new("Rig")
rig = bpy.data.objects.new("Holly_Rig", arm_data)
bpy.context.scene.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode='EDIT')
eb = {}
for name, (h, t) in JV.items():
    bone = arm_data.edit_bones.new(name); bone.head, bone.tail = h, t; bone.roll = 0; eb[name] = bone
for c, p in PARENT.items():
    eb[c].parent = eb[p]
    eb[c].use_connect = (V(eb[c].head) - V(eb[p].tail)).length < 1e-4
bpy.ops.object.mode_set(mode='OBJECT')
body.parent = rig
mod = body.modifiers.new("Armature", 'ARMATURE'); mod.object = rig

act = bpy.data.actions.new("Idle"); act.use_fake_user = True
rig.animation_data_create(); rig.animation_data.action = act
for pb in rig.pose.bones: pb.rotation_mode = 'QUATERNION'
def local_rot(bone, world_q):
    m = rig.data.bones[bone].matrix_local.to_3x3()
    return (m.inverted() @ world_q.to_matrix() @ m).to_quaternion()
def e(x=0, y=0, z=0):
    return (Matrix.Rotation(math.radians(z), 3, 'Z') @ Matrix.Rotation(math.radians(y), 3, 'Y') @
            Matrix.Rotation(math.radians(x), 3, 'X')).to_quaternion()
L = 72  # frames at 24 fps = 3 s loop
def key(bone, f, q=None, loc=None):
    pb = rig.pose.bones[bone]
    if q is not None: pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f)
    if loc is not None: pb.location = loc; pb.keyframe_insert("location", frame=f)
for f in range(0, L + 1, 12):
    t = f / L * TAU
    key("chest", f, q=local_rot("chest", e(x=1.5 * math.sin(t * 2))))
    key("hips", f, q=local_rot("hips", e(y=2.0 * math.sin(t))), loc=(0, 0.008 * math.sin(t), 0))
    key("head", f, q=local_rot("head", e(x=3 * math.sin(t + 1), z=6 * math.sin(t))))
    for s, x in (("L", 1), ("R", -1)):
        sw = 2 * math.sin(t * 2 + (0 if s == "L" else 1))
        key(f"upper_arm.{s}", f, q=local_rot(f"upper_arm.{s}", e(x=sw, y=33 * x)))
        key(f"forearm.{s}", f, q=local_rot(f"forearm.{s}", e(x=-8)))
scene = bpy.context.scene
scene.render.fps = 24; scene.frame_start = 0; scene.frame_end = L
rig.animation_data.action = None     # the .blend shows the A-pose rest

# =============================================================================
# guitar prop: offset body, pickguard, pickups, bridge, knobs, neck, frets,
# headstock + tuners, strings, strap
# =============================================================================
REMAP = False
def inset(pts, d):
    c = sum(pts, V((0, 0))) / len(pts)
    return [c + (p - c) * (1 - d) for p in pts]
def slab(p, outline, y0, y1, bev=0.0):
    """Extrude an XZ outline between y0 (front) and y1, optionally bevelled, n-gon caps."""
    o3 = lambda pts, y: [V((q.x, y, q.y)) for q in pts]
    if bev: rs = [o3(inset(outline, bev), y0), o3(outline, y0 + 0.004), o3(outline, y1 - 0.004), o3(inset(outline, bev), y1)]
    else: rs = [o3(outline, y0), o3(outline, y1)]
    p.loft(rs)
    xs = [q.x for q in outline]; zs = [q.y for q in outline]
    for vv, flip in ((p.last[0], True), (p.last[-1], False)):
        f = p.bm.faces.new(vv[::-1] if flip else vv)
        for l in f.loops:
            l[p.uv].uv = ((l.vert.co.x - min(xs)) / (max(xs) - min(xs)), (l.vert.co.z - min(zs)) / (max(zs) - min(zs)))
GW = (190, 110, 52)
gtex = canvas(256, 256, GW)
for y in range(256): gtex[y] *= 0.92 + 0.08 * math.sin(y * 0.35 + 3 * math.sin(y * 0.05))
gtex = grain(gtex + cloud(256, 256, 32, 14)[..., None], 6)
lin = np.linspace(0, 1, 256)
burst = np.clip(np.sqrt((lin[None, :] - 0.5) ** 2 + (lin[:, None] - 0.5) ** 2) * 2 - 0.55, 0, 1)
gtex = gtex * (1 - 0.45 * burst[..., None])
pgt = flat(64, 64, (238, 232, 216), 4, 16, 6)
pick = flat(64, 16, (236, 230, 210), 4, 8, 4)
for i in range(6): pick[6:10, 6 + i * 10:9 + i * 10] = (150, 150, 155)
NECK0, NECK1 = 0.29, 0.92
def fret_z(n): return (NECK1 - 0.01) - (NECK1 - NECK0 - 0.05) * (1 - 2 ** (-n / 12)) / (1 - 2 ** (-22 / 12))
fret_t = flat(64, 512, (216, 172, 112), 6, 8, 10)
for n in (3, 5, 7, 9, 12, 15, 17):
    zc = (fret_z(n) + fret_z(n - 1)) / 2
    paint(fret_t, ell(64, 512, 32, (1 - (zc - NECK0) / (NECK1 - NECK0)) * 511, 4, 4), (40, 30, 25))
GM = dict(body=make_mat("GuitarBody", tx("tx_guitar_body", gtex), rough=0.3),
          pg=make_mat("Pickguard", tx("tx_pickguard", pgt), rough=0.4),
          pick=make_mat("Pickup", tx("tx_pickup", pick), rough=0.5),
          neck=make_mat("GuitarNeck", tx("tx_guitar_neck", fret_t), rough=0.5),
          black=make_mat("Knob", None, (30, 28, 30), rough=0.4),
          strap=make_mat("Strap", tx("tx_strap", leather)))
gpts = [(0, 0), (0.1, 0.012), (0.155, 0.06), (0.165, 0.13), (0.132, 0.2), (0.122, 0.25), (0.15, 0.31), (0.152, 0.385),
        (0.128, 0.4), (0.1, 0.36), (0.06, 0.31), (0.025, 0.298), (-0.025, 0.3), (-0.06, 0.325), (-0.09, 0.4),
        (-0.112, 0.445), (-0.138, 0.438), (-0.142, 0.37), (-0.122, 0.285), (-0.132, 0.22), (-0.165, 0.14),
        (-0.155, 0.058), (-0.1, 0.012)]
gb = Part("GuitarBody", GM["body"]); slab(gb, catmull([V(p) for p in gpts], 3), -0.022, 0.022, bev=0.03)
gb.finish(smooth_angle=50, recalc=False)
pg_ = Part("Pickguard", GM["pg"])
slab(pg_, catmull([V(p) for p in [(-0.03, 0.03), (0.07, 0.04), (0.115, 0.12), (0.1, 0.2), (0.11, 0.27), (0.05, 0.29),
                                   (-0.03, 0.29), (-0.08, 0.31), (-0.11, 0.24), (-0.1, 0.12)]], 3), -0.0245, -0.022)
pg_.finish(smooth_angle=30, recalc=False)
pk = Part("Pickups", GM["pick"])
for z, ang in ((0.115, 0.15), (0.175, 0.0), (0.235, 0.0)):
    pk.loft([ring(V((0.0, -0.025 - 0.004 * i, z)), V((math.cos(ang), 0, math.sin(ang))), V((-math.sin(ang), 0, math.cos(ang))),
                  0.036, 0.009, 10, 5) for i in (0, 1)], cap0="c", cap1="c")
pk.finish(smooth_angle=30)
gs = Part("Hardware", M["steel"])
gs.loft([ring((0, -0.024 - 0.006 * i, 0.07), V((1, 0, 0)), V((0, 0, 1)), 0.04, 0.012, 8, 6) for i in (0, 1)], cap0="c", cap1="c")
for bp in ((0.0, 0.0, -0.003), (-0.115, 0.0, 0.44)):
    gs.loft([ring(V(bp) + V((0, 0, 0.006 * i)), V((1, 0, 0)), WY, 0.005, 0.005, 6) for i in (0, 1)], cap0="c", cap1="c")
gs.loft([ring((0.13 + 0.008 * i, -0.012, 0.05), WY, V((0, 0, 1)), 0.012, 0.012, 8) for i in (0, 1)], cap0="c", cap1="c")
for n in range(1, 23):
    z = fret_z(n); w = 0.0215 + 0.005 * (z - NECK0) / (NECK1 - NECK0)
    gs.loft([[V((-w, -0.026, z - 0.0008)), V((w, -0.026, z - 0.0008)), V((w, -0.0275, z)), V((-w, -0.0275, z))],
             [V((-w, -0.026, z + 0.0008)), V((w, -0.026, z + 0.0008)), V((w, -0.0275, z + 0.0004)), V((-w, -0.0275, z + 0.0004))]],
            cap0="c", cap1="c")
for i in range(6):
    z = 0.95 + i * 0.03; x = 0.026 + 0.002 * i
    gs.loft([ring((x - 0.004, -0.024 - h, z), V((1, 0, 0)), V((0, 0, 1)), 0.004, 0.004, 6) for h in (0, 0.012)], cap0="c", cap1="c")
    gs.loft([ring((x + 0.006 + h, -0.017, z), WY, V((0, 0, 1)), 0.006, 0.009, 6) for h in (0, 0.012)], cap0="c", cap1="c")
for i in range(6):
    a_, b_ = V((-0.026 + i * 0.0104, -0.032, 0.07)), V((-0.017 + i * 0.0068, -0.0285, NECK1))
    gs.loft([ring(a_.lerp(b_, t), V((1, 0, 0)), WY, 0.0006, 0.0006, 4) for t in (0, 1)])
gs.finish(smooth_angle=30)
kn = Part("Knobs", GM["black"])
for kx, kz in ((0.085, 0.07), (0.1, 0.105), (0.098, 0.14)):
    kn.loft([ring((kx, -0.025 - h, kz), V((1, 0, 0)), V((0, 0, 1)), r, r, 10) for h, r in ((0, 0.01), (0.012, 0.008))],
            cap0="c", cap1="c")
kn.loft([ring((0.08, -0.025 - h, 0.2), V((1, 0, 0)), V((0, 0, 1)), 0.003, 0.003, 6) for h in (0, 0.014)], cap0="c", cap1="c")
kn.finish(smooth_angle=40)
nk = Part("Neck", GM["neck"])
nrs = []
for t in np.linspace(0, 1, 8):
    z = NECK0 + (NECK1 - NECK0) * t; w = 0.0215 + 0.005 * t
    nrs.append([V((w, -0.026, z)), V((-w, -0.026, z))] +
               [V((-w * math.cos(math.pi * i / 6), -0.016 + 0.018 * math.sin(math.pi * i / 6), z)) for i in range(1, 6)])
nk.loft(nrs, cap0="c")
nk.finish(smooth_angle=50)
hs = Part("Headstock", GM["neck"])
slab(hs, catmull([V(p) for p in [(-0.022, 0.92), (0.03, 0.915), (0.04, 0.96), (0.03, 1.08), (0.045, 1.12), (0.02, 1.13),
                                  (-0.012, 1.1), (-0.02, 1.0)]], 3), -0.024, -0.011, bev=0.04)
hs.finish(smooth_angle=40, recalc=False)
sp = Part("Strap", GM["strap"])
pts = catmull([V((0.0, 0.005, -0.002)), V((-0.03, 0.06, 0.0)), V((-0.08, 0.12, 0.05)), V((-0.13, 0.12, 0.22)),
               V((-0.135, 0.07, 0.38)), V((-0.118, 0.01, 0.445))], 4, closed=False)
srs = []
for i, p in enumerate(pts):
    tg = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
    side = tg.cross(V((1, 0, 0))).normalized()
    srs.append([p + side * 0.022, p - side * 0.022])
sp.loft(srs, closed=False, v_tile=4)
spo = sp.finish(recalc=False); solidify(spo, 0.003)
guitar = join(list(PARTS), "Holly_Guitar")

# =============================================================================
# save + export
# =============================================================================
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(SRC, "holly.blend"))
def export_sel(objs, path, animations):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, export_format='GLB', use_selection=True, export_apply=True,
                              export_animations=animations, export_image_format='AUTO', export_yup=True)
rig.animation_data.action = act
export_sel([rig, body], os.path.join(OUT, "characters", "holly.glb"), True)
rig.animation_data.action = None
export_sel([guitar], os.path.join(OUT, "characters", "holly_guitar.glb"), False)
tris = lambda o: sum(len(p.vertices) - 2 for p in o.data.polygons)
zs = [v.co.z for v in body.data.vertices]
print("HOLLY tris:", tris(body), "verts:", len(body.data.vertices), "guitar tris:", tris(guitar),
      "materials:", len(body.data.materials), "unweighted:", sum(1 for v in body.data.vertices if not v.groups),
      "top z: %.3f" % max(zs))

# =============================================================================
# optional renders: turnaround, face close-up, 3/4 bust, overlay on the reference
# =============================================================================
if TURNAROUND:
    sc = bpy.context.scene
    for eng in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: sc.render.engine = eng; break
        except TypeError: pass
    sc.view_settings.view_transform = "Standard"
    world = bpy.data.worlds.new("W"); sc.world = world; world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.93, 0.86, 0.64, 1); bg.inputs[1].default_value = 0.8
    for rot, en in (((50, 0, -30), 3.2), ((60, 0, 150), 1.0)):
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", 'SUN'))
        sun.data.energy = en; sun.rotation_euler = [math.radians(r) for r in rot]
        sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = 'ORTHO'; sc.collection.objects.link(cam); sc.camera = cam
    tmp = os.path.join(bpy.app.tempdir, "holly_view.png")
    def shot(target, ang, scale, w, h, elev=0.0):
        a = math.radians(ang)
        d = V((-math.sin(a), -math.cos(a), math.tan(math.radians(elev))))
        cam.location = target + d.normalized() * 5
        cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler()
        cam.data.ortho_scale = scale
        sc.render.resolution_x, sc.render.resolution_y = w, h
        sc.render.filepath = tmp
        bpy.ops.render.render(write_still=True)
        im = bpy.data.images.load(tmp, check_existing=False)
        px = np.array(im.pixels[:], dtype=np.float32).reshape(h, w, 4).copy()
        bpy.data.images.remove(im); return px
    def save(px, name):
        h, w = px.shape[:2]
        out = bpy.data.images.new(name, w, h, alpha=True)
        out.pixels.foreach_set(px.ravel())
        os.makedirs(os.path.join(ROOT, "docs", "renders"), exist_ok=True)
        out.filepath_raw = os.path.join(ROOT, "docs", "renders", name); out.file_format = 'PNG'; out.save()
    guitar.location = (0.5, -0.05, 0.0); guitar.rotation_euler = (0, math.radians(-14), 0)
    save(np.concatenate([shot(V((0, 0, 0.92)), ang, 2.0, 600, 1000) for ang in (0, 45, 90, 180)], axis=1),
         "holly-turnaround.png")
    guitar.hide_render = True
    hz = remap(V((0, 0, 1.585)), True).z
    fz = remap(px_to_base(0, 420, 52), True).z
    save(np.concatenate([shot(V((0, 0, fz)), ang, 0.27, 600, 640, elev=2) for ang in (0, 35, 90)], axis=1), "holly-face.png")
    save(shot(V((0, 0, hz - 0.12)), 35, 0.62, 800, 900, elev=6), "holly-bust.png")
    # overlay: the front reference scaled by head height (126 px = 0.18 m), chin to chin
    ref = bpy.data.images.load(os.path.join(REF, "Holly_front.jpeg"))
    rw, rh = ref.size
    refpx = np.array(ref.pixels[:], dtype=np.float32).reshape(rh, rw, 4)
    mpp = PROPORTIONS["head"] / 126.0
    chin_z = remap(V((0, 0, 1.482)), True).z
    zc = chin_z - (rh / 2 - 275) * mpp          # ref chin row 275 (from the top)
    xc = (385 - rw / 2) * mpp                   # ref face centre column 385
    sc.render.film_transparent = True
    mpx = shot(V((-xc, 0, zc)), 0, rh * mpp, rw, rh)
    a_ = mpx[..., 3:4]
    over = refpx.copy()
    over[..., :3] = refpx[..., :3] * (1 - 0.5 * a_) + mpx[..., :3] * 0.5 * a_
    save(over, "holly-overlay.png")
    # side overlay: Holly_side.png at the same scale, chin front (462, 237.5) on the model's chin
    side = bpy.data.images.load(os.path.join(REF, "Holly_side.png")); sw, sh_ = side.size
    spx = np.array(side.pixels[:], dtype=np.float32).reshape(sh_, sw, 4)
    cf = remap(px_to_base(0, 462, 3.5), True)
    mpx = shot(V((0, cf.y + (462 - sw / 2) * mpp, cf.z - (sh_ / 2 - 237.5) * mpp)), 90, sh_ * mpp, sw, sh_)
    a_ = mpx[..., 3:4]
    over = spx.copy()
    over[..., :3] = spx[..., :3] * (1 - 0.5 * a_) + mpx[..., :3] * 0.5 * a_
    save(over, "holly-overlay-side.png")
    print("HOLLY renders written")
