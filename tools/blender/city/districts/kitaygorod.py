"""District: kitaygorod. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# KITAYGOROD: alt chinatown. The tallest, densest and darkest skyline in the east:
# black glass and gunmetal towers on narrow plots, red/gold only as eaves, pagoda caps
# and bands. Life is on the street: lantern-strung lanes, food stalls, cables zig-zagging
# overhead, stacked screens on the main streets and a paifang gate. Light is warm
# red/gold at street level with cyan tech accents, dark above.
# =====================================================================================
LANE_W = {2: 7.0, 3: 4.5}   # rough street width behind a block edge of this rank


def edges(blocks, min_rank=0, max_rank=9, min_len=0.0):
    """Block edges as (A, B, u, n, L, rank); n points into the block, the street is at -n."""
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            L = math.dist(A, B)
            if rank < min_rank or rank > max_rank or L < min_len: continue
            u = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
            yield A, B, u, (-u[1], u[0]), L, rank


def at(A, u, n, t, s):
    """Point t metres along the edge and s metres into the block (negative = into the street)."""
    return (A[0] + u[0] * t + n[0] * s, A[1] + u[1] * t + n[1] * s)


def sign_board(name, base, ink):
    """Lacquer shop board with a column of gold fake glyphs (not an ad, a shop name)."""
    a = np.zeros((32, 8, 3)); a[:] = base; a[0] = a[-1] = a[:, 0] = a[:, -1] = ink
    for k in range(3): glyph(a, 2, 3 + k * 9, 1, ink)
    img = to_image(name, u8(a))
    return mat(name, img, emit_img=img, emit=0.7)


def build():
    name = "kitaygorod"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    # dark glass / steel only; red and gold appear as thin bands
    towers = Picker(pool("KG_Tower", [((26, 28, 34), (14, 18, 26), dict(band=(150, 40, 40))), ((52, 56, 62), (22, 30, 40)),
                                      ((34, 40, 48), (16, 30, 40)), ((24, 38, 44), (14, 30, 38)),
                                      ((62, 60, 60), (24, 26, 32)), ((38, 34, 36), (20, 22, 28), dict(band=(190, 150, 80)))]))
    shops = shop_pool("KG", [(255, 80, 60), (255, 190, 70), (90, 220, 255), (255, 120, 90)], n=4)
    red = mat("KG_Lacquer", plain("tx_kgred", (150, 34, 32), 16, "v", step=8, line_c=(100, 20, 20)))
    tile = mat("KG_GreenTile", plain("tx_kgtile", (44, 92, 78), 14, "h", step=3, line_c=(26, 60, 52)))
    gold = mat("KG_Gold", color=(220, 170, 80), emit_color=(220, 170, 80), emit=0.6, metal=0.8, rough=0.3)
    lantern = mat("KG_Lantern", color=(255, 70, 40), emit_color=(255, 70, 40), emit=2.5)
    lantern_g = mat("KG_LanternGold", color=(255, 180, 70), emit_color=(255, 180, 70), emit=2.2)
    led = mat("KG_LED", color=(90, 220, 255), emit_color=(90, 220, 255), emit=2.5)
    cable = mat("KG_Cable", color=(16, 16, 18), rough=0.8)
    awn = [mat("KG_AwnRed", color=(190, 40, 34), emit_color=(255, 60, 40), emit=0.35),
           mat("KG_AwnCyan", color=(40, 150, 170), emit_color=(60, 220, 255), emit=0.35),
           mat("KG_AwnGold", color=(200, 150, 60), emit_color=(255, 190, 80), emit=0.35)]
    boards = [sign_board("KG_Board0", (140, 26, 24), (240, 190, 80)), sign_board("KG_Board1", (20, 20, 22), (255, 90, 60)),
              sign_board("KG_Board2", (20, 40, 46), (110, 230, 255))]
    brick = mat("KG_LanePaving", plain("tx_kglane", (78, 58, 56), 14, "hv", step=4, line_c=(56, 40, 40)))
    blocks, slots = lay_out(name, dict(block=1700, widths=[11, 7, 5, 4], jitter=0.5, width=(8, 15), depth=(10, 16),
                                       gap=(0, 1.0), setback=0.5), Excl())
    sidewalks(p, blocks, brick)
    for (x, y, a, w, d, rank) in slots:
        pod = 5.0 + 3.5 * int(R.integers(0, 2))
        h = R.uniform(40, 115) if R.random() < 0.75 else R.uniform(14, 24)
        b.box(x, y, 0, w, d, pod, a, shops[R.integers(len(shops))], top=M_roof, us=12, vs=5)
        b.box(x, y, pod, w + 0.8, d + 0.8, 0.7, a, tile, inset=-0.6, us=4, vs=1)   # flared eave over the shops
        sb = R.uniform(0.5, 3.0); tx, ty = rot(x, y, a, 0, sb / 2)
        tw, td = w - sb, d - sb; m = towers()
        b.box(tx, ty, pod, tw, td, h, a, m, top=M_roof, us=12, vs=12, u0=R.integers(4) / 4)
        top = pod + h; cap = R.random()
        if cap < 0.3:    # pagoda tiers
            r0 = max(tw, td) * 0.75
            for k in range(int(R.integers(2, 4))):
                b.cyl(tx, ty, top, r0 * (1 - 0.22 * k), 2.2, tile, segs=4, r_top=r0 * (1 - 0.22 * k) * 0.55, phase=a + math.pi / 4)
                b.box(tx, ty, top + 2.2, tw * (0.7 - 0.15 * k), td * (0.7 - 0.15 * k), 2.6, a, red, top=M_roof, us=4, vs=4)
                top += 4.8
            b.cyl(tx, ty, top, 0.3, 4, gold, segs=4, r_top=0.05)
        elif cap < 0.6:  # tech crown: cyan LED band + mast
            b.box(tx, ty, top - 1.2, tw + 0.2, td + 0.2, 0.5, a, led, top=False)
            b.cyl(tx, ty, top, 0.3, R.uniform(8, 20), M_metal, segs=4, r_top=0.05)
        elif cap < 0.75:  # slanted glass crown
            b.box(tx, ty, top, tw, td, R.uniform(4, 9), a, m, top=M_roof, inset=min(tw, td) * 0.3, us=12, vs=12)
        else:
            roof_clutter(b, tx, ty, a, tw, td, top, M_metal)
        if rank <= 1:    # Shibuya-style stacks of screens and blades on the main streets
            for _ in range(3): street_ad(b, x, y, a, w, d, pod + h, 0.75, z_max=26)
    # --- lane life (rank >= 2 only): lantern strings, stalls with awnings, cables overhead
    for A, B, u, n, L, rank in edges(blocks, min_rank=2, min_len=10):
        lw = LANE_W[min(rank, 3)]
        if R.random() < 0.7:   # lantern string along the lane, lanterns alternate red / gold
            z0 = R.uniform(5.5, 7.5)
            p.tube((*at(A, u, n, 2, -lw / 2), z0 + 0.5), (*at(A, u, n, L - 2, -lw / 2), z0 + 0.5), 0.04, cable, segs=3)
            for k, t in enumerate(np.arange(3, L - 2, 4.0)):
                lx, ly = at(A, u, n, t, -lw / 2)
                p.sphere(lx, ly, z0 - 0.4 * math.sin(t / L * math.pi), 0.38, lantern if k % 3 else lantern_g,
                         segs=4, rings=2, scale=(1, 1, 1.3))   # closed 8-tri lantern
        for t in np.arange(4, L - 4, R.uniform(6, 9)):   # power / data cables zig-zagging across the lane
            if R.random() < 0.5: continue
            p0 = (*at(A, u, n, t, -0.3), R.uniform(8, 13)); p1 = (*at(A, u, n, t + R.uniform(-3, 3), -lw + 0.3), R.uniform(8, 13))
            p.tube(p0, p1, 0.04, cable, segs=3)
        ang = math.atan2(u[1], u[0])
        for t in np.arange(3, L - 3, 4.5):                # food stalls hugging the block edge
            if R.random() < 0.62: continue
            sx, sy = at(A, u, n, t, -0.7)
            p.box(sx, sy, 0.15, 2.2, 1.1, 1.0, ang, M_metal, top=M_frame, us=2, vs=1)
            ax_, ay_ = at(A, u, n, t, -0.9)
            p.box(ax_, ay_, 2.2, 2.6, 1.6, 0.15, ang, awn[R.integers(len(awn))], inset=-0.15)
            if R.random() < 0.4:   # hanging shop board over the stall
                bx_, by_ = at(A, u, n, t + 1.4, -1.6)
                panel(p, bx_, by_, 2.8, ang + math.pi / 2, 0.7, 2.4, boards[R.integers(len(boards))], depth=0.12)
    street_lamps(p, blocks, every=22, max_rank=1)
    # cyan LED kerb strips on the main streets (tech layer under the lanterns)
    for A, B, u, n, L, rank in edges(blocks, min_rank=1, max_rank=1, min_len=12):
        if R.random() < 0.5: continue
        mx, my = at(A, u, n, L / 2, 0.15)
        p.box(mx, my, 0.15, L - 6, 0.15, 0.12, math.atan2(u[1], u[0]), led, top=led)
    # holograms over three main-street corners, kept well inside the zone
    corners = [q for blk in blocks for (q, r_) in blk if r_ <= 1 and dedge(q, POLY[name]) > 12]
    for k in R.choice(len(corners), min(3, len(corners)), replace=False):
        hx, hy = corners[k]
        hologram(p, hx, hy, 18, R.uniform(10, 14), ["koi", "fox", "idol"][int(k) % 3], a=R.uniform(0, 3))
    # paifang gate on the west entrance, facing the trade center
    gx, gy = W(1515, 470); ga = math.pi / 2
    for s in (-1, 0, 1):
        cx_, cy_ = rot(gx, gy, ga, s * 5, 0); b.box(cx_, cy_, 0, 0.9, 0.9, 7 if s else 9, ga, red, us=2, vs=4)
    b.box(gx, gy, 7, 13, 1.2, 0.9, ga, red, us=4, vs=1)
    b.box(gx, gy, 9, 15, 3.0, 1.6, ga, tile, inset=0.9, us=4, vs=2)
    b.box(gx, gy, 7.6, 3, 0.4, 1.2, ga, gold)
    for s in (-1, 1):   # two big lanterns under the beam
        lx, ly = rot(gx, gy, ga, s * 2.5, 0); p.sphere(lx, ly, 6.0, 0.7, lantern, segs=6, rings=3, scale=(1, 1, 1.2))
    b.finish(c); p.finish(c)
