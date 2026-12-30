"""District: rabotyagi. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *
from city import kit
from city.districts.bullshit import (tex_mat, flat_mat, rng_for, wbox, cube, bar, fill_wall, glass, disc_down,
                                     curb_poly, drainpipe)

# =====================================================================================
# RABOTYAGI: factory area (rabotyagi.jpg), pear 2026-12-20: solid and detailed.
# Workshops line the streets, all real geometry: brick halls with pilasters and
# tall steel-framed windows, concrete sawtooth halls with lit north lights, gable
# brick sheds with eaves and chimneys, corrugated sheds with flashing and roller
# doors, and small works offices (facade kit). The yards behind hold tank farms
# with bund walls and ladders, silo rows with an elevator tower and conveyor,
# open-frame process units with grated floors, railings, stairs and a striped
# stack, container stacks under a gantry crane, and a lattice tower crane. A rail
# spur with ballast, sleepers and wagons runs down the main street, pipe racks
# cross the yards, concrete panel fences close the side streets, sodium light.
# Street blocks (roads) come from core.R in the old order and do not move.
# =====================================================================================
BUDGET = 230000   # triangle cap for buildings + yard props
SOD = (255, 170, 80)


def _tris(*mbs):
    return sum(len(f) - 2 for m in mbs for f in m.f)


def _walls(b, x, y, a, w, d, z0=0.0):
    loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    C = [rot(x, y, a, u, v) for u, v in loc]
    return [kit.Wall(b, C[i], C[(i + 1) % 4], z0) for i in range(4)], C


def ind_window(w, s0, s1, a0, a1, M, rng, lit=0.35, pane=0.9, depth=0.25):
    """Tall steel-framed factory window: reveal, glass, a grid of glazing bars, sill."""
    w.reveal(s0, s1, a0, a1, depth, M["trim"])
    glass(w, s0, s1, a0, a1, depth, rng, lit)
    nv = max(1, int((s1 - s0) / pane))
    for k in range(1, nv):
        e = s0 + (s1 - s0) * k / nv
        wbox(w, e - 0.035, e + 0.035, a0, a1, -depth, -depth + 0.07, M["steel"], top=False)
    nh = max(1, int((a1 - a0) / pane))
    for k in range(1, nh):
        e = a0 + (a1 - a0) * k / nh
        wbox(w, s0, s1, e - 0.035, e + 0.035, -depth, -depth + 0.06, M["steel"], ends=False)
    w.ledge(s0 - 0.1, s1 + 0.1, a0 - 0.1, 0.1, 0.14, M["trim"])


def roller_door(w, s0, s1, h, M, rng, lamp=True):
    """Recessed roller door with a steel frame, the coil box and a lamp above."""
    w.reveal(s0, s1, 0.0, h, 0.3, M["steel"])
    w.quad(s0, s1, 0.0, h, M["shutter"], depth=-0.3)
    wbox(w, s0 - 0.2, s0, 0.0, h + 0.2, 0.0, 0.12, M["yellow"])                 # guard posts / frame
    wbox(w, s1, s1 + 0.2, 0.0, h + 0.2, 0.0, 0.12, M["yellow"])
    wbox(w, s0 - 0.2, s1 + 0.2, h + 0.2, h + 0.75, 0.0, 0.45, M["steel"], bottom=True)   # coil box
    if lamp:
        c = (s0 + s1) / 2
        wbox(w, c - 0.3, c + 0.3, h + 0.95, h + 1.15, 0.0, 0.55, M["steel"], bottom=False)
        wbox(w, c - 0.25, c + 0.25, h + 0.9, h + 0.95, 0.05, 0.5, M["sod"], top=False, bottom=True)


def man_door(w, s0, h, M):
    w.reveal(s0, s0 + 1.0, 0.0, h, 0.2, M["steel"])
    w.quad(s0, s0 + 1.0, 0.0, h, kit.door_mat(), depth=-0.2)
    wbox(w, s0 - 0.3, s0 + 1.3, h + 0.15, h + 0.3, 0.0, 0.9, M["steel"], bottom=True)     # little canopy


def hall_walls(walls, hh, wm, M, rng, style, doors=2, front_win=True, coping=True):
    """Four walls of a one-storey hall. style: brick (pilasters, tall windows),
    concrete (panel bands, window strips), corr (sheeting, clerestory strip)."""
    for i, wl in enumerate(walls):
        L = wl.L; ops, deco = [], []
        bay = 6.0 if style == "brick" else 4.5
        n = max(1, int(round(L / bay))); bw = L / n
        if i == 0:   # street front: roller doors + a man door, windows between
            ks = sorted(set([int(n * (j + 1) / (doors + 1)) for j in range(doors)])) if L > 12 else [n // 2]
            for k in ks:
                c = (k + 0.5) * bw if n > 1 else L / 2
                dw = min(bw - 1.4, 5.0); dh = min(hh - 1.6, 5.0)
                ops.append((c - dw / 2, c + dw / 2, 0.0, dh)); deco.append(("roll", c - dw / 2, c + dw / 2, dh))
            md = ks[0] * bw - 1.6 if ks[0] > 0 else None
            if md is not None and md > 0.8 and all(not (o[0] - 0.5 < md + 1.0 and md < o[1] + 0.5) for o in ops):
                ops.append((md, md + 1.0, 0.0, 2.2)); deco.append(("man", md, 0, 2.2))
        if style == "corr":
            if L > 6 and hh > 4.5:   # clerestory strip high up
                for k in range(n):
                    s0, s1 = k * bw + 0.5, (k + 1) * bw - 0.5
                    if any(o[0] - 0.3 < s1 and s0 < o[1] + 0.3 for o in ops): continue
                    ops.append((s0, s1, hh - 1.7, hh - 0.6)); deco.append(("win", s0, s1, hh - 0.6))
        elif i in (0, 1, 3) or (i == 2 and rng.random() < 0.5):
            if i != 0 or front_win:
                for k in range(n):
                    if style == "brick":
                        s0, s1, a0, a1 = k * bw + bw * 0.25, (k + 1) * bw - bw * 0.25, 1.4, hh - 1.4
                    else:
                        s0, s1, a0, a1 = k * bw + 0.45, (k + 1) * bw - 0.45, hh * 0.45, hh - 1.0
                    if a1 - a0 < 1.0 or s1 - s0 < 0.8: continue
                    if any(o[0] - 0.4 < s1 and s0 < o[1] + 0.4 for o in ops): continue
                    ops.append((s0, s1, a0, a1)); deco.append(("win", s0, s1, a1))
        fill_wall(wl, 0.0, hh, ops, wm)
        for kind, s0, s1, top in deco:
            if kind == "roll":
                roller_door(wl, s0, s1, top, M, rng)
            elif kind == "man":
                man_door(wl, s0, top, M)
            else:
                o = next(o for o in ops if o[0] == s0 and o[1] == s1 and o[3] == top)
                ind_window(wl, s0, s1, o[2], o[3], M, rng, lit=0.5 if style != "corr" else 0.7)
        # plinth, pilasters / flashing, cornice
        busy = [(o[0], o[1]) for o in ops if o[2] < 0.6]
        runs, s = [], -0.15
        for s0, s1 in sorted(busy):
            runs.append((s, s0 - 0.2)); s = s1 + 0.2
        runs.append((s, L + 0.15))
        for r0, r1 in runs:
            r0, r1 = max(r0, 0.0 if i % 2 else -0.15), min(r1, L if i % 2 else L + 0.15)
            if r1 - r0 > 0.1:
                wbox(wl, r0, r1, 0.0, 0.6, 0.0, 0.12, M["plinth"])
        if style == "brick":
            for k in range(n + 1):
                e = k * bw
                if any(o[0] - 0.75 < e < o[1] + 0.75 for o in ops): continue
                wbox(wl, max(e - 0.35, 0.0), min(e + 0.35, L), 0.0, hh - 0.45 if coping else hh, 0.0, 0.22, wm, top=True)
        elif style == "corr":
            wbox(wl, -0.1, 0.12, 0.6, hh, 0.0, 0.1, M["steel"])                          # corner flashing
        if i % 2 == 0 and coping:   # downpipes near the corners of the long walls
            for sp in (0.45, L - 0.45):
                if any(o[0] - 0.5 < sp < o[1] + 0.5 for o in ops): continue
                q = wl.P(sp, 0.0, 0.36)
                drainpipe(wl.b, q[0], q[1], hh - 0.5, M["steel"])
        if i == 0 and rng.random() < 0.7:   # electrical cabinet + conduit
            sp = next((t_ for t_ in np.arange(1.5, L - 1.5, 0.5) if all(not (o[0] - 1.2 < t_ < o[1] + 1.2) for o in ops)), None)
            if sp is not None:
                wbox(wl, sp - 0.45, sp + 0.45, 0.9, 2.1, 0.0, 0.35, M["grate"])
                bar(wl.b, wl.P(sp, 2.1, 0.15), wl.P(sp, hh - 0.6, 0.15), 0.05, M["steel"])
        if not coping:
            wl.ledge(-0.05, L + 0.05, hh - 0.35, 0.25, 0.08, M["coping"])
        elif i % 2 == 0:
            wbox(wl, -0.25, L + 0.25, hh - 0.45, hh + 0.35, -0.2, 0.25, M["coping"], bottom=True)
        else:
            wbox(wl, 0.2, L - 0.2, hh - 0.45, hh + 0.35, -0.2, 0.25, M["coping"], bottom=True, ends=False)


def saw_roof(b, x, y, a, w, d, hh, M, rng):
    """Sawtooth roof: corrugated slopes, lit north lights with glazing bars, wall-material ends."""
    n = max(3, int(w // 7)); sw = w / n; th = min(4.0, sw * 0.55)
    Q = lambda u, v, z: (*rot(x, y, a, u, v), z)
    for k in range(n):
        x0, x1 = -w / 2 + k * sw, -w / 2 + (k + 1) * sw
        s = math.hypot(sw, th)
        b.face([Q(x0, -d / 2 + 0.2, hh + 0.35), Q(x1, -d / 2 + 0.2, hh + th), Q(x1, d / 2 - 0.2, hh + th), Q(x0, d / 2 - 0.2, hh + 0.35)],
               [(0, 0), (s, 0), (s, d), (0, d)], M["roof"])
        # north light: glow pane + bars, in a kit.Wall frame facing +x
        gl = kit.Wall(b, rot(x, y, a, x1, d / 2 - 0.2), rot(x, y, a, x1, -d / 2 + 0.2), 0.0)
        npn = max(2, int(round(gl.L / 1.5))); pw = gl.L / npn
        zm = hh + 0.35 + (th - 0.35) / 2
        for j in range(npn):   # glass panes (window shader: lit hall behind) between steel bars
            for z0_, z1_ in ((hh + 0.35, zm), (zm, hh + th)):
                gl.quad(j * pw, (j + 1) * pw, z0_, z1_, kit.glass_mat(), depth=-0.08,
                        col=(float(rng.random()), 1.0 if rng.random() < 0.55 else 0.0, 0.0, 1.0), uv01=True)
        for j in range(1, npn):
            wbox(gl, j * pw - 0.06, j * pw + 0.06, hh + 0.35, hh + th, -0.08, 0.05, M["steel"], top=False)
        wbox(gl, 0.0, gl.L, zm - 0.05, zm + 0.05, -0.08, 0.04, M["steel"], ends=False)
        # tooth ends (gables) in the hall's wall material, set back on the coping
        for v, flip in ((-d / 2 + 0.2, False), (d / 2 - 0.2, True)):
            tri = [Q(x0, v, hh + 0.35), Q(x1, v, hh + 0.35), Q(x1, v, hh + th)]
            b.face(tri[::-1] if flip else tri, [(0, 0), (sw, 0), (sw, th)], M["sawend"])
    # gutters along the valleys at the front and back
    for v in (-d / 2 - 0.4, d / 2 + 0.4):
        bar(b, Q(-w / 2, v, hh + 0.2), Q(w / 2, v, hh + 0.2), 0.12, M["steel"], segs=6)


def gable_roof(b, x, y, a, w, d, hh, rh, M, wm):
    """Pitched roof with the ridge along local y (gable faces the street), eaves
    overhang with a real underside, ridge cap, gable triangles in the wall material."""
    Q = lambda u, v, z: (*rot(x, y, a, u, v), z)
    ov, t = 0.5, 0.18
    hw, hd = w / 2 + ov, d / 2 + ov
    ze = hh - ov * rh / (w / 2)          # eaves height at the overhang edge
    s = math.hypot(hw, rh + hh - ze)
    for sg in (-1, 1):   # two slopes, each a slab with underside and edge
        top = [Q(sg * hw, -hd, ze + t), Q(0, -hd, hh + rh + t), Q(0, hd, hh + rh + t), Q(sg * hw, hd, ze + t)]
        bot = [Q(sg * hw, -hd, ze), Q(0, -hd, hh + rh), Q(0, hd, hh + rh), Q(sg * hw, hd, ze)]
        uv = [(0, 0), (s, 0), (s, 2 * hd), (0, 2 * hd)]
        if sg > 0:
            b.face(top[::-1], uv[::-1], M["roof"]); b.face(bot, uv, M["soffit"])
        else:
            b.face(top, uv, M["roof"]); b.face(bot[::-1], uv[::-1], M["soffit"])
        e0, e1 = Q(sg * hw, -hd, ze), Q(sg * hw, hd, ze)
        edge = [e0, e1, (*e1[:2], ze + t), (*e0[:2], ze + t)]
        b.face(edge[::-1] if sg < 0 else edge, [(0, 0), (2 * hd, 0), (2 * hd, t), (0, t)], M["steel"])
        for v in (-hd, hd):   # verge edges
            f = [Q(sg * hw, v, ze), Q(0, v, hh + rh), Q(0, v, hh + rh + t), Q(sg * hw, v, ze + t)]
            b.face(f if (sg < 0) == (v < 0) else f[::-1], [(0, 0), (s, 0), (s, t), (0, t)], M["steel"])
    for v, flip in ((-d / 2, False), (d / 2, True)):   # gable triangles
        tri = [Q(-w / 2, v, hh), Q(w / 2, v, hh), Q(0, v, hh + rh)]
        b.face(tri[::-1] if flip else tri, [(0, hh), (w, hh), (w / 2, hh + rh)], wm)
        # round vent in the gable
        rw = kit.Wall(b, rot(x, y, a, -w / 2, v), rot(x, y, a, w / 2, v), 0.0) if not flip else \
            kit.Wall(b, rot(x, y, a, w / 2, v), rot(x, y, a, -w / 2, v), 0.0)
        wbox(rw, w / 2 - 0.6, w / 2 + 0.6, hh + rh * 0.35, hh + rh * 0.35 + 1.0, 0.0, 0.08, M["steel"])
    bar(b, Q(0, -hd, hh + rh + t), Q(0, hd, hh + rh + t), 0.14, M["steel"], segs=4)   # ridge cap


def flat_roof(b, x, y, a, w, d, hh, M, rng, clutter=True):
    b.poly(obb(x, y, a, w, d), hh, M_roof)
    if not clutter:
        return
    for _ in range(int(rng.integers(1, 4))):   # roof fans / vents
        cx, cy = rot(x, y, a, rng.uniform(-w / 3, w / 3), rng.uniform(-d / 4, d / 4))
        b.cyl(cx, cy, hh, 0.55, 0.8, M["steel"], segs=8, top_m=M["grate"])
        b.cyl(cx, cy, hh + 0.8, 0.7, 0.12, M["steel"], segs=8)


def hall(b, p, x, y, a, w, d, kind, k, M, rng, rank):
    walls, C = _walls(b, x, y, a, w, d)
    if kind == "saw":
        hh = rng.uniform(7, 10)
        style = ["brick", "concrete", "corr"][k % 3]
        wm = {"brick": M["brick"], "concrete": M["concwall"], "corr": M["corr"][k % len(M["corr"])]}[style]
        hall_walls(walls, hh, wm, M, rng, style, doors=2)
        M["sawend"] = wm
        b.poly(obb(x, y, a, w, d), hh + 0.3, M_roof)         # flat strips under the teeth ends
        saw_roof(b, x, y, a, w, d, hh, M, rng)
    elif kind == "brick":
        hh = rng.uniform(6, 9); wm = M["brick"] if rng.random() < 0.6 else M["brick2"]
        hall_walls(walls, hh, wm, M, rng, "brick", doors=1, coping=False)
        gable_roof(b, x, y, a, w, d, hh, min(w * 0.22, rng.uniform(3, 5)), M, wm)
        if rng.random() < 0.6:   # brick chimney at the back with a steel band and cap
            cx, cy = rot(x, y, a, w / 2 - 2.5, d / 2 + 1.8)
            ch = hh + rng.uniform(10, 16)
            cube(b, cx, cy, 0.0, 2.2, 2.2, ch, a, M["brick2"], top=False)
            cube(b, cx, cy, ch, 2.6, 2.6, 0.5, a, M["coping"], bottom=True)
            cube(b, cx, cy, ch * 0.7, 2.35, 2.35, 0.3, a, M["steel"], bottom=True)
    elif kind == "corr":
        hh = rng.uniform(6, 11); wm = M["corr"][int(rng.integers(len(M["corr"])))]
        hall_walls(walls, hh, wm, M, rng, "corr", doors=1)
        flat_roof(b, x, y, a, w, d, hh + 0.3, M, rng)
        if rng.random() < 0.5:   # lean-to shed on the side, sloped roof with underside
            lx, ly = rot(x, y, a, w / 2 + 3.0, 0)
            lw, ld, lh = 6.0, d * 0.8, hh * 0.55
            if all(dedge(q, POLY["rabotyagi"]) > 5 and river_d(q) > RIVER_W / 2 + 5 for q in obb(lx, ly, a, lw, ld)):
                lws, _ = _walls(b, lx, ly, a, lw, ld)
                for i, wl in enumerate(lws):
                    if i == 3: continue   # against the hall
                    wl.quad(0, wl.L, 0, lh, M["corr"][(k + 1) % len(M["corr"])])
                Q = lambda u, v, z: (*rot(lx, ly, a, u, v), z)
                top = [Q(-lw / 2, -ld / 2 - 0.3, lh + 1.2), Q(lw / 2, -ld / 2 - 0.3, lh), Q(lw / 2, ld / 2 + 0.3, lh), Q(-lw / 2, ld / 2 + 0.3, lh + 1.2)]
                cm = M["corr"][(k + 1) % len(M["corr"])]
                b.face([Q(-lw / 2, -ld / 2, lh), Q(lw / 2, -ld / 2, lh), Q(-lw / 2, -ld / 2, lh + 1.2)], [(0, 0), (lw, 0), (0, 1.2)], cm)
                b.face([Q(-lw / 2, ld / 2, lh + 1.2), Q(lw / 2, ld / 2, lh), Q(-lw / 2, ld / 2, lh)], [(0, 1.2), (lw, 0), (0, 0)], cm)
                b.face(top, [(0, 0), (lw, 0), (lw, ld), (0, ld)], M["roof"])
                b.face([(*q[:2], q[2] - 0.08) for q in top[::-1]], [(0, 0), (lw, 0), (lw, ld), (0, ld)], M["soffit"])
                for i in range(4):
                    q0, q1 = top[i], top[(i + 1) % 4]
                    f = [(*q0[:2], q0[2] - 0.08), (*q1[:2], q1[2] - 0.08), q1, q0]
                    b.face(f, [(0, 0), (1, 0), (1, 0.08), (0, 0.08)], M["steel"])
    else:   # small works office on the main street (facade kit) + a corrugated hall behind
        ow = min(w, rng.uniform(16, 24)); od = min(d, 12); hh = rng.uniform(10, 15)
        ox, oy = rot(x, y, a, rng.uniform(-(w - ow) / 2, (w - ow) / 2), -(d - od) / 2)
        b.box(ox, oy, 0, ow, od, hh, a, M["offices"](), top=M_roof, us=12, vs=12)
        ow_, _ = _walls(b, ox, oy, a, ow, od)
        for i, wl in enumerate(ow_):   # parapet
            if i % 2 == 0: wbox(wl, -0.2, wl.L + 0.2, hh - 0.25, hh + 0.7, -0.25, 0.2, M["coping"], bottom=True)
            else: wbox(wl, 0.25, wl.L - 0.25, hh - 0.25, hh + 0.7, -0.25, 0.2, M["coping"], bottom=True, ends=False)
        cx_off = rng.uniform(-ow / 4, ow / 4)
        cx, cy = rot(ox, oy, a, cx_off, 1.0)                                            # roof plant room
        cube(b, cx, cy, hh, 4.0, 3.0, 2.4, a, M["concwall"], top=False)
        cube(b, cx, cy, hh + 2.4, 4.4, 3.4, 0.2, a, M["coping"], bottom=True)
        for j in range(2):
            vx, vy = rot(cx, cy, a, -(3.2 + j * 1.6) if cx_off > 0 else 3.2 + j * 1.6, 0)
            b.cyl(vx, vy, hh, 0.6, 1.0, M["steel"], segs=8, top_m=M["grate"])
        if rank <= 1: street_ad(b, ox, oy, a, ow, od, hh, 0.6, z_max=12)
        hx, hy = rot(x, y, a, 0, od / 2 + 2)
        bw_, bd_ = w * 0.9, max(6, d - od - 4)
        hws, _ = _walls(b, hx, hy, a, bw_, bd_)
        hall_walls(hws, 7.0, M["corr"][k % len(M["corr"])], M, rng, "corr", doors=1, front_win=False)
        flat_roof(b, hx, hy, a, bw_, bd_, 7.3, M, rng, clutter=False)
        hh = max(hh, 7)
    # yard floodlight in front of every second workshop
    if k % 2 == 0:
        fx, fy = rot(x, y, a, w / 2 + 2, -d / 2 - 1.5)
        mast_light(p, fx, fy, a, 10.0, M)
    return hh


def mast_light(p, x, y, a, h, M):
    bar(p, (x, y, 0.0), (x, y, h), 0.12, M["steel"], segs=6)
    cube(p, x, y, 0.0, 0.5, 0.5, 0.5, a, M["plinth"])
    cube(p, x, y, h, 1.6, 0.25, 0.15, a, M["steel"], bottom=True)
    for du in (-0.5, 0.5):
        hx, hy = rot(x, y, a, du, -0.2)
        cube(p, hx, hy, h - 0.35, 0.55, 0.35, 0.4, a, M["steel"], bottom=True, top=True)
        cube(p, hx, hy, h - 0.42, 0.45, 0.28, 0.07, a, M["sod"], top=False, bottom=True)


def railing(b, pts, z, M, h=1.1):
    """Handrail + knee rail + posts along a polyline at height z."""
    for q0, q1 in zip(pts, pts[1:]):
        bar(b, (*q0, z + h), (*q1, z + h), 0.035, M["yellow"])
        bar(b, (*q0, z + h / 2), (*q1, z + h / 2), 0.025, M["yellow"])
        n = max(1, int(math.dist(q0, q1) / 1.8))
        for t in np.linspace(0, 1, n + 1)[:-1]:
            q = (q0[0] + (q1[0] - q0[0]) * t, q0[1] + (q1[1] - q0[1]) * t)
            bar(b, (*q, z), (*q, z + h), 0.03, M["yellow"])
    bar(b, (*pts[-1], z), (*pts[-1], z + h), 0.03, M["yellow"])


def ladder(b, p0, p1, out, M, cage=False):
    """Vertical ladder from p0 (x,y,z) to p1, 'out' = unit (x,y) away from the wall; optional safety cage."""
    side = (-out[1] * 0.25, out[0] * 0.25)
    for sg in (-1, 1):
        bar(b, (p0[0] + sg * side[0], p0[1] + sg * side[1], p0[2]), (p1[0] + sg * side[0], p1[1] + sg * side[1], p1[2]), 0.03, M["steel"])
    for z in np.arange(p0[2] + 0.3, p1[2], 0.6 if not cage else 1.2):
        bar(b, (p0[0] - side[0], p0[1] - side[1], z), (p0[0] + side[0], p0[1] + side[1], z), 0.02, M["steel"], segs=3)
    if cage:
        cx, cy = p0[0] + out[0] * 0.3, p0[1] + out[1] * 0.3
        ring = [(cx + 1.6 * side[0] * math.cos(t) + 0.4 * out[0] * math.sin(t),
                 cy + 1.6 * side[1] * math.cos(t) + 0.4 * out[1] * math.sin(t)) for t in np.linspace(0, math.pi, 6)]
        for z in np.arange(p0[2] + 2.5, p1[2], 1.5):
            for q0, q1 in zip(ring, ring[1:]):
                bar(b, (*q0, z), (*q1, z), 0.02, M["steel"], segs=3)
        for q in ring[1:-1]:
            bar(b, (*q, p0[2] + 2.5), (*q, p1[2]), 0.015, M["steel"], segs=3)


def tank_farm(b, p, x, y, a, w, d, M, rng):
    n = int(rng.integers(2, 4)); r = min(d / 2 - 1.5, (w / n - 3) / 2); h = rng.uniform(8, 14)
    m = M["tank"] if rng.random() < 0.6 else M["tank2"]
    # bund wall around the farm
    bw, _ = _walls(b, x, y, a, w + 1.0, d + 1.0)
    for i, wl in enumerate(bw):
        if i % 2 == 0: wbox(wl, 0.0, wl.L, 0.0, 1.1, -0.25, 0.0, M["concwall"], back=True)
        else: wbox(wl, 0.25, wl.L - 0.25, 0.0, 1.1, -0.25, 0.0, M["concwall"], back=True, ends=False)
    for k in range(n):
        tx, ty = rot(x, y, a, (k - (n - 1) / 2) * (2 * r + 3), 0)
        b.cyl(tx, ty, 0, r, h, m, segs=16, cap=False)
        b.cyl(tx, ty, h, r + 0.1, 1.2, M["steel"], segs=16, r_top=r * 0.25)
        b.cyl(tx, ty, h - 0.2, r + 0.12, 0.3, M["steel"], segs=16, cap=False)            # top ring
        b.cyl(tx, ty, 0, r + 0.15, 0.5, M["plinth"], segs=16)                            # foundation ring
        out = rot(0, 0, a, 0, -1)
        lp = (tx + out[0] * (r + 0.4), ty + out[1] * (r + 0.4))
        ladder(b, (*lp, 0.5), (*lp, h + 1.2), out, M, cage=True)
        ring = [(tx + (r + 0.2) * math.cos(t), ty + (r + 0.2) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)]
        railing(b, ring, h, M, h=1.0)
    p0 = (*rot(x, y, a, -(n - 1) / 2 * (2 * r + 3), -r - 1.5), 2.5)
    p1 = (*rot(x, y, a, (n - 1) / 2 * (2 * r + 3), -r - 1.5), 2.5)
    bar(p, p0, p1, 0.4, M["pipe"], segs=8)
    for k in range(n):
        tx, ty = rot(x, y, a, (k - (n - 1) / 2) * (2 * r + 3), -r - 1.5)
        bar(p, (tx, ty, 0.0), (tx, ty, 2.1), 0.15, M["steel"])
        b.cyl(tx, ty, 2.1, 0.5, 0.8, M["yellow"], segs=8)                                  # valve wheel housing


def silos(b, p, x, y, a, w, d, M, rng):
    n = int(rng.integers(3, 5)); r = min(d / 2 - 1, (w - 6) / n / 2 - 0.3); h = rng.uniform(18, 26)
    for k in range(n):
        tx, ty = rot(x, y, a, (k - (n - 1) / 2) * (2 * r + 0.6), 0)
        b.cyl(tx, ty, 4, r, h - 4, M["silo"], segs=12, cap=False)
        b.cyl(tx, ty, h, r, 2.5, M["silo"], segs=12, r_top=0.7, cap=True)
        b.cyl(tx, ty, 0, r * 0.45, 4, M["steel"], segs=12, r_top=r, cap=False)           # hopper cone
        for j in range(4):                                                                 # legs
            lx, ly = tx + r * 0.8 * math.cos(j * math.pi / 2 + 0.78), ty + r * 0.8 * math.sin(j * math.pi / 2 + 0.78)
            bar(b, (lx, ly, 0.0), (lx, ly, 4.6), 0.18, M["steel"])
        for zb in (h * 0.4, h * 0.75):                                                     # stiffening bands
            b.cyl(tx, ty, zb, r + 0.06, 0.35, M["steel"], segs=12, cap=False)
    ex, ey = rot(x, y, a, -(n - 1) / 2 * (2 * r + 0.6) - r - 2.2, 0)    # elevator tower + conveyor gallery
    ew, _ = _walls(b, ex, ey, a, 3.8, 3.8)
    for i, wl in enumerate(ew):
        ops = [(1.2, 2.6, z, z + 1.0) for z in np.arange(3.0, h + 4, 4.0)] if i in (0, 2) else []
        fill_wall(wl, 0.0, h + 6, ops, M["corr"][0])
        for o in ops: wl.reveal(*o, 0.12, M["steel"]); glass(wl, *o, 0.12, rng, 0.6)
    cube(b, ex, ey, h + 6, 4.3, 4.3, 0.3, a, M["coping"], bottom=True)
    g0 = rot(ex, ey, a, 1.9, 0); g1 = rot(x, y, a, (n - 1) / 2 * (2 * r + 0.6), 0)
    L = math.dist(g0, g1); ang = math.atan2(g1[1] - g0[1], g1[0] - g0[0])
    gx, gy = (g0[0] + g1[0]) / 2, (g0[1] + g1[1]) / 2
    cube(b, gx, gy, h + 2.6, L, 2.2, 2.2, ang, M["corr"][4], bottom=True)
    out = rot(0, 0, a, 0, -1)
    lp = (ex + out[0] * 2.3, ey + out[1] * 2.3)
    ladder(b, (*lp, 0.0), (*lp, h + 6.3), out, M, cage=True)
    cube(p, *rot(ex, ey, a, 0, -2.0), h + 5, 0.6, 0.2, 0.6, a, M["sod"])


def process_unit(b, p, x, y, a, w, d, M, rng):
    """Open steel frame: columns, grated floors with railings, a stair, vessels,
    pipes, a striped stack and sodium lights."""
    fw, fd, lv = w - 16, d - 4, int(rng.integers(2, 4))
    corners = [(-fw / 2, -fd / 2), (fw / 2, -fd / 2), (fw / 2, fd / 2), (-fw / 2, fd / 2)]
    cols = [(u, v) for u in np.linspace(-fw / 2, fw / 2, 3) for v in (-fd / 2, fd / 2)]
    for u, v in cols:
        cube(b, *rot(x, y, a, u, v), 0.0, 0.4, 0.4, lv * 6 + 1.1, a, M["steel"])
    for k in range(1, lv + 1):
        z = k * 6
        cube(b, x, y, z - 0.3, fw + 0.6, fd + 0.6, 0.3, a, M["grate"], bottom=True)
        pts = [rot(x, y, a, u * (fw + 0.4) / fw, v * (fd + 0.4) / fd) for u, v in corners]
        railing(b, pts + [pts[0]], z, M)
        for j in range(2):
            lx, ly = rot(x, y, a, rng.uniform(-fw / 2, fw / 2), -fd / 2 - 0.35)
            cube(p, lx, ly, z + 1.4, 0.35, 0.2, 0.25, a, M["sod"])
        for j in range(int(rng.integers(1, 3))):   # vessels standing on the floor
            vx, vy = rot(x, y, a, rng.uniform(-fw / 2 + 2, fw / 2 - 2), rng.uniform(-fd / 2 + 2, fd / 2 - 2))
            vr = rng.uniform(0.8, 1.4)
            b.cyl(vx, vy, z, vr, rng.uniform(2.0, 4.5), M["tank"], segs=10)
    # stair flight on the side
    sx0 = rot(x, y, a, -fw / 2 + 1.0, -fd / 2 - 1.2); sx1 = rot(x, y, a, -fw / 2 + 7.0, -fd / 2 - 1.2)
    for sg in (-0.5, 0.5):
        o = rot(0, 0, a, 0, sg)
        bar(b, (sx0[0] + o[0], sx0[1] + o[1], 0.0), (sx1[0] + o[0], sx1[1] + o[1], 6.0), 0.08, M["yellow"])
    for t in np.linspace(0.05, 0.95, 10):
        qx, qy = sx0[0] + (sx1[0] - sx0[0]) * t, sx0[1] + (sx1[1] - sx0[1]) * t
        cube(b, qx, qy, 6.0 * t - 0.04, 0.3, 1.0, 0.05, a, M["grate"], bottom=True)
    # vertical columns (towers) and the stack
    for k in range(int(rng.integers(1, 3))):
        cx, cy = rot(x, y, a, fw / 2 + 3 + k * 4.5, rng.uniform(-2, 2)); hc = rng.uniform(22, 34)
        b.cyl(cx, cy, 0, 1.6, hc, M["tank"], segs=12, cap=False)
        b.cyl(cx, cy, hc, 1.6, 0.8, M["tank"], segs=12, r_top=0.4)
        for zp in np.arange(6.0, hc - 2, 7.0):                                       # platforms
            b.cyl(cx, cy, zp - 0.15, 2.5, 0.15, M["grate"], segs=12)
            disc_down(b, cx, cy, zp - 0.15, 2.5, M["grate"], 12)
        cube(p, cx, cy, hc + 0.8, 0.4, 0.4, 0.4, 0, M["sod"])
        bar(p, (cx + 1.7, cy, 2.0), (cx + 1.7, cy, hc - 1.0), 0.18, M["pipe"], segs=6)
    sx, sy = rot(x, y, a, -fw / 2 - 4, 0); hs = rng.uniform(45, 65)
    b.cyl(sx, sy, 0, 2.4, hs, M["stackwhite"], segs=12, r_top=1.6, top_m=M["steel"])
    for zb in (hs - 6, hs - 18):
        r_ = 2.4 - 0.8 * zb / hs
        b.cyl(sx, sy, zb, r_ + 0.04, 6.0, M["stackred"], segs=12, r_top=r_ - 0.8 * 6 / hs + 0.04, cap=False)
    b.cyl(sx, sy, hs, 1.75, 0.6, M["steel"], segs=12, cap=False)
    cube(p, sx, sy, hs + 0.6, 0.5, 0.5, 0.5, 0, M["avi"])
    # pipe bundle from the frame to the stack
    for j, zz in enumerate((3.0, 3.6)):
        bar(p, (*rot(x, y, a, -fw / 2, j * 0.7 - 0.35), zz), (*rot(sx, sy, a, 2.4, j * 0.7 - 0.35), zz), 0.22, M["pipe"], segs=6)


def container_yard(b, p, x, y, a, w, d, M, rng):
    cw, cl, ch = 2.44, 12.2, 2.6
    rows, cols = max(1, int((d - 6) // (cw + 0.6))), max(1, int((w - 2) // (cl + 0.8)))
    for i in range(rows):
        for j in range(cols):
            cx, cy = rot(x, y, a, (j - (cols - 1) / 2) * (cl + 0.8), (i - (rows - 1) / 2) * (cw + 0.6))
            for lvl in range(int(rng.integers(1, 4))):
                m = M["cont"][int(rng.integers(len(M["cont"])))]
                z0 = lvl * ch
                jitter = rng.uniform(-0.12, 0.12)
                px_, py_ = rot(cx, cy, a, jitter, 0)
                cube(b, px_, py_, z0 + 0.01, cl, cw, ch - 0.02, a, m, top=True)
                # door end: frame + lock bars, slightly proud
                ew = kit.Wall(b, rot(px_, py_, a, cl / 2, -cw / 2), rot(px_, py_, a, cl / 2, cw / 2), 0.0)
                wbox(ew, 0.0, cw, z0 + 0.01, z0 + 0.15, 0.0, 0.06, M["steel"], ends=False)
                wbox(ew, 0.0, cw, z0 + ch - 0.17, z0 + ch - 0.03, 0.0, 0.06, M["steel"], ends=False)
                for e in (0.45, 0.95, 1.5, 2.0):
                    bar(b, ew.P(e, z0 + 0.2, 0.05), ew.P(e, z0 + ch - 0.2, 0.05), 0.025, M["steel"], segs=3)
    gw = rows * (cw + 0.6) + 6; gx_ = (cols - 1) / 2 * (cl + 0.8) * rng.uniform(-0.6, 0.6)
    for sv in (-1, 1):   # A-frame legs on rail bogies
        for su in (-1, 1):
            b0 = rot(x, y, a, gx_ + su * 3.0, sv * gw / 2); t0 = rot(x, y, a, gx_ + su * 0.6, sv * gw / 2)
            bar(b, (*b0, 1.0), (*t0, 14.0), 0.45, M["yellow"], segs=4)
        cube(b, *rot(x, y, a, gx_, sv * gw / 2), 0.0, 7.4, 1.4, 1.0, a, M["yellow"])
        bar(b, (*rot(x, y, a, gx_ - 2.6, sv * gw / 2), 6.0), (*rot(x, y, a, gx_ + 2.6, sv * gw / 2), 6.0), 0.2, M["yellow"], segs=4)
    for su in (-0.6, 0.6):   # twin girders
        cube(b, *rot(x, y, a, gx_ + su, 0), 14.0, 0.7, gw + 3, 1.4, a, M["yellow"], bottom=True)
    tx, ty = rot(x, y, a, gx_, rng.uniform(-gw / 4, gw / 4))   # trolley + cab + hoist ropes
    cube(b, tx, ty, 15.4, 2.6, 3.0, 1.2, a, M["yellow"])
    cube(b, *rot(tx, ty, a, 0, 1.0), 11.6, 1.6, 1.8, 2.2, a, M["steel"], bottom=True)
    for e in (-0.5, 0.5):
        bar(b, (*rot(tx, ty, a, e, 0), 15.4), (*rot(tx, ty, a, e, 0), 8.6), 0.025, M["steel"], segs=3)
    cube(b, tx, ty, 8.2, 12.2, 2.4, 0.4, a, M["yellow"], bottom=True)            # spreader
    cube(p, *rot(x, y, a, gx_, -gw / 2 - 1.2), 15.6, 0.8, 0.3, 0.4, a, M["sod"])
    for sv in (-1, 1):   # crane rails
        q0, q1 = rot(x, y, a, -w / 2 + 1, sv * gw / 2), rot(x, y, a, w / 2 - 1, sv * gw / 2)
        cube(p, (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2, 0.0, w - 2, 0.6, 0.18, a, M["concwall"])


def tower_crane(b, p, x, y, a, M, rng):
    """Lattice tower crane over an unfinished concrete frame."""
    hgt = rng.uniform(38, 48); jl = rng.uniform(30, 40); s = 1.0
    cube(b, x, y, 0.0, 4.0, 4.0, 1.2, a, M["concwall"])
    C = [rot(x, y, a, u, v) for u, v in ((-s, -s), (s, -s), (s, s), (-s, s))]
    for q in C:
        bar(b, (*q, 1.2), (*q, hgt), 0.09, M["yellow"])
    for z in np.arange(1.2, hgt - 0.1, 2.5):
        for i in range(4):
            q0, q1 = C[i], C[(i + 1) % 4]
            bar(b, (*q0, z), (*q1, z + 2.5), 0.04, M["yellow"], segs=3)
            if int(z) % 5 < 2: bar(b, (*q0, z), (*q1, z), 0.04, M["yellow"], segs=3)
    # slewing unit, cab, jib and counter jib (triangular lattice)
    cube(b, x, y, hgt, 2.4, 2.4, 1.2, a, M["yellow"], bottom=True)
    cube(b, *rot(x, y, a, 1.6, -1.6), hgt - 0.4, 1.8, 1.8, 2.0, a, M["steel"], bottom=True)
    for (u0, u1) in ((1.2, jl), (-1.2, -12.0)):
        A0 = [rot(x, y, a, u0, v) for v in (-0.7, 0.7)]; A1 = [rot(x, y, a, u1, v) for v in (-0.7, 0.7)]
        top0, top1 = rot(x, y, a, u0, 0), rot(x, y, a, u1, 0)
        for q0, q1 in zip(A0, A1):
            bar(b, (*q0, hgt + 1.2), (*q1, hgt + 1.2), 0.07, M["yellow"])
        bar(b, (*top0, hgt + 2.6), (*top1, hgt + 2.6), 0.07, M["yellow"])
        n = int(abs(u1 - u0) / 2.0)
        for k in range(n):
            t0, t1 = k / n, (k + 1) / n
            m0 = rot(x, y, a, u0 + (u1 - u0) * t0, 0); m1 = rot(x, y, a, u0 + (u1 - u0) * t1, 0)
            for v in (-0.7, 0.7):
                bq = rot(x, y, a, u0 + (u1 - u0) * t1, v)
                bar(b, (*m0, hgt + 2.6), (*bq, hgt + 1.2), 0.035, M["yellow"], segs=3)
    cube(b, *rot(x, y, a, -10.5, 0), hgt - 0.8, 2.6, 2.2, 2.0, a, M["concwall"], bottom=True)   # counterweight
    cube(b, x, y, hgt + 1.2, 0.8, 0.8, 6.0, a, M["yellow"])                                      # A-frame top
    for u in (jl * 0.7, -11.0):
        bar(b, (x, y, hgt + 7.2), (*rot(x, y, a, u, 0), hgt + 2.6), 0.03, M["steel"], segs=3)
    hx, hy = rot(x, y, a, jl - 12, 0)
    cube(b, hx, hy, hgt + 0.7, 1.2, 1.4, 0.5, a, M["yellow"], bottom=True)
    bar(p, (hx, hy, hgt + 0.7), (hx, hy, 6), 0.05, M["steel"], segs=3)
    cube(p, hx, hy, 5.4, 0.6, 0.6, 0.6, a, M["yellow"], bottom=True)
    cube(p, *rot(x, y, a, jl, 0), hgt + 1.2, 0.5, 0.5, 0.5, 0, M["avi"])
    # unfinished frame: slab + columns + a second slab
    fx, fy = rot(x, y, a, 0, 9)
    for k, z in enumerate((0.0, 4.0)):
        cube(b, fx, fy, z, 18, 12, 0.35, a, M["concwall"], bottom=(k > 0))
    for u in (-8.5, -3, 3, 8.5):
        for v in (-5.5, 0, 5.5):
            cube(b, *rot(fx, fy, a, u, v), 0.35, 0.45, 0.45, 3.65, a, M["concwall"], top=False)
            cube(b, *rot(fx, fy, a, u, v), 4.35, 0.45, 0.45, rng.uniform(0.6, 2.4), a, M["concwall"])
    for k in range(4):   # rebar sticking out
        rx, ry = rot(fx, fy, a, rng.uniform(-8, 8), 5.5)
        bar(p, (rx, ry, 4.35), (rx, ry, 5.8), 0.02, M["rust"], segs=3)


def wagon(b, x, y, ang, kind, M, rng):
    """Freight wagon standing on the rails (rail top 0.64): bogies with wheels, frame, body."""
    L, Wd, Z = 13.5, 2.9, 0.5
    t, n = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))
    for su in (-4.8, 4.8):
        bx, by = rot(x, y, ang, su, 0)
        cube(b, bx, by, 0.75 + Z, 2.4, 2.2, 0.35, ang, M["steel"], bottom=True)
        for e in (-0.9, 0.9):
            for sv in (-0.72, 0.72):
                wx, wy = rot(bx, by, ang, e, sv)
                o0 = (wx - n[0] * 0.07, wy - n[1] * 0.07); o1 = (wx + n[0] * 0.07, wy + n[1] * 0.07)
                bar(b, (*o0, 0.6 + Z), (*o1, 0.6 + Z), 0.45, M["steel"], segs=8)
                for (cx, cy), sg in ((o0, -1), (o1, 1)):
                    ring = [(cx + 0.45 * math.cos(th) * t[0], cy + 0.45 * math.cos(th) * t[1], 0.6 + Z + 0.45 * math.sin(th))
                            for th in np.linspace(0, 2 * math.pi, 9)[:-1]]
                    b.face(ring[::-1] if sg > 0 else ring, [(0, 0)] * 8, M["steel"])
    cube(b, x, y, 1.1 + Z, L, Wd - 0.2, 0.3, ang, M["steel"], bottom=True)                # frame
    for su in (-L / 2 - 0.3, L / 2 + 0.3):                                                 # couplers
        cube(b, *rot(x, y, ang, su, 0), 1.15 + Z, 0.6, 0.3, 0.2, ang, M["steel"], bottom=True)
    if kind == "tank":
        bx, by = rot(x, y, ang, -L / 2 + 0.4, 0)
        ex, ey = rot(x, y, ang, L / 2 - 0.4, 0)
        bar(b, (bx, by, 2.8 + Z), (ex, ey, 2.8 + Z), 1.4, M["tank2"], segs=12)
        for q in ((bx, by), (ex, ey)):
            disc = [(q[0] + n[0] * 1.4 * math.cos(th), q[1] + n[1] * 1.4 * math.cos(th), 2.8 + Z + 1.4 * math.sin(th))
                    for th in np.linspace(0, 2 * math.pi, 13)[:-1]]
            b.face(disc if q == (ex, ey) else disc[::-1], [(0, 0)] * 12, M["tank2"])
        b.cyl(x, y, 4.1 + Z, 0.45, 0.4, M["steel"], segs=8)                                 # dome
        return
    m = M["corr"][1] if kind == "box" else M["cont"][0]
    hb = 2.9 if kind == "box" else 1.6
    cube(b, x, y, 1.4 + Z, L, Wd, hb, ang, m, top=(kind == "box"), top_m=M["roof"] if kind == "box" else None)
    if kind != "box":   # open gondola: coal load just below the rim
        cube(b, x, y, 1.45 + Z, L - 0.2, Wd - 0.2, hb - 0.1, ang, M["coal"], sides=())
        return
    ws, _ = _walls(b, x, y, ang, L, Wd)
    for wl in (ws[0], ws[2]):
        wbox(wl, L / 2 - 1.6, L / 2 + 1.6, 1.5 + Z, 4.1 + Z, 0.0, 0.06, M["steel"])            # sliding door
        for e in np.arange(1.0, L, 1.5):
            if abs(e - L / 2) < 1.8: continue
            wbox(wl, e - 0.05, e + 0.05, 1.4 + Z, 4.3 + Z, 0.0, 0.07, M["steel"], top=False)   # ribs


def wheel(b, x, y, z, r, ang, w, m):
    """Wheel / drum: axle across `ang` (local y), width w, with both caps."""
    t, n = (math.cos(ang), math.sin(ang)), (-math.sin(ang), math.cos(ang))
    o0 = (x - n[0] * w / 2, y - n[1] * w / 2); o1 = (x + n[0] * w / 2, y + n[1] * w / 2)
    bar(b, (*o0, z), (*o1, z), r, m, segs=10)
    for (cx, cy), sg in ((o0, -1), (o1, 1)):
        ring = [(cx + r * math.cos(th) * t[0], cy + r * math.cos(th) * t[1], z + r * math.sin(th)) for th in np.linspace(0, 2 * math.pi, 11)[:-1]]
        b.face(ring[::-1] if sg > 0 else ring, [(0, 0)] * 10, m)


def clutter(b, p, kind, x, y, a, M, rng):
    if kind == "lorry":      # cab with windscreen, chassis, wheels, box trailer
        cx, cy = rot(x, y, a, -5.2, 0)
        cube(b, cx, cy, 1.0, 2.4, 2.5, 2.0, a, M["cab"][int(rng.integers(len(M["cab"])))], bottom=True)
        cw_ = kit.Wall(b, rot(cx, cy, a, -1.2, 1.25), rot(cx, cy, a, -1.2, -1.25), 0.0)
        cw_.quad(0.25, 2.25, 2.0, 2.85, kit.glass_mat(), depth=0.02, col=(0.5, 0.0, 0.0, 1.0), uv01=True)
        cube(b, cx, cy, 3.0, 2.2, 2.3, 0.5, a, M["cab"][0], bottom=False)
        cube(b, x, y, 0.75, 12.0, 1.0, 0.35, a, M["steel"], bottom=True)
        tx, ty = rot(x, y, a, 1.3, 0)
        cube(b, tx, ty, 1.15, 9.0, 2.5, 2.8, a, M["corr"][int(rng.integers(len(M["corr"])))], top_m=M["roof"], bottom=True)
        for du in (-5.0, 0.8, 4.2):
            for dv in (-1.0, 1.0):
                wheel(b, *rot(x, y, a, du, dv), 0.5, 0.5, a, 0.35, M["tyre"])
        return
    if kind == "pallets":
        for i in range(int(rng.integers(2, 5))):
            px_, py_ = rot(x, y, a, -1.6 + (i % 3) * 1.6, -0.6 + (i // 3) * 1.3)
            n = int(rng.integers(2, 8))
            for k in range(n):
                cube(p, px_, py_, k * 0.16, 1.2, 1.0, 0.1, a, M["pallet"], bottom=(k > 0))
                cube(p, px_, py_, k * 0.16 + 0.1, 1.1, 0.9, 0.06, a, M["pallet"], top=False)
        return
    if kind == "drums":
        for i in range(int(rng.integers(1, 4))):
            dx, dy = rot(x, y, a, -1.6 + i * 1.6, 0)
            r = rng.uniform(0.6, 1.0)
            wheel(p, dx, dy, r, r, a, 0.1, M["pallet"])
            for sg in (-0.45, 0.45):
                wheel(p, *rot(dx, dy, a, 0, sg), r, r, a, 0.08, M["pallet"])
            wheel(p, dx, dy, r, r * 0.65, a, 0.82, M["cable"])
        return
    if kind == "heap":
        m = M_roof if rng.random() < 0.6 else M["coalheap"]
        p.cyl(x, y, 0.0, 4.2, 2.6, m, segs=9, r_top=0.6, phase=rng.uniform(0, 6))
        return
    # skip container: tapered steel box, open top with rubble just below the rim
    Q = lambda u, v, z: (*rot(x, y, a, u, v), z)
    lo = [(-1.6, -1.1), (1.6, -1.1), (1.6, 1.1), (-1.6, 1.1)]; hi = [(-2.2, -1.2), (2.2, -1.2), (2.2, 1.2), (-2.2, 1.2)]
    for i in range(4):
        j = (i + 1) % 4
        b.face([Q(*lo[i], 0.1), Q(*lo[j], 0.1), Q(*hi[j], 1.6), Q(*hi[i], 1.6)], [(0, 0)] * 4, M["skip"])
    b.face([Q(*q, 1.45) for q in hi], [(0, 0)] * 4, M_roof)


def build():
    name = "rabotyagi"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    P = POLY[name]
    # --- old materials: kept so core.R is consumed exactly as before (street blocks stay) ---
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
    yellow = mat("RB_CraneYellow", plain("tx_rb_crane", (206, 164, 40), 12, "h", step=4, line_c=(60, 50, 30)), rough=0.5, metal=0.3)
    cont = [mat(f"RB_Container{i}", plain(f"tx_rb_cont{i}", col, 10, "v", step=2))
            for i, col in enumerate([(150, 60, 50), (50, 90, 130), (70, 110, 80), (170, 130, 60)])]
    yard = mat("RB_Yard", plain("tx_rb_yard", (84, 84, 88), 12, "hv", step=16, line_c=(70, 70, 74),
                                 speck=((100, 92, 70), 0.02)))
    sod = mat("RB_Sodium", color=SOD, emit_color=SOD, emit=3.0)
    rt = np.zeros((16, 16, 3)); rt[:] = (70, 64, 58); rt += (R.random((16, 16, 1)) - 0.5) * 22
    offices = Picker(pool("RB_Office", [((150, 146, 136), (40, 46, 54), dict(band=(110, 106, 100))),
                                        ((120, 124, 128), (36, 40, 50)), ((170, 150, 120), (44, 44, 50))]))
    # --- new materials: kit walls + plain colours that city_look.gd maps to PBR scans ---
    M = dict(
        brick=kit.wall_mat(kit.Spec(wall=(150, 84, 62), wall_set="brick")),
        brick2=kit.wall_mat(kit.Spec(wall=(110, 70, 58), wall_set="brick")),
        concwall=kit.wall_mat(kit.Spec(wall=(146, 142, 134), wall_set="concrete_wall")),
        trim=kit.trim_mat((120, 116, 110)), coping=kit.trim_mat((132, 128, 122)), plinth=kit.trim_mat((92, 90, 88)),
        corr=corr, roof=roof, shutter=shutter, tank=tank, tank2=tank2, silo=silo, yellow=yellow, cont=cont,
        steel=tex_mat("RB_SteelMetal", (64, 66, 70), rough=0.5, metal=0.6),
        rust=tex_mat("RB_RustMetal", (110, 70, 50), rough=0.8, metal=0.3),
        pipe=tex_mat("RB_PipeMetal", (150, 148, 140), rough=0.45, metal=0.5),
        grate=tex_mat("RB_GrateMetal", (80, 80, 84), rough=0.6, metal=0.5),
        soffit=tex_mat("RB_SoffitMetal", (70, 70, 74), rough=0.6, metal=0.3),
        sleeper=tex_mat("RB_SleeperWood", (78, 62, 50)),
        coal=flat_mat("RB_CoalLoad", (30, 30, 32), rough=0.9),
        stackwhite=tex_mat("RB_StackPaintMetalWhite", (216, 214, 210), rough=0.6, metal=0.2),
        stackred=tex_mat("RB_StackPaintMetalRed", (180, 52, 52), rough=0.6, metal=0.2),
        northlight=flat_mat("RB_NorthLight", (230, 170, 100), emit=1.1, rough=0.2),
        sod=sod, avi=flat_mat("RB_AviationLight", (255, 60, 50), emit=4.0),
        offices=offices,
        cab=[tex_mat("RB_CabPaintMetal%d" % i, c_, rough=0.4, metal=0.5) for i, c_ in enumerate([(170, 60, 50), (60, 90, 140), (200, 200, 196)])],
        tyre=flat_mat("RB_Tyre", (26, 26, 28), rough=0.9),
        pallet=tex_mat("RB_PalletWood", (150, 120, 84)),
        cable=flat_mat("RB_CableBlack", (30, 30, 34), rough=0.6),
        coalheap=flat_mat("RB_CoalHeap", (34, 34, 36), rough=0.95),
        skip=tex_mat("RB_SkipPaintMetal", (196, 150, 40), rough=0.6, metal=0.4),
    )
    M["sawend"] = M["concwall"]

    bridge = W(1180, 1043)
    blocks, _ = lay_out(name, dict(block=6000, widths=[16, 12, 10], jitter=0.3, width=(20, 40), depth=(14, 26),
                                   gap=(6, 14), setback=4), Excl([(*bridge, 22)]))
    # yards: concrete slabs on the blocks (sidewalk layer) with real curbs, cut back from the river
    for blk in blocks:
        curb_poly(p, [q for q, _ in blk], 0.15, yard, M["plinth"])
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
        hall(b, p, x, y, a, w, d, kind, k, M, rng_for(x, y, k), rank)

    # --- yards: tanks, silos, process units, containers + gantry, tower crane -------------
    SIZE = {"tanks": (30, 15), "silos": (28, 9), "process": (30, 13), "containers": (42, 14), "crane": (20, 24)}
    order = ["containers", "process", "tanks", "crane", "process", "silos", "tanks", "containers", "process", "tanks",
             "silos", "containers", "tanks", "process", "containers", "silos", "tanks", "process", "crane", "containers",
             "tanks", "silos", "process", "containers"]
    areas = np.array([abs(parea(blk)) for blk in blocks]); areas /= areas.sum()
    for kind in order:
        if _tris(b, p) > BUDGET * 0.8: break
        for _ in range(500):
            blk = blocks[int(R.choice(len(blocks), p=areas))]; pts = [q for q, _ in blk]
            xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
            x, y = R.uniform(min(xs), max(xs)), R.uniform(min(ys), max(ys))
            if not pip((x, y), pts): continue
            w, d = (v_ * R.uniform(0.85, 1.15) for v_ in SIZE[kind])
            angs = [math.atan2(pts[(i + 1) % len(pts)][1] - pts[i][1], pts[(i + 1) % len(pts)][0] - pts[i][0]) + k_ * math.pi / 2
                    for i in range(len(pts)) for k_ in (0, 1)]
            a = next((a_ for a_ in angs if free(x, y, a_, w, d, pts, 1.5, 2.0)), None)
            if a is None: continue
            placed.append(obb(x, y, a, w, d))
            rng = rng_for(x, y, 7)
            if kind == "tanks": tank_farm(b, p, x, y, a, w, d, M, rng)
            elif kind == "silos": silos(b, p, x, y, a, w, d, M, rng)
            elif kind == "process": process_unit(b, p, x, y, a, w, d, M, rng)
            elif kind == "containers": container_yard(b, p, x, y, a, w, d, M, rng)
            else: tower_crane(b, p, x, y, a, M, rng)
            break

    # --- yard clutter: lorries, pallets, cable drums, heaps, skips, gate booths -----------------
    G = rng_for(55, 55)
    for bi, blk in enumerate(blocks):
        pts = [q for q, _ in blk]
        xs = [q[0] for q in pts]; ys = [q[1] for q in pts]
        n_ok = 0
        for _ in range(int(abs(parea(blk)) / 40)):
            if n_ok >= 10: break
            x, y = G.uniform(min(xs), max(xs)), G.uniform(min(ys), max(ys))
            if not pip((x, y), pts): continue
            kind = ["lorry", "pallets", "drums", "heap", "skip", "pallets", "lorry", "heap"][int(G.integers(8))]
            w, d = {"lorry": (13, 3.2), "pallets": (5, 3), "drums": (5, 2.4), "heap": (9, 9), "skip": (4.5, 2.4)}[kind]
            e0 = math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]) + G.integers(4) * math.pi / 2
            if not free(x, y, e0, w, d, pts, 2.0, 2.0): continue
            placed.append(obb(x, y, e0, w, d)); n_ok += 1
            clutter(b, p, kind, x, y, e0, M, G)

    # --- pipe racks: link neighbouring yard items along the block (T-posts + pipes) ------------
    cents = [((fp[0][0] + fp[2][0]) / 2, (fp[0][1] + fp[2][1]) / 2) for fp in placed]
    links = 0
    for i in range(len(cents)):
        j = min((k for k in range(len(cents)) if k != i), key=lambda k: math.dist(cents[i], cents[k]), default=None)
        if j is None or j < i or links >= 8: continue
        A_, B_ = cents[i], cents[j]; Ld = math.dist(A_, B_)
        if Ld > 90 or river_d(((A_[0] + B_[0]) / 2, (A_[1] + B_[1]) / 2)) < clear: continue
        if any(river_d((A_[0] + (B_[0] - A_[0]) * t, A_[1] + (B_[1] - A_[1]) * t)) < clear for t in np.linspace(0, 1, 8)): continue
        links += 1; ang = math.atan2(B_[1] - A_[1], B_[0] - A_[0])
        for t in np.arange(0, 1.0001, 1 / max(1, int(Ld // 10))):
            px_, py_ = A_[0] + (B_[0] - A_[0]) * t, A_[1] + (B_[1] - A_[1]) * t
            cube(p, px_, py_, 0.0, 0.35, 0.35, 7.0, ang, M["steel"], top=False)
            cube(p, px_, py_, 7.0, 0.3, 2.6, 0.3, ang, M["steel"], bottom=True)
        for e, r_, m_ in ((-0.8, 0.45, M["pipe"]), (0.0, 0.3, M["steel"]), (0.8, 0.22, M["rust"])):
            bar(p, (*rot(*A_, ang, 0, e), 7.3 + r_), (*rot(*B_, ang, 0, e), 7.3 + r_), r_, m_, segs=8)

    # --- rail spur down the longest main street: ballast, sleepers, rails, wagons ----------------
    best = None
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank == 1 and (best is None or math.dist(A, B) > math.dist(*best)): best = (A, B)
    if best:
        A, B = best; L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux
        A, B = (A[0] - nx * 8, A[1] - ny * 8), (B[0] - nx * 8, B[1] - ny * 8)   # street centre (rank 1 = 16 m)
        ang = math.atan2(uy, ux)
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
            cx_, cy_ = A[0] + ux * (t0 + t1) / 2, A[1] + uy * (t0 + t1) / 2
            # ballast bed (gravel scan via RoofFlat) with sloped shoulders
            Q = lambda t, s_, z: (A[0] + ux * t + nx * s_, A[1] + uy * t + ny * s_, z)
            p.face([Q(t0, -1.6, 0.32), Q(t1, -1.6, 0.32), Q(t1, 1.6, 0.32), Q(t0, 1.6, 0.32)], [(0, 0)] * 4, M_roof)
            for e, sg in ((t0, 1), (t1, -1)):   # end caps
                f = [Q(e, -2.4, -0.05), Q(e, 2.4, -0.05), Q(e, 1.6, 0.32), Q(e, -1.6, 0.32)]
                p.face(f if sg > 0 else f[::-1], [(0, 0)] * 4, M_roof)
            for sg in (-1, 1):
                f = [Q(t0, sg * 2.4, -0.05), Q(t1, sg * 2.4, -0.05), Q(t1, sg * 1.6, 0.32), Q(t0, sg * 1.6, 0.32)]
                p.face(f if sg < 0 else f[::-1], [(0, 0)] * 4, M_roof)
            for t in np.arange(t0 + 0.4, t1, 0.65):
                sx, sy = A[0] + ux * t, A[1] + uy * t
                cube(p, sx, sy, 0.32, 0.25, 2.5, 0.16, ang, M["sleeper"])
            for s_ in (-0.75, 0.75):
                rx, ry = cx_ + nx * s_, cy_ + ny * s_
                cube(p, rx, ry, 0.48, t1 - t0, 0.08, 0.16, ang, M["steel"])
            for e in (t0, t1):   # buffer stops
                bx, by = A[0] + ux * e, A[1] + uy * e
                cube(p, bx, by, 0.32, 0.6, 2.6, 1.1, ang, M["stackred"])
            if t1 - t0 > 50:
                for k in range(int(R.integers(2, 4))):
                    tw = t0 + 10 + k * 15.5
                    if tw + 8 > t1: break
                    wagon(b, A[0] + ux * tw, A[1] + uy * tw, ang, ["tank", "box", "gondola"][k % 3], M, rng_for(tw, k))

    # --- concrete panel fences along side streets and the district edge (gaps at the river) -----
    fence = tex_mat("RB_FencePanelConcrete", (138, 134, 126))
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
            ang = math.atan2(uy, ux)
            for run in runs:
                if run[-1] - run[0] < 8: continue
                tm = (run[0] + run[-1]) / 2; ln = run[-1] - run[0]
                segs_ = [(run[0], tm - 4), (tm + 4, run[-1])] if ln > 30 and R.random() < 0.6 else [(run[0], run[-1])]
                for f0, f1 in segs_:
                    n = max(1, int(round((f1 - f0) / 4.0))); pl = (f1 - f0) / n
                    for j in range(n + 1):   # posts
                        t = f0 + j * pl
                        cube(p, A[0] + ux * t + nx * 1.5, A[1] + uy * t + ny * 1.5, 0.15, 0.3, 0.3, 2.65, ang, fence)
                    for j in range(n):       # panels with a ribbed top rail
                        t = f0 + (j + 0.5) * pl
                        fx, fy = A[0] + ux * t + nx * 1.5, A[1] + uy * t + ny * 1.5
                        cube(p, fx, fy, 0.15, pl - 0.3, 0.12, 2.3, ang, fence, sides=(0, 2))
                        cube(p, fx, fy, 2.3, pl - 0.3, 0.2, 0.2, ang, fence, sides=(0, 2), bottom=True)
                    if len(segs_) == 2 and f1 < tm:   # gate leaves at the gap: steel frame
                        for gx in (tm - 4, tm + 4):
                            cube(p, A[0] + ux * gx + nx * 1.5, A[1] + uy * gx + ny * 1.5, 0.15, 0.5, 0.5, 2.9, ang, M["yellow"])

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
                a = math.atan2(uy, ux) - math.pi / 2
                bar(p, (lx, ly, 0.0), (lx, ly, 7.5), 0.1, M["steel"], segs=6)
                hx, hy = rot(lx, ly, a, 1.4, 0)
                bar(p, (lx, ly, 7.2), (hx, hy, 7.5), 0.06, M["steel"])
                cube(p, hx, hy, 7.4, 0.8, 0.36, 0.22, a, M["steel"], bottom=True)
                cube(p, hx, hy, 7.32, 0.6, 0.26, 0.08, a, sod, top=False, bottom=True)
    b.finish(c); p.finish(c)
