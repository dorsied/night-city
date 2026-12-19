"""District: nature. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# NATURE: forest floor rising into a mountain (bottom-left), deck on the peak.
# No trees for now (pear 2026-12-19).
#
# Layout (world metres): a flat forest-floor strip at z=0 along the lil_sapporo /
# bullshit border (meets their ground exactly), rolling forest floor behind it,
# then a mountain with three spurs around a flat summit plateau. A serpentine road
# climbs from the lil_sapporo border to a small car park and the observation deck
# with a light sculpture (jp_building_top.jpg). The terrain is clipped to the zone
# polygon, and the outer map edges (left, bottom) get rock skirts down to -0.5.
# =====================================================================================
STEP = 6.5          # terrain grid (m)
PEAK = W(150, 1150)  # summit plateau centre
PLATEAU = 27.0      # flat summit radius (m)
HP = 74.0           # mountain height above the forest floor
ROAD_W = 6.0

def _smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)

def _clip(pts, n, c):
    """Sutherland-Hodgman: keep n.(p-c) >= 0."""
    out = []; m = len(pts)
    d = lambda q: n[0] * (q[0] - c[0]) + n[1] * (q[1] - c[1])
    for i in range(m):
        P, Q = pts[i], pts[(i + 1) % m]; dp, dq = d(P), d(Q)
        if dp >= 0: out.append(P)
        if (dp >= 0) != (dq >= 0):
            t = dp / (dp - dq); out.append((P[0] + (Q[0] - P[0]) * t, P[1] + (Q[1] - P[1]) * t))
    return out if len(out) >= 3 else None

def _ccw(P):
    a = sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P)))
    return P if a > 0 else P[::-1]

def _smooth_shade(ob):
    """Weld the terrain and shade it smooth: flat-shaded grid triangles read as
    saw-tooth fins on long slopes at night."""
    import bmesh
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-3)
    bm.to_mesh(ob.data); bm.free()
    ob.data.polygons.foreach_set("use_smooth", [True] * len(ob.data.polygons)); ob.data.update()

def build():
    name = "nature"; c = zone_coll(name)
    p = MB("Props_" + name); g = MB("Ground_" + name)
    P = _ccw(list(POLY[name]))
    # line A (map): forest edge; s = distance from it towards the bottom-left corner
    A0, A1 = W(35, 725), W(594, 1268)
    dx, dy = A1[0] - A0[0], A1[1] - A0[1]; L = math.hypot(dx, dy); n = (dy / L, -dx / L)
    corner = W(48, 1268)
    if (corner[0] - A0[0]) * n[0] + (corner[1] - A0[1]) * n[1] < 0: n = (-n[0], -n[1])
    sd = lambda x, y: (x - A0[0]) * n[0] + (y - A0[1]) * n[1]

    def raw(x, y):
        s = sd(x, y)
        if s <= 0: return 0.0
        forest = 9.0 * _smooth(0, 95, s) + (2.2 * math.sin(x * 0.07) * math.cos(y * 0.055)
                                           + 1.2 * math.sin(x * 0.13 + y * 0.09)) * _smooth(0, 30, s)
        d = math.hypot(x - PEAK[0], y - PEAK[1]); th = math.atan2(y - PEAK[1], x - PEAK[0])
        k = max(0.0, 1.0 - max(d - PLATEAU, 0.0) / 190.0) ** 1.6
        o = _smooth(PLATEAU, PLATEAU + 30, d)                            # 0 on the plateau
        spur = 0.5 + 0.5 * math.cos(3 * th + 0.9 + 0.012 * d)            # three spurs, slightly twisted
        gully = math.sin(x * 0.09 + y * 0.05) * math.sin(y * 0.07 - x * 0.04)
        mtn = HP * k * (1.0 + o * (0.32 * spur - 0.16)) + o * k * 6.0 * gully
        return (forest + mtn) * _smooth(0, 35, s)

    # --- serpentine road: border -> foot -> hairpins -> summit car park -------------
    start = W(556, 986); sx, sy = start
    u = np.array([sx - PEAK[0], sy - PEAK[1]]); u /= np.linalg.norm(u)
    v = np.array([u[1], -u[0]])
    pts = [start, tuple(np.array(PEAK) + 120 * u + 40 * v)]
    for r, lat in ((88, 64), (64, -66), (42, 52)):   # two hairpins on the face towards the city
        pts.append(tuple(np.array(PEAK) + r * u + lat * v))
    pts.append(tuple(np.array(PEAK) + (PLATEAU - 1.0) * u))
    path = catmull(pts, 10)
    seg = [math.dist(path[i], path[i + 1]) for i in range(len(path) - 1)]
    arc = np.concatenate([[0], np.cumsum(seg)]); total = arc[-1]
    # elevation: smoothed terrain, never going down, grade capped, ends on the plateau
    zt = np.array([raw(*q) for q in path]); win = 9
    zs = np.array([zt[max(0, i - win):i + win + 1].mean() for i in range(len(zt))])
    zs[0] = 0.0; zs = np.maximum.accumulate(zs)
    top = raw(*PEAK)
    for i in range(1, len(zs)):   # max 24% grade
        zs[i] = min(zs[i], zs[i - 1] + 0.24 * seg[i - 1])
    rest = total - arc
    zs = np.maximum(zs, top - 0.24 * rest)          # catch up so it reaches the top smoothly
    zs = np.minimum(zs, top)
    for i in range(len(zs) - 2, -1, -1):              # keep it monotone after the catch-up
        zs[i] = min(zs[i], zs[i + 1])
    PA = np.array(path)

    def road_near(x, y):
        a, b = PA[:-1], PA[1:]; ab = b - a
        t = np.clip(((x - a[:, 0]) * ab[:, 0] + (y - a[:, 1]) * ab[:, 1]) / np.maximum((ab ** 2).sum(1), 1e-9), 0, 1)
        qx, qy = a[:, 0] + ab[:, 0] * t, a[:, 1] + ab[:, 1] * t
        dd = np.hypot(x - qx, y - qy); i = int(np.argmin(dd))
        return dd[i], zs[i] + (zs[i + 1] - zs[i]) * t[i]

    def height(x, y):
        h = raw(x, y)
        d, zr = road_near(x, y)
        w = 1.0 - _smooth(ROAD_W / 2 + 1.5, ROAD_W / 2 + 11, d)
        if math.hypot(x - PEAK[0], y - PEAK[1]) < PLATEAU: return top
        return h + (zr - h) * w

    # --- terrain: flat strip polygon + clipped grid ----------------------------------------
    rock = mat("NA_Rock", plain("tx_rock", mix(LAV, (70, 66, 80), 0.6), 30, "h", step=5))
    snow = mat("NA_Snow", plain("tx_snow", mix(LAV, (245, 245, 255), 0.6), 16))
    scree = mat("NA_Scree", plain("tx_scree", mix(LAV, (84, 82, 78), 0.7), 34, speck=((150, 146, 150), 0.1)))
    forest_floor = mat("NA_ForestFloor", plain("tx_forestfloor", mix(GRASS, DEEP, 0.35), 26,
                                               speck=(mix(GRASS, (90, 70, 50), 0.5), 0.08)))
    planes = [((-(P[(i + 1) % len(P)][1] - P[i][1]), P[(i + 1) % len(P)][0] - P[i][0]), P[i]) for i in range(len(P))]
    flat = _clip(P, (-n[0], -n[1]), A0)
    g.poly(flat, 0.0, forest_floor)
    xs = [q[0] for q in P]; ys = [q[1] for q in P]
    gx = np.arange(min(xs), max(xs) + STEP, STEP); gy = np.arange(min(ys), max(ys) + STEP, STEP)
    HC = {}
    def H(x, y):
        k_ = (round(x, 4), round(y, 4))
        if k_ not in HC: HC[k_] = height(x, y)
        return HC[k_]
    tris = {}   # cell -> list of triangles (for exact height lookups)
    def put_tri(t3, cell):
        (ax, ay, az), (bx, by, bz), (cx, cy, cz) = t3
        nz = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
        if abs(nz) < 1e-6: return
        ux_, uy_, uz_ = bx - ax, by - ay, bz - az; vx_, vy_, vz_ = cx - ax, cy - ay, cz - az
        nx_, ny_, nz_ = uy_ * vz_ - uz_ * vy_, uz_ * vx_ - ux_ * vz_, ux_ * vy_ - uy_ * vx_
        slope = abs(nz_) / math.sqrt(nx_ ** 2 + ny_ ** 2 + nz_ ** 2)
        hz = (az + bz + cz) / 3
        m = snow if hz > 66 and slope > 0.75 else rock if slope < 0.6 else scree if hz > 30 else forest_floor
        if slope < 0.75:   # steep: project along the contour so the rock texture isn't streaked
            hl = math.hypot(nx_, ny_); tx_, ty_ = -ny_ / hl, nx_ / hl
            uv = [((q[0] * tx_ + q[1] * ty_) / 8, q[2] / 8) for q in t3]
        else:
            uv = [(q[0] / 8, q[1] / 8) for q in t3]
        g.face(list(t3), uv, m)
        tris.setdefault(cell, []).append(t3)
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            q = [(gx[i], gy[j]), (gx[i + 1], gy[j]), (gx[i + 1], gy[j + 1]), (gx[i], gy[j + 1])]
            full = all(pip(v_, P) for v_ in q) and all(sd(*v_) >= 0 for v_ in q)
            poly_ = q
            if not full:
                for nn, cc in planes + [(n, A0)]:
                    poly_ = _clip(poly_, nn, cc)
                    if poly_ is None: break
                if poly_ is None: continue
            V = [(x, y, H(x, y)) for x, y in poly_]
            for k_ in range(1, len(V) - 1):
                put_tri((V[0], V[k_], V[k_ + 1]), (i, j))
    _smooth_shade(g.finish(c))

    def ground_z(x, y):
        i, j = int((x - gx[0]) // STEP), int((y - gy[0]) // STEP)
        for (ax, ay, az), (bx, by, bz), (cx, cy, cz) in tris.get((i, j), []):
            det = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            l1 = ((by - cy) * (x - cx) + (cx - bx) * (y - cy)) / det
            l2 = ((cy - ay) * (x - cx) + (ax - cx) * (y - cy)) / det
            l3 = 1 - l1 - l2
            if min(l1, l2, l3) > -1e-6: return l1 * az + l2 * bz + l3 * cz
        return H(x, y) if sd(x, y) > 0 else 0.0

    # rock skirts along the outer map edges (left + bottom), down to the backdrop
    for e in range(len(P)):
        a, b = P[e], P[(e + 1) % len(P)]
        if not (abs(a[1] - b[1]) < 1 and a[1] < -200 or abs(a[0] - b[0]) < 10 and a[0] < -400): continue
        ts = {0.0, 1.0}
        for X in gx:
            if abs(b[0] - a[0]) > 1e-6 and 0 < (X - a[0]) / (b[0] - a[0]) < 1: ts.add((X - a[0]) / (b[0] - a[0]))
        for Y in gy:
            if abs(b[1] - a[1]) > 1e-6 and 0 < (Y - a[1]) / (b[1] - a[1]) < 1: ts.add((Y - a[1]) / (b[1] - a[1]))
        ts = sorted(ts)
        E = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for t in ts]
        for k_ in range(len(E) - 1):
            (x0, y0), (x1, y1) = E[k_], E[k_ + 1]
            z0 = H(x0, y0) if sd(x0, y0) > 0 else 0.0; z1 = H(x1, y1) if sd(x1, y1) > 0 else 0.0
            if max(z0, z1) < 0.3: continue
            Lk = math.dist(E[k_], E[k_ + 1])
            g2 = [(x1, y1, -0.5), (x0, y0, -0.5), (x0, y0, z0), (x1, y1, z1)]
            p.face(g2, [(0, 0), (Lk / 8, 0), (Lk / 8, z0 / 8), (0, z1 / 8)], rock)

    # --- road ribbon (draped on the exact terrain surface, small embankment skirts) ---------
    road_tx = np.zeros((32, 16, 3)); road_tx[:] = ASPHALT
    road_tx += (R.random((32, 16, 1)) - 0.5) * 14
    road_tx[0:18, 7:9] = (200, 190, 150); road_tx[:, 0] = road_tx[:, 15] = (120, 118, 120)
    road_m = mat("NA_Road", to_image("tx_na_road", u8(road_tx)))
    sod = (255, 176, 90)
    lampm = mat("NA_Lamp", color=sod, emit_color=sod, emit=3.0)
    rd = []; acc = 0.0; last_lamp = -30.0
    sample = [0.0]
    while sample[-1] < total - 1: sample.append(min(total, sample[-1] + 4.0))
    for s_ in sample:
        i = min(int(np.searchsorted(arc, s_, side="right") - 1), len(path) - 2)
        t = (s_ - arc[i]) / max(seg[i], 1e-9)
        x = path[i][0] + (path[i + 1][0] - path[i][0]) * t; y = path[i][1] + (path[i + 1][1] - path[i][1]) * t
        pu = (x - PEAK[0]) * u[0] + (y - PEAK[1]) * u[1]; pv = (x - PEAK[0]) * u[1] - (y - PEAK[1]) * u[0]
        if pu < 26.0 + 1.5 and abs(pv) < 11.0 + 1.0 and s_ > total / 2: break   # stop at the car park edge
        tx, ty = path[i + 1][0] - path[i][0], path[i + 1][1] - path[i][1]; tl = math.hypot(tx, ty)
        nx_, ny_ = -ty / tl, tx / tl
        hw = ROAD_W / 2
        cross = [(x + nx_ * hw * f, y + ny_ * hw * f) for f in (-1, -0.5, 0, 0.5, 1)]
        z = max(ground_z(*q) for q in cross) + 0.45
        rd.append(((x - nx_ * hw, y - ny_ * hw), (x + nx_ * hw, y + ny_ * hw), z, s_))
        if s_ - last_lamp > 44 and 20 < s_ < total - 10:   # sodium lamps on the downhill side
            last_lamp = s_
            lx, ly = x + nx_ * (hw + 0.8), y + ny_ * (hw + 0.8)
            zl = ground_z(lx, ly)
            if ground_z(x - nx_ * (hw + 0.8), y - ny_ * (hw + 0.8)) < zl:
                lx, ly = x - nx_ * (hw + 0.8), y - ny_ * (hw + 0.8); zl = ground_z(lx, ly)
            p.box(lx, ly, zl - 0.3, 0.2, 0.2, 6.3, 0, M_metal, top=False, us=1, vs=1)
            p.box(lx, ly, zl + 6.0, 0.6, 0.6, 0.3, 0, lampm)
    zr_ = [q[2] for q in rd]   # lift single dips so the ribbon runs smoothly
    zr_ = [max(zr_[i], (zr_[max(0, i - 1)] + zr_[min(len(zr_) - 1, i + 1)]) / 2) for i in range(len(zr_))]
    rd = [(q[0], q[1], z_, q[3]) for q, z_ in zip(rd, zr_)]
    for k_ in range(len(rd) - 1):
        (l0, r0, z0, s0), (l1, r1, z1, s1) = rd[k_], rd[k_ + 1]
        p.face([(*l0, z0), (*r0, z0), (*r1, z1), (*l1, z1)], [(0, s0 / 8), (1, s0 / 8), (1, s1 / 8), (0, s1 / 8)], road_m)
        for (e0, e1) in ((r0, r1), (l1, l0)):
            za, zb = (z0, z1) if e0 is r0 else (z1, z0)
            p.face([(*e0, za - 1.6), (*e1, zb - 1.6), (*e1, zb), (*e0, za)], [(0, 0), (0.5, 0), (0.5, 0.2), (0, 0.2)], M_stone)

    # --- boulders on the slopes (keep off the road and the summit) ---------------------------
    placed = 0; tries = 0
    while placed < 26 and tries < 400:
        tries += 1
        x = R.uniform(min(xs), max(xs)); y = R.uniform(min(ys), max(ys))
        if not pip((x, y), P) or dedge((x, y), P) < 6 or sd(x, y) < 25: continue
        if road_near(x, y)[0] < ROAD_W / 2 + 6 or math.hypot(x - PEAK[0], y - PEAK[1]) < PLATEAU + 4: continue
        z = ground_z(x, y)
        for _ in range(int(R.integers(1, 3))):
            r = R.uniform(1.4, 3.8); bx, by = x + R.uniform(-3, 3), y + R.uniform(-3, 3)
            if not pip((bx, by), P) or dedge((bx, by), P) < r + 1: continue
            p.cyl(bx, by, ground_z(bx, by) - 0.8, r, R.uniform(1.6, 3.6), rock, segs=5, r_top=r * R.uniform(0.35, 0.6),
                  phase=R.uniform(0, 6.28), us=6, vs=6)
        placed += 1

    # --- summit: car park, kiosk, observation deck + light sculpture (jp_building_top.jpg) ---
    x, y = PEAK; hz = top
    ux_, uy_ = float(u[0]), float(u[1]); ang = math.atan2(uy_, ux_)
    pk = np.zeros((16, 32, 3)); pk[:] = mix(ASPHALT, (90, 90, 96), 0.25); pk += (R.random((16, 32, 1)) - 0.5) * 10
    pk[1:7, ::4] = (210, 210, 200); pk[9:15, ::4] = (210, 210, 200)
    park = mat("NA_Parking", to_image("tx_na_parking", u8(pk)))
    cpx, cpy = x + ux_ * 21.0, y + uy_ * 21.0
    cw, cd = 10.0, 22.0   # local x along u (radial), local y across
    corners = [rot(cpx, cpy, ang, du, dv) for du, dv in ((-cw / 2, -cd / 2), (cw / 2, -cd / 2), (cw / 2, cd / 2), (-cw / 2, cd / 2))]
    p.face([(*q, hz + 0.45) for q in corners], [(0, 0), (0, 1), (1.4, 1), (1.4, 0)], park)
    kx, ky = rot(x, y, ang, 12, -18)
    p.box(kx, ky, hz, 6, 4, 3.0, ang, mat("NA_Kiosk", plain("tx_na_kiosk", (120, 112, 104), 12, "h", step=6)), top=False, us=6, vs=3)
    p.box(kx, ky, hz + 3.0, 7.2, 5.2, 0.4, ang, M_roof)
    p.box(*rot(kx, ky, ang, 0, -2.05), hz + 0.8, 3.0, 0.1, 1.4, ang, M_neon["warm"])     # lit counter
    deck = mat("NA_Deck", plain("tx_deck", (92, 88, 96), 12, "hv", step=8))
    p.cyl(x, y, hz - 2.0, 15, 2.6, deck, segs=12)
    p.cyl(x, y, hz + 0.6, 14.8, 1.1, mat("NA_Rail", color=(40, 40, 48), rough=0.3, metal=0.6), segs=12, cap=False)
    p.cyl(x, y, hz + 0.6, 14.6, 0.06, M_neon["warm"], segs=12, cap=False)          # floor lights along the rail
    for k_, r in enumerate((9.0, 8.0, 7.0)):     # three lit steps up to the sculpture plinth
        z0 = hz + 0.6 + k_ * 0.3
        p.cyl(x, y, z0, r, 0.3, deck, segs=10)
        p.cyl(x, y, z0 + 0.22, r + 0.02, 0.05, M_neon["warm"], segs=10, cap=False)
    zt_ = hz + 1.5
    light = mat("NA_Sculpture", color=(235, 242, 255), emit_color=(225, 236, 255), emit=4.0)
    apex = (x, y, zt_ + 9.0)
    for i in range(10):       # cone of white light rods + a lavender base ring
        a0 = 2 * math.pi * i / 10; a1 = 2 * math.pi * (i + 1) / 10
        b0 = (x + 2.6 * math.cos(a0), y + 2.6 * math.sin(a0), zt_); b1 = (x + 2.6 * math.cos(a1), y + 2.6 * math.sin(a1), zt_)
        p.tube(b0, apex, 0.07, light, segs=3)
        p.tube(b0, b1, 0.06, M_neon["lav"], segs=3)
    p.cyl(x, y, zt_ + 9.0, 0.06, 6.0, light, segs=4, r_top=0.02)
    p.finish(c)
    return height
