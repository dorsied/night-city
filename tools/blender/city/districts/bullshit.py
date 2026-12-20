"""District: bullshit. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# BULLSHIT: ghetto microrayon. One 9-storey grey panel slab type repeated in rows
# with grass yards between them (identical buildings are the point here); every
# slab gets its own weathered skin (stains, glazed balconies, graffiti, laundry)
# baked into a tiny facade texture, plus a few glazed balconies, laundry and
# satellite dishes as geometry. Garage rows, and the power plant chimneys.
# =====================================================================================
FLOORS, FL, SEC, DEPTH = 9, 2.8, 12.0, 12.0
H = FLOORS * FL


def slab_skin(name, w):
    """Whole-facade texture of one slab (u spans the slab, v spans 9 floors):
    panel seams, dim window ribbon, stairwell strips; weathering is per slab."""
    pw, ph = max(32, int(round(w / 0.75))), FLOORS * 4
    g = np.array([124.0, 124.0, 130.0])
    a = np.zeros((ph, pw, 3)); a[:] = g
    a += (R.random((ph, pw, 1)) - 0.5) * 12
    a[3::4] *= 0.82                                   # floor joints
    a[:, ::4] *= 0.9                                  # panel joints (3 m panels)
    rib = np.array(mix(g, (40, 42, 52), 0.5))
    for f in range(FLOORS):
        a[f * 4 + 1:f * 4 + 3, :] = rib
        a[f * 4 + 1:f * 4 + 3, ::4] = g * 0.9
    secs = max(1, int(round(w / SEC)))
    for k in range(secs):                             # stairwell strip per entrance
        sx = int((k + 0.5) * pw / secs)
        a[:, sx - 1:sx + 1] = mix(g, (70, 74, 84), 0.5)
    # per-slab weathering
    for _ in range(int(R.integers(4, 10))):           # water stains from the roof edge
        sx = int(R.integers(pw)); ln = int(R.integers(6, ph))
        a[:ln, sx:sx + int(R.integers(1, 3))] *= R.uniform(0.7, 0.85)
    glz = [(176, 170, 156), (150, 126, 104), (128, 144, 152), (200, 196, 186), (96, 98, 108)]
    for _ in range(int(R.integers(6, 16))):           # residents glazed their balconies differently
        f = int(R.integers(1, FLOORS)); sx = int(R.integers(1, pw - 3))
        a[f * 4:f * 4 + 3, sx:sx + 2] = glz[R.integers(len(glz))]
    for _ in range(int(R.integers(2, 7))):            # graffiti on the ground floor (palette accents, faded)
        sx = int(R.integers(pw - 4)); col = [PINK, MINT, LAV, (200, 200, 90)][R.integers(4)]
        a[ph - 3:ph - 1, sx:sx + int(R.integers(2, 5))] = mix(col, g, 0.45)
    return mat(name, to_image("tx_" + name, u8(a)))


def slab(b, p, x, y, a, w, k, M, front_rank):
    m = slab_skin(f"BS_Skin{k}", w)
    b.box(x, y, 0, w, DEPTH, H, a, m, top=M_roof, us=w, vs=H)
    secs = max(1, int(round(w / SEC)))
    for s in range(secs):
        u = -w / 2 + (s + 0.5) * w / secs
        hx, hy = rot(x, y, a, u, 1.5); b.box(hx, hy, H, 3.0, 4.0, 2.4, a, M_roof, top=M["concrete"])   # stair/lift head
        cx, cy = rot(x, y, a, u, -DEPTH / 2 - 0.8)
        b.box(cx, cy, 2.6, 3.0, 1.6, 0.25, a, M["concrete"], top=False)                              # entrance canopy
        lx, ly = rot(x, y, a, u, -DEPTH / 2 - 0.02)
        P = lambda du, z: (*rot(lx, ly, a, du, 0), z)
        if R.random() < 0.8:   # door light (some are broken)
            b.face([P(-0.4, 2.95), P(0.4, 2.95), P(0.4, 3.35), P(-0.4, 3.35)], [(0, 0), (1, 0), (1, 1), (0, 1)], M_neon["warm"])
    for _ in range(int(R.integers(1, 4))):   # glazed balconies sticking out
        gx, gy = rot(x, y, a, R.uniform(-w / 2 + 2, w / 2 - 2), -DEPTH / 2 - 0.5)
        b.box(gx, gy, FL * int(R.integers(1, FLOORS)) + 0.3, R.uniform(2.6, 5.0), 1.0, 2.2, a,
              M["glaze"][R.integers(len(M["glaze"]))], top=M_roof, us=2, vs=2)
    for _ in range(int(R.integers(1, 4))):   # laundry hanging off open balconies
        u = R.uniform(-w / 2 + 2, w / 2 - 2); z = FL * int(R.integers(1, FLOORS)) + 0.2
        P = lambda du, z_: (*rot(x, y, a, u + du, -DEPTH / 2 - 0.9), z_)
        b.face([P(-1.2, z), P(1.2, z), P(1.2, z + 1.1), P(-1.2, z + 1.1)], [(0, 0), (1, 0), (1, 1), (0, 1)], M["laundry"])
    for _ in range(int(R.integers(0, 3))):
        sx, sy = rot(x, y, a, R.uniform(-w / 2 + 1, w / 2 - 1), -DEPTH / 2 - 0.3)
        b.cyl(sx, sy, FL * int(R.integers(2, FLOORS)) + 1.4, 0.5, 0.15, M_metal, segs=5)
    # one tired lamp in front of the slab
    lx, ly = rot(x, y, a, R.uniform(-w / 4, w / 4), -DEPTH / 2 - 7)
    p.cyl(lx, ly, 0, 0.1, 6.0, M_metal, segs=3, cap=False)
    p.box(*rot(lx, ly, a, 0, 0.5), 6.0, 0.5, 1.2, 0.25, a, M_neon["warm"] if R.random() < 0.7 else M_metal, top=False)
    if front_rank <= 1:
        street_ad(b, x, y, a, w, DEPTH, H, 0.35, z_max=10)


def build():
    name = "bullshit"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    lau = np.zeros((8, 16, 3)); lau[:] = (40, 40, 46)
    for i, col in enumerate([(200, 196, 186), (150, 60, 64), (70, 96, 140), (210, 190, 120), (120, 150, 110), (190, 130, 160)]):
        x0 = i * 3 if i < 5 else 14
        lau[0:int(R.integers(4, 8)), x0:x0 + 2] = col
    lau[0] = (30, 30, 34)
    gar = np.zeros((8, 32, 3)); gar[:] = (96, 94, 100)
    for k in range(8):
        col = [(110, 84, 70), (80, 96, 90), (120, 116, 108), (90, 70, 76)][R.integers(4)]
        gar[1:7, k * 4 + 1:k * 4 + 4] = col
    M = dict(
        concrete=mat("BS_Concrete", plain("tx_bsconc", (118, 118, 124), 24)),
        glaze=[mat(f"BS_Glazing{i}", plain(f"tx_bsglaze{i}", col, 14, "v", step=4)) for i, col in
               enumerate([(170, 170, 160), (150, 120, 100), (120, 140, 150), (100, 100, 110)])],
        laundry=mat("BS_Laundry", to_image("tx_bs_laundry", u8(lau))),
        garage=mat("BS_Garages", to_image("tx_bs_garage", u8(gar + (R.random((8, 32, 1)) - 0.5) * 16))),
    )
    chim = np.zeros((32, 8, 3)); chim[:] = (120, 118, 128); chim[::8] = (90, 88, 100)
    M_chim = mat("BS_Chimney", to_image("tx_bs_chimney", u8(chim + (R.random((32, 8, 1)) - 0.5) * 20)))
    P = POLY[name]; ch = [W(95, 300), W(150, 340)]
    a0 = math.radians(-36.6)
    cx0, cy0 = centroid(P)
    clear = RIVER_W / 2 + 6
    placed = []

    def fits(fp, pad_edge=6.0):
        return all(pip(q, P) and dedge(q, P) > pad_edge and river_d(q) > clear for q in fp) \
            and all(min(math.hypot(q[0] - hx, q[1] - hy) for q in fp) > 30 for hx, hy in ch)

    def grow(x, y, a, w, d, m):   # footprint grown by m metres, for spacing tests
        return obb(x, y, a, w + 2 * m, d + 2 * m)

    # microrayon: slabs snapped to rows 22 m apart on the district grid, most parallel,
    # some turned across to close a yard; at least 18 m of yard between slabs
    slabs = []
    for _ in range(1500):
        if len(slabs) >= 14: break
        w = SEC * int(R.choice([4, 5, 5, 6]))
        turn = R.random() < 0.22
        if turn: w = SEC * int(R.choice([3, 4]))
        aa = a0 + (math.pi / 2 if turn else 0)
        u, v = R.uniform(-260, 260), 22 * int(R.integers(-8, 9))
        x, y = rot(cx0, cy0, a0, u, v)
        fp = obb(x, y, aa, w, DEPTH)
        if fits(fp) and not any(overlap(grow(x, y, aa, w, DEPTH, 9), o) for o in placed):
            placed.append(fp); slabs.append((x, y, aa, w))
    for k, (x, y, a, w) in enumerate(slabs):
        front = [rot(x, y, a, du, -DEPTH / 2) for du in (-w / 2, 0, w / 2)]
        front_rank = 0 if min(dedge(q, P) for q in front) < 14 else 2
        slab(b, p, x, y, a, w, k, M, front_rank)
        # grass yard behind the slab (parks layer 0.35)
        yx, yy = rot(x, y, a, 0, DEPTH / 2 + 15)
        yard = obb(yx, yy, a, w - 4, 22)
        if fits(yard, 3) and not any(overlap(yard, o) for o in placed):
            p.poly(yard, 0.35, M_grass)
            for _ in range(int(R.integers(1, 3))):   # a bench or a laundry pole pair in the yard
                bx, by = rot(yx, yy, a, R.uniform(-w / 3, w / 3), R.uniform(-6, 6))
                p.box(bx, by, 0.35, 1.8, 0.5, 0.45, a, M["concrete"], top=False)
    # garage rows on leftover ground
    n_g = 0
    for _ in range(60):
        if n_g >= 3: break
        x, y = cx0 + R.uniform(-200, 200), cy0 + R.uniform(-160, 160)
        a = a0 + R.choice([0, math.pi / 2]); fp = obb(x, y, a, 32, 6)
        if fits(fp, 8) and not any(overlap(grow(x, y, a, 32, 6, 4), o) for o in placed):
            placed.append(fp); n_g += 1
            b.box(x, y, 0, 32, 6, 2.6, a, M["garage"], top=M_roof, us=32, vs=2.6)
    # power plant: two chimneys and the boiler house beside them
    for (x, y) in ch:
        b.cyl(x, y, 0, 5.5, 85, M_chim, segs=8, r_top=3.4, us=8, vs=20)
        b.box(x, y, 85, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    hx, hy = rot((ch[0][0] + ch[1][0]) / 2, (ch[0][1] + ch[1][1]) / 2, a0, 0, -18)
    b.box(hx, hy, 0, 34, 16, 16, a0, M["concrete"], top=M_roof, us=12, vs=16)
    b.box(hx, hy, 16, 34, 6, 3, a0, M["concrete"], inset=0, top=M_roof, us=12, vs=3)
    b.finish(c); p.finish(c)
