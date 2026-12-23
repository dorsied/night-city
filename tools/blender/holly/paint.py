"""Hand-painted look without hand painting: every texel knows its 3D position, and the surface is
covered with thousands of overlapping brush strokes. Each stroke takes one colour (sampled at its
centre from the material, soft baked light and ambient occlusion), so edges stay loose like paint."""
import bpy, math, numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree
from scipy.spatial import cKDTree
from scipy import ndimage as ndi
rng = np.random.default_rng(3)
hexc = lambda h: np.array([int(h[i:i + 2], 16) for i in (0, 2, 4)]) / 255.0


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, t):
    t = np.asarray(t, float); t = t[..., None] if t.ndim else t; return a * (1 - t) + b * t


class Noise:
    """Cheap smooth 3D value noise."""
    def __init__(s, seed=0): s.g = np.random.default_rng(seed).random((32, 32, 32))
    def __call__(s, p, f): return ndi.map_coordinates(s.g, (np.asarray(p) * f).T % 32, order=1, mode='grid-wrap')
NZ = Noise(1); NZ2 = Noise(2)


def raster(ob, size, attrs):
    """Rasterises per-corner attributes into UV space. attrs: name -> (loops, k) array."""
    me = ob.data; me.calc_loop_triangles(); n = len(me.loop_triangles)
    tl = np.empty(n * 3, int); me.loop_triangles.foreach_get("loops", tl); tl = tl.reshape(-1, 3)
    uv = np.empty(len(me.loops) * 2); me.uv_layers["Atlas"].data.foreach_get("uv", uv); uv = uv.reshape(-1, 2) * size - .5
    K = sum(a.shape[1] for a in attrs.values()); A = np.concatenate(list(attrs.values()), 1)
    out = np.zeros((size, size, K), np.float32); hit = np.zeros((size, size), bool)
    for t in tl:
        p = uv[t]; x0, y0 = np.maximum(np.floor(p.min(0)).astype(int), 0); x1, y1 = np.minimum(np.ceil(p.max(0)).astype(int) + 1, size)
        if x1 <= x0 or y1 <= y0: continue
        (ax, ay), (bx, by), (cx, cy) = p; den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        if abs(den) < 1e-12: continue
        X, Y = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1))
        u = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den; v = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den; w = 1 - u - v
        e = -.02; m = (u >= e) & (v >= e) & (w >= e)
        if not m.any(): continue
        a = A[t]; q = u[m][:, None] * a[0] + v[m][:, None] * a[1] + w[m][:, None] * a[2]
        yy, xx = Y[m], X[m]; out[yy, xx] = q; hit[yy, xx] = True
    r = {}; k = 0
    for nme, a in attrs.items(): r[nme] = out[..., k:k + a.shape[1]]; k += a.shape[1]
    return hit, r


def corner(ob):
    """Per-corner position, normal, curvature, part id, face coordinates and cloth coordinates."""
    me = ob.data; nl = len(me.loops); li = np.empty(nl, int); me.loops.foreach_get("vertex_index", li)
    v = np.empty(len(me.vertices) * 3); me.vertices.foreach_get("co", v); v = v.reshape(-1, 3)
    n = np.empty(len(v) * 3); me.vertices.foreach_get("normal", n); n = n.reshape(-1, 3)
    e = np.empty(len(me.edges) * 2, int); me.edges.foreach_get("vertices", e); e = e.reshape(-1, 2)
    s = np.zeros_like(v); c = np.zeros(len(v)); l = np.zeros(len(v))
    for a, b in ((0, 1), (1, 0)):
        d = v[e[:, b]] - v[e[:, a]]; np.add.at(s, e[:, a], d); np.add.at(c, e[:, a], 1); np.add.at(l, e[:, a], np.linalg.norm(d, axis=1))
    cur = -np.einsum('ij,ij->i', s, n) / np.maximum(l, 1e-9)                     # + convex, - concave
    for _ in range(2):
        q = np.zeros(len(v)); np.add.at(q, e[:, 0], cur[e[:, 1]]); np.add.at(q, e[:, 1], cur[e[:, 0]]); cur = .5 * cur + .5 * q / np.maximum(c, 1)
    pid = np.empty(len(me.polygons), int); me.polygons.foreach_get("material_index", pid)
    lt = np.empty(len(me.polygons), int); me.polygons.foreach_get("loop_total", lt)
    aux = np.zeros((nl, 2)); me.uv_layers["UVMap"].data.foreach_get("uv", (x := np.empty(nl * 2))); aux = x.reshape(-1, 2)
    fc = np.zeros((nl, 3))
    if "face_co" in me.attributes: q = np.empty(len(v) * 3); me.attributes["face_co"].data.foreach_get("vector", q); fc = q.reshape(-1, 3)[li]
    return dict(P=v[li], N=n[li], C=cur[li][:, None], I=np.repeat(pid, lt)[:, None].astype(float), A=aux, F=fc)


