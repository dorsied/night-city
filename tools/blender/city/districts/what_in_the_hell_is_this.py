"""District: what_in_the_hell_is_this. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# WHAT IN THE HELL IS THIS: gated luxury, villas behind walls, two dark towers
# =====================================================================================
def build():
    name = "what_in_the_hell_is_this"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    P = POLY[name]
    GOLD = (226, 180, 110)
    villas = Picker(pool("WH_Villa", [((226, 222, 214), (30, 34, 44)), ((60, 58, 62), (24, 26, 34)), ((196, 180, 160), (30, 30, 40)),
                                      ((240, 240, 240), (40, 44, 56))]))
    glass = fac_mat("WH_TowerGlass", (30, 30, 38), (20, 22, 30), band=(110, 90, 60), noise=6)
    wallm = mat("WH_Wall", plain("tx_whwall", (52, 50, 56), 10, "h", step=8, line_c=(120, 100, 70)))
    pool_m = mat("WH_Pool", color=MINT, emit_color=MINT, emit=1.2, rough=0.1)
    gold = mat("WH_Gold", color=GOLD, emit_color=GOLD, emit=0.5, rough=0.3, metal=0.8)
    timber = mat("WH_Timber", plain("tx_whtimber", (120, 84, 56), 12, "v", step=3))
    blocks, slots = lay_out(name, dict(block=7000, widths=[14, 10], jitter=0.35, width=(20, 30), depth=(18, 26),
                                       gap=(10, 18), setback=6), Excl())
    sidewalks(p, blocks, M_grass)
    big = sorted(range(len(slots)), key=lambda i: -slots[i][3] * slots[i][4])[:2]
    for i, (x, y, a, w, d, rank) in enumerate(slots):
        if i in big:
            h = R.uniform(110, 140)
            b.box(x, y, 0, w * 0.8, d * 0.8, h, a, glass, top=M_roof, us=12, vs=12)
            b.box(x, y, h, w * 0.6, d * 0.6, 14, a, glass, top=gold, inset=5, us=12, vs=12)
            b.cyl(x, y, h + 14, 0.4, 16, gold, segs=4, r_top=0.05)
            continue
        m = villas(); h1 = R.uniform(3.6, 4.4)
        b.box(x, y, 0, w * 0.7, d * 0.6, h1, a, m, top=M_roof, us=12, vs=12)
        ux, uy = rot(x, y, a, R.uniform(-3, 3), R.uniform(-2, 2))
        b.box(ux, uy, h1, w * R.uniform(0.5, 0.8), d * 0.55, 3.4, a + R.uniform(-0.15, 0.15), m, top=M_roof, us=12, vs=12)
        b.box(ux, uy, h1 + 3.4, w * 0.85, d * 0.65, 0.3, a, [gold, timber][R.integers(2)])
        px_, py_ = rot(x, y, a, R.uniform(-4, 4), d * 0.38); p.box(px_, py_, 0, w * 0.45, 4, 0.35, a, pool_m)
        for (du, dv, ww, dd) in [(0, d / 2 + 2, w + 4, 0.5), (-w / 2 - 2, 0, 0.5, d + 4), (w / 2 + 2, 0, 0.5, d + 4)]:
            wx, wy = rot(x, y, a, du, dv); p.box(wx, wy, 0, ww, dd, 2.4, a, wallm, us=8, vs=8)
        for s in (-1, 1):
            wx, wy = rot(x, y, a, s * (w / 4 + 2), -d / 2 - 2); p.box(wx, wy, 0, w / 2 - 2, 0.5, 2.4, a, wallm, us=8, vs=8)
    street_lamps(p, blocks, every=22, max_rank=3)
    gate = W(1507, 160)   # district wall with one gate facing new otso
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
