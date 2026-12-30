"""District: bullshit. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import zlib
import numpy as np
from city.core import *
from city import kit

# =====================================================================================
# BULLSHIT: ghetto microrayon (pear 2026-12-20: solid, detailed, Deadlock-like).
# One 9-storey precast panel slab type repeated in rows (identical buildings are the
# point here), built from real geometry: punched windows on the panel grid, a
# stairwell per 12 m section with staggered landing windows, an entrance with
# steps, door, canopy and lamp on the courtyard side, balconies (open concrete,
# metal railing or glazed by the residents) on the back, floor joints, a chunky
# parapet and roof clutter (lift housings, vent stacks, antennas). Courtyards get
# paths, benches, bins, drying poles and a playground around the block boys' spot.
# Garage rows, and the power plant (chimneys with galleries + boiler house).
# Layout randomness still comes from core.R in the old order, so slabs and the
# gameplay spot stay where they were; all new detail uses its own generator.
# =====================================================================================
FLOORS, FL, SEC, DEPTH = 9, 2.8, 12.0, 12.0
H = FLOORS * FL
SPOT = (-346.5, 149.4)     # block boys spot (Godot -346.5, 0, -149.4), stays open
BAY, STAIR = 2.55, 1.8     # section = 2 bays | stairwell | 2 bays = 12 m


# --- small shared helpers (also used by rabotyagi.py / nature.py) ----------------------
def tex_mat(name, col, rough=0.8, metal=0.0):
    """Plain colour as a tiny texture, so scripts/city/city_look.gd swaps in the
    PBR scan its name maps to (GENERIC: Metal, Wood, Corr, Brick, ...), tinted."""
    if name in MATS:
        return MATS[name]
    return mat(name, to_image("tx_" + name, u8(np.full((4, 4, 3), col, float))), rough=rough, metal=metal)


def flat_mat(name, col, emit=0.0, rough=0.7):
    """Plain colour without a scan (cloth, lamps, paint)."""
    return mat(name, color=col, emit_color=col if emit else None, emit=emit, rough=rough)


def rng_for(*key):
    return np.random.default_rng(zlib.crc32(",".join("%.2f" % float(k) for k in key).encode()))


def wbox(w, s0, s1, z0, z1, d0, d1, m, top=True, bottom=False, ends=True, back=False, front=True):
    """Box in a kit.Wall frame: s along the wall, z up, d outward from the wall face."""
    P = w.P; b = w.b
    if front:
        b.face([P(s0, z0, d1), P(s1, z0, d1), P(s1, z1, d1), P(s0, z1, d1)], [(s0, z0), (s1, z0), (s1, z1), (s0, z1)], m)
    if back:
        b.face([P(s1, z0, d0), P(s0, z0, d0), P(s0, z1, d0), P(s1, z1, d0)], [(s1, z0), (s0, z0), (s0, z1), (s1, z1)], m)
    if top:
        b.face([P(s0, z1, d1), P(s1, z1, d1), P(s1, z1, d0), P(s0, z1, d0)], [(s0, d1), (s1, d1), (s1, d0), (s0, d0)], m)
    if bottom:
        b.face([P(s0, z0, d0), P(s1, z0, d0), P(s1, z0, d1), P(s0, z0, d1)], [(s0, d0), (s1, d0), (s1, d1), (s0, d1)], m)
    if ends:
        b.face([P(s0, z0, d0), P(s0, z0, d1), P(s0, z1, d1), P(s0, z1, d0)], [(d0, z0), (d1, z0), (d1, z1), (d0, z1)], m)
        b.face([P(s1, z0, d1), P(s1, z0, d0), P(s1, z1, d0), P(s1, z1, d1)], [(d1, z0), (d0, z0), (d0, z1), (d1, z1)], m)


def cube(b, x, y, z0, w, d, h, a, m, top=True, bottom=False, top_m=None, sides=(0, 1, 2, 3)):
    """Closed rotated box (UVs in metres); bottom only where it is seen from below."""
    loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    B = [rot(x, y, a, u, v) for u, v in loc]
    s = 0.0
    for i in sides:
        j = (i + 1) % 4; L = math.dist(B[i], B[j])
        b.face([(*B[i], z0), (*B[j], z0), (*B[j], z0 + h), (*B[i], z0 + h)], [(s, z0), (s + L, z0), (s + L, z0 + h), (s, z0 + h)], m)
        s += L
    if top:
        b.face([(*q, z0 + h) for q in B], [(q[0], q[1]) for q in B], top_m or m)
    if bottom:
        b.face([(*q, z0) for q in B[::-1]], [(q[0], q[1]) for q in B[::-1]], top_m or m)


def bar(b, p0, p1, r, m, segs=4):
    """Thin square/round bar between two points (railings, posts, pipes)."""
    b.tube(p0, p1, r, m, segs=segs)


def fill_wall(w, z0, z1, ops, wm):
    """Wall face 0..L x z0..z1 with rectangular holes ops = [(s0, s1, a0, a1), ...]
    (holes must not overlap). Column by column, so nothing overlaps or z-fights."""
    edges = sorted({0.0, w.L, *[min(max(v, 0.0), w.L) for o in ops for v in o[:2]]})
    for e0, e1 in zip(edges, edges[1:]):
        if e1 - e0 < 1e-4:
            continue
        mid = (e0 + e1) / 2
        z = z0
        for a0, a1 in sorted((o[2], o[3]) for o in ops if o[0] < mid < o[1]):
            if a0 > z + 1e-4:
                w.quad(e0, e1, z, a0, wm)
            z = max(z, a1)
        if z1 > z + 1e-4:
            w.quad(e0, e1, z, z1, wm)


def glass(w, s0, s1, a0, a1, depth, rng, lit=0.3, gm=None):
    w.quad(s0, s1, a0, a1, gm or kit.glass_mat(), depth=-depth,
           col=(float(rng.random()), 1.0 if rng.random() < lit else 0.0, float(rng.random()), 1.0), uv01=True)


def window(w, s0, s1, a0, a1, depth, rm, tm, rng, lit=0.3, sill=True, frame_m=None):
    """Punched window: reveal, glass at the back, a mullion and a projecting sill."""
    w.reveal(s0, s1, a0, a1, depth, rm)
    glass(w, s0, s1, a0, a1, depth, rng, lit)
    if frame_m is not None and s1 - s0 > 1.0:     # centre mullion + transom, slightly proud of the glass
        sm = (s0 + s1) / 2
        wbox(w, sm - 0.04, sm + 0.04, a0, a1, -depth, -depth + 0.06, frame_m, top=False, ends=True)
        zt = a1 - (a1 - a0) * 0.28
        wbox(w, s0, s1, zt - 0.03, zt + 0.03, -depth, -depth + 0.05, frame_m, ends=False)
    if sill:
        w.ledge(s0 - 0.08, s1 + 0.08, a0 - 0.07, 0.07, 0.1, tm)


def drainpipe(b, x, y, z1, m, z0=0.0):
    b.cyl(x, y, z0, 0.09, z1 - z0, m, segs=6, cap=False)
    b.cyl(x, y, z1 - 0.35, 0.16, 0.35, m, segs=6)          # hopper


def disc_down(b, x, y, z, r, m, segs=12):
    """Downward-facing disc (underside of platforms and roofs seen from below)."""
    pts = [(x + r * math.cos(2 * math.pi * i / segs), y + r * math.sin(2 * math.pi * i / segs), z) for i in range(segs)][::-1]
    b.face(pts, [(q[0], q[1]) for q in pts], m)


def curb_poly(p, pts, z, m, side_m):
    """Raised ground poly (sidewalk/plaza layer) with real curb faces down to 0."""
    p.poly(pts, z, m)
    a = sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts)))
    q = pts if a > 0 else pts[::-1]
    for i in range(len(q)):
        A, B = q[i], q[(i + 1) % len(q)]; L = math.dist(A, B)
        p.face([(*A, -0.05), (*B, -0.05), (*B, z), (*A, z)], [(0, -0.05), (L, -0.05), (L, z), (0, z)], side_m)


# --- the panel slab ----------------------------------------------------------------------
def slab_mats():
    wall = (150, 148, 144)
    return dict(
        wall=kit.wall_mat(kit.Spec(wall=wall, wall_set="concrete_panels")),
        dark=kit.wall_mat(kit.Spec(wall=(112, 110, 108), wall_set="concrete_wall")),
        trim=kit.trim_mat((168, 166, 160)),
        joint=kit.trim_mat((96, 96, 98)),
        door=kit.door_mat(),
        rail=tex_mat("BS_RailMetal", (58, 62, 66), rough=0.5, metal=0.6),
        frame=tex_mat("BS_FrameMetal", (190, 188, 182), rough=0.5, metal=0.2),
        rust=tex_mat("BS_RustMetal", (104, 72, 56), rough=0.7, metal=0.4),
        ac=tex_mat("BS_ACMetal", (196, 196, 192), rough=0.5, metal=0.3),
        glaze=[tex_mat(f"BS_GlazeWood{i}", c) for i, c in enumerate([(196, 192, 180), (150, 112, 80), (120, 132, 140), (210, 206, 196)])],
        cloth=[flat_mat(f"BS_Cloth{i}", c) for i, c in enumerate([(200, 196, 186), (150, 60, 64), (70, 96, 140), (210, 190, 120), (120, 150, 110), (190, 130, 160)])],
        lamp=flat_mat("BS_EntranceLamp", (255, 214, 150), emit=3.0),
        stairlight=flat_mat("BS_StairLight", (210, 230, 255), emit=1.2),
    )


def slab_walls(b, x, y, a, w, S, rng):
    loc = [(-w / 2, -DEPTH / 2), (w / 2, -DEPTH / 2), (w / 2, DEPTH / 2), (-w / 2, DEPTH / 2)]
    C = [rot(x, y, a, u, v) for u, v in loc]
    walls = [kit.Wall(b, C[i], C[(i + 1) % 4], 0.0) for i in range(4)]
    secs = int(round(w / SEC))
    wm, tm, jm = S["wall"], S["trim"], S["joint"]

    def bays(back):
        """(s0, s1, kind) columns along a long wall; kind bay / stair."""
        out = []
        for k in range(secs):
            s = k * SEC
            out += [(s, s + BAY, "bay"), (s + BAY, s + 2 * BAY, "bay"),
                    (s + 2 * BAY, s + 2 * BAY + STAIR, "blank" if back else "stair"),
                    (s + 2 * BAY + STAIR, s + 3 * BAY + STAIR, "bay"), (s + 3 * BAY + STAIR, SEC * (k + 1), "bay")]
        return out

    # front (side 0, courtyard / entrance side)
    wf = walls[0]; ops = []
    for s0, s1, kind in bays(False):
        c = (s0 + s1) / 2
        if kind == "stair":
            ops.append((c - 0.65, c + 0.65, 0.3, 2.45, "door"))
            for f in range(1, FLOORS - 1):
                ops.append((c - 0.45, c + 0.45, f * FL + 2.3, f * FL + 3.35, "stairwin"))
            continue
        for f in range(FLOORS):
            z = f * FL + (1.2 if f == 0 else 0.85)
            ops.append((c - 0.75, c + 0.75, z, f * FL + 2.3, "win"))
    fill_wall(wf, 0.0, H, [o[:4] for o in ops], wm)
    for s0, s1, a0, a1, kind in ops:
        if kind == "door":
            wf.reveal(s0, s1, a0, a1, 0.4, S["dark"])
            wf.quad(s0, s1, a0, a1, S["door"], depth=-0.4)
            wbox(wf, s0 + 0.2, s1 - 0.2, a0 + 1.2, a0 + 1.9, -0.4, -0.36, S["frame"], ends=False)   # door window frame
            c = (s0 + s1) / 2
            wbox(wf, c - 1.0, c + 1.0, 0.15, 0.3, 0.0, 1.0, S["dark"])                     # step (pavement is 0.15)
            wbox(wf, c - 1.4, c + 1.4, 2.7, 2.9, 0.0, 1.6, S["trim"], bottom=True)            # canopy slab
            wbox(wf, c - 1.4, c + 1.4, 2.9, 3.0, 1.5, 1.6, S["rail"], bottom=False)           # canopy edge
            for e in (c - 1.3, c + 1.3):
                bar(wf.b, wf.P(e, 0.15, 1.45), wf.P(e, 2.7, 1.45), 0.06, S["rail"])          # posts
            wbox(wf, c - 0.25, c + 0.25, 2.58, 2.7, 0.15, 0.45, S["lamp"], top=False, bottom=True)
            if rng.random() < 0.5:   # intercom + house number
                wbox(wf, s1 + 0.12, s1 + 0.35, 1.2, 1.6, 0.0, 0.05, S["rail"])
        elif kind == "stairwin":
            wf.reveal(s0, s1, a0, a1, 0.18, wm)
            glass(wf, s0, s1, a0, a1, 0.18, rng, lit=0.75)
            wf.ledge(s0 - 0.06, s1 + 0.06, a0 - 0.06, 0.06, 0.08, tm)
        else:
            window(wf, s0, s1, a0, a1, 0.2, wm, tm, rng, frame_m=S["frame"])
    # plinth and floor joints on the front (broken at the stairwells)
    stairs = [(s0, s1) for s0, s1, k in bays(False) if k == "stair"]
    runs, s = [], 0.0
    for s0, s1 in stairs:
        runs.append((s, s0)); s = s1
    runs.append((s, w))
    for r0, r1 in runs:
        wbox(wf, r0 - (0.1 if r0 <= 0 else 0.0), r1 + (0.1 if r1 >= w else 0.0), 0.0, 0.75, 0.0, 0.1, S["dark"])
        for f in range(1, FLOORS):
            wf.ledge(r0, r1, f * FL - 0.04, 0.08, 0.04, jm)

    # back (side 2): balconies on bays 1 and 4 of each section, windows elsewhere
    wb = walls[2]; ops = []; balc = []
    for i, (s0, s1, kind) in enumerate(bays(True)):
        c = (s0 + s1) / 2
        if kind == "blank":
            for f in range(FLOORS):   # small bathroom / stair windows
                ops.append((c - 0.35, c + 0.35, f * FL + 1.5, f * FL + 2.2, "small"))
            continue
        has_balc = i % 5 in (0, 4)
        for f in range(FLOORS):
            fz = f * FL
            if has_balc and f > 0:
                ops.append((s0 + 0.3, s0 + 1.1, fz + 0.05, fz + 2.3, "bdoor"))
                ops.append((s0 + 1.25, s1 - 0.3, fz + 0.85, fz + 2.3, "win"))
                balc.append((s0, s1, fz))
            else:
                ops.append((c - 0.75, c + 0.75, fz + (1.2 if f == 0 else 0.85), fz + 2.3, "win"))
    fill_wall(wb, 0.0, H, [o[:4] for o in ops], wm)
    for s0, s1, a0, a1, kind in ops:
        if kind == "bdoor":
            wb.reveal(s0, s1, a0, a1, 0.2, wm)
            glass(wb, s0, s1, a0, a1, 0.2, rng)
        elif kind == "small":
            wb.reveal(s0, s1, a0, a1, 0.15, wm)
            glass(wb, s0, s1, a0, a1, 0.15, rng, lit=0.2)
        else:
            window(wb, s0, s1, a0, a1, 0.2, wm, tm, rng, frame_m=S["frame"])
    wbox(wb, -0.1, w + 0.1, 0.0, 0.75, 0.0, 0.1, S["dark"])
    for s0, s1, fz in balc:
        bs0, bs1 = s0 + 0.1, s1 - 0.1
        wbox(wb, bs0, bs1, fz - 0.16, fz, 0.0, 1.2, tm, bottom=True)                      # slab
        r = rng.random()
        if r < 0.3:      # glazed by the residents: solid front, wooden frames, glass
            gm = S["glaze"][int(rng.integers(len(S["glaze"])))]
            wbox(wb, bs0, bs1, fz, fz + 1.0, 1.1, 1.2, gm, ends=True, back=True)
            for e0, e1 in ((bs0, bs0 + 0.1), (bs1 - 0.1, bs1)):
                wbox(wb, e0, e1, fz, fz + 1.0, 0.0, 1.1, gm, front=False, ends=True)
            top = fz + FL - 0.16 if fz + FL < H else fz + 2.3
            wb.quad(bs0, bs1, fz + 1.0, top, kit.glass_mat(), depth=1.16,
                    col=(float(rng.random()), 1.0 if rng.random() < 0.3 else 0.0, float(rng.random()), 1.0), uv01=True)
            for e in np.linspace(bs0, bs1, 4):
                wbox(wb, e - 0.04, e + 0.04, fz + 1.0, top, 1.12, 1.22, gm, top=False, ends=True)
            wbox(wb, bs0, bs1, top - 0.08, top, 1.12, 1.22, gm, top=False, bottom=True, ends=False)
            if fz + FL >= H:   # top floor: own little roof
                wbox(wb, bs0 - 0.05, bs1 + 0.05, top, top + 0.1, 0.0, 1.3, S["rail"], bottom=True)
            continue
        if r < 0.7:      # open, concrete balustrade
            wbox(wb, bs0, bs1, fz, fz + 1.0, 1.1, 1.2, tm, back=True)
            for e0, e1 in ((bs0, bs0 + 0.08), (bs1 - 0.08, bs1)):
                wbox(wb, e0, e1, fz, fz + 1.0, 0.0, 1.1, tm, front=False)
        else:            # open, metal railing
            for e in np.linspace(bs0 + 0.05, bs1 - 0.05, 7):
                bar(wb.b, wb.P(e, fz, 1.15), wb.P(e, fz + 1.0, 1.15), 0.025, S["rail"])
            bar(wb.b, wb.P(bs0, fz + 1.0, 1.15), wb.P(bs1, fz + 1.0, 1.15), 0.04, S["rail"])
            for e in (bs0 + 0.05, bs1 - 0.05):
                bar(wb.b, wb.P(e, fz + 1.0, 0.0), wb.P(e, fz + 1.0, 1.15), 0.03, S["rail"])
        if rng.random() < 0.35:   # laundry on a line
            k = rng.integers(len(S["cloth"]))
            for j in range(int(rng.integers(2, 5))):
                e = bs0 + 0.3 + j * 0.55
                if e + 0.4 > bs1: break
                wbox(wb, e, e + 0.4, fz + 1.2, fz + 1.9 - 0.2 * (j % 2), 0.6, 0.63, S["cloth"][(k + j) % len(S["cloth"])], top=False)
        if rng.random() < 0.15:   # satellite dish on the balustrade
            bar(wb.b, wb.P(bs1 - 0.4, fz + 1.0, 1.15), wb.P(bs1 - 0.4, fz + 1.4, 1.35), 0.03, S["rail"])
            wbox(wb, bs1 - 0.75, bs1 - 0.1, fz + 1.25, fz + 1.85, 1.35, 1.42, S["ac"])
    # AC units here and there on the back (between windows, never on a balcony)
    for _ in range(int(rng.integers(2, 6))):
        s0, s1, kind = bays(True)[int(rng.integers(len(bays(True))))]
        if kind == "blank": continue
        if bays(True).index((s0, s1, kind)) % 5 in (0, 4): continue
        f = int(rng.integers(1, FLOORS)); c = (s0 + s1) / 2
        wbox(wb, c + 0.85, c + 1.2, f * FL + 0.9, f * FL + 1.6, 0.0, 0.35, S["ac"])

    # end walls (sides 1, 3): blank panel gables with joints, a column of small windows
    for we in (walls[1], walls[3]):
        ops = [(we.L / 2 - 0.4, we.L / 2 + 0.4, f * FL + 1.3, f * FL + 2.2) for f in range(FLOORS)]
        fill_wall(we, 0.0, H, ops, wm)
        for o in ops:
            we.reveal(*o, 0.15, wm); glass(we, *o, 0.15, rng, lit=0.2)
        wbox(we, 0.0, we.L, 0.0, 0.75, 0.0, 0.1, S["dark"], ends=False)
        for f in range(1, FLOORS):
            we.ledge(0.0, we.L / 2 - 0.5, f * FL - 0.04, 0.08, 0.04, jm)
            we.ledge(we.L / 2 + 0.5, we.L, f * FL - 0.04, 0.08, 0.04, jm)
    # drainpipes on the end walls, near the corners, clear of the cornice
    for we in (walls[1], walls[3]):
        for s in (0.4, we.L - 0.4):
            q = we.P(s, 0.0, 0.25)
            drainpipe(b, q[0], q[1], H - 0.32, S["rail"])
    return walls, C


def slab_roof(b, x, y, a, w, walls, S, rng):
    # chunky parapet with a cornice (underside seen from the courtyard)
    for i, wl in enumerate(walls):
        if i % 2 == 0:
            wbox(wl, -0.15, wl.L + 0.15, H - 0.3, H + 0.8, -0.3, 0.15, S["trim"], bottom=True)
        else:
            wbox(wl, 0.3, wl.L - 0.3, H - 0.3, H + 0.8, -0.3, 0.15, S["trim"], bottom=True, ends=False)
    secs = int(round(w / SEC))
    for k in range(secs):
        u = -w / 2 + k * SEC + 2 * BAY + STAIR / 2
        # stair / lift head: wall box, roof slab with overhang, door, vent grille
        hx, hy = rot(x, y, a, u, -DEPTH / 2 + 2.6)
        cube(b, hx, hy, H, 3.2, 4.4, 3.0, a, S["wall"], top=False)
        cube(b, hx, hy, H + 3.0, 3.6, 4.8, 0.25, a, S["trim"], bottom=True)
        P = lambda du, dv, z: (*rot(hx, hy, a, du, dv), z)
        b.face([P(-0.45, 2.21, H), P(0.45, 2.21, H), P(0.45, 2.21, H + 2.1), P(-0.45, 2.21, H + 2.1)][::-1],
               [(0, 0), (0.9, 0), (0.9, 2.1), (0, 2.1)], S["rust"])
        # vent stacks and antennas around it
        for j in range(int(rng.integers(2, 4))):
            vx, vy = rot(x, y, a, u + rng.uniform(-5, 5), rng.uniform(1.0, DEPTH / 2 - 1.5))
            vh = rng.uniform(0.9, 1.6)
            cube(b, vx, vy, H, 0.8, 0.8, vh, a, S["dark"], top=False)
            cube(b, vx, vy, H + vh + 0.25, 1.1, 1.1, 0.12, a, S["trim"], bottom=True)
            for cx_, cy_ in ((-0.45, -0.45), (0.45, -0.45), (0.45, 0.45), (-0.45, 0.45)):
                px_, py_ = rot(vx, vy, a, cx_, cy_)
                bar(b, (px_, py_, H + vh), (px_, py_, H + vh + 0.25), 0.03, S["rail"])
            b.face([(*rot(vx, vy, a, -0.4, -0.4), H + vh), (*rot(vx, vy, a, 0.4, -0.4), H + vh),
                    (*rot(vx, vy, a, 0.4, 0.4), H + vh), (*rot(vx, vy, a, -0.4, 0.4), H + vh)],
                   [(0, 0), (1, 0), (1, 1), (0, 1)], S["rail"])
        if rng.random() < 0.7:   # TV antenna mast
            ax_, ay_ = rot(x, y, a, u + rng.uniform(-4, 4), rng.uniform(-1, 3))
            mh = rng.uniform(3, 5)
            bar(b, (ax_, ay_, H), (ax_, ay_, H + mh), 0.04, S["rail"])
            for t in (0.75, 0.88, 1.0):
                d = rot(0, 0, a + rng.uniform(-0.3, 0.3), 0.7 * (1.2 - t), 0)
                bar(b, (ax_ - d[0], ay_ - d[1], H + mh * t), (ax_ + d[0], ay_ + d[1], H + mh * t), 0.02, S["rail"])
    # the roof itself
    loc = [(-w / 2, -DEPTH / 2), (w / 2, -DEPTH / 2), (w / 2, DEPTH / 2), (-w / 2, DEPTH / 2)]
    b.poly([rot(x, y, a, u, v) for u, v in loc], H, M_roof)


def slab(b, p, x, y, a, w, k, M, front_rank, S):
    rng = rng_for(x, y, 101)
    walls, C = slab_walls(b, x, y, a, w, S, rng)
    slab_roof(b, x, y, a, w, walls, S, rng)
    # pavement along the entrance side, with a real curb
    px, py = rot(x, y, a, 0, -DEPTH / 2 - 2.0)
    curb_poly(p, obb(px, py, a, w + 3.0, 4.0), 0.15, M_paving, S["dark"])
    # one lamp in front of the slab
    lx, ly = rot(x, y, a, rng.uniform(-w / 4, w / 4), -DEPTH / 2 - 7)
    street_lamp(p, lx, ly, a + math.pi / 2, S, on=rng.random() < 0.75)
    if front_rank <= 1:
        street_ad(b, x, y, a, w, DEPTH, H, 0.35, z_max=10)


def street_lamp(p, x, y, a, S, on=True, h=6.5):
    bar(p, (x, y, 0.0), (x, y, h), 0.09, S["rail"], segs=6)
    cube(p, x, y, 0.0, 0.32, 0.32, 0.6, a, S["dark"])
    hx, hy = rot(x, y, a, 1.1, 0)
    bar(p, (x, y, h - 0.2), (hx, hy, h), 0.05, S["rail"])
    cube(p, hx, hy, h - 0.12, 0.7, 0.32, 0.22, a, S["rail"], bottom=True)
    cube(p, hx, hy, h - 0.2, 0.55, 0.24, 0.08, a, S["lamp"] if on else S["rail"], top=False, bottom=True)


# --- courtyards ---------------------------------------------------------------------------
def bench(p, x, y, a, S, wood, z=0.0):
    for du in (-0.75, 0.75):
        cube(p, *rot(x, y, a, du, 0), z - 0.1, 0.12, 0.5, 0.55, a, S["rail"])
        bar(p, (*rot(x, y, a, du, 0.22), z + 0.45), (*rot(x, y, a, du, 0.27), z + 0.95), 0.03, S["rail"])
    cube(p, x, y, z + 0.45, 1.8, 0.5, 0.07, a, wood, bottom=True)
    cube(p, *rot(x, y, a, 0, 0.3), z + 0.6, 1.8, 0.06, 0.35, a, wood, bottom=True)


def bin_(p, x, y, a, S, z=0.0):
    p.cyl(x, y, z - 0.1, 0.3, 0.9, S["rail"], segs=8, top_m=S["dark"])


def drying_poles(p, x, y, a, S, z=0.0):
    ends = [rot(x, y, a, du, 0) for du in (-3.5, 3.5)]
    for ex, ey in ends:
        bar(p, (ex, ey, z - 0.1), (ex, ey, z + 2.2), 0.05, S["rail"], segs=6)
        bar(p, (*rot(ex, ey, a, 0, -0.8), z + 2.1), (*rot(ex, ey, a, 0, 0.8), z + 2.1), 0.04, S["rail"])
    for dv in (-0.6, 0.0, 0.6):
        bar(p, (*rot(*ends[0], a, 0, dv), z + 2.08), (*rot(*ends[1], a, 0, dv), z + 2.08), 0.012, S["rail"], segs=3)


def playground(p, cx, cy, a, S, wood, paint, ok):
    """Around the block boys' spot: benches facing it, a domino table, swings, a
    sandbox with a mushroom roof, a climbing frame. The centre stays open."""
    for k, ang in enumerate((0.0, 1.9, 3.6)):
        bx, by = cx + 5.5 * math.cos(a + ang), cy + 5.5 * math.sin(a + ang)
        if ok(bx, by, 1.5): bench(p, bx, by, a + ang + math.pi / 2, S, wood)
    tx, ty = rot(cx, cy, a, 0.0, 6.8)                 # domino table under the lamp
    if ok(tx, ty, 2.0):
        cube(p, tx, ty, 0.0, 0.2, 0.2, 0.72, a, S["rail"])
        cube(p, tx, ty, 0.72, 1.4, 0.9, 0.06, a, wood, bottom=True)
        bin_(p, *rot(tx, ty, a, 1.6, 0.6), a, S)
    sx, sy = rot(cx, cy, a, 11.0, -1.0)               # swings
    if ok(sx, sy, 3.0):
        for du in (-2.0, 2.0):
            for dv in (-0.9, 0.9):
                bar(p, (*rot(sx, sy, a, du, dv), 0.0), (*rot(sx, sy, a, du, 0), 2.6), 0.06, paint[0], segs=6)
        bar(p, (*rot(sx, sy, a, -2.1, 0), 2.6), (*rot(sx, sy, a, 2.1, 0), 2.6), 0.07, paint[0], segs=6)
        for du in (-0.9, 0.9):
            for e in (-0.25, 0.25):
                bar(p, (*rot(sx, sy, a, du + e, 0), 2.6), (*rot(sx, sy, a, du + e, 0), 0.55), 0.015, S["rail"], segs=3)
            cube(p, *rot(sx, sy, a, du, 0), 0.5, 0.6, 0.25, 0.05, a, wood, bottom=True)
    kx, ky = rot(cx, cy, a, -11.0, 1.0)               # sandbox + mushroom roof
    if ok(kx, ky, 3.0):
        for i, (du, dv, w_, d_) in enumerate(((0, -1.6, 3.4, 0.2), (0, 1.6, 3.4, 0.2), (-1.6, 0, 0.2, 3.0), (1.6, 0, 0.2, 3.0))):
            cube(p, *rot(kx, ky, a, du, dv), 0.0, w_, d_, 0.35, a, wood)
        p.poly(obb(kx, ky, a, 3.0, 3.0), 0.25, mat("BS_Sand", color=(176, 160, 124)))
        bar(p, (*rot(kx, ky, a, 1.0, 1.0), 0.2), (*rot(kx, ky, a, 1.0, 1.0), 2.4), 0.08, wood, segs=6)
        p.cyl(*rot(kx, ky, a, 1.0, 1.0), 2.4, 1.4, 0.5, paint[1], segs=10, r_top=0.15)
        disc_down(p, *rot(kx, ky, a, 1.0, 1.0), 2.4, 1.4, paint[1], 10)
    gx, gy = rot(cx, cy, a, 1.0, -10.5)               # climbing frame (arched ladder)
    if ok(gx, gy, 3.0):
        prof = [(-2.0, 0.0), (-1.8, 1.0), (-1.2, 1.7), (-0.4, 2.1), (0.4, 2.1), (1.2, 1.7), (1.8, 1.0), (2.0, 0.0)]
        for dv in (-0.8, 0.8):
            for (u0, z0), (u1, z1) in zip(prof, prof[1:]):
                bar(p, (*rot(gx, gy, a, u0, dv), z0), (*rot(gx, gy, a, u1, dv), z1), 0.04, paint[2], segs=4)
        for u_, z_ in prof[1:-1]:
            bar(p, (*rot(gx, gy, a, u_, -0.8), z_), (*rot(gx, gy, a, u_, 0.8), z_), 0.03, paint[2], segs=4)


def garage_row(b, x, y, a, n, S, mats, rng):
    """Row of brick-and-concrete garages with real recessed doors (front = local -y)."""
    gw, gd, gh = 3.2, 6.0, 2.6
    W_ = n * gw
    loc = [(-W_ / 2, -gd / 2), (W_ / 2, -gd / 2), (W_ / 2, gd / 2), (-W_ / 2, gd / 2)]
    C = [rot(x, y, a, u, v) for u, v in loc]
    walls = [kit.Wall(b, C[i], C[(i + 1) % 4], 0.0) for i in range(4)]
    wf = walls[0]; ops = []
    for k in range(n):
        ops.append((k * gw + 0.35, (k + 1) * gw - 0.35, 0.0, 2.15))
    fill_wall(wf, 0.0, gh, ops, S["dark"])
    for k, o in enumerate(ops):
        wf.reveal(*o, 0.15, S["dark"])
        dm = mats[int(rng.integers(len(mats)))]
        wf.quad(o[0], o[1], o[2], o[3], dm, depth=-0.15)
        if rng.random() < 0.5:   # padlock bar
            wbox(wf, (o[0] + o[1]) / 2 - 0.3, (o[0] + o[1]) / 2 + 0.3, 1.0, 1.06, -0.15, -0.1, S["rail"], ends=False)
    for wl in walls[1:]:
        wl.quad(0, wl.L, 0.0, gh, S["dark"])
    wbox(wf, -0.2, W_ + 0.2, gh, gh + 0.18, -gd - 0.2, 0.45, S["trim"], top=False, bottom=True)   # roof slab with overhang
    # roof: tar strips
    b.poly([rot(x, y, a, u, v) for u, v in ((-W_ / 2 - 0.2, -gd / 2 - 0.45), (W_ / 2 + 0.2, -gd / 2 - 0.45),
                                            (W_ / 2 + 0.2, gd / 2 + 0.2), (-W_ / 2 - 0.2, gd / 2 + 0.2))], gh + 0.18, M_roof)


def power_plant(b, p, ch, a0, S, M_chim, placed):
    red = flat_mat("BS_PaintRed", (170, 52, 48))
    avi = flat_mat("BS_AviationLight", (255, 60, 50), emit=4.0)
    for (x, y) in ch:
        r0, r1, hh = 5.5, 3.4, 85.0
        rad = lambda z: r0 + (r1 - r0) * z / hh
        b.cyl(x, y, 0, r0, hh, M_chim, segs=16, r_top=r1, us=8, vs=20, cap=False)
        b.cyl(x, y, hh - 0.01, r1 + 0.25, 1.2, S["dark"], segs=16, r_top=r1 + 0.25)          # cap ring
        for z0 in (hh - 10.0, hh - 22.0):                                                    # red bands
            b.cyl(x, y, z0, rad(z0) + 0.06, 5.0, red, segs=16, r_top=rad(z0 + 5) + 0.06, cap=False)
        for zg in (32.0, 62.0):                                                              # gallery + rail
            rg = rad(zg)
            b.cyl(x, y, zg - 0.25, rg + 1.4, 0.25, S["rail"], segs=16, cap=True)
            disc_down(b, x, y, zg - 0.25, rg + 1.4, S["rail"], 16)
            ring = [(x + (rg + 1.35) * math.cos(t), y + (rg + 1.35) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 17)]
            for q0, q1 in zip(ring, ring[1:]):
                bar(b, (*q0, zg + 1.1), (*q1, zg + 1.1), 0.04, S["rail"])
                bar(b, (*q0, zg), (*q0, zg + 1.1), 0.03, S["rail"])
            for t in np.linspace(0, 2 * math.pi, 5)[:-1]:
                lx, ly = x + rg * 1.05 * math.cos(t), y + rg * 1.05 * math.sin(t)
                cube(b, lx, ly, zg + 1.2, 0.3, 0.3, 0.3, 0, avi)
        lad = [(x + (rad(z) + 0.25) * math.cos(0.4), y + (rad(z) + 0.25) * math.sin(0.4), z) for z in (0.0, hh)]
        bar(b, lad[0], lad[1], 0.05, S["rail"])
        cube(b, x, y, hh + 1.2, 0.6, 0.6, 0.6, 0, M_neon["pink"])
    # boiler house: tall hall with real industrial windows, upper bunker bay
    hx, hy = rot((ch[0][0] + ch[1][0]) / 2, (ch[0][1] + ch[1][1]) / 2, a0, 0, -18)
    hall = kit.register(mat("BS_BoilerHall", color=(132, 128, 122)),
                        kit.Spec(wall=(132, 128, 122), wall_set="concrete_wall", bay=4.2, storey=7.5,
                                 win=(0.18, 0.2, 0.82, 0.9), band=(104, 102, 100), lit=0.6, door=True))
    b.box(hx, hy, 0, 34, 16, 16, a0, hall, top=M_roof, us=34, vs=16)
    upper = kit.register(mat("BS_BoilerBunker", color=(120, 118, 114)),
                         kit.Spec(wall=(120, 118, 114), wall_set="concrete_wall", bay=3.4, storey=3.6,
                                  win=(0.1, 0.35, 0.9, 0.75), ribbon=True, lit=0.4, door=False))
    ux, uy = rot(hx, hy, a0, 0, 3.0)
    b.box(ux, uy, 16, 30, 6, 4, a0, upper, top=M_roof, us=30, vs=4)
    hw = kit.Wall(b, rot(hx, hy, a0, -17, -8), rot(hx, hy, a0, 17, -8), 0)
    wbox(hw, -0.3, 34.3, 15.6, 16.6, -0.3, 0.3, S["trim"], bottom=True)                    # cornice
    # flue ducts from the hall roof to each chimney
    for (x, y) in ch:
        sx, sy = rot(hx, hy, a0, 8 if math.dist((x, y), rot(hx, hy, a0, 8, 0)) < math.dist((x, y), rot(hx, hy, a0, -8, 0)) else -8, 4)
        bar(b, (sx, sy, 16.0), (sx, sy, 19.0), 1.2, S["rust"], segs=8)
        d = math.dist((sx, sy), (x, y)); t = (d - 5.2) / d
        bar(b, (sx, sy, 19.0), (sx + (x - sx) * t, sy + (y - sy) * t, 21.0), 1.2, S["rust"], segs=8)
        for tt in (0.35, 0.7):   # trestles
            qx, qy = sx + (x - sx) * t * tt, sy + (y - sy) * t * tt
            bar(b, (qx, qy, 0.0), (qx, qy, 19.0 + 2.0 * tt - 1.2), 0.25, S["rail"], segs=4)
    return obb(hx, hy, a0, 36, 18)


def build():
    name = "bullshit"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    # NOTE: these old pixel textures stay generated (unused) so core.R is consumed
    # exactly as before and the slab layout / gameplay spot do not move.
    lau = np.zeros((8, 16, 3)); lau[:] = (40, 40, 46)
    for i, col in enumerate([(200, 196, 186), (150, 60, 64), (70, 96, 140), (210, 190, 120), (120, 150, 110), (190, 130, 160)]):
        x0 = i * 3 if i < 5 else 14
        lau[0:int(R.integers(4, 8)), x0:x0 + 2] = col
    lau[0] = (30, 30, 34)
    gar = np.zeros((8, 32, 3)); gar[:] = (96, 94, 100)
    for k in range(8):
        col = [(110, 84, 70), (80, 96, 90), (120, 116, 108), (90, 70, 76)][R.integers(4)]
        gar[1:7, k * 4 + 1:k * 4 + 4] = col
    M = dict(
        concrete=mat("BS_Concrete", plain("tx_bsconc", (118, 118, 124), 24)),
        glaze=[mat(f"BS_Glazing{i}", plain(f"tx_bsglaze{i}", col, 14, "v", step=4)) for i, col in
               enumerate([(170, 170, 160), (150, 120, 100), (120, 140, 150), (100, 100, 110)])],
    )
    R.random((8, 32, 1))   # was the garage texture noise
    chim = np.zeros((32, 8, 3)); chim[:] = (120, 118, 128); chim[::8] = (90, 88, 100)
    M_chim = mat("BS_Chimney", to_image("tx_bs_chimney", u8(chim + (R.random((32, 8, 1)) - 0.5) * 20)))
    P = POLY[name]; ch = [W(95, 300), W(150, 340)]
    a0 = math.radians(-36.6)
    cx0, cy0 = centroid(P)
    clear = RIVER_W / 2 + 6
    placed = []

    def fits(fp, pad_edge=6.0):
        return all(pip(q, P) and dedge(q, P) > pad_edge and river_d(q) > clear for q in fp) \
            and all(min(math.hypot(q[0] - hx, q[1] - hy) for q in fp) > 30 for hx, hy in ch)

    def grow(x, y, a, w, d, m):   # footprint grown by m metres, for spacing tests
        return obb(x, y, a, w + 2 * m, d + 2 * m)

    # microrayon: slabs snapped to rows 22 m apart on the district grid, most parallel,
    # some turned across to close a yard; at least 18 m of yard between slabs
    slabs = []
    for _ in range(1500):
        if len(slabs) >= 14: break
        w = SEC * int(R.choice([4, 5, 5, 6]))
        turn = R.random() < 0.22
        if turn: w = SEC * int(R.choice([3, 4]))
        aa = a0 + (math.pi / 2 if turn else 0)
        u, v = R.uniform(-260, 260), 22 * int(R.integers(-8, 9))
        x, y = rot(cx0, cy0, a0, u, v)
        fp = obb(x, y, aa, w, DEPTH)
        if fits(fp) and not any(overlap(grow(x, y, aa, w, DEPTH, 9), o) for o in placed):
            placed.append(fp); slabs.append((x, y, aa, w))

    S = slab_mats()
    wood = tex_mat("BS_BenchWood", (120, 84, 56))
    paint = [tex_mat("BS_PaintMetalRed", (168, 60, 52), metal=0.3), tex_mat("BS_PaintMetalTeal", (70, 150, 146), metal=0.3),
             tex_mat("BS_PaintMetalYellow", (196, 160, 60), metal=0.3)]
    G = rng_for(77, 77)
    yards = []

    def spot_free(fp, r=6.0):
        return all(math.dist(q, SPOT) > r for q in fp) and math.dist(((fp[0][0] + fp[2][0]) / 2, (fp[0][1] + fp[2][1]) / 2), SPOT) > r

    for k, (x, y, a, w) in enumerate(slabs):
        front = [rot(x, y, a, du, -DEPTH / 2) for du in (-w / 2, 0, w / 2)]
        front_rank = 0 if min(dedge(q, P) for q in front) < 14 else 2
        slab(b, p, x, y, a, w, k, M, front_rank, S)
        # grass yard behind the slab (parks layer 0.35), paths, benches, drying poles, bins
        yx, yy = rot(x, y, a, 0, DEPTH / 2 + 15)
        yard = obb(yx, yy, a, w - 4, 22)
        if fits(yard, 3) and not any(overlap(yard, o) for o in placed):
            curb_poly(p, yard, 0.35, M_grass, S["dark"])
            for _ in range(int(R.integers(1, 3))):
                bx, by = rot(yx, yy, a, R.uniform(-w / 3, w / 3), R.uniform(-6, 6))
                bench(p, bx, by, a, S, wood, z=0.35)
            dx, dy = rot(yx, yy, a, G.uniform(-w / 4, w / 4), 4.0)
            drying_poles(p, dx, dy, a, S, z=0.35)
            bin_(p, *rot(yx, yy, a, -w / 2 + 4, -9), a, S, z=0.35)
            yards.append(yard)
        # entrance side: a bench + bin by every second entrance
        for s in range(int(round(w / SEC))):
            if s % 2: continue
            u = -w / 2 + s * SEC + 2 * BAY + STAIR / 2
            bx, by = rot(x, y, a, u + 3.0, -DEPTH / 2 - 3.2)
            if math.dist((bx, by), SPOT) > 4: bench(p, bx, by, a + math.pi, S, wood, z=0.15)
            bin_(p, *rot(x, y, a, u - 2.2, -DEPTH / 2 - 3.4), a, S, z=0.15)

    # playground and the hangout around the block boys' spot (spot itself stays open)
    def ok(x, y, r):
        fp = obb(x, y, a0, 2 * r, 2 * r)
        return fits(fp, 3) and not any(overlap(fp, o) for o in placed)
    playground(p, SPOT[0], SPOT[1], a0, S, wood, paint, ok)
    street_lamp(p, *rot(SPOT[0], SPOT[1], a0, -1.5, 8.0), a0 + math.pi, S)

    placed.append(power_plant(b, p, ch, a0, S, M_chim, placed))
    # garage rows on leftover ground (kept off the yards and the playground)
    gm = [tex_mat(f"BS_Garage{i}", c_, metal=0.3) for i, c_ in enumerate([(110, 84, 70), (80, 96, 90), (120, 116, 108), (90, 70, 76)])]
    n_g = 0
    for _ in range(60):
        if n_g >= 3: break
        x, y = cx0 + R.uniform(-200, 200), cy0 + R.uniform(-160, 160)
        a = a0 + R.choice([0, math.pi / 2]); fp = obb(x, y, a, 32, 6)
        if fits(fp, 8) and spot_free(grow(x, y, a, 32, 6, 4), 18) and not any(overlap(grow(x, y, a, 32, 6, 4), o) for o in placed + yards):
            placed.append(fp); n_g += 1
            garage_row(b, x, y, a, 10, S, gm, G)
    b.finish(c); p.finish(c)
