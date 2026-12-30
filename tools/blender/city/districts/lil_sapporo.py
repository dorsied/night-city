"""District: lil_sapporo. Edit only this file (plus your own new files) for this district.
Shared helpers come from city/core.py; see its docstring for the rules."""
import math
import numpy as np
from city.core import *

# =====================================================================================
# LIL SAPPORO: calm middle class, ~5 floors, Odori-style park boulevard + TV tower.
# Dense mid-rise blocks (mansions with balcony bands, stepped tops, L-shapes, small
# offices, pencil buildings), shops with canvas awnings at street level, rooftop
# water tanks; Odori park cut into blocks by cross streets with flower beds,
# fountains and benches; a steel-lattice TV tower with a clock at its west end.
# =====================================================================================
FL = 3.1   # storey height


def ls_lay_out(zone, st, excl):
    """core.lay_out, but a slot that hits the park, the river or the zone edge is
    pushed deeper into its block (up to 18 m) before it is given up, so the
    blocks along Odori and the district edge get frontage too."""
    P = POLY[zone]
    if sum(P[i][0] * P[(i + 1) % len(P)][1] - P[(i + 1) % len(P)][0] * P[i][1] for i in range(len(P))) < 0:
        P = P[::-1]
    blocks = split_blocks([(q, 0) for q in P], st["block"], st["widths"], st["jitter"])
    slots, placed = [], []
    clear = RIVER_W / 2 + 4
    for blk in blocks:
        pts = [q for q, _ in blk]; m = len(blk)
        for i in range(m):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % m]
            L = math.dist(A, B)
            if L < 8: continue
            ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L; nx, ny = -uy, ux
            a = math.atan2(uy, ux)
            t = R.uniform(0, 2)
            while t < L - 6:
                w = min(R.uniform(*st["width"]), L - t)
                if w < 6: break
                d0 = R.uniform(*st["depth"]); ok = False
                for sb in np.arange(st["setback"], st["setback"] + 19, 3.0):
                    d = d0
                    for _ in range(2):
                        x = A[0] + ux * (t + w / 2) + nx * (sb + d / 2); y = A[1] + uy * (t + w / 2) + ny * (sb + d / 2)
                        fp = obb(x, y, a, w, d)
                        ok = all(pip(q, pts) for q in fp) and all(dedge(q, P) > 6 for q in fp) \
                            and all(river_d(q) > clear for q in fp + [(x, y)]) and not any(excl.hit(q, 2) for q in fp + [(x, y)]) \
                            and not any(overlap(fp, o) for o in placed)
                        if ok: break
                        d *= 0.7
                    if ok: break
                if ok:
                    placed.append(fp); slots.append((x, y, a, w, d, rank if sb < st["setback"] + 1 else 3))
                t += w + R.uniform(*st["gap"])
    return blocks, slots


def ls_lamps(p, blocks, zone, every, max_rank, blades=()):
    """Lamps at the kerb, just outside the block (the pavement in front of the shops
    is only 1.2 m deep and the awnings reach over it); none under a blade sign."""
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            for t in np.arange(6, L - 4, every):
                q = (A[0] + ux * t + uy * 0.4, A[1] + uy * t - ux * 0.4)
                if river_d(q) > RIVER_W / 2 + 3 and pip(q, POLY[zone]) and all(math.dist(q, b_) > 1.6 for b_ in blades):
                    p.cyl(*q, 0.15, 0.1, 5.0, M_metal, segs=4, cap=False)
                    p.box(*q, 5.0, 0.9, 0.35, 0.25, math.atan2(uy, ux), M_neon["warm"])


def ls_tree(p, x, y, z, s, crown):
    """Light street tree (26 tris)."""
    p.cyl(x, y, z, 0.18 * s, 2.4 * s, M_bark, segs=3, cap=False)
    p.sphere(x, y, z + 3.4 * s, 1.6 * s, crown, segs=5, rings=3, scale=(1, 1, 0.9))


def ls_street_trees(p, blocks, zone, every, max_rank, crown, fps=()):
    """Street trees only where they are clear of every building (and its awnings)."""
    for blk in blocks:
        for i in range(len(blk)):
            (A, rank), (B, _) = blk[i], blk[(i + 1) % len(blk)]
            if rank > max_rank: continue
            L = math.dist(A, B); ux, uy = (B[0] - A[0]) / L, (B[1] - A[1]) / L
            last = -99.0
            for t in np.arange(9, L - 4, every):
                q = (A[0] + ux * t - uy * 0.6, A[1] + uy * t + ux * 0.6)
                if t - last >= 15 and river_d(q) > RIVER_W / 2 + 3 and pip(q, POLY[zone]) and not any(pip(q, f) or dedge(q, f) < 2.4 for f in fps):
                    ls_tree(p, *q, 0.15, R.uniform(0.85, 1.1), crown); last = t


# --- geometry helpers (real geometry, UVs in metres, closed where seen from below) -------
_TR = np.random.default_rng(31337)   # own stream: never shifts the street layout (core.R)


