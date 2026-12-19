"""District: rabotyagi. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# RABOTYAGI: factory area (rabotyagi.jpg). Workshops line the streets (sawtooth
# halls, brick gable sheds, corrugated sheds, a few small offices with the odd ad on
# main streets); the yards behind hold tank farms, silo rows, refinery-like process
# units with striped stacks, container yards with a gantry crane and a tower crane.
# A rail spur runs down the main street, pipe racks cross the yards, sodium-orange
# light everywhere.
# =====================================================================================
BUDGET = 2500    # rough triangle cap for buildings + yard props (lamps/rail/ground extra)
SOD = (255, 170, 80)

def _tris(*mbs):
    return sum(len(f) - 2 for m in mbs for f in m.f)

def _Q(x, y, a):
    return lambda u, v, z: (*rot(x, y, a, u, v), z)

def _saw(b, x, y, a, w, d, hh, roof, glaze, n):
    """Sawtooth roof: n teeth along local x, glazed vertical faces looking +x."""
    Q = _Q(x, y, a); sw = w / n; th = min(4.0, sw * 0.55)
    for k in range(n):
        x0, x1 = -w / 2 + k * sw, -w / 2 + (k + 1) * sw
        b.face([Q(x0, -d / 2, hh), Q(x1, -d / 2, hh + th), Q(x1, d / 2, hh + th), Q(x0, d / 2, hh)],
               [(0, 0), (sw / 4, 0), (sw / 4, d / 4), (0, d / 4)], roof)
        b.face([Q(x1, -d / 2, hh), Q(x1, d / 2, hh), Q(x1, d / 2, hh + th), Q(x1, -d / 2, hh + th)],
               [(0, 0), (d / 4, 0), (d / 4, 1), (0, 1)], glaze)
        b.face([Q(x0, -d / 2, hh), Q(x1, -d / 2, hh), Q(x1, -d / 2, hh + th)], [(0, 0), (1, 0), (1, 1)], roof)
        b.face([Q(x0, d / 2, hh), Q(x1, d / 2, hh + th), Q(x1, d / 2, hh)], [(0, 0), (1, 1), (1, 0)], roof)

def _door(b, x, y, a, w, d, u, dw, dh, m):
    """Roller door on the street face (local -y)."""
    Q = _Q(x, y, a); v = -d / 2 - 0.06
    b.face([Q(u - dw / 2, v, 0), Q(u + dw / 2, v, 0), Q(u + dw / 2, v, dh), Q(u - dw / 2, v, dh)],
           [(0, 0), (dw / 4, 0), (dw / 4, dh / 4), (0, dh / 4)], m)

def build():
    name = "rabotyagi"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    P = POLY[name]
    # --- materials (tiny, nearest-filtered) ---------------------------------------------
    brick = mat("RB_Brick", plain("tx_rb_brick", (124, 70, 54), 16, "hv", step=4, line_c=(92, 76, 70)))
    brick2 = mat("RB_BrickDark", plain("tx_rb_brick2", (92, 60, 52), 14, "hv", step=4, line_c=(70, 62, 60)))
    corr = [mat(f"RB_Corr{i}", plain(f"tx_rb_corr{i}", col, 14, "v", step=2))
            for i, col in enumerate([(110, 108, 120), (84, 100, 114), (88, 106, 90), (128, 90, 66), (150, 146, 136)])]
    concrete = mat("RB_Concrete", plain("tx_rb_concrete", (128, 126, 120), 16, "h", step=8))
    roof = mat("RB_RoofSheet", plain("tx_rb_roof", (70, 72, 78), 12, "v", step=4))
    glaze = mat("RB_Glaze", plain("tx_rb_glaze", (150, 116, 70), 10, "v", step=4, line_c=(60, 50, 44)),
                emit_color=SOD, emit=0.6)
    shutter = mat("RB_Shutter", plain("tx_rb_shutter", (64, 64, 70), 10, "h", step=2))
    tank = mat("RB_Tank", plain("tx_tank", (170, 168, 180), 14, "h", step=8))
    tank2 = mat("RB_TankRust", plain("tx_rb_tank2", (150, 120, 96), 18, "h", step=8))
    silo = mat("RB_Silo", plain("tx_rb_silo", (176, 172, 160), 12, "h", step=4))
    st = np.zeros((32, 8, 3)); st[:] = (232, 232, 238); st[0:4] = st[8:12] = (200, 50, 60)
    stack = mat("RB_Stack", to_image("tx_rb_stack", u8(st)))
    yellow = mat("RB_CraneYellow", plain("tx_rb_crane", (206, 164, 40), 12, "h", step=4, line_c=(60, 50, 30)), rough=0.5, metal=0.3)
    cont = [mat(f"RB_Container{i}", plain(f"tx_rb_cont{i}", col, 10, "v", step=2))
            for i, col in enumerate([(150, 60, 50), (50, 90, 130), (70, 110, 80), (170, 130, 60)])]
    yard = mat("RB_Yard", plain("tx_rb_yard", (84, 84, 88), 12, "hv", step=16, line_c=(70, 70, 74),
                                 speck=((100, 92, 70), 0.02)))
    sod = mat("RB_Sodium", color=SOD, emit_color=SOD, emit=3.0)
    rt = np.zeros((16, 16, 3)); rt[:] = (70, 64, 58); rt += (R.random((16, 16, 1)) - 0.5) * 22
    rt[::4, 2:14] = (58, 46, 38); rt[:, 4] = rt[:, 11] = (160, 160, 168)
    rail = mat("RB_Rail", to_image("tx_rb_rail", u8(rt)))
    offices = Picker(pool("RB_Office", [((150, 146, 136), (40, 46, 54), dict(band=(110, 106, 100))),
                                        ((120, 124, 128), (36, 40, 50)), ((170, 150, 120), (44, 44, 50))]))

    bridge = W(1180, 1043)
    blocks, _ = lay_out(name, dict(block=6000, widths=[16, 12, 10], jitter=0.3, width=(20, 40), depth=(14, 26),
                                   gap=(6, 14), setback=4), Excl([(*bridge, 22)]))
    # yards: concrete slabs on the blocks, cut back from the river
    for blk in blocks:
        p.poly([q for q, _ in blk], 0.15, yard, tile=16.0)
    clear = RIVER_W / 2 + 5
    placed = []

    def free(x, y, a, w, d, blk_pts, pad=3.0, gap=4.0):
        """Footprint fits its block (pad m from the edges), stays off the zone edge,
        the river and the bridge, and keeps `gap` m from everything placed."""
        fp = obb(x, y, a, w, d); fpg = obb(x, y, a, w + 2 * gap, d + 2 * gap)
        return all(pip(q, blk_pts) and dedge(q, blk_pts) > pad for q in fp) and all(dedge(q, P) > 3 for q in fp) \
            and all(river_d(q) > clear for q in fp + [(x, y)]) and math.dist((x, y), bridge) > 30 \
            and not any(overlap(fpg, o) for o in placed)

    # --- street frontage: workshops ----------------------------------------------------------
    fronts = []
    for blk in blocks:
        pts = [q for q, _ in blk]; m = len(blk)
        for i in range(m):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % m]
            L = math.dist(A, B)
            if L < 20: continue
            ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux
            a = math.atan2(uy, ux); t = R.uniform(4, 14)
            while t < L - 16:
                w = min(R.uniform(22, 44), L - t - 4); d = R.uniform(16, 28)
                if w < 16: break
                sb = 4.0 if rank <= 1 else R.uniform(4, 10)
                x = A[0] + ux * (t + w / 2) + nx * (sb + d / 2); y = A[1] + uy * (t + w / 2) + ny * (sb + d / 2)
                if free(x, y, a, w, d, pts, sb - 0.5):
                    placed.append(obb(x, y, a, w, d)); fronts.append((x, y, a, w, d, rank))
                    t += w + R.uniform(5, 12)
                else:
                    t += 8
    R.shuffle(fronts)
    for k, (x, y, a, w, d, rank) in enumerate(fronts):
        kind = R.choice(["saw", "saw", "brick", "corr", "office"] if rank <= 1 else ["saw", "brick", "corr", "corr"])
        if kind == "office" and w > 30: kind = "saw"
        if kind == "saw":
            hh = R.uniform(7, 10); wall = [brick, concrete, corr[k % len(corr)]][k % 3]
            b.box(x, y, 0, w, d, hh, a, wall, top=False, us=8, vs=8)
            _saw(b, x, y, a, w, d, hh, roof, glaze, max(3, int(w // 7)))
            for u in (-w / 4, w / 4):
                if R.random() < 0.7: _door(b, x, y, a, w, d, u, 4.5, 5, shutter)
        elif kind == "brick":
            hh = R.uniform(6, 9); m = brick if R.random() < 0.6 else brick2
            b.box(x, y, 0, w, d, hh, a, m, top=False, us=8, vs=8)
            gable(b, x, y, a + math.pi / 2, d, w, hh, R.uniform(3, 5), roof)   # ridge across: gable faces the street
            _door(b, x, y, a, w, d, R.uniform(-w / 4, w / 4), 5, 5.5, shutter)
            if R.random() < 0.5:   # brick chimney at the back
                cx, cy = rot(x, y, a, w / 2 - 2.5, d / 2 - 2.5)
                b.box(cx, cy, 0, 2.2, 2.2, hh + R.uniform(10, 16), a, brick2, us=4, vs=8)
        elif kind == "corr":
            hh = R.uniform(6, 11); m = corr[int(R.integers(len(corr)))]
            b.box(x, y, 0, w, d, hh, a, m, top=roof, us=6, vs=6)
            _door(b, x, y, a, w, d, R.uniform(-w / 4, w / 4), 6, min(hh - 1, 6.5), shutter)
            if R.random() < 0.5:   # lean-to
                lx, ly = rot(x, y, a, w / 2 + 3, 0)
                if all(dedge(q, P) > 5 and river_d(q) > clear for q in obb(lx, ly, a, 6, d)):
                    b.box(lx, ly, 0, 6, d * 0.8, hh * 0.55, a, corr[(k + 1) % len(corr)], top=roof, us=6, vs=6)
        else:   # small works office on the main street, the only place with an ad
            ow = min(w, R.uniform(16, 24)); od = min(d, 12); hh = R.uniform(10, 15)
            ox, oy = rot(x, y, a, R.uniform(-(w - ow) / 2, (w - ow) / 2), -(d - od) / 2)
            b.box(ox, oy, 0, ow, od, hh, a, offices(), top=M_roof, us=12, vs=12)
            if rank <= 1: street_ad(b, ox, oy, a, ow, od, hh, 0.6, z_max=12)
            hx, hy = rot(x, y, a, 0, od / 2 + 2)
            b.box(hx, hy, 0, w * 0.9, max(6, d - od - 4), 7, a, corr[k % len(corr)], top=roof, us=6, vs=6)
        # yard floodlight in front of every second workshop
        if k % 2 == 0:
            fx, fy = rot(x, y, a, w / 2 + 2, -d / 2 - 1.5)
            p.box(fx, fy, 0, 0.3, 0.3, 10, a, M_metal, top=False, us=1, vs=4)
            p.box(fx, fy, 10, 1.2, 0.5, 0.4, a, sod)

    # --- yards: tanks, silos, process units, containers + gantry, tower crane -------------
    def yard_item(kind, x, y, a, w, d):
        if kind == "tanks":
            n = int(R.integers(2, 4)); r = min(d / 2 - 1, (w / n - 3) / 2); h = R.uniform(8, 14); m = tank if R.random() < 0.6 else tank2
            for k in range(n):
                tx, ty = rot(x, y, a, (k - (n - 1) / 2) * (2 * r + 3), 0)
                b.cyl(tx, ty, 0, r, h, m, segs=10, us=8, vs=8, top_m=M_metal)
                b.cyl(tx, ty, h, r * 0.98, 0.9, M_metal, segs=10, r_top=r * 0.3, cap=False)
            p.tube((*rot(x, y, a, -(n - 1) / 2 * (2 * r + 3), -r - 1.5), 2.5),
                   (*rot(x, y, a, (n - 1) / 2 * (2 * r + 3), -r - 1.5), 2.5), 0.5, M_metal)
            return
        if kind == "silos":
            n = int(R.integers(3, 5)); r = min(d / 2 - 1, (w - 6) / n / 2 - 0.3); h = R.uniform(18, 26)
            for k in range(n):
                tx, ty = rot(x, y, a, (k - (n - 1) / 2) * (2 * r + 0.6), 0)
                b.cyl(tx, ty, 4, r, h - 4, silo, segs=8, cap=False, us=6, vs=6)
                b.cyl(tx, ty, h, r, 2.5, silo, segs=8, r_top=0.6, cap=False)
                b.cyl(tx, ty, 0, r * 0.5, 4, M_metal, segs=6, r_top=r, cap=False)
            ex, ey = rot(x, y, a, -(n - 1) / 2 * (2 * r + 0.6) - r - 2, 0)    # elevator tower + conveyor
            b.box(ex, ey, 0, 3.5, 3.5, h + 6, a, corr[0], us=4, vs=6, top=M_roof)
            p.tube((*rot(ex, ey, a, 1.5, 0), h + 4), (*rot(x, y, a, (n - 1) / 2 * (2 * r + 0.6), 0), h + 2.6), 0.5, corr[4], segs=4)
            p.box(*rot(ex, ey, a, 0, -1.9), h + 5, 0.6, 0.2, 0.6, a, sod)
            return
        if kind == "process":   # refinery unit: open frame, columns, striped stack, sodium dots
            fw, fd, lv = w - 16, d - 4, int(R.integers(2, 4))
            for su in (-1, 1):
                for sv in (-1, 1):
                    px_, py_ = rot(x, y, a, su * fw / 2, sv * fd / 2)
                    p.box(px_, py_, 0, 0.45, 0.45, lv * 6, a, M_metal, top=False, us=1, vs=4)
            for k in range(1, lv + 1):
                b.box(x, y, k * 6 - 0.4, fw + 0.6, fd + 0.6, 0.4, a, M_metal, top=M_metal, us=4, vs=1)
                for j in range(3):
                    lx, ly = rot(x, y, a, R.uniform(-fw / 2, fw / 2), -fd / 2 - 0.3)
                    p.box(lx, ly, k * 6 + 0.3, 0.35, 0.35, 0.35, 0, sod)
            for k in range(int(R.integers(1, 3))):
                cx, cy = rot(x, y, a, fw / 2 + 3 + k * 4.5, R.uniform(-2, 2)); hc = R.uniform(22, 34)
                b.cyl(cx, cy, 0, 1.6, hc, tank, segs=8, us=4, vs=8)
                p.box(cx, cy, hc, 0.4, 0.4, 0.4, 0, sod)
            sx, sy = rot(x, y, a, -fw / 2 - 4, 0)
            b.cyl(sx, sy, 0, 2.4, R.uniform(45, 65), stack, segs=8, r_top=1.6, cap=False, us=6, vs=16)
            return
        if kind == "containers":   # stacked boxes under a gantry crane
            cw, cl = 3.0, 12.4; rows, cols = max(1, int((d - 6) // (cw + 0.6))), max(1, int((w - 2) // (cl + 0.8)))
            for i in range(rows):
                for j in range(cols):
                    hgt = int(R.integers(1, 4))
                    cx, cy = rot(x, y, a, (j - (cols - 1) / 2) * (cl + 0.8), (i - (rows - 1) / 2) * (cw + 0.6))
                    b.box(cx, cy, 0, cl, cw, 2.6 * hgt, a, cont[int(R.integers(len(cont)))], top=M_metal, us=6, vs=2.6)
            gw = rows * (cw + 0.6) + 6; gx_ = (cols - 1) / 2 * (cl + 0.8) * R.uniform(-0.6, 0.6)
            for sv in (-1, 1):
                lx, ly = rot(x, y, a, gx_, sv * gw / 2)
                b.box(lx, ly, 0, 1.2, 1.2, 14, a, yellow, top=False, us=2, vs=4)
            b.box(*rot(x, y, a, gx_, 0), 14, 2.0, gw + 2, 1.6, a, yellow, us=2, vs=2)
            p.box(*rot(x, y, a, gx_, -gw / 2 - 1.2), 15.6, 0.8, 0.3, 0.4, a, sod)
            return
        # tower crane over an unfinished hall
        hgt = R.uniform(38, 48); jl = R.uniform(30, 40)
        b.box(x, y, 0, 2, 2, hgt, a, yellow, top=False, us=2, vs=2)
        b.box(*rot(x, y, a, jl / 2 - 8, 0), hgt, jl, 1.4, 1.4, a, yellow, us=2, vs=2)
        b.box(*rot(x, y, a, -9, 0), hgt - 1.2, 4, 2.5, 1.6, a, concrete)
        p.box(*rot(x, y, a, jl - 8, 0), hgt + 1.4, 0.5, 0.5, 0.5, 0, sod)
        p.tube((*rot(x, y, a, jl - 12, 0), hgt), (*rot(x, y, a, jl - 12, 0), 6), 0.05, M_metal, segs=3)
        b.box(*rot(x, y, a, 0, 9), 0, 18, 12, 4, a, concrete, top=M_roof, us=8, vs=4)

    SIZE = {"tanks": (30, 15), "silos": (28, 9), "process": (30, 13), "containers": (42, 14), "crane": (20, 24)}
    order = ["containers", "process", "tanks", "crane", "process", "silos", "tanks", "containers", "process", "tanks",
             "silos", "containers", "tanks", "process"]
    used = {k: 0 for k in SIZE}
    areas = np.array([abs(parea(blk)) for blk in blocks]); areas /= areas.sum()
    for kind in order:
        if _tris(b, p) > BUDGET: break
        for _ in range(500):
            blk = blocks[int(R.choice(len(blocks), p=areas))]; pts = [q for q, _ in blk]
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
            x, y = R.uniform(min(xs), max(xs)), R.uniform(min(ys), max(ys))
            if not pip((x, y), pts): continue
            w, d = (v_ * R.uniform(0.85, 1.15) for v_ in SIZE[kind])
            angs = [math.atan2(pts[(i + 1) % len(pts)][1] - pts[i][1], pts[(i + 1) % len(pts)][0] - pts[i][0]) + k_ * math.pi / 2
                    for i in range(len(pts)) for k_ in (0, 1)]
            a = next((a_ for a_ in angs if free(x, y, a_, w, d, pts, 1.5, 3.0)), None)
            if a is None: continue
            placed.append(obb(x, y, a, w, d)); yard_item(kind, x, y, a, w, d); used[kind] += 1
            break

    # --- pipe racks: link neighbouring yard items along the block (posts + two pipes) --------
    cents = [((fp[0][0] + fp[2][0]) / 2, (fp[0][1] + fp[2][1]) / 2) for fp in placed]
    links = 0
    for i in range(len(cents)):
        j = min((k for k in range(len(cents)) if k != i), key=lambda k: math.dist(cents[i], cents[k]), default=None)
        if j is None or j < i or links >= 8: continue
        A_, B_ = cents[i], cents[j]; Ld = math.dist(A_, B_)
        if Ld > 90 or river_d(((A_[0] + B_[0]) / 2, (A_[1] + B_[1]) / 2)) < clear: continue
        if any(river_d((A_[0] + (B_[0] - A_[0]) * t, A_[1] + (B_[1] - A_[1]) * t)) < clear for t in np.linspace(0, 1, 8)): continue
        links += 1; ang = math.atan2(B_[1] - A_[1], B_[0] - A_[0])
        for t in np.arange(0, 1.0001, 1 / max(1, int(Ld // 14))):
            px_, py_ = A_[0] + (B_[0] - A_[0]) * t, A_[1] + (B_[1] - A_[1]) * t
            p.box(px_, py_, 0, 0.4, 0.4, 7, ang, M_metal, top=False, us=1, vs=4)
        p.tube((*A_, 7.2), (*B_, 7.2), 0.45, tank, segs=5)
        p.tube((*rot(*A_, ang, 0, 1.0), 7.2), (*rot(*B_, ang, 0, 1.0), 7.2), 0.3, M_metal, segs=4)

    # --- rail spur down the longest main street, with a few wagons ---------------------------
    best = None
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank == 1 and (best is None or math.dist(A, B) > math.dist(*best)): best = (A, B)
    if best:
        A, B = best; L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux
        A, B = (A[0] - nx * 8, A[1] - ny * 8), (B[0] - nx * 8, B[1] - ny * 8)   # street centre (rank 1 = 16 m)
        ts = [t for t in np.arange(0, L, 2.0) if river_d((A[0] + ux * t, A[1] + uy * t)) > clear and
              pip((A[0] + ux * t, A[1] + uy * t), P) and dedge((A[0] + ux * t, A[1] + uy * t), P) > 3]
        runs, cur = [], []
        for t in ts:
            if cur and t - cur[-1] > 2.5: runs.append(cur); cur = []
            cur.append(t)
        if cur: runs.append(cur)
        for run in runs:
            if len(run) < 4: continue
            t0, t1 = run[0], run[-1]
            q = [(A[0] + ux * t + nx * s_, A[1] + uy * t + ny * s_) for t, s_ in ((t0, -1.6), (t1, -1.6), (t1, 1.6), (t0, 1.6))]
            p.face([(*v, 0.15) for v in q], [(0, t0 / 3.2), (0, t1 / 3.2), (1, t1 / 3.2), (1, t0 / 3.2)], rail)
            if t1 - t0 > 50:
                for k in range(int(R.integers(2, 4))):
                    tw = t0 + 10 + k * 15.5
                    if tw + 8 > t1: break
                    wx, wy = A[0] + ux * tw, A[1] + uy * tw
                    b.box(wx, wy, 1.0, 14, 2.9, 3.4, math.atan2(uy, ux), [tank2, corr[1], cont[0]][k % 3], top=M_metal, us=6, vs=3.4)

    # --- yard fences along side streets and the district edge (gaps at the river) ------------
    ft = np.zeros((16, 16, 3)); ft[:] = (54, 56, 60)
    for k in range(16): ft[k, (k * 2) % 16] = ft[k, (15 - k * 2) % 16] = (120, 124, 128)
    ft[12:] = (96, 94, 90)   # low concrete plinth
    fence = mat("RB_Fence", to_image("tx_rb_fence", u8(ft)))
    for blk in blocks:
        cx_ = sum(q[0] for q, _ in blk) / len(blk); cy_ = sum(q[1] for q, _ in blk) / len(blk)
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            L = math.dist(A, B)
            if rank == 1 or L < 16: continue
            ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux
            if (cx_ - A[0]) * nx + (cy_ - A[1]) * ny < 0: nx, ny = -nx, -ny
            ok = [t for t in np.arange(3, L - 3, 2.0)
                  if river_d((A[0] + ux * t + nx * 1.5, A[1] + uy * t + ny * 1.5)) > RIVER_W / 2 + 3]
            runs, cur = [], []
            for t in ok:
                if cur and t - cur[-1] > 2.5: runs.append(cur); cur = []
                cur.append(t)
            if cur: runs.append(cur)
            for run in runs:
                if run[-1] - run[0] < 8: continue
                tm = (run[0] + run[-1]) / 2; ln = run[-1] - run[0]
                if ln > 30 and R.random() < 0.6:   # gate gap in long runs
                    for t0, t1 in ((run[0], tm - 4), (tm + 4, run[-1])):
                        tc = (t0 + t1) / 2
                        p.box(A[0] + ux * tc + nx * 1.5, A[1] + uy * tc + ny * 1.5, 0, t1 - t0, 0.15, 2.4,
                              math.atan2(uy, ux), fence, top=False, us=2.4, vs=2.4)
                else:
                    p.box(A[0] + ux * tm + nx * 1.5, A[1] + uy * tm + ny * 1.5, 0, ln, 0.15, 2.4,
                          math.atan2(uy, ux), fence, top=False, us=2.4, vs=2.4)

    # --- sodium street lamps on main streets ---------------------------------------------------
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > 1: continue
            L = math.dist(A, B)
            for t in np.arange(8, L - 6, 42):
                ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
                lx, ly = A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2
                if river_d((lx, ly)) < RIVER_W / 2 + 2 or dedge((lx, ly), P) < 1: continue
                p.box(lx, ly, 0, 0.18, 0.18, 7, 0, M_metal, top=False, us=1, vs=1)
                p.box(lx, ly, 7, 0.6, 0.6, 0.3, 0, sod)
    b.finish(c); p.finish(c)
