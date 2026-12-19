"""District: kitaygorod. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# KITAYGOROD: alt chinatown. Expensive tech towers on narrow plots, pagoda caps,
# red/gold accents, a paifang gate, lantern-strung lanes, screens on the main street
# =====================================================================================
def build():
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