def ptex(name, col, noise=8, **kw):
    """Plain-colour material with a tiny noise texture, so city_look.gd maps it to a
    PBR scan by the keyword in its name (Metal, Wood, Awn, Stone, Tank, ...)."""
    a = np.zeros((8, 8, 3)); a[:] = col; a += (_TR.random((8, 8, 1)) - 0.5) * noise
    return mat(name, to_image("tx_" + name, u8(a)), **kw)


def qf(b, pts, m, want):
    """Face with metre UVs, wound so its normal points along `want`."""
    p = np.array(pts, float); n = np.cross(p[1] - p[0], p[2] - p[0])
    if np.dot(n, want) < 0:
        p = p[::-1]; n = -n
    e1 = p[1] - p[0]; e1 /= max(np.linalg.norm(e1), 1e-9); e2 = np.cross(n / max(np.linalg.norm(n), 1e-9), e1)
    b.face([tuple(q) for q in p], [(float(np.dot(q - p[0], e1)), float(np.dot(q - p[0], e2))) for q in p], m)


def solid(b, x, y, z0, w, d, h, a, m, top=None, bottom=True, sides=(0, 1, 2, 3)):
    """Closed box (side 0 = local -y); faces only where they can be seen."""
    ca, sa = math.cos(a), math.sin(a)
    loc = [(-w / 2, -d / 2), (w / 2, -d / 2), (w / 2, d / 2), (-w / 2, d / 2)]
    B = [(x + lx * ca - ly * sa, y + lx * sa + ly * ca) for lx, ly in loc]
    for i in sides:
        j = (i + 1) % 4; L = w if i % 2 == 0 else d
        b.face([(*B[i], z0), (*B[j], z0), (*B[j], z0 + h), (*B[i], z0 + h)], [(0, z0), (L, z0), (L, z0 + h), (0, z0 + h)], m)
    if top is not False:
        b.face([(*q, z0 + h) for q in B], list(loc), top or m)
    if bottom:
        b.face([(*q, z0) for q in B[::-1]], list(loc[::-1]), m)


def storeys(h, storey):
    """The kit's storey split of a wall of height h (kit.house_wall)."""
    nf = max(1, int(math.floor(h / storey + 0.3)))
    return nf, h / nf


def awning(b, x, y, a, w, m, z=2.62, out=1.3, drop=0.32, val=0.2):
    """Canvas awning under the shop sign: sloped plate with thickness, front valance
    and side cheeks, all closed so it reads from below. (x, y) = wall front centre."""
    P = lambda u, v, zz: np.array((*rot(x, y, a, u, v), zz))
    up = np.array((0, 0, 1.0)); fw = np.array((*rot(0, 0, a, 0, -1), 0.0)); sd = np.array((*rot(0, 0, a, 1, 0), 0.0))
    hw, t, z1 = w / 2, 0.05, z - drop
    qf(b, [P(-hw, 0, z), P(hw, 0, z), P(hw, -out, z1), P(-hw, -out, z1)], m, up + fw)
    qf(b, [P(-hw, 0, z - t), P(hw, 0, z - t), P(hw, -out, z1 - t), P(-hw, -out, z1 - t)], m, -up)
    qf(b, [P(-hw, -out, z1), P(hw, -out, z1), P(hw, -out, z1 - val), P(-hw, -out, z1 - val)], m, fw)
    qf(b, [P(-hw, -out + t, z1 - t), P(hw, -out + t, z1 - t), P(hw, -out + t, z1 - val), P(-hw, -out + t, z1 - val)], m, -fw)
    qf(b, [P(-hw, -out, z1 - val), P(hw, -out, z1 - val), P(hw, -out + t, z1 - val), P(-hw, -out + t, z1 - val)], m, -up)
    for s in (-1, 1):
        qf(b, [P(s * hw, 0, z), P(s * hw, -out, z1), P(s * hw, -out, z1 - val), P(s * hw, 0, z - t)], m, s * sd)


def cornice(b, x, y, a, w, d, z, M, t=0.4, o=0.3, par=0.7):
    """Chunky cornice slab (closed underside) carrying the roof, low parapet on top."""
    W_, D_ = w + 2 * o, d + 2 * o
    solid(b, x, y, z, W_, D_, t, a, M["cornice"], top=M_roof)
    if par:
        th = 0.24; z1 = z + t
        for (du, dv, pw, pd) in ((0, -D_ / 2 + th / 2, W_, th), (0, D_ / 2 - th / 2, W_, th),
                                 (-W_ / 2 + th / 2, 0, th, D_ - 2 * th), (W_ / 2 - th / 2, 0, th, D_ - 2 * th)):
            solid(b, *rot(x, y, a, du, dv), z1, pw, pd, par, a, M["cornice"], bottom=False)
    return z + t


