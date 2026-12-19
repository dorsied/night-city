"""District: nature. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# NATURE: forest floor rising into a mountain (bottom-left), deck on the peak.
# No trees for now (pear 2026-12-19).
# =====================================================================================
def build():
    name = "nature"; c = zone_coll(name)
    p = MB("Props_" + name); g = MB("Ground_" + name)
    P = POLY[name]
    # band lines (map): forest edge | dense forest | mountain
    A0, A1 = W(35, 725), W(594, 1268); B0, B1 = W(48, 969), W(362, 1268)
    dx, dy = A1[0] - A0[0], A1[1] - A0[1]; L = math.hypot(dx, dy); n = (dy / L, -dx / L)
    corner = W(48, 1268)
    if (corner[0] - A0[0]) * n[0] + (corner[1] - A0[1]) * n[1] < 0: n = (-n[0], -n[1])
    sd = lambda q, o: (q[0] - o[0]) * n[0] + (q[1] - o[1]) * n[1]
    S1 = sd(B0, A0); Smax = sd(corner, A0)
    def height(x, y):
        s = sd((x, y), A0)
        if s <= 0:
            return max(0.0, s * 0.02 + 0.0)
        h = s / S1 * 14.0 if s < S1 else 14.0 + ((s - S1) / (Smax - S1)) ** 1.25 * 150.0
        wob = math.sin(x * 0.05) * math.cos(y * 0.043) * 6 + math.sin(x * 0.11 + y * 0.07) * 3
        return max(0.0, h + wob * min(1.0, s / S1))
    rock = mat("NA_Rock", plain("tx_rock", mix(LAV, (70, 66, 80), 0.6), 30, "h", step=5))
    snow = mat("NA_Snow", plain("tx_snow", mix(LAV, (245, 245, 255), 0.6), 16))
    forest_floor = mat("NA_ForestFloor", plain("tx_forestfloor", mix(GRASS, DEEP, 0.35), 26))
    xs = [q[0] for q in P]; ys = [q[1] for q in P]
    step = 8.0
    gx = np.arange(min(xs), max(xs) + step, step); gy = np.arange(min(ys), max(ys) + step, step)
    Hs = {(i, j): height(x, y) for i, x in enumerate(gx) for j, y in enumerate(gy)}
    best = (0, None)
    for i in range(len(gx) - 1):
        for j in range(len(gy) - 1):
            cx, cy = gx[i] + step / 2, gy[j] + step / 2
            if not all(pip(q, P) for q in ((gx[i], gy[j]), (gx[i + 1], gy[j]), (gx[i + 1], gy[j + 1]), (gx[i], gy[j + 1]))): continue
            q = [(gx[i], gy[j], Hs[i, j]), (gx[i + 1], gy[j], Hs[i + 1, j]),
                 (gx[i + 1], gy[j + 1], Hs[i + 1, j + 1]), (gx[i], gy[j + 1], Hs[i, j + 1])]
            hz = sum(v[2] for v in q) / 4
            m = snow if hz > 110 else rock if hz > 26 else forest_floor if hz > 0.5 else M_grass
            g.face(q, [(v[0] / 8, v[1] / 8) for v in q], m)
            if hz > best[0] and dedge((cx, cy), P) > 30: best = (hz, (cx, cy))
    g.finish(c)
    # observation deck + light sculpture on the peak (jp_building_top.jpg)
    hz, (x, y) = best
    deck = mat("NA_Deck", plain("tx_deck", (60, 56, 72), 14, "hv", step=8))
    p.cyl(x, y, hz - 4, 16, 5.0, deck, segs=10)
    for i in range(20):
        a = 2 * math.pi * i / 20
        p.box(x + 15.5 * math.cos(a), y + 15.5 * math.sin(a), hz + 1, 0.12, 0.12, 1.1, 0, M_metal)
        p.box(x + 15.5 * math.cos(a), y + 15.5 * math.sin(a), hz + 0.1, 0.2, 0.2, 0.15, 0, M_neon["warm"])
    p.cyl(x, y, hz + 1, 15.5, 0.08, M_metal, segs=20, r_top=15.5, cap=False)
    for k in range(4):   # stepped plinth
        p.cyl(x, y, hz + 1 + k * 0.35, 5 - k, 0.35, deck, segs=6)
    for i in range(6):   # wire diamond
        a0 = 2 * math.pi * i / 6; a1 = 2 * math.pi * (i + 1) / 6
        mid = lambda a: (x + 1.8 * math.cos(a), y + 1.8 * math.sin(a), hz + 5.0)
        p.tube((x, y, hz + 2.4), mid(a0), 0.08, M_neon["pink"], segs=4)
        p.tube(mid(a0), (x, y, hz + 11.0), 0.08, M_neon["pink"], segs=4)
        p.tube(mid(a0), mid(a1), 0.08, M_neon["lav"], segs=4)
    p.finish(c)
    return height