def occlusion(P, N, bvh, dist=.16, rays=18):
    """Cosine-ish ambient occlusion at points."""
    r = np.random.default_rng(5); out = np.empty(len(P)); D = r.normal(size=(512, 3)); D /= np.linalg.norm(D, axis=1)[:, None]
    for i, (p, n) in enumerate(zip(P, N)):
        d = D[(i * 7 + np.arange(rays) * 29) % 512] + n * 1.05; o = V(p + n * .0025); h = 0.0
        for q in d:
            x = bvh.ray_cast(o, V(q), dist)[3]
            if x is not None: h += 1 - (x / dist) * .6
        out[i] = 1 - h / rays
    return out


KEY = np.array([-.42, -.62, .66]); KEY /= np.linalg.norm(KEY)
SHADOW = np.array([.44, .40, .56]); LIGHT = np.array([1.10, 1.03, .92])


def light(col, N, ao, cur, strength):
    """Bakes a soft, warm key and cool shadow so the texture reads as painted form."""
    l = smooth(-.75, .85, N @ KEY) * (.35 + .65 * smooth(.25, .95, ao)); up = .5 + .5 * N[:, 2]
    k = mix(np.broadcast_to(SHADOW, col.shape), np.broadcast_to(LIGHT, col.shape), l)
    k = k * (.88 + .16 * up)[:, None]
    c = col * mix(np.ones_like(k), k, np.full(len(col), strength))
    c = mix(c, np.minimum(c * 1.35 + .05, 1), np.clip(cur * 2.2, 0, .55)); c = mix(c, c * np.array([.55, .45, .55]), np.clip(-cur * 2.2, 0, .6))
    return c * (.55 + .45 * smooth(.05, .75, ao))[:, None]


