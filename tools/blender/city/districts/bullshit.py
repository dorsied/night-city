"""District: bullshit. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# BULLSHIT: ghetto, 9-floor grey panel slabs (same type, but each one weathered
# differently: stains, glazed balconies, satellite dishes) + power plant chimneys
# =====================================================================================
def build():
    name = "bullshit"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    greys = Picker(pool("BS_Panel", [((g, g, g + 6), (40, 42, 50), dict(band=(g - 18, g - 18, g - 12), noise=30))
                                     for g in (112, 122, 132, 140, 104, 128)]))
    glaze = [mat(f"BS_Glazing{i}", plain(f"tx_bsglaze{i}", col, 14, "v", step=4)) for i, col in
             enumerate([(170, 170, 160), (150, 120, 100), (120, 140, 150), (180, 160, 120), (100, 100, 110)])]
    chim = np.zeros((32, 8, 3)); chim[:] = (120, 118, 128); chim[::8] = (90, 88, 100)
    M_chim = mat("BS_Chimney", to_image("tx_bs_chimney", u8(chim + (R.random((32, 8, 1)) - 0.5) * 20)))
    ch = [W(95, 300), W(150, 340)]
    blocks, slots = lay_out(name, dict(block=9000, widths=[16, 12, 10], jitter=0.4, width=(24, 60), depth=(11, 13),
                                       gap=(8, 18), setback=6), Excl([(cx, cy, 14) for cx, cy in ch]))
    for (x, y, a, w, d, rank) in slots:
        H = 9 * 2.8; m = greys()
        b.box(x, y, 0, w, d, H, a, m, top=M_roof, us=12, vs=4 * 2.8, u0=R.integers(4) / 4)
        for k in range(max(1, int(w // 12))):   # stair/elevator heads, one per section
            ex, ey = rot(x, y, a, -w / 2 + 6 + k * 12, 0); b.box(ex, ey, H, 3, 4, 2.2, a, m, top=M_roof)
            dx, dy = rot(x, y, a, -w / 2 + 6 + k * 12, -d / 2 - 0.4); b.box(dx, dy, 0, 2, 0.8, 2.6, a, M_neon["warm"])
        for _ in range(int(R.integers(3, 12))):   # residents glazed their balconies, each differently
            gx, gy = rot(x, y, a, R.uniform(-w / 2 + 2, w / 2 - 2), -d / 2 - 0.5)
            b.box(gx, gy, 2.8 * int(R.integers(1, 9)) + 0.3, R.uniform(2.5, 5.5), 1.0, 2.2, a, glaze[R.integers(len(glaze))], us=2, vs=2)
        for _ in range(int(R.integers(0, 5))):
            sx, sy = rot(x, y, a, R.uniform(-w / 2 + 1, w / 2 - 1), -d / 2 - 0.3)
            b.cyl(sx, sy, 2.8 * int(R.integers(2, 9)) + 1.4, 0.45, 0.15, M_metal, segs=6)
        if rank <= 1: street_ad(b, x, y, a, w, d, H, 0.05, z_max=10)
    street_lamps(p, blocks, every=34, max_rank=1)
    for (x, y) in ch:
        b.cyl(x, y, 0, 5.5, 85, M_chim, segs=8, r_top=3.4, us=8, vs=20)
        b.box(x, y, 85, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    b.finish(c); p.finish(c)
