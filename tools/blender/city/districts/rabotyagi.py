"""District: rabotyagi. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# RABOTYAGI: factory area, halls with sawtooth roofs, tanks, stacks, pipe racks
# =====================================================================================
def build():
    name = "rabotyagi"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    halls = Picker(pool("RB_Hall", [((96, 92, 104), (40, 42, 50), dict(band=(76, 72, 86))), ((140, 90, 70), (40, 36, 40)),
                                    ((120, 124, 120), (44, 50, 56)), ((150, 140, 120), (50, 50, 54), dict(band=(110, 100, 90)))]))
    corr = mat("RB_Corrugated", plain("tx_corr", (110, 108, 120), 14, "v", step=2))
    tank = mat("RB_Tank", plain("tx_tank", (170, 168, 180), 14, "h", step=8))
    st = np.zeros((32, 8, 3)); st[:] = (232, 232, 238); st[0:4] = st[8:12] = (200, 50, 60)
    stack = mat("RB_Stack", to_image("tx_rb_stack", u8(st)))
    SOD = (255, 176, 90); sod = mat("RB_Sodium", color=SOD, emit_color=SOD, emit=3.0)
    blocks, slots = lay_out(name, dict(block=10000, widths=[16, 12, 10], jitter=0.3, width=(26, 48), depth=(18, 34),
                                       gap=(6, 14), setback=4), Excl())
    for (x, y, a, w, d, rank) in slots:
        kind = R.choice(["hall", "hall", "tanks", "stack"])
        if kind == "hall":
            hh = R.uniform(8, 14); b.box(x, y, 0, w, d, hh, a, halls(), top=False, us=12, vs=hh)
            n = max(2, int(w // 8)); sw = w / n
            for k in range(n):   # sawtooth roof with lit clerestory
                ux, uy = rot(x, y, a, -w / 2 + sw / 2 + k * sw, 0)
                b.box(ux, uy, hh, sw, d, 3.5, a, corr, us=4, vs=4, top=M_roof)
                b.face([(*rot(ux, uy, a, sw / 2, -d / 2), hh), (*rot(ux, uy, a, sw / 2, d / 2), hh),
                        (*rot(ux, uy, a, sw / 2, d / 2), hh + 3.5), (*rot(ux, uy, a, sw / 2, -d / 2), hh + 3.5)],
                       [(0, 0), (1, 0), (1, 1), (0, 1)], M_neon["warm"])
        elif kind == "tanks":
            for du in (-w / 4, w / 4):
                for dv in (-d / 4, d / 4):
                    if R.random() < 0.8:
                        tx, ty = rot(x, y, a, du, dv); r = min(w, d) / 4 * R.uniform(0.7, 0.95)
                        b.cyl(tx, ty, 0, r, R.uniform(8, 16), tank, segs=10, us=8, vs=8)
            p.tube((*rot(x, y, a, -w / 2, -d / 2), 5), (*rot(x, y, a, w / 2, -d / 2), 5), 0.6, M_metal)
        else:
            b.box(x, y, 0, w * 0.6, d * 0.6, 18, a, halls(), top=M_roof, us=12, vs=18)
            for k in (-1, 1):
                sx, sy = rot(x, y, a, k * w / 4, d / 3)
                b.cyl(sx, sy, 0, 2.6, R.uniform(45, 70), stack, segs=8, r_top=1.8, us=6, vs=18)
            for i in range(6):   # refinery lights (rabotyagi.jpg)
                lx, ly = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(-d / 3, d / 3))
                p.box(lx, ly, 18 + R.uniform(0, 8), 0.4, 0.4, 0.4, 0, sod)
        r0 = rot(x, y, a, -w / 2, -d / 2 - 2); r1 = rot(x, y, a, w / 2, -d / 2 - 2)   # pipe rack along the street
        for t in (0.0, 0.5, 1.0):
            px_, py_ = r0[0] + (r1[0] - r0[0]) * t, r0[1] + (r1[1] - r0[1]) * t
            p.box(px_, py_, 0, 0.4, 0.4, 6, a, M_metal, us=1, vs=1)
        p.tube((*r0, 6), (*r1, 6), 0.5, M_metal); p.tube((*rot(*r0, a, 0, 0.9), 6), (*rot(*r1, a, 0, 0.9), 6), 0.35, tank)
    street_lamps(p, blocks, every=30, max_rank=2)
    b.finish(c); p.finish(c)
