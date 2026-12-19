"""District: lil_sapporo. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# LIL SAPPORO: calm middle class, ~5 floors, Odori-style park boulevard + TV tower.
# Dense mid-rise blocks (mansions with balcony bands, stepped tops, L-shapes, small
# offices, pencil buildings), shops with canvas awnings at street level, rooftop
# water tanks; Odori park cut into blocks by cross streets with flower beds,
# fountains and benches; a steel-lattice TV tower with a clock at its west end.
# =====================================================================================
FL = 3.1   # storey height


def ls_lay_out(zone, st, excl):
    """core.lay_out, but a slot that hits the park, the river or the zone edge is
    pushed deeper into its block (up to 18 m) before it is given up, so the
    blocks along Odori and the district edge get frontage too."""
    P = POLY[zone]
    if sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) < 0:
        P = P[::-1]
    blocks = split_blocks([(q, 0) for q in P], st["block"], st["widths"], st["jitter"])
    slots, placed = [], []
    clear = RIVER_W / 2 + 4
    for blk in blocks:
        pts = [q for q, _ in blk]; m = len(blk)
        for i in range(m):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % m]
            L = math.dist(A, B)
            if L < 8: continue
            ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux
            a = math.atan2(uy, ux)
            t = R.uniform(0, 2)
            while t < L - 6:
                w = min(R.uniform(*st["width"]), L - t)
                if w < 6: break
                d0 = R.uniform(*st["depth"]); ok = False
                for sb in np.arange(st["setback"], st["setback"] + 19, 3.0):
                    d = d0
                    for _ in range(2):
                        x = A[0] + ux * (t + w / 2) + nx * (sb + d / 2); y = A[1] + uy * (t + w / 2) + ny * (sb + d / 2)
                        fp = obb(x, y, a, w, d)
                        ok = all(pip(q, pts) for q in fp) and all(dedge(q, P) > 6 for q in fp) \
                            and all(river_d(q) > clear for q in fp + [(x, y)]) and not any(excl.hit(q, 2) for q in fp + [(x, y)]) \
                            and not any(overlap(fp, o) for o in placed)
                        if ok: break
                        d *= 0.7
                    if ok: break
                if ok:
                    placed.append(fp); slots.append((x, y, a, w, d, rank if sb < st["setback"] + 1 else 3))
                t += w + R.uniform(*st["gap"])
    return blocks, slots


def ls_lamps(p, blocks, zone, every, max_rank):
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            for t in np.arange(6, L - 4, every):
                q = (A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2)
                if river_d(q) > RIVER_W / 2 + 3 and pip(q, POLY[zone]):
                    p.cyl(*q, 0.15, 0.1, 5.0, M_metal, segs=4, cap=False)
                    p.box(*q, 5.0, 0.9, 0.35, 0.25, math.atan2(uy, ux), M_neon["warm"])


def ls_tree(p, x, y, z, s, crown):
    """Light street tree (26 tris)."""
    p.cyl(x, y, z, 0.18 * s, 2.4 * s, M_bark, segs=3, cap=False)
    p.sphere(x, y, z + 3.4 * s, 1.6 * s, crown, segs=5, rings=3, scale=(1, 1, 0.9))


def ls_street_trees(p, blocks, zone, every, max_rank, crown):
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            for t in np.arange(9, L - 4, every):
                q = (A[0] + ux * t - uy * 1.6, A[1] + uy * t + ux * 1.6)
                if river_d(q) > RIVER_W / 2 + 3 and pip(q, POLY[zone]):
                    ls_tree(p, *q, 0.15, R.uniform(0.85, 1.1), crown)


def awning(b, x, y, a, w, d, m):
    """Sloped canvas awning over a shop front."""
    P = lambda u, v, z: (*rot(x, y, a, u, v), z)
    hw = w / 2
    b.face([P(-hw, -d / 2, 3.3), P(hw, -d / 2, 3.3), P(hw, -d / 2 - 1.5, 2.7), P(-hw, -d / 2 - 1.5, 2.7)],
           [(0, 0), (w / 2, 0), (w / 2, 1), (0, 1)], m)


def ls_house(b, x, y, a, w, d, rank, M):
    f = int(R.choice([4, 5, 5, 5, 5, 6, 6, 7, 8])); h = f * FL
    kind = R.choice(["mansion", "mansion", "setback", "lshape", "office", "plain"] + (["pencil"] if w < 15 else []))
    m = M["office"]() if kind == "office" else M["facs"]()
    shop = rank <= 2 and R.random() < 0.7
    b.box(x, y, 0, w, d, 3.5, a, M["shops"][R.integers(len(M["shops"]))] if shop else m, top=False, us=12, vs=3.5)
    if shop and R.random() < 0.75:
        k = int(R.integers(1, 3)); sw = w / k
        for j in range(k):   # one awning per shop unit, each its own colour
            ax, ay = rot(x, y, a, -w / 2 + sw * (j + 0.5), 0)
            awning(b, ax, ay, a, sw - 0.6, d, M["canvas"][R.integers(len(M["canvas"]))])
    if kind == "pencil":
        h = max(h, 7 * FL)
    if kind == "setback":
        b.box(x, y, 3.5, w, d, h - 3.5 - 2 * FL, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
        sx, sy = rot(x, y, a, 0, 1.5); b.box(sx, sy, h - 2 * FL, w - 3, d - 3, 2 * FL, a, m, top=M_roof, us=12, vs=12)
        top = h
    elif kind == "lshape":
        b.box(x, y, 3.5, w, d, h - 3.5, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
        sx, sy = rot(x, y, a, -w / 4, 0); b.box(sx, sy, h, w / 2, d, 2 * FL, a, m, top=M_roof, us=12, vs=12)
        top = h
    else:
        b.box(x, y, 3.5, w, d, h - 3.5, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4); top = h
    if kind == "mansion":   # continuous balcony slabs with solid parapets
        for k in range(1, f):
            bx, by = rot(x, y, a, 0, -d / 2 - 0.6)
            b.box(bx, by, k * FL + 0.4, w - 1.0, 1.2, 1.0, a, M["balc"], us=4, vs=1)
    if kind == "office":   # horizontal sun-shade fins
        for k in (2, 4):
            if k * FL < h - 1:
                bx, by = rot(x, y, a, 0, -d / 2 - 0.3); b.box(bx, by, k * FL + 3.5 - FL, w + 0.4, 0.8, 0.3, a, M["balc"], top=False, us=4, vs=1)
    if kind in ("office", "plain"):   # parapet
        b.box(x, y, top, w, d, 0.9, a, m, top=False, us=12, vs=12)
    # rooftop: elevator room + round water tank on legs, sometimes a dark sign frame
    ex, ey = rot(x, y, a, R.uniform(-w / 4, w / 4), R.uniform(0, d / 4))
    b.box(ex, ey, top, 3.0, 3.6, 2.6, a, m, top=M_roof, us=12, vs=12)
    if R.random() < 0.55:
        tx, ty = rot(x, y, a, R.uniform(-w / 3, w / 3), R.uniform(-d / 4, d / 4))
        b.cyl(tx, ty, top + 1.0, 1.1, 2.0, M["tank"], segs=6)
        b.box(tx, ty, top, 1.6, 1.6, 1.0, a, M_metal, top=False)
    if rank <= 1:
        street_ad(b, x, y, a, w, d, top, 0.16, z_max=14)
    return top


def tv_tower(b, x, y, ang, M):
    """Sapporo-style TV tower: four splayed steel legs with braces, deck with clock, antenna."""
    H = 90.0; r0, r1 = 9.0, 3.2
    hw = lambda z: r0 + (r1 - r0) * z / H
    def leg(sx, sy, z): return (*rot(x, y, ang, sx * hw(z), sy * hw(z)), z)
    C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sy in C:
        b.tube(leg(sx, sy, 0), leg(sx, sy, H), 0.55, M["steel"], segs=4)
        b.box(*rot(x, y, ang, sx * r0, sy * r0), 0, 2.4, 2.4, 1.2, ang, M_stone)
    levels = [0, 14, 27, 39, 50, 60, 69, 77, 84, H]
    for i in range(1, len(levels)):
        z0, z1 = levels[i - 1], levels[i]
        for k in range(4):
            (ax, ay), (bx, by) = C[k], C[(k + 1) % 4]
            b.tube(leg(ax, ay, z1), leg(bx, by, z1), 0.22, M["steel"], segs=3)
            b.tube(leg(ax, ay, z0), leg(bx, by, z1), 0.15, M["steel"], segs=3)
            b.tube(leg(bx, by, z0), leg(ax, ay, z1), 0.15, M["steel"], segs=3)
    # base building between the legs
    b.box(x, y, 0, 12, 12, 8, ang, M["base"], top=M_roof, us=12, vs=8)
    # observation deck (two storeys) with the big clock facing the park
    b.box(x, y, H - 2, 9.5, 9.5, 6.5, ang, M["deck"], top=M_roof, us=6, vs=6.5)
    b.box(x, y, H + 4.5, 10.2, 10.2, 0.5, ang, M_metal)
    cx, cy = rot(x, y, ang + math.pi / 2, 0, -5.0)
    panel(b, cx, cy, H - 13, ang + math.pi / 2, 7.0, 3.2, M["clock"], depth=0.4)
    panel(b, *rot(x, y, ang - math.pi / 2, 0, -5.0), H - 13, ang - math.pi / 2, 7.0, 3.2, M["clock"], depth=0.4)
    # antenna: red/white banded mast
    b.cyl(x, y, H + 5, 1.6, 22, M["mast"], segs=4, r_top=0.8, us=8, vs=11, phase=math.pi / 4 + ang)
    b.cyl(x, y, H + 27, 0.35, 12, M_metal, segs=4, r_top=0.08)
    b.box(x, y, H + 39, 0.6, 0.6, 0.6, 0, M_neon["pink"])


def build():
    name = "lil_sapporo"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    rw = np.zeros((32, 8, 3)); rw[:] = (230, 230, 236); rw[::8] = (200, 60, 64); rw[1::8] = (200, 60, 64); rw[2::8] = (200, 60, 64); rw[3::8] = (200, 60, 64)
    clk = np.zeros((16, 32, 3)); clk[:] = (16, 20, 24)
    for k, dg in enumerate([(4, 7, 9, 10), (14, 17, 20, 23)]):   # "12:00"-ish segment digits
        for x0 in dg:
            clk[4:12, x0 + 2:x0 + 4] = (240, 236, 220); clk[4:6, x0:x0 + 3] = (240, 236, 220)
    clk[6, 15:17] = clk[9, 15:17] = (240, 236, 220)
    M = dict(
        facs=Picker(pool("LS_Facade", [((226, 226, 230), (70, 80, 96)), ((214, 204, 186), (70, 64, 60)), ((186, 188, 192), (60, 66, 80)),
                                       ((160, 96, 80), (50, 44, 48), dict(band=(190, 180, 170))), ((120, 140, 160), (40, 50, 66)),
                                       ((236, 226, 206), (90, 70, 60), dict(band=(120, 90, 70))), ((150, 160, 150), (50, 60, 60)),
                                       ((200, 190, 200), (66, 60, 80)), ((198, 176, 150), (70, 60, 56)), ((140, 90, 70), (40, 36, 40), dict(band=(170, 150, 130)))])),
        office=Picker(pool("LS_Office", [((150, 170, 186), (60, 84, 104), dict(band=(200, 204, 210))), ((210, 212, 214), (70, 92, 110)),
                                         ((116, 124, 132), (50, 70, 90), dict(band=(170, 176, 180)))])),
        shops=shop_pool("LS", [WARM, (220, 240, 255), (255, 210, 220)], n=4),
        balc=mat("LS_Balcony", plain("tx_lsbalc", (200, 200, 204), 10, "v", step=4)),
        canvas=[mat(f"LS_Awning{i}", plain(f"tx_lsawn{i}", col, 10, "v", step=4, line_c=mix(col, (240, 236, 226), 0.5)))
                for i, col in enumerate([(60, 92, 78), (150, 82, 62), (58, 70, 104), (196, 186, 164), (124, 60, 72)])],
        tank=mat("LS_Tank", plain("tx_lstank", (196, 200, 204), 8, "h", step=4)),
        steel=mat("LS_TVSteel", color=(200, 92, 58), rough=0.6, metal=0.3),
        base=fac_mat("LS_TVBase", (210, 206, 200), (60, 70, 84), floors=2),
        deck=mat("LS_TVDeck", plain("tx_lsdeck", (70, 88, 104), 8, "h", step=8, line_c=(210, 210, 214))),
        mast=mat("LS_TVTower", to_image("tx_tvtower", u8(rw))),
        clock=mat("LS_Clock", to_image("tx_lsclock", u8(clk)), emit_img=to_image("tx_lsclock_e", u8(clk)), emit=1.4, rough=0.3),
    )
    crown = mat("LS_Crown", plain("tx_lscrown", mix(MINT, DEEP, 0.5), 30, speck=(mix(GRASS, (230, 200, 120), 0.2), 0.1)))
    flowers = mat("LS_Flowers", plain("tx_lsflower", (60, 80, 60), 20, speck=((190, 150, 210), 0.35)))
    bench = mat("LS_Bench", plain("tx_lsbench", (92, 70, 52), 10, "h", step=3))
    P = POLY[name]
    s0 = ((P[0][0] + P[3][0]) / 2, (P[0][1] + P[3][1]) / 2); s1 = ((P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2)
    ang = math.atan2(s1[1] - s0[1], s1[0] - s0[0]); L = math.dist(s0, s1)
    blocks, slots = ls_lay_out(name, dict(block=2700, widths=[14, 9, 7], jitter=0.3, width=(10, 22), depth=(11, 17),
                                       gap=(0, 2.5), setback=1.2), Excl(capsules=[(*s0, *s1, 16)]))
    sidewalks(p, blocks, M_paving)
    for (x, y, a, w, d, rank) in slots:
        ls_house(b, x, y, a, w, d, rank, M)
    ls_lamps(p, blocks, name, every=28, max_rank=1)
    ls_street_trees(p, blocks, name, every=17, max_rank=1, crown=crown)

    # Odori park: grass blocks between cross streets, central path, flower beds,
    # elm rows, fountains, benches, lamps
    seg, gapw, t = 78.0, 14.0, 6.0
    segs_ = []
    while t + 30 < L - 6:
        e = min(t + seg, L - 6); segs_.append((t, e)); t = e + gapw
    for i, (t0, t1) in enumerate(segs_):
        cx, cy = rot(s0[0], s0[1], ang, (t0 + t1) / 2, 0); ln = t1 - t0
        p.box(cx, cy, 0, ln, 26, 0.35, ang, M_grass, top=M_grass, us=8, vs=8, tile_top=8)
        p.box(cx, cy, 0, ln, 4, 0.45, ang, M_paving, top=M_paving, us=8, vs=8, tile_top=8)
        for tt in np.arange(t0 + 4, t1 - 2, 10):
            for side in (-1, 1):
                tx, ty = rot(s0[0], s0[1], ang, tt, side * 10); tree_round(p, tx, ty, 0.35, R.uniform(0.9, 1.2))
        if i == 0: continue   # TV tower block
        for side in (-1, 1):   # flower beds either side of the path
            for fb in (-ln / 4, ln / 4):
                fx, fy = rot(cx, cy, ang, fb, side * 5); p.box(fx, fy, 0.35, min(16, ln / 3), 3.0, 0.1, ang, flowers, top=flowers, us=4, vs=4)
            for tt in np.arange(-ln / 2 + 6, ln / 2 - 4, 12):
                bx, by = rot(cx, cy, ang, tt, side * 2.8); p.box(bx, by, 0.45, 1.8, 0.5, 0.45, ang, bench, us=2, vs=1)
        if i % 2 == 1:   # fountain in the middle of every other park block
            fx, fy = cx, cy
            p.cyl(fx, fy, 0.35, 5, 0.6, M_stone, segs=10); p.cyl(fx, fy, 0.35, 4.6, 0.5, M_water, segs=10)
            p.cyl(fx, fy, 0.6, 0.3, 2.0, M_neon["mint"], segs=5)
        for side in (-1, 1):
            for tt in (-ln / 2 + 3, 0, ln / 2 - 3):
                lx, ly = rot(cx, cy, ang, tt, side * 2.4)
                p.cyl(lx, ly, 0.45, 0.08, 3.6, M_metal, segs=4, cap=False); p.sphere(lx, ly, 4.15, 0.3, M_neon["warm"], segs=4, rings=2)
    tx, ty = rot(s0[0], s0[1], ang, segs_[0][0] + 22, 0)
    tv_tower(b, tx, ty, ang, M)
    b.finish(c); p.finish(c)