class Roof:
    """Free rectangle on a roof (local u, v around the building centre); items
    get packed without overlapping each other or the parapet."""
    def __init__(self, x, y, a, u0, v0, w, d, z):
        self.x, self.y, self.a, self.z = x, y, a, z
        self.r = (u0 - w / 2 + 0.6, u0 + w / 2 - 0.6, v0 - d / 2 + 0.6, v0 + d / 2 - 0.6); self.used = []

    def spot(self, fw, fd, tries=8):
        u0, u1, v0, v1 = self.r
        if u1 - u0 < fw or v1 - v0 < fd: return None
        for _ in range(tries):
            u, v = R.uniform(u0 + fw / 2, u1 - fw / 2), R.uniform(v0 + fd / 2, v1 - fd / 2)
            if all(abs(u - pu) > (fw + pw) / 2 + 0.3 or abs(v - pv) > (fd + pd) / 2 + 0.3 for pu, pv, pw, pd in self.used):
                self.used.append((u, v, fw, fd)); return rot(self.x, self.y, self.a, u, v)
        return None


def ac_unit(b, x, y, z, a, M):
    solid(b, x, y, z, 1.0, 0.75, 0.8, a, M["ac"], bottom=False)
    b.cyl(*rot(x, y, a, 0, 0), z + 0.8, 0.28, 0.06, M["grille"], segs=8)


def water_tank(b, x, y, z, a, M):
    for su in (-1, 1):
        for sv in (-1, 1):
            solid(b, *rot(x, y, a, su * 0.8, sv * 0.8), z, 0.16, 0.16, 1.2, a, M_metal, bottom=False)
    solid(b, x, y, z + 1.2, 2.1, 2.1, 0.12, a, M_metal)
    b.cyl(x, y, z + 1.32, 1.05, 1.9, M["tank"], segs=8, cap=False)
    b.cyl(x, y, z + 3.22, 1.1, 0.5, M["tank"], segs=8, r_top=0.15)


def roof_kit(b, rf, M, big=False):
    """Elevator / stair room, water tank, AC units, vents and an antenna."""
    a, z = rf.a, rf.z
    q = rf.spot(3.0, 3.6)
    if q:
        solid(b, *q, z, 3.0, 3.6, 2.6, a, M["stone"], top=False, bottom=False)
        solid(b, *q, z + 2.6, 3.3, 3.9, 0.25, a, M["cornice"], top=M_roof)
        dx, dy = rot(q[0], q[1], a, 0, -1.84)
        qf(b, [(*rot(dx, dy, a, -0.5, 0), z), (*rot(dx, dy, a, 0.5, 0), z), (*rot(dx, dy, a, 0.5, 0), z + 2.1), (*rot(dx, dy, a, -0.5, 0), z + 2.1)],
           kit.door_mat(), np.array((*rot(0, 0, a, 0, -1), 0.0)))
    if R.random() < 0.6:
        q = rf.spot(2.4, 2.4)
        if q: water_tank(b, *q, z, a, M)
    for _ in range(int(R.integers(1, 4 if big else 3))):
        q = rf.spot(1.0, 0.75)
        if q: ac_unit(b, *q, z, a, M)
    for _ in range(int(R.integers(0, 3))):
        q = rf.spot(0.6, 0.6)
        if q:
            b.cyl(*q, z, 0.2, 1.1, M_metal, segs=6, cap=False)
            b.cyl(*q, z + 1.1, 0.34, 0.18, M_metal, segs=6)
    if R.random() < 0.35:
        q = rf.spot(0.4, 0.4)
        if q:
            b.cyl(*q, z, 0.06, 5.0, M_metal, segs=4, cap=False)
            for k, hz in enumerate((3.4, 4.4)):
                L = 1.4 - 0.4 * k; ca, sa = math.cos(a), math.sin(a)
                b.tube((q[0] - ca * L / 2, q[1] - sa * L / 2, z + hz), (q[0] + ca * L / 2, q[1] + sa * L / 2, z + hz), 0.035, M_metal, segs=3)


BLADES = []   # blade sign positions (lamps keep clear of them)


def ls_ad(b, x, y, a, w, d, h, rate, wide_ok, z_max=14.0):
    """core.street_ad, but only blade signs where balconies or fins stick out."""
    if R.random() > rate or h < 7: return
    if wide_ok and R.random() < 0.55:
        kind = R.choice(["wide", "square"]); sw = min(w * R.uniform(0.45, 0.75), 14); sh = sw * (0.5 if kind == "wide" else 1.0)
        z = R.uniform(4.4, max(4.5, min(z_max, h - 1) - sh))
        if z + sh > h: return
        px, py = rot(x, y, a, R.uniform(-(w - sw) / 2, (w - sw) / 2), -d / 2 - 0.3)
        panel(b, px, py, z, a, sw, sh, pick(kind))
    else:   # vertical kanban sticking out over the pavement
        bh = min(h - 4.5, R.uniform(6, 12))
        bx, by = rot(x, y, a, R.choice([-1, 1]) * (w / 2 - 0.8), -d / 2 - 1.15)
        BLADES.append((bx, by))
        panel(b, bx, by, 3.9, a + math.pi / 2, 1.8, bh, pick("tall"), depth=0.4)


