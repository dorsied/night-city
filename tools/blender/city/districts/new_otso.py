"""District: new_otso. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# NEW OTSO: the battleground where every subculture meets. Low, gritty and
# improvised around the arena: warehouses, graffiti, unfinished concrete frames,
# container stacks, cranes. No skyscrapers, so it reads differently from the
# towers of Kitaygorod and Furry type shi.
# =====================================================================================
def graffiti_mat(name, base):
    a = np.zeros((64, 64, 3)); a[:] = base; a += (R.random((64, 64, 1)) - 0.5) * 30
    a[::16] -= 20
    for _ in range(14):   # tags and throw-ups on the lower half
        col = np.array(AD_COLS[R.integers(len(AD_COLS))], float) * 0.85
        cx, cy, rx, ry = R.integers(4, 60), R.integers(34, 62), R.integers(3, 9), R.integers(2, 5)
        yy, xx = np.mgrid[0:64, 0:64]
        a[((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 < 1] = col
        a[(abs(yy - cy) < 1) & (abs(xx - cx) < rx + 3)] = (20, 20, 24)
    return mat(name, to_image(name, u8(a)))

def build():
    name = "new_otso"; c = zone_coll(name); ground(name, c, M_paving)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    ax, ay = W(1140, 300)
    walls = Picker([graffiti_mat("NO_Graffiti0", (120, 116, 110)), graffiti_mat("NO_Graffiti1", (140, 96, 80)),
                    graffiti_mat("NO_Graffiti2", (96, 104, 110)), mat("NO_Corrugated", plain("tx_nocorr", (100, 110, 116), 14, "v", step=2)),
                    mat("NO_RustSheet", plain("tx_norust", (132, 84, 60), 30, "v", step=3)),
                    fac_mat("NO_Concrete", (130, 128, 122), (50, 50, 56), noise=36)])
    concrete = mat("NO_RawConcrete", plain("tx_noraw", (140, 138, 132), 30))
    dome = mat("NO_Dome", plain("tx_nodome", (40, 42, 54), 12, "hv", step=6, line_c=(120, 60, 100)), rough=0.3, metal=0.3)
    cont = [mat(f"NO_Container{i}", plain(f"tx_nocont{i}", col, 16, "v", step=2)) for i, col in
            enumerate([(170, 60, 50), (50, 90, 140), (60, 120, 80), (190, 140, 50), (120, 120, 126)])]
    crane_m = mat("NO_CraneYellow", plain("tx_nocrane", (220, 170, 40), 10, "hv", step=4, line_c=(60, 50, 20)))
    blocks, slots = lay_out(name, dict(block=6000, widths=[16, 11, 8], jitter=0.45, width=(14, 36), depth=(12, 28),
                                       gap=(3, 12), setback=2), Excl([(ax, ay, 95)]))
    sidewalks(p, blocks, mat("NO_Asphalt", plain("tx_noasph", (52, 52, 56), 24, speck=((90, 90, 90), 0.05))))
    for (x, y, a, w, d, rank) in slots:
        kind = R.choice(["warehouse", "warehouse", "frame", "block", "containers"])
        if kind == "warehouse":
            h = R.uniform(6, 11); b.box(x, y, 0, w, d, h, a, walls(), top=False, us=8, vs=8)
            gable(b, x, y, a, w, d, h, R.uniform(1.5, 3), M_metal)
            dx, dy = rot(x, y, a, R.uniform(-w / 4, w / 4), -d / 2 - 0.1)
            b.box(dx, dy, 0, 5, 0.3, 4.5, a, cont[4], us=2, vs=2)   # roller door
            top = h
        elif kind == "frame":   # unfinished concrete skeleton
            fl = int(R.integers(3, 9)); nx_, ny_ = max(2, int(w // 6)), max(2, int(d // 6))
            for i in range(nx_):
                for j in range(ny_):
                    cx_, cy_ = rot(x, y, a, -w / 2 + 0.3 + i * (w - 0.6) / (nx_ - 1), -d / 2 + 0.3 + j * (d - 0.6) / (ny_ - 1))
                    b.box(cx_, cy_, 0, 0.5, 0.5, fl * 3.2, a, concrete, us=2, vs=4)
            for k in range(1, fl + 1):
                b.box(x, y, k * 3.2 - 0.3, w, d, 0.3, a, concrete, top=concrete, us=4, vs=1)
            b.box(x, y, 0, w, d, 3.2, a, walls(), top=False, us=8, vs=8)   # graffiti hoarding
            top = 0
        elif kind == "block":
            h = R.uniform(9, 20); b.box(x, y, 0, w, d, h, a, walls(), top=M_roof, us=12, vs=12); top = h
            roof_clutter(b, x, y, a, w, d, h, concrete)
        else:
            for k in range(int(R.integers(4, 10))):
                cx_, cy_ = rot(x, y, a, R.uniform(-w / 2 + 3, w / 2 - 3), R.uniform(-d / 2 + 1.5, d / 2 - 1.5))
                b.box(cx_, cy_, 2.6 * int(R.integers(0, 3)), 6.1, 2.4, 2.6, a + R.choice([0, math.pi / 2]), cont[R.integers(len(cont))], us=2, vs=2.6)
            top = 0
        if rank <= 1 and top > 6: street_ad(b, x, y, a, w, d, top + 6, 0.35, z_max=14)
    street_lamps(p, blocks, every=30, max_rank=1)
    for (cxp, cyp) in [W(860, 70), W(1400, 560)]:   # tower cranes over the building sites
        H = 55; b.box(cxp, cyp, 0, 2, 2, H, 0, crane_m, us=2, vs=2)
        b.box(cxp + 14, cyp, H, 40, 1.6, 1.6, 0, crane_m, us=2, vs=2); b.box(cxp - 9, cyp, H - 2, 6, 3, 3, 0, concrete)
        b.box(cxp + 1.5, cyp, H + 1.6, 3, 3, 2.5, 0, M_neon["warm"])
        p.tube((cxp + 24, cyp, H), (cxp + 24, cyp, H - 22), 0.05, M_metal)
    # arena: moat ring, dome, glowing band, four causeways, banners for the communities
    p.cyl(ax, ay, 0, 92, 0.35, M_paving, segs=32, us=8, vs=8)
    p.cyl(ax, ay, 0, 80, 0.55, M_water, segs=32, us=10, vs=10)
    p.cyl(ax, ay, 0, 66, 1.2, M_stone, segs=32, us=8, vs=8, top_m=M_paving)
    b.cyl(ax, ay, 1.2, 55, 6, dome, segs=24, us=8, vs=6)
    b.cyl(ax, ay, 7.2, 55.5, 1.0, M_neon["pink"], segs=24, cap=False)
    b.sphere(ax, ay, 8.2, 55, dome, segs=24, rings=6, hemi=True, scale=(1, 1, 0.62))
    b.cyl(ax, ay, 42, 6, 2, M_neon["mint"], segs=12)
    hologram(p, ax, ay, 46, 42, "idol", a=0.3)      # giant idol projected above the arena
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        bx, by = ax + 73 * math.cos(a), ay + 73 * math.sin(a)
        p.box(bx, by, 0, 18, 10, 1.3, a, M_stone, top=M_paving, us=4, vs=2)
        gx, gy = ax + 55.5 * math.cos(a), ay + 55.5 * math.sin(a)
        b.box(gx, gy, 1.2, 3, 10, 6, a, M_neon["warm"])   # glowing gate
        sx, sy = ax + 63 * math.cos(a + 0.4), ay + 63 * math.sin(a + 0.4)   # big screens facing the plaza
        panel(b, sx, sy, 2.0, a + 0.4 + math.pi / 2, 14, 7, pick("wide"), depth=0.6)
    for i in range(16):   # banner poles: one colour per community
        a = 2 * math.pi * i / 16; bx, by = ax + 88 * math.cos(a), ay + 88 * math.sin(a)
        p.box(bx, by, 0, 0.3, 0.3, 12, 0, M_metal)
        p.box(bx, by, 7, 0.1, 2.2, 5, a, M_neon[["pink", "mint", "lav", "warm"][i % 4]])
    b.finish(c); p.finish(c)
