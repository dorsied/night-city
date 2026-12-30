"""District: kitaygorod. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *
from city import kit

# =====================================================================================
# KITAYGOROD: alt chinatown (pear 2026-12-20: solid, detailed, Deadlock-like).
# Streets are lined with 3-7 storey shophouses: a lit shop front at the bottom, a
# green-tiled pent eave with a red lacquer soffit and hanging lanterns over the
# pavement, plaster or brick upper floors with real windows (facade kit), balconies,
# wall-mounted AC boxes, drainpipes, stacked blade signs, and roofs crowded with water
# tanks, AC units, vents, masts or a small hip-roofed pavilion. A few dark ribbon-glass
# towers with pagoda or LED crowns stand behind. Lanes have lantern strings hung from
# wall to wall, food stalls and cables; a four-column paifang gate with stone lions
# marks the west entrance (Opium spot just outside it).
# =====================================================================================
LANE_W = {1: 11.0, 2: 7.0, 3: 4.5}   # rough street width behind a block edge of this rank
EAVE_OUT = 1.2              # how far the pent eave over the shops reaches over the pavement
EAVE_H = 0.45               # rise of that eave (pent roof sloping down to the street)
FASCIA = 0.25               # eave fascia / soffit slab thickness


def edges(blocks, min_rank=0, max_rank=9, min_len=0.0):
    """Block edges as (A, B, u, n, L, rank); n points into the block, the street is at -n."""
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            L = math.dist(A, B)
            if rank < min_rank or rank > max_rank or L < min_len: continue
            u = ((B[0] - A[0]) / L, (B[1] - A[1]) / L)
            yield A, B, u, (-u[1], u[0]), L, rank


def at(A, u, n, t, s):
    """Point t metres along the edge and s metres into the block (negative = into the street)."""
    return (A[0] + u[0] * t + n[0] * s, A[1] + u[1] * t + n[1] * s)


def sign_board(name, base, ink):
    """Lacquer shop board with a column of gold fake glyphs (not an ad, a shop name)."""
    a = np.zeros((32, 8, 3)); a[:] = base; a[0] = a[-1] = a[:, 0] = a[:, -1] = ink
    for k in range(3): glyph(a, 2, 3 + k * 9, 1, ink)
    img = to_image(name, u8(a))
    return mat(name, img, emit_img=img, emit=0.7)


# --- solid pieces (closed, with undersides where they can be seen from below) ----------
def slab(b, x, y, z, w, d, h, a, m, top=None, bottom=None):
    """Box with a bottom face (eaves, canopies, platforms, anything you can walk under)."""
    b.box(x, y, z, w, d, h, a, m, top=top, us=1, vs=1)
    q = obb(x, y, a, w, d)[::-1]
    b.face([(px, py, z) for px, py in q], [(px, py) for px, py in q], bottom or m)


def hip_roof(b, x, y, z, w, d, a, over, rise, M, over_side=None):
    """Green-tiled hip roof with an overhang, a lacquer fascia/soffit and gold upturned corners.
    over_side: overhang on the party-wall sides (0 for terraced shophouses, so neighbours'
    eaves never overlap)."""
    W_, D_ = w + 2 * (over if over_side is None else over_side), d + 2 * over
    slab(b, x, y, z, W_, D_, FASCIA, a, M["red"], top=False)
    ins = min(W_, D_) / 2 * 0.82
    b.box(x, y, z + FASCIA, W_, D_, rise, a, M["tile"], top=M["tile"], inset=ins)
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        cx, cy = rot(x, y, a, sx * W_ / 2, sy * D_ / 2); ox, oy = rot(0, 0, a, sx * 0.3, sy * 0.3)
        b.tube((cx - ox, cy - oy, z + FASCIA), (cx + ox, cy + oy, z + FASCIA + 0.45), 0.13, M["gold"], segs=5)
    return z + FASCIA + rise


def wall_frame(x, y, a, w, d, side):
    """(p0, u, n, L) of box side `side` (0 = street front, local -y), n outward."""
    B = obb(x, y, a, w, d)
    p0, p1 = B[side], B[(side + 1) % 4]
    L = math.dist(p0, p1); u = ((p1[0] - p0[0]) / L, (p1[1] - p0[1]) / L)
    return p0, u, (u[1], -u[0]), L


def wpt(p0, u, n, s, o):
    return (p0[0] + u[0] * s + n[0] * o, p0[1] + u[1] * s + n[1] * o)


def piers(spec, L):
    """Centres (s) of the solid piers between kit windows on a wall of length L."""
    nw, bw, mg = kit._window_cols(L, spec.bay, 0.6 if L > 6 else 0.35)
    return [mg + k * bw for k in range(1, nw)], bw


# --- building parts -------------------------------------------------------------------------
def eave(b, p, x, y, a, w, d, z, M, lanterns=True):
    """Pent eave along the street front only (never over a neighbour): lacquer fascia slab with a
    soffit just above the shop sign, a tiled slope up to the wall, lanterns hanging from it."""
    zf = z - 0.1
    cx, cy = rot(x, y, a, 0, -d / 2 - EAVE_OUT / 2)
    slab(b, cx, cy, zf, w, EAVE_OUT, FASCIA, a, M["red"], top=False)
    P = lambda u, v, zz: (*rot(x, y, a, u, v), zz)
    z0, z1 = zf + FASCIA, zf + FASCIA + EAVE_H
    o = -d / 2 - EAVE_OUT; i = -d / 2
    b.face([P(-w / 2, o, z0), P(w / 2, o, z0), P(w / 2, i, z1), P(-w / 2, i, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], M["tile"])
    b.face([P(w / 2, i, z0), P(-w / 2, i, z0), P(-w / 2, i, z1), P(w / 2, i, z1)], [(0, 0), (1, 0), (1, 1), (0, 1)], M["tile"])
    b.face([P(-w / 2, i, z0), P(-w / 2, o, z0), P(-w / 2, i, z1)], [(0, 0), (1, 0), (0, 1)], M["tile"])
    b.face([P(w / 2, o, z0), P(w / 2, i, z0), P(w / 2, i, z1)], [(0, 0), (1, 0), (1, 1)], M["tile"])
    if lanterns:   # lanterns hanging from the soffit along the street front
        nl = max(1, int(w // 3.5))
        for k in range(nl):
            lx, ly = rot(x, y, a, -w / 2 + (k + 0.5) * w / nl, -d / 2 - EAVE_OUT + 0.45)
            lantern(p, lx, ly, zf - 0.02, M, gold=(k % 3 == 1))
    return z


def lantern(p, x, y, ztop, M, gold=False, s=1.0):
    """Hanging paper lantern: cord, gold cap, glowing body, gold tassel."""
    p.tube((x, y, ztop + 0.25), (x, y, ztop - 0.02), 0.015, M["cable"], segs=3)
    p.cyl(x, y, ztop - 0.12 * s, 0.14 * s, 0.1 * s, M["gold"], segs=6)
    p.sphere(x, y, ztop - 0.48 * s, 0.34 * s, M["lantern_g"] if gold else M["lantern"], segs=8, rings=4, scale=(1, 1, 1.15))
    p.cyl(x, y, ztop - 1.0 * s, 0.05 * s, 0.18 * s, M["gold"], segs=4, r_top=0.12 * s)


def blade_sign(b, x, y, a, w, d, spec, z0, h, M):
    """Stacked vertical shop boards on the front piers, above the eave, with metal caps and brackets."""
    ps, bw = piers(spec, w)
    if not ps: return
    for s in R.choice(ps, min(len(ps), int(R.integers(1, 3))), replace=False):
        bh = min(h - 0.6, R.uniform(3.5, 7.5))
        if bh < 2.5: continue
        zb = z0 + 1.0                          # clear of the front eave
        p0, u, n, L = wall_frame(x, y, a, w, d, 0)
        cx, cy = wpt(p0, u, n, s, 0.25 + 0.55)
        M["blades"].append((cx, cy))
        ang = math.atan2(n[1], n[0])           # board plane contains n (sticks out of the wall)
        b.box(cx, cy, zb, 1.1, 0.18, bh, ang, M["boards"][R.integers(len(M["boards"]))], top=False, us=1.1, vs=bh)   # one board image per face
        slab(b, cx, cy, zb - 0.14, 1.3, 0.3, 0.14, ang, M["metal"])           # bottom cap
        slab(b, cx, cy, zb + bh, 1.3, 0.3, 0.14, ang, M["metal"])             # top cap
        for z in (zb + 0.3, zb + bh - 0.3):                                    # brackets into the wall
            bx, by = wpt(p0, u, n, s, 0.12)
            slab(b, bx, by, z, 0.06, 0.3, 0.08, ang + math.pi / 2, M["metal"])


def side_clear(x, y, a, w, d, others, out=1.3):
    """True if nothing stands within `out` metres of the party-wall sides or the back."""
    for su in (-1, 1):
        for v in (-d / 2 + 0.5, 0.0, d / 2 - 0.5):
            q = rot(x, y, a, su * (w / 2 + out), v)
            if any(pip(q, fp) for fp in others): return False
    for u in (-w / 2 + 0.5, 0.0, w / 2 - 0.5):   # and the back
        q = rot(x, y, a, u, d / 2 + out)
        if any(pip(q, fp) for fp in others): return False
    return True


def facade_bits(b, x, y, a, w, d, z0, h, spec, M, ac_rate=0.22, others=()):
    """AC boxes on the piers between windows and drainpipes at the corners (real geometry).
    Nothing goes on a wall that faces a neighbour closer than a metre."""
    nf = max(1, int(math.floor(h / spec.storey + 0.3))); fh = h / nf
    for side in range(4):
        p0, u, n, L = wall_frame(x, y, a, w, d, side)
        ps, bw = piers(spec, L)
        ang = math.atan2(u[1], u[0])
        mid = wpt(p0, u, n, L / 2, 1.0)
        if any(pip(mid, fp) for fp in others): continue
        if ps and bw > 2.5:
            for f in range(nf):
                for s in ps:
                    if side == 0 and f < 2: continue            # front low piers carry the blade signs
                    if R.random() > ac_rate: continue
                    cx, cy = wpt(p0, u, n, s, 0.23)
                    zb = z0 + f * fh + 0.3
                    slab(b, cx, cy, zb, 0.72, 0.5, 0.52, ang, M["ac"])
                    gx, gy = wpt(p0, u, n, s, 0.485)              # fan grille, slightly proud of the front
                    b.box(gx, gy, zb + 0.08, 0.44, 0.03, 0.36, ang, M["grille"], top=False)
        if side in (0, 2) and R.random() < 0.6:                  # drainpipe down one corner
            px, py = wpt(p0, u, n, 0.28 if side == 0 else L - 0.28, 0.24)
            zp = z0 + 0.45 if side == 0 else 0.0                      # front: from the eave; back: from the ground
            b.cyl(px, py, zp, 0.08, z0 + h + 0.3 - zp, M["pipe"], segs=6, cap=False)


def parapet(b, x, y, a, w, d, z, M, wall_m, hp=1.0, t=0.3, side=0.35):
    """Chunky cornice (projecting front and back, with an underside; `side` = projection on the
    party-wall sides) and a parapet ring; returns the roof level."""
    W_, D_ = w + 2 * side, d + 0.7
    slab(b, x, y, z, W_, D_, 0.4, a, wall_m, top=M["roof"])
    z += 0.4
    for s in (-1, 1):
        px, py = rot(x, y, a, 0, s * (D_ / 2 - t / 2)); b.box(px, py, z, W_, t, hp, a, wall_m, top=M["coping"], us=1, vs=1)
        px, py = rot(x, y, a, s * (W_ / 2 - t / 2), 0); b.box(px, py, z, t, D_ - 2 * t, hp, a, wall_m, top=M["coping"], us=1, vs=1)
    return z


def roof_stuff(b, x, y, a, w, d, z, M, n):
    """Rooftop clutter on a coarse grid so pieces never overlap: tanks, AC units, vents, masts, stair huts."""
    cells = [(u, v) for u in np.arange(-w / 2 + 2.2, w / 2 - 2.1, 3.4) for v in np.arange(-d / 2 + 2.2, d / 2 - 2.1, 3.4)]
    if not cells: return
    for k in R.permutation(len(cells))[:n]:
        u, v = cells[k]; cx, cy = rot(x, y, a, u, v); kind = R.choice(["tank", "ac", "ac", "vent", "mast", "hut"])
        if kind == "tank":                                    # water tank on a steel stand
            for sx in (-0.85, 0.85):
                for sy in (-0.85, 0.85):
                    lx, ly = rot(cx, cy, a, sx, sy); b.box(lx, ly, z, 0.16, 0.16, 1.5, a, M["metal"], top=False, us=1, vs=1)
            slab(b, cx, cy, z + 1.5, 2.2, 2.2, 0.16, a, M["metal"])
            b.cyl(cx, cy, z + 1.66, 1.0, 2.1, M["tank"], segs=12)
            b.cyl(cx, cy, z + 3.76, 1.0, 0.4, M["tank"], segs=12, r_top=0.2)
            for zz in (z + 2.2, z + 3.2):                     # steel hoops
                b.cyl(cx, cy, zz, 1.04, 0.1, M["metal"], segs=12, cap=False)
        elif kind == "ac":                                    # condenser with a fan on top
            b.box(cx, cy, z, 1.6, 1.0, 1.0, a, M["ac"], us=1, vs=1)
            b.cyl(cx, cy, z + 1.0, 0.36, 0.06, M["grille"], segs=10)
        elif kind == "vent":
            b.cyl(cx, cy, z, 0.3, 1.4, M["metal"], segs=8, cap=False)
            b.cyl(cx, cy, z + 1.4, 0.48, 0.25, M["metal"], segs=8, r_top=0.12)
        elif kind == "mast":                                  # antenna mast with cross bars
            b.cyl(cx, cy, z, 0.07, 6.0, M["metal"], segs=5)
            for zz, L in ((z + 3.8, 1.6), (z + 5.0, 1.1)):
                q0, q1 = rot(cx, cy, a, -L / 2, 0), rot(cx, cy, a, L / 2, 0)
                b.tube((*q0, zz), (*q1, zz), 0.035, M["metal"], segs=4)
        else:                                                 # stair hut with a door
            slab(b, cx, cy, z, 2.4, 2.8, 2.5, a, M["hut"], top=M["roof"])
            dx, dy = rot(cx, cy, a, 0, -1.4 - 0.04)
            b.box(dx, dy, z, 0.9, 0.08, 2.05, a, M["door"], top=False, us=1, vs=1)


def shophouse(b, p, x, y, a, w, d, rank, M, others):
    pod = 4.4 if R.random() < 0.6 else 5.0
    b.box(x, y, 0, w, d, pod, a, M["shops"][R.integers(len(M["shops"]))], top=False)
    z1 = eave(b, p, x, y, a, w, d, pod, M)
    nf = int(R.integers(4, 8)) if rank <= 1 else int(R.integers(2, 6))
    m = M["houses"]() if side_clear(x, y, a, w, d, others) else M["houses_flat"]()   # balconies only with room beside
    spec = kit.SPECS[m]
    h = nf * spec.storey
    b.box(x, y, z1, w, d, h, a, m, top=False)
    facade_bits(b, x, y, a, w, d, z1, h, spec, M, others=others)
    if rank <= 2: blade_sign(b, x, y, a, w, d, spec, z1, h, M)
    top = z1 + h
    if R.random() < 0.3:      # tiled hip roof
        return hip_roof(b, x, y, top, w, d, a, 0.8, min(w, d) * 0.28, M, over_side=0.0)
    else:
        wall_m = M["cornice"][R.integers(len(M["cornice"]))]
        z = parapet(b, x, y, a, w, d, top, M, wall_m, side=0.0)
        roof_stuff(b, x, y, a, w, d, z, M, int(R.integers(2, 5)))
        if rank <= 1 and w > 7 and R.random() < 0.45:   # big shop-name board standing on the front parapet
            u = R.uniform(-w / 2 + 2.0, w / 2 - 2.0); bh = R.uniform(4.0, 6.0)
            bx, by = rot(x, y, a, u, -d / 2 + 0.35)
            b.box(bx, by, z + 1.2, 1.6, 0.25, bh, a, M["boards"][R.integers(len(M["boards"]))], top=False, us=1.6, vs=bh)
            slab(b, bx, by, z + 1.05, 1.8, 0.35, 0.15, a, M["metal"])
            slab(b, bx, by, z + 1.2 + bh, 1.8, 0.35, 0.15, a, M["metal"])
            for e in (-0.6, 0.6):
                lx, ly = rot(x, y, a, u + e, -d / 2 + 0.9)
                b.box(lx, ly, z, 0.16, 0.16, 1.2 + bh, a, M["metal"], us=1, vs=1)
                q0, q1 = rot(x, y, a, u + e, -d / 2 + 0.85), rot(x, y, a, u + e, -d / 2 + 0.45)
                b.tube((*q0, z + 1.5), (*q1, z + 1.2 + bh - 0.3), 0.04, M["metal"], segs=4)
        if R.random() < 0.35:     # small hip-roofed pavilion on the roof terrace
            pw, pd = min(5.0, w * 0.4), min(4.0, d * 0.4); px, py = rot(x, y, a, w / 2 - pw / 2 - 1.0, d / 2 - pd / 2 - 1.0)
            b.box(px, py, top + 0.4, pw, pd, 2.6, a, M["red"], top=False, us=1, vs=1)
            hip_roof(b, px, py, top + 3.0, pw, pd, a, 0.5, 1.2, M)
        return top + 4.5


def tower(b, p, x, y, a, w, d, rank, M):
    pod = 5.0
    b.box(x, y, 0, w, d, pod, a, M["shops"][R.integers(len(M["shops"]))], top=False)
    z1 = eave(b, p, x, y, a, w, d, pod, M)
    sb = R.uniform(1.5, 3.0); tx, ty = rot(x, y, a, 0, sb / 2); tw, td = w - sb, d - sb
    # roof terrace of the podium between the eave and the setback tower
    ring = obb(x, y, a, w, d)
    b.face([(*q, z1) for q in ring], [(q[0], q[1]) for q in ring], M["roof"])
    m = M["towers"](); spec = kit.SPECS[m]
    nf = int(R.integers(8, 17)); h = nf * spec.storey
    b.box(tx, ty, z1, tw, td, h, a, m, top=False)
    top = z1 + h
    cap = R.random()
    if cap < 0.45:   # pagoda tiers
        zr = parapet(b, tx, ty, a, tw, td, top, M, M["cornice"][0], hp=0.6)
        top = hip_roof(b, tx, ty, zr, tw * 0.7, td * 0.7, a, 0.6, 2.0, M)
        for k in range(int(R.integers(1, 3))):   # each tier rises out of the roof below it
            s = 0.5 - 0.15 * k
            b.box(tx, ty, zr + FASCIA, tw * s, td * s, top + 2.4 - zr - FASCIA, a, M["red"], top=False, us=1, vs=1)
            zr = top + 2.4
            top = hip_roof(b, tx, ty, zr, tw * s, td * s, a, 0.8, 1.8, M)
        b.cyl(tx, ty, top - 0.3, 0.25, 3.5, M["gold"], segs=6, r_top=0.04)
    else:            # LED crown block + mast + plant
        z = parapet(b, tx, ty, a, tw, td, top, M, M["cornice"][0], hp=0.6)
        slab(b, tx, ty, z + 0.6, tw + 0.5, td + 0.5, 0.9, a, M["led"], top=M["roof"])
        roof_stuff(b, tx, ty, a, tw, td, z + 1.5, M, 3)
        mx, my = rot(tx, ty, a, tw / 4, td / 4)
        b.cyl(mx, my, z + 1.5, 0.3, R.uniform(8, 16), M["metal"], segs=6, r_top=0.05)
        top = z + 1.5
    if rank <= 1:   # one big screen on the tower front, standing off the wall on brackets
        p0, u, n, L = wall_frame(tx, ty, a, tw, td, 0)
        sw = min(tw * 0.7, 10.0); sh = sw * 0.5; zs = z1 + R.uniform(4, max(4.5, h * 0.5 - sh))
        sx, sy = wpt(p0, u, n, L / 2, 0.75)
        panel(b, sx, sy, zs, math.atan2(u[1], u[0]), sw, sh, pick("wide"), depth=0.3)
        for s in (L / 2 - sw / 3, L / 2 + sw / 3):
            for z in (zs + 0.4, zs + sh - 0.6):
                bx, by = wpt(p0, u, n, s, 0.32)
                slab(b, bx, by, z, 0.12, 0.65, 0.12, math.atan2(u[1], u[0]), M["metal"])
    return top + 4


def gate(b, p, M):
    """Four-column paifang on stone plinths: two beams, gold plaque, tiled hip roofs, stone lions."""
    gx, gy = W(1515, 470); ga = math.pi / 2
    P = lambda s, t=0.0: rot(gx, gy, ga, s, t)
    for s, h in ((-7.2, 7.2), (-2.8, 9.6), (2.8, 9.6), (7.2, 7.2)):
        cx, cy = P(s)
        b.box(cx, cy, 0, 1.5, 1.5, 0.9, ga, M["stone"], top=M["stone"], us=1, vs=1)          # plinth
        b.box(cx, cy, 0.9, 1.25, 1.25, 0.25, ga, M["stone"], top=M["stone"], inset=0.15, us=1, vs=1)
        b.cyl(cx, cy, 1.15, 0.42, h - 1.15, M["red"], segs=10, cap=False)                    # round lacquer column
    for s0, s1, z in ((-7.6, -2.4, 5.6), (2.4, 7.6, 5.6)):   # side bays: beam + small roof
        cx, cy = P((s0 + s1) / 2)
        slab(b, cx, cy, z, s1 - s0, 0.7, 0.8, ga, M["red"])
        hip_roof(b, cx, cy, 7.2, s1 - s0, 1.1, ga, 0.7, 1.1, M)
    slab(b, gx, gy, 6.6, 7.0, 0.8, 0.9, ga, M["red"])               # main lower beam
    slab(b, gx, gy, 8.4, 7.0, 0.8, 1.2, ga, M["red"])               # main upper beam
    b.box(gx, gy, 7.5, 3.0, 1.0, 0.9, ga, M["plaque"], top=False, us=1, vs=1)   # gold plaque between the beams
    hip_roof(b, gx, gy, 9.6, 7.6, 1.6, ga, 1.0, 1.8, M)
    for s in (-1, 1):                                               # stone lions on the street side
        lx, ly = P(s * 4.6, 2.4)
        b.box(lx, ly, 0, 1.4, 1.8, 1.0, ga, M["stone"], top=M["stone"], us=1, vs=1)        # pedestal
        b.box(lx, ly, 1.0, 0.9, 1.3, 0.8, ga, M["stone"], top=M["stone"], us=1, vs=1)      # body
        hx, hy = P(s * 4.6, 2.75)
        b.box(hx, hy, 1.8, 0.8, 0.75, 0.75, ga, M["stone"], top=M["stone"], inset=0.08, us=1, vs=1)  # head
        b.sphere(*P(s * 4.3, 2.85), 2.0, 0.22, M["stone"], segs=6, rings=3)               # ball under the paw
    for s in (-1, 1):   # two big lanterns under the main beam
        lx, ly = P(s * 1.6)
        lantern(p, lx, ly, 6.6, M, s=1.7)


def build():
    name = "kitaygorod"; c = zone_coll(name); ground(name, c)
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    # NOTE: everything up to lay_out() also fixes the random stream the street layout is
    # drawn from: keep these calls (and their order) or the streets and spots move.
    towers = Picker(pool("KG_Tower", [((26, 28, 34), (14, 18, 26), dict(band=(150, 40, 40))), ((52, 56, 62), (22, 30, 40)),
                                      ((34, 40, 48), (16, 30, 40)), ((24, 38, 44), (14, 30, 38)),
                                      ((62, 60, 60), (24, 26, 32)), ((38, 34, 36), (20, 22, 28), dict(band=(190, 150, 80)))]))
    shops = shop_pool("KG", [(255, 80, 60), (255, 190, 70), (90, 220, 255), (255, 120, 90)], n=4, signs="china",
                      walls=[(116, 92, 84), (98, 94, 98), (128, 108, 92), (92, 100, 100)])
    red = mat("KG_Lacquer", plain("tx_kgred", (150, 34, 32), 16, "v", step=8, line_c=(100, 20, 20)))
    tile = mat("KG_GreenTileRoof", plain("tx_kgtile", (44, 92, 78), 14, "h", step=3, line_c=(26, 60, 52)))
    gold = mat("KG_Gold", color=(220, 170, 80), emit_color=(220, 170, 80), emit=0.6, metal=0.8, rough=0.3)
    lantern_m = mat("KG_Lantern", color=(255, 70, 40), emit_color=(255, 70, 40), emit=2.5)
    lantern_g = mat("KG_LanternGold", color=(255, 180, 70), emit_color=(255, 180, 70), emit=2.2)
    led = mat("KG_LED", color=(90, 220, 255), emit_color=(90, 220, 255), emit=2.5)
    cable = mat("KG_Cable", color=(16, 16, 18), rough=0.8)
    awn = [mat("KG_AwnRed", color=(190, 40, 34), emit_color=(255, 60, 40), emit=0.35),
           mat("KG_AwnCyan", color=(40, 150, 170), emit_color=(60, 220, 255), emit=0.35),
           mat("KG_AwnGold", color=(200, 150, 60), emit_color=(255, 190, 80), emit=0.35)]
    boards = [sign_board("KG_Board0", (140, 26, 24), (240, 190, 80)), sign_board("KG_Board1", (20, 20, 22), (255, 90, 60)),
              sign_board("KG_Board2", (20, 40, 46), (110, 230, 255))]
    brick = mat("KG_LanePaving", plain("tx_kglane", (78, 58, 56), 14, "hv", step=4, line_c=(56, 40, 40)))
    blocks, slots = lay_out(name, dict(block=1700, widths=[11, 7, 5, 4], jitter=0.5, width=(8, 15), depth=(10, 16),
                                       gap=(0, 1.0), setback=0.5), Excl())
    # ---- facades: real kit walls. Towers: dark ribbon glass on concrete panels.
    tower_cols = [((52, 54, 60), (150, 40, 40)), ((70, 74, 80), None), ((58, 64, 72), None), ((50, 62, 66), None),
                  ((78, 76, 76), None), ((60, 56, 58), (190, 150, 80))]
    for m_, (col, band) in zip(towers.m, tower_cols):
        kit.register(m_, kit.Spec(wall=col, glass=(20, 26, 36), bay=4.2, storey=3.6, ribbon=True, band=band,
                                  wall_set="concrete_panels", door=False, lit=0.18))
    # shophouse upper floors: warm plaster, old brick, tiled concrete; tall windows, some balconies
    house_specs = [
        ("KG_HouseOchre", dict(wall=(186, 150, 102), bay=3.0, win=(0.3, 0.26, 0.7, 0.84), band=(150, 50, 40))),
        ("KG_HouseBrick", dict(wall=(132, 74, 62), bay=3.2, win=(0.32, 0.26, 0.68, 0.82), wall_set="brick", arch=True)),
        ("KG_HouseCream", dict(wall=(206, 196, 174), bay=3.6, win=(0.3, 0.25, 0.7, 0.85), balcony=(70, 74, 78))),
        ("KG_HouseSage", dict(wall=(122, 140, 124), bay=3.0, win=(0.28, 0.25, 0.72, 0.8), band=(200, 190, 170))),
        ("KG_HouseSalmon", dict(wall=(196, 128, 106), bay=3.6, win=(0.3, 0.26, 0.7, 0.84), balcony=(150, 40, 36))),
        ("KG_HouseGrey", dict(wall=(120, 120, 126), bay=3.4, win=(0.25, 0.3, 0.75, 0.78), wall_set="concrete_panels",
                              band=(90, 92, 98))),
        ("KG_HouseRedBrick", dict(wall=(110, 52, 46), bay=3.0, win=(0.3, 0.26, 0.7, 0.82), wall_set="brick", band=(196, 160, 96))),
    ]
    house_mats = [kit.register(mat(n_, color=kw["wall"]), kit.Spec(storey=3.2, door=False, lit=0.4, **kw)) for n_, kw in house_specs]
    houses = Picker(house_mats)
    houses_flat = Picker([m_ for m_ in house_mats if kit.SPECS[m_].balcony is None])
    tx_ = lambda n_, c_: plain(n_, c_, 6)
    M = dict(
        red=red, tile=tile, gold=gold, lantern=lantern_m, lantern_g=lantern_g, led=led, cable=cable, boards=boards,
        shops=shops, houses=houses, houses_flat=houses_flat, towers=towers,
        metal=mat("KG_MetalDark", tx_("tx_kgmetal", (54, 56, 60)), rough=0.5, metal=0.5),
        ac=mat("KG_ACMetal", tx_("tx_kgac", (168, 170, 166)), rough=0.5, metal=0.3),
        grille=mat("KG_GrilleMetal", tx_("tx_kggrille", (34, 36, 40)), rough=0.6, metal=0.4),
        pipe=mat("KG_PipeMetal", tx_("tx_kgpipe", (92, 96, 98)), rough=0.5, metal=0.4),
        tank=mat("KG_TankMetal", tx_("tx_kgtank", (130, 134, 132)), rough=0.5, metal=0.5),
        hut=mat("KG_HutConcrete", tx_("tx_kghut", (150, 146, 138))),
        door=mat("KG_DoorMetal", tx_("tx_kgdoor", (60, 70, 66)), rough=0.5, metal=0.4),
        roof=M_roof, coping=mat("KG_CopingStone", tx_("tx_kgcoping", (150, 146, 140))),
        cornice=[mat("KG_CorniceStone", tx_("tx_kgcornice", (176, 168, 156))), mat("KG_CorniceBrick", tx_("tx_kgcorb", (120, 66, 56)))],
        stone=mat("KG_GateStone", tx_("tx_kgstone", (150, 146, 140))),
        blades=[],
        plaque=mat("KG_Plaque", color=(220, 170, 80), emit_color=(255, 190, 90), emit=1.2, metal=0.8, rough=0.3),
    )
    sidewalks(p, blocks, brick)
    fps, tops = [obb(x, y, a, w, d) for (x, y, a, w, d, _) in slots], []
    for i, (x, y, a, w, d, rank) in enumerate(slots):
        if R.random() < (0.3 if rank >= 2 else 0.12) and min(w, d) > 10:
            tops.append(tower(b, p, x, y, a, w, d, rank, M))
        else:
            tops.append(shophouse(b, p, x, y, a, w, d, rank, M, fps[:i] + fps[i + 1:]))
    on_bldg = lambda q: any(pip(q, fp) for fp in fps)
    # --- lane life (rank >= 2 only): lanterns hung wall to wall, stalls with awnings, cables overhead
    for A, B, u, n, L, rank in edges(blocks, min_rank=1, min_len=10):
        lw = LANE_W[min(rank, 3)]
        for t in np.arange(4, L - 4, 9.0 if rank >= 2 else 12.0):   # lantern strings across the lane, anchored in walls on both sides
            if R.random() < 0.35: continue
            q0, q1 = at(A, u, n, t, 1.2), at(A, u, n, t + R.uniform(-2, 2), -lw - 1.2)
            if not (on_bldg(q0) and on_bldg(q1)): continue
            if any(dseg(bq, q0, q1) < 1.2 for bq in M["blades"]): continue   # never through a blade sign
            z0 = R.uniform(7.2, 8.4); sag = 0.6
            pts = [(q0[0] + (q1[0] - q0[0]) * k / 4, q0[1] + (q1[1] - q0[1]) * k / 4, z0 - sag * math.sin(k / 4 * math.pi)) for k in range(5)]
            for a_, b_ in zip(pts[:-1], pts[1:]): p.tube(a_, b_, 0.025, cable, segs=3)
            for k in (1, 2, 3):
                lantern(p, pts[k][0], pts[k][1], pts[k][2] - 0.02, M, gold=(k == 2), s=0.8)
        if rank < 2: continue
        for t in np.arange(4, L - 4, R.uniform(6, 9)):   # power / data cables across the lane, wall to wall
            if R.random() < 0.5: continue
            q0, q1 = at(A, u, n, t, 1.0), at(A, u, n, t + R.uniform(-3, 3), -lw - 1.0)
            if on_bldg(q0) and on_bldg(q1) and not any(dseg(bq, q0, q1) < 1.2 for bq in M["blades"]):
                p.tube((*q0, R.uniform(9, 13)), (*q1, R.uniform(9, 13)), 0.03, cable, segs=3)
        ang = math.atan2(u[1], u[0])
        for t in np.arange(3, L - 3, 4.5):                # food stalls hugging the block edge, under the eaves
            if R.random() < 0.62: continue
            sx, sy = at(A, u, n, t, -0.6)
            p.box(sx, sy, 0.15, 2.2, 1.0, 0.95, ang, M["metal"], top=M["hut"], us=1, vs=1)        # counter
            ax_, ay_ = at(A, u, n, t, -0.95)
            for s in (-1.15, 1.15):                                                               # awning poles
                qx, qy = at(A, u, n, t + s, -2.0); p.box(qx, qy, 0.15, 0.08, 0.08, 2.05, ang, M["metal"], top=False, us=1, vs=1)
            slab(p, ax_, ay_, 2.2, 2.6, 2.3, 0.12, ang, awn[R.integers(len(awn))])
    # cyan LED kerb strips on the main streets (tech layer under the lanterns)
    for A, B, u, n, L, rank in edges(blocks, min_rank=1, max_rank=1, min_len=12):
        if R.random() < 0.5: continue
        mx, my = at(A, u, n, L / 2, 0.15)
        p.box(mx, my, 0.15, L - 6, 0.15, 0.12, math.atan2(u[1], u[0]), led, top=led)
    # holograms over three main-street corners, kept well inside the zone, floating clear of the roofs
    corners = [q for blk in blocks for (q, r_) in blk if r_ <= 1 and dedge(q, POLY[name]) > 12]
    for k in R.choice(len(corners), min(3, len(corners)), replace=False):
        hx, hy = corners[k]; size = R.uniform(10, 14)
        near = [t_ for fp, t_ in zip(fps, tops) if min(math.dist(q, (hx, hy)) for q in fp + [((fp[0][0] + fp[2][0]) / 2, (fp[0][1] + fp[2][1]) / 2)]) < size / 2 + 8]
        hologram(p, hx, hy, max([18.0] + [t_ + 2.5 for t_ in near]), size, ["koi", "fox", "idol"][int(k) % 3], a=R.uniform(0, 3))
    gate(b, p, M)
    b.finish(c); p.finish(c)
