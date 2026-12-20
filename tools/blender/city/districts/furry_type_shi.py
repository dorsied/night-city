"""District: furry_type_shi. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# FURRY TYPE SHI: bright, moderately expensive. Soft rounded pastel towers (no sharp
# corners), stepped terraces with green roofs and roof trees, light pastel paving,
# blossom-tree boulevards and the convention park: lawn, the bean, a shell stage,
# a ring of booths with bunting, a giant mascot statue and the fox hologram.
# Facades come from the facade kit (real recessed windows, balconies, shop fronts
# with striped awnings); tiers have chunky cornices with closed undersides.
# =====================================================================================
GLOW = 0.22   # self-glow of the dome (the old facade textures are only kept for core.R order)


def pastel(name, wall, glass, **kw):
    """fac_mat facade whose albedo also feeds a faint emission (pastel daylight feel)."""
    m = fac_mat(name, wall, glass, **kw)
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = GLOW
    return m


_TR = np.random.default_rng(2718)   # own stream: never shifts the street layout (core.R)


def ptex(name, col, noise=8, **kw):
    """Plain-colour material with a tiny noise texture, so city_look.gd maps it to a
    PBR scan by the keyword in its name (Metal, Wood, Awn, Stone, ...)."""
    a = np.zeros((8, 8, 3)); a[:] = col; a += (_TR.random((8, 8, 1)) - 0.5) * noise
    return mat(name, to_image("tx_" + name, u8(a)), **kw)


def qf(b, pts, m, want):
    """Face with metre UVs, wound so its normal points along `want`."""
    p = np.array(pts, float); n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, want) < 0:
        p = p[::-1]; n = -n
    e1 = p[1] - p[0]; e1 /= max(np.linalg.norm(e1), 1e-9); e2 = np.cross(n / max(np.linalg.norm(n), 1e-9), e1)
    b.face([tuple(q) for q in p], [(float(np.dot(q - p[0], e1)), float(np.dot(q - p[0], e2))) for q in p], m)


def solid(b, x, y, z0, w, d, h, a, m, top=None, bottom=True, sides=(0, 1, 2, 3)):
    """Closed box (side 0 = local -y); faces only where they can be seen."""
    ca, sa = math.cos(a), math.sin(a)
    loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    B = [(x + lx * ca - ly * sa, y + lx * sa + ly * ca) for lx, ly in loc]
    for i in sides:
        j = (i + 1) % 4; L = w if i % 2 == 0 else d
        b.face([(*B[i], z0), (*B[j], z0), (*B[j], z0 + h), (*B[i], z0 + h)], [(0, z0), (L, z0), (L, z0 + h), (0, z0 + h)], m)
    if top is not False:
        b.face([(*q, z0 + h) for q in B], list(loc), top or m)
    if bottom:
        b.face([(*q, z0) for q in B[::-1]], list(loc[::-1]), m)


def rr_ring(x, y, a, w, d, r, cs=3):
    """Rounded-rectangle footprint, CCW; the straight front edge (local -y) is the
    segment starting at index 3 * (cs + 1) - 1."""
    r = max(0.05, min(r, w / 2 - 0.1, d / 2 - 0.1))
    ring = []
    for k, (cx, cy) in enumerate(((w / 2 - r, d / 2 - r), (-w / 2 + r, d / 2 - r), (-w / 2 + r, -d / 2 + r), (w / 2 - r, -d / 2 + r))):
        for j in range(cs + 1):
            t = (k + j / cs) * math.pi / 2
            ring.append(rot(x, y, a, cx + r * math.cos(t), cy + r * math.sin(t)))
    return ring


def drum_ring(x, y, a, r, n=16):
    """Circle footprint, CCW; segment 0 faces local -y (the street)."""
    ph = a - math.pi / 2 - math.pi / n
    return [(x + r * math.cos(ph + 2 * math.pi * k / n), y + r * math.sin(ph + 2 * math.pi * k / n)) for k in range(n)]


def ring_walls(b, ring, z0, h, spec, front=-1, shop=None):
    """Facade-kit walls (real windows, doors, shop fronts) along a footprint ring."""
    n = len(ring)
    for i in range(n):
        P0, P1 = ring[i], ring[(i + 1) % n]
        if math.dist(P0, P1) < 1e-3: continue
        w = kit.Wall(b, P0, P1, z0)
        if shop is not None and i == front and w.L >= 3.0:
            kit.shop_wall(w, z0, h, shop, True)
        else:
            kit.house_wall(w, z0, h, spec, i == front)


def ring_prism(b, inner, outer, z0, z1, m, top_m=None, top_full=True, under=True):
    """Cornice: outer wall, closed underside (annulus inner->outer), roof on top."""
    n = len(outer); up = np.array((0, 0, 1.0))
    for i in range(n):
        j = (i + 1) % n
        o0, o1, i0, i1 = outer[i], outer[j], inner[i], inner[j]
        nrm = np.array((o1[1] - o0[1], -(o1[0] - o0[0]), 0.0))
        if np.linalg.norm(nrm) < 1e-6: continue
        qf(b, [(*o0, z0), (*o1, z0), (*o1, z1), (*o0, z1)], m, nrm)
        if under:
            qf(b, [(*i0, z0), (*i1, z0), (*o1, z0), (*o0, z0)], m, -up)
        if not top_full:
            qf(b, [(*i0, z1), (*i1, z1), (*o1, z1), (*o0, z1)], top_m or m, up)
    if top_full:
        b.poly(list(outer), z1, top_m or m, tile=4.0)


def ring_band(b, outer, z0, z1, m):
    """Outward-facing band (neon strip on a cornice)."""
    n = len(outer)
    for i in range(n):
        o0, o1 = outer[i], outer[(i + 1) % n]
        nrm = np.array((o1[1] - o0[1], -(o1[0] - o0[0]), 0.0))
        if np.linalg.norm(nrm) < 1e-6: continue
        qf(b, [(*o0, z0), (*o1, z0), (*o1, z1), (*o0, z1)], m, nrm)


def parapet(b, outer, inner, z0, h, m):
    """Solid parapet ring: outer face, inner face, coping on top."""
    n = len(outer); up = np.array((0, 0, 1.0))
    for i in range(n):
        j = (i + 1) % n
        nrm = np.array((outer[j][1] - outer[i][1], -(outer[j][0] - outer[i][0]), 0.0))
        if np.linalg.norm(nrm) < 1e-6: continue
        qf(b, [(*outer[i], z0), (*outer[j], z0), (*outer[j], z0 + h), (*outer[i], z0 + h)], m, nrm)
        qf(b, [(*inner[i], z0), (*inner[j], z0), (*inner[j], z0 + h), (*inner[i], z0 + h)], m, -nrm)
        qf(b, [(*inner[i], z0 + h), (*inner[j], z0 + h), (*outer[j], z0 + h), (*outer[i], z0 + h)], m, up)


def tier(b, shape, z0, h, spec, trim, roof, front=-1, shop=None, shop_h=4.5, o=0.35, t=0.45, par=0.9, rim=None):
    """One building tier on footprint shape(offset): shop storey + kit walls, cornice
    with a closed underside, roof, parapet. Returns the roof height."""
    ring = shape(0.0)
    if z0 < 0.5 and h > shop_h + 3:
        ring_walls(b, ring, z0, shop_h, spec, front, shop)
        ring_walls(b, ring, z0 + shop_h, h - shop_h, spec)
    else:
        ring_walls(b, ring, z0, h, spec, front if z0 < 0.5 else -1)
    out = shape(o)
    ring_prism(b, ring, out, z0 + h, z0 + h + t, trim, top_m=roof)
    if rim is not None:
        ring_band(b, shape(o + 0.03), z0 + h + 0.12, z0 + h + t - 0.12, rim)
    if par:
        parapet(b, out, shape(o - 0.22), z0 + h + t, par, trim)
    return z0 + h + t


def awning_striped(b, x, y, a, w, mats, z=3.5, out=1.4, drop=0.4, val=0.22, stripe=0.6):
    """Striped canvas awning (real strips, two colours), closed underside and valance."""
    P = lambda u, v, zz: np.array((*rot(x, y, a, u, v), zz))
    up = np.array((0, 0, 1.0)); fw = np.array((*rot(0, 0, a, 0, -1), 0.0)); sd = np.array((*rot(0, 0, a, 1, 0), 0.0))
    n = max(2, int(round(w / stripe))); sw = w / n; t = 0.05; z1 = z - drop
    for k in range(n):
        u0, u1 = -w / 2 + k * sw, -w / 2 + (k + 1) * sw; m = mats[k % 2]
        qf(b, [P(u0, 0, z), P(u1, 0, z), P(u1, -out, z1), P(u0, -out, z1)], m, up + fw)
        qf(b, [P(u0, 0, z - t), P(u1, 0, z - t), P(u1, -out, z1 - t), P(u0, -out, z1 - t)], m, -up)
        qf(b, [P(u0, -out, z1), P(u1, -out, z1), P(u1, -out, z1 - val), P(u0, -out, z1 - val)], m, fw)
        qf(b, [P(u0, -out + t, z1 - t), P(u1, -out + t, z1 - t), P(u1, -out + t, z1 - val), P(u0, -out + t, z1 - val)], m, -fw)
        qf(b, [P(u0, -out, z1 - val), P(u1, -out, z1 - val), P(u1, -out + t, z1 - val), P(u0, -out + t, z1 - val)], m, -up)
    for s in (-1, 1):
        qf(b, [P(s * w / 2, 0, z), P(s * w / 2, -out, z1), P(s * w / 2, -out, z1 - val), P(s * w / 2, 0, z - t)], mats[0], s * sd)


def ac_unit(b, x, y, z, a, M):
    solid(b, x, y, z, 1.0, 0.75, 0.8, a, M["ac"], bottom=False)
    b.cyl(x, y, z + 0.8, 0.28, 0.06, M["grille"], segs=8)


def solar(b, x, y, z, a, M, n=3):
    """Row of tilted solar panels on legs, closed underside."""
    up = np.array((0, 0, 1.0))
    for k in range(n):
        cx, cy = rot(x, y, a, (k - (n - 1) / 2) * 1.9, 0)
        P = lambda u, v, zz: (*rot(cx, cy, a, u, v), zz)
        qf(b, [P(-0.85, -0.6, z + 0.5), P(0.85, -0.6, z + 0.5), P(0.85, 0.6, z + 1.1), P(-0.85, 0.6, z + 1.1)], M["solar"],
           up + np.array((*rot(0, 0, a, 0, -1), 0.0)))
        qf(b, [P(-0.85, -0.6, z + 0.46), P(0.85, -0.6, z + 0.46), P(0.85, 0.6, z + 1.06), P(-0.85, 0.6, z + 1.06)], M_metal, -up)
        for s in (-1, 1):
            solid(b, *rot(cx, cy, a, s * 0.7, 0.45), z, 0.08, 0.08, 0.95, a, M_metal, top=False, bottom=False)


def roof_stuff(b, p, x, y, a, rw, rd, z, M, leaves, garden):
    """Things on a flat roof inside a (rw x rd) rectangle: garden trees or AC units,
    vents, solar panels, an antenna. Nothing overlaps."""
    used = []
    def spot(fw, fd):
        if rw - 1.2 < fw or rd - 1.2 < fd: return None
        for _ in range(8):
            u, v = R.uniform(-rw / 2 + 0.6 + fw / 2, rw / 2 - 0.6 - fw / 2), R.uniform(-rd / 2 + 0.6 + fd / 2, rd / 2 - 0.6 - fd / 2)
            if all(abs(u - pu) > (fw + pw) / 2 + 0.3 or abs(v - pv) > (fd + pd) / 2 + 0.3 for pu, pv, pw, pd in used):
                used.append((u, v, fw, fd)); return rot(x, y, a, u, v)
        return None
    if garden:
        for _ in range(int(R.integers(2, 5))):
            q = spot(2.0, 2.0)
            if q:
                solid(b, *q, z, 1.6, 1.6, 0.5, a, M["planter"], top=M["garden"], bottom=False)
                tree_soft(p, *q, z + 0.5, 0.55, leaves[int(R.integers(2))])
    else:
        q = spot(5.8, 1.4)
        if q and R.random() < 0.6: solar(b, *q, z, a, M)
        for _ in range(int(R.integers(1, 4))):
            q = spot(1.0, 0.75)
            if q: ac_unit(b, *q, z, a, M)
    for _ in range(int(R.integers(0, 3))):
        q = spot(0.6, 0.6)
        if q:
            b.cyl(*q, z, 0.2, 1.0, M_metal, segs=6, cap=False)
            b.cyl(*q, z + 1.0, 0.34, 0.16, M_metal, segs=6)
    if R.random() < 0.3:
        q = spot(0.4, 0.4)
        if q:
            b.cyl(*q, z, 0.06, 4.5, M_metal, segs=4, cap=False)
            b.sphere(q[0], q[1], z + 4.6, 0.18, M_neon["pink"], segs=4, rings=2)


def park_bench(p, x, y, z, a, M):
    solid(p, x, y, z + 0.42, 1.8, 0.48, 0.07, a, M["bench"])
    solid(p, *rot(x, y, a, 0, 0.22), z + 0.55, 1.8, 0.06, 0.42, a, M["bench"])
    for s in (-1, 1):
        solid(p, *rot(x, y, a, s * 0.75, 0), z, 0.08, 0.48, 0.42, a, M_metal, top=False, bottom=False)


def fu_ad(b, x, y, a, w, d, h, rate, front_len, wide_ok):
    """Screens on main-street fronts: a wide screen on the straight front, or a blade
    sign at the start of the straight front (in the wall margin before the windows)."""
    if R.random() > rate or h < 9 or front_len < 4: return
    if wide_ok and R.random() < 0.5:
        sw = min(front_len * 0.7, 12); sh = sw * 0.5
        z = R.uniform(5.2, max(5.3, min(14, h - 1) - sh))
        px, py = rot(x, y, a, R.uniform(-(front_len - sw) / 2, (front_len - sw) / 2), -d / 2 - 0.3)
        panel(b, px, py, z, a, sw, sh, pick("wide"))
    else:
        bh = min(h - 6, R.uniform(6, 12))
        bx, by = rot(x, y, a, R.choice([-1, 1]) * (front_len / 2 - 0.2), -d / 2 - 1.15)
        panel(b, bx, by, 5.2, a + math.pi / 2, 1.8, bh, pick("tall"), depth=0.4)


def tree_soft(p, x, y, z, s, leaf):
    p.cyl(x, y, z, 0.2 * s, 2.0 * s, M_bark, segs=4)
    p.sphere(x, y, z + 3.0 * s, 1.7 * s, leaf, segs=6, rings=3, scale=(1, 1, 0.8))


def build():
    name = "furry_type_shi"
    pave = mat("FU_Paving", plain("tx_fupave", (196, 188, 184), 12, "hv", step=8, line_c=(176, 166, 166)))
    walk = mat("FU_Walk", plain("tx_fuwalk", (214, 204, 214), 10, "hv", step=4, line_c=(190, 180, 196)))
    c = zone_coll(name); ground(name, c, pave)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    facs = Picker([pastel(f"FU_Facade_{i}", *s_[:2], **(s_[2] if len(s_) > 2 else {})) for i, s_ in enumerate([
        ((246, 210, 196), (120, 140, 160), dict(band=(255, 240, 230))), ((250, 238, 214), (110, 140, 170)),
        ((198, 224, 240), (100, 130, 160), dict(band=(240, 250, 255))), ((204, 236, 218), (100, 140, 140)),
        ((224, 208, 240), (120, 120, 160), dict(band=(245, 240, 255))), ((255, 222, 228), (130, 130, 160)),
        ((255, 240, 200), (120, 140, 160), dict(band=(255, 250, 235)))])])
    shops = shop_pool("FU", [(255, 240, 220), (220, 255, 240), (255, 220, 240)])
    roof_g = mat("FU_RoofGarden", plain("tx_furoof", (96, 150, 92), 26, speck=((150, 200, 120), 0.1)))
    leaves = [mat("FU_LeafMint", plain("tx_fuleafm", (110, 170, 120), 26)),
              mat("FU_LeafBlossom", plain("tx_fuleafb", (236, 170, 200), 22), emit_color=(255, 190, 220), emit=0.15)]
    dome = mat("FU_Dome", color=(244, 236, 246), emit_color=(244, 236, 246), emit=GLOW)
    rims = [M_neon["lav"], M_neon["pink"], M_neon["mint"]]
    pk = W(1720, 920)
    blocks, slots = lay_out(name, dict(block=5000, widths=[16, 12, 9], jitter=0.25, width=(14, 24), depth=(13, 18),
                                       gap=(3, 7), setback=3), Excl([(pk[0], pk[1], 54)]))
    sidewalks(p, blocks, walk)
    # ^ everything above draws from core.R in the same order as before, so the street
    # layout stays put. Facade kit specs for the pastel facades: real recessed windows,
    # per-window balconies on some, ribbon glazing on one, arched heads on another.
    FS = [dict(wall_set="plaster", bay=3.2, win=(0.2, 0.36, 0.8, 0.86), balcony=(255, 244, 236)),
          dict(wall_set="plaster", bay=3.0, win=(0.3, 0.22, 0.7, 0.84), arch=True),
          dict(wall_set="concrete_panels", bay=2.0, ribbon=True, win=(0.03, 0.28, 0.97, 0.8)),
          dict(wall_set="plaster", bay=3.4, win=(0.12, 0.36, 0.88, 0.86), balcony=(240, 250, 245)),
          dict(wall_set="plaster", bay=2.8, win=(0.25, 0.3, 0.75, 0.85)),
          dict(wall_set="concrete_panels", bay=3.6, win=(0.1, 0.28, 0.9, 0.86)),
          dict(wall_set="plaster", bay=3.0, win=(0.22, 0.36, 0.78, 0.86), balcony=(255, 250, 235))]
    WALLS = [((246, 210, 196), (255, 240, 230)), ((250, 238, 214), None), ((198, 224, 240), (240, 250, 255)),
             ((204, 236, 218), None), ((224, 208, 240), (245, 240, 255)), ((255, 222, 228), None), ((255, 240, 200), (255, 250, 235))]
    for m_, (wc, band), kw in zip(facs.m, WALLS, FS):
        kit.register(m_, kit.Spec(wall=wc, band=band, storey=3.4, lit=0.35, **kw))
    for m_, col in zip(shops, [(255, 240, 220), (220, 255, 240), (255, 220, 240)]):
        kit.register(m_, kit.Spec(wall=(236, 230, 234), shop=True, shop_light=col))
    M = dict(garden=roof_g, planter=ptex("FU_PlanterStone", (232, 226, 222), 6), ac=ptex("FU_ACMetal", (220, 222, 226), 6),
             grille=ptex("FU_GrilleMetal", (60, 62, 70), 4), solar=mat("FU_SolarGlass", color=(40, 52, 86), rough=0.15, metal=0.3),
             bench=ptex("FU_BenchWood", (176, 130, 96), 8), bin=ptex("FU_BinMetal", (150, 210, 200), 4),
             bollard=ptex("FU_BollardMetal", (236, 228, 240), 4))
    awn = [(mat(f"FU_AwnA{i}", color=c1, rough=0.8), mat(f"FU_AwnB{i}", color=(252, 248, 244), rough=0.8))
           for i, c1 in enumerate([(240, 150, 190), (130, 210, 200), (190, 170, 236), (250, 210, 130)])]
    fronts = []
    for (x, y, a, w, d, rank) in slots:
        fm = facs(); spec = kit.SPECS[fm]; h = R.uniform(30, 75)
        kind = R.choice(["round", "pill", "pill", "capsule", "terraced", "terraced"])
        trim = kit.trim_mat(spec.band or kit.lighter(spec.wall, 0.35))
        shop = kit.SPECS[shops[R.integers(len(shops))]]
        rim = rims[R.integers(3)] if R.random() < 0.5 else None
        fl = 0.0
        if kind == "round":   # drum tower with a soft dome or a garden crown
            r = min(w, d) / 2; n = 16 if r < 9 else 20
            dome_top = R.random() < 0.5
            top = tier(b, lambda o: drum_ring(x, y, a, r + o, n), 0, h, spec, trim, roof_g, front=0, shop=shop,
                       par=0 if dome_top else 0.9, rim=rim)
            if dome_top:
                b.sphere(x, y, top, r + 0.1, dome, segs=20, rings=4, hemi=True, scale=(1, 1, 0.45))
            else:
                roof_stuff(b, p, x, y, a, r * 1.3, r * 1.3, top, M, leaves, garden=True)
        elif kind == "pill":  # rounded slab with one soft setback and a planted terrace
            rr = min(w, d) * 0.3; h1 = h * R.uniform(0.55, 0.75); cs = 3; fl = w - 2 * rr
            z1 = tier(b, lambda o: rr_ring(x, y, a, w + 2 * o, d + 2 * o, rr + o, cs), 0, h1, spec, trim, roof_g,
                      front=3 * (cs + 1) - 1, shop=shop, rim=rim)
            px, py = rot(x, y, a, 0, -d / 2 + 0.5)
            solid(b, px, py, z1, fl - 1.0, 0.7, 0.55, a, M["planter"], top=roof_g, bottom=False)
            for k in range(int(fl // 3)):
                tree_soft(p, *rot(px, py, a, -fl / 2 + 1.5 + k * 3, 0), z1 + 0.55, 0.32, leaves[k % 2])
            top = tier(b, lambda o: rr_ring(x, y, a, w * 0.75 + 2 * o, d * 0.75 + 2 * o, rr * 0.75 + o, cs), z1, h - h1, spec,
                       trim, M_roof)
            roof_stuff(b, p, x, y, a, w * 0.75 - rr * 0.75, d * 0.75 - rr * 0.75, top, M, leaves, garden=False)
        elif kind == "capsule":   # stadium plan
            cs = 4; fl = max(w - d, 0)
            top = tier(b, lambda o: rr_ring(x, y, a, w + 2 * o, d + 2 * o, d / 2 + o, cs), 0, h, spec, trim, M_roof,
                       front=3 * (cs + 1) - 1, shop=shop, rim=rim)
            roof_stuff(b, p, x, y, a, max(w - d * 0.5, 2), d * 0.6, top, M, leaves, garden=False)
        else:                 # stepped rounded terraces with roof gardens
            z, ww, dd = 0.0, w, d; fl = w * 0.5; cs = 2
            nt = int(R.integers(2, 4))
            for k in range(nt):
                hh = h * R.uniform(0.3, 0.5) if k == 0 else R.uniform(8, 18)
                rr = min(ww, dd) * 0.25
                z_new = tier(b, lambda o: rr_ring(x, y, a, ww + 2 * o, dd + 2 * o, rr + o, cs), z, hh, spec, trim, roof_g,
                             front=3 * (cs + 1) - 1 if k == 0 else -1, shop=shop if k == 0 else None, rim=rim if k == nt - 1 else None)
                if k == 0: fl = ww - 2 * rr
                if k < nt - 1 and 0.14 * dd > 1.3:   # planter strip on the terrace in front of the next tier
                    px, py = rot(x, y, a, 0, -dd / 2 + 0.5)
                    pw = (ww * 0.72 - 2 * min(ww * 0.72, dd * 0.72) * 0.25)
                    solid(b, px, py, z_new, pw, 0.6, 0.5, a, M["planter"], top=roof_g, bottom=False)
                    for j in range(int(pw // 3)):
                        tree_soft(p, *rot(px, py, a, -pw / 2 + 1.5 + j * 3, 0), z_new + 0.5, 0.3, leaves[(j + k) % 2])
                z = z_new; ww *= 0.72; dd *= 0.72
            h = z
            roof_stuff(b, p, x, y, a, ww / 0.72 * 0.8, dd / 0.72 * 0.8, z, M, leaves, garden=True)
        if kind != "round" and fl >= 3.0 and R.random() < 0.8:   # striped awning under the shop sign
            ax, ay = rot(x, y, a, 0, -d / 2)
            awning_striped(b, ax, ay, a, fl - 1.0, awn[int(R.integers(len(awn)))])
        if rank <= 1:
            if kind != "round":
                fu_ad(b, x, y, a, w, d, h, 0.25, fl, spec.balcony is None)
            if R.random() < 0.5:   # bench and bin on the pavement, facing the street
                u = R.uniform(-w / 4, w / 4); bx, by = rot(x, y, a, u, -d / 2 - 2.4)
                park_bench(p, bx, by, 0.15, a, M)
                p.cyl(*rot(x, y, a, u + 1.5, -d / 2 - 2.4), 0.15, 0.28, 0.85, M["bin"], segs=8)
        fronts.append(obb(x, y, a, w + 0.8, d + 0.8))
    lamps = []   # where core.street_lamps puts its lamps (same walk), so trees keep clear of them
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > 1: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            lamps += [(A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2) for t in np.arange(6, L - 4, 24)]
    for blk in blocks:   # blossom / mint boulevard trees in the gaps between buildings
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > 1: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            last = -99.0
            for t in np.arange(5, L - 4, 2.0):
                q = (A[0] + ux * t - uy * 0.9, A[1] + uy * t + ux * 0.9)
                if t - last < 9 or not pip(q, POLY[name]) or any(pip(q, fp) or dedge(q, fp) < 2.6 for fp in fronts) \
                        or any(math.dist(q, l_) < 2.5 for l_ in lamps): continue
                tree_soft(p, *q, 0.15, R.uniform(0.75, 0.9), leaves[int(t / 13) % 2]); last = t
    street_lamps(p, blocks, M_neon["lav"], every=24, max_rank=1)
    # --- convention park (furry_type_shi.jpg): lawn, plaza, the bean, stage, booths, mascot
    x, y = pk
    p.cyl(x, y, 0, 52, 0.35, M_grass, segs=24, us=8, vs=8)
    p.cyl(x, y, 0.35, 30, 0.1, pave, segs=24, us=8, vs=8)
    chrome = mat("FU_Chrome", color=(200, 200, 210), rough=0.05, metal=1.0)
    p.sphere(x, y, 3.0, 7.0, chrome, segs=16, rings=6, scale=(1.5, 1.0, 0.65))
    hologram(p, x - 22, y + 18, 3, 22, "fox", a=0.8)   # convention mascot hologram
    # shell stage: deck, half-dome canopy in pastel, wide screen at the back
    sx, sy = x + 20, y - 22; sa = 0.6
    p.box(sx, sy, 0, 16, 9, 1.4, sa, M_paving)
    shell = mat("FU_Shell", color=(250, 228, 236), emit_color=(255, 220, 236), emit=0.3)
    for k in range(6):   # 6 ribs of a quarter-sphere shell
        t0, t1 = math.pi * k / 6, math.pi * (k + 1) / 6
        for e0, e1 in ((0, 0.8), (0.8, 1.5)):
            q = lambda t, e: (*rot(sx, sy, sa, -8.5 * math.cos(t) * math.cos(e), 4.5 - 4.0 * math.sin(t) * math.cos(e)), 1.4 + 9 * math.sin(e))
            p.face([q(t0, e0), q(t1, e0), q(t1, e1), q(t0, e1)], [(0, 0), (1, 0), (1, 1), (0, 1)], shell)
    bx, by = rot(sx, sy, sa, 0, 4.2); panel(p, bx, by, 1.4, sa + math.pi, 14, 6, pick("wide"), depth=0.3)
    # booths: striped tents in four pastels on an arc, bunting between the lamps
    tents = [mat(f"FU_TentCol{i}", color=col, rough=0.8) for i, col in enumerate([(240, 150, 190), (150, 220, 210), (196, 176, 236), (250, 220, 140)])]
    tent_w = mat("FU_TentWhite", color=(252, 248, 244), rough=0.8)
    for i in range(10):
        a = 2.2 + i * 0.34; tx, ty = x + 40 * math.cos(a), y + 40 * math.sin(a)
        for k in range(12):   # booth tent: real stripes, white / colour, open-sided canopy on a low wall
            m_ = tents[i % 4] if k % 2 == 0 else tent_w
            t0, t1 = 2 * math.pi * k / 12, 2 * math.pi * (k + 1) / 12
            c0, c1 = (math.cos(t0), math.sin(t0)), (math.cos(t1), math.sin(t1))
            qf(p, [(tx + 3.0 * c0[0], ty + 3.0 * c0[1], 0), (tx + 3.0 * c1[0], ty + 3.0 * c1[1], 0),
                   (tx + 3.0 * c1[0], ty + 3.0 * c1[1], 2.4), (tx + 3.0 * c0[0], ty + 3.0 * c0[1], 2.4)], m_,
               np.array(((c0[0] + c1[0]), (c0[1] + c1[1]), 0)))
            qf(p, [(tx + 3.4 * c0[0], ty + 3.4 * c0[1], 2.4), (tx + 3.4 * c1[0], ty + 3.4 * c1[1], 2.4), (tx, ty, 4.6)], m_,
               np.array(((c0[0] + c1[0]), (c0[1] + c1[1]), 1.0)))
            qf(p, [(tx + 3.4 * c0[0], ty + 3.4 * c0[1], 2.36), (tx + 3.4 * c1[0], ty + 3.4 * c1[1], 2.36), (tx, ty, 4.56)], m_,
               np.array((-(c0[0] + c1[0]), -(c0[1] + c1[1]), -1.0)))
    flag = [M_neon["pink"], M_neon["mint"], M_neon["lav"], M_neon["warm"]]
    poles = [(x + 31 * math.cos(2 * math.pi * i / 12), y + 31 * math.sin(2 * math.pi * i / 12)) for i in range(12)]
    for i, (lx, ly) in enumerate(poles):
        lamp(p, lx, ly, M_neon[["pink", "mint", "lav"][i % 3]], h=4)
        nx_, ny_ = poles[(i + 1) % 12]
        for k in range(5):   # little triangle flags sagging between the poles
            t0, t1 = k / 5, (k + 0.6) / 5
            z0 = 3.6 - 0.8 * math.sin(math.pi * t0); z1 = 3.6 - 0.8 * math.sin(math.pi * t1)
            P0 = (lx + (nx_ - lx) * t0, ly + (ny_ - ly) * t0); P1 = (lx + (nx_ - lx) * t1, ly + (ny_ - ly) * t1)
            pm = ((P0[0] + P1[0]) / 2, (P0[1] + P1[1]) / 2)
            p.face([(*P0, z0), (*P1, z1), (*pm, (z0 + z1) / 2 - 0.9)], [(0, 1), (1, 1), (0.5, 0)], flag[(i + k) % 4])
    # giant mascot statue: a sitting pastel fox, readable from far away
    mx, my = x - 14, y - 26
    fur = mat("FU_Mascot", color=(250, 190, 150), emit_color=(255, 200, 170), emit=0.3)
    belly = mat("FU_MascotBelly", color=(255, 244, 236), emit_color=(255, 244, 236), emit=0.3)
    p.cyl(mx, my, 0.35, 4.5, 1.2, pave, segs=10)
    p.sphere(mx, my, 5.2, 3.8, fur, segs=10, rings=4, scale=(1, 0.9, 1.15))
    p.sphere(mx, my - 2.4, 4.6, 2.0, belly, segs=8, rings=3, scale=(1, 0.6, 1.3))
    p.sphere(mx, my - 0.6, 11.0, 2.8, fur, segs=10, rings=4)
    p.sphere(mx, my - 3.0, 10.4, 1.1, belly, segs=6, rings=3, scale=(1, 1.2, 0.8))   # muzzle
    for s in (-1, 1):
        p.cyl(mx + s * 1.6, my - 0.4, 13.0, 1.0, 2.6, fur, segs=4, r_top=0)          # ears
    p.sphere(mx + 4.2, my + 2.0, 2.6, 1.6, fur, segs=8, rings=3, scale=(1.0, 1.9, 0.9))   # tail
    for i in range(14):
        a = R.uniform(0, 2 * math.pi); r = R.uniform(34, 50)
        tree_soft(p, x + r * math.cos(a), y + r * math.sin(a), 0.35, R.uniform(0.9, 1.3), leaves[i % 2])
    b.finish(c); p.finish(c)
