"""District: furry_type_shi. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# FURRY TYPE SHI: bright, moderately expensive. Rounded pastel towers with green
# terraces spread out along tree-lined boulevards, convention park with the bean
# =====================================================================================
def build():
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
    p.cyl(x, y, 0, 50, 0.35, M_grass, segs=24, us=8, vs=8)
    p.cyl(x, y, 0.35, 30, 0.1, M_paving, segs=24, us=8, vs=8)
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
        tree_round(p, x + r * math.cos(a), y + r * math.sin(a), 0.35, R.uniform(0.9, 1.3))
    for i in range(12):
        a = 2 * math.pi * i / 12; lamp(p, x + 31 * math.cos(a), y + 31 * math.sin(a), M_neon[["pink", "mint", "lav"][i % 3]], h=4)
    b.finish(c); p.finish(c)
