"""District: what_in_the_hell_is_this. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# WHAT IN THE HELL IS THIS: the mafia's gated luxury quarter. One guarded gate in a
# high wall with watchtowers; inside, quiet streets of walled villa compounds (dark
# stone, bronze and black glass, closed gates, private garages, a guard booth here
# and there, black cars) and two dark glass towers. Cold white light only, few but
# expensive screens, and only on the towers' main-street fronts.
# =====================================================================================
COLD = (196, 226, 255)

def build():
    name = "what_in_the_hell_is_this"; c = zone_coll(name)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    P = POLY[name]
    ground(name, c)
    villas = Picker(pool("WH_Villa", [((58, 58, 62), (22, 24, 30)), ((40, 40, 44), (18, 20, 26)),
                                      ((112, 106, 98), (26, 28, 34)), ((80, 66, 54), (22, 22, 28)),
                                      ((146, 146, 148), (28, 30, 38))]))
    glass = fac_mat("WH_TowerGlass", (26, 27, 33), (16, 18, 24), band=(70, 74, 84), noise=5)
    glass2 = fac_mat("WH_TowerGlass2", (36, 32, 30), (18, 18, 22), band=(96, 80, 60), noise=5)
    wallm = mat("WH_Wall", plain("tx_whwall", (46, 45, 50), 8, "h", step=8, line_c=(70, 68, 74)))
    stone = mat("WH_Stone", plain("tx_whstone", (64, 62, 66), 10, "hv", step=16))
    pool_m = mat("WH_Pool", color=MINT, emit_color=MINT, emit=1.0, rough=0.1)
    bronze = mat("WH_Bronze", color=(110, 88, 62), rough=0.35, metal=0.8)
    cold = mat("WH_Cold", color=COLD, emit_color=COLD, emit=2.5)
    gatem = mat("WH_Gate", plain("tx_whgate", (30, 30, 34), 6, "v", step=2, line_c=(64, 60, 56)), rough=0.4, metal=0.6)
    lawn = mat("WH_Lawn", plain("tx_whlawn", (38, 58, 44), 18, speck=((30, 46, 36), 0.1)))
    hedge = mat("WH_Hedge", plain("tx_whhedge", (26, 44, 32), 22))
    drive = mat("WH_Drive", plain("tx_whdrive", (70, 68, 72), 8, "hv", step=8, line_c=(56, 54, 58)))
    car = mat("WH_Car", color=(14, 14, 18), rough=0.2, metal=0.7)
    blocks, slots = lay_out(name, dict(block=6500, widths=[14, 10], jitter=0.35, width=(19, 27), depth=(19, 26),
                                       gap=(6, 10), setback=7), Excl())
    sidewalks(p, blocks, lawn)

    # the two towers take the biggest lots on main streets (falls back to any lot)
    order = sorted(range(len(slots)), key=lambda i: (slots[i][5] > 1, -slots[i][3] * slots[i][4]))
    big = set(order[:2])
    for i, (x, y, a, w, d, rank) in enumerate(slots):
        if i in big:
            tw, td = w * 0.75, d * 0.75; h = R.uniform(110, 140); gm = glass if len(big) == 2 and i == order[0] else glass2
            b.box(x, y, 0, w * 0.95, d * 0.9, 9, a, stone, top=M_roof, us=12, vs=9)            # podium
            b.box(x, y, 9, tw, td, h - 9, a, gm, top=M_roof, us=12, vs=12)
            b.box(x, y, h, tw - 1.2, td - 1.2, 0.5, a, cold)                               # cold crown line
            b.box(x, y, h + 0.5, tw - 1.4, td - 1.4, 6, a, gm, top=M_roof, us=12, vs=12)
            if i == order[0]:   # helipad
                b.cyl(x, y, h + 6.5, min(tw, td) * 0.42, 0.4, stone, segs=10)
                b.cyl(x, y, h + 6.9, min(tw, td) * 0.4, 0.05, cold, segs=10, cap=False)
            else:               # thin mast
                b.cyl(x, y, h + 6.5, 0.35, 14, bronze, segs=4, r_top=0.05)
            cx, cy = rot(x, y, a, 0, -d * 0.45 - 2.5)                                      # lobby canopy
            b.box(cx, cy, 4.2, w * 0.4, 5, 0.4, a, bronze, top=stone)
            b.face([(*rot(cx, cy, a, -w * 0.2, -2.52), 4.2), (*rot(cx, cy, a, w * 0.2, -2.52), 4.2),
                    (*rot(cx, cy, a, w * 0.2, -2.52), 4.6), (*rot(cx, cy, a, -w * 0.2, -2.52), 4.6)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], cold)
            if rank <= 1:   # the only screens in the district
                street_ad(b, x, y, a, w * 0.95, d * 0.9, 9.0, 1.0, z_max=9)
                street_ad(b, x, y, a, tw, td, h, 0.6, z_max=24)
            continue
        # --- villa compound: wall + closed gate, house, garage, pool, hedge, maybe a booth --
        m = villas(); h1 = R.uniform(3.6, 4.4); hw, hd = w * 0.62, d * 0.5
        hx, hy = rot(x, y, a, R.uniform(-2, 2), R.uniform(-1, 2))
        b.box(hx, hy, 0, hw, hd, h1, a, m, top=M_roof, us=12, vs=14.4)
        ux, uy = rot(hx, hy, a, R.uniform(-3, 3), R.uniform(-2.5, 0))
        ua = a + R.choice([0.0, 0.0, R.uniform(-0.25, 0.25)])
        b.box(ux, uy, h1, hw * R.uniform(0.6, 0.9), hd * R.uniform(0.7, 0.95), 3.4, ua, villas(), top=False, us=12, vs=14.4)
        b.box(ux, uy, h1 + 3.4, hw * 0.98, hd * 1.0, 0.35, ua, bronze if R.random() < 0.5 else stone, top=M_roof)
        fx, fy = rot(hx, hy, a, 0, -hd / 2 - 0.05)    # cold light strip under the slab
        Q = lambda u, z: (*rot(fx, fy, a, u, 0), z)
        b.face([Q(-hw * 0.4, h1 - 0.25), Q(hw * 0.4, h1 - 0.25), Q(hw * 0.4, h1 - 0.1), Q(-hw * 0.4, h1 - 0.1)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], cold)
        sgn = R.choice([-1, 1])
        gx, gy = rot(x, y, a, sgn * (w / 2 - 3.2), -d / 2 + 4)    # garage at the front corner
        b.box(gx, gy, 0, 6, 6.5, 3.0, a, villas(), top=M_roof, us=12, vs=14.4)
        Qg = lambda u, z: (*rot(gx, gy, a, u, -3.3), z)
        b.face([Qg(-2.4, 0), Qg(2.4, 0), Qg(2.4, 2.4), Qg(-2.4, 2.4)], [(0, 0), (2, 0), (2, 1), (0, 1)], gatem)
        dx_, dy_ = rot(x, y, a, sgn * (w / 2 - 3.2), -d / 2 - 1.5)      # drive from the gate to the garage
        p.face([(*rot(dx_, dy_, a, u, v), 0.35) for u, v in ((-2.5, -1.5), (2.5, -1.5), (2.5, 2.2), (-2.5, 2.2))],
               [(0, 0), (1, 0), (1, 1), (0, 1)], drive)
        if R.random() < 0.45:
            cx, cy = rot(x, y, a, sgn * (w / 2 - 3.2) - sgn * 7, -d / 2 + 2.6)
            b.box(cx, cy, 0.15, 4.8, 1.9, 1.0, a + 0.02, car, top=car)
            b.box(cx, cy, 1.15, 3.0, 1.7, 0.6, a + 0.02, car, top=car)
        px_, py_ = rot(x, y, a, -sgn * R.uniform(1, 4), d * 0.36)
        p.face([(*rot(px_, py_, a, u, v), 0.35) for u, v in ((-w * 0.22, -1.8), (w * 0.22, -1.8), (w * 0.22, 1.8), (-w * 0.22, 1.8))],
               [(0, 0), (1, 0), (1, 1), (0, 1)], pool_m)
        for k in range(int(R.integers(2, 5))):   # slender dark cypresses along the side walls
            cu = R.choice([-1, 1]) * (w / 2 + 0.6); cv = R.uniform(-d / 2 + 2, d / 2)
            tx, ty = rot(x, y, a, cu, cv); hc = R.uniform(5, 8)
            p.cyl(tx, ty, 0.15, 0.9, hc, hedge, segs=5, r_top=0.0, cap=False, phase=R.uniform(0, 6.28))
        hx2, hy2 = rot(x, y, a, 0, d / 2 + 0.9)
        p.box(hx2, hy2, 0, w + 1, 1.4, 3.6, a, hedge, us=4, vs=4)                    # hedge above the back wall
        # walls 3.2 m high, closed steel gate in the front wall
        for (du, dv, ww, dd) in [(0, d / 2 + 2, w + 4.5, 0.5), (-w / 2 - 2, 0, 0.5, d + 4), (w / 2 + 2, 0, 0.5, d + 4)]:
            wx, wy = rot(x, y, a, du, dv); p.box(wx, wy, 0, ww, dd, 3.2, a, wallm, top=stone, us=8, vs=8)
        gu = sgn * (w / 2 - 3.2); left, right = -w / 2 - 2, w / 2 + 2
        for u0, u1 in ((left, gu - 3), (gu + 3, right)):
            if u1 - u0 < 0.5: continue
            wx, wy = rot(x, y, a, (u0 + u1) / 2, -d / 2 - 2); p.box(wx, wy, 0, u1 - u0, 0.5, 3.2, a, wallm, top=stone, us=8, vs=8)
        wx, wy = rot(x, y, a, gu, -d / 2 - 2); p.box(wx, wy, 0, 6, 0.25, 2.8, a, gatem, us=6, vs=2.8)
        for s in (-1, 1):   # gate pillars with cold lamps
            ex, ey = rot(x, y, a, gu + s * 3.2, -d / 2 - 2)
            p.box(ex, ey, 0, 0.8, 0.8, 3.6, a, stone, top=cold)
        if rank <= 1 and R.random() < 0.5:   # guard booth by the gate on main streets
            bx, by = rot(x, y, a, gu - sgn * 5.5, -d / 2 - 0.6)
            b.box(bx, by, 0, 2.4, 2.2, 2.6, a, stone, top=M_roof)
            Qb = lambda u, z: (*rot(bx, by, a, u, -1.12), z)
            b.face([Qb(-0.9, 1.2), Qb(0.9, 1.2), Qb(0.9, 2.1), Qb(-0.9, 2.1)], [(0, 0), (1, 0), (1, 1), (0, 1)], cold)

    # --- cold street lights on main streets only, widely spaced -------------------------------
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > 1: continue
            L = math.dist(A, B)
            for t in np.arange(8, L - 6, 34):
                ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
                lx, ly = A[0] + ux * t - uy * 1.2, A[1] + uy * t + ux * 1.2
                if dedge((lx, ly), P) < 2: continue
                p.box(lx, ly, 0, 0.16, 0.16, 6.5, 0, M_metal, top=False, us=1, vs=1)
                p.box(lx, ly, 6.5, 1.0, 0.3, 0.15, math.atan2(uy, ux), cold)

    # --- district wall (inset so it stays in the zone), watchtowers, one guarded gate ---------
    gate = W(1507, 160)   # faces new otso
    cx0, cy0 = centroid(P)
    inset = 0.8
    def inward(q):
        dx, dy = cx0 - q[0], cy0 - q[1]; L_ = math.hypot(dx, dy); return (q[0] + dx / L_ * inset * 1.5, q[1] + dy / L_ * inset * 1.5)
    Pin = [inward(q) for q in P]
    for i in range(len(Pin)):
        a0, a1 = Pin[i], Pin[(i + 1) % len(Pin)]
        L_ = math.dist(a0, a1); ang = math.atan2(a1[1] - a0[1], a1[0] - a0[0])
        ux, uy = (a1[0] - a0[0]) / L_, (a1[1] - a0[1]) / L_
        tg = (gate[0] - a0[0]) * ux + (gate[1] - a0[1]) * uy
        on_gate = dseg(gate, a0, a1) < 3
        runs = [(0, tg - 10), (tg + 10, L_)] if on_gate else [(0, L_)]
        for t0, t1 in runs:
            if t1 - t0 < 1: continue
            tm = (t0 + t1) / 2
            p.box(a0[0] + ux * tm, a0[1] + uy * tm, 0, t1 - t0, 0.8, 5.5, ang, wallm, top=stone, us=8, vs=8)
        for t in np.arange(20, L_ - 10, 40):   # pilasters with cold caps
            if on_gate and abs(t - tg) < 14: continue
            p.box(a0[0] + ux * t, a0[1] + uy * t, 0, 1.4, 1.4, 6.2, ang, stone, top=cold)
    for q in Pin:   # watchtowers at the corners
        dx, dy = cx0 - q[0], cy0 - q[1]; L_ = math.hypot(dx, dy); tx, ty = q[0] + dx / L_ * 7, q[1] + dy / L_ * 7
        p.box(tx, ty, 0, 3, 3, 11, 0, stone, top=False, us=4, vs=8)
        p.box(tx, ty, 11, 4.4, 4.4, 2.6, 0, gatem, top=M_roof, us=4, vs=2.6)
        p.box(tx, ty, 13.6, 0.6, 0.6, 0.5, 0, cold)
    gx, gy = gate[0] + 0.5, gate[1]
    for s in (-1, 1):   # gatehouses, barrier, bollards
        hx, hy = gx + 4, gy + s * 13
        b.box(hx, hy, 0, 6, 5, 3.6, 0, stone, top=M_roof)
        b.face([(hx - 3.02, hy - 1.8, 1.4), (hx - 3.02, hy + 1.8, 1.4), (hx - 3.02, hy + 1.8, 2.6), (hx - 3.02, hy - 1.8, 2.6)],
               [(0, 0), (1, 0), (1, 1), (0, 1)], cold)
        p.box(gx + 1, gy + s * 9.5, 0, 1.6, 1.6, 7.5, 0, stone, top=cold)
    p.box(gx + 2, gy + 0.5, 1.0, 0.25, 15, 0.25, 0, mat("WH_Barrier", plain("tx_whbar", (200, 200, 205), 4, "v", step=4,
                                                                          line_c=(180, 40, 40))))
    for k in range(-3, 4):
        p.cyl(gx + 7, gy + k * 2.2, 0, 0.25, 0.9, gatem, segs=4)
    b.finish(c); p.finish(c)