def ls_house(b, x, y, a, w, d, rank, M, oc=0.3):
    """oc: cornice overhang, kept below half the gap to the nearest neighbour so
    neighbouring cornices never overlap (coplanar fronts would z-fight)."""
    f = int(R.choice([4, 5, 5, 5, 5, 6, 6, 7, 8]))
    kind = R.choice(["mansion", "mansion", "setback", "lshape", "office", "plain"] + (["pencil"] if w < 15 else []))
    m = M["office"]() if kind == "office" else M["facs"]()
    if kind == "pencil":
        f = max(f, 7)
    h = 3.5 + (f - 1) * FL
    shop = rank <= 2 and R.random() < 0.7
    b.box(x, y, 0, w, d, 3.5, a, M["shops"][R.integers(len(M["shops"]))] if shop else m, top=False)
    if shop and R.random() < 0.75:
        k = int(R.integers(1, 3)); sw = w / k
        for j in range(k):   # one awning per shop unit, each its own colour
            ax, ay = rot(x, y, a, -w / 2 + sw * (j + 0.5), -d / 2)
            awning(b, ax, ay, a, sw - 0.8, M["canvas"][R.integers(len(M["canvas"]))])
    if kind == "setback":
        z1 = 3.5 + (f - 3) * FL
        b.box(x, y, 3.5, w, d, z1 - 3.5, a, m, top=False)
        z2 = cornice(b, x, y, a, w, d, z1, M, t=0.3, o=min(0.2, oc), par=0.9)
        sx, sy = rot(x, y, a, 0, 1.2)
        b.box(sx, sy, z2, w - 3, d - 3, 2 * FL, a, m, top=False)
        top = cornice(b, sx, sy, a, w - 3, d - 3, z2 + 2 * FL, M)
        rf = Roof(x, y, a, 0, 1.2, w - 3, d - 3, top)
    else:
        b.box(x, y, 3.5, w, d, h - 3.5, a, m, top=False)
        top = cornice(b, x, y, a, w, d, h, M, t=0.45 if kind == "office" else 0.4, o=oc)
        rf = Roof(x, y, a, 0, 0, w, d, top)
        if kind == "lshape":   # two more storeys over the left half
            lx, ly = rot(x, y, a, -w / 4 + 0.15, 0)   # clear of the parapet ring
            b.box(lx, ly, top, w / 2 - 0.3, d - 0.6, 2 * FL, a, m, top=False)
            cornice(b, lx, ly, a, w / 2 - 0.3, d - 0.6, top + 2 * FL, M, t=0.3, o=0.15)
            rf = Roof(x, y, a, w / 4 + 0.4, 0, w / 2 - 0.8, d, top)
    nf, fh = storeys(h - 3.5, FL)
    if kind == "mansion":   # continuous balconies with solid parapets at every upper floor line
        bw = w - 2.4
        for k in range(1, nf):
            zf = 3.5 + k * fh
            bx, by = rot(x, y, a, 0, -d / 2 - 0.6)
            solid(b, bx, by, zf - 0.14, bw, 1.2, 0.28, a, M["balc"], sides=(0, 1, 3))   # swallows the kit's string course
            fx, fy = rot(x, y, a, 0, -d / 2 - 1.15)
            solid(b, fx, fy, zf + 0.14, bw, 0.1, 1.0, a, M["balc"], bottom=False)
            for s in (-1, 1):
                sx, sy = rot(x, y, a, s * (bw / 2 - 0.05), -d / 2 - 0.55)
                solid(b, sx, sy, zf + 0.14, 0.1, 1.0, 1.0, a, M["balc"], bottom=False, sides=(1, 3))
            if R.random() < 0.5:   # outdoor AC unit on the balcony
                cx, cy = rot(x, y, a, R.choice([-1, 1]) * (bw / 2 - 0.7), -d / 2 - 0.45)
                solid(b, cx, cy, zf + 0.14, 0.8, 0.3, 0.6, a, M["ac"], bottom=False)
    if kind == "office":    # sun-shade fins at the floor lines
        for k in range(1, nf):
            bx, by = rot(x, y, a, 0, -d / 2 - 0.4)
            solid(b, bx, by, 3.5 + k * fh - 0.12, w - 2.4, 0.8, 0.24, a, M["fin"], sides=(0, 1, 3))
    # drainpipe down a front corner (starts above the shop sign)
    s = R.choice([-1, 1]); px, py = rot(x, y, a, s * (w / 2 - 0.2), -d / 2 - 0.2)
    pz = 3.5 if shop else 0.0
    b.cyl(px, py, pz, 0.07, (z1 if kind == "setback" else h) - pz, M["pipe"], segs=4, cap=False)
    roof_kit(b, rf, M, big=kind == "office")
    if rank <= 1:
        ls_ad(b, x, y, a, w, d, h, 0.16, kind not in ("mansion", "office"))
    return top