def strokes(img, hit, G, mask, color, flow, length, width, density, opacity, bvh, strength, jitter=.05, seed=0, soft=False, floor=0.0):
    """One pass of strokes over the texels in mask."""
    r = np.random.default_rng(seed); yy, xx = np.nonzero(mask); P = G["P"][yy, xx].astype(float); N = G["N"][yy, xx].astype(float)
    if len(P) == 0: return
    # texel area in 3D, so stroke density is even no matter how the UVs are packed
    a = G["area"][yy, xx]; cnt = int(min(density * a.sum() / (length * width), 90000)); pick = r.choice(len(P), max(cnt, 4), p=a / a.sum())
    c = P[pick]; n = N[pick]; n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    d = flow(c, n, G["A"][yy, xx][pick]); d = d + r.normal(size=d.shape) * .28; d -= n * np.einsum('ij,ij->i', d, n)[:, None]; d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
    s = np.cross(n, d); ao = np.maximum(occlusion(c, n, bvh), floor)
    cv = G["C"][yy, xx][pick][:, 0]
    if soft: ao = np.maximum(.42 + .58 * ao, .86 * ((G["F"][yy, xx][pick][:, 1] < -.095) & (G["F"][yy, xx][pick][:, 2] < 1.52) & (G["F"][yy, xx][pick][:, 2] > 1.436))); cv = cv * .12; jitter = jitter * .5                         # skin stays clean
    col = color({k: G[k][yy, xx][pick] for k in "PNCAFI"}); col = light(col, n, ao, cv, strength)
    col = np.clip(col * (1 + r.normal(size=(len(c), 1)) * jitter) + r.normal(size=(len(c), 3)) * jitter * .28, 0, 1)
    size = r.uniform(.7, 1.3, len(c)); pr = r.random(len(c)); ph = r.random(len(c)) * 50
    k = 9; tree = cKDTree(c); cur = img[yy, xx]
    for i in range(0, len(P), 400000):
        q = P[i:i + 400000]; dd, ii = tree.query(q, k=k, workers=-1); o = np.argsort(pr[ii], axis=1); ii = np.take_along_axis(ii, o, 1); b = cur[i:i + 400000]
        nq = N[i:i + 400000]
        for j in range(k):
            z = ii[:, j]; e = q - c[z]; u = np.einsum('ij,ij->i', e, d[z]) / (length * size[z] * .5); w = np.einsum('ij,ij->i', e, s[z]) / (width * size[z] * .5)
            br = NZ.g[(w * 5 + ph[z]).astype(int) % 32, (u * 1.2 + ph[z] * 3).astype(int) % 32, 3]              # bristles
            ed = np.abs(w) + .30 * br + np.maximum(np.abs(u) - .55, 0) * 1.5
            al = (1 - smooth(.72, 1.0, ed)) * opacity * (.72 + .28 * br) * (np.einsum('ij,ij->i', nq, n[z]) > .3)
            b = mix(b, col[z] * (.965 + .07 * br)[:, None], al)
        cur[i:i + 400000] = b
    img[yy, xx] = cur


def pad(img, hit, px=12):
    d, (iy, ix) = ndi.distance_transform_edt(~hit, return_indices=True); m = d < px * 4
    img[m] = img[iy[m], ix[m]]; return img


def save(name, img, path):
    from PIL import Image
    a = (np.clip(img, 0, 1) * 255 + .5).astype(np.uint8)[::-1]; Image.fromarray(a).save(path)
    im = bpy.data.images.load(path, check_existing=False); im.name = name; im.pack(); return im


# ---------------------------------------------------------------- materials
SKIN = hexc("e2a98a"); BLUSH = hexc("cf6a57"); LIP = hexc("8f3a3a"); HAIRC = hexc("1d1826")


def seg2(p, pts):
    """Distance to a 2D polyline and the parameter along it."""
    best = np.full(len(p), 9.0); par = np.zeros(len(p)); m = len(pts) - 1
    for i in range(m):
        a, b = np.array(pts[i]), np.array(pts[i + 1]); d = b - a; t = np.clip((p - a) @ d / (d @ d), 0, 1); q = np.linalg.norm(p - a - t[:, None] * d, axis=1)
        w = q < best; best = np.where(w, q, best); par = np.where(w, (i + t) / m, par)
    return best, par


def skin_base(g, eye):
    F = g["F"]; x, y, z = F.T; c = np.broadcast_to(SKIN, F.shape).copy(); ax = np.abs(x); face = (z > 1.42) & (y < -.03)
    c *= (.98 + .04 * NZ(F, 60))[:, None]
    g2 = lambda cx, cz, rx, rz: np.exp(-(((ax - cx) / rx) ** 2 + ((z - cz) / rz) ** 2))
    c = mix(c, BLUSH, np.where(face, .50 * g2(.040, 1.506, .017, .011), 0))                                       # cheeks
    c = mix(c, BLUSH, np.where(face, .42 * g2(0, 1.506, .009, .008), 0))                                          # nose tip
    c = mix(c, hexc("f2c9a6"), np.where(face, .38 * g2(0, 1.585, .035, .025), 0))                                 # warm forehead
    c = mix(c, hexc("b07a78"), np.where(face, .16 * smooth(1.462, 1.432, z), 0))                                  # cool jaw
    c = mix(c, hexc("8d4b50"), np.where(face, .55 * np.exp(-(((ax - eye[0]) / .020) ** 2 + ((z - eye[2] - .0105) / .0065) ** 2)), 0))   # lid shadow
    c = mix(c, hexc("a5605e"), np.where(face, .30 * np.exp(-(((ax - eye[0]) / .018) ** 2 + ((z - eye[2] + .012) / .005) ** 2)), 0))
    ear = (ax > .066) & (z > 1.47) & (z < 1.55); c = mix(c, BLUSH, np.where(ear, .35, 0))
    return c


