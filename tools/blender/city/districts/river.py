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
    # Bridge decks (8 m wide) cross the embankment walls. Cut each wall around
    # every deck instead of dropping whole segments by distance: the old
    # midpoint test left long wall segments running through bridge corners
    # (pear 2026-12-20: clipping at the bridge corners).
    deck_half = 4.0 + 0.4
    decks = []
    for (a, b_) in bridges:
        bx, by = (a[0] + b_[0]) / 2, (a[1] + b_[1]) / 2
        ba = math.atan2(b_[1] - a[1], b_[0] - a[0]) + math.pi / 2   # span direction
        decks.append((bx, by, math.cos(ba), math.sin(ba)))
    def wall_pieces(p0, p1):
        L = math.dist(p0, p1); ux, uy = (p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L
        cuts = []
        for bx, by, sx, sy in decks:
            # perpendicular distance of the wall point from the deck's centre line
            # is |(P - B) x S|; it changes linearly along the wall
            d0 = (p0[0] - bx) * sy - (p0[1] - by) * sx
            dd = ux * sy - uy * sx
            if abs(dd) < 1e-6:
                continue
            t_c = -d0 / dd
            along = (p0[0] + ux * t_c - bx) * sx + (p0[1] + uy * t_c - by) * sy
            if abs(along) > (RIVER_W + 10) / 2 + 1:   # this deck doesn't reach the wall
                continue
            half = deck_half / abs(dd)
            cuts.append((t_c - half, t_c + half))
        pieces, t = [], 0.0
        for c0, c1 in sorted(cuts):
            if c0 > t:
                pieces.append((t, min(c0, L)))
            t = max(t, c1)
        if t < L:
            pieces.append((t, L))
        return [(p0[0] + ux * t0, p0[1] + uy * t0, p0[0] + ux * t1, p0[1] + uy * t1)
                for t0, t1 in pieces if t1 - t0 > 0.4]
    for i in range(len(RIVER) - 1):
        z = 0.3   # well above the 0.15 m pavements so the two never flicker
        quad = [(*right[i], z), (*right[i + 1], z), (*left[i + 1], z), (*left[i], z)]
        r.face(quad, [(v[0] / 10, v[1] / 10) for v in quad], M_water)
        for side in (left, right):
            for x0, y0, x1, y1 in wall_pieces(side[i], side[i + 1]):
                L = math.hypot(x1 - x0, y1 - y0); ang = math.atan2(y1 - y0, x1 - x0)
                e.box((x0 + x1) / 2, (y0 + y1) / 2, 0, L, 0.5, 0.9, ang, M_stone, us=4, vs=4)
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