SEG7 = {"1": "bc", "2": "abged", "0": "abcdef", "3": "abgcd"}


def clock(b, x, y, z, a, M):
    """Digital clock (12:00) on a dark panel: real emissive segments, no texture."""
    solid(b, x, y, z, 7.2, 0.4, 3.2, a, M["clockbox"])
    em = M_neon["warm"]; fw = np.array((*rot(0, 0, a, 0, -1), 0.0))
    v = -0.24; sw, sh, t = 0.9, 1.1, 0.16    # segment length / half digit height / thickness
    def bar(u0, z0, u1, z1):
        qf(b, [(*rot(x, y, a, u0, v), z0), (*rot(x, y, a, u1, v), z0), (*rot(x, y, a, u1, v), z1), (*rot(x, y, a, u0, v), z1)], em, fw)
    zc = z + 1.6
    for k, ch in enumerate("1200"):
        uc = -2.7 + k * 1.5 + (0.5 if k > 1 else 0)
        for sgm in SEG7[ch]:
            if sgm == "a": bar(uc - sw / 2, zc + sh - t, uc + sw / 2, zc + sh)
            if sgm == "g": bar(uc - sw / 2, zc - t / 2, uc + sw / 2, zc + t / 2)
            if sgm == "d": bar(uc - sw / 2, zc - sh, uc + sw / 2, zc - sh + t)
            if sgm == "b": bar(uc + sw / 2 - t, zc + t / 2, uc + sw / 2, zc + sh - t)
            if sgm == "c": bar(uc + sw / 2 - t, zc - sh + t, uc + sw / 2, zc - t / 2)
            if sgm == "f": bar(uc - sw / 2, zc + t / 2, uc - sw / 2 + t, zc + sh - t)
            if sgm == "e": bar(uc - sw / 2, zc - sh + t, uc - sw / 2 + t, zc - t / 2)
    for dz in (0.35, -0.35):
        bar(-0.2, zc + dz - 0.09, -0.02, zc + dz + 0.09)


def tv_tower(b, x, y, ang, M):
    """Sapporo-style TV tower: four splayed steel legs with braces, glazed deck with a
    closed underside, digital clocks, red/white banded antenna."""
    H = 90.0; r0, r1 = 9.0, 3.2
    hw = lambda z: r0 + (r1 - r0) * z / H
    def leg(sx, sy, z): return (*rot(x, y, ang, sx * hw(z), sy * hw(z)), z)
    C = [(-1, -1), (1, -1), (1, 1), (-1, 1)]
    for sx, sy in C:
        b.tube(leg(sx, sy, 0), leg(sx, sy, H), 0.55, M["steel"], segs=6)
        solid(b, *rot(x, y, ang, sx * r0, sy * r0), 0, 2.4, 2.4, 1.2, ang, M["stone"], bottom=False)
    levels = [0, 14, 27, 39, 50, 60, 69, 77, 84, H]
    for i in range(1, len(levels)):
        z0, z1 = levels[i - 1], levels[i]
        for k in range(4):
            (ax, ay), (bx, by) = C[k], C[(k + 1) % 4]
            b.tube(leg(ax, ay, z1), leg(bx, by, z1), 0.22, M["steel"], segs=4)
            b.tube(leg(ax, ay, z0), leg(bx, by, z1), 0.15, M["steel"], segs=4)
            b.tube(leg(bx, by, z0), leg(ax, ay, z1), 0.15, M["steel"], segs=4)
    # base building between the legs, with a cornice
    b.box(x, y, 0, 12, 12, 8, ang, M["base"], top=False)
    cornice(b, x, y, ang, 12, 12, 8, M, t=0.5, o=0.4, par=0.8)
    # observation deck (two glazed storeys), closed underside, roof plate
    solid(b, x, y, H - 2.6, 10.4, 10.4, 0.6, ang, M["fin"], top=False)
    b.box(x, y, H - 2, 9.5, 9.5, 6.5, ang, M["deck"], top=False)
    solid(b, x, y, H + 4.5, 10.4, 10.4, 0.5, ang, M["fin"], top=M_roof)
    solid(b, x, y, H + 5.0, 6.0, 6.0, 1.2, ang, M["stone"], top=M_roof, bottom=False)
    for s in (1, -1):   # the big clocks facing the park, hung in the lattice
        clock(b, *rot(x, y, ang + s * math.pi / 2, 0, -5.0), H - 13, ang + s * math.pi / 2, M)
    # antenna: red/white banded mast
    zz, r = H + 6.2, 1.6
    for k in range(8):
        r2 = 1.6 - 0.8 * (k + 1) / 8
        b.cyl(x, y, zz, r, 2.6, M["mast_r"] if k % 2 == 0 else M["mast_w"], segs=8, r_top=r2, cap=k == 7)
        zz += 2.6; r = r2
    b.cyl(x, y, zz, 0.35, 12, M_metal, segs=6, r_top=0.08)
    b.box(x, y, zz + 12, 0.6, 0.6, 0.6, 0, M_neon["pink"])


