"""District: river. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# RIVER, embankments, bridges
# =====================================================================================
def build():
    c = zone_coll_named("river")
    r = MB("River"); e = MB("Embankment"); br = MB("Bridges")
    hw = RIVER_W / 2
    bridges = []
    for bx, by in BRIDGES:
        q = W(bx, by)
        i = min(range(len(RIVER) - 1), key=lambda k: dseg(q, RIVER[k], RIVER[k + 1]))
        bridges.append((RIVER[i], RIVER[i + 1]))
    bpts = [((a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2) for a, b_ in bridges]
    def normal(i):
        a = RIVER[max(i - 1, 0)]; b_ = RIVER[min(i + 1, len(RIVER) - 1)]
        dx, dy = b_[0] - a[0], b_[1] - a[1]; L = math.hypot(dx, dy); return (-dy / L, dx / L)
    left, right = [], []
    for i, (x, y) in enumerate(RIVER):
        nx, ny = normal(i); left.append((x + nx * hw, y + ny * hw)); right.append((x - nx * hw, y - ny * hw))
    for i in range(len(RIVER) - 1):
        z = 0.3   # well above the 0.15 m pavements so the two never flicker
        quad = [(*right[i], z), (*right[i + 1], z), (*left[i + 1], z), (*left[i], z)]
        r.face(quad, [(v[0] / 10, v[1] / 10) for v in quad], M_water)
        for side in (left, right):
            mx, my = (side[i][0] + side[i + 1][0]) / 2, (side[i][1] + side[i + 1][1]) / 2
            if min(math.hypot(mx - bx, my - by) for bx, by in bpts) < 6:
                continue
            L = math.dist(side[i], side[i + 1]); ang = math.atan2(side[i + 1][1] - side[i][1], side[i + 1][0] - side[i][0])
            e.box(mx, my, 0, L + 0.3, 0.5, 0.9, ang, M_stone, us=4, vs=4)
    for (a, b_) in bridges:
        x, y = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
        ang = math.atan2(b_[1] - a[1], b_[0] - a[0]) + math.pi / 2
        span = RIVER_W + 10
        br.box(x, y, 0.0, span, 8, 0.6, ang, M_stone, top=M_paving, us=4, vs=4)
        for s in (-1, 1):
            rx, ry = rot(x, y, ang, 0, s * 3.8)
            br.box(rx, ry, 0.6, span, 0.3, 1.0, ang, M_stone, us=4, vs=4)
            for k in (-1, 1):
                lx, ly = rot(x, y, ang, k * span / 2, s * 3.8); lamp(br, lx, ly, h=4.5)
    r.finish(c); e.finish(c); br.finish(c)
