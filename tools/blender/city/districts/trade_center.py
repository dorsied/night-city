"""District: trade_center. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# TRADE CENTER: old money, Victorian row houses on winding streets, central square
# =====================================================================================
def build():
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
    p.cyl(x, y, 0.0, 34, 0.35, M_paving, segs=24, us=8, vs=8)   # plaza sits 0.2 m above the 0.15 m pavements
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
