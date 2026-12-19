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
# Facades carry a faint self-glow of their own pastel colour so the district reads
# as "daylight" even in the night scene (no windows, no lights added).
# =====================================================================================
GLOW = 0.22   # facade self-glow strength


def pastel(name, wall, glass, **kw):
    """fac_mat facade whose albedo also feeds a faint emission (pastel daylight feel)."""
    m = fac_mat(name, wall, glass, **kw)
    nt = m.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tex = [n for n in nt.nodes if n.type == 'TEX_IMAGE'][0]
    nt.links.new(tex.outputs["Color"], bsdf.inputs["Emission Color"])
    bsdf.inputs["Emission Strength"].default_value = GLOW
    return m


def rrect(b, x, y, z0, w, d, h, a, r, m, top_m, cs=3, us=12.0, vs=12.0):
    """Rounded-rectangle prism (corner radius r, cs segments per corner)."""
    r = min(r, w / 2 - 0.1, d / 2 - 0.1)
    ring = []
    for k, (cx, cy) in enumerate(((w / 2 - r, d / 2 - r), (-w / 2 + r, d / 2 - r), (-w / 2 + r, -d / 2 + r), (w / 2 - r, -d / 2 + r))):
        for j in range(cs + 1):
            t = (k + j / cs) * math.pi / 2
            ring.append(rot(x, y, a, cx + r * math.cos(t), cy + r * math.sin(t)))
    u = 0.0
    for i in range(len(ring)):
        P, Q = ring[i], ring[(i + 1) % len(ring)]; L = math.dist(P, Q)
        b.face([(*P, z0), (*Q, z0), (*Q, z0 + h), (*P, z0 + h)], [(u / us, 0), ((u + L) / us, 0), ((u + L) / us, h / vs), (u / us, h / vs)], m)
        u += L
    if top_m is not False:
        b.face([(*q, z0 + h) for q in ring], [(q[0] / 4, q[1] / 4) for q in ring], top_m)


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
    for (x, y, a, w, d, rank) in slots:
        m = facs(); h = R.uniform(30, 75); kind = R.choice(["round", "pill", "pill", "capsule", "terraced", "terraced"])
        front = w
        if kind == "round":   # drum tower with a soft dome or a garden crown
            r = min(w, d) / 2; b.cyl(x, y, 0, r, h, m, segs=16, us=12, vs=12, top_m=roof_g); front = 0
            if R.random() < 0.5:
                b.sphere(x, y, h, r, dome, segs=16, rings=3, hemi=True, scale=(1, 1, 0.45))
            else:
                b.cyl(x, y, h, r + 0.4, 0.6, rims[R.integers(3)], segs=16, cap=False)
                for _ in range(3): tree_soft(p, *rot(x, y, a, R.uniform(-r / 2, r / 2), R.uniform(-r / 2, r / 2)), h, 0.7, leaves[0])
        elif kind == "pill":  # rounded slab with one soft setback
            rr = min(w, d) * 0.3; h1 = h * R.uniform(0.55, 0.75)
            rrect(b, x, y, 0, w, d, h1, a, rr, m, roof_g)
            rrect(b, x, y, h1, w * 0.75, d * 0.75, h - h1, a, rr * 0.75, m, roof_g)
            for _ in range(2): tree_soft(p, *rot(x, y, a, R.uniform(-w / 3, w / 3), -d * 0.43), h1, 0.6, leaves[R.integers(2)])
            b.cyl(x, y, h, min(w, d) * 0.2, 0.5, rims[R.integers(3)], segs=8, cap=False)
        elif kind == "capsule":
            rrect(b, x, y, 0, w, d, h, a, d / 2, m, roof_g, cs=4); front = max(w - d, 0)   # stadium plan
        else:                 # stepped rounded terraces with roof gardens
            z, ww, dd = 0.0, w, d
            for k in range(int(R.integers(2, 4))):
                hh = h * R.uniform(0.3, 0.5) if k == 0 else R.uniform(8, 18)
                rrect(b, x, y, z, ww, dd, hh, a, min(ww, dd) * 0.25, m, roof_g, cs=2)
                for _ in range(2):
                    tree_soft(p, *rot(x, y, a, R.uniform(-ww / 2 + 1.5, ww / 2 - 1.5), -dd / 2 + 1.4), z + hh, 0.6, leaves[R.integers(2)])
                z += hh; ww *= 0.72; dd *= 0.72
            h = z; front = w * 0.6
        if front:   # glazed shop front at street level
            fx, fy = rot(x, y, a, 0, -d / 2 - 0.15); b.box(fx, fy, 0, front, 0.3, 4, a, shops[R.integers(len(shops))], us=12, vs=4)
        if rank <= 1: street_ad(b, x, y, a, w, d, h, 0.2, z_max=14)
    for blk in blocks:   # blossom / mint boulevard trees on avenues and main streets
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > 1: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            for t in np.arange(5, L - 4, 13):
                tree_soft(p, A[0] + ux * t - uy * 1.6, A[1] + uy * t + ux * 1.6, 0.15, R.uniform(0.8, 1.1), leaves[int(t / 13) % 2])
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
    tents = [mat(f"FU_Tent{i}", plain(f"tx_futent{i}", col, 10, "v", step=4, line_c=(255, 248, 245))) for i, col in
             enumerate([(240, 150, 190), (150, 220, 210), (196, 176, 236), (250, 220, 140)])]
    for i in range(10):
        a = 2.2 + i * 0.34; tx, ty = x + 40 * math.cos(a), y + 40 * math.sin(a)
        p.cyl(tx, ty, 0, 3.0, 2.4, tents[i % 4], segs=6, us=4, vs=2)
        p.cyl(tx, ty, 2.4, 3.4, 2.2, tents[i % 4], segs=6, r_top=0, us=4, vs=2)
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