def skin_detail(img, hit, G, eye):
    """Crisp accents over the strokes: brows, lips, lid line, a beauty mark."""
    F = G["F"]; m = hit & (F[..., 2] > 1.42) & (F[..., 1] < -.06); yy, xx = np.nonzero(m); f = F[yy, xx].astype(float); c = img[yy, xx]
    x, y, z = f.T; ax = np.abs(x); q = np.c_[ax, z]; n = NZ(f, 900); lum = np.clip(c @ np.array([.3, .5, .2]) / .62, .35, 1.15)[:, None]
    # lips: a cupid's bow above the parting line and a fuller lower lip
    zc = 1.4683 + .0016 * (x / .02) + .0006 * np.cos(x * 260)                                                    # parting line rises on her left
    hw = .0196; k = np.clip(ax / hw, 0, 1); top = .0078 * (1 - k ** 1.7) * (1 - .20 * np.exp(-(x / .0028) ** 2)); bot = .0092 * (1 - k ** 2.2)
    up = smooth(top + .0007, top - .0005, z - zc) * (z > zc) * (k < 1); lo = smooth(bot + .0010, bot - .0008, zc - z) * (z <= zc) * (k < 1)
    fr = y < -.10
    c = mix(c, LIP * .86 * lum, .80 * up * fr); c = mix(c, hexc("a84a44") * lum, .78 * lo * fr)
    c = mix(c, hexc("e8a093"), .40 * np.exp(-(((x + .004) / .006) ** 2 + ((z - zc + .0042) / .0014) ** 2)) * fr)
    c = mix(c, hexc("3b1420"), .8 * np.exp(-((z - zc) / .0006) ** 2) * (k < 1.0) * fr)
    # brows: tapered, slightly raised on her left
    lift = np.where(x > 0, .0022, -.0004)
    d, t = seg2(np.c_[ax, z - lift], [(.0125, 1.5495), (.022, 1.5535), (.034, 1.5570), (.045, 1.5565), (.053, 1.5520)])
    w = .0025 * (1 - .80 * t ** 1.6) * (.75 + .5 * smooth(0, .15, t)); a = smooth(w * 1.25, w * .65, d + (n - .5) * .0011)
    c = mix(c, HAIRC * 1.15, .93 * a * fr)
    # nostril depth and the shadow under the nose
    c = mix(c, hexc("5a2028"), .55 * np.exp(-(((ax - .0078) / .0042) ** 2 + ((z - 1.4985) / .0022) ** 2)) * (y < -.13))
    # highlight on nose bridge and tip
    c = mix(c, hexc("ffe0c4"), .50 * np.exp(-(((x + .0015) / .0022) ** 2 + ((z - 1.5095) / .0038) ** 2)) * (y < -.15))
    c = mix(c, hexc("ffdcbc"), .28 * np.exp(-(((x + .001) / .0022) ** 2 + ((z - 1.527) / .010) ** 2)) * fr)
    img[yy, xx] = c