def park_bench(p, x, y, z, a, M):
    """Park bench: wooden seat and back, two dark metal frames."""
    solid(p, x, y, z + 0.42, 1.8, 0.48, 0.07, a, M["bench"])
    solid(p, *rot(x, y, a, 0, 0.22), z + 0.55, 1.8, 0.06, 0.42, a, M["bench"])
    for s in (-1, 1):
        solid(p, *rot(x, y, a, s * 0.75, 0), z, 0.08, 0.48, 0.42, a, M_metal, top=False, bottom=False)


def fountain(p, x, y, z, M, n=20):
    """Basin with a real rim (outer wall, top, inner wall), water surface, pedestal,
    upper bowl and a lit jet."""
    ro, ri, hr = 5.0, 4.5, 0.6
    p.cyl(x, y, z, ro, hr, M["curb"], segs=n, cap=False)
    up = np.array((0, 0, 1.0))
    for k in range(n):
        t0, t1 = 2 * math.pi * k / n, 2 * math.pi * (k + 1) / n
        c0, c1 = (math.cos(t0), math.sin(t0)), (math.cos(t1), math.sin(t1))
        qf(p, [(x + ro * c0[0], y + ro * c0[1], z + hr), (x + ro * c1[0], y + ro * c1[1], z + hr),
               (x + ri * c1[0], y + ri * c1[1], z + hr), (x + ri * c0[0], y + ri * c0[1], z + hr)], M["curb"], up)
        mid = np.array((-(c0[0] + c1[0]), -(c0[1] + c1[1]), 0.0))
        qf(p, [(x + ri * c0[0], y + ri * c0[1], z + 0.4), (x + ri * c1[0], y + ri * c1[1], z + 0.4),
               (x + ri * c1[0], y + ri * c1[1], z + hr), (x + ri * c0[0], y + ri * c0[1], z + hr)], M["curb"], mid)
    p.poly([(x + ri * math.cos(2 * math.pi * k / n), y + ri * math.sin(2 * math.pi * k / n)) for k in range(n)], z + 0.4, M_water)
    p.cyl(x, y, z + 0.4, 0.7, 1.0, M["curb"], segs=10, cap=False)
    p.cyl(x, y, z + 1.4, 0.8, 0.35, M["curb"], segs=12, r_top=1.9, top_m=M_water)
    p.cyl(x, y, z + 1.75, 0.16, 1.6, M_neon["mint"], segs=6)


