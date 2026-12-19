"""District: strange. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# STRANGE: nobody lives here, ruined blocks + broken playground
# =====================================================================================
def build():
    name = "strange"; c = zone_coll(name); ground(name, c, M_grass)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    ruins = Picker(pool("ST_Ruin", [((104, 98, 104), (18, 16, 24), dict(noise=40)), ((120, 104, 92), (18, 16, 24), dict(noise=44)),
                                    ((92, 96, 100), (18, 16, 24), dict(noise=40))]))
    rubble = mat("ST_Rubble", plain("tx_rubble", (110, 104, 108), 50))
    asph = mat("ST_CrackedAsphalt", plain("tx_cracked", ASPHALT, 30, "hv", step=11, line_c=GRASS))
    rust = mat("ST_RustRed", plain("tx_rustred", (190, 52, 48), 50, speck=((90, 80, 90), 0.15)))
    glass = mat("ST_Glass", color=MINT, emit_color=MINT, emit=0.4, rough=0.1)
    P = POLY[name]
    pg = W(420, 70)
    blocks, slots = lay_out(name, dict(block=7000, widths=[10, 8], jitter=0.5, width=(18, 42), depth=(11, 14),
                                       gap=(12, 30), setback=4), Excl([(pg[0], pg[1], 26)]))
    for (x, y, a, w, d, rank) in slots:
        m = ruins(); nb = int(w // 3)
        for k in range(nb):   # broken slab: bays of random height
            bx, by = rot(x, y, a, -w / 2 + 1.5 + k * 3, 0)
            fl = int(R.choice([0, 2, 3, 4, 5, 5, 5])) if 0 < k < nb - 1 else 5
            if fl:
                b.box(bx, by, 0, 3.0, d, fl * 3, a, m, top=rubble, us=12, vs=12, u0=k / 4)
        for _ in range(10):
            rx, ry = rot(x, y, a, R.uniform(-w / 2 - 4, w / 2 + 4), R.uniform(-d - 2, d + 2))
            s = R.uniform(0.5, 2.2); p.box(rx, ry, 0, s, s * 0.8, s * 0.5, R.uniform(0, 3), rubble)
    x, y = pg
    p.cyl(x, y, 0, 26, 0.25, asph, segs=12, us=8, vs=8)
    for i in range(4):   # red climbing frame (starnge.jpg)
        x0 = x - 6 + i * 2
        p.tube((x0, y - 2, 0), (x0, y - 2, 2.4), 0.12, rust); p.tube((x0, y - 2, 2.4), (x0, y + 1, 2.4), 0.12, rust)
        p.tube((x0, y + 1, 2.4), (x0, y + 1, 0.4 if i == 2 else 0), 0.12, rust)
    p.tube((x - 6, y - 2, 1.2), (x, y - 2, 1.2), 0.08, rust); p.tube((x - 6, y + 1, 1.6), (x - 2, y + 1, 1.0), 0.08, rust)
    tx, ty = x + 6, y + 5   # play tower with roof + slide (strange_2.jpg)
    for dx in (-1.5, 1.5):
        for dy in (-1.5, 1.5):
            p.box(tx + dx, ty + dy, 0, 0.25, 0.25, 4.0, 0, rust)
    p.box(tx, ty, 1.8, 3.4, 3.4, 0.2, 0, M_metal)
    p.box(tx, ty, 4.0, 4.4, 4.4, 1.4, 0, mat("ST_RoofTeal", color=(70, 110, 110)), inset=2.1)
    p.face([(tx + 1.7, ty - 0.6, 1.9), (tx + 1.7, ty + 0.6, 1.9), (tx + 6.5, ty + 0.6, 0.2), (tx + 6.5, ty - 0.6, 0.2)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], M_metal)
    p.tube((x - 4, y + 8, 0), (x - 4, y + 8, 3.2), 0.1, rust); p.tube((x + 1, y + 8, 0), (x + 1, y + 8, 3.2), 0.1, rust)
    p.tube((x - 4, y + 8, 3.2), (x + 1, y + 8, 3.2), 0.1, rust); p.tube((x - 2, y + 8, 3.2), (x - 2.2, y + 8.3, 0.6), 0.03, M_metal)
    p.box(x - 2.2, y + 8.6, 0.05, 1.2, 0.5, 0.1, 0.4, M_metal)
    for _ in range(40):   # broken glass
        gx, gy = x + R.uniform(-14, 14), y + R.uniform(-12, 12)
        p.box(gx, gy, 0.08, R.uniform(0.2, 0.6), R.uniform(0.2, 0.5), 0.02, R.uniform(0, 3), glass)
    for _ in range(25):
        tx_, ty_ = x + R.uniform(-30, 30), y + R.uniform(-25, 25)
        if pip((tx_, ty_), P) and math.hypot(tx_ - x, ty_ - y) > 15:
            tree_round(p, tx_, ty_, 0, R.uniform(0.8, 1.4))
    b.finish(c); p.finish(c)