def eye_tex(size=512):
    """Planar eye: u, v in [-1, 1] over the front of the eyeball."""
    y, x = np.mgrid[1:-1:size * 1j, -1:1:size * 1j]; r = np.hypot(x, y); a = np.arctan2(y, x); n = NZ2(np.c_[np.cos(a).ravel() * 3, np.sin(a).ravel() * 3, r.ravel()], 5).reshape(r.shape)
    c = np.broadcast_to(hexc("e9ddd0"), (size, size, 3)).copy(); c = mix(c, hexc("c99a90"), .5 * smooth(.6, 1, r)); R = .54
    ir = mix(np.broadcast_to(hexc("1f5a35"), c.shape), hexc("74a85a"), np.clip(smooth(.45, -.55, y) * .85 + .35 * (n - .5), 0, 1)); ir = mix(ir, hexc("b9c56a"), .55 * np.exp(-((r - .30) / .07) ** 2) * (.4 + n))
    ir = mix(ir, hexc("0b1d18"), smooth(.38, .54, r + .05 * (n - .5))); c = mix(c, ir, smooth(R + .015, R - .015, r))
    c = mix(c, hexc("07070c"), smooth(.265, .235, r)); c = mix(c, c * hexc("4b3a55"), .85 * smooth(.02, .55, y))                       # lid shadow
    c = mix(c, np.ones(3), smooth(.115, .085, np.hypot((x + .20) * 1.0, (y - .13) * 1.1))); c = mix(c, hexc("cfe9b0"), .7 * smooth(.09, .05, np.hypot(x - .22, y + .26)))
    return c[::-1]


def plaid(g):
    """Ochre shepherd's check in the cloth's own coordinates (metres)."""
    a = (g["A"] - .5) * 1.5; r = math.radians(45); u = a[:, 0] * math.cos(r) - a[:, 1] * math.sin(r); v = a[:, 0] * math.sin(r) + a[:, 1] * math.cos(r)
    c = np.broadcast_to(hexc("bd8747"), (len(a), 3)).copy(); c = mix(c, hexc("96602f"), .55 * smooth(.35, .75, NZ(g["P"], 14)))
    w = .115
    for q in (u, v):
        s = np.abs((q / w) % 1 - .5) * w; c = mix(c, hexc("8a4a22"), .42 * smooth(.024, .018, s)); c = mix(c, hexc("5c2a18"), .85 * smooth(.0052, .0035, s))
        s2 = np.abs((q / w + .5) % 1 - .5) * w; c = mix(c, hexc("e9c98a"), .55 * smooth(.0034, .0022, s2))
    return c


def noisy(a, b, f=18, k=.8): return lambda g: mix(np.broadcast_to(hexc(a), (len(g["P"]), 3)), hexc(b), k * smooth(.3, .75, NZ(g["P"], f)))


def hair_col(g):
    z = g["P"][:, 2]; n = NZ(g["P"], 70); up = g["N"] @ np.array([-.3, -.45, .84])
    c = mix(np.broadcast_to(hexc("15121d"), (len(z), 3)), hexc("2b2a45"), smooth(.2, .8, up)); c = mix(c, hexc("7286b8"), .75 * smooth(.62, .92, up + .30 * (n - .5)) * smooth(.4, .7, n))
    return mix(c, hexc("4a2238"), .45 * smooth(.1, -.5, up))


def fur_col(g):
    n = NZ(g["P"], 60); return mix(mix(np.broadcast_to(hexc("ece2cd"), (len(n), 3)), hexc("b59a86"), .75 * smooth(.45, .85, n)), hexc("8d7f95"), .4 * smooth(.02, -.12, g["C"][:, 0]))


def pants_col(g):
    P = g["P"]; c = mix(np.broadcast_to(hexc("5a3a2e"), P.shape), hexc("38232a"), .7 * smooth(.35, .75, NZ(P, 16)))
    return mix(c, hexc("8d6246"), .40 * np.exp(-((P[:, 2] - .60) / .09) ** 2) * (g["N"][:, 1] < -.2) + .25 * smooth(.16, .04, P[:, 2]))          # worn knees, dusty hems


vert = lambda c, n, a: np.tile((0, 0, -1.0), (len(c), 1)) + .02
def around(cx, cy): return lambda c, n, a: np.c_[-(c[:, 1] - cy), c[:, 0] - cx, np.zeros(len(c))]
def facef(c, n, a): return np.cross(n, np.tile((0, 0, 1.0), (len(c), 1))) + np.c_[np.zeros((len(c), 2)), -.55 * np.ones(len(c))]