def build():
    name = "lil_sapporo"; c = zone_coll(name); ground(name, c); BLADES.clear()
    b, p = MB("Buildings_" + name), MB("Props_" + name)
    rw = np.zeros((32, 8, 3)); rw[:] = (230, 230, 236); rw[::8] = (200, 60, 64); rw[1::8] = (200, 60, 64); rw[2::8] = (200, 60, 64); rw[3::8] = (200, 60, 64)
    clk = np.zeros((16, 32, 3)); clk[:] = (16, 20, 24)
    for k, dg in enumerate([(4, 7, 9, 10), (14, 17, 20, 23)]):   # "12:00"-ish segment digits
        for x0 in dg:
            clk[4:12, x0 + 2:x0 + 4] = (240, 236, 220); clk[4:6, x0:x0 + 3] = (240, 236, 220)
    clk[6, 15:17] = clk[9, 15:17] = (240, 236, 220)
    M = dict(
        facs=Picker(pool("LS_Facade", [((226, 226, 230), (70, 80, 96)), ((214, 204, 186), (70, 64, 60)), ((186, 188, 192), (60, 66, 80)),
                                       ((160, 96, 80), (50, 44, 48), dict(band=(190, 180, 170))), ((120, 140, 160), (40, 50, 66)),
                                       ((236, 226, 206), (90, 70, 60), dict(band=(120, 90, 70))), ((150, 160, 150), (50, 60, 60)),
                                       ((200, 190, 200), (66, 60, 80)), ((198, 176, 150), (70, 60, 56)), ((140, 90, 70), (40, 36, 40), dict(band=(170, 150, 130)))])),
        office=Picker(pool("LS_Office", [((150, 170, 186), (60, 84, 104), dict(band=(200, 204, 210))), ((210, 212, 214), (70, 92, 110)),
                                         ((116, 124, 132), (50, 70, 90), dict(band=(170, 176, 180)))])),
        shops=shop_pool("LS", [WARM, (220, 240, 255), (255, 210, 220)], n=4),
        balc=mat("LS_Balcony", plain("tx_lsbalc", (200, 200, 204), 10, "v", step=4)),
        canvas=[mat(f"LS_Awning{i}", plain(f"tx_lsawn{i}", col, 10, "v", step=4, line_c=mix(col, (240, 236, 226), 0.5)))
                for i, col in enumerate([(60, 92, 78), (150, 82, 62), (58, 70, 104), (196, 186, 164), (124, 60, 72)])],
        tank=mat("LS_Tank", plain("tx_lstank", (196, 200, 204), 8, "h", step=4)),
        steel=mat("LS_TVSteel", color=(200, 92, 58), rough=0.6, metal=0.3),
        base=fac_mat("LS_TVBase", (210, 206, 200), (60, 70, 84), floors=2),
        deck=mat("LS_TVDeck", plain("tx_lsdeck", (70, 88, 104), 8, "h", step=8, line_c=(210, 210, 214))),
        mast=mat("LS_TVTower", to_image("tx_tvtower", u8(rw))),
        clock=mat("LS_Clock", to_image("tx_lsclock", u8(clk)), emit_img=to_image("tx_lsclock_e", u8(clk)), emit=1.4, rough=0.3),
    )
    crown = mat("LS_Crown", plain("tx_lscrown", mix(MINT, DEEP, 0.5), 30, speck=(mix(GRASS, (230, 200, 120), 0.2), 0.1)))
    flowers = mat("LS_Flowers", plain("tx_lsflower", (60, 80, 60), 20, speck=((190, 150, 210), 0.35)))
    bench = mat("LS_Bench", plain("tx_lsbench", (92, 70, 52), 10, "h", step=3))
    # ^ the materials above draw from core.R; they stay in this order so the street
    # layout (cut from the same stream below) never moves.
    # Facade kit specs (real recessed windows, doors, shop fronts): Japanese mid-rise
    # mansions with wide sliding windows, tiled and brick walls, ribbon-glazed offices.
    FS = [dict(wall_set="concrete_panels", bay=3.6, win=(0.1, 0.3, 0.9, 0.86)),
          dict(wall_set="plaster", bay=3.0, win=(0.28, 0.3, 0.72, 0.82)),
          dict(wall_set="concrete_wall", bay=3.2, win=(0.15, 0.3, 0.85, 0.8)),
          dict(wall_set="brick", bay=2.8, win=(0.25, 0.3, 0.75, 0.82), band=(190, 180, 170)),
          dict(wall_set="concrete_panels", bay=3.4, win=(0.12, 0.32, 0.88, 0.84)),
          dict(wall_set="plaster", bay=2.6, win=(0.25, 0.3, 0.75, 0.8), band=(150, 120, 96)),
          dict(wall_set="concrete_wall", bay=3.6, win=(0.1, 0.3, 0.9, 0.85)),
          dict(wall_set="plaster", bay=3.0, win=(0.2, 0.3, 0.8, 0.82), arch=True),
          dict(wall_set="brick", bay=3.0, win=(0.22, 0.3, 0.78, 0.82)),
          dict(wall_set="brick", bay=2.8, win=(0.25, 0.3, 0.75, 0.8), band=(170, 150, 130))]
    WALLS = [(226, 226, 230), (214, 204, 186), (186, 188, 192), (160, 96, 80), (120, 140, 160),
             (236, 226, 206), (150, 160, 150), (200, 190, 200), (198, 176, 150), (140, 90, 70)]
    for m_, wc, kw in zip(M["facs"].m, WALLS, FS):
        kit.register(m_, kit.Spec(wall=wc, storey=FL, lit=0.32, **kw))
    for m_, wc in zip(M["office"].m, [(150, 170, 186), (210, 212, 214), (116, 124, 132)]):
        kit.register(m_, kit.Spec(wall=wc, glass=(50, 70, 90), storey=FL, bay=1.8, ribbon=True, win=(0.03, 0.28, 0.97, 0.8),
                                  wall_set="concrete_panels", lit=0.15))
    kit.register(M["base"], kit.Spec(wall=(210, 206, 200), storey=4.0, bay=2.0, ribbon=True, win=(0.03, 0.25, 0.97, 0.85),
                                     wall_set="concrete_panels", lit=0.4))
    M.update(
        deck=kit.register(mat("LS_TVDeckPanel", color=(78, 92, 108)),
                          kit.Spec(wall=(78, 92, 108), storey=3.25, bay=1.6, ribbon=True, win=(0.03, 0.12, 0.97, 0.9),
                                   wall_set="concrete_panels", door=False, lit=0.6)),
        canvas=[ptex(f"LS_Awn{i}", col, 6) for i, col in enumerate([(60, 92, 78), (150, 82, 62), (58, 70, 104), (196, 186, 164), (124, 60, 72)])],
        balc=ptex("LS_BalconyStone", (204, 204, 206), 6), fin=ptex("LS_FinMetal", (170, 174, 180), 6),
        cornice=ptex("LS_CorniceStone", (176, 172, 166), 6), stone=ptex("LS_RoofRoomStone", (150, 150, 152), 6),
        ac=ptex("LS_ACMetal", (196, 198, 196), 6), grille=ptex("LS_GrilleMetal", (40, 42, 46), 4),
        pipe=ptex("LS_PipeMetal", (110, 112, 116), 4), tank=ptex("LS_Tank", (200, 204, 208), 6),
        clockbox=ptex("LS_ClockMetal", (26, 30, 34), 4), bench=ptex("LS_BenchWood", (120, 84, 56), 8),
        mast_r=mat("LS_MastRed", color=(200, 60, 64), rough=0.5), mast_w=mat("LS_MastWhite", color=(230, 230, 236), rough=0.5),
        curb=ptex("LS_CurbStone", (150, 146, 140), 6), bin=ptex("LS_BinMetal", (70, 84, 80), 4),
    )
    P = POLY[name]
    s0 = ((P[0][0] + P[3][0]) / 2, (P[0][1] + P[3][1]) / 2); s1 = ((P[1][0] + P[2][0]) / 2, (P[1][1] + P[2][1]) / 2)
    ang = math.atan2(s1[1] - s0[1], s1[0] - s0[0]); L = math.dist(s0, s1)
    blocks, slots = ls_lay_out(name, dict(block=2700, widths=[14, 9, 7], jitter=0.3, width=(10, 22), depth=(11, 17),
                                       gap=(0, 2.5), setback=1.2), Excl(capsules=[(*s0, *s1, 16)]))
    sidewalks(p, blocks, M_paving)
    fps = [obb(x, y, a, w, d) for (x, y, a, w, d, rank) in slots]
    def gap(i):   # distance from footprint i to its nearest neighbour
        g = 99.0
        for j, fq in enumerate(fps):
            if j == i: continue
            g = min(g, min(dedge(q, fq) for q in fps[i]), min(dedge(q, fps[i]) for q in fq))
        return g
    for i, (x, y, a, w, d, rank) in enumerate(slots):
        ls_house(b, x, y, a, w, d, rank, M, oc=max(0.0, min(0.3, gap(i) / 2 - 0.05)))
    ls_lamps(p, blocks, name, every=28, max_rank=1, blades=BLADES)
    ls_street_trees(p, blocks, name, every=6, max_rank=1, crown=crown, fps=fps)

    # Odori park: grass blocks between cross streets, central path, flower beds,
    # elm rows, fountains, benches, lamps
    seg, gapw, t = 78.0, 14.0, 6.0
    segs_ = []
    while t + 30 < L - 6:
        e = min(t + seg, L - 6); segs_.append((t, e)); t = e + gapw
    for i, (t0, t1) in enumerate(segs_):
        cx, cy = rot(s0[0], s0[1], ang, (t0 + t1) / 2, 0); ln = t1 - t0
        p.box(cx, cy, 0, ln, 26, 0.35, ang, M_grass, top=M_grass, us=8, vs=8, tile_top=8)
        p.box(cx, cy, 0.35, ln, 4, 0.1, ang, M_paving, top=M_paving, us=8, vs=8, tile_top=8)   # path on the lawn (no faces shared with it)
        for tt in np.arange(t0 + 4, t1 - 2, 10):
            for side in (-1, 1):
                tx, ty = rot(s0[0], s0[1], ang, tt, side * 10); tree_round(p, tx, ty, 0.35, R.uniform(0.9, 1.2))
        if i == 0: continue   # TV tower block
        fnt = i % 2 == 1      # fountain in the middle of every other park block
        for side in (-1, 1):   # raised flower beds with stone curbs either side of the path
            for fb in (-ln / 4, ln / 4):
                fx, fy = rot(cx, cy, ang, fb, side * 5)
                solid(p, fx, fy, 0.35, min(16, ln / 3), 3.0, 0.3, ang, M["curb"], top=flowers, bottom=False)
            for k, tt in enumerate(np.arange(-ln / 2 + 6, ln / 2 - 4, 12)):
                if fnt and abs(tt) < 7: continue
                bx, by = rot(cx, cy, ang, tt, side * 2.85); park_bench(p, bx, by, 0.35, ang + (math.pi if side < 0 else 0), M)
                if k % 2 == 0:   # litter bin next to every other bench
                    nx_, ny_ = rot(cx, cy, ang, tt + 1.5, side * 2.9)
                    p.cyl(nx_, ny_, 0.35, 0.28, 0.85, M["bin"], segs=8)
        if fnt:
            fountain(p, cx, cy, 0.35, M)
        for side in (-1, 1):
            for tt in (-ln / 2 + 3, 0, ln / 2 - 3):
                if fnt and tt == 0: continue
                lx, ly = rot(cx, cy, ang, tt, side * 2.4)
                p.cyl(lx, ly, 0.45, 0.08, 3.6, M_metal, segs=6, cap=False); p.sphere(lx, ly, 4.15, 0.3, M_neon["warm"], segs=6, rings=3)
    tx, ty = rot(s0[0], s0[1], ang, segs_[0][0] + 22, 0)
    tv_tower(b, tx, ty, ang, M)
    b.finish(c); p.finish(c)
