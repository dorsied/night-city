"""District: strange. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# STRANGE: nobody lives here. Gutted 5-storey deck-access blocks (starnge.jpg): bare
# floor plates and cross walls, a collapsed bay with a rubble heap, broken skyline.
# Kids from bullshit cross the bridge on a trodden dirt path to the broken
# playground (strange_2.jpg): rusty climbing arches, a play tower with a slide,
# a tipped roundabout, a seesaw, one-chain swing, leaning fence, broken glass.
# No working lights anywhere.
# =====================================================================================
FH = 3.0
NF = 5


def ruin(b, p, x, y, a, w, d, M):
    """Gutted slab: cross walls + floor plates, one collapsed bay down to floor kc."""
    top = NF * FH
    cu = R.uniform(-w / 2 + 6, w / 2 - 12); cw = R.uniform(6, 11)   # collapse zone [cu, cu+cw]
    kc = int(R.integers(0, 3))
    inz = lambda u: cu <= u <= cu + cw
    m = M["ruin"]()
    # what is left of the back wall: a few pieces of different height, gaps between
    cuts = sorted([-w / 2, w / 2] + list(R.uniform(-w / 2 + 4, w / 2 - 4, int(R.integers(2, 4)))))
    for u0, u1 in zip(cuts[:-1], cuts[1:]):
        if R.random() < 0.4: continue
        h = kc * FH + 0.6 if inz((u0 + u1) / 2) else top - FH * int(R.choice([0, 1, 2]))
        if h > 0.5:
            bx, by = rot(x, y, a, (u0 + u1) / 2, d / 2 - 0.2)
            b.box(bx, by, 0, u1 - u0, 0.4, h, a, m, top=M["rubble"], us=12, vs=12, u0=u0 / 12)
    # cross walls (the "cells" of the deck-access block), end walls included
    n = max(3, int(w / 7.2))
    for k in range(n + 1):
        u = -w / 2 + 0.2 + k * (w - 0.4) / n
        h = kc * FH + R.uniform(0, 1.5) if inz(u) else top - FH * int(R.integers(0, 2) if 0 < k < n else R.choice([0, 1, 2]))
        if h > 0.5:
            bx, by = rot(x, y, a, u, 0)
            b.box(bx, by, 0, 0.35 if 0 < k < n else 0.45, d, h, a, m, top=False, us=12, vs=12)
    # floor plates; above the collapse they stop either side of it
    for k in range(1, NF + 1):
        z = k * FH - 0.3
        spans = [(-w / 2, w / 2)] if k <= kc else [(-w / 2, cu), (cu + cw, w / 2)]
        for u0, u1 in spans:
            if k == NF and R.random() < 0.5: u1 -= R.uniform(2, 6)   # roof partly gone too
            if u1 - u0 > 1.5:
                px, py = rot(x, y, a, (u0 + u1) / 2, -0.3)
                b.box(px, py, z, u1 - u0, d + 0.6, 0.3, a, M["slab"], top=M["rubble"], us=4, vs=1)
    # one plate hanging from the edge of the hole into it
    k = kc + 2
    if k <= NF:
        Pt = lambda u, v, z: (*rot(x, y, a, u, v), z)
        b.face([Pt(cu, -d / 2, k * FH), Pt(cu, d / 2, k * FH), Pt(cu + cw * 0.8, d / 2, kc * FH + 0.5), Pt(cu + cw * 0.8, -d / 2, kc * FH + 0.5)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], M["slab"])
    # rubble heap spilling out of the collapsed bay
    hx, hy = rot(x, y, a, cu + cw / 2, -d / 2 + 1)
    p.box(hx, hy, 0, cw + 4, d * 0.8, R.uniform(1.6, 3.0), a, M["rubble"], inset=min(cw + 4, d * 0.8) / 2 - 0.8, us=4, vs=4)
    for _ in range(4):
        rx, ry = rot(x, y, a, R.uniform(-w / 2 - 3, w / 2 + 3), R.uniform(-d / 2 - 5, -d / 2 - 1))
        s = R.uniform(0.6, 2.0); p.box(rx, ry, 0, s, s * 0.8, s * 0.5, R.uniform(0, 3), M["rubble"], top=M["rubble"])


def bent_rail(p, pts, r, m):
    for q0, q1 in zip(pts[:-1], pts[1:]):
        p.tube(q0, q1, r, m, segs=5)


def build():
    name = "strange"; c = zone_coll(name); ground(name, c, M_grass)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    M = dict(
        ruin=Picker(pool("ST_Ruin", [((104, 98, 104), (18, 16, 24), dict(noise=40)), ((120, 104, 92), (18, 16, 24), dict(noise=44)),
                                     ((92, 96, 100), (18, 16, 24), dict(noise=40))])),
        rubble=mat("ST_Rubble", plain("tx_rubble", (110, 104, 108), 50)),
        slab=mat("ST_Slab", plain("tx_stslab", (128, 124, 122), 30, "h", step=4, speck=((80, 76, 80), 0.1))),
    )
    asph = mat("ST_CrackedAsphalt", plain("tx_cracked", ASPHALT, 30, "hv", step=11, line_c=GRASS))
    rust = mat("ST_RustRed", plain("tx_rustred", (190, 52, 48), 50, speck=((90, 80, 90), 0.15)))
    glass = mat("ST_Glass", color=MINT, emit_color=MINT, emit=0.4, rough=0.1)
    dirt = mat("ST_Dirt", plain("tx_stdirt", (92, 78, 62), 26, speck=((60, 70, 54), 0.12)))
    wood = mat("ST_Boards", plain("tx_stboards", (84, 70, 58), 24, "v", step=3, line_c=(44, 36, 32)))
    burnt = mat("ST_Burnt", plain("tx_stburnt", (52, 44, 42), 30, speck=((120, 70, 50), 0.2)))
    roof_t = mat("ST_RoofTeal", plain("tx_stroof", (70, 110, 110), 22, "h", step=4))
    P = POLY[name]
    pg = W(420, 70)
    clear = RIVER_W / 2 + 6

    # kids' trail: from the bridge to the playground, a trodden dirt path (paths layer 0.45)
    br = W(545, 252)
    dx, dy = pg[0] - br[0], pg[1] - br[1]; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    t = 2.0
    while not (pip((br[0] + ux * t, br[1] + uy * t), P) and river_d((br[0] + ux * t, br[1] + uy * t)) > RIVER_W / 2 + 4):
        t += 1.0
    st_ = (br[0] + ux * t, br[1] + uy * t)
    mid = ((st_[0] + pg[0]) / 2 - uy * 14, (st_[1] + pg[1]) / 2 + ux * 14)
    end = (pg[0] - ux * 25, pg[1] - uy * 25)
    trail = [q for q in catmull([st_, mid, end], 6) if pip(q, P) and river_d(q) > RIVER_W / 2 + 2]
    for q0, q1 in zip(trail[:-1], trail[1:]):
        l = math.dist(q0, q1); nx, ny = -(q1[1] - q0[1]) / l * 1.1, (q1[0] - q0[0]) / l * 1.1
        p.face([(q0[0] - nx, q0[1] - ny, 0.45), (q0[0] + nx, q0[1] + ny, 0.45), (q1[0] + nx, q1[1] + ny, 0.45), (q1[0] - nx, q1[1] - ny, 0.45)],
               [(0, 0), (1, 0), (1, l / 2), (0, l / 2)], dirt)

    # gutted blocks, roughly following the embankment
    placed = []
    for _ in range(600):
        if len(placed) >= 5: break
        x, y = R.uniform(min(q[0] for q in P), max(q[0] for q in P)), R.uniform(min(q[1] for q in P), max(q[1] for q in P))
        w, d = R.uniform(26, 42), R.uniform(9, 11)
        k = min(range(len(RIVER) - 1), key=lambda i: dseg((x, y), RIVER[i], RIVER[i + 1]))
        a = math.atan2(RIVER[k + 1][1] - RIVER[k][1], RIVER[k + 1][0] - RIVER[k][0]) + R.uniform(-0.25, 0.25)
        fp = obb(x, y, a, w, d); big = obb(x, y, a, w + 16, d + 16)
        if all(pip(q, P) and dedge(q, P) > 5 and river_d(q) > clear and math.hypot(q[0] - pg[0], q[1] - pg[1]) > 36 for q in fp) \
                and not any(overlap(big, o) for o in placed) and min(dseg(q, *seg) for q in fp for seg in zip(trail[:-1], trail[1:])) > 5:
            placed.append(fp)
            ruin(b, p, x, y, a, w, d, M)

    # burnt-out car on the trail side
    cx, cy = trail[len(trail) // 3] if trail else pg
    p.box(cx + 4, cy + 3, 0, 4.2, 1.8, 0.9, 0.6, burnt, top=burnt)
    p.box(cx + 4.2, cy + 3.1, 0.9, 2.2, 1.6, 0.6, 0.6, burnt, top=burnt, inset=0.25)

    # ---- the broken playground ----
    x, y = pg
    p.cyl(x, y, 0, 26, 0.25, asph, segs=12, us=8, vs=8)           # playground layer 0.25
    for i in range(4):   # rusty climbing arches (starnge.jpg), one sagging
        x0 = x - 6 + i * 2
        p.tube((x0, y - 2, 0.25), (x0, y - 2, 2.4), 0.12, rust); p.tube((x0, y - 2, 2.4), (x0, y + 1, 2.4), 0.12, rust)
        p.tube((x0, y + 1, 2.4), (x0, y + 1, 0.6 if i == 2 else 0.25), 0.12, rust)
    p.tube((x - 6, y - 2, 1.2), (x, y - 2, 1.2), 0.08, rust); p.tube((x - 6, y + 1, 1.6), (x - 2, y + 1, 1.0), 0.08, rust)
    bent_rail(p, [(x - 10, y - 4, 0.25), (x - 10, y - 4, 2.2), (x - 9.2, y - 4, 2.9), (x - 8.2, y - 4, 2.4), (x - 8.6, y - 3, 0.7), (x - 9.6, y - 2.4, 0.3)], 0.16, rust)
    tx, ty = x + 6, y + 5   # play tower with roof + slide (strange_2.jpg)
    for dx_ in (-1.5, 1.5):
        for dy_ in (-1.5, 1.5):
            p.box(tx + dx_, ty + dy_, 0.25, 0.25, 0.25, 4.0, 0, rust, top=False)
    p.face([(tx - 1.7, ty - 1.7, 1.9), (tx + 1.7, ty - 1.7, 2.2), (tx + 1.7, ty + 1.7, 2.2), (tx - 1.7, ty + 1.7, 1.9)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], M_metal)                                         # sagging deck
    p.box(tx, ty, 4.2, 4.4, 4.4, 1.4, 0, roof_t, inset=2.1)
    p.face([(tx + 1.7, ty - 0.6, 2.0), (tx + 1.7, ty + 0.6, 2.0), (tx + 6.5, ty + 0.6, 0.35), (tx + 6.5, ty - 0.6, 0.35)],
           [(0, 0), (1, 0), (1, 1), (0, 1)], M_metal)
    for s_ in (-0.65, 0.65):   # slide side rails
        p.tube((tx + 1.7, ty + s_, 2.3), (tx + 6.5, ty + s_, 0.6), 0.06, M_metal, segs=4)
    # swing frame with one chain left, the seat lying on the ground
    p.tube((x - 4, y + 8, 0.25), (x - 4, y + 8, 3.2), 0.1, rust); p.tube((x + 1, y + 8, 0.25), (x + 1, y + 8, 3.2), 0.1, rust)
    p.tube((x - 4, y + 8, 3.2), (x + 1, y + 8, 3.2), 0.1, rust); p.tube((x - 2, y + 8, 3.2), (x - 2.2, y + 8.3, 0.6), 0.03, M_metal)
    p.box(x - 2.2, y + 8.6, 0.25, 1.2, 0.5, 0.1, 0.4, M_metal)
    # roundabout knocked off its axle, tipped on one edge
    rx, ry = x - 9, y + 6; tilt = 0.35
    ring = [(rx + 2.0 * math.cos(i * math.pi / 4), ry + 2.0 * math.sin(i * math.pi / 4),
             0.4 + 2.0 * math.cos(i * math.pi / 4) * tilt + 0.7) for i in range(8)]
    p.face(ring, [(0.5 + 0.5 * math.cos(i * math.pi / 4), 0.5 + 0.5 * math.sin(i * math.pi / 4)) for i in range(8)], rust)
    p.tube((rx, ry, 0.25), (rx + 0.3, ry, 1.1), 0.08, M_metal, segs=4)
    # seesaw stuck down on one side
    sx, sy = x + 2, y - 8
    p.box(sx, sy, 0.25, 0.4, 0.8, 0.7, 0, rust, top=False)
    p.box(sx, sy, 0.25, 4.6, 0.35, 0.12, 0, rust)   # broken plank lying flat
    p.tube((sx - 2.2, sy, 0.45), (sx + 1.8, sy, 1.3), 0.08, rust, segs=4)
    # leaning board fence on the river side (starnge.jpg)
    fx, fy = x - 19, y - 15
    for k in range(4):
        a_ = -0.35 + R.uniform(-0.1, 0.1); lean = R.uniform(0.2, 0.9)
        x0, y0 = fx + k * 4.6 * math.cos(-0.35), fy + k * 4.6 * math.sin(-0.35)
        x1, y1 = x0 + 4.4 * math.cos(a_), y0 + 4.4 * math.sin(a_)
        nx, ny = -math.sin(a_) * lean, math.cos(a_) * lean
        if pip((x0, y0), P) and river_d((x0, y0)) > clear:
            p.face([(x0, y0, 0.25), (x1, y1, 0.25), (x1 + nx, y1 + ny, 2.0), (x0 + nx, y0 + ny, 2.0)],
                   [(0, 0), (2, 0), (2, 1), (0, 1)], wood)
    for _ in range(40):   # broken glass: flat shards
        gx, gy = x + R.uniform(-14, 14), y + R.uniform(-12, 12); s = R.uniform(0.2, 0.6); r_ = R.uniform(0, 3)
        p.face([(gx + s * math.cos(r_ + k * 2.1), gy + s * math.sin(r_ + k * 2.1), 0.28) for k in range(3)],
               [(0, 0), (1, 0), (0, 1)], glass)
    for q in trail[4::9]:   # dead street lamps along the trail, some snapped (no light here)
        h = 5.0 if R.random() < 0.5 else R.uniform(1.5, 3.0)
        p.cyl(q[0] + 2.5, q[1] + 1.5, 0, 0.1, h, M_metal, segs=3, cap=False)
        if h > 4: p.box(q[0] + 2.5, q[1] + 1.5, h, 0.5, 1.0, 0.25, 0.3, M_metal, top=False)
    # overgrowth: trees round the playground, shrubs in the ruins
    n = 0
    for _ in range(80):
        if n >= 10: break
        tx_, ty_ = x + R.uniform(-34, 34), y + R.uniform(-30, 30)
        if pip((tx_, ty_), P) and dedge((tx_, ty_), P) > 2 and river_d((tx_, ty_)) > clear and math.hypot(tx_ - x, ty_ - y) > 18:
            tree_round(p, tx_, ty_, 0, R.uniform(0.8, 1.4)); n += 1
    for fp in placed:
        for _ in range(3):
            q = fp[int(R.integers(4))]; cx_, cy_ = (fp[0][0] + fp[2][0]) / 2, (fp[0][1] + fp[2][1]) / 2
            sx_, sy_ = q[0] + (q[0] - cx_) * 0.15, q[1] + (q[1] - cy_) * 0.15
            if pip((sx_, sy_), P) and river_d((sx_, sy_)) > clear:
                p.sphere(sx_, sy_, 0, R.uniform(1.0, 2.0), M_leaf, segs=5, rings=2, hemi=True, scale=(1, 1, 0.7))
    b.finish(c); p.finish(c)
