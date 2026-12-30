"""District: strange. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *
from city import kit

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


def slab(b, x, y, z, w, d, h, a, m, top=None, bottom=None):
    """Box with a bottom face (floor plates, lintels: anything seen from below)."""
    b.box(x, y, z, w, d, h, a, m, top=top, us=1, vs=1)
    q = obb(x, y, a, w, d)[::-1]
    b.face([(px, py, z) for px, py in q], [(px, py) for px, py in q], bottom or m)


def plate(b, pts, t, m):
    """Closed slab from a (roughly planar, CCW seen from its top side) quad, t metres thick."""
    v1 = np.subtract(pts[1], pts[0]); v2 = np.subtract(pts[3], pts[0])
    n = np.cross(v1, v2); n = n / np.linalg.norm(n) * t
    top = [tuple(np.add(q, n / 2)) for q in pts]; bot = [tuple(np.subtract(q, n / 2)) for q in pts]
    uv = [(0, 0), (1, 0), (1, 1), (0, 1)]
    b.face(top, uv, m); b.face(bot[::-1], uv, m)
    for i in range(4):
        j = (i + 1) % 4
        b.face([bot[i], bot[j], top[j], top[i]], uv, m)


def holed_wall(b, p, x, y, a, u0, u1, v, t, floors, M, m, broken=0.0):
    """Wall with real empty window openings (gutted: no glass, sky shows through), one storey
    at a time: spandrel, piers, lintel. `broken` = chance that a top-storey pier is snapped off."""
    L = u1 - u0
    n = max(1, int(round(L / 3.6))); bw = L / n; ow = min(1.5, bw * 0.45)
    for f in range(floors):
        z = f * FH; last = f == floors - 1
        cx, cy = rot(x, y, a, (u0 + u1) / 2, v)
        b.box(cx, cy, z, L, t, 0.9, a, m, top=M["rubble"], us=1, vs=1)                   # spandrel / sill
        edges = [u0] + [e for k in range(n) for e in (u0 + (k + 0.5) * bw - ow / 2, u0 + (k + 0.5) * bw + ow / 2)] + [u1]
        top_ok = True
        for i in range(0, len(edges), 2):                                                 # piers
            pu0, pu1 = edges[i], edges[i + 1]
            ph = 1.5 if not (last and R.random() < broken) else R.uniform(0.3, 1.2)
            if ph < 1.5: top_ok = False
            px, py = rot(x, y, a, (pu0 + pu1) / 2, v)
            b.box(px, py, z + 0.9, pu1 - pu0, t, ph, a, m, top=M["rubble"], us=1, vs=1)
        if top_ok or not last:
            slab(b, cx, cy, z + 2.4, L, t, FH - 2.4, a, m, top=M["rubble"])               # lintel band


def rebar(p, x, y, a, u, v0, v1, z, M, sgn, k=5):
    """Bent reinforcing bars sticking out of a broken slab edge at local u."""
    for v in np.linspace(v0 + 0.4, v1 - 0.4, k):
        q0 = (*rot(x, y, a, u, v), z)
        q1 = (*rot(x, y, a, u + R.uniform(0.5, 1.3) * sgn, v + R.uniform(-0.3, 0.3)), z - R.uniform(0.2, 1.0))
        p.tube(q0, q1, 0.03, M["rebar"], segs=3)


def ruin(b, p, x, y, a, w, d, M):
    """Gutted deck-access slab: holed back wall (empty openings), cross walls, floor plates with
    undersides and broken gallery parapets, a collapsed bay with rubble and rebar, one intact
    stair tower (facade kit) standing taller than the rest."""
    top = NF * FH
    cu = R.uniform(-w / 2 + 6, w / 2 - 12); cw = R.uniform(6, 11)   # collapse zone [cu, cu+cw]
    kc = int(R.integers(0, 3))
    inz = lambda u: cu <= u <= cu + cw
    m = M["ruin"]()
    # back wall in pieces of different height; the collapse cuts it down to floor kc
    cuts = sorted(set([-w / 2, w / 2, cu, cu + cw] + list(R.uniform(-w / 2 + 4, w / 2 - 4, int(R.integers(1, 3))))))
    for u0, u1 in zip(cuts[:-1], cuts[1:]):
        if u1 - u0 < 2.0: continue
        fl = kc if inz((u0 + u1) / 2) else NF - int(R.choice([0, 0, 1, 2]))
        if fl > 0 and R.random() > 0.15:
            holed_wall(b, p, x, y, a, u0, u1, d / 2 - 0.25, 0.5, fl, M, m, broken=0.5)
    # cross walls (the "cells" of the deck-access block), end walls included
    n = max(3, int(w / 7.2))
    for k in range(n + 1):
        u = -w / 2 + 0.2 + k * (w - 0.4) / n
        h = kc * FH if inz(u) else top - FH * int(R.integers(0, 2) if 0 < k < n else R.choice([0, 1]))
        if h > 0.5:
            bx, by = rot(x, y, a, u, -0.1)
            b.box(bx, by, 0, 0.35 if 0 < k < n else 0.45, d - 0.7, h - 0.3, a, m, top=M["rubble"], us=1, vs=1)   # up to the plate underside
    # floor plates (gallery deck in front); above the collapse they stop either side of it
    roof_spans = []
    for k in range(1, NF + 1):
        z = k * FH - 0.3
        spans = [(-w / 2, w / 2)] if k <= kc else [(-w / 2, cu), (cu + cw, w / 2)]
        for u0, u1 in spans:
            if k == NF and R.random() < 0.5: u1 -= R.uniform(2, 6)   # roof partly gone too
            if k == NF and u1 - u0 > 4: roof_spans.append((u0, u1))
            if u1 - u0 > 1.5:
                px, py = rot(x, y, a, (u0 + u1) / 2, -0.55)
                slab(b, px, py, z, u1 - u0, d + 0.1, 0.3, a, M["slab"], top=M["slab"])
                for (ue, sgn) in ((u0, -1), (u1, 1)):                  # rebar where the plate broke off
                    if k > kc and abs(ue - (cu if sgn > 0 else cu + cw)) < 0.01:
                        rebar(p, x, y, a, ue, -d / 2 - 0.6, d / 2 - 0.5, z + 0.15, M, sgn)
                # gallery parapet on the deck edge, with gaps where it fell
                for g0 in np.arange(u0, u1 - 0.5, 4.0):
                    g1 = min(u1, g0 + 4.0)
                    if R.random() < 0.3: continue
                    gx, gy = rot(x, y, a, (g0 + g1) / 2, -d / 2 - 0.5)
                    b.box(gx, gy, z + 0.3, g1 - g0 - 0.2, 0.15, 1.0 if R.random() > 0.25 else R.uniform(0.3, 0.7), a, M["slab"],
                          top=M["rubble"], us=1, vs=1)
    # one plate hanging from the edge of the hole into it
    k = kc + 2
    if k <= NF:
        Pt = lambda u, v, z: (*rot(x, y, a, u, v), z)
        plate(b, [Pt(cu + 0.2, -d / 2, k * FH - 0.15), Pt(cu + 0.2, d / 2 - 0.6, k * FH - 0.15),
                  Pt(cu + cw * 0.8, d / 2 - 0.6, kc * FH + 0.6), Pt(cu + cw * 0.8, -d / 2, kc * FH + 0.6)][::-1], 0.3, M["slab"])
    # rubble heap spilling out of the collapsed bay, slabs leaning on it
    hx, hy = rot(x, y, a, cu + cw / 2, -d / 2 + 1)
    p.box(hx, hy, 0, cw + 4, d * 0.8, R.uniform(1.6, 3.0), a, M["rubble"], inset=min(cw + 4, d * 0.8) / 2 - 0.8, us=4, vs=4)
    for _ in range(2):
        u = cu + R.uniform(0.5, cw - 2.5); Pt = lambda uu, vv, zz: (*rot(x, y, a, uu, vv), zz)
        v0 = -d / 2 - R.uniform(2.5, 4.0)
        plate(p, [Pt(u, v0, 0.2), Pt(u + 2.4, v0, 0.2), Pt(u + 2.4, v0 + 2.6, 2.2), Pt(u, v0 + 2.6, 2.2)], 0.25, M["slab"])
    for _ in range(5):
        rx, ry = rot(x, y, a, R.uniform(-w / 2 - 3, w / 2 + 3), R.uniform(-d / 2 - 5, -d / 2 - 1.5))
        s = R.uniform(0.6, 2.0); p.box(rx, ry, 0, s, s * 0.8, s * 0.5, R.uniform(0, 3), M["rubble"], top=M["rubble"], us=1, vs=1)
    # stair flights inside two cells (seen through the empty openings), a tree rooted on a high
    # floor, loose cables dangling from the deck edges
    walls_u = [-w / 2 + 0.2 + k * (w - 0.4) / n for k in range(n + 1)]
    for _ in range(2):
        u = R.uniform(-w / 2 + 2, w / 2 - 4)
        if inz(u) or inz(u + 2.5) or any(u - 0.4 < wu < u + 3.0 for wu in walls_u): continue
        for k in range(min(NF - 1, 3)):
            Pt = lambda uu, vv, zz: (*rot(x, y, a, uu, vv), zz)
            plate(b, [Pt(u, 0.2, k * FH), Pt(u + 2.6, 0.2, k * FH + FH), Pt(u + 2.6, 1.4, k * FH + FH), Pt(u, 1.4, k * FH)], 0.2, M["slab"])
    for u0, u1 in roof_spans:   # a tree rooted on the roof
        tx, ty = rot(x, y, a, R.uniform(u0 + 1.5, u1 - 1.5), -0.5)
        tree_round(p, tx, ty, NF * FH, R.uniform(0.6, 0.9))
    for _ in range(3):
        u = R.uniform(-w / 2, w / 2); k = int(R.integers(1, NF))
        if inz(u): continue
        c0 = (*rot(x, y, a, u, -d / 2 - 0.55), k * FH - 0.3)
        c1 = (*rot(x, y, a, u + R.uniform(-1.5, 1.5), -d / 2 - 0.9), k * FH - 0.3 - R.uniform(1.5, 4.0))
        p.tube(c0, c1, 0.025, M["rebar"], segs=3)
    # intact stair tower at one end, one storey taller than the block: the odd survivor
    e = -1 if cu > 0 else 1
    sx, sy = rot(x, y, a, e * (w / 2 + 2.3), 0.0)
    b.box(sx, sy, 0, 4.2, 5.4, top + FH, a, M["stair"], top=False)
    slab(b, sx, sy, top + FH, 4.8, 6.0, 0.4, a, M["slab"], top=M["rubble"])
    mx, my = rot(sx, sy, a, 0.8, 1.0)
    b.cyl(mx, my, top + FH + 0.4, 0.06, 6.0, M["rebar"], segs=4)               # dead antenna, bent bar on top
    b.tube((mx, my, top + FH + 6.4), (*rot(mx, my, a, 1.4, 0), top + FH + 5.6), 0.05, M["rebar"], segs=4)


def bent_rail(p, pts, r, m):
    for q0, q1 in zip(pts[:-1], pts[1:]):
        p.tube(q0, q1, r, m, segs=5)


def build():
    name = "strange"; c = zone_coll(name); ground(name, c, M_grass)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    # pear 2026-12-20: real geometry only. Walls are textured concrete with real empty openings
    # (names map to the concrete scans in city_look.gd), the stair towers use the facade kit.
    M = dict(
        ruin=Picker([mat(f"ST_WallConcrete{i}", plain(f"tx_stwall{i}", c_, 8)) for i, c_ in
                     enumerate([(112, 106, 108), (124, 110, 98), (100, 104, 108)])]),
        rubble=mat("ST_Rubble", plain("tx_rubble", (110, 104, 108), 50)),
        slab=mat("ST_FloorConcrete", plain("tx_stslab", (128, 124, 122), 8)),
        rebar=mat("ST_RebarMetal", plain("tx_strebar", (96, 62, 48), 6), rough=0.8, metal=0.3),
        stair=kit.register(mat("ST_StairTower", color=(118, 114, 112)),
                           kit.Spec(wall=(118, 114, 112), glass=(20, 22, 26), bay=2.2, storey=FH, win=(0.32, 0.25, 0.68, 0.85),
                                    band=(96, 94, 92), wall_set="concrete_panels", door=True, lit=0.0)),
    )
    asph = mat("ST_CrackedAsphalt", plain("tx_cracked", ASPHALT, 30, "hv", step=11, line_c=GRASS))
    rust = mat("ST_RustRedMetal", plain("tx_rustred", (190, 52, 48), 50, speck=((90, 80, 90), 0.15)))
    glass = mat("ST_Glass", color=MINT, emit_color=MINT, emit=0.4, rough=0.1)
    dirt = mat("ST_Dirt", plain("tx_stdirt", (92, 78, 62), 26, speck=((60, 70, 54), 0.12)))
    wood = mat("ST_BoardsWood", plain("tx_stboards", (84, 70, 58), 24, "v", step=3, line_c=(44, 36, 32)))
    burnt = mat("ST_BurntMetal", plain("tx_stburnt", (52, 44, 42), 30, speck=((120, 70, 50), 0.2)))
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
        fp = obb(x, y, a, w + 9.2, d); big = obb(x, y, a, w + 16, d + 16)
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
