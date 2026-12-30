"""District: trade_center. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# TRADE CENTER: old money, Viennese Ringstrasse-style blocks on winding streets.
# Every house: shop/arcade ground floor, string course, cornice and a roof shape
# (mansard with dormers, pavilion, gable, balustrade); main-street fronts get
# pilasters, pediments and domed corner towers. The main square is framed by
# palaces and carries the plague column, a fountain, cafe umbrellas and poster
# columns (trade_center.jpg, Graben).
# =====================================================================================
FH = 3.6          # storey height of the old town
SHOP_H = 4.5      # tall ground floor


def river_free(q, pad=3.0):
    return river_d(q) > RIVER_W / 2 + pad


def tc_lamp(p, x, y, post, glow):
    """Viennese lantern: slim post + glowing lantern frustum (18 tris)."""
    p.cyl(x, y, 0.15, 0.1, 4.2, post, segs=4, cap=False)
    p.box(x, y, 4.35, 0.55, 0.55, 0.7, 0.785, glow, inset=0.12)


def tc_lamps(p, blocks, zone, every, max_rank, post, glow):
    """Like core.street_lamps, but never in the river and never outside the zone."""
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B)
            ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            for t in np.arange(6, L - 4, every):
                q = (A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2)
                if river_free(q) and pip(q, POLY[zone]) and dedge(q, POLY[zone]) > 1.5:
                    tc_lamp(p, *q, post, glow)


def dormer(b, x, y, a, z, m_wall, m_roof):
    b.box(x, y, z, 1.5, 1.4, 1.3, a, m_wall, top=False, us=12, vs=4 * FH)
    gable(b, x, y, a + math.pi / 2, 1.4, 1.5, z + 1.3, 0.9, m_roof)


def corner_tower(b, x, y, z0, zt, m, cornice, caps):
    """Octagonal corner tower rising a storey above the eaves, with a dome,
    an onion or a tall slate spire."""
    r = 2.8
    b.cyl(x, y, z0, r, zt + FH - z0, m, segs=8, cap=False, us=12, vs=4 * FH, phase=math.pi / 8)
    z = zt + FH
    b.cyl(x, y, z, r + 0.35, 0.6, cornice, segs=8, phase=math.pi / 8)
    kind = R.choice(["dome", "onion", "spire"])
    slate, patina = caps
    if kind == "dome":
        b.sphere(x, y, z + 0.6, r, patina, segs=8, rings=3, hemi=True, scale=(1, 1, 1.25))
        b.cyl(x, y, z + 0.6 + r * 1.2, 0.5, 1.4, cornice, segs=4)
        b.cyl(x, y, z + 2.0 + r * 1.2, 0.6, 1.6, patina, segs=4, r_top=0)
    elif kind == "onion":
        b.sphere(x, y, z + 2.2, r * 0.95, patina, segs=8, rings=4, scale=(1, 1, 1.0))
        b.cyl(x, y, z + 2.2 + r * 0.9, 0.9, 3.0, patina, segs=8, r_top=0)
    else:
        b.cyl(x, y, z + 0.6, r + 0.1, r * 3.0, slate, segs=8, r_top=0, phase=math.pi / 8)


def tc_house(b, x, y, a, w, d, rank, M, palace=False):
    """One Viennese house; returns its eaves height."""
    f = int(R.integers(4, 6)) if palace else int(R.choice([3, 4, 4, 5, 5]))
    m = M["stone"]()
    zt = SHOP_H + f * FH
    # ground floor: shops, on main streets sometimes an arcade (recessed shops + columns)
    arcade = (palace or rank <= 1) and w > 11 and R.random() < (0.6 if palace else 0.25)
    shop = M["shops"][R.integers(len(M["shops"]))]
    if arcade:
        sx, sy = rot(x, y, a, 0, 1.4)
        b.box(sx, sy, 0, w, d - 2.8, SHOP_H, a, shop, top=False, us=12, vs=SHOP_H)
        n = max(3, int(w / 3.6))
        for k in range(n + 1):
            cx_, cy_ = rot(x, y, a, -w / 2 + 0.5 + k * (w - 1) / n, -d / 2 + 0.5)
            b.cyl(cx_, cy_, 0, 0.42, SHOP_H, M["cornice"], segs=6, cap=False)
        b.box(x, y, SHOP_H - 0.6, w, d, 0.6, a, M["cornice"], top=False, us=2, vs=0.6, bottom=M["cornice"])   # arcade lintel + ceiling
    else:
        b.box(x, y, 0, w, d, SHOP_H, a, shop, top=False, us=12, vs=SHOP_H)
    # string course: closed top and underside, or the 0.2 m ledge is a slot into the building
    b.box(x, y, SHOP_H, w + 0.4, d + 0.4, 0.35, a, M["cornice"], top=M["cornice"], us=2, vs=0.35, bottom=M["cornice"])
    b.box(x, y, SHOP_H + 0.35, w, d, zt - SHOP_H - 0.35, a, m, top=False, us=12, vs=4 * FH, u0=R.integers(4) / 4)
    # giant-order pilasters on grand fronts
    if (palace or rank <= 1) and R.random() < (0.7 if palace else 0.3):
        # on the lines between the window bays the kit cuts, never over a window
        pw = min(0.7, kit.bay_gap(m, w, 12) * 0.8)
        for s_ in (kit.bay_lines(m, w, 12) if pw >= 0.3 else []):
            px, py = rot(x, y, a, -w / 2 + s_, -d / 2 - 0.2)
            b.box(px, py, SHOP_H + 0.35, pw, 0.4, zt - SHOP_H - 0.35, a, M["cornice"], top=False, us=2, vs=4)
    # cornice: frieze + overhanging main cornice
    b.box(x, y, zt - 0.4, w + 0.3, d + 0.3, 0.4, a, M["cornice"], top=False, us=2, vs=0.4)
    b.box(x, y, zt, w + 0.9, d + 0.9, 0.6, a, M["cornice"], us=2, vs=0.6, top=M_roof, bottom=M["cornice"])
    zr = zt + 0.6
    roof = R.choice(["mansard", "mansard", "mansard", "pavilion", "gable", "flat"] if not palace else ["mansard", "mansard", "flat"])
    if roof == "mansard":
        mh = R.uniform(3.4, 4.4)
        b.box(x, y, zr, w, d, mh, a, M["slate"], inset=min(2.0, d / 4), us=4, vs=4, top=M_roof)
        for k in range(max(1, int(w / 6))):
            dx, dy = rot(x, y, a, -w / 2 + 3 + k * 6 + (w - 6 * max(1, int(w / 6))) / 2, -d / 2 + 1.4)
            dormer(b, dx, dy, a, zr + 0.6, m, M["slate"])
    elif roof == "pavilion":
        b.box(x, y, zr, w, d, R.uniform(4, 6), a, M["copper"], inset=min(w, d) / 2 - 1.0, us=4, vs=4)
    elif roof == "gable":
        gable(b, x, y, a, w, d, zr, R.uniform(3, 5), [M["slate"], M["copper"]][R.integers(2)])
    else:   # balustrade on a flat roof
        b.box(x, y, zr, w - 0.2, d - 0.2, 1.0, a, M["cornice"], top=M_roof, us=2, vs=1)
    # central pediment on grand fronts
    if (palace or rank <= 1) and roof != "gable" and R.random() < (0.6 if palace else 0.25):
        px, py = rot(x, y, a, 0, -d / 2 + 0.8)
        gable(b, px, py, a + math.pi / 2, 2.0, min(w * 0.45, 12), zr - 0.1, R.uniform(2.0, 3.0), M["cornice"])
    # oriel bay on the street front
    if not palace and R.random() < 0.3 and w > 11:
        ox, oy = rot(x, y, a, R.uniform(-w / 4, w / 4), -d / 2 - 0.6)
        b.box(ox, oy, SHOP_H + 3, 3.6, 1.2, zt - SHOP_H - 3.6, a, m, top=M["slate"], us=12, vs=4 * FH, bottom=M["cornice"])
    # domed corner tower on corners of main streets (and on palaces)
    if w > 10 and (palace or rank <= 1) and R.random() < (0.5 if palace else 0.2):
        s = R.choice([-1, 1])
        tx, ty = rot(x, y, a, s * (w / 2 - 2.2), -d / 2 + 2.2)
        corner_tower(b, tx, ty, SHOP_H, zt, m, M["cornice"], (M["slate"], M["patina"]))
    elif R.random() < 0.5:   # chimney stack
        cx_, cy_ = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(0, d / 3))
        b.box(cx_, cy_, zr, 0.8, 1.4, 4.2, a, M["cornice"], us=2, vs=2)
    return zt


def tc_square(b, p, M, sq):
    """Main square: paving, plague column, fountain, statue, cafe terraces,
    poster columns, benches, trees in planters and a ring of lanterns."""
    x, y = sq
    p.cyl(x, y, 0.0, 36, 0.35, M_paving, segs=24, us=8, vs=8)   # plaza layer 0.35
    # fountain + plague column (Pestsaule)
    p.cyl(x, y, 0.12, 6.0, 1.2, M["cornice"], segs=12); p.cyl(x, y, 0.12, 5.4, 0.9, M_water, segs=12)
    p.box(x, y, 1.3, 2.6, 2.6, 3.0, 0, M["cornice"], us=2, vs=3)
    for i, (r1, r2, h) in enumerate([(1.1, 0.9, 6), (0.9, 0.5, 5), (0.6, 0.2, 4)]):
        p.cyl(x, y, 4.3 + i * 5.2, r1, h, M["cornice"] if i < 2 else M["patina"], segs=6, r_top=r2)
    p.sphere(x, y, 19.2, 0.9, M["gold"], segs=6, rings=3)
    # bronze statue on a plinth with a lion fountain basin (trade_center.jpg foreground)
    sx, sy = x + 14, y - 10
    p.cyl(sx, sy, 0.3, 3.2, 0.7, M["cornice"], segs=8); p.cyl(sx, sy, 0.3, 2.8, 0.55, M_water, segs=8)
    p.box(sx, sy, 0.3, 2.4, 2.4, 3.4, 0.3, M["cornice"], us=2, vs=2)
    p.cyl(sx, sy, 3.7, 0.6, 2.6, M["bronze"], segs=6, r_top=0.35)
    p.sphere(sx, sy, 6.6, 0.38, M["bronze"], segs=6, rings=3)
    # cafe terraces: cream umbrellas over little tables
    for (cx_, cy_) in [(x - 17, y + 9), (x + 4, y + 22), (x - 8, y - 20)]:
        for k in range(4):
            ux, uy = cx_ + (k % 2) * 5.0 + R.uniform(-0.5, 0.5), cy_ + (k // 2) * 5.0 + R.uniform(-0.5, 0.5)
            p.cyl(ux, uy, 0.35, 0.06, 2.4, M_metal, segs=3, cap=False)
            p.cyl(ux, uy, 2.4, 2.0, 0.8, M["canvas"], segs=6, r_top=0.05)
            p.cyl(ux, uy, 0.35, 0.5, 0.75, M["canvas"], segs=4)
    # Litfass poster columns (unlit) and benches
    for k, ang in enumerate([0.5, 2.2, 3.9, 5.3]):
        cx_, cy_ = x + 27 * math.cos(ang), y + 27 * math.sin(ang)
        p.cyl(cx_, cy_, 0.35, 0.75, 3.0, M["poster"], segs=8, cap=False, us=4.7, vs=3)
        p.cyl(cx_, cy_, 3.35, 0.9, 0.7, M["patina"], segs=8, r_top=0.2)
    for k in range(8):
        ang = k * math.pi / 4 + 0.2
        bx, by = x + 11 * math.cos(ang), y + 11 * math.sin(ang)
        p.box(bx, by, 0.35, 2.0, 0.6, 0.45, ang + math.pi / 2, M["bench"], us=2, vs=1)
    # clipped trees in stone planters at the square edge
    for k in range(6):
        ang = k * math.pi / 3 + 0.9
        tx, ty = x + 32 * math.cos(ang), y + 32 * math.sin(ang)
        p.box(tx, ty, 0.35, 1.6, 1.6, 0.7, 0, M["cornice"], us=2, vs=1)
        tree_round(p, tx, ty, 1.05, 0.75)
    for i in range(12):
        tc_lamp(p, x + 34 * math.cos(i * math.pi / 6 + 0.26), y + 34 * math.sin(i * math.pi / 6 + 0.26), M_metal, M["glow"])


def build():
    name = "trade_center"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    M = dict(
        stone=Picker(pool("TC_Facade", [(col, mix(col, DEEP, 0.75), dict(arch=i % 2 == 0, band=mix(col, DEEP, 0.25)))
                                        for i, col in enumerate(STONE_COLS)])),
        shops=shop_pool("TC", [WARM, (255, 236, 200), (255, 190, 120)]),
        slate=mat("TC_Slate", plain("tx_slate", (58, 64, 74), 16, "h", step=4)),
        copper=mat("TC_Copper", plain("tx_copper", (150, 92, 70), 16, "h", step=4)),
        patina=mat("TC_Patina", plain("tx_patina", (112, 160, 140), 22)),
        cornice=mat("TC_Cornice", plain("tx_cornice", (232, 226, 214), 12, "v", step=4)),
        gold=mat("TC_Gold", color=(214, 170, 80), emit_color=(255, 200, 110), emit=0.6, rough=0.35, metal=0.8),
        bronze=mat("Bronze", color=(52, 50, 62), rough=0.4, metal=0.6),
        canvas=mat("TC_Canvas", plain("tx_canvas", (226, 214, 188), 10, "v", step=4, line_c=(200, 186, 160))),
        poster=mat("TC_Poster", plain("tx_poster", (170, 160, 140), 30, "hv", step=6, line_c=(120, 60, 70))),
        bench=mat("TC_Bench", plain("tx_tcbench", (70, 56, 46), 12, "h", step=3)),
        glow=mat("TC_Lantern", color=WARM, emit_color=WARM, emit=2.0),
    )
    sq = W(*TC_SQUARE); lm = W(*LANDMARK)
    blocks, slots = lay_out(name, dict(block=4200, widths=[13, 9, 7, 6], jitter=0.45, width=(9, 18), depth=(12, 18),
                                       gap=(0, 0.5), setback=0.5), Excl([(sq[0], sq[1], 52), (lm[0], lm[1], 27)]))
    sidewalks(p, blocks, M_paving)
    for (x, y, a, w, d, rank) in slots:
        zt = tc_house(b, x, y, a, w, d, rank, M)
        if rank <= 1: street_ad(b, x, y, a, w, d, zt, 0.08, z_max=10)
    tc_lamps(p, blocks, name, every=18, max_rank=2, post=M_metal, glow=M["glow"])

    # palaces framing the main square, fronts facing its centre
    P = POLY[name]; placed = []
    for k in range(16):
        th = k * 2 * math.pi / 16 + 0.15
        w, d = R.uniform(17, 24), 14.0
        rc = 37 + d / 2
        x, y = sq[0] + rc * math.cos(th), sq[1] + rc * math.sin(th)
        a = th - math.pi / 2
        fp = obb(x, y, a, w, d)
        if all(pip(q, P) and dedge(q, P) > 6 and river_free(q, 4) for q in fp) and not any(overlap(fp, o) for o in placed):
            placed.append(fp)
            zt = tc_house(b, x, y, a, w, d, 0, M, palace=True)
            street_ad(b, x, y, a, w, d, zt, 0.15, z_max=10)
    tc_square(b, p, M, sq)

    # landmark (the dark square on the map): domed trade hall with corner pavilions
    # The hall's back sits 3 m inland of LANDMARK so the river stays clear (was 2 m into it).
    a = math.radians(-33); x, y = rot(lm[0], lm[1], a, 0, -3)
    hall = fac_mat("TC_HallFacade", (236, 228, 210), (60, 56, 70), arch=True, floors=2, band=(200, 190, 176))
    b.box(x, y, 0, 40, 24, 1.2, a, M["cornice"], us=4, vs=1.2)
    b.box(x, y, 1.2, 38, 22, 14, a, hall, top=M_roof, us=12, vs=14)
    b.box(x, y, 15.2, 39, 23, 1.0, a, M["cornice"], us=2, vs=1)
    b.box(x, y, 16.2, 38, 22, 1.0, a, M["cornice"], top=M_roof, us=2, vs=1)   # balustrade
    for sx in (-1, 1):
        for sy in (-1, 1):
            px_, py_ = rot(x, y, a, sx * 16.5, sy * 8.5)
            b.box(px_, py_, 16.2, 6, 6, 3.0, a, hall, top=False, us=12, vs=14)
            b.box(px_, py_, 19.2, 6.6, 6.6, 3.0, a, M["copper"], inset=3.2, us=4, vs=4)
    b.cyl(x, y, 16.2, 8, 4, M["cornice"], segs=12)
    b.sphere(x, y, 20.2, 8.5, M["patina"], segs=12, rings=4, hemi=True, scale=(1, 1, 1.2))
    b.cyl(x, y, 30.2, 1.2, 3, M["gold"], segs=6); b.cyl(x, y, 33.2, 1.4, 2, M["patina"], segs=6, r_top=0)
    for i in range(6):   # portico columns on the inland front
        cx_, cy_ = rot(x, y, a, -12.5 + i * 5, -14.5)
        b.cyl(cx_, cy_, 1.2, 0.7, 11, M["cornice"], segs=6)
    px_, py_ = rot(x, y, a, 0, -14.5)
    b.box(px_, py_, 12.2, 30, 4, 2.0, a, M["cornice"], us=2, vs=2)
    gable(b, *rot(x, y, a, 0, -13.5), a + math.pi / 2, 6, 30, 14.2, 3.5, M["cornice"])
    b.finish(c); p.finish(c)
