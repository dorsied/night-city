"""District: lil_sapporo. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# LIL SAPPORO: calm middle class, ~5 floors, Odori-style park boulevard + TV tower
# =====================================================================================
def build():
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
    p.box(cx, cy, 0, L - 10, 26, 0.35, ang, M_grass, top=M_grass, us=8, vs=8, tile_top=8)
    p.box(cx, cy, 0, L - 10, 4, 0.45, ang, M_paving, top=M_paving, us=8, vs=8, tile_top=8)
    for t in np.arange(30, L - 30, 9):
        for side in (-1, 1):
            tx, ty = rot(s0[0], s0[1], ang, t, side * 9); tree_round(p, tx, ty, 0.35, R.uniform(0.9, 1.2))
    for t in np.arange(60, L - 40, 70):
        fx, fy = rot(s0[0], s0[1], ang, t, 0)
        p.cyl(fx, fy, 0.35, 4, 0.6, M_stone, segs=10); p.cyl(fx, fy, 0.35, 3.6, 0.5, M_water, segs=10)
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
